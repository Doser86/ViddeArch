# ViddeArch – tverrsnitt og materialer for statikk.
# Tverrsnittsverdiene regnes ut av profilmålene (egne formler og numerisk integrasjon) – ingen tabeller kopiert.
# Materialfastheter er standardverdier for fasthetsklassene; partialfaktorer etter norsk nasjonalt tillegg.
# Verdiene skal kontrolleres av den som prosjekterer.
# Enheter: mm for mål, N/mm² for spenning og E-modul.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

from shapely.geometry import Polygon, box, Point
from shapely import affinity

# ---------------------------------------------------------------- profilmål (h, b, tw, tf, r) i mm
IPE = {80: (80, 46, 3.8, 5.2, 5), 100: (100, 55, 4.1, 5.7, 7), 120: (120, 64, 4.4, 6.3, 7), 140: (140, 73, 4.7, 6.9, 7), 160: (160, 82, 5.0, 7.4, 9),
       180: (180, 91, 5.3, 8.0, 9), 200: (200, 100, 5.6, 8.5, 12), 220: (220, 110, 5.9, 9.2, 12), 240: (240, 120, 6.2, 9.8, 15), 270: (270, 135, 6.6, 10.2, 15),
       300: (300, 150, 7.1, 10.7, 15), 330: (330, 160, 7.5, 11.5, 18), 360: (360, 170, 8.0, 12.7, 18), 400: (400, 180, 8.6, 13.5, 21), 450: (450, 190, 9.4, 14.6, 21),
       500: (500, 200, 10.2, 16.0, 21), 550: (550, 210, 11.1, 17.2, 24), 600: (600, 220, 12.0, 19.0, 24)}
HEA = {100: (96, 100, 5.0, 8.0, 12), 120: (114, 120, 5.0, 8.0, 12), 140: (133, 140, 5.5, 8.5, 12), 160: (152, 160, 6.0, 9.0, 15), 180: (171, 180, 6.0, 9.5, 15),
       200: (190, 200, 6.5, 10.0, 18), 220: (210, 220, 7.0, 11.0, 18), 240: (230, 240, 7.5, 12.0, 21), 260: (250, 260, 7.5, 12.5, 24), 280: (270, 280, 8.0, 13.0, 24),
       300: (290, 300, 8.5, 14.0, 27), 320: (310, 300, 9.0, 15.5, 27), 340: (330, 300, 9.5, 16.5, 27), 360: (350, 300, 10.0, 17.5, 27), 400: (390, 300, 11.0, 19.0, 27),
       450: (440, 300, 11.5, 21.0, 27), 500: (490, 300, 12.0, 23.0, 27), 550: (540, 300, 12.5, 24.0, 27), 600: (590, 300, 13.0, 25.0, 27)}
HEB = {100: (100, 100, 6.0, 10.0, 12), 120: (120, 120, 6.5, 11.0, 12), 140: (140, 140, 7.0, 12.0, 12), 160: (160, 160, 8.0, 13.0, 15), 180: (180, 180, 8.5, 14.0, 15),
       200: (200, 200, 9.0, 15.0, 18), 220: (220, 220, 9.5, 16.0, 18), 240: (240, 240, 10.0, 17.0, 21), 260: (260, 260, 10.0, 17.5, 24), 280: (280, 280, 10.5, 18.0, 24),
       300: (300, 300, 11.0, 19.0, 27), 320: (320, 300, 11.5, 20.5, 27), 340: (340, 300, 12.0, 21.5, 27), 360: (360, 300, 12.5, 22.5, 27), 400: (400, 300, 13.5, 24.0, 27),
       450: (450, 300, 14.0, 26.0, 27), 500: (500, 300, 14.5, 28.0, 27), 550: (550, 300, 15.0, 29.0, 27), 600: (600, 300, 15.5, 30.0, 27)}
