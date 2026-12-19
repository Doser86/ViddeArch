# ViddeArch – male enkeltflater: én flate på en del (en side av en vegg, toppen av et dekke, en takflate) får eget
# materiale og egen farge uten å endre delen eller typen. Flaten huskes som retningen den vender i delens eget
# koordinatsystem, så malingen følger med når delen flyttes, roteres eller strekkes. Lagres i ViddeArch_Flatemaling.
# Malt areal regnes fra trekantene og kommer med i flatemalingslista (mengder for maling og kledning).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json
import re

import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

PSET = "ViddeArch_Flatemaling"
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
LIK = 0.985  # cos ≈ 10°: trekanter som vender samme vei som den malte flaten


class Flatemaling:
    def _flatemaling(self, el):
        d = uel.get_pset(el, PSET) or {}
        try:
            v = json.loads(d.get("Flater") or "[]")
        except Exception:
            v = []
        return [x for x in v if isinstance(x, dict) and len(x.get("n") or []) == 3]

    def _rotasjon(self, el):
        try:
            return np.array(upl.get_local_placement(el.ObjectPlacement), float)[:3, :3]
        except Exception:
            return np.eye(3)

    def mal_flate(self, gid, normal, materiale, farge):
        """Maler flaten på delen som vender i retningen «normal» (i verden, f.eks. fra klikket i 3D).
        Tom farge fjerner malingen fra den flaten."""
        el = self.f.by_guid(gid)
        if not getattr(el, "ObjectPlacement", None) or el.is_a("IfcAnnotation") or el.is_a("IfcSpace"):
            raise ValueError("Denne delen kan ikke males")
        n = np.array([float(x) for x in normal][:3])
        if np.linalg.norm(n) < 1e-6:
            raise ValueError("Ugyldig flate")
        if farge and not HEX.match(str(farge)):
            raise ValueError("Fargen må skrives som #rrggbb")
        R = self._rotasjon(el)
        lok = R.T @ (n / np.linalg.norm(n))
        lok = [round(float(x), 4) for x in lok / np.linalg.norm(lok)]
        flater = [x for x in self._flatemaling(el) if float(np.dot(x["n"], lok)) < LIK]
        if farge:
            flater.append({"n": lok, "materiale": str(materiale or "Maling").strip()[:60] or "Maling", "farge": str(farge).lower()})

        def fn():
            self._pset(el, PSET, {"Flater": json.dumps(flater, ensure_ascii=False) if flater else ""})
            return {"flater": len(flater)}, {gid}
        return self.kjor(fn)

    def fjern_flatemaling(self, ids):
        def fn():
            b = set()
            for gid in ids or []:
                el = self.f.by_guid(gid)
                if self._flatemaling(el):
                    self._pset(el, PSET, {"Flater": ""})
                    b.add(gid)
            return {"antall": len(b)}, b
        return self.kjor(fn)

    def _trekant_normaler(self, v, fc):
        V = np.asarray(v, float).reshape(-1, 3)
        F = np.asarray(fc, np.int64).reshape(-1, 3)
        if not len(F):
            return F, np.zeros((0, 3)), np.zeros(0)
        k = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        areal = np.linalg.norm(k, axis=1)
        n = k / np.maximum(areal, 1e-12)[:, None]
        return F, n, areal / 2

    def _bruk_flatemaling(self, el, v, fc, mid, mats):
        """Gir trekantene på malte flater et eget materiale i 3D-nettet."""
        flater = self._flatemaling(el)
        if not flater:
            return mid, mats
        _, n, _ = self._trekant_normaler(v, fc)
        if not len(n):
            return mid, mats
        R = self._rotasjon(el)
        mid = np.array(mid, np.int32).copy()
        if len(mid) != len(n):
            mid = np.resize(mid, len(n)) if len(mid) else np.zeros(len(n), np.int32)
        mats = list(mats)
        for fl in flater:
            retning = R @ np.array(fl["n"], float)
            treff = (n @ retning) >= LIK
            if not treff.any():
                continue
            h = fl["farge"]
            mats.append({"farge": [int(h[1:3], 16) / 255, int(h[3:5], 16) / 255, int(h[5:7], 16) / 255], "gjennomsiktig": 0.0,
                         "navn": fl["materiale"], "kategori": "", "malt": True})
            mid[treff] = len(mats) - 1
        return mid, mats

    def flatemalingsliste(self):
        """Malte flater i prosjektet med areal per materiale og farge."""
        import ifcopenshell.geom
        s = self._innstillinger()
        rader = []
        for el in self.f.by_type("IfcProduct"):
            flater = self._flatemaling(el) if getattr(el, "ObjectPlacement", None) else []
            if not flater:
                continue
            try:
                g = ifcopenshell.geom.create_shape(s, el).geometry
            except Exception:
                continue
            _, n, a = self._trekant_normaler(g.verts, g.faces)
            R = self._rotasjon(el)
            for fl in flater:
                treff = (n @ (R @ np.array(fl["n"], float))) >= LIK
                rader.append({"id": el.GlobalId, "navn": el.Name or el.is_a(), "materiale": fl["materiale"], "farge": fl["farge"],
                              "areal": round(float(a[treff].sum()), 2)})
        sum_ = {}
        for r in rader:
            k = (r["materiale"], r["farge"])
            sum_[k] = round(sum_.get(k, 0.0) + r["areal"], 2)
        return {"rader": rader, "sum": [{"materiale": k[0], "farge": k[1], "areal": v} for k, v in sorted(sum_.items())]}

    def flatemaling_for(self, gid):
        el = self.f.by_guid(gid)
        R = self._rotasjon(el)
        ut = []
        for fl in self._flatemaling(el):
            w = R @ np.array(fl["n"], float)
            ut.append({**fl, "verden": [round(float(x), 3) for x in w]})
        return {"flater": ut}
