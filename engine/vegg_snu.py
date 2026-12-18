"""Snu vegg (som «Speilvend/Flip» i ArchiCAD): veggkroppen blir stående, men sjiktene bytter side – kledningen kommer
på andre siden og innsiden blir ute. Dører og vinduer snus med, så de fortsatt vender ut og slår riktig vei.
Vanlig bruk: en vegg som ble tegnet feil vei (motsatt retning) har kledning på innsiden."""
import math

import numpy as np
import ifcopenshell.api as api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl


class VeggSnu:
    def snu_vegger(self, ids, snu_aapninger=True):
        if not ids:
            raise ValueError("Velg veggene som skal snus")

        def fn():
            berort = set()
            antall = 0
            for gid in ids:
                w = self.f.by_guid(gid)
                if not w.is_a("IfcWall"):
                    continue
                if uel.get_pset(w, "ViddeArch_Bue"):
                    raise ValueError("Buede vegger kan ikke snus ennå. Tegn buen motsatt vei i stedet.")
                u = uel.get_material(w, should_skip_usage=False)
                a = self._vegg_akse(w)
                if u is None or not u.is_a("IfcMaterialLayerSetUsage") or not a:
                    continue
                T = sum(l.LayerThickness or 0 for l in u.ForLayerSet.MaterialLayers)
                o = u.OffsetFromReferenceLine or 0.0
                # kroppen lå fra y=o til y=o+T; med motsatt retning ligger samme kropp fra -o-T til -o
                u.OffsetFromReferenceLine = -o - T
                apn = self._apninger(w)
                fyll = []
                for rel, op, _, mo in apn:
                    for fr in getattr(op, "HasFillings", []) or []:
                        el = fr.RelatedBuildingElement
                        if el.ObjectPlacement and el.ObjectPlacement.PlacementRelTo != op.ObjectPlacement:
                            fyll.append((op, el, upl.get_local_placement(el.ObjectPlacement).copy()))
                sentre = {}
                for rel, op, _, mo in apn:
                    mh = self._mesh(op)
                    if mh:
                        v = mh[0]
                        sentre[op.GlobalId] = ((v[:, 0].min() + v[:, 0].max()) / 2 / self.skala, (v[:, 1].min() + v[:, 1].max()) / 2 / self.skala)
                from veggskjot import MERKE
                eier = {}
                for rel in self.f.by_type("IfcRelConnectsPathElements"):
                    if w in (rel.RelatingElement, rel.RelatedElement):
                        par = frozenset((rel.RelatingElement.GlobalId, rel.RelatedElement.GlobalId))
                        eier[par] = self._gjennomgaende(rel).GlobalId
                p1, p2 = np.array(a[0][:2]), np.array(a[1][:2])
                self._bygg_vegg(w, p2, p1, float(a[0][2]))
                # skjøtene: start og slutt bytter plass
                for rel in self.f.by_type("IfcRelConnectsPathElements"):
                    if rel.RelatingElement == w:
                        rel.RelatingConnectionType = {"ATSTART": "ATEND", "ATEND": "ATSTART"}.get(rel.RelatingConnectionType, rel.RelatingConnectionType)
                    if rel.RelatedElement == w:
                        rel.RelatedConnectionType = {"ATSTART": "ATEND", "ATEND": "ATSTART"}.get(rel.RelatedConnectionType, rel.RelatedConnectionType)

                def rot(mo, c):
                    if not snu_aapninger or c is None:
                        return mo
                    R = np.array([[-1, 0, 0, 2 * c[0]], [0, -1, 0, 2 * c[1]], [0, 0, 1, 0], [0, 0, 0, 1]], float)
                    return R @ mo
                for rel, op, _, mo in apn:
                    api.run("geometry.edit_object_placement", self.f, product=op, matrix=rot(mo, sentre.get(op.GlobalId)), is_si=False)
                    berort.add(op.GlobalId)
                    for fr in getattr(op, "HasFillings", []) or []:
                        berort.add(fr.RelatedBuildingElement.GlobalId)
                for op, el, me in fyll:
                    api.run("geometry.edit_object_placement", self.f, product=el, matrix=rot(me, sentre.get(op.GlobalId)), is_si=False)
                berort |= {gid} | self._koble_hjorner(w)
                # samme vegg skal gå gjennom i hjørnene som før snuingen
                for rel in self.f.by_type("IfcRelConnectsPathElements"):
                    par = frozenset((rel.RelatingElement.GlobalId, rel.RelatedElement.GlobalId))
                    if par in eier:
                        rel.Description = MERKE + eier[par]
                for g2 in {x for p in eier for x in p}:
                    try:
                        self._butt_profil(self.f.by_guid(g2))
                        berort.add(g2)
                    except Exception:
                        pass
                antall += 1
            if not antall:
                raise ValueError("Ingen av de valgte delene er vegger med sjikt som kan snus")
            return {"antall": antall}, berort
        return self.kjor(fn)
