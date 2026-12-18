# ViddeArch – prosjektmal med norske standardtyper (vegger, dekker, tak, dører og vinduer).
# Oppbyggingene er vanlige eksempler til å tegne med. Brann-, lyd- og U-verdier står ikke her:
# de avhenger av produktene og må dokumenteres av den prosjekterende.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.

# materiale -> (kategori, farge)
MAT = {
    "Kledning tre": ("wood", (0.80, 0.68, 0.50)),
    "Lufting": ("air", (0.85, 0.88, 0.95)),
    "Lekter og lufting": ("air", (0.85, 0.88, 0.95)),
    "Vindsperre": ("membrane", (0.55, 0.62, 0.70)),
    "Stendere og isolasjon": ("insulation", (0.96, 0.86, 0.55)),
    "Installasjonssjikt med isolasjon": ("insulation", (0.97, 0.90, 0.65)),
    "Dampsperre": ("membrane", (0.70, 0.70, 0.70)),
    "Gips": ("gypsum", (0.93, 0.93, 0.91)),
    "Brannplate": ("gypsum", (0.95, 0.80, 0.80)),
    "Våtromsplate": ("gypsum", (0.80, 0.90, 0.88)),
    "Membran": ("membrane", (0.30, 0.45, 0.70)),
    "Flis": ("ceramic", (0.92, 0.92, 0.95)),
    "Luftspalte": ("air", (0.85, 0.88, 0.95)),
    "Betong": ("concrete", (0.72, 0.72, 0.72)),
    "Påstøp": ("concrete", (0.78, 0.78, 0.76)),
    "Hulldekke": ("concrete", (0.68, 0.68, 0.70)),
    "Puss": ("plaster", (0.90, 0.88, 0.84)),
    "Lettklinker (Leca)": ("masonry", (0.75, 0.62, 0.52)),
    "EPS-isolasjon": ("insulation", (0.92, 0.95, 0.98)),
    "Mineralull": ("insulation", (0.96, 0.86, 0.55)),
    "Gulvbelegg": ("wood", (0.78, 0.62, 0.42)),
    "Sponplate": ("wood", (0.82, 0.72, 0.55)),
    "Bjelkelag og isolasjon": ("insulation", (0.96, 0.86, 0.55)),
    "Lydbøyler og lekter": ("air", (0.85, 0.88, 0.95)),
    "Radonsperre": ("membrane", (0.30, 0.30, 0.30)),
    "Drenerende pukk": ("aggregate", (0.60, 0.60, 0.58)),
    "Takstein": ("ceramic", (0.62, 0.30, 0.25)),
    "Undertak": ("membrane", (0.35, 0.40, 0.45)),
    "Sperrer og isolasjon": ("insulation", (0.96, 0.86, 0.55)),
    "Takbelegg": ("membrane", (0.25, 0.25, 0.27)),
    "Isolasjon med fall": ("insulation", (0.92, 0.95, 0.98)),
}

