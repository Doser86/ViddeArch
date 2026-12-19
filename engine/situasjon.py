# ViddeArch – situasjonsplan: eiendomsgrense, nabobygg og vei, med bygningens fotavtrykk (BYA) og avstand til grensen.
# Avstandskravet følger plan- og bygningsloven § 29-4 andre ledd: minst halve byggverkets høyde og ikke under 4 m,
# hvis ikke annet er bestemt i plan. Plassering nærmere krever nabosamtykke eller dispensasjon (§ 29-4 tredje ledd).
import json
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

ARTER = {"grense": ("PROPERTYBOUNDARY", "Eiendomsgrense"), "nabobygg": ("NEIGHBOURBUILDING", "Nabobygg"), "vei": ("ROAD", "Vei")}


class Situasjon:
    def _sit_beholder(self):
        s = self.f.by_type("IfcSite")
        return s[0] if s else self.etasje(self.etasjer()[0]["id"])

    def situasjonselement(self, art, punkter, navn=None, hoyde=None):
        """Lagrer eiendomsgrense, nabobygg (med mønehøyde) eller vei som 2D-element i situasjonen."""
        if art not in ARTER:
            raise ValueError("Ukjent element i situasjonsplanen")
        punkter = self._sjekk_omriss(punkter, ARTER[art][1], 0.5) if art != "vei" or len(punkter) >= 3 else punkter
        if art == "vei" and len(punkter) < 2:
            raise ValueError("Veien trenger minst to punkter")
        obj, std = ARTER[art]

        def fn():
            a = API("root.create_entity", self.f, ifc_class="IfcAnnotation", name=navn or std)
            a.ObjectType = obj
            beh = self._sit_beholder()
            try:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[a])
            except Exception:
                API("aggregate.assign_object", self.f, relating_object=beh, products=[a])
            self._pset(a, "ViddeArch_Situasjon", {"Art": art, "Punkter": json.dumps([[float(x), float(y)] for x, y in punkter]),
                                                    **({"Monehoyde": float(hoyde)} if hoyde not in (None, "") else {})})
            return {"id": a.GlobalId}, set()
        return self.kjor(fn)[0]

    def situasjon(self):
        ut = {"grense": [], "nabobygg": [], "vei": []}
        for a in self.alle("IfcAnnotation"):
            d = uel.get_pset(a, "ViddeArch_Situasjon") or {}
            if d.get("Art") in ut:
                try:
                    pts = json.loads(d.get("Punkter") or "[]")
                except Exception:
                    continue
                ut[d["Art"]].append({"id": a.GlobalId, "navn": a.Name or "", "punkter": pts, "hoyde": d.get("Monehoyde")})
        return ut

    def fotavtrykk(self):
        """Bygningens fotavtrykk (BYA-omriss) sett ovenfra: unionen av veggenes plansnitt og dekker i alle etasjer."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        biter = []
        for s in self.etasjer():
            e = self.etasje(s["id"])
            v = self._veggomriss(e)
            if v is not None and not v.is_empty:
                biter.append(v)
        if not biter:
            return None
        u = unary_union(biter)
        # fyll innsiden: konveks fylling av hull (rommene) gir yttergrensen
        geoms = getattr(u, "geoms", [u])
        ytre = [Polygon(g.exterior) for g in geoms if g.geom_type == "Polygon"]
        # veggomrisset er utvidet 2 mm for å lukke skjøter; trekk det inn igjen så mål og BYA blir eksakte
        return unary_union(ytre).buffer(-0.002, join_style=2) if ytre else None

    def byggehoyde(self):
        """Høyeste punkt på bygget (vegger, tak) over planert terreng – brukt for halve høyden i § 29-4."""
        try:
            tz = float(self.prosjektinfo().get("terreng") or 0)
        except Exception:
            tz = 0.0
        topp = tz
        for el in list(self.alle("IfcWall")) + list(self.alle("IfcRoof")) + [x for x in self.alle("IfcSlab") if uel.get_predefined_type(x) == "ROOF"]:
            mh = self._mesh(el)
            if mh:
                topp = max(topp, float(mh[0][:, 2].max()))
        return max(0.0, topp - tz)

    def grenseavstander(self):
        """Korteste avstand fra fotavtrykket til hver side av eiendomsgrensen, med krav etter pbl. § 29-4."""
        from shapely.geometry import LineString
        fot = self.fotavtrykk()
        sit = self.situasjon()
        if fot is None or not sit["grense"]:
            return {"sider": [], "krav": None}
        H = self.byggehoyde()
        krav = max(4.0, H / 2)
        sider = []
        for g in sit["grense"]:
            p = g["punkter"]
            for a, b in zip(p, p[1:] + p[:1]):
                side = LineString([a, b])
                d = fot.distance(side)
                # punktene som gir korteste avstand (for målelinjen)
                from shapely.ops import nearest_points
                q1, q2 = nearest_points(fot, side)
                sider.append({"a": a, "b": b, "avstand": d, "fra": [q1.x, q1.y], "til": [q2.x, q2.y], "ok": d >= krav - 1e-3})
        return {"sider": sider, "krav": krav, "hoyde": H}

    def _tegn_situasjon(self):
        """Situasjonsplan: eiendomsgrense (strek-prikk), bygningens fotavtrykk med skravur, nabobygg, vei og avstandsmål."""
        prim = []
        try:
            prim += self._terrengflater_plan() + self._vegetasjon_plan()
        except Exception:
            pass
        if hasattr(self, "hoydekurver_prim"):
            try:
                prim += self.hoydekurver_prim()  # kotelinjer på terrenget
            except Exception:
                pass
        if hasattr(self, "_terrengfall_plan"):
            try:
                prim += self._terrengfall_plan()
            except Exception:
                pass
        if hasattr(self, "georef_prim"):
            try:
                prim += self.georef_prim()  # nullpunktet med kartkoordinater
            except Exception:
                pass
        sit = self.situasjon()
        fot = self.fotavtrykk()
        if fot is not None:
            for g in getattr(fot, "geoms", [fot]):
                prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [], "fyll": "#d4d7e0", "lag": "kutt"})
                x0, y0, x1, y1 = g.bounds
                k = x0 - (y1 - y0)
                from shapely.geometry import LineString
                while k < x1:
                    s = g.intersection(LineString([(k, y0), (k + (y1 - y0), y1)]))
                    for l in getattr(s, "geoms", [s]):
                        if l.geom_type == "LineString" and l.length > 0:
                            c = list(l.coords)
                            prim.append({"t": "linje", "a": c[0], "b": c[-1], "lag": "skravur", "fotavtrykk": True})
                    k += 0.8
            c = fot.representative_point()
            prim.append({"t": "tekst", "p": (c.x, c.y), "tekst": f"BYA {fot.area:.1f} m²".replace(".", ","), "h": 2.5, "lag": "tekst"})
        for g in sit["grense"]:
            p = g["punkter"]
            for a, b in zip(p, p[1:] + p[:1]):
                prim.append({"t": "linje", "a": tuple(a), "b": tuple(b), "lag": "akse", "stiplet": True})
            for q in p:
                prim.append({"t": "sirkel", "p": tuple(q), "r": 0.25, "lag": "akse"})
        for n in sit["nabobygg"]:
            p = n["punkter"]
            prim.append({"t": "flate", "ytre": [tuple(x) for x in p] + [tuple(p[0])], "hull": [], "fyll": None, "lag": "projeksjon"})
            from shapely.geometry import Polygon
            c = Polygon(p).representative_point()
            tekst = n["navn"] or "Nabobygg"
            prim.append({"t": "tekst", "p": (c.x, c.y), "tekst": tekst, "h": 2.2, "lag": "tekst"})
            if n.get("hoyde") is not None:
                prim.append({"t": "tekst", "p": (c.x, c.y), "tekst": f"Møne {self.kotetekst(float(n['hoyde']))}", "h": 2.0, "lag": "tekst", "dy": 3.4})
        for v in sit["vei"]:
            p = v["punkter"]
            for a, b in zip(p, p[1:]):
                prim.append({"t": "linje", "a": tuple(a), "b": tuple(b), "lag": "projeksjon"})
        av = self.grenseavstander()
        for s in av["sider"]:
            if s["avstand"] > 60:
                continue
            # avstand i meter med to desimaler, slik situasjonsplaner vanligvis målsettes
            for q in self._maallinje(tuple(s["fra"]), tuple(s["til"]), tuple(s["fra"])):
                if q.get("t") == "tekst":
                    q = {**q, "tekst": f"{s['avstand']:.2f} m".replace(".", ",")}
                prim.append(q)
            if not s["ok"]:
                m = ((s["fra"][0] + s["til"][0]) / 2, (s["fra"][1] + s["til"][1]) / 2)
                prim.append({"t": "tekst", "p": m, "tekst": f"< {av['krav']:.1f} m".replace(".", ","), "h": 2.2, "lag": "rev", "dy": 3.0})
        return {"prim": prim, "navn": "Situasjonsplan", "type": "situasjon"}
