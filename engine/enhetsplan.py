# ViddeArch – bruksenhetsplan: hver bruksenhet i etasjen i egen farge med nummer, navn og BRA, og en arealtabell
# (BRA-i, BRA-e, BRA-b) for enhetene i etasjen. Brukes til salgsplaner og arealoversikter.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
FARGER = ["#dbeafe", "#dcfce7", "#fef3c7", "#fce7f3", "#ede9fe", "#ffedd5", "#e0f2fe", "#f1f5f9", "#fee2e2", "#ecfccb"]


class Enhetsplan:
    def enhetsplan_defs(self):
        if self.f is None or not any(z.ObjectType == "BRUKSENHET" for z in self.f.by_type("IfcZone")):
            return []
        ut = []
        for e in self.etasjer():
            et = self.etasje(e["id"])
            if any(self._rom_etasje(r["id"]) == et for b in self.bruksenheter()["enheter"] for r in b["rom"]):
                ut.append({"id": "enhet-" + e["id"], "type": "enhetsplan", "navn": f"Bruksenhetsplan – {e['navn']}", "etasje": e["id"]})
        return ut

    def _rom_etasje(self, gid):
        sp = self.f.by_guid(gid)
        return sp.Decomposes[0].RelatingObject if sp.Decomposes else self._beholder(sp)

    def tegn_enhetsplan(self, etasje_id):
        t = self.tegn_plan(etasje_id, 1.2, False, "")
        et = self.etasje(etasje_id)
        flater, prim = [], list(t["prim"])
        enheter = [b for b in self.bruksenheter()["enheter"] if any(self._rom_etasje(r["id"]) == et for r in b["rom"])]
        for i, b in enumerate(enheter):
            farge = FARGER[i % len(FARGER)]
            b["farge"] = farge
            polys = []
            for r in b["rom"]:
                try:
                    p, _, _ = self._rom_polygon(self.f.by_guid(r["id"]))
                except Exception:
                    p = None
                if p is not None and not p.is_empty:
                    polys.append(p)
                    for g in getattr(p, "geoms", [p]):
                        flater.append({"t": "flate", "ytre": [tuple(q) for q in list(g.exterior.coords)[:-1]], "fyll": farge, "strek0": True, "lag": "sone"})
            if polys:
                # nummeret står øverst i det største rommet, over romteksten
                st = max((g for p in polys for g in getattr(p, "geoms", [p])), key=lambda g: g.area)
                x0_, y0_, x1_, y1_ = st.bounds
                m = type("P", (), {"x": (x0_ + x1_) / 2, "y": y1_ - 1.6})()
                prim.append({"t": "tekst", "p": (m.x, m.y + 0.75), "tekst": b["nummer"], "h": 4.0, "lag": "tekst"})
                prim.append({"t": "tekst", "p": (m.x, m.y + 0.1), "tekst": (f"{b['navn']} · " if b["navn"] else "") + f"BRA {b['BRA']:.1f} m²".replace(".", ","), "h": 2.5, "lag": "tekst"})
        xs = [q[0] for p in prim if p.get("t") == "linje" for q in (p["a"], p["b"])]
        ys = [q[1] for p in prim if p.get("t") == "linje" for q in (p["a"], p["b"])]
        if xs and enheter:
            x0, y = max(xs) + 2.0, max(ys)
            kol = [0.9, 4.0, 5.6, 7.2, 8.8]
            prim.append({"t": "tekst", "p": (x0, y), "tekst": "Bruksenheter", "h": 3.0, "lag": "tekst", "anker": "start"})
            for k, h in zip(kol, ["Nr", "BRA-i", "BRA-e", "BRA-b", "BRA"]):
                prim.append({"t": "tekst", "p": (x0 + k, y - 0.8), "tekst": h, "h": 2.2, "lag": "tekst", "anker": "start"})
            for i, b in enumerate(enheter, 2):
                yy = y - i * 0.75
                flater.append({"t": "flate", "ytre": [(x0, yy), (x0 + 0.6, yy), (x0 + 0.6, yy + 0.45), (x0, yy + 0.45)], "fyll": b["farge"], "lag": "sone"})
                for k, v in zip(kol, [b["nummer"], f"{b['BRA-i']:.1f}", f"{b['BRA-e']:.1f}", f"{b['BRA-b']:.1f}", f"{b['BRA']:.1f}"]):
                    prim.append({"t": "tekst", "p": (x0 + k, yy + 0.05), "tekst": v.replace(".", ","), "h": 2.0, "lag": "tekst", "anker": "start"})
            sum_ = sum(b["BRA"] for b in enheter)
            yy = y - (len(enheter) + 2) * 0.75
            prim.append({"t": "tekst", "p": (x0 + kol[0], yy + 0.05), "tekst": "Sum", "h": 2.0, "lag": "tekst", "anker": "start"})
            prim.append({"t": "tekst", "p": (x0 + kol[4], yy + 0.05), "tekst": f"{sum_:.1f}".replace(".", ","), "h": 2.0, "lag": "tekst", "anker": "start"})
        return {"prim": flater + prim, "navn": f"Bruksenhetsplan – {t.get('navn', '')}".replace("Plan – ", ""), "type": "enhetsplan"}
