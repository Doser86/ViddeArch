# ViddeArch – plantegning fra DWG/DXF til vegger: finner vegger som par av parallelle linjer (veggtykkelse 70–450 mm),
# slår dem sammen langs veggen, kobler hjørnene og gjør åpninger i veggen om til dører (med slagbue i tegningen) og
# vinduer. Bare egen kode.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np


def _segmenter(linjer, skala):
    """Alle rette stykker (2D, meter) fra linjene i tegningen."""
    seg = []
    for L in linjer:
        p = np.asarray(L, float)[:, :2] * skala
        for a, b in zip(p, p[1:]):
            if float(np.linalg.norm(b - a)) > 0.05:
                seg.append((a, b))
    return seg


def _buer(linjer, skala):
    """Kurvede polylinjer (dørenes slagbuer): (senter av punktene, radius-anslag)."""
    ut = []
    for L in linjer:
        p = np.asarray(L, float)[:, :2] * skala
        if len(p) < 6:
            continue
        d = np.linalg.norm(np.diff(p, axis=0), axis=1)
        if d.max() > 0.25 or d.sum() < 0.5:
            continue
        # buen: retningen endrer seg jevnt
        v = np.diff(p, axis=0)
        a = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
        if abs(a[-1] - a[0]) < math.radians(40):
            continue
        ut.append((p.mean(axis=0), p))
    return ut


def finn_vegger(seg, min_t=0.07, maks_t=0.45, min_overlapp=0.2):
    """Senterlinjer for vegger fra par av parallelle linjer: [(p1, p2, tykkelse)]."""
    from shapely.geometry import LineString
    from shapely.strtree import STRtree
    if not seg:
        return []
    geo = [LineString([tuple(a), tuple(b)]) for a, b in seg]
    tre = STRtree(geo)
    biter = []
    for i, (a, b) in enumerate(seg):
        d = b - a
        L = float(np.linalg.norm(d))
        u = d / L
        n = np.array([-u[1], u[0]])
        for j in tre.query(geo[i].buffer(maks_t + 0.01)):
            j = int(j)
            if j <= i:
                continue
            c, e = seg[j]
            dj = e - c
            Lj = float(np.linalg.norm(dj))
            uj = dj / Lj
            if abs(u[0] * uj[1] - u[1] * uj[0]) > math.sin(math.radians(1.5)):
                continue
            t1, t2 = float((c - a) @ n), float((e - a) @ n)
            if abs(t1 - t2) > 0.005:
                continue
            t = (t1 + t2) / 2
            if not (min_t - 1e-6 <= abs(t) <= maks_t + 1e-6):
                continue
            s0, s1 = sorted((float((c - a) @ u), float((e - a) @ u)))
            o0, o1 = max(0.0, s0), min(L, s1)
            if o1 - o0 < min_overlapp:
                continue
            m0 = a + u * o0 + n * (t / 2)
            m1 = a + u * o1 + n * (t / 2)
            biter.append((m0, m1, abs(t)))
    return biter


def slaa_sammen(biter, maks_aapning=2.6):
    """Biter på samme linje og med samme tykkelse slås sammen til én vegg; hull opptil maks_aapning blir åpninger.
    Gir [(p1, p2, tykkelse, [(s0, s1) hull langs veggen])]."""
    grupper = []
    for m0, m1, t in biter:
        d = m1 - m0
        L = float(np.linalg.norm(d))
        if L < 1e-6:
            continue
        u = d / L
        if u[0] < -1e-9 or (abs(u[0]) < 1e-9 and u[1] < 0):
            u = -u
            m0, m1 = m1, m0
        n = np.array([-u[1], u[0]])
        off = float(m0 @ n)
        for g in grupper:
            if abs(g["t"] - t) < 0.006 and abs(float(g["u"] @ u)) > math.cos(math.radians(1.5)) and abs(off - g["off"]) < max(0.02, t / 4):
                g["iv"].append((float(m0 @ g["u"]), float(m1 @ g["u"])))
                break
        else:
            grupper.append({"u": u, "n": n, "off": off, "t": t, "iv": [(float(m0 @ u), float(m1 @ u))]})
    ut = []
    for g in grupper:
        iv = sorted((min(a, b), max(a, b)) for a, b in g["iv"])
        vegger = []
        cur = [iv[0][0], iv[0][1], []]
        for a, b in iv[1:]:
            if a <= cur[1] + 0.01:
                cur[1] = max(cur[1], b)
            elif a - cur[1] <= maks_aapning:
                cur[2].append((cur[1], a))
                cur[1] = max(cur[1], b)
            else:
                vegger.append(cur)
                cur = [a, b, []]
        vegger.append(cur)
        for s0, s1, hull in vegger:
            if s1 - s0 < 0.3:
                continue
            p1 = g["u"] * s0 + g["n"] * g["off"]
            p2 = g["u"] * s1 + g["n"] * g["off"]
            ut.append((p1, p2, g["t"], [(h0 - s0, h1 - s0) for h0, h1 in hull]))
    return ut


