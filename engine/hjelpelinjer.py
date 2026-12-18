# ViddeArch – hjelpelinjer (som Guide Lines i ArchiCAD): uendelige linjer i planen per etasje som man fester til,
# med kryss mot hverandre og mot delene. Lagres i prosjektet, kommer ikke på tegningene eller i IFC-eksport som deler.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json
import ifcopenshell.util.element as uel

PSET = "ViddeArch_Hjelpelinjer"


class Hjelpelinjer:
    def hjelpelinjer(self):
        p = self.f.by_type("IfcProject")[0]
        try:
            return json.loads((uel.get_pset(p, PSET) or {}).get("Linjer") or "{}")
        except Exception:
            return {}

    def sett_hjelpelinjer(self, etasje_id, linjer):
        alle = self.hjelpelinjer()
        rene = []
        for l in linjer or []:
            if len(l) != 4:
                raise ValueError("En hjelpelinje trenger to punkter")
            x1, y1, x2, y2 = (float(v) for v in l)
            if abs(x2 - x1) + abs(y2 - y1) < 1e-4:
                raise ValueError("Hjelpelinjen trenger to ulike punkter")
            rene.append([round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)])
        if len(rene) > 200:
            raise ValueError("Høyst 200 hjelpelinjer per etasje")
        if rene:
            alle[etasje_id] = rene
        else:
            alle.pop(etasje_id, None)

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Linjer": json.dumps(alle)})
            return {"hjelpelinjer": alle}, set()
        return self.kjor(fn)[0]
