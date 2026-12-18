# ViddeArch – oversendelser (som Transmittals i ArchiCAD): logg over hvilke ark som er sendt til hvem, når, med hvilket
# formål og hvilken revisjon arket hadde. Gir oversendelsesbrev (HTML til utskrift/PDF) og CSV, og viser per ark
# om det er endret siden sist det ble sendt.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import csv
import datetime as dt
import html
import io
import json
import uuid
import ifcopenshell.util.element as uel

PSET = "ViddeArch_Oversendelser"
FORMAL = ("Til orientering", "Til kommentar", "Til godkjenning", "Til bygging", "Til anbud", "Søknad")


class Oversendelser:
    def oversendelser(self):
        p = self.f.by_type("IfcProject")[0]
        try:
            liste = json.loads((uel.get_pset(p, PSET) or {}).get("Liste") or "[]")
        except Exception:
            liste = []
        return {"oversendelser": liste, "formal": list(FORMAL)}

    def _ark_rev(self, lay):
        revs = self.revisjoner_for({"navn": lay.get("navn", ""), "prim": []}) if hasattr(self, "revisjoner_for") else []
        siste = revs[-1] if revs else None
        return (str(siste.get("rev")) if siste else ""), (siste.get("dato") if siste else "")

    def ny_oversendelse(self, mottaker, firma="", formal="Til orientering", ark_ids=None, format_="PDF", merknad="", dato=None):
        if not str(mottaker or "").strip():
            raise ValueError("Skriv hvem oversendelsen går til")
        if formal not in FORMAL:
            raise ValueError("Ukjent formål med oversendelsen")
        lay = {l["id"]: l for l in self.layouter()["layouter"]}
        ark_ids = [a for a in (ark_ids or []) if a in lay]
        if not ark_ids:
            raise ValueError("Velg minst ett ark som skal sendes")
        rader = []
        for a in ark_ids:
            rev, rdato = self._ark_rev(lay[a])
            rader.append({"id": a, "nummer": lay[a].get("nummer") or "", "navn": lay[a].get("navn") or "", "rev": rev, "revDato": rdato})
        ny = {"id": uuid.uuid4().hex[:10], "nr": len(self.oversendelser()["oversendelser"]) + 1, "dato": dato or dt.date.today().isoformat(),
              "mottaker": str(mottaker).strip(), "firma": str(firma or "").strip(), "formal": formal, "format": format_, "merknad": str(merknad or ""), "ark": rader}
        liste = self.oversendelser()["oversendelser"] + [ny]

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Liste": json.dumps(liste, ensure_ascii=False)})
            return {"oversendelse": ny, "oversendelser": liste}, set()
        return self.kjor(fn)[0]

    def slett_oversendelse(self, oid):
        liste = [o for o in self.oversendelser()["oversendelser"] if o.get("id") != oid]

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Liste": json.dumps(liste, ensure_ascii=False)})
            return {"oversendelser": liste}, set()
        return self.kjor(fn)[0]

    def ark_status(self):
        """Per ark: når det sist ble sendt, til hvem, med hvilken revisjon – og om revisjonen er ny siden da."""
        siste = {}
        for o in self.oversendelser()["oversendelser"]:
            for r in o.get("ark", []):
                siste[r["id"]] = {"dato": o["dato"], "mottaker": o["mottaker"], "rev": r.get("rev", ""), "nr": o.get("nr")}
        ut = []
        for l in self.layouter()["layouter"]:
            rev, _d = self._ark_rev(l)
            s = siste.get(l["id"])
            ut.append({"id": l["id"], "nummer": l.get("nummer") or "", "navn": l.get("navn") or "", "rev": rev, "sist": s,
                       "endret": bool(s) and s.get("rev", "") != rev})
        return {"ark": ut}

    def oversendelse_csv(self, oid):
        o = next((x for x in self.oversendelser()["oversendelser"] if x.get("id") == oid), None)
        if o is None:
            raise ValueError("Fant ikke oversendelsen")
        b = io.StringIO()
        w = csv.writer(b, delimiter=";")
        w.writerow(["Oversendelse", o["nr"], "Dato", o["dato"], "Til", o["mottaker"], o["firma"], "Formål", o["formal"]])
        w.writerow(["Tegningsnr.", "Tegning", "Rev.", "Rev.dato"])
        for r in o["ark"]:
            w.writerow([r["nummer"], r["navn"], r["rev"], r["revDato"] or ""])
        return {"csv": b.getvalue()}

    def oversendelse_html(self, oid):
        o = next((x for x in self.oversendelser()["oversendelser"] if x.get("id") == oid), None)
        if o is None:
            raise ValueError("Fant ikke oversendelsen")
        st = self.status()
        e = html.escape
        rader = "".join(f"<tr><td>{e(r['nummer'])}</td><td>{e(r['navn'])}</td><td>{e(r['rev'] or '–')}</td><td>{e(r['revDato'] or '')}</td></tr>" for r in o["ark"])
        return {"html": f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Oversendelse {o['nr']}</title>
<style>body{{font-family:Inter,Arial,sans-serif;margin:24mm 18mm;color:#111}}h1{{font-size:20pt;margin:0 0 4mm}}table{{border-collapse:collapse;width:100%;margin-top:6mm}}
td,th{{border-bottom:1px solid #ccc;padding:2mm 1mm;text-align:left;font-size:10pt}}th{{border-bottom:2px solid #111}}.m{{color:#555;font-size:10pt}}</style></head><body>
<h1>Oversendelse nr. {o['nr']}</h1><div class="m">{e(st.get('navn') or '')}</div>
<p><b>Til:</b> {e(o['mottaker'])}{(' – ' + e(o['firma'])) if o['firma'] else ''}<br><b>Dato:</b> {e(o['dato'])}<br><b>Formål:</b> {e(o['formal'])}<br><b>Format:</b> {e(o['format'])}</p>
{('<p>' + e(o['merknad']) + '</p>') if o['merknad'] else ''}
<table><tr><th>Tegningsnr.</th><th>Tegning</th><th>Rev.</th><th>Rev.dato</th></tr>{rader}</table></body></html>"""}

    def oversendelse_svg(self, oid):
        """Oversendelsesbrevet som A4-ark (SVG i mm), klart for PDF."""
        o = next((x for x in self.oversendelser()["oversendelser"] if x.get("id") == oid), None)
        if o is None:
            raise ValueError("Fant ikke oversendelsen")
        e = html.escape
        st = self.status()
        y = 30
        ut = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="Inter, Arial, sans-serif">',
              '<rect width="210" height="297" fill="#fff"/>']

        def tekst(x, yy, s, sz=3.6, vekt="normal", farge="#111"):
            ut.append(f'<text x="{x}" y="{yy}" font-size="{sz}" font-weight="{vekt}" fill="{farge}">{e(str(s))}</text>')
        tekst(20, y, f"Oversendelse nr. {o['nr']}", 7, "bold")
        y += 7
        tekst(20, y, st.get("navn") or "", 3.6, "normal", "#555")
        y += 10
        for k, v in (("Til", o["mottaker"] + (f" – {o['firma']}" if o["firma"] else "")), ("Dato", o["dato"]), ("Formål", o["formal"]), ("Format", o["format"])):
            tekst(20, y, k, 3.4, "bold")
            tekst(45, y, v, 3.4)
            y += 6
        if o["merknad"]:
            y += 2
            for linje in [o["merknad"][i:i + 95] for i in range(0, len(o["merknad"]), 95)][:6]:
                tekst(20, y, linje, 3.2)
                y += 5
        y += 6
        for x, h in ((20, "Tegningsnr."), (60, "Tegning"), (160, "Rev."), (175, "Rev.dato")):
            tekst(x, y, h, 3.2, "bold")
        ut.append(f'<line x1="20" y1="{y + 1.5}" x2="190" y2="{y + 1.5}" stroke="#111" stroke-width="0.35"/>')
        y += 7
        for r in o["ark"]:
            if y > 280:
                break
            tekst(20, y, r["nummer"] or "–", 3.2)
            tekst(60, y, (r["navn"] or "")[:55], 3.2)
            tekst(160, y, r["rev"] or "–", 3.2)
            tekst(175, y, r["revDato"] or "", 3.2)
            ut.append(f'<line x1="20" y1="{y + 1.8}" x2="190" y2="{y + 1.8}" stroke="#ccc" stroke-width="0.2"/>')
            y += 6.5
        ut.append("</svg>")
        return {"svg": "".join(ut)}
