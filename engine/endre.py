import math
# ViddeArch – endre deler etter at de er plassert: bytte type (vegg, dekke, himling, dør, vindu) og endre mål på dører og
# vinduer (bredde, høyde, brystning, slagretning). Som i ArchiCAD: velg delen og endre i infoboksen.
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
TYPEKLASSE = {"IfcWall": "IfcWallType", "IfcWallStandardCase": "IfcWallType", "IfcSlab": "IfcSlabType", "IfcCovering": "IfcCoveringType",
              "IfcDoor": "IfcDoorType", "IfcWindow": "IfcWindowType", "IfcColumn": "IfcColumnType", "IfcBeam": "IfcBeamType"}


class Endre:
    def typer_for(self, gid):
        """Typene som kan velges for delen (samme typeklasse)."""
        el = self.f.by_guid(gid)
        tk = TYPEKLASSE.get(el.is_a())
        if not tk:
            return {"typer": [], "aktiv": None}
        t = uel.get_type(el)
        return {"typer": [{"id": x.GlobalId, "navn": x.Name or ""} for x in self.f.by_type(tk)], "aktiv": t.GlobalId if t else None}

    def bytt_type(self, ids, type_id):
        try:
            ny = self.f.by_guid(type_id)
        except RuntimeError:
            raise ValueError("Typen finnes ikke i prosjektet lenger")
        deler = []
        for gid in ids:
            try:
                el = self.f.by_guid(gid)
            except RuntimeError:
                continue
            if TYPEKLASSE.get(el.is_a()) != ny.is_a():
                raise ValueError("Typen passer ikke til delen (f.eks. en dekketype på en vegg)")
            deler.append(el)
        if not deler:
            raise ValueError("Delen finnes ikke lenger")

        def fn():
            berort = set()
            for el in deler:
                gammel_tykk = None
                if el.is_a("IfcSlab") or el.is_a("IfcCovering"):
                    info = self._omriss_info(el) if hasattr(self, "_omriss_info") else None
                    gammel_tykk = float(info[0].Depth) if info else None
                API("type.assign_type", self.f, related_objects=[el], relating_type=ny)
                if el.is_a("IfcWall"):
                    # lagene følger den nye typen; veggen bygges på nytt med ny tykkelse
                    self._regenerer_vegg(el)
                    for rel in getattr(el, "HasOpenings", []) or []:
                        for fr in rel.RelatedOpeningElement.HasFillings or []:
                            berort.add(fr.RelatedBuildingElement.GlobalId)
                elif gammel_tykk is not None:
                    tykk = self.type_tykkelse(ny)
                    if tykk:
                        info = self._omriss_info(el)
                        solid = info[0]
                        ny_d = self.tilp(tykk)
                        # dekket: overkant står fast (ferdig gulv), så underkanten flyttes; himling: underkant står fast
                        m = upl.get_local_placement(el.ObjectPlacement).copy()
                        if el.is_a("IfcSlab"):
                            m[2][3] += gammel_tykk - ny_d
                        solid.Depth = ny_d
                        API("geometry.edit_object_placement", self.f, product=el, matrix=m, is_si=False)
                berort.add(el.GlobalId)
            return {"antall": len(deler), "type": ny.Name}, berort
        return self.kjor(fn)

    def _aapning_data(self, el):
        ap = el.FillsVoids[0].RelatingOpeningElement if getattr(el, "FillsVoids", None) else None
        vegg = ap.VoidsElements[0].RelatingBuildingElement if ap is not None and ap.VoidsElements else None
        if vegg is None:
            raise ValueError("Fant ikke veggen døren eller vinduet sitter i")
        vm = upl.get_local_placement(vegg.ObjectPlacement)
        am = upl.get_local_placement(ap.ObjectPlacement)
        lok = np.linalg.inv(vm) @ am
        s = 1.0 / self.tilp(1.0)
        bredde = float(el.OverallWidth or 0) * s
        hoyde = float(el.OverallHeight or 0) * s
        bue = uel.get_pset(vegg, "ViddeArch_Bue") or {}
        if bue.get("Senter"):
            # buet vegg: avstanden langs buen (på ytterlivet) til senter av åpningen
            cx, cy = map(float, str(bue["Senter"]).split(","))
            a0, a1 = float(bue["Fra"]), float(bue["Til"])
            ret = 1.0 if a1 > a0 else -1.0
            T = self._vegg_tykkelse(vegg) or 0.2
            r0 = float(bue["Radius"]) - ret * {"ute": 0.0, "senter": -T / 2, "inne": -T}.get(bue.get("Ref") or "ute", 0.0)
            bw = bredde
            m = am[:3, 3] * self.skala + am[:3, 0] * (bw / 2)
            ang = math.atan2(m[1] - cy, m[0] - cx)
            da = ((ang - a0) * ret) % (2 * math.pi)
            return vegg, da * r0, bredde, hoyde, float(lok[2][3]) * s
        venstre = float(lok[0][3]) * s
        brystning = float(lok[2][3]) * s
        return vegg, venstre + bredde / 2, bredde, hoyde, brystning

    def _er_speilet(self, el, vegg):
        """Døren slår til den andre siden når x-aksen dens peker motsatt av veggens (snudd 180° ved innsetting)."""
        try:
            em = upl.get_local_placement(el.ObjectPlacement)
            vm = upl.get_local_placement(vegg.ObjectPlacement)
            return float(em[:3, 0] @ vm[:3, 0]) < 0
        except Exception:
            return False

    def endre_aapning(self, gid, bredde=None, hoyde=None, brystning=None, slag=None, avstand=None, sprosser=None, foring=None, terskel=None, speil_ny=None, apen=None, omramming=None):
        """Endrer mål og slagretning på en dør eller et vindu. Delen bygges på nytt på samme sted med samme egenskaper."""
        el = self.f.by_guid(gid)
        if not (el.is_a("IfcDoor") or el.is_a("IfcWindow")):
            raise ValueError("Bare dører og vinduer kan endres her")
        vegg, midt, b0, h0, br0 = self._aapning_data(el)
        dor = el.is_a("IfcDoor")
        b = float(bredde) if bredde is not None else b0
        h = float(hoyde) if hoyde is not None else h0
        br = 0.0 if dor else (float(brystning) if brystning is not None else br0)
        if b < 0.3 or h < 0.3:
            raise ValueError("Åpningen er for liten (minst 300 × 300 mm)")
        a = self._vegg_akse(vegg)
        if a and b > a[2] - 0.01:
            raise ValueError("Åpningen er bredere enn veggen")
        vh = self._vegg_hoyde(vegg)
        if vh and br + h > vh + 1e-6:
            raise ValueError("Åpningen går over toppen av veggen – senk høyden eller brystningen")
        t = uel.get_type(el)
        ps = uel.get_psets(el) or {}
        felles = {k: v for k, v in (ps.get("Pset_DoorCommon" if dor else "Pset_WindowCommon") or {}).items() if k != "id"}
        egen_ps = {k: v for k, v in (ps.get("ViddeArch_Aapning") or {}).items() if k != "id"}
        egen = {"plassering": egen_ps.get("Plassering", "senter"), "brannklasse": felles.get("FireRating"), "lydklasse": felles.get("AcousticRating"),
                "uverdi": felles.get("ThermalTransmittance"), "ute": felles.get("IsExternal"), "tilgjengelig": felles.get("HandicapAccessible"),
                "felt": getattr(el, "PartitioningType", None), "apning": egen_ps.get("Apning"), "terskel": terskel if terskel is not None else egen_ps.get("Terskel"),
                "sprosser": sprosser if sprosser is not None else egen_ps.get("Sprosser"),
                "foring": foring if foring is not None else egen_ps.get("Foring", True),
                "apen": apen if apen is not None else egen_ps.get("Apen"), "hengsel": egen_ps.get("Hengsel"),
                "omramming": omramming if omramming is not None else egen_ps.get("Omramming")}
        speil = self._er_speilet(el, vegg) if speil_ny is None else bool(speil_ny)
        slag = slag or getattr(el, "OperationType", None) or "SINGLE_SWING_LEFT"
        merke, navn = el.Tag, el.Name
        mid = float(avstand) if avstand is not None else midt
        # egenskaper som ikke bygges på nytt (farger, designalternativ, renovering, egne felt) følger med den nye delen
        gamle_ps = {k: {x: y for x, y in v.items() if x != "id"} for k, v in (uel.get_psets(el, psets_only=True) or {}).items()}

        def fn():
            _r, b1 = self.slett([gid])
            res, b2 = self.aapning(vegg.GlobalId, mid, b, h, br, "dor" if dor else "vindu", t.GlobalId if t else None, slag, speil, egen)
            ny = self.f.by_guid(res["id"])
            ny.Tag, ny.Name = merke, navn or ny.Name
            nye_ps = uel.get_psets(ny, psets_only=True) or {}
            for k, v in gamle_ps.items():
                if k not in nye_ps and v:
                    try:
                        self._pset(ny, k, v)
                    except Exception:
                        pass
            return res, set(b1) | set(b2)
        return self.kjor(fn)


