# ViddeArch – tittelfeltbygger: egne tittelfelt med valgfrie felt, rader, kolonner, størrelser og logo.
# Malene lagres i prosjektet (IfcProject, pset ViddeArch_Tittelfelt), så fila er komplett, og kan lagres i
# brukerens bibliotek for å brukes i alle prosjekter.
import html
import json
import datetime
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

# felt som kan settes inn: nøkkel -> etikett
FELT = {
    "prosjekt": "Prosjekt", "tegning": "Tegning", "nummer": "Tegningsnr.", "malestokk": "Målestokk", "dato": "Dato", "rev": "Rev.",
    "tegnet": "Tegnet", "kontrollert": "Kontrollert", "godkjent": "Godkjent", "fase": "Fase", "tiltak": "Tiltakets art",
    "adresse": "Adresse", "gnrbnr": "Gnr./bnr.", "tiltakshaver": "Tiltakshaver", "ansvarlig": "Ansvarlig foretak", "firma": "Firma",
    "vedlegg": "Vedleggsnr.", "fag": "Fag", "status": "Status", "byggnavn": "Byggnavn", "eiendomsnr": "Eiendomsnummer",
    "tekst": "Fri tekst", "logo": "Logo", "signatur": "Signert",
}

# etikettene på tegningene for andre språk (tegningsspråket velges per prosjekt)
FELT_SPRAK = {
    "en": {"prosjekt": "Project", "tegning": "Drawing", "nummer": "Drawing no.", "malestokk": "Scale", "dato": "Date", "rev": "Rev.", "tegnet": "Drawn",
           "kontrollert": "Checked", "godkjent": "Approved", "fase": "Phase", "tiltak": "Type of work", "adresse": "Address", "gnrbnr": "Property no.",
           "tiltakshaver": "Client", "ansvarlig": "Responsible company", "firma": "Company", "vedlegg": "Attachment no.", "fag": "Discipline",
           "status": "Status", "byggnavn": "Building", "eiendomsnr": "Property ID", "tekst": "Free text", "logo": "Logo", "signatur": "Signed"},
    "de": {"prosjekt": "Projekt", "tegning": "Zeichnung", "nummer": "Zeichnungsnr.", "malestokk": "Maßstab", "dato": "Datum", "rev": "Rev.", "tegnet": "Gezeichnet",
           "kontrollert": "Geprüft", "godkjent": "Freigegeben", "fase": "Phase", "tiltak": "Art der Maßnahme", "adresse": "Adresse", "gnrbnr": "Flurstück",
           "tiltakshaver": "Bauherr", "ansvarlig": "Verantwortliches Unternehmen", "firma": "Firma", "vedlegg": "Anlage Nr.", "fag": "Gewerk",
           "status": "Status", "byggnavn": "Gebäude", "eiendomsnr": "Grundstücksnr.", "tekst": "Freitext", "logo": "Logo", "signatur": "Unterzeichnet"},
    "pl": {"prosjekt": "Projekt", "tegning": "Rysunek", "nummer": "Nr rysunku", "malestokk": "Skala", "dato": "Data", "rev": "Rew.", "tegnet": "Rysował",
           "kontrollert": "Sprawdził", "godkjent": "Zatwierdził", "fase": "Faza", "tiltak": "Rodzaj robót", "adresse": "Adres", "gnrbnr": "Nr działki",
           "tiltakshaver": "Inwestor", "ansvarlig": "Firma odpowiedzialna", "firma": "Firma", "vedlegg": "Nr załącznika", "fag": "Branża",
           "status": "Status", "byggnavn": "Budynek", "eiendomsnr": "Nr nieruchomości", "tekst": "Tekst", "logo": "Logo", "signatur": "Podpisano"},
}

