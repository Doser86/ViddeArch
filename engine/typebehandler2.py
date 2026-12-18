"""Typebehandler for dører, vinduer og søyler: egne typer med mål og egenskaper (som favoritter/typer i ArchiCAD).
Endres en type, oppdateres alle deler av typen: dører og vinduer får nye mål og slagretning, søyler nytt tverrsnitt og
materiale. Typene brukes fra typevelgeren i verktøyet (gruppen «Egne typer»)."""
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.representation as urep

API = ifcopenshell.api.run
PARAM_KLASSER = ("IfcDoorType", "IfcWindowType", "IfcColumnType")
SLAG = ("SINGLE_SWING_LEFT", "SINGLE_SWING_RIGHT", "DOUBLE_DOOR_SINGLE_SWING", "SLIDING_TO_LEFT", "SLIDING_TO_RIGHT", "DOUBLE_DOOR_SLIDING")


class TypebehandlerParam:
    def _rens_param(self, klasse, v):
        v = dict(v or {})
        ut = {}

        def tall(k, lo, hi, hva):
            try:
                x = float(v.get(k))
            except (TypeError, ValueError):
                raise ValueError(f"{hva} må være et tall") from None
            if not lo <= x <= hi:
                raise ValueError(f"{hva} må være mellom {int(lo * 1000)} og {int(hi * 1000)} mm")
            return x
        if klasse in ("IfcDoorType", "IfcWindowType"):
            ut["Bredde"] = tall("bredde", 0.3, 6.0, "Bredden")
            ut["Hoyde"] = tall("hoyde", 0.3, 4.0, "Høyden")
            if klasse == "IfcWindowType":
                ut["Brystning"] = tall("brystning", 0.0, 3.0, "Brystningen") if v.get("brystning") not in (None, "") else 0.9
            ut["Ute"] = bool(v.get("ute", True))
            if klasse == "IfcDoorType":
                s = v.get("slag") or "SINGLE_SWING_LEFT"
                if s not in SLAG:
                    raise ValueError("Ukjent slagretning")
                ut["Slag"] = s
        else:
            form = v.get("form") or "rektangel"
            if form not in ("rektangel", "rund"):
                raise ValueError("Søylen må være rektangulær eller rund")
            ut["Form"] = form
            ut["Bredde"] = tall("bredde", 0.03, 3.0, "Bredden")
            ut["Dybde"] = ut["Bredde"] if form == "rund" else tall("dybde", 0.03, 3.0, "Dybden")
            m = v.get("materiale") or "betong"
            if m not in ("betong", "stål", "tre"):
                raise ValueError("Ukjent materiale for søylen")
            ut["Materiale"] = m
        return ut

    def _skriv_param(self, t, klasse, p, gruppe):
        self._pset(t, "ViddeArch_Type", {"Gruppe": str(gruppe or "Egne typer"), **{k: v for k, v in p.items() if k != "Slag"},
                                         **({"Verktoy": "soyle"} if klasse == "IfcColumnType" else {})})
        if klasse == "IfcDoorType":
            try:
                t.OperationType = p["Slag"]
                t.PredefinedType = "DOOR"
            except Exception:
                pass
            self._pset(t, "Pset_DoorCommon", {"IsExternal": p["Ute"]})
        elif klasse == "IfcWindowType":
            self._pset(t, "Pset_WindowCommon", {"IsExternal": p["Ute"]})
        else:
            try:
                t.PredefinedType = "COLUMN"
            except Exception:
                pass
            if uel.get_material(t) is not None:
                API("material.unassign_material", self.f, products=[t])
            API("material.assign_material", self.f, products=[t], type="IfcMaterial", material=self._materiale(*self._materialvalg(p["Materiale"])))

    def ny_paramtype(self, klasse, navn, verdier, gruppe=""):
        if klasse not in PARAM_KLASSER:
            raise ValueError("Ukjent typeklasse")
        navn = str(navn or "").strip()
        if not navn:
            raise ValueError("Typen må ha et navn")
        if any(x.Name == navn for x in self.alle(klasse)):
            raise ValueError("Det finnes allerede en type med det navnet")
        p = self._rens_param(klasse, verdier)

        def fn():
            t = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
            self._skriv_param(t, klasse, p, gruppe)
            return {"id": t.GlobalId}, set()
        return self.kjor(fn)[0]

    def paramtype_data(self, gid):
        t = self.f.by_guid(gid)
        d = uel.get_pset(t, "ViddeArch_Type") or {}
        ut = {"id": gid, "klasse": t.is_a(), "navn": t.Name or "", "gruppe": d.get("Gruppe") or "", "brukt": len(uel.get_types(t) or [])}
        if t.is_a() in ("IfcDoorType", "IfcWindowType"):
            ute = (uel.get_pset(t, "Pset_DoorCommon" if t.is_a() == "IfcDoorType" else "Pset_WindowCommon") or {}).get("IsExternal")
            ut.update({"bredde": d.get("Bredde"), "hoyde": d.get("Hoyde"), "brystning": d.get("Brystning"), "slag": getattr(t, "OperationType", None), "ute": bool(ute) if ute is not None else True})
        else:
            ut.update({"form": d.get("Form") or "rektangel", "bredde": d.get("Bredde"), "dybde": d.get("Dybde"), "materiale": d.get("Materiale") or "betong"})
        return ut

    def endre_paramtype(self, gid, navn=None, verdier=None, gruppe=None):
        t = self.f.by_guid(gid)
        klasse = t.is_a()
        if klasse not in PARAM_KLASSER:
            raise ValueError("Typen kan ikke endres her")
        if navn is not None and not str(navn).strip():
            raise ValueError("Typen må ha et navn")
        p = self._rens_param(klasse, verdier) if verdier is not None else None

        def fn():
            berort = set()
            if navn is not None:
                t.Name = str(navn).strip()
            g = gruppe if gruppe is not None else (uel.get_pset(t, "ViddeArch_Type") or {}).get("Gruppe")
            if p is not None:
                self._skriv_param(t, klasse, p, g)
                deler = [x for x in (uel.get_types(t) or []) if getattr(x, "GlobalId", None)]
                for el in deler:
                    if klasse in ("IfcDoorType", "IfcWindowType"):
                        res, b = self.endre_aapning(el.GlobalId, bredde=p["Bredde"], hoyde=p["Hoyde"], brystning=p.get("Brystning"),
                                                    slag=p.get("Slag") if klasse == "IfcDoorType" else None)
                        ny = self.f.by_guid(res["id"])
                        if uel.get_type(ny) != t:
                            API("type.assign_type", self.f, related_objects=[ny], relating_type=t)
                        berort |= set(b)
                    else:
                        berort |= self._bygg_soyle_paa_nytt(el, p)
            elif gruppe is not None:
                self._pset(t, "ViddeArch_Type", {"Gruppe": str(gruppe)})
            return {"id": gid, "deler": len(uel.get_types(t) or [])}, berort
        return self.kjor(fn)

    def _bygg_soyle_paa_nytt(self, el, p):
        """Nytt tverrsnitt og materiale på en søyle; plassering og høyde beholdes."""
        body = urep.get_representation(el, "Model", "Body", "MODEL_VIEW")
        dybde = None
        for it in (body.Items if body else []):
            if it.is_a("IfcExtrudedAreaSolid"):
                dybde = it.Depth
                break
        if dybde is None:
            return set()
        P = self.tilp
        sb = self._sb()
        if p["Form"] == "rund":
            profil = sb.profile(sb.circle(radius=P(p["Bredde"] / 2)))
        else:
            profil = sb.profile(sb.rectangle(size=(P(p["Bredde"]), P(p["Dybde"])), position=(-P(p["Bredde"]) / 2, -P(p["Dybde"]) / 2)))
        solid = sb.extrude(profil, magnitude=dybde)
        rep = sb.get_representation(self.body, [solid])
        for r in list(el.Representation.Representations if el.Representation else []):
            if r.RepresentationIdentifier == "Body":
                API("geometry.unassign_representation", self.f, product=el, representation=r)
                API("geometry.remove_representation", self.f, representation=r)
        API("geometry.assign_representation", self.f, product=el, representation=rep)
        if uel.get_material(el, should_inherit=False) is not None:
            API("material.unassign_material", self.f, products=[el])
        return {el.GlobalId}

    def dupliser_paramtype(self, gid):
        d = self.paramtype_data(gid)
        navn = f"{d['navn']} (kopi)"
        n = 2
        while any(x.Name == navn for x in self.alle(d["klasse"])):
            navn = f"{d['navn']} (kopi {n})"
            n += 1
        return self.ny_paramtype(d["klasse"], navn, {k: d.get(k) for k in ("bredde", "hoyde", "brystning", "slag", "ute", "form", "dybde", "materiale")}, d.get("gruppe") or "Egne typer")

    def slett_paramtype(self, gid):
        t = self.f.by_guid(gid)
        if t.is_a() not in PARAM_KLASSER:
            raise ValueError("Typen kan ikke slettes her")
        bruk = [x for x in (uel.get_types(t) or []) if getattr(x, "GlobalId", None)]
        if bruk:
            raise ValueError(f"Typen brukes av {len(bruk)} deler. Bytt type på dem først, eller endre typen i stedet")

        def fn():
            API("root.remove_product", self.f, product=t)
            return {"slettet": gid}, set()
        return self.kjor(fn)[0]

    def paramtyper(self, klasse):
        if klasse not in PARAM_KLASSER:
            raise ValueError("Ukjent typeklasse")
        return {"typer": [self.paramtype_data(t.GlobalId) for t in self.alle(klasse)]}
