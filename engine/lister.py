# ViddeArch – steg 4: skjema og mengder. Dør- og vindusskjema med mangelliste, romskjema, mengder netto/brutto,
# NS 3451, skriving av mengder til IFC (for kalkylen i MTN-reg), Excel og MS Project XML (planleggeren).
# Regel: det som står i IFC-fila brukes først. Det vi regner ut selv merkes med kilde «beregnet».
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import datetime
import math
import re
from xml.sax.saxutils import escape

import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.geom
import ifcopenshell.util.element as uel
import ifcopenshell.util.unit as uunit

API = ifcopenshell.api.run

# Forslag til NS 3451 når modellen ikke har det selv. Merkes alltid «foreslått».
NS3451_NAVN = {
    "21": "Grunn og fundamenter", "22": "Bæresystemer", "222": "Søyler", "223": "Bjelker",
    "23": "Yttervegger", "231": "Bærende yttervegger", "232": "Ikke-bærende yttervegger", "234": "Vinduer, dører, porter (yttervegg)",
    "24": "Innervegger", "241": "Bærende innervegger", "242": "Ikke-bærende innervegger", "244": "Vinduer, dører (innervegg)",
    "25": "Dekker", "251": "Frittbærende dekker", "252": "Gulv på grunn", "26": "Yttertak", "28": "Trapper, balkonger m.m.",
    "43": "Lavspent forsyning", "44": "Lys", "45": "Elvarme", "54": "Alarm- og signalsystemer", "31": "Sanitær",
}
GRUPPE_REKKEFOLGE = ["22", "23", "25", "26", "24", "28", "31", "43", "44", "54"]


