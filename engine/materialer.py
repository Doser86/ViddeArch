# ViddeArch – bygningsmaterialer (som ArchiCADs Bygningsmaterialer) og mengder per materiale/sjikt.
# Hvert materiale har ID, kategori, produsent, beskrivelse, skjæringsprioritet, kollisjonskontroll,
# fysiske egenskaper (λ, tetthet, varmekapasitet) og kalkyle-data (enhet, rammeverk med stender og c/c).
# Fysiske verdier er TYPISKE verdier (NS-EN ISO 10456-nivå) og må kontrolleres mot produktdatablad.
# Mengdene skrives til IFC som IfcElementQuantity «ViddeArch_Materialmengder» med ett IfcPhysicalComplexQuantity per sjikt.
import json
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

# navn -> egenskaper
# k = IFC-kategori, f = farge (r,g,b), p = prioritet 0–999, lam = W/mK, rho = kg/m³, c = J/kgK, e = kalkyle-enhet,
# ramme = {virke, b, h, cc, fyll} for sjikt som består av stendere/lekter/profiler med fyll imellom
M = {
    # betong og mur
    "Betong B35 armert": dict(id="BET-35", k="concrete", f=(0.72, 0.72, 0.72), p=900, lam=2.5, rho=2400, c=1000, e="m3", besk="Plasstøpt betong B35, armert"),
    "Betong B30": dict(id="BET-30", k="concrete", f=(0.74, 0.74, 0.74), p=880, lam=2.0, rho=2300, c=1000, e="m3", besk="Betong B30, uarmert"),
    "Påstøp": dict(id="BET-PS", k="concrete", f=(0.78, 0.78, 0.76), p=600, lam=1.4, rho=2000, c=1000, e="m2", besk="Påstøp/avretting"),
    "Hulldekke": dict(id="BET-HD", k="concrete", f=(0.68, 0.68, 0.70), p=880, lam=1.6, rho=1500, c=1000, e="m2", besk="Hulldekkeelement, prefab"),
    "Lettklinker (Leca)": dict(id="MUR-LK", k="masonry", f=(0.75, 0.62, 0.52), p=800, lam=0.2, rho=700, c=1000, e="m2", besk="Lettklinkerblokk, murt"),
    "Tegl": dict(id="MUR-TG", k="masonry", f=(0.70, 0.36, 0.28), p=800, lam=0.6, rho=1700, c=840, e="m2", besk="Massiv tegl, murt"),
    "Puss": dict(id="PUS-01", k="plaster", f=(0.90, 0.88, 0.84), p=300, lam=1.0, rho=1800, c=1000, e="m2", besk="Sementbasert puss"),
    # trevirke og plater
    "Kledning tre": dict(id="TRE-KL", k="wood", f=(0.80, 0.68, 0.50), p=400, lam=0.13, rho=500, c=1600, e="m2", besk="Trekledning, gran, liggende/stående"),
    "Trepanel": dict(id="TRE-PN", k="wood", f=(0.86, 0.74, 0.56), p=300, lam=0.13, rho=500, c=1600, e="m2", besk="Innvendig trepanel"),
    "Sponplate 22": dict(id="PLT-SP", k="wood", f=(0.82, 0.72, 0.55), p=400, lam=0.14, rho=600, c=1700, e="m2", besk="Gulvsponplate, not og fjær"),
    "OSB 15": dict(id="PLT-OSB", k="wood", f=(0.84, 0.72, 0.48), p=400, lam=0.13, rho=650, c=1700, e="m2", besk="OSB/3-plate"),
    "Gulvbelegg tre": dict(id="GLV-TRE", k="wood", f=(0.78, 0.62, 0.42), p=200, lam=0.13, rho=600, c=1600, e="m2", besk="Parkett/tregulv"),
    "Limtre GL30c": dict(id="TRE-GL30", k="wood", f=(0.85, 0.70, 0.48), p=700, lam=0.13, rho=480, c=1600, e="m3", besk="Limtre GL30c"),
    "Konstruksjonsvirke C24": dict(id="TRE-C24", k="wood", f=(0.86, 0.73, 0.52), p=650, lam=0.13, rho=450, c=1600, e="lm", besk="Konstruksjonsvirke C24"),
    "LVL": dict(id="TRE-LVL", k="wood", f=(0.84, 0.70, 0.45), p=700, lam=0.13, rho=510, c=1600, e="m3", besk="Laminert finerbjelke (LVL)"),
    # plater innvendig
    "Gips 12,5": dict(id="GIP-12", k="gypsum", f=(0.93, 0.93, 0.91), p=250, lam=0.25, rho=900, c=1000, e="m2", besk="Standard gipsplate 12,5 mm"),
    "Brannplate 15": dict(id="GIP-BR", k="gypsum", f=(0.95, 0.80, 0.80), p=260, lam=0.25, rho=950, c=1000, e="m2", besk="Brannhemmende gipsplate 15 mm"),
    "Våtromsplate": dict(id="PLT-VR", k="gypsum", f=(0.80, 0.90, 0.88), p=260, lam=0.25, rho=900, c=1000, e="m2", besk="Plate for våtrom"),
    "Akustikkplate 20": dict(id="HIM-AK", k="mineral", f=(0.97, 0.97, 0.95), p=200, lam=0.04, rho=100, c=840, e="m2", besk="Akustikkplate mineralull 600×600×20"),
    # isolasjon
    "Mineralull 37": dict(id="ISO-MU37", k="insulation", f=(0.96, 0.86, 0.55), p=100, lam=0.037, rho=30, c=1030, e="m2", besk="Mineralull, λ 0,037"),
    "Mineralull 35": dict(id="ISO-MU35", k="insulation", f=(0.96, 0.86, 0.55), p=100, lam=0.035, rho=30, c=1030, e="m2", besk="Mineralull, λ 0,035"),
    "EPS 80": dict(id="ISO-EPS", k="insulation", f=(0.92, 0.95, 0.98), p=100, lam=0.038, rho=20, c=1450, e="m3", besk="EPS 80"),
    "XPS 300": dict(id="ISO-XPS", k="insulation", f=(0.75, 0.85, 0.95), p=110, lam=0.034, rho=35, c=1450, e="m3", besk="XPS 300, under terreng"),
    "Isolasjon med fall": dict(id="ISO-FALL", k="insulation", f=(0.92, 0.95, 0.98), p=100, lam=0.038, rho=20, c=1450, e="m3", besk="EPS fallisolasjon, snittykkelse"),
    # sperresjikt
    "Vindsperre": dict(id="SPR-VS", k="membrane", f=(0.55, 0.62, 0.70), p=50, lam=0.2, rho=200, c=1300, e="m2", besk="Vindsperre/vindtett plate"),
    "Dampsperre": dict(id="SPR-DS", k="membrane", f=(0.70, 0.70, 0.70), p=50, lam=0.33, rho=930, c=2200, e="m2", besk="PE-folie 0,2 mm"),
    "Membran våtrom": dict(id="SPR-VM", k="membrane", f=(0.30, 0.45, 0.70), p=50, lam=0.2, rho=1000, c=1000, e="m2", besk="Smøremembran"),
    "Radonsperre": dict(id="SPR-RA", k="membrane", f=(0.30, 0.30, 0.30), p=50, lam=0.33, rho=930, c=2200, e="m2", besk="Radonsperre"),
    "Undertak": dict(id="SPR-UT", k="membrane", f=(0.35, 0.40, 0.45), p=50, lam=0.2, rho=300, c=1300, e="m2", besk="Diffusjonsåpent undertak"),
    "Takbelegg": dict(id="TAK-BL", k="membrane", f=(0.25, 0.25, 0.27), p=60, lam=0.23, rho=1100, c=1000, e="m2", besk="Takbelegg, to lag"),
    # overflater og tak
    "Flis": dict(id="OVF-FL", k="ceramic", f=(0.92, 0.92, 0.95), p=150, lam=1.3, rho=2300, c=840, e="m2", besk="Keramiske fliser med lim"),
    # grønne tak (densitet = vannmettet vekt, til lastberegning)
    "Torv": dict(id="GRT-TV", k="vegetation", f=(0.36, 0.48, 0.24), p=450, lam=0.8, rho=1500, c=1500, e="m2", besk="Torv i to lag (gress ned og opp), vannmettet"),
    "Sedummatte": dict(id="GRT-SM", k="vegetation", f=(0.52, 0.55, 0.30), p=550, lam=0.6, rho=1100, c=1500, e="m2", besk="Ferdig sedummatte, vannmettet"),
    "Vekstmedium": dict(id="GRT-VM", k="soil", f=(0.42, 0.34, 0.26), p=900, lam=0.6, rho=1300, c=1200, e="m3", besk="Vekstmedium for grønne tak, vannmettet"),
    "Drensmatte": dict(id="GRT-DR", k="plastic", f=(0.15, 0.15, 0.16), p=90, lam=None, rho=60, c=1300, e="m2", besk="Drens- og vannmagasinmatte"),
    "Rotsperre": dict(id="GRT-RS", k="membrane", f=(0.20, 0.22, 0.24), p=45, lam=0.2, rho=950, c=1800, e="m2", besk="Rotsperre"),
    "Filterduk": dict(id="GRT-FD", k="membrane", f=(0.85, 0.85, 0.82), p=20, lam=None, rho=200, c=1300, e="m2", besk="Filterduk"),
    "Takstein betong": dict(id="TAK-ST", k="ceramic", f=(0.40, 0.36, 0.34), p=150, lam=1.5, rho=2100, c=1000, e="m2", besk="Takstein av betong"),
    "Drenerende pukk": dict(id="GRU-PK", k="aggregate", f=(0.60, 0.60, 0.58), p=500, lam=2.0, rho=1800, c=1000, e="m3", besk="Pukk 16–32, drenerende"),
    "Stål S355": dict(id="STL-355", k="steel", f=(0.55, 0.58, 0.62), p=950, lam=50, rho=7850, c=450, e="kg", besk="Konstruksjonsstål S355"),
    "Glass": dict(id="GLS-01", k="glass", f=(0.75, 0.85, 0.90), p=300, lam=1.0, rho=2500, c=750, e="m2", besk="Glass"),
    # luft
    "Luftspalte": dict(id="LUF-01", k="air", f=(0.85, 0.88, 0.95), p=0, lam=None, rho=1.2, c=1000, e="m2", besk="Ventilert luftspalte"),
    # rammeverk: stender/lekter/profiler med fyll imellom (kalkylen trenger begge)
    "Bindingsverk C24 48×198 c/c 600 + mineralull": dict(id="RAM-198", k="insulation", f=(0.96, 0.86, 0.55), p=640, lam=0.037, rho=30, c=1030, e="m2",
        besk="Stendere C24 48×198 c/c 600 med mineralull 37", ramme=dict(virke="Konstruksjonsvirke C24", b=0.048, h=0.198, cc=0.6, fyll="Mineralull 37", svill=2)),
    "Bindingsverk C24 48×250 c/c 600 + mineralull": dict(id="RAM-250", k="insulation", f=(0.96, 0.86, 0.55), p=640, lam=0.037, rho=30, c=1030, e="m2",
        besk="Stendere C24 48×250 c/c 600 med mineralull 37", ramme=dict(virke="Konstruksjonsvirke C24", b=0.048, h=0.250, cc=0.6, fyll="Mineralull 37", svill=2)),
    "Bindingsverk C24 48×98 c/c 600 + mineralull": dict(id="RAM-098", k="insulation", f=(0.96, 0.86, 0.55), p=640, lam=0.037, rho=30, c=1030, e="m2",
        besk="Stendere C24 48×98 c/c 600 med mineralull 37", ramme=dict(virke="Konstruksjonsvirke C24", b=0.048, h=0.098, cc=0.6, fyll="Mineralull 37", svill=2)),
    "Bindingsverk C24 48×70 c/c 600 + mineralull": dict(id="RAM-070", k="insulation", f=(0.96, 0.86, 0.55), p=640, lam=0.037, rho=30, c=1030, e="m2",
        besk="Stendere C24 48×70 c/c 600 med mineralull 37 (innervegg)", ramme=dict(virke="Konstruksjonsvirke C24", b=0.048, h=0.070, cc=0.6, fyll="Mineralull 37", svill=2)),
    "Installasjonssjikt 48×48 c/c 600 + mineralull": dict(id="RAM-048", k="insulation", f=(0.97, 0.90, 0.65), p=300, lam=0.037, rho=30, c=1030, e="m2",
        besk="Liggende lekter 48×48 c/c 600 med mineralull", ramme=dict(virke="Konstruksjonsvirke C24", b=0.048, h=0.048, cc=0.6, fyll="Mineralull 37", svill=0)),
    "Lekter 23×48 c/c 600 + luft": dict(id="RAM-L23", k="air", f=(0.85, 0.88, 0.95), p=200, lam=None, rho=1.2, c=1000, e="m2",
        besk="Lekter 23×48 c/c 600, ventilert", ramme=dict(virke="Konstruksjonsvirke C24", b=0.048, h=0.023, cc=0.6, fyll="Luftspalte", svill=0)),
    "Sløyfer og lekter 36×48 + luft": dict(id="RAM-L36", k="air", f=(0.85, 0.88, 0.95), p=200, lam=None, rho=1.2, c=1000, e="m2",
        besk="Sløyfer og lekter under takstein", ramme=dict(virke="Konstruksjonsvirke C24", b=0.048, h=0.036, cc=0.6, fyll="Luftspalte", svill=0)),
    "Bjelkelag C24 48×223 c/c 600 + mineralull": dict(id="RAM-B223", k="insulation", f=(0.96, 0.86, 0.55), p=640, lam=0.037, rho=30, c=1030, e="m2",
        besk="Bjelkelag C24 48×223 c/c 600 med mineralull", ramme=dict(virke="Konstruksjonsvirke C24", b=0.048, h=0.223, cc=0.6, fyll="Mineralull 37", svill=0)),
    "Sperrer C24 48×223 c/c 600 + mineralull": dict(id="RAM-S223", k="insulation", f=(0.96, 0.86, 0.55), p=640, lam=0.037, rho=30, c=1030, e="m2",
        besk="Sperrer C24 48×223 c/c 600 med mineralull", ramme=dict(virke="Konstruksjonsvirke C24", b=0.048, h=0.223, cc=0.6, fyll="Mineralull 37", svill=0)),
    "Stålprofiler CD 60×27 c/c 600": dict(id="RAM-CD60", k="steel", f=(0.60, 0.62, 0.66), p=300, lam=None, rho=1.2, c=1000, e="m2",
        besk="Nedforing med CD-profiler c/c 600 på hengere", ramme=dict(virke="Stålprofil CD 60×27", b=0.060, h=0.027, cc=0.6, fyll="Luftspalte", svill=0)),
    "T-profilsystem 24": dict(id="RAM-T24", k="steel", f=(0.90, 0.90, 0.90), p=300, lam=None, rho=1.2, c=1000, e="m2",
        besk="Synlig T-profilsystem 24 mm, rutenett 600×600", ramme=dict(virke="T-profil 24", b=0.024, h=0.038, cc=0.6, fyll="Luftspalte", svill=0, rutenett=True)),
}