HEM = {100: (120, 106, 12.0, 20.0, 12), 120: (140, 126, 12.5, 21.0, 12), 140: (160, 146, 13.0, 22.0, 12), 160: (180, 166, 14.0, 23.0, 15), 180: (200, 186, 14.5, 24.0, 15),
       200: (220, 206, 15.0, 25.0, 18), 220: (240, 226, 15.5, 26.0, 18), 240: (270, 248, 18.0, 32.0, 21), 260: (290, 268, 18.0, 32.5, 24), 280: (310, 288, 18.5, 33.0, 24),
       300: (340, 310, 21.0, 39.0, 27)}
# UPE (parallelle flenser): h, b, tw, tf, r
UPE = {80: (80, 50, 4.0, 7.0, 10), 100: (100, 55, 4.5, 7.5, 10), 120: (120, 60, 5.0, 8.0, 12), 140: (140, 65, 5.0, 9.0, 12), 160: (160, 70, 5.5, 9.5, 12),
       180: (180, 75, 5.5, 10.5, 12), 200: (200, 80, 6.0, 11.0, 13), 220: (220, 85, 6.5, 12.0, 13), 240: (240, 90, 7.0, 12.5, 15), 270: (270, 95, 7.5, 13.5, 15),
       300: (300, 100, 9.5, 15.0, 15)}
SERIER = {"IPE": IPE, "HEA": HEA, "HEB": HEB, "HEM": HEM, "UPE": UPE}

# ---------------------------------------------------------------- materialer
STAAL = {  # fy for t ≤ 40 mm og 40 < t ≤ 80 mm, fu
    "S235": (235, 215, 360), "S275": (275, 255, 430), "S355": (355, 335, 490), "S420": (420, 390, 520), "S460": (460, 430, 540)}
STAAL_E, STAAL_G, STAAL_RHO = 210000.0, 81000.0, 7850.0
GAMMA_M0, GAMMA_M1, GAMMA_M2 = 1.05, 1.05, 1.25

# konstruksjonsvirke: fm, ft0, fc0, fv, E0mean, E0,05, ρk, ρmean
TRE = {"C14": (14, 7.2, 16, 3.0, 7000, 4700, 290, 350), "C16": (16, 8.5, 17, 3.2, 8000, 5400, 310, 370), "C18": (18, 10, 18, 3.4, 9000, 6000, 320, 380),
       "C20": (20, 11.5, 19, 3.6, 9500, 6400, 330, 400), "C22": (22, 13, 20, 3.8, 10000, 6700, 340, 410), "C24": (24, 14.5, 21, 4.0, 11000, 7400, 350, 420),
       "C27": (27, 16.5, 22, 4.0, 11500, 7700, 360, 430), "C30": (30, 19, 24, 4.0, 12000, 8000, 380, 460), "C35": (35, 22.5, 25, 4.0, 13000, 8700, 390, 470),
       "C40": (40, 26, 27, 4.0, 14000, 9400, 400, 480), "C45": (45, 30, 29, 4.0, 15000, 10100, 410, 490), "C50": (50, 33.5, 30, 4.0, 16000, 10700, 430, 520),
       # limtre (homogent h, kombinert c)
       "GL20h": (20, 16, 20, 3.5, 8400, 7000, 340, 370), "GL22h": (22, 17.6, 22, 3.5, 10500, 8800, 370, 410), "GL24h": (24, 19.2, 24, 3.5, 11500, 9600, 385, 420),
       "GL26h": (26, 20.8, 26, 3.5, 12100, 10100, 405, 445), "GL28h": (28, 22.3, 28, 3.5, 12600, 10500, 425, 460), "GL30h": (30, 24, 30, 3.5, 13600, 11300, 430, 480),
       "GL32h": (32, 25.6, 32, 3.5, 14200, 11800, 440, 490), "GL20c": (20, 15, 18.5, 3.5, 10400, 8600, 355, 390), "GL22c": (22, 16, 20, 3.5, 10400, 8600, 355, 390),
       "GL24c": (24, 17, 21.5, 3.5, 11000, 9100, 365, 400), "GL26c": (26, 19, 23.5, 3.5, 12000, 10000, 385, 420), "GL28c": (28, 19.5, 24, 3.5, 12500, 10400, 390, 420),
       "GL30c": (30, 19.5, 24.5, 3.5, 13000, 10800, 390, 430), "GL32c": (32, 19.5, 24.5, 3.5, 13500, 11200, 400, 440),
       # LVL (typiske produktverdier for kantstilt LVL – produsentens verdier gjelder)
       "LVL": (44, 36, 35, 4.2, 13800, 11600, 480, 510)}
