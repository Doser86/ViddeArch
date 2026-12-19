# Testdata: plantegning i DXF (hus 10 × 7 m, yttervegg 250, vindu med glasslinje, dør med slagbue, innervegg 98).
# Brukes av test_motor.py.
import math

from egen_dxf import DxfSkriver


def lag(sti):
    d = DxfSkriver()
    T = 250  # mm
    def rekt_med_hull(x0, y0, x1, y1, hull):  # hull: list of (side, s0, s1) along sides 0:bunn 1:høyre 2:topp 3:venstre
        sider = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
        for i, (a, b) in enumerate(sider):
            L = math.dist(a, b); u = ((b[0]-a[0])/L, (b[1]-a[1])/L)
            brudd = sorted((s0, s1) for (si, s0, s1) in hull if si == i)
            s = 0
            for s0, s1 in brudd + [(L, L)]:
                if s0 > s:
                    d.linje((a[0]+u[0]*s, a[1]+u[1]*s), (a[0]+u[0]*s0, a[1]+u[1]*s0))
                s = s1
    # ytre og indre omriss (10 × 7 m), vindu i bunnen 2000–3200, dør i bunnen 6000–6900
    rekt_med_hull(0, 0, 10000, 7000, [(0, 2000, 3200), (0, 6000, 6900)])
    rekt_med_hull(T, T, 10000-T, 7000-T, [(0, 2000-T, 3200-T), (0, 6000-T, 6900-T)])
    # vinduets glasslinje midt i veggen, og karmlinjer på tvers
    d.linje((2000, T/2), (3200, T/2)); d.linje((2000, 0), (2000, T)); d.linje((3200, 0), (3200, T))
    # døras slagbue og dørblad
    d.bue((6000, T), 900, 0, 90); d.linje((6000, T), (6000, T+900))
    # innervegg 98 mm midt i huset (fra innsiden av bunnveggen til innsiden av toppveggen)
    d.linje((5000, T), (5000, 7000-T)); d.linje((5098, T), (5098, 7000-T))
    d.lagre(sti)
    return sti
