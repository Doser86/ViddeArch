# ViddeArch – steg 3: tegninger fra modellen (plan, snitt, fasade), mål og tekst, ark med tittelfelt,
# og utskrift som SVG (til PDF i skjermbildet), DXF og DWG (via LibreDWG sin dxf2dwg når den følger med).
# Alle mål i modellen er meter. Tegningene lages som en liste med enkle tegneelementer (primitiver),
# og de samme primitivene skrives både til SVG og DXF, så utskriftene alltid er like.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import datetime
import html
import math
import os
import shutil
import subprocess
import tempfile

import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.geom
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run


def b64(arr, dtype):
    import base64
    return base64.b64encode(np.asarray(arr, dtype=dtype).tobytes()).decode("ascii")

# Strektykkelser på papiret (mm)
STREK = {"sjikt": 0.13, "kutt": 0.5, "projeksjon": 0.18, "skjult": 0.13, "rom": 0.13, "symbol": 0.18, "maal": 0.13, "ramme": 0.35, "tekst": 0.18, "elektro": 0.25, "vvs": 0.25, "rev": 0.35, "akse": 0.18, "sone": 0.25, "skravur": 0.1}
ARK = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}
FYLL_KUTT = {"IfcWall": "#4a4f5c", "IfcColumn": "#4a4f5c", "IfcSlab": "#9aa0ad", "IfcRoof": "#9aa0ad", "IfcBeam": "#7d8391",
             "IfcStair": "#c9ccd4", "IfcDoor": "#ffffff", "IfcWindow": "#ffffff"}
UTEN_KUTT = ("IfcSpace", "IfcOpeningElement", "IfcAnnotation", "IfcSite", "IfcGrid", "IfcVirtualElement", "IfcGeographicElement")


def _fyll(klasse):
    for k, v in FYLL_KUTT.items():
        if klasse.startswith(k):
            return v
    return "#b9bdc7"


