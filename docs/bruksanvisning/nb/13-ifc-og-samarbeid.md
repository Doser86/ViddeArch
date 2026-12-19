# IFC, import og samarbeid

## IFC
Prosjektet lagres som IFC. **Fil → Åpne IFC fra annet program og konverter …** gjør modeller fra andre program om til redigerbare deler. **IFC-sjekk og reparasjon** viser feil og retter det som kan rettes automatisk. IDS-krav kan sjekkes, og BCF-saker leses og skrives.

## IFC-kvalitet – veien til en god IFC-modell
**IFC-kvalitet** (i Fil-menyen og øverst i Veileder-fanen) er en sjekkliste i sju steg: **Grunnlag**, **Struktur og etasjer**, **Typer og materialer**, **Klassifisering**, **Egenskaper**, **Rom og arealer** og **Geometri og IFC-fil**. Hvert punkt sier hva som mangler og hvorfor det betyr noe for de andre fagene, med **Vis** for delene det gjelder og **Rett automatisk** der det kan rettes sikkert (for eksempel utvendige vegger etter ytterkanten og bærende søyler og bjelker). Prosenten øker etter hvert, og når alt er grønt, står det **Klar for IFC**. Det siste steget tar med funnene fra **IFC-sjekk og reparasjon**. Under **Modellen skal brukes av** velger du mottaker – **Alle fag**, **Konstruktør**, **VVS og elektro**, **Entreprenør og kalkyle** eller **Drift og forvaltning (FDV)** – og lista viser bare det den mottakeren trenger, med egne punkter som analytisk modell for konstruktøren, romhøyder for tekniske fag og produktinformasjon for drift. **Lagre rapport …** lagrer sjekklisten som en side som kan skrives ut eller sendes med modellen. Der programmet kan foreslå en retting, står det **Se forslag**: lista viser hva som endres, du huker av det du godtar, og **Bruk de valgte** gjør endringen. Det gjelder prosjekt- og byggnavn og adresse fra prosjektinformasjonen, romkategori ut fra romnavnet (Bad → bad/våtrom, Stue → oppholdsrom og så videre) og bærende på søyler, bjelker, yttervegger og dekker. Innerveggene tar du stilling til selv. **Lag IDS-krav …** lager en IDS-fil med kravene fra mottakerens liste, så mottakeren kan kontrollere modellen selv. **Eksporter IFC for mottaker …** lagrer IFC-fila, IDS-kravene og rapporten side om side, og sier fra først hvis noen punkter ikke er grønne.

## DWG, DXF, PDF og punktsky
**Fil → Vegger fra plantegning (DWG/DXF) …** lager vegger fra en plantegning. DWG og DXF kan brukes som underlag og eksporteres. PDF kan legges inn som underlag. **Fil → Punktsky …** leser LAS, PLY og XYZ/PTS/TXT.

## Referansemodeller
**Fil → Referansemodeller og BCF** legger inn modeller fra andre fag til kontroll og kollisjoner.

## Moduler
**Rediger → Moduler (like leiligheter) …** gjør like enheter om til moduler som oppdateres sammen.

## Samarbeid i samme modell
Flere kan arbeide i samme prosjekt gjennom en felles mappe. Deler reserveres automatisk når du endrer dem. Du sender og henter endringer, ber om deler som andre har reservert, og ser hvem som har hva i farge.

## Eksport
**Fil → Eksporter …** (Ctrl+Shift+E) lagrer IFC, PDF, DXF, DWG, SVG og bilder. **Tegninger til byggesøknad …** samler tegningene som trengs.
