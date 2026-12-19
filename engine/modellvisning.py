# ViddeArch – modellvisning (som Model View Options i ArchiCAD): slå av og på grupper av deler i plan, snitt, fasader
# og 3D uten å endre lag – f.eks. innredning, elektro, takutstyr, kledningsprofil, gulvbelegg og randsone.
# Lagres i prosjektet. Delene ligger i IFC uansett; dette styrer bare hva som vises.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json
import ifcopenshell.util.element as uel

PSET = "ViddeArch_Modellvisning"
KATEGORIER = [
    ("innredning", "Innredning og møbler"), ("sanitaer", "Sanitær"), ("elektro", "Elektro og lamper"), ("vvs", "Ventilasjon og rør"),
    ("takutstyr", "Takutstyr (snøfangere, stigetrinn, renner, solceller)"), ("kantbord", "Forkantbord og vindskier"),
    ("kledning", "Kledningsprofil (paneltyper)"), ("gulv", "Gulvbelegg og himling"), ("randsone", "L-elementer i randsonen"),
    ("mellom", "Plater og kubbing mellom bjelker"), ("terreng", "Terreng og vegetasjon"),
    ("stenderverk", "Stenderverk i vegger"), ("bjelkelag", "Bjelkelag i dekker"), ("sperrer", "Sperrer, sløyfer og lekter i tak"), ("tak", "Tak (skjul dem for å se sperrene)"), ("dekker", "Dekker (skjul dem for å se bjelkelaget)"), ("vegger", "Vegger (skjul dem for å se stenderverket)"),
]
_ELEKTRO = ("IfcOutlet", "IfcSwitchingDevice", "IfcLightFixture", "IfcAlarm", "IfcJunctionBox", "IfcElectricDistributionBoard",
            "IfcCableSegment", "IfcCableCarrierSegment", "IfcElectricAppliance")
_VVS = ("IfcDuctSegment", "IfcDuctFitting", "IfcPipeSegment", "IfcPipeFitting", "IfcAirTerminal", "IfcUnitaryEquipment", "IfcFlowTerminal",
        "IfcValve", "IfcPump", "IfcTank", "IfcSpaceHeater")


class Modellvisning:
    def modellvisning(self):
        p = self.f.by_type("IfcProject")[0]
        try:
            skjul = json.loads((uel.get_pset(p, PSET) or {}).get("Skjul") or "[]")
        except Exception:
            skjul = []
        return {"kategorier": [{"id": k, "navn": n} for k, n in KATEGORIER], "skjul": skjul}

    def sett_modellvisning(self, skjul):
        gyldige = {k for k, _ in KATEGORIER}
        skjul = sorted({s for s in (skjul or []) if s in gyldige})

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Skjul": json.dumps(skjul)})
            return {"skjul": skjul}, set()
        return self.kjor(fn)[0]

    def mvo_kategori(self, el):
        k = el.is_a()
        if k in ("IfcFurniture", "IfcFurnishingElement") or uel.get_pset(el, "ViddeArch_Innredning"):
            return "innredning"
        if k == "IfcSanitaryTerminal":
            return "sanitaer"
        if k in _ELEKTRO:
            return "elektro"
        if k in _VVS:
            return "vvs"
        if uel.get_pset(el, "ViddeArch_Takutstyr") or k == "IfcSolarDevice" or uel.get_pset(el, "ViddeArch_Takrenne") or uel.get_pset(el, "ViddeArch_Takrenner"):
            return "takutstyr"
        if uel.get_pset(el, "ViddeArch_Kantbord"):
            return "kantbord"
        if k == "IfcCovering":
            if uel.get_pset(el, "ViddeArch_Kledning"):
                return "kledning"
            if uel.get_pset(el, "ViddeArch_Randsone"):
                return "randsone"
            if getattr(el, "PredefinedType", None) in ("FLOORING", "CEILING") or uel.get_pset(el, "ViddeArch_Belegg"):
                return "gulv"
        if uel.get_pset(el, "ViddeArch_MellomBjelker"):
            return "mellom"
        if k in ("IfcMember", "IfcElementAssembly"):
            agg = el if k == "IfcElementAssembly" else uel.get_aggregate(el)
            if agg is not None and uel.get_pset(agg, "ViddeArch_Stenderverk"):
                return "stenderverk"
            if agg is not None and uel.get_pset(agg, "ViddeArch_Bjelkelag"):
                return "bjelkelag"
            if agg is not None and (uel.get_pset(agg, "ViddeArch_Sperrer") or uel.get_pset(agg, "ViddeArch_Lekter") or uel.get_pset(agg, "ViddeArch_Takstoler")
                                    or uel.get_pset(agg, "ViddeArch_Opplettsverk")):
                return "sperrer"
        if k == "IfcRoof":
            return "tak"
        if k == "IfcSlab":
            return "dekker"
        if k in ("IfcWall", "IfcWallStandardCase"):
            return "vegger"
        if k == "IfcGeographicElement" or uel.get_pset(el, "ViddeArch_Terrengflate"):
            return "terreng"
        return None

    def mvo_skjult(self, el):
        p = self.f.by_type("IfcProject")
        raa = (uel.get_pset(p[0], PSET) or {}).get("Skjul") if p else None
        if not raa or raa == "[]":
            return False
        try:
            skjul = set(json.loads(raa))
        except Exception:
            return False
        return self.mvo_kategori(el) in skjul
