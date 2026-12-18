# ViddeArch – steg 6: flere redigerer samme modell (som Teamwork). Prosjektet ligger i en felles mappe
# (f.eks. en mappe i Filer på MTN-reg-serveren som synkes med MTN-Filer, eller en nettverksmappe):
#   modell.ifc          siste felles versjon
#   versjon.json        versjonsnummer
#   reservasjoner.json  hvem som har reservert hvilke deler
#   logg.json           hvem som sendte hva
# Deler reserveres automatisk når du endrer dem. Deler som andre har reservert, kan ikke endres.
# Når du sender, flettes endringene dine inn i siste felles versjon del for del (GlobalId).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import datetime
import json
import uuid
import os
import shutil
import tempfile
import time

import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run


def _les(sti, standard):
    try:
        with open(sti, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return standard


def _skriv(sti, data):
    tmp = sti + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, sti)


class _Laas:
    """Kort lås på mappen mens vi leser og skriver. En lås eldre enn 60 sekunder regnes som forlatt."""
    def __init__(self, mappe):
        self.sti = os.path.join(mappe, ".laas")

    def __enter__(self):
        slutt = time.time() + 15
        while True:
            try:
                fd = os.open(self.sti, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.sti) > 60:
                        os.remove(self.sti)
                        continue
                except FileNotFoundError:
                    continue
                if time.time() > slutt:
                    raise RuntimeError("Prosjektmappen er låst av en annen akkurat nå. Prøv igjen om litt.")
                time.sleep(0.2)

    def __exit__(self, *a):
        try:
            os.remove(self.sti)
        except FileNotFoundError:
            pass


