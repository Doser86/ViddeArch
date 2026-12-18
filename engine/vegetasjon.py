"""Trær, busker og hekker (vegetasjon) som landskapsobjekter: stamme og krone i 3D (løvtre, bjørk, bartre, frukttre,
busk, hekk), og symbol i plan (kronens omriss med stammen). Lagres som IfcGeographicElement med typenavn, høyde og
kronediameter, så situasjonsplanen og andre program kan lese dem."""
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

ARTER = {
    "lovtre": {"navn": "Løvtre", "hoyde": 8.0, "krone": 5.0, "stamme": 0.3, "form": "kule", "farge": (0.30, 0.52, 0.25)},
    "bjork": {"navn": "Bjørk", "hoyde": 10.0, "krone": 4.0, "stamme": 0.25, "form": "egg", "farge": (0.45, 0.62, 0.28), "stammefarge": (0.92, 0.9, 0.86)},
    "bartre": {"navn": "Gran", "hoyde": 12.0, "krone": 4.5, "stamme": 0.35, "form": "kjegle", "farge": (0.16, 0.36, 0.22)},
    "furu": {"navn": "Furu", "hoyde": 14.0, "krone": 5.0, "stamme": 0.35, "form": "paraply", "farge": (0.22, 0.40, 0.24)},
    "frukttre": {"navn": "Frukttre", "hoyde": 4.0, "krone": 3.5, "stamme": 0.18, "form": "kule", "farge": (0.36, 0.56, 0.26)},
    "busk": {"navn": "Busk", "hoyde": 1.2, "krone": 1.5, "stamme": 0.0, "form": "busk", "farge": (0.33, 0.52, 0.27)},
    "hekk": {"navn": "Hekk", "hoyde": 1.4, "krone": 0.7, "stamme": 0.0, "form": "hekk", "farge": (0.28, 0.48, 0.24)},
}


def _kule(c, rx, ry, rz, n=12, m=8, kutt_bunn=None):
    V, F = [], []
    for j in range(m + 1):
        th = math.pi * j / m
        for i in range(n):
            ph = 2 * math.pi * i / n
            V.append([c[0] + rx * math.sin(th) * math.cos(ph), c[1] + ry * math.sin(th) * math.sin(ph), c[2] + rz * math.cos(th)])
    for j in range(m):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            c2, d = (j + 1) * n + i, (j + 1) * n + (i + 1) % n
            F += [[a, c2, b], [b, c2, d]]
    return V, F


def _kjegle(c, r, z0, z1, n=12):
    V = [[c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), z0] for i in range(n)] + [[c[0], c[1], z1], [c[0], c[1], z0]]
    F = [[i, (i + 1) % n, n] for i in range(n)] + [[(i + 1) % n, i, n + 1] for i in range(n)]
    return V, F


def _sylinder(c, r, z0, z1, n=10):
    V = [[c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), z] for z in (z0, z1) for i in range(n)]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [[i, j, n + j], [i, n + j, n + i]]
    F += [[0, i + 1, i] for i in range(1, n - 1)] + [[n, n + i, n + i + 1] for i in range(1, n - 1)]
    return V, F


def _slaa_sammen(deler):
    V, F = [], []
    for v, f in deler:
        o = len(V)
        V += v
        F += [[a + o, b + o, c + o] for a, b, c in f]
    return V, F


