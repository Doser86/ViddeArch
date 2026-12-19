# ViddeArch – himlingsplan (speilvendt sett nedenfra, som vanlig i interiør- og elektroprosjekter): veggene kuttet,
# himlingshøyde og himlingstype per rom, raster for himlingsplater og lamper, røykvarslere og ventiler i himlingen.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import re

import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

PSET_R = "ViddeArch_Himlingsraster"


class Himlingsplan:
    def himlingsplan_defs(self):
        if self.f is None or not self.alle("IfcSpace"):
            return []
        ut = []
        for e in self.etasjer():
            el = self.f.by_guid(e["id"])
            if any((sp.Decomposes and sp.Decomposes[0].RelatingObject == el) or self._beholder(sp) == el for sp in self.alle("IfcSpace")):
                ut.append({"id": "himling-" + e["id"], "type": "himlingsplan", "navn": f"Himlingsplan – {e['navn']}", "etasje": e["id"]})
        return ut

    def himlingsraster(self, sp):
        """Raster for himlingsplater: eget oppsett på rommet, ellers ut fra himlingen («600 × 600» i navnet)."""
        d = uel.get_pset(sp, PSET_R) or {}
        if d.get("Bredde"):
            return {"bredde": float(d["Bredde"]), "lengde": float(d.get("Lengde") or d["Bredde"]), "start": d.get("Start") or "fuge_senter",
                    "vinkel": float(d.get("Vinkel") or 0), "egen": True}
        navn = self.overflater(sp).get("himling") or ""
        m = re.search(r"(\d{3,4})\s*[×x]\s*(\d{3,4})", navn)
        if m and "plate" in navn.lower():
            return {"bredde": int(m.group(1)) / 1000, "lengde": int(m.group(2)) / 1000, "start": "fuge_senter", "vinkel": 0.0, "egen": False}
        return None

    def sett_himlingsraster(self, ids, bredde=None, lengde=None, start="fuge_senter", vinkel=0.0, fjern=False):
        import ifcopenshell.api
        if not fjern:
            b, l = float(bredde or 0), float(lengde or bredde or 0)
            if not (0.1 <= b <= 3 and 0.1 <= l <= 3):
                raise ValueError("Platemålene må være mellom 100 og 3000 mm")
            if start not in ("senter", "fuge_senter", "hjorne"):
                raise ValueError("Ukjent startpunkt")
        rom = [self.f.by_guid(g) for g in ids or []]

        def fn():
            for sp in rom:
                if fjern:
                    d = uel.get_pset(sp, PSET_R, should_inherit=False)
                    if d:
                        ifcopenshell.api.run("pset.remove_pset", self.f, product=sp, pset=self.f.by_id(d["id"]))
                    continue
                self._pset(sp, PSET_R, {"Bredde": b, "Lengde": l, "Start": start, "Vinkel": float(vinkel or 0)})
            return {"antall": len(rom)}, set()
        return self.kjor(fn)[0]

    def _himlingshoyde(self, sp, poly, kote, H):
        """Himlingshøyden i rommet: underkanten av en himling (IfcCovering CEILING) over rommet, ellers romhøyden."""
        from shapely.geometry import Point
        beste = None
        for el in self.alle("IfcCovering"):
            if getattr(el, "PredefinedType", None) != "CEILING":
                continue
            mh = self._mesh(el)
            if not mh:
                continue
            v = mh[0]
            c = (v.min(0) + v.max(0)) / 2
            if poly.contains(Point(float(c[0]), float(c[1]))) and kote < float(v[:, 2].min()) < kote + H + 0.5:
                z = float(v[:, 2].min()) - kote
                beste = z if beste is None else min(beste, z)
        return beste if beste is not None else H

    def tegn_himlingsplan(self, etasje_id):
        e = self.etasje(etasje_id)
        kote = self.etasje_kote(e)
        prim = []
        # veggene kuttet som i planen
        try:
            t = self.tegn_plan(etasje_id, 1.2, False)
            prim += [p for p in t["prim"] if p.get("lag") == "kutt"]
        except Exception:
            pass
        # rom: omriss, raster, himlingshøyde og himlingstype
        for sp in self.alle("IfcSpace"):
            beh = sp.Decomposes[0].RelatingObject if getattr(sp, "Decomposes", None) else self._beholder(sp)
            if beh is None or beh.id() != e.id():
                continue
            poly, z0, H = self._rom_polygon(sp)
            if poly is None or poly.is_empty:
                continue
            ra = self.himlingsraster(sp)
            if ra:
                o = {"bredde": ra["bredde"], "lengde": ra["lengde"], "fuge": 0.0, "vinkel": ra["vinkel"]}
                try:
                    _h, _k, _m, stykker = self._fliser_beregn(poly, o, ra["start"], 0.0, True)
                except Exception:
                    stykker = []
                for st in stykker:
                    for g in getattr(st, "geoms", [st]):
                        if g.geom_type == "Polygon":
                            k = list(g.exterior.coords)
                            for a, b in zip(k, k[1:]):
                                prim.append({"t": "linje", "a": a, "b": b, "lag": "projeksjon", "tynn": True, "el": sp.GlobalId})
            hh = self._himlingshoyde(sp, poly, z0, H)
            c = poly.representative_point()
            info = self.rom_info(sp)["rom"]
            himling = self.overflater(sp).get("himling") or ""
            prim.append({"t": "tekst", "p": (c.x, c.y + 0.25), "tekst": f"{info['nummer']} {info['navn']}".strip(), "h": 2.5, "lag": "tekst", "el": sp.GlobalId})
            prim.append({"t": "tekst", "p": (c.x, c.y - 0.05), "tekst": f"HT {round(hh * 1000)}", "h": 2.5, "lag": "tekst", "el": sp.GlobalId})
            if himling:
                prim.append({"t": "tekst", "p": (c.x, c.y - 0.35), "tekst": himling, "h": 2.0, "lag": "tekst", "el": sp.GlobalId})
        # lamper, røykvarslere og ventiler i himlingen
        for el in [*self.alle("IfcLightFixture"), *self.alle("IfcSensor"), *self.alle("IfcAlarm"), *self.alle("IfcAirTerminal")]:
            b_ = self._beholder(el)
            if b_ is None or b_.id() != e.id():
                continue
            m = upl.get_local_placement(el.ObjectPlacement)
            mh = self._mesh(el)
            if mh:
                v = mh[0]
                x, y = float((v[:, 0].min() + v[:, 0].max()) / 2), float((v[:, 1].min() + v[:, 1].max()) / 2)
                if float(v[:, 2].max()) < kote + 1.6:
                    continue   # står lavt (bordlampe, gulvlampe): ikke i himlingen
            else:
                x, y = float(m[0][3] * self.skala), float(m[1][3] * self.skala)
            r = 0.15
            if el.is_a("IfcLightFixture"):
                prim.append({"t": "sirkel", "p": (x, y), "r": r, "lag": "symbol", "el": el.GlobalId})
                d = r * math.sqrt(0.5)
                prim.append({"t": "linje", "a": (x - d, y - d), "b": (x + d, y + d), "lag": "symbol", "el": el.GlobalId})
                prim.append({"t": "linje", "a": (x - d, y + d), "b": (x + d, y - d), "lag": "symbol", "el": el.GlobalId})
            elif el.is_a("IfcAirTerminal"):
                q = [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r), (x - r, y - r)]
                for a, b in zip(q, q[1:]):
                    prim.append({"t": "linje", "a": a, "b": b, "lag": "symbol", "el": el.GlobalId})
                prim.append({"t": "linje", "a": q[0], "b": q[2], "lag": "symbol", "el": el.GlobalId})
                prim.append({"t": "linje", "a": q[1], "b": q[3], "lag": "symbol", "el": el.GlobalId})
            else:
                prim.append({"t": "sirkel", "p": (x, y), "r": r * 0.8, "lag": "symbol", "el": el.GlobalId})
                prim.append({"t": "tekst", "p": (x, y - 0.04), "tekst": "R", "h": 1.8, "lag": "symbol", "el": el.GlobalId})
        return {"prim": prim, "navn": f"Himlingsplan – {e.Name}", "type": "himlingsplan", "merknad": "HT = himlingshøyde over gulv (mm)"}

    def himlingsliste(self):
        """Per rom: himlingstype, himlingshøyde, areal, plateraster og antall plater (hele og kappede)."""
        rader = []
        for sp in self.alle("IfcSpace"):
            poly, z0, H = self._rom_polygon(sp)
            if poly is None or poly.is_empty:
                continue
            info = self.rom_info(sp)["rom"]
            ra = self.himlingsraster(sp)
            plater = None
            if ra:
                h, k, _m, _ = self._fliser_beregn(poly, {"bredde": ra["bredde"], "lengde": ra["lengde"], "fuge": 0.0, "vinkel": ra["vinkel"]}, ra["start"], 0.0)
                plater = {"hele": h, "kappede": k}
            rader.append({"id": sp.GlobalId, "rom": f"{info['nummer']} {info['navn']}".strip(), "himling": self.overflater(sp).get("himling") or "",
                          "hoyde": round(self._himlingshoyde(sp, poly, z0, H), 3), "areal": round(poly.area, 2), "raster": ra, "plater": plater})
        return {"rader": rader}
