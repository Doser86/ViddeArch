# ViddeArch – profilsystemer for bjelker og søyler (som ArchiCADs profiler og bygningsmaterialer).
# Tre (C24, limtre GL30c, LVL), stål (IPE, HEA, HEB, KFHR, rør) og betong. Profilene skrives som ekte IFC-profiler
# (IfcRectangleProfileDef, IfcIShapeProfileDef, IfcRectangleHollowProfileDef, IfcCircleProfileDef, IfcCircleHollowProfileDef)
# i et IfcMaterialProfileSet på en type (IfcBeamType/IfcColumnType) per profil – det kalkyle og statiker forventer.
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

# Stål: navn -> (h, b, tw, tf, r) i mm (Euronorm-tabeller)
IPE = {100: (100, 55, 4.1, 5.7, 7), 120: (120, 64, 4.4, 6.3, 7), 140: (140, 73, 4.7, 6.9, 7), 160: (160, 82, 5.0, 7.4, 9), 180: (180, 91, 5.3, 8.0, 9),
       200: (200, 100, 5.6, 8.5, 12), 220: (220, 110, 5.9, 9.2, 12), 240: (240, 120, 6.2, 9.8, 15), 270: (270, 135, 6.6, 10.2, 15), 300: (300, 150, 7.1, 10.7, 15),
       330: (330, 160, 7.5, 11.5, 18), 360: (360, 170, 8.0, 12.7, 18), 400: (400, 180, 8.6, 13.5, 21), 450: (450, 190, 9.4, 14.6, 21), 500: (500, 200, 10.2, 16.0, 21),
       600: (600, 220, 12.0, 19.0, 24)}
HEA = {100: (96, 100, 5.0, 8.0, 12), 120: (114, 120, 5.0, 8.0, 12), 140: (133, 140, 5.5, 8.5, 12), 160: (152, 160, 6.0, 9.0, 15), 180: (171, 180, 6.0, 9.5, 15),
       200: (190, 200, 6.5, 10.0, 18), 220: (210, 220, 7.0, 11.0, 18), 240: (230, 240, 7.5, 12.0, 21), 260: (250, 260, 7.5, 12.5, 24), 280: (270, 280, 8.0, 13.0, 24),
       300: (290, 300, 8.5, 14.0, 27)}
HEB = {100: (100, 100, 6.0, 10.0, 12), 120: (120, 120, 6.5, 11.0, 12), 140: (140, 140, 7.0, 12.0, 12), 160: (160, 160, 8.0, 13.0, 15), 180: (180, 180, 8.5, 14.0, 15),
       200: (200, 200, 9.0, 15.0, 18), 220: (220, 220, 9.5, 16.0, 18), 240: (240, 240, 10.0, 17.0, 21), 260: (260, 260, 10.0, 17.5, 24), 280: (280, 280, 10.5, 18.0, 24),
       300: (300, 300, 11.0, 19.0, 27)}
KFHR = [(60, 4), (80, 4), (80, 5), (100, 4), (100, 5), (100, 6), (120, 5), (120, 6), (150, 6), (150, 8), (200, 8), (200, 10)]
ROR = [(60.3, 4), (76.1, 4), (88.9, 5), (114.3, 5), (139.7, 6), (168.3, 6), (219.1, 8)]
C24 = [(36, 48), (36, 73), (36, 98), (48, 48), (48, 98), (48, 148), (48, 173), (48, 198), (48, 223), (48, 248), (73, 198), (73, 223), (98, 98), (98, 198)]
GL_B = [90, 115, 140, 165, 190, 215]
LVL_B = [45, 51, 63, 75]
LVL_H = [200, 220, 240, 260, 300, 360, 400, 450, 500, 600]


def _gl_dim():
    return [(b, h) for b in GL_B for h in range(135, 1216, 45)]