SIDEBYTTE = {"SINGLE_SWING_LEFT": "SINGLE_SWING_RIGHT", "SINGLE_SWING_RIGHT": "SINGLE_SWING_LEFT",
             "DOUBLE_SWING_LEFT": "DOUBLE_SWING_RIGHT", "DOUBLE_SWING_RIGHT": "DOUBLE_SWING_LEFT",
             "SLIDING_TO_LEFT": "SLIDING_TO_RIGHT", "SLIDING_TO_RIGHT": "SLIDING_TO_LEFT"}


class SnuAapning:
    def slaar_inn_ut(self, el):
        """«inn» eller «ut» for en dør i en yttervegg (bladet slår mot siden innenfor ytterveggene), ellers None."""
        try:
            from shapely.geometry import Point, Polygon
            B = self.tilm(el.OverallWidth) if el.OverallWidth else 0.9
            m = upl.get_local_placement(el.ObjectPlacement).copy()
            m[:3, 3] *= self.skala
            pkt = lambda x, y: (m @ np.array([x, y, 0, 1.0]))[:2]
            beh = self._beholder(el)
            vegger = self._veggomriss(beh) if beh is not None else None
            if vegger is None or vegger.is_empty:
                return None
            konv = [Polygon(g.exterior) for g in getattr(vegger, "geoms", [vegger]) if g.geom_type == "Polygon"]
            bl, mot = pkt(B / 2, -0.9), pkt(B / 2, 0.9)
            a = any(k.contains(Point(*bl)) for k in konv)
            b = any(k.contains(Point(*mot)) for k in konv)
            if a == b:
                return None  # innervegg: begge sider er inne
            return "inn" if a else "ut"
        except Exception:
            return None

    def snu_aapninger(self, ids, hva="inn_ut"):
        """Snur dører og vinduer som i ArchiCAD. hva = 'inn_ut': slår til den andre siden av veggen;
        'venstre_hoyre': hengslene på den andre siden (slagretning speiles)."""
        if hva not in ("inn_ut", "venstre_hoyre"):
            raise ValueError("Ukjent måte å snu på")
        deler = [self.f.by_guid(g) for g in ids or []]
        deler = [d for d in deler if d.is_a("IfcDoor") or d.is_a("IfcWindow")]
        if not deler:
            raise ValueError("Velg dørene eller vinduene som skal snus")

        def fn():
            berort = set()
            nye = []
            for el in deler:
                if hva == "inn_ut":
                    vegg = self._aapning_data(el)[0]
                    res, b = self.endre_aapning(el.GlobalId, speil_ny=not self._er_speilet(el, vegg))
                elif el.is_a("IfcDoor"):
                    gammel = getattr(el, "OperationType", None) or "SINGLE_SWING_LEFT"
                    ny = SIDEBYTTE.get(gammel)
                    if ny is None:
                        continue  # dobbeltdører er like på begge sider
                    res, b = self.endre_aapning(el.GlobalId, slag=ny)
                else:
                    d = uel.get_pset(el, "ViddeArch_Aapning") or {}
                    hs = "hoyre" if d.get("Hengsel", "venstre") == "venstre" else "venstre"
                    self._pset(el, "ViddeArch_Aapning", {"Hengsel": hs})
                    res, b = {"id": el.GlobalId}, {el.GlobalId}
                nye.append(res["id"])
                berort |= set(b)
            return {"ids": nye, "antall": len(nye)}, berort
        return self.kjor(fn)


