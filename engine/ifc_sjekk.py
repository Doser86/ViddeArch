# ViddeArch – IFC-sjekk for modeller fra andre programmer: finner feil og mangler og deler dem i det ViddeArch kan
# fikse automatisk (med forslag og avkrysning) og det som må fikses manuelt (med delene som er berørt).
# Bare egen kode (IfcOpenShell brukes som i resten av programmet).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import re

import numpy as np
import ifcopenshell
import ifcopenshell.guid
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

GUID_RE = re.compile(r"^[0-9A-Za-z_$]{22}$")
PROXY_ORD = (("IfcWall", ("wall", "vegg", "wand", "ściana")), ("IfcSlab", ("slab", "floor", "dekke", "gulv", "decke", "strop")),
             ("IfcRoof", ("roof", "tak", "dach", "dach")), ("IfcColumn", ("column", "søyle", "stütze", "słup")),
             ("IfcBeam", ("beam", "bjelke", "träger", "belka")), ("IfcDoor", ("door", "dør", "tür", "drzwi")),
             ("IfcWindow", ("window", "vindu", "fenster", "okno")))


def _elementer(f):
    return [e for e in f.by_type("IfcElement") if not (e.is_a("IfcOpeningElement") or e.is_a("IfcVirtualElement") or e.is_a("IfcFeatureElement"))]


