# ViddeArch – veilederen: faste regler (ingen AI) som går gjennom modellen og minner tegneren på det som mangler
# for at tegninger, IFC og kalkyle skal bli riktige. Hvert hint sier hva, hvorfor, hvilke deler det gjelder, og har
# en knapp som retter det når det kan rettes automatisk.
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

# overgangsmotstand (m²K/W) etter NS-EN ISO 6946: vegg innvendig/utvendig, ventilert kledning regnes som stille luft innenfor
RSI, RSE = 0.13, 0.04


def upl_m(el):
    import ifcopenshell.util.placement as upl
    m = upl.get_local_placement(el.ObjectPlacement)
    return m[0][3], m[1][3]


class Veileder:
    # ---------------------------------------------------------------- U-verdi
    def uverdi_type(self, t):
        """U-verdi for en sjiktet type (vegg, dekke, tak) fra sjiktenes λ og tykkelse.
        Rammeverk regnes med parallelle varmestrømmer (stender og fyll) etter andel; luftspalter utenfor vindsperren tas ikke med."""
        mat = uel.get_material(t)
        if mat is None or not mat.is_a("IfcMaterialLayerSet"):
            return None
        lag = list(mat.MaterialLayers)
        # alt utenfor vindsperren (ventilert) regnes ikke med
        i0 = 0
        for i, l in enumerate(lag):
            if l.Material and (l.Material.Name or "").lower().startswith("vindsperre"):
                i0 = i
                break
        sum_r_fyll, sum_r_virke, andel = 0.0, 0.0, 0.0
        for l in lag[i0:]:
            if l.Material is None:
                continue
            d = self._mat_data(l.Material)
            t_m = self.tilm(l.LayerThickness or 0)
            lam = d.get("lambda")
            r = d.get("ramme")
            if r and r.get("cc") and lam:
                b = float(r["b"]) / float(r["cc"])
                andel = max(andel, b)
                sum_r_fyll += t_m / float(lam)
                sum_r_virke += t_m / 0.13
            elif lam:
                sum_r_fyll += t_m / float(lam)
                sum_r_virke += t_m / float(lam)
        if sum_r_fyll <= 0:
            return None
        u_fyll = 1 / (RSI + RSE + sum_r_fyll)
        u_virke = 1 / (RSI + RSE + sum_r_virke)
        return round((1 - andel) * u_fyll + andel * u_virke, 3)

    def beregn_uverdier(self):
        """Skriver beregnet U-verdi (ThermalTransmittance) på alle sjiktede typer – det energiberegning og kalkyle leser fra IFC."""
        def fn():
            ut = []
            for klasse, pset in (("IfcWallType", "Pset_WallCommon"), ("IfcSlabType", "Pset_SlabCommon")):
                for t in self.alle(klasse):
                    u = self.uverdi_type(t)
                    if u is None:
                        continue
                    eks = (uel.get_psets(t) or {}).get(pset)
                    ps = self.f.by_id(eks["id"]) if eks else API("pset.add_pset", self.f, product=t, name=pset)
                    API("pset.edit_pset", self.f, pset=ps, properties={"ThermalTransmittance": float(u)})
                    ut.append({"type": t.Name, "u": u})
            return {"typer": ut}, set()
        return self.kjor(fn)[0]

    # ---------------------------------------------------------------- automatiske rom
    def rom_automatisk(self, etasje_id):
        """Lager rom i alle lukkede områder i etasjen som ikke har rom."""
        from shapely.geometry import box
        e = self.etasje(etasje_id)
        vegger = self._veggomriss(e)
        if vegger is None or vegger.is_empty:
            raise ValueError("Fant ingen vegger rundt punktet")
        minx, miny, maxx, maxy = vegger.bounds
        rest = box(minx - 10, miny - 10, maxx + 10, maxy + 10).difference(vegger)
        laget = []
        for b in (list(rest.geoms) if hasattr(rest, "geoms") else [rest]):
            if b.bounds[0] <= minx - 9 or b.area < 1.0:
                continue
            ring = [[float(x), float(y)] for x, y in list(b.buffer(-0.002, join_style=2).simplify(0.005).exterior.coords)[:-1]]
            try:
                r = self.sone(ring, etasje_id, "Rom", None, "OPP")
                laget.append(r[0]["nummer"] if isinstance(r, tuple) else r["nummer"])
            except ValueError:
                continue  # rom finnes allerede der
        return {"laget": laget}

    # ---------------------------------------------------------------- reglene
    def veileder(self):
        hint = []

        def legg(id_, alvor, tekst, hvorfor, ids=None, handling=None, knapp=None, args=None):
            hint.append({"id": id_, "alvor": alvor, "tekst": tekst, "hvorfor": hvorfor, "ids": list(ids or [])[:500],
                         "antall": len(ids or []), "handling": handling, "knapp": knapp, "args": args or {}})

        etasjer = self.etasjer()
        vegger = list(self.alle("IfcWall"))
        rom = list(self.alle("IfcSpace"))

        # 1 prosjektinformasjon
        try:
            pi = self.prosjektinfo()
            mangler = [n for k, n in (("adresse", "adresse"), ("gnrbnr", "gnr./bnr."), ("tiltakshaver", "tiltakshaver")) if not pi.get(k)]
            if mangler:
                legg("prosjektinfo", "anbefalt", "Prosjektinformasjon mangler: " + ", ".join(mangler),
                     "Brukes i tittelfelt, tegningsnummer, byggesøknad og i IFC-fila.", handling="dialog:prosjektinfo", knapp="Fyll ut")
        except Exception:
            pass

        # 1b nord er ikke bestemt (feltet er aldri satt, verken med Pek ut nord, Nord er opp eller koordinatsystemet)
        try:
            d = uel.get_pset(self.f.by_type("IfcProject")[0], "ViddeArch_Prosjekt") or {}
            if d.get("Nordvinkel") is None and (self.alle("IfcWall") or self.f.by_type("IfcGeographicElement")):
                legg("nord", "anbefalt", "Nord er ikke bestemt",
                     "Nordpilen, sol- og skyggestudien og plasseringen på kartet bruker prosjektets nord. Pek ut nord med to klikk i planen.",
                     handling="verktoy:nord", knapp="Pek ut nord")
        except Exception:
            pass

        # 1c signerte beregninger som er endret etter signering
        try:
            endret = [r["navn"] for r in self.signaturer(True) if r["status"] == "endret"]
            if endret:
                legg("signatur-endret", "viktig", "Endret etter signering: " + ", ".join(endret),
                     "Modellen er endret siden beregningen ble signert. Den ansvarlige må kontrollere og signere på nytt.", handling="dialog:signering", knapp="Signering")
        except Exception:
            pass

        # 2 vegger uten sjiktet type
        uten_type = [w.GlobalId for w in vegger if not (uel.get_material(w, should_skip_usage=True) and uel.get_material(w, should_skip_usage=True).is_a("IfcMaterialLayerSet"))]
        if uten_type:
            legg("vegg-type", "viktig", "Vegger uten oppbygging (sjikt)", "Uten sjikt får ikke kalkylen mengder per materiale, og tegningen viser ikke oppbyggingen.", uten_type)

        # 3 U-verdi mangler på yttervegger
        u_mangler = []
        for t in self.alle("IfcWallType"):
            pc = uel.get_pset(t, "Pset_WallCommon") or {}
            if pc.get("IsExternal") and pc.get("ThermalTransmittance") in (None, "", 0):
                u_mangler.append(t)
        if u_mangler:
            legg("uverdi", "anbefalt", f"{len(u_mangler)} veggtyper mangler U-verdi",
                 "U-verdien beregnes fra sjiktenes λ og tykkelse og skrives i IFC (Pset_WallCommon.ThermalTransmittance) for energi og TEK17.",
                 handling="beregnUverdier", knapp="Beregn U-verdier")

        # 4 etasjer med vegger, men uten rom
        for s in etasjer:
            e = self.etasje(s["id"])
            dek = uel.get_decomposition(e)
            if any(x.is_a("IfcWall") for x in dek) and not any(x.is_a("IfcSpace") for x in dek):
                legg(f"rom-{s['id']}", "viktig", f"{s['navn']}: ingen rom", "Rom gir romskjema, arealer (BRA), overflater og romstempel på tegningen.",
                     handling="romAutomatisk", knapp="Lag rom i alle lukkede områder", args={"etasje": s["id"]})

        # 5 rom uten kategori og like romnummer
        uten_kat = [r.GlobalId for r in rom if not (uel.get_pset(r, "ViddeArch_Rom") or {}).get("Kategori")]
        if uten_kat:
            legg("rom-kategori", "anbefalt", "Rom uten kategori", "Kategorien gir farge, NS 3940-arealtype (BRA-i/-e/-b) og riktig romtype i IFC.", uten_kat)
        per = {}
        for r in rom:
            e = r.Decomposes[0].RelatingObject.GlobalId if r.Decomposes else ""
            per.setdefault((e, r.Name or ""), []).append(r.GlobalId)
        like = [g for (e, n), ids in per.items() if len(ids) > 1 for g in ids]
        if like:
            legg("rom-nummer", "viktig", "Flere rom har samme romnummer", "Romnummer må være unike i etasjen for romskjema, merking og drift.",
                 like, handling="nummererRom", knapp="Nummerer rommene på nytt")

        # 6 dører og vinduer uten merke
        umerket = [x.GlobalId for x in list(self.alle("IfcDoor")) + list(self.alle("IfcWindow")) if not getattr(x, "Tag", None)]
        if umerket:
            legg("merker", "anbefalt", "Dører og vinduer uten merke", "Merket (D101, V101 …) kobler plan, dør- og vindusliste og bestilling.",
                 umerket, handling="nummerer", knapp="Gi merker", args={"alle": True})

        # 7 vegger som nesten møtes (åpning på under 5 cm i hjørnene)
        ender = []
        for w in vegger:
            a = self._vegg_akse(w)
            if a:
                ender += [(w.GlobalId, np.array(a[0][:2], float)), (w.GlobalId, np.array(a[1][:2], float))]
        nesten = set()
        for i, (ga, pa) in enumerate(ender):
            for gb, pb in ender[i + 1:]:
                if ga != gb:
                    d = float(np.linalg.norm(pa - pb))
                    if 0.002 < d < 0.05:
                        nesten.update([ga, gb])
        if nesten:
            legg("vegg-glipp", "viktig", "Vegger som nesten møtes (glipp under 5 cm)",
                 "Små glipper gjør at rom ikke lukkes, gir feil arealer og synlige sprekker i 3D. Bruk sporing eller dra veggenden til hjørnet.", nesten)

        # 8 doble vegger (samme akse oppå hverandre)
        akser = []
        for w in vegger:
            a = self._vegg_akse(w)
            if a:
                akser.append((w.GlobalId, np.array(a[0][:2], float), np.array(a[1][:2], float)))
        doble = set()
        for i, (ga, a0, a1) in enumerate(akser):
            for gb, b0, b1 in akser[i + 1:]:
                if (np.linalg.norm(a0 - b0) < 0.01 and np.linalg.norm(a1 - b1) < 0.01) or (np.linalg.norm(a0 - b1) < 0.01 and np.linalg.norm(a1 - b0) < 0.01):
                    doble.update([ga, gb])
        if doble:
            legg("vegg-dobbel", "viktig", "Vegger ligger oppå hverandre", "Doble vegger gir dobbel mengde i kalkylen og feil i tegningen. Slett den ene.", doble)

        # 9 NS 3451 på deler
        try:
            uten_ns = [el.GlobalId for el in self.f.by_type("IfcElement") if not el.is_a("IfcOpeningElement") and not el.is_a("IfcVirtualElement") and getattr(el, "Representation", None)
                       and self.ns3451(el)[2] != "IFC"]
            if uten_ns:
                legg("ns3451", "anbefalt", "Deler uten NS 3451-bygningsdel i IFC", "Kalkyle og prosjektøkonomi grupperer på NS 3451. Forslaget lages ut fra delens type.",
                     uten_ns, handling="skrivMengder", knapp="Skriv mengder og NS 3451 til IFC", args={"ns": True})
        except Exception:
            pass

        # 10 materialer med typiske verdier
        typisk = [m.Name for m in self.f.by_type("IfcMaterial") if (uel.get_pset(m, "ViddeArch_Materiale") or {}).get("Kilde", "").startswith("Typisk")]
        if typisk:
            legg("materialer", "info", f"{len(typisk)} materialer bruker typiske verdier", "λ og densitet er typiske verdier. Sett produktets verdier i Bygningsmaterialer når produktet er valgt.",
                 handling="dialog:bygningsmaterialer", knapp="Åpne bygningsmaterialer")

        # 11 avstand til nabogrense (pbl. § 29-4 andre ledd)
        try:
            av = self.grenseavstander()
            for side in av["sider"]:
                if not side["ok"]:
                    legg("nabogrense", "viktig", f"Bygget står {side['avstand']:.2f} m fra eiendomsgrensen (krav {av['krav']:.1f} m)".replace(".", ","),
                         "Plan- og bygningsloven § 29-4: minst halve byggets høyde og ikke under 4 m, hvis ikke annet står i reguleringsplanen. Nærmere krever skriftlig nabosamtykke eller dispensasjon.")
                    break
            if not self.situasjon()["grense"] and self.alle("IfcWall"):
                legg("situasjon", "anbefalt", "Situasjonsplan mangler eiendomsgrense", "Byggesøknaden skal ha situasjonsplan med tiltaket inntegnet og avstand til nabogrense, vei og nabobygg.")
        except Exception:
            pass

        # dekke ut i fasaden (etasjeskille synes som et bånd utvendig)
        try:
            fd = self.dekker_i_fasaden()
            if fd:
                legg("dekkefasade", "anbefalt", "Dekket går ut til fasaden",
                     "Etasjeskillet er tegnet ut til ytterkant av ytterveggene og synes som et bånd i fasaden. I trehus og murhus med utvendig isolasjon ligger dekket vanligvis innenfor veggene.",
                     fd, handling="trekkInnDekkeAlle", knapp="Trekk dekket inn til innsiden av veggene")
        except Exception:
            pass

        # trapp gjennom dekke uten hull
        try:
            gj = self._trapp_gjennom_dekker()
            if gj:
                legg("trappehull", "viktig", "Trappen går gjennom dekket uten hull",
                     "Trappen og dekket kolliderer, og dekket telles med der trappeåpningen skal være. Lag hull i dekket over trappen.",
                     [t.GlobalId for t, _s, _o in gj], handling="trappehull", knapp="Lag trappehull")
        except Exception:
            pass

        # bruksenheter: når prosjektet har enheter, skal alle rom ligge i en (fellesareal er også en enhet)
        try:
            soner = [z for z in self.f.by_type("IfcZone") if z.ObjectType == "BRUKSENHET"]
            if soner:
                uten = [r["id"] for r in self.bruksenheter()["romUtenEnhet"]]
                if uten:
                    legg("bruksenhet", "anbefalt", "Rom som ikke hører til en bruksenhet",
                         "Areal per bruksenhet (BRA-i) brukes i byggesøknad, salgsoppgave og matrikkel. Trapperom og boder for flere enheter legges i en enhet for fellesareal.",
                         uten, handling="dialog:bruksenheter", knapp="Bruksenheter")
        except Exception:
            pass

        # våtrom: rom som heter bad, dusj, vaskerom e.l. skal ha fall mot sluk (regel fra våtromspraksis, ikke standardtekst)
        try:
            from shapely.geometry import Point
            import re as _re
            vaat = _re.compile(r"\b(bad|baderom|dusj|vaskerom|våtrom|wc/dusj|bath|shower)\b", _re.I)
            sluk = [w for w in self.f.by_type("IfcWasteTerminal")]
            slukpkt = []
            for s_ in sluk:
                try:
                    m = upl_m(s_)
                    slukpkt.append((uel.get_container(s_), Point(m[0] * self.skala, m[1] * self.skala)))
                except Exception:
                    pass
            uten_fall = []
            for sp in self.f.by_type("IfcSpace"):
                navn = f"{sp.LongName or ''} {sp.Name or ''}"
                if not vaat.search(navn):
                    continue
                poly, _k, _h = self._rom_polygon(sp)
                if poly is None:
                    continue
                beh = uel.get_container(sp) or uel.get_aggregate(sp)
                if not any(b == beh and poly.buffer(0.05).contains(p) for b, p in slukpkt):
                    uten_fall.append(sp.GlobalId)
            if uten_fall:
                legg("vaatrom-fall", "viktig", "Våtrom uten sluk og fall", "Bad og dusj skal ha sluk med fall mot sluket – vanlig praksis er minst 1:50 i dusjsonen og minst 1:100 ellers. "
                     "Bruk verktøyet Fall mot sluk i rommet.", uten_fall)
        except Exception:
            pass

        # regelkontroll (Norge eller USA etter enhetssystemet): grenseverdier for trapper, rekkverk, dører og rom
        try:
            rk = self.regelkontroll()
            for f_ in rk["funn"]:
                if f_["id"] in ("stender-hoyde", "sperre-spenn", "bjelke-spenn"):
                    under = "Tommelfingerregel for trevirket. Verdiene er veiledende – kontroller med statiker eller leverandør."
                elif f_["id"] == "aapning-over-topp":
                    under = "Kontroll av modellen: åpningen er høyere enn veggen der den står."
                else:
                    under = f"Grenseverdi fra {rk['regelsett']}. Verdiene er veiledende – kontroller mot gjeldende regler for tiltaket."
                legg("regel-" + f_["id"], "viktig" if f_["id"].startswith(("trapp", "rekkverk")) else "anbefalt", f_["tekst"], under, f_["ids"])
        except Exception:
            pass

        rek = {"viktig": 0, "anbefalt": 1, "info": 2}
        hint.sort(key=lambda h: rek.get(h["alvor"], 3))
        return {"hint": hint}
