"""Angrehistorikk med navn på hvert steg, så brukeren kan se hva som angres og hoppe flere steg tilbake."""

# Navn på kommandoer som endrer modellen (vises i historikklisten; oversettes i grensesnittet)
STEGNAVN = {
    "plasserSnusirkler": "Plasser snusirkler",
    "ifcKvalitetFiks": "Rett IFC-kvalitet",
    "brukIfcKvalitetForslag": "Bruk forslag fra IFC-kvalitet",
    "settHoydekurver": "Høydekurver",
    "settStatikk": "Statikkinnstillinger",
    "signer": "Signering",
    "fjernSignatur": "Fjern signatur",
    "settLastgrunnlag": "Lastgrunnlag",
    "settNyttelastkategori": "Nyttelastkategori",
    "settStatikklast": "Laster på del",
    "vegg": "Vegg", "buetVegg": "Buet vegg", "glassfasade": "Glassfasade", "soyle": "Søyle", "profilsoyle": "Søyle",
    "bjelke": "Bjelke", "profilbjelke": "Bjelke", "dekke": "Dekke", "tak": "Tak", "takvindu": "Takvindu", "trapp": "Trapp",
    "trappLop": "Trapp", "rekkverk": "Rekkverk", "rampe": "Rampe", "himling": "Himling", "terreng": "Terreng",
    "terrengpunkt": "Terreng", "dorvindu": "Dør/vindu", "aapning": "Åpning", "hull": "Hull", "rom": "Rom",
    "romAutomatisk": "Rom", "sone": "Sone", "sonegrense": "Sonegrense", "objekt": "Objekt", "akse": "Akse",
    "nesteAkse": "Akse", "annotasjon": "Annotasjon", "endreAnnotasjon": "Endre annotasjon", "slettAnnotasjon": "Slett annotasjon",
    "flytt": "Flytt", "kopier": "Kopier", "flerkopi": "Kopier", "kopierFull": "Kopier", "kopierTilEtasjer": "Kopier til etasjer",
    "roter": "Roter", "speil": "Speil", "slett": "Slett", "strekkVegg": "Strekk vegg", "delVegg": "Del vegg",
    "forskyv": "Forskyv", "snuVegg": "Snu vegg", "veggTilVegg": "Forleng/kutt vegg", "vegghoyde": "Vegghøyde",
    "tilpassTilTak": "Tilpass til tak", "toppkobling": "Toppkobling", "endreOmriss": "Endre omriss", "forskyvKant": "Forskyv kant", "bueKant": "Bue en kant", "endreMaal": "Endre mål", "byttGjennomgaende": "Bytt gjennomgående vegg", "multipliser": "Multipliser", "utsparing": "Utsparing i vegg", "takopplett": "Takopplett", "endreTakopplett": "Endre takopplett", "endreBueradius": "Endre radius", "forskyvOmriss": "Forskyv alle kanter", "nyType": "Ny type", "endreType": "Endre type", "settHoyder": "Endre høyde", "vegetasjon": "Tre/busk", "terrengflate": "Terrengflate", "skall": "Skall", "veggende": "Veggende", "takrenner": "Takrenner", "fundament": "Fundament", "balkong": "Balkong", "attikk": "Attikk", "sjakt": "Sjakt", "kjokkenrad": "Kjøkkenrad", "carport": "Carport", "visningsrekkefolge": "Visningsrekkefølge", "settTekststiler": "Tekststiler", "settTekststil": "Tekststil", "settLinjetyper": "Linjetyper", "hentAttributter": "Hent attributter", "settMasterark": "Masterark", "settKameraer": "Kameraer", "settFarge": "Farge", "settTegningsnivaa": "Tegningsnivå", "settFylltyper": "Fylltyper", "settPaneltype": "Paneltype", "settLys": "Lys", "snofangere": "Snøfangere", "mellomBjelker": "Plater mellom bjelker", "gulvPaaDekke": "Gulv på dekke", "settHjelpelinjer": "Hjelpelinjer", "lElementer": "L-elementer", "settModellvisning": "Modellvisning", "nyOversendelse": "Oversendelse", "leggTilPunktsky": "Punktsky", "analytiskModell": "Analytisk modell", "fjernAnalytiskModell": "Fjern analytisk modell", "fjernPunktsky": "Fjern punktsky", "slettOversendelse": "Slett oversendelse", "fjernLElementer": "Fjern L-elementer", "stigetrinn": "Stigetrinn", "kassebord": "Kassebord", "torvlist": "Torvlist", "stenderverk": "Stenderverk", "sperrer": "Sperrer", "bjelkelag": "Bjelkelag", "takstoler": "Takstoler", "byggRammeverkPaaNytt": "Bygg trevirket på nytt", "opplettsverk": "Trevirke i takopplett", "settPris": "Pris på trevirke", "settElementnummer": "Elementnummer", "planTilVegger": "Vegger fra plantegning", "ifcFiks": "Fiks IFC", "brukDimensjon": "Ny dimensjon", "settKlaring": "Klaring rundt karm", "settBjelkelast": "Last på bjelke", "kantstein": "Kantstein", "settProdukt": "Produktinfo", "settFliseplan": "Fliseplan", "settHimlingsraster": "Himlingsraster", "settVeggfliser": "Veggfliser", "settMuaKriterier": "Kriterier for uteoppholdsareal", "armer": "Armering", "byggegrop": "Byggegrop", "laasMaal": "Lås mål", "malFlate": "Mal flate", "settFaser": "Faser", "settGeoreferanse": "Koordinatsystem", "terrengFraFil": "Terreng fra målepunkter", "settBranncelle": "Branncelle", "settRomningsgrense": "Rømningsgrense", "parkering": "Parkeringsplasser", "lagHull": "Hull for føringer", "stigeledning": "Stigeledning", "settLydkrav": "Lydkrav", "settLydklasse": "Lydklasse", "settBrannklasse": "Brannklasse", "terrengFraPunkter": "Terreng fra målepunkter", "fjernGeoreferanse": "Fjern koordinatsystem", "settAktivFase": "Aktiv fase", "settFase": "Fase", "fjernFlatemaling": "Fjern flatemaling", "likAvstand": "Lik avstand", "lagreVisningsmal": "Visningsmal", "malFraVisning": "Visningsmal", "brukVisningsmal": "Bruk visningsmal", "slettVisningsmal": "Slett visningsmal", "fjernByggegrop": "Fjern byggegrop", "fjernArmering": "Fjern armering", "settRomfarger": "Farger i rommet", "settRomkrav": "Romkrav", "stottemur": "Støttemur", "gjerde": "Gjerde", "brukBjelkedimensjon": "Ny bjelkedimensjon", "settTegningssprak": "Språk på tegningene", "settLaster": "Laster", "fjernOpplettsverk": "Fjern trevirke i takopplett", "fjernTakstoler": "Fjern takstoler", "fjernBjelkelag": "Fjern bjelkelag", "lekter": "Sløyfer og lekter", "settRammeverk": "Stenderverk og sperrer", "fjernLekter": "Fjern lekter", "fjernSperrer": "Fjern sperrer", "fjernStenderverk": "Fjern stenderverk", "fjernTakutstyr": "Fjern takutstyr", "garderoberad": "Garderoberad", "innredning": "Innredning", "endreInnredning": "Endre innredning", "settDesignalternativer": "Designalternativer", "velgDesignalternativ": "Velg designalternativ", "leggIDesignalternativ": "Legg i designalternativ", "settLayoutMaster": "Masterark for ark", "settLinjetype": "Linjetype", "kantbord": "Vindskier", "fjernKantbord": "Fjern vindskier", "fjernAttikk": "Fjern attikk", "trapperekkverk": "Rekkverk på trapp", "fjernTrapperekkverk": "Fjern trapperekkverk", "solceller": "Solceller", "fjernSolceller": "Fjern solceller", "skorstein": "Pipe", "endreSkorstein": "Endre pipe", "fjernTakrenner": "Fjern takrenner", "settEgenskapsdefinisjoner": "Egenskapsbehandler", "settEgenEgenskap": "Egen egenskap", "skraaVegg": "Skrå vegg", "endreSkraaVegg": "Endre skrå vegg", "spiraltrapp": "Spiraltrapp", "endreGlassfasade": "Endre glassfasade", "sproyte": "Overfør innstillinger", "forlengLinje": "Forleng linje", "eksploder": "Del opp i 2D", "endreKantradius": "Radius på kant", "skaler": "Skaler", "fallMotSluk": "Fall mot sluk", "endreFall": "Endre fall", "lagreKompleksProfil": "Lagre profil", "slettKompleksProfil": "Slett profil", "kompleksElement": "Del med kompleks profil", "byttKompleksProfil": "Bytt profil", "innvendigOppriss": "Innvendig oppriss", "endreSkall": "Endre skall", "aksesystem": "Aksesystem", "trekkFra": "Trekk fra (bolsk)", "snittFormer": "Snitt av former", "slaaSammen": "Slå sammen former", "fjernOperasjoner": "Fjern bolske operasjoner", "morph": "Morph", "endreMorph": "Endre morph", "tilMorph": "Gjør om til morph", "nyParamtype": "Ny type", "endreParamtype": "Endre type", "dupliserParamtype": "Dupliser type", "slettParamtype": "Slett type", "settTerrengpunkter": "Høydepunkter", "endreTerrengflate": "Endre terrengflate", "endreVegetasjon": "Endre tre/busk", "etasjeoppsett": "Etasjeinnstillinger", "hjornekasser": "Hjørnekasser", "snuAapning": "Snu dør/vindu", "fjernHjornekasser": "Fjern hjørnekasser", "automaalUtvendig": "Automatisk målsetting", "automaalInnvendig": "Innvendig målsetting", "dupliserType": "Dupliser type", "slettType": "Slett type", "endreUtsparing": "Endre utsparing", "settMaalstil": "Målestil", "settNokkelnotater": "Nøkkelnotater",
    "avrundHjorner": "Avrund hjørner", "avrundVegghjorne": "Avrund vegghjørne", "trimLinje": "Trim", "hjornevindu": "Hjørnevindu", "bjelkehull": "Hull i bjelke", "buetBjelke": "Buet bjelke", "settMarkorer": "Markørtype", "nyttArbeidsark": "Nytt arbeidsark", "endreArbeidsark": "Endre arbeidsark", "slettArbeidsark": "Slett arbeidsark", "juster": "Juster", "fordel": "Fordel", "las": "Lås", "byttType": "Bytt type",
    "endreAapning": "Endre åpning", "endreTak": "Endre tak", "endreTrapp": "Endre trapp", "endreRekkverk": "Endre rekkverk",
    "endreRom": "Endre rom", "endreSone": "Endre sone", "endreEtasje": "Endre etasje", "nyEtasje": "Ny etasje",
    "norskeEtasjenavn": "Etasjenavn", "settFelt": "Endre egenskap", "navn": "Endre navn", "settOverflater": "Overflater",
    "settMaterialegenskaper": "Materialegenskaper", "settMmi": "MMI", "settStatus": "Renoveringsstatus", "lagType": "Ny type",
    "sammeType": "Samme type", "gruppeAv": "Grupper", "opphevGruppe": "Opphev gruppe", "losriv": "Løsriv",
    "nummerer": "Nummerer", "nummererRom": "Nummerer rom", "flyttTilLag": "Flytt til lag", "settLaginnstilling": "Laginnstilling",
    "bruksenhet": "Bruksenhet", "slettBruksenhet": "Slett bruksenhet", "trappehull": "Trappehull", "trekkInnDekke": "Trekk inn dekke",
    "elpunkt": "Elektropunkt", "kabel": "Kabel", "ventil": "Ventil", "kanal": "Kanal", "aggregat": "Aggregat",
    "situasjonselement": "Situasjonsplan", "plasserModul": "Modul", "lagModul": "Modul", "leggTilModul": "Modul",
    "lagKurs": "Kurs", "endreKurs": "Kurs", "slettKurs": "Kurs", "tilKurs": "Kurs", "importer": "Import",
    "settProsjektinfo": "Prosjektinfo", "nyttSnitt": "Snitt/fasade", "lagreSnittdetalj": "Detalj", "slettSnittdetalj": "Slett detalj",
    "lagreVisning": "Visning", "slettVisning": "Slett visning", "lagBelegg": "Belegg",
}


