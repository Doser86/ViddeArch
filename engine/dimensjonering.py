# ViddeArch – spennvidder for bjelkelag og sperrer: egen beregning (ikke kopi av spenntabeller) for fritt opplagte
# bjelker i C24 med jevnt fordelt last – bøyning i bruddgrense og nedbøyning i bruksgrense. Gir største spenn per
# dimensjon (en egen spenntabell for prosjektets laster) og forslag til dimensjon eller c/c når et spenn er for langt.
# Verdiene er veiledende: den som prosjekterer har ansvaret, og statiker skal kontrollere.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET_L = "ViddeArch_Laster"
# C24 (fasthetsklasse for konstruksjonsvirke): bøyefasthet og elastisitetsmodul, N/mm²
C24 = {"fm": 24.0, "E": 11000.0}
# GL30c (limtre): bøyefasthet og E-modul, N/mm²; limtre har lavere materialfaktor
GL30C = {"fm": 30.0, "E": 13000.0, "gm": 1.15}
PSET_B = "ViddeArch_Bjelkelast"
# vanlige limtredimensjoner (bredde × høyde, m): høydene i trinn på 45 mm
LIMTRE = [(b, h / 1000) for b in (0.090, 0.115, 0.140, 0.165, 0.190) for h in range(225, 721, 45)]
KMOD, GAMMA_M, KDEF = 0.8, 1.25, 0.6       # middels lang last, limtre/heltre-sikkerhet, kryp i klimaklasse 1–2
G_FAKTOR, Q_FAKTOR = 1.2, 1.5             # lastfaktorer i bruddgrense
DIMS = [(0.048, h) for h in (0.148, 0.173, 0.198, 0.223, 0.248, 0.273, 0.298)] + [(0.073, 0.248), (0.073, 0.298)]
STANDARD = {"egenlastDekke": 0.5, "nyttelast": 2.0, "egenlastTak": 0.6, "snolast": 2.5, "nedboyningDekke": 300, "nedboyningTak": 200}


def maks_spenn(b, h, cc, g, q, grense, psi2=0.3, mat=None):
    """Største spenn (m) for en fritt opplagt bjelke b×h (m) c/c cc med egenlast g og nyttelast/snø q (kN/m²).
    Gir (spenn, «bøyning» eller «nedbøyning»)."""
    W = b * h * h / 6 * 1e9          # mm³
    I = b * h ** 3 / 12 * 1e12       # mm⁴
    mat = mat or C24
    fmd = mat["fm"] * KMOD / mat.get("gm", GAMMA_M)
    qd = (G_FAKTOR * g + Q_FAKTOR * q) * cc           # kN/m = N/mm
    L_m = math.sqrt(8 * fmd * W / max(qd, 1e-9)) / 1000.0
    qs = (g * (1 + KDEF) + q * (1 + psi2 * KDEF)) * cc  # sluttnedbøyning med kryp
    L_w = (384 * mat["E"] * I / (5 * grense * max(qs, 1e-9))) ** (1 / 3) / 1000.0
    return (L_m, "bøyning") if L_m < L_w else (L_w, "nedbøyning")


def _dim_tekst(b, h):
    return f"{round(b * 1000)}×{round(h * 1000)}"


