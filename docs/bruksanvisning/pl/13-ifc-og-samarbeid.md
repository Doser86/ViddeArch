# IFC, import i współpraca

## IFC
Projekt jest zapisywany jako IFC. **Plik → Otwórz IFC z innego programu i konwertuj …** zamienia modele z innych programów w edytowalne elementy. **Sprawdzanie i naprawa IFC** pokazuje błędy i naprawia to, co da się naprawić automatycznie. Można sprawdzać wymagania IDS oraz czytać i zapisywać zagadnienia BCF.

## Jakość IFC – droga do dobrego modelu IFC
**Jakość IFC** (w menu Plik i na górze karty Przewodnik) to lista kontrolna w siedmiu krokach: **Podstawy**, **Struktura i kondygnacje**, **Typy i materiały**, **Klasyfikacja**, **Właściwości**, **Pomieszczenia i powierzchnie** oraz **Geometria i plik IFC**. Każdy punkt mówi, czego brakuje i dlaczego ma to znaczenie dla innych branż, z przyciskiem **Widok** dla danych elementów i **Napraw automatycznie** tam, gdzie można to bezpiecznie naprawić (na przykład ściany zewnętrzne według krawędzi zewnętrznej oraz nośne słupy i belki). Procent rośnie z czasem, a gdy wszystko jest zielone, pojawia się **Gotowy do IFC**. Ostatni krok zawiera wyniki **Sprawdzanie i naprawa IFC**. W polu **Model będzie używany przez** wybierasz odbiorcę – **Wszystkie branże**, **Konstruktor**, **Instalacje sanitarne i elektryczne**, **Wykonawca i kosztorys** lub **Eksploatacja i utrzymanie** – a lista pokazuje tylko to, czego ten odbiorca potrzebuje, z własnymi punktami, takimi jak model analityczny dla konstruktora, wysokości pomieszczeń dla instalacji i informacje o produktach dla eksploatacji. **Zapisz raport …** zapisuje listę kontrolną jako stronę, którą można wydrukować lub wysłać razem z modelem. Tam, gdzie program może zaproponować poprawkę, pojawia się **Zobacz propozycje**: lista pokazuje, co się zmieni, zaznaczasz to, co akceptujesz, a **Zastosuj wybrane** wprowadza zmianę. Dotyczy to nazwy projektu i budynku oraz adresu z informacji o projekcie, kategorii pomieszczenia na podstawie jego nazwy (Bad → łazienka, Stue → pokój dzienny itd.) oraz oznaczenia nośnego dla słupów, belek, ścian zewnętrznych i stropów. O ścianach wewnętrznych decydujesz sam. **Utwórz wymagania IDS …** tworzy plik IDS z wymaganiami z listy odbiorcy, aby odbiorca mógł sam sprawdzić model. **Eksportuj IFC dla odbiorcy …** zapisuje plik IFC, wymagania IDS i raport obok siebie, a wcześniej ostrzega, jeśli któreś punkty nie są zielone.

## DWG, DXF, PDF i chmury punktów
**Plik → Ściany z rzutu (DWG/DXF) …** tworzy ściany z rzutu. DWG i DXF można używać jako podkładów i eksportować. PDF można wstawić jako podkład. **Plik → Chmura punktów …** czyta LAS, PLY i XYZ/PTS/TXT.

## Modele referencyjne
**Plik → Modele referencyjne i BCF** dodaje modele innych branż do kontroli i kolizji.

## Moduły
**Edycja → Moduły (identyczne mieszkania) …** zamienia identyczne jednostki w moduły aktualizowane razem.

## Współpraca w tym samym modelu
Kilka osób może pracować w tym samym projekcie przez wspólny folder. Elementy są rezerwowane automatycznie przy zmianie. Wysyłasz i pobierasz zmiany, prosisz o elementy zarezerwowane przez innych i widzisz w kolorze, kto ma co.

## Eksport
**Plik → Eksportuj …** (Ctrl+Shift+E) zapisuje IFC, PDF, DXF, DWG, SVG i obrazy. **Rysunki do wniosku …** zbiera potrzebne rysunki.
