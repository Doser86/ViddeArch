# ViddeArch – pennsett (strektykkelser per målestokk, NS-EN ISO 128-2 linjeserie) og grafiske overstyringer
# (regler som farger/fyller deler etter egenskaper, f.eks. brannklasse eller renovering), som ArchiCADs pennsett og
# Graphic Overrides. Lagres i prosjektet (pset ViddeArch_Grafikk på IfcProject).
import json
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
SERIE = [0.13, 0.18, 0.25, 0.35, 0.5, 0.7, 1.0]  # mm, NS-EN ISO 128-2

# tykkelse per lag ved ulike målestokker: større målestokk (1:20) får tykkere kuttlinjer
PENNSETT = {
    "Arkitekt (etter målestokk)": None,  # velges automatisk ut fra målestokken
    "Arkitekt 1:20": {"kutt": 0.7, "projeksjon": 0.25, "sjikt": 0.18, "symbol": 0.25, "maal": 0.18, "tekst": 0.25, "skravur": 0.13},
    "Arkitekt 1:50": {"kutt": 0.5, "projeksjon": 0.18, "sjikt": 0.13, "symbol": 0.18, "maal": 0.13, "tekst": 0.18, "skravur": 0.1},
    "Arkitekt 1:100": {"kutt": 0.35, "projeksjon": 0.18, "sjikt": 0.13, "symbol": 0.18, "maal": 0.13, "tekst": 0.18, "skravur": 0.1},
    "Arkitekt 1:200": {"kutt": 0.25, "projeksjon": 0.13, "sjikt": 0.1, "symbol": 0.13, "maal": 0.13, "tekst": 0.13, "skravur": 0.1},
    "Situasjon 1:500": {"kutt": 0.35, "projeksjon": 0.18, "sjikt": 0.1, "symbol": 0.18, "maal": 0.13, "tekst": 0.13, "skravur": 0.1},
}

# ferdige overstyringer (som ArchiCADs eksempler): brannklasse, yttervegg/innervegg, renoveringsstatus
FERDIGE = {
    "Brannklasse": [
        {"navn": "EI 60", "klasse": "IfcWall", "egenskap": "Pset_WallCommon.FireRating", "inneholder": "60", "fyll": "#e8743b", "aktiv": True},
        {"navn": "EI 30", "klasse": "IfcWall", "egenskap": "Pset_WallCommon.FireRating", "inneholder": "30", "fyll": "#f2c14e", "aktiv": True},
        {"navn": "Brannklassede dører", "klasse": "IfcDoor", "egenskap": "Pset_DoorCommon.FireRating", "inneholder": "EI", "fyll": "#e8743b", "aktiv": True},
    ],
    "Yttervegg og innervegg": [
        {"navn": "Yttervegg", "klasse": "IfcWall", "egenskap": "Pset_WallCommon.IsExternal", "inneholder": "True", "fyll": "#5b7db1", "aktiv": True},
        {"navn": "Innervegg", "klasse": "IfcWall", "egenskap": "Pset_WallCommon.IsExternal", "inneholder": "False", "fyll": "#9fb7d9", "aktiv": True},
    ],
    "Bærende": [
        {"navn": "Bærende", "klasse": "", "egenskap": "LoadBearing", "inneholder": "True", "fyll": "#c0504d", "aktiv": True},
    ],
}


class Penner:
    def _grafikk(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Grafikk") or {}
        try:
            egne = json.loads(d.get("Regler") or "[]")
        except Exception:
            egne = []
        return {"pennsett": d.get("Pennsett") or "Arkitekt (etter målestokk)", "regler": egne, "farger": bool(d.get("Farger", True))}

    def _lagre_grafikk(self, **felt):
        def fn():
            p = self.f.by_type("IfcProject")[0]
            g = self._grafikk()
            g.update({k: v for k, v in felt.items() if v is not None})
            eks = (uel.get_psets(p) or {}).get("ViddeArch_Grafikk")
            ps = self.f.by_id(eks["id"]) if eks else API("pset.add_pset", self.f, product=p, name="ViddeArch_Grafikk")
            API("pset.edit_pset", self.f, pset=ps, properties={"Pennsett": g["pennsett"], "Regler": json.dumps(g["regler"], ensure_ascii=False), "Farger": bool(g["farger"])})
            return g, set()
        return self.kjor(fn)[0]

    def pennsett(self):
        g = self._grafikk()
        return {"aktiv": g["pennsett"], "sett": {k: v for k, v in PENNSETT.items()}, "serie": SERIE, "regler": g["regler"], "ferdige": FERDIGE, "farger": g["farger"]}

    def sett_pennsett(self, navn):
        if navn not in PENNSETT:
            raise ValueError("Ukjent pennsett")
        return self._lagre_grafikk(pennsett=navn)

    def sett_overstyringer(self, regler, farger=None):
        ut = []
        for r in regler or []:
            if not isinstance(r, dict) or not str(r.get("navn", "")).strip():
                raise ValueError("Hver overstyring må ha et navn")
            f = str(r.get("fyll") or "")
            if f and not (f.startswith("#") and len(f) in (4, 7)):
                raise ValueError("Fargen må skrives som #rrggbb")
            ut.append({"navn": str(r["navn"]), "klasse": str(r.get("klasse") or ""), "egenskap": str(r.get("egenskap") or ""),
                       "inneholder": str(r.get("inneholder") or ""), "fyll": f, "aktiv": bool(r.get("aktiv", True))})
        return self._lagre_grafikk(regler=ut, farger=farger)

    def penner_for(self, skala):
        """Strektykkelse per lag for tegningen. Pennsettet «etter målestokk» velger nærmeste sett."""
        navn = self._grafikk()["pennsett"] if self.f is not None else "Arkitekt (etter målestokk)"
        sett = PENNSETT.get(navn)
        if sett is None:
            s = float(skala or 100)
            sett = PENNSETT["Arkitekt 1:20" if s <= 30 else "Arkitekt 1:50" if s <= 70 else "Arkitekt 1:100" if s <= 150 else "Arkitekt 1:200" if s <= 300 else "Situasjon 1:500"]
        return sett

    @staticmethod
    def _egenskap(el, sti):
        if "." in sti:
            ps, prop = sti.split(".", 1)
            v = (uel.get_pset(el, ps) or {}).get(prop)
            if v is None:
                t = uel.get_type(el)
                v = (uel.get_pset(t, ps) or {}).get(prop) if t is not None else None
            return v
        for ps in (uel.get_psets(el) or {}).values():
            if sti in ps:
                return ps[sti]
        return None

    def overstyring_for(self, gid, regler=None):
        """Fyllfargen fra første aktive regel som passer delen, ellers None. Regler lengst opp vinner (som i ArchiCAD)."""
        regler = self._grafikk()["regler"] if regler is None else regler
        if not regler or not gid:
            return None
        try:
            el = self.f.by_guid(gid)
        except RuntimeError:
            return None
        for r in regler:
            if not r.get("aktiv", True):
                continue
            if r.get("klasse") and not el.is_a(r["klasse"]):
                continue
            if r.get("egenskap"):
                v = self._egenskap(el, r["egenskap"])
                if v is None or (r.get("inneholder") and r["inneholder"].lower() not in str(v).lower()):
                    continue
            return r.get("fyll") or None
        return None
