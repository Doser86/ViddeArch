# ViddeArch – layoutbok: ark med flere tegninger (plan, snitt, fasader, detaljer) i hver sin målestokk,
# felles tittelfelt og tegningstittel under hver tegning, som layouter i ArchiCAD.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import html
import json
import uuid

import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
ARKMAAL = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}


class Layoutbok:
    def layouter(self):
        p = (self.f.by_type("IfcProject") or [None])[0]
        d = uel.get_pset(p, "ViddeArch_Layouter") if p else None
        try:
            return {"layouter": json.loads((d or {}).get("Liste") or "[]")}
        except Exception:
            return {"layouter": []}

    def sett_layouter(self, liste):
        def fn():
            p = self.f.by_type("IfcProject")[0]
            d = uel.get_pset(p, "ViddeArch_Layouter")
            ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=p, name="ViddeArch_Layouter")
            API("pset.edit_pset", self.f, pset=ps, properties={"Liste": json.dumps(liste, ensure_ascii=False)})
            return {"layouter": liste}, set()
        return self.kjor(fn)[0]

    def ny_layout(self, navn, ark="A3", tegninger=None):
        liste = self.layouter()["layouter"]
        lay = {"id": uuid.uuid4().hex[:10], "navn": navn, "ark": ark, "nummer": "", "tegninger": []}
        for d in tegninger or []:
            self._legg_paa(lay, d.get("tegning"), d.get("skala", 100))
        liste.append(lay)
        return self.sett_layouter(liste)

    def _storrelse(self, tdef, skala):
        t = self.tegn({**tdef, "skala": skala})
        x0, y0, x1, y1 = self._grenser(t["prim"], skala)
        k = 1000.0 / skala
        return (x1 - x0) * k, (y1 - y0) * k

    def _legg_paa(self, lay, tegning_id, skala=100):
        """Plasserer tegningen på første ledige plass (hylle-pakking fra øverst til venstre)."""
        alle = {d["id"]: d for d in self.tegninger()}
        tdef = alle.get(tegning_id)
        if tdef is None:
            raise ValueError("Fant ikke tegningen")
        if tdef.get("visning") and tdef.get("skala"):
            skala = int(tdef["skala"])  # en lagret visning har sin egen målestokk
        W, H = ARKMAAL.get(lay.get("ark", "A3"), ARKMAAL["A3"])
        w, h = self._storrelse(tdef, skala)
        venstre, topp, hoyre, bunn = 25, 14, W - 12, H - 12 - 66  # plass til tittelfeltet nederst
        bokser = [(p["x"], p["y"], p["x"] + p["b"], p["y"] + p["h"] + 9) for p in lay["tegninger"]]
        x, y, radh = venstre, topp, 0
        for _ in range(400):
            fri = all(x + w < bx0 - 35 or x > bx1 + 35 or y + h + 9 < by0 - 4 or y > by1 + 4 for bx0, by0, bx1, by1 in bokser)
            if fri and x + w <= hoyre and y + h + 9 <= bunn:
                break
            x += 10
            if x + w > hoyre:
                x, y = venstre, y + 10
            if y > bunn:
                x, y = venstre, topp
                break
        lay["tegninger"].append({"tegning": tegning_id, "skala": int(skala), "x": float(x), "y": float(y), "b": float(w), "h": float(h), "navn": tdef.get("navn", "")})
        return lay

    def legg_paa_layout(self, layout_id, tegning_id, skala=100):
        liste = self.layouter()["layouter"]
        for lay in liste:
            if lay["id"] == layout_id:
                self._legg_paa(lay, tegning_id, skala)
        return self.sett_layouter(liste)

    def svg_layout(self, layout_id, felt=None):
        lay = next((x for x in self.layouter()["layouter"] if x["id"] == layout_id), None)
        if lay is None:
            raise ValueError("Fant ikke arket")
        alle = {d["id"]: d for d in self.tegninger()}
        ark = lay.get("ark", "A3")
        skala0 = lay["tegninger"][0]["skala"] if lay["tegninger"] else 100
        harplan = any((alle.get(p["tegning"]) or {}).get("type") == "plan" for p in lay["tegninger"])
        deler = []
        stil = lay.get("tittelstil") or "standard"
        nr = 0
        tegnet = []
        koder = set()
        for p in lay["tegninger"]:
            tdef = alle.get(p["tegning"])
            if tdef is None:
                continue
            t = self.tegn({**tdef, "skala": p["skala"]})
            tegnet.append((p, t))
            koder |= {str(q.get("revkode")) for q in t["prim"] if q.get("revkode")}
        # revisjonene som gjelder arket: skyer i tegningene på det, eller arket er valgt i revisjonen
        revs = self.revisjoner_for({"navn": lay["navn"], "prim": [{"revkode": k} for k in koder]})
        ramme = self.svg_ark({"prim": [], "navn": lay["navn"], "type": "plan" if harplan else "layout"}, skala0, ark,
                             {**self.tittelfelt(None, felt or {}), "tegning": lay["navn"], "nummer": lay.get("nummer") or (felt or {}).get("nummer") or "", "revisjoner": revs})
        skalaer = sorted({p["skala"] for p in lay["tegninger"]})
        if len(skalaer) > 1:
            ramme = ramme.replace(html.escape(f"{self.skalatekst(skala0)} ({ark})"), "Som vist (" + ark + ")").replace(f"{self.skalatekst(skala0)} ({ark})", "Som vist (" + ark + ")")
        for p, t in tegnet:
            nr += 1
            x0, y0, x1, y1 = self._grenser(t["prim"], p["skala"])
            k = 1000.0 / p["skala"]
            ox, oy = p["x"] - x0 * k, p["y"] + y1 * k
            innhold = self.svg_tegning(t["prim"], p["skala"], ox, oy)
            ty = p["y"] + (y1 - y0) * k + 6
            tittel = html.escape(t.get("navn") or p.get("navn") or "")
            deler.append(f'<g data-tegning="{html.escape(p["tegning"])}">{innhold}'
                         + self._tegningstittel(stil, p["x"], ty, tittel, p["skala"], str(p.get("nr") or nr), min(70, (x1 - x0) * k)) + '</g>')
        # bilder på arket (illustrasjoner, render, kart, logo) – kan dras som tegningene
        for b in lay.get("bilder") or []:
            d = str(b.get("data") or "")
            if not d.startswith("data:image/"):
                continue
            deler.append(f'<g data-tegning="bilde:{html.escape(str(b.get("id")))}"><image href="{html.escape(d)}" x="{float(b.get("x", 25)):.2f}" y="{float(b.get("y", 14)):.2f}" '
                         f'width="{float(b.get("b", 80)):.2f}" height="{float(b.get("h", 60)):.2f}" preserveAspectRatio="xMidYMid meet"/>'
                         + (f'<text x="{float(b.get("x", 25)):.2f}" y="{float(b.get("y", 14)) + float(b.get("h", 60)) + 5:.2f}" font-size="3" fill="#111">{html.escape(str(b.get("tekst") or ""))}</text>' if b.get("tekst") else "")
                         + "</g>")
        i = ramme.rfind("</svg>")
        return {"svg": ramme[:i] + "".join(deler) + ramme[i:], "ark": ark, "navn": lay["navn"]}

    @staticmethod
    def _tegningstittel(stil, x, y, tittel, skala, nr, bredde):
        """Tegningstittel under hver tegning på arket. standard: tittel, strek og målestokk. nummer: sirkel med
        tegningsnummeret til venstre, tittel over streken og målestokk under (vanlig i norske tegningssett). ingen: uten tittel."""
        if stil == "ingen":
            return ""
        if stil == "nummer":
            r = 4.2
            cx, cy = x + r, y + 3.0  # sirkelen holder seg under tegningen (også under tekst helt nederst)
            tx = x + 2 * r + 2.5
            return (f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="none" stroke="#111" stroke-width="0.5"/>'
                    f'<text x="{cx:.2f}" y="{cy + 1.4:.2f}" font-size="4" font-weight="700" fill="#111" text-anchor="middle">{html.escape(nr)}</text>'
                    f'<text x="{tx:.2f}" y="{cy - 1.2:.2f}" font-size="3.4" font-weight="600" fill="#111">{tittel}</text>'
                    f'<line x1="{tx:.2f}" y1="{cy:.2f}" x2="{tx + max(40, bredde - 2 * r - 2.5):.2f}" y2="{cy:.2f}" stroke="#111" stroke-width="0.35"/>'
                    f'<text x="{tx:.2f}" y="{cy + 3.6:.2f}" font-size="2.4" fill="#444">{html.escape(self.skalatekst(skala))}</text>')
        return (f'<text x="{x:.2f}" y="{y:.2f}" font-size="3.4" font-weight="600" fill="#111">{tittel}</text>'
                f'<text x="{x:.2f}" y="{y + 4.2:.2f}" font-size="2.4" fill="#444">{html.escape(self.skalatekst(skala))}</text>'
                f'<line x1="{x:.2f}" y1="{y + 1.2:.2f}" x2="{x + bredde:.2f}" y2="{y + 1.2:.2f}" stroke="#111" stroke-width="0.35"/>')

    def legg_bilde_paa_layout(self, layout_id, data, bredde=80.0, hoyde=None, tekst=""):
        """Legger et bilde (data-URI, PNG/JPG/SVG) på arket. Høyden følger bildets sideforhold når den er oppgitt fra brukerflaten."""
        if not str(data or "").startswith("data:image/"):
            raise ValueError("Velg et bilde (PNG, JPG eller SVG)")
        if len(data) > 6_000_000:
            raise ValueError("Bildet er for stort (over 4 MB). Lagre det mindre og prøv igjen")
        liste = self.layouter()["layouter"]
        funnet = False
        for lay in liste:
            if lay["id"] == layout_id:
                funnet = True
                b = float(bredde)
                h = float(hoyde) if hoyde else b * 0.75
                lay.setdefault("bilder", []).append({"id": uuid.uuid4().hex[:8], "data": data, "x": 25.0, "y": 14.0, "b": b, "h": h, "tekst": tekst or ""})
        if not funnet:
            raise ValueError("Fant ikke arket")
        return self.sett_layouter(liste)
