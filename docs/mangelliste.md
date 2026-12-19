# ViddeArch – mangelliste (18.12.2026)

Gjennomgang av alle verktøy og kommandoer i programmet mot det som forventes i et fullverdig BIM-program.
Status: ✓ finnes og er testet · ◐ delvis · ☐ mangler · ? finnes, men brukerflyten er ikke sjekket ende til ende.

## 1. Grunnleggende redigering (viktigst – rammer alt annet)
- ✓ (0.15.0) **Velg, endre og slett 2D-elementer:** tekst, linje, bue, skravur, mål, kotemål, etikett, sky og nordpil kan tegnes, men ikke velges, flyttes, endres eller slettes enkeltvis. Slettefunksjonen finnes i motoren, men brukerflaten bruker den ikke.
- ✓ (0.15.0) **Velg, endre og slett situasjonselementer:** eiendomsgrense, nabobygg og vei har samme mangel.
- ◐ (0.15.0/0.18.0) **Hjørnehåndtak på flater:** dekke, rom, himling, sonegrense og tak. ✓ (0.31.0) Terreng og hull i dekker og tak (hullene får egne blå håndtak når dekket er valgt).
- ◐ (0.15.0) **Kanter på flater:** Alt + kanthåndtak forskyver kanten (nabokantene beholder retningen). ✓ (0.48.0) Bue en kant: Shift + midthåndtak, klikk punktet buen skal gå gjennom. ✓ (0.60.0) Radius på buet vegg kan endres i egenskapene (endene står fast). ✓ (0.86.0) Radius på buede kanter i dekker, rom, himlinger og tak (Egenskaper → Buede kanter; endepunktene står fast). ✓ (0.61.0) Forskyv alle kanter.
- ✓ (0.16.0) **Hev/senk valgte deler** (Rediger → Hev/senk, mm).
- ✓ (0.16.0) **Juster og fordel:** venstre/høyre/øvre/nedre kant, midt; lik avstand vannrett/loddrett.
- ✓ (0.16.0) **Avrund og fas hjørner** på flater. ✓ (0.32.0) Vegghjørner: Rediger → Avrund vegghjørne (to vegger kortes inn, buet vegg av samme type settes inn mellom dem).
- ◐ (0.33.0) **Trim** for 2D-linjer: klikk delen som skal bort, kuttes mot linjer, skyer, skravurer og veggflater (vegger har Forleng/kutt og Del vegg). ✓ (0.49.0) Trim av flater: dekker, rom, himlinger og skravurer kuttes langs linjer og veggflater (klikk delen som skal bort).
- ✓ (0.16.0) **Lås deler**: låste deler kan velges og kopieres, men ikke endres, flyttes eller slettes.
- ✓ (0.16.0) **Finn og velg** (Ctrl+F) etter klasse, type, lag, materiale og egenskap.
- ✓ (0.30.0) **Angrehistorikk** som liste: pilen ved Gjør om viser alle steg med navn; klikk et steg for å angre eller gjøre om dit med ett klikk.
- ◐ (0.17.0) Bytt type etter plassering for vegg, dekke, himling, dør, vindu, søyle og bjelke (lag og tykkelse følger; dekket beholder overkant). Dør/vindu: bredde, høyde, brystning og slagretning kan endres. ✓ (0.20.0) Trapp (bredde, høyde, største opptrinn – trinn og 2R+G vises) og rekkverk (høyde) kan endres etter plassering.
- ? Kopier/lim inn mellom etasjer og prosjekter (kopierTilEtasjer finnes i motoren).

## 2. Design-verktøy som mangler
- ✓ (0.19.0) Takvindu i takflaten med åpning gjennom taket (vanlige størrelser, egne mål)
- ✓ (0.45.0) Hjørnevindu: to glassfelt som møtes i hjørnet uten post, veggene åpnes ut i hjørnet (Rediger → Hjørnevindu med to vegger valgt). Egen geometri, 0 kollisjoner.
- ✓ (0.66.0) Fri form. ✓ (0.71.0) Skall: tønnetak/hvelv og kuppel, vegger under følger undersiden.
- ◐ (0.18.0) Valmtak over vilkårlig omriss (L, T, U, kryss, H, skrå) med eget rett skjelett – én takflate per kant, grater og kilerenner. Taket kan endres etter plassering (type, vinkel, tykkelse, utstikk, takfot, hjørnehåndtak). ✓ (0.19.0) Gavl på valgfrie kanter (saltak, halvvalm, gavler på L/T/U). ✓ (0.56.0) Ark (saltak), takopplett (pulttak) og flatt opplett: front med vindu, vanger som følger taket, eget tak med utstikk og åpning i hovedtaket – 0 kollisjoner, 0 valideringsfeil.
- ✓ (0.15.0) Sonegrense
- ✓ (0.74.0) Veggende: fri ende rett, rund eller skrå (5–75°) i egenskapene; formen følger veggen når den flyttes eller endres.
- ✓ (0.46.0) Hull i bjelke (rundt eller firkantet, Rediger → Hull i bjelke) som IFC-åpning. ✓ (0.47.0) Buet bjelke (Bjelke → Geometrimetode → buet; ekte bue i IFC med IfcRevolvedAreaSolid). ✓ (0.83.0) Segmentert bjelke (Bue → Segmentert, antall biter) og hull i buet bjelke (avstand langs buen, radielt gjennom).
- ◐ Vinduer og dører i 3D med karm, ramme og glass (parametrisk). ✓ (0.40.0) Poster og losholt fordeles etter vinduets størrelse (før 300/450 mm faste). ✓ (0.41.0) Sprosser i 3D og IFC (Sprosser: 2 × 2, 3 × 2 …, i vindusverktøyet og på valgt vindu). ✓ (0.42.0) Foring i smygen, innvendig sålbenk, gerikt 12 × 58 og terskel i 3D og IFC (kan slås av per dør/vindu).

## 3. Dokumentasjon
- ✓ (0.20.0) Sirkel og spline som egne tegneverktøy (Linje er polylinje med flere punkter)
- ◐ (0.21.0) Detaljtegning fra plan: detaljramme med nummer og målestokk (1:1–1:20) gir egen tegning med alle sjikt og koter, klippet til rammen. ✓ (0.29.0) Detalj fra snitt og fasade (knappen «Detalj …» og dra en ramme på tegningen). ✓ (0.35.0) Arbeidsark: egne 2D-tegneflater uten modell (Prosjektkartet → Arbeidsark → Nytt arbeidsark; høyreklikk for navn/slett), vises i Tegningsboken og kan legges på ark. ✓ (0.36.0) Materialetiketter: Etikett med innhold «Materiale i sjiktet» viser materialet i sjiktet du peker på, og følger modellen. ◐ (0.22.0) L-hjørner: sjiktene går rundt hjørnet og møtes i gjæringen uten tverrstrek. ◐ (0.23.0) T-skjøter: veggen som møter en annen vegg midt på kuttes mot innsiden av den (før gikk den tvers gjennom ytterveggen ut til fasaden). ✓ (0.34.0) Kjerne-til-kjerne etter sjiktprioritet: innerveggens kjerne går gjennom overflatesjiktene (gips, puss, flis, membran) på veggen den møter, så kjernene møtes. Bruker IFC-feltet Priority når det er satt.
- ✓ (0.44.0) Fasade-verktøy: tegn en linje foran den delen av bygget du vil vise; fasadetegningen kommer under Fasader, med fasademarkør i planen (de fire automatiske fasadene finnes fortsatt). ✓ (0.75.0) Innvendig oppriss med markør: verktøyet «Innvendig oppriss», klikk i et rom (fra veggene, uten romobjekt) – markør med trekant og bokstav mot hver vegg i planen, ett oppriss per vegg under Interiøroppriss. Markøren kan flyttes og slettes.
- ◐ (0.38.0) Tegningstittel kan velges per layout: Standard, Med nummer (sirkel med automatisk tegningsnummer) eller Ingen. ✓ (0.39.0) Snittmarkører i planene, med type som kan velges for prosjektet: ISO 128, bare ender, sirkel. ✓ (0.85.0) Valgbar type for detaljmerker: sirkel, boble med detaljnummer og arknummer eller merkelapp.
- ◐ (0.28.0) Bilde på ark (PNG/JPG/SVG, dras som tegningene, med i PDF). ✓ (0.62.0) 3D-visning rett på arket (knappen «3D-visning» på arket, fra siste 3D-kamera, med skygger). ✓ (0.78.0) Bilde i selve tegningen (verktøyet «Bilde i tegningen»): PNG/JPG/WebP i planen eller på snitt/fasade, med riktig sideforhold, kan flyttes og slettes, kommer med på arket og i PDF.
- ✓ Lister kan redigeres direkte i tabellen (merke, navn, brannklasse, lyd, U-verdi, utvendig) – fantes allerede; feilaktig ført opp som mangel
- ✓ (0.50.0) Nøkkelnotater: egne koder med tekst (Dokument → Nøkkelnotater), etikett med innhold «Nøkkelnotat», og Nøkkelliste i Tegningsboken som kan legges på arket.
- ✓ (0.43.0) Nabobygg (stiplet silhuett med navn og mønehøyde) og eiendomsgrense (strek-prikk) i fasadene; terrenget går ut til tomtegrensen. ✓ (0.57.0) 2D rett på snitt, fasader og oppriss: «Tegn 2D …» på tegningen åpner den i tegneflaten med tegningen som underlag; tekst, etiketter, mål, linjer, skravur og skyer kommer med på arket. ✓ (0.76.0) Etiketter i snitt, fasader og oppriss leser delen fra modellen (navn, type, oppbygging); «Sjikt» i en fasade gir det ytterste materialet (f.eks. Kledning tre 19 mm) og følger endringer.

## 4. Visning
- ✓ (0.21.0) Kamera og lagrede 3D-utsnitt (Vis → Lagre visning)
- ✓ (0.55.0) Snittboks i 3D: Vis → Snittboks i 3D (hele modellen) eller rundt valgte deler; dra de blå håndtakene midt på flatene. ✓ (0.67.0) Fylte kuttflater i materialets farge.
- ✓ (0.37.0) Delvis visning av konstruksjon: «Bare kjerne» (Vis-menyen i plan, «Konstruksjon» på tegningsarket) viser bare kjernesjiktene. ✓ (0.83.0) Buede vegger vises også med bare kjernen.
- ◐ (0.21.0) Lagrede visninger: etasje, kamera, kutthøyde, synlige lag og pennsett, lagret i prosjektfila. ✓ (0.79.0) Målestokk per visning (Vis → Visninger → Målestokk for …) og kobling til ark: lagrede planvisninger ligger blant tegningene og legges på ark med sin egen målestokk og sine egne lag, uavhengig av tegneflaten.

## 3D og visning (0.51.0)

- ✓ Mål i 3D: klikk to punkter på modellen (fester seg til hjørner), viser lengde og høydeforskjell; Esc fjerner.
- ✓ Origo (prosjektets nullpunkt) vises i plan og 3D med X/Y/Z-akser.
- ✓ Vinduer og dører har IFC-stiler: glass gjennomsiktig blått, karm/ramme/sprosser/foring hvite, terskel eik.
- ✓ (0.52.0) 3D-utseende: mønstre etter materiale (stående kledning, takstein, tegl, betong, stålplater, takpapp), glass med refleks, dagslyshimmel med dis, gress på bakken. ☐ Ekte teksturer fra bilder, vurdering på maskin med skjermkort.
- ✓ (0.73.0) Målene fra planen vist i 3D (Vis → Mål fra planen i 3D): linjer og tall på gulvet i hver etasje, skjult bak vegger.

## Feil funnet underveis

- ✓ (0.52.0) Dører, karmer og andre tynne deler ble mørkeblå i 3D (baksidematerialet ble trukket fram foran forsiden).

- ✓ (0.51.0) Lagret visning/kamera ble ikke tegnet før musa ble beveget (settKameraTilstand tegnet ikke på nytt).

- ✓ (0.47.0) Bjelker over kuttplanet ble ikke vist i planen i det hele tatt. Nå vises de stiplet med omrisset sett ovenfra (opp til etasjen over), både på arket og i tegneflaten.

- ✓ (0.43.0) Tekst ytterst i en tegning ble kuttet på arket og i eksporten (yttergrensen regnet bare tekstens startpunkt). Nå regnes tekstens bredde og høyde med.

- ✓ (0.41.0) En speilet dør (slår til den andre siden) snudde tilbake når bredde, høyde eller slagretning ble endret. Nå beholdes speilingen.

- ✓ (0.40.0) Vinduer med to eller tre felt fikk skjeve felt (midtposten 300 mm fra kanten uansett bredde, fra IfcOpenShells standardverdier). Nå deles vinduet i like felt.

- ✓ (0.39.0) Snittlinjene ble ikke vist på plantegningene i det hele tatt (verken på ark eller i tegneflaten). Nå tegnes de etter NS-EN ISO 128-50, og målekjedene legges utenfor markørene.
- ✓ (0.39.0) Verktøylinjen over tegningsarket rullet, så PDF-, DXF- og Publiser-knappene lå skjult. Nå brytes den over to rader.

