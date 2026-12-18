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

    # ---------------------------------------------------------------- sonegrense (som ArchiCADs Zone Boundary)
    def _sonegrenser(self, e):
        """Sonegrensene i etasjen som linjer (IfcVirtualElement – IFC-standarden for romgrenser uten fysisk del)."""
        from shapely.geometry import LineString
        ut = []
        for el in uel.get_decomposition(e):
            if el.is_a("IfcVirtualElement") and el.ObjectType == "SONEGRENSE":
                d = uel.get_pset(el, "ViddeArch_Sonegrense") or {}
                try:
                    pts = [tuple(map(float, q.split(","))) for q in (d.get("Punkter") or "").split(";") if q]
                except ValueError:
                    continue
                if len(pts) >= 2:
                    ut.append((el, LineString(pts)))
        return ut

    def sonegrense(self, punkter, etasje_id):
        """Tegner en sonegrense: en linje som deler et rom uten vegg, f.eks. stue og kjøkken i samme åpne rom.
        «Klikk i rom» og referanselinje-metoden stopper ved den som ved en vegg. Den vises ikke i 3D, snitt eller mengder."""
        from shapely.geometry import LineString
        pts = []
        for q in punkter or []:
            q = (float(q[0]), float(q[1]))
            if not pts or (abs(q[0] - pts[-1][0]) > 1e-4 or abs(q[1] - pts[-1][1]) > 1e-4):
                pts.append(q)
        if len(pts) < 2 or LineString(pts).length < 0.05:
            raise ValueError("Sonegrensen trenger minst to punkter med avstand mellom")
        e, kote, eh = self._etasje_info(etasje_id)

        def fn():
            P = self.tilp
            sb = self._sb()
            o = pts[0]
            flate = LineString(pts).buffer(0.02, cap_style=2, join_style=2)
            ring = list(flate.exterior.coords)[:-1]
            if not flate.exterior.is_ccw:
                ring = ring[::-1]
            profil = sb.profile(sb.polyline([(P(x - o[0]), P(y - o[1])) for x, y in ring], closed=True))
            solid = sb.extrude(profil, magnitude=P(0.01))
            el = API("root.create_entity", self.f, ifc_class="IfcVirtualElement", name="Sonegrense")
            el.ObjectType = "SONEGRENSE"
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [solid]))
            self._plasser_si(el, self._ramme((o[0], o[1], kote), (1, 0)))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._pset(el, "ViddeArch_Sonegrense", {"Punkter": ";".join(f"{x:.4f},{y:.4f}" for x, y in pts)})
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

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
        for _el, ls in self._sonegrenser(e):
            c = list(ls.coords)
            a0, a1 = np.array(c[0]), np.array(c[1])
            b0, b1 = np.array(c[-1]), np.array(c[-2])
            da = (a0 - a1) / max(np.linalg.norm(a0 - a1), 1e-9)
            db = (b0 - b1) / max(np.linalg.norm(b0 - b1), 1e-9)
            c[0], c[-1] = tuple(a0 + da * 0.5), tuple(b0 + db * 0.5)  # overheng fjernes av polygonize
            linjer.append(LineString(c))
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

    # ---------------------------------------------------------------- måleverdig areal (NS 3940)
    def _takundersider(self):
        """Nedovervendte trekanter for bærende deler over rom (tak, dekker, bjelker/hanebjelker) i verdenskoordinater."""
        deler = [x for x in self.f.by_type("IfcProduct") if x.is_a() in ("IfcRoof", "IfcSlab", "IfcBeam", "IfcMember") and getattr(x, "Representation", None)]
        tris = []
        for _id, (_k, v, f, *_r) in self._nett(deler).items():
            if not len(f):
                continue
            p = v[f]
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            ln = np.linalg.norm(n, axis=1)
            ned = (ln > 1e-12) & (n[:, 2] < -0.05 * ln)
            if ned.any():
                tris.append(p[ned])
        return np.concatenate(tris) if tris else np.zeros((0, 3, 3))

    def _rom_omriss(self, el):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        nett = self._nett([el])
        if not nett:
            return None, 0.0, 0.0
        _k, v, f, *_r = list(nett.values())[0]
        z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
        bunn = [Polygon(v[t][:, :2]) for t in f if abs(v[t][:, 2] - z0).max() < 1e-4]
        bunn = [b for b in bunn if b.is_valid and b.area > 1e-9]
        if not bunn:
            return None, z0, z1
        return unary_union(bunn).buffer(0), z0, z1

    def maleverdig(self, el, undersider=None, steg=0.02):
        """Måleverdig areal etter NS 3940: fri høyde minst 1,9 m i minst 0,6 m bredde; under skrått tak måles arealet
        til 0,6 m utenfor linjen der høyden er 1,9 m. Fri høyde er fra ferdig gulv til underkant av bærende konstruksjon.
        Resten av gulvet er areal med lav himlingshøyde (ALH). GUA = BRA + ALH."""
        import shapely
        from shapely.geometry import box
        from shapely.ops import unary_union
        poly, z0, z1 = self._rom_omriss(el)
        if poly is None or poly.is_empty:
            return None
        tris = self._takundersider() if undersider is None else undersider
        x0, y0, x1, y1 = poly.bounds
        xs = np.arange(x0 + steg / 2, x1, steg)
        ys = np.arange(y0 + steg / 2, y1, steg)
        if not len(xs) or not len(ys):
            return None
        X, Y = np.meshgrid(xs, ys)
        inne = shapely.contains_xy(poly, X, Y)
        H = np.full(X.shape, z1 - z0)
        for t in tris:
            tx0, ty0 = t[:, 0].min(), t[:, 1].min()
            tx1, ty1 = t[:, 0].max(), t[:, 1].max()
            if tx1 < x0 or tx0 > x1 or ty1 < y0 or ty0 > y1 or t[:, 2].max() < z0 + 0.05:
                continue
            i0, i1 = np.searchsorted(xs, tx0), np.searchsorted(xs, tx1, side="right")
            j0, j1 = np.searchsorted(ys, ty0), np.searchsorted(ys, ty1, side="right")
            if i0 >= i1 or j0 >= j1:
                continue
            a, b, c = t
            d0 = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d0) < 1e-12:
                continue
            px, py = X[j0:j1, i0:i1], Y[j0:j1, i0:i1]
            l1 = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / d0
            l2 = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / d0
            l3 = 1 - l1 - l2
            inn = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
            zz = l1 * a[2] + l2 * b[2] + l3 * c[2] - z0
            ok = inn & (zz > 0.05)
            sub = H[j0:j1, i0:i1]
            sub[ok] = np.minimum(sub[ok], zz[ok])
        hoy = inne & (H >= 1.9 - 1e-6)
        if not hoy.any():
            m = poly.buffer(0).intersection(box(0, 0, 0, 0))
        else:
            celler = []
            for j in range(hoy.shape[0]):
                rad = hoy[j]
                i = 0
                while i < len(rad):
                    if rad[i]:
                        k = i
                        while k < len(rad) and rad[k]:
                            k += 1
                        celler.append(box(xs[i] - steg / 2, ys[j] - steg / 2, xs[k - 1] + steg / 2, ys[j] + steg / 2))
                        i = k
                    else:
                        i += 1
            omr = unary_union(celler).buffer(1e-4, join_style=2).buffer(-1e-4, join_style=2)  # lukk flyttallsfuger mellom radene
            omr = omr.buffer(-0.3 + 1e-4, join_style=2).buffer(0.3 - 1e-4, join_style=2)  # minst 0,6 m bredt
            m = omr.buffer(0.6, join_style=2).intersection(poly) if not omr.is_empty else omr
        bra = float(m.area) if not m.is_empty else 0.0
        bra = min(bra, float(poly.area))
        alh = max(0.0, float(poly.area) - bra)
        if alh < 0.01:
            bra, alh = float(poly.area), 0.0
        return {"BRA": round(bra, 2), "ALH": round(alh, 2), "GUA": round(bra + alh, 2), "golv": round(float(poly.area), 2),
                "minHoyde": round(float(H[inne].min()), 3) if inne.any() else None, "maksHoyde": round(float(H[inne].max()), 3) if inne.any() else None}

    def arealer_ns3940(self):
        """Sum per NS 3940-arealtype og etasje fra rommenes kategori (BRA-i, BRA-e, BRA-b, ALH)."""
        ut = {}
        und = self._takundersider()
        for el in self.alle("IfcSpace"):
            info = self.sone_info(el)
            e = el.Decomposes[0].RelatingObject.Name if el.Decomposes else ""
            r = ut.setdefault(e, {"etasje": e, "BRA-i": 0.0, "BRA-e": 0.0, "BRA-b": 0.0, "ALH": 0.0, "GUA": 0.0})
            try:
                m = self.maleverdig(el, und)
            except Exception:
                m = None
            if m is None:
                q = uel.get_pset(el, "Qto_SpaceBaseQuantities") or {}
                a = float(q.get("NetFloorArea") or 0) * (self._enheter()[1])
                m = {"BRA": a, "ALH": 0.0}
            at = info["arealtype"]
            if at == "ALH":
                r["ALH"] += m["BRA"] + m["ALH"]
            else:
                r[at] = r.get(at, 0.0) + m["BRA"]
                r["ALH"] += m["ALH"]
        rader = list(ut.values())
        for r in rader:
            r["GUA"] = r["BRA-i"] + r["BRA-e"] + r["BRA-b"] + r["ALH"]
        tot = {"etasje": "Sum"}
        for k in ("BRA-i", "BRA-e", "BRA-b", "ALH", "GUA"):
            tot[k] = sum(r[k] for r in rader)
        for r in rader + [tot]:
            for k in ("BRA-i", "BRA-e", "BRA-b", "ALH", "GUA"):
                r[k] = round(r[k], 1)
        return {"rader": rader + [tot] if rader else [],
                "merknad": "Måleverdig areal etter NS 3940: fri høyde minst 1,9 m i minst 0,6 m bredde, under skrått tak til 0,6 m utenfor 1,9 m-linjen. "
                           "Arealet regnes fra rommenes gulvflate (innside vegg). GUA = BRA + ALH."}
