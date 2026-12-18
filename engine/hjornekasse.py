"""Hjørnekasser og hjørnelister på kledde vegger – som en enkel funksjon med ett klikk.

Utvendige hjørner får to bord som overlapper: bordet på den ene siden dekker endeveden til bordet på den andre,
slik at synlig bredde blir lik fra begge sider (vanlig norsk utførelse, f.eks. 23 × 123 + 23 × 98 som begge viser 123).
Innvendige hjørner kan få en kvadratisk hjørnelist. Kassene følger veggene i høyden (fra underkant til overkant av veggen
ved hjørnet). Alle kasser i en etasje samles i en gruppe, så de kan lages på nytt med nye mål eller fjernes samlet."""
import math

import numpy as np
import ifcopenshell.api as api
import ifcopenshell.util.element as uel


def _kr(a, b):
    return float(a[0] * b[1] - a[1] * b[0])

FARGER = {"hvit": (0.95, 0.95, 0.93), "svart": (0.12, 0.12, 0.12), "gra": (0.55, 0.56, 0.57), "natur": (0.80, 0.66, 0.46),
          "rod": (0.55, 0.16, 0.12), "antrasitt": (0.24, 0.25, 0.27)}


def _boks(fot, z0, z1):
    """Prisme fra et 4-kantet fotavtrykk (mot klokka) mellom z0 og z1."""
    V = [[x, y, z0] for x, y in fot] + [[x, y, z1] for x, y in fot]
    F = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7]]
    for i in range(4):
        j = (i + 1) % 4
        F += [[i, j, j + 4], [i, j + 4, i + 4]]
    return V, F


