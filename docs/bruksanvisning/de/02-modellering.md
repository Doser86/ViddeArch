# Modellieren

## Wände
<!-- verktøy: vegg -->
Wählen Sie **Wand**, wählen Sie im Infofenster einen Wandtyp und klicken Sie Anfangs- und Endpunkt. Wände werden als Kette gezeichnet, bis Sie Esc drücken oder doppelklicken. Die Leertaste gibt den Zauberstab: Klicken Sie in einen Umriss, und die Wand folgt ihm.
- Die **Referenzlinie** (außen, Mitte, innen) bestimmt, welche Seite der Wand Sie zeichnen.
- **F** dreht die Wand um, sodass die Schichten die Seite wechseln.
- Gebogene, schräge und doppelt schräge Wände und Wände mit komplexem Profil werden im Infofenster gewählt.
- Das Wandende (gerade, rund oder schräg) wird in den Eigenschaften eingestellt.
- Ständer und Lattung entstehen in Holzwänden automatisch, wenn **Ansicht → Ständerwerk und Sparren automatisch** eingeschaltet ist (siehe Holzwerk).

## Decken, Dächer und Schalen
<!-- verktøy: dekke, tak, skall, hull, gulvdekke -->
**Decke** wird als Umriss gezeichnet. **Deckenöffnung** erzeugt Öffnungen. **Dach** wird als Umriss mit Neigung je Kante gezeichnet, so entstehen Walm-, Sattel- und Pultdächer. **Schale (gewölbtes Dach)** ergibt Tonnendächer, Gewölbe und Kuppeln. Wände können an das Dach oder die Decke darüber angepasst werden (**Oberkante folgt Geschoss darüber** und an Dach anpassen).

## Stützen und Träger
<!-- verktøy: soyle, bjelke -->
**Stütze** wird mit einem Klick gesetzt, **Träger** mit zwei. Wählen Sie Profil und Material (Holz, Brettschichtholz, Stahl, Beton). Träger können gebogen sein und Löcher bekommen (**Bearbeiten → Loch im Träger …**). Die Spannweitenprüfung in den Eigenschaften zeigt, ob die Abmessung reicht (siehe Analyse und Prüfung).

## Türen und Fenster
<!-- verktøy: dor, vindu, hjornevindu, takvindu, utsparing -->
Wählen Sie **Tür** oder **Fenster**, einen Typ und klicken Sie auf die Wand. Maße, Brüstung und Aufschlag werden im Infofenster eingestellt. **F** dreht um, **Umschalt+F** wechselt die Bandseite. Die Fuge zwischen Zarge und Rohbauöffnung wird in den Eigenschaften eingestellt. **Eckfenster** wird in eine Wandecke gesetzt. **Wandöffnung** erzeugt Löcher und Nischen in Wänden. **Dachfenster** und **Gaube** werden ins Dach gesetzt.

## Treppen, Rampen und Geländer
<!-- verktøy: trapp, rampe, rekkverk -->
**Treppe** wird gerade, als L, U, gewendelt oder als Spindeltreppe gezeichnet. Geländer können auf die Treppe gesetzt oder frei gezeichnet werden. **Rampe** wird entlang einer Linie mit Steigung gezeichnet.

## Vorhangfassade
<!-- verktøy: glassfasade -->
Zeichnen Sie die Vorhangfassade wie eine Wand. Rastergröße, Riegel und Feldtypen (Glas, Paneel, Tür) werden im Infofenster eingestellt und können danach je Feld geändert werden.

## Räume und Zonen
<!-- verktøy: rom, sone -->
**Raum** wird mit einem Umriss oder dem Zauberstab gezeichnet (Leertaste + Klick innerhalb der Wände). Der Raum erhält Nummer, Name, Fläche und Höhe. Räume werden im Raumbuch, in den Flächen, bei Fliesen, im Deckenspiegel, in Brandabschnitten und in der Fluchtweganalyse verwendet.

## Morph und eigene Formen
<!-- verktøy: morph -->
**Morph (freie Form)** ist eine freie 3D-Form mit Griffen. **Entwurf → Boolesche Operationen …** zieht ab, schneidet und vereinigt Formen. **Entwurf → Auswahl als Objekt speichern …** macht die ausgewählten Bauteile zu einem eigenen Bibliotheksobjekt.

## Objekte und Bibliothek
<!-- verktøy: objekt, lampe -->
**Objekt** holt Möbel, Sanitärobjekte, Küche, Außenmöbel und andere Ausstattung aus der Bibliothek. **Datei → Möbel und Ausstattung importieren …** holt eigene Objekte. Lampen sind Lichtquellen beim Rendern (Lumen, Farbtemperatur, Streuung).

## Dach- und Fassadenzubehör
<!-- verktøy: takrenner, snofanger, pipe, stigetrinn, vindski, forkantbord, kassebord, torvlist, balkong, carport -->
Dachrinnen, Schneefänge, Schornstein mit Trittstufen, Windbretter, Stirnbretter, Gesimse und Torfleisten werden auf die ausgewählten Dächer gesetzt. **Balkon** und **Carport und Pergola** entstehen mit zwei Klicks.

## Typen und Elemente
**Entwurf → Typen und Schichten …** zeigt alle Typen. Die Schaltfläche **Elemente** öffnet ein Fenster mit allen Elementtypen, in dem Sie suchen, verwenden, bearbeiten und neue anlegen und sie in eigenen Gruppen ordnen können. Die Pipette übernimmt den Typ von einem Bauteil, die Spritze überträgt ihn auf die ausgewählten Bauteile.

## TGA
<!-- verktøy: kanal, ror, stige, ventil, aggregat, elektro, kabel -->
Unter **TGA** finden Sie **Kanal** und **Rohr** (Punkt für Punkt mit System, Abmessung und Mittenhöhe gezeichnet), **Steigleitung**, **Luftauslass**, **Lüftungsgerät**, **Elektro** und **Kabel**. **Steigleitung** wird mit einem Klick gesetzt und reicht vom Boden des aktuellen Geschosses bis zur Decke des gewählten Geschosses. Wo Rohre und Kanäle durch Wände und Decken führen, werden Durchbrüche vorgeschlagen (siehe Analyse und Prüfung).
