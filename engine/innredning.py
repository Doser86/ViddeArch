# Innredning: kjøkken- og garderobeskap som parametriske deler med skrog, fronter med fuger, håndtak, sokkel,
# benkeplate, kum, koketopp, stekeovn, kjøleskap og ventilator – slik det ser ut og måles i virkeligheten.
# Alt kan endres etterpå (bredde, høyde, fronter, farger, håndtak). Mål i meter.
# Objektets akser: x langs bredden, y fra frontflaten (y = 0) inn mot veggen (y = dybden), z opp fra gulvet.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import ifcopenshell.api
import ifcopenshell.util.element as uel
import numpy as np

API = ifcopenshell.api.run

FRONTFARGER = {"Hvit": (0.95, 0.95, 0.93), "Lys grå": (0.80, 0.80, 0.78), "Grå": (0.55, 0.56, 0.56), "Antrasitt": (0.22, 0.23, 0.25),
               "Sort": (0.08, 0.08, 0.09), "Eik": (0.74, 0.58, 0.40), "Valnøtt": (0.42, 0.30, 0.20), "Grønn": (0.36, 0.45, 0.38),
               "Blå": (0.25, 0.33, 0.45), "Beige": (0.86, 0.81, 0.72)}
BENKEPLATER = {"Laminat grå": (0.62, 0.62, 0.60), "Laminat hvit": (0.93, 0.93, 0.91), "Eik heltre": (0.74, 0.56, 0.36),
               "Kompaktlaminat sort": (0.12, 0.12, 0.13), "Kvarts hvit": (0.94, 0.94, 0.93), "Kvarts sort": (0.15, 0.15, 0.16),
               "Rustfritt stål": (0.72, 0.73, 0.75)}
HANDTAK = ("Bøyle", "Knott", "Grep i front", "Uten (trykk)")
STALL = (0.72, 0.73, 0.75)
SORT_GLASS = (0.05, 0.05, 0.06)

# art: (navn, standard bredde, dybde, høyde, fronter, kategori)
ARTER = {
    "benkeskap": ("Benkeskap", 0.6, 0.6, 0.9, "dor1", "kjokken"),
    "skuffeskap": ("Skuffeskap", 0.6, 0.6, 0.9, "skuff3", "kjokken"),
    "oppvaskkum": ("Benkeskap med oppvaskkum", 0.8, 0.6, 0.9, "dor2", "kjokken"),
    "komfyr": ("Komfyr med koketopp", 0.6, 0.6, 0.9, "ovn", "kjokken"),
    "oppvaskmaskin": ("Oppvaskmaskin integrert", 0.6, 0.6, 0.9, "hel", "kjokken"),
    "hjorneskap": ("Hjørneskap benk", 0.9, 0.6, 0.9, "hjorne", "kjokken"),
    "overskap": ("Overskap", 0.6, 0.35, 0.7, "dor1", "kjokken"),
    "ventilator": ("Ventilator", 0.6, 0.5, 0.0, "", "kjokken"),
    "hoyskap": ("Høyskap", 0.6, 0.6, 2.1, "dor2h", "kjokken"),
    "kjoleskap": ("Høyskap med kjøl og frys", 0.6, 0.6, 2.1, "kjol", "kjokken"),
    "ovnstaarn": ("Høyskap med stekeovn og mikro", 0.6, 0.6, 2.1, "ovnstaarn", "kjokken"),
    "kjokkenoy": ("Kjøkkenøy", 1.8, 0.9, 0.9, "skuff3", "kjokken"),
    "garderobe": ("Garderobeskap", 1.0, 0.6, 2.1, "dor", "garderobe"),
    "toalett_gulv": ("Toalett gulvstående", 0.36, 0.65, 0.8, "", "bad"),
    "toalett_vegg": ("Toalett vegghengt med innbyggingssisterne", 0.36, 0.55, 0.42, "", "bad"),
    "servant": ("Servant vegghengt", 0.6, 0.46, 0.85, "", "bad"),
    "servantskap": ("Servant med skap", 0.8, 0.47, 0.85, "skuff2", "bad"),
    "speilskap": ("Speilskap", 0.8, 0.15, 0.7, "", "bad"),
    "dusjhjorne": ("Dusjhjørne med glassvegger", 0.9, 0.9, 2.0, "", "bad"),
    "dusjvegg": ("Dusjvegg walk-in", 1.0, 1.2, 2.0, "", "bad"),
    "badekar": ("Badekar", 1.7, 0.75, 0.55, "", "bad"),
    "baderomsskap": ("Høyskap bad", 0.4, 0.35, 1.7, "", "bad"),
    "garderobe_skyve": ("Garderobe med skyvedører", 2.0, 0.65, 2.4, "skyve", "garderobe"),
}

