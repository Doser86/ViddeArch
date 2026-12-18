# ViddeArch – takutstyr: snøfangere langs takfoten, stigetrinn opp til pipa (feieradkomst) med plattform, og
# gesims/kassebord under takutstikket, og torvlist (torvstokk) med torvtakkroker langs takfoten på torv- og sedumtak. Delene følger takets kanter og helning og gir mengder (løpemeter og antall).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_Takutstyr"


class Takutstyr:
    # ---------- felles ----------
    def _takutstyr_for(self, tak_guid, art):
        return [el for el in self.f.by_type("IfcElement") if (uel.get_pset(el, PSET) or {}).get("Tak") == tak_guid and (uel.get_pset(el, PSET) or {}).get("Art") == art]

    def _fjern_takutstyr(self, tak, art):
        b = []
        for el in self._takutstyr_for(tak.GlobalId, art):
            b.append(el.GlobalId)
            API("root.remove_product", self.f, product=el)
        return b

    def takutstyr_data(self, tak):
        ut = {}
        for art in ("snofanger", "stigetrinn", "kassebord", "torvlist"):
            el = self._takutstyr_for(tak.GlobalId, art)
            if el:
                d = {k: v for k, v in (uel.get_pset(el[0], PSET) or {}).items() if k not in ("id", "Tak", "Art")}
                ut[art] = d
        return ut

    def _boks_item(self, sentrum, x, y, lx, ly, lz):
        """Boks med sentrum på undersiden i `sentrum`, lokale akser x (lengde lx), y (ly) og z = x × y (høyde lz)."""
        P = self.tilp
        x = np.asarray(x, float) / np.linalg.norm(x)
        y = np.asarray(y, float) / np.linalg.norm(y)
        z = np.cross(x, y)
        pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P(float(c)) for c in sentrum]),
                                               self.f.createIfcDirection([float(c) for c in z]), self.f.createIfcDirection([float(c) for c in x]))
        prof = self.f.createIfcRectangleProfileDef("AREA", None, None, P(lx), P(ly))
        return self.f.createIfcExtrudedAreaSolid(prof, pos, self.f.createIfcDirection([0.0, 0.0, 1.0]), P(lz))

    def _ror_item(self, a, b, d):
        P = self.tilp
        e = np.asarray(b, float) - np.asarray(a, float)
        L = float(np.linalg.norm(e))
        z = e / L
        x = np.cross([0.0, 0.0, 1.0], z)
        if np.linalg.norm(x) < 1e-6:
            x = np.array([1.0, 0.0, 0.0])
        pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P(float(c)) for c in a]),
                                               self.f.createIfcDirection([float(c) for c in z]), self.f.createIfcDirection([float(c) for c in x / np.linalg.norm(x)]))
        prof = self.f.createIfcCircleProfileDef("AREA", None, None, P(d / 2))
        return self.f.createIfcExtrudedAreaSolid(prof, pos, self.f.createIfcDirection([0.0, 0.0, 1.0]), P(L))

    def _ny_takdel(self, tak, klasse, navn, items, art, egen, materiale, farge, kategori="metal", predef=None):
        el = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
        if predef:
            try:
                el.PredefinedType = predef
            except Exception:
                el.PredefinedType = "USERDEFINED"
                el.ObjectType = predef
        API("geometry.assign_representation", self.f, product=el, representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", items))
        API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
        beh = self._beholder(tak)
        if beh:
            API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
        self._sett_materiale(el, materiale, kategori, farge)
        self._pset(el, PSET, {"Tak": tak.GlobalId, "Art": art, **egen})
        return el

    @staticmethod
    def _skraa(ut, cz):
        """Flatens normal og retningen opp langs fallet for en takkant med vannrett normal ut og cos(helning) = cz."""
        s = math.sqrt(max(0.0, 1 - cz * cz))
        uh = np.array([ut[0], ut[1], 0.0])
        n = uh * s + np.array([0.0, 0.0, cz])
        opp = -uh * cz + np.array([0.0, 0.0, s])
        return n, opp

    def _takfot_kanter(self, tak):
        return [(a, b, ut, cz) for a, b, ut, cz in self._takkanter(tak) if abs(float(b[2] - a[2])) < 0.02 * max(1e-6, float(np.linalg.norm((b - a)[:2])))]

    # ---------- snøfangere ----------
    def snofangere(self, tak_id, avstand=0.6, rader=1, cc=0.9, kanter=None):
        """Snøfangere (to rør Ø 25 på konsoller c/c 900) langs takfoten. avstand = målt opp langs takflaten fra takkanten (m),
        rader = antall rader (den andre 1,5 m høyere opp). kanter = indekser for takfotkantene (None = alle)."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        avstand, cc, rader = float(avstand), float(cc), int(rader)
        if not (0.1 <= avstand <= 3):
            raise ValueError("Snøfangeren må stå mellom 100 og 3000 mm fra takfoten")
        if not (0.4 <= cc <= 1.5):
            raise ValueError("Konsollene må stå mellom 400 og 1500 mm fra hverandre")
        if not (1 <= rader <= 3):
            raise ValueError("Velg 1 til 3 rader snøfangere")
        fot = self._takfot_kanter(tak)
        if kanter is not None:
            fot = [k for i, k in enumerate(fot) if i in set(int(x) for x in kanter)]
        if not fot:
            raise ValueError("Taket har ingen takfot å sette snøfangere på")

        def fn():
            berort = set(self._fjern_takutstyr(tak, "snofanger"))
            items, lm, ant = [], 0.0, 0
            for a, b, ut, cz in fot:
                n, opp = self._skraa(ut, cz)
                e = b - a
                L = float(np.linalg.norm(e))
                u = e / L
                for r in range(rader):
                    s = avstand + r * 1.5
                    a0 = a + opp * s
                    # konsoller: 30 × 6 mm flattstål, 160 mm høyt, festet i takflaten
                    m = max(2, int(math.floor((L - 0.2) / cc)) + 1)
                    rest = L - (m - 1) * cc
                    for i in range(m):
                        p = a0 + u * (rest / 2 + i * cc)
                        items.append(self._boks_item(p, opp, u, 0.03, 0.006, 0.16))
                        ant += 1
                    for h in (0.07, 0.14):
                        items.append(self._ror_item(a0 + n * h + u * 0.05, a0 + n * h + u * (L - 0.05), 0.025))
                    lm += L - 0.1
            el = self._ny_takdel(tak, "IfcBuildingElementProxy", "Snøfangere", items, "snofanger",
                                 {"Avstand": avstand, "Rader": rader, "Cc": cc, "Lengde": round(lm, 2), "Konsoller": ant},
                                 "Snøfanger, stål pulverlakkert", (0.18, 0.19, 0.2), predef="Snøfanger")
            self._pset(el, "Pset_BuildingElementProxyCommon", {"Reference": "Snøfanger"})
            return {"id": el.GlobalId, "lengde": round(lm, 2), "konsoller": ant}, berort | {el.GlobalId, tak.GlobalId}
        return self.kjor(fn)

    # ---------- stigetrinn til pipa ----------
    def stigetrinn(self, tak_id, pipe_id=None, cc=0.4, plattform=True):
        """Stigetrinn rett opp fra takfoten til pipa (feieradkomst), med plattform foran pipa når taket er bratt."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        cc = float(cc)
        if not (0.25 <= cc <= 0.6):
            raise ValueError("Trinnene må stå mellom 250 og 600 mm fra hverandre")
        piper = [p for p in self.f.by_type("IfcChimney") if (pipe_id is None or p.GlobalId == pipe_id)]
        if not piper:
            raise ValueError("Fant ingen pipe. Tegn pipa først, så kan stigetrinnene legges opp til den")
        fot = self._takfot_kanter(tak)
        if not fot:
            raise ValueError("Taket har ingen takfot å starte stigetrinnene fra")
        # pipa som står på dette taket (nærmest takfoten), og takfotkanten rett nedenfor den
        valg = None
        for p in piper:
            d = self.skorstein_data(p) if hasattr(self, "skorstein_data") else None
            if not d:
                continue
            xy = np.array([float(d["x"]), float(d["y"])])
            halv = max(float(d.get("bredde", 0.6)), float(d.get("dybde", 0.6))) / 2
            for a, b, ut, cz in fot:
                e = (b - a)[:2]
                L = float(np.linalg.norm(e))
                t = float(np.dot(xy - a[:2], e / L))
                inn = -float(np.dot(xy - a[:2], ut))  # vannrett avstand inn fra takfoten
                if 0.2 < t < L - 0.2 and inn > halv + 0.3 and (valg is None or inn < valg[0]):
                    valg = (inn, p, a, b, ut, cz, t, halv)
        if valg is None:
            raise ValueError("Fant ingen pipe som står på dette taket")
        inn, pipe, a, b, ut, cz, t, halv = valg
        n, opp = self._skraa(ut, cz)
        u = (b - a) / float(np.linalg.norm(b - a))
        start = a + u * t
        hor = math.sqrt(max(1e-9, 1 - (opp[2] ** 2)))
        langs = (inn - halv - 0.1) / max(hor, 1e-6)  # lengde opp langs takflaten til foran pipa
        helning = math.degrees(math.acos(max(-1.0, min(1.0, cz))))

        def fn():
            berort = set(self._fjern_takutstyr(tak, "stigetrinn"))
            items, ant = [], 0
            s = 0.3
            uh = np.array([-ut[0], -ut[1], 0.0])  # vannrett inn mot pipa
            while s < langs - 0.15:
                p = start + opp * s
                # vannrett trinn 450 × 120 mm, 80 mm over taket, båret av to konsoller
                trinn = p + n * 0.08 + np.array([0.0, 0.0, 0.0])
                items.append(self._boks_item(trinn - uh * 0.06, u, uh, 0.45, 0.12, 0.02))
                for side in (-0.2, 0.2):
                    items.append(self._boks_item(p + u * side, opp, u, 0.03, 0.006, 0.09))
                ant += 1
                s += cc
            plat = bool(plattform) and helning > 15
            if plat:
                # plattform 600 × 800 mm foran pipa, vannrett, med rekkverk mot takfoten
                p = start + opp * max(0.3, langs - 0.45)
                z0 = float(p[2] + n[2] * 0.08)
                c = np.array([p[0], p[1], z0])
                items.append(self._boks_item(c, u, uh, 0.8, 0.6, 0.03))
                for side in (-0.38, 0.38):
                    items.append(self._ror_item(c + u * side - uh * 0.28, c + u * side - uh * 0.28 + np.array([0, 0, 0.5]), 0.03))
                items.append(self._ror_item(c - u * 0.38 - uh * 0.28 + np.array([0, 0, 0.5]), c + u * 0.38 - uh * 0.28 + np.array([0, 0, 0.5]), 0.03))
            el = self._ny_takdel(tak, "IfcBuildingElementProxy", "Stigetrinn til pipe", items, "stigetrinn",
                                 {"Pipe": pipe.GlobalId, "Cc": cc, "Trinn": ant, "Plattform": plat, "Lengde": round(langs, 2)},
                                 "Stigetrinn, stål pulverlakkert", (0.18, 0.19, 0.2), predef="Stigetrinn")
            return {"id": el.GlobalId, "trinn": ant, "plattform": plat}, berort | {el.GlobalId, tak.GlobalId}
        return self.kjor(fn)

    # ---------- gesims / kassebord ----------
    def kassebord(self, tak_id, tykkelse=0.019, gavler=True):
        """Gesims (kassebord) under takutstikket: vannrett bord fra takfoten inn til veggliv, og skrått under utstikket på gavlene."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        td = self.tak_data(tak) if hasattr(self, "tak_data") else None
        utstikk = float(td["utstikk"]) if td else 0.5
        t_tak = float(td["tykkelse"]) if td else 0.3
        tykkelse = float(tykkelse)
        if utstikk < 0.05:
            raise ValueError("Taket har ikke utstikk å kle under")
        if not (0.009 <= tykkelse <= 0.05):
            raise ValueError("Kassebordet må være mellom 9 og 50 mm tykt")
        kanter = self._takkanter(tak)
        if not kanter:
            raise ValueError("Fant ingen takkanter")

        def fn():
            berort = set(self._fjern_takutstyr(tak, "kassebord"))
            items, areal = [], 0.0
            for a, b, ut, cz in kanter:
                e = b - a
                hl = float(np.linalg.norm(e[:2]))
                skraa = abs(float(e[2])) > 0.02 * hl
                if skraa and not gavler:
                    continue
                uh = np.array([ut[0], ut[1], 0.0])
                H = t_tak / max(cz, 0.2)  # takets endeflate, målt loddrett
                if not skraa:
                    # vannrett kassebord: fra takfoten (innenfor forkantbordet) inn til vegglivet, under takets underkant
                    u = e / float(np.linalg.norm(e))
                    d = utstikk
                    c = (a + b) / 2 - uh * (d / 2) + np.array([0.0, 0.0, -H])
                    items.append(self._boks_item(c + np.array([0, 0, -tykkelse]), u, uh, hl, d, tykkelse))
                    areal += hl * d
                else:
                    # gavl: skrått bord under utstikket, parallelt med takflaten (bredde = utstikk)
                    L3 = float(np.linalg.norm(e))
                    u = e / L3
                    w = np.cross(u, [0.0, 0.0, 1.0])
                    w = w / np.linalg.norm(w)
                    if float(np.dot(w[:2], ut)) > 0:
                        w = -w
                    c = (a + b) / 2 + w * (utstikk / 2) + np.array([0.0, 0.0, -H - tykkelse])
                    items.append(self._boks_item(c, u, w, L3, utstikk, tykkelse))
                    areal += L3 * utstikk
            if not items:
                raise ValueError("Fant ingen takkanter å kle under")
            el = self._ny_takdel(tak, "IfcCovering", "Gesims/kassebord", items, "kassebord",
                                 {"Tykkelse": tykkelse, "Gavler": bool(gavler), "Areal": round(areal, 2)},
                                 "Kassebord, malt gran", (0.94, 0.94, 0.92), kategori="wood", predef="CLADDING")
            self._pset(el, "Qto_CoveringBaseQuantities", {"NetArea": round(areal, 3)})
            return {"id": el.GlobalId, "areal": round(areal, 2)}, berort | {el.GlobalId, tak.GlobalId}
        return self.kjor(fn)

    # ---------- grønne tak ----------
    GRONNE = ("torv", "sedum", "vekstmedium", "drensmatte", "filterduk", "jord")

    def gront_tak(self, tak):
        """Sjiktene over takbelegget på et grønt tak: art (torv/sedum), tykkelse og vannmettet egenvekt (kN/m²). None hvis taket ikke er grønt."""
        try:
            m = uel.get_material(tak, should_inherit=True)
        except Exception:
            m = None
        if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
            m = m.ForLayerSet
        if m is None or not m.is_a("IfcMaterialLayerSet"):
            return None
        import materialer as MB
        art, t, last = None, 0.0, 0.0
        for ly in m.MaterialLayers:
            navn = (ly.Material.Name if ly.Material else "") or ""
            lav = navn.lower()
            if not any(g in lav for g in self.GRONNE):
                continue
            d = self.tilm(ly.LayerThickness)
            t += d
            if "torv" in lav or "gress" in lav:
                art = art or "torv"
            if "sedum" in lav:
                art = "sedum"
            o = MB.oppslag(navn) or {}
            last += float(o.get("rho") or 1200) * d * 9.81 / 1000
        if art is None:
            return None
        return {"art": art, "tykkelse": round(t, 4), "last": round(last, 2)}

    def torvlist(self, tak_id, hoyde=None, cc=0.6):
        """Torvlist (torvstokk 48 mm) langs takfoten, holdt av torvtakkroker c/c `cc`. Høyden følger torvsjiktet om den ikke er gitt."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        g = self.gront_tak(tak)
        if g is None:
            raise ValueError("Torvlist passer bare på torvtak og sedumtak (velg en grønn taktype)")
        cc = float(cc)
        if not (0.3 <= cc <= 1.2):
            raise ValueError("Torvtakkrokene må stå mellom 300 og 1200 mm fra hverandre")
        h = float(hoyde) if hoyde else max(0.05, g["tykkelse"] + 0.02)
        if not (0.03 <= h <= 0.4):
            raise ValueError("Torvlisten må være mellom 30 og 400 mm høy")
        fot = self._takfot_kanter(tak)
        if not fot:
            raise ValueError("Taket har ingen takfot å sette torvlist på")

        def fn():
            berort = set(self._fjern_takutstyr(tak, "torvlist"))
            items, lm, ant = [], 0.0, 0
            for a, b, ut, cz in fot:
                n, opp = self._skraa(ut, cz)
                e = b - a
                L = float(np.linalg.norm(e))
                u = e / L
                if float(np.dot(np.cross(u, opp), n)) < 0:
                    u = -u
                    a, b = b, a
                bunn = a - n * g["tykkelse"]  # oppå takbelegget, under torva
                items.append(self._boks_item(bunn + opp * 0.024 + u * (L / 2), u, opp, L, 0.048, h))
                m = max(2, int(math.floor((L - 0.1) / cc)) + 1)
                rest = L - (m - 1) * cc
                for i in range(m):
                    p = bunn + u * (rest / 2 + i * cc)
                    # krok: flattstål 40 × 6 fra listen og 200 mm opp under torva
                    items.append(self._boks_item(p + opp * 0.148, u, opp, 0.04, 0.2, 0.006))
                    ant += 1
                lm += L
            el = self._ny_takdel(tak, "IfcBuildingElementProxy", "Torvlist", items, "torvlist",
                                 {"Hoyde": round(h, 3), "Cc": cc, "Lengde": round(lm, 2), "Kroker": ant},
                                 "Torvlist, impregnert furu", (0.55, 0.45, 0.32), kategori="wood", predef="Torvlist")
            self._pset(el, "Pset_BuildingElementProxyCommon", {"Reference": "Torvlist"})
            return {"id": el.GlobalId, "lengde": round(lm, 2), "kroker": ant}, berort | {el.GlobalId, tak.GlobalId}
        return self.kjor(fn)

    def fjern_takutstyr(self, tak_id, art):
        tak = self.f.by_guid(tak_id)

        def fn():
            b = self._fjern_takutstyr(tak, art)
            if not b:
                raise ValueError("Taket har ikke denne delen")
            return {"fjernet": len(b)}, set(b) | {tak.GlobalId}
        return self.kjor(fn)
