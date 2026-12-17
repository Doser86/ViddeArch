# ViddeArch – steg 4: elektro. Punkter (stikkontakter, brytere, lamper …), kurser, tavler og kabler/rør.
# Alle mål inn er i meter. Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run

# symbol -> (IFC4-klasse, predefinert type, IFC2X3-klasse, høyde over gulv i m (None = tak), boks b/d/h, farge, antall uttak)
ELSYMBOL = {
    "stikkontakt": ("IfcOutlet", "POWEROUTLET", "IfcFlowTerminal", 0.3, (0.08, 0.04, 0.08), (0.95, 0.95, 0.95), 1),
    "dobbel stikkontakt": ("IfcOutlet", "POWEROUTLET", "IfcFlowTerminal", 0.3, (0.16, 0.04, 0.08), (0.95, 0.95, 0.95), 2),
    "datauttak": ("IfcOutlet", "DATAOUTLET", "IfcFlowTerminal", 0.3, (0.08, 0.04, 0.08), (0.75, 0.85, 0.95), 1),
    "bryter": ("IfcSwitchingDevice", "TOGGLESWITCH", "IfcFlowController", 1.05, (0.08, 0.04, 0.08), (0.95, 0.95, 0.95), 1),
    "dimmer": ("IfcSwitchingDevice", "DIMMERSWITCH", "IfcFlowController", 1.05, (0.08, 0.04, 0.08), (0.95, 0.95, 0.95), 1),
    "lampe": ("IfcLightFixture", "POINTSOURCE", "IfcFlowTerminal", None, (0.25, 0.25, 0.08), (1.0, 0.92, 0.6), 1),
    "spot": ("IfcLightFixture", "POINTSOURCE", "IfcFlowTerminal", None, (0.09, 0.09, 0.05), (1.0, 0.92, 0.6), 1),
    "røykvarsler": ("IfcAlarm", "SMOKE", "IfcFlowTerminal", None, (0.11, 0.11, 0.04), (0.95, 0.4, 0.35), 1),
    "koblingsboks": ("IfcJunctionBox", "POWER", "IfcFlowFitting", 2.2, (0.1, 0.06, 0.1), (0.6, 0.6, 0.6), 0),
    "tavle": ("IfcElectricDistributionBoard", "DISTRIBUTIONBOARD", "IfcElectricDistributionPoint", 1.2, (0.6, 0.15, 0.8), (0.85, 0.85, 0.88), 0),
}
ELEKTRO_KLASSER = ("IfcOutlet", "IfcSwitchingDevice", "IfcLightFixture", "IfcAlarm", "IfcJunctionBox", "IfcElectricDistributionBoard",
                   "IfcElectricDistributionPoint", "IfcCableSegment", "IfcCableCarrierSegment")


