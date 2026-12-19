# ViddeArch – steg 3: tegninger fra modellen (plan, snitt, fasade), mål og tekst, ark med tittelfelt,
# og utskrift som SVG (til PDF i skjermbildet) og DXF (egen skriver).
# Alle mål i modellen er meter. Tegningene lages som en liste med enkle tegneelementer (primitiver),
# og de samme primitivene skrives både til SVG og DXF, så utskriftene alltid er like.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import datetime
import html
import json
import math
import uuid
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
STREK = {"snittlinje": 0.18, "snittmerke": 0.7, "sjikt": 0.13, "kutt": 0.5, "projeksjon": 0.18, "skjult": 0.13, "rom": 0.13, "symbol": 0.18, "maal": 0.13, "ramme": 0.35, "tekst": 0.18, "elektro": 0.25, "vvs": 0.25, "rev": 0.35, "akse": 0.18, "sone": 0.25, "skravur": 0.1}
ARK = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}
FYLL_KUTT = {"IfcWall": "#4a4f5c", "IfcColumn": "#4a4f5c", "IfcChimney": "#4a4f5c", "IfcSlab": "#9aa0ad", "IfcRoof": "#9aa0ad", "IfcBeam": "#7d8391",
             "IfcStair": "#c9ccd4", "IfcDoor": "#ffffff", "IfcWindow": "#ffffff"}
def _terreng(el):
    """Terrenget (ikke trær, busker og andre landskapsobjekter, som også er IfcGeographicElement)."""
    return el.is_a("IfcGeographicElement") and (bool(uel.get_pset(el, "ViddeArch_Terreng")) or getattr(el, "PredefinedType", None) == "TERRAIN")


