# ViddeArch – for interiørarkitekten: produktinfo på møbler, sanitær og lamper (FF&E), møbelliste gruppert per produkt
# med rom, antall og pris, fargekoder på romflatene (gulv, vegg, himling, list) og romkrav til romskjemaet.
# Fargekodene er fri tekst (for eksempel en kode fra fargekartet arkitekten bruker) med en visningsfarge ved siden av –
# ViddeArch har ingen egne fargekart.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import re

import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
PSET_P = "ViddeArch_Produkt"
PSET_F = "ViddeArch_Farger"
PSET_K = "ViddeArch_Romkrav"
PSET_FL = "ViddeArch_Fliser"
PSET_VF = "ViddeArch_Veggfliser"
STARTER = ("senter", "fuge_senter", "hjorne")
PRODUKTFELT = {"produsent": "Produsent", "produkt": "Produkt", "artikkelnr": "Artikkelnr", "farge": "Farge", "leverandor": "Leverandor",
               "pris": "Pris", "lenke": "Lenke", "merknad": "Merknad"}
KRAVFELT = {"bruk": "Bruk", "lux": "Belysning", "lyd": "Lydkrav", "temperatur": "Temperatur", "merknad": "Merknad"}
FLATER = ("gulv", "vegg", "himling", "list")
MOBELKLASSER = ("IfcFurniture", "IfcFurnishingElement", "IfcSystemFurnitureElement", "IfcSanitaryTerminal", "IfcLightFixture")
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


