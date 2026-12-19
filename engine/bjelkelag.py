# ViddeArch – bjelkelag i dekker: bjelker c/c i korteste spennretning, randbord langs endene, og vekslingsbjelker og
# vekslinger rundt hull (trappehull, sjakter). Dimensjonen kommer fra sjiktet med rammeverk i dekketypen
# (f.eks. «Bjelkelag C24 48×223 c/c 600»). Kommer automatisk i nye dekker med bjelkelag, og følger dekket.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_Bjelkelag"


class Bjelkelag:
    def _bjelkesjikt(self, dekke):
        """(ramme, dybde fra oversiden, tykkelse) for det tykkeste rammeverkssjiktet i dekketypen."""
        try:
            m = uel.get_material(dekke, should_inherit=True)
        except Exception:
            return None
        if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
            m = m.ForLayerSet
        if m is None or not m.is_a("IfcMaterialLayerSet"):
            return None
        best, acc = None, 0.0
        for ly in m.MaterialLayers:
            t = self.tilm(ly.LayerThickness or 0)
            r = self._mat_data(ly.Material).get("ramme") if ly.Material is not None else None
            if r and r.get("b") and not r.get("rutenett") and t >= 0.09 and (best is None or t > best[2]):
                best = (r, acc, t)
            acc += t
        return best

    def _himlingslekter_sjikt(self, dekke, under):
        """(dybde, tykkelse, ramme) for et tynt rammeverkssjikt (lekter/lydbøyler) under bjelkesjiktet."""
        try:
            m = uel.get_material(dekke, should_inherit=True)
        except Exception:
            return None
        if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
            m = m.ForLayerSet
        if m is None or not m.is_a("IfcMaterialLayerSet"):
            return None
        acc = 0.0
        for ly in m.MaterialLayers:
            t = self.tilm(ly.LayerThickness or 0)
            r = self._mat_data(ly.Material).get("ramme") if ly.Material is not None else None
            if acc >= under - 1e-6 and r and r.get("b") and not r.get("rutenett") and 0.015 <= t < 0.09:
                return acc, t, r
            acc += t
        return None

    def _bjelkelag_for(self, g):
        return self._samlinger_for(PSET, "Dekke", g)

    def bjelkelag_data(self, dekke):
        a = self._bjelkelag_for(dekke.GlobalId)
        if not a:
            return None
        d = uel.get_pset(a[0], PSET) or {}
        return {"roter": bool((uel.get_pset(dekke, PSET) or {}).get("Roter")), "cc": float(d.get("Cc") or 0.6), "bjelker": d.get("Bjelker"), "rader": d.get("Rader") or d.get("Bjelker"), "vekslinger": d.get("Vekslinger"), "kubbinger": d.get("Kubbinger") or 0, "lopemeter": d.get("Lopemeter"), "dimensjon": d.get("Dimensjon")}

    def _dekkeflate(self, dekke):
        """(omriss i plan med hull, kote for oversiden) fra 3D-formen."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        mf = self._mesh(dekke)
        if mf is None:
            return None
        V, F = mf
        tri = V[F]
        kr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        A = np.linalg.norm(kr, axis=1)
        ok = A > 1e-9
        nz = np.zeros(len(A))
        nz[ok] = kr[ok, 2] / A[ok]
        topp = float(V[:, 2].max())
        idx = [i for i in np.nonzero(ok & (nz > 0.9))[0] if abs(float(tri[i][:, 2].mean()) - topp) < 0.01]
        if not idx:
            return None
        pol = unary_union([Polygon([(float(p[0]), float(p[1])) for p in tri[i]]).buffer(1e-5) for i in idx]).buffer(-1e-5)
        return pol, topp

    def _bygg_bjelkelag(self, dekke, cc=None):
        from shapely.geometry import LineString, Polygon
        berort = set()
        for a in self._bjelkelag_for(dekke.GlobalId):
            berort |= self._fjern_samling(a)
        sj = self._bjelkesjikt(dekke)
        if sj is None:
            raise ValueError("Dekketypen har ikke noe sjikt med bjelker (velg en dekketype med bjelkelag)")
        r, dybde, tyk = sj
        b = float(r["b"])
        cc = float(cc or r.get("cc") or 0.6)
        fl = self._dekkeflate(dekke)
        if fl is None or fl[0].is_empty:
            raise ValueError("Fant ikke oversiden av dekket")
        pol, ztopp = fl
        # spennretning: korteste side av det minste omsluttende rektangelet
        mr = list(pol.minimum_rotated_rectangle.exterior.coords)
        s1 = np.array(mr[1]) - np.array(mr[0])
        s2 = np.array(mr[2]) - np.array(mr[1])
        kort, lang = (s1, s2) if np.linalg.norm(s1) <= np.linalg.norm(s2) else (s2, s1)
        if (uel.get_pset(dekke, PSET) or {}).get("Roter"):
            kort, lang = lang, kort  # brukeren har snudd spennretningen
        opp2 = kort / np.linalg.norm(kort)   # langs bjelkene
        u2 = lang / np.linalg.norm(lang)      # c/c-retningen
        if max(np.linalg.norm(s1), np.linalg.norm(s2)) > 200:
            raise ValueError("Dekket er for stort til bjelkelag (høyst 200 m)")
        from shapely import affinity
        # over i (u, opp)-koordinater
        M2 = [u2[0], u2[1], opp2[0], opp2[1], 0.0, 0.0]
        lp = affinity.affine_transform(pol, M2)
        u = np.array([u2[0], u2[1], 0.0])
        opp = np.array([opp2[0], opp2[1], 0.0])
        Mlp = M2
        if np.cross(u, opp)[2] < 0:
            opp = -opp
            Mlp = [u2[0], u2[1], -opp2[0], -opp2[1], 0.0, 0.0]
            lp = affinity.affine_transform(pol, Mlp)
        n_ = np.array([0.0, 0.0, 1.0])
        Q0 = np.array([0.0, 0.0, ztopp])
        u0, o0, u1, o1 = lp.bounds
        hull = [Polygon(h) for g in getattr(lp, "geoms", [lp]) for h in g.interiors if Polygon(h).bounds[2] - Polygon(h).bounds[0] >= 0.1]
        pos = [u0 + b / 2]
        k = 1
        while u0 + k * cc < u1 - b:
            pos.append(u0 + k * cc)
            k += 1
        pos.append(u1 - b / 2)
        # dobbel bjelke under vegger som står på dekket parallelt med bjelkene (bærer veggen og gir spikerslag)
        under_vegg = []
        for _w, A, B_, T in self._vegger_paa(dekke, pol, ztopp):
            d2 = (B_ - A)[:2]
            if abs(float(d2 @ opp2) / np.linalg.norm(d2)) < 0.98:
                continue
            mid = (A[:2] + B_[:2]) / 2 + np.array([-d2[1], d2[0]]) / np.linalg.norm(d2) * (T / 2)
            under_vegg.append(float(mid @ u2))
        for xw in under_vegg:
            pos = [x for x in pos if abs(x - xw) > 1.5 * b] + [xw - b / 2, xw + b / 2]
        # vegger under dekket parallelt med bjelkene: en bjelke rett over veggen (spikerslag for himlingen), om ingen står der
        for _w, A, B_, T in self._vegger_paa(dekke, pol, ztopp, under=True):
            d2 = (B_ - A)[:2]
            if abs(float(d2 @ opp2) / np.linalg.norm(d2)) < 0.98:
                continue
            mid = (A[:2] + B_[:2]) / 2 + np.array([-d2[1], d2[0]]) / np.linalg.norm(d2) * (T / 2)
            xw = float(mid @ u2)
            if u0 + b < xw < u1 - b and not any(abs(x - xw) < max(0.15, T / 2) for x in pos):
                pos.append(xw)
        veks = []
        for h in hull:
            h0, _a, h1, _b = h.bounds
            pos = [x for x in pos if abs(x - (h0 - b / 2)) > b and abs(x - (h1 + b / 2)) > b] + [h0 - b / 2, h1 + b / 2]
            veks.append((h0 - b / 2, h1 + b / 2))
        pos.sort()
        # bærende vegger under dekket på tvers av bjelkene: bjelker lengre enn største handelslengde skjøtes over dem
        opplegg = []
        for _w, A, B_, T in self._vegger_paa(dekke, pol, ztopp, under=True):
            d2 = (B_ - A)[:2]
            if abs(float(d2 @ opp2) / np.linalg.norm(d2)) > 0.2:
                continue  # ikke på tvers av bjelkene
            mid_off = np.array([-d2[1], d2[0]]) / np.linalg.norm(d2) * (T / 2)
            pa = np.asarray(A[:2], float) + mid_off
            pb = np.asarray(B_[:2], float) + mid_off
            ua_ = Mlp[0] * pa[0] + Mlp[1] * pa[1]
            ub_ = Mlp[0] * pb[0] + Mlp[1] * pb[1]
            ow = (Mlp[2] * (pa[0] + pb[0]) + Mlp[3] * (pa[1] + pb[1])) / 2
            opplegg.append((min(ua_, ub_) - 0.05, max(ua_, ub_) + 0.05, ow))
        MAKS_BJ = 5.7

        def skjot(x, ya, yb):
            """Del bjelken [ya, yb] over vegger under, nærmest midten, til bitene er korte nok."""
            if yb - ya <= MAKS_BJ:
                return [(ya, yb)]
            kand = [ow for a_, b_, ow in opplegg if a_ <= x <= b_ and ya + 0.5 < ow < yb - 0.5]
            if not kand:
                return [(ya, yb)]
            mid = (ya + yb) / 2
            ow = min(kand, key=lambda q: abs(q - mid))
            return skjot(x, ya, ow) + skjot(x, ow, yb)
        ytre = Polygon(lp.exterior) if lp.geom_type == "Polygon" else lp
        kant = ytre.exterior if ytre.geom_type == "Polygon" else None
        deler = []
        yy = -u if float(np.cross(opp, -u) @ n_) > 0 else u
        for x in pos:
            hel = ytre if any(abs(x - a) < 1e-6 or abs(x - c) < 1e-6 for a, c in veks) else lp
            L = hel.intersection(LineString([(x, o0 - 1), (x, o1 + 1)]))
            for s_ in getattr(L, "geoms", [L]):
                if s_.geom_type != "LineString" or s_.length < 0.2:
                    continue
                ya, yb = sorted((s_.coords[0][1], s_.coords[-1][1]))
                # randbordet tar de ytterste 48 mm der bjelken møter dekkekanten
                from shapely.geometry import Point
                if kant is not None and kant.distance(Point(x, ya)) < 1e-3:
                    ya += b
                if kant is not None and kant.distance(Point(x, yb)) < 1e-3:
                    yb -= b
                if yb - ya < 0.2:
                    continue
                for ya2, yb2 in skjot(x, ya, yb):
                    c = Q0 + u * x + opp * ((ya2 + yb2) / 2) - n_ * (dybde + tyk)
                    deler.append(("Bjelke", "MEMBER", c, opp, yy, yb2 - ya2, b, tyk, yb2 - ya2))
        # randbord langs dekkekantene på tvers av bjelkene
        if kant is not None:
            cc_ = list(kant.coords)
            for (xa, ya_), (xb, yb_) in zip(cc_, cc_[1:]):
                e = np.array([xb - xa, yb_ - ya_])
                Le = float(np.linalg.norm(e))
                if Le < 0.3 or abs(e[1]) / Le > 0.5:
                    continue  # bare kanter omtrent på tvers av bjelkene
                ex = (u * e[0] + opp * e[1]) / Le
                inn = np.cross(n_, ex)
                midt = Q0 + u * ((xa + xb) / 2) + opp * ((ya_ + yb_) / 2)
                # innover i dekket
                pm = np.array([(xa + xb) / 2, (ya_ + yb_) / 2])
                from shapely.geometry import Point
                inn2 = np.array([float(inn @ u), float(inn @ opp)])
                if not lp.buffer(1e-4).contains(Point(*(pm + inn2 * 0.1))):
                    inn = -inn
                c = midt + inn * (b / 2) - n_ * (dybde + tyk)
                deler.append(("Randbord", "PLATE", c, ex, inn if float(np.cross(ex, inn) @ n_) > 0 else -inn, Le, b, tyk, Le))
        # himlingslekter (lekter eller lydbøyler) på tvers av bjelkene under bjelkelaget
        hl = self._himlingslekter_sjikt(dekke, dybde + tyk)
        if hl is not None:
            hd, ht, hr = hl
            hcc = float(hr.get("cc") or 0.6)
            o = o0 + 0.05
            xx_ = u if float(np.cross(u, opp) @ n_) > 0 else -u
            while o < o1 - 0.02:
                L = lp.intersection(LineString([(u0 - 1, o), (u1 + 1, o)]))
                for s_ in getattr(L, "geoms", [L]):
                    if s_.geom_type == "LineString" and s_.length > 0.2:
                        xa_, xb_ = sorted((s_.coords[0][0], s_.coords[-1][0]))
                        c = Q0 + u * ((xa_ + xb_) / 2) + opp * o - n_ * (hd + ht)
                        deler.append(("Himlingslekt", "MEMBER", c, xx_, opp, xb_ - xa_, float(hr.get("b") or 0.048), ht, xb_ - xa_))
                o += hcc
        # vekslinger over og under hull
        for h in hull:
            h0, ho0, h1, ho1 = h.bounds
            for o in (ho0 - b / 2, ho1 + b / 2):
                c = Q0 + u * ((h0 + h1) / 2) + opp * o - n_ * (dybde + tyk)
                xx = u if float(np.cross(u, opp) @ n_) > 0 else -u
                deler.append(("Veksling", "MEMBER", c, xx, opp, h1 - h0, b, tyk, h1 - h0))
        # kubbing midt i spennet (tommelfingerregel: spenn over 4 m får én rad, over 6,5 m to rader) – spennet regnes
        # mellom opplegg (dekkekantene og bærende vegger under). Kubbene forskyves litt annenhver gang så de kan spikres
        from shapely.geometry import Point
        xs = sorted(set(round(x, 6) for x in pos))
        xx = u if float(np.cross(u, opp) @ n_) > 0 else -u
        for i_, (xa, xb) in enumerate(zip(xs, xs[1:])):
            lx_ = (xb - xa) - b
            if lx_ < 0.05:
                continue
            xm_ = (xa + xb) / 2
            stotter = sorted([o0, o1] + [ow for a_, b_, ow in opplegg if a_ <= xm_ <= b_ and o0 + 0.3 < ow < o1 - 0.3])
            for sa, sb in zip(stotter, stotter[1:]):
                spenn = sb - sa
                rader = 0 if spenn <= 4.0 else (1 if spenn <= 6.5 else 2)
                for r_ in range(1, rader + 1):
                    o = sa + spenn * r_ / (rader + 1) + (b / 2 if i_ % 2 else -b / 2)
                    pm = Point(xm_, o)
                    if not lp.contains(pm) or any(h.buffer(b).contains(pm) for h in hull):
                        continue
                    c = Q0 + u * xm_ + opp * o - n_ * (dybde + tyk)
                    deler.append(("Kubbing", "MEMBER", c, xx, opp, lx_, b, tyk, lx_))
        if not deler:
            raise ValueError("Fant ingen plass til bjelker i dekket")
        # bjelkerader (en skjøtt bjelke er én rad, men to biter)
        nrader = len({round(float(c_ @ u), 3) for n_d, _p, c_, *_r in deler if n_d == "Bjelke"})
        beh = self._beholder(dekke)
        asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Bjelkelag")
        asm.PredefinedType = "USERDEFINED"
        asm.ObjectType = "Bjelkelag"
        API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
        if beh:
            API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
        virke = r.get("virke") or "Konstruksjonsvirke C24"
        dim = f"{round(b * 1000)}×{round(tyk * 1000)}"
        barn, lm, nb, nv, nk = [], 0.0, 0, 0, 0
        for navn, predef, c, x, y, lx, ly, lz, lengde in deler:
            el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
            el.PredefinedType = predef
            API("geometry.assign_representation", self.f, product=el,
                representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [self._boks_item(c, x, y, lx, ly, lz)]))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            self._sett_materiale(el, virke, "wood", (0.86, 0.72, 0.52))
            self._qto_lengde(el, round(lengde, 4))
            eget = f"{round(lz * 1000)}×{round(ly * 1000)}" if navn == "Himlingslekt" else dim
            self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {eget}"})
            if navn == "Himlingslekt":
                self._pset(el, "ViddeArch_Kapp", {"Dimensjon": eget})
            barn.append(el)
            lm += lengde
            nb += navn == "Bjelke"
            nv += navn == "Veksling"
            nk += navn == "Kubbing"
        API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
        self._pset(asm, PSET, {"Dekke": dekke.GlobalId, "Cc": cc, "Bjelker": nb, "Rader": nrader, "Vekslinger": nv, "Kubbinger": nk, "Lopemeter": round(lm, 2), "Dimensjon": dim})
        self._pset(dekke, PSET, {"Signatur": self._bjelke_signatur(dekke)})
        return berort | {asm.GlobalId, dekke.GlobalId} | {e.GlobalId for e in barn}, {"bjelker": nb, "vekslinger": nv, "kubbinger": nk, "lopemeter": round(lm, 2)}

    def _vegger_paa(self, dekke, pol=None, ztopp=None, under=False):
        """Veggene som står på dekket (eller, med under=True, som dekket hviler på / går over): [(vegg, start, slutt, tykkelse)]."""
        from shapely.geometry import Point
        if pol is None:
            fl = self._dekkeflate(dekke)
            if fl is None:
                return []
            pol, ztopp = fl
        inne = pol.buffer(-0.05)
        ut = []
        for w in self.f.by_type("IfcWall"):
            try:
                ak = self._vegg_akse(w)
                if ak is None:
                    continue
                A, B_ = np.asarray(ak[0], float), np.asarray(ak[1], float)
                d2 = (B_ - A)[:2]
                if np.linalg.norm(d2) < 0.5:
                    continue
                T = float(ak[3] or 0.1)
                mid = (A[:2] + B_[:2]) / 2 + np.array([-d2[1], d2[0]]) / np.linalg.norm(d2) * (T / 2)
                if not inne.contains(Point(*mid)):
                    continue
                mf = self._mesh(w)
                if mf is None:
                    continue
                if under:
                    zb = float(self._mesh(dekke)[0][:, 2].min())
                    if abs(float(mf[0][:, 2].max()) - zb) > 0.15:
                        continue
                elif abs(float(mf[0][:, 2].min()) - ztopp) > 0.15:
                    continue
                ut.append((w, A, B_, T))
            except Exception:
                continue
        return ut

    def _bjelke_signatur(self, dekke):
        try:
            fl = self._dekkeflate(dekke)
            sj = self._bjelkesjikt(dekke)
            vg = sorted((round(float(A[0]), 3), round(float(A[1]), 3), round(float(B_[0]), 3), round(float(B_[1]), 3)) for _w, A, B_, _t in self._vegger_paa(dekke, *fl)) if fl else []
            vg += ["under"] + sorted((round(float(A[0]), 3), round(float(A[1]), 3), round(float(B_[0]), 3), round(float(B_[1]), 3)) for _w, A, B_, _t in self._vegger_paa(dekke, *fl, under=True)) if fl else []
            return repr((round(fl[1], 3), fl[0].wkt if fl else None, (sj[1], sj[2]) if sj else None, vg))[:4000]
        except Exception:
            return ""

    def bjelkelag(self, dekke_id, cc=None, roter=None):
        d = self.f.by_guid(dekke_id)
        if not d.is_a("IfcSlab"):
            raise ValueError("Velg et dekke")
        if cc is not None and not (0.3 <= float(cc) <= 1.2):
            raise ValueError("Bjelkene må stå mellom 300 og 1200 mm fra hverandre")

        def fn():
            if roter is not None:
                self._pset(d, PSET, {"Roter": bool(roter)})
            b, res = self._bygg_bjelkelag(d, cc)
            self._pset(d, PSET, {"Av": False})
            return res, b
        return self.kjor(fn)

    def fjern_bjelkelag(self, dekke_id):
        d = self.f.by_guid(dekke_id)

        def fn():
            b = set()
            for a in self._bjelkelag_for(d.GlobalId):
                b |= self._fjern_samling(a)
            if not b:
                raise ValueError("Dekket har ikke bjelkelag")
            self._pset(d, PSET, {"Av": True})
            return {"fjernet": len(b)}, b | {d.GlobalId}
        return self.kjor(fn)

    def oppdater_bjelkelag(self, berort):
        ut = set()
        if not berort:
            return ut
        for a in list(self.f.by_type("IfcElementAssembly")):
            g = (uel.get_pset(a, PSET) or {}).get("Dekke")
            if not g:
                continue
            try:
                self.f.by_guid(g)
            except RuntimeError:
                ut |= self._fjern_samling(a)
        auto = self.rammeverk_innstillinger()["auto"]
        kandidater = list(berort)
        # en vegg er lagt til, flyttet eller slettet: dekker med bjelkelag sjekkes (dobbel bjelke under veggen)
        def _vegg_eller_borte(g):
            try:
                return self.f.by_guid(g).is_a("IfcWall")
            except RuntimeError:
                return True
        if any(_vegg_eller_borte(g) for g in berort):
            kandidater += [x.GlobalId for x in self.f.by_type("IfcSlab") if self._bjelkelag_for(x.GlobalId)]
        for g in dict.fromkeys(kandidater):
            try:
                d = self.f.by_guid(g)
            except RuntimeError:
                continue
            if not d.is_a("IfcSlab"):
                continue
            ps = uel.get_pset(d, PSET) or {}
            har = bool(self._bjelkelag_for(g))
            if ps.get("Av") is True or (not har and not auto):
                continue
            if self._bjelkesjikt(d) is None:
                if har:
                    for a in self._bjelkelag_for(g):
                        ut |= self._fjern_samling(a)
                continue
            if har and ps.get("Signatur") == self._bjelke_signatur(d):
                continue
            try:
                b, _r = self._bygg_bjelkelag(d, (uel.get_pset(self._bjelkelag_for(g)[0], PSET) or {}).get("Cc") if har else None)
                ut |= b
            except Exception:
                pass
        return ut
