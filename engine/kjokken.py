# Kjøkkenrad: tegn en linje langs veggen, og raden fylles med benkeskap (60 cm), oppvaskkum og komfyr, med overskap og
# ventilator over. Skapene vender inn i rommet; veggsiden finnes automatisk.
import math
import numpy as np
from shapely.geometry import Point


class Kjokken:
    def kjokkenrad(self, p1, p2, etasje_id, oppvask=True, komfyr=True, overskap=True):
        p1, p2 = np.array(p1[:2], float), np.array(p2[:2], float)
        L = float(np.linalg.norm(p2 - p1))
        if L < 0.6:
            raise ValueError("Kjøkkenraden må være minst 600 mm lang")
        u = (p2 - p1) / L
        n = np.array([-u[1], u[0]])
        e = self.etasje(etasje_id)
        try:
            vegger = self._veggomriss(e)
        except Exception:
            vegger = None
        m = (p1 + p2) / 2
        side = 1
        if vegger is not None and not vegger.is_empty:
            from shapely.geometry import Polygon
            dv = vegger.distance(Point(*(m + n * 0.3)))
            dh = vegger.distance(Point(*(m - n * 0.3)))
            # skapene står inne i bygget: siden der et punkt 0,8 m ut ligger innenfor ytterveggene er rommet
            konv = [Polygon(g.exterior) for g in getattr(vegger, "geoms", [vegger]) if g.geom_type == "Polygon"]
            inne_v = any(k.contains(Point(*(m + n * 0.8))) for k in konv)
            inne_h = any(k.contains(Point(*(m - n * 0.8))) for k in konv)
            if inne_v != inne_h:
                side = -1 if inne_v else 1  # veggen ligger på motsatt side av rommet
            else:
                side = 1 if dv <= dh else -1
        if side < 0:  # veggen til høyre: gå motsatt vei, så veggen alltid er til venstre for retningen
            p1, p2, u, n = p2, p1, -u, -n
        # linjen flyttes til veggflaten (tegnet i veggen eller litt ut i rommet), med 5 mm luft bak skapene
        if vegger is not None and not vegger.is_empty:
            m = (p1 + p2) / 2
            v_ = vegger.buffer(0.001)
            if v_.contains(Point(*m)):
                t_ = 0.0
                while t_ < 0.8 and v_.contains(Point(*(m - n * t_))):
                    t_ += 0.005
                p1, p2 = p1 - n * t_, p2 - n * t_
            else:
                d_ = vegger.distance(Point(*m))
                if d_ < 0.3 and vegger.distance(Point(*(m + n * d_ * 1.01 + n * 0.002))) < 0.004:
                    p1, p2 = p1 + n * d_, p2 + n * d_
        moduler = []
        rest = L
        if oppvask and rest >= 0.8:
            moduler.append(("Oppvaskkum 80", 0.8))
            rest -= 0.8
        if komfyr and rest >= 0.6:
            moduler.append(("Komfyr 60", 0.6))
            rest -= 0.6
        fyll = []
        while rest >= 0.6 - 1e-6:
            fyll.append(("Benkeskap 60", 0.6))
            rest -= 0.6
        for navn, b in (("Benkeskap 40", 0.4), ("Benkeskap 30", 0.3)):
            if rest >= b - 1e-6:
                fyll.append((navn, b))
                rest -= b
        # rekkefølge: skap – oppvask – skap … – komfyr – skap (vanlig arbeidstriangel langs raden)
        rad = []
        k = [x for x in moduler if x[0].startswith("Oppvask")]
        kf = [x for x in moduler if x[0].startswith("Komfyr")]
        if fyll:
            rad.append(fyll.pop(0))
        rad += k
        midt = len(fyll) // 2
        rad += fyll[:midt] + kf + fyll[midt:]
        vinkel = math.degrees(math.atan2(u[1], u[0]))

        def fn():
            nye, berort = [], set()
            x = 0.0
            for navn, b in rad:
                o = p1 + u * x - n * 0.605  # bakkant (y = 0,6 i objektet) 5 mm fra veggen
                r, bb = self.objekt(navn, (float(o[0]), float(o[1])), etasje_id, vinkel)
                nye.append(r["id"])
                berort |= set(bb)
                if overskap and b >= 0.6 - 1e-6:
                    over = "Ventilator 60" if navn.startswith("Komfyr") else "Overskap 60"
                    r2, b2 = self.objekt(over, (float(o[0]), float(o[1])), etasje_id, vinkel)
                    nye.append(r2["id"])
                    berort |= set(b2)
                x += b
            return {"nye": nye, "lengde": round(x, 3), "rest": round(L - x, 3), "antall": len(rad)}, berort
        return self.kjor(fn)
