# ViddeArch – signering: den ansvarlige personen signerer en beregning eller kontroll (statikk, brann, U-verdi/energi, lyd, UU).
# Signaturen lagres på prosjektet i IFC-en med navn, rolle, bedrift, organisasjonsnummer, dato og et fingeravtrykk (SHA-256)
# av resultatet. Endres modellen slik at resultatet blir et annet, vises signaturen som «endret etter signering».
# Er brukeren knyttet til en bedrift, står bedriften som ansvarlig, og personen som signerte vises.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import datetime
import hashlib
import json

import ifcopenshell.util.element as uel

PSET = "ViddeArch_Signatur_"   # + fag
FAG = {
    "statikk": ("Statikk", "statikk"),
    "brann": ("Brann", "brannkontroll"),
    "energi": ("U-verdi og energi", "energigrunnlag"),
    "lyd": ("Lyd", "lydkontroll"),
    "uu": ("Universell utforming", "foresla_snusirkler"),
}
FELTER = (("navn", "Navn"), ("rolle", "Rolle"), ("bedrift", "Bedrift"), ("orgnr", "Organisasjonsnummer"),
          ("epost", "Epost"), ("brukerId", "BrukerId"), ("dato", "Dato"), ("fingeravtrykk", "Fingeravtrykk"), ("kommentar", "Kommentar"), ("verifisert", "Verifisert"))


def _normal(v):
    """Gjør resultatet stabilt før det hashes: avrunder tall og sorterer nøkler, så små flyttallsforskjeller ikke gir nytt avtrykk."""
    if isinstance(v, float):
        return round(v, 4)
    if isinstance(v, dict):
        return {str(k): _normal(x) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}
    if isinstance(v, (list, tuple)):
        return [_normal(x) for x in v]
    if isinstance(v, (str, int, bool)) or v is None:
        return v
    return str(v)


class Signering:
    def _signaturgrunnlag(self, fag):
        if fag not in FAG:
            raise ValueError("Ukjent fag for signering")
        return getattr(self, FAG[fag][1])()

    def fingeravtrykk(self, fag):
        tekst = json.dumps(_normal(self._signaturgrunnlag(fag)), ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(tekst.encode("utf-8")).hexdigest()

    def _signatur_raa(self, fag):
        d = uel.get_pset(self.f.by_type("IfcProject")[0], PSET + fag) or {}
        if not d.get("Navn"):
            return None
        return {k: d.get(n) or "" for k, n in FELTER}

    def signaturer(self, kontroller=True):
        """Status for hvert fag: usignert, gyldig eller endret (resultatet er annerledes enn da det ble signert)."""
        ut = []
        for fag, (navn, _) in FAG.items():
            s = self._signatur_raa(fag)
            rad = {"fag": fag, "navn": navn, "status": "usignert", "signatur": s}
            if s:
                rad["status"] = "gyldig"
                if kontroller:
                    try:
                        if self.fingeravtrykk(fag) != s["fingeravtrykk"]:
                            rad["status"] = "endret"
                    except Exception as e:  # grunnlaget kan ikke beregnes nå (f.eks. ingen bærende deler)
                        rad["status"] = "endret"
                        rad["merknad"] = str(e)
                rad["ansvarlig"] = s["bedrift"] or s["navn"]
            ut.append(rad)
        return ut

    def signer(self, fag, navn, rolle="", bedrift="", orgnr="", epost="", brukerId="", kommentar="", verifisert=False):
        navn = (navn or "").strip()
        if not navn:
            raise ValueError("Du må være innlogget for å signere – navnet til den som signerer mangler")
        if fag not in FAG:
            raise ValueError("Ukjent fag for signering")
        avtrykk = self.fingeravtrykk(fag)
        verdi = {"Navn": navn, "Rolle": rolle or "", "Bedrift": bedrift or "", "Organisasjonsnummer": orgnr or "", "Epost": epost or "",
                 "BrukerId": str(brukerId or ""), "Dato": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "Fingeravtrykk": avtrykk,
                 "Kommentar": kommentar or "", "Verifisert": "ja" if verifisert else "nei"}

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET + fag, verdi)
            return {"fag": fag, "status": "gyldig", "fingeravtrykk": avtrykk}, set()
        return self.kjor(fn)[0]

    def fjern_signatur(self, fag):
        if fag not in FAG:
            raise ValueError("Ukjent fag for signering")

        def fn():
            p = self.f.by_type("IfcProject")[0]
            for rel in list(getattr(p, "IsDefinedBy", []) or []):
                ps = rel.RelatingPropertyDefinition
                if rel.is_a("IfcRelDefinesByProperties") and ps.is_a("IfcPropertySet") and ps.Name == PSET + fag:
                    import ifcopenshell.api as api
                    api.run("pset.remove_pset", self.f, product=p, pset=ps)
            return {"fag": fag, "status": "usignert"}, set()
        return self.kjor(fn)[0]

    def signaturtekst(self, kontroller=False):
        """Kort tekst til tittelfeltet: én linje per signert fag."""
        deler = []
        for r in self.signaturer(kontroller):
            s = r["signatur"]
            if not s:
                continue
            hvem = s["navn"] + (f" ({s['bedrift']})" if s["bedrift"] else "")
            dato = (s["dato"] or "")[:10]
            merke = (" – endret etter signering" if r["status"] == "endret" else "") + ("" if s.get("verifisert") == "ja" else " (ikke verifisert konto)")
            deler.append(f"{r['navn']}: {hvem} {dato}{merke}")
        return "; ".join(deler)

    def signaturrapport(self, sti):
        import html as H
        rader = []
        for r in self.signaturer(True):
            s = r["signatur"] or {}
            farge = {"gyldig": "#1d7a3a", "endret": "#b3261e", "usignert": "#666"}[r["status"]]
            tekst = {"gyldig": "Gyldig", "endret": "Endret etter signering", "usignert": "Ikke signert"}[r["status"]]
            rader.append("<tr>" + "".join(f"<td>{H.escape(str(x))}</td>" for x in (r["navn"], s.get("navn", ""), s.get("rolle", ""),
                         s.get("bedrift", ""), s.get("orgnr", ""), s.get("dato", ""))) +
                         f'<td style="color:{farge};font-weight:600">{tekst}</td><td style="font-family:monospace;font-size:10px">{H.escape(s.get("fingeravtrykk", "")[:16])}</td></tr>')
        prosjekt = H.escape(self.f.by_type("IfcProject")[0].Name or "")
        side = (f'<!DOCTYPE html><html lang="nb"><meta charset="utf-8"><title>Signaturer – {prosjekt}</title>'
                '<style>body{font:13px system-ui,sans-serif;margin:24px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:5px 7px;text-align:left}th{background:#f2f2f2}</style>'
                f"<h1>Signaturer – {prosjekt}</h1><p>Utskrevet {datetime.date.today().strftime('%d.%m.%Y')}. "
                "Er bedriften oppgitt, er det bedriften som står ansvarlig; personen er den som signerte.</p>"
                "<table><tr><th>Fag</th><th>Signert av</th><th>Rolle</th><th>Bedrift</th><th>Org.nr.</th><th>Dato</th><th>Status</th><th>Fingeravtrykk</th></tr>"
                + "".join(rader) + "</table></html>")
        with open(sti, "w", encoding="utf-8") as fh:
            fh.write(side)
        return {"sti": sti}
