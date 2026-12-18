"""Nøkkelnotater (keynotes): prosjektets egen liste med koder og tekster – for eksempel postnummer fra beskrivelsen eller
firmaets egne koder. Etiketter kan vise koden, og nøkkellisten er en egen tegning som kan legges på arket."""
import json
import ifcopenshell.util.element as uel


class Nokkel:
    def nokkelnotater(self):
        if self.f is None:
            return []
        d = uel.get_pset(self.f.by_type("IfcProject")[0], "ViddeArch_Nokkel") or {}
        try:
            return [x for x in json.loads(d.get("Liste") or "[]") if isinstance(x, dict) and x.get("kode")]
        except (ValueError, TypeError):
            return []

    def sett_nokkelnotater(self, liste):
        ren, sett = [], set()
        for x in liste or []:
            kode = str((x or {}).get("kode") or "").strip()
            tekst = str((x or {}).get("tekst") or "").strip()
            if not kode:
                continue
            if kode in sett:
                raise ValueError(f"Koden {kode} står to ganger i listen")
            sett.add(kode)
            ren.append({"kode": kode, "tekst": tekst})

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Nokkel", {"Liste": json.dumps(ren, ensure_ascii=False)})
            return {"nokkelnotater": ren}, set()
        return self.kjor(fn)[0]

    def nokkeltekst(self, kode):
        return next((x["tekst"] for x in self.nokkelnotater() if x["kode"] == kode), "")

    def tegn_nokkelliste(self):
        """Nøkkellisten som tabell: kode og tekst, i kodenes rekkefølge."""
        prim = []
        liste = self.nokkelnotater()
        if not liste:
            prim.append({"t": "tekst", "p": (0.0, 0.0), "tekst": "Ingen nøkkelnotater ennå", "h": 2.5, "lag": "tekst", "anker": "start"})
            return {"navn": "Nøkkelliste", "prim": prim}
        rad, b1, b2 = 0.7, 2.0, 12.0  # i meter ved 1:100 (7 mm rader på arket)
        y = 0.0
        prim.append({"t": "tekst", "p": (0.1, y - 0.5), "tekst": "Kode", "h": 2.5, "lag": "tekst", "anker": "start"})
        prim.append({"t": "tekst", "p": (b1 + 0.1, y - 0.5), "tekst": "Beskrivelse", "h": 2.5, "lag": "tekst", "anker": "start"})
        prim.append({"t": "linje", "a": (0.0, 0.0), "b": (b1 + b2, 0.0), "lag": "maal"})
        y = -rad
        prim.append({"t": "linje", "a": (0.0, y), "b": (b1 + b2, y), "lag": "maal"})
        for x in liste:
            prim.append({"t": "tekst", "p": (0.1, y - 0.5), "tekst": x["kode"], "h": 2.5, "lag": "tekst", "anker": "start"})
            prim.append({"t": "tekst", "p": (b1 + 0.1, y - 0.5), "tekst": x["tekst"], "h": 2.5, "lag": "tekst", "anker": "start"})
            y -= rad
            prim.append({"t": "linje", "a": (0.0, y), "b": (b1 + b2, y), "lag": "maal"})
        for xx in (0.0, b1, b1 + b2):
            prim.append({"t": "linje", "a": (xx, 0.0), "b": (xx, y), "lag": "maal"})
        return {"navn": "Nøkkelliste", "prim": prim}