# biblioteksnavn som lages som parametriske deler: navn -> (art, parametre)
BIBLIOTEK_INNREDNING = {
    "Benkeskap 30": ("benkeskap", {"bredde": 0.3}), "Benkeskap 40": ("benkeskap", {"bredde": 0.4}), "Benkeskap 60": ("benkeskap", {"bredde": 0.6}),
    "Benkeskap 80": ("benkeskap", {"bredde": 0.8}), "Kjøkkenbenk 60": ("skuffeskap", {"bredde": 0.6}), "Oppvaskkum 80": ("oppvaskkum", {"bredde": 0.8}),
    "Oppvaskmaskin": ("oppvaskmaskin", {}), "Komfyr 60": ("komfyr", {}), "Overskap 60": ("overskap", {}), "Ventilator 60": ("ventilator", {}),
    "Høyskap 60": ("hoyskap", {}), "Kjøleskap": ("kjoleskap", {}), "Kjøl og frys høyskap": ("kjoleskap", {}), "Kjøkkenøy 180 × 90": ("kjokkenoy", {}),
    "Garderobeskap 50": ("garderobe", {"bredde": 0.5}), "Garderobeskap 100": ("garderobe", {"bredde": 1.0}),
    "WC gulvstående": ("toalett_gulv", {}), "WC vegghengt": ("toalett_vegg", {}), "Servant 60": ("servant", {}),
    "Servant med skap 80": ("servantskap", {}), "Dusj 90 × 90": ("dusjhjorne", {}), "Dusj 100 × 100 med glassvegger": ("dusjhjorne", {"bredde": 1.0, "dybde": 1.0}),
    "Badekar 170": ("badekar", {}),
}

SOKKEL = 0.15
BENKETOPP = 0.03
FRONT = 0.019
FUGE = 0.003


