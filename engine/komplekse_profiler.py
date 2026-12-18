"""Komplekse profiler (som Profilbehandleren i ArchiCAD): et tverrsnitt satt sammen av flere deler, hver med sitt
materiale, som brukes på vegger, bjelker og søyler. Profilene ligger i prosjektet; endres en profil, bygges alle delene
som bruker den på nytt.

Koordinater i meter. Vegg: x på tvers (0 = referanselinjen, positiv mot venstre for tegneretningen), y = høyde over
foten. Delen over strekkhøyden flyttes opp når veggen er høyere enn profilen (som strekksonene i ArchiCAD).
Bjelke: x på tvers med 0 i midten, y opp med toppen i bjelkens overkant. Søyle: x og y i planet, med 0 i senter."""
import json
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_KompleksProfil"

MAT = {"Betong": ("concrete", (0.72, 0.72, 0.72)), "Puss": ("plaster", (0.9, 0.88, 0.84)), "Tre": ("wood", (0.85, 0.7, 0.48)),
       "Stål": ("steel", (0.55, 0.58, 0.62)), "Isolasjon": ("insulation", (0.95, 0.9, 0.6)), "Tegl": ("brick", (0.7, 0.36, 0.28)),
       "Stein": ("stone", (0.6, 0.6, 0.58)), "Gips": ("gypsum", (0.93, 0.93, 0.91)), "Aluminium": ("aluminium", (0.78, 0.8, 0.83))}


