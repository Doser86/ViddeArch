"""Skyggediagram sett ovenfra (som i byggesaker): skyggene bygget kaster på bakken for valgte klokkeslett på en dato,
tegnet som en plantegning med bygningens fotavtrykk, så den kan legges på ark sammen med situasjonsplanen.
Solposisjonen regnes som i 3D-visningen (NOAA-forenklet, ca. 0,5° nøyaktighet). Tid er norsk lokal tid."""
import datetime
import json
import math

import numpy as np
import ifcopenshell.util.element as uel

PSET = "ViddeArch_Skyggediagram"
FARGER = ["#2563eb", "#7c3aed", "#db2777", "#ea580c", "#16a34a", "#0891b2"]


def solposisjon(tid_utc, breddegrad, lengdegrad):
    rad = math.pi / 180
    jd = tid_utc.timestamp() / 86400.0 + 2440587.5
    n = jd - 2451545.0
    L = (280.46 + 0.9856474 * n) % 360
    g = ((357.528 + 0.9856003 * n) % 360) * rad
    lam = (L + 1.915 * math.sin(g) + 0.02 * math.sin(2 * g)) * rad
    eps = (23.439 - 0.0000004 * n) * rad
    ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))
    dekl = math.asin(math.sin(eps) * math.sin(lam))
    gmst = (18.697374558 + 24.06570982441908 * n) % 24
    lst = (gmst * 15 + lengdegrad) * rad
    H = lst - ra
    phi = breddegrad * rad
    hoyde = math.asin(math.sin(phi) * math.sin(dekl) + math.cos(phi) * math.cos(dekl) * math.cos(H))
    asimut = math.atan2(-math.sin(H), math.tan(dekl) * math.cos(phi) - math.sin(phi) * math.cos(H))
    return ((asimut / rad) + 360) % 360, hoyde / rad


def _norsk_utc(dato, time):
    """Norsk lokal tid -> UTC (sommertid fra siste søndag i mars til siste søndag i oktober)."""
    y = dato.year
    def siste_son(m):
        d = datetime.date(y, m, 31)
        return d - datetime.timedelta(days=(d.weekday() + 1) % 7)
    sommer = siste_son(3) <= dato < siste_son(10)
    t = datetime.datetime(dato.year, dato.month, dato.day, int(time), int(round((time % 1) * 60)), tzinfo=datetime.timezone.utc)
    return t - datetime.timedelta(hours=2 if sommer else 1)


