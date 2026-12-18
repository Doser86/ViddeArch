"""Skall (som Skall-verktøyet i ArchiCAD): buede tak og hvelv. Tønnetak (sylinderbue) over et rektangel, med pilhøyde,
tykkelse og høyde over etasjen, eller kuppel over en sirkel. Lagres som IfcRoof (BARREL_ROOF / DOME_ROOF) med
egenskaper, så det kan endres etterpå."""
import json
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run


def tonne(a, b, c, pil, tykk, z0, n=32):
    """Tønnehvelv: a–b er spennet (buen går fra a til b), c gir lengden (vinkelrett på spennet)."""
    a, b, c = (np.array(p[:2], float) for p in (a, b, c))
    sp = b - a
    S = float(np.linalg.norm(sp))
    if S < 0.2:
        raise ValueError("Spennet er for kort")
    u = sp / S
    nrm = np.array([-u[1], u[0]])
    L = float((c - a) @ nrm)
    if abs(L) < 0.2:
        raise ValueError("Skallet er for kort")
    if L < 0:
        nrm, L = -nrm, -L
    f = float(pil)
    if not 0.05 <= f <= S:
        raise ValueError("Pilhøyden må være mellom 50 mm og hele spennet")
    R = (S * S / 4 + f * f) / (2 * f)  # radius til buen gjennom endepunktene og toppen
    cz = z0 + f - R
    half = math.asin(min(1.0, (S / 2) / R))
    V, F = [], []
    for side in (0, 1):  # 0 = ytre, 1 = indre
        r = R if side == 0 else R - tykk
        for j in (0, 1):
            for i in range(n + 1):
                t = -half + 2 * half * i / n
                x = math.sin(t) * r
                z = cz + math.cos(t) * r
                p = a + u * (S / 2 + x) + nrm * (L * j)
                V.append([float(p[0]), float(p[1]), float(z)])
    m = n + 1
    def idx(side, j, i):
        return side * 2 * m + j * m + i
    for i in range(n):
        # ytre flate
        F += [[idx(0, 0, i), idx(0, 0, i + 1), idx(0, 1, i + 1)], [idx(0, 0, i), idx(0, 1, i + 1), idx(0, 1, i)]]
        # indre flate (motsatt vei)
        F += [[idx(1, 0, i), idx(1, 1, i + 1), idx(1, 0, i + 1)], [idx(1, 0, i), idx(1, 1, i), idx(1, 1, i + 1)]]
        # gavlene
        F += [[idx(0, 0, i), idx(1, 0, i + 1), idx(0, 0, i + 1)], [idx(0, 0, i), idx(1, 0, i), idx(1, 0, i + 1)]]
        F += [[idx(0, 1, i), idx(0, 1, i + 1), idx(1, 1, i + 1)], [idx(0, 1, i), idx(1, 1, i + 1), idx(1, 1, i)]]
    for i in (0, n):  # langsidene (fotene)
        s = 1 if i == 0 else -1
        q = [idx(0, 0, i), idx(0, 1, i), idx(1, 1, i), idx(1, 0, i)]
        F += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]] if s > 0 else [[q[0], q[2], q[1]], [q[0], q[3], q[2]]]
    return V, F, {"spenn": S, "lengde": L, "radius": R}


