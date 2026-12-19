# ViddeArch – hullplan: der rør og kanaler går gjennom vegger, foreslås et hull med klaring rundt (egen standard
# 50 mm på hver side). Forslagene kan gjøres om til utsparinger i veggen med ett trykk, og hullplanen per etasje viser
# hullene med nummer, mål og senterhøyde. Gjelder rette, vannrette rør- og kanalstrekk tegnet i ViddeArch.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

KLASSER = ("IfcDuctSegment", "IfcPipeSegment", "IfcFlowSegment")


class Hullplan:
    def _foringer(self, etasje=None):
        ut = []
        sett = set()
        for k in KLASSER:
            for el in self.f.by_type(k):
                if el.id() in sett:
                    continue
                sett.add(el.id())
                d = uel.get_pset(el, "ViddeArch_VVS") or {}
                if not d.get("Lengde") or not getattr(el, "ObjectPlacement", None):
                    continue
                if etasje is not None and self._beholder(el) != etasje:
                    continue
                m = np.array(upl.get_local_placement(el.ObjectPlacement), float)
                a = m[:3, 3] * self.skala
                u = m[:3, 0] / np.linalg.norm(m[:3, 0])
                rund = (d.get("Form") or "rund") == "rund"
                b = float(d.get("Diameter") or 0.1) if rund else float(d.get("Bredde") or 0.2)
                h = b if rund else float(d.get("Hoyde") or 0.2)
                ut.append({"el": el, "a": a, "b": a + u * float(d["Lengde"]), "u": u, "rund": rund, "bredde": b, "hoyde": h, "system": d.get("System") or ""})
        return ut

    def _laget(self):
        """Hull som allerede er laget, per (føring, vegg)."""
        ut = {}
        for o in self.f.by_type("IfcOpeningElement"):
            d = uel.get_pset(o, "ViddeArch_Hull") or {}
            if d.get("Foring") and d.get("Vegg"):
                ut[(d["Foring"], d["Vegg"])] = o.GlobalId
        return ut

    def hullforslag(self, klaring=0.05):
        from shapely.geometry import LineString, Polygon
        klaring = float(klaring)
        if not (0 <= klaring <= 0.5):
            raise ValueError("Klaringen må være mellom 0 og 500 mm")
        laget = self._laget()
        rader = []
        for e in self.etasjer():
            et = self.etasje(e["id"])
            foringer = self._foringer(et)
            if not foringer:
                continue
            for w in self.f.by_type("IfcWall"):
                if self._beholder(w) != et:
                    continue
                try:
                    pr = self._veggprofil_verden(w)
                    P = Polygon(pr) if pr and len(pr) >= 3 else None
                except Exception:
                    P = None
                if P is None or not P.is_valid:
                    continue
                vm = np.array(upl.get_local_placement(w.ObjectPlacement), float)
                z0 = vm[2][3] * self.skala
                hw = self._vegg_hoyde(w)
                for f in foringer:
                    zc = float(f["a"][2])
                    if not (z0 < zc < z0 + hw) or abs(f["u"][2]) > 0.05:
                        continue
                    snitt = LineString([tuple(f["a"][:2]), tuple(f["b"][:2])]).intersection(P)
                    if snitt.is_empty or snitt.length < 1e-3:
                        continue
                    c = np.array(snitt.centroid.coords[0])
                    lok = np.linalg.inv(vm) @ np.array([c[0] / self.skala, c[1] / self.skala, vm[2][3], 1.0])
                    avstand = float(lok[0]) * self.skala
                    bredde = f["bredde"] + 2 * klaring
                    hoyde = f["hoyde"] + 2 * klaring
                    gid = laget.get((f["el"].GlobalId, w.GlobalId))
                    rader.append({"foring": f["el"].GlobalId, "foringNavn": f["el"].Name or "", "system": f["system"], "vegg": w.GlobalId, "veggNavn": w.Name or "Vegg",
                                  "etasje": e["navn"], "etasjeId": e["id"], "x": round(float(c[0]), 3), "y": round(float(c[1]), 3),
                                  "form": "rund" if f["rund"] else "rektangel", "bredde": round(bredde, 3), "hoyde": round(hoyde, 3),
                                  "avstand": round(avstand, 3), "underkant": round(zc - z0 - hoyde / 2, 3), "senter": round(zc - float(e.get("kote", 0.0)), 3),
                                  "laget": gid is not None, "hull": gid})
        rader.sort(key=lambda r: (r["etasje"], r["y"], r["x"]))
        for i, r in enumerate(rader, 1):
            r["nr"] = f"H{i}"
        return {"rader": rader, "klaring": klaring, "mangler": sum(1 for r in rader if not r["laget"])}

    def lag_hull(self, foringer=None, klaring=0.05):
        """Lager utsparinger for forslagene (alle som mangler, eller bare for de oppgitte føringene)."""
        forslag = [r for r in self.hullforslag(klaring)["rader"] if not r["laget"] and (not foringer or r["foring"] in foringer)]
        if not forslag:
            return {"laget": 0}, set()
        berort, laget = set(), 0
        for r in forslag:
            try:
                res, b = self.utsparing(r["vegg"], r["avstand"], r["bredde"], r["hoyde"], max(0.0, r["underkant"]), r["form"], None, "ute", f"Hull for {r['foringNavn']}".strip())
            except ValueError:
                continue
            ap = self.f.by_guid(res["id"])

            def fn(ap=ap, r=r):
                self._pset(ap, "ViddeArch_Hull", {"Foring": r["foring"], "Vegg": r["vegg"], "System": r["system"]})
                return {}, {ap.GlobalId}
            self.kjor(fn)
            berort |= set(b)
            laget += 1
        return {"laget": laget}, berort

    def hullplan_defs(self):
        if self.f is None or not self._foringer():
            return []
        return [{"id": "hull-" + e["id"], "type": "hullplan", "navn": f"Hullplan – {e['navn']}", "etasje": e["id"]} for e in self.etasjer()]

    def tegn_hullplan(self, etasje_id):
        t = self.tegn_plan(etasje_id, 1.2, False, "")
        prim = list(t["prim"])
        rader = [r for r in self.hullforslag()["rader"] if r["etasjeId"] == etasje_id]
        for r in rader:
            x, y, s = r["x"], r["y"], max(r["bredde"], 0.25) / 2 + 0.08
            farge = "#15803d" if r["laget"] else "#c2410c"
            for a, b in (((x - s, y - s), (x + s, y - s)), ((x + s, y - s), (x + s, y + s)), ((x + s, y + s), (x - s, y + s)), ((x - s, y + s), (x - s, y - s)),
                         ((x - s, y - s), (x + s, y + s)), ((x - s, y + s), (x + s, y - s))):
                prim.append({"t": "linje", "a": a, "b": b, "lag": "rev", "farge": farge})
            mal = f"Ø{round(r['bredde'] * 1000)}" if r["form"] == "rund" else f"{round(r['bredde'] * 1000)}×{round(r['hoyde'] * 1000)}"
            prim.append({"t": "tekst", "p": (x + s + 0.15, y + s + 0.75), "tekst": f"{r['nr']} {mal}", "h": 2.2, "lag": "tekst", "farge": farge, "anker": "start"})
            prim.append({"t": "tekst", "p": (x + s + 0.15, y + s + 0.3), "tekst": f"C+{r['senter']:.2f}".replace(".", ","), "h": 1.8, "lag": "tekst", "farge": farge, "anker": "start"})
        return {"prim": prim, "navn": f"Hullplan – {t.get('navn', '')}".replace("Plan – ", ""), "type": "hullplan"}
