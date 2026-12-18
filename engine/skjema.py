"""Lister som tegninger på ark (som ArchiCADs interaktive skjema på layouter): dørliste, vindusliste og romliste.
Tabellen lages fra modellen hver gang arket tegnes, så den alltid stemmer med prosjektet."""

SKJEMA = {
    "liste-dor": ("Dørliste", [("Oppriss", 2.6), ("Merke", 1.6), ("Type", 4.6), ("Etasje", 2.2), ("B × H", 2.4), ("Slag", 2.2), ("Brann", 1.6), ("Lyd", 1.4), ("Ute", 1.0)]),
    "liste-vindu": ("Vindusliste", [("Oppriss", 2.6), ("Merke", 1.6), ("Type", 4.6), ("Etasje", 2.2), ("B × H", 2.4), ("Brystning", 2.0), ("U-verdi", 1.8), ("Ute", 1.0)]),
    "liste-overflater": ("Romskjema med overflater", [("Nr.", 1.2), ("Rom", 3.2), ("Gulv", 3.6), ("m²", 1.3), ("Vegg", 3.2), ("m²", 1.3), ("Himling", 3.2), ("m²", 1.3), ("List", 3.0), ("lm", 1.2)]),
    "liste-ark": ("Tegningsliste", [("Nr.", 1.6), ("Tittel", 6.4), ("Ark", 1.2), ("Målestokk", 2.4), ("Rev.", 1.2), ("Dato", 2.2)]),
    "liste-rom": ("Romliste", [("Nr.", 1.4), ("Navn", 4.8), ("Etasje", 2.2), ("Areal m²", 2.0), ("Høyde", 1.6), ("Volum m³", 2.0)]),
}
SLAG = {"ROLLINGUP": "Leddport", "SINGLE_SWING_LEFT": "Venstre", "SINGLE_SWING_RIGHT": "Høyre", "DOUBLE_DOOR_SINGLE_SWING": "Dobbel", "SLIDING_TO_LEFT": "Skyve", "SLIDING_TO_RIGHT": "Skyve"}


def figur_prim(art, b, h, slag, apning, felt, x0, y0, x1, y1):
    """Lite oppriss av en dør eller et vindu i en tabellcelle (sett utenfra): åpningslinjene møtes på hengselsiden."""
    if not b or not h:
        return []
    k = min((x1 - x0 - 0.3) / b, (y1 - y0 - 0.3) / h)
    w, H = b * k, h * k
    ax, ay = x0 + (x1 - x0 - w) / 2, y0 + (y1 - y0 - H) / 2
    L = lambda a, c, lag="symbol", **ek: {"t": "linje", "a": a, "b": c, "lag": lag, **ek}
    ut = [L((ax, ay), (ax + w, ay), "kutt"), L((ax + w, ay), (ax + w, ay + H), "kutt"), L((ax + w, ay + H), (ax, ay + H), "kutt"), L((ax, ay + H), (ax, ay), "kutt")]
    slag = slag or ""
    if art == "dør":
        if slag == "ROLLINGUP":
            n = max(3, round(h / 0.5))
            ut += [L((ax, ay + H * i / n), (ax + w, ay + H * i / n)) for i in range(1, n)]
        elif slag.startswith("SLIDING") or slag == "DOUBLE_DOOR_SLIDING":
            ym = ay + H * 0.5
            ut += [L((ax + w * 0.25, ym), (ax + w * 0.75, ym)), L((ax + w * 0.75, ym), (ax + w * 0.68, ym + H * 0.04)), L((ax + w * 0.75, ym), (ax + w * 0.68, ym - H * 0.04))]
        elif slag.startswith("DOUBLE"):
            m = ax + w / 2
            ut.append(L((m, ay), (m, ay + H)))
            ut += [L((m, ay), (ax, ay + H / 2), stiplet=True), L((m, ay + H), (ax, ay + H / 2), stiplet=True),
                   L((m, ay), (ax + w, ay + H / 2), stiplet=True), L((m, ay + H), (ax + w, ay + H / 2), stiplet=True)]
        else:
            hx, fx = (ax, ax + w) if "RIGHT" not in slag else (ax + w, ax)
            ut += [L((fx, ay), (hx, ay + H / 2), stiplet=True), L((fx, ay + H), (hx, ay + H / 2), stiplet=True)]
        return ut
    r = 0.06 * k
    ut += [L((ax + r, ay + r), (ax + w - r, ay + r)), L((ax + w - r, ay + r), (ax + w - r, ay + H - r)),
           L((ax + w - r, ay + H - r), (ax + r, ay + H - r)), L((ax + r, ay + H - r), (ax + r, ay + r))]
    felt = felt or ""
    if "VERTICAL" in felt or felt in ("TRIPLE_PANEL_TOP", "TRIPLE_PANEL_BOTTOM"):
        deler = 3 if felt == "TRIPLE_PANEL_VERTICAL" else 2
        ut += [L((ax + w * i / deler, ay + r), (ax + w * i / deler, ay + H - r)) for i in range(1, deler)]
    if "HORIZONTAL" in felt:
        deler = 3 if felt.startswith("TRIPLE") else 2
        ut += [L((ax + r, ay + H * i / deler), (ax + w - r, ay + H * i / deler)) for i in range(1, deler)]
    ap = (apning or "").lower()
    if ap.startswith("sidehengslet") or ap.startswith("dreie"):
        ut += [L((ax + w - r, ay + r), (ax + r, ay + H / 2), stiplet=True), L((ax + w - r, ay + H - r), (ax + r, ay + H / 2), stiplet=True)]
    if ap.startswith("topphengslet") or ap.startswith("dreie"):
        ut += [L((ax + r, ay + r), (ax + w / 2, ay + H - r), stiplet=True), L((ax + w - r, ay + r), (ax + w / 2, ay + H - r), stiplet=True)]
    if ap.startswith("vippe"):
        ut += [L((ax + r, ay + H / 2), (ax + w - r, ay + H / 2), stiplet=True)]
    return ut