class Hjornekasser:
    def hjornekasser(self, etasje_id, bredde=0.123, tykkelse=0.023, farge="hvit", innvendige=False, list_mal=0.034, ids=None):
        """Lager hjørnekasser på alle utvendige hjørner i etasjen (eller bare der valgte vegger møtes).
        bredde = synlig bredde (m) på hver side, tykkelse (m). Kjører du på nytt, erstattes kassene i etasjen."""
        from shapely.ops import unary_union
        if not (0.03 <= float(bredde) <= 0.4):
            raise ValueError("Bredden på hjørnekassen må være mellom 30 og 400 mm")
        if not (0.01 <= float(tykkelse) <= 0.08):
            raise ValueError("Tykkelsen på hjørnekassen må være mellom 10 og 80 mm")
        e = self.etasje(etasje_id)
        vegger = [x for x in uel.get_decomposition(e) if x.is_a("IfcWall")]
        if ids:
            valgt = set(ids)
            vegger_sett = [w for w in vegger if w.GlobalId in valgt]
        else:
            vegger_sett = vegger
        fot = {}
        hoyde = {}
        for w in vegger:
            f = self._fotavtrykk_vegg(w)
            mh = self._mesh(w)
            if f is None or not mh:
                continue
            fot[w.GlobalId] = f
            hoyde[w.GlobalId] = (float(mh[0][:, 2].min()), float(mh[0][:, 2].max()))
        if not fot:
            raise ValueError("Etasjen har ingen vegger å sette hjørnekasser på")
        samlet = unary_union(list(fot.values())).buffer(0.002, join_style=2).buffer(-0.002, join_style=2)
        polys = list(getattr(samlet, "geoms", [samlet]))
        valgte_fot = unary_union([fot[w.GlobalId] for w in vegger_sett if w.GlobalId in fot]) if ids else None
        t = float(tykkelse)
        b = float(bredde)
        hjorner = []   # (punkt, retning1, retning2, utvendig)
        for poly in polys:
            ringer = [poly.exterior] + list(poly.interiors)
            for nr, ring in enumerate(ringer):
                c = [np.array(p) for p in list(ring.coords)[:-1]]
                # rydd bort punkter som ligger på rett linje
                rene = []
                for i in range(len(c)):
                    a_, p_, n_ = c[i - 1], c[i], c[(i + 1) % len(c)]
                    if abs(_kr(p_ - a_, n_ - p_)) > 1e-6:
                        rene.append(p_)
                c = rene
                if len(c) < 3:
                    continue
                ccw = ring.is_ccw
                for i in range(len(c)):
                    a_, p_, n_ = c[i - 1], c[i], c[(i + 1) % len(c)]
                    kryss = _kr(p_ - a_, n_ - p_)
                    konveks = (kryss > 0) == ccw
                    if nr > 0:
                        continue  # hull i omrisset er innsiden av bygget (gårdsrom): hopp over
                    hjorner.append((p_, a_, n_, konveks, ccw))
        if valgte_fot is not None:
            hjorner = [h for h in hjorner if valgte_fot.buffer(0.01).contains(__import__("shapely.geometry", fromlist=["Point"]).Point(h[0]))]
        if not any(h[3] for h in hjorner) and not innvendige:
            raise ValueError("Fant ingen utvendige hjørner. Hjørnekasser settes der to yttervegger møtes.")
        rgb = FARGER.get(farge, FARGER["hvit"])

        def hoyde_ved(p):
            from shapely.geometry import Point
            z = [hoyde[g] for g, f in fot.items() if f.buffer(0.01).contains(Point(p))]
            if not z:
                return None
            return min(a for a, _ in z), max(b_ for _, b_ in z)

        def utover(d, ccw):
            # normalen ut av bygget for en kant med retning d
            n = np.array([d[1], -d[0]]) if ccw else np.array([-d[1], d[0]])
            return n

        def fn():
            gruppe, fjernet = self._hk_gruppe(e)
            laget = []
            for p, a_, n_, konveks, ccw in hjorner:
                zz = hoyde_ved(p)
                if zz is None:
                    continue
                z0, z1 = zz
                d1 = (p - a_) / np.linalg.norm(p - a_)      # kanten inn mot hjørnet
                d2 = (n_ - p) / np.linalg.norm(n_ - p)      # kanten ut fra hjørnet
                m1, m2 = utover(d1, ccw), utover(d2, ccw)
                deler = []
                if konveks:
                    # bord A på kant 1 dekker endeveden til bord B på kant 2: A er t bredere
                    A = [p + d1 * t, p - d1 * b, p - d1 * b + m1 * t, p + d1 * t + m1 * t]
                    B = [p, p + d2 * b, p + d2 * b + m2 * t, p + m2 * t]
                    deler = [A, B]
                    navn = "Hjørnekasse"
                elif innvendige:
                    L = float(list_mal)
                    # list i innvendig hjørne: kvadrat inn i vinkelen
                    q = p + m1 * L + m2 * L
                    deler = [[p, p + m1 * L, q, p + m2 * L]]
                    navn = "Hjørnelist"
                if not deler:
                    continue
                V, F = [], []
                for fp in deler:
                    fp = [tuple(map(float, x)) for x in fp]
                    # sørg for at fotavtrykket går mot klokka
                    areal = sum(fp[i][0] * fp[(i + 1) % 4][1] - fp[(i + 1) % 4][0] * fp[i][1] for i in range(4))
                    if areal < 0:
                        fp = fp[::-1]
                    v, f = _boks(fp, z0, z1)
                    F += [[i + len(V) for i in tri] for tri in f]
                    V += v
                el = api.run("root.create_entity", self.f, ifc_class="IfcCovering", name=navn)
                el.PredefinedType = "USERDEFINED"
                el.ObjectType = "HJORNEKASSE" if konveks else "HJORNELIST"
                rep = api.run("geometry.add_mesh_representation", self.f, context=self.body, vertices=[V], faces=[F])
                try:
                    api.run("style.assign_item_style", self.f, item=rep.Items[0], style=self._overflatestil(f"Hjørnekasse {farge}", rgb))
                except Exception:
                    pass
                api.run("geometry.assign_representation", self.f, product=el, representation=rep)
                self._plasser_si(el, np.eye(4))
                api.run("spatial.assign_container", self.f, relating_structure=e, products=[el])
                self._sett_materiale(el, f"Trelast, malt {farge}" if farge != "natur" else "Trelast", "wood", rgb)
                self._pset(el, "ViddeArch_Hjornekasse", {"Bredde": b, "Tykkelse": t, "Farge": farge, "Hoyde": z1 - z0})
                api.run("group.assign_group", self.f, products=[el], group=gruppe)
                laget.append(el.GlobalId)
            return {"antall": len(laget), "ids": laget}, set(laget) | fjernet
        return self.kjor(fn)

    def _hk_gruppe(self, e):
        navn = f"Hjørnekasser – {e.Name}"
        g = next((x for x in self.f.by_type("IfcGroup") if (uel.get_pset(x, "ViddeArch_Hjornekasser") or {}).get("Etasje") == e.GlobalId), None)
        if g is not None:
            gamle = [o.GlobalId for rel in (g.IsGroupedBy or []) for o in rel.RelatedObjects]
            if gamle:
                self.slett(gamle)
            return g, set(gamle)
        g = api.run("group.add_group", self.f, name=navn)
        self._pset(g, "ViddeArch_Hjornekasser", {"Etasje": e.GlobalId})
        return g, set()

    def fjern_hjornekasser(self, etasje_id):
        e = self.etasje(etasje_id)

        def fn():
            g = next((x for x in self.f.by_type("IfcGroup") if (uel.get_pset(x, "ViddeArch_Hjornekasser") or {}).get("Etasje") == e.GlobalId), None)
            ids = [o.GlobalId for rel in ((g.IsGroupedBy or []) if g else []) for o in rel.RelatedObjects]
            if ids:
                self.slett(ids)
            return {"antall": len(ids), "ids": ids}, set(ids)
        return self.kjor(fn)