class Lister:
    # ---------------------------------------------------------------- hjelpere
    def _enheter(self):
        return (uunit.calculate_unit_scale(self.f, "LENGTHUNIT"), uunit.calculate_unit_scale(self.f, "AREAUNIT"),
                uunit.calculate_unit_scale(self.f, "VOLUMEUNIT"))

    def _mesh(self, el):
        try:
            sh = ifcopenshell.geom.create_shape(self._innstillinger(), el)
        except Exception:
            return None
        v = np.asarray(sh.geometry.verts, float).reshape(-1, 3)
        f = np.asarray(sh.geometry.faces, int).reshape(-1, 3)
        return (v, f) if len(f) else None

    @staticmethod
    def _mesh_tall(v, f):
        tri = v[f]
        kr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        A = 0.5 * np.linalg.norm(kr, axis=1)
        n = kr / np.maximum(np.linalg.norm(kr, axis=1)[:, None], 1e-12)
        vol = abs(float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()) / 6.0)
        return A, n, vol

    def _qto(self, el):
        """Mengder som allerede står i IFC-fila (alle Qto-sett), regnet om til meter."""
        ls, as_, vs = self._enheter()
        ut = {}
        for navn, verdier in (uel.get_psets(el, qtos_only=True) or {}).items():
            for k, v in verdier.items():
                if k == "id" or not isinstance(v, (int, float)):
                    continue
                kl = k.lower()
                if "area" in kl:
                    ut[k] = v * as_
                elif "volume" in kl:
                    ut[k] = v * vs
                elif any(x in kl for x in ("length", "width", "height", "depth", "perimeter", "thickness")):
                    ut[k] = v * ls
                else:
                    ut[k] = v
        return ut

    def _felles(self, el, navn):
        k = el.is_a()
        for ps in (f"Pset_{k[3:]}Common", f"Pset_{k[3:].replace('StandardCase', '')}Common"):
            d = uel.get_pset(el, ps)
            if d and navn in d:
                return d[navn]
        return None

    def ns3451(self, el):
        """(kode, navn, kilde). Kilde = 'IFC' når modellen har det, 'foreslått' når vi foreslår ut fra klassen."""
        try:
            import ifcopenshell.util.classification as ucl
            for r in ucl.get_references(el) or []:
                kode = getattr(r, "Identification", None) or getattr(r, "ItemReference", None)
                sys_ = ucl.get_classification(r)
                if kode and (sys_ is None or "3451" in (sys_.Name or "") or re.fullmatch(r"\d{2,3}(\.\d+)?", str(kode))):
                    return str(kode), r.Name or NS3451_NAVN.get(str(kode)[:3], ""), "IFC"
        except Exception:
            pass
        for navn, verdier in (uel.get_psets(el) or {}).items():
            for k, v in verdier.items():
                if k != "id" and v and ("3451" in k or "bygningsdel" in k.lower()) and re.match(r"\d{2,3}", str(v)):
                    kode = re.match(r"\d{2,3}", str(v)).group(0)
                    return kode, NS3451_NAVN.get(kode, ""), "IFC"
        kode = self._foreslaa_ns(el)
        return (kode, NS3451_NAVN.get(kode, ""), "foreslått") if kode else (None, "", "")

    def _foreslaa_ns(self, el):
        k = el.is_a()
        ute = self._felles(el, "IsExternal")
        baer = self._felles(el, "LoadBearing")
        if k.startswith("IfcWall") or k == "IfcCurtainWall":
            if ute is None:
                return None
            return ("231" if baer else "232") if ute else ("241" if baer else "242")
        if k in ("IfcDoor", "IfcWindow"):
            vert = self._vert(el)
            ute = ute if ute is not None else (self._felles(vert, "IsExternal") if vert else None)
            return None if ute is None else ("234" if ute else "244")
        if k == "IfcColumn":
            return "222"
        if k == "IfcBeam":
            return "223"
        if k == "IfcRoof" or (k == "IfcSlab" and uel.get_predefined_type(el) == "ROOF"):
            return "26"
        if k == "IfcSlab":
            pt = uel.get_predefined_type(el)
            return "252" if pt == "BASESLAB" else ("251" if pt in ("FLOOR", None, "NOTDEFINED") else None)
        if k in ("IfcStair", "IfcStairFlight", "IfcRamp", "IfcRailing"):
            return "28"
        if k == "IfcCovering" and (getattr(el, "ObjectType", None) or "") in ("HJORNEKASSE", "HJORNELIST"):
            return "235" if el.ObjectType == "HJORNEKASSE" else "245"   # utvendig / innvendig kledning og overflate
        if k == "IfcGeographicElement":
            tf = uel.get_pset(el, "ViddeArch_Terrengflate") or {}
            if tf:
                return {"asfalt": "76", "grus": "76", "heller": "76", "fjell": "71"}.get(tf.get("Art"), "77")
            if uel.get_pset(el, "ViddeArch_Vegetasjon"):
                return "77"   # park og hage
            return "71"
        if k == "IfcSanitaryTerminal":
            return "31"
        if self.er_elektro(el):
            s = self._elsymbol(el)
            if s in ("lampe", "spot"):
                return "44"
            if s == "røykvarsler":
                return "54"
            if s:
                return "43"
        return None

    def _vert(self, el):
        for r in getattr(el, "FillsVoids", []) or []:
            return r.RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement
        return None

    # ---------------------------------------------------------------- mengder
    def mengde(self, el):
        """Mengder for én del i meter, m² og m³, med kilde for hver verdi."""
        k = el.is_a()
        q = self._qto(el)
        ut = {"antall": 1}
        kilde = {}

        def sett(navn, verdi, kilden):
            if verdi is not None and math.isfinite(float(verdi)):
                ut[navn] = float(verdi)
                kilde[navn] = kilden

        def fra_ifc(navn, *nokler):
            for n in nokler:
                if n in q and q[n]:
                    sett(navn, q[n], "IFC")
                    return True
            return False

        mesh = None

        def m():
            nonlocal mesh
            if mesh is None:
                mesh = self._mesh(el) or False
            return mesh or None

        if k.startswith("IfcWall") or k == "IfcCurtainWall":
            a = self._vegg_akse(el) if k.startswith("IfcWall") else None
            if not fra_ifc("lengde", "Length") and a:
                sett("lengde", a[2], "beregnet")
            if not fra_ifc("hoyde", "Height") and a:
                sett("hoyde", self._vegg_hoyde(el), "beregnet")
            if not fra_ifc("tykkelse", "Width") and a and a[3]:
                sett("tykkelse", a[3], "beregnet")
            aapn = self._aapningsareal(el)
            sett("aapninger", aapn, "beregnet")
            # vegg kappet mot tak eller trapp (bolsk kapping): høyde og areal fra den virkelige formen, ikke fra ekstruderingen
            kappet = False
            if k.startswith("IfcWall") and not {"Height", "GrossSideArea", "NetSideArea"} & set(q):
                try:
                    import ifcopenshell.util.representation as _ur
                    _b = _ur.get_representation(el, "Model", "Body", "MODEL_VIEW")
                    kappet = bool(_b) and any(i.is_a("IfcBooleanResult") for i in _b.Items)
                except Exception:
                    kappet = False
            if kappet and m():
                V_ = m()[0]
                A, n, _ = self._mesh_tall(*m())
                hor = np.abs(n[:, 2]) < 0.1
                if len(V_) and hor.any():
                    sett("hoyde", float(V_[:, 2].max() - V_[:, 2].min()), "beregnet")
                    d = n[hor][np.argmax(A[hor])]
                    side = hor & (np.abs(n @ d) > 0.95)
                    sett("arealNetto", float(A[side].sum()) / 2.0, "beregnet")
                    sett("arealBrutto", ut["arealNetto"] + aapn, "beregnet")
            if not fra_ifc("arealBrutto", "GrossSideArea") and "lengde" in ut and "hoyde" in ut and "arealBrutto" not in ut:
                sett("arealBrutto", ut["lengde"] * ut["hoyde"], "beregnet")
            if "arealNetto" not in ut and not fra_ifc("arealNetto", "NetSideArea"):
                if "arealBrutto" in ut:
                    sett("arealNetto", max(0.0, ut["arealBrutto"] - aapn), "beregnet")
                elif m():
                    A, n, _ = self._mesh_tall(*m())
                    hor = np.abs(n[:, 2]) < 0.1
                    if hor.any():
                        d = n[hor][np.argmax(A[hor])]
                        side = hor & (np.abs(n @ d) > 0.95)
                        sett("arealNetto", float(A[side].sum()) / 2.0, "beregnet")
                        sett("arealBrutto", ut["arealNetto"] + aapn, "beregnet")
            if not fra_ifc("volum", "NetVolume", "GrossVolume") and m():
                sett("volum", self._mesh_tall(*m())[2], "beregnet")
        elif (k in ("IfcFooting", "IfcPipeSegment") or (k == "IfcCovering" and getattr(el, "PredefinedType", None) == "SKIRTINGBOARD")) and \
                any((uel.get_pset(el, ps) or {}).get("Lengde") for ps in ("ViddeArch_Fundament", "ViddeArch_Takrenne", "ViddeArch_Belegg")):
            # løpemeter fra delen selv (fotlist, såle, takrenne, nedløp)
            for ps in ("ViddeArch_Fundament", "ViddeArch_Takrenne", "ViddeArch_Belegg"):
                d = uel.get_pset(el, ps) or {}
                if d.get("Lengde"):
                    sett("lengde", float(d["Lengde"]), "beregnet")
                    break
            if m():
                sett("volum", self._mesh_tall(*m())[2], "beregnet")
        elif k == "IfcCovering" and (getattr(el, "ObjectType", None) or "") in ("HJORNEKASSE", "HJORNELIST"):
            d = uel.get_pset(el, "ViddeArch_Hjornekasse") or {}
            h = d.get("Hoyde")
            bord = 2 if el.ObjectType == "HJORNEKASSE" else 1
            if h:
                sett("hoyde", h, "beregnet")
                sett("lengde", float(h) * bord, "beregnet")   # løpemeter bord
            sett("bredde", d.get("Bredde"), "beregnet")
            sett("tykkelse", d.get("Tykkelse"), "beregnet")
            if m():
                sett("volum", self._mesh_tall(*m())[2], "beregnet")
        elif k == "IfcGeographicElement":
            tf = uel.get_pset(el, "ViddeArch_Terrengflate")
            vg = uel.get_pset(el, "ViddeArch_Vegetasjon")
            if tf:
                sett("arealBrutto", tf.get("Areal"), "beregnet")   # areal i plan
                if m():
                    A, n, _ = self._mesh_tall(*m())
                    sett("arealNetto", float(A[n[:, 2] > 0.2].sum()), "beregnet")  # areal langs terrenget
            elif vg:
                sett("hoyde", vg.get("Hoyde"), "beregnet")
                if vg.get("Lengde"):
                    sett("lengde", vg.get("Lengde"), "beregnet")
            elif m():
                A, n, _ = self._mesh_tall(*m())
                sett("arealNetto", float(A[n[:, 2] > 0.2].sum()), "beregnet")
        elif k == "IfcCovering" and (uel.get_pset(el, "ViddeArch_Kledning") or {}).get("Vegg"):
            d = uel.get_pset(el, "ViddeArch_Kledning") or {}
            sett("arealNetto", float(d.get("Areal") or 0), "beregnet")
            sett("lengde", float(d.get("LmBord") or 0), "beregnet")
            if d.get("LmLekt"):
                sett("lektLengde", float(d["LmLekt"]), "beregnet")
        elif k == "IfcSlab" or k == "IfcCovering":
            if not fra_ifc("arealNetto", "NetArea") and m():
                A, n, _ = self._mesh_tall(*m())
                sett("arealNetto", float(A[n[:, 2] > 0.9].sum()), "beregnet")
            if not fra_ifc("arealBrutto", "GrossArea") and "arealNetto" in ut:
                sett("arealBrutto", ut["arealNetto"] + self._aapningsareal(el, horisontal=True), "beregnet")
            if not fra_ifc("tykkelse", "Width", "Depth"):
                t = uel.get_type(el)
                if t is not None and self.type_tykkelse(t):
                    sett("tykkelse", self.type_tykkelse(t), "beregnet")
            fra_ifc("omkrets", "Perimeter")
            if not fra_ifc("volum", "NetVolume", "GrossVolume") and m():
                sett("volum", self._mesh_tall(*m())[2], "beregnet")
        elif k == "IfcRoof" or k.startswith("IfcRoof"):
            if not fra_ifc("arealNetto", "NetArea", "GrossArea") and m():
                A, n, _ = self._mesh_tall(*m())
                sett("arealNetto", float(A[n[:, 2] > 0.2].sum()), "beregnet")
            if "arealNetto" in ut:
                sett("arealBrutto", ut["arealNetto"], kilde["arealNetto"])
            if m():
                sett("volum", self._mesh_tall(*m())[2], "beregnet")
        elif k in ("IfcColumn", "IfcBeam", "IfcMember", "IfcPile", "IfcFooting"):
            kb = (uel.get_pset(el, "ViddeArch_Kantbord") or {}).get("Lengde") if k == "IfcMember" else None
            if kb not in (None, ""):
                sett("lengde", float(kb), "beregnet")
            elif not fra_ifc("lengde", "Length") and m():
                v = m()[0]
                ext = v.max(axis=0) - v.min(axis=0)
                sett("lengde", float(ext[2] if k == "IfcColumn" else max(ext[0], ext[1], math.hypot(ext[0], ext[1]) if k == "IfcBeam" else ext[0])), "beregnet")
            if not fra_ifc("volum", "NetVolume", "GrossVolume") and m():
                sett("volum", self._mesh_tall(*m())[2], "beregnet")
        elif k in ("IfcDoor", "IfcWindow"):
            b = self.tilm(el.OverallWidth) if getattr(el, "OverallWidth", None) else None
            h = self.tilm(el.OverallHeight) if getattr(el, "OverallHeight", None) else None
            sett("bredde", b, "IFC")
            sett("hoyde", h, "IFC")
            if not fra_ifc("arealNetto", "Area") and b and h:
                sett("arealNetto", b * h, "beregnet")
        elif k == "IfcSpace":
            if not fra_ifc("arealNetto", "NetFloorArea", "GrossFloorArea") and m():
                A, n, _ = self._mesh_tall(*m())
                sett("arealNetto", float(A[n[:, 2] < -0.9].sum()), "beregnet")
            fra_ifc("omkrets", "NetPerimeter", "GrossPerimeter")
            if not fra_ifc("hoyde", "Height", "FinishCeilingHeight") and m():
                v = m()[0]
                sett("hoyde", float(v[:, 2].max() - v[:, 2].min()), "beregnet")
            if not fra_ifc("volum", "NetVolume", "GrossVolume") and m():
                sett("volum", self._mesh_tall(*m())[2], "beregnet")
        elif k == "IfcBuildingElementProxy" and (getattr(el, "ObjectType", None) or "") == "MORPH":
            if m():
                A, n, V = self._mesh_tall(*m())
                sett("volum", V, "beregnet")
                sett("arealBrutto", float(A.sum()), "beregnet")   # overflate
                v = m()[0]
                sett("hoyde", float(v[:, 2].max() - v[:, 2].min()), "beregnet")
        elif k == "IfcRailing":
            d = uel.get_pset(el, "ViddeArch_Rekkverk") or {}
            if not fra_ifc("lengde", "Length") and d.get("Lengde"):
                sett("lengde", d["Lengde"], "beregnet")
        elif self.er_elektro(el):
            d = uel.get_pset(el, "ViddeArch_Elektro") or {}
            if d.get("Lengde"):
                sett("lengde", d["Lengde"], "beregnet")
        return ut, kilde

    def _aapningsareal(self, el, horisontal=False):
        """Areal av åpningene i en del. Dører/vinduer: bredde × høyde fra IFC. Tomme hull: målt på hullets form."""
        sum_ = 0.0
        for r in getattr(el, "HasOpenings", []) or []:
            o = r.RelatedOpeningElement
            fyll = [x.RelatedBuildingElement for x in (getattr(o, "HasFillings", []) or [])]
            if fyll and not horisontal:
                for d in fyll:
                    if getattr(d, "OverallWidth", None) and getattr(d, "OverallHeight", None):
                        sum_ += self.tilm(d.OverallWidth) * self.tilm(d.OverallHeight)
                continue
            mh = self._mesh(o)
            if not mh:
                continue
            v = mh[0]
            if horisontal:
                ext = v.max(axis=0) - v.min(axis=0)
                sum_ += float(ext[0] * ext[1])
            else:
                a = self._vegg_akse(el)
                if a:
                    d = np.array([a[1][0] - a[0][0], a[1][1] - a[0][1]], float)
                    d /= max(np.linalg.norm(d), 1e-9)
                    p = v[:, :2] @ d
                    sum_ += float((p.max() - p.min()) * (v[:, 2].max() - v[:, 2].min()))
        return sum_

    def mengder(self):
        rader = []
        for el in self.f.by_type("IfcElement"):
            if el.is_a("IfcOpeningElement") or el.is_a("IfcVirtualElement") or not getattr(el, "Representation", None):
                continue
            # hjelpedeler (bolske operasjoner o.l.) tas ikke med
            if (getattr(el, "ObjectType", None) or "").lower() in ("hjelpeobjekt", "operator"):
                continue
            if self.skjult_alternativ(el):
                continue  # designalternativ som ikke er aktivt
            mengde, kilde = self.mengde(el)
            beh = self._beholder(el)
            t = uel.get_type(el)
            kode, ns_navn, ns_kilde = self.ns3451(el)
            rader.append({"id": el.GlobalId, "klasse": el.is_a(), "navn": el.Name or "", "type": t.Name if t else (getattr(el, "ObjectType", None) or ""),
                          "etasje": beh.Name if beh else "", "ns3451": kode, "nsNavn": ns_navn, "nsKilde": ns_kilde,
                          "mengde": mengde, "kilde": kilde})
        return {"rader": rader, "bta": self.bta()}

    def bta(self):
        """BTA per etasje, beregnet som unionen av dekkenes omriss sett ovenfra (bruttoareal av dekkene)."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        ut = []
        for e in self.etasjer():
            et = self.etasje(e["id"])
            flater = []
            for el in uel.get_decomposition(et):
                if el.is_a("IfcSlab") and uel.get_predefined_type(el) != "ROOF":
                    mh = self._mesh(el)
                    if not mh:
                        continue
                    v, f = mh
                    A, n, _ = self._mesh_tall(v, f)
                    for i in np.where(n[:, 2] > 0.9)[0]:
                        p = Polygon(v[f[i]][:, :2])
                        if p.is_valid and p.area > 1e-8:
                            flater.append(p)
            areal = unary_union(flater).area if flater else 0.0
            ut.append({"etasje": e["navn"], "bta": areal})
        return ut

    # ---------------------------------------------------------------- dør- og vindusskjema
    def dorvindu(self):
        rader = []
        for el in list(self.alle("IfcDoor")) + list(self.alle("IfcWindow")):
            if self.skjult_alternativ(el):
                continue
            beh = self._beholder(el)
            t = uel.get_type(el)
            vert = self._vert(el)
            ute = self._felles(el, "IsExternal")
            if ute is None and vert is not None:
                ute = self._felles(vert, "IsExternal")
            ot = getattr(el, "OperationType", None) or (getattr(t, "OperationType", None) if t else None)
            if el.is_a("IfcWindow"):
                ot = getattr(el, "PartitioningType", None) or (getattr(t, "PartitioningType", None) if t else None) or ot
            rader.append({
                "id": el.GlobalId, "art": "dør" if el.is_a("IfcDoor") else "vindu", "merke": getattr(el, "Tag", None) or "",
                "navn": el.Name or "", "type": t.Name if t else "", "etasje": beh.Name if beh else "",
                "bredde": self.tilm(el.OverallWidth) if getattr(el, "OverallWidth", None) else None,
                "hoyde": self.tilm(el.OverallHeight) if getattr(el, "OverallHeight", None) else None,
                "utvendig": ute, "brann": self._felles(el, "FireRating") or "", "lyd": self._felles(el, "AcousticRating") or "",
                "uverdi": self._felles(el, "ThermalTransmittance"), "universell": self._felles(el, "HandicapAccessible"),
                "slag": ot or "", "vegg": vert.Name if vert is not None else "",
            })
        rader.sort(key=lambda r: (r["art"], r["etasje"], _naturlig(r["merke"] or r["navn"])))
        return {"rader": rader, "mangler": self._mangler(rader)}

    def _mangler(self, rader):
        """Mangelliste til arkitekten. Bare det som er sikkert feil eller mangler i fila."""
        ut = []
        per_merke = {}
        for r in rader:
            art = "Dør" if r["art"] == "dør" else "Vindu"
            hva = f'{art} {r["merke"]} ({r["etasje"]})' if r["merke"] else f'{art} uten merke – {r["type"] or r["navn"] or r["id"][:8]} ({r["etasje"]})'
            if not r["merke"]:
                ut.append({"id": r["id"], "del": hva, "felt": "Merke", "feil": "Merke (Tag) mangler"})
            elif not re.search(r"\d", r["merke"]) or r["merke"].rstrip().endswith("-"):
                ut.append({"id": r["id"], "del": hva, "felt": "Merke", "feil": f'Merket «{r["merke"]}» har ikke nummer'})
            if not r["bredde"] or not r["hoyde"]:
                ut.append({"id": r["id"], "del": hva, "felt": "Størrelse", "feil": "Bredde eller høyde mangler"})
            if r["art"] == "dør" and (not r["slag"] or r["slag"] in ("NOTDEFINED", "USERDEFINED")):
                ut.append({"id": r["id"], "del": hva, "felt": "Slagretning", "feil": "Slagretning er ikke oppgitt"})
            if r["utvendig"] is None:
                ut.append({"id": r["id"], "del": hva, "felt": "Utvendig", "feil": "Det står ikke om delen er utvendig eller innvendig"})
            elif r["utvendig"] and r["uverdi"] in (None, 0):
                ut.append({"id": r["id"], "del": hva, "felt": "U-verdi", "feil": "Utvendig del uten U-verdi"})
            if r["merke"]:
                per_merke.setdefault((r["art"], r["merke"]), []).append(r)
        for (art, merke), liste in per_merke.items():
            storrelser = {(round((x["bredde"] or 0) * 1000), round((x["hoyde"] or 0) * 1000)) for x in liste}
            if len(storrelser) > 1:
                for x in liste:
                    ut.append({"id": x["id"], "del": f'{"Dør" if art == "dør" else "Vindu"} {merke} ({x["etasje"]})', "felt": "Merke",
                               "feil": f'Samme merke {merke} brukes på ulike størrelser: ' + ", ".join(f"{b}×{h}" for b, h in sorted(storrelser))})
        return ut

    def sett_felt(self, gid, felt, verdi):
        """Endrer en verdi rett fra skjemaet: merke, navn, brannklasse, lydklasse, U-verdi, utvendig."""
        def fn():
            el = self.f.by_guid(gid)
            if felt == "merke":
                el.Tag = verdi or None
            elif felt == "navn":
                el.Name = verdi or None
            else:
                nokkel = {"brann": "FireRating", "lyd": "AcousticRating", "uverdi": "ThermalTransmittance", "utvendig": "IsExternal",
                          "universell": "HandicapAccessible"}[felt]
                ps_navn = f"Pset_{el.is_a()[3:]}Common"
                # på selve delen (ikke typen), så bare denne delen endres
                d = uel.get_pset(el, ps_navn, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=el, name=ps_navn)
                if nokkel == "ThermalTransmittance":
                    verdi_ = float(str(verdi).replace(",", ".")) if verdi not in ("", None) else None
                elif nokkel in ("IsExternal", "HandicapAccessible"):
                    verdi_ = None if verdi in ("", None) else bool(verdi)
                else:
                    verdi_ = verdi or None
                API("pset.edit_pset", self.f, pset=ps, properties={nokkel: verdi_})
            return {"id": gid}, set()
        return self.kjor(fn)[0]

    # ---------------------------------------------------------------- romskjema
    def romliste(self):
        rader = []
        for el in self.alle("IfcSpace"):
            if self.skjult_alternativ(el):
                continue
            mengde, kilde = self.mengde(el)
            beh = el.Decomposes[0].RelatingObject if getattr(el, "Decomposes", None) else self._beholder(el)
            rader.append({"id": el.GlobalId, "nummer": el.Name or "", "navn": getattr(el, "LongName", None) or "", "etasje": beh.Name if beh else "",
                          "areal": mengde.get("arealNetto"), "omkrets": mengde.get("omkrets"), "hoyde": mengde.get("hoyde"),
                          "volum": mengde.get("volum"), "kilde": kilde.get("arealNetto", "")})
        rader.sort(key=lambda r: (r["etasje"], _naturlig(r["nummer"])))
        return {"rader": rader}

    # ---------------------------------------------------------------- til IFC (kalkylen)
    QTO = {
        "IfcWall": ("Qto_WallBaseQuantities", {"lengde": "Length", "hoyde": "Height", "tykkelse": "Width", "arealBrutto": "GrossSideArea",
                                               "arealNetto": "NetSideArea", "volum": "NetVolume"}),
        "IfcSlab": ("Qto_SlabBaseQuantities", {"tykkelse": "Width", "arealBrutto": "GrossArea", "arealNetto": "NetArea", "volum": "NetVolume"}),
        "IfcRoof": ("Qto_RoofBaseQuantities", {"arealBrutto": "GrossArea", "arealNetto": "NetArea"}),
        "IfcColumn": ("Qto_ColumnBaseQuantities", {"lengde": "Length", "volum": "NetVolume"}),
        "IfcBeam": ("Qto_BeamBaseQuantities", {"lengde": "Length", "volum": "NetVolume"}),
        "IfcDoor": ("Qto_DoorBaseQuantities", {"bredde": "Width", "hoyde": "Height", "arealNetto": "Area"}),
        "IfcWindow": ("Qto_WindowBaseQuantities", {"bredde": "Width", "hoyde": "Height", "arealNetto": "Area"}),
        "IfcRailing": ("Qto_RailingBaseQuantities", {"lengde": "Length"}),
        "IfcFooting": ("Qto_FootingBaseQuantities", {"lengde": "Length", "volum": "NetVolume"}),
        "IfcMember": ("Qto_MemberBaseQuantities", {"lengde": "Length", "volum": "NetVolume"}),
        "IfcPipeSegment": ("Qto_PipeSegmentBaseQuantities", {"lengde": "Length"}),
        "IfcCovering": ("Qto_CoveringBaseQuantities", {"arealNetto": "NetArea", "arealBrutto": "GrossArea"}),
    }

    def skriv_mengder(self, med_ns=False):
        """Skriver våre beregnede mengder inn i IFC-fila som standard Qto-sett, så kalkylen i MTN-reg kan lese dem.
        Verdier som allerede står i fila røres ikke. NS 3451-forslag skrives bare når med_ns er valgt."""
        ls, as_, vs = self._enheter()

        def fn():
            n_q, n_ns = 0, 0
            ns_sys = None
            for el in self.f.by_type("IfcElement"):
                klasse = next((k for k in self.QTO if el.is_a(k)), None)
                if klasse:
                    navn, felt = self.QTO[klasse]
                    mengde, kilde = self.mengde(el)
                    nye = {}
                    for vaar, ifc in felt.items():
                        if vaar in mengde and kilde.get(vaar) == "beregnet":
                            v = mengde[vaar]
                            nye[ifc] = v / (as_ if "Area" in ifc else vs if "Volume" in ifc else ls)
                    if nye:
                        d = uel.get_pset(el, navn, qtos_only=True)
                        q = self.f.by_id(d["id"]) if d else API("pset.add_qto", self.f, product=el, name=navn)
                        API("pset.edit_qto", self.f, qto=q, properties=nye)
                        n_q += 1
                if med_ns:
                    kode, ns_navn, ns_kilde = self.ns3451(el)
                    if kode and ns_kilde == "foreslått":
                        if ns_sys is None:
                            ns_sys = next((c for c in self.f.by_type("IfcClassification") if "3451" in (c.Name or "")), None) \
                                or API("classification.add_classification", self.f, classification="NS 3451")
                            if not ns_sys.Name:
                                ns_sys.Name = "NS 3451"
                        API("classification.add_reference", self.f, products=[el], identification=kode, name=ns_navn, classification=ns_sys)
                        n_ns += 1
            return {"mengder": n_q, "ns3451": n_ns}, set()
        return self.kjor(fn)[0]

    # ---------------------------------------------------------------- Excel
    @staticmethod
    def excel(sti, ark):
        """ark: [{navn, kolonner: [..], rader: [[..]], tall: [kolonneindekser med tall]}]"""
        from egen_xlsx import skriv_xlsx
        return skriv_xlsx(sti, ark)

    # ---------------------------------------------------------------- planleggeren (MS Project XML)
    def plan_xml(self, sti, rekkefolge="etasjevis", start=None):
        """Aktiviteter per etasje og bygningsdel (NS 3451, to siffer), med mengde i navnet og delenes GlobalId i notatet.
        Varigheten settes til 1 dag: den skal settes i planleggeren eller komme fra kalkylen, ikke gjettes her."""
        rader = self.mengder()["rader"]
        grupper = {}
        for r in rader:
            g = (r["ns3451"] or "")[:2]
            if g not in GRUPPE_REKKEFOLGE:
                continue
            grupper.setdefault((r["etasje"], g), []).append(r)
        etasjer = [e["navn"] for e in self.etasjer()]
        start = start or datetime.date.today().isoformat()
        uid = 0
        oppgaver = []

        def oppgave(navn, niva, summary, forgjenger=None, notat=""):
            nonlocal uid
            uid += 1
            oppgaver.append((uid, navn, niva, summary, forgjenger, notat))
            return uid

        forrige = None
        for et in etasjer:
            gr = [g for g in GRUPPE_REKKEFOLGE if (et, g) in grupper]
            if not gr:
                continue
            oppgave(et or "Uten etasje", 1, True)
            for g in gr:
                deler = grupper[(et, g)]
                areal = sum(d["mengde"].get("arealNetto", 0) for d in deler)
                lengde = sum(d["mengde"].get("lengde", 0) for d in deler)
                tekst = f"{areal:.1f} m²" if areal else (f"{lengde:.1f} m" if lengde else f"{len(deler)} stk")
                navn = f"{NS3451_NAVN.get(g, g)} – {et} ({tekst.replace('.', ',')})"
                fg = forrige if rekkefolge == "etasjevis" else None
                forrige = oppgave(navn, 2, False, fg, "ViddeArch: " + " ".join(d["id"] for d in deler))
        x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<Project xmlns="http://schemas.microsoft.com/project">',
             f"<Name>{escape(self.status()['navn'] or 'ViddeArch')}</Name>", f"<StartDate>{start}T08:00:00</StartDate>",
             "<MinutesPerDay>480</MinutesPerDay><MinutesPerWeek>2400</MinutesPerWeek><DaysPerMonth>20</DaysPerMonth>", "<Tasks>"]
        for i, (u, navn, niva, summary, fg, notat) in enumerate(oppgaver, 1):
            x.append(f"<Task><UID>{u}</UID><ID>{i}</ID><Name>{escape(navn)}</Name><OutlineLevel>{niva}</OutlineLevel>"
                     f"<Summary>{1 if summary else 0}</Summary><Start>{start}T08:00:00</Start>"
                     + ("" if summary else "<Duration>PT8H0M0S</Duration><DurationFormat>7</DurationFormat>")
                     + (f"<PredecessorLink><PredecessorUID>{fg}</PredecessorUID><Type>1</Type></PredecessorLink>" if fg else "")
                     + (f"<Notes>{escape(notat)}</Notes>" if notat else "") + "</Task>")
        x += ["</Tasks>", "</Project>"]
        with open(sti, "w", encoding="utf-8") as fh:
            fh.write("\n".join(x))
        return {"sti": sti, "aktiviteter": sum(1 for o in oppgaver if not o[3])}


def _naturlig(s):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", s or "")]