class Vegetasjon:
    def terrenghoyde(self, x, y):
        """Høyden på terrenget i punktet (m), eller None utenfor terrenget."""
        z = self.terrenghoyder([(x, y)])[0]
        return None if z is None else float(z)

    def terrenghoyder(self, punkter):
        """Høyden på terrenget i mange punkter på én gang (m). Terrengets trekanter hentes én gang, så letes det
        med vektorisert regning – mye raskere enn å spørre geometrien for hvert punkt. None der terrenget ikke finnes."""
        t = self._terreng() if hasattr(self, "_terreng") else None
        P = np.asarray(punkter, float).reshape(-1, 2)
        ut = [None] * len(P)
        if t is None or not len(P):
            return ut
        # trekantene huskes til terrenget får ny form (ny representasjon), så mange oppslag etter hverandre går fort
        try:
            nokkel = tuple(r.id() for r in t.Representation.Representations) if t.Representation else ()
        except Exception:
            nokkel = None
        hurtig = getattr(self, "_terreng_hurtig", None)
        if hurtig is not None and nokkel is not None and hurtig[0] == (t.id(), nokkel):
            a, b, c, v0, v1, d00, d01, d11, den = hurtig[1]
        else:
            mh = self._mesh(t)
            if not mh:
                return ut
            V, F = mh
            tri = V[F]                                  # (n, 3, 3)
            a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
            n = np.cross(b - a, c - a)
            opp = n[:, 2] > 1e-9                        # bare flater som vender opp (overflaten)
            a, b, c = a[opp], b[opp], c[opp]
            if not len(a):
                return ut
            v0, v1 = (c - a)[:, :2], (b - a)[:, :2]
            d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1)
            den = d00 * d11 - d01 * d01
            den[np.abs(den) < 1e-15] = np.nan
            if nokkel is not None:
                self._terreng_hurtig = ((t.id(), nokkel), (a, b, c, v0, v1, d00, d01, d11, den))
        for i, (x, y) in enumerate(P):
            v2 = np.array([x, y]) - a[:, :2]
            d02 = (v0 * v2).sum(1); d12 = (v1 * v2).sum(1)
            u = (d11 * d02 - d01 * d12) / den
            v = (d00 * d12 - d01 * d02) / den
            inn = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
            if not inn.any():
                continue
            j = np.nonzero(inn)[0]
            z = a[j, 2] + u[j] * (c[j, 2] - a[j, 2]) + v[j] * (b[j, 2] - a[j, 2])
            ut[i] = float(np.nanmax(z))
        return ut

    def vegetasjonsarter(self):
        return {"arter": [{"id": k, **{x: v[x] for x in ("navn", "hoyde", "krone", "form")}} for k, v in ARTER.items()]}

    def vegetasjon(self, punkt, etasje_id, art="lovtre", hoyde=None, krone=None, lengde=None, retning=0.0):
        """Tre, busk eller hekk i punktet (på terrenget om det finnes). Hekk: lengde og retning (grader) langs hekken."""
        if art not in ARTER:
            raise ValueError("Ukjent type vegetasjon")
        a = ARTER[art]
        H = float(hoyde or a["hoyde"])
        K = float(krone or a["krone"])
        if not 0.2 <= H <= 60:
            raise ValueError("Høyden må være mellom 0,2 og 60 m")
        if not 0.2 <= K <= 40:
            raise ValueError("Kronediameteren må være mellom 0,2 og 40 m")
        e, kote, eh = self._etasje_info(etasje_id)
        x, y = float(punkt[0]), float(punkt[1])
        z = kote
        try:
            zt = self.terrenghoyde(x, y)
            if zt is not None:
                z = zt
        except Exception:
            pass
        r = K / 2
        stamme, krone_ = [], []
        f = a["form"]
        if f in ("kule", "egg", "kjegle", "paraply"):
            st = max(0.06, a["stamme"] * (H / a["hoyde"]) ** 0.5) / 2
            topp_stamme = {"kule": H * 0.45, "egg": H * 0.35, "kjegle": H * 0.15, "paraply": H * 0.6}[f]
            stamme.append(_sylinder((0, 0), st, 0, topp_stamme + 0.3))
        if f == "kule":
            krone_.append(_kule((0, 0, H - (H * 0.55) / 2), r, r, (H * 0.55) / 2 + 0.2))
        elif f == "egg":
            krone_.append(_kule((0, 0, H - (H * 0.68) / 2), r, r, (H * 0.68) / 2))
        elif f == "kjegle":
            krone_.append(_kjegle((0, 0), r, H * 0.12, H * 0.62))
            krone_.append(_kjegle((0, 0), r * 0.78, H * 0.38, H * 0.85))
            krone_.append(_kjegle((0, 0), r * 0.52, H * 0.62, H))
        elif f == "paraply":
            krone_.append(_kule((0, 0, H - H * 0.17), r, r, H * 0.17 + 0.2))
        elif f == "busk":
            krone_.append(_kule((0, 0, H / 2), r, r, H / 2))
        elif f == "hekk":
            L = float(lengde or 3.0)
            if L < 0.3:
                raise ValueError("Hekken er for kort")
            b = K / 2
            V = [[0, -b, 0], [L, -b, 0], [L, b, 0], [0, b, 0], [0, -b * 0.85, H], [L, -b * 0.85, H], [L, b * 0.85, H], [0, b * 0.85, H]]
            Fh = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]]
            krone_.append((V, Fh))

        def fn():
            el = API("root.create_entity", self.f, ifc_class="IfcGeographicElement", name=a["navn"])
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "USERDEFINED"
                el.ObjectType = "VEGETASJON"
            rep, farger = None, []
            for deler, farge in ((stamme, a.get("stammefarge", (0.42, 0.3, 0.2))), (krone_, a["farge"])):
                if not deler:
                    continue
                V, F = _slaa_sammen(deler)
                r_ = API("geometry.add_mesh_representation", self.f, context=self.body, vertices=[V], faces=[F])
                if rep is None:
                    rep = r_
                else:
                    rep.Items = tuple(rep.Items) + tuple(r_.Items)
                    self.f.remove(r_)
                farger.append(farge)
            for it, farge in zip(rep.Items, farger):
                try:
                    API("style.assign_item_style", self.f, item=it, style=self._overflatestil(f"Vegetasjon {farge}", farge, 0.0))
                except Exception:
                    pass
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            v = math.radians(float(retning or 0))
            M = np.array([[math.cos(v), -math.sin(v), 0, x], [math.sin(v), math.cos(v), 0, y], [0, 0, 1, z], [0, 0, 0, 1]], float)
            self._plasser_si(el, M)
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, "Vegetasjon", "plant", a["farge"])
            self._pset(el, "ViddeArch_Vegetasjon", {"Art": art, "Hoyde": H, "Krone": K, "Punkt": f"{x:.3f},{y:.3f}", "Retning": float(retning or 0.0),
                                                    **({"Lengde": float(lengde or 3.0)} if f == "hekk" else {})})
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    def _vegetasjon_plan(self, etasje=None):
        """Symbol i plan og situasjonsplan: kronens omriss (bølget for løvtrær, takket for bartrær) og stammen."""
        import ifcopenshell.util.placement as upl
        prim = []
        for el in self.f.by_type("IfcGeographicElement"):
            d = uel.get_pset(el, "ViddeArch_Vegetasjon")
            if not d:
                continue
            m = upl.get_local_placement(el.ObjectPlacement)
            cx, cy = m[0][3] * self.skala, m[1][3] * self.skala
            art = d.get("Art") or "lovtre"
            r = float(d.get("Krone") or 3) / 2
            if art == "hekk":
                L = float(d.get("Lengde") or 3)
                u = np.array([m[0][0], m[1][0]]); n_ = np.array([-u[1], u[0]]); c = np.array([cx, cy])
                hj = [c - n_ * r, c + u * L - n_ * r, c + u * L + n_ * r, c + n_ * r]
                prim.append({"t": "flate", "ytre": [tuple(q) for q in hj] + [tuple(hj[0])], "hull": [], "fyll": "#cfe3c4", "lag": "projeksjon", "el": el.GlobalId})
                continue
            N = 36
            pts = []
            for i in range(N + 1):
                v = 2 * math.pi * i / N
                rr = r * (1 + (0.06 * math.sin(v * 9) if art not in ("bartre",) else (0.1 if i % 2 else -0.05)))
                pts.append((cx + rr * math.cos(v), cy + rr * math.sin(v)))
            prim.append({"t": "flate", "ytre": pts, "hull": [], "fyll": "#d9ebcf" if art != "bartre" else "#c7dcc5", "lag": "projeksjon", "el": el.GlobalId})
            if art != "busk":
                prim.append({"t": "sirkel", "p": (cx, cy), "r": max(0.08, r * 0.06), "lag": "symbol", "el": el.GlobalId})
        return prim


