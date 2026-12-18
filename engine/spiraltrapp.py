"""Spiraltrapp (vindeltrapp rundt en midtsøyle, som ArchiCADs spiraltrapp): sentrum, ytre radius, høyde og dreieretning.
Trinnene er sektorer rundt søylen; gangbredden og inntrinnet måles på ganglinjen (ca. 2/3 ut fra senteret)."""
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run


class Spiraltrapp:
    def spiraltrapp(self, senter, etasje_id, radius=1.0, hoyde=None, maks_opptrinn=0.19, start_vinkel=0.0, dreiing=None,
                    mot_klokka=True, soyle=0.1, materiale="stål"):
        e, kote, eh = self._etasje_info(etasje_id)
        H = float(hoyde or eh)
        R = float(radius)
        if not 0.6 <= R <= 3.0:
            raise ValueError("Radien på spiraltrappen må være mellom 600 mm og 3 m")
        rs = float(soyle)
        n = max(3, math.ceil(H / float(maks_opptrinn)))
        r = H / n
        # standard: ganglinjen (2/3 R) gir inntrinn ca. 2R+G = 630 mm; dreiningen følger av det
        rg = (rs + R) * 0.62
        if dreiing is None:
            g = min(0.30, max(0.18, 0.63 - 2 * r))
            dreiing = math.degrees(n * g / rg)
        tot = math.radians(float(dreiing))
        if not math.radians(180) <= tot <= math.radians(1080):
            raise ValueError("Dreiningen må være mellom 180° og 1080°")
        dv = tot / n
        g = dv * rg
        retn = 1.0 if mot_klokka else -1.0
        cx, cy = float(senter[0]), float(senter[1])
        a0 = math.radians(float(start_vinkel))

        def fn():
            P = self.tilp
            sb = self._sb()
            items = []
            for i in range(n - 1):  # øverste opptrinn er dekket over
                v0 = a0 + retn * i * dv
                v1 = a0 + retn * (i + 1) * dv
                k = 8
                ytre = [(cx + R * math.cos(v0 + (v1 - v0) * j / k), cy + R * math.sin(v0 + (v1 - v0) * j / k)) for j in range(k + 1)]
                indre = [(cx + rs * math.cos(v1), cy + rs * math.sin(v1)), (cx + rs * math.cos(v0), cy + rs * math.sin(v0))]
                pts = ytre + indre
                if retn < 0:
                    pts = pts[::-1]
                topp = (i + 1) * r
                prof = sb.profile(sb.polyline([(P(x), P(y)) for x, y in pts], closed=True))
                items.append(sb.extrude(prof, magnitude=P(0.05), position=(0.0, 0.0, P(topp - 0.05))))
            # midtsøyle
            items.append(sb.extrude(sb.profile(sb.circle(center=(P(cx), P(cy)), radius=P(rs))), magnitude=P(H + 0.9)))
            # rekkverk i ytterkant: en spile per trinn og håndløper som følger spiralen (900 mm over trinnene)
            rr = R - 0.04
            hl = []
            for i in range(n - 1):
                v = a0 + retn * (i + 0.5) * dv
                x, y, z = cx + rr * math.cos(v), cy + rr * math.sin(v), (i + 1) * r
                items.append(sb.extrude(sb.profile(sb.circle(center=(P(x), P(y)), radius=P(0.01))), magnitude=P(0.9), position=(0.0, 0.0, P(z))))
                hl.append(np.array([x, y, z + 0.9]))
            for q0, q1 in zip(hl, hl[1:]):
                d_ = q1 - q0
                L_ = float(np.linalg.norm(d_))
                if L_ < 1e-6:
                    continue
                u_ = d_ / L_
                ref = np.cross(u_, [0.0, 0.0, 1.0])
                if np.linalg.norm(ref) < 1e-6:
                    ref = np.array([1.0, 0.0, 0.0])
                ref = ref / np.linalg.norm(ref)
                items.append(sb.extrude(sb.profile(sb.circle(radius=P(0.022))), magnitude=P(L_ + 0.01),
                                        position=(P(q0[0]), P(q0[1]), P(q0[2])), position_z_axis=tuple(float(c) for c in u_), position_x_axis=tuple(float(c) for c in ref)))
            el = API("root.create_entity", self.f, ifc_class="IfcStair", name="Spiraltrapp")
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "SPIRAL_STAIR"
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
            self._plasser_si(el, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, kote], [0, 0, 0, 1]], float))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, *{"tre": ("Tre trapp", "wood", (0.80, 0.66, 0.46)), "betong": ("Betong trapp", "concrete", (0.72, 0.72, 0.72))}.get(materiale, ("Stål trapp", "steel", (0.45, 0.47, 0.5))))
            self._pset(el, "Pset_StairCommon", {"NumberOfRiser": n, "NumberOfTreads": n - 1, "RiserHeight": P(r), "TreadLength": P(g)})
            self._pset(el, "ViddeArch_Spiraltrapp", {"Senter": f"{cx},{cy}", "Radius": R, "Hoyde": H, "Trinn": n, "Dreiing": math.degrees(tot),
                                                     "Start": float(start_vinkel), "MotKlokka": bool(mot_klokka), "Soyle": rs})
            return {"id": el.GlobalId, "trinn": n, "opptrinn": r, "inntrinn": g, "formel": 2 * r + g, "dreiing": math.degrees(tot)}, {el.GlobalId}
        return self.kjor(fn)

    def _spiraltrapp_plan(self, el, kote, zc):
        """Planen: trinnlinjer ut fra søylen, ytre sirkel, ganglinje med pil og bruddlinje ved kuttet."""
        d = uel.get_pset(el, "ViddeArch_Spiraltrapp") or {}
        if not d:
            return []
        cx, cy = [float(v) for v in d["Senter"].split(",")]
        R, n, H, rs = float(d["Radius"]), int(d["Trinn"]), float(d["Hoyde"]), float(d.get("Soyle") or 0.1)
        tot = math.radians(float(d["Dreiing"]))
        a0 = math.radians(float(d.get("Start") or 0))
        retn = 1.0 if d.get("MotKlokka", True) else -1.0
        dv = tot / n
        r = H / n
        kh = zc - kote
        prim = []
        gid = el.GlobalId
        sist = min(n - 1, max(1, int(kh / r)))
        for i in range(n):
            v = a0 + retn * i * dv
            st = i > sist
            prim.append({"t": "linje", "a": (cx + rs * math.cos(v), cy + rs * math.sin(v)), "b": (cx + R * math.cos(v), cy + R * math.sin(v)), "lag": "projeksjon", "el": gid, **({"stiplet": True} if st else {})})
        k = 72
        for j in range(k):
            v0, v1 = 2 * math.pi * j / k, 2 * math.pi * (j + 1) / k
            prim.append({"t": "linje", "a": (cx + R * math.cos(v0), cy + R * math.sin(v0)), "b": (cx + R * math.cos(v1), cy + R * math.sin(v1)), "lag": "projeksjon", "el": gid})
        prim.append({"t": "sirkel", "p": (cx, cy), "r": rs, "lag": "kutt", "el": gid})
        # ganglinje med pil opp
        rg = (rs + R) * 0.62
        m = 24
        for j in range(m):
            v0 = a0 + retn * tot * j / m
            v1 = a0 + retn * tot * (j + 1) / m
            if v1 - a0 > 2 * math.pi * retn and retn > 0 or (retn < 0 and v1 - a0 < -2 * math.pi):
                break
            prim.append({"t": "linje", "a": (cx + rg * math.cos(v0), cy + rg * math.sin(v0)), "b": (cx + rg * math.cos(v1), cy + rg * math.sin(v1)), "lag": "projeksjon", "el": gid})
        vb = a0 + retn * min(tot, 2 * math.pi - 0.2)
        spiss = np.array([cx + rg * math.cos(vb), cy + rg * math.sin(vb)])
        t_ = np.array([-math.sin(vb), math.cos(vb)]) * retn
        nr = np.array([math.cos(vb), math.sin(vb)])
        prim.append({"t": "flate", "ytre": [tuple(spiss), tuple(spiss - t_ * 0.18 + nr * 0.06), tuple(spiss - t_ * 0.18 - nr * 0.06), tuple(spiss)], "hull": [], "fyll": "#111111", "lag": "projeksjon", "el": gid})
        prim.append({"t": "tekst", "p": (cx, cy - R - 0.35), "tekst": f"{n} opptrinn {round(r * 1000)}", "h": 2.0, "lag": "tekst", "el": gid})
        return prim
