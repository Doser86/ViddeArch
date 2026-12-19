# ViddeArch – elementtegning for en vegg: oppriss av stenderverket med målkjede for stenderne, åpningene og
# en kappliste for veggen. Brukes til prefabrikkerte veggelementer og til å sette opp veggen på byggeplass.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import datetime
import math
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl
from xml.sax.saxutils import escape

ARK_W, ARK_H = 297.0, 210.0  # A4 liggende (mm)
SKALAER = (10, 15, 20, 25, 50, 100)


class Elementtegning:
    def elementnummer(self):
        """{vegg-id: 'V1', …} i samme rekkefølge som elementtegningene."""
        vegger = []
        for w in self.f.by_type("IfcWall"):
            if self._stenderverk_for(w):
                a = self._vegg_akse(w)
                vegger.append((round(float(a[0][2]), 2) if a else 0, round(float(a[0][1]), 2) if a else 0, round(float(a[0][0]), 2) if a else 0, w.GlobalId))
        vegger.sort()
        ut = {g: f"V{i}" for i, (_a, _b, _c, g) in enumerate(vegger, 1)}
        # eget elementnummer satt på veggen går foran det automatiske
        for g in ut:
            try:
                eget = (uel.get_pset(self.f.by_guid(g), "ViddeArch_Stenderverk") or {}).get("Elementnr")
            except Exception:
                eget = None
            if eget:
                ut[g] = str(eget)
        return ut

    def sett_elementnummer(self, vegg_id, nr):
        """Eget elementnummer for veggen (f.eks. «A3»); tomt gir automatisk nummer igjen."""
        w = self.f.by_guid(vegg_id)
        nr = (nr or "").strip()
        if len(nr) > 20:
            raise ValueError("Elementnummeret kan ha høyst 20 tegn")
        if nr and any(v == nr for g, v in self.elementnummer().items() if g != vegg_id):
            raise ValueError("Elementnummeret er allerede brukt på en annen vegg")

        def fn():
            self._pset(w, "ViddeArch_Stenderverk", {"Elementnr": nr or None})
            return {"nr": self.elementnummer().get(vegg_id)}, {w.GlobalId}
        return self.kjor(fn)

    def elementliste(self):
        """Oversikt over veggelementene: nummer, type, etasje, lengde, høyde og anslått vekt (til montasjeplan og kranløft)."""
        self._uten_nr = True
        try:
            return self._elementliste()
        finally:
            self._uten_nr = False

    def _elementliste(self):
        ut = []
        for g, n in sorted(self.elementnummer().items(), key=lambda x: (0, int(x[1][1:])) if x[1][1:].isdigit() else (1, x[1])):
            w = self.f.by_guid(g)
            try:
                m, _ = self.mengde(w)
            except Exception:
                m = {}
            try:
                vekt = round(sum(r.get("vekt") or 0 for r in self.materialmengder(w)))
            except Exception:
                vekt = 0
            ty = uel.get_type(w)
            beh = self._beholder(w) if hasattr(self, "_beholder") else None
            L = float(m.get("lengde") or 0)
            # høyden er den virkelige høyden etter at veggen er kappet mot taket (ikke ekstruderingen før kappingen)
            H = float(m.get("hoyde") or 0)
            try:
                V_ = self._mesh(w)[0]
                if len(V_):
                    H = float(V_[:, 2].max() - V_[:, 2].min())
            except Exception:
                pass
            sk = [x for x in ((self.stenderverk_data(w) or {}).get("skjoter") or []) if 0 < x < L]
            gr = [0.0] + sk + [L]
            for i, (a, c) in enumerate(zip(gr, gr[1:]), 1):
                ut.append({"nr": f"{n}-{i}" if sk else n, "id": g, "type": (ty.Name if ty else w.Name) or "", "etasje": (beh.Name if beh else "") or "",
                           "lengde": round(c - a, 3), "hoyde": round(H, 3),
                           "vekt": round(vekt * (c - a) / L) if L else vekt})
        return ut

    def elementtegninger_vegg(self, vegg_id):
        """Elementtegningene for én vegg: én side, eller én per element når veggen er delt."""
        w = self.f.by_guid(vegg_id)
        n = self.elementnummer().get(vegg_id)
        ant = len((self.stenderverk_data(w) or {}).get("skjoter") or []) + 1
        if ant == 1:
            r = self.elementtegning(vegg_id, n)
            return {"sider": [{"svg": r["svg"], "w": r["w"], "h": r["h"], "nr": n}]}
        ut = []
        for i in range(ant):
            nr = f"{n}-{i + 1}" if n else f"{i + 1}"
            r = self.elementtegning(vegg_id, nr, i)
            ut.append({"svg": r["svg"], "w": r["w"], "h": r["h"], "nr": nr})
        return {"sider": ut}

    def elementtegninger(self):
        """Elementtegninger for alle vegger med stenderverk, nummerert V1, V2 … etter etasje og plassering (én side per vegg)."""
        nr = self.elementnummer()
        ut = []
        for g, n in sorted(nr.items(), key=lambda x: (0, int(x[1][1:])) if x[1][1:].isdigit() else (1, x[1])):
            try:
                ant = len((self.stenderverk_data(self.f.by_guid(g)) or {}).get("skjoter") or []) + 1
                if ant > 1:
                    for i in range(ant):
                        r = self.elementtegning(g, f"{n}-{i + 1}", i)
                        ut.append({"svg": r["svg"], "w": r["w"], "h": r["h"], "nr": f"{n}-{i + 1}", "id": g})
                else:
                    r = self.elementtegning(g, n)
                    ut.append({"svg": r["svg"], "w": r["w"], "h": r["h"], "nr": n, "id": g})
            except ValueError:
                pass
        if not ut:
            raise ValueError("Ingen vegger har stenderverk")
        return {"sider": ut}

    def elementtegning(self, vegg_id, nr=None, element=None):
        """Elementtegning for veggen – eller for ett element (0, 1, …) når veggen er delt i elementer."""
        w = self.f.by_guid(vegg_id)
        if not w.is_a("IfcWall"):
            raise ValueError("Velg en vegg")
        sm = self._stenderverk_for(w)
        if not sm:
            raise ValueError("Veggen har ikke stenderverk")
        akse = self._vegg_akse(w)
        m = upl.get_local_placement(w.ObjectPlacement)
        O = m[:3, 3] * self.skala
        X = m[:3, 0] / np.linalg.norm(m[:3, 0])
        bue = uel.get_pset(w, "ViddeArch_Bue") or {}
        if akse is None and bue.get("Senter"):
            # buet vegg: brettes ut langs buen (x = buelengde på stendersenteret fra veggstart)
            c_ = np.array([float(v_) for v_ in str(bue["Senter"]).split(",")])
            a0_, a1_ = float(bue["Fra"]), float(bue["Til"])
            ret_ = 1.0 if a1_ > a0_ else -1.0
            rm_ = float(bue["Radius"])

            def utbrett(V):
                ang = np.arctan2(V[:, 1] - c_[1], V[:, 0] - c_[0])
                da = np.mod((ang - a0_) * ret_ + np.pi, 2 * np.pi) - np.pi
                return da * rm_
            L = abs(a1_ - a0_) * rm_
        elif akse is None:
            raise ValueError("Fant ikke veggaksen")
        else:
            utbrett = None
            L = float(akse[2])
        deler = []
        for a in sm:
            for rel in a.IsDecomposedBy or []:
                for d in rel.RelatedObjects:
                    mf = self._mesh(d)
                    if mf is None:
                        continue
                    V = mf[0]
                    xs = utbrett(V) if utbrett else (V - O) @ X
                    zs = V[:, 2] - O[2]
                    pts = np.unique(np.round(np.c_[xs, zs], 4), axis=0)
                    L_ = self.tilm(uel_lengde(d)) if uel_lengde(d) else 0.0
                    vk_ = self._kappvinkel(d) if hasattr(self, "_kappvinkel") else None
                    deler.append((d.Name or "", pts, L_, self._kappdim(d, a) + (f" ∠{vk_:g}°" if vk_ else "")))
        H = max(float(p[:, 1].max()) for _n, p, _l, _d in deler)
        aap = []
        for el, a0, a1 in self._aapninger_i_vegg(w):
            try:
                _v, _mid, bb, h, br = self._aapning_data(el)
                aap.append((a0, a1, br, br + h, el.is_a("IfcDoor")))
            except Exception:
                pass
        # ett element av en delt vegg: bare delene mellom skjøtene, x fra elementets venstre kant
        if element is not None:
            sk_ = [x_ for x_ in ((self.stenderverk_data(w) or {}).get("skjoter") or []) if 0 < x_ < L]
            gr_ = [0.0] + sk_ + [L]
            if not 0 <= int(element) < len(gr_) - 1:
                raise ValueError("Veggen har ikke så mange elementer")
            ea, ec = gr_[int(element)], gr_[int(element) + 1]
            deler = [(n_, p_ - np.array([ea, 0.0]), l_, d_) for n_, p_, l_, d_ in deler if ea - 1e-6 <= float(p_[:, 0].mean()) <= ec + 1e-6]
            aap = [(a0 - ea, a1 - ea, br, tp, dr) for a0, a1, br, tp, dr in aap if a1 > ea and a0 < ec]
            L = ec - ea
            self._element_utsnitt = (ea, ec)
        else:
            self._element_utsnitt = None
        # målestokk: største som får plass i tegneområdet
        felt_w, felt_h = 200.0, 120.0
        sk = next((s for s in SKALAER if L * 1000 / s <= felt_w and H * 1000 / s <= felt_h), SKALAER[-1])
        f = 1000.0 / sk  # mm på arket per meter
        x0, y0 = 22.0, 36.0 + H * f  # nedre venstre hjørne av veggen på arket

        def P(x, z):
            return x0 + x * f, y0 - z * f
        ut = []
        ut.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{ARK_W}mm" height="{ARK_H}mm" viewBox="0 0 {ARK_W} {ARK_H}" font-family="Inter, Arial, sans-serif">')
        ut.append(f'<rect x="0" y="0" width="{ARK_W}" height="{ARK_H}" fill="#fff"/>')
        ut.append(f'<rect x="8" y="8" width="{ARK_W - 16}" height="{ARK_H - 16}" fill="none" stroke="#000" stroke-width="0.5"/>')
        navn = escape((f"{nr} – " if nr else "") + (w.Name or "Vegg"))
        ut.append(f'<text x="14" y="18" font-size="5" font-weight="600">Elementtegning – {navn}</text>')
        ut.append(f'<text x="14" y="24" font-size="3">Stenderverk i oppriss (lekter stiplet) · 1:{sk} · {datetime.date.today().strftime("%d.%m.%Y")}</text>')
        # åpninger (stiplet); merkelappene tegnes til slutt, over stenderne
        etiketter = []
        for a0, a1, z0, z1, dor in aap:
            (ax, ay), (bx, by) = P(a0, z1), P(a1, z0)
            ut.append(f'<rect x="{ax:.2f}" y="{ay:.2f}" width="{bx - ax:.2f}" height="{by - ay:.2f}" fill="none" stroke="#2563eb" stroke-width="0.3" stroke-dasharray="1.2,0.8"/>')
            etiketter.append(f'<text x="{(ax + bx) / 2:.2f}" y="{(ay + by) / 2:.2f}" font-size="2.6" text-anchor="middle" fill="#2563eb" stroke="#fff" stroke-width="0.9" paint-order="stroke">{"Dør" if dor else "Vindu"} {round((a1 - a0) * 1000)}×{round((z1 - z0) * 1000)}</text>')
        # delene: omrisset av hver del i oppriss
        for nv, pts, _l, _d in sorted(deler, key=lambda d_: 0 if d_[0].startswith("Lekt") or d_[0] == "Installasjonslekt" else 1):
            hull = _konveks(pts)
            if len(hull) < 3:
                continue
            pts_ = " ".join(f"{P(x, z)[0]:.2f},{P(x, z)[1]:.2f}" for x, z in hull)
            if nv.startswith("Lekt") or nv == "Installasjonslekt":
                # lekter ligger utenpå/innenfor stenderne: stiplet omriss så stenderverket er lett å lese
                ut.append(f'<polygon points="{pts_}" fill="none" stroke="#8a6d3b" stroke-width="0.2" stroke-dasharray="1,0.6"/>')
                continue
            fyll = "#e8cfa4" if nv not in ("Overligger", "Losholt") else "#d9b27a"
            ut.append(f'<polygon points="{pts_}" fill="{fyll}" stroke="#000" stroke-width="0.25"/>')
        # plateinndeling (innvendige plater): skjøter hver 1200 mm fra veggstart; rødt der skjøten ikke treffer en stender
        plate = None
        try:
            import kappliste as KL
            mm = uel_lagsett(w)
            for ly in (mm.MaterialLayers if mm is not None else []):
                pm = KL._platemaal(ly.Material.Name if ly.Material else "")
                if pm and self.tilm(ly.LayerThickness or 0) >= 0.005 and "vind" not in (ly.Material.Name or "").lower():
                    plate = (ly.Material.Name, pm[0], next((x for x in pm[1] if x >= H - 1e-6), pm[1][-1]))
        except Exception:
            plate = None
        mangler = 0
        if plate:
            pnavn, pb, pl = plate
            xs_st = [float(p[:, 0].mean()) for nv, p, _l, _d in deler if nv in ("Stender", "Karmstender", "Dobbeltstender", "Hjørnestender", "Kortstender")]
            bmm = 0.048
            x_ = pb
            while x_ < L - 0.05:
                ok_ = any(abs(x_ - q) <= bmm / 2 + 1e-4 for q in xs_st) or any(a0 - 1e-3 <= x_ <= a1 + 1e-3 for a0, a1, *_r in aap)
                mangler += not ok_
                (px, py0), (_x, py1) = P(x_, 0), P(x_, H)
                ut.append(f'<line x1="{px:.2f}" y1="{py0:.2f}" x2="{px:.2f}" y2="{py1:.2f}" stroke="{"#16a34a" if ok_ else "#dc2626"}" stroke-width="{0.25 if ok_ else 0.45}" stroke-dasharray="2,1"/>')
                x_ += pb
            if H > pl + 1e-6:
                (qx0, qy), (qx1, _y) = P(0, pl), P(L, pl)
                ut.append(f'<line x1="{qx0:.2f}" y1="{qy:.2f}" x2="{qx1:.2f}" y2="{qy:.2f}" stroke="#16a34a" stroke-width="0.25" stroke-dasharray="2,1"/>')
            tekst = f"{escape(pnavn)} {round(pb * 1000)}×{round(pl * 1000)}: skjøter hver {round(pb * 1000)} mm fra {'elementkanten' if element is not None else 'veggstart'} (grønn stiplet)"
            if mangler:
                tekst += f" – {mangler} skjøt(er) uten stender (rød)"
            ut.append(f'<text x="14" y="{ARK_H - 17}" font-size="2.6" fill="{"#dc2626" if mangler else "#16a34a"}">{tekst}</text>')
        # målkjede for stenderne (senter) og totallengde
        senter = sorted({round(float(p[:, 0].mean()), 3) for nv, p, _l, _d in deler if nv in ("Stender", "Karmstender", "Dobbeltstender")})
        ym = y0 + 8
        ut.append(_maalkjede([0.0] + senter + [L], P, ym, f))
        if aap:
            # loddrett målkjede til høyre: brystning og overkant av åpningene (rå åpning) og veggens høyde
            kz = sorted({0.0, round(H, 4)} | {round(br, 4) for _a, _c, br, _t, dr in aap if not dr and br > 0.01} | {round(tp, 4) for _a, _c, _b, tp, _d in aap})
            xr = x0 + L * f + 8
            g_ = _maalkjede(kz, lambda x, z: (x0 + x * f, 0), 0, f)
            ut.append(f'<g transform="translate({xr:.2f},{y0:.2f}) rotate(-90) translate({-x0:.2f},0)">{g_}</g>')
            # målkjede for åpningene (rå åpning fra elementets venstre kant), og total under
            kj = sorted({0.0, L} | {round(max(0.0, a0), 4) for a0, *_r in aap} | {round(min(L, a1), 4) for _a, a1, *_r in aap})
            ut.append(_maalkjede(kj, P, ym + 7, f))
            ut.append(_maalkjede([0.0, L], P, ym + 14, f))
        else:
            ut.append(_maalkjede([0.0, L], P, ym + 7, f))
        ut.extend(etiketter)
        # elementskjøter (bare på tegningen av hele veggen)
        for xs_ in ([] if element is not None else ((self.stenderverk_data(w) or {}).get("skjoter") or [])):
            (sx, sy0), (_s, sy1) = P(xs_, 0), P(xs_, H)
            ut.append(f'<line x1="{sx:.2f}" y1="{sy0 + 3:.2f}" x2="{sx:.2f}" y2="{sy1 - 3:.2f}" stroke="#c00" stroke-width="0.35" stroke-dasharray="2 1"/>'
                      f'<text x="{sx + 1:.2f}" y="{sy1 - 1:.2f}" font-size="2.4" fill="#c00">Elementskjøt</text>')
        # høyde
        (hx, hy0), (_x, hy1) = P(0, 0), P(0, H)
        ut.append(f'<line x1="{hx - 6:.2f}" y1="{hy0:.2f}" x2="{hx - 6:.2f}" y2="{hy1:.2f}" stroke="#000" stroke-width="0.2"/>')
        ut.append(f'<text x="{hx - 8:.2f}" y="{(hy0 + hy1) / 2:.2f}" font-size="2.6" text-anchor="middle" transform="rotate(-90 {hx - 8:.2f} {(hy0 + hy1) / 2:.2f})">{round(H * 1000)}</text>')
        # kappliste for veggen
        rad = {}
        for nv, _p, ln, dim in deler:
            k = (nv, dim, round(ln * 1000))
            rad[k] = rad.get(k, 0) + 1
        tx, ty = 232.0, 32.0
        ut.append(f'<text x="{tx}" y="{ty}" font-size="3.2" font-weight="600">Kappliste</text>')
        ty += 5
        ut.append(f'<text x="{tx}" y="{ty}" font-size="2.4" fill="#555">Del</text><text x="{tx + 21}" y="{ty}" font-size="2.4" fill="#555">Dim.</text>'
                  f'<text x="{tx + 38}" y="{ty}" font-size="2.4" fill="#555" text-anchor="end">Lengde</text><text x="{tx + 46}" y="{ty}" font-size="2.4" fill="#555" text-anchor="end">Kapp</text>'
                  f'<text x="{tx + 54}" y="{ty}" font-size="2.4" fill="#555" text-anchor="end">Ant.</text>')
        for (nv, dim, ln), n in sorted(rad.items(), key=lambda x: (x[0][0], -x[0][2])):
            ty += 3.6
            if ty > ARK_H - 14:
                ut.append(f'<text x="{tx}" y="{ty}" font-size="2.4">…</text>')
                break
            dim_, _sep, vk_ = dim.partition(" ∠")
            ut.append(f'<text x="{tx}" y="{ty}" font-size="2.4">{escape(nv)}</text><text x="{tx + 21}" y="{ty}" font-size="2.4">{escape(dim_)}</text>'
                      f'<text x="{tx + 38}" y="{ty}" font-size="2.4" text-anchor="end">{ln}</text><text x="{tx + 46}" y="{ty}" font-size="2.4" text-anchor="end">{escape(vk_ or "–")}</text>'
                      f'<text x="{tx + 54}" y="{ty}" font-size="2.4" text-anchor="end">{n}</text>')
        # anslått vekt på elementet (sjiktene med stendere og isolasjon) – til kranløft og transport
        try:
            vekt = sum(r.get("vekt") or 0 for r in self.materialmengder(w))
            if element is not None:
                ak_ = self._vegg_akse(w)
                Lh = float(ak_[2]) if ak_ else L
                vekt = vekt * L / max(Lh, 1e-9)
            vekt = round(vekt)
        except Exception:
            vekt = 0
        if vekt:
            ut.append(f'<text x="{tx}" y="{min(ty + 7, ARK_H - 16):.2f}" font-size="2.8" font-weight="600">Vekt ca. {vekt} kg</text>')
        ut.append(f'<text x="14" y="{ARK_H - 12}" font-size="2.4" fill="#555">Mål i mm. Overliggere er veiledende for småhus og skal kontrolleres av statiker. Stendermål er til senter.</text>')
        ut.append("</svg>")
        return {"svg": "".join(ut), "w": ARK_W, "h": ARK_H, "skala": sk, "skjoterUtenStender": mangler, "vekt": vekt}

    def _kappdim(self, d, a):
        import ifcopenshell.util.element as uel
        return (uel.get_pset(d, "ViddeArch_Kapp") or {}).get("Dimensjon") or (uel.get_pset(a, "ViddeArch_Stenderverk") or {}).get("Dimensjon") or ""


