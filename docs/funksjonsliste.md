# Funksjonsliste – hva ViddeArch har og hva som mangler

Sjekkliste over verktøy og funksjoner som forventes i et fullverdig BIM-program for arkitekter, og hva ViddeArch har.
Status: ✓ finnes · ◐ delvis · ☐ mangler. Lista oppdateres sammen med `mangelliste.md`.

## Verktøykassen – modellering
| Funksjon | ViddeArch | Status |
|---|---|---|
| Vegg (rett, buet, trapes, polygon, skrå, dobbeltskrå) | Vegg, buevegg, skrå vegg, komplekse profiler | ✓ |
| Søyle, bjelke (segmentert, buet, hull) | Søyle, bjelke, profiler, buet bjelke, bjelkehull | ✓ |
| Dekke, tak (enkelt, flerplan, valm, gavl), skall | Dekke, tak med vinkel per kant, gavler, skall | ✓ |
| Takvindu, takopplett | Takvindu, takopplett som følger hovedtaket (vanger og møtelinje regnes mot den faktiske takflaten, også valmflater og utstikk over grat) | ✓ |
| Glassfasade (rutenett, paneler, poster, dører) | Glassfasade med losholter og felttyper | ✓ |
| Trapp (løp, repos, vendetrinn, spiral) | Rett, L, U, vendetrinn, spiral | ✓ |
| Rekkverk (på trapp, fritt, typer) | Rekkverk, rekkverk på trapp, rampe, stakitt | ✓ |
| Dør, vindu, hjørnevindu, veggende | Alle, formede vinduer, sidefelt, leddport, åpningsvinkel i 3D, detaljsnitt med karm/glass, utvendig omramming, koblede åpninger | ✓ |
| Objekt og lampe (bibliotek) | Bibliotek, egne objekter, import , lamper som lyskilder (lumen, kelvin, spredning, kveldsvisning) | ✓ |
| Sone (rom) | Rom, soner, kategorier, BRA/BTA | ✓ |
| Terreng (mesh) | Terreng, høydepunkter, terrengflater | ✓ |
| Morph | Morph med håndtak | ✓ |
| Åpning (gjennom flere elementer) | Utsparing, hull, sjakt | ✓ |
| MEP (kanal, rør, el) | Tekniske fag | ✓ |

## Verktøykassen – dokumentasjon
| Funksjon | ViddeArch | Status |
|---|---|---|
| Mål (lineær, vinkel, radius, kote, høyde) | Alle, assosiative, automatiske | ✓ |
| Tekst, etikett, nøkkelnotater | Tekst, etiketter, nøkkelliste | ✓ |
| Fyll (skravur), linje, bue, sirkel, spline, polylinje | Alle, fyll med areal | ✓ |
| Hotspot (festepunkt) | Festepunkt (0.127) | ✓ |
| Figur (bilde) | Bilde i tegning og på ark | ✓ |
| Snitt, fasade, interiøroppriss, arbeidsark, detalj | Alle | ✓ |
| Endringsmarkør (revisjonssky) | Revisjonssky | ✓ |
| Akser (rutenett) | Aksesystem | ✓ |
| Kamera / kamerabane (gjennomgang) | Kameraer i prosjektet, kamerabane med avspilling og video (0.134) | ✓ |

## Redigering
| Funksjon | ViddeArch | Status |
|---|---|---|
| Flytt, roter, speil, multipliser, hev/senk | ✓ | ✓ |
| Forskyv (offset), trim, del, juster, forleng, avrund | ✓ (også for 2D) | ✓ |
| Skaler (resize), eksploder, sprøyte, pipette | ✓ | ✓ |
| Juster og fordel, grupper, lås | ✓ | ✓ |
| Visningsrekkefølge (legg øverst/nederst) | Rediger → Legg øverst/nederst (0.127) | ✓ |
| Magisk stav, sporing, hjelpelinjer, festepunkter | ✓ | ✓ |
| Avstandshjelp | Avstand fra markøren til nærmeste kant i x og y mens du tegner (Vis → Avstandshjelp), hjelpelinjer | ✓ |
| Bolske operasjoner | ✓ | ✓ |
| Tilpass til tak/dekke | ✓ | ✓ |

## Attributter og innstillinger
| Funksjon | ViddeArch | Status |
|---|---|---|
| Lag og lagkombinasjoner | ✓ | ✓ |
| Pennsett, grafiske overstyringer | ✓ | ✓ |
| Bygningsmaterialer, sjikt, profiler, overflater | ✓ | ✓ |
| Linjetyper (egne) | Linjetyper og strektykkelse (0.131) | ✓ |
| Fylltyper (egne skraveringsmønstre) | Fylltyper med linjefamilier og strek (0.141) | ✓ |
| Tekststiler | Tekststiler (0.130) | ✓ |
| Overfør attributter mellom prosjekter | Hent attributter fra prosjekt (0.132) | ✓ |
| Modellvisningsvalg (MVO) | Plansymboler, spøkelse, rom, delvis konstruksjon, Vis → Modellvisning (grupper av deler av/på i alle visninger) | ✓ |
| Renovering | ✓ | ✓ |
| Favoritter, typer | ✓ | ✓ |
| Egenskapsbehandler | ✓ | ✓ |
| Egenskaper med formel | Formel-egenskaper (0.129) | ✓ |
| Klassifisering (NS 3451) | ✓ | ✓ |
| Designalternativer | Designalternativer (0.135) | ✓ |

