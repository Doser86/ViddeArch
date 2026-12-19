# ViddeArch – stenderverk og sperrer i takopplett (ark/kvist): stendere og sviller i fronten og vangene, karm og
# overligger rundt vinduet, og sperrer i opplettets tak. Bygges av formen til delene, så det følger opplettet når det endres.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
PSET = "ViddeArch_Opplettsverk"
B = 0.048
CC = 0.6


def _hull(pts):
    p = sorted(set((round(float(a), 5), round(float(b), 5)) for a, b in pts))
    if len(p) < 3:
        return p

    def kr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    ned, opp = [], []
    for q in p:
        while len(ned) >= 2 and kr(ned[-2], ned[-1], q) <= 1e-12:
            ned.pop()
        ned.append(q)
    for q in reversed(p):
        while len(opp) >= 2 and kr(opp[-2], opp[-1], q) <= 1e-12:
            opp.pop()
        opp.append(q)
    return ned[:-1] + opp[:-1]


def _snitt(hull, u, du):
    """Hvor linjen {u·du = u} skjærer det konvekse omrisset: (vmin, vmax) langs dv = du rotert 90°, eller None."""
    dv = np.array([-du[1], du[0]])
    vs = []
    n = len(hull)
    for i in range(n):
        a, b = np.array(hull[i]), np.array(hull[(i + 1) % n])
        ua, ub = a @ du, b @ du
        if (ua - u) * (ub - u) <= 0 and abs(ub - ua) > 1e-12:
            t = (u - ua) / (ub - ua)
            vs.append(float((a + (b - a) * t) @ dv))
        elif abs(ub - ua) <= 1e-12 and abs(ua - u) < 1e-9:
            vs += [float(a @ dv), float(b @ dv)]
    return (min(vs), max(vs)) if len(vs) >= 2 else None