def kuppel(senter, radius, pil, tykk, z0, n=32, ringer=12):
    R0 = float(radius)
    f = float(pil)
    if R0 < 0.2 or not 0.05 <= f <= R0 * 2:
        raise ValueError("Kuppelen må ha radius over 200 mm og pilhøyde mellom 50 mm og diameteren")
    Rk = (R0 * R0 + f * f) / (2 * f)
    cz = z0 + f - Rk
    th = math.asin(min(1.0, R0 / Rk))
    V, F = [], []
    cx, cy = float(senter[0]), float(senter[1])
    for side in (0, 1):
        r = Rk if side == 0 else Rk - tykk
        V.append([cx, cy, cz + r])
        for k in range(1, ringer + 1):
            t = th * k / ringer
            for i in range(n):
                fi = 2 * math.pi * i / n
                V.append([cx + math.sin(t) * r * math.cos(fi), cy + math.sin(t) * r * math.sin(fi), cz + math.cos(t) * r])
    per = 1 + ringer * n
    def ix(side, k, i):
        return side * per + (0 if k == 0 else 1 + (k - 1) * n + (i % n))
    for side in (0, 1):
        for i in range(n):
            a, b, c = ix(side, 0, 0), ix(side, 1, i), ix(side, 1, i + 1)
            F.append([a, b, c] if side == 0 else [a, c, b])
        for k in range(1, ringer):
            for i in range(n):
                q = [ix(side, k, i), ix(side, k + 1, i), ix(side, k + 1, i + 1), ix(side, k, i + 1)]
                F += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]] if side == 0 else [[q[0], q[2], q[1]], [q[0], q[3], q[2]]]
    for i in range(n):
        q = [ix(0, ringer, i), ix(1, ringer, i), ix(1, ringer, i + 1), ix(0, ringer, i + 1)]
        F += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return V, F, {"radius": Rk}


class Skall:
    def skall(self, art, punkter, etasje_id, pil=1.5, tykkelse=0.25, fot=None, materiale="betong"):
        e, kote, eh = self._etasje_info(etasje_id)
        z0 = kote + float(fot if fot is not None else eh)
        t = float(tykkelse)
        if not 0.02 <= t <= 2:
            raise ValueError("Tykkelsen må være mellom 20 mm og 2 m")
        if art == "tonne":
            if len(punkter) < 3:
                raise ValueError("Klikk start og slutt på spennet, og så lengden")
            V, F, info = tonne(punkter[0], punkter[1], punkter[2], pil, t, z0)
            pt = "BARREL_ROOF"
        elif art == "kuppel":
            if len(punkter) < 2:
                raise ValueError("Klikk sentrum og kanten av kuppelen")
            r = math.dist(punkter[0][:2], punkter[1][:2])
            V, F, info = kuppel(punkter[0], r, pil, t, z0)
            pt = "DOME_ROOF"
        else:
            raise ValueError("Ukjent skallform")
        from morph import MAT
        navn, kat, farge = MAT.get(materiale, MAT["betong"])

        def fn():
            el = API("root.create_entity", self.f, ifc_class="IfcRoof", name="Tønnetak" if art == "tonne" else "Kuppel")
            try:
                el.PredefinedType = pt
            except Exception:
                el.PredefinedType = "USERDEFINED"
                el.ObjectType = pt
            rep = self._trimesh_rep(V, F)
            try:
                API("style.assign_item_style", self.f, item=rep.Items[0], style=self._overflatestil(navn, farge))
            except Exception:
                pass
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            self._plasser_si(el, np.eye(4))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, navn, kat, farge)
            self._pset(el, "ViddeArch_Skall", {"Art": art, "Punkter": json.dumps([list(map(float, p[:2])) for p in punkter]), "Pil": float(pil), "Tykkelse": t,
                                               "Fot": float(fot if fot is not None else eh), "Materiale": materiale})
            ber = {el.GlobalId}
            try:  # vegger under skallet følger undersiden, som når et tak tegnes
                ber |= set(self.tilpass_til_skall([], el.GlobalId)[1])
            except Exception:
                pass
            return {"id": el.GlobalId, **{k: round(v, 3) for k, v in info.items()}}, ber
        return self.kjor(fn)

    def skall_data(self, gid):
        d = uel.get_pset(self.f.by_guid(gid), "ViddeArch_Skall")
        if not d:
            return None
        return {"art": d.get("Art"), "punkter": json.loads(d.get("Punkter") or "[]"), "pil": d.get("Pil"), "tykkelse": d.get("Tykkelse"), "fot": d.get("Fot"), "materiale": d.get("Materiale")}

    def endre_skall(self, gid, pil=None, tykkelse=None, fot=None, materiale=None):
        d = self.skall_data(gid)
        if d is None:
            raise ValueError("Delen er ikke et skall")
        el = self.f.by_guid(gid)
        beh = self._beholder(el)

        def fn():
            _r, b1 = self.slett([gid])
            res, b2 = self.skall(d["art"], d["punkter"], beh.GlobalId, pil if pil is not None else d["pil"], tykkelse if tykkelse is not None else d["tykkelse"],
                                 fot if fot is not None else d["fot"], materiale or d["materiale"] or "betong")
            return res, set(b1) | set(b2)
        return self.kjor(fn)