def fjern_i_aapninger(vegger):
    """Vindusstreker i en åpning (glasslinjen midt i veggen) gir et falskt, tynnere linjepar: slike korte
    «vegger» som ligger inne i en annen veggs åpning, fjernes."""
    ut = []
    for i, (p1, p2, t, hull) in enumerate(vegger):
        m = (np.asarray(p1) + np.asarray(p2)) / 2
        L = float(np.linalg.norm(np.asarray(p2) - np.asarray(p1)))
        falsk = False
        for j, (q1, q2, tq, hq) in enumerate(vegger):
            if j == i or tq <= t or not hq:
                continue
            d = np.asarray(q2) - np.asarray(q1)
            Lq = float(np.linalg.norm(d))
            u = d / Lq
            n = np.array([-u[1], u[0]])
            s_ = float((m - q1) @ u)
            if abs(float((m - q1) @ n)) > tq / 2 + 0.01:
                continue
            if any(h0 - 0.02 <= s_ <= h1 + 0.02 and L <= (h1 - h0) + 0.05 for h0, h1 in hq):
                falsk = True
                break
        if not falsk:
            ut.append((p1, p2, t, hull))
    return ut


def koble_hjorner(vegger):
    """Forlenger veggendene til senterlinjen på veggen de møter (hjørner og T-kryss), høyst én veggtykkelse."""
    ut = [[np.array(p1, float), np.array(p2, float), t, hull] for p1, p2, t, hull in vegger]
    for i, v in enumerate(ut):
        for ende in (0, 1):
            p = v[ende]
            q = v[1 - ende]
            u = (p - q) / max(float(np.linalg.norm(p - q)), 1e-9)
            best = None
            for j, w in enumerate(ut):
                if j == i:
                    continue
                a, b = w[0], w[1]
                d = b - a
                den = u[0] * d[1] - u[1] * d[0]
                if abs(den) < 1e-6:
                    continue
                r = a - p
                s_ = (r[0] * d[1] - r[1] * d[0]) / den   # avstand langs u fra p
                k = (r[0] * u[1] - r[1] * u[0]) / den    # andel langs w
                if -0.6 * w[2] <= s_ <= max(w[2], v[2]) + 0.01 and -0.02 <= k <= 1.02:
                    if best is None or abs(s_) < abs(best):
                        best = s_
            if best is not None and abs(best) > 1e-4:
                ny = p + u * best
                if ende == 0:
                    # hullene måles fra start: flytt dem med
                    v[3] = [(h0 + best, h1 + best) for h0, h1 in v[3]]
                v[ende] = ny
    return [(p1, p2, t, hull) for p1, p2, t, hull in ut]


class PlanImport:
    def plan_til_vegger(self, sti, etasje_id, enhet=None, hoyde=None, min_tykk=0.07, maks_tykk=0.45, vindu_hoyde=1.2, brystning=0.9, dor_hoyde=2.1):
        """Leser en plantegning (DWG eller DXF) og lager vegger, dører og vinduer i etasjen."""
        from cadmodell import les_cad, flat, ENHET_M
        m = les_cad(sti)
        linjer, _tri = flat(m)
        if not linjer:
            raise ValueError("Fant ingen linjer i tegningen")
        skala = enhet or ENHET_M.get(m.get("enhet") or 0)
        if not skala:
            P = np.vstack([np.asarray(L, float)[:, :2] for L in linjer])
            st = float(np.max(P.max(axis=0) - P.min(axis=0)))
            skala = 0.001 if st > 300 else (0.01 if st > 60 else 1.0)  # plantegninger er normalt 5–100 m
        seg = _segmenter(linjer, skala)
        if len(seg) > 60000:
            raise ValueError("Tegningen har for mange linjer til å finne vegger (høyst 60 000)")
        vegger = koble_hjorner(fjern_i_aapninger(slaa_sammen(finn_vegger(seg, min_tykk, maks_tykk))))
        if not vegger:
            raise ValueError("Fant ingen vegger (par av parallelle linjer 70–450 mm fra hverandre)")
        buer = _buer(linjer, skala)
        rapport = {"vegger": 0, "dorer": 0, "vinduer": 0, "typer": 0, "skala": skala}
        typer = {}

        def type_for(t):
            mm_ = round(t * 1000)
            if mm_ in typer:
                return typer[mm_]
            for ty in self.alle("IfcWallType"):
                try:
                    if abs((self.type_tykkelse(ty) or 0) - t) < 0.0025:
                        typer[mm_] = ty.GlobalId
                        return ty.GlobalId
                except Exception:
                    continue
            from konverter import oversett_materiale
            mat = oversett_materiale("stud", t)
            if not mat.startswith("Bindingsverk"):
                mat = "Betong B35 armert"
            navn = f"Importert vegg {mm_}"
            r = self.ny_type("IfcWallType", navn, [{"materiale": mat, "tykkelse": round(t, 4)}], gruppe="Importert")
            typer[mm_] = r["id"]
            rapport["typer"] += 1
            return r["id"]

        for p1, p2, t, hull in vegger:
            try:
                r = self.vegg((float(p1[0]), float(p1[1])), (float(p2[0]), float(p2[1])), etasje_id, type_for(t), hoyde, "midt")
                vid = r[0]["id"] if isinstance(r, tuple) else r["id"]
            except Exception:
                continue
            rapport["vegger"] += 1
            u = (p2 - p1) / max(float(np.linalg.norm(p2 - p1)), 1e-9)
            for h0, h1 in hull:
                b = h1 - h0
                if b < 0.3:
                    continue
                midt = p1 + u * ((h0 + h1) / 2)
                dor = 0.6 <= b <= 1.3 and any(float(np.linalg.norm(c - midt)) < b * 1.2 for c, _p in buer)
                try:
                    if dor:
                        self.aapning(vid, (h0 + h1) / 2, b, dor_hoyde, 0.0, "dor")
                        rapport["dorer"] += 1
                    else:
                        self.aapning(vid, (h0 + h1) / 2, b, vindu_hoyde, brystning, "vindu")
                        rapport["vinduer"] += 1
                except Exception:
                    continue
        return rapport
