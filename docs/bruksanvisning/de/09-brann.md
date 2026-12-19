# Brand und Flucht

## Brandabschnitte
Wählen Sie einen Raum. Unter **Brandabschnitt** in den Eigenschaften geben Sie den Abschnitt ein (zum Beispiel BA1) und wählen Typ (Brandabschnitt, Fluchtweg, Treppenraum, Technikraum, Wohneinheit) und Feuerwiderstand (EI 30, EI 60 …). Mehrere Räume können in einem Abschnitt liegen.

## Brandschutzklasse der Bauteile
Wände, Decken, Türen und Fenster haben das Feld **Brandschutzklasse** (EI/REI für Wände und Decken, EI2 xx-Sa/CSa für Türen). Die Klasse wird in IFC als FireRating gespeichert.

## Prüfung der Brandschutztrennungen
**Listen → Brand** zeigt die Abschnitte und alle Wände und Türen zwischen zwei Abschnitten: Die Wand soll mindestens den Feuerwiderstand des Abschnitts haben und die Tür darin eine eigene Klasse. Außenwände zählen nicht als Trennungen. Die Prüfung ist orientierend mit eigenen Regeln – der Brandschutzplaner legt Abschnitte und Klassen fest.

## Brandschutzplan
Gibt es Brandabschnitte, erhält jedes Geschoss einen **Brandschutzplan** in der Projektmappe: die Abschnitte farbig, die Trennwände mit roter gestrichelter Linie und Klasse, Türklassen und eine Legende.

## Fluchtweglänge
**Listen → Brand** zeigt die längste Gehstrecke von jedem Raum zum nächsten Ausgang – eine Tür in einer Außenwand oder ein Raum vom Typ Fluchtweg oder Treppenraum. Der Weg führt um Wände herum und durch Türen. Die Grenze wird in der Liste eingestellt (Standard 30 m). Der **Fluchtwegplan** je Geschoss zeigt die Strecke als Farbkarte von Grün bis Rot. Gibt es keinen Weg nach draußen, steht es in der Liste.
