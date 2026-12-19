# ViddeArch – parkering: en rad med parkeringsplasser langs en linje. Hver plass er et rom av typen PARKING i IFC
# (nummer, bredde, lengde, HC-plass), så de telles i lister og følger med til andre fag. Standardmålene er våre
# egne utgangsverdier (2,5 × 5,0 m, HC-plass 4,5 m bred) og kan endres – kommunens krav gjelder.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import uuid

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_Parkering"


class Parkering:
    def er_parkering(self, sp):
        return getattr(sp, "PredefinedType", None) == "PARKING" or bool(uel.get_pset(sp, PSET))

    def parkering(self, p1, p2, etasje_id, bredde=2.5, lengde=5.0, side=1, hc=0, hc_bredde=4.5):
        """Plasser langs linjen p1–p2, på venstre side (side=1) eller høyre (side=-1). De første hc plassene blir HC-plasser."""
        bredde, lengde, hc_bredde, hc = float(bredde), float(lengde), float(hc_bredde), int(hc)
        if not (1.8 <= bredde <= 6 and 3 <= lengde <= 12 and 2 <= hc_bredde <= 8 and 0 <= hc <= 100):
            raise ValueError("Ugyldige mål for parkeringsplassene")
        a, b = np.array(p1[:2], float), np.array(p2[:2], float)
        L = float(np.linalg.norm(b - a))
        if L < bredde:
            raise ValueError("Linjen er kortere enn én plass")
        u = (b - a) / L
        n = np.array([-u[1], u[0]]) * (1 if float(side) >= 0 else -1)
        plasser, t = [], 0.0
        while True:
            w = hc_bredde if len(plasser) < hc else bredde
            if t + w > L + 1e-6:
                break
            plasser.append((t, w, len(plasser) < hc))
            t += w
        if not plasser:
            raise ValueError("Linjen er kortere enn én plass")
        e, kote, _ = self._etasje_info(etasje_id)
        rad = uuid.uuid4().hex[:8]
        start = sum(1 for sp in self.alle("IfcSpace") if self.er_parkering(sp))

        def fn():
            P = self.tilp
            sb = self._sb()
            ider = set()
            for i, (t0, w, er_hc) in enumerate(plasser):
                q0 = a + u * t0
                ring = [q0, q0 + u * w, q0 + u * w + n * lengde, q0 + n * lengde]
                d1, d2 = ring[1] - ring[0], ring[3] - ring[0]
                if d1[0] * d2[1] - d1[1] * d2[0] < 0:
                    ring = ring[::-1]
                o = ring[0]
                profil = sb.profile(sb.polyline([(P(x - o[0]), P(y - o[1])) for x, y in ring], closed=True))
                solid = sb.extrude(profil, magnitude=P(0.02))
                el = API("root.create_entity", self.f, ifc_class="IfcSpace", name=f"P{start + i + 1}")
                el.LongName = "HC-plass" if er_hc else "Parkeringsplass"
                if hasattr(el, "PredefinedType"):
                    el.PredefinedType = "PARKING"
                API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [solid]))
                self._plasser_si(el, self._ramme((o[0], o[1], kote), (1, 0)))
                API("aggregate.assign_object", self.f, relating_object=e, products=[el])
                qto = API("pset.add_qto", self.f, product=el, name="Qto_SpaceBaseQuantities")
                API("pset.edit_qto", self.f, qto=qto, properties={"NetFloorArea": w * lengde, "GrossFloorArea": w * lengde, "Height": P(0.02)})
                self._pset(el, PSET, {"Rad": rad, "HC": bool(er_hc), "Bredde": w, "Lengde": lengde})
                ider.add(el.GlobalId)
            return {"antall": len(plasser), "hc": sum(1 for p in plasser if p[2]), "rad": rad, "rest": round(L - t, 2)}, ider
        return self.kjor(fn)

    def parkeringsliste(self):
        rader = {}
        for sp in self.alle("IfcSpace"):
            if not self.er_parkering(sp):
                continue
            d = uel.get_pset(sp, PSET) or {}
            beh = sp.Decomposes[0].RelatingObject if sp.Decomposes else self._beholder(sp)
            k = (beh.Name if beh else "", d.get("Rad") or "")
            x = rader.setdefault(k, {"etasje": k[0], "rad": k[1], "antall": 0, "hc": 0, "plasser": []})
            x["antall"] += 1
            x["hc"] += 1 if d.get("HC") else 0
            x["plasser"].append(sp.Name)
        liste = sorted(rader.values(), key=lambda r: (r["etasje"], r["plasser"][0] if r["plasser"] else ""))
        return {"rader": liste, "antall": sum(r["antall"] for r in liste), "hc": sum(r["hc"] for r in liste)}

    def parkering_prim(self, etasje):
        """Omriss, nummer og HC-merke for parkeringsplassene i planen (plassene er for lave til å kuttes av snittet)."""
        prim = []
        for sp in self.alle("IfcSpace"):
            if not self.er_parkering(sp):
                continue
            d = uel.get_pset(sp, PSET) or {}
            beh = sp.Decomposes[0].RelatingObject if sp.Decomposes else self._beholder(sp)
            if beh != etasje:
                continue
            try:
                poly, _, _ = self._rom_polygon(sp)
                c = poly.centroid
                ring = list(poly.exterior.coords)
                for q0, q1 in zip(ring, ring[1:]):
                    prim.append({"t": "linje", "a": tuple(q0[:2]), "b": tuple(q1[:2]), "lag": "projeksjon", "el": sp.GlobalId})
                prim.append({"t": "tekst", "p": (c.x, c.y - 1.4), "tekst": sp.Name or "", "h": 2.5, "lag": "tekst", "el": sp.GlobalId})
                if not d.get("HC"):
                    continue
                prim.append({"t": "sirkel", "p": (c.x, c.y + 1.2), "r": 0.55, "lag": "symbol", "el": sp.GlobalId})
                prim.append({"t": "tekst", "p": (c.x, c.y + 1.05), "tekst": "HC", "h": 3.0, "lag": "tekst", "el": sp.GlobalId})
            except Exception:
                pass
        return prim
