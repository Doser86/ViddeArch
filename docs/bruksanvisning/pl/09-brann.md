# Pożar i ewakuacja

## Strefy pożarowe
Zaznacz pomieszczenie. W **Strefa pożarowa** we właściwościach wpisz strefę (np. SP1) i wybierz typ (strefa pożarowa, droga ewakuacyjna, klatka schodowa, pomieszczenie techniczne, lokal mieszkalny) oraz odporność ogniową (EI 30, EI 60 …). Kilka pomieszczeń może należeć do jednej strefy.

## Klasa ogniowa elementów
Ściany, stropy, drzwi i okna mają pole **Klasa ogniowa** (EI/REI dla ścian i stropów, EI2 xx-Sa/CSa dla drzwi). Klasa jest zapisywana w IFC jako FireRating.

## Kontrola oddzieleń pożarowych
**Zestawienia → Ppoż.** pokazuje strefy oraz wszystkie ściany i drzwi między dwiema strefami: ściana powinna mieć co najmniej odporność strefy, a drzwi w niej własną klasę. Ściany zewnętrzne nie są liczone jako oddzielenia. Kontrola jest orientacyjna, według własnych reguł – strefy i klasy ustala rzeczoznawca ppoż.

## Plan pożarowy
Gdy istnieją strefy pożarowe, każda kondygnacja otrzymuje **Plan pożarowy** w mapie projektu: strefy w kolorach, ściany oddzielające czerwoną przerywaną linią z klasą, klasy drzwi i legendę.

## Odległość ewakuacji
**Zestawienia → Ppoż.** pokazuje najdłuższą drogę z każdego pomieszczenia do najbliższego wyjścia – drzwi w ścianie zewnętrznej lub pomieszczenia typu droga ewakuacyjna lub klatka schodowa. Droga prowadzi wokół ścian i przez drzwi. Limit ustawia się na liście (domyślnie 30 m). **Plan ewakuacji** dla każdej kondygnacji pokazuje odległość jako mapę kolorów od zielonego do czerwonego. Gdy nie ma drogi wyjścia, lista to pokazuje.
