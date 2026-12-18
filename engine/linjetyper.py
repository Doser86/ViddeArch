# Linjetyper (som ArchiCADs Line Types): navngitte strekmønstre i mm på arket, faste og egne, og strektykkelse per linje.
import json
import ifcopenshell.util.element as uel

STANDARD = {
    "Heltrukken": [],
    "Stiplet": [1.6, 1.0],
    "Lang stiplet": [4.0, 1.5],
    "Prikket": [0.2, 0.8],
    "Strek-prikk": [8.0, 1.2, 0.6, 1.2],
    "Strek-prikk-prikk": [8.0, 1.0, 0.6, 1.0, 0.6, 1.0],
    "Skjult (kort stiplet)": [0.8, 0.6],
}
TYKKELSER = (0.1, 0.13, 0.18, 0.25, 0.35, 0.5, 0.7, 1.0)


class Linjetyper:
    def linjetyper(self):
        p = self.f.by_type("IfcProject")[0] if self.f is not None else None
        d = (uel.get_pset(p, "ViddeArch_Linjetyper") or {}) if p is not None else {}
        try:
            egne = json.loads(d.get("Liste") or "[]")
        except Exception:
            egne = []
        alle = [{"navn": n, "monster": m, "fast": True} for n, m in STANDARD.items()] + [{**x, "fast": False} for x in egne]
        return {"typer": alle, "tykkelser": list(TYKKELSER)}

    def sett_linjetyper(self, egne):
        ren, navn = [], set(STANDARD)
        for x in egne or []:
            n = str(x.get("navn") or "").strip()
            if not n:
                raise ValueError("Hver linjetype må ha et navn")
            if n in navn:
                raise ValueError(f"Linjetypen «{n}» finnes allerede")
            navn.add(n)
            m = x.get("monster")
            if isinstance(m, str):
                m = [v for v in m.replace(",", ".").replace(";", " ").split() if v]
            try:
                m = [float(v) for v in (m or [])]
            except ValueError:
                raise ValueError("Mønsteret skrives som strek og mellomrom i mm, f.eks. 4 1 0,5 1")
            if len(m) % 2 or any(v <= 0 or v > 50 for v in m):
                raise ValueError("Mønsteret må ha et partall verdier (strek, mellomrom …) mellom 0 og 50 mm")
            ren.append({"navn": n, "monster": m})

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Linjetyper", {"Liste": json.dumps(ren, ensure_ascii=False)})
            return {"egne": ren}, set()
        return self.kjor(fn)[0]

    def linjemonster(self, navn):
        if not navn:
            return None
        if navn in STANDARD:
            return STANDARD[navn]
        return next((x["monster"] for x in self.linjetyper()["typer"] if x["navn"] == navn), None)

    def sett_linjetype(self, ids, linjetype=None, tykkelse=None):
        if linjetype not in (None, "") and self.linjemonster(linjetype) is None:
            raise ValueError("Linjetypen finnes ikke")
        if tykkelse not in (None, "") and float(tykkelse) not in TYKKELSER:
            raise ValueError("Ukjent strektykkelse")

        def fn():
            b = set()
            for g in ids:
                el = self.f.by_guid(g)
                d = uel.get_pset(el, "ViddeArch_Annotasjon") or {}
                if d.get("Art") in ("linje", "bue", "sirkel", "spline", "skravur"):
                    ny = {}
                    if linjetype not in (None, ""):
                        ny["Linjetype"] = linjetype
                        ny["Stiplet"] = linjetype != "Heltrukken"
                    if tykkelse not in (None, ""):
                        ny["Tykkelse"] = float(tykkelse)
                    self._pset(el, "ViddeArch_Annotasjon", ny)
                    b.add(g)
            if not b:
                raise ValueError("Velg en eller flere 2D-linjer")
            return {"antall": len(b)}, b
        return self.kjor(fn)
