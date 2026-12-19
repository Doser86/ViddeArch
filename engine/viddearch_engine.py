#!/usr/bin/env python3
# ViddeArch – motoren. Leser og skriver IFC med IfcOpenShell. IFC er programmets egen filtype:
# fila som åpnes er fila som endres og lagres.
#
# Snakker med Electron over stdin/stdout, én JSON-melding per linje:
#   inn:  {"id": 1, "cmd": "wall", "args": {...}}
#   ut:   {"id": 1, "ok": true, "result": {...}}  eller  {"id": 1, "ok": false, "error": "..."}
#   ut:   {"event": "meshes", "data": {...}}  (geometri strømmes i biter mens en modell lastes)
#
# Alle lengder mellom motoren og skjermbildet er i meter. Motoren regner om til prosjektets enhet.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.

import base64
import json
import math
import re
import multiprocessing
import os
import sys
import traceback

import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.geom
import ifcopenshell.guid
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl
import ifcopenshell.util.shape_builder
import ifcopenshell.util.unit as uunit
import ifcopenshell.util.representation as urep

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from del2 import Del2, TakTilpasning, BIBLIOTEK  # noqa: E402
from tegning import Tegning, Underlag  # noqa: E402
from elektro import Elektro  # noqa: E402
from lister import Lister  # noqa: E402
from kontroll import Kontroll  # noqa: E402
from vvs import VVS  # noqa: E402
from energi import Energi  # noqa: E402
from samarbeid import Samarbeid  # noqa: E402
from tegneverktoy import Tegneverktoy, Tilleggsverktoy  # noqa: E402
from interior import Interior  # noqa: E402
from trapper import Trapper  # noqa: E402
from dokument import Dokument, Tilgjengelighet, Planvisning  # noqa: E402
from norsk import Norsk  # noqa: E402
from redigering import Redigering  # noqa: E402
from sjikt import Sjikt, SjiktSkjot  # noqa: E402
from moduler import Moduler  # noqa: E402
from importer import Import, EgneObjekter  # noqa: E402
from former import Former  # noqa: E402
from layoutbok import Layoutbok
from materialer import Materialer  # noqa: E402
from soner import Soner  # noqa: E402
from veileder import Veileder  # noqa: E402
from tittelfelt import Tittelfelt  # noqa: E402
from situasjon import Situasjon  # noqa: E402
from lag import Lag  # noqa: E402
from bruksenheter import Bruksenheter  # noqa: E402
from penner import Penner  # noqa: E402
from anno2d import Anno2D, Trim  # noqa: E402
from omriss import Omriss  # noqa: E402
from ordne import Ordne, VeggHjorne  # noqa: E402
from endre import Endre, EndreTak, Takvindu, EndreTrapp, SnuAapning  # noqa: E402
from visninger import Visninger  # noqa: E402
from skjoter import Skjoter, Trappehull, DekkeKant, HimlingSoyle  # noqa: E402
from historikk import Historikk, Steg  # noqa: E402
from arbeidsark import Arbeidsark  # noqa: E402
from hjornevindu import Hjornevindu  # noqa: E402
from bjelkehull import Bjelkehull  # noqa: E402
from nokkel import Nokkel  # noqa: E402
from maalstil import Maalstil, AssosiativeMaal  # noqa: E402
from automaal import Automaal  # noqa: E402
from etasjeoppsett import Etasjeoppsett  # noqa: E402
from hjornekasse import Hjornekasser  # noqa: E402
from vegg_snu import VeggSnu  # noqa: E402
from typebehandler2 import TypebehandlerParam  # noqa: E402
from morph import Morph  # noqa: E402
from enheter import Enheter, tolk_lengde  # noqa: E402
from seo import Bolsk, BolskForm  # noqa: E402
from skall import Skall, SkallTilpasning  # noqa: E402
from veggende import Veggende  # noqa: E402
from oppriss_markor import OpprissMarkor  # noqa: E402
from profiler import Profiler  # noqa: E402
from komplekse_profiler import KompleksProfil, SkraaVegg  # noqa: E402
from fall import Fall  # noqa: E402
from skyggediagram import Skyggediagram  # noqa: E402
from skaler import Skaler  # noqa: E402
from omriss import BueKantRadius  # noqa: E402
from eksploder import Eksploder  # noqa: E402
from anno2d import ForlengLinje  # noqa: E402
from dokument import Sproyte  # noqa: E402
from regelkontroll import Regelkontroll  # noqa: E402
from spiraltrapp import Spiraltrapp  # noqa: E402
from skjema import Skjema  # noqa: E402
from egenskaper import Egenskapsbehandler  # noqa: E402
from takrenner import Takrenner  # noqa: E402
from skorstein import Skorstein  # noqa: E402
from solceller import Solceller  # noqa: E402
from trapperekkverk import Trapperekkverk  # noqa: E402
from fundament import Fundament  # noqa: E402
from balkong import Balkong  # noqa: E402
from attikk import Attikk  # noqa: E402
from sjakt import Sjakt  # noqa: E402
from kantbord import Kantbord  # noqa: E402
from innredning import Innredning as Kjokken  # noqa: E402  (erstatter den gamle kjøkkenraden)
from takplan import Takplan  # noqa: E402
from anno2d import Visningsrekkefolge  # noqa: E402
from tekststiler import Tekststiler  # noqa: E402
from linjetyper import Linjetyper  # noqa: E402
from attributter import Attributter  # noqa: E402
from kameraer import Kameraer  # noqa: E402
from designalternativer import Designalternativer  # noqa: E402
from farger import Farger  # noqa: E402
from arbeidstegning import Arbeidstegning  # noqa: E402
from fylltyper import Fylltyper  # noqa: E402
from paneltyper import Paneltyper  # noqa: E402
from lyskilder import Lyskilder  # noqa: E402
from takutstyr import Takutstyr  # noqa: E402
from stenderverk import Stenderverk  # noqa: E402
from sperrer import Sperrer, Takstoler  # noqa: E402
from kappliste import Kappliste  # noqa: E402
from bjelkelag import Bjelkelag  # noqa: E402
from elementtegning import Elementtegning, Rammeplan, Montasjeplan  # noqa: E402
from opplettsverk import Opplettsverk  # noqa: E402
from landskap import Landskap  # noqa: E402
from interiorark import Interiorark  # noqa: E402
from himlingsplan import Himlingsplan  # noqa: E402
from armering import Armering  # noqa: E402
from byggegrop import Byggegrop  # noqa: E402
from laaste_maal import LaasteMaal  # noqa: E402
from flatemaling import Flatemaling  # noqa: E402
from faser import Faser  # noqa: E402
from georef import Georeferanse  # noqa: E402
from utsetting import Utsetting  # noqa: E402
from terrengimport import Terrengimport  # noqa: E402
from brann import Brann  # noqa: E402
from romning import Romning  # noqa: E402
from parkering import Parkering  # noqa: E402
from hullplan import Hullplan  # noqa: E402
from enhetsplan import Enhetsplan  # noqa: E402
from lyd import Lyd  # noqa: E402
from romkort import Romkort  # noqa: E402
from arealplan import Arealplan  # noqa: E402
from uu import UniversellUtforming  # noqa: E402
from modellkvalitet import Modellkvalitet, ModellkvalitetIds, ModellkvalitetForslag  # noqa: E402
from hoydekurver import Hoydekurver  # noqa: E402
from statikk import Statikk  # noqa: E402
from lastgrunnlag import Lastgrunnlag  # noqa: E402
from signering import Signering  # noqa: E402
from konverter import Konvertering  # noqa: E402
from plan_import import PlanImport  # noqa: E402
from ifc_sjekk import IfcSjekk  # noqa: E402
from dimensjonering import Dimensjonering  # noqa: E402
from mellom_bjelker import MellomBjelker  # noqa: E402
from gulv import GulvPaaDekke  # noqa: E402
from hjelpelinjer import Hjelpelinjer  # noqa: E402
from randsone import Randsone  # noqa: E402
from modellvisning import Modellvisning  # noqa: E402
from oversendelser import Oversendelser  # noqa: E402
from punktsky import Punktsky  # noqa: E402
from analytisk import Analytisk  # noqa: E402
from carport import Carport  # noqa: E402
from prosjektfil import Prosjektfil, er_prosjektfil  # noqa: E402
from veggskjot import Veggskjot  # noqa: E402
from utsparing import Utsparing  # noqa: E402
from takopplett import Takopplett  # noqa: E402
from sjikt3d import Sjikt3D  # noqa: E402
from verktoytyper import Verktoytyper  # noqa: E402
from typebehandler import Typebehandler  # noqa: E402
from innstillinger import Innstillinger  # noqa: E402
from vegetasjon import Vegetasjon, Terrengflater  # noqa: E402

VERSJON = "0.280.0"
API = ifcopenshell.api.run

# ---------------------------------------------------------------- utsending


# Protokollen går på den ekte stdout. Alt annet (biblioteker som skriver ut) sendes til stderr, så meldingene aldri ødelegges.
PROTO = sys.stdout
sys.stdout = sys.stderr


def send(obj):
    PROTO.write(json.dumps(obj, separators=(",", ":"), allow_nan=False, default=str) + "\n")
    PROTO.flush()


def b64(arr, dtype):
    return base64.b64encode(np.asarray(arr, dtype=dtype).tobytes()).decode("ascii")


# ---------------------------------------------------------------- modell


