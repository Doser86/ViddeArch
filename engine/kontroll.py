# ViddeArch – steg 5: kontroll. Referansemodeller (andre fag), kollisjonskontroll, BCF inn og ut,
# IDS-kontroll (ifctester) og sammenligning av revisjoner (ifcdiff).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import base64
import datetime
import multiprocessing
import os
import re
import uuid

import numpy as np
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as uel
import ifcopenshell.util.unit as uunit

# Grupper for kollisjonskontrollen
KLASSEGRUPPER = {
    "bygg": ("IfcWall", "IfcSlab", "IfcRoof", "IfcColumn", "IfcBeam", "IfcMember", "IfcStair", "IfcStairFlight", "IfcRamp", "IfcRailing",
             "IfcCovering", "IfcCurtainWall", "IfcPlate", "IfcFooting", "IfcPile", "IfcBuildingElementProxy", "IfcDoor", "IfcWindow"),
    "baering": ("IfcColumn", "IfcBeam", "IfcMember", "IfcFooting", "IfcPile", "IfcSlab", "IfcWall"),
    "elektro": ("IfcOutlet", "IfcSwitchingDevice", "IfcLightFixture", "IfcAlarm", "IfcJunctionBox", "IfcElectricDistributionBoard",
                "IfcElectricDistributionPoint", "IfcCableSegment", "IfcCableCarrierSegment", "IfcCableFitting", "IfcCableCarrierFitting"),
    "vvs": ("IfcFlowSegment", "IfcFlowFitting", "IfcFlowTerminal", "IfcFlowController", "IfcFlowMovingDevice", "IfcEnergyConversionDevice",
            "IfcPipeSegment", "IfcPipeFitting", "IfcDuctSegment", "IfcDuctFitting", "IfcAirTerminal", "IfcSanitaryTerminal", "IfcValve",
            "IfcPump", "IfcFan", "IfcUnitaryEquipment", "IfcSpaceHeater", "IfcTank", "IfcDamper"),
    "inventar": ("IfcFurniture", "IfcFurnishingElement", "IfcSanitaryTerminal"),
}
UTELATT = ("IfcOpeningElement", "IfcSpace", "IfcAnnotation", "IfcSite", "IfcBuilding", "IfcBuildingStorey", "IfcVirtualElement", "IfcGrid")