SYSTEMER = {
    "Konstruksjonsvirke C24": {"form": "rekt", "mat": "Konstruksjonsvirke C24", "gruppe": "Tre", "dim": [f"{b}×{h}" for b, h in C24]},
    "Limtre GL30c": {"form": "rekt", "mat": "Limtre GL30c", "gruppe": "Tre", "dim": [f"{b}×{h}" for b, h in _gl_dim()]},
    "LVL": {"form": "rekt", "mat": "LVL", "gruppe": "Tre", "dim": [f"{b}×{h}" for b in LVL_B for h in LVL_H]},
    "Stål IPE": {"form": "I", "mat": "Stål S355", "gruppe": "Stål", "dim": [f"IPE {n}" for n in IPE]},
    "Stål HEA": {"form": "I", "mat": "Stål S355", "gruppe": "Stål", "dim": [f"HEA {n}" for n in HEA]},
    "Stål HEB": {"form": "I", "mat": "Stål S355", "gruppe": "Stål", "dim": [f"HEB {n}" for n in HEB]},
    "Stål KFHR (firkantrør)": {"form": "RHS", "mat": "Stål S355", "gruppe": "Stål", "dim": [f"KFHR {s}×{s}×{t}" for s, t in KFHR]},
    "Stål rør (CHS)": {"form": "CHS", "mat": "Stål S355", "gruppe": "Stål", "dim": [f"Rør {d}×{t}" for d, t in ROR]},
    "Betong rektangulær": {"form": "rekt", "mat": "Betong B35 armert", "gruppe": "Betong", "dim": ["200×200", "200×300", "250×400", "300×300", "300×500", "400×400", "400×600"], "fri": True},
    "Betong rund": {"form": "sirkel", "mat": "Betong B35 armert", "gruppe": "Betong", "dim": ["Ø200", "Ø250", "Ø300", "Ø400", "Ø500"], "fri": True},
}


def mal(system, dim):
    """Profilmål i meter: {form, b, h, tw, tf, r, t, navn}. dim er katalognavn eller 'b×h' (mm) for fri størrelse."""
    if system not in SYSTEMER:
        raise ValueError("Profilsystemet finnes ikke")
    s = SYSTEMER[system]
    f = s["form"]
    d = str(dim).replace("x", "×").replace("X", "×").replace("*", "×").strip()
    try:
        p = _mal(f, d)
    except (KeyError, ValueError, IndexError):
        raise ValueError(f"Ukjent dimensjon «{dim}» for {system}") from None
    if p["h"] <= 0 or p["b"] <= 0 or p["h"] > 5 or p["b"] > 5:
        raise ValueError(f"Ukjent dimensjon «{dim}» for {system}")
    if p.get("t") is not None and (p["t"] <= 0 or 2 * p["t"] >= min(p["b"], p["h"])):
        raise ValueError(f"Ukjent dimensjon «{dim}» for {system}")
    return p


def _mal(f, d):
    if f == "I":
        n = int(d.split()[-1])
        tab = {"IPE": IPE, "HEA": HEA, "HEB": HEB}[d.split()[0]]
        h, b, tw, tf, r = tab[n]
        return {"form": "I", "h": h / 1000, "b": b / 1000, "tw": tw / 1000, "tf": tf / 1000, "r": r / 1000, "navn": d}
    if f == "RHS":
        a, _, t = d.replace("KFHR", "").strip().split("×")
        return {"form": "RHS", "h": float(a) / 1000, "b": float(a) / 1000, "t": float(t) / 1000, "navn": d}
    if f == "CHS":
        a, t = d.replace("Rør", "").strip().split("×")
        return {"form": "CHS", "h": float(a) / 1000, "b": float(a) / 1000, "t": float(t) / 1000, "navn": d}
    if f == "sirkel":
        a = float(d.replace("Ø", ""))
        return {"form": "sirkel", "h": a / 1000, "b": a / 1000, "navn": f"Ø{a:g}"}
    b, h = (float(x) for x in d.split("×"))
    return {"form": "rekt", "h": h / 1000, "b": b / 1000, "navn": f"{b:g}×{h:g}"}


