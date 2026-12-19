# Analiza i kontrola

## Kontrola i wymagania norweskie
**Dokumentacja → Sprawdź wymagania norweskie** i **Kontrola** (F6) sprawdzają model według własnych reguł: wysokość pomieszczeń, światło dzienne, szerokość drzwi, progi, rampy, balustrady, okna ewakuacyjne i więcej. Zbiór reguł wybiera się w **Opcje → Ustawienia projektu → Zbiór reguł do kontroli**.

## Kontrola rozpiętości belek
<!-- verktøy: bjelke -->
Zaznacz belkę. Panel właściwości pokazuje obciążenie, rozpiętość i czy przekrój wystarcza dla drewna (C24), drewna klejonego (GL30c), stali (S355, IPE/HEA/HEB) i betonu (B30 ze zbrojeniem). Gdy jest za mały, proponowany jest odpowiedni przekrój, a **Zastosuj** go podmienia.

## Zbrojenie i wykaz stali
Zaznacz belkę, strop lub ścianę betonową i naciśnij **Dodaj zbrojenie**. Pręty podłużne, strzemiona i siatki dodaje się z otuliną, średnicą i rozstawem. Wykaz stali jest dla każdego elementu oraz w **Zestawienia → Wykaz stali**. Zbrojenie projektuje konstruktor.

## Kolizje i sprawdzanie IFC
Kontrola znajduje kolizje między elementami, także z modelami referencyjnymi, i może zapisać je jako BCF. **Plik → Sprawdzanie i naprawa IFC …** znajduje błędy w plikach IFC i podpowiada, co da się naprawić automatycznie, a co ręcznie.

## Projektowanie uniwersalne
<!-- verktøy: snusirkel, snurektangel, uudor, uuterskel, uurampe, uusoner -->
Okręgi i prostokąty manewrowe rysuje się na rzucie, a kontrole szerokości drzwi w świetle, progów, nachylenia ramp i stref pokazują, co trzeba poprawić.

## Energia i ilości
Zestawienia pokazują współczynniki U, energię i ilości dla elementów i kodów NS 3451. Ilości można dalej wykorzystać w programie kosztorysowym.

## Otwory na rury i kanały
Tam, gdzie rury i kanały przechodzą przez ściany, a piony przez stropy, program proponuje otwór z luzem (domyślnie 50 mm z każdej strony). **Zestawienia → Otwory na instalacje** pokazuje otwory z numerem, wymiarem, wysokością osi i dolną krawędzią, a **Utwórz brakujące otwory** tworzy je jako otwory w ścianach. Każda kondygnacja z instalacjami otrzymuje **Plan otworów** w mapie projektu: proponowane otwory na pomarańczowo, utworzone na zielono. 

## Kontrola akustyczna między lokalami
Ściany i stropy mają we właściwościach pole **Klasa akustyczna** (R'w w dB). **Zestawienia → Akustyka** pokazuje wszystkie ściany i stropy oddzielające dwa lokale lub lokal od części wspólnej i sprawdza klasę względem wymagania ustawionego na liście (domyślnie 55 dB). Strop sprawdzany jest względem wszystkich lokali na kondygnacji poniżej. Kontrola jest orientacyjna według własnych reguł – wymagania ustala akustyk.

## Projektowanie uniwersalne
<!-- verktøy: snusirkel, uusoner, uuauto -->
W grupie **Projektowanie uniwersalne** rysujesz **Okrąg obrotu** i inne wolne strefy, a **Sprawdź strefy** pokazuje, czy coś przeszkadza. **Umieść okręgi obrotu** znajduje łazienki i WC bez okręgu obrotu, umieszcza Ø1500 tam, gdzie mieści się z dala od ścian i wyposażenia stojącego na podłodze, i zgłasza pomieszczenia, w których się nie mieści. Każda kondygnacja ze strefami, łazienkami lub WC otrzymuje **Plan dostępności** w mapie projektu: wolne strefy na zielono, strefy z przeszkodami na czerwono, szerokość przejścia przy każdych drzwiach i podsumowanie. Kontrola ma charakter pomocniczy i opiera się na własnych regułach.

## Statyka
<!-- verktøy: statikk -->
**Statyka** (w Konstrukcji i w menu Instalacje) oblicza nośne słupy i belki jako ramę 3D. Przekrój i materiał pochodzą z typów (stal, drewno konstrukcyjne, drewno klejone, LVL i beton), a charakterystyki przekroju są obliczane z wymiarów profilu. Obciążenia to ciężar własny, obciążenie stałe z warstw stropów i dachów, obciążenie użytkowe wg kategorii (mieszkania, biura, zgromadzenia, sklepy, magazyny …), śnieg i wiatr oraz własne obciążenia na wybranym elemencie. W polu **Podstawa obciążeń dla lokalizacji** wpisujesz gminę, wysokość n.p.m. i wartości śniegu i wiatru dla gminy; program oblicza obciążenie śniegiem dla wysokości, współczynnik kształtu dla kąta dachu i szczytowe ciśnienie prędkości dla kategorii terenu i wysokości budynku. Obciążenia są kombinowane dla stanu granicznego nośności i użytkowalności, z klasą konsekwencji. Każdy element otrzymuje wytężenie dla przekroju, ścinania, wyboczenia, zwichrzenia (stal), zginania z kmod i pełzaniem (drewno) oraz zginania i ściskania (beton), a ugięcie porównuje się z granicą. **Koloruj model według wytężenia** pokazuje kolor zielony, żółty i czerwony. Obliczenia mają charakter orientacyjny – przekazywanie obciążeń ze stropów jest uproszczone, a odpowiedzialność ponosi projektant.

## Podpisywanie
<!-- verktøy: signering -->
Obliczenia i kontrole muszą mieć osobę odpowiedzialną. Otwórz **Instalacje → Podpisywanie …**. Statyka, pożar, współczynnik U i energia, akustyka oraz projektowanie uniwersalne mają osobne wiersze. Wybierz swoją rolę (na przykład konstruktor lub architekt) i naciśnij **Podpisz**. Imię i nazwisko oraz firma pochodzą z konta, na którym jesteś zalogowany. Jeśli podano firmę, odpowiada firma, a osoba, która podpisała, jest wyświetlana razem z nią. Przy podpisie zapisywany jest odcisk wyniku. Jeśli model zmieni się tak, że wynik będzie inny, wiersz zostanie oznaczony **Zmieniono po podpisaniu**, a przewodnik informuje o tym, dopóki osoba odpowiedzialna nie sprawdzi i nie naciśnie **Podpisz ponownie**. Podpisy są zawarte w pliku IFC, można je pokazać w tabliczce rysunkowej polem Podpisano, a **Zapisz raport** tworzy zestawienie wszystkich podpisów.
