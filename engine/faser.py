# ViddeArch – faser: prosjektet deles i faser i rekkefølge (Eksisterende, Fase 1, Fase 2 …). Hver del har fasen den
# bygges i, og eventuelt fasen den rives i. En tegning eller visning velger fase og filter, og delene vises da som
# eksisterende (grå), nye (vanlig), revet (stiplet) eller skjules. Renoveringsstatusen i IFC (Pset_…Common.Status)
# holdes i takt, så andre programmer ser eksisterende/ny/rives også.
# Filteret sendes som renovering = "fase:<nr>:<filter>" og går gjennom de samme veiene som renoveringsvisningen.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json

import ifcopenshell.util.element as uel

PSET_P = "ViddeArch_Faser"
PSET_E = "ViddeArch_Fase"
FILTER = {"vis": "Alt med tegnestil", "ferdig": "Ferdig tilstand (uten revet)", "for": "Før fasen (eksisterende og rives)", "ny": "Bare nytt i fasen"}
TEGNES = ("IfcWall", "IfcSlab", "IfcRoof", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow", "IfcStair", "IfcRailing", "IfcCovering",
          "IfcFurnishingElement", "IfcMember", "IfcPlate", "IfcCurtainWall", "IfcBuildingElementProxy", "IfcFooting", "IfcChimney", "IfcRamp")


