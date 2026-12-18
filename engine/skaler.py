"""Skaler (som Endre størrelse i ArchiCAD): forstørrer eller forminsker valgte deler med en faktor rundt et punkt.
Vegger får nye endepunkter (tykkelse og høyde beholdes), og dører og vinduer flyttes med samme forhold langs veggen.
Dekker, tak, rom, himlinger og terreng får skalert omriss. 2D (linjer, mål, tekst, skravur) skaleres i planet.
Objekter, søyler og andre deler flyttes til skalert posisjon og beholder størrelsen, slik ArchiCAD gjør det for
bibliotekdeler uten «Endre størrelse på bibliotekdeler»."""
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run


class Skaler:
    def skaler(self, ids, faktor, senter):
        k = float(faktor)
        if not 0.05 <= k <= 20:
            raise ValueError("Faktoren må være mellom 0,05 og 20 (1 = samme størrelse)")
        if not senter:
            bokser = [b for b in (self._planboks(self.f.by_guid(g)) for g in ids) if b]
            if not bokser:
                raise ValueError("Velg delene som skal skaleres")
            b = np.array(bokser)
            senter = [float(b[:, 0].min()), float(b[:, 1].min())]  # nederste venstre hjørne av utvalget, som ArchiCAD
        c = np.array(senter[:2], float)
        S = lambda p: (c + (np.array(p[:2], float) - c) * k)

        def fn():
            berort = set()
            vegger = []
            for gid in ids:
                el = self.f.by_guid(gid)
                if self._transformer_anno(el, lambda p: tuple(map(float, S(p)))):
                    berort.add(gid)
                    continue
                if el.is_a("IfcWall") and self._vegg_akse(el):
                    vegger.append(el)
                    continue
                if el.is_a("IfcDoor") or el.is_a("IfcWindow") or el.is_a("IfcOpeningElement"):
                    continue  # følger veggen sin
                om = None
                try:
                    om = self.omriss_av(el)
                except Exception:
                    om = None
                if om and len(om) >= 3:
                    r = self.endre_omriss(gid, [list(map(float, S(p))) for p in om])
                    berort |= set(r[1]) if isinstance(r, tuple) else {gid}
                    continue
                if getattr(el, "ObjectPlacement", None):
                    m = upl.get_local_placement(el.ObjectPlacement).copy()
                    p = m[:2, 3] * self.skala
                    q = S(p)
                    m[0][3] += self.tilp(q[0] - p[0])
                    m[1][3] += self.tilp(q[1] - p[1])
                    API("geometry.edit_object_placement", self.f, product=el, matrix=m, is_si=False)
                    berort.add(gid)
            for w in vegger:
                a = self._vegg_akse(w)
                p1, p2 = S(a[0]), S(a[1])
                apn = self._apninger(w)
                self._bygg_vegg(w, p1, p2, float(a[0][2]))
                L0 = float(a[2])
                L1 = float(np.linalg.norm(p2 - p1))
                m = upl.get_local_placement(w.ObjectPlacement)
                o, u = m[:3, 3] * self.skala, m[:3, 0]
                for rel, op, xo, mo in apn:
                    # åpningen beholder bredden; midten flyttes med samme forhold langs veggen (dør/vindu følger åpningen)
                    try:
                        V = self._mesh(op)[0]
                        uu = np.array(a[1][:2]) - np.array(a[0][:2]); uu = uu / np.linalg.norm(uu)
                        proj = (V[:, :2] - np.array(a[0][:2])) @ uu
                        b2 = (proj.max() - proj.min()) / 2
                        midt0 = (proj.max() + proj.min()) / 2
                        forsk = midt0 - xo  # fra plasseringspunktet til midten
                    except Exception:
                        b2, forsk, midt0 = 0.0, 0.0, xo
                    midt1 = midt0 * (L1 / L0) if L0 > 1e-9 else midt0
                    x_ny = midt1 - forsk
                    # forskyv langs den nye veggen fra der åpningen står nå (dybden i veggen beholdes)
                    naa = upl.get_local_placement(op.ObjectPlacement).copy()
                    x_naa = float((naa[:3, 3] * self.skala - o) @ u)
                    dv = u * (x_ny - x_naa)
                    nm = naa.copy()
                    nm[0][3] += self.tilp(dv[0]); nm[1][3] += self.tilp(dv[1])
                    API("geometry.edit_object_placement", self.f, product=op, matrix=nm, is_si=False)
                    for fr in op.HasFillings or []:
                        dor = fr.RelatedBuildingElement
                        fm = upl.get_local_placement(dor.ObjectPlacement).copy()
                        fm[0][3] += self.tilp(dv[0]); fm[1][3] += self.tilp(dv[1])
                        API("geometry.edit_object_placement", self.f, product=dor, matrix=fm, is_si=False)
                        berort.add(dor.GlobalId)
                berort.add(w.GlobalId)
            for w in vegger:
                try:
                    berort |= self._koble_hjorner(w)
                except Exception:
                    pass
            return {"skalert": sorted(berort)}, berort
        return self.kjor(fn)