class Modell(Del2, TakTilpasning, Tegning, Underlag, Elektro, Lister, Kontroll, VVS, Energi, Samarbeid, Tegneverktoy, Tilleggsverktoy, Interior, Trapper, Dokument, Tilgjengelighet, Planvisning, Norsk, Redigering, Sjikt, SjiktSkjot, Moduler, Import, Former, Layoutbok, Materialer, Profiler, Soner, Veileder, Tittelfelt, Situasjon, Lag, Bruksenheter, Penner, Anno2D, Omriss, Ordne, Endre, EndreTak, Takvindu, EndreTrapp, Visninger, Skjoter, Trappehull, DekkeKant, HimlingSoyle, Historikk, VeggHjorne, Trim, Arbeidsark, Hjornevindu, Bjelkehull, Nokkel, Maalstil, AssosiativeMaal, Veggskjot, Utsparing, Takopplett, Sjikt3D, Verktoytyper, Typebehandler, Innstillinger, Vegetasjon, Terrengflater, Automaal, Etasjeoppsett, Hjornekasser, VeggSnu, SnuAapning, Prosjektfil, TypebehandlerParam, EgneObjekter, Morph, Enheter, Bolsk, BolskForm, Skall, SkallTilpasning, Veggende, OpprissMarkor, KompleksProfil, Fall, Skyggediagram, Skaler, BueKantRadius, Eksploder, ForlengLinje, Sproyte, Regelkontroll, Spiraltrapp, Skjema, SkraaVegg, Egenskapsbehandler, Takrenner, Skorstein, Solceller, Trapperekkverk, Fundament, Balkong, Attikk, Sjakt, Kantbord, Kjokken, Takplan, Carport, Visningsrekkefolge, Tekststiler, Linjetyper, Attributter, Kameraer, Designalternativer, Farger, Arbeidstegning, Fylltyper, Paneltyper, Lyskilder, Takutstyr, MellomBjelker, GulvPaaDekke, Hjelpelinjer, Randsone, Modellvisning, Oversendelser, Punktsky, Analytisk, Stenderverk, Sperrer, Kappliste, Bjelkelag, Elementtegning, Takstoler, Rammeplan, Montasjeplan, Opplettsverk, Konvertering, PlanImport, IfcSjekk, Dimensjonering, Landskap, Interiorark, Himlingsplan, Armering, Byggegrop, LaasteMaal, Flatemaling, Faser, Georeferanse, Utsetting, Terrengimport, Brann, Romning, Parkering, Hullplan, Enhetsplan, Lyd, Romkort, Arealplan, UniversellUtforming, Modellkvalitet, ModellkvalitetIds, ModellkvalitetForslag, Hoydekurver, Statikk, Lastgrunnlag, Signering):
    def __init__(self):
        self.f = None
        self.sti = None
        self.skala = 1.0  # prosjektenhet -> meter
        self.body = None
        self.angre = []  # liste med sett av GlobalId som en kommando berørte (parallelt med IfcOpenShell sin historikk)
        self.gjor_om = []
        self.endret = False

    # ---------- oppsett ----------
    def _etter_lasting(self):
        self.skala = uunit.calculate_unit_scale(self.f)
        self.body = urep.get_context(self.f, "Model", "Body", "MODEL_VIEW")
        if self.body is None:
            model = urep.get_context(self.f, "Model") or API("context.add_context", self.f, context_type="Model")
            self.body = API("context.add_context", self.f, context_type="Model", context_identifier="Body",
                            target_view="MODEL_VIEW", parent=model)
        self.f.set_history_size(200)
        self._del_store_materialkoblinger()
        self.angre, self.gjor_om = [], []
        self.endret = False

    def _del_store_materialkoblinger(self):
        """Eldre filer har én materialkobling med alt trevirket (tusenvis av stendere); den deles i mindre biter, så
        endringer i trevirket ikke må lagre hele lista i angreloggen. Samme betydning i IFC, bare flere koblinger."""
        import ifcopenshell.guid
        try:
            for rel in list(self.f.by_type("IfcRelAssociatesMaterial")):
                ro = list(rel.RelatedObjects or [])
                if len(ro) <= 400:
                    continue
                staver = [o for o in ro if o.is_a("IfcMember")]
                if len(staver) < 200:
                    continue
                rel.RelatedObjects = [o for o in ro if not o.is_a("IfcMember")] or staver[:1]
                rest = staver if rel.RelatedObjects[0] not in staver else staver[1:]
                for i in range(0, len(rest), 200):
                    self.f.createIfcRelAssociatesMaterial(ifcopenshell.guid.new(), None, None, None, rest[i:i + 200], rel.RelatingMaterial)
        except Exception:
            pass

    def ny(self, etasjer=2, etasjehoyde=3.0, navn="Nytt prosjekt", rader=None, nederste=0.0):
        f = API("project.create_file", version="IFC4")
        self.f = f
        self.ref = {}
        API("root.create_entity", f, ifc_class="IfcProject", name=navn)
        # Norsk praksis: millimeter
        mm = API("unit.add_si_unit", f, unit_type="LENGTHUNIT", prefix="MILLI")
        m2 = API("unit.add_si_unit", f, unit_type="AREAUNIT")
        m3 = API("unit.add_si_unit", f, unit_type="VOLUMEUNIT")
        API("unit.assign_unit", f, units=[mm, m2, m3])
        model = API("context.add_context", f, context_type="Model")
        API("context.add_context", f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=model)
        API("context.add_context", f, context_type="Model", context_identifier="Axis", target_view="GRAPH_VIEW", parent=model)
        plan = API("context.add_context", f, context_type="Plan")
        API("context.add_context", f, context_type="Plan", context_identifier="Annotation", target_view="PLAN_VIEW", parent=plan)
        prosjekt = f.by_type("IfcProject")[0]
        tomt = API("root.create_entity", f, ifc_class="IfcSite", name="Tomt")
        bygg = API("root.create_entity", f, ifc_class="IfcBuilding", name="Bygg")
        API("aggregate.assign_object", f, relating_object=prosjekt, products=[tomt])
        API("aggregate.assign_object", f, relating_object=tomt, products=[bygg])
        self.sti = None
        self._etter_lasting()
        if rader:
            kote = float(nederste or 0.0)
            for r in rader:
                e = self._ny_etasje(str(r.get("navn") or "Plan"), kote, bygg)
                self._pset(e, "ViddeArch_Etasje", {"Hoyde": float(r.get("hoyde") or 3.0)})
                kote += float(r.get("hoyde") or 3.0)
        else:
            for i in range(int(etasjer)):
                self._ny_etasje(f"Plan {i + 1}", i * float(etasjehoyde), bygg)
        self._standardtyper()
        self.f.set_history_size(200)
        self.angre, self.gjor_om = [], []
        self.endret = False

    def aapne(self, sti):
        self.f = ifcopenshell.open(sti)
        self.ref = {}
        self.sti = sti
        self._etter_lasting()
        # filer laget før 0.54 har gjærede hjørner: gjør dem om til butt-skjøt (slik vegger bygges)
        rettet = 0
        for w in self.f.by_type("IfcWall"):
            try:
                rettet += bool(self._butt_profil(w))
            except Exception:
                pass
        if rettet:
            self.endret = True

    def lagre(self, sti=None):
        sti = sti or self.sti
        if not sti:
            raise ValueError("Mangler filnavn")
        try:
            self.tildel_standardlag()  # alle deler får et IFC-lag, så andre program kan slå lag av og på
        except Exception:
            pass
        try:
            self.oppdater_formler()  # formel-egenskapene får oppdaterte verdier i IFC
        except Exception:
            pass
        self.f.write(sti)
        self.sti = sti
        self.endret = False
        return sti

    # ---------- enheter ----------
    def tilp(self, meter):  # meter -> prosjektenhet
        return float(meter) / self.skala

    def tilm(self, verdi):  # prosjektenhet -> meter
        return float(verdi) * self.skala

    # ---------- transaksjoner ----------
    def oppdater_takvegger(self, berort):
        ut = set()
        tak = []
        for g in berort or []:
            try:
                el = self.f.by_guid(g)
            except RuntimeError:
                continue
            if el.is_a("IfcRoof"):
                tak.append(g)
        for g in tak:
            vegger = [w.GlobalId for w in self.f.by_type("IfcWall") if (uel.get_pset(w, "ViddeArch_TilpassTak") or {}).get("Tak") == g]
            if vegger:
                try:
                    r = self.tilpass_til_tak(vegger, g)
                    ut |= set(r[1]) if isinstance(r, tuple) else set()
                except Exception:
                    pass
        return ut

    def kjor(self, fn):
        """Kjører en endring som én angre-bar handling. fn returnerer (resultat, sett med berørte GlobalId).
        Kall inne i et annet kjor() blir del av den ytre handlingen, så sammensatte endringer angres med ett trykk."""
        if getattr(self, "_i_kjor", False):
            return fn()
        self._i_kjor = True
        try:
            return self._kjor_ytre(fn)
        finally:
            self._i_kjor = False

    def _kjor_ytre(self, fn):
        self.f.begin_transaction()
        self._mat_ko = {}
        try:
            res, berort = fn()
            try:
                berort = set(berort) | self.oppdater_bolske(berort)   # hull fra flyttede/endrede operatorer følger med
            except Exception:
                pass
            try:
                berort = set(berort) | self.oppdater_veggender(berort)   # rund/skrå veggende legges på igjen etter ombygging
            except Exception:
                pass
            try:
                berort = set(berort) | self.oppdater_kledning(berort)    # panelprofilen følger veggen og åpningene
            except Exception:
                pass
            try:
                berort = set(berort) | self.oppdater_randsone(berort)    # L-elementene følger dekket
            except Exception:
                pass
            try:
                berort = set(berort) | self.oppdater_takvegger(berort)   # veggene følger taket når det flyttes eller endres
            except Exception:
                pass
            try:
                berort = set(berort) | self.oppdater_stenderverk(berort)  # stenderverket følger veggen og åpningene
            except Exception:
                pass
            try:
                berort = set(berort) | self.oppdater_bjelkelag(berort)   # bjelkelaget følger dekket og hull i det
            except Exception:
                pass
            try:
                berort = set(berort) | self.oppdater_sperrer(berort)     # sperrene fjernes med taket og følger hull i det
            except Exception:
                pass
            try:
                berort = set(berort) | self.oppdater_gulv(berort)        # gulvet på dekket følger dekket og veggene
            except Exception:
                pass
            self._tom_mat_ko()
            if getattr(self, "sam", None):
                self.samarbeid_sjekk(berort)
        except Exception:
            self._mat_ko = None
            self.f.end_transaction()
            self.f.undo()
            raise
        self.f.end_transaction()
        self.angre.append(Steg(berort, self._stegnavn()))
        self.gjor_om.clear()
        self.endret = True
        return res, berort

    def angre_en(self):
        if not self.angre:
            return []
        berort = self.angre.pop()
        self.f.undo()
        self.gjor_om.append(berort)
        self.endret = True
        return list(berort)

    def gjor_om_en(self):
        if not self.gjor_om:
            return []
        berort = self.gjor_om.pop()
        self.f.redo()
        self.angre.append(berort)
        self.endret = True
        return list(berort)

    # ---------- romstruktur ----------
    def _bygg(self):
        b = self.f.by_type("IfcBuilding")
        if b:
            return b[0]
        tomt = (self.f.by_type("IfcSite") or [None])[0]
        b = API("root.create_entity", self.f, ifc_class="IfcBuilding", name="Bygg")
        API("aggregate.assign_object", self.f, relating_object=tomt or self.f.by_type("IfcProject")[0], products=[b])
        return b

    def _ny_etasje(self, navn, kote_m, bygg=None):
        e = API("root.create_entity", self.f, ifc_class="IfcBuildingStorey", name=navn)
        e.Elevation = self.tilp(kote_m)
        API("aggregate.assign_object", self.f, relating_object=bygg or self._bygg(), products=[e])
        m = np.eye(4)
        m[2][3] = self.tilp(kote_m)
        API("geometry.edit_object_placement", self.f, product=e, matrix=m, is_si=False)
        return e

    def etasjer(self):
        ut = []
        for e in self.f.by_type("IfcBuildingStorey"):
            kote = e.Elevation
            if kote is None:
                try:
                    kote = upl.get_local_placement(e.ObjectPlacement)[2][3]
                except Exception:
                    kote = 0.0
            ut.append({"id": e.GlobalId, "navn": e.Name or "", "kote": self.tilm(kote or 0)})
        ut.sort(key=lambda x: x["kote"])
        for i, e in enumerate(ut):
            if i + 1 < len(ut):
                e["hoyde"] = ut[i + 1]["kote"] - e["kote"]
            else:
                try:
                    e["hoyde"] = self._lagret_hoyde(self.f.by_guid(e["id"])) or 3.0
                except Exception:
                    e["hoyde"] = 3.0
        return ut

    def etasje(self, gid):
        try:
            e = self.f.by_guid(gid)
        except (RuntimeError, TypeError):
            raise ValueError("Etasjen finnes ikke lenger") from None
        if e.is_a("IfcGroup") and e.ObjectType == "ARBEIDSARK":
            raise ValueError("Et arbeidsark er bare for 2D-tegning (linjer, tekst, mål, skravur). Modelldeler tegnes i en etasje.")
        if not e.is_a("IfcBuildingStorey"):
            raise ValueError("Ikke en etasje")
        return e

    def etasje_kote(self, e):
        for s in self.etasjer():
            if s["id"] == e.GlobalId:
                return s["kote"]
        return 0.0

    # ---------- materialer og typer ----------
    def _materiale(self, navn, kategori, farge):
        for m in self.f.by_type("IfcMaterial"):
            if m.Name == navn:
                return m
        import materialer as _mb
        d = _mb.oppslag(navn)
        if d:
            kategori, farge = d["k"], d["f"]
        m = API("material.add_material", self.f, name=navn, category=kategori)
        try:
            self._mat_egenskaper(m)
        except Exception:
            pass
        stil = API("style.add_style", self.f, name=navn)
        API("style.add_surface_style", self.f, style=stil, ifc_class="IfcSurfaceStyleShading",
            attributes={"SurfaceColour": {"Name": None, "Red": farge[0], "Green": farge[1], "Blue": farge[2]}})
        API("style.assign_material_style", self.f, material=m, style=stil, context=self.body)
        return m

    def _lagtype(self, klasse, navn, lag, retning=None):
        t = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
        sett = API("material.add_material_set", self.f, name=navn, set_type="IfcMaterialLayerSet")
        for (matnavn, kat, farge, tykkelse_m) in lag:
            m = self._materiale(matnavn, kat, farge)
            ly = API("material.add_layer", self.f, layer_set=sett, material=m)
            API("material.edit_layer", self.f, layer=ly, attributes={"LayerThickness": self.tilp(tykkelse_m)})
        API("material.assign_material", self.f, products=[t], type="IfcMaterialLayerSet", material=sett)
        return t

    def _standardtyper(self):
        """Prosjektmalen: norske standardtyper for vegger, dekker, tak, dører og vinduer (se mal.py)."""
        import mal

        import materialer as _mb

        def lag(liste):
            ut = []
            for m, t in liste:
                m = _mb.ALIAS.get(m, m)
                d = _mb.oppslag(m)
                k, f = (d["k"], d["f"]) if d else mal.MAT.get(m, ("", (0.8, 0.8, 0.8)))
                ut.append((m, k, f, t))
            return ut

        def egenskaper(t, navn, verdier):
            if verdier:
                ps = API("pset.add_pset", self.f, product=t, name=navn)
                API("pset.edit_pset", self.f, pset=ps, properties=verdier)

        for navn, (gruppe, lagliste, felles) in mal.VEGGER.items():
            t = self._lagtype("IfcWallType", navn, lag(lagliste))
            egenskaper(t, "Pset_WallCommon", felles)
            egenskaper(t, "ViddeArch_Type", {"Gruppe": gruppe})
        for navn, (gruppe, lagliste, pt) in list(mal.DEKKER.items()) + list(mal.TAK.items()):
            t = self._lagtype("IfcSlabType", navn, lag(lagliste))
            try:
                t.PredefinedType = pt
            except Exception:
                pass
            egenskaper(t, "ViddeArch_Type", {"Gruppe": gruppe})
        for navn, (b, h, slag, ute) in mal.DORER.items():
            t = API("root.create_entity", self.f, ifc_class="IfcDoorType", name=navn)
            try:
                t.OperationType = slag
                t.PredefinedType = "DOOR"
            except Exception:
                pass
            egenskaper(t, "Pset_DoorCommon", {"IsExternal": ute})
            egenskaper(t, "ViddeArch_Type", {"Gruppe": "Ytterdør" if ute else "Innerdør", "Bredde": b, "Hoyde": h})
        for navn, (b, h, br) in mal.VINDUER.items():
            t = API("root.create_entity", self.f, ifc_class="IfcWindowType", name=navn)
            egenskaper(t, "Pset_WindowCommon", {"IsExternal": True})
            egenskaper(t, "ViddeArch_Type", {"Gruppe": "Vindu", "Bredde": b, "Hoyde": h, "Brystning": br})

    def alle(self, klasse):
        try:
            return self.f.by_type(klasse)
        except RuntimeError:  # klassen finnes ikke i dette skjemaet (f.eks. IfcDoorType i IFC2X3)
            return []

    def typer(self):
        ut = []
        for klasse in ("IfcWallType", "IfcSlabType", "IfcRoofType", "IfcDoorType", "IfcWindowType", "IfcDoorStyle", "IfcWindowStyle"):
            for t in self.alle(klasse):
                d = uel.get_pset(t, "ViddeArch_Type") or {}
                mat = uel.get_material(t)
                lag = []
                if mat is not None and mat.is_a("IfcMaterialLayerSet"):
                    for l in mat.MaterialLayers:
                        lag.append({"materiale": l.Material.Name if l.Material else "", "tykkelse": self.tilm(l.LayerThickness or 0),
                                    "farge": self._mat_farge(l.Material) if l.Material else None})
                ut.append({"id": t.GlobalId, "klasse": {"IfcDoorStyle": "IfcDoorType", "IfcWindowStyle": "IfcWindowType"}.get(klasse, klasse),
                           "navn": t.Name or "", "tykkelse": self.type_tykkelse(t), "gruppe": d.get("Gruppe") or "", "lag": lag,
                           "bredde": d.get("Bredde"), "hoyde": d.get("Hoyde"), "brystning": d.get("Brystning"),
                           "slag": getattr(t, "OperationType", None), "type": uel.get_predefined_type(t),
                           "brukt": len(uel.get_types(t) or []), "egen": d.get("Gruppe") == "Egne typer"})
        return ut

    def _mat_farge(self, m):
        try:
            for rep in getattr(m, "HasRepresentation", []) or []:
                for r in rep.Representations:
                    for it in r.Items:
                        for st in it.Styles:
                            for s_ in getattr(st, "Styles", None) or [st]:
                                c = getattr(s_, "SurfaceColour", None)
                                if c is not None:
                                    return [c.Red, c.Green, c.Blue]
        except Exception:
            pass
        return None

    def type_tykkelse(self, t):
        mat = uel.get_material(t)
        if mat and mat.is_a("IfcMaterialLayerSet"):
            return self.tilm(sum(l.LayerThickness or 0 for l in mat.MaterialLayers))
        return None

    def lag_type(self, klasse, navn, lag):
        if klasse not in ("IfcWallType", "IfcSlabType"):
            raise ValueError("Ukjent typeklasse")

        def fn():
            t = self._lagtype(klasse, navn, [(l["materiale"], l.get("kategori") or "", tuple(l.get("farge") or (0.8, 0.8, 0.8)), float(l["tykkelse"])) for l in lag])
            return {"id": t.GlobalId}, []
        return self.kjor(fn)[0]

    # ---------- hjelp ----------
    def _beholder(self, el):
        return uel.get_container(el)

    def _vegg_akse(self, vegg):
        """Veggens akse i verdenskoordinater (meter): start, slutt, lengde, tykkelse."""
        mat = upl.get_local_placement(vegg.ObjectPlacement)
        akse = urep.get_representation(vegg, "Plan", "Axis", "GRAPH_VIEW") or urep.get_representation(vegg, "Model", "Axis", "GRAPH_VIEW")
        lengde = None
        if akse:
            pts = []
            for it in akse.Items:
                if it.is_a("IfcPolyline"):
                    pts = [p.Coordinates for p in it.Points]
                elif it.is_a("IfcIndexedPolyCurve"):
                    pts = it.Points.CoordList
            if len(pts) >= 2:
                x0, x1 = pts[0][0], pts[-1][0]
                lengde = abs(x1 - x0)
        if lengde is None:
            q = uel.get_pset(vegg, "Qto_WallBaseQuantities") or {}
            lengde = q.get("Length")
        if lengde is None:
            return None
        o = mat[:, 3][:3]
        x = mat[:, 0][:3]
        start = o * self.skala
        slutt = (o + x * lengde) * self.skala
        return start, slutt, lengde * self.skala, self._vegg_tykkelse(vegg)

    def _sjiktgrenser(self, vegg):
        """Grensene mellom sjiktene i veggen (meter i veggens y-retning), uten ytterflatene – til festing av mål og linjer."""
        try:
            for rel in vegg.HasAssociations or []:
                if rel.is_a("IfcRelAssociatesMaterial") and rel.RelatingMaterial.is_a("IfcMaterialLayerSetUsage"):
                    u = rel.RelatingMaterial
                    off = self.tilm(u.OffsetFromReferenceLine or 0)
                    tyk = [self.tilm(l.LayerThickness or 0) for l in u.ForLayerSet.MaterialLayers]
                    sign = 1 if u.DirectionSense == "POSITIVE" else -1
                    ut, acc = [], 0.0
                    for t_ in tyk[:-1]:
                        acc += t_
                        if t_ > 1e-6:
                            ut.append(round(off + sign * acc, 5))
                    return ut
        except Exception:
            pass
        return []

    def _bue_ramme(self, v, avstand, bredde):
        """For en buet vegg: (plassering, tykkelse, buelengde, avstand, pil) slik at en åpning kan settes inn som i en rett vegg.
        x langs tangenten i gangretningen, y mot venstre (inn i veggen), origo på ytterlivet slik at x = avstand gir senter."""
        b = uel.get_pset(v, "ViddeArch_Bue") or {}
        cx, cy = map(float, str(b["Senter"]).split(","))
        R, a0, a1 = float(b["Radius"]), float(b["Fra"]), float(b["Til"])
        ret = 1.0 if a1 > a0 else -1.0
        T = self._vegg_tykkelse(v) or 0.2
        off = {"ute": 0.0, "senter": -T / 2, "inne": -T}.get(b.get("Ref") or "ute", 0.0)
        r0 = R - ret * off
        L = abs(a1 - a0) * r0
        if bredde >= min(L, 2 * r0 * 0.9):
            raise ValueError("Åpningen er for bred for den buede veggen")
        avstand = max(bredde / 2, min(L - bredde / 2, avstand))
        th = a0 + ret * avstand / r0
        X = np.array([-math.sin(th), math.cos(th), 0.0]) * ret
        Y = np.array([-X[1], X[0], 0.0])
        Pm = np.array([cx + r0 * math.cos(th), cy + r0 * math.sin(th), 0.0])
        mv = upl.get_local_placement(v.ObjectPlacement)
        O = Pm - X * avstand
        M_ = np.eye(4)
        M_[:3, 0], M_[:3, 1], M_[:3, 2] = X, Y, (0.0, 0.0, 1.0)
        M_[:3, 3] = [self.tilp(O[0]), self.tilp(O[1]), mv[2, 3]]
        rr = max(r0, r0 - ret * T)
        pil = rr - math.sqrt(max(rr * rr - (bredde / 2) ** 2, 0.0))
        return M_, T, L, avstand, pil + 0.01

    def _vegg_y0(self, vegg):
        """Hvor veggkroppen begynner i veggens egen y-retning (meter). Våre vegger: 0. Andre program legger ofte aksen i midten."""
        try:
            for rel in vegg.HasAssociations or []:
                if rel.is_a("IfcRelAssociatesMaterial") and rel.RelatingMaterial.is_a("IfcMaterialLayerSetUsage"):
                    u = rel.RelatingMaterial
                    off = self.tilm(u.OffsetFromReferenceLine or 0)
                    T = self.tilm(sum(l.LayerThickness or 0 for l in u.ForLayerSet.MaterialLayers))
                    return off if u.DirectionSense == "POSITIVE" else off - T
        except Exception:
            pass
        try:
            s = ifcopenshell.geom.settings()
            s.set("use-world-coords", False)
            s.set("disable-opening-subtractions", True)
            v = np.asarray(ifcopenshell.geom.create_shape(s, vegg).geometry.verts).reshape(-1, 3)
            return float(v[:, 1].min())
        except Exception:
            return 0.0

    def _vegg_tykkelse(self, vegg):
        """Tykkelse fra lagene (på veggen eller typen), ellers målt fra 3D-formen i veggens egen y-retning."""
        mat = uel.get_material(vegg, should_skip_usage=True)
        if mat is not None and mat.is_a("IfcMaterialLayerSet"):
            return self.tilm(sum(l.LayerThickness or 0 for l in mat.MaterialLayers))
        try:
            s = ifcopenshell.geom.settings()
            s.set("use-world-coords", False)
            s.set("disable-opening-subtractions", True)
            v = np.asarray(ifcopenshell.geom.create_shape(s, vegg).geometry.verts).reshape(-1, 3)
            return float(v[:, 1].max() - v[:, 1].min())
        except Exception:
            return None

    # ---------- elementer ----------
    def vegg(self, p1, p2, etasje_id, type_id=None, hoyde=None, ref="ute"):
        e = self.etasje(etasje_id)
        kote = self.etasje_kote(e)
        t = self._type_eller_feil(type_id, "Veggtypen")
        auto_hoyde = hoyde is None
        if hoyde is None:
            hoyde = next((s["hoyde"] for s in self.etasjer() if s["id"] == etasje_id), 3.0)
        lengde = math.dist(p1, p2)
        if lengde < 0.01:
            raise ValueError("Veggen er for kort")

        def fn():
            v = API("root.create_entity", self.f, ifc_class="IfcWallStandardCase" if self.f.schema == "IFC2X3" else "IfcWall", name="Vegg",
                    predefined_type=None if self.f.schema == "IFC2X3" else "STANDARD")
            if t:
                API("type.assign_type", self.f, related_objects=[v], relating_type=t)
            if not uel.get_material(v, should_skip_usage=False):
                sett = API("material.add_material_set", self.f, name="Vegg 200", set_type="IfcMaterialLayerSet")
                ly = API("material.add_layer", self.f, layer_set=sett, material=self._materiale("Generisk", "", (0.85, 0.85, 0.85)))
                API("material.edit_layer", self.f, layer=ly, attributes={"LayerThickness": self.tilp(0.2)})
                API("material.assign_material", self.f, products=[v], type="IfcMaterialLayerSetUsage", material=sett)
            self._plasser_vegg(v, p1, p2, kote)
            API("spatial.assign_container", self.f, relating_structure=e, products=[v])
            # referanselinje: ute = lagene til venstre for linjen, inne = til høyre, senter = midt på
            if ref in ("senter", "inne"):
                for rel in v.HasAssociations or []:
                    if rel.is_a("IfcRelAssociatesMaterial") and rel.RelatingMaterial.is_a("IfcMaterialLayerSetUsage"):
                        u = rel.RelatingMaterial
                        T = sum(l.LayerThickness or 0 for l in u.ForLayerSet.MaterialLayers)
                        u.OffsetFromReferenceLine = -T / 2 if ref == "senter" else -T
            API("geometry.regenerate_wall_representation", self.f, wall=v, length=lengde, height=float(hoyde))
            if auto_hoyde:
                self._pset(v, "ViddeArch_Topp", {"TilEtasjenOver": True})
            berort = {v.GlobalId}
            berort |= self._koble_hjorner(v)
            berort |= self.tilpass_vegger_til_dekker([v])
            # står veggen under et tak i samme etasje, føres den opp til taket
            for tak in self.f.by_type("IfcRoof"):
                try:
                    if uel.get_container(tak) == self._beholder(v) and v in self._vegger_under_tak(tak):
                        res = self.tilpass_til_tak([v.GlobalId], tak.GlobalId)
                        berort |= set(res[1]) if isinstance(res, tuple) else set()
                except Exception:
                    pass
            return {"id": v.GlobalId}, berort
        return self.kjor(fn)

    def _plasser_vegg(self, v, p1, p2, kote):
        d = np.array(p2, float) - np.array(p1, float)
        d /= np.linalg.norm(d)
        m = np.array([[d[0], -d[1], 0, p1[0]], [d[1], d[0], 0, p1[1]], [0, 0, 1, kote], [0, 0, 0, 1]], dtype=float)
        API("geometry.edit_object_placement", self.f, product=v, matrix=m, is_si=True)

    def _koble_hjorner(self, v):
        """Kobler veggen til andre vegger i samme etasje når endepunktene møtes, og bygger hjørnene på nytt."""
        berort = set()
        a = self._vegg_akse(v)
        if not a:
            return berort
        s1, e1 = a[0][:2], a[1][:2]
        beh = self._beholder(v)
        for w in self.f.by_type("IfcWall"):
            if w == v or self._beholder(w) != beh:
                continue
            b = self._vegg_akse(w)
            if not b:
                continue
            s2, e2 = b[0][:2], b[1][:2]
            tol = 0.02 + max(a[3] or 0.2, b[3] or 0.2)
            if min(math.dist(p, q) for p in (s1, e1) for q in (s2, e2)) <= tol:
                try:
                    API("geometry.connect_wall", self.f, wall1=v, wall2=w)
                    berort.add(w.GlobalId)
                except Exception:
                    pass
                continue
            # T-skjøt: en veggende ligger på (eller inne i) den andre veggen, midt på – veggen kuttes mot den andre veggen
            for (ende, andre, en_vegg, andre_vegg, akse_andre) in ((s1, e1, v, w, (s2, e2)), (e1, s1, v, w, (s2, e2)), (s2, e2, w, v, (s1, e1)), (e2, s2, w, v, (s1, e1))):
                p0, p1 = np.array(akse_andre[0], float), np.array(akse_andre[1], float)
                d = p1 - p0
                L = float(np.linalg.norm(d))
                if L < 1e-6:
                    continue
                u = d / L
                q = np.array(ende, float) - p0
                langs = float(q @ u)
                tvers = abs(float(q[0] * u[1] - q[1] * u[0]))
                tykk = (b[3] if andre_vegg is w else a[3]) or 0.2
                if 0.05 < langs < L - 0.05 and tvers <= tykk + 0.02:
                    try:
                        API("geometry.connect_wall", self.f, wall1=en_vegg, wall2=andre_vegg, is_atpath=True)
                        berort.add(w.GlobalId)
                    except Exception:
                        pass
                    break
        for gid in list(berort) + [v.GlobalId]:
            self._regenerer_vegg(self.f.by_guid(gid))
            berort.add(gid)
        return berort

    def _regenerer_vegg(self, w):
        try:
            API("geometry.regenerate_wall_representation", self.f, wall=w)
        except Exception:
            pass
        try:
            self._butt_profil(w)  # hjørner som butt-skjøt, ikke gjæring
        except Exception:
            pass

    def _vegg_hoyde(self, w):
        body = urep.get_representation(w, "Model", "Body", "MODEL_VIEW")
        if body:
            for it in body.Items:
                while it.is_a("IfcBooleanResult"):
                    it = it.FirstOperand
                if it.is_a("IfcExtrudedAreaSolid"):
                    return self.tilm(it.Depth)
        q = uel.get_pset(w, "Qto_WallBaseQuantities") or {}
        return self.tilm(q.get("Height") or self.tilp(3.0))

    def _type_eller_feil(self, type_id, hva="Typen"):
        if not type_id:
            return None
        try:
            return self.f.by_guid(type_id)
        except RuntimeError:
            raise ValueError(f"{hva} finnes ikke i prosjektet lenger") from None

    def dekke(self, punkter, etasje_id, type_id=None):
        e = self.etasje(etasje_id)
        kote = self.etasje_kote(e)
        t = self._type_eller_feil(type_id, "Dekketypen")
        tykkelse = (self.type_tykkelse(t) if t else None) or 0.25
        punkter = self._sjekk_omriss(punkter, "Dekket")

        def fn():
            s = API("root.create_entity", self.f, ifc_class="IfcSlab", name="Dekke", predefined_type="FLOOR")
            if t:
                API("type.assign_type", self.f, related_objects=[s], relating_type=t)
            ox, oy = punkter[0]
            lokale = [(x - ox, y - oy) for x, y in punkter]
            rep = API("geometry.add_slab_representation", self.f, context=self.body, depth=tykkelse, polyline=lokale)
            API("geometry.assign_representation", self.f, product=s, representation=rep)
            m = np.eye(4)
            m[0][3], m[1][3], m[2][3] = self.tilp(ox), self.tilp(oy), self.tilp(kote - tykkelse)
            API("geometry.edit_object_placement", self.f, product=s, matrix=m, is_si=False)
            API("spatial.assign_container", self.f, relating_structure=e, products=[s])
            berort = {s.GlobalId} | self.tilpass_vegger_til_dekker(None, [s])
            return {"id": s.GlobalId}, berort
        return self.kjor(fn)

    def aapning(self, vegg_id, avstand, bredde, hoyde, brystning, art="dor", type_id=None, slag="SINGLE_SWING_LEFT", speil=False, egen=None):
        """Setter inn dør eller vindu i en vegg. avstand = senter av åpningen langs veggaksen fra veggens start (meter).
        egen: plassering (senter/utvendig/innvendig), felt (vindusinndeling), apning (vindusåpning), brannklasse, lydklasse,
        uverdi, ute, tilgjengelig, terskel – skrives som IFC-egenskaper (Pset_DoorCommon / Pset_WindowCommon)."""
        egen = dict(egen or {})
        from ifcopenshell.api.geometry.add_door_representation import SUPPORTED_DOOR_TYPES
        if art == "dor" and slag not in SUPPORTED_DOOR_TYPES + ("ROLLINGUP",):
            raise ValueError("Ukjent slagretning for døren")
        if bredde < 0.3 or hoyde < 0.3:
            raise ValueError("Åpningen er for liten (minst 300 × 300 mm)")
        v = self.f.by_guid(vegg_id)
        a = self._vegg_akse(v)
        bue_ = (uel.get_pset(v, "ViddeArch_Bue") or {}) if not a else {}
        if not a and not bue_.get("Senter"):
            raise ValueError("Fant ikke veggens akse")
        if a:
            tykkelse = a[3] or 0.2
            lengde = a[2]
            avstand = max(bredde / 2, min(lengde - bredde / 2, float(avstand)))
            venstre = avstand - bredde / 2
            vm = upl.get_local_placement(v.ObjectPlacement)
            y0 = self._vegg_y0(v)
            bulge = 0.0
        else:
            # buet vegg: åpningen står rett (tangentielt) der buen er, og går dypt nok til å ta hele krumningen over bredden
            vm, tykkelse, lengde, avstand, bulge = self._bue_ramme(v, float(avstand), bredde)
            venstre = avstand - bredde / 2
            y0 = 0.0
        t = self._type_eller_feil(type_id, "Dør- eller vindustypen")

        def fn():
            nonlocal bredde  # døra blir smalere når den har sidefelt
            from ifcopenshell.util.shape_builder import ShapeBuilder
            sb = ShapeBuilder(self.f)
            margin = 0.05 + bulge
            # Åpningen: boks gjennom hele veggen med litt margin på begge sider (veggen ligger fra y=0 til y=tykkelse)
            ap = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Åpning")
            form_ = egen.get("form") if art != "dor" else None
            if form_ in ("rund", "bue", "trekant"):
                # formet vindu: åpningen er formen sett forfra, trukket gjennom veggen
                omr = self._vindusform(form_, bredde, hoyde)
                cp = [self.f.createIfcCartesianPoint([self.tilp(x), self.tilp(z)]) for x, z in omr]
                prof_ = self.f.createIfcArbitraryClosedProfileDef("AREA", None, self.f.createIfcPolyline(cp + [cp[0]]))
                pos_ = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([0.0, self.tilp(tykkelse + 2 * margin), 0.0]),
                                                        self.f.createIfcDirection([0.0, -1.0, 0.0]), self.f.createIfcDirection([1.0, 0.0, 0.0]))
                solid = self.f.createIfcExtrudedAreaSolid(prof_, pos_, self.f.createIfcDirection([0.0, 0.0, 1.0]), self.tilp(tykkelse + 2 * margin))
            else:
                profil = sb.rectangle(size=(self.tilp(bredde), self.tilp(tykkelse + 2 * margin)))
                solid = sb.extrude(profil, magnitude=self.tilp(hoyde))
            API("geometry.assign_representation", self.f, product=ap, representation=sb.get_representation(self.body, [solid]))
            lok = np.eye(4)
            lok[0][3], lok[1][3], lok[2][3] = self.tilp(venstre), self.tilp(y0 - margin), self.tilp(brystning)
            API("geometry.edit_object_placement", self.f, product=ap, matrix=vm @ lok, is_si=False)
            API("feature.add_feature", self.f, feature=ap, element=v)

            dor = art == "dor"
            # sidefelt (fast glass ved siden av døren, som ytterdør med sidefelt): døren blir smalere og flyttes
            sf = float(egen.get("sidefelt") or 0) if dor else 0.0
            sf_side = str(egen.get("sidefeltSide") or "venstre") if sf else ""
            felt_sider = (["venstre", "hoyre"] if sf_side == "begge" else [sf_side]) if sf else []
            if sf and bredde - sf * len(felt_sider) < 0.6:
                raise ValueError("Sidefeltet er for bredt – døren må være minst 600 mm")
            full_bredde = bredde
            blad_x = sf if "venstre" in felt_sider else 0.0
            if sf:
                bredde = full_bredde - sf * len(felt_sider)
                egen["foring"] = False  # gerikt og foring rundt dør med sidefelt kommer ikke inn i glassfeltet
                bredde -= 0.05  # karmen i IfcOpenShell går 25 mm ut på hver side
                blad_x += 0.025
            el = API("root.create_entity", self.f, ifc_class="IfcDoor" if dor else "IfcWindow", name="Dør" if dor else "Vindu")
            if t:
                API("type.assign_type", self.f, related_objects=[el], relating_type=t)
            dybde = tykkelse if dor else min(0.1, tykkelse)
            if dor and slag == "ROLLINGUP":
                r = self._leddport_rep(bredde, hoyde, dybde)
                el.OperationType = slag
            elif dor:
                r = API("geometry.add_door_representation", self.f, context=self.body, overall_height=self.tilp(hoyde),
                        overall_width=self.tilp(bredde), operation_type=slag, lining_properties={"LiningDepth": self.tilp(dybde)})
                if hasattr(el, "OperationType"):
                    el.OperationType = slag
            elif form_ in ("rund", "bue", "trekant"):
                r = self._formet_vindu_rep(form_, bredde, hoyde, dybde)
                if hasattr(el, "PredefinedType"):
                    el.PredefinedType = "WINDOW"
            else:
                felt = egen.get("felt") or "SINGLE_PANEL"
                if felt not in ("SINGLE_PANEL", "DOUBLE_PANEL_HORIZONTAL", "DOUBLE_PANEL_VERTICAL", "TRIPLE_PANEL_BOTTOM", "TRIPLE_PANEL_HORIZONTAL",
                                "TRIPLE_PANEL_LEFT", "TRIPLE_PANEL_RIGHT", "TRIPLE_PANEL_TOP", "TRIPLE_PANEL_VERTICAL"):
                    felt = "SINGLE_PANEL"
                # poster og losholt fordeles etter vinduets egen størrelse (IfcOpenShell bruker ellers faste 300/450 mm og 300/600 mm,
                # som gir skjeve felt): to felt = halvparten, tre felt = tredjedeler
                lp = {"LiningDepth": self.tilp(dybde)}
                if felt in ("DOUBLE_PANEL_VERTICAL",):
                    lp["FirstMullionOffset"] = self.tilp(bredde / 2)
                elif felt in ("TRIPLE_PANEL_VERTICAL",):
                    lp["FirstMullionOffset"], lp["SecondMullionOffset"] = self.tilp(bredde / 3), self.tilp(2 * bredde / 3)
                elif felt in ("TRIPLE_PANEL_LEFT", "TRIPLE_PANEL_RIGHT", "TRIPLE_PANEL_TOP", "TRIPLE_PANEL_BOTTOM"):
                    lp["FirstMullionOffset"] = self.tilp(bredde / 2)
                if felt in ("DOUBLE_PANEL_HORIZONTAL",):
                    lp["FirstTransomOffset"] = self.tilp(hoyde / 2)
                elif felt in ("TRIPLE_PANEL_HORIZONTAL",):
                    lp["FirstTransomOffset"], lp["SecondTransomOffset"] = self.tilp(hoyde / 3), self.tilp(2 * hoyde / 3)
                elif felt in ("TRIPLE_PANEL_LEFT", "TRIPLE_PANEL_RIGHT", "TRIPLE_PANEL_TOP", "TRIPLE_PANEL_BOTTOM"):
                    lp["FirstTransomOffset"] = self.tilp(hoyde / 2)
                r = API("geometry.add_window_representation", self.f, context=self.body, overall_height=self.tilp(hoyde),
                        overall_width=self.tilp(bredde), partition_type=felt, lining_properties=lp,
                        panel_properties=[{} for _ in range(1 if felt == "SINGLE_PANEL" else 2 if felt.startswith("DOUBLE") else 3)])
                if hasattr(el, "PartitioningType"):
                    el.PartitioningType = felt
                if hasattr(el, "PredefinedType"):
                    el.PredefinedType = "WINDOW"
            el.OverallHeight, el.OverallWidth = self.tilp(hoyde), self.tilp(bredde)
            sprosser = str(egen.get("sprosser") or "").strip().lower().replace("×", "x")
            if form_ in ("rund", "bue", "trekant"):
                sprosser = ""
                egen["foring"] = False
            if not dor and sprosser:
                self._legg_til_sprosser(r, sprosser)
            # foring, gerikt og terskel (norsk montasje): på som standard, kan slås av per dør/vindu
            foring = egen.get("foring")
            foring = True if foring is None else bool(foring)
            terskel = float(egen.get("terskel") or 0) if dor else 0.0
            plass_ = egen.get("plassering", "senter")
            yy_ = y0 + (tykkelse - dybde) / 2
            if plass_ == "utvendig":
                yy_ = y0 + min(0.05, max(0.0, tykkelse - dybde))
            elif plass_ == "innvendig":
                yy_ = y0 + max(0.0, tykkelse - dybde)
            ute_ = egen.get("ute")
            _vt = uel.get_type(v)
            if ute_ is None:
                ute_ = (uel.get_pset(v, "Pset_WallCommon") or {}).get("IsExternal")
            if ute_ is None:
                ute_ = "ytter" in ((_vt.Name if _vt else "") or (v.Name or "")).lower()
            ute_ = bool(ute_)
            _lagnavn = " ".join((getattr(getattr(l, "Material", None), "Name", "") or "").lower()
                                for l in (getattr(uel.get_material(v, should_skip_usage=True), "MaterialLayers", None) or []))
            omr_ = egen.get("omramming")
            omr_ = (0.098 if ute_ and any(k in _lagnavn for k in ("kledning", "panel", "trekledning")) else 0.0) if omr_ in (None, "") else float(omr_)
            if omr_ and not (0.03 <= omr_ <= 0.3):
                raise ValueError("Omrammingen må være mellom 30 og 300 mm bred")
            if form_ in ("rund", "bue", "trekant"):
                omr_ = 0.0
            if foring or terskel > 0 or omr_:
                _kv = _kh = False
                for _el, _a0, _a1 in self._aapninger_i_vegg(v, unntak=egen.get("_erstatter")):
                    if abs(_a1 - venstre) < 0.012:
                        _kv = True
                    if abs(_a0 - (venstre + bredde)) < 0.012:
                        _kh = True
                self._legg_til_foring(r, bredde, hoyde, dybde, yy_, y0, tykkelse, dor, bool(ute_), foring, terskel, speil, omr_,
                                      kutt=(_kh, _kv) if speil else (_kv, _kh))
            try:
                self._stil_aapning(r, dor)
            except Exception:
                pass  # farger er pynt; åpningen skal settes inn uansett
            apen = float(egen.get("apen") or 0)
            if apen > 0 and form_ not in ("rund", "bue", "trekant"):
                try:
                    self._aapne_blad(r, dor, slag, bredde, hoyde, apen, str(egen.get("hengsel") or "venstre"))
                except Exception:
                    pass
            API("geometry.assign_representation", self.f, product=el, representation=r)
            lok = np.eye(4)
            # plassering i veggtykkelsen: senter, mot utside (ytterste 50 mm innenfor ytterlivet) eller mot innside
            plass = egen.get("plassering", "senter")
            yy = y0 + (tykkelse - dybde) / 2
            if plass == "utvendig":
                yy = y0 + min(0.05, max(0.0, tykkelse - dybde))
            elif plass == "innvendig":
                yy = y0 + max(0.0, tykkelse - dybde - 0.0)
            lok[0][3], lok[1][3], lok[2][3] = self.tilp(venstre + blad_x), self.tilp(yy), self.tilp(brystning)
            if speil:  # dør som slår til den andre siden: snu 180° om loddrett akse
                lok = lok @ np.array([[-1, 0, 0, self.tilp(bredde)], [0, -1, 0, self.tilp(dybde)], [0, 0, 1, 0], [0, 0, 0, 1]], float)
            API("geometry.edit_object_placement", self.f, product=el, matrix=vm @ lok, is_si=False)
            API("feature.add_filling", self.f, opening=ap, element=el)
            nye_felt = []
            for side_ in felt_sider:
                # fast glassfelt i samme åpning, samme dybde og plassering som døren
                sv = API("root.create_entity", self.f, ifc_class="IfcWindow", name="Sidefelt")
                rs = API("geometry.add_window_representation", self.f, context=self.body, overall_height=self.tilp(hoyde),
                         overall_width=self.tilp(sf), partition_type="SINGLE_PANEL", lining_properties={"LiningDepth": self.tilp(dybde)}, panel_properties=[{}])
                try:
                    self._stil_aapning(rs, False)
                except Exception:
                    pass
                API("geometry.assign_representation", self.f, product=sv, representation=rs)
                sv.OverallHeight, sv.OverallWidth = self.tilp(hoyde), self.tilp(sf)
                if hasattr(sv, "PredefinedType"):
                    sv.PredefinedType = "WINDOW"
                lk = np.eye(4)
                lk[0][3], lk[1][3], lk[2][3] = self.tilp(venstre + (0.0 if side_ == "venstre" else full_bredde - sf)), self.tilp(yy), self.tilp(brystning)
                API("geometry.edit_object_placement", self.f, product=sv, matrix=vm @ lk, is_si=False)
                API("feature.add_filling", self.f, opening=ap, element=sv)
                nye_felt.append(sv.GlobalId)
                self._pset(sv, "Pset_WindowCommon", {"IsExternal": True})
                self._pset(sv, "ViddeArch_Aapning", {"Apning": "Fast", "SidefeltFor": el.GlobalId})
                beh_ = self._beholder(v)
                if beh_:
                    API("spatial.assign_container", self.f, relating_structure=beh_, products=[sv])
            ute = egen.get("ute")
            if ute is None:
                ute = bool((uel.get_pset(v, "Pset_WallCommon") or {}).get("IsExternal"))
            felles = {"IsExternal": bool(ute)}
            for nokkel, ifc in (("brannklasse", "FireRating"), ("lydklasse", "AcousticRating")):
                if egen.get(nokkel):
                    felles[ifc] = str(egen[nokkel])
            if egen.get("uverdi") not in (None, ""):
                felles["ThermalTransmittance"] = float(egen["uverdi"])
            if dor and egen.get("tilgjengelig") is not None:
                felles["HandicapAccessible"] = bool(egen["tilgjengelig"])
            self._pset(el, "Pset_DoorCommon" if dor else "Pset_WindowCommon", felles)
            eget = {"Plassering": plass}
            if sf:
                eget["Sidefelt"] = sf
                eget["SidefeltSide"] = sf_side
            if not dor and egen.get("apning"):
                eget["Apning"] = str(egen["apning"])
            if form_ in ("rund", "bue", "trekant"):
                eget["Form"] = form_
            if not dor and sprosser:
                eget["Sprosser"] = sprosser
            if not foring:
                eget["Foring"] = False
            if egen.get("omramming") not in (None, ""):
                eget["Omramming"] = float(egen["omramming"])
            if dor and egen.get("terskel") not in (None, ""):
                eget["Terskel"] = float(egen["terskel"])
            if egen.get("apen"):
                eget["Apen"] = float(egen["apen"])
            if not dor and egen.get("hengsel"):
                eget["Hengsel"] = str(egen["hengsel"])
            self._pset(el, "ViddeArch_Aapning", eget)
            beh = self._beholder(v)
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
            return {"id": el.GlobalId}, {el.GlobalId, v.GlobalId} | set(nye_felt)

        def fn_med_naboer():
            res, berort = fn()
            if getattr(self, "_i_naboer", False):
                return res, berort
            # dører/vinduer rett inntil: de får ikke lenger gerikt og omramming på den siden som møter den nye
            self._i_naboer = True
            try:
                for nb in self._naboaapninger(v, venstre, venstre + bredde, unntak=res["id"]):
                    try:
                        r2 = self.endre_aapning(nb.GlobalId)
                        if isinstance(r2, tuple):
                            berort = set(berort) | set(r2[1])
                            r2 = r2[0]
                        berort = set(berort) | {nb.GlobalId, (r2 or {}).get("id")} - {None}
                    except Exception:
                        pass
            finally:
                self._i_naboer = False
            return res, berort
        return self.kjor(fn_med_naboer)

    def _aapninger_i_vegg(self, v, unntak=None):
        """(element, venstre kant, høyre kant) langs veggaksen for dørene og vinduene i veggen."""
        ut = []
        for rv in getattr(v, "HasOpenings", None) or []:
            for rf in getattr(rv.RelatedOpeningElement, "HasFillings", None) or []:
                el = rf.RelatedBuildingElement
                if el.GlobalId == unntak or not (el.is_a("IfcDoor") or el.is_a("IfcWindow")):
                    continue
                try:
                    _v, midt, b, _h, _br = self._aapning_data(el)
                except Exception:
                    continue
                ut.append((el, midt - b / 2, midt + b / 2))
        return ut

    def _naboaapninger(self, v, s0, s1, unntak=None, tol=0.012):
        return [el for el, a0, a1 in self._aapninger_i_vegg(v, unntak) if abs(a1 - s0) < tol or abs(a0 - s1) < tol]

    def _leddport_rep(self, b, h, dybde):
        """Leddport (garasjeport): karm rundt og liggende seksjoner på ca. 500 mm med fuger. x langs bredden, y inn i veggen."""
        from ifcopenshell.util.shape_builder import ShapeBuilder, V
        sb = ShapeBuilder(self.f)
        P = self.tilp
        items = []

        def boks(x0, x1, ya, yb, z0, z1):
            prof = sb.rectangle(size=(P(x1 - x0), P(yb - ya)), position=(P(x0), P(ya)))
            items.append(sb.extrude(prof, magnitude=P(z1 - z0), position=V(0.0, 0.0, P(z0))))
        k = 0.06
        d = min(0.1, dybde)
        boks(0, k, 0, d, 0, h)            # karm venstre
        boks(b - k, b, 0, d, 0, h)        # karm høyre
        boks(0, b, 0, d, h - k, h)        # karm topp
        n = max(3, round((h - k) / 0.5))
        sh = (h - k) / n
        for i in range(n):
            boks(k, b - k, 0.02, 0.06, i * sh + 0.004, (i + 1) * sh - 0.004)  # seksjon (fuge 8 mm)
        return sb.get_representation(self.body, items)

    @staticmethod
    def _vindusform(form, b, h, inn=0.0):
        """Omrisset til et formet vindu sett forfra (x langs veggen fra venstre kant, z opp fra underkant), krympet med inn."""
        import math as _m
        if form == "rund":
            r = b / 2 - inn
            return [(b / 2 + r * _m.cos(2 * _m.pi * i / 48), b / 2 + r * _m.sin(2 * _m.pi * i / 48)) for i in range(48)]
        if form == "trekant":
            return [(0.0, 0.0), (b, 0.0), (b / 2, h)]  # likebent trekant (innover-forskyvning gjøres med shapely)
        # bue: rett nederst, halvsirkel øverst (radius b/2)
        r = b / 2 - inn
        zs = max(inn, h - b / 2)
        pts = [(inn, inn), (b - inn, inn), (b - inn, zs)]
        for i in range(1, 24):
            v = _m.pi * i / 24
            pts.append((b / 2 + r * _m.cos(v), zs + r * _m.sin(v)))
        pts.append((inn, zs))
        return pts

    def _formet_vindu_rep(self, form, b, h, dybde):
        """Karm (ring) og glass for runde, buede og trekantede vinduer."""
        P = self.tilp
        if form == "rund":
            h = b
        ytre = self._vindusform(form, b, h)
        if form == "trekant":
            from shapely.geometry import Polygon
            indre_p = Polygon(ytre).buffer(-0.06, join_style=2)
            indre = list(indre_p.exterior.coords)[:-1] if not indre_p.is_empty else ytre
        else:
            indre = self._vindusform(form, b, h, 0.06)
        mk = lambda pts: self.f.createIfcPolyline([self.f.createIfcCartesianPoint([P(x), P(z)]) for x, z in pts] + [self.f.createIfcCartesianPoint([P(pts[0][0]), P(pts[0][1])])])
        pos = lambda y: self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([0.0, P(y), 0.0]), self.f.createIfcDirection([0.0, -1.0, 0.0]), self.f.createIfcDirection([1.0, 0.0, 0.0]))
        ring = self.f.createIfcArbitraryProfileDefWithVoids("AREA", "Karm", mk(ytre), [mk(indre)])
        glass = self.f.createIfcArbitraryClosedProfileDef("AREA", "Glass", mk(indre))
        d = min(0.07, dybde)
        karm = self.f.createIfcExtrudedAreaSolid(ring, pos(d), self.f.createIfcDirection([0.0, 0.0, 1.0]), P(d))
        g = self.f.createIfcExtrudedAreaSolid(glass, pos(d / 2 + 0.005), self.f.createIfcDirection([0.0, 0.0, 1.0]), P(0.01))
        return self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [karm, g])

    def _overflatestil(self, navn, rgb, gjennomsiktig=0.0):
        """Én overflatestil per navn (gjenbrukes), så andre IFC-program viser samme farger."""
        for st in self.f.by_type("IfcSurfaceStyle"):
            if st.Name == navn:
                return st
        stil = API("style.add_style", self.f, name=navn)
        API("style.add_surface_style", self.f, style=stil, ifc_class="IfcSurfaceStyleShading",
            attributes={"SurfaceColour": {"Name": None, "Red": rgb[0], "Green": rgb[1], "Blue": rgb[2]}, "Transparency": float(gjennomsiktig)})
        return stil

    def _aapne_blad(self, rep, dor, slag, bredde, hoyde, vinkel, hengsel="venstre"):
        """Viser døren eller vinduet åpent i 3D: dørbladet/rammen dreies om hengslene (vinkel i grader), mot slagsiden."""
        import ifcopenshell.geom
        import ifcopenshell.util.placement as upl_
        v = max(0.0, min(170.0, float(vinkel or 0)))
        if v <= 0.5 or (dor and (str(slag).startswith("SLIDING") or slag in ("ROLLINGUP", "DOUBLE_DOOR_SLIDING"))):
            return
        st = ifcopenshell.geom.settings()
        boks = []
        for it in rep.Items:
            try:
                vv = np.array(ifcopenshell.geom.create_shape(st, it).verts).reshape(-1, 3)
                boks.append((it, vv.min(0), vv.max(0)))
            except Exception:
                pass
        W, H = float(bredde), float(hoyde)
        innen = [(it, lo, hi) for it, lo, hi in boks
                 if lo[0] > 0.008 and hi[0] < W - 0.008 and hi[2] < H - 0.008 and lo[2] > -0.001 and (hi[1] - lo[1]) < 0.2
                 and not (lo[2] < 0.01 and (hi[2] - lo[2]) < 0.06)  # terskelen står
                 and not ((hi[2] - lo[2]) > 0.85 * H and (hi[0] - lo[0]) < 0.12 and abs((lo[0] + hi[0]) / 2 - W / 2) < 0.1 and not dor)]
        if not innen:
            return
        dobbel = (dor and slag in ("DOUBLE_DOOR_SINGLE_SWING", "DOUBLE_DOOR_DOUBLE_SWING")) or (not dor and any(
            abs((lo[0] + hi[0]) / 2 - W / 2) < 0.1 and (hi[0] - lo[0]) < 0.12 for it, lo, hi in boks if (hi[2] - lo[2]) > 0.85 * H))
        grupper = []
        if dobbel:
            grupper.append(([b for b in innen if (b[1][0] + b[2][0]) / 2 < W / 2], "venstre"))
            grupper.append(([b for b in innen if (b[1][0] + b[2][0]) / 2 >= W / 2], "hoyre"))
        else:
            side = ("hoyre" if "RIGHT" in str(slag) else "venstre") if dor else hengsel
            grupper.append((innen, side))
        P = self.tilp
        for g, side in grupper:
            if not g:
                continue
            x0 = min(b[1][0] for b in g)
            x1 = max(b[2][0] for b in g)
            y0 = min(b[1][1] for b in g)
            hx = x0 if side == "venstre" else x1
            a = math.radians(-v if side == "venstre" else v)
            c, sn = math.cos(a), math.sin(a)
            T = np.eye(4)
            T[:3, :3] = [[c, -sn, 0], [sn, c, 0], [0, 0, 1]]
            piv = np.array([P(hx), P(y0), 0.0])
            T[:3, 3] = piv - T[:3, :3] @ piv
            for it, _lo, _hi in g:
                pos = getattr(it, "Position", None)
                if pos is None:
                    continue
                M0 = upl_.get_axis2placement(pos) if pos.is_a("IfcAxis2Placement3D") else np.eye(4)
                M1 = T @ M0
                it.Position = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([float(x) for x in M1[:3, 3]]),
                                                             self.f.createIfcDirection([float(x) for x in M1[:3, 2]]),
                                                             self.f.createIfcDirection([float(x) for x in M1[:3, 0]]))

    def _stil_aapning(self, rep, dor):
        """Farger på dør- og vindusgeometrien: glass blått og gjennomsiktig, karm, ramme, sprosser, foring og gerikt
        malt hvitt, terskel i eik. Glass kjennes igjen som tynne deler midt i åpningen."""
        import ifcopenshell.geom
        st = ifcopenshell.geom.settings()
        boks = []
        for it in rep.Items:
            try:
                v_ = np.array(ifcopenshell.geom.create_shape(st, it).verts).reshape(-1, 3)
                boks.append((it, v_.min(0), v_.max(0)))
            except Exception:
                boks.append((it, None, None))
        gyldige = [b for b in boks if b[1] is not None]
        if not gyldige:
            return
        Z0 = min(b[1][2] for b in gyldige)
        glass = self._overflatestil("Glass", (0.62, 0.76, 0.84), 0.65)
        hvit = self._overflatestil("Malt treverk hvit" if not dor else "Dør hvit", (0.93, 0.93, 0.9) if not dor else (0.92, 0.91, 0.88))
        eik = self._overflatestil("Eik terskel", (0.72, 0.56, 0.36))
        for it, lo, hi in boks:
            if lo is None:
                continue
            tynn = (hi[1] - lo[1]) < 0.015 and (hi[0] - lo[0]) > 0.05 and (hi[2] - lo[2]) > 0.05
            if not dor and (hi[2] - lo[2]) < 0.02 and lo[1] < -0.02 - 1e-6 and (hi[0] - lo[0]) > 0.2:
                s_ = self._overflatestil("Beslag aluminium", (0.55, 0.57, 0.6))  # utvendig vannbrett
            elif tynn and not dor:
                s_ = glass
            elif dor and hi[2] - Z0 <= 0.045 and lo[2] - Z0 >= -0.001 and (hi[0] - lo[0]) > 0.3:
                s_ = eik  # terskel: lav og bred helt nederst
            else:
                s_ = hvit
            try:
                API("style.assign_item_style", self.f, item=it, style=s_)
            except Exception:
                pass

    def _legg_til_foring(self, rep, bredde, hoyde, dybde, yy, y0, T, dor, ute, foring, terskel, speil, omramming=0.0, kutt=(False, False)):
        """Foring i smygen fra karmen inn til veggflaten, innvendig sålbenk under vinduet, gerikt 12 × 58 rundt på veggen
        og terskel under døren. Mål i dørens/vinduets egen retning: x langs bredden, y inn i veggen, z opp (meter)."""
        from ifcopenshell.util.shape_builder import ShapeBuilder, V
        sb = ShapeBuilder(self.f)
        P = self.tilp
        nye = []

        def boks(x0, x1, ya, yb, z0, z1):
            if x1 - x0 < 1e-4 or yb - ya < 1e-4 or z1 - z0 < 1e-4:
                return
            prof = sb.rectangle(size=(P(x1 - x0), P(yb - ya)), position=(P(x0), P(ya)))
            nye.append(sb.extrude(prof, magnitude=P(z1 - z0), position=V(0.0, 0.0, P(z0))))
        t, g = 0.012, 0.058
        # veggflatene i vinduets koordinater (y = 0 er der vinduet/døren begynner)
        inne = y0 + T - yy  # innvendig veggflate
        ute_flate = y0 - yy  # utvendig veggflate
        if speil:  # snudd 180° om loddrett akse: lokal y = dybde − y
            inne, ute_flate = dybde - (y0 + T - yy), dybde - (y0 - yy)
        flater = [inne] if ute else [inne, ute_flate]
        if foring:
            # foringen begynner der karmen slutter (IfcOpenShell forskyver karmen litt inn i veggen)
            karm = dybde
            try:
                import ifcopenshell.geom
                st = ifcopenshell.geom.settings()
                ymax = []
                for it in rep.Items:
                    v_ = np.array(ifcopenshell.geom.create_shape(st, it).verts).reshape(-1, 3)
                    ymax.append(float(v_[:, 1].max()))
                if ymax:
                    karm = max(ymax)
            except Exception:
                pass
            if not dor and ute and inne - karm > 0.02:
                boks(0, t, karm, inne, 0, hoyde)                     # foring venstre
                boks(bredde - t, bredde, karm, inne, 0, hoyde)       # foring høyre
                boks(0, bredde, karm, inne, hoyde - t, hoyde)        # foring topp
                boks(-0.03, bredde + 0.03, karm, inne + 0.025, 0, 0.022)  # innvendig sålbenk, stikker 25 mm ut
            for fl in flater:
                ya, yb = (fl, fl + t) if fl >= dybde / 2 else (fl - t, fl)
                gv, gh = (0 if kutt[0] else g), (0 if kutt[1] else g)  # ingen gerikt mot en dør/vindu rett inntil
                if not kutt[0]:
                    boks(-g, 0, ya, yb, 0, hoyde + g)                # gerikt venstre
                if not kutt[1]:
                    boks(bredde, bredde + g, ya, yb, 0, hoyde + g)   # gerikt høyre
                boks(-gv, bredde + gh, ya, yb, hoyde, hoyde + g)     # gerikt topp
                if not dor:
                    boks(-gv, bredde + gh, ya, yb, -g, 0)            # gerikt under sålbenken
        if omramming and ute:
            # utvendig omramming (21 mm bord) utenpå kledningen, med beslag over toppbordet
            w, tk = float(omramming), 0.021
            fl = ute_flate
            ya, yb = (fl, fl + tk) if fl >= dybde / 2 else (fl - tk, fl)
            bunn = 0.0 if dor else -w
            wv, wh = (0.0 if kutt[0] else w), (0.0 if kutt[1] else w)
            uv, uh = (0.0 if kutt[0] else 0.01), (0.0 if kutt[1] else 0.01)
            if not kutt[0]:
                boks(-w, 0, ya, yb, bunn, hoyde)                     # sidebord venstre
            if not kutt[1]:
                boks(bredde, bredde + w, ya, yb, bunn, hoyde)        # sidebord høyre
            boks(-wv - uv, bredde + wh + uh, ya, yb, hoyde, hoyde + w)  # toppbord, 10 mm utstikk
            if not dor:
                boks(0, bredde, ya, yb, -w, 0)                       # bunnbord under vannbrettet
            yo = (ya - 0.02, yb) if fl < dybde / 2 else (ya, yb + 0.02)
            boks(-wv - 2 * uv, bredde + wh + 2 * uh, yo[0], yo[1], hoyde + w, hoyde + w + 0.002)  # beslag med 20 mm drypp
        if dor and terskel > 0:
            boks(0, bredde, min(inne, ute_flate), max(inne, ute_flate), 0, terskel)
        if not dor and ute and not speil and ute_flate < -0.005:
            # utvendig vannbrett (beslag) i smygen under vinduet, med 40 mm drypp utenfor veggliv
            boks(0, bredde, ute_flate - 0.04, 0.0, 0.0, 0.015)
        if nye:
            rep.Items = tuple(rep.Items) + tuple(nye)

    def _legg_til_sprosser(self, rep, sprosser):
        """Sprosser i hver glassrute: «2x3» = to ruter i bredden og tre i høyden per felt. Stavene (25 × 22 mm) ligger midt i
        glassplanet og blir en del av vinduets form i IFC."""
        import re
        import ifcopenshell.geom
        from ifcopenshell.util.shape_builder import ShapeBuilder
        m = re.fullmatch(r"(\d{1,2})x(\d{1,2})", sprosser)
        if not m:
            raise ValueError("Sprosser skrives som kolonner × rader, for eksempel 2x2")
        nx, ny = int(m.group(1)), int(m.group(2))
        if not (1 <= nx <= 8 and 1 <= ny <= 8):
            raise ValueError("Sprosser: mellom 1 og 8 ruter hver vei")
        if nx == 1 and ny == 1:
            return
        st = ifcopenshell.geom.settings()
        boks = []
        for it in rep.Items:
            try:
                sh = ifcopenshell.geom.create_shape(st, it)
            except Exception:
                continue
            v = np.array(sh.verts).reshape(-1, 3)
            boks.append((v.min(0), v.max(0)))
        if not boks:
            return
        X0, X1 = min(b[0][0] for b in boks), max(b[1][0] for b in boks)
        Z0, Z1 = min(b[0][2] for b in boks), max(b[1][2] for b in boks)
        # glasset: tynt i dybden og trukket inn fra kanten av vinduet (karmen går helt ut til kanten)
        ruter = [(lo, hi) for lo, hi in boks if hi[1] - lo[1] < 0.015 and hi[0] - lo[0] > 0.05 and hi[2] - lo[2] > 0.05
                 and lo[0] > X0 + 0.02 and hi[0] < X1 - 0.02 and lo[2] > Z0 + 0.02 and hi[2] < Z1 - 0.02]
        sb = ShapeBuilder(self.f)
        P = self.tilp
        b, d = 0.025, 0.022
        nye = []
        for lo, hi in ruter:
            yc = (lo[1] + hi[1]) / 2
            for i in range(1, nx):
                x = lo[0] + (hi[0] - lo[0]) * i / nx
                prof = sb.rectangle(size=(P(b), P(d)), position=(P(x - b / 2), P(yc - d / 2)))
                nye.append(sb.extrude(prof, magnitude=P(hi[2] - lo[2]), position=ifcopenshell.util.shape_builder.V(0.0, 0.0, P(lo[2]))))
            for j in range(1, ny):
                z = lo[2] + (hi[2] - lo[2]) * j / ny
                prof = sb.rectangle(size=(P(d), P(b)), position=(P(yc - d / 2), P(z - b / 2)))
                nye.append(sb.extrude(prof, magnitude=P(hi[0] - lo[0]), position=ifcopenshell.util.shape_builder.V(P(lo[0]), 0.0, 0.0),
                                      position_x_axis=ifcopenshell.util.shape_builder.V(0.0, 1.0, 0.0),
                                      position_z_axis=ifcopenshell.util.shape_builder.V(1.0, 0.0, 0.0)))
        if nye:
            rep.Items = tuple(rep.Items) + tuple(nye)

    def slett(self, ids):
        # et hjørnevindu er to felt som hører sammen: slettes det ene, slettes begge
        ids = list(ids or [])
        # takopplett: slettes en del, slettes hele opplettet med åpningen i taket
        opplett = []
        for gid in list(ids):
            try:
                g = self._opplett_gruppe(gid)
            except Exception:
                g = None
            if g is not None and g not in opplett:
                opplett.append(g)
        if opplett:
            def fn_o():
                berort = set()
                for g in opplett:
                    berort |= self._fjern_opplett(g)
                rest = [i for i in ids if i not in berort]
                if rest:
                    res, b2 = self.slett(rest)
                    berort |= set(b2)
                return {"slettet": list(ids)}, berort
            return self.kjor(fn_o)
        for gid in list(ids):
            try:
                makker = (uel.get_pset(self.f.by_guid(gid), "ViddeArch_Aapning") or {}).get("Hjornevindu")
            except Exception:
                makker = None
            if makker and makker not in ids:
                ids.append(makker)
        # sidefelt hører til døren: slettes døren, slettes sidefeltene; slettes et sidefelt, slettes døren med
        sidefelt = {}
        for w in self.f.by_type("IfcWindow"):
            d_ = (uel.get_pset(w, "ViddeArch_Aapning") or {}).get("SidefeltFor")
            if d_:
                sidefelt.setdefault(d_, []).append(w.GlobalId)
        for dor_id, fl in sidefelt.items():
            if dor_id in ids or any(x in ids for x in fl):
                for x in [dor_id] + fl:
                    if x not in ids:
                        ids.append(x)

        def fn():
            berort = set()
            # dører/vinduer som sto rett inntil en som slettes, får gerikt og omramming tilbake på den siden
            gjenreis = []
            if not getattr(self, "_i_naboer", False):
                for gid in ids:
                    try:
                        el_ = self.f.by_guid(gid)
                        if el_.is_a("IfcDoor") or el_.is_a("IfcWindow"):
                            v_, m_, b_, _h, _br = self._aapning_data(el_)
                            gjenreis += [n.GlobalId for n in self._naboaapninger(v_, m_ - b_ / 2, m_ + b_ / 2, unntak=gid) if n.GlobalId not in ids]
                    except Exception:
                        pass
            for gid in ids:
                try:
                    el = self.f.by_guid(gid)
                except Exception:
                    continue
                berort.add(gid)
                # utsparing/nisje valgt direkte: veggen får hullet lukket igjen
                if el.is_a("IfcOpeningElement"):
                    for vr in el.VoidsElements or []:
                        berort.add(vr.RelatingBuildingElement.GlobalId)
                # Dør/vindu: fjern også åpningen den fyller, og bygg verten på nytt
                for rel in getattr(el, "FillsVoids", []) or []:
                    ap = rel.RelatingOpeningElement
                    for vr in ap.VoidsElements or []:
                        berort.add(vr.RelatingBuildingElement.GlobalId)
                    API("root.remove_product", self.f, product=ap)
                # Vegg: fjern dører/vinduer i den
                for rel in getattr(el, "HasOpenings", []) or []:
                    ap = rel.RelatedOpeningElement
                    berort.add(ap.GlobalId)
                    for fr in ap.HasFillings or []:
                        berort.add(fr.RelatedBuildingElement.GlobalId)
                        API("root.remove_product", self.f, product=fr.RelatedBuildingElement)
                    API("root.remove_product", self.f, product=ap)
                naboer = []
                if el.is_a("IfcWall"):
                    for rel in list(getattr(el, "ConnectedTo", []) or []) + list(getattr(el, "ConnectedFrom", []) or []):
                        n = rel.RelatedElement if rel.RelatingElement == el else rel.RelatingElement
                        naboer.append(n)
                API("root.remove_product", self.f, product=el)
                for n in naboer:
                    self._regenerer_vegg(n)
                    berort.add(n.GlobalId)
            if gjenreis:
                self._i_naboer = True
                try:
                    for g in dict.fromkeys(gjenreis):
                        try:
                            r2 = self.endre_aapning(g)
                            if isinstance(r2, tuple):
                                berort |= set(r2[1])
                        except Exception:
                            pass
                finally:
                    self._i_naboer = False
            return {"slettet": list(ids)}, berort
        return self.kjor(fn)

    def flytt(self, ids, dx, dy, dz=0.0):
        def fn():
            berort = set()
            for gid in ids:
                el = self.f.by_guid(gid)
                if self._transformer_anno(el, lambda p: (p[0] + float(dx), p[1] + float(dy))):
                    berort.add(gid)
                    continue
                if el.is_a("IfcAnnotation") and self.flytt_markor(gid, float(dx), float(dy)):
                    berort.add(gid)
                    continue
                if (el.is_a("IfcOpeningElement") and not uel.get_pset(el, "ViddeArch_Utsparing")) or not getattr(el, "ObjectPlacement", None):
                    continue
                if el.is_a("IfcOpeningElement"):
                    for vr in el.VoidsElements or []:
                        berort.add(vr.RelatingBuildingElement.GlobalId)
                # Dør/vindu flyttes med åpningen sin
                m = upl.get_local_placement(el.ObjectPlacement).copy()
                m[0][3] += self.tilp(dx)
                m[1][3] += self.tilp(dy)
                m[2][3] += self.tilp(dz)
                API("geometry.edit_object_placement", self.f, product=el, matrix=m, is_si=False)
                berort.add(gid)
                for rel in getattr(el, "FillsVoids", []) or []:
                    ap = rel.RelatingOpeningElement
                    am = upl.get_local_placement(ap.ObjectPlacement).copy()
                    am[0][3] += self.tilp(dx); am[1][3] += self.tilp(dy); am[2][3] += self.tilp(dz)
                    API("geometry.edit_object_placement", self.f, product=ap, matrix=am, is_si=False)
                    for vr in ap.VoidsElements or []:
                        berort.add(vr.RelatingBuildingElement.GlobalId)
                for rel in getattr(el, "HasOpenings", []) or []:
                    for fr in rel.RelatedOpeningElement.HasFillings or []:
                        berort.add(fr.RelatedBuildingElement.GlobalId)
                if el.is_a("IfcWall"):
                    for rel in list(getattr(el, "ConnectedTo", []) or []) + list(getattr(el, "ConnectedFrom", []) or []):
                        n = rel.RelatedElement if rel.RelatingElement == el else rel.RelatingElement
                        berort.add(n.GlobalId)
            for gid in list(berort):
                w = self.f.by_guid(gid)
                if w.is_a("IfcWall") and uel.get_material(w, should_skip_usage=False) is not None:
                    self._regenerer_vegg(w)
            return {"flyttet": list(ids)}, berort
        return self.kjor(fn)

    def sett_navn(self, gid, navn):
        def fn():
            el = self.f.by_guid(gid)
            API("attribute.edit_attributes", self.f, product=el, attributes={"Name": navn})
            return {"id": gid}, {gid}
        return self.kjor(fn)

    def sett_vegghoyde(self, gid, hoyde):
        def fn():
            w = self.f.by_guid(gid)
            body = urep.get_representation(w, "Model", "Body", "MODEL_VIEW")
            if not body:
                raise ValueError("Veggen har ingen 3D-form")
            endret = False
            for it in body.Items:
                while it.is_a("IfcBooleanResult"):
                    it = it.FirstOperand
                if it.is_a("IfcExtrudedAreaSolid"):
                    it.Depth = self.tilp(float(hoyde))
                    endret = True
            if not endret:
                raise ValueError("Høyden kan ikke endres på denne veggen")
            return {"id": gid}, {gid}
        return self.kjor(fn)

    def ny_etasje(self, navn, kote):
        def fn():
            e = self._ny_etasje(navn, float(kote))
            return {"id": e.GlobalId}, set()
        return self.kjor(fn)[0]

    def endre_etasje(self, gid, navn=None, kote=None):
        def fn():
            e = self.etasje(gid)
            if navn is not None:
                e.Name = navn
            if kote is not None:
                e.Elevation = self.tilp(float(kote))
                #: delene i etasjen følger med når koten endres (de er plassert relativt til etasjen)
                rp = e.ObjectPlacement.RelativePlacement if e.ObjectPlacement else None
                if rp is not None and rp.is_a("IfcAxis2Placement3D"):
                    x, y = rp.Location.Coordinates[0], rp.Location.Coordinates[1]
                    foreldre = upl.get_local_placement(e.ObjectPlacement.PlacementRelTo)[2][3] if e.ObjectPlacement.PlacementRelTo else 0.0
                    rp.Location = self.f.createIfcCartesianPoint((float(x), float(y), float(self.tilp(float(kote)) - foreldre)))
                else:
                    m = upl.get_local_placement(e.ObjectPlacement).copy()
                    m[2][3] = self.tilp(float(kote))
                    API("geometry.edit_object_placement", self.f, product=e, matrix=m, is_si=False)
            berort = {x.GlobalId for x in uel.get_decomposition(e) if x.is_a("IfcProduct")} if kote is not None else set()
            if kote is not None:
                berort |= self._oppdater_toppkobling()
            return {"id": gid}, berort
        return self.kjor(fn)[0]

    # ---------- informasjon ----------
    def egenskaper(self, gid):
        el = self.f.by_guid(gid)
        t = uel.get_type(el)
        beh = self._beholder(el)
        mat = uel.get_material(el, should_skip_usage=True)
        lag = []
        if mat is not None and mat.is_a("IfcMaterialLayerSet"):
            for l in mat.MaterialLayers:
                lag.append({"materiale": l.Material.Name if l.Material else "", "tykkelse": self.tilm(l.LayerThickness or 0)})
        psets = {}
        for navn, verdier in (uel.get_psets(el) or {}).items():
            psets[navn] = {k: (v if isinstance(v, (int, float, str, bool)) or v is None else str(v)) for k, v in verdier.items() if k != "id"}
        ut = {
            "id": gid, "klasse": el.is_a(), "navn": el.Name or "", "beskrivelse": getattr(el, "Description", None) or "",
            "type": t.Name if t else None, "typeId": t.GlobalId if t else None,
            "etasje": beh.Name if beh else None, "lag": lag, "ifcLag": self.lag_av(el), "psets": psets,
            "parametrisk": False,
        }
        ut["lys"] = self.lys_data(el)
        if el.is_a("IfcSlab"):
            ut["gulvPaa"] = self.gulv_data(el)
            ut["randsone"] = self.randsone_data(el)
        if el.is_a("IfcWall"):
            ut["kledning"] = self.kledning_data(el)
            a = self._vegg_akse(el)
            if a:
                ut["parametrisk"] = uel.get_material(el, should_skip_usage=False) is not None and uel.get_material(el, should_skip_usage=False).is_a("IfcMaterialLayerSetUsage")
                ut["lengde"] = a[2]
                ut["hoyde"] = self._vegg_hoyde(el)
                ut["tykkelse"] = a[3]
        if el.is_a("IfcSpace"):
            ut.update(self.rom_info(el)["rom"])
            ut["langtNavn"] = getattr(el, "LongName", None) or ""
            try:
                ut["maleverdig"] = self.maleverdig(el)
            except Exception:
                ut["maleverdig"] = None
        if el.is_a("IfcRoof"):
            ut["tak"] = self.tak_data(el)
            ut["takrenne"] = self.takrenne_data(el)
            ut["solceller"] = self.solcelle_data(el)
            ut["attikk"] = self.attikk_data(el)
            ut["kantbord"] = self.kantbord_data(el)
            ut["takutstyr"] = self.takutstyr_data(el)
            ut["grontTak"] = self.gront_tak(el)
            ut["sperrer"] = self.sperre_data(el)
            ut["takstoler"] = self.takstol_data(el)
            ut["lekter"] = self.lekter_data(el)
            ut["harLektesjikt"] = self._lektesjikt(el) is not None
            ut["harSperresjikt"] = self._sperresjikt(el) is not None
        if el.is_a("IfcSlab"):
            ut["bjelkelag"] = self.bjelkelag_data(el)
            ut["harBjelkesjikt"] = self._bjelkesjikt(el) is not None
        if el.is_a("IfcWall"):
            ut["stenderverk"] = self.stenderverk_data(el)
            ut["harStendersjikt"] = self._rammesjikt(el) is not None
        if el.is_a("IfcPipeSegment") and uel.get_pset(el, "ViddeArch_Takrenne"):
            ut["takrennedel"] = True
        if el.is_a("IfcChimney"):
            ut["skorstein"] = self.skorstein_egenskaper(el)
        if el.is_a("IfcStair"):
            ut["trapp"] = self.trapp_data(el)
            ut["trapperekkverk"] = self.trapperekkverk_data(el)
            if ut["trapp"]:
                q = uel.get_pset(el, "Pset_StairCommon") or {}
                ut["trapp"].update({"trinn": q.get("NumberOfRiser"), "opptrinn": self.tilm(q["RiserHeight"]) if q.get("RiserHeight") else None,
                                    "inntrinn": self.tilm(q["TreadLength"]) if q.get("TreadLength") else None})
        if el.is_a("IfcRailing"):
            ut["rekkverk"] = self.rekkverk_data(el)
        if el.is_a("IfcOpeningElement") and uel.get_pset(el, "ViddeArch_Utsparing"):
            ut["utsparing"] = self.utsparing_data(el)
        _bue = uel.get_pset(el, "ViddeArch_Bue") if el.is_a("IfcWall") else None
        if _bue and _bue.get("Radius"):
            ut["bueradius"] = float(_bue["Radius"])
        if el.is_a("IfcWall"):
            _sv = self.skraavegg_data(el)
            if _sv:
                ut["skraavegg"] = _sv
        if el.is_a("IfcCurtainWall"):
            _gf = self.glassfasade_data(el)
            if _gf:
                ut["glassfasade"] = _gf
        if el.is_a("IfcCovering"):
            _fa = self.fall_data(el)
            if _fa:
                ut["fall"] = _fa
        _pr = self.kompleks_profil_data(el) if el.is_a("IfcWall") or el.is_a("IfcBeam") or el.is_a("IfcColumn") else None
        if _pr:
            ut["kompleksProfil"] = _pr
        if el.is_a("IfcWall") and not _pr:
            try:
                ut["veggende"] = self.veggende_data(el)
            except Exception:
                pass
        _sk = self.skall_data(gid) if el.is_a("IfcRoof") else None
        if _sk:
            ut["skall"] = _sk
        _mo = self.morph_data(gid) if el.is_a("IfcBuildingElementProxy") else None
        if _mo:
            ut["morph"] = _mo
        if el.is_a("IfcGeographicElement"):
            _tf = uel.get_pset(el, "ViddeArch_Terrengflate")
            _vg = uel.get_pset(el, "ViddeArch_Vegetasjon")
            if _tf:
                ut["terrengflate"] = {"art": _tf.get("Art"), "planert": _tf.get("Planert") or "", "areal": _tf.get("Areal")}
            elif _vg:
                ut["vegetasjon"] = {"art": _vg.get("Art"), "hoyde": _vg.get("Hoyde"), "krone": _vg.get("Krone")}
            elif uel.get_pset(el, "ViddeArch_Terreng"):
                ut["terreng"] = self.terrengdata()
        try:
            to = self.takopplett_data(gid)
        except Exception:
            to = None
        if to:
            ut["takopplett"] = to
        try:
            inr = self.innredning_data(el)
            if inr:
                ut["innredning"] = inr
        except Exception:
            pass
        if el.is_a("IfcDoor") or el.is_a("IfcWindow"):
            ut["bredde"] = self.tilm(el.OverallWidth) if el.OverallWidth else None
            ut["slag"] = getattr(el, "OperationType", None)
            ut["apen"] = float((uel.get_pset(el, "ViddeArch_Aapning") or {}).get("Apen") or 0)
            if el.is_a("IfcDoor"):
                ut["slaar"] = self.slaar_inn_ut(el)
            try:
                ut["brystning"] = round(self._aapning_data(el)[4], 4)
            except Exception:
                ut["brystning"] = None
            ut["hoyde"] = self.tilm(el.OverallHeight) if el.OverallHeight else None
            _ap = uel.get_pset(el, "ViddeArch_Aapning") or {}
            ut["sprosser"] = _ap.get("Sprosser") or ""
            ut["foring"] = _ap.get("Foring", True) is not False
            ut["omramming"] = _ap.get("Omramming")
            ut["terskel"] = _ap.get("Terskel")
        return ut

    def status(self):
        p = (self.f.by_type("IfcProject") or [None])[0]
        return {
            "sti": self.sti, "navn": (p.Name if p else "") or "", "skjema": self.f.schema, "endret": self.endret,
            "kanAngre": bool(self.angre), "kanGjorOm": bool(self.gjor_om),
            "etasjer": self.etasjer(), "arbeidsark": self.arbeidsark(alle=True), "typer": self.typer(),
            "antall": len(self.f.by_type("IfcProduct")), "antallDeler": len(self.f.by_type("IfcElement")), "antallSnitt": len(self.snitt(alle=True)), "antallDetaljer": len(self._snittdetaljer()),
            "enheter": self.enhetssystem(),
            "regelvalg": (uel.get_pset(self.f.by_type("IfcProject")[0], "ViddeArch_Regler") or {}).get("Regelsett") or "auto",
        }

    # ---------- geometri ----------
    def _innstillinger(self):
        s = ifcopenshell.geom.settings()
        s.set("use-world-coords", True)
        s.set("weld-vertices", True)
        s.set("apply-default-materials", True)
        return s

    def _stilnavn(self, navn):
        """Geometrimotoren navngir stiler uten materiale etter id (IfcSurfaceStyleShading-1163); bruk navnet på overflatestilen."""
        mm = re.match(r"^IfcSurfaceStyle\w*-(\d+)$", navn or "")
        if not mm:
            return navn
        try:
            e = self.f.by_id(int(mm.group(1)))
            if e.is_a("IfcSurfaceStyle"):
                return e.Name or navn
            for inv in self.f.get_inverse(e):
                if inv.is_a("IfcSurfaceStyle") and inv.Name:
                    return inv.Name
        except Exception:
            pass
        return navn

    def _pakk(self, shape, el=None):
        g = shape.geometry
        el = el or self.f.by_id(shape.id)
        v = np.asarray(g.verts, dtype=np.float32)
        fc = np.asarray(g.faces, dtype=np.uint32)
        mid = np.asarray(g.material_ids, dtype=np.int32)
        mats = []
        for m in g.materials:
            d = m.diffuse
            try:
                rgb = [d.r(), d.g(), d.b()]
            except Exception:
                rgb = list(d) if d else [0.8, 0.8, 0.8]
            try:
                tr = float(m.transparency) if m.has_transparency else 0.0
            except Exception:
                tr = 0.0
            if not math.isfinite(tr):
                tr = 0.0
            rgb = [float(x) if math.isfinite(float(x)) else 0.8 for x in rgb]
            mats.append({"farge": rgb, "gjennomsiktig": max(0.0, min(1.0, tr)), "navn": self._stilnavn(m.name)})
        try:
            ny = self._sjiktmesh(el, v, fc)
            if ny:
                mats, mid, v, fc = ny
            else:
                ny = self._sjiktfarger(el, v, fc)
                if ny:
                    mats, mid = ny
        except Exception:
            pass
        # materialkategori (tre, mur, betong, metall …) brukes i 3D til mønster: stående kledning, teglrader, takplater
        kat = {m_.Name: (m_.Category or "") for m_ in self.f.by_type("IfcMaterial")}
        eget = ""
        try:
            mm_ = uel.get_material(el, should_skip_usage=True)
            if mm_ is not None and mm_.is_a("IfcMaterial"):
                eget = mm_.Category or ""
            elif mm_ is not None and mm_.is_a("IfcMaterialLayerSet") and mm_.MaterialLayers:
                eget = mm_.MaterialLayers[0].Material.Category or ""
            elif mm_ is not None and mm_.is_a("IfcMaterialProfileSet") and mm_.MaterialProfiles:
                eget = mm_.MaterialProfiles[0].Material.Category or ""
        except Exception:
            pass
        for m_ in mats:
            m_["kategori"] = kat.get(m_.get("navn") or "", "") or eget
        try:
            mats = self._bruk_farger(el, mats)
        except Exception:
            pass
        try:
            mid, mats = self._bruk_flatemaling(el, v, fc, mid, mats)
        except Exception:
            pass
        beh = self._beholder(el)
        ekstra = {}
        if el.is_a("IfcWall"):
            try:
                a = self._vegg_akse(el)
                if a:
                    ekstra = {"akse": [float(a[0][0]), float(a[0][1]), float(a[1][0]), float(a[1][1])], "tykkelse": a[3] or 0.2, "y0": self._vegg_y0(el),
                              "kote": float(a[0][2])}
                    ekstra["sjikt"] = self._sjiktgrenser(el)
            except Exception:
                pass
        if el.is_a("IfcSpace"):
            ekstra.update(self.rom_info(el))
            beh = el.Decomposes[0].RelatingObject if getattr(el, "Decomposes", None) else beh
        return {
            **ekstra,
            "id": el.GlobalId, "klasse": el.is_a(), "navn": el.Name or "", "utsparing": bool(el.is_a("IfcOpeningElement")), "etasje": beh.GlobalId if beh and beh.is_a("IfcBuildingStorey") else None, "ifcLag": self.lag_av(el), "altSkjult": self.skjult_alternativ(el), "omriss": self.omriss_av(el), "hull": self._hull_i(el), "operator": (getattr(el, "ObjectType", None) or "") == "OPERATOR", "lys": self.lys_data(el), "mvo": self.mvo_kategori(el), "aapningsbredde": (self.tilm(el.OverallWidth) if el.is_a() in ("IfcDoor", "IfcWindow") and getattr(el, "OverallWidth", None) else None),
            "v": b64(v, np.float32), "f": b64(fc, np.uint32), "m": b64(mid, np.int32), "mat": mats,
        }

    def _sjiktfarger(self, el, v, fc):
        """3D-visning av sjiktede vegger: ytterste sjikt vises på den ene siden, innerste på den andre og kjernen
        (tykkeste sjikt) på toppen og endene – slik man ser en ferdig vegg. Bare visning; IFC-en er uendret."""
        if not el.is_a("IfcWall"):
            return None
        bruk = uel.get_material(el)
        if bruk is None or not bruk.is_a("IfcMaterialLayerSetUsage"):
            return None
        lag = [l for l in bruk.ForLayerSet.MaterialLayers if l.Material is not None]
        if len(lag) < 2:
            return None
        V = v.reshape(-1, 3)
        F = fc.reshape(-1, 3)
        if not len(F):
            return None
        mat = np.array(upl.get_local_placement(el.ObjectPlacement), float)
        y = mat[:3, 1] / (np.linalg.norm(mat[:3, 1]) or 1)
        if (bruk.DirectionSense or "POSITIVE") == "NEGATIVE":
            y = -y
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        d = n @ y
        kjerne = max(lag, key=lambda l: l.LayerThickness or 0)

        def farge(l):
            f = self._mat_farge(l.Material) or [0.8, 0.8, 0.8]
            return {"farge": [float(x) for x in f], "gjennomsiktig": 0.0, "navn": l.Material.Name}
        mats = [farge(lag[0]), farge(lag[-1]), farge(kjerne)]
        mid = np.full(len(F), 2, dtype=np.int32)
        mid[d < -0.7] = 0
        mid[d > 0.7] = 1
        return mats, mid

    def _visning_innstillinger(self):
        """Som _innstillinger, men vegger, dekker og tak deles i sjikt med hvert sitt bygningsmateriale (kledning ute, gips inne) i 3D."""
        return self._innstillinger()

    _RAMMESETT = ("ViddeArch_Opplettsverk", "ViddeArch_Stenderverk", "ViddeArch_Sperrer", "ViddeArch_Lekter", "ViddeArch_Bjelkelag", "ViddeArch_Takstoler")

    def _rammesamling(self, el):
        """Samlingen (stenderverk, sperrer, lekter) en stender/sperre hører til – de vises som én del i 3D."""
        if el.is_a("IfcElementAssembly"):
            ps = uel.get_psets(el) or {}
            return el if any(k in ps for k in self._RAMMESETT) else None
        if not el.is_a("IfcMember"):
            return None
        a = uel.get_aggregate(el)
        if a is None:
            return None
        ps = uel.get_psets(a) or {}
        return a if any(k in ps for k in self._RAMMESETT) else None

    def _pakk_samling(self, asm, nett):
        """Ett trekantnett for hele stenderverket/sperrene: mange små deler blir én tegning i 3D (raskere), IFC-en har delene hver for seg."""
        vs, fs, n0 = [], [], 0
        for v, f in nett:
            vs.append(v.reshape(-1, 3))
            fs.append(f.reshape(-1, 3) + n0)
            n0 += len(v) // 3
        if not vs:
            return None
        v = np.concatenate(vs).astype(np.float32).ravel()
        fc = np.concatenate(fs).astype(np.uint32).ravel()
        mid = np.zeros(len(fc) // 3, dtype=np.int32)
        beh = self._beholder(asm)
        lekt = bool(uel.get_pset(asm, "ViddeArch_Lekter"))
        mats = [{"farge": [0.72, 0.66, 0.48] if lekt else [0.86, 0.72, 0.52], "gjennomsiktig": 0.0, "navn": "Konstruksjonsvirke", "kategori": "wood"}]
        return {"id": asm.GlobalId, "klasse": "IfcElementAssembly", "navn": asm.Name or "", "utsparing": False,
                "etasje": beh.GlobalId if beh and beh.is_a("IfcBuildingStorey") else None, "ifcLag": self.lag_av(asm), "altSkjult": self.skjult_alternativ(asm),
                "omriss": None, "hull": [], "operator": False, "lys": None, "mvo": self.mvo_kategori(asm), "aapningsbredde": None,
                "v": b64(v, np.float32), "f": b64(fc, np.uint32), "m": b64(mid, np.int32), "mat": mats}

    # boks: 8 hjørner (indeks = bit x, bit y, bit z) og 12 trekanter med normaler utover
    _BOKS_F = np.array([[0, 2, 3], [0, 3, 1], [4, 5, 7], [4, 7, 6], [0, 1, 5], [0, 5, 4],
                        [2, 6, 7], [2, 7, 3], [0, 4, 6], [0, 6, 2], [1, 3, 7], [1, 7, 5]], dtype=np.uint32)

    def _rask_boks(self, el):
        """Trekantnett for en rett boks (stender, svill, lekt …) regnet direkte, uten geometrikjernen.
        Gjelder bare når delen er én ekstrudert rektangelprofil i verdenskoordinater – ellers None."""
        try:
            import ifcopenshell.util.placement as _upl
            Mx = np.asarray(_upl.get_local_placement(el.ObjectPlacement), float) if el.ObjectPlacement is not None else np.eye(4)
            reps = el.Representation.Representations if el.Representation else []
            body = [r for r in reps if r.RepresentationIdentifier == "Body"]
            if len(body) != 1 or len(body[0].Items) != 1:
                return None
            it = body[0].Items[0]
            if not it.is_a("IfcExtrudedAreaSolid") or not it.SweptArea.is_a("IfcRectangleProfileDef") or it.SweptArea.Position is not None:
                return None
            if list(it.ExtrudedDirection.DirectionRatios) != [0.0, 0.0, 1.0]:
                return None
            k = self.tilm(1.0)
            pos = it.Position
            o = np.array(pos.Location.Coordinates, float) * k
            z = np.array(pos.Axis.DirectionRatios if pos.Axis else (0, 0, 1), float)
            x = np.array(pos.RefDirection.DirectionRatios if pos.RefDirection else (1, 0, 0), float)
            z /= np.linalg.norm(z)
            x = x - z * float(x @ z)
            x /= np.linalg.norm(x)
            y = np.cross(z, x)
            hx, hy, h = it.SweptArea.XDim * k / 2, it.SweptArea.YDim * k / 2, it.Depth * k
            hj = np.array([[(2 * (i & 1) - 1) * hx, (2 * ((i >> 1) & 1) - 1) * hy, ((i >> 2) & 1) * h] for i in range(8)])
            v = o + hj[:, :1] * x + hj[:, 1:2] * y + hj[:, 2:3] * z
            v = v @ Mx[:3, :3].T + Mx[:3, 3] * k
            return v.astype(np.float32).ravel(), self._BOKS_F.ravel().copy()
        except Exception:
            return None

    def _samlingsnett(self, asm, s):
        nett = []
        for rel in getattr(asm, "IsDecomposedBy", []) or []:
            for d in rel.RelatedObjects:
                rb = self._rask_boks(d)
                if rb is not None:
                    nett.append(rb)
                    continue
                try:
                    sh = ifcopenshell.geom.create_shape(s, d)
                    nett.append((np.asarray(sh.geometry.verts, np.float32), np.asarray(sh.geometry.faces, np.uint32)))
                except Exception:
                    pass
        return nett

    def geometri(self, ids=None, strom=False):
        """Lager trekantnett. ids=None: alle elementer (strømmes i biter som hendelser). Ellers bare de oppgitte."""
        s = self._visning_innstillinger()
        if ids is not None:
            finnes, borte = [], []
            samlinger = {}
            for gid in ids:
                try:
                    el = self.f.by_guid(gid)
                except Exception:
                    borte.append(gid)
                    continue
                a = self._rammesamling(el)
                if a is not None:
                    samlinger[a.GlobalId] = a
                    if el.is_a("IfcMember"):
                        borte.append(gid)  # vises gjennom samlingen
                    continue
                finnes.append(el)
            ut = []
            for a in samlinger.values():
                pk = self._pakk_samling(a, self._samlingsnett(a, s))
                if pk:
                    ut.append(pk)
                else:
                    borte.append(a.GlobalId)
            for el in finnes:
                if (el.is_a("IfcOpeningElement") and not uel.get_pset(el, "ViddeArch_Utsparing")) or not getattr(el, "Representation", None):
                    borte.append(el.GlobalId)
                    continue
                try:
                    sh = ifcopenshell.geom.create_shape(s, el)
                    ut.append(self._pakk(sh, el))
                except Exception:
                    borte.append(el.GlobalId)
            return {"elementer": ut, "borte": borte}
        # rette bokser i trevirket regnes direkte (mye raskere enn geometrikjernen), resten går gjennom kjernen
        rammer, raske = {}, []
        for m_ in self.f.by_type("IfcMember"):
            a = self._rammesamling(m_)
            if a is None:
                continue
            rb = self._rask_boks(m_)
            if rb is not None:
                rammer.setdefault(a.GlobalId, [a, []])[1].append(rb)
                raske.append(m_)
        it = ifcopenshell.geom.iterator(s, self.f, max(1, multiprocessing.cpu_count() - 1), exclude=[o for o in self.alle("IfcOpeningElement") if not uel.get_pset(o, "ViddeArch_Utsparing")] + raske)
        biter, antall = [], len(raske)
        if it.initialize():
            while True:
                try:
                    sh = it.get()
                    el_ = self.f.by_id(sh.id)
                    a = self._rammesamling(el_)
                    if a is not None:
                        rammer.setdefault(a.GlobalId, [a, []])[1].append((np.asarray(sh.geometry.verts, np.float32), np.asarray(sh.geometry.faces, np.uint32)))
                    else:
                        biter.append(self._pakk(sh, el_))
                except Exception:
                    pass
                antall += 1
                if strom and len(biter) >= 200:
                    send({"event": "meshes", "data": {"elementer": biter}})
                    biter = []
                if not it.next():
                    break
        for a, nett in rammer.values():
            try:
                pk = self._pakk_samling(a, nett)
                if pk:
                    biter.append(pk)
            except Exception:
                pass
        if strom:
            if biter:
                send({"event": "meshes", "data": {"elementer": biter}})
            return {"antall": antall}
        return {"elementer": biter, "borte": []}


# ---------------------------------------------------------------- kommandoer

M = Modell()


def _med_annotasjoner(ids, res):
    """Når 2D-elementer er endret: send med 2D-elementene i etasjen, så tegneflaten viser dem med en gang."""
    for gid in ids:
        try:
            el = M.f.by_guid(gid)
        except RuntimeError:
            continue
        if el.is_a("IfcAnnotation"):
            beh = M._beholder(el)
            if beh is not None:
                return {**res, "annotasjoner": M.annotasjoner(beh.GlobalId)}
    return res


def med_geometri(res_berort):
    res, berort = res_berort
    return {**res, "geometri": M.geometri(sorted(berort)), "status": M.status()}


def h_status(a):
    return M.status()


def h_tegn_svg(a):
    t = M.tegn({**a["tegning"], "skala": a.get("skala", 100)})
    if a.get("ark"):
        return {"svg": M.svg_ark(t, a.get("skala", 100), a.get("format", "A3"), M.tittelfelt(a["tegning"], a.get("felt"))), "navn": t["navn"]}
    skala = a.get("skala", 100)
    x0, y0, x1, y1 = M._grenser(t["prim"], skala)
    k = 1000.0 / skala
    marg = 10
    W, H = (x1 - x0) * k + 2 * marg, (y1 - y0) * k + 2 * marg
    innhold = M.svg_tegning(t["prim"], skala, marg - x0 * k, marg + y1 * k)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H:.1f}mm" viewBox="0 0 {W:.2f} {H:.2f}" '
           f'font-family="Inter, DejaVu Sans, sans-serif"><rect width="{W:.2f}" height="{H:.2f}" fill="#fff"/>{innhold}</svg>')
    return {"svg": svg, "navn": t["navn"]}