class Elektro:
    def _elsymbol(self, el):
        """Hvilket symbol en del er. Våre egne har symbolet lagret; importerte gjenkjennes på klasse og type."""
        d = uel.get_pset(el, "ViddeArch_Elektro") or {}
        if d.get("Symbol"):
            return d["Symbol"]
        k = el.is_a()
        pt = getattr(el, "PredefinedType", None) or ""
        if k == "IfcOutlet":
            return "datauttak" if pt in ("DATAOUTLET", "COMMUNICATIONSOUTLET", "TELEPHONEOUTLET") else "stikkontakt"
        if k == "IfcSwitchingDevice":
            return "dimmer" if pt == "DIMMERSWITCH" else "bryter"
        if k == "IfcLightFixture":
            return "lampe"
        if k == "IfcAlarm":
            return "røykvarsler"
        if k == "IfcJunctionBox":
            return "koblingsboks"
        if k in ("IfcElectricDistributionBoard", "IfcElectricDistributionPoint"):
            return "tavle"
        if k in ("IfcCableSegment",):
            return "kabel"
        if k in ("IfcCableCarrierSegment",):
            return "rør"
        return None

    def er_elektro(self, el):
        return el.is_a() in ELEKTRO_KLASSER or bool(uel.get_pset(el, "ViddeArch_Elektro"))

    # ---------- punkter ----------
    def elpunkt(self, symbol, punkt, etasje_id, hoyde=None, vinkel=0.0):
        if symbol not in ELSYMBOL:
            raise ValueError("Ukjent elektrosymbol")
        k4, pt, k2, h0, (b, d, h), farge, uttak = ELSYMBOL[symbol]
        e, kote, eh = self._etasje_info(etasje_id)
        if hoyde is None:
            hoyde = (eh - h - 0.01) if h0 is None else h0
        ifc2x3 = self.f.schema == "IFC2X3"

        def fn():
            P = self.tilp
            sb = self._sb()
            prof = sb.profile(sb.rectangle(size=(P(b), P(d)), position=(P(-b / 2), P(-d / 2))))
            item = sb.extrude(prof, magnitude=P(h), position=(0.0, 0.0, P(float(hoyde))))
            el = API("root.create_entity", self.f, ifc_class=k2 if ifc2x3 else k4, name=symbol.capitalize())
            if ifc2x3:
                el.ObjectType = symbol
            elif hasattr(el, "PredefinedType"):
                try:
                    el.PredefinedType = pt
                except Exception:
                    pass
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [item]))
            v = math.radians(float(vinkel))
            self._plasser_si(el, self._ramme((punkt[0], punkt[1], kote), (math.cos(v), math.sin(v))))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, "Elektro – " + symbol, "", farge)
            self._pset(el, "ViddeArch_Elektro", {"Symbol": symbol, "AntallUttak": int(uttak), "Monteringshoyde": float(hoyde)})
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- kabel og rør ----------
    def kabel(self, punkter, etasje_id, art="kabel", hoyde=2.3, kurs_id=None, tillegg=0.0):
        """Kabel eller trekkerør langs en linje i planet, i gitt høyde over gulv. tillegg = ekstra meter (opp/ned til punkter)."""
        if len(punkter) < 2:
            raise ValueError("Kabelen trenger minst to punkter")
        e, kote, eh = self._etasje_info(etasje_id)
        ifc2x3 = self.f.schema == "IFC2X3"
        L = sum(math.hypot(punkter[i + 1][0] - punkter[i][0], punkter[i + 1][1] - punkter[i][1]) for i in range(len(punkter) - 1))
        radius = 0.008 if art == "kabel" else 0.016

        def fn():
            P = self.tilp
            sb = self._sb()
            x0, y0 = punkter[0]
            sti = sb.polyline([(P(x - x0), P(y - y0), P(float(hoyde))) for x, y in punkter])
            item = sb.create_swept_disk_solid(sti, P(radius))
            if ifc2x3:
                el = API("root.create_entity", self.f, ifc_class="IfcFlowSegment", name="Kabel" if art == "kabel" else "Trekkerør")
                el.ObjectType = art
            else:
                el = API("root.create_entity", self.f, ifc_class="IfcCableSegment" if art == "kabel" else "IfcCableCarrierSegment",
                         name="Kabel" if art == "kabel" else "Trekkerør")
                try:
                    el.PredefinedType = "CABLESEGMENT" if art == "kabel" else "CONDUITSEGMENT"
                except Exception:
                    pass
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [item]))
            self._plasser_si(el, self._ramme((x0, y0, kote), (1, 0)))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, "Elektro – " + art, "", (0.2, 0.2, 0.22) if art == "kabel" else (0.55, 0.6, 0.7))
            self._pset(el, "ViddeArch_Elektro", {"Symbol": art, "Lengde": float(L + float(tillegg or 0)), "Tillegg": float(tillegg or 0),
                                                 "Punkter": ";".join(f"{x:.4f},{y:.4f}" for x, y in punkter), "Hoyde": float(hoyde)})
            if kurs_id:
                self._til_kurs([el], self.f.by_guid(kurs_id))
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- kurser ----------
    def _kursklasse(self):
        return "IfcSystem" if self.f.schema == "IFC2X3" else "IfcDistributionCircuit"

    def kurser(self):
        ut = []
        for s in self.alle(self._kursklasse()):
            d = uel.get_pset(s, "ViddeArch_Kurs")
            if d is None and self.f.schema == "IFC2X3":
                continue
            d = d or {}
            ut.append({"id": s.GlobalId, "navn": s.Name or "", "tavle": d.get("Tavle") or "", "sikring": d.get("Sikring"),
                       "kabeltype": d.get("Kabeltype") or "", "beskrivelse": getattr(s, "Description", None) or ""})
        ut.sort(key=lambda k: (k["tavle"], _naturlig(k["navn"])))
        return ut

    def lag_kurs(self, navn, tavle_id=None, sikring=None, kabeltype="", beskrivelse=""):
        def fn():
            s = API("system.add_system", self.f, ifc_class=self._kursklasse())
            s.Name = navn
            if beskrivelse:
                s.Description = beskrivelse
            self._pset(s, "ViddeArch_Kurs", {"Tavle": tavle_id or "", "Sikring": float(sikring) if sikring else None, "Kabeltype": kabeltype or ""})
            return {"id": s.GlobalId}, set()
        return self.kjor(fn)[0]

    def endre_kurs(self, gid, navn=None, tavle_id=None, sikring=None, kabeltype=None, beskrivelse=None):
        def fn():
            s = self.f.by_guid(gid)
            if navn is not None:
                s.Name = navn
            if beskrivelse is not None:
                s.Description = beskrivelse
            ps = uel.get_pset(s, "ViddeArch_Kurs")
            verdier = {}
            if tavle_id is not None:
                verdier["Tavle"] = tavle_id
            if sikring is not None:
                verdier["Sikring"] = float(sikring) if sikring != "" else None
            if kabeltype is not None:
                verdier["Kabeltype"] = kabeltype
            if verdier:
                if ps:
                    API("pset.edit_pset", self.f, pset=self.f.by_id(ps["id"]), properties=verdier)
                else:
                    self._pset(s, "ViddeArch_Kurs", verdier)
            return {"id": gid}, set()
        return self.kjor(fn)[0]

    def _kurs_for(self, el):
        for r in getattr(el, "HasAssignments", []) or []:
            if r.is_a("IfcRelAssignsToGroup") and r.RelatingGroup.is_a(self._kursklasse()):
                return r.RelatingGroup
        return None

    def _til_kurs(self, els, kurs):
        for el in els:
            gammel = self._kurs_for(el)
            if gammel is not None:
                API("system.unassign_system", self.f, products=[el], system=gammel)
            if kurs is not None:
                API("system.assign_system", self.f, products=[el], system=kurs)

    def tilordne_kurs(self, ids, kurs_id):
        def fn():
            kurs = self.f.by_guid(kurs_id) if kurs_id else None
            self._til_kurs([self.f.by_guid(g) for g in ids], kurs)
            return {"antall": len(ids)}, set()
        return self.kjor(fn)[0]

    def slett_kurs(self, gid):
        def fn():
            API("system.remove_system", self.f, system=self.f.by_guid(gid))
            return {"id": gid}, set()
        return self.kjor(fn)[0]

    # ---------- lister ----------
    def elektroliste(self):
        punkter, kabler = [], []
        tavler = {}
        for el in self.f.by_type("IfcProduct"):
            if not self.er_elektro(el):
                continue
            sym = self._elsymbol(el)
            if sym is None:
                continue
            beh = self._beholder(el)
            kurs = self._kurs_for(el)
            d = uel.get_pset(el, "ViddeArch_Elektro") or {}
            rad = {"id": el.GlobalId, "symbol": sym, "navn": el.Name or "", "etasje": beh.Name if beh else "",
                   "kurs": kurs.GlobalId if kurs else None, "kursNavn": kurs.Name if kurs else ""}
            if sym in ("kabel", "rør"):
                rad["lengde"] = d.get("Lengde")
                kabler.append(rad)
            else:
                rad["uttak"] = d.get("AntallUttak", ELSYMBOL.get(sym, (0,) * 7)[6])
                rad["hoyde"] = d.get("Monteringshoyde")
                if sym == "tavle":
                    tavler[el.GlobalId] = el.Name or "Tavle"
                punkter.append(rad)
        kurser = self.kurser()
        for k in kurser:
            k["tavleNavn"] = tavler.get(k["tavle"], "")
            k["punkter"] = {}
            for p in punkter:
                if p["kurs"] == k["id"]:
                    k["punkter"][p["symbol"]] = k["punkter"].get(p["symbol"], 0) + 1
            k["kabel"] = sum((c.get("lengde") or 0) for c in kabler if c["kurs"] == k["id"] and c["symbol"] == "kabel")
            k["ror"] = sum((c.get("lengde") or 0) for c in kabler if c["kurs"] == k["id"] and c["symbol"] == "rør")
        return {"punkter": punkter, "kabler": kabler, "kurser": kurser, "tavler": [{"id": k, "navn": v} for k, v in tavler.items()],
                "symboler": list(ELSYMBOL.keys())}

    # ---------- plansymboler ----------
    def _elplan_symbol(self, el):
        """Enkle plansymboler i IEC 60617-stil, i modellens meter. Kabler tegnes som linje langs føringen."""
        sym = self._elsymbol(el)
        if sym is None:
            return []
        m = upl.get_local_placement(el.ObjectPlacement).copy()
        m[:3, 3] *= self.skala
        P = lambda x, y: tuple((m @ np.array([x, y, 0, 1.0]))[:2])
        prim = []

        def sirkel(cx, cy, r):
            prim.append({"t": "sirkel", "p": P(cx, cy), "r": r, "lag": "elektro"})

        def linje(a, b):
            prim.append({"t": "linje", "a": P(*a), "b": P(*b), "lag": "elektro"})

        r = 0.12
        if sym in ("kabel", "rør"):
            d = uel.get_pset(el, "ViddeArch_Elektro") or {}
            pts = [tuple(map(float, s.split(","))) for s in (d.get("Punkter") or "").split(";") if s]
            for a, b in zip(pts, pts[1:]):
                prim.append({"t": "linje", "a": a, "b": b, "lag": "elektro", "stiplet": sym == "rør"})
            return prim
        if sym in ("stikkontakt", "dobbel stikkontakt", "datauttak"):
            # halvsirkel mot veggen med strek ut (stikkontakt); to streker for dobbel; trekant for data
            if sym == "datauttak":
                linje((-r, 0), (r, 0)); linje((r, 0), (0, r * 1.6)); linje((0, r * 1.6), (-r, 0))
            else:
                prim.append({"t": "bue", "p": P(0, 0), "r": r, "fra": math.degrees(math.atan2(m[1][0], m[0][0])), "til": math.degrees(math.atan2(m[1][0], m[0][0])) + 180, "lag": "elektro"})
                linje((-r, 0), (r, 0))
                linje((0, r), (0, r * 1.8))
                if sym == "dobbel stikkontakt":
                    linje((-r * 0.5, r * 0.86), (-r * 0.5, r * 1.8)); linje((r * 0.5, r * 0.86), (r * 0.5, r * 1.8))
        elif sym in ("bryter", "dimmer"):
            sirkel(0, 0, r * 0.6)
            linje((r * 0.42, r * 0.42), (r * 1.4, r * 1.4)); linje((r * 1.4, r * 1.4), (r * 1.8, r * 1.0))
            if sym == "dimmer":
                linje((-r * 0.5, -r * 1.1), (r * 0.5, -r * 1.1))
        elif sym in ("lampe", "spot"):
            rr = r if sym == "lampe" else r * 0.6
            sirkel(0, 0, rr)
            k = rr * 0.707
            linje((-k, -k), (k, k)); linje((-k, k), (k, -k))
        elif sym == "røykvarsler":
            sirkel(0, 0, r)
            prim.append({"t": "tekst", "p": P(0, 0), "tekst": "R", "h": 2.0, "lag": "tekst", "dy": 0.7})
        elif sym == "koblingsboks":
            sirkel(0, 0, r * 0.5)
            prim.append({"t": "flate", "ytre": [P(-r * 0.25, -r * 0.25), P(r * 0.25, -r * 0.25), P(r * 0.25, r * 0.25), P(-r * 0.25, r * 0.25)], "hull": [], "fyll": "#222", "lag": "elektro"})
        elif sym == "tavle":
            b, d = 0.3, 0.075
            prim.append({"t": "flate", "ytre": [P(-b, -d), P(b, -d), P(b, d), P(-b, d)], "hull": [], "fyll": "#fff", "lag": "elektro"})
            prim.append({"t": "flate", "ytre": [P(-b, -d), P(b, -d), P(-b, d)], "hull": [], "fyll": "#222", "lag": "elektro"})
            for a, c in (((-b, -d), (b, -d)), ((b, -d), (b, d)), ((b, d), (-b, d)), ((-b, d), (-b, -d))):
                linje(a, c)
        kurs = self._kurs_for(el)
        if kurs is not None and sym != "tavle":
            prim.append({"t": "tekst", "p": P(r * 1.6, -r * 1.2), "tekst": kurs.Name or "", "h": 1.8, "lag": "tekst", "anker": "start"})
        return prim


def _naturlig(s):
    import re
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", s or "")]