class Kontroll:
    # ---------------------------------------------------------------- referansemodeller
    def _ref_init(self):
        if not hasattr(self, "ref"):
            self.ref = {}

    def referanser(self):
        self._ref_init()
        return [{"id": k, "navn": v["navn"], "sti": v["sti"], "antall": v["antall"]} for k, v in self.ref.items()]

    def legg_til_referanse(self, sti, send=None):
        """Åpner en annen modell (et annet fag) som referanse. Den kan ikke endres, men vises og tas med i kontrollen."""
        self._ref_init()
        f = ifcopenshell.open(sti)
        rid = uuid.uuid4().hex[:8]
        self.ref[rid] = {"navn": os.path.basename(sti), "sti": sti, "f": f, "antall": 0}
        # etasjene i referansen kobles til våre etter kote, så de vises i riktig plan
        vaare = [(e["id"], e["kote"]) for e in self.etasjer()]
        ls = uunit.calculate_unit_scale(f, "LENGTHUNIT")
        kart = {}
        for st in f.by_type("IfcBuildingStorey"):
            z = (st.Elevation or 0.0) * ls
            if vaare:
                kart[st.GlobalId] = min(vaare, key=lambda v: abs(v[1] - z))[0]
        self.ref[rid]["kart"] = kart
        antall = self._strom_ref(rid, send)
        self.ref[rid]["antall"] = antall
        return {"id": rid, "navn": self.ref[rid]["navn"], "antall": antall}

    def _strom_ref(self, rid, send):
        r = self.ref[rid]
        f = r["f"]
        s = self._innstillinger()
        it = ifcopenshell.geom.iterator(s, f, max(1, multiprocessing.cpu_count() - 1),
                                        exclude=[x for k in UTELATT for x in _alle(f, k)])
        biter, antall = [], 0
        if it.initialize():
            while True:
                sh = it.get()
                try:
                    el = f.by_id(sh.id)
                    biter.append(self._pakk_ref(sh, el, rid))
                except Exception:
                    pass
                antall += 1
                if send and len(biter) >= 200:
                    send({"event": "meshes", "data": {"elementer": biter}})
                    biter = []
                if not it.next():
                    break
        if send and biter:
            send({"event": "meshes", "data": {"elementer": biter}})
        return antall

    def _pakk_ref(self, sh, el, rid):
        g = sh.geometry
        v = np.asarray(g.verts, dtype=np.float32)
        fc = np.asarray(g.faces, dtype=np.uint32)
        mid = np.asarray(g.material_ids, dtype=np.int32)
        mats = []
        for m in g.materials:
            try:
                d = m.diffuse
                rgb = [float(d.r()), float(d.g()), float(d.b())]
            except Exception:
                rgb = [0.8, 0.8, 0.8]
            mats.append({"farge": [x if np.isfinite(x) else 0.8 for x in rgb], "gjennomsiktig": 0.0, "navn": m.name})
        beh = None
        for rel in getattr(el, "ContainedInStructure", []) or []:
            beh = rel.RelatingStructure
        etasje = self.ref[rid]["kart"].get(beh.GlobalId) if beh is not None else None
        b = lambda a, t: base64.b64encode(np.ascontiguousarray(a, dtype=t).tobytes()).decode("ascii")
        return {"id": f"ref:{rid}:{el.GlobalId}", "ref": rid, "klasse": el.is_a(), "navn": el.Name or "", "etasje": etasje,
                "v": b(v, np.float32), "f": b(fc, np.uint32), "m": b(mid, np.int32), "mat": mats}

    def fjern_referanse(self, rid):
        self._ref_init()
        self.ref.pop(rid, None)
        return {"id": rid}

    def _fil_og_el(self, gid):
        """GlobalId, eventuelt med prefiks ref:<id>:, til (fil, element)."""
        if gid.startswith("ref:"):
            _, rid, g = gid.split(":", 2)
            f = self.ref[rid]["f"]
            return f, f.by_guid(g)
        return self.f, self.f.by_guid(gid)

    # ---------------------------------------------------------------- kollisjonskontroll
    def _gruppe(self, f, navn):
        # designalternativer som ikke vises er ikke med (to alternativer ligger ofte på samme sted)
        skjult = (lambda e: f is self.f and self.skjult_alternativ(e)) if hasattr(self, "skjult_alternativ") else (lambda e: False)
        if navn == "alle":
            return [e for e in f.by_type("IfcElement") if not any(e.is_a(k) for k in UTELATT) and getattr(e, "Representation", None) and not skjult(e)]
        klasser = KLASSEGRUPPER.get(navn, ())
        ut = []
        for k in klasser:
            ut += [e for e in _alle(f, k) if getattr(e, "Representation", None) and not skjult(e)]
        return list({e.id(): e for e in ut}.values())

    def kollisjoner(self, a="bygg", b="alle", toleranse=0.01, modus="kryss", avstand=0.05):
        """Finner deler som går inn i hverandre (kryss) eller ligger for nær (klaring).
        a og b er grupper ('alle', 'bygg', 'elektro', 'vvs', 'inventar', 'baering') eller 'ref:<id>' for en referansemodell.
        Hopper over: en del mot seg selv, dør/vindu mot veggen den sitter i, og vegger som er koblet sammen i hjørner."""
        self._ref_init()
        tre = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
        s = ifcopenshell.geom.settings()

        def last(f, deler):
            if not deler:
                return
            it = ifcopenshell.geom.iterator(s, f, max(1, multiprocessing.cpu_count() - 1), include=deler)
            if it.initialize():
                while True:
                    tre.add_element(it.get())
                    if not it.next():
                        break

        def velg(navn):
            if navn.startswith("ref:"):
                rid = navn[4:]
                f = self.ref[rid]["f"]
                return [(f, e, rid) for e in self._gruppe(f, "alle")]
            return [(self.f, e, None) for e in self._gruppe(self.f, navn)]

        A, B = velg(a), velg(b)
        filer = {}
        for f, e, rid in A + B:
            filer.setdefault((id(f), rid), (f, {}))[1][e.id()] = e
        for (fid, rid), (f, deler) in filer.items():
            last(f, list(deler.values()))
        ea, eb = [e for _, e, _ in A], [e for _, e, _ in B]
        rid_av = {}
        for f, e, rid in A + B:
            rid_av[(e.file_pointer(), e.id())] = rid
        if modus == "klaring":
            res = tre.clash_clearance_many(ea, eb, clearance=float(avstand), check_all=False)
        else:
            res = tre.clash_intersection_many(ea, eb, tolerance=float(toleranse), check_all=False)
        ut, sett = [], set()

        def nokkel(e):
            rid = rid_av.get((e.file_pointer(), e.id()))
            return f"ref:{rid}:{e.GlobalId}" if rid else e.GlobalId

        for r in res:
            x, y = r.a, r.b
            if x.GlobalId == y.GlobalId:
                continue
            if self._hoerer_sammen(x, y):
                continue
            ka, kb = nokkel(x), nokkel(y)
            par = tuple(sorted((ka, kb)))
            if par in sett:
                continue
            sett.add(par)
            ut.append({"id": f"{par[0]}|{par[1]}", "a": ka, "b": kb, "aKlasse": x.is_a(), "bKlasse": y.is_a(), "aNavn": x.Name or "", "bNavn": y.Name or "",
                       "type": ifcopenshell.geom.tree.get_clash_type(r.clash_type), "dybde": float(r.distance),
                       "punkt": [float(v) for v in r.p1], "etasje": self._etasje_navn(x)})
        ut.sort(key=lambda c: -c["dybde"])
        return {"kollisjoner": ut, "antallA": len(ea), "antallB": len(eb)}

    def _etasje_navn(self, el):
        for rel in getattr(el, "ContainedInStructure", []) or []:
            return rel.RelatingStructure.Name or ""
        return ""

    def _hoerer_sammen(self, x, y):
        for a, b in ((x, y), (y, x)):
            # dør/vindu i hullet i veggen
            for r in getattr(a, "FillsVoids", []) or []:
                if r.RelatingOpeningElement.VoidsElements and r.RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement == b:
                    return True
            # vegger koblet i hjørner
            for r in list(getattr(a, "ConnectedTo", []) or []) + list(getattr(a, "ConnectedFrom", []) or []):
                if getattr(r, "RelatedElement", None) == b or getattr(r, "RelatingElement", None) == b:
                    return True
            # del i samme sammensetning (f.eks. trappeløp i trapp)
            for r in getattr(a, "Decomposes", []) or []:
                if r.RelatingObject == b:
                    return True
        return False

    # ---------------------------------------------------------------- BCF
    def bcf_ut(self, sti, saker, prosjekt=""):
        """saker: [{tittel, beskrivelse, status, type, ider, kamera:{pos,dir,up,fov}?, punkt?, bilde (png base64)?}]"""
        from bcf.v2.bcfxml import BcfXml
        from bcf.v2.visinfo import VisualizationInfoHandler, build_components, build_camera_from_vectors
        import bcf.v2.model as mdl
        bx = BcfXml.create_new(prosjekt or self.status()["navn"] or "ViddeArch")
        for s in saker:
            topic = bx.add_topic(s["tittel"][:200], s.get("beskrivelse") or "", s.get("forfatter") or "ViddeArch", s.get("type") or "Issue", s.get("status") or "Open")
            ider = [i.split(":", 2)[2] if i.startswith("ref:") else i for i in (s.get("ider") or [])]
            k = s.get("kamera")
            if k:
                kam = build_camera_from_vectors(k["pos"], k["dir"], k["up"])
                kam.field_of_view = float(k.get("fov") or 60)
            else:
                from bcf.v2.visinfo import camera_vectors_from_target_position
                kam = build_camera_from_vectors(*camera_vectors_from_target_position(np.array(s.get("punkt") or [0, 0, 0], float)))
            vi = mdl.VisualizationInfo(guid=str(uuid.uuid4()), components=build_components(*ider), perspective_camera=kam)
            h = VisualizationInfoHandler(visualization_info=vi, xml_handler=topic._xml_handler)
            bilde = s.get("bilde")
            if bilde:
                h.snapshot = base64.b64decode(bilde.split(",", 1)[-1])
            topic.add_visinfo_handler(h, "snapshot.png" if bilde else None)
            if bilde:
                topic.markup.viewpoints[-1].snapshot = "snapshot.png"
        bx.save(sti)
        return {"sti": sti, "antall": len(saker)}

    def bcf_inn(self, sti):
        from bcf.v2.bcfxml import BcfXml
        bx = BcfXml.load(sti)
        ut = []
        for gid, t in (bx.topics or {}).items():
            tp = t.topic
            kommentarer = [{"tekst": c.comment or "", "forfatter": c.author or "", "dato": str(c.date or "")} for c in (t.comments or [])]
            vp = []
            for navn, h in (t.viewpoints or {}).items():
                vi = h.visualization_info
                kam = None
                pc = getattr(vi, "perspective_camera", None)
                if pc is not None:
                    kam = {"pos": [pc.camera_view_point.x, pc.camera_view_point.y, pc.camera_view_point.z],
                           "dir": [pc.camera_direction.x, pc.camera_direction.y, pc.camera_direction.z],
                           "up": [pc.camera_up_vector.x, pc.camera_up_vector.y, pc.camera_up_vector.z], "fov": float(pc.field_of_view or 60)}
                bilde = getattr(h, "snapshot", None)
                vp.append({"kamera": kam, "ider": list(h.get_selected_guids() or []),
                           "bilde": "data:image/png;base64," + base64.b64encode(bilde).decode() if isinstance(bilde, (bytes, bytearray)) else None})
            ut.append({"guid": gid, "tittel": tp.title or "", "beskrivelse": tp.description or "", "status": tp.topic_status or "",
                       "type": tp.topic_type or "", "forfatter": tp.creation_author or "", "dato": str(tp.creation_date or ""),
                       "kommentarer": kommentarer, "visninger": vp})
        ut.sort(key=lambda x: x["dato"])
        return {"saker": ut, "prosjekt": getattr(getattr(bx, "project", None), "name", "") or ""}

    # ---------------------------------------------------------------- IDS
    def ids_kontroll(self, sti):
        from ifctester import ids, reporter
        spek = ids.open(sti)
        spek.validate(self.f)
        rapport = reporter.Json(spek).report()
        ut = []
        for s in rapport.get("specifications", []):
            krav = []
            feil_ider = set()
            for r in s.get("requirements", []):
                feilede = [{"id": e.get("global_id"), "navn": e.get("name") or "", "klasse": e.get("class") or "", "grunn": e.get("reason") or ""}
                           for e in r.get("failed_entities", []) if e.get("global_id")]
                feil_ider |= {e["id"] for e in feilede}
                krav.append({"tekst": r.get("description") or r.get("label") or "", "ok": bool(r.get("status")), "feil": feilede})
            ut.append({"navn": s.get("name") or "", "beskrivelse": s.get("description") or "", "ok": bool(s.get("status")),
                       "gjelder": s.get("total_applicable", 0), "bestatt": s.get("total_applicable_pass", 0),
                       "feilet": s.get("total_applicable_fail", 0), "krav": krav, "feilIder": sorted(feil_ider)})
        return {"tittel": rapport.get("title") or os.path.basename(sti), "spesifikasjoner": ut}

    def ids_html(self, ids_sti, html_sti):
        from ifctester import ids, reporter
        spek = ids.open(ids_sti)
        spek.validate(self.f)
        r = reporter.Html(spek)
        r.report()
        r.to_file(html_sti)
        return {"sti": html_sti}

    # ---------------------------------------------------------------- revisjoner
    def sammenlign(self, gammel_sti):
        """Sammenligner modellen som er åpen (ny) med en tidligere revisjon (gammel)."""
        from ifcdiff import IfcDiff
        gammel = ifcopenshell.open(gammel_sti)
        d = IfcDiff(gammel, self.f, relationships=["geometry", "attributes", "type", "property", "container", "classification"])
        d.diff()
        hva = {"geometry_changed": "form", "attributes_changed": "egenskaper (attributter)", "type_changed": "type",
               "properties_changed": "egenskaper", "container_changed": "etasje", "classification_changed": "klassifisering"}
        endret = []
        for gid, ch in d.change_register.items():
            try:
                el = self.f.by_guid(gid)
            except Exception:
                continue
            endret.append({"id": gid, "klasse": el.is_a(), "navn": el.Name or "", "etasje": self._etasje_navn(el),
                           "hva": [hva.get(k, k) for k, v in ch.items() if v]})
        lagt = []
        for gid in d.added_elements:
            el = self.f.by_guid(gid)
            lagt.append({"id": gid, "klasse": el.is_a(), "navn": el.Name or "", "etasje": self._etasje_navn(el)})
        slettet = []
        for gid in d.deleted_elements:
            el = gammel.by_guid(gid)
            slettet.append({"id": gid, "klasse": el.is_a(), "navn": el.Name or "", "etasje": self._etasje_navn(el)})
        return {"gammel": os.path.basename(gammel_sti), "lagtTil": lagt, "slettet": slettet, "endret": endret}


def _alle(f, klasse):
    try:
        return f.by_type(klasse)
    except Exception:
        return []
