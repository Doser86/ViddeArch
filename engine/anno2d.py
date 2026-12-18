# ViddeArch – 2D-elementer (tekst, linjer, mål, koter, skyer, situasjonselementer) kan flyttes, roteres, speiles,
# kopieres og endres som alle andre deler. Punktene ligger i elementets egenskapssett, så de transformeres der.
import json
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run


class Anno2D:
    def _anno_punkter(self, el):
        if not el.is_a("IfcAnnotation"):
            return None
        d = uel.get_pset(el, "ViddeArch_Annotasjon") or {}
        if d.get("Punkter"):
            try:
                return "ViddeArch_Annotasjon", [tuple(map(float, q.split(","))) for q in d["Punkter"].split(";") if q]
            except ValueError:
                return None
        d = uel.get_pset(el, "ViddeArch_Situasjon") or {}
        if d.get("Punkter"):
            try:
                return "ViddeArch_Situasjon", [tuple(map(float, q)) for q in json.loads(d["Punkter"])]
            except (ValueError, TypeError):
                return None
        return None

    def _sett_anno_punkter(self, el, pset, pts):
        if pset == "ViddeArch_Annotasjon":
            verdi = ";".join(f"{x:.4f},{y:.4f}" for x, y in pts)
        else:
            verdi = json.dumps([[round(float(x), 4), round(float(y), 4)] for x, y in pts])
        self._pset(el, pset, {"Punkter": verdi})

    def _transformer_anno(self, el, f):
        """Flytter/roterer/speiler punktene i et 2D-element. Returnerer True når elementet var et 2D-element."""
        a = self._anno_punkter(el)
        if a is None:
            return False
        pset, pts = a
        self._sett_anno_punkter(el, pset, [tuple(map(float, f(p)))[:2] for p in pts])
        return True

    def endre_annotasjon(self, gid, tekst=None, punkter=None):
        def fn():
            try:
                el = self.f.by_guid(gid)
            except RuntimeError:
                raise ValueError("Delen finnes ikke lenger")
            a = self._anno_punkter(el)
            if a is None:
                raise ValueError("Dette er ikke et 2D-element som kan endres her")
            if punkter is not None:
                er_maal = a[0] == "ViddeArch_Annotasjon" and ((uel.get_pset(el, "ViddeArch_Annotasjon") or {}).get("Art") == "maal")
                if len(punkter) != len(a[1]) and not (er_maal and len(punkter) >= 3):
                    raise ValueError("Antall punkter kan ikke endres her")
                self._sett_anno_punkter(el, a[0], [(float(p[0]), float(p[1])) for p in punkter])
                try:
                    self.knytt_maal(el)  # nye målepunkter: knyttes på nytt til det de treffer
                except Exception:
                    pass
            if tekst is not None:
                if a[0] == "ViddeArch_Situasjon":
                    el.Name = str(tekst)
                else:
                    self._pset(el, "ViddeArch_Annotasjon", {"Tekst": str(tekst)})
            return {"id": gid}, set()
        return self.kjor(fn)[0]


class Visningsrekkefolge:
    def visningsrekkefolge(self, ids, hvor="overst"):
        """Legg 2D-elementer øverst/nederst eller ett steg opp/ned (som ArchiCADs Display Order). Gjelder skravurer,
        linjer, tekst og andre 2D-elementer i samme etasje eller på samme arbeidsark."""
        if hvor not in ("overst", "nederst", "opp", "ned"):
            raise ValueError("Ukjent rekkefølge")
        alle = list(self.f.by_type("IfcAnnotation"))
        verdi = {a.GlobalId: float((uel.get_pset(a, "ViddeArch_Annotasjon") or {}).get("Rekkefolge") or 0) for a in alle}
        valgte = [self.f.by_guid(g) for g in ids if g in verdi]
        if not valgte:
            raise ValueError("Velg en eller flere 2D-elementer (linjer, skravurer, tekst)")
        hoy, lav = max(verdi.values() or [0]), min(verdi.values() or [0])

        def fn():
            for el in valgte:
                v = verdi[el.GlobalId]
                ny = {"overst": hoy + 1, "nederst": lav - 1, "opp": v + 1, "ned": v - 1}[hvor]
                self._pset(el, "ViddeArch_Annotasjon", {"Rekkefolge": float(ny)})
            return {"antall": len(valgte)}, {el.GlobalId for el in valgte}
        return self.kjor(fn)