class EndreTak:
    def tak_data(self, el):
        d = uel.get_pset(el, "ViddeArch_Tak") or {}
        if not d.get("Omriss"):
            return None
        pts = [list(map(float, q.split(","))) for q in d["Omriss"].split(";") if q]
        beh = uel.get_container(el)
        return {"taktype": d.get("Taktype", "saltak"), "vinkel": float(d.get("Vinkel", 30)), "tykkelse": float(d.get("Tykkelse", 0.3)),
                "utstikk": float(d.get("Utstikk", 0.5)), "fot": d.get("Fot"), "punkter": pts, "etasje": beh.GlobalId if beh else None,
                "gavler": [int(x) for x in str(d.get("Gavler") or "").split(",") if x.strip().lstrip("-").isdigit()],
                "vinkler": {int(k): float(v) for k, v in (q.split(":") for q in str(d.get("Vinkler") or "").split(",") if ":" in q)}}

    def endre_tak(self, gid, **endring):
        """Bygger taket på nytt med nye innstillinger (taktype, vinkel, tykkelse, utstikk, fot eller omriss) – ett angre-steg."""
        el = self.f.by_guid(gid)
        d = self.tak_data(el)
        if d is None:
            raise ValueError("Dette taket ble laget i en eldre versjon og kan ikke endres; tegn det på nytt")
        for k, v in endring.items():
            if v is not None:
                d[k] = v
        if not d["etasje"]:
            raise ValueError("Fant ikke etasjen taket står i")
        if not (0 <= float(d["vinkel"]) < 80):
            raise ValueError("Takvinkelen må være mellom 0 og 80 grader")
        if float(d["tykkelse"]) <= 0:
            raise ValueError("Taket må ha en tykkelse over 0")

        renne = self.takrenne_data(el) if hasattr(self, "takrenne_data") else None
        sol = self.solcelle_data(el) if hasattr(self, "solcelle_data") else None
        att = self.attikk_data(el) if hasattr(self, "attikk_data") else None
        kb = self.kantbord_data(el) if hasattr(self, "kantbord_data") else None
        tu = self.takutstyr_data(el) if hasattr(self, "takutstyr_data") else {}
        sp = self.sperre_data(el) if hasattr(self, "sperre_data") else None
        lk = self.lekter_data(el) if hasattr(self, "lekter_data") else None
        ts = self.takstol_data(el) if hasattr(self, "takstol_data") else None
        sp_av = bool((uel.get_pset(el, "ViddeArch_Sperrer") or {}).get("Av"))
        lk_av = bool((uel.get_pset(el, "ViddeArch_Lekter") or {}).get("Av"))
        typ = uel.get_type(el)  # taktypen (sjiktene) skal følge med når taket bygges på nytt
        # veggene som er ført opp til dette taket, følger med når taket endres
        beh_ = uel.get_container(el)
        tilpassede = []
        for w in self.f.by_type("IfcWall"):
            tp = (uel.get_pset(w, "ViddeArch_TilpassTak") or {}).get("Tak")
            if tp == gid:
                tilpassede.append(w.GlobalId)
            elif tp is None and uel.get_container(w) == beh_:
                b_ = next((r for r in (w.Representation.Representations if w.Representation else []) if r.RepresentationIdentifier == "Body"), None)
                if b_ is not None and b_.RepresentationType == "Clipping":
                    tilpassede.append(w.GlobalId)  # tilpasset i en eldre versjon (uten merke)

        def fn():
            b0 = set(self._fjern_takrenner(el)) if renne else set()
            if sol:
                b0 |= set(self._fjern_solceller(el))
            if att:
                b0 |= set(self._fjern_attikk(el))
            if kb:
                b0 |= set(self._fjern_kantbord(el))
            _r, b1 = self.slett([gid])
            res, b2 = self.tak(d["punkter"], d["etasje"], d["taktype"], float(d["vinkel"]), float(d["tykkelse"]), float(d["utstikk"]), d["fot"], d.get("gavler"), d.get("vinkler"))
            if typ is not None:
                ny = self.f.by_guid(res["id"])
                API("type.assign_type", self.f, related_objects=[ny], relating_type=typ)
                if uel.get_material(typ) is not None:
                    try:
                        API("material.unassign_material", self.f, products=[ny])
                    except Exception:
                        pass
            if renne:
                try:
                    _r3, b3 = self.takrenner(res["id"], renne["diameter"], renne["nedlop"])
                    b2 = set(b2) | set(b3)
                except ValueError:
                    pass  # taket fikk ingen takfot: rennene faller bort
            if hasattr(self, "oppdater_skorsteiner"):
                b2 = set(b2) | self.oppdater_skorsteiner()
            if kb:
                try:
                    fk, vs = kb.get("forkant"), kb.get("vindski")
                    _r6, b6 = self.kantbord(res["id"], kb["hoyde"], kb["tykkelse"], forkant=bool(fk) if (fk or vs) else True, vindski=bool(vs) if (fk or vs) else True,
                                            forkant_hoyde=(fk or {}).get("hoyde"), vindski_hoyde=(vs or {}).get("hoyde"),
                                            forkant_tykkelse=(fk or {}).get("tykkelse"), vindski_tykkelse=(vs or {}).get("tykkelse"))
                    b2 = set(b2) | set(b6)
                except ValueError:
                    pass
            if att:
                try:
                    _r5, b5 = self.attikk(res["id"], att["hoyde"], att["tykkelse"])
                    b2 = set(b2) | set(b5)
                except ValueError:
                    pass  # ikke lenger flatt tak: attikken faller bort
            if sol:  # etter pipene, så panelene holder avstand til de nye hullene
                try:
                    _r4, b4 = self.solceller(res["id"], sol["flate"], sol["staende"], sol["bredde"], sol["hoyde"], sol["kant"], sol["watt"])
                    b2 = set(b2) | set(b4)
                except ValueError:
                    pass  # flaten ble for liten: panelene faller bort
            for art, d_ in (tu or {}).items():
                try:
                    if art == "snofanger":
                        _r7, b7 = self.snofangere(res["id"], d_.get("Avstand", 0.6), d_.get("Rader", 1), d_.get("Cc", 0.9))
                    elif art == "stigetrinn":
                        _r7, b7 = self.stigetrinn(res["id"], d_.get("Pipe"), d_.get("Cc", 0.4), d_.get("Plattform", True))
                    elif art == "torvlist":
                        _r7, b7 = self.torvlist(res["id"], d_.get("Hoyde"), d_.get("Cc", 0.6))
                    else:
                        _r7, b7 = self.kassebord(res["id"], d_.get("Tykkelse", 0.019), d_.get("Gavler", True))
                    b2 = set(b2) | set(b7)
                except ValueError:
                    pass
            if sp:
                try:
                    b8, _r8 = self._bygg_sperrer(self.f.by_guid(res["id"]), sp["cc"])
                    b2 = set(b2) | set(b8)
                except ValueError:
                    pass
            if sp_av:
                self._pset(self.f.by_guid(res["id"]), "ViddeArch_Sperrer", {"Av": True})
            if lk_av:
                self._pset(self.f.by_guid(res["id"]), "ViddeArch_Lekter", {"Av": True})
            if ts:
                try:
                    b10, _r10 = self._bygg_takstoler(self.f.by_guid(res["id"]), ts["cc"])
                    b2 = set(b2) | set(b10)
                except ValueError:
                    pass
            if lk:
                try:
                    b9, _r9 = self._bygg_lekter(self.f.by_guid(res["id"]), lk["cc"])
                    b2 = set(b2) | set(b9)
                except ValueError:
                    pass
            if tilpassede:
                try:
                    _r8, b8 = self.tilpass_til_tak([g for g in tilpassede if self._finnes(g)], res["id"])
                    b2 = set(b2) | set(b8)
                except ValueError:
                    pass
            return res, b0 | set(b1) | set(b2)
        return self.kjor(fn)


