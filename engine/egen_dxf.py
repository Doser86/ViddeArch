# ViddeArch sin egen DXF-skriver og -leser. Ingen fremmed kode.
# Skriver DXF R12 (AC1009, ASCII), som alle CAD-programmer leser.
# Leser ASCII-DXF fra R12 til 2018: LINE, LWPOLYLINE, POLYLINE/VERTEX, CIRCLE, ARC, ELLIPSE, SPLINE og INSERT (blokker).
import math


def _tekst_dxf(s):
    """R12 er ikke Unicode: tegn over ASCII skrives som \\U+XXXX, som AutoCAD og andre leser."""
    s = str(s).replace("\n", " ")
    return "".join(c if 32 <= ord(c) < 127 else f"\\U+{ord(c):04X}" for c in s)


class DxfSkriver:
    def __init__(self):
        self.lag = {}
        self.enheter = []

    def nytt_lag(self, navn, farge=7):
        self.lag[navn.upper()] = farge

    def _e(self, *par):
        for kode, verdi in par:
            if isinstance(verdi, float):
                verdi = f"{verdi:.6f}".rstrip("0").rstrip(".") or "0"
            self.enheter.append(f"{kode}\n{verdi}")

    def _lag_av(self, lag):
        lag = (lag or "0").upper()
        if lag not in self.lag:
            self.lag[lag] = 7
        return lag

    def linje(self, a, b, lag="0", stiplet=False):
        par = [(0, "LINE"), (8, self._lag_av(lag))]
        if stiplet:
            par.append((6, "DASHED"))
        self._e(*par, (10, float(a[0])), (20, float(a[1])), (30, 0.0), (11, float(b[0])), (21, float(b[1])), (31, 0.0))

    def sirkel(self, p, r, lag="0"):
        self._e((0, "CIRCLE"), (8, self._lag_av(lag)), (10, float(p[0])), (20, float(p[1])), (30, 0.0), (40, float(r)))

    def bue(self, p, r, fra, til, lag="0"):
        self._e((0, "ARC"), (8, self._lag_av(lag)), (10, float(p[0])), (20, float(p[1])), (30, 0.0), (40, float(r)), (50, float(fra)), (51, float(til)))

    def polylinje(self, pts, lukket=False, lag="0"):
        l = self._lag_av(lag)
        self._e((0, "POLYLINE"), (8, l), (66, 1), (10, 0.0), (20, 0.0), (30, 0.0), (70, 1 if lukket else 0))
        for q in pts:
            self._e((0, "VERTEX"), (8, l), (10, float(q[0])), (20, float(q[1])), (30, 0.0))
        self._e((0, "SEQEND"), (8, l))

    def tekst(self, p, tekst, h, vinkel=0.0, anker="midt", lag="0"):
        """anker: start (venstre), midt eller end (høyre); grunnlinjen ligger i p."""
        just = {"start": 0, "end": 2}.get(anker, 1)
        par = [(0, "TEXT"), (8, self._lag_av(lag)), (10, float(p[0])), (20, float(p[1])), (30, 0.0), (40, float(h)), (1, _tekst_dxf(tekst))]
        if vinkel:
            par.append((50, float(vinkel)))
        if just:
            par += [(72, just), (11, float(p[0])), (21, float(p[1])), (31, 0.0)]
        self._e(*par)

    def lagre(self, sti, enhet_mm=True):
        ut = ["0\nSECTION\n2\nHEADER",
              "9\n$ACADVER\n1\nAC1009", "9\n$DWGCODEPAGE\n3\nANSI_1252",
              f"9\n$INSUNITS\n70\n{4 if enhet_mm else 6}", "9\n$MEASUREMENT\n70\n1",
              "0\nENDSEC",
              "0\nSECTION\n2\nTABLES",
              "0\nTABLE\n2\nLTYPE\n70\n2",
              "0\nLTYPE\n2\nCONTINUOUS\n70\n0\n3\nSolid line\n72\n65\n73\n0\n40\n0.0",
              "0\nLTYPE\n2\nDASHED\n70\n0\n3\n__ __ __\n72\n65\n73\n2\n40\n600.0\n49\n400.0\n49\n-200.0",
              "0\nENDTAB",
              f"0\nTABLE\n2\nLAYER\n70\n{len(self.lag) + 1}",
              "0\nLAYER\n2\n0\n70\n0\n62\n7\n6\nCONTINUOUS"]
        for navn, farge in self.lag.items():
            if navn != "0":
                ut.append(f"0\nLAYER\n2\n{_tekst_dxf(navn)}\n70\n0\n62\n{int(farge)}\n6\nCONTINUOUS")
        ut += ["0\nENDTAB", "0\nENDSEC", "0\nSECTION\n2\nENTITIES"]
        ut += self.enheter
        ut += ["0\nENDSEC", "0\nEOF"]
        with open(sti, "w", encoding="cp1252", errors="replace", newline="\r\n") as fh:
            fh.write("\n".join(ut) + "\n")
        return sti


# ------------------------------------------------------------------ leser
ENHET_M = {0: 0.001, 1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0, 14: 0.1}


def _par(sti):
    with open(sti, "rb") as fh:
        rå = fh.read()
    if rå.startswith(b"AutoCAD Binary DXF"):
        raise ValueError("Binær DXF støttes ikke. Lagre som ASCII-DXF.")
    try:
        tekst = rå.decode("utf-8")
    except UnicodeDecodeError:
        tekst = rå.decode("cp1252", errors="replace")
    linjer = tekst.splitlines()
    for i in range(0, len(linjer) - 1, 2):
        try:
            yield int(linjer[i].strip()), linjer[i + 1].strip()
        except ValueError:
            continue


