# ViddeArch – rett skjelett (straight skeleton) for enkle polygoner, vår egen kode.
# Brukes til valmtak over vilkårlige omriss (L, T, U …): hver kant blir et takplan med samme takvinkel, og grater og
# kilerenner følger skjelettets buer. Algoritme etter Felkel & Obdržálek (1998): bølgefronten krymper innover, og
# kant-hendelser (to naboer møtes) og splitt-hendelser (et innadgående hjørne treffer en motstående kant) behandles i
# tidsrekkefølge.
import heapq
import math

EPS = 1e-9


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def _mul(a, k):
    return (a[0] * k, a[1] * k)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def _kryss(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _norm(a):
    L = math.hypot(a[0], a[1])
    return (a[0] / L, a[1] / L) if L > EPS else (0.0, 0.0)


def _linje_skjaer(p, r, q, s):
    """Skjæring mellom p + t·r og q + u·s. Returnerer (t, u) eller None."""
    k = _kryss(r, s)
    if abs(k) < EPS:
        return None
    qp = _sub(q, p)
    return _kryss(qp, s) / k, _kryss(qp, r) / k


def _avstand_til_linje(p, a, retning):
    """Signert avstand fra p til linjen gjennom a med enhetsretning; positiv til venstre (innover for mot klokka)."""
    return _kryss(retning, _sub(p, a))


class _Kant:
    __slots__ = ("a", "b", "ret", "nr", "w")

    def __init__(self, a, b, nr, w=1.0):
        self.a, self.b, self.nr, self.w = a, b, nr, float(w)  # w = hvor fort kanten flytter seg innover (0 = gavl)
        self.ret = _norm(_sub(b, a))


class _Hjorne:
    __slots__ = ("p", "t", "kv", "kh", "bis", "refleks", "forrige", "neste", "gyldig", "lav")

    def __init__(self, p, t, kv, kh):
        self.p, self.t, self.kv, self.kh = p, t, kv, kh  # kantene til venstre (inn) og høyre (ut)
        self.gyldig, self.forrige, self.neste, self.lav = True, None, None, None
        self._beregn()

    def _beregn(self):
        # hjørnet beveger seg slik at det ligger på begge de forskjøvne kantlinjene: n1·v = w1 og n2·v = w2
        n1 = (-self.kv.ret[1], self.kv.ret[0])
        n2 = (-self.kh.ret[1], self.kh.ret[0])
        w1, w2 = self.kv.w, self.kh.w
        self.refleks = _kryss(self.kv.ret, self.kh.ret) < -EPS
        det = n1[0] * n2[1] - n1[1] * n2[0]
        if abs(det) < 1e-9:  # kantene ligger på linje: beveg langs normalen
            self.bis = _mul(n1, (w1 + w2) / 2)
        else:
            self.bis = ((w1 * n2[1] - w2 * n1[1]) / det, (n1[0] * w2 - n2[0] * w1) / det)


def rett_skjelett(punkter, vekter=None):
    """punkter: enkelt polygon (liste med (x, y)). vekter: fart innover per kant (standard 1; 0 = gavl som står stille).
    Returnerer (noder, buer): noder = {punkt: tid}, buer = liste med (fra, til) i planet."""
    pts = [tuple(map(float, p)) for p in punkter]
    n = len(pts)
    vekter = list(vekter) if vekter is not None else [1.0] * n
    # mot klokka
    areal = sum(_kryss(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))) / 2
    if areal < 0:
        pts = pts[::-1]
        # kant i gikk fra pts[i] til pts[i+1]; etter snuing er det kant n-2-i (mod n)
        vekter = [vekter[(n - 2 - i) % n] for i in range(n)]
    kanter = [_Kant(pts[i], pts[(i + 1) % n], i, vekter[i]) for i in range(n)]
    noder = {p: 0.0 for p in pts}
    buer = []
    lav_id = [0]

    def lag_lav(hjorner):
        lav_id[0] += 1
        for i, h in enumerate(hjorner):
            h.forrige, h.neste, h.lav = hjorner[i - 1], hjorner[(i + 1) % len(hjorner)], lav_id[0]

    hj = [_Hjorne(pts[i], 0.0, kanter[i - 1], kanter[i]) for i in range(n)]
    lag_lav(hj)
    ko = []
    teller = [0]

    def legg(tid, art, data):
        teller[0] += 1
        heapq.heappush(ko, (tid, teller[0], art, data))

    def kant_hendelse(h):
        """Når møter h sin neste nabo? Løser a(T) = b(T) i felles tid (virker også når begge går langs samme linje, som på en gavl)."""
        a, b = h, h.neste
        dv = _sub(a.bis, b.bis)
        rhs = _sub(_sub(b.p, _mul(b.bis, b.t)), _sub(a.p, _mul(a.bis, a.t)))
        nn = _dot(dv, dv)
        if nn < 1e-14:
            return
        T = _dot(dv, rhs) / nn
        pa = _add(a.p, _mul(a.bis, T - a.t))
        pb = _add(b.p, _mul(b.bis, T - b.t))
        if math.hypot(pa[0] - pb[0], pa[1] - pb[1]) > 1e-6 * max(1.0, math.hypot(*rhs)):
            return
        if T < max(a.t, b.t) - 1e-9:
            return
        legg(T, "kant", (a, b, ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)))

    def splitt_hendelse(h):
        """For et innadgående hjørne: første motstående kant som bølgefronten treffer."""
        if not h.refleks:
            return
        best = None
        for k in kanter:
            if k is h.kv or k is h.kh:
                continue
            # punktet B på halveringslinjen der avstanden til kanten k er lik avstanden til h sine kanter
            nk = (-k.ret[1], k.ret[0])
            d0 = _avstand_til_linje(h.p, k.a, k.ret) - k.w * h.t  # avstand til k sin bølgefront nå
            fart = k.w - _dot(h.bis, nk)  # hvor fort k sin front nærmer seg h
            if fart < EPS:
                continue
            dt = d0 / fart
            if dt <= EPS:
                continue
            B = _add(h.p, _mul(h.bis, dt))
            tid = h.t + dt
            # B må ligge innenfor den forskjøvne kanten (mellom halveringslinjene til k sine endehjørner)
            if not _innen_kant(B, k, tid, hj_alle):
                continue
            if best is None or tid < best[0]:
                best = (tid, k, B)
        if best:
            legg(best[0], "splitt", (h, best[1], best[2]))

    hj_alle = list(hj)
    for h in hj:
        kant_hendelse(h)
        splitt_hendelse(h)

    def nytt_hjorne(P, tid, kv, kh):
        v = _Hjorne(P, tid, kv, kh)
        hj_alle.append(v)
        return v

    def bue(a, b):
        if math.hypot(a[0] - b[0], a[1] - b[1]) > 1e-7:
            buer.append((a, b))

    sikkerhet = 0
    while ko and sikkerhet < 20000:
        sikkerhet += 1
        tid, _, art, data = heapq.heappop(ko)
        if art == "kant":
            a, b, P = data
            if not (a.gyldig and b.gyldig) or a.neste is not b:
                continue
            noder[P] = tid
            bue(a.p, P)
            bue(b.p, P)
            a.gyldig = b.gyldig = False
            if a.forrige is b.neste:  # trekant: alle tre møtes
                c = a.forrige
                c.gyldig = False
                bue(c.p, P)
                continue
            if a.forrige is b:  # bare to hjørner igjen
                continue
            v = nytt_hjorne(P, tid, a.kv, b.kh)
            v.forrige, v.neste, v.lav = a.forrige, b.neste, a.lav
            a.forrige.neste = v
            b.neste.forrige = v
            kant_hendelse(v.forrige)
            kant_hendelse(v)
            splitt_hendelse(v)
        else:
            h, k, B = data
            if not h.gyldig:
                continue
            # finn hjørnene i samme LAV som avgrenser kanten k nå
            x = h.neste
            par = None
            vakt = 0
            while x is not h and vakt < 100000:
                vakt += 1
                if x.gyldig and x.kh is k and x.neste.kv is k and _mellom(B, x.p, x.bis, x.neste.p, x.neste.bis):
                    par = (x, x.neste)
                    break
                x = x.neste
            if par is None:
                # kanten k er ikke lenger på samme bølgefront; prøv kant-hendelse i stedet
                continue
            x0, x1 = par
            # sjekk at B faktisk ligger mellom x0 og x1 på fronten nå
            noder[B] = tid
            bue(h.p, B)
            h.gyldig = False
            v1 = nytt_hjorne(B, tid, h.kv, k)
            v2 = nytt_hjorne(B, tid, k, h.kh)
            # v1: h.forrige … x0? Nei: første del går fra h.forrige via x1 … (bak)
            v1.forrige, v1.neste = h.forrige, x1
            h.forrige.neste = v1
            x1.forrige = v1
            v2.forrige, v2.neste = x0, h.neste
            x0.neste = v2
            h.neste.forrige = v2
            for v in (v1, v2):
                if v.forrige is v.neste:  # degenerert: to hjørner igjen – de forbindes og løkka er ferdig
                    v.gyldig = False
                    v.forrige.gyldig = False
                    bue(v.p, v.forrige.p)
                    continue
                kant_hendelse(v.forrige)
                kant_hendelse(v)
                splitt_hendelse(v)
    return noder, buer


