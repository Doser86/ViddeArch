# ViddeArch – hull i dekke og tak, toppkobling av vegger, merker og nummerering av dører og vinduer,
# renoveringsstatus (eksisterende, rives, ny), arealer etter NS 3940 (forenklet) og pipette.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import re

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl
import ifcopenshell.util.representation as urep

API = ifcopenshell.api.run

STATUS = {"NEW": "Ny", "EXISTING": "Eksisterende", "DEMOLISH": "Rives", "TEMPORARY": "Midlertidig"}


class Dokument:
    # ---------- hull ----------
    def hull(self, punkter, etasje_id):
        """Hull i dekket eller taket som ligger under punktene (f.eks. trappeåpning eller sjakt)."""
        punkter = self._sjekk_omriss(punkter, "Hullet", 0.0004)
        from shapely.geometry import Polygon
        poly = Polygon(punkter)
        if not poly.is_valid or poly.area < 1e-4:
            raise ValueError("Hullet må ha et areal")
        e = self.etasje(etasje_id)
        kandidater = []
        for el in list(self.alle("IfcSlab")) + list(self.alle("IfcRoof")):
            mh = self._mesh(el)
            if not mh:
                continue
            v, f = mh
            from shapely.geometry import MultiPoint
            fot = MultiPoint([tuple(q) for q in v[:, :2]]).convex_hull
            if fot.intersects(poly.centroid.buffer(0.01)):
                kandidater.append((el, float(v[:, 2].min()), float(v[:, 2].max())))
        if not kandidater:
            raise ValueError("Fant ingen dekke eller tak under hullet")
        kote = self.etasje_kote(e)
        # nærmest etasjens gulv først (dekket i etasjen), ellers det øverste under punktet
        el, zmin, zmax = min(kandidater, key=lambda k: abs(k[1] - kote))

        def fn():
            P = self.tilp
            sb = self._sb()
            o = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Hull")
            prof = sb.profile(sb.polyline([(P(x), P(y)) for x, y in list(poly.exterior.coords)[:-1]], closed=True))
            fast = sb.extrude(prof, magnitude=P(zmax - zmin + 0.2), position=(0.0, 0.0, P(-0.1)))
            API("geometry.assign_representation", self.f, product=o, representation=sb.get_representation(self.body, [fast]))
            self._plasser_si(o, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, zmin], [0, 0, 0, 1]], float))
            # hullet må plasseres i forhold til dekket: legg plasseringen relativt
            API("feature.add_feature", self.f, feature=o, element=el)
            return {"id": o.GlobalId, "i": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- toppkobling ----------
    def sett_toppkobling(self, ids, kobling=True):
        def fn():
            for gid in ids:
                self._pset(self.f.by_guid(gid), "ViddeArch_Topp", {"TilEtasjenOver": bool(kobling)})
            return {"antall": len(ids)}, set()
        return self.kjor(fn)[0]

    def _oppdater_toppkobling(self):
        """Vegger koblet til etasjen over får ny høyde når etasjehøyden endres."""
        berort = set()
        hoyde = {s["id"]: s["hoyde"] for s in self.etasjer()}
        for w in self.alle("IfcWall"):
            d = uel.get_pset(w, "ViddeArch_Topp") or {}
            if not d.get("TilEtasjenOver"):
                continue
            beh = self._beholder(w)
            if beh is None or beh.GlobalId not in hoyde:
                continue
            body = urep.get_representation(w, "Model", "Body", "MODEL_VIEW")
            for it in (body.Items if body else []):
                while it.is_a("IfcBooleanResult"):
                    it = it.FirstOperand
                if it.is_a("IfcExtrudedAreaSolid") and abs(it.Depth - self.tilp(hoyde[beh.GlobalId])) > 1e-6:
                    it.Depth = self.tilp(hoyde[beh.GlobalId])
                    berort.add(w.GlobalId)
        # dekket over stopper veggen (underkant dekke), så veggen ikke går inn i etasjeskillet
        if berort and hasattr(self, "tilpass_vegger_til_dekker"):
            berort |= self.tilpass_vegger_til_dekker([self.f.by_guid(g) for g in berort])
        return berort

    # ---------- merker ----------
    def nummerer(self, art="dor", prefiks=None, per_etasje=True, start=1, bare_uten=False):
        """Gir dører (D) eller vinduer (V) merker etasje for etasje, i leserekkefølge (ovenfra, venstre mot høyre)."""
        klasse = "IfcDoor" if art == "dor" else "IfcWindow"
        prefiks = prefiks if prefiks is not None else ("D" if art == "dor" else "V")

        def fn():
            berort = set()
            etasjer = self.etasjer()
            for i, s in enumerate(etasjer):
                e = self.etasje(s["id"])
                el = [x for x in uel.get_decomposition(e) if x.is_a(klasse)]
                pos = []
                for x in el:
                    m = upl.get_local_placement(x.ObjectPlacement)
                    pos.append((-round(m[1][3] * self.skala, 1), m[0][3] * self.skala, x))
                pos.sort(key=lambda q: (q[0], q[1]))
                n = start if per_etasje or i == 0 else n
                for _, _, x in pos:
                    if bare_uten and x.Tag:
                        continue
                    x.Tag = f"{prefiks}{i + 1}{n:02d}" if per_etasje else f"{prefiks}{n:02d}"
                    n += 1
                    berort.add(x.GlobalId)
            return {"antall": len(berort)}, berort
        return self.kjor(fn)[0]

    def _merke_plan(self, el):
        """Merket (Tag) til dør eller vindu skrives ved åpningen, vinduer på utsiden og dører på innsiden."""
        if not el.Tag:
            return []
        B = self.tilm(el.OverallWidth) if el.OverallWidth else 0.9
        m = upl.get_local_placement(el.ObjectPlacement).copy()
        m[:3, 3] *= self.skala
        T = self._vert_tykkelse(el)
        # lokal -y er siden vinduet åpnes mot (utsiden for yttervegger); dørmerket legges på motsatt side av slagbuen
        y = -0.32 if el.is_a("IfcWindow") else T + 0.32
        p = tuple((m @ np.array([B / 2, y, 0, 1.0]))[:2])
        return [{"t": "tekst", "p": p, "tekst": el.Tag, "h": 2.2, "lag": "tekst", "ramme": True, "el": el.GlobalId}]

    def _hull_plan(self, elementer):
        """Hull i dekker vises med omriss og kryss, som vanlig i norske planer."""
        from shapely.geometry import MultiPoint
        prim = []
        for d in elementer:
            if not (d.is_a("IfcSlab") or d.is_a("IfcRoof")):
                continue
            for rel in getattr(d, "HasOpenings", []) or []:
                o = rel.RelatedOpeningElement
                mh = self._mesh(o)
                if not mh:
                    continue
                fot = MultiPoint([tuple(q) for q in mh[0][:, :2]]).convex_hull
                if fot.geom_type != "Polygon":
                    continue
                c = list(fot.exterior.coords)
                for a, b in zip(c, c[1:]):
                    prim.append({"t": "linje", "a": a, "b": b, "lag": "projeksjon", "el": d.GlobalId})
                x0, y0, x1, y1 = fot.bounds
                if len(c) == 5:
                    prim.append({"t": "linje", "a": c[0], "b": c[2], "lag": "projeksjon", "el": d.GlobalId})
                    prim.append({"t": "linje", "a": c[1], "b": c[3], "lag": "projeksjon", "el": d.GlobalId})
                else:
                    prim.append({"t": "linje", "a": (x0, y0), "b": (x1, y1), "lag": "projeksjon", "el": d.GlobalId})
                    prim.append({"t": "linje", "a": (x0, y1), "b": (x1, y0), "lag": "projeksjon", "el": d.GlobalId})
        return prim

    def _vert_tykkelse(self, el):
        try:
            o = el.FillsVoids[0].RelatingOpeningElement
            vert = o.VoidsElements[0].RelatingBuildingElement
            mat = uel.get_material(vert, should_skip_usage=True)
            if mat is not None and mat.is_a("IfcMaterialLayerSet"):
                return self.tilm(sum(l.LayerThickness or 0 for l in mat.MaterialLayers))
        except Exception:
            pass
        return 0.2

    # ---------- renovering ----------
    def _status_pset(self, el):
        navn = "Pset_" + el.is_a()[3:].replace("StandardCase", "") + "Common"
        return navn

    def status_for(self, el):
        for navn, d in (uel.get_psets(el) or {}).items():
            if navn.endswith("Common") and d.get("Status"):
                return str(d["Status"])
        # dører og vinduer følger veggen de sitter i når de ikke har egen status
        if el.is_a("IfcDoor") or el.is_a("IfcWindow"):
            try:
                return self.status_for(el.FillsVoids[0].RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement)
            except Exception:
                pass
        return ""

    def sett_status(self, ids, status):
        if status not in STATUS and status != "":
            raise ValueError("Ukjent status")

        def fn():
            for gid in ids:
                el = self.f.by_guid(gid)
                navn = self._status_pset(el)
                d = uel.get_pset(el, navn, should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=el, name=navn)
                API("pset.edit_pset", self.f, pset=ps, properties={"Status": status or None})
            return {"antall": len(ids)}, set(ids)
        return self.kjor(fn)[0]

    def _renover_prim(self, prim, filt):
        """Tegnestil for renovering: eksisterende i grått, rives stiplet uten fyll, nytt som vanlig.
        filt: alle | eksisterende (før) | ny (etter, uten det som rives) | fase:<nr>:<filter>."""
        if not filt:
            return prim
        if str(filt).startswith("fase:") and hasattr(self, "_fase_prim"):
            return self._fase_prim(prim, str(filt))
        cache = {}

        def st(gid):
            if gid not in cache:
                try:
                    cache[gid] = self.status_for(self.f.by_guid(gid))
                except Exception:
                    cache[gid] = ""
            return cache[gid]
        ut = []
        for p in prim:
            gid = p.get("el")
            s = st(gid) if gid else ""
            if filt == "eksisterende" and s in ("NEW", ""):
                continue
            if filt == "ny" and s == "DEMOLISH":
                continue
            if p["t"] == "linje" and gid and s == "DEMOLISH":
                p = {**p, "stiplet": True}
            if p["t"] == "flate" and gid:
                if s == "EXISTING":
                    p = {**p, "fyll": "#c9ccd4"}
                elif s == "DEMOLISH":
                    p = {**p, "fyll": None, "stiplet": True}
            ut.append(p)
        return ut

    # ---------- NS 3940 ----------
    def arealer(self):
        """BTA, BRA og BYA per etasje, forenklet etter NS 3940: BTA = innenfor ytterveggenes utside,
        BRA = innenfor ytterveggenes innside. Deler ikke opp i BRA-i, BRA-e og BRA-b."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        rader = []
        bya = None
        try:
            und = self._takundersider()
        except Exception:
            und = None
        for s in self.etasjer():
            e = self.etasje(s["id"])
            vegger = [x for x in uel.get_decomposition(e) if x.is_a("IfcWall")]
            # areal med lav himlingshøyde (under skrått tak) i etasjens rom: trekkes fra BRA og BTA (NS 3940 måleverdighet)
            alh, bra_rom = 0.0, 0.0
            for r_ in [x for x in uel.get_decomposition(e) if x.is_a("IfcSpace")]:
                try:
                    m_ = self.maleverdig(r_, und)
                except Exception:
                    m_ = None
                if m_:
                    alh += m_["ALH"]
                    bra_rom += m_["BRA"]
            if not vegger:
                if bra_rom > 0:
                    rader.append({"etasje": s["navn"], "id": s["id"], "BTA": bra_rom, "BRA": bra_rom, "ALH": alh, "kilde": "rom"})
                continue
            nett = self._nett(vegger)
            polys = []
            ute = []
            for _, (klasse, v, f, el) in nett.items():
                if len(f) == 0:
                    continue
                # snitt høyt oppe i veggen, så åpningene ikke deler den opp
                z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
                biter = []
                for fr in (0.5, 0.9, 0.97):
                    seg = self._kuttsegmenter(v, f, np.array([0, 0, 1.0]), z0 + fr * (z1 - z0))
                    q = self._polygoner([(a[:2], b[:2]) for a, b in seg])
                    if q is not None and not q.is_empty:
                        biter.append(q)
                if not biter:
                    continue
                p = unary_union(biter)
                polys.append(p)
                d = uel.get_pset(el, "Pset_WallCommon") or {}
                if d.get("IsExternal"):
                    ute.append(p)
            if not polys:
                continue
            alle = unary_union(polys).buffer(0.01).buffer(-0.01)
            deler = getattr(alle, "geoms", [alle])
            ytre = unary_union([Polygon(g.exterior) for g in deler])
            # uten IsExternal: veggene på ytterkanten regnes som yttervegger
            if not ute:
                rand = ytre.exterior if hasattr(ytre, "exterior") else None
                ute = [p for p in polys if rand is not None and p.distance(rand) < 0.01]
            bta = float(ytre.area)
            bra = float(ytre.difference(unary_union(ute)).area) if ute else bta
            bra, bta = max(0.0, bra - alh), max(0.0, bta - alh)
            rader.append({"etasje": s["navn"], "id": s["id"], "BTA": bta, "BRA": bra, "ALH": alh, "kilde": "beregnet"})
            if s["kote"] <= 0.5:
                bya = max(bya or 0.0, bta)
        return {"rader": rader, "sum": {"BTA": sum(r["BTA"] for r in rader), "BRA": sum(r["BRA"] for r in rader)}, "BYA": bya,
                "merknad": "Etter NS 3940: målt fra veggenes plansnitt. Areal under skrått tak med fri høyde under 1,9 m (mer enn 0,6 m utenfor 1,9 m-linjen) "
                            "er trukket fra og vist som ALH. Ingen fradrag for sjakter."}

    # ---------- pipette ----------
    def pipette(self, gid):
        """Henter innstillingene til en del, så neste del kan tegnes likt."""
        el = self.f.by_guid(gid)
        t = uel.get_type(el)
        ut = {"klasse": el.is_a(), "type": t.GlobalId if t else None}
        if el.is_a("IfcWall"):
            ut["verktoy"] = "vegg"
            ut["hoyde"] = self._vegg_hoyde(el)
            u = next((r.RelatingMaterial for r in el.HasAssociations or [] if r.is_a("IfcRelAssociatesMaterial") and r.RelatingMaterial.is_a("IfcMaterialLayerSetUsage")), None)
            if u is not None:
                T = sum(l.LayerThickness or 0 for l in u.ForLayerSet.MaterialLayers)
                off = u.OffsetFromReferenceLine or 0
                ut["ref"] = "senter" if abs(off + T / 2) < 1e-6 else "inne" if abs(off + T) < 1e-6 else "ute"
        elif el.is_a("IfcDoor") or el.is_a("IfcWindow"):
            ut["verktoy"] = "dor" if el.is_a("IfcDoor") else "vindu"
            ut["bredde"] = self.tilm(el.OverallWidth) if el.OverallWidth else None
            ut["hoyde"] = self.tilm(el.OverallHeight) if el.OverallHeight else None
        elif el.is_a("IfcSlab"):
            ut["verktoy"] = "dekke"
        elif el.is_a("IfcStair"):
            ut["verktoy"] = "trapp"
            d = uel.get_pset(el, "ViddeArch_Trapp") or {}
            ut["bredde"] = d.get("Bredde")
            n = len((d.get("Punkter") or "").split(";"))
            ut["form"] = {3: "L", 4: "U"}.get(n, "rett")
        else:
            d = uel.get_pset(el, "ViddeArch_Objekt") or {}
            if d.get("Bibliotek"):
                ut["verktoy"] = "objekt"
                ut["objekt"] = d["Bibliotek"]
        return ut

    def samme_type(self, gid):
        """Alle deler med samme type (eller samme klasse når delen ikke har type)."""
        el = self.f.by_guid(gid)
        t = uel.get_type(el)
        if t is not None:
            return {"ids": [x.GlobalId for x in uel.get_types(t)]}
        return {"ids": [x.GlobalId for x in self.f.by_type(el.is_a()) if getattr(x, "Representation", None)]}


class Tilgjengelighet:
    def sjekk_soner(self):
        """Sjekker at hver tilgjengelighetssone (snusirkel, snurektangel, fri plass) er fri for vegger, søyler og innredning
        fra gulvet og opp til 0,25 m under den laveste delen som henger over (TEK17-veiledningen tillater f.eks. servant over sonen,
        så bare deler som står på gulvet regnes som hinder). Gir én rad per sone med det som stikker inn."""
        from shapely.geometry import Point, Polygon, MultiPoint
        ut = []
        for s in self.etasjer():
            e = self.etasje(s["id"])
            kote = s["kote"]
            deler = [x for x in uel.get_decomposition(e) if x.is_a("IfcProduct") and getattr(x, "Representation", None)
                     and not x.is_a("IfcSpace") and not x.is_a("IfcAnnotation") and not x.is_a("IfcOpeningElement")
                     and not x.is_a("IfcSlab") and not x.is_a("IfcCovering") and not x.is_a("IfcDoor")]
            nett = self._nett(deler)
            hinder = []
            for _, (klasse, v, f, el) in nett.items():
                if len(f) == 0:
                    continue
                # bare det som står på gulvet (eller under knehøyde): servant og overskap henger over sonen
                lav = v[v[:, 2] < kote + 0.25]
                if len(lav) < 3:
                    continue
                fot = MultiPoint([tuple(q) for q in lav[:, :2]]).convex_hull
                if fot.area > 1e-6:
                    hinder.append((el, fot))
            for a in self.annotasjoner(s["id"]):
                if a["art"] != "sone":
                    continue
                pts = a["punkter"]
                tekst = a["tekst"]
                if tekst.startswith("Ø"):
                    sone = Point(pts[0]).buffer(float(tekst[1:]) / 2000.0, 64)
                elif len(pts) >= 3:
                    sone = Polygon(pts)
                elif len(pts) == 2:
                    (x0, y0), (x1, y1) = pts
                    sone = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
                else:
                    continue
                inne = []
                for el, fot in hinder:
                    ov = fot.intersection(sone).area
                    if ov > 0.0005:
                        inne.append({"id": el.GlobalId, "navn": el.Name or el.is_a(), "areal": ov})
                ut.append({"id": a["id"], "etasje": s["navn"], "sone": tekst, "ok": not inne, "hinder": inne})
        return {"soner": ut}


class Planvisning:
    def planvisning(self, etasje_id, kutt=1.2, sjikt=True):
        """Plantegningen slik den ser ut på arket, til visning i tegneflaten: kuttede deler fylt, dørslag, trappesymboler,
        merker og hull. Mål, tekst og romnavn tegnes allerede av tegneflaten selv og tas ikke med."""
        t = self._tegn_plan(etasje_id, kutt, automaal=False, uten_anno=True, sjikt=sjikt)
        # situasjonen (eiendomsgrense, nabobygg, vei) vises i laveste etasje, så den kan tegnes og kontrolleres der
        try:
            if self.etasjer() and self.etasjer()[0]["id"] == etasje_id:
                t = {**t, "prim": t["prim"] + [p for p in self._tegn_situasjon()["prim"] if not p.get("fotavtrykk") and not p.get("fall") and (p.get("t") in ("linje", "sirkel") or (p.get("t") == "flate" and p.get("lag") == "projeksjon"))]}
        except Exception:
            pass
        # sonegrenser vises stiplet på skjermen
        try:
            sg = []
            for _el, ls in self._sonegrenser(self.etasje(etasje_id)):
                c = list(ls.coords)
                sg += [{"t": "linje", "a": c[i], "b": c[i + 1], "lag": "sone", "stiplet": True} for i in range(len(c) - 1)]
            if sg:
                t = {**t, "prim": t["prim"] + sg}
        except Exception:
            pass
        return self._pakk_planvisning(t["prim"])

    def _pakk_planvisning(self, prim):
        """Pakker tegningsprimitiver til tegneflaten: linjer samlet per lag, flater og tekster."""
        linjer = {}
        flater, tekster = [], []

        def legg(lag, stiplet, pts):
            k = f"{lag}|{1 if stiplet else 0}"
            ut = linjer.setdefault(k, [])
            for a, b in zip(pts, pts[1:]):
                ut += [round(float(a[0]), 4), round(float(a[1]), 4), round(float(b[0]), 4), round(float(b[1]), 4)]
        try:
            regler = [r for r in self._grafikk()["regler"] if r.get("aktiv", True)]
        except Exception:
            regler = []
        overst = {}
        for p in prim:
            lag = p.get("lag") or "projeksjon"
            st = bool(p.get("stiplet") or p.get("strekprikk"))
            if p["t"] == "flate" and regler and p.get("el"):
                if p["el"] not in overst:
                    overst[p["el"]] = self.overstyring_for(p["el"], regler)
                if overst[p["el"]]:
                    p = {**p, "fyll": overst[p["el"]]}
            if p["t"] == "flate":
                flater.append({"ytre": [[round(x, 4), round(y, 4)] for x, y in p["ytre"]], "hull": [[[round(x, 4), round(y, 4)] for x, y in h] for h in p.get("hull") or []],
                               "fyll": p.get("fyll"), "lag": lag, "el": p.get("el"), "stiplet": st})
            elif p["t"] == "linje":
                legg(lag, st, [p["a"], p["b"]])
            elif p["t"] == "sirkel":
                c, r = p["p"], p["r"]
                legg(lag, st, [(c[0] + r * math.cos(i * math.pi / 24), c[1] + r * math.sin(i * math.pi / 24)) for i in range(49)])
            elif p["t"] == "bue3":
                a, m, b = [np.array(q, float) for q in p["p"]]
                k = 2 * m - (a + b) / 2
                legg(lag, st, [tuple((1 - s) ** 2 * a + 2 * (1 - s) * s * k + s * s * b) for s in np.linspace(0, 1, 17)])
            elif p["t"] == "bue":
                c, r = p["p"], p["r"]
                v0, v1 = math.radians(p.get("fra", 0)), math.radians(p.get("til", 180))
                legg(lag, st, [(c[0] + r * math.cos(v0 + (v1 - v0) * i / 24), c[1] + r * math.sin(v0 + (v1 - v0) * i / 24)) for i in range(25)])
            elif p["t"] == "tekst":
                tekster.append({"p": [float(p["p"][0]), float(p["p"][1])], "tekst": str(p["tekst"]), "ramme": bool(p.get("ramme")), "vinkel": float(p.get("vinkel", 0) or 0)})
        return {"linjer": linjer, "flater": flater, "tekster": tekster}


class Sproyte:
    def sproyte(self, kilde, mal_ids):
        """Sprøyten: overfører typen og de viktigste innstillingene fra kilden til de valgte
        delene av samme slag – veggtype og høyde, dør-/vindustype og mål, dekke-/tak-/himlingstype."""
        k = self.f.by_guid(kilde)
        t = uel.get_type(k)
        mal = []
        for g in mal_ids:
            if g == kilde:
                continue
            try:
                el = self.f.by_guid(g)
            except RuntimeError:
                continue
            if el.is_a() == k.is_a():
                mal.append(el)
        if not mal:
            raise ValueError("Velg delene som skal få innstillingene først, så klikk delen du henter fra (samme slag del)")

        def fn():
            berort = set()
            if t is not None:
                try:
                    r = self.bytt_type([m.GlobalId for m in mal], t.GlobalId)
                    berort |= set(r[1]) if isinstance(r, tuple) else set()
                except ValueError:
                    pass
            if k.is_a("IfcWall"):
                h = self._vegg_hoyde(k)
                for m in mal:
                    try:
                        r = self.sett_vegghoyde(m.GlobalId, h) if hasattr(self, "sett_vegghoyde") else None
                        if isinstance(r, tuple):
                            berort |= set(r[1])
                    except Exception:
                        pass
            if k.is_a("IfcDoor") or k.is_a("IfcWindow"):
                b, h = self.tilm(k.OverallWidth) if k.OverallWidth else None, self.tilm(k.OverallHeight) if k.OverallHeight else None
                for m in mal:
                    try:
                        r = self.endre_aapning(m.GlobalId, bredde=b, hoyde=h)
                        if isinstance(r, tuple):
                            berort |= set(r[1])
                    except Exception:
                        pass
            berort |= {m.GlobalId for m in mal}
            return {"endret": len(mal)}, berort
        return self.kjor(fn)
