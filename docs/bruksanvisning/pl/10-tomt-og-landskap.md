# Działka i krajobraz

## Teren
<!-- verktøy: terreng, terrengpunkt -->
**Teren** rysuje się jako obrys, a **Punkt wysokości** podaje wysokości. **Plik → Teren z punktów pomiarowych (CSV, XYZ, LandXML) …** tworzy teren z pliku punktów od geodety. Pliki tekstowe mogą mieć numery punktów, średniki, tabulatory lub spacje i przecinek dziesiętny. Współrzędne mapy (N/E) są przeliczane na projekt, gdy ustawiony jest układ współrzędnych. Powierzchnia przechodzi przez punkty pomiarowe.

## Powierzchnie terenu i roślinność
<!-- verktøy: terrengflate, vegetasjon, vei, grense, nabobygg -->
**Powierzchnia terenu** daje trawnik, żwir, asfalt, kostkę i inne, wyrównane lub dopasowane do terenu. **Drzewa i krzewy** wstawia się jednym kliknięciem, żywopłot dwoma. **Droga**, **Granica działki** i **Budynek sąsiedni** należą do planu sytuacyjnego.

## Krawężniki, mury, ogrodzenia i parkingi
<!-- verktøy: kantstein, stottemur, gjerde, parkering, landskap -->
Rysowane punkt po punkcie; Enter kończy.
- **Krawężnik** podąża za terenem.
- **Mur oporowy** ma teren po lewej stronie kierunku rysowania, stałą rzędną korony lub wysokość nad terenem.
- **Ogrodzenie** z typem i wysokością.
- **Miejsca parkingowe** układa się wzdłuż jezdni z szerokością, długością, stroną i najpierw liczbą miejsc dla niepełnosprawnych. Każde miejsce to pomieszczenie PARKING w IFC z numerem, a miejsca dla niepełnosprawnych mają oznaczenie na rzucie. Wymiary to nasze wartości wyjściowe – obowiązują wymagania gminy.

## Wykop
<!-- verktøy: byggegrop -->
**Wykop** (Krajobraz → Analiza) wykopuje teren pod budynkiem z płaskim dnem, przestrzenią roboczą i skarpami do terenu. Objętość wykopu w m³ wchodzi do bilansu mas ziemnych. Skarpy ustala geotechnik.

## Bilans mas, spadki i powierzchnia rekreacyjna
<!-- verktøy: masseberegning, fallanalyse, mua, landskapsliste -->
- **Bilans mas ziemnych** – wykopy i nasypy dla każdej wyrównanej powierzchni i wykopu.
- **Spadki i wody opadowe** – spadki od budynku wzdłuż elewacji, strzałki spadku i punkty najniższe.
- **Powierzchnia rekreacyjna (MUA)** – z własnymi kryteriami minimalnej szerokości, największego nachylenia i rodzajów powierzchni.
- **Nasadzenia i ilości** – lista roślin i ilości dla powierzchni i linii.

## Meble zewnętrzne i plac zabaw
<!-- verktøy: utemobler -->
Biblioteka ma stół piknikowy, piaskownicę, huśtawkę, zjeżdżalnię, domek, grill, stojak na rowery, donicę i zestaw skrzynek pocztowych.

## Warstwice
Teren otrzymuje warstwice w planie sytuacyjnym, obliczane z samej powierzchni terenu. **Plik → Warstwice …** włącza je i wyłącza oraz ustawia cięcie warstwicowe (0,25–5 m, domyślnie 0,5 m). Co piąta linia jest grubsza, a pełne metry są opisane.