class Skyggediagram:
    def skyggeinnstillinger(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, PSET) or {}
        try:
            tider = json.loads(d.get("Tider") or "[9, 12, 15, 18]")
        except Exception:
            tider = [9, 12, 15, 18]
        return {"dato": d.get("Dato") or f"{datetime.date.today().year}-03-20", "tider": tider, "aktiv": bool(d.get("Aktiv"))}

    def sett_skyggeinnstillinger(self, dato, tider, aktiv=True):
        try:
            datetime.date.fromisoformat(str(dato))
        except Exception:
            raise ValueError("Skriv datoen som ÅÅÅÅ-MM-DD")
        tl = sorted({float(t) for t in tider if 0 <= float(t) <= 24})
        if not tl:
            raise ValueError("Velg minst ett klokkeslett")

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Dato": str(dato), "Tider": json.dumps(tl), "Aktiv": bool(aktiv)})
            return self.skyggeinnstillinger(), set()
        return self.kjor(fn)[0]

    def _skyggeretning(self, dato, time):
        info = self.prosjektinfo()
        try:
            lat = float(info.get("breddegrad") or 59.91)
            lon = float(info.get("lengdegrad") or 10.75)
        except Exception:
            lat, lon = 59.91, 10.75
        az, h = solposisjon(_norsk_utc(dato, time), lat, lon)
        if h <= 3.0:
            return None, az, h  # så lav sol gir skygger på hundrevis av meter; vises som «sola står lavt»
        a = math.radians(float(info.get("nordvinkel") or 0))
        N = np.array([-math.sin(a), math.cos(a)])
        E = np.array([math.cos(a), math.sin(a)])
        r = N * math.cos(math.radians(az)) + E * math.sin(math.radians(az))  # mot sola, vannrett
        # skyggen faller bort fra sola: per meter høyde forskyves punktet cot(h) meter
        return -r / math.tan(math.radians(h)), az, h

    def _skygge_polygon(self, forskyv, z0):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        biter = []
        for k in ("IfcWall", "IfcSlab", "IfcRoof", "IfcColumn", "IfcBeam", "IfcBuildingElementProxy", "IfcCovering", "IfcCurtainWall", "IfcPlate", "IfcMember"):
            for el in self.f.by_type(k):
                if k == "IfcBuildingElementProxy" and (getattr(el, "ObjectType", "") or "") == "OPERATOR":
                    continue
                mh = self._mesh(el)
                if not mh:
                    continue
                V, F = mh
                h = np.maximum(V[:, 2] - z0, 0.0)
                P = V[:, :2] + h[:, None] * forskyv[None, :]
                tri = []
                for a, b, c in F:
                    q = Polygon([P[a], P[b], P[c]])
                    if q.area > 1e-6:
                        tri.append(q)
                # også fotavtrykket under delen (der den står på bakken)
                if tri:
                    try:
                        biter.append(unary_union(tri).buffer(0.002).buffer(-0.002))
                    except Exception:
                        pass
        if not biter:
            return None
        return unary_union(biter).simplify(0.01)

    def tegn_skyggediagram(self, dato=None, tider=None):
        st = self.skyggeinnstillinger()
        dato = datetime.date.fromisoformat(str(dato or st["dato"]))
        tider = tider or st["tider"]
        info = self.prosjektinfo()
        z0 = (min((e["kote"] for e in self.etasjer()), default=0.0)) + float(info.get("terreng") or 0)
        prim = []
        lav = []
        # fotavtrykket av bygget; skyggene klippes 40 m ut fra bygget, så diagrammet får plass på arket
        fot = self._skygge_polygon(np.array([0.0, 0.0]), z0)
        from shapely.geometry import box as _box
        ramme = _box(*fot.bounds).buffer(40.0) if fot is not None else None
        for i, t in enumerate(tider):
            forskyv, az, h = self._skyggeretning(dato, float(t))
            farge = FARGER[i % len(FARGER)]
            navn = f"{int(t):02d}:{int(round((float(t) % 1) * 60)):02d}"
            if forskyv is None:
                lav.append(f"{navn}: " + ("sola står for lavt (under 3°)" if h > 0 else "sola er under horisonten"))
                continue
            sk = self._skygge_polygon(forskyv, z0)
            if sk is None:
                continue
            if fot is not None:
                sk = sk.difference(fot)
            if ramme is not None:
                sk = sk.intersection(ramme)
            for g in getattr(sk, "geoms", [sk]):
                if g.is_empty or g.area < 0.01:
                    continue
                prim.append({"t": "flate", "ytre": [tuple(map(float, p)) for p in g.exterior.coords], "hull": [[tuple(map(float, p)) for p in r.coords] for r in g.interiors],
                             "fyll": farge, "opasitet": 0.22, "lag": "skygge"})
                prim.append({"t": "flate", "ytre": [tuple(map(float, p)) for p in g.exterior.coords], "hull": [], "fyll": "none", "strek": farge, "lag": "skygge"})
            # merkelapp ytterst i skyggen
            try:
                c = sk.centroid
                spiss = max((np.array(p) for g in getattr(sk, "geoms", [sk]) for p in g.exterior.coords), key=lambda p: float(np.dot(p, forskyv)))
                prim.append({"t": "tekst", "p": (float(spiss[0]), float(spiss[1])), "tekst": navn, "h": 3.0, "lag": "tekst", "farge": farge, "anker": "start"})
            except Exception:
                pass
        if fot is not None:
            for g in getattr(fot, "geoms", [fot]):
                prim.append({"t": "flate", "ytre": [tuple(map(float, p)) for p in g.exterior.coords], "hull": [], "fyll": "#555555", "lag": "kutt"})
        # nordpil og forklaring (arket har også en nordpil)
        try:
            xs = [p[0] for q in prim if q["t"] == "flate" for p in q["ytre"]]
            ys = [p[1] for q in prim if q["t"] == "flate" for p in q["ytre"]]
            x1, y1, y0 = max(xs), max(ys), min(ys)
        except ValueError:
            x1, y1, y0 = 10.0, 10.0, 0.0
        a = math.radians(float(info.get("nordvinkel") or 0))
        c = np.array([x1 + 3.0, y1 - 1.0])
        n = np.array([-math.sin(a), math.cos(a)])
        prim.append({"t": "flate", "ytre": [tuple(c + n * 1.2), tuple(c - n * 0.6 + np.array([n[1], -n[0]]) * 0.5), tuple(c - n * 0.3), tuple(c - n * 0.6 - np.array([n[1], -n[0]]) * 0.5), tuple(c + n * 1.2)], "hull": [], "fyll": "#111111", "lag": "tekst"})
        prim.append({"t": "tekst", "p": tuple(c + n * 1.8), "tekst": "N", "h": 3.5, "lag": "tekst"})
        prim.append({"t": "tekst", "p": (float(x1 + 1.5), float(y0)), "tekst": f"Skyggediagram {dato.strftime('%d.%m.%Y')}", "h": 3.0, "lag": "tekst", "anker": "start"})
        for i, l in enumerate(lav):
            prim.append({"t": "tekst", "p": (float(x1 + 1.5), float(y0) - 1.2 * (i + 1)), "tekst": l, "h": 2.2, "lag": "tekst", "anker": "start"})
        return {"prim": prim, "navn": f"Skyggediagram {dato.strftime('%d.%m.%Y')}", "type": "skygge"}
