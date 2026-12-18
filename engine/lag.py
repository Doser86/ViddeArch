# ViddeArch – lag og lagkombinasjoner (som ArchiCAD), lagret som IFC-standard: IfcPresentationLayerWithStyle
# med LayerOn (synlig) og LayerBlocked (låst) på delenes representasjoner. Kombinasjoner lagres i prosjektet.
import json
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

# standardlag: navn -> beskrivelse. Delene får lag etter klasse når de ikke har et selv.
STANDARDLAG = [
    ("A-Vegg ytter", "Yttervegger"), ("A-Vegg inner", "Innervegger"), ("A-Dekke", "Dekker og gulv"), ("A-Tak", "Tak"),
    ("A-Dør og vindu", "Dører, vinduer og glassfasader"), ("A-Trapp og rekkverk", "Trapper, ramper og rekkverk"),
    ("A-Himling", "Himlinger"), ("A-Rom", "Rom og soner"), ("A-Inventar", "Møbler og utstyr"),
    ("K-Bæresystem", "Søyler, bjelker og fundamenter"), ("E-Elektro", "Elektro"), ("V-VVS", "Ventilasjon og rør"),
    ("S-Situasjon", "Eiendomsgrense, nabobygg og vei"), ("T-Terreng", "Terreng"), ("D-Mål og tekst", "Mål, tekst, etiketter og symboler"),
]

KOMBINASJONER = {
    "Alle": None,
    "Plan arkitekt": ["A-Vegg ytter", "A-Vegg inner", "A-Dekke", "A-Tak", "A-Dør og vindu", "A-Trapp og rekkverk", "A-Rom", "A-Inventar", "K-Bæresystem", "D-Mål og tekst"],
    "Konstruksjon": ["A-Vegg ytter", "A-Vegg inner", "A-Dekke", "A-Tak", "K-Bæresystem", "A-Trapp og rekkverk", "D-Mål og tekst"],
    "Elektro": ["A-Vegg ytter", "A-Vegg inner", "A-Dekke", "A-Dør og vindu", "A-Rom", "E-Elektro", "D-Mål og tekst"],
    "VVS": ["A-Vegg ytter", "A-Vegg inner", "A-Dekke", "A-Dør og vindu", "A-Rom", "V-VVS", "D-Mål og tekst"],
    "Interiør": ["A-Vegg ytter", "A-Vegg inner", "A-Dekke", "A-Dør og vindu", "A-Himling", "A-Rom", "A-Inventar", "D-Mål og tekst"],
    "Situasjon": ["A-Vegg ytter", "A-Tak", "S-Situasjon", "T-Terreng", "D-Mål og tekst"],
}


def standardlag_for(el):
    k = el.is_a()
    if k.startswith("IfcWall"):
        ute = (uel.get_pset(el, "Pset_WallCommon") or {}).get("IsExternal")
        if ute is None:
            t = uel.get_type(el)
            ute = (uel.get_pset(t, "Pset_WallCommon") or {}).get("IsExternal") if t else None
        if ute is None:
            t = uel.get_type(el)
            ute = bool(t and any(o in (t.Name or "").lower() for o in ("ytter", "exterior", "external", "außen", "zewn")))
        return "A-Vegg ytter" if ute else "A-Vegg inner"
    if k == "IfcCovering":
        return "A-Himling" if uel.get_predefined_type(el) == "CEILING" else "A-Dekke"
    if k == "IfcSlab":
        return "A-Tak" if uel.get_predefined_type(el) == "ROOF" else "A-Dekke"
    if k == "IfcRoof":
        return "A-Tak"
    if k in ("IfcDoor", "IfcWindow", "IfcCurtainWall", "IfcPlate"):
        return "A-Dør og vindu"
    if k in ("IfcStair", "IfcStairFlight", "IfcRamp", "IfcRampFlight", "IfcRailing"):
        return "A-Trapp og rekkverk"
    if k in ("IfcSpace", "IfcVirtualElement"):
        return "A-Rom"
    if k in ("IfcFurniture", "IfcFurnishingElement", "IfcSanitaryTerminal", "IfcSystemFurnitureElement"):
        return "A-Inventar"
    if k in ("IfcColumn", "IfcBeam", "IfcFooting", "IfcMember", "IfcPile"):
        return "K-Bæresystem"
    if k in ("IfcOutlet", "IfcSwitchingDevice", "IfcLightFixture", "IfcCableSegment", "IfcCableCarrierSegment", "IfcJunctionBox",
             "IfcElectricDistributionBoard", "IfcAlarm", "IfcSensor"):
        return "E-Elektro"
    if k.startswith("IfcDuct") or k.startswith("IfcPipe") or k in ("IfcAirTerminal", "IfcUnitaryEquipment", "IfcFlowTerminal", "IfcValve", "IfcFan"):
        return "V-VVS"
    if k == "IfcGeographicElement":
        return "T-Terreng"
    if k == "IfcAnnotation":
        return "S-Situasjon" if (getattr(el, "ObjectType", "") or "") in ("PROPERTYBOUNDARY", "NEIGHBOURBUILDING", "ROAD") else "D-Mål og tekst"
    return "A-Inventar" if k == "IfcBuildingElementProxy" else "A-Vegg inner" if k.startswith("IfcBuildingElement") else "D-Mål og tekst"


