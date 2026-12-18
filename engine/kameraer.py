# Lagrede kameraer og kamerabane (gjennomgang/fly-through som i ArchiCAD): kameraene lagres i prosjektet,
# og banen går gjennom dem i rekkefølge.
import json
import ifcopenshell.util.element as uel


def _vektor(v):
    try:
        x = [float(a) for a in v]
    except (TypeError, ValueError):
        raise ValueError("Kameraet har ugyldig plassering")
    if len(x) != 3 or any(abs(a) > 1e6 for a in x):
        raise ValueError("Kameraet har ugyldig plassering")
    return x


class Kameraer:
    def kameraer(self):
        p = (self.f.by_type("IfcProject") or [None])[0]
        d = (uel.get_pset(p, "ViddeArch_Kameraer") or {}) if p is not None else {}
        try:
            liste = json.loads(d.get("Liste") or "[]")
        except Exception:
            liste = []
        try:
            bane = json.loads(d.get("Bane") or "{}")
        except Exception:
            bane = {}
        return {"kameraer": liste if isinstance(liste, list) else [], "bane": {"sekunder": 20, "fps": 30, "lukket": False, **(bane if isinstance(bane, dict) else {})}}

    def sett_kameraer(self, liste, bane=None):
        ren = []
        for i, k in enumerate(liste or []):
            n = str(k.get("navn") or "").strip() or f"Kamera {i + 1}"
            try:
                fov = float(k.get("fov", 45))
            except (TypeError, ValueError):
                fov = 45.0
            ren.append({"navn": n[:80], "pos": _vektor(k.get("pos")), "mal": _vektor(k.get("mal")), "fov": max(5.0, min(120.0, fov))})
        b = dict(self.kameraer()["bane"])
        if bane:
            try:
                sek = float(bane.get("sekunder", b["sekunder"]))
                fps = int(bane.get("fps", b["fps"]))
            except (TypeError, ValueError):
                raise ValueError("Varigheten må være et tall")
            if not (1 <= sek <= 600):
                raise ValueError("Varigheten må være mellom 1 og 600 sekunder")
            if fps not in (24, 25, 30, 60):
                raise ValueError("Bilder per sekund må være 24, 25, 30 eller 60")
            b = {"sekunder": sek, "fps": fps, "lukket": bool(bane.get("lukket", b.get("lukket")))}

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Kameraer", {"Liste": json.dumps(ren), "Bane": json.dumps(b)})
            return {"kameraer": ren, "bane": b}, set()
        return self.kjor(fn)[0]