## Dokumenter og publisering
| Funksjon | ViddeArch | Status |
|---|---|---|
| Layoutbok, ark, tittelfelt, autotekst | ✓ | ✓ |
| Masterark (felles mal for mange ark) | Masterark med autotekst (0.133) | ✓ |
| Publisering (alle ark som PDF) | ✓ | ✓ |
| Oversendelser | Dokument → Oversendelser: logg over ark sendt til hvem, når, formål og revisjon; brev som PDF og CSV; «ny revisjon siden sist» per ark | ✓ |
| Revisjoner | ✓ | ✓ |
| Skjema/lister (dør, vindu, rom, overflater, tegninger) | ✓ med oppriss | ✓ |
| Tegnforklaring (legend for skravurer og linjer) | Tegnforklaring for materialer, skravurer og linjetyper (0.128–0.131) | ✓ |
| Takplan, situasjonsplan, skyggediagram | ✓ | ✓ |
| 3D-dokument | 3D-visning på ark med lagret kamera; «Oppdater 3D-visninger» tegner dem på nytt fra modellen | ✓ |

## Samarbeid og utveksling
| Funksjon | ViddeArch | Status |
|---|---|---|
| IFC inn og ut, IDS, BCF, kollisjoner | ✓ | ✓ |
| DWG/DXF inn og ut, PDF-underlag | Egen DWG-leser for 2000, 2004, 2007, 2010, 2013 og 2018; DXF; PDF-underlag | ✓ |
| Koblede moduler | Moduler | ✓ |
| Samarbeid i samme modell | Samarbeid: felles mappe, reservasjoner, send/hent med fletting per del, logg, forespørsler om frigivelse (gi fra meg / avslå), meldinger og farge per bruker i modellen | ✓ |
| Punktsky | Fil → Punktsky: LAS, PLY, XYZ/PTS/TXT med egen leser, vises i 3D og som snitt ved kutthøyden i planen, kan festes til | ✓ |
| Analytisk konstruksjonsmodell | Tekniske fag → Analytisk konstruksjonsmodell: staver, skallflater, knutepunkter og opplager fra de bærende delene, i IFC (IfcStructuralAnalysisModel), vises i 3D | ✓ |
| Energiberegning, regelkontroll | ✓ | ✓ |
| Rendering, solstudie | ✓ | ✓ |
| Grønne tak (torv og sedum) med lag, last og torvlist | Egne taktyper, regelkontroll for helning, sjikt i snitt | ✓ |
| Stenderverk / rammeverk i vegger | Stendere, sviller, overligger, losholt og kortstendere fra veggtypen, følger åpningene | ✓ |
| Sperrer og vekslinger i tak | Sperrer c/c fra taktypen, vekslinger og vekslingssperrer rundt hull, følger taket | ✓ |
| Kappliste og bestilling for trevirke | Kappmål fra stenderverk og sperrer, handelslengder, svinn, CSV | ✓ |
| Sløyfer og lekter på tak | Fra lektesjiktet i taktypen, valgfri lekteavstand, i kapplista | ✓ |
| Element-bibliotek med egne grupper | Elementer-vinduet: alle typer, søk, bruk, rediger, nye, egne grupper | ✓ |
| Bjelkelag i dekker | Bjelker i korteste spenn, randbord, vekslinger rundt hull, automatisk | ✓ |
| Elementtegning for prefab veggelementer | Oppriss av stenderverk med mål, åpninger og kappliste (PDF) | ✓ |
| Plateberegning (gips, OSB, spon, vindtett) | Antall plater i handelsmål fra vegg- og dekketyper, svinn | ✓ |
| Spikerslag for innfesting av innredning | Automatisk kubbing bak veggmonterte skap og sanitær | ✓ |
| Takstoler | W-takstoler på saltak fra takets geometri, c/c, i kapplista | ✓ |
- ✓ (0.186.0) Prefab-veggelementer: elementskjøter etter største elementlengde, elementliste og elementtegning per vegg.
- ✓ (0.191.0) Trevirke i takopplett: stendere, sviller, karm og overligger i front/vanger og sperrer i opplettets tak.
- ✓ (0.188–0.190) Stenderverk, åpninger og lekter i buede vegger.
- ✓ (0.193.0) N-takstoler på pulttak.
- ✓ (0.194–0.196) Symboler i plan for bjelkelag, sperrer og takstoler (spennretning, dimensjon, c/c).
- ✓ (0.198.0) Doble stendere i lydvegger (én rad per stendersjikt).
- ✓ (0.199.0/0.207.0) Dobbel bjelke under vegger på bjelkelaget, bjelke over vegger under dekket (parallelle med bjelkene).
- ✓ (0.200–0.202) Kubbing bak liggende plateskjøter, raftekubbing over vegglinja, hanebjelker.
- ✓ (0.203.0) Egne priser (kr/lm) i kapplista med sum.
- ✓ (0.204.0) Elementtegning per prefab-element, c/c fra elementkanten.
- ✓ (0.212–0.213) Kubbing midt i spennet i bjelkelag, gavlstiger på takstoler (saltak og pulttak).
- ✓ (0.214.0) Beslag (anslag) i kapplista: bjelkesko, sperrebånd, takstolforankring, vinkelbeslag, spikerplater.
- ✓ (0.215.0) Ikke-bærende vegger uten overligger (losholt mellom karmstenderne).
- ✓ (0.217–0.218) Skjøting i handelslengder: bjelker over bærevegg, sviller over stender, lekter over sløyfe, mønebord.
- ✓ (0.219.x) Kappvinkel i kapplista og på elementtegningene; skrått kappede gavlstendere og -lekter i 3D og IFC.
- ✓ (0.220.0) Råhullsliste for dører og vinduer (karm + klaring, veggelement, underkant).

