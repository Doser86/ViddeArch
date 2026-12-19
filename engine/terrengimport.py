# ViddeArch – terreng fra målepunkter: punkter fra landmåler eller kartdata som tekst (CSV, XYZ, SOS-lignende
# kolonner) eller LandXML. Kartkoordinater (N/Ø) regnes om til prosjektkoordinater når prosjektet er knyttet til
# kartet. Terrenget legges over punktenes ytterkant (konveks omhylling), litt utvidet.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import re
import xml.etree.ElementTree as ET

MAKS = 4000


def _tall(s):
    return float(str(s).strip().replace(",", "."))


def les_punkter(tekst, rekkefolge="auto"):
    """Leser (a, b, h) fra tekst. rekkefolge: 'nordost' (N Ø H), 'xy' (X Y Z) eller 'auto'.
    Returnerer (punkter, rekkefolge) der punktene er (øst/x, nord/y, h)."""
    tekst = tekst.lstrip("\ufeff")
    if "<LandXML" in tekst[:2000] or "<CgPoint" in tekst or "<Pnts>" in tekst:
        return les_landxml(tekst), "nordost"
    rader = []
    for linje in tekst.splitlines():
        linje = linje.strip()
        if not linje or linje.startswith(("#", "//", "!")):
            continue
        if ";" in linje:
            felt = linje.split(";")  # semikolon: komma er desimaltegn
        elif "\t" in linje:
            felt = linje.split("\t")
        elif re.search(r"\d,\d+,", linje) or (linje.count(",") >= 2 and " " not in linje.strip()):
            felt = linje.split(",")  # x,y,z med punktum som desimaltegn
        else:
            felt = linje.split()
        felt = [f for f in felt if f.strip()]
        tall = []
        for f in felt:
            try:
                tall.append(_tall(f))
            except ValueError:
                continue
        if len(tall) >= 4 and float(tall[0]).is_integer() and abs(tall[0]) < 1e6 and (abs(tall[1]) > 1000 or abs(tall[2]) > 1000):
            tall = tall[1:]  # punktnummer først
        if len(tall) >= 3:
            rader.append(tall[:3])
    if not rader:
        raise ValueError("Fant ingen punkter med tre koordinater i fila")
    if rekkefolge == "auto":
        # norske kartkoordinater: nord (6–8 mill.) er større enn øst (UTM 0,1–0,9 mill., NTM 0–0,2 mill.)
        a, b = rader[0][0], rader[0][1]
        rekkefolge = "nordost" if (a > 1e6 and a > b) else "xy"
    if rekkefolge == "nordost":
        return [(r[1], r[0], r[2]) for r in rader], rekkefolge
    return [(r[0], r[1], r[2]) for r in rader], rekkefolge


def les_landxml(tekst):
    rot = ET.fromstring(tekst.encode("utf-8") if isinstance(tekst, str) else tekst)
    ut = []
    for el in rot.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("P", "CgPoint") and el.text:
            v = [x for x in el.text.split() if x]
            if len(v) >= 3:
                n, e, z = (_tall(x) for x in v[:3])  # LandXML: nord øst høyde
                ut.append((e, n, z))
    if not ut:
        raise ValueError("Fant ingen punkter i LandXML-fila")
    return ut


class Terrengimport:
    def terreng_fra_fil(self, sti, rekkefolge="auto", kant=1.0):
        data = open(sti, "rb").read()
        try:
            tekst = data.decode("utf-8")
        except UnicodeDecodeError:
            tekst = data.decode("latin-1")
        return self.terreng_fra_punkter(tekst, rekkefolge, kant)

    def terreng_fra_punkter(self, tekst, rekkefolge="auto", kant=1.0, tykkelse=1.0):
        from shapely.geometry import MultiPoint
        pts, rek = les_punkter(tekst, rekkefolge)
        kart = any(abs(p[0]) > 1e5 or abs(p[1]) > 1e5 for p in pts)
        g = self.georeferanse() if hasattr(self, "georeferanse") else {"satt": False}
        if kart:
            if not g.get("satt"):
                raise ValueError("Punktene er kartkoordinater – knytt prosjektet til kartet først (Prosjektinnstillinger → Koordinatsystem og nullpunkt)")
            pp = []
            for e, n, h in pts:
                q = self.fra_kart(e, n, h)
                pp.append((q["x"], q["y"], q["z"]))
            pts = pp
        # like punkter slås sammen, og store filer tynnes jevnt ut
        sett, unike = set(), []
        for p in pts:
            k = (round(p[0], 2), round(p[1], 2))
            if k not in sett:
                sett.add(k)
                unike.append(p)
        if len(unike) > MAKS:
            steg = len(unike) / MAKS
            unike = [unike[int(i * steg)] for i in range(MAKS)]
        if len(unike) < 3:
            raise ValueError("Terrenget trenger minst tre punkter")
        hull = MultiPoint([(p[0], p[1]) for p in unike]).convex_hull
        if hull.area < 1:
            raise ValueError("Punktene ligger på en linje – terrenget trenger en flate")
        omr = [tuple(c) for c in list(hull.buffer(float(kant), join_style=2).exterior.coords)[:-1]]
        r = self.terreng(omr, unike, tykkelse, rutenett=False)
        hs = [p[2] for p in unike]
        return {**r[0], "punkter": len(unike), "kart": kart, "rekkefolge": rek, "min": round(min(hs), 3), "maks": round(max(hs), 3)}, r[1]