def _rom_over_tonne(a, b, c, pil, tykk, z0, topp, n=48):
    """Profil (s, z) for rommet over undersiden av tønnetaket, pluss akser. Brukes til å skjære vegger."""
    a, b, c = (np.array(p[:2], float) for p in (a, b, c))
    S = float(np.linalg.norm(b - a))
    u = (b - a) / S
    nrm = np.array([-u[1], u[0]])
    L = float((c - a) @ nrm)
    if L < 0:
        nrm, L = -nrm, -L
    f = float(pil)
    R = (S * S / 4 + f * f) / (2 * f)
    cz = z0 + f - R
    half = math.asin(min(1.0, (S / 2) / R))
    Ri = R - tykk
    bue = [(S / 2 + math.sin(-half + 2 * half * i / n) * Ri, cz + math.cos(-half + 2 * half * i / n) * Ri) for i in range(n + 1)]
    zl, zr = bue[0][1], bue[-1][1]
    prof = bue + [(S + 2.0, zr), (S + 2.0, topp), (-2.0, topp), (-2.0, zl)]
    return prof, a, u, nrm, L


def _rom_over_kuppel(senter, R0, pil, tykk, z0, topp, n=40, ringer=12):
    f = float(pil)
    Rk = (R0 * R0 + f * f) / (2 * f)
    cz = z0 + f - Rk
    th = math.asin(min(1.0, R0 / Rk))
    Ri = Rk - tykk
    cx, cy = float(senter[0]), float(senter[1])
    rad = [(math.sin(th * k / ringer) * Ri, cz + math.cos(th * k / ringer) * Ri) for k in range(ringer + 1)]
    rad += [(R0 + 2.0, rad[-1][1]), (R0 + 2.0, topp)]
    V = [[cx, cy, rad[0][1]]]
    for r, z in rad[1:]:
        for i in range(n):
            fi = 2 * math.pi * i / n
            V.append([cx + r * math.cos(fi), cy + r * math.sin(fi), z])
    V.append([cx, cy, topp])
    F = []
    def ix(k, i):
        return 1 + (k - 1) * n + (i % n)
    for i in range(n):
        F.append([0, ix(1, i + 1), ix(1, i)])
    for k in range(1, len(rad) - 1):
        for i in range(n):
            q = [ix(k, i), ix(k, i + 1), ix(k + 1, i + 1), ix(k + 1, i)]
            F += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    top = len(V) - 1
    kk = len(rad) - 1
    for i in range(n):
        F.append([top, ix(kk, i), ix(kk, i + 1)])
    return V, F


