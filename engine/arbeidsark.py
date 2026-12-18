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

    def arbeidsark(self, alle=False):
        """Arbeidsarkene i prosjektet. Ark som hører til en tegning (2D i snitt/fasade) er med bare når alle=True."""
        if self.f is None:
            return []
        ut = []
        for g in self.f.by_type("IfcGroup"):
            if g.ObjectType != ARK:
                continue
            kilde = (uel.get_pset(g, "ViddeArch_Visning") or {}).get("Kilde")
            if kilde and not alle:
                continue
            ut.append({"id": g.GlobalId, "navn": g.Name or "Arbeidsark", **({"kilde": kilde} if kilde else {})})
        return ut

    # ---------- 2D i snitt, fasader og oppriss ----------
    def _visningsark(self, tegning_id):
        if self.f is None or not tegning_id:
            return None
        for g in self.f.by_type("IfcGroup"):
            if g.ObjectType == ARK and (uel.get_pset(g, "ViddeArch_Visning") or {}).get("Kilde") == tegning_id:
                return g
        return None

    def visningsark(self, tegning_id):
        """Tegneflaten for 2D i en snitt-, fasade- eller oppristegning (tekst, etiketter, mål, linjer, skravur).
        Lages første gang. Koordinatene er tegningens: x langs snittlinjen, y = høyde (meter)."""
        d = next((x for x in self.tegninger() if x["id"] == tegning_id), None)
        if d is None:
            raise ValueError("Fant ikke tegningen")
        if d.get("type") not in ("snitt", "fasade", "oppriss"):
            raise ValueError("2D kan tegnes rett i snitt, fasader og oppriss. Planer har 2D i etasjen.")
        g = self._visningsark(tegning_id)
        if g is not None:
            return {"id": g.GlobalId, "navn": g.Name, "kilde": tegning_id}

        def fn():
            ny = API("root.create_entity", self.f, ifc_class="IfcGroup", name=f"2D – {d.get('navn') or 'tegning'}")
            ny.ObjectType = ARK
            self._pset(ny, "ViddeArch_Visning", {"Kilde": tegning_id})
            return {"id": ny.GlobalId, "navn": ny.Name, "kilde": tegning_id}, set()
        return self.kjor(fn)[0]

    def _visning_prim(self, tegning_id):
        g = self._visningsark(tegning_id)
        if g is None:
            return []
        return self._annotasjoner(None, liste=self._ark_elementer(g))

    def arkvisning(self, gid):
        """Underlaget i tegneflaten for et ark som hører til en tegning: selve snittet/fasaden, så 2D tegnes rett på den."""
        g = self._er_ark(gid)
        kilde = (uel.get_pset(g, "ViddeArch_Visning") or {}).get("Kilde") if g is not None else None
        if not kilde:
            return {"linjer": [], "flater": [], "tekster": []}
        d = next((x for x in self.tegninger() if x["id"] == kilde), None)
        if d is None:
            return {"linjer": [], "flater": [], "tekster": []}
        t = self.tegn({**d, "_uten_2d": True, "skala": 100})
        return self._pakk_planvisning(t["prim"])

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