def uel_lagsett(w):
    import ifcopenshell.util.element as uel
    m = uel.get_material(w, should_inherit=True)
    if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
        m = m.ForLayerSet
    return m if m is not None and m.is_a("IfcMaterialLayerSet") else None


def uel_lengde(d):
    import ifcopenshell.util.element as uel
    q = (uel.get_pset(d, "Qto_MemberBaseQuantities") or {}).get("Length")
    return float(q) if q else None


def _konveks(pts):
    """Konveks omriss (monotone chain) av punktene i oppriss."""
    p = sorted(set(map(tuple, pts.tolist())))
    if len(p) < 3:
        return p

    def kryss(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    ned, opp = [], []
    for q in p:
        while len(ned) >= 2 and kryss(ned[-2], ned[-1], q) <= 0:
            ned.pop()
        ned.append(q)
    for q in reversed(p):
        while len(opp) >= 2 and kryss(opp[-2], opp[-1], q) <= 0:
            opp.pop()
        opp.append(q)
    return ned[:-1] + opp[:-1]


def _maalkjede(xs, P, y, f):
    xs = sorted(set(round(x, 4) for x in xs))
    ut = []
    a, _ = P(xs[0], 0)
    b, _ = P(xs[-1], 0)
    ut.append(f'<line x1="{a:.2f}" y1="{y:.2f}" x2="{b:.2f}" y2="{y:.2f}" stroke="#000" stroke-width="0.2"/>')
    for x in xs:
        px, _ = P(x, 0)
        ut.append(f'<line x1="{px - 0.8:.2f}" y1="{y + 0.8:.2f}" x2="{px + 0.8:.2f}" y2="{y - 0.8:.2f}" stroke="#000" stroke-width="0.25"/>')
    for p, q in zip(xs, xs[1:]):
        pa, _ = P(p, 0)
        pb, _ = P(q, 0)
        if pb - pa < 3.2:
            continue
        ut.append(f'<text x="{(pa + pb) / 2:.2f}" y="{y - 0.9:.2f}" font-size="2.2" text-anchor="middle">{round((q - p) * 1000)}</text>')
    return "".join(ut)


class Rammeplan:
    def rammeplan(self, el_id):
        """Bjelkelagsplan for et dekke eller sperreplan for et tak: delene sett ovenfra med mål mellom bjelkene/sperrene
        og kappliste. A4 liggende."""
        el = self.f.by_guid(el_id)
        if el.is_a("IfcSlab"):
            sm = self._bjelkelag_for(el.GlobalId)
            tittel = "Bjelkelagsplan"
        elif el.is_a("IfcRoof"):
            sm = self._sperrer_for(el.GlobalId) + (self._takstoler_for(el.GlobalId) if hasattr(self, "_takstoler_for") else [])
            tittel = "Sperreplan"
        else:
            raise ValueError("Velg et dekke eller et tak")
        if not sm:
            raise ValueError("Delen har ikke bjelkelag eller sperrer")
        import ifcopenshell.util.element as uel
        deler = []
        for a in sm:
            for rel in a.IsDecomposedBy or []:
                for d in rel.RelatedObjects:
                    mf = self._mesh(d)
                    if mf is None:
                        continue
                    pts = np.unique(np.round(mf[0][:, :2], 4), axis=0)
                    L_ = self.tilm(uel_lengde(d)) if uel_lengde(d) else 0.0
                    dim = (uel.get_pset(d, "ViddeArch_Kapp") or {}).get("Dimensjon") or next((uel.get_pset(a, k) or {}).get("Dimensjon") for k in ("ViddeArch_Bjelkelag", "ViddeArch_Sperrer") if uel.get_pset(a, k)) or ""
                    deler.append((d.Name or "", pts, L_, dim))
        allp = np.vstack([p for _n, p, _l, _d in deler])
        x0_, y0_ = allp.min(0)
        x1_, y1_ = allp.max(0)
        Bm, Hm = float(x1_ - x0_), float(y1_ - y0_)
        felt_w, felt_h = 205.0, 150.0
        sk = next((s for s in SKALAER if Bm * 1000 / s <= felt_w + 1e-6 and Hm * 1000 / s <= felt_h + 1e-6), SKALAER[-1])
        f = 1000.0 / sk
        ox, oy = 22.0, 32.0 + Hm * f

        def P(x, y):
            return ox + (x - x0_) * f, oy - (y - y0_) * f
        ut = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{ARK_W}mm" height="{ARK_H}mm" viewBox="0 0 {ARK_W} {ARK_H}" font-family="Inter, Arial, sans-serif">',
              f'<rect x="0" y="0" width="{ARK_W}" height="{ARK_H}" fill="#fff"/>',
              f'<rect x="8" y="8" width="{ARK_W - 16}" height="{ARK_H - 16}" fill="none" stroke="#000" stroke-width="0.5"/>',
              f'<text x="14" y="18" font-size="5" font-weight="600">{tittel} – {escape(el.Name or "")}</text>',
              f'<text x="14" y="24" font-size="3">Sett ovenfra · 1:{sk} · {datetime.date.today().strftime("%d.%m.%Y")}</text>']
        farge = {"Veksling": "#d9b27a", "Randbord": "#d9b27a", "Gradsperre": "#c9a46a", "Mønebord": "#c9a46a", "Kilerennesperre": "#c9a46a"}
        for nv, pts, _l, _d in sorted(deler, key=lambda d_: 0 if d_[0] in ("Himlingslekt", "Lekt", "Sløyfe") else 1):
            hull = _konveks(pts)
            if len(hull) < 3:
                continue
            ps = " ".join(f"{P(x, y)[0]:.2f},{P(x, y)[1]:.2f}" for x, y in hull)
            if nv in ("Himlingslekt", "Lekt", "Sløyfe"):
                ut.append(f'<polygon points="{ps}" fill="none" stroke="#8a6d3b" stroke-width="0.2" stroke-dasharray="1,0.6"/>')
            else:
                ut.append(f'<polygon points="{ps}" fill="{farge.get(nv, "#e8cfa4")}" stroke="#000" stroke-width="0.25"/>')
        # målkjede på tvers av hovedbjelkene/sperrene (deres senter langs den retningen der de ligger tettest)
        hoved = [p for nv, p, _l, _d in deler if nv in ("Bjelke", "Sperre", "Overgurt")]
        if hoved:
            sx = [float(p[:, 0].max() - p[:, 0].min()) for p in hoved]
            sy = [float(p[:, 1].max() - p[:, 1].min()) for p in hoved]
            langs_y = np.median(sy) > np.median(sx)
            # bare delene som går i hovedretningen (ikke kortsperrer mot valmen)
            hoved = [p for p, a_, b_ in zip(hoved, sx, sy) if (b_ > a_) == langs_y]
            if langs_y:
                xs = sorted({round(float(p[:, 0].mean()), 3) for p in hoved})
                y = oy + 8
                kj = [x0_] + xs + [x1_]
                ut.append(_maalkjede([float(v) - float(x0_) for v in kj], lambda x, z: (ox + x * f, 0), y, f))
            else:
                ys = sorted({round(float(p[:, 1].mean()), 3) for p in hoved})
                # loddrett målkjede til venstre: bruk samme funksjon rotert
                kj = [0.0] + [float(v) - float(y0_) for v in ys] + [Hm]
                g = _maalkjede(kj, lambda x, z: (ox + x * f, 0), 0, f)
                ut.append(f'<g transform="translate({ox - 8:.2f},{oy:.2f}) rotate(-90) translate({-ox:.2f},0)">{g}</g>')
        rad = {}
        for nv, _p, ln, dim in deler:
            k = (nv, dim, round(ln * 1000))
            rad[k] = rad.get(k, 0) + 1
        tx, ty = 232.0, 32.0
        ut.append(f'<text x="{tx}" y="{ty}" font-size="3.2" font-weight="600">Kappliste</text>')
        ty += 5
        ut.append(f'<text x="{tx}" y="{ty}" font-size="2.4" fill="#555">Del</text><text x="{tx + 21}" y="{ty}" font-size="2.4" fill="#555">Dim.</text>'
                  f'<text x="{tx + 38}" y="{ty}" font-size="2.4" fill="#555" text-anchor="end">Lengde</text><text x="{tx + 46}" y="{ty}" font-size="2.4" fill="#555" text-anchor="end">Kapp</text>'
                  f'<text x="{tx + 54}" y="{ty}" font-size="2.4" fill="#555" text-anchor="end">Ant.</text>')
        for (nv, dim, ln), n in sorted(rad.items(), key=lambda x: (x[0][0], -x[0][2])):
            ty += 3.6
            if ty > ARK_H - 14:
                ut.append(f'<text x="{tx}" y="{ty}" font-size="2.4">…</text>')
                break
            dim_, _sep, vk_ = dim.partition(" ∠")
            ut.append(f'<text x="{tx}" y="{ty}" font-size="2.4">{escape(nv)}</text><text x="{tx + 21}" y="{ty}" font-size="2.4">{escape(dim_)}</text>'
                      f'<text x="{tx + 38}" y="{ty}" font-size="2.4" text-anchor="end">{ln}</text><text x="{tx + 46}" y="{ty}" font-size="2.4" text-anchor="end">{escape(vk_ or "–")}</text>'
                      f'<text x="{tx + 54}" y="{ty}" font-size="2.4" text-anchor="end">{n}</text>')
        ut.append(f'<text x="14" y="{ARK_H - 12}" font-size="2.4" fill="#555">Mål i mm til senter. Lengder er kappmål fra modellen. Dimensjoner er veiledende og skal kontrolleres av statiker.</text>')
        ut.append("</svg>")
        return {"svg": "".join(ut), "w": ARK_W, "h": ARK_H, "skala": sk}