UTEN_KUTT = ("IfcSpace", "IfcOpeningElement", "IfcAnnotation", "IfcSite", "IfcGrid", "IfcVirtualElement", "IfcGeographicElement", "IfcReinforcingBar")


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
        self._nett_mat = {}
        if not elementer:
            return ut

        def mat(el, g):
            try:
                mats = []
                for m in g.materials:
                    d_ = m.diffuse
                    try:
                        rgb = [d_.r(), d_.g(), d_.b()]
                    except Exception:
                        rgb = list(d_) if d_ else [0.8, 0.8, 0.8]
                    tr = float(m.transparency) if getattr(m, "has_transparency", False) else 0.0
                    mats.append({"farge": rgb, "gjennomsiktig": tr if math.isfinite(tr) else 0.0, "navn": self._stilnavn(m.name) if hasattr(self, "_stilnavn") else m.name})
                if hasattr(self, "_bruk_farger"):
                    mats = self._bruk_farger(el, mats)
                self._nett_mat[el.id()] = (np.asarray(g.material_ids, int), mats)
            except Exception:
                pass
        try:
            it = ifcopenshell.geom.iterator(s, self.f, max(1, (os.cpu_count() or 2) - 1), include=elementer)
            if it.initialize():
                while True:
                    sh = it.get()
                    el = self.f.by_id(sh.id)
                    g = sh.geometry
                    ut[el.id()] = (el.is_a(), np.asarray(g.verts, float).reshape(-1, 3), np.asarray(g.faces, int).reshape(-1, 3), el)
                    mat(el, g)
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

    def _utsparing_plan(self, elementer, zc):
        """Utsparinger og nisjer i vegger som ikke treffes av kuttplanet: omrisset stiplet med kryss – under kuttet
        som skjult linje, over kuttet strek-prikk."""
        from shapely.geometry import MultiPoint
        prim = []
        for w in elementer:
            for rel in getattr(w, "HasOpenings", []) or []:
                o = rel.RelatedOpeningElement
                if not uel.get_pset(o, "ViddeArch_Utsparing"):
                    continue
                mh = self._mesh(o)
                if not mh:
                    continue
                v = mh[0]
                z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
                if z0 < zc < z1:
                    continue  # kuttet: vises allerede som åpning i veggen
                fot = MultiPoint([tuple(q) for q in v[:, :2]]).minimum_rotated_rectangle
                if fot.geom_type != "Polygon":
                    continue
                c = list(fot.exterior.coords)
                over = z0 >= zc
                for a, b in zip(c, c[1:]):
                    prim.append({"t": "linje", "a": a, "b": b, "lag": "skjult", "stiplet": not over, "strekprikk": over, "el": o.GlobalId})
                prim.append({"t": "linje", "a": c[0], "b": c[2], "lag": "skjult", "el": o.GlobalId})
                prim.append({"t": "linje", "a": c[1], "b": c[3], "lag": "skjult", "el": o.GlobalId})
        return prim

    def _uten_operatorer(self, t):
        """Skjulte operatorer fra bolske operasjoner tegnes ikke."""
        ops = {x.GlobalId for x in self.f.by_type("IfcBuildingElementProxy") if (getattr(x, "ObjectType", None) or "") == "OPERATOR"}
        if not ops or not isinstance(t, dict) or "prim" not in t:
            return t
        return {**t, "prim": [q for q in t["prim"] if q.get("el") not in ops]}

    def _tegn_plan(self, etasje_id, kutt=1.2, automaal=True, uten_anno=False, sjikt=False):
        return self._uten_operatorer(self._tegn_plan_alle(etasje_id, kutt, automaal, uten_anno, sjikt))

    def _tegn_plan_alle(self, etasje_id, kutt=1.2, automaal=True, uten_anno=False, sjikt=False):
        from shapely.geometry import LineString, Polygon
        from shapely.ops import unary_union
        e = self.etasje(etasje_id)
        kote = self.etasje_kote(e)
        zc = kote + float(kutt)
        prim = []
        elementer = [x for x in uel.get_decomposition(e) if x.is_a("IfcProduct") and getattr(x, "Representation", None)
                     and not x.is_a("IfcOpeningElement") and not x.is_a("IfcAnnotation") and not x.is_a("IfcVirtualElement") and not self.skjult_lag(x) and not self.rammedel_skjult_2d(x)]
        nett = self._nett(elementer)
        kuttfelt = []
        veggkutt = []
        rammekutt = []
        for eid, (klasse, v, f, el) in nett.items():
            if klasse in UTEN_KUTT or len(f) == 0 or self.er_elektro(el) or self.er_vvs(el) or self.er_trapp_lop(el):
                continue
            zmin, zmax = v[:, 2].min(), v[:, 2].max()
            if zmin < zc < zmax:
                seg = self._kuttsegmenter(v, f, np.array([0, 0, 1.0]), zc)
                poly = self._polygoner([(a[:2], b[:2]) for a, b in seg])
                if poly is not None and not poly.is_empty:
                    kuttfelt.append(poly)
                    if hasattr(self, "_rammesamling") and self._rammesamling(el) is not None:
                        rammekutt.append((el, poly))  # tegnes over veggsjiktene, ellers dekker sjiktfyllet dem
                        continue
                    if sjikt and el.is_a("IfcWall") and self._lag_bruk(el) is not None:
                        veggkutt.append((el, poly, lambda q, zc=zc: np.array([q[0], q[1], zc]), el.GlobalId))
                        continue
                    sj = self._sjikt_prim(el, poly, lambda q, zc=zc: np.array([q[0], q[1], zc]), el.GlobalId) if sjikt else None
                    if sj:
                        prim += sj
                        continue
                    for g in getattr(poly, "geoms", [poly]):
                        prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [list(h.coords) for h in g.interiors],
                                     "fyll": _fyll(klasse), "lag": "kutt", "el": el.GlobalId})
        if veggkutt:
            # vegger med lagoppbygging tegnes samlet, så skjøtene får sjiktprioritet (kjernen går gjennom, kledningen rundt)
            try:
                sj = self._sjikt_vegger(veggkutt)
            except Exception:
                sj = None
            if sj is None:
                sj = []
                for el, poly, P3, gid in veggkutt:
                    sj += self._sjikt_prim(el, poly, P3, gid) or []
            prim += sj
        # kuttet trevirke (stendere, sviller): treflate med kryss, som vanlig for gjennomskåret virke
        for el, poly in rammekutt:
            for g in getattr(poly, "geoms", [poly]):
                if g.geom_type != "Polygon":
                    continue
                prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [], "fyll": "#e8cfa4", "lag": "sjikt", "el": el.GlobalId})
                x0, y0, x1, y1 = g.bounds
                if min(x1 - x0, y1 - y0) > 0.02 and max(x1 - x0, y1 - y0) < 0.6:
                    prim.append({"t": "linje", "a": (x0, y0), "b": (x1, y1), "lag": "skravur", "el": el.GlobalId})
                    prim.append({"t": "linje", "a": (x0, y1), "b": (x1, y0), "lag": "skravur", "el": el.GlobalId})
        # elementnumre (V1, V2 …) ved veggene når stenderverket vises, så de kan kobles til elementtegningene
        if rammekutt and hasattr(self, "elementnummer"):
            try:
                nr = self.elementnummer()
                vv = [x for x in elementer if x.is_a("IfcWall") and x.GlobalId in nr]
                akser = {w.GlobalId: self._vegg_akse(w) for w in vv}
                midt_ = [(np.asarray(a[0][:2], float) + np.asarray(a[1][:2], float)) / 2 for a in akser.values() if a]
                sentrum_ = np.mean(midt_, axis=0) if midt_ else np.zeros(2)
                for w in vv:
                    a = akser[w.GlobalId]
                    if not a:
                        continue
                    m = (np.asarray(a[0][:2], float) + np.asarray(a[1][:2], float)) / 2
                    d = np.asarray(a[1][:2], float) - np.asarray(a[0][:2], float)
                    n = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-9)
                    # nummeret på innsiden (mot midten av bygget), så det ikke kolliderer med målkjedene utenfor
                    if (sentrum_ - m) @ n < 0:
                        n = -n
                    p_ = m + n * (float(a[3] or 0.3) + 0.45)
                    prim.append({"t": "tekst", "p": (float(p_[0]), float(p_[1])), "tekst": nr[w.GlobalId], "h": 3.0, "lag": "tekst"})
            except Exception:
                pass
        # bjelkelagssymbol: pil i spennretningen og dimensjon/c-c midt på dekket, når trevirket vises i 2D
        try:
            if hasattr(self, "rammeverk_innstillinger") and self.rammeverk_innstillinger()["vis2d"]:
                for d_ in [x for x in elementer if x.is_a("IfcSlab")]:
                    for a_ in (self._bjelkelag_for(d_.GlobalId) if hasattr(self, "_bjelkelag_for") else []):
                        bj = [m for r in a_.IsDecomposedBy or [] for m in r.RelatedObjects if m.Name == "Bjelke"]
                        if not bj:
                            continue
                        V_ = self._mesh(bj[len(bj) // 2])[0][:, :2]
                        ext = V_.max(0) - V_.min(0)
                        akse = np.array([1.0, 0.0]) if ext[0] >= ext[1] else np.array([0.0, 1.0])
                        alle = np.vstack([self._mesh(m)[0][:, :2] for m in bj])
                        c_ = (alle.min(0) + alle.max(0)) / 2
                        L_ = float(max(ext)) * 0.35
                        A_, B_ = c_ - akse * L_, c_ + akse * L_
                        prim.append({"t": "linje", "a": tuple(map(float, A_)), "b": tuple(map(float, B_)), "lag": "tekst"})
                        nrm = np.array([-akse[1], akse[0]])
                        for P_, sgn in ((A_, 1), (B_, -1)):
                            for k_ in (1, -1):
                                q_ = P_ + akse * sgn * 0.25 + nrm * k_ * 0.12
                                prim.append({"t": "linje", "a": tuple(map(float, P_)), "b": tuple(map(float, q_)), "lag": "tekst"})
                        dd = uel.get_pset(a_, "ViddeArch_Bjelkelag") or {}
                        tekst_ = f"{dd.get('Dimensjon', '')} c/c {round(float(dd.get('Cc') or 0.6) * 1000)}"
                        p_ = c_ + nrm * 0.3
                        prim.append({"t": "tekst", "p": (float(p_[0]), float(p_[1])), "tekst": tekst_, "h": 2.5, "lag": "tekst"})
                # sperresymbol per takflate: pil langs sperrene med dimensjon og c/c
                for t_ in [x for x in elementer if x.is_a("IfcRoof")]:
                    for a_ in (self._sperrer_for(t_.GlobalId) if hasattr(self, "_sperrer_for") else []):
                        grupper = {}
                        for m in [m for r in a_.IsDecomposedBy or [] for m in r.RelatedObjects if m.Name == "Sperre"]:
                            V_ = self._mesh(m)[0]
                            lav, hoy = V_[V_[:, 2].argmin()][:2], V_[V_[:, 2].argmax()][:2]
                            dv_ = hoy - lav
                            if np.linalg.norm(dv_) < 0.3:
                                continue
                            ang = round(math.degrees(math.atan2(dv_[1], dv_[0])) / 5) * 5
                            grupper.setdefault(ang, []).append((lav, hoy))
                        dd = uel.get_pset(a_, "ViddeArch_Sperrer") or {}
                        tekst_ = f"{dd.get('Dimensjon', '')} c/c {round(float(dd.get('Cc') or 0.6) * 1000)}"
                        for ang, ls in grupper.items():
                            if len(ls) < 2:
                                continue
                            # midt på takflaten: snittet av sperrenes midtpunkter, lengden etter den lengste sperren
                            Lmax = max(float(np.linalg.norm(b - a)) for a, b in ls)
                            midt_ = np.mean([(a + b) / 2 for a, b in ls], axis=0)
                            lav, hoy = min((q for q in ls if float(np.linalg.norm(q[1] - q[0])) > 0.95 * Lmax),
                                           key=lambda q: float(np.linalg.norm((q[0] + q[1]) / 2 - midt_)))
                            akse = (hoy - lav) / np.linalg.norm(hoy - lav)
                            c_ = (lav + hoy) / 2
                            L_ = float(np.linalg.norm(hoy - lav)) * 0.3
                            A_, B_ = c_ - akse * L_, c_ + akse * L_
                            prim.append({"t": "linje", "a": tuple(map(float, A_)), "b": tuple(map(float, B_)), "lag": "tekst"})
                            nrm = np.array([-akse[1], akse[0]])
                            for k_ in (1, -1):  # pil mot mønet (opp langs sperrene)
                                q_ = B_ - akse * 0.25 + nrm * k_ * 0.12
                                prim.append({"t": "linje", "a": tuple(map(float, B_)), "b": tuple(map(float, q_)), "lag": "tekst"})
                            p_ = c_ + nrm * 0.3
                            prim.append({"t": "tekst", "p": (float(p_[0]), float(p_[1])), "tekst": tekst_, "h": 2.5, "lag": "tekst"})
                # takstolsymbol: pil langs undergurten midt i taket med antall og c/c
                for t_ in [x for x in elementer if x.is_a("IfcRoof")]:
                    for a_ in (self._takstoler_for(t_.GlobalId) if hasattr(self, "_takstoler_for") else []):
                        ug = [m for r in a_.IsDecomposedBy or [] for m in r.RelatedObjects if m.Name == "Undergurt"]
                        if not ug:
                            continue
                        V_ = self._mesh(ug[len(ug) // 2])[0][:, :2]
                        ext = V_.max(0) - V_.min(0)
                        akse = np.array([1.0, 0.0]) if ext[0] >= ext[1] else np.array([0.0, 1.0])
                        alle = np.vstack([self._mesh(m)[0][:, :2] for m in ug])
                        c_ = (alle.min(0) + alle.max(0)) / 2
                        L_ = float(max(ext)) * 0.35
                        A_, B_ = c_ - akse * L_, c_ + akse * L_
                        prim.append({"t": "linje", "a": tuple(map(float, A_)), "b": tuple(map(float, B_)), "lag": "tekst"})
                        nrm = np.array([-akse[1], akse[0]])
                        for P_, sgn in ((A_, 1), (B_, -1)):
                            for k_ in (1, -1):
                                prim.append({"t": "linje", "a": tuple(map(float, P_)), "b": tuple(map(float, P_ + akse * sgn * 0.25 + nrm * k_ * 0.12)), "lag": "tekst"})
                        dd = uel.get_pset(a_, "ViddeArch_Takstoler") or {}
                        p_ = c_ + nrm * 0.3
                        prim.append({"t": "tekst", "p": (float(p_[0]), float(p_[1])), "tekst": f"{dd.get('Takstoler', len(ug))} takstoler c/c {round(float(dd.get('Cc') or 1.2) * 1000)}", "h": 2.5, "lag": "tekst"})
        except Exception:
            pass
        dekket = unary_union(kuttfelt) if kuttfelt else None
        # det kuttede området krympes én gang (ikke for hver kant) og forberedes for raske treff-tester
        dekket_inn = dekket.buffer(-1e-4) if dekket is not None else None
        if dekket_inn is not None and dekket_inn.is_empty:
            dekket_inn = None
        if dekket_inn is not None:
            # delt opp i biter i et romlig tre, så hver kant bare trekkes fra bitene den faktisk berører
            from shapely.strtree import STRtree as _STR
            _biter = [g for g in getattr(dekket_inn, "geoms", [dekket_inn]) if not g.is_empty]
            _tre = _STR(_biter)
        # «Bare kjerne»: kuttede vegger tegnes ikke i projeksjon, ellers står overflatenes kanter igjen som streker
        kun_kjerne = {gid for _, _, _, gid in veggkutt} if getattr(self, "_konstruksjon", "hele") == "kjerne" else set()
        # Projeksjon: det som ligger under kuttet, sett ovenfra
        # bjelker over kuttet (opp til etasjen over) vises stiplet med omrisset sett ovenfra, som på vanlige plantegninger
        try:
            eh = next((x["hoyde"] for x in self.etasjer() if x["id"] == e.GlobalId), 3.0)
        except Exception:
            eh = 3.0
        for eid, (klasse, v, f, el) in nett.items():
            if not klasse.startswith("IfcBeam") or len(f) == 0 or v[:, 2].min() < zc or v[:, 2].min() > kote + eh + 0.05:
                continue
            try:
                tri = [Polygon([tuple(v[i][:2]) for i in t_]) for t_ in f]
                fot = unary_union([t_.buffer(1e-5) for t_ in tri if t_.area > 1e-10]).buffer(-1e-5)
            except Exception:
                continue
            for g in getattr(fot, "geoms", [fot]):
                if g.geom_type != "Polygon":
                    continue
                c = list(g.simplify(0.002).exterior.coords)
                for i in range(len(c) - 1):
                    prim.append({"t": "linje", "a": c[i], "b": c[i + 1], "lag": "skjult", "stiplet": True, "el": el.GlobalId})
        for eid, (klasse, v, f, el) in nett.items():
            if el.GlobalId in kun_kjerne:
                continue
            # importerte objekter med produsentens 2D-symbol: symbolet tegnes i stedet for formen sett ovenfra
            try:
                sym = self.plansymbol(el) if hasattr(self, "plansymbol") and v[:, 2].min() < zc else None
            except Exception:
                sym = None
            if sym:
                for q in sym:
                    for i_ in range(len(q) - 1):
                        prim.append({"t": "linje", "a": tuple(q[i_]), "b": tuple(q[i_ + 1]), "lag": "symbol", "el": el.GlobalId})
                continue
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
                if dekket_inn is not None:
                    for _i in _tre.query(ls, predicate="intersects"):
                        ls = ls.difference(_biter[int(_i)])
                        if ls.is_empty:
                            break
                for g in getattr(ls, "geoms", [ls]):
                    if g.length > 1e-4 and g.geom_type == "LineString":
                        c = list(g.coords)
                        prim.append({"t": "linje", "a": c[0], "b": c[-1], "lag": "projeksjon", "el": el.GlobalId})
        # Dørsymboler (slagbue og dørblad) – bare når modellen sier hvilken vei døren slår
        for d in [x for x in elementer if x.is_a("IfcDoor")]:
            prim += [{**q, "el": d.GlobalId} for q in self._dorsymbol(d)]
        if getattr(self, "_arbeid_naa", False) and not uten_anno:
            prim += self._aapningsmerker(elementer, getattr(self, "_skala_naa", 100))
        prim += self._hull_plan(elementer)
        try:
            prim += self._utsparing_plan(elementer, zc)
        except Exception:
            pass
        if kote <= 0.5:
            prim += self._terreng_plan()
            try:
                prim += self._terrengflater_plan() + self._vegetasjon_plan()  # flater, trær, busker og hekker sett ovenfra
            except Exception:
                pass
        if hasattr(self, "_fliser_plan"):
            try:
                prim += self._fliser_plan(e)
            except Exception:
                pass
        if hasattr(self, "parkering_prim"):
            try:
                prim += self.parkering_prim(e)
            except Exception:
                pass
        for d in [x for x in elementer if x.is_a("IfcDoor") or x.is_a("IfcWindow")]:
            prim += self._merke_plan(d)
        # Elektro: symboler i stedet for selve boksene. VVS: omriss sett ovenfra, stiplet over kuttet
        for x in elementer:
            if self.er_elektro(x):
                prim += self._elplan_symbol(x)
            elif self.er_vvs(x):
                prim += self._vvs_plan(x, zc)
            elif x.is_a("IfcStair") and uel.get_pset(x, "ViddeArch_Spiraltrapp"):
                try:
                    prim += self._spiraltrapp_plan(x, kote, zc)
                except Exception:
                    pass
            elif self.er_trapp_lop(x):
                prim += self._trapp_plan(x, kote, zc)
            elif x.is_a("IfcCovering") and uel.get_pset(x, "ViddeArch_Fall"):
                try:
                    prim += self._fall_plan(x, getattr(self, "_skala_naa", 100))
                except Exception:
                    pass
        try:
            prim += self._snittmarkorer(getattr(self, "_skala_naa", 100))
        except Exception:
            pass  # markørene skal aldri stoppe tegningen
        try:
            prim += self._markor_prim(getattr(self, "_skala_naa", 100), e.GlobalId)
        except Exception:
            pass
        if uten_anno:
            return {"prim": prim, "navn": f"Plan – {e.Name or ''}", "type": "plan"}
        # Rom: omriss og navn med areal
        for r in [x for x in uel.get_decomposition(e) if x.is_a("IfcSpace") and not self.skjult_lag(x)]:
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
        if ot not in ("SINGLE_SWING_LEFT", "SINGLE_SWING_RIGHT", "DOUBLE_DOOR_SINGLE_SWING", "DOUBLE_DOOR_DOUBLE_SWING",
                      "SLIDING_TO_LEFT", "SLIDING_TO_RIGHT", "DOUBLE_DOOR_SLIDING", "DOUBLE_SWING_LEFT", "DOUBLE_SWING_RIGHT", "ROLLINGUP"):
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

        def skyveblad(x0, x1, mot):
            # skyvedør: bladet som tykk strek langs veggen, forskjøvet mot rommet, med pil i skyveretningen
            a, b = P(x0, -0.04), P(x1, -0.04)
            prim.append({"t": "linje", "a": a, "b": b, "lag": "symbol"})
            prim.append({"t": "linje", "a": P(x0, -0.06), "b": P(x1, -0.06), "lag": "symbol"})
            spiss = x1 if mot > 0 else x0
            prim.append({"t": "linje", "a": P((x0 + x1) / 2, -0.16), "b": P(spiss, -0.16), "lag": "symbol"})
            prim.append({"t": "linje", "a": P(spiss, -0.16), "b": P(spiss - mot * 0.08, -0.12), "lag": "symbol"})
            prim.append({"t": "linje", "a": P(spiss, -0.16), "b": P(spiss - mot * 0.08, -0.20), "lag": "symbol"})

        if ot == "ROLLINGUP":
            # leddport: porten skyves opp under taket – skinnene vises stiplet innover i rommet (ca. høyden på porten)
            H = self.tilm(d.OverallHeight) if d.OverallHeight else 2.2
            for x_ in (0.05, B - 0.05):
                prim.append({"t": "linje", "a": P(x_, -0.05), "b": P(x_, -H - 0.3), "lag": "symbol", "stiplet": True})
            prim.append({"t": "linje", "a": P(0.05, -H - 0.3), "b": P(B - 0.05, -H - 0.3), "lag": "symbol", "stiplet": True})
            return prim
        if ot.startswith("SLIDING"):
            skyveblad(0, B, -1 if ot.endswith("LEFT") else 1)
            return prim
        if ot == "DOUBLE_DOOR_SLIDING":
            skyveblad(0, B / 2, -1)
            skyveblad(B / 2, B, 1)
            return prim
        if ot in ("DOUBLE_DOOR_SINGLE_SWING", "DOUBLE_DOOR_DOUBLE_SWING"):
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
        si = self.sone_info(r)
        farge = si["farge"] if getattr(self, "_romfarger", False) else None
        for g in getattr(poly, "geoms", [poly]):
            prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [], "fyll": farge, "lag": "rom", "el": r.GlobalId, "romfarge": si["farge"]})
        info = self.rom_info(r)["rom"]
        c = poly.representative_point()
        # romstempel: innholdet velges per rom (nummer, navn, areal, høyde, kategori, arealtype, gulv)
        st = si["stempel"]
        hode = " ".join(x for x in ((info["nummer"] if "nummer" in st else ""), (info["navn"] if "navn" in st else "")) if x)
        linjer = []
        if "areal" in st and info["areal"]:
            linjer.append(self.vis_areal(info['areal']) if hasattr(self, "vis_areal") else f"{info['areal']:.1f} m²".replace(".", ","))
        if "hoyde" in st:
            q = uel.get_pset(r, "Qto_SpaceBaseQuantities") or {}
            if q.get("Height"):
                linjer.append(f"RH {self.tilm(q['Height']) * 1000:.0f}")
        if "kategori" in st and si["kategoriNavn"]:
            linjer.append(si["kategoriNavn"])
        if "arealtype" in st:
            linjer.append(si["arealtype"])
        if "gulv" in st:
            try:
                o = self.overflater(r)
                if o.get("gulv"):
                    linjer.append(o["gulv"])
            except Exception:
                pass
        if hode:
            prim.append({"t": "tekst", "p": (c.x, c.y), "tekst": hode, "h": 3.0, "lag": "tekst"})
        for i, l in enumerate(linjer):
            prim.append({"t": "tekst", "p": (c.x, c.y), "tekst": l, "h": 2.5, "lag": "tekst", "dy": 4.0 + 3.6 * i})
        return prim

    # ---------------------------------------------------------------- mål og tekst
    def _kote_for(self, e, d, p):
        """Kotemål: fast verdi når brukeren har skrevet en høyde, ellers assosiativ:
        øverste flate under punktet i etasjen – ferdig gulv på dekket, trappetrinn, terreng – og følger modellen når den endres."""
        if d.get("Hoyde") is not None:
            return float(d["Hoyde"])
        return self.overflate_kote(e, p[0], p[1])

    def overflate_kote(self, e, x, y):
        kote = self.etasje_kote(e)
        grense = kote + 1.2
        deler = [el for el in uel.get_decomposition(e) if el.is_a() in ("IfcSlab", "IfcCovering", "IfcStair", "IfcStairFlight", "IfcRamp", "IfcRampFlight", "IfcFooting")
                 and getattr(el, "Representation", None) and not (el.is_a("IfcCovering") and uel.get_predefined_type(el) == "CEILING")]
        deler += [el for el in self.f.by_type("IfcGeographicElement") if getattr(el, "Representation", None) and _terreng(el)]
        best = None
        for _id, (_k, v, f, *_r) in self._nett(deler).items():
            for t in f:
                a, b, c = v[t[0]], v[t[1]], v[t[2]]
                n = np.cross(b - a, c - a)
                ln = np.linalg.norm(n)
                if ln < 1e-12 or n[2] / ln < 0.5:
                    continue  # bare flater som vender opp
                d0 = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if abs(d0) < 1e-12:
                    continue
                l1 = ((b[0] - x) * (c[1] - y) - (c[0] - x) * (b[1] - y)) / d0
                l2 = ((c[0] - x) * (a[1] - y) - (a[0] - x) * (c[1] - y)) / d0
                l3 = 1 - l1 - l2
                if min(l1, l2, l3) < -1e-6:
                    continue
                z = l1 * a[2] + l2 * b[2] + l3 * c[2]
                if z <= grense + 1e-6 and (best is None or z > best):
                    best = z
        return round(float(best if best is not None else kote), 4)

    def maal_3d(self):
        """Målene fra planene som 3D-linjer og tekster, lagt på gulvet i hver etasje (vises i 3D som i et 3D-dokument)."""
        ut = []
        for e in self.f.by_type("IfcBuildingStorey"):
            try:
                kote = self._etasje_info(e.GlobalId)[1]
                pr = self._annotasjoner(e)
            except Exception:
                continue
            linjer = [[*map(float, p["a"][:2]), *map(float, p["b"][:2])] for p in pr if p.get("lag") == "maal" and p["t"] == "linje"]
            tekster = [{"p": [float(p["p"][0]), float(p["p"][1])], "tekst": str(p.get("tekst") or ""), "vinkel": float(p.get("vinkel") or 0), "h": float(p.get("h") or 2.5)}
                       for p in pr if p.get("lag") == "maal" and p["t"] == "tekst"]
            if linjer or tekster:
                ut.append({"etasje": e.GlobalId, "kote": kote, "linjer": linjer, "tekster": tekster})
        return ut

    def _annotasjoner(self, e, liste=None):
        prim = []
        kilde = liste if liste is not None else [x for x in uel.get_decomposition(e) if x.is_a("IfcAnnotation") and self._ark_av(x) is None]
        if e is None:
            e = self._forste_etasje()
        n0, forrige = len(prim), None
        kilde = sorted(kilde, key=lambda x: float((uel.get_pset(x, "ViddeArch_Annotasjon") or {}).get("Rekkefolge") or 0))  # visningsrekkefølge
        for a in kilde:
            # alt et 2D-element tegnet får elementets id, så det kan velges i tegningsvisningen
            for q in prim[n0:]:
                q.setdefault("el", forrige)
            n0, forrige = len(prim), a.GlobalId
            d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
            art = d.get("Art")
            try:
                pts = [tuple(map(float, p.split(","))) for p in (d.get("Punkter") or "").split(";") if p]
            except Exception:
                continue
            if art == "maal" and len(pts) >= 3:
                if d.get("Tilknytning"):
                    try:
                        pts = self.maal_punkter_naa(d, pts)
                    except Exception:
                        pass
                prim += self._maalkjede(pts[:-1], pts[-1], d, getattr(self, "_skala_naa", 100))
            elif art == "bilde" and len(pts) >= 2 and d.get("Data"):
                prim.append({"t": "bilde", "a": pts[0], "b": pts[1], "data": d.get("Data"), "lag": "tekst"})
            elif art == "tekst" and pts:
                st = self.tekststil(d.get("Stil")) if d.get("Stil") and hasattr(self, "tekststil") else None
                q = {"t": "tekst", "p": pts[0], "tekst": d.get("Tekst") or "", "h": float(st["hoyde"]) if st else float(d.get("Hoyde") or 3.0), "lag": "tekst", "anker": "start"}
                if st:
                    q.update({"fet": st["fet"], "kursiv": st["kursiv"], "skrift": st["skrift"]})
                prim.append(q)
            elif art == "sky" and len(pts) >= 3:
                prim += self._revisjonssky(pts, d.get("Tekst") or "")
            elif art == "detalj" and len(pts) >= 2:
                (xa, ya), (xb, yb) = pts[0][:2], pts[1][:2]
                x0, x1, y0, y1 = min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb)
                prim += self._detaljmerke(x0, y0, x1, y1, d.get("Nummer") or "D", self._ark_for_tegning("detalj-" + a.GlobalId) if self.markorinnstillinger()["detalj"] == "boble" else "")
            elif art == "kote" and pts:
                z = self._kote_for(e, d, pts[0])
                prim += self._anno_prim(art, pts, {**d, "Hoyde": z, "_tekst": self.kotetekst(z, d.get("Tekst") or "")})
            elif art in ("linje", "bue", "nordpil", "vinkel", "radius", "sirkel", "spline"):
                prim += self._anno_prim(art, pts, d)
            elif art in ("sone", "skravur", "etikett"):
                prim += self._tillegg_prim(art, pts, d)
        for q in prim[n0:]:
            if forrige:
                q.setdefault("el", forrige)
        # akser ligger på bygget og vises i alle planer (ikke på arbeidsark)
        if liste is None:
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
            prim.append({"t": "tekst", "p": (c[0], c[1] - s * 0.15), "tekst": rev, "h": 2.2, "lag": "tekst", "dy": 0.8, "revkode": rev})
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

    def revisjoner_for(self, tegning):
        """Revisjonene som gjelder én tegning: omfang «alle» gjelder alle ark, «skyer» bare tegninger
        der en revisjonssky med samme kode er synlig, «valgte» tegningene som er krysset av (og der det er skyer)."""
        alle = self.revisjoner()
        navn = (tegning or {}).get("navn", "")
        koder = {str(q.get("revkode")) for q in (tegning or {}).get("prim", []) if q.get("revkode")}
        ut = []
        for r in alle:
            omf = r.get("omfang") or "alle"
            if omf == "alle" or str(r.get("rev")) in koder or (omf == "valgte" and navn in (r.get("tegninger") or [])):
                ut.append(r)
        return ut

    def revisjonsskyer(self):
        """Alle revisjonsskyer i prosjektet, sortert på revisjonskode, med hvor de ligger."""
        ut = {}
        for a in self.f.by_type("IfcAnnotation"):
            d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
            if d.get("Art") != "sky":
                continue
            beh = None
            try:
                beh = self._beholder(a)
            except Exception:
                pass
            ark = self._ark_av(a) if hasattr(self, "_ark_av") else None
            ut.setdefault(d.get("Tekst") or "", []).append({"id": a.GlobalId, "sted": (ark.Name if ark is not None else (beh.Name if beh is not None else ""))})
        return ut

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
        prim.append({"t": "tekst", "p": tuple(midt), "tekst": (self.vis_lengde(L) if hasattr(self, "vis_lengde") else str(int(round(L * 1000)))), "h": 2.5, "lag": "maal", "vinkel": vinkel, "dy": -1.2})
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
        # snittmarkører utenfor bygget: målekjedene på den siden legges utenfor markørene, så de ikke kolliderer
        mm = getattr(self, "_skala_naa", 100) / 1000.0
        ender = []
        try:
            for sn in self.snitt():
                ender += [[*sn["p1"][:2], 14 * mm], [*sn["p2"][:2], 14 * mm]]
            for fa in self.egne_fasader():  # fasademarkøren sitter midt på linjen, med navnet under
                c = (np.array(fa["p1"][:2], float) + np.array(fa["p2"][:2], float)) / 2
                ender.append([float(c[0]), float(c[1]), (10 + len(fa["navn"]) * 2.5 * 0.58 / 2) * mm])
        except Exception:
            pass
        for navn, kant, fortegn, nar, spenn, s0, s1 in sider:
            kjede = sorted({round(s0, 4), round(s1, 4)} | {round(x, 4) for o in apn if nar(o) for x in spenn(o) if s0 < x < s1})
            start = 0.8
            for x, y, marg in ender:
                ut_, langs = ((y - kant) * fortegn, x) if navn in ("s", "n") else ((x - kant) * fortegn, y)
                if -0.5 < ut_ < 4.0 and s0 - 1.0 <= langs <= s1 + 1.0:
                    start = max(start, ut_ + marg)
            nivaer = ([(kjede, start)] if len(kjede) > 2 else []) + [([s0, s1], start + 0.8 if len(kjede) > 2 else start)]
            for liste, off in nivaer:
                for i in range(len(liste) - 1):
                    p, q = liste[i], liste[i + 1]
                    if navn in ("s", "n"):
                        prim += self._maallinje((p, kant), (q, kant), (p, kant + fortegn * off))
                    else:
                        prim += self._maallinje((kant, p), (kant, q), (kant + fortegn * off, p))
        return prim

    def lagre_annotasjon(self, etasje_id, art, punkter, tekst=None, hoyde=3.0, ekstra=None):
        ark = self._er_ark(etasje_id)
        e = self._forste_etasje() if ark is not None else self.etasje(etasje_id)
        if ark is not None and art == "kote" and hoyde is None:
            hoyde = 0.0  # på et arbeidsark finnes ingen modell å hente høyden fra

        def fn():
            a = API("root.create_entity", self.f, ifc_class="IfcAnnotation", name={"maal": "Mål", "sky": "Revisjonssky", "linje": "Linje", "bue": "Bue", "kote": "Kotemål", "nordpil": "Nordpil", "sone": "Fri sone", "skravur": "Skravur", "etikett": "Etikett", "bilde": "Bilde", "hotspot": "Festepunkt"}.get(art, "Tekst"))
            a.ObjectType = {"maal": "DIMENSION", "sky": "REVISIONCLOUD", "linje": "DRAWING", "bue": "DRAWING", "kote": "LEVEL", "nordpil": "NORTHARROW"}.get(art, "TEXT")
            API("spatial.assign_container", self.f, relating_structure=e, products=[a])
            self._pset(a, "ViddeArch_Annotasjon", {"Art": art, "Punkter": ";".join(f"{p[0]:.4f},{p[1]:.4f}" for p in punkter),
                                                   "Tekst": tekst or "", **({} if (art == "kote" and hoyde is None) else {"Hoyde": float(3.0 if hoyde is None else hoyde)}),
                                                   **{k: str(v) for k, v in (ekstra or {}).items()}})
            if ark is not None:
                API("group.assign_group", self.f, products=[a], group=ark)
            elif art == "maal":
                try:
                    self.knytt_maal(a)  # målet følger veggene og delene det måler til
                except Exception:
                    pass
            return {"id": a.GlobalId}, set()
        return self.kjor(fn)[0]

    def annotasjoner(self, etasje_id):
        ark = self._er_ark(etasje_id)
        e = self._forste_etasje() if ark is not None else self.etasje(etasje_id)
        ut = []
        kilde = self._ark_elementer(ark) if ark is not None else [x for x in uel.get_decomposition(e) if x.is_a("IfcAnnotation") and self._ark_av(x) is None]
        kilde = sorted(kilde, key=lambda x: float((uel.get_pset(x, "ViddeArch_Annotasjon") or {}).get("Rekkefolge") or 0))
        for a in kilde:
            d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
            if d.get("Art"):
                pts = [list(map(float, p.split(","))) for p in (d.get("Punkter") or "").split(";") if p]
                if d.get("Art") == "maal" and len(pts) >= 3 and d.get("Tilknytning"):
                    try:
                        pts = [list(p) for p in self.maal_punkter_naa(d, [tuple(p) for p in pts])]
                    except Exception:
                        pass
                rad = {"id": a.GlobalId, "art": d.get("Art"), "punkter": pts, "tekst": d.get("Tekst") or "", "hoyde": d.get("Hoyde"), "assosiativt": bool(d.get("Tilknytning"))}
                if d.get("Art") == "maal" and len(pts) >= 3:
                    # tegneflaten viser målet med akkurat de samme linjene som tegningen
                    try:
                        rad["prim"] = self._maalkjede(pts[:-1], pts[-1], d, 100)
                        rad["maalstil"] = self.maalstil_for(d)
                        rad["tekstplass"] = float(d.get("Tekstplass") or 0)
                    except Exception:
                        pass
                if d.get("Art") == "detalj":
                    rad.update({"nummer": d.get("Nummer") or "D", "skala": d.get("Skala")})
                if d.get("Art") == "bilde":
                    rad["data"] = d.get("Data") or ""
                if d.get("Art") == "kote" and pts:
                    z = self._kote_for(e, d, pts[0])
                    rad.update({"hoyde": z, "tekst": self.kotetekst(z, d.get("Tekst") or ""), "assosiativ": d.get("Hoyde") is None})
                ut.append(rad)
        # situasjonselementene hører til laveste etasje i tegneflaten, så de kan velges, flyttes og slettes der
        try:
            if ark is None and self.etasjer() and self.etasjer()[0]["id"] == etasje_id:
                sit = self.situasjon()
                for art, liste in sit.items():
                    for x in liste:
                        ut.append({"id": x["id"], "art": art, "punkter": x["punkter"], "tekst": x.get("navn") or "", "hoyde": x.get("hoyde"), "situasjon": True})
        except Exception:
            pass
        return ut + self.akser()

    # ---------------------------------------------------------------- snitt og fasade
    def tegn_vertikal(self, p1, p2, dybde=50.0, kutt=True, navn="Snitt", klipp=False, sjikt=False):
        return self._uten_operatorer(self._tegn_vertikal_alle(p1, p2, dybde, kutt, navn, klipp, sjikt))

    def _tegn_vertikal_alle(self, p1, p2, dybde=50.0, kutt=True, navn="Snitt", klipp=False, sjikt=False):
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
                     and not x.is_a("IfcSpace") and not x.is_a("IfcAnnotation") and not x.is_a("IfcSite") and not x.is_a("IfcVirtualElement") and not self.skjult_lag(x) and not self.rammedel_skjult_2d(x)]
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
        aapningsdeler = []
        if kutt:
            for eid, (klasse, v, f, el) in nett.items():
                if len(f) == 0:
                    continue
                dd = dyp(v)
                if not (dd.min() < 0 < dd.max()):
                    continue
                seg = self._kuttsegmenter(v, f, se, float(se @ o))
                if _terreng(el):
                    # eksisterende terreng: bare overflaten, stiplet (planert terreng tegnes som heltrukken linje)
                    bunn = float(v[:, 2].min())
                    topp = []
                    for a, b in seg:
                        A, B = tilvis(a), tilvis(b)
                        if min(A[1], B[1]) > bunn + 0.02 and abs(B[1] - A[1]) < 10 * abs(B[0] - A[0]) + 1e-9:
                            topp.append((tuple(A), tuple(B)))
                            prim.append({"t": "linje", "a": tuple(A), "b": tuple(B), "lag": "kutt", "stiplet": True})
                    if topp:
                        x_, z_ = max((p for ab in topp for p in ab), key=lambda q: q[0])
                        prim.append({"t": "tekst", "p": (x_ + 0.3, z_), "tekst": "Eksisterende terreng", "h": 2.0, "lag": "maal", "anker": "start"})
                    continue
                if klasse in ("IfcWindow", "IfcDoor") and sjikt:
                    # dører og vinduer i detaljerte snitt: karm og ramme i tre, glass og beslag hver for seg
                    try:
                        deler_ = self._aapning_kutt(eid, v, f, se, float(se @ o), tilvis)
                    except Exception:
                        deler_ = None
                    if deler_:
                        aapningsdeler.extend((pp, art_, el) for pp, art_ in deler_)
                        continue
                poly = self._polygoner([(tilvis(a), tilvis(b)) for a, b in seg])
                if poly is not None and not poly.is_empty:
                    kuttfelt.append((poly, klasse, el))
        else:
            # fasade: eksisterende terreng tegnes stiplet der bakken treffer fasadelivet (som kommunene krever),
            # snittet legges gjennom byggets nærmeste fasadeflate
            bygg = [dyp(v).min() for _, (kl, v, f, el) in nett.items() if len(f) and not _terreng(el) and kl.startswith(("IfcWall", "IfcSlab", "IfcColumn", "IfcCurtainWall"))]
            if bygg:
                d_liv = float(min(bygg)) + 0.01
                for eid, (klasse, v, f, el) in nett.items():
                    if not (len(f) and _terreng(el)):
                        continue
                    dd = dyp(v)
                    if not (dd.min() < d_liv < dd.max()):
                        continue
                    bunn = float(v[:, 2].min())
                    seg = self._kuttsegmenter(v, f, se, float(se @ o) + d_liv)
                    topp = []
                    for a, b in seg:
                        A, B = tilvis(a), tilvis(b)
                        if min(A[1], B[1]) > bunn + 0.02 and abs(B[1] - A[1]) < 10 * abs(B[0] - A[0]) + 1e-9:
                            topp.append((tuple(A), tuple(B)))
                            prim.append({"t": "linje", "a": tuple(A), "b": tuple(B), "lag": "projeksjon", "stiplet": True})
                    if topp:
                        x_, z_ = max((p for ab in topp for p in ab), key=lambda q: q[0])
                        prim.append({"t": "tekst", "p": (x_ + 0.3, z_), "tekst": "Eksisterende terreng", "h": 2.0, "lag": "maal", "anker": "start"})
                        # høyden på eksisterende terreng der det møter byggets hjørner (kommunene ber om høyder i skjæringspunktene)
                        xs_b = [tilvis(q)[0] for _, (kl, v2, f2, el2) in nett.items() if len(f2) and not _terreng(el2)
                                and kl.startswith(("IfcWall", "IfcCurtainWall", "IfcColumn")) for q in v2]
                        if xs_b:
                            for xh in (min(xs_b), max(xs_b)):
                                for (A, B) in topp:
                                    if min(A[0], B[0]) - 1e-6 <= xh <= max(A[0], B[0]) + 1e-6 and abs(B[0] - A[0]) > 1e-9:
                                        zh = A[1] + (B[1] - A[1]) * (xh - A[0]) / (B[0] - A[0])
                                        prim.append({"t": "kotemerke", "p": (xh, zh), "lag": "maal"})
                                        prim.append({"t": "tekst", "p": (xh + (0.15 if xh == max(xs_b) else -0.15), zh + 0.35), "tekst": self.kotetekst(zh, ""),
                                                     "h": 2.0, "lag": "maal", "anker": "start" if xh == max(xs_b) else "end"})
                                        break
        # Bak kuttet: male fra bakerst til fremst (malerens metode), med hvite flater og kantlinjer
        bak = []
        for eid, (klasse, v, f, el) in nett.items():
            if len(f) == 0 or _terreng(el):
                continue  # terrenget vises som terrenglinje, ikke som en kloss foran eller bak bygget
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
            mot = []  # trekanter som vender rett mot betrakteren (fasadeflaten) – får mønster etter materialet
            nn = np.linalg.norm(n, axis=1)
            for ti in np.nonzero(foran)[0]:
                if nn[ti] > 1e-12 and -(n[ti] @ se) / nn[ti] > 0.2:
                    mot.append(ti)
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
            monster = []
            if not kutt and not klipp and mot:
                try:
                    monster = self._overflatemonster(el, klasse, v, f, mot, tilvis, n, nn, se)
                except Exception:
                    monster = []
            fyll = "#ffffff"
            if getattr(self, "_farger_naa", False) and not kutt and mot:
                try:
                    mids, mats = self._nett_mat.get(eid, (None, None))
                    lagfarge = self._fasade_lagfarge(el, n[mot].sum(axis=0)) if el.is_a("IfcWall") else None
                    if lagfarge is not None:
                        fyll = lagfarge
                    elif mids is not None and len(mids) == len(f) and mats:
                        vekt = {}
                        for ti in mot:
                            vekt[int(mids[ti])] = vekt.get(int(mids[ti]), 0.0) + float(nn[ti])
                        mi_ = max(vekt, key=vekt.get)
                        if 0 <= mi_ < len(mats):
                            mm_ = mats[mi_]
                            c_ = [0.72, 0.84, 0.92] if (mm_.get("gjennomsiktig") or 0) > 0.3 else mm_["farge"]
                            fyll = "#" + "".join(f"{max(0, min(255, round(float(x) * 255))):02x}" for x in c_[:3])
                except Exception:
                    fyll = "#ffffff"
            bak.append((float(np.median(dd)), flate, kanter, klasse, el.GlobalId, monster, fyll))
        bak.sort(key=lambda x: -x[0])
        # hver flate og kant merkes med delen, så den kan velges (og dras) i snittet og fasaden
        for _, flate, kanter, klasse, gid, monster, fyll in bak:
            for g in getattr(flate, "geoms", [flate]):
                if g.geom_type != "Polygon" or g.area < 1e-8:
                    continue
                prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [list(h.coords) for h in g.interiors], "fyll": fyll, "lag": "projeksjon", "strek0": True, "el": gid})
            prim += monster
            for a, b in kanter:
                prim.append({"t": "linje", "a": a, "b": b, "lag": "projeksjon", "el": gid})
        if kutt:
            prim += self._sjiktkoter(kuttfelt, alle_sjikt=getattr(self, "_koter_alle_sjikt", False))
            prim += self._fri_hoyde_og_takvinkel(kuttfelt, o, u)
            if getattr(self, "_arbeid_naa", False) and not klipp:
                try:
                    prim += self._oppbyggingsetiketter(kuttfelt, getattr(self, "_skala_naa", 100))
                except Exception:
                    pass
        k_ = float(getattr(self, "_skala_naa", 100)) / 1000.0
        for poly, art_, el in aapningsdeler:
            fyll_ = {"glass": "#dbeef6", "metall": "#c9ced8", "tre": "#efe1c6"}.get(art_, "#efe1c6")
            for g in getattr(poly, "geoms", [poly]):
                if g.geom_type != "Polygon" or g.area < 1e-9:
                    continue
                prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [list(h.coords) for h in g.interiors], "fyll": fyll_, "lag": "kutt", "el": el.GlobalId})
                if art_ == "tre":
                    prim += self._skravur_i(g, ("linjer", 45, max(0.004, 1.2 * k_)), None, None, None, el.GlobalId)
        # trevirke fra stenderverk, sperrer og bjelkelag tegnes til slutt (over sjiktene i vegger, tak og dekker)
        ramme_ = [x for x in kuttfelt if hasattr(self, "_rammesamling") and self._rammesamling(x[2]) is not None]
        for poly, klasse, el in [x for x in kuttfelt if x not in ramme_]:
            sj = self._sjikt_prim(el, poly, lambda q: o + u * q[0] + np.array([0.0, 0.0, q[1]]), el.GlobalId) if sjikt else None
            if sj:
                prim += sj
                continue
            for g in getattr(poly, "geoms", [poly]):
                prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [list(h.coords) for h in g.interiors], "fyll": _fyll(klasse), "lag": "kutt", "el": el.GlobalId})
        for poly, klasse, el in ramme_:
            for g in getattr(poly, "geoms", [poly]):
                if g.geom_type != "Polygon":
                    continue
                prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [], "fyll": "#e8cfa4", "lag": "sjikt", "el": el.GlobalId})
                x0_, y0_, x1_, y1_ = g.bounds
                if min(x1_ - x0_, y1_ - y0_) > 0.02 and max(x1_ - x0_, y1_ - y0_) < 0.6:
                    prim.append({"t": "linje", "a": (x0_, y0_), "b": (x1_, y1_), "lag": "skravur", "el": el.GlobalId})
                    prim.append({"t": "linje", "a": (x0_, y1_), "b": (x1_, y0_), "lag": "skravur", "el": el.GlobalId})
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
            # i fasader går terrenglinjen ut til eiendomsgrensen og nabobyggene, og høydemerkene legges utenfor dem
            sit = self._situasjon_i_fasade(o, u, se, tz) if not kutt and not klipp else []
            sx = [q[0] for pr in sit if pr.get("t") == "linje" for q in (pr["a"], pr["b"])]
            t0 = min([x0 - 3] + [x - 1.0 for x in sx])
            t1 = max([x1 + 3] + [x + 1.0 for x in sx])
            xh = max([x1] + [x + 0.5 for x in sx])  # høydemerkene til høyre
            biter = [(t0, t1)] if bx0 is None else [(t0, bx0), (bx1, t1)]
            for xa0, xa1 in biter:
                if xa1 - xa0 < 1e-3:
                    continue
                prim.append({"t": "linje", "a": (xa0, tz), "b": (xa1, tz), "lag": "kutt"})
                if xa0 < x0:
                    prim.append({"t": "tekst", "p": (xa0, tz - 0.6), "tekst": "Planert terreng", "h": 2.0, "lag": "maal", "anker": "start"})
                for i in range(int((xa1 - xa0) / 0.4)):
                    xa = xa0 + 0.25 + i * 0.4
                    prim.append({"t": "linje", "a": (xa, tz), "b": (xa - 0.25, tz - 0.25), "lag": "skravur"})
            if not kutt and not klipp:
                prim += sit
                # gesims og møne: høyeste vegg og høyeste tak, til høyre for fasaden
                zv = [float(v[:, 2].max()) for _, (kl, v, f, el) in nett.items() if len(f) and kl.startswith("IfcWall")]
                zt = [float(v[:, 2].max()) for _, (kl, v, f, el) in nett.items() if len(f) and (kl.startswith("IfcRoof") or (kl == "IfcSlab" and uel.get_predefined_type(el) == "ROOF"))]
                merker = []
                if zv:
                    merker.append(("Gesims", max(zv)))
                if zt and max(zt) > (max(zv) if zv else -1e9) + 0.05:
                    merker.append(("Møne", max(zt)))
                merker.append(("Terreng", tz))
                gpt = pinfo.get("gpt")
                gpt = float(gpt) if gpt is not None else tz
                for navn_, z in merker:
                    tekst = self.kotetekst(z, navn_)
                    if navn_ in ("Gesims", "Møne"):
                        # TEK17 § 6-2: høyden måles fra gjennomsnittlig planert terreng
                        tekst += f"  h={z - gpt:.2f} m".replace(".", ",")
                    prim.append({"t": "linje", "a": (xh + 0.6, z), "b": (xh + 2.5, z), "lag": "maal"})
                    prim.append({"t": "kotemerke", "p": (xh + 2.0, z), "lag": "maal"})
                    prim.append({"t": "tekst", "p": (xh + 2.6, z), "tekst": tekst, "h": 2.5, "lag": "maal", "anker": "start", "dy": -1.0})
            if not klipp and (self.markorinnstillinger().get("hoydemaal") or getattr(self, "_arbeid_naa", False)):
                prim += self._hoydemaalkjede(nett, dyp, tilvis, kutt, x0, tz)
            for rn in pinfo.get("referansenivaer") or []:
                y = float(rn["z"])
                prim.append({"t": "linje", "a": (x0 - 2.5, y), "b": (x1 + 0.6, y), "lag": "akse", "stiplet": True})
                prim.append({"t": "kotemerke", "p": (x1 + 1.0, y), "lag": "maal"})
                prim.append({"t": "tekst", "p": (x1 + 1.6, y), "tekst": self.kotetekst(y, rn["navn"]), "h": 2.2, "lag": "maal", "anker": "start", "dy": -1.0})
            for s in self.etasjer():
                y = s["kote"]
                prim.append({"t": "linje", "a": (x0 - 2.5, y), "b": (x0 - 0.6, y), "lag": "maal"})
                prim.append({"t": "kotemerke", "p": (x0 - 2.0, y), "lag": "maal"})
                prim.append({"t": "tekst", "p": (x0 - 2.6, y), "tekst": self.kotetekst(y, s["navn"]), "h": 2.5, "lag": "maal", "anker": "end", "dy": -1.0})
        if klipp:
            prim = self._klipp_x(prim, 0.0, float(L))
            prim += self._oppriss_ramme(float(L), klipp)
        return {"prim": prim, "navn": navn, "type": "snitt" if kutt else ("oppriss" if klipp else "fasade")}

    def _overflatemonster(self, el, klasse, v, f, mot, tilvis, n, nn, se):
        """Kledning, tegl og takstein som linjer i fasaden:
        stående kledning = loddrette linjer, liggende = vannrette, tegl = skift med forskutte fuger, takstein = vannrette rader."""
        from shapely.geometry import Polygon, LineString
        from shapely.ops import unary_union
        navn = ""
        try:
            m = uel.get_material(el, should_skip_usage=True)
            if m is not None and m.is_a("IfcMaterialLayerSet"):
                navn = " ".join((l.Material.Name or "") for l in m.MaterialLayers if l.Material)
            elif m is not None and hasattr(m, "Name"):
                navn = m.Name or ""
        except Exception:
            pass
        navn = navn.lower()
        if klasse.startswith("IfcRoof") or (klasse == "IfcSlab" and uel.get_predefined_type(el) == "ROOF"):
            art = "takstein" if ("stein" in navn or "tegl" in navn or not navn) else None
        elif klasse.startswith("IfcWall"):
            if "stående" in navn or "staende" in navn:
                art = "staende"
            elif "liggende" in navn:
                art = "liggende"
            elif "tegl" in navn or "teglstein" in navn:
                art = "tegl"
            elif "kledning" in navn or "panel" in navn:
                art = "staende"
            else:
                art = None
        else:
            art = None
        if art is None:
            return []
        # bare de delene av fasadeflaten som vender rett mot oss (ikke smyg og ender)
        terskel = 0.2 if art == "takstein" else 0.95
        tris = []
        for ti in mot:
            if -(n[ti] @ se) / nn[ti] >= terskel:
                q = tilvis(v[f[ti]])
                pg = Polygon(q)
                if pg.is_valid and pg.area > 1e-8:
                    tris.append(pg)
        if not tris:
            return []
        flate = unary_union(tris).buffer(-0.005)
        if flate.is_empty or flate.area < 0.05:
            return []
        x0, y0, x1, y1 = flate.bounds
        linjer = []
        if art == "staende":
            x = math.ceil(x0 / 0.2) * 0.2
            while x < x1:
                linjer.append(((x, y0 - 1), (x, y1 + 1)))
                x += 0.2
        elif art == "takstein":
            y = math.ceil(y0 / 0.25) * 0.25
            while y < y1:
                linjer.append(((x0 - 1, y), (x1 + 1, y)))
                y += 0.25
        elif art == "liggende":
            y = math.ceil(y0 / 0.18) * 0.18
            while y < y1:
                linjer.append(((x0 - 1, y), (x1 + 1, y)))
                y += 0.18
        else:  # tegl: skift på 0,15 m med fuger hver 0,25 m, forskjøvet annenhvert skift
            y, i = math.floor(y0 / 0.15) * 0.15, 0
            while y < y1:
                linjer.append(((x0 - 1, y), (x1 + 1, y)))
                fx = (math.floor(x0 / 0.25) - (0.5 if i % 2 else 0)) * 0.25
                while fx < x1:
                    linjer.append(((fx, y), (fx, y + 0.15)))
                    fx += 0.25
                y += 0.15
                i += 1
        if len(linjer) > 4000:
            return []
        ut = []
        for a, b in linjer:
            g = LineString([a, b]).intersection(flate)
            for d in getattr(g, "geoms", [g]):
                if d.geom_type == "LineString" and d.length > 0.02:
                    c = list(d.coords)
                    ut.append({"t": "linje", "a": c[0], "b": c[-1], "lag": "skravur", "el": el.GlobalId})
        return ut

    def _hoydemaalkjede(self, nett, dyp, tilvis, kutt, x0, tz):
        """Automatiske høydemål: én kjede med terreng, etasjer,
        brystning og overkant av vinduer og dører, gesims og møne – og totalhøyden utenfor."""
        z = [tz] + [s["kote"] for s in self.etasjer() if s["kote"] > tz - 3.5]
        vegg_d = [float(dyp(v).min()) for _, (kl, v, f, el) in nett.items() if len(f) and kl.startswith(("IfcWall", "IfcCurtainWall"))]
        foran = min(vegg_d) if vegg_d else 0.0
        for _, (kl, v, f, el) in nett.items():
            if not len(f) or not kl.startswith(("IfcWindow", "IfcDoor")):
                continue
            dd = dyp(v)
            if kutt and not (dd.min() < 0 < dd.max()):
                continue
            if not kutt and dd.min() > foran + 0.8:
                continue  # bare åpningene i fasaden nærmest (ikke dem i bakveggene)
            # brystning og overkant fra selve dør-/vindusåpningen (ikke gerikt og sålbenk)
            try:
                zb = self.tilm(upl.get_local_placement(el.ObjectPlacement)[2][3])
                z += [zb, zb + self.tilm(el.OverallHeight)] if el.OverallHeight else [float(v[:, 2].min()), float(v[:, 2].max())]
            except Exception:
                z += [float(v[:, 2].min()), float(v[:, 2].max())]
        topp = [float(v[:, 2].max()) for _, (kl, v, f, el) in nett.items() if len(f) and kl.startswith(("IfcWall", "IfcRoof", "IfcChimney"))]
        if topp:
            z.append(max(topp))
        zv = [float(v[:, 2].max()) for _, (kl, v, f, el) in nett.items() if len(f) and kl.startswith("IfcWall")]
        if zv:
            z.append(max(zv))
        nivaa = []
        for q in sorted(z):
            if not nivaa or q - nivaa[-1] > 0.01:
                nivaa.append(q)
        if len(nivaa) < 2:
            return []
        xk = x0 - 4.8  # utenfor etasjekotene til venstre
        prim = []
        for a, b in zip(nivaa, nivaa[1:]):
            prim += self._maallinje((xk, a), (xk, b), (xk - 0.01, a))
        prim += self._maallinje((xk, nivaa[0]), (xk, nivaa[-1]), (xk - 0.8, nivaa[0]))
        return prim

    def _fri_hoyde_og_takvinkel(self, kuttfelt, o, u):
        """Det kommunene krever i snitt: fri høyde i hver etasje (OK ferdig gulv til UK himling, ellers UK dekke over)
        som målelinje, og takvinkel i grader på skrå tak."""
        prim = []
        gulv, over = [], []
        for poly, klasse, el in kuttfelt:
            g = max(getattr(poly, "geoms", [poly]), key=lambda x: x.area)
            x0, y0, x1, y1 = g.bounds
            if el.is_a("IfcCovering"):
                over.append((x0, x1, y0, "himling"))
            elif el.is_a("IfcSlab") and uel.get_predefined_type(el) != "ROOF":
                gulv.append((x0, x1, y1))
                over.append((x0, x1, y0, "dekke"))
            elif el.is_a("IfcRoof") or (el.is_a("IfcSlab") and uel.get_predefined_type(el) == "ROOF"):
                # takvinkel fra kuttets øvre kant: lengste skrå kant
                beste = None
                c = list(g.exterior.coords)
                for a, b in zip(c, c[1:]):
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    L = math.hypot(dx, dy)
                    if L > 0.5 and abs(dx) > 1e-6 and 2 < abs(math.degrees(math.atan2(dy, dx))) % 180 < 88:
                        if beste is None or L > beste[0]:
                            beste = (L, a, b)
                if beste:
                    L, a, b = beste
                    v = abs(math.degrees(math.atan(abs((b[1] - a[1]) / (b[0] - a[0])))))
                    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.35)
                    prim.append({"t": "tekst", "p": m, "tekst": f"{v:.0f}°", "h": 3.0, "lag": "maal"})
                over.append((x0, x1, y0, "tak"))
        # etasjegulvene: laveste etasje uten dekke i snittet bruker etasjens kote
        for s in self.etasjer():
            if not any(abs(z - s["kote"]) < 0.15 for _, _, z in gulv):
                gulv.append((None, None, s["kote"]))
        brukt = set()
        for gx0, gx1, z in sorted(gulv, key=lambda g: g[2]):
            kand = [(y, art) for ox0, ox1, y, art in over if y > z + 1.0 and (gx0 is None or (ox1 > gx0 and ox0 < gx1))]
            if not kand:
                continue
            y, art = min(kand, key=lambda k: (k[0], 0 if k[1] == "himling" else 1))
            if round(z, 2) in brukt:
                continue
            brukt.add(round(z, 2))
            xs = [b for poly, _, _ in kuttfelt for b in (getattr(poly, "bounds", (0, 0, 0, 0))[0],)]
            x = (gx0 + 0.6) if gx0 is not None else (min(xs) + 0.6 if xs else 0.6)
            prim += self._maallinje((x, z), (x, y), (x, z))
            prim.append({"t": "tekst", "p": (x + 0.15, (z + y) / 2), "tekst": "Fri høyde", "h": 2.0, "lag": "maal", "anker": "start", "vinkel": 90})
        return prim

    def _aapning_kutt(self, eid, v, f, se, d, tilvis):
        """Kuttet gjennom en dør/et vindu delt etter materialet på trekantene: [(polygon, 'tre'|'glass'|'metall')]."""
        mids, mats = self._nett_mat.get(eid, (None, None))
        if mids is None or len(mids) != len(f) or not mats:
            return None
        ut = []
        for mi in sorted(set(int(x) for x in mids)):
            ff = f[mids == mi]
            if not len(ff):
                continue
            seg = self._kuttsegmenter(v, ff, se, d)
            if not seg:
                continue
            poly = self._polygoner([(tilvis(a), tilvis(b)) for a, b in seg])
            if poly is None or poly.is_empty:
                continue
            m = mats[mi] if 0 <= mi < len(mats) else {}
            navn = (m.get("navn") or "").lower()
            art = "glass" if (m.get("gjennomsiktig") or 0) > 0.3 or "glass" in navn else "metall" if any(x in navn for x in ("alu", "beslag", "stål", "metall")) else "tre"
            ut.append((poly, art))
        return ut

    def _fasade_lagfarge(self, el, normal):
        """Fargen på sjiktet som vender mot betrakteren (kledningen ute, platen inne), med delens egne farger."""
        bruk = uel.get_material(el)
        if bruk is None or not bruk.is_a("IfcMaterialLayerSetUsage"):
            return None
        lag = [l for l in bruk.ForLayerSet.MaterialLayers if l.Material is not None]
        if not lag:
            return None
        m = np.array(upl.get_local_placement(el.ObjectPlacement), float)
        y = m[:3, 1] / (np.linalg.norm(m[:3, 1]) or 1)
        if (bruk.DirectionSense or "POSITIVE") == "NEGATIVE":
            y = -y
        l = lag[0] if float(np.asarray(normal) @ y) < 0 else lag[-1]
        ov = self.fargeoverstyring(el) if hasattr(self, "fargeoverstyring") else {}
        if l.Material.Name in ov:
            return ov[l.Material.Name]
        c = self._mat_farge(l.Material) or [0.9, 0.9, 0.9]
        return "#" + "".join(f"{max(0, min(255, round(float(x) * 255))):02x}" for x in c[:3])

    def _sjiktkoter(self, kuttfelt, alle_sjikt=False):
        """Kotehøyder i kuttede dekker, tak og himlinger som norsk praksis: OK ferdig gulv og OK dekke (bærende sjikt),
        OK/UK himling. Med alle_sjikt=True: OK på hvert sjikt og UK dekke (detaljsnitt). Folier under 5 mm får ikke egen kote."""
        try:
            k0 = self.prosjektinfo().get("kote0")
        except Exception:
            k0 = None
        prim = []
        sett = set()
        for poly, klasse, el in kuttfelt:
            if not (el.is_a("IfcSlab") or el.is_a("IfcCovering") or el.is_a("IfcRoof")) or el.GlobalId in sett:
                continue
            sett.add(el.GlobalId)
            mat = uel.get_material(el, should_skip_usage=True)
            if mat is None or not mat.is_a("IfcMaterialLayerSet"):
                continue
            g = max(getattr(poly, "geoms", [poly]), key=lambda x: x.area)
            x0, y0, x1, y1 = g.bounds
            if y1 - y0 < 1e-3:
                continue
            lag = [(l.Material.Name if l.Material else "", self.tilm(l.LayerThickness or 0), l.Material) for l in mat.MaterialLayers]
            tot = sum(t for _, t, _ in lag) or (y1 - y0)
            skal = (y1 - y0) / tot  # skrå tak: kuttet kan være tykkere enn sjiktene
            himling = el.is_a("IfcCovering")
            tak = el.is_a("IfcRoof") or uel.get_predefined_type(el) == "ROOF"
            # bærende sjikt = sjiktet med høyest skjæringsprioritet (betong, bjelkelag, hulldekke …)
            def pri(m):
                try:
                    return int((self._mat_data(m) if m is not None else {}).get("prioritet") or 0)
                except Exception:
                    return 0
            kjerne = max(range(len(lag)), key=lambda i: (pri(lag[i][2]), lag[i][1])) if lag else 0
            nivaa = []
            z = y1
            for i, (navn, t, m) in enumerate(lag):
                if himling:
                    etikett = "OK himling" if i == 0 else None
                elif i == 0:
                    etikett = "OK tak" if tak else "OK ferdig gulv"
                elif i == kjerne:
                    etikett = "OK dekke" if not tak else "OK bærende tak"
                else:
                    etikett = f"OK {navn.split(' c/c')[0].split(' +')[0].lower()}" if alle_sjikt and t >= 0.005 else None
                if etikett:
                    nivaa.append((z, etikett))
                z -= t * skal
            if himling:
                nivaa.append((y0, "UK himling"))
            elif alle_sjikt:
                nivaa.append((y0, "UK tak" if tak else "UK dekke"))
            # slå sammen nivåer som ligger nærmere enn 8 mm
            ut = []
            for z_, e_ in nivaa:
                if ut and abs(ut[-1][0] - z_) < 0.008:
                    continue
                ut.append((z_, e_))
            xm = x1 + 0.25
            for i, (z_, e_) in enumerate(ut):
                tekst = self.kotetekst(z_, e_)
                prim.append({"t": "linje", "a": (x1, z_), "b": (xm + 0.35, z_), "lag": "maal"})
                prim.append({"t": "kotemerke", "p": (xm + 0.15, z_), "lag": "maal"})
                prim.append({"t": "tekst", "p": (xm + 0.45, z_), "tekst": tekst, "h": 2.0, "lag": "maal", "anker": "start", "dy": -0.8 + (1.9 if i and abs(ut[i - 1][0] - z_) < 0.06 else 0)})
        return prim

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
        egne = [{"id": "fasade-" + f["id"], "navn": f["navn"], "p1": f["p1"], "p2": f["p2"], "dybde": f["dybde"], "snittId": f["id"], "egen": True}
                for f in self.egne_fasader()]
        if not v_alle:
            return egne
        v = np.array(v_alle)
        x0, y0 = v.min(0) - 3
        x1, y1 = v.max(0) + 3
        return [
            {"id": "fasade-s", "navn": "Fasade sør", "p1": [x0, y0], "p2": [x1, y0]},
            {"id": "fasade-n", "navn": "Fasade nord", "p1": [x1, y1], "p2": [x0, y1]},
            {"id": "fasade-o", "navn": "Fasade øst", "p1": [x1, y0], "p2": [x1, y1]},
            {"id": "fasade-v", "navn": "Fasade vest", "p1": [x0, y1], "p2": [x0, y0]},
        ] + egne

    def lagre_snitt(self, navn, p1, p2, dybde=50.0, art="snitt"):
        def fn():
            a = API("root.create_entity", self.f, ifc_class="IfcAnnotation", name=navn)
            a.ObjectType = "DRAWING"
            prosjekt = self.f.by_type("IfcProject")[0]
            try:
                API("aggregate.assign_object", self.f, relating_object=(self.f.by_type("IfcSite") or [prosjekt])[0], products=[a])
            except Exception:
                pass
            if math.dist(p1[:2], p2[:2]) < 0.3:
                raise ValueError("Linjen er for kort – dra minst 300 mm")
            self._pset(a, "ViddeArch_Snitt", {"P1": f"{p1[0]:.4f},{p1[1]:.4f}", "P2": f"{p2[0]:.4f},{p2[1]:.4f}", "Dybde": float(dybde),
                                               **({"Art": "fasade"} if art == "fasade" else {})})
            return {"id": a.GlobalId}, set()
        return self.kjor(fn)[0]

    def _situasjon_i_fasade(self, o, u, se, tz, rekkevidde=60.0):
        """Nabobygg og eiendomsgrense i fasaden, som søknadstegninger viser dem: nabobyggets silhuett (fra terreng til
        mønehøyden) stiplet med navn og høyde, og eiendomsgrensen som loddrette strek-prikk-linjer ved tomtens ytterkanter."""
        prim = []
        try:
            sit = self.situasjon()
        except Exception:
            return prim
        s_ = lambda q: float((np.array([q[0], q[1], 0.0]) - o) @ u)
        d_ = lambda q: float((np.array([q[0], q[1], 0.0]) - o) @ se)
        for nb in sit.get("nabobygg") or []:
            pts = nb.get("punkter") or []
            if len(pts) < 3 or nb.get("hoyde") in (None, ""):
                continue
            if max(abs(d_(q)) for q in pts) > rekkevidde:
                continue
            h = float(nb["hoyde"])
            a, b = min(s_(q) for q in pts), max(s_(q) for q in pts)
            for p_, q_ in (((a, tz), (a, h)), ((a, h), (b, h)), ((b, h), (b, tz))):
                prim.append({"t": "linje", "a": p_, "b": q_, "lag": "projeksjon", "stiplet": True})
            navn = (nb.get("navn") or "Nabobygg").strip()
            prim.append({"t": "tekst", "p": ((a + b) / 2, h + 0.4), "tekst": f"{navn}  {self.kotetekst(h, 'møne')}", "h": 2.2, "lag": "tekst"})
        for g in sit.get("grense") or []:
            pts = g.get("punkter") or []
            if len(pts) < 2:
                continue
            ss = [s_(q) for q in pts]
            for x in (min(ss), max(ss)):
                prim.append({"t": "linje", "a": (x, tz - 0.8), "b": (x, tz + 3.0), "lag": "snittlinje", "strekprikk": True})
                prim.append({"t": "tekst", "p": (x, tz + 3.4), "tekst": "Eiendomsgrense", "h": 2.0, "lag": "maal"})
        return prim

    MARKORTYPER = ("iso", "kort", "sirkel")
    DETALJTYPER = ("sirkel", "boble", "merkelapp")

    def markorinnstillinger(self):
        d = uel.get_pset(self.f.by_type("IfcProject")[0], "ViddeArch_Markorer") or {} if self.f is not None else {}
        snitt = d.get("Snitt") if d.get("Snitt") in self.MARKORTYPER else "iso"
        detalj = d.get("Detalj") if d.get("Detalj") in self.DETALJTYPER else "sirkel"
        return {"snitt": snitt, "typer": list(self.MARKORTYPER), "detalj": detalj, "detaljtyper": list(self.DETALJTYPER),
                "hoydemaal": bool(d.get("Hoydemaal", False)), "farger": bool(d.get("Farger", False))}

    def sett_markorer(self, snitt=None, detalj=None, hoydemaal=None, farger=None):
        if snitt is not None and snitt not in self.MARKORTYPER:
            raise ValueError("Ukjent markørtype")
        if detalj is not None and detalj not in self.DETALJTYPER:
            raise ValueError("Ukjent markørtype")

        def fn():
            ny = {}
            if snitt is not None:
                ny["Snitt"] = snitt
            if detalj is not None:
                ny["Detalj"] = detalj
            if hoydemaal is not None:
                ny["Hoydemaal"] = bool(hoydemaal)
            if farger is not None:
                ny["Farger"] = bool(farger)
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Markorer", ny)
            return self.markorinnstillinger(), set()
        return self.kjor(fn)[0]

    def _ark_for_tegning(self, tegning_id):
        """Nummeret på arket (layouten) tegningen ligger på, til detaljbobler (D1 over streken, arket under)."""
        try:
            for lay in self.layouter().get("layouter", []):
                if any(p.get("tegning") == tegning_id for p in lay.get("tegninger") or []):
                    return lay.get("nummer") or lay.get("navn") or ""
        except Exception:
            pass
        return ""

    def _detaljmerke(self, x0, y0, x1, y1, nr, ark=""):
        """Detaljmerket rundt et utsnitt, i prosjektets valgte type: sirkel i hjørnet (standard), boble med nummer over
        strek og arknummer under, eller merkelapp med nummeret i en ramme under utsnittet."""
        art = self.markorinnstillinger()["detalj"] if self.f is not None else "sirkel"
        mm = getattr(self, "_skala_naa", 100) / 1000.0
        prim = []
        if art == "boble":
            # avrundet ramme rundt utsnittet
            r = min(x1 - x0, y1 - y0) * 0.15
            import math as _m
            pts = []
            for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
                for i in range(7):
                    v = _m.radians(a0 + 15 * i)
                    pts.append((cx + r * _m.cos(v), cy + r * _m.sin(v)))
            for a_, b_ in zip(pts, pts[1:] + pts[:1]):
                prim.append({"t": "linje", "a": a_, "b": b_, "lag": "maal", "stiplet": True, "detaljmerke": True})
            R = 5 * mm
            c = (x1 + R * 0.4, y1 + R * 0.4)
            prim.append({"t": "sirkel", "p": c, "r": R, "lag": "maal", "detaljmerke": True})
            prim.append({"t": "linje", "a": (c[0] - R, c[1]), "b": (c[0] + R, c[1]), "lag": "maal", "detaljmerke": True})
            prim.append({"t": "tekst", "p": (c[0], c[1] + 1.2 * mm), "tekst": nr, "h": 3.0, "lag": "tekst", "detaljmerke": True})
            prim.append({"t": "tekst", "p": (c[0], c[1] - 3.6 * mm), "tekst": ark or "–", "h": 2.2, "lag": "tekst", "detaljmerke": True})
            return prim
        for a_, b_ in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            prim.append({"t": "linje", "a": a_, "b": b_, "lag": "maal", "stiplet": True, "detaljmerke": True})
        if art == "merkelapp":
            w, h = 14 * mm, 6 * mm
            bx, by = x0, y0 - h - 1.5 * mm
            for a_, b_ in (((bx, by), (bx + w, by)), ((bx + w, by), (bx + w, by + h)), ((bx + w, by + h), (bx, by + h)), ((bx, by + h), (bx, by))):
                prim.append({"t": "linje", "a": a_, "b": b_, "lag": "maal", "detaljmerke": True})
            prim.append({"t": "tekst", "p": (bx + w / 2, by + h / 2 - 1.0 * mm), "tekst": f"Detalj {nr}", "h": 2.5, "lag": "tekst", "detaljmerke": True})
            return prim
        prim.append({"t": "sirkel", "p": (x1, y1), "r": 0.35, "lag": "maal", "detaljmerke": True})
        prim.append({"t": "tekst", "p": (x1, y1 - 0.08), "tekst": nr, "h": 2.5, "lag": "tekst", "detaljmerke": True})
        return prim

    def _snittmarkorer(self, skala):
        """Snittlinjer i planen (NS-EN ISO 128-50): tynn strek-prikk-linje, tykk i endene og der den knekker, med piler
        som viser synsretningen og snittets bokstav. Typen velges for prosjektet: iso, kort (bare endene) eller sirkel."""
        mm = float(skala) / 1000.0  # én millimeter på papiret, i meter i modellen
        art = self.markorinnstillinger()["snitt"]
        prim = []
        for fa in self.egne_fasader():
            p1, p2 = np.array(fa["p1"][:2], float), np.array(fa["p2"][:2], float)
            L = float(np.linalg.norm(p2 - p1))
            if L < 1e-6:
                continue
            u = (p2 - p1) / L
            se = np.array([-u[1], u[0]])
            c = (p1 + p2) / 2
            r = 4.5 * mm
            # fasademarkør: sirkel med fylt halvdel mot synsretningen og navnet ved siden av, tynn linje for fasadeplanet
            prim.append({"t": "linje", "a": tuple(p1), "b": tuple(p2), "lag": "snittlinje", "stiplet": True, "snittmerke": True})
            prim.append({"t": "sirkel", "p": tuple(c), "r": r, "lag": "snittlinje", "snittmerke": True})
            halv = [tuple(c + u * r * math.cos(t_) + se * r * math.sin(t_)) for t_ in np.linspace(0, math.pi, 13)]
            prim.append({"t": "flate", "ytre": halv + [halv[0]], "hull": [], "fyll": "#111111", "lag": "snittlinje", "snittmerke": True})
            spiss = [tuple(c + se * r * 1.8), tuple(c + u * r * 0.55 + se * r * 0.83), tuple(c - u * r * 0.55 + se * r * 0.83)]
            prim.append({"t": "flate", "ytre": spiss + [spiss[0]], "hull": [], "fyll": "#111111", "lag": "snittlinje", "snittmerke": True})
            prim.append({"t": "tekst", "p": tuple(c - se * (r + 4 * mm)), "tekst": fa["navn"], "h": 2.5, "lag": "tekst", "snittmerke": True})
        for sn in self.snitt():
            p1, p2 = np.array(sn["p1"][:2], float), np.array(sn["p2"][:2], float)
            L = float(np.linalg.norm(p2 - p1))
            if L < 1e-6:
                continue
            u = (p2 - p1) / L
            se = np.array([-u[1], u[0]])  # synsretningen, som i snittegningen
            navn = (sn.get("navn") or "").strip()
            bokstav = navn[6:].strip() if navn.lower().startswith("snitt ") else navn
            bokstav = bokstav or "A"
            ende = min(10 * mm, L / 3)
            if art == "iso":
                prim.append({"t": "linje", "a": tuple(p1 + u * ende), "b": tuple(p2 - u * ende), "lag": "snittlinje", "strekprikk": True, "snittmerke": True})
            for p, inn in ((p1, u), (p2, -u)):
                if art in ("iso", "kort"):
                    prim.append({"t": "linje", "a": tuple(p), "b": tuple(p + inn * ende), "lag": "snittmerke", "snittmerke": True})
                    # pil i synsretningen fra enden av linjen
                    rot = p + inn * (2 * mm)
                    spiss = rot + se * (7 * mm)
                    b1 = rot + se * (3.5 * mm) + inn * (1.6 * mm)
                    b2 = rot + se * (3.5 * mm) - inn * (1.6 * mm)
                    prim.append({"t": "linje", "a": tuple(rot), "b": tuple(rot + se * (3.5 * mm)), "lag": "snittlinje", "snittmerke": True})
                    prim.append({"t": "flate", "ytre": [tuple(spiss), tuple(b1), tuple(b2), tuple(spiss)], "hull": [], "fyll": "#111111", "lag": "snittlinje", "snittmerke": True})
                    tp = p - inn * (3.5 * mm) + se * (3.5 * mm) - np.array([0.0, 1.7 * mm])
                    prim.append({"t": "tekst", "p": tuple(tp), "tekst": bokstav, "h": 5.0, "lag": "tekst", "anker": "midt", "snittmerke": True})
                else:  # sirkel med bokstav og en fylt trekant mot synsretningen
                    r = 4 * mm
                    c = p - inn * r
                    prim.append({"t": "linje", "a": tuple(c + inn * r), "b": tuple(p + inn * ende), "lag": "snittmerke", "snittmerke": True})
                    prim.append({"t": "sirkel", "p": tuple(c), "r": r, "lag": "snittlinje", "snittmerke": True})
                    prim.append({"t": "flate", "ytre": [tuple(c + se * (1.9 * r)), tuple(c + inn * r * 0.7 + se * r * 0.714), tuple(c - inn * r * 0.7 + se * r * 0.714), tuple(c + se * (1.9 * r))],
                                 "hull": [], "fyll": "#111111", "lag": "snittlinje", "snittmerke": True})
                    prim.append({"t": "tekst", "p": (float(c[0]), float(c[1] - 1.4 * mm)), "tekst": bokstav, "h": 4.0, "lag": "tekst", "anker": "midt", "snittmerke": True})
            if art == "sirkel":
                prim.append({"t": "linje", "a": tuple(p1 + u * ende), "b": tuple(p2 - u * ende), "lag": "snittlinje", "strekprikk": True, "snittmerke": True})
        return prim

    def egne_fasader(self):
        """Fasader og oppriss tegnet med Fasade-verktøyet."""
        return [x for x in self.snitt(alle=True) if x.get("art") == "fasade"]

    def snitt(self, alle=False):
        ut = []
        for a in self.alle("IfcAnnotation"):
            d = uel.get_pset(a, "ViddeArch_Snitt")
            if d and (alle or d.get("Art") != "fasade"):
                ut.append({"id": a.GlobalId, "navn": a.Name or "Snitt", "p1": list(map(float, d["P1"].split(","))),
                           "p2": list(map(float, d["P2"].split(","))), "dybde": float(d.get("Dybde") or 50), "art": d.get("Art") or "snitt"})
        return ut

    def tegninger(self):
        """Alle tegninger i prosjektet: én plan per etasje, fire fasader og de lagrede snittene."""
        ut = []
        try:
            if any(self.situasjon().values()) or self.f.by_type("IfcGeographicElement"):
                ut.append({"id": "situasjon", "type": "situasjon", "navn": "Situasjonsplan"})
        except Exception:
            pass
        ut += [{"id": "plan-" + s["id"], "type": "plan", "navn": f"Plan – {s['navn']}", "etasje": s["id"]} for s in self.etasjer()]
        ut += [{**x, "type": "fasade"} for x in self.fasader()]
        ut += [{**x, "id": "snitt-" + x["id"], "snittId": x["id"], "type": "snitt"} for x in self.snitt()]
        ut += [{"id": "ark-" + a["id"], "type": "arbeidsark", "navn": a["navn"], "ark": a["id"]} for a in self.arbeidsark()]
        if self.nokkelnotater():
            ut.append({"id": "nokkelliste", "type": "nokkelliste", "navn": "Nøkkelliste"})
        try:
            ut += self.oppriss_defs()
        except Exception:
            pass
        try:
            ut += self.markor_oppriss_defs()
        except Exception:
            pass
        try:
            ut += self.visning_defs()
        except Exception:
            pass
        try:
            ut += self.skjema_defs()
        except Exception:
            pass
        try:
            ut += self.takplan_def()
        except Exception:
            pass
        try:
            ut += self.himlingsplan_defs()
        except Exception:
            pass
        try:
            ut += self.brannplan_defs()
        except Exception:
            pass
        try:
            ut += self.hullplan_defs()
        except Exception:
            pass
        try:
            ut += self.enhetsplan_defs()
        except Exception:
            pass
        try:
            ut += self.tilgjengelighetsplan_defs()
        except Exception:
            pass
        try:
            ut += self.arealplan_defs()
        except Exception:
            pass
        try:
            ut += self.romkort_defs()
        except Exception:
            pass
        try:
            if self.brannplan_defs():
                ut += self.romningsplan_defs()  # rømningsplanen følger brannplanen (når det finnes brannceller)
        except Exception:
            pass
        try:
            if self.georeferanse().get("satt"):
                ut += self.utsettingsplan_defs()  # utsettingsplanen vises når prosjektet er knyttet til kartet
        except Exception:
            pass
        try:
            if self.skyggeinnstillinger()["aktiv"]:
                st = self.skyggeinnstillinger()
                ut.append({"id": "skyggediagram", "type": "skygge", "navn": "Skyggediagram " + "–".join(st["dato"].split("-")[::-1]).replace("–", ".")})
        except Exception:
            pass
        try:
            ut += self.detalj_defs()
        except Exception:
            pass
        return ut

    def _snittdetaljer(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Detaljer") or {}
        try:
            return json.loads(d.get("Liste") or "[]")
        except Exception:
            return []

    def lagre_snittdetalj(self, kilde, boks, nummer="D1", navn="", skala=10):
        """Detalj fra et snitt eller en fasade: rammen er i tegningens koordinater (meter langs snittet og høyde)."""
        if not kilde or not any(t["id"] == kilde for t in self.tegninger()):
            raise ValueError("Fant ikke tegningen detaljen skal tas fra")
        b = [float(x) for x in boks]
        if len(b) != 4 or abs(b[2] - b[0]) < 0.05 or abs(b[3] - b[1]) < 0.05:
            raise ValueError("Detaljrammen er for liten – dra en større ramme")
        b = [min(b[0], b[2]), min(b[1], b[3]), max(b[0], b[2]), max(b[1], b[3])]
        liste = self._snittdetaljer()
        ny = {"id": uuid.uuid4().hex[:10], "kilde": kilde, "boks": b, "nummer": str(nummer or "D1"), "navn": str(navn or ""), "skala": float(skala)}
        liste.append(ny)

        def fn():
            p = self.f.by_type("IfcProject")[0]
            eks = (uel.get_psets(p) or {}).get("ViddeArch_Detaljer")
            ps = self.f.by_id(eks["id"]) if eks else API("pset.add_pset", self.f, product=p, name="ViddeArch_Detaljer")
            API("pset.edit_pset", self.f, pset=ps, properties={"Liste": json.dumps(liste, ensure_ascii=False)})
            return {"detalj": ny}, set()
        return self.kjor(fn)[0]

    def slett_snittdetalj(self, did):
        liste = [d for d in self._snittdetaljer() if d.get("id") != did]

        def fn():
            p = self.f.by_type("IfcProject")[0]
            eks = (uel.get_psets(p) or {}).get("ViddeArch_Detaljer")
            if eks:
                API("pset.edit_pset", self.f, pset=self.f.by_id(eks["id"]), properties={"Liste": json.dumps(liste, ensure_ascii=False)})
            return {"ok": True}, set()
        return self.kjor(fn)[0]

    def _detaljmerker(self, kilde):
        """Rammen og nummeret til detaljene som er tatt fra denne tegningen."""
        prim = []
        for d in self._snittdetaljer():
            if d.get("kilde") != kilde:
                continue
            x0, y0, x1, y1 = d["boks"]
            prim += self._detaljmerke(x0, y0, x1, y1, d.get("nummer") or "D", self._ark_for_tegning("sdetalj-" + d["id"]) if self.markorinnstillinger()["detalj"] == "boble" else "")
        return prim

    def detalj_defs(self):
        """Detaljtegninger: utsnitt av planen i stor målestokk (1:5, 1:10, 1:20) fra detaljmarkører."""
        def passer(boks, skala):
            # minste målestokk (mest detaljert) som får rammen inn på et A3-ark ved siden av tittelfeltet
            w, h = boks[2] - boks[0], boks[3] - boks[1]
            for s in sorted({float(skala), 1.0, 2.0, 5.0, 10.0, 20.0, 50.0}):
                if s >= float(skala) and w * 1000 / s <= 380 and h * 1000 / s <= 215:
                    return s
            return 50.0
        ut = [{"id": "sdetalj-" + d["id"], "type": "detalj", "navn": f"Detalj {d.get('nummer') or 'D'} {d.get('navn') or ''}".strip(), "kilde": d["kilde"],
               "boks": d["boks"], "skala": passer(d["boks"], d.get("skala") or 10), "detaljId": d["id"]} for d in self._snittdetaljer()]
        for s in self.etasjer():
            e = self.etasje(s["id"])
            for a in [x for x in uel.get_decomposition(e) if x.is_a("IfcAnnotation")]:
                d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
                if d.get("Art") != "detalj":
                    continue
                pts = [list(map(float, q.split(","))) for q in (d.get("Punkter") or "").split(";") if q]
                if len(pts) < 2:
                    continue
                boks = [min(pts[0][0], pts[1][0]), min(pts[0][1], pts[1][1]), max(pts[0][0], pts[1][0]), max(pts[0][1], pts[1][1])]
                nr = d.get("Nummer") or "D"
                ut.append({"id": "detalj-" + a.GlobalId, "type": "detalj", "navn": f"Detalj {nr} {d.get('Tekst') or ''}".strip(), "etasje": s["id"],
                           "boks": boks, "skala": passer(boks, d.get("Skala") or 10)})
        return ut

    def _klipp(self, prim, boks):
        """Klipper tegningen til detaljrammen. Linjer og flater kuttes ved rammen; tekst og symboler beholdes når de ligger innenfor."""
        from shapely.geometry import LineString, Polygon, box as sbox
        B = sbox(*boks)
        ut = []
        for p in prim:
            t = p["t"]
            if t == "linje":
                g = LineString([p["a"], p["b"]]).intersection(B)
                for gg in getattr(g, "geoms", [g]):
                    if gg.geom_type == "LineString" and gg.length > 1e-6:
                        c = list(gg.coords)
                        ut.append({**p, "a": c[0][:2], "b": c[-1][:2]})
            elif t == "flate":
                try:
                    g = Polygon(p["ytre"], p.get("hull") or []).buffer(0).intersection(B)
                except Exception:
                    continue
                for gg in getattr(g, "geoms", [g]):
                    if gg.geom_type == "Polygon" and gg.area > 1e-9:
                        ut.append({**p, "ytre": list(gg.exterior.coords), "hull": [list(h.coords) for h in gg.interiors]})
            elif t in ("tekst", "kotemerke", "strek"):
                x, y = p["p"][:2]
                if boks[0] <= x <= boks[2] and boks[1] <= y <= boks[3]:
                    ut.append(p)
            elif t in ("sirkel", "bue"):
                x, y = p["p"][:2]
                if boks[0] - p["r"] <= x <= boks[2] + p["r"] and boks[1] - p["r"] <= y <= boks[3] + p["r"]:
                    ut.append(p)
            else:
                ut.append(p)
        return ut

    def tegn(self, def_):
        if def_.get("lag") is not None:
            gammel = getattr(self, "_lag_synlige", None)
            self._lag_synlige = set(def_["lag"])
            try:
                return self._tegn_def({**def_, "lag": None})
            finally:
                self._lag_synlige = gammel
        return self._tegn_def(def_)

    def _tegn_def(self, def_):
        # sjikt: «auto» = med lagoppbygging i 1:50 og mer detaljert (snitt: 1:100), forenklet fyll i 1:200
        sj = def_.get("sjikt", "auto")
        self._arbeid_naa = self._arbeid(def_)
        # arbeidstegninger viser alltid oppbyggingen med sjikt og skravur, også i 1:100
        # snitt og fasader viser alle sjikt (også isolasjonen) i 1:100; planer får forenklet fyll først fra 1:100
        grense = 100 if def_.get("type") in ("snitt", "fasade", "detalj") else 50
        sjikt = sj is True or sj == "alltid" or (sj == "auto" and (float(def_.get("skala") or 100) <= grense or self._arbeid_naa))
        # koter på alle sjikt: «auto» = i detaljsnitt (1:20 og mer detaljert), ellers bare OK ferdig gulv og OK dekke
        self._skala_naa = float(def_.get("skala") or 100)
        self._farger_naa = bool(def_["farger"]) if "farger" in def_ else (self.markorinnstillinger().get("farger") if self.f is not None else False)
        self._konstruksjon = "kjerne" if def_.get("konstruksjon") == "kjerne" else "hele"
        if self._konstruksjon == "kjerne":
            sjikt = True  # kjernen vises som sjikt, ellers er det ingenting å skille
        ks = def_.get("koteSjikt", "auto")
        self._koter_alle_sjikt = ks == "alle" or (ks == "auto" and float(def_.get("skala") or 100) <= 20)
        if def_["type"] == "situasjon":
            return self._tegn_situasjon()
        if def_["type"] == "arbeidsark":
            return self.tegn_arbeidsark(def_["ark"])
        if def_["type"] == "nokkelliste":
            return self.tegn_nokkelliste()
        if def_["type"] == "detalj" and def_.get("kilde"):
            # detalj fra snitt eller fasade: kildetegningen med alle sjikt og koter, klippet til rammen
            kilde = next((t for t in self.tegninger() if t["id"] == def_["kilde"]), None)
            if kilde is None:
                raise ValueError("Fant ikke tegningen detaljen skal tas fra")
            t = self.tegn({**kilde, "sjikt": "alltid", "koteSjikt": "alle", "skala": def_.get("skala", 10), "konstruksjon": def_.get("konstruksjon")})
            prim = [p for p in self._klipp(t["prim"], def_["boks"]) if not p.get("detaljmerke")]
            return {**t, "prim": prim, "navn": def_.get("navn", "Detalj")}
        if def_["type"] == "detalj":
            # detalj: planen med alle sjikt og koter, klippet til rammen
            self._koter_alle_sjikt = True
            t = self.tegn_plan(def_["etasje"], def_.get("kutt", 1.2), False, def_.get("renovering", ""), sjikt=True)
            boks = def_["boks"]
            prim = [p for p in self._klipp(t["prim"], boks) if not p.get("detaljmerke")]
            return {**t, "prim": prim, "navn": def_.get("navn", "Detalj")}
        if def_["type"] == "liste":
            return self.tegn_skjema(def_["id"])
        if def_["type"] == "takplan":
            return self.tegn_takplan()
        if def_["type"] == "himlingsplan":
            return self.tegn_himlingsplan(def_["etasje"])
        if def_["type"] == "utsetting":
            return self.tegn_utsettingsplan()
        if def_["type"] == "brannplan":
            return self.tegn_brannplan(def_["etasje"])
        if def_["type"] == "romningsplan":
            return self.tegn_romningsplan(def_["etasje"])
        if def_["type"] == "hullplan":
            return self.tegn_hullplan(def_["etasje"])
        if def_["type"] == "enhetsplan":
            return self.tegn_enhetsplan(def_["etasje"])
        if def_["type"] == "tilgjengelighetsplan":
            return self.tegn_tilgjengelighetsplan(def_["etasje"], def_.get("skala", 50))
        if def_["type"] == "arealplan":
            return self.tegn_arealplan(def_["etasje"], def_.get("skala", 100))
        if def_["type"] == "romkort":
            return self.tegn_romkort(def_["rom"], def_.get("skala", 50))
        if def_["type"] == "skygge":
            return self.tegn_skyggediagram(def_.get("dato"), def_.get("tider"))
        if def_["type"] == "plan":
            return self.tegn_plan(def_["etasje"], def_.get("kutt", 1.2), def_.get("automaal", True), def_.get("renovering", ""), sjikt=sjikt)
        ekstra = [] if def_.get("_uten_2d") else self._visning_prim(def_.get("id"))
        if def_["type"] == "oppriss" and def_.get("markor"):
            info = {"kote": def_["kote"], "hoyde": def_["hoyde"], "overflater": {}}
            t = self.tegn_vertikal(def_["p1"], def_["p2"], def_.get("dybde", 8.0), kutt=False, navn=def_.get("navn", ""), klipp=info, sjikt=sjikt)
            return {**t, "prim": t["prim"] + ekstra}
        if def_["type"] == "oppriss":
            sp = self.f.by_guid(def_["rom"])
            _, kote, H = self._rom_polygon(sp)
            info = {"kote": kote, "hoyde": H, "overflater": self.overflater(sp)}
            t = self.tegn_vertikal(def_["p1"], def_["p2"], def_.get("dybde", 8.0), kutt=False, navn=def_.get("navn", ""), klipp=info, sjikt=sjikt)
            return {**t, "prim": t["prim"] + ekstra}
        t = self.tegn_vertikal(def_["p1"], def_["p2"], def_.get("dybde", 50.0), kutt=def_["type"] == "snitt", navn=def_.get("navn", ""), sjikt=sjikt)
        t["prim"] = t["prim"] + ekstra
        try:
            t["prim"] = t["prim"] + self._detaljmerker(def_.get("id"))
        except Exception:
            pass
        return t

    # ---------------------------------------------------------------- SVG
    @staticmethod
    def _grenser(prim, skala=None):
        """Yttergrensen til tegningen i modellmål. Med målestokk tas tekstenes bredde og høyde med (anslått ut fra antall tegn),
        så tekst ytterst ikke blir kuttet på arket."""
        xs, ys = [], []
        for p in prim:
            if p["t"] == "tekst" and skala:
                h = float(p.get("h", 2.5)) * float(skala) / 1000.0
                w = len(str(p.get("tekst", ""))) * h * 0.58
                x, y = float(p["p"][0]), float(p["p"][1]) - float(p.get("dy", 0)) * float(skala) / 1000.0
                a = p.get("anker")
                xa, xb = (x, x + w) if a == "start" else (x - w, x) if a == "end" else (x - w / 2, x + w / 2)
                xs += [xa, xb]; ys += [y - h * 0.3, y + h]
                continue
            if p["t"] == "flate":
                for x, y in p["ytre"]:
                    xs.append(x); ys.append(y)
            elif p["t"] in ("linje", "bilde"):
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
        try:
            penn = self.penner_for(skala) if self.f is not None else {}
            regler = [r for r in self._grafikk()["regler"] if r.get("aktiv", True)] if self.f is not None else []
        except Exception:
            penn, regler = {}, []
        overst = {}
        for p in prim:
            n_for = len(ut)
            self._svg_prim(p, ut, penn, regler, overst, X, Y, k, farge)
            if p.get("el") and len(ut) > n_for:
                # elementets id på hver strek og flate: tegningsvisningen kan velge og redigere det
                el = str(p["el"]).replace('"', "")
                for i in range(n_for, len(ut)):
                    s0 = ut[i]
                    j = s0.find(" ")
                    if s0.startswith("<") and j > 0:
                        ut[i] = s0[:j] + f' data-el="{el}"' + s0[j:]
        return "\n".join(ut)

    def _svg_prim(self, p, ut, penn, regler, overst, X, Y, k, farge):
        if True:
            w = penn.get(p.get("lag"), STREK.get(p.get("lag"), 0.18))
            if p["t"] == "flate" and regler and p.get("el"):
                if p["el"] not in overst:
                    overst[p["el"]] = self.overstyring_for(p["el"], regler)
                if overst[p["el"]]:
                    p = {**p, "fyll": overst[p["el"]]}
            if p["t"] == "flate":
                d = "M" + "L".join(f"{X(x):.3f},{Y(y):.3f}" for x, y in p["ytre"]) + "Z"
                for h in p.get("hull") or []:
                    d += "M" + "L".join(f"{X(x):.3f},{Y(y):.3f}" for x, y in h) + "Z"
                fyll = p.get("fyll") or "none"
                strek = "none" if p.get("strek0") else (p.get("strek") or farge)
                st = ' stroke-dasharray="1.6 1"' if p.get("stiplet") else ""
                op = f' fill-opacity="{float(p["opasitet"]):.2f}"' if p.get("opasitet") is not None else ""
                if p.get("opasitet") is not None and not p.get("strek"):
                    strek = "none"
                ut.append(f'<path d="{d}" fill="{fyll}"{op} fill-rule="evenodd" stroke="{strek}" stroke-width="{w}" stroke-linejoin="round"{st}/>')
            elif p["t"] == "linje":
                st = ' stroke-dasharray="1.6 1"' if p.get("stiplet") else ""
                if p.get("strekprikk"):
                    st = ' stroke-dasharray="8 1.2 0.6 1.2"'  # lang strek – prikk (snittlinje, ISO 128)
                if p.get("linjetype"):
                    m = self.linjemonster(p["linjetype"]) if hasattr(self, "linjemonster") else None
                    st = f' stroke-dasharray="{" ".join(f"{v:g}" for v in m)}"' if m else ""
                if p.get("w"):
                    w = float(p["w"])
                ww = max(float(w) * 2.5, 0.35) if p.get("tykk") else w  # skråstreken på mål er tykkere (ISO 129)
                ut.append(f'<line x1="{X(p["a"][0]):.3f}" y1="{Y(p["a"][1]):.3f}" x2="{X(p["b"][0]):.3f}" y2="{Y(p["b"][1]):.3f}" stroke="{p.get('farge') or farge}" stroke-width="{ww}" stroke-linecap="round"{st}/>')
            elif p["t"] == "sirkel" and (p.get("linjetype") or p.get("w")) and not p.get("stiplet_bare"):
                m = self.linjemonster(p.get("linjetype")) if p.get("linjetype") and hasattr(self, "linjemonster") else None
                st = f' stroke-dasharray="{" ".join(f"{v:g}" for v in m)}"' if m else ""
                ut.append(f'<circle cx="{X(p["p"][0]):.3f}" cy="{Y(p["p"][1]):.3f}" r="{p["r"] * k:.3f}" fill="none" stroke="{farge}" stroke-width="{p.get("w") or w}"{st}/>')
            elif p["t"] == "sirkel" and p.get("stiplet"):
                ut.append(f'<circle cx="{X(p["p"][0]):.3f}" cy="{Y(p["p"][1]):.3f}" r="{p["r"] * k:.3f}" fill="none" stroke="{farge}" stroke-width="{w}" stroke-dasharray="1.6 1"/>')
            elif p["t"] == "sirkel":
                ut.append(f'<circle cx="{X(p["p"][0]):.3f}" cy="{Y(p["p"][1]):.3f}" r="{p["r"] * k:.3f}" fill="{farge if p.get("fylt") else "none"}" stroke="{farge}" stroke-width="{w}"/>')
            elif p["t"] == "bue":
                r = p["r"] * k
                a0, a1 = math.radians(p["fra"]), math.radians(p["til"])
                x0, y0 = X(p["p"][0]) + r * math.cos(a0), Y(p["p"][1]) - r * math.sin(a0)
                x1, y1 = X(p["p"][0]) + r * math.cos(a1), Y(p["p"][1]) - r * math.sin(a1)
                ut.append(f'<path d="M{x0:.3f},{y0:.3f} A{r:.3f},{r:.3f} 0 0 0 {x1:.3f},{y1:.3f}" fill="none" stroke="{farge}" stroke-width="{w}"/>')
            elif p["t"] == "bue3":
                (a, m, b) = p["p"]
                ut.append(f'<path d="M{X(a[0]):.3f},{Y(a[1]):.3f} Q{X(2 * m[0] - (a[0] + b[0]) / 2):.3f},{Y(2 * m[1] - (a[1] + b[1]) / 2):.3f} {X(b[0]):.3f},{Y(b[1]):.3f}" fill="none" stroke="{farge}" stroke-width="{w}"/>')
            elif p["t"] == "bilde":
                xa, ya, xb, yb = X(p["a"][0]), Y(p["a"][1]), X(p["b"][0]), Y(p["b"][1])
                ut.append(f'<image href="{html.escape(p["data"])}" x="{min(xa, xb):.3f}" y="{min(ya, yb):.3f}" width="{abs(xb - xa):.3f}" height="{abs(yb - ya):.3f}" preserveAspectRatio="none"/>')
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
                    return
                stil = (' font-weight="700"' if p.get("fet") else "") + (' font-style="italic"' if p.get("kursiv") else "") + \
                    (f' font-family="{html.escape(p["skrift"])}"' if p.get("skrift") else "")
                ut.append(f'<text x="{x:.3f}" y="{y:.3f}" font-size="{p.get("h", 2.5)}" text-anchor="{anker}" fill="{p.get("farge") or farge}"{rot}{stil}>{html.escape(str(p["tekst"]))}</text>')

    def _skalastav(self, skala, x, y):
        """Grafisk målestokk: fire felt annenhver svart, i meter eller fot."""
        k = 1000.0 / skala  # mm papir per meter
        imp = self.f is not None and self.enhetssystem() == "imperial"
        if imp:
            kand, faktor, enhet = (4, 8, 16, 20, 40, 80, 100, 200, 400, 800), 0.3048, "ft"
        else:
            kand, faktor, enhet = (1, 2, 4, 5, 10, 20, 50, 100, 200, 500), 1.0, "m"
        L = next((c for c in kand if 40 <= c * faktor * k <= 100), min(kand, key=lambda c: abs(c * faktor * k - 60)))
        b = L * faktor * k
        d = []
        for i in range(4):
            d.append(f'<rect x="{x + b * i / 4:.2f}" y="{y - 1.6:.2f}" width="{b / 4:.2f}" height="1.6" fill="{"#111" if i % 2 == 0 else "#fff"}" stroke="#111" stroke-width="0.2"/>')
        for i in (0, 2, 4):
            v = L * i / 4
            tekst = f"{v:g}"
            d.append(f'<text x="{x + b * i / 4:.2f}" y="{y + 2.6:.2f}" font-size="2" text-anchor="middle" fill="#111">{tekst}</text>')
        d.append(f'<text x="{x + b + 2:.2f}" y="{y:.2f}" font-size="2" fill="#111">{enhet} · {html.escape(self.skalatekst(skala))}</text>')
        return "".join(d)

    def svg_ark(self, tegning, skala=100, format="A3", felt=None):
        """Et helt ark: ramme, tittelfelt og tegningen sentrert i ledig område."""
        felt = felt or {}
        W, H = ARK.get(format, ARK["A3"])
        prim = tegning["prim"]
        x0, y0, x1, y1 = self._grenser(prim, skala)
        k = 1000.0 / skala
        tb_w = 180
        _fylt = any(felt.get(k) for k in ("tiltak", "adresse", "gnrbnr", "tiltakshaver", "ansvarlig", "vedlegg"))
        tb_h = 10.5 * (6 if _fylt else 4)
        venstre, marg = 20, 10
        _revs = felt.get("revisjoner")
        if _revs is None and self.f is not None:
            _revs = self.revisjoner_for(tegning)
        rev_h = (4.5 * (min(4, len(_revs)) + 1) + 1) if _revs else 0
        fri_w, fri_h = W - venstre - marg, H - 2 * marg - tb_h - 4 - rev_h
        tw, th = (x1 - x0) * k, (y1 - y0) * k
        ox = venstre + (fri_w - tw) / 2 - x0 * k
        oy = marg + (fri_h - th) / 2 + y1 * k
        dato = felt.get("dato") or datetime.date.today().strftime("%d.%m.%Y")
        rev = felt.get("revisjon") or (((_revs or [{}])[-1]).get("rev", "") if self.f is not None else "")
        rader = [
            ("Prosjekt", felt.get("prosjekt") or (self.f.by_type("IfcProject")[0].Name or "")),
            ("Tegning", felt.get("tegning") or tegning.get("navn", "")),
            ("Tiltakets art", felt.get("tiltak") or ""), ("Adresse", " · ".join(x for x in (felt.get("adresse"), felt.get("gnrbnr")) if x)),
            ("Tiltakshaver", felt.get("tiltakshaver") or ""), ("Ansvarlig foretak", felt.get("ansvarlig") or felt.get("firma") or ""),
            ("Tegningsnr.", felt.get("nummer") or ""), ("Målestokk", f"{self.skalatekst(skala)} ({format})"),
            ("Dato", dato), ("Rev.", rev),
            ("Tegnet", felt.get("tegnet") or ""), ("Vedleggsnr.", felt.get("vedlegg") or ""),
        ]
        # tomme felt for søknad tas bare med når noen av dem er fylt ut, ellers holdes tittelfeltet kompakt
        if not any(v for k, v in rader[2:6]) and not rader[11][1]:
            rader = [r for i, r in enumerate(rader) if i not in (2, 3, 4, 5, 11)] + [("Firma", felt.get("firma") or "")]
        rad_h = 10.5
        tb_h = rad_h * math.ceil(len(rader) / 2)
        # egen tittelfeltmal (tittelfeltbyggeren) – standardmalen tegnes som før
        mal = felt.get("mal")
        if mal is None and self.f is not None and hasattr(self, "aktiv_tittelfeltmal"):
            mal = self.aktiv_tittelfeltmal()
        bruk_mal = bool(mal) and mal.get("navn") != "Standard (to kolonner)"
        if bruk_mal:
            svg_tb, tb_w, tb_h = self.svg_tittelfelt(mal, {**self.tittelverdier(tegning, skala, format, felt), "nummer": felt.get("nummer") or "", "rev": rev, "dato": dato}, W - marg, H - marg)
            # tegningen må få plass over et høyere tittelfelt
            fri_h = H - 2 * marg - tb_h - 4 - rev_h
            oy = marg + (fri_h - th) / 2 + y1 * k
        tx, ty = W - marg - tb_w, H - marg - tb_h
        tb = [f'<rect x="{tx}" y="{ty}" width="{tb_w}" height="{tb_h}" fill="#fff" stroke="#111" stroke-width="0.35"/>'] if not bruk_mal else [svg_tb]
        kol = [tx, tx + 90]
        for i, (k_, v_) in enumerate(rader if not bruk_mal else []):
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
        if felt.get("logo") and not bruk_mal:
            tb.append(f'<image href="{html.escape(felt["logo"])}" x="{tx - 52}" y="{ty + 2}" width="48" height="{tb_h - 4}" preserveAspectRatio="xMidYMid meet"/>')
        if felt.get("skalastav", True) and prim and tegning.get("type") not in ("liste", "nokkelliste"):
            tb.append(self._skalastav(skala, venstre + 4, H - marg - 5))
        innhold = self.svg_tegning(prim, skala, ox, oy)
        # arealtabell (BYA, BTA og BRA per etasje) øverst til venstre i tegnefeltet når den er valgt
        if felt.get("arealtabell") and self.f is not None:
            try:
                ar = self.arealer()
                rader_a = [(r["etasje"], r["BTA"], r["BRA"]) for r in ar["rader"]]
                ax, ay, rh = venstre + 4, marg + 6, 4.6
                b_ = [44, 22, 22]
                linjer = [("Etasje", "BTA m²", "BRA m²")] + [(n, f"{a:.1f}".replace(".", ","), f"{b:.1f}".replace(".", ",")) for n, a, b in rader_a]
                linjer.append(("Sum", f"{ar['sum']['BTA']:.1f}".replace(".", ","), f"{ar['sum']['BRA']:.1f}".replace(".", ",")))
                if ar.get("BYA") is not None:
                    linjer.append(("BYA", f"{ar['BYA']:.1f}".replace(".", ","), ""))
                tb.append(f'<rect x="{ax}" y="{ay}" width="{sum(b_)}" height="{rh * len(linjer)}" fill="#fff" stroke="#111" stroke-width="0.25"/>')
                for i, rad in enumerate(linjer):
                    y_ = ay + rh * i
                    if i:
                        tb.append(f'<line x1="{ax}" y1="{y_}" x2="{ax + sum(b_)}" y2="{y_}" stroke="#111" stroke-width="{0.25 if i in (1, len(linjer) - (2 if ar.get("BYA") is not None else 1)) else 0.1}"/>')
                    x_ = ax
                    for j, (v_, w_) in enumerate(zip(rad, b_)):
                        anker = "start" if j == 0 else "end"
                        tx_ = x_ + 1.2 if j == 0 else x_ + w_ - 1.2
                        vekt = ' font-weight="600"' if i == 0 or rad[0] in ("Sum", "BYA") else ""
                        tb.append(f'<text x="{tx_}" y="{y_ + 3.3}" font-size="2.3" text-anchor="{anker}"{vekt} fill="#111">{html.escape(str(v_))}</text>')
                        x_ += w_
                tb.append(f'<text x="{ax}" y="{ay + rh * len(linjer) + 3}" font-size="1.7" fill="#555">Arealer etter NS 3940 (forenklet beregning)</text>')
            except Exception:
                pass
        # nordpil på planer (sann nord fra prosjektinformasjonen), øverst til høyre i tegnefeltet
        if tegning.get("type") in ("plan", "situasjon") and not any(p.get("t") == "nordpil" for p in prim):
            try:
                nv = float(self.prosjektinfo().get("nordvinkel") or 0) if self.f is not None else 0.0
            except Exception:
                nv = 0.0
            nx, ny = W - marg - 14, marg + 16
            innhold += (f'<g transform="rotate({-nv:.2f} {nx} {ny})"><circle cx="{nx}" cy="{ny}" r="7" fill="none" stroke="#111" stroke-width="0.3"/>'
                        f'<path d="M{nx},{ny - 6.5} L{nx + 2.6},{ny + 4} L{nx},{ny + 2.4} L{nx - 2.6},{ny + 4} Z" fill="#111"/>'
                        f'<text x="{nx}" y="{ny - 8.2}" font-size="3" text-anchor="middle" fill="#111">N</text></g>')
        sk = []  # den grafiske målestokken (meter eller fot) tegnes med tittelfeltet
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" '
                f'data-ox="{ox:.4f}" data-oy="{oy:.4f}" data-k="{k:.6f}" font-family="Inter, DejaVu Sans, sans-serif">'
                f'<rect width="{W}" height="{H}" fill="#fff"/>'
                f'<rect x="{venstre}" y="{marg}" width="{W - venstre - marg}" height="{H - 2 * marg}" fill="none" stroke="#111" stroke-width="0.5"/>'
                f'<g>{innhold}</g>{"".join(sk)}{"".join(tb)}</svg>')

    # ---------------------------------------------------------------- DXF
    def dxf(self, prim, sti, skala=100):
        """Skriver primitivene som DXF R12 med vår egen skriver, 1:1 i millimeter, med egne lag.
        Teksthøyden settes for målestokken, så teksten blir like stor på papiret som i PDF-en.
        Fylte kuttflater får 45°-skravur som egne linjer (R12 har ikke HATCH)."""
        from egen_dxf import DxfSkriver
        from shapely.geometry import Polygon, LineString
        d = DxfSkriver()
        for navn, farge in {"KUTT": 7, "PROJEKSJON": 8, "ROM": 5, "SYMBOL": 3, "MAAL": 1, "TEKST": 7, "ELEKTRO": 4, "VVS": 140, "REV": 1, "AKSE": 1, "SONE": 3, "SKRAVUR": 8, "SJIKT": 8}.items():
            d.nytt_lag(navn, farge)
        mm = lambda q: (float(q[0]) * 1000.0, float(q[1]) * 1000.0)
        for p in prim:
            lag = (p.get("lag") or "projeksjon").upper()
            t = p["t"]
            if t == "linje":
                d.linje(mm(p["a"]), mm(p["b"]), lag, bool(p.get("stiplet")))
            elif t == "sirkel":
                d.sirkel(mm(p["p"]), p["r"] * 1000.0, lag)
            elif t == "bue":
                d.bue(mm(p["p"]), p["r"] * 1000.0, p["fra"], p["til"], lag)
            elif t == "flate":
                ringer = [p["ytre"]] + list(p.get("hull") or [])
                for ring in ringer:
                    d.polylinje([mm(q) for q in ring], True, lag)
                if p.get("fyll") and p.get("lag") == "kutt":
                    try:
                        poly = Polygon([mm(q) for q in p["ytre"]], [[mm(q) for q in h] for h in (p.get("hull") or [])]).buffer(0)
                        x0, y0, x1, y1 = poly.bounds
                        steg = 1.5 * skala
                        k = x0 - (y1 - y0)
                        while k < x1:
                            snitt = poly.intersection(LineString([(k, y0), (k + (y1 - y0), y1)]))
                            for g in getattr(snitt, "geoms", [snitt]):
                                if g.geom_type == "LineString" and g.length > 0:
                                    c = list(g.coords)
                                    d.linje(c[0], c[-1], "SKRAVUR")
                            k += steg
                    except Exception:
                        pass
            elif t == "bue3":
                d.polylinje([mm(q) for q in p["p"]], False, lag)
            elif t == "strek":
                x, y = mm(p["p"])
                k = 1.0 * skala
                d.linje((x - k, y - k), (x + k, y + k), lag)
            elif t == "kotemerke":
                x, y = mm(p["p"])
                k = 1.5 * skala
                d.polylinje([(x - k, y + 2.5 / 1.5 * k), (x + k, y + 2.5 / 1.5 * k), (x, y)], True, lag)
            elif t == "tekst":
                h = float(p.get("h", 2.5)) * skala
                x, y = mm(p["p"])
                y -= float(p.get("dy", 0)) * skala
                for i, linje in enumerate(str(p["tekst"]).split("\n")):
                    d.tekst((x, y - i * h * 1.4), linje, h, float(p.get("vinkel", 0)), p.get("anker") or "midt", lag)
        return d.lagre(sti)

    @staticmethod
    def dxf2dwg_sti():
        """DWG kommer med vår egen DWG-skriver. Til da: ikke tilgjengelig."""
        return None


class Underlag:
    def underlag(self, sti):
        """Leser et underlag. DWG/DXF gir linjestykker i meter (b64 Float32: x1,y1,x2,y2 …). PDF gis tilbake som fil (b64)."""
        import base64
        ext = os.path.splitext(sti)[1].lower()
        if ext == ".pdf":
            with open(sti, "rb") as fh:
                return {"type": "pdf", "data": base64.b64encode(fh.read()).decode("ascii")}
        if ext == ".dwg":
            raise ValueError("DWG-underlag kommer med vår egen DWG-leser. Lagre fila som DXF og prøv igjen.")
        from egen_dxf import les_linjer
        enhet, linjer = les_linjer(sti)
        seg = []
        for pts in linjer:
            for a, b in zip(pts[:-1], pts[1:]):
                seg.extend([a[0] * enhet, a[1] * enhet, b[0] * enhet, b[1] * enhet])
            if len(seg) > 4_000_000:
                break
        return {"type": "linjer", "v": b64(seg, np.float32), "antall": len(seg) // 4}
