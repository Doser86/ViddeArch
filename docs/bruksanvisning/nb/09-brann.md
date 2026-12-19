# Brann og rømning

## Brannceller
Velg et rom. Under **Branncelle** i egenskapene skriver du cellen (for eksempel BC1) og velger type (branncelle, rømningsvei, trapperom, teknisk rom, boenhet) og brannmotstand (EI 30, EI 60 …). Flere rom kan ligge i samme celle.

## Brannklasse på deler
Vegger, dekker, dører og vinduer har feltet **Brannklasse** (EI/REI for vegger og dekker, EI2 xx-Sa/CSa for dører). Klassen lagres som FireRating i IFC.

## Kontroll av brannskiller
**Lister → Brann** viser cellene og alle vegger og dører mellom to celler: veggen skal ha minst cellens brannmotstand, og døren i den egen klasse. Ytterveggene regnes ikke som skiller. Kontrollen er veiledende med egne regler – brannrådgiveren bestemmer cellene og klassene.

## Brannplan
Når det finnes brannceller, får hver etasje en **Brannplan** i prosjektkartet: cellene i farger, skilleveggene med rød stiplet strek og klasse, dørklasser og tegnforklaring.

## Rømningsavstand
**Lister → Brann** viser lengste gangavstand fra hvert rom til nærmeste utgang – dør i yttervegg, eller rom med type rømningsvei eller trapperom. Veien regnes rundt vegger og gjennom dører. Grensen settes i lista (standard 30 m). **Rømningsplan** per etasje viser avstanden som fargekart fra grønt til rødt. Finnes ingen vei ut, står det i lista.