class Trim:
    def _kuttere_2d(self, etasje, unntatt):
        """Linjer som trim kan kutte mot: andre 2D-linjer, skyer og skravurer i etasjen, og veggenes flater."""
        from shapely.geometry import LineString, Polygon
        ut = []
        ark = self._ark_av(unntatt) if unntatt is not None else None
        kilde = self._ark_elementer(ark) if ark is not None else uel.get_decomposition(etasje)
        for a in kilde:
            if a == unntatt or (ark is None and a.is_a("IfcAnnotation") and self._ark_av(a) is not None):
                continue
            if a.is_a("IfcAnnotation"):
                d = uel.get_pset(a, "ViddeArch_Annotasjon") or {}
                info = self._anno_punkter(a)
                if not info or len(info[1]) < 2 or d.get("Art") not in ("linje", "sky", "skravur", "spline", "sonegrense"):
                    continue
                pts = info[1]
                if d.get("Art") == "spline" and hasattr(self, "spline_punkter"):
                    pts = self.spline_punkter(pts)
                lukket = d.get("Art") in ("sky", "skravur")
                ut.append(LineString(list(pts) + ([pts[0]] if lukket else [])))
            elif a.is_a("IfcWall"):
                try:
                    ak = self._vegg_akse(a)
                except Exception:
                    continue
                if not ak or uel.get_pset(a, "ViddeArch_Bue"):
                    continue
                import numpy as np
                p, q = np.array(ak[0][:2], float), np.array(ak[1][:2], float)
                L = float(np.linalg.norm(q - p))
                if L < 1e-6:
                    continue
                u = (q - p) / L
                n = np.array([-u[1], u[0]])
                T = float(ak[3] or 0.2)
                off = 0.0
                m = uel.get_material(a, should_skip_usage=False)
                if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
                    off = self.tilm(m.OffsetFromReferenceLine or 0)
                a0, a1 = n * off, n * (off + T)
                ut.append(Polygon([tuple(p + a0), tuple(q + a0), tuple(q + a1), tuple(p + a1)]).exterior)
        return ut

    def trim_flate(self, el, punkt):
        """Trim av flate: delen av dekket, rommet, himlingen eller skravuren der brukeren klikket, skjæres bort langs
        kryssende 2D-linjer og veggflater (som Trim i ArchiCAD)."""
        from shapely.geometry import Polygon, Point
        from shapely.ops import split, unary_union
        d = uel.get_pset(el, "ViddeArch_Annotasjon") or {}
        if el.is_a("IfcAnnotation"):
            if d.get("Art") not in ("skravur",):
                raise ValueError("Trim virker på 2D-linjer og på flater (dekke, rom, himling, skravur)")
            pts = self._anno_punkter(el)[1]
            etasje = uel.get_container(el)
        else:
            pts = self.omriss_av(el)
            if not pts:
                raise ValueError("Denne delen kan ikke trimmes")
            etasje = uel.get_container(el)
        poly = Polygon(pts)
        if not poly.is_valid or poly.area < 1e-6:
            raise ValueError("Flaten har et ugyldig omriss")
        kuttere = self._kuttere_2d(etasje, el)
        if not kuttere:
            raise ValueError("Det er ingen linjer eller vegger å trimme mot")
        biter = [g for g in split(poly, unary_union(kuttere)).geoms if g.geom_type == "Polygon" and g.area > 1e-6]
        if len(biter) < 2:
            raise ValueError("Ingen linje eller vegg deler flaten her – tegn en linje over flaten først")
        P = Point(float(punkt[0]), float(punkt[1]))
        bort = min(biter, key=lambda g: g.distance(P))
        rest = unary_union([g for g in biter if g is not bort])
        if rest.geom_type != "Polygon":
            raise ValueError("Flaten ville blitt delt i flere biter – trim en bit om gangen fra kanten")
        rest = rest.simplify(1e-6)
        ny = [list(map(float, q)) for q in list(rest.exterior.coords)[:-1]]
        if el.is_a("IfcAnnotation"):
            def fn():
                self._sett_anno_punkter(el, "ViddeArch_Annotasjon", [(x, y) for x, y in ny])
                return {"id": el.GlobalId, "areal": rest.area}, {el.GlobalId}
            return self.kjor(fn)
        res = self.endre_omriss(el.GlobalId, ny)
        return ({**res[0], "areal": rest.area}, res[1])

    def trim_linje(self, gid, punkt):
        """Trim (som i ArchiCAD): fjerner den delen av 2D-linjen som ligger mellom de nærmeste kryssende
        linjene eller veggflatene på hver side av punktet der brukeren klikket."""
        from shapely.geometry import LineString, Point
        from shapely.ops import substring
        try:
            el = self.f.by_guid(gid) if gid else None
        except RuntimeError:
            el = None
        d = uel.get_pset(el, "ViddeArch_Annotasjon") if el is not None else None
        if el is not None and (not d or d.get("Art") != "linje"):
            return self.trim_flate(el, punkt)
        if not d or d.get("Art") != "linje":
            raise ValueError("Trim virker på 2D-linjer. Klikk på den delen av linjen som skal bort.")
        pset, pts = self._anno_punkter(el)
        linje = LineString(pts)
        if linje.length < 1e-6:
            raise ValueError("Linjen er for kort til å trimmes")
        etasje = uel.get_container(el)
        kutt = set()
        for k in self._kuttere_2d(etasje, el):
            x = linje.intersection(k)
            for g in getattr(x, "geoms", [x]):
                if g.is_empty:
                    continue
                for c in (g.coords if g.geom_type in ("Point", "LineString") else []):
                    s = linje.project(Point(c))
                    if 1e-4 < s < linje.length - 1e-4:
                        kutt.add(round(s, 6))
        # knekkpunkter i selve linjen der den krysser seg selv teller ikke; bare kryssinger med andre linjer
        s0 = linje.project(Point(float(punkt[0]), float(punkt[1])))
        foer = [s for s in kutt if s < s0]
        etter = [s for s in kutt if s > s0]
        a = max(foer) if foer else 0.0
        b = min(etter) if etter else linje.length
        if a == 0.0 and b == linje.length:
            raise ValueError("Linjen krysser ingen andre linjer eller vegger her – slett den i stedet hvis hele skal bort")

        def fn():
            deler = []
            if a > 1e-4:
                deler.append(list(substring(linje, 0, a).coords))
            if b < linje.length - 1e-4:
                deler.append(list(substring(linje, b, linje.length).coords))
            berort = set()
            ny_id = None
            self._sett_anno_punkter(el, pset, [(float(x), float(y)) for x, y in deler[0][:]])
            berort.add(el.GlobalId)
            if len(deler) > 1:
                n = API("root.copy_class", self.f, product=el)
                self._sett_anno_punkter(n, pset, [(float(x), float(y)) for x, y in deler[1]])
                ny_id = n.GlobalId
                berort.add(ny_id)
            return {"id": el.GlobalId, "ny": ny_id, "deler": len(deler)}, berort
        return self.kjor(fn)


