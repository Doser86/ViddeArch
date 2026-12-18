# Tekststiler (som ArchiCADs favoritter for tekst): navngitte stiler med høyde på arket (mm), fet, kursiv og skrift.
# Tekster som bruker en stil endres når stilen endres.
import json
import ifcopenshell.util.element as uel

STANDARD = [
    {"navn": "Standard", "hoyde": 2.5, "fet": False, "kursiv": False, "skrift": ""},
    {"navn": "Overskrift", "hoyde": 5.0, "fet": True, "kursiv": False, "skrift": ""},
    {"navn": "Liten", "hoyde": 1.8, "fet": False, "kursiv": False, "skrift": ""},
    {"navn": "Merknad", "hoyde": 2.5, "fet": False, "kursiv": True, "skrift": ""},
]
SKRIFTER = ("", "Inter", "DejaVu Sans", "Arial", "Times New Roman", "Courier New")


class Tekststiler:
    def tekststiler(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Tekststiler") or {}
        try:
            liste = json.loads(d.get("Liste") or "null")
        except Exception:
            liste = None
        return {"stiler": liste if isinstance(liste, list) and liste else [dict(x) for x in STANDARD], "skrifter": list(SKRIFTER)}

    def sett_tekststiler(self, liste):
        ren, navn = [], set()
        for x in liste or []:
            n = str(x.get("navn") or "").strip()
            if not n:
                raise ValueError("Hver tekststil må ha et navn")
            if n in navn:
                raise ValueError(f"Tekststilen «{n}» finnes to ganger")
            navn.add(n)
            try:
                h = float(str(x.get("hoyde", 2.5)).replace(",", "."))
            except ValueError:
                raise ValueError("Teksthøyden må være et tall (mm på arket)")
            if not (0.8 <= h <= 30):
                raise ValueError("Teksthøyden må være mellom 0,8 og 30 mm på arket")
            sk = str(x.get("skrift") or "")
            ren.append({"navn": n, "hoyde": h, "fet": bool(x.get("fet")), "kursiv": bool(x.get("kursiv")), "skrift": sk if sk in SKRIFTER else ""})
        if not ren:
            raise ValueError("Prosjektet må ha minst én tekststil")

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Tekststiler", {"Liste": json.dumps(ren, ensure_ascii=False)})
            return {"stiler": ren}, set()
        return self.kjor(fn)[0]

    def tekststil(self, navn):
        return next((x for x in self.tekststiler()["stiler"] if x["navn"] == navn), None)

    def sett_tekststil(self, ids, navn):
        if self.tekststil(navn) is None:
            raise ValueError("Tekststilen finnes ikke")

        def fn():
            b = set()
            for g in ids:
                el = self.f.by_guid(g)
                d = uel.get_pset(el, "ViddeArch_Annotasjon") or {}
                if d.get("Art") in ("tekst", "etikett"):
                    self._pset(el, "ViddeArch_Annotasjon", {"Stil": navn})
                    b.add(g)
            if not b:
                raise ValueError("Velg en eller flere tekster eller etiketter")
            return {"antall": len(b)}, b
        return self.kjor(fn)
