# ViddeArch – koordinatsystem: prosjektets nullpunkt knyttes til kartet (IfcMapConversion + IfcProjectedCRS).
# Norske systemer: EUREF89 UTM sone 32/33/35 og NTM sone 5–30, høyder i NN2000. Punkter regnes begge veier
# mellom prosjekt og kart, og breddegrad/lengdegrad omregnes til UTM med egne formler (transversal Mercator, GRS80).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import ifcopenshell.api

API = ifcopenshell.api.run

# GRS80 (EUREF89)
A = 6378137.0
F = 1 / 298.257222101
SYSTEMER = {}
for _s, _l0 in ((32, 9), (33, 15), (35, 27)):
    SYSTEMER[f"EPSG:{25800 + _s}"] = {"navn": f"EUREF89 UTM sone {_s}", "projeksjon": "UTM", "sone": f"{_s}N", "l0": _l0, "k0": 0.9996, "e0": 500000.0}
for _z in range(5, 31):
    # NTM: målestokk 1 langs sentralmeridianen, origo i 58° N med falsk nord 1 000 000 m og falsk øst 100 000 m
    SYSTEMER[f"EPSG:{5100 + _z}"] = {"navn": f"EUREF89 NTM sone {_z}", "projeksjon": "NTM", "sone": str(_z), "l0": _z + 0.5, "k0": 1.0, "e0": 100000.0, "b0": 58.0, "fn": 1000000.0}
HOYDE = "NN2000"


def _tm_konst():
    n = F / (2 - F)
    a_ = A / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64)
    al = [n / 2 - 2 * n ** 2 / 3 + 5 * n ** 3 / 16, 13 * n ** 2 / 48 - 3 * n ** 3 / 5, 61 * n ** 3 / 240]
    be = [n / 2 - 2 * n ** 2 / 3 + 37 * n ** 3 / 96, n ** 2 / 48 + n ** 3 / 15, 17 * n ** 3 / 480]
    de = [2 * n - 2 * n ** 2 / 3 - 2 * n ** 3, 7 * n ** 2 / 3 - 8 * n ** 3 / 5, 56 * n ** 3 / 15]
    return n, a_, al, be, de


def _n0(s):
    """Konstant for nord: 0 for UTM, ellers falsk nord minus avstanden fra ekvator til origo-breddegraden."""
    if "b0" not in s:
        return 0.0
    return s["fn"] - til_tm(s["b0"], s["l0"], s["l0"], s["k0"], s["e0"], 0.0)[1]


def til_tm(bredde, lengde, l0, k0=0.9996, e0=500000.0, n0=0.0):
    """Breddegrad/lengdegrad (grader, EUREF89) → (øst, nord) i transversal Mercator (Krügers serier)."""
    n, a_, al, _, _ = _tm_konst()
    fi = math.radians(bredde)
    dl = math.radians(lengde - l0)
    t = math.sinh(math.atanh(math.sin(fi)) - 2 * math.sqrt(n) / (1 + n) * math.atanh(2 * math.sqrt(n) / (1 + n) * math.sin(fi)))
    xi = math.atan2(t, math.cos(dl))
    eta = math.atanh(math.sin(dl) / math.sqrt(1 + t * t))
    x = xi + sum(al[j] * math.sin(2 * (j + 1) * xi) * math.cosh(2 * (j + 1) * eta) for j in range(3))
    y = eta + sum(al[j] * math.cos(2 * (j + 1) * xi) * math.sinh(2 * (j + 1) * eta) for j in range(3))
    return e0 + k0 * a_ * y, n0 + k0 * a_ * x


def fra_tm(ost, nord, l0, k0=0.9996, e0=500000.0, n0=0.0):
    """(øst, nord) i transversal Mercator → breddegrad/lengdegrad (grader)."""
    n, a_, _, be, de = _tm_konst()
    xi = (nord - n0) / (k0 * a_)
    eta = (ost - e0) / (k0 * a_)
    x = xi - sum(be[j] * math.sin(2 * (j + 1) * xi) * math.cosh(2 * (j + 1) * eta) for j in range(3))
    y = eta - sum(be[j] * math.cos(2 * (j + 1) * xi) * math.sinh(2 * (j + 1) * eta) for j in range(3))
    kappa = math.asin(math.sin(x) / math.cosh(y))
    fi = kappa + sum(de[j] * math.sin(2 * (j + 1) * kappa) for j in range(3))
    return math.degrees(fi), l0 + math.degrees(math.atan2(math.sinh(y), math.cos(x)))


