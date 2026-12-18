"""Enhetssystem for prosjektet: metrisk (Norge, standard) eller imperialt (USA: fot og tommer).
Lagret i prosjektet (ViddeArch_Enheter). Brukes i mål, koter, romarealer og lister. Inne i modellen er alt alltid
millimeter (IFC); bare visning og innskriving bytter."""
import math
from fractions import Fraction

import ifcopenshell.util.element as uel

FOT = 0.3048
TOMME = 0.0254


def fot_tommer(m, brok=16, null_fot=True):
    """3,8 m -> 12'-5 5/8" (nærmeste 1/16 tomme som standard)."""
    neg = m < 0
    tommer_tot = abs(m) / TOMME
    steg = 1.0 / brok
    tommer_tot = round(tommer_tot / steg) * steg
    fot = int(tommer_tot // 12)
    rest = tommer_tot - fot * 12
    hel = int(rest)
    fr = Fraction(rest - hel).limit_denominator(brok)
    if fr == 1:
        hel, fr = hel + 1, Fraction(0)
    if hel == 12:
        fot, hel = fot + 1, 0
    tom = f"{hel}" + (f" {fr.numerator}/{fr.denominator}" if fr else "")
    s = f"{fot}'-{tom}\"" if (fot or null_fot) else f"{tom}\""
    return ("-" if neg else "") + s


def tolk_lengde(tekst):
    """Leser en lengde skrevet som 12'6", 12' 6 1/2", 6", 3.5', 12-6 eller vanlige tall (mm). Returnerer meter."""
    import re
    s = str(tekst).strip().replace(",", ".").replace("″", '"').replace("′", "'").replace("’", "'")
    if not s:
        raise ValueError("Tom lengde")
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*'\s*-?\s*(?:(\d+(?:\.\d+)?)?(?:\s+(\d+)/(\d+))?\s*\"?)?", s)
    if m and ("'" in s):
        fot = float(m.group(1))
        tom = float(m.group(2) or 0) + (float(m.group(3)) / float(m.group(4)) if m.group(3) else 0.0)
        return math.copysign(abs(fot) * FOT + tom * TOMME, fot if fot != 0 else 1)
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)?(?:\s*(\d+)/(\d+))?\s*\"", s)
    if m:
        return (float(m.group(1) or 0) + (float(m.group(2)) / float(m.group(3)) if m.group(2) else 0.0)) * TOMME
    for suf, k in (("mm", 0.001), ("cm", 0.01), ("m", 1.0), ("ft", FOT), ("in", TOMME)):
        if s.lower().endswith(suf):
            return float(s[: -len(suf)].strip()) * k
    return float(s) / 1000.0


# amerikanske målestokker: forhold -> tekst (arkitekt og ingeniør)
US_SKALA = {12: '1" = 1\'-0"', 16: '3/4" = 1\'-0"', 24: '1/2" = 1\'-0"', 32: '3/8" = 1\'-0"', 48: '1/4" = 1\'-0"', 64: '3/16" = 1\'-0"',
            96: '1/8" = 1\'-0"', 128: '3/32" = 1\'-0"', 192: '1/16" = 1\'-0"', 120: '1" = 10\'', 240: '1" = 20\'', 360: '1" = 30\'', 480: '1" = 40\'',
            600: '1" = 50\'', 1200: '1" = 100\''}


class Enheter:
    def skalatekst(self, skala):
        """Målestokken slik den skrives på arket: 1:100 i Norge, 1/4" = 1'-0" i USA når forholdet finnes."""
        s = int(round(float(skala)))
        if self.enhetssystem() == "imperial" and s in US_SKALA:
            return US_SKALA[s]
        return f"1:{s}"

    def enhetssystem(self):
        p = self.f.by_type("IfcProject")[0] if self.f is not None else None
        d = uel.get_pset(p, "ViddeArch_Enheter") if p is not None else None
        return (d or {}).get("System") or "metrisk"

    def sett_enhetssystem(self, system):
        if system not in ("metrisk", "imperial"):
            raise ValueError("Enhetssystemet må være metrisk eller imperial")

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Enheter", {"System": system})
            # målstilen følger med: fot og tommer i USA, millimeter i Norge
            try:
                s = self.maalstil_standard()
                s["enhet"] = "ftin" if system == "imperial" else ("mm" if s.get("enhet") == "ftin" else s.get("enhet", "mm"))
                self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Maalstil", {"Stil": __import__("json").dumps(s)})
            except Exception:
                pass
            return {"system": system}, set()
        return self.kjor(fn)[0]

    def vis_lengde(self, m):
        return fot_tommer(m) if self.enhetssystem() == "imperial" else f"{round(m * 1000):d}"

    def vis_areal(self, m2):
        if self.enhetssystem() == "imperial":
            return f"{m2 / (FOT * FOT):,.0f} sq ft"
        return f"{m2:.1f} m²".replace(".", ",")