class IfcSjekk:
    def ifc_sjekk(self):
        """Funn i den åpne modellen: {"auto": [...], "manuelt": [...]}; hvert funn har id, tekst, forslag og delene."""
        f = self.f
        auto, man = [], []

        def legg(liste, id_, tekst, forslag, ids):
            ids = [i for i in ids if i]
            if ids:
                liste.append({"id": id_, "tekst": tekst.format(n=len(ids)), "forslag": forslag, "antall": len(ids), "ids": ids[:2000]})

        # GUID: doble og ugyldige
        sett, dobbel, ugyldig = {}, [], []
        for e in f.by_type("IfcRoot"):
            g = e.GlobalId
            if not g or not GUID_RE.match(g):
                ugyldig.append(e)
            elif g in sett:
                dobbel.append(e)
            else:
                sett[g] = e
        legg(auto, "guid", "{n} deler har en GUID som er brukt før eller er ugyldig", "Gi dem nye, unike GUID-er", [e.GlobalId or str(e.id()) for e in dobbel + ugyldig])
        el = _elementer(f)
        # etasje
        uten = [e for e in el if not uel.get_container(e) and not getattr(e, "Decomposes", None)
                and not ((e.is_a("IfcDoor") or e.is_a("IfcWindow")) and getattr(e, "FillsVoids", None))]
        legg(auto, "etasje", "{n} deler hører ikke til noen etasje", "Legg dem i etasjen de står i, etter høyden", [e.GlobalId for e in uten])
        # navn
        legg(auto, "navn", "{n} deler mangler navn", "Gi dem navn etter typen eller klassen", [e.GlobalId for e in el if not (e.Name or "").strip()])
        # ugyldig PredefinedType
        feil_pt = []
        for e in el:
            try:
                pt = getattr(e, "PredefinedType", None)
            except Exception:
                continue
            if pt == "USERDEFINED" and not (getattr(e, "ObjectType", None) or "").strip():
                feil_pt.append(e.GlobalId)
        legg(auto, "predef", "{n} deler har typen USERDEFINED uten beskrivelse (ObjectType)", "Sett ObjectType fra navnet eller typen", feil_pt)
        # tomme relasjoner
        tomme = []
        for r in f.by_type("IfcRelationship"):
            for att in ("RelatedObjects", "RelatedElements", "RelatedDefinitions"):
                try:
                    v = getattr(r, att, None)
                except Exception:
                    v = None
                if v is not None and len(v) == 0:
                    tomme.append(r.GlobalId)
        legg(auto, "relasjoner", "{n} relasjoner er tomme (peker ikke på noe)", "Fjern dem", tomme)
        # åpninger uten vegg
        los = [o.GlobalId for o in f.by_type("IfcOpeningElement") if not getattr(o, "VoidsElements", None)]
        legg(auto, "aapninger", "{n} åpninger hører ikke til noen vegg eller dekke", "Fjern dem", los)
        # doble deler (samme klasse, navn og plassering, samme form)
        sett2, doble = {}, []
        for e in el:
            if not getattr(e, "Representation", None):
                continue
            try:
                m = np.round(np.array(upl.get_local_placement(e.ObjectPlacement))[:3, :].ravel(), 4)
                k = (e.is_a(), e.Name, tuple(m), e.Representation.Representations[0].id() if e.Representation.Representations else 0)
            except Exception:
                continue
            k2 = k[:3]
            if k2 in sett2 and sett2[k2] == k[3]:
                doble.append(e.GlobalId)
            else:
                sett2.setdefault(k2, k[3])
        legg(auto, "doble", "{n} deler ligger dobbelt (samme klasse, navn, plassering og form)", "Fjern kopiene", doble)
        # proxy som tydelig er noe annet
        prox = []
        for e in f.by_type("IfcBuildingElementProxy"):
            n = f"{e.Name or ''} {getattr(e, 'ObjectType', '') or ''}".lower()
            ty = uel.get_type(e)
            n += f" {(ty.Name or '').lower()}" if ty else ""
            for kl, ord_ in PROXY_ORD:
                if any(re.search(rf"\b{o}", n) for o in ord_):
                    prox.append((e.GlobalId, kl))
                    break
        if prox:
            auto.append({"id": "proxy", "tekst": f"{len(prox)} deler er «proxy», men navnet sier hva de er (vegg, dekke, tak …)",
                         "forslag": "Gjør dem om til riktig IFC-klasse", "antall": len(prox), "ids": [g for g, _k in prox][:2000],
                         "detaljer": {g: k for g, k in prox[:2000]}})
        # mengder
        try:
            uten_q = [e.GlobalId for e in el if (e.is_a("IfcWall") or e.is_a("IfcSlab") or e.is_a("IfcDoor") or e.is_a("IfcWindow"))
                      and not any(p.startswith("Qto_") for p in (uel.get_psets(e, qtos_only=True) or {}))]
        except Exception:
            uten_q = []
        legg(auto, "mengder", "{n} vegger, dekker, dører og vinduer mangler mengder (Qto) i IFC", "Regn ut og skriv mengdene", uten_q)
        # merker
        legg(auto, "merker", "{n} dører og vinduer mangler merke (Tag)", "Gi dem merker (D101, V101 …) etasje for etasje",
             [e.GlobalId for e in f.by_type("IfcDoor") + f.by_type("IfcWindow") if not (getattr(e, "Tag", None) or "").strip()])
        # skjema
        if f.schema == "IFC2X3":
            man.append({"id": "skjema", "tekst": "Modellen er IFC2X3 (eldre skjema)", "forslag": "Bruk Fil → «Åpne IFC fra annet program og konverter …» for å få ren IFC4",
                        "antall": 1, "ids": []})
        # ---- manuelle ----
        # en samling (f.eks. stenderverk) har formen og materialet i delene sine, ikke selv
        samling = {e.GlobalId for e in el if (e.is_a("IfcElementAssembly") or not getattr(e, "Representation", None)) and uel.get_parts(e)}
        legg(man, "form", "{n} deler har ingen form (geometri)", "Tegn dem på nytt eller slett dem", [e.GlobalId for e in el if not getattr(e, "Representation", None) and e.GlobalId not in samling])
        uten_mat = []
        for e in el:
            if e.is_a("IfcFurnishingElement") or e.is_a("IfcDistributionElement") or e.GlobalId in samling:
                continue
            try:
                if uel.get_material(e, should_inherit=True) is None:
                    uten_mat.append(e.GlobalId)
            except Exception:
                pass
        legg(man, "materiale", "{n} bygningsdeler mangler materiale", "Velg type eller materiale for dem (påvirker mengder, U-verdi og kalkyle)", uten_mat)
        langt = []
        for e in el:
            try:
                p = np.array(upl.get_local_placement(e.ObjectPlacement))[:3, 3] * self.skala
                if float(np.abs(p[:2]).max()) > 10000:
                    langt.append(e.GlobalId)
            except Exception:
                pass
        legg(man, "koordinater", "{n} deler ligger mer enn 10 km fra origo", "Flytt modellen nær origo og sett georeferanse (IfcMapConversion) i stedet", langt)
        if not f.by_type("IfcUnitAssignment"):
            man.append({"id": "enheter", "tekst": "Modellen har ingen enheter", "forslag": "Sjekk med den som laget fila hvilken enhet som er brukt", "antall": 1, "ids": []})
        try:
            import ifcopenshell.validate as iv
            lg = iv.json_logger()
            iv.validate(f, lg)
            n = len(lg.statements)
            if n:
                ids = []
                for s_ in lg.statements[:2000]:
                    try:
                        inst = s_.get("instance")
                        g = getattr(inst, "GlobalId", None)
                        if g:
                            ids.append(g)
                    except Exception:
                        pass
                man.append({"id": "validering", "tekst": f"{n} feil i IFC-valideringen (skjemaet)", "forslag": "Se feilene i Kontroll; mange forsvinner når modellen konverteres",
                            "antall": n, "ids": ids, "eksempler": [str(s_.get("message", ""))[:160] for s_ in lg.statements[:5]]})
        except Exception:
            pass
        return {"auto": auto, "manuelt": man}

    def ifc_fiks(self, valg):
        """Fikser de valgte funnene (id-ene fra ifc_sjekk). Gir hvor mange som ble rettet per funn."""
        funn = {x["id"]: x for x in self.ifc_sjekk()["auto"]}
        valg = [v for v in (valg or []) if v in funn]
        res = {}
        if "merker" in valg:
            try:
                n = 0
                for art in ("dor", "vindu"):
                    r = self.nummerer(art, None, True, 1, True)
                    n += int((r or {}).get("antall") or 0) if isinstance(r, dict) else 0
                res["merker"] = funn["merker"]["antall"]
            except Exception as ex:
                res["merker"] = str(ex)
        if "mengder" in valg:
            try:
                self.skriv_mengder(False)
                res["mengder"] = funn["mengder"]["antall"]
            except Exception as ex:
                res["mengder"] = str(ex)

        def fn():
            berort = set()
            f = self.f
            if "guid" in valg:
                sett, n = set(), 0
                for e in f.by_type("IfcRoot"):
                    g = e.GlobalId
                    if not g or not GUID_RE.match(g) or g in sett:
                        e.GlobalId = ifcopenshell.guid.new()
                        n += 1
                        berort.add(e.GlobalId)
                    sett.add(e.GlobalId)
                res["guid"] = n
            if "etasje" in valg:
                et = sorted(self.etasjer(), key=lambda x: x["kote"])
                n = 0
                for g in funn["etasje"]["ids"]:
                    try:
                        e = f.by_guid(g)
                        mf = self._mesh(e)
                        z = float(mf[0][:, 2].min()) if mf is not None else float(np.array(upl.get_local_placement(e.ObjectPlacement))[2, 3] * self.skala)
                        mal = et[0]["id"]
                        for s_ in et:
                            if z >= s_["kote"] - 0.05:
                                mal = s_["id"]
                        ifcopenshell.api.run("spatial.assign_container", f, relating_structure=self.etasje(mal), products=[e])
                        berort.add(g)
                        n += 1
                    except Exception:
                        continue
                res["etasje"] = n
            if "navn" in valg:
                n = 0
                for g in funn["navn"]["ids"]:
                    try:
                        e = f.by_guid(g)
                        ty = uel.get_type(e)
                        e.Name = (ty.Name if ty and ty.Name else None) or e.is_a()[3:]
                        n += 1
                    except Exception:
                        continue
                res["navn"] = n
            if "predef" in valg:
                n = 0
                for g in funn["predef"]["ids"]:
                    try:
                        e = f.by_guid(g)
                        ty = uel.get_type(e)
                        e.ObjectType = (e.Name or (ty.Name if ty else None) or e.is_a()[3:])[:255]
                        n += 1
                    except Exception:
                        continue
                res["predef"] = n
            if "relasjoner" in valg:
                n = 0
                for g in funn["relasjoner"]["ids"]:
                    try:
                        f.remove(f.by_guid(g))
                        n += 1
                    except Exception:
                        continue
                res["relasjoner"] = n
            if "aapninger" in valg:
                n = 0
                for g in funn["aapninger"]["ids"]:
                    try:
                        ifcopenshell.api.run("root.remove_product", f, product=f.by_guid(g))
                        n += 1
                    except Exception:
                        continue
                res["aapninger"] = n
            if "doble" in valg:
                n = 0
                for g in funn["doble"]["ids"]:
                    try:
                        ifcopenshell.api.run("root.remove_product", f, product=f.by_guid(g))
                        n += 1
                    except Exception:
                        continue
                res["doble"] = n
            if "proxy" in valg:
                n = 0
                for g, kl in (funn["proxy"].get("detaljer") or {}).items():
                    try:
                        e = f.by_guid(g)
                        ny = ifcopenshell.api.run("root.reassign_class", f, product=e, ifc_class=kl)
                        berort.add(ny.GlobalId)
                        n += 1
                    except Exception:
                        continue
                res["proxy"] = n
            return res, berort
        self.kjor(fn)
        return {"rettet": res}
