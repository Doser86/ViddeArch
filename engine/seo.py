"""Bolske operasjoner (som «Solid Element Operations» i ArchiCAD): trekk en operator (morph, vegg, søyle, objekt …)
fra én eller flere måldeler. Hullet er et IfcOpeningElement med operatorens form, så det følger IFC og vises i alle
program. Koblingen huskes: flyttes eller endres operatoren, oppdateres hullene. Operatoren kan skjules (som i ArchiCAD
der den ofte ligger på et skjult lag), beholdes synlig eller slettes."""
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_SEO"


class Bolsk:
    def _seo_hull(self, mal, op):
        """Lager (eller bytter formen på) hullet operatoren lager i måldelen."""
        mh = self._mesh(op)
        if not mh:
            raise ValueError(f"Fant ikke formen til «{op.Name or op.is_a()}»")
        V, F = mh
        for rel in list(getattr(mal, "HasOpenings", []) or []):
            o = rel.RelatedOpeningElement
            if (uel.get_pset(o, PSET) or {}).get("Operator") == op.GlobalId:
                self._bytt_mesh(o, V.tolist(), F.tolist())
                import numpy as _np
                self._plasser_si(o, _np.eye(4))
                return o, False
        o = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name=f"Bolsk: {op.Name or op.is_a()[3:]}")
        o.PredefinedType = "OPENING"
        rep = self._trimesh_rep(V.tolist(), F.tolist())
        API("geometry.assign_representation", self.f, product=o, representation=rep)
        self._plasser_si(o, np.eye(4))
        API("feature.add_feature", self.f, feature=o, element=mal)
        self._pset(o, PSET, {"Operator": op.GlobalId})
        return o, True

    def trekk_fra(self, mal_ids, operator_ids, operator="skjul"):
        if operator not in ("skjul", "behold", "slett"):
            raise ValueError("Ukjent valg for operatoren")
        mal = [self.f.by_guid(g) for g in mal_ids or []]
        ops = [self.f.by_guid(g) for g in operator_ids or []]
        mal = [m for m in mal if not m.is_a("IfcOpeningElement") and not m.is_a("IfcSpace") and m.GlobalId not in {o.GlobalId for o in ops}]
        if not mal:
            raise ValueError("Velg delene det skal trekkes fra (målene)")
        if not ops:
            raise ValueError("Velg delen som skal trekkes fra (operatoren)")

        def fn():
            berort = set()
            antall = 0
            for op in ops:
                for m in mal:
                    o, ny = self._seo_hull(m, op)
                    antall += 1
                    berort.add(m.GlobalId)
                if operator == "slett":
                    # formen er kopiert inn i hullene; koblingen gjelder ikke lenger
                    for m in mal:
                        for rel in getattr(m, "HasOpenings", []) or []:
                            o = rel.RelatedOpeningElement
                            if (uel.get_pset(o, PSET) or {}).get("Operator") == op.GlobalId:
                                self._pset(o, PSET, {"Operator": "", "Slettet": op.Name or ""})
                    _r, b = self.slett([op.GlobalId])
                    berort |= set(b)
                else:
                    if operator == "skjul":
                        op.ObjectType = "OPERATOR"
                    self._pset(op, PSET, {"ErOperator": True, "Skjult": operator == "skjul",
                                          "Mal": ";".join(sorted({*(uel.get_pset(op, PSET) or {}).get("Mal", "").split(";"), *(m.GlobalId for m in mal)} - {""}))})
                    berort.add(op.GlobalId)
            return {"antall": antall}, berort
        return self.kjor(fn)

    def fjern_operasjoner(self, ids):
        """Fjerner de bolske hullene i delene (eller hullene en operator har laget) og viser operatorene igjen."""
        def fn():
            berort = set()
            for g in ids or []:
                el = self.f.by_guid(g)
                d = uel.get_pset(el, PSET) or {}
                if d.get("ErOperator"):
                    mal = [x for x in (d.get("Mal") or "").split(";") if x]
                    for mg in mal:
                        try:
                            m = self.f.by_guid(mg)
                        except RuntimeError:
                            continue
                        for rel in list(getattr(m, "HasOpenings", []) or []):
                            o = rel.RelatedOpeningElement
                            if (uel.get_pset(o, PSET) or {}).get("Operator") == g:
                                API("root.remove_product", self.f, product=o)
                                berort.add(mg)
                    if el.ObjectType == "OPERATOR":
                        el.ObjectType = "MORPH" if uel.get_pset(el, "ViddeArch_Morph") else None
                    self._pset(el, PSET, {"ErOperator": False, "Skjult": False, "Mal": ""})
                    berort.add(g)
                    continue
                for rel in list(getattr(el, "HasOpenings", []) or []):
                    o = rel.RelatedOpeningElement
                    if uel.get_pset(o, PSET):
                        API("root.remove_product", self.f, product=o)
                        berort.add(g)
            return {"antall": len(berort)}, berort
        return self.kjor(fn)

    def oppdater_bolske(self, berort):
        """Etter en endring: operatorer som er flyttet eller endret, får hullene sine oppdatert (koblet som i ArchiCAD)."""
        ut = set()
        for g in list(berort or []):
            try:
                op = self.f.by_guid(g)
            except RuntimeError:
                continue
            d = uel.get_pset(op, PSET) or {}
            if not d.get("ErOperator"):
                continue
            for mg in [x for x in (d.get("Mal") or "").split(";") if x]:
                try:
                    m = self.f.by_guid(mg)
                except RuntimeError:
                    continue
                try:
                    self._seo_hull(m, op)
                    ut.add(mg)
                except Exception:
                    pass
        return ut

    def er_skjult_operator(self, el):
        return (getattr(el, "ObjectType", None) or "") == "OPERATOR"