STANDARD = {
    "navn": "Standard (to kolonner)", "bredde": 180, "kolonner": [90, 90],
    "rader": [
        {"hoyde": 10.5, "celler": [{"felt": "prosjekt"}, {"felt": "tegning"}]},
        {"hoyde": 10.5, "celler": [{"felt": "nummer"}, {"felt": "malestokk"}]},
        {"hoyde": 10.5, "celler": [{"felt": "dato"}, {"felt": "rev"}]},
        {"hoyde": 10.5, "celler": [{"felt": "tegnet"}, {"felt": "firma"}]},
    ],
}
SOKNAD = {
    "navn": "Byggesøknad (med logo)", "bredde": 180, "kolonner": [40, 70, 70],
    "rader": [
        {"hoyde": 10.5, "celler": [{"felt": "logo", "radspenn": 3}, {"felt": "prosjekt"}, {"felt": "tegning"}]},
        {"hoyde": 10.5, "celler": [{"felt": "tiltak"}, {"felt": "adresse"}]},
        {"hoyde": 10.5, "celler": [{"felt": "tiltakshaver"}, {"felt": "ansvarlig"}]},
        {"hoyde": 10.5, "celler": [{"felt": "nummer"}, {"felt": "malestokk"}, {"felt": "vedlegg"}]},
        {"hoyde": 10.5, "celler": [{"felt": "dato"}, {"felt": "rev"}, {"felt": "tegnet"}]},
    ],
}
ARBEID = {
    "navn": "Arbeidstegning (kontroll og godkjenning)", "bredde": 190, "kolonner": [50, 50, 45, 45],
    "rader": [
        {"hoyde": 12, "celler": [{"felt": "prosjekt", "spenn": 2, "storrelse": 3.8, "fet": True}, {"felt": "logo", "spenn": 2, "radspenn": 2}]},
        {"hoyde": 10.5, "celler": [{"felt": "tegning", "spenn": 2}]},
        {"hoyde": 9, "celler": [{"felt": "fag"}, {"felt": "fase"}, {"felt": "status"}, {"felt": "malestokk"}]},
        {"hoyde": 9, "celler": [{"felt": "tegnet"}, {"felt": "kontrollert"}, {"felt": "godkjent"}, {"felt": "dato"}]},
        {"hoyde": 12, "celler": [{"felt": "nummer", "spenn": 3, "storrelse": 4.6, "fet": True}, {"felt": "rev", "storrelse": 4.6, "fet": True}]},
    ],
}
KOMPAKT = {
    "navn": "Kompakt (A4/A3, én linje med logo)", "bredde": 180, "kolonner": [30, 70, 40, 20, 20],
    "rader": [
        {"hoyde": 9, "celler": [{"felt": "logo", "radspenn": 2}, {"felt": "tegning", "fet": True}, {"felt": "nummer", "fet": True}, {"felt": "rev"}, {"felt": "malestokk"}]},
        {"hoyde": 8, "celler": [{"felt": "prosjekt"}, {"felt": "dato"}, {"felt": "tegnet", "spenn": 2}]},
    ],
}
FIRMA = {
    "navn": "Firma øverst (logo, firma og ansvarlig)", "bredde": 180, "kolonner": [60, 60, 60],
    "rader": [
        {"hoyde": 16, "celler": [{"felt": "logo"}, {"felt": "firma", "spenn": 2, "storrelse": 4.2, "fet": True, "visEtikett": False}]},
        {"hoyde": 10.5, "celler": [{"felt": "prosjekt", "spenn": 2}, {"felt": "byggnavn"}]},
        {"hoyde": 10.5, "celler": [{"felt": "adresse", "spenn": 2}, {"felt": "gnrbnr"}]},
        {"hoyde": 10.5, "celler": [{"felt": "tegning", "spenn": 2, "fet": True}, {"felt": "malestokk"}]},
        {"hoyde": 10.5, "celler": [{"felt": "tegnet"}, {"felt": "kontrollert"}, {"felt": "dato"}]},
        {"hoyde": 12, "celler": [{"felt": "nummer", "spenn": 2, "storrelse": 4.6, "fet": True}, {"felt": "rev", "storrelse": 4.6, "fet": True}]},
    ],
}
ENTREPRENOR = {
    "navn": "Entreprenør (fag, status og godkjenning)", "bredde": 200, "kolonner": [45, 45, 40, 35, 35],
    "rader": [
        {"hoyde": 13, "celler": [{"felt": "logo", "radspenn": 2}, {"felt": "prosjekt", "spenn": 2, "storrelse": 3.8, "fet": True}, {"felt": "tiltakshaver", "spenn": 2}]},
        {"hoyde": 10, "celler": [{"felt": "tegning", "spenn": 2}, {"felt": "fag"}, {"felt": "fase"}]},
        {"hoyde": 9, "celler": [{"felt": "status"}, {"felt": "tegnet"}, {"felt": "kontrollert"}, {"felt": "godkjent"}, {"felt": "dato"}]},
        {"hoyde": 12, "celler": [{"felt": "nummer", "spenn": 3, "storrelse": 4.6, "fet": True}, {"felt": "malestokk"}, {"felt": "rev", "storrelse": 4.6, "fet": True}]},
    ],
}
INNEBYGDE = [STANDARD, SOKNAD, ARBEID, KOMPAKT, FIRMA, ENTREPRENOR]