class Tegning:
    # ---------------------------------------------------------------- geometri
    def _nett(self, elementer):
        """Trekantnett i verdenskoordinater (meter) for elementene: {id: (klasse, v (n,3), f (m,3))}."""
        s = ifcopenshell.geom.settings()
        s.set("use-world-coords", True)
        s.set("weld-vertices", True)
        ut = {}
        if not elementer:
            return ut
        try:
            it = ifcopenshell.geom.iterator(s, self.f, max(1, (os.cpu_count() or 2) - 1), include=elementer)
            if it.initialize():
                while True:
                    sh = it.get()
                    el = self.f.by_id(sh.id)
                    g = sh.geometry
                    ut[el.id()] = (el.is_a(), np.asarray(g.verts, float).reshape(-1, 3), np.asarray(g.faces, int).reshape(-1, 3), el)
                    if not it.next():
                        break
        except Exception:
            for el in elementer:
                try:
                    g = ifcopenshell.geom.create_shape(s, el).geometry
                    ut[el.id()] = (el.is_a(), np.asarray(g.verts, float).reshape(-1, 3), np.asarray(g.faces, int).reshape(-1, 3), el)
                except Exception:
                    pass
        return ut

    @staticmethod
    def _kuttsegmenter(v, f, plan_n, plan_d):
        """Skjærer trekantene med planet n·x = d og gir linjestykker (3D)."""
        s = v @ plan_n - plan_d
        seg = []
        for a, b, c in f:
            sa, sb, sc = s[a], s[b], s[c]
            if (sa > 0 and sb > 0 and sc > 0) or (sa < 0 and sb < 0 and sc < 0):
                continue
            pts = []
            for (i, si), (j, sj) in (((a, sa), (b, sb)), ((b, sb), (c, sc)), ((c, sc), (a, sa))):
                if (si > 0) != (sj > 0) and si != sj:
                    t = si / (si - sj)
                    pts.append(v[i] + (v[j] - v[i]) * t)
            if len(pts) == 2:
                seg.append((pts[0], pts[1]))
        return seg

    @staticmethod
    def _polygoner(seg2d):
        from shapely.geometry import LineString
        from shapely.ops import polygonize, unary_union
        r = lambda q: (round(float(q[0]), 5), round(float(q[1]), 5))  # samme punkt fra to trekanter blir likt
        linjer = [LineString([r(a), r(b)]) for a, b in seg2d if r(a) != r(b)]
        if not linjer:
            return None
        try:
            nett = unary_union(linjer)
            polys = list(polygonize(nett))
            # Nettet kan ha T-kryss (et hjørne midt på en annen kant) og små sprik, så noen løkker lukkes ikke.
            # Da bygges flatene fra omrisset av linjene gjort litt tykkere, og krympes tilbake.
            lengde = sum(l.length for l in linjer)
            omkrets = sum(p.exterior.length + sum(i.length for i in p.interiors) for p in polys)
            if omkrets < lengde * 0.98:
                from shapely.geometry import Polygon
                d = 2e-4
                tykk = nett.buffer(d, join_style=2)
                polys = []
                for g in getattr(tykk, "geoms", [tykk]):
                    for ring in g.interiors:
                        p = Polygon(ring).buffer(d, join_style=2)
                        if p.area > 1e-7:
                            polys.append(p)
        except Exception:
            return None
        if not polys:
            return None
        # Hull: polygoner som ligger inni andre (f.eks. rør) trekkes fra ved symmetrisk differanse
        res = None
        for p in sorted(polys, key=lambda p: -p.area):
            res = p if res is None else res.symmetric_difference(p)
        return res

    @staticmethod
    def _kanter(v, f, vinkel=25.0):
        """Kantlinjer: grensekanter og kanter der flatene møtes i mer enn «vinkel» grader."""
        if len(f) == 0:
            return []
        p = v[f]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        L = np.linalg.norm(n, axis=1)
        n = n / np.maximum(L, 1e-12)[:, None]
        kant = {}
        for ti, (a, b, c) in enumerate(f):
            for i, j in ((a, b), (b, c), (c, a)):
                k = (min(i, j), max(i, j))
                kant.setdefault(k, []).append(ti)
        grense = math.cos(math.radians(vinkel))
        ut = []
        for (i, j), tris in kant.items():
            if len(tris) == 1 or (len(tris) == 2 and float(n[tris[0]] @ n[tris[1]]) < grense):
                ut.append((v[i], v[j]))
        return ut

    # ---------------------------------------------------------------- plan
    def tegn_plan(self, etasje_id, kutt=1.2, automaal=True, renovering="", sjikt=False):
        t = self._tegn_plan(etasje_id, kutt, automaal, sjikt=sjikt)
        if renovering:
            t["prim"] = self._renover_prim(t["prim"], renovering)
        return t

    def _tegn_plan(self, etasje_id, kutt=1.2, automaal=True, uten_anno=False, sjikt=False):
        from shapely.geometry import LineString, Polygon
        from shapely.ops import unary_union
        e = self.etasje(etasje_id)
        kote = self.etasje_kote(e)
        zc = kote + float(kutt)
        prim = []
        elementer = [x for x in uel.get_decomposition(e) if x.is_a("IfcProduct") and getattr(x, "Representation", None)
                     and not x.is_a("IfcOpeningElement") and not x.is_a("IfcAnnotation")]
        nett = self._nett(elementer)
        kuttfelt = []
        for eid, (klasse, v, f, el) in nett.items():
            if klasse in UTEN_KUTT or len(f) == 0 or self.er_elektro(el) or self.er_vvs(el) or self.er_trapp_lop(el):
                continue
            zmin, zmax = v[:, 2].min(), v[:, 2].max()
            if zmin < zc < zmax:
                seg = self._kuttsegmenter(v, f, np.array([0, 0, 1.0]), zc)
                poly = self._polygoner([(a[:2], b[:2]) for a, b in seg])
                if poly is not None and not poly.is_empty:
                    kuttfelt.append(poly)
                    sj = self._sjikt_prim(el, poly, lambda q, zc=zc: np.array([q[0], q[1], zc]), el.GlobalId) if sjikt else None
                    if sj:
                        prim += sj
                        continue
                    for g in getattr(poly, "geoms", [poly]):
                        prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [list(h.coords) for h in g.interiors],
                                     "fyll": _fyll(klasse), "lag": "kutt", "el": el.GlobalId})
        dekket = unary_union(kuttfelt) if kuttfelt else None
        # Projeksjon: det som ligger under kuttet, sett ovenfra
        for eid, (klasse, v, f, el) in nett.items():
            if klasse in UTEN_KUTT or klasse.startswith("IfcRoof") or len(f) == 0 or self.er_elektro(el) or self.er_vvs(el) or self.er_trapp_lop(el):
                continue
            if v[:, 2].min() >= zc:
                continue
            for a, b in self._kanter(v, f):
                if a[2] > zc and b[2] > zc:
                    continue
                if a[2] > zc or b[2] > zc:  # klipp ved kuttet
                    t = (zc - a[2]) / (b[2] - a[2])
                    m = a + (b - a) * t
                    a, b = (a, m) if a[2] < zc else (m, b)
                if np.linalg.norm(a[:2] - b[:2]) < 1e-4:
                    continue
                ls = LineString([tuple(a[:2]), tuple(b[:2])])
                if dekket is not None:
                    ls = ls.difference(dekket.buffer(-1e-4))
                for g in getattr(ls, "geoms", [ls]):
                    if g.length > 1e-4 and g.geom_type == "LineString":
                        c = list(g.coords)
                        prim.append({"t": "linje", "a": c[0], "b": c[-1], "lag": "projeksjon", "el": el.GlobalId})
        # Dørsymboler (slagbue og dørblad) – bare når modellen sier hvilken vei døren slår
        for d in [x for x in elementer if x.is_a("IfcDoor")]:
            prim += [{**q, "el": d.GlobalId} for q in self._dorsymbol(d)]
        prim += self._hull_plan(elementer)
        if kote <= 0.5:
            prim += self._terreng_plan()
        for d in [x for x in elementer if x.is_a("IfcDoor") or x.is_a("IfcWindow")]:
            prim += self._merke_plan(d)
        # Elektro: symboler i stedet for selve boksene. VVS: omriss sett ovenfra, stiplet over kuttet
        for x in elementer:
            if self.er_elektro(x):
                prim += self._elplan_symbol(x)
            elif self.er_vvs(x):
                prim += self._vvs_plan(x, zc)
            elif self.er_trapp_lop(x):
                prim += self._trapp_plan(x, kote, zc)
        if uten_anno:
            return {"prim": prim, "navn": f"Plan – {e.Name or ''}", "type": "plan"}
        # Rom: omriss og navn med areal
        for r in [x for x in uel.get_decomposition(e) if x.is_a("IfcSpace")]:
            prim += self._romsymbol(r, kote)
        # Mål og tekst lagret i etasjen
        prim += self._annotasjoner(e)
        if automaal and dekket is not None:
            prim += self._automaal(nett, dekket)
        return {"prim": prim, "navn": f"Plan – {e.Name or ''}", "type": "plan"}

    def _terreng_plan(self):
        """Terrenget i plan: omrisset stiplet og høydepunktene med kote, ikke trekantene."""
        prim = []
        for el in self.f.by_type("IfcGeographicElement"):
            d = uel.get_pset(el, "ViddeArch_Terreng") or {}
            om = [tuple(map(float, p.split(","))) for p in (d.get("Omriss") or "").split(";") if p]
            for a, b in zip(om, om[1:] + om[:1]):
                prim.append({"t": "linje", "a": a, "b": b, "lag": "projeksjon", "stiplet": True})
            for p in (d.get("Punkter") or "").split(";"):
                if not p:
                    continue
                x, y, z = map(float, p.split(","))
                prim.append({"t": "linje", "a": (x - 0.15, y), "b": (x + 0.15, y), "lag": "symbol"})
                prim.append({"t": "linje", "a": (x, y - 0.15), "b": (x, y + 0.15), "lag": "symbol"})
                prim.append({"t": "tekst", "p": (x + 0.2, y + 0.1), "tekst": f"{'+' if z >= 0 else ''}{z:.2f}".replace(".", ","), "h": 2.0, "lag": "tekst", "anker": "start"})
        return prim

    def _dorsymbol(self, d):
        ot = (getattr(d, "OperationType", None) or "")
        t = uel.get_type(d)
        if not ot and t is not None:
            ot = getattr(t, "OperationType", None) or ""
        if ot not in ("SINGLE_SWING_LEFT", "SINGLE_SWING_RIGHT", "DOUBLE_DOOR_SINGLE_SWING"):
            return []  # retningen står ikke i modellen: gjettes ikke
        B = self.tilm(d.OverallWidth) if d.OverallWidth else None
        if not B:
            return []
        m = upl.get_local_placement(d.ObjectPlacement).copy()
        m[:3, 3] *= self.skala
        P = lambda x, y: tuple((m @ np.array([x, y, 0, 1.0]))[:2])
        prim = []

        def blad(hengsel_x, retning):
            # bladet står vinkelrett på veggen (åpen 90°), buen går fra lukket til åpen stilling
            h = P(hengsel_x, 0)
            ende = P(hengsel_x, -B_blad)
            prim.append({"t": "linje", "a": h, "b": ende, "lag": "symbol"})
            lukket = P(hengsel_x + retning * B_blad, 0)
            prim.append({"t": "bue3", "p": [lukket, P(hengsel_x + retning * B_blad * math.cos(math.pi / 4), -B_blad * math.sin(math.pi / 4)), ende], "lag": "symbol"})

        if ot == "DOUBLE_DOOR_SINGLE_SWING":
            B_blad = B / 2
            blad(0, 1)
            blad(B, -1)
        else:
            B_blad = B
            if "RIGHT" in ot:
                blad(B, -1)
            else:
                blad(0, 1)
        return prim

    def _romsymbol(self, r, kote):
        from shapely.geometry import LineString
        prim = []
        nett = self._nett([r])
        if r.id() not in nett:
            return prim
        _, v, f, _ = nett[r.id()]
        seg = self._kuttsegmenter(v, f, np.array([0, 0, 1.0]), kote + 0.05)
        poly = self._polygoner([(a[:2], b[:2]) for a, b in seg])
        if poly is None:
            return prim
        for g in getattr(poly, "geoms", [poly]):
            prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [], "fyll": None, "lag": "rom"})
        info = self.rom_info(r)["rom"]
        c = poly.representative_point()
        tekst = f"{info['nummer']} {info['navn']}".strip()
        prim.append({"t": "tekst", "p": (c.x, c.y), "tekst": tekst, "h": 3.0, "lag": "tekst"})
        if info["areal"]:
            prim.append({"t": "tekst", "p": (c.x, c.y), "tekst": f"{info['areal']:.1f} m²".replace(".", ","), "h": 2.5, "lag": "tekst", "dy": 4.0})
        return prim

    # ---------------------------------------------------------------- mål og tekst
    def _annotasjoner(self, e):
        prim = []
        for a in [x for x in uel.get_decomposition(e) if x.is_a("IfcAnnotation")]:
            d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
            art = d.get("Art")
            try:
                pts = [tuple(map(float, p.split(","))) for p in (d.get("Punkter") or "").split(";") if p]
            except Exception:
                continue
            if art == "maal" and len(pts) == 3:
                prim += self._maallinje(pts[0], pts[1], pts[2])
            elif art == "tekst" and pts:
                prim.append({"t": "tekst", "p": pts[0], "tekst": d.get("Tekst") or "", "h": float(d.get("Hoyde") or 3.0), "lag": "tekst", "anker": "start"})
            elif art == "sky" and len(pts) >= 3:
                prim += self._revisjonssky(pts, d.get("Tekst") or "")
            elif art in ("linje", "bue", "kote", "nordpil", "vinkel", "radius"):
                prim += self._anno_prim(art, pts, d)
            elif art in ("sone", "skravur", "etikett"):
                prim += self._tillegg_prim(art, pts, d)
        # akser ligger på bygget og vises i alle planer
        for a in self.akser():
            prim += self._anno_prim("akse", [tuple(p) for p in a["punkter"]], {"Tekst": a["tekst"]})
        return prim

    @staticmethod
    def _revisjonssky(pts, rev, bue=0.35):
        """Revisjonssky: buer utover langs omrisset, og en trekant med revisjonsbokstaven ved første hjørne."""
        P = np.array([p[:2] for p in pts], float)
        midt = P.mean(axis=0)
        prim = []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            L = float(np.linalg.norm(b - a))
            if L < 1e-6:
                continue
            n = max(1, int(round(L / bue)))
            u = (b - a) / L
            nv = np.array([-u[1], u[0]])
            if np.dot((a + b) / 2 - midt, nv) < 0:
                nv = -nv
            for k in range(n):
                p0 = a + (b - a) * (k / n)
                p1 = a + (b - a) * ((k + 1) / n)
                m = (p0 + p1) / 2 + nv * (L / n) * 0.38
                prim.append({"t": "bue3", "p": [tuple(p0), tuple(m), tuple(p1)], "lag": "rev"})
        if rev:
            c = P[0] + (P[0] - midt) / max(np.linalg.norm(P[0] - midt), 1e-9) * 0.45
            s = 0.32
            tri = [(c[0] - s, c[1] - s * 0.6), (c[0] + s, c[1] - s * 0.6), (c[0], c[1] + s * 0.9)]
            prim.append({"t": "flate", "ytre": tri, "hull": [], "fyll": "#fff", "lag": "rev"})
            prim.append({"t": "tekst", "p": (c[0], c[1] - s * 0.15), "tekst": rev, "h": 2.2, "lag": "tekst", "dy": 0.8})
        return prim

    # ---------- revisjonsliste (lagres i prosjektet i IFC-fila) ----------
    def revisjoner(self):
        import json as _json
        p = (self.f.by_type("IfcProject") or [None])[0]
        d = uel.get_pset(p, "ViddeArch_Revisjoner") if p else None
        try:
            return _json.loads((d or {}).get("Liste") or "[]")
        except Exception:
            return []

    def sett_revisjoner(self, liste):
        import json as _json

        def fn():
            p = self.f.by_type("IfcProject")[0]
            d = uel.get_pset(p, "ViddeArch_Revisjoner")
            ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=p, name="ViddeArch_Revisjoner")
            API("pset.edit_pset", self.f, pset=ps, properties={"Liste": _json.dumps(liste, ensure_ascii=False)})
            return {"revisjoner": liste}, set()
        return self.kjor(fn)[0]

    def _maallinje(self, a, b, plass):
        """Målelinje mellom a og b, forskjøvet til punktet plass. Teksten i mm."""
        a, b, plass = np.array(a[:2]), np.array(b[:2]), np.array(plass[:2])
        d = b - a
        L = np.linalg.norm(d)
        if L < 1e-6:
            return []
        u = d / L
        n = np.array([-u[1], u[0]])
        off = float((plass - a) @ n)
        a2, b2 = a + n * off, b + n * off
        prim = [
            {"t": "linje", "a": tuple(a2), "b": tuple(b2), "lag": "maal"},
            {"t": "linje", "a": tuple(a + n * np.sign(off) * 0.1 if off else a), "b": tuple(a2 + n * np.sign(off) * 0.1), "lag": "maal"},
            {"t": "linje", "a": tuple(b + n * np.sign(off) * 0.1 if off else b), "b": tuple(b2 + n * np.sign(off) * 0.1), "lag": "maal"},
            {"t": "strek", "p": tuple(a2), "lag": "maal"}, {"t": "strek", "p": tuple(b2), "lag": "maal"},
        ]
        midt = (a2 + b2) / 2
        vinkel = math.degrees(math.atan2(u[1], u[0]))
        if vinkel > 90 or vinkel <= -90:
            vinkel += 180
        prim.append({"t": "tekst", "p": tuple(midt), "tekst": str(int(round(L * 1000))), "h": 2.5, "lag": "maal", "vinkel": vinkel, "dy": -1.2})
        return prim

    def _automaal(self, nett, dekket):
        """Utvendige mål på alle fire sider: totalmål ytterst og en kjede med åpningene (vinduer og dører) innenfor."""
        prim = []
        minx, miny, maxx, maxy = dekket.bounds
        apn = []
        for eid, (klasse, v, f, el) in nett.items():
            if klasse.startswith("IfcDoor") or klasse.startswith("IfcWindow"):
                apn.append((v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max()))
        sider = (
            ("s", miny, -1, lambda o: abs(o[2] - miny) < 0.5, lambda o: (o[0], o[1]), minx, maxx),
            ("n", maxy, 1, lambda o: abs(o[3] - maxy) < 0.5, lambda o: (o[0], o[1]), minx, maxx),
            ("v", minx, -1, lambda o: abs(o[0] - minx) < 0.5, lambda o: (o[2], o[3]), miny, maxy),
            ("o", maxx, 1, lambda o: abs(o[1] - maxx) < 0.5, lambda o: (o[2], o[3]), miny, maxy),
        )
        for navn, kant, fortegn, nar, spenn, s0, s1 in sider:
            kjede = sorted({round(s0, 4), round(s1, 4)} | {round(x, 4) for o in apn if nar(o) for x in spenn(o) if s0 < x < s1})
            nivaer = ([(kjede, 0.8)] if len(kjede) > 2 else []) + [([s0, s1], 1.6 if len(kjede) > 2 else 0.8)]
            for liste, off in nivaer:
                for i in range(len(liste) - 1):
                    p, q = liste[i], liste[i + 1]
                    if navn in ("s", "n"):
                        prim += self._maallinje((p, kant), (q, kant), (p, kant + fortegn * off))
                    else:
                        prim += self._maallinje((kant, p), (kant, q), (kant + fortegn * off, p))
        return prim

    def lagre_annotasjon(self, etasje_id, art, punkter, tekst=None, hoyde=3.0, ekstra=None):
        e = self.etasje(etasje_id)

        def fn():
            a = API("root.create_entity", self.f, ifc_class="IfcAnnotation", name={"maal": "Mål", "sky": "Revisjonssky", "linje": "Linje", "bue": "Bue", "kote": "Kotemål", "nordpil": "Nordpil", "sone": "Fri sone", "skravur": "Skravur", "etikett": "Etikett"}.get(art, "Tekst"))
            a.ObjectType = {"maal": "DIMENSION", "sky": "REVISIONCLOUD", "linje": "DRAWING", "bue": "DRAWING", "kote": "LEVEL", "nordpil": "NORTHARROW"}.get(art, "TEXT")
            API("spatial.assign_container", self.f, relating_structure=e, products=[a])
            self._pset(a, "ViddeArch_Annotasjon", {"Art": art, "Punkter": ";".join(f"{p[0]:.4f},{p[1]:.4f}" for p in punkter),
                                                   "Tekst": tekst or "", "Hoyde": float(hoyde), **{k: str(v) for k, v in (ekstra or {}).items()}})
            return {"id": a.GlobalId}, set()
        return self.kjor(fn)[0]

    def annotasjoner(self, etasje_id):
        e = self.etasje(etasje_id)
        ut = []
        for a in [x for x in uel.get_decomposition(e) if x.is_a("IfcAnnotation")]:
            d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
            if d.get("Art"):
                ut.append({"id": a.GlobalId, "art": d.get("Art"), "punkter": [list(map(float, p.split(","))) for p in (d.get("Punkter") or "").split(";") if p],
                           "tekst": d.get("Tekst") or "", "hoyde": d.get("Hoyde")})
        return ut + self.akser()

    # ---------------------------------------------------------------- snitt og fasade
    def tegn_vertikal(self, p1, p2, dybde=50.0, kutt=True, navn="Snitt", klipp=False, sjikt=False):
        """Snitt (kutt=True) eller fasade langs linjen p1–p2, sett mot venstre side av linjen."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        p1, p2 = np.array(p1, float), np.array(p2, float)
        u2 = p2 - p1
        L = np.linalg.norm(u2)
        u = np.array([u2[0] / L, u2[1] / L, 0.0])
        se = np.array([-u[1], u[0], 0.0])  # synsretningen (inn i modellen)
        o = np.array([p1[0], p1[1], 0.0])
        elementer = [x for x in self.f.by_type("IfcProduct") if getattr(x, "Representation", None) and not x.is_a("IfcOpeningElement")
                     and not x.is_a("IfcSpace") and not x.is_a("IfcAnnotation") and not x.is_a("IfcSite")]
        nett = self._nett(elementer)
        prim = []
        def tilvis(q):
            q = np.asarray(q, float)
            if q.ndim == 1:
                return np.array([(q - o) @ u, q[2]])
            return np.stack([(q - o) @ u, q[:, 2]], axis=-1)

        def dyp(q):
            return (np.asarray(q, float) - o) @ se
        kuttfelt = []
        if kutt:
            for eid, (klasse, v, f, el) in nett.items():
                if len(f) == 0:
                    continue
                dd = dyp(v)
                if not (dd.min() < 0 < dd.max()):
                    continue
                seg = self._kuttsegmenter(v, f, se, float(se @ o))
                poly = self._polygoner([(tilvis(a), tilvis(b)) for a, b in seg])
                if poly is not None and not poly.is_empty:
                    kuttfelt.append((poly, klasse, el))
        # Bak kuttet: male fra bakerst til fremst (malerens metode), med hvite flater og kantlinjer
        bak = []
        for eid, (klasse, v, f, el) in nett.items():
            if len(f) == 0:
                continue
            dd = dyp(v)
            if dd.max() <= (0 if (kutt or klipp) else -1e9) or dd.min() > dybde:
                continue
            if klipp:
                lx = (v - o) @ u
                if lx.max() < 0.01 or lx.min() > L - 0.01 or dd.min() < -0.01:
                    continue
            p = v[f]
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            foran = (n @ se) < -1e-9
            tris = []
            for ti in np.nonzero(foran)[0]:
                tri = v[f[ti]]
                if kutt and (dyp(tri) < 0).any():
                    if (dyp(tri) < 0).all():
                        continue
                q = tilvis(tri)
                if abs((q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0])) > 1e-10:
                    tris.append(Polygon(q))
            if not tris:
                continue
            try:
                flate = unary_union(tris)
            except Exception:
                continue
            kanter = []
            for a, b in self._kanter(v, f):
                if kutt and (dyp(np.array([a, b])) < 0).any():
                    continue
                kanter.append((tuple(tilvis(a)), tuple(tilvis(b))))
            bak.append((float(np.median(dd)), flate, kanter, klasse))
        bak.sort(key=lambda x: -x[0])
        for _, flate, kanter, klasse in bak:
            for g in getattr(flate, "geoms", [flate]):
                if g.geom_type != "Polygon" or g.area < 1e-8:
                    continue
                prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [list(h.coords) for h in g.interiors], "fyll": "#ffffff", "lag": "projeksjon", "strek0": True})
            for a, b in kanter:
                prim.append({"t": "linje", "a": a, "b": b, "lag": "projeksjon"})
        for poly, klasse, el in kuttfelt:
            sj = self._sjikt_prim(el, poly, lambda q: o + u * q[0] + np.array([0.0, 0.0, q[1]]), el.GlobalId) if sjikt else None
            if sj:
                prim += sj
                continue
            for g in getattr(poly, "geoms", [poly]):
                prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [list(h.coords) for h in g.interiors], "fyll": _fyll(klasse), "lag": "kutt", "el": el.GlobalId})
        # Etasjehøyder (koter) til venstre
        alle = [pr for pr in prim if pr["t"] == "flate"]
        if alle:
            xs = [x for pr in alle for x, _ in pr["ytre"]]
            x0, x1 = min(xs), max(xs)
            try:
                pinfo = self.prosjektinfo()
            except Exception:
                pinfo = {"terreng": 0.0, "kote0": None}
            tz = float(pinfo.get("terreng") or 0.0)
            k0 = pinfo.get("kote0")
            # terreng: tykk linje med skravur-strek under, slik søknadstegninger viser bakken
            # bygget avbryter terrenglinjen der det står i bakken (ikke tegn over kuttet eller fasaden)
            under = [pr for pr in alle if min(y for _, y in pr["ytre"]) < tz - 1e-3]
            bx0 = min((min(x for x, _ in pr["ytre"]) for pr in under), default=None)
            bx1 = max((max(x for x, _ in pr["ytre"]) for pr in under), default=None)
            biter = [(x0 - 3, x1 + 3)] if bx0 is None else [(x0 - 3, bx0), (bx1, x1 + 3)]
            for xa0, xa1 in biter:
                if xa1 - xa0 < 1e-3:
                    continue
                prim.append({"t": "linje", "a": (xa0, tz), "b": (xa1, tz), "lag": "kutt"})
                for i in range(int((xa1 - xa0) / 0.4)):
                    xa = xa0 + 0.25 + i * 0.4
                    prim.append({"t": "linje", "a": (xa, tz), "b": (xa - 0.25, tz - 0.25), "lag": "skravur"})
            if not kutt and not klipp:
                # gesims og møne: høyeste vegg og høyeste tak, til høyre for fasaden
                zv = [float(v[:, 2].max()) for _, (kl, v, f, el) in nett.items() if len(f) and kl.startswith("IfcWall")]
                zt = [float(v[:, 2].max()) for _, (kl, v, f, el) in nett.items() if len(f) and (kl.startswith("IfcRoof") or (kl == "IfcSlab" and getattr(el, "PredefinedType", "") == "ROOF"))]
                merker = []
                if zv:
                    merker.append(("Gesims", max(zv)))
                if zt and max(zt) > (max(zv) if zv else -1e9) + 0.05:
                    merker.append(("Møne", max(zt)))
                merker.append(("Terreng", tz))
                for navn_, z in merker:
                    tekst = f"{navn_} {('+' if z >= 0 else '')}{z:.3f}".replace(".", ",")
                    if k0 is not None:
                        tekst += f"  (c+{z + float(k0):.2f})".replace(".", ",")
                    prim.append({"t": "linje", "a": (x1 + 0.6, z), "b": (x1 + 2.5, z), "lag": "maal"})
                    prim.append({"t": "kotemerke", "p": (x1 + 2.0, z), "lag": "maal"})
                    prim.append({"t": "tekst", "p": (x1 + 2.6, z), "tekst": tekst, "h": 2.5, "lag": "maal", "anker": "start", "dy": -1.0})
            for s in self.etasjer():
                y = s["kote"]
                prim.append({"t": "linje", "a": (x0 - 2.5, y), "b": (x0 - 0.6, y), "lag": "maal"})
                prim.append({"t": "kotemerke", "p": (x0 - 2.0, y), "lag": "maal"})
                prim.append({"t": "tekst", "p": (x0 - 2.6, y), "tekst": f"{s['navn']}  {('+' if y >= 0 else '')}{y:.3f}".replace(".", ","), "h": 2.5, "lag": "maal", "anker": "end", "dy": -1.0})
        if klipp:
            prim = self._klipp_x(prim, 0.0, float(L))
            prim += self._oppriss_ramme(float(L), klipp)
        return {"prim": prim, "navn": navn, "type": "snitt" if kutt else ("oppriss" if klipp else "fasade")}

    def _oppriss_ramme(self, L, info):
        """Romrammen (snittet av vegger, gulv og himling) med mål og overflatene til rommet."""
        if not isinstance(info, dict):
            return []
        z0, H = info["kote"], info["hoyde"]
        ramme = [((0, z0), (L, z0)), ((L, z0), (L, z0 + H)), ((L, z0 + H), (0, z0 + H)), ((0, z0 + H), (0, z0))]
        prim = [{"t": "linje", "a": a, "b": b, "lag": "kutt"} for a, b in ramme]
        prim += self._maallinje((0, z0), (L, z0), (0, z0 - 0.45))
        prim += self._maallinje((L, z0), (L, z0 + H), (L + 0.45, z0))
        o = info.get("overflater") or {}
        tekst = [f"{t}: {o[k]}" for k, t in (("vegg", "Vegg"), ("gulv", "Gulv"), ("himling", "Himling"), ("list", "List")) if o.get(k)]
        for i, t in enumerate(tekst):
            prim.append({"t": "tekst", "p": (0.0, z0 - 0.9 - i * 0.28), "tekst": t, "h": 2.2, "lag": "tekst", "anker": "start"})
        return prim

    @staticmethod
    def _klipp_x(prim, x0, x1):
        """Klipper tegningen til bredden x0–x1 (brukes for interiøroppriss)."""
        from shapely.geometry import box, LineString, Polygon
        b = box(x0, -1e6, x1, 1e6)
        ut = []
        for p in prim:
            try:
                if p["t"] == "linje":
                    g = LineString([p["a"], p["b"]]).intersection(b)
                    for s in getattr(g, "geoms", [g]):
                        if s.geom_type == "LineString" and s.length > 1e-6:
                            c = list(s.coords)
                            ut.append({**p, "a": c[0], "b": c[-1]})
                elif p["t"] == "flate":
                    g = Polygon(p["ytre"], p.get("hull") or []).intersection(b)
                    for s in getattr(g, "geoms", [g]):
                        if s.geom_type == "Polygon" and s.area > 1e-8:
                            ut.append({**p, "ytre": list(s.exterior.coords), "hull": [list(h.coords) for h in s.interiors]})
                elif "p" in p and isinstance(p["p"], (list, tuple)) and len(p["p"]) == 2 and not isinstance(p["p"][0], (list, tuple)):
                    if x0 - 1 <= p["p"][0] <= x1 + 1:
                        ut.append(p)
                else:
                    ut.append(p)
            except Exception:
                ut.append(p)
        return ut

    def fasader(self):
        """De fire fasadene ut fra modellens utstrekning (sett fra nord, sør, øst og vest)."""
        v_alle = []
        for w in self.f.by_type("IfcWall")[:2000]:
            a = self._vegg_akse(w)
            if a:
                v_alle += [a[0][:2], a[1][:2]]
        if not v_alle:
            return []
        v = np.array(v_alle)
        x0, y0 = v.min(0) - 3
        x1, y1 = v.max(0) + 3
        return [
            {"id": "fasade-s", "navn": "Fasade sør", "p1": [x0, y0], "p2": [x1, y0]},
            {"id": "fasade-n", "navn": "Fasade nord", "p1": [x1, y1], "p2": [x0, y1]},
            {"id": "fasade-o", "navn": "Fasade øst", "p1": [x1, y0], "p2": [x1, y1]},
            {"id": "fasade-v", "navn": "Fasade vest", "p1": [x0, y1], "p2": [x0, y0]},
        ]

    def lagre_snitt(self, navn, p1, p2, dybde=50.0):
        def fn():
            a = API("root.create_entity", self.f, ifc_class="IfcAnnotation", name=navn)
            a.ObjectType = "DRAWING"
            prosjekt = self.f.by_type("IfcProject")[0]
            try:
                API("aggregate.assign_object", self.f, relating_object=(self.f.by_type("IfcSite") or [prosjekt])[0], products=[a])
            except Exception:
                pass
            self._pset(a, "ViddeArch_Snitt", {"P1": f"{p1[0]:.4f},{p1[1]:.4f}", "P2": f"{p2[0]:.4f},{p2[1]:.4f}", "Dybde": float(dybde)})
            return {"id": a.GlobalId}, set()
        return self.kjor(fn)[0]

    def snitt(self):
        ut = []
        for a in self.alle("IfcAnnotation"):
            d = uel.get_pset(a, "ViddeArch_Snitt")
            if d:
                ut.append({"id": a.GlobalId, "navn": a.Name or "Snitt", "p1": list(map(float, d["P1"].split(","))),
                           "p2": list(map(float, d["P2"].split(","))), "dybde": float(d.get("Dybde") or 50)})
        return ut

    def tegninger(self):
        """Alle tegninger i prosjektet: én plan per etasje, fire fasader og de lagrede snittene."""
        ut = [{"id": "plan-" + s["id"], "type": "plan", "navn": f"Plan – {s['navn']}", "etasje": s["id"]} for s in self.etasjer()]
        ut += [{**x, "type": "fasade"} for x in self.fasader()]
        ut += [{**x, "id": "snitt-" + x["id"], "snittId": x["id"], "type": "snitt"} for x in self.snitt()]
        try:
            ut += self.oppriss_defs()
        except Exception:
            pass
        return ut

    def tegn(self, def_):
        # sjikt: «auto» = med lagoppbygging i 1:50 og mer detaljert, forenklet fyll i 1:100 og 1:200 (som ArchiCAD sin modellvisning)
        sj = def_.get("sjikt", "auto")
        sjikt = sj is True or sj == "alltid" or (sj == "auto" and float(def_.get("skala") or 100) <= 50)
        if def_["type"] == "plan":
            return self.tegn_plan(def_["etasje"], def_.get("kutt", 1.2), def_.get("automaal", True), def_.get("renovering", ""), sjikt=sjikt)
        if def_["type"] == "oppriss":
            sp = self.f.by_guid(def_["rom"])
            _, kote, H = self._rom_polygon(sp)
            info = {"kote": kote, "hoyde": H, "overflater": self.overflater(sp)}
            return self.tegn_vertikal(def_["p1"], def_["p2"], def_.get("dybde", 8.0), kutt=False, navn=def_.get("navn", ""), klipp=info, sjikt=sjikt)
        return self.tegn_vertikal(def_["p1"], def_["p2"], def_.get("dybde", 50.0), kutt=def_["type"] == "snitt", navn=def_.get("navn", ""), sjikt=sjikt)

    # ---------------------------------------------------------------- SVG
    @staticmethod
    def _grenser(prim):
        xs, ys = [], []
        for p in prim:
            if p["t"] == "flate":
                for x, y in p["ytre"]:
                    xs.append(x); ys.append(y)
            elif p["t"] == "linje":
                xs += [p["a"][0], p["b"][0]]; ys += [p["a"][1], p["b"][1]]
            elif p["t"] in ("sirkel", "bue"):
                xs += [p["p"][0] - p["r"], p["p"][0] + p["r"]]; ys += [p["p"][1] - p["r"], p["p"][1] + p["r"]]
        if not xs:
            return (0, 0, 1, 1)
        return (min(xs), min(ys), max(xs), max(ys))

    def svg_tegning(self, prim, skala, ox, oy, mork=False):
        """Primitivene som SVG-elementer på papiret (mm). (ox, oy) = papirpunktet for modellens origo. y vendes."""
        k = 1000.0 / skala  # meter -> mm på papiret
        X = lambda x: ox + x * k
        Y = lambda y: oy - y * k
        ut = []
        farge = "#111"
        for p in prim:
            w = STREK.get(p.get("lag"), 0.18)
            if p["t"] == "flate":
                d = "M" + "L".join(f"{X(x):.3f},{Y(y):.3f}" for x, y in p["ytre"]) + "Z"
                for h in p.get("hull") or []:
                    d += "M" + "L".join(f"{X(x):.3f},{Y(y):.3f}" for x, y in h) + "Z"
                fyll = p.get("fyll") or "none"
                strek = "none" if p.get("strek0") else farge
                st = ' stroke-dasharray="1.6 1"' if p.get("stiplet") else ""
                ut.append(f'<path d="{d}" fill="{fyll}" fill-rule="evenodd" stroke="{strek}" stroke-width="{w}" stroke-linejoin="round"{st}/>')
            elif p["t"] == "linje":
                st = ' stroke-dasharray="1.6 1"' if p.get("stiplet") else ""
                ut.append(f'<line x1="{X(p["a"][0]):.3f}" y1="{Y(p["a"][1]):.3f}" x2="{X(p["b"][0]):.3f}" y2="{Y(p["b"][1]):.3f}" stroke="{farge}" stroke-width="{w}" stroke-linecap="round"{st}/>')
            elif p["t"] == "sirkel" and p.get("stiplet"):
                ut.append(f'<circle cx="{X(p["p"][0]):.3f}" cy="{Y(p["p"][1]):.3f}" r="{p["r"] * k:.3f}" fill="none" stroke="{farge}" stroke-width="{w}" stroke-dasharray="1.6 1"/>')
            elif p["t"] == "sirkel":
                ut.append(f'<circle cx="{X(p["p"][0]):.3f}" cy="{Y(p["p"][1]):.3f}" r="{p["r"] * k:.3f}" fill="none" stroke="{farge}" stroke-width="{w}"/>')
            elif p["t"] == "bue":
                r = p["r"] * k
                a0, a1 = math.radians(p["fra"]), math.radians(p["til"])
                x0, y0 = X(p["p"][0]) + r * math.cos(a0), Y(p["p"][1]) - r * math.sin(a0)
                x1, y1 = X(p["p"][0]) + r * math.cos(a1), Y(p["p"][1]) - r * math.sin(a1)
                ut.append(f'<path d="M{x0:.3f},{y0:.3f} A{r:.3f},{r:.3f} 0 0 0 {x1:.3f},{y1:.3f}" fill="none" stroke="{farge}" stroke-width="{w}"/>')
            elif p["t"] == "bue3":
                (a, m, b) = p["p"]
                ut.append(f'<path d="M{X(a[0]):.3f},{Y(a[1]):.3f} Q{X(2 * m[0] - (a[0] + b[0]) / 2):.3f},{Y(2 * m[1] - (a[1] + b[1]) / 2):.3f} {X(b[0]):.3f},{Y(b[1]):.3f}" fill="none" stroke="{farge}" stroke-width="{w}"/>')
            elif p["t"] == "strek":
                x, y = X(p["p"][0]), Y(p["p"][1])
                ut.append(f'<line x1="{x - 1:.3f}" y1="{y + 1:.3f}" x2="{x + 1:.3f}" y2="{y - 1:.3f}" stroke="{farge}" stroke-width="0.35"/>')
            elif p["t"] == "kotemerke":
                x, y = X(p["p"][0]), Y(p["p"][1])
                ut.append(f'<path d="M{x - 1.5:.3f},{y - 2.5:.3f}L{x + 1.5:.3f},{y - 2.5:.3f}L{x:.3f},{y:.3f}Z" fill="{farge}"/>')
            elif p["t"] == "tekst":
                x, y = X(p["p"][0]), Y(p["p"][1]) + float(p.get("dy", 0))
                anker = {"start": "start", "end": "end"}.get(p.get("anker"), "middle")
                rot = f' transform="rotate({-p.get("vinkel", 0):.2f} {x:.3f} {Y(p["p"][1]):.3f})"' if p.get("vinkel") else ""
                if p.get("ramme"):
                    h = float(p.get("h", 2.5)); bw = len(str(p["tekst"])) * h * 0.62 + 1.6
                    ut.append(f'<rect x="{x - bw / 2:.3f}" y="{y - h * 0.75:.3f}" width="{bw:.3f}" height="{h * 1.5:.3f}" rx="0.4" fill="#fff" stroke="{farge}" stroke-width="0.18"/>')
                    ut.append(f'<text x="{x:.3f}" y="{y:.3f}" font-size="{h}" text-anchor="middle" dominant-baseline="central" fill="{farge}">{html.escape(str(p["tekst"]))}</text>')
                    continue
                ut.append(f'<text x="{x:.3f}" y="{y:.3f}" font-size="{p.get("h", 2.5)}" text-anchor="{anker}" fill="{farge}"{rot}>{html.escape(str(p["tekst"]))}</text>')
        return "\n".join(ut)

    def svg_ark(self, tegning, skala=100, format="A3", felt=None):
        """Et helt ark: ramme, tittelfelt og tegningen sentrert i ledig område."""
        felt = felt or {}
        W, H = ARK.get(format, ARK["A3"])
        prim = tegning["prim"]
        x0, y0, x1, y1 = self._grenser(prim)
        k = 1000.0 / skala
        tb_w = 180
        _fylt = any(felt.get(k) for k in ("tiltak", "adresse", "gnrbnr", "tiltakshaver", "ansvarlig", "vedlegg"))
        tb_h = 10.5 * (6 if _fylt else 4)
        venstre, marg = 20, 10
        _revs = felt.get("revisjoner")
        if _revs is None and self.f is not None:
            _revs = self.revisjoner()
        rev_h = (4.5 * (min(4, len(_revs)) + 1) + 1) if _revs else 0
        fri_w, fri_h = W - venstre - marg, H - 2 * marg - tb_h - 4 - rev_h
        tw, th = (x1 - x0) * k, (y1 - y0) * k
        ox = venstre + (fri_w - tw) / 2 - x0 * k
        oy = marg + (fri_h - th) / 2 + y1 * k
        dato = felt.get("dato") or datetime.date.today().strftime("%d.%m.%Y")
        rev = felt.get("revisjon") or ((self.revisjoner() or [{}])[-1].get("rev", "") if self.f is not None else "")
        rader = [
            ("Prosjekt", felt.get("prosjekt") or (self.f.by_type("IfcProject")[0].Name or "")),
            ("Tegning", felt.get("tegning") or tegning.get("navn", "")),
            ("Tiltakets art", felt.get("tiltak") or ""), ("Adresse", " · ".join(x for x in (felt.get("adresse"), felt.get("gnrbnr")) if x)),
            ("Tiltakshaver", felt.get("tiltakshaver") or ""), ("Ansvarlig foretak", felt.get("ansvarlig") or felt.get("firma") or ""),
            ("Tegningsnr.", felt.get("nummer") or ""), ("Målestokk", f"1:{int(skala)} ({format})"),
            ("Dato", dato), ("Rev.", rev),
            ("Tegnet", felt.get("tegnet") or ""), ("Vedleggsnr.", felt.get("vedlegg") or ""),
        ]
        # tomme felt for søknad tas bare med når noen av dem er fylt ut, ellers holdes tittelfeltet kompakt
        if not any(v for k, v in rader[2:6]) and not rader[11][1]:
            rader = [r for i, r in enumerate(rader) if i not in (2, 3, 4, 5, 11)] + [("Firma", felt.get("firma") or "")]
        rad_h = 10.5
        tb_h = rad_h * math.ceil(len(rader) / 2)
        tx, ty = W - marg - tb_w, H - marg - tb_h
        tb = [f'<rect x="{tx}" y="{ty}" width="{tb_w}" height="{tb_h}" fill="#fff" stroke="#111" stroke-width="0.35"/>']
        kol = [tx, tx + 90]
        for i, (k_, v_) in enumerate(rader):
            c, r = i % 2, i // 2
            x, y = kol[c], ty + r * rad_h
            tb.append(f'<rect x="{x}" y="{y}" width="90" height="{rad_h}" fill="none" stroke="#111" stroke-width="0.18"/>')
            tb.append(f'<text x="{x + 1.5}" y="{y + 3}" font-size="1.8" fill="#555">{html.escape(k_)}</text>')
            tekst = str(v_)
            st = 3.2 if len(tekst) < 44 else 2.4
            tb.append(f'<text x="{x + 1.5}" y="{y + 8.2}" font-size="{st}" fill="#111">{html.escape(tekst[:64])}</text>')
        if _revs:
            vis = _revs[-4:]
            rh = 4.5
            ry = ty - rh * (len(vis) + 1) - 1
            tb.append(f'<rect x="{tx}" y="{ry}" width="{tb_w}" height="{rh * (len(vis) + 1)}" fill="#fff" stroke="#111" stroke-width="0.25"/>')
            for k_, x_ in (("Rev.", 1.5), ("Dato", 14), ("Beskrivelse", 38), ("Sign.", 160)):
                tb.append(f'<text x="{tx + x_}" y="{ry + 3.2}" font-size="1.8" fill="#555">{k_}</text>')
            for i, r in enumerate(reversed(vis)):
                y = ry + rh * (i + 1)
                tb.append(f'<line x1="{tx}" y1="{y}" x2="{tx + tb_w}" y2="{y}" stroke="#111" stroke-width="0.15"/>')
                for v_, x_ in ((r.get("rev", ""), 1.5), (r.get("dato", ""), 14), (r.get("tekst", ""), 38), (r.get("sign", ""), 160)):
                    tb.append(f'<text x="{tx + x_}" y="{y + 3.3}" font-size="2.4" fill="#111">{html.escape(str(v_))[:70]}</text>')
        if felt.get("logo"):
            tb.append(f'<image href="{html.escape(felt["logo"])}" x="{tx - 52}" y="{ty + 2}" width="48" height="{tb_h - 4}" preserveAspectRatio="xMidYMid meet"/>')
        innhold = self.svg_tegning(prim, skala, ox, oy)
        # nordpil på planer (sann nord fra prosjektinformasjonen), øverst til høyre i tegnefeltet
        if tegning.get("type") == "plan" and not any(p.get("t") == "nordpil" for p in prim):
            try:
                nv = float(self.prosjektinfo().get("nordvinkel") or 0) if self.f is not None else 0.0
            except Exception:
                nv = 0.0
            nx, ny = W - marg - 14, marg + 16
            innhold += (f'<g transform="rotate({-nv:.2f} {nx} {ny})"><circle cx="{nx}" cy="{ny}" r="7" fill="none" stroke="#111" stroke-width="0.3"/>'
                        f'<path d="M{nx},{ny - 6.5} L{nx + 2.6},{ny + 4} L{nx},{ny + 2.4} L{nx - 2.6},{ny + 4} Z" fill="#111"/>'
                        f'<text x="{nx}" y="{ny - 8.2}" font-size="3" text-anchor="middle" fill="#111">N</text></g>')
        # målestokklinje
        ml = 5 * k  # 5 meter
        sk = [f'<g font-size="2" fill="#111"><rect x="{venstre}" y="{H - marg - 6}" width="{ml}" height="1.5" fill="none" stroke="#111" stroke-width="0.25"/>'
              f'<rect x="{venstre}" y="{H - marg - 6}" width="{ml / 5}" height="1.5" fill="#111"/>'
              f'<rect x="{venstre + 2 * ml / 5}" y="{H - marg - 6}" width="{ml / 5}" height="1.5" fill="#111"/>'
              f'<rect x="{venstre + 4 * ml / 5}" y="{H - marg - 6}" width="{ml / 5}" height="1.5" fill="#111"/>'
              f'<text x="{venstre}" y="{H - marg - 7}">0</text><text x="{venstre + ml}" y="{H - marg - 7}" text-anchor="middle">5 m</text></g>']
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" '
                f'font-family="Inter, DejaVu Sans, sans-serif">'
                f'<rect width="{W}" height="{H}" fill="#fff"/>'
                f'<rect x="{venstre}" y="{marg}" width="{W - venstre - marg}" height="{H - 2 * marg}" fill="none" stroke="#111" stroke-width="0.5"/>'
                f'<g>{innhold}</g>{"".join(sk)}{"".join(tb)}</svg>')

    # ---------------------------------------------------------------- DXF og DWG
    def dxf(self, prim, sti, skala=100):
        """Skriver primitivene som DXF (AutoCAD 2000) med ezdxf, 1:1 i millimeter, med egne lag.
        Teksthøyden settes for målestokken, så teksten blir like stor på papiret som i PDF-en."""
        import ezdxf
        doc = ezdxf.new("R2000", setup=True)
        doc.units = 4  # millimeter
        for navn, farge in {"KUTT": 7, "PROJEKSJON": 8, "ROM": 5, "SYMBOL": 3, "MAAL": 1, "TEKST": 7, "ELEKTRO": 4, "VVS": 140, "REV": 1, "AKSE": 1, "SONE": 3, "SKRAVUR": 8}.items():
            if navn not in doc.layers:
                doc.layers.add(navn, color=farge)
        msp = doc.modelspace()
        mm = lambda q: (float(q[0]) * 1000.0, float(q[1]) * 1000.0)
        for p in prim:
            lag = {"dxfattribs": {"layer": (p.get("lag") or "projeksjon").upper()}}
            if p["t"] == "linje":
                if p.get("stiplet"):
                    msp.add_line(mm(p["a"]), mm(p["b"]), dxfattribs={**lag["dxfattribs"], "linetype": "DASHED", "ltscale": skala / 100})
                else:
                    msp.add_line(mm(p["a"]), mm(p["b"]), **lag)
            elif p["t"] == "sirkel":
                msp.add_circle(mm(p["p"]), p["r"] * 1000.0, **lag)
            elif p["t"] == "bue":
                msp.add_arc(mm(p["p"]), p["r"] * 1000.0, p["fra"], p["til"], **lag)
            elif p["t"] == "flate":
                ringer = [p["ytre"]] + list(p.get("hull") or [])
                for ring in ringer:
                    msp.add_lwpolyline([mm(q) for q in ring], close=True, **lag)
                if p.get("fyll") and p.get("lag") == "kutt":
                    h = msp.add_hatch(color=8, **lag)
                    for i, ring in enumerate(ringer):
                        h.paths.add_polyline_path([mm(q) for q in ring], is_closed=True, flags=1 if i == 0 else 0)
            elif p["t"] == "bue3":
                a, m, b = (mm(q) for q in p["p"])
                msp.add_lwpolyline([a, m, b], **lag)
            elif p["t"] == "strek":
                x, y = mm(p["p"])
                d = 1.0 * skala
                msp.add_line((x - d, y - d), (x + d, y + d), **lag)
            elif p["t"] == "kotemerke":
                x, y = mm(p["p"])
                d = 1.5 * skala
                msp.add_lwpolyline([(x - d, y + 2.5 / 1.5 * d), (x + d, y + 2.5 / 1.5 * d), (x, y)], close=True, **lag)
            elif p["t"] == "tekst":
                h = float(p.get("h", 2.5)) * skala
                x, y = mm(p["p"])
                y -= float(p.get("dy", 0)) * skala
                t = msp.add_text(str(p["tekst"]), height=h, rotation=float(p.get("vinkel", 0)), **lag)
                from ezdxf.enums import TextEntityAlignment
                t.set_placement((x, y), align={"start": TextEntityAlignment.LEFT, "end": TextEntityAlignment.RIGHT}.get(p.get("anker"), TextEntityAlignment.CENTER))
        doc.saveas(sti)
        return sti

    @staticmethod
    def dxf2dwg_sti():
        her = os.path.dirname(os.path.abspath(__file__))
        for kandidat in (os.path.join(her, "..", "bin", "dxf2dwg"), os.path.join(her, "bin", "dxf2dwg"), shutil.which("dxf2dwg") or ""):
            if kandidat and os.path.exists(kandidat):
                return kandidat
        return None

    def dwg(self, prim, sti, skala=100):
        verktoy = self.dxf2dwg_sti()
        if not verktoy:
            raise ValueError("DWG-eksport er ikke tilgjengelig i denne installasjonen (dxf2dwg mangler)")
        tmp = tempfile.mkdtemp()
        dxf = os.path.join(tmp, "tegning.dxf")
        self.dxf(prim, dxf, skala)
        if os.path.exists(sti):
            os.remove(sti)
        r = subprocess.run([verktoy, "-y", "--as", "r2000", "-o", sti, dxf], capture_output=True, text=True, timeout=120)
        if not os.path.exists(sti):
            raise ValueError("DWG-eksporten feilet: " + (r.stderr or r.stdout)[-400:])
        return sti


class Underlag:
    def underlag(self, sti):
        """Leser et underlag. DWG/DXF gir linjestykker i meter (b64 Float32: x1,y1,x2,y2 …). PDF gis tilbake som fil (b64)."""
        import base64
        ext = os.path.splitext(sti)[1].lower()
        if ext == ".pdf":
            with open(sti, "rb") as fh:
                return {"type": "pdf", "data": base64.b64encode(fh.read()).decode("ascii")}
        dxf = sti
        if ext == ".dwg":
            her = os.path.dirname(os.path.abspath(__file__))
            verktoy = next((k for k in (os.path.join(her, "..", "bin", "dwg2dxf"), shutil.which("dwg2dxf") or "") if k and os.path.exists(k)), None)
            if not verktoy:
                raise ValueError("DWG-underlag er ikke tilgjengelig i denne installasjonen (dwg2dxf mangler)")
            dxf = os.path.join(tempfile.mkdtemp(), "underlag.dxf")
            subprocess.run([verktoy, "-y", "-o", dxf, sti], capture_output=True, timeout=180)
            if not os.path.exists(dxf):
                raise ValueError("Kunne ikke lese DWG-fila")
        import ezdxf
        from ezdxf import recover
        try:
            doc = ezdxf.readfile(dxf)
        except Exception:
            doc, _ = recover.readfile(dxf)
        enhet = {1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0}.get(doc.header.get("$INSUNITS", 4), 0.001)
        seg = []

        def legg(pts):
            for a, b in zip(pts[:-1], pts[1:]):
                seg.extend([a[0] * enhet, a[1] * enhet, b[0] * enhet, b[1] * enhet])

        def les(enheter, dybde=0):
            for e in enheter:
                t = e.dxftype()
                try:
                    if t == "LINE":
                        legg([e.dxf.start, e.dxf.end])
                    elif t in ("LWPOLYLINE", "POLYLINE"):
                        pts = [tuple(p[:2]) for p in (e.get_points("xy") if t == "LWPOLYLINE" else [v.dxf.location for v in e.vertices])]
                        if e.closed and pts:
                            pts.append(pts[0])
                        legg(pts)
                    elif t in ("ARC", "CIRCLE", "ELLIPSE", "SPLINE"):
                        legg([tuple(p[:2]) for p in e.flattening(0.01 / enhet)])
                    elif t == "INSERT" and dybde < 4:
                        les(e.virtual_entities(), dybde + 1)
                except Exception:
                    continue
                if len(seg) > 4_000_000:
                    return
        les(doc.modelspace())
        return {"type": "linjer", "v": b64(seg, np.float32), "antall": len(seg) // 4}
