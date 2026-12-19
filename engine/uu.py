# ViddeArch – tilgjengelighetsplan (universell utforming): snusirkler foreslås og plasseres i bad og WC der de får plass,
# og en plan per etasje viser sonene, fri bredde i dørene og rom som mangler snusirkel, grønt for ok og rødt for avvik.
# Regelbasert veiledning med egne tekster, ingen sitater fra forskrift eller veiledning.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import ifcopenshell.util.element as uel

UU_KATEGORIER = ("BAD", "WC")
R = 0.75  # snusirkel Ø1500
OK, AVVIK = "#15803d", "#dc2626"


class UniversellUtforming:
    def _uu_hinder(self, etasje, kote):
        from shapely.geometry import MultiPoint
        deler = [x for x in uel.get_decomposition(etasje) if x.is_a("IfcProduct") and getattr(x, "Representation", None)
                 and not x.is_a("IfcSpace") and not x.is_a("IfcAnnotation") and not x.is_a("IfcOpeningElement")
                 and not x.is_a("IfcSlab") and not x.is_a("IfcCovering") and not x.is_a("IfcDoor")]
        ut = []
        for _, (klasse, v, f, el) in self._nett(deler).items():
            lav = v[v[:, 2] < kote + 0.25]
            if len(f) and len(lav) >= 3:
                fot = MultiPoint([tuple(q) for q in lav[:, :2]]).convex_hull
                if fot.area > 1e-6:
                    ut.append(fot)
        return ut

    def _sirkler_i(self, etasje_id):
        from shapely.geometry import Point
        return [Point(a["punkter"][0]) for a in self.annotasjoner(etasje_id) if a["art"] == "sone" and (a["tekst"] or "").startswith("Ø")]

    def foresla_snusirkler(self):
        """Bad og WC uten snusirkel: hvor en snusirkel Ø1500 får plass fri for vegger og innredning på gulvet, eller at den ikke får plass."""
        from shapely.ops import unary_union, nearest_points
        ut = []
        for s in self.etasjer():
            et = self.etasje(s["id"])
            rom = [(sp, p) for sp, p in self._rom_i(et) if self.sone_info(sp)["kategori"] in UU_KATEGORIER]
            if not rom:
                continue
            hinder = unary_union(self._uu_hinder(et, s["kote"]))
            sirkler = self._sirkler_i(s["id"])
            for sp, poly in rom:
                if any(poly.contains(c) for c in sirkler):
                    continue
                fri = poly.buffer(-R)
                if not hinder.is_empty:
                    fri = fri.difference(hinder.buffer(R))
                navn = sp.LongName or sp.Name or "Rom"
                if fri.is_empty or fri.area < 1e-8:
                    ut.append({"rom": sp.GlobalId, "navn": navn, "etasje": s["id"], "etasjeNavn": s["navn"], "plass": False, "punkt": None})
                    continue
                c = poly.centroid
                q = c if fri.contains(c) else nearest_points(fri, c)[0]
                ut.append({"rom": sp.GlobalId, "navn": navn, "etasje": s["id"], "etasjeNavn": s["navn"], "plass": True, "punkt": [round(q.x, 3), round(q.y, 3)]})
        return {"forslag": ut, "plass": sum(1 for f in ut if f["plass"]), "uten": sum(1 for f in ut if not f["plass"])}

    def plasser_snusirkler(self):
        """Plasserer snusirkel Ø1500 i alle bad og WC der den får plass."""
        f = self.foresla_snusirkler()
        n = 0
        for x in f["forslag"]:
            if x["plass"]:
                self.lagre_annotasjon(x["etasje"], "sone", [tuple(x["punkt"])], "Ø1500")
                n += 1
        return {"plassert": n, "uten": f["uten"], "mangler": [x["navn"] for x in f["forslag"] if not x["plass"]]}

    def tilgjengelighetsplan_defs(self):
        if self.f is None:
            return []
        ut = []
        for e in self.etasjer():
            et = self.etasje(e["id"])
            har_sone = any(a["art"] == "sone" for a in self.annotasjoner(e["id"]))
            har_uu = any(self.sone_info(sp)["kategori"] in UU_KATEGORIER for sp, _ in self._rom_i(et))
            if har_sone or har_uu:
                ut.append({"id": "uu-" + e["id"], "type": "tilgjengelighetsplan", "navn": f"Tilgjengelighetsplan – {e['navn']}", "etasje": e["id"]})
        return ut

    def tegn_tilgjengelighetsplan(self, etasje_id, skala=50):
        from shapely.geometry import Point
        t = self.tegn_plan(etasje_id, 1.2, False, "")
        prim, flater = list(t["prim"]), []
        s = next(x for x in self.etasjer() if x["id"] == etasje_id)
        et = self.etasje(etasje_id)
        try:
            from regelkontroll import REGELSETT
            rs = REGELSETT[self.regelsett()]
        except Exception:
            rs = {"dorbredde": 0.86, "dor_karm": 0.10}
        soner = {x["id"]: x for x in self.sjekk_soner()["soner"]}
        n_ok = n_avvik = 0
        for a in self.annotasjoner(etasje_id):
            if a["art"] != "sone":
                continue
            ok = soner.get(a["id"], {}).get("ok", True)
            n_ok, n_avvik = n_ok + ok, n_avvik + (not ok)
            pts = a["punkter"]
            if (a["tekst"] or "").startswith("Ø"):
                g = Point(pts[0]).buffer(float(a["tekst"][1:]) / 2000.0, 48)
            elif len(pts) >= 3:
                from shapely.geometry import Polygon
                g = Polygon(pts)
            elif len(pts) == 2:
                from shapely.geometry import box
                g = box(min(pts[0][0], pts[1][0]), min(pts[0][1], pts[1][1]), max(pts[0][0], pts[1][0]), max(pts[0][1], pts[1][1]))
            else:
                continue
            flater.append({"t": "flate", "ytre": [tuple(q) for q in list(g.exterior.coords)[:-1]], "fyll": "#bbf7d0" if ok else "#fecaca", "opasitet": 0.6, "lag": "sone"})
            c = g.centroid
            prim.append({"t": "tekst", "p": (c.x, g.bounds[1] + 0.15), "tekst": a["tekst"] + ("" if ok else " !"), "h": 2.0, "lag": "tekst", "farge": OK if ok else AVVIK})
        sirkler = self._sirkler_i(etasje_id)
        mangler = 0
        for sp, poly in self._rom_i(et):
            if self.sone_info(sp)["kategori"] in UU_KATEGORIER and not any(poly.contains(c) for c in sirkler):
                mangler += 1
                c = poly.representative_point()
                prim.append({"t": "tekst", "p": (c.x, c.y - 0.9), "tekst": "Mangler snusirkel", "h": 2.0, "lag": "tekst", "farge": AVVIK})
        d_ok = d_avvik = 0
        for d in uel.get_decomposition(et):
            if not d.is_a("IfcDoor") or not d.OverallWidth:
                continue
            fri = self.tilm(d.OverallWidth) - rs["dor_karm"]
            ok = fri >= rs["dorbredde"] - 1e-4
            d_ok, d_avvik = d_ok + ok, d_avvik + (not ok)
            try:
                c = self._fotavtrykk_av(d).centroid
            except Exception:
                continue
            prim.append({"t": "tekst", "p": (c.x, c.y + 0.35), "tekst": f"fri {round(fri * 1000)}", "h": 1.8, "lag": "tekst", "farge": OK if ok else AVVIK})
        mm = float(skala or 50) / 1000.0
        xs = [q[0] for p in prim if p.get("t") == "linje" for q in (p["a"], p["b"])]
        ys = [q[1] for p in prim if p.get("t") == "linje" for q in (p["a"], p["b"])]
        if xs:
            x0, y = max(xs) + 15 * mm, max(ys)
            rader = [("Tilgjengelighet", None), (f"Frie soner: {n_ok}", OK), (f"Soner med hinder: {n_avvik}", AVVIK if n_avvik else OK),
                     (f"Bad/WC uten snusirkel: {mangler}", AVVIK if mangler else OK),
                     (f"Dører fri bredde ≥ {round(rs['dorbredde'] * 1000)}: {d_ok}", OK), (f"Dører smalere: {d_avvik}", AVVIK if d_avvik else OK)]
            for i, (tx, fa) in enumerate(rader):
                prim.append({"t": "tekst", "p": (x0, y - i * 6 * mm), "tekst": tx, "h": 3.0 if fa is None else 2.2, "lag": "tekst", "anker": "start", **({"farge": fa} if fa else {})})
        return {"prim": flater + prim, "navn": f"Tilgjengelighetsplan – {s['navn']}", "type": "tilgjengelighetsplan",
                "telling": {"soner": n_ok, "hinder": n_avvik, "mangler": mangler, "dorOk": d_ok, "dorSmal": d_avvik}}
