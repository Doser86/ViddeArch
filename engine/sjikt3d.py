"""Sjikt i 3D (visning): trekantnettet til vegger, dekker, tak og himlinger med lagoppbygging deles langs
sjiktgrensene, og hver bit får materialet til sjiktet den ligger i – kledning ute, gips inne, stendere og isolasjon i
endene og i snitt. I hjørner går de ytre sjiktene rundt enden på den gjennomgående veggen (samme regel som i planen),
og en fri veggende får det utvendige materialet. IFC-geometrien er uendret; dette gjelder bare tegneflaten."""
import numpy as np


def _del_trekanter(V, F, n, c):
    """Deler trekantene langs planet n·p = c. Returnerer nye (V, F) der ingen trekant krysser planet."""
    d = V @ n - c
    eps = 1e-7
    nyV = [V]
    ant = len(V)
    ut = []
    for tri in F:
        dd = d[tri]
        pos, neg = dd > eps, dd < -eps
        if not (pos.any() and neg.any()):
            ut.append(tri)
            continue
        # finn hjørnet som står alene på sin side
        alene = int(np.where(pos)[0][0]) if pos.sum() == 1 else int(np.where(neg)[0][0])
        if pos.sum() == 1 and neg.sum() == 1:
            # ett hjørne ligger på planet: del i to
            null = int(np.where(~pos & ~neg)[0][0])
            a, b = int(np.where(pos)[0][0]), int(np.where(neg)[0][0])
            pa, pb = V[tri[a]], V[tri[b]]
            t = dd[a] / (dd[a] - dd[b])
            q = pa + (pb - pa) * t
            nyV.append(q[None, :]); qi = ant; ant += 1
            # behold rekkefølgen (orientering)
            o = list(tri)
            i_a, i_b, i_n = o.index(tri[a]), o.index(tri[b]), o.index(tri[null])
            seq = [None, None, None]
            seq[i_a], seq[i_b], seq[i_n] = tri[a], tri[b], tri[null]
            # trekant 1: a, q, null  og trekant 2: q, b, null – i samme omløpsretning som originalen
            if (i_b - i_a) % 3 == 1:
                ut.append([tri[a], qi, tri[null]]); ut.append([qi, tri[b], tri[null]])
            else:
                ut.append([tri[a], tri[null], qi]); ut.append([qi, tri[null], tri[b]])
            continue
        i0 = alene
        i1, i2 = (i0 + 1) % 3, (i0 + 2) % 3
        p0, p1, p2 = V[tri[i0]], V[tri[i1]], V[tri[i2]]
        t1 = dd[i0] / (dd[i0] - dd[i1]); t2 = dd[i0] / (dd[i0] - dd[i2])
        q1 = p0 + (p1 - p0) * t1; q2 = p0 + (p2 - p0) * t2
        nyV.append(np.stack([q1, q2])); a1, a2 = ant, ant + 1; ant += 2
        ut.append([tri[i0], a1, a2])
        ut.append([a1, tri[i1], tri[i2]])
        ut.append([a1, tri[i2], a2])
    return np.concatenate(nyV), np.array(ut, dtype=np.int64).reshape(-1, 3)