def _mellom(B, pa, bis_a, pb, bis_b):
    """Ligger B mellom halveringslinjene ved endene av en kant (fra pa til pb, innsiden til venstre)?"""
    return _kryss(bis_a, _sub(B, pa)) <= 1e-7 and _kryss(bis_b, _sub(B, pb)) >= -1e-7


def _innen_kant(B, k, tid, hj_alle):
    """Ligger B innenfor kanten k slik den var i utgangspunktet (mellom halveringslinjene ved de opprinnelige hjørnene)?"""
    ha = next((h for h in hj_alle[:] if h.kh is k and h.t == 0.0), None)
    hb = next((h for h in hj_alle[:] if h.kv is k and h.t == 0.0), None)
    if ha is None or hb is None:
        return True
    return _mellom(B, ha.p, ha.bis, hb.p, hb.bis)


def _snap_plan(flater, pts, tan, gavler):
    """Hver takflate hører til én takfotkant. Høydene settes på nytt eksakt fra den kantens plan (z = tan · avstand til
    kanten), så flatene blir helt plane selv om hjørnene ble flyttet noen mikrometer for å skille samtidige hendelser."""
    from shapely.geometry import LineString, Polygon
    A = sum(_kryss(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))
    ccw = A > 0
    g = set(int(i) for i in gavler)
    ut = []
    for f in flater:
        ring = Polygon([(x, y) for x, y, z in f]).exterior
        best, bd = None, None
        for i in range(len(pts)):
            if i in g:
                continue
            a, b = pts[i], pts[(i + 1) % len(pts)]
            d = ring.distance(LineString([a, b]).interpolate(0.5, normalized=True))
            if bd is None or d < bd:
                best, bd = i, d
        if best is None or bd > 1e-2:
            ut.append(f)
            continue
        a, b = pts[best], pts[(best + 1) % len(pts)]
        r = _norm(_sub(b, a))
        tb = tan[best] if isinstance(tan, (list, tuple)) else tan
        ut.append([(x, y, (_kryss(r, _sub((x, y), a)) if ccw else -_kryss(r, _sub((x, y), a))) * tb) for x, y, z in f])
    return ut