## Senest lagt til
| Funksjon | ViddeArch | Status |
|---|---|---|
| Armering og bøyeliste | Lengdejern, bøyler og nett i bjelker, dekker og vegger; bøyeliste per del og prosjekt | ✓ |
| Byggegrop | Utgraving under bygget med arbeidsrom og skråning, uttaksvolum i masseberegningen | ✓ |
| Visningsmaler | Lag, pennsett, målestokk, snitthøyde og fase brukt på mange visninger | ✓ |
| Låste mål og lik avstand (EQ) | Segmenter låst til en lengde eller fordelt likt; delene følger | ✓ |
| Male enkeltflater | Eget materiale og farge per flate, malt areal i Lister | ✓ |
| Faser | Bygges/rives i fase, filter per tegning, visning og 3D, IFC-status i takt | ✓ |
| Koordinatsystem og nullpunkt | EUREF89 UTM/NTM og NN2000 i IFC, N/Ø i statuslinjen | ✓ |
| Utsettingsplan og stikningsdata | Hjørner, søyler og aksekryss i N/Ø, tegning og CSV | ✓ |
| Brannceller og brannplan | Celler av rom, brannklasse på deler, kontroll av skiller, brannplan per etasje | ✓ |
| Terreng fra målepunkter | CSV/XYZ/LandXML, kartkoordinater omregnet, flaten gjennom punktene | ✓ |
| Rømningsavstand | Gangavstand til utgang rundt vegger og gjennom dører, fargekart og grense | ✓ |
| Parkeringsplasser | Rader langs kjørebanen, HC-plasser, PARKING-rom i IFC | ✓ |
| Bruksanvisning | Søkbar bruksanvisning i programmet, «?» per verktøy, treff i funksjonssøket | ✓ |
| Hullplan for tekniske føringer | Hull i vegger der rør og kanaler går gjennom, utsparinger med ett trykk, hullplan per etasje | ✓ |
| Bruksenhetsplan (salgsplan) | Enhetene i farger med nummer og BRA, arealtabell per etasje | ✓ |
| Lydkontroll mellom bruksenheter | Lydklasse på vegger og dekker, kontroll av skiller mot krav | ✓ |
| Nøkkelplan på ark | Fotavtrykk med utsnittene markert, av/på per ark | ✓ |
| Romkort | Planutsnitt og romdata per rom, på ark | ✓ |
| Arealplan | Rom i farger etter arealtype (NS 3940) med sum per etasje | ✓ |
| Tilgjengelighetsplan | Snusirkler plasseres i bad/WC, plan med frie soner, hinder og fri dørbredde | ✓ |
| IFC-kvalitet | Sjekkliste i sju steg som leder fram til en IFC-modell alle fag kan bruke | ✓ |
| IFC-kvalitet per mottaker | Egne sjekklister for konstruktør, tekniske fag, entreprenør og FDV, med rapport | ✓ |
| IDS-krav og eksport for mottaker | IDS-fil fra sjekklisten og pakke med IFC, IDS og kvalitetsrapport | ✓ |
| Forslag i IFC-kvalitet | Navn og adresse, romkategori fra romnavn og bærende foreslås og godkjennes | ✓ |
| Verktøypekere | Musepekeren viser verktøyet (pipette, malebøtte, saks …) | ✓ |
| Forhåndsmarkering | Delen under pekeren lyser opp og viser navnet før klikk | ✓ |
| Høydekurver | Kotelinjer fra terrengflaten i situasjonsplanen, valgfri ekvidistanse | ✓ |
| Pek ut nord | Nord settes med to klikk i planen (eller Nord er opp), brukes av nordpil, sol og koordinatsystem | ✓ |
| Statikk | Rammeberegning, lastgrunnlag for stedet, lastkombinasjoner og kontroll av stål, tre og betong | ✓ |
| Signering og konto | Ansvarlig signerer beregninger, konto knyttet til portal/bedrift | ✓ |
