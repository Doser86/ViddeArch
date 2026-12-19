# ViddeArch – armering i betong: lengdejern og bøyler i bjelker, armeringsnett i dekker og vegger, som ekte
# IfcReinforcingBar (sveipet sirkel langs senterlinjen), samlet per bygningsdel. Bøyeliste med posisjon, diameter,
# form, lengde, antall og vekt. Dimensjoneringen er veiledende – armeringen skal prosjekteres av statiker.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
PSET = "ViddeArch_Armering"
JERN = (6, 8, 10, 12, 16, 20, 25, 32)
STANDARD = {"dekning": 0.035, "ub": None, "ob": "2 Ø10", "boyle": 8, "boyleCc": 0.2, "nett": 10, "nettCc": 0.2, "topp": False}


def kg_per_m(d_mm):
    """Vekt av kamstål (kg/m) ut fra diameteren: stålets egenvekt 7850 kg/m³."""
    return 7850 * math.pi * (d_mm / 1000) ** 2 / 4


def _tolk_jern(tekst):
    """«5 Ø12» → (5, 12)."""
    try:
        n, d = str(tekst).replace("ø", "Ø").split("Ø")
        return int(n.strip()), int(d.strip())
    except Exception:
        return None


class Armering:
    def _er_betong(self, el):
        m = uel.get_material(el)
        navn = " ".join(x.Name or "" for x in self.f.traverse(m) if x.is_a("IfcMaterial")) if m else ""
        return "betong" in navn.lower() or "concrete" in navn.lower()

    def _armering_for(self, gid):
        ut = []
        for a in self.f.by_type("IfcElementAssembly"):
            d = uel.get_pset(a, PSET) or {}
            if d.get("Vert") == gid:
                ut.append(a)
        return ut

    def fjern_armering(self, gid):
        def fn():
            berort = set()
            for a in self._armering_for(gid):
                for r in list(a.IsDecomposedBy or []):
                    for b in list(r.RelatedObjects):
                        berort.add(b.GlobalId)
                        API("root.remove_product", self.f, product=b)
                berort.add(a.GlobalId)
                API("root.remove_product", self.f, product=a)
            return {"fjernet": len(berort)}, berort
        return self.kjor(fn)

    def armeringsoppsett(self, el):
        d = uel.get_pset(el, PSET) or {}
        try:
            o = json.loads(d.get("Oppsett") or "{}")
        except Exception:
            o = {}
        return {**STANDARD, **o}

    # ---------- geometri ----------
    def _stang(self, punkter, d_mm, navn, predef):
        P = self.tilp
        pts = [self.f.createIfcCartesianPoint(tuple(float(P(c)) for c in p)) for p in punkter]
        linje = self.f.createIfcPolyline(pts)
        sveip = self.f.createIfcSweptDiskSolid(linje, P(d_mm / 2000), None, None, None)
        el = API("root.create_entity", self.f, ifc_class="IfcReinforcingBar", name=navn)
        el.PredefinedType = predef
        el.NominalDiameter = P(d_mm / 1000)
        lengde = sum(float(np.linalg.norm(np.subtract(b, a))) for a, b in zip(punkter, punkter[1:]))
        el.BarLength = P(lengde)
        el.CrossSectionArea = P(1) ** 2 * math.pi * (d_mm / 1000) ** 2 / 4
        try:
            el.BarSurface = "TEXTURED"
        except Exception:
            pass
        API("geometry.assign_representation", self.f, product=el, representation=self.f.createIfcShapeRepresentation(self.body, "Body", "AdvancedSweptSolid", [sveip]))
        self._plasser_si(el, np.eye(4))
        return el, lengde

    def _beam_ramme(self, el):
        m = upl.get_local_placement(el.ObjectPlacement).copy()
        m[:3, 3] *= self.skala
        return m

    def _stenger_bjelke(self, el, o):
        maal = self._bjelke_maal(el)
        if not maal:
            raise ValueError("Bjelken må ha rektangulært tverrsnitt")
        b, h, L, _p = maal
        c = float(o["dekning"])
        k = self.bjelkekontroll(el) if hasattr(self, "bjelkekontroll") else None
        ub = _tolk_jern(o.get("ub") or (k or {}).get("jern") or "3 Ø12") or (3, 12)
        ob = _tolk_jern(o.get("ob") or "2 Ø10") or (2, 10)
        db, cc_b = int(o["boyle"]), float(o["boyleCc"])
        M = self._beam_ramme(el)
        T = lambda p: tuple((M @ np.array([p[0], p[1], p[2], 1.0]))[:3])   # lokal (x langs, y bredde, z høyde, topp = 0) → verden
        stenger = []
        for (n, d), z in ((ub, -h + c + db / 1000 + ub[1] / 2000), (ob, -c - db / 1000 - ob[1] / 2000)):
            y0 = -b / 2 + c + db / 1000 + d / 2000
            y1 = b / 2 - c - db / 1000 - d / 2000
            for i in range(n):
                y = y0 + (y1 - y0) * (i / (n - 1) if n > 1 else 0.5)
                stenger.append(("Lengdejern", "MAIN", d, [T((c, y, z)), T((L - c, y, z))]))
        nb = max(2, int((L - 2 * c) / cc_b) + 1)
        yb0, yb1 = -b / 2 + c + db / 2000, b / 2 - c - db / 2000
        zb0, zb1 = -h + c + db / 2000, -c - db / 2000
        for i in range(nb):
            x = c + (L - 2 * c) * i / (nb - 1)
            ring = [(x, yb0, zb0), (x, yb1, zb0), (x, yb1, zb1), (x, yb0, zb1), (x, yb0, zb0)]
            stenger.append(("Bøyle", "LIGATURE", db, [T(p) for p in ring]))
        return stenger

    def _plateomriss(self, el):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        mh = self._mesh(el)
        if not mh:
            raise ValueError("Fant ikke formen")
        v, f = mh
        z1 = float(v[:, 2].max())
        z0 = float(v[:, 2].min())
        topp = [Polygon(v[t][:, :2]) for t in f if abs(v[t][:, 2] - z1).max() < 1e-4]
        poly = unary_union([p for p in topp if p.is_valid and p.area > 1e-9]).buffer(0)
        return poly, z0, z1

    def _armeringsnett(self, poly, z, d, cc, c, retninger=(0, 1), navn="Nettjern"):
        """Rette stenger i begge retninger innenfor omrisset trukket inn med overdekningen."""
        from shapely.geometry import LineString
        inn = poly.buffer(-c)
        if inn.is_empty:
            return []
        x0, y0, x1, y1 = inn.bounds
        ut = []
        for r in retninger:
            a0, a1 = (y0, y1) if r == 0 else (x0, x1)
            n = max(1, int((a1 - a0) / cc) + 1)
            for i in range(n):
                a = a0 + (a1 - a0) * i / max(n - 1, 1) if n > 1 else (a0 + a1) / 2
                ls = LineString([(x0 - 1, a), (x1 + 1, a)]) if r == 0 else LineString([(a, y0 - 1), (a, y1 + 1)])
                s = ls.intersection(inn)
                for g in getattr(s, "geoms", [s]):
                    if g.geom_type == "LineString" and g.length > 0.1:
                        (pa, pb) = list(g.coords)[0], list(g.coords)[-1]
                        zz = z + (d / 1000 if r == 1 else 0.0)   # andre retning ligger oppå den første
                        ut.append((navn, "MAIN", d, [(pa[0], pa[1], zz), (pb[0], pb[1], zz)]))
        return ut

    def _stenger_dekke(self, el, o):
        poly, z0, z1 = self._plateomriss(el)
        c, d, cc = float(o["dekning"]), int(o["nett"]), float(o["nettCc"])
        ut = self._armeringsnett(poly, z0 + c + d / 2000, d, cc, c, navn="Nett underkant")
        if o.get("topp"):
            ut += self._armeringsnett(poly, z1 - c - d / 2000 - d / 1000, d, cc, c, navn="Nett overkant")
        return ut

    def _stenger_vegg(self, el, o):
        """Nett på begge sider av veggen: loddrette og vannrette jern langs veggens akse."""
        mh = self._mesh(el)
        if not mh:
            raise ValueError("Fant ikke formen")
        v = mh[0]
        M = self._beam_ramme(el)
        Minv = np.linalg.inv(M)
        lok = (Minv @ np.c_[v, np.ones(len(v))].T).T[:, :3]
        x0, x1 = float(lok[:, 0].min()), float(lok[:, 0].max())
        y0, y1 = float(lok[:, 1].min()), float(lok[:, 1].max())
        z0, z1 = float(lok[:, 2].min()), float(lok[:, 2].max())
        c, d, cc = float(o["dekning"]), int(o["nett"]), float(o["nettCc"])
        T = lambda p: tuple((M @ np.array([p[0], p[1], p[2], 1.0]))[:3])
        ut = []
        for side, y in (("utvendig", y0 + c + d / 2000), ("innvendig", y1 - c - d / 2000)):
            nx = max(2, int((x1 - x0 - 2 * c) / cc) + 1)
            for i in range(nx):
                x = x0 + c + (x1 - x0 - 2 * c) * i / (nx - 1)
                ut.append((f"Loddrett jern {side}", "MAIN", d, [T((x, y, z0 + c)), T((x, y, z1 - c))]))
            nz = max(2, int((z1 - z0 - 2 * c) / cc) + 1)
            yy = y + (d / 1000 if side == "utvendig" else -d / 1000)
            for i in range(nz):
                z = z0 + c + (z1 - z0 - 2 * c) * i / (nz - 1)
                ut.append((f"Vannrett jern {side}", "MAIN", d, [T((x0 + c, yy, z)), T((x1 - c, yy, z))]))
        return ut

    def armer(self, gid, **oppsett):
        """Legger inn armering i en betongbjelke, et betongdekke eller en betongvegg (gamle stenger i delen fjernes først)."""
        el = self.f.by_guid(gid)
        if not self._er_betong(el):
            raise ValueError("Armering gjelder deler av betong")
        o = {**self.armeringsoppsett(el), **{k: v for k, v in oppsett.items() if k in STANDARD and v is not None}}
        if not (0.015 <= float(o["dekning"]) <= 0.1):
            raise ValueError("Overdekningen må være mellom 15 og 100 mm")
        for k in ("boyle", "nett"):
            if int(o[k]) not in JERN:
                raise ValueError("Ukjent jerndiameter")
        for k in ("boyleCc", "nettCc"):
            if not (0.05 <= float(o[k]) <= 0.6):
                raise ValueError("Senteravstanden må være mellom 50 og 600 mm")
        if el.is_a("IfcBeam"):
            stenger = self._stenger_bjelke(el, o)
        elif el.is_a("IfcSlab"):
            stenger = self._stenger_dekke(el, o)
        elif el.is_a("IfcWall"):
            stenger = self._stenger_vegg(el, o)
        else:
            raise ValueError("Velg en betongbjelke, et betongdekke eller en betongvegg")
        if len(stenger) > 5000:
            raise ValueError("For mange stenger – øk senteravstanden")
        self.fjern_armering(gid)
        beh = self._beholder(el)

        def fn():
            asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Armering")
            asm.PredefinedType = "REINFORCEMENT_UNIT" if hasattr(asm, "PredefinedType") else None
            API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
            barn = []
            for navn, predef, d, pts in stenger:
                b, _L = self._stang(pts, d, navn, predef)
                self._sett_materiale(b, "Armeringsstål B500NC", "steel", (0.45, 0.30, 0.22))
                barn.append(b)
            API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
            self._pset(asm, PSET, {"Vert": gid})
            self._pset(el, PSET, {"Oppsett": json.dumps({k: o[k] for k in STANDARD})})
            return {"stenger": len(barn), "liste": None}, {asm.GlobalId, el.GlobalId} | {b.GlobalId for b in barn}
        res, berort = self.kjor(fn)
        res["liste"] = self.boyeliste(gid)
        return res, berort

    def boyeliste(self, gid=None):
        """Bøyeliste: stengene gruppert per posisjon (diameter, form og lengde), med antall og vekt."""
        grupper = {}
        verter = [gid] if gid else [(uel.get_pset(a, PSET) or {}).get("Vert") for a in self.f.by_type("IfcElementAssembly") if (uel.get_pset(a, PSET) or {}).get("Vert")]
        for v in verter:
            vert = self.f.by_guid(v)
            for a in self._armering_for(v):
                for r in a.IsDecomposedBy or []:
                    for b in r.RelatedObjects:
                        if not b.is_a("IfcReinforcingBar"):
                            continue
                        d = round(self.tilm(b.NominalDiameter or 0) * 1000)
                        L = round(self.tilm(b.BarLength or 0), 2)
                        form = "bøyle" if b.PredefinedType == "LIGATURE" else "rett"
                        k = (vert.Name or vert.is_a(), d, form, L)
                        g = grupper.setdefault(k, {"del": k[0], "diameter": d, "form": form, "lengde": L, "antall": 0})
                        g["antall"] += 1
        rader = sorted(grupper.values(), key=lambda g: (g["del"], -g["diameter"], g["form"], -g["lengde"]))
        for i, g in enumerate(rader, 1):
            g["pos"] = i
            g["totalLengde"] = round(g["lengde"] * g["antall"], 1)
            g["vekt"] = round(g["totalLengde"] * kg_per_m(g["diameter"]), 1)
        per_d = {}
        for g in rader:
            per_d[g["diameter"]] = round(per_d.get(g["diameter"], 0) + g["vekt"], 1)
        return {"rader": rader, "vekt": round(sum(g["vekt"] for g in rader), 1), "perDiameter": per_d}