class Dimensjonering:
    def laster(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, PSET_L) or {}
        return {k: float(d.get(k[0].upper() + k[1:], v)) for k, v in STANDARD.items()}

    def sett_laster(self, **verdier):
        p = self.f.by_type("IfcProject")[0]
        ok = {}
        for k, v in verdier.items():
            if k in STANDARD and v is not None:
                v = float(v)
                if v < 0 or v > (2000 if k.startswith("nedboyning") else 20):
                    raise ValueError("Lasten er utenfor rimelige verdier")
                ok[k[0].upper() + k[1:]] = v

        def fn():
            self._pset(p, PSET_L, ok)
            berort = set()
            for a in self.f.by_type("IfcElementAssembly"):
                ps = uel.get_psets(a) or {}
                if "ViddeArch_Bjelkelag" in ps or "ViddeArch_Sperrer" in ps:
                    berort.add(a.GlobalId)
            return {"laster": self.laster()}, berort
        return self.kjor(fn)[0]

    def _sno_mu(self, vinkel):
        v = abs(float(vinkel or 0))
        return 0.8 if v <= 30 else (0.8 * (60 - v) / 30 if v < 60 else 0.0)

    def spenntabell(self, art="dekke", cc=0.6, vinkel=30.0):
        """Største spenn per dimensjon for prosjektets laster (egen beregning)."""
        L = self.laster()
        if art == "dekke":
            g, q, gr = L["egenlastDekke"], L["nyttelast"], L["nedboyningDekke"]
            psi2 = 0.3
        else:
            c = math.cos(math.radians(vinkel))
            g, q, gr = L["egenlastTak"] / max(c, 0.2), self._sno_mu(vinkel) * L["snolast"], L["nedboyningTak"]
            psi2 = 0.2
        ut = []
        for b, h in DIMS:
            s, st = maks_spenn(b, h, cc, g, q, gr, psi2)
            ut.append({"dimensjon": _dim_tekst(b, h), "spenn": round(s, 2), "styrende": st})
        return {"art": art, "cc": cc, "laster": L, "rader": ut}

    def _vurder(self, art, spenn, dim, cc, vinkel=30.0):
        try:
            b, h = [float(x) / 1000 for x in str(dim).replace("x", "×").split("×")[:2]]
        except Exception:
            return None
        tab = self.spenntabell(art, cc, vinkel)["rader"]
        eget = maks_spenn(b, h, cc, *(self._lastpar(art, vinkel)))
        ok = spenn <= eget[0] + 1e-3
        forslag = []
        if not ok:
            for r in tab:
                bb, hh = [float(x) / 1000 for x in r["dimensjon"].split("×")]
                if r["spenn"] >= spenn and (bb * hh) >= b * h - 1e-9:
                    forslag.append({"dimensjon": r["dimensjon"], "cc": cc, "spenn": r["spenn"]})
                    break
            for cc2 in (0.4, 0.3):
                if cc2 < cc:
                    s2 = maks_spenn(b, h, cc2, *(self._lastpar(art, vinkel)))[0]
                    if s2 >= spenn:
                        forslag.append({"dimensjon": dim, "cc": cc2, "spenn": round(s2, 2)})
                        break
        return {"spenn": round(spenn, 2), "maks": round(eget[0], 2), "styrende": eget[1], "ok": ok, "forslag": forslag,
                "utnyttelse": round(spenn / max(eget[0], 1e-9) * 100), "trengerOpplegg": (not ok and not forslag)}

    def _lastpar(self, art, vinkel):
        L = self.laster()
        if art == "dekke":
            return L["egenlastDekke"], L["nyttelast"], L["nedboyningDekke"], 0.3
        c = math.cos(math.radians(vinkel))
        return L["egenlastTak"] / max(c, 0.2), self._sno_mu(vinkel) * L["snolast"], L["nedboyningTak"], 0.2

    def spennkontroll_bjelkelag(self, dekke):
        d = self.bjelkelag_data(dekke)
        if not d:
            return None
        lengder = [self.tilm((uel.get_pset(m, "Qto_MemberBaseQuantities") or {}).get("Length") or 0)
                   for a in self._bjelkelag_for(dekke.GlobalId) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Bjelke"]
        if not lengder:
            return None
        return self._vurder("dekke", max(lengder), d.get("dimensjon"), float(d.get("cc") or 0.6))

    def spennkontroll_sperrer(self, tak):
        d = self.sperre_data(tak)
        if not d:
            return None
        vinkel = float((self.tak_data(tak) or {}).get("vinkel") or 30) if hasattr(self, "tak_data") else 30.0
        lengder = [self.tilm((uel.get_pset(m, "Qto_MemberBaseQuantities") or {}).get("Length") or 0)
                   for a in self._sperrer_for(tak.GlobalId) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Sperre"]
        if not lengder:
            return None
        # spennet regnes vannrett (snøen ligger på den vannrette projeksjonen)
        spenn = max(lengder) * math.cos(math.radians(vinkel))
        return self._vurder("tak", spenn, d.get("dimensjon"), float(d.get("cc") or 0.6), vinkel)

    def bruk_dimensjon(self, gid, dimensjon=None, cc=None):
        """Bytter dimensjon (ny typevariant med høyere rammeverkssjikt) og/eller c/c for bjelkelaget i dekket eller
        sperrene i taket, og bygger trevirket på nytt."""
        el = self.f.by_guid(gid)
        tak = el.is_a("IfcRoof")
        if not (tak or el.is_a("IfcSlab")):
            raise ValueError("Velg et dekke eller et tak")
        if dimensjon:
            b, h = [float(x) / 1000 for x in str(dimensjon).split("×")]
            sj = self._sperresjikt(el) if tak else self._bjelkesjikt(el)
            if sj is None:
                raise ValueError("Typen har ikke noe sjikt med bjelker eller sperrer")
            ty = uel.get_type(el)
            m = uel.get_material(el, should_inherit=True)
            if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
                m = m.ForLayerSet
            lag = []
            for ly in m.MaterialLayers:
                t = self.tilm(ly.LayerThickness or 0)
                navn = ly.Material.Name if ly.Material else ""
                r = self._mat_data(ly.Material).get("ramme") if ly.Material is not None else None
                if r and abs(t - sj[2]) < 1e-6 and r.get("b"):
                    ny_m = f"{'Sperrer' if tak else 'Bjelkelag'} C24 {_dim_tekst(b, h)} c/c {round(float(r.get('cc') or 0.6) * 1000)} + mineralull"
                    lag.append({"materiale": ny_m, "tykkelse": round(h, 4), "_ramme": {"RammeVirke": r.get("virke") or "Konstruksjonsvirke C24", "RammeBredde": b,
                                                                                     "RammeHoyde": h, "RammeCC": float(r.get("cc") or 0.6), "RammeFyll": r.get("fyll") or "Mineralull 37"}})
                else:
                    lag.append({"materiale": navn, "tykkelse": round(t, 4)})
            tnavn = f"{(ty.Name if ty else 'Type')} – {_dim_tekst(b, h)}"
            klasse = ty.is_a() if ty else ("IfcRoofType" if tak else "IfcSlabType")
            eks = next((x for x in self.alle(klasse) if x.Name == tnavn), None)
            if eks is None:
                r_ = self.ny_type(klasse, tnavn, [{"materiale": x["materiale"], "tykkelse": x["tykkelse"]} for x in lag], gruppe="Egne typer")
                eks = self.f.by_guid(r_["id"])
                # rammeverket i det nye materialet (bredde, høyde, c/c) skrives på materialet
                rammer = {x["materiale"]: x["_ramme"] for x in lag if "_ramme" in x}

                def fn_m():
                    for mt in self.f.by_type("IfcMaterial"):
                        if mt.Name in rammer:
                            self._pset(mt, "ViddeArch_Materiale", rammer[mt.Name])
                    return {}, set()
                self.kjor(fn_m)
            self.bytt_type([gid], eks.GlobalId)
        if cc is not None:
            if tak:
                self.sperrer(gid, float(cc))
            else:
                self.bjelkelag(gid, float(cc))
        el = self.f.by_guid(gid)
        return {"kontroll": (self.spennkontroll_sperrer(el) if tak else self.spennkontroll_bjelkelag(el))}

    # ---------- enkeltbjelker (drager, bjelke over åpning) ----------
    def _bjelke_maal(self, el):
        """(bredde, høyde, lengde) i meter fra bjelkens ekstruderte rektangel, og punktlisten til profilet."""
        for rep in (el.Representation.Representations if el.Representation else []):
            for it in rep.Items:
                if it.is_a("IfcExtrudedAreaSolid") and it.SweptArea.is_a("IfcArbitraryClosedProfileDef"):
                    kurve = it.SweptArea.OuterCurve
                    if kurve.is_a("IfcIndexedPolyCurve"):
                        pts = [tuple(c) for c in kurve.Points.CoordList]
                        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                        if len(set(round(x, 3) for x in xs)) == 2 and len(set(round(y, 3) for y in ys)) == 2:
                            return (self.tilm(max(xs) - min(xs)), self.tilm(max(ys) - min(ys)), self.tilm(it.Depth), kurve.Points)
        return None

    def _bjelke_materiale(self, el):
        navn = " ".join(m.Name or "" for m in self.f.traverse(uel.get_material(el)) if m.is_a("IfcMaterial")) if uel.get_material(el) else ""
        n = navn.lower()
        if "limtre" in n or "glulam" in n or "gl30" in n:
            return "GL30c", GL30C
        if "c24" in n or "konstruksjonsvirke" in n or "heltre" in n or n.strip() == "tre":
            return "C24", C24
        return None, None

    def bjelkelast(self, el):
        d = uel.get_pset(el, PSET_B) or {}
        return {"lastbredde": float(d.get("Lastbredde", 1.0)), "lastart": str(d.get("Lastart") or "dekke"),
                "vinkel": float(d.get("Vinkel", 30.0)), "egen": bool(d)}

    def bjelkekontroll(self, el):
        if not el.is_a("IfcBeam"):
            return None
        maal = self._bjelke_maal(el)
        kl, mat = self._bjelke_materiale(el)
        if not maal or not mat:
            return {"stottes": False, "materiale": kl}
        b, h, spenn, _p = maal
        bl = self.bjelkelast(el)
        g, q, gr, psi2 = self._lastpar(bl["lastart"], bl["vinkel"])
        lb = max(bl["lastbredde"], 0.05)
        # egenvekt av bjelken (5 kN/m³) fordelt på lastbredden
        g += 5.0 * b * h / lb
        maks, styr = maks_spenn(b, h, lb, g, q, gr, psi2, mat)
        ok = spenn <= maks + 1e-3
        forslag = []
        if not ok:
            kand = sorted(LIMTRE if mat is GL30C else DIMS, key=lambda d: (abs(d[0] - b) > 1e-6, d[0] * d[1]))
            for bb, hh in kand:
                if bb * hh <= b * h + 1e-9:
                    continue
                gg = g - 5.0 * b * h / lb + 5.0 * bb * hh / lb
                s2 = maks_spenn(bb, hh, lb, gg, q, gr, psi2, mat)[0]
                if s2 >= spenn:
                    forslag.append({"dimensjon": _dim_tekst(bb, hh), "spenn": round(s2, 2)})
                    break
        return {"stottes": True, "materiale": kl, "dimensjon": _dim_tekst(b, h), "spenn": round(spenn, 2), "maks": round(maks, 2),
                "styrende": styr, "ok": ok, "utnyttelse": round(spenn / max(maks, 1e-9) * 100), "forslag": forslag,
                "trengerOpplegg": not ok and not forslag, **bl}

    def sett_bjelkelast(self, gid, lastbredde=None, lastart=None, vinkel=None):
        el = self.f.by_guid(gid)
        if not el.is_a("IfcBeam"):
            raise ValueError("Velg en bjelke")
        ok = {}
        if lastbredde is not None:
            if not (0.05 <= float(lastbredde) <= 20):
                raise ValueError("Lastbredden må være mellom 0,05 og 20 m")
            ok["Lastbredde"] = float(lastbredde)
        if lastart is not None:
            if lastart not in ("dekke", "tak"):
                raise ValueError("Ukjent lastart")
            ok["Lastart"] = lastart
        if vinkel is not None:
            ok["Vinkel"] = float(vinkel)

        def fn():
            self._pset(el, PSET_B, ok)
            return {"kontroll": None}, set()
        self.kjor(fn)
        return {"kontroll": self.bjelkekontroll(el)}

    def bruk_bjelkedimensjon(self, gid, dimensjon):
        el = self.f.by_guid(gid)
        maal = self._bjelke_maal(el) if el.is_a("IfcBeam") else None
        if not maal:
            raise ValueError("Bjelken har ikke et rektangulært tverrsnitt")
        try:
            nb, nh = [float(x) / 1000 for x in str(dimensjon).replace("x", "×").split("×")[:2]]
        except Exception:
            raise ValueError("Ugyldig dimensjon")
        if not (0.02 <= nb <= 1.0 and 0.02 <= nh <= 3.0):
            raise ValueError("Dimensjonen er utenfor rimelige verdier")
        liste = maal[3]

        def fn():
            pts = [tuple(c) for c in liste.CoordList]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            xc, ytopp, ymin = (max(xs) + min(xs)) / 2, max(ys), min(ys)
            P = self.tilp
            liste.CoordList = [((xc + (P(nb) / 2 if x > xc else -P(nb) / 2)), (ytopp if abs(y - ytopp) < abs(y - ymin) else ytopp - P(nh))) for x, y in pts]
            return {"kontroll": None}, {el.GlobalId}
        self.kjor(fn)
        return {"kontroll": self.bjelkekontroll(el)}
