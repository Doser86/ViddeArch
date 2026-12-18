# ViddeArch – tegneverktøy: 2D-linjer og buer, akser, kotemål, nordpil, speiling, flerkopi og
# forleng/kutt vegg mot vegg. Alle mål i meter. Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run


def _sirkel3(a, b, c):
    """Senter og radius gjennom tre punkter, eller None når de ligger på linje."""
    ax, ay = a; bx, by = b; cx, cy = c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return (ux, uy), math.hypot(ax - ux, ay - uy)


def bue_punkter(a, b, c, n=32):
    """Punkter langs buen fra a gjennom b til c."""
    s = _sirkel3(a, b, c)
    if s is None:
        return [a, c]
    (ux, uy), r = s
    va, vb, vc = (math.atan2(p[1] - uy, p[0] - ux) for p in (a, b, c))
    # retning: gå fra a til c slik at b ligger på veien
    def mellom(x, y, z):
        return (y - x) % (2 * math.pi) <= (z - x) % (2 * math.pi)
    if mellom(va, vb, vc):
        span = (vc - va) % (2 * math.pi)
    else:
        span = -((va - vc) % (2 * math.pi))
    return [(ux + r * math.cos(va + span * i / n), uy + r * math.sin(va + span * i / n)) for i in range(n + 1)]


