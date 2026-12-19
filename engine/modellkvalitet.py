# ViddeArch – IFC-kvalitet: en sjekkliste i faste steg som leder arkitekten fram til en IFC-modell som kan brukes av
# alle fag (rådgivere, entreprenør, kalkyle, FDV). Hvert punkt sier hva som mangler, hvorfor det betyr noe, hvilke deler
# det gjelder og om det kan rettes automatisk. Egne regler, ingen AI, ingen sitater fra standarder.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import ifcopenshell.util.element as uel

BYGNINGSDELER = ("IfcWall", "IfcSlab", "IfcRoof", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow", "IfcStair", "IfcRailing",
                 "IfcCovering", "IfcCurtainWall", "IfcFooting", "IfcMember", "IfcPlate", "IfcRamp")
MOTTAKERE = [("alle", "Alle fag"), ("konstruktor", "Konstruktør"), ("tekniske", "VVS og elektro"), ("entreprenor", "Entreprenør og kalkyle"), ("fdv", "Drift og forvaltning (FDV)")]
ALLE = {"alle", "konstruktor", "tekniske", "entreprenor", "fdv"}
# hvilke mottakere hvert punkt betyr noe for (punkter som ikke står her, gjelder alle)
FAG = {"adresse": {"alle", "entreprenor", "fdv"}, "byggnavn": {"alle", "fdv"},
       "typer": {"alle", "entreprenor", "fdv"}, "materialer": {"alle", "konstruktor", "entreprenor"},
       "ns3451": {"alle", "entreprenor", "fdv"}, "isexternal": {"alle", "tekniske", "konstruktor"}, "loadbearing": {"alle", "konstruktor"},
       "aapningsmaal": {"alle", "entreprenor", "fdv"}, "brann": {"alle", "entreprenor", "tekniske"},
       "romnummer": {"alle", "tekniske", "entreprenor", "fdv"}, "romnavn": {"alle", "tekniske", "fdv"}, "romkategori": {"alle", "tekniske", "fdv"},
       "bruksenheter": {"alle", "fdv"},
       "analytisk": {"konstruktor"}, "romhoyde": {"tekniske"}, "produkt": {"fdv"}}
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

    def ifc_kvalitet(self, mottaker="alle"):
        """Sjekklisten for en mottaker: {"steg": [{id, navn, punkter: [...], ok, totalt}], "prosent", "klar", "mottaker", "mottakere"}."""
        mottaker = mottaker if mottaker in ALLE else "alle"
        punkter = []

        def p(steg, id_, ok, tekst, hvorfor, ids=None, fiks=None, knapp=None, vekt=1):
            if mottaker not in FAG.get(id_, ALLE):
                return
            ids = [i for i in (ids or []) if i]
            punkter.append({"steg": steg, "id": id_, "ok": bool(ok), "tekst": tekst, "hvorfor": hvorfor, "ids": ids[:500],
                            "antall": len(ids), "fiks": None if ok else fiks, "knapp": None if ok else knapp, "vekt": vekt})

        f = self.f
        deler = self._deler()
        # 1 grunnlag
        prosj = f.by_type("IfcProject")[0]
        try:
            har_navneforslag = bool(self.ifc_kvalitet_forslag("navn")["forslag"])
        except Exception:
            har_navneforslag = False
        navnefiks, navneknapp = ("forslag:navn", "Se forslag") if har_navneforslag else ("dialog:prosjektinfo", "Fyll ut")
        p("grunnlag", "prosjektnavn", bool(prosj.Name and prosj.Name not in ("Nytt prosjekt", "Prosjekt")), "Prosjektet har et eget navn",
          "Navnet følger IFC-fila inn i alle andres programmer og gjør det lett å se hvilket prosjekt modellen hører til.", fiks=navnefiks, knapp=navneknapp)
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
        dpi = uel.get_pset(prosj, "ViddeArch_Prosjekt") or {}
        p("grunnlag", "nord", dpi.get("Nordvinkel") is not None, "Nord er bestemt",
          "Sann nord følger IFC-fila, så sol, skygge og plassering blir riktige hos alle fag.", fiks="verktoy:nord", knapp="Pek ut nord")
        bygg = f.by_type("IfcBuilding")
        p("grunnlag", "byggnavn", bool(bygg and bygg[0].Name and bygg[0].Name not in ("Bygg", "Bygning")), "Bygget har et navn",
          "Når flere bygg samles i én modell, skiller navnet dem fra hverandre.", fiks=navnefiks, knapp=navneknapp, vekt=0.5)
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
          "Konstruktøren bruker merket til å finne de bærende delene. Programmet foreslår bærende for søyler, bjelker, yttervegger og dekker – du godkjenner, og tar stilling til innerveggene selv.", baer,
          fiks="forslag:baerende", knapp="Se forslag")
        aapn = [d.GlobalId for d in deler if d.is_a() in ("IfcDoor", "IfcWindow") and not (d.OverallWidth and d.OverallHeight)]
        p("egenskaper", "aapningsmaal", not aapn, "Dører og vinduer har bredde og høyde", "Mål brukes i dør- og vinduslister og til bestilling.", aapn, fiks="velg", knapp="Vis delene")
        if self.f.by_type("IfcZone") and any((uel.get_pset(z, "ViddeArch_Brann") or {}) for z in self.f.by_type("IfcZone")):
            try:
                feil = [x["id"] for x in self.brannkontroll()["funn"] if not x["ok"]]
                p("egenskaper", "brann", not feil, "Brannskiller har brannklasse", "Brannrådgiveren og entreprenøren leser brannklassen rett fra modellen.", feil, fiks="liste:brann", knapp="Åpne Brann-lista")
            except Exception:
                pass
        if mottaker == "konstruktor":
            har = bool(self.f.by_type("IfcStructuralAnalysisModel"))
            p("egenskaper", "analytisk", har, "Modellen har en analytisk modell for konstruktøren",
              "Den analytiske modellen (akser, opplegg og laster) kan tas rett inn i beregningsprogram.", fiks="kjor:analytiskModell", knapp="Lag analytisk modell")
        if mottaker == "fdv":
            utstyr = [d for d in deler if d.is_a() in ("IfcDoor", "IfcWindow")] + [e for e in self.f.by_type("IfcSanitaryTerminal") if getattr(e, "Representation", None)]
            uten_p = [d.GlobalId for d in utstyr if not (uel.get_pset(d, "ViddeArch_Produkt") or {}).get("Produsent")]
            p("egenskaper", "produkt", not uten_p, "Dører, vinduer og sanitærutstyr har produktinformasjon",
              "Drift trenger produsent og produkt for å bestille deler og følge opp garanti.", uten_p, fiks="velg", knapp="Vis delene")
        # 6 rom og arealer
        rom = list(f.by_type("IfcSpace"))
        p("rom", "rom", bool(rom), "Modellen har rom", "Rom gir arealer, romskjema, FDV og grunnlag for tekniske fag.", fiks="verktoy:rom", knapp="Tegn rom")
        if rom:
            uten_nr = [r.GlobalId for r in rom if not r.Name]
            p("rom", "romnummer", not uten_nr, "Rommene har nummer", "Romnummeret er nøkkelen som alle fag bruker om rommet.", uten_nr, fiks="velg", knapp="Vis rommene")
            uten_navn = [r.GlobalId for r in rom if not r.LongName]
            p("rom", "romnavn", not uten_navn, "Rommene har navn", "Navnet gjør romskjemaer og tegninger lesbare for alle.", uten_navn, fiks="velg", knapp="Vis rommene")
            lave = []
            for r in rom:
                try:
                    if float(self._rom_polygon(r)[2] or 0) <= 0.1:
                        lave.append(r.GlobalId)
                except Exception:
                    lave.append(r.GlobalId)
            p("rom", "romhoyde", not lave, "Rommene har høyde", "Rør, kanaler og ventilasjon dimensjoneres ut fra romvolumet, og himlingshøyden styrer føringene.", lave, fiks="velg", knapp="Vis rommene")
            uten_kat = [r.GlobalId for r in rom if not (uel.get_pset(r, "ViddeArch_Rom") or {}).get("Kategori")]
            p("rom", "romkategori", not uten_kat, "Rommene har kategori", "Kategorien gir arealtype etter NS 3940, krav til rommet og riktig farge på planene.", uten_kat, fiks="forslag:romkategori", knapp="Se forslag")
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
        return {"steg": steg, "prosent": prosent, "klar": all(x["ok"] for x in punkter), "mottaker": mottaker,
                "mottakere": [{"id": k, "navn": n} for k, n in MOTTAKERE],
                "idsNavn": sorted({n for _, n, _, _ in _ids_spek()}) + ["Krav til IFC-modellen fra sjekklisten for IFC-kvalitet"]}

    def ifc_kvalitet_rapport(self, sti, mottaker="alle", tekster=None):
        """Sjekklisten som HTML-rapport (kan skrives ut eller lagres som PDF). tekster: oversatte tekster fra skjermbildet."""
        import html
        import datetime
        tx = tekster or {}
        o = lambda s: html.escape(tx.get(s, s))
        k = self.ifc_kvalitet(mottaker)
        prosj = self.f.by_type("IfcProject")[0].Name or ""
        mnavn = dict(MOTTAKERE)[k["mottaker"]]
        rader = []
        for s in k["steg"]:
            rader.append(f"<h2>{o(s['navn'])} <small>{s['ok']} / {s['totalt']}</small></h2><table>")
            for x in s["punkter"]:
                merke = '<td class="ok">✓</td>' if x["ok"] else '<td class="feil">✗</td>'
                ant = f" ({x['antall']})" if (not x["ok"] and x["antall"] > 1) else ""
                hv = "" if x["ok"] or not x["hvorfor"] else f"<br><small>{o(x['hvorfor'])}</small>"
                rader.append(f"<tr>{merke}<td><b>{o(x['tekst'])}{ant}</b>{hv}</td></tr>")
            rader.append("</table>")
        side = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{o('IFC-kvalitet')} – {html.escape(prosj)}</title><style>"
                "body{font-family:system-ui,sans-serif;margin:32px;color:#111}h1{margin:0}h2{font-size:16px;margin:22px 0 6px}h2 small{color:#666;font-weight:400}"
                "table{border-collapse:collapse;width:100%}td{border-top:1px solid #e5e5e5;padding:6px 8px;vertical-align:top}td.ok{color:#16a34a;width:20px}"
                "td.feil{color:#dc2626;width:20px}small{color:#555}.stolpe{height:10px;background:#eee;border-radius:5px;overflow:hidden;margin:12px 0}"
                f".stolpe i{{display:block;height:100%;width:{k['prosent']}%;background:{'#16a34a' if k['prosent'] >= 100 else '#ca8a04' if k['prosent'] >= 70 else '#dc2626'}}}</style></head><body>"
                f"<h1>{o('IFC-kvalitet')}: {k['prosent']} %</h1><p>{html.escape(prosj)} · {o(mnavn)} · {datetime.date.today().strftime('%d.%m.%Y')}"
                f"{' · ' + o('Klar for IFC') if k['klar'] else ''}</p><div class='stolpe'><i></i></div>" + "".join(rader) + "</body></html>")
        with open(sti, "w", encoding="utf-8") as fh:
            fh.write(side)
        return {"sti": sti, "prosent": k["prosent"]}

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