def h_eksporter(a):
    """Lagrer tegningene som SVG-ark (for PDF), DXF eller DWG. Ett ark/én fil per tegning."""
    format_ = a["format"]
    ut = []
    for i, td in enumerate(a["tegninger"]):
        t = M.tegn({**td, "skala": a.get("skala", 100)})
        sti = a["stier"][i]
        if format_ == "dxf":
            M.dxf(t["prim"], sti, a.get("skala", 100))
        elif format_ == "dwg":
            raise ValueError("DWG-eksport kommer med vår egen DWG-skriver. Bruk DXF til da.")
        else:
            felt = M.tittelfelt(td, {**(a.get("felt") or {}), "nummer": None, "tegning": None})
            felt["tegning"] = t["navn"]
            ut.append(M.svg_ark(t, a.get("skala", 100), a.get("ark", "A3"), felt))
            continue
        ut.append(sti)
    return {"filer": ut}


KOMMANDOER = {
    "ping": lambda a: {"versjon": VERSJON, "ifcopenshell": ifcopenshell.version},
    "ny": lambda a: (M.ny(a.get("etasjer", 2), a.get("etasjehoyde", 3.0), a.get("navn") or "Nytt prosjekt", a.get("rader"), a.get("nederste", 0.0)), M.status())[1],
    "aapne": lambda a: ({**M.aapne_prosjekt(a["sti"]), **M.status()} if er_prosjektfil(a["sti"]) else (M.aapne(a["sti"]), M.status())[1]),
    "lagre": lambda a: {"sti": (M.lagre_prosjekt(a.get("sti") or M.sti, a.get("miniatyr"), a.get("ui")) if (a.get("sti") or M.sti or "").lower().endswith(".vidarch") else M.lagre(a.get("sti"))), **M.status()},
    "eksporterIfc": lambda a: {"sti": M.eksporter_ifc(a["sti"], a.get("versjon", "IFC4"))},
    "miniatyr": lambda a: {"bilde": M.miniatyr_av(a["sti"])},
    "status": h_status,
    "geometri": lambda a: M.geometri(a.get("ids"), strom=a.get("strom", False)),
    "vegg": lambda a: med_geometri(M.vegg(a["p1"], a["p2"], a["etasje"], a.get("type"), a.get("hoyde"), a.get("ref", "ute"))),
    "dekke": lambda a: med_geometri(M.dekke(a["punkter"], a["etasje"], a.get("type"))),
    "aapning": lambda a: med_geometri(M.aapning(a["vegg"], a["avstand"], a["bredde"], a["hoyde"], a.get("brystning", 0.0),
                                                 a.get("art", "dor"), a.get("type"), a.get("slag", "SINGLE_SWING_LEFT"), a.get("speil", False), a.get("egen"))),
    "slett": lambda a: med_geometri(M.slett(a["ids"])),
    "flytt": lambda a: med_geometri(M.flytt(a["ids"], a["dx"], a["dy"], a.get("dz", 0.0))),
    "navn": lambda a: med_geometri(M.sett_navn(a["id"], a["navn"])),
    "vegghoyde": lambda a: med_geometri(M.sett_vegghoyde(a["id"], a["hoyde"])),
    "nyEtasje": lambda a: {**M.ny_etasje(a["navn"], a["kote"]), "status": M.status()},
    "hjornekasser": lambda a: med_geometri(M.hjornekasser(a["etasje"], a.get("bredde", 0.123), a.get("tykkelse", 0.023), a.get("farge", "hvit"), a.get("innvendige", False), a.get("list", 0.034), a.get("ids"))),
    "fjernHjornekasser": lambda a: med_geometri(M.fjern_hjornekasser(a["etasje"])),
    "etasjeoppsett": lambda a: {**M.etasjeoppsett(a["rader"], a.get("nederste"), a.get("slettInnhold", False)), "status": M.status()},
    "endreEtasje": lambda a: {**M.endre_etasje(a["id"], a.get("navn"), a.get("kote")), "status": M.status()},
    "lagType": lambda a: {**M.lag_type(a["klasse"], a["navn"], a["lag"]), "status": M.status()},
    "egenskaper": lambda a: M.egenskaper(a["id"]),
    "soyle": lambda a: med_geometri(M.lag_med_type(lambda: M.soyle(a["punkt"], a["etasje"], a.get("form", "rektangel"), a.get("bredde", 0.2), a.get("dybde", 0.2), a.get("hoyde"), a.get("materiale", "betong")), "soyle", a.get("typeNavn"))),
    "verktoytyper": lambda a: M.verktoytyper(),
    "vegetasjon": lambda a: med_geometri(M.vegetasjon(a.get("punkt") or [0, 0], a.get("etasje"), a.get("art", "lovtre"), a.get("hoyde"), a.get("krone"), a.get("lengde"), a.get("retning", 0))),
    "terrengflate": lambda a: med_geometri(M.terrengflate(a.get("punkter") or [], a.get("etasje"), a.get("art", "gress"), a.get("hoyde"))),
    "vegetasjonsarter": lambda a: M.vegetasjonsarter(),
    "hoydeinfo": lambda a: M.hoydeinfo(a.get("id")),
    "settHoyder": lambda a: med_geometri(M.sett_hoyder(a.get("id"), a.get("underkant"), a.get("overkant"), a.get("hoyde"))),
    "paramtyper": lambda a: M.paramtyper(a["klasse"]),
    "nyParamtype": lambda a: {**M.ny_paramtype(a["klasse"], a.get("navn"), a.get("verdier"), a.get("gruppe", "")), "status": M.status()},
    "endreParamtype": lambda a: med_geometri(M.endre_paramtype(a["id"], a.get("navn"), a.get("verdier"), a.get("gruppe"))),
    "dupliserParamtype": lambda a: {**M.dupliser_paramtype(a["id"]), "status": M.status()},
    "slettParamtype": lambda a: {**M.slett_paramtype(a["id"]), "status": M.status()},
    "ifcAnalyse": lambda a: M.ifc_analyse(a["sti"]),
    "tegningssprak": lambda a: {"sprak": M.tegningssprak()},
    "settTegningssprak": lambda a: {**M.sett_tegningssprak(a["sprak"]), "status": M.status()},
    "klaring": lambda a: M.klaring(M.f.by_guid(a["id"]) if a.get("id") else None),
    "armer": lambda a: med_geometri(M.armer(a["id"], **(a.get("oppsett") or {}))),
    "fjernArmering": lambda a: med_geometri(M.fjern_armering(a["id"])),
    "boyeliste": lambda a: M.boyeliste(a.get("id")),
    "armeringsoppsett": lambda a: {**M.armeringsoppsett(M.f.by_guid(a["id"])), "betong": M._er_betong(M.f.by_guid(a["id"]))},
    "mobelliste": lambda a: M.mobelliste(),
    "fliseliste": lambda a: M.fliseliste(),
    "himlingsliste": lambda a: M.himlingsliste(),
    "fliserOgHimling": lambda a: M.fliser_og_himling(),
    "veggfliser": lambda a: M.veggfliser(M.f.by_guid(a["id"])),
    "himlingsraster": lambda a: M.himlingsraster(M.f.by_guid(a["id"])),
    "settVeggfliser": lambda a: {**M.sett_veggfliser(a["ids"], a.get("bredde"), a.get("lengde"), a.get("fuge", 0.002), a.get("hoyde"), a.get("start", "hjorne"), bool(a.get("fjern"))), "status": M.status()},
    "settHimlingsraster": lambda a: {**M.sett_himlingsraster(a["ids"], a.get("bredde"), a.get("lengde"), a.get("start", "fuge_senter"), a.get("vinkel", 0.0), bool(a.get("fjern"))), "status": M.status()},
    "fliseplan": lambda a: M.fliseplan(M.f.by_guid(a["id"])),
    "settFliseplan": lambda a: {**M.sett_fliseplan(a["ids"], a.get("bredde"), a.get("lengde"), a.get("fuge", 0.003), a.get("start", "senter"), a.get("vinkel", 0.0), a.get("forskyv", 0.0), bool(a.get("fjern"))), "status": M.status()},
    "produkt": lambda a: M.produkt(M.f.by_guid(a["id"])),
    "settProdukt": lambda a: {**M.sett_produkt(a["ids"], a.get("verdier")), "status": M.status()},
    "romskjema": lambda a: M.romskjema(),
    "settRomfarger": lambda a: med_geometri(M.sett_romfarger(a["ids"], a.get("verdier"))),
    "settRomkrav": lambda a: {**M.sett_romkrav(a["ids"], a.get("verdier")), "status": M.status()},
    "kantstein": lambda a: med_geometri(M.kantstein(a["punkter"], a["etasje"], a.get("art", "granitt"), a.get("synlig"))),
    "stottemur": lambda a: med_geometri(M.stottemur(a["punkter"], a["etasje"], a.get("art", "betong"), a.get("hoyde", 1.0), a.get("tykkelse"), a.get("toppkote"))),
    "gjerde": lambda a: med_geometri(M.gjerde(a["punkter"], a["etasje"], a.get("art", "staket"), a.get("hoyde", 1.2))),
    "masseberegning": lambda a: M.masseberegning(),
    "byggegrop": lambda a: med_geometri(M.byggegrop(a.get("punkter"), a.get("bunnkote"), a.get("arbeidsrom", 0.5), a.get("skraning", 1.0))),
    "fjernByggegrop": lambda a: med_geometri(M.fjern_byggegrop()),
    "byggegropData": lambda a: M.byggegrop_data(),
    "maallaas": lambda a: M.maallaas(a["id"]),
    "faser": lambda a: M.faser(),
    "georeferanse": lambda a: M.georeferanse(),
    "brannceller": lambda a: M.brannceller(),
    "parkering": lambda a: med_geometri(M.parkering(a["p1"], a["p2"], a["etasje"], a.get("bredde", 2.5), a.get("lengde", 5.0), a.get("side", 1), a.get("hc", 0), a.get("hcBredde", 4.5))),
    "parkeringsliste": lambda a: M.parkeringsliste(),
    "hullforslag": lambda a: M.hullforslag(a.get("klaring", 0.05)),
    "lydkontroll": lambda a: M.lydkontroll(),
    "foreslaSnusirkler": lambda a: M.foresla_snusirkler(),
    "ifcKvalitet": lambda a: M.ifc_kvalitet(a.get("mottaker", "alle")),
    "ifcKvalitetRapport": lambda a: M.ifc_kvalitet_rapport(a["sti"], a.get("mottaker", "alle"), a.get("tekster")),
    "ifcKvalitetFiks": lambda a: M.ifc_kvalitet_fiks(),
    "statikk": lambda a: M.statikk(),
    "signaturer": lambda a: M.signaturer(a.get("kontroller", True)),
    "signer": lambda a: M.signer(a["fag"], a.get("navn", ""), a.get("rolle", ""), a.get("bedrift", ""), a.get("orgnr", ""), a.get("epost", ""), a.get("brukerId", ""), a.get("kommentar", ""), bool(a.get("verifisert"))),
    "fjernSignatur": lambda a: M.fjern_signatur(a["fag"]),
    "signaturrapport": lambda a: M.signaturrapport(a["sti"]),
    "lastgrunnlag": lambda a: M.lastgrunnlag(),
    "settLastgrunnlag": lambda a: M.sett_lastgrunnlag(**a),
    "settNyttelastkategori": lambda a: M.sett_nyttelastkategori(a["ids"], a.get("kategori", "")),
    "statikkInnstillinger": lambda a: M.statikk_innstillinger(),
    "settStatikk": lambda a: M.sett_statikk(**{k: v for k, v in a.items() if k in ("opplager", "forbindelse", "klimaklasse", "vind", "vindretning", "vindAuto", "vindbredde", "avstivet")}),
    "statikklaster": lambda a: M.statikklaster(a["id"]),
    "settStatikklast": lambda a: M.sett_statikklast(a["ids"], a.get("gLinje"), a.get("qLinje"), a.get("gPunkt"), a.get("qPunkt")),
    "hoydekurver": lambda a: M.hoydekurver_innstilling(),
    "settHoydekurver": lambda a: M.sett_hoydekurver(a.get("vis", True), a.get("ekvidistanse", 0.5)),
    "ifcKvalitetForslag": lambda a: M.ifc_kvalitet_forslag(a["art"]),
    "brukIfcKvalitetForslag": lambda a: M.bruk_ifc_kvalitet_forslag(a["art"], a.get("ids")),
    "ifcKvalitetIds": lambda a: M.ifc_kvalitet_ids(a["sti"], a.get("mottaker", "alle"), a.get("tekster")),
    "eksporterForMottaker": lambda a: M.eksporter_for_mottaker(a["sti"], a.get("mottaker", "alle"), a.get("tekster")),
    "plasserSnusirkler": lambda a: M.plasser_snusirkler(),
    "settLydkrav": lambda a: {**M.sett_lydkrav(a["luftlyd"]), "status": M.status()},
    "settLydklasse": lambda a: med_geometri(M.sett_lydklasse(a["ids"], a.get("verdi", ""))),
    "stigeledning": lambda a: med_geometri(M.stigeledning(a["punkt"], a["fra"], a["til"], a.get("system", "Spillvann"), a.get("form", "rund"), a.get("d", 0.11), a.get("b", 0.3), a.get("h", 0.2), a.get("art", "ror"))),
    "lagHull": lambda a: med_geometri(M.lag_hull(a.get("foringer"), a.get("klaring", 0.05))),
    "romningsavstand": lambda a: M.romningsavstand(a.get("etasje")),
    "settRomningsgrense": lambda a: {**M.sett_romningsgrense(a["maks"]), "status": M.status()},
    "brannkontroll": lambda a: M.brannkontroll(),
    "brannCelleFor": lambda a: M.branncelle_for(M.f.by_guid(a["id"])),
    "settBranncelle": lambda a: med_geometri(M.sett_branncelle(a["ids"], a.get("celle", ""), a.get("type", "Branncelle"), a.get("klasse", ""))),
    "settBrannklasse": lambda a: med_geometri(M.sett_brannklasse(a["ids"], a.get("klasse", ""))),
    "terrengFraFil": lambda a: med_geometri(M.terreng_fra_fil(a["sti"], a.get("rekkefolge", "auto"), a.get("kant", 1.0))),
    "terrengFraPunkter": lambda a: med_geometri(M.terreng_fra_punkter(a["tekst"], a.get("rekkefolge", "auto"), a.get("kant", 1.0))),
    "utsettingspunkter": lambda a: M.utsettingspunkter(a.get("hjorner", True), a.get("soyler", True), a.get("akser", True)),
    "utsettingCsv": lambda a: M.utsetting_csv(),
    "settGeoreferanse": lambda a: {**M.sett_georeferanse(a["epsg"], a["ost"], a["nord"], a.get("hoyde", 0.0), a.get("rotasjon", 0.0)), "status": M.status()},
    "fjernGeoreferanse": lambda a: {**M.fjern_georeferanse(), "status": M.status()},
    "foreslaaGeoreferanse": lambda a: M.foreslaa_georeferanse(a.get("epsg")),
    "tilKart": lambda a: M.til_kart(a["x"], a["y"], a.get("z", 0.0)),
    "fraKart": lambda a: M.fra_kart(a["ost"], a["nord"], a.get("hoyde")),
    "settFaser": lambda a: {**M.sett_faser(a["faser"], a.get("aktiv")), "status": M.status()},
    "settAktivFase": lambda a: {**M.sett_aktiv_fase(a["nr"]), "status": M.status()},
    "settFase": lambda a: med_geometri(M.sett_fase(a["ids"], a.get("opprettet"), a.get("revet", "uendret"))),
    "faseFor": lambda a: M.fase_for(a["id"]),
    "faseStatus": lambda a: M.fase_status(a.get("fase", 0), a.get("filter", "vis")),
    "malFlate": lambda a: med_geometri(M.mal_flate(a["id"], a["normal"], a.get("materiale"), a.get("farge"))),
    "fjernFlatemaling": lambda a: med_geometri(M.fjern_flatemaling(a.get("ids") or [])),
    "flatemalingFor": lambda a: M.flatemaling_for(a["id"]),
    "flatemalingsliste": lambda a: M.flatemalingsliste(),
    "laasMaal": lambda a: {**med_geometri(M.laas_maal(a["id"], a["segment"], a.get("verdi"), a.get("laas", True))), "lastHele": True},
    "likAvstand": lambda a: {**med_geometri(M.lik_avstand(a["id"], a.get("paa", True), a.get("visEq"))), "lastHele": True},
    "mua": lambda a: M.mua(),
    "fallanalyse": lambda a: M.fallanalyse(float(a.get("minfall", 0.02)), float(a.get("bredde", 3.0))),
    "settMuaKriterier": lambda a: {**M.sett_mua_kriterier(**(a.get("kriterier") or {})), "status": M.status()},
    "landskapsliste": lambda a: M.landskapsliste(),
    "bjelkekontroll": lambda a: M.bjelkekontroll(M.f.by_guid(a["id"])),
    "settBjelkelast": lambda a: {**M.sett_bjelkelast(a["id"], a.get("lastbredde"), a.get("lastart"), a.get("vinkel")), "status": M.status()},
    "brukBjelkedimensjon": lambda a: {**M.bruk_bjelkedimensjon(a["id"], a["dimensjon"]), "status": M.status()},
    "settKlaring": lambda a: {**M.sett_klaring(a.get("ids"), a.get("side"), a.get("topp"), a.get("bunn"), bool(a.get("fjern"))), "status": M.status()},
    "spennkontroll": lambda a: (lambda el: M.spennkontroll_sperrer(el) if el.is_a("IfcRoof") else M.spennkontroll_bjelkelag(el))(M.f.by_guid(a["id"])),
    "spenntabell": lambda a: M.spenntabell(a.get("art", "dekke"), float(a.get("cc") or 0.6), float(a.get("vinkel") or 30)),
    "laster": lambda a: M.laster(),
    "settLaster": lambda a: {**M.sett_laster(**(a.get("laster") or {})), "status": M.status()},
    "brukDimensjon": lambda a: {**M.bruk_dimensjon(a["id"], a.get("dimensjon"), a.get("cc")), "status": M.status()},
    "ifcSjekk": lambda a: M.ifc_sjekk(),
    "ifcFiks": lambda a: {**M.ifc_fiks(a.get("valg") or []), "status": M.status()},
    "planTilVegger": lambda a: {**M.plan_til_vegger(a["sti"], a["etasje"], a.get("enhet"), a.get("hoyde")), "status": M.status()},
    "konverterIfc": lambda a: {**M.konverter_ifc(a["sti"]), "status": M.status()},
    "nyType": lambda a: {**M.ny_type(a.get("klasse"), a.get("navn"), a.get("lag"), a.get("gruppe", "")), "status": M.status()},
    "endreType": lambda a: med_geometri(M.endre_type(a.get("id"), a.get("navn"), a.get("lag"), a.get("gruppe"))),
    "dupliserType": lambda a: {**M.dupliser_type(a.get("id")), "status": M.status()},
    "slettType": lambda a: {**M.slett_type(a.get("id")), "status": M.status()},
    "bjelke": lambda a: med_geometri(M.bjelke(a["p1"], a["p2"], a["etasje"], a.get("bredde", 0.115), a.get("hoyde", 0.36), a.get("overkant"), a.get("materiale", "tre"))),
    "tak": lambda a: med_geometri(M.lag_med_type(lambda: M.tak(a["punkter"], a["etasje"], a.get("taktype", "saltak"), a.get("vinkel", 30), a.get("tykkelse", 0.3), a.get("utstikk", 0.5), a.get("fot"), a.get("gavler"), a.get("vinkler")), "tak", a.get("typeNavn"), a.get("typeId"))),
    "trapp": lambda a: med_geometri(M.trapp(a["p1"], a["p2"], a["etasje"], a.get("bredde", 1.0), a.get("hoyde"))),
    "trappLop": lambda a: med_geometri(M.lag_med_type(lambda: M.trapp_lop(a["punkter"], a["etasje"], a.get("bredde", 1.0), a.get("hoyde"), materiale=a.get("materiale", "tre"), vendetrinn=a.get("vendetrinn", 0)), "trapp", a.get("typeNavn"))),
    "rekkverk": lambda a: med_geometri(M.lag_med_type(lambda: M.rekkverk(a["punkter"], a["etasje"], a.get("hoyde", 1.0), a.get("fylling", "spiler"), a.get("materiale", "stål")), "rekkverk", a.get("typeNavn"))),
    "maal3d": lambda a: M.maal_3d(),
    "egenskapsdefinisjoner": lambda a: {"definisjoner": M.egenskapsdefinisjoner()},
    "settEgenskapsdefinisjoner": lambda a: M.sett_egenskapsdefinisjoner(a.get("liste") or []),
    "egneEgenskaper": lambda a: {"egenskaper": M.egne_egenskaper(a["id"])},
    "skorstein": lambda a: med_geometri(M.skorstein(a["punkt"], a["etasje"], a.get("form", "rektangel"), a.get("bredde", 0.6), a.get("dybde", 0.6), a.get("vinkel", 0), a.get("lop", 0.2), a.get("overTak", 0.8), a.get("topp"), a.get("materiale", "tegl"))),
    "endreSkorstein": lambda a: med_geometri(M.endre_skorstein(a["id"], **{k: a[k] for k in ("form", "bredde", "dybde", "vinkel", "lop", "overTak", "topp", "materiale") if k in a})),
    "solceller": lambda a: med_geometri(M.solceller(a["id"], a.get("flate"), a.get("staende", True), a.get("bredde", 1.134), a.get("hoyde", 1.722), a.get("kant", 0.3), a.get("watt", 420))),
    "fjernSolceller": lambda a: med_geometri(M.fjern_solceller(a["id"])),
    "trapperekkverk": lambda a: med_geometri(M.trapperekkverk(a["id"], a.get("side", "begge"), a.get("hoyde", 0.9), a.get("fylling", "spiler"), a.get("materiale", "stål"))),
    "fjernTrapperekkverk": lambda a: med_geometri(M.fjern_trapperekkverk(a["id"])),
    "fundament": lambda a: med_geometri(M.fundament(a["ids"], a.get("ringmur", 0.25), a.get("dybde", 0.8), a.get("saaleB", 0.5), a.get("saaleH", 0.2), a.get("materiale", "lettklinker"))),
    "balkong": lambda a: med_geometri(M.balkong(a["punkter"], a["etasje"], a.get("tykkelse", 0.2), a.get("senk", 0.02), a.get("hoyde", 1.0), a.get("fylling", "glass"), a.get("materiale", "stål"))),
    "attikk": lambda a: med_geometri(M.attikk(a["id"], a.get("hoyde", 0.4), a.get("tykkelse", 0.2))),
    "fjernAttikk": lambda a: med_geometri(M.fjern_attikk(a["id"])),
    "sjakt": lambda a: med_geometri(M.sjakt(a["punkter"], a["fra"], a.get("til"), a.get("navn", "Sjakt"))),
    "kantbord": lambda a: med_geometri(M.kantbord(a["id"], a.get("hoyde"), a.get("tykkelse", 0.023), a.get("forkant", True), a.get("vindski", True),
                                                  a.get("forkantHoyde"), a.get("vindskiHoyde"), a.get("forkantTykkelse"), a.get("vindskiTykkelse"))),
    "fjernKantbord": lambda a: med_geometri(M.fjern_kantbord(a["id"])),
    "kjokkenrad": lambda a: med_geometri(M.kjokkenrad(a["p1"], a["p2"], a["etasje"], a.get("oppvask", True), a.get("komfyr", True), a.get("overskap", True), a.get("param"))),
    "garderoberad": lambda a: med_geometri(M.garderoberad(a["p1"], a["p2"], a["etasje"], bool(a.get("skyvedorer")), a.get("param"))),
    "innredning": lambda a: med_geometri(M.innredning(a["art"], a["punkt"], a["etasje"], a.get("vinkel", 0), a.get("param"))),
    "endreInnredning": lambda a: med_geometri(M.endre_innredning(a["id"], a.get("param") or {})),
    "innredningsvalg": lambda a: M.innredningsvalg(),
    "carport": lambda a: med_geometri(M.carport(a["p1"], a["p2"], a["etasje"], a.get("hoyde", 2.4), a.get("tak", "pult"), a.get("vinkel", 3.0))),
    "visningsrekkefolge": lambda a: _med_annotasjoner(a["ids"], med_geometri(M.visningsrekkefolge(a["ids"], a.get("hvor", "overst")))),
    "tekststiler": lambda a: M.tekststiler(),
    "settTekststiler": lambda a: {**M.sett_tekststiler(a["liste"]), "status": M.status()},
    "settTekststil": lambda a: _med_annotasjoner(a["ids"], med_geometri(M.sett_tekststil(a["ids"], a["stil"]))),
    "linjetyper": lambda a: M.linjetyper(),
    "settLinjetyper": lambda a: {**M.sett_linjetyper(a["egne"]), "status": M.status()},
    "settLinjetype": lambda a: _med_annotasjoner(a["ids"], med_geometri(M.sett_linjetype(a["ids"], a.get("linjetype"), a.get("tykkelse")))),
    "attributterIFil": lambda a: M.attributter_i_fil(a["sti"]),
    "hentAttributter": lambda a: M.hent_attributter(a["sti"], a.get("kategorier"), bool(a.get("erstatt"))),
    "kameraer": lambda a: M.kameraer(),
    "settKameraer": lambda a: M.sett_kameraer(a.get("kameraer"), a.get("bane")),
    "designalternativer": lambda a: M.designalternativer(),
    "settDesignalternativer": lambda a: med_geometri(M.sett_designalternativer(a["sett"])),
    "velgDesignalternativ": lambda a: med_geometri(M.velg_designalternativ(a["sett"], a["alternativ"])),
    "leggIDesignalternativ": lambda a: med_geometri(M.legg_i_designalternativ(a["ids"], a.get("sett"), a.get("alternativ"), bool(a.get("kopi")))),
    "fargerFor": lambda a: M.farger_for(a["id"]),
    "settFarge": lambda a: med_geometri(M.sett_farge(a["ids"], a.get("materiale"), a.get("farge"))),
    "tegningsnivaa": lambda a: {"nivaa": M.tegningsnivaa()},
    "settTegningsnivaa": lambda a: M.sett_tegningsnivaa(a["nivaa"]),
    "fylltyper": lambda a: M.fylltyper(),
    "settFylltyper": lambda a: {**M.sett_fylltyper(a.get("egne")), "status": M.status()},
    "paneltyper": lambda a: {"typer": M.paneltyper()},
    "modellvisning": lambda a: M.modellvisning(),
    "visningsmaler": lambda a: M.visningsmaler(),
    "lagreVisningsmal": lambda a: M.lagre_visningsmal(a["mal"]),
    "malFraVisning": lambda a: M.mal_fra_visning(a["visning"], a["navn"]),
    "brukVisningsmal": lambda a: M.bruk_visningsmal(a.get("navn"), a.get("visninger") or []),
    "slettVisningsmal": lambda a: M.slett_visningsmal(a["navn"]),
    "analytiskModell": lambda a: {**M.analytisk_modell(a.get("toleranse", 0.05)), "geometri3": M.analytisk_geometri()},
    "analytiskGeometri": lambda a: M.analytisk_geometri(),
    "fjernAnalytiskModell": lambda a: M.fjern_analytisk_modell(),
    "punktskyer": lambda a: {"punktskyer": M.punktskyer()},
    "lesPunktsky": lambda a: M.les_punktsky(a["sti"], a.get("enhet", 1.0)),
    "leggTilPunktsky": lambda a: M.legg_til_punktsky(a["sti"], a.get("enhet", 1.0)),
    "fjernPunktsky": lambda a: M.fjern_punktsky(a["sti"]),
    "oversendelser": lambda a: {**M.oversendelser(), **M.ark_status()},
    "nyOversendelse": lambda a: M.ny_oversendelse(a.get("mottaker"), a.get("firma", ""), a.get("formal", "Til orientering"), a.get("ark") or [], a.get("format", "PDF"), a.get("merknad", ""), a.get("dato")),
    "slettOversendelse": lambda a: M.slett_oversendelse(a["id"]),
    "oversendelseCsv": lambda a: M.oversendelse_csv(a["id"]),
    "oversendelseHtml": lambda a: M.oversendelse_html(a["id"]),
    "oversendelseSvg": lambda a: M.oversendelse_svg(a["id"]),
    "settModellvisning": lambda a: {**M.sett_modellvisning(a.get("skjul") or []), "status": M.status()},
    "lElementer": lambda a: med_geometri(M.l_elementer(a["id"], a.get("hoyde", 0.4), a.get("tykkelse", 0.1), a.get("fot", 0.5))),
    "fjernLElementer": lambda a: med_geometri(M.fjern_l_elementer(a["id"])),
    "hjelpelinjer": lambda a: {"hjelpelinjer": M.hjelpelinjer()},
    "settHjelpelinjer": lambda a: M.sett_hjelpelinjer(a["etasje"], a.get("linjer") or []),
    "gulvtyper": lambda a: {"typer": M.gulvtyper()},
    "gulvPaaDekke": lambda a: med_geometri(M.gulv_paa_dekke(a["ids"], a.get("gulv", "Parkett eik 14"), a.get("mellomVegger", True))),
    "mellomBjelker": lambda a: med_geometri(M.mellom_bjelker(a["ids"], a.get("art", "plate"), a.get("plassering", "topp"), a.get("tykkelse", 0.022), a.get("cc", 0.6), a.get("materiale"))),
    "snofangere": lambda a: med_geometri(M.snofangere(a["id"], a.get("avstand", 0.6), a.get("rader", 1), a.get("cc", 0.9), a.get("kanter"))),
    "stigetrinn": lambda a: med_geometri(M.stigetrinn(a["id"], a.get("pipe"), a.get("cc", 0.4), a.get("plattform", True))),
    "kassebord": lambda a: med_geometri(M.kassebord(a["id"], a.get("tykkelse", 0.019), a.get("gavler", True))),
    "stenderverk": lambda a: med_geometri(M.stenderverk(a["ids"], a.get("cc"))),
    "fjernStenderverk": lambda a: med_geometri(M.fjern_stenderverk(a["ids"])),
    "kappliste": lambda a: M.kappliste(),
    "elementtegning": lambda a: M.elementtegning(a["id"]),
    "elementtegningerVegg": lambda a: M.elementtegninger_vegg(a["id"]),
    "settElementnummer": lambda a: M.sett_elementnummer(a["id"], a.get("nr")),
    "elementtegninger": lambda a: M.elementtegninger(),
    "rammeplan": lambda a: M.rammeplan(a["id"]),
    "kapplisteCsv": lambda a: {"csv": M.kappliste_csv()},
    "kapplisteExcel": lambda a: {"sti": M.kappliste_excel(a["sti"])},
    "lekter": lambda a: med_geometri(M.lekter(a["id"], a.get("cc"))),
    "fjernLekter": lambda a: med_geometri(M.fjern_lekter(a["id"])),
    "rammeverk": lambda a: M.rammeverk_innstillinger(),
    "montasjeplan": lambda a: M.montasjeplan(),
    "settPris": lambda a: M.sett_pris(a["dimensjon"], a.get("pris")),
    "opplettsverk": lambda a: med_geometri(M.opplettsverk(a["id"])),
    "fjernOpplettsverk": lambda a: med_geometri(M.fjern_opplettsverk(a["id"])),
    "opplettsverkData": lambda a: M.opplettsverk_data(a["id"]),
    "byggRammeverkPaaNytt": lambda a: med_geometri(M.bygg_rammeverk_paa_nytt()),
    "settRammeverk": lambda a: med_geometri(M.sett_rammeverk(a.get("auto"), a.get("vis2d"), a.get("maksElement"))),
    "bjelkelag": lambda a: med_geometri(M.bjelkelag(a["id"], a.get("cc"), a.get("roter"))),
    "fjernBjelkelag": lambda a: med_geometri(M.fjern_bjelkelag(a["id"])),
    "takstoler": lambda a: med_geometri(M.takstoler(a["id"], a.get("cc"))),
    "fjernTakstoler": lambda a: med_geometri(M.fjern_takstoler(a["id"])),
    "sperrer": lambda a: med_geometri(M.sperrer(a["id"], a.get("cc"), a.get("hanebjelker"))),
    "fjernSperrer": lambda a: med_geometri(M.fjern_sperrer(a["id"])),
    "torvlist": lambda a: med_geometri(M.torvlist(a["id"], a.get("hoyde"), a.get("cc", 0.6))),
    "fjernTakutstyr": lambda a: med_geometri(M.fjern_takutstyr(a["id"], a["art"])),
    "settLys": lambda a: med_geometri(M.sett_lys(a["ids"], a.get("lumen"), a.get("kelvin"), a.get("paa"), a.get("spredning"))),
    "settPaneltype": lambda a: med_geometri(M.sett_paneltype(a["ids"], a.get("type") or "")),
    "takrenner": lambda a: med_geometri(M.takrenner(a["id"], a.get("diameter", 0.125), a.get("nedlop", 0.075), a.get("bunn"))),
    "fjernTakrenner": lambda a: med_geometri(M.fjern_takrenner(a["id"])),
    "settEgenEgenskap": lambda a: {**M.sett_egen_egenskap(a["ids"], a["gruppe"], a["navn"], a.get("verdi"))[0], "status": M.status()},
    "skraaVegg": lambda a: med_geometri(M.skraa_vegg(a["p1"], a["p2"], a["etasje"], a.get("tykkelse", 0.2), a.get("hoyde"), a.get("vinkel", 10.0), a.get("vinkel2"), a.get("materiale", "Betong"))),
    "endreSkraaVegg": lambda a: med_geometri(M.endre_skraavegg(a["id"], a.get("tykkelse"), a.get("hoyde"), a.get("vinkel"), a.get("vinkel2"), a.get("materiale"))),
    "spiraltrapp": lambda a: med_geometri(M.spiraltrapp(a["senter"], a["etasje"], a.get("radius", 1.0), a.get("hoyde"), a.get("maksOpptrinn", 0.19), a.get("start", 0.0), a.get("dreiing"), a.get("motKlokka", True), a.get("soyle", 0.1), a.get("materiale", "stål"))),
    "endreGlassfasade": lambda a: med_geometri(M.endre_glassfasade(a["id"], rute=a.get("rute"), hoyde=a.get("hoyde"), losholter=a.get("losholter"), profil=a.get("profil"), dybde=a.get("dybde"), panel=a.get("panel"))),
    "regelkontroll": lambda a: M.regelkontroll(),
    "settRegelsett": lambda a: {**M.sett_regelsett(a["valg"]), "status": M.status()},
    "sproyte": lambda a: med_geometri(M.sproyte(a["kilde"], a.get("ids") or [])),
    "forlengLinje": lambda a: {**M.forleng_linje(a["id"], a["punkt"], a["mal"], a.get("malPunkt"))[0], "annotasjoner": M.annotasjoner(a["etasje"]), "status": M.status()},
    "eksploder": lambda a: {**med_geometri(M.eksploder(a["ids"], a["etasje"], a.get("behold", False))), "annotasjoner": M.annotasjoner(a["etasje"])},
    "buedeKanter": lambda a: M.buede_kanter(a["id"]),
    "endreKantradius": lambda a: med_geometri(M.endre_kantradius(a["id"], a["nr"], a["radius"])),
    "skaler": lambda a: med_geometri(M.skaler(a["ids"], a["faktor"], a.get("senter"))),
    "skyggeinnstillinger": lambda a: M.skyggeinnstillinger(),
    "settSkyggeinnstillinger": lambda a: M.sett_skyggeinnstillinger(a["dato"], a.get("tider") or [], a.get("aktiv", True)),
    "fallMotSluk": lambda a: med_geometri(M.fall_mot_sluk(a.get("punkt"), a["sluk"], a["etasje"], a.get("dusj"), a.get("fallDusj", 1 / 50), a.get("fallRom", 1 / 100), a.get("tykkelseSluk", 0.01))),
    "endreFall": lambda a: med_geometri(M.endre_fall(a["id"], a.get("fallDusj"), a.get("fallRom"), a.get("tykkelseSluk"))),
    "kompleksProfiler": lambda a: M.komplekse_profiler(a.get("bruk")),
    "lagreKompleksProfil": lambda a: med_geometri(M.lagre_kompleks_profil(a["profil"], a.get("gammelt"))),
    "slettKompleksProfil": lambda a: M.slett_kompleks_profil(a["navn"])[0],
    "kompleksElement": lambda a: med_geometri(M.kompleks_element(a["art"], a["p1"], a.get("p2") or a["p1"], a["etasje"], a["profil"], a.get("hoyde"), a.get("overkant"))),
    "byttKompleksProfil": lambda a: med_geometri(M.bytt_kompleks_profil(a["id"], a["profil"], a.get("hoyde"))),
    "innvendigOppriss": lambda a: med_geometri(M.innvendig_oppriss(a["punkt"], a["etasje"], a.get("navn"))),
    "veggende": lambda a: med_geometri(M.sett_veggende(a.get("ids") or [], a.get("ende", "slutt"), a.get("form", "rund"), a.get("vinkel", 45))),
    "skall": lambda a: med_geometri(M.skall(a.get("art", "tonne"), a.get("punkter") or [], a["etasje"], a.get("pil", 1.5), a.get("tykkelse", 0.25), a.get("fot"), a.get("materiale", "betong"))),
    "endreSkall": lambda a: med_geometri(M.endre_skall(a["id"], a.get("pil"), a.get("tykkelse"), a.get("fot"), a.get("materiale"))),
    "snittFormer": lambda a: med_geometri(M.snitt_former(a.get("ids"), a.get("behold", False))),
    "slaaSammen": lambda a: med_geometri(M.slaa_sammen(a.get("ids"), a.get("behold", False))),
    "trekkFra": lambda a: med_geometri(M.trekk_fra(a.get("mal"), a.get("operatorer"), a.get("operator", "skjul"))),
    "fjernOperasjoner": lambda a: med_geometri(M.fjern_operasjoner(a.get("ids"))),
    "tryllestav": lambda a: M.tryllestav(a["punkt"], a["etasje"]),
    "finnRom": lambda a: {"punkter": M.finn_rom(a["punkt"], a["etasje"])},
    "rom": lambda a: med_geometri(M.rom(a["punkter"], a["etasje"], a.get("navn", "Rom"), a.get("nummer"), a.get("hoyde"))),
    "endreRom": lambda a: med_geometri(M.endre_rom(a["id"], a.get("navn"), a.get("nummer"))),
    "objekt": lambda a: med_geometri(M.objekt(a["navn"], a["punkt"], a["etasje"], a.get("vinkel", 0))),
    "tilpassTilTak": lambda a: med_geometri(M.tilpass_til_tak(a["vegger"], a["tak"])),
    "tegninger": lambda a: {"tegninger": M.tegninger()},
    "tegnSvg": lambda a: h_tegn_svg(a),
    "eksporter": lambda a: h_eksporter(a),
    "annotasjon": lambda a: {**M.lagre_annotasjon(a["etasje"], a["art"], a["punkter"], a.get("tekst"), a.get("hoyde"), a.get("ekstra")), "annotasjoner": M.annotasjoner(a["etasje"]), "status": M.status()},
    "annotasjoner": lambda a: {"annotasjoner": M.annotasjoner(a["etasje"])},
    "endreAnnotasjon": lambda a: {**M.endre_annotasjon(a["id"], a.get("tekst"), a.get("punkter")), "annotasjoner": M.annotasjoner(a["etasje"]) if a.get("etasje") else None, "status": M.status()},
    "slettAnnotasjon": lambda a: (M.slett([a["id"]]), {"annotasjoner": M.annotasjoner(a["etasje"]), "status": M.status()})[1],
    "markorer": lambda a: M.markorinnstillinger(),
    "settMarkorer": lambda a: {**M.sett_markorer(a.get("snitt"), a.get("detalj"), a.get("hoydemaal"), a.get("farger")), "status": M.status()},
    "nyttSnitt": lambda a: {**M.lagre_snitt(a["navn"], a["p1"], a["p2"], a.get("dybde", 50.0), a.get("art", "snitt")), "tegninger": M.tegninger(), "status": M.status()},
    "underlag": lambda a: M.underlag(a["sti"]),
    "kanDwg": lambda a: {"dwg": M.dxf2dwg_sti() is not None},
    "bibliotek": lambda a: {"objekter": list(BIBLIOTEK.keys()), "kategorier": {k: [{"navn": n, "deler": v[2], "farge": v[3]} for n, v in o.items()] for k, o in __import__("bibliotek").KATEGORIER.items()}},
    "roter": lambda a: med_geometri(M.roter(a["ids"], a["vinkel"], a["senter"])),
    "kopier": lambda a: med_geometri(M.kopier(a["ids"], a["dx"], a["dy"])),
    "endreBueradius": lambda a: med_geometri(M.endre_bueradius(a.get("id"), a.get("radius", 0))),
    "endreUtsparing": lambda a: med_geometri(M.endre_utsparing(a.get("id"), a.get("bredde"), a.get("hoyde"), a.get("underkant"), a.get("form"), a.get("dybde", "uendret"), a.get("side"))),
    "utsparing": lambda a: med_geometri(M.utsparing(a.get("vegg"), a.get("avstand", 0), a.get("bredde", 0.2), a.get("hoyde", 0.2), a.get("underkant", 0), a.get("form", "rektangel"), a.get("dybde"), a.get("side", "ute"), a.get("navn"))),
    "endreTakopplett": lambda a: med_geometri(M.endre_takopplett(a.get("id"), **{k: a.get(k2) for k, k2 in (("bredde", "bredde"), ("fronthoyde", "fronthoyde"), ("taktype", "taktype"), ("vinkel", "vinkel"), ("utstikk", "utstikk"), ("vindu", "vindu"), ("vindu_bredde", "vinduBredde"), ("vindu_hoyde", "vinduHoyde"), ("brystning", "brystning")) if k2 in a})),
    "takopplett": lambda a: med_geometri(M.takopplett(a.get("punkt") or [0, 0], a.get("tak"), a.get("bredde", 2.4), a.get("fronthoyde", 1.6), a.get("taktype", "saltak"), a.get("vinkel"), a.get("veggtykkelse", 0.15), a.get("utstikk", 0.3), a.get("taktykkelse"), a.get("vindu", True), a.get("vinduBredde"), a.get("vinduHoyde"), a.get("brystning", 0.2))),
    "multipliser": lambda a: med_geometri(M.multipliser(a.get("ids") or [], a.get("art", "rekke"), a.get("antall", 3), a.get("dx"), a.get("dy"), a.get("vinkel"), a.get("senter"), a.get("fordel", False))),
    # steg 4: skjema, mengder, elektro
    "mengder": lambda a: M.mengder(),
    "dorvindu": lambda a: M.dorvindu(),
    "romliste": lambda a: M.romliste(),
    "settFelt": lambda a: {**M.sett_felt(a["id"], a["felt"], a.get("verdi")), "status": M.status()},
    "skrivMengder": lambda a: {**M.skriv_mengder(a.get("ns", False)), **M.skriv_materialmengder(), "status": M.status()},
    "excel": lambda a: {"sti": M.excel(a["sti"], a["ark"])},
    "planXml": lambda a: M.plan_xml(a["sti"], a.get("rekkefolge", "etasjevis"), a.get("start")),
    "elpunkt": lambda a: med_geometri(M.elpunkt(a["symbol"], a["punkt"], a["etasje"], a.get("hoyde"), a.get("vinkel", 0))),
    "kabel": lambda a: med_geometri(M.kabel(a["punkter"], a["etasje"], a.get("art", "kabel"), a.get("hoyde", 2.3), a.get("kurs"), a.get("tillegg", 0))),
    "elektro": lambda a: M.elektroliste(),
    "lagKurs": lambda a: {**M.lag_kurs(a["navn"], a.get("tavle"), a.get("sikring"), a.get("kabeltype", ""), a.get("beskrivelse", "")), "elektro": M.elektroliste(), "status": M.status()},
    "endreKurs": lambda a: {**M.endre_kurs(a["id"], a.get("navn"), a.get("tavle"), a.get("sikring"), a.get("kabeltype"), a.get("beskrivelse")), "elektro": M.elektroliste(), "status": M.status()},
    "tilKurs": lambda a: {**M.tilordne_kurs(a["ids"], a.get("kurs")), "elektro": M.elektroliste(), "status": M.status()},
    "slettKurs": lambda a: {**M.slett_kurs(a["id"]), "elektro": M.elektroliste(), "status": M.status()},
    # steg 5: kontroll
    "referanser": lambda a: {"referanser": M.referanser()},
    "leggTilReferanse": lambda a: {**M.legg_til_referanse(a["sti"], send), "referanser": M.referanser()},
    "fjernReferanse": lambda a: {**M.fjern_referanse(a["id"]), "referanser": M.referanser()},
    "kollisjoner": lambda a: M.kollisjoner(a.get("a", "bygg"), a.get("b", "alle"), a.get("toleranse", 0.01), a.get("modus", "kryss"), a.get("avstand", 0.05)),
    "bcfUt": lambda a: M.bcf_ut(a["sti"], a["saker"], a.get("prosjekt", "")),
    "bcfInn": lambda a: M.bcf_inn(a["sti"]),
    "ids": lambda a: M.ids_kontroll(a["sti"]),
    "idsHtml": lambda a: M.ids_html(a["sti"], a["html"]),
    "sammenlign": lambda a: M.sammenlign(a["sti"]),
    # steg 6: VVS, energi, samarbeid
    "kanal": lambda a: med_geometri(M.kanal(a["punkter"], a["etasje"], a.get("system", "Tilluft"), a.get("form", "rund"), a.get("d", 0.16), a.get("b", 0.3), a.get("h", 0.2), a.get("hoyde", 2.6), a.get("art", "kanal"))),
    "ventil": lambda a: med_geometri(M.ventil(a["punkt"], a["etasje"], a.get("system", "Tilluft"), a.get("luftmengde", 50), a.get("d", 0.125), a.get("hoyde"))),
    "aggregat": lambda a: med_geometri(M.aggregat(a["punkt"], a["etasje"], a.get("b", 1.2), a.get("d", 0.6), a.get("h", 1.1), a.get("luftmengde"))),
    "vvs": lambda a: M.vvsliste(),
    "energi": lambda a: M.energigrunnlag(),
    "gbxml": lambda a: M.gbxml(a["sti"]),
    "samKoble": lambda a: {**M.samarbeid_koble(a["mappe"], a.get("bruker")), "status": M.status()},
    "samFrakoble": lambda a: M.samarbeid_frakoble(),
    "samStatus": lambda a: M.samarbeid_status(),
    "samSend": lambda a: {**M.samarbeid_send(a.get("melding", "")), "status": M.status()},
    "samHent": lambda a: {**M.samarbeid_hent(), "status": M.status()},
    "samFrigi": lambda a: {**M.samarbeid_frigi(a.get("ids")), **M.samarbeid_status()},
    "samReserver": lambda a: {**M.samarbeid_reserver(a["ids"]), **M.samarbeid_status()},
    "samBeOm": lambda a: {**M.samarbeid_be_om(a["ids"], a.get("melding", "")), **M.samarbeid_status()},
    "samSvar": lambda a: {**M.samarbeid_svar(a["id"], a.get("gi", True), a.get("melding", "")), **M.samarbeid_status()},
    "samMelding": lambda a: {**M.samarbeid_melding(a.get("tekst")), **M.samarbeid_status()},
    "revisjoner": lambda a: {"revisjoner": M.revisjoner(), "skyer": M.revisjonsskyer()},
    "settRevisjoner": lambda a: {**M.sett_revisjoner(a["liste"]), "status": M.status()},
    "akse": lambda a: {**M.lagre_akse(a["p1"], a["p2"], a["tekst"]), "annotasjoner": M.annotasjoner(a["etasje"]), "status": M.status()},
    "aksesystem": lambda a: {**M.aksesystem(a.get("origo") or [0, 0], a.get("x"), a.get("y"), a.get("startTall", "1"), a.get("startBokstav", "A"), a.get("utstikk", 1.5), a.get("vinkel", 0.0), a.get("erstatt", False)), "annotasjoner": M.annotasjoner(a["etasje"]) if a.get("etasje") else None, "status": M.status()},
    "nesteAkse": lambda a: {"tekst": M.neste_akse(a.get("retning", "tall"))},
    "speil": lambda a: med_geometri(M.speil(a["ids"], a["p1"], a["p2"], a.get("kopi", False))),
    "flerkopi": lambda a: med_geometri(M.flerkopi(a["ids"], a["dx"], a["dy"], a.get("antall", 1))),
    "veggTilVegg": lambda a: med_geometri(M.vegg_til_vegg(a["id"], a["mal"])),
    "glassfasade": lambda a: med_geometri(M.lag_med_type(lambda: M.glassfasade(a["p1"], a["p2"], a["etasje"], a.get("hoyde"), a.get("rute", 1.2), a.get("losholt"), a.get("profil", 0.06), a.get("dybde", 0.15)), "glassfasade", a.get("typeNavn"))),
    "etikettTekst": lambda a: dict(zip(("id", "tekst", "sjikt"), M.etikett_tekst(a["punkt"], a["etasje"], a.get("innhold", "oppbygging")))),
    "overflater": lambda a: M.overflateliste(),
    "hull": lambda a: med_geometri(M.hull(a["punkter"], a["etasje"])),
    "toppkobling": lambda a: {**M.sett_toppkobling(a["ids"], a.get("kobling", True)), "status": M.status()},
    "nummerer": lambda a: {**M.nummerer(a.get("art", "dor"), a.get("prefiks"), a.get("perEtasje", True), a.get("start", 1), a.get("bareUten", False)), "status": M.status()},
    "settStatus": lambda a: {**M.sett_status(a["ids"], a["status"]), "status": M.status()},
    "arealer": lambda a: M.arealer(),
    "sjekkSoner": lambda a: M.sjekk_soner(),
    "prosjektinfo": lambda a: M.prosjektinfo(),
    "layouter": lambda a: M.layouter(),
    "settLayouter": lambda a: M.sett_layouter(a["liste"]),
    "nyLayout": lambda a: M.ny_layout(a["navn"], a.get("ark", "A3"), a.get("tegninger"), a.get("master")),
    "masterark": lambda a: M.masterark(),
    "settMasterark": lambda a: M.sett_masterark(a["liste"]),
    "settLayoutMaster": lambda a: M.sett_layout_master(a["layouter"], a.get("master")),
    "leggPaaLayout": lambda a: M.legg_paa_layout(a["layout"], a["tegning"], a.get("skala", 100)),
    "svgLayout": lambda a: M.svg_layout(a["layout"], a.get("felt")),
    "materialer": lambda a: {"materialer": M.materialer()},
    "profilsystemer": lambda a: M.profilsystemer(),
    "himlingssystemer": lambda a: M.himlingssystemer(),
    "romkategorier": lambda a: M.romkategorier(),
    "veileder": lambda a: M.veileder(),
    "situasjonselement": lambda a: {**M.situasjonselement(a["art"], a["punkter"], a.get("navn"), a.get("hoyde")), "status": M.status()},
    "situasjon": lambda a: M.situasjon(),
    "grenseavstander": lambda a: M.grenseavstander(),
    "lagliste": lambda a: M.lagliste(),
    "bruksenheter": lambda a: M.bruksenheter(),
    "pennsett": lambda a: M.pennsett(),
    "lagreSnittdetalj": lambda a: {**M.lagre_snittdetalj(a["kilde"], a["boks"], a.get("nummer", "D1"), a.get("navn", ""), a.get("skala", 10)), "status": M.status()},
    "slettSnittdetalj": lambda a: {**M.slett_snittdetalj(a["id"]), "status": M.status()},
    "leggBildePaaLayout": lambda a: M.legg_bilde_paa_layout(a["layout"], a.get("data"), a.get("bredde", 80), a.get("hoyde"), a.get("tekst", "")),
    "trekkInnDekke": lambda a: med_geometri(M.trekk_inn_dekke(a["id"], a.get("til", "innside"))),
    "trappehull": lambda a: med_geometri(M.trappehull(a.get("id"))),
    "visninger": lambda a: M.visninger(),
    "lagreVisning": lambda a: M.lagre_visning(a.get("visning") or {}),
    "slettVisning": lambda a: M.slett_visning(a.get("navn", "")),
    "endreTrapp": lambda a: med_geometri(M.endre_trapp(a["id"], a.get("bredde"), a.get("hoyde"), a.get("maksOpptrinn"), a.get("punkter"), a.get("vendetrinn"))),
    "endreRekkverk": lambda a: med_geometri(M.endre_rekkverk(a["id"], a.get("hoyde"), a.get("punkter"))),
    "takvindu": lambda a: med_geometri(M.takvindu(a.get("tak"), a["punkt"], a.get("bredde", 0.78), a.get("lengde", 1.18), a.get("type"))),
    "endreTak": lambda a: med_geometri(M.endre_tak(a["id"], **{k: a.get(k) for k in ("taktype", "vinkel", "tykkelse", "utstikk", "fot", "punkter", "gavler", "vinkler")})),
    "typerFor": lambda a: M.typer_for(a["id"]),
    "byttType": lambda a: med_geometri(M.bytt_type(a["ids"], a["type"])),
    "endreAapning": lambda a: med_geometri(M.endre_aapning(a["id"], a.get("bredde"), a.get("hoyde"), a.get("brystning"), a.get("slag"), a.get("avstand"), a.get("sprosser"), a.get("foring"), a.get("terskel"), None, a.get("apen"), a.get("omramming"))),
    "las": lambda a: {**M.las(a["ids"], a.get("last", True))[0], "status": M.status()},
    "juster": lambda a: med_geometri(M.juster(a["ids"], a["kant"])),
    "fordel": lambda a: med_geometri(M.fordel(a["ids"], a.get("akse", "x"))),
    "finn": lambda a: M.finn(a.get("klasse", ""), a.get("typenavn", ""), a.get("lag", ""), a.get("materiale", ""), a.get("egenskap", ""), a.get("verdi", ""), a.get("etasje")),
    "trimLinje": lambda a: (lambda r: {**r[0], "geometri": M.geometri(sorted(r[1])), "annotasjoner": M.annotasjoner(a["etasje"]) if a.get("etasje") else None, "status": M.status()})(M.trim_linje(a.get("id"), a["punkt"])),
    "buetBjelke": lambda a: med_geometri(M.buet_profilbjelke(a["p1"], a["p2"], a["p3"], a["etasje"], a.get("system", "Limtre GL30c"), a.get("dim", "115×360"),
                                                          a.get("overkant"), a.get("posisjon", "overkant"), a.get("baerende", True), a.get("utvendig", False), a.get("segmenter", 0))),
    "byttGjennomgaende": lambda a: med_geometri(M.bytt_gjennomgaende(a.get("id"), a.get("punkt"))),
    "automaalUtvendig": lambda a: {**M.automaal_utvendig(a["etasje"], a.get("sider"), a.get("kjeder"), a.get("avstand", 1.0), a.get("mellomrom", 0.6), a.get("erstatt", True)), "annotasjoner": M.annotasjoner(a["etasje"]), "status": M.status()},
    "automaalInnvendig": lambda a: {**M.automaal_innvendig(a["etasje"], a["p1"], a["p2"]), "annotasjoner": M.annotasjoner(a["etasje"]), "status": M.status()},
    "maalstil": lambda a: {"maalstil": M.maalstil_standard()},
    "maalstilerSkala": lambda a: {"perSkala": M.maalstiler_skala()},
    "settMaalstilSkala": lambda a: {**M.sett_maalstil_skala(a["skala"], a.get("stil")), "status": M.status()},
    "settMaalstil": lambda a: {**M.sett_maalstil_standard(a.get("stil")), "status": M.status()},
    "endreMaal": lambda a: {**M.endre_maal(a.get("id"), a.get("stil"), a.get("plass"), a.get("tekstplass")), "annotasjoner": M.annotasjoner(a["etasje"]) if a.get("etasje") else None, "status": M.status()},
    "nokkelnotater": lambda a: {"nokkelnotater": M.nokkelnotater()},
    "settNokkelnotater": lambda a: {**M.sett_nokkelnotater(a.get("liste")), "status": M.status()},
    "bjelkehull": lambda a: med_geometri(M.bjelkehull(a.get("id"), a.get("avstand", 0), a.get("form", "rund"), a.get("diameter", 0.1), a.get("bredde"), a.get("hoyde"), a.get("senter"))),
    "hjornevindu": lambda a: med_geometri(M.hjornevindu(a["id1"], a["id2"], a["bredde1"], a["bredde2"], a["hoyde"], a.get("brystning", 0.9), a.get("plassering", "senter"))),
    "avrundVegghjorne": lambda a: med_geometri(M.avrund_vegghjorne(a["id1"], a["id2"], a["radius"])),
    "avrundHjorner": lambda a: med_geometri(M.avrund_hjorner(a["id"], a["radius"], a.get("fas", False), a.get("hjorner"))),
    "endreOmriss": lambda a: med_geometri(M.endre_omriss(a["id"], a["punkter"])),
    "forskyvOmriss": lambda a: med_geometri(M.forskyv_omriss(a.get("id"), a.get("avstand", 0))),
    "bueKant": lambda a: med_geometri(M.bue_kant(a["id"], a["indeks"], a["punkt"])),
    "forskyvKant": lambda a: med_geometri(M.forskyv_kant(a["id"], a["indeks"], a["avstand"])),
    "sonegrense": lambda a: med_geometri(M.sonegrense(a.get("punkter") or [], a["etasje"])),
    "settPennsett": lambda a: {**M.sett_pennsett(a["navn"]), "status": M.status()},
    "settOverstyringer": lambda a: {**M.sett_overstyringer(a.get("regler") or [], a.get("farger")), "status": M.status()},
    "bruksenhet": lambda a: {**M.bruksenhet(a.get("rom") or [], a.get("navn", ""), a.get("nummer"), a.get("art", "bolig"), a.get("id")), "status": M.status()},
    "slettBruksenhet": lambda a: {**M.slett_bruksenhet(a["id"]), "status": M.status()},
    "settLaginnstilling": lambda a: {**M.sett_laginnstilling(a["navn"], a.get("synlig"), a.get("last"), a.get("nyttNavn")), "status": M.status()},
    "flyttTilLag": lambda a: med_geometri(M.flytt_til_lag(a["ids"], a["navn"])),
    "lagreLagkombinasjon": lambda a: M.lagre_lagkombinasjon(a["navn"], a.get("lag")),
    "tittelfeltmaler": lambda a: M.tittelfeltmaler(),
    "settTittelfeltmaler": lambda a: {**M.sett_tittelfeltmaler(a["egne"], a["aktiv"]), "status": M.status()},
    "tittelfeltForhandsvis": lambda a: {"svg": (lambda r: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-2} {-2} {r[1] + 4} {r[2] + 4}" font-family="Inter, DejaVu Sans, sans-serif">' + r[0] + "</svg>")(
        M.svg_tittelfelt(a["mal"], {**M.tittelverdier({"navn": "Plan 1. etasje"}, 100, "A3", a.get("felt") or {}), "nummer": "A-101", "rev": "A"}, sum(float(x) for x in a["mal"]["kolonner"]), sum(float(r.get("hoyde", 10)) for r in a["mal"]["rader"])))},
    "beregnUverdier": lambda a: {**M.beregn_uverdier(), "status": M.status()},
    "romAutomatisk": lambda a: {**M.rom_automatisk(a["etasje"]), "geometri": M.geometri([r.GlobalId for r in M.alle("IfcSpace")]), "status": M.status()},
    "sone": lambda a: med_geometri(M.sone(a["punkter"], a["etasje"], a.get("navn", "Rom"), a.get("nummer"), a.get("kategori", "OPP"), a.get("hoyde"), a.get("topp", True), a.get("stempel"), a.get("gulv"), a.get("vegg"), a.get("himling"))),
    "endreSone": lambda a: med_geometri(M.endre_sone(a["id"], a["felt"])),
    "finnRomRef": lambda a: {"punkter": M.finn_rom_ref(a["punkt"], a["etasje"])},
    "arealerNs3940": lambda a: M.arealer_ns3940(),
    "profilbjelke": lambda a: med_geometri(M.profilbjelke(a["p1"], a["p2"], a["etasje"], a.get("system", "Limtre GL30c"), a.get("dim", "115×360"), a.get("overkant"), a.get("sluttkant"), a.get("posisjon", "overkant"), a.get("forskyvning", 0.0), a.get("baerende", True), a.get("utvendig", False))),
    "profilsoyle": lambda a: med_geometri(M.profilsoyle(a["punkt"], a["etasje"], a.get("system", "Betong rektangulær"), a.get("dim", "300×300"), a.get("hoyde"), a.get("vinkel", 0.0), a.get("baerende", True), a.get("utvendig", False))),
    "settMaterialegenskaper": lambda a: med_geometri(M.sett_materialegenskaper(a["navn"], a["felt"])),
    "materialliste": lambda a: M.materialliste(),
    "skrivMaterialmengder": lambda a: {**M.skriv_materialmengder(), "status": M.status()},
    "buetVegg": lambda a: med_geometri(M.buet_vegg(a["p1"], a["p2"], a["p3"], a["etasje"], a.get("type"), a.get("hoyde"), a.get("ref", "ute"))),
    "rampe": lambda a: med_geometri(M.rampe(a["p1"], a["p2"], a["etasje"], a.get("bredde", 1.2), a.get("hoyde"), handloper=bool(a.get("handloper", False)))),
    "himling": lambda a: med_geometri(M.himling(a["punkter"], a["etasje"], a.get("hoyde", 2.4), a.get("materiale", "Gips på stålprofiler (nedforet)"), a.get("nedheng"))),
    "terreng": lambda a: med_geometri(M.terreng(a["omriss"], a.get("punkter"))),
    "terrengpunkt": lambda a: med_geometri(M.terrengpunkt(a["x"], a["y"], a["z"])),
    "terrengdata": lambda a: M.terrengdata(),
    "endreTerrengflate": lambda a: med_geometri(M.endre_terrengflate(a["id"], a.get("art"), a.get("planert"), a.get("hoyde"))),
    "endreVegetasjon": lambda a: med_geometri(M.endre_vegetasjon(a["id"], a.get("art"), a.get("hoyde"), a.get("krone"))),
    "settTerrengpunkter": lambda a: med_geometri(M.sett_terrengpunkter(a.get("punkter") or [], a.get("tykkelse"))),
    "importerVis": lambda a: M.importer_forhandsvis(a["sti"]),
    "importer": lambda a: med_geometri(M.importer(a["sti"], a["punkt"], a["etasje"], a.get("valgte"), a.get("navn"), a.get("enhet", 1.0), a.get("opp", "z"), a.get("vinkel", 0.0), a.get("hoyde"))),
    "enhetssystem": lambda a: {"system": M.enhetssystem()},
    "settEnhetssystem": lambda a: {**M.sett_enhetssystem(a.get("system")), "status": M.status()},
    "tolkLengde": lambda a: {"meter": tolk_lengde(a.get("tekst"))},
    "morph": lambda a: med_geometri(M.morph(a.get("punkter") or [], a["etasje"], a.get("hoyde", 1.0), a.get("materiale", "betong"), a.get("underkant", 0.0))),
    "endreMorph": lambda a: med_geometri(M.endre_morph(a["id"], a.get("hoyde"), a.get("underkant"), a.get("materiale"), a.get("punkter"), a.get("hjorner"))),
    "tilMorph": lambda a: med_geometri(M.til_morph(a.get("ids") or [])),
    "mittBibliotek": lambda a: M.mitt_bibliotek(a.get("mappe")),
    "lagreSomObjekt": lambda a: M.lagre_som_objekt(a.get("ids") or [], a["mappe"], a.get("navn"), a.get("kategori", "Egne objekter"), a.get("klasse", "IfcFurnitureType")),
    "slettFraBibliotek": lambda a: M.slett_fra_bibliotek(a.get("fil")),
    "leggIBibliotek": lambda a: M.legg_i_bibliotek(a["sti"], a["mappe"], a["navn"], a.get("kategori", "Importert"), a.get("enhet", 1.0), a.get("opp", "z"), a.get("valgte"), a.get("hoyde")),
    "kopierFull": lambda a: med_geometri(M.kopier_full(a["ids"], a["dx"], a["dy"], a.get("antall", 1))),
    "kopierTilEtasjer": lambda a: med_geometri(M.kopier_til_etasjer(a["ids"], a["etasjer"])),
    "moduler": lambda a: M.moduler(),
    "lagModul": lambda a: {**M.lag_modul(a["ids"], a.get("navn", "Leilighet")), "status": M.status()},
    "leggTilModul": lambda a: M.legg_til_modul(a["modul"], a["ids"]),
    "plasserModul": lambda a: med_geometri(M.plasser_modul(a["modul"], a.get("dx", 0.0), a.get("dy", 0.0), a.get("vinkel", 0.0), a.get("etasje"))),
    "oppdaterModuler": lambda a: med_geometri(M.oppdater_moduler(a["modul"])),
    "losriv": lambda a: M.loesriv(a["gruppe"]),
    "delVegg": lambda a: med_geometri(M.del_vegg(a["id"], a["punkt"])),
    "strekkVegg": lambda a: med_geometri(M.strekk_vegg(a["id"], a["ende"], a["punkt"])),
    "forskyv": lambda a: _med_annotasjoner(a["ids"], med_geometri(M.forskyv(a["ids"], a["avstand"], a.get("kopi", False)))),
    "snuVegg": lambda a: med_geometri(M.snu_vegger(a["ids"], a.get("aapninger", True))),
    "snuAapning": lambda a: med_geometri(M.snu_aapninger(a["ids"], a.get("hva", "inn_ut"))),
    "byttReferanse": lambda a: med_geometri(M.bytt_referanselinje(a["ids"], a["ref"])),
    "grupper": lambda a: {**M.grupper(a["ids"], a.get("navn", "Gruppe")), "status": M.status()},
    "opphevGruppe": lambda a: {**M.opphev_gruppe(a["ids"]), "status": M.status()},
    "gruppeAv": lambda a: M.gruppe_av(a["id"]),
    "settProsjektinfo": lambda a: {**M.sett_prosjektinfo(a["verdier"]), "status": M.status()},
    "norskeEtasjenavn": lambda a: {**M.norske_etasjenavn(), "status": M.status()},
    "nummererRom": lambda a: {**M.nummerer_rom(a.get("bareUten", False)), "status": M.status()},
    "settMmi": lambda a: {**M.sett_mmi(a.get("ids") or [], a["verdi"], a.get("bareUten", False)), "status": M.status()},
    "sjekkNorsk": lambda a: M.sjekk_norsk(),
    "filnavn": lambda a: {"navn": M.filnavn_forslag()},
    "tegningsnummer": lambda a: {"nummer": M.tegningsnummer(a["tegning"])},
    "visningsark": lambda a: {**M.visningsark(a.get("tegning")), "status": M.status()},
    "planvisning": lambda a: (M.arkvisning(a.get("etasje")) if M._er_ark(a.get("etasje")) else (setattr(M, "_konstruksjon", "kjerne" if a.get("konstruksjon") == "kjerne" else "hele"), M.planvisning(a["etasje"], a.get("kutt", 1.2)))[1]),
    "nyttArbeidsark": lambda a: {**M.nytt_arbeidsark(a.get("navn")), "status": M.status()},
    "endreArbeidsark": lambda a: {**M.endre_arbeidsark(a.get("id"), a.get("navn")), "status": M.status()},
    "slettArbeidsark": lambda a: {**M.slett_arbeidsark(a.get("id")), "status": M.status()},
    "pipette": lambda a: M.pipette(a["id"]),
    "sammeType": lambda a: M.samme_type(a["id"]),
    "settOverflater": lambda a: {**M.sett_overflater(a["ids"], a["verdier"]), "status": M.status()},
    "lagBelegg": lambda a: med_geometri(M.lag_belegg(a["ids"], a.get("gulv", True), a.get("himling", True), a.get("lister", True))),
    "angre": lambda a: {"geometri": M.geometri(M.angre_en()), "status": M.status()},
    "gjorOm": lambda a: {"geometri": M.geometri(M.gjor_om_en()), "status": M.status()},
    "historikk": lambda a: M.historikk(),
    "angreTil": lambda a: {"geometri": M.geometri(M.angre_til(a.get("antall"))), "status": M.status()},
}