GAMMA_M_TRE = {"C": 1.25, "GL": 1.15, "LVL": 1.2}
# kmod: klimaklasse 1 og 2, klimaklasse 3 – for lastvarighet permanent, lang, middels, kort, øyeblikkelig
KMOD = {1: (0.6, 0.7, 0.8, 0.9, 1.1), 2: (0.6, 0.7, 0.8, 0.9, 1.1), 3: (0.5, 0.55, 0.65, 0.7, 0.9)}
KDEF = {1: 0.6, 2: 0.8, 3: 2.0}
VARIGHET = ("permanent", "lang", "middels", "kort", "øyeblikkelig")

BETONG = {f"B{f}": f for f in (20, 25, 30, 35, 40, 45, 50, 55, 60)}
GAMMA_C, GAMMA_S, ALFA_CC = 1.5, 1.15, 0.85
ARMERING = {"B500NC": 500.0}


def betongverdier(klasse):
    fck = float(BETONG[klasse])
    fcm = fck + 8
    return {"fck": fck, "fcd": ALFA_CC * fck / GAMMA_C, "fcm": fcm, "fctm": 0.3 * fck ** (2 / 3), "Ecm": 22000 * (fcm / 10) ** 0.3, "rho": 2500.0}


def stalverdier(klasse, t=0.0):
    fy1, fy2, fu = STAAL[klasse]
    return {"fy": float(fy1 if t <= 40 else fy2), "fu": float(fu), "E": STAAL_E, "G": STAAL_G, "rho": STAAL_RHO}


def treverdier(klasse):
    fm, ft0, fc0, fv, E, E05, rk, rm = TRE[klasse]
    gm = GAMMA_M_TRE["GL" if klasse.startswith("GL") else ("LVL" if klasse == "LVL" else "C")]
    return {"fm": fm, "ft0": ft0, "fc0": fc0, "fv": fv, "E": float(E), "E05": float(E05), "G": E / 16.0, "rho": float(rm), "rhok": float(rk), "gm": gm,
            "kh_hmax": 600 if klasse.startswith("GL") else 150}


def materiale(navn):
    """Materialet fra et navn som «Stål S355», «S235», «Konstruksjonsvirke C24», «Limtre GL30c», «LVL», «Betong B35»."""
    n = (navn or "").replace("Stål", "").replace("Konstruksjonsvirke", "").replace("Limtre", "").replace("Betong", "").strip()
    for k in STAAL:
        if k in n:
            return {"art": "stal", "klasse": k, **stalverdier(k)}
    for k in sorted(TRE, key=len, reverse=True):
        if k.lower() in n.lower():
            return {"art": "tre", "klasse": k, **treverdier(k)}
    for k in BETONG:
        if k in n:
            return {"art": "betong", "klasse": k, **betongverdier(k)}
    return None


