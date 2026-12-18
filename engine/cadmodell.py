# Felles innlesing av CAD-tegninger (DWG og DXF) til linjer og trekanter, med blokker, OCS og innsettinger.
# Brukes når produsentenes objekter (kjøkken, sanitær, møbler …) importeres. Bare egen kode.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import os

import numpy as np

ENHET_M = {0: None, 1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0, 14: 0.1}
MAKS_TRI = 1_500_000
MAKS_PKT = 3_000_000


def ocs(ext):
    """Arbitrary Axis Algorithm: matrisen fra objektets koordinatsystem (OCS) til verden."""
    n = np.array(ext, float)
    L = np.linalg.norm(n)
    if L < 1e-12:
        return np.eye(3)
    n = n / L
    if abs(n[0]) < 1 / 64 and abs(n[1]) < 1 / 64:
        ax = np.cross([0, 1, 0], n)
    else:
        ax = np.cross([0, 0, 1], n)
    ax /= np.linalg.norm(ax)
    ay = np.cross(n, ax)
    return np.column_stack([ax, ay, n])


def _bue(c, r, a0, a1, n=None):
    if a1 < a0:
        a1 += 2 * math.pi
    if n is None:
        n = max(8, min(128, int((a1 - a0) / (2 * math.pi) * 64)))
    return [(c[0] + r * math.cos(a0 + (a1 - a0) * i / n), c[1] + r * math.sin(a0 + (a1 - a0) * i / n), c[2]) for i in range(n + 1)]


def _bulge_pkt(pts, bulge, lukket):
    """LWPOLYLINE/POLYLINE 2D med bulge (buesegmenter) til punkter."""
    ut = []
    n = len(pts)
    m = n if lukket else n - 1
    for i in range(m):
        a = pts[i]
        b = pts[(i + 1) % n]
        bg = bulge[i] if i < len(bulge) else 0.0
        if not ut:
            ut.append(a)
        if abs(bg) < 1e-9:
            ut.append(b)
            continue
        th = 4 * math.atan(bg)
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 1e-12:
            continue
        r = L / (2 * math.sin(th / 2))
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        h = r * math.cos(th / 2)
        nx, ny = -dy / L, dx / L
        cx, cy = mx + nx * h, my + ny * h
        a0 = math.atan2(a[1] - cy, a[0] - cx)
        k = max(4, min(64, int(abs(th) / (2 * math.pi) * 64)))
        for j in range(1, k + 1):
            t = a0 + th * j / k
            ut.append((cx + abs(r) * math.cos(t) * (1 if r > 0 else 1), cy + abs(r) * math.sin(t)))
        ut[-1] = b
    return ut


