# ViddeArch – utsettingsplan og stikningsdata: punktene landmåleren setter ut (hjørnene i bygningens fotavtrykk,
# søylesentre og aksekryss) med nummer, prosjektkoordinater og kartkoordinater (N, Ø, høyde). Lista kan lagres som
# CSV (punktnr;N;Ø;H;beskrivelse), og planen tegnes med nummererte punkter og en koordinattabell.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import itertools

import numpy as np
import ifcopenshell.util.placement as upl


class Utsetting:
    def utsettingspunkter(self, hjorner=True, soyler=True, akser=True):
        g = self.georeferanse() if hasattr(self, "georeferanse") else {"satt": False}
        try:
            kote0 = float(self.etasjer()[0].get("kote", 0.0))
        except Exception:
            kote0 = 0.0
        pkt = []

        def legg(x, y, beskr):
            if any(abs(x - p["x"]) < 0.005 and abs(y - p["y"]) < 0.005 for p in pkt):
                return
            pkt.append({"x": round(float(x), 4), "y": round(float(y), 4), "beskrivelse": beskr})
        if hjorner:
            fot = self.fotavtrykk() if hasattr(self, "fotavtrykk") else None
            if fot is not None and not fot.is_empty:
                for g_ in getattr(fot, "geoms", [fot]):
                    s = g_.simplify(0.005)
                    for x, y in list(s.exterior.coords)[:-1]:
                        legg(x, y, "Hjørne yttervegg")
        if soyler:
            for c in self.f.by_type("IfcColumn"):
                try:
                    m = upl.get_local_placement(c.ObjectPlacement)
                    legg(m[0][3] * self.skala, m[1][3] * self.skala, f"Søyle {c.Name or ''}".strip())
                except Exception:
                    pass
        if akser:
            ak = self.akser() if hasattr(self, "akser") else []
            for a, b in itertools.combinations(ak, 2):
                p = self._linjekryss(a["punkter"], b["punkter"])
                if p is not None:
                    legg(p[0], p[1], f"Akse {a['tekst']}/{b['tekst']}")
        for i, p in enumerate(pkt, 1):
            p["nr"] = i
            p["h"] = round(kote0, 3)
            if g.get("satt"):
                k = self.til_kart(p["x"], p["y"], kote0)
                p.update({"nord": round(k["nord"], 3), "ost": round(k["ost"], 3), "h": round(k["hoyde"], 3)})
        return {"punkter": pkt, "georeferert": bool(g.get("satt")), "system": (g.get("systemer") or {}).get(g.get("epsg"), "") if g.get("satt") else ""}

    def _linjekryss(self, a, b):
        p1, p2 = np.array(a[0][:2], float), np.array(a[1][:2], float)
        q1, q2 = np.array(b[0][:2], float), np.array(b[1][:2], float)
        r, s = p2 - p1, q2 - q1
        d = r[0] * s[1] - r[1] * s[0]
        if abs(d) < 1e-9:
            return None
        t = ((q1 - p1)[0] * s[1] - (q1 - p1)[1] * s[0]) / d
        u = ((q1 - p1)[0] * r[1] - (q1 - p1)[1] * r[0]) / d
        if -0.05 <= t <= 1.05 and -0.05 <= u <= 1.05:
            x = p1 + t * r
            return float(x[0]), float(x[1])
        return None

    def utsetting_csv(self):
        d = self.utsettingspunkter()
        if not d["georeferert"]:
            raise ValueError("Knytt prosjektet til kartet først (Prosjektinnstillinger → Koordinatsystem og nullpunkt)")
        linjer = ["Punkt;N;Ø;H;Beskrivelse"]
        for p in d["punkter"]:
            linjer.append(f"{p['nr']};{p['nord']:.3f};{p['ost']:.3f};{p['h']:.3f};{p['beskrivelse']}")
        return {"csv": "\n".join(linjer) + "\n", "antall": len(d["punkter"]), "system": d["system"]}

    def utsettingsplan_defs(self):
        return [{"id": "utsetting", "type": "utsetting", "navn": "Utsettingsplan"}]

    def tegn_utsettingsplan(self):
        """Fotavtrykk, akser og nummererte utsettingspunkter, med koordinattabell til høyre."""
        d = self.utsettingspunkter()
        prim = []
        fot = self.fotavtrykk() if hasattr(self, "fotavtrykk") else None
        if fot is not None and not fot.is_empty:
            for g_ in getattr(fot, "geoms", [fot]):
                c = list(g_.exterior.coords)
                for a, b in zip(c, c[1:]):
                    prim.append({"t": "linje", "a": tuple(a), "b": tuple(b), "lag": "kutt"})
        for a in (self.akser() if hasattr(self, "akser") else []):
            prim += self._anno_prim("akse", [tuple(p) for p in a["punkter"]], {"Tekst": a["tekst"]})
        for p in d["punkter"]:
            prim.append({"t": "sirkel", "p": (p["x"], p["y"]), "r": 0.12, "lag": "symbol"})
            prim.append({"t": "linje", "a": (p["x"] - 0.2, p["y"]), "b": (p["x"] + 0.2, p["y"]), "lag": "symbol"})
            prim.append({"t": "linje", "a": (p["x"], p["y"] - 0.2), "b": (p["x"], p["y"] + 0.2), "lag": "symbol"})
            prim.append({"t": "tekst", "p": (p["x"] + 0.25, p["y"] + 0.25), "tekst": str(p["nr"]), "h": 2.5, "lag": "tekst"})
        if d["punkter"]:
            xs = [p["x"] for p in d["punkter"]]
            ys = [p["y"] for p in d["punkter"]]
            x0, y = max(xs) + 3.0, max(ys)
            rad = 0.6
            kol = [0.0, 0.8, 2.7, 4.6]  # m på arket ved 1:100 tilsvarer 10 mm per meter
            hode = ["Punkt", "N", "Ø", "H"] if d["georeferert"] else ["Punkt", "Y", "X", "H"]
            for k, h in zip(kol, hode):
                prim.append({"t": "tekst", "p": (x0 + k, y), "tekst": h, "h": 2.5, "lag": "tekst"})
            if d["system"]:
                prim.append({"t": "tekst", "p": (x0, y + rad), "tekst": d["system"] + " · NN2000", "h": 2.0, "lag": "tekst"})
            for i, p in enumerate(d["punkter"], 1):
                a, b = (p["nord"], p["ost"]) if d["georeferert"] else (p["y"], p["x"])
                for k, v in zip(kol, [str(p["nr"]), f"{a:.3f}", f"{b:.3f}", f"{p['h']:.2f}"]):
                    prim.append({"t": "tekst", "p": (x0 + k, y - i * rad), "tekst": v.replace(".", ","), "h": 2.0, "lag": "tekst"})
        return {"prim": prim, "navn": "Utsettingsplan", "type": "utsetting"}
