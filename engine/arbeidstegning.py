# Arbeidstegninger: samme modell som søknadstegningene, men med det byggeplassen trenger –
# oppbygging av vegger, dekker og tak med tykkelser i snitt, dør- og vindusmerker med mål og brystning i plan,
# alle sjikt med skravur og høydemål. Velges for hele prosjektet (Tegningsnivå) eller per tegning.
import math

import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl


class Arbeidstegning:
    def tegningsnivaa(self):
        p = (self.f.by_type("IfcProject") or [None])[0] if self.f is not None else None
        d = (uel.get_pset(p, "ViddeArch_Markorer") or {}) if p is not None else {}
        return "arbeid" if d.get("Nivaa") == "arbeid" else "soknad"

    def sett_tegningsnivaa(self, nivaa):
        if nivaa not in ("soknad", "arbeid"):
            raise ValueError("Ukjent tegningsnivå")

        def fn():
            p = self.f.by_type("IfcProject")[0]
            self._pset(p, "ViddeArch_Markorer", {"Nivaa": nivaa, **({"Hoydemaal": True} if nivaa == "arbeid" else {})})
            # arbeidstegninger får tittelfeltet for kontroll og godkjenning når prosjektet bruker standardfeltet
            try:
                d = self.tittelfeltmaler()
                if nivaa == "arbeid" and d["aktiv"] == "Standard (to kolonner)":
                    self.sett_tittelfeltmaler_uten_historikk(d["egne"], "Arbeidstegning (kontroll og godkjenning)")
            except Exception:
                pass
            return {"nivaa": nivaa}, set()
        return self.kjor(fn)[0]

    def _arbeid(self, def_=None):
        v = (def_ or {}).get("nivaa")
        if v in ("soknad", "arbeid"):
            return v == "arbeid"
        return self.tegningsnivaa() == "arbeid"

    # ---------------------------------------------------------------- snitt: oppbygging
    def _oppbygging(self, el):
        mat = uel.get_material(el, should_skip_usage=True)
        if mat is None or not mat.is_a("IfcMaterialLayerSet"):
            return None
        def mm(t):
            v = self.tilm(t or 0) * 1000
            return f"{v:.1f}".replace(".", ",") if v < 1 else str(round(v))
        lag = [(mm(l.LayerThickness), l.Material.Name if l.Material else "") for l in mat.MaterialLayers]
        lag = [(t, n) for t, n in lag if n]
        if not lag:
            return None
        t = uel.get_type(el)
        tittel = (t.Name if t is not None else None) or mat.LayerSetName or el.Name or ""
        return mat.id(), tittel, lag

    def _oppbyggingsetiketter(self, kuttfelt, skala):
        """Én etikett per konstruksjonstype som er kuttet: navn og sjiktene med tykkelse (utvendig først), med pil til delen."""
        sett = {}
        for poly, klasse, el in kuttfelt:
            if not (el.is_a("IfcWall") or el.is_a("IfcSlab") or el.is_a("IfcRoof") or el.is_a("IfcCovering")):
                continue
            ob = self._oppbygging(el)
            if ob is None:
                continue
            g = max(getattr(poly, "geoms", [poly]), key=lambda x: x.area)
            if g.area < 1e-5:
                continue
            if ob[0] not in sett or g.area > sett[ob[0]][0].area:
                sett[ob[0]] = (g, el, ob)
        if not sett:
            return []
        alle = [g for g, _, _ in sett.values()]
        X0 = min(g.bounds[0] for g in alle)
        X1 = max(g.bounds[2] for g in alle)
        k = float(skala) / 1000.0
        h = 2.2
        lh = h * 1.45 * k
        # alle etikettene står i en kolonne til høyre, utenfor kotene, sortert ovenfra og ned som delene
        rader = []
        for g, el, (_, tittel, lag) in sett.values():
            c = g.representative_point()
            rader.append((c.y, c.x, el, tittel, lag))
        rader.sort(key=lambda r: -r[0])
        prim = []
        xt = X1 + 2.6 + 40 * k
        neste = math.inf
        for y, x, el, tittel, lag in rader:
            linjer = [tittel] + [f"{t} {n}" for t, n in lag]
            topp = min(y + lh * 0.5, neste)
            neste = topp - lh * len(linjer) - lh * 0.9
            ya = topp - lh * 0.45
            prim.append({"t": "linje", "a": (x, y), "b": (xt - 0.15, ya), "lag": "maal", "el": el.GlobalId})
            prim.append({"t": "sirkel", "p": (x, y), "r": 0.6 * k, "lag": "maal", "fylt": True})
            for i, tekst in enumerate(linjer):
                prim.append({"t": "tekst", "p": (xt, topp - lh * (i + 0.75)), "tekst": tekst, "h": h, "lag": "tekst", "anker": "start",
                             **({"fet": True} if i == 0 else {})})
        return prim

    # ---------------------------------------------------------------- plan: dør- og vindusmerker
    def _aapningsmerker(self, elementer, skala):
        """Merke, bredde × høyde og brystning ved hver dør og hvert vindu (mm), på innsiden av veggen."""
        k = float(skala) / 1000.0
        prim = []
        for d in elementer:
            if not (d.is_a("IfcDoor") or d.is_a("IfcWindow")):
                continue
            try:
                B = self.tilm(d.OverallWidth or 0)
                H = self.tilm(d.OverallHeight or 0)
                if B <= 0:
                    continue
                m = upl.get_local_placement(d.ObjectPlacement).copy()
                m[:3, 3] *= self.skala
                P = lambda x, y: tuple((m @ np.array([x, y, 0, 1.0]))[:2])
                ux, uy = m[0][0], m[1][0]
                vink = math.degrees(math.atan2(uy, ux))
                if vink > 90 or vink < -90:
                    vink += 180
                merke = getattr(d, "Tag", None) or ""
                tekst = f"{merke} {round(B * 1000)}×{round(H * 1000)}".strip()
                linjer = [tekst]
                if d.is_a("IfcWindow"):
                    try:
                        br = self._aapning_data(d)[4]
                        linjer.append(f"BR {round(br * 1000)}")
                    except Exception:
                        pass
                avst = 0.45 + 6 * k
                for i, t_ in enumerate(linjer):
                    p = P(B / 2, -(avst + i * 3.0 * k))
                    prim.append({"t": "tekst", "p": p, "tekst": t_, "h": 2.0, "lag": "tekst", "vinkel": vink, "el": d.GlobalId})
            except Exception:
                continue
        return prim