def _rekt(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


STANDARD = [
    {"navn": "Betongvegg med gesims", "bruk": ["vegg"], "strekk": 1.5, "deler": [
        {"materiale": "Betong", "pkt": _rekt(0, 0, 0.2, 3.0)},
        {"materiale": "Betong", "pkt": [[-0.15, 2.8], [0, 2.8], [0, 3.0], [-0.15, 3.0]]}]},
    {"navn": "Pusset vegg med sokkel", "bruk": ["vegg"], "strekk": 1.5, "deler": [
        {"materiale": "Puss", "pkt": [[-0.015, 0.4], [0, 0.4], [0, 3.0], [-0.015, 3.0]]},
        {"materiale": "Betong", "pkt": _rekt(0, 0, 0.25, 3.0)},
        {"materiale": "Stein", "pkt": _rekt(-0.04, 0, 0, 0.4)}]},
    {"navn": "Brystningsvegg med lokk", "bruk": ["vegg"], "strekk": 0.5, "deler": [
        {"materiale": "Betong", "pkt": _rekt(0, 0, 0.15, 1.0)},
        {"materiale": "Aluminium", "pkt": [[-0.02, 0.98], [0.17, 0.98], [0.17, 1.01], [-0.02, 1.01]]}]},
    {"navn": "L 100×100×10", "bruk": ["bjelke", "soyle"], "deler": [{"materiale": "Stål", "pkt": [[-0.05, -0.1], [0.05, -0.1], [0.05, -0.09], [-0.04, -0.09], [-0.04, 0], [-0.05, 0]]}]},
    {"navn": "Limtre 140×360 med fas", "bruk": ["bjelke", "soyle"], "deler": [{"materiale": "Tre", "pkt": [[-0.06, -0.36], [0.06, -0.36], [0.07, -0.35], [0.07, -0.01], [0.06, 0], [-0.06, 0], [-0.07, -0.01], [-0.07, -0.35]]}]},
]


class KompleksProfil:
    """Standardprofilene for stål, tre og betong ligger i profiler.py (ekte IFC-profiler); her er de frie, sammensatte."""
    def _profil_lager(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, PSET) or {}
        try:
            liste = json.loads(d.get("Liste") or "null")
        except Exception:
            liste = None
        return liste if isinstance(liste, list) else [json.loads(json.dumps(x)) for x in STANDARD]

    def komplekse_profiler(self, bruk=None):
        return [x for x in self._profil_lager() if not bruk or bruk in (x.get("bruk") or [])]

    def _sjekk_profil(self, prof):
        from shapely.geometry import Polygon
        navn = str(prof.get("navn") or "").strip()
        if not navn:
            raise ValueError("Profilen må ha et navn")
        deler = prof.get("deler") or []
        if not deler:
            raise ValueError("Profilen trenger minst én del")
        ut = []
        for i, d in enumerate(deler):
            pk = [[float(x), float(y)] for x, y in d.get("pkt") or []]
            if len(pk) < 3:
                raise ValueError(f"Del {i + 1} trenger minst tre punkter")
            pg = Polygon(pk)
            if not pg.is_valid:
                raise ValueError(f"Del {i + 1} har kanter som krysser hverandre")
            if pg.area < 1e-6:
                raise ValueError(f"Del {i + 1} har ikke noe areal")
            mat = d.get("materiale") if d.get("materiale") in MAT else "Betong"
            ut.append({"materiale": mat, "pkt": pk})
        bruk = [b for b in (prof.get("bruk") or ["vegg"]) if b in ("vegg", "bjelke", "soyle")] or ["vegg"]
        r = {"navn": navn, "bruk": bruk, "deler": ut}
        if prof.get("strekk") not in (None, ""):
            r["strekk"] = float(prof["strekk"])
        return r

    def lagre_kompleks_profil(self, prof, gammelt_navn=None):
        prof = self._sjekk_profil(prof)
        liste = self._profil_lager()
        gammelt = gammelt_navn or prof["navn"]
        if gammelt_navn and gammelt_navn != prof["navn"] and any(x["navn"] == prof["navn"] for x in liste):
            raise ValueError("Det finnes allerede en profil med det navnet")

        def fn():
            ny = [x for x in liste if x["navn"] != gammelt] + [prof]
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Liste": json.dumps(ny)})
            berort = set()
            for el in self._profilelementer(gammelt):
                if gammelt != prof["navn"]:
                    self._pset(el, PSET, {"Navn": prof["navn"]})
                self._bygg_profilelement(el, prof)
                berort.add(el.GlobalId)
            return {"profil": prof["navn"], "oppdatert": len(berort)}, berort
        return self.kjor(fn)

    def slett_kompleks_profil(self, navn):
        if self._profilelementer(navn):
            raise ValueError("Profilen er i bruk. Bytt profil på delene først, eller slett dem.")

        def fn():
            ny = [x for x in self._profil_lager() if x["navn"] != navn]
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Liste": json.dumps(ny)})
            return {"slettet": navn}, set()
        return self.kjor(fn)

    def _profilelementer(self, navn):
        ut = []
        for k in ("IfcWall", "IfcBeam", "IfcColumn"):
            for el in self.f.by_type(k):
                d = uel.get_pset(el, PSET)
                if d and d.get("Navn") == navn:
                    ut.append(el)
        return ut

    def _finn_profil(self, navn):
        p = next((x for x in self._profil_lager() if x["navn"] == navn), None)
        if p is None:
            raise ValueError(f"Fant ikke profilen «{navn}»")
        return p

    # ---------- bygging ----------
    def _profil_items(self, prof, art, L, H=None):
        """Ett ekstrudert legeme per del, i elementets lokale koordinater (prosjektenheter)."""
        P = self.tilp
        items = []
        maxy = max(y for d in prof["deler"] for _x, y in d["pkt"])
        for d in prof["deler"]:
            pk = [list(p) for p in d["pkt"]]
            if art == "vegg" and H is not None and prof.get("strekk") is not None:
                dy = float(H) - maxy
                pk = [[x, y + dy if y > float(prof["strekk"]) + 1e-9 else y] for x, y in pk]
            if art == "bjelke":
                pk = [[x, y - maxy] for x, y in pk]
            cp = [self.f.createIfcCartesianPoint([P(x), P(y)]) for x, y in pk]
            prof_def = self.f.createIfcArbitraryClosedProfileDef("AREA", d["materiale"], self.f.createIfcPolyline(cp + [cp[0]]))
            if art == "soyle":
                pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([0.0, 0.0, 0.0]), None, None)
            else:  # tverrsnittet står i lokalt YZ-plan og trekkes langs X
                pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([0.0, 0.0, 0.0]), self.f.createIfcDirection([1.0, 0.0, 0.0]), self.f.createIfcDirection([0.0, 1.0, 0.0]))
            solid = self.f.createIfcExtrudedAreaSolid(prof_def, pos, self.f.createIfcDirection([0.0, 0.0, 1.0]), P(L))
            kat, farge = MAT[d["materiale"]]
            try:
                API("style.assign_item_style", self.f, item=solid, style=self._overflatestil(d["materiale"], farge))
            except Exception:
                pass
            items.append(solid)
        return items

    def _bygg_profilelement(self, el, prof):
        import ifcopenshell.util.representation as urep
        d = uel.get_pset(el, PSET) or {}
        art = d.get("Art")
        L = float(d.get("Lengde") or 1)
        H = float(d["Hoyde"]) if d.get("Hoyde") not in (None, "") else None
        items = self._profil_items(prof, art, L if art != "soyle" else (H or 3.0), H)
        gammel = urep.get_representation(el, "Model", "Body", "MODEL_VIEW")
        if gammel is not None:
            API("geometry.unassign_representation", self.f, product=el, representation=gammel)
            API("geometry.remove_representation", self.f, representation=gammel)
        rep = self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", items)
        API("geometry.assign_representation", self.f, product=el, representation=rep)
        try:
            self._sett_materiale_sett(el, prof)
        except Exception:
            pass

    def _sett_materiale_sett(self, el, prof):
        ms = API("material.add_material_set", self.f, name=prof["navn"], set_type="IfcMaterialConstituentSet")
        for d in prof["deler"]:
            kat, farge = MAT[d["materiale"]]
            m = self._materiale(d["materiale"], kat, farge)
            API("material.add_constituent", self.f, constituent_set=ms, material=m)
        try:
            API("material.unassign_material", self.f, products=[el])
        except Exception:
            pass
        API("material.assign_material", self.f, products=[el], type="IfcMaterialConstituentSet", material=ms)

    def kompleks_element(self, art, p1, p2, etasje_id, profil, hoyde=None, overkant=None):
        """Vegg, bjelke eller søyle med en kompleks profil. Søyle: p1 er punktet (p2 brukes ikke)."""
        if art not in ("vegg", "bjelke", "soyle"):
            raise ValueError("Komplekse profiler kan brukes på vegger, bjelker og søyler")
        prof = self._finn_profil(profil)
        e, kote, eh = self._etasje_info(etasje_id)
        if art != "soyle":
            L = math.dist(p1[:2], p2[:2])
            if L < 0.05:
                raise ValueError("Delen er for kort")
        else:
            L = 0.0
        H = float(hoyde or eh)

        def fn():
            klasse = {"vegg": "IfcWall", "bjelke": "IfcBeam", "soyle": "IfcColumn"}[art]
            el = API("root.create_entity", self.f, ifc_class=klasse, name={"vegg": "Vegg", "bjelke": "Bjelke", "soyle": "Søyle"}[art] + f" – {prof['navn']}")
            if art == "vegg":
                z = kote
                M = self._ramme((p1[0], p1[1], z), (p2[0] - p1[0], p2[1] - p1[1]))
            elif art == "bjelke":
                z = kote + float(overkant if overkant is not None else eh)
                M = self._ramme((p1[0], p1[1], z), (p2[0] - p1[0], p2[1] - p1[1]))
            else:
                M = self._ramme((p1[0], p1[1], kote), (1, 0))
            self._plasser_si(el, M)
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._pset(el, PSET, {"Navn": prof["navn"], "Art": art, "Lengde": float(L), "Hoyde": H if art != "bjelke" else None})
            self._bygg_profilelement(el, prof)
            if art == "vegg":
                # aksen, så veggen er med i fasadene, kan måles og snappes som andre vegger
                import ifcopenshell.util.representation as urep
                ctx = urep.get_context(self.f, "Model", "Axis", "GRAPH_VIEW")
                if ctx is not None:
                    pl = self.f.createIfcPolyline([self.f.createIfcCartesianPoint([0.0, 0.0]), self.f.createIfcCartesianPoint([self.tilp(L), 0.0])])
                    API("geometry.assign_representation", self.f, product=el, representation=self.f.createIfcShapeRepresentation(ctx, "Axis", "Curve2D", [pl]))
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    def kompleks_profil_data(self, el):
        d = uel.get_pset(el, PSET)
        if not d:
            return None
        return {"navn": d.get("Navn"), "art": d.get("Art"), "lengde": d.get("Lengde"), "hoyde": d.get("Hoyde")}

    def bytt_kompleks_profil(self, gid, navn, hoyde=None):
        el = self.f.by_guid(gid)
        if not uel.get_pset(el, PSET):
            raise ValueError("Delen har ikke kompleks profil")
        prof = self._finn_profil(navn)

        def fn():
            ny = {"Navn": prof["navn"]}
            if hoyde is not None:
                ny["Hoyde"] = float(hoyde)
            self._pset(el, PSET, ny)
            self._bygg_profilelement(el, prof)
            return {"id": gid}, {gid}
        return self.kjor(fn)


