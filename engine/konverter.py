# ViddeArch – konvertering av IFC fra andre programmer (Revit, ArchiCAD, Tekla, SketchUp-eksport …) til et rent IFC4-
# prosjekt med redigerbare ViddeArch-elementer: vegger, dekker, dører og vinduer bygges på nytt med sjikt og typer
# (så stenderverk, mengder og kappliste virker), resten kopieres med form, navn og egenskaper. Kilden endres ikke.
# Bare egen kode (IfcOpenShell brukes som i resten av programmet).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import os
import re

import numpy as np
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl
import ifcopenshell.util.unit as uunit

# materialnavn fra andre programmer → ViddeArch-materialer (sjekkes i rekkefølge, små bokstaver)
MATERIALORD = [
    (("gyps", "gips", "plasterboard", "drywall", "plate de plâtre"), "Gips"),
    (("vapour", "vapor", "damp", "dampsperre", "pe-folie"), "Dampsperre"),
    (("wind", "vindsperre", "vindtett", "weather barrier", "housewrap"), "Vindsperre"),
    (("air", "luft", "cavity", "lufting", "ventilated"), "Luftspalte"),
    (("clad", "kledning", "siding", "panel", "weatherboard"), "Kledning tre"),
    (("concrete", "betong", "beton", "cast"), "Betong B35 armert"),
    (("brick", "tegl", "masonry", "murverk"), "Tegl"),
    (("leca", "lettklinker", "block"), "Lettklinker (Leca)"),
    (("render", "puss", "plaster", "stucco"), "Puss"),
    (("osb",), "OSB 15"),
    (("chipboard", "particle", "spon"), "Sponplate 22"),
    (("eps",), "EPS 80"),
    (("xps",), "XPS 300"),
    (("steel", "stål", "metal"), "Stål S355"),
    (("glass", "glas"), "Glass"),
    (("tile", "flis"), "Flis"),
]
RAMMEORD = ("stud", "stender", "frame", "framing", "bindingsverk", "timber", "wood", "tre", "holz", "joist", "bjelke", "rafter", "sperre")
ISOLASJONSORD = ("insul", "isol", "mineral", "wool", "ull", "rockwool", "glava")
STENDERE = (0.070, 0.098, 0.148, 0.198, 0.250)

# klasser som bygges på nytt som ViddeArch-elementer; resten kopieres med form
EGNE = ("IfcWall", "IfcWallStandardCase", "IfcSlab", "IfcDoor", "IfcWindow")
KOPIER = ("IfcRoof", "IfcStair", "IfcStairFlight", "IfcRailing", "IfcColumn", "IfcBeam", "IfcMember", "IfcPlate", "IfcCovering",
          "IfcCurtainWall", "IfcFurnishingElement", "IfcFurniture", "IfcBuildingElementProxy", "IfcFooting", "IfcRamp", "IfcRampFlight",
          "IfcFlowTerminal", "IfcSanitaryTerminal", "IfcChimney", "IfcShadingDevice", "IfcPile", "IfcTransportElement", "IfcSlab")


def _ord_i(navn, ord_):
    n = (navn or "").lower()
    return any(o in n for o in ord_)


def oversett_materiale(navn, tykkelse):
    """Navnet på et sjikt fra et annet program → materiale i ViddeArch (så stenderverk og mengder virker)."""
    n = (navn or "").lower()
    if _ord_i(n, RAMMEORD) or (_ord_i(n, ISOLASJONSORD) and tykkelse >= 0.065):
        if tykkelse >= 0.06:
            d = min(STENDERE, key=lambda x: abs(x - tykkelse))
            if abs(d - tykkelse) <= 0.012:
                if d == 0.148:
                    return "Bjelkelag C24 48×223 c/c 600 + mineralull" if "joist" in n or "bjelke" in n else "Bindingsverk C24 48×198 c/c 600 + mineralull"
                return f"Bindingsverk C24 48×{round(d * 1000)} c/c 600 + mineralull"
        if tykkelse < 0.06 and tykkelse >= 0.04:
            return "Installasjonssjikt 48×48 c/c 600 + mineralull"
        if "wood" in n or "tre" in n or "timber" in n:
            return "Kledning tre" if tykkelse < 0.03 else "Konstruksjonsvirke C24"
    if _ord_i(n, ISOLASJONSORD):
        return "Mineralull 37"
    for ord_, mat in MATERIALORD:
        if _ord_i(n, ord_):
            return mat
    return navn or "Ukjent materiale"


