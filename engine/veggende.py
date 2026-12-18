"""Veggende (som Wall End i ArchiCAD): en fri veggende kan være rett, rund eller skrå. Formen lagres på veggen og
legges på igjen hver gang veggen bygges på nytt (flytting, ny høyde, ny tykkelse), så den følger veggen.
Rund ende er en halvsirkel over hele tykkelsen; skrå ende skjæres i en vinkel fra innsiden."""
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl
import ifcopenshell.util.representation as urep

API = ifcopenshell.api.run
PSET = "ViddeArch_Veggende"
FORMER = ("rett", "rund", "skra")


class Veggende:
    def _koblede_ender(self, w):
        k = set()
        for rel in self.f.by_type("IfcRelConnectsPathElements"):
            if rel.RelatingElement == w:
                k.add(rel.RelatingConnectionType)
            elif rel.RelatedElement == w:
                k.add(rel.RelatedConnectionType)
        return k

    def veggende_data(self, w):
        d = uel.get_pset(w, PSET) or {}
        return {"start": d.get("Start") or "rett", "slutt": d.get("Slutt") or "rett", "vinkelStart": float(d.get("VinkelStart") or 45),
                "vinkelSlutt": float(d.get("VinkelSlutt") or 45), "koblet": sorted(self._koblede_ender(w))}

    def sett_veggende(self, ids, ende="slutt", form="rund", vinkel=45.0):
        if form not in FORMER:
            raise ValueError("Veggenden må være rett, rund eller skrå")
        if ende not in ("start", "slutt", "begge"):
            raise ValueError("Velg start, slutt eller begge ender")
        v = float(vinkel)
        if form == "skra" and not 5 <= v <= 75:
            raise ValueError("Vinkelen på en skrå ende må være mellom 5° og 75°")

        def fn():
            berort = set()
            for gid in ids:
                w = self.f.by_guid(gid)
                if not w.is_a("IfcWall"):
                    continue
                ny = {}
                for e in (("start", "slutt") if ende == "begge" else (ende,)):
                    ny["Start" if e == "start" else "Slutt"] = form
                    ny["VinkelStart" if e == "start" else "VinkelSlutt"] = v
                self._fjern_veggende(w)
                self._pset(w, PSET, ny)
                self._bruk_veggende(w)
                berort.add(gid)
            if not berort:
                raise ValueError("Velg en eller flere vegger")
            return {"vegger": list(berort)}, berort
        return self.kjor(fn)

    def _fjern_veggende(self, w):
        """Tar bort forrige endeform (bare hvis den fortsatt ligger øverst i geometrien)."""
        d = uel.get_pset(w, PSET) or {}
        body = urep.get_representation(w, "Model", "Body", "MODEL_VIEW")
        if not body or not d.get("Rep") or not d.get("Base"):
            return
        if len(body.Items) == 1 and body.Items[0].id() == int(d["Rep"]):
            try:
                body.Items = [self.f.by_id(int(d["Base"]))]
                body.RepresentationType = "Clipping" if body.Items[0].is_a("IfcBooleanResult") else "SweptSolid"
            except RuntimeError:
                pass

    def _bruk_veggende(self, w):
        d = uel.get_pset(w, PSET) or {}
        former = {"ATSTART": d.get("Start") or "rett", "ATEND": d.get("Slutt") or "rett"}
        if all(f == "rett" for f in former.values()):
            return False
        body = urep.get_representation(w, "Model", "Body", "MODEL_VIEW")
        if not body or len(body.Items) != 1:
            return False
        item = body.Items[0]
        if d.get("Rep") and item.id() == int(d["Rep"]):
            return False  # allerede lagt på
        c = self._veggprofil(w) if hasattr(self, "_veggprofil") else None
        if c is None:
            return False
        pts = self._profilpunkter(c)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        s = self.skala
        x0, x1, y0, y1 = min(xs) * s, max(xs) * s, min(ys) * s, max(ys) * s
        T = y1 - y0
        base = item
        while base.is_a("IfcBooleanResult"):
            base = base.FirstOperand
        H = float(base.Depth) * s if base.is_a("IfcExtrudedAreaSolid") else 10.0
        koblet = self._koblede_ender(w)
        ny = item
        for ende, form in former.items():
            if form == "rett" or ende in koblet:
                continue
            slutt = ende == "ATEND"
            xe = x1 if slutt else x0
            sg = 1.0 if slutt else -1.0
            if form == "rund":
                r = T / 2
                yc = (y0 + y1) / 2
                cx = xe - sg * r
                e_ = 0.05
                P = [(cx, yc - r - e_), (xe + sg * e_, yc - r - e_), (xe + sg * e_, yc + r + e_), (cx, yc + r + e_), (cx, yc + r)]
                n = 16
                for i in range(1, n):
                    th = math.pi / 2 - math.pi * i / n
                    P.append((cx + sg * r * math.cos(th), yc + r * math.sin(th)))
                P.append((cx, yc - r))
                cp = [self.f.createIfcCartesianPoint([self.tilp(x), self.tilp(y)]) for x, y in P]
                prof = self.f.createIfcArbitraryClosedProfileDef("AREA", None, self.f.createIfcPolyline(cp + [cp[0]]))
                pl = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([0.0, 0.0, self.tilp(-1.0)]), None, None)
                kutter = self.f.createIfcExtrudedAreaSolid(prof, pl, self.f.createIfcDirection([0.0, 0.0, 1.0]), self.tilp(H + 2.0))
                ny = self.f.createIfcBooleanResult("DIFFERENCE", ny, kutter)
            else:
                a = math.radians(float(d.get("VinkelSlutt" if slutt else "VinkelStart") or 45))
                # innsiden (y0) beholder full lengde; planet gjennom hjørnet der
                ny = API("geometry.clip_solid", self.f, item=ny, location=[xe, y0, 0.0], normal=[sg * math.cos(a), math.sin(a), 0.0], element=w)
        if ny is item:
            return False
        body.Items = [ny]
        body.RepresentationType = "Clipping" if ny.is_a("IfcBooleanClippingResult") else "CSG"
        self._pset(w, PSET, {"Rep": ny.id(), "Base": item.id()})
        return True

    def oppdater_veggender(self, berort):
        ut = set()
        for g in list(berort or []):
            try:
                w = self.f.by_guid(g)
            except RuntimeError:
                continue
            if not w.is_a("IfcWall") or not uel.get_pset(w, PSET):
                continue
            try:
                if self._bruk_veggende(w):
                    ut.add(g)
            except Exception:
                pass
        return ut
