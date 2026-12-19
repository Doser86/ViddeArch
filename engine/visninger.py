# ViddeArch – lagrede visninger: navn, plan/3D, etasje, synlige lag, pennsett og kamera.
# Lagres i prosjektet (pset ViddeArch_Visninger på IfcProject), så de følger IFC-fila.
import json
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run


class Visninger:
    def visninger(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Visninger") or {}
        try:
            return {"visninger": json.loads(d.get("Liste") or "[]")}
        except Exception:
            return {"visninger": []}

    def _lagre_visninger(self, liste):
        def fn():
            p = self.f.by_type("IfcProject")[0]
            eks = (uel.get_psets(p) or {}).get("ViddeArch_Visninger")
            ps = self.f.by_id(eks["id"]) if eks else API("pset.add_pset", self.f, product=p, name="ViddeArch_Visninger")
            # en visning som får egne innstillinger, slipper malen (så malen ikke overstyrer endringen senere)
            gml = {v["navn"]: v for v in self.visninger()["visninger"]}
            maler = {m["navn"]: m for m in self.visningsmaler()["maler"]}
            for v in liste:
                m = maler.get(v.get("mal"))
                if m and any(k in m and v.get(k) != m[k] for k in self.MAL_FELT) and gml.get(v["navn"], {}).get("mal") == v.get("mal"):
                    v.pop("mal", None)
            API("pset.edit_pset", self.f, pset=ps, properties={"Liste": json.dumps(liste, ensure_ascii=False)})
            return {"visninger": liste}, set()
        return self.kjor(fn)[0]

    def lagre_visning(self, visning):
        navn = str((visning or {}).get("navn") or "").strip()
        if not navn:
            raise ValueError("Visningen må ha et navn")
        if visning.get("modus") not in ("plan", "3d"):
            raise ValueError("Ukjent visningstype")
        ren = {"navn": navn, "modus": visning["modus"], "etasje": visning.get("etasje"), "synligeLag": visning.get("synligeLag"),
               "pennsett": visning.get("pennsett"), "kamera": visning.get("kamera"), "kutt": visning.get("kutt"),
               "skala": int(visning.get("skala") or 100)}
        if visning.get("renovering"):
            ren["renovering"] = str(visning["renovering"])
        if visning.get("mal"):
            ren["mal"] = visning["mal"]
        liste = [v for v in self.visninger()["visninger"] if v.get("navn") != navn] + [ren]
        return self._lagre_visninger(liste)

    def slett_visning(self, navn):
        liste = [v for v in self.visninger()["visninger"] if v.get("navn") != navn]
        return self._lagre_visninger(liste)

    # ---------- visningsmaler: lag, pennsett, målestokk og snitthøyde brukt på mange visninger ----------
    MAL_FELT = ("synligeLag", "pennsett", "skala", "kutt", "renovering")

    def visningsmaler(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Visninger") or {}
        try:
            maler = json.loads(d.get("Maler") or "[]")
        except Exception:
            maler = []
        bruk = {}
        for v in self.visninger()["visninger"]:
            if v.get("mal"):
                bruk.setdefault(v["mal"], []).append(v["navn"])
        return {"maler": [{**m, "brukes": bruk.get(m["navn"], [])} for m in maler]}

    def _lagre_maler(self, maler, liste):
        def fn():
            p = self.f.by_type("IfcProject")[0]
            eks = (uel.get_psets(p) or {}).get("ViddeArch_Visninger")
            ps = self.f.by_id(eks["id"]) if eks else API("pset.add_pset", self.f, product=p, name="ViddeArch_Visninger")
            API("pset.edit_pset", self.f, pset=ps, properties={"Liste": json.dumps(liste, ensure_ascii=False), "Maler": json.dumps(maler, ensure_ascii=False)})
            return {"visninger": liste, **self.visningsmaler()}, set()
        return self.kjor(fn)[0]

    def lagre_visningsmal(self, mal):
        """Lagrer (eller endrer) en mal. Visninger som bruker malen, får de nye innstillingene med en gang."""
        navn = str((mal or {}).get("navn") or "").strip()
        if not navn:
            raise ValueError("Malen må ha et navn")
        ren = {"navn": navn}
        for k in self.MAL_FELT:
            if mal.get(k) is not None:
                ren[k] = mal[k]
        if "skala" in ren:
            ren["skala"] = int(ren["skala"])
            if not (1 <= ren["skala"] <= 5000):
                raise ValueError("Ugyldig målestokk")
        maler = [m for m in self.visningsmaler()["maler"] if m["navn"] != navn]
        maler = [{k: v for k, v in m.items() if k != "brukes"} for m in maler] + [ren]
        liste = [self._med_mal(v, ren) if v.get("mal") == navn else v for v in self.visninger()["visninger"]]
        return self._lagre_maler(maler, liste)

    def _med_mal(self, v, mal):
        ny = dict(v)
        for k in self.MAL_FELT:
            if k in mal:
                ny[k] = mal[k]
        ny["mal"] = mal["navn"]
        return ny

    def mal_fra_visning(self, visning, navn):
        v = next((x for x in self.visninger()["visninger"] if x["navn"] == visning), None)
        if v is None:
            raise ValueError("Fant ikke visningen")
        self.lagre_visningsmal({"navn": navn, **{k: v.get(k) for k in self.MAL_FELT}})
        return self.bruk_visningsmal(navn, [visning])

    def bruk_visningsmal(self, navn, visninger):
        """Kobler visningene til malen og gir dem malens innstillinger. navn=None kobler dem fra (innstillingene blir stående)."""
        maler = [{k: v for k, v in m.items() if k != "brukes"} for m in self.visningsmaler()["maler"]]
        mal = next((m for m in maler if m["navn"] == navn), None) if navn else None
        if navn and mal is None:
            raise ValueError("Fant ikke malen")
        valgt = set(visninger or [])
        liste = []
        for v in self.visninger()["visninger"]:
            if v["navn"] in valgt:
                v = self._med_mal(v, mal) if mal else {k: x for k, x in v.items() if k != "mal"}
            liste.append(v)
        return self._lagre_maler(maler, liste)

    def slett_visningsmal(self, navn):
        maler = [{k: v for k, v in m.items() if k != "brukes"} for m in self.visningsmaler()["maler"] if m["navn"] != navn]
        liste = [{k: x for k, x in v.items() if not (k == "mal" and x == navn)} for v in self.visninger()["visninger"]]
        return self._lagre_maler(maler, liste)

    def visning_defs(self):
        """Lagrede planvisninger som tegninger: de kan legges på ark med sin egen målestokk og sine egne lag
        (visningskart → tegningsbok). Endres modellen, følger tegningen på arket med."""
        ut = []
        for v in self.visninger()["visninger"]:
            if v.get("modus") != "plan" or not v.get("etasje"):
                continue
            try:
                self.f.by_guid(v["etasje"])
            except Exception:
                continue
            ut.append({"id": "visning-" + v["navn"], "type": "plan", "navn": v["navn"], "etasje": v["etasje"], "kutt": float(v.get("kutt") or 1.2),
                       "lag": v.get("synligeLag"), "skala": int(v.get("skala") or 100), "visning": True,
                       **({"renovering": v["renovering"]} if v.get("renovering") else {})})
        return ut
