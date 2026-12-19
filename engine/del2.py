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

from bibliotek import BIBLIOTEK, KATEGORIER, KATEGORI_AV  # noqa: E402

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
        ko = getattr(self, "_mat_ko", None)
        if ko is not None and el.is_a("IfcMember"):
            # trevirke: samles og får egne, små materialkoblinger når handlingen er ferdig (én felles kobling med tusenvis av
            # deler gjør hver endring tung, fordi angreloggen tar vare på hele lista for hver stender)
            ko.setdefault(m.id(), []).append(el)
            return
        API("material.assign_material", self.f, products=[el], type="IfcMaterial", material=m)

    def _tom_mat_ko(self):
        ko = getattr(self, "_mat_ko", None)
        self._mat_ko = None
        if not ko:
            return
        import ifcopenshell.guid
        for mid, deler in ko.items():
            deler = [d for d in deler if d.id() and not d.is_a("IfcOpeningElement")]
            levende = []
            for d in deler:
                try:
                    self.f.by_id(d.id())
                    levende.append(d)
                except RuntimeError:
                    pass
            for i in range(0, len(levende), 200):
                self.f.createIfcRelAssociatesMaterial(ifcopenshell.guid.new(), None, None, None, levende[i:i + 200], self.f.by_id(mid))

    @staticmethod
    def _sjekk_omriss(punkter, hva="Flaten", minste=0.01):
        """Felles kontroll av et omriss før det bygges: nok ulike punkter, ingen kanter som krysser og et areal som gir mening.
        Gir en melding som sier hva som er galt, så tegneren kan rette det."""
        from shapely.geometry import Polygon
        rene = []
        for p in punkter or []:
            q = (float(p[0]), float(p[1]))
            if not rene or abs(q[0] - rene[-1][0]) > 1e-6 or abs(q[1] - rene[-1][1]) > 1e-6:
                rene.append(q)
        if len(rene) > 1 and abs(rene[0][0] - rene[-1][0]) < 1e-6 and abs(rene[0][1] - rene[-1][1]) < 1e-6:
            rene.pop()
        if len(rene) < 3:
            raise ValueError(f"{hva} trenger minst tre ulike hjørner")
        poly = Polygon(rene)
        if not poly.is_valid:
            raise ValueError(f"{hva} har kanter som krysser hverandre")
        if poly.area < minste:
            raise ValueError(f"{hva}: arealet er for lite")
        return rene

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
    def tak(self, punkter, etasje_id, taktype="saltak", vinkel=30.0, tykkelse=0.3, utstikk=0.5, fot=None, gavler=None, vinkler=None):
        """Tak over et omriss. Første kant er takfoten (gesimsen). fot = høyde over etasjen (standard: etasjehøyden).
        gavler: kantnumre (0 = første kant) som skal være gavl i et valmtak – da blir det saltak, halvvalm eller gavl der.
        vinkler: egen takvinkel per kant i et valmtak ({kantnummer: grader}, som ArchiCADs flerplanstak); takfoten er lik
        rundt, så brattere flater møter veggen høyere opp."""
        vinkler = {int(k): float(v) for k, v in (vinkler or {}).items() if v not in (None, "")}
        for k, v in vinkler.items():
            if not (5 <= v < 80):
                raise ValueError("Takvinkelen må være mellom 5 og 80 grader")
        if taktype not in TAKTYPER:
            raise ValueError("Ukjent taktype")
        punkter = self._sjekk_omriss(punkter, "Taket", 0.1)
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
        if taktype in ("saltak", "pult"):
            from shapely.geometry import Polygon as _Pg
            if abs(_Pg(lok).area - (max(xs) - min(xs)) * (max(ys) - min(ys))) > 0.01 * max(_Pg(lok).area, 1e-9):
                raise ValueError("Saltak og pulttak trenger et rektangulært omriss (første kant er takfoten). "
                                 "Bruk valmtak for L-, T- og U-former, eller tegn ett tak per rektangel.")
        # Takfoten ligger utstikket lenger ut, så den senkes slik at taket treffer veggens ytterkant i z0
        senk = utstikk * tan if taktype != "flatt" else 0.0
        t_vert0 = tykkelse / max(math.cos(a), 0.2) if taktype != "flatt" else tykkelse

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
        elif taktype == "valm":
            # valmtak over hele omrisset (også L, T, U og skrå former) med rett skjelett: én takflate per kant
            from shapely.geometry import Polygon
            from skjelett import valmtak_flater
            ring = list(Polygon(lok).buffer(utstikk, join_style=2).exterior.coords)[:-1]
            # kantene i den forskjøvne ringen svarer til omrissets kanter (samme retning, utstikket lenger ut)
            gv = set(int(i) % len(lok) for i in (gavler or []))
            ringgavl = []
            if gv:
                for j in range(len(ring)):
                    a, b = np.array(ring[j]), np.array(ring[(j + 1) % len(ring)])
                    rj = (b - a) / max(np.linalg.norm(b - a), 1e-12)
                    for i in gv:
                        c, d = np.array(lok[i]), np.array(lok[(i + 1) % len(lok)])
                        ri = (d - c) / max(np.linalg.norm(d - c), 1e-12)
                        avst = abs(float(ri[0] * (a - c)[1] - ri[1] * (a - c)[0]))
                        if abs(abs(float(np.dot(rj, ri))) - 1) < 1e-6 and abs(avst - utstikk) < 1e-3:
                            ringgavl.append(j)
            if len(ringgavl) >= len(ring) - 1:
                raise ValueError("Et valmtak må ha minst to kanter som ikke er gavl")
            tan_kant = tan
            if vinkler:
                # hver kant i ringen får vinkelen til omrisskanten den er forskjøvet fra
                tan_kant = []
                for j in range(len(ring)):
                    a, b = np.array(ring[j]), np.array(ring[(j + 1) % len(ring)])
                    rj = (b - a) / max(np.linalg.norm(b - a), 1e-12)
                    tv = tan
                    for i in range(len(lok)):
                        c, d = np.array(lok[i]), np.array(lok[(i + 1) % len(lok)])
                        ri = (d - c) / max(np.linalg.norm(d - c), 1e-12)
                        avst = abs(float(ri[0] * (a - c)[1] - ri[1] * (a - c)[0]))
                        if abs(abs(float(np.dot(rj, ri))) - 1) < 1e-6 and abs(avst - utstikk) < 1e-3 and i in vinkler:
                            tv = math.tan(math.radians(vinkler[i]))
                    tan_kant.append(tv)
            flater, _n, _b = valmtak_flater(ring, tan_kant, ringgavl)
        else:  # valm etter omskrevet rektangel (eldre filer)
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
            t_vert = t_vert0
            if vinkler and taktype == "valm" and n >= 3:
                # flatens egen helning (flerplanstak): loddrett tykkelse = tykkelse / cos(vinkel)
                q = np.array(topp, float)
                nn = np.cross(q[1] - q[0], q[2] - q[0])
                for i in range(2, n - 1):
                    if np.linalg.norm(nn) > 1e-9:
                        break
                    nn = np.cross(q[i] - q[0], q[i + 1] - q[0])
                if np.linalg.norm(nn) > 1e-9:
                    t_vert = tykkelse / max(abs(nn[2]) / np.linalg.norm(nn), 0.2)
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
            self._pset(el, "ViddeArch_Tak", {"Taktype": taktype, "Vinkel": float(vinkel), "Tykkelse": float(tykkelse), "Utstikk": float(utstikk),
                                              "Omriss": ";".join(f"{x:.4f},{y:.4f}" for x, y in punkter), "Fot": float(z0 - kote),
                                              "Gavler": ",".join(str(int(i)) for i in sorted(set(gavler or []))),
                                              "Vinkler": ",".join(f"{i}:{v:g}" for i, v in sorted(vinkler.items())) if taktype == "valm" else ""})
            berort = {el.GlobalId}
            # veggene under taket føres opp til undersiden av taket (gavler fylles, ingen vegg stikker gjennom taket)
            try:
                berort |= self._vegger_til_taket(el)
            except Exception:
                pass
            return {"id": el.GlobalId}, berort
        return self.kjor(fn)

    # ---------- trapp ----------
    def trapp(self, p1, p2, etasje_id, bredde=1.0, hoyde=None, maks_opptrinn=0.19):
        """Rett trapp fra p1 (nederst) mot p2 (øverst). Antall trinn regnes ut fra høyden."""
        if math.dist(p1, p2) < 0.5:
            raise ValueError("Trappen er for kort")
        return self.trapp_lop([p1, p2], etasje_id, bredde, hoyde, maks_opptrinn)

    # ---------- rekkverk ----------
    def rekkverk(self, punkter, etasje_id, hoyde=1.0, fylling="spiler", materiale="stål"):
        """Rekkverk langs punktene. fylling: spiler (maks 10 cm åpning), glass (glassfelt mellom stolpene) eller ingen
        (håndløper alene, f.eks. på vegg). materiale: stål eller tre."""
        e, kote, eh = self._etasje_info(etasje_id)
        if len(punkter) < 2:
            raise ValueError("Rekkverket trenger minst to punkter")
        if fylling not in ("spiler", "glass", "ingen", "stakitt"):
            raise ValueError("Ukjent fylling for rekkverket")
        tre = materiale == "tre"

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

            glass_items = []
            lok = [np.array(q, float) - o for q in punkter]
            sb_ = 0.07 if tre else 0.05   # stolpe og håndlist
            for i in range(len(lok) - 1):
                p, q = lok[i], lok[i + 1]
                L = float(np.linalg.norm(q - p))
                if fylling == "ingen":
                    stang(p, q, H, 0.045, 0.045)  # håndløper alene
                    continue
                if fylling == "stakitt":
                    # stakittgjerde: stolper 98 × 98 hver 1,8 m, to sløyfer og stående bord 22 × 70 med 50 mm mellomrom
                    ant = max(1, math.ceil(L / 1.8))
                    for k in range(ant + 1):
                        stolpe(p + (q - p) * (k / ant), 0.098, H)
                    stang(p, q, 0.25, 0.048, 0.048)
                    stang(p, q, H - 0.15, 0.048, 0.048)
                    u_ = (q - p) / (L or 1)
                    nrm_ = np.array([-u_[1], u_[0]])
                    nb = max(1, int(L / 0.12))
                    for k in range(nb):
                        c = p + u_ * (0.06 + k * 0.12) + nrm_ * 0.035
                        prof = sb.profile(sb.rectangle(size=(P(0.07), P(0.022)), position=(-P(0.035), -P(0.011))))
                        items.append(sb.extrude(prof, magnitude=P(H - 0.08), position=(P(c[0]), P(c[1]), P(0.05)),
                                                position_x_axis=(float(u_[0]), float(u_[1]), 0.0)))
                    continue
                stang(p, q, H, sb_ + 0.02 if tre else sb_, 0.05)        # håndlist
                antall = max(1, math.ceil(L / 1.2))
                for k in range(antall + 1):
                    stolpe(p + (q - p) * (k / antall), sb_, H - 0.05)
                if fylling == "spiler":
                    stang(p, q, 0.1, 0.04, 0.04)      # bunnlist
                    # spiler med maks 10 cm åpning (TEK17 § 12-17)
                    sp = max(1, math.ceil(L / 0.12))
                    for k in range(1, sp):
                        stolpe(p + (q - p) * (k / sp), 0.025 if tre else 0.02, H - 0.05)
                else:
                    # glassfelt mellom stolpene, 10 mm herdet/laminert glass, 50 mm over gulv
                    u = (q - p) / (L or 1)
                    for k in range(antall):
                        a_ = p + (q - p) * (k / antall) + u * (sb_ / 2 + 0.01)
                        b_ = p + (q - p) * ((k + 1) / antall) - u * (sb_ / 2 + 0.01)
                        Lf = float(np.linalg.norm(b_ - a_))
                        if Lf < 0.05:
                            continue
                        prof = sb.profile(sb.rectangle(size=(P(0.01), P(H - 0.13)), position=(-P(0.005), 0)))
                        it_ = sb.extrude(prof, magnitude=P(Lf), position=(P(a_[0]), P(a_[1]), P(0.05)),
                                         position_z_axis=(float(u[0]), float(u[1]), 0.0), position_x_axis=(float(-u[1]), float(u[0]), 0.0))
                        items.append(it_); glass_items.append(it_)
            rep = sb.get_representation(self.body, items)
            for it_ in glass_items:
                try:
                    API("style.assign_item_style", self.f, item=it_, style=self._overflatestil("Glass", (0.62, 0.76, 0.84), 0.6))
                except Exception:
                    pass
            el = API("root.create_entity", self.f, ifc_class="IfcRailing", name="Rekkverk")
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "GUARDRAIL"
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            self._plasser_si(el, self._ramme((o[0], o[1], kote), (1, 0)))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, *(("Tre (furu)", "wood", (0.86, 0.72, 0.52)) if tre else ("Stål", "steel", (0.55, 0.58, 0.62))))
            L = sum(float(np.linalg.norm(lok[i + 1] - lok[i])) for i in range(len(lok) - 1))
            self._pset(el, "ViddeArch_Rekkverk", {"Lengde": L, "Hoyde": H, "Fylling": fylling, "Materiale": materiale, "Punkter": ";".join(f"{float(x):.4f},{float(y):.4f}" for x, y in [tuple(q)[:2] for q in punkter])})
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
        try:
            grenser = [ls for _el, ls in self._sonegrenser(e)]
        except Exception:
            grenser = []
        if grenser:
            from shapely.ops import unary_union
            # sonegrensen deler rommet; den forlenges litt så den når inn i veggen den slutter mot
            biter_ = []
            for ls in grenser:
                c = [np.array(q) for q in ls.coords]
                da = (c[0] - c[1]) / max(np.linalg.norm(c[0] - c[1]), 1e-9)
                db = (c[-1] - c[-2]) / max(np.linalg.norm(c[-1] - c[-2]), 1e-9)
                c[0], c[-1] = c[0] + da * 0.05, c[-1] + db * 0.05
                from shapely.geometry import LineString
                biter_.append(LineString([tuple(q) for q in c]).buffer(0.0005, cap_style=2))
            vegger = unary_union([vegger] + biter_)
        minx, miny, maxx, maxy = vegger.bounds
        ramme = box(minx - 10, miny - 10, maxx + 10, maxy + 10)
        rest = ramme.difference(vegger)
        biter = list(rest.geoms) if hasattr(rest, "geoms") else [rest]
        p = Point(punkt)
        for b in biter:
            if b.contains(p):
                if b.bounds[0] <= minx - 9:  # utenfor bygget
                    raise ValueError("Punktet ligger ikke inne i et lukket rom")
                # veggomrisset er blåst opp 2 mm for å lukke skjøtene – gi rommet de 2 mm tilbake
                ring = list(b.buffer(0.002, join_style=2).simplify(0.005).exterior.coords)[:-1]
                return [[round(float(x), 3), round(float(y), 3)] for x, y in ring]
        raise ValueError("Punktet ligger ikke inne i et lukket rom")

    def tryllestav(self, punkt, etasje_id):
        """Tryllestaven (mellomrom + klikk): inne i et rom gir den rommets innerkant; på en vegg (eller rett utenfor)
        gir den ytterkanten av bygget veggen hører til – til dekker og tak over hele bygget."""
        from shapely.geometry import Point
        try:
            return {"punkter": self.finn_rom(punkt, etasje_id), "art": "rom"}
        except ValueError:
            pass
        e = self.etasje(etasje_id)
        vegger = self._veggomriss(e)
        if vegger is None or vegger.is_empty:
            raise ValueError("Fant ingen vegger rundt punktet. Tegn veggene først, eller klikk hjørnene selv.")
        p = Point(punkt)
        biter = list(getattr(vegger, "geoms", [vegger]))
        nest = min(biter, key=lambda b: b.distance(p))
        if nest.distance(p) > 0.6:
            raise ValueError("Klikk inne i et rom eller på en yttervegg for å bruke tryllestaven")
        # veggomrisset er litt oppblåst for å lukke skjøtene; trekk det inn igjen og rund av til hele millimeter
        ring = list(nest.buffer(-0.002, join_style=2).simplify(0.005).exterior.coords)[:-1]
        return {"punkter": [[round(float(x), 3), round(float(y), 3)] for x, y in ring], "art": "ytterkant"}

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
        si = self.sone_info(el) if hasattr(self, "sone_info") else {}
        return {"rom": {"nummer": el.Name or "", "navn": getattr(el, "LongName", None) or "", "areal": q.get("NetFloorArea"),
                        "kategori": si.get("kategori", ""), "kategoriNavn": si.get("kategoriNavn", ""), "farge": si.get("farge"),
                        "arealtype": si.get("arealtype", ""), "stempel": si.get("stempel", ["nummer", "navn", "areal"])}}

    # ---------- objekter ----------
    def objekt(self, navn, punkt, etasje_id, vinkel=0.0):
        from innredning import BIBLIOTEK_INNREDNING
        if navn in BIBLIOTEK_INNREDNING and hasattr(self, "innredning_fra_bibliotek"):
            return self.innredning_fra_bibliotek(navn, punkt, etasje_id, vinkel)  # ekte skap, toalett, dusj … med fronter og detaljer
        if navn not in BIBLIOTEK:
            raise ValueError("Ukjent objekt")
        klasse, ptype, bokser, farge = BIBLIOTEK[navn]
        e, kote, eh = self._etasje_info(etasje_id)

        def fn():
            P = self.tilp
            sb = self._sb()
            items = []
            for del_ in bokser:
                if del_[0] == "c":
                    _, cx, cy, z, r, h = del_
                    prof = sb.profile(sb.circle(radius=P(r)))
                    items.append(sb.extrude(prof, magnitude=P(h), position=(P(cx), P(cy), P(z))))
                else:
                    x, y, z, b, d, h = del_
                    prof = sb.profile(sb.rectangle(size=(P(b), P(d)), position=(P(x), P(y))))
                    items.append(sb.extrude(prof, magnitude=P(h), position=(0.0, 0.0, P(z))))
            try:
                el = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
            except Exception:
                # klassen finnes ikke i denne IFC-versjonen (f.eks. IFC2X3)
                el = API("root.create_entity", self.f, ifc_class="IfcFurnishingElement" if klasse == "IfcFurniture" else "IfcBuildingElementProxy", name=navn)
                el.ObjectType = navn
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
            self._pset(el, "ViddeArch_Objekt", {"Bibliotek": navn, "Kategori": KATEGORI_AV.get(navn, "")})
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
                if self._transformer_anno(el, lambda p: (M @ np.array([p[0], p[1], 0.0, 1.0]))[:2]):
                    berort.add(gid)
                    continue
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

    def _kopier_transform(self, el, T):
        """Kopierer ett element og legger kopien der matrisen T (4x4, meter) sier. Vegger tar med dører, vinduer og
        åpninger. Returnerer GlobalId for kopien (eller None)."""
        import ifcopenshell.util.placement as upl
        if el.is_a("IfcOpeningElement") or getattr(el, "FillsVoids", None):
            return None
        if self._anno_punkter(el) is not None:
            ny = API("root.copy_class", self.f, product=el)
            self._transformer_anno(ny, lambda p: tuple((T @ np.array([p[0], p[1], 0.0, 1.0]))[:2]))
            return ny.GlobalId

        def flytt_kopi(kilde):
            k = self._kopi_med_form(kilde)
            m = upl.get_local_placement(kilde.ObjectPlacement).copy()
            m[:3, 3] *= self.skala
            m = T @ m
            API("geometry.edit_object_placement", self.f, product=k, matrix=m, is_si=True)
            return k
        ny = flytt_kopi(el)
        for rel in list(getattr(el, "HasOpenings", []) or []):
            ap = rel.RelatedOpeningElement
            ap2 = flytt_kopi(ap)
            API("feature.add_feature", self.f, feature=ap2, element=ny)
            for fr in list(ap.HasFillings or []):
                f2 = flytt_kopi(fr.RelatedBuildingElement)
                API("feature.add_filling", self.f, opening=ap2, element=f2)
        return ny.GlobalId

    def kopier(self, ids, dx, dy):
        """Kopierer elementer og flytter kopiene. Dører, vinduer og åpninger i en vegg følger med."""
        T = np.eye(4)
        T[0][3], T[1][3] = float(dx), float(dy)

        def fn():
            nye = set()
            for gid in ids:
                g = self._kopier_transform(self.f.by_guid(gid), T)
                if g:
                    nye.add(g)
            for gid in list(nye):
                w = self.f.by_guid(gid)
                if w.is_a("IfcWall"):
                    self._regenerer_vegg(w)
            return {"nye": list(nye)}, nye
        return self.kjor(fn)

    def multipliser(self, ids, art="rekke", antall=3, dx=0.0, dy=0.0, vinkel=0.0, senter=None, fordel=False):
        """Lager flere kopier på én gang (som Multipliser i ArchiCAD): i rekke med fast avstand, fordelt over en
        strekning, eller rundt et senterpunkt (polar). Antall = antall nye kopier."""
        try:
            antall = int(antall)
        except (TypeError, ValueError):
            raise ValueError("Antall kopier må være et helt tall") from None
        if not 1 <= antall <= 500:
            raise ValueError("Antall kopier må være mellom 1 og 500")
        if not ids:
            raise ValueError("Velg det som skal kopieres først")
        if art not in ("rekke", "polar"):
            raise ValueError("Ukjent måte å multiplisere på – bruk rekke eller polar")
        dx, dy, vinkel = float(dx or 0), float(dy or 0), float(vinkel or 0)
        if art == "rekke":
            if math.hypot(dx, dy) < 1e-4:
                raise ValueError("Avstanden mellom kopiene kan ikke være null")
            if fordel:
                dx, dy = dx / antall, dy / antall
        else:
            if senter is None or len(senter) < 2:
                raise ValueError("Polar multiplisering trenger et senterpunkt")
            if abs(vinkel) < 1e-6:
                raise ValueError("Vinkelen mellom kopiene kan ikke være null")
            if fordel:
                # hel sirkel: originalen og kopiene fordeles likt, så siste kopi ikke havner oppå originalen
                vinkel = vinkel / (antall + 1) if abs(abs(vinkel) - 360) < 1e-6 else vinkel / antall

        def T_for(i):
            T = np.eye(4)
            if art == "rekke":
                T[0][3], T[1][3] = dx * i, dy * i
            else:
                v = math.radians(vinkel * i)
                c, s_ = math.cos(v), math.sin(v)
                cx, cy = float(senter[0]), float(senter[1])
                T[:2, :2] = [[c, -s_], [s_, c]]
                T[0][3] = cx - c * cx + s_ * cy
                T[1][3] = cy - s_ * cx - c * cy
            return T

        def fn():
            nye = []
            for i in range(1, antall + 1):
                T = T_for(i)
                for gid in ids:
                    g = self._kopier_transform(self.f.by_guid(gid), T)
                    if g:
                        nye.append(g)
            for gid in nye:
                w = self.f.by_guid(gid)
                if w.is_a("IfcWall"):
                    self._regenerer_vegg(w)
            return {"nye": nye}, set(nye)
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

    def _vegger_under_tak(self, tak):
        """Vegger i takets etasje (og etasjen under når taket står lavt) som ligger innenfor takets omriss."""
        from shapely.geometry import Polygon
        d = self.tak_data(tak) if hasattr(self, "tak_data") else None
        if not d:
            return []
        omr = Polygon(d["punkter"]).buffer(float(d.get("utstikk") or 0) + 0.05, join_style=2)
        beh = uel.get_container(tak)
        ut = []
        for w in self.f.by_type("IfcWall"):
            if uel.get_container(w) != beh:
                continue
            fot = self._vegg_fot(w) if hasattr(self, "_vegg_fot") else None
            if fot is not None and fot.area > 0 and fot.intersection(omr).area > 0.9 * fot.area:
                ut.append(w)
        return ut

    def _vegger_til_taket(self, tak):
        vegger = self._vegger_under_tak(tak)
        if not vegger:
            return set()
        res = self.tilpass_til_tak([w.GlobalId for w in vegger], tak.GlobalId)
        return set(res[1]) if isinstance(res, tuple) else set()

    def tilpass_til_tak(self, vegg_ids, tak_id):
        import ifcopenshell.util.placement as upl
        import ifcopenshell.util.representation as urep
        tak = self.f.by_guid(tak_id)
        if hasattr(self, "skall_data") and tak.is_a("IfcRoof") and self.skall_data(tak_id):
            return self.tilpass_til_skall(vegg_ids, tak_id)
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
                # start fra den rene veggen, så en tidligere tilpasning (annen takvinkel) ikke blir liggende igjen
                item = base
                for punkt, normal in plan:
                    lp = (Mi @ np.append(punkt, 1.0))[:3]
                    ln = Mi[:3, :3] @ normal
                    item = API("geometry.clip_solid", self.f, item=item, location=[float(x) for x in lp], normal=[float(x) for x in ln], element=w)  # SI
                body.Items = [item]
                body.RepresentationType = "Clipping"
                self._pset(w, "ViddeArch_TilpassTak", {"Tak": tak.GlobalId})
                berort.add(gid)
                for rel in getattr(w, "HasOpenings", []) or []:
                    for fr in rel.RelatedOpeningElement.HasFillings or []:
                        berort.add(fr.RelatedBuildingElement.GlobalId)
            return {"tilpasset": list(berort)}, berort
        return self.kjor(fn)
