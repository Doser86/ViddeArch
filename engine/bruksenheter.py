# ViddeArch – bruksenheter (boenheter/næringsenheter) som IfcZone med rom.
# Bruksenhetsnummer etter matrikkelens format: bokstav for etasjeplan (H hovedetasje, U underetasje, K kjeller, L loft)
# + to siffer etasjenummer + to siffer løpenummer, f.eks. H0101.
import re
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
NUMMER = re.compile(r"^[HUKL]\d{4}$")
TYPER = {"bolig": "Bolig", "naering": "Annet enn bolig", "fritid": "Fritidsbolig", "felles": "Fellesareal"}


class Bruksenheter:
    def _enhet_data(self, z):
        d = uel.get_pset(z, "ViddeArch_Bruksenhet") or {}
        rom = [o for r in getattr(z, "IsGroupedBy", None) or [] for o in r.RelatedObjects if o.is_a("IfcSpace")]
        return d, rom

    def _foreslatt_nummer(self, rom):
        """Foreslår nummer ut fra etasjen til rommene: H01 for første etasje over terreng, U/K under, løpenummer etter det som finnes."""
        etasjer = sorted(self.etasjer(), key=lambda x: x["kote"])
        over = [x["id"] for x in etasjer if x["kote"] > -0.5]
        under = [x["id"] for x in etasjer if x["kote"] <= -0.5][::-1]
        e = rom[0].Decomposes[0].RelatingObject.GlobalId if rom and rom[0].Decomposes else None
        if e in over:
            pre = f"H{over.index(e) + 1:02d}"
        elif e in under:
            pre = f"U{under.index(e) + 1:02d}"
        else:
            pre = "H01"
        brukt = {(uel.get_pset(z, "ViddeArch_Bruksenhet") or {}).get("Nummer") for z in self.f.by_type("IfcZone")}
        for i in range(1, 100):
            if f"{pre}{i:02d}" not in brukt:
                return f"{pre}{i:02d}"
        return pre + "99"

    def bruksenhet(self, rom_ids, navn="", nummer=None, art="bolig", gid=None):
        if not rom_ids:
            raise ValueError("Velg rommene som hører til bruksenheten")
        rom = []
        for r in rom_ids:
            try:
                el = self.f.by_guid(r)
            except RuntimeError:
                raise ValueError("Delen finnes ikke lenger")
            if not el.is_a("IfcSpace"):
                raise ValueError("Bare rom kan legges i en bruksenhet")
            rom.append(el)
        nummer = (nummer or "").strip().upper() or self._foreslatt_nummer(rom)
        if not NUMMER.match(nummer):
            raise ValueError("Bruksenhetsnummeret må ha formen H0101: H, U, K eller L, to siffer for etasjen og to for løpenummeret")
        if art not in TYPER:
            raise ValueError("Ukjent type bruksenhet")

        def fn():
            z = self.f.by_guid(gid) if gid else None
            for annen in self.f.by_type("IfcZone"):
                if annen != z and (uel.get_pset(annen, "ViddeArch_Bruksenhet") or {}).get("Nummer") == nummer:
                    raise ValueError(f"Bruksenhetsnummeret {nummer} er allerede brukt")
            if z is None:
                z = API("root.create_entity", self.f, ifc_class="IfcZone", name=nummer)
            else:
                for rel in list(getattr(z, "IsGroupedBy", None) or []):
                    API("group.unassign_group", self.f, products=list(rel.RelatedObjects), group=z)
            z.Name = nummer
            z.LongName = navn or None
            z.ObjectType = "BRUKSENHET"
            # et rom kan bare høre til én bruksenhet
            for r in rom:
                for rel in list(getattr(r, "HasAssignments", None) or []):
                    if rel.is_a("IfcRelAssignsToGroup") and rel.RelatingGroup.is_a("IfcZone") and rel.RelatingGroup != z \
                            and rel.RelatingGroup.ObjectType == "BRUKSENHET":
                        API("group.unassign_group", self.f, products=[r], group=rel.RelatingGroup)
            API("group.assign_group", self.f, products=rom, group=z)
            for tom in [x for x in self.f.by_type("IfcZone") if x != z and x.ObjectType == "BRUKSENHET"
                        and not any(rel.RelatedObjects for rel in getattr(x, "IsGroupedBy", None) or [])]:
                API("group.remove_group", self.f, group=tom)  # en enhet som mistet alle rommene sine fjernes
            self._pset(z, "ViddeArch_Bruksenhet", {"Nummer": nummer, "Art": art, "Type": TYPER[art]})
            return {"id": z.GlobalId, "nummer": nummer}, {r.GlobalId for r in rom}
        return self.kjor(fn)[0]

    def slett_bruksenhet(self, gid):
        def fn():
            try:
                z = self.f.by_guid(gid)
            except RuntimeError:
                raise ValueError("Delen finnes ikke lenger")
            API("group.remove_group", self.f, group=z)
            return {"ok": True}, set()
        return self.kjor(fn)[0]

    def bruksenheter(self):
        """Alle bruksenheter med rom og areal (måleverdig BRA-i/BRA-e/BRA-b, ALH og GUA etter NS 3940)."""
        try:
            und = self._takundersider()
        except Exception:
            und = None
        ut = []
        for z in self.f.by_type("IfcZone"):
            if z.ObjectType != "BRUKSENHET":
                continue
            d, rom = self._enhet_data(z)
            a = {"BRA-i": 0.0, "BRA-e": 0.0, "BRA-b": 0.0, "ALH": 0.0}
            for r in rom:
                m = None
                try:
                    m = self.maleverdig(r, und)
                except Exception:
                    pass
                if m is None:
                    q = uel.get_pset(r, "Qto_SpaceBaseQuantities") or {}
                    m = {"BRA": float(q.get("NetFloorArea") or 0) * self._enheter()[1], "ALH": 0.0}
                at = self.sone_info(r)["arealtype"]
                if at == "ALH":
                    a["ALH"] += m["BRA"] + m["ALH"]
                else:
                    a[at] = a.get(at, 0.0) + m["BRA"]
                    a["ALH"] += m["ALH"]
            a = {k: round(v, 1) for k, v in a.items()}
            a["BRA"] = round(a["BRA-i"] + a["BRA-e"] + a["BRA-b"], 1)
            a["GUA"] = round(a["BRA"] + a["ALH"], 1)
            ut.append({"id": z.GlobalId, "nummer": d.get("Nummer") or z.Name, "navn": z.LongName or "", "art": d.get("Art") or "bolig",
                       "rom": [{"id": r.GlobalId, "nummer": r.Name or "", "navn": r.LongName or ""} for r in rom], **a})
        ut.sort(key=lambda x: x["nummer"])
        uten = [{"id": r.GlobalId, "nummer": r.Name or "", "navn": r.LongName or ""} for r in self.f.by_type("IfcSpace")
                if not any(rel.is_a("IfcRelAssignsToGroup") and rel.RelatingGroup.is_a("IfcZone") and rel.RelatingGroup.ObjectType == "BRUKSENHET"
                           for rel in getattr(r, "HasAssignments", None) or [])]
        return {"enheter": ut, "romUtenEnhet": uten, "typer": TYPER}
