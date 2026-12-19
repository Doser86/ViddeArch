# Koordinatensystem und Absteckung

## Projekt mit der Karte verknüpfen
**Optionen → Projekteinstellungen → Koordinatensystem und Nullpunkt …** verknüpft den Projektnullpunkt (0, 0, 0) mit einem Punkt der Karte:
- System: EUREF89 UTM Zone 32, 33 oder 35 oder NTM Zone 5–30
- Nord, Ost und Höhe in NN2000
- Drehung: der Winkel von der Ostachse der Karte zur x-Achse des Projekts, gegen den Uhrzeigersinn

**Aus Breiten- und Längengrad vorschlagen** berechnet den Punkt aus den Projektinformationen und berücksichtigt Meridiankonvergenz und Nordwinkel. Die Koordinaten werden in der IFC-Datei gespeichert. Die Statusleiste zeigt N und O für den Cursor, und der Lageplan erhält eine Nullpunktmarke. Prüfen Sie vor der Verwendung in einem Projekt an einem bekannten Punkt.

## Absteckungsplan und Absteckdaten
Ist das Koordinatensystem eingestellt, erhält die Projektmappe einen **Absteckungsplan** mit nummerierten Ecken des Fußabdrucks, Stützen und Achsschnittpunkten und einer Tabelle mit N, O und H. **Projekteinstellungen → Absteckdaten (CSV) …** speichert die Punktliste für den Vermesser.

## Achsen
<!-- verktøy: akse, aksesystem -->
**Achse** und **Rastersystem** ergeben das Raster. Die Achsen erscheinen in allen Grundrissen, und ihre Schnittpunkte gehen in die Absteckung ein.