# ---------------------------------------------------------------- tverrsnittsverdier
def i_profil(h, b, tw, tf, r):
    """Dobbeltsymmetrisk I/H-profil med rotradius. Gir A (mm²), Iy, Iz (mm⁴), Wely, Welz, Wply, Wplz (mm³), It, Iw, iy, iz, Avz."""
    hw = h - 2 * tf
    A = 2 * b * tf + hw * tw + (4 - math.pi) * r ** 2
    Iy = (b * h ** 3 - (b - tw) * hw ** 3) / 12 + 0.03 * r ** 4 + 0.2146 * r ** 2 * (hw - 0.4468 * r) ** 2
    Iz = (2 * tf * b ** 3 + hw * tw ** 3) / 12 + 0.03 * r ** 4 + 0.2146 * r ** 2 * (tw + 0.4468 * r) ** 2
    Wply = tw * h ** 2 / 4 + (b - tw) * (h - tf) * tf + (4 - math.pi) / 2 * r ** 2 * (hw) + (3 * math.pi - 10) / 3 * r ** 3
    Wplz = b ** 2 * tf / 2 + hw * tw ** 2 / 4 + r ** 3 * (10 / 3 - math.pi) + (2 - math.pi / 2) * tw * r ** 2
    # torsjon: tynnveggede plater pluss tilskudd fra overgangen steg–flens
    alfa = -0.042 + 0.2204 * tw / tf + 0.1355 * r / tf - 0.0865 * r * tw / tf ** 2 - 0.0725 * tw ** 2 / tf ** 2
    D = ((tf + r) ** 2 + (r + 0.25 * tw) * tw) / (2 * r + tf)
    It = 2 / 3 * b * tf ** 3 + 1 / 3 * (h - 2 * tf) * tw ** 3 + 2 * alfa * D ** 4 - 0.420 * tf ** 4
    Iw = Iz * (h - tf) ** 2 / 4
    Avz = max(A - 2 * b * tf + (tw + 2 * r) * tf, hw * tw)
    return _ferdig({"form": "I", "h": h, "b": b, "tw": tw, "tf": tf, "r": r, "A": A, "Iy": Iy, "Iz": Iz, "Wely": 2 * Iy / h, "Welz": 2 * Iz / b,
                    "Wply": Wply, "Wplz": Wplz, "It": It, "Iw": Iw, "Avz": Avz, "Avy": 2 * b * tf})


def _poly_verdier(p):
    """A, sentroide og I om sentroiden for et polygon (med hull) – Greens teorem."""
    def ring(c):
        A = Sx = Sy = Ixx = Iyy = 0.0
        for (x0, y0), (x1, y1) in zip(c[:-1], c[1:]):
            k = x0 * y1 - x1 * y0
            A += k; Sx += (x0 + x1) * k; Sy += (y0 + y1) * k
            Iyy += (x0 ** 2 + x0 * x1 + x1 ** 2) * k; Ixx += (y0 ** 2 + y0 * y1 + y1 ** 2) * k
        return A / 2, Sx / 6, Sy / 6, Ixx / 12, Iyy / 12
    from shapely.geometry.polygon import orient
    p = orient(p, 1.0)  # ytterkant mot klokka, hull med klokka: hullene trekkes fra av seg selv
    tot = [0.0] * 5
    for r in [p.exterior, *p.interiors]:
        tot = [a + b for a, b in zip(tot, ring(list(r.coords)))]
    A, Sx, Sy, Ixx, Iyy = tot
    cx, cy = Sx / A, Sy / A
    return A, cx, cy, Ixx - A * cy ** 2, Iyy - A * cx ** 2


def _wpl(p, akse):
    """Plastisk motstandsmoment om aksen gjennom halveringslinjen for arealet (akse "y": vannrett linje)."""
    x0, y0, x1, y1 = p.bounds
    lo, hi = (y0, y1) if akse == "y" else (x0, x1)
    A = p.area
    for _ in range(60):
        m = (lo + hi) / 2
        del_ = p.intersection(box(x0 - 1, y0 - 1, x1 + 1, m) if akse == "y" else box(x0 - 1, y0 - 1, m, y1 + 1)).area
        if del_ < A / 2:
            lo = m
        else:
            hi = m
    m = (lo + hi) / 2
    nede = p.intersection(box(x0 - 1, y0 - 1, x1 + 1, m) if akse == "y" else box(x0 - 1, y0 - 1, m, y1 + 1))
    oppe = p.difference(nede)
    if akse == "y":
        return abs(nede.area * (m - nede.centroid.y)) + abs(oppe.area * (oppe.centroid.y - m))
    return abs(nede.area * (m - nede.centroid.x)) + abs(oppe.area * (oppe.centroid.x - m))


