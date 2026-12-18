# ViddeArch – sjiktvisning: vegger, dekker og tak med lagoppbygging tegnes med hvert sjikt for seg
# (fyll og skravur etter materialet), slik ArchiCAD gjør i detaljerte målestokker.
# Fungerer både i plan (vegger) og i snitt (vegger, dekker og tak), for alle IfcMaterialLayerSetUsage.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

# materialkategori -> (fyll, skravur): skravur = (art, vinkel, avstand i meter)
STIL = {
    "insulation": ("#fbf3d5", ("sikksakk", 0, 0)),
    "wood": ("#efe1c6", ("linjer", 45, 0.035)),
    "gypsum": ("#f3f3ef", None),
    "plaster": ("#f1ede4", ("prikker", 0, 0.03)),
    "concrete": ("#d6d6d6", ("linjer", 45, 0.08)),
    "masonry": ("#e6cfc0", ("linjer", 45, 0.03)),
    "aggregate": ("#e3e3df", ("prikker", 0, 0.04)),
    "ceramic": ("#eef0f6", ("linjer", 0, 0.02)),
    "membrane": ("#5b6278", None),
    "air": ("#ffffff", None),
    "steel": ("#c9ced8", ("linjer", 45, 0.015)),
    "glass": ("#e3f1f7", None),
    "soil": ("#e2d6c4", ("prikker", 0, 0.025)),
    "vegetation": ("#d9e6c4", ("gress", 0, 0.03)),
    "plastic": ("#3a3b40", None),
}
NAVN_KAT = [("isol", "insulation"), ("mineralull", "insulation"), ("eps", "insulation"), ("xps", "insulation"), ("glava", "insulation"),
            ("stender", "insulation"), ("tre", "wood"), ("kledning", "wood"), ("spon", "wood"), ("osb", "wood"), ("kryssfiner", "wood"),
            ("gips", "gypsum"), ("plate", "gypsum"), ("betong", "concrete"), ("påstøp", "concrete"), ("hulldekke", "concrete"),
            ("puss", "plaster"), ("mur", "masonry"), ("tegl", "masonry"), ("leca", "masonry"), ("lettklinker", "masonry"),
            ("torv", "vegetation"), ("sedum", "vegetation"), ("vekstmedium", "soil"), ("jord", "soil"), ("drensmatte", "plastic"), ("pukk", "aggregate"), ("grus", "aggregate"), ("flis", "ceramic"), ("stein", "ceramic"), ("sperre", "membrane"),
            ("membran", "membrane"), ("folie", "membrane"), ("papp", "membrane"), ("belegg", "membrane"), ("undertak", "membrane"),
            ("luft", "air"), ("lekt", "air"), ("stål", "steel"), ("steel", "steel"), ("glass", "glass"), ("concrete", "concrete"),
            ("insulation", "insulation"), ("wood", "wood"), ("timber", "wood"), ("gypsum", "gypsum"), ("brick", "masonry")]


def kategori(mat):
    if mat is None:
        return "concrete"
    k = (getattr(mat, "Category", None) or "").lower()
    if k in STIL:
        return k
    navn = (mat.Name or "").lower() + " " + k
    for nokkel, kat in NAVN_KAT:
        if nokkel in navn:
            return kat
    return "concrete"


