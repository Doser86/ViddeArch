# Egen leser for ACIS-solider (SAT-tekst og SAB/ASM-binær) slik de ligger i DWG-filer, og triangulering av
# flatene: plan, sylinder/kjegle, kule, torus (og en enkel tilnærming for andre flater). Ingen fremmed kode.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import struct

import numpy as np


class Ptr(int):
    """Peker til en annen post (indeks), -1 = ingen."""


# ---------------------------------------------------------------- SAT-tekst
def les_sat(tekst):
    linjer = tekst.replace("\r", "").split("\n")
    if len(linjer) < 4:
        raise ValueError("tom SAT")
    hode = linjer[0].split()
    ver = int(hode[0]) if hode and hode[0].lstrip("-").isdigit() else 0
    kropp = "\n".join(linjer[3:])
    poster = []
    for rå in kropp.split("#"):
        tok = rå.split()
        if not tok:
            continue
        if tok[0].startswith("End-of-"):
            break
        if tok[0].startswith("-") and tok[0][1:].isdigit() and len(tok) > 1:
            tok = tok[1:]  # nummerert post (-12 face …)
        navn = tok[0]
        felt = []
        i = 1
        while i < len(tok):
            t = tok[i]
            if t.startswith("$"):
                try:
                    felt.append(Ptr(int(t[1:])))
                except ValueError:
                    pass
            elif t.startswith("@") and t[1:].isdigit():
                n = int(t[1:])
                s = " ".join(tok[i + 1:])
                felt.append(s[:n])
                i += 1 + len(s[:n].split())
                continue
            else:
                try:
                    felt.append(float(t))
                except ValueError:
                    felt.append(t)
            i += 1
        poster.append((navn, felt))
    return ver, poster


# ---------------------------------------------------------------- SAB (binær)
def les_sab(data):
    """ACIS/ASM BinaryFile til poster (navn, felt). Navn med flere deler settes sammen med '-'."""
    i = 0
    for sig in (b"ACIS BinaryFile", b"ASM BinaryFile4", b"ASM BinaryFile"):
        if data.startswith(sig):
            i = len(sig)
            break
    else:
        raise ValueError("ukjent SAB")
    ver = struct.unpack_from("<i", data, i)[0]
    i += 4
    i += 12  # antall poster, antall entiteter, flagg

    def tag():
        nonlocal i
        t = data[i]
        i += 1
        if t == 2:
            v = data[i]; i += 1; return t, v
        if t == 3:
            v = struct.unpack_from("<h", data, i)[0]; i += 2; return t, v
        if t in (4, 0x0C, 0x15):
            v = struct.unpack_from("<i", data, i)[0]; i += 4; return t, v
        if t == 5:
            v = struct.unpack_from("<f", data, i)[0]; i += 4; return t, v
        if t == 6:
            v = struct.unpack_from("<d", data, i)[0]; i += 8; return t, v
        if t in (7, 0x0D, 0x0E):
            n = data[i]; i += 1
            v = data[i:i + n].decode("latin-1"); i += n; return t, v
        if t == 8:
            n = struct.unpack_from("<H", data, i)[0]; i += 2
            v = data[i:i + n].decode("latin-1"); i += n; return t, v
        if t == 9:
            n = struct.unpack_from("<I", data, i)[0]; i += 4
            v = data[i:i + n].decode("latin-1"); i += n; return t, v
        if t in (0x0A, 0x0B, 0x0F, 0x10, 0x11):
            return t, None
        if t in (0x13, 0x14):
            v = struct.unpack_from("<ddd", data, i); i += 24; return t, v
        if t == 0x16:
            v = struct.unpack_from("<dd", data, i); i += 16; return t, v
        if t == 0x12:
            n = struct.unpack_from("<Q", data, i)[0]; i += 8
            v = data[i:i + n].decode("latin-1"); i += n; return t, v
        raise ValueError(f"ukjent SAB-tag {t}")

    # hodet: tre tekster og tre tall (produkt, versjon, dato, enhet, toleranser)
    for _ in range(3):
        tag()
    for _ in range(3):
        tag()
    poster = []
    navn, felt = [], []
    ferdig = False
    while i < len(data):
        t, v = tag()
        if not ferdig and t == 0x0E:
            navn.append(v)
            continue
        if not ferdig and t == 0x0D:
            navn.append(v)
            ferdig = True
            nm = "-".join(navn)
            if nm.startswith("End-of-") or nm.lower().startswith("end"):
                break
            continue
        if t == 0x11:
            nm = "-".join(navn)
            if nm.startswith("End") or nm.startswith("end"):
                break
            poster.append((nm, felt))
            navn, felt = [], []
            ferdig = False
            continue
        if t == 0x0C:
            felt.append(Ptr(v))
        elif t == 0x0A:
            felt.append("reversed")  # SAB: 0x0A = reversed/usann, 0x0B = forward/sann
        elif t == 0x0B:
            felt.append("forward")
        elif t in (0x13, 0x14):
            felt.extend(float(x) for x in v)
        elif t == 0x16:
            felt.extend(float(x) for x in v)
        elif t in (0x0F, 0x10):
            felt.append("{" if t == 0x0F else "}")
        elif t in (4, 2, 3, 0x15):
            felt.append(int(v))
        elif t in (5, 6):
            felt.append(float(v))
        else:
            felt.append(v)
    return ver, poster