- ✓ (0.32.0) Buede vegger ble tegnet med sjiktene som en rett stripe langs korden i plan og på tegninger – nå følger sjikt og skravur buen.
- ✓ (0.27.0) Når en del fikk en type, ble delens egen PredefinedType tom (IfcOpenShell flytter den til typen). Programmet leste bare delens egen verdi, så himlinger havnet på laget A-Dekke, søyler laget etter himlingen fikk ikke hull, og gulv på grunn ble ikke med i energiberegningen. Nå leses typen riktig overalt (20 steder).
- ✓ (0.25.0) Vegger under taket gikk opp gjennom taket, og gavlene var åpne. Nå føres veggene under taket automatisk opp til undersiden av taket (også vegger som tegnes etterpå).
- ✓ (0.26.0) Himlingen får hull rundt søyler automatisk (uansett hva som tegnes først).
- ✓ (0.26.0) Dekke tegnet ut til fasaden: veilederen varsler og trekker dekket inn til innsiden av veggene med ett klikk; veggene under går da opp til etasjen over igjen.
- ✓ (0.24.0) Vegger gikk inn i dekket over (etasjeskillet) – volumet ble telt dobbelt og IFC-modellen hadde kollisjoner. Nå stopper veggen under dekket, også når etasjehøyden endres.
- ✓ (0.24.0) Trapp gjennom dekke uten hull: veilederen varsler og lager trappehullet med ett klikk. Et typisk hus (L, T-skjøter, dør, vindu, to dekker, valmtak, trapp) har nå 0 kollisjoner.
- ✓ (0.23.0) En vegg tegnet inn til midten av en annen vegg (T-skjøt) gikk tvers gjennom den andre veggen ut til fasaden, i plan og i 3D. Nå kobles T-skjøter og veggen kuttes mot innsiden.
- ✓ (0.21.0) Sirkel og spline fra verktøylinjen ble ikke lagret (bare via kommando) – rettet og testet med ekte klikk.
- ✓ (0.21.0) Situasjonsplanen var ikke med i Prosjektkartet – lagt til.
- ✓ (0.16.0) «Lagre som favoritt» brukte window.prompt, som ikke virker i Electron – knappen gjorde ingenting. Erstattet med egen dialog.

## 5. Allerede bygget (til sammenligning)
Vegg, glassfasade, søyle, bjelke (profiler), dekke, tak, trapp, rekkverk, dør, vindu, objekt, rampe, himling, terreng,
høydepunkt, hull, rom/sone med kategori, bruksenheter, elektro/VVS, mål, kotemål (assosiativt), tekst, etikett, linje,
bue, skravur, akse, snitt, revisjonssky, nordpil, flytt, kopier, roter, speil, flerkopi, del vegg, forleng/kutt, pipette,
grupper, moduler, lag og lagkombinasjoner, pennsett, grafiske overstyringer, tittelfelt, layoutbok, situasjonsplan,
NS 3940-areal, U-verdier, energi, kollisjonskontroll, BCF, IDS, samarbeid, IFC/DXF/Excel.

## Rekkefølge for retting
1. Velg/endre/slett for alle 2D- og situasjonselementer
2. Hjørne- og kanthåndtak på alle flater
3. Hev/senk, juster/fordel, avrund/fas, lås, finn og velg
4. Endre egenskaper på alt etter plassering (sjekk hver infoboks)
5. Takplan med flere flater og takvindu
6. Detaljtegning, sirkel/polylinje/spline, kamera og lagrede visninger
7. Resten av listen

## Mål, paneler og valg (0.53.0)
- [x] Målelinje kan dras ut/inn etter plassering (håndtak, trykk–dra–slipp eller klikk–flytt–klikk)
- [x] Måltekst kan flyttes langs linjen; målepunktene kan flyttes
- [x] Utseende per mål: endemerke (skråstrek/pil/prikk/sirkel), teksthøyde, enhet (mm/cm/m), desimaler, prefiks/suffiks, hjelpelinjer (korte/helt inn/ingen)
- [x] Målekjeder (Ctrl-klikk flere punkter) med valgfritt totalmål
- [x] Prosjektstandard for nye mål (verktøyinnstillinger og «Bruk som standard»)
- [x] Planvisningen viser målet med de samme streker som tegningen
- [x] Dra-kanter: bredden på verktøylinjen og høyre panel kan endres og huskes
- [x] Grensesnittstørrelse 100–200 % (Vis-menyen); 125 % automatisk på store, uskalerte skjermer
- [x] Velge deler ved å klikke i tegningsvisningen (plan, snitt, fasade) – egenskapene vises til høyre
- [x] Shift-klikk velger med hvilket som helst verktøy; Esc går tilbake til Velg
- [x] «Vis alt» i plan tar med mål og 2D-tegning
- [x] (0.57.0) Tegne 2D direkte på snitt/fasade/oppriss (Tegn 2D …)
- [x] Dra modelldeler direkte i snitt, fasade og oppriss: velg delen, dra den sidelengs eller i høyden (hele cm) (0.70.0)
- [x] (0.58.0) Assosiative mål: punkter på veggens hjørner og på søyler, dører, vinduer, bjelker og dekker følger delen når den flyttes, roteres eller endres
- [x] (0.92.0) Målstil per målestokk: egen stil for detaljer (≤ 1:20) og 1:50 i Mål-verktøyet (endemerke og enhet), resten bruker standarden

## Veggskjøter (0.54.0)
- [x] Hjørner bygges som butt-skjøt, ikke gjæring: én vegg går gjennom, den andre butter (3D og IFC-geometri)
- [x] Sjiktene i hjørnet i plan: kledning/vindsperre/utvendig isolasjon går rundt, kjernene møtes, innvendige plater butter
- [x] «Bytt gjennomgående vegg i hjørnet» (hurtigmeny og Rediger)
- [x] Eldre filer med gjærede hjørner rettes ved åpning
- [x] Statuslinjen: koordinater og tall med fast bredde
- [x] (0.63.0) Sjikt i 3D: vegger, dekker, tak og himlinger med lagoppbygging deles i ekte sjikt med hvert sitt materiale; kledningen går rundt hjørnet og rundt frie veggender
- [x] Hjørnebord/utvendig hjørnelist som eget valg

## Redigering og åpninger (0.55.0)
- [x] Multipliser (Ctrl+U, Rediger og hurtigmeny): i rekke med fast avstand, fordelt over en strekning, eller rundt et punkt (polar, hel sirkel fordeles riktig)
- [x] Kopiering av vegger tar med dører, vinduer og åpninger (før fulgte de ikke med)
- [x] Utsparing i vegg (nytt verktøy): rektangulær eller rund gjennomføring, eller nisje med valgt dybde fra inn- eller utsiden – IfcOpeningElement OPENING/RECESS
- [x] Utsparinger vises som gjennomsiktige bokser og kan velges, flyttes og slettes
- [x] (0.58.0) Endre form, mål, underkant og type (gjennomgående/nisje) på en valgt utsparing
- [x] Utsparinger og nisjer som ikke treffes av kuttplanet vises med kryss i planen (stiplet under, strek-prikk over) (0.70.1)

## Tak og grupper (0.56.0)
- [x] Takopplett-verktøy: klikk på takflaten, velg saltak (ark), pulttak eller flatt, bredde, fronthøyde, vinkel, utstikk og vindu
- [x] Klikk på en del i en gruppe velger hele gruppen (takopplett, egne grupper); Alt-klikk velger bare delen
- [x] (0.59.0) Endre takopplett etter plassering (taktype, bredde, fronthøyde, vinkel, utstikk, vindu); sletting av én del sletter hele opplettet med åpningen i taket, og kan angres
- [x] Takopplett på valmtak (testet på alle fire takflater). [ ] Takopplett som går over en grat (flere takflater)

## Sol, skygge og flater (0.61.0)
- [x] Sol og skygge (Vis-menyen): dato (snarveier for jevndøgn, sankthans, vintersolverv), klokkeslett, bredde-/lengdegrad (lagres i prosjektet og som IfcSite RefLatitude/RefLongitude), sann nord fra prosjektinformasjonen
- [x] Skyggediagram: lagrer bilder av 3D-visningen for valgte klokkeslett
- [x] Forskyv alle kanter på dekker, rom, himlinger, tak og terreng (hurtigmeny)
- [x] (0.81.0) Skyggediagram sett ovenfra (Vis → Skyggediagram på ark …): skyggene på bakken for valgte klokkeslett, i hver sin farge, med fotavtrykk og nordpil; legges på ark som andre tegninger.

## Feil funnet underveis (0.63.0)
- ✓ Utsiden av vegger kunne vises med innvendig materiale (gips) og innsiden med kledning i 3D – fargen ble valgt etter flatens retning, ikke hvor sjiktet ligger. Nå bestemmes materialet av sjiktets plassering.

## Typer, verktøylinje, prosjektfil og eksport (0.64.0)
- [x] Typer og sjikt (Design-menyen og fra typevelgeren): lag, endre, dupliser og slett egne typer for vegger, dekker og tak; sjikt fra materialbiblioteket, rekkefølge, tykkelse, forhåndsvisning; endringer slår gjennom på alle deler av typen
- [x] Ferdige typer med forhåndsbilder for tak (7, med sjikt), glassfasade, trapp og rekkverk; ekte IFC-typer (IfcRoofType, IfcStairType, IfcRailingType, IfcCurtainWallType)
- [x] Forhåndsbilder i typevelgeren også for dører og vinduer
- [x] Tak viser sjiktene i 3D (taktekking oppå, gips under, sperrer i kanten)
- [x] Rekkverk: spiler, glassfelt eller håndløper alene; stål eller tre. Trapp: tre, betong eller stål
- [x] Verktøylinjen i kategorier som kan foldes sammen, to kolonner når den er bred
- [x] Høyre panel: fanene får plass (tallet på Veileder kuttes ikke), tomme grupper viser hva som mangler
- [x] Egne typer for søyler, bjelker, dører og vinduer i typebehandleren
- [x] Egne objekter (bibliotekdeler) laget fra modellen
- [x] Innstillinger for delen (Ctrl+T, dobbeltklikk, høyreklikk): høyder (underkant/overkant/høyde), type, sjikt og egenskaper samlet i én boks
- [x] Trær, busker og hekker (løvtre, bjørk, gran, furu, frukttre, busk, hekk) som står på terrenget, med symbol i plan og situasjonsplan
- [x] Terrengflater: gress, kunstgress, grus, sand, asfalt, belegningsstein, fjell i dagen og vann – følger terrenget eller planeres i valgt høyde
- [x] Eget prosjektformat .vidarch (modell, innstillinger, referanser og miniatyr i én fil; trygg lagring med sikkerhetskopi .bak). IFC eksporteres
- [x] Eksport: IFC, glTF (.glb), OBJ, STL, USDZ og illustrasjonsbilder fra 3D (HD, 4K, A3/A4 300 dpi)
- [x] Automatisk målsetting rundt bygget (åpninger, sprang, totalmål) og innvendig målkjede gjennom rommene; målene følger veggene
- [x] Hjørnekasser på utvendige hjørner (overlappende bord, lik synlig bredde) og hjørnelister innvendig
- [x] Etasjeinnstillinger: bygg opp etasjene selv – sett inn over/under, slett, navn, høyder og kote på nederste; innholdet følger med når koter endres
- [x] Nytt prosjekt: velg antall etasjer, etasjehøyde, kjeller og loft
- [x] Snu vegger (sjiktene bytter side, dører og vinduer følger med, hjørnene beholdes), dører og vinduer (inn/ut og hengselside) – også mens en tegner (F / Shift+F)
- [x] Revisjoner per ark: alle ark, ark med revisjonssky eller valgte ark; tittelfeltet får arkets siste revisjon
- [x] Søk etter funksjon (Ctrl+K), også med vanlige ord som «flippe», «etg», «dimensjon»
- [x] Elektro med symbolbilder, ferdige kanal-, rør- og ventiltyper for VVS
- [x] Hjørnekasser og terrengflater i lister og mengder (lengde, areal)
- [x] Høydepunkter i terrenget redigeres i innstillingsboksen

## Etasjer, terreng og snitt (0.65.0)
- [x] Spøkelsesetasje: etasjen under eller over vises som stiplede konturer i planen, med festepunkter (hjørner, midtpunkter, kanter)
- [x] Lukkede snittflater i 3D: snittboksen fyller snittet i delenes farger (også hvert sjikt i vegger og dekker)
- [x] Høydepunktene i terrenget redigeres i innstillingsboksen; terrengflater, trær og busker følger terrenget når det endres
- [x] Terrengflater og vegetasjon kan endres etterpå (type, planert høyde, art, høyde, krone)
- [x] Egne typer for dører, vinduer og søyler i typebehandleren; endringer oppdaterer alle deler av typen
- [x] Hjørnekasser (løpemeter, NS 3451 235/245) og terrengflater (areal i plan og langs terrenget, 71/76/77) i mengdelistene
- [x] Raskere terreng: trekantnett lagres kompakt (IfcTriangulatedFaceSet), høydeoppslag gjenbrukes – fra 30 s til 1 s ved endring
- [x] Egne typer for bjelker
- [x] Egne objekter (bibliotekdeler) laget fra modellen
- [x] Morph / fri modellering