# gamle navn i eldre prosjekter -> nytt bibliotekmateriale (egenskapene hentes derfra)
ALIAS = {
    "Betong": "Betong B35 armert", "Gips": "Gips 12,5", "Brannplate": "Brannplate 15", "Membran": "Membran våtrom",
    "Sponplate": "Sponplate 22", "Gulvbelegg": "Gulvbelegg tre", "Mineralull": "Mineralull 37", "EPS-isolasjon": "EPS 80",
    "Takstein": "Takstein betong", "Lufting": "Luftspalte", "Limtre": "Limtre GL30c", "Stål": "Stål S355",
    "Stendere og isolasjon": "Bindingsverk C24 48×198 c/c 600 + mineralull",
    "Installasjonssjikt med isolasjon": "Installasjonssjikt 48×48 c/c 600 + mineralull",
    "Lekter og lufting": "Lekter 23×48 c/c 600 + luft", "Bjelkelag og isolasjon": "Bjelkelag C24 48×223 c/c 600 + mineralull",
    "Sperrer og isolasjon": "Sperrer C24 48×223 c/c 600 + mineralull", "Lydbøyler og lekter": "Lekter 23×48 c/c 600 + luft",
}

ENHETER = {"m2": "m²", "m3": "m³", "lm": "lm", "kg": "kg", "stk": "stk"}


