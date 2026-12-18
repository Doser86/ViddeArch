"""Målelinjer med utseende som kan velges (som i ArchiCAD): endemerke, tekst, enhet, desimaler, prefiks/suffiks,
hjelpelinjer og målekjeder. Prosjektets standard ligger på prosjektet; hvert mål kan overstyre."""
import json
import math
import numpy as np
import ifcopenshell.util.element as uel

STANDARD = {"stil": "skraastrek", "tekst": 2.5, "enhet": "mm", "desimaler": 0, "prefiks": "", "suffiks": "",
            "hjelpelinje": "kort", "hjelpeavstand": 2.0, "total": False}
STILER = ("skraastrek", "pil", "prikk", "sirkel")
ENHETER = {"mm": 1000.0, "cm": 100.0, "m": 1.0, "ftin": None, "in": 1 / 0.0254, "ft": 1 / 0.3048}


class Maalstil:
    def maalstil_standard(self):
        d = uel.get_pset(self.f.by_type("IfcProject")[0], "ViddeArch_Maalstil") or {} if self.f is not None else {}
        try:
            return {**STANDARD, **json.loads(d.get("Stil") or "{}")}
        except (ValueError, TypeError):
            return dict(STANDARD)

    def _rens_stil(self, s):
        ut = {}
        for k, v in (s or {}).items():
            if k not in STANDARD or v is None:
                continue
            if k == "stil" and v not in STILER:
                raise ValueError("Ukjent endemerke for målet")
            if k == "enhet" and v not in ENHETER:
                raise ValueError("Ukjent enhet – bruk mm, cm, m, fot og tommer, tommer eller fot")
            if k == "hjelpelinje" and v not in ("hel", "kort", "ingen"):
                raise ValueError("Ukjent valg for hjelpelinjer")
            if k in ("tekst", "hjelpeavstand"):
                v = float(v)
                if not (0.5 <= v <= 20) and k == "tekst":
                    raise ValueError("Teksthøyden må være mellom 0,5 og 20 mm")
            if k == "desimaler":
                v = int(v)
                if not 0 <= v <= 3:
                    raise ValueError("Desimaler må være mellom 0 og 3")
            if k == "total":
                v = bool(v)
            ut[k] = v
        return ut

    def sett_maalstil_standard(self, stil):
        ny = {**self.maalstil_standard(), **self._rens_stil(stil)}

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Maalstil", {"Stil": json.dumps(ny)})
            return {"maalstil": ny}, set()
        return self.kjor(fn)[0]

    # ---------- målstil per målestokk (som ArchiCAD med egne pennsett/favoritter for detalj og plan) ----------
    def maalstiler_skala(self):
        d = uel.get_pset(self.f.by_type("IfcProject")[0], "ViddeArch_Maalstil") or {} if self.f is not None else {}
        try:
            r = json.loads(d.get("PerSkala") or "{}")
            return {str(int(float(k))): v for k, v in r.items() if isinstance(v, dict)}
        except (ValueError, TypeError):
            return {}

    def sett_maalstil_skala(self, skala, stil=None):
        """Egen målstil for tegninger i målestokk 1:skala og mer detaljert (til neste grense). stil=None fjerner den."""
        k = str(int(float(skala)))
        if not 1 <= int(k) <= 5000:
            raise ValueError("Målestokken må være mellom 1:1 og 1:5000")
        alle = self.maalstiler_skala()
        if stil is None:
            alle.pop(k, None)
        else:
            alle[k] = {**alle.get(k, {}), **self._rens_stil(stil)}

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Maalstil", {"PerSkala": json.dumps(alle)})
            return {"perSkala": alle}, set()
        return self.kjor(fn)[0]

    def _skalastil(self, skala):
        if skala is None:
            return {}
        alle = self.maalstiler_skala()
        # minste grense som er like stor eller større enn målestokken: 1:20-stilen gjelder 1:1–1:20, 1:50-stilen 1:21–1:50 …
        kand = sorted(int(k) for k in alle if int(k) >= float(skala) - 1e-9)
        return alle[str(kand[0])] if kand else {}

    def maalstil_for(self, d, skala=None):
        try:
            egen = json.loads(d.get("Maalstil") or "{}")
        except (ValueError, TypeError):
            egen = {}
        if skala is None:
            skala = getattr(self, "_skala_naa", None)
        return {**self.maalstil_standard(), **self._skalastil(skala), **egen}

    def endre_maal(self, gid, stil=None, plass=None, tekstplass=None):
        """Endrer et mål: utseende (stil), plasseringen av linjen (plass = punkt linjen skal gå gjennom) og
        tekstens forskyvning langs linjen (meter fra midten)."""
        try:
            el = self.f.by_guid(gid)
        except RuntimeError:
            raise ValueError("Målet finnes ikke lenger") from None
        d = uel.get_pset(el, "ViddeArch_Annotasjon") or {}
        if d.get("Art") != "maal":
            raise ValueError("Dette er ikke et mål")
        egen = {}
        try:
            egen = json.loads(d.get("Maalstil") or "{}")
        except (ValueError, TypeError):
            pass
        egen.update(self._rens_stil(stil))

        def fn():
            pset, pts = self._anno_punkter(el)
            if plass is not None:
                # start fra punktene slik modellen står nå (assosiative mål kan ha fulgt en vegg)
                try:
                    pts = self.maal_punkter_naa(d, list(pts))
                except Exception:
                    pass
                pts = list(pts[:-1]) + [(float(plass[0]), float(plass[1]))]
                self._sett_anno_punkter(el, pset, pts)
            ekstra = {"Maalstil": json.dumps(egen)}
            if tekstplass is not None:
                ekstra["Tekstplass"] = float(tekstplass)
            self._pset(el, "ViddeArch_Annotasjon", ekstra)
            return {"id": gid}, set()
        return self.kjor(fn)[0]

    def _maaltall(self, L, s):
        if s.get("enhet") == "ftin":
            from enheter import fot_tommer
            return f"{s.get('prefiks', '')}{fot_tommer(L)}{s.get('suffiks', '')}".strip()
        v = L * (ENHETER.get(s.get("enhet", "mm")) or 1000.0)
        n = int(s.get("desimaler", 0))
        tall = f"{v:.{n}f}".replace(".", ",")
        return f"{s.get('prefiks', '')}{tall}{s.get('suffiks', '')}".strip()

    def _endemerke(self, p, u, n, s, mm):
        """Endemerket der målelinjen møter hjelpelinjen (u = linjens retning mot målet, mm = 1 mm på papiret i meter)."""
        stil = s.get("stil", "skraastrek")
        if stil == "skraastrek":
            d = (u + n) / math.sqrt(2) * 1.4 * mm
            return [{"t": "linje", "a": tuple(p - d), "b": tuple(p + d), "lag": "maal", "tykk": True}]
        if stil == "pil":
            b1 = p - u * 2.5 * mm + n * 0.7 * mm
            b2 = p - u * 2.5 * mm - n * 0.7 * mm
            return [{"t": "flate", "ytre": [tuple(p), tuple(b1), tuple(b2), tuple(p)], "hull": [], "fyll": "#111111", "lag": "maal"}]
        r = 0.6 * mm
        ring = [tuple(p + r * np.array([math.cos(t), math.sin(t)])) for t in np.linspace(0, 2 * math.pi, 13)]
        if stil == "prikk":
            return [{"t": "flate", "ytre": ring, "hull": [], "fyll": "#111111", "lag": "maal"}]
        return [{"t": "linje", "a": ring[i], "b": ring[i + 1], "lag": "maal"} for i in range(len(ring) - 1)]

    def _maalkjede(self, punkter, plass, d=None, skala=100):
        """Mål eller målekjede: punktene måles langs linjen fra første til siste, og kjeden legges gjennom plass."""
        s = self.maalstil_for(d or {}, skala)
        mm = float(skala) / 1000.0
        P = [np.array(p[:2], float) for p in punkter]
        a, b = P[0], P[-1]
        L = float(np.linalg.norm(b - a))
        if L < 1e-6:
            return []
        u = (b - a) / L
        ret = (d or {}).get("Retning")
        if ret:
            # fast retning (automatiske mål): kjeden ligger parallelt med fasaden selv om første og siste punkt ikke gjør det
            try:
                r_ = np.array([float(x) for x in str(ret).split(",")[:2]])
                if np.linalg.norm(r_) > 1e-6:
                    u = r_ / np.linalg.norm(r_)
                    if float((b - a) @ u) < 0:
                        u = -u
            except ValueError:
                pass
        n = np.array([-u[1], u[0]])
        off = float((np.array(plass[:2], float) - a) @ n)
        sg = 1.0 if off >= 0 else -1.0
        t = sorted({round(float((q - a) @ u), 6) for q in P})
        prim = []
        linje0 = a + n * off
        prim.append({"t": "linje", "a": tuple(linje0 + u * t[0]), "b": tuple(linje0 + u * t[-1]), "lag": "maal"})
        hj, gap = s.get("hjelpelinje", "kort"), float(s.get("hjelpeavstand", 2.0)) * mm
        for q in P:
            tq = float((q - a) @ u)
            fot = q
            topp = linje0 + u * tq
            if hj != "ingen":
                dist = float((topp - fot) @ n) * sg
                start = fot + n * sg * min(gap, max(0.0, dist - 1e-4)) if hj == "hel" else topp - n * sg * min(dist, 4 * mm)
                if hj == "hel":
                    start = fot + n * sg * min(gap, max(0.0, dist))
                prim.append({"t": "linje", "a": tuple(start), "b": tuple(topp + n * sg * 1.5 * mm), "lag": "maal"})
        for i in range(len(t)):
            p_ = linje0 + u * t[i]
            if i > 0:
                prim += self._endemerke(p_, u, n, s, mm)
            if i < len(t) - 1:
                prim += self._endemerke(p_, -u, n, s, mm)
        vinkel = math.degrees(math.atan2(u[1], u[0]))
        if vinkel > 90 or vinkel <= -90:
            vinkel += 180
        flytt = float((d or {}).get("Tekstplass") or 0)
        h = float(s.get("tekst", 2.5))
        for i in range(len(t) - 1):
            seg = t[i + 1] - t[i]
            if seg < 1e-6:
                continue
            m = linje0 + u * ((t[i] + t[i + 1]) / 2 + (flytt if len(t) == 2 else 0))
            prim.append({"t": "tekst", "p": tuple(m), "tekst": self._maaltall(seg, s), "h": h, "lag": "maal", "vinkel": vinkel, "dy": -1.2})
        if s.get("total") and len(t) > 2:
            l2 = linje0 + n * sg * 7 * mm
            prim.append({"t": "linje", "a": tuple(l2 + u * t[0]), "b": tuple(l2 + u * t[-1]), "lag": "maal"})
            for x in (t[0], t[-1]):
                prim.append({"t": "linje", "a": tuple(linje0 + u * x), "b": tuple(l2 + u * x + n * sg * 1.5 * mm), "lag": "maal"})
            prim += self._endemerke(l2 + u * t[-1], u, n, s, mm) + self._endemerke(l2 + u * t[0], -u, n, s, mm)
            prim.append({"t": "tekst", "p": tuple(l2 + u * (t[0] + t[-1]) / 2), "tekst": self._maaltall(t[-1] - t[0], s), "h": h, "lag": "maal", "vinkel": vinkel, "dy": -1.2})
        return prim