class Steg(set):
    """Et angresteg: settet med berørte GlobalId, pluss navnet på handlingen."""
    def __init__(self, ider=(), navn="Endring"):
        super().__init__(ider)
        self.navn = navn


class Historikk:
    def _stegnavn(self):
        k = getattr(self, "_kommando", None)
        return STEGNAVN.get(k, "Endring")

    def historikk(self):
        """Angre-stegene fra eldst til nyest, og stegene som kan gjøres om (nærmeste først)."""
        navn = lambda s: getattr(s, "navn", "Endring")
        return {"angre": [navn(s) for s in self.angre], "gjorOm": [navn(s) for s in reversed(self.gjor_om)]}

    def angre_til(self, antall):
        """Angrer de siste `antall` stegene (negativt tall: gjør om så mange)."""
        try:
            antall = int(antall or 0)
        except (TypeError, ValueError):
            raise ValueError("Antall steg må være et heltall.")
        berort = set()
        if antall > 0:
            if antall > len(self.angre):
                raise ValueError("Det er ikke så mange steg å angre.")
            for _ in range(antall):
                berort |= set(self.angre_en())
        elif antall < 0:
            if -antall > len(self.gjor_om):
                raise ValueError("Det er ikke så mange steg å gjøre om.")
            for _ in range(-antall):
                berort |= set(self.gjor_om_en())
        return list(berort)
