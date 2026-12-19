# ViddeArch – layoutbok: ark med flere tegninger (plan, snitt, fasader, detaljer) i hver sin målestokk,
# felles tittelfelt og tegningstittel under hver tegning.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import datetime
import html
import json
import re
import uuid

import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
AUTOTEKST = ("prosjekt", "ark", "nummer", "dato", "side", "antall", "format", "adresse", "gnrbnr", "tiltakshaver", "ansvarlig", "firma")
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

    # ---------------------------------------------------------------- masterark
    def masterark(self):
        """Felles maler for mange ark: arkstørrelse, tittelfelt, stil på tegningstitler, logo/bilder og faste tekster med autotekst."""
        p = (self.f.by_type("IfcProject") or [None])[0]
        d = uel.get_pset(p, "ViddeArch_Layouter") if p else None
        try:
            liste = json.loads((d or {}).get("Master") or "[]")
        except Exception:
            liste = []
        return {"master": liste if isinstance(liste, list) else [], "autotekst": list(AUTOTEKST)}

    def sett_masterark(self, liste):
        ren, navn = [], set()
        for m in liste or []:
            n = str(m.get("navn") or "").strip()
            if not n:
                raise ValueError("Masterarket må ha et navn")
            if n in navn:
                raise ValueError(f"Masterarket «{n}» finnes to ganger")
            navn.add(n)
            if m.get("ark", "A3") not in ARKMAAL:
                raise ValueError("Ukjent arkstørrelse")
            tekster = []
            for t in m.get("tekster") or []:
                if not str(t.get("tekst") or "").strip():
                    continue
                try:
                    tekster.append({"tekst": str(t["tekst"])[:200], "x": float(t.get("x", 25)), "y": float(t.get("y", 10)), "h": max(1.0, min(20.0, float(t.get("h", 3)))),
                                    "fet": bool(t.get("fet"))})
                except (TypeError, ValueError):
                    raise ValueError("Plasseringen av teksten må være tall (mm på arket)")
            bilder = [b for b in (m.get("bilder") or []) if str(b.get("data") or "").startswith("data:image/")]
            ren.append({"id": m.get("id") or uuid.uuid4().hex[:10], "navn": n, "ark": m.get("ark", "A3"), "tittelfelt": str(m.get("tittelfelt") or ""),
                        "tittelstil": m.get("tittelstil") or "standard", "skalastav": m.get("skalastav", True) is not False, "tekster": tekster, "bilder": bilder})
        ids = {m["id"] for m in ren}

        def fn():
            p = self.f.by_type("IfcProject")[0]
            d = uel.get_pset(p, "ViddeArch_Layouter")
            ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=p, name="ViddeArch_Layouter")
            lay = self.layouter()["layouter"]
            for x in lay:
                if x.get("master") and x["master"] not in ids:
                    x.pop("master")  # masteren er slettet – arket beholder det det hadde
                elif x.get("master"):
                    x["ark"] = next(m["ark"] for m in ren if m["id"] == x["master"])
            API("pset.edit_pset", self.f, pset=ps, properties={"Master": json.dumps(ren, ensure_ascii=False), "Liste": json.dumps(lay, ensure_ascii=False)})
            return {"master": ren}, set()
        return self.kjor(fn)[0]

    def sett_layout_master(self, layout_ids, master_id):
        m = self._master(master_id) if master_id else None
        if master_id and m is None:
            raise ValueError("Masterarket finnes ikke")
        liste = self.layouter()["layouter"]
        n = 0
        for lay in liste:
            if lay["id"] in (layout_ids or []):
                if m:
                    lay["master"] = m["id"]
                    lay["ark"] = m["ark"]
                else:
                    lay.pop("master", None)
                n += 1
        if not n:
            raise ValueError("Velg ett eller flere ark")
        return self.sett_layouter(liste)

    def _master(self, mid):
        return next((x for x in self.masterark()["master"] if x["id"] == mid), None) if mid else None

    def _mal_med_navn(self, navn):
        if not navn:
            return None
        d = self.tittelfeltmaler()
        return next((m for m in d["egne"] + d["innebygde"] if m.get("navn") == navn), None)

    def ny_layout(self, navn, ark="A3", tegninger=None, master=None):
        liste = self.layouter()["layouter"]
        lay = {"id": uuid.uuid4().hex[:10], "navn": navn, "ark": ark, "nummer": "", "tegninger": []}
        m = self._master(master)
        if master and m is None:
            raise ValueError("Masterarket finnes ikke")
        if m:
            lay["master"], lay["ark"] = m["id"], m["ark"]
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
        mst = self._master(lay.get("master"))
        ark = (mst or {}).get("ark") or lay.get("ark", "A3")
        skala0 = lay["tegninger"][0]["skala"] if lay["tegninger"] else 100
        harplan = any((alle.get(p["tegning"]) or {}).get("type") == "plan" for p in lay["tegninger"])
        deler = []
        stil = lay.get("tittelstil") or (mst or {}).get("tittelstil") or "standard"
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
                             {**self.tittelfelt(None, felt or {}), **({"mal": self._mal_med_navn(mst.get("tittelfelt"))} if mst and self._mal_med_navn(mst.get("tittelfelt")) else {}),
                              **({"skalastav": False} if mst and not mst.get("skalastav", True) else {}), "tegning": lay["navn"], "nummer": lay.get("nummer") or (felt or {}).get("nummer") or "", "revisjoner": revs})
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
        if mst:
            alle_lay = self.layouter()["layouter"]
            fyll = {"prosjekt": self.f.by_type("IfcProject")[0].Name or "", "ark": lay["navn"], "nummer": lay.get("nummer") or "",
                    "dato": datetime.date.today().strftime("%d.%m.%Y"), "side": str(next((i + 1 for i, x in enumerate(alle_lay) if x["id"] == lay["id"]), 1)),
                    "antall": str(len(alle_lay)), "format": ark, **{k: v for k, v in self.prosjektinfo().items() if isinstance(v, str)}}
            for tx in mst.get("tekster") or []:
                tekst = re.sub(r"\{(\w+)\}", lambda mm: str(fyll.get(mm.group(1), mm.group(0))), tx["tekst"])
                deler.append(f'<text x="{tx["x"]:.2f}" y="{tx["y"]:.2f}" font-size="{tx["h"]:.2f}"{" font-weight=\"700\"" if tx.get("fet") else ""} fill="#111" data-master="1">{html.escape(tekst)}</text>')
        for b in list((mst or {}).get("bilder") or []) + list(lay.get("bilder") or []):
            d = str(b.get("data") or "")
            if not d.startswith("data:image/"):
                continue
            deler.append(f'<g data-tegning="bilde:{html.escape(str(b.get("id")))}"><image href="{html.escape(d)}" x="{float(b.get("x", 25)):.2f}" y="{float(b.get("y", 14)):.2f}" '
                         f'width="{float(b.get("b", 80)):.2f}" height="{float(b.get("h", 60)):.2f}" preserveAspectRatio="xMidYMid meet"/>'
                         + (f'<text x="{float(b.get("x", 25)):.2f}" y="{float(b.get("y", 14)) + float(b.get("h", 60)) + 5:.2f}" font-size="3" fill="#111">{html.escape(str(b.get("tekst") or ""))}</text>' if b.get("tekst") else "")
                         + "</g>")
        if lay.get("nokkelplan"):
            try:
                deler.append(self._nokkelplan_svg(ark, tegnet, alle))
            except Exception:
                pass
        i = ramme.rfind("</svg>")
        return {"svg": ramme[:i] + "".join(deler) + ramme[i:], "ark": ark, "navn": lay["navn"]}

    def _nokkelplan_svg(self, ark, tegnet, alle):
        """Nøkkelplan: fotavtrykket av bygget i liten målestokk over tittelfeltet, med utsnittene på arket markert."""
        from shapely.geometry import box
        fot = self.fotavtrykk() if hasattr(self, "fotavtrykk") else None
        if fot is None or fot.is_empty:
            return ""
        W, H = ARKMAAL.get(ark, ARKMAAL["A3"])
        bw, bh = 52.0, 38.0
        bx, by = W - 12 - bw - 2, H - 12 - 66 - bh - 6
        x0, y0, x1, y1 = fot.bounds
        k = min((bw - 8) / max(x1 - x0, 1e-6), (bh - 12) / max(y1 - y0, 1e-6))
        ox, oy = bx + (bw - (x1 - x0) * k) / 2, by + 8 + (bh - 12 - (y1 - y0) * k) / 2
        X = lambda x: ox + (x - x0) * k
        Y = lambda y: oy + (y1 - y) * k
        ut = [f'<g data-nokkelplan="1"><rect x="{bx:.2f}" y="{by:.2f}" width="{bw:.2f}" height="{bh:.2f}" fill="#fff" stroke="#111" stroke-width="0.35"/>',
              f'<text x="{bx + 2:.2f}" y="{by + 4.5:.2f}" font-size="3" font-weight="600" fill="#111">Nøkkelplan</text>']
        def sti(g):
            return "M" + "L".join(f"{X(a):.2f},{Y(b):.2f}" for a, b in list(g.exterior.coords)) + "Z"
        # utsnittene på arket (planer og detaljer har koordinater i plan)
        for p, t in tegnet:
            tdef = alle.get(p["tegning"]) or {}
            if not tdef.get("etasje") and tdef.get("type") not in ("situasjon", "takplan", "utsetting"):
                continue
            ux0, uy0, ux1, uy1 = (tdef["boks"] if tdef.get("boks") else self._grenser(t["prim"], p["skala"]))
            u = box(min(ux0, ux1), min(uy0, uy1), max(ux0, ux1), max(uy0, uy1)).intersection(fot.buffer(0.5))
            for g in getattr(u, "geoms", [u]):
                if hasattr(g, "exterior") and not g.is_empty:
                    ut.append(f'<path d="{sti(g)}" fill="#fca5a5" fill-opacity="0.6" stroke="#dc2626" stroke-width="0.3"/>')
        for g in getattr(fot, "geoms", [fot]):
            ut.append(f'<path d="{sti(g)}" fill="none" stroke="#111" stroke-width="0.5"/>')
        ut.append("</g>")
        return "".join(ut)

    def _tegningstittel(self, stil, x, y, tittel, skala, nr, bredde):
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
