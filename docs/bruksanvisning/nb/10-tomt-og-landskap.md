# Tomt og landskap (LARK)

## Terreng
<!-- verktøy: terreng, terrengpunkt -->
**Terreng** tegnes som et omriss, og **Høydepunkt** gir høyder. **Fil → Terreng fra målepunkter (CSV, XYZ, LandXML) …** lager terrenget fra en punktfil fra landmåler. Tekstfiler kan ha punktnummer, semikolon, tab eller mellomrom og desimalkomma. Kartkoordinater (N/Ø) regnes om til prosjektet når koordinatsystemet er satt. Flaten går gjennom målepunktene.

## Terrengflater og vegetasjon
<!-- verktøy: terrengflate, vegetasjon, vei, grense, nabobygg -->
**Terrengflate** gir plen, grus, asfalt, belegningsstein og annet, planert eller fulgt etter terrenget. **Trær og busker** settes med ett klikk, hekk med to. **Vei**, **Eiendomsgrense** og **Nabobygg** hører til situasjonsplanen.

## Kantstein, mur, gjerde og parkering
<!-- verktøy: kantstein, stottemur, gjerde, parkering, landskap -->
Tegnes punkt for punkt; Enter avslutter.
- **Kantstein** følger terrenget.
- **Støttemur** har terrenget på venstre side av tegneretningen, fast toppkote eller høyde over terreng.
- **Gjerde** med type og høyde.
- **Parkeringsplasser** legges langs kjørebanen med bredde, lengde, side og antall HC-plasser først. Hver plass er et PARKING-rom i IFC med nummer, og HC-plassene får merke i planen. Målene er egne utgangsverdier – kommunens krav gjelder.

## Byggegrop
<!-- verktøy: byggegrop -->
**Byggegrop** (LARK → Analyse) graver ut terrenget under bygget med flat bunn, arbeidsrom og skråning opp til terrenget. Uttaket i m³ tas med i masseberegningen. Geoteknikeren bestemmer skråningene.

## Masseberegning, fall og uteoppholdsareal
<!-- verktøy: masseberegning, fallanalyse, mua, landskapsliste -->
- **Masseberegning** – skjæring og fylling for hver planert flate og byggegropen.
- **Fall og overvann** – fall bort fra bygget langs fasadene, fallpiler og lavpunkter.
- **Uteoppholdsareal (MUA)** – med egne kriterier for minste bredde, største helning og flatetyper.
- **Beplantning og mengder** – planteliste og mengder for flater og linjer.

## Utemøbler og lek
<!-- verktøy: utemobler -->
Biblioteket har piknikbord, sandkasse, huske, sklie, lekehus, grill, sykkelstativ, plantekasse og postkassestativ.

## Høydekurver
Terrenget får høydekurver i situasjonsplanen, beregnet fra terrengflaten selv. **Fil → Høydekurver …** slår dem av og på og velger ekvidistanse (0,25–5 m, standard 0,5 m). Hver femte kurve er tykkere, og hele meter får kotetall.
