"""Takopplett (ark) i en skrå takflate: frontvegg med vindu, to sidevegger (vanger) som følger taket, eget tak
(saltak, pulttak eller flatt) og åpning i hovedtaket under. Delene er vanlige IFC-elementer (IfcWall, IfcRoof,
IfcOpeningElement, IfcWindow) samlet i en gruppe, så de kan velges, flyttes og slettes samlet.

Mål: klikkpunktet er midten av frontveggens utside, i takflaten. Fronthøyden måles fra takflaten ved fronten til
underkant av opplettets tak (der taket hviler på frontveggen)."""
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
TAKTYPER = ("saltak", "pulttak", "flatt")


class _GratFeil(ValueError):
    pass


class Takopplett:
    def takopplett(self, punkt, tak_id=None, bredde=2.4, fronthoyde=1.6, taktype="saltak", vinkel=None, veggtykkelse=0.15,
                   utstikk=0.3, taktykkelse=None, vindu=True, vindu_bredde=None, vindu_hoyde=None, brystning=0.2):
        a = (tak_id, bredde, fronthoyde, taktype, vinkel, veggtykkelse, utstikk, taktykkelse, vindu, vindu_bredde, vindu_hoyde, brystning)
        try:
            return self._takopplett(punkt, *a)
        except _GratFeil:
            pass
        # finn nærmeste plass langs fronten der opplettet får plass på takflaten, og si hvor langt det må flyttes
        forslag = None
        try:
            ex = self._opplett_retning(punkt, tak_id)
        except Exception:
            ex = None
        if ex is not None:
            for k in range(1, 41):
                for sgn in (1, -1):
                    q = (float(punkt[0]) + sgn * ex[0] * 0.1 * k, float(punkt[1]) + sgn * ex[1] * 0.1 * k)
                    try:
                        if self._takopplett(q, *a, _proeve=True):
                            forslag = 0.1 * k
                            break
                    except Exception:
                        continue
                if forslag:
                    break
        if forslag:
            raise ValueError(f"Opplettet går over en grat, et møne eller utenfor taket – flytt det minst {round(forslag * 1000)} mm sidelengs inn på takflaten, eller gjør det smalere/lavere")
        raise ValueError("Opplettet går over en grat, et møne eller utenfor taket – flytt det inn på én takflate eller gjør det smalere/lavere")

    def _opplett_retning(self, punkt, tak_id):
        """Vannrett retning langs fronten (enhetsvektor) for et opplett på takflaten under punktet."""
        for r in self.f.by_type("IfcRoof"):
            if tak_id and r.GlobalId != tak_id:
                continue
            fl = self._takflate_ved(r, float(punkt[0]), float(punkt[1]))
            if fl:
                n = fl[1]
                nh = np.array([n[0], n[1]], float)
                if np.linalg.norm(nh) > 1e-6:
                    es = -nh / np.linalg.norm(nh)
                    return np.array([es[1], -es[0]])
        return None

    def _takopplett(self, punkt, tak_id=None, bredde=2.4, fronthoyde=1.6, taktype="saltak", vinkel=None, veggtykkelse=0.15,
                   utstikk=0.3, taktykkelse=None, vindu=True, vindu_bredde=None, vindu_hoyde=None, brystning=0.2, _proeve=False):
        if taktype not in TAKTYPER:
            raise ValueError("Taktypen for opplettet må være saltak, pulttak eller flatt")
        bredde, fronthoyde, t, u = float(bredde), float(fronthoyde), float(veggtykkelse), float(utstikk)
        if bredde < 0.8:
            raise ValueError("Opplettet er for smalt (minst 800 mm)")
        if fronthoyde < 0.5:
            raise ValueError("Fronten er for lav (minst 500 mm over takflaten)")
        if not 0.05 <= t <= 0.5:
            raise ValueError("Veggtykkelsen må være mellom 50 og 500 mm")
        if not 0 <= u <= 1.5:
            raise ValueError("Utstikket må være mellom 0 og 1500 mm")
        x, y = float(punkt[0]), float(punkt[1])
        kand = []
        for r in self.f.by_type("IfcRoof"):
            if tak_id and r.GlobalId != tak_id:
                continue
            if uel.get_pset(r, "ViddeArch_Takopplett"):
                continue
            try:
                fl = self._takflate_ved(r, x, y)
            except Exception:
                fl = None
            if fl:
                kand.append((fl, r))
        if not kand:
            raise ValueError("Punktet ligger ikke over et tak – klikk på takflaten der fronten skal stå")
        (p, n), tak = max(kand, key=lambda k: k[0][0][2])
        nh = np.array([n[0], n[1]], float)
        if np.linalg.norm(nh) < 1e-6:
            raise ValueError("Takflaten er flat – et takopplett trenger en skrå takflate")
        tan_a = float(np.linalg.norm(nh) / n[2])
        helning = math.degrees(math.atan(tan_a))
        if helning < 15:
            raise ValueError(f"Takflaten er for slak for et takopplett ({helning:.0f}°; minst 15°)")
        if vinkel is None:
            vinkel = {"saltak": helning, "pulttak": max(3.0, helning / 3), "flatt": 0.0}[taktype]
        vinkel = float(vinkel)
        tan_d = math.tan(math.radians(vinkel)) if taktype != "flatt" else math.tan(math.radians(2.0))
        if taktype == "pulttak" and tan_d >= tan_a - 1e-3:
            raise ValueError("Pulttaket på opplettet må være slakere enn hovedtaket")
        if taktype == "saltak" and not 10 <= vinkel <= 60:
            raise ValueError("Takvinkelen på opplettet må være mellom 10° og 60°")
        es = -nh / np.linalg.norm(nh)          # vannrett, opp langs takflaten
        ex = np.array([es[1], -es[0]])          # vannrett, langs fronten
        F = np.array([x, y], float)
        zp = float(p[2])
        zt = zp + fronthoyde                    # underkant av opplettets tak ved fronten
        d = self.tak_data(tak) if hasattr(self, "tak_data") else None
        tt = float(taktykkelse) if taktykkelse else (float(d["tykkelse"]) if d else 0.3)
        B2 = bredde / 2
        # hovedtakets toppflate som funksjon (alle trekanter én gang) – opplettet følger den også over grater og møner
        import ifcopenshell.geom as _geom
        _st = _geom.settings()
        _st.set("use-world-coords", True)
        _g = _geom.create_shape(_st, tak).geometry
        _v = np.asarray(_g.verts, float).reshape(-1, 3)
        _f = np.asarray(_g.faces, int).reshape(-1, 3)
        _A, _B, _C = _v[_f[:, 0]], _v[_f[:, 1]], _v[_f[:, 2]]
        _n = np.cross(_B - _A, _C - _A)
        _ok = _n[:, 2] / np.maximum(np.linalg.norm(_n, axis=1), 1e-12) > 0.05
        _A, _B, _C = _A[_ok], _B[_ok], _C[_ok]
        _d0 = (_B[:, 0] - _A[:, 0]) * (_C[:, 1] - _A[:, 1]) - (_C[:, 0] - _A[:, 0]) * (_B[:, 1] - _A[:, 1])

        def zm(xx, ss):
            q = F + ex * xx + es * ss
            with np.errstate(divide="ignore", invalid="ignore"):
                l1 = ((_B[:, 0] - q[0]) * (_C[:, 1] - q[1]) - (_C[:, 0] - q[0]) * (_B[:, 1] - q[1])) / _d0
                l2 = ((_C[:, 0] - q[0]) * (_A[:, 1] - q[1]) - (_A[:, 0] - q[0]) * (_C[:, 1] - q[1])) / _d0
            l3 = 1 - l1 - l2
            inne = (np.abs(_d0) > 1e-12) & (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
            if not inne.any():
                return None
            z = l1 * _A[:, 2] + l2 * _B[:, 2] + l3 * _C[:, 2]
            return float(z[inne].max())

        if taktype == "saltak":
            zr = zt + B2 * tan_d

        def zd(xx, ss):  # underkant av opplettets tak
            return zr - abs(xx) * tan_d if taktype == "saltak" else zt + ss * tan_d

        def s_slutt(xx):
            """Der opplettets tak møter hovedtaket (langs fallet), for punktet xx langs fronten."""
            forrige = 0.0
            ss = 0.02
            while ss < 15.0:
                z = zm(xx, ss)
                if z is None:
                    return None
                if z >= zd(xx, ss):
                    lo, hi = forrige, ss
                    for _ in range(24):
                        mid = (lo + hi) / 2
                        zz = zm(xx, mid)
                        if zz is not None and zz >= zd(xx, mid):
                            hi = mid
                        else:
                            lo = mid
                    return hi
                forrige = ss
                ss += 0.02
            return None

        s_bak = s_slutt(0.0)
        s_venstre, s_hoyre = s_slutt(-B2), s_slutt(B2)
        if s_bak is None or s_venstre is None or s_hoyre is None:
            raise _GratFeil()
        s_vange = min(s_venstre, s_hoyre)
        if s_vange <= t + 0.05:
            raise ValueError("Fronten er for lav i forhold til takvinkelen – vangene får ingen lengde")
        if max(s_bak, s_venstre, s_hoyre) > 15:
            raise ValueError("Opplettet blir for dypt – senk fronten eller gjør taket brattere")
        # møtelinjen mellom opplettets tak og hovedtaket, prøvd ut over hele bredden (også utstikket)
        utover = B2 + u
        xs_ = np.linspace(-utover, utover, 25)
        mote = []
        for xx in xs_:
            sx = s_slutt(float(xx))
            if sx is None:
                if abs(xx) <= B2 + 1e-9:
                    raise _GratFeil()
                sx = s_hoyre if xx > 0 else s_venstre  # utstikket over en grat: takfoten slutter ved vangen
            mote.append((float(xx), sx))
        if taktype == "saltak":
            mote = sorted(set(mote + [(0.0, s_bak)]))
        mote_inne = [(xx, sx) for xx, sx in mote if -B2 - 1e-9 <= xx <= B2 + 1e-9]
        mote_inne = sorted(set(mote_inne + [(-B2, s_venstre), (B2, s_hoyre)]))
        e = uel.get_container(tak)
        vb = float(vindu_bredde) if vindu_bredde else max(0.5, bredde - 2 * t - 0.4)
        vh = float(vindu_hoyde) if vindu_hoyde else max(0.4, fronthoyde - float(brystning) - 0.15)
        if vindu and (vb > bredde - 2 * t - 0.05 or vh + float(brystning) > fronthoyde - 0.05):
            raise ValueError("Vinduet er for stort for fronten på opplettet")

        if _proeve:
            return True

        def W(xx, ss, zz):  # opplettets koordinater (langs front, opp langs taket, høyde) -> verden (meter)
            q = F + ex * xx + es * ss
            return np.array([q[0], q[1], zz], float)

        def fn():
            from ifcopenshell.util.shape_builder import ShapeBuilder
            sb = ShapeBuilder(self.f)
            P = self.tilp
            deler = []

            def solid_i_plan(navn, klasse, pts3, retning, dybde, materiale, kategori, farge, predef=None):
                """Ekstruderer en plan mangekant (3D-punkter i meter) langs retning (enhetsvektor) med dybde."""
                pts3 = [np.asarray(q, float) for q in pts3]
                o = pts3[0]
                ax = pts3[1] - pts3[0]
                ax /= np.linalg.norm(ax)
                nz = np.asarray(retning, float)
                ay = np.cross(nz, ax)
                prof = [(float((q - o) @ ax), float((q - o) @ ay)) for q in pts3]
                el = API("root.create_entity", self.f, ifc_class=klasse, name=navn, predefined_type=predef)
                kurve = sb.polyline([(P(a), P(b)) for a, b in prof], closed=True)
                solid = sb.extrude(kurve, magnitude=P(dybde))
                API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [solid]))
                Mx = np.eye(4)
                Mx[:3, 0], Mx[:3, 1], Mx[:3, 2], Mx[:3, 3] = ax, ay, nz, o
                self._plasser_si(el, Mx)
                if e is not None:
                    API("spatial.assign_container", self.f, relating_structure=e, products=[el])
                self._sett_materiale(el, materiale, kategori, farge)
                self._pset(el, "ViddeArch_Takopplett", {"Del": navn, "Tak": tak.GlobalId})
                deler.append(el)
                return el
            opp = np.array([0.0, 0.0, 1.0])
            ex3, es3 = np.array([ex[0], ex[1], 0.0]), np.array([es[0], es[1], 0.0])
            kl = ("Kledning", "wood", (0.86, 0.80, 0.68))
            # frontveggen (utsiden i s = 0, tykkelsen innover); på saltak med gavltopp
            front = [W(-B2, 0, zp), W(B2, 0, zp), W(B2, 0, zt)]
            front += [W(0, 0, zt + B2 * tan_d)] if taktype == "saltak" else []
            front += [W(-B2, 0, zt)]
            fv = solid_i_plan("Front", "IfcWall", front, es3, t, *kl)
            # vangene: følger takflaten nederst og opplettets tak øverst
            for side in (-1, 1):
                xs = side * B2
                # vangen butter mot innsiden av fronten (ingen overlapp i hjørnet; 1 mm fuge); underkanten følger
                # hovedtaket (også over en grat), overkanten følger opplettets tak
                s0 = t + 0.001
                se = s_hoyre if side > 0 else s_venstre
                bunn = [W(xs, ss, zm(xs, ss)) for ss in list(np.arange(s0, se, 0.1)) + [se] if zm(xs, ss) is not None]
                vange = bunn + [W(xs, s0, zd(xs, s0))]
                retn = -side * ex3  # tykkelsen innover
                solid_i_plan("Vange " + ("venstre" if side < 0 else "høyre"), "IfcWall", vange, retn, t, *kl)
            # opplettets tak (bunnflaten hviler på veggene, tykkelse tt oppover langs normalen)
            tk = ("Takstein", "ceramic", (0.42, 0.25, 0.2))
            def flate(pts):
                pts = [np.asarray(q, float) for q in pts]
                nv = np.zeros(3)
                for k in range(len(pts)):  # Newells metode
                    a_, b_ = pts[k], pts[(k + 1) % len(pts)]
                    nv += np.array([(a_[1] - b_[1]) * (a_[2] + b_[2]), (a_[2] - b_[2]) * (a_[0] + b_[0]), (a_[0] - b_[0]) * (a_[1] + b_[1])])
                nv /= np.linalg.norm(nv)
                if nv[2] < 0:
                    nv, pts = -nv, pts[::-1]
                return pts, nv
            if taktype == "saltak":
                for side in (-1, 1):
                    xe = side * (B2 + u)
                    z_e = zt - u * tan_d
                    bak = [(xx, sx) for xx, sx in mote if (xx * side) >= -1e-9]
                    bak = sorted(bak, key=lambda q: abs(q[0]), reverse=True)
                    pts = [W(0, -u, zr), W(xe, -u, z_e)] + [W(xx, sx, zd(xx, sx)) for xx, sx in bak]
                    pts, nvec = flate(pts)
                    solid_i_plan("Tak " + ("venstre" if side < 0 else "høyre"), "IfcRoof", pts, nvec, tt, *tk)
            else:
                z_f = zt - u * tan_d
                bak = sorted(mote, key=lambda q: -q[0])
                pts = [W(-B2 - u, -u, z_f), W(B2 + u, -u, z_f)] + [W(xx, sx, zd(xx, sx)) for xx, sx in bak]
                pts, nvec = flate(pts)
                solid_i_plan("Tak", "IfcRoof", pts, nvec, tt, *tk)
            # åpning i hovedtaket under opplettet (loddrett prisme)
            hull = [(-B2, 0), (B2, 0)] + [(xx, sx) for xx, sx in sorted(mote_inne, key=lambda q: -q[0])]
            z0 = zp - tt * 3 - 0.5
            ap = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Åpning takopplett")
            kurve = sb.polyline([(P(a), P(b)) for a, b in hull], closed=True)
            solid = sb.extrude(kurve, magnitude=P(max(zd(xx, sx) for xx, sx in mote) + 1.0 - z0 + (B2 * tan_d if taktype == "saltak" else 0.0)))
            API("geometry.assign_representation", self.f, product=ap, representation=sb.get_representation(self.body, [solid]))
            Mo = np.eye(4)
            Mo[:3, 0], Mo[:3, 1], Mo[:3, 2], Mo[:3, 3] = ex3, es3, opp, W(0, 0, z0)
            self._plasser_si(ap, Mo)
            API("feature.add_feature", self.f, feature=ap, element=tak)
            # vindu i fronten
            if vindu:
                hv = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Åpning vindu takopplett")
                k2 = sb.rectangle(size=(P(vb), P(vh)))
                s2 = sb.extrude(k2, magnitude=P(t + 0.1))
                API("geometry.assign_representation", self.f, product=hv, representation=sb.get_representation(self.body, [s2]))
                Mv = np.eye(4)
                # høyrehånds ramme: x langs fronten, y opp, z ut av fronten (åpningen ekstruderes fra innsiden og ut)
                Mv[:3, 0], Mv[:3, 1], Mv[:3, 2], Mv[:3, 3] = ex3, opp, -es3, W(-vb / 2, t + 0.05, zp + float(brystning))
                self._plasser_si(hv, Mv)
                API("feature.add_feature", self.f, feature=hv, element=fv)
                vi = API("root.create_entity", self.f, ifc_class="IfcWindow", name="Vindu takopplett")
                r = API("geometry.add_window_representation", self.f, context=self.body, overall_height=P(vh), overall_width=P(vb),
                        partition_type="SINGLE_PANEL", panel_properties=[{}])
                try:
                    self._stil_aapning(r, False)
                except Exception:
                    pass
                API("geometry.assign_representation", self.f, product=vi, representation=r)
                vi.OverallHeight, vi.OverallWidth = P(vh), P(vb)
                if hasattr(vi, "PredefinedType"):
                    vi.PredefinedType = "WINDOW"
                dyb = min(0.1, t)
                Mw = np.eye(4)
                Mw[:3, 0], Mw[:3, 1], Mw[:3, 2], Mw[:3, 3] = ex3, es3, opp, W(-vb / 2, (t - dyb) / 2, zp + float(brystning))
                self._plasser_si(vi, Mw)
                if e is not None:
                    API("spatial.assign_container", self.f, relating_structure=e, products=[vi])
                API("feature.add_filling", self.f, opening=hv, element=vi)
                self._pset(vi, "Pset_WindowCommon", {"IsExternal": True})
                deler.append(vi)
            g = API("root.create_entity", self.f, ifc_class="IfcGroup", name="Takopplett")
            API("group.assign_group", self.f, products=deler, group=g)
            self._pset(g, "ViddeArch_Takopplett", {"Taktype": taktype, "Bredde": bredde, "Fronthoyde": fronthoyde, "Vinkel": vinkel,
                                                    "Punkt": f"{x:.4f},{y:.4f}", "Tak": tak.GlobalId, "Aapning": ap.GlobalId, "Veggtykkelse": t,
                                                    "Utstikk": u, "Vindu": bool(vindu), "VinduBredde": vb, "VinduHoyde": vh, "Brystning": float(brystning)})
            ids = {x.GlobalId for x in deler} | {tak.GlobalId}
            # trevirke i opplettet når hovedtaket har sperrer (eller sperresjikt med automatisk trevirke)
            try:
                if (self._sperrer_for(tak.GlobalId) or (self.rammeverk_innstillinger()["auto"] and self._sperresjikt(tak) is not None)):
                    ids |= self._bygg_opplettsverk(g)
            except Exception:
                pass
            return {"id": g.GlobalId, "deler": [x.GlobalId for x in deler], "dybde": round(s_bak, 3), "vinkel": round(vinkel, 1)}, ids
        return self.kjor(fn)

    # ---------- endre og slette ----------
    def _opplett_gruppe(self, gid):
        try:
            el = self.f.by_guid(gid)
        except RuntimeError:
            return None
        if el.is_a("IfcGroup") and uel.get_pset(el, "ViddeArch_Takopplett"):
            return el
        for rel in getattr(el, "HasAssignments", []) or []:
            if rel.is_a("IfcRelAssignsToGroup") and uel.get_pset(rel.RelatingGroup, "ViddeArch_Takopplett"):
                return rel.RelatingGroup
        return None

    def takopplett_data(self, gid):
        g = self._opplett_gruppe(gid)
        if g is None:
            return None
        d = uel.get_pset(g, "ViddeArch_Takopplett") or {}
        return {"gruppe": g.GlobalId, "taktype": d.get("Taktype"), "bredde": d.get("Bredde"), "fronthoyde": d.get("Fronthoyde"),
                "vinkel": d.get("Vinkel"), "utstikk": d.get("Utstikk"), "vindu": d.get("Vindu", True), "vinduBredde": d.get("VinduBredde"),
                "vinduHoyde": d.get("VinduHoyde"), "brystning": d.get("Brystning"),
                "trevirke": self.opplettsverk_data(g.GlobalId) if hasattr(self, "opplettsverk_data") else None}

    def _fjern_opplett(self, g):
        d = uel.get_pset(g, "ViddeArch_Takopplett") or {}
        berort = set()
        deler = []
        for rel in getattr(g, "IsGroupedBy", []) or []:
            deler += list(rel.RelatedObjects)
        fjernet = set()
        for el in deler:
            berort.add(el.GlobalId)
            for rel in list(getattr(el, "HasOpenings", []) or []):
                ap = rel.RelatedOpeningElement
                for fr in list(ap.HasFillings or []):
                    fyll = fr.RelatedBuildingElement
                    berort.add(fyll.GlobalId)
                    fjernet.add(fyll.id())
                    API("root.remove_product", self.f, product=fyll)
                API("root.remove_product", self.f, product=ap)
        for el in deler:
            if el.id() in fjernet:
                continue  # vinduet er allerede fjernet sammen med åpningen sin
            API("root.remove_product", self.f, product=el)
        if d.get("Aapning"):
            try:
                API("root.remove_product", self.f, product=self.f.by_guid(d["Aapning"]))
            except Exception:
                pass
        if d.get("Tak"):
            berort.add(d["Tak"])
        try:
            berort |= self._fjern_opplettsverk(g.GlobalId)
        except Exception:
            pass
        API("group.remove_group", self.f, group=g)
        return berort

    def endre_takopplett(self, gid, **endring):
        g = self._opplett_gruppe(gid)
        if g is None:
            raise ValueError("Fant ikke takopplettet")
        d = uel.get_pset(g, "ViddeArch_Takopplett") or {}
        try:
            px, py = map(float, (d.get("Punkt") or "").split(","))
        except ValueError:
            raise ValueError("Takopplettet mangler plassering – slett det og sett det inn på nytt") from None
        a = {"bredde": d.get("Bredde"), "fronthoyde": d.get("Fronthoyde"), "taktype": d.get("Taktype"), "vinkel": d.get("Vinkel"),
             "veggtykkelse": d.get("Veggtykkelse") or 0.15, "utstikk": d.get("Utstikk") if d.get("Utstikk") is not None else 0.3,
             "vindu": d.get("Vindu", True), "vindu_bredde": d.get("VinduBredde"), "vindu_hoyde": d.get("VinduHoyde"), "brystning": d.get("Brystning") or 0.2}
        endret_type = "taktype" in endring and endring["taktype"] != a["taktype"]
        a.update({k: v for k, v in endring.items() if v is not None and k in a})
        if endret_type and "vinkel" not in endring:
            a["vinkel"] = None  # ny taktype får sin vanlige vinkel
        if ("bredde" in endring or "fronthoyde" in endring) and "vindu_bredde" not in endring:
            a["vindu_bredde"] = a["vindu_hoyde"] = None  # vinduet følger fronten
        tak = d.get("Tak")

        def fn():
            berort = self._fjern_opplett(g)
            res, b2 = self.takopplett([px, py], tak, a["bredde"], a["fronthoyde"], a["taktype"], a["vinkel"], a["veggtykkelse"], a["utstikk"],
                                      None, a["vindu"], a["vindu_bredde"], a["vindu_hoyde"], a["brystning"])
            return res, berort | set(b2)
        return self.kjor(fn)

    def slett_takopplett(self, gid):
        g = self._opplett_gruppe(gid)
        if g is None:
            raise ValueError("Fant ikke takopplettet")

        def fn():
            return {"slettet": g.GlobalId}, self._fjern_opplett(g)
        return self.kjor(fn)