def spline_punkter(pts, steg=12):
    """Glatt kurve gjennom alle punktene (Catmull-Rom, sentripetal), som korte linjestykker."""
    P = [np.array(p[:2], float) for p in pts]
    if len(P) < 3:
        return [tuple(p) for p in P]
    P = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    ut = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-9) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-9) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-9) ** 0.5
        for k in range(steg + (1 if i == len(P) - 3 else 0)):
            t = t1 + (t2 - t1) * k / steg
            A1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            A2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            A3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
            B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
            C = (t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2
            ut.append((float(C[0]), float(C[1])))
    return ut


class Tegneverktoy:
    # ---------- 2D-tegning (lagres som IfcAnnotation, som mål og tekst) ----------
    def _anno_prim(self, art, pts, d):
        """Plansymboler for 2D-linjer, buer, akser, kotemål og nordpil."""
        prim = []
        ls = {"linjetype": d.get("Linjetype") or None, "w": float(d["Tykkelse"]) if d.get("Tykkelse") not in (None, "") else None}
        ls = {k: v for k, v in ls.items() if v is not None}
        if art == "linje" and len(pts) >= 2:
            for a, b in zip(pts, pts[1:]):
                prim.append({"t": "linje", "a": a[:2], "b": b[:2], "lag": "symbol", "stiplet": bool(d.get("Stiplet")), **ls})
        elif art == "sirkel" and len(pts) == 2:
            c = np.array(pts[0][:2], float)
            prim.append({"t": "sirkel", "p": tuple(c), "r": float(np.linalg.norm(np.array(pts[1][:2], float) - c)), "lag": "symbol", "stiplet": bool(d.get("Stiplet")), **ls})
        elif art == "spline" and len(pts) >= 2:
            q = spline_punkter(pts)
            for a, b in zip(q, q[1:]):
                prim.append({"t": "linje", "a": a, "b": b, "lag": "symbol", "stiplet": bool(d.get("Stiplet")), **ls})
        elif art == "vinkel" and len(pts) == 3:
            # vinkelmål: toppunkt, første arm, andre arm. Buen tegnes i 60 % av korteste arm
            c, a1, a2 = (np.array(p[:2]) for p in pts)
            r = 0.6 * min(np.linalg.norm(a1 - c), np.linalg.norm(a2 - c))
            v1, v2 = math.atan2(*(a1 - c)[::-1]), math.atan2(*(a2 - c)[::-1])
            dv = (v2 - v1 + math.pi) % (2 * math.pi) - math.pi
            for p_ in (a1, a2):
                prim.append({"t": "linje", "a": tuple(c), "b": tuple(p_), "lag": "maal"})
            bp = [tuple(c + r * np.array([math.cos(v1 + dv * i / 24), math.sin(v1 + dv * i / 24)])) for i in range(25)]
            for a, b in zip(bp, bp[1:]):
                prim.append({"t": "linje", "a": a, "b": b, "lag": "maal"})
            m = v1 + dv / 2
            prim.append({"t": "tekst", "p": tuple(c + (r + 0.25) * np.array([math.cos(m), math.sin(m)])), "tekst": f"{abs(math.degrees(dv)):.1f}°".replace(".", ","), "h": 2.5, "lag": "maal"})
        elif art == "radius" and len(pts) == 2:
            c, p_ = np.array(pts[0][:2]), np.array(pts[1][:2])
            prim.append({"t": "linje", "a": tuple(c), "b": tuple(p_), "lag": "maal"})
            prim.append({"t": "kotemerke", "p": tuple(p_), "lag": "maal"})
            prim.append({"t": "tekst", "p": tuple((c + p_) / 2), "tekst": f"R{np.linalg.norm(p_ - c) * 1000:.0f}", "h": 2.5, "lag": "maal", "dy": -1.2})
        elif art == "bue" and len(pts) == 3:
            bp = bue_punkter(pts[0][:2], pts[1][:2], pts[2][:2])
            for a, b in zip(bp, bp[1:]):
                prim.append({"t": "linje", "a": a, "b": b, "lag": "symbol"})
        elif art == "akse" and len(pts) == 2:
            a, b = np.array(pts[0][:2]), np.array(pts[1][:2])
            u = (b - a) / max(np.linalg.norm(b - a), 1e-9)
            r = 0.4
            prim.append({"t": "linje", "a": tuple(a), "b": tuple(b), "lag": "akse", "stiplet": True})
            for p, s in ((a, -1), (b, 1)):
                c = p + u * s * r
                prim.append({"t": "sirkel", "p": tuple(c), "r": r, "lag": "akse"})
                prim.append({"t": "tekst", "p": tuple(c), "tekst": d.get("Tekst") or "", "h": 3.0, "lag": "tekst", "dy": 1.1})
        elif art == "kote" and pts:
            p = pts[0]
            z = d.get("Hoyde")
            prim.append({"t": "kotemerke", "p": p[:2], "lag": "maal"})
            prim.append({"t": "linje", "a": (p[0] - 0.15, p[1]), "b": (p[0] + 0.9, p[1]), "lag": "maal"})
            tekst = d.get("_tekst") or (f"{'+' if (z or 0) >= 0 else ''}{(z or 0):.3f}".replace(".", ","))
            prim.append({"t": "tekst", "p": (p[0] + 0.1, p[1] + 0.12), "tekst": tekst, "h": 2.5, "lag": "maal", "anker": "start"})
        elif art == "nordpil" and pts:
            p = np.array(pts[0][:2], float)
            v = math.radians(float(str(d.get("Tekst") or 0).replace(",", ".") or 0))
            R = np.array([[math.cos(v), -math.sin(v)], [math.sin(v), math.cos(v)]])
            q = lambda x, y: tuple(p + R @ np.array([x, y]))
            prim.append({"t": "sirkel", "p": tuple(p), "r": 0.6, "lag": "symbol"})
            prim.append({"t": "flate", "ytre": [q(0, 0.75), q(0.22, -0.45), q(0, -0.25)], "hull": [], "fyll": "#111", "lag": "symbol"})
            prim.append({"t": "flate", "ytre": [q(0, 0.75), q(-0.22, -0.45), q(0, -0.25)], "hull": [], "fyll": "#fff", "lag": "symbol"})
            prim.append({"t": "tekst", "p": q(0, 1.0), "tekst": "N", "h": 3.0, "lag": "tekst"})
        return prim

    def akser(self):
        """Akser ligger på bygget og vises i alle planer."""
        ut = []
        for a in self.f.by_type("IfcAnnotation"):
            d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
            if d.get("Art") == "akse":
                pts = [tuple(map(float, p.split(","))) for p in (d.get("Punkter") or "").split(";") if p]
                ut.append({"id": a.GlobalId, "art": "akse", "punkter": [list(p) for p in pts], "tekst": d.get("Tekst") or ""})
        return ut

    def lagre_akse(self, p1, p2, tekst):
        def fn():
            a = API("root.create_entity", self.f, ifc_class="IfcAnnotation", name=f"Akse {tekst}")
            a.ObjectType = "GRID"
            API("spatial.assign_container", self.f, relating_structure=self._bygg(), products=[a])
            self._pset(a, "ViddeArch_Annotasjon", {"Art": "akse", "Punkter": f"{p1[0]:.4f},{p1[1]:.4f};{p2[0]:.4f},{p2[1]:.4f}", "Tekst": tekst})
            return {"id": a.GlobalId}, set()
        return self.kjor(fn)[0]

    def aksesystem(self, origo, avstand_x, avstand_y, start_tall="1", start_bokstav="A", utstikk=1.5, vinkel=0.0, erstatt=False):
        """Aksesystem (som «Grid System» i ArchiCAD): loddrette akser med tall (avstand_x mellom dem) og vannrette
        med bokstaver (avstand_y), alle på én gang. Avstander i meter, f.eks. [4.8, 4.8, 6.0]. vinkel i grader."""
        import math
        ax = [float(a) for a in (avstand_x or []) if float(a) > 0]
        ay = [float(a) for a in (avstand_y or []) if float(a) > 0]
        if not ax and not ay:
            raise ValueError("Skriv minst én avstand mellom aksene")
        if any(a > 200 for a in ax + ay) or len(ax) + len(ay) > 120:
            raise ValueError("For mange eller for store aksefelt")
        xs = [0.0]
        for a in ax:
            xs.append(xs[-1] + a)
        ys = [0.0]
        for a in ay:
            ys.append(ys[-1] + a)
        o = np.array(origo[:2], float)
        v = math.radians(float(vinkel or 0.0))
        u = np.array([math.cos(v), math.sin(v)])
        n = np.array([-u[1], u[0]])
        L = float(utstikk)
        P = lambda x, y: (o + u * x + n * y).tolist()
        def tall(i):
            try:
                return str(int(start_tall) + i)
            except ValueError:
                return f"{start_tall}{i + 1}"
        def bokstav(i):
            b = (start_bokstav or "A").upper()
            # hopper over I og O (lett å forveksle med 1 og 0), vanlig på norske tegninger
            alfabet = [c for c in "ABCDEFGHJKLMNPQRSTUVWXYZ"]
            k = alfabet.index(b) if b in alfabet else 0
            j = k + i
            return alfabet[j] if j < len(alfabet) else alfabet[j // len(alfabet) - 1] + alfabet[j % len(alfabet)]

        def fn():
            if erstatt:
                gamle = [a["id"] for a in self.akser()]
                if gamle:
                    self.slett(gamle)
            nye = []
            for i, x in enumerate(xs if ax else []):
                nye.append(self.lagre_akse(P(x, -L), P(x, ys[-1] + L), tall(i))["id"])
            for j, y in enumerate(ys if ay else []):
                nye.append(self.lagre_akse(P(-L, y), P(xs[-1] + L, y), bokstav(j))["id"])
            return {"ids": nye, "antall": len(nye)}, set()
        return self.kjor(fn)[0]

    def neste_akse(self, retning):
        """Neste aksenavn: tall for akser langs y (loddrette i plan), bokstaver for akser langs x."""
        navn = [a["tekst"] for a in self.akser()]
        if retning == "tall":
            tall = [int(n) for n in navn if n.isdigit()]
            return str(max(tall) + 1 if tall else 1)
        bokst = [n for n in navn if len(n) == 1 and n.isalpha()]
        return chr(ord(max(bokst)) + 1) if bokst else "A"

    # ---------- speiling ----------
    def speil(self, ids, p1, p2, kopi=False):
        """Speiler deler om linjen p1–p2. Vegger bygges på nytt med speilede endepunkter.
        Andre deler får speilet plassering og retning; formen deres speiles ikke (IFC tillater ikke speilede plasseringer)."""
        a = np.array(p1, float); b = np.array(p2, float)
        u = (b - a) / max(np.linalg.norm(b - a), 1e-9)

        def sp(p):
            p = np.array(p[:2], float)
            return a + 2 * np.dot(p - a, u) * u - (p - a)

        linjevinkel = math.atan2(u[1], u[0])

        def fn():
            berort = set()
            for gid in ids:
                el = self.f.by_guid(gid)
                if el.is_a("IfcOpeningElement") or getattr(el, "FillsVoids", None):
                    continue
                if self._anno_punkter(el) is not None:
                    if kopi:
                        el = API("root.copy_class", self.f, product=el)
                    self._transformer_anno(el, sp)
                    berort.add(el.GlobalId)
                    continue
                if kopi:
                    el = self._kopi_med_form(el)
                if el.is_a("IfcWall") and self._vegg_akse(el):
                    ak = self._vegg_akse(el)
                    q1, q2 = sp(ak[0]), sp(ak[1])
                    H = self._vegg_hoyde(el)
                    # byttet rekkefølge holder lagene på samme side av aksen som før speilingen
                    self._plasser_vegg(el, q2, q1, float(ak[0][2]))
                    API("geometry.regenerate_wall_representation", self.f, wall=el, length=float(np.linalg.norm(q2 - q1)), height=float(H))
                else:
                    # Delens front/bak-retning speiles (riktig for deler som er like på begge sider, som de fleste møbler),
                    # og midtpunktet flyttes til speilbildet av det gamle midtpunktet.
                    m = upl.get_local_placement(el.ObjectPlacement).copy()
                    m[:3, 3] *= self.skala
                    mh = self._mesh(el)
                    midt0 = mh[0][:, :2].mean(axis=0) if mh else m[:2, 3]
                    phi = math.atan2(m[1][0], m[0][0])
                    ny = 2 * linjevinkel - phi + math.pi
                    c, s = math.cos(ny), math.sin(ny)
                    m2 = np.array([[c, -s, 0, m[0][3]], [s, c, 0, m[1][3]], [0, 0, 1, m[2][3]], [0, 0, 0, 1]], float)
                    API("geometry.edit_object_placement", self.f, product=el, matrix=m2, is_si=True)
                    mh2 = self._mesh(el)
                    midt1 = mh2[0][:, :2].mean(axis=0) if mh2 else m2[:2, 3]
                    flytt = sp(midt0) - midt1
                    m2[0][3] += flytt[0]
                    m2[1][3] += flytt[1]
                    API("geometry.edit_object_placement", self.f, product=el, matrix=m2, is_si=True)
                berort.add(el.GlobalId)
            return {"ider": sorted(berort)}, berort
        return self.kjor(fn)

    # ---------- flerkopi ----------
    def flerkopi(self, ids, dx, dy, antall):
        alle = set()
        for i in range(1, int(antall) + 1):
            res, b = self.kopier(ids, dx * i, dy * i)
            alle |= b
        return {"nye": sorted(alle)}, alle

    def _sett_akselengde(self, w, L):
        """Setter lengden på veggens akselinje (lokal x fra 0 til L), så regenereringen gir ny lengde."""
        import ifcopenshell.util.representation as urep
        rep = urep.get_representation(w, "Plan", "Axis", "GRAPH_VIEW")
        if not rep:
            return
        for it in rep.Items:
            if it.is_a("IfcPolyline") and len(it.Points) >= 2:
                it.Points[0].Coordinates = (0.0, 0.0)
                it.Points[-1].Coordinates = (self.tilp(L), 0.0)
            elif it.is_a("IfcIndexedPolyCurve"):
                pts = list(it.Points.CoordList)
                pts[0] = (0.0, 0.0)
                pts[-1] = (self.tilp(L), 0.0)
                it.Points.CoordList = tuple(pts)

    # ---------- forleng eller kutt vegg til vegg ----------
    def vegg_til_vegg(self, gid, mal_gid):
        """Forlenger eller kutter veggen slik at den nærmeste enden møter aksen til målveggen."""
        w, m = self.f.by_guid(gid), self.f.by_guid(mal_gid)
        a, b = self._vegg_akse(w), self._vegg_akse(m)
        if not a or not b:
            raise ValueError("Begge delene må være vegger med akse")
        p1, p2 = np.array(a[0][:2]), np.array(a[1][:2])
        q1, q2 = np.array(b[0][:2]), np.array(b[1][:2])
        d, e = p2 - p1, q2 - q1
        nevner = d[0] * e[1] - d[1] * e[0]
        if abs(nevner) < 1e-9:
            raise ValueError("Veggene er parallelle")
        t = ((q1[0] - p1[0]) * e[1] - (q1[1] - p1[1]) * e[0]) / nevner
        x = p1 + d * t
        # flytt enden som ligger nærmest skjæringspunktet
        if np.linalg.norm(x - p1) < np.linalg.norm(x - p2):
            n1, n2 = x, p2
        else:
            n1, n2 = p1, x
        if np.linalg.norm(n2 - n1) < 0.01:
            raise ValueError("Veggen blir for kort")
        H = self._vegg_hoyde(w)

        def fn():
            self._plasser_vegg(w, n1, n2, float(a[0][2]))
            self._sett_akselengde(w, float(np.linalg.norm(n2 - n1)))
            API("geometry.regenerate_wall_representation", self.f, wall=w, length=float(np.linalg.norm(n2 - n1)), height=float(H))
            berort = {w.GlobalId, m.GlobalId} | self._koble_hjorner(w)
            return {"id": gid}, berort
        return self.kjor(fn)


# ---------- tilgjengelighet, skravur, etiketter og glassfasade ----------
SKRAVUR = {"Betong": (45, 0.10, False), "Isolasjon": (0, 0.06, True), "Tre": (30, 0.05, False), "Mur": (45, 0.05, False),
           "Terreng": (45, 0.15, False), "Fliser": (0, 0.30, False), "Kryss": (45, 0.10, False)}


class Tilleggsverktoy:
    def _tillegg_prim(self, art, pts, d):
        prim = []
        if art == "sone" and len(pts) >= 1:
            # sone fra to hjørner (rektangel) eller sirkel (Tekst «Ø1500»)
            tekst = d.get("Tekst") or ""
            if tekst.startswith("Ø"):
                c = pts[0]
                r = float(tekst[1:]) / 2000.0
                prim.append({"t": "sirkel", "p": c[:2], "r": r, "lag": "sone", "stiplet": True})
                prim.append({"t": "tekst", "p": (c[0], c[1]), "tekst": tekst, "h": 2.2, "lag": "tekst", "dy": 0.8})
            elif len(pts) >= 3:
                # fritt omriss (f.eks. et bånd med fast bredde langs en linje)
                ring = [tuple(p[:2]) for p in pts] + [tuple(pts[0][:2])]
                for a, b in zip(ring, ring[1:]):
                    prim.append({"t": "linje", "a": a, "b": b, "lag": "sone", "stiplet": True})
                cx = sum(p[0] for p in pts) / len(pts)
                cy = sum(p[1] for p in pts) / len(pts)
                prim.append({"t": "tekst", "p": (cx, cy), "tekst": tekst, "h": 2.2, "lag": "tekst", "dy": 0.8})
            elif len(pts) >= 2:
                (x0, y0), (x1, y1) = pts[0][:2], pts[1][:2]
                ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
                for a, b in zip(ring, ring[1:]):
                    prim.append({"t": "linje", "a": a, "b": b, "lag": "sone", "stiplet": True})
                prim.append({"t": "tekst", "p": ((x0 + x1) / 2, (y0 + y1) / 2), "tekst": tekst, "h": 2.2, "lag": "tekst", "dy": 0.8})
        elif art == "skravur" and len(pts) >= 3:
            from shapely.geometry import Polygon, LineString
            poly = Polygon([p[:2] for p in pts])
            if not poly.is_valid:
                poly = poly.buffer(0)
            prim.append({"t": "flate", "ytre": list(poly.exterior.coords), "hull": [], "fyll": "none", "lag": "symbol"})
            navn_ = d.get("Tekst") or "Betong"
            if navn_ not in ("Isolasjon",) and hasattr(self, "fylltype") and self.fylltype(navn_):
                prim += self.fyll_linjer(poly, navn_)
                if str(d.get("VisAreal") or "") in ("1", "True", "true"):
                    c = poly.representative_point()
                    prim.append({"t": "tekst", "p": (c.x, c.y), "tekst": f"{poly.area:.2f} m²".replace(".", ","), "h": 2.5, "lag": "tekst", "ramme": True})
                return prim
            vinkel, avst, sikksakk = SKRAVUR.get(navn_, SKRAVUR["Betong"])
            x0, y0, x1, y1 = poly.bounds
            R = math.hypot(x1 - x0, y1 - y0)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            v = math.radians(vinkel)
            u = np.array([math.cos(v), math.sin(v)])
            n = np.array([-u[1], u[0]])
            k = -R
            while k <= R:
                o = np.array([cx, cy]) + n * k
                ls = LineString([tuple(o - u * R), tuple(o + u * R)]).intersection(poly)
                for g in getattr(ls, "geoms", [ls]):
                    if g.geom_type == "LineString" and g.length > 1e-4:
                        c = list(g.coords)
                        if sikksakk:
                            # isolasjon: sikksakk mellom to linjer
                            a0, a1 = np.array(c[0]), np.array(c[-1])
                            Ls = float(np.linalg.norm(a1 - a0))
                            steg = max(1, int(Ls / (avst * 0.6)))
                            q = [a0 + (a1 - a0) * (j / steg) + n * (avst * 0.45 if j % 2 else -avst * 0.45) for j in range(steg + 1)]
                            q = [tuple(x) for x in q if poly.buffer(1e-6).contains(__import__("shapely.geometry", fromlist=["Point"]).Point(*x))]
                            for x, y in zip(q, q[1:]):
                                prim.append({"t": "linje", "a": x, "b": y, "lag": "skravur"})
                        else:
                            prim.append({"t": "linje", "a": c[0], "b": c[-1], "lag": "skravur"})
                k += avst * (2 if sikksakk else 1)
            if str(d.get("VisAreal") or "") in ("1", "True", "true"):
                c = poly.representative_point()
                prim.append({"t": "tekst", "p": (c.x, c.y), "tekst": f"{poly.area:.2f} m²".replace(".", ","), "h": 2.5, "lag": "tekst", "ramme": True})
            if (d.get("Tekst") or "") == "Kryss":
                for p in list(prim):
                    if p.get("lag") == "skravur":
                        a, b = np.array(p["a"]), np.array(p["b"])
                        m = (a + b) / 2
                        da = a - m
                        prim.append({"t": "linje", "a": tuple(m + np.array([-da[1], da[0]])), "b": tuple(m - np.array([-da[1], da[0]])), "lag": "skravur"})
        elif art == "etikett" and len(pts) >= 2:
            a, b = pts[0][:2], pts[1][:2]
            prim.append({"t": "linje", "a": a, "b": b, "lag": "maal"})
            prim.append({"t": "kotemerke", "p": a, "lag": "maal"})
            tekst = d.get("Tekst") or ""
            if d.get("Innhold") == "nokkel" and d.get("Kode"):
                # nøkkelnotat: koden i en ramme, teksten står i nøkkellisten
                prim.append({"t": "tekst", "p": (b[0] + 0.1, b[1]), "tekst": str(d["Kode"]), "h": 2.5, "lag": "tekst", "anker": "start", "ramme": True})
                return prim
            if d.get("Element"):
                try:
                    tekst = self._etikett_innhold(self.f.by_guid(d["Element"]), d.get("Innhold") or "oppbygging", d.get("Sjikt"))
                except Exception:
                    pass
            linjer = tekst.split("\n")
            for i, l in enumerate(linjer):
                prim.append({"t": "tekst", "p": (b[0] + 0.1, b[1]), "tekst": l, "h": 2.5, "lag": "tekst", "anker": "start", "dy": i * 3.4})
        return prim

    def _sjikt_ved(self, el, punkt, z=None):
        """Nummeret på sjiktet i delen (vegg, dekke, tak) som punktet ligger i, eller None."""
        info = self._lag_bruk(el) if hasattr(self, "_lag_bruk") else None
        if info is None:
            return None
        D, O, start, lag = info
        if z is None:
            z = float(O[2])
        f = float((np.array([float(punkt[0]), float(punkt[1]), float(z)]) - O) @ D)
        c = start
        for i, (_, t) in enumerate(lag):
            if c - 1e-6 <= f <= c + t + 1e-6:
                return i
            c += t
        return None

    def _sjikt_tekst(self, el, nr):
        for rel in getattr(el, "HasAssociations", []) or []:
            if rel.is_a("IfcRelAssociatesMaterial") and rel.RelatingMaterial.is_a("IfcMaterialLayerSetUsage"):
                lag = rel.RelatingMaterial.ForLayerSet.MaterialLayers
                if nr is None or not (0 <= int(nr) < len(lag)):
                    return None
                l = lag[int(nr)]
                navn = (l.Name or (l.Material.Name if l.Material else "") or "Sjikt").strip()
                t = self.tilm(l.LayerThickness or 0) * 1000
                if t < 0.05:
                    return navn
                tall = f"{t:.1f}".rstrip("0").rstrip(".").replace(".", ",")
                import re
                if re.search(r"(?<![\d,])" + re.escape(tall) + r"(?![\d,])", navn):
                    return navn  # tykkelsen står allerede i navnet («Gips 12,5», «… 48×198 …»)
                return f"{navn} {tall} mm"
        return None

    def _etikett_innhold(self, el, innhold="oppbygging", sjikt=None):
        """Teksten til en etikett, regnet ut fra delen hver gang tegningen lages (følger endringer i modellen)."""
        if innhold == "sjikt":
            tekst = self._sjikt_tekst(el, sjikt)
            if tekst:
                return tekst
            innhold = "oppbygging"
        t = uel.get_type(el)
        psets = uel.get_psets(el) or {}
        def egenskap(navn):
            for d in psets.values():
                if navn in d and d[navn] not in (None, ""):
                    return d[navn]
            return None
        if innhold == "type":
            return t.Name if t else (el.Name or el.is_a()[3:])
        if innhold == "merke":
            b = f"{round(self.tilm(el.OverallWidth) * 10):g}×{round(self.tilm(el.OverallHeight) * 10):g}" if getattr(el, "OverallWidth", None) else ""
            return " ".join(x for x in (el.Tag or "", b) if x) or (el.Name or "")
        if innhold == "brann":
            return str(egenskap("FireRating") or "–")
        if innhold == "uverdi":
            u = egenskap("ThermalTransmittance")
            return f"U = {float(u):.2f} W/m²K".replace(".", ",") if u is not None else "U = –"
        if innhold == "overflater" and el.is_a("IfcSpace"):
            o = self.overflater(el)
            return "\n".join(f"{k}: {v}" for k, v in (("Gulv", o["gulv"]), ("Vegg", o["vegg"]), ("Himling", o["himling"])) if v) or (el.LongName or "")
        if innhold.startswith("egenskap:"):
            v = egenskap(innhold.split(":", 1)[1])
            return str(v) if v is not None else "–"
        # oppbygging: type og sjiktene
        linjer = [t.Name if t else (el.Name or el.is_a()[3:])]
        mat = uel.get_material(el, should_skip_usage=True)
        if mat is not None and mat.is_a("IfcMaterialLayerSet"):
            for l in mat.MaterialLayers:
                mm_ = round(self.tilm(l.LayerThickness or 0) * 1000, 1)
                linjer.append(f"{mm_:g}".replace(".", ",") + f" {l.Material.Name if l.Material else ''}")
        return "\n".join(linjer)

    def etikett_tekst(self, punkt, etasje_id, innhold="oppbygging"):
        """Teksten til en etikett: navn og type på delen ved punktet, og oppbyggingen for vegger og dekker."""
        from shapely.geometry import Point, Polygon
        # 2D tegnet rett på et snitt, en fasade eller et oppriss: finn delen i selve tegningen (fasader leser materialet fra modellen)
        try:
            g = self.f.by_guid(etasje_id)
        except Exception:
            g = None
        if g is not None and g.is_a("IfcGroup"):
            kilde = (uel.get_pset(g, "ViddeArch_Visning") or {}).get("Kilde")
            if kilde:
                return self._etikett_i_tegning(kilde, punkt, innhold)
        e = self.etasje(etasje_id)
        P = Point(punkt[0], punkt[1])
        best, bd = None, 0.4
        for el in uel.get_decomposition(e):
            if not el.is_a("IfcElement") or el.is_a("IfcOpeningElement"):
                continue
            if el.is_a("IfcWall") and self._vegg_akse(el):
                a = self._vegg_akse(el)
                import shapely.geometry as sg
                d = sg.LineString([a[0][:2], a[1][:2]]).distance(P) - (a[3] or 0.2)
            else:
                mh = self._mesh(el)
                if not mh:
                    continue
                v = mh[0]
                d = Polygon([(v[:, 0].min(), v[:, 1].min()), (v[:, 0].max(), v[:, 1].min()), (v[:, 0].max(), v[:, 1].max()), (v[:, 0].min(), v[:, 1].max())]).distance(P)
            if d < bd:
                bd, best = d, el
        if best is None:
            # rom: punktet ligger inne i et rom
            for r in [x for x in uel.get_decomposition(e) if x.is_a("IfcSpace")]:
                mh = self._mesh(r)
                if mh and Polygon([(mh[0][:, 0].min(), mh[0][:, 1].min()), (mh[0][:, 0].max(), mh[0][:, 1].min()), (mh[0][:, 0].max(), mh[0][:, 1].max()), (mh[0][:, 0].min(), mh[0][:, 1].max())]).contains(P):
                    best = r
                    break
        if best is None:
            return None, "", None
        nr = None
        if innhold == "sjikt":
            kote = next((x["kote"] for x in self.etasjer() if x["id"] == etasje_id), 0.0)
            nr = self._sjikt_ved(best, punkt, kote + 0.5)
            if nr is None:
                raise ValueError("Pek på et sjikt inne i veggen for å få materialet i sjiktet")
        return best.GlobalId, self._etikett_innhold(best, innhold, nr), nr

    def _etikett_i_tegning(self, tegning_id, punkt, innhold="oppbygging"):
        from shapely.geometry import Point, Polygon, LineString
        d = next((x for x in self.tegninger() if x["id"] == tegning_id), None)
        if d is None:
            return None, "", None
        t = self.tegn({**d, "_uten_2d": True})
        P = Point(float(punkt[0]), float(punkt[1]))
        best, bd = None, 0.25
        for p in t["prim"]:
            el = p.get("el")
            if not el or p.get("snittmerke"):
                continue
            try:
                if p["t"] == "flate" and len(p.get("ytre") or []) >= 3:
                    pg = Polygon(p["ytre"])
                    dd = 0.0 if pg.contains(P) else pg.exterior.distance(P)
                    if dd == 0.0:
                        dd = -1.0 / max(pg.area, 1e-6)  # den minste flaten som inneholder punktet vinner (vindu foran vegg)
                elif p["t"] == "linje":
                    dd = LineString([p["a"], p["b"]]).distance(P)
                else:
                    continue
            except Exception:
                continue
            if dd < bd:
                bd, best = dd, el
        if best is None:
            return None, "", None
        try:
            el = self.f.by_guid(best)
        except RuntimeError:
            return None, "", None
        if innhold == "sjikt":
            # i en fasade er det ytterste sjiktet som synes (kledning, puss); ellers hele oppbyggingen
            if d.get("type") == "fasade" and el.is_a("IfcWall"):
                try:
                    return el.GlobalId, self._etikett_innhold(el, "sjikt", 0), 0
                except Exception:
                    pass
            innhold = "oppbygging"
        return el.GlobalId, self._etikett_innhold(el, innhold), None

    def glassfasade(self, p1, p2, etasje_id, hoyde=None, rute=1.2, losholt=None, profil=0.06, dybde=0.15, losholter=None, paneler=None):
        """Glassfasade langs p1–p2: stolper og losholter (IfcMember) og felt (IfcPlate) samlet i IfcCurtainWall.
        losholter: høyder over foten (liste); paneler: {"kolonne,rad": "glass" | "tett" | "dor"} – som felttyper i ArchiCAD."""
        e, kote, eh = self._etasje_info(etasje_id)
        H = float(hoyde or eh)
        a, b = np.array(p1, float), np.array(p2, float)
        L = float(np.linalg.norm(b - a))
        if L < 0.3:
            raise ValueError("Glassfasaden er for kort")
        if not 0.2 <= float(rute) <= 6:
            raise ValueError("Feltbredden må være mellom 200 mm og 6 m")
        if not 0.02 <= float(profil) <= 0.3 or not 0.04 <= float(dybde) <= 0.5:
            raise ValueError("Profilet må være 20–300 mm bredt og 40–500 mm dypt")
        u = (b - a) / L
        n_felt = max(1, round(L / float(rute)))
        bf = L / n_felt
        lh = sorted({round(float(z), 4) for z in (losholter or ([] if not losholt else [losholt])) if 0.1 < float(z) < H - 0.1})
        hoyder = [0.0] + lh + [H]
        paneler = {str(k): v for k, v in (paneler or {}).items() if v in ("glass", "tett", "dor")}

        def fn():
            P = self.tilp
            sb = self._sb()
            cw = API("root.create_entity", self.f, ifc_class="IfcCurtainWall", name="Glassfasade")
            self._plasser_si(cw, self._ramme((a[0], a[1], kote), u))
            API("spatial.assign_container", self.f, relating_structure=e, products=[cw])
            deler = []

            def boks(klasse, navn, x, y, z, bx, by, bz, mat):
                el = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
                prof = sb.profile(sb.rectangle(size=(P(bx), P(by)), position=(P(x), P(y))))
                API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [sb.extrude(prof, magnitude=P(bz), position=(0.0, 0.0, P(z)))]))
                self._plasser_si(el, self._ramme((a[0], a[1], kote), u))
                API("material.assign_material", self.f, products=[el], type="IfcMaterial", material=mat)
                deler.append(el)
                return el

            alu = self._materiale("Aluminium", "metal", (0.55, 0.58, 0.62))
            glass = self._glassmateriale()
            tett = self._materiale("Sandwichpanel", "metal", (0.36, 0.38, 0.42))
            dorblad = self._materiale("Dørblad", "metal", (0.62, 0.45, 0.28))
            for i in range(n_felt + 1):
                x = min(max(i * bf - profil / 2, 0), L - profil)
                st = boks("IfcMember", "Stolpe", x, 0, 0, profil, dybde, H, alu)
                if hasattr(st, "PredefinedType"):
                    st.PredefinedType = "MULLION"
            for z in hoyder:
                zz = min(max(z - profil / 2, 0), H - profil)
                lhd = boks("IfcMember", "Losholt", 0, 0, zz, L, dybde, profil, alu)
                if hasattr(lhd, "PredefinedType"):
                    lhd.PredefinedType = "MULLION"
            for i in range(n_felt):
                for j, (z0, z1) in enumerate(zip(hoyder, hoyder[1:])):
                    art = paneler.get(f"{i},{j}", "glass")
                    if art == "dor" and j == 0:
                        # dør i feltet: dørblad i fasadeplanet, åpning fra gulvet opp til første losholt
                        d = boks("IfcDoor", "Dør i glassfasade", i * bf + profil / 2, dybde / 2 - 0.025, 0.0, bf - profil, 0.05, z1 - profil / 2, dorblad)
                        d.OverallWidth, d.OverallHeight = P(bf - profil), P(z1 - profil / 2)
                        continue
                    pl = boks("IfcPlate", "Tett felt" if art == "tett" else "Glassfelt", i * bf + profil / 2, dybde / 2 - 0.012, z0 + profil / 2, bf - profil, 0.024, z1 - z0 - profil,
                              tett if art == "tett" else glass)
                    if hasattr(pl, "PredefinedType"):
                        pl.PredefinedType = "CURTAIN_PANEL"
            API("aggregate.assign_object", self.f, relating_object=cw, products=deler)
            import json as _j
            self._pset(cw, "ViddeArch_Glassfasade", {"Lengde": L, "Hoyde": H, "Felt": n_felt, "Rute": bf, "P1": f"{a[0]},{a[1]}", "P2": f"{b[0]},{b[1]}",
                                                     "Losholter": _j.dumps(lh), "Profil": float(profil), "Dybde": float(dybde), "Paneler": _j.dumps(paneler), "OnsketRute": float(rute)})
            return {"id": cw.GlobalId}, {cw.GlobalId} | {d.GlobalId for d in deler}
        return self.kjor(fn)

    def glassfasade_data(self, el):
        d = uel.get_pset(el, "ViddeArch_Glassfasade") or {}
        if not d.get("P1"):
            return None
        import json as _j
        return {"p1": [float(x) for x in d["P1"].split(",")], "p2": [float(x) for x in d["P2"].split(",")], "hoyde": float(d["Hoyde"]),
                "rute": float(d.get("OnsketRute") or d.get("Rute") or 1.2), "felt": int(d.get("Felt") or 1), "losholter": _j.loads(d.get("Losholter") or "[]"),
                "profil": float(d.get("Profil") or 0.06), "dybde": float(d.get("Dybde") or 0.15), "paneler": _j.loads(d.get("Paneler") or "{}")}

    def endre_glassfasade(self, gid, **endring):
        el = self.f.by_guid(gid)
        d = self.glassfasade_data(el)
        if d is None:
            raise ValueError("Glassfasaden ble laget i en eldre versjon og kan ikke endres – tegn den på nytt")
        beh = uel.get_container(el)
        ny = {**d, **{k: v for k, v in endring.items() if v is not None}}
        if "panel" in endring and endring["panel"]:
            k, v = endring["panel"]
            ny["paneler"] = {**d["paneler"], str(k): v}

        def fn():
            deler = [x.GlobalId for r in (el.IsDecomposedBy or []) for x in r.RelatedObjects]
            _r, b1 = self.slett([gid] + deler)
            res, b2 = self.glassfasade(ny["p1"], ny["p2"], beh.GlobalId, ny["hoyde"], ny["rute"], None, ny["profil"], ny["dybde"], ny["losholter"], ny["paneler"])
            return res, set(b1) | set(b2)
        return self.kjor(fn)

    def _glassmateriale(self):
        for m in self.f.by_type("IfcMaterial"):
            if m.Name == "Glass":
                return m
        m = API("material.add_material", self.f, name="Glass", category="glass")
        stil = API("style.add_style", self.f, name="Glass")
        API("style.add_surface_style", self.f, style=stil, ifc_class="IfcSurfaceStyleShading",
            attributes={"SurfaceColour": {"Name": None, "Red": 0.65, "Green": 0.8, "Blue": 0.9}, "Transparency": 0.7})
        API("style.assign_material_style", self.f, material=m, style=stil, context=self.body)
        return m
