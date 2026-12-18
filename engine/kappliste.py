# ViddeArch – kappliste for trevirke: alle stendere, sviller, sperrer, vekslinger, sløyfer og lekter,
# gruppert på dimensjon og lengde, og et bestillingsforslag i handelslengder (kappet med minst mulig svinn).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import csv
import io
import ifcopenshell.util.element as uel

# vanlige handelslengder for konstruksjonsvirke (m), 300 mm sprang
HANDELSLENGDER = [round(1.8 + 0.3 * i, 1) for i in range(14)]  # 1,8 … 5,7
SAGSNITT = 0.004


class Kappliste:
    def _kappdeler(self):
        """(kilde, del, dimensjon, lengde) for hvert stykke i stenderverk og sperrer."""
        ut = []
        for a in self.f.by_type("IfcElementAssembly"):
            ps = uel.get_psets(a) or {}
            if "ViddeArch_Stenderverk" in ps:
                kilde, dim = "Stenderverk", ps["ViddeArch_Stenderverk"].get("Dimensjon")
            elif "ViddeArch_Sperrer" in ps:
                kilde, dim = "Sperrer", ps["ViddeArch_Sperrer"].get("Dimensjon")
            elif "ViddeArch_Bjelkelag" in ps:
                kilde, dim = "Bjelkelag", ps["ViddeArch_Bjelkelag"].get("Dimensjon")
            elif "ViddeArch_Lekter" in ps:
                kilde, dim = "Sløyfer og lekter", None
            else:
                continue
            for rel in getattr(a, "IsDecomposedBy", []) or []:
                for m in rel.RelatedObjects:
                    L = (uel.get_pset(m, "Qto_MemberBaseQuantities") or {}).get("Length")
                    L = self.tilm(L) if L else L
                    if L:
                        d_ = dim or (uel.get_pset(m, "ViddeArch_Kapp") or {}).get("Dimensjon") or ""
                        ut.append((kilde, m.Name or "", d_, float(L)))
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

    def kappliste(self):
        deler = self._kappdeler()
        grupper = {}
        for kilde, navn, dim, L in deler:
            k = (dim, kilde, navn, round(L, 3))
            grupper[k] = grupper.get(k, 0) + 1
        rader = [{"dimensjon": d, "kilde": k, "del": n, "lengde": L, "antall": a, "lm": round(L * a, 2)}
                 for (d, k, n, L), a in sorted(grupper.items(), key=lambda x: (x[0][0], x[0][1], x[0][2], -x[0][3]))]
        bestilling = []
        for dim in sorted({d for _k, _n, d, _L in deler}):
            ls = [L for _k, _n, d, L in deler if d == dim]
            teller, svinn, lange = self._bestilling(ls)
            netto = sum(ls)
            brutto = sum(h * a for h, a in teller.items()) + lange
            bestilling.append({"dimensjon": dim, "lengder": [{"lengde": h, "antall": a} for h, a in sorted(teller.items())],
                               "netto": round(netto, 2), "brutto": round(brutto, 2), "svinn": round(100 * (brutto - netto) / brutto, 1) if brutto else 0.0,
                               "skjotes": lange})
        return {"rader": rader, "bestilling": bestilling, "stykker": len(deler)}

    def kappliste_csv(self):
        d = self.kappliste()
        b = io.StringIO()
        w = csv.writer(b, delimiter=";")
        w.writerow(["Dimensjon", "Fra", "Del", "Lengde (mm)", "Antall", "Løpemeter"])
        for r in d["rader"]:
            w.writerow([r["dimensjon"], r["kilde"], r["del"], round(r["lengde"] * 1000), r["antall"], str(r["lm"]).replace(".", ",")])
        w.writerow([])
        w.writerow(["Bestilling", "Handelslengde (m)", "Antall", "Netto lm", "Brutto lm", "Svinn %"])
        for x in d["bestilling"]:
            for i, l in enumerate(x["lengder"]):
                w.writerow([x["dimensjon"], str(l["lengde"]).replace(".", ","), l["antall"],
                            str(x["netto"]).replace(".", ",") if i == 0 else "", str(x["brutto"]).replace(".", ",") if i == 0 else "",
                            str(x["svinn"]).replace(".", ",") if i == 0 else ""])
        return b.getvalue()
