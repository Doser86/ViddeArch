# Analyse og kontroll

## Kontroll og norske krav
**Dokument → Sjekk mot norske krav** og **Kontroll** (F6) går gjennom modellen med egne regler: romhøyde, dagslys, dørbredder, terskler, ramper, rekkverk, rømningsvindu og mer. Regelsettet velges under **Alternativer → Prosjektinnstillinger → Regelsett for kontroll**.

## Spennkontroll for bjelker
<!-- verktøy: bjelke -->
Velg en bjelke. Egenskapspanelet viser last, spenn og om dimensjonen holder for tre (C24), limtre (GL30c), stål (S355, IPE/HEA/HEB) og betong (B30 med armering). Er den for liten, foreslås en dimensjon som holder, og **Bruk** bytter den.

## Armering og bøyeliste
Velg en betongbjelke, et dekke eller en vegg og trykk **Legg inn armering**. Lengdejern, bøyler og nett legges inn med overdekning, diameter og senteravstand. Bøyelista står per del og i **Lister → Bøyeliste**. Statiker prosjekterer armeringen.

## Kollisjoner og IFC-sjekk
Kontroll finner kollisjoner mellom deler, også mot referansemodeller, og kan lagre dem som BCF. **Fil → IFC-sjekk og reparasjon …** finner feil i IFC-filer og foreslår hva som kan fikses automatisk og hva som må fikses for hånd.

## Universell utforming
<!-- verktøy: snusirkel, snurektangel, uudor, uuterskel, uurampe, uusoner -->
Snusirkler og snurektangler tegnes i planen, og sjekkene for fri bredde i dører, terskler, stigning på ramper og sonene viser hva som må rettes.

## Energi og mengder
Lister viser U-verdier, energi og mengder per del og per NS 3451-kode. Mengdene kan brukes videre i kalkyleprogrammet.

## Hull for rør og kanaler
Der rør og kanaler går gjennom vegger, og der stigeledninger går gjennom dekker, foreslår programmet et hull med klaring rundt (standard 50 mm på hver side). **Lister → Hull for føringer** viser hullene med nummer, mål, senterhøyde og underkant, og **Lag hullene som mangler** lager dem som utsparinger i veggene. Hver etasje med føringer får en **Hullplan** i prosjektkartet: foreslåtte hull i oransje og laget i grønt. 

## Lydkontroll mellom bruksenheter
Vegger og dekker har feltet **Lydklasse** (R'w i dB) i egenskapene. **Lister → Lyd** viser alle vegger og dekker som skiller to bruksenheter, eller en enhet fra fellesareal, og sjekker lydklassen mot kravet du setter i lista (standard 55 dB). Dekket sjekkes mot alle enhetene i etasjen under. Kontrollen er veiledende med egne regler – akustikeren bestemmer kravene.

## Universell utforming
<!-- verktøy: snusirkel, uusoner, uuauto -->
Under **Universell utforming** tegner du **Snusirkel** og andre frie soner, og **Sjekk sonene** viser om noe står i veien. **Plasser snusirkler** finner bad og WC uten snusirkel og legger en Ø1500 der den får plass fri for vegger og innredning på gulvet, og sier fra om rom der den ikke får plass. Hver etasje med soner, bad eller WC får en **Tilgjengelighetsplan** i prosjektkartet: frie soner i grønt, soner med hinder i rødt, fri bredde skrevet ved hver dør og en oppsummering. Kontrollen er veiledende med egne regler.

## Statikk
<!-- verktøy: statikk -->
**Statikk** (under Konstruksjon, og i menyen Tekniske fag) regner de bærende søylene og bjelkene som en ramme i 3D. Tverrsnittet og materialet hentes fra typene (stål, konstruksjonsvirke, limtre, LVL og betong), og tverrsnittsverdiene regnes ut av profilmålene. Lastene er egenvekt, egenlast fra sjiktene i dekker og tak, nyttelast etter kategori (bolig, kontor, forsamling, butikk, lager …), snølast og vindlast, og egne laster på valgt del. Under **Lastgrunnlag for stedet** legger du inn kommune, høyde over havet og verdiene for snø og vind for kommunen; programmet regner snølast for høyden, formfaktor etter takvinkel og vindkasttrykket for terrengkategorien og byggehøyden. Lastene kombineres for bruddgrense og bruksgrense, med konsekvensklasse. Hver del får utnyttelse for tverrsnitt, skjær, knekking, vipping (stål), bøyning med kmod og kryp (tre) og bøyning og trykk (betong), og nedbøyningen sammenlignes med grensen. **Farg modellen etter utnyttelse** viser grønt, gult og rødt. Beregningen er veiledende – lastnedføringen fra dekker er forenklet, og den som prosjekterer har ansvaret.

## Signering
<!-- verktøy: signering -->
Beregninger og kontroller skal ha en ansvarlig. Åpne **Tekniske fag → Signering …**. Statikk, brann, U-verdi og energi, lyd og universell utforming står på hver sin linje. Velg rollen din (for eksempel RIB eller ARK) og trykk **Signer**. Navn og bedrift hentes fra kontoen du er innlogget med. Er bedriften oppgitt, er det bedriften som står ansvarlig, og personen som signerte vises sammen med den. Ved signering lagres et fingeravtrykk av resultatet. Endres modellen slik at resultatet blir et annet, merkes linjen **Endret etter signering**, og veilederen sier fra til den ansvarlige har kontrollert og trykket **Signer på nytt**. Signaturene følger med i IFC-fila, kan vises i tittelfeltet med feltet Signert, og **Lagre rapport** lager en oversikt over alle signaturene.
