# ViddeArch – IFC-kvalitet: en sjekkliste i faste steg som leder arkitekten fram til en IFC-modell som kan brukes av
# alle fag (rådgivere, entreprenør, kalkyle, FDV). Hvert punkt sier hva som mangler, hvorfor det betyr noe, hvilke deler
# det gjelder og om det kan rettes automatisk. Egne regler, ingen AI, ingen sitater fra standarder.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import ifcopenshell.util.element as uel

BYGNINGSDELER = ("IfcWall", "IfcSlab", "IfcRoof", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow", "IfcStair", "IfcRailing",
                 "IfcCovering", "IfcCurtainWall", "IfcFooting", "IfcMember", "IfcPlate", "IfcRamp")
STEG = [("grunnlag", "Grunnlag"), ("struktur", "Struktur og etasjer"), ("typer", "Typer og materialer"),
        ("klassifisering", "Klassifisering"), ("egenskaper", "Egenskaper"), ("rom", "Rom og arealer"), ("geometri", "Geometri og IFC-fil")]


class Modellkvalitet:
    def _deler(self):
        ut = []
        for k in BYGNINGSDELER:
            # deler som inngår i en samling (stendere i stenderverk o.l.) regnes med samlingen og telles ikke for seg
            ut += [e for e in self.f.by_type(k) if getattr(e, "Representation", None) and not e.is_a("IfcOpeningElement") and uel.get_aggregate(e) is None]
        return ut

    def _ytterkant_vegger(self):
        """Vegger som ligger på ytterkanten av etasjens fotavtrykk (samme regel som arealberegningen bruker)."""
        from shapely.ops import unary_union
        from shapely.geometry import Polygon
        ute = set()
        for s in self.etasjer():
            vegger = [w for w in uel.get_decomposition(self.etasje(s["id"])) if w.is_a("IfcWall") and getattr(w, "Representation", None)]
            fot = []
            for w in vegger:
                try:
                    fot.append((w, self._fotavtrykk_av(w)))
                except Exception:
                    pass
            if not fot:
                continue
            alle = unary_union([p for _, p in fot]).buffer(0.02).buffer(-0.02)
            deler = getattr(alle, "geoms", [alle])
            ytre = unary_union([Polygon(g.exterior) for g in deler if hasattr(g, "exterior")])
            rand = getattr(ytre, "boundary", None)
            for w, p in fot:
                if rand is not None and p.distance(rand) < 0.03:
                    ute.add(w.GlobalId)
        return ute

    def ifc_kvalitet(self):
        """Sjekklisten: {"steg": [{id, navn, punkter: [...], ok, totalt}], "prosent", "klar"}."""
        punkter = []

        def p(steg, id_, ok, tekst, hvorfor, ids=None, fiks=None, knapp=None, vekt=1):
            ids = [i for i in (ids or []) if i]
            punkter.append({"steg": steg, "id": id_, "ok": bool(ok), "tekst": tekst, "hvorfor": hvorfor, "ids": ids[:500],
                            "antall": len(ids), "fiks": None if ok else fiks, "knapp": None if ok else knapp, "vekt": vekt})

        f = self.f
        deler = self._deler()
        # 1 grunnlag
        prosj = f.by_type("IfcProject")[0]
        p("grunnlag", "prosjektnavn", bool(prosj.Name and prosj.Name not in ("Nytt prosjekt", "Prosjekt")), "Prosjektet har et eget navn",
          "Navnet følger IFC-fila inn i alle andres programmer og gjør det lett å se hvilket prosjekt modellen hører til.", fiks="dialog:prosjektinfo", knapp="Fyll ut")
        try:
            pi = self.prosjektinfo()
            p("grunnlag", "adresse", bool(pi.get("adresse") and pi.get("gnrbnr")), "Adresse og gnr./bnr. er fylt ut",
              "Tomt og bygg i IFC-fila får adressen, og den brukes i tittelfelt og byggesøknad.", fiks="dialog:prosjektinfo", knapp="Fyll ut")
        except Exception:
            pass
        try:
            geo = self.georeferanse()
            p("grunnlag", "georef", bool(geo and geo.get("satt")), "Modellen er georeferert (koordinatsystem og nullpunkt)",
              "Da havner modellen på riktig sted når den slås sammen med andre fag, kartdata og terreng.", fiks="dialog:georef", knapp="Sett koordinatsystem")
        except Exception:
            pass
        bygg = f.by_type("IfcBuilding")
        p("grunnlag", "byggnavn", bool(bygg and bygg[0].Name and bygg[0].Name not in ("Bygg", "Bygning")), "Bygget har et navn",
          "Når flere bygg samles i én modell, skiller navnet dem fra hverandre.", fiks="dialog:prosjektinfo", knapp="Fyll ut", vekt=0.5)
        # 2 struktur og etasjer
        et = self.etasjer()
        koter = [e["kote"] for e in et]
        p("struktur", "etasjer", len(et) > 0 and koter == sorted(koter), "Etasjene har høyde i stigende rekkefølge",
          "Andre fag filtrerer på etasje. Feil rekkefølge eller høyde gjør at deler havner i feil etasje hos dem.", fiks="dialog:etasjer", knapp="Etasjeoppsett")
        like = [e["id"] for i, e in enumerate(et) if any(e["navn"] == x["navn"] for x in et[:i])]
        p("struktur", "etasjenavn", not like, "Etasjene har ulike navn", "To etasjer med samme navn blir slått sammen eller forvekslet i andres programmer.", like, fiks="dialog:etasjer", knapp="Etasjeoppsett")
        uten = [d.GlobalId for d in deler if not uel.get_container(d) and not uel.get_aggregate(d)]
        p("struktur", "etasjetilhorighet", not uten, "Alle deler tilhører en etasje", "Deler uten etasje forsvinner i etasjefiltre og mengdelister.", uten, fiks="ifc:etasje", knapp="Rett automatisk")
        proxy = [e.GlobalId for e in f.by_type("IfcBuildingElementProxy")]
        p("struktur", "proxy", not proxy, "Ingen deler er lagret som «ukjent del»", "En ukjent del (proxy) kan ikke brukes av andre fag til mengder eller kontroll. Gi dem riktig klasse.", proxy, fiks="velg", knapp="Vis delene")
        # 3 typer og materialer
        uten_type = [d.GlobalId for d in deler if uel.get_type(d) is None and not d.is_a("IfcRailing")]
        p("typer", "typer", not uten_type, "Delene har en type", "Typer gjør at like deler får like egenskaper, og at andre kan telle og bytte dem samlet.", uten_type, fiks="velg", knapp="Vis delene")
        uten_mat = [d.GlobalId for d in deler if not uel.get_material(d) and not d.is_a("IfcDoor") and not d.is_a("IfcWindow")]
        p("typer", "materialer", not uten_mat, "Delene har materiale", "Materialet brukes til mengder, kalkyle, energi og miljøberegning.", uten_mat, fiks="velg", knapp="Vis delene")
        # 4 klassifisering
        try:
            uten_ns = [d.GlobalId for d in deler if self.ns3451(d)[2] != "IFC"]
            p("klassifisering", "ns3451", not uten_ns, "Delene har NS 3451-bygningsdel i IFC", "Kalkyle, prosjektøkonomi og FDV grupperer på bygningsdel.", uten_ns,
              fiks="kjor:skrivMengder", knapp="Skriv NS 3451 og mengder")
        except Exception:
            pass
        # 5 egenskaper
        vegger = [d for d in deler if d.is_a("IfcWall")]
        uten_ute = [w.GlobalId for w in vegger if self._felles(w, "IsExternal") is None]
        p("egenskaper", "isexternal", not uten_ute, "Veggene er merket som utvendig eller innvendig", "Energi, brann og andre fag skiller på utvendige og innvendige vegger.", uten_ute,
          fiks="kjor:ifcKvalitetFiks", knapp="Rett automatisk")
        baer = [d.GlobalId for d in deler if d.is_a() in ("IfcWall", "IfcSlab", "IfcColumn", "IfcBeam") and self._felles(d, "LoadBearing") is None]
        p("egenskaper", "loadbearing", not baer, "Vegger, dekker, søyler og bjelker er merket bærende eller ikke-bærende",
          "Konstruktøren bruker merket til å finne de bærende delene. Søyler og bjelker merkes bærende automatisk, de andre må du ta stilling til.", baer,
          fiks="kjor:ifcKvalitetFiks", knapp="Rett det som kan rettes")
        aapn = [d.GlobalId for d in deler if d.is_a() in ("IfcDoor", "IfcWindow") and not (d.OverallWidth and d.OverallHeight)]
        p("egenskaper", "aapningsmaal", not aapn, "Dører og vinduer har bredde og høyde", "Mål brukes i dør- og vinduslister og til bestilling.", aapn, fiks="velg", knapp="Vis delene")
        if self.f.by_type("IfcZone") and any((uel.get_pset(z, "ViddeArch_Brann") or {}) for z in self.f.by_type("IfcZone")):
            try:
                feil = [x["id"] for x in self.brannkontroll()["funn"] if not x["ok"]]
                p("egenskaper", "brann", not feil, "Brannskiller har brannklasse", "Brannrådgiveren og entreprenøren leser brannklassen rett fra modellen.", feil, fiks="liste:brann", knapp="Åpne Brann-lista")
            except Exception:
                pass
        # 6 rom og arealer
        rom = list(f.by_type("IfcSpace"))
        p("rom", "rom", bool(rom), "Modellen har rom", "Rom gir arealer, romskjema, FDV og grunnlag for tekniske fag.", fiks="verktoy:rom", knapp="Tegn rom")
        if rom:
            uten_nr = [r.GlobalId for r in rom if not r.Name]
            p("rom", "romnummer", not uten_nr, "Rommene har nummer", "Romnummeret er nøkkelen som alle fag bruker om rommet.", uten_nr, fiks="velg", knapp="Vis rommene")
            uten_navn = [r.GlobalId for r in rom if not r.LongName]
            p("rom", "romnavn", not uten_navn, "Rommene har navn", "Navnet gjør romskjemaer og tegninger lesbare for alle.", uten_navn, fiks="velg", knapp="Vis rommene")
            uten_kat = [r.GlobalId for r in rom if not (uel.get_pset(r, "ViddeArch_Rom") or {}).get("Kategori")]
            p("rom", "romkategori", not uten_kat, "Rommene har kategori", "Kategorien gir arealtype etter NS 3940, krav til rommet og riktig farge på planene.", uten_kat, fiks="velg", knapp="Vis rommene")
            bolig = any((uel.get_pset(r, "ViddeArch_Rom") or {}).get("Kategori") in ("OPP", "SOV", "KJK", "BAD") for r in rom)
            if bolig:
                try:
                    enh = self.bruksenheter()
                    harenh = bool(enh.get("enheter") if isinstance(enh, dict) else enh)
                except Exception:
                    harenh = True
                p("rom", "bruksenheter", harenh, "Rommene er samlet i bruksenheter", "Bruksenheter trengs for byggesøknad, matrikkel og lydkontroll.", fiks="liste:enheter", knapp="Bruksenheter", vekt=0.5)
        # 7 geometri og IFC-fila (funn fra IFC-sjekken)
        try:
            s = self.ifc_sjekk()
            for x in s["auto"]:
                p("geometri", "ifc-" + x["id"], False, x["tekst"], x["forslag"], x["ids"], fiks="ifc:" + x["id"], knapp="Rett automatisk")
            for x in s["manuelt"]:
                p("geometri", "ifc-" + x["id"], False, x["tekst"], x["forslag"], x["ids"], fiks="velg", knapp="Vis delene")
            if not s["auto"] and not s["manuelt"]:
                p("geometri", "ifc", True, "IFC-sjekken finner ingen feil i geometri, GUID-er og relasjoner", "")
        except Exception:
            pass
        steg = []
        for sid, navn in STEG:
            pk = [x for x in punkter if x["steg"] == sid]
            if pk:
                steg.append({"id": sid, "navn": navn, "punkter": pk, "ok": sum(1 for x in pk if x["ok"]), "totalt": len(pk)})
        tot = sum(x["vekt"] for x in punkter) or 1
        prosent = round(100 * sum(x["vekt"] for x in punkter if x["ok"]) / tot)
        return {"steg": steg, "prosent": prosent, "klar": all(x["ok"] for x in punkter)}

    def ifc_kvalitet_fiks(self):
        """Retter det som kan rettes sikkert: utvendig/innvendig på vegger etter ytterkanten, og bærende på søyler og bjelker."""
        ute = self._ytterkant_vegger()

        def fn():
            n_ute = n_baer = 0
            for w in self.f.by_type("IfcWall"):
                if getattr(w, "Representation", None) and self._felles(w, "IsExternal") is None:
                    self._pset(w, "Pset_WallCommon", {"IsExternal": w.GlobalId in ute})
                    n_ute += 1
            for k in ("IfcColumn", "IfcBeam"):
                for e in self.f.by_type(k):
                    if getattr(e, "Representation", None) and self._felles(e, "LoadBearing") is None:
                        self._pset(e, f"Pset_{k[3:]}Common", {"LoadBearing": True})
                        n_baer += 1
            return {"utvendig": n_ute, "baerende": n_baer}, set()
        return self.kjor(fn)[0]