class Sjikt:
    def _lag_bruk(self, el):
        """(retning i 3D, startavstand, fortegn, [(materiale, tykkelse)]) fra elementets lagbruk, i meter."""
        for rel in getattr(el, "HasAssociations", []) or []:
            if rel.is_a("IfcRelAssociatesMaterial") and rel.RelatingMaterial.is_a("IfcMaterialLayerSetUsage"):
                u = rel.RelatingMaterial
                lag = [(l.Material, self.tilm(l.LayerThickness or 0)) for l in u.ForLayerSet.MaterialLayers]
                if len(lag) < 1:
                    return None
                m = upl.get_local_placement(el.ObjectPlacement)
                akse = {"AXIS1": 0, "AXIS2": 1, "AXIS3": 2}.get(u.LayerSetDirection, 1)
                D = m[:3, akse] / np.linalg.norm(m[:3, akse])
                O = m[:3, 3] * self.skala
                s = 1.0 if (u.DirectionSense or "POSITIVE") == "POSITIVE" else -1.0
                return D * s, O, self.tilm(u.OffsetFromReferenceLine or 0) * s, lag
        return None

    def _kjerne_poly(self, el, poly, P3):
        """«Bare kjerne» (delvis visning av konstruksjon, som i ArchiCAD): kuttflaten avgrenset til sjiktene med høyest prioritet."""
        if getattr(self, "_konstruksjon", "hele") != "kjerne" or el is None:
            return poly
        lp, info = self._lag_med_prioritet(el), self._lag_bruk(el)
        if not lp or not info:
            return poly
        g = [info[2]]
        for _, t, _ in lp:
            g.append(g[-1] + t)
        pr = max(p for _, _, p in lp)
        kj = [k for k, (_, _, p) in enumerate(lp) if p == pr]
        if len(kj) == len(lp):
            return poly
        bue = uel.get_pset(el, "ViddeArch_Bue")
        if bue:
            return self._kjerne_bue(poly, bue, lp, kj, P3)
        x0, y0, x1, y1 = poly.bounds
        b = self._bånd(el, P3, g[kj[0]], g[kj[-1] + 1], math.hypot(x1 - x0, y1 - y0) + 1.0, np.array([(x0 + x1) / 2, (y0 + y1) / 2]))
        if b is None:
            return poly
        ny = poly.intersection(b[0])
        return ny if not ny.is_empty else poly

    def _kjerne_bue(self, poly, bue, lp, kj, P3):
        """Bare kjerne for buede vegger: ringen mellom kjernesjiktenes radier (bare i planen, der tegningen er modellens xy)."""
        from shapely.geometry import Point
        try:
            cx, cy = [float(v) for v in str(bue["Senter"]).split(",")]
        except (ValueError, KeyError):
            return poly
        p0, px, py = P3(np.array([0.0, 0.0])), P3(np.array([1.0, 0.0])), P3(np.array([0.0, 1.0]))
        if not (np.allclose(px - p0, [1, 0, 0], atol=1e-6) and np.allclose(py - p0, [0, 1, 0], atol=1e-6)):
            return poly
        c = (cx - p0[0], cy - p0[1])
        fra, til = float(bue.get("Fra") or 0), float(bue.get("Til") or 0)
        ccw = til > fra
        ring = [np.array(q) for gg in getattr(poly, "geoms", [poly]) if gg.geom_type == "Polygon" for q in gg.exterior.coords]
        if not ring:
            return poly
        rmin = Point(c).distance(poly)
        rmax = max(float(np.linalg.norm(q - np.array(c))) for q in ring)
        r_start, retn = (rmax, -1.0) if ccw else (rmin, 1.0)
        grenser = [r_start]
        for _, t, _ in lp:
            grenser.append(grenser[-1] + retn * t)
        ra, rb = sorted((grenser[kj[0]], grenser[kj[-1] + 1]))
        band = Point(c).buffer(rb, 256).difference(Point(c).buffer(max(ra, 1e-4), 256))
        ny = poly.intersection(band)
        return ny if not ny.is_empty else poly

    def _tak_plan(self, el):
        """Takets øvre flater som plan (enhetsnormal n, punkt O), funnet fra 3D-trekantene (de vendt oppover)."""
        mf = self._mesh(el) if hasattr(self, "_mesh") else None
        if mf is None:
            return []
        V, F = mf
        tri = V[F]
        kr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        A = np.linalg.norm(kr, axis=1)
        ok = A > 1e-9
        n = np.zeros_like(kr)
        n[ok] = kr[ok] / A[ok][:, None]
        grupper = {}
        for i in np.nonzero(ok & (n[:, 2] > 0.05))[0]:
            k = tuple(np.round(n[i], 2))
            g = grupper.setdefault(k, [np.zeros(3), 0.0, []])
            g[0] += n[i] * A[i]
            g[1] += A[i]
            g[2].append(i)
        plan = []
        for k, (ns, a, idx) in grupper.items():
            if a / 2 < 0.2:
                continue
            nn = ns / np.linalg.norm(ns)
            d = max(float(tri[i].mean(0) @ nn) for i in idx)
            plan.append((nn, nn * d))
        return plan

    def _sjikt_tak(self, el, poly, P3, gid):
        """Sjikt i snitt gjennom tak: hvert takplan får sine lag målt vinkelrett ned fra takflaten (følger mønet og helningen)."""
        from shapely.geometry import Polygon, LineString
        try:
            m = uel.get_material(el, should_inherit=True)
        except Exception:
            return None
        if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
            m = m.ForLayerSet
        if m is None or not m.is_a("IfcMaterialLayerSet") or not m.MaterialLayers:
            return None
        lag = [(l.Material, self.tilm(l.LayerThickness or 0)) for l in m.MaterialLayers]
        plan = self._tak_plan(el)
        if not plan or sum(t for _, t in lag) < 1e-4:
            return None
        q0, qx, qy = np.array([0.0, 0.0]), np.array([1.0, 0.0]), np.array([0.0, 1.0])
        p0 = P3(q0)
        ex, ey = P3(qx) - p0, P3(qy) - p0
        x0, y0, x1, y1 = poly.bounds
        R = math.hypot(x1 - x0, y1 - y0) + 1.0
        midt = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        # f_k(q) = a_k + g_k·q = avstand over takplan k (negativ inne i taket)
        lin = []
        for nn, O in plan:
            g = np.array([float(ex @ nn), float(ey @ nn)])
            if float(g @ g) < 1e-6:
                continue
            lin.append((float((p0 - O) @ nn), g))
        if not lin:
            return None

        def halv(a, g):
            """Stort polygon for {q: a + g·q >= 0}."""
            gg = float(g @ g)
            if gg < 1e-12:
                return Polygon([(x0 - R, y0 - R), (x1 + R, y0 - R), (x1 + R, y1 + R), (x0 - R, y1 + R)]) if a >= 0 else None
            gn = g / math.sqrt(gg)
            pr = np.array([-gn[1], gn[0]])
            b = -a * g / gg
            b = b + pr * float((midt - b) @ pr)
            return Polygon([tuple(b - pr * 3 * R), tuple(b + pr * 3 * R), tuple(b + pr * 3 * R + gn * 3 * R), tuple(b - pr * 3 * R + gn * 3 * R)])

        prim = []
        grenser = [0.0]
        for _, t in lag:
            grenser.append(grenser[-1] + t)
        for k, (ak, gk) in enumerate(lin):
            omr = poly
            for j, (aj, gj) in enumerate(lin):
                if j == k:
                    continue
                h = halv(ak - aj, gk - gj)
                omr = omr.intersection(h) if h is not None else omr.intersection(Polygon())
            if omr.is_empty or omr.area < 1e-8:
                continue
            gg = float(gk @ gk)
            gn = gk / math.sqrt(gg)
            pr = np.array([-gn[1], gn[0]])

            def linje(c, ak=ak, gk=gk, gg=gg, pr=pr):
                b = (-c - ak) * gk / gg  # f = -c (dybden c under takflaten)
                return b + pr * float((midt - b) @ pr)
            for i, (mat, t) in enumerate(lag):
                a, b = linje(grenser[i]), linje(grenser[i + 1])
                if i > 0 or t < 1e-4:
                    L = omr.intersection(LineString([tuple(a - pr * R), tuple(a + pr * R)]))
                    for s_ in getattr(L, "geoms", [L]):
                        if s_.geom_type == "LineString" and s_.length > 1e-4:
                            cc = list(s_.coords)
                            prim.append({"t": "linje", "a": cc[0], "b": cc[-1], "lag": "sjikt", "el": gid, **({"stiplet": True} if t < 1e-4 else {})})
                if t < 1e-4:
                    continue
                stripe = Polygon([tuple(a - pr * R), tuple(a + pr * R), tuple(b + pr * R), tuple(b - pr * R)])
                del_ = omr.intersection(stripe)
                kat = kategori(mat)
                fyll, sk = STIL.get(kat, STIL["concrete"])
                for gp in getattr(del_, "geoms", [del_]):
                    if gp.geom_type != "Polygon" or gp.area < 1e-8:
                        continue
                    prim.append({"t": "flate", "ytre": list(gp.exterior.coords), "hull": [list(h_.coords) for h_ in gp.interiors],
                                 "fyll": fyll, "lag": "sjikt", "strek0": True, "el": gid, "kat": kat})
                    eget = self.materialets_fylltype(mat) if hasattr(self, "materialets_fylltype") else None
                    if eget:
                        prim += self.fyll_linjer(gp, eget, el=gid)
                    elif sk:
                        prim += self._skravur_i(gp, sk, a, b, pr, gid)
        if not prim:
            return None
        for gp in getattr(poly, "geoms", [poly]):
            if gp.geom_type == "Polygon":
                prim.append({"t": "flate", "ytre": list(gp.exterior.coords), "hull": [list(h_.coords) for h_ in gp.interiors], "fyll": None, "lag": "kutt", "el": gid})
        return prim

    def _sjikt_prim(self, el, poly, P3, gid):
        """Deler kuttflaten poly (2D i tegningen) i sjikt. P3(q) gir 3D-punktet for et 2D-punkt i tegningen."""
        from shapely.geometry import Polygon
        if el is not None and el.is_a("IfcRoof"):
            return self._sjikt_tak(el, poly, P3, gid)
        info = self._lag_bruk(el)
        if info is None:
            return None
        poly = self._kjerne_poly(el, poly, P3)
        D, O, start, lag = info
        if sum(t for _, t in lag) < 1e-4:
            return None
        bue = uel.get_pset(el, "ViddeArch_Bue") if el is not None else None
        if bue and bue.get("Senter"):
            p0, px, py = P3(np.array([0.0, 0.0])), P3(np.array([1.0, 0.0])), P3(np.array([0.0, 1.0]))
            if np.allclose(px - p0, [1, 0, 0], atol=1e-6) and np.allclose(py - p0, [0, 1, 0], atol=1e-6):
                return self._sjikt_bue(el, poly, bue, lag, gid, p0)
        # f(q) = (P3(q) - O)·D er lineær i q: f(q) = f0 + g·q
        q0 = np.array([0.0, 0.0])
        f0 = float((P3(q0) - O) @ D)
        g = np.array([float((P3(np.array([1.0, 0.0])) - O) @ D) - f0, float((P3(np.array([0.0, 1.0])) - O) @ D) - f0])
        gg = float(g @ g)
        if gg < 1e-6:
            return None
        gn = g / math.sqrt(gg)
        perp = np.array([-gn[1], gn[0]])
        x0, y0, x1, y1 = poly.bounds
        R = math.hypot(x1 - x0, y1 - y0) + 1.0
        midt = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        # skyv basispunktene langs perp slik at stripene ligger rundt flaten
        def linje(c):
            b = (c - f0) * g / gg
            return b + perp * float((midt - b) @ perp)
        prim = []
        c = start
        grenser = [c]
        for mat, t in lag:
            grenser.append(grenser[-1] + t)
        flater = []
        for i, (mat, t) in enumerate(lag):
            a, b = linje(grenser[i]), linje(grenser[i + 1])
            if t < 1e-4:
                # sperresjikt uten tykkelse: bare en linje
                L = poly.intersection(__import__("shapely.geometry", fromlist=["LineString"]).LineString([tuple(a - perp * R), tuple(a + perp * R)]))
                for s_ in getattr(L, "geoms", [L]):
                    if s_.geom_type == "LineString" and s_.length > 1e-4:
                        cc = list(s_.coords)
                        prim.append({"t": "linje", "a": cc[0], "b": cc[-1], "lag": "sjikt", "stiplet": True, "el": gid})
                continue
            stripe = Polygon([tuple(a - perp * R), tuple(a + perp * R), tuple(b + perp * R), tuple(b - perp * R)])
            del_ = poly.intersection(stripe)
            kat = kategori(mat)
            fyll, sk = STIL.get(kat, STIL["concrete"])
            for gp in getattr(del_, "geoms", [del_]):
                if gp.geom_type != "Polygon" or gp.area < 1e-8:
                    continue
                prim.append({"t": "flate", "ytre": list(gp.exterior.coords), "hull": [list(h.coords) for h in gp.interiors],
                             "fyll": fyll, "lag": "sjikt", "strek0": True, "el": gid, "kat": kat})
                flater.append(gp)
                eget = self.materialets_fylltype(mat) if hasattr(self, "materialets_fylltype") else None
                if eget:
                    prim += self.fyll_linjer(gp, eget, el=gid)
                elif sk:
                    prim += self._skravur_i(gp, sk, a, b, perp, gid)
            # skillelinje mellom sjiktene
            if i > 0:
                from shapely.geometry import LineString
                L = poly.intersection(LineString([tuple(a - perp * R), tuple(a + perp * R)]))
                for s_ in getattr(L, "geoms", [L]):
                    if s_.geom_type == "LineString" and s_.length > 1e-4:
                        cc = list(s_.coords)
                        prim.append({"t": "linje", "a": cc[0], "b": cc[-1], "lag": "sjikt", "el": gid})
        # tykk omrisslinje rundt hele kuttet
        for gp in getattr(poly, "geoms", [poly]):
            if gp.geom_type == "Polygon":
                prim.append({"t": "flate", "ytre": list(gp.exterior.coords), "hull": [list(h.coords) for h in gp.interiors], "fyll": None, "lag": "kutt", "el": gid})
        return prim

    def _sjikt_bue(self, el, poly, bue, lag, gid, p0):
        """Sjikt i buet vegg (plan): ringsektorer rundt buens sentrum; skravuren følger buen bit for bit."""
        from shapely.geometry import Polygon, Point, LineString
        try:
            cx, cy = [float(v) for v in str(bue["Senter"]).split(",")]
        except (ValueError, KeyError):
            return None
        c = np.array([cx - p0[0], cy - p0[1]])
        fra, til = float(bue.get("Fra") or 0), float(bue.get("Til") or 0)
        ccw = til > fra
        ring = [np.array(q) for g in getattr(poly, "geoms", [poly]) if g.geom_type == "Polygon" for q in g.exterior.coords]
        if not ring:
            return None
        rmin = Point(tuple(c)).distance(poly)
        rmax = max(float(np.linalg.norm(q - c)) for q in ring)
        T = sum(t for _, t in lag)
        # første sjikt ligger mot referansesiden: buen mot klokka har veggen på venstre side (innover), ellers utover
        r_start, retn = (rmax, -1.0) if ccw else (rmin, 1.0)
        if abs((rmax - rmin) - T) > max(0.02, 0.1 * T):
            r_start = rmax if ccw else rmin  # snitt som ikke går gjennom hele tykkelsen: start likevel på ytterkanten
        a0, a1 = sorted((fra, til))
        a0, a1 = a0 - 0.05, a1 + 0.05
        n = max(8, int((a1 - a0) * (rmax + 0.1) / 0.05))
        vink = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
        def sektor(r_i, r_y, v0=a0, v1=a1, m=n):
            vv = [v0 + (v1 - v0) * i / m for i in range(m + 1)]
            ytre = [(c[0] + r_y * math.cos(v), c[1] + r_y * math.sin(v)) for v in vv]
            indre = [(c[0] + r_i * math.cos(v), c[1] + r_i * math.sin(v)) for v in reversed(vv)]
            return Polygon(ytre + indre)
        def bueline(rr):
            return LineString([(c[0] + rr * math.cos(v), c[1] + rr * math.sin(v)) for v in vink])
        prim = []
        grenser = [r_start]
        for _, t in lag:
            grenser.append(grenser[-1] + retn * t)
        for i, (mat, t) in enumerate(lag):
            ra, rb = grenser[i], grenser[i + 1]
            if t < 1e-4:
                L = poly.intersection(bueline(ra))
                for s_ in getattr(L, "geoms", [L]):
                    if s_.geom_type == "LineString" and s_.length > 1e-4:
                        cc = list(s_.coords)
                        for k in range(len(cc) - 1):
                            prim.append({"t": "linje", "a": cc[k], "b": cc[k + 1], "lag": "sjikt", "stiplet": True, "el": gid})
                continue
            ri, ry = min(ra, rb), max(ra, rb)
            del_ = poly.intersection(sektor(max(ri, 1e-4), ry))
            kat = kategori(mat)
            fyll, sk = STIL.get(kat, STIL["concrete"])
            for gp in getattr(del_, "geoms", [del_]):
                if gp.geom_type != "Polygon" or gp.area < 1e-8:
                    continue
                prim.append({"t": "flate", "ytre": list(gp.exterior.coords), "hull": [list(h.coords) for h in gp.interiors],
                             "fyll": fyll, "lag": "sjikt", "strek0": True, "el": gid, "kat": kat})
                eget = self.materialets_fylltype(mat) if hasattr(self, "materialets_fylltype") else None
                if eget:
                    prim += self.fyll_linjer(gp, eget, el=gid)
                elif sk:
                    # skravur bit for bit: hver bit behandles som et rett stykke med lokal retning
                    bit = max(0.15, 2.5 * t)
                    m = max(1, int((a1 - a0) * ry / bit))
                    for j in range(m):
                        v0, v1 = a0 + (a1 - a0) * j / m, a0 + (a1 - a0) * (j + 1) / m
                        stykke = gp.intersection(sektor(max(ri - 1e-6, 1e-4), ry + 1e-6, v0, v1, 2))
                        if stykke.is_empty or stykke.area < 1e-8:
                            continue
                        vm = (v0 + v1) / 2
                        rad = np.array([math.cos(vm), math.sin(vm)])
                        tang = np.array([-rad[1], rad[0]])
                        a = c + rad * ra
                        b = c + rad * rb
                        for sp in getattr(stykke, "geoms", [stykke]):
                            if sp.geom_type == "Polygon":
                                prim += self._skravur_i(sp, sk, a, b, tang, gid)
            if i > 0:
                L = poly.intersection(bueline(ra))
                for s_ in getattr(L, "geoms", [L]):
                    if s_.geom_type == "LineString" and s_.length > 1e-4:
                        cc = list(s_.coords)
                        for k in range(len(cc) - 1):
                            prim.append({"t": "linje", "a": cc[k], "b": cc[k + 1], "lag": "sjikt", "el": gid})
        for gp in getattr(poly, "geoms", [poly]):
            if gp.geom_type == "Polygon":
                prim.append({"t": "flate", "ytre": list(gp.exterior.coords), "hull": [list(h.coords) for h in gp.interiors], "fyll": None, "lag": "kutt", "el": gid})
        return prim

    @staticmethod
    def _skravur_i(gp, sk, a, b, perp, gid):
        """Skravur inne i ett sjikt: linjer, prikker eller isolasjonens sikksakk mellom sjiktgrensene."""
        from shapely.geometry import LineString, Point
        art, vinkel, avst = sk
        ut = []
        x0, y0, x1, y1 = gp.bounds
        R = math.hypot(x1 - x0, y1 - y0)
        if art == "sikksakk":
            # sikksakk fra den ene grensen til den andre, steg = halve sjikttykkelsen
            t = float(np.linalg.norm(b - a))
            if t < 0.004:
                return ut
            steg = max(t * 0.5, 0.008)
            sentrum = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
            s0 = -R
            pts = []
            k = 0
            while s0 <= R:
                base = (a if k % 2 == 0 else b)
                pts.append(base + perp * (float((sentrum - base) @ perp) + s0))
                s0 += steg
                k += 1
            L = LineString([tuple(p) for p in pts]).intersection(gp.buffer(1e-6))
            for s_ in getattr(L, "geoms", [L]):
                if s_.geom_type == "LineString" and s_.length > 1e-4:
                    cc = list(s_.coords)
                    for p, q in zip(cc, cc[1:]):
                        ut.append({"t": "linje", "a": p, "b": q, "lag": "skravur", "el": gid})
            return ut
        if art == "gress":
            # vegetasjon: små gresstuster (to korte streker i V) i et forskjøvet rutenett
            k = 0
            y = y0 + avst / 2
            h = avst * 0.35
            while y < y1 and k < 3000:
                x = x0 + (avst / 2 if int((y - y0) / avst) % 2 else 0)
                while x < x1 and k < 3000:
                    if gp.contains(Point(x, y)):
                        ut.append({"t": "linje", "a": (x, y), "b": (x - h * 0.5, y + h), "lag": "skravur", "el": gid})
                        ut.append({"t": "linje", "a": (x, y), "b": (x + h * 0.5, y + h), "lag": "skravur", "el": gid})
                        k += 1
                    x += avst
                y += avst
            return ut
        if art == "prikker":
            k = 0
            y = y0 + avst / 2
            while y < y1 and k < 4000:
                x = x0 + (avst / 2 if int((y - y0) / avst) % 2 else 0)
                while x < x1 and k < 4000:
                    if gp.contains(Point(x, y)):
                        ut.append({"t": "linje", "a": (x, y), "b": (x + avst * 0.08, y), "lag": "skravur", "el": gid})
                        k += 1
                    x += avst
                y += avst
            return ut
        v = math.radians(vinkel)
        u = np.array([math.cos(v), math.sin(v)])
        n = np.array([-u[1], u[0]])
        c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        k = -R
        while k <= R:
            o = c + n * k
            L = LineString([tuple(o - u * R), tuple(o + u * R)]).intersection(gp)
            for s_ in getattr(L, "geoms", [L]):
                if s_.geom_type == "LineString" and s_.length > 1e-4:
                    cc = list(s_.coords)
                    ut.append({"t": "linje", "a": cc[0], "b": cc[-1], "lag": "skravur", "el": gid})
            k += avst
        return ut