class Tittelfelt:
    def tittelfeltmaler(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Tittelfelt") or {}
        try:
            egne = json.loads(d.get("Maler") or "[]")
        except Exception:
            egne = []
        return {"innebygde": INNEBYGDE, "egne": egne, "aktiv": d.get("Aktiv") or STANDARD["navn"], "felt": FELT}

    def sett_tittelfeltmaler(self, egne, aktiv):
        for m in egne:
            self._sjekk_mal(m)

        def fn():
            p = self.f.by_type("IfcProject")[0]
            eks = (uel.get_psets(p) or {}).get("ViddeArch_Tittelfelt")
            ps = self.f.by_id(eks["id"]) if eks else API("pset.add_pset", self.f, product=p, name="ViddeArch_Tittelfelt")
            API("pset.edit_pset", self.f, pset=ps, properties={"Maler": json.dumps(egne, ensure_ascii=False), "Aktiv": aktiv})
            return {"aktiv": aktiv}, set()
        return self.kjor(fn)[0]

    def sett_tittelfeltmaler_uten_historikk(self, egne, aktiv):
        p = self.f.by_type("IfcProject")[0]
        self._pset(p, "ViddeArch_Tittelfelt", {"Maler": json.dumps(egne, ensure_ascii=False), "Aktiv": aktiv})

    @staticmethod
    def _sjekk_mal(m):
        if not m.get("navn"):
            raise ValueError("Tittelfeltet må ha et navn")
        k = m.get("kolonner") or []
        if not k or any(float(x) <= 0 for x in k):
            raise ValueError("Tittelfeltet må ha minst én kolonne med bredde over 0")
        if not m.get("rader"):
            raise ValueError("Tittelfeltet må ha minst én rad")
        for r in m["rader"]:
            if float(r.get("hoyde", 0)) <= 0:
                raise ValueError("Hver rad i tittelfeltet må ha en høyde over 0")

    def aktiv_tittelfeltmal(self):
        try:
            d = self.tittelfeltmaler()
        except Exception:
            return STANDARD
        for m in d["egne"] + d["innebygde"]:
            if m.get("navn") == d["aktiv"]:
                return m
        return STANDARD

    def svg_tittelfelt(self, mal, verdier, x_hoyre, y_bunn):
        """Tegner tittelfeltet fra malen med høyre nedre hjørne i (x_hoyre, y_bunn). Svarer (svg, bredde, høyde)."""
        kol = [float(x) for x in mal["kolonner"]]
        B = sum(kol)
        rader = mal["rader"]
        H = sum(float(r.get("hoyde", 10)) for r in rader)
        x0, y0 = x_hoyre - B, y_bunn - H
        ut = [f'<rect x="{x0}" y="{y0}" width="{B}" height="{H}" fill="#fff" stroke="#111" stroke-width="0.35"/>']
        opptatt = set()  # (rad, kol) dekket av radspenn fra rader over
        y = y0
        rad_y = [y0]
        for r in rader:
            rad_y.append(rad_y[-1] + float(r.get("hoyde", 10)))
        for ri, r in enumerate(rader):
            ci = 0
            for c in r.get("celler", []):
                while (ri, ci) in opptatt:
                    ci += 1
                if ci >= len(kol):
                    break
                spenn = max(1, min(int(c.get("spenn", 1)), len(kol) - ci))
                rs = max(1, min(int(c.get("radspenn", 1)), len(rader) - ri))
                for a in range(rs):
                    for b in range(spenn):
                        opptatt.add((ri + a, ci + b))
                cx = x0 + sum(kol[:ci])
                cw = sum(kol[ci:ci + spenn])
                cy = rad_y[ri]
                ch = rad_y[ri + rs] - cy
                ut.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" fill="none" stroke="#111" stroke-width="0.18"/>')
                felt = c.get("felt", "")
                if felt == "logo":
                    if verdier.get("logo"):
                        ut.append(f'<image href="{html.escape(verdier["logo"])}" x="{cx + 1.5}" y="{cy + 1.5}" width="{cw - 3}" height="{ch - 3}" preserveAspectRatio="xMidYMid meet"/>')
                    ci += spenn
                    continue
                etikett = c.get("etikett") or (FELT_SPRAK.get(self.tegningssprak(), {}).get(felt) if hasattr(self, "tegningssprak") else None) or FELT.get(felt, felt)
                verdi = c.get("tekst", "") if felt == "tekst" else str(verdier.get(felt, "") or "")
                if c.get("visEtikett", True) and felt != "tekst":
                    ut.append(f'<text x="{cx + 1.5}" y="{cy + 3}" font-size="1.8" fill="#555">{html.escape(etikett)}</text>')
                st = float(c.get("storrelse") or (3.2 if len(verdi) < cw / 2.1 else 2.4))
                vekt = ' font-weight="600"' if c.get("fet") else ""
                maks = max(4, int(cw / (st * 0.55)))
                ut.append(f'<text x="{cx + 1.5}" y="{cy + ch - 2.2}" font-size="{st}"{vekt} fill="#111">{html.escape(verdi[:maks])}</text>')
                ci += spenn
            y += float(r.get("hoyde", 10))
        return "".join(ut), B, H

    def tegningssprak(self):
        """Språket på etikettene i tittelfeltet: nb (standard), en, de eller pl."""
        try:
            d = uel.get_pset(self.f.by_type("IfcProject")[0], "ViddeArch_Tegning") or {}
            return d.get("Sprak") or "nb"
        except Exception:
            return "nb"

    def sett_tegningssprak(self, sprak):
        if sprak not in ("nb", "en", "de", "pl"):
            raise ValueError("Ukjent språk")

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Tegning", {"Sprak": sprak})
            return {"sprak": sprak}, set()
        return self.kjor(fn)[0]

    def tittelverdier(self, tegning, skala, format, felt):
        dato = felt.get("dato") or datetime.date.today().strftime("%d.%m.%Y")
        rev = felt.get("revisjon") or ((self.revisjoner_for(tegning) or [{}])[-1].get("rev", "") if self.f is not None else "")
        v = {k: felt.get(k, "") for k in FELT}
        v.update({"prosjekt": felt.get("prosjekt") or (self.f.by_type("IfcProject")[0].Name or ""), "tegning": felt.get("tegning") or tegning.get("navn", ""),
                  "malestokk": f"{self.skalatekst(skala)} ({format})", "dato": dato, "rev": rev, "ansvarlig": felt.get("ansvarlig") or felt.get("firma") or "",
                  "logo": felt.get("logo") or "", "signatur": felt.get("signatur") or (self.signaturtekst() if hasattr(self, "signaturtekst") and self.f is not None else "")})
        return v
