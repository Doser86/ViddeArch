"""Regelkontroll med grenseverdier (ikke tekst fra forskriftene): Norge etter vanlige verdier fra TEK17-veiledningen og
byggforsk-praksis, USA etter vanlige verdier fra IRC (boliger). Regelsettet velges automatisk etter enhetssystemet
(fot og tommer = USA), eller fast i prosjektet. Resultatene vises i Veilederen med delene som er berørt.
Verdiene er veiledende – den som prosjekterer har ansvaret for å kontrollere mot gjeldende regler."""
import math

import numpy as np
import ifcopenshell.util.element as uel

# grønne tak (grader): vanlige verdier fra produsenter og takguider
GRONT = {"torv_min": 20, "torv_maks": 30, "sedum_skli": 15}

REGELSETT = {
    "norge": {"navn": "Norge (TEK17-veiledning)", "opptrinn_maks": 0.20, "inntrinn_min": 0.22, "formel": (0.60, 0.65), "trappbredde": 0.90,
              "rekkverk": 1.00, "romhoyde": 2.40, "dorbredde": 0.86, "terskel": 0.025, "rampe": 1 / 20, "dor_karm": 0.10, "dagslys": 0.10,
              "trapprekkverk": 0.90, "rekkverk_trapp_fra": 0.5, "romning": {"h": 0.60, "b": 0.50, "sum": 1.50, "areal": None, "brystning": 1.00}},
    "usa": {"navn": "USA (IRC, boliger)", "opptrinn_maks": 0.197, "inntrinn_min": 0.254, "formel": None, "trappbredde": 0.914,
            "rekkverk": 0.914, "romhoyde": 2.134, "dorbredde": 0.813, "terskel": 0.013, "rampe": 1 / 12, "dor_karm": 0.09, "dagslys": 0.08,
            "trapprekkverk": 0.864, "rekkverk_trapp_fra": 0.6, "romning": {"h": 0.61, "b": 0.508, "sum": None, "areal": 0.53, "brystning": 1.118}},
}
SOVEROM = ("soverom", "sov", "bedroom")
OPPHOLD = ("stue", "kjøkken", "kjokken", "soverom", "sov", "arbeidsrom", "kontor", "living", "kitchen", "bedroom", "office", "spisestue")