def oppslag(navn):
    return M.get(navn) or M.get(ALIAS.get(navn, ""))


class Materialer:
    # ---------------------------------------------------------------- egenskaper på IfcMaterial
    def _mat_egenskaper(self, m, d=None):
        """Skriver standard IFC-egenskaper (Pset_MaterialCommon, Pset_MaterialThermal) og våre kalkyledata på materialet."""
        d = d or oppslag(m.Name or "")
        if not d:
            return
        if d.get("k") and not getattr(m, "Category", None):
            m.Category = d["k"]
        if d.get("besk") and hasattr(m, "Description") and not m.Description:
            m.Description = d["besk"]

        def pset(navn, verdier):
            verdier = {k: v for k, v in verdier.items() if v is not None}
            if not verdier:
                return
            eks = (uel.get_psets(m) or {}).get(navn)
            ps = self.f.by_id(eks["id"]) if eks else API("pset.add_pset", self.f, product=m, name=navn)
            API("pset.edit_pset", self.f, pset=ps, properties=verdier)

        pset("Pset_MaterialCommon", {"MassDensity": float(d["rho"]) if d.get("rho") else None})
        pset("Pset_MaterialThermal", {"ThermalConductivity": float(d["lam"]) if d.get("lam") else None,
                                      "SpecificHeatCapacity": float(d["c"]) if d.get("c") else None})
        r = d.get("ramme") or {}
        pset("ViddeArch_Materiale", {
            "ID": d.get("id"), "Produsent": d.get("produsent") or "", "Prioritet": int(d.get("p", 500)),
            "Kollisjon": bool(d.get("kollisjon", d.get("k") not in ("air", "membrane"))), "Enhet": d.get("e", "m2"),
            "Kilde": d.get("kilde", "Typisk verdi – kontroller mot produktdatablad"),
            "RammeVirke": r.get("virke"), "RammeBredde": r.get("b"), "RammeHoyde": r.get("h"), "RammeCC": r.get("cc"),
            "RammeFyll": r.get("fyll"), "RammeSviller": r.get("svill"),
        })

    def _mat_data(self, m):
        """Leser egenskapene tilbake fra IFC (det som står i fila gjelder, biblioteket er standard)."""
        ps = uel.get_psets(m) or {}
        v = ps.get("ViddeArch_Materiale") or {}
        base = oppslag(m.Name or "") or {}
        ramme = None
        if v.get("RammeVirke") or base.get("ramme"):
            br = base.get("ramme") or {}
            ramme = {"virke": v.get("RammeVirke") or br.get("virke"), "b": v.get("RammeBredde") or br.get("b"),
                     "h": v.get("RammeHoyde") or br.get("h"), "cc": v.get("RammeCC") or br.get("cc"),
                     "fyll": v.get("RammeFyll") or br.get("fyll"), "svill": v.get("RammeSviller") if v.get("RammeSviller") is not None else br.get("svill", 0),
                     "rutenett": bool(br.get("rutenett"))}
        return {
            "navn": m.Name or "", "id": v.get("ID") or base.get("id") or "", "kategori": getattr(m, "Category", None) or base.get("k") or "",
            "beskrivelse": getattr(m, "Description", None) or base.get("besk") or "", "produsent": v.get("Produsent") or "",
            "prioritet": v.get("Prioritet", base.get("p", 500)), "kollisjon": v.get("Kollisjon", True),
            "lambda": (ps.get("Pset_MaterialThermal") or {}).get("ThermalConductivity", base.get("lam")),
            "tetthet": (ps.get("Pset_MaterialCommon") or {}).get("MassDensity", base.get("rho")),
            "varmekapasitet": (ps.get("Pset_MaterialThermal") or {}).get("SpecificHeatCapacity", base.get("c")),
            "enhet": v.get("Enhet") or base.get("e") or "m2", "ramme": ramme, "kilde": v.get("Kilde") or "", "fylltype": v.get("Fylltype") or "",
            "farge": self._mat_farge(m) if hasattr(self, "_mat_farge") else None,
        }

    def materialer(self):
        """Alle bygningsmaterialer i prosjektet, med bruk (antall deler) og bibliotekets materialer som ikke er tatt i bruk ennå."""
        bruk = {}
        for el in self.f.by_type("IfcElement"):
            for lag in self._sjikt_av(el):
                bruk[lag["materiale"]] = bruk.get(lag["materiale"], 0) + 1
        ut = []
        sett = set()
        for m in self.f.by_type("IfcMaterial"):
            d = self._mat_data(m)
            d["brukt"] = bruk.get(m.Name or "", 0)
            d["iProsjekt"] = True
            ut.append(d)
            sett.add(m.Name)
        for navn, d in M.items():
            if navn not in sett:
                ut.append({"navn": navn, "id": d.get("id"), "kategori": d.get("k"), "beskrivelse": d.get("besk"), "produsent": "",
                           "prioritet": d.get("p"), "kollisjon": True, "lambda": d.get("lam"), "tetthet": d.get("rho"), "varmekapasitet": d.get("c"),
                           "enhet": d.get("e"), "ramme": d.get("ramme"), "kilde": "Bibliotek", "farge": list(d["f"]), "brukt": 0, "iProsjekt": False})
        ut.sort(key=lambda d: (not d["iProsjekt"], d["kategori"] or "", d["navn"]))
        return ut

    def _sett_matfarge(self, m, hexfarge):
        """Ny farge på materialet i hele prosjektet (overflatestilen i IFC)."""
        import re
        if not re.match(r"^#[0-9a-fA-F]{6}$", str(hexfarge)):
            raise ValueError("Fargen må skrives som #rrggbb")
        rgb = [int(hexfarge[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
        funnet = False
        for rep in getattr(m, "HasRepresentation", []) or []:
            for r in rep.Representations:
                for it in r.Items:
                    for st in it.Styles:
                        for s_ in getattr(st, "Styles", None) or [st]:
                            c = getattr(s_, "SurfaceColour", None)
                            if c is not None:
                                c.Red, c.Green, c.Blue = rgb
                                funnet = True
        if not funnet:
            stil = API("style.add_style", self.f, name=m.Name)
            API("style.add_surface_style", self.f, style=stil, ifc_class="IfcSurfaceStyleShading",
                attributes={"SurfaceColour": {"Name": None, "Red": rgb[0], "Green": rgb[1], "Blue": rgb[2]}})
            API("style.assign_material_style", self.f, material=m, style=stil, context=self._kontekst("Model", "Body", "MODEL_VIEW") if hasattr(self, "_kontekst") else None)

    def sett_materialegenskaper(self, navn, felt):
        """Endrer et bygningsmateriale; alle deler som bruker det følger med (som i ArchiCAD)."""
        def fn():
            m = next((x for x in self.f.by_type("IfcMaterial") if x.Name == navn), None)
            if m is None:
                d = oppslag(navn)
                if not d:
                    raise ValueError("Ukjent materiale")
                m = self._materiale(navn, d["k"], d["f"])
            d = dict(oppslag(m.Name) or {})
            gml = self._mat_data(m)
            d.update({"id": felt.get("id", gml["id"]), "k": felt.get("kategori", gml["kategori"]), "besk": felt.get("beskrivelse", gml["beskrivelse"]),
                      "produsent": felt.get("produsent", gml["produsent"]), "p": felt.get("prioritet", gml["prioritet"]),
                      "kollisjon": felt.get("kollisjon", gml["kollisjon"]), "lam": felt.get("lambda", gml["lambda"]),
                      "rho": felt.get("tetthet", gml["tetthet"]), "c": felt.get("varmekapasitet", gml["varmekapasitet"]),
                      "e": felt.get("enhet", gml["enhet"]), "ramme": felt.get("ramme", gml["ramme"]), "kilde": felt.get("kilde", "Endret i prosjektet"), "f": d.get("f", (0.8, 0.8, 0.8))})
            if "kategori" in felt:
                m.Category = felt["kategori"]
            if "beskrivelse" in felt and hasattr(m, "Description"):
                m.Description = felt["beskrivelse"]
            self._mat_egenskaper(m, d)
            if felt.get("farge"):
                self._sett_matfarge(m, felt["farge"])
            if "fylltype" in felt:
                self._pset(m, "ViddeArch_Materiale", {"Fylltype": str(felt.get("fylltype") or "")})
            berort = set()
            for el in self.f.by_type("IfcElement"):
                if any(l["materiale"] == m.Name for l in self._sjikt_av(el)):
                    berort.add(el.GlobalId)
            return {"navn": m.Name}, berort
        return self.kjor(fn)

    # ---------------------------------------------------------------- sjikt og mengder
    def _sjikt_av(self, el):
        """Sjiktene til en del: [{materiale, tykkelse (m)}]. Fra sjiktsett (vegg, dekke, tak, himling), profil eller enkeltmateriale."""
        mat = uel.get_material(el, should_skip_usage=True)
        if mat is None:
            return []
        if mat.is_a("IfcMaterialLayerSet"):
            return [{"materiale": l.Material.Name if l.Material else "", "tykkelse": self.tilm(l.LayerThickness or 0), "m": l.Material} for l in mat.MaterialLayers]
        if mat.is_a("IfcMaterialProfileSet"):
            return [{"materiale": p.Material.Name if p.Material else "", "tykkelse": None, "m": p.Material, "profil": p.Profile} for p in mat.MaterialProfiles]
        if mat.is_a("IfcMaterialConstituentSet"):
            return [{"materiale": c.Material.Name if c.Material else "", "tykkelse": None, "m": c.Material} for c in (mat.MaterialConstituents or [])]
        if mat.is_a("IfcMaterial"):
            return [{"materiale": mat.Name or "", "tykkelse": None, "m": mat}]
        return []

    def materialmengder(self, el):
        """Mengder per sjikt for kalkylen: areal, volum, vekt – og for rammeverk løpemeter virke og areal/volum fyll."""
        mengde, _ = self.mengde(el)
        sjikt = self._sjikt_av(el)
        if not sjikt:
            return []
        ut = []
        areal = mengde.get("arealNetto") or mengde.get("arealBrutto")
        lengde = mengde.get("lengde")
        hoyde = mengde.get("hoyde")
        for s in sjikt:
            m = s["m"]
            d = self._mat_data(m) if m is not None else {}
            r = {"materiale": s["materiale"], "id": d.get("id", ""), "tykkelse": s["tykkelse"], "enhet": d.get("enhet", "m2")}
            if s.get("profil") is not None:
                # bjelke/søyle: volum fra profilets areal × lengde
                v = mengde.get("volum")
                r.update({"lengde": lengde, "volum": v, "vekt": v * d["tetthet"] if v and d.get("tetthet") else None, "profil": getattr(s["profil"], "ProfileName", None) or ""})
            elif s["tykkelse"] and areal:
                r["areal"] = areal
                r["volum"] = areal * s["tykkelse"]
                ramme = d.get("ramme")
                if ramme and ramme.get("cc"):
                    b, h, cc = float(ramme["b"]), float(ramme["h"]), float(ramme["cc"])
                    andel = min(1.0, b / cc)
                    if el.is_a("IfcWall") and lengde and hoyde:
                        lm = (int(lengde / cc) + 1) * hoyde + int(ramme.get("svill") or 0) * lengde
                    else:
                        lm = areal / cc  # dekke/tak/himling: én rad per c/c
                        if ramme.get("rutenett"):
                            lm *= 2
                    r["ramme"] = {"virke": ramme.get("virke"), "dimensjon": f"{b * 1000:.0f}×{h * 1000:.0f}", "cc": cc, "lopemeter": lm,
                                  "volumVirke": lm * b * h, "fyll": ramme.get("fyll"), "arealFyll": areal * (1 - andel),
                                  "volumFyll": areal * (1 - andel) * s["tykkelse"]}
                    if d.get("tetthet") and ramme.get("fyll") not in (None, "Luftspalte"):
                        fd = oppslag(ramme["fyll"]) or {}
                        vd = oppslag(ramme.get("virke") or "") or {}
                        r["vekt"] = r["ramme"]["volumFyll"] * (fd.get("rho") or 0) + r["ramme"]["volumVirke"] * (vd.get("rho") or 0)
                elif d.get("tetthet"):
                    r["vekt"] = r["volum"] * d["tetthet"]
            ut.append(r)
        return ut

    def materialliste(self):
        """Totaler per materiale i hele prosjektet (det kalkylen trenger), pluss rader per del."""
        tot = {}
        rader = []
        for el in self.f.by_type("IfcElement"):
            if el.is_a("IfcOpeningElement") or el.is_a("IfcVirtualElement") or not getattr(el, "Representation", None):
                continue
            beh = self._beholder(el) if hasattr(self, "_beholder") else None
            for r in self.materialmengder(el):
                rader.append({"del": el.GlobalId, "klasse": el.is_a(), "etasje": beh.Name if beh else "", **r})
                t = tot.setdefault(r["materiale"], {"materiale": r["materiale"], "id": r["id"], "enhet": r["enhet"], "areal": 0.0, "volum": 0.0, "lengde": 0.0, "vekt": 0.0, "deler": 0})
                t["areal"] += r.get("areal") or 0
                t["volum"] += r.get("volum") or 0
                t["lengde"] += r.get("lengde") or 0
                t["vekt"] += r.get("vekt") or 0
                t["deler"] += 1
                if r.get("ramme"):
                    rv = r["ramme"]
                    k = f'{rv["virke"]} {rv["dimensjon"]}'
                    tv = tot.setdefault(k, {"materiale": k, "id": "", "enhet": "lm", "areal": 0.0, "volum": 0.0, "lengde": 0.0, "vekt": 0.0, "deler": 0})
                    tv["lengde"] += rv["lopemeter"]
                    tv["volum"] += rv["volumVirke"]
                    tv["deler"] += 1
                    if rv.get("fyll") and rv["fyll"] != "Luftspalte":
                        tf = tot.setdefault(rv["fyll"], {"materiale": rv["fyll"], "id": (oppslag(rv["fyll"]) or {}).get("id", ""), "enhet": "m2", "areal": 0.0, "volum": 0.0, "lengde": 0.0, "vekt": 0.0, "deler": 0})
                        tf["areal"] += rv["arealFyll"]
                        tf["volum"] += rv["volumFyll"]
                        tf["deler"] += 1
        return {"totaler": sorted(tot.values(), key=lambda t: t["materiale"]), "rader": rader}

    def skriv_materialmengder(self):
        """Skriver mengdene per sjikt inn i IFC (IfcElementQuantity med IfcPhysicalComplexQuantity per sjikt).
        Kalkylen kan da lese m², m³, lm virke og fyll per materiale direkte fra hver del."""
        ls, as_, vs = self._enheter()

        def q(klasse, navn, verdi, attr):
            return self.f.create_entity(klasse, Name=navn, **{attr: float(verdi)})

        def fn():
            n = 0
            for el in self.f.by_type("IfcElement"):
                if el.is_a("IfcOpeningElement") or el.is_a("IfcVirtualElement") or not getattr(el, "Representation", None):
                    continue
                mm = self.materialmengder(el)
                if not mm:
                    continue
                eks = (uel.get_psets(el, qtos_only=True) or {}).get("ViddeArch_Materialmengder")
                if eks:
                    API("pset.remove_pset", self.f, product=el, pset=self.f.by_id(eks["id"]))
                deler = []
                for i, r in enumerate(mm):
                    hq = []
                    if r.get("tykkelse"):
                        hq.append(q("IfcQuantityLength", "Width", r["tykkelse"] / ls, "LengthValue"))
                    if r.get("areal"):
                        hq.append(q("IfcQuantityArea", "NetArea", r["areal"] / as_, "AreaValue"))
                    if r.get("volum"):
                        hq.append(q("IfcQuantityVolume", "NetVolume", r["volum"] / vs, "VolumeValue"))
                    if r.get("lengde"):
                        hq.append(q("IfcQuantityLength", "Length", r["lengde"] / ls, "LengthValue"))
                    if r.get("vekt"):
                        hq.append(q("IfcQuantityWeight", "NetWeight", r["vekt"], "WeightValue"))
                    if r.get("ramme"):
                        rv = r["ramme"]
                        hq.append(q("IfcQuantityLength", "FramingLength", rv["lopemeter"] / ls, "LengthValue"))
                        hq.append(q("IfcQuantityVolume", "FramingVolume", rv["volumVirke"] / vs, "VolumeValue"))
                        hq.append(q("IfcQuantityArea", "InfillArea", rv["arealFyll"] / as_, "AreaValue"))
                        hq.append(q("IfcQuantityVolume", "InfillVolume", rv["volumFyll"] / vs, "VolumeValue"))
                    if not hq:
                        continue
                    deler.append(self.f.create_entity("IfcPhysicalComplexQuantity", Name=r["materiale"],
                                                      Description=(r.get("ramme") or {}).get("virke") and f'{r["ramme"]["virke"]} {r["ramme"]["dimensjon"]} c/c {r["ramme"]["cc"] * 1000:.0f} + {r["ramme"]["fyll"]}' or None,
                                                      HasQuantities=hq, Discrimination="Layer", Quality=None, Usage=r.get("id") or None))
                if not deler:
                    continue
                qto = API("pset.add_qto", self.f, product=el, name="ViddeArch_Materialmengder")
                qto.MethodOfMeasurement = "Netto per sjikt, åpninger trukket fra"
                qto.Quantities = deler
                n += 1
            return {"deler": n}, set()
        return self.kjor(fn)[0]

    def materialer_json(self):
        return json.dumps(self.materialer(), ensure_ascii=False)
