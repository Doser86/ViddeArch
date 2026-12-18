"""Automatisk målsetting (som «Utvendig målsetting» og «Innvendig målsetting» i ArchiCAD).

Utvendig: rundt bygget på hver side legges tre målkjeder utenfor fasaden:
  1. åpninger – vegghjørner og kantene på dører og vinduer i veggene som vender mot siden
  2. hjørner – alle sprang i fasaden
  3. totalt – hele lengden
Innvendig: én kjede gjennom et valgt punkt, vinkelrett på en linje, som måler alle veggflater den krysser.

Målene lages som vanlige assosiative mål, så de følger veggene når de flyttes og kan redigeres og slettes én og én.
Alle mål fra én kjøring samles i en gruppe, så hele målsettingen kan lages på nytt eller fjernes samlet."""
import math

import numpy as np
import ifcopenshell.util.element as uel


class Automaal:
    # ---------- hjelpere ----------
    def _fotavtrykk_vegg(self, w):
        from shapely.geometry import Polygon, MultiPoint
        try:
            c = self._veggprofil(w)
            if c is not None:
                o, ax, ay = self._veggramme(w)
                pts = [((o + ax * px + ay * py) * self.skala).tolist() for px, py in self._profilpunkter(c)]
                if len(pts) >= 3:
                    p = Polygon(pts)
                    if p.is_valid and p.area > 1e-6:
                        return p
        except Exception:
            pass
        mh = self._mesh(w)
        if not mh:
            return None
        h = MultiPoint([tuple(q) for q in mh[0][:, :2]]).convex_hull
        return h if h.geom_type == "Polygon" else None

    def _vegger_i_etasje(self, etasje_id):
        e = self.etasje(etasje_id)
        return [x for x in uel.get_decomposition(e) if x.is_a("IfcWall")]

    @staticmethod
    def _hovedretning(poly):
        """Byggets hovedretning: lengste side av det minste omsluttende rektangelet."""
        r = poly.minimum_rotated_rectangle
        c = list(r.exterior.coords)
        beste = max(zip(c, c[1:]), key=lambda s: math.dist(s[0], s[1]))
        v = math.atan2(beste[1][1] - beste[0][1], beste[1][0] - beste[0][0])
        # hold vinkelen mellom -45 og 45 grader, så «sør» er nederst i planen for et bygg som står rett
        while v > math.pi / 4:
            v -= math.pi / 2
        while v <= -math.pi / 4:
            v += math.pi / 2
        return v

    # ---------- utvendig ----------
    def automaal_utvendig(self, etasje_id, sider=None, kjeder=None, avstand=1.0, mellomrom=0.6, erstatt=True):
        """Lager målkjeder rundt bygget i etasjen. sider: liste av 'sor', 'nord', 'vest', 'ost' (standard alle).
        kjeder: 'aapninger', 'hjorner', 'total' (standard alle). avstand: fra fasaden til første kjede (m)."""
        from shapely.geometry import LineString, Point
        from shapely.ops import unary_union
        sider = sider or ["sor", "nord", "vest", "ost"]
        kjeder = kjeder or ["aapninger", "hjorner", "total"]
        vegger = self._vegger_i_etasje(etasje_id)
        fot = {w.GlobalId: self._fotavtrykk_vegg(w) for w in vegger}
        fot = {k: v for k, v in fot.items() if v is not None}
        if not fot:
            raise ValueError("Etasjen har ingen vegger å måle")
        samlet = unary_union(list(fot.values())).buffer(0.002).buffer(-0.002)
        if samlet.geom_type == "MultiPolygon":
            samlet = max(samlet.geoms, key=lambda g: g.area)
        theta = self._hovedretning(samlet)
        U = np.array([math.cos(theta), math.sin(theta)])
        V = np.array([-U[1], U[0]])
        ring = list(samlet.exterior.coords)[:-1]
        alle_uv = np.array([[np.dot(p, U), np.dot(p, V)] for p in ring])
        umin, umax = alle_uv[:, 0].min(), alle_uv[:, 0].max()
        vmin, vmax = alle_uv[:, 1].min(), alle_uv[:, 1].max()
        stor = max(umax - umin, vmax - vmin) + 10

        def til_xy(u, v):
            return (U * u + V * v).tolist()

        def synlig(p, retning):
            """Er punktet synlig fra siden? Strålen utover må ikke gå gjennom eller langs bygget."""
            q = np.array(p, float)
            linje = LineString([q.tolist(), (q + retning * stor).tolist()])
            x = linje.intersection(samlet)
            return x.is_empty or x.length < 0.005

        # åpninger: (vegg, åpningens kanter langs veggen og midtpunkt)
        aapn = []
        for w in vegger:
            if w.GlobalId not in fot:
                continue
            o, ax, ay = self._veggramme(w)
            akse = ax / (np.linalg.norm(ax) or 1.0)
            for rel in getattr(w, "HasOpenings", []) or []:
                mh = self._mesh(rel.RelatedOpeningElement)
                if mh:
                    aapn.append((w.GlobalId, akse, mh[0][:, :2]))
        oppsett = {"sor": (np.array([0.0, -1.0]), "u"), "nord": (np.array([0.0, 1.0]), "u"),
                   "vest": (np.array([-1.0, 0.0]), "v"), "ost": (np.array([1.0, 0.0]), "v")}
        laget = []

        def fn():
            gruppe = self._automaal_gruppe(etasje_id, "utvendig", erstatt)
            for side in sider:
                if side not in oppsett:
                    continue
                lok, akse = oppsett[side]
                retning = U * lok[0] + V * lok[1]   # utover fra fasaden, i verden
                langs = U if akse == "u" else V
                # punkter som er synlige fra denne siden: hjørnene i ytterkonturen
                hj = [np.array(p) for p in ring if synlig(p, retning)]
                if len(hj) < 2:
                    continue
                t = lambda q: float(np.dot(q, langs))
                ytterst = max(float(np.dot(q, retning)) for q in hj)
                basis = ytterst + avstand

                def kjede(punkter, nr):
                    punkter = sorted(punkter, key=t)
                    ut = [punkter[0]]
                    for q in punkter[1:]:
                        if t(q) - t(ut[-1]) > 0.005:
                            ut.append(q)
                    if len(ut) < 2:
                        return
                    off = basis + nr * mellomrom
                    midt = (t(ut[0]) + t(ut[-1])) / 2
                    plass = langs * midt + retning * off
                    pts = [q.tolist() for q in ut] + [plass.tolist()]
                    r = self.lagre_annotasjon(etasje_id, "maal", pts, ekstra={"Retning": f"{langs[0]:.6f},{langs[1]:.6f}", "Auto": side})
                    a = self.f.by_guid(r["id"])
                    self._legg_i_gruppe(a, gruppe)
                    laget.append(r["id"])

                nr = 0
                if "aapninger" in kjeder:
                    pk = list(hj)
                    for gid, akse, vs in aapn:
                        if abs(float(akse @ langs)) < 0.97:
                            continue   # veggen står ikke parallelt med denne fasaden
                        ts = vs @ langs
                        midt = vs.mean(axis=0)
                        # ytterflaten til veggen der åpningen sitter, sett fra siden
                        snitt = LineString([(midt - retning * stor).tolist(), (midt + retning * stor).tolist()]).intersection(fot[gid])
                        if snitt.is_empty:
                            continue
                        flate = max((np.array(c[:2]) for g in getattr(snitt, "geoms", [snitt]) for c in g.coords), key=lambda c: float(c @ retning))
                        if not synlig(flate + langs * 0.0, retning):
                            continue
                        dv = float(flate @ retning)
                        for tv in (ts.min(), ts.max()):
                            pk.append(langs * tv + retning * dv)
                    if len({round(t(q), 3) for q in pk}) > len({round(t(q), 3) for q in hj}):
                        kjede(pk, nr)
                        nr += 1
                unike = sorted({round(t(q), 3) for q in hj})
                if "hjorner" in kjeder and len(unike) > 2:
                    kjede(hj, nr)
                    nr += 1
                if "total" in kjeder:
                    kjede([min(hj, key=t), max(hj, key=t)], nr)
            return {"antall": len(laget), "ids": laget}, set()
        return self.kjor(fn)[0]

    # ---------- innvendig ----------
    def automaal_innvendig(self, etasje_id, p1, p2, erstatt=False):
        """Én målkjede langs linjen p1–p2 som måler alle veggflater linjen krysser (romdimensjoner og veggtykkelser)."""
        from shapely.geometry import LineString
        vegger = self._vegger_i_etasje(etasje_id)
        linje = LineString([p1[:2], p2[:2]])
        a = np.array(p1[:2], float)
        b = np.array(p2[:2], float)
        L = float(np.linalg.norm(b - a))
        if L < 0.1:
            raise ValueError("Linjen er for kort")
        u = (b - a) / L
        pts = []
        for w in vegger:
            f = self._fotavtrykk_vegg(w)
            if f is None:
                continue
            x = linje.intersection(f)
            if x.is_empty:
                continue
            geoms = getattr(x, "geoms", [x])
            for g in geoms:
                for c in getattr(g, "coords", []):
                    pts.append(np.array(c[:2]))
        if len(pts) < 2:
            raise ValueError("Linjen krysser ingen vegger. Tegn den gjennom rommene du vil måle.")
        pts.sort(key=lambda q: float(np.dot(q - a, u)))
        n = np.array([-u[1], u[0]])
        plass = (pts[0] + pts[-1]) / 2 + n * 0.0

        def fn():
            gruppe = self._automaal_gruppe(etasje_id, "innvendig", erstatt)
            r = self.lagre_annotasjon(etasje_id, "maal", [q.tolist() for q in pts] + [plass.tolist()],
                                      ekstra={"Retning": f"{u[0]:.6f},{u[1]:.6f}", "Auto": "innvendig"})
            self._legg_i_gruppe(self.f.by_guid(r["id"]), gruppe)
            return {"antall": 1, "ids": [r["id"]]}, set()
        return self.kjor(fn)[0]

    # ---------- gruppe ----------
    def _automaal_gruppe(self, etasje_id, art, erstatt):
        import ifcopenshell.api as api
        e = self.etasje(etasje_id)
        navn = f"Automål {art} – {e.Name}"
        g = next((x for x in self.f.by_type("IfcGroup") if x.Name == navn and (uel.get_pset(x, "ViddeArch_Automaal") or {}).get("Etasje") == e.GlobalId), None)
        if g is not None and erstatt:
            gamle = [o for rel in (g.IsGroupedBy or []) for o in rel.RelatedObjects]
            if gamle:
                self.slett([o.GlobalId for o in gamle])
        if g is None:
            g = api.run("group.add_group", self.f, name=navn)
            self._pset(g, "ViddeArch_Automaal", {"Etasje": e.GlobalId, "Art": art})
        return g

    def _legg_i_gruppe(self, a, g):
        import ifcopenshell.api as api
        api.run("group.assign_group", self.f, products=[a], group=g)