class Profiler:
    def profilsystemer(self):
        return {"systemer": [{"navn": k, "gruppe": v["gruppe"], "form": v["form"], "materiale": v["mat"], "dimensjoner": v["dim"], "fri": bool(v.get("fri"))}
                             for k, v in SYSTEMER.items()]}

    def _ifc_profil(self, p, dy=0.0):
        """Lager IFC-profilen i prosjektenheter. dy flytter profilen loddrett (for overkant/underkant)."""
        P = self.tilp
        pos = self.f.create_entity("IfcAxis2Placement2D", Location=self.f.create_entity("IfcCartesianPoint", (0.0, P(dy))))
        navn = p["navn"]
        if p["form"] == "I":
            return self.f.create_entity("IfcIShapeProfileDef", ProfileType="AREA", ProfileName=navn, Position=pos, OverallWidth=P(p["b"]), OverallDepth=P(p["h"]),
                                        WebThickness=P(p["tw"]), FlangeThickness=P(p["tf"]), FilletRadius=P(p["r"]))
        if p["form"] == "RHS":
            return self.f.create_entity("IfcRectangleHollowProfileDef", ProfileType="AREA", ProfileName=navn, Position=pos, XDim=P(p["b"]), YDim=P(p["h"]),
                                        WallThickness=P(p["t"]))
        if p["form"] == "CHS":
            return self.f.create_entity("IfcCircleHollowProfileDef", ProfileType="AREA", ProfileName=navn, Position=pos, Radius=P(p["h"] / 2), WallThickness=P(p["t"]))
        if p["form"] == "sirkel":
            return self.f.create_entity("IfcCircleProfileDef", ProfileType="AREA", ProfileName=navn, Position=pos, Radius=P(p["h"] / 2))
        return self.f.create_entity("IfcRectangleProfileDef", ProfileType="AREA", ProfileName=navn, Position=pos, XDim=P(p["b"]), YDim=P(p["h"]))

    def _profiltype(self, klasse, system, p):
        """Én type per system og profil (som i ArchiCAD: samme profil = samme type), med IfcMaterialProfileSet."""
        navn = f"{system} {p['navn']}" if not p["navn"].startswith(system.split()[-1]) else p["navn"]
        for t in self.alle(klasse):
            if t.Name == navn:
                return t
        t = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
        try:
            t.PredefinedType = "BEAM" if klasse == "IfcBeamType" else "COLUMN"
        except Exception:
            pass
        s = SYSTEMER[system]
        import materialer as _mb
        d = _mb.oppslag(s["mat"]) or {"k": "", "f": (0.8, 0.8, 0.8)}
        m = self._materiale(s["mat"], d["k"], d["f"])
        sett = API("material.add_material_set", self.f, name=navn, set_type="IfcMaterialProfileSet")
        API("material.add_profile", self.f, profile_set=sett, material=m, profile=self._ifc_profil(p))
        API("material.assign_material", self.f, products=[t], type="IfcMaterialProfileSet", material=sett)
        self._pset(t, "ViddeArch_Profil", {"System": system, "Profil": p["navn"], "Bredde": p["b"], "Hoyde": p["h"]})
        return t

    def _ny_form(self, el, t, rep):
        """Typen tildeles først (gir IfcMaterialProfileSetUsage), så erstattes formen den lager med vår egen (riktig ankerpunkt og helning)."""
        API("type.assign_type", self.f, related_objects=[el], relating_type=t)
        for r in list(getattr(el.Representation, "Representations", None) or []):
            API("geometry.unassign_representation", self.f, product=el, representation=r)
            API("geometry.remove_representation", self.f, representation=r)
        API("geometry.assign_representation", self.f, product=el, representation=rep)

    def profilbjelke(self, p1, p2, etasje_id, system="Limtre GL30c", dim="115×360", overkant=None, sluttkant=None,
                     posisjon="overkant", forskyvning=0.0, baerende=True, utvendig=False):
        """Bjelke med ekte profil. overkant = høyde over etasjegulv i startpunktet, sluttkant i sluttpunktet (skrå bjelke).
        posisjon: overkant/senter/underkant – hvor referanselinjen ligger i profilet (som ArchiCADs ankerpunkt)."""
        e, kote, eh = self._etasje_info(etasje_id)
        p = mal(system, dim)
        z1 = kote + float(overkant if overkant is not None else eh)
        z2 = kote + float(sluttkant if sluttkant is not None else (overkant if overkant is not None else eh))
        a = np.array([p1[0], p1[1], z1], float)
        b = np.array([p2[0], p2[1], z2], float)
        L = float(np.linalg.norm(b - a))
        if L < 0.01:
            raise ValueError("Bjelken er for kort")
        dy = {"overkant": -p["h"] / 2, "underkant": p["h"] / 2}.get(posisjon, 0.0)

        def fn():
            P = self.tilp
            t = self._profiltype("IfcBeamType", system, p)
            el = API("root.create_entity", self.f, ifc_class="IfcBeam", name=t.Name)
            el.PredefinedType = "BEAM"
            prof = self._ifc_profil(p, dy)
            solid = self.f.create_entity("IfcExtrudedAreaSolid", SweptArea=prof,
                                         Position=self.f.create_entity("IfcAxis2Placement3D", Location=self.f.create_entity("IfcCartesianPoint", (0.0, P(forskyvning), 0.0)),
                                                                       Axis=self.f.create_entity("IfcDirection", (1.0, 0.0, 0.0)), RefDirection=self.f.create_entity("IfcDirection", (0.0, 1.0, 0.0))),
                                         ExtrudedDirection=self.f.create_entity("IfcDirection", (0.0, 0.0, 1.0)), Depth=P(L))
            rep = self.f.create_entity("IfcShapeRepresentation", ContextOfItems=self.body, RepresentationIdentifier="Body", RepresentationType="SweptSolid", Items=[solid])
            self._ny_form(el, t, rep)
            x = (b - a) / L
            y = np.cross([0, 0, 1.0], x)
            y = y / np.linalg.norm(y) if np.linalg.norm(y) > 1e-9 else np.array([0, 1.0, 0])
            z = np.cross(x, y)
            M4 = np.eye(4)
            M4[:3, 0], M4[:3, 1], M4[:3, 2], M4[:3, 3] = x, y, z, a
            self._plasser_si(el, M4)
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            helning = math.degrees(math.atan2(z2 - z1, math.dist(p1, p2)))
            self._pset(el, "Pset_BeamCommon", {"LoadBearing": bool(baerende), "IsExternal": bool(utvendig), "Span": P(L), "Slope": helning})
            self._pset(el, "ViddeArch_Profil", {"System": system, "Profil": p["navn"], "Posisjon": posisjon, "Overkant": float(overkant if overkant is not None else eh)})
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    def buet_profilbjelke(self, p1, p2, p3, etasje_id, system="Limtre GL30c", dim="115×360", overkant=None, posisjon="overkant",
                          baerende=True, utvendig=False, segmenter=0):
        """Buet bjelke i plan gjennom tre punkter (start, slutt, punkt på buen): profilet roteres om en loddrett akse gjennom
        buens sentrum (IfcRevolvedAreaSolid), så bjelken er en ekte bue i IFC og ikke rette biter."""
        e, kote, eh = self._etasje_info(etasje_id)
        p = mal(system, dim)
        c, r, vinkler = self._bue(p1, p2, p3)
        a0, a1 = vinkler[0], vinkler[-1]
        d = a1 - a0
        if r < max(p["b"], 0.05):
            raise ValueError("Buen er for krapp for bjelkebredden – velg en større radius")
        if abs(d) < 1e-3:
            raise ValueError("Bjelken er for kort")
        start = a0 if d > 0 else a1
        z = kote + float(overkant if overkant is not None else eh)
        dy = {"overkant": -p["h"] / 2, "underkant": p["h"] / 2}.get(posisjon, 0.0)

        def fn():
            P = self.tilp
            t = self._profiltype("IfcBeamType", system, p)
            el = API("root.create_entity", self.f, ifc_class="IfcBeam", name=t.Name)
            el.PredefinedType = "BEAM"
            n_seg = int(segmenter or 0)
            if n_seg >= 2:
                # segmentert bjelke (som ArchiCAD): rette biter langs korden, gjæret mot hverandre ved å forlenge hver bit litt
                prof = self._ifc_profil(p, dy)
                items = []
                dphi = abs(d) / n_seg
                for i in range(n_seg):
                    f0, f1 = i * dphi, (i + 1) * dphi
                    q0 = np.array([r * math.cos(f0), r * math.sin(f0)])
                    q1 = np.array([r * math.cos(f1), r * math.sin(f1)])
                    ch = q1 - q0
                    Lc = float(np.linalg.norm(ch))
                    u_ = ch / Lc
                    n_ = np.array([-u_[1], u_[0]])
                    ekstra = p["b"] / 2 * math.tan(dphi / 2)  # dekker gjæringen på yttersiden
                    o_ = q0 - u_ * ekstra
                    pos_ = self.f.create_entity("IfcAxis2Placement3D", Location=self.f.create_entity("IfcCartesianPoint", (P(o_[0]), P(o_[1]), 0.0)),
                                                Axis=self.f.create_entity("IfcDirection", (float(u_[0]), float(u_[1]), 0.0)),
                                                RefDirection=self.f.create_entity("IfcDirection", (float(n_[0]), float(n_[1]), 0.0)))
                    items.append(self.f.create_entity("IfcExtrudedAreaSolid", SweptArea=prof, Position=pos_,
                                                      ExtrudedDirection=self.f.create_entity("IfcDirection", (0.0, 0.0, 1.0)), Depth=P(Lc + 2 * ekstra)))
                rep = self.f.create_entity("IfcShapeRepresentation", ContextOfItems=self.body, RepresentationIdentifier="Body", RepresentationType="SweptSolid", Items=items)
                self._ny_form(el, t, rep)
                M4 = np.eye(4)
                M4[:3, 0] = [math.cos(start), math.sin(start), 0.0]
                M4[:3, 1] = [-math.sin(start), math.cos(start), 0.0]
                M4[:3, 3] = [c[0], c[1], z]
                self._plasser_si(el, M4)
                API("spatial.assign_container", self.f, relating_structure=e, products=[el])
                self._pset(el, "Pset_BeamCommon", {"LoadBearing": bool(baerende), "IsExternal": bool(utvendig), "Span": P(abs(d) * r)})
                self._pset(el, "ViddeArch_Profil", {"System": system, "Profil": p["navn"], "Posisjon": posisjon, "Overkant": float(overkant if overkant is not None else eh)})
                self._pset(el, "ViddeArch_Bue", {"Senter": f"{c[0]:.4f},{c[1]:.4f}", "Radius": r, "Fra": a0, "Til": a1, "Segmenter": n_seg})
                return {"id": el.GlobalId, "radius": r, "lengde": abs(d) * r, "segmenter": n_seg}, {el.GlobalId}
            prof = self._ifc_profil(p, dy)
            prof.Position.Location.Coordinates = (P(r), P(dy))  # profilet står i avstand r fra rotasjonsaksen
            pos = self.f.create_entity("IfcAxis2Placement3D", Location=self.f.create_entity("IfcCartesianPoint", (0.0, 0.0, 0.0)),
                                       Axis=self.f.create_entity("IfcDirection", (0.0, -1.0, 0.0)), RefDirection=self.f.create_entity("IfcDirection", (1.0, 0.0, 0.0)))
            akse = self.f.create_entity("IfcAxis1Placement", Location=self.f.create_entity("IfcCartesianPoint", (0.0, 0.0, 0.0)),
                                        Axis=self.f.create_entity("IfcDirection", (0.0, -1.0, 0.0)))  # mot klokka sett ovenfra (kontrollert)
            solid = self.f.create_entity("IfcRevolvedAreaSolid", SweptArea=prof, Position=pos, Axis=akse, Angle=abs(d))
            rep = self.f.create_entity("IfcShapeRepresentation", ContextOfItems=self.body, RepresentationIdentifier="Body", RepresentationType="SweptSolid", Items=[solid])
            self._ny_form(el, t, rep)
            M4 = np.eye(4)
            M4[:3, 0] = [math.cos(start), math.sin(start), 0.0]
            M4[:3, 1] = [-math.sin(start), math.cos(start), 0.0]
            M4[:3, 3] = [c[0], c[1], z]
            self._plasser_si(el, M4)
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._pset(el, "Pset_BeamCommon", {"LoadBearing": bool(baerende), "IsExternal": bool(utvendig), "Span": P(abs(d) * r)})
            self._pset(el, "ViddeArch_Profil", {"System": system, "Profil": p["navn"], "Posisjon": posisjon, "Overkant": float(overkant if overkant is not None else eh)})
            self._pset(el, "ViddeArch_Bue", {"Senter": f"{c[0]:.4f},{c[1]:.4f}", "Radius": r, "Fra": a0, "Til": a1})
            return {"id": el.GlobalId, "radius": r, "lengde": abs(d) * r}, {el.GlobalId}
        return self.kjor(fn)

    def profilsoyle(self, punkt, etasje_id, system="Betong rektangulær", dim="300×300", hoyde=None, vinkel=0.0, baerende=True, utvendig=False):
        e, kote, eh = self._etasje_info(etasje_id)
        p = mal(system, dim)
        H = float(hoyde) if hoyde not in (None, "") else eh
        if H <= 0.01:
            raise ValueError("Søylen må ha en høyde over 0")

        def fn():
            P = self.tilp
            t = self._profiltype("IfcColumnType", system, p)
            el = API("root.create_entity", self.f, ifc_class="IfcColumn", name=t.Name)
            el.PredefinedType = "COLUMN"
            solid = self.f.create_entity("IfcExtrudedAreaSolid", SweptArea=self._ifc_profil(p),
                                         Position=self.f.create_entity("IfcAxis2Placement3D", Location=self.f.create_entity("IfcCartesianPoint", (0.0, 0.0, 0.0))),
                                         ExtrudedDirection=self.f.create_entity("IfcDirection", (0.0, 0.0, 1.0)), Depth=P(H))
            rep = self.f.create_entity("IfcShapeRepresentation", ContextOfItems=self.body, RepresentationIdentifier="Body", RepresentationType="SweptSolid", Items=[solid])
            self._ny_form(el, t, rep)
            v = math.radians(float(vinkel))
            self._plasser_si(el, self._ramme((punkt[0], punkt[1], kote), (math.cos(v), math.sin(v))))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._pset(el, "Pset_ColumnCommon", {"LoadBearing": bool(baerende), "IsExternal": bool(utvendig)})
            self._pset(el, "ViddeArch_Profil", {"System": system, "Profil": p["navn"]})
            berort = {el.GlobalId}
            try:
                for cov in self.f.by_type("IfcCovering"):
                    if uel.get_predefined_type(cov) == "CEILING":
                        berort |= self._kutt_rundt_soyler(cov, [el])
            except Exception:
                pass
            return {"id": el.GlobalId}, berort
        return self.kjor(fn)