class Takvindu:
    def _takflate_ved(self, tak, x, y):
        """Toppflaten av taket rett over punktet: (punkt på flaten, normal oppover) i meter."""
        import ifcopenshell.geom
        st = ifcopenshell.geom.settings()
        st.set("use-world-coords", True)
        g = ifcopenshell.geom.create_shape(st, tak).geometry
        v = np.asarray(g.verts, float).reshape(-1, 3)
        f = np.asarray(g.faces, int).reshape(-1, 3)
        best = None
        for a, b, c in f:
            A, B, C = v[a], v[b], v[c]
            n = np.cross(B - A, C - A)
            ln = np.linalg.norm(n)
            if ln < 1e-12 or n[2] / ln < 0.05:
                continue
            d0 = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
            if abs(d0) < 1e-12:
                continue
            l1 = ((B[0] - x) * (C[1] - y) - (C[0] - x) * (B[1] - y)) / d0
            l2 = ((C[0] - x) * (A[1] - y) - (A[0] - x) * (C[1] - y)) / d0
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) < -1e-9:
                continue
            z = l1 * A[2] + l2 * B[2] + l3 * C[2]
            if best is None or z > best[0][2]:
                best = (np.array([x, y, z]), n / ln)
        return best

    def takvindu(self, tak_id, punkt, bredde=0.78, lengde=1.18, type_id=None):
        """Takvindu (IfcWindow SKYLIGHT) i takflaten med åpning gjennom taket. punkt = midten sett ovenfra.
        Standardmål 78 × 118 cm (vanlig takvindusstørrelse)."""
        if not tak_id:
            # finn taket over punktet (øverste takflate)
            kand = []
            for x in self.f.by_type("IfcRoof"):
                try:
                    fl_ = self._takflate_ved(x, float(punkt[0]), float(punkt[1]))
                except Exception:
                    fl_ = None
                if fl_:
                    kand.append((fl_[0][2], x))
            if not kand:
                raise ValueError("Punktet ligger ikke over taket – klikk på en takflate")
            tak_id = max(kand, key=lambda k: k[0])[1].GlobalId
        try:
            tak = self.f.by_guid(tak_id)
        except RuntimeError:
            raise ValueError("Taket finnes ikke lenger")
        if not tak.is_a("IfcRoof"):
            raise ValueError("Takvinduet må settes i et tak")
        bredde, lengde = float(bredde), float(lengde)
        if bredde < 0.3 or lengde < 0.3:
            raise ValueError("Takvinduet er for lite (minst 300 × 300 mm)")
        fl = self._takflate_ved(tak, float(punkt[0]), float(punkt[1]))
        if fl is None:
            raise ValueError("Punktet ligger ikke over taket – klikk på en takflate")
        p, n = fl
        helning = math.degrees(math.acos(max(-1.0, min(1.0, float(n[2])))))
        if helning < 10:
            raise ValueError("Takflaten er for flat for et vanlig takvindu (under 10°); bruk et ovenlys/takluke for flate tak")
        xa = np.cross([0.0, 0.0, 1.0], n)
        xa /= np.linalg.norm(xa)
        ya = np.cross(n, xa)  # oppover langs takflaten
        d = self.tak_data(tak) if hasattr(self, "tak_data") else None
        tykk = float(d["tykkelse"]) if d else 0.3
        t = self._type_eller_feil(type_id, "Vindustypen") if type_id else None
        e = uel.get_container(tak)

        def fn():
            from ifcopenshell.util.shape_builder import ShapeBuilder
            sb = ShapeBuilder(self.f)
            P = self.tilp
            hjorne = p - xa * bredde / 2 - ya * lengde / 2
            # åpningen: boks vinkelrett på takflaten, gjennom hele taket
            dyp = tykk * 3 + 0.2
            ap = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Åpning takvindu")
            prof = sb.rectangle(size=(P(bredde), P(lengde)))
            solid = sb.extrude(prof, magnitude=P(dyp))
            API("geometry.assign_representation", self.f, product=ap, representation=sb.get_representation(self.body, [solid]))
            M = np.eye(4)
            M[:3, 0], M[:3, 1], M[:3, 2] = xa, ya, n
            M[:3, 3] = hjorne - n * (dyp - 0.1)
            self._plasser_si(ap, M)
            API("feature.add_feature", self.f, feature=ap, element=tak)
            el = API("root.create_entity", self.f, ifc_class="IfcWindow", name="Takvindu")
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "SKYLIGHT"
            if t:
                API("type.assign_type", self.f, related_objects=[el], relating_type=t)
            r = API("geometry.add_window_representation", self.f, context=self.body, overall_height=P(lengde), overall_width=P(bredde),
                    partition_type="SINGLE_PANEL", lining_properties={"LiningDepth": P(min(0.1, tykk))}, panel_properties=[{}])
            el.OverallHeight, el.OverallWidth = P(lengde), P(bredde)
            API("geometry.assign_representation", self.f, product=el, representation=r)
            # vinduets lokale x = langs takfoten, z = opp langs taket, y = inn i taket
            W = np.eye(4)
            W[:3, 0], W[:3, 1], W[:3, 2] = xa, -n, ya
            W[:3, 3] = hjorne + n * 0.02
            self._plasser_si(el, W)
            API("feature.add_filling", self.f, opening=ap, element=el)
            if e is not None:
                API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._pset(el, "Pset_WindowCommon", {"IsExternal": True})
            self._pset(el, "ViddeArch_Takvindu", {"Tak": tak.GlobalId, "Helning": round(helning, 2)})
            return {"id": el.GlobalId, "helning": round(helning, 1)}, {el.GlobalId, tak.GlobalId}
        return self.kjor(fn)


