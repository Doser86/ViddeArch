"""Morph (fri modellering, som Morph i ArchiCAD): fri form fra et omriss med høyde, som kan endres etterpå (høyde,
omriss, materiale), og «Gjør om til morph» som fryser formen til en hvilken som helst del til et fritt trekantnett.
Lagres som IfcBuildingElementProxy med egenskapssettet ViddeArch_Morph."""
import json

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
MAT = {"betong": ("Betong", "concrete", (0.72, 0.72, 0.72)), "tre": ("Tre", "wood", (0.82, 0.66, 0.45)), "stål": ("Stål", "steel", (0.55, 0.58, 0.62)),
       "glass": ("Glass", "glass", (0.6, 0.75, 0.85)), "murstein": ("Tegl", "brick", (0.66, 0.33, 0.25)), "stein": ("Naturstein", "stone", (0.6, 0.58, 0.55)),
       "hvit": ("Hvit overflate", "paint", (0.94, 0.94, 0.92)), "gress": ("Gress", "soil", (0.42, 0.6, 0.3))}


def prisme(pts, z0, z1, topp_skra=None, hjorner=None):
    """Prisme fra et omriss (mot klokka). topp_skra: (retning (dx, dy), stigning) gir skrå topp.
    hjorner: egen topphøyde (over z0) for hvert hjørne – skrå og vridde toppflater, som å dra i hjørner på en morph."""
    from shapely.geometry import Polygon
    from shapely import delaunay_triangles, MultiPoint
    poly = Polygon(pts)
    n = len(pts)

    def zt(x, y):
        if not topp_skra:
            return z1
        (dx, dy), stig = topp_skra
        return z1 + (x * dx + y * dy - min(p[0] * dx + p[1] * dy for p in pts)) * stig
    if hjorner and len(hjorner) == n:
        V = [[x, y, z0] for x, y in pts] + [[x, y, z0 + max(0.001, float(hjorner[i]))] for i, (x, y) in enumerate(pts)]
    else:
        V = [[x, y, z0] for x, y in pts] + [[x, y, zt(x, y)] for x, y in pts]
    F = []
    tri = delaunay_triangles(MultiPoint(pts))
    idx = {(round(x, 6), round(y, 6)): i for i, (x, y) in enumerate(pts)}
    for t in getattr(tri, "geoms", []):
        if not poly.buffer(1e-6).contains(t.centroid):
            continue
        c = [idx.get((round(a, 6), round(b, 6))) for a, b in list(t.exterior.coords)[:3]]
        if None in c:
            continue
        A, B, C = (np.array(pts[i]) for i in c)
        if (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) < 0:
            c = [c[0], c[2], c[1]]
        F.append([c[0] + n, c[1] + n, c[2] + n])
        F.append([c[0], c[2], c[1]])
    for i in range(n):
        j = (i + 1) % n
        F += [[i, j, j + n], [i, j + n, i + n]]
    return V, F