class Flat:
    """Gjør entiteter med blokker om til linjer og trekanter i tegningens enheter."""

    def __init__(self, blokker):
        self.blokker = blokker
        self.linjer = []
        self.tri = []
        self.npkt = 0
        self.ukjente = 0

    def _T(self, M, pts):
        p = np.asarray(pts, float)
        if p.ndim == 1:
            p = p[None]
        if p.shape[1] == 2:
            p = np.c_[p, np.zeros(len(p))]
        return p @ M[:3, :3].T + M[:3, 3]

    def legg_linje(self, M, pts):
        if len(pts) < 2 or self.npkt > MAKS_PKT:
            return
        q = self._T(M, pts)
        self.linjer.append(q)
        self.npkt += len(q)

    def legg_tri(self, M, a, b, c):
        if len(self.tri) > MAKS_TRI:
            return
        q = self._T(M, [a, b, c])
        if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) < 1e-14:
            return
        self.tri.append(q)

    def _ekstruder(self, M, pts, tykk, ext):
        """Linjer og polylinjer med tykkelse blir vegger (flater) i normalens retning."""
        d = np.array(ext, float) * tykk
        for i in range(len(pts) - 1):
            a, b = np.array(pts[i], float), np.array(pts[i + 1], float)
            self.legg_tri(M, a, b, b + d)
            self.legg_tri(M, a, b + d, a + d)

    def gaa(self, ents, M, dybde=0):
        for e in ents:
            try:
                self._en(e, M, dybde)
            except (ValueError, KeyError, IndexError, ZeroDivisionError, OverflowError):
                continue

    def _en(self, e, M, dybde):
        t = e["t"]
        if t == "linje":
            pts = [tuple(p) for p in e["p"]]
            self.legg_linje(M, pts)
            if e.get("tykk"):
                self._ekstruder(M, pts, e["tykk"], e.get("ext", (0, 0, 1)))
        elif t == "bue":
            O = ocs(e.get("ext", (0, 0, 1)))
            pts = [O @ np.array(p) for p in _bue(e["c"], e["r"], e["a0"], e["a1"])]
            self.legg_linje(M, pts)
            if e.get("tykk"):
                self._ekstruder(M, pts, e["tykk"], O[:, 2])
        elif t == "pl2":
            O = ocs(e.get("ext", (0, 0, 1)))
            pts2 = _bulge_pkt(e["p"], e.get("bulge") or [], e.get("lukket"))
            if e.get("lukket") and pts2 and pts2[-1] != pts2[0]:
                pts2.append(pts2[0])
            pts = [O @ np.array([p[0], p[1], e.get("z", 0.0)]) for p in pts2]
            self.legg_linje(M, pts)
            if e.get("tykk"):
                self._ekstruder(M, pts, e["tykk"], O[:, 2])
        elif t == "ellipse":
            c = np.array(e["c"], float)
            maj = np.array(e["maj"], float)
            n = np.array(e.get("ext", (0, 0, 1)), float)
            mi = np.cross(n / (np.linalg.norm(n) or 1), maj) * e["k"]
            a0, a1 = e["a0"], e["a1"]
            if a1 <= a0:
                a1 += 2 * math.pi
            k = 64
            pts = [c + maj * math.cos(a0 + (a1 - a0) * i / k) + mi * math.sin(a0 + (a1 - a0) * i / k) for i in range(k + 1)]
            self.legg_linje(M, pts)
        elif t == "flate":
            p = [np.array(x, float) for x in e["p"]]
            self.legg_tri(M, p[0], p[1], p[2])
            if len(p) > 3 and np.linalg.norm(p[3] - p[2]) > 1e-12:
                self.legg_tri(M, p[0], p[2], p[3])
        elif t == "solid":
            O = ocs(e.get("ext", (0, 0, 1)))
            p = [O @ np.array(x, float) for x in e["p"]]
            self.legg_tri(M, p[0], p[1], p[2])
            if np.linalg.norm(p[3] - p[2]) > 1e-12:
                self.legg_tri(M, p[0], p[2], p[3])
            self.legg_linje(M, p + [p[0]])
        elif t == "poly":
            art = e["art"]
            if art in ("2d", "3d"):
                if art == "2d":
                    O = ocs(e.get("ext", (0, 0, 1)))
                    pts2 = _bulge_pkt([(v["p"][0], v["p"][1]) for v in e["v"]], [v.get("bulge", 0.0) for v in e["v"]], e.get("lukket"))
                    pts = [O @ np.array([p[0], p[1], e.get("z", 0.0)]) for p in pts2]
                else:
                    pts = [v["p"] for v in e["v"]]
                if e.get("lukket") and len(pts) > 2:
                    pts = list(pts) + [pts[0]]
                self.legg_linje(M, pts)
            elif art == "pface":
                vs = [np.array(v["p"], float) for v in e["v"] if not (v.get("fl", 0) & 128 and not v.get("pfpkt", True))]
                for f in e.get("f") or []:
                    idx = [abs(i) - 1 for i in f if i]
                    idx = [i for i in idx if 0 <= i < len(vs)]
                    for k in range(1, len(idx) - 1):
                        self.legg_tri(M, vs[idx[0]], vs[idx[k]], vs[idx[k + 1]])
            elif art == "mesh":
                m, n = e.get("m", 0), e.get("n", 0)
                vs = [np.array(v["p"], float) for v in e["v"]]
                if m * n == len(vs) and m > 1 and n > 1:
                    g = lambda i, j: vs[(i % m) * n + (j % n)]
                    for i in range(m - (0 if e.get("lukketM") else 1)):
                        for j in range(n - (0 if e.get("lukketN") else 1)):
                            self.legg_tri(M, g(i, j), g(i + 1, j), g(i + 1, j + 1))
                            self.legg_tri(M, g(i, j), g(i + 1, j + 1), g(i, j + 1))
        elif t == "acis":
            from acis import les_acis_blokker, les_sab, trianguler
            try:
                ver, poster = les_sab(e["sab"]) if e.get("sab") else les_acis_blokker(e["sat"])
                for T in trianguler(ver, poster):
                    self.legg_tri(M, T[0], T[1], T[2])
            except Exception:
                self.ukjente += 1
        elif t == "insert":
            if dybde > 8:
                return
            b = self.blokker.get(e["blokk"])
            if b is None:
                return
            base = np.array(b.get("base", (0, 0, 0)) + (0,) * (3 - len(b.get("base", (0, 0, 0)))), float)[:3]
            s = e.get("s", (1, 1, 1))
            R = ocs(e.get("ext", (0, 0, 1)))
            c, si = math.cos(e.get("rot", 0.0)), math.sin(e.get("rot", 0.0))
            Rz = np.array([[c, -si, 0], [si, c, 0], [0, 0, 1]])
            for ki in range(e.get("kol", 1)):
                for ri in range(e.get("rad", 1)):
                    off = np.array([ki * e.get("dk", 0.0), ri * e.get("dr", 0.0), 0.0])
                    L = np.eye(4)
                    L[:3, :3] = R @ Rz @ np.diag(s)
                    L[:3, 3] = R @ np.array(e["p"], float) + R @ Rz @ off - L[:3, :3] @ base
                    self.gaa(b["ents"], M @ L, dybde + 1)


