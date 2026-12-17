// Tekstene i ViddeArch på de fire språkene (norsk er grunnlaget).
export type Sprak = "nb" | "en" | "de" | "pl";
export const SPRAK: { kode: Sprak; navn: string }[] = [
  { kode: "nb", navn: "Norsk" }, { kode: "en", navn: "English" }, { kode: "de", navn: "Deutsch" }, { kode: "pl", navn: "Polski" },
];

const O: Record<string, [string, string, string]> = {
  // [en, de, pl]
  "Nytt prosjekt": ["New project", "Neues Projekt", "Nowy projekt"],
  "Åpne": ["Open", "Öffnen", "Otwórz"],
  "Lagre": ["Save", "Speichern", "Zapisz"],
  "Lagre som": ["Save as", "Speichern unter", "Zapisz jako"],
  "Angre": ["Undo", "Rückgängig", "Cofnij"],
  "Gjør om": ["Redo", "Wiederholen", "Ponów"],
  "Plan": ["Plan", "Grundriss", "Rzut"],
  "3D": ["3D", "3D", "3D"],
  "Vis alt": ["Zoom to fit", "Alles zeigen", "Pokaż wszystko"],
  "Velg": ["Select", "Auswahl", "Zaznacz"],
  "Vegg": ["Wall", "Wand", "Ściana"],
  "Dekke": ["Slab", "Decke", "Strop"],
  "Dør": ["Door", "Tür", "Drzwi"],
  "Vindu": ["Window", "Fenster", "Okno"],
  "Flytt": ["Move", "Verschieben", "Przesuń"],
  "Slett": ["Delete", "Löschen", "Usuń"],
  "Etasjer": ["Storeys", "Geschosse", "Kondygnacje"],
  "Ny etasje": ["New storey", "Neues Geschoss", "Nowa kondygnacja"],
  "Navn": ["Name", "Name", "Nazwa"],
  "Kote": ["Elevation", "Höhe", "Rzędna"],
  "Legg til": ["Add", "Hinzufügen", "Dodaj"],
  "Avbryt": ["Cancel", "Abbrechen", "Anuluj"],
  "Egenskaper": ["Properties", "Eigenschaften", "Właściwości"],
  "Ingenting valgt": ["Nothing selected", "Nichts ausgewählt", "Nic nie zaznaczono"],
  "{0} valgt": ["{0} selected", "{0} ausgewählt", "Zaznaczono: {0}"],
  "Klasse": ["Class", "Klasse", "Klasa"],
  "Type": ["Type", "Typ", "Typ"],
  "Etasje": ["Storey", "Geschoss", "Kondygnacja"],
  "Lag": ["Layers", "Schichten", "Warstwy"],
  "Lengde": ["Length", "Länge", "Długość"],
  "Høyde": ["Height", "Höhe", "Wysokość"],
  "Tykkelse": ["Thickness", "Dicke", "Grubość"],
  "Bredde": ["Width", "Breite", "Szerokość"],
  "Brystning": ["Sill height", "Brüstungshöhe", "Wysokość parapetu"],
  "Slagretning": ["Swing", "Anschlag", "Kierunek otwierania"],
  "Venstre": ["Left", "Links", "Lewe"],
  "Høyre": ["Right", "Rechts", "Prawe"],
  "Egenskapssett": ["Property sets", "Eigenschaftssätze", "Zestawy właściwości"],
  "Ny type": ["New type", "Neuer Typ", "Nowy typ"],
  "Materiale": ["Material", "Material", "Materiał"],
  "Legg til lag": ["Add layer", "Schicht hinzufügen", "Dodaj warstwę"],
  "Opprett": ["Create", "Erstellen", "Utwórz"],
  "Veggtype": ["Wall type", "Wandtyp", "Typ ściany"],
  "Dekketype": ["Slab type", "Deckentyp", "Typ stropu"],
  "Uten type": ["No type", "Ohne Typ", "Bez typu"],
  "Lys": ["Light", "Hell", "Jasny"],
  "Mørk": ["Dark", "Dunkel", "Ciemny"],
  "Språk": ["Language", "Sprache", "Język"],
  "Starter tegnemotoren …": ["Starting the drawing engine …", "Zeichen-Engine wird gestartet …", "Uruchamianie silnika rysunku …"],
  "Laster modellen …": ["Loading the model …", "Modell wird geladen …", "Wczytywanie modelu …"],
  "{0} elementer": ["{0} elements", "{0} Elemente", "Elementów: {0}"],
  "Lagret": ["Saved", "Gespeichert", "Zapisano"],
  "Tegnemotoren stoppet. Start programmet på nytt.": ["The drawing engine stopped. Restart the program.", "Die Zeichen-Engine wurde beendet. Programm neu starten.", "Silnik rysunku zatrzymał się. Uruchom program ponownie."],
  "Klikk på et element for å velge det. Shift legger til.": ["Click an element to select it. Shift adds.", "Klicken Sie auf ein Element. Umschalt fügt hinzu.", "Kliknij element, aby go zaznaczyć. Shift dodaje."],
  "Klikk startpunktet for veggen.": ["Click the wall's start point.", "Klicken Sie den Anfangspunkt der Wand.", "Kliknij punkt początkowy ściany."],
  "Klikk neste punkt, eller skriv lengden i mm og trykk Enter. Esc avslutter.": ["Click the next point, or type the length in mm and press Enter. Esc ends.", "Nächsten Punkt klicken oder Länge in mm eingeben und Enter drücken. Esc beendet.", "Kliknij następny punkt albo wpisz długość w mm i naciśnij Enter. Esc kończy."],
  "Klikk hjørnene i dekket. Klikk det første punktet eller trykk Enter for å lukke.": ["Click the corners of the slab. Click the first point or press Enter to close.", "Klicken Sie die Ecken der Decke. Ersten Punkt klicken oder Enter zum Schließen.", "Kliknij narożniki stropu. Kliknij pierwszy punkt lub naciśnij Enter, aby zamknąć."],
  "Pek på en vegg og klikk for å sette inn.": ["Point at a wall and click to insert.", "Auf eine Wand zeigen und klicken zum Einfügen.", "Wskaż ścianę i kliknij, aby wstawić."],
  "Velg det som skal flyttes først.": ["Select what to move first.", "Zuerst auswählen, was verschoben werden soll.", "Najpierw zaznacz, co przesunąć."],
  "Klikk punktet du flytter fra.": ["Click the point to move from.", "Klicken Sie den Ausgangspunkt.", "Kliknij punkt bazowy."],
  "Klikk punktet du flytter til.": ["Click the point to move to.", "Klicken Sie den Zielpunkt.", "Kliknij punkt docelowy."],
  "Kan ikke endres parametrisk (modellen har fri form).": ["Cannot be edited parametrically (free-form geometry).", "Nicht parametrisch bearbeitbar (Freiform).", "Nie można edytować parametrycznie (dowolna geometria)."],
  "Fest til rutenett": ["Snap to grid", "Am Raster fangen", "Przyciągaj do siatki"],
  "Ny versjon {0} er klar": ["New version {0} is ready", "Neue Version {0} ist bereit", "Nowa wersja {0} jest gotowa"],
  "Oppdater nå": ["Update now", "Jetzt aktualisieren", "Aktualizuj teraz"],
  "Senere": ["Later", "Später", "Później"],
  "Laster ned …": ["Downloading …", "Wird heruntergeladen …", "Pobieranie …"],
  "Ikke lagret": ["Not saved", "Nicht gespeichert", "Nie zapisano"],
  "Ukjent": ["Unknown", "Unbekannt", "Nieznany"],
  "Navigator": ["Navigator", "Navigator", "Nawigator"],
  "Typer": ["Types", "Typen", "Typy"],
  "Fri form": ["Free form", "Freiform", "Dowolna forma"],
  "Parametrisk": ["Parametric", "Parametrisch", "Parametryczny"],
  "Under utvikling – steg 1": ["In development – step 1", "In Entwicklung – Schritt 1", "W budowie – etap 1"],
  "Ny modell med to etasjer": ["New model with two storeys", "Neues Modell mit zwei Geschossen", "Nowy model z dwiema kondygnacjami"],
};

let aktiv: Sprak = "nb";
export function settSprak(s: Sprak) { aktiv = s; document.documentElement.lang = s === "nb" ? "nb" : s; }
export function sprak() { return aktiv; }
export function t(s: string, ...a: (string | number)[]) {
  const o = O[s];
  let u = aktiv === "nb" || !o ? s : o[{ en: 0, de: 1, pl: 2 }[aktiv as "en" | "de" | "pl"]];
  a.forEach((v, i) => { u = u.replace(`{${i}}`, String(v)); });
  return u;
}
/** Norsk vist navn for IFC-klasser (oversettes som andre tekster). */
const KLASSER: Record<string, string> = {
  IfcWall: "Vegg", IfcWallStandardCase: "Vegg", IfcSlab: "Dekke", IfcDoor: "Dør", IfcWindow: "Vindu",
};
export function klasseNavn(k: string) { return KLASSER[k] ? t(KLASSER[k]) : k.replace(/^Ifc/, ""); }
