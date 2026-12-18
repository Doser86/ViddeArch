# Designalternativer (som ArchiCADs Design Options): sett med alternativer, f.eks. «Kjøkken» med «Åpent» og «Lukket».
# Deler som ikke tilhører noe alternativ er hovedmodellen og vises alltid. Deler i et alternativ vises bare når
# alternativet er det aktive i settet – i 3D, plan, snitt, fasader og lister. Lagres i IFC som egenskaper.
import json
import uuid

import ifcopenshell.util.element as uel
import numpy as np

PSET = "ViddeArch_Designalternativ"


class Designalternativer:
    def designalternativer(self):
        p = (self.f.by_type("IfcProject") or [None])[0]
        d = (uel.get_pset(p, "ViddeArch_Designalternativer") or {}) if p is not None else {}
        try:
            liste = json.loads(d.get("Liste") or "[]")
        except Exception:
            liste = []
        liste = liste if isinstance(liste, list) else []
        antall = {}
        for el in self.f.by_type("IfcProduct") if self.f is not None else []:
            v = uel.get_pset(el, PSET)
            if v and v.get("Sett") and v.get("Alternativ"):
                k = (v["Sett"], v["Alternativ"])
                antall[k] = antall.get(k, 0) + 1
        for s in liste:
            for a in s.get("alternativer") or []:
                a["antall"] = antall.get((s["id"], a["id"]), 0)
        return {"sett": liste}

    def _aktive_alternativ(self):
        """{sett-id: aktivt alternativ-id}."""
        p = (self.f.by_type("IfcProject") or [None])[0]
        d = (uel.get_pset(p, "ViddeArch_Designalternativer") or {}) if p is not None else {}
        try:
            liste = json.loads(d.get("Liste") or "[]")
        except Exception:
            liste = []
        return {s["id"]: s.get("aktiv") for s in liste if isinstance(s, dict) and s.get("id")}

    def skjult_alternativ(self, el):
        """True når delen ligger i et designalternativ som ikke er aktivt i settet sitt."""
        v = uel.get_pset(el, PSET)
        if not v or not v.get("Sett"):
            return False
        akt = self._aktive_alternativ()
        if v["Sett"] not in akt:
            return False  # settet er slettet: delen hører til hovedmodellen
        return akt[v["Sett"]] != v.get("Alternativ")

    def _skriv_sett(self, liste):
        self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Designalternativer", {"Liste": json.dumps(liste, ensure_ascii=False)})

    def _deler_i_sett(self, sett_id, alt_id=None):
        ut = []
        for el in self.f.by_type("IfcProduct"):
            v = uel.get_pset(el, PSET)
            if v and v.get("Sett") == sett_id and (alt_id is None or v.get("Alternativ") == alt_id):
                ut.append(el)
        return ut

    def sett_designalternativer(self, liste):
        """Lagrer settene og alternativene. Et alternativ som har deler kan ikke slettes."""
        gml = {s["id"]: s for s in self.designalternativer()["sett"]}
        ren, navn = [], set()
        for s in liste or []:
            n = str(s.get("navn") or "").strip()
            if not n:
                raise ValueError("Settet med designalternativer må ha et navn")
            if n in navn:
                raise ValueError(f"Settet «{n}» finnes to ganger")
            navn.add(n)
            alts, an = [], set()
            for a in s.get("alternativer") or []:
                m = str(a.get("navn") or "").strip()
                if not m:
                    raise ValueError("Hvert alternativ må ha et navn")
                if m in an:
                    raise ValueError(f"Alternativet «{m}» finnes to ganger i settet")
                an.add(m)
                alts.append({"id": a.get("id") or uuid.uuid4().hex[:8], "navn": m})
            if not alts:
                raise ValueError("Et sett må ha minst ett alternativ")
            sid = s.get("id") or uuid.uuid4().hex[:8]
            aktiv = s.get("aktiv") if s.get("aktiv") in {a["id"] for a in alts} else alts[0]["id"]
            ren.append({"id": sid, "navn": n, "alternativer": alts, "aktiv": aktiv})
        nye = {s["id"]: s for s in ren}
        for sid, s in gml.items():
            for a in s.get("alternativer") or []:
                if a.get("antall") and (sid not in nye or a["id"] not in {x["id"] for x in nye[sid]["alternativer"]}):
                    raise ValueError(f"Alternativet «{a['navn']}» har deler. Flytt delene til hovedmodellen eller slett dem først.")

        def fn():
            berort = set()
            for sid in set(gml) | set(nye):
                if (gml.get(sid) or {}).get("aktiv") != (nye.get(sid) or {}).get("aktiv"):
                    berort |= {e.GlobalId for e in self._deler_i_sett(sid)}
            self._skriv_sett(ren)
            return {"sett": ren}, berort
        return self.kjor(fn)

    def velg_designalternativ(self, sett_id, alt_id):
        liste = self.designalternativer()["sett"]
        s = next((x for x in liste if x["id"] == sett_id), None)
        if s is None:
            raise ValueError("Settet finnes ikke")
        if alt_id not in {a["id"] for a in s["alternativer"]}:
            raise ValueError("Alternativet finnes ikke")

        def fn():
            s["aktiv"] = alt_id
            for x in liste:
                for a in x["alternativer"]:
                    a.pop("antall", None)
            self._skriv_sett(liste)
            return {"aktiv": alt_id}, {e.GlobalId for e in self._deler_i_sett(sett_id)}
        return self.kjor(fn)

    def legg_i_designalternativ(self, ids, sett_id=None, alt_id=None, kopi=False):
        """Legger valgte deler i et alternativ (eller tilbake i hovedmodellen når alt_id er tomt).
        Med kopi=True lages en kopi på samme sted som legges i alternativet – originalen blir der den er."""
        if not ids:
            raise ValueError("Velg en eller flere deler")
        if alt_id:
            s = next((x for x in self.designalternativer()["sett"] if x["id"] == sett_id), None)
            if s is None or alt_id not in {a["id"] for a in s["alternativer"]}:
                raise ValueError("Alternativet finnes ikke")

        def fn():
            berort = set()
            mal = list(ids)
            if kopi:
                T = np.eye(4)
                mal = [g for g in (self._kopier_transform(self.f.by_guid(gid), T) for gid in ids) if g]
                for gid in mal:
                    w = self.f.by_guid(gid)
                    if w.is_a("IfcWall"):
                        self._regenerer_vegg(w)
            for gid in mal:
                el = self.f.by_guid(gid)
                deler = [el] + [f.RelatedBuildingElement for o in (getattr(el, "HasOpenings", None) or []) for f in (o.RelatedOpeningElement.HasFillings or [])]
                for d in deler:
                    if alt_id:
                        self._pset(d, PSET, {"Sett": sett_id, "Alternativ": alt_id})
                    elif uel.get_pset(d, PSET):
                        self._pset(d, PSET, {"Sett": "", "Alternativ": ""})
                    berort.add(d.GlobalId)
                return {"nye": mal if kopi else [], "antall": len(mal)}, berort
        return self.kjor(fn)
