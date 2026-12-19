# ViddeArch – brannceller og brannplan. Rommene samles i brannceller (navn, type og brannmotstand cellen skal ha).
# Vegger som skiller to celler, og dører i dem, sjekkes mot kravet til cellene – med egne regler: klassen på
# veggen (EI/REI xx) må ha minst like mange minutter som cellen med strengest krav, og dører i veggen må ha egen klasse.
# Brannplanen per etasje viser cellene i farge, skilleveggene med tykk strek og klasse, og en tegnforklaring.
# Veiledende – brannrådgiver bestemmer cellene og klassene.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import re

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_Brann"
TYPER = ["Branncelle", "Rømningsvei", "Trapperom", "Teknisk rom", "Boenhet"]
FARGER = ["#fde2e2", "#fff2cc", "#dbeafe", "#dcfce7", "#ede9fe", "#fce7f3", "#e0f2fe", "#fef3c7"]
KLASSER = ["EI 15", "EI 30", "EI 60", "EI 90", "EI 120", "REI 30", "REI 60", "REI 90", "REI 120"]
DORKLASSER = ["EI2 30-Sa", "EI2 30-CSa", "EI2 60-Sa", "EI2 60-CSa", "EI2 90-CSa", "E 30-Sa"]


def minutter(klasse):
    m = re.search(r"(\d{2,3})", str(klasse or ""))
    return int(m.group(1)) if m else 0


