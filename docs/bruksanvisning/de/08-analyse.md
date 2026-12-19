# Analyse und Prüfung

## Prüfung und norwegische Anforderungen
**Dokument → Gegen norwegische Anforderungen prüfen** und **Prüfung** (F6) gehen das Modell mit eigenen Regeln durch: Raumhöhe, Tageslicht, Türbreiten, Schwellen, Rampen, Geländer, Rettungsfenster und mehr. Das Regelwerk wird unter **Optionen → Projekteinstellungen → Regelwerk für Prüfung** gewählt.

## Spannweitenprüfung für Träger
<!-- verktøy: bjelke -->
Wählen Sie einen Träger. Das Eigenschaftenfeld zeigt Last, Spannweite und ob die Abmessung reicht für Holz (C24), Brettschichtholz (GL30c), Stahl (S355, IPE/HEA/HEB) und Beton (B30 mit Bewehrung). Ist sie zu klein, wird eine passende Abmessung vorgeschlagen, und **Anwenden** tauscht sie aus.

## Bewehrung und Biegeliste
Wählen Sie einen Betonträger, eine Decke oder Wand und drücken Sie **Bewehrung einfügen**. Längseisen, Bügel und Matten werden mit Betondeckung, Durchmesser und Abstand eingefügt. Die Biegeliste steht je Bauteil und unter **Listen → Biegeliste**. Der Tragwerksplaner bemisst die Bewehrung.

## Kollisionen und IFC-Prüfung
Die Prüfung findet Kollisionen zwischen Bauteilen, auch mit Referenzmodellen, und kann sie als BCF speichern. **Datei → IFC-Prüfung und Reparatur …** findet Fehler in IFC-Dateien und schlägt vor, was automatisch und was von Hand behoben werden muss.

## Barrierefreiheit
<!-- verktøy: snusirkel, snurektangel, uudor, uuterskel, uurampe, uusoner -->
Wendekreise und Wenderechtecke werden im Grundriss gezeichnet, und die Prüfungen für lichte Türbreite, Schwellen, Rampensteigung und die Zonen zeigen, was korrigiert werden muss.

## Energie und Mengen
Die Listen zeigen U-Werte, Energie und Mengen je Bauteil und je NS-3451-Code. Die Mengen können im Kalkulationsprogramm weiterverwendet werden.

## Durchbrüche für Rohre und Kanäle
Wo Rohre und Kanäle durch Wände und Steigleitungen durch Decken führen, schlägt das Programm einen Durchbruch mit Spiel vor (Standard 50 mm je Seite). **Listen → Durchbrüche für Leitungen** zeigt die Durchbrüche mit Nummer, Maß, Mittenhöhe und Unterkante, und **Fehlende Durchbrüche erstellen** legt sie als Wandöffnungen an. Jedes Geschoss mit Leitungen erhält einen **Durchbruchsplan** in der Projektmappe: vorgeschlagene Durchbrüche orange, erstellte grün. 

## Schallprüfung zwischen Nutzungseinheiten
Wände und Decken haben das Feld **Schallschutzklasse** (R'w in dB) in den Eigenschaften. **Listen → Schall** zeigt alle Wände und Decken, die zwei Einheiten oder eine Einheit von Gemeinschaftsflächen trennen, und prüft die Klasse gegen die Anforderung, die Sie in der Liste einstellen (Standard 55 dB). Die Decke wird gegen alle Einheiten im Geschoss darunter geprüft. Die Prüfung ist orientierend mit eigenen Regeln – der Akustiker legt die Anforderungen fest.

## Barrierefreiheit
<!-- verktøy: snusirkel, uusoner, uuauto -->
Unter **Barrierefreiheit** zeichnen Sie einen **Wendekreis** und andere freie Zonen, und **Zonen prüfen** zeigt, ob etwas im Weg steht. **Wendekreise platzieren** findet Bäder und WCs ohne Wendekreis, setzt einen Ø1500 dort, wo er frei von Wänden und am Boden stehender Einrichtung passt, und meldet Räume, in die er nicht passt. Jedes Geschoss mit Zonen, Bädern oder WCs erhält einen **Barrierefreiheitsplan** in der Projektmappe: freie Zonen grün, Zonen mit Hindernissen rot, die lichte Breite an jeder Tür und eine Zusammenfassung. Die Prüfung ist eine Orientierung nach eigenen Regeln.

## Statik
<!-- verktøy: statikk -->
**Statik** (unter Tragwerk und im Menü Haustechnik) berechnet die tragenden Stützen und Träger als 3D-Rahmen. Querschnitt und Material kommen aus den Typen (Stahl, Bauholz, Brettschichtholz, LVL und Beton), und die Querschnittswerte werden aus den Profilmaßen berechnet. Die Lasten sind Eigengewicht, Eigenlast aus den Schichten in Decken und Dächern, Nutzlast nach Kategorie (Wohnen, Büro, Versammlung, Laden, Lager …), Schnee- und Windlast sowie eigene Lasten auf dem gewählten Bauteil. Unter **Lastannahmen für den Standort** geben Sie Gemeinde, Höhe über dem Meer und die Schnee- und Windwerte für die Gemeinde ein; das Programm berechnet die Schneelast für die Höhe, den Formbeiwert für die Dachneigung und den Böengeschwindigkeitsdruck für Geländekategorie und Gebäudehöhe. Die Lasten werden für Tragfähigkeit und Gebrauchstauglichkeit kombiniert, mit Schadensfolgeklasse. Jedes Bauteil erhält eine Ausnutzung für Querschnitt, Schub, Knicken, Biegedrillknicken (Stahl), Biegung mit kmod und Kriechen (Holz) sowie Biegung und Druck (Beton), und die Durchbiegung wird mit dem Grenzwert verglichen. **Modell nach Ausnutzung einfärben** zeigt Grün, Gelb und Rot. Die Berechnung ist eine Orientierung – die Lastableitung aus Decken ist vereinfacht, und der Planer trägt die Verantwortung.

## Unterzeichnung
<!-- verktøy: signering -->
Berechnungen und Prüfungen brauchen eine verantwortliche Person. Öffnen Sie **TGA → Unterzeichnung …**. Statik, Brandschutz, U-Wert und Energie, Schallschutz und Barrierefreiheit stehen jeweils in einer eigenen Zeile. Wählen Sie Ihre Rolle (zum Beispiel Tragwerksplanung oder Architektur) und drücken Sie **Unterzeichnen**. Name und Unternehmen stammen aus dem angemeldeten Konto. Ist ein Unternehmen angegeben, ist das Unternehmen verantwortlich, und die unterzeichnende Person wird mit angezeigt. Beim Unterzeichnen wird ein Fingerabdruck des Ergebnisses gespeichert. Ändert sich das Modell so, dass das Ergebnis abweicht, wird die Zeile als **Nach Unterzeichnung geändert** markiert, und der Assistent meldet es, bis die verantwortliche Person geprüft und **Erneut unterzeichnen** gedrückt hat. Die Unterschriften sind in der IFC-Datei enthalten, können im Schriftfeld mit dem Feld Unterzeichnet angezeigt werden, und **Bericht speichern** erstellt eine Übersicht aller Unterschriften.