# låste deler kan ikke endres, flyttes eller slettes (de kan fortsatt velges, kopieres og vises)
_ENDRER = ("signer", "fjernSignatur", "settLastgrunnlag", "settNyttelastkategori", "settStatikk", "settStatikklast", "settHoydekurver", "brukIfcKvalitetForslag", "ifcKvalitetFiks", "plasserSnusirkler", "settLydkrav", "settLydklasse", "stigeledning", "lagHull", "parkering", "settRomningsgrense", "settBranncelle", "settBrannklasse", "terrengFraFil", "terrengFraPunkter", "settGeoreferanse", "fjernGeoreferanse", "settFaser", "settAktivFase", "settFase", "malFlate", "fjernFlatemaling", "laasMaal", "likAvstand", "lagreVisningsmal", "malFraVisning", "brukVisningsmal", "slettVisningsmal", "byggegrop", "fjernByggegrop", "armer", "fjernArmering", "settMuaKriterier", "settVeggfliser", "settHimlingsraster", "settFliseplan", "settProdukt", "settRomfarger", "settRomkrav", "kantstein", "stottemur", "gjerde", "settBjelkelast", "brukBjelkedimensjon", "settTegningssprak", "settKlaring", "brukDimensjon", "settLaster", "ifcFiks", "planTilVegger", "settElementnummer", "settPris", "opplettsverk", "fjernOpplettsverk", "byggRammeverkPaaNytt", "takstoler", "fjernTakstoler", "bjelkelag", "fjernBjelkelag", "settRammeverk", "lekter", "fjernLekter", "sperrer", "fjernSperrer", "stenderverk", "fjernStenderverk", "analytiskModell", "fjernAnalytiskModell", "leggTilPunktsky", "fjernPunktsky", "nyOversendelse", "slettOversendelse", "settModellvisning", "lElementer", "fjernLElementer", "settHjelpelinjer", "gulvPaaDekke", "mellomBjelker", "snofangere", "stigetrinn", "kassebord", "torvlist", "fjernTakutstyr", "settLys", "settPaneltype", "settFylltyper", "settTegningsnivaa", "garderoberad", "innredning", "endreInnredning", "settFarge", "settDesignalternativer", "velgDesignalternativ", "leggIDesignalternativ", "settKameraer", "settMasterark", "settLayoutMaster", "hentAttributter", "settLinjetyper", "settLinjetype", "settTekststiler", "settTekststil", "visningsrekkefolge", "carport", "kjokkenrad", "kantbord", "fjernKantbord", "sjakt", "attikk", "fjernAttikk", "balkong", "fundament", "trapperekkverk", "fjernTrapperekkverk", "solceller", "fjernSolceller", "skorstein", "endreSkorstein", "takrenner", "fjernTakrenner", "settHoyder", "aksesystem", "settEnhetssystem", "trekkFra", "fjernOperasjoner", "snittFormer", "slaaSammen", "endreSkall", "veggende", "settEgenEgenskap", "endreSkraaVegg", "endreGlassfasade", "sproyte", "forlengLinje", "eksploder", "endreKantradius", "skaler", "endreFall", "lagreKompleksProfil", "slettKompleksProfil", "kompleksElement", "byttKompleksProfil", "endreType", "endreParamtype", "endreMorph", "tilMorph", "forskyvOmriss", "endreBueradius", "endreTakopplett", "endreUtsparing", "byttGjennomgaende", "endreMaal", "bjelkehull", "hjornevindu", "slettArbeidsark", "trimLinje", "avrundVegghjorne", "trekkInnDekke", "endreTrapp", "endreRekkverk", "endreTak", "byttType", "endreAapning", "slett", "flytt", "roter", "speil", "strekkVegg", "delVegg", "forskyv", "snuVegg", "snuAapning", "hjornekasser", "fjernHjornekasser", "etasjeoppsett", "terrengflate", "settTerrengpunkter", "endreTerrengflate", "endreVegetasjon", "automaalUtvendig", "automaalInnvendig", "endreOmriss", "forskyvKant", "bueKant", "avrundHjorner",
           "endreAnnotasjon", "endreSone", "endreRom", "lagType", "settFelt", "settOverflater", "vegghoyde", "navn", "juster", "fordel")