## Morph og egne objekter (0.66.0)
- [x] Morph (fri form): tegn et omriss, velg høyde, underkant og materiale; høyden endres etterpå i innstillingene (Ctrl+T)
- [x] Gjør om til morph: fryser formen til en hvilken som helst del til en fri form (høyreklikk)
- [x] Egne objekter: lagre utvalget som objekt i Mitt bibliotek (høyreklikk eller Design-menyen) og sett det inn igjen med Objekt-verktøyet, også i andre prosjekter
- [x] Morph i mengdelistene (volum, overflate, høyde)
- [x] Dra-kanten mellom panelene lyser ikke lenger etter at du har dratt; rullefeltet i verktøylinjen vises bare når musen er over
- [x] Bjelketyper: dekkes av profilbiblioteket og favoritter (★) i Bjelke-verktøyet
- [x] Morph og terrengflater: dra hjørner og kanter i planen (som dekker)
- [x] Høydehåndtak i 3D: dra toppen av en valgt vegg, søyle eller morph opp eller ned (hele centimeter), høyden vises mens du drar (0.67.0)
- [x] (0.84.0) Morph: skrå toppflater med hjørnehøyder; sideflater trykkes/trekkes med kanthåndtakene i planen (Alt + kant). [x] (0.89.0) Sideflatene trykkes/trekkes direkte i 3D (blå håndtak midt på hver flate når morphen er valgt); toppen med det gule høydehåndtaket.
- [x] Feil: skravuren for byggets fotavtrykk fra situasjonsplanen ble vist inne i bygget i nederste etasje (0.66.1)

