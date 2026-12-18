"""Fall mot sluk i våtrom (norsk praksis): klikk i rommet og på sluket, så lages et fallgulv (IfcCovering FLOORING) med
toppflate som faller mot sluket, og et sluk (IfcWasteTerminal FLOORTRAP). Fallet er minst 1:50 i dusjsonen og minst 1:100
ellers i rommet – verdier etter vanlige våtromsregler (Byggforsk/TEK17-veiledning), ikke tekst fra standardene.

Høyden i hvert punkt regnes langs linjen fra sluket ut til punktet: strekningen inne i dusjsonen stiger med dusjfallet,
resten med romfallet. Da har vannet alltid minst det valgte fallet ned mot sluket."""
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_Fall"
MIN_DUSJ, MIN_ROM = 1 / 50, 1 / 100


class Fall:
    def _fall_hoyde(self, sluk, p, dusj, f_dusj, f_rom):
        from shapely.geometry import LineString
        L = math.dist(sluk, p)
        if dusj is None or L < 1e-9:
            return L * f_rom
        inne = LineString([sluk, p]).intersection(dusj).length
        return inne * f_dusj + (L - inne) * f_rom

    def _fall_mesh(self, omriss, sluk, z0, tykk_sluk, dusj, f_dusj, f_rom, steg=0.1):
        from shapely.geometry import Polygon, Point
        poly = Polygon(omriss)
        if not poly.is_valid or poly.area < 0.2:
            raise ValueError("Rommet har et ugyldig omriss")
        if not poly.buffer(1e-6).contains(Point(sluk)):
            raise ValueError("Sluket må ligge inne i rommet")
        ring = list(poly.exterior.coords)[:-1]
        if not poly.exterior.is_ccw:
            ring = ring[::-1]
        # punkter langs omrisset (hvert 100 mm), med hjørnene
        rand = []
        for a, b in zip(ring, ring[1:] + ring[:1]):
            n = max(1, int(math.ceil(math.dist(a, b) / steg)))
            for i in range(n):
                t = i / n
                rand.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        S = np.array(sluk[:2], float)
        R = 12  # punkter langs hver stråle fra sluket
        ztop = z0 + tykk_sluk
        V = [[S[0], S[1], ztop]]
        for q in rand:
            for k in range(1, R + 1):
                p = S + (np.array(q) - S) * (k / R)
                V.append([float(p[0]), float(p[1]), ztop + self._fall_hoyde(tuple(S), tuple(p), dusj, f_dusj, f_rom)])
        n = len(rand)
        def ix(i, k):
            return 0 if k == 0 else 1 + (i % n) * R + (k - 1)
        F = []
        for i in range(n):
            F.append([0, ix(i, 1), ix(i + 1, 1)])
            for k in range(1, R):
                a, b, c, d = ix(i, k), ix(i, k + 1), ix(i + 1, k + 1), ix(i + 1, k)
                F += [[a, b, c], [a, c, d]]
        # bunn (flatt på dekket) og sider
        b0 = len(V)
        V.append([S[0], S[1], z0])
        for q in rand:
            V.append([q[0], q[1], z0])
        for i in range(n):
            F.append([b0, b0 + 1 + (i + 1) % n, b0 + 1 + i])
            top_a, top_b = ix(i, R), ix(i + 1, R)
            bot_a, bot_b = b0 + 1 + i, b0 + 1 + (i + 1) % n
            F += [[bot_a, bot_b, top_b], [bot_a, top_b, top_a]]
        zs = [v[2] for v in V[:b0]]
        return V, F, {"maks": max(zs) - z0, "min": tykk_sluk, "areal": poly.area}

    def fall_mot_sluk(self, punkt, sluk, etasje_id, dusj=None, fall_dusj=MIN_DUSJ, fall_rom=MIN_ROM, tykkelse_sluk=0.01, omriss=None):
        """punkt: et punkt i rommet (omrisset finnes fra veggene) eller omriss direkte. dusj: to hjørner av dusjsonen."""
        from shapely.geometry import box
        f_d, f_r = float(fall_dusj), float(fall_rom)
        if f_d < MIN_DUSJ - 1e-9:
            raise ValueError("Fallet i dusjsonen bør være minst 1:50")
        if f_r < MIN_ROM - 1e-9:
            raise ValueError("Fallet i rommet bør være minst 1:100 mot sluket")
        if f_d > 0.1 or f_r > 0.1:
            raise ValueError("Fallet er brattere enn 1:10 – det blir ubehagelig å gå på")
        pts = omriss or self.finn_rom(punkt, etasje_id)
        e, kote, _eh = self._etasje_info(etasje_id)
        dz = None
        if dusj and len(dusj) >= 2:
            (x0, y0), (x1, y1) = dusj[0][:2], dusj[1][:2]
            dz = box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        V, F, info = self._fall_mesh(pts, sluk[:2], kote, float(tykkelse_sluk), dz, f_d, f_r)

        def fn():
            el = API("root.create_entity", self.f, ifc_class="IfcCovering", name="Fallgulv mot sluk")
            el.PredefinedType = "FLOORING"
            rep = self._trimesh_rep(V, F)
            try:
                API("style.assign_item_style", self.f, item=rep.Items[0], style=self._overflatestil("Fallstøp/flis", (0.82, 0.84, 0.86)))
            except Exception:
                pass
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            self._plasser_si(el, np.eye(4))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, "Fallstøp", "concrete", (0.82, 0.84, 0.86))
            # sluket som eget IFC-element, så VVS og lister finner det
            s = API("root.create_entity", self.f, ifc_class="IfcWasteTerminal", name="Sluk")
            s.PredefinedType = "FLOORTRAP"
            sb = self._sb()
            P = self.tilp
            solid = sb.extrude(sb.profile(sb.circle(radius=P(0.1))), magnitude=P(0.12), position=(0.0, 0.0, P(-0.11)))
            API("geometry.assign_representation", self.f, product=s, representation=sb.get_representation(self.body, [solid]))
            self._plasser_si(s, self._ramme((float(sluk[0]), float(sluk[1]), kote + float(tykkelse_sluk)), (1, 0)))
            API("spatial.assign_container", self.f, relating_structure=e, products=[s])
            self._sett_materiale(s, "Rustfritt stål", "steel", (0.75, 0.77, 0.8))
            import json
            self._pset(el, PSET, {"Omriss": json.dumps([[float(x), float(y)] for x, y in pts]), "Sluk": f"{float(sluk[0])},{float(sluk[1])}",
                                  "Dusj": json.dumps([list(map(float, p[:2])) for p in dusj]) if dusj else "", "FallDusj": f_d, "FallRom": f_r,
                                  "TykkelseSluk": float(tykkelse_sluk), "Maks": float(info["maks"]), "SlukId": s.GlobalId})
            return {"id": el.GlobalId, "sluk": s.GlobalId, "maks": round(info["maks"], 4), "areal": round(info["areal"], 2)}, {el.GlobalId, s.GlobalId}
        return self.kjor(fn)

    def fall_data(self, el):
        d = uel.get_pset(el, PSET)
        if not d:
            return None
        import json
        return {"omriss": json.loads(d["Omriss"]), "sluk": [float(v) for v in d["Sluk"].split(",")], "dusj": json.loads(d["Dusj"]) if d.get("Dusj") else None,
                "fallDusj": float(d["FallDusj"]), "fallRom": float(d["FallRom"]), "tykkelseSluk": float(d.get("TykkelseSluk") or 0.01), "maks": float(d.get("Maks") or 0)}

    def endre_fall(self, gid, fall_dusj=None, fall_rom=None, tykkelse_sluk=None):
        el = self.f.by_guid(gid)
        d = self.fall_data(el)
        if d is None:
            raise ValueError("Delen er ikke et fallgulv")
        e = uel.get_container(el)

        def fn():
            slukid = (uel.get_pset(el, PSET) or {}).get("SlukId")
            ids = [gid] + ([slukid] if slukid else [])
            _r, b1 = self.slett([i for i in ids if self._finnes(i)])
            res, b2 = self.fall_mot_sluk(None, d["sluk"], e.GlobalId, d["dusj"], fall_dusj if fall_dusj is not None else d["fallDusj"],
                                         fall_rom if fall_rom is not None else d["fallRom"], tykkelse_sluk if tykkelse_sluk is not None else d["tykkelseSluk"], d["omriss"])
            return res, set(b1) | set(b2)
        return self.kjor(fn)

    def _finnes(self, gid):
        try:
            self.f.by_guid(gid)
            return True
        except RuntimeError:
            return False

    def _fall_plan(self, el, skala=100):
        """Fallpiler fra hjørnene mot sluket med fallet skrevet på, sluksymbol og kote ved sluket."""
        d = self.fall_data(el)
        if not d:
            return []
        mm = float(skala) / 1000.0
        S = np.array(d["sluk"], float)
        prim = []
        r = 3 * mm
        prim.append({"t": "sirkel", "p": tuple(S), "r": r, "lag": "projeksjon", "el": el.GlobalId})
        prim.append({"t": "linje", "a": tuple(S - [r * 0.7, r * 0.7]), "b": tuple(S + [r * 0.7, r * 0.7]), "lag": "projeksjon", "el": el.GlobalId})
        prim.append({"t": "linje", "a": tuple(S - [r * 0.7, -r * 0.7]), "b": tuple(S + [r * 0.7, -r * 0.7]), "lag": "projeksjon", "el": el.GlobalId})
        for q in d["omriss"]:
            q = np.array(q, float)
            L = float(np.linalg.norm(S - q))
            if L < 0.3:
                continue
            u = (S - q) / L
            a = q + u * min(0.15, L * 0.1)
            b = S - u * (r * 1.6)
            prim.append({"t": "linje", "a": tuple(a), "b": tuple(b), "lag": "projeksjon", "stiplet": True, "el": el.GlobalId})
            n = np.array([-u[1], u[0]])
            spiss = b
            prim.append({"t": "flate", "ytre": [tuple(spiss), tuple(spiss - u * 2.2 * mm + n * 0.8 * mm), tuple(spiss - u * 2.2 * mm - n * 0.8 * mm), tuple(spiss)], "hull": [], "fyll": "#111111", "lag": "projeksjon", "el": el.GlobalId})
            m = (a + b) / 2
            vinkel = math.degrees(math.atan2(u[1], u[0]))
            if vinkel > 90 or vinkel <= -90:
                vinkel += 180
            dusj = d["dusj"]
            fall = d["fallDusj"] if dusj and min(dusj[0][0], dusj[1][0]) <= m[0] <= max(dusj[0][0], dusj[1][0]) and min(dusj[0][1], dusj[1][1]) <= m[1] <= max(dusj[0][1], dusj[1][1]) else d["fallRom"]
            prim.append({"t": "tekst", "p": tuple(m), "tekst": f"1:{round(1 / fall)}", "h": 2.0, "lag": "tekst", "vinkel": vinkel, "dy": -0.8, "el": el.GlobalId})
        if d["dusj"]:
            (x0, y0), (x1, y1) = d["dusj"]
            for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                prim.append({"t": "linje", "a": a, "b": b, "lag": "projeksjon", "stiplet": True, "el": el.GlobalId})
        prim.append({"t": "tekst", "p": (float(S[0] + r * 1.4), float(S[1] - r * 2.2)), "tekst": f"Sluk, fall {round(d['maks'] * 1000)} mm", "h": 2.0, "lag": "tekst", "anker": "start", "el": el.GlobalId})
        return prim
