# ViddeArch – landskap (LARK): kantstein, støttemurer og gjerder som følger terrenget langs en linje, masseberegning
# (skjæring og fylling mellom planerte flater og terrenget) og beplantnings- og flateliste for landskapsarkitekten.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_Landskap"

# kantstein: (navn, bredde, høyde, synlig høyde over terrenget, farge) – mål i m
KANTSTEIN = {
    "granitt": ("Kantstein granitt", 0.12, 0.30, 0.10, (0.62, 0.62, 0.64)),
    "granitt_skraa": ("Kantstein granitt, skrå (nedsenket)", 0.12, 0.25, 0.02, (0.62, 0.62, 0.64)),
    "betong": ("Kantstein betong", 0.10, 0.25, 0.10, (0.72, 0.72, 0.70)),
    "staal": ("Kantlist stål", 0.005, 0.15, 0.01, (0.35, 0.30, 0.26)),
    "tre": ("Kantlist tre", 0.045, 0.145, 0.03, (0.55, 0.42, 0.28)),
}
# støttemur: (navn, materialnavn, kategori, farge)
MURER = {
    "betong": ("Støttemur betong", "Betong", "concrete", (0.72, 0.72, 0.72)),
    "naturstein": ("Støttemur naturstein", "Naturstein", "stone", (0.55, 0.52, 0.48)),
    "blokk": ("Støttemur betongblokk", "Betongblokk", "concrete", (0.66, 0.64, 0.60)),
    "gabion": ("Gabionmur", "Gabion (stein i nett)", "stone", (0.58, 0.56, 0.52)),
}
# gjerder: (navn, stolpe-c/c, stolpe, fyll: "staket" | "plank" | "netting" | "spiler")
GJERDER = {
    "staket": ("Stakittgjerde", 1.8, 0.07, "staket"),
    "plank": ("Levegg / plankegjerde", 1.8, 0.098, "plank"),
    "netting": ("Nettinggjerde", 2.5, 0.05, "netting"),
    "spiler": ("Spilegjerde stål", 2.0, 0.06, "spiler"),
}
FUNDAMENT_DYBDE = 0.4   # støttemuren går så langt under terrenget


