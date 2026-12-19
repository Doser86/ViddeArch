# Grundstück und Landschaft

## Gelände
<!-- verktøy: terreng, terrengpunkt -->
**Gelände** wird als Umriss gezeichnet, und **Höhenpunkt** gibt Höhen. **Datei → Gelände aus Messpunkten (CSV, XYZ, LandXML) …** erstellt das Gelände aus einer Punktdatei des Vermessers. Textdateien können Punktnummern, Semikolon, Tabulator oder Leerzeichen und Dezimalkomma haben. Kartenkoordinaten (N/O) werden in das Projekt umgerechnet, wenn das Koordinatensystem eingestellt ist. Die Fläche geht durch die Messpunkte.

## Geländeflächen und Bepflanzung
<!-- verktøy: terrengflate, vegetasjon, vei, grense, nabobygg -->
**Geländefläche** ergibt Rasen, Kies, Asphalt, Pflaster und mehr, eben oder dem Gelände folgend. **Bäume und Sträucher** werden mit einem Klick gesetzt, Hecken mit zwei. **Straße**, **Grundstücksgrenze** und **Nachbargebäude** gehören zum Lageplan.

## Bordsteine, Mauern, Zäune und Parkplätze
<!-- verktøy: kantstein, stottemur, gjerde, parkering, landskap -->
Punkt für Punkt gezeichnet; Enter beendet.
- **Bordstein** folgt dem Gelände.
- **Stützmauer** hat das Gelände links der Zeichenrichtung, eine feste Oberkante oder eine Höhe über Gelände.
- **Zaun** mit Typ und Höhe.
- **Parkplätze** werden entlang der Fahrgasse mit Breite, Länge, Seite und zuerst der Anzahl Behindertenparkplätze angelegt. Jeder Platz ist ein PARKING-Raum in IFC mit Nummer, und die Behindertenparkplätze erhalten ein Zeichen im Grundriss. Die Maße sind eigene Ausgangswerte – kommunale Vorgaben gelten.

## Baugrube
<!-- verktøy: byggegrop -->
**Baugrube** (Landschaft → Analyse) hebt das Gelände unter dem Gebäude mit ebener Sohle, Arbeitsraum und Böschungen bis zum Gelände aus. Der Aushub in m³ geht in die Massenberechnung ein. Der Geotechniker legt die Böschungen fest.

## Massenberechnung, Gefälle und Außenaufenthaltsfläche
<!-- verktøy: masseberegning, fallanalyse, mua, landskapsliste -->
- **Massenberechnung** – Abtrag und Auftrag für jede planierte Fläche und die Baugrube.
- **Gefälle und Oberflächenwasser** – Gefälle vom Gebäude weg entlang der Fassaden, Gefällepfeile und Tiefpunkte.
- **Außenaufenthaltsfläche (MUA)** – mit eigenen Kriterien für Mindestbreite, größte Neigung und Flächenarten.
- **Bepflanzung und Mengen** – Pflanzliste und Mengen für Flächen und Linien.

## Außenmöbel und Spiel
<!-- verktøy: utemobler -->
Die Bibliothek enthält Picknicktisch, Sandkasten, Schaukel, Rutsche, Spielhaus, Grill, Fahrradständer, Pflanzkasten und Briefkastenanlage.

## Höhenlinien
Das Gelände erhält im Lageplan Höhenlinien, berechnet aus der Geländeoberfläche selbst. **Datei → Höhenlinien …** schaltet sie ein und aus und legt die Äquidistanz fest (0,25–5 m, Standard 0,5 m). Jede fünfte Linie ist dicker, und volle Meter werden beschriftet.
