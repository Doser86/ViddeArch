# ViddeArch – lamper som lyskilder (som Lamps/Light i ArchiCAD): lysstrøm (lumen), fargetemperatur (kelvin),
# av/på og spredning. Brukes av 3D-vinduet (kveldsvisning) og render. Lagres i IFC som Pset_LightFixtureTypeCommon /
# ViddeArch_Lys, så verdiene følger modellen.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import ifcopenshell.util.element as uel

PSET = "ViddeArch_Lys"
STANDARD = {"lumen": 800.0, "kelvin": 2700.0, "paa": True, "spredning": "rundt"}
SPREDNING = ("rundt", "ned", "spot")


class Lyskilder:
    def _er_lampe(self, el):
        if el.is_a("IfcLightFixture"):
            return True
        n = (el.Name or "").lower()
        return any(k in n for k in ("lampe", "pendel", "spot", "taklampe", "downlight", "lysarmatur"))

    def lys_data(self, el):
        if not self._er_lampe(el):
            return None
        d = uel.get_pset(el, PSET) or {}
        art = (getattr(el, "PredefinedType", None) or "") if el.is_a("IfcLightFixture") else ""
        std = dict(STANDARD)
        if "spot" in (el.Name or "").lower() or art == "DIRECTIONSOURCE":
            std.update(lumen=400.0, spredning="spot")
        return {"lumen": float(d.get("Lumen", std["lumen"])), "kelvin": float(d.get("Kelvin", std["kelvin"])),
                "paa": d.get("Paa", std["paa"]) is not False, "spredning": d.get("Spredning") or std["spredning"]}

    def sett_lys(self, ids, lumen=None, kelvin=None, paa=None, spredning=None):
        el_ = [self.f.by_guid(g) for g in ids]
        el_ = [e for e in el_ if self._er_lampe(e)]
        if not el_:
            raise ValueError("Velg en eller flere lamper")
        if lumen is not None and not (10 <= float(lumen) <= 20000):
            raise ValueError("Lysstrømmen må være mellom 10 og 20 000 lumen")
        if kelvin is not None and not (1800 <= float(kelvin) <= 6500):
            raise ValueError("Fargetemperaturen må være mellom 1800 og 6500 K")
        if spredning is not None and spredning not in SPREDNING:
            raise ValueError("Ukjent lysspredning")

        def fn():
            for e in el_:
                d = self.lys_data(e)
                ny = {"Lumen": float(lumen) if lumen is not None else d["lumen"], "Kelvin": float(kelvin) if kelvin is not None else d["kelvin"],
                      "Paa": bool(paa) if paa is not None else d["paa"], "Spredning": spredning or d["spredning"]}
                self._pset(e, PSET, ny)
            return {"antall": len(el_)}, {e.GlobalId for e in el_}
        return self.kjor(fn)