class Morph:
    def _morph_mat(self, el, materiale):
        navn, kat, farge = MAT.get(materiale, MAT["betong"])
        if uel.get_material(el) is not None:
            API("material.unassign_material", self.f, products=[el])
        self._sett_materiale(el, navn, kat, farge)
        return farge

    def morph(self, punkter, etasje_id, hoyde=1.0, materiale="betong", underkant=0.0, skra=None):
        pts = self._sjekk_omriss(punkter, "Formen", 0.0001)
        from shapely.geometry import Polygon
        if not Polygon(pts).exterior.is_ccw:
            pts = pts[::-1]
        h = float(hoyde)
        if not 0.001 <= abs(h) <= 300:
            raise ValueError("Høyden på formen må være mellom 1 mm og 300 m")
        e, kote, eh = self._etasje_info(etasje_id)
        z0 = kote + float(underkant or 0.0)
        V, F = prisme(pts, min(z0, z0 + h), max(z0, z0 + h), skra)

        def fn():
            el = API("root.create_entity", self.f, ifc_class="IfcBuildingElementProxy", name="Morph")
            el.ObjectType = "MORPH"
            farge = self._morph_mat(el, materiale)
            rep = self._trimesh_rep(V, F)
            try:
                API("style.assign_item_style", self.f, item=rep.Items[0], style=self._overflatestil(MAT.get(materiale, MAT["betong"])[0], farge))
            except Exception:
                pass
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            self._plasser_si(el, np.eye(4))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._pset(el, "ViddeArch_Morph", {"Omriss": json.dumps([list(map(float, p)) for p in pts]), "Hoyde": h, "Underkant": float(underkant or 0.0),
                                               "Materiale": materiale, "Fri": False})
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    def morph_data(self, gid):
        el = self.f.by_guid(gid)
        d = uel.get_pset(el, "ViddeArch_Morph")
        if not d:
            return None
        hj = json.loads(d.get("Hjorner") or "null") if d.get("Hjorner") else None
        return {"hoyde": d.get("Hoyde"), "underkant": d.get("Underkant"), "materiale": d.get("Materiale"), "fri": bool(d.get("Fri")),
                "omriss": json.loads(d.get("Omriss") or "[]"), "hjorner": hj}

    def endre_morph(self, gid, hoyde=None, underkant=None, materiale=None, punkter=None, hjorner=None):
        el = self.f.by_guid(gid)
        d = self.morph_data(gid)
        if d is None:
            raise ValueError("Delen er ikke en morph")
        mat = materiale or d["materiale"] or "betong"
        if d["fri"]:
            # fritt nett: bare materialet kan endres her (formen flyttes/strekkes med vanlige verktøy)
            def fn0():
                farge = self._morph_mat(el, mat)
                self._pset(el, "ViddeArch_Morph", {"Materiale": mat})
                for r in el.Representation.Representations:
                    for it in r.Items:
                        try:
                            API("style.assign_item_style", self.f, item=it, style=self._overflatestil(MAT.get(mat, MAT["betong"])[0], farge))
                        except Exception:
                            pass
                return {"id": gid}, {gid}
            return self.kjor(fn0)
        pts = [tuple(p) for p in (punkter or d["omriss"])]
        h = float(hoyde if hoyde is not None else d["hoyde"])
        # hjørnehøyder: lista «hjorner» settes eller nullstilles ([] = flat topp); nytt omriss med annet antall hjørner gir flat topp
        hj = d.get("hjorner")
        if hjorner is not None:
            hj = [float(x) for x in hjorner] or None
            if hj and len(hj) != len(pts):
                raise ValueError("Antall hjørnehøyder må være det samme som antall hjørner")
            if hj and min(hj) <= 0:
                raise ValueError("Hjørnehøydene må være over 0")
        elif hoyde is not None and hj:
            k_ = h / float(d["hoyde"] or h)
            hj = [x * k_ for x in hj]  # ny høyde skalerer hjørnene, så formen beholdes
        if hj and len(hj) != len(pts):
            hj = None
        uk = float(underkant if underkant is not None else d["underkant"] or 0.0)
        beh = self._beholder(el)
        kote = self._etasje_info(beh.GlobalId)[1] if beh is not None and beh.is_a("IfcBuildingStorey") else 0.0
        # formen kan være flyttet loddrett siden den ble laget: plasseringens høyde trekkes fra, så underkanten blir riktig
        import ifcopenshell.util.placement as upl
        try:
            pz = float(upl.get_local_placement(el.ObjectPlacement)[2][3]) * self.skala
        except Exception:
            pz = 0.0
        V, F = prisme(pts, min(kote + uk, kote + uk + h) - pz, max(kote + uk, kote + uk + h) - pz, None, hj)

        def fn():
            farge = self._morph_mat(el, mat)
            self._bytt_mesh(el, V, F, self._overflatestil(MAT.get(mat, MAT["betong"])[0], farge))
            self._pset(el, "ViddeArch_Morph", {"Omriss": json.dumps([list(map(float, p)) for p in pts]), "Hoyde": max(hj) if hj else h, "Underkant": uk, "Materiale": mat,
                                               "Hjorner": json.dumps(hj) if hj else ""})
            return {"id": gid}, {gid}
        return self.kjor(fn)

    def til_morph(self, ids):
        """Gjør delene om til frie morph-former (samme form og plass, men uten parametre). Kan ikke angres med
        parametrene tilbake, men med Angre."""
        nye = []

        def fn():
            berort = set()
            for gid in ids or []:
                el = self.f.by_guid(gid)
                if el.is_a("IfcOpeningElement") or el.is_a("IfcSpace") or el.is_a("IfcAnnotation"):
                    continue
                mh = self._mesh(el)
                if not mh:
                    continue
                V, F = mh
                beh = self._beholder(el)
                farge = self._farge_av_del(el) if hasattr(self, "_farge_av_del") else [0.8, 0.8, 0.8]
                ny = API("root.create_entity", self.f, ifc_class="IfcBuildingElementProxy", name=f"Morph ({el.Name or el.is_a()[3:]})")
                ny.ObjectType = "MORPH"
                rep = self._trimesh_rep(V.tolist(), F.tolist())
                try:
                    API("style.assign_item_style", self.f, item=rep.Items[0], style=self._overflatestil(f"Morph {el.Name or ''}", tuple(farge)))
                except Exception:
                    pass
                API("geometry.assign_representation", self.f, product=ny, representation=rep)
                self._plasser_si(ny, np.eye(4))
                if beh is not None:
                    API("spatial.assign_container", self.f, relating_structure=beh, products=[ny])
                mat = uel.get_material(el, should_inherit=True)
                self._pset(ny, "ViddeArch_Morph", {"Fri": True, "Materiale": "", "Kilde": el.is_a()})
                _r, b = self.slett([gid])
                berort |= set(b) | {ny.GlobalId}
                nye.append(ny.GlobalId)
                del mat
            if not nye:
                raise ValueError("Velg delene som skal gjøres om til morph")
            return {"ids": nye}, berort
        return self.kjor(fn)