def _boks_langs(a, b, za0, za1, zb0, zb1, v0, v1):
    """Skrå boks langs linjen a→b: tverrsnitt fra v0 til v1 (avstand til venstre for linjen), bunn/topp za/zb i endene."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    n = np.array([-d[1], d[0]]) / max(L, 1e-9)
    V = []
    for p, z0, z1 in ((a, za0, za1), (b, zb0, zb1)):
        for v in (v0, v1):
            q = p + n * v
            V.append([q[0], q[1], z0])
            V.append([q[0], q[1], z1])
    # hjørner: 0 a,v0,bunn 1 a,v0,topp 2 a,v1,bunn 3 a,v1,topp 4 b,v0,bunn 5 b,v0,topp 6 b,v1,bunn 7 b,v1,topp
    F = [(0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5)]
    return V, F


def _slaa_sammen(deler):
    V, F = [], []
    for v, f in deler:
        o = len(V)
        V += v
        F += [(i + o, j + o, k + o) for i, j, k in f]
    return V, F


def _del_opp(punkter, steg):
    """Punktene langs linjen med høyst steg mellom: (punkt, avstand fra start)."""
    ut = [(np.asarray(punkter[0], float), 0.0)]
    s = 0.0
    for a, b in zip(punkter, punkter[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        n = max(1, math.ceil(L / steg))
        for i in range(1, n + 1):
            ut.append((a + (b - a) * i / n, s + L * i / n))
        s += L
    return ut


class Landskap:
    def _linje(self, punkter, navn="Linjen"):
        p = [tuple(map(float, x[:2])) for x in (punkter or [])]
        p = [x for i, x in enumerate(p) if i == 0 or math.dist(x, p[i - 1]) > 1e-3]
        if len(p) < 2 or sum(math.dist(a, b) for a, b in zip(p, p[1:])) < 0.1:
            raise ValueError(f"{navn} trenger minst to punkter")
        if len(p) > 2000:
            raise ValueError(f"{navn} har for mange punkter")
        return p

    def _bakke(self, pkt, kote):
        """Terrenghøyden i punktene, eller etasjens kote der det ikke er terreng."""
        try:
            zs = self.terrenghoyder(pkt) if hasattr(self, "terrenghoyder") else [None] * len(pkt)
        except Exception:
            zs = [None] * len(pkt)
        return [float(z) if z is not None else float(kote) for z in zs]

    def _lag_landskapselement(self, klasse, navn, objtype, V, F, etasje, materiale, pset):
        def fn():
            el = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "USERDEFINED"
            el.ObjectType = objtype
            rep = self._trimesh_rep(V, F)
            API("geometry.assign_representation", self.f, product=el, representation=rep)
            self._plasser_si(el, np.eye(4))
            API("spatial.assign_container", self.f, relating_structure=etasje, products=[el])
            self._sett_materiale(el, *materiale)
            self._pset(el, PSET, pset)
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- kantstein ----------
    def kantstein(self, punkter, etasje_id, art="granitt", synlig=None):
        if art not in KANTSTEIN:
            raise ValueError("Ukjent kantstein")
        p = self._linje(punkter, "Kantsteinen")
        navn, b, h, vis, farge = KANTSTEIN[art]
        vis = float(vis if synlig is None else synlig)
        if not (0 <= vis < h):
            raise ValueError("Synlig høyde må være mindre enn kantsteinens høyde")
        e, kote, _eh = self._etasje_info(etasje_id)
        langs = _del_opp(p, 0.5)
        zs = self._bakke([tuple(q) for q, _s in langs], kote)
        deler = []
        for (qa, _), (qb, _), za, zb in zip(langs, langs[1:], zs, zs[1:]):
            deler.append(_boks_langs(qa, qb, za + vis - h, za + vis, zb + vis - h, zb + vis, -b / 2, b / 2))
        V, F = _slaa_sammen(deler)
        L = langs[-1][1]
        mat = (navn.split(",")[0], "stone" if art.startswith("granitt") else ("steel" if art == "staal" else ("wood" if art == "tre" else "concrete")), farge)
        return self._lag_landskapselement("IfcCivilElement", navn, "KANTSTEIN", V, F, e, mat,
                                          {"Art": art, "Lengde": float(L), "Synlig": vis, "Punkter": ";".join(f"{x:.3f},{y:.3f}" for x, y in p)})

    # ---------- støttemur ----------
    def stottemur(self, punkter, etasje_id, art="betong", hoyde=1.0, tykkelse=None, toppkote=None):
        """Støttemur langs linjen. hoyde = høyde over terrenget; toppkote = fast toppkote (m) i stedet.
        Muren går FUNDAMENT_DYBDE under terrenget, og terrenget ligger på venstre side av tegneretningen."""
        if art not in MURER:
            raise ValueError("Ukjent mur")
        p = self._linje(punkter, "Muren")
        t = float(tykkelse or (0.25 if art == "betong" else (0.5 if art == "gabion" else 0.35)))
        if not (0.08 <= t <= 2.0):
            raise ValueError("Murtykkelsen må være mellom 80 og 2000 mm")
        if toppkote is None and not (0.1 <= float(hoyde) <= 10):
            raise ValueError("Murhøyden må være mellom 0,1 og 10 m")
        e, kote, _eh = self._etasje_info(etasje_id)
        langs = _del_opp(p, 0.5)
        zs = self._bakke([tuple(q) for q, _s in langs], kote)
        topp = [float(toppkote) if toppkote is not None else z + float(hoyde) for z in zs]
        if min(tp - z for tp, z in zip(topp, zs)) < -FUNDAMENT_DYBDE + 0.05:
            raise ValueError("Toppkoten ligger under terrenget")
        deler = []
        for i in range(len(langs) - 1):
            deler.append(_boks_langs(langs[i][0], langs[i + 1][0], zs[i] - FUNDAMENT_DYBDE, topp[i], zs[i + 1] - FUNDAMENT_DYBDE, topp[i + 1], 0.0, t))
        V, F = _slaa_sammen(deler)
        L = langs[-1][1]
        synlig = [max(0.0, tp - z) for tp, z in zip(topp, zs)]
        areal = sum((synlig[i] + synlig[i + 1]) / 2 * (langs[i + 1][1] - langs[i][1]) for i in range(len(langs) - 1))
        navn, mnavn, kat, farge = MURER[art]
        return self._lag_landskapselement("IfcWall", navn, "STOTTEMUR", V, F, e, (mnavn, kat, farge),
                                          {"Art": art, "Lengde": float(L), "Tykkelse": t, "Synlig areal": float(areal),
                                           "Hoyeste": float(max(synlig)), "Volum": float(sum(((topp[i] - zs[i] + topp[i + 1] - zs[i + 1]) / 2 + FUNDAMENT_DYBDE) * t * (langs[i + 1][1] - langs[i][1]) for i in range(len(langs) - 1))),
                                           "Punkter": ";".join(f"{x:.3f},{y:.3f}" for x, y in p)})

    # ---------- gjerde ----------
    def gjerde(self, punkter, etasje_id, art="staket", hoyde=1.2):
        if art not in GJERDER:
            raise ValueError("Ukjent gjerde")
        H = float(hoyde)
        if not (0.3 <= H <= 3.0):
            raise ValueError("Gjerdehøyden må være mellom 0,3 og 3 m")
        p = self._linje(punkter, "Gjerdet")
        navn, cc, st, fyll = GJERDER[art]
        e, kote, _eh = self._etasje_info(etasje_id)
        deler = []
        L_tot = 0.0
        stolper = 0
        for a, b in zip(p, p[1:]):
            a_, b_ = np.asarray(a, float), np.asarray(b, float)
            L = float(np.linalg.norm(b_ - a_))
            u = (b_ - a_) / L
            n = max(1, math.ceil(L / cc))
            pos = [a_ + u * L * i / n for i in range(n + 1)]
            zs = self._bakke([tuple(q) for q in pos], kote)
            for i, (q, z) in enumerate(zip(pos, zs)):
                if i == 0 and L_tot > 0:
                    continue   # stolpen i knekkpunktet står fra forrige strekk
                deler.append(_boks_langs(q - u * st / 2, q + u * st / 2, z, z + H, z, z + H, -st / 2, st / 2))
                stolper += 1
            for i in range(n):
                q0, q1, z0, z1 = pos[i], pos[i + 1], zs[i], zs[i + 1]
                for zr in ((0.15, H - 0.15) if fyll != "plank" else ()):
                    deler.append(_boks_langs(q0, q1, z0 + zr - 0.035, z0 + zr + 0.035, z1 + zr - 0.035, z1 + zr + 0.035, st / 2, st / 2 + 0.036))
                if fyll == "plank":
                    deler.append(_boks_langs(q0, q1, z0 + 0.05, z0 + H - 0.02, z1 + 0.05, z1 + H - 0.02, -0.011, 0.011))
                elif fyll == "netting":
                    deler.append(_boks_langs(q0, q1, z0 + 0.05, z0 + H - 0.05, z1 + 0.05, z1 + H - 0.05, -0.002, 0.002))
                else:
                    bredde, mellom = (0.07, 0.05) if fyll == "staket" else (0.02, 0.1)
                    lengde = float(np.linalg.norm(q1 - q0))
                    k = int((lengde - st) / (bredde + mellom))
                    for j in range(k):
                        s0 = st / 2 + mellom / 2 + j * (bredde + mellom)
                        f0, f1 = s0 / lengde, (s0 + bredde) / lengde
                        za_, zb_ = z0 + (z1 - z0) * f0, z0 + (z1 - z0) * f1
                        deler.append(_boks_langs(q0 + (q1 - q0) * f0, q0 + (q1 - q0) * f1, za_ + 0.05, za_ + H - 0.03, zb_ + 0.05, zb_ + H - 0.03,
                                                 st / 2 + 0.036, st / 2 + 0.036 + 0.022))
            L_tot += L
        V, F = _slaa_sammen(deler)
        return self._lag_landskapselement("IfcRailing", navn, "GJERDE", V, F, e, ("Gjerde " + art, "steel" if art in ("netting", "spiler") else "wood",
                                                                                (0.35, 0.36, 0.38) if art in ("netting", "spiler") else (0.62, 0.50, 0.36)),
                                          {"Art": art, "Lengde": float(L_tot), "Hoyde": H, "Stolper": int(stolper), "Punkter": ";".join(f"{x:.3f},{y:.3f}" for x, y in p)})

    # ---------- masseberegning ----------
    def masseberegning(self, rute=0.5):
        """Skjæring og fylling (m³) mellom hver planerte terrengflate og terrenget, regnet i et rutenett."""
        from shapely.geometry import Polygon
        from shapely import contains_xy
        rader = []
        for el in self.f.by_type("IfcGeographicElement"):
            d = uel.get_pset(el, "ViddeArch_Terrengflate") or {}
            plan = d.get("Planert")
            if not plan or not d.get("Punkter"):
                continue
            pts = [tuple(map(float, x.split(","))) for x in str(d["Punkter"]).split(";") if x]
            poly = Polygon(pts)
            x0, y0, x1, y1 = poly.bounds
            r = max(rute, math.sqrt(max(poly.area, 1e-9) / 40000))   # høyst ~40 000 ruter per flate
            xs, ys = np.meshgrid(np.arange(x0 + r / 2, x1, r), np.arange(y0 + r / 2, y1, r))
            xs, ys = xs.ravel(), ys.ravel()
            inne = contains_xy(poly, xs, ys)
            P = list(zip(xs[inne], ys[inne]))
            zs = self.terrenghoyder(P) if P else []
            zp = float(plan)
            skj = fyl = 0.0
            uten = 0
            for z in zs:
                if z is None:
                    uten += 1
                    continue
                dz = zp - float(z)
                if dz > 0:
                    fyl += dz * r * r
                else:
                    skj += -dz * r * r
            rader.append({"id": el.GlobalId, "navn": el.Name, "art": d.get("Art"), "areal": round(poly.area, 2), "planert": round(zp, 3),
                          "skjaering": round(skj, 1), "fylling": round(fyl, 1), "utenTerreng": uten > 0})
        bg = self.byggegrop_data() if hasattr(self, "byggegrop_data") else None
        if bg and bg.get("volum"):
            rader.append({"id": None, "navn": "Byggegrop", "art": "byggegrop", "areal": bg["areal"], "planert": round(bg["bunnkote"], 3),
                          "skjaering": bg["volum"], "fylling": 0.0, "utenTerreng": False})
        return {"rader": rader, "skjaering": round(sum(r["skjaering"] for r in rader), 1), "fylling": round(sum(r["fylling"] for r in rader), 1),
                "netto": round(sum(r["fylling"] - r["skjaering"] for r in rader), 1)}

    # ---------- beplantnings- og flateliste ----------
    def landskapsliste(self):
        """Antall trær og busker per art, hekk i løpemeter, flater per type (m²) og kantstein, murer og gjerder (lm)."""
        from vegetasjon import ARTER as VEG, FLATER
        planter, flater, linjer = {}, {}, {}
        for el in self.f.by_type("IfcGeographicElement"):
            vg = uel.get_pset(el, "ViddeArch_Vegetasjon") or {}
            tf = uel.get_pset(el, "ViddeArch_Terrengflate") or {}
            if vg:
                a = vg.get("Art") or "lovtre"
                r = planter.setdefault(a, {"art": a, "navn": VEG.get(a, {}).get("navn", a), "antall": 0, "lengde": 0.0})
                if a == "hekk":
                    r["lengde"] += float(vg.get("Lengde") or 0)
                else:
                    r["antall"] += 1
            elif tf:
                a = tf.get("Art") or "gress"
                r = flater.setdefault(a, {"art": a, "navn": FLATER.get(a, (a,))[0], "areal": 0.0, "antall": 0})
                r["areal"] += float(tf.get("Areal") or 0)
                r["antall"] += 1
        for el in [*self.f.by_type("IfcCivilElement"), *self.f.by_type("IfcWall"), *self.f.by_type("IfcRailing")]:
            d = uel.get_pset(el, PSET) or {}
            if not d:
                continue
            k = (el.ObjectType or "", el.Name)
            r = linjer.setdefault(k, {"type": el.ObjectType, "navn": el.Name, "lengde": 0.0, "antall": 0, "areal": 0.0})
            r["lengde"] += float(d.get("Lengde") or 0)
            r["areal"] += float(d.get("Synlig areal") or 0)
            r["antall"] += 1
        rund = lambda rs, *ks: [{**r, **{k: round(r[k], 1) for k in ks}} for r in rs]
        return {"planter": rund(sorted(planter.values(), key=lambda r: r["navn"]), "lengde"),
                "flater": rund(sorted(flater.values(), key=lambda r: -r["areal"]), "areal"),
                "linjer": rund(sorted(linjer.values(), key=lambda r: (r["type"], r["navn"])), "lengde", "areal")}

    # ---------- 2D-symbol i plan ----------
    def landskap_symbol(self, el):
        """Rene linjer i plan for kantstein, mur og gjerde (i stedet for formen sett ovenfra): polylinjer i meter, eller None."""
        d = uel.get_pset(el, PSET) or {}
        if not d.get("Punkter"):
            return None
        from shapely.geometry import LineString
        p = [tuple(map(float, x.split(","))) for x in str(d["Punkter"]).split(";") if x]
        if len(p) < 2:
            return None
        ls = LineString(p)
        ot = el.ObjectType or ""
        ut = []

        def kurve(g):
            for q in getattr(g, "geoms", [g]):
                if not q.is_empty:
                    ut.append(np.array(q.coords))
        if ot == "KANTSTEIN":
            b = KANTSTEIN.get(d.get("Art"), KANTSTEIN["granitt"])[1]
            b = max(b, 0.02)
            kurve(ls.offset_curve(b / 2))
            kurve(ls.offset_curve(-b / 2))
            # endestreker og streker for hver meter (steinlengde)
            for s_ in [0.0] + [x for x in np.arange(1.0, ls.length, 1.0)] + [ls.length]:
                q = np.array(ls.interpolate(s_).coords[0])
                q2 = np.array(ls.interpolate(min(ls.length, s_ + 0.01)).coords[0]) if s_ < ls.length else q - (np.array(ls.interpolate(s_ - 0.01).coords[0]) - q)
                u = q2 - q
                u = u / max(np.linalg.norm(u), 1e-9)
                n = np.array([-u[1], u[0]])
                ut.append(np.array([q - n * b / 2, q + n * b / 2]))
        elif ot == "STOTTEMUR":
            t = float(d.get("Tykkelse") or 0.25)
            ytre = ls.offset_curve(t)   # venstre side (mot terrenget) er der muren ligger
            kurve(ls)
            kurve(ytre)
            for a_, b_ in ((p[0], ytre.coords[0] if not ytre.is_empty else p[0]), (p[-1], ytre.coords[-1] if not ytre.is_empty else p[-1])):
                ut.append(np.array([a_, b_]))
        elif ot == "GJERDE":
            kurve(ls)
            cc = GJERDER.get(d.get("Art"), GJERDER["staket"])[1]
            st = GJERDER.get(d.get("Art"), GJERDER["staket"])[2]
            s0 = 0.0
            for a_, b_ in zip(p, p[1:]):
                L = math.dist(a_, b_)
                n = max(1, math.ceil(L / cc))
                for i in range(n + 1):
                    q = np.array(a_) + (np.array(b_) - np.array(a_)) * i / n
                    h = st / 2
                    ut.append(np.array([q + (-h, -h), q + (h, -h), q + (h, h), q + (-h, h), q + (-h, -h)]))
                s0 += L
        else:
            return None
        return ut

    # ---------- uteoppholdsareal (MUA) ----------
    MUA_STANDARD = {"minBredde": 8.0, "maksHelning": 1 / 3, "arter": "gress,heller,grus,sand,plen_kunst", "kravPerEnhet": 0.0, "enheter": 0}

    def mua_kriterier(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_MUA") or {}
        k = dict(self.MUA_STANDARD)
        for n, v in (("minBredde", "MinBredde"), ("maksHelning", "MaksHelning"), ("kravPerEnhet", "KravPerEnhet")):
            if d.get(v) not in (None, ""):
                k[n] = float(d[v])
        if d.get("Arter") not in (None,):
            k["arter"] = str(d["Arter"])
        if d.get("Enheter") not in (None, ""):
            k["enheter"] = int(d["Enheter"])
        return k

    def sett_mua_kriterier(self, **v):
        p = self.f.by_type("IfcProject")[0]
        ok = {}
        if v.get("minBredde") is not None:
            if not (0 <= float(v["minBredde"]) <= 50):
                raise ValueError("Minste bredde må være mellom 0 og 50 m")
            ok["MinBredde"] = float(v["minBredde"])
        if v.get("maksHelning") is not None:
            if not (0.01 <= float(v["maksHelning"]) <= 2):
                raise ValueError("Største helning må være mellom 1 % og 200 %")
            ok["MaksHelning"] = float(v["maksHelning"])
        if v.get("kravPerEnhet") is not None:
            if not (0 <= float(v["kravPerEnhet"]) <= 10000):
                raise ValueError("Kravet per boenhet er utenfor rimelige verdier")
            ok["KravPerEnhet"] = float(v["kravPerEnhet"])
        if v.get("enheter") is not None:
            ok["Enheter"] = int(v["enheter"])
        if v.get("arter") is not None:
            ok["Arter"] = ",".join(a for a in str(v["arter"]).split(",") if a.strip())

        def fn():
            self._pset(p, "ViddeArch_MUA", ok)
            return {"kriterier": None}, set()
        self.kjor(fn)
        return self.mua()

    def mua(self):
        """Uteoppholdsareal: terrengflatene av valgte typer, minus deler smalere enn minste bredde og brattere enn største
        helning. Kriteriene settes per prosjekt etter planbestemmelsene – ViddeArch har ingen faste krav."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        k = self.mua_kriterier()
        arter = {a.strip() for a in k["arter"].split(",") if a.strip()}
        rader = []
        alle = []
        for el in self.f.by_type("IfcGeographicElement"):
            d = uel.get_pset(el, "ViddeArch_Terrengflate") or {}
            if not d.get("Punkter"):
                continue
            art = d.get("Art") or "gress"
            poly = Polygon([tuple(map(float, x.split(","))) for x in str(d["Punkter"]).split(";") if x])
            if not poly.is_valid:
                poly = poly.buffer(0)
            if art not in arter:
                rader.append({"id": el.GlobalId, "navn": el.Name, "art": art, "areal": round(poly.area, 1), "mua": 0.0, "grunn": "type"})
                continue
            # for bratt: trekantene i flaten med helning over grensen
            bratt = []
            mh = self._mesh(el)
            if mh:
                v, f = mh
                for t in f:
                    p3 = v[t]
                    n = np.cross(p3[1] - p3[0], p3[2] - p3[0])
                    if n[2] < 0:
                        n = -n
                    L = float(np.linalg.norm(n))
                    if L < 1e-12 or n[2] / L < 0.2:
                        continue   # sidekanter av flaten
                    hel = math.sqrt(n[0] ** 2 + n[1] ** 2) / max(n[2], 1e-9)
                    if hel > k["maksHelning"]:
                        q = Polygon(p3[:, :2])
                        if q.is_valid and q.area > 1e-9:
                            bratt.append(q)
            uten_bratt = poly.difference(unary_union(bratt)) if bratt else poly
            igjen = uten_bratt
            b2 = k["minBredde"] / 2
            if b2 > 0:
                igjen = igjen.buffer(-b2, join_style=2, mitre_limit=10).buffer(b2, join_style=2, mitre_limit=10).intersection(igjen)
            a = float(igjen.area) if not igjen.is_empty else 0.0
            grunner = []
            if poly.area - uten_bratt.area > 0.05:
                grunner.append("bratt")
            if uten_bratt.area - a > 0.05:
                grunner.append("smal")
            grunn = "/".join(grunner)
            rader.append({"id": el.GlobalId, "navn": el.Name, "art": art, "areal": round(poly.area, 1), "mua": round(a, 1), "grunn": grunn})
            if not igjen.is_empty:
                alle.append(igjen)
        sum_mua = float(unary_union(alle).area) if alle else 0.0
        enheter = k["enheter"]
        if not enheter:
            try:
                enheter = sum(1 for b in self.bruksenheter() if (b.get("art") or "bolig") == "bolig")
            except Exception:
                enheter = 0
        krav = k["kravPerEnhet"] * enheter if k["kravPerEnhet"] else None
        return {"kriterier": k, "rader": rader, "sum": round(sum_mua, 1), "enheter": enheter, "krav": round(krav, 1) if krav is not None else None,
                "oppfylt": (sum_mua >= krav - 1e-6) if krav is not None else None}

    # ---------- fall og overvann ----------
    def fallanalyse(self, minfall=0.02, bredde=3.0, steg=1.0):
        """Fall bort fra bygget (minfall de første «bredde» meterne, vanlig veiledning er 1:50 de første 3 m),
        fallpiler på terrengflatene og lavpunkter der vann blir stående. Bare egen beregning på terrengmodellen."""
        from shapely.geometry import Polygon
        fot = None
        try:
            fot = self.fotavtrykk()
        except Exception:
            fot = None
        fasader = []
        if fot is not None and not fot.is_empty:
            hoved = max(getattr(fot, "geoms", [fot]), key=lambda p: p.area)
            ring = hoved.exterior
            L = ring.length
            n = max(4, int(L / steg))
            P, Q = [], []
            for i in range(n):
                s_ = (i + 0.5) * L / n
                a = np.array(ring.interpolate(s_).coords[0])
                b = np.array(ring.interpolate(min(L, s_ + 0.05)).coords[0])
                u = b - a
                u = u / max(np.linalg.norm(u), 1e-9)
                nrm = np.array([u[1], -u[0]])
                if hoved.contains(type(hoved.centroid)(*(a + nrm * 0.1))):
                    nrm = -nrm   # utover fra bygget
                P.append(tuple(a + nrm * 0.15))
                Q.append(tuple(a + nrm * (bredde + 0.15)))
            z0 = self.terrenghoyder(P) if P else []
            z1 = self.terrenghoyder(Q) if Q else []
            for p_, q_, a_, b_ in zip(P, Q, z0, z1):
                if a_ is None or b_ is None:
                    continue
                fall = (float(a_) - float(b_)) / bredde
                fasader.append({"p": p_, "q": q_, "fall": round(fall, 4), "ok": fall >= minfall - 1e-9})
        piler = []
        for el in self.f.by_type("IfcGeographicElement"):
            d = uel.get_pset(el, "ViddeArch_Terrengflate") or {}
            if not d.get("Punkter") or d.get("Planert"):
                continue
            poly = Polygon([tuple(map(float, x.split(","))) for x in str(d["Punkter"]).split(";") if x])
            x0, y0, x1, y1 = poly.bounds
            r = max(2.0, math.sqrt(max(poly.area, 1) / 30))
            for x in np.arange(x0 + r / 2, x1, r):
                for y in np.arange(y0 + r / 2, y1, r):
                    if not poly.contains(type(poly.centroid)(x, y)):
                        continue
                    h = r * 0.3
                    zs = self.terrenghoyder([(x - h, y), (x + h, y), (x, y - h), (x, y + h)])
                    if any(z is None for z in zs):
                        continue
                    gx, gy = (zs[1] - zs[0]) / (2 * h), (zs[3] - zs[2]) / (2 * h)
                    g = math.hypot(gx, gy)
                    if g < 1e-4:
                        continue
                    piler.append({"p": (float(x), float(y)), "retning": (-gx / g, -gy / g), "fall": round(g, 4), "el": el.GlobalId})
        # lavpunkter: hjørner i terrengnettet som ligger lavere enn alle naboene (og ikke på kanten)
        lav = []
        t = self._terreng() if hasattr(self, "_terreng") else None
        mh = self._mesh(t) if t is not None else None
        if mh:
            v, f = mh
            topp = {}
            for tri in f:
                p3 = v[tri]
                nn = np.cross(p3[1] - p3[0], p3[2] - p3[0])
                if nn[2] <= 0:
                    continue
                for i in range(3):
                    a, b, c = tri[i], tri[(i + 1) % 3], tri[(i + 2) % 3]
                    topp.setdefault(int(a), set()).update((int(b), int(c)))
            from shapely.geometry import MultiPoint
            omr = MultiPoint([tuple(v[i][:2]) for i in topp]).convex_hull if topp else None
            for i, nb in topp.items():
                zi = v[i][2]
                if nb and all(v[j][2] > zi + 1e-4 for j in nb):
                    pt = type(omr.centroid)(*v[i][:2]) if omr is not None else None
                    if omr is not None and omr.exterior.distance(pt) < 0.5:
                        continue
                    lav.append({"p": (float(v[i][0]), float(v[i][1])), "kote": round(float(zi), 3)})
        darlige = [x for x in fasader if not x["ok"]]
        return {"minfall": minfall, "bredde": bredde, "fasader": fasader, "darlige": len(darlige), "piler": piler, "lavpunkter": lav,
                "minste": round(min((x["fall"] for x in fasader), default=0.0), 4) if fasader else None}

    def _terrengfall_plan(self):
        """Fallpiler med prosent på terrengflatene, lavpunkter (LP) og røde streker der fallet bort fra bygget er for lite."""
        prim = []
        try:
            a = self.fallanalyse()
        except Exception:
            return prim
        for p in a["piler"]:
            x, y = p["p"]
            dx, dy = p["retning"]
            L = 0.8
            ex, ey = x + dx * L / 2, y + dy * L / 2
            sx, sy = x - dx * L / 2, y - dy * L / 2
            prim.append({"t": "linje", "a": (sx, sy), "b": (ex, ey), "lag": "symbol", "el": p["el"]})
            nx_, ny_ = -dy, dx
            prim.append({"t": "linje", "a": (ex, ey), "b": (ex - dx * 0.2 + nx_ * 0.1, ey - dy * 0.2 + ny_ * 0.1), "lag": "symbol", "el": p["el"]})
            prim.append({"t": "linje", "a": (ex, ey), "b": (ex - dx * 0.2 - nx_ * 0.1, ey - dy * 0.2 - ny_ * 0.1), "lag": "symbol", "el": p["el"]})
            prim.append({"t": "tekst", "p": (x + nx_ * 0.25, y + ny_ * 0.25), "tekst": f"{p['fall'] * 100:.1f} %".replace(".", ","), "h": 1.8, "lag": "tekst"})
        for lp in a["lavpunkter"]:
            prim.append({"t": "sirkel", "p": lp["p"], "r": 0.2, "lag": "symbol"})
            prim.append({"t": "tekst", "p": (lp["p"][0] + 0.3, lp["p"][1]), "tekst": f"LP {lp['kote']:+.2f}".replace(".", ","), "h": 1.8, "lag": "tekst"})
        # for lite fall: én markering per sammenhengende strekning langs fasaden (ikke én per meter)
        gruppe = []
        def ut_gruppe(g):
            if not g:
                return
            m = g[len(g) // 2]
            prim.append({"t": "linje", "a": m["p"], "b": m["q"], "lag": "symbol", "stiplet": True, "fall": True})
            prim.append({"t": "tekst", "p": m["q"], "tekst": f"⚠ {min(x['fall'] for x in g) * 100:.1f} %".replace(".", ","), "h": 2.0, "lag": "tekst", "farge": "#dc2626", "fall": True})
        for fa in a["fasader"]:
            if not fa["ok"]:
                gruppe.append(fa)
            else:
                ut_gruppe(gruppe)
                gruppe = []
        ut_gruppe(gruppe)
        for q in prim:
            q["fall"] = True
        return prim