def tabell_prim(kolonner, rader, tittel=None, figurer=None, rad_h=None):
    """Tabell som tegningsprimitiver (meter ved 1:100 = 10 × mm på arket). Første rad er overskriften.
    figurer: én funksjon per rad (eller None) som tegner i første kolonne: f(x0, y0, x1, y1) -> prim."""
    rad = 0.7
    B = sum(b for _, b in kolonner)
    prim = []
    y = 0.0
    if tittel:
        prim.append({"t": "tekst", "p": (0.0, 0.35), "tekst": tittel, "h": 3.5, "lag": "tekst", "anker": "start"})
    alle = [[k for k, _ in kolonner]] + rader
    prim.append({"t": "linje", "a": (0.0, y), "b": (B, y), "lag": "kutt"})
    for i, r in enumerate(alle):
        x = 0.0
        rh = rad if i == 0 or not rad_h else rad_h
        for (k, b), v in zip(kolonner, r):
            prim.append({"t": "tekst", "p": (x + 0.1, y - (0.48 if rh == rad else rh / 2 + 0.12)), "tekst": str(v if v is not None else ""), "h": 2.3 if i else 2.5, "lag": "tekst", "anker": "start"})
            x += b
        if i and figurer and figurer[i - 1]:
            prim += figurer[i - 1](0.0, y - rh, kolonner[0][1], y)
        y -= rh
        prim.append({"t": "linje", "a": (0.0, y), "b": (B, y), "lag": "kutt" if i == 0 else "maal"})
    x = 0.0
    for _, b in [("", 0)] + kolonner:
        x += b
        prim.append({"t": "linje", "a": (x, 0.0), "b": (x, y), "lag": "maal"})
    return prim