class Innredning:
    # ---------------------------------------------------------------- geometri
    def _innredning_deler(self, art, p):
        """Delene som bokser/sylindre: (form, mål …, stil). Stil: front, skrog, benk, stal, glass, handtak, sokkel, sort, hvitvare."""
        b, d, h = float(p["bredde"]), float(p["dybde"]), float(p["hoyde"])
        deler = []
        boks = lambda x, y, z, bb, dd, hh, s: deler.append(("b", x, y, z, bb, dd, hh, s)) if bb > 1e-4 and dd > 1e-4 and hh > 1e-4 else None
        syl = lambda cx, cy, z, r, hh, s: deler.append(("c", cx, cy, z, r, hh, s))
        handtak = p.get("handtak") or "Bøyle"

        def grep(x0, x1, z0, z1, plass="topp", staaende=False):
            """Håndtak på en front (x0..x1, z0..z1) – bøyle 128 mm cc, knott eller ingenting."""
            if handtak.startswith("Uten") or handtak.startswith("Grep"):
                if handtak.startswith("Grep"):
                    boks(x0, -0.001, z1 - 0.012, x1 - x0, 0.002, 0.012, "sort")  # fresespor i overkant
                return
            cx = (x0 + x1) / 2
            if staaende:
                cx = x1 - 0.04 if plass == "hoyre" else x0 + 0.04
                cz = (z0 + z1) / 2 if (z1 - z0) < 1.0 else z0 + 0.95 - 0.0
                if handtak == "Knott":
                    syl(cx, -0.02, cz, 0.012, 0.0, "handtak")
                    boks(cx - 0.012, -0.025, cz - 0.012, 0.024, 0.025, 0.024, "handtak")
                else:
                    boks(cx - 0.005, -0.028, cz - 0.08, 0.01, 0.028, 0.16, "handtak")
                return
            cz = z1 - 0.045 if plass == "topp" else z0 + 0.045
            if handtak == "Knott":
                boks(cx - 0.012, -0.025, cz - 0.012, 0.024, 0.025, 0.024, "handtak")
            else:
                boks(cx - 0.08, -0.028, cz - 0.005, 0.16, 0.028, 0.01, "handtak")

        def front(x0, x1, z0, z1, stil="front"):
            boks(x0 + FUGE / 2, 0, z0 + FUGE / 2, (x1 - x0) - FUGE, FRONT, (z1 - z0) - FUGE, stil)

        kat = ARTER[art][5]
        if kat == "bad":
            return self._baddeler(art, b, d, h, p, boks, syl, front, grep)
        if art == "ventilator":
            boks(0, 0.0, 1.6, b, d, 0.06, "stal")
            boks(b / 2 - 0.13, d - 0.25, 1.66, 0.26, 0.25, max(0.1, float(p.get("takhoyde", 2.4)) - 1.66), "stal")
            boks(0.05, 0.02, 1.598, b - 0.1, d - 0.08, 0.003, "sort")  # filter
            return deler
        if art == "overskap":
            z0 = float(p.get("underkant", 1.45))
            boks(0, FRONT, z0, b, d - FRONT, h, "skrog")
            n = 2 if b > 0.65 else 1
            for i in range(n):
                xa, xb = b * i / n, b * (i + 1) / n
                front(xa, xb, z0, z0 + h)
                grep(xa, xb, z0, z0 + h, plass="bunn")
            return deler
        if kat == "garderobe":
            boks(0, 0.05, 0, b, d - 0.07, 0.1, "sokkel")
            boks(0, FRONT if art == "garderobe" else 0.06, 0.1, b, d - (FRONT if art == "garderobe" else 0.06), h - 0.1, "skrog")
            if art == "garderobe_skyve":
                n = max(2, round(b / 1.0))
                bw = b / n + 0.02
                for i in range(n):
                    y = 0.0 if i % 2 == 0 else 0.03
                    x = min(b - bw, i * b / n - (0.01 if i else 0))
                    boks(max(0, x), y, 0.1, bw, 0.02, h - 0.1 - 0.04, "front")
                    boks(max(0, x), y - 0.001, 0.1, 0.02, 0.022, h - 0.14, "handtak")  # aluminiumsprofil
                boks(0, 0, h - 0.04, b, 0.06, 0.04, "handtak")  # overskinne
                return deler
            n = max(1, round(b / 0.5))
            for i in range(n):
                xa, xb = b * i / n, b * (i + 1) / n
                front(xa, xb, 0.1, h)
                grep(xa, xb, 0.1, h, plass="hoyre" if i % 2 == 0 else "venstre", staaende=True)
            return deler

        # benk og høyskap: sokkel, skrog, fronter
        hb = h  # overkant benk (med benkeplate)
        hoy = art in ("hoyskap", "kjoleskap", "ovnstaarn")
        boks(0, 0.05, 0, b, d - 0.07, SOKKEL, "sokkel")
        topp_skrog = h if hoy else hb - BENKETOPP
        boks(0, FRONT, SOKKEL, b, d - FRONT, topp_skrog - SOKKEL, "skrog")
        z0, z1 = SOKKEL, topp_skrog
        fr = p.get("fronter") or ARTER[art][4]
        if art == "kjokkenoy":
            boks(-0.02, -0.02, hb - BENKETOPP, b + 0.04, d + 0.3, BENKETOPP, "benk")  # overheng for barkrakker på baksiden
            n = max(1, round(b / 0.6))
            for i in range(n):
                xa, xb = b * i / n, b * (i + 1) / n
                for k_ in range(3):
                    za, zb = z0 + (z1 - z0) * k_ / 3, z0 + (z1 - z0) * (k_ + 1) / 3
                    front(xa, xb, za, zb)
                    grep(xa, xb, za, zb)
            return deler
        if not hoy:
            boks(0, -0.02, hb - BENKETOPP, b, d + 0.02 - 0.005, BENKETOPP, "benk")
        if fr == "skuff3":
            for za, zb in ((z0, z0 + 0.30), (z0 + 0.30, z0 + 0.53), (z0 + 0.53, z1)):
                front(0, b, za, zb)
                grep(0, b, za, zb)
        elif fr == "dor2":
            front(0, b / 2, z0, z1)
            front(b / 2, b, z0, z1)
            grep(0, b / 2, z0, z1)
            grep(b / 2, b, z0, z1)
        elif fr == "ovn":
            front(0, b, z0, z0 + 0.12)  # skuff under ovnen
            grep(0, b, z0, z0 + 0.12)
            front(0, b, z0 + 0.12, z1, "hvitvare")
            boks(0.04, -0.002, z0 + 0.17, b - 0.08, 0.003, z1 - z0 - 0.30, "glass")
            boks(0.05, -0.03, z1 - 0.07, b - 0.1, 0.03, 0.015, "stal")  # ovnshåndtak
            boks(0.0, 0.02, hb, b, 0.52, 0.006, "glass")  # induksjonstopp
            for cx, cy, r in ((b * 0.28, 0.17, 0.085), (b * 0.72, 0.17, 0.075), (b * 0.28, 0.42, 0.07), (b * 0.72, 0.42, 0.1)):
                syl(cx, cy, hb + 0.006, r, 0.0008, "sone")
        elif fr == "hel":
            front(0, b, z0, z1)
            grep(0, b, z0, z1)
        elif fr == "hjorne":
            blind = max(0.0, b - 0.45)
            boks(0, 0, z0, blind, FRONT, z1 - z0, "skrog")
            front(blind, b, z0, z1)
            grep(blind, b, z0, z1)
        elif fr == "kjol":
            zf = z0 + (z1 - z0) * 0.42
            front(0, b, z0, zf)
            front(0, b, zf, z1)
            grep(0, b, z0, zf, plass="topp")
            grep(0, b, zf, z1, plass="bunn")
        elif fr == "ovnstaarn":
            za, zb, zc = z0 + 0.62, z0 + 0.62 + 0.6, z0 + 0.62 + 0.6 + 0.45
            front(0, b, z0, za)
            grep(0, b, z0, za)
            front(0, b, za, zb, "hvitvare")
            boks(0.04, -0.002, za + 0.05, b - 0.08, 0.003, 0.42, "glass")
            boks(0.05, -0.03, zb - 0.07, b - 0.1, 0.03, 0.015, "stal")
            front(0, b, zb, zc, "hvitvare")
            boks(0.04, -0.002, zb + 0.06, b - 0.2, 0.003, 0.3, "glass")
            front(0, b, zc, z1)
            grep(0, b, zc, z1, plass="bunn")
        elif fr == "dor2h":
            front(0, b / 2 if b > 0.65 else b, z0, z1)
            grep(0, b / 2 if b > 0.65 else b, z0, z1, plass="hoyre", staaende=True)
            if b > 0.65:
                front(b / 2, b, z0, z1)
                grep(b / 2, b, z0, z1, plass="venstre", staaende=True)
        else:  # dor1
            front(0, b, z0, z1)
            grep(0, b, z0, z1, plass="topp")
        if art == "oppvaskkum":
            kb, kd = min(0.5, b - 0.15), 0.4
            kx = (b - kb) / 2
            boks(kx, 0.07, hb - 0.18, kb, kd, 0.15, "stal")  # kummen (synlig i snitt)
            boks(kx - 0.01, 0.06, hb, kb + 0.02, kd + 0.02, 0.002, "stal")
            syl(b / 2, 0.53, hb, 0.025, 0.06, "stal")  # armatur
            boks(b / 2 - 0.012, 0.32, hb + 0.25, 0.024, 0.22, 0.02, "stal")
            boks(b / 2 - 0.012, 0.51, hb + 0.06, 0.024, 0.024, 0.21, "stal")
        return deler

    def _baddeler(self, art, b, d, h, p, boks, syl, front, grep):
        """Toalett, servant, speil, dusj og badekar. y = 0 er forkanten (mot rommet), y = dybden er veggen."""
        deler = []
        B = lambda *a: deler.append(("b",) + a) if a[3] > 1e-4 and a[4] > 1e-4 and a[5] > 1e-4 else None
        C = lambda *a: deler.append(("c",) + a)
        if art in ("toalett_gulv", "toalett_vegg"):
            vegg = art == "toalett_vegg"
            cx = b / 2
            z0 = 0.30 if vegg else 0.0
            sete = 0.42 if vegg else 0.40
            r = b / 2
            # skål: rund front + bakdel mot veggen
            C(cx, r + 0.02, max(z0, 0.0) if vegg else 0.18, r, sete - (z0 if vegg else 0.18), "porselen")
            B(cx - r * 0.85, r + 0.02, z0 if vegg else 0.18, r * 1.7, d - r - 0.02 - (0.0 if vegg else 0.17), sete - (z0 if vegg else 0.18), "porselen")
            if not vegg:
                C(cx, r + 0.06, 0.0, r * 0.55, 0.18, "porselen")  # fot
                B(cx - 0.09, r + 0.06, 0.0, 0.18, d - r - 0.23, 0.18, "porselen")
                B(0.0, d - 0.17, sete, b, 0.17, 0.38, "porselen")  # sisterne
                B(cx - 0.03, d - 0.12, sete + 0.38, 0.06, 0.04, 0.008, "handtak")  # spyleknapp
            else:
                B(cx - 0.12, d - 0.005, 1.0, 0.24, 0.005, 0.16, "porselen")  # trykkplate på veggen
                B(cx - 0.05, d - 0.007, 1.06, 0.1, 0.002, 0.05, "handtak")
            C(cx, r + 0.02, sete, r * 0.98, 0.02, "sete")  # sete og lokk
            B(cx - r * 0.8, r + 0.02, sete, r * 1.6, d - r - 0.02 - (0.17 if not vegg else 0.0), 0.02, "sete")
            return deler
        if art in ("servant", "servantskap"):
            topp = h
            if art == "servantskap":
                bunn = 0.4
                B(0, FRONT, bunn, b, d - FRONT - 0.01, topp - 0.12 - bunn, "skrog")
                za = bunn
                zm = bunn + (topp - 0.12 - bunn) / 2
                for z1_, z2_ in ((za, zm), (zm, topp - 0.12)):
                    front(0, b, z1_, z2_)
                    grep(0, b, z1_, z2_)
            # porselensservant med kum
            B(0, -0.01, topp - 0.12, b, d, 0.12, "porselen")
            B(0.06, 0.06, topp - 0.002, b - 0.12, d - 0.2, 0.003, "kum")
            C(b / 2, d - 0.06, topp, 0.022, 0.1, "stal")  # armatur
            B(b / 2 - 0.012, d - 0.2, topp + 0.08, 0.024, 0.15, 0.02, "stal")
            # speil over
            B(0.05, d - 0.006, topp + 0.25, b - 0.1, 0.006, 0.7, "speil")
            return deler
        if art == "speilskap":
            z0 = float(p.get("underkant", 1.1))
            B(0, 0.02, z0, b, d - 0.02, h, "skrog")
            n = 2 if b > 0.6 else 1
            for i in range(n):
                B(b * i / n + FUGE / 2, 0, z0 + FUGE / 2, b / n - FUGE, 0.02, h - FUGE, "speil")
            B(0, 0.0, z0 - 0.03, b, d, 0.03, "lys")  # lys under
            return deler
        if art == "baderomsskap":
            z0 = 0.3
            B(0, FRONT, z0, b, d - FRONT, h, "skrog")
            front(0, b, z0, z0 + h)
            grep(0, b, z0, z0 + h, plass="hoyre", staaende=True)
            return deler
        if art in ("dusjhjorne", "dusjvegg"):
            # gulvet faller til sluk (vanlig i Norge) – ingen dusjkar; sluket vises
            B(b / 2 - 0.075, d / 2 - 0.075, 0.0, 0.15, 0.15, 0.003, "stal")
            if art == "dusjhjorne":
                B(0, 0, 0.0, b, 0.008, h, "klarglass")  # front
                B(0, 0, 0.0, 0.008, d, h, "klarglass")  # side
                B(b * 0.45, -0.03, 1.0, 0.02, 0.03, 0.15, "stal")  # håndtak på døra
            else:
                B(0, 0, 0.0, 0.008, d, h, "klarglass")
                B(0, 0, h - 0.02, 0.02, d, 0.02, "stal")  # stag
            # dusjsett på bakveggen
            C(b * 0.65, d - 0.04, 0.95, 0.012, 1.2, "stal")
            C(b * 0.65, d - 0.25, 2.12, 0.12, 0.012, "stal")
            B(b * 0.65 - 0.012, d - 0.25, 2.12, 0.024, 0.22, 0.02, "stal")
            B(b * 0.65 - 0.09, d - 0.05, 1.0, 0.18, 0.05, 0.07, "stal")  # termostat
            return deler
        if art == "badekar":
            B(0, 0, 0, b, d, h, "porselen")
            B(0.06, 0.06, h - 0.001, b - 0.12, d - 0.12, 0.002, "kum")
            C(b - 0.15, d / 2, h, 0.022, 0.08, "stal")
            return deler
        return deler

    def _stilnokler(self, p):
        ff = FRONTFARGER.get(p.get("frontfarge") or "Hvit", FRONTFARGER["Hvit"])
        bf = BENKEPLATER.get(p.get("benkeplate") or "Laminat grå", BENKEPLATER["Laminat grå"])
        return {
            "front": (f"Front {p.get('frontfarge') or 'Hvit'}".lower().capitalize(), ff),
            "skrog": ("Skrog hvit melamin", (0.93, 0.93, 0.91)),
            "sokkel": (f"Sokkel {p.get('frontfarge') or 'Hvit'}".lower().capitalize(), tuple(x * 0.92 for x in ff)),
            "benk": (f"Benkeplate {p.get('benkeplate') or 'Laminat grå'}".lower().capitalize(), bf),
            "stal": ("Rustfritt stål", STALL),
            "glass": ("Sort glass", SORT_GLASS),
            "sone": ("Kokesone", (0.25, 0.25, 0.27)),
            "sort": ("Sort", (0.06, 0.06, 0.07)),
            "handtak": ("Håndtak børstet stål", (0.6, 0.61, 0.62)),
            "hvitvare": ("Hvitevare stål", (0.70, 0.71, 0.73)),
            "porselen": ("Porselen hvit", (0.97, 0.97, 0.96)),
            "sete": ("Toalettsete hvit", (0.95, 0.95, 0.94)),
            "kum": ("Kum", (0.86, 0.87, 0.88)),
            "speil": ("Speil", (0.80, 0.86, 0.90)),
            "klarglass": ("Klart glass", (0.80, 0.88, 0.92), 0.8),
            "lys": ("Lys", (1.0, 0.97, 0.88)),
        }

    def _innredning_rep(self, art, p):
        sb = self._sb()
        P = self.tilp
        stiler = self._stilnokler(p)
        items = []
        stil_for = []
        for d_ in self._innredning_deler(art, p):
            if d_[0] == "c":
                _, cx, cy, z, r, hh, s = d_
                if hh <= 0:
                    hh = 0.0008
                prof = sb.profile(sb.circle(center=(P(cx), P(cy)), radius=P(r)))
                items.append(sb.extrude(prof, magnitude=P(hh), position=(0.0, 0.0, P(z))))
            else:
                _, x, y, z, bb, dd, hh, s = d_
                prof = sb.profile(sb.rectangle(size=(P(bb), P(dd)), position=(P(x), P(y))))
                items.append(sb.extrude(prof, magnitude=P(hh), position=(0.0, 0.0, P(z))))
            stil_for.append(s)
        rep = sb.get_representation(self.body, items)
        for it, s in zip(items, stil_for):
            navn, rgb = stiler[s][:2]
            tr = stiler[s][2] if len(stiler[s]) > 2 else 0.0
            try:
                API("style.assign_item_style", self.f, item=it, style=self._overflatestil(navn, rgb, tr) if tr else self._overflatestil(navn, rgb))
            except Exception:
                pass
        return rep

    # ---------------------------------------------------------------- parametre
    def _innredning_param(self, art, param=None, gml=None):
        if art not in ARTER:
            raise ValueError("Ukjent innredning")
        navn, b0, d0, h0, fr0, kat = ARTER[art]
        p = {"bredde": b0, "dybde": d0, "hoyde": h0, "fronter": fr0, "frontfarge": "Hvit", "benkeplate": "Laminat grå", "handtak": "Bøyle",
             "underkant": 1.45, "takhoyde": 2.4}
        if art == "speilskap":
            p["underkant"] = 1.15
        p.update(gml or {})
        for k, v in (param or {}).items():
            if v is not None and v != "":
                p[k] = v
        for k in ("bredde", "dybde", "hoyde", "underkant", "takhoyde"):
            try:
                p[k] = float(str(p[k]).replace(",", "."))
            except ValueError:
                raise ValueError("Målene må være tall")
        if not (0.15 <= p["bredde"] <= 6.0):
            raise ValueError("Bredden må være mellom 150 og 6000 mm")
        if not (0.1 <= p["dybde"] <= 2.5):
            raise ValueError("Dybden må være mellom 100 og 2500 mm")
        if art != "ventilator" and not (0.3 <= p["hoyde"] <= 3.0):
            raise ValueError("Høyden må være mellom 300 og 3000 mm")
        if p["frontfarge"] not in FRONTFARGER:
            raise ValueError("Ukjent frontfarge")
        if p["benkeplate"] not in BENKEPLATER:
            raise ValueError("Ukjent benkeplate")
        if p["handtak"] not in HANDTAK:
            raise ValueError("Ukjent håndtak")
        return p

    def innredningsvalg(self):
        return {"arter": [{"id": k, "navn": v[0], "bredde": v[1], "dybde": v[2], "hoyde": v[3], "kategori": v[5]} for k, v in ARTER.items()],
                "frontfarger": list(FRONTFARGER), "benkeplater": list(BENKEPLATER), "handtak": list(HANDTAK)}

    def _lag_innredning(self, art, p, origo, retning, etasje):
        """Lager delen. origo = venstre hjørne av frontflaten (meter, i etasjen), retning = x-aksen i planet."""
        e, kote, _eh = self._etasje_info(etasje)
        navn = ARTER[art][0]
        klasse = "IfcFurniture"
        ptype = "USERDEFINED"
        if art in ("oppvaskmaskin",):
            klasse, ptype = "IfcElectricAppliance", "DISHWASHER"
        elif art == "kjoleskap":
            klasse, ptype = "IfcElectricAppliance", "REFRIGERATOR"
        elif art == "ventilator":
            klasse, ptype = "IfcElectricAppliance", "USERDEFINED"
        elif art in ("toalett_gulv", "toalett_vegg"):
            klasse, ptype = "IfcSanitaryTerminal", "TOILETPAN"
        elif art in ("servant", "servantskap"):
            klasse, ptype = "IfcSanitaryTerminal", "WASHHANDBASIN"
        elif art in ("dusjhjorne", "dusjvegg"):
            klasse, ptype = "IfcSanitaryTerminal", "SHOWER"
        elif art == "badekar":
            klasse, ptype = "IfcSanitaryTerminal", "BATH"
        try:
            el = API("root.create_entity", self.f, ifc_class=klasse, name=f"{navn} {round(p['bredde'] * 100)}")
        except Exception:
            el = API("root.create_entity", self.f, ifc_class="IfcFurnishingElement", name=navn)
        try:
            el.PredefinedType = ptype
            if ptype == "USERDEFINED":
                el.ObjectType = navn
        except Exception:
            pass
        API("geometry.assign_representation", self.f, product=el, representation=self._innredning_rep(art, p))
        self._plasser_si(el, self._ramme((float(origo[0]), float(origo[1]), kote), (float(retning[0]), float(retning[1]))))
        API("spatial.assign_container", self.f, relating_structure=e, products=[el])
        self._sett_materiale(el, "Sponplate melamin", "wood", (0.93, 0.93, 0.91))
        self._pset(el, "ViddeArch_Innredning", {"Art": art, **{k[0].upper() + k[1:]: (v if isinstance(v, str) else float(v)) for k, v in p.items()}})
        self._pset(el, "ViddeArch_Objekt", {"Bibliotek": navn, "Kategori": {"kjokken": "Kjøkken", "garderobe": "Garderobe", "bad": "Bad og sanitær"}[ARTER[art][5]]})
        return el

    def innredning_data(self, el):
        d = uel.get_pset(el, "ViddeArch_Innredning") or {}
        if not d.get("Art"):
            return None
        return {"art": d["Art"], **{k[0].lower() + k[1:]: v for k, v in d.items() if k not in ("id", "Art")}}

    def innredning(self, art, punkt, etasje_id, vinkel=0.0, param=None):
        """Setter ut én del (punkt = venstre hjørne av frontflaten)."""
        p = self._innredning_param(art, param)
        v = math.radians(float(vinkel or 0))

        def fn():
            el = self._lag_innredning(art, p, punkt, (math.cos(v), math.sin(v)), etasje_id)
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    def innredning_fra_bibliotek(self, navn, punkt, etasje_id, vinkel=0.0):
        """Biblioteksobjekt satt ut med ett klikk: punktet er hjørnet bak til venstre mot veggen, y ut i rommet (som biblioteket)."""
        art, par = BIBLIOTEK_INNREDNING[navn]
        p = self._innredning_param(art, par)
        v = math.radians(float(vinkel or 0))
        u = np.array([math.cos(v), math.sin(v)])
        nl = np.array([-u[1], u[0]])
        o = np.array(punkt[:2], float) + u * p["bredde"] + nl * p["dybde"]

        def fn():
            el = self._lag_innredning(art, p, o, -u, etasje_id)
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    def endre_innredning(self, gid, param):
        """Nye mål, fronter, farger eller håndtak; delen beholder plassering og egenskaper."""
        el = self.f.by_guid(gid)
        d = self.innredning_data(el)
        if d is None:
            raise ValueError("Delen er ikke et kjøkken- eller garderobeskap")
        art = param.get("art") or d["art"]
        gml = {k: v for k, v in d.items() if k != "art"}
        if art != d["art"]:
            gml.pop("fronter", None)  # ny art: standard fronter for den
        p = self._innredning_param(art, param, gml)

        def fn():
            gammel = [r for r in el.Representation.Representations]
            ny = self._innredning_rep(art, p)
            for r in gammel:
                if r.RepresentationIdentifier == "Body":
                    API("geometry.unassign_representation", self.f, product=el, representation=r)
                    API("geometry.remove_representation", self.f, representation=r)
            API("geometry.assign_representation", self.f, product=el, representation=ny)
            el.Name = f"{ARTER[art][0]} {round(p['bredde'] * 100)}"
            self._pset(el, "ViddeArch_Innredning", {"Art": art, **{k[0].upper() + k[1:]: (v if isinstance(v, str) else float(v)) for k, v in p.items()}})
            return {"id": gid}, {gid}
        return self.kjor(fn)

    # ---------------------------------------------------------------- rader langs vegg
    def _langs_vegg(self, p1, p2, etasje_id):
        """Retning langs veggen med rommet foran: (start, u, n_mot_vegg, lengde)."""
        from shapely.geometry import Point, Polygon
        p1, p2 = np.array(p1[:2], float), np.array(p2[:2], float)
        L = float(np.linalg.norm(p2 - p1))
        if L < 0.3:
            raise ValueError("Raden må være minst 300 mm lang")
        u = (p2 - p1) / L
        n = np.array([-u[1], u[0]])
        e = self.etasje(etasje_id)
        try:
            vegger = self._veggomriss(e)
        except Exception:
            vegger = None
        m = (p1 + p2) / 2
        side = 1
        if vegger is not None and not vegger.is_empty:
            dv = vegger.distance(Point(*(m + n * 0.3)))
            dh = vegger.distance(Point(*(m - n * 0.3)))
            konv = [Polygon(g.exterior) for g in getattr(vegger, "geoms", [vegger]) if g.geom_type == "Polygon"]
            inne_v = any(k.contains(Point(*(m + n * 0.8))) for k in konv)
            inne_h = any(k.contains(Point(*(m - n * 0.8))) for k in konv)
            if inne_v != inne_h:
                side = -1 if inne_v else 1
            else:
                side = 1 if dv <= dh else -1
        if side < 0:
            p1, p2, u, n = p2, p1, -u, -n
        if vegger is not None and not vegger.is_empty:
            m = (p1 + p2) / 2
            v_ = vegger.buffer(0.001)
            if v_.contains(Point(*m)):
                t_ = 0.0
                while t_ < 0.8 and v_.contains(Point(*(m - n * t_))):
                    t_ += 0.005
                p1 = p1 - n * t_
            else:
                d_ = vegger.distance(Point(*m))
                if d_ < 0.3 and vegger.distance(Point(*(m + n * d_ * 1.01 + n * 0.002))) < 0.004:
                    p1 = p1 + n * d_
        # retningen skal ha veggen til venstre (n mot veggen); objektets y går inn mot veggen = venstre normal av u
        return p1, u, n, L

    def kjokkenrad(self, p1, p2, etasje_id, oppvask=True, komfyr=True, overskap=True, param=None):
        """Tegn en linje langs veggen: raden fylles med benkeskap, oppvaskkum, oppvaskmaskin og komfyr, med overskap og ventilator."""
        start, u, n, L = self._langs_vegg(p1, p2, etasje_id)
        if L < 0.6:
            raise ValueError("Kjøkkenraden må være minst 600 mm lang")
        felles = {k: v for k, v in (param or {}).items() if k in ("frontfarge", "benkeplate", "handtak")}
        for k in ("frontfarge", "benkeplate", "handtak"):
            self._innredning_param("benkeskap", felles)  # sjekker verdiene før noe lages
        rest = L
        mod = []
        if oppvask and rest >= 1.4:
            mod += [("oppvaskkum", 0.8), ("oppvaskmaskin", 0.6)]
            rest -= 1.4
        elif oppvask and rest >= 0.8:
            mod += [("oppvaskkum", 0.8)]
            rest -= 0.8
        if komfyr and rest >= 0.6:
            mod.append(("komfyr", 0.6))
            rest -= 0.6
        fyll = []
        while rest >= 0.6 - 1e-6:
            fyll.append(("skuffeskap" if len(fyll) % 2 == 0 else "benkeskap", 0.6))
            rest -= 0.6
        for b in (0.5, 0.4, 0.3, 0.2):
            if rest >= b - 1e-6:
                fyll.append(("benkeskap", b))
                rest -= b
        rad = []
        if fyll:
            rad.append(fyll.pop(0))
        rad += [x for x in mod if x[0] in ("oppvaskkum", "oppvaskmaskin")]
        midt = len(fyll) // 2
        rad += fyll[:midt] + [x for x in mod if x[0] == "komfyr"] + fyll[midt:]

        def fn():
            nye = []
            x = 0.0
            for art, b in rad:
                o = start + u * x - n * 0.605  # frontflaten 605 mm ut fra veggen (5 mm luft bak)
                p = self._innredning_param(art, {**felles, "bredde": b})
                nye.append(self._lag_innredning(art, p, o, u, etasje_id).GlobalId)
                if overskap:
                    if art == "komfyr":
                        po = self._innredning_param("ventilator", {**felles, "bredde": b})
                        nye.append(self._lag_innredning("ventilator", po, start + u * x - n * 0.505, u, etasje_id).GlobalId)
                    elif b >= 0.3 - 1e-6:
                        po = self._innredning_param("overskap", {**felles, "bredde": b})
                        nye.append(self._lag_innredning("overskap", po, start + u * x - n * 0.355, u, etasje_id).GlobalId)
                x += b
            return {"nye": nye, "lengde": round(x, 3), "rest": round(L - x, 3), "antall": len(rad)}, set(nye)
        return self.kjor(fn)

    def garderoberad(self, p1, p2, etasje_id, skyvedorer=False, param=None):
        """Tegn en linje langs veggen: raden fylles med garderobeskap (100 og 50 cm), eller én garderobe med skyvedører."""
        start, u, n, L = self._langs_vegg(p1, p2, etasje_id)
        felles = {k: v for k, v in (param or {}).items() if k in ("frontfarge", "handtak", "hoyde", "dybde")}
        if skyvedorer:
            rad = [("garderobe_skyve", round(L, 3))]
        else:
            rad, rest = [], L
            while rest >= 1.0 - 1e-6:
                rad.append(("garderobe", 1.0))
                rest -= 1.0
            if rest >= 0.5 - 1e-6:
                rad.append(("garderobe", 0.5))
                rest -= 0.5
            if not rad:
                raise ValueError("Garderoberaden må være minst 500 mm lang")
        dyb = float(felles.get("dybde") or ARTER[rad[0][0]][2])

        def fn():
            nye, x = [], 0.0
            for art, b in rad:
                p = self._innredning_param(art, {**felles, "bredde": b})
                nye.append(self._lag_innredning(art, p, start + u * x - n * (dyb + 0.005), u, etasje_id).GlobalId)
                x += b
            return {"nye": nye, "lengde": round(x, 3), "rest": round(L - x, 3)}, set(nye)
        return self.kjor(fn)