# IDS-krav som svarer til punktene i sjekklisten: (punkt, navn, klasser, krav)
def _ids_spek():
    from ifctester import ids
    baer = lambda k: ids.Property(propertySet=f"Pset_{k}Common", baseName="LoadBearing", dataType="IFCBOOLEAN")
    deler = ["IFCWALL", "IFCSLAB", "IFCROOF", "IFCCOLUMN", "IFCBEAM", "IFCDOOR", "IFCWINDOW", "IFCSTAIR", "IFCCOVERING", "IFCCURTAINWALL", "IFCFOOTING"]
    return [
        ("prosjektnavn", "Prosjektet har et navn", ["IFCPROJECT"], [lambda: ids.Attribute(name="Name")]),
        ("byggnavn", "Bygget har et navn", ["IFCBUILDING"], [lambda: ids.Attribute(name="Name")]),
        ("etasjenavn", "Etasjene har navn og høyde", ["IFCBUILDINGSTOREY"], [lambda: ids.Attribute(name="Name"), lambda: ids.Attribute(name="Elevation")]),
        ("materialer", "Bygningsdelene har materiale", ["IFCWALL", "IFCSLAB", "IFCROOF", "IFCCOLUMN", "IFCBEAM"], [lambda: ids.Material()]),
        ("ns3451", "Bygningsdelene har NS 3451", deler, [lambda: ids.Classification(system="NS 3451")]),
        ("isexternal", "Veggene er merket som utvendig eller innvendig", ["IFCWALL"], [lambda: ids.Property(propertySet="Pset_WallCommon", baseName="IsExternal", dataType="IFCBOOLEAN")]),
        ("loadbearing", "Vegger er merket bærende eller ikke", ["IFCWALL"], [lambda: baer("Wall")]),
        ("loadbearing", "Dekker er merket bærende eller ikke", ["IFCSLAB"], [lambda: baer("Slab")]),
        ("loadbearing", "Søyler er merket bærende", ["IFCCOLUMN"], [lambda: baer("Column")]),
        ("loadbearing", "Bjelker er merket bærende", ["IFCBEAM"], [lambda: baer("Beam")]),
        ("aapningsmaal", "Dører og vinduer har bredde og høyde", ["IFCDOOR", "IFCWINDOW"], [lambda: ids.Attribute(name="OverallWidth"), lambda: ids.Attribute(name="OverallHeight")]),
        ("romnummer", "Rommene har nummer", ["IFCSPACE"], [lambda: ids.Attribute(name="Name")]),
        ("romnavn", "Rommene har navn", ["IFCSPACE"], [lambda: ids.Attribute(name="LongName")]),
        ("produkt", "Dører, vinduer og sanitærutstyr har produsent", ["IFCDOOR", "IFCWINDOW", "IFCSANITARYTERMINAL"], [lambda: ids.Property(propertySet="ViddeArch_Produkt", baseName="Produsent")]),
    ]