class AssosiativeMaal:
    """Mål som følger modellen (som assosiative mål i ArchiCAD): hvert målepunkt som ligger på et hjørne av en vegg
    eller på en søyle, dør eller vindu, huskes som et punkt på den delen. Flyttes, roteres eller strekkes delen, følger
    målet med. Punkter som ikke treffer noe, blir liggende der de ble satt."""

    def _veggprofil_verden(self, w):
        import ifcopenshell.util.placement as upl
        c = self._veggprofil(w) if hasattr(self, "_veggprofil") else None
        if c is None:
            return None
        m = upl.get_local_placement(w.ObjectPlacement)
        return [tuple(float(x) for x in (m @ np.array([p[0], p[1], 0.0, 1.0]))[:2] * self.skala) for p in self._profilpunkter(c)]

    def _finn_tilknytning(self, p, etasje=None, tol=0.006):
        import ifcopenshell.util.placement as upl
        q = np.array(p[:2], float)
        beste = None
        for w in self.f.by_type("IfcWall"):
            try:
                pts = self._veggprofil_verden(w)
            except Exception:
                pts = None
            for i, v in enumerate(pts or []):
                dd = float(np.linalg.norm(q - np.array(v)))
                if dd <= tol and (beste is None or dd < beste[0]):
                    beste = (dd, {"el": w.GlobalId, "hj": i})
        if beste:
            return beste[1]
        for klasse in ("IfcColumn", "IfcDoor", "IfcWindow", "IfcBeam", "IfcSlab"):
            for el in self.f.by_type(klasse):
                if not getattr(el, "ObjectPlacement", None):
                    continue
                try:
                    import ifcopenshell.geom
                    st = getattr(self, "_assoc_st", None)
                    if st is None:
                        st = ifcopenshell.geom.settings()
                        st.set("use-world-coords", True)
                        self._assoc_st = st
                    vs = np.asarray(ifcopenshell.geom.create_shape(st, el).geometry.verts, float).reshape(-1, 3)[:, :2]
                except Exception:
                    continue
                if len(vs) == 0:
                    continue
                dd = np.linalg.norm(vs - q, axis=1)
                if float(dd.min()) <= tol:
                    m = upl.get_local_placement(el.ObjectPlacement)
                    lok = np.linalg.inv(m) @ np.array([q[0] / self.skala, q[1] / self.skala, m[2][3], 1.0])
                    return {"el": el.GlobalId, "lok": [float(lok[0]), float(lok[1])]}
        return None

    def knytt_maal(self, a):
        """Lagrer hvilke deler målepunktene ligger på (kalles når et mål lages eller punktene endres)."""
        import json
        d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
        if d.get("Art") != "maal":
            return
        pts = [tuple(map(float, p.split(","))) for p in (d.get("Punkter") or "").split(";") if p]
        tilk = [self._finn_tilknytning(p) for p in pts[:-1]]
        self._pset(a, "ViddeArch_Annotasjon", {"Tilknytning": json.dumps(tilk) if any(tilk) else ""})

    def maal_punkter_naa(self, d, pts):
        """Målepunktene slik modellen står nå (punkter knyttet til deler følger delene)."""
        import json
        import ifcopenshell.util.placement as upl
        raw = d.get("Tilknytning") or ""
        if not raw:
            return pts
        try:
            tilk = json.loads(raw)
        except (ValueError, TypeError):
            return pts
        ut = list(pts)
        flytt = None
        for i, t in enumerate(tilk[: len(pts) - 1]):
            if not t:
                continue
            try:
                el = self.f.by_guid(t["el"])
            except RuntimeError:
                continue
            ny = None
            if "hj" in t:
                vv = self._veggprofil_verden(el)
                if vv and t["hj"] < len(vv):
                    ny = vv[t["hj"]]
            elif "lok" in t:
                m = upl.get_local_placement(el.ObjectPlacement)
                w = m @ np.array([t["lok"][0], t["lok"][1], m[2][3], 1.0])
                ny = (float(w[0] * self.skala), float(w[1] * self.skala))
            if ny is not None:
                if flytt is None:
                    flytt = (ny[0] - pts[i][0], ny[1] - pts[i][1])
                ut[i] = (float(ny[0]), float(ny[1]))
        # målelinjen følger med når delene flyttes (samme forskyvning som første tilknyttede punkt)
        if flytt is not None:
            ut[-1] = (pts[-1][0] + flytt[0], pts[-1][1] + flytt[1])
        return [(float(p[0]), float(p[1])) for p in ut]