def _avrundet_rekt(b, h, r):
    if r <= 0:
        return box(-b / 2, -h / 2, b / 2, h / 2)
    return box(-b / 2 + r, -h / 2 + r, b / 2 - r, h / 2 - r).buffer(r, 16)


def hulprofil(h, b, t, kaldformet=True):
    """Rektangulært hulprofil. Kaldformet: utvendig radius 2t (t ≤ 6), 2,5t (t ≤ 10), ellers 3t; varmformet: 1,5t."""
    ro = (2.0 if t <= 6 else 2.5 if t <= 10 else 3.0) * t if kaldformet else 1.5 * t
    ri = max(ro - t, 0.0)
    p = _avrundet_rekt(b, h, ro).difference(_avrundet_rekt(b - 2 * t, h - 2 * t, ri))
    A, _, _, Iy, Iz = _poly_verdier(p)
    # torsjon (Bredt): midtlinjen
    hm, bm, rm = h - t, b - t, ro - t / 2
    Ap = hm * bm - rm ** 2 * (4 - math.pi)
    pm = 2 * (hm + bm) - 2 * rm * (4 - math.pi)
    It = 4 * Ap ** 2 * t / pm + t ** 3 * pm / 3
    return _ferdig({"form": "RHS", "h": h, "b": b, "t": t, "A": A, "Iy": Iy, "Iz": Iz, "Wely": 2 * Iy / h, "Welz": 2 * Iz / b,
                    "Wply": _wpl(p, "y"), "Wplz": _wpl(p, "z"), "It": It, "Iw": 0.0, "Avz": A * h / (b + h), "Avy": A * b / (b + h)})


def ror(d, t):
    di = d - 2 * t
    A = math.pi / 4 * (d ** 2 - di ** 2)
    I = math.pi / 64 * (d ** 4 - di ** 4)
    return _ferdig({"form": "CHS", "h": d, "b": d, "t": t, "A": A, "Iy": I, "Iz": I, "Wely": 2 * I / d, "Welz": 2 * I / d,
                    "Wply": (d ** 3 - di ** 3) / 6, "Wplz": (d ** 3 - di ** 3) / 6, "It": 2 * I, "Iw": 0.0, "Avz": 2 * A / math.pi, "Avy": 2 * A / math.pi})


def u_profil(h, b, tw, tf, r):
    """U-profil med parallelle flenser (uten flensavrunding). Sentroiden ligger nær steget; aksene gjennom sentroiden."""
    p = box(0, 0, b, h).difference(box(tw, tf, b + 1, h - tf))
    if r > 0:
        p = p.union(box(tw, tf, tw + r, tf + r).difference(Point(tw + r, tf + r).buffer(r, 16)))
        p = p.union(box(tw, h - tf - r, tw + r, h - tf).difference(Point(tw + r, h - tf - r).buffer(r, 16)))
    A, cx, cy, Iy, Iz = _poly_verdier(p)
    It = (2 * b * tf ** 3 + (h - 2 * tf) * tw ** 3) / 3
    return _ferdig({"form": "U", "h": h, "b": b, "tw": tw, "tf": tf, "r": r, "A": A, "Iy": Iy, "Iz": Iz, "Wely": 2 * Iy / h, "Welz": Iz / max(b - cx, cx),
                    "Wply": _wpl(p, "y"), "Wplz": _wpl(p, "z"), "It": It, "Iw": tf * b ** 3 * h ** 2 / 12 * (3 * b * tf + 2 * h * tw) / (6 * b * tf + h * tw),
                    "Avz": h * tw, "Avy": 2 * b * tf, "ys": cx})