class Opplettsverk:
    def _opplettsverk_for(self, gid):
        return [a for a in self.f.by_type("IfcElementAssembly") if (uel.get_pset(a, PSET) or {}).get("Gruppe") == gid]

    def _fjern_opplettsverk(self, gid):
        b = set()
        for a in self._opplettsverk_for(gid):
            for rel in list(a.IsDecomposedBy or []):
                for m in list(rel.RelatedObjects):
                    b.add(m.GlobalId)
                    API("root.remove_product", self.f, product=m)
            b.add(a.GlobalId)
            API("root.remove_product", self.f, product=a)
        return b

    def _planramme(self, el):
        """(o, ax, ay, nz) for en plan, ekstrudert del (meter, verden) og omrisset i (ax, ay) og tykkelsen langs nz."""
        m = upl.get_local_placement(el.ObjectPlacement)
        o = m[:3, 3] * self.skala
        R = m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0)
        mf = self._mesh(el)
        if mf is None:
            return None
        q = (mf[0] - o) @ R
        tyk = float(q[:, 2].max() - q[:, 2].min())
        z0 = float(q[:, 2].min())
        bunn = q[np.abs(q[:, 2] - z0) < 1e-4][:, :2]
        h = _hull(bunn if len(bunn) >= 3 else q[:, :2])
        return o + R[:, 2] * z0, R[:, 0], R[:, 1], R[:, 2], h, tyk

    def _bygg_opplettsverk(self, g):
        gid = g.GlobalId
        berort = self._fjern_opplettsverk(gid)
        deler = []
        for rel in getattr(g, "IsGroupedBy", []) or []:
            deler += list(rel.RelatedObjects)
        stykker = []  # (navn, predef, sentrum, X, Y, lx, ly, lz, lengde, dim)
        opp = np.array([0.0, 0.0, 1.0])
        # hovedtakets normal der opplettet står (til å kappe sperrene mot hovedtaket)
        hoved_n, hoved_p = None, None
        try:
            gd = uel.get_pset(g, "ViddeArch_Takopplett") or {}
            px_, py_ = map(float, str(gd.get("Punkt")).split(","))
            fl_ = self._takflate_ved(self.f.by_guid(gd["Tak"]), px_, py_)
            if fl_:
                hoved_n = np.asarray(fl_[1], float) / np.linalg.norm(fl_[1])
                hoved_p = np.asarray(fl_[0], float)
        except Exception:
            hoved_n = None
        # retningen inn fra fronten (vannrett), til å regne sperrene fra fronten
        front_pkt, front_inn = None, None
        for el in deler:
            if (uel.get_pset(el, "ViddeArch_Takopplett") or {}).get("Del") == "Front":
                pr = self._planramme(el)
                if pr is not None:
                    front_pkt = pr[0]
                    front_inn = pr[3] * np.array([1.0, 1.0, 0.0])
                    if np.linalg.norm(front_inn) > 1e-6:
                        front_inn /= np.linalg.norm(front_inn)
        for el in deler:
            del_ = (uel.get_pset(el, "ViddeArch_Takopplett") or {}).get("Del") or ""
            if not (el.is_a("IfcWall") or el.is_a("IfcRoof")):
                continue
            pr = self._planramme(el)
            if pr is None or len(pr[4]) < 3:
                continue
            o, ax, ay, nz, hull, t = pr
            if t < 0.03:
                continue
            dim = f"{round(B * 1000)}×{round(t * 1000)}"

            def V(u, v):
                return o + ax * u + ay * v
            midt = nz * (t / 2)
            if el.is_a("IfcWall"):
                # loddrett retning i planet og vannrett retning på tvers
                vz = np.array([opp @ ax, opp @ ay])
                if np.linalg.norm(vz) < 0.5:
                    continue
                vz /= np.linalg.norm(vz)
                du = np.array([vz[1], -vz[0]])  # vannrett; dv = (-du1, du0) = vz
                hus = np.array(hull)
                us = hus @ du
                u0, u1 = float(us.min()), float(us.max())
                # vinduet i fronten
                vindu = None
                for rv in getattr(el, "HasOpenings", []) or []:
                    mf = self._mesh(rv.RelatedOpeningElement)
                    if mf is None:
                        continue
                    qq = (mf[0] - o) @ np.c_[ax, ay]
                    uu, vv = qq @ du, qq @ vz
                    if float(uu.max() - uu.min()) < (u1 - u0) - 0.05:
                        vindu = (float(uu.min()), float(uu.max()), float(vv.min()), float(vv.max()))
                # randsviller langs hver kant av omrisset (bunnsvill, toppsvill, skrå svill mot taket)
                n = len(hull)
                for i in range(n):
                    a, b = np.array(hull[i]), np.array(hull[(i + 1) % n])
                    L = float(np.linalg.norm(b - a))
                    if L < 0.05:
                        continue
                    e2 = (b - a) / L
                    inn = np.array([-e2[1], e2[0]])
                    if (np.mean(hus, 0) - a) @ inn < 0:
                        a, b, e2, inn = b, a, -e2, -inn
                    E = ax * e2[0] + ay * e2[1]
                    X3, Y3 = E, nz
                    if np.cross(X3, Y3) @ (ax * inn[0] + ay * inn[1]) < 0:
                        X3 = -E
                    vann = abs(e2 @ vz) < 0.05
                    # kanter som ikke ligger på hovedtaket: kort inn endene som ellers går ned i hovedtaket
                    if hoved_n is not None and hoved_p is not None:
                        def hz(q2):
                            q3 = V(*q2) + midt
                            return q3[2] - (hoved_p[2] - (hoved_n[0] * (q3[0] - hoved_p[0]) + hoved_n[1] * (q3[1] - hoved_p[1])) / hoved_n[2])
                        if hz((a + b) / 2 + inn * B / 2) > 0.1:
                            def under2(q2):
                                return min(hz(q2), hz(q2 + inn * B)) < 0.012
                            for _k in range(200):
                                if under2(a) and L > 0.3:
                                    a = a + e2 * 0.02
                                elif under2(b) and L > 0.3:
                                    b = b - e2 * 0.02
                                else:
                                    break
                                L = float(np.linalg.norm(b - a))
                    m2 = (a + b) / 2
                    navn = ("Bunnsvill" if (m2 @ vz) < float((hus @ vz).mean()) else "Toppsvill") if vann else "Skråsvill"
                    stykker.append((navn, "PLATE", V(*m2) + midt, X3, Y3, L, t, B, L, dim))
                # stendere c/c fra den ene enden, endestendere i begge ender
                pos = [u0 + B * 1.5] + [u0 + k * CC for k in range(1, int((u1 - u0) / CC) + 1) if u0 + 2 * B < u0 + k * CC < u1 - 2 * B] + [u1 - B * 1.5]
                if vindu:
                    w0, w1, h0, h1 = vindu
                    # stenderne for nær karmen utgår; de inne i vindusbredden blir kortstendere over overliggeren og under losholtet
                    pos = [p for p in pos if abs(p - w0) > 2 * B and abs(p - w1) > 2 * B] + [w0 - B / 2, w1 + B / 2]
                for p in sorted(pos):
                    s = _snitt(hull, p, du)
                    if s is None:
                        continue
                    va, vb = s[0] + B * 1.05, s[1] - B * 1.05
                    biter = [(va, vb)]
                    navn = "Stender"
                    if vindu and w0 - B < p < w1 + B and not (abs(p - (w0 - B / 2)) < 1e-6 or abs(p - (w1 + B / 2)) < 1e-6):
                        biter = [(va, h0 - B), (h1 + 0.148, vb)]
                        # under losholtet bare når det er plass (brystning), over overliggeren bare under gavlen
                        biter = [(z0_, z1_) for z0_, z1_ in biter if z1_ - z0_ > 0.05]
                        navn = "Kortstender"
                    elif vindu and (abs(p - (w0 - B / 2)) < 1e-6 or abs(p - (w1 + B / 2)) < 1e-6):
                        navn = "Karmstender"
                    for z0, z1 in biter:
                        if z1 - z0 > 0.05:
                            X3 = ax * du[0] + ay * du[1]
                            if np.cross(X3, nz) @ (ax * vz[0] + ay * vz[1]) < 0:
                                X3 = -X3
                            stykker.append((navn, "STUD", V(*(du * p + vz * z0)) + midt, X3, nz, B, t, z1 - z0, z1 - z0, dim))
                if vindu:
                    w0, w1, h0, h1 = vindu
                    E = ax * du[0] + ay * du[1]
                    X3 = E if np.cross(E, nz) @ (ax * vz[0] + ay * vz[1]) > 0 else -E
                    for navn, v_, hh in (("Losholt", h0 - B, B), ("Overligger", h1, 0.148)):
                        s0 = _snitt(hull, (w0 + w1) / 2, du)
                        if s0 and s0[0] + B < v_ < s0[1] - B:
                            stykker.append((navn, "LINTEL" if navn == "Overligger" else "PLATE", V(*(du * ((w0 + w1) / 2) + vz * v_)) + midt,
                                            X3, nz, w1 - w0 + 2 * B, t, hh, w1 - w0 + 2 * B, dim if navn == "Losholt" else f"{round(t * 1000)}×148"))
            else:
                # sperrer langs fallet i opplettets tak, c/c 600
                fall = -(opp - (opp @ nz) * nz)
                if np.linalg.norm(fall) < 0.05:
                    fall = ax.copy()  # flatt tak: bjelker langs ax
                fall /= np.linalg.norm(fall)
                dv2 = np.array([fall @ ax, fall @ ay])
                dv2 /= np.linalg.norm(dv2)
                du = np.array([dv2[1], -dv2[0]])
                if np.array([-du[1], du[0]]) @ dv2 < 0:
                    du = -du
                # c/c regnes fra fronten (samme rytme på begge takflatene)
                if front_pkt is not None and (ax * du[0] + ay * du[1]) @ (front_inn) < 0:
                    du = -du
                hus = np.array(hull)
                us = hus @ du
                u0, u1 = float(us.min()), float(us.max())
                pos = [u0 + B / 2 + 0.02] + [u0 + k * CC for k in range(1, int((u1 - u0) / CC) + 1) if u0 + 0.3 < u0 + k * CC < u1 - 0.3] + [u1 - B / 2 - 0.02]
                hdim = min(t, 0.198)
                # sperrene kappes mot hovedtaket der opplettets tak møter det (oversiden skal ikke gå inn i hovedtaket)
                kapp = 0.0
                if hoved_n is not None:
                    cosd = abs(float(np.asarray(hoved_n, float) @ nz))
                    vin = math.acos(max(-1.0, min(1.0, cosd)))
                    if vin > math.radians(3):
                        kapp = min(0.6, hdim / math.tan(vin))
                for p in pos:
                    s = _snitt(hull, p, du)
                    if s is None or s[1] - s[0] < 0.2:
                        continue
                    bak_forst = np.array([-du[1], du[0]]) @ dv2 > 0
                    s = (s[0] + kapp, s[1]) if bak_forst else (s[0], s[1] - kapp)
                    # kort inn bakenden til hele sperra (også hjørnene) ligger over hovedtakets overside
                    if hoved_n is not None and hoved_p is not None:
                        dvv = np.array([-du[1], du[0]])

                        def under(sv):
                            for side in (-B / 2, B / 2):
                                q3 = V(*(du * (p + side) + dvv * sv))
                                zt_ = hoved_p[2] - (hoved_n[0] * (q3[0] - hoved_p[0]) + hoved_n[1] * (q3[1] - hoved_p[1])) / hoved_n[2]
                                if q3[2] < zt_ + 0.012:
                                    return True
                            return False
                        a_, c_ = s
                        for _k in range(300):
                            if under(a_) and a_ < c_ - 0.2:
                                a_ += 0.02
                            elif under(c_) and c_ > a_ + 0.2:
                                c_ -= 0.02
                            else:
                                break
                        s = (a_, c_)
                    if s[1] - s[0] < 0.3:
                        continue
                    L = s[1] - s[0]
                    mid = du * p + np.array([-du[1], du[0]]) * ((s[0] + s[1]) / 2)
                    X3 = ax * dv2[0] + ay * dv2[1]
                    Y3 = ax * du[0] + ay * du[1]
                    if np.cross(X3, Y3) @ nz < 0:
                        Y3 = -Y3
                    stykker.append(("Sperre", "RAFTER", V(*mid), X3, Y3, L, B, hdim, L, f"{round(B * 1000)}×{round(hdim * 1000)}"))
                # lekter oppå sperrene (på tvers, c/c 350 fra takfoten) når taket er tykt nok
                LT = 0.036
                if t >= hdim + LT + 0.01 and np.linalg.norm(fall + 0) > 0 and abs(float(fall @ np.array([0.0, 0.0, 1.0]))) > 0.02:
                    dvv = np.array([-du[1], du[0]])
                    vs = hus @ dvv
                    v0, v1 = float(vs.min()), float(vs.max())
                    # takfoten er den laveste enden langs fallet (dv2 peker nedover)
                    start = v1 if dvv @ dv2 > 0 else v0
                    retn = -1.0 if dvv @ dv2 > 0 else 1.0
                    k = 0
                    while True:
                        vv_ = start + retn * (0.05 + k * 0.35)
                        if not (v0 + 0.03 < vv_ < v1 - 0.03):
                            break
                        sn = _snitt(hull, vv_, dvv)
                        k += 1
                        if sn is None or sn[1] - sn[0] < 0.3:
                            continue
                        Ll = sn[1] - sn[0] - 0.02
                        # _snitt mot dvv gir intervallet langs rot90(dvv) = -du
                        mid_l = dvv * vv_ + np.array([-dvv[1], dvv[0]]) * ((sn[0] + sn[1]) / 2)
                        Xl = ax * du[0] + ay * du[1]
                        Yl = ax * dvv[0] + ay * dvv[1]
                        if np.cross(Xl, Yl) @ nz < 0:
                            Yl = -Yl
                        stykker.append(("Lekt", "MEMBER", V(*mid_l) + nz * hdim, Xl, Yl, Ll, 0.048, LT, Ll, "36×48"))
        if not stykker:
            return berort
        beh = None
        try:
            beh = self._beholder(deler[0])
        except Exception:
            pass
        asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Opplettsverk")
        try:
            asm.PredefinedType = "USERDEFINED"
            asm.ObjectType = "Opplettsverk"
        except Exception:
            pass
        API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
        if beh:
            API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
        barn, lm = [], 0.0
        for navn, predef, sentrum, X3, Y3, lx, ly, lz, lengde, dim in stykker:
            el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
            if predef in ("STUD", "PLATE", "RAFTER"):
                el.PredefinedType = predef
            else:
                el.PredefinedType = "USERDEFINED"
                el.ObjectType = navn
            API("geometry.assign_representation", self.f, product=el,
                representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [self._boks_item(sentrum, X3, Y3, lx, ly, lz)]))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            self._sett_materiale(el, "Konstruksjonsvirke C24", "wood", (0.86, 0.72, 0.52))
            self._qto_lengde(el, round(lengde, 4))
            self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {dim}"})
            self._pset(el, "ViddeArch_Kapp", {"Dimensjon": dim})
            barn.append(el)
            lm += lengde
        API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
        self._pset(asm, PSET, {"Gruppe": gid, "Deler": len(barn), "Lopemeter": round(lm, 2), "Dimensjon": stykker[0][9]})
        return berort | {asm.GlobalId} | {e.GlobalId for e in barn}

    def opplettsverk(self, gid):
        """Legger (eller bygger på nytt) stenderverk og sperrer i takopplettet."""
        g = self._opplett_gruppe(gid)
        if g is None:
            raise ValueError("Fant ikke takopplettet")

        def fn():
            b = self._bygg_opplettsverk(g)
            self._pset(g, PSET, {"Av": False})
            return {"deler": sum(len(r.RelatedObjects) for a in self._opplettsverk_for(g.GlobalId) for r in a.IsDecomposedBy or [])}, b
        return self.kjor(fn)

    def fjern_opplettsverk(self, gid):
        g = self._opplett_gruppe(gid)
        if g is None:
            raise ValueError("Fant ikke takopplettet")

        def fn():
            b = self._fjern_opplettsverk(g.GlobalId)
            self._pset(g, PSET, {"Av": True})
            return {"fjernet": True}, b | {g.GlobalId}
        return self.kjor(fn)

    def opplettsverk_data(self, gid):
        g = self._opplett_gruppe(gid)
        if g is None:
            return None
        a = self._opplettsverk_for(g.GlobalId)
        if not a:
            return None
        d = uel.get_pset(a[0], PSET) or {}
        return {"deler": d.get("Deler"), "lopemeter": d.get("Lopemeter")}
