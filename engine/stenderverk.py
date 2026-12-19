# ViddeArch – stenderverk i vegger: bunnsvill, toppsviller, stendere c/c, og rundt dører og vinduer
# karmstendere, dobbeltstendere, overligger, losholt og kortstendere. Dimensjonene hentes fra sjiktet med
# rammeverk i veggtypen (f.eks. «Bindingsverk C24 48×198 c/c 600»). Hver del blir et eget IfcMember i et
# IfcElementAssembly, så de kommer med i IFC, mengder og kappliste.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
GYLDIG = ("BRACE", "CHORD", "COLLAR", "MEMBER", "MULLION", "PLATE", "POST", "PURLIN", "RAFTER", "STRINGER", "STRUT", "STUD")  # IfcMemberTypeEnum i IFC4
PSET = "ViddeArch_Stenderverk"
# overliggerhøyde etter lysåpning (m): veiledende verdier for småhus i tre med vanlig taklast – kontroller med statiker
OVERLIGGERE = [(1.0, 0.148), (1.5, 0.198), (2.0, 0.223), (2.6, 0.248)]


def overligger_hoyde(lys):
    """Veiledende høyde på overliggeren for en åpning med lysåpning `lys`. Over 2,6 m: limtre, ca. lys/10 i 45 mm-sprang."""
    for maks, h in OVERLIGGERE:
        if lys <= maks + 1e-9:
            return h
    return max(0.27, math.ceil(lys / 10 / 0.045) * 0.045)
MAKS_L, MAKS_H = 200.0, 30.0  # grenser så ekstreme vegger ikke gir hundretusenvis av stendere
KLARING = 0.01
SPIKERSLAG = 0.098  # høyde på kubbing for innfesting (48×98 liggende mellom stenderne)  # råhullet er 10 mm større enn karmen på hver side og over (til kiler og fuging)



def skjotepunkter(a, b, kand, maks=5.7, forsk=0.0, minst=1.0):
    """Skjøter for en del fra a til b som er lengre enn maks: punkter blant kand (stender- eller sløyfesentre), så
    hver bit er høyst maks og bitene blir omtrent like lange (ingen korte stumper). forsk flytter alle skjøtene
    (forskjøvne skjøter mellom rader). Gir [a, s1, s2, …, b]."""
    import math as _m
    if b - a <= maks:
        return [a, b]
    n = int(_m.ceil((b - a) / maks))
    gr, x = [a], a
    for i in range(1, n):
        mal = a + (b - a) * i / n - forsk
        rest_n = n - i
        ok = [q for q in kand if x + minst <= q <= x + maks and b - q <= maks * rest_n + 1e-6]
        if not ok:
            ok = [q for q in kand if x + minst <= q <= x + maks]
        if not ok:
            break
        x = min(ok, key=lambda q: abs(q - mal))
        gr.append(x)
    if b - gr[-1] > maks + 1e-6:
        # fant ikke nok punkter: fyll på grådig
        while b - gr[-1] > maks:
            ok = [q for q in kand if gr[-1] + minst <= q <= gr[-1] + maks]
            if not ok:
                break
            gr.append(ok[-1])
    gr.append(b)
    return gr

