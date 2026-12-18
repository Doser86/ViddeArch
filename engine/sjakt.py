# Sjakt: hull i alle dekker og tak mellom to etasjer (som ArchiCADs åpning gjennom flere etasjer), for heis, ventilasjon og rør.
import uuid
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run


class Sjakt:
    def sjakt(self, punkter, fra_etasje, til_etasje=None, navn="Sjakt"):
        """Hull gjennom alle dekker og tak fra gulvet i fra_etasje til taket over til_etasje (None = øverste)."""
        from shapely.geometry import Polygon, MultiPoint
        punkter = self._sjekk_omriss(punkter, "Sjakten", 0.01)
        poly = Polygon(punkter)
        if not poly.is_valid:
            poly = poly.buffer(0)
        et = self.etasjer()
        ids = [s["id"] for s in et]
        if fra_etasje not in ids or (til_etasje and til_etasje not in ids):
            raise ValueError("Fant ikke etasjen")
        i0 = ids.index(fra_etasje)
        i1 = ids.index(til_etasje) if til_etasje else len(ids) - 1
        if i1 < i0:
            i0, i1 = i1, i0
        z0 = et[i0]["kote"] - 0.5  # med dekket under gulvet i nederste etasje
        z1 = et[i1]["kote"] + (et[i1].get("hoyde") or 3.0) + 2.0  # med taket over øverste etasje
        z0_inne = et[i0]["kote"] + 0.05  # dekket nederst (gulvet) tas ikke med
        mal = []
        for el in list(self.alle("IfcSlab")) + list(self.alle("IfcRoof")):
            mh = self._mesh(el)
            if not mh:
                continue
            v, f = mh
            zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
            if zmax <= z0_inne or zmin >= z1:
                continue
            if not MultiPoint([tuple(q) for q in v[:, :2]]).convex_hull.intersects(poly):
                continue
            mal.append((el, zmin, zmax))
        if not mal:
            raise ValueError("Sjakten går ikke gjennom noe dekke eller tak")
        sid = uuid.uuid4().hex[:10]
        P = self.tilp

        def fn():
            berort = set()
            for el, zmin, zmax in mal:
                sb = self._sb()
                o = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name=navn)
                o.PredefinedType = "OPENING"
                prof = sb.profile(sb.polyline([(P(x), P(y)) for x, y in list(poly.exterior.coords)[:-1]], closed=True))
                API("geometry.assign_representation", self.f, product=o,
                    representation=sb.get_representation(self.body, [sb.extrude(prof, magnitude=P(zmax - zmin + 0.2), position=(0.0, 0.0, P(-0.1)))]))
                self._plasser_si(o, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, zmin], [0, 0, 0, 1]], float))
                API("feature.add_feature", self.f, feature=o, element=el)
                self._pset(o, "ViddeArch_Sjakt", {"Sjakt": sid, "Navn": navn})
                berort.add(el.GlobalId)
            return {"sjakt": sid, "hull": len(mal), "areal": round(float(poly.area), 3)}, berort
        return self.kjor(fn)
