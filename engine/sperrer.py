# ViddeArch – sperrer i tak: sperrer c/c langs hvert takplan, kappet mot takets omriss, og vekslinger rundt hull
# (takvinduer, pipe, opplett). Dimensjonen kommer fra det tykkeste sjiktet med rammeverk i taktypen
# (f.eks. «Sperrer C24 48×223 c/c 600»). Flate tak får bjelker i den korteste retningen.
# Hver sperre blir et IfcMember (RAFTER) i et IfcElementAssembly med lengde, og følger med når taket endres.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
GYLDIG = ("BRACE", "CHORD", "COLLAR", "MEMBER", "MULLION", "PLATE", "POST", "PURLIN", "RAFTER", "STRINGER", "STRUT", "STUD")  # IfcMemberTypeEnum i IFC4
PSET = "ViddeArch_Sperrer"


PSET_L = "ViddeArch_Lekter"
LEKT = (0.036, 0.048)    # lekter 36×48 på tvers
SLOYFE = (0.023, 0.048)  # sløyfer 23×48 langs sperrene


class Sperrer:
    def _sperresjikt(self, tak):
        """(ramme, dybde fra takflaten til oversiden av sjiktet, tykkelse) for det tykkeste rammeverkssjiktet i taktypen."""
        try:
            m = uel.get_material(tak, should_inherit=True)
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
            if r and r.get("b") and not r.get("rutenett") and (best is None or t > best[2]):
                best = (r, acc, t)
            acc += t
        return best

    def _sperrer_for(self, tak_guid):
        return self._samlinger_for(PSET, "Tak", tak_guid)

    def _fjern_samling(self, a):
        b = set()
        for rel in getattr(a, "IsDecomposedBy", []) or []:
            for d in list(rel.RelatedObjects):
                b.add(d.GlobalId)
                API("root.remove_product", self.f, product=d)
        b.add(a.GlobalId)
        API("root.remove_product", self.f, product=a)
        return b

    def sperre_data(self, tak):
        a = self._sperrer_for(tak.GlobalId)
        if not a:
            return None
        d = uel.get_pset(a[0], PSET) or {}
        return {"cc": float(d.get("Cc") or 0.6), "sperrer": d.get("Sperrer"), "vekslinger": d.get("Vekslinger"),
                "lopemeter": d.get("Lopemeter"), "dimensjon": d.get("Dimensjon"),
                "hanebjelker": bool((uel.get_pset(tak, PSET) or {}).get("Hanebjelker")),
                "saltak": len([f_ for f_ in self._sperreflater(tak) if f_[1] is not None]) == 2}

    def _sperreflater(self, tak):
        """For hvert takplan: (n, opp, u, Q0, polygon i (u, opp)) fra 3D-trekantene som vender opp."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        mf = self._mesh(tak)
        if mf is None:
            return []
        V, F = mf
        tri = V[F]
        kr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        A = np.linalg.norm(kr, axis=1)
        ut = []
        grupper = {}
        for i in np.nonzero(A > 1e-9)[0]:
            n = kr[i] / A[i]
            if n[2] <= 0.05:
                continue
            grupper.setdefault(tuple(np.round(n, 2)), []).append(i)
        # parallelle takflater i ulik høyde (f.eks. to fløyer i et vinkelhus) skilles på avstanden langs normalen
        plan = []
        for k, idx0 in grupper.items():
            nn = np.sum([kr[i] for i in idx0], axis=0)
            nn = nn / np.linalg.norm(nn)
            klynger = []
            for i in sorted(idx0, key=lambda i: float(tri[i].mean(0) @ nn)):
                di = float(tri[i].mean(0) @ nn)
                if klynger and abs(di - klynger[-1][0]) < 0.02:
                    klynger[-1][1].append(i)
                else:
                    klynger.append([di, [i]])
            for d, idx in klynger:
                plan.append((nn, d, idx))
        for nn, d, idx in plan:
            if sum(A[i] for i in idx) / 2 < 0.5:
                continue
            Q0 = nn * d
            opp = np.array([0.0, 0.0, 1.0]) - nn * nn[2]
            if np.linalg.norm(opp) < 1e-3:
                opp = None  # flatt
            else:
                opp = opp / np.linalg.norm(opp)
            if opp is None:
                ut.append((nn, None, None, Q0, [tri[i] for i in idx]))
                continue
            u = np.cross(opp, nn)
            pol = unary_union([Polygon([(float((p - Q0) @ u), float((p - Q0) @ opp)) for p in tri[i]]).buffer(1e-5) for i in idx]).buffer(-1e-5)
            ut.append((nn, opp, u, Q0, pol))
        return ut

    @staticmethod
    def _sidekapp(nn, nj, opp):
        """Sidekapp (grader fra rett kapp, sett ovenfra) der sperra møter skjæringslinjen mot naboflaten (grat/kilerenne)."""
        d = np.cross(np.asarray(nn, float), np.asarray(nj, float))
        dh = np.array([d[0], d[1]])
        oh = np.array([float(opp[0]), float(opp[1])])
        if np.linalg.norm(dh) < 1e-6 or np.linalg.norm(oh) < 1e-6:
            return None
        c = abs(float(dh @ oh)) / (np.linalg.norm(dh) * np.linalg.norm(oh))
        a = math.degrees(math.acos(min(1.0, c)))  # vinkel mellom sperra og linjen i plan
        sk = 90.0 - a
        return round(sk * 2) / 2 if 1.0 < sk < 89.0 else None

    @staticmethod
    def _kapp_mot_naboer(nn, Q0, u, opp, x, ya, yb, D, naboer, ender=None):
        """Kapper sperra [ya, yb] (langs fallet) så linjen på undersiden (dybde D) ligger under sin egen flate og ikke
        under nabotakflatene (samme dybde). Gir møne- og gradkapp."""
        def P(o):
            return Q0 + u * x + opp * o - nn * D
        for nj, dj in naboer:
            def f(o):
                p = P(o)
                return (dj - D - nj[0] * p[0] - nj[1] * p[1]) / nj[2] - p[2]
            fa, fb = f(ya), f(yb)
            if fa >= 0 and fb >= 0:
                continue
            if fa < 0 and fb < 0:
                return ya, ya  # hele sperra ligger under naboflaten
            t = fa / (fa - fb)
            o = ya + t * (yb - ya)
            if fa < 0:
                ya = o
            else:
                yb = o
            if ender is not None:
                ender.append(nj)
        return ya, yb

    @staticmethod
    def _takkanter_mellom(skraa):
        """Kanter der to takflater møtes: (A, B, i, j, konveks). Konveks = møne/grad (naboflaten forlenget ligger over
        denne flaten rett innenfor kanten), ellers kilerenne."""
        from shapely.geometry import Point
        ut = []
        for i, (nk, ok_, uk, Qk, pk) in enumerate(skraa):
            if pk.is_empty:
                continue
            for g_ in getattr(pk, "geoms", [pk]):
                cc_ = list(g_.exterior.coords)
                for (xa, ya_), (xb, yb_) in zip(cc_, cc_[1:]):
                    A = Qk + uk * xa + ok_ * ya_
                    B = Qk + uk * xb + ok_ * yb_
                    if np.linalg.norm(B - A) < 0.3:
                        continue
                    for j, (nj, oj, uj, Qj, pj) in enumerate(skraa):
                        if j <= i or np.allclose(nj, nk, atol=1e-4):
                            continue
                        dj = float(nj @ Qj)
                        if abs(float(nj @ A) - dj) < 0.01 and abs(float(nj @ B) - dj) < 0.01:
                            # punkt litt innenfor kanten på flate i
                            m2 = np.array([(xa + xb) / 2, (ya_ + yb_) / 2])
                            t2 = np.array([xb - xa, yb_ - ya_])
                            n2 = np.array([-t2[1], t2[0]]) / max(np.linalg.norm(t2), 1e-9)
                            if not g_.contains(Point(*(m2 + n2 * 0.05))):
                                n2 = -n2
                            q2 = m2 + n2 * 0.05
                            P = Qk + uk * q2[0] + ok_ * q2[1]
                            zj = (dj - nj[0] * P[0] - nj[1] * P[1]) / nj[2] if abs(nj[2]) > 1e-6 else P[2]
                            ut.append((A, B, i, j, bool(zj > P[2] + 1e-6)))
        return ut

    def _bygg_sperrer(self, tak, cc=None):
        from shapely.geometry import LineString, Polygon
        berort = set()
        for a in self._sperrer_for(tak.GlobalId):
            berort |= self._fjern_samling(a)
        sj = self._sperresjikt(tak)
        if sj is None:
            raise ValueError("Taktypen har ikke noe sjikt med sperrer (velg en taktype med sperrer)")
        r, dybde, tyk = sj
        b = float(r["b"])
        cc = float(cc or r.get("cc") or 0.6)
        flater = self._sperreflater(tak)
        if not flater:
            raise ValueError("Fant ingen takflater")
        deler = []  # (navn, predef, sentrum, x, y, lx, ly, lz, lengde)
        sidekapp_ = {}  # indeks i deler -> sidekapp (grader) for sperrer kappet mot grat/kilerenne
        td_ = self.tak_data(tak) if hasattr(self, "tak_data") else None
        utstikk_ = float(td_["utstikk"]) if td_ and td_.get("utstikk") is not None else 0.0
        skraa = [f_ for f_ in flater if f_[1] is not None]
        alle_sperrer = []  # (flate, punkt på undersiden i takfoten, retning opp langs undersiden, lengde)
        kanter = self._takkanter_mellom(skraa)  # (A, B, i, j, konveks)
        for fi, (nn, opp, u, Q0, pol) in enumerate(flater):
            ki = next((ix for ix, f_ in enumerate(skraa) if f_ is flater[fi]), None)
            if opp is None:
                # flatt tak: bjelker i korteste retning av omrisset
                pts = np.vstack(pol)
                xs, ys = pts[:, 0], pts[:, 1]
                ex, ey = (np.array([1.0, 0, 0]), np.array([0, 1.0, 0])) if (xs.max() - xs.min()) >= (ys.max() - ys.min()) else (np.array([0, 1.0, 0]), np.array([1.0, 0, 0]))
                from shapely.ops import unary_union
                pol2 = unary_union([Polygon([(float(p @ ex), float(p @ ey)) for p in t_]).buffer(1e-5) for t_ in pol]).buffer(-1e-5)
                opp, u, Q0x = ey, ex, np.array([0.0, 0.0, float(Q0[2])])
                pol, Q0 = pol2, Q0x
            n_ = np.cross(u, opp)
            n_ = n_ / np.linalg.norm(n_)
            if pol.is_empty:
                continue
            u0, o0, u1, o1 = pol.bounds
            if u1 - u0 > 200 or o1 - o0 > 200:
                raise ValueError("Taket er for stort til sperrer (høyst 200 m)")
            # naboflater som møter denne i møne eller grad (konveks kant); kilerenner kapper ikke sperrene på denne måten
            naboer = []
            for A_, B_, i_, j_, konv in kanter:
                if konv and ki in (i_, j_):
                    o_ = skraa[j_ if ki == i_ else i_]
                    nb_ = (o_[0], float(o_[0] @ o_[3]))
                    if not any(np.allclose(nb_[0], x_[0]) for x_ in naboer):
                        naboer.append(nb_)
            # sperrer c/c langs takfoten, første og siste ved kantene
            pos = [u0 + b / 2]
            k = 1
            while u0 + k * cc < u1 - b:
                pos.append(u0 + k * cc)
                k += 1
            pos.append(u1 - b / 2)
            # c/c regnes fra samme fysiske ende på alle flater (motstående sperrer står parvis, f.eks. for hanebjelker)
            if float(np.asarray(u, float) @ np.array([1.0, 1e-3, 0.0])) < 0:
                pos = sorted(u0 + u1 - x_ for x_ in pos)
            # vekslingssperrer: hele sperrer tett inntil hver side av hull, som vekslingene henger i
            for h in getattr(pol, "interiors", []):
                hu0_, _o0, hu1_, _o1 = Polygon(h).bounds
                if hu1_ - hu0_ >= 0.1:
                    pos = [x for x in pos if abs(x - (hu0_ - b / 2)) > b and abs(x - (hu1_ + b / 2)) > b] + [hu0_ - b / 2, hu1_ + b / 2]
            pos.sort()
            hele = []  # (x, ya, yb) for sperrene i flaten, til raftekubbingen
            for x in pos:
                # vekslingssperrene går forbi hullet: kapp mot omrisset uten hull
                hel = Polygon(pol.exterior) if any(abs(x - (Polygon(h).bounds[0] - b / 2)) < 1e-6 or abs(x - (Polygon(h).bounds[2] + b / 2)) < 1e-6 for h in getattr(pol, "interiors", [])) else pol
                L = hel.intersection(LineString([(x, o0 - 1), (x, o1 + 1)]))
                for s_ in getattr(L, "geoms", [L]):
                    if s_.geom_type != "LineString" or s_.length < 0.2:
                        continue
                    (xa, ya), (xb, yb) = s_.coords[0], s_.coords[-1]
                    ya, yb = min(ya, yb), max(ya, yb)
                    # mot møne og grader: kapp så undersiden av sperra ikke går inn under nabotakflaten
                    ender_ = []
                    ya, yb = self._kapp_mot_naboer(nn, Q0, u, opp, x, ya, yb, dybde + tyk, naboer, ender_)
                    if yb - ya < 0.2:
                        continue
                    sidek = [v_ for v_ in (self._sidekapp(nn, nj_, opp) for nj_ in ender_) if v_]
                    hele.append((x, ya, yb))
                    alle_sperrer.append((ki, Q0 + u * x + opp * ya - n_ * (dybde + tyk), np.asarray(opp, float), yb - ya, np.asarray(u, float)))
                    sentrum = Q0 + u * x + opp * ((ya + yb) / 2) - n_ * (dybde + tyk)
                    deler.append(("Sperre", "RAFTER", sentrum, opp, -u if float(np.cross(opp, -u) @ n_) > 0 else u, yb - ya, b, tyk, yb - ya))
                    if sidek:
                        sidekapp_[len(deler) - 1] = max(sidek)
            # raftekubbing over vegglinja: tetter mellom sperrene der de krysser ytterveggen (takutstikket innenfor)
            oh = float(np.linalg.norm(np.asarray(opp, float)[:2]))
            if utstikk_ > 0.05 and oh > 0.05 and ki is not None:
                ov = o0 + utstikk_ / oh
                krysser = sorted(x for x, ya, yb in hele if ya + 0.05 < ov < yb - 0.05)
                xx = u if float(np.cross(u, opp) @ n_) > 0 else -u
                for xa_, xb_ in zip(krysser, krysser[1:]):
                    gap = xb_ - xa_ - b
                    if 0.05 < gap < 1.3:
                        sentrum = Q0 + u * ((xa_ + xb_) / 2) + opp * ov - n_ * (dybde + tyk)
                        deler.append(("Raftekubbing", "MEMBER", sentrum, xx, opp, gap, b, tyk, gap))
            # vekslinger over og under hull i flaten
            for h in getattr(pol, "interiors", []):
                hu0, ho0, hu1, ho1 = Polygon(h).bounds
                if hu1 - hu0 < 0.1:
                    continue
                for o in (ho0 - b / 2, ho1 + b / 2):
                    # x langs takfoten, y opp langs fallet, z = takets normal
                    xx = u if float(np.cross(u, opp) @ n_) > 0 else -u
                    sentrum = Q0 + u * ((hu0 + hu1) / 2) + opp * o - n_ * (dybde + tyk)
                    deler.append(("Veksling", "MEMBER", sentrum, xx, opp, hu1 - hu0, b, tyk, hu1 - hu0))
        # hanebjelker (valgfritt): vannrett bjelke mellom motstående sperrer en tredjedel ned fra mønet, ved siden av sperrene
        if (uel.get_pset(tak, PSET) or {}).get("Hanebjelker") and len(skraa) == 2:
            s1 = [x_ for x_ in alle_sperrer if x_[0] == 0]
            s2 = [x_ for x_ in alle_sperrer if x_[0] == 1]
            for k1, A1, d1, L1, u1_ in s1:
                top1 = A1 + d1 * L1
                best = None
                for k2, A2, d2, L2, u2_ in s2:
                    top2 = A2 + d2 * L2
                    off = float((top2 - top1) @ u1_)
                    if abs(off) < 0.06 and (best is None or abs(off) < abs(best[0])):
                        best = (off, A2, d2, L2)
                if best is None:
                    continue
                _o, A2, d2, L2 = best
                top2 = A2 + d2 * L2
                zr = min(top1[2], top2[2])
                zf = max(A1[2], A2[2])
                zc = zr - (zr - zf) / 3.0
                if zc - zf < 0.3:
                    continue
                t1 = (zc - A1[2]) / max(d1[2], 1e-6)
                t2 = (zc - A2[2]) / max(d2[2], 1e-6)
                P1, P2 = A1 + d1 * t1, A2 + d2 * t2
                e = P2 - P1
                Lc = float(np.linalg.norm(e))
                if Lc < 0.4:
                    continue
                ex = e / Lc
                yy = u1_ if float(np.cross(ex, u1_)[2]) > 0 else -u1_
                # ved siden av sperrene (forskjøvet én bredde langs mønet), oversiden i høyden zc
                sentrum = (P1 + P2) / 2 + u1_ * b - np.array([0.0, 0.0, 0.148])
                deler.append(("Hanebjelke", "MEMBER", sentrum, ex, yy, Lc + 0.1, b, 0.148, Lc + 0.1))
        # gradsperrer, mønebord og kilerennesperrer der to takflater møtes
        for A, B, i_, j_, konveks in kanter:
            nk, nj = skraa[i_][0], skraa[j_][0]
            e = B - A
            Le = float(np.linalg.norm(e))
            ex = e / Le
            vann = abs(float(ex[2])) < 0.02
            nb = nk + nj
            nb = nb / np.linalg.norm(nb)
            mid = (A + B) / 2
            navn = "Mønebord" if vann else ("Gradsperre" if konveks else "Kilerennesperre")
            w = np.cross([0.0, 0.0, 1.0], ex)
            if np.linalg.norm(w) < 1e-6:
                continue
            w = w / np.linalg.norm(w)
            zz = np.cross(ex, w)
            hoyde = tyk + (0.05 if navn == "Mønebord" else 0.0)
            topp = mid - nb * dybde
            sentrum = topp - zz * hoyde
            if navn == "Mønebord" and Le > 5.7:
                # mønebordet skjøtes i like lange biter på høyst 5,7 m (største vanlige handelslengde)
                nbit = int(math.ceil(Le / 5.7))
                lb = Le / nbit
                for k_ in range(nbit):
                    c_ = sentrum + ex * (-Le / 2 + lb * (k_ + 0.5))
                    deler.append((navn, "MEMBER", c_, ex, w, lb, b, hoyde, lb))
                continue
            deler.append((navn, "RAFTER" if navn != "Mønebord" else "MEMBER", sentrum, ex, w, Le, b if navn != "Gradsperre" else 2 * b, hoyde, Le))
        if not deler:
            raise ValueError("Fant ingen plass til sperrer i takflatene")
        beh = self._beholder(tak)
        asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Sperrer")
        try:
            asm.PredefinedType = "USERDEFINED"
            asm.ObjectType = "Sperrer"
        except Exception:
            pass
        API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
        if beh:
            API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
        virke = r.get("virke") or "Konstruksjonsvirke C24"
        dim = f"{round(b * 1000)}×{round(tyk * 1000)}"
        barn, lm, ns, nv = [], 0.0, 0, 0
        for i_d, (navn, predef, sentrum, x, y, lx, ly, lz, lengde) in enumerate(deler):
            el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
            if predef in GYLDIG:
                el.PredefinedType = predef
            else:
                el.PredefinedType = "USERDEFINED"
                el.ObjectType = navn
            item = self._boks_item(sentrum, x, y, lx, ly, lz)
            API("geometry.assign_representation", self.f, product=el,
                representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [item]))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            self._sett_materiale(el, virke, "wood", (0.86, 0.72, 0.52))
            self._qto_lengde(el, round(lengde, 4))
            eget = f"{round(ly * 1000)}×{round(lz * 1000)}" if navn in ("Gradsperre", "Mønebord", "Kilerennesperre", "Hanebjelke") else dim
            self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {eget}"})
            if eget != dim:
                self._pset(el, "ViddeArch_Kapp", {"Dimensjon": eget})
            if i_d in sidekapp_:
                self._pset(el, "ViddeArch_Kapp", {"Sidekapp": sidekapp_[i_d]})
            barn.append(el)
            lm += lengde
            ns += navn == "Sperre"
            nv += navn == "Veksling"
        API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
        self._pset(asm, PSET, {"Tak": tak.GlobalId, "Cc": cc, "Sperrer": ns, "Vekslinger": nv, "Lopemeter": round(lm, 2), "Dimensjon": dim})
        return berort | {asm.GlobalId, tak.GlobalId} | {e.GlobalId for e in barn}, {"sperrer": ns, "vekslinger": nv, "lopemeter": round(lm, 2)}

    def sperrer(self, tak_id, cc=None, hanebjelker=None):
        """Legger sperrer i taket (eller bygger dem på nytt med ny c/c, med eller uten hanebjelker)."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        if cc is not None and not (0.3 <= float(cc) <= 1.2):
            raise ValueError("Sperrene må stå mellom 300 og 1200 mm fra hverandre")

        def fn():
            if hanebjelker is not None:
                self._pset(tak, PSET, {"Hanebjelker": bool(hanebjelker)})
            b, res = self._bygg_sperrer(tak, cc)
            if (uel.get_pset(tak, PSET) or {}).get("Av"):
                self._pset(tak, PSET, {"Av": False})
            return res, b
        return self.kjor(fn)

    def fjern_sperrer(self, tak_id):
        tak = self.f.by_guid(tak_id)

        def fn():
            b = set()
            for a in self._sperrer_for(tak.GlobalId):
                b |= self._fjern_samling(a)
            if not b:
                raise ValueError("Taket har ikke sperrer")
            self._pset(tak, PSET, {"Av": True})
            return {"fjernet": len(b)}, b | {tak.GlobalId}
        return self.kjor(fn)

    # ---------- sløyfer og lekter ----------
    def _lektesjikt(self, tak):
        """(dybde, tykkelse) for luftesjiktet med lekter over sperrene (det øverste rammeverkssjiktet over sperresjiktet)."""
        try:
            m = uel.get_material(tak, should_inherit=True)
        except Exception:
            return None
        if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
            m = m.ForLayerSet
        if m is None or not m.is_a("IfcMaterialLayerSet"):
            return None
        sp = self._sperresjikt(tak)
        acc = 0.0
        for ly in m.MaterialLayers:
            t = self.tilm(ly.LayerThickness or 0)
            if sp and acc >= sp[1] - 1e-6:
                break
            navn = ((ly.Material.Name if ly.Material else "") or "").lower()
            r = self._mat_data(ly.Material).get("ramme") if ly.Material is not None else None
            if t >= 0.03 and (r or "lekt" in navn or "luft" in navn):
                return acc, t
            acc += t
        return None

    def _lekteavstand(self, tak):
        """Vanlig lekteavstand etter taktekkingen (øverste sjikt): takstein 350, skifer 300, stålplater og shingel 600."""
        try:
            m = uel.get_material(tak, should_inherit=True)
            if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
                m = m.ForLayerSet
            navn = (m.MaterialLayers[0].Material.Name or "").lower() if m is not None and m.is_a("IfcMaterialLayerSet") else ""
        except Exception:
            navn = ""
        if "skifer" in navn:
            return 0.3
        if "stål" in navn or "plate" in navn or "shingel" in navn:
            return 0.6
        return 0.35

    def lekter_data(self, tak):
        a = self._samlinger_for(PSET_L, "Tak", tak.GlobalId)
        if not a:
            return None
        d = uel.get_pset(a[0], PSET_L) or {}
        return {"cc": float(d.get("Cc") or 0.35), "lekter": d.get("Lekter"), "sloyfer": d.get("Sloyfer"), "lopemeter": d.get("Lopemeter")}

    def _bygg_lekter(self, tak, cc=None):
        from shapely.geometry import LineString
        berort = set()
        for a in self._samlinger_for(PSET_L, "Tak", tak.GlobalId):
            berort |= self._fjern_samling(a)
        ls = self._lektesjikt(tak)
        if ls is None:
            raise ValueError("Taktypen har ikke noe lektesjikt over sperrene")
        dybde, tyk = ls
        cc = float(cc or 0.35)
        sp = self._sperresjikt(tak)
        scc = float((sp[0].get("cc") if sp else None) or 0.6)
        # vanlig: sløyfer i resten av høyden og lekter 36 mm øverst (72 mm sjikt = 36 + 36)
        tl = LEKT[0] if tyk - LEKT[0] >= 0.019 else tyk / 2
        ts = tyk - tl
        deler = []
        for nn, opp, u, Q0, pol in self._sperreflater(tak):
            if opp is None or pol.is_empty:
                continue
            n_ = np.cross(u, opp)
            n_ = n_ / np.linalg.norm(n_)
            xx = u if float(np.cross(u, opp) @ n_) > 0 else -u
            u0, o0, u1, o1 = pol.bounds
            if u1 - u0 > 200 or o1 - o0 > 200:
                raise ValueError("Taket er for stort til sperrer (høyst 200 m)")
            # sløyfer over sperrene (samme rytme), nederst i sjiktet
            xs = [u0 + 0.024]
            k = 1
            while u0 + k * scc < u1 - 0.048:
                xs.append(u0 + k * scc)
                k += 1
            xs.append(u1 - 0.024)
            for x in xs:
                L = pol.intersection(LineString([(x, o0 - 1), (x, o1 + 1)]))
                for s_ in getattr(L, "geoms", [L]):
                    if s_.geom_type == "LineString" and s_.length > 0.2:
                        ya, yb = sorted((s_.coords[0][1], s_.coords[-1][1]))
                        c = Q0 + u * x + opp * ((ya + yb) / 2) - n_ * (dybde + tyk)
                        yy = -u if float(np.cross(opp, -u) @ n_) > 0 else u
                        deler.append(("Sløyfe", c, opp, yy, yb - ya, SLOYFE[1], ts, yb - ya))
            # lekter på tvers, c/c fra takfoten (første 50 mm opp)
            o = o0 + 0.05
            rad = 0
            while o < o1 - 0.02:
                L = pol.intersection(LineString([(u0 - 1, o), (u1 + 1, o)]))
                for s_ in getattr(L, "geoms", [L]):
                    if s_.geom_type == "LineString" and s_.length > 0.2:
                        xa, xb = sorted((s_.coords[0][0], s_.coords[-1][0]))
                        # lange lekter skjøtes over en sløyfe/sperre (høyst 5,7 m per stykke), forskjøvet annenhver rad
                        from stenderverk import skjotepunkter
                        gr_ = skjotepunkter(xa, xb, xs, forsk=scc if rad % 2 else 0.0)
                        biter = list(zip(gr_, gr_[1:]))
                        for xa2, xb2 in biter:
                            c = Q0 + u * ((xa2 + xb2) / 2) + opp * o - n_ * (dybde + tl)
                            deler.append(("Lekt", c, xx, opp, xb2 - xa2, LEKT[1], tl, xb2 - xa2))
                o += cc
                rad += 1
        if not deler:
            raise ValueError("Fant ingen takflater")
        beh = self._beholder(tak)
        asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Sløyfer og lekter")
        try:
            asm.PredefinedType = "USERDEFINED"
            asm.ObjectType = "Lekter"
        except Exception:
            pass
        API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
        if beh:
            API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
        barn, lm, nl, ns = [], 0.0, 0, 0
        for navn, c, x, y, lx, ly, lz, lengde in deler:
            el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
            try:
                el.PredefinedType = "PURLIN" if navn == "Lekt" else "MEMBER"
            except Exception:
                pass
            API("geometry.assign_representation", self.f, product=el,
                representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [self._boks_item(c, x, y, lx, ly, lz)]))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            self._sett_materiale(el, "Lekter, impregnert", "wood", (0.72, 0.66, 0.48))
            dim = f"{round(lz * 1000)}×{round(ly * 1000)}"
            self._qto_lengde(el, round(lengde, 4))
            self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {dim}"})
            self._pset(el, "ViddeArch_Kapp", {"Dimensjon": dim})
            barn.append(el)
            lm += lengde
            nl += navn == "Lekt"
            ns += navn == "Sløyfe"
        API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
        self._pset(asm, PSET_L, {"Tak": tak.GlobalId, "Cc": cc, "Lekter": nl, "Sloyfer": ns, "Lopemeter": round(lm, 2)})
        return berort | {asm.GlobalId, tak.GlobalId} | {e.GlobalId for e in barn}, {"lekter": nl, "sloyfer": ns, "lopemeter": round(lm, 2)}

    def lekter(self, tak_id, cc=None):
        """Sløyfer langs sperrene og lekter på tvers (c/c etter taktekkingen, f.eks. 350 for takstein)."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        if cc is not None and not (0.1 <= float(cc) <= 1.0):
            raise ValueError("Lektene må stå mellom 100 og 1000 mm fra hverandre")

        def fn():
            b, res = self._bygg_lekter(tak, cc)
            return res, b
        return self.kjor(fn)

    def fjern_lekter(self, tak_id):
        tak = self.f.by_guid(tak_id)

        def fn():
            b = set()
            for a in self._samlinger_for(PSET_L, "Tak", tak.GlobalId):
                b |= self._fjern_samling(a)
            if not b:
                raise ValueError("Taket har ikke lekter")
            self._pset(tak, PSET_L, {"Av": True})
            return {"fjernet": len(b)}, b | {tak.GlobalId}
        return self.kjor(fn)

    def oppdater_sperrer(self, berort):
        """Sperrene fjernes med taket, og bygges på nytt når et takvindu eller en pipe i taket endres."""
        ut = set()
        if not berort:
            return ut
        # nye tak med sperresjikt får sperrer automatisk (når det er slått på), ikke tak der sperrene er fjernet
        if self.rammeverk_innstillinger()["auto"]:
            for g in list(berort):
                try:
                    tak = self.f.by_guid(g)
                except RuntimeError:
                    continue
                if tak.is_a("IfcRoof") and not self._sperrer_for(g) and (uel.get_pset(tak, PSET) or {}).get("Av") is not True and self._sperresjikt(tak) is not None:
                    try:
                        b, _r = self._bygg_sperrer(tak)
                        ut |= b
                    except Exception:
                        pass
                har_l = any((uel.get_pset(x, PSET_L) or {}).get("Tak") == g for x in self.f.by_type("IfcElementAssembly"))
                if tak.is_a("IfcRoof") and not har_l and (uel.get_pset(tak, PSET_L) or {}).get("Av") is not True and self._lektesjikt(tak) is not None:
                    try:
                        b, _r = self._bygg_lekter(tak, self._lekteavstand(tak))
                        ut |= b
                    except Exception:
                        pass
        for a in list(self.f.by_type("IfcElementAssembly")):
            for ps, bygg in ((PSET, self._bygg_sperrer), (PSET_L, self._bygg_lekter), (PSET_T, getattr(self, "_bygg_takstoler", None))):
                if bygg is None:
                    continue
                g = (uel.get_pset(a, ps) or {}).get("Tak")
                if not g:
                    continue
                try:
                    tak = self.f.by_guid(g)
                except RuntimeError:
                    ut |= self._fjern_samling(a)
                    break
                if g in berort and a.GlobalId not in berort:
                    try:
                        b, _r = bygg(tak, (uel.get_pset(a, ps) or {}).get("Cc"))
                        ut |= b
                    except Exception:
                        pass
                break
        return ut


PSET_T = "ViddeArch_Takstoler"
GURT = 0.148   # over- og undergurt 48×148
DIAG = 0.098   # diagonaler 48×98


class Takstoler:
    """W-takstoler (fagverk) på saltak og N-takstoler på pulttak: overgurt langs begge takflatene, undergurt mellom vegglinjene og fire
    diagonaler i W. Veiledende geometri – takstolene dimensjoneres av leverandøren."""

    def _takstoler_for(self, g):
        return self._samlinger_for(PSET_T, "Tak", g)

    def takstol_data(self, tak):
        a = self._takstoler_for(tak.GlobalId)
        if not a:
            return None
        d = uel.get_pset(a[0], PSET_T) or {}
        return {"cc": float(d.get("Cc") or 1.2), "takstoler": d.get("Takstoler"), "gavlstigetrinn": d.get("Gavlstigetrinn") or 0, "lopemeter": d.get("Lopemeter")}

    def _bygg_takstoler(self, tak, cc=None):
        berort = set()
        for a in self._takstoler_for(tak.GlobalId):
            berort |= self._fjern_samling(a)
        cc = float(cc or 1.2)
        fl = [f_ for f_ in self._sperreflater(tak) if f_[1] is not None and not f_[4].is_empty]
        if len(fl) == 1:
            return self._bygg_pulttakstoler(tak, fl[0], cc, berort)
        if len(fl) != 2 or not np.allclose(fl[0][2], -fl[1][2], atol=1e-3):
            raise ValueError("Takstoler kan bare legges i saltak eller pulttak (én eller to takflater)")
        td = self.tak_data(tak) if hasattr(self, "tak_data") else None
        ut_ = float(td["utstikk"]) if td else 0.5
        sj = self._sperresjikt(tak)
        dybde = sj[1] if sj else 0.05
        u = fl[0][2] / np.linalg.norm(fl[0][2])  # langs mønet
        s_ = np.cross([0.0, 0.0, 1.0], u)          # vannrett på tvers av mønet
        s_ = s_ / np.linalg.norm(s_)
        # takflatene i (s, z): z = (d - n·(s*s_ + t*u)) / nz, uavhengig av t fordi n står vinkelrett på u
        plan = []
        for nn, opp, uu, Q0, pol in fl:
            d = float(nn @ Q0)
            plan.append((nn, d))
        # utstrekning langs og på tvers av mønet fra takets omriss
        mf = self._mesh(tak)
        V = mf[0]
        ss, tt = V @ s_, V @ u
        s0, s1 = float(ss.min()), float(ss.max())
        t0, t1 = float(tt.min()), float(tt.max())
        sv0, sv1 = s0 + ut_, s1 - ut_         # vegglinjene
        tv0, tv1 = t0 + ut_, t1 - ut_         # gavlveggene
        if sv1 - sv0 < 1.0 or tv1 - tv0 < 0.3 or max(s1 - s0, t1 - t0) > 200:
            raise ValueError("Taket er for lite eller for stort til takstoler")

        def ztop(s, t, nn, d):
            p = s * s_ + t * u
            return (d - nn[0] * p[0] - nn[1] * p[1]) / nn[2]

        def plan_for(s):
            # flaten som ligger lavest ved s (taket er laveste av de to flatene i saltak)
            return min(plan, key=lambda pd: ztop(s, 0.0, *pd))
        D = dybde + GURT / 2  # senterlinjen i overgurten
        def zg(s):
            nn, d = plan_for(s)
            return ztop(s, 0.0, nn, d) - D / max(nn[2], 0.2)
        # mønet: der flatene er like høye
        a_, b_ = sv0, sv1
        for _ in range(60):
            m_ = (a_ + b_) / 2
            (n1, d1), (n2, d2) = plan
            f1 = ztop(a_, 0, n1, d1) - ztop(a_, 0, n2, d2)
            fm = ztop(m_, 0, n1, d1) - ztop(m_, 0, n2, d2)
            if f1 * fm <= 0:
                b_ = m_
            else:
                a_ = m_
        sr = (a_ + b_) / 2
        zb = min(zg(sv0), zg(sv1)) - GURT / 2  # undergurten under hælen
        span = sv1 - sv0
        pos = [tv0 + 0.024]
        k = 1
        while tv0 + k * cc < tv1 - 0.048:
            pos.append(tv0 + k * cc)
            k += 1
        pos.append(tv1 - 0.024)
        deler = []

        def stav(navn, s_a, z_a, s_b, z_b, h, t):
            A = s_a * s_ + t * u + np.array([0.0, 0.0, z_a])
            B = s_b * s_ + t * u + np.array([0.0, 0.0, z_b])
            e = B - A
            L = float(np.linalg.norm(e))
            if L < 0.1:
                return
            ex = e / L
            zz = np.cross(ex, u)
            if zz[2] < 0:
                zz = -zz
            yy = u if float(np.cross(ex, u) @ zz) > 0 else -u
            deler.append((navn, (A + B) / 2 - zz * (h / 2), ex, yy, L, 0.048, h, L))
        for t in pos:
            # overgurt fra takfoten til mønet på begge sider
            # overgurten kappes loddrett ved takfoten: trekk inn så hjørnet ikke stikker ut av takkanten
            ds0 = (GURT / 2) * abs((zg(s0 + 0.01) - zg(s0)) / 0.01)
            ds1 = (GURT / 2) * abs((zg(s1) - zg(s1 - 0.01)) / 0.01)
            stav("Overgurt", s0 + ds0, zg(s0 + ds0), sr, zg(sr), GURT, t)
            stav("Overgurt", sr, zg(sr), s1 - ds1, zg(s1 - ds1), GURT, t)
            stav("Undergurt", sv0, zb, sv1, zb, GURT, t)
            b1, b2 = sv0 + span / 3, sv0 + 2 * span / 3
            q1, q2 = sv0 + (sr - sv0) / 2, sr + (sv1 - sr) / 2
            for sb, st in ((b1, q1), (b1, sr), (b2, sr), (b2, q2)):
                stav("Diagonal", sb, zb + GURT / 2, st, zg(st) - GURT / 2, DIAG, t)
        # gavlstiger: takutstikket forbi gavlveggene bæres av et ytterbord langs takkanten og trinn c/c 600 inn til
        # den ytterste takstolen (som en stige liggende i takflaten)
        ntrinn = 0
        if ut_ >= 0.15:
            ds0 = (GURT / 2) * abs((zg(s0 + 0.01) - zg(s0)) / 0.01)
            ds1 = (GURT / 2) * abs((zg(s1) - zg(s1 - 0.01)) / 0.01)
            for t_ut, t_inn in ((t0 + 0.024, pos[0]), (t1 - 0.024, pos[-1])):
                stav("Gavlstige", s0 + ds0, zg(s0 + ds0), sr, zg(sr), GURT, t_ut)
                stav("Gavlstige", sr, zg(sr), s1 - ds1, zg(s1 - ds1), GURT, t_ut)
                ta, tb = sorted((t_ut, t_inn))
                L = (tb - ta) - 0.048
                if L < 0.08:
                    continue
                sx = s0 + ds0 + 0.3
                while sx < s1 - ds1 - 0.2:
                    if abs(sx - sr) > 0.15:
                        nn, _d = plan_for(sx)
                        zz = np.asarray(nn, float) / np.linalg.norm(nn)
                        P = sx * s_ + ((ta + tb) / 2) * u + np.array([0.0, 0.0, zg(sx)])
                        yy = np.cross(zz, u)
                        deler.append(("Gavlstigetrinn", P + zz * (GURT / 2 - 0.098), u, yy, L, 0.048, 0.098, L))
                        ntrinn += 1
                    sx += 0.6
        beh = self._beholder(tak)
        asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Takstoler")
        asm.PredefinedType = "TRUSS"
        API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
        if beh:
            API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
        barn, lm = [], 0.0
        for navn, c, x, y, lx, ly, lz, lengde in deler:
            el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
            el.PredefinedType = "CHORD" if "gurt" in navn else ("MEMBER" if navn.startswith("Gavlstige") else "BRACE")
            API("geometry.assign_representation", self.f, product=el,
                representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [self._boks_item(c, x, y, lx, ly, lz)]))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            self._sett_materiale(el, "Konstruksjonsvirke C24", "wood", (0.86, 0.72, 0.52))
            self._qto_lengde(el, round(lengde, 4))
            dim = f"48×{round(lz * 1000)}"
            self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {dim}"})
            self._pset(el, "ViddeArch_Kapp", {"Dimensjon": dim})
            barn.append(el)
            lm += lengde
        API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
        self._pset(asm, PSET_T, {"Tak": tak.GlobalId, "Cc": cc, "Takstoler": len(pos), "Gavlstigetrinn": ntrinn, "Lopemeter": round(lm, 2)})
        return berort | {asm.GlobalId, tak.GlobalId} | {e.GlobalId for e in barn}, {"takstoler": len(pos), "gavlstigetrinn": ntrinn, "lopemeter": round(lm, 2)}

    def _bygg_pulttakstoler(self, tak, flate, cc, berort):
        """N-takstoler (enkeltfall) på pulttak: overgurt langs takflaten, undergurt mellom vegglinjene, stender i den høye
        enden og vertikaler/diagonaler i tredjedelene."""
        nn, _opp, _uu, Q0, _pol = flate
        nn = np.asarray(nn, float)
        nh = np.array([nn[0], nn[1], 0.0])
        if np.linalg.norm(nh) < 1e-6 or nn[2] <= 0:
            raise ValueError("Takflaten er flat – takstoler trenger fall")
        s_ = nh / np.linalg.norm(nh)            # vannrett, nedover takflaten
        u = np.cross([0.0, 0.0, 1.0], s_)
        d = float(nn @ np.asarray(Q0, float))
        td = self.tak_data(tak) if hasattr(self, "tak_data") else None
        ut_ = float(td["utstikk"]) if td else 0.5
        sj = self._sperresjikt(tak)
        dybde = sj[1] if sj else 0.05
        V = self._mesh(tak)[0]
        ss, tt = V @ s_, V @ u
        s0, s1 = float(ss.min()), float(ss.max())
        t0, t1 = float(tt.min()), float(tt.max())
        sv0, sv1 = s0 + ut_, s1 - ut_
        tv0, tv1 = t0 + ut_, t1 - ut_
        if sv1 - sv0 < 1.0 or tv1 - tv0 < 0.3 or max(s1 - s0, t1 - t0) > 200:
            raise ValueError("Taket er for lite eller for stort til takstoler")
        D = dybde + GURT / 2

        def zg(sv):
            p = sv * s_
            return (d - nn[0] * p[0] - nn[1] * p[1]) / nn[2] - D / max(nn[2], 0.2)
        # s øker nedover: høy ende ved sv0, lav ende ved sv1
        zb = zg(sv1) - GURT / 2
        pos = [tv0 + 0.024]
        k = 1
        while tv0 + k * cc < tv1 - 0.048:
            pos.append(tv0 + k * cc)
            k += 1
        pos.append(tv1 - 0.024)
        deler = []

        def stav(navn, s_a, z_a, s_b, z_b, h, t):
            A = s_a * s_ + t * u + np.array([0.0, 0.0, z_a])
            B = s_b * s_ + t * u + np.array([0.0, 0.0, z_b])
            e = B - A
            L = float(np.linalg.norm(e))
            if L < 0.1:
                return
            ex = e / L
            zz = np.cross(ex, u)
            if zz[2] < 0 or (abs(zz[2]) < 1e-9 and zz @ s_ < 0):
                zz = -zz
            yy = u if float(np.cross(ex, u) @ zz) > 0 else -u
            deler.append((navn, (A + B) / 2 - zz * (h / 2), ex, yy, L, 0.048, h, L))
        span = sv1 - sv0
        for t in pos:
            ds = (GURT / 2) * abs((zg(s0 + 0.01) - zg(s0)) / 0.01)
            stav("Overgurt", s0 + ds, zg(s0 + ds), s1 - ds, zg(s1 - ds), GURT, t)
            stav("Undergurt", sv0, zb, sv1, zb, GURT, t)
            # stender i den høye enden, og vertikaler i tredjedelene
            for sx, navn in ((sv0 + 0.024, "Stender"), (sv0 + span / 3, "Vertikal"), (sv0 + 2 * span / 3, "Vertikal")):
                ztopp_ = zg(sx) - GURT / 2
                if ztopp_ - zb - GURT / 2 > 0.15:
                    stav(navn, sx, zb + GURT / 2, sx, ztopp_, DIAG, t)
            # diagonaler: fra foten av hver vertikal opp til neste vertikal (mot den høye enden)
            noder = [sv0 + 0.024, sv0 + span / 3, sv0 + 2 * span / 3, sv1]
            for a_, b_ in zip(noder[1:], noder[:-1]):
                if zg(b_) - GURT / 2 - (zb + GURT / 2) > 0.15:
                    stav("Diagonal", a_, zb + GURT / 2, b_, zg(b_) - GURT / 2, DIAG, t)
        # gavlstiger i sidene av pulttaket (som i saltak): ytterbord langs takkanten og trinn c/c 600 inn til ytterste takstol
        ntrinn = 0
        if ut_ >= 0.15:
            ds = (GURT / 2) * abs((zg(s0 + 0.01) - zg(s0)) / 0.01)
            zz = nn / np.linalg.norm(nn)
            for t_ut, t_inn in ((t0 + 0.024, pos[0]), (t1 - 0.024, pos[-1])):
                stav("Gavlstige", s0 + ds, zg(s0 + ds), s1 - ds, zg(s1 - ds), GURT, t_ut)
                ta, tb = sorted((t_ut, t_inn))
                L = (tb - ta) - 0.048
                if L < 0.08:
                    continue
                sx = s0 + ds + 0.3
                while sx < s1 - ds - 0.2:
                    P = sx * s_ + ((ta + tb) / 2) * u + np.array([0.0, 0.0, zg(sx)])
                    deler.append(("Gavlstigetrinn", P + zz * (GURT / 2 - 0.098), u, np.cross(zz, u), L, 0.048, 0.098, L))
                    ntrinn += 1
                    sx += 0.6
        beh = self._beholder(tak)
        asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Takstoler")
        asm.PredefinedType = "TRUSS"
        API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
        if beh:
            API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
        barn, lm = [], 0.0
        for navn, c, x, y, lx, ly, lz, lengde in deler:
            el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
            el.PredefinedType = "CHORD" if "gurt" in navn else ("POST" if navn in ("Stender", "Vertikal") else ("MEMBER" if navn.startswith("Gavlstige") else "BRACE"))
            API("geometry.assign_representation", self.f, product=el,
                representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [self._boks_item(c, x, y, lx, ly, lz)]))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            self._sett_materiale(el, "Konstruksjonsvirke C24", "wood", (0.86, 0.72, 0.52))
            self._qto_lengde(el, round(lengde, 4))
            dim = f"48×{round(lz * 1000)}"
            self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {dim}"})
            self._pset(el, "ViddeArch_Kapp", {"Dimensjon": dim})
            barn.append(el)
            lm += lengde
        API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
        self._pset(asm, PSET_T, {"Tak": tak.GlobalId, "Cc": cc, "Takstoler": len(pos), "Gavlstigetrinn": ntrinn, "Lopemeter": round(lm, 2)})
        return berort | {asm.GlobalId, tak.GlobalId} | {e.GlobalId for e in barn}, {"takstoler": len(pos), "gavlstigetrinn": ntrinn, "lopemeter": round(lm, 2)}

    def takstoler(self, tak_id, cc=None):
        """W-takstoler i stedet for sperrer (sperrene i taket fjernes)."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        if cc is not None and not (0.3 <= float(cc) <= 2.4):
            raise ValueError("Takstolene må stå mellom 300 og 2400 mm fra hverandre")

        def fn():
            b = set()
            for a in self._sperrer_for(tak.GlobalId):
                b |= self._fjern_samling(a)
            self._pset(tak, PSET, {"Av": True})
            b2, res = self._bygg_takstoler(tak, cc)
            return res, b | b2
        return self.kjor(fn)

    def fjern_takstoler(self, tak_id):
        tak = self.f.by_guid(tak_id)

        def fn():
            b = set()
            for a in self._takstoler_for(tak.GlobalId):
                b |= self._fjern_samling(a)
            if not b:
                raise ValueError("Taket har ikke takstoler")
            return {"fjernet": len(b)}, b | {tak.GlobalId}
        return self.kjor(fn)
