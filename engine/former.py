# ViddeArch – flere former: buet vegg, rampe, himling, terreng med høydepunkter og polygonvegg.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run


def _sirkel3(a, b, c):
    """Senter og radius for sirkelen gjennom tre punkter."""
    ax, ay = a; bx, by = b; cx, cy = c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return None, None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return np.array([ux, uy]), math.hypot(ax - ux, ay - uy)



# Himlingssystemer: navn -> (gruppe, sjikt ovenfra og ned [(materiale, tykkelse m)])
HIMLINGER = {
    "Gips på stålprofiler (nedforet)": ("Nedforet", [("Stålprofiler CD 60×27 c/c 600", 0.027), ("Gips 12,5", 0.0125)]),
    "2 × gips på stålprofiler": ("Nedforet", [("Stålprofiler CD 60×27 c/c 600", 0.027), ("Gips 12,5", 0.0125), ("Gips 12,5", 0.0125)]),
    "Brannhimling 2 × 15 på stålprofiler": ("Nedforet", [("Stålprofiler CD 60×27 c/c 600", 0.027), ("Brannplate 15", 0.015), ("Brannplate 15", 0.015)]),
    "Systemhimling 600×600 akustikk": ("Systemhimling", [("T-profilsystem 24", 0.038), ("Akustikkplate 20", 0.020)]),
    "Gips på lekter": ("Lektet", [("Lekter 23×48 c/c 600 + luft", 0.023), ("Gips 12,5", 0.0125)]),
    "Trepanel på lekter": ("Lektet", [("Lekter 23×48 c/c 600 + luft", 0.023), ("Trepanel", 0.014)]),
    "Våtromshimling på lekter": ("Lektet", [("Lekter 23×48 c/c 600 + luft", 0.023), ("Våtromsplate", 0.012)]),
}

