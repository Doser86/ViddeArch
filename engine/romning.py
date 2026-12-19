# ViddeArch – rømningsavstand: gangavstanden fra hvert punkt i rommene til nærmeste utgang, regnet rundt vegger og
# gjennom dører (korteste vei i et rutenett med åtte retninger). Utganger er dører i yttervegger og rom med celletype
# Rømningsvei eller Trapperom. Grensen settes per prosjekt (egen standard 30 m) – veiledende, brannrådgiveren avgjør.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import heapq
import math

import numpy as np
import ifcopenshell.geom
import ifcopenshell.util.element as uel

PSET = "ViddeArch_Romning"
RUTE = 0.25


class Romning:
    def romningsgrense(self):
        d = uel.get_pset(self.f.by_type("IfcProject")[0], PSET) or {}
        return float(d.get("Maks") or 30.0)

    def sett_romningsgrense(self, maks):
        maks = float(maks)
        if not (1 <= maks <= 200):
            raise ValueError("Grensen må være mellom 1 og 200 m")

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Maks": maks})
            return {"maks": maks}, set()
        return self.kjor(fn)[0]

    def _fotavtrykk_av(self, el):
        from shapely.geometry import MultiPoint
        s = self._innstillinger()
        v = np.asarray(ifcopenshell.geom.create_shape(s, el).geometry.verts, float).reshape(-1, 3)[:, :2]
        return MultiPoint([tuple(p) for p in v]).convex_hull

    def _romningsfelt(self, etasje):
        """Avstandsfeltet for etasjen: (x0, y0, nx, ny, avstand[ny, nx], rom)."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.prepared import prep
        rom = self._rom_i(etasje) if hasattr(self, "_rom_i") else []
        if not rom:
            return None
        gang = unary_union([p for _, p in rom])
        dorer, utganger = [], []
        for d in self.f.by_type("IfcDoor"):
            if self._beholder(d) != etasje:
                continue
            try:
                fp = self._fotavtrykk_av(d).buffer(0.05)
            except Exception:
                continue
            dorer.append(fp)
            try:
                w = d.FillsVoids[0].RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement
                ute = bool(self._felles(w, "IsExternal"))
            except Exception:
                ute = False
            if ute:
                utganger.append(fp)
        for sp, p in rom:
            if hasattr(self, "branncelle_for") and self.branncelle_for(sp).get("type") in ("Rømningsvei", "Trapperom") and self.branncelle_for(sp).get("celle"):
                utganger.append(p)
        vegger = []
        for w in self.f.by_type("IfcWall"):
            if self._beholder(w) != etasje:
                continue
            try:
                pr = self._veggprofil_verden(w)
                if pr and len(pr) >= 3:
                    vegger.append(Polygon(pr).buffer(0))
            except Exception:
                pass
        # veggene gjøres minst én rute tykke, så veien ikke kan hoppe over en tynn vegg mellom to ruter;
        # dørene åpnes like bredt gjennom den tykkere veggen
        dorsone = unary_union(dorer).buffer(RUTE * 0.7) if dorer else None
        hinder = unary_union(vegger).buffer(RUTE * 0.55) if vegger else None
        if hinder is not None and dorsone is not None:
            hinder = hinder.difference(dorsone)
        fri = gang.buffer(RUTE * 0.3)
        if dorsone is not None:
            fri = fri.union(dorsone)
        if hinder is not None:
            fri = fri.difference(hinder)
        x0, y0, x1, y1 = fri.bounds
        nx, ny = int(math.ceil((x1 - x0) / RUTE)) + 1, int(math.ceil((y1 - y0) / RUTE)) + 1
        if nx * ny > 400000:
            raise ValueError("Etasjen er for stor for rømningsanalysen")
        from shapely.geometry import Point
        pf = prep(fri)
        pu = prep(unary_union(utganger)) if utganger else None
        fri_m = np.zeros((ny, nx), bool)
        ut_m = np.zeros((ny, nx), bool)
        for j in range(ny):
            for i in range(nx):
                q = Point(x0 + i * RUTE, y0 + j * RUTE)
                if pf.contains(q):
                    fri_m[j, i] = True
                    if pu is not None and pu.contains(q):
                        ut_m[j, i] = True
        dist = np.full((ny, nx), np.inf)
        h = []
        for j, i in zip(*np.nonzero(ut_m)):
            dist[j, i] = 0.0
            heapq.heappush(h, (0.0, int(j), int(i)))
        steg = [(-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (1, 1, math.sqrt(2))]
        while h:
            d0, j, i = heapq.heappop(h)
            if d0 > dist[j, i]:
                continue
            for dj, di, c in steg:
                jj, ii = j + dj, i + di
                if 0 <= jj < ny and 0 <= ii < nx and fri_m[jj, ii]:
                    if dj and di and not (fri_m[j, ii] and fri_m[jj, i]):
                        continue  # ikke skjær gjennom hjørner
                    nd = d0 + c * RUTE
                    if nd < dist[jj, ii]:
                        dist[jj, ii] = nd
                        heapq.heappush(h, (nd, jj, ii))
        return x0, y0, nx, ny, dist, rom, bool(utganger)

    def romningsavstand(self, etasje_id=None):
        from shapely.geometry import Point
        maks = self.romningsgrense()
        rader = []
        for e in self.etasjer():
            if etasje_id and e["id"] != etasje_id:
                continue
            felt = self._romningsfelt(self.etasje(e["id"]))
            if felt is None:
                continue
            x0, y0, nx, ny, dist, rom, har_ut = felt
            for sp, poly in rom:
                verdier = []
                for j in range(ny):
                    for i in range(nx):
                        if math.isfinite(dist[j, i]) and poly.contains(Point(x0 + i * RUTE, y0 + j * RUTE)):
                            verdier.append(dist[j, i])
                lengst = max(verdier) if verdier else None
                rader.append({"id": sp.GlobalId, "navn": sp.LongName or sp.Name or "", "etasje": e["navn"], "lengst": None if lengst is None else round(float(lengst), 1),
                              "ok": bool(lengst is not None and lengst <= maks), "naar": bool(verdier), "utganger": har_ut})
        return {"rader": rader, "maks": maks, "feil": sum(1 for r in rader if not r["ok"])}

    def romningsplan_defs(self):
        if self.f is None or not self.alle("IfcSpace"):
            return []
        return [{"id": "romning-" + e["id"], "type": "romningsplan", "navn": f"Rømningsplan – {e['navn']}", "etasje": e["id"]} for e in self.etasjer()]

    def tegn_romningsplan(self, etasje_id):
        t = self.tegn_plan(etasje_id, 1.2, False, "")
        prim = list(t["prim"])
        felt = self._romningsfelt(self.etasje(etasje_id))
        maks = self.romningsgrense()
        flater = []
        if felt is not None:
            x0, y0, nx, ny, dist, rom, _ = felt
            r = RUTE * 2  # grovere ruter i tegningen
            for j in range(0, ny, 2):
                for i in range(0, nx, 2):
                    d = dist[j, i]
                    if not math.isfinite(d):
                        continue
                    f = min(1.0, d / maks)
                    rgb = (int(34 + f * (220 - 34)), int(197 - f * (197 - 38)), int(94 - f * (94 - 38))) if d <= maks else (153, 27, 27)
                    x, y = x0 + i * RUTE - r / 2, y0 + j * RUTE - r / 2
                    flater.append({"t": "flate", "ytre": [(x, y), (x + r, y), (x + r, y + r), (x, y + r)], "fyll": "#%02x%02x%02x" % rgb, "strek0": True, "opasitet": 0.45, "lag": "sone"})
            for row in self.romningsavstand(etasje_id)["rader"]:
                sp = self.f.by_guid(row["id"])
                poly = next((p for s_, p in rom if s_ == sp), None)
                if poly is None:
                    continue
                m = poly.representative_point()
                tekst = f"{row['lengst']:.1f} m".replace(".", ",") if row["lengst"] is not None else "Ingen vei ut"
                prim.append({"t": "tekst", "p": (m.x, m.y - 1.1), "tekst": tekst, "h": 2.5, "lag": "tekst", "farge": "#15803d" if row["ok"] else "#b91c1c"})
        return {"prim": flater + prim, "navn": f"Rømningsplan – {t.get('navn', '')}".replace("Plan – ", ""), "type": "romningsplan"}