def _alle(k, kl):
    """by_type som tåler klasser som ikke finnes i kildens skjema (f.eks. IfcFurniture i IFC2X3)."""
    try:
        return k.by_type(kl)
    except Exception:
        return []


class Konvertering:
    # ---------- analyse ----------
    def ifc_analyse(self, sti):
        """Hva en IFC-fil fra et annet program inneholder, og hva ViddeArch vil rette når den konverteres."""
        k = ifcopenshell.open(sti)
        app = ""
        try:
            a = k.by_type("IfcApplication")
            if a:
                app = f"{a[0].ApplicationFullName or ''} {a[0].Version or ''}".strip()
        except Exception:
            pass
        guid = {}
        for e in k.by_type("IfcRoot"):
            guid[e.GlobalId] = guid.get(e.GlobalId, 0) + 1
        dobbel = sum(1 for v in guid.values() if v > 1)
        uten_etasje = 0
        for e in k.by_type("IfcElement"):
            if e.is_a("IfcOpeningElement") or e.is_a("IfcVirtualElement"):
                continue
            if not uel.get_container(e) and not getattr(e, "Decomposes", None) and not (e.is_a("IfcDoor") or e.is_a("IfcWindow")):
                uten_etasje += 1
        teller = {}
        for e in k.by_type("IfcElement"):
            if e.is_a("IfcOpeningElement") or e.is_a("IfcVirtualElement"):
                continue
            kl = "IfcWall" if e.is_a("IfcWall") else e.is_a()
            teller[kl] = teller.get(kl, 0) + 1
        brep = 0
        for w in k.by_type("IfcWall"):
            for r in (w.Representation.Representations if w.Representation else []):
                if r.RepresentationIdentifier == "Body" and r.RepresentationType in ("Brep", "Tessellation", "SurfaceModel", "AdvancedBrep"):
                    brep += 1
        return {"schema": k.schema, "program": app, "enhet": round(uunit.calculate_unit_scale(k), 6), "klasser": teller,
                "dobleGuid": dobbel, "utenEtasje": uten_etasje, "veggerUtenParametre": brep,
                "etasjer": [s.Name or "" for s in k.by_type("IfcBuildingStorey")]}

    # ---------- konvertering ----------
    def konverter_ifc(self, sti, etasjehoyde=3.0):
        """Leser en IFC-fil fra et annet program og lager et nytt, rent IFC4-prosjekt i ViddeArch."""
        k = ifcopenshell.open(sti)
        s = ifcopenshell.geom.settings()
        s.set("use-world-coords", True)
        s.set("weld-vertices", True)
        nett = {}

        def mesh(e):
            if e.id() in nett:
                return nett[e.id()]
            try:
                sh = ifcopenshell.geom.create_shape(s, e)
                V = np.asarray(sh.geometry.verts, float).reshape(-1, 3)
                F = np.asarray(sh.geometry.faces, int).reshape(-1, 3)
                nett[e.id()] = (V, F) if len(V) and len(F) else None
            except Exception:
                nett[e.id()] = None
            return nett[e.id()]

        ks = uunit.calculate_unit_scale(k)
        # etasjer: navn og kote fra kilden
        st_k = []
        for st in k.by_type("IfcBuildingStorey"):
            z = None
            try:
                z = float(upl.get_local_placement(st.ObjectPlacement)[2][3]) * ks
            except Exception:
                pass
            if z is None and st.Elevation is not None:
                z = float(st.Elevation) * ks
            st_k.append((z or 0.0, st))
        st_k.sort(key=lambda x: x[0])
        if not st_k:
            rader = [{"navn": "Plan 1", "hoyde": etasjehoyde}]
            nederste = 0.0
        else:
            rader = []
            for i, (z, st) in enumerate(st_k):
                h = (st_k[i + 1][0] - z) if i + 1 < len(st_k) else etasjehoyde
                rader.append({"navn": st.Name or f"Plan {i + 1}", "hoyde": round(h if h > 0.5 else etasjehoyde, 3)})
            nederste = st_k[0][0]
        navn = (k.by_type("IfcProject")[0].Name if k.by_type("IfcProject") else None) or os.path.splitext(os.path.basename(sti))[0]
        self.ny(navn=navn, rader=rader, nederste=nederste)
        etasjer = sorted(self.etasjer(), key=lambda e: e["kote"])
        kart_et = {}
        for (z, st), e in zip(st_k, etasjer):
            kart_et[st.id()] = e["id"]

        def etasje_for(e, zmin):
            c = uel.get_container(e)
            if c is not None and c.id() in kart_et:
                return kart_et[c.id()]
            best = etasjer[0]["id"]
            for et in etasjer:
                if zmin >= et["kote"] - 0.05:
                    best = et["id"]
            return best

        rapport = {"vegger": 0, "dekker": 0, "dorer": 0, "vinduer": 0, "kopiert": 0, "advarsler": [], "typer": 0}
        typekart = {}

        def lagliste(e):
            m = None
            try:
                m = uel.get_material(e, should_inherit=True)
            except Exception:
                pass
            if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
                m = m.ForLayerSet
            if m is None or not m.is_a("IfcMaterialLayerSet"):
                return None, None
            lag = [((ly.Material.Name if ly.Material else "") or "", float(ly.LayerThickness or 0) * ks) for ly in m.MaterialLayers]
            return (m.LayerSetName or "", lag) if lag else (None, None)

        def type_for(e, klasse, tykk):
            nm, lag = lagliste(e)
            ty = uel.get_type(e)
            tnavn = (ty.Name if ty else None) or nm or ("Vegg" if klasse == "IfcWallType" else "Dekke") + f" {round(tykk * 1000)}"
            if not lag or abs(sum(t for _, t in lag) - tykk) > 0.01:
                lag = [(nm or tnavn, tykk)]
            vl = [{"materiale": oversett_materiale(n, t), "tykkelse": round(t, 4)} for n, t in lag if t > 0.0004]
            if not vl:
                vl = [{"materiale": "Betong B35 armert", "tykkelse": round(tykk, 4)}]
            nok = (klasse, tnavn, tuple((x["materiale"], x["tykkelse"]) for x in vl))
            if nok in typekart:
                return typekart[nok]
            navn_ = tnavn
            i = 2
            while any(x.Name == navn_ for x in self.alle(klasse)):
                navn_ = f"{tnavn} ({i})"
                i += 1
            r = self.ny_type(klasse, navn_, vl, gruppe="Importert")
            typekart[nok] = r["id"]
            rapport["typer"] += 1
            return r["id"]

        def egenskaper(kilde, maal):
            """Enkle egenskaper (Pset_* og andre) kopieres med; ViddeArch-egne overskrives ikke."""
            try:
                for pn, props in (uel.get_psets(kilde, psets_only=True) or {}).items():
                    if pn.startswith("ViddeArch_"):
                        continue
                    d = {kk: vv for kk, vv in props.items() if kk != "id" and isinstance(vv, (str, int, float, bool))}
                    if d:
                        self._pset(maal, pn, d)
            except Exception:
                pass
            for att in ("Description", "ObjectType", "Tag"):
                try:
                    v_ = getattr(kilde, att, None)
                    if v_ and hasattr(maal, att) and not getattr(maal, att, None):
                        setattr(maal, att, v_)
                except Exception:
                    pass

        brukt = set()
        # ---- vegger ----
        for w in k.by_type("IfcWall"):
            mf = mesh(w)
            if mf is None:
                continue
            V, F = mf
            xy = V[:, :2]
            c0 = xy.mean(axis=0)
            cov = np.cov((xy - c0).T)
            ev, evec = np.linalg.eigh(cov)
            d = evec[:, int(np.argmax(ev))]
            nrm = np.array([-d[1], d[0]])
            sv, tv = (xy - c0) @ d, (xy - c0) @ nrm
            L, T = float(sv.max() - sv.min()), float(tv.max() - tv.min())
            zmin, zmax = float(V[:, 2].min()), float(V[:, 2].max())
            H = zmax - zmin
            # fotavtrykket må være omtrent et rektangel (ellers kopieres veggen med formen)
            try:
                from shapely.geometry import Polygon
                from shapely.ops import unary_union
                fot = unary_union([Polygon(V[f_, :2]).buffer(1e-6) for f_ in F if abs(np.cross(V[f_[1]] - V[f_[0]], V[f_[2]] - V[f_[0]])[2]) > 1e-9])
                rekt = float(fot.area) / max(L * T, 1e-9)
            except Exception:
                rekt = 1.0
            if L < 0.1 or T < 0.03 or T > 1.5 or H < 0.3 or rekt < 0.85:
                continue
            p1 = c0 + d * float(sv.min()) + nrm * float((tv.max() + tv.min()) / 2)
            p2 = c0 + d * float(sv.max()) + nrm * float((tv.max() + tv.min()) / 2)
            # kildens veggretning (fra plasseringen) beholdes, så innside/utside blir som i kilden
            try:
                xk = np.array(upl.get_local_placement(w.ObjectPlacement))[:2, 0]
                if float(xk @ d) < 0:
                    p1, p2 = p2, p1
            except Exception:
                pass
            et = etasje_for(w, zmin)
            tid = type_for(w, "IfcWallType", T)
            try:
                r = self.vegg((float(p1[0]), float(p1[1])), (float(p2[0]), float(p2[1])), et, tid, H, "midt")
                nid = r[0]["id"] if isinstance(r, tuple) else r["id"]
            except Exception as ex:
                rapport["advarsler"].append({"navn": w.Name or "Vegg", "tekst": str(ex)})
                continue
            nv = self.f.by_guid(nid)
            kote = next(e_["kote"] for e_ in etasjer if e_["id"] == et)
            if abs(zmin - kote) > 0.01:
                rapport["advarsler"].append({"navn": w.Name or "Vegg", "tekst": "står {0} mm over/under etasjen – flytt den om nødvendig", "verdi": round((zmin - kote) * 1000)})
            if w.Name:
                nv.Name = w.Name
            egenskaper(w, nv)
            brukt.add(w.id())
            rapport["vegger"] += 1
            Ld = float(np.linalg.norm(p2 - p1))
            dd = (p2 - p1) / max(Ld, 1e-9)
            # dører og vinduer i veggen
            for rel in getattr(w, "HasOpenings", []) or []:
                ap = rel.RelatedOpeningElement
                fyll = [f_.RelatedBuildingElement for f_ in (getattr(ap, "HasFillings", []) or [])]
                for e_ in fyll:
                    me = mesh(e_) or mesh(ap)
                    if me is None:
                        continue
                    Ve = me[0]
                    ss = (Ve[:, :2] - p1) @ dd
                    bredde = float(e_.OverallWidth) * ks if getattr(e_, "OverallWidth", None) else float(ss.max() - ss.min())
                    hoyde = float(e_.OverallHeight) * ks if getattr(e_, "OverallHeight", None) else float(Ve[:, 2].max() - Ve[:, 2].min())
                    midt = float((ss.max() + ss.min()) / 2)
                    bryst = max(0.0, float(Ve[:, 2].min()) - zmin)
                    art = "dor" if e_.is_a("IfcDoor") else "vindu"
                    if bryst < 0.05 and art == "vindu":
                        bryst = 0.0
                    try:
                        ra = self.aapning(nid, midt, bredde, hoyde, 0.0 if art == "dor" else bryst, art)
                        aid = ra[0]["id"] if isinstance(ra, tuple) else ra.get("id")
                        if aid:
                            ne = self.f.by_guid(aid)
                            if e_.Name:
                                ne.Name = e_.Name
                            egenskaper(e_, ne)
                        brukt.add(e_.id())
                        rapport["dorer" if art == "dor" else "vinduer"] += 1
                    except Exception as ex:
                        rapport["advarsler"].append({"navn": e_.Name or art, "tekst": str(ex)})
        # ---- dekker (flate, med jevn tykkelse) ----
        for sl in k.by_type("IfcSlab"):
            if getattr(sl, "PredefinedType", None) == "ROOF":
                continue
            mf = mesh(sl)
            if mf is None:
                continue
            V, F = mf
            zmin, zmax = float(V[:, 2].min()), float(V[:, 2].max())
            tykk = zmax - zmin
            if tykk < 0.03 or tykk > 1.5:
                continue
            try:
                from shapely.geometry import Polygon
                from shapely.ops import unary_union
                topp = [f_ for f_ in F if np.allclose(V[f_, 2], zmax, atol=0.003)]
                pol = unary_union([Polygon(V[f_, :2]).buffer(1e-5) for f_ in topp]).buffer(-1e-5)
                if pol.geom_type != "Polygon" or pol.area < 0.1:
                    continue
                pol = pol.simplify(0.002)
                punkter = [(float(x), float(y)) for x, y in list(pol.exterior.coords)[:-1]]
            except Exception:
                continue
            et = etasje_for(sl, zmax - 0.01)
            tid = type_for(sl, "IfcSlabType", tykk)
            try:
                r = self.dekke(punkter, et, tid)
                nid = r[0]["id"] if isinstance(r, tuple) else r["id"]
            except Exception as ex:
                rapport["advarsler"].append({"navn": sl.Name or "Dekke", "tekst": str(ex)})
                continue
            ns = self.f.by_guid(nid)
            kote = next(e_["kote"] for e_ in etasjer if e_["id"] == et)
            if abs(zmax - kote) > 0.005:
                m_ = np.array(upl.get_local_placement(ns.ObjectPlacement), float)
                m_[2][3] += self.tilp(zmax - kote)
                ifcopenshell.api.run("geometry.edit_object_placement", self.f, product=ns, matrix=m_, is_si=False)
            for hl in pol.interiors:
                try:
                    self.hull([(float(x), float(y)) for x, y in list(hl.coords)[:-1]], et)
                except Exception:
                    pass
            if sl.Name:
                ns.Name = sl.Name
            egenskaper(sl, ns)
            brukt.add(sl.id())
            rapport["dekker"] += 1
        # ---- resten kopieres med form (trekantnett), navn, egenskaper og etasje ----
        kopiert = set()
        for kl in KOPIER:
            for e in _alle(k, kl):
                if e.id() in brukt or e.id() in kopiert or e.is_a("IfcOpeningElement"):
                    continue
                if any(e.is_a(x) for x in ("IfcWall",)) and e.id() in brukt:
                    continue
                mf = mesh(e)
                if mf is None:
                    continue
                kopiert.add(e.id())
                self._kopier_med_form(e, mf, etasje_for(e, float(mf[0][:, 2].min())), egenskaper)
                rapport["kopiert"] += 1
        # dører, vinduer og vegger som ikke kunne bygges på nytt kopieres også
        for kl in ("IfcDoor", "IfcWindow", "IfcWall"):
            for e in _alle(k, kl):
                if e.id() in brukt or e.id() in kopiert:
                    continue
                mf = mesh(e)
                if mf is None:
                    continue
                kopiert.add(e.id())
                self._kopier_med_form(e, mf, etasje_for(e, float(mf[0][:, 2].min())), egenskaper)
                rapport["kopiert"] += 1
                if kl == "IfcWall":
                    rapport["advarsler"].append({"navn": e.Name or "Vegg", "tekst": "ikke rett vegg – kopiert med formen (ikke redigerbar som vegg)"})
        self.sti = None
        self.endret = True
        rapport["kilde"] = {"schema": k.schema, "fil": os.path.basename(sti)}
        return rapport

    def _kopier_med_form(self, e, mf, etasje_id, egenskaper):
        """Lager samme klasse i IFC4 med formen som trekantnett i verdenskoordinater."""
        V, F = mf
        kl = e.is_a()
        if kl in ("IfcWallStandardCase", "IfcWallElementedCase"):
            kl = "IfcWall"
        try:
            self.f.create_entity(kl)
        except Exception:
            kl = "IfcBuildingElementProxy"
        P = self.tilp

        def fn():
            n = ifcopenshell.api.run("root.create_entity", self.f, ifc_class=kl, name=e.Name or kl[3:])
            pl = self.f.createIfcCartesianPointList3D([[P(float(c)) for c in v] for v in V])
            fs = self.f.createIfcTriangulatedFaceSet(pl, None, True, [[int(i) + 1 for i in f_] for f_ in F], None)
            rep = self.f.createIfcShapeRepresentation(self.body, "Body", "Tessellation", [fs])
            ifcopenshell.api.run("geometry.assign_representation", self.f, product=n, representation=rep)
            ifcopenshell.api.run("geometry.edit_object_placement", self.f, product=n, matrix=np.eye(4), is_si=False)
            et = self.etasje(etasje_id)
            if et is not None:
                ifcopenshell.api.run("spatial.assign_container", self.f, relating_structure=et, products=[n])
            for att in ("PredefinedType",):
                try:
                    v_ = getattr(e, att, None)
                    if v_:
                        setattr(n, att, v_)
                except Exception:
                    pass
            egenskaper(e, n)
            return {"id": n.GlobalId}, {n.GlobalId}
        return self.kjor(fn)