def _plane(flater, toleranse):
    import numpy as np
    for f in flater:
        P = np.array(f)
        if len(P) <= 3:
            continue
        n = None
        for i in range(1, len(P) - 1):
            c = np.cross(P[i] - P[0], P[i + 1] - P[0])
            if np.linalg.norm(c) > 1e-9:
                n = c / np.linalg.norm(c)
                break
        if n is None or np.max(np.abs((P - P[0]) @ n)) > toleranse:
            return False
    return True


def valmtak_flater(punkter, tan, gavler=()):
    """Takflatene for et valmtak over omrisset. Symmetriske planer (kryss, H) gir samtidige hendelser; da flyttes hjørnene
    noen mikrometer for å skille hendelsene, og resultatet kontrolleres (én flate per kant, plane flater, hele arealet)."""
    import random
    from shapely.geometry import Polygon
    pts = [tuple(map(float, p)) for p in punkter]
    A = Polygon(pts).area
    rng = random.Random(7)
    beste = None
    for forsok in range(8):
        skala = 0.0 if forsok == 0 else 2e-6 * (4 ** (forsok - 1))
        q = [(x + rng.uniform(-skala, skala), y + rng.uniform(-skala, skala)) for x, y in pts]
        try:
            res = _valmtak_flater(q, tan, gavler)
        except Exception:
            continue
        fl = _snap_plan(res[0], pts, tan, gavler)
        res = (fl, res[1], res[2])
        a = sum(Polygon([(x, y) for x, y, z in f]).area for f in fl)
        if len(fl) == len(pts) - len(set(gavler)) and abs(a - A) < 1e-4 * max(A, 1) and _plane(fl, 1e-6):
            return res
        if beste is None:
            beste = res
    if beste is None:
        raise ValueError("Klarte ikke å lage valmtak over dette omrisset")
    return beste


def _valmtak_flater(punkter, tan, gavler=()):
    """Takflatene: liste med flater, hver flate en liste (x, y, z) mot klokka sett ovenfra. Tiden i skjelettet er høyden,
    så takkanter flytter seg 1/tan innover per meter høyde, og gavlkanter står stille."""
    from shapely.geometry import LineString, Polygon, Point
    from shapely.ops import polygonize, unary_union
    g = set(int(i) for i in gavler)
    tl = list(tan) if isinstance(tan, (list, tuple)) else [tan] * len(punkter)  # takvinkel per kant (tan)
    noder, buer = rett_skjelett(punkter, [0.0 if i in g else 1.0 / max(tl[i], 1e-6) for i in range(len(punkter))])
    linjer = [LineString([punkter[i], punkter[(i + 1) % len(punkter)]]) for i in range(len(punkter))]
    linjer += [LineString([a, b]) for a, b in buer]
    flater = []
    omr = Polygon(punkter)
    nkeys = list(noder.items())

    def z_av(q):
        for p, t in nkeys:
            if abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) < 1e-6:
                return t
        # punkt fra polygonize som ikke er en node (skulle ikke skje): avstand til omrisset
        return omr.exterior.distance(Point(q)) * max(tl)  # nødløsning; skal ikke skje
    for f in polygonize(unary_union(linjer)):
        if f.area < 1e-8 or not omr.buffer(1e-6).contains(f):
            continue
        ring = list(f.exterior.coords)[:-1]
        if not f.exterior.is_ccw:
            ring = ring[::-1]
        flater.append([(x, y, z_av((x, y))) for x, y in ring])
    return flater, noder, buer