class Interiorark:
    def _mobler(self):
        ut, sett = [], set()
        for k in MOBELKLASSER:
            try:
                for e in self.f.by_type(k):
                    if not e.is_a("IfcTypeObject") and e.id() not in sett:
                        sett.add(e.id())
                        ut.append(e)
            except Exception:
                pass
        for e in self.f.by_type("IfcBuildingElementProxy"):
            if e.id() not in sett and uel.get_pset(e, PSET_P):
                ut.append(e)
        return ut

    def produkt(self, el):
        d = uel.get_pset(el, PSET_P) or {}
        return {k: d.get(v) if k != "pris" else (float(d[v]) if d.get(v) not in (None, "") else None) for k, v in PRODUKTFELT.items()}

    def sett_produkt(self, ids, verdier):
        ok = {}
        for k, v in (verdier or {}).items():
            if k not in PRODUKTFELT:
                continue
            if k == "pris":
                if v in (None, ""):
                    ok[PRODUKTFELT[k]] = None
                    continue
                v = float(str(v).replace(",", ".").replace(" ", ""))
                if v < 0 or v > 1e8:
                    raise ValueError("Prisen er utenfor rimelige verdier")
                ok[PRODUKTFELT[k]] = v
            else:
                v = str(v or "").strip()
                if len(v) > 300:
                    raise ValueError("Teksten er for lang")
                ok[PRODUKTFELT[k]] = v or None
        els = [self.f.by_guid(g) for g in ids or []]
        if not els:
            raise ValueError("Velg møblene først")

        def fn():
            for el in els:
                d = uel.get_pset(el, PSET_P, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=el, name=PSET_P)
                API("pset.edit_pset", self.f, pset=ps, properties=ok)
            return {"antall": len(els)}, set()
        return self.kjor(fn)[0]

    def _rom_for_punkter(self):
        """Funksjon (x, y, z) -> rommet punktet ligger i (rommets omriss og høyde)."""
        from shapely.geometry import Point
        rom = []
        for sp in self.alle("IfcSpace"):
            try:
                poly, z0, z1 = self._rom_omriss(sp)
            except Exception:
                continue
            if poly is not None and not poly.is_empty:
                rom.append((sp, poly, z0, z1))

        def finn(x, y, z):
            p = Point(x, y)
            for sp, poly, z0, z1 in rom:
                if z0 - 0.3 <= z <= z1 + 0.05 and poly.buffer(0.02).contains(p):
                    return sp
            return None
        return finn

    def _midtpunkt(self, el):
        try:
            m = self._mesh(el)
            if m:
                v = m[0]
                c = (v.min(0) + v.max(0)) / 2
                return float(c[0]), float(c[1]), float(v[:, 2].min()) + 0.05
        except Exception:
            pass
        m = upl.get_local_placement(el.ObjectPlacement)
        return float(m[0][3] * self.skala), float(m[1][3] * self.skala), float(m[2][3] * self.skala) + 0.05

    def mobelliste(self):
        """Møbler, sanitær og lamper: hver del med rom og produktinfo, og en liste gruppert per produkt."""
        finn = self._rom_for_punkter()
        deler = []
        for el in self._mobler():
            sp = finn(*self._midtpunkt(el))
            info = self.rom_info(sp)["rom"] if sp is not None else None
            beh = self._beholder(el)
            deler.append({"id": el.GlobalId, "navn": el.Name or "", "klasse": el.is_a(), "etasje": beh.Name if beh else "",
                          "rom": (f"{info['nummer']} {info['navn']}".strip() if info else ""), **self.produkt(el)})
        grupper = {}
        for d in deler:
            k = (d["navn"], d["produsent"] or "", d["produkt"] or "", d["artikkelnr"] or "", d["farge"] or "", d["pris"])
            g = grupper.setdefault(k, {"navn": d["navn"], "produsent": d["produsent"], "produkt": d["produkt"], "artikkelnr": d["artikkelnr"],
                                       "farge": d["farge"], "leverandor": d["leverandor"], "pris": d["pris"], "antall": 0, "rom": [], "ids": []})
            g["antall"] += 1
            g["ids"].append(d["id"])
            if d["rom"] and d["rom"] not in g["rom"]:
                g["rom"].append(d["rom"])
        rader = sorted(grupper.values(), key=lambda g: (g["navn"].lower(), g["produsent"] or ""))
        for g in rader:
            g["sum"] = round(g["pris"] * g["antall"], 2) if g["pris"] is not None else None
        return {"deler": deler, "rader": rader, "sum": round(sum(g["sum"] or 0 for g in rader), 2),
                "utenPris": sum(g["antall"] for g in rader if g["pris"] is None)}

    # ---------- farger på romflatene ----------
    def romfarger(self, sp):
        d = uel.get_pset(sp, PSET_F) or {}
        return {f: {"kode": d.get(f.capitalize() + "Kode") or "", "farge": d.get(f.capitalize() + "Farge") or ""} for f in FLATER}

    def sett_romfarger(self, ids, verdier):
        """verdier: {gulv|vegg|himling|list: {kode, farge (#rrggbb)}} – tom tekst fjerner."""
        ok = {}
        for f, v in (verdier or {}).items():
            if f not in FLATER or not isinstance(v, dict):
                continue
            if "kode" in v:
                kode = str(v["kode"] or "").strip()
                if len(kode) > 80:
                    raise ValueError("Fargekoden er for lang")
                ok[f.capitalize() + "Kode"] = kode or None
            if "farge" in v:
                fa = str(v["farge"] or "").strip()
                if fa and not _HEX.match(fa):
                    raise ValueError("Visningsfargen må være på formen #rrggbb")
                ok[f.capitalize() + "Farge"] = fa or None
        rom = [self.f.by_guid(g) for g in ids or []]

        def fn():
            berort = set()
            for sp in rom:
                d = uel.get_pset(sp, PSET_F, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=sp, name=PSET_F)
                API("pset.edit_pset", self.f, pset=ps, properties=ok)
                # belegg som allerede er laget i rommet får den nye fargen
                for el in self.alle("IfcCovering"):
                    b = uel.get_pset(el, "ViddeArch_Belegg") or {}
                    if b.get("Rom") == sp.GlobalId and b.get("Art") in FLATER:
                        fa = self.romfarger(sp)[b["Art"]]["farge"]
                        if fa:
                            self._farge_paa(el, fa)
                            berort.add(el.GlobalId)
            return {"antall": len(rom)}, berort
        return self.kjor(fn)

    def _farge_paa(self, el, hexfarge):
        rgb = tuple(int(hexfarge[i:i + 2], 16) / 255 for i in (1, 3, 5))
        navn = (el.Name or "Belegg") + " " + hexfarge
        try:
            stil = self._overflatestil(navn, rgb, 0.0)
            for rep in (el.Representation.Representations if el.Representation else []):
                for it in rep.Items:
                    API("style.assign_item_style", self.f, item=it, style=stil)
        except Exception:
            pass

    # ---------- romkrav ----------
    def romkrav(self, sp):
        d = uel.get_pset(sp, PSET_K) or {}
        return {k: d.get(v) or "" for k, v in KRAVFELT.items()}

    def sett_romkrav(self, ids, verdier):
        ok = {}
        for k, v in (verdier or {}).items():
            if k in KRAVFELT:
                v = str(v or "").strip()
                if len(v) > 500:
                    raise ValueError("Teksten er for lang")
                ok[KRAVFELT[k]] = v or None
        rom = [self.f.by_guid(g) for g in ids or []]

        def fn():
            for sp in rom:
                d = uel.get_pset(sp, PSET_K, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=sp, name=PSET_K)
                API("pset.edit_pset", self.f, pset=ps, properties=ok)
            return {"antall": len(rom)}, set()
        return self.kjor(fn)[0]

    def romskjema(self):
        """Ett ark per rom: mål, overflater med fargekode, dører og vinduer, møbler i rommet og romkrav."""
        ml = self.mobelliste()["deler"]
        rader = []
        for r in self.overflateliste()["rader"]:
            sp = self.f.by_guid(r["id"])
            rom_tekst = f"{r['nummer']} {r['navn']}".strip()
            mob = {}
            for d in ml:
                if d["rom"] == rom_tekst:
                    mob[d["navn"]] = mob.get(d["navn"], 0) + 1
            rader.append({**r, "farger": self.romfarger(sp), "krav": self.romkrav(sp),
                          "mobler": [{"navn": k, "antall": v} for k, v in sorted(mob.items())]})
        return {"rader": rader}

    # ---------- fliseplan ----------
    def fliseoppsett(self, sp):
        d = uel.get_pset(sp, PSET_FL) or {}
        if not d.get("Bredde"):
            return None
        return {"bredde": float(d["Bredde"]), "lengde": float(d.get("Lengde") or d["Bredde"]), "fuge": float(d.get("Fuge") or 0.003),
                "start": d.get("Start") or "senter", "vinkel": float(d.get("Vinkel") or 0.0), "forskyv": float(d.get("Forskyv") or 0.0)}

    def sett_fliseplan(self, ids, bredde=None, lengde=None, fuge=0.003, start="senter", vinkel=0.0, forskyv=0.0, fjern=False):
        """Fliseplan på gulvet i rommene: flisemål (m), fuge, start (senter = flis midt i rommet, fuge_senter = fuge midt i
        rommet, hjorne = hel flis i hjørnet), vinkel og forskyvning av annenhver rad (0–0,5 av flisen, forbandt)."""
        if not fjern:
            b, l = float(bredde or 0), float(lengde or bredde or 0)
            if not (0.02 <= b <= 3 and 0.02 <= l <= 3):
                raise ValueError("Flisemålene må være mellom 20 og 3000 mm")
            if not (0 <= float(fuge) <= 0.03):
                raise ValueError("Fugen må være mellom 0 og 30 mm")
            if start not in STARTER:
                raise ValueError("Ukjent startpunkt")
            if not (0 <= float(forskyv) <= 0.5):
                raise ValueError("Forskyvningen må være mellom 0 og en halv flis")
        rom = [self.f.by_guid(g) for g in ids or []]

        def fn():
            for sp in rom:
                if fjern:
                    d = uel.get_pset(sp, PSET_FL, should_inherit=False)
                    if d:
                        API("pset.remove_pset", self.f, product=sp, pset=self.f.by_id(d["id"]))
                    continue
                self._pset(sp, PSET_FL, {"Bredde": b, "Lengde": l, "Fuge": float(fuge), "Start": start, "Vinkel": float(vinkel or 0), "Forskyv": float(forskyv or 0)})
            return {"antall": len(rom)}, {sp.GlobalId for sp in rom}
        self.kjor(fn)
        return {"fliser": [self.fliseplan(sp) for sp in rom if not fjern]}

    def _fliser_beregn(self, poly, o, start, forskyv, med_linjer=False):
        from shapely.geometry import box
        from shapely import affinity
        b, l, fu, v = o["bredde"], o["lengde"], o["fuge"], o["vinkel"]
        c = poly.centroid
        p = affinity.rotate(poly, -v, origin=c, use_radians=False)
        x0, y0, x1, y1 = p.bounds
        mb, ml = b + fu, l + fu
        if start == "hjorne":
            ox, oy = x0, y0
        elif start == "fuge_senter":
            ox, oy = c.x - fu / 2, c.y - fu / 2
        else:
            ox, oy = c.x - b / 2, c.y - l / 2
        nx0, nx1 = math.floor((x0 - ox) / mb) - 1, math.ceil((x1 - ox) / mb) + 1
        ny0, ny1 = math.floor((y0 - oy) / ml) - 1, math.ceil((y1 - oy) / ml) + 1
        if (nx1 - nx0) * (ny1 - ny0) > 40000:
            raise ValueError("Flisene er for små for rommet")
        hele = kapp = 0
        minste = None
        stykker = []
        for j in range(ny0, ny1):
            sx = (forskyv * mb) if (j % 2) else 0.0
            for i in range(nx0, nx1 + 1):
                f = box(ox + sx + i * mb, oy + j * ml, ox + sx + i * mb + b, oy + j * ml + l)
                if not f.intersects(p):
                    continue
                st = f.intersection(p)
                if st.is_empty or st.area < 1e-6:
                    continue
                if st.area >= f.area * 0.999:
                    hele += 1
                else:
                    kapp += 1
                    bx0, by0, bx1, by1 = st.bounds
                    m = min(bx1 - bx0 if bx1 - bx0 < b - 1e-4 else 9, by1 - by0 if by1 - by0 < l - 1e-4 else 9)
                    if m < 9:
                        minste = m if minste is None else min(minste, m)
                if med_linjer:
                    stykker.append(affinity.rotate(st, v, origin=c, use_radians=False))
        return hele, kapp, minste, stykker

    def fliseplan(self, sp, med_linjer=False):
        o = self.fliseoppsett(sp)
        if o is None:
            return None
        poly, _z0, _z1 = self._rom_omriss(sp)
        if poly is None or poly.is_empty:
            return None
        hele, kapp, minste, stykker = self._fliser_beregn(poly, o, o["start"], o["forskyv"], med_linjer)
        grense = min(o["bredde"], o["lengde"]) / 3
        smal = minste is not None and minste < grense
        forslag = None
        if smal:
            beste = None
            for st in STARTER:
                for fs in sorted({o["forskyv"], 0.0, 0.5}):
                    if st == o["start"] and fs == o["forskyv"]:
                        continue
                    h2, k2, m2, _ = self._fliser_beregn(poly, o, st, fs)
                    if m2 is None or m2 >= grense:
                        kand = (k2, -(m2 or 9), st, fs)
                        if beste is None or kand < beste:
                            beste = kand
            if beste:
                forslag = {"start": beste[2], "forskyv": beste[3], "kapp": beste[0]}
        info = self.rom_info(sp)["rom"]
        ut = {"id": sp.GlobalId, "rom": f"{info['nummer']} {info['navn']}".strip(), **o, "areal": round(poly.area, 2), "hele": hele, "kappede": kapp,
              "minsteKapp": round(minste, 3) if minste is not None else None, "smal": smal, "forslag": forslag,
              "bestilling": math.ceil((hele + kapp) * 1.1)}
        if med_linjer:
            ut["_stykker"] = stykker
        return ut

    def fliseliste(self):
        return {"rader": [r for r in (self.fliseplan(sp) for sp in self.alle("IfcSpace")) if r]}

    def _fliser_plan(self, etasje):
        """Flisene som tynne linjer i plan for rommene i etasjen som har fliseplan."""
        prim = []
        for sp in self.alle("IfcSpace"):
            if not uel.get_pset(sp, PSET_FL):
                continue
            beh = sp.Decomposes[0].RelatingObject if getattr(sp, "Decomposes", None) else self._beholder(sp)
            if beh is not None and etasje is not None and beh.id() != etasje.id():
                continue
            try:
                r = self.fliseplan(sp, med_linjer=True)
            except Exception:
                continue
            for st in (r or {}).get("_stykker", []):
                for g in getattr(st, "geoms", [st]):
                    if g.geom_type != "Polygon":
                        continue
                    k = list(g.exterior.coords)
                    for a, b_ in zip(k, k[1:]):
                        prim.append({"t": "linje", "a": a, "b": b_, "lag": "projeksjon", "tynn": True, "el": sp.GlobalId})
        return prim

    # ---------- veggfliser ----------
    def veggflise_oppsett(self, sp):
        d = uel.get_pset(sp, PSET_VF) or {}
        if not d.get("Bredde"):
            return None
        return {"bredde": float(d["Bredde"]), "lengde": float(d.get("Lengde") or d["Bredde"]), "fuge": float(d.get("Fuge") or 0.002),
                "hoyde": float(d["Hoyde"]) if d.get("Hoyde") not in (None, "") else None, "start": d.get("Start") or "hjorne", "vinkel": 0.0}

    def sett_veggfliser(self, ids, bredde=None, lengde=None, fuge=0.002, hoyde=None, start="hjorne", fjern=False):
        """Veggfliser i rommet: flisemål (bredde vannrett, lengde loddrett), fuge, flisehøyde (None = til himlingen)
        og start (hjorne = hel flis fra gulvet i hjørnet, fuge_senter = fuge midt på veggen)."""
        if not fjern:
            b, l = float(bredde or 0), float(lengde or bredde or 0)
            if not (0.02 <= b <= 3 and 0.02 <= l <= 3):
                raise ValueError("Flisemålene må være mellom 20 og 3000 mm")
            if not (0 <= float(fuge) <= 0.03):
                raise ValueError("Fugen må være mellom 0 og 30 mm")
            if hoyde is not None and not (0.1 <= float(hoyde) <= 10):
                raise ValueError("Flisehøyden må være mellom 0,1 og 10 m")
            if start not in STARTER:
                raise ValueError("Ukjent startpunkt")
        rom = [self.f.by_guid(g) for g in ids or []]

        def fn():
            for sp in rom:
                d = uel.get_pset(sp, PSET_VF, should_inherit=False)
                if fjern:
                    if d:
                        API("pset.remove_pset", self.f, product=sp, pset=self.f.by_id(d["id"]))
                    continue
                self._pset(sp, PSET_VF, {"Bredde": b, "Lengde": l, "Fuge": float(fuge), "Hoyde": float(hoyde) if hoyde is not None else None, "Start": start})
            return {"antall": len(rom)}, set()
        self.kjor(fn)
        return {"veggfliser": [self.veggfliser(sp) for sp in rom if not fjern]}

    def _aapninger_langs(self, a, b, kote, H):
        """Dører og vinduer i veggen langs kanten a→b: [(s0, s1, z0, z1)] i veggens koordinater (s fra a, z fra gulvet)."""
        import numpy as np
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        u = (b - a) / max(L, 1e-9)
        n = np.array([-u[1], u[0]])
        ut = []
        for el in list(self.alle("IfcDoor")) + list(self.alle("IfcWindow")):
            m = upl.get_local_placement(el.ObjectPlacement)
            bb = self.tilm(el.OverallWidth or 0)
            hh = self.tilm(el.OverallHeight or 0)
            x, y, z = m[0][3] * self.skala, m[1][3] * self.skala, m[2][3] * self.skala
            ux, uy = m[0][0], m[1][0]
            midt = np.array([x + ux * bb / 2, y + uy * bb / 2])
            d = midt - a
            s_ = float(d @ u)
            if abs(float(d @ n)) < 0.35 and -0.05 < s_ < L + 0.05 and kote - 0.1 <= z <= kote + H:
                br = max(0.0, z - kote)
                ut.append((max(0.0, s_ - bb / 2), min(L, s_ + bb / 2), br, br + hh))
        return ut

    def veggfliser(self, sp):
        o = self.veggflise_oppsett(sp)
        if o is None:
            return None
        from shapely.geometry import box
        poly, kote, H = self._rom_polygon(sp)
        if poly is None or poly.is_empty:
            return None
        g = getattr(poly, "geoms", None)
        hoved = max(g, key=lambda p: p.area) if g else poly
        Hf = min(o["hoyde"], H) if o["hoyde"] is not None else H
        k = list(hoved.simplify(0.002).exterior.coords)
        vegger = []
        nr = 0
        tot_h = tot_k = 0
        tot_a = 0.0
        minste = None
        for i, (a, b) in enumerate(zip(k, k[1:])):
            L = math.dist(a, b)
            if L < 0.05:
                continue
            flate = box(0, 0, L, Hf)
            for s0, s1, z0, z1 in self._aapninger_langs(a, b, kote, H):
                flate = flate.difference(box(s0, z0, s1, z1))
            if flate.is_empty or flate.area < 1e-4:
                continue
            h, kk, m, _ = self._fliser_beregn(flate, o, o["start"], 0.0)
            vegger.append({"vegg": chr(65 + nr) if nr < 26 else str(nr + 1), "lengde": round(L, 3), "areal": round(flate.area, 2), "hele": h, "kappede": kk,
                           "minsteKapp": round(m, 3) if m is not None else None})
            nr += 1
            tot_h += h
            tot_k += kk
            tot_a += flate.area
            if m is not None:
                minste = m if minste is None else min(minste, m)
        info = self.rom_info(sp)["rom"]
        grense = min(o["bredde"], o["lengde"]) / 3
        return {"id": sp.GlobalId, "rom": f"{info['nummer']} {info['navn']}".strip(), **o, "flisehoyde": round(Hf, 3), "vegger": vegger, "areal": round(tot_a, 2),
                "hele": tot_h, "kappede": tot_k, "minsteKapp": round(minste, 3) if minste is not None else None,
                "smal": minste is not None and minste < grense, "bestilling": math.ceil((tot_h + tot_k) * 1.1)}

    def fliser_og_himling(self):
        """Samleliste for Lister: gulvfliser, veggfliser og himling per rom."""
        rader = []
        for sp in self.alle("IfcSpace"):
            g = self.fliseplan(sp)
            v = self.veggfliser(sp)
            if g or v:
                rader.append({"id": sp.GlobalId, "rom": (g or v)["rom"], "gulv": g, "vegg": v})
        return {"fliser": rader, "himling": self.himlingsliste()["rader"] if hasattr(self, "himlingsliste") else []}