class ModellkvalitetIds:
    def ifc_kvalitet_ids(self, sti, mottaker="alle", tekster=None):
        """Skriver IDS-krav for mottakeren (de punktene i sjekklisten som kan uttrykkes som IDS), så mottakeren kan kontrollere modellen selv."""
        from ifctester import ids
        import datetime
        tx = tekster or {}
        o = lambda s: tx.get(s, s)
        mottaker = mottaker if mottaker in ALLE else "alle"
        prosj = self.f.by_type("IfcProject")[0].Name or "Prosjekt"
        mnavn = dict(MOTTAKERE)[mottaker]
        spek = ids.Ids(title=f"{prosj} – {o(mnavn)}", author="kontakt@example.com", date=datetime.date.today().isoformat(),
                       purpose=o("Krav til IFC-modellen fra sjekklisten for IFC-kvalitet"), version="1")
        n = 0
        for pid, navn, klasser, krav in _ids_spek():
            if mottaker not in FAG.get(pid, ALLE):
                continue
            for k in klasser:
                s = ids.Specification(name=f"{o(navn)} ({k[3:].capitalize()})", ifcVersion=["IFC4"], minOccurs=0, identifier=f"{pid}-{k.lower()}")
                s.applicability.append(ids.Entity(name=k))
                for kr in krav:
                    s.requirements.append(kr())
                spek.specifications.append(s)
                n += 1
        spek.to_xml(sti)
        return {"sti": sti, "krav": n}

    def eksporter_for_mottaker(self, sti, mottaker="alle", tekster=None):
        """IFC-fil, IDS-krav og kvalitetsrapport for mottakeren, lagret side om side."""
        import os
        base = sti[:-4] if sti.lower().endswith(".ifc") else sti
        ifc = base + ".ifc"
        self.eksporter_ifc(ifc, "IFC4")
        r = self.ifc_kvalitet_ids(base + " - krav.ids", mottaker, tekster)
        h = self.ifc_kvalitet_rapport(base + " - kvalitet.html", mottaker, tekster)
        return {"ifc": ifc, "ids": r["sti"], "rapport": h["sti"], "prosent": h["prosent"], "mappe": os.path.dirname(ifc)}


