"""Typebehandler (som «Sammensetninger» i ArchiCAD): egne typer med sjikt for vegger, dekker og tak – lage, endre,
duplisere og slette. Endres en type, bygges alle deler av typen på nytt med de nye sjiktene."""
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
KLASSER = ("IfcWallType", "IfcSlabType", "IfcRoofType")


class Typebehandler:
    def _type_av_id(self, gid):
        try:
            t = self.f.by_guid(gid)
        except RuntimeError:
            raise ValueError("Typen finnes ikke i prosjektet lenger") from None
        if t.is_a() not in KLASSER:
            raise ValueError("Bare typer med sjikt (vegg, dekke, tak) kan endres her")
        return t

    def _bruk_av_type(self, t):
        return [x for x in (uel.get_types(t) or []) if getattr(x, "GlobalId", None)]

    def _rens_lag(self, lag):
        ut = []
        for l in lag or []:
            navn = str(l.get("materiale") or "").strip()
            try:
                tykk = float(l.get("tykkelse") or 0)
            except (TypeError, ValueError):
                raise ValueError("Tykkelsen på et sjikt må være et tall") from None
            if not navn:
                raise ValueError("Hvert sjikt må ha et materiale")
            if tykk < 0 or tykk > 3:
                raise ValueError("Et sjikt må være mellom 0 og 3000 mm tykt")
            ut.append((navn, tykk, l.get("kjerne")))
        if not ut or sum(t for _, t, _ in ut) <= 0:
            raise ValueError("Typen må ha minst ett sjikt med tykkelse")
        return ut

    def _material_for(self, navn):
        for m in self.f.by_type("IfcMaterial"):
            if m.Name == navn:
                return m
        try:
            import materialer as _mb
            d = _mb.oppslag(_mb.ALIAS.get(navn, navn))
            if d:
                return self._materiale(navn, d["k"], tuple(d["f"]))
        except Exception:
            pass
        return self._materiale(navn, "", (0.8, 0.8, 0.8))

    def _skriv_lag(self, t, lag):
        sett = uel.get_material(t)
        if sett is None or not sett.is_a("IfcMaterialLayerSet"):
            sett = API("material.add_material_set", self.f, name=t.Name, set_type="IfcMaterialLayerSet")
            API("material.assign_material", self.f, products=[t], type="IfcMaterialLayerSet", material=sett)
        for ly in list(sett.MaterialLayers or []):
            API("material.remove_layer", self.f, layer=ly)
        for navn, tykk, kjerne in lag:
            ly = API("material.add_layer", self.f, layer_set=sett, material=self._material_for(navn))
            attr = {"LayerThickness": self.tilp(tykk)}
            if kjerne is not None and hasattr(ly, "Priority"):
                attr["Priority"] = 80 if kjerne else 10
            API("material.edit_layer", self.f, layer=ly, attributes=attr)
        sett.LayerSetName = t.Name

    def ny_type(self, klasse, navn, lag, gruppe=""):
        if klasse not in KLASSER:
            raise ValueError("Ukjent typeklasse")
        navn = str(navn or "").strip()
        if not navn:
            raise ValueError("Typen må ha et navn")
        if any(x.Name == navn for x in self.alle(klasse)):
            raise ValueError("Det finnes allerede en type med det navnet")
        lag = self._rens_lag(lag)

        def fn():
            t = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
            self._skriv_lag(t, lag)
            self._pset(t, "ViddeArch_Type", {"Gruppe": str(gruppe or "Egne typer")})
            return {"id": t.GlobalId}, set()
        return self.kjor(fn)[0]

    def endre_type(self, gid, navn=None, lag=None, gruppe=None):
        t = self._type_av_id(gid)
        lag = self._rens_lag(lag) if lag is not None else None
        if navn is not None and not str(navn).strip():
            raise ValueError("Typen må ha et navn")

        def fn():
            berort = set()
            if navn is not None:
                t.Name = str(navn).strip()
            if gruppe is not None:
                self._pset(t, "ViddeArch_Type", {"Gruppe": str(gruppe)})
            if lag is not None:
                self._skriv_lag(t, lag)
                deler = [x.GlobalId for x in self._bruk_av_type(t) if x.is_a() in ("IfcWall", "IfcWallStandardCase", "IfcSlab", "IfcCovering")]
                if deler:
                    res, b2 = self.bytt_type(deler, gid)
                    berort |= set(b2)
                berort |= {x.GlobalId for x in self._bruk_av_type(t)}
            return {"id": gid, "deler": len(self._bruk_av_type(t))}, berort
        return self.kjor(fn)

    def dupliser_type(self, gid):
        t = self._type_av_id(gid)
        sett = uel.get_material(t)
        lag = [(l.Material.Name if l.Material else "Materiale", self.tilm(l.LayerThickness or 0), None) for l in (sett.MaterialLayers if sett is not None and sett.is_a("IfcMaterialLayerSet") else [])]
        navn = f"{t.Name} (kopi)"
        n = 2
        while any(x.Name == navn for x in self.alle(t.is_a())):
            navn = f"{t.Name} (kopi {n})"
            n += 1
        gruppe = (uel.get_pset(t, "ViddeArch_Type") or {}).get("Gruppe") or "Egne typer"
        return self.ny_type(t.is_a(), navn, [{"materiale": a, "tykkelse": b} for a, b, _ in lag], gruppe)

    def slett_type(self, gid):
        t = self._type_av_id(gid)
        bruk = self._bruk_av_type(t)
        if bruk:
            raise ValueError(f"Typen brukes av {len(bruk)} deler. Bytt type på dem først, eller endre typen i stedet")

        def fn():
            API("root.remove_product", self.f, product=t)
            return {"slettet": gid}, set()
        return self.kjor(fn)[0]
