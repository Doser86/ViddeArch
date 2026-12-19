# ViddeArch – kappliste for trevirke: alle stendere, sviller, sperrer, vekslinger, sløyfer og lekter,
# gruppert på dimensjon og lengde, og et bestillingsforslag i handelslengder (kappet med minst mulig svinn).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import csv
import math
import re
import io
import ifcopenshell.util.element as uel

# vanlige handelslengder for konstruksjonsvirke (m), 300 mm sprang
HANDELSLENGDER = [round(1.8 + 0.3 * i, 1) for i in range(14)]  # 1,8 … 5,7
SAGSNITT = 0.004


# plater: (navn inneholder, standardbredde, lengder å velge mellom) – vanlige handelsmål (m)
PLATEMAAL = [("gips", 1.2, (2.4, 2.7, 3.0)), ("brannplate", 1.2, (2.4, 2.7, 3.0)), ("våtrom", 1.2, (2.4, 2.7)), ("osb", 1.2, (2.4, 2.7)),
             ("kryssfiner", 1.2, (2.4,)), ("vindtett", 1.2, (2.4, 2.7, 3.0)), ("vindsperre", 1.2, (2.4, 2.7, 3.0)), ("spon", 0.6, (2.4,)), ("plate", 1.2, (2.4, 2.7, 3.0))]


def _platemaal(navn):
    n = (navn or "").lower()
    for nok, b, ls in PLATEMAAL:
        if nok in n:
            return b, ls
    return None


