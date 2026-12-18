# ViddeArch – lagrede visninger (som ArchiCADs View Map): navn, plan/3D, etasje, synlige lag, pennsett og kamera.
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
        liste = [v for v in self.visninger()["visninger"] if v.get("navn") != navn] + [ren]
        return self._lagre_visninger(liste)

    def slett_visning(self, navn):
        liste = [v for v in self.visninger()["visninger"] if v.get("navn") != navn]
        return self._lagre_visninger(liste)

    def visning_defs(self):
        """Lagrede planvisninger som tegninger: de kan legges på ark med sin egen målestokk og sine egne lag (som ArchiCADs
        View Map → Layout Book). Endres modellen, følger tegningen på arket med."""
        ut = []
        for v in self.visninger()["visninger"]:
            if v.get("modus") != "plan" or not v.get("etasje"):
                continue
            try:
                self.f.by_guid(v["etasje"])
            except Exception:
                continue
            ut.append({"id": "visning-" + v["navn"], "type": "plan", "navn": v["navn"], "etasje": v["etasje"], "kutt": float(v.get("kutt") or 1.2),
                       "lag": v.get("synligeLag"), "skala": int(v.get("skala") or 100), "visning": True})
        return ut
