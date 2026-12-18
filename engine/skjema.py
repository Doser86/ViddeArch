"""Lister som tegninger på ark (som ArchiCADs interaktive skjema på layouter): dørliste, vindusliste og romliste.
Tabellen lages fra modellen hver gang arket tegnes, så den alltid stemmer med prosjektet."""

SKJEMA = {
    "liste-dor": ("Dørliste", [("Merke", 1.6), ("Type", 4.6), ("Etasje", 2.2), ("B × H", 2.4), ("Slag", 2.2), ("Brann", 1.6), ("Lyd", 1.4), ("Ute", 1.0)]),
    "liste-vindu": ("Vindusliste", [("Merke", 1.6), ("Type", 4.6), ("Etasje", 2.2), ("B × H", 2.4), ("Brystning", 2.0), ("U-verdi", 1.8), ("Ute", 1.0)]),
    "liste-rom": ("Romliste", [("Nr.", 1.4), ("Navn", 4.8), ("Etasje", 2.2), ("Areal m²", 2.0), ("Høyde", 1.6), ("Volum m³", 2.0)]),
}
SLAG = {"SINGLE_SWING_LEFT": "Venstre", "SINGLE_SWING_RIGHT": "Høyre", "DOUBLE_DOOR_SINGLE_SWING": "Dobbel", "SLIDING_TO_LEFT": "Skyve", "SLIDING_TO_RIGHT": "Skyve"}


def tabell_prim(kolonner, rader, tittel=None):
    """Tabell som tegningsprimitiver (meter ved 1:100 = 10 × mm på arket). Første rad er overskriften."""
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
        for (k, b), v in zip(kolonner, r):
            prim.append({"t": "tekst", "p": (x + 0.1, y - 0.48), "tekst": str(v if v is not None else ""), "h": 2.3 if i else 2.5, "lag": "tekst", "anker": "start"})
            x += b
        y -= rad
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
        return ut

    def tegn_skjema(self, sid):
        navn, kol = SKJEMA[sid]
        mm = lambda v: str(round(float(v) * 1000)) if v not in (None, "") else ""
        rader = []
        if sid in ("liste-dor", "liste-vindu"):
            art = "dør" if sid == "liste-dor" else "vindu"
            for r in sorted((x for x in self.dorvindu()["rader"] if x["art"] == art), key=lambda x: (x.get("merke") or "~", x.get("etasje") or "")):
                bh = f"{mm(r.get('bredde'))} × {mm(r.get('hoyde'))}"
                if art == "dør":
                    rader.append([r.get("merke") or "–", r.get("type") or r.get("navn") or "", r.get("etasje") or "", bh, SLAG.get(r.get("slag") or "", ""),
                                  r.get("brann") or "", r.get("lyd") or "", "Ja" if r.get("utvendig") else ""])
                else:
                    try:
                        br = mm(self.egenskaper(r["id"]).get("brystning"))
                    except Exception:
                        br = ""
                    u = r.get("uverdi")
                    rader.append([r.get("merke") or "–", r.get("type") or r.get("navn") or "", r.get("etasje") or "", bh, br,
                                  (f"{float(u):.2f}".replace(".", ",") if u not in (None, "") else ""), "Ja" if r.get("utvendig") else ""])
        else:
            for r in sorted(self.romliste()["rader"], key=lambda x: (x.get("etasje") or "", x.get("nummer") or "")):
                rader.append([r.get("nummer") or "", r.get("navn") or "", r.get("etasje") or "", f"{float(r.get('areal') or 0):.1f}".replace(".", ","),
                              mm(r.get("hoyde")), f"{float(r.get('volum') or 0):.1f}".replace(".", ",")])
            sum_a = sum(float(r.get("areal") or 0) for r in self.romliste()["rader"])
            rader.append(["", "Sum", "", f"{sum_a:.1f}".replace(".", ","), "", ""])
        return {"prim": tabell_prim(kol, rader, f"{navn} ({len(rader) - (1 if sid == 'liste-rom' else 0)})"), "navn": navn, "type": "liste"}
