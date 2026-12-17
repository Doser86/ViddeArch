# ViddeArch – steg 2: søyler, bjelker, tak, trapper, rekkverk, rom og objekter fra biblioteket.
# Alle mål inn er i meter. Geometrien lages i prosjektets enhet (self.tilp).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.geom
import ifcopenshell.util.element as uel
from ifcopenshell.util.shape_builder import ShapeBuilder

API = ifcopenshell.api.run

# Biblioteket: navn -> (IFC-klasse, predefinert type, bokser [x, y, z, b, d, h] i meter, farge)
BIBLIOTEK = {
    "Seng 90": ("IfcFurniture", "BED", [[0, 0, 0, 0.9, 2.0, 0.45], [0, 1.9, 0, 0.9, 0.1, 0.8]], (0.85, 0.82, 0.75)),
    "Dobbeltseng 180": ("IfcFurniture", "BED", [[0, 0, 0, 1.8, 2.0, 0.45], [0, 1.9, 0, 1.8, 0.1, 0.8]], (0.85, 0.82, 0.75)),
    "Sofa": ("IfcFurniture", "SOFA", [[0, 0, 0, 2.2, 0.9, 0.42], [0, 0.7, 0, 2.2, 0.2, 0.8], [0, 0, 0, 0.2, 0.9, 0.6], [2.0, 0, 0, 0.2, 0.9, 0.6]], (0.55, 0.58, 0.66)),
    "Spisebord": ("IfcFurniture", "TABLE", [[0, 0, 0.7, 1.8, 0.9, 0.04], [0.05, 0.05, 0, 0.06, 0.06, 0.7], [1.69, 0.05, 0, 0.06, 0.06, 0.7], [0.05, 0.79, 0, 0.06, 0.06, 0.7], [1.69, 0.79, 0, 0.06, 0.06, 0.7]], (0.74, 0.58, 0.40)),
    "Stol": ("IfcFurniture", "CHAIR", [[0, 0, 0.42, 0.45, 0.45, 0.04], [0, 0.41, 0.42, 0.45, 0.04, 0.45], [0.02, 0.02, 0, 0.04, 0.04, 0.42], [0.39, 0.02, 0, 0.04, 0.04, 0.42], [0.02, 0.39, 0, 0.04, 0.04, 0.42], [0.39, 0.39, 0, 0.04, 0.04, 0.42]], (0.74, 0.58, 0.40)),
    "Kjøkkenbenk 60": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 0.6, 0.6, 0.87], [0, 0, 0.87, 0.6, 0.62, 0.03]], (0.93, 0.93, 0.91)),
    "Overskap 60": ("IfcFurniture", "USERDEFINED", [[0, 0.25, 1.45, 0.6, 0.35, 0.7]], (0.93, 0.93, 0.91)),
    "Kjøleskap": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 0.6, 0.6, 1.85]], (0.9, 0.9, 0.92)),
    "WC": ("IfcSanitaryTerminal", "TOILETPAN", [[0.02, 0.15, 0, 0.36, 0.5, 0.4], [0, 0, 0.4, 0.4, 0.2, 0.4]], (0.97, 0.97, 0.97)),
    "Servant": ("IfcSanitaryTerminal", "WASHHANDBASIN", [[0, 0, 0.7, 0.6, 0.45, 0.15]], (0.97, 0.97, 0.97)),
    "Dusj 90": ("IfcSanitaryTerminal", "SHOWER", [[0, 0, 0, 0.9, 0.9, 0.03]], (0.85, 0.9, 0.95)),
    "Badekar": ("IfcSanitaryTerminal", "BATH", [[0, 0, 0, 1.7, 0.75, 0.55]], (0.97, 0.97, 0.97)),
}

TAKTYPER = ("flatt", "pult", "saltak", "valm")


