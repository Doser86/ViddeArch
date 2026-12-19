# Modelowanie

## Ściany
<!-- verktøy: vegg -->
Wybierz **Ściana**, wybierz typ ściany w polu informacyjnym i kliknij punkt początkowy i końcowy. Ściany rysowane są łańcuchem, aż naciśniesz Esc lub klikniesz dwukrotnie. Spacja daje różdżkę: kliknij wewnątrz obrysu, a ściana podąży za nim.
- **Linia odniesienia** (zewnątrz, środek, wewnątrz) określa, którą stronę ściany rysujesz.
- **F** odwraca ścianę, tak że warstwy zmieniają stronę.
- Ściany łukowe, pochyłe i podwójnie pochyłe oraz ściany o profilu złożonym wybiera się w polu informacyjnym.
- Zakończenie ściany (proste, okrągłe lub ukośne) ustawia się we właściwościach.
- Słupki i łaty pojawiają się w ścianach drewnianych automatycznie, gdy włączone jest **Widok → Szkielet i krokwie automatycznie** (zob. Konstrukcja drewniana).

## Stropy, dachy i powłoki
<!-- verktøy: dekke, tak, skall, hull, gulvdekke -->
**Strop** rysuje się jako obrys. **Otwór w stropie** tworzy otwory. **Dach** rysuje się jako obrys z nachyleniem każdej krawędzi, co daje dachy kopertowe, dwuspadowe i jednospadowe. **Powłoka (dach łukowy)** daje dachy beczkowe, sklepienia i kopuły. Ściany można dopasować do dachu lub stropu powyżej (**Góra podąża za kondygnacją wyżej** i dopasowanie do dachu).

## Słupy i belki
<!-- verktøy: soyle, bjelke -->
**Słup** wstawia się jednym kliknięciem, **Belka** dwoma. Wybierz profil i materiał (drewno, drewno klejone, stal, beton). Belki mogą być łukowe i mieć otwory (**Edycja → Otwór w belce …**). Kontrola rozpiętości we właściwościach pokazuje, czy przekrój wystarcza (zob. Analiza i kontrola).

## Drzwi i okna
<!-- verktøy: dor, vindu, hjornevindu, takvindu, utsparing -->
Wybierz **Drzwi** lub **Okno**, typ i kliknij na ścianę. Wymiary, wysokość parapetu i kierunek otwierania ustawia się w polu informacyjnym. **F** odwraca, **Shift+F** zmienia stronę zawiasów. Luz między ościeżnicą a otworem w stanie surowym ustawia się we właściwościach. **Okno narożne** wstawia się w narożnik ściany. **Otwór w ścianie** tworzy otwory i wnęki w ścianach. **Okno dachowe** i **Lukarna** wstawia się w dach.

## Schody, rampy i balustrady
<!-- verktøy: trapp, rampe, rekkverk -->
**Schody** rysuje się proste, L, U, zabiegowe lub kręcone. Balustrady można umieścić na schodach lub narysować dowolnie. **Rampa** rysowana jest wzdłuż linii z nachyleniem.

## Ściana osłonowa
<!-- verktøy: glassfasade -->
Narysuj ścianę osłonową jak ścianę. Wielkość siatki, rygle i typy pól (szkło, panel, drzwi) ustawia się w polu informacyjnym i można je potem zmieniać dla każdego pola.

## Pomieszczenia i strefy
<!-- verktøy: rom, sone -->
**Pomieszczenie** rysuje się obrysem lub różdżką (spacja + kliknięcie wewnątrz ścian). Pomieszczenie otrzymuje numer, nazwę, powierzchnię i wysokość. Pomieszczenia są używane w zestawieniu pomieszczeń, powierzchniach, płytkach, rzucie sufitu, strefach pożarowych i analizie ewakuacji.

## Morph i własne formy
<!-- verktøy: morph -->
**Morph (dowolna forma)** to dowolna forma 3D z uchwytami. **Projekt → Operacje logiczne …** odejmuje, przecina i łączy formy. **Projekt → Zapisz zaznaczenie jako obiekt …** zamienia zaznaczone elementy we własny obiekt biblioteczny.

## Obiekty i biblioteka
<!-- verktøy: objekt, lampe -->
**Obiekt** pobiera z biblioteki meble, armaturę sanitarną, kuchnię, meble zewnętrzne i inne wyposażenie. **Plik → Importuj meble i wyposażenie …** dodaje własne obiekty. Lampy są źródłami światła w renderingu (lumeny, temperatura barwowa, rozsył).

## Dodatki dachu i elewacji
<!-- verktøy: takrenner, snofanger, pipe, stigetrinn, vindski, forkantbord, kassebord, torvlist, balkong, carport -->
Rynny, płotki śniegowe, komin ze stopniami, wiatrownice, deski czołowe, gzymsy i listwy darniowe dodaje się do zaznaczonych dachów. **Balkon** i **Wiata i pergola** powstają dwoma kliknięciami.

## Typy i elementy
**Projekt → Typy i warstwy …** pokazuje wszystkie typy. Przycisk **Elementy** otwiera okno ze wszystkimi typami elementów, w którym można wyszukiwać, używać, edytować i tworzyć nowe oraz porządkować je we własnych grupach. Pipeta pobiera typ z elementu, strzykawka przenosi go na zaznaczone elementy.

## Instalacje
<!-- verktøy: kanal, ror, stige, ventil, aggregat, elektro, kabel -->
W **Instalacje** są **Kanał** i **Rura** (rysowane punkt po punkcie z systemem, wymiarem i wysokością osi), **Pion**, **Nawiewnik**, **Centrala**, **Elektryka** i **Kabel**. **Pion** wstawia się jednym kliknięciem; biegnie od podłogi bieżącej kondygnacji do sufitu wybranej kondygnacji. Tam, gdzie rury i kanały przechodzą przez ściany i stropy, proponowane są otwory (zob. Analiza i kontrola).