class Sjikt3D:
    def _lagrenser_3d(self, el):
        info = self._lag_bruk(el) if hasattr(self, "_lag_bruk") else None
        if not info:
            return None
        D, O, start, lag = info
        g = [start]
        for _, t in lag:
            g.append(g[-1] + t)
        return D, O, g, lag

    def _sjiktmesh(self, el, v, fc):
        """(mats, mid, v, fc) med sjiktene delt opp, eller None når elementet ikke har lagoppbygging."""
        if not (el.is_a("IfcWall") or el.is_a("IfcSlab") or el.is_a("IfcRoof") or el.is_a("IfcCovering")):
            return None
        L = self._lagrenser_3d(el)
        if not L:
            return self._lagsett_flater(el, v, fc)
        D, O, g, lag = L
        lag_ok = [(m, t) for m, t in lag if m is not None]
        if len(lag_ok) < 2 or len(fc) == 0:
            return None
        V = np.asarray(v, float).reshape(-1, 3)
        F = np.asarray(fc, np.int64).reshape(-1, 3)
        D = np.asarray(D, float)
        c0 = float(O @ D)
        plan = [(D, c0 + gi) for gi in g[1:-1] if True]
        # hjørner der veggen går gjennom: del også langs den andre veggens sjikt
        hjorner = []
        if el.is_a("IfcWall") and hasattr(self, "_l_skjoter"):
            for ende, annen, rel in self._l_skjoter(el):
                try:
                    if self._gjennomgaende(rel) != el:
                        continue
                except Exception:
                    continue
                Lb = self._lagrenser_3d(annen)
                if not Lb:
                    continue
                Db, Ob, gb, lagb = Lb
                Db = np.asarray(Db, float)
                hjorner.append((annen, Db, float(Ob @ Db), gb, lagb))
                plan += [(Db, float(Ob @ Db) + gi) for gi in gb]
        for n, c in plan:
            V, F = _del_trekanter(V, F, n, c)
        # materialene: ett per sjikt (samme materiale deler farge)
        mats, idx = [], {}

        def mat_nr(m):
            k = m.id()
            if k not in idx:
                f = self._mat_farge(m) or [0.8, 0.8, 0.8]
                idx[k] = len(mats)
                mats.append({"farge": [float(x) for x in f], "gjennomsiktig": 0.0, "navn": m.Name})
            return idx[k]
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        nrm = np.cross(B - A, C - A)
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
        # punktet litt innenfor flaten (så flater på en sjiktgrense havner i riktig sjikt)
        midt = (A + B + C) / 3.0 - nrm * 0.0015
        f = midt @ D - c0
        n_lag = len(lag)

        def lag_ved(fv, gg):
            k = int(np.searchsorted(gg, fv) - 1)
            return max(0, min(len(gg) - 2, k))
        # ytterst: sjikt 0 er ytterst for vegger (referanselinjen «ute»); for dekker og tak er øverste sjikt øverst
        mid = np.zeros(len(F), dtype=np.int32)
        akse = None
        if el.is_a("IfcWall"):
            import ifcopenshell.util.placement as upl
            m4 = upl.get_local_placement(el.ObjectPlacement)
            akse = m4[:3, 0] / (np.linalg.norm(m4[:3, 0]) or 1)
            fri = self._frie_ender(el)
        for i in range(len(F)):
            k = lag_ved(f[i], g)
            mat = lag[k][0]
            for (annen, Db, cb, gb, lagb) in hjorner:
                fb = float(midt[i] @ Db) - cb
                if gb[0] - 1e-6 <= fb <= gb[-1] + 1e-6:
                    kb = lag_ved(fb, gb)
                    # rang fra utsiden: sjikt 0 er ytterst (samme regel som tegningen)
                    if kb < k and lagb[kb][0] is not None:
                        mat = lagb[kb][0]
            if akse is not None and fri and abs(float(nrm[i] @ akse)) > 0.9:
                s_ = float((midt[i] - (np.asarray(m4[:3, 3], float) * self.skala)) @ akse)
                for ende_s in fri:
                    if abs(s_ - ende_s) < 0.01:
                        mat = lag[0][0]  # fri veggende: kledningen går rundt enden
            if mat is None:
                mat = lag[max(0, min(n_lag - 1, k))][0]
            mid[i] = mat_nr(mat)
        return mats, mid, V.astype(np.float32).ravel(), F.astype(np.uint32).ravel()

    def _lagsett_flater(self, el, v, fc):
        """Tak (og andre deler) med lagoppbygging fra typen, uten lagbruk: oversiden får ytterste sjikt, undersiden
        innerste og kantene kjernen – takstein på toppen, gips under, sperrer og isolasjon i snittet."""
        import ifcopenshell.util.element as uel
        m = uel.get_material(el)
        if m is None or not m.is_a("IfcMaterialLayerSet"):
            return None
        lag = [l for l in m.MaterialLayers if l.Material is not None]
        if len(lag) < 2 or len(fc) == 0:
            return None
        V = np.asarray(v, float).reshape(-1, 3)
        F = np.asarray(fc, np.int64).reshape(-1, 3)
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        n = np.cross(B - A, C - A)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        kjerne = max(lag, key=lambda l: l.LayerThickness or 0)
        mats = []
        for l in (lag[0], lag[-1], kjerne):
            f = self._mat_farge(l.Material) or [0.8, 0.8, 0.8]
            mats.append({"farge": [float(x) for x in f], "gjennomsiktig": 0.0, "navn": l.Material.Name, "kategori": l.Material.Category or ""})
        mid = np.full(len(F), 2, dtype=np.int32)
        mid[n[:, 2] > 0.2] = 0
        mid[n[:, 2] < -0.2] = 1
        return mats, mid, np.asarray(v, np.float32), np.asarray(fc, np.uint32)

    def _frie_ender(self, w):
        """Avstanden langs veggaksen (m) til veggendene som ikke er koblet til noen annen vegg."""
        try:
            a = self._vegg_akse(w)
        except Exception:
            return []
        if not a:
            return []
        koblet = set()
        for rel in self.f.by_type("IfcRelConnectsPathElements"):
            if rel.RelatingElement == w:
                koblet.add(rel.RelatingConnectionType)
            elif rel.RelatedElement == w:
                koblet.add(rel.RelatedConnectionType)
        ut = []
        c = self._veggprofil(w) if hasattr(self, "_veggprofil") else None
        xs = [p[0] for p in self._profilpunkter(c)] if c is not None else [0.0, a[2] / self.skala]
        if "ATSTART" not in koblet:
            ut.append(min(xs) * self.skala)
        if "ATEND" not in koblet:
            ut.append(max(xs) * self.skala)
        return ut
