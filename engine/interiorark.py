# ViddeArch – for interiørarkitekten: produktinfo på møbler, sanitær og lamper (FF&E), møbelliste gruppert per produkt
# med rom, antall og pris, fargekoder på romflatene (gulv, vegg, himling, list) og romkrav til romskjemaet.
# Fargekodene er fri tekst (for eksempel en kode fra fargekartet arkitekten bruker) med en visningsfarge ved siden av –
# ViddeArch har ingen egne fargekart.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import re

import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
PSET_P = "ViddeArch_Produkt"
PSET_F = "ViddeArch_Farger"
PSET_K = "ViddeArch_Romkrav"
PRODUKTFELT = {"produsent": "Produsent", "produkt": "Produkt", "artikkelnr": "Artikkelnr", "farge": "Farge", "leverandor": "Leverandor",
               "pris": "Pris", "lenke": "Lenke", "merknad": "Merknad"}
KRAVFELT = {"bruk": "Bruk", "lux": "Belysning", "lyd": "Lydkrav", "temperatur": "Temperatur", "merknad": "Merknad"}
FLATER = ("gulv", "vegg", "himling", "list")
MOBELKLASSER = ("IfcFurniture", "IfcFurnishingElement", "IfcSystemFurnitureElement", "IfcSanitaryTerminal", "IfcLightFixture")
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