class Del2:
    # ---------- felles ----------
    def _sb(self):
        return ShapeBuilder(self.f)

    def _plasser_si(self, el, matrise):
        API("geometry.edit_object_placement", self.f, product=el, matrix=np.asarray(matrise, float), is_si=True)

    def _ramme(self, origo, retning):
        """4x4-matrise (meter) med x langs retning i planet."""
        d = np.array(retning[:2], float)
        n = np.linalg.norm(d)
        d = d / n if n > 1e-9 else np.array([1.0, 0.0])
        return np.array([[d[0], -d[1], 0, origo[0]], [d[1], d[0], 0, origo[1]], [0, 0, 1, origo[2] if len(origo) > 2 else 0], [0, 0, 0, 1]], float)

    def _sett_materiale(self, el, navn, kategori, farge):
        m = self._materiale(navn, kategori, farge)
        API("material.assign_material", self.f, products=[el], type="IfcMaterial", material=m)

    def _pset(self, el, navn, verdier):
        ps = API("pset.add_pset", self.f, product=el, name=navn)
        API("pset.edit_pset", self.f, pset=ps, properties=verdier)

    def _etasje_info(self, etasje_id):
        e = self.etasje(etasje_id)
        info = next(s for s in self.etasjer() if s["id"] == etasje_id)
        return e, info["kote"], info["hoyde"]

    # ---------- søyle ----------
    def soyle(self, punkt, etasje_id, form="rektangel", bredde=0.2, dybde=0.2, hoyde=None, materiale="betong"):
        e, kote, eh = self._etasje_info(etasje_id)
        hoyde = float(hoyde or eh)

        def fn():
            P = self.tilp
            sb = self._sb()
            if form == "rund":
                profil = sb.profile(sb.circle(radius=P(bredde / 2)))
            else:
                profil = sb.profile(sb.rectangle(size=(P(bredde), P(dybde)), position=(-P(bredde) / 2, -P(dybde) / 2)))
            solid = sb.extrude(profil, magnitude=P(hoyde))
            el = API("root.create_entity", self.f, ifc_class="IfcColumn", name="Søyle")
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [solid]))
            self._plasser_si(el, self._ramme((punkt[0], punkt[1], kote), (1, 0)))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, *self._materialvalg(materiale))
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    def _materialvalg(self, navn):
        return {
            "betong": ("Betong", "concrete", (0.72, 0.72, 0.72)),
            "stål": ("Stål", "steel", (0.55, 0.58, 0.62)),
            "tre": ("Limtre", "wood", (0.85, 0.70, 0.48)),
        }.get(navn, ("Betong", "concrete", (0.72, 0.72, 0.72)))

    # ---------- bjelke ----------
    def bjelke(self, p1, p2, etasje_id, bredde=0.115, hoyde=0.36, overkant=None, materiale="tre"):
        e, kote, eh = self._etasje_info(etasje_id)
        z = kote + float(overkant if overkant is not None else eh)
        L = math.dist(p1, p2)
        if L < 0.01:
            raise ValueError("Bjelken er for kort")

        def fn():
            P = self.tilp
            sb = self._sb()
            profil = sb.profile(sb.rectangle(size=(P(bredde), P(hoyde)), position=(-P(bredde) / 2, -P(hoyde))))
            solid = sb.extrude(profil, magnitude=P(L), position_z_axis=(1.0, 0.0, 0.0), position_x_axis=(0.0, 1.0, 0.0))
            el = API("root.create_entity", self.f, ifc_class="IfcBeam", name="Bjelke")
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [solid]))
            self._plasser_si(el, self._ramme((p1[0], p1[1], z), (p2[0] - p1[0], p2[1] - p1[1])))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, *self._materialvalg(materiale))
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- tak ----------
    def tak(self, punkter, etasje_id, taktype="saltak", vinkel=30.0, tykkelse=0.3, utstikk=0.5, fot=None):
        """Tak over et omriss. Første kant er takfoten (gesimsen). fot = høyde over etasjen (standard: etasjehøyden)."""
        if taktype not in TAKTYPER:
            raise ValueError("Ukjent taktype")
        if len(punkter) < 3:
            raise ValueError("Taket trenger minst tre punkter")
        e, kote, eh = self._etasje_info(etasje_id)
        z0 = kote + float(fot if fot is not None else eh)
        a = np.radians(float(vinkel))
        tan = math.tan(a)
        p0 = np.array(punkter[0], float)
        ret = np.array(punkter[1], float) - p0
        ret /= np.linalg.norm(ret)
        nor = np.array([-ret[1], ret[0]])
        lok = [((np.array(p) - p0) @ ret, (np.array(p) - p0) @ nor) for p in punkter]
        xs = [p[0] for p in lok]
        ys = [p[1] for p in lok]
        x0, x1, y0, y1 = min(xs) - utstikk, max(xs) + utstikk, min(ys) - utstikk, max(ys) + utstikk
        # Takfoten ligger utstikket lenger ut, så den senkes slik at taket treffer veggens ytterkant i z0
        senk = utstikk * tan if taktype != "flatt" else 0.0
        t_vert = tykkelse / max(math.cos(a), 0.2) if taktype != "flatt" else tykkelse

        flater = []  # liste med (topp-hjørner i lokal (x,y,z)) for hvert takplan
        if taktype == "flatt":
            try:
                from shapely.geometry import Polygon
                poly = Polygon(lok).buffer(utstikk, join_style=2)
                ring = list(poly.exterior.coords)[:-1]
            except Exception:
                ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            flater.append([(x, y, 0.0) for x, y in ring])
        elif taktype == "pult":
            h = lambda y: (y - y0) * tan
            flater.append([(x0, y0, h(y0)), (x1, y0, h(y0)), (x1, y1, h(y1)), (x0, y1, h(y1))])
        elif taktype == "saltak":
            ym = (y0 + y1) / 2
            hm = (ym - y0) * tan
            flater.append([(x0, y0, 0.0), (x1, y0, 0.0), (x1, ym, hm), (x0, ym, hm)])
            flater.append([(x0, ym, hm), (x1, ym, hm), (x1, y1, 0.0), (x0, y1, 0.0)])
        else:  # valm
            w, l = y1 - y0, x1 - x0
            d = min(w, l) / 2
            hm = d * tan
            ym, xm = (y0 + y1) / 2, (x0 + x1) / 2
            if l >= w:
                ra, rb = (x0 + d, ym, hm), (x1 - d, ym, hm)
                flater.append([(x0, y0, 0.0), (x1, y0, 0.0), rb, ra])
                flater.append([(x1, y0, 0.0), (x1, y1, 0.0), rb])
                flater.append([(x1, y1, 0.0), (x0, y1, 0.0), ra, rb])
                flater.append([(x0, y1, 0.0), (x0, y0, 0.0), ra])
            else:
                ra, rb = (xm, y0 + d, hm), (xm, y1 - d, hm)
                flater.append([(x0, y0, 0.0), (x1, y0, 0.0), ra])
                flater.append([(x1, y0, 0.0), (x1, y1, 0.0), rb, ra])
                flater.append([(x1, y1, 0.0), (x0, y1, 0.0), rb])
                flater.append([(x0, y1, 0.0), (x0, y0, 0.0), ra, rb])

        def solid_av(topp):
            """Lukket flate: toppen, bunnen (t_vert lavere) og kantene rundt."""
            n = len(topp)
            pts = [(x, y, z) for x, y, z in topp] + [(x, y, z - t_vert) for x, y, z in topp]
            faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
            for i in range(n):
                j = (i + 1) % n
                faces.append([i, n + i, n + j, j])
            return pts, faces

        def fn():
            P = self.tilp
            sb = self._sb()
            items = []
            for topp in flater:
                pts, faces = solid_av(topp)
                # orienter flatene utover: sjekk toppflatens normal
                p = np.array(pts)
                nrm = np.cross(p[faces[0][1]] - p[faces[0][0]], p[faces[0][2]] - p[faces[0][0]])
                if nrm[2] < 0:
                    faces = [f[::-1] for f in faces]
                items.append(sb.polygonal_face_set([(P(x), P(y), P(z)) for x, y, z in pts], faces))
            el = API("root.create_entity", self.f, ifc_class="IfcRoof", name="Tak")
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = {"flatt": "FLAT_ROOF", "pult": "SHED_ROOF", "saltak": "GABLE_ROOF", "valm": "HIP_ROOF"}[taktype]
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
            org = np.array([p0[0], p0[1], z0 - senk])
            self._plasser_si(el, self._ramme(org, ret))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, "Takstein", "tile", (0.45, 0.32, 0.30))
            self._pset(el, "ViddeArch_Tak", {"Taktype": taktype, "Vinkel": float(vinkel), "Tykkelse": float(tykkelse), "Utstikk": float(utstikk)})
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- trapp ----------
    def trapp(self, p1, p2, etasje_id, bredde=1.0, hoyde=None, maks_opptrinn=0.19):
        """Rett trapp fra p1 (nederst) mot p2 (øverst). Antall trinn regnes ut fra høyden."""
        e, kote, eh = self._etasje_info(etasje_id)
        H = float(hoyde or eh)
        L = math.dist(p1, p2)
        if L < 0.5:
            raise ValueError("Trappen er for kort")
        n = max(2, math.ceil(H / float(maks_opptrinn)))
        r = H / n
        g = L / (n - 1)

        def fn():
            P = self.tilp
            sb = self._sb()
            pts = [(0.0, 0.0)]
            for i in range(n - 1):
                pts += [(i * g, (i + 1) * r), ((i + 1) * g, (i + 1) * r)]
            # Siste opptrinn er kanten av dekket over, så profilen stopper på øverste inntrinn
            tykk = 0.18
            vinkel = math.atan2(H, L)
            dz = tykk / math.cos(vinkel)
            pts += [(L, (n - 1) * r - dz), (dz / math.tan(vinkel), 0.0)]
            # fjern like punkter etter hverandre
            ren = [pts[0]]
            for q in pts[1:]:
                if math.dist(q, ren[-1]) > 1e-6:
                    ren.append(q)
            profil = sb.profile(sb.polyline([(P(x), P(z)) for x, z in ren], closed=True))
            solid = sb.extrude(profil, magnitude=P(bredde), position_z_axis=(0.0, -1.0, 0.0), position_x_axis=(1.0, 0.0, 0.0))
            el = API("root.create_entity", self.f, ifc_class="IfcStair", name="Trapp")
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "STRAIGHT_RUN_STAIR"
            elif hasattr(el, "ShapeType"):
                el.ShapeType = "STRAIGHT_RUN_STAIR"
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [solid]))
            ret = np.array(p2, float) - np.array(p1, float)
            ret /= np.linalg.norm(ret)
            venstre = np.array([-ret[1], ret[0]])
            o = np.array(p1, float) + venstre * (bredde / 2)
            self._plasser_si(el, self._ramme((o[0], o[1], kote), ret))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, "Tre trapp", "wood", (0.80, 0.66, 0.46))
            self._pset(el, "Pset_StairCommon", {"NumberOfRiser": n, "NumberOfTreads": n - 1, "RiserHeight": P(r), "TreadLength": P(g)})
            return {"id": el.GlobalId, "trinn": n, "opptrinn": r, "inntrinn": g}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- rekkverk ----------
    def rekkverk(self, punkter, etasje_id, hoyde=1.0):
        e, kote, eh = self._etasje_info(etasje_id)
        if len(punkter) < 2:
            raise ValueError("Rekkverket trenger minst to punkter")

        def fn():
            P = self.tilp
            sb = self._sb()
            o = np.array(punkter[0], float)
            items = []
            H = float(hoyde)

            def stang(p, q, z, b, h):
                """Liggende stang fra p til q (lokale meter) med overkant i z."""
                d = np.array(q, float) - np.array(p, float)
                L = float(np.linalg.norm(d))
                if L < 1e-6:
                    return
                u = d / L
                prof = sb.profile(sb.rectangle(size=(P(b), P(h)), position=(-P(b) / 2, -P(h))))
                items.append(sb.extrude(prof, magnitude=P(L), position=(P(p[0]), P(p[1]), P(z)),
                                        position_z_axis=(float(u[0]), float(u[1]), 0.0), position_x_axis=(float(-u[1]), float(u[0]), 0.0)))

            def stolpe(p, b, h):
                prof = sb.profile(sb.rectangle(size=(P(b), P(b)), position=(P(p[0]) - P(b) / 2, P(p[1]) - P(b) / 2)))
                items.append(sb.extrude(prof, magnitude=P(h)))

            lok = [np.array(q, float) - o for q in punkter]
            for i in range(len(lok) - 1):
                p, q = lok[i], lok[i + 1]
                L = float(np.linalg.norm(q - p))
                stang(p, q, H, 0.05, 0.05)        # håndlist
                stang(p, q, 0.1, 0.04, 0.04)      # bunnlist
                antall = max(1, math.ceil(L / 1.2))
                for k in range(antall + 1):
                    stolpe(p + (q - p) * (k / antall), 0.05, H - 0.05)
                # spiler med maks 10 cm åpning (TEK17 § 12-17)
                sp = max(1, math.ceil(L / 0.12))
                for k in range(1, sp):
                    stolpe(p + (q - p) * (k / sp), 0.02, H - 0.05)
            rep = sb.get_representation(self.body, items)
            el = API("root.create_entity", self.f, ifc_class="IfcRailing", name="Rekkverk")
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "GUARDRAIL"
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            self._plasser_si(el, self._ramme((o[0], o[1], kote), (1, 0)))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, "Stål", "steel", (0.55, 0.58, 0.62))
            L = sum(float(np.linalg.norm(lok[i + 1] - lok[i])) for i in range(len(lok) - 1))
            self._pset(el, "ViddeArch_Rekkverk", {"Lengde": L, "Hoyde": H})
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- rom ----------
    def _veggomriss(self, etasje):
        """Fotavtrykket av alle vegger, søyler og andre bygningsdeler i etasjen (shapely), uten åpninger."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        s = ifcopenshell.geom.settings()
        s.set("use-world-coords", True)
        s.set("disable-opening-subtractions", True)
        biter = []
        for el in uel.get_decomposition(etasje):
            if not (el.is_a("IfcWall") or el.is_a("IfcColumn") or el.is_a("IfcCurtainWall")):
                continue
            try:
                g = ifcopenshell.geom.create_shape(s, el).geometry
                v = np.asarray(g.verts).reshape(-1, 3)
                f = np.asarray(g.faces).reshape(-1, 3)
                tris = []
                for a, b, c in f:
                    pa, pb, pc = v[a][:2], v[b][:2], v[c][:2]
                    if abs((pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])) > 1e-9:
                        tris.append(Polygon([pa, pb, pc]))
                if tris:
                    biter.append(unary_union(tris).buffer(0.002))
            except Exception:
                continue
        return unary_union(biter) if biter else None

    def finn_rom(self, punkt, etasje_id):
        """Finner omrisset av rommet rundt et punkt ut fra veggene (som «tryllestaven» for soner i ArchiCAD)."""
        from shapely.geometry import Point, box
        e = self.etasje(etasje_id)
        vegger = self._veggomriss(e)
        if vegger is None or vegger.is_empty:
            raise ValueError("Fant ingen vegger rundt punktet")
        minx, miny, maxx, maxy = vegger.bounds
        ramme = box(minx - 10, miny - 10, maxx + 10, maxy + 10)
        rest = ramme.difference(vegger)
        biter = list(rest.geoms) if hasattr(rest, "geoms") else [rest]
        p = Point(punkt)
        for b in biter:
            if b.contains(p):
                if b.bounds[0] <= minx - 9:  # utenfor bygget
                    raise ValueError("Punktet ligger ikke inne i et lukket rom")
                ring = list(b.buffer(-0.002, join_style=2).simplify(0.005).exterior.coords)[:-1]
                return [[float(x), float(y)] for x, y in ring]
        raise ValueError("Punktet ligger ikke inne i et lukket rom")

    def rom(self, punkter, etasje_id, navn="Rom", nummer=None, hoyde=None):
        from shapely.geometry import Polygon
        e, kote, eh = self._etasje_info(etasje_id)
        poly = Polygon(punkter)
        if not poly.is_valid or poly.area < 0.05:
            raise ValueError("Rommet har ugyldig omriss")
        H = float(hoyde or eh)
        if not nummer:
            nummer = str(len(self.alle("IfcSpace")) + 1).zfill(2)

        def fn():
            P = self.tilp
            sb = self._sb()
            ring = list(poly.exterior.coords)[:-1]
            if poly.exterior.is_ccw is False:
                ring = ring[::-1]
            o = ring[0]
            profil = sb.profile(sb.polyline([(P(x - o[0]), P(y - o[1])) for x, y in ring], closed=True))
            solid = sb.extrude(profil, magnitude=P(H))
            el = API("root.create_entity", self.f, ifc_class="IfcSpace", name=str(nummer))
            el.LongName = navn
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "INTERNAL"
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [solid]))
            self._plasser_si(el, self._ramme((o[0], o[1], kote), (1, 0)))
            API("aggregate.assign_object", self.f, relating_object=e, products=[el])
            areal = poly.area
            q = API("pset.add_qto", self.f, product=el, name="Qto_SpaceBaseQuantities")
            API("pset.edit_qto", self.f, qto=q, properties={"NetFloorArea": areal, "GrossFloorArea": areal, "Height": P(H), "NetPerimeter": P(poly.length)})
            return {"id": el.GlobalId, "areal": areal}, {el.GlobalId}
        return self.kjor(fn)

    def endre_rom(self, gid, navn=None, nummer=None):
        def fn():
            el = self.f.by_guid(gid)
            if navn is not None:
                el.LongName = navn
            if nummer is not None:
                el.Name = nummer
            return {"id": gid}, {gid}
        return self.kjor(fn)

    def rom_info(self, el):
        q = uel.get_pset(el, "Qto_SpaceBaseQuantities") or {}
        return {"rom": {"nummer": el.Name or "", "navn": getattr(el, "LongName", None) or "", "areal": q.get("NetFloorArea")}}

    # ---------- objekter ----------
    def objekt(self, navn, punkt, etasje_id, vinkel=0.0):
        if navn not in BIBLIOTEK:
            raise ValueError("Ukjent objekt")
        klasse, ptype, bokser, farge = BIBLIOTEK[navn]
        e, kote, eh = self._etasje_info(etasje_id)

        def fn():
            P = self.tilp
            sb = self._sb()
            items = []
            for x, y, z, b, d, h in bokser:
                prof = sb.profile(sb.rectangle(size=(P(b), P(d)), position=(P(x), P(y))))
                items.append(sb.extrude(prof, magnitude=P(h), position=(0.0, 0.0, P(z))))
            el = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
            if hasattr(el, "PredefinedType"):
                try:
                    el.PredefinedType = ptype
                except Exception:
                    pass
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
            v = math.radians(float(vinkel))
            self._plasser_si(el, self._ramme((punkt[0], punkt[1], kote), (math.cos(v), math.sin(v))))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, navn, "", farge)
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- rotasjon ----------
    def roter(self, ids, vinkel, senter):
        """Roterer elementer om et punkt i planet (grader mot klokka)."""
        v = math.radians(float(vinkel))
        c, s = math.cos(v), math.sin(v)
        R = np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)
        T = np.eye(4)
        T[0][3], T[1][3] = senter[0], senter[1]
        Ti = np.eye(4)
        Ti[0][3], Ti[1][3] = -senter[0], -senter[1]
        M = T @ R @ Ti

        def fn():
            import ifcopenshell.util.placement as upl
            berort = set()
            for gid in ids:
                el = self.f.by_guid(gid)
                if not getattr(el, "ObjectPlacement", None):
                    continue
                m = upl.get_local_placement(el.ObjectPlacement).copy()
                m[:3, 3] *= self.skala
                API("geometry.edit_object_placement", self.f, product=el, matrix=M @ m, is_si=True)
                berort.add(gid)
                for rel in getattr(el, "HasOpenings", []) or []:
                    for fr in rel.RelatedOpeningElement.HasFillings or []:
                        berort.add(fr.RelatedBuildingElement.GlobalId)
                if el.is_a("IfcWall"):
                    for rel in list(getattr(el, "ConnectedTo", []) or []) + list(getattr(el, "ConnectedFrom", []) or []):
                        n = rel.RelatedElement if rel.RelatingElement == el else rel.RelatingElement
                        berort.add(n.GlobalId)
            for gid in list(berort):
                w = self.f.by_guid(gid)
                if w.is_a("IfcWall"):
                    self._regenerer_vegg(w)
            return {"rotert": list(ids)}, berort
        return self.kjor(fn)

    def _kopi_med_form(self, el):
        """root.copy_class tar ikke alltid med formen: da kopieres representasjonen også."""
        ny = API("root.copy_class", self.f, product=el)
        if getattr(ny, "Representation", None) is None and getattr(el, "Representation", None) is not None:
            ny.Representation = uel.copy_deep(self.f, el.Representation, exclude=["IfcGeometricRepresentationContext"])
        return ny

    def kopier(self, ids, dx, dy):
        """Kopierer elementer og flytter kopiene. Dører og vinduer i en kopiert vegg følger ikke med ennå."""
        def fn():
            import ifcopenshell.util.placement as upl
            nye = set()
            for gid in ids:
                el = self.f.by_guid(gid)
                if el.is_a("IfcOpeningElement") or getattr(el, "FillsVoids", None):
                    continue
                ny = self._kopi_med_form(el)
                m = upl.get_local_placement(ny.ObjectPlacement).copy()
                m[:3, 3] *= self.skala
                m[0][3] += float(dx)
                m[1][3] += float(dy)
                API("geometry.edit_object_placement", self.f, product=ny, matrix=m, is_si=True)
                # copy_class tar ikke med åpninger: fjern eventuelle koblinger til andre vegger
                nye.add(ny.GlobalId)
            for gid in list(nye):
                w = self.f.by_guid(gid)
                if w.is_a("IfcWall"):
                    self._regenerer_vegg(w)
            return {"nye": list(nye)}, nye
        return self.kjor(fn)


class TakTilpasning:
    def _takplan(self, tak):
        """Undersidene av taket som plan (punkt, normal oppover) i verdenskoordinater (meter)."""
        s = ifcopenshell.geom.settings()
        s.set("use-world-coords", True)
        g = ifcopenshell.geom.create_shape(s, tak).geometry
        v = np.asarray(g.verts).reshape(-1, 3)
        f = np.asarray(g.faces).reshape(-1, 3)
        plan = {}
        for a, b, c in f:
            n = np.cross(v[b] - v[a], v[c] - v[a])
            L = np.linalg.norm(n)
            if L < 1e-9:
                continue
            n = n / L
            if n[2] > -0.2:  # bare flater som vender nedover (undersiden)
                continue
            d = float(n @ v[a])
            nokkel = (round(n[0], 3), round(n[1], 3), round(n[2], 3), round(d, 2))
            plan.setdefault(nokkel, (v[a].copy(), -n))
        return list(plan.values()), float(v[:, 2].max())

    def tilpass_til_tak(self, vegg_ids, tak_id):
        import ifcopenshell.util.placement as upl
        import ifcopenshell.util.representation as urep
        tak = self.f.by_guid(tak_id)
        if not vegg_ids:  # alle vegger i takets etasje
            beh = uel.get_container(tak)
            vegg_ids = [w.GlobalId for w in self.f.by_type("IfcWall") if uel.get_container(w) == beh]
        plan, topp = self._takplan(tak)
        if not plan:
            raise ValueError("Fant ingen underside på taket")

        def fn():
            berort = set()
            for gid in vegg_ids:
                w = self.f.by_guid(gid)
                if not w.is_a("IfcWall"):
                    continue
                body = urep.get_representation(w, "Model", "Body", "MODEL_VIEW")
                if not body or len(body.Items) != 1:
                    continue
                item = body.Items[0]
                base = item
                while base.is_a("IfcBooleanResult"):
                    base = base.FirstOperand
                if not base.is_a("IfcExtrudedAreaSolid"):
                    continue
                M = upl.get_local_placement(w.ObjectPlacement).copy()
                M[:3, 3] *= self.skala
                Mi = np.linalg.inv(M)
                bunn = M[2][3]
                base.Depth = self.tilp(topp - bunn + 0.05)
                for punkt, normal in plan:
                    lp = (Mi @ np.append(punkt, 1.0))[:3]
                    ln = Mi[:3, :3] @ normal
                    item = API("geometry.clip_solid", self.f, item=item, location=[float(x) for x in lp], normal=[float(x) for x in ln], element=w)  # SI
                body.Items = [item]
                body.RepresentationType = "Clipping"
                berort.add(gid)
                for rel in getattr(w, "HasOpenings", []) or []:
                    for fr in rel.RelatedOpeningElement.HasFillings or []:
                        berort.add(fr.RelatedBuildingElement.GlobalId)
            return {"tilpasset": list(berort)}, berort
        return self.kjor(fn)