class Skjema:
    def skjema_defs(self):
        ut = []
        try:
            dv = self.dorvindu()["rader"]
        except Exception:
            dv = []
        if any(r["art"] == "dør" for r in dv):
            ut.append({"id": "liste-dor", "type": "liste", "navn": "Dørliste"})
        if any(r["art"] == "vindu" for r in dv):
            ut.append({"id": "liste-vindu", "type": "liste", "navn": "Vindusliste"})
        try:
            if self.romliste()["rader"]:
                ut.append({"id": "liste-rom", "type": "liste", "navn": "Romliste"})
        except Exception:
            pass
        try:
            if any(any((r.get("overflater") or {}).values()) for r in self.overflateliste()["rader"]):
                ut.append({"id": "liste-overflater", "type": "liste", "navn": "Romskjema med overflater"})
        except Exception:
            pass
        try:
            if self._forklaring_rader():
                ut.append({"id": "liste-forklaring", "type": "liste", "navn": "Tegnforklaring"})
        except Exception:
            pass
        try:
            if self.layouter()["layouter"]:
                ut.append({"id": "liste-ark", "type": "liste", "navn": "Tegningsliste"})
        except Exception:
            pass
        return ut

    def _forklaring_rader(self):
        """Materialene i sjiktene (vegger, dekker, tak) og skravurmønstrene i 2D, hver med fyll og skravur som på tegningene."""
        import sjikt as _sj
        sett, rader = set(), []
        for kl in ("IfcWall", "IfcSlab", "IfcRoof", "IfcCovering"):
            for el in self.f.by_type(kl):
                try:
                    info = self._lag_bruk(el)
                except Exception:
                    info = None
                if not info:
                    continue
                for mat, t in info[3]:
                    navn = (mat.Name if mat is not None else "") or ""
                    if not navn or navn in sett or t < 1e-4:
                        continue
                    sett.add(navn)
                    kat = _sj.kategori(mat)
                    fyll, sk = _sj.STIL.get(kat, _sj.STIL["concrete"])
                    rader.append(("mat", navn, fyll, sk))
        for a in self.f.by_type("IfcAnnotation"):
            d = __import__("ifcopenshell.util.element", fromlist=["x"]).get_pset(a, "ViddeArch_Annotasjon") or {}
            if d.get("Art") in ("linje", "bue", "sirkel", "spline") and d.get("Linjetype") and d.get("Linjetype") != "Heltrukken":
                if ("linje", d["Linjetype"]) not in sett:
                    sett.add(("linje", d["Linjetype"]))
                    rader.append(("linje", d["Linjetype"], None, None))
            if d.get("Art") == "skravur":
                navn = d.get("Tekst") or "Betong"
                if ("skravur", navn) not in sett:
                    sett.add(("skravur", navn))
                    rader.append(("skravur", navn, None, None))
        return rader

    def _tegn_forklaring(self):
        """Tegnforklaring som tabell: prøvefelt med fyll og skravur og navnet ved siden av."""
        import numpy as np
        from shapely.geometry import box
        prim = [{"t": "tekst", "p": (0.0, 0.35), "tekst": "Tegnforklaring", "h": 3.5, "lag": "tekst", "anker": "start"}]
        y = 0.0
        for art, navn, fyll, sk in self._forklaring_rader():
            y -= 0.7
            b = box(0.0, y, 1.2, y + 0.5)
            if art == "mat" and fyll == "#5b6278":
                # membraner (vind- og dampsperre, folie) tegnes som en linje i sjiktene
                prim.append({"t": "linje", "a": (0.0, y + 0.25), "b": (1.2, y + 0.25), "lag": "sjikt", "stiplet": True})
            elif art == "mat":
                prim.append({"t": "flate", "ytre": list(b.exterior.coords), "hull": [], "fyll": fyll or "#ffffff", "lag": "sjikt"})
                if sk:
                    prim += self._skravur_i(b, sk, np.array([0.0, y]), np.array([0.0, y + 0.5]), np.array([1.0, 0.0]), None)
                prim.append({"t": "flate", "ytre": list(b.exterior.coords), "hull": [], "fyll": None, "lag": "kutt"})
            elif art == "linje":
                prim.append({"t": "linje", "a": (0.0, y + 0.25), "b": (1.2, y + 0.25), "lag": "symbol", "linjetype": navn})
            else:
                pts = [[0.0, y], [1.2, y], [1.2, y + 0.5], [0.0, y + 0.5]]
                prim += [q for q in self._tillegg_prim("skravur", pts, {"Tekst": navn}) if q.get("t") != "tekst"]
            prim.append({"t": "tekst", "p": (1.5, y + 0.12), "tekst": navn, "h": 2.3, "lag": "tekst", "anker": "start"})
        for q in prim:
            q.pop("el", None)
        return {"prim": prim, "navn": "Tegnforklaring", "type": "liste"}

    def _ark_revisjon(self, lay, alle):
        """Siste revisjon og dato for et ark (som i tittelfeltet): skyene i tegningene på arket og revisjonenes omfang."""
        koder = set()
        for p in lay.get("tegninger") or []:
            tdef = alle.get(p["tegning"])
            if tdef is None or tdef.get("type") == "liste":
                continue  # lister har ingen skyer (og tegningslisten skal ikke tegne seg selv)
            try:
                koder |= {str(q.get("revkode")) for q in self.tegn({**tdef, "skala": p["skala"]})["prim"] if q.get("revkode")}
            except Exception:
                pass
        revs = self.revisjoner_for({"navn": lay["navn"], "prim": [{"revkode": k} for k in koder]})
        return revs[-1] if revs else {}

    def tegn_skjema(self, sid):
        if sid == "liste-forklaring":
            return self._tegn_forklaring()
        navn, kol = SKJEMA[sid]
        mm = lambda v: str(round(float(v) * 1000)) if v not in (None, "") else ""
        rader = []
        if sid in ("liste-dor", "liste-vindu"):
            art = "dør" if sid == "liste-dor" else "vindu"
            figurer = []
            for r in sorted((x for x in self.dorvindu()["rader"] if x["art"] == art), key=lambda x: (x.get("merke") or "~", x.get("etasje") or "")):
                bh = f"{mm(r.get('bredde'))} × {mm(r.get('hoyde'))}"
                try:
                    ea = __import__("ifcopenshell.util.element", fromlist=["x"]).get_pset(self.f.by_guid(r["id"]), "ViddeArch_Aapning") or {}
                except Exception:
                    ea = {}
                felt_ = r.get("slag") if art == "vindu" else None
                figurer.append(lambda x0, y0, x1, y1, r=r, ea=ea, felt_=felt_: figur_prim(art, r.get("bredde"), r.get("hoyde"), r.get("slag") if art == "dør" else "", ea.get("Apning"), felt_, x0, y0, x1, y1))
                if art == "dør":
                    rader.append(["", r.get("merke") or "–", r.get("type") or r.get("navn") or "", r.get("etasje") or "", bh, SLAG.get(r.get("slag") or "", ""),
                                  r.get("brann") or "", r.get("lyd") or "", "Ja" if r.get("utvendig") else ""])
                else:
                    try:
                        br = mm(self.egenskaper(r["id"]).get("brystning"))
                    except Exception:
                        br = ""
                    u = r.get("uverdi")
                    rader.append(["", r.get("merke") or "–", r.get("type") or r.get("navn") or "", r.get("etasje") or "", bh, br,
                                  (f"{float(u):.2f}".replace(".", ",") if u not in (None, "") else ""), "Ja" if r.get("utvendig") else ""])
            return {"prim": tabell_prim(kol, rader, f"{navn} ({len(rader)})", figurer, 2.4), "navn": navn, "type": "liste"}
        elif sid == "liste-overflater":
            tall = lambda v: f"{float(v):.1f}".replace(".", ",") if v not in (None, "") else ""
            sum_ = [0.0, 0.0, 0.0, 0.0]
            for r in self.overflateliste()["rader"]:
                o, q = r.get("overflater") or {}, r.get("mengde") or {}
                if not any(o.values()):
                    continue
                g, v, h, l = (q.get("gulv") if o.get("gulv") else None), (q.get("veggNetto") if o.get("vegg") else None), \
                    (q.get("himling") if o.get("himling") else None), (q.get("lister") if o.get("list") and o.get("list") != "Ingen" else None)
                for i, x in enumerate((g, v, h, l)):
                    sum_[i] += float(x or 0)
                rader.append([r.get("nummer") or "", r.get("navn") or "", o.get("gulv") or "", tall(g), o.get("vegg") or "", tall(v),
                              o.get("himling") or "", tall(h), o.get("list") or "", tall(l)])
            rader.append(["", "Sum", "", tall(sum_[0]), "", tall(sum_[1]), "", tall(sum_[2]), "", tall(sum_[3])])
            return {"prim": tabell_prim(kol, rader, f"{navn} ({len(rader) - 1})"), "navn": navn, "type": "liste"}
        elif sid == "liste-ark":
            alle = {d["id"]: d for d in self.tegninger()}
            for lay in self.layouter()["layouter"]:
                skalaer = sorted({p["skala"] for p in lay.get("tegninger") or [] if (alle.get(p["tegning"]) or {}).get("type") != "liste"})
                sk = self.skalatekst(skalaer[0]) if len(skalaer) == 1 else ("Som vist" if skalaer else "")
                r = self._ark_revisjon(lay, alle)
                rader.append([lay.get("nummer") or "", lay.get("navn") or "", lay.get("ark") or "A3", sk, r.get("rev") or "", r.get("dato") or ""])
            return {"prim": tabell_prim(kol, rader, f"{navn} ({len(rader)})"), "navn": navn, "type": "liste"}
        else:
            for r in sorted(self.romliste()["rader"], key=lambda x: (x.get("etasje") or "", x.get("nummer") or "")):
                rader.append([r.get("nummer") or "", r.get("navn") or "", r.get("etasje") or "", f"{float(r.get('areal') or 0):.1f}".replace(".", ","),
                              mm(r.get("hoyde")), f"{float(r.get('volum') or 0):.1f}".replace(".", ",")])
            sum_a = sum(float(r.get("areal") or 0) for r in self.romliste()["rader"])
            rader.append(["", "Sum", "", f"{sum_a:.1f}".replace(".", ","), "", ""])
        return {"prim": tabell_prim(kol, rader, f"{navn} ({len(rader) - (1 if sid == 'liste-rom' else 0)})"), "navn": navn, "type": "liste"}