def _vakt(navn, fn):
    def inn(a):
        a = a or {}
        if navn == "speil" and a.get("kopi"):
            return fn(a)
        ids = list(a.get("ids") or []) + [a[n] for n in ("id", "id1", "id2") if isinstance(a.get(n), str)]
        if ids and M.f is not None:
            M.sjekk_ulast(ids)
        r = fn(a)
        # låste mål og lik avstand holdes etter hver endring i modellen
        if navn not in ("laasMaal", "likAvstand") and M.f is not None:
            try:
                if M._maal_med_laas():
                    res, berort = M.hold_maal()
                    if berort and isinstance(r, dict):
                        r = {**r, "lastHele": True, "maalHoldt": res}
            except Exception:
                pass
        return r
    return inn


for _n in _ENDRER:
    if _n in KOMMANDOER:
        KOMMANDOER[_n] = _vakt(_n, KOMMANDOER[_n])


def main():
    send({"event": "klar", "data": {"versjon": VERSJON, "ifcopenshell": ifcopenshell.version}})
    for linje in sys.stdin:
        linje = linje.strip()
        if not linje:
            continue
        try:
            msg = json.loads(linje)
        except Exception:
            continue
        mid = msg.get("id")
        try:
            fn = KOMMANDOER.get(msg.get("cmd"))
            M._kommando = msg.get("cmd")
            if not fn:
                raise ValueError(f"Ukjent kommando: {msg.get('cmd')}")
            if M.f is None and msg.get("cmd") not in ("ping", "ny", "aapne", "miniatyr", "bibliotek", "underlag", "excel", "bcfInn", "samKoble", "samStatus", "samFrakoble", "importerVis", "mittBibliotek", "slettFraBibliotek", "ifcAnalyse", "konverterIfc"):
                raise ValueError("Ingen modell er åpen")
            send({"id": mid, "ok": True, "result": fn(msg.get("args") or {})})
        except RuntimeError as e:
            if "not found" in str(e):
                e = ValueError("Delen finnes ikke lenger")
            send({"id": mid, "ok": False, "error": str(e), "art": "bruker" if isinstance(e, ValueError) else "uventet",
                  "type": type(e).__name__, "spor": traceback.format_exc()[-3000:]})
        except Exception as e:
            # ValueError = forventet melding til brukeren (med årsak og hva man gjør); alt annet er en feil i programmet
            send({"id": mid, "ok": False, "error": str(e), "art": "bruker" if isinstance(e, ValueError) else "uventet",
                  "type": type(e).__name__, "spor": traceback.format_exc()[-3000:]})


if __name__ == "__main__":
    main()
