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


class Takopplett:
    def takopplett(self, punkt, tak_id=None, bredde=2.4, fronthoyde=1.6, taktype="saltak", vinkel=None, veggtykkelse=0.15,
                   utstikk=0.3, taktykkelse=None, vindu=True, vindu_bredde=None, vindu_hoyde=None, brystning=0.2):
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
        if taktype == "saltak":
            zr = zt + B2 * tan_d
            s_bak = (zr - zp) / tan_a
            s_vange = fronthoyde / tan_a
        else:
            s_bak = fronthoyde / (tan_a - tan_d)
            s_vange = s_bak
        if s_vange <= t + 0.05:
            raise ValueError("Fronten er for lav i forhold til takvinkelen – vangene får ingen lengde")
        if s_bak > 15:
            raise ValueError("Opplettet blir for dypt – senk fronten eller gjør taket brattere")
        # hele opplettet må stå på samme takflate (over en grat eller et møne blir vangene feil)
        for xx in (-B2, 0.0, B2):
            for ss in (0.05, s_bak * 0.5, s_bak - 0.05):
                q = F + ex * xx + es * ss
                try:
                    fl2 = self._takflate_ved(tak, float(q[0]), float(q[1]))
                except Exception:
                    fl2 = None
                if fl2 is None or float(np.dot(np.asarray(fl2[1], float) / np.linalg.norm(fl2[1]), np.asarray(n, float) / np.linalg.norm(n))) < 0.999:
                    raise ValueError("Opplettet går over en grat, et møne eller utenfor taket – flytt det inn på én takflate eller gjør det smalere/lavere")
        e = uel.get_container(tak)
        vb = float(vindu_bredde) if vindu_bredde else max(0.5, bredde - 2 * t - 0.4)
        vh = float(vindu_hoyde) if vindu_hoyde else max(0.4, fronthoyde - float(brystning) - 0.15)
        if vindu and (vb > bredde - 2 * t - 0.05 or vh + float(brystning) > fronthoyde - 0.05):
            raise ValueError("Vinduet er for stort for fronten på opplettet")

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
                # vangen butter mot innsiden av fronten (ingen overlapp i hjørnet; 1 mm fuge)
                s0 = t + 0.001
                if taktype == "saltak":
                    vange = [W(xs, s0, zp + s0 * tan_a), W(xs, s_vange, zt), W(xs, s0, zt)]
                else:
                    vange = [W(xs, s0, zp + s0 * tan_a), W(xs, s_bak, zp + s_bak * tan_a), W(xs, s0, zt + s0 * tan_d)]
                retn = -side * ex3  # tykkelsen innover
                solid_i_plan("Vange " + ("venstre" if side < 0 else "høyre"), "IfcWall", vange, retn, t, *kl)
            # opplettets tak (bunnflaten hviler på veggene, tykkelse tt oppover langs normalen)
            tk = ("Takstein", "ceramic", (0.42, 0.25, 0.2))
            if taktype == "saltak":
                for side in (-1, 1):
                    xe = side * (B2 + u)
                    z_e = zt - u * tan_d
                    s_e = (z_e - zp) / tan_a
                    pts = [W(0, -u, zr), W(xe, -u, z_e), W(xe, s_e, z_e), W(0, s_bak, zr)]
                    if side > 0:
                        pts = [pts[0], pts[3], pts[2], pts[1]]
                    nvec = np.cross(pts[1] - pts[0], pts[3] - pts[0])
                    nvec /= np.linalg.norm(nvec)
                    if nvec[2] < 0:
                        nvec = -nvec
                        pts = [pts[0], pts[3], pts[2], pts[1]]
                    solid_i_plan("Tak " + ("venstre" if side < 0 else "høyre"), "IfcRoof", pts, nvec, tt, *tk)
            else:
                z_f = zt - u * tan_d
                pts = [W(-B2 - u, -u, z_f), W(B2 + u, -u, z_f), W(B2 + u, s_bak, zt + s_bak * tan_d), W(-B2 - u, s_bak, zt + s_bak * tan_d)]
                nvec = np.cross(pts[1] - pts[0], pts[3] - pts[0])
                nvec /= np.linalg.norm(nvec)
                if nvec[2] < 0:
                    nvec = -nvec
                    pts = [pts[0], pts[3], pts[2], pts[1]]
                solid_i_plan("Tak", "IfcRoof", pts, nvec, tt, *tk)
            # åpning i hovedtaket under opplettet (loddrett prisme)
            if taktype == "saltak":
                hull = [(-B2, 0), (B2, 0), (B2, s_vange), (0, s_bak), (-B2, s_vange)]
            else:
                hull = [(-B2, 0), (B2, 0), (B2, s_bak), (-B2, s_bak)]
            z0 = zp - tt * 3 - 0.5
            ap = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Åpning takopplett")
            kurve = sb.polyline([(P(a), P(b)) for a, b in hull], closed=True)
            solid = sb.extrude(kurve, magnitude=P((zr if taktype == "saltak" else zt + s_bak * tan_d) - z0 + 1.0))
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
                "vinduHoyde": d.get("VinduHoyde"), "brystning": d.get("Brystning")}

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