class Stenderverk:
    def _akse_c(self, w):
        """Veggaksen, husket mens stenderverket oppdateres (mange vegger slås opp mange ganger)."""
        c = getattr(self, "_aksecache", None)
        if c is None:
            return self._vegg_akse(w)
        k = w.id()
        if k not in c:
            c[k] = self._vegg_akse(w)
        return c[k]

    def _mesh_c(self, el):
        c = getattr(self, "_meshcache", None)
        if c is None:
            return self._mesh(el)
        k = el.id()
        if k not in c:
            c[k] = self._mesh(el)
        return c[k]

    def _qto_lengde(self, el, lengde):
        """Lengden som ekte IFC-mengde (IfcElementQuantity), så kalkyle og mengdelister leser den."""
        q = API("pset.add_qto", self.f, product=el, name="Qto_MemberBaseQuantities")
        API("pset.edit_qto", self.f, qto=q, properties={"Length": self.tilp(float(lengde))})

    def klaring(self, el=None):
        """Klaring mellom karm og råhull (m): side, topp og bunn (bunn bare for vinduer). Egen verdi på døren/vinduet,
        ellers prosjektets standard, ellers 10 mm."""
        p = self.f.by_type("IfcProject")[0]
        d = dict(uel.get_pset(p, "ViddeArch_Klaring") or {})
        if el is not None:
            d.update({k: v for k, v in (uel.get_pset(el, "ViddeArch_Klaring") or {}).items() if k in ("Side", "Topp", "Bunn") and v is not None})
        return {"side": float(d.get("Side", KLARING)), "topp": float(d.get("Topp", KLARING)), "bunn": float(d.get("Bunn", KLARING)),
                "egen": bool(el is not None and uel.get_pset(el, "ViddeArch_Klaring"))}

    def sett_klaring(self, ids=None, side=None, topp=None, bunn=None, fjern=False):
        """Setter klaringen for dørene/vinduene (ids) eller prosjektets standard (ids=None), og bygger stenderverket på nytt."""
        for v in (side, topp, bunn):
            if v is not None and not (0.0 <= float(v) <= 0.1):
                raise ValueError("Klaringen må være mellom 0 og 100 mm")
        verdi = {k: float(v) for k, v in (("Side", side), ("Topp", topp), ("Bunn", bunn)) if v is not None}

        def fn():
            berort = set()
            if ids:
                els = [self.f.by_guid(g) for g in ids]
                for el in els:
                    if fjern:
                        ps = (uel.get_psets(el) or {}).get("ViddeArch_Klaring")
                        if ps:
                            API("pset.remove_pset", self.f, product=el, pset=self.f.by_id(ps["id"]))
                    else:
                        self._pset(el, "ViddeArch_Klaring", verdi)
                vegger = set()
                for el in els:
                    for fv in getattr(el, "FillsVoids", []) or []:
                        for vv in getattr(fv.RelatingOpeningElement, "VoidsElements", []) or []:
                            vegger.add(vv.RelatingBuildingElement)
            else:
                self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Klaring", verdi)
                vegger = {w for w in self.f.by_type("IfcWall") if self._stenderverk_for(w)}
            for w in vegger:
                if self._stenderverk_for(w):
                    try:
                        berort |= self._bygg_stenderverk(w, (self.stenderverk_data(w) or {}).get("cc"))
                    except ValueError:
                        pass
            return {"klaring": self.klaring(self.f.by_guid(ids[0]) if ids else None)}, berort
        return self.kjor(fn)[0]

    def _topprofil(self, w, O, X, L, H):
        """Veggens overkant langs aksen, fra 3D-formen (følger taket når veggen er tilpasset et skrått tak).
        Gir (topp(x), knekkpunkter); None hvis toppen er vannrett i høyden H."""
        from shapely.geometry import Polygon, LineString
        from shapely.ops import unary_union
        mf = self._mesh_c(w)
        if mf is None:
            return None
        V, F = mf
        xs = (V - O) @ X
        zs = V[:, 2] - O[2]
        pol = []
        for f in F:
            p = [(float(xs[i]), float(zs[i])) for i in f]
            if abs((p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])) > 1e-8:
                pol.append(Polygon(p).buffer(1e-5))
        if not pol:
            return None
        U = unary_union(pol)

        ux0, _uz0, ux1, _uz1 = U.bounds

        def topp(x):
            # innenfor veggens virkelige form (veggen kan være kortere enn aksen der den møter en annen vegg i hjørnet)
            x = min(max(x, max(1e-4, ux0 + 1e-4)), min(L, ux1) - 1e-4)
            S = U.intersection(LineString([(x, -1.0), (x, H + 50.0)]))
            z = [c[1] for g in getattr(S, "geoms", [S]) for c in getattr(g, "coords", [])]
            return max(z) if z else H
        kn = sorted({round(min(max(float(x), 0.0), L), 4) for g in getattr(U, "geoms", [U]) for x, _z in g.exterior.coords} | {0.0, L})
        if all(abs(topp(x) - H) < 0.005 for x in kn):
            return None
        return topp, kn


    def _sjiktliste(self, w):
        """Sjiktene fra utsiden: [(materiale, y0, y1, ramme, tykkelse)] i veggens y-retning (meter)."""
        for rel in getattr(w, "HasAssociations", []) or []:
            if rel.is_a("IfcRelAssociatesMaterial") and rel.RelatingMaterial.is_a("IfcMaterialLayerSetUsage"):
                u = rel.RelatingMaterial
                off = self.tilm(u.OffsetFromReferenceLine or 0)
                sign = 1.0 if (u.DirectionSense or "POSITIVE") == "POSITIVE" else -1.0
                acc, ut = 0.0, []
                for ly in u.ForLayerSet.MaterialLayers:
                    t = self.tilm(ly.LayerThickness or 0)
                    r = self._mat_data(ly.Material).get("ramme") if ly.Material is not None else None
                    a, b = off + sign * acc, off + sign * (acc + t)
                    ut.append((ly.Material, min(a, b), max(a, b), r, t))
                    acc += t
                return ut
        return []

    def _rammesjikt_alle(self, w):
        """Alle stendersjikt i veggen (doble stendere i lydvegger o.l.): [(ramme, y0, y1)] fra utsiden."""
        def lekt(mat):
            n = ((mat.Name if mat else "") or "").lower()
            return "installasjon" in n or "lekt" in n
        return [(r, y0, y1) for mat, y0, y1, r, t in self._sjiktliste(w)
                if r and r.get("b") and r.get("h") and not r.get("rutenett") and t >= 0.045 and not lekt(mat)]

    def _rammesjikt(self, w):
        """(ramme, y0, y1): stendersjiktet (det tykkeste sjiktet med rammeverk) og dets plass på tvers av veggen."""
        best = None
        for mat, y0, y1, r, t in self._sjiktliste(w):
            if r and r.get("b") and r.get("h") and not r.get("rutenett") and t >= 0.045 and (best is None or t > best[2] - best[1]):
                best = (r, y0, y1)
        return best

    def _lektesjikt_vegg(self, w):
        """Lektesjiktene i veggen: ('ute', y0, y1) for luftespalten utenfor stenderne og ('inne', y0, y1) for installasjonssjiktet."""
        sj = self._sjiktliste(w)
        rs = self._rammesjikt(w)
        if not sj or rs is None:
            return []
        i_st = next(i for i, x in enumerate(sj) if abs(x[1] - rs[1]) < 1e-6 and abs(x[2] - rs[2]) < 1e-6)
        ut = []
        for i, (mat, y0, y1, r, t) in enumerate(sj):
            navn = ((mat.Name if mat else "") or "").lower()
            luft = "luft" in navn or "lekt" in navn or (mat is not None and (getattr(mat, "Category", "") or "") == "air")
            if i < i_st and t >= 0.019 and luft:
                ut.append(("ute", y0, y1, t))
            elif i > i_st and t >= 0.03 and (r or "installasjon" in navn or "lekt" in navn) and (
                    "installasjon" in navn or "lekt" in navn or not (r and r.get("b") and r.get("h") and not r.get("rutenett") and t >= 0.045)):
                ut.append(("inne", y0, y1, t))
        # bare det ytterste luftesjiktet og det innerste installasjonssjiktet
        ute = [x for x in ut if x[0] == "ute"][-1:]
        inne = [x for x in ut if x[0] == "inne"][:1]
        return ute + inne

    def _samlinger_for(self, pset, felt, guid):
        """Samlingene (stenderverk, bjelkelag, sperrer …) som hører til en del, via en indeks som bygges på nytt
        når samlingene i fila endres – ellers går hvert oppslag gjennom alle samlinger i prosjektet."""
        alle = self.f.by_type("IfcElementAssembly")
        nokkel = (id(self.f), len(alle), alle[-1].id() if alle else 0, alle[0].id() if alle else 0)
        cache = getattr(self, "_samlingsindeks", None)
        if cache is None or cache.get("_nokkel") != nokkel:
            cache = {"_nokkel": nokkel}
            self._samlingsindeks = cache
        k = (pset, felt)
        if k not in cache:
            d = {}
            for a in alle:
                g = (uel.get_pset(a, pset) or {}).get(felt)
                if g:
                    d.setdefault(g, []).append(a)
            cache[k] = d
        return [a for a in cache[k].get(guid, []) if a.id()]

    def _stenderverk_for(self, w):
        return self._samlinger_for(PSET, "Vegg", w.GlobalId)

    def _fjern_stenderverk(self, w):
        b = set()
        for a in self._stenderverk_for(w):
            for rel in getattr(a, "IsDecomposedBy", []) or []:
                for d in list(rel.RelatedObjects):
                    b.add(d.GlobalId)
                    API("root.remove_product", self.f, product=d)
            b.add(a.GlobalId)
            API("root.remove_product", self.f, product=a)
        return b

    def stenderverk_data(self, w):
        d = uel.get_pset(w, PSET) or {}
        if not d.get("Aktiv"):
            return None
        a = self._stenderverk_for(w)
        q = dict(uel.get_pset(a[0], PSET) or {}) if a else {}
        if len(a) > 1:  # doble stendere: summen av radene
            alle_ = [uel.get_pset(x, PSET) or {} for x in a]
            q["Stendere"] = sum(int(x.get("Stendere") or 0) for x in alle_)
            q["Lopemeter"] = round(sum(float(x.get("Lopemeter") or 0) for x in alle_), 2)
            q["Deler"] = sum(int(x.get("Deler") or 0) for x in alle_)
            q["Dimensjon"] = f"2 × {q.get('Dimensjon')}" if len({x.get('Dimensjon') for x in alle_}) == 1 else " + ".join(str(x.get("Dimensjon")) for x in alle_)
        return {"cc": float(d.get("Cc") or 0.6), "stendere": q.get("Stendere"), "lopemeter": q.get("Lopemeter"),
                "dimensjon": q.get("Dimensjon"), "deler": q.get("Deler"), "maksElement": self._maks_element(),
                "skjoter": [float(x) for x in str(q.get("Skjoter") or "").split(";") if x],
                "elementnr": (self.elementnummer().get(w.GlobalId) if hasattr(self, "elementnummer") and not getattr(self, "_uten_nr", False) else None),
                "egetNr": bool(d.get("Elementnr"))}

    def _stender_signatur(self, w):
        """Det stenderverket avhenger av: plassering, lengde, høyde, sjiktet og åpningene. Endres den, bygges det på nytt."""
        bue = uel.get_pset(w, "ViddeArch_Bue") or {}
        if bue.get("Senter"):
            try:
                rs = self._rammesjikt(w)
                aap_ = []
                for el_, _a, _c in self._aapninger_i_vegg(w):
                    try:
                        _v, mi_, bb_, h_, br_ = self._aapning_data(el_)
                        aap_.append((round(mi_, 3), round(bb_, 3), round(h_, 3), round(br_, 3)))
                    except Exception:
                        pass
                return repr(("bue", (uel.get_pset(w, "ViddeArch_Kledning") or {}).get("Type"), sorted(aap_), sorted((k, str(v)) for k, v in bue.items() if k != "id"), round(float(self._vegg_hoyde(w)), 4),
                             (rs[0].get("b"), rs[0].get("h"), rs[0].get("cc"), round(rs[1], 4), round(rs[2], 4)) if rs else None,
                             np.round(upl.get_local_placement(w.ObjectPlacement)[:3, :], 4).tolist()))
            except Exception:
                return ""
        try:
            m = upl.get_local_placement(w.ObjectPlacement)
            ak = self._akse_c(w)
            rs = self._rammesjikt(w)
            aap = []
            for el, a0, a1 in self._aapninger_i_vegg(w):
                try:
                    _v, _m, _b, h, br = self._aapning_data(el)
                    aap.append((round(a0, 3), round(a1, 3), round(br, 3), round(h, 3)))
                except Exception:
                    pass
            try:
                mf = self._mesh_c(w)
                zmax = round(float(mf[0][:, 2].max()), 3) if mf else None
                nv = len(mf[0]) if mf else 0
            except Exception:
                zmax, nv = None, 0
            try:
                nb = sorted((round(p0, 3), round(p1, 3)) for _z, p0, p1 in self._veggnaboer(w))
            except Exception:
                nb = []
            try:
                mm_ = upl.get_local_placement(w.ObjectPlacement)
                O_ = mm_[:3, 3] * self.skala
                X_ = mm_[:3, 0] / np.linalg.norm(mm_[:3, 0])
                Y_ = mm_[:3, 1] / np.linalg.norm(mm_[:3, 1])
                hm = [(tuple(round(z, 3) for z in h), round(a, 3), round(c, 3)) for h, a, c in self._veggmontert(w, O_, X_, Y_, float(ak[2]) if ak else 0.0)]
            except Exception:
                hm = []
            kl = (uel.get_pset(w, "ViddeArch_Kledning") or {}).get("Type")
            return repr((self._maks_element(), kl, hm, nb, zmax, nv, np.round(m[:3, :], 4).tolist(), round(float(ak[2]), 4) if ak else None, round(float(self._vegg_hoyde(w)), 4),
                         (rs[0].get("b"), rs[0].get("h"), rs[0].get("cc"), round(rs[1], 4), round(rs[2], 4)) if rs else None, sorted(aap)))
        except Exception:
            return ""

    def _lekter_flat(self, w, pos, aap, zt, ntopp, b, H, xa0, xb0):
        """Lektene i veggen i utbrettet x (fra veggstart) og z: [(navn, x0, x1, z0, z1, y-midt, tykkelse)]."""
        lekter_d = []
        kled = (uel.get_pset(w, "ViddeArch_Kledning") or {}).get("Type") or ""
        try:
            from paneltyper import PANELTYPER
            retning = (PANELTYPER.get(kled) or {}).get("retning", "liggende")
        except Exception:
            retning = "liggende"
        for side, ly0, ly1, lt in self._lektesjikt_vegg(w):
            lm_ = (ly0 + ly1) / 2
            staende = side == "ute" and retning != "staende"
            navn_l = "Lekt utvendig" if side == "ute" else "Installasjonslekt"
            if staende:
                for xm in pos:
                    zs = [(0.0, zt(xm) + ntopp * b)]
                    for a0, a1, br, tp, dor in aap:
                        if a0 - 0.024 < xm < a1 + 0.024:
                            nz = []
                            for z0_, z1_ in zs:
                                if br > z0_:
                                    nz.append((z0_, min(br, z1_)))
                                if tp < z1_:
                                    nz.append((max(tp, z0_), z1_))
                            zs = nz
                    for z0_, z1_ in zs:
                        if z1_ - z0_ > 0.1:
                            lekter_d.append((navn_l, xm - 0.024, xm + 0.024, z0_, z1_, lm_, lt))
                for a0, a1, br, tp, dor in aap:
                    for xm in (a0 - 0.024, a1 + 0.024):
                        lekter_d.append((navn_l, xm - 0.024, xm + 0.024, br, tp, lm_, lt))
            else:
                z = 0.05
                while z < H - 0.05:
                    xs_ = [(xa0, xb0)]
                    for a0, a1, br, tp, dor in aap:
                        if br - 0.024 < z < tp + 0.024:
                            nx = []
                            for x0_, x1_ in xs_:
                                if a0 > x0_:
                                    nx.append((x0_, min(a0, x1_)))
                                if a1 < x1_:
                                    nx.append((max(a1, x0_), x1_))
                            xs_ = nx
                    for x0_, x1_ in xs_:
                        if x1_ - x0_ > 0.1 and z < zt((x0_ + x1_) / 2) + ntopp * b - 0.03:
                            lekter_d.append((navn_l, x0_, x1_, z - 0.024, z + 0.024, lm_, lt))
                    z += 0.6
                for a0, a1, br, tp, dor in aap:
                    for zm in ([br - 0.024] if not dor else []) + [tp + 0.024]:
                        lekter_d.append((navn_l, a0, a1, zm - 0.024, zm + 0.024, lm_, lt))

        # liggende lekter lengre enn største handelslengde skjøtes over en stender, forskjøvet annenhver rad
        ut_, rad = [], 0
        for d_ in lekter_d:
            navn_l, x0_, x1_, z0_, z1_, lm_, lt = d_
            if x1_ - x0_ > 5.7 and (z1_ - z0_) < 0.1:
                gr = skjotepunkter(x0_, x1_, pos, forsk=0.6 if rad % 2 else 0.0)
                ut_ += [(navn_l, p_, q_, z0_, z1_, lm_, lt) for p_, q_ in zip(gr, gr[1:])]
                rad += 1
            else:
                ut_.append(d_)
        lekter_d = ut_
        return lekter_d

    def _baerende(self, w):
        """Bærende vegg? Ytterveggene og alle som ikke er merket LoadBearing = nei i Pset_WallCommon."""
        _bp = uel.get_psets(w) or {}
        _ty = uel.get_type(w)
        _tp = (uel.get_psets(_ty) or {}) if _ty else {}
        _wc = {**(_tp.get("Pset_WallCommon") or {}), **(_bp.get("Pset_WallCommon") or {})}
        return _wc.get("LoadBearing") is not False or bool(_wc.get("IsExternal"))

    def _bygg_stenderverk_bue(self, w, cc=None):
        """Stenderverk i en buet vegg: stendere radielt langs buen (c/c målt langs stendersenteret) og bunn- og toppsvill
        som korte rette stykker mellom stenderne (slik buede sviller lages på byggeplass)."""
        berort = self._fjern_stenderverk(w)
        rs = self._rammesjikt(w)
        if rs is None:
            raise ValueError("Veggtypen har ikke noe sjikt med stendere (velg en type med bindingsverk)")
        r, y0, y1 = rs
        b = float(r["b"])
        dy = y1 - y0
        cc = float(cc or r.get("cc") or 0.6)
        bue = uel.get_pset(w, "ViddeArch_Bue") or {}
        cx, cy = map(float, str(bue["Senter"]).split(","))
        R, a0, a1 = float(bue["Radius"]), float(bue["Fra"]), float(bue["Til"])
        ref = bue.get("Ref") or "ute"
        H = float(self._vegg_hoyde(w))
        ret = 1 if a1 > a0 else -1
        lag = [t for _m, _a, _b, _r, t in self._sjiktliste(w)]
        T = sum(lag) or 0.2
        off = {"ute": 0.0, "senter": -T / 2, "inne": -T}.get(ref, 0.0)
        r0 = R - ret * off
        rm = r0 - ret * (y0 + y1) / 2  # radius til stendersenteret
        if rm <= dy or H < 4 * b:
            raise ValueError("Veggen er for liten til stenderverk")
        bl = abs(a1 - a0) * rm
        if bl > MAKS_L or H > MAKS_H:
            raise ValueError("Veggen er for stor til stenderverk (høyst 200 m lang og 30 m høy)")
        m = upl.get_local_placement(w.ObjectPlacement)
        z00 = float(m[2, 3]) * self.skala
        ntopp = max(1, int(r.get("svill") or 2) - 1) if r.get("svill") else 1
        # åpningene langs buen, målt på stendersenteret: (s0, s1, brystning, topp, dør?)
        aap = []
        for el, _u0, _u1 in self._aapninger_i_vegg(w):
            try:
                _v, midt, bb, h, br = self._aapning_data(el)
            except Exception:
                continue
            sm_ = midt * rm / r0
            kl_ = self.klaring(el)
            halv = math.asin(min(0.999, (bb / 2) / min(r0, rm))) * rm + kl_["side"]
            dor = el.is_a("IfcDoor") or br < 0.05
            aap.append((max(0.0, sm_ - halv), min(bl, sm_ + halv), max(0.0, br - (0 if dor else kl_["bunn"])), min(H - (1 + ntopp) * b, br + h + kl_["topp"]), dor))
        aap.sort()
        ztopp = H - ntopp * b
        flat = []  # (navn, predef, s0, s1, z0, z1) i utbrettet buelengde

        def ligg(navn, x0, x1, z0, h=b, predef="PLATE"):
            if x1 - x0 > 0.01:
                flat.append((navn, predef, x0, x1, z0, z0 + h))

        def staa(navn, xm, z0, z1):
            if z1 - z0 > 0.02:
                flat.append((navn, "STUD", xm - b / 2, xm + b / 2, z0, z1))

        def i_aapning(xm):
            return any(a0_ - b - 1e-6 < xm + b / 2 and xm - b / 2 < a1_ + b + 1e-6 for a0_, a1_, *_ in aap)
        x = 0.0
        for s0, s1, br, tp, dor in aap:
            if dor:
                ligg("Bunnsvill", x, s0, 0.0)
                x = s1
        ligg("Bunnsvill", x, bl, 0.0)
        for k in range(ntopp):
            ligg("Toppsvill", 0.0, bl, ztopp + k * b)
        pos = [b / 2] + [k * cc for k in range(1, int(bl / cc) + 1) if b < k * cc < bl - b] + [bl - b / 2]
        for xm in pos:
            if not i_aapning(xm):
                staa("Stender", xm, b, ztopp)
        baerende = self._baerende(w)
        for s0, s1, br, tp, dor in aap:
            if baerende:
                staa("Karmstender", s0 - 1.5 * b, b, ztopp)
                staa("Karmstender", s1 + 1.5 * b, b, ztopp)
                staa("Dobbeltstender", s0 - b / 2, b, tp)
                staa("Dobbeltstender", s1 + b / 2, b, tp)
                ok = min(tp + overligger_hoyde(s1 - s0), ztopp)
                ligg("Overligger", s0 - b, s1 + b, tp, ok - tp, "LINTEL")
            else:
                # ikke-bærende: karmstenderne rett mot råhullet og et liggende losholt over
                staa("Karmstender", s0 - b / 2, b, ztopp)
                staa("Karmstender", s1 + b / 2, b, ztopp)
                ok = min(tp + b, ztopp)
                ligg("Losholt", s0, s1, tp)
            if not dor and br > 2 * b:
                ligg("Losholt", s0, s1, br - b)
            for xm in sorted({round(k_ * cc, 4) for k_ in range(0, int(bl / cc) + 2) if s0 + b / 2 < k_ * cc < s1 - b / 2}):
                if ztopp - ok > 0.02:
                    staa("Kortstender", xm, ok, ztopp)
                if not dor and br > 2 * b:
                    staa("Kortstender", xm, b, br - b)

        def pkt(ang, rad, z):
            return np.array([cx + rad * math.cos(ang), cy + rad * math.sin(ang), z00 + z])

        def vinkel(sx):
            return a0 + ret * sx / rm

        deler = []  # (navn, predef, sentrum, X, Y, lx, ly, lz, lengde)
        staende = sorted({round((p_[2] + p_[3]) / 2, 4) for p_ in flat if p_[1] == "STUD"})
        for navn, predef, x0, x1, z0, z1 in flat:
            if predef == "STUD":
                ang = vinkel((x0 + x1) / 2)
                tan = np.array([-math.sin(ang), math.cos(ang), 0.0]) * ret
                rad = np.array([math.cos(ang), math.sin(ang), 0.0]) * -ret  # tan × rad = +z
                deler.append((navn, predef, pkt(ang, rm, z0), tan, rad, b, dy, z1 - z0, z1 - z0))
                continue
            # liggende deler: sviller følger buen i korte rette stykker mellom stendersentrene, overligger og losholt er rette
            if navn in ("Bunnsvill", "Toppsvill"):
                gr = [x0] + [q for q in staende if x0 + 0.05 < q < x1 - 0.05] + [x1]
            else:
                gr = [x0, x1]
            for ga, gb in zip(gr, gr[1:]):
                A_, B_ = vinkel(ga), vinkel(gb)
                da = abs(B_ - A_)
                mid = (A_ + B_) / 2
                korde = 2 * rm * math.sin(da / 2)
                rk = rm * math.cos(da / 2) + (rm - rm * math.cos(da / 2)) / 2
                tan = np.array([-math.sin(mid), math.cos(mid), 0.0]) * ret
                rad = np.array([math.cos(mid), math.sin(mid), 0.0]) * -ret
                deler.append((navn, predef, pkt(mid, rk, z0), tan, rad, korde, dy, z1 - z0, korde))
        # lekter i luftespalten og installasjonssjiktet, på sin egen radius
        for navn, x0, x1, z0, z1, lm_, lt in self._lekter_flat(w, pos, aap, lambda _x: ztopp, ntopp, b, H, 0.0, bl):
            rl = r0 - ret * lm_
            if x1 - x0 < 0.1:  # stående lekt
                ang = vinkel((x0 + x1) / 2)
                tan = np.array([-math.sin(ang), math.cos(ang), 0.0]) * ret
                rad = np.array([math.cos(ang), math.sin(ang), 0.0]) * -ret
                deler.append((navn, "LEKT", pkt(ang, rl, z0), tan, rad, x1 - x0, lt, z1 - z0, z1 - z0))
                continue
            gr = [x0] + [q for q in staende if x0 + 0.05 < q < x1 - 0.05] + [x1]
            for ga, gb in zip(gr, gr[1:]):
                A_, B_ = vinkel(ga), vinkel(gb)
                da = abs(B_ - A_)
                mid = (A_ + B_) / 2
                korde = 2 * rl * math.sin(da / 2)
                rk = rl * math.cos(da / 2) + (rl - rl * math.cos(da / 2)) / 2
                tan = np.array([-math.sin(mid), math.cos(mid), 0.0]) * ret
                rad = np.array([math.cos(mid), math.sin(mid), 0.0]) * -ret
                deler.append((navn, "LEKT", pkt(mid, rk, z0), tan, rad, korde, lt, z1 - z0, korde))

        def fn_bygg():
            beh = self._beholder(w)
            asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Stenderverk")
            try:
                asm.PredefinedType = "USERDEFINED"
                asm.ObjectType = "Stenderverk"
            except Exception:
                pass
            API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
            virke = r.get("virke") or "Konstruksjonsvirke C24"
            dim = f"{round(b * 1000)}×{round(dy * 1000)}"
            barn, lm, ant = [], 0.0, 0
            for navn, predef, sentrum, X, Y, lx, ly, lz, lengde in deler:
                el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
                if predef == "LEKT":
                    el.PredefinedType = "MEMBER"
                    API("geometry.assign_representation", self.f, product=el,
                        representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [self._boks_item(sentrum, X, Y, lx, ly, lz)]))
                    API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
                    self._sett_materiale(el, "Lekter, impregnert" if navn == "Lekt utvendig" else virke, "wood", (0.72, 0.66, 0.48))
                    self._qto_lengde(el, round(lengde, 4))
                    ldim = f"{round(ly * 1000)}×48"
                    self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {ldim}"})
                    self._pset(el, "ViddeArch_Kapp", {"Dimensjon": ldim})
                    barn.append(el)
                    lm += lengde
                    continue
                if predef in GYLDIG:
                    el.PredefinedType = predef
                else:
                    el.PredefinedType = "USERDEFINED"
                    el.ObjectType = navn
                API("geometry.assign_representation", self.f, product=el,
                    representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [self._boks_item(sentrum, X, Y, lx, ly, lz)]))
                API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
                self._sett_materiale(el, virke, "wood", (0.86, 0.72, 0.52))
                self._qto_lengde(el, round(lengde, 4))
                eget = f"{round(dy * 1000)}×{round(lz * 1000)}" if navn == "Overligger" else dim
                self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {eget}"})
                if navn == "Overligger":
                    self._pset(el, "ViddeArch_Kapp", {"Dimensjon": eget, "Limtre": bool(lz > 0.25)})
                barn.append(el)
                lm += lengde
                ant += predef == "STUD"
            API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
            self._pset(asm, PSET, {"Vegg": w.GlobalId, "Cc": cc, "Stendere": ant, "Lopemeter": round(lm, 2),
                                   "Dimensjon": dim, "Deler": len(barn), "Skjoter": ""})
            return {asm.GlobalId} | {e.GlobalId for e in barn}
        berort |= fn_bygg()
        self._pset(w, PSET, {"Aktiv": True, "Cc": cc, "MatCc": float(r.get("cc") or 0.6), "Signatur": self._stender_signatur(w)})
        return berort | {w.GlobalId}

    def _rammeutstrekning(self, w, O, X, Y, ym, L):
        """Hvor langt veggkroppen går i stendersjiktet (x fra veggstart): ved hjørner der en annen vegg går gjennom,
        eller der hjørnet er gjæret, stopper stenderverket der veggen faktisk har sjiktet – ellers kolliderer to vegger i hjørnet."""
        from shapely.geometry import Polygon, LineString
        from shapely.ops import unary_union
        mf = self._mesh_c(w)
        if mf is None:
            return 0.0, L
        V, F = mf
        xs = (V - O) @ X
        ys = (V - O) @ Y
        pol = []
        for f in F:
            p = [(float(xs[i]), float(ys[i])) for i in f]
            if abs((p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])) > 1e-8:
                pol.append(Polygon(p).buffer(1e-5))
        if not pol:
            return 0.0, L
        S = unary_union(pol).intersection(LineString([(-1.0, ym), (L + 1.0, ym)]))
        seg = [g for g in getattr(S, "geoms", [S]) if g.geom_type == "LineString" and g.length > 0.05]
        if not seg:
            return 0.0, L
        g = max(seg, key=lambda g: g.length)
        xa, xb = sorted((g.coords[0][0], g.coords[-1][0]))
        return max(-0.5, xa), min(L + 0.5, xb)

    def _fotavtrykk(self, w):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        c = getattr(self, "_fotcache", None)
        if c is not None and w.id() in c:
            return c[w.id()]
        mf = self._mesh_c(w)
        if mf is None:
            return None, None
        V, F = mf
        pol = [Polygon([(float(V[i][0]), float(V[i][1])) for i in f]).buffer(1e-5) for f in F
               if abs((V[f[1]][0] - V[f[0]][0]) * (V[f[2]][1] - V[f[0]][1]) - (V[f[2]][0] - V[f[0]][0]) * (V[f[1]][1] - V[f[0]][1])) > 1e-8]
        return (unary_union(pol) if pol else None), V

    def _veggnaboer(self, w):
        """Vegger i samme etasje som møter denne (L-hjørne eller T-kryss), med hvor de treffer langs aksen (x0, x1)."""
        ut = []
        fw, _V = self._fotavtrykk(w)
        if fw is None:
            return ut
        m = upl.get_local_placement(w.ObjectPlacement)
        O = m[:3, 3] * self.skala
        X = m[:3, 0] / np.linalg.norm(m[:3, 0])
        beh = uel.get_container(w)
        from shapely.geometry import LineString
        aw = self._akse_c(w)
        lw = LineString([tuple(aw[0][:2]), tuple(aw[1][:2])]) if aw else None
        for z in self.f.by_type("IfcWall"):
            if z == w or uel.get_container(z) != beh:
                continue
            az = self._akse_c(z)
            if lw is not None and az is not None and lw.distance(LineString([tuple(az[0][:2]), tuple(az[1][:2])])) > 1.5:
                continue  # langt unna: ikke regn ut formen
            mz = upl.get_local_placement(z.ObjectPlacement)
            Xz = mz[:3, 0] / np.linalg.norm(mz[:3, 0])
            if abs(float(Xz @ X)) > 0.95:
                continue  # parallelle vegger møtes ikke i hjørne
            fz, Vz = self._fotavtrykk(z)
            if fz is None or fz.distance(fw) > 0.01:
                continue
            xs = (Vz - O) @ X
            ut.append((z, float(xs.min()), float(xs.max())))
        return ut

    MONTERT = ("IfcFurniture", "IfcFurnishingElement", "IfcSanitaryTerminal", "IfcElectricAppliance", "IfcBuildingElementProxy")

    def _veggmontert(self, w, O, X, Y, L):
        """Ting som henger på veggen (står ikke på gulvet) innenfor 120 mm fra veggflaten: [(høyder for spikerslag, x0, x1)]."""
        ut = []
        fw, _V = self._fotavtrykk(w)
        if fw is None:
            return ut
        beh = uel.get_container(w)
        from shapely.geometry import LineString, Point
        aw = self._akse_c(w)
        lw = LineString([tuple(aw[0][:2]), tuple(aw[1][:2])]) if aw else None
        for k in self.MONTERT:
            for el in self.f.by_type(k):
                if uel.get_container(el) != beh or uel.get_pset(el, "ViddeArch_Takutstyr") or uel.get_aggregate(el) is not None:
                    continue
                # raskt utvalg på plasseringen før formen regnes ut (store prosjekter har mange møbler)
                try:
                    pm = upl.get_local_placement(el.ObjectPlacement)[:3, 3] * self.skala
                    if lw is not None and lw.distance(Point(float(pm[0]), float(pm[1]))) > 3.0:
                        continue
                except Exception:
                    pass
                mf = self._mesh_c(el)
                if mf is None:
                    continue
                V = mf[0]
                z0, z1 = float(V[:, 2].min()) - O[2], float(V[:, 2].max()) - O[2]
                if z0 < 0.15 or z1 - z0 < 0.1:
                    continue  # står på gulvet
                from shapely.geometry import MultiPoint
                if MultiPoint([(float(x), float(y)) for x, y in V[:, :2]]).convex_hull.distance(fw) > 0.12:
                    continue
                xs = (V - O) @ X
                x0, x1 = max(0.0, float(xs.min()) - 0.05), min(L, float(xs.max()) + 0.05)
                if x1 - x0 < 0.1:
                    continue
                h = [z0 + 0.08, z1 - 0.08] if z1 - z0 > 0.35 else [(z0 + z1) / 2]
                ut.append((h, x0, x1))
        return ut

    def _bygg_stenderverk(self, w, cc=None):
        """Lager stenderverket på nytt for veggen. Returnerer berørte id-er."""
        if (uel.get_pset(w, "ViddeArch_Bue") or {}).get("Senter"):
            return self._bygg_stenderverk_bue(w, cc)
        alle = self._rammesjikt_alle(w)
        if len(alle) > 1:
            # doble stendere (lydvegg): én rad i hvert stendersjikt; lektene bare én gang
            berort = set()
            for i, rs_ in enumerate(alle):
                berort |= self._bygg_stenderverk_ett(w, cc, rs_, fjern=(i == 0), lekter=(i == 0))
            return berort
        return self._bygg_stenderverk_ett(w, cc, self._rammesjikt(w))

    def _bygg_stenderverk_ett(self, w, cc, rs, fjern=True, lekter=True):
        berort = self._fjern_stenderverk(w) if fjern else set()
        if rs is None:
            raise ValueError("Veggtypen har ikke noe sjikt med stendere (velg en type med bindingsverk)")
        r, y0, y1 = rs
        b = float(r["b"])
        cc = float(cc or r.get("cc") or 0.6)
        akse = self._akse_c(w)
        if akse is None:
            raise ValueError("Fant ikke veggaksen")
        L = float(akse[2])
        H = float(self._vegg_hoyde(w))
        if L < 3 * b or H < 4 * b:
            raise ValueError("Veggen er for liten til stenderverk")
        if L > MAKS_L or H > MAKS_H:
            raise ValueError("Veggen er for stor til stenderverk (høyst 200 m lang og 30 m høy)")
        m = upl.get_local_placement(w.ObjectPlacement)
        s = self.skala
        O = m[:3, 3] * s
        X = m[:3, 0] / np.linalg.norm(m[:3, 0])
        Y = m[:3, 1] / np.linalg.norm(m[:3, 1])
        dy = y1 - y0
        ym = (y0 + y1) / 2
        ntopp = max(1, int(r.get("svill") or 2) - 1) if r.get("svill") else 1
        xa0, xb0 = self._rammeutstrekning(w, O, X, Y, ym, L)
        prof = self._topprofil(w, O, X, L, H)
        ztopp = H - ntopp * b  # underkant toppsvill (vannrett topp)
        if prof is not None:
            topp_x, kn = prof

            def zt(x):
                """Underkant toppsvill ved x (skrå topp): målt loddrett, minst av begge sidene på stenderen."""
                ut_ = []
                for xx in (x - b / 2, x + b / 2):
                    z1, z2 = topp_x(xx - 0.01), topp_x(xx + 0.01)
                    c = math.cos(math.atan2(z2 - z1, 0.02))
                    ut_.append(topp_x(xx) - ntopp * b / max(c, 0.2))
                return min(ut_)
            ztopp = min(zt(x_) for x_ in kn)  # laveste punkt, brukes som tak for åpningene
        else:
            def zt(x):
                return H - ntopp * b

        deler = []  # (navn, predef, x0, x1, z0, z1)

        def ligg(navn, x0, x1, z0, h=b, predef="PLATE"):
            if x1 - x0 > 0.01:
                deler.append((navn, predef, x0, x1, z0, z0 + h))

        def staa(navn, xm, z0, z1):
            if z1 - z0 > 0.02:
                deler.append((navn, "STUD", xm - b / 2, xm + b / 2, z0, z1))

        # åpninger langs veggen: (a0, a1, brystning, topp, dør?)
        aap = []
        for el, a0, a1 in self._aapninger_i_vegg(w):
            try:
                _v, _mid, _bb, h, br = self._aapning_data(el)
            except Exception:
                continue
            dor = el.is_a("IfcDoor") or br < 0.05
            kl_ = self.klaring(el)
            a0, a1 = max(0.0, a0 - kl_["side"]), min(L, a1 + kl_["side"])
            # toppen av åpningen begrenses av toppsvillen akkurat der åpningen står (gavlvegg: høyere mot mønet),
            # ikke av det laveste punktet på hele veggen
            if prof is not None:
                lok = min([zt(a0 - b), zt(a1 + b)] + [zt(x_) for x_ in kn if a0 - b < x_ < a1 + b])
            else:
                lok = ztopp
            aap.append((a0, a1, max(0.0, br - (0 if dor else kl_["bunn"])), min(lok - b, br + h + kl_["topp"]), dor))
        aap.sort()

        # elementskjøter: lange vegger deles i elementer på høyst maks lengde (transport/kran), aldri i en åpning
        skjot = []
        maks = self._maks_element()
        if maks and xb0 - xa0 > maks + 0.01:
            start = xa0
            while xb0 - start > maks + 0.01:
                valgt = None
                fri = lambda x_: not any(a0 - 3.5 * b - 1e-6 < x_ < a1 + 3.5 * b + 1e-6 for a0, a1, *_ in aap)
                # helst i platerytmen (hele 600 mm fra elementkanten, så platene går opp), ellers nærmeste ledige punkt
                kand = start + math.floor((maks + 1e-6) / 0.6) * 0.6
                while kand > start + 1.0:
                    if fri(kand):
                        valgt = kand
                        break
                    kand -= 0.6
                kand = start + maks
                while valgt is None and kand > start + 1.0:
                    if fri(kand):
                        valgt = kand
                        break
                    kand -= 0.01
                if valgt is None:
                    break
                skjot.append(round(valgt, 4))
                start = valgt

        # bunnsvill, avbrutt i dører
        x = xa0
        for a0, a1, br, tp, dor in aap:
            if dor:
                ligg("Bunnsvill", x, a0, 0.0)
                x = a1
        ligg("Bunnsvill", x, xb0, 0.0)
        skraa_svill = []  # (xa, za, xb, zb, lag): skrå toppsvill under overkanten
        if prof is None:
            for k in range(ntopp):
                ligg("Toppsvill", xa0, xb0, ztopp + k * b)
        else:
            kn2 = sorted({min(max(x_, xa0), xb0) for x_ in kn} | {xa0, xb0} | set(skjot))
            for xa, xb in zip(kn2, kn2[1:]):
                if xb - xa > 0.01:
                    for k in range(ntopp):
                        skraa_svill.append((xa, topp_x(xa), xb, topp_x(xb), k))

        def i_aapning(xm):
            return any(a0 - b - 1e-6 < xm + b / 2 and xm - b / 2 < a1 + b + 1e-6 for a0, a1, *_ in aap)

        # stendere c/c fra veggstart, endestendere i begge ender
        pos = [xa0 + b / 2]
        k = 1
        while k * cc < xb0 - b:
            if k * cc > xa0 + b:
                pos.append(k * cc)
            k += 1
        pos.append(xb0 - b / 2)
        if skjot:
            # delt vegg: c/c regnes fra starten av hvert element (platene starter i elementkanten)
            gr_ = [xa0] + skjot + [xb0]
            pos = [xa0 + b / 2, xb0 - b / 2]
            for s0_, s1_ in zip(gr_, gr_[1:]):
                k = 1
                while s0_ + k * cc < s1_ - b:
                    pos.append(s0_ + k * cc)
                    k += 1
            pos = sorted(set(round(p_, 6) for p_ in pos))
        # endestendere i hvert element ved skjøtene (stenderne for nær skjøten utgår)
        pos = [p_ for p_ in pos if all(abs(p_ - s_) >= b - 1e-6 for s_ in skjot)]
        for s_ in skjot:
            for xm in (s_ - b / 2, s_ + b / 2):
                staa("Elementstender", xm, b, zt(xm))
        # spikerslag for innvendige plater der andre vegger møter denne (hjørner og T-kryss)
        for _z, p0, p1 in self._veggnaboer(w):
            for xm in (p0 - b / 2, p1 + b / 2):
                if xa0 + b < xm < xb0 - b and not i_aapning(xm) and all(abs(xm - q) >= b for q in pos):
                    staa("Hjørnestender", xm, b, zt(xm))
        for xm in pos:
            if not i_aapning(xm):
                staa("Stender", xm, b, zt(xm))
        # ikke-bærende innervegger trenger ingen overligger: et liggende losholt over åpningen mellom karmstenderne holder
        baerende = self._baerende(w)
        for a0, a1, br, tp, dor in aap:
            # karmstendere (hele høyden) og dobbeltstendere (bærer overliggeren)
            if baerende:
                staa("Karmstender", a0 - 1.5 * b, b, zt(a0 - 1.5 * b))
                staa("Karmstender", a1 + 1.5 * b, b, zt(a1 + 1.5 * b))
                staa("Dobbeltstender", a0 - b / 2, b, tp)
                staa("Dobbeltstender", a1 + b / 2, b, tp)
                ok = min(tp + overligger_hoyde(a1 - a0), min(zt(a0), zt(a1)))
                ligg("Overligger", a0 - b, a1 + b, tp, ok - tp, "LINTEL")
            else:
                # karmstenderne står rett mot råhullet
                staa("Karmstender", a0 - b / 2, b, zt(a0 - b / 2))
                staa("Karmstender", a1 + b / 2, b, zt(a1 + b / 2))
                ok = min(tp + b, min(zt(a0), zt(a1)))
                ligg("Losholt", a0, a1, tp)
            if not dor and br > 2 * b:
                ligg("Losholt", a0, a1, br - b)
            # kortstendere over overliggeren og under losholtet, på c/c-rytmen
            kort = sorted({round(k_ * cc, 4) for k_ in range(0, int(L / cc) + 2) if a0 + b / 2 < k_ * cc < a1 - b / 2})
            for xm in kort:
                if zt(xm) - ok > 0.02:
                    staa("Kortstender", xm, ok, zt(xm))
                if not dor and br > 2 * b:
                    staa("Kortstender", xm, b, br - b)

        # spikerslag bak veggmonterte ting (overskap, vegghengt WC, servant, TV …): liggende kubbing mellom stenderne
        brukt_felt = set()
        for zs, xr0, xr1 in self._veggmontert(w, O, X, Y, L):
            for z in zs:
                z = round(z / 0.05) * 0.05  # like høyder fra skap ved siden av hverandre blir samme kubbing
                if not (b < z < zt((xr0 + xr1) / 2) - 0.12):
                    continue
                staende = sorted((x0_ + x1_) / 2 for n_, pd_, x0_, x1_, z0_, z1_ in deler if pd_ == "STUD" and z0_ < z < z1_)
                for p_, q_ in zip(staende, staende[1:]):
                    a_, c_ = max(p_ + b / 2, xr0), min(q_ - b / 2, xr1)
                    nok = (round(p_, 3), round(z, 3))
                    if c_ - a_ > 0.05 and not i_aapning((a_ + c_) / 2) and nok not in brukt_felt and q_ - p_ - b > 0.05:
                        brukt_felt.add(nok)
                        deler.append(("Spikerslag", "MEMBER", p_ + b / 2, q_ - b / 2, z - SPIKERSLAG / 2, z + SPIKERSLAG / 2))

        # kubbing for liggende plateskjøter: er veggen høyere enn de lengste platene (gips, OSB …), må den vannrette
        # skjøten ha virke bak seg – kubbing mellom stenderne i platehøyden
        try:
            from kappliste import _platemaal
            plen = []
            for mat_, _y0, _y1, _r, _t in self._sjiktliste(w):
                pm_ = _platemaal(mat_.Name if mat_ else "") if mat_ is not None and _t >= 0.005 else None
                if pm_ and "vind" not in (mat_.Name or "").lower():
                    plen.append(max(pm_[1]))
            if plen:
                zk = min(plen)
                if zk + 0.05 < H - ntopp * b - 0.1:
                    staende = sorted((x0_ + x1_) / 2 for n_, pd_, x0_, x1_, z0_, z1_ in deler if pd_ == "STUD" and z0_ < zk < z1_)
                    for p_, q_ in zip(staende, staende[1:]):
                        if q_ - p_ - b > 0.05 and not i_aapning((p_ + q_) / 2) and zk < zt((p_ + q_) / 2) - 0.05:
                            deler.append(("Kubbing", "MEMBER", p_ + b / 2, q_ - b / 2, zk - b / 2, zk + b / 2))
        except Exception:
            pass

        # sviller, spikerslag og andre liggende deler deles ved elementskjøtene
        if skjot:
            ny = []
            for d_ in deler:
                n_, pd_, x0_, x1_, z0_, z1_ = d_
                kutt = [s_ for s_ in skjot if x0_ + 0.01 < s_ < x1_ - 0.01] if pd_ != "STUD" else []
                if kutt:
                    gr = [x0_] + kutt + [x1_]
                    ny += [(n_, pd_, a_, c_, z0_, z1_) for a_, c_ in zip(gr, gr[1:])]
                else:
                    ny.append(d_)
            deler[:] = ny
        # sviller lengre enn største handelslengde skjøtes over en stender (bunn- og toppsvill forskjøvet én c/c)
        stc = sorted({round((x0_ + x1_) / 2, 4) for n_, pd_, x0_, x1_, z0_, z1_ in deler if pd_ == "STUD"})
        ny = []
        for d_ in deler:
            n_, pd_, x0_, x1_, z0_, z1_ = d_
            if n_ in ("Bunnsvill", "Toppsvill") and x1_ - x0_ > 5.7:
                gr = skjotepunkter(x0_, x1_, stc, forsk=cc if n_ == "Toppsvill" else 0.0)
                ny += [(n_, pd_, p_, q_, z0_, z1_) for p_, q_ in zip(gr, gr[1:])]
            else:
                ny.append(d_)
        deler[:] = ny
        # skrå (eller kappet) toppsvill: samme skjøting langs veggen, høyden følger overkanten
        ny_s = []
        for xa, za, xb, zb, k in skraa_svill:
            if xb - xa <= 5.7:
                ny_s.append((xa, za, xb, zb, k))
                continue
            gr = skjotepunkter(xa, xb, stc, forsk=cc)
            zf = lambda x_: za + (zb - za) * (x_ - xa) / (xb - xa)  # noqa: E731
            ny_s += [(p_, zf(p_), q_, zf(q_), k) for p_, q_ in zip(gr, gr[1:])]
        skraa_svill[:] = ny_s

        # lekter: utvendig i luftespalten (stående over stenderne for liggende kledning, liggende for stående kledning)
        # og liggende installasjonslekter innvendig; avbrutt i åpninger, med lekter rundt åpningene
        lekter_d = self._lekter_flat(w, pos, aap, zt, ntopp, b, H, xa0, xb0) if lekter else []

        def fn_bygg():
            beh = self._beholder(w)
            asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Stenderverk")
            try:
                asm.PredefinedType = "USERDEFINED"
                asm.ObjectType = "Stenderverk"
            except Exception:
                pass
            API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
            virke = r.get("virke") or "Konstruksjonsvirke C24"
            dim = f"{round(b * 1000)}×{round(dy * 1000)}"
            barn, lm, ant = [], 0.0, 0
            for navn, predef, x0, x1, z0, z1 in deler:
                skraakapp = None
                if predef == "STUD":
                    sentrum = O + X * ((x0 + x1) / 2) + Y * ym + np.array([0.0, 0.0, z0])
                    item = self._boks_item(sentrum, X, Y, x1 - x0, dy, z1 - z0)
                    lengde = z1 - z0
                    ant += 1
                    # stender opp til en skrå toppsvill: skrått kapp øverst, lengden måles på den lange siden
                    if prof is not None:
                        xm_ = (x0 + x1) / 2
                        if abs(z1 - zt(xm_)) < 0.003:
                            hl = max(abs(topp_x(xm_ + 0.01) - topp_x(xm_ - 0.01)) / 0.02, 0.0)
                            sl = [abs(topp_x(xx_ + 0.005) - topp_x(xx_ - 0.005)) / 0.01 for xx_ in (x0 + 0.002, x1 - 0.002)]
                            hl = max([hl] + sl)
                            vk = math.degrees(math.atan(hl))
                            if 1.0 < vk < 80.0:
                                skraakapp = round(vk * 2) / 2
                                lengde += (x1 - x0) * hl
                                # formen kappes skrått under toppsvillen: profil i veggplanet, ekstrudert gjennom veggen
                                def ztopp_side(xx_):
                                    z1_, z2_ = topp_x(xx_ - 0.01), topp_x(xx_ + 0.01)
                                    c_ = math.cos(math.atan2(z2_ - z1_, 0.02))
                                    return topp_x(xx_) - ntopp * b / max(c_, 0.2)
                                za_, zb_ = ztopp_side(x0), ztopp_side(x1)
                                if za_ > z0 + 0.05 and zb_ > z0 + 0.05:
                                    P_ = self.tilp
                                    Up = np.array([0.0, 0.0, 1.0])
                                    N_ = np.cross(X, Up)
                                    N_ = N_ / np.linalg.norm(N_)
                                    pts = [(x0, z0), (x1, z0), (x1, zb_), (x0, za_)]
                                    topper_ = [k_ for k_ in kn if x0 + 0.002 < k_ < x1 - 0.002 and topp_x(k_) > max(topp_x(x0), topp_x(x1)) + 0.001]
                                    if topper_:
                                        km_ = topper_[0]
                                        sv_ = abs(topp_x(km_) - topp_x(km_ - 0.02)) / 0.02
                                        pts = [(x0, z0), (x1, z0), (x1, zb_), (km_, topp_x(km_) - ntopp * b / max(math.cos(math.atan(sv_)), 0.2)), (x0, za_)]
                                    pos_ = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P_(float(c)) for c in (O + Y * ym - N_ * (dy / 2))]),
                                                                           self.f.createIfcDirection([float(c) for c in N_]), self.f.createIfcDirection([float(c) for c in X]))
                                    pl_ = self.f.createIfcPolyline([self.f.createIfcCartesianPoint([P_(float(px)), P_(float(pz))]) for px, pz in pts + [pts[0]]])
                                    item = self.f.createIfcExtrudedAreaSolid(self.f.createIfcArbitraryClosedProfileDef("AREA", None, pl_), pos_,
                                                                            self.f.createIfcDirection([0.0, 0.0, 1.0]), P_(dy))
                                    lengde = max(za_, zb_) - z0
                else:
                    sentrum = O + X * ((x0 + x1) / 2) + Y * ym + np.array([0.0, 0.0, z0])
                    item = self._boks_item(sentrum, X, Y, x1 - x0, dy, z1 - z0)
                    lengde = x1 - x0
                el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
                if predef in GYLDIG:
                    el.PredefinedType = predef
                else:
                    el.PredefinedType = "USERDEFINED"
                    el.ObjectType = navn
                API("geometry.assign_representation", self.f, product=el,
                    representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [item]))
                API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
                self._sett_materiale(el, virke, "wood", (0.86, 0.72, 0.52))
                self._qto_lengde(el, round(lengde, 4))
                eget = f"{round(dy * 1000)}×{round((z1 - z0) * 1000)}" if navn == "Overligger" else dim
                self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {eget}"})
                if navn == "Overligger":
                    self._pset(el, "ViddeArch_Kapp", {"Dimensjon": eget, "Limtre": bool((z1 - z0) > 0.25)})
                if skraakapp:
                    self._pset(el, "ViddeArch_Kapp", {"Vinkel": skraakapp})
                barn.append(el)
                lm += lengde
            if skjot:  # liggende lekter deles også ved elementskjøtene
                ny_l = []
                for ld in lekter_d:
                    n_, x0_, x1_, z0_, z1_, lm0, lt0 = ld
                    kutt = [s_ for s_ in skjot if x0_ + 0.01 < s_ < x1_ - 0.01] if x1_ - x0_ > z1_ - z0_ else []
                    gr = [x0_] + kutt + [x1_]
                    ny_l += [(n_, a_, c_, z0_, z1_, lm0, lt0) for a_, c_ in zip(gr, gr[1:])] if kutt else [ld]
                lekter_d[:] = ny_l
            for navn, x0, x1, z0, z1, lm_, lt in lekter_d:
                sentrum = O + X * ((x0 + x1) / 2) + Y * lm_ + np.array([0.0, 0.0, z0])
                el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
                el.PredefinedType = "MEMBER"
                item_l = self._boks_item(sentrum, X, Y, x1 - x0, lt, z1 - z0)
                vk_l = None
                # stående lekt opp til en skrå overkant: kappes skrått etter overkanten
                if prof is not None and z1 - z0 > x1 - x0:
                    za_, zb_ = topp_x(x0), topp_x(x1)
                    topp_l = [k_ for k_ in kn if x0 + 0.002 < k_ < x1 - 0.002 and topp_x(k_) > max(za_, zb_) + 0.001]
                    if abs(z1 - max([za_, zb_] + [topp_x(k_) for k_ in topp_l])) < 0.08 and (abs(za_ - zb_) > 0.002 or topp_l) and min(za_, zb_) > z0 + 0.05:
                        P_ = self.tilp
                        N_ = np.cross(X, np.array([0.0, 0.0, 1.0]))
                        N_ = N_ / np.linalg.norm(N_)
                        pts = [(x0, z0), (x1, z0), (x1, zb_)] + [(k_, topp_x(k_)) for k_ in reversed(topp_l)] + [(x0, za_)]
                        pos_ = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P_(float(c)) for c in (O + Y * lm_ - N_ * (lt / 2))]),
                                                               self.f.createIfcDirection([float(c) for c in N_]), self.f.createIfcDirection([float(c) for c in X]))
                        pl_ = self.f.createIfcPolyline([self.f.createIfcCartesianPoint([P_(float(px)), P_(float(pz))]) for px, pz in pts + [pts[0]]])
                        item_l = self.f.createIfcExtrudedAreaSolid(self.f.createIfcArbitraryClosedProfileDef("AREA", None, pl_), pos_,
                                                                   self.f.createIfcDirection([0.0, 0.0, 1.0]), P_(lt))
                        z1 = max([za_, zb_] + [topp_x(k_) for k_ in topp_l])
                        hl_ = (abs(z1 - za_) / max(topp_l[0] - x0, 1e-6)) if topp_l else abs(zb_ - za_) / max(x1 - x0, 1e-6)
                        vk_l = round(math.degrees(math.atan(hl_)) * 2) / 2
                API("geometry.assign_representation", self.f, product=el,
                    representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [item_l]))
                API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
                self._sett_materiale(el, "Lekter, impregnert" if navn == "Lekt utvendig" else virke, "wood", (0.72, 0.66, 0.48))
                lengde_ = max(x1 - x0, z1 - z0)
                self._qto_lengde(el, round(lengde_, 4))
                ldim = f"{round(lt * 1000)}×48"
                self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {ldim}"})
                self._pset(el, "ViddeArch_Kapp", {"Dimensjon": ldim, **({"Vinkel": vk_l} if vk_l and vk_l > 1 else {})})
                barn.append(el)
                lm += lengde_
            for xa, za, xb, zb, k in skraa_svill:
                d2 = np.array([xb - xa, zb - za])
                Ls = float(np.linalg.norm(d2))
                d2 = d2 / Ls
                opp2 = np.array([-d2[1], d2[0]])  # normal opp fra overkanten
                if opp2[1] < 0:
                    opp2 = -opp2
                dx3 = X * d2[0] + np.array([0.0, 0.0, d2[1]])
                nz3 = X * opp2[0] + np.array([0.0, 0.0, opp2[1]])
                yy = Y if float(np.cross(dx3, Y) @ nz3) > 0 else -Y
                mid = np.array([(xa + xb) / 2, (za + zb) / 2]) - opp2 * b * (k + 1)
                sentrum = O + X * mid[0] + Y * ym + np.array([0.0, 0.0, mid[1]])
                item = self._boks_item(sentrum, dx3, yy, Ls, dy, b)
                el = API("root.create_entity", self.f, ifc_class="IfcMember", name="Toppsvill")
                el.PredefinedType = "PLATE"
                API("geometry.assign_representation", self.f, product=el,
                    representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [item]))
                API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
                self._sett_materiale(el, virke, "wood", (0.86, 0.72, 0.52))
                self._qto_lengde(el, round(Ls, 4))
                self._pset(el, "Pset_MemberCommon", {"Reference": f"Toppsvill {dim}"})
                barn.append(el)
                lm += Ls
            if barn:
                API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
            self._pset(asm, PSET, {"Vegg": w.GlobalId, "Cc": cc, "Stendere": ant, "Lopemeter": round(lm, 2),
                                   "Dimensjon": dim, "Deler": len(barn), "Skjoter": ";".join(f"{x_:.4f}" for x_ in skjot)})
            return {asm.GlobalId} | {e.GlobalId for e in barn}
        berort |= fn_bygg()
        self._pset(w, PSET, {"Aktiv": True, "Cc": cc, "MatCc": float(r.get("cc") or 0.6), "Signatur": self._stender_signatur(w)})
        return berort | {w.GlobalId}

    def stenderverk(self, ids, cc=None):
        """Legger stenderverk i veggene (eller bygger det på nytt med ny c/c)."""
        vegger = [self.f.by_guid(g) for g in (ids if isinstance(ids, (list, tuple)) else [ids])]
        vegger = [w for w in vegger if w.is_a("IfcWall")]
        if not vegger:
            raise ValueError("Velg en eller flere vegger")
        if cc is not None and not (0.3 <= float(cc) <= 1.2):
            raise ValueError("Stenderne må stå mellom 300 og 1200 mm fra hverandre")

        def fn():
            b, ant, feil = set(), 0, []
            for w in vegger:
                try:
                    b |= self._bygg_stenderverk(w, cc)
                    ant += 1
                except ValueError as e:
                    feil.append(str(e))
            if not ant:
                raise ValueError(feil[0] if feil else "Fant ingen vegger med stendersjikt")
            return {"vegger": ant}, b
        return self.kjor(fn)

    def fjern_stenderverk(self, ids):
        vegger = [self.f.by_guid(g) for g in (ids if isinstance(ids, (list, tuple)) else [ids])]

        def fn():
            b = set()
            for w in vegger:
                b |= self._fjern_stenderverk(w)
                if uel.get_pset(w, PSET):
                    self._pset(w, PSET, {"Aktiv": False})
                    b.add(w.GlobalId)
            if not b:
                raise ValueError("Veggen har ikke stenderverk")
            return {"fjernet": len(b)}, b
        return self.kjor(fn)

    # ---------- innstillinger: automatisk og visning i 2D ----------
    def _maks_element(self):
        """Største lengde på veggelementer (m); 0 = veggene deles ikke."""
        try:
            p = self.f.by_type("IfcProject")[0]
            return float((uel.get_pset(p, "ViddeArch_Rammeverk") or {}).get("MaksElement") or 0)
        except Exception:
            return 0.0

    def rammeverk_innstillinger(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Rammeverk") or {}
        return {"auto": d.get("Auto", True) is not False, "vis2d": bool(d.get("Vis2D", False)), "maksElement": self._maks_element()}

    def sett_rammeverk(self, auto=None, vis2d=None, maks_element=None):
        p = self.f.by_type("IfcProject")[0]

        def fn():
            v = {}
            if auto is not None:
                v["Auto"] = bool(auto)
            if vis2d is not None:
                v["Vis2D"] = bool(vis2d)
            if maks_element is not None:
                mk = float(maks_element)
                if mk and not 1.5 <= mk <= 40:
                    raise ValueError("Største elementlengde må være mellom 1,5 og 40 m (0 = veggene deles ikke)")
                v["MaksElement"] = mk
            self._pset(p, "ViddeArch_Rammeverk", v)
            b = set()
            if maks_element is not None:
                for w in self.f.by_type("IfcWall"):
                    if self._stenderverk_for(w):
                        try:
                            b |= self._bygg_stenderverk(w, (uel.get_pset(w, PSET) or {}).get("Cc"))
                        except Exception:
                            pass
            if auto:
                # slått på: legg stenderverk i alle vegger med stendersjikt som ikke er slått av for seg
                for w in self.f.by_type("IfcWall"):
                    if (uel.get_pset(w, PSET) or {}).get("Aktiv") is not False and not self._stenderverk_for(w) and self._rammesjikt(w) is not None:
                        try:
                            b |= self._bygg_stenderverk(w)
                        except Exception:
                            pass
            return self.rammeverk_innstillinger(), b | {p.GlobalId}
        return self.kjor(fn)

    def bygg_rammeverk_paa_nytt(self):
        """Bygger alt stenderverk, bjelkelag, sperrer, takstoler og lekter på nytt (f.eks. etter at typer er endret)."""
        def fn():
            self._aksecache, self._meshcache, self._fotcache = {}, {}, {}
            try:
                return fn_()
            finally:
                self._aksecache = self._meshcache = self._fotcache = None

        def fn_():
            b, n = set(), 0
            for w in self.f.by_type("IfcWall"):
                if (uel.get_pset(w, PSET) or {}).get("Aktiv") and self._rammesjikt(w) is not None:
                    try:
                        b |= self._bygg_stenderverk(w, (uel.get_pset(w, PSET) or {}).get("Cc"))
                        n += 1
                    except Exception:
                        pass
            for d in self.f.by_type("IfcSlab"):
                if hasattr(self, "_bjelkelag_for") and self._bjelkelag_for(d.GlobalId):
                    try:
                        b |= self._bygg_bjelkelag(d)[0]
                        n += 1
                    except Exception:
                        pass
            for t in self.f.by_type("IfcRoof"):
                for har, bygg in ((getattr(self, "_sperrer_for", None), getattr(self, "_bygg_sperrer", None)),
                                  (getattr(self, "_takstoler_for", None), getattr(self, "_bygg_takstoler", None))):
                    if har and bygg and har(t.GlobalId):
                        try:
                            b |= bygg(t)[0]
                            n += 1
                        except Exception:
                            pass
                if hasattr(self, "lekter_data") and self.lekter_data(t):
                    try:
                        b |= self._bygg_lekter(t, self.lekter_data(t)["cc"])[0]
                        n += 1
                    except Exception:
                        pass
            return {"bygget": n}, b
        return self.kjor(fn)

    def rammedel_skjult_2d(self, el):
        """Stendere, sviller, sperrer og lekter tegnes ikke i plan og snitt med mindre det er slått på (de ligger inne i veggen og taket)."""
        if not (el.is_a("IfcMember") or el.is_a("IfcElementAssembly")):
            return False
        agg = el if el.is_a("IfcElementAssembly") else uel.get_aggregate(el)
        if agg is None:
            return False
        ps = uel.get_psets(agg) or {}
        if not any(k in ps for k in ("ViddeArch_Opplettsverk", "ViddeArch_Stenderverk", "ViddeArch_Sperrer", "ViddeArch_Lekter", "ViddeArch_Bjelkelag", "ViddeArch_Takstoler")):
            return False
        return not self.rammeverk_innstillinger()["vis2d"]

    def oppdater_stenderverk(self, berort):
        """Stenderverket bygges på nytt når veggen eller dørene/vinduene i den endres, og fjernes med veggen."""
        if not berort:
            return set()
        self._aksecache, self._meshcache, self._fotcache = {}, {}, {}
        try:
            return self._oppdater_stenderverk(berort)
        finally:
            self._aksecache = self._meshcache = self._fotcache = None

    def _oppdater_stenderverk(self, berort):
        ut = set()
        for a in list(self.f.by_type("IfcElementAssembly")):
            g = (uel.get_pset(a, PSET) or {}).get("Vegg")
            if not g:
                continue
            try:
                self.f.by_guid(g)
            except RuntimeError:
                for rel in getattr(a, "IsDecomposedBy", []) or []:
                    for d in list(rel.RelatedObjects):
                        ut.add(d.GlobalId)
                        API("root.remove_product", self.f, product=d)
                ut.add(a.GlobalId)
                API("root.remove_product", self.f, product=a)
        vegger = set()
        for g in berort:
            try:
                el = self.f.by_guid(g)
            except RuntimeError:
                continue
            if el.is_a("IfcWall"):
                vegger.add(el)
            elif el.is_a("IfcDoor") or el.is_a("IfcWindow"):
                try:
                    vegger.add(self._aapning_data(el)[0])
                except Exception:
                    pass
        auto = self.rammeverk_innstillinger()["auto"]
        for g in berort:
            try:
                el = self.f.by_guid(g)
            except RuntimeError:
                continue
            if any(el.is_a(k) for k in self.MONTERT) and not uel.get_pset(el, "ViddeArch_Takutstyr"):
                try:
                    from shapely.geometry import MultiPoint
                    mf = self._mesh_c(el)
                    if mf is None:
                        continue
                    hull = MultiPoint([(float(x), float(y)) for x, y in mf[0][:, :2]]).convex_hull
                    from shapely.geometry import LineString
                    for w in self.f.by_type("IfcWall"):
                        if uel.get_container(w) == uel.get_container(el):
                            aw = self._akse_c(w)
                            if aw is None or LineString([tuple(aw[0][:2]), tuple(aw[1][:2])]).distance(hull) > 1.0:
                                continue
                            fw, _V = self._fotavtrykk(w)
                            if fw is not None and fw.distance(hull) <= 0.12:
                                vegger.add(w)
                except Exception:
                    pass
        for w in list(vegger):
            try:
                vegger |= {z for z, _a, _b in self._veggnaboer(w)}
            except Exception:
                pass
        for w in vegger:
            d = uel.get_pset(w, PSET) or {}
            if d.get("Aktiv") is None and auto and self._rammesjikt(w) is not None:
                d = {"Aktiv": True}  # nye vegger med stendersjikt får stenderverk automatisk
            if d.get("Aktiv") and (d.get("Signatur") != self._stender_signatur(w) or not self._stenderverk_for(w)):
                cc_ = d.get("Cc")
                # c/c som ikke er valgt for veggen selv, følger materialet når det endres
                rs_ = self._rammesjikt(w)
                if cc_ is not None and d.get("MatCc") is not None and abs(float(cc_) - float(d["MatCc"])) < 1e-9 and rs_ is not None:
                    cc_ = None
                try:
                    ut |= self._bygg_stenderverk(w, cc_)
                except Exception:
                    ut |= self._fjern_stenderverk(w)
            elif d.get("Aktiv") and self._rammesjikt(w) is None:
                ut |= self._fjern_stenderverk(w)
        return ut