class Montasjeplan:
    def montasjeplan(self):
        """Montasjeplan per etasje: veggelementene sett ovenfra med nummer, elementskjøter og en liste med lengde og vekt
        (rekkefølge og kranløft). A4 liggende, én side per etasje med elementer."""
        import ifcopenshell.util.element as uel
        elementer = self.elementliste()
        if not elementer:
            raise ValueError("Ingen vegger har stenderverk")
        per_vegg = {}
        for e in elementer:
            per_vegg.setdefault(e["id"], []).append(e)
        sider = []
        for et in self.f.by_type("IfcBuildingStorey"):
            vegger = [w for w in self.f.by_type("IfcWall") if w.GlobalId in per_vegg and (self._beholder(w) if hasattr(self, "_beholder") else None) == et]
            if not vegger:
                continue
            omriss = []
            for w in vegger:
                mf = self._mesh(w)
                if mf is None:
                    continue
                omriss.append((w, _konveks(np.unique(np.round(mf[0][:, :2], 4), axis=0))))
            if not omriss:
                continue
            allp = np.array([q for _w, h in omriss for q in h])
            x0_, y0_ = allp.min(0)
            x1_, y1_ = allp.max(0)
            Bm, Hm = float(x1_ - x0_), float(y1_ - y0_)
            sk = next((s for s in SKALAER if Bm * 1000 / s <= 190 + 1e-6 and Hm * 1000 / s <= 150 + 1e-6), 200)
            f = 1000.0 / sk
            ox, oy = 22.0, 34.0 + Hm * f

            def P(x, y):
                return ox + (x - x0_) * f, oy - (y - y0_) * f
            ut = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{ARK_W}mm" height="{ARK_H}mm" viewBox="0 0 {ARK_W} {ARK_H}" font-family="Inter, Arial, sans-serif">',
                  f'<rect x="0" y="0" width="{ARK_W}" height="{ARK_H}" fill="#fff"/>',
                  f'<rect x="8" y="8" width="{ARK_W - 16}" height="{ARK_H - 16}" fill="none" stroke="#000" stroke-width="0.5"/>',
                  f'<text x="14" y="18" font-size="5" font-weight="600">Montasjeplan – {escape(et.Name or "")}</text>',
                  f'<text x="14" y="24" font-size="3">Veggelementer sett ovenfra · 1:{sk} · {datetime.date.today().strftime("%d.%m.%Y")}</text>']
            merker = []
            for w, h in omriss:
                ps = " ".join(f"{P(x, y)[0]:.2f},{P(x, y)[1]:.2f}" for x, y in h)
                ut.append(f'<polygon points="{ps}" fill="#e8cfa4" stroke="#000" stroke-width="0.3"/>')
                ak = self._vegg_akse(w)
                if ak is None:
                    continue
                A, B, L = np.asarray(ak[0], float)[:2], np.asarray(ak[1], float)[:2], float(ak[2])
                X = (B - A) / max(L, 1e-9)
                N = np.array([-X[1], X[0]])
                mid = np.asarray(h, float).mean(0)
                skj = [x for x in ((self.stenderverk_data(w) or {}).get("skjoter") or []) if 0 < x < L]
                for s_ in skj:
                    q = A + X * s_ + N * float(((mid - A) @ N))
                    a_, b_ = P(*(q - N * 0.4)), P(*(q + N * 0.4))
                    ut.append(f'<line x1="{a_[0]:.2f}" y1="{a_[1]:.2f}" x2="{b_[0]:.2f}" y2="{b_[1]:.2f}" stroke="#c00" stroke-width="0.5"/>')
                gr = [0.0] + skj + [L]
                for e, (a, c) in zip(per_vegg[w.GlobalId], zip(gr, gr[1:])):
                    q = A + X * ((a + c) / 2) + N * float(((mid - A) @ N))
                    px, py = P(*q)
                    merker.append(f'<text x="{px:.2f}" y="{py + 1:.2f}" font-size="2.8" font-weight="600" text-anchor="middle" fill="#111" stroke="#fff" stroke-width="0.9" paint-order="stroke">{escape(e["nr"])}</text>')
            ut.extend(merker)
            liste = sorted((e for w in vegger for e in per_vegg[w.GlobalId]),
                           key=lambda e: (0, tuple(int(x) for x in e["nr"][1:].split("-"))) if all(x.isdigit() for x in e["nr"][1:].split("-")) else (1, e["nr"]))
            tx, ty = 222.0, 32.0
            ut.append(f'<text x="{tx}" y="{ty}" font-size="3.2" font-weight="600">Elementer</text>')
            ty += 5
            ut.append(f'<text x="{tx}" y="{ty}" font-size="2.4" fill="#555">Nr.</text><text x="{tx + 36}" y="{ty}" font-size="2.4" fill="#555" text-anchor="end">Lengde</text>'
                      f'<text x="{tx + 50}" y="{ty}" font-size="2.4" fill="#555" text-anchor="end">Høyde</text><text x="{tx + 64}" y="{ty}" font-size="2.4" fill="#555" text-anchor="end">Vekt kg</text>')
            for e in liste:
                ty += 3.6
                if ty > ARK_H - 18:
                    ut.append(f'<text x="{tx}" y="{ty}" font-size="2.4">…</text>')
                    break
                ut.append(f'<text x="{tx}" y="{ty}" font-size="2.4">{escape(e["nr"])}</text><text x="{tx + 36}" y="{ty}" font-size="2.4" text-anchor="end">{round(e["lengde"] * 1000)}</text>'
                          f'<text x="{tx + 50}" y="{ty}" font-size="2.4" text-anchor="end">{round(e["hoyde"] * 1000)}</text><text x="{tx + 64}" y="{ty}" font-size="2.4" text-anchor="end">{e["vekt"] or "–"}</text>')
            tung = max((e["vekt"] or 0) for e in liste)
            ut.append(f'<text x="{tx}" y="{min(ty + 7, ARK_H - 16):.2f}" font-size="2.8" font-weight="600">Tyngste element ca. {tung} kg</text>')
            ut.append(f'<text x="14" y="{ARK_H - 12}" font-size="2.4" fill="#555">Mål i mm. Vektene er anslag fra sjiktene i veggtypen – kontroller løfteutstyr og løftepunkter med leverandøren. Rød strek = elementskjøt.</text>')
            ut.append("</svg>")
            sider.append({"svg": "".join(ut), "w": ARK_W, "h": ARK_H, "etasje": et.Name or "", "skala": sk})
        if not sider:
            raise ValueError("Ingen vegger har stenderverk")
        return {"sider": sider}