FLATER = {
    "gress": ("Gress", "soil", (0.42, 0.60, 0.30)),
    "grus": ("Grus", "aggregate", (0.70, 0.66, 0.58)),
    "asfalt": ("Asfalt", "asphalt", (0.25, 0.26, 0.28)),
    "heller": ("Belegningsstein", "stone", (0.60, 0.56, 0.52)),
    "fjell": ("Fjell i dagen", "stone", (0.52, 0.52, 0.50)),
    "sand": ("Sand", "aggregate", (0.86, 0.80, 0.62)),
    "vann": ("Vann", "water", (0.30, 0.52, 0.72)),
    "plen_kunst": ("Kunstgress", "plastic", (0.30, 0.62, 0.30)),
}


class Terrengflater:
    def _terrengflate_mesh(self, pts, hoyde, kote):
        """Flaten som mesh: følger terrenget 20 mm over (eller ligger flatt i hoyde), 50 mm tykk."""
        from shapely.geometry import Polygon, Point, MultiPoint
        from shapely import delaunay_triangles
        poly = Polygon(pts)
        alle = [(x, y) for x, y in list(poly.exterior.coords)[:-1]]
        x0, y0, x1, y1 = poly.bounds
        steg = max(0.5, max(x1 - x0, y1 - y0) / 24)
        x = x0 + steg / 2
        while x < x1:
            y = y0 + steg / 2
            while y < y1:
                if poly.contains(Point(x, y)) and poly.exterior.distance(Point(x, y)) > steg * 0.3:
                    alle.append((x, y))
                y += steg
            x += steg
        hoyder = {}
        if hoyde is None:
            try:
                for (a_, b_), zt in zip(alle, self.terrenghoyder(alle)):
                    hoyder[(round(a_, 6), round(b_, 6))] = zt
            except Exception:
                pass

        def z(x, y):
            if hoyde is not None:
                return float(hoyde)
            zt = hoyder.get((round(x, 6), round(y, 6)))
            return (zt if zt is not None else kote) + 0.02
        tri = delaunay_triangles(MultiPoint(alle))
        idx = {(round(a, 6), round(b, 6)): i for i, (a, b) in enumerate(alle)}
        V = [[a, b, z(a, b)] for a, b in alle]
        F = []
        for t in getattr(tri, "geoms", []):
            if not poly.buffer(1e-6).contains(t.centroid):
                continue
            c = list(t.exterior.coords)[:3]
            ids = [idx.get((round(a, 6), round(b, 6))) for a, b in c]
            if None in ids:
                continue
            A, B, C = (np.array(V[i]) for i in ids)
            if np.cross(B - A, C - A)[2] < 0:
                ids = [ids[0], ids[2], ids[1]]
            F.append(ids)
        if not F:
            raise ValueError("Flaten ble for liten")
        n = len(V)
        V += [[a, b, c - 0.05] for a, b, c in V]
        F += [[f[0] + n, f[2] + n, f[1] + n] for f in list(F)]
        m_ = len(list(poly.exterior.coords)) - 1
        for i in range(m_):
            j = (i + 1) % m_
            F += [[i, i + n, j + n], [i, j + n, j]]
        return V, F, poly.area

    def terrengflate(self, punkter, etasje_id, art="gress", hoyde=None):
        """Overflate på terrenget (gress, grus, asfalt, heller, fjell, sand, vann): følger terrenget, 20 mm over det.
        hoyde (m) gir en flat flate i den høyden i stedet (f.eks. en terrasse eller et planert område)."""
        if art not in FLATER:
            raise ValueError("Ukjent type terrengflate")
        pts = self._sjekk_omriss(punkter, "Flaten", 0.05)
        e, kote, eh = self._etasje_info(etasje_id)
        V, F, areal = self._terrengflate_mesh(pts, hoyde, kote)
        navn, kat, farge = FLATER[art]

        def fn():
            el = API("root.create_entity", self.f, ifc_class="IfcGeographicElement", name=navn)
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "USERDEFINED"
                el.ObjectType = "TERRENGFLATE"
            rep = self._trimesh_rep(V, F)
            try:
                API("style.assign_item_style", self.f, item=rep.Items[0], style=self._overflatestil(navn, farge, 0.15 if art == "vann" else 0.0))
            except Exception:
                pass
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            self._plasser_si(el, np.eye(4))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, navn, kat, farge)
            self._pset(el, "ViddeArch_Terrengflate", {"Art": art, "Punkter": ";".join(f"{p[0]:.3f},{p[1]:.3f}" for p in pts), "Areal": float(areal),
                                                      "Planert": "" if hoyde is None else f"{float(hoyde):.3f}"})
            return {"id": el.GlobalId, "areal": round(areal, 2)}, {el.GlobalId}
        return self.kjor(fn)

    def _trimesh_rep(self, V, F):
        """Trekantnett som IfcTriangulatedFaceSet: hele nettet i to lister i stedet for én IFC-enhet per flate.
        Mye raskere å lage, lagre og angre for store nett som terreng (V i meter)."""
        k = 1.0 / self.skala
        pl = self.f.createIfcCartesianPointList3D([tuple(float(c) * k for c in v) for v in V])
        fs = self.f.createIfcTriangulatedFaceSet(pl, None, True, [tuple(int(i) + 1 for i in f) for f in F], None)
        return self.f.createIfcShapeRepresentation(self.body, "Body", "Tessellation", [fs])

    def _bytt_mesh(self, el, V, F, stil=None):
        rep = self._trimesh_rep(V, F)
        for r in list(el.Representation.Representations if el.Representation else []):
            if r.RepresentationIdentifier == "Body":
                API("geometry.unassign_representation", self.f, product=el, representation=r)
                API("geometry.remove_representation", self.f, representation=r)
        if stil is not None:
            try:
                API("style.assign_item_style", self.f, item=rep.Items[0], style=stil)
            except Exception:
                pass
        API("geometry.assign_representation", self.f, product=el, representation=rep)

    def legg_paa_terrenget(self):
        """Etter at terrenget er endret: flater som følger terrenget bygges på nytt, og trær og busker flyttes opp
        eller ned så de står på bakken. Planerte flater ligger i ro."""
        import ifcopenshell.util.placement as upl
        berort = set()
        for el in self.f.by_type("IfcGeographicElement"):
            d = uel.get_pset(el, "ViddeArch_Terrengflate")
            if d and not d.get("Planert"):
                try:
                    pts = [tuple(map(float, q.split(","))) for q in (d.get("Punkter") or "").split(";") if q]
                    beh = self._beholder(el)
                    kote = self._etasje_info(beh.GlobalId)[1] if beh is not None and beh.is_a("IfcBuildingStorey") else 0.0
                    V, F, _ = self._terrengflate_mesh(pts, None, kote)
                    navn, kat, farge = FLATER.get(d.get("Art"), FLATER["gress"])
                    self._bytt_mesh(el, V, F, self._overflatestil(navn, farge, 0.15 if d.get("Art") == "vann" else 0.0))
                    berort.add(el.GlobalId)
                except Exception:
                    pass
            v = uel.get_pset(el, "ViddeArch_Vegetasjon")
            if v:
                mh = self._mesh(el)
                if not mh:
                    continue
                vv = mh[0]
                c = vv[:, :2].mean(axis=0)
                zt = self.terrenghoyde(float(c[0]), float(c[1]))
                if zt is None:
                    continue
                dz = zt - float(vv[:, 2].min())
                if abs(dz) > 0.005:
                    m = upl.get_local_placement(el.ObjectPlacement).copy()
                    m[2][3] += dz / self.skala
                    API("geometry.edit_object_placement", self.f, product=el, matrix=m, is_si=False)
                    berort.add(el.GlobalId)
        return berort

    def endre_terrengflate(self, gid, art=None, planert=None, hoyde=None):
        """Bytter type (gress, grus …) og/eller høyde på en terrengflate. planert=False: følger terrenget igjen."""
        el = self.f.by_guid(gid)
        d = uel.get_pset(el, "ViddeArch_Terrengflate")
        if not d:
            raise ValueError("Delen er ikke en terrengflate")
        art = art or d.get("Art") or "gress"
        if art not in FLATER:
            raise ValueError("Ukjent type terrengflate")
        if planert is None:
            planert = bool(d.get("Planert"))
        h = None
        if planert:
            h = float(hoyde) if hoyde is not None else (float(d.get("Planert")) if d.get("Planert") else 0.0)
        pts = [tuple(map(float, q.split(","))) for q in (d.get("Punkter") or "").split(";") if q]
        beh = self._beholder(el)
        kote = self._etasje_info(beh.GlobalId)[1] if beh is not None and beh.is_a("IfcBuildingStorey") else 0.0
        V, F, areal = self._terrengflate_mesh(pts, h, kote)
        navn, kat, farge = FLATER[art]

        def fn():
            self._bytt_mesh(el, V, F, self._overflatestil(navn, farge, 0.15 if art == "vann" else 0.0))
            el.Name = navn
            try:
                API("material.unassign_material", self.f, products=[el])
            except Exception:
                pass
            self._sett_materiale(el, navn, kat, farge)
            self._pset(el, "ViddeArch_Terrengflate", {"Art": art, "Planert": "" if h is None else f"{h:.3f}", "Areal": float(areal)})
            return {"id": gid}, {gid}
        return self.kjor(fn)

    def endre_terrengflate_omriss(self, gid, punkter):
        el = self.f.by_guid(gid)
        d = uel.get_pset(el, "ViddeArch_Terrengflate") or {}
        pts = self._sjekk_omriss(punkter, "Flaten", 0.05)
        beh = self._beholder(el)
        kote = self._etasje_info(beh.GlobalId)[1] if beh is not None and beh.is_a("IfcBuildingStorey") else 0.0
        h = float(d["Planert"]) if d.get("Planert") else None
        V, F, areal = self._terrengflate_mesh(pts, h, kote)
        navn, kat, farge = FLATER.get(d.get("Art"), FLATER["gress"])

        def fn():
            self._bytt_mesh(el, V, F, self._overflatestil(navn, farge, 0.15 if d.get("Art") == "vann" else 0.0))
            self._pset(el, "ViddeArch_Terrengflate", {"Punkter": ";".join(f"{p[0]:.3f},{p[1]:.3f}" for p in pts), "Areal": float(areal)})
            return {"id": gid}, {gid}
        return self.kjor(fn)

    def endre_vegetasjon(self, gid, art=None, hoyde=None, krone=None):
        """Bytter art, høyde eller kronediameter på et tre, en busk eller en hekk (lages på nytt på samme sted)."""
        el = self.f.by_guid(gid)
        d = uel.get_pset(el, "ViddeArch_Vegetasjon")
        if not d:
            raise ValueError("Delen er ikke et tre, en busk eller en hekk")
        art = art or d.get("Art") or "lovtre"
        punkt = d.get("Punkt")
        if punkt:
            p = [float(x) for x in str(punkt).split(",")[:2]]
        else:
            mh = self._mesh(el)
            p = mh[0][:, :2].mean(axis=0).tolist() if mh else [0.0, 0.0]
        beh = self._beholder(el)

        def fn():
            _r, b1 = self.slett([gid])
            res, b2 = self.vegetasjon(p, beh.GlobalId, art, hoyde if hoyde else (None if art != d.get("Art") else d.get("Hoyde")),
                                      krone if krone else (None if art != d.get("Art") else d.get("Krone")),
                                      d.get("Lengde"), float(d.get("Retning") or 0.0))
            return res, set(b1) | set(b2)
        return self.kjor(fn)

    def terrengdata(self):
        el = self._terreng() if hasattr(self, "_terreng") else None
        if el is None:
            return {"finnes": False}
        d = uel.get_pset(el, "ViddeArch_Terreng") or {}
        pts = [list(map(float, p.split(","))) for p in (d.get("Punkter") or "").split(";") if p]
        om = [list(map(float, p.split(","))) for p in (d.get("Omriss") or "").split(";") if p]
        return {"finnes": True, "id": el.GlobalId, "punkter": pts, "omriss": om, "tykkelse": float(d.get("Tykkelse") or 1.0)}

    def sett_terrengpunkter(self, punkter, tykkelse=None):
        """Bytter alle høydepunktene (x, y, z i m) og bygger terrenget på nytt; flater, trær og busker følger med."""
        td = self.terrengdata()
        if not td["finnes"]:
            raise ValueError("Lag terrenget først (tegn omrisset med Terreng-verktøyet)")
        pts = []
        for p in punkter or []:
            x, y, zz = (float(p[0]), float(p[1]), float(p[2]))
            if not all(math.isfinite(q) for q in (x, y, zz)) or abs(zz) > 2000:
                raise ValueError("Et høydepunkt har en ugyldig verdi")
            pts.append((x, y, zz))

        def fn():
            res, b = self.terreng([tuple(q) for q in td["omriss"]], pts, float(tykkelse) if tykkelse else td["tykkelse"])
            b = set(b) | self.legg_paa_terrenget()
            return {**res, "antall": len(pts)}, b
        return self.kjor(fn)

    def _terrengflater_plan(self):
        prim = []
        for el in self.f.by_type("IfcGeographicElement"):
            d = uel.get_pset(el, "ViddeArch_Terrengflate")
            if not d:
                continue
            try:
                pts = [tuple(map(float, q.split(","))) for q in (d.get("Punkter") or "").split(";") if q]
            except ValueError:
                continue
            art = d.get("Art") or "gress"
            f = FLATER.get(art, FLATER["gress"])[2]
            hexf = "#%02x%02x%02x" % tuple(int(min(255, (c * 0.55 + 0.45) * 255)) for c in f)
            prim.append({"t": "flate", "ytre": pts + [pts[0]], "hull": [], "fyll": hexf, "lag": "projeksjon", "el": el.GlobalId})
        return prim
