"""Arbeidsark (som «Worksheet» i ArchiCAD): egne 2D-tegneflater uten modell, til standarddetaljer, skisser og
tegninger som ikke hører til en etasje. Arket er en IFC-gruppe; 2D-elementene på arket hører til gruppen."""
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
ARK = "ARBEIDSARK"


class Arbeidsark:
    def _er_ark(self, gid):
        if not gid or self.f is None:
            return None
        try:
            g = self.f.by_guid(gid)
        except RuntimeError:
            return None
        return g if g.is_a("IfcGroup") and g.ObjectType == ARK else None

    def arbeidsark(self):
        if self.f is None:
            return []
        return [{"id": g.GlobalId, "navn": g.Name or "Arbeidsark"} for g in self.f.by_type("IfcGroup") if g.ObjectType == ARK]

    def nytt_arbeidsark(self, navn=None):
        navn = (str(navn).strip() if navn else "") or f"Arbeidsark {len(self.arbeidsark()) + 1}"

        def fn():
            g = API("root.create_entity", self.f, ifc_class="IfcGroup", name=navn)
            g.ObjectType = ARK
            return {"id": g.GlobalId, "navn": navn}, set()
        return self.kjor(fn)[0]

    def endre_arbeidsark(self, gid, navn):
        g = self._er_ark(gid)
        if g is None:
            raise ValueError("Arbeidsarket finnes ikke lenger")
        navn = str(navn or "").strip()
        if not navn:
            raise ValueError("Arbeidsarket må ha et navn")

        def fn():
            g.Name = navn
            return {"id": gid}, set()
        return self.kjor(fn)[0]

    def slett_arbeidsark(self, gid):
        g = self._er_ark(gid)
        if g is None:
            raise ValueError("Arbeidsarket finnes ikke lenger")

        def fn():
            for a in self._ark_elementer(g):
                API("root.remove_product", self.f, product=a)
            API("group.remove_group", self.f, group=g)
            return {"id": gid}, set()
        return self.kjor(fn)[0]

    def _ark_elementer(self, g):
        ut = []
        for rel in getattr(g, "IsGroupedBy", []) or []:
            ut += [x for x in rel.RelatedObjects if x.is_a("IfcAnnotation")]
        return ut

    def _ark_av(self, el):
        """Arbeidsarket et 2D-element ligger på (eller None når det ligger i en etasje)."""
        for rel in getattr(el, "HasAssignments", []) or []:
            if rel.is_a("IfcRelAssignsToGroup") and rel.RelatingGroup.ObjectType == ARK:
                return rel.RelatingGroup
        return None

    def _forste_etasje(self):
        e = self.etasjer()
        if not e:
            raise ValueError("Prosjektet har ingen etasje ennå")
        return self.f.by_guid(e[0]["id"])

    def tegn_arbeidsark(self, gid):
        g = self._er_ark(gid)
        if g is None:
            raise ValueError("Arbeidsarket finnes ikke lenger")
        prim = self._annotasjoner(None, liste=self._ark_elementer(g))
        return {"navn": g.Name or "Arbeidsark", "prim": prim}
