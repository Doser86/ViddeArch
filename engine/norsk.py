# ViddeArch – norsk praksis: prosjektinformasjon, etasjenavn, tekniske romnummer, MMI, tegningsnummer
# og en modellsjekk mot vanlige krav fra byggherrer (Statsbygg SIMBA, kommunale BIM-krav).
# Mønstrene er hentet fra offentlige kravdokumenter og kan overstyres i prosjektinformasjonen.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json
import math
import re

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run

PROSJEKTFELT = ["byggnavn", "adresse", "gnrbnr", "eiendomsnr", "byggnr", "tiltak", "tiltakshaver", "ansvarlig", "firma", "tegnet",
                "nordvinkel", "breddegrad", "lengdegrad", "kote0", "terreng", "prefiks", "nummerering", "mmi", "referansenivaer", "koteref", "gpt"]
TYPEKODE = {"plan": "20", "oppriss": "30", "snitt": "40", "fasade": "40"}
ETASJEMONSTER = re.compile(r"^(K\d|U\d|\d{2}|M\d|L\d|T\d)$")
ROMMONSTER = re.compile(r"^[A-Z]?\d{3,6}$")


class Norsk:
    # ---------- prosjektinformasjon ----------
    def prosjektinfo(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Prosjekt") or {}
        ut = {k: d.get(k[0].upper() + k[1:]) for k in PROSJEKTFELT}
        ut["prosjekt"] = p.Name or ""
        ut["nordvinkel"] = float(ut["nordvinkel"] or 0)
        ut["kote0"] = float(ut["kote0"]) if ut["kote0"] not in (None, "") else None
        # vanlig: ferdig gulv ligger ca. 300 mm over terrenget
        ut["terreng"] = float(ut["terreng"]) if ut["terreng"] not in (None, "") else -0.3
        ut["prefiks"] = ut["prefiks"] or "NO"
        ut["nummerering"] = ut["nummerering"] or "enkel"
        # referansenivåer (som ArchiCAD): prosjektnull, havnivå (NN2000 via kote0) og egne navngitte nivåer
        try:
            ut["referansenivaer"] = json.loads(ut.get("referansenivaer") or "[]")
        except Exception:
            ut["referansenivaer"] = []
        ut["koteref"] = ut.get("koteref") or ("hav" if ut["kote0"] is not None else "prosjekt")
        # gjennomsnittlig planert terreng (TEK17 § 6-2: gesims og møne måles fra det); tomt = terrenghøyden over
        ut["gpt"] = float(ut["gpt"]) if ut.get("gpt") not in (None, "") else None
        return ut

    def kotetekst(self, z, navn=""):
        """Kotetekst etter valgt referanse: relativ til prosjektnull (±0,000), og c+ (NN2000) når nullnivåets kote er satt."""
        try:
            pi = self.prosjektinfo()
        except Exception:
            pi = {"kote0": None, "koteref": "prosjekt"}
        rel = f"{('+' if z >= 0 else '')}{z:.3f}".replace(".", ",")
        if hasattr(self, "enhetssystem") and self.enhetssystem() == "imperial":
            from enheter import fot_tommer
            return f"{navn} EL. {('+' if z >= 0 else '')}{fot_tommer(z)}".strip()
        k0 = pi.get("kote0")
        if k0 is None:
            return f"{navn} {rel}".strip()
        hav = f"c+{z + float(k0):.2f}".replace(".", ",")
        if pi.get("koteref") == "hav":
            return f"{navn} {hav} ({rel})".strip()
        return f"{navn} {rel} ({hav})".strip()

    def sett_prosjektinfo(self, verdier):
        def fn():
            p = self.f.by_type("IfcProject")[0]
            if "prosjekt" in verdier and verdier["prosjekt"]:
                p.Name = str(verdier["prosjekt"])
            d = uel.get_pset(p, "ViddeArch_Prosjekt", should_inherit=False)
            ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=p, name="ViddeArch_Prosjekt")
            egs = {}
            for k in PROSJEKTFELT:
                if k in verdier:
                    v = verdier[k]
                    if k in ("nordvinkel", "breddegrad", "lengdegrad", "kote0", "terreng", "gpt"):
                        v = None if v in (None, "") else float(v)
                    elif k == "referansenivaer":
                        v = json.dumps([{"navn": str(r.get("navn", "")).strip(), "z": float(r.get("z", 0))} for r in (v or []) if str(r.get("navn", "")).strip()], ensure_ascii=False)
                    else:
                        v = None if v in (None, "") else str(v)
                    egs[k[0].upper() + k[1:]] = v
            API("pset.edit_pset", self.f, pset=ps, properties=egs)
            # posisjonen på tomta i IFC (RefLatitude/RefLongitude), brukes også av sol- og skyggestudien
            for k, attr in (("breddegrad", "RefLatitude"), ("lengdegrad", "RefLongitude")):
                if k in verdier and verdier[k] not in (None, ""):
                    try:
                        import ifcopenshell.util.geolocation as ugeo
                        dms = ugeo.dd2dms(float(verdier[k]), use_us=True)
                        for site in self.f.by_type("IfcSite"):
                            setattr(site, attr, tuple(int(x) for x in dms))
                    except Exception:
                        pass
            # sann nord i IFC: TrueNorth på geometrisk kontekst
            if "nordvinkel" in verdier and verdier["nordvinkel"] not in (None, ""):
                a = math.radians(float(verdier["nordvinkel"]))
                for c in self.f.by_type("IfcGeometricRepresentationContext"):
                    if not c.is_a("IfcGeometricRepresentationSubContext") and c.CoordinateSpaceDimension == 3:
                        c.TrueNorth = self.f.createIfcDirection((-math.sin(a), math.cos(a)))
            return self.prosjektinfo(), set()
        return self.kjor(fn)[0]

    # ---------- etasjenavn ----------
    def norske_etasjenavn(self):
        """Gir etasjene navn etter vanlig norsk mønster: 01, 02 … over terreng, K1, K2 … under (K1 nærmest bakken)."""
        def fn():
            s = sorted(self.etasjer(), key=lambda x: x["kote"])
            over = [x for x in s if x["kote"] > -0.5]
            under = [x for x in s if x["kote"] <= -0.5][::-1]
            for i, x in enumerate(over):
                self.etasje(x["id"]).Name = f"{i + 1:02d}"
            for i, x in enumerate(under):
                self.etasje(x["id"]).Name = f"K{i + 1}"
            return {"antall": len(s)}, set()
        return self.kjor(fn)[0]

    def _etasjekode(self, e):
        n = (e.Name or "").strip()
        if ETASJEMONSTER.match(n):
            return n
        s = sorted(self.etasjer(), key=lambda x: x["kote"])
        over = [x["id"] for x in s if x["kote"] > -0.5]
        if e.GlobalId in over:
            return f"{over.index(e.GlobalId) + 1:02d}"
        under = [x["id"] for x in s if x["kote"] <= -0.5][::-1]
        return f"K{under.index(e.GlobalId) + 1}" if e.GlobalId in under else "NN"

    # ---------- romnummer ----------
    def nummerer_rom(self, bare_uten=False):
        """Tekniske romnummer per etasje: etasjekode + løpenummer fra 01, med klokka rundt etasjen fra hovedinngangen."""
        def fn():
            berort = set()
            for s in self.etasjer():
                e = self.etasje(s["id"])
                rom = [x for x in uel.get_decomposition(e) if x.is_a("IfcSpace")]
                if not rom:
                    continue
                sentre = {}
                for r in rom:
                    mh = self._mesh(r)
                    if mh:
                        sentre[r.GlobalId] = mh[0][:, :2].mean(axis=0)
                if not sentre:
                    continue
                midt = np.mean(list(sentre.values()), axis=0)
                # inngang: første ytterdør i etasjen (dør i yttervegg), ellers sør
                start = -math.pi / 2
                for d in [x for x in uel.get_decomposition(e) if x.is_a("IfcDoor")]:
                    try:
                        vegg = d.FillsVoids[0].RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement
                        if (uel.get_pset(vegg, "Pset_WallCommon") or {}).get("IsExternal"):
                            m = upl.get_local_placement(d.ObjectPlacement)
                            p = np.array([m[0][3], m[1][3]]) * self.skala
                            start = math.atan2(p[1] - midt[1], p[0] - midt[0])
                            break
                    except Exception:
                        pass
                kode = self._etasjekode(e)
                prefiks = kode if not kode.isdigit() else str(int(kode))

                def vinkel(r):
                    c = sentre.get(r.GlobalId, midt)
                    a = math.atan2(c[1] - midt[1], c[0] - midt[0])
                    return (start - a) % (2 * math.pi)  # med klokka fra inngangen
                n = 1
                for r in sorted(rom, key=vinkel):
                    if bare_uten and r.Name and ROMMONSTER.match(r.Name):
                        continue
                    r.Name = f"{prefiks}{n:02d}"
                    n += 1
                    berort.add(r.GlobalId)
            return {"antall": len(berort)}, berort
        return self.kjor(fn)[0]

    # ---------- MMI ----------
    def sett_mmi(self, ids, verdi, bare_uten=False):
        """MMI (modellmodenhetsindeks) på delene, i det felles egenskapssettet med prosjektets prefiks."""
        navn = f"{self.prosjektinfo()['prefiks']}_Felles"

        def fn():
            alle = ids or [x.GlobalId for x in self.f.by_type("IfcElement") if not x.is_a("IfcOpeningElement") and not x.is_a("IfcVirtualElement")]
            n = 0
            for gid in alle:
                el = self.f.by_guid(gid)
                d = uel.get_pset(el, navn, should_inherit=False)
                if bare_uten and d and d.get("MMI"):
                    continue
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=el, name=navn)
                API("pset.edit_pset", self.f, pset=ps, properties={"MMI": str(verdi)})
                n += 1
            return {"antall": n}, set()
        return self.kjor(fn)[0]

    # ---------- tegningsnummer ----------
    def tegningsnummer(self, def_, alle=None):
        """Tegningsnummer. «norsk»: Eiendom-Bygg-Etasje-A-Type-Løpenr (type 20 plan, 30 interiør, 40 snitt/fasade),
        som i kommunale tegningsmanualer. «enkel»: A-101, A-201 …"""
        info = self.prosjektinfo()
        alle = alle if alle is not None else self.tegninger()
        typ = def_.get("type", "plan")
        like = [d for d in alle if TYPEKODE.get(d.get("type"), "40") == TYPEKODE.get(typ, "40")]
        lop = next((i for i, d in enumerate(like) if d.get("id") == def_.get("id")), len(like)) + 1
        if info["nummerering"] == "norsk":
            etg = "NN"
            if typ == "plan":
                try:
                    etg = self._etasjekode(self.etasje(def_["etasje"]))
                except Exception:
                    pass
            deler = [info.get("eiendomsnr") or "0000", info.get("byggnr") or "01", etg, "A", TYPEKODE.get(typ, "40"), f"{lop:03d}"]
            return "-".join(deler)
        return f"A-{TYPEKODE.get(typ, '40')[0]}{lop:02d}"

    def tittelfelt(self, def_, felt=None):
        """Felles tittelfelt: prosjektinformasjonen først, det brukeren skriver for tegningen overstyrer."""
        info = self.prosjektinfo()
        ut = {k: v for k, v in info.items() if isinstance(v, str) and v}
        ut.update({k: v for k, v in (felt or {}).items() if v not in (None, "")})
        if not ut.get("nummer") and def_ is not None:
            ut["nummer"] = self.tegningsnummer(def_)
        return ut

    # ---------- modellsjekk ----------
    def sjekk_norsk(self):
        """Sjekker modellen mot vanlige norske krav til arkitektmodeller (SIMBA og kommunale BIM-krav).
        Hver sak har alvor «feil» (bryter et vanlig krav) eller «råd» (anbefalt praksis)."""
        saker = []
        legg = lambda kat, alvor, tekst, ids=None: saker.append({"kategori": kat, "alvor": alvor, "tekst": tekst, "ids": ids or []})
        info = self.prosjektinfo()
        # etasjer
        for s in self.etasjer():
            if not ETASJEMONSTER.match((s["navn"] or "").strip()):
                legg("Etasjer", "råd", f"Etasjen «{s['navn']}» følger ikke mønsteret 01, 02 … / K1 / U1 / L1 / T1.")
        # deler utenfor etasje
        uten = [x.GlobalId for x in self.f.by_type("IfcElement") if not x.is_a("IfcOpeningElement") and not x.is_a("IfcVirtualElement")
                and self._beholder(x) is None and not getattr(x, "Decomposes", None) and not getattr(x, "FillsVoids", None)]
        if uten:
            legg("Etasjer", "feil", f"{len(uten)} deler ligger ikke i noen etasje.", uten)
        # rom
        rom = list(self.f.by_type("IfcSpace"))
        nr = {}
        for r in rom:
            n = (r.Name or "").strip()
            if not n:
                legg("Rom", "feil", f"Rom «{getattr(r, 'LongName', '') or r.GlobalId[:8]}» mangler romnummer.", [r.GlobalId])
            elif n in ("0", "00", "000"):
                legg("Rom", "feil", f"Romnummer «{n}» er ikke tillatt.", [r.GlobalId])
            elif not ROMMONSTER.match(n):
                legg("Rom", "råd", f"Romnummer «{n}» følger ikke mønsteret etasje + løpenummer (3–6 siffer, f.eks. 101).", [r.GlobalId])
            if n:
                nr.setdefault(n, []).append(r.GlobalId)
            if not (getattr(r, "LongName", None) or "").strip():
                legg("Rom", "råd", f"Rom {n or '?'} mangler romnavn (funksjon).", [r.GlobalId])
        for n, ids in nr.items():
            if len(ids) > 1:
                legg("Rom", "feil", f"Romnummer {n} brukes {len(ids)} ganger.", ids)
        if not rom:
            legg("Rom", "råd", "Modellen har ingen rom (IfcSpace). Rom trengs for arealer, romskjema og FDV.")
        # typer
        for t in self.f.by_type("IfcTypeObject"):
            if not t.Name:
                legg("Typer", "feil", "En type mangler navn.", [x.GlobalId for x in uel.get_types(t)])
        navn_typer = {}
        for t in self.f.by_type("IfcTypeObject"):
            if t.Name:
                navn_typer.setdefault((t.is_a(), t.Name), []).append(t)
        for (k, n), ts in navn_typer.items():
            if len(ts) > 1:
                legg("Typer", "feil", f"{len(ts)} typer har samme navn «{n}». Like navn skal ha like egenskaper – slå dem sammen eller gi nye navn.")
        # egenskaper på vegger
        for w in self.f.by_type("IfcWall"):
            d = uel.get_pset(w, "Pset_WallCommon") or {}
            mangler = [k for k in ("IsExternal", "LoadBearing") if d.get(k) is None]
            if mangler:
                legg("Egenskaper", "råd", f"Vegg mangler {', '.join(mangler)} i Pset_WallCommon.", [w.GlobalId])
        # proxy
        prox = [x.GlobalId for x in self.f.by_type("IfcBuildingElementProxy")]
        if prox:
            legg("Klasser", "råd", f"{len(prox)} deler er IfcBuildingElementProxy. Bruk riktig IFC-klasse der det finnes.", prox)
        # dører og vinduer i vegg
        for x in list(self.f.by_type("IfcDoor")) + list(self.f.by_type("IfcWindow")):
            if not getattr(x, "FillsVoids", None):
                legg("Dører og vinduer", "råd", f"{'Dør' if x.is_a('IfcDoor') else 'Vindu'} {x.Tag or ''} sitter ikke i en åpning i en vegg.", [x.GlobalId])
        # NS 3451
        uten_ns = []
        for x in self.f.by_type("IfcElement"):
            if x.is_a("IfcOpeningElement") or x.is_a("IfcVirtualElement"):
                continue
            har = any(r.is_a("IfcRelAssociatesClassification") for r in getattr(x, "HasAssociations", []) or [])
            t = uel.get_type(x)
            har = har or (t is not None and any(r.is_a("IfcRelAssociatesClassification") for r in getattr(t, "HasAssociations", []) or []))
            if not har:
                uten_ns.append(x.GlobalId)
        if uten_ns:
            legg("Klassifikasjon", "råd", f"{len(uten_ns)} deler mangler NS 3451-klassifikasjon. «Mengder til IFC» i Lister kan skrive forslagene inn.", uten_ns)
        # MMI
        navn = f"{info['prefiks']}_Felles"
        uten_mmi = [x.GlobalId for x in self.f.by_type("IfcElement") if not x.is_a("IfcOpeningElement") and not x.is_a("IfcVirtualElement")
                    and not (uel.get_pset(x, navn) or {}).get("MMI")]
        if uten_mmi:
            legg("MMI", "råd", f"{len(uten_mmi)} deler mangler MMI i {navn}.", uten_mmi)
        # duplikater: samme klasse, samme plassering og samme type
        sett = {}
        for x in self.f.by_type("IfcElement"):
            if x.is_a("IfcOpeningElement") or not getattr(x, "ObjectPlacement", None):
                continue
            if x.is_a("IfcElementAssembly"):
                continue  # samlinger har ingen egen form; delene i dem kontrolleres hver for seg
            m = upl.get_local_placement(x.ObjectPlacement)
            t = uel.get_type(x)
            # deler med formen lagt rett i verdenskoordinater (stendere, sperrer, takutstyr) skilles på formens egen plassering
            form = None
            try:
                it = x.Representation.Representations[0].Items[0]
                pos = getattr(it, "Position", None)
                if pos is not None and getattr(pos, "Location", None) is not None:
                    form = tuple(round(float(c), 3) for c in pos.Location.Coordinates)
            except Exception:
                pass
            nok = (x.is_a(), t.id() if t else None, tuple(np.round(m[:3, 3] * self.skala, 3)), tuple(np.round(m[:3, 0], 3)), form)
            sett.setdefault(nok, []).append(x.GlobalId)
        for ids in sett.values():
            if len(ids) > 1:
                legg("Duplikater", "feil", f"{len(ids)} like deler ligger oppå hverandre.", ids)
        # prosjekt og georeferanse
        if not info.get("adresse"):
            legg("Prosjekt", "råd", "Prosjektet mangler adresse (brukes i tittelfelt og IFC).")
        if not info.get("eiendomsnr") and info["nummerering"] == "norsk":
            legg("Prosjekt", "råd", "Eiendomsnummer mangler. Det inngår i tegningsnummer og filnavn.")
        if not self.f.by_type("IfcMapConversion") and info.get("kote0") is None:
            legg("Georeferanse", "råd", "Modellen er ikke georeferert (NTM/EUREF89, NN2000) og har ingen kote for nullnivå.")
        return {"saker": saker, "antall": {"feil": sum(1 for s in saker if s["alvor"] == "feil"), "råd": sum(1 for s in saker if s["alvor"] == "råd")}}

    def filnavn_forslag(self):
        """Filnavn etter vanlig mønster Eiendomsnr-Byggnr-Byggnavn-ARK."""
        i = self.prosjektinfo()
        deler = [i.get("eiendomsnr"), i.get("byggnr"), i.get("byggnavn") or i.get("prosjekt"), "ARK"]
        navn = "-".join(str(d) for d in deler if d)
        return re.sub(r"[^\w\- .]", "", navn) or "Prosjekt-ARK"
