# ViddeArch – rom (soner) som ArchiCADs sone-verktøy: kategori med farge og kode, nummer per etasje,
# fire måter å lage rommet på (innerkant, referanselinje, rektangel, polygon), høyde eller topp mot etasjen over,
# innhold i romstempelet, startoverflater, NS 3940-arealtype (BRA-i/-e/-b, ALH) og stopp for doble rom.
import json
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

# kode -> (navn, farge hex, NS 3940 arealtype, utvendig)
KATEGORIER = {
    "OPP": ("Oppholdsrom", "#f6d7a7", "BRA-i", False),
    "KJK": ("Kjøkken", "#f9c79a", "BRA-i", False),
    "SOV": ("Soverom", "#c9dcf2", "BRA-i", False),
    "BAD": ("Bad/våtrom", "#a9dfe0", "BRA-i", False),
    "WC": ("WC", "#bfe6e3", "BRA-i", False),
    "VSK": ("Vaskerom", "#bcd8d0", "BRA-i", False),
    "ENT": ("Entré", "#e5dccb", "BRA-i", False),
    "GNG": ("Gang/kommunikasjon", "#e8e4dc", "BRA-i", False),
    "TRP": ("Trapperom", "#ddd6ca", "BRA-i", False),
    "BOD": ("Bod (innvendig)", "#d9d3e6", "BRA-i", False),
    "KTR": ("Kontor", "#d6e6c3", "BRA-i", False),
    "MØT": ("Møterom", "#c9e2b4", "BRA-i", False),
    "TEK": ("Teknisk rom", "#d0d0d0", "BRA-i", False),
    "LAG": ("Lager", "#ccc4b8", "BRA-i", False),
    "GAR": ("Garasje", "#c8c8c8", "BRA-i", False),
    "SPB": ("Sportsbod/kjellerbod (utenfor boenheten)", "#cbbfd9", "BRA-e", False),
    "IGB": ("Innglasset balkong", "#d8ecf6", "BRA-b", False),
    "BAL": ("Balkong/terrasse (åpen)", "#e6f2e0", "ALH", True),
}

METODER = ("innerkant", "referanselinje", "rektangel", "polygon")