class ForlengLinje:
    def forleng_linje(self, gid, punkt, mal_id, mal_punkt=None):
        """Forlenger (eller kutter) enden av en 2D-linje nærmest punktet til den treffer målet: en annen 2D-linje eller
        en vegg (veggflaten nærmest). Som Forleng i ArchiCAD."""
        el = self.f.by_guid(gid)
        a = self._anno_punkter(el)
        if not a or len(a[1]) < 2:
            raise ValueError("Klikk på en 2D-linje først")
        pset, pts = a
        pts = [np.array(p[:2], float) for p in pts]
        P = np.array(punkt[:2], float)
        start = np.linalg.norm(pts[0] - P) <= np.linalg.norm(pts[-1] - P)
        e0, e1 = (pts[1], pts[0]) if start else (pts[-2], pts[-1])
        d = e1 - e0
        if np.linalg.norm(d) < 1e-9:
            raise ValueError("Linjen er for kort")
        d = d / np.linalg.norm(d)
        # målsegmentene
        seg = []
        m = self.f.by_guid(mal_id)
        ma = self._anno_punkter(m)
        if ma:
            q = [np.array(p[:2], float) for p in ma[1]]
            seg = list(zip(q, q[1:]))
        elif m.is_a("IfcWall"):
            om = self._veggprofil_verden(m) if hasattr(self, "_veggprofil_verden") else None
            if om:
                q = [np.array(p, float) for p in om] + [np.array(om[0], float)]
                seg = list(zip(q, q[1:]))
        if not seg:
            raise ValueError("Klikk på en 2D-linje eller en vegg som linjen skal forlenges til")
        MP = np.array((mal_punkt or punkt)[:2], float)
        beste = None
        for p0, p1 in seg:
            v = p1 - p0
            den = d[0] * v[1] - d[1] * v[0]
            if abs(den) < 1e-12:
                continue
            w = p0 - e1
            t = (w[0] * v[1] - w[1] * v[0]) / den  # langs linjen fra enden
            s = (w[0] * d[1] - w[1] * d[0]) / den  # langs målsegmentet (uendelig forlenget)
            X = e1 + d * t
            # målsegmentet nærmest der man klikket, ellers nærmeste kryss
            avst = float(np.linalg.norm((p0 + v * min(max(s, 0), 1)) - MP)) if ma or True else 0.0
            if t < -float(np.linalg.norm(e1 - e0)) + 1e-6:
                continue
            k = (avst, abs(t))
            if beste is None or k < beste[0]:
                beste = (k, X)
        if beste is None:
            raise ValueError("Linjen treffer ikke målet – de er parallelle")
        X = beste[1]

        def fn():
            ny = [list(map(float, p)) for p in pts]
            if start:
                ny[0] = [float(X[0]), float(X[1])]
            else:
                ny[-1] = [float(X[0]), float(X[1])]
            self._sett_anno_punkter(el, pset, ny)
            return {"id": gid}, {gid}
        return self.kjor(fn)
