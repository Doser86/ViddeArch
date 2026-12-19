# ViddeArch – arealplan (NS 3940): rommene i etasjen i farger etter arealtype (BRA-i, BRA-e, BRA-b, ALH) med
# måleverdig areal, og en tabell med sum per arealtype for etasjen.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
FARGER = {"BRA-i": "#dbeafe", "BRA-e": "#fef3c7", "BRA-b": "#dcfce7", "ALH": "#e5e7eb"}
NAVN = {"BRA-i": "Internt bruksareal", "BRA-e": "Eksternt bruksareal", "BRA-b": "Innglasset balkong", "ALH": "Areal under lav himling"}


class Arealplan:
    def arealplan_defs(self):
        if self.f is None or not self.alle("IfcSpace"):
            return []
        ut = []
        for e in self.etasjer():
            if self._rom_i(self.etasje(e["id"])):
                ut.append({"id": "areal-" + e["id"], "type": "arealplan", "navn": f"Arealplan – {e['navn']}", "etasje": e["id"]})
        return ut

    def tegn_arealplan(self, etasje_id, skala=100):
        t = self.tegn_plan(etasje_id, 1.2, False, "")
        prim, flater = list(t["prim"]), []
        try:
            und = self._takundersider()
        except Exception:
            und = None
        sum_ = {k: 0.0 for k in FARGER}
        for sp, poly in self._rom_i(self.etasje(etasje_id)):
            at = self.sone_info(sp)["arealtype"]
            at = at if at in FARGER else "BRA-i"
            try:
                m = self.maleverdig(sp, und)
            except Exception:
                m = None
            bra = float(m["BRA"]) if m else float(poly.area)
            alh = float(m.get("ALH") or 0.0) if m else 0.0
            if at == "ALH":
                sum_["ALH"] += bra + alh
            else:
                sum_[at] += bra
                sum_["ALH"] += alh
            for g in getattr(poly, "geoms", [poly]):
                flater.append({"t": "flate", "ytre": [tuple(q) for q in list(g.exterior.coords)[:-1]], "fyll": FARGER[at], "strek0": True, "lag": "sone"})
            c = poly.representative_point()
            prim.append({"t": "tekst", "p": (c.x, c.y - 1.1), "tekst": f"{at} {bra:.1f} m²".replace(".", ","), "h": 2.2, "lag": "tekst"})
        mm = float(skala or 100) / 1000.0
        xs = [q[0] for p in prim if p.get("t") == "linje" for q in (p["a"], p["b"])]
        ys = [q[1] for p in prim if p.get("t") == "linje" for q in (p["a"], p["b"])]
        if xs:
            x0, y = max(xs) + 15 * mm, max(ys)
            prim.append({"t": "tekst", "p": (x0, y), "tekst": "Arealer (NS 3940)", "h": 3.0, "lag": "tekst", "anker": "start"})
            for i, k in enumerate(FARGER, 1):
                yy = y - i * 6 * mm
                flater.append({"t": "flate", "ytre": [(x0, yy), (x0 + 5 * mm, yy), (x0 + 5 * mm, yy + 3.5 * mm), (x0, yy + 3.5 * mm)], "fyll": FARGER[k], "lag": "sone"})
                prim.append({"t": "tekst", "p": (x0 + 7 * mm, yy + 0.5 * mm), "tekst": f"{k} – {NAVN[k]}", "h": 2.2, "lag": "tekst", "anker": "start"})
                prim.append({"t": "tekst", "p": (x0 + 75 * mm, yy + 0.5 * mm), "tekst": f"{sum_[k]:.1f} m²".replace(".", ","), "h": 2.2, "lag": "tekst", "anker": "start"})
            yy = y - 5 * 6 * mm
            bra = sum_["BRA-i"] + sum_["BRA-e"] + sum_["BRA-b"]
            prim.append({"t": "tekst", "p": (x0 + 7 * mm, yy + 0.5 * mm), "tekst": "BRA i etasjen", "h": 2.2, "lag": "tekst", "anker": "start"})
            prim.append({"t": "tekst", "p": (x0 + 75 * mm, yy + 0.5 * mm), "tekst": f"{bra:.1f} m²".replace(".", ","), "h": 2.2, "lag": "tekst", "anker": "start"})
        return {"prim": flater + prim, "navn": f"Arealplan – {t.get('navn', '')}".replace("Plan – ", ""), "type": "arealplan", "summer": {k: round(v, 1) for k, v in sum_.items()}}