class Regelkontroll:
    def regelsett(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Regler") or {}
        valg = d.get("Regelsett") or "auto"
        if valg == "auto":
            valg = "usa" if getattr(self, "enhetssystem", lambda: "metrisk")() == "imperial" else "norge"
        return valg

    def regelkontroll(self):
        rs = REGELSETT[self.regelsett()]
        funn = []

        def legg(id_, tekst, ids, verdi=None):
            funn.append({"id": id_, "tekst": tekst, "ids": ids, "verdi": verdi, "regelsett": rs["navn"]})

        # trapper: opptrinn, inntrinn, trappeformel og bredde
        for el in self.f.by_type("IfcStair"):
            d = uel.get_pset(el, "ViddeArch_Trapp") or {}
            if not d.get("Punkter"):
                continue
            try:
                pts = [np.array([float(a) for a in q.split(",")]) for q in d["Punkter"].split(";")]
                b = float(d.get("Bredde") or 1.0)
                lop, ekte, n, r = self._trapp_oppsett(pts, b, float(d.get("Hoyde") or 3.0), float(d.get("MaksOpptrinn") or 0.19), int(d.get("Vendetrinn") or 0))
                g = min(x["g"] for x in ekte)
            except Exception:
                continue
            if r > rs["opptrinn_maks"] + 1e-4:
                legg("trapp-opptrinn", f"Opptrinnet er {round(r * 1000)} mm (høyst {round(rs['opptrinn_maks'] * 1000)} mm)", [el.GlobalId], r)
            if g < rs["inntrinn_min"] - 1e-4:
                legg("trapp-inntrinn", f"Inntrinnet er {round(g * 1000)} mm (minst {round(rs['inntrinn_min'] * 1000)} mm)", [el.GlobalId], g)
            if rs["formel"] and not rs["formel"][0] - 1e-4 <= 2 * r + g <= rs["formel"][1] + 1e-4:
                legg("trapp-formel", f"2 × opptrinn + inntrinn er {round((2 * r + g) * 1000)} mm (vanlig {round(rs['formel'][0] * 1000)}–{round(rs['formel'][1] * 1000)} mm)", [el.GlobalId])
            if b < rs["trappbredde"] - 1e-4:
                legg("trapp-bredde", f"Trappen er {round(b * 1000)} mm bred (minst {round(rs['trappbredde'] * 1000)} mm)", [el.GlobalId], b)
            rv = self.trapperekkverk_data(el) if hasattr(self, "trapperekkverk_data") else None
            if rv is None and float(d.get("Hoyde") or 3.0) > rs["rekkverk_trapp_fra"]:
                legg("trapp-rekkverk", "Trappen har ikke rekkverk eller håndløper (velg trappen → Rekkverk på trappen)", [el.GlobalId])
            elif rv is not None and rv["hoyde"] < rs["trapprekkverk"] - 1e-4:
                legg("trapp-rekkverkhoyde", f"Rekkverket på trappen er {round(rv['hoyde'] * 1000)} mm (minst {round(rs['trapprekkverk'] * 1000)} mm over inntrinnsforkanten)", [el.GlobalId], rv["hoyde"])
        # rekkverk
        for el in self.f.by_type("IfcRailing"):
            if uel.get_pset(el, "ViddeArch_Trapperekkverk"):
                continue  # rekkverk på trapp kontrolleres med trappen
            d = self.rekkverk_data(el) if hasattr(self, "rekkverk_data") else None
            if d and d["hoyde"] < rs["rekkverk"] - 1e-4:
                legg("rekkverk-hoyde", f"Rekkverket er {round(d['hoyde'] * 1000)} mm høyt (minst {round(rs['rekkverk'] * 1000)} mm)", [el.GlobalId], d["hoyde"])
        # dører: fri bredde anslått som bredden minus karm
        smale = []
        for el in self.f.by_type("IfcDoor"):
            if el.OverallWidth:
                fri = self.tilm(el.OverallWidth) - rs["dor_karm"]
                if fri < rs["dorbredde"] - 1e-4:
                    smale.append(el.GlobalId)
        if smale:
            legg("dor-bredde", f"{len(smale)} dører har fri bredde under {round(rs['dorbredde'] * 1000)} mm (anslått bredde minus karm)", smale)
        # rom: høyde og dagslys for oppholdsrom
        lave, morke, uten_romning = [], [], []
        for sp in self.f.by_type("IfcSpace"):
            navn = f"{sp.LongName or ''} {sp.Name or ''}".lower()
            if not any(o in navn for o in OPPHOLD):
                continue
            try:
                poly, kote, H = self._rom_polygon(sp)
            except Exception:
                continue
            if poly is None or poly.is_empty:
                continue
            if H and H < rs["romhoyde"] - 1e-4:
                lave.append(sp.GlobalId)
            # vinduer i veggene rundt rommet
            glass = 0.0
            romning = False
            sov = any(o in navn for o in SOVEROM)
            kant = poly.buffer(0.45).difference(poly.buffer(-0.05))
            from shapely.geometry import Point
            for w in self.f.by_type("IfcWindow"):
                try:
                    V = self._mesh(w)[0]
                except Exception:
                    continue
                c = V.mean(0)
                if abs(c[2] - kote) > (H or 3) + 0.5:
                    continue
                if kant.contains(Point(float(c[0]), float(c[1]))) and w.OverallWidth and w.OverallHeight:
                    glass += self.tilm(w.OverallWidth) * self.tilm(w.OverallHeight) * 0.7  # lysflaten er ca. 70 % av karmåpningen
                    if sov:
                        # fri åpning anslått som karmåpningen minus 100 mm karm/ramme hver vei; brystning fra gulvet
                        rk = rs["romning"]
                        fb, fh = self.tilm(w.OverallWidth) - 0.1, self.tilm(w.OverallHeight) - 0.1
                        br = float(V[:, 2].min()) - kote + 0.05
                        ok = fb >= rk["b"] - 1e-4 and fh >= rk["h"] - 1e-4 and br <= rk["brystning"] + 0.02
                        if rk["sum"] and fb + fh < rk["sum"] - 1e-4:
                            ok = False
                        if rk["areal"] and fb * fh < rk["areal"] - 1e-4:
                            ok = False
                        romning = romning or ok
            if poly.area > 1 and glass < rs["dagslys"] * poly.area:
                morke.append(sp.GlobalId)
            if sov and not romning:
                uten_romning.append(sp.GlobalId)
        if lave:
            legg("rom-hoyde", f"{len(lave)} oppholdsrom er lavere enn {round(rs['romhoyde'] * 1000)} mm", lave)
        if morke:
            legg("rom-dagslys", f"{len(morke)} oppholdsrom har lysflate under {round(rs['dagslys'] * 100)} % av gulvarealet", morke)
        if uten_romning:
            rk = rs["romning"]
            krav = f"fri åpning minst {round(rk['h'] * 1000)} × {round(rk['b'] * 1000)} mm" + (f", høyde + bredde minst {round(rk['sum'] * 1000)} mm" if rk["sum"] else "") + \
                (f", minst {rk['areal']:.2f} m²".replace(".", ",") if rk["areal"] else "") + f", underkant høyst {round(rk['brystning'] * 1000)} mm over gulvet"
            legg("rom-romning", f"{len(uten_romning)} soverom mangler vindu som kan brukes til rømning ({krav})", uten_romning)
        # universell utforming: terskelfrie dører og stigning på ramper
        hoye = [d.GlobalId for d in self.f.by_type("IfcDoor") if float((uel.get_pset(d, "ViddeArch_Aapning") or {}).get("Terskel") or 0) > rs["terskel"] + 1e-6]
        if hoye:
            legg("dor-terskel", f"{len(hoye)} dører har terskel over {round(rs['terskel'] * 1000)} mm (ikke terskelfri)", hoye)
        bratte = []
        for r in self.f.by_type("IfcRamp"):
            sl = (uel.get_pset(r, "Pset_RampCommon") or {}).get("RequiredSlope")
            if sl is not None and math.tan(float(sl)) > rs["rampe"] + 1e-6:
                bratte.append(r.GlobalId)
        if bratte:
            legg("rampe-stigning", f"{len(bratte)} ramper er brattere enn 1:{round(1 / rs['rampe'])}", bratte)
        # grønne tak: helning og skliforhindring (vanlige produsentverdier, gjelder ikke som krav)
        slake, bratte_t, bratte_s = [], [], []
        for tak in self.f.by_type("IfcRoof"):
            g = self.gront_tak(tak) if hasattr(self, "gront_tak") else None
            td = self.tak_data(tak) if g and hasattr(self, "tak_data") else None
            if not g or not td or td.get("taktype") == "flatt":
                continue
            v = float(td["vinkel"])
            if g["art"] == "torv" and v < GRONT["torv_min"] - 1e-6:
                slake.append(tak.GlobalId)
            elif g["art"] == "torv" and v > GRONT["torv_maks"] + 1e-6:
                bratte_t.append(tak.GlobalId)
            elif g["art"] == "sedum" and v > GRONT["sedum_skli"] + 1e-6:
                bratte_s.append(tak.GlobalId)
        if slake:
            legg("tak-torv-slak", f"{len(slake)} torvtak er slakere enn {GRONT['torv_min']}° (vanlig anbefalt minste takvinkel for torvtak)", slake)
        if bratte_t:
            legg("tak-torv-bratt", f"{len(bratte_t)} torvtak er brattere enn {GRONT['torv_maks']}° og trenger avlastningsrammer eller annen skliforhindring", bratte_t)
        if bratte_s:
            legg("tak-sedum-bratt", f"{len(bratte_s)} sedumtak er brattere enn {GRONT['sedum_skli']}°: vurder skliforhindring", bratte_s)
        # bjelkelag: lange spenn for dimensjonen (tommelfingerregel for C24 c/c 600 i bolig: spenn ≈ 20 × bjelkehøyden)
        lange = []
        for a in self.f.by_type("IfcElementAssembly"):
            d = uel.get_pset(a, "ViddeArch_Bjelkelag") or {}
            if not d.get("Dekke"):
                continue
            try:
                h = float(str(d.get("Dimensjon", "")).split("×")[1]) / 1000
            except Exception:
                continue
            cc = float(d.get("Cc") or 0.6)
            maks = 20 * h * (0.6 / cc) ** 0.33
            spenn = 0.0
            for rel in getattr(a, "IsDecomposedBy", []) or []:
                for m in rel.RelatedObjects:
                    if m.Name == "Bjelke":
                        q = (uel.get_pset(m, "Qto_MemberBaseQuantities") or {}).get("Length")
                        if q:
                            spenn = max(spenn, self.tilm(q))
            if spenn > maks + 0.05:
                lange.append(d["Dekke"])
        # sperrer: lange sperrer for dimensjonen (tommelfingerregel: skrå lengde ≈ 22 × sperrehøyden ved c/c 600)
        lange_s = []
        for a in self.f.by_type("IfcElementAssembly"):
            d = uel.get_pset(a, "ViddeArch_Sperrer") or {}
            if not d.get("Tak") or "Sperrer" not in d:
                continue
            try:
                h = float(str(d.get("Dimensjon", "")).split("×")[1]) / 1000
            except Exception:
                continue
            maks = 22 * h * (0.6 / float(d.get("Cc") or 0.6)) ** 0.33
            lengst = 0.0
            for rel in getattr(a, "IsDecomposedBy", []) or []:
                for m in rel.RelatedObjects:
                    if m.Name == "Sperre":
                        q = (uel.get_pset(m, "Qto_MemberBaseQuantities") or {}).get("Length")
                        if q:
                            lengst = max(lengst, self.tilm(q))
            if lengst > maks + 0.05:
                lange_s.append(d["Tak"])
        # stendere i bærende vegger og yttervegger: høye stendere for dimensjonen (tommelfingerregel: lengde ≈ 30 × stenderdybden)
        hoye = []
        for a in self.f.by_type("IfcElementAssembly"):
            d = uel.get_pset(a, "ViddeArch_Stenderverk") or {}
            if not d.get("Vegg") or "Stendere" not in d:
                continue
            try:
                h = float(str(d.get("Dimensjon", "")).split("×")[1]) / 1000
            except Exception:
                continue
            lengst = 0.0
            for rel in getattr(a, "IsDecomposedBy", []) or []:
                for m in rel.RelatedObjects:
                    if m.Name == "Stender":
                        q = (uel.get_pset(m, "Qto_MemberBaseQuantities") or {}).get("Length")
                        if q:
                            lengst = max(lengst, self.tilm(q))
            if lengst > 30 * h + 0.05:
                try:
                    w = self.f.by_guid(d["Vegg"])
                except Exception:
                    continue
                wc = uel.get_pset(w, "Pset_WallCommon") or {}
                ty = uel.get_type(w)
                tn = (ty.Name or "") if ty else ""
                if wc.get("LoadBearing") or wc.get("IsExternal") or tn.startswith(("Yttervegg", "Bærevegg")):
                    hoye.append(d["Vegg"])
        # dører og vinduer som stikker opp over veggens overkant (typisk i en gavl eller under et skrått tak)
        over = []
        try:
            import ifcopenshell.util.placement as _upl
            for w in self.f.by_type("IfcWall"):
                la = list(self._aapninger_i_vegg(w)) if hasattr(self, "_aapninger_i_vegg") else []
                if not la:
                    continue
                m = _upl.get_local_placement(w.ObjectPlacement)
                O = m[:3, 3] * self.skala
                X = m[:3, 0] / np.linalg.norm(m[:3, 0])
                ak = self._akse_c(w)
                if ak is None:
                    continue
                L, H = float(ak[2]), float(self._vegg_hoyde(w))
                prof = self._topprofil(w, O, X, L, H)
                topp = prof[0] if prof else (lambda _x: H)
                for el, a0, a1 in la:
                    try:
                        _v, _mid, _bb, h, br = self._aapning_data(el)
                    except Exception:
                        continue
                    lok = min(topp(max(0.0, a0 - 0.05)), topp(min(L, a1 + 0.05)))
                    if br + h > lok + 0.01:
                        over.append(el.GlobalId)
        except Exception:
            over = []
        if over:
            legg("aapning-over-topp", f"{len(over)} dører/vinduer går over veggens overkant – senk dem eller gjør dem lavere, så det blir plass til overligger og toppsvill", over)
        if hoye:
            legg("stender-hoyde", f"{len(hoye)} vegger har høyere stendere enn vanlig for dimensjonen (ca. 30 × stenderdybden) – kontroller knekking med statiker eller velg større dimensjon", hoye)
        if lange_s:
            legg("sperre-spenn", f"{len(lange_s)} tak har lengre sperrer enn vanlig for dimensjonen (ca. 22 × sperrehøyden ved c/c 600) – kontroller med spenntabell, snølast eller statiker", lange_s)
        if lange:
            legg("bjelke-spenn", f"{len(lange)} bjelkelag har lengre spenn enn vanlig for dimensjonen (ca. 20 × bjelkehøyden ved c/c 600) – kontroller med spenntabell eller statiker", lange)
        return {"regelsett": rs["navn"], "funn": funn}

    def sett_regelsett(self, valg):
        if valg not in ("auto", "norge", "usa"):
            raise ValueError("Ukjent regelsett")

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Regler", {"Regelsett": valg})
            return {"regelsett": self.regelsett()}, set()
        return self.kjor(fn)[0]