class Soner:
    def romkategorier(self):
        return {"kategorier": [{"kode": k, "navn": v[0], "farge": v[1], "arealtype": v[2], "utvendig": v[3]} for k, v in KATEGORIER.items()]}

    def finn_rom_ref(self, punkt, etasje_id):
        """Referanselinje-metoden: rommet avgrenses av veggenes referanselinjer (som i ArchiCAD)."""
        from shapely.geometry import LineString, Point
        from shapely.ops import polygonize, unary_union
        e = self.etasje(etasje_id)
        linjer = []
        for el in uel.get_decomposition(e):
            if not el.is_a("IfcWall"):
                continue
            a = self._vegg_akse(el)
            if not a:
                continue
            p0, p1 = np.array(a[0][:2], float), np.array(a[1][:2], float)
            d = p1 - p0
            n = np.linalg.norm(d)
            if n < 1e-6:
                continue
            d /= n
            linjer.append(LineString([tuple(p0 - d * 0.02), tuple(p1 + d * 0.02)]))
        if not linjer:
            raise ValueError("Fant ingen vegger rundt punktet")
        p = Point(punkt)
        kandidater = [g for g in polygonize(unary_union(linjer)) if g.contains(p)]
        if not kandidater:
            raise ValueError("Punktet ligger ikke inne i et rom avgrenset av veggenes referanselinjer")
        g = min(kandidater, key=lambda x: x.area)
        return [[float(x), float(y)] for x, y in list(g.simplify(0.005).exterior.coords)[:-1]]

    def _neste_romnummer(self, e):
        rom = [x for x in uel.get_decomposition(e) if x.is_a("IfcSpace")]
        try:
            kode = self._etasjekode(e)
        except Exception:
            kode = ""
        brukt = {x.Name for x in rom}
        i = 1
        while True:
            n = f"{kode}{i:02d}"
            if n not in brukt:
                return n
            i += 1

    def _dobbelt_rom(self, e, poly):
        """Finnes det allerede et rom som dekker mesteparten av det samme arealet i etasjen?"""
        from shapely.geometry import Polygon
        for r in [x for x in uel.get_decomposition(e) if x.is_a("IfcSpace")]:
            mh = self._mesh(r)
            if not mh:
                continue
            v, f = mh
            try:
                from shapely.ops import unary_union
                def kryss(a, b):
                    return a[0] * b[1] - a[1] * b[0]
                tris = [Polygon(v[t][:, :2]) for t in f if abs(kryss(v[t[1]][:2] - v[t[0]][:2], v[t[2]][:2] - v[t[0]][:2])) > 1e-9]
                g = unary_union(tris)
            except Exception:
                continue
            ov = g.intersection(poly).area
            if ov > 0.5 * min(g.area, poly.area):
                return r
        return None

    def sone(self, punkter, etasje_id, navn="Rom", nummer=None, kategori="OPP", hoyde=None, topp_mot_etasjen=True,
             stempel=None, gulv=None, vegg=None, himling=None):
        """Lager et rom (IfcSpace) med kategori, nummer og egenskaper. Stopper hvis det allerede ligger et rom på samme sted."""
        from shapely.geometry import Polygon
        e, kote, eh = self._etasje_info(etasje_id)
        punkter = self._sjekk_omriss(punkter, "Rommet", 0.05)
        poly = Polygon(punkter)
        gml = self._dobbelt_rom(e, poly)
        if gml is not None:
            raise ValueError(f"Det ligger allerede et rom her ({gml.Name or ''} {gml.LongName or ''}). Velg det og endre det i stedet.".replace("  ", " "))
        kat = KATEGORIER.get(kategori, KATEGORIER["OPP"])
        nummer = nummer or self._neste_romnummer(e)
        H = float(eh if (topp_mot_etasjen or not hoyde) else hoyde)
        res = self.rom([list(p) for p in poly.exterior.coords][:-1], etasje_id, navn, nummer, H)
        gid = res[0]["id"] if isinstance(res, tuple) else res["id"]

        def fn():
            el = self.f.by_guid(gid)
            el.ObjectType = kat[0]
            if kat[3] and hasattr(el, "PredefinedType"):
                el.PredefinedType = "EXTERNAL"
            self._pset(el, "Pset_SpaceCommon", {"Reference": kategori, "IsExternal": bool(kat[3])})
            self._pset(el, "ViddeArch_Rom", {"Kategori": kategori, "KategoriNavn": kat[0], "Farge": kat[1], "Arealtype": kat[2],
                                             "ToppMotEtasjen": bool(topp_mot_etasjen),
                                             "Stempel": json.dumps(stempel or ["nummer", "navn", "areal"], ensure_ascii=False)})
            return {"id": gid, "nummer": nummer}, {gid}
        ut = self.kjor(fn)
        if gulv or vegg or himling:
            try:
                self.sett_overflater([gid], {k: v for k, v in (("gulv", gulv), ("vegg", vegg), ("himling", himling)) if v})
            except Exception:
                pass
        return ut

    def endre_sone(self, gid, felt):
        """Endrer navn, nummer, kategori, stempelinnhold på et rom (som Sone-innstillinger for valgt sone)."""
        def fn():
            el = self.f.by_guid(gid)
            if "navn" in felt:
                el.LongName = felt["navn"]
            if "nummer" in felt:
                e = el.Decomposes[0].RelatingObject if el.Decomposes else None
                if e is not None and any(x.Name == felt["nummer"] and x != el for x in uel.get_decomposition(e) if x.is_a("IfcSpace")):
                    raise ValueError(f"Romnummer {felt['nummer']} er allerede i bruk i etasjen")
                el.Name = felt["nummer"]
            d = uel.get_pset(el, "ViddeArch_Rom") or {}
            ny = {}
            if "kategori" in felt and felt["kategori"] in KATEGORIER:
                k = KATEGORIER[felt["kategori"]]
                el.ObjectType = k[0]
                ny.update({"Kategori": felt["kategori"], "KategoriNavn": k[0], "Farge": k[1], "Arealtype": k[2]})
            if "stempel" in felt:
                ny["Stempel"] = json.dumps(felt["stempel"], ensure_ascii=False)
            if ny:
                eks = (uel.get_psets(el) or {}).get("ViddeArch_Rom")
                ps = self.f.by_id(eks["id"]) if eks else API("pset.add_pset", self.f, product=el, name="ViddeArch_Rom")
                API("pset.edit_pset", self.f, pset=ps, properties=ny)
            return {"id": gid}, {gid}
        return self.kjor(fn)

    def sone_info(self, el):
        d = uel.get_pset(el, "ViddeArch_Rom") or {}
        try:
            stempel = json.loads(d.get("Stempel") or "[]") or ["nummer", "navn", "areal"]
        except Exception:
            stempel = ["nummer", "navn", "areal"]
        return {"kategori": d.get("Kategori") or "", "kategoriNavn": d.get("KategoriNavn") or "", "farge": d.get("Farge"),
                "arealtype": d.get("Arealtype") or "BRA-i", "stempel": stempel}

    def arealer_ns3940(self):
        """Sum per NS 3940-arealtype og etasje fra rommenes kategori (BRA-i, BRA-e, BRA-b, ALH)."""
        ut = {}
        for el in self.alle("IfcSpace"):
            info = self.sone_info(el)
            q = uel.get_pset(el, "Qto_SpaceBaseQuantities") or {}
            a = float(q.get("NetFloorArea") or 0) * (self._enheter()[1])
            e = el.Decomposes[0].RelatingObject.Name if el.Decomposes else ""
            r = ut.setdefault(e, {"etasje": e, "BRA-i": 0.0, "BRA-e": 0.0, "BRA-b": 0.0, "ALH": 0.0})
            r[info["arealtype"]] = r.get(info["arealtype"], 0.0) + a
        rader = list(ut.values())
        tot = {"etasje": "Sum"}
        for k in ("BRA-i", "BRA-e", "BRA-b", "ALH"):
            tot[k] = sum(r[k] for r in rader)
        return {"rader": rader + [tot] if rader else [], "merknad": "Fra rommenes kategori og nettoareal. BRA etter NS 3940 måles til innside yttervegg; kontroller mot arealmålingen."}