class Georeferanse:
    def georeferanse(self):
        mc = self.f.by_type("IfcMapConversion") if self.f.schema != "IFC2X3" else []
        info = self.prosjektinfo() if hasattr(self, "prosjektinfo") else {}
        ut = {"systemer": {k: v["navn"] for k, v in SYSTEMER.items()}, "satt": False, "breddegrad": info.get("breddegrad"), "lengdegrad": info.get("lengdegrad")}
        if not mc:
            return ut
        m = mc[0]
        crs = m.TargetCRS
        rot = math.degrees(math.atan2(float(m.XAxisOrdinate or 0.0), float(m.XAxisAbscissa or 1.0))) if m.XAxisAbscissa is not None else 0.0
        return {**ut, "satt": True, "epsg": crs.Name if crs else None, "ost": float(m.Eastings), "nord": float(m.Northings),
                "hoyde": float(m.OrthogonalHeight or 0.0), "rotasjon": round(rot, 6), "skala": float(m.Scale or 1.0),
                "hoydesystem": getattr(crs, "VerticalDatum", None) if crs else None}

    def sett_georeferanse(self, epsg, ost, nord, hoyde=0.0, rotasjon=0.0):
        """Prosjektets nullpunkt (0, 0, 0) ligger i (øst, nord, høyde) i kartet. rotasjon: grader fra kartets
        øst-akse til prosjektets x-akse, mot klokka."""
        if self.f.schema == "IFC2X3":
            raise ValueError("Georeferanse krever IFC4 eller nyere")
        if epsg not in SYSTEMER:
            raise ValueError("Ukjent koordinatsystem")
        ost, nord, hoyde, rotasjon = float(ost), float(nord), float(hoyde or 0.0), float(rotasjon or 0.0)
        if not (0 < ost < 1e7 and 0 <= nord < 1e7) or not (-500 <= hoyde <= 9000):
            raise ValueError("Koordinatene ser ikke ut som kartkoordinater")
        s = SYSTEMER[epsg]
        a = math.radians(rotasjon)

        def fn():
            if not self.f.by_type("IfcMapConversion"):
                API("georeference.add_georeferencing", self.f, name=epsg)
            API("georeference.edit_georeferencing", self.f,
                coordinate_operation={"Eastings": ost, "Northings": nord, "OrthogonalHeight": hoyde,
                                      "XAxisAbscissa": math.cos(a), "XAxisOrdinate": math.sin(a), "Scale": 1.0},
                projected_crs={"Name": epsg, "Description": s["navn"], "GeodeticDatum": "EUREF89", "VerticalDatum": HOYDE,
                               "MapProjection": s["projeksjon"], "MapZone": s["sone"]})
            return {}, set()
        self.kjor(fn)
        return self.georeferanse()

    def fjern_georeferanse(self):
        def fn():
            if self.f.by_type("IfcMapConversion"):
                API("georeference.remove_georeferencing", self.f)
            return {}, set()
        self.kjor(fn)
        return self.georeferanse()

    def _gr(self):
        g = self.georeferanse()
        if not g["satt"]:
            raise ValueError("Prosjektet er ikke knyttet til kartet")
        return g

    def til_kart(self, x, y, z=0.0):
        """Prosjektpunkt (m) → kartkoordinater (øst, nord, høyde)."""
        g = self._gr()
        a = math.radians(g["rotasjon"])
        return {"ost": round(g["ost"] + g["skala"] * (x * math.cos(a) - y * math.sin(a)), 4),
                "nord": round(g["nord"] + g["skala"] * (x * math.sin(a) + y * math.cos(a)), 4), "hoyde": round(g["hoyde"] + z, 4)}

    def fra_kart(self, ost, nord, hoyde=None):
        """Kartkoordinater → prosjektpunkt (m)."""
        g = self._gr()
        a = math.radians(g["rotasjon"])
        dx, dy = (float(ost) - g["ost"]) / g["skala"], (float(nord) - g["nord"]) / g["skala"]
        return {"x": round(dx * math.cos(a) + dy * math.sin(a), 4), "y": round(-dx * math.sin(a) + dy * math.cos(a), 4),
                "z": None if hoyde is None else round(float(hoyde) - g["hoyde"], 4)}

    def foreslaa_georeferanse(self, epsg=None):
        """Forslag fra prosjektets breddegrad og lengdegrad: system (UTM-sonen den ligger i) og øst/nord for nullpunktet."""
        info = self.prosjektinfo()
        b, l_ = info.get("breddegrad"), info.get("lengdegrad")
        if b in (None, "") or l_ in (None, ""):
            raise ValueError("Skriv inn breddegrad og lengdegrad i prosjektinformasjonen først")
        b, l_ = float(b), float(l_)
        if epsg is None:
            epsg = "EPSG:25835" if l_ >= 24 else "EPSG:25833" if l_ >= 12 else "EPSG:25832"
        if epsg not in SYSTEMER:
            raise ValueError("Ukjent koordinatsystem")
        s = SYSTEMER[epsg]
        e, n = til_tm(b, l_, s["l0"], s["k0"], s["e0"], _n0(s))
        try:
            kote0 = float(info.get("kote0") or 0.0)
        except (TypeError, ValueError):
            kote0 = 0.0
        # nordvinkel: sann nord er rotert mot klokka fra prosjektets y-akse. Øst for sentralmeridianen peker sann nord
        # litt mot vest i kartet (meridiankonvergens γ), så prosjektets x-akse ligger γ − nordvinkel fra kartets øst-akse.
        konv = math.degrees(math.atan(math.tan(math.radians(l_ - s["l0"])) * math.sin(math.radians(b))))
        try:
            nv = float(info.get("nordvinkel") or 0.0)
        except (TypeError, ValueError):
            nv = 0.0
        return {"epsg": epsg, "ost": round(e, 3), "nord": round(n, 3), "hoyde": kote0, "rotasjon": round(konv - nv, 4), "konvergens": round(konv, 4)}

    def georef_prim(self):
        """Nullpunktsmerke med kartkoordinater, for situasjonsplanen."""
        g = self.georeferanse()
        if not g["satt"]:
            return []
        r = 0.6
        tekst = f"N {g['nord']:,.3f}  Ø {g['ost']:,.3f}".replace(",", " ").replace(".", ",")
        return [{"t": "linje", "a": (-r, 0), "b": (r, 0), "lag": "symbol"}, {"t": "linje", "a": (0, -r), "b": (0, r), "lag": "symbol"},
                {"t": "sirkel", "c": (0, 0), "r": r * 0.5, "lag": "symbol"},
                {"t": "tekst", "p": (r * 1.2, -r * 1.2), "tekst": tekst, "h": 2.0, "lag": "tekst"},
                {"t": "tekst", "p": (r * 1.2, -r * 1.2 - 0.9), "tekst": f"{SYSTEMER.get(g['epsg'], {}).get('navn', g['epsg'])} · {HOYDE} +{g['hoyde']:.2f}".replace(".", ","), "h": 1.8, "lag": "tekst"}]