# ---------------------------------------------------------------- topologi og flater
def _tall(felt, fra=1):
    """Tallene i en post etter attributtpekeren (og en eventuell historikk-heltall)."""
    ut = []
    for x in felt[fra:]:
        if isinstance(x, Ptr):
            continue
        if isinstance(x, float):  # SAB-heltall (historikk, indekser) er int og tas ikke med
            ut.append(x)
    return ut


def _pekere(felt):
    return [int(x) for x in felt if isinstance(x, Ptr)]


def _sans(felt, standard="forward"):
    for x in felt:
        if isinstance(x, str):
            if x == "forward":
                return "forward"
            if x == "reversed":
                return "reversed"
    return standard


class Brep:
    def __init__(self, ver, poster):
        self.ver = ver
        self.p = poster
        # antall pekere foran de egentlige (attributt, historikk …): body har alltid lump, wire og transform etter dem
        self.lead = 1
        for n, f in poster:
            if n == "body":
                self.lead = max(1, len(_pekere(f)) - 3)
                break
        self.hist = 1 if (ver >= 700 and self.lead == 1) else 0

    def pk(self, felt):
        p = _pekere(felt)
        return [p[0] if p else -1] + p[self.lead:]

    def post(self, i):
        if i is None or i < 0 or i >= len(self.p):
            return None, []
        return self.p[i]

    def tall(self, i):
        navn, felt = self.post(i)
        fra = 1 + (1 if self.hist and len(felt) > 1 and isinstance(felt[1], (int, float)) and not isinstance(felt[1], Ptr) else 0)
        return _tall(felt, fra)

    def punkt(self, vi):
        """vertex -> point -> (x, y, z)"""
        _, f = self.post(vi)
        pk = self.pk(f)
        if len(pk) < 3:
            return None
        t = self.tall(pk[2])
        return np.array(t[:3], float) if len(t) >= 3 else None

    def faces(self):
        """Alle flater: (flatepost-indeks)."""
        return [i for i, (n, _) in enumerate(self.p) if n == "face"]

    def transform(self):
        for n, f in self.p:
            if n == "body":
                pk = self.pk(f)
                if len(pk) >= 4 and pk[3] >= 0:
                    tn, tf = self.post(pk[3])
                    if tn == "transform":
                        t = _tall(tf, 1)
                        if len(t) >= 12:
                            M = np.eye(4)
                            M[:3, :3] = np.array(t[:9]).reshape(3, 3).T
                            M[:3, 3] = t[9:12]
                            if len(t) >= 13 and t[12] not in (0.0,):
                                M[:3, :3] *= t[12]
                            return M
        return np.eye(4)

    def loop_pkt(self, li, n_bue=24):
        """Punktene rundt en løkke (3D), med buer delt opp."""
        _, f = self.post(li)
        pk = self.pk(f)
        if len(pk) < 3:
            return []
        start = pk[2]
        c = start
        pts = []
        sett = 0
        while c >= 0 and sett < 20000:
            sett += 1
            cn, cf = self.post(c)
            if cn != "coedge":
                break
            cp = self.pk(cf)
            if len(cp) < 5:
                break
            nxt, edge = cp[1], cp[4]
            cs = _sans(cf)
            seg = self.kant_pkt(edge, n_bue)
            if seg:
                if cs == "reversed":
                    seg = seg[::-1]
                pts.extend(seg[:-1])
            c = nxt
            if c == start:
                break
        return pts

    def kant_pkt(self, ei, n_bue=24):
        en, ef = self.post(ei)
        if en != "edge":
            return []
        pk = self.pk(ef)
        if len(pk) < 5:
            return []
        a, b = self.punkt(pk[1]), self.punkt(pk[2])
        if a is None or b is None:
            return []
        es = _sans(ef)
        kn, kf = self.post(pk[4])
        if kn == "ellipse-curve":
            t = self.tall(pk[4])
            if len(t) >= 10:
                c = np.array(t[0:3])
                nrm = np.array(t[3:6])
                maj = np.array(t[6:9])
                rat = t[9]
                nn = nrm / (np.linalg.norm(nrm) or 1)
                mi = np.cross(nn, maj) * rat
                R = np.linalg.norm(maj) or 1

                def vink(p):
                    d = p - c
                    return math.atan2(d @ mi / (np.linalg.norm(mi) ** 2 or 1), d @ maj / (R * R))
                a0, a1 = vink(a), vink(b)
                fwd = es == "forward"
                if not fwd:
                    a0, a1 = a1, a0
                if a1 <= a0 + 1e-9:
                    a1 += 2 * math.pi
                n = max(2, int(n_bue * (a1 - a0) / (2 * math.pi)) + 1)
                pts = [c + maj * math.cos(a0 + (a1 - a0) * k / n) + mi * math.sin(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
                if not fwd:
                    pts = pts[::-1]
                pts[0], pts[-1] = a, b
                return pts
        return [a, b]

    def flate_loops(self, fi):
        _, f = self.post(fi)
        pk = self.pk(f)
        if len(pk) < 6:
            return [], None, "forward"
        li = pk[2]
        loops = []
        sett = 0
        while li >= 0 and sett < 5000:
            sett += 1
            ln, lf = self.post(li)
            if ln != "loop":
                break
            loops.append(self.loop_pkt(li))
            li = self.pk(lf)[1] if len(self.pk(lf)) > 1 else -1
        return loops, pk[5], _sans(f)


def _trianguler_plan(loops, normal):
    """Triangulerer en plan flate med hull: projiserer på planet og bruker begrenset Delaunay."""
    import shapely
    from shapely.geometry import Polygon
    n = np.array(normal, float)
    n /= np.linalg.norm(n) or 1
    ax = np.cross(n, [0, 0, 1]) if abs(n[2]) < 0.9 else np.cross(n, [0, 1, 0])
    ax /= np.linalg.norm(ax)
    ay = np.cross(n, ax)
    o = loops[0][0]
    to2 = lambda P: [((p - o) @ ax, (p - o) @ ay) for p in P]
    ringer = [to2(l) for l in loops if len(l) >= 3]
    if not ringer:
        return []
    # største løkke er ytterkanten
    ringer.sort(key=lambda r: -abs(Polygon(r).area) if len(r) >= 3 else 0)
    try:
        poly = Polygon(ringer[0], ringer[1:]).buffer(0)
    except Exception:
        return []
    if poly.is_empty:
        return []
    ut = []
    geoms = getattr(poly, "geoms", [poly])
    for g in geoms:
        try:
            tri = shapely.constrained_delaunay_triangles(g)
        except Exception:
            continue
        for t in getattr(tri, "geoms", []):
            c = list(t.exterior.coords)[:3]
            P = [o + ax * x + ay * y for x, y in c]
            nn = np.cross(P[1] - P[0], P[2] - P[0])
            if nn @ n < 0:
                P = [P[0], P[2], P[1]]
            ut.append(P)
    return ut


def _trianguler_omdreining(loops, akse_o, akse_n):
    """Sylinder/kjegle/kule/torus: to løkker (topp og bunn) blir et bånd; én løkke en vifte."""
    ut = []
    ls = [l for l in loops if len(l) >= 2]
    if len(ls) == 2:
        a, b = ls
        n = max(len(a), len(b))
        if n < 3:
            return ut
        # sorter etter vinkel rundt aksen så båndet ikke vris
        akse_n = np.array(akse_n, float) / (np.linalg.norm(akse_n) or 1)
        ax = np.cross(akse_n, [0, 0, 1]) if abs(akse_n[2]) < 0.9 else np.cross(akse_n, [0, 1, 0])
        ax /= np.linalg.norm(ax)
        ay = np.cross(akse_n, ax)

        def vinkel(p):
            d = np.array(p) - akse_o
            return math.atan2(d @ ay, d @ ax)

        def sortert(l):
            return sorted(l, key=vinkel)
        A, B = sortert(a), sortert(b)
        va = [vinkel(p) for p in A]
        vb = [vinkel(p) for p in B]
        # flett etter vinkel
        i = j = 0
        while i < len(A) or j < len(B):
            ni, nj = (i + 1) % len(A), (j + 1) % len(B)
            if j >= len(B) or (i < len(A) and va[i] <= vb[j]):
                ut.append([A[i], A[ni], B[j % len(B)]])
                i += 1
            else:
                ut.append([B[j], A[i % len(A)], B[nj]])
                j += 1
        return ut
    for l in ls:
        if len(l) >= 3:
            c = np.mean(l, axis=0)
            for k in range(len(l)):
                ut.append([c, l[k], l[(k + 1) % len(l)]])
    return ut


def trianguler(ver, poster):
    """Trekanter (liste av 3 punkter) for hele ACIS-kroppen."""
    B = Brep(ver, poster)
    M = B.transform()
    ut = []
    for fi in B.faces():
        try:
            loops, si, sans = B.flate_loops(fi)
        except Exception:
            continue
        loops = [l for l in loops if len(l) >= 2]
        if not loops:
            continue
        sn, sf = B.post(si)
        t = B.tall(si)
        try:
            if sn == "plane-surface" and len(t) >= 6:
                nrm = np.array(t[3:6])
                if sans == "reversed":
                    nrm = -nrm
                tri = _trianguler_plan(loops, nrm)
            elif sn in ("cone-surface", "sphere-surface", "torus-surface") and len(t) >= 6:
                tri = _trianguler_omdreining(loops, np.array(t[0:3]), np.array(t[3:6]) if sn != "sphere-surface" else np.array([0, 0, 1.0]))
            else:
                # andre flater: plan tilnærming gjennom løkkene
                P = np.vstack(loops)
                c = P.mean(axis=0)
                _, _, vt = np.linalg.svd(P - c)
                tri = _trianguler_plan(loops, vt[2]) if len(loops) else []
        except Exception:
            tri = []
        for T in tri:
            q = np.c_[np.array(T), np.ones(3)] @ M.T
            ut.append(q[:, :3])
    return ut


def les_acis_blokker(blokker):
    """Fra DWG-entitetens rå data (versjon 1: krypterte SAT-blokker; versjon 2: SAB) til (ver, poster)."""
    if isinstance(blokker, (bytes, bytearray)):
        return les_sab(bytes(blokker))
    tekst = b"".join(bytes((c if c <= 32 else 159 - c) for c in b) for b in blokker).decode("latin-1", errors="replace")
    return les_sat(tekst)