G = ("Gips", 0.0125)
# navn -> (gruppe, lag [ (materiale, tykkelse m) ] fra referansesiden, felles egenskaper)
VEGGER = {
    "Yttervegg bindingsverk 198": ("Yttervegg", [("Kledning tre", 0.019), ("Lufting", 0.023), ("Vindsperre", 0.009), ("Stendere og isolasjon", 0.198), ("Dampsperre", 0.0002), G], {"IsExternal": True, "LoadBearing": True}),
    "Yttervegg bindingsverk 198 + 48 installasjon": ("Yttervegg", [("Kledning tre", 0.019), ("Lufting", 0.023), ("Vindsperre", 0.009), ("Stendere og isolasjon", 0.198), ("Dampsperre", 0.0002), ("Installasjonssjikt med isolasjon", 0.048), G], {"IsExternal": True, "LoadBearing": True}),
    "Yttervegg bindingsverk 250": ("Yttervegg", [("Kledning tre", 0.019), ("Lufting", 0.036), ("Vindsperre", 0.009), ("Stendere og isolasjon", 0.250), ("Dampsperre", 0.0002), ("Installasjonssjikt med isolasjon", 0.048), G], {"IsExternal": True, "LoadBearing": True}),
    "Yttervegg betong 200 + 150 isolasjon": ("Yttervegg", [("Puss", 0.015), ("EPS-isolasjon", 0.150), ("Betong", 0.200)], {"IsExternal": True, "LoadBearing": True}),
    "Yttervegg Leca 250 pusset": ("Yttervegg", [("Puss", 0.015), ("Lettklinker (Leca)", 0.250), ("Puss", 0.010)], {"IsExternal": True, "LoadBearing": True}),
    "Innervegg 70": ("Innervegg", [G, ("Stendere og isolasjon", 0.070), G], {"IsExternal": False, "LoadBearing": False}),
    "Innervegg 98": ("Innervegg", [G, ("Stendere og isolasjon", 0.098), G], {"IsExternal": False, "LoadBearing": False}),
    "Innervegg 98, dobbel gips": ("Innervegg", [G, G, ("Stendere og isolasjon", 0.098), G, G], {"IsExternal": False, "LoadBearing": False}),
    "Lydvegg, doble stendere 2 × 70": ("Innervegg", [G, G, ("Stendere og isolasjon", 0.070), ("Luftspalte", 0.010), ("Stendere og isolasjon", 0.070), G, G], {"IsExternal": False, "LoadBearing": False}),
    "Våtromsvegg 98 (flis mot våtrom)": ("Innervegg", [("Flis", 0.008), ("Membran", 0.002), ("Våtromsplate", 0.012), ("Stendere og isolasjon", 0.098), G], {"IsExternal": False, "LoadBearing": False}),
    "Brannvegg 98, 2 × 15 brannplate": ("Innervegg", [("Brannplate", 0.015), ("Brannplate", 0.015), ("Stendere og isolasjon", 0.098), ("Brannplate", 0.015), ("Brannplate", 0.015)], {"IsExternal": False, "LoadBearing": False}),
    "Bærevegg tre 98": ("Bærevegg", [G, ("Stendere og isolasjon", 0.098), G], {"IsExternal": False, "LoadBearing": True}),
    "Betongvegg 150": ("Bærevegg", [("Betong", 0.150)], {"LoadBearing": True}),
    "Betongvegg 200": ("Bærevegg", [("Betong", 0.200)], {"LoadBearing": True}),
    "Betongvegg 250": ("Bærevegg", [("Betong", 0.250)], {"LoadBearing": True}),
    "Murvegg Leca 100 pusset": ("Innervegg", [("Puss", 0.010), ("Lettklinker (Leca)", 0.100), ("Puss", 0.010)], {"IsExternal": False}),
}
# dekker: lag fra oversiden og ned
DEKKER = {
    "Dekke betong 250": ("Dekke", [("Betong", 0.250)], "FLOOR"),
    "Dekke betong 220": ("Dekke", [("Betong", 0.220)], "FLOOR"),
    "Trebjelkelag 250": ("Dekke", [("Gulvbelegg", 0.022), ("Bjelkelag og isolasjon", 0.223), G], "FLOOR"),
    "Etasjeskille tre med lydhimling": ("Dekke", [("Gulvbelegg", 0.014), ("Sponplate", 0.022), ("Bjelkelag og isolasjon", 0.223), ("Lydbøyler og lekter", 0.025), G, G], "FLOOR"),
    "Hulldekke HD265 + 50 påstøp": ("Dekke", [("Gulvbelegg", 0.010), ("Påstøp", 0.050), ("Hulldekke", 0.265)], "FLOOR"),
    "Gulv på grunn 100 betong + 200 EPS": ("Gulv på grunn", [("Gulvbelegg", 0.010), ("Betong", 0.100), ("EPS-isolasjon", 0.200), ("Radonsperre", 0.0005), ("Drenerende pukk", 0.150)], "BASESLAB"),
}
TAK = {
    "Sperretak 223 isolert, takstein": ("Tak", [("Takstein", 0.030), ("Lekter og lufting", 0.072), ("Undertak", 0.003), ("Sperrer og isolasjon", 0.223), ("Dampsperre", 0.0002), ("Lekter og lufting", 0.048), G], "ROOF"),
    "Kompakt tak betong + 300 EPS": ("Tak", [("Takbelegg", 0.006), ("Isolasjon med fall", 0.300), ("Dampsperre", 0.0002), ("Betong", 0.220)], "ROOF"),
}
# dører: navn -> (bredde, høyde, slag, utvendig). Norske modulmål (9×21 = 900 × 2100 mm).
DORER = {
    "Innerdør 8×21": (0.8, 2.1, "SINGLE_SWING_LEFT", False),
    "Innerdør 9×21": (0.9, 2.1, "SINGLE_SWING_LEFT", False),
    "Innerdør 10×21": (1.0, 2.1, "SINGLE_SWING_LEFT", False),
    "Skyvedør 9×21": (0.9, 2.1, "SLIDING_TO_LEFT", False),
    "Dobbel innerdør 2 × 7×21": (1.4, 2.1, "DOUBLE_DOOR_SINGLE_SWING", False),
    "Ytterdør 10×21": (1.0, 2.1, "SINGLE_SWING_LEFT", True),
    "Balkongdør 9×21": (0.9, 2.1, "SINGLE_SWING_LEFT", True),
    "Garasjeport (leddport) 25×21": (2.5, 2.125, "ROLLINGUP", True),
    "Garasjeport (leddport) 50×21": (5.0, 2.125, "ROLLINGUP", True),
    "Innerdør": (1.0, 2.1, "SINGLE_SWING_LEFT", False),
    "Ytterdør": (1.0, 2.1, "SINGLE_SWING_LEFT", True),
}
# vinduer: navn -> (bredde, høyde, brystning)
VINDUER = {
    "Vindu 6×6": (0.6, 0.6, 1.2), "Vindu 10×10": (1.0, 1.0, 0.9), "Vindu 12×12": (1.2, 1.2, 0.9),
    "Vindu 6×12": (0.6, 1.2, 0.9), "Vindu 10×14": (1.0, 1.4, 0.7), "Vindu 12×14": (1.2, 1.4, 0.7),
    "Vindu 18×12": (1.8, 1.2, 0.9), "Vindu 10×21 (franskvindu)": (1.0, 2.1, 0.0), "Vindu": (1.2, 1.2, 0.9),
}