class SkallTilpasning:
    def tilpass_til_skall(self, vegg_ids, skall_id):
        """Forlenger veggene opp under skallet og skjærer dem langs undersiden (gavlvegger under tønnetak, vegger under kuppel)."""
        import ifcopenshell.util.placement as upl
        import ifcopenshell.util.representation as urep
        sk = self.f.by_guid(skall_id)
        d = self.skall_data(skall_id)
        if not d:
            raise ValueError("Delen er ikke et skall")
        e, kote, _eh = self._etasje_info(uel.get_container(sk).GlobalId)
        z0 = kote + float(d["fot"])
        topp = z0 + float(d["pil"]) + 2.0
        pk = d["punkter"]
        if not vegg_ids:
            from shapely.geometry import Polygon, Point
            if d["art"] == "tonne":
                prof, a, u, nrm, L = _rom_over_tonne(pk[0], pk[1], pk[2], d["pil"], d["tykkelse"], z0, topp)
                S = math.dist(pk[0], pk[1])
                fot = Polygon([a, a + u * S, a + u * S + nrm * L, a + nrm * L])
            else:
                fot = Point(pk[0]).buffer(math.dist(pk[0][:2], pk[1][:2]))
            fot = fot.buffer(0.3)
            beh = uel.get_container(sk)
            vegg_ids = []
            for w in self.f.by_type("IfcWall"):
                if uel.get_container(w) != beh:
                    continue
                vf = self._vegg_fot(w) if hasattr(self, "_vegg_fot") else None
                if vf is not None and vf.area > 0 and vf.intersection(fot).area > 0.9 * vf.area:
                    vegg_ids.append(w.GlobalId)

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
                if uel.get_pset(w, "ViddeArch_SkallKutt") and item.is_a("IfcBooleanResult") and not item.is_a("IfcBooleanClippingResult"):
                    item = item.FirstOperand  # fjern forrige skall-kutt før nytt
                base = item
                while base.is_a("IfcBooleanResult"):
                    base = base.FirstOperand
                if not base.is_a("IfcExtrudedAreaSolid"):
                    continue
                M = upl.get_local_placement(w.ObjectPlacement).copy()
                M[:3, 3] *= self.skala
                Mi = np.linalg.inv(M)
                base.Depth = self.tilp(topp - M[2][3])
                if d["art"] == "tonne":
                    prof, a, u, nrm, L = _rom_over_tonne(pk[0], pk[1], pk[2], d["pil"], d["tykkelse"], z0, topp)
                    # profilplanet: X = u, Y = opp, ekstrudert langs -nrm fra enden + 2 m
                    o = np.array([*(a + nrm * (L + 2.0)), 0.0])
                    lo = (Mi @ np.append(o, 1.0))[:3]
                    lz = Mi[:3, :3] @ np.array([-nrm[0], -nrm[1], 0.0])
                    lx = Mi[:3, :3] @ np.array([u[0], u[1], 0.0])
                    pl = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([self.tilp(x) for x in lo]),
                                                          self.f.createIfcDirection([float(x) for x in lz]), self.f.createIfcDirection([float(x) for x in lx]))
                    pts = [self.f.createIfcCartesianPoint([self.tilp(s), self.tilp(z)]) for s, z in prof]
                    kurve = self.f.createIfcPolyline(pts + [pts[0]])
                    profil = self.f.createIfcArbitraryClosedProfileDef("AREA", None, kurve)
                    kutter = self.f.createIfcExtrudedAreaSolid(profil, pl, self.f.createIfcDirection([0.0, 0.0, 1.0]), self.tilp(L + 4.0))
                else:
                    V, F = _rom_over_kuppel(pk[0], math.dist(pk[0][:2], pk[1][:2]), d["pil"], d["tykkelse"], z0, topp)
                    Vl = [[self.tilp(x) for x in (Mi @ np.array([*p, 1.0]))[:3]] for p in V]
                    kutter = self.f.createIfcTriangulatedFaceSet(self.f.createIfcCartesianPointList3D(Vl), None, True, [[i + 1 for i in t] for t in F])
                body.Items = [self.f.createIfcBooleanResult("DIFFERENCE", item, kutter)]
                body.RepresentationType = "CSG"
                self._pset(w, "ViddeArch_SkallKutt", {"Skall": skall_id})
                berort.add(gid)
                for rel in getattr(w, "HasOpenings", []) or []:
                    for fr in rel.RelatedOpeningElement.HasFillings or []:
                        berort.add(fr.RelatedBuildingElement.GlobalId)
            return {"tilpasset": list(berort)}, berort
        return self.kjor(fn)