class Kappliste:
    def isolasjon(self):
        """Mineralull mellom stendere, bjelker og sperrer: netto m² (fratrukket virket) og antall plater 565 × 1170 per tykkelse."""
        import math
        sum_ = {}
        for el in list(self.f.by_type("IfcWall")) + list(self.f.by_type("IfcSlab")) + list(self.f.by_type("IfcRoof")):
            try:
                m = uel.get_material(el, should_inherit=True)
            except Exception:
                continue
            if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
                m = m.ForLayerSet
            if m is None or not m.is_a("IfcMaterialLayerSet"):
                continue
            try:
                q, _k = self.mengde(el)
            except Exception:
                continue
            areal = float(q.get("arealNetto") or q.get("arealBrutto") or 0)
            if el.is_a("IfcRoof"):
                mf = self._mesh(el)
                if mf is not None:
                    A, n, _v = self._mesh_tall(*mf)
                    areal = float(A[n[:, 2] > 0.05].sum())
            if areal <= 0:
                continue
            for ly in m.MaterialLayers:
                r = self._mat_data(ly.Material).get("ramme") if ly.Material is not None else None
                if not r or not r.get("fyll") or "ull" not in str(r.get("fyll")).lower():
                    continue
                t = round(self.tilm(ly.LayerThickness or 0) * 1000)
                b, cc = float(r.get("b") or 0.048), float(r.get("cc") or 0.6)
                netto = areal * max(0.0, 1 - b / cc)
                x = sum_.setdefault(t, {"tykkelse": t, "netto": 0.0})
                x["netto"] += netto
        ut = []
        for t, x in sorted(sum_.items()):
            plate = 0.565 * 1.17
            ut.append({"tykkelse": t, "netto": round(x["netto"], 2), "plater": math.ceil(x["netto"] * 1.05 / plate)})
        return ut

    def plater(self):
        """Antall plater (gips, spon, OSB, vindtette plater …) for vegger og dekker, med handelsmål og svinn.
        Vegger: plater stående i full høyde der det går (2400/2700/3000), ellers skjøtet; åpninger trekkes fra arealet,
        men bare hele plater som får plass i åpningen spares. Dekker: plater etter arealet + 5 % kapp."""
        import math
        sum_ = {}
        for el in list(self.f.by_type("IfcWall")) + list(self.f.by_type("IfcSlab")):
            try:
                m = uel.get_material(el, should_inherit=True)
            except Exception:
                continue
            if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
                m = m.ForLayerSet
            if m is None or not m.is_a("IfcMaterialLayerSet"):
                continue
            try:
                q, _k = self.mengde(el)
            except Exception:
                continue
            for ly in m.MaterialLayers:
                navn = ly.Material.Name if ly.Material else ""
                pm = _platemaal(navn)
                if pm is None or self.tilm(ly.LayerThickness or 0) < 0.005:
                    continue
                b, ls = pm
                if el.is_a("IfcWall"):
                    L, H = float(q.get("lengde") or 0), float(q.get("hoyde") or 0)
                    netto = float(q.get("arealNetto") or L * H)
                    if L <= 0 or H <= 0:
                        continue
                    lengde = next((x for x in ls if x >= H - 1e-6), ls[-1])
                    rader = max(1, math.ceil(H / lengde - 1e-6))
                    ant = math.ceil(L / b - 1e-6) * rader
                    # skrå overkant (gavl, vegg under skrått tak): plater per platebredde etter høyden der platen står
                    try:
                        import numpy as _np
                        import ifcopenshell.util.placement as _upl
                        if hasattr(self, "_topprofil"):
                            mm_ = _upl.get_local_placement(el.ObjectPlacement)
                            O_ = mm_[:3, 3] * self.skala
                            X_ = mm_[:3, 0] / _np.linalg.norm(mm_[:3, 0])
                            pr_ = self._topprofil(el, O_, X_, L, float(self._vegg_hoyde(el)))
                            if pr_ is not None:
                                tp_ = pr_[0]
                                ant = 0
                                for i_ in range(math.ceil(L / b - 1e-6)):
                                    xa_, xb_ = i_ * b, min((i_ + 1) * b, L)
                                    hk = max(tp_(xa_ + (xb_ - xa_) * f_) for f_ in (0.0, 0.25, 0.5, 0.75, 1.0))
                                    ant += max(1, math.ceil(min(hk, H) / lengde - 1e-6))
                    except Exception:
                        pass
                    for e_, a0, a1 in self._aapninger_i_vegg(el):
                        try:
                            _v, _mid, bb, hh, _br = self._aapning_data(e_)
                            ant -= int(bb // b) * int(hh // lengde)
                        except Exception:
                            pass
                else:
                    netto = float(q.get("arealNetto") or q.get("arealBrutto") or 0)
                    if netto <= 0:
                        continue
                    lengde = ls[-1]
                    ant = math.ceil(netto * 1.05 / (b * lengde))
                k = (navn, round(b * 1000), round(lengde * 1000))
                x = sum_.setdefault(k, {"materiale": navn, "bredde": round(b, 3), "lengde": lengde, "antall": 0, "netto": 0.0})
                x["antall"] += max(0, ant)
                x["netto"] += netto
        ut = []
        for (_n, _b, _l), x in sorted(sum_.items()):
            brutto = x["antall"] * x["bredde"] * x["lengde"]
            ut.append({**x, "netto": round(x["netto"], 2), "brutto": round(brutto, 2), "svinn": round(100 * (brutto - x["netto"]) / brutto, 1) if brutto else 0.0})
        return ut

    def _kappdeler(self):
        """(kilde, del, dimensjon, lengde) for hvert stykke i stenderverk og sperrer."""
        return [x[:4] for x in self._kappdeler_v()]

    @staticmethod
    def _kappvinkel(m):
        """Helning i grader for skrå deler (sperrer, gradsperrer, overgurter, gavlstiger): loddsnittet i endene er
        så mange grader fra rett kapp. None for vannrette og loddrette deler."""
        try:
            kp_ = uel.get_pset(m, "ViddeArch_Kapp") or {}
            v_ = kp_.get("Vinkel")
            if v_:
                return float(v_)
            sk_ = kp_.get("Sidekapp")
            for r in m.Representation.Representations:
                for it in r.Items:
                    if it.is_a("IfcExtrudedAreaSolid") and it.Position.RefDirection is not None:
                        x = [float(c) for c in it.Position.RefDirection.DirectionRatios]
                        n = math.sqrt(sum(c * c for c in x)) or 1.0
                        a = math.degrees(math.asin(min(1.0, abs(x[2]) / n)))
                        lodd = round(a * 2) / 2 if 1.0 < a < 89.0 else None
                        if sk_ and lodd:
                            return f"{lodd:g}/{float(sk_):g}"
                        return lodd
        except Exception:
            return None
        return None

    def _kappdeler_v(self):
        """(kilde, del, dimensjon, lengde, vinkel) for hvert stykke."""
        ut = []
        for a in self.f.by_type("IfcElementAssembly"):
            ps = uel.get_psets(a) or {}
            if "ViddeArch_Stenderverk" in ps:
                kilde, dim = "Stenderverk", ps["ViddeArch_Stenderverk"].get("Dimensjon")
            elif "ViddeArch_Sperrer" in ps:
                kilde, dim = "Sperrer", ps["ViddeArch_Sperrer"].get("Dimensjon")
            elif "ViddeArch_Bjelkelag" in ps:
                kilde, dim = "Bjelkelag", ps["ViddeArch_Bjelkelag"].get("Dimensjon")
            elif "ViddeArch_Takstoler" in ps:
                kilde, dim = "Takstoler", None
            elif "ViddeArch_Lekter" in ps:
                kilde, dim = "Sløyfer og lekter", None
            elif "ViddeArch_Opplettsverk" in ps:
                kilde, dim = "Takopplett", None
            else:
                continue
            for rel in getattr(a, "IsDecomposedBy", []) or []:
                for m in rel.RelatedObjects:
                    L = (uel.get_pset(m, "Qto_MemberBaseQuantities") or {}).get("Length")
                    L = self.tilm(L) if L else L
                    if L:
                        d_ = (uel.get_pset(m, "ViddeArch_Kapp") or {}).get("Dimensjon") or dim or ""
                        ut.append((kilde, m.Name or "", d_, float(L), self._kappvinkel(m)))
        return ut

    @staticmethod
    def _bestilling(lengder, maks=HANDELSLENGDER[-1]):
        """Første-passer, lengste først: fordeler stykkene på handelslengder. Stykker over største lengde skjøtes (telles for seg)."""
        staver = []  # [lengde, rest]
        lange = 0.0
        for L in sorted(lengder, reverse=True):
            if L > maks:
                lange += L
                continue
            for s in staver:
                if s[1] >= L + SAGSNITT - 1e-9:
                    s[1] -= L + SAGSNITT
                    break
            else:
                hl = next(h for h in HANDELSLENGDER if h >= L - 1e-9)
                staver.append([hl, hl - L - SAGSNITT])
        # krymp hver stav til korteste handelslengde som rommer det den bærer
        teller = {}
        svinn = 0.0
        for hl, rest in staver:
            brukt = hl - rest
            ny = next(h for h in HANDELSLENGDER if h >= brukt - SAGSNITT - 1e-9)
            teller[ny] = teller.get(ny, 0) + 1
            svinn += ny - (brukt - SAGSNITT)
        return teller, round(svinn, 2), round(lange, 2)

    def _priser(self):
        import json
        try:
            p = self.f.by_type("IfcProject")[0]
            return json.loads((uel.get_pset(p, "ViddeArch_Priser") or {}).get("Trevirke") or "{}")
        except Exception:
            return {}

    def sett_pris(self, dimensjon, kr_lm):
        """Egen pris (kr per løpemeter) for en dimensjon i kapplista; tom/0 fjerner prisen."""
        import json
        d = self._priser()
        if kr_lm in (None, "", 0, 0.0):
            d.pop(str(dimensjon), None)
        else:
            v = float(kr_lm)
            if not 0 < v < 100000:
                raise ValueError("Prisen må være et positivt tall (kr per løpemeter)")
            d[str(dimensjon)] = v
        p = self.f.by_type("IfcProject")[0]

        def fn():
            self._pset(p, "ViddeArch_Priser", {"Trevirke": json.dumps(d, ensure_ascii=False)})
            return {"priser": d}, {p.GlobalId}
        return self.kjor(fn)

    def beslag(self):
        """Anslått behov for beslag til trevirket (tommelfingerregler, ikke dimensjonert):
        bjelkesko i begge ender av hver veksling og vekslingsbjelke, sperrebånd i hver sperrefot, to forankringsbeslag
        per takstol, ett vinkelbeslag per gavlstigetrinn og en spikerplate i hver ende av hanebjelkene."""
        teller = {}

        def legg(navn, fra, n):
            if n:
                k = (navn, fra)
                teller[k] = teller.get(k, 0) + n
        for kilde, navn, _dim, _L in self._kappdeler():
            if kilde == "Bjelkelag" and navn == "Veksling":
                legg("Bjelkesko", "Bjelkelag", 2)
            elif kilde in ("Sperrer", "Takopplett") and navn == "Veksling":
                legg("Bjelkesko", kilde, 2)
            elif kilde in ("Sperrer", "Takopplett") and navn == "Sperre":
                legg("Sperrebånd", kilde, 1)
            elif kilde == "Sperrer" and navn == "Hanebjelke":
                legg("Spikerplate", "Sperrer", 2)
            elif kilde == "Takstoler" and navn == "Undergurt":
                legg("Forankringsbeslag for takstol", "Takstoler", 2)
            elif kilde == "Takstoler" and navn == "Gavlstigetrinn":
                legg("Vinkelbeslag", "Takstoler", 1)
        return [{"beslag": n, "kilde": k, "antall": a} for (n, k), a in sorted(teller.items())]

    def raahull(self):
        """Råhull for dører og vinduer i vegger med stenderverk: karmmål og råhull (klaring til kiler og fuging på sidene og
        over, og under vinduer – 10 mm som standard, kan settes per dør/vindu og for prosjektet), med veggelement og høyde fra gulv til underkant råhull."""
        ut = []
        nr = self.elementnummer() if hasattr(self, "elementnummer") else {}
        for w in self.f.by_type("IfcWall"):
            if hasattr(self, "_stenderverk_for") and not self._stenderverk_for(w):
                continue
            try:
                la = list(self._aapninger_i_vegg(w))
            except Exception:
                continue
            sk = [x for x in ((self.stenderverk_data(w) or {}).get("skjoter") or [])] if hasattr(self, "stenderverk_data") else []
            for el, a0, a1 in la:
                try:
                    _v, _mid, _bb, h, br = self._aapning_data(el)
                except Exception:
                    continue
                b = a1 - a0
                dor = el.is_a("IfcDoor") or br < 0.05
                kl_ = self.klaring(el) if hasattr(self, "klaring") else {"side": 0.01, "topp": 0.01, "bunn": 0.01}
                rb = b + 2 * kl_["side"]
                rh = h + kl_["topp"] + (0.0 if dor else kl_["bunn"])
                elnr = nr.get(w.GlobalId, "")
                if sk and elnr:
                    i_ = 1 + sum(1 for s_ in sk if s_ <= (a0 + a1) / 2)
                    elnr = f"{elnr}-{i_}"
                ut.append({"id": el.GlobalId, "merke": getattr(el, "Tag", None) or "", "art": "Dør" if dor else "Vindu", "element": elnr,
                           "karmB": round(b, 3), "karmH": round(h, 3), "raaB": round(rb, 3), "raaH": round(rh, 3),
                           "underkant": round(max(0.0, br - (0.0 if dor else kl_["bunn"])), 3), "klaring": kl_})
        ut.sort(key=lambda r: (r["element"], r["merke"]))
        return ut

    def kappliste(self):
        deler_v = self._kappdeler_v()
        deler = [x[:4] for x in deler_v]
        grupper = {}
        for kilde, navn, dim, L, vk in deler_v:
            k = (dim, kilde, navn, round(L, 3), vk)
            grupper[k] = grupper.get(k, 0) + 1
        rader = [{"dimensjon": d, "kilde": k, "del": n, "lengde": L, "vinkel": vk, "antall": a, "lm": round(L * a, 2)}
                 for (d, k, n, L, vk), a in sorted(grupper.items(), key=lambda x: (x[0][0], x[0][1], x[0][2], -x[0][3], str(x[0][4] or "")))]
        bestilling = []
        priser = self._priser()
        for dim in sorted({d for _k, _n, d, _L in deler}):
            ls = [L for _k, _n, d, L in deler if d == dim]
            teller, svinn, lange = self._bestilling(ls)
            netto = sum(ls)
            brutto = sum(h * a for h, a in teller.items()) + lange
            tall = [float(x) for x in re.findall(r"\d+(?:[.,]\d+)?", dim.replace(",", "."))[:2]]
            tverr = tall[0] * tall[1] / 1e6 if len(tall) == 2 else 0.0
            vol = tverr * brutto
            pris_lm = priser.get(dim)
            bestilling.append({"dimensjon": dim, "lengder": [{"lengde": h, "antall": a} for h, a in sorted(teller.items())],
                               "volum": round(vol, 3), "vekt": round(vol * TETTHET_TRE),
                               "prisLm": pris_lm, "pris": round(pris_lm * brutto, 2) if pris_lm else None,
                               "netto": round(netto, 2), "brutto": round(brutto, 2), "svinn": round(100 * (brutto - netto) / brutto, 1) if brutto else 0.0,
                               "skjotes": lange})
        # summert per kilde (stenderverk, bjelkelag, sperrer …): løpemeter og volum
        perk = {}
        for kilde, _n, dim, L in deler:
            tall = [float(x) for x in re.findall(r"\d+(?:[.,]\d+)?", str(dim).replace(",", "."))[:2]]
            v_ = tall[0] * tall[1] / 1e6 * L if len(tall) == 2 else 0.0
            q = perk.setdefault(kilde, {"kilde": kilde, "stykker": 0, "lm": 0.0, "volum": 0.0})
            q["stykker"] += 1
            q["lm"] += L
            q["volum"] += v_
        per_kilde = [{**q, "lm": round(q["lm"], 2), "volum": round(q["volum"], 3)} for q in sorted(perk.values(), key=lambda q: -q["lm"])]
        return {"rader": rader, "bestilling": bestilling, "stykker": len(deler), "perKilde": per_kilde,
                "volum": round(sum(b["volum"] for b in bestilling), 2), "vekt": round(sum(b["vekt"] for b in bestilling)),
                "pris": round(sum(b["pris"] for b in bestilling if b["pris"]), 2) if any(b["pris"] for b in bestilling) else None, "plater": self.plater(), "isolasjon": self.isolasjon(), "beslag": self.beslag(), "raahull": self.raahull(),
                "elementer": self.elementliste() if hasattr(self, "elementliste") else []}

    def kappliste_excel(self, sti):
        from egen_xlsx import skriv_xlsx
        return skriv_xlsx(sti, kappliste_ark(self.kappliste()))

    def kappliste_csv(self):
        d = self.kappliste()
        b = io.StringIO()
        w = csv.writer(b, delimiter=";")
        w.writerow(["Dimensjon", "Fra", "Del", "Lengde (mm)", "Kappvinkel (°)", "Antall", "Løpemeter"])
        for r in d["rader"]:
            w.writerow([r["dimensjon"], r["kilde"], r["del"], round(r["lengde"] * 1000), str(r.get("vinkel") or "").replace(".", ","), r["antall"], str(r["lm"]).replace(".", ",")])
        w.writerow([])
        w.writerow(["Bestilling", "Handelslengde (m)", "Antall", "Netto lm", "Brutto lm", "Svinn %", "Volum m³", "Vekt kg"])
        for x in d["bestilling"]:
            for i, l in enumerate(x["lengder"]):
                w.writerow([x["dimensjon"], str(l["lengde"]).replace(".", ","), l["antall"],
                            str(x["netto"]).replace(".", ",") if i == 0 else "", str(x["brutto"]).replace(".", ",") if i == 0 else "",
                            str(x["svinn"]).replace(".", ",") if i == 0 else "", str(x["volum"]).replace(".", ",") if i == 0 else "",
                            x["vekt"] if i == 0 else ""])
        w.writerow([])
        w.writerow(["Plater", "Bredde (mm)", "Lengde (mm)", "Antall", "Netto m²", "Brutto m²", "Svinn %"])
        for p in d["plater"]:
            w.writerow([p["materiale"], round(p["bredde"] * 1000), round(p["lengde"] * 1000), p["antall"], str(p["netto"]).replace(".", ","),
                        str(p["brutto"]).replace(".", ","), str(p["svinn"]).replace(".", ",")])
        w.writerow([])
        w.writerow(["Isolasjon (mineralull)", "Tykkelse (mm)", "Netto m²", "Plater 565×1170 (+5 %)"])
        for x in d["isolasjon"]:
            w.writerow(["Mineralull", x["tykkelse"], str(x["netto"]).replace(".", ","), x["plater"]])
        if d.get("raahull"):
            w.writerow([])
            w.writerow(["Råhull", "Dør/vindu", "Element", "Karm bredde (mm)", "Karm høyde (mm)", "Råhull bredde (mm)", "Råhull høyde (mm)", "Underkant råhull (mm)"])
            for r in d["raahull"]:
                w.writerow([r["merke"], r["art"], r["element"], round(r["karmB"] * 1000), round(r["karmH"] * 1000), round(r["raaB"] * 1000), round(r["raaH"] * 1000), round(r["underkant"] * 1000)])
        if d.get("beslag"):
            w.writerow([])
            w.writerow(["Beslag (anslag)", "Fra", "Antall"])
            for x in d["beslag"]:
                w.writerow([x["beslag"], x["kilde"], x["antall"]])
        return b.getvalue()


TETTHET_TRE = 450  # kg/m³, konstruksjonsvirke C24 med vanlig fuktighet (anslag for transport og løft)


def kappliste_ark(d):
    """Kapplista som regneark (.xlsx): kappliste, bestilling, plater og isolasjon."""
    ark = [{"navn": "Kappliste", "kolonner": ["Dimensjon", "Fra", "Del", "Lengde (mm)", "Kappvinkel (°)", "Antall", "Løpemeter"],
            "rader": [[r["dimensjon"], r["kilde"], r["del"], round(r["lengde"] * 1000), r.get("vinkel") or "", r["antall"], r["lm"]] for r in d["rader"]], "tall": [3, 4, 5, 6]},
           {"navn": "Bestilling", "kolonner": ["Dimensjon", "Handelslengde (m)", "Antall", "Netto lm", "Brutto lm", "Svinn %", "Skjøtes lm", "Volum m³", "Vekt kg", "Pris kr/lm", "Sum kr"],
            "rader": [[b["dimensjon"], l["lengde"], l["antall"], b["netto"], b["brutto"], b["svinn"], b["skjotes"], b.get("volum", 0), b.get("vekt", 0),
                       (b.get("prisLm") or "") if i == 0 else "", (b.get("pris") or "") if i == 0 else ""]
                      for b in d["bestilling"] for i, l in enumerate(b["lengder"])], "tall": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]},
           {"navn": "Plater", "kolonner": ["Materiale", "Bredde (mm)", "Lengde (mm)", "Antall", "Netto m²", "Brutto m²", "Svinn %"],
            "rader": [[p["materiale"], round(p["bredde"] * 1000), round(p["lengde"] * 1000), p["antall"], p["netto"], p["brutto"], p["svinn"]] for p in d["plater"]], "tall": [1, 2, 3, 4, 5, 6]},
           {"navn": "Isolasjon", "kolonner": ["Tykkelse (mm)", "Netto m²", "Plater 565×1170"],
            "rader": [[x["tykkelse"], x["netto"], x["plater"]] for x in d["isolasjon"]], "tall": [0, 1, 2]}]
    if d.get("raahull"):
        ark.append({"navn": "Råhull", "kolonner": ["Merke", "Dør/vindu", "Element", "Karm bredde (mm)", "Karm høyde (mm)", "Råhull bredde (mm)", "Råhull høyde (mm)", "Underkant råhull (mm)"],
                    "rader": [[r["merke"], r["art"], r["element"], round(r["karmB"] * 1000), round(r["karmH"] * 1000), round(r["raaB"] * 1000), round(r["raaH"] * 1000),
                               round(r["underkant"] * 1000)] for r in d["raahull"]], "tall": [3, 4, 5, 6, 7]})
    if d.get("beslag"):
        ark.append({"navn": "Beslag", "kolonner": ["Beslag (anslag)", "Fra", "Antall"],
                    "rader": [[b["beslag"], b["kilde"], b["antall"]] for b in d["beslag"]], "tall": [2]})
    if d.get("elementer"):
        ark.append({"navn": "Elementer", "kolonner": ["Element", "Type", "Etasje", "Lengde (mm)", "Høyde (mm)", "Vekt ca. kg"],
                    "rader": [[e["nr"], e["type"], e["etasje"], round(e["lengde"] * 1000), round(e["hoyde"] * 1000), e["vekt"]] for e in d["elementer"]],
                    "tall": [3, 4, 5]})
    return ark
