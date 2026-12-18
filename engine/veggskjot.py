"""Veggskjøter i hjørner (L-skjøt) slik vegger faktisk bygges: ingen gjæring. Den ene veggen går gjennom til
utsiden av den andre, og den andre butter mot innsiden av den gjennomgående. Standard er at veggen som ble tegnet
først går gjennom; det kan byttes per hjørne.

I tegningen fordeles hjørneruten etter sjiktenes rekkefølge fra utsiden: kledning, vindsperre og utvendig isolasjon
går rundt hjørnet, kjernene møtes (den gjennomgående vinner), og innvendige plater butter i det indre hjørnet."""
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl
import ifcopenshell.util.representation as urep

API = ifcopenshell.api.run
MERKE = "GJENNOM:"


def _basis_solid(item):
    while item is not None and item.is_a("IfcBooleanResult"):
        item = item.FirstOperand
    return item if item is not None and item.is_a("IfcExtrudedAreaSolid") else None


class Veggskjot:
    def _l_skjoter(self, w):
        """[(ende, annen vegg, relasjon)] for hjørneskjøter der veggen w møter en annen vegg med enden sin."""
        ut = []
        for rel in self.f.by_type("IfcRelConnectsPathElements"):
            a, b = rel.RelatingElement, rel.RelatedElement
            ta, tb = rel.RelatingConnectionType, rel.RelatedConnectionType
            if ta not in ("ATSTART", "ATEND") or tb not in ("ATSTART", "ATEND"):
                continue
            if a == w:
                ut.append((ta, b, rel))
            elif b == w:
                ut.append((tb, a, rel))
        return ut

    def _gjennomgaende(self, rel):
        """Veggen som går gjennom i hjørnet: valgt av brukeren, ellers veggen som ble tegnet først."""
        d = rel.Description or ""
        if d.startswith(MERKE):
            gid = d[len(MERKE):]
            for el in (rel.RelatingElement, rel.RelatedElement):
                if el.GlobalId == gid:
                    return el
        return rel.RelatedElement

    def _veggprofil(self, w):
        body = urep.get_representation(w, "Model", "Body", "MODEL_VIEW")
        if not body:
            return None
        for it in body.Items:
            s = _basis_solid(it)
            if s is not None and s.SweptArea.is_a("IfcArbitraryClosedProfileDef"):
                c = s.SweptArea.OuterCurve
                if c.is_a("IfcIndexedPolyCurve") and c.Points.is_a("IfcCartesianPointList2D"):
                    return c
                if c.is_a("IfcPolyline"):
                    return c
        return None

    @staticmethod
    def _profilpunkter(c):
        if c.is_a("IfcIndexedPolyCurve"):
            return [tuple(p[:2]) for p in c.Points.CoordList]
        pts = [tuple(p.Coordinates[:2]) for p in c.Points]
        if len(pts) > 1 and np.allclose(pts[0], pts[-1]):
            pts = pts[:-1]
        return pts

    def _sett_profilpunkter(self, c, pts):
        if c.is_a("IfcIndexedPolyCurve"):
            c.Points = self.f.createIfcCartesianPointList2D([tuple(map(float, p)) for p in pts])
            c.Segments = None
        else:
            ny = [self.f.createIfcCartesianPoint(tuple(map(float, p))) for p in pts]
            c.Points = ny + [ny[0]]

    def _veggramme(self, w):
        m = upl.get_local_placement(w.ObjectPlacement)
        return m[:2, 3].astype(float), m[:2, 0].astype(float), m[:2, 1].astype(float)

    def _butt_profil(self, w):
        """Bygger hjørnene til veggen som butt-skjøter (ingen gjæring) – i filens enheter, i veggens eget koordinatsystem."""
        if uel.get_pset(w, "ViddeArch_Bue"):
            return False
        skjoter = self._l_skjoter(w)
        if not skjoter:
            return False
        c = self._veggprofil(w)
        if c is None:
            return False
        pts = self._profilpunkter(c)
        if len(pts) != 4:
            return False  # profilen er formet på annen måte (avrundet, strukket mot tak …) – la den være
        ys = sorted({round(p[1], 6) for p in pts})
        if len(ys) != 2:
            return False
        y0, y1 = ys
        side = {}
        for yf in (y0, y1):
            xs = [p[0] for p in pts if abs(p[1] - yf) < 1e-5]
            if len(xs) != 2:
                return False
            side[yf] = [min(xs), max(xs)]
        O, X, Y = self._veggramme(w)
        endret = False
        for ende, annen, rel in skjoter:
            ca = self._veggprofil(annen)
            if ca is None:
                continue
            ays = [p[1] for p in self._profilpunkter(ca)]
            O2, X2, Y2 = self._veggramme(annen)
            nev = float(X @ Y2)
            if abs(nev) < 1e-6:
                continue  # parallelle vegger – ingen hjørne
            gjennom = self._gjennomgaende(rel) == w
            for yf in (y0, y1):
                kandidater = []
                for cf in (min(ays), max(ays)):
                    s = (cf - float((O + Y * yf - O2) @ Y2)) / nev
                    kandidater.append(s)
                i = 0 if ende == "ATSTART" else 1
                # start: gjennomgående går lengst ut (minste s), buttende stopper ved nærmeste flate (største s); slutt: motsatt
                if ende == "ATSTART":
                    s_ny = min(kandidater) if gjennom else max(kandidater)
                else:
                    s_ny = max(kandidater) if gjennom else min(kandidater)
                if abs(s_ny - side[yf][i]) > 1e-6:
                    side[yf][i] = s_ny
                    endret = True
        if not endret:
            return False
        nye = [(side[y0][0], y0), (side[y0][1], y0), (side[y1][1], y1), (side[y1][0], y1)]
        if any(side[yf][1] - side[yf][0] <= 1e-3 for yf in (y0, y1)):
            return False
        self._sett_profilpunkter(c, nye)
        return True

    def bytt_gjennomgaende(self, gid, punkt=None):
        """Bytter hvilken vegg som går gjennom i hjørnet nærmest punktet (eller i veggens eneste hjørne)."""
        try:
            w = self.f.by_guid(gid)
        except RuntimeError:
            raise ValueError("Veggen finnes ikke lenger") from None
        if not w.is_a("IfcWall"):
            raise ValueError("Velg en vegg som møter en annen vegg i et hjørne")
        skjoter = self._l_skjoter(w)
        if not skjoter:
            raise ValueError("Veggen møter ingen annen vegg i et hjørne. Tegn veggene så endepunktene møtes.")
        a = self._vegg_akse(w)
        if punkt is not None and a is not None and len(skjoter) > 1:
            p = np.array(punkt[:2], float)
            skjoter.sort(key=lambda s: float(np.linalg.norm(p - np.array((a[0] if s[0] == "ATSTART" else a[1])[:2], float))))
        ende, annen, rel = skjoter[0]

        def fn():
            naa = self._gjennomgaende(rel)
            ny = annen if naa == w else w
            rel.Description = MERKE + ny.GlobalId
            for v in (w, annen):
                self._regenerer_vegg(v)
            return {"gjennomgaende": ny.GlobalId}, {w.GlobalId, annen.GlobalId}
        return self.kjor(fn)

    # ---------- tegningen: sjiktene i hjørneruten ----------
    def _l_hjorner_sjikt(self, vegger):
        """Fordeler hjørneruten mellom veggene etter sjiktenes rekkefølge fra utsiden (se modulteksten)."""
        if len(vegger) < 2:
            return vegger
        idx = {gid: i for i, (_, _, _, gid) in enumerate(vegger)}
        polys = [list(v) for v in vegger]
        sett = set()
        for i, (el, _, _, gid) in enumerate(vegger):
            if el is None:
                continue
            for ende, annen, rel in self._l_skjoter(el):
                j = idx.get(annen.GlobalId)
                if j is None or rel.id() in sett or self._gjennomgaende(rel) != el:
                    continue
                sett.add(rel.id())
                if uel.get_pset(el, "ViddeArch_Bue") or uel.get_pset(annen, "ViddeArch_Bue"):
                    continue
                try:
                    self._fordel_hjorne(polys, i, j)
                except Exception:
                    continue  # tegningen faller tilbake til vanlig butt-skjøt heller enn å feile
        return [tuple(v) for v in polys]

    def _lagrenser(self, el):
        b, lp = self._lag_bruk(el), self._lag_med_prioritet(el)
        if not b or not lp:
            return None
        g = [b[2]]
        for _, t, _ in lp:
            g.append(g[-1] + t)
        return g

    def _fordel_hjorne(self, polys, i, j):
        A, pa, P3a, _ = polys[i]
        B, pb, P3b, _ = polys[j]
        ga, gb = self._lagrenser(A), self._lagrenser(B)
        if not ga or not gb:
            return
        x0, y0, x1, y1 = pa.union(pb).bounds
        R = math.hypot(x1 - x0, y1 - y0) + 1.0
        midt = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        hel_b = self._bånd(B, P3b, gb[0], gb[-1], R, midt)
        hel_a = self._bånd(A, P3a, ga[0], ga[-1], R, midt)
        if hel_b is None or hel_a is None:
            return
        rute = pa.intersection(hel_b[0])
        if rute.is_empty or rute.area < 1e-8:
            return
        # innsiden er siden mot den andre veggen
        cb, ca = pb.centroid, pa.centroid
        fa, fb = hel_a[1]((cb.x, cb.y)), hel_b[1]((ca.x, ca.y))
        a_inn_slutt = abs(fa - ga[-1]) < abs(fa - ga[0])
        b_inn_slutt = abs(fb - gb[-1]) < abs(fb - gb[0])
        na, nb = len(ga) - 1, len(gb) - 1
        rang_a = (lambda k: k) if a_inn_slutt else (lambda k: na - 1 - k)
        rang_b = (lambda k: k) if b_inn_slutt else (lambda k: nb - 1 - k)
        til_b = []
        for ka in range(na):
            if ga[ka + 1] - ga[ka] < 1e-6:
                continue
            ba = self._bånd(A, P3a, ga[ka], ga[ka + 1], R, midt)
            if ba is None:
                continue
            ra = rute.intersection(ba[0])
            if ra.is_empty:
                continue
            for kb in range(nb):
                if gb[kb + 1] - gb[kb] < 1e-6 or rang_b(kb) >= rang_a(ka):
                    continue
                bb = self._bånd(B, P3b, gb[kb], gb[kb + 1], R, midt)
                if bb is None:
                    continue
                celle = ra.intersection(bb[0])
                if not celle.is_empty and celle.area > 1e-9:
                    til_b.append(celle)
        if not til_b:
            return
        from shapely.ops import unary_union
        flytt = unary_union(til_b)
        polys[i][1] = pa.difference(flytt).buffer(1e-7, join_style=2).buffer(-1e-7, join_style=2)
        polys[j][1] = pb.union(flytt).buffer(1e-7, join_style=2).buffer(-1e-7, join_style=2)
