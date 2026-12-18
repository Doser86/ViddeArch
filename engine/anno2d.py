# ViddeArch – 2D-elementer (tekst, linjer, mål, koter, skyer, situasjonselementer) kan flyttes, roteres, speiles,
# kopieres og endres som alle andre deler. Punktene ligger i elementets egenskapssett, så de transformeres der.
import json
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run


class Anno2D:
    def _anno_punkter(self, el):
        if not el.is_a("IfcAnnotation"):
            return None
        d = uel.get_pset(el, "ViddeArch_Annotasjon") or {}
        if d.get("Punkter"):
            try:
                return "ViddeArch_Annotasjon", [tuple(map(float, q.split(","))) for q in d["Punkter"].split(";") if q]
            except ValueError:
                return None
        d = uel.get_pset(el, "ViddeArch_Situasjon") or {}
        if d.get("Punkter"):
            try:
                return "ViddeArch_Situasjon", [tuple(map(float, q)) for q in json.loads(d["Punkter"])]
            except (ValueError, TypeError):
                return None
        return None

    def _sett_anno_punkter(self, el, pset, pts):
        if pset == "ViddeArch_Annotasjon":
            verdi = ";".join(f"{x:.4f},{y:.4f}" for x, y in pts)
        else:
            verdi = json.dumps([[round(float(x), 4), round(float(y), 4)] for x, y in pts])
        self._pset(el, pset, {"Punkter": verdi})

    def _transformer_anno(self, el, f):
        """Flytter/roterer/speiler punktene i et 2D-element. Returnerer True når elementet var et 2D-element."""
        a = self._anno_punkter(el)
        if a is None:
            return False
        pset, pts = a
        self._sett_anno_punkter(el, pset, [tuple(map(float, f(p)))[:2] for p in pts])
        return True

    def endre_annotasjon(self, gid, tekst=None, punkter=None):
        def fn():
            try:
                el = self.f.by_guid(gid)
            except RuntimeError:
                raise ValueError("Delen finnes ikke lenger")
            a = self._anno_punkter(el)
            if a is None:
                raise ValueError("Dette er ikke et 2D-element som kan endres her")
            if punkter is not None:
                if len(punkter) != len(a[1]):
                    raise ValueError("Antall punkter kan ikke endres her")
                self._sett_anno_punkter(el, a[0], [(float(p[0]), float(p[1])) for p in punkter])
            if tekst is not None:
                if a[0] == "ViddeArch_Situasjon":
                    el.Name = str(tekst)
                else:
                    self._pset(el, "ViddeArch_Annotasjon", {"Tekst": str(tekst)})
            return {"id": gid}, set()
        return self.kjor(fn)[0]
