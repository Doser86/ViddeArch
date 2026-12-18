# ViddeArch – trapper med flere løp og repos (L, U og fritt), regnet ut fra etasjehøyden.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run


class Trapper:
    @staticmethod
    def _vendetrinn(m, u1, u2, b, k):
        """Vendetrinn i hjørnet (i stedet for repos): k trinn som stråler ut fra det indre hjørnet, i rekkefølge oppover."""
        h = b / 2
        n1 = np.array([-u1[1], u1[0]])
        side = 1.0 if float(u2 @ n1) > 0 else -1.0  # svinger mot venstre (+) eller høyre (−)
        w = n1 * side  # retningen trappen svinger mot
        C = lambda s_, t_: m + u1 * s_ * h + w * t_ * h
        pivot = C(-1, 1)  # indre hjørne
        sti = [C(-1, -1), C(1, -1), C(1, 1)]  # ytterkanten fra inngangen, rundt ytterhjørnet, til utgangen

        def ved(f):
            L = f * 4.0  # stien er 4h lang i enheter av h
            if L <= 2.0:
                return sti[0] + (sti[1] - sti[0]) * (L / 2.0)
            return sti[1] + (sti[2] - sti[1]) * ((L - 2.0) / 2.0)
        ut = []
        for i in range(k):
            f0, f1 = i / k, (i + 1) / k
            poly = [pivot, ved(f0)]
            if f0 < 0.5 < f1:
                poly.append(sti[1])
            poly.append(ved(f1))
            ut.append(poly)
        return ut

    @staticmethod
    def _trapp_oppsett(pts, b, H, maks_opptrinn=0.19, vende=0):
        """Deler senterlinjen i løp og repos, og fordeler trinnene etter lengden på løpene."""
        if len(pts) < 2:
            raise ValueError("Trappen trenger minst to punkter")
        k = len(pts) - 1
        lop = []
        for j in range(k):
            u = pts[j + 1] - pts[j]
            L = float(np.linalg.norm(u))
            if L < 1e-6:
                continue
            u /= L
            s = pts[j] + u * (b / 2 if j > 0 else 0.0)
            ende = pts[j + 1] - u * (b / 2 if j < k - 1 else 0.0)
            R = float((ende - s) @ u)
            lop.append({"s": s, "u": u, "R": R, "ekte": R >= 0.5, "hjorne": pts[j + 1] if j < k - 1 else None})
        ekte = [x for x in lop if x["ekte"]]
        if not ekte:
            raise ValueError("Løpene er for korte for en trapp")
        k = int(vende) if vende and int(vende) >= 2 else 1  # opptrinn i hvert hjørne: 1 = repos, k = k vendetrinn
        hj = sum(1 for x in lop if x["hjorne"] is not None)
        n = max(len(ekte) + 1 + (k - 1) * hj, math.ceil(H / float(maks_opptrinn)))
        r = H / n
        trinn_igjen = n - len(ekte) - (k - 1) * hj
        # inntrinn etter trappeformelen 2 × opptrinn + inntrinn ≈ 620 mm; løpene før siste fylles så langt de rekker,
        # siste løp får resten av trinnene og lengden sin av det (klikket gir bare retningen)
        g = min(0.30, max(0.22, 0.62 - 2 * r))
        for x in ekte[:-1]:
            x["t"] = max(1, min(trinn_igjen - (len(ekte) - 1), int(x["R"] / g + 1e-6)))
        ekte[-1]["t"] = max(1, trinn_igjen - sum(x["t"] for x in ekte[:-1]))
        # løpene før siste beholder lengden sin (reposet ligger der du klikket), siste løp blir så langt trinnene trenger
        ekte[-1]["R"] = ekte[-1]["t"] * g
        n = sum(x["t"] + 1 for x in ekte) + (k - 1) * hj
        r = H / n
        z = 0.0
        for x in lop:
            x["z0"] = z
            if x["ekte"]:
                x["g"] = x["R"] / x["t"]
                z += (x["t"] + 1) * r
            x["z1"] = z
            if x["hjorne"] is not None and k > 1:
                x["vende"] = k
                z += (k - 1) * r  # vendetrinnene: k opptrinn i stedet for ett opp på reposet
        return lop, ekte, n, r

    def er_trapp_lop(self, el):
        """Trapper med eget plansymbol (løpstrapp og spiraltrapp): ikke vanlig kutt/projeksjon i planen."""
        return el.is_a("IfcStair") and bool(uel.get_pset(el, "ViddeArch_Trapp") or uel.get_pset(el, "ViddeArch_Spiraltrapp"))

    def _trapp_plan(self, el, kote, zc):
        """Trappesymbol i plan: løp med trinnlinjer, repos, bruddlinje ved kuttet, gangpil og antall trinn."""
        d = uel.get_pset(el, "ViddeArch_Trapp") or {}
        try:
            pts = [np.array([float(a) for a in q.split(",")]) for q in d["Punkter"].split(";")]
        except Exception:
            return []
        b = float(d.get("Bredde") or 1.0)
        H = float(d.get("Hoyde") or 3.0)
        lop, ekte, n, r = self._trapp_oppsett(pts, b, H, float(d.get("MaksOpptrinn") or 0.19), int(d.get("Vendetrinn") or 0))
        m = upl.get_local_placement(el.ObjectPlacement)
        z0 = m[2][3] * self.skala
        kh = zc - z0  # kutthøyden målt fra foten av trappen
        prim = []
        L = lambda a, c, lag="projeksjon", st=False: prim.append({"t": "linje", "a": (float(a[0]), float(a[1])), "b": (float(c[0]), float(c[1])), "lag": lag, **({"stiplet": True} if st else {})})
        brudd = None
        for x in lop:
            u, s = x["u"], x["s"]
            v = np.array([-u[1], u[0]]) * b / 2
            if x["ekte"]:
                g = x["g"]
                for i in range(x["t"] + 1):
                    a = s + u * i * g
                    over = x["z0"] + (i + 1) * r > kh + 1e-6
                    L(a - v, a + v, st=over)
                for side in (-v, v):
                    # vangen: heltrukket under kuttet, stiplet over
                    i_k = min(x["t"], max(0, int((kh - x["z0"]) / r)))
                    a, c, e = s + side, s + u * i_k * g + side, s + u * x["R"] + side
                    if i_k > 0:
                        L(a, c)
                    if i_k < x["t"]:
                        L(c, e, st=True)
                if brudd is None and x["z0"] <= kh < x["z1"]:
                    i_k = min(x["t"], max(0, int((kh - x["z0"]) / r)))
                    brudd = (s + u * (i_k + 0.5) * g, u, v)
            if x["hjorne"] is not None and x.get("vende"):
                j_ = next(i for i, y in enumerate(lop) if y is x)
                nxt = lop[j_ + 1]["u"] if j_ + 1 < len(lop) else x["u"]
                for i_, poly in enumerate(self._vendetrinn(x["hjorne"], x["u"], nxt, b, x["vende"])):
                    over = x["z1"] + i_ * r > kh
                    for a, e in zip(poly, poly[1:] + poly[:1]):
                        L(a, e, st=over)
            elif x["hjorne"] is not None:
                c = x["hjorne"]
                h = b / 2
                ring = [(c[0] - h, c[1] - h), (c[0] + h, c[1] - h), (c[0] + h, c[1] + h), (c[0] - h, c[1] + h)]
                over = x["z1"] > kh
                for a, e in zip(ring, ring[1:] + ring[:1]):
                    L(a, e, st=over)
        if brudd is not None:
            p, u, v = brudd
            # skrå bruddlinje med et lite knekk, som vanlig i norske planer
            a = p - v * 1.05 - u * 0.15
            e = p + v * 1.05 + u * 0.15
            mid = (a + e) / 2
            q = np.array([-u[1], u[0]])
            L(a, mid - u * 0.06 + q * 0.02, "kutt")
            L(mid - u * 0.06 + q * 0.02, mid + u * 0.06 - q * 0.02, "kutt")
            L(mid + u * 0.06 - q * 0.02, e, "kutt")
        # gangpil langs senterlinjen fra første trinn, med punkt i starten
        linje = [pts[0]] + pts[1:-1] + [pts[-1]]
        for a, e in zip(linje, linje[1:]):
            L(a, e, "symbol")
        prim.append({"t": "sirkel", "p": (float(pts[0][0]), float(pts[0][1])), "r": 0.04, "lag": "symbol"})
        u = pts[-1] - pts[-2]
        u /= np.linalg.norm(u)
        q = np.array([-u[1], u[0]])
        spiss = pts[-1]
        L(spiss, spiss - u * 0.18 + q * 0.08, "symbol")
        L(spiss, spiss - u * 0.18 - q * 0.08, "symbol")
        g = min(x["g"] for x in ekte)
        tekst = f"{n} × {round(r * 1000)}/{round(g * 1000)}"
        u0 = lop[0]["u"]
        tp = pts[0] + u0 * 0.3 - np.array([-u0[1], u0[0]]) * min(0.3, b / 2 - 0.08)
        prim.append({"t": "tekst", "p": (float(tp[0]), float(tp[1])), "tekst": tekst, "h": 2.0, "lag": "tekst", "anker": "start",
                     "vinkel": (math.degrees(math.atan2(u0[1], u0[0])) + 90) % 180 - 90})
        return prim

    def trapp_lop(self, punkter, etasje_id, bredde=1.0, hoyde=None, maks_opptrinn=0.19, materiale="tre", vendetrinn=0):
        """Trapp langs senterlinjen punkter (nederst først). Hvert knekkpunkt får et repos på bredde × bredde.
        To punkter = rett trapp, tre = L-trapp, fire = U-trapp. Gir trappeformelen 2 × opptrinn + inntrinn tilbake."""
        pts = [np.array(p, float) for p in punkter]
        e, kote, eh = self._etasje_info(etasje_id)
        H = float(hoyde or eh)
        b = float(bredde)
        lop, ekte, n, r = self._trapp_oppsett(pts, b, H, maks_opptrinn, vendetrinn)

        def fn():
            P = self.tilp
            sb = self._sb()
            items = []

            def boks(hjorner, z0, z1):
                prof = sb.profile(sb.polyline([(P(x), P(y)) for x, y in hjorner], closed=True))
                items.append(sb.extrude(prof, magnitude=P(z1 - z0), position=(0.0, 0.0, P(z0))))

            inntrinn = []
            for x in lop:
                z = x["z0"]
                u, s = x["u"], x["s"]
                v = np.array([-u[1], u[0]]) * b / 2
                if x["ekte"]:
                    g = x["R"] / x["t"]
                    inntrinn.append(g)
                    for i in range(x["t"]):
                        topp = z + (i + 1) * r
                        a = s + u * i * g
                        c = s + u * (i + 1) * g
                        boks([a - v, c - v, c + v, a + v], max(0.0, topp - r - 0.18), topp)
                z = x["z1"]
                if x["hjorne"] is not None and x.get("vende"):
                    j_ = next(i for i, y in enumerate(lop) if y is x)
                    nxt = lop[j_ + 1]["u"] if j_ + 1 < len(lop) else x["u"]
                    for i_, poly in enumerate(self._vendetrinn(x["hjorne"], x["u"], nxt, b, x["vende"])):
                        topp = z + i_ * r
                        boks([tuple(q) for q in poly], max(0.0, topp - r - 0.18), topp)
                elif x["hjorne"] is not None:
                    m = x["hjorne"]
                    h = b / 2
                    boks([(m[0] - h, m[1] - h), (m[0] + h, m[1] - h), (m[0] + h, m[1] + h), (m[0] - h, m[1] + h)], max(0.0, z - 0.2), z)
            el = API("root.create_entity", self.f, ifc_class="IfcStair", name="Trapp")
            form = {1: "STRAIGHT_RUN_STAIR", 2: "QUARTER_TURN_STAIR", 3: "HALF_TURN_STAIR"}.get(len(lop), "USERDEFINED")
            if len(lop) == 2:
                d = abs(float(lop[0]["u"] @ lop[1]["u"]))
                form = "QUARTER_TURN_STAIR" if d < 0.3 else "USERDEFINED"
            if len(lop) == 3 and float(lop[0]["u"] @ lop[2]["u"]) < -0.9:
                form = "HALF_TURN_STAIR"
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = form
            elif hasattr(el, "ShapeType"):
                el.ShapeType = form
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
            self._plasser_si(el, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, kote], [0, 0, 0, 1]], float))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, *{"betong": ("Betong trapp", "concrete", (0.72, 0.72, 0.72)), "stål": ("Stål trapp med tretrinn", "steel", (0.45, 0.47, 0.5))}.get(materiale, ("Tre trapp", "wood", (0.80, 0.66, 0.46))))
            g = min(inntrinn)
            self._pset(el, "Pset_StairCommon", {"NumberOfRiser": n, "NumberOfTreads": n - len(ekte), "RiserHeight": P(r), "TreadLength": P(g)})
            self._pset(el, "ViddeArch_Trapp", {"Punkter": ";".join(f"{p[0]:.4f},{p[1]:.4f}" for p in pts), "Bredde": b, "Hoyde": H, "MaksOpptrinn": float(maks_opptrinn),
                                               "Vendetrinn": int(vendetrinn or 0)})
            formel = 2 * r + g
            return {"id": el.GlobalId, "trinn": n, "opptrinn": r, "inntrinn": g, "formel": formel, "form": form}, {el.GlobalId}
        return self.kjor(fn)
