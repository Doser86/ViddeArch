# ViddeArch – lydkontroll: vegger og dekker som skiller ulike bruksenheter (eller en enhet fra fellesareal)
# sjekkes mot et lydkrav for luftlyd (R'w i dB, egen standard 55 dB, kan endres per prosjekt). Lydklassen lagres som
# AcousticRating på delen. Veiledende med egne regler – akustikeren bestemmer kravene og løsningene.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import re

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_Lyd"


def desibel(tekst):
    m = re.search(r"(\d{2})", str(tekst or ""))
    return int(m.group(1)) if m else 0


class Lyd:
    def lydkrav(self):
        d = uel.get_pset(self.f.by_type("IfcProject")[0], PSET) or {}
        return float(d.get("Luftlyd") or 55.0)

    def sett_lydkrav(self, luftlyd):
        v = float(luftlyd)
        if not (20 <= v <= 80):
            raise ValueError("Lydkravet må være mellom 20 og 80 dB")

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Luftlyd": v})
            return {"luftlyd": v}, set()
        return self.kjor(fn)[0]

    def sett_lydklasse(self, ids, verdi):
        """Lydklasse (R'w i dB) på vegger og dekker; tom verdi fjerner den."""
        if not ids:
            raise ValueError("Velg en eller flere deler")
        v = str(verdi or "").strip()
        if v and not desibel(v):
            raise ValueError("Skriv lydklassen som dB, for eksempel 55")
        if v and re.fullmatch(r"\d{2}", v):
            v = f"R'w {v} dB"

        def fn():
            b = set()
            for gid in ids:
                el = self.f.by_guid(gid)
                navn = self._status_pset(el)
                d = uel.get_pset(el, navn, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=el, name=navn)
                API("pset.edit_pset", self.f, pset=ps, properties={"AcousticRating": v or None})
                b.add(gid)
            return {"antall": len(b)}, b
        return self.kjor(fn)

    def _enhet_av_rom(self):
        ut = {}
        for b in self.bruksenheter()["enheter"]:
            for r in b["rom"]:
                ut[r["id"]] = b["nummer"]
        return ut

    def _lydskiller(self):
        from shapely.geometry import Point, Polygon
        enhet = self._enhet_av_rom()
        if not enhet:
            return []
        funn = []
        etasjer = sorted(self.etasjer(), key=lambda x: x["kote"])
        rom_per = {}
        for e in etasjer:
            et = self.etasje(e["id"])
            rom_per[e["id"]] = [(sp, p) for sp, p in self._rom_i(et)] if hasattr(self, "_rom_i") else []
        for e in etasjer:
            et = self.etasje(e["id"])
            rom = rom_per[e["id"]]
            # vegger mellom rom på hver side
            for w in self.f.by_type("IfcWall"):
                if self._beholder(w) != et:
                    continue
                try:
                    pr = self._veggprofil_verden(w)
                    P = Polygon(pr) if pr and len(pr) >= 3 else None
                except Exception:
                    P = None
                if P is None or not P.is_valid or P.area < 1e-4:
                    continue
                a = self._vegg_akse(w)
                u = np.array(a[1][:2]) - np.array(a[0][:2])
                if np.linalg.norm(u) < 1e-6:
                    continue
                u = u / np.linalg.norm(u)
                n = np.array([-u[1], u[0]])
                c = np.array(P.centroid.coords[0])
                halv = (max(float((np.array(q) - c) @ n) for q in pr) - min(float((np.array(q) - c) @ n) for q in pr)) / 2
                sider = []
                for sg in (1, -1):
                    q = Point(*(c + n * sg * (halv + 0.15)))
                    sider.append(next((sp.GlobalId for sp, poly in rom if poly.buffer(0.02).contains(q)), None))
                if None in sider:
                    continue
                ea, eb = (enhet.get(s_, "felles") for s_ in sider)
                if ea != eb:
                    funn.append((w, "vegg", e["navn"], ea, eb))
            # dekket i etasjen mot etasjen under
            i = etasjer.index(e)
            if i == 0:
                continue
            under = rom_per[etasjer[i - 1]["id"]]
            for sl in self.f.by_type("IfcSlab"):
                if self._beholder(sl) != et or uel.get_predefined_type(sl) == "ROOF":
                    continue
                par = set()
                for sp, poly in rom:
                    # punkter over hele rommet, så alle rommene under blir funnet
                    x0, y0, x1, y1 = poly.bounds
                    for x in np.linspace(x0, x1, 9)[1:-1]:
                        for y in np.linspace(y0, y1, 9)[1:-1]:
                            q = Point(x, y)
                            if not poly.contains(q):
                                continue
                            ned = next((s2 for s2, p2 in under if p2.contains(q)), None)
                            if ned is None:
                                continue
                            ea, eb = enhet.get(sp.GlobalId, "felles"), enhet.get(ned.GlobalId, "felles")
                            if ea != eb:
                                par.add((ea, eb))
                for ea, eb in sorted(par):
                    funn.append((sl, "dekke", e["navn"], ea, eb))
        return funn

    def lydkontroll(self):
        krav = self.lydkrav()
        rader, sett = [], set()
        for el, art, etasje, ea, eb in self._lydskiller():
            if (el.GlobalId, ea, eb) in sett:
                continue
            sett.add((el.GlobalId, ea, eb))
            har = self._felles(el, "AcousticRating") or ""
            ok = desibel(har) >= krav
            rader.append({"id": el.GlobalId, "del": art, "navn": el.Name or ("Vegg" if art == "vegg" else "Dekke"), "etasje": etasje, "mellom": f"{ea} / {eb}",
                          "har": har, "ok": ok, "melding": "" if ok else ("Mangler lydklasse" if not har else f"Under {krav:.0f} dB")})
        return {"rader": rader, "krav": krav, "feil": sum(1 for r in rader if not r["ok"]), "enheter": bool(self._enhet_av_rom())}