class Former:
    def _bue(self, p1, p2, p3, n=None):
        """Punkter langs buen fra p1 til p2 gjennom p3 (p3 et punkt på buen)."""
        c, r = _sirkel3(p1, p2, p3)
        if c is None:
            raise ValueError("Punktene ligger på en rett linje")
        a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
        a2 = math.atan2(p2[1] - c[1], p2[0] - c[0])
        a3 = math.atan2(p3[1] - c[1], p3[0] - c[0])
        # velg retningen som går gjennom p3
        d = (a2 - a1) % (2 * math.pi)
        d3 = (a3 - a1) % (2 * math.pi)
        if d3 > d:
            d = d - 2 * math.pi
        n = n or max(8, int(abs(d) * r / 0.15) + 1)
        return c, r, [a1 + d * i / n for i in range(n + 1)]

    def buet_vegg(self, p1, p2, p3, etasje_id, type_id=None, hoyde=None, ref="ute"):
        """Buet vegg gjennom tre punkter (start, slutt, punkt på buen). Lagene følger buen."""
        e, kote, eh = self._etasje_info(etasje_id)
        H = float(hoyde or eh)
        t = self.f.by_guid(type_id) if type_id else None
        lag = []
        if t is not None:
            m = uel.get_material(t)
            if m is not None and m.is_a("IfcMaterialLayerSet"):
                lag = [self.tilm(l.LayerThickness or 0) for l in m.MaterialLayers]
        T = sum(lag) or 0.2
        c, r, vinkler = self._bue(p1, p2, p3)
        off = {"ute": 0.0, "senter": -T / 2, "inne": -T}.get(ref, 0.0)
        # veggen ligger på venstre side av gangretningen langs buen
        retning = 1 if ((vinkler[-1] - vinkler[0]) > 0) else -1
        r0 = r - retning * off
        r1 = r0 - retning * T
        ytre = [(c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a)) for a in vinkler]
        indre = [(c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)) for a in reversed(vinkler)]

        def fn():
            P = self.tilp
            sb = self._sb()
            v = API("root.create_entity", self.f, ifc_class="IfcWall", name="Buet vegg", predefined_type="STANDARD")
            if t is not None:
                API("type.assign_type", self.f, related_objects=[v], relating_type=t)
            prof = sb.profile(sb.polyline([(P(x), P(y)) for x, y in ytre + indre], closed=True))
            body = sb.get_representation(self.body, [sb.extrude(prof, magnitude=P(H))])
            API("geometry.assign_representation", self.f, product=v, representation=body)
            self._plasser_si(v, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, kote], [0, 0, 0, 1]], float))
            API("spatial.assign_container", self.f, relating_structure=e, products=[v])
            self._pset(v, "Pset_WallCommon", {"IsExternal": ref == "ute"})
            self._pset(v, "ViddeArch_Bue", {"Senter": f"{c[0]:.4f},{c[1]:.4f}", "Radius": r, "Fra": vinkler[0], "Til": vinkler[-1], "Ref": ref})
            self._pset(v, "ViddeArch_Topp", {"TilEtasjenOver": hoyde is None})
            return {"id": v.GlobalId, "radius": r, "lengde": abs(vinkler[-1] - vinkler[0]) * r}, {v.GlobalId}
        return self.kjor(fn)

    def endre_bueradius(self, gid, radius):
        """Ny radius på en buet vegg: endepunktene står fast, buen blir flatere eller rundere (samme side som før)."""
        try:
            v = self.f.by_guid(gid)
        except RuntimeError:
            raise ValueError("Veggen finnes ikke lenger") from None
        b = uel.get_pset(v, "ViddeArch_Bue") or {}
        if not b.get("Senter") or not v.is_a("IfcWall"):
            raise ValueError("Radius kan bare endres på en buet vegg")
        R = float(radius)
        cx, cy = map(float, b["Senter"].split(","))
        r, a0, a1 = float(b["Radius"]), float(b["Fra"]), float(b["Til"])
        p1 = np.array([cx + r * math.cos(a0), cy + r * math.sin(a0)])
        p2 = np.array([cx + r * math.cos(a1), cy + r * math.sin(a1)])
        L = float(np.linalg.norm(p2 - p1))
        if R < L / 2 + 1e-4:
            raise ValueError(f"Radien må være minst halve avstanden mellom endene ({round(L / 2 * 1000)} mm)")
        am = (a0 + a1) / 2
        m_gml = np.array([cx + r * math.cos(am), cy + r * math.sin(am)])
        midt = (p1 + p2) / 2
        nrm = m_gml - midt
        if np.linalg.norm(nrm) < 1e-9:
            nrm = np.array([-(p2 - p1)[1], (p2 - p1)[0]])
        nrm /= np.linalg.norm(nrm)
        stor = abs(a1 - a0) > math.pi
        h = R + math.sqrt(R * R - (L / 2) ** 2) if stor else R - math.sqrt(R * R - (L / 2) ** 2)
        p3 = midt + nrm * h
        e = uel.get_container(v)
        t = uel.get_type(v)
        topp = (uel.get_pset(v, "ViddeArch_Topp") or {}).get("TilEtasjenOver")
        H = None if topp else self._vegg_hoyde(v)
        ref = b.get("Ref") or "ute"

        def fn():
            API("root.remove_product", self.f, product=v)
            res, berort = self.buet_vegg(list(p1), list(p2), list(p3), e.GlobalId, t.GlobalId if t else None, H, ref)
            return {**res, "erstattet": gid}, set(berort) | {gid}
        return self.kjor(fn)

    def rampe(self, p1, p2, etasje_id, bredde=1.2, hoyde=None, tykkelse=0.2, handloper=False):
        """Rampe fra p1 (nederst) til p2. Hoyde er hvor høyt den stiger (standard: til etasjen over).
        Gir stigningen tilbake, med varsel når den er brattere enn 1:12 (vanlig grense for universell utforming)."""
        e, kote, eh = self._etasje_info(etasje_id)
        H = float(hoyde if hoyde is not None else eh)
        p1, p2 = np.array(p1, float), np.array(p2, float)
        L = float(np.linalg.norm(p2 - p1))
        if L < 0.5:
            raise ValueError("Rampen er for kort")
        u = (p2 - p1) / L

        def fn():
            P = self.tilp
            sb = self._sb()
            prof = sb.profile(sb.polyline([(0.0, 0.0), (P(L), P(H)), (P(L), P(H - tykkelse)), (P(tykkelse / max(H / L, 1e-3)) if H > 0 else 0.0, 0.0)], closed=True))
            solid = sb.extrude(prof, magnitude=P(bredde), position_z_axis=(0.0, -1.0, 0.0), position_x_axis=(1.0, 0.0, 0.0))
            el = API("root.create_entity", self.f, ifc_class="IfcRamp", name="Rampe")
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "STRAIGHT_RUN_RAMP"
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [solid]))
            venstre = np.array([-u[1], u[0]])
            o = p1 + venstre * (bredde / 2)
            self._plasser_si(el, self._ramme((o[0], o[1], kote), u))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, "Betong", "concrete", (0.75, 0.75, 0.74))
            stig = H / L if L else 0
            self._pset(el, "Pset_RampCommon", {"RequiredSlope": math.atan(stig)})
            ber = {el.GlobalId}
            if handloper:
                ber |= self._rampe_handlopere(el, p1, p2, kote, H, bredde, e)
            return {"id": el.GlobalId, "stigning": stig, "forhold": f"1:{(1 / stig):.0f}" if stig > 0 else "flat", "for_bratt": stig > 1 / 12 + 1e-6}, ber
        return self.kjor(fn)

    def _rampe_handlopere(self, rampe, p1, p2, kote, H, bredde, e):
        """Håndløpere på begge sider av rampen i to høyder (900 og 700 mm over rampen, universell utforming), med stolper,
        og 300 mm forlengelse vannrett i begge ender."""
        P = self.tilp
        sb = self._sb()
        items = []
        L = float(np.linalg.norm(p2 - p1))
        u = (p2 - p1) / L
        n = np.array([-u[1], u[0]])

        def stang(a, b):
            a, b = np.array(a, float), np.array(b, float)
            d = b - a
            Ld = float(np.linalg.norm(d))
            w = d / Ld
            x_ = np.array([-w[1], w[0], 0.0])
            x_ /= max(np.linalg.norm(x_), 1e-9)
            prof = sb.profile(sb.circle(radius=P(0.02)))
            items.append(sb.extrude(prof, magnitude=P(Ld), position=tuple(P(float(c)) for c in a),
                                    position_z_axis=tuple(float(c) for c in w), position_x_axis=tuple(float(c) for c in x_)))

        def stolpe(xy, z0, z1):
            prof = sb.profile(sb.circle(center=(P(float(xy[0])), P(float(xy[1]))), radius=P(0.02)))
            items.append(sb.extrude(prof, magnitude=P(z1 - z0), position=(0.0, 0.0, P(z0))))
        for side in (1, -1):
            q = n * side * (bredde / 2 - 0.05)
            a2, b2 = p1 + q, p2 + q
            for h in (0.9, 0.7):
                ut0 = a2 - u * 0.3
                ut1 = b2 + u * 0.3
                stang((*ut0, kote + h), (*a2, kote + h))
                stang((*a2, kote + h), (*b2, kote + H + h))
                stang((*b2, kote + H + h), (*ut1, kote + H + h))
            ant = max(1, math.ceil(L / 1.5))
            for k in range(ant + 1):
                t_ = L * k / ant
                xy = a2 + u * t_
                zf = kote + H * t_ / L
                stolpe(xy, zf + 0.01, zf + 0.9 - 0.02)
        el = API("root.create_entity", self.f, ifc_class="IfcRailing", name="Håndløper rampe")
        el.PredefinedType = "HANDRAIL"
        API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
        API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
        API("spatial.assign_container", self.f, relating_structure=e, products=[el])
        self._sett_materiale(el, "Stål", "steel", (0.55, 0.58, 0.62))
        self._pset(el, "ViddeArch_Trapperekkverk", {"Rampe": rampe.GlobalId, "Hoyde": 0.9})
        return {el.GlobalId}

    def himlingssystemer(self):
        return {"systemer": [{"navn": k, "gruppe": v[0], "lag": [{"materiale": m, "tykkelse": t} for m, t in v[1]], "tykkelse": sum(t for _, t in v[1])}
                             for k, v in HIMLINGER.items()]}

    def _himlingstype(self, navn):
        for t in self.alle("IfcCoveringType"):
            if t.Name == navn:
                return t
        import materialer as _mb
        gruppe, lag = HIMLINGER[navn]
        t = self._lagtype("IfcCoveringType", navn, [(m, (_mb.oppslag(m) or {"k": ""})["k"], (_mb.oppslag(m) or {"f": (0.9, 0.9, 0.9)})["f"], tk) for m, tk in lag])
        t.PredefinedType = "CEILING"
        self._pset(t, "ViddeArch_Type", {"Gruppe": gruppe})
        return t

    def himling(self, punkter, etasje_id, hoyde=2.4, materiale="Gips på stålprofiler (nedforet)", nedheng=None):
        """Himling som sammensatt system (sjikt med egne bygningsmaterialer), underkant i gitt høyde over gulvet.
        nedheng = avstand fra underkant himling til konstruksjonen over (for hengere/kalkyle); tomt = opp til etasjen over."""
        e, kote, eh = self._etasje_info(etasje_id)
        if materiale not in HIMLINGER:
            materiale = "Gips på stålprofiler (nedforet)"
        T = sum(t for _, t in HIMLINGER[materiale][1])
        from shapely.geometry import Polygon
        punkter = self._sjekk_omriss(punkter, "Himlingen", 0.05)
        poly = Polygon(punkter)

        def fn():
            P = self.tilp
            sb = self._sb()
            prof = sb.profile(sb.polyline([(P(x), P(y)) for x, y in punkter], closed=True))
            t = self._himlingstype(materiale)
            el = API("root.create_entity", self.f, ifc_class="IfcCovering", name=materiale)
            el.PredefinedType = "CEILING"
            API("type.assign_type", self.f, related_objects=[el], relating_type=t)
            bruk = uel.get_material(el)
            if bruk is not None and bruk.is_a("IfcMaterialLayerSetUsage"):
                bruk.LayerSetDirection, bruk.DirectionSense, bruk.OffsetFromReferenceLine = "AXIS3", "NEGATIVE", P(T)
            for r in list(getattr(el.Representation, "Representations", None) or []):
                API("geometry.unassign_representation", self.f, product=el, representation=r)
                API("geometry.remove_representation", self.f, representation=r)
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [sb.extrude(prof, magnitude=P(T))]))
            self._plasser_si(el, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, kote + float(hoyde)], [0, 0, 0, 1]], float))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            heng = float(nedheng) if nedheng not in (None, "") else max(0.0, eh - float(hoyde) - T)
            self._pset(el, "ViddeArch_Himling", {"Hoyde": float(hoyde), "System": materiale, "Nedheng": heng})
            q = API("pset.add_qto", self.f, product=el, name="Qto_CoveringBaseQuantities")
            API("pset.edit_qto", self.f, qto=q, properties={"Width": P(T), "NetArea": poly.area / (self._enheter()[1]), "GrossArea": poly.area / (self._enheter()[1])})
            berort = {el.GlobalId}
            try:
                berort |= self._kutt_rundt_soyler(el)
            except Exception:
                pass
            return {"id": el.GlobalId}, berort
        return self.kjor(fn)

    # ---------- terreng ----------
    def _terreng(self):
        for el in self.f.by_type("IfcGeographicElement"):
            if (uel.get_predefined_type(el) or "") == "TERRAIN" or (el.Name or "").startswith("Terreng"):
                return el
        return None

    def terreng(self, omriss, punkter=None, tykkelse=1.0, rutenett=None):
        """Terreng (IfcGeographicElement TERRAIN) fra et omriss og høydepunkter [(x, y, z)].
        Overflaten trianguleres mellom punktene; uten punkter blir terrenget flatt i prosjektets terrenghøyde."""
        from shapely.geometry import Polygon, MultiPoint, Point
        from shapely import delaunay_triangles
        poly = Polygon(omriss)
        if not poly.is_valid or poly.area < 1:
            raise ValueError("Terrengomrisset må være større")
        try:
            z0 = float(self.prosjektinfo().get("terreng") or 0.0)
        except Exception:
            z0 = 0.0
        pts = [tuple(p) for p in (punkter or [])]
        # hjørnene får høyden til nærmeste høydepunkt (eller terrenghøyden)
        def hoyde(x, y):
            if not pts:
                return z0
            w = [(1 / max(math.hypot(x - a, y - b), 0.05) ** 2, c) for a, b, c in pts]
            return sum(a * c for a, c in w) / sum(a for a, _ in w)
        alle = [(x, y, hoyde(x, y)) for x, y in list(poly.exterior.coords)[:-1]] + [p for p in pts if poly.buffer(1e-6).contains(Point(p[0], p[1]))]
        # tetter rutenett inni gir jevnere terreng; innmålte punkter (rutenett=False) trianguleres som de er
        if rutenett is None:
            gml = self._terreng()
            rutenett = str((uel.get_pset(gml, "ViddeArch_Terreng") or {}).get("Rutenett", "1")) != "0" if gml is not None else True
        x0, y0, x1, y1 = poly.bounds
        steg = max(2.0, max(x1 - x0, y1 - y0) / 20)
        x = x0 + steg / 2
        while rutenett and x < x1:
            y = y0 + steg / 2
            while y < y1:
                if poly.contains(Point(x, y)) and all(math.hypot(x - a, y - b) > steg * 0.4 for a, b, _ in alle):
                    alle.append((x, y, hoyde(x, y)))
                y += steg
            x += steg
        # byggegrop: punkter langs bunnen og skråningene, og terrenget senkes ned til gropen der den ligger lavere
        if hasattr(self, "_byggegrop_juster"):
            alle = self._byggegrop_juster(alle, hoyde, poly)
        tri = delaunay_triangles(MultiPoint([(a, b) for a, b, _ in alle]))
        indeks = {(round(a, 6), round(b, 6)): i for i, (a, b, _) in enumerate(alle)}
        topp = []
        for t in getattr(tri, "geoms", []):
            if not poly.buffer(1e-6).contains(t.centroid):
                continue
            c = list(t.exterior.coords)[:3]
            ids = [indeks.get((round(a, 6), round(b, 6))) for a, b in c]
            if None in ids:
                continue
            a, b, d = (np.array(alle[i]) for i in ids)
            if np.cross(b - a, d - a)[2] < 0:
                ids = [ids[0], ids[2], ids[1]]
            topp.append(ids)
        n = len(alle)
        zb = min(p[2] for p in alle) - float(tykkelse)
        V = [list(p) for p in alle] + [[p[0], p[1], zb] for p in alle]
        F = [list(f) for f in topp] + [[f[0] + n, f[2] + n, f[1] + n] for f in topp]
        # sidekanter langs omrisset
        kant = list(range(len(list(poly.exterior.coords)) - 1))
        for i in kant:
            j = (i + 1) % len(kant)
            F += [[i, i + n, j + n], [i, j + n, j]]

        def fn():
            gml = self._terreng()
            if gml is not None:
                # samme terreng beholdes (samme GlobalId), bare formen byttes – valg, lag og egenskaper blir stående
                rep = self._trimesh_rep(V, F)
                for r in list(gml.Representation.Representations if gml.Representation else []):
                    if r.RepresentationIdentifier == "Body":
                        API("geometry.unassign_representation", self.f, product=gml, representation=r)
                        API("geometry.remove_representation", self.f, representation=r)
                API("geometry.assign_representation", self.f, product=gml, representation=rep)
                self._pset(gml, "ViddeArch_Terreng", {"Omriss": ";".join(f"{x:.3f},{y:.3f}" for x, y in omriss),
                                                       "Punkter": ";".join(f"{a:.3f},{b:.3f},{c:.3f}" for a, b, c in pts), "Tykkelse": float(tykkelse), "Rutenett": "1" if rutenett else "0"})
                return {"id": gml.GlobalId, "trekanter": len(topp)}, {gml.GlobalId}
            el = API("root.create_entity", self.f, ifc_class="IfcGeographicElement", name="Terreng")
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "TERRAIN"
            rep = self._trimesh_rep(V, F)
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            site = self.f.by_type("IfcSite")
            if not site:
                API("spatial.assign_container", self.f, relating_structure=self.etasje(self.etasjer()[0]["id"]), products=[el])
            else:
                try:
                    API("aggregate.assign_object", self.f, relating_object=site[0], products=[el])
                except Exception:
                    API("spatial.assign_container", self.f, relating_structure=self.etasje(self.etasjer()[0]["id"]), products=[el])
            self._sett_materiale(el, "Terreng gress", "soil", (0.42, 0.55, 0.32))
            self._pset(el, "ViddeArch_Terreng", {"Omriss": ";".join(f"{x:.3f},{y:.3f}" for x, y in omriss),
                                                  "Punkter": ";".join(f"{a:.3f},{b:.3f},{c:.3f}" for a, b, c in pts), "Tykkelse": float(tykkelse), "Rutenett": "1" if rutenett else "0"})
            return {"id": el.GlobalId, "trekanter": len(topp)}, {el.GlobalId}
        return self.kjor(fn)

    def terrengpunkt(self, x, y, z):
        """Legger til (eller flytter) et høydepunkt og bygger terrenget på nytt."""
        el = self._terreng()
        if el is None:
            raise ValueError("Lag terrenget først (tegn omrisset med Terreng-verktøyet)")
        d = uel.get_pset(el, "ViddeArch_Terreng") or {}
        omriss = [tuple(map(float, p.split(","))) for p in (d.get("Omriss") or "").split(";") if p]
        pts = [tuple(map(float, p.split(","))) for p in (d.get("Punkter") or "").split(";") if p]
        pts = [p for p in pts if math.hypot(p[0] - x, p[1] - y) > 0.3] + [(float(x), float(y), float(z))]

        def fn():
            res, b = self.terreng(omriss, pts, float(d.get("Tykkelse") or 1.0))
            if hasattr(self, "legg_paa_terrenget"):
                b = set(b) | self.legg_paa_terrenget()   # flater, trær og busker følger terrenget
            return res, b
        return self.kjor(fn)