class EndreTrapp:
    def trapp_data(self, el):
        d = uel.get_pset(el, "ViddeArch_Trapp") or {}
        if not d.get("Punkter"):
            return None
        beh = uel.get_container(el)
        return {"punkter": [list(map(float, q.split(","))) for q in d["Punkter"].split(";") if q], "bredde": float(d.get("Bredde") or 1.0),
                "hoyde": float(d.get("Hoyde") or 3.0), "maksOpptrinn": float(d.get("MaksOpptrinn") or 0.19), "etasje": beh.GlobalId if beh else None,
                "vendetrinn": int(d.get("Vendetrinn") or 0)}

    def endre_trapp(self, gid, bredde=None, hoyde=None, maks_opptrinn=None, punkter=None, vendetrinn=None):
        el = self.f.by_guid(gid)
        d = self.trapp_data(el)
        if d is None:
            raise ValueError("Denne trappen kan ikke endres her; tegn den på nytt")
        b = float(bredde) if bredde is not None else d["bredde"]
        H = float(hoyde) if hoyde is not None else d["hoyde"]
        r = float(maks_opptrinn) if maks_opptrinn is not None else d["maksOpptrinn"]
        if b < 0.5:
            raise ValueError("Trappen må være minst 500 mm bred")
        if H <= 0.2:
            raise ValueError("Trappen må ha en høyde over 200 mm")
        if not (0.1 <= r <= 0.25):
            raise ValueError("Største opptrinn må være mellom 100 og 250 mm")

        rv = self.trapperekkverk_data(el) if hasattr(self, "trapperekkverk_data") else None

        def fn():
            b0 = set(self._fjern_trapperekkverk(el)) if rv else set()
            _r, b1 = self.slett([gid])
            res, b2 = self.trapp_lop(punkter or d["punkter"], d["etasje"], b, H, r, vendetrinn=d["vendetrinn"] if vendetrinn is None else int(vendetrinn))
            if rv:
                try:
                    _r2, b3 = self.trapperekkverk(res["id"], rv["side"], rv["hoyde"], rv["fylling"], rv["materiale"])
                    b2 = set(b2) | set(b3)
                except ValueError:
                    pass
            return res, b0 | set(b1) | set(b2)
        return self.kjor(fn)

    def rekkverk_data(self, el):
        d = uel.get_pset(el, "ViddeArch_Rekkverk") or {}
        if not d.get("Punkter"):
            return None
        beh = uel.get_container(el)
        return {"punkter": [list(map(float, q.split(","))) for q in d["Punkter"].split(";") if q], "hoyde": float(d.get("Hoyde") or 1.0),
                "etasje": beh.GlobalId if beh else None}

    def endre_rekkverk(self, gid, hoyde=None, punkter=None):
        el = self.f.by_guid(gid)
        d = self.rekkverk_data(el)
        if d is None:
            raise ValueError("Dette rekkverket ble laget i en eldre versjon og kan ikke endres; tegn det på nytt")
        H = float(hoyde) if hoyde is not None else d["hoyde"]
        if not (0.3 <= H <= 2.5):
            raise ValueError("Rekkverkshøyden må være mellom 300 og 2500 mm")

        def fn():
            _r, b1 = self.slett([gid])
            res, b2 = self.rekkverk(punkter or d["punkter"], d["etasje"], H)
            return res, set(b1) | set(b2)
        return self.kjor(fn)
