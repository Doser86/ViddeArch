# IFC, Import und Zusammenarbeit

## IFC
Das Projekt wird als IFC gespeichert. **Datei → IFC aus anderem Programm öffnen und konvertieren …** macht Modelle anderer Programme zu bearbeitbaren Bauteilen. **IFC-Prüfung und Reparatur** zeigt Fehler und behebt, was automatisch behoben werden kann. IDS-Anforderungen können geprüft und BCF-Themen gelesen und geschrieben werden.

## IFC-Qualität – der Weg zu einem guten IFC-Modell
**IFC-Qualität** (im Menü Datei und oben im Register Assistent) ist eine Checkliste in sieben Schritten: **Grundlagen**, **Struktur und Geschosse**, **Typen und Materialien**, **Klassifizierung**, **Eigenschaften**, **Räume und Flächen** und **Geometrie und IFC-Datei**. Jeder Punkt sagt, was fehlt und warum es für die anderen Fachbereiche wichtig ist, mit **Ansicht** für die betroffenen Bauteile und **Automatisch beheben**, wo es sicher behoben werden kann (zum Beispiel Außenwände anhand der Außenkante sowie tragende Stützen und Träger). Der Prozentwert steigt nach und nach, und wenn alles grün ist, steht dort **Bereit für IFC**. Der letzte Schritt enthält die Funde aus **IFC-Prüfung und Reparatur**. Unter **Das Modell wird verwendet von** wählen Sie den Empfänger – **Alle Fachbereiche**, **Tragwerksplaner**, **Haustechnik und Elektro**, **Bauunternehmer und Kalkulation** oder **Betrieb und Instandhaltung** – und die Liste zeigt nur, was dieser Empfänger braucht, mit eigenen Punkten wie dem analytischen Modell für den Tragwerksplaner, Raumhöhen für die Haustechnik und Produktinformationen für den Betrieb. **Bericht speichern …** speichert die Checkliste als Seite, die gedruckt oder mit dem Modell verschickt werden kann. Wo das Programm eine Korrektur vorschlagen kann, steht **Vorschläge ansehen**: Die Liste zeigt, was sich ändert, Sie haken an, was Sie übernehmen, und **Ausgewählte anwenden** führt die Änderung aus. Das gilt für Projekt- und Gebäudename und Adresse aus den Projektangaben, die Raumkategorie aus dem Raumnamen (Bad → Bad/Nassraum, Stue → Wohnraum usw.) und tragend für Stützen, Träger, Außenwände und Decken. Über die Innenwände entscheiden Sie selbst. **IDS-Anforderungen erstellen …** erstellt eine IDS-Datei mit den Anforderungen aus der Liste des Empfängers, damit er das Modell selbst prüfen kann. **IFC für Empfänger exportieren …** speichert IFC-Datei, IDS-Anforderungen und Bericht nebeneinander und warnt vorher, wenn Punkte noch nicht grün sind.

## DWG, DXF, PDF und Punktwolken
**Datei → Wände aus Grundriss (DWG/DXF) …** erzeugt Wände aus einem Grundriss. DWG und DXF können als Hintergrund verwendet und exportiert werden. PDF kann als Hintergrund eingefügt werden. **Datei → Punktwolke …** liest LAS, PLY und XYZ/PTS/TXT.

## Referenzmodelle
**Datei → Referenzmodelle und BCF** fügt Modelle anderer Fachplaner für Prüfungen und Kollisionen hinzu.

## Module
**Bearbeiten → Module (gleiche Wohnungen) …** macht gleiche Einheiten zu Modulen, die gemeinsam aktualisiert werden.

## Zusammenarbeit im selben Modell
Mehrere Personen können über einen gemeinsamen Ordner im selben Projekt arbeiten. Bauteile werden beim Ändern automatisch reserviert. Sie senden und holen Änderungen, fordern Bauteile an, die andere reserviert haben, und sehen farbig, wer was hat.

## Export
**Datei → Exportieren …** (Strg+Umschalt+E) speichert IFC, PDF, DXF, DWG, SVG und Bilder. **Pläne für Bauantrag …** sammelt die benötigten Zeichnungen.
