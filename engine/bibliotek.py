# ViddeArch – objektbiblioteket, ordnet i pakker som i ArchiCAD. Mål i meter, vanlige norske størrelser.
# Hvert objekt: (IFC-klasse, predefinert type, deler, farge). Del: [x, y, z, b, d, h] (boks) eller ["c", cx, cy, z, r, h] (sylinder).
# Origo er nederst i venstre hjørne bak, x langs bredden, y innover fra veggen.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.

HVIT, TRE, GRÅ, MØRK, STOFF, GRØNN, METALL, GLASS = (0.97, 0.97, 0.97), (0.74, 0.58, 0.40), (0.75, 0.76, 0.78), (0.25, 0.26, 0.29), (0.55, 0.58, 0.66), (0.35, 0.55, 0.30), (0.6, 0.62, 0.65), (0.75, 0.85, 0.9)


def benk(b, d=0.6, h=0.9):
    return [[0, 0, 0.1, b, d - 0.02, h - 0.13], [0, 0, h - 0.03, b, d, 0.03], [0.02, 0.05, 0, b - 0.04, d - 0.1, 0.1]]


KATEGORIER = {
    "Bad og sanitær": {
        "WC gulvstående": ("IfcSanitaryTerminal", "TOILETPAN", [[0.02, 0.15, 0, 0.36, 0.5, 0.4], [0, 0, 0.4, 0.4, 0.2, 0.4]], HVIT),
        "WC vegghengt": ("IfcSanitaryTerminal", "TOILETPAN", [[0.02, 0.0, 0.25, 0.36, 0.55, 0.17], [0, 0, 0.0, 0.4, 0.12, 1.1]], HVIT),
        "Servant 60": ("IfcSanitaryTerminal", "WASHHANDBASIN", [[0, 0, 0.7, 0.6, 0.45, 0.15]], HVIT),
        "Servant med skap 80": ("IfcSanitaryTerminal", "WASHHANDBASIN", [[0, 0, 0.3, 0.8, 0.45, 0.55], [0, 0, 0.85, 0.8, 0.47, 0.05]], HVIT),
        "Dusj 90 × 90": ("IfcSanitaryTerminal", "SHOWER", [[0, 0, 0, 0.9, 0.9, 0.03]], (0.85, 0.9, 0.95)),
        "Dusj 100 × 100 med glassvegger": ("IfcSanitaryTerminal", "SHOWER", [[0, 0, 0, 1.0, 1.0, 0.03], [0.99, 0, 0, 0.01, 1.0, 2.0], [0, 0.99, 0, 1.0, 0.01, 2.0]], GLASS),
        "Badekar 170": ("IfcSanitaryTerminal", "BATH", [[0, 0, 0, 1.7, 0.75, 0.55]], HVIT),
        "Urinal": ("IfcSanitaryTerminal", "URINAL", [[0, 0, 0.5, 0.36, 0.3, 0.6]], HVIT),
        "Vaskemaskin": ("IfcElectricAppliance", "WASHINGMACHINE", [[0, 0, 0, 0.6, 0.6, 0.85]], HVIT),
        "Tørketrommel": ("IfcElectricAppliance", "TUMBLEDRYER", [[0, 0, 0, 0.6, 0.6, 0.85]], HVIT),
        "Skyllekar": ("IfcSanitaryTerminal", "SINK", [[0, 0, 0.6, 0.6, 0.5, 0.3]], METALL),
        "Stellebord": ("IfcFurniture", "TABLE", [[0, 0, 0.85, 0.9, 0.7, 0.05], [0, 0, 0, 0.9, 0.05, 0.85]], HVIT),
    },
    "Kjøkken": {
        "Benkeskap 30": ("IfcFurniture", "USERDEFINED", benk(0.3), (0.93, 0.93, 0.91)),
        "Benkeskap 40": ("IfcFurniture", "USERDEFINED", benk(0.4), (0.93, 0.93, 0.91)),
        "Benkeskap 60": ("IfcFurniture", "USERDEFINED", benk(0.6), (0.93, 0.93, 0.91)),
        "Benkeskap 80": ("IfcFurniture", "USERDEFINED", benk(0.8), (0.93, 0.93, 0.91)),
        "Kjøkkenbenk 60": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 0.6, 0.6, 0.87], [0, 0, 0.87, 0.6, 0.62, 0.03]], (0.93, 0.93, 0.91)),
        "Oppvaskkum 80": ("IfcSanitaryTerminal", "SINK", benk(0.8) + [[0.15, 0.1, 0.75, 0.5, 0.4, 0.15]], METALL),
        "Oppvaskmaskin": ("IfcElectricAppliance", "DISHWASHER", benk(0.6), METALL),
        "Komfyr 60": ("IfcElectricAppliance", "ELECTRICCOOKER", [[0, 0, 0, 0.6, 0.6, 0.9]], METALL),
        "Overskap 60": ("IfcFurniture", "USERDEFINED", [[0, 0.25, 1.45, 0.6, 0.35, 0.7]], (0.93, 0.93, 0.91)),
        "Ventilator 60": ("IfcElectricAppliance", "USERDEFINED", [[0, 0.1, 1.55, 0.6, 0.5, 0.15], [0.2, 0.25, 1.7, 0.2, 0.2, 0.6]], METALL),
        "Høyskap 60": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 0.6, 0.6, 2.1]], (0.93, 0.93, 0.91)),
        "Kjøleskap": ("IfcElectricAppliance", "REFRIGERATOR", [[0, 0, 0, 0.6, 0.6, 1.85]], (0.9, 0.9, 0.92)),
        "Kjøl og frys høyskap": ("IfcElectricAppliance", "FRIDGE_FREEZER", [[0, 0, 0, 0.6, 0.6, 2.0]], (0.9, 0.9, 0.92)),
        "Kjøkkenøy 180 × 90": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 1.8, 0.9, 0.87], [-0.05, -0.05, 0.87, 1.9, 1.0, 0.03]], (0.93, 0.93, 0.91)),
    },
    "Stue": {
        "Sofa 2-seter": ("IfcFurniture", "SOFA", [[0, 0, 0, 1.6, 0.9, 0.42], [0, 0.7, 0, 1.6, 0.2, 0.8], [0, 0, 0, 0.18, 0.9, 0.6], [1.42, 0, 0, 0.18, 0.9, 0.6]], STOFF),
        "Sofa 3-seter": ("IfcFurniture", "SOFA", [[0, 0, 0, 2.2, 0.9, 0.42], [0, 0.7, 0, 2.2, 0.2, 0.8], [0, 0, 0, 0.2, 0.9, 0.6], [2.0, 0, 0, 0.2, 0.9, 0.6]], STOFF),
        "Hjørnesofa": ("IfcFurniture", "SOFA", [[0, 0, 0, 2.6, 0.9, 0.42], [0, 0.7, 0, 2.6, 0.2, 0.8], [0, -1.0, 0, 0.9, 1.0, 0.42], [0, -1.0, 0, 0.2, 1.9, 0.8]], STOFF),
        "Lenestol": ("IfcFurniture", "CHAIR", [[0, 0, 0, 0.8, 0.8, 0.42], [0, 0.62, 0, 0.8, 0.18, 0.85], [0, 0, 0, 0.14, 0.8, 0.6], [0.66, 0, 0, 0.14, 0.8, 0.6]], STOFF),
        "Salongbord": ("IfcFurniture", "TABLE", [[0, 0, 0.38, 1.2, 0.6, 0.04], [0.05, 0.05, 0, 1.1, 0.5, 0.38]], TRE),
        "TV-benk": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 1.8, 0.4, 0.45]], MØRK),
        "Bokhylle 80": ("IfcFurniture", "SHELF", [[0, 0, 0, 0.8, 0.3, 2.0]], TRE),
        "Peisovn": ("IfcFlowTerminal", "USERDEFINED", [["c", 0.25, 0.25, 0, 0.25, 1.1], ["c", 0.25, 0.25, 1.1, 0.075, 1.4]], MØRK),
    },
    "Soverom": {
        "Seng 90": ("IfcFurniture", "BED", [[0, 0, 0, 0.9, 2.0, 0.45], [0, 1.9, 0, 0.9, 0.1, 0.8]], (0.85, 0.82, 0.75)),
        "Seng 120": ("IfcFurniture", "BED", [[0, 0, 0, 1.2, 2.0, 0.45], [0, 1.9, 0, 1.2, 0.1, 0.8]], (0.85, 0.82, 0.75)),
        "Seng 150": ("IfcFurniture", "BED", [[0, 0, 0, 1.5, 2.0, 0.45], [0, 1.9, 0, 1.5, 0.1, 0.8]], (0.85, 0.82, 0.75)),
        "Dobbeltseng 180": ("IfcFurniture", "BED", [[0, 0, 0, 1.8, 2.0, 0.45], [0, 1.9, 0, 1.8, 0.1, 0.8]], (0.85, 0.82, 0.75)),
        "Seng 90": ("IfcFurniture", "BED", [[0, 0, 0, 0.9, 2.0, 0.45], [0, 1.9, 0, 0.9, 0.1, 0.8]], (0.85, 0.82, 0.75)),
        "Nattbord": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 0.45, 0.4, 0.55]], TRE),
        "Garderobeskap 50": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 0.5, 0.6, 2.1]], HVIT),
        "Garderobeskap 100": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 1.0, 0.6, 2.1]], HVIT),
        "Kommode": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 0.8, 0.5, 0.9]], TRE),
    },
    "Spise og kontor": {
        "Spisebord 4 pers": ("IfcFurniture", "TABLE", [[0, 0, 0.7, 1.2, 0.8, 0.04], [0.05, 0.05, 0, 0.06, 0.06, 0.7], [1.09, 0.05, 0, 0.06, 0.06, 0.7], [0.05, 0.69, 0, 0.06, 0.06, 0.7], [1.09, 0.69, 0, 0.06, 0.06, 0.7]], TRE),
        "Spisebord": ("IfcFurniture", "TABLE", [[0, 0, 0.7, 1.8, 0.9, 0.04], [0.05, 0.05, 0, 0.06, 0.06, 0.7], [1.69, 0.05, 0, 0.06, 0.06, 0.7], [0.05, 0.79, 0, 0.06, 0.06, 0.7], [1.69, 0.79, 0, 0.06, 0.06, 0.7]], TRE),
        "Spisebord 8 pers": ("IfcFurniture", "TABLE", [[0, 0, 0.7, 2.4, 1.0, 0.04], [0.05, 0.05, 0, 0.06, 0.06, 0.7], [2.29, 0.05, 0, 0.06, 0.06, 0.7], [0.05, 0.89, 0, 0.06, 0.06, 0.7], [2.29, 0.89, 0, 0.06, 0.06, 0.7]], TRE),
        "Rundt bord Ø110": ("IfcFurniture", "TABLE", [["c", 0.55, 0.55, 0.7, 0.55, 0.04], ["c", 0.55, 0.55, 0, 0.05, 0.7]], TRE),
        "Stol": ("IfcFurniture", "CHAIR", [[0, 0, 0.42, 0.45, 0.45, 0.04], [0, 0.41, 0.42, 0.45, 0.04, 0.45], [0.02, 0.02, 0, 0.04, 0.04, 0.42], [0.39, 0.02, 0, 0.04, 0.04, 0.42], [0.02, 0.39, 0, 0.04, 0.04, 0.42], [0.39, 0.39, 0, 0.04, 0.04, 0.42]], TRE),
        "Skrivebord 160": ("IfcFurniture", "DESK", [[0, 0, 0.72, 1.6, 0.8, 0.03], [0, 0, 0, 0.04, 0.8, 0.72], [1.56, 0, 0, 0.04, 0.8, 0.72]], (0.9, 0.9, 0.9)),
        "Kontorstol": ("IfcFurniture", "CHAIR", [["c", 0.3, 0.3, 0, 0.3, 0.05], ["c", 0.3, 0.3, 0.05, 0.03, 0.4], [0.05, 0.05, 0.45, 0.5, 0.5, 0.06], [0.05, 0.5, 0.5, 0.5, 0.05, 0.55]], MØRK),
        "Arkivskap": ("IfcFurniture", "FILECABINET", [[0, 0, 0, 0.8, 0.45, 1.2]], GRÅ),
    },
    "Tilgjengelighet": {
        "Rullestol": ("IfcFurniture", "USERDEFINED", [["c", 0.05, 0.25, 0, 0.3, 0.03], ["c", 0.65, 0.25, 0, 0.3, 0.03], [0.05, 0.05, 0.45, 0.6, 0.45, 0.04], [0.05, 0.45, 0.45, 0.6, 0.05, 0.45]], MØRK),
        "Rullator": ("IfcFurniture", "USERDEFINED", [[0, 0, 0, 0.6, 0.7, 0.9]], METALL),
    },
    "Teknisk": {
        "Varmtvannsbereder 200 l": ("IfcTank", "STORAGE", [["c", 0.28, 0.28, 0, 0.28, 1.4]], HVIT),
        "Varmtvannsbereder 300 l": ("IfcTank", "STORAGE", [["c", 0.3, 0.3, 0, 0.3, 1.8]], HVIT),
        "Radiator 1000 × 600": ("IfcSpaceHeater", "RADIATOR", [[0, 0.03, 0.15, 1.0, 0.1, 0.6]], HVIT),
        "Varmepumpe innedel": ("IfcUnitaryEquipment", "SPLITSYSTEM", [[0, 0, 2.0, 0.9, 0.25, 0.3]], HVIT),
        "Varmepumpe utedel": ("IfcUnitaryEquipment", "SPLITSYSTEM", [[0, 0, 0.2, 0.85, 0.35, 0.65]], GRÅ),
        "Sentralstøvsuger": ("IfcElectricAppliance", "VACUUMCLEANER", [["c", 0.15, 0.15, 0.4, 0.15, 0.6]], GRÅ),
        "Fordelerskap rør i rør": ("IfcFlowController", "USERDEFINED", [[0, 0, 0.3, 0.6, 0.15, 0.6]], HVIT),
    },
    "Brann og rømning": {
        "Brannslukker 6 kg": ("IfcFireSuppressionTerminal", "FIREHYDRANT", [["c", 0.08, 0.08, 0.8, 0.08, 0.5]], (0.85, 0.12, 0.12)),
        "Brannslange skap": ("IfcFireSuppressionTerminal", "HOSEREEL", [[0, 0, 0.8, 0.7, 0.25, 0.7]], (0.85, 0.12, 0.12)),
        "Nødlys / ledelys": ("IfcLightFixture", "SECURITYLIGHTING", [[0, 0, 2.3, 0.35, 0.05, 0.15]], (0.2, 0.75, 0.3)),
    },
    "Ute og landskap": {
        "Bil (personbil)": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0.2, 1.8, 4.5, 0.7], [0.1, 1.2, 0.9, 1.6, 2.2, 0.55]], (0.3, 0.35, 0.45)),
        "Parkeringsplass 2,5 × 5": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0, 2.5, 5.0, 0.01]], (0.45, 0.45, 0.47)),
        "Sykkel": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0.3, 0.05, 1.75, 0.7]], MØRK),
        "Tre lite": ("IfcGeographicElement", "USERDEFINED", [["c", 0, 0, 0, 0.1, 2.0], ["c", 0, 0, 2.0, 1.2, 2.2]], GRØNN),
        "Tre stort": ("IfcGeographicElement", "USERDEFINED", [["c", 0, 0, 0, 0.2, 3.0], ["c", 0, 0, 3.0, 2.5, 4.5]], GRØNN),
        "Busk": ("IfcGeographicElement", "USERDEFINED", [["c", 0, 0, 0, 0.6, 1.0]], GRØNN),
        "Benk ute": ("IfcFurniture", "USERDEFINED", [[0, 0, 0.45, 1.8, 0.45, 0.05], [0, 0.4, 0.45, 1.8, 0.05, 0.45], [0.1, 0, 0, 0.06, 0.45, 0.45], [1.64, 0, 0, 0.06, 0.45, 0.45]], TRE),
        "Piknikbord med benker": ("IfcFurniture", "USERDEFINED", [[0, 0.3, 0.72, 1.8, 0.8, 0.04], [0, 0, 0.42, 1.8, 0.28, 0.04], [0, 1.12, 0.42, 1.8, 0.28, 0.04], [0.1, 0, 0, 0.06, 1.4, 0.42], [1.64, 0, 0, 0.06, 1.4, 0.42]], TRE),
        "Sandkasse 2 × 2": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0, 2.0, 0.1, 0.3], [0, 1.9, 0, 2.0, 0.1, 0.3], [0, 0.1, 0, 0.1, 1.8, 0.3], [1.9, 0.1, 0, 0.1, 1.8, 0.3], [0.1, 0.1, 0, 1.8, 1.8, 0.2]], (0.86, 0.80, 0.62)),
        "Huskestativ (2 husker)": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0, 0.1, 0.1, 2.3], [3.2, 0, 0, 0.1, 0.1, 2.3], [0, 0, 2.3, 3.3, 0.1, 0.1], [0.7, -0.1, 0.45, 0.45, 0.3, 0.04], [2.1, -0.1, 0.45, 0.45, 0.3, 0.04]], (0.45, 0.30, 0.20)),
        "Sklie": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0, 1.0, 1.0, 1.5], [0.25, 1.0, 0.1, 0.5, 2.4, 0.05]], (0.85, 0.30, 0.25)),
        "Lekehus": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0, 1.6, 1.6, 1.4], [-0.1, -0.1, 1.4, 1.8, 1.8, 0.3]], (0.85, 0.65, 0.35)),
        "Grill": ("IfcBuildingElementProxy", "USERDEFINED", [["c", 0.3, 0.3, 0, 0.03, 0.7], ["c", 0.3, 0.3, 0.7, 0.3, 0.25]], MØRK),
        "Sykkelstativ 5 plasser": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0, 2.0, 0.05, 0.35], [0, 0, 0, 0.05, 0.5, 0.35], [1.95, 0, 0, 0.05, 0.5, 0.35]], (0.55, 0.57, 0.6)),
        "Plantekasse 1,2 × 0,6": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0, 1.2, 0.6, 0.6]], (0.50, 0.38, 0.25)),
        "Postkassestativ 4": ("IfcBuildingElementProxy", "USERDEFINED", [[0.3, 0.05, 0, 0.08, 0.08, 1.0], [0, 0, 1.0, 1.4, 0.35, 0.45]], (0.3, 0.35, 0.4)),
        "Avfallsdunk 240 l": ("IfcBuildingElementProxy", "USERDEFINED", [[0, 0, 0, 0.58, 0.73, 1.07]], (0.2, 0.4, 0.25)),
        "Solcellepanel": ("IfcSolarDevice", "SOLARPANEL", [[0, 0, 0, 1.0, 1.7, 0.04]], (0.1, 0.15, 0.3)),
    },
    "Mennesker": {
        "Person stående": ("IfcBuildingElementProxy", "USERDEFINED", [["c", 0.25, 0.15, 0, 0.18, 1.45], ["c", 0.25, 0.15, 1.5, 0.11, 0.25]], (0.55, 0.6, 0.7)),
        "Person sittende": ("IfcBuildingElementProxy", "USERDEFINED", [["c", 0.25, 0.25, 0.45, 0.18, 0.8], ["c", 0.25, 0.25, 1.28, 0.11, 0.24]], (0.55, 0.6, 0.7)),
    },
    "Heis": {
        "Heis 8 personer (1100 × 1400)": ("IfcTransportElement", "ELEVATOR", [[0, 0, 0, 1.1, 1.4, 2.2]], (0.7, 0.72, 0.76)),
        "Heis båre (1100 × 2100)": ("IfcTransportElement", "ELEVATOR", [[0, 0, 0, 1.1, 2.1, 2.2]], (0.7, 0.72, 0.76)),
    },
}

BIBLIOTEK = {navn: obj for kat in KATEGORIER.values() for navn, obj in kat.items()}
KATEGORI_AV = {navn: kat for kat, objs in KATEGORIER.items() for navn in objs}