class SkraaVegg:
    """Skrå vegger (som ArchiCADs geometrimetoder for vegg): skrå (begge sider heller likt) eller dobbeltskrå (sidene heller
    hver sin vei, f.eks. en vegg som smalner oppover). Vinkelen er fra loddrett; positiv vinkel heller mot venstre side."""

    def _skraa_profil(self, t, H, v1, v2, dobbel=False):
        # dobbeltskrå: positive vinkler på begge sider gjør veggen smalere oppover (høyre side heller mot venstre)
        a1, a2 = math.tan(math.radians(v1)), (-1.0 if dobbel else 1.0) * math.tan(math.radians(v2))
        # venstre side (x = 0) og høyre side (x = t) ved foten; toppen forskyves med H·tan(vinkel)
        p = [[0.0, 0.0], [t, 0.0], [t + H * a2, H], [H * a1, H]]
        from shapely.geometry import Polygon
        if not Polygon(p).is_valid or Polygon(p).area < 1e-4 or (t + H * a2) - (H * a1) < 0.01:
            raise ValueError("Vinklene gjør at veggen ikke har tykkelse på toppen – bruk mindre vinkler")
        return p

    def skraa_vegg(self, p1, p2, etasje_id, tykkelse=0.2, hoyde=None, vinkel=10.0, vinkel2=None, materiale="Betong"):
        e, kote, eh = self._etasje_info(etasje_id)
        H = float(hoyde or eh)
        t = float(tykkelse)
        v1 = float(vinkel)
        v2 = float(vinkel if vinkel2 is None else vinkel2)
        if not -45 <= v1 <= 45 or not -45 <= v2 <= 45:
            raise ValueError("Vinkelen må være mellom −45° og 45° fra loddrett")
        if not 0.02 <= t <= 2:
            raise ValueError("Tykkelsen må være mellom 20 mm og 2 m")
        L = math.dist(p1[:2], p2[:2])
        if L < 0.05:
            raise ValueError("Veggen er for kort")
        mat = materiale if materiale in MAT else "Betong"
        prof = {"navn": "Skrå vegg", "deler": [{"materiale": mat, "pkt": self._skraa_profil(t, H, v1, v2, vinkel2 is not None)}]}

        def fn():
            el = API("root.create_entity", self.f, ifc_class="IfcWall", name="Skrå vegg" if vinkel2 is None else "Dobbeltskrå vegg")
            self._plasser_si(el, self._ramme((p1[0], p1[1], kote), (p2[0] - p1[0], p2[1] - p1[1])))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            items = self._profil_items(prof, "vegg", L, None)
            rep = self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", items)
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            import ifcopenshell.util.representation as urep
            ctx = urep.get_context(self.f, "Model", "Axis", "GRAPH_VIEW")
            if ctx is not None:
                pl = self.f.createIfcPolyline([self.f.createIfcCartesianPoint([0.0, 0.0]), self.f.createIfcCartesianPoint([self.tilp(L), 0.0])])
                API("geometry.assign_representation", self.f, product=el, representation=self.f.createIfcShapeRepresentation(ctx, "Axis", "Curve2D", [pl]))
            kat, farge = MAT[mat]
            self._sett_materiale(el, mat, kat, farge)
            self._pset(el, "ViddeArch_SkraaVegg", {"Tykkelse": t, "Hoyde": H, "Vinkel": v1, "Vinkel2": v2, "Dobbel": vinkel2 is not None, "Lengde": L, "Materiale": mat})
            self._pset(el, "Pset_WallCommon", {"IsExternal": False})
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    def skraavegg_data(self, el):
        d = uel.get_pset(el, "ViddeArch_SkraaVegg")
        if not d:
            return None
        return {"tykkelse": float(d["Tykkelse"]), "hoyde": float(d["Hoyde"]), "vinkel": float(d["Vinkel"]), "vinkel2": float(d["Vinkel2"]), "dobbel": bool(d.get("Dobbel")),
                "materiale": d.get("Materiale") or "Betong"}

    def endre_skraavegg(self, gid, tykkelse=None, hoyde=None, vinkel=None, vinkel2=None, materiale=None):
        import ifcopenshell.util.representation as urep
        el = self.f.by_guid(gid)
        d = self.skraavegg_data(el)
        if d is None:
            raise ValueError("Veggen er ikke en skrå vegg")
        t = float(tykkelse if tykkelse is not None else d["tykkelse"])
        H = float(hoyde if hoyde is not None else d["hoyde"])
        v1 = float(vinkel if vinkel is not None else d["vinkel"])
        v2 = float(vinkel2 if vinkel2 is not None else (v1 if not d["dobbel"] else d["vinkel2"]))
        mat = materiale if materiale in MAT else d["materiale"]
        L = float((uel.get_pset(el, "ViddeArch_SkraaVegg") or {}).get("Lengde") or 1)
        prof = {"navn": "Skrå vegg", "deler": [{"materiale": mat, "pkt": self._skraa_profil(t, H, v1, v2, d["dobbel"])}]}

        def fn():
            gml = urep.get_representation(el, "Model", "Body", "MODEL_VIEW")
            if gml is not None:
                API("geometry.unassign_representation", self.f, product=el, representation=gml)
                API("geometry.remove_representation", self.f, representation=gml)
            rep = self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", self._profil_items(prof, "vegg", L, None))
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            self._pset(el, "ViddeArch_SkraaVegg", {"Tykkelse": t, "Hoyde": H, "Vinkel": v1, "Vinkel2": v2, "Materiale": mat})
            return {"id": gid}, {gid}
        return self.kjor(fn)
