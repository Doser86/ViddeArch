# ViddeArch – låste mål og lik avstand (EQ) på målekjeder.
# Et låst segment holder lengden sin: endres modellen, flyttes delen i enden av segmentet (og alt etter den i kjeden)
# langs målelinjen til lengden stemmer igjen. Lik avstand fordeler punktene mellom første og siste likt. Første punkt
# står alltid fast. Delene flyttes hele (vegger, søyler, dører og vinduer) – det de er knyttet til i målet.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json

import numpy as np
import ifcopenshell.util.element as uel


class LaasteMaal:
    def _maaldata(self, el):
        d = uel.get_pset(el, "ViddeArch_Annotasjon") or {}
        if d.get("Art") != "maal":
            raise ValueError("Velg et mål")
        pts = [tuple(map(float, p.split(","))) for p in (d.get("Punkter") or "").split(";") if p]
        if len(pts) < 3:
            raise ValueError("Målet har for få punkter")
        return d, pts

    def _kjede(self, d, pts):
        """Målepunktene nå, sortert langs målelinjen: (u, [(t, punktindeks)])."""
        naa = self.maal_punkter_naa(d, pts) if d.get("Tilknytning") else pts
        P = [np.array(p[:2], float) for p in naa[:-1]]
        a, b = P[0], P[-1]
        L = float(np.linalg.norm(b - a))
        if L < 1e-6:
            return None, None, naa
        u = (b - a) / L
        rekke = sorted(((float((q - a) @ u), i) for i, q in enumerate(P)), key=lambda x: x[0])
        return u, rekke, naa

    def maallaas(self, gid):
        el = self.f.by_guid(gid)
        d, pts = self._maaldata(el)
        u, rekke, _ = self._kjede(d, pts)
        laast = json.loads(d.get("Laast") or "{}")
        seg = []
        if rekke:
            for k in range(len(rekke) - 1):
                seg.append({"nr": k, "lengde": round(rekke[k + 1][0] - rekke[k][0], 4), "laast": laast.get(str(k))})
        return {"segmenter": seg, "eq": bool(d.get("EQ") == "1"), "visEq": bool(d.get("EQVis") == "1"), "tilknyttet": bool(d.get("Tilknytning"))}

    def laas_maal(self, gid, segment, verdi=None, laas=True):
        """Låser (eller låser opp) segment nr. «segment» i målekjeden. Uten verdi låses dagens lengde."""
        el = self.f.by_guid(gid)
        d, pts = self._maaldata(el)
        info = self.maallaas(gid)
        seg = int(segment)
        if not (0 <= seg < len(info["segmenter"])):
            raise ValueError("Ugyldig segment")
        laast = json.loads(d.get("Laast") or "{}")
        if laas:
            v = float(info["segmenter"][seg]["lengde"] if verdi is None else verdi)
            if not (0.001 <= v <= 1000):
                raise ValueError("Lengden må være større enn 0")
            laast[str(seg)] = round(v, 4)
        else:
            laast.pop(str(seg), None)

        def fn():
            self._pset(el, "ViddeArch_Annotasjon", {"Laast": json.dumps(laast) if laast else ""})
            return {}, {gid}
        self.kjor(fn)
        return self.hold_maal([gid])

    def lik_avstand(self, gid, paa=True, vis_eq=None):
        """Lik avstand mellom punktene. vis_eq=True skriver «EQ» i stedet for tallene på tegningen."""
        el = self.f.by_guid(gid)
        d, _ = self._maaldata(el)
        vis = (d.get("EQVis") == "1") if vis_eq is None else bool(vis_eq)

        def fn():
            self._pset(el, "ViddeArch_Annotasjon", {"EQ": "1" if paa else "", "EQVis": "1" if (paa and vis) else ""})
            return {}, {gid}
        self.kjor(fn)
        return self.hold_maal([gid])

    def _maal_med_laas(self):
        ut = []
        for a in self.f.by_type("IfcAnnotation"):
            d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
            if d.get("Art") == "maal" and (d.get("Laast") or d.get("EQ") == "1"):
                ut.append(a)
        return ut

    def hold_maal(self, ids=None):
        """Flytter delene så låste mål og lik avstand stemmer. Returnerer (res, berort)."""
        maal = [self.f.by_guid(g) for g in ids] if ids else self._maal_med_laas()
        flytt = {}      # element -> (dx, dy)
        nye_pkt = {}    # mål -> nye punkter (for punkter uten tilknytning)
        konflikt = []
        for a in maal:
            try:
                d, pts = self._maaldata(a)
            except ValueError:
                continue
            u, rekke, naa = self._kjede(d, pts)
            if not rekke:
                continue
            laast = {int(k): float(v) for k, v in json.loads(d.get("Laast") or "{}").items()}
            eq = d.get("EQ") == "1"
            t = [x[0] for x in rekke]
            maal_t = list(t)
            if eq:
                n = len(t) - 1
                maal_t = [t[0] + (t[-1] - t[0]) * k / n for k in range(n + 1)]
            if eq and laast:
                konflikt.append(a.GlobalId)  # låste segmenter går foran lik avstand, så kjeden blir ikke helt lik
            for k in range(len(t) - 1):
                if k in laast:
                    skift = maal_t[k] + laast[k] - maal_t[k + 1]
                    for j in range(k + 1, len(t)):
                        maal_t[j] += skift
            tilk = json.loads(d.get("Tilknytning") or "[]") if d.get("Tilknytning") else []
            ny = [list(p) for p in pts]
            endret_pkt = False
            for (tk, i), tm in zip(rekke, maal_t):
                dt = tm - tk
                if abs(dt) < 1e-5:
                    continue
                dx, dy = float(u[0] * dt), float(u[1] * dt)
                t_i = tilk[i] if i < len(tilk) else None
                if t_i and t_i.get("el"):
                    gml = flytt.get(t_i["el"])
                    if gml is None:
                        flytt[t_i["el"]] = (dx, dy)
                    elif abs(gml[0] - dx) + abs(gml[1] - dy) > 1e-4:
                        konflikt.append(a.GlobalId)
                else:
                    ny[i] = [naa[i][0] + dx, naa[i][1] + dy]
                    endret_pkt = True
            if endret_pkt:
                nye_pkt[a] = ny
        berort = set()
        if not flytt and not nye_pkt:
            return {"flyttet": 0, "konflikt": sorted(set(konflikt))}, berort
        if flytt:
            # samme forskyvning grupperes, så hver del flyttes én gang
            grupper = {}
            for g, v in flytt.items():
                grupper.setdefault((round(v[0], 6), round(v[1], 6)), []).append(g)
            for (dx, dy), g in grupper.items():
                r = self.flytt(g, dx, dy)
                berort |= set(r[1]) if isinstance(r, tuple) else set(g)

        def fn():
            for a, ny in nye_pkt.items():
                self._sett_anno_punkter(a, "ViddeArch_Annotasjon", [tuple(p) for p in ny])
            return {}, {a.GlobalId for a in nye_pkt}
        if nye_pkt:
            berort |= self.kjor(fn)[1]
        return {"flyttet": len(flytt), "konflikt": sorted(set(konflikt))}, berort
