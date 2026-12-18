"""Egenskapsbehandler (som Property Manager i ArchiCAD): prosjektets egne egenskaper med navn, gruppe, type, standardverdi
og hvilke deler de gjelder. Verdiene lagres i et egenskapssett med gruppens navn på hver del, så de følger med i IFC
(Pset) og kan brukes i lister, søk og grafiske overstyringer."""
import json

import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
TYPER = ("tekst", "tall", "janei", "liste")
KLASSER = ("IfcWall", "IfcSlab", "IfcRoof", "IfcDoor", "IfcWindow", "IfcColumn", "IfcBeam", "IfcStair", "IfcRailing", "IfcSpace", "IfcCovering",
           "IfcCurtainWall", "IfcFurnishingElement", "IfcBuildingElementProxy")


class Egenskapsbehandler:
    def egenskapsdefinisjoner(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Egenskaper") or {}
        try:
            return json.loads(d.get("Liste") or "[]")
        except Exception:
            return []

    def sett_egenskapsdefinisjoner(self, liste):
        ren = []
        sett = set()
        for x in liste or []:
            navn = str(x.get("navn") or "").strip()
            gruppe = str(x.get("gruppe") or "Prosjektdata").strip() or "Prosjektdata"
            if not navn:
                raise ValueError("Hver egenskap må ha et navn")
            if gruppe.startswith(("Pset_", "Qto_", "ViddeArch_")):
                raise ValueError("Gruppenavnet kan ikke begynne med Pset_, Qto_ eller ViddeArch_ – de er reservert")
            if (gruppe, navn) in sett:
                raise ValueError(f"Egenskapen «{navn}» finnes to ganger i gruppen «{gruppe}»")
            sett.add((gruppe, navn))
            typ = x.get("type") if x.get("type") in TYPER else "tekst"
            valg = [str(v) for v in (x.get("valg") or []) if str(v).strip()] if typ == "liste" else []
            if typ == "liste" and not valg:
                raise ValueError(f"Egenskapen «{navn}» er en liste og trenger minst ett valg")
            gjelder = [k for k in (x.get("gjelder") or []) if k in KLASSER]
            ren.append({"navn": navn, "gruppe": gruppe, "type": typ, "valg": valg, "standard": x.get("standard"), "gjelder": gjelder,
                        "beskrivelse": str(x.get("beskrivelse") or "")})

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Egenskaper", {"Liste": json.dumps(ren, ensure_ascii=False)})
            return {"definisjoner": ren}, set()
        return self.kjor(fn)[0]

    def _verdi(self, d, v):
        if v in (None, ""):
            return None
        if d["type"] == "tall":
            try:
                return float(str(v).replace(",", "."))
            except ValueError:
                raise ValueError(f"«{d['navn']}» må være et tall")
        if d["type"] == "janei":
            return bool(v) if not isinstance(v, str) else v.lower() in ("ja", "true", "1", "yes")
        if d["type"] == "liste" and str(v) not in d["valg"]:
            raise ValueError(f"«{v}» er ikke et av valgene for «{d['navn']}»")
        return str(v)

    def egne_egenskaper(self, gid):
        """Egenskapene som gjelder for delen, med verdien (eller standardverdien)."""
        el = self.f.by_guid(gid)
        ut = []
        for d in self.egenskapsdefinisjoner():
            if d["gjelder"] and not any(el.is_a(k) for k in d["gjelder"]):
                continue
            ps = uel.get_pset(el, d["gruppe"]) or {}
            v = ps.get(d["navn"])
            ut.append({**d, "verdi": v, "satt": d["navn"] in ps})
        return ut

    def sett_egen_egenskap(self, ids, gruppe, navn, verdi):
        d = next((x for x in self.egenskapsdefinisjoner() if x["gruppe"] == gruppe and x["navn"] == navn), None)
        if d is None:
            raise ValueError("Egenskapen finnes ikke – lag den i Egenskapsbehandleren først")
        v = self._verdi(d, verdi)

        def fn():
            berort = set()
            for g in ids:
                el = self.f.by_guid(g)
                if d["gjelder"] and not any(el.is_a(k) for k in d["gjelder"]):
                    continue
                self._pset(el, gruppe, {navn: v})
                berort.add(g)
            return {"endret": len(berort)}, berort
        return self.kjor(fn)