# ---------------------------------------------------------------- DXF til samme form
def _dxf_modell(sti):
    from egen_dxf import _enheter, _par
    header, blokker, modell = _enheter(_par(sti))

    def konv(liste):
        ut = []
        i = 0
        while i < len(liste):
            typ, par = liste[i]
            d = {}
            for k, v in par:
                d.setdefault(k, v)
            f = lambda k, std=0.0: float(d.get(k, std))
            ext = (f(210, 0.0), f(220, 0.0), f(230, 1.0))
            try:
                if typ == "LINE":
                    ut.append({"t": "linje", "p": [(f(10), f(20), f(30)), (f(11), f(21), f(31))], "tykk": f(39), "ext": ext})
                elif typ == "CIRCLE":
                    ut.append({"t": "bue", "c": (f(10), f(20), f(30)), "r": f(40), "a0": 0.0, "a1": 2 * math.pi, "tykk": f(39), "ext": ext})
                elif typ == "ARC":
                    ut.append({"t": "bue", "c": (f(10), f(20), f(30)), "r": f(40), "a0": math.radians(f(50)), "a1": math.radians(f(51)), "tykk": f(39), "ext": ext})
                elif typ == "LWPOLYLINE":
                    xs = [float(v) for k, v in par if k == 10]
                    ys = [float(v) for k, v in par if k == 20]
                    bul = []
                    nv = -1
                    for k, v in par:
                        if k == 10:
                            nv += 1
                            bul.append(0.0)
                        elif k == 42 and nv >= 0:
                            bul[nv] = float(v)
                    ut.append({"t": "pl2", "p": list(zip(xs, ys)), "bulge": bul, "lukket": bool(int(d.get(70, 0)) & 1), "z": f(38), "tykk": f(39), "ext": ext})
                elif typ == "POLYLINE":
                    fl = int(d.get(70, 0))
                    vs = []
                    fl_ = []
                    i += 1
                    while i < len(liste) and liste[i][0] == "VERTEX":
                        dv = {}
                        for k, v in liste[i][1]:
                            dv.setdefault(k, v)
                        vf = int(dv.get(70, 0))
                        if fl & 64 and vf & 128 and not vf & 64:
                            fl_.append([int(dv.get(71, 0)), int(dv.get(72, 0)), int(dv.get(73, 0)), int(dv.get(74, 0))])
                        else:
                            vs.append({"p": (float(dv.get(10, 0)), float(dv.get(20, 0)), float(dv.get(30, 0))), "bulge": float(dv.get(42, 0))})
                        i += 1
                    if fl & 64:
                        ut.append({"t": "poly", "art": "pface", "v": vs, "f": fl_})
                    elif fl & 16:
                        ut.append({"t": "poly", "art": "mesh", "m": int(d.get(71, 0)), "n": int(d.get(72, 0)), "lukketM": bool(fl & 1), "lukketN": bool(fl & 32), "v": vs})
                    elif fl & 8:
                        ut.append({"t": "poly", "art": "3d", "lukket": bool(fl & 1), "v": vs})
                    else:
                        ut.append({"t": "poly", "art": "2d", "lukket": bool(fl & 1), "z": f(30), "ext": ext, "v": vs})
                    continue
                elif typ == "3DFACE":
                    ut.append({"t": "flate", "p": [(f(10 + j), f(20 + j), f(30 + j)) for j in range(4)]})
                elif typ in ("SOLID", "TRACE"):
                    p = [(f(10 + j), f(20 + j), f(30)) for j in range(4)]
                    ut.append({"t": "solid", "p": [p[0], p[1], p[3], p[2]], "tykk": f(39), "ext": ext})
                elif typ == "ELLIPSE":
                    ut.append({"t": "ellipse", "c": (f(10), f(20), f(30)), "maj": (f(11), f(21), f(31)), "ext": ext, "k": f(40, 1), "a0": f(41), "a1": f(42, 2 * math.pi)})
                elif typ == "SPLINE":
                    xs = [float(v) for k, v in par if k == 11] or [float(v) for k, v in par if k == 10]
                    ys = [float(v) for k, v in par if k == 21] or [float(v) for k, v in par if k == 20]
                    zs = [float(v) for k, v in par if k == 31] or [float(v) for k, v in par if k == 30] or [0.0] * len(xs)
                    ut.append({"t": "linje", "p": list(zip(xs, ys, zs + [0.0] * (len(xs) - len(zs))))})
                elif typ == "INSERT":
                    ut.append({"t": "insert", "blokk": d.get(2, ""), "p": (f(10), f(20), f(30)), "s": (f(41, 1), f(42, 1), f(43, 1)), "rot": math.radians(f(50)),
                               "ext": ext, "kol": int(d.get(70, 1)) or 1, "rad": int(d.get(71, 1)) or 1, "dk": f(44), "dr": f(45)})
            except (ValueError, KeyError):
                pass
            i += 1
        return ut

    bl = {}
    for navn, b in blokker.items():
        base = b["base"]
        bl[navn] = {"navn": navn, "base": (base[0], base[1], 0.0), "ents": konv(b["enheter"])}
    try:
        enhet = ENHET_M.get(int(header.get("$INSUNITS", 0)))
    except ValueError:
        enhet = None
    return {"blokker": bl, "modell": konv(modell), "enhet": enhet, "ukjente": {}}