## USA-enheter (0.68.0)
- [x] Fil → Enheter: metrisk (mm) eller imperialt (fot og tommer). Mål, målkjeder, koter (EL.), romarealer (sq ft), koordinater og lengden mens du tegner vises i fot og tommer (1/16")
- [x] Lengder kan skrives som 12'6", 12' 6 1/2", 6", 3.5', 10ft, 1,2m eller mm-tall mens du tegner
- [x] Målstilen har også fot og tommer, desimale fot og tommer
- [x] Lengdefeltene i verktøylinjen (bredde, høyde, brystning …) og høydene i innstillingsboksen tar fot og tommer i imperiale prosjekter (0.68.1)
- [x] (0.72.0) Resten av dialogene i fot og tommer
- [x] (0.72.0) Amerikanske målestokker i tittelfeltet. [x] (0.91.0) Regelkontroll i Veilederen med grenseverdier for Norge (TEK17-veiledning) eller USA (IRC): trapper (opptrinn, inntrinn, 2R+G, bredde), rekkverkshøyde, dørbredde, romhøyde og dagslys – valgt etter enhetssystemet.

## Tryllestav, bolske operasjoner og aksesystem (0.69.0)
- [x] Tryllestav: hold mellomrom og klikk – dekke, tak, morph, terrengflate, himling og hull får form etter veggene (inne i rom: innerkant; på yttervegg: ytterkant av bygget)
- [x] Bolske operasjoner (Design-menyen): trekk en operator fra én eller flere deler; hullet følger operatoren når den flyttes; operatoren kan skjules, vises eller slettes; Vis → Vis skjulte operatorer
- [x] Aksesystem (Dokument-menyen): rutenett med tall- og bokstavakser på én gang (I og O hoppes over), med vinkel og utstikk, 3*4800 for like felt
- [x] Romomriss fra innerkant er nå nøyaktig (var 2 mm for lite på hver side)
- [x] Bolske operasjoner: snitt (behold bare overlappet) og slå sammen – gir en ny morph (0.70.1)

## Skall og USA-målestokker (0.71.0–0.72.0)
- ✓ (0.71.0) Skall-verktøy: tønnetak/hvelv (spenn + lengde) og kuppel (sentrum + kant), pilhøyde, tykkelse, fot og materiale kan endres etterpå. Vegger under forlenges og skjæres langs undersiden.
- ✓ (0.72.0) Amerikanske målestokker (1/4" = 1'-0" osv.) i tittelfelt og velgere, grafisk målestokk på arkene (meter eller fot). Alle lengdefelt i verktøy, egenskaper og dialoger (etasjer, automål, hjørnekasser, typer) i fot og tommer i imperiale prosjekter.
- ✓ (0.73.0) Mål fra planen i 3D. ✓ (0.74.0) Veggende rett/rund/skrå. ✓ (0.75.0) Innvendig oppriss med markør.
- ✓ (0.77.0) Komplekse profiler (Profilbehandler, Fil → Komplekse profiler …): tverrsnitt av flere deler med hvert sitt materiale for vegger (med strekkhøyde), bjelker og søyler. Velges i verktøylinjen; endres profilen, oppdateres alle delene. Eksempler: betongvegg med gesims, pusset vegg med sokkel, brystning med lokk, L-profil, limtre med fas.
- ✓ (0.80.0) Fall mot sluk i våtrom (norsk): verktøyet «Fall mot sluk» lager fallgulv med fall mot sluket (minst 1:50 i dusjsonen, minst 1:100 ellers), sluk som IfcWasteTerminal, fallpiler med 1:50/1:100 og høydeforskjell i planen. Fallet kan endres i egenskapene.
- ✓ (0.82.0) Skaler (Rediger → Skaler …): faktor eller prosent; vegger beholder tykkelsen, dører/vinduer beholder størrelsen og flyttes med, dekker/tak/rom får skalert omriss, 2D skaleres, objekter flyttes.
- ✓ (0.84.0) Morph: egen høyde i hvert hjørne av toppflaten (skrå og vridde toppflater), «Flat topp» tilbakestiller; høydeendring skalerer hjørnene.
- ✓ (0.87.0) Linjeverktøyet har geometrimetoder: linje/polylinje, rektangel, rotert rektangel og ellipse. «Del opp i 2D» (Rediger) gjør valgte deler om til 2D-linjer, skravur og tekst slik planen viser dem.
- ✓ (0.88.0) Forleng/kutt virker også på 2D-linjer: klikk nær enden, så linjen eller veggen den skal treffe.
- ✓ (0.90.0) Sprøyte (Rediger → Overfør innstillinger til valgte): velg delene, klikk delen du henter fra – type, vegghøyde og dør-/vindusmål overføres.
- ✓ (0.93.0) Glassfasade kan endres etter plassering: feltbredde, flere losholter, profilbredde og -dybde, og felttype per felt (glass, tett felt, dør i nederste rad) i en klikkbar oversikt. Spesialfeltene (glassfasade, fall, skall, morph, terreng, vegetasjon, buede kanter) vises nå også i sidepanelet, ikke bare i Alle innstillinger.
- ✓ (0.94.0) Spiraltrapp (Trapp → Form → Spiraltrapp): ett klikk for sentrum, radius og dreieretning; trinnene fordeles etter 2R+G på ganglinjen, midtsøyle, spiler og håndløper som følger spiralen, eget plansymbol med ganglinje.
- ✓ (0.95.0) Lister på ark: dørliste, vindusliste og romliste som tegninger (Prosjektkart → Lister og mengder), tegnes fra modellen hver gang og legges på ark som andre tegninger.
- ✓ (0.96.0) Skrå og dobbeltskrå vegger (Vegg → Helning): vinkel fra loddrett, endres etter plassering (tykkelse, høyde, vinkler).
- ✓ (0.97.0) Vendetrinn i L- og U-trapper (Trapp → Hjørne: repos eller 2–4 vendetrinn) – trinnene stråler ut fra det indre hjørnet, antall opptrinn regnes om, og valget kan endres etter plassering.
- ✓ (0.98.0) Egenskapsbehandler (Fil → Egenskapsbehandler …): egne egenskaper med gruppe, type (tekst, tall, ja/nei, liste), beskrivelse og hvilke deler de gjelder; redigeres i sidepanelet og eksporteres som IFC-egenskapssett med gruppens navn. Feilmeldinger med tall og navn oversettes nå også.
- ✓ (0.99.0) Formede vinduer: rundt (koøye), rundbuet og trekant (gavlvindu) – åpningen i veggen følger formen, med karm og glass i IFC.
- ✓ (0.100.0) Takrenner og nedløp (velg taket → Takrenner): renner langs takfoten på saltak, valm, pulttak og L/T-tak, nedløp med svanehals inn til veggen og ned til bakken (ett per renne, to over 12 m). Rennene følger med når taket endres. IFC: IfcPipeSegment GUTTER og RIGIDSEGMENT.
- ✓ (0.101.0) Pipe (Bygningsdeler → Pipe): rektangulær eller rund, tegl, puss eller stål, med røykløp. Står i etasjen og går opp gjennom dekker og tak. Hull lages automatisk, og toppen følger takflaten (standard 0,8 m over) også når taket endres, eller låses til en kote. IFC: IfcChimney.
- ✓ (0.102.0) Flerplanstak: egen takvinkel per kant i valmtak (Egenskaper → Kanter, tomt = takets vinkel), også på L/T/U-former. Takfoten ligger like høyt rundt; tykkelsen regnes riktig for hver flate. Takrenner ligger nå ikke i veien for høydefeltene.
- ✓ (0.103.0) Gulvlister i 3D og IFC: Lister og mengder → Overflater → «Lag gulv, himling og lister» lager listen rundt rommet (tykkelse × høyde fra navnet, f.eks. 12 × 58), avbrutt ved dørene og oppå gulvbelegget, som IfcCovering SKIRTINGBOARD med lengde.
- ✓ (0.104.0) Solcellepaneler på tak (velg taket → Solceller): fyller takflaten som vender mest mot sør (eller valgt flate) med paneler, stående eller liggende, med fri kant og utenom piper og takvinduer. Viser antall og kWp, følger taket når det endres. IFC: IfcSolarDevice SOLARPANEL med NominalPower.
- ✓ (0.105.0) Rekkverk på trapp (velg trappen → Rekkverk på trappen): følger løpene på skrå 900 mm over inntrinnsforkanten, går rundt reposet på yttersiden av svingen (rett, L og U), med spiler (maks 100 mm åpning) eller bare håndløper, i stål eller tre, på én eller begge sider. Følger trappen når den endres. 0 kollisjoner med trinnene.
- ✓ (0.106.0) Automatiske høydemål i fasader og snitt (Tegningsbok → Høydemål): én målekjede med terreng, etasjer, brystning og overkant av vinduer og dører i fasaden nærmest, gesims og møne, pluss totalhøyden. Gjelder hele prosjektet og følger modellen.
- ✓ (0.107.0) Fundament under vegger (Design → Fundament under valgte vegger): ringmur 250 mm langs ytterkanten (lukket omkrets) eller under veggene, ned til valgt dybde under terreng, med såle 500 × 200 mm sentrert under. IFC: IfcWall SOLIDWALL og IfcFooting STRIP_FOOTING, med løpemeter.
- ✓ (0.108.0) Balkong-verktøy (Bygningsdeler → Balkong): tegn omrisset utenfor fasaden. Dekket legges 20 mm under gulvet, og rekkverk (glass, spiler, bare håndløper eller uten) settes langs de frie kantene; kanter mot vegg hoppes over og endene holdes fri av veggen. 0 kollisjoner.
- ✓ (0.108.1) Utvendig vannbrett i aluminium under vinduer i yttervegger, i smygen med 40 mm drypp utenfor veggliv (del av vinduet i IFC, 0 kollisjoner).
- ✓ (0.109.0) Tegningsliste (Prosjektkart → Lister og mengder → Tegningsliste): alle ark med nummer, tittel, arkformat, målestokk og siste revisjon med dato, tegnet fra prosjektet hver gang. Rettet: ark med tegninger krasjet ved visning og PDF siden 0.72.0 (målestokkteksten under tegningene); test lagt til.
- ✓ (0.110.0) Garasjeport (leddport): slagretning «Leddport (garasjeport)» i dørverktøyet og typene 25×21 og 50×21. Karm og liggende seksjoner i 3D, stiplede skinner i planen, IFC OperationType ROLLINGUP.
- ✓ (0.111.0) Skravur med areal: «Vis areal» i skravurverktøyet viser arealet i en ramme midt i skravuren, og det følger formen når den endres.
- ✓ (0.112.0) Attikk på flate tak (velg taket → Attikk): lav vegg langs takkanten med beslag på toppen (standard 400 mm over takflaten), følger taket når det endres. IFC: IfcWall PARAPET.
- ✓ (0.113.0) Forskyv (offset) for 2D: linjer og polylinjer forskyves parallelt (med gjærede hjørner), skravurer og revisjonsskyer vokser eller krymper – også som kopi.
- ✓ (0.114.0) Sjakt (Bygningsdeler → Sjakt): tegn omrisset, og det lages hull i alle dekker og tak fra etasjen opp til valgt etasje (standard: helt opp og gjennom taket). Gulvet i nederste etasje beholdes.
- ✓ (0.115.0) Vindskier og takfotbord (velg taket → Vindskier og takfotbord): bord utenpå alle ytterkanter av taket – takfotbord på vannrette kanter, vindskier på skrå gavlkanter – som dekker takets endeflate. Følger taket når det endres; takrennene ligger fri av bordet.
- ✓ (0.116.0) Regelkontroll: rømningsvindu i soverom (fri åpning, sum høyde + bredde / areal for USA, høyeste brystning), trapper uten rekkverk/håndløper og høyden på trapperekkverk (Norge 900 mm, USA 864 mm). Bare grenseverdier, ikke forskriftstekst.
- ✓ (0.117.0) Rampe med håndløpere: på begge sider i 900 og 700 mm høyde, forlenget 300 mm vannrett i endene, med stolper (universell utforming). På som standard i rampeverktøyet.
- ✓ (0.118.0) Kjøkkenrad (Bygningsdeler → Kjøkkenrad): klikk start og slutt langs veggen; raden fylles med benkeskap 60/40/30, oppvaskkum og komfyr, med overskap og ventilator over. Linjen festes til veggflaten (5 mm luft), og skapene vender inn i rommet. Restmål til tilpasning vises.
- ✓ (0.119.0) Dør- og vinduslister med oppriss: hver rad viser døren/vinduet sett utenfra i riktig forhold, med åpningslinjer mot hengselsiden, inndeling, skyvepil og leddportseksjoner.
- ✓ (0.120.0) Overflatemønster i fasader: vegger med trekledning får stående (eller liggende) kledningslinjer, tegl får skift med forskutte fuger, tak med takstein får vannrette rader. Linjene klippes til fasadeflaten, og dører og vinduer dekker dem.
- ✓ (0.120.1) Rettet: gulvlisten var en hel plate over hele rommet (hullet i ringen manglet) – nå bare listen langs veggene. Rettet: fundamentet ble brutt opp ved dører (åpningene ble tatt med i veggfotavtrykket). Mengder: løpemeter for såle, fotlist, takrenne og nedløp, og Qto-sett for fundament, staver/bord, rør og belegg i IFC.
- ✓ (0.121.0/0.192.0) Takopplett over grat eller møne: lages ikke lenger med feil vanger – du får beskjed om å flytte opplettet inn på én takflate eller gjøre det smalere/lavere. Et vanlig opplett kan ikke gå over en gratflate (taket møter den aldri); meldingen sier nå hvor langt det må flyttes.
- ✓ (0.122.0) Stakittgjerde (rekkverkstypene «Stakittgjerde tre 1000/1200»): stolper hver 1,8 m, to sløyfer og stående bord. Robusthetstesten dekker nå alle nye verktøy fra 0.98–0.121 (feil inndata gir forklaring, ikke krasj).
- ✓ (0.123.0) Takplan (Prosjektkart → Takplan): bygget sett ovenfra med takflater, møne og grater, fallpiler med takvinkel, piper, solceller, takrenner og vindskier, og ytterveggene stiplet under taket. Kan legges på ark.
- ✓ (0.124.0) Carport og pergola (Bygningsdeler): to hjørner gir limtrestolper (hver 3,6 m), dragere 115 × 315 og pulttak, flatt tak, saltak eller pergola med lekter – som én gruppe. Taket måles og legges så det hviler på dragerne (0 kollisjoner).
- ✓ (0.125.0) Romskjema med overflater (til ark): gulv, vegg, himling og list per rom med m² og løpemeter, og sum nederst – fra overflatene i Lister og mengder.
- ✓ (0.126.0) Dør med sidefelt (Dør → Sidefelt): fast glassfelt til venstre, høyre eller begge sider i samme åpning; døren blir smalere. Sidefeltene slettes sammen med døren. 0 kollisjoner.
- ✓ (0.127.0) Festepunkt (hotspot) i Dokument-verktøyene: et punkt som kan festes til, men som ikke kommer med på tegningene. Endepunkter og midtpunkter på 2D-linjer og skravurer kan nå også festes til. Visningsrekkefølge for 2D (Rediger → Legg øverst/nederst).
- ✓ (0.128.0) Tegnforklaring (Lister og mengder → Tegnforklaring, til ark): alle materialer i sjiktene med samme fyll og skravur som i plan og snitt, membraner som linje, og skravurmønstrene brukt i 2D.
- ✓ (0.129.0) Formel-egenskaper i Egenskapsbehandleren: type «Formel» med {lengde}, {arealNetto}, {volum} … og egne tallegenskaper, f.eks. round({arealNetto} * {Pris per m2}). Regnes trygt (ingen kodekjøring), vises i sidepanelet og skrives inn i IFC når prosjektet lagres.
- ✓ (0.130.0) Tekststiler (Dokument → Tekststiler …): navngitte stiler med høyde på arket, fet, kursiv og skrift; velges i tekstverktøyet eller brukes på valgte tekster. Tekster følger stilen når den endres, også i PDF.
- ✓ (0.131.0) Linjetyper (Dokument → Linjetyper …): faste typer (stiplet, lang stiplet, prikket, strek-prikk …) og egne mønstre i mm på arket, og strektykkelse per linje (0,1–1,0 mm). Velges i linje-, bue-, sirkel- og splineverktøyet eller brukes på valgte linjer; kommer med i PDF og i tegnforklaringen.
- ✓ (0.132.0) Attributtbehandler (Dokument → Hent attributter fra prosjekt …): hent tekststiler, linjetyper, lagkombinasjoner, pennsett/grafiske overstyringer, målestil, egne egenskaper, regelsett, tittelfelt og bygningsmaterialer fra en annen .vidarch- eller .ifc-fil. Like navn beholdes, eller erstattes om du krysser av. Kan angres.
- ✓ (0.133.0) Masterark (Tegninger → Masterark …): felles mal for mange ark med arkstørrelse, tittelfelt, stil på tegningstitler, skalastav, logo/bilder og faste tekster med autotekst ({prosjekt}, {ark}, {nummer}, {dato}, {side}, {antall} …). Velg master per ark; endrer du masteren, følger alle arkene med. Nye ark får masteren til arket du står på.
- ✓ (0.134.0) Kamerabane (Render → Kamerabane): kameraene lagres nå i prosjektet (ikke bare på maskinen) og kan gis navn, flyttes i rekkefølge, erstattes og slettes. Banen går mykt gjennom kameraene, kan være lukket, spilles av i sanntid og lagres som video (WebM) i Full HD eller 4K.
- ✓ (0.135.0) Designalternativer (Design → Designalternativer …): sett med alternativer (f.eks. «Kjøkken»: Lukket/Åpent). Flytt eller kopier valgte deler inn i et alternativ; bare det aktive vises i 3D, plan, snitt, fasader, lister og kollisjonskontroll. Hovedmodellen vises alltid.
- ✓ (0.136.0) Dører: dørtype og hengsler (venstre/høyre) velges hver for seg, og «Slår mot markøren / bort fra markøren (F)» når døren plasseres. Etterpå i Egenskaper: samme valg, og «Slår innover/utover» for dører i yttervegger («Snu slagside» i innervegger). Egenskaper som farger og designalternativ følger med når døren/vinduet endres.
- ✓ (0.136.0) Festing til sjiktene i vegger: mål, linjer og andre verktøy kan festes til hver sjiktgrense (kledning, lekter, vindsperre, stender, gips …), ikke bare ytter- og innerflaten.
- ✓ (0.136.0) Farger: Egenskaper → Farger → «Endre farger …» gir hvert materiale på delen egen farge (kledning, takstein/takpapp, karm og ramme, dørblad …), for de valgte delene eller («Alle») for materialet i hele prosjektet. Vises i 3D og render.
- ✓ (0.137.0) Kjøkken, garderobe og bad som ekte deler: benke-, skuffe-, hjørne-, over- og høyskap, oppvaskkum med armatur, oppvaskmaskin, komfyr med induksjonstopp og ovn, kjøl/frys, ovnstårn, ventilator og kjøkkenøy – med sokkel, skrog, fronter med fuger, håndtak og benkeplate. Garderobe (hengslet eller skyvedører) som eget verktøy. Toalett (gulv/vegghengt med trykkplate), servant med og uten skap, speilskap, dusjhjørne og walk-in med glass, sluk og dusjsett, badekar, høyskap bad. Frontfarge, benkeplate, håndtak og mål velges når de tegnes og kan endres etterpå (Egenskaper). Biblioteksobjektene for kjøkken, garderobe og bad lages nå på samme måte.
- ✓ (0.137.0) Tegningsnivå Søknad / Arbeidstegning (Tegninger → Nivå): arbeidstegninger viser alle sjikt med skravur også i 1:100, oppbygging av vegger, dekker og tak med tykkelser i snitt (én etikett per type med pil), høydemål, og dør- og vindusmerker med bredde × høyde og brystning i plan. Tittelfeltet for kontroll og godkjenning velges.
- ✓ (0.138.0) Import av DWG og DXF fra produsenter (Objekt → Importer …): egen DWG-leser (versjonene 2000, 2004, 2010, 2013 og 2018) og DXF. Velg blokker i tegningen; 3D-flater, polyface- og polygonnett og linjer med tykkelse blir formen, 2D-linjene blir plansymbolet som vises i planen. Rene 2D-blokker får omrisset løftet til valgt høyde. Enhet hentes fra fila eller anslås. Kan legges i Mitt bibliotek. Ikke ennå: 3D-solider (ACIS) og DWG 2007–2009.
- ✓ (0.139.0) 3D-solider (ACIS) i DWG fra produsenter: egen leser for SAT (DWG 2000) og SAB/ASM (2004–2018, også det nye lageret i 2013+). Plane flater med hull, sylindre/kjegler, kuler og tori trianguleres; andre flater tilnærmes. Kontrollert mot eksempelfiler i alle versjoner og en sylinder med kjent areal.
- ✓ (0.140.0) Fasader og snitt i farger (Tegninger → Farger): flatene får fargen til materialet som vender mot betrakteren – kledningen på veggene, glass, tak – med fargene satt på delene.
- ✓ (0.140.0) Oppdatering på Linux (.deb): installerer med passordvindu (pkexec); finnes ikke det, åpnes et terminalvindu med sudo. Starter så den nye versjonen og rydder bort nedlastingen. Det som skjer skrives i ~/.config/ViddeArch/oppdatering.log.
- ✓ (0.141.0) Fylltyper (Dokument → Fylltyper …): egne skraveringsmønstre med én eller flere linjefamilier (vinkel, avstand, forskyvning, strek og mellomrom) i mm i virkeligheten eller på arket, med forhåndsvisning. Brukes av Skravur-verktøyet og kan knyttes til bygningsmaterialer (Materialer → Fylltype), så sjiktene i snitt og plan får mønsteret. Faste typer: betong, tre, mur, terreng, fliser, kryss, teglforband, parkett, stiplet og prikker. Materialets farge kan også endres der.
- ✓ (0.142.0) Åpne dører og vinduer i 3D: «Åpen i 3D» i egenskapene til døra/vinduet (0–90°, dører til 120°). Bladet/rammen dreies om hengslene til den siden det slår, og vises slik i 3D og render.
- ✓ (0.142.0) Detaljtegninger av vindu og dør: i detaljerte snitt (sjikt) fylles karm og ramme som tre med skravur, glass i lyseblått og beslag/beslagsplate i metall, i stedet for bare omriss.
- ✓ (0.142.0) Rediger-verktøyene (Flytt, Kopier, Roter, Speil, Del vegg, Pipette, Forleng/kutt, Trim) ligger nå vannrett på en egen linje nederst, over statuslinjen.
- ✓ (0.143.0) Legg til / fjern punkter på en eksisterende målelinje: velg målet → «Legg til punkt» (klikk punktene, Esc avslutter) eller «Fjern punkt». Punktene sorteres langs målelinjen.
- ✓ (0.143.0) «Automatisk målsetting …» også rett i Mål-verktøyets linje (i tillegg til Dokument-menyen).
- ✓ (0.143.0) Spøkelsesetasje (etasjen under) er nå på som standard, så konturen vises og kan festes til når du går til Plan 2.
- ✓ (0.143.0) Rettet krasj (tomt vindu) når et skjult verktøy som «Innvendig målkjede» ble valgt.
- ✓ (0.144.0) Utvendig omramming på dører og vinduer: 21 mm bord rundt utenpå kledningen med beslag over toppbordet (bunnbord under vannbrettet på vinduer). Automatisk 98 mm på yttervegger med trekledning; kan velges 48–148 mm eller Ingen i egenskapene.
- ✓ (0.144.0) Dører, vinduer og glassfasader festes kant mot kant når de plasseres i samme vegg (merket «inntil»), og kan ikke legges over hverandre. Koblede dører/vinduer får ikke gerikt eller omramming mot hverandre.
- ✓ (0.144.0) Forkantbord og vindskier som egne deler: slå hver av/på, velg bordbredde (98–298 mm eller automatisk) og tykkelse. Løpemeter kommer i mengdene.
- ✓ (0.144.0) Paneltyper på kledningen (vegg → Paneltype): liggende og stående dobbeltfals, liggende og stående skyggepanel, lektepanel, tømmermannskledning og liggende faspanel. Profilen bygges i 3D, kuttes rundt dører og vinduer, følger veggen når den endres, og gir kledd areal og løpemeter bord og lekter i mengdene.
- ✓ (0.144.0) Snitt og fasader viser alle sjikt med skravur (også isolasjon) i 1:100 – før bare fra 1:50.
- ✓ (0.144.0) Automatisk målsetting: bla mellom seks forslag med ◀ ▶ og se dem rett i planen (dialogen ligger til høyre). «Behold dette» eller «Avbryt» (fjerner det du prøvde).
- ✓ (0.145.0) Verktøykassa gruppert, alle grupper kan foldes: Velg (pil, markeringsramme), Konstruksjon, Åpninger (med hjørnevindu og omramming), Tak og fasade (vindski, forkantbord, paneltyper, snøfangere, stigetrinn, kassebord, takrenner), Interiør (kjøkken, bad, garderobe, møbler, sanitær, lamper, gulv på dekke), Universell utforming (snusirkel, snurektangel, plass ved WC, fri bredde i dører, terskelfritt, stigning på ramper, sjekk sonene), Dokumentasjon (mål med automatisk målsetting, kote, tekst, etikett, linje, skravur, rom/sone, snitt, fasade, detalj …), Tekniske fag og Annet (objekt, akser, tomt).
- ✓ (0.145.0) Snøfangere langs takfoten (rør på konsoller c/c 900, 1–3 rader, avstand fra takfoten), stigetrinn fra takfoten opp til pipa med plattform på bratte tak, og gesims/kassebord under takutstikket (også under gavlutstikket). Velg taket → Takutstyr.
- ✓ (0.145.0) Plater mellom bjelker (f.eks. bjelkelaget på en balkong): heldekkende plate oppe, nede eller midt, eller kubbing med c/c. Velg bjelkene → Konstruksjon → Plater mellom bjelker.
- ✓ (0.145.0) Gulv oppå dekker: velg dekket → Gulv oppå (parkett, flis, belegg …). Legges mellom veggene, følger dekket og veggene når de endres, og gir areal i mengdene.
- ✓ (0.145.0) Lamper som lyskilder: lysstrøm (lm), fargetemperatur (K), spredning (rundt/ned/spot) og av/på i egenskapene. «Kveld – lamper på» i 3D-vinduet demper dagslyset og tenner lampene; render bruker de samme verdiene.
- ✓ (0.145.0) Mykere 3D: kameraet glir ut når du slipper, og mens det beveges vises en raskere versjon (lavere oppløsning, uten skyggeomregning og AO). Det fine bildet kommer straks det står stille.
- ✓ (0.145.0) Lengde og vinkel kan skrives mens du tegner også rett etter at et felt i verktøylinja er brukt (klikk i tegningen flytter tastaturet dit).
- ✓ (0.145.0) Dører/vinduer som var koblet, får tilbake gerikt og omramming når naboen flyttes eller slettes.
- ✓ (0.145.0) Regelkontroll: terskelfrie dører og stigning på ramper.
- ✓ (0.146.0) Veggene følger taket: endres takvinkel, taktype, tykkelse eller utstikk, eller flyttes taket, føres veggene som var tilpasset taket opp/ned på nytt. Snøfangere, stigetrinn, kassebord, forkantbord og vindskier blir med.
- ✓ (0.146.0) Randsone på plate på mark: L-elementer av EPS langs kanten (300–700 mm høye, 50–200 mm tykke, fot 0–900 mm inn under platen). Velg dekket → Randsone. Følger dekket og gir løpemeter.
- ✓ (0.146.0) Hjelpelinjer (Annet → Hjelpelinje): klikk to punkter, valgfritt med avstand for en parallell linje. Uendelige, stiplede linjer i planen som man fester til, med kryss. Lagres i prosjektet, kommer ikke på tegningene.
- ✓ (0.147.0) Modellvisning: slå av/på innredning og møbler, sanitær, elektro og lamper, ventilasjon og rør, takutstyr, forkantbord/vindskier, kledningsprofil, gulvbelegg/himling, L-elementer, plater mellom bjelker og terreng – i plan, snitt, fasader og 3D. Lagres i prosjektet.
- ✓ (0.148.0) Avstandshjelp: mens du tegner eller plasserer i planen vises avstanden fra markøren til nærmeste kant til høyre, venstre, opp og ned. Slås av/på i Vis → Avstandshjelp.
- ✓ (0.149.0) Oversendelser: velg ark, mottaker, firma, formål (orientering, kommentar, godkjenning, bygging, anbud, søknad) og format. Revisjonen på hvert ark registreres. Oversendelsesbrev som PDF og liste som CSV. Arklista viser når hvert ark sist ble sendt og om det har fått ny revisjon siden.
- ✓ (0.150.0) 3D-dokument på ark: 3D-visninger som legges på et ark husker kameraet. «Oppdater 3D-visninger» tegner alle på nytt fra modellen slik den er nå.
- ✓ (0.151.0) Punktsky som underlag (Fil → Punktsky …): LAS 1.0–1.4 (med farger), PLY (ascii/binær), XYZ, PTS, TXT og CSV leses med egen kode. Vises i 3D med farger; i planen som et snitt rundt kutthøyden som kan festes til. Store skyer tynnes ut til 1,5 millioner punkter. Lagres som referanse i prosjektet. (LAZ og E57 må pakkes ut/lagres som LAS først.)
- ✓ (0.152.0) Analytisk konstruksjonsmodell (Tekniske fag → Analytisk konstruksjonsmodell): bærende søyler og bjelker blir staver i senterlinjen, bærende vegger og dekker skallflater i midtplanet, med knutepunkter og opplager nederst. Lagres i IFC (IfcStructuralAnalysisModel, koblet til de fysiske delene) og vises i 3D (hake «Analytisk modell»).
- ✓ (0.152.0) Takopplett følger hovedtakets faktiske flate: vangene og møtelinjen regnes mot taket der det står (også på valmflater, og utstikket kan gå over en grat). Når opplettet ikke kan stå (vangen går over en grat eller møne), sier meldingen hva som må endres.
- ✓ (0.153.0) Samarbeid: be om deler som andre har reservert («Be om å få dem»), forespørsler til deg med «Gi fra meg» (endringene sendes først) eller «Avslå», meldinger mellom deltakerne, og hver deltaker får sin farge i modellen («Hvem har hva»). Samarbeid-knappen viser antall ventende forespørsler.
- ✓ (0.154.0) DWG 2007 leses nå også med egen kode: Reed–Solomon-flettede sider og R2007-komprimering etter ODA-spesifikasjonen. Testet mot 19 DWG 2007-filer og sammenlignet med samme tegning lagret som DWG 2004 (likt innhold).
- ✓ (0.155.0) Torvtak og sedumtak: nye taktyper (torvtak, sedumtak skrått og flatt, intensivt grønt tak) med drensmatte, rotsperre, vekstmedium og vannmettet egenvekt (kN/m²). Torvlist med torvtakkroker langs takfoten (følger med når taket endres). Regelkontroll for helning: torvtak under 20° eller over 30° og sedumtak over 15° (vanlige produsentverdier). Snitt gjennom tak viser nå alle sjikt, som følger hvert takplan over mønet. Taktypen beholdes når takvinkelen endres.
- ✓ (0.155.1) Byggingen på GitHub bruker nå Electron direkte fra vår egen kopi (electronDist), og kobler seg ikke lenger til github.com under pakkingen. 0.155.0-byggingen feilet fordi GitHub nektet den tilkoblingen.
- ✓ (0.156.0) Stenderverk i vegger (Konstruksjon → Stenderverk, eller i egenskapene til veggen): bunnsvill (brutt i dører), toppsvill, stendere c/c fra veggstart, og rundt åpninger karmstendere, dobbeltstendere, overligger, losholt og kortstendere, med 10 mm klaring i råhullet. Dimensjonen kommer fra bindingsverkssjiktet i veggtypen. Hver del er et IfcMember i et IfcElementAssembly med lengde, og stenderverket bygges på nytt når veggen, dørene eller vinduene endres. Modellvisning kan skjule veggene for å se stenderverket. Torvlist ligger også i paletten under Tak og fasade.
- ✓ (0.157.0) Sperrer i tak (Tak og fasade → Sperrer, eller i egenskapene til taket): sperrer c/c langs hvert takplan, kappet mot omrisset og mot mønet, vekslinger over og under takvinduer og piper, og hele vekslingssperrer på hver side av hullet. Dimensjonen kommer fra sperresjiktet i taktypen; flate tak får bjelker i korteste retning. Sperrene følger med når taket endres og fjernes med taket. Modellvisning kan skjule takene for å se sperrene.
- ✓ (0.158.0) Kappliste for trevirke (Dokument → Kappliste for trevirke …): alle stykker fra stenderverk og sperrer gruppert på dimensjon, del og kappmål, med bestillingsforslag i handelslengder 1,8–5,7 m (4 mm sagsnitt, minst mulig svinn) og CSV-eksport. Dobbeltstendere ved dører står nå på bunnsvillen.
- ✓ (0.159.0) Sløyfer og lekter på tak (Tak og fasade → Sløyfer og lekter, eller i egenskapene til taket): sløyfer langs sperrene og lekter på tvers i lektesjiktet (72 mm = 36 + 36), lekteavstand etter taktekkingen (f.eks. c/c 350 for takstein). Følger med når taket endres, og kommer med i kapplista.
- ✓ (0.160.0) Stenderverk kommer automatisk i alle nye vegger med bindingsverk, og sperrer i nye tak med sperresjikt (Vis → Stenderverk og sperrer automatisk). Fjerner du det i en vegg eller et tak, kommer det ikke tilbake av seg selv. Stenderverket følger nå skrå vegger (gavler tilpasset taket) med skrå toppsviller. I 3D vises stenderverk/sperrer/lekter som én del per vegg eller tak (raskere), i plan og snitt er de skjult til du slår på Vis → Vis stenderverk og sperrer i plan og snitt. Verktøykassa til venstre er nå en liste (ikon og navn på én linje, foldbare grupper; Vis → Verktøykasse som liste for å bytte tilbake). Ny knapp Elementer øverst i verktøykassa: alle vegg-, dekke-, tak-, dør-, vindus-, søyle-, rekkverk-, glassfasade- og trappetyper i ett vindu med søk, forhåndsbilde og sjikt, Bruk i tegningen, Rediger, Dupliser/Lag egen kopi, Ny, og egne grupper (lagres for brukeren på tvers av prosjekter). Rettet: lengder på stendere og sperrer lagres nå som ekte IFC-mengder, og deltypene følger IFC4 (angre/gjør om etter stenderverk med overligger kunne feile).
- ✓ (0.161.0) Bjelkelag i dekker (automatisk i dekker med bjelkelag, eller Konstruksjon → Bjelkelag): bjelker c/c i korteste spennretning, randbord langs endene, vekslingsbjelker og vekslinger rundt trappehull og andre hull. Sperrer på valmtak kappes nå mot gradene, og gradsperrer, mønebord og kilerennesperrer legges inn der takflatene møtes. Alt kommer med i kapplista.
- ✓ (0.162.0) Elementtegning for vegg (PDF fra egenskapene til veggen): oppriss av stenderverket i passende målestokk med målkjede for stenderne, totalmål, høyde, åpninger med mål og kappliste for veggen. Overliggerhøyden følger nå bredden på åpningen (148/198/223/248, limtre over 2,6 m – veiledende, kontroller med statiker).
- ✓ (0.163.0) Plater i kapplista: gips, brannplater, våtromsplater, OSB, kryssfiner, sponplater og vindtette plater fra vegg- og dekketypene, regnet i handelsmål (1200 × 2400/2700/3000, gulvspon 600 × 2400) med netto/brutto areal og svinn, også i CSV.
- ✓ (0.164.0) Stenderverk i hjørner og T-kryss: stenderverket stopper der veggen faktisk har stendersjiktet (ingen kollisjon mellom to vegger i hjørnet), og veggen som går gjennom får hjørnestendere (spikerslag for innvendige plater) der andre vegger møter den. Naboveggene bygges om når en vegg legges til eller flyttes.
- ✓ (0.165.0) Plateinndeling på elementtegningen: skjøtene for de innvendige platene (1200 mm fra veggstart) vises grønt stiplet, og rødt der en skjøt ikke treffer en stender – med antall i teksten nederst.
- ✓ (0.166.0) Spikerslag i stenderverket: bak alt som henger på veggen (overskap, ventilator, vegghengt WC og servant, TV-benk på vegg …) legges liggende kubbing 48 mm mellom stenderne i over- og underkant, automatisk når innredningen tegnes eller flyttes. Med i elementtegningen og kapplista.
- ✓ (0.167.0) W-takstoler på saltak (Tak og fasade → Takstoler, eller «Bruk takstoler i stedet for sperrer» i egenskapene til taket): overgurt langs begge takflatene, undergurt mellom vegglinjene og fire diagonaler i W, c/c 600/900/1200. Følger taket og kommer med i kapplista (veiledende – dimensjoneres av leverandøren). Raskere stenderverk i prosjekter med mange møbler.
- ✓ (0.167.1) Elementer-vinduet: Rediger åpner typeredigeringen over vinduet (ikke bak), sjiktlista får ikke lenger vannrett rullefelt, «Ny type …».
- ✓ (0.168.0) Stendere og sviller i plan og snitt (Vis → Vis stenderverk og sperrer i plan og snitt): tegnes nå over veggsjiktene som treflate med kryss for gjennomskåret virke (før ble de dekket av sjiktfyllet).
- ✓ (0.168.1) Snitt: sperrer, bjelker, stendere og sviller som kuttes tegnes over sjiktene i tak, dekker og vegger (treflate med kryss).
- ✓ (0.168.2) Raskere stenderverk i store prosjekter: veggakser og former huskes mens stenderverket oppdateres (ca. 0,15–0,25 s per ny vegg med 150 vegger i prosjektet).
- ✓ (0.169.0) Sperrer i vinkelhus (L-formet valmtak og saltak): parallelle takflater i ulik høyde blandes ikke lenger sammen (før manglet sperrene på to av flatene), kilerennesperre der flatene møtes innover, og møne/grad skilles fra kilerenne ved å se om naboflaten ligger over eller under.
- ✓ (0.170.0) Regelkontroll for bjelkespenn: bjelkelag med lengre spenn enn ca. 20 × bjelkehøyden (c/c 600, justert for annen c/c) varsles – tommelfingerregel, kontroller med spenntabell eller statiker.
- ✓ (0.171.0) Sløyfer og lekter kommer automatisk på nye tak med lektesjikt, med lekteavstand etter tekkingen (takstein 350, skifer 300, stålplater/shingel 600). Fjernes de, kommer de ikke tilbake av seg selv.
- ✓ (0.172.0) Elementtegninger for alle vegger i én PDF (Dokument → Elementtegninger for alle vegger): én side per vegg med stenderverk, nummerert V1, V2 … etter etasje og plassering.
- ✓ (0.173.0) Lekter i vegger: utvendige lekter i luftespalten (stående over stenderne for liggende kledning, liggende c/c 600 for stående kledning – følger paneltypen), installasjonslekter liggende c/c 600 i installasjonssjiktet, avbrutt i åpninger og med lekter rundt åpningene. Kommer automatisk med stenderverket, vises stiplet på elementtegningen og er med i kapplista. Stendersjiktet velges nå som det tykkeste rammeverkssjiktet (ikke det første).
- ✓ (0.174.0) Elementnumre V1, V2 … ved veggene i planen når stenderverket vises (Vis → Vis stenderverk og sperrer i plan og snitt), de samme som på elementtegningene.
- ✓ (0.175.0) Isolasjon i kapplista: mineralull mellom stendere, bjelker og sperrer per tykkelse, netto m² fratrukket virket og antall plater 565 × 1170 (+5 % kapp), også i CSV.
- ✓ (0.176.0) Himlingslekter (lekter eller lydbøyler) på tvers av bjelkene under bjelkelaget, fra sjiktet i dekketypen (f.eks. etasjeskille med lydhimling). Med i kapplista.
- ✓ (0.176.1) Takstoler: overgurten trekkes inn ved takfoten så hjørnet ikke stikker ut av takkanten.
- ✓ (0.177.0) Kapplista til Excel (.xlsx) med egne ark for kappliste, bestilling i handelslengder, plater og isolasjon – laget med vår egen Excel-skriver.
- ✓ (0.178.0) Bjelkelag: «Snu spennretningen» i egenskapene til dekket – bjelkene kan gå den lange veien når de skal ligge på andre opplegg. Valget huskes når dekket endres.
- ✓ (0.179.0) Bjelkelagsplan og sperreplan (PDF fra egenskapene til dekket eller taket): delene sett ovenfra i passende målestokk med målkjede mellom bjelkene/sperrene, vekslinger og grader markert, himlingslekter stiplet, og kappliste.
- ✓ (0.180.0) Vis → Bygg alt trevirke på nytt (stenderverk, bjelkelag, sperrer, takstoler og lekter i hele prosjektet, ett angresteg). Gradsperrer (dobbel bredde) og mønebord får riktig dimensjon i kapplista.
- ✓ (0.181.0) Regelkontrollen varsler lange sperrer for dimensjonen (tommelfingerregel ca. 22 × sperrehøyden ved c/c 600), på fire språk.
- ✓ (0.182.0) Regelkontrollen varsler høye stendere i bærevegger og yttervegger (tommelfingerregel ca. 30 × stenderdybden). Vanlige innervegger varsles ikke.
- ✓ (0.183.0) Kapplista viser volum (m³) og vekt (kg, anslag 450 kg/m³) per dimensjon og summert, også i CSV og Excel.
- ✓ (0.184.0) Elementtegningen viser anslått vekt på veggelementet (alle sjikt med stendere og isolasjon), til kranløft og transport.
- ✓ (0.185.0) Elementliste: alle veggelementer (V1, V2 …) med type, etasje, lengde, høyde og anslått vekt i kapplista og som eget ark i Excel – til montasjeplan og kranløft.
- ✓ (0.186.0) Elementskjøter: «Største elementlengde» (2,4–12 m) deler lange vegger i prefab-elementer med endestendere og delte sviller, aldri i en åpning. Skjøtene vises rødt på elementtegningen, og elementlista får V3-1, V3-2 … med lengde og vekt per element.
- ✓ (0.186.1) Elementskjøt like ved et vindu kolliderte med karmstenderen – skjøten holder nå minst 3,5 stenderbredder avstand fra åpningen (testet: ingen stendere overlapper). Merkelappene for dør/vindu på elementtegningen ligger over stenderne med hvit kant.
- ✓ (0.187.0) Montasjeplan (Dokument → Montasjeplan for veggelementer): én side per etasje med elementene sett ovenfra, nummer (V1-1 …), røde elementskjøter og liste med lengde, høyde og vekt, pluss tyngste element.
- ✓ (0.187.1) Liggende lekter (installasjonslekter og utvendige lekter for stående kledning) deles også ved elementskjøtene.
- ✓ (0.188.0) Stenderverk i buede vegger: stendere radielt langs buen (c/c målt på stendersenteret), bunn- og toppsvill i korte rette stykker mellom stenderne. Følger ny radius, kommer med i kappliste, elementtegning (brettet ut langs buen) og montasjeplan.
- ✓ (0.189.0) Dører og vinduer i buede vegger: åpningen settes rett (tangentielt) der du klikker langs buen og skjærer gjennom hele krumningen, og stenderverket får karm- og dobbeltstendere, overligger, losholt og kortstendere rundt åpningen.
- ✓ (0.190.0) Lekter i buede vegger: utvendige lekter (stående eller liggende etter kledningen) og installasjonslekter på riktig radius, avbrutt i åpningene med lekter rundt. Dør/vindu i buet vegg kan endres og flyttes langs buen.
- ✓ (0.191.0) Trevirke i takopplett (ark/kvist): stendere, bunn-/topp-/skråsviller i front og vanger, karmstendere, losholt og overligger rundt vinduet, og sperrer i opplettets tak (saltak, pulttak, flatt). Kommer automatisk når hovedtaket har sperrer, følger endringer, fjernes med opplettet og kommer med i kapplista. Hovedtaket får vekslinger rundt hullet.
- ✓ (0.191.1) Sperrene i et ark med saltak står nå parvis med samme c/c regnet fra fronten på begge takflatene (før var rytmen ulik og to sperrer for tett). Testet: trevirket i opplettet går klar av vinduet.
- ✓ (0.191.2) Gavlen over vinduet i et ark får kortstendere over overliggeren (og under losholtet når brystningen gir plass), på c/c-rytmen.
- ✓ (0.192.0) Takopplett for nær en grat: feilmeldingen regner ut og sier hvor langt opplettet må flyttes sidelengs (f.eks. «minst 300 mm») – flyttet så langt går det. Over flere takflater kan et vanlig opplett ikke stå (taket møter aldri grat-flaten), så meldingen er riktig geometri.
- ✓ (0.193.0) N-takstoler på pulttak: overgurt langs takflaten, undergurt, stender i den høye enden, vertikaler og diagonaler i tredjedelene, c/c 1200. Knappen finnes nå også for pulttak.
- ✓ (0.194.0) Bjelkelagssymbol i plan når trevirket vises i 2D: pil i spennretningen med dimensjon og c/c midt på dekket. Elementnumrene står nå på innsiden av veggene, så de ikke kolliderer med målkjedene.
- ✓ (0.195.0) Sperresymbol i plan: én pil per takflate langs sperrene (mot mønet) med dimensjon og c/c, når trevirket vises i 2D.
- ✓ (0.195.1) Sperresymbolet står midt på takflaten (på en hel sperre fra takfot til møne), ikke på en tilfeldig kortsperre ved kanten.
- ✓ (0.196.0) Takstolsymbol i plan: pil langs undergurtene med antall og c/c («8 takstoler c/c 1200»), når trevirket vises i 2D.
- ✓ (0.197.0) Ytelse for trevirke (målt): «Bygg alt trevirke på nytt» for 60 vegger gikk fra 22 s og 2,4 GB minne til 9 s og 0,4 GB. Årsak (bevist): alle stendere delte én IFC-materialkobling, og angreloggen lagret hele lista (tusenvis av deler) for hver stender. Nå får trevirket egne små koblinger, og eldre filer deles opp ved åpning. Endrer du c/c i et materiale, følger stenderverket i veggene med (vegger med egen c/c beholder sin).
- ✓ (0.197.1) Egenskaper for vegger med fri form (f.eks. fronten og vangene i et takopplett) viser ikke lenger tomme felt for lengde, tykkelse og høyde. Sjekket i appen: ark med trevirke og feltet «Trevirke» i egenskapene.
- ✓ (0.197.2) Panelene for stenderverk, sperrer, bjelkelag, lekter, takstoler og trevirke i takopplett: oppsummering og knapper bruker hele bredden (før ble teksten klemt inn i etikettkolonnen og knappen «Elementtegning (PDF)» kuttet). Sjekket med skjermbilde.
- ✓ (0.198.0) Doble stendere: vegger med to stendersjikt (lydvegg 2 × 70 o.l.) får én stenderrad i hvert sjikt med egne sviller. Før fikk bare det tykkeste sjiktet stendere, og det andre ble feilaktig tegnet som installasjonslekter. Panelet viser «2 × 48×70» og summen.
- ✓ (0.199.0) Dobbel bjelke under vegger: står en vegg på et bjelkelag parallelt med bjelkene, legges to bjelker tett inntil hverandre under veggen (bæring og spikerslag). Bjelkelaget bygges om automatisk når veggen legges til, flyttes eller slettes.
- ✓ (0.200.0) Kubbing bak liggende plateskjøter: er veggen høyere enn de lengste platene i veggtypen (f.eks. gips 3000 mm), legges kubbing mellom stenderne i platehøyden, så den vannrette skjøten har virke bak seg. Kommer med i kapplista.
- ✓ (0.201.0) Raftekubbing: kubbing mellom sperrene over vegglinja (takfoten minus utstikket), der sperrene krysser ytterveggen. Kommer med i kapplista.
- ✓ (0.202.0) Hanebjelker (valg i sperrepanelet for saltak): vannrett 48×148 mellom motstående sperrer en tredjedel ned fra mønet, ved siden av sperrene. Sperrene regnes nå fra samme ende på begge takflatene, så de står parvis. Raftekubbing er sjekket på valmtak og går klar av veggene (0 kollisjoner).
- ✓ (0.203.0) Egne priser i kapplista: skriv inn kr/lm per dimensjon (lagres i prosjektet), og bestillingen viser pris per dimensjon (brutto lm × kr/lm) og sum for trevirket – også i Excel. Ingen priser er forhåndsutfylt.
- ✓ (0.203.1) Trevirket i takopplett går ikke lenger inn i hovedtaket: sperrene i opplettets tak og svillene langs vangene kortes inn der de møter hovedtaket (1 cm klaring). Kollisjonskontrollen gir 0 treff mot hovedtaket for saltak, pulttak og flatt opplett.
- ✓ (0.204.0) Elementtegning per element: når veggene er delt i elementer, gir «Elementtegninger for alle vegger» én side per element (V1-1, V1-2 …) med egne mål, kappliste og vekt. Stenderne i delte vegger regnes nå c/c fra hvert elementkant, så plateskjøtene treffer stendere (0 røde skjøter i testen, før 2).
- ✓ (0.204.1) Knappen «Elementtegning (PDF)» på en delt vegg gir én side per element i samme PDF.
- ✓ (0.205.0) Kapplista viser trevirket fordelt på bygningsdel (stenderverk, bjelkelag, sperrer, takstoler, lekter, takopplett): stykker, løpemeter og volum.
- ✓ (0.205.1) Modellvisning satt via kommando (f.eks. fra paletten eller et skript) brukes nå med en gang i 3D, ikke først ved neste etasjebytte. Sjekket i appen: et helt hus med bare trevirket synlig (stenderverk, lydvegg, bjelkelag, sperrer, lekter og ark).
- ✓ (0.205.2) Modellvisning: ny gruppe «Dekker» (skjul dem for å se bjelkelaget), og trevirket i takopplett hører til gruppen med sperrer. De hvite flatene i trevirkebildet var dekket – nå kan bare trevirket vises.
- ✓ (0.206.0) Vis → «Vis bare trevirket»: ett klikk skjuler vegger, dekker, tak og kledning så bare stenderverk, bjelkelag, sperrer og lekter vises (klikk igjen for å vise alt).
- ✓ (0.206.1) Elementtegningen har en egen målkjede for åpningene (rå åpning, fra elementets venstre kant) mellom stenderkjeden og totalmålet. «Vis bare trevirket» er sjekket i appen.
- ✓ (0.206.2) Elementtegningen har en loddrett målkjede til høyre med brystning, overkant av åpningene og veggens høyde.
- ✓ (0.207.0) Bjelke over vegger under dekket: går en vegg under bjelkelaget parallelt med bjelkene og ingen bjelke står over den, legges en ekstra bjelke rett over veggen (spikerslag for himlingen og avstivning av veggtoppen). Følger veggen når den flyttes.
- ✓ (0.208.0) Lekter på taket til takopplett: 36×48 på tvers av sperrene, c/c 350 fra takfoten, når opplettets tak er tykt nok. Ingen kollisjoner med hovedtaket.
- ✓ (0.208.1) Elementskjøtene legges helst i platerytmen (hele 600 mm fra elementkanten), så platene går opp i hvert element – f.eks. 4200 + 6000 + 3800 i en 14 m vegg med vindu, i stedet for 4670 + 6000 + 3330.
- ✓ (0.209.0) Eget elementnummer per vegg (f.eks. «A7») i stenderverk-panelet; brukes i plan, elementtegninger, elementliste og montasjeplan. Dobbelt nummer avvises, tomt felt gir automatisk nummer (V1, V2 …) igjen.
- ✓ (0.209.1) Feltet «Elementnr.» i stenderverk-panelet får plass uten å kuttes (sjekket med skjermbilde).
- ✓ (0.209.2) Ytelse (målt med 100 vegger): elementliste 48,5 s → 0,4 s, kappliste 48,7 s → 1,0 s, montasjeplan 96 s → 2,7 s. Årsak (bevist): oppslaget vegg → stenderverk gikk gjennom alle samlinger for hver vegg, og elementnummeret ble regnet på nytt for hver vegg. Nå brukes en indeks som bygges på nytt når samlingene endres.
- ✓ (0.209.3) Samme indeks brukes for bjelkelag, sperrer, takstoler, lekter og trevirke i takopplett (før gikk hvert oppslag gjennom alle samlinger i prosjektet).
- 0.210.0: Plantegning med trevirke vist i 2D går ~18× raskere (100 vegger: 158 s → 9 s) – kuttområdet krympes én gang i stedet for per kant.
- 0.210.1: Kuttområdet i plantegningen ligger i et romlig tre, så hver linje bare sjekkes mot nære vegger (100 vegger med trevirke i 2D: 9 s → 6 s, lineært med antall vegger).
- 0.211.0: 3D-visning av trevirket: rette stendere, sviller, lekter og sperrer regnes som bokser direkte i stedet for gjennom geometrikjernen (100 vegger: 3,4 s → 1,3 s ved åpning). Testet mot kjernen: like hjørner for alle 271 deler i et hus med tak.
- 0.212.0: Bjelkelag får kubbing midt i spennet (tommelfingerregel: spenn over 4 m én rad, over 6,5 m to rader), forskjøvet annenhver for spikring, aldri i hull. Antall vises i bjelkelagspanelet og kommer med i kapplista.
- 0.213.0: Takstoler på saltak får gavlstiger: ytterbord langs takkanten og trinn 48×98 c/c 600 inn til ytterste takstol, så takutstikket forbi gavlene er båret. Antall trinn vises i takpanelet.
- 0.213.1: Gavlstiger også på takstoler i pulttak (begge sider).
- 0.214.0: Kapplista får «Beslag (anslag)»: bjelkesko ved vekslinger, sperrebånd i sperrefoten, forankringsbeslag for takstoler, vinkelbeslag i gavlstiger og spikerplater på hanebjelker – etter tommelfingerregler. Med i dialogen, Excel (eget ark) og CSV.
- 0.214.1: Feilretting: vegger kappet mot taket fikk høyde og areal fra ekstruderingen før kappingen (f.eks. 5,36 m i stedet for 2,77 m). Nå brukes den virkelige formen – riktig i mengder, materialvekt, kalkyle og elementlista.
- 0.214.2: Kapplistedialogen: lange lengdelister brytes over flere linjer, så dialogen ikke må rulles sidelengs.
- 0.215.0: Ikke-bærende innervegger (LoadBearing = nei) får ikke overligger og dobbeltstendere over åpninger – karmstenderne står rett mot råhullet med et liggende losholt over. Bærende og utvendige vegger er som før. Også testet: kappet vegg med vindu gir riktig netto- og bruttoareal.
- 0.215.1: Feilretting: vinduer høyt oppe i gavlvegger fikk overligger og losholt under vinduet, fordi åpningen ble begrenset av veggens laveste topp (ved takfoten). Nå begrenses den av toppsvillen der vinduet står.
- 0.216.0: Regelkontroll: varsler når en dør eller et vindu går over veggens overkant der det står (f.eks. for høyt i en gavl), så det ikke blir plass til overligger og toppsvill.
- 0.216.1: Veilederen: varsler om trevirket (stenderhøyde, sperre- og bjelkespenn) sier nå «tommelfingerregel» i stedet for «grenseverdi fra TEK17», og åpning over veggtopp sier «kontroll av modellen». Oversettelse av varsler med tall er gjort generell – torvtak-, sedum-, rampe- og trevirkevarsler ble før vist på norsk i engelsk, tysk og polsk.
- 0.216.2: Elementer-vinduet: tak bygget som dekketype (sperretak, kompakt tak) står nå under Tak, ikke under Dekker.
- 0.217.0: Bjelkelag: bjelker lengre enn største handelslengde (5,7 m) skjøtes over bærende vegger under dekket (nærmest midten). Kubbing regnes nå per spenn mellom opplegg – dekkekanter og vegger under.
- 0.217.1: Bjelkelagspanelet viser rader og biter når bjelkene er skjøtt («25 bjelker (50 biter, skjøtt over vegg)»).
- 0.218.0: Lange deler skjøtes i handelslengder (høyst 5,7 m): sviller over en stender (bunn- og toppsvill forskjøvet), taklekter over en sløyfe (forskjøvet annenhver rad) og mønebord i like lange biter. Kapplista har ikke lenger «skjøtes» for et vanlig hus på 14 × 8 m.
- 0.218.1: Navn på ferdige vegg-, dekke- og taktyper, sjiktmaterialer og typegrupper (Skrå tak, Flate tak) er oversatt til engelsk, tysk og polsk i grensesnittet (IFC-navnene er uendret).
- 0.218.2: Typevelgeren i verktøyfeltet viser oversatte typenavn og finner dem i søk på begge språk.
- 0.218.3: Liggende lekter i vegger (installasjonslekter og lekter for stående kledning) skjøtes over en stender når de er lengre enn 5,7 m, forskjøvet annenhver rad.
- 0.219.0: Kapplista viser kappvinkel (loddsnitt i grader) for skrå deler – sperrer, sløyfer, gradsperrer, overgurter og gavlstiger. Med i dialogen, Excel og CSV.
- 0.219.1: Stendere opp til skrå toppsvill (gavler) får kappvinkel i kapplista, og lengden måles på den lange siden.
- 0.219.2: Stendere under skrå toppsvill kappes skrått også i 3D-formen og IFC (ingen glipe under svillen på den høye siden); stenderen ved mønet får spiss topp.
- 0.219.3: Stenderen ved mønet går nå helt opp til undersiden av toppsvillene (var ca. 14 mm for lav).
- 0.219.4: Skjøting i handelslengder gir omtrent like lange biter (f.eks. 6 m svill → 3 + 3 m, ikke 5,45 + 0,29 m), og skjøtene i annenhver rad og mellom bunn- og toppsvill er forskjøvet langs hele delen.
- 0.219.5: Elementtegningene har egen kolonne «Kapp» med kappvinkel for skrå deler (gavlstendere, skrå toppsvill, sperrer).
- 0.219.6: Stående lekter i gavler kappes skrått etter overkanten (3D, IFC og kappvinkel i kapplista).
- 0.219.7: Lekten ved mønet i gavlen får spiss topp etter begge takflatene.
- 0.219.8: Veggens overkant (brukt til stenderverk, åpninger og regelkontroll) leses bare innenfor veggens virkelige form – ga før feil høyde (4,78 m) helt i enden av en gavlvegg som er kortet av i hjørnet.
- 0.219.9: 35 materialnavn i materialbiblioteket (Gips 12,5, Konstruksjonsvirke C24, bindingsverk, isolasjon …) er oversatt til engelsk, tysk og polsk i grensesnittet.
- 0.219.10: Navnene på de nye trevirkedelene (kubbing, raftekubbing, gavlstige og -trinn, hanebjelke, elementstender) er oversatt i kapplista og egenskapene.
- 0.220.0: Kapplista har en råhullsliste for dører og vinduer i vegger med stenderverk: merke, veggelement, karmmål, råhull (karm + 10 mm klaring) og høyde til underkant råhull. Med i dialogen, Excel (eget ark) og CSV.
- 0.220.1: Plater på vegger med skrå overkant (gavler) telles per platebredde etter høyden der platen står, ikke etter veggens høyeste punkt.
- 0.221.0: Sperrer som møter en grat eller kilerenne får sidekapp i kapplista (f.eks. «30° / 45°» i et vanlig valmtak) – loddsnitt og sidekapp sett ovenfra.
- 0.222.0: Fil → «Åpne IFC fra annet program og konverter …»: leser IFC fra andre programmer (IFC2X3 og IFC4), viser hva fila inneholder og hva som rettes, og lager et nytt, rent IFC4-prosjekt. Vegger (også vegger som bare er trekantnett), dekker, dører og vinduer bygges på nytt som redigerbare ViddeArch-elementer med sjikt og typer – materialnavn som «Studs», «Gypsum», «Cladding» kjennes igjen, så stenderverk, mengder og kappliste virker. Resten kopieres med form, navn og egenskaper. Doble GUID-er, deler uten etasje og enheter rettes. Kildefila endres ikke.
- 0.223.0: Fil → «Vegger fra plantegning (DWG/DXF) …»: finner vegger som par av parallelle linjer (70–450 mm), slår dem sammen langs veggen, kobler hjørner og T-kryss, og gjør åpninger om til dører (der tegningen har slagbue) og vinduer. Glasslinjer i vinduer blir ikke vegger. Veggtype velges etter tykkelsen (ny type når ingen passer).
- 0.224.0: IFC-sjekk og reparasjon (Fil-menyen, og tilbudt automatisk når en IFC-fil åpnes): funnene deles i «Kan fikses automatisk» (doble/ugyldige GUID-er, deler uten etasje, uten navn, USERDEFINED uten ObjectType, tomme relasjoner, åpninger uten vegg, doble deler, proxy som etter navnet er vegg/dekke/tak/søyle/bjelke/dør/vindu, manglende mengder og merker) med avkrysning og «Fiks valgte», og «Må fikses manuelt» (uten form, uten materiale, over 10 km fra origo, uten enheter, valideringsfeil, IFC2X3) med «Vis» som markerer delene.
- 0.225.0: Spennkontroll for bjelkelag og sperrer: spennet sammenlignes med egen beregning for C24 (bøyning og nedbøyning med kryp) for prosjektets laster (nyttelast, egenlast, snølast på mark – kan endres), med utnyttelse i panelet og forslag («Bruk 48×273», «Bruk c/c 400»). «Bruk» lager en typevariant med høyere bjelkesjikt og bygger trevirket på nytt. Egen spenntabell for prosjektet i «Laster og spenntabell …». Regelkontrollen bruker samme beregning. Veiledende – statiker kontrollerer.
- 0.225.1: Feilretting: spennkontrollen i bjelkelag- og sperrepanelet viste tomme verdier (svaret fra motoren ble ikke pakket ut).
- 0.226.0: Klaring mellom karm og råhull kan justeres – sidene, over og under (vinduer) – per dør/vindu i egenskapspanelet og som standard for prosjektet (10 mm fra før). Stenderverket (karm- og dobbeltstendere, losholt, overligger) og råhullslista følger.
- 0.227.0: Tittelfelt: tre nye innebygde maler (Kompakt med logo, Firma øverst, Entreprenør), «Lagre i mitt bibliotek» så egne maler kan brukes i alle prosjekter, «Slett malen» for egne maler, og logoen kan lastes opp rett fra logo-cellen i tittelfeltbyggeren (logoen lagres i profilen og brukes i alle prosjekter).
- 0.228.0: Import av objekter fra flere programmer: STL (binær og tekst), PLY (tekst og binær), Collada (.dae, med enhet, opp-akse og nodenes flytting/rotasjon/skala) og 3DS – i tillegg til IFC, OBJ, glTF, DWG og DXF. Egne lesere, ingen fremmed kode.
- 0.229.0: Språk i tittelfeltet (norsk, engelsk, tysk, polsk) per prosjekt – etikettene som Prosjekt, Tegning og Målestokk følger. Advarslene i rapporten etter IFC-konvertering er oversatt.
- 0.229.1: Avkrysningsbokser i tabeller (IFC-sjekk m.fl.) har normal størrelse.
- 0.229.2: klaringsfeltene (sider, over, under) har samme oppsett som de andre radene, Enter lagrer
- 0.229.3: ikke-bærende buede vegger får losholt over åpningene i stedet for overligger og dobbeltstendere, som rette vegger
- 0.230.0: spennkontroll for enkeltbjelker (drager, bjelke over åpning) i limtre GL30c eller C24: lastbredde, dekke eller tak, forslag til høyere bjelke som endrer tverrsnittet
- 0.231.0: spennkontroll for stålbjelker (IPE, HEA, HEB i S355, valg av profil, forslag til større profil) og armerte betongbjelker (B30/B500NC: nødvendig armering, forslag til jern og høyere bjelke)
- 0.232.0: Landskap (LARK) i venstremenyen: kantstein (granitt, betong, kantlist stål/tre), støttemur (betong, naturstein, blokk, gabion; høyde over terreng eller fast toppkote, fundament under terrenget), gjerder (stakitt, plank, netting, spiler), masseberegning (skjæring/fylling for planerte flater) og beplantnings- og mengdeliste
- 0.233.0: for interiørarkitekten: produktinfo (FF&E) på møbler, sanitær og lamper, møbelliste per produkt med rom, antall og pris; farger med fargekode og visningsfarge per romflate (brukes på gulvbelegg og himling); romkrav (bruk, lux, lyd, temperatur, merknad); nye faner i Lister og Excel; landskapsliste i Lister
- 0.234.0: fliseplan per rom (flisemål, fuge, start, forbandt, vinkel) med antall hele/kappede fliser, bestilling med svinn, minste kapp og forslag som unngår smale kapp; flisene tegnes i plan. Kantstein, støttemur og gjerde får rene 2D-symboler i plan
- 0.235.0: himlingsplan per etasje (egen tegning): vegger kuttet, himlingshøyde (HT) og himlingstype per rom, raster for himlingsplater (fra himlingen eller eget oppsett), lamper, røykvarslere og ventiler; himlingsliste med antall plater
- 0.236.0: veggfliser per rom (flisemål, fuge, flisehøyde eller til himlingen, start) med antall per vegg minus dører og vinduer, minste kapp og bestilling; himlingsraster i rompanelet; ny fane «Fliser og himling» i Lister og Excel
- 0.237.0: uteoppholdsareal (MUA) med egne kriterier per prosjekt (minste bredde, største helning, flatetyper, krav per boenhet) – smale og bratte deler trekkes fra; utemøbler og lek i biblioteket (piknikbord, sandkasse, huske, sklie, lekehus, grill, sykkelstativ, plantekasse, postkassestativ)
- 0.238.0: kjent oppsett: verktøykassen i vanlig rekkefølge (Design og Dokumentasjon, tilleggsgruppene foldet sammen), vanlige hurtigtaster (Ctrl+D dra, Ctrl+Shift+D dra en kopi, Ctrl+E roter, Ctrl+M speil, Ctrl+K endre størrelse, Ctrl+9 hev, F5 3D av valgte; Lister F8, eksport Ctrl+Shift+E, kommandosøk Ctrl+Shift+K), ny meny Alternativer med Elementattributter og Prosjektinnstillinger
- 0.239.0: Navigator: Prosjektkart, Visningskart (lagrede visninger, lagre gjeldende), Tegningsbok og Publiseringssett (alle ark som PDF, alle tegninger som DXF)
- 0.240.0: Vindu-meny: vis/skjul Verktøykasse, Infoboks, Navigator og Egenskaper (huskes), vis/skjul alle paletter, og vinduene Plan, 3D, Tegninger og Lister
- 0.241.0: høyreklikkmeny: Innstillinger for valgte (Ctrl+T), Flytt-undermeny (Dra, Roter, Speil, Hev, Dra en kopi, Multipliser, Forskyv) med de vanlige tastene, Endre størrelse (Ctrl+K), 3D av valgte (F5)
- 0.242.0: fall og overvann: fall bort fra bygget langs fasadene (innstillbart minste fall og avstand, standard 1:50 de første 3 m), fallpiler med prosent på terrengflatene og lavpunkter (LP) i situasjonsplanen; egen fane i Landskap-dialogen
- 0.242.1: andre programmer nevnes ikke ved navn i programmet, dokumentasjonen eller koden (hjelpetekster, menyer og kommentarer skrevet om); sjekklista heter nå docs/funksjonsliste.md
- 0.243.0: valgfritt arbeidsoppsett (Vindu → Arbeidsoppsett, spørres ved første oppstart): «Verktøykasse og infoboks» eller «Bånd og egenskapspanel» med faner (Arkitektur, Konstruksjon, Systemer, Interiør, Tomt og landskap, Merknader, Visning, Endre), Endre-fanen ved valg, egenskaper og prosjektkart til venstre og hurtigtaster med to bokstaver (WA, DR, WN, CL, BM, RM, CM, DI, TX, MV, CO, RO, MM, TR, SL, MA, AR, DE, ZE …). Ingen navn på andre programmer i DWG-meldingene
- 0.243.1: båndoppsettet: egenskaper over prosjektleseren, Endre-fanen med forskyv, grupper/opphev og 3D av valgte; nye tobokstavstaster OF, GP, UG
- 0.244.0: liten redigeringsmeny ved markøren når et hjørne eller en kant tas tak i: flytt eller slett hjørnet, sett inn punkt, forskyv eller bue kanten (velges med klikk i stedet for Shift/Alt)
- 0.245.0: armering i betong: lengdejern (fra spennkontrollen) og bøyler i bjelker, nett i dekker (under/over) og vegger (begge sider) som IfcReinforcingBar; bøyeliste per del og for prosjektet (Lister og Excel) med posisjon, Ø, form, lengde, antall og vekt
- 0.246.0: Byggegrop – terrenget graves ut under bygget med flat bunn, arbeidsrom og skråning; uttaksvolumet vises og tas med i masseberegningen.
- 0.247.0: Visningsmaler – lag, pennsett, målestokk og snitthøyde lagres som mal og brukes på mange visninger; visningene følger malen til de endres selv.
- 0.248.0: Låste mål og lik avstand (EQ) – segmenter i målekjeder låses til en lengde, eller fordeles likt; delene flyttes langs målet og målene holdes etter senere endringer.
- 0.249.0: Mal flate – én flate på en del får eget materiale og farge i 3D uten å endre delen; følger delen ved flytting og rotasjon; malt areal i Lister → Malte flater og Excel.
- 0.250.0: Faser – prosjektet deles i faser i rekkefølge; hver del bygges og rives i en fase; tegninger, lagrede visninger, visningsmaler og 3D velger fase og filter (alt med stil, ferdig, før, bare nytt); IFC-statusen følger med.
- 0.251.0: Koordinatsystem og nullpunkt – EUREF89 UTM 32/33/35 og NTM 5–30 med NN2000 i IfcMapConversion; forslag fra breddegrad/lengdegrad med meridiankonvergens; N/Ø for markøren i statuslinjen; nullpunktsmerke i situasjonsplanen.
- 0.252.0: Utsettingsplan og stikningsdata – hjørner, søyler og aksekryss med N/Ø/H, egen tegning med koordinattabell og CSV til landmåler; funksjonslista uten verktøynavn fra andre programmer.
- 0.253.0: Terreng fra målepunkter – CSV/TXT/XYZ (med eller uten punktnummer, desimalkomma) og LandXML; kartkoordinater regnes om til prosjektet; flaten går gjennom målepunktene uten ekstra rutenett.
- 0.254.0: Brannceller og brannplan – rom i brannceller (type og brannmotstand), brannklasse på vegger, dekker og dører i egenskapene, veiledende kontroll av skillevegger og dører mellom cellene (Lister → Brann, Excel), brannplan per etasje med farger, skiller og tegnforklaring.
- 0.255.0: Rømningsavstand – gangavstand til nærmeste utgang rundt vegger og gjennom dører (rutenett 0,25 m, åtte retninger), grense per prosjekt, liste i Lister → Brann og rømningsplan med fargekart per etasje.
- 0.256.0: Parkeringsplasser – rader langs kjørebanen (bredde, lengde, side, HC-plasser først), PARKING-rom i IFC med nummer, omriss og HC-merke i planen, telling per rad.
- 0.257.0: Bruksanvisning i programmet (Hjelp → Bruksanvisning, F1) med søk i titler og tekst, uthevede treff, kapitler for hele programmet og «?» ved verktøyene som åpner riktig avsnitt; treff vises også i funksjonssøket. Programnavn fjernet fra funksjonslista og engelsk tekst.
- 0.258.0: Bruksanvisningen på engelsk, tysk og polsk – følger språket i appen, med de samme menynavnene som appen bruker; egen kontroll i porten (samme kapitler, avsnitt og verktøykoblinger, menynavn fra oversettelsene).
- 0.258.1: Mål og 2D-merknader i tegneflaten er sorte på lys bakgrunn og lyse i mørk modus (var lyseblå); tekstene i vanlig tekstfarge.
- 0.259.0: Hullplan – rør og kanaler gjennom vegger får hullforslag med klaring (standard 50 mm), «Lag hullene som mangler» lager utsparinger, Lister → Hull for føringer og hullplan per etasje; bruksanvisningen oppdatert på fire språk.
- 0.260.0: Bruksenhetsplan per etasje – enhetene i farger med nummer, navn og BRA og arealtabell med sum (salgsplaner, arealoversikt); bruksanvisningen oppdatert på fire språk.
- 0.261.0: Stigeledning (loddrett rør eller kanal mellom etasjer) med hull i dekkene i hullplanen; avsnitt om tekniske fag i bruksanvisningen; engelsk «Rør» heter nå Pipe (trekkerør i kurslista har egen tekst).
- 0.262.0: Lydkontroll – lydklasse (R'w) på vegger og dekker, veiledende kontroll av skiller mellom bruksenheter og mot fellesareal (også dekker mot alle enheter under), krav per prosjekt, Lister → Lyd og Excel; bruksanvisningen oppdatert.
- 0.263.0: Nøkkelplan på ark – fotavtrykket av bygget over tittelfeltet med utsnittene på arket markert (av/på per ark); bruksanvisningen oppdatert.
- 0.264.0: Romkort – ett ark per rom med planutsnitt og tabell over mål, overflater og farger, romkrav og møbler; bruksanvisningen oppdatert.
- 0.265.0: Arealplan (NS 3940) per etasje – rom i farger etter arealtype med sumtabell; bruksanvisningen oppdatert.
- 0.266.0: Tilgjengelighetsplan per etasje og Plasser snusirkler i bad og WC; bruksanvisningen oppdatert.
- 0.267.0: IFC-kvalitet – sjekkliste i sju steg med prosent, Vis og Rett automatisk, «Klar for IFC»; IFC-sjekken gir ikke lenger falske funn for stenderverk; bruksanvisningen oppdatert.
- 0.268.0: IFC-kvalitet per mottaker (konstruktør, VVS/elektro, entreprenør/kalkyle, FDV) og rapport; bruksanvisningen oppdatert.
- 0.269.0: IDS-krav fra IFC-kvalitet per mottaker, og Eksporter IFC for mottaker (IFC, IDS og rapport side om side, med varsel om røde punkter); bruksanvisningen oppdatert.
- 0.270.0: Fanene i prosjektkartet og knappene i båndet går ikke lenger inn i hverandre (fanene brytes til flere rader, ord deles ikke); Se forslag i IFC-kvalitet for navn/adresse, romkategori og bærende; bruksanvisningen oppdatert.
- 0.270.1: Musepekeren følger verktøyet (pipette, sprøyte, malebøtte, saks, kniv, roter, speil, forleng, flytt, kopier, tekst; trådkors for verktøy som tegner).
- 0.271.0: Forhåndsmarkering – delen under pekeren lyser blått og viser navnet før du klikker (Velg, pipette, sprøyte, mal flate, trim, del, flytt …); bruksanvisningen oppdatert.
- 0.272.0: Høydekurver på terrenget i situasjonsplanen (ekvidistanse, tellekurver, kotetall); situasjonsplanen finnes også når det bare er terreng; full tekst i statuslinja som verktøytips; bruksanvisningen oppdatert.
- 0.273.0: Flytt/Kopier/Roter/Speil uten noe valgt: første klikk velger delen; riktige hjelpetekster for Kopier, Roter og Speil (Speil manglet tekst); Mal flate bytter selv til 3D-vinduet; bruksanvisningen oppdatert.
- 0.274.0: Hjelpetekst i statuslinja for alle verktøy i båndet (Glassfasade, Akse, Hjelpelinje, soner, Kotemål, Linje, Bue, Skravur, Etikett, Nordpil manglet; Parkering viste feil tekst); tomme lister forklarer hva du gjør (Dører og vinduer, Romskjema, Fliser og himling, Elektro, VVS).
- 0.275.0: Tomt prosjekt viser en starttekst midt i planen; statuslinja teller bare bygningsdeler (ikke etasjer, tomt og bygg).
- 0.276.0: «Se etter oppdatering» sier fra når du har nyeste versjon eller når tjenesten ikke svarer (før skjedde ingenting); andre programmer er ikke lenger nevnt ved navn i eksport og lister (regneark (.xlsx) i stedet).
- 0.277.0: Pek ut nord med to klikk i planen og Nord er opp; nordpilen starter med prosjektets nord; Esc lukker den øverste dialogen i hele programmet; bruksanvisningen oppdatert.
- 0.277.1: Båndet viser et tynt rullefelt når det ikke får plass, og musehjulet ruller det sidelengs (før var verktøyene til høyre skjult uten tegn på at det fantes flere).
- 0.278.0: Veilederen og IFC-kvalitet sier fra når nord ikke er bestemt, med knapp til Pek ut nord; bruksanvisningen oppdatert.
- 0.279.0: Statikk – egen rammeberegning i 3D (stivhetsmetoden), tverrsnittsverdier regnet av profilmålene (IPE, HEA, HEB, HEM, UPE, KFHR, VKR, rør, rektangel), materialer (S235–S460, C14–C50, GL20–GL32, LVL, B20–B60), lastgrunnlag for stedet (snø for høyden, vindkasttrykk for terreng og høyde, nyttelast etter kategori, egenlast fra sjiktene), lastkombinasjoner med konsekvensklasse, kontroll av stål (tverrsnitt, skjær, knekking, vipping), tre (kmod, kh, knekking, kryp) og betong; bruksanvisningen oppdatert.
- 0.280.0: signering av statikk, brann, U-verdi, lyd og UU (fingeravtrykk, endret etter signering, tittelfelt, IFC, rapport); konto med innlogging og lisens (7 dager uten nett, prøveperiode, betaling måned/år – backend kommer); veilederen gir alltid tilbakemelding og kan lukkes; terreng tar ikke klikk fra vegger og er ikke grått; avstandshjelp av som standard