# romnavn → kategori (ord i navnet; første treff gjelder)
ROMORD = [("BAD", ("bad", "våtrom", "vaatrom", "dusj")), ("WC", ("wc", "toalett", "do ")), ("VSK", ("vask",)), ("KJK", ("kjøkken", "kjokken")),
          ("SOV", ("sov", "soverom")), ("ENT", ("entré", "entre", "vindfang", "hall")), ("GNG", ("gang", "korridor")), ("TRP", ("trapp",)),
          ("SPB", ("sportsbod", "kjellerbod")), ("BOD", ("bod", "garderobe")), ("KTR", ("kontor",)), ("MØT", ("møte", "mote")),
          ("TEK", ("teknisk", "tekn.", "fyrrom", "el-rom", "inntak")), ("LAG", ("lager",)), ("GAR", ("garasje",)),
          ("IGB", ("innglasset",)), ("BAL", ("balkong", "terrasse", "veranda")), ("OPP", ("stue", "opphold", "allrom", "tv", "spisestue"))]


def kategori_fra_navn(navn):
    n = f" {(navn or '').lower()} "
    for kode, ord_ in ROMORD:
        if any(o in n for o in ord_):
            return kode
    return None


class ModellkvalitetForslag:
    def ifc_kvalitet_forslag(self, art):
        """Forslag brukeren godkjenner før de brukes. art: navn | romkategori | baerende."""
        ut = []
        if art == "navn":
            pi = self.prosjektinfo()
            prosj = self.f.by_type("IfcProject")[0]
            byggnavn = pi.get("byggnavn") or pi.get("adresse") or ""
            if byggnavn and (not prosj.Name or prosj.Name in ("Nytt prosjekt", "Prosjekt")):
                ut.append({"id": "prosjekt", "navn": "Prosjektnavn", "fra": prosj.Name or "", "til": byggnavn})
            for b in self.f.by_type("IfcBuilding"):
                til = byggnavn or (prosj.Name if prosj.Name not in ("Nytt prosjekt", "Prosjekt") else "")
                if til and (not b.Name or b.Name in ("Bygg", "Bygning")):
                    ut.append({"id": b.GlobalId, "navn": "Byggnavn", "fra": b.Name or "", "til": til})
                if pi.get("adresse") and not getattr(b, "BuildingAddress", None):
                    ut.append({"id": "adresse:" + b.GlobalId, "navn": "Adresse i IFC", "fra": "", "til": pi["adresse"]})
        elif art == "romkategori":
            for r in self.f.by_type("IfcSpace"):
                if (uel.get_pset(r, "ViddeArch_Rom") or {}).get("Kategori"):
                    continue
                k = kategori_fra_navn(r.LongName or r.Name)
                if k:
                    from soner import KATEGORIER
                    ut.append({"id": r.GlobalId, "navn": f"{r.Name or ''} {r.LongName or ''}".strip(), "fra": "", "til": KATEGORIER[k][0], "kode": k})
        elif art == "baerende":
            for e in self._deler():
                if self._felles(e, "LoadBearing") is not None:
                    continue
                if e.is_a() in ("IfcColumn", "IfcBeam"):
                    ut.append({"id": e.GlobalId, "navn": e.Name or e.is_a()[3:], "fra": "", "til": "Bærende", "verdi": True})
                elif e.is_a("IfcWall") and self._felles(e, "IsExternal") is True:
                    ut.append({"id": e.GlobalId, "navn": e.Name or "Vegg", "fra": "", "til": "Bærende (yttervegg)", "verdi": True})
                elif e.is_a("IfcSlab"):
                    pt = getattr(e, "PredefinedType", None)
                    ut.append({"id": e.GlobalId, "navn": e.Name or "Dekke", "fra": "", "til": "Bærende" if pt in ("FLOOR", "BASESLAB", "ROOF", None) else "Ikke bærende",
                               "verdi": pt in ("FLOOR", "BASESLAB", "ROOF", None)})
        return {"art": art, "forslag": ut}

    def bruk_ifc_kvalitet_forslag(self, art, ids):
        """Bruker de valgte forslagene (ids)."""
        valgt = set(ids or [])
        fs = [x for x in self.ifc_kvalitet_forslag(art)["forslag"] if x["id"] in valgt]
        if art == "romkategori":
            for x in fs:
                self.endre_sone(x["id"], {"kategori": x["kode"]})
            return {"brukt": len(fs)}

        def fn():
            for x in fs:
                if art == "navn":
                    if x["id"] == "prosjekt":
                        self.f.by_type("IfcProject")[0].Name = x["til"]
                    elif x["id"].startswith("adresse:"):
                        b = self.f.by_guid(x["id"][8:])
                        b.BuildingAddress = self.f.createIfcPostalAddress(Purpose="SITE", AddressLines=[x["til"]], Country="Norge")
                    else:
                        self.f.by_guid(x["id"]).Name = x["til"]
                elif art == "baerende":
                    e = self.f.by_guid(x["id"])
                    k = e.is_a()[3:].replace("StandardCase", "")
                    self._pset(e, f"Pset_{k}Common", {"LoadBearing": bool(x["verdi"])})
            return {"brukt": len(fs)}, set()
        return self.kjor(fn)[0]