def _dwg_modell(sti):
    from egen_dwg import les_dwg
    _ver, bh, ents, ukjente = les_dwg(sti)
    modell_h = next((h for h, b in bh.items() if b["navn"].upper() == "*MODEL_SPACE"), None)
    bl = {h: {"navn": b["navn"], "base": b["base"], "ents": [], "anonym": b.get("anonym")} for h, b in bh.items()}
    modell = []
    for e in ents:
        if e.get("ps"):
            continue
        eier = e.get("eier")
        if eier is None or eier == modell_h:
            modell.append(e)
        elif eier in bl:
            bl[eier]["ents"].append(e)
    return {"blokker": bl, "modell": modell, "enhet": None, "ukjente": ukjente}


def les_cad(sti):
    ext = os.path.splitext(sti)[1].lower()
    if ext == ".dwg":
        return _dwg_modell(sti)
    return _dxf_modell(sti)


def flat(m, blokk=None):
    """(linjer [Nx3], trekanter Mx3x3) for hele tegningen (blokk=None) eller én blokk (blokkens basispunkt i origo)."""
    F = Flat(m["blokker"])
    if blokk is None:
        F.gaa(m["modell"], np.eye(4))
    else:
        b = m["blokker"][blokk]
        L = np.eye(4)
        L[:3, 3] = -np.array(b.get("base", (0, 0, 0)), float)[:3]
        F.gaa(b["ents"], L)
    tri = np.array(F.tri) if F.tri else np.zeros((0, 3, 3))
    return F.linjer, tri


def gjett_enhet(linjer, tri):
    """Tegningsenhet når fila ikke sier det: møbler og utstyr er normalt 0,2–5 m."""
    pts = [l for l in linjer] + ([tri.reshape(-1, 3)] if len(tri) else [])
    if not pts:
        return 0.001
    P = np.vstack(pts)
    st = float(np.max(P.max(axis=0) - P.min(axis=0)))
    if st > 150:
        return 0.001  # mm
    if st > 15:
        return 0.01  # cm
    return 1.0