def rektangel(b, h):
    """Massivt rektangel (tre, betong): b bredde, h høyde. It etter tynn/tykk-formel."""
    a, c = max(b, h), min(b, h)
    It = a * c ** 3 * (1 / 3 - 0.21 * c / a * (1 - c ** 4 / (12 * a ** 4)))
    return _ferdig({"form": "rekt", "h": h, "b": b, "A": b * h, "Iy": b * h ** 3 / 12, "Iz": h * b ** 3 / 12, "Wely": b * h ** 2 / 6, "Welz": h * b ** 2 / 6,
                    "Wply": b * h ** 2 / 4, "Wplz": h * b ** 2 / 4, "It": It, "Iw": 0.0, "Avz": b * h, "Avy": b * h})


def sirkel(d):
    I = math.pi * d ** 4 / 64
    return _ferdig({"form": "sirkel", "h": d, "b": d, "A": math.pi * d ** 2 / 4, "Iy": I, "Iz": I, "Wely": 2 * I / d, "Welz": 2 * I / d,
                    "Wply": d ** 3 / 6, "Wplz": d ** 3 / 6, "It": 2 * I, "Iw": 0.0, "Avz": 0.9 * math.pi * d ** 2 / 4, "Avy": 0.9 * math.pi * d ** 2 / 4})


def _ferdig(d):
    d["iy"] = math.sqrt(d["Iy"] / d["A"])
    d["iz"] = math.sqrt(d["Iz"] / d["A"])
    return d


def tverrsnitt(navn):
    """Tverrsnitt fra et profilnavn: «IPE 300», «HEB 200», «HEM 160», «UPE 200», «KFHR 100x100x5», «VKR 120x80x6»,
    «Rør 114,3x5», «48×198» (rektangel b×h), «Ø300» (massiv sirkel)."""
    n = (navn or "").strip().replace("×", "x").replace(",", ".")
    deler = n.split()
    if deler and deler[0].upper() in SERIER:
        h, b, tw, tf, r = SERIER[deler[0].upper()][int(float(deler[1]))]
        return {"navn": navn, **(u_profil(h, b, tw, tf, r) if deler[0].upper() == "UPE" else i_profil(h, b, tw, tf, r))}
    if deler and deler[0].upper() in ("KFHR", "VKR", "RHS", "SHS"):
        v = [float(x) for x in deler[1].split("x")]
        h, b, t = (v[0], v[0], v[1]) if len(v) == 2 else (v[0], v[1], v[2])
        return {"navn": navn, **hulprofil(h, b, t, kaldformet=deler[0].upper() == "KFHR")}
    if deler and deler[0].lower() in ("rør", "ror", "chs"):
        d, t = [float(x) for x in deler[1].split("x")]
        return {"navn": navn, **ror(d, t)}
    if n.startswith("Ø"):
        return {"navn": navn, **sirkel(float(n[1:]))}
    if "x" in n:
        b, h = [float(x) for x in n.split()[0].split("x")[:2]]
        return {"navn": navn, **rektangel(b, h)}
    raise ValueError(f"Ukjent tverrsnitt: {navn}")


def alle_profiler():
    ut = [f"{s} {k}" for s, t in SERIER.items() for k in t]
    ut += [f"KFHR {a}x{a}x{t}" for a in (40, 50, 60, 70, 80, 90, 100, 120, 140, 150, 160, 180, 200, 250, 300) for t in (3, 4, 5, 6, 8, 10) if t * 8 <= a]
    ut += [f"KFHR {h}x{b}x{t}" for h, b in ((60, 40), (80, 40), (100, 50), (100, 60), (120, 60), (120, 80), (140, 80), (150, 100), (160, 80), (200, 100), (250, 150), (300, 200))
           for t in (3, 4, 5, 6, 8) if t * 8 <= b]
    ut += [f"VKR {a}x{a}x{t}" for a in (80, 100, 120, 150, 200, 250, 300) for t in (5, 6, 8, 10, 12) if t * 10 <= a]
    ut += [f"Rør {d}x{t}" for d, t in ((48.3, 4), (60.3, 4), (76.1, 4), (88.9, 5), (114.3, 5), (139.7, 6), (168.3, 6), (219.1, 8), (273, 10), (323.9, 10))]
    return ut