def _enheter(par):
    """Deler parstrømmen i header, blokker og modellrom. Hver enhet er (type, [(kode, verdi)])."""
    seksjon, blokker, modell, header = None, {}, [], {}
    blokk, gjeldende, forrige_var = None, None, None

    def avslutt(e):
        nonlocal blokk
        if e is None:
            return
        typ = e[0]
        if typ == "BLOCK":
            d = dict(e[1])
            blokk = d.get(2, "")
            blokker[blokk] = {"base": (float(d.get(10, 0)), float(d.get(20, 0))), "enheter": []}
        elif typ == "ENDBLK":
            blokk = None
        elif seksjon == "BLOCKS" and blokk is not None:
            blokker[blokk]["enheter"].append(e)
        elif seksjon == "ENTITIES":
            modell.append(e)

    for kode, v in par:
        if kode == 0:
            avslutt(gjeldende)
            gjeldende = None
            if v == "SECTION":
                seksjon = "?"
            elif v == "ENDSEC":
                seksjon = None
            elif seksjon in ("ENTITIES", "BLOCKS"):
                gjeldende = (v, [])
            continue
        if seksjon == "?" and kode == 2:
            seksjon = v
        elif seksjon == "HEADER":
            if kode == 9:
                forrige_var = v
            elif forrige_var and forrige_var not in header:
                header[forrige_var] = v
        elif gjeldende is not None:
            gjeldende[1].append((kode, v))
    avslutt(gjeldende)
    return header, blokker, modell


def _bue_pts(cx, cy, r, a0, a1, tol):
    if a1 < a0:
        a1 += 360.0
    n = max(4, int(math.ceil(math.radians(a1 - a0) * r / max(tol, 1e-9) ** 0.5 / 4)))
    n = min(n, 256)
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def les_linjer(sti, tol=10.0, maks=4_000_000):
    """Returnerer (enhet i meter, [ [ (x,y), ... ] polylinjer ]) i filas enheter."""
    header, blokker, modell = _enheter(_par(sti))
    try:
        enhet = ENHET_M.get(int(header.get("$INSUNITS", 4)), 0.001)
    except ValueError:
        enhet = 0.001
    ut = []
    teller = [0]

    def legg(pts, T):
        if len(pts) >= 2:
            ut.append([T(p) for p in pts])
            teller[0] += len(pts)

    def tolk(enh, T, dybde):
        i = 0
        while i < len(enh):
            typ, par = enh[i]
            d = {}
            for k, v in par:
                d.setdefault(k, v)
            f = lambda k, std=0.0: float(d.get(k, std))
            try:
                if typ == "LINE":
                    legg([(f(10), f(20)), (f(11), f(21))], T)
                elif typ == "LWPOLYLINE":
                    xs = [float(v) for k, v in par if k == 10]
                    ys = [float(v) for k, v in par if k == 20]
                    pts = list(zip(xs, ys))
                    if int(d.get(70, 0)) & 1 and pts:
                        pts.append(pts[0])
                    legg(pts, T)
                elif typ == "POLYLINE":
                    lukket = int(d.get(70, 0)) & 1
                    pts = []
                    i += 1
                    while i < len(enh) and enh[i][0] == "VERTEX":
                        dv = dict(enh[i][1])
                        pts.append((float(dv.get(10, 0)), float(dv.get(20, 0))))
                        i += 1
                    if lukket and pts:
                        pts.append(pts[0])
                    legg(pts, T)
                    continue
                elif typ == "CIRCLE":
                    legg(_bue_pts(f(10), f(20), f(40), 0, 360, tol), T)
                elif typ == "ARC":
                    legg(_bue_pts(f(10), f(20), f(40), f(50), f(51), tol), T)
                elif typ == "ELLIPSE":
                    cx, cy, mx, my, k = f(10), f(20), f(11), f(21), f(40, 1)
                    a0, a1 = f(41), f(42, 2 * math.pi)
                    if a1 < a0:
                        a1 += 2 * math.pi
                    n = 64
                    pts = []
                    for j in range(n + 1):
                        t = a0 + (a1 - a0) * j / n
                        pts.append((cx + mx * math.cos(t) - k * my * math.sin(t), cy + my * math.cos(t) + k * mx * math.sin(t)))
                    legg(pts, T)
                elif typ == "SPLINE":
                    xs = [float(v) for k, v in par if k == 11] or [float(v) for k, v in par if k == 10]
                    ys = [float(v) for k, v in par if k == 21] or [float(v) for k, v in par if k == 20]
                    legg(list(zip(xs, ys)), T)
                elif typ == "INSERT" and dybde < 4:
                    b = blokker.get(d.get(2, ""))
                    if b:
                        ix, iy = f(10), f(20)
                        sx, sy = f(41, 1), f(42, 1)
                        rot = math.radians(f(50))
                        bx, by = b["base"]
                        c, s = math.cos(rot), math.sin(rot)
                        nc, nr = int(d.get(70, 1)) or 1, int(d.get(71, 1)) or 1
                        dc, dr = f(44), f(45)
                        for ci in range(nc):
                            for ri in range(nr):
                                ox, oy = ci * dc, ri * dr
                                def T2(p, T=T, ox=ox, oy=oy, ix=ix, iy=iy, sx=sx, sy=sy, c=c, s=s, bx=bx, by=by):
                                    x, y = (p[0] - bx) * sx + ox, (p[1] - by) * sy + oy
                                    return T((ix + x * c - y * s, iy + x * s + y * c))
                                tolk(b["enheter"], T2, dybde + 1)
            except (ValueError, KeyError):
                pass
            if teller[0] > maks:
                return
            i += 1

    tolk(modell, lambda p: p, 0)
    return enhet, ut