class Interiorark:
    def _mobler(self):
        ut, sett = [], set()
        for k in MOBELKLASSER:
            try:
                for e in self.f.by_type(k):
                    if not e.is_a("IfcTypeObject") and e.id() not in sett:
                        sett.add(e.id())
                        ut.append(e)
            except Exception:
                pass
        for e in self.f.by_type("IfcBuildingElementProxy"):
            if e.id() not in sett and uel.get_pset(e, PSET_P):
                ut.append(e)
        return ut

    def produkt(self, el):
        d = uel.get_pset(el, PSET_P) or {}
        return {k: d.get(v) if k != "pris" else (float(d[v]) if d.get(v) not in (None, "") else None) for k, v in PRODUKTFELT.items()}

    def sett_produkt(self, ids, verdier):
        ok = {}
        for k, v in (verdier or {}).items():
            if k not in PRODUKTFELT:
                continue
            if k == "pris":
                if v in (None, ""):
                    ok[PRODUKTFELT[k]] = None
                    continue
                v = float(str(v).replace(",", ".").replace(" ", ""))
                if v < 0 or v > 1e8:
                    raise ValueError("Prisen er utenfor rimelige verdier")
                ok[PRODUKTFELT[k]] = v
            else:
                v = str(v or "").strip()
                if len(v) > 300:
                    raise ValueError("Teksten er for lang")
                ok[PRODUKTFELT[k]] = v or None
        els = [self.f.by_guid(g) for g in ids or []]
        if not els:
            raise ValueError("Velg møblene først")

        def fn():
            for el in els:
                d = uel.get_pset(el, PSET_P, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=el, name=PSET_P)
                API("pset.edit_pset", self.f, pset=ps, properties=ok)
            return {"antall": len(els)}, set()
        return self.kjor(fn)[0]

    def _rom_for_punkter(self):
        """Funksjon (x, y, z) -> rommet punktet ligger i (rommets omriss og høyde)."""
        from shapely.geometry import Point
        rom = []
        for sp in self.alle("IfcSpace"):
            try:
                poly, z0, z1 = self._rom_omriss(sp)
            except Exception:
                continue
            if poly is not None and not poly.is_empty:
                rom.append((sp, poly, z0, z1))

        def finn(x, y, z):
            p = Point(x, y)
            for sp, poly, z0, z1 in rom:
                if z0 - 0.3 <= z <= z1 + 0.05 and poly.buffer(0.02).contains(p):
                    return sp
            return None
        return finn

    def _midtpunkt(self, el):
        try:
            m = self._mesh(el)
            if m:
                v = m[0]
                c = (v.min(0) + v.max(0)) / 2
                return float(c[0]), float(c[1]), float(v[:, 2].min()) + 0.05
        except Exception:
            pass
        m = upl.get_local_placement(el.ObjectPlacement)
        return float(m[0][3] * self.skala), float(m[1][3] * self.skala), float(m[2][3] * self.skala) + 0.05

    def mobelliste(self):
        """Møbler, sanitær og lamper: hver del med rom og produktinfo, og en liste gruppert per produkt."""
        finn = self._rom_for_punkter()
        deler = []
        for el in self._mobler():
            sp = finn(*self._midtpunkt(el))
            info = self.rom_info(sp)["rom"] if sp is not None else None
            beh = self._beholder(el)
            deler.append({"id": el.GlobalId, "navn": el.Name or "", "klasse": el.is_a(), "etasje": beh.Name if beh else "",
                          "rom": (f"{info['nummer']} {info['navn']}".strip() if info else ""), **self.produkt(el)})
        grupper = {}
        for d in deler:
            k = (d["navn"], d["produsent"] or "", d["produkt"] or "", d["artikkelnr"] or "", d["farge"] or "", d["pris"])
            g = grupper.setdefault(k, {"navn": d["navn"], "produsent": d["produsent"], "produkt": d["produkt"], "artikkelnr": d["artikkelnr"],
                                       "farge": d["farge"], "leverandor": d["leverandor"], "pris": d["pris"], "antall": 0, "rom": [], "ids": []})
            g["antall"] += 1
            g["ids"].append(d["id"])
            if d["rom"] and d["rom"] not in g["rom"]:
                g["rom"].append(d["rom"])
        rader = sorted(grupper.values(), key=lambda g: (g["navn"].lower(), g["produsent"] or ""))
        for g in rader:
            g["sum"] = round(g["pris"] * g["antall"], 2) if g["pris"] is not None else None
        return {"deler": deler, "rader": rader, "sum": round(sum(g["sum"] or 0 for g in rader), 2),
                "utenPris": sum(g["antall"] for g in rader if g["pris"] is None)}

    # ---------- farger på romflatene ----------
    def romfarger(self, sp):
        d = uel.get_pset(sp, PSET_F) or {}
        return {f: {"kode": d.get(f.capitalize() + "Kode") or "", "farge": d.get(f.capitalize() + "Farge") or ""} for f in FLATER}

    def sett_romfarger(self, ids, verdier):
        """verdier: {gulv|vegg|himling|list: {kode, farge (#rrggbb)}} – tom tekst fjerner."""
        ok = {}
        for f, v in (verdier or {}).items():
            if f not in FLATER or not isinstance(v, dict):
                continue
            if "kode" in v:
                kode = str(v["kode"] or "").strip()
                if len(kode) > 80:
                    raise ValueError("Fargekoden er for lang")
                ok[f.capitalize() + "Kode"] = kode or None
            if "farge" in v:
                fa = str(v["farge"] or "").strip()
                if fa and not _HEX.match(fa):
                    raise ValueError("Visningsfargen må være på formen #rrggbb")
                ok[f.capitalize() + "Farge"] = fa or None
        rom = [self.f.by_guid(g) for g in ids or []]

        def fn():
            berort = set()
            for sp in rom:
                d = uel.get_pset(sp, PSET_F, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=sp, name=PSET_F)
                API("pset.edit_pset", self.f, pset=ps, properties=ok)
                # belegg som allerede er laget i rommet får den nye fargen
                for el in self.alle("IfcCovering"):
                    b = uel.get_pset(el, "ViddeArch_Belegg") or {}
                    if b.get("Rom") == sp.GlobalId and b.get("Art") in FLATER:
                        fa = self.romfarger(sp)[b["Art"]]["farge"]
                        if fa:
                            self._farge_paa(el, fa)
                            berort.add(el.GlobalId)
            return {"antall": len(rom)}, berort
        return self.kjor(fn)

    def _farge_paa(self, el, hexfarge):
        rgb = tuple(int(hexfarge[i:i + 2], 16) / 255 for i in (1, 3, 5))
        navn = (el.Name or "Belegg") + " " + hexfarge
        try:
            stil = self._overflatestil(navn, rgb, 0.0)
            for rep in (el.Representation.Representations if el.Representation else []):
                for it in rep.Items:
                    API("style.assign_item_style", self.f, item=it, style=stil)
        except Exception:
            pass

    # ---------- romkrav ----------
    def romkrav(self, sp):
        d = uel.get_pset(sp, PSET_K) or {}
        return {k: d.get(v) or "" for k, v in KRAVFELT.items()}

    def sett_romkrav(self, ids, verdier):
        ok = {}
        for k, v in (verdier or {}).items():
            if k in KRAVFELT:
                v = str(v or "").strip()
                if len(v) > 500:
                    raise ValueError("Teksten er for lang")
                ok[KRAVFELT[k]] = v or None
        rom = [self.f.by_guid(g) for g in ids or []]

        def fn():
            for sp in rom:
                d = uel.get_pset(sp, PSET_K, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=sp, name=PSET_K)
                API("pset.edit_pset", self.f, pset=ps, properties=ok)
            return {"antall": len(rom)}, set()
        return self.kjor(fn)[0]

    def romskjema(self):
        """Ett ark per rom: mål, overflater med fargekode, dører og vinduer, møbler i rommet og romkrav."""
        ml = self.mobelliste()["deler"]
        rader = []
        for r in self.overflateliste()["rader"]:
            sp = self.f.by_guid(r["id"])
            rom_tekst = f"{r['nummer']} {r['navn']}".strip()
            mob = {}
            for d in ml:
                if d["rom"] == rom_tekst:
                    mob[d["navn"]] = mob.get(d["navn"], 0) + 1
            rader.append({**r, "farger": self.romfarger(sp), "krav": self.romkrav(sp),
                          "mobler": [{"navn": k, "antall": v} for k, v in sorted(mob.items())]})
        return {"rader": rader}