class SjiktSkjot:
    @staticmethod
    def _prioritet(mat, tykkelse, lag_obj=None):
        """Sjiktprioritet som i ArchiCAD: kjernen (stendere, isolasjon, betong, mur) går foran overflatene (gips, puss, flis, membran).
        IFC-feltet Priority på sjiktet brukes når det er satt."""
        pr = getattr(lag_obj, "Priority", None) if lag_obj is not None else None
        if pr is not None:
            return int(pr)
        kat = kategori(mat)
        if kat in ("gypsum", "plaster", "ceramic", "membrane", "air", "glass"):
            return 10
        if kat == "wood" and tykkelse < 0.03:
            return 20  # panel og kledning
        return 80

    def _lag_med_prioritet(self, el):
        for rel in getattr(el, "HasAssociations", []) or []:
            if rel.is_a("IfcRelAssociatesMaterial") and rel.RelatingMaterial.is_a("IfcMaterialLayerSetUsage"):
                return [(l.Material, self.tilm(l.LayerThickness or 0), self._prioritet(l.Material, self.tilm(l.LayerThickness or 0), l))
                        for l in rel.RelatingMaterial.ForLayerSet.MaterialLayers]
        return None

    def _bånd(self, el, P3, c0, c1, R, midt):
        """Stripen i tegningen der lagkoordinaten til veggen ligger mellom c0 og c1 (lagkoordinat = avstand langs lagretningen)."""
        from shapely.geometry import Polygon
        info = self._lag_bruk(el)
        if info is None:
            return None
        D, O, start, lag = info
        f0 = float((P3(np.array([0.0, 0.0])) - O) @ D)
        g = np.array([float((P3(np.array([1.0, 0.0])) - O) @ D) - f0, float((P3(np.array([0.0, 1.0])) - O) @ D) - f0])
        gg = float(g @ g)
        if gg < 1e-6:
            return None
        gn = g / math.sqrt(gg)
        perp = np.array([-gn[1], gn[0]])
        def linje(c):
            b = (c - f0) * g / gg
            return b + perp * float((midt - b) @ perp)
        a, b = linje(c0), linje(c1)
        return Polygon([tuple(a - perp * R), tuple(a + perp * R), tuple(b + perp * R), tuple(b - perp * R)]), (lambda q: f0 + float(g @ np.asarray(q, float)))

    def _t_skjoter(self, vegger):
        """T-skjøter (veggende mot veggens side): innerveggens kjerne føres gjennom overflatesjiktene på veggen den møter,
        så overflatene får et brudd der og kjernene møtes – som sjiktprioriteten i ArchiCAD. Gjelder tegningen; 3D er uendret."""
        from shapely.geometry import Polygon
        if len(vegger) < 2:
            return vegger
        idx = {gid: i for i, (_, _, _, gid) in enumerate(vegger)}
        polys = [list(v) for v in vegger]
        for i, (el, poly, P3, gid) in enumerate(vegger):
            for rel in getattr(el, "ConnectedTo", []) or []:
                if not rel.is_a("IfcRelConnectsPathElements"):
                    continue
                if rel.RelatingConnectionType not in ("ATSTART", "ATEND") or rel.RelatedConnectionType != "ATPATH":
                    continue
                annen = rel.RelatedElement
                j = idx.get(annen.GlobalId)
                if j is None or uel.get_pset(el, "ViddeArch_Bue") or uel.get_pset(annen, "ViddeArch_Bue"):
                    continue
                try:
                    self._gjennomfor_t(polys, i, j)
                except Exception:
                    continue  # tegningen faller tilbake til vanlig skjøt heller enn å feile
        return [tuple(v) for v in polys]

    def _gjennomfor_t(self, polys, i, j):
        inn_el, inn_poly, P3, _ = polys[i]
        ut_el, ut_poly, P3b, _ = polys[j]
        li, lu = self._lag_med_prioritet(inn_el), self._lag_med_prioritet(ut_el)
        bi, bu = self._lag_bruk(inn_el), self._lag_bruk(ut_el)
        if not li or not lu or not bi or not bu:
            return
        x0, y0, x1, y1 = inn_poly.union(ut_poly).bounds
        R = math.hypot(x1 - x0, y1 - y0) + 1.0
        midt = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        # kjernen i innerveggen: sammenhengende sjikt med høyeste prioritet
        gi = [bi[2]]
        for _, t, _ in li:
            gi.append(gi[-1] + t)
        kjerne_pr = max(p for _, _, p in li)
        kj = [k for k, (_, t, p) in enumerate(li) if p == kjerne_pr]
        c0, c1 = gi[kj[0]], gi[kj[-1] + 1]
        bånd_i = self._bånd(inn_el, P3, c0, c1, R, midt)
        if bånd_i is None:
            return
        # overflatesjiktene på ytterveggen mot siden der innerveggen står, med lavere prioritet enn kjernen
        gu = [bu[2]]
        for _, t, _ in lu:
            gu.append(gu[-1] + t)
        tmp = self._bånd(ut_el, P3, gu[0], gu[-1], R, midt)
        if tmp is None:
            return
        f_ut = tmp[1]
        c = inn_poly.centroid
        fc = f_ut((c.x, c.y))
        lav, hoy = min(gu[0], gu[-1]), max(gu[0], gu[-1])
        if lav - 1e-6 <= fc <= hoy + 1e-6:
            return  # innerveggen ligger ikke på den ene siden – ingen T-skjøt å gjennomføre
        fra_slutt = abs(fc - gu[-1]) < abs(fc - gu[0])
        rekke = list(range(len(lu)))[::-1] if fra_slutt else list(range(len(lu)))
        dyp = 0
        for k in rekke:
            if lu[k][2] >= kjerne_pr:
                break
            dyp += 1
        if dyp == 0:
            return
        if fra_slutt:
            d0, d1 = gu[len(lu) - dyp], gu[-1]
        else:
            d0, d1 = gu[0], gu[dyp]
        bånd_u = self._bånd(ut_el, P3, d0, d1, R, midt)
        if bånd_u is None:
            return
        para = bånd_i[0].intersection(bånd_u[0])
        if para.is_empty or para.area < 1e-8:
            return
        # bare der innerveggen faktisk møter ytterveggen (ikke langt borte langs stripen)
        if para.distance(inn_poly) > 0.02:
            return
        polys[i][1] = inn_poly.union(para).buffer(1e-7, join_style=2).buffer(-1e-7, join_style=2)
        polys[j][1] = ut_poly.difference(para)

    def _sjikt_vegger(self, vegger):
        """Vegger med lagoppbygging tegnes samlet: i hjørner går kledningen rundt og kjernene møtes (se veggskjot.py),
        og den tykke kuttlinjen trekkes rundt alle veggene samlet, så det ikke blir en strek tvers gjennom hjørnet.
        Returnerer None om en av veggene mangler lagbruk."""
        from shapely.ops import unary_union
        prim = []
        vegger = self._t_skjoter(vegger)
        vegger = self._l_hjorner_sjikt(vegger)
        vegger = [(el, self._kjerne_poly(el, poly, P3), P3, gid) for el, poly, P3, gid in vegger]
        for el, poly, P3, gid in vegger:
            sj = self._sjikt_prim(el, poly, P3, gid)
            if sj is None:
                return None
            prim += [p for p in sj if not (p.get("t") == "flate" and p.get("lag") == "kutt")]
        U = unary_union([p.buffer(1e-6, join_style=2) for _, p, _, _ in vegger]).buffer(-1e-6, join_style=2)
        for gp in getattr(U, "geoms", [U]):
            if gp.geom_type == "Polygon":
                prim.append({"t": "flate", "ytre": list(gp.exterior.coords), "hull": [list(h.coords) for h in gp.interiors], "fyll": None, "lag": "kutt",
                             "el": vegger[0][3]})
        return prim