class Brann:
    def _rom_i(self, etasje):
        ut = []
        for sp in self.alle("IfcSpace"):
            e_ = sp.Decomposes[0].RelatingObject if sp.Decomposes else self._beholder(sp)
            if e_ != etasje or (hasattr(self, "er_parkering") and self.er_parkering(sp)):
                continue
            try:
                poly, _, _ = self._rom_polygon(sp)
            except Exception:
                poly = None
            if poly is not None and not poly.is_empty:
                ut.append((sp, poly))
        return ut

    def branncelle_for(self, sp):
        d = uel.get_pset(sp, PSET) or {}
        return {"celle": d.get("Celle") or "", "type": d.get("Type") or "Branncelle", "klasse": d.get("Klasse") or ""}

    def sett_branncelle(self, ids, celle, type_="Branncelle", klasse=""):
        """Legger rommene i en branncelle. Tom celle tar dem ut."""
        if not ids:
            raise ValueError("Velg ett eller flere rom")
        if type_ not in TYPER:
            raise ValueError("Ukjent celletype")
        celle = str(celle or "").strip()[:40]

        def fn():
            b = set()
            for gid in ids:
                sp = self.f.by_guid(gid)
                if not sp.is_a("IfcSpace"):
                    raise ValueError("Brannceller lages av rom")
                self._pset(sp, PSET, {"Celle": celle, "Type": type_ if celle else "", "Klasse": str(klasse or "") if celle else ""})
                b.add(gid)
            return {"antall": len(b)}, b
        return self.kjor(fn)

    def brannceller(self):
        celler = {}
        for sp in self.alle("IfcSpace"):
            c = self.branncelle_for(sp)
            if not c["celle"]:
                continue
            x = celler.setdefault(c["celle"], {"celle": c["celle"], "type": c["type"], "klasse": c["klasse"], "rom": [], "areal": 0.0})
            if minutter(c["klasse"]) > minutter(x["klasse"]):
                x["klasse"] = c["klasse"]
            try:
                poly, _, _ = self._rom_polygon(sp)
                a = float(poly.area) if poly is not None else 0.0
            except Exception:
                a = 0.0
            x["rom"].append({"id": sp.GlobalId, "navn": sp.LongName or sp.Name or "", "areal": round(a, 1)})
            x["areal"] = round(x["areal"] + a, 1)
        liste = sorted(celler.values(), key=lambda c: c["celle"])
        for i, c in enumerate(liste):
            c["farge"] = FARGER[i % len(FARGER)]
        return {"celler": liste, "typer": TYPER, "klasser": KLASSER, "dorklasser": DORKLASSER}

    def _skillevegger(self, etasje):
        """Vegger mellom to ulike brannceller i etasjen: [(vegg, celle_a, celle_b, krav)]."""
        from shapely.geometry import Point, Polygon
        rom = self._rom_i(etasje)
        if not rom:
            return []
        celle = {sp.GlobalId: self.branncelle_for(sp) for sp, _ in rom}
        ut = []
        for w in self.f.by_type("IfcWall"):
            if self._beholder(w) != etasje:
                continue
            try:
                pr = self._veggprofil_verden(w)
            except Exception:
                pr = None
            if not pr or len(pr) < 3:
                continue
            P = Polygon(pr)
            if not P.is_valid or P.area < 1e-4:
                continue
            a = self._vegg_akse(w)
            u = np.array(a[1][:2]) - np.array(a[0][:2])
            if np.linalg.norm(u) < 1e-6:
                continue
            u = u / np.linalg.norm(u)
            n = np.array([-u[1], u[0]])
            c = np.array(P.centroid.coords[0])
            proj = [float((np.array(q) - c) @ n) for q in pr]
            halv = (max(proj) - min(proj)) / 2
            sider = []
            for sg in (1, -1):
                q = Point(*(c + n * sg * (halv + 0.15)))
                sider.append(next((sp.GlobalId for sp, poly in rom if poly.buffer(0.02).contains(q)), None))
            ca, cb = (celle.get(s_, {}).get("celle", "") if s_ else "" for s_ in sider)
            if None not in sider and (ca or cb) and ca != cb:
                # rom på begge sider: to ulike celler, eller en celle mot et rom uten celle (ytterveggene er ikke skiller)
                kla = [celle[s_]["klasse"] for s_ in sider if s_ and celle.get(s_, {}).get("celle")]
                ut.append((w, ca or "–", cb or "–", max(kla, key=minutter) if kla else ""))
        return ut

    def _dorer_i(self, w):
        ut = []
        for rel in getattr(w, "HasOpenings", []) or []:
            for f in getattr(rel.RelatedOpeningElement, "HasFillings", []) or []:
                if f.RelatedBuildingElement.is_a("IfcDoor"):
                    ut.append(f.RelatedBuildingElement)
        return ut

    def brannkontroll(self):
        """Funn: skillevegger og dører mellom brannceller uten klasse eller med for lav klasse."""
        funn = []
        for e in self.etasjer():
            et = self.etasje(e["id"])
            for w, ca, cb, krav in self._skillevegger(et):
                har = self._felles(w, "FireRating") or ""
                ok = minutter(har) >= minutter(krav) and (bool(har) or not krav)
                funn.append({"id": w.GlobalId, "del": "vegg", "navn": w.Name or "Vegg", "etasje": e["navn"], "celler": f"{ca} / {cb}", "krav": krav, "har": har,
                             "ok": bool(ok and har), "melding": "" if (ok and har) else ("Mangler brannklasse" if not har else f"Lavere enn {krav}")})
                for d in self._dorer_i(w):
                    hd = self._felles(d, "FireRating") or ""
                    dok = bool(hd) and minutter(hd) >= min(minutter(krav), 60) / 2
                    funn.append({"id": d.GlobalId, "del": "dør", "navn": d.Name or "Dør", "etasje": e["navn"], "celler": f"{ca} / {cb}", "krav": krav, "har": hd,
                                 "ok": dok, "melding": "" if dok else ("Dør i brannskille mangler brannklasse" if not hd else "Lav klasse for døren")})
        return {"funn": funn, "feil": sum(1 for f in funn if not f["ok"])}

    def sett_brannklasse(self, ids, klasse):
        """Brannklasse (FireRating) på vegger, dekker og dører."""
        if not ids:
            raise ValueError("Velg en eller flere deler")

        def fn():
            b = set()
            for gid in ids:
                el = self.f.by_guid(gid)
                navn = self._status_pset(el)
                d = uel.get_pset(el, navn, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=el, name=navn)
                API("pset.edit_pset", self.f, pset=ps, properties={"FireRating": str(klasse) or None})
                b.add(gid)
            return {"antall": len(b)}, b
        return self.kjor(fn)

    def brannplan_defs(self):
        if self.f is None or not any(self.branncelle_for(sp)["celle"] for sp in self.alle("IfcSpace")):
            return []
        return [{"id": "brann-" + e["id"], "type": "brannplan", "navn": f"Brannplan – {e['navn']}", "etasje": e["id"]} for e in self.etasjer()]

    def tegn_brannplan(self, etasje_id):
        t = self.tegn_plan(etasje_id, 1.2, False, "")
        prim = list(t["prim"])
        et = self.etasje(etasje_id)
        farge = {c["celle"]: c["farge"] for c in self.brannceller()["celler"]}
        flater = []
        for sp, poly in self._rom_i(et):
            c = self.branncelle_for(sp)
            if not c["celle"]:
                continue
            for g in getattr(poly, "geoms", [poly]):
                flater.append({"t": "flate", "ytre": [tuple(p) for p in list(g.exterior.coords)[:-1]], "fyll": farge.get(c["celle"], "#eeeeee"), "strek0": True, "lag": "sone"})
            m = poly.representative_point()
            prim.append({"t": "tekst", "p": (m.x, m.y - 1.1), "tekst": f"{c['celle']} {c['klasse']}".strip(), "h": 2.5, "lag": "tekst", "farge": "#b91c1c"})
        for w, ca, cb, krav in self._skillevegger(et):
            a = self._vegg_akse(w)
            p0, p1 = tuple(a[0][:2]), tuple(a[1][:2])
            prim.append({"t": "linje", "a": p0, "b": p1, "lag": "rev", "farge": "#dc2626", "w": 0.7, "stiplet": True})
            # klassen skrives en fjerdedel inn på veggen og litt ut fra den, så den ikke havner oppå dører
            uu = np.array(p1) - np.array(p0)
            nn = np.array([-uu[1], uu[0]]) / max(np.linalg.norm(uu), 1e-9)
            m = tuple(np.array(p0) + uu * 0.25 + nn * 0.45)
            har = self._felles(w, "FireRating") or "?"
            prim.append({"t": "tekst", "p": m, "tekst": har, "h": 2.0, "lag": "tekst", "farge": "#dc2626"})
            for d in self._dorer_i(w):
                hd = self._felles(d, "FireRating")
                if hd:
                    try:
                        import ifcopenshell.util.placement as upl
                        mm = upl.get_local_placement(d.ObjectPlacement)
                        prim.append({"t": "tekst", "p": (mm[0][3] * self.skala, mm[1][3] * self.skala - 0.5), "tekst": hd, "h": 1.8, "lag": "tekst", "farge": "#dc2626", "anker": "start"})
                    except Exception:
                        pass
        # tegnforklaring
        xs = [q[0] for p in prim if p.get("t") == "linje" for q in (p["a"], p["b"])]
        ys = [q[1] for p in prim if p.get("t") == "linje" for q in (p["a"], p["b"])]
        if xs:
            x0, y = max(xs) + 2.0, max(ys)
            prim.append({"t": "tekst", "p": (x0, y), "tekst": "Brannceller", "h": 3.0, "lag": "tekst", "anker": "start"})
            for i, c in enumerate(self.brannceller()["celler"], 1):
                yy = y - i * 0.8
                flater.append({"t": "flate", "ytre": [(x0, yy), (x0 + 0.6, yy), (x0 + 0.6, yy + 0.45), (x0, yy + 0.45)], "fyll": c["farge"], "lag": "sone"})
                prim.append({"t": "tekst", "p": (x0 + 0.8, yy + 0.05), "tekst": f"{c['celle']} – {c['type']} {c['klasse']}".strip(), "h": 2.0, "lag": "tekst", "anker": "start"})
            yy = y - (len(farge) + 1) * 0.8
            prim.append({"t": "linje", "a": (x0, yy + 0.2), "b": (x0 + 0.6, yy + 0.2), "lag": "rev", "farge": "#dc2626", "w": 0.7, "stiplet": True})
            prim.append({"t": "tekst", "p": (x0 + 0.8, yy + 0.05), "tekst": "Brannskille med klasse", "h": 2.0, "lag": "tekst", "anker": "start"})
        return {"prim": flater + prim, "navn": f"Brannplan – {t.get('navn', '')}".replace("Plan – ", ""), "type": "brannplan"}