class Lag:
    def _lagobjekter(self):
        return {l.Name: l for l in self.f.by_type("IfcPresentationLayerAssignment") if l.Name}

    def _lag(self, navn):
        """Finner eller lager laget (IfcPresentationLayerWithStyle, synlig og ulåst)."""
        eks = self._lagobjekter().get(navn)
        if eks is not None:
            return eks
        try:
            lag = API("layer.add_layer_with_style", self.f, name=navn)
        except Exception:
            lag = API("layer.add_layer", self.f, name=navn)
        besk = dict(STANDARDLAG).get(navn)
        if besk:
            lag.Description = besk
        if lag.is_a("IfcPresentationLayerWithStyle"):
            lag.LayerOn, lag.LayerFrozen, lag.LayerBlocked = True, False, False
        return lag

    def lag_av(self, el):
        """Laget delen ligger på: fra IFC (representasjonens lag), ellers standardlaget for klassen."""
        rep = getattr(el, "Representation", None)
        for r in (getattr(rep, "Representations", None) or []):
            for l in getattr(r, "LayerAssignments", None) or []:
                if l.Name:
                    return l.Name
        return standardlag_for(el)

    def skjult_lag(self, el):
        """True når delen ligger på et lag som er slått av (LayerOn = False). Da tegnes den ikke i plan, snitt og fasade."""
        if hasattr(self, "skjult_alternativ") and self.skjult_alternativ(el):
            return True  # designalternativ som ikke er aktivt
        if hasattr(self, "mvo_skjult") and self.mvo_skjult(el):
            return True  # slått av i modellvisningen
        synlige = getattr(self, "_lag_synlige", None)
        if synlige is not None:
            # en lagret visning tegnes med sine egne lag, uavhengig av hva som er slått på i tegneflaten
            navn = [l.Name for r in (getattr(getattr(el, "Representation", None), "Representations", None) or []) for l in (getattr(r, "LayerAssignments", None) or [])]
            navn = navn or [standardlag_for(el)]
            return not any(n in synlige for n in navn)
        if not self.f.by_type("IfcPresentationLayerWithStyle"):
            return False
        rep = getattr(el, "Representation", None)
        har = False
        for r in (getattr(rep, "Representations", None) or []):
            for l in getattr(r, "LayerAssignments", None) or []:
                har = True
                if l.is_a("IfcPresentationLayerWithStyle") and l.LayerOn is False:
                    return True
        if har:
            return False
        l = self._lagobjekter().get(standardlag_for(el))  # delen har ikke fått lag ennå: standardlaget gjelder
        return bool(l is not None and l.is_a("IfcPresentationLayerWithStyle") and l.LayerOn is False)

    def _sett_lag(self, el, navn):
        rep = getattr(el, "Representation", None)
        reps = list(getattr(rep, "Representations", None) or [])
        if not reps:
            return False
        lag = self._lag(navn)
        for r in reps:
            for gammel in list(getattr(r, "LayerAssignments", None) or []):
                if gammel != lag:
                    try:
                        API("layer.unassign_layer", self.f, items=[r], layer=gammel)
                    except Exception:
                        pass
            if lag not in (getattr(r, "LayerAssignments", None) or []):
                API("layer.assign_layer", self.f, items=[r], layer=lag)
        return True

    def tildel_standardlag(self):
        """Gir alle deler uten lag sitt standardlag (kjøres før lagring, så IFC-fila har lag på alt)."""
        n = 0
        for el in self.f.by_type("IfcProduct"):
            if el.is_a("IfcOpeningElement") or el.is_a("IfcSite") or el.is_a("IfcBuildingStorey") or el.is_a("IfcBuilding"):
                continue
            rep = getattr(el, "Representation", None)
            har = any(getattr(r, "LayerAssignments", None) for r in (getattr(rep, "Representations", None) or []))
            if not har and self._sett_lag(el, standardlag_for(el)):
                n += 1
        return n

    def lagliste(self):
        bruk = {}
        for el in self.f.by_type("IfcProduct"):
            if getattr(el, "Representation", None) and not el.is_a("IfcOpeningElement"):
                n = self.lag_av(el)
                bruk[n] = bruk.get(n, 0) + 1
        obj = self._lagobjekter()
        navn = [n for n, _ in STANDARDLAG] + sorted(n for n in set(obj) | set(bruk) if n not in dict(STANDARDLAG))
        ut = []
        for n in navn:
            l = obj.get(n)
            ut.append({"navn": n, "beskrivelse": (l.Description if l is not None and l.Description else dict(STANDARDLAG).get(n, "")),
                       "synlig": bool(getattr(l, "LayerOn", True)) if l is not None and l.is_a("IfcPresentationLayerWithStyle") else True,
                       "last": bool(getattr(l, "LayerBlocked", False)) if l is not None and l.is_a("IfcPresentationLayerWithStyle") else False,
                       "deler": bruk.get(n, 0), "standard": n in dict(STANDARDLAG)})
        return {"lag": ut, "kombinasjoner": self.lagkombinasjoner()}

    def sett_laginnstilling(self, navn, synlig=None, last=None, nytt_navn=None):
        def fn():
            self.tildel_standardlag()
            l = self._lag(navn)
            if synlig is not None and l.is_a("IfcPresentationLayerWithStyle"):
                l.LayerOn = bool(synlig)
            if last is not None and l.is_a("IfcPresentationLayerWithStyle"):
                l.LayerBlocked = bool(last)
            if nytt_navn:
                if nytt_navn in self._lagobjekter() and nytt_navn != navn:
                    raise ValueError("Det finnes allerede et lag med det navnet")
                l.Name = nytt_navn
            return {"navn": l.Name}, set()
        return self.kjor(fn)[0]

    def flytt_til_lag(self, ids, navn):
        if not str(navn or "").strip():
            raise ValueError("Laget må ha et navn")

        def fn():
            berort = set()
            for gid in ids:
                try:
                    el = self.f.by_guid(gid)
                except RuntimeError:
                    continue
                if self._sett_lag(el, navn):
                    berort.add(gid)
            return {"antall": len(berort)}, berort
        return self.kjor(fn)

    def lagkombinasjoner(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Lag") or {}
        try:
            egne = json.loads(d.get("Kombinasjoner") or "{}")
        except Exception:
            egne = {}
        return {**{k: v for k, v in KOMBINASJONER.items()}, **egne}

    def lagre_lagkombinasjon(self, navn, lag):
        if not str(navn or "").strip():
            raise ValueError("Lagkombinasjonen må ha et navn")
        if navn in KOMBINASJONER:
            raise ValueError("Navnet brukes av en innebygd lagkombinasjon")

        def fn():
            p = self.f.by_type("IfcProject")[0]
            d = uel.get_pset(p, "ViddeArch_Lag") or {}
            try:
                egne = json.loads(d.get("Kombinasjoner") or "{}")
            except Exception:
                egne = {}
            if lag is None:
                egne.pop(navn, None)
            else:
                egne[navn] = list(lag)
            eks = (uel.get_psets(p) or {}).get("ViddeArch_Lag")
            ps = self.f.by_id(eks["id"]) if eks else API("pset.add_pset", self.f, product=p, name="ViddeArch_Lag")
            API("pset.edit_pset", self.f, pset=ps, properties={"Kombinasjoner": json.dumps(egne, ensure_ascii=False)})
            return {"navn": navn}, set()
        return self.kjor(fn)[0]