class Faser:
    def faser(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, PSET_P) or {}
        try:
            liste = json.loads(d.get("Liste") or "[]")
        except Exception:
            liste = []
        if not liste:
            liste = ["Eksisterende", "Ny"]
        aktiv = int(d.get("Aktiv") if d.get("Aktiv") is not None else len(liste) - 1)
        return {"faser": liste, "aktiv": max(0, min(aktiv, len(liste) - 1)), "filtre": FILTER}

    def _deler_med_fase(self):
        ut = []
        for k in TEGNES:
            ut += self.f.by_type(k)
        return ut

    def element_fase(self, el, info=None):
        """(opprettet, revet) som fasenummer. Uten egen fase brukes renoveringsstatusen, ellers aktiv fase."""
        info = info or self.faser()
        n = len(info["faser"])
        d = uel.get_pset(el, PSET_E) or {}
        if d.get("Opprettet") is not None:
            o = max(0, min(int(d["Opprettet"]), n - 1))
            r = d.get("Revet")
            r = None if r in (None, "", -1) else max(o, min(int(r), n - 1))
            return o, r
        s = self.status_for(el) if hasattr(self, "status_for") else ""
        if s == "EXISTING":
            return 0, None
        if s == "DEMOLISH":
            return 0, min(1, n - 1)
        return info["aktiv"], None

    def _ifc_status(self, o, r):
        if r is not None:
            return "DEMOLISH" if o == 0 else "TEMPORARY"
        return "EXISTING" if o == 0 else "NEW"

    def _lagre_faser(self, liste, aktiv):
        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET_P, {"Liste": json.dumps(liste, ensure_ascii=False), "Aktiv": int(aktiv)})
            return {}, set()
        self.kjor(fn)
        return self.faser()

    def sett_faser(self, liste, aktiv=None):
        """Ny faseliste (navn i rekkefølge). Delene beholder fasenummeret sitt; faser som fjernes fra slutten,
        flytter delene sine til siste fase som blir igjen."""
        liste = [str(x).strip()[:60] for x in (liste or []) if str(x).strip()]
        if len(liste) < 1:
            raise ValueError("Prosjektet må ha minst én fase")
        if len(set(liste)) != len(liste):
            raise ValueError("To faser har samme navn")
        gml = self.faser()
        if aktiv is None:
            aktiv = min(gml["aktiv"], len(liste) - 1)
        aktiv = max(0, min(int(aktiv), len(liste) - 1))
        # deler uten egen fase får fasen de har nå, så de ikke hopper når aktiv fase eller listen endres
        self._stemple(gml)
        return self._lagre_faser(liste, aktiv)

    def sett_aktiv_fase(self, nr):
        info = self.faser()
        nr = int(nr)
        if not (0 <= nr < len(info["faser"])):
            raise ValueError("Ukjent fase")
        self._stemple(info)
        return self._lagre_faser(info["faser"], nr)

    def _stemple(self, info):
        mangler = [el for el in self._deler_med_fase() if (uel.get_pset(el, PSET_E) or {}).get("Opprettet") is None]
        if not mangler:
            return

        def fn():
            for el in mangler:
                o, r = self.element_fase(el, info)
                self._pset(el, PSET_E, {"Opprettet": int(o), "Revet": -1 if r is None else int(r)})
            return {}, set()
        self.kjor(fn)

    def sett_fase(self, ids, opprettet=None, revet="uendret"):
        """Setter fasen delene bygges i og/eller rives i (revet=None: rives ikke)."""
        if not ids:
            raise ValueError("Velg en eller flere deler")
        info = self.faser()
        n = len(info["faser"])

        def fn():
            b = set()
            for gid in ids:
                el = self.f.by_guid(gid)
                o, r = self.element_fase(el, info)
                if opprettet is not None:
                    o = int(opprettet)
                if revet != "uendret":
                    r = None if revet in (None, "", -1) else int(revet)
                if not (0 <= o < n) or (r is not None and not (o <= r < n)):
                    raise ValueError("Delen kan ikke rives før den er bygget")
                self._pset(el, PSET_E, {"Opprettet": o, "Revet": -1 if r is None else r})
                navn = self._status_pset(el)
                d = uel.get_pset(el, navn, should_inherit=False)
                import ifcopenshell.api
                ps = self.f.by_id(d["id"]) if d else ifcopenshell.api.run("pset.add_pset", self.f, product=el, name=navn)
                ifcopenshell.api.run("pset.edit_pset", self.f, pset=ps, properties={"Status": self._ifc_status(o, r)})
                b.add(gid)
            return {"antall": len(b)}, b
        return self.kjor(fn)

    def fase_for(self, gid):
        info = self.faser()
        o, r = self.element_fase(self.f.by_guid(gid), info)
        return {"opprettet": o, "revet": r, **info}

    def _status_i_fase(self, o, r, fase):
        """NEW / EXISTING / DEMOLISH, eller None når delen ikke finnes i fasen."""
        if o > fase or (r is not None and r < fase):
            return None
        if r == fase:
            return "DEMOLISH"
        return "NEW" if (o == fase and o > 0) else "EXISTING"  # det som finnes i første fase, er eksisterende

    def fase_status(self, fase, filt="vis"):
        """Status for hver del i fasen etter filteret: {id: status} for det som vises, og listen over det som skjules."""
        info = self.faser()
        fase = max(0, min(int(fase), len(info["faser"]) - 1))
        vis, skjul = {}, []
        for el in self._deler_med_fase():
            o, r = self.element_fase(el, info)
            s = self._status_i_fase(o, r, fase)
            if s is None or (filt == "ferdig" and s == "DEMOLISH") or (filt == "for" and s == "NEW") or (filt == "ny" and s != "NEW"):
                skjul.append(el.GlobalId)
            else:
                vis[el.GlobalId] = s
        return {"status": vis, "skjul": skjul, "fase": fase, "navn": info["faser"][fase]}

    def _fase_prim(self, prim, verdi):
        """Tegnestil for en fase: grått for eksisterende, stiplet uten fyll for revet, vanlig for nytt."""
        try:
            _, nr, filt = verdi.split(":", 2)
            fs = self.fase_status(int(nr), filt)
        except Exception:
            return prim
        st, skjul = fs["status"], set(fs["skjul"])
        ut = []
        for p in prim:
            gid = p.get("el")
            if gid and gid in skjul:
                continue
            s = st.get(gid, "") if gid else ""
            if p["t"] == "linje" and gid and s == "DEMOLISH":
                p = {**p, "stiplet": True}
            if p["t"] == "flate" and gid:
                if s == "EXISTING":
                    p = {**p, "fyll": "#c9ccd4"}
                elif s == "DEMOLISH":
                    p = {**p, "fyll": None, "stiplet": True}
            ut.append(p)
        return ut