class Samarbeid:
    def _sb_init(self):
        if not hasattr(self, "sam"):
            self.sam = None

    def _sb_stier(self):
        m = self.sam["mappe"]
        return {k: os.path.join(m, v) for k, v in {"modell": "modell.ifc", "versjon": "versjon.json", "res": "reservasjoner.json", "logg": "logg.json",
                                                   "foresporsler": "foresporsler.json", "meldinger": "meldinger.json", "brukere": "brukere.json"}.items()}

    def samarbeid_koble(self, mappe, bruker):
        """Kobler til en felles prosjektmappe. Finnes det en modell der, åpnes den. Hvis ikke, legges modellen som er åpen, inn."""
        self._sb_init()
        os.makedirs(mappe, exist_ok=True)
        self.sam = {"mappe": mappe, "bruker": bruker or "ukjent", "res": {}}
        st = self._sb_stier()
        lokal = os.path.join(tempfile.gettempdir(), f"viddearch-base-{os.getpid()}-{id(self)}.ifc")
        with _Laas(mappe):
            if os.path.exists(st["modell"]):
                shutil.copyfile(st["modell"], lokal)
                v = _les(st["versjon"], {"versjon": 1})["versjon"]
                ny = False
            else:
                if self.f is None:
                    raise ValueError("Åpne eller lag en modell først")
                self.f.write(st["modell"])
                shutil.copyfile(st["modell"], lokal)
                v = 1
                _skriv(st["versjon"], {"versjon": 1, "endret": _naa(), "av": bruker})
                _skriv(st["res"], {})
                _skriv(st["logg"], [{"versjon": 1, "bruker": bruker, "tid": _naa(), "melding": "Prosjektet lagt inn"}])
                ny = True
        self.sam.update({"base": lokal, "versjon": v})
        if not ny:
            self.f = ifcopenshell.open(lokal)
            self.sti = None
            self._etter_lasting()
            self.angre, self.gjor_om = [], []
        self.samarbeid_oppdater()
        return {**self.samarbeid_status(), "lastetInn": not ny}

    def samarbeid_frakoble(self):
        self._sb_init()
        if self.sam:
            try:
                self.samarbeid_frigi(None)
            except Exception:
                pass
        self.sam = None
        return {"aktiv": False}

    def samarbeid_oppdater(self):
        self._sb_init()
        if not self.sam:
            return
        self.sam["res"] = _les(self._sb_stier()["res"], {})

    def samarbeid_status(self):
        self._sb_init()
        if not self.sam:
            return {"aktiv": False}
        self.samarbeid_oppdater()
        st = self._sb_stier()
        fjern = _les(st["versjon"], {"versjon": self.sam["versjon"]})
        meg = self.sam["bruker"]
        mine = [g for g, r in self.sam["res"].items() if r.get("bruker") == meg]
        andre = {g: r.get("bruker") for g, r in self.sam["res"].items() if r.get("bruker") != meg}
        fs = _les(st["foresporsler"], [])
        return {"aktiv": True, "mappe": self.sam["mappe"], "bruker": meg, "versjon": self.sam["versjon"], "fjernVersjon": fjern.get("versjon"),
                "fjernAv": fjern.get("av"), "mine": mine, "andre": andre, "logg": _les(st["logg"], [])[-30:], "ulagret": bool(self.angre),
                "farger": self._sb_farger(), "tilMeg": [f for f in fs if f.get("til") == meg and f.get("status") == "venter"],
                "fraMeg": [f for f in fs if f.get("fra") == meg][-20:], "meldinger": _les(st["meldinger"], [])[-60:]}

    # ---------- farger per bruker, forespørsler og meldinger (som Teamwork) ----------
    FARGER = ["#ef4444", "#3b82f6", "#f59e0b", "#a855f7", "#14b8a6", "#ec4899", "#84cc16", "#f97316"]

    def _sb_farger(self):
        st = self._sb_stier()
        b = _les(st["brukere"], {})
        meg = self.sam["bruker"]
        alle = set(r.get("bruker") for r in self.sam["res"].values()) | {meg}
        endret = False
        for n in sorted(x for x in alle if x):
            if n not in b:
                b[n] = self.FARGER[len(b) % len(self.FARGER)]
                endret = True
        if endret:
            try:
                with _Laas(self.sam["mappe"]):
                    _skriv(st["brukere"], b)
            except Exception:
                pass
        return b

    def samarbeid_be_om(self, ids, melding=""):
        """Ber den som har reservert delene, om å frigi dem."""
        self._sb_init()
        if not self.sam:
            raise ValueError("Du er ikke koblet til et felles prosjekt")
        self.samarbeid_oppdater()
        meg = self.sam["bruker"]
        per = {}
        for g in ids:
            r = self.sam["res"].get(g)
            if r and r.get("bruker") != meg:
                per.setdefault(r["bruker"], []).append(g)
        if not per:
            raise ValueError("Ingen av de valgte delene er reservert av andre")
        st = self._sb_stier()
        with _Laas(self.sam["mappe"]):
            fs = _les(st["foresporsler"], [])
            for til, g_ in per.items():
                fs.append({"id": uuid.uuid4().hex[:10], "fra": meg, "til": til, "ids": g_, "melding": str(melding or ""), "tid": _naa(), "status": "venter"})
            _skriv(st["foresporsler"], fs)
        return {"sendt": {k: len(v) for k, v in per.items()}}

    def samarbeid_svar(self, fid, gi=True, melding=""):
        """Svarer på en forespørsel: gi fra deg delene (frigis), eller avslå."""
        self._sb_init()
        if not self.sam:
            raise ValueError("Du er ikke koblet til et felles prosjekt")
        st = self._sb_stier()
        meg = self.sam["bruker"]
        with _Laas(self.sam["mappe"]):
            fs = _les(st["foresporsler"], [])
            f = next((x for x in fs if x.get("id") == fid), None)
            if f is None or f.get("til") != meg:
                raise ValueError("Fant ikke forespørselen")
            f["status"] = "gitt" if gi else "avslått"
            f["svar"] = str(melding or "")
            f["svarTid"] = _naa()
            _skriv(st["foresporsler"], fs)
        if gi:
            if self.angre:
                # endringer på delene må sendes før de gis fra seg, ellers går de tapt
                self.samarbeid_send(f"Gir fra meg {len(f['ids'])} deler til {f['fra']}")
            self.samarbeid_frigi(f["ids"])
        return {"ok": True}

    def samarbeid_melding(self, tekst):
        self._sb_init()
        if not self.sam:
            raise ValueError("Du er ikke koblet til et felles prosjekt")
        tekst = str(tekst or "").strip()
        if not tekst:
            raise ValueError("Skriv en melding")
        st = self._sb_stier()
        with _Laas(self.sam["mappe"]):
            m = _les(st["meldinger"], [])
            m.append({"fra": self.sam["bruker"], "tekst": tekst[:2000], "tid": _naa()})
            _skriv(st["meldinger"], m[-500:])
        return {"ok": True}

    # ---------- reservasjoner ----------
    def samarbeid_reserver(self, ids):
        self._sb_init()
        if not self.sam:
            return {"ok": True}
        meg = self.sam["bruker"]
        st = self._sb_stier()
        with _Laas(self.sam["mappe"]):
            res = _les(st["res"], {})
            opptatt = {g: res[g]["bruker"] for g in ids if g in res and res[g].get("bruker") != meg}
            if opptatt:
                self.sam["res"] = res
                return {"ok": False, "opptatt": opptatt}
            for g in ids:
                res[g] = {"bruker": meg, "tid": _naa()}
            _skriv(st["res"], res)
            self.sam["res"] = res
        return {"ok": True}

    def samarbeid_frigi(self, ids=None):
        self._sb_init()
        if not self.sam:
            return {"ok": True}
        meg = self.sam["bruker"]
        st = self._sb_stier()
        with _Laas(self.sam["mappe"]):
            res = _les(st["res"], {})
            for g in list(res):
                if res[g].get("bruker") == meg and (ids is None or g in ids):
                    del res[g]
            _skriv(st["res"], res)
            self.sam["res"] = res
        return {"ok": True}

    def samarbeid_sjekk(self, berort):
        """Kalles etter hver endring. Gir feil hvis noe av det som ble endret, er reservert av en annen. Ellers reserveres det."""
        self._sb_init()
        if not self.sam or not berort:
            return
        r = self.samarbeid_reserver(sorted(berort))
        if not r["ok"]:
            hvem = sorted(set(r["opptatt"].values()))
            raise PermissionError("Reservert av " + ", ".join(hvem) + ". Be om at delen blir frigitt, eller hent siste versjon.")

    # ---------- send og hent ----------
    def samarbeid_send(self, melding=""):
        return self._samarbeid_flett(send=True, melding=melding)

    def samarbeid_hent(self):
        return self._samarbeid_flett(send=False)

    def _samarbeid_flett(self, send, melding=""):
        self._sb_init()
        if not self.sam:
            raise ValueError("Ikke koblet til et felles prosjekt")
        st = self._sb_stier()
        meg = self.sam["bruker"]
        with _Laas(self.sam["mappe"]):
            fjern = _les(st["versjon"], {"versjon": 1})["versjon"]
            endret = None
            if fjern == self.sam["versjon"]:
                resultat = self.f
                if send:
                    base = ifcopenshell.open(self.sam["base"])
                    endret = self._mine_endringer(base, self.f)
            else:
                base = ifcopenshell.open(self.sam["base"])
                deres = ifcopenshell.open(st["modell"])
                endret = self._mine_endringer(base, self.f)
                for g in endret["slettet"]:
                    try:
                        API("root.remove_product", deres, product=deres.by_guid(g))
                    except Exception:
                        pass
                rekkef = sorted(endret["lagtTil"] + endret["endret"], key=lambda g: _prioritet(self.f.by_guid(g)))
                for g in rekkef:
                    self._flytt_inn(self.f, deres, g)
                resultat = deres
            if send:
                ny_v = fjern + 1
                tmp = st["modell"] + ".tmp.ifc"
                resultat.write(tmp)
                os.replace(tmp, st["modell"])
                _skriv(st["versjon"], {"versjon": ny_v, "endret": _naa(), "av": meg})
                logg = _les(st["logg"], [])
                ant = (len(endret["lagtTil"]) + len(endret["endret"]) + len(endret["slettet"])) if endret else 0
                logg.append({"versjon": ny_v, "bruker": meg, "tid": _naa(), "melding": melding or "", "antall": ant})
                _skriv(st["logg"], logg)
                res = _les(st["res"], {})
                for g in list(res):
                    if res[g].get("bruker") == meg:
                        del res[g]
                _skriv(st["res"], res)
                self.sam["res"] = res
            else:
                ny_v = fjern
            shutil.copyfile(st["modell"], self.sam["base"])
        self.sam["versjon"] = ny_v
        if resultat is not self.f:
            self.f = resultat
            self._etter_lasting()
        self.angre, self.gjor_om = [], []
        return {**self.samarbeid_status(), "flettet": resultat is not None, "endringer": endret}

    def _mine_endringer(self, base, mine):
        from ifcdiff import IfcDiff
        d = IfcDiff(base, mine, relationships=["geometry", "attributes", "type", "property", "container", "classification"])
        d.diff()
        endret = set(d.change_register.keys())
        # dører og vinduer følger veggen sin, og hull følger delen de sitter i
        return {"lagtTil": sorted(d.added_elements), "slettet": sorted(d.deleted_elements), "endret": sorted(endret)}

    # ---------- flytting av en del fra én fil til en annen ----------
    def _flytt_inn(self, kilde, maal, gid):
        el = kilde.by_guid(gid)
        try:
            gammel = maal.by_guid(gid)
            for r in getattr(gammel, "HasOpenings", []) or []:
                try:
                    API("root.remove_product", maal, product=r.RelatedOpeningElement)
                except Exception:
                    pass
            API("root.remove_product", maal, product=gammel)
        except RuntimeError:
            pass
        kart = {}
        ny = self._kopier(kilde, maal, el, kart, rot=el)
        self._kopier_relasjoner(kilde, maal, el, ny, kart)
        # hull i delen (dører og vinduer i en vegg)
        for r in getattr(el, "HasOpenings", []) or []:
            o = r.RelatedOpeningElement
            try:
                API("root.remove_product", maal, product=maal.by_guid(o.GlobalId))
            except Exception:
                pass
            no = self._kopier(kilde, maal, o, kart, rot=o)
            maal.create_entity("IfcRelVoidsElement", ifcopenshell.guid.new(), None, None, None, ny, no)
            for fr in getattr(o, "HasFillings", []) or []:
                try:
                    dor = maal.by_guid(fr.RelatedBuildingElement.GlobalId)
                except RuntimeError:
                    continue
                for gml in list(getattr(dor, "FillsVoids", []) or []):
                    maal.remove(gml)
                maal.create_entity("IfcRelFillsElement", ifcopenshell.guid.new(), None, None, None, no, dor)
        # en dør eller et vindu: koble til hullet hvis det finnes
        for fr in getattr(el, "FillsVoids", []) or []:
            try:
                no = maal.by_guid(fr.RelatingOpeningElement.GlobalId)
                maal.create_entity("IfcRelFillsElement", ifcopenshell.guid.new(), None, None, None, no, ny)
            except RuntimeError:
                pass
        return ny

    def _kopier_relasjoner(self, kilde, maal, el, ny, kart):
        for rel in kilde.get_inverse(el):
            if not rel.is_a("IfcRelationship") or rel.is_a("IfcRelVoidsElement") or rel.is_a("IfcRelFillsElement"):
                continue
            try:
                eksisterende = maal.by_guid(rel.GlobalId)
            except RuntimeError:
                eksisterende = None
            if eksisterende is not None:
                # samme relasjon finnes: legg delen inn i listen der (f.eks. etasjen eller typen)
                for i, verdi in enumerate(rel):
                    if isinstance(verdi, tuple) and any(getattr(x, "id", lambda: None)() == el.id() for x in verdi if hasattr(x, "id")):
                        lst = list(eksisterende[i] or [])
                        if ny not in lst:
                            lst.append(ny)
                            eksisterende[i] = tuple(lst)
                continue
            # ny relasjon: bare med delen selv og ting som finnes (eller kan kopieres) i målfila
            args = []
            for verdi in rel:
                if isinstance(verdi, tuple):
                    args.append(tuple(self._kopier(kilde, maal, x, kart) if isinstance(x, ifcopenshell.entity_instance) else x
                                      for x in verdi if not isinstance(x, ifcopenshell.entity_instance) or x == el or not x.is_a("IfcProduct")
                                      or _finnes(maal, x)))
                elif isinstance(verdi, ifcopenshell.entity_instance):
                    args.append(self._kopier(kilde, maal, verdi, kart) if verdi != el else ny)
                else:
                    args.append(verdi)
            try:
                maal.create_entity(rel.is_a(), *args)
            except Exception:
                pass

    def _kopier(self, kilde, maal, x, kart, rot=None):
        if x.id() in kart:
            return kart[x.id()]
        if x.is_a("IfcRoot") and x is not rot and x != rot:
            try:
                y = maal.by_guid(x.GlobalId)
                kart[x.id()] = y
                return y
            except RuntimeError:
                pass
        if x.is_a("IfcOwnerHistory"):
            return None
        if x.is_a("IfcGeometricRepresentationContext"):
            for c in maal.by_type(x.is_a()):
                if (c.ContextType, getattr(c, "ContextIdentifier", None), getattr(c, "TargetView", None)) == \
                        (x.ContextType, getattr(x, "ContextIdentifier", None), getattr(x, "TargetView", None)):
                    kart[x.id()] = c
                    return c
        if x.is_a("IfcUnitAssignment") or x.is_a("IfcNamedUnit"):
            for c in maal.by_type(x.is_a()):
                if c.is_a("IfcUnitAssignment") or (getattr(c, "UnitType", None) == getattr(x, "UnitType", None)):
                    kart[x.id()] = c
                    return c
        if x.is_a("IfcMaterial"):
            for c in maal.by_type("IfcMaterial"):
                if c.Name == x.Name:
                    kart[x.id()] = c
                    return c
        if x.is_a("IfcLocalPlacement"):
            # plassering relativt til en etasje eller et bygg som finnes i målfila: bruk den
            for p in getattr(x, "PlacesObject", []) or []:
                if p != rot and p.is_a("IfcRoot"):
                    try:
                        y = maal.by_guid(p.GlobalId).ObjectPlacement
                        kart[x.id()] = y
                        return y
                    except RuntimeError:
                        pass
        args = []
        for verdi in x:
            args.append(self._konverter(kilde, maal, verdi, kart))
        y = maal.create_entity(x.is_a(), *args)
        kart[x.id()] = y
        return y

    def _konverter(self, kilde, maal, v, kart):
        if isinstance(v, ifcopenshell.entity_instance):
            return self._kopier(kilde, maal, v, kart)
        if isinstance(v, tuple):
            return tuple(self._konverter(kilde, maal, x, kart) for x in v)
        return v


def _finnes(f, x):
    try:
        f.by_guid(x.GlobalId)
        return True
    except Exception:
        return False


def _prioritet(el):
    """Typer og romstruktur først, så vegger og dekker, så det som sitter i dem."""
    if el.is_a("IfcTypeObject"):
        return 0
    if el.is_a("IfcSpatialStructureElement") or el.is_a("IfcSpatialElement"):
        return 1
    if el.is_a("IfcOpeningElement"):
        return 4
    if el.is_a("IfcDoor") or el.is_a("IfcWindow"):
        return 5
    if el.is_a("IfcElement"):
        return 2
    return 3


def _naa():
    return datetime.datetime.now().isoformat(timespec="seconds")
