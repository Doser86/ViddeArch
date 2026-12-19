import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Tegneflate, type ElementPakke, type Verktoy } from "./viewport";
import { SPRAK, settSprak, sprak, t, klasseNavn, type Sprak } from "./i18n";
import Lister from "./Lister";
import Kontroll from "./Kontroll";
import Render from "./Render";
import { solposisjon, solretning } from "./sol";
import { settImperial, visLengde, tolkLengde, imperial as imperialNaaV } from "./enheter";
import { Mm } from "./mmfelt";
const imperialNaa = () => imperialNaaV;
import { Eksportdialog, Etasjedialog, NyttProsjekt, Automaaldialog, Hjornekassedialog, Kommandosok, Bolskdialog, Aksedialog, type Kommando, Profilbehandler, Skyggedialog, Egenskapsbehandler } from "./dialoger2";
import { Typevelger, TypeBilde, Felt, Valg, Favoritter, VeggForhand, AapningForhand, Navigator, Faner, LagSnitt, Objektvelger, Menylinje, Kontekstmeny, type MenyPunkt, type BiblObjekt, type Fane, type Favoritt, type TypeInfo } from "./ui";

type Etasje = { id: string; navn: string; kote: number; hoyde: number };
type Type = { id: string; klasse: string; navn: string; tykkelse: number | null };
type Status = { sti: string | null; navn: string; skjema: string; endret: boolean; kanAngre: boolean; kanGjorOm: boolean; etasjer: Etasje[]; typer: Type[]; antall: number; antallDeler?: number };
type Geometri = { elementer: ElementPakke[]; borte: string[] };
type Egenskaper = {
  id: string; klasse: string; navn: string; type: string | null; etasje: string | null; parametrisk: boolean;
  lag: { materiale: string; tykkelse: number }[]; psets: Record<string, Record<string, unknown>>;
  lengde?: number; hoyde?: number; tykkelse?: number; bredde?: number;
  nummer?: string; langtNavn?: string; areal?: number | null;
};
type Oppdatering = { version: string; notes: string } | null;

declare global {
  interface Window {
    vidde: {
      motor: (cmd: string, args?: unknown) => Promise<{ ok: boolean; result?: any; error?: string }>;
      motorKlar: () => Promise<{ versjon: string; ifcopenshell: string }>;
      onMotor: (cb: (m: { event: string; data: any }) => void) => void;
      aapneDialog: () => Promise<string | null>;
      lagreSomDialog: (forslag?: string) => Promise<string | null>;
      startfil: () => Promise<string | null>;
      onAapneFil: (cb: (f: string) => void) => void;
      profil: () => Promise<Record<string, any>>;
      settProfil: (p: Record<string, unknown>) => Promise<Record<string, any>>;
      endret: (e: boolean, tittel: string) => void;
      lukkEtterLagring: () => Promise<boolean>;
      lagPdf: (ark: { svg: string; w: number; h: number }[], forslag?: string) => Promise<string | null>;
      velgLagre: (filtre: { name: string; extensions: string[] }[], forslag?: string) => Promise<string | null>;
      velgMappe: () => Promise<string | null>;
      velgFil: (filtre: { name: string; extensions: string[] }[]) => Promise<string | null>;
      aapneSti: (sti: string) => Promise<boolean>;
      ekstern: (url: string) => Promise<void>;
      bibliotekMappe: () => Promise<string>;
      lagPdfMappe: (mappe: string, filer: { navn: string; ark: { svg: string; w: number; h: number }[] }[]) => Promise<string[]>;
      lagreBase64: (sti: string, data: string) => Promise<boolean>;
      update: { check: (m?: boolean) => Promise<any>; install: () => Promise<any>; skip: (v: string) => Promise<boolean>; onAvailable: (cb: (i: any) => void) => void; onProgress: (cb: (p: number) => void) => void };
    };
    viddeMeny: { status: (s: { sprak: string; kommandoer: string[] }) => void; onKommando: (cb: (id: string) => void) => void };
  }
}

const mm = (m?: number | null) => (m == null ? "" : String(Math.round(m * 1000)));
const VERKTOY: { id: Verktoy; navn: string; tast: string; ikon: string; gruppe: number }[] = [
  { id: "velg", navn: "Velg", tast: "V", ikon: "M5 3l13 7-6 1.6L9 18z", gruppe: 0 },
  // Design
  { id: "vegg", navn: "Vegg", tast: "W", ikon: "M3 9h18v6H3z M7 9v6 M12 9v6 M17 9v6", gruppe: 1 },
  { id: "glassfasade", navn: "Glassfasade", tast: "", ikon: "M3 4h18v16H3z M9 4v16 M15 4v16 M3 12h18", gruppe: 1 },
  { id: "soyle", navn: "Søyle", tast: "C", ikon: "M9 3h6v18H9z M7 3h10 M7 21h10", gruppe: 1 },
  { id: "bjelke", navn: "Bjelke", tast: "B", ikon: "M3 9h18v5H3z M3 9l3-3h18l-3 3 M21 14l3-3V6", gruppe: 1 },
  { id: "dekke", navn: "Dekke", tast: "S", ikon: "M3 15l9-5 9 5-9 5z M3 15v2l9 5 9-5v-2", gruppe: 1 },
  { id: "tak", navn: "Tak", tast: "T", ikon: "M2 13l10-8 10 8 M5 11v8h14v-8", gruppe: 1 },
  { id: "trapp", navn: "Trapp", tast: "A", ikon: "M3 20h4v-4h4v-4h4V8h4V4h2", gruppe: 1 },
  { id: "rekkverk", navn: "Rekkverk", tast: "L", ikon: "M3 7h18 M3 19h18 M5 7v12 M9 7v12 M13 7v12 M17 7v12 M21 7v12", gruppe: 1 },
  { id: "dor", navn: "Dør", tast: "D", ikon: "M4 20h16 M6 20V6h7v14 M13 6a9 9 0 0 1 7 14", gruppe: 1 },
  { id: "vindu", navn: "Vindu", tast: "N", ikon: "M5 5h14v14H5z M12 5v14 M5 12h14", gruppe: 1 },
  { id: "objekt", navn: "Objekt", tast: "O", ikon: "M4 14h16v4H4z M6 14V9h12v5 M6 18v2 M18 18v2", gruppe: 1 },
  { id: "carport", navn: "Carport og pergola", tast: "", ikon: "M3 9l9-4 9 4 M5 9v11 M19 9v11 M5 11h14", gruppe: 1 },
  { id: "kjokken", navn: "Kjøkkenrad", tast: "", ikon: "M3 10h18v9H3z M3 13h18 M9 13v6 M15 13v6 M4 4h16v4H4z", gruppe: 1 },
  { id: "garderobe", navn: "Garderobe", tast: "", ikon: "M4 3h16v18H4z M12 3v18 M10 11v3 M14 11v3", gruppe: 1 },
  { id: "takopplett", navn: "Takopplett", tast: "", ikon: "M2 19L12 7l10 12 M8 15v-4l3-3 3 3v4z", gruppe: 1 },
  { id: "takvindu", navn: "Takvindu", tast: "", ikon: "M3 18L12 6l9 12z M9 13h6v4H9z", gruppe: 1 },
  { id: "sonegrense", navn: "Sonegrense", tast: "", ikon: "M4 4h16v16H4z M12 4v16", gruppe: 1 },
  { id: "rampe", navn: "Rampe", tast: "", ikon: "M3 19h18 M3 19L21 9v10", gruppe: 1 },
  { id: "skall", navn: "Skall (buet tak)", tast: "", ikon: "M3 18c0-7 4-12 9-12s9 5 9 12 M6 18c0-5 3-9 6-9s6 4 6 9", gruppe: 1 },
  { id: "morph", navn: "Morph (fri form)", tast: "", ikon: "M4 18l4-12 8 3 4 9z M8 6l4 9 8 3 M12 15L4 18", gruppe: 1 },
  { id: "balkong", navn: "Balkong", tast: "", ikon: "M3 10h18v3H3z M4 13v6 M20 13v6 M4 6v4 M8 6v4 M12 6v4 M16 6v4 M20 6v4 M4 6h16", gruppe: 1 },
  { id: "pipe", navn: "Pipe", tast: "", ikon: "M8 21V7h8v14 M7 7h10V5H7z M11 11a1 1 0 1 0 2 0 1 1 0 1 0-2 0 M10 3c0-1 2-1 2-2", gruppe: 1 },
  { id: "himling", navn: "Himling", tast: "", ikon: "M3 6h18 M5 6v3h14V6 M8 9v2 M16 9v2", gruppe: 1 },
  { id: "terreng", navn: "Terreng", tast: "", ikon: "M2 18l5-6 4 3 4-7 7 10z", gruppe: 1 },
  { id: "grense", navn: "Eiendomsgrense", tast: "", ikon: "M4 5h16v14H4z M4 5l1 1 M20 5l-1 1 M20 19l-1-1 M4 19l1-1", gruppe: 1 },
  { id: "nabobygg", navn: "Nabobygg", tast: "", ikon: "M4 20V10l6-5 6 5v10z M16 20h4V12", gruppe: 1 },
  { id: "vei", navn: "Vei", tast: "", ikon: "M5 21L9 3 M19 21L15 3 M12 5v2 M12 11v2 M12 17v2", gruppe: 1 },
  { id: "terrengflate", navn: "Terrengflate", tast: "", ikon: "M3 17l6-3 6 2 6-3v5H3z M7 11h.01 M12 9h.01 M17 11h.01", gruppe: 1 },
  { id: "landskap", navn: "Kantstein, mur og gjerde", tast: "", ikon: "M3 19h18 M5 19v-6h4v6 M13 19v-9 M17 19v-9 M13 13h4 M13 16h4", gruppe: 1 },
  { id: "vegetasjon", navn: "Trær og busker", tast: "", ikon: "M12 21v-6 M12 15a6 6 0 1 0 0-12 6 6 0 1 0 0 12z M8 21h8", gruppe: 1 },
  { id: "terrengpunkt", navn: "Høydepunkt", tast: "", ikon: "M12 3v18 M5 12h14 M12 3l-3 3 M12 3l3 3", gruppe: 1 },
  { id: "utsparing", navn: "Utsparing", tast: "", ikon: "M4 4h16v16H4z M9 9h6v6H9z", gruppe: 1 },
  { id: "sjakt", navn: "Sjakt", tast: "", ikon: "M7 3h10v18H7z M7 3l10 18 M17 3L7 21", gruppe: 1 },
  { id: "hull", navn: "Hull i dekke", tast: "", ikon: "M3 15l9-5 9 5-9 5z M9 15l3-1.7 3 1.7-3 1.7z", gruppe: 1 },
  { id: "rom", navn: "Rom", tast: "R", ikon: "M4 4h16v16H4z M8 10h8 M8 14h5", gruppe: 1 },
  { id: "sone", navn: "Tilgjengelighet", tast: "", ikon: "M12 3a9 9 0 1 0 0.01 0 M12 7a1 1 0 1 0 .01 0 M9 11h6 M12 11v6", gruppe: 1 },
  // Tekniske fag
  { id: "elektro", navn: "Elektro", tast: "P", ikon: "M5 13a7 7 0 0 1 14 0z M5 13h14 M12 6V2 M9 13v4 M15 13v4", gruppe: 2 },
  { id: "kabel", navn: "Kabel", tast: "G", ikon: "M3 18c4 0 4-12 9-12s5 12 9 12 M3 18h2 M19 18h2", gruppe: 2 },
  { id: "kanal", navn: "Kanal", tast: "U", ikon: "M3 9h12v6H3z M15 9l6 0v6h-6 M18 15v6", gruppe: 2 },
  { id: "ror", navn: "Rør", tast: "I", ikon: "M3 11h14a3 3 0 0 1 3 3v7 M3 14h14 M17 14v7", gruppe: 2 },
  { id: "ventil", navn: "Ventil", tast: "Z", ikon: "M4 8h16 M7 8v3a5 5 0 0 0 10 0V8 M12 3v5", gruppe: 2 },
  { id: "stige", navn: "Stigeledning", tast: "", ikon: "M10 2v20 M14 2v20 M4 8h16 M4 16h16", gruppe: 2 },
  { id: "aggregat", navn: "Aggregat", tast: "", ikon: "M3 6h18v12H3z M8 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0 M17 9v6", gruppe: 2 },
  // Dokument
  { id: "maal", navn: "Mål", tast: "Q", ikon: "M3 16h18 M3 12v8 M21 12v8 M7 13l-4 3 4 3 M17 13l4 3-4 3", gruppe: 3 },
  { id: "vinkelmaal", navn: "Vinkelmål", tast: "", ikon: "M4 20h16 M4 20L16 6 M10 20a6 6 0 0 0-1.6-4.2", gruppe: 3 },
  { id: "radiusmaal", navn: "Radiusmål", tast: "", ikon: "M12 12l7-7 M12 12a1 1 0 1 0 .01 0 M3 12a9 9 0 0 1 9-9", gruppe: 3 },
  { id: "kote", navn: "Kotemål", tast: "", ikon: "M4 14l4 6 4-6z M8 14h12", gruppe: 3 },
  { id: "hotspot", navn: "Festepunkt (hotspot)", tast: "", ikon: "M12 7v10 M7 12h10 M12 9.5a2.5 2.5 0 1 0 0.01 0", gruppe: 3 },
  { id: "tekst", navn: "Tekst", tast: "X", ikon: "M5 6h14 M12 6v13 M9 19h6", gruppe: 3 },
  { id: "etikett", navn: "Etikett", tast: "", ikon: "M4 20l6-6 M10 14h10v-6H10z", gruppe: 3 },
  { id: "linje", navn: "Linje", tast: "", ikon: "M4 20L20 4 M4 20h2 M18 4h2", gruppe: 3 },
  { id: "bue", navn: "Bue", tast: "", ikon: "M4 18a10 10 0 0 1 16 0", gruppe: 3 },
  { id: "sirkel", navn: "Sirkel", tast: "", ikon: "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z M12 12h9", gruppe: 3 },
  { id: "spline", navn: "Spline", tast: "", ikon: "M3 17c4-10 8 4 11-4s5-6 7-6", gruppe: 3 },
  { id: "skravur", navn: "Skravur", tast: "", ikon: "M4 4h16v16H4z M4 12l8-8 M4 20L20 4 M12 20l8-8", gruppe: 3 },
  { id: "akse", navn: "Akse", tast: "", ikon: "M12 7v14 M12 1a3 3 0 1 0 .01 0", gruppe: 3 },
  { id: "snitt", navn: "Snitt", tast: "J", ikon: "M12 3v18 M6 3h6 M12 21h6 M6 3l0 4 M18 21l0-4", gruppe: 3 },
  { id: "maal3d", navn: "Mål i 3D", tast: "", ikon: "M4 20L20 4 M4 20l3-1-2-2z M20 4l-3 1 2 2z M9 15l2 2 M12 12l2 2", gruppe: 3 },
  { id: "fall", navn: "Fall mot sluk", tast: "", ikon: "M4 6h16v12H4z M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0 M6 8l4 3 M18 8l-4 3 M6 16l4-3 M18 16l-4-3", gruppe: 2 },
  { id: "innvendig", navn: "Innvendig oppriss", tast: "", ikon: "M4 4h16v16H4z M12 9l3 3-3 3-3-3z", gruppe: 3 },
  { id: "fasade", navn: "Fasade", tast: "", ikon: "M3 20h18 M5 20V10l7-5 7 5v10 M12 14a2 2 0 1 0 0.01 0", gruppe: 3 },
  { id: "sky", navn: "Revisjonssky", tast: "H", ikon: "M6 16a3 3 0 0 1 0-6 3 3 0 0 1 5-2 3 3 0 0 1 5 1 3 3 0 0 1 2 6 3 3 0 0 1-4 2 3 3 0 0 1-5 0 3 3 0 0 1-3-1z", gruppe: 3 },
  { id: "bilde", navn: "Bilde i tegningen", tast: "", ikon: "M3 5h18v14H3z M3 16l5-5 4 4 3-3 6 6 M15 9a1.5 1.5 0 1 0 .01 0", gruppe: 3 },
  { id: "detalj", navn: "Detalj", tast: "", ikon: "M4 4h10v10H4z M14 14l6 6 M17 13a4 4 0 1 1 0 .01", gruppe: 3 },
  { id: "nordpil", navn: "Nordpil", tast: "", ikon: "M12 2l4 14-4-3-4 3z M12 21v1", gruppe: 3 },
  { id: "nord", navn: "Pek ut nord", tast: "", ikon: "M12 3v18 M12 3l-4 5 M12 3l4 5 M6 19h12", gruppe: 3 },
  // Rediger
  { id: "flytt", navn: "Flytt", tast: "M", ikon: "M12 3v18 M3 12h18 M12 3l-3 3 M12 3l3 3 M12 21l-3-3 M12 21l3-3 M3 12l3-3 M3 12l3 3 M21 12l-3-3 M21 12l-3 3", gruppe: 4 },
  { id: "kopier", navn: "Kopier", tast: "K", ikon: "M8 8h12v12H8z M4 16V4h12", gruppe: 4 },
  { id: "roter", navn: "Roter", tast: "E", ikon: "M20 12a8 8 0 1 1-3-6.2 M20 4v5h-5", gruppe: 4 },
  { id: "speil", navn: "Speil", tast: "", ikon: "M12 2v20 M9 6L3 18h6z M15 6l6 12h-6z", gruppe: 4 },
  { id: "del", navn: "Del vegg", tast: "", ikon: "M3 12h7 M14 12h7 M12 5v14 M9 8l3-3 3 3", gruppe: 4 },
  { id: "pipette", navn: "Pipette", tast: "", ikon: "M14 4l6 6-2 2-6-6z M13 7l-8 8v4h4l8-8", gruppe: 4 },
  { id: "malflate", navn: "Mal flate", tast: "", ikon: "M4 4h12v5H4z M16 6h3v6h-8v3 M10 15h2v6h-2z", gruppe: 4 },
  { id: "forleng", navn: "Forleng/kutt", tast: "", ikon: "M3 12h12 M15 6v12 M18 9l3 3-3 3", gruppe: 4 },
  { id: "trim", navn: "Trim", tast: "", ikon: "M3 12h6 M15 12h6 M12 4v16 M7 8l4 8 M17 8l-4 8", gruppe: 4 },
];
import pakke from "../package.json";
import { Bruksanvisning, avsnittForVerktoy } from "./Bruksanvisning";
import { Prosjektinfo, Byggesoknad } from "./norsk";
import { Laginnstillinger } from "./lag";
import { Bruksenheter } from "./bruksenheter";
import { Grafikk } from "./grafikk";
import { Inndata, type Sporsmal } from "./inndata";
import { FinnOgVelg } from "./finn";
import { Bygningsmaterialer } from "./materialer";
import { Feilboks, feilTekst, type FeilInfo } from "./feil";
import { IfcKvalitet } from "./IfcKvalitet";
import { Statikk } from "./Statikk";
import { Signering } from "./Signering";
import { KontoStart, KontoDialog, type KontoStatus } from "./Konto";
import { Veileder, type Hint } from "./veileder";
import { Tittelfeltbygger } from "./tittelfelt";
import { Importer, Moduler, KopierEtasjer, type ImportValg } from "./moduler";
const VERSJON: string = (pakke as any).version;
const SEKSJONER = ["", "Design", "Tekniske fag", "Dokument", "Rediger"];
/** Kategorier i verktøylinjen (kan foldes sammen, så man slipper å rulle). */
const ROM_OG_TOMT = new Set(["terrengflate", "vegetasjon", "landskap", "rom", "sone", "sonegrense", "terreng", "grense", "nabobygg", "vei", "terrengpunkt"]);
const AAPNINGER = new Set(["dor", "vindu", "takvindu", "utsparing", "hull", "objekt"]);
const SKJULTE_VERKTOY: Record<string, { navn: string; ikon: string }> = {
  innmaal: { navn: "Innvendig målkjede", ikon: "M3 16h18 M3 12v8 M21 12v8" },
  maalpunkt: { navn: "Målepunkter", ikon: "M3 16h18 M3 12v8 M21 12v8 M12 12v8" },
  hjelpelinje: { navn: "Hjelpelinje", ikon: "M2 20L22 4 M4 20l2-1.6 M9 16l2-1.6 M14 12l2-1.6 M19 8l2-1.6" },
};
const vInfo = (id: string) => VERKTOY.find((v) => v.id === id) || { id, tast: "", gruppe: -1, ...(SKJULTE_VERKTOY[id] || { navn: id, ikon: "M4 4h16v16H4z" }) };
/** Verktøykassa gruppert. En post er et verktøy (id fra VERKTOY), et verktøy med forhåndsvalg (base + param),
 *  eller en handling (handling) som virker på det som er valgt. */
type Palettpost = string | { id: string; navn: string; ikon: string; base?: string; param?: Record<string, unknown>; handling?: string; tips?: string };
const IK = {
  ramme: "M4 4h4 M12 4h4 M20 4v4 M20 12v4 M20 20h-4 M12 20H8 M4 20v-4 M4 12V8",
  vindski: "M3 18L12 6l9 12 M5 18L12 9l7 9", forkant: "M3 8h18v4H3z M3 12v6", panel: "M4 4h16v16H4z M4 8h16 M4 12h16 M4 16h16",
  lekt: "M3 6h18 M3 10h18 M3 14h18 M3 18h18 M7 4v16 M17 4v16",
  sperre: "M2 20L12 4l10 16 M6 14l6-9 M18 14l-6-9 M4 17h16",
  stender: "M3 4h18 M3 20h18 M5 4v16 M10 4v16 M15 4v16 M20 4v16 M3 12h7", torvlist: "M3 18l18-8 M4 18v-4 M3 14l2-1",
  sno: "M3 16l18-8 M6 15v-4 M12 12V8 M18 10V6 M3 12l18-8", stige: "M8 3v18 M16 3v18 M8 7h8 M8 11h8 M8 15h8 M8 19h8", kasse: "M3 6h18 M3 6l4 4h14 M7 10v8",
  renne: "M3 7h18 M4 7v4a8 8 0 0 0 16 0V7 M18 11v8", mellom: "M3 6h18 M3 18h18 M6 6v12 M12 6v12 M18 6v12 M6 10h6 M12 14h6",
  bad: "M4 12h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4z M6 12V6a2 2 0 0 1 4 0", mobel: "M4 14h16v4H4z M6 14V9h12v5 M6 18v2 M18 18v2",
  wc: "M7 4h6v6H7z M6 10h10a4 4 0 0 1-4 4H9z M10 14v6", lampe: "M9 18h6 M10 21h4 M12 3a6 6 0 0 0-4 10.5V16h8v-2.5A6 6 0 0 0 12 3z",
  snu: "M12 3a9 9 0 1 0 0.01 0 M12 7v5l3 2", dorb: "M4 4v16 M20 4v16 M4 12h16 M7 9l-3 3 3 3 M17 9l3 3-3 3", terskel: "M3 18h18 M6 18v-3h12v3",
  rampe: "M3 19l18-8v8z", wcplass: "M4 4h16v16H4z M8 8h4v4H8z", sjekk: "M5 12l4 4 10-10", auto: "M3 16h18 M3 12v8 M21 12v8 M8 9l4-5 4 5", aksesys: "M4 8h16 M4 16h16 M8 4v16 M16 4v16",
  omr: "M5 4h14v16H5z M8 7h8v10H8z",
};
const PALETT: { id: string; navn: string; poster: Palettpost[] }[] = [
  { id: "velg", navn: "Velg", poster: ["velg", { id: "ramme", navn: "Markeringsramme", ikon: IK.ramme, base: "velg", tips: "Dra en ramme i planen for å velge flere deler. Shift legger til." }] },
  { id: "design", navn: "Design", poster: ["vegg", "soyle", "bjelke", "dekke", "tak", "skall", "takvindu", "glassfasade", "trapp", "rekkverk", "terreng", "rom", "morph", "objekt",
    { id: "lampe", navn: "Lampe", ikon: IK.lampe, base: "elektro", param: { elSymbol: "lampe", elHoyde: 0 } }, "dor", "vindu", { id: "hjornevindu", navn: "Hjørnevindu", ikon: "M4 4h8v16H4z M12 12h8v8h-8", handling: "hjornevindu", tips: "Velg de to veggene som møtes i hjørnet." }, "utsparing", "hull"] },
  { id: "dok", navn: "Dokumentasjon", poster: ["maal", "kote", "tekst", "etikett", "skravur", "linje", "bue", "sirkel", "spline", "hotspot", "snitt", "fasade", "innvendig", "detalj", "sky", "bilde",
    { id: "automaal", navn: "Automatisk målsetting", ikon: IK.auto, handling: "automaal", tips: "Målekjede: hold Ctrl og klikk flere punkter med Mål-verktøyet." }, "vinkelmaal", "radiusmaal", "akse", "nordpil", "sonegrense", "maal3d"] },
  { id: "byggdeler", navn: "Flere bygningsdeler", poster: ["rampe", "balkong", "pipe", "himling", "sjakt", "carport", { id: "omrvalgte", navn: "Omramming på valgte", ikon: IK.omr, handling: "omramming", tips: "Gir de valgte dørene og vinduene 98 mm utvendig omramming. Dører og vinduer festes kant mot kant når de plasseres." }] },
  { id: "statikkg", navn: "Statikk", poster: [{ id: "statikk", navn: "Statikk", ikon: "M3 20h18 M6 20V8 M18 20V8 M4 8h16 M8 8l4-4 4 4", handling: "statikk", tips: "Beregn søyler og bjelker: utnyttelse, nedbøyning og opplagerkrefter." }, { id: "signering", navn: "Signering", ikon: "M3 17c3-4 5-6 6-3s3 1 5-2 M14 20h7 M16 4l4 4-9 9H7v-4z", handling: "signering", tips: "Den ansvarlige signerer statikk, brann, U-verdi, lyd og universell utforming." }] },
  { id: "trevirke", navn: "Trevirke", poster: [{ id: "mellombjelker", navn: "Plater mellom bjelker", ikon: IK.mellom, handling: "mellombjelker", tips: "Velg bjelkene (f.eks. bjelkelaget på en balkong), så fylles feltene mellom dem med plater eller kubbing." }, { id: "bjelkelag", navn: "Bjelkelag", ikon: IK.lekt, handling: "bjelkelag", tips: "Velg dekket. Bjelker c/c i korteste spennretning, randbord og vekslinger rundt hull legges inn etter dekketypen." }, { id: "stenderverk", navn: "Stenderverk", ikon: IK.stender, handling: "stenderverk", tips: "Velg veggene. Stendere, sviller, overligger, losholt og kortstendere legges inn etter veggtypen og følger dører og vinduer." }] },
  { id: "takfasade", navn: "Tak og fasade", poster: ["takopplett", { id: "vindski", navn: "Vindski", ikon: IK.vindski, handling: "vindski", tips: "Velg taket." }, { id: "forkantbord", navn: "Forkantbord", ikon: IK.forkant, handling: "forkantbord", tips: "Velg taket." },
    { id: "paneltype", navn: "Paneltyper", ikon: IK.panel, handling: "paneltype", tips: "Velg veggene som skal få kledningsprofil." }, { id: "snofanger", navn: "Snøfangere", ikon: IK.sno, handling: "snofanger", tips: "Velg taket." },
    { id: "stigetrinn", navn: "Stigetrinn til pipe", ikon: IK.stige, handling: "stigetrinn", tips: "Velg taket (med pipe)." }, { id: "kassebord", navn: "Gesims/kassebord", ikon: IK.kasse, handling: "kassebord", tips: "Velg taket." },
    { id: "takrenner", navn: "Takrenner", ikon: IK.renne, handling: "takrenner", tips: "Velg taket." }, { id: "torvlist", navn: "Torvlist", ikon: IK.torvlist, handling: "torvlist", tips: "Velg et torvtak eller sedumtak." },
    { id: "sperrer", navn: "Sperrer", ikon: IK.sperre, handling: "sperrer", tips: "Velg taket. Sperrer c/c og vekslinger rundt takvinduer og piper legges inn etter taktypen." },
    { id: "takstoler", navn: "Takstoler", ikon: "M2 19L12 5l10 14z M2 19h20 M7 19l2.5-7 M12 5l-2.5 7 M17 19l-2.5-7 M12 5l2.5 7", handling: "takstoler", tips: "Velg et saltak eller pulttak. W-takstoler (saltak) eller N-takstoler (pulttak) c/c 1200 i stedet for sperrer." },
    { id: "lekter", navn: "Sløyfer og lekter", ikon: IK.lekt, handling: "lekter", tips: "Velg taket. Sløyfer langs sperrene og lekter på tvers i lektesjiktet." }] },
  { id: "interior", navn: "Interiør", poster: ["kjokken", "garderobe", { id: "bad", navn: "Bad", ikon: IK.bad, base: "objekt", param: { objekt: "Servant med skap 80" } },
    { id: "mobler", navn: "Møbler", ikon: IK.mobel, base: "objekt", param: { objekt: "Sofa 3-seter" } }, { id: "sanitaer", navn: "Sanitær", ikon: IK.wc, base: "objekt", param: { objekt: "WC vegghengt" } },
    { id: "lamper", navn: "Lamper", ikon: IK.lampe, base: "elektro", param: { elSymbol: "lampe", elHoyde: 0 } },
    { id: "gulvdekke", navn: "Gulv på dekke", ikon: IK.panel, handling: "gulvdekke", tips: "Velg dekkene, så legges gulvbelegg oppå mellom veggene." }, "fall"] },
  { id: "lark", navn: "Landskap (LARK)", poster: ["terreng", "terrengpunkt", "terrengflate", "vegetasjon",
    { id: "kantstein", navn: "Kantstein", ikon: "M3 19h18 M5 19v-5h14v5", base: "landskap", param: { lArt: "kantstein" }, tips: "Klikk punktene langs kantsteinen. Enter avslutter. Den følger terrenget." },
    { id: "stottemur", navn: "Støttemur", ikon: "M4 20V8h5v12 M9 20h11 M9 14h11", base: "landskap", param: { lArt: "stottemur" }, tips: "Klikk punktene langs muren. Enter avslutter. Terrenget ligger på venstre side av tegneretningen." },
    { id: "gjerde", navn: "Gjerde", ikon: "M4 20V7 M10 20V7 M16 20V7 M22 20V7 M2 11h22 M2 16h22", base: "landskap", param: { lArt: "gjerde" }, tips: "Klikk punktene langs gjerdet. Enter avslutter." },
    { id: "parkering", navn: "Parkeringsplasser", ikon: "M3 4v16 M9 4v16 M15 4v16 M21 4v16 M3 20h18", base: "landskap", param: { lArt: "parkering" }, tips: "Klikk langs kjørebanen. Enter avslutter." },
    "grense", "nabobygg", "vei",
    { id: "masseberegning", navn: "Masseberegning", ikon: "M3 17l6-6 4 4 8-8 M3 21h18", handling: "masseberegning" },
    { id: "landskapsliste", navn: "Beplantning og mengder", ikon: "M12 21v-6 M12 15a5 5 0 1 0 0-10 5 5 0 1 0 0 10z M4 21h16", handling: "landskapsliste" },
    { id: "fallanalyse", navn: "Fall og overvann", ikon: "M4 6l8 12 8-12 M12 18v3", handling: "fallanalyse" },
    { id: "byggegrop", navn: "Byggegrop", ikon: "M2 8h4l4 8h4l4-8h4 M10 16h4", handling: "byggegrop" },
    { id: "mua", navn: "Uteoppholdsareal (MUA)", ikon: "M3 20h18 M5 20V10l7-5 7 5v10 M9 20v-5h6v5", handling: "mua" },
    { id: "utemobler", navn: "Utemøbler og lek", ikon: "M3 13h18 M5 13v6 M19 13v6 M6 9h12", base: "objekt", param: { objekt: "Piknikbord med benker" } }] },
  { id: "uu", navn: "Universell utforming", poster: [{ id: "snusirkel", navn: "Snusirkel", ikon: IK.snu, base: "sone", param: { soneType: "snusirkel" } },
    { id: "snurektangel", navn: "Snurektangel", ikon: IK.wcplass, base: "sone", param: { soneType: "snurektangel" } },
    { id: "wcplass", navn: "Plass ved WC", ikon: IK.wcplass, base: "sone", param: { soneType: "band900" } },
    { id: "uudor", navn: "Fri bredde i dører", ikon: IK.dorb, handling: "uu:dor-bredde" }, { id: "uuterskel", navn: "Terskelfritt", ikon: IK.terskel, handling: "uu:dor-terskel" },
    { id: "uurampe", navn: "Stigning på ramper", ikon: IK.rampe, handling: "uu:rampe-stigning" }, { id: "uusoner", navn: "Sjekk sonene", ikon: IK.sjekk, handling: "sjekksoner" }, { id: "uuauto", navn: "Plasser snusirkler", ikon: IK.snu, handling: "plassersnu" }] },
  { id: "tekn", navn: "Tekniske fag", poster: ["elektro", "kabel", "kanal", "ror", "stige", "ventil", "aggregat"] },
  { id: "annet", navn: "Annet", poster: ["objekt", { id: "hjelpelinje", navn: "Hjelpelinje", ikon: "M2 20L22 4 M4 20l2-1.6 M9 16l2-1.6 M14 12l2-1.6 M19 8l2-1.6", base: "hjelpelinje", tips: "Klikk to punkter. Med avstand blir linjen parallell, forskjøvet til venstre for retningen du klikket." }, "akse", { id: "aksesystem", navn: "Aksesystem", ikon: IK.aksesys, handling: "aksesystem" }, "terrengflate", "terrengpunkt", "vegetasjon", "grense", "nabobygg", "vei"] },
];
/** Arbeidsoppsett «Bånd og egenskapspanel»: faner med store knapper øverst, egenskaper og prosjektkart til venstre. */
type Bandknapp = string | { id: string; navn: string; ikon: string; gjor: string };
const BAND: { id: string; navn: string; grupper: { navn: string; poster: Bandknapp[] }[] }[] = [
  { id: "ark", navn: "Arkitektur", grupper: [
    { navn: "Bygg", poster: ["vegg", "dor", "vindu", "objekt", "soyle", "tak", "himling", "dekke", "glassfasade"] },
    { navn: "Sirkulasjon", poster: ["trapp", "rekkverk", "rampe"] },
    { navn: "Modell", poster: ["morph", "skall"] },
    { navn: "Rom og areal", poster: ["rom", "sonegrense"] },
    { navn: "Åpning", poster: ["utsparing", "hull", "sjakt", "takvindu", "hjornevindu"] },
    { navn: "Tak og fasade", poster: ["takopplett", "vindski", "forkantbord", "kassebord", "takrenner", "paneltype"] },
    { navn: "Referanse", poster: ["akse", "hjelpelinje"] }] },
  { id: "kon", navn: "Konstruksjon", grupper: [
    { navn: "Konstruksjon", poster: ["bjelke", "soyle", "dekke", "balkong", "pipe", "carport"] },
    { navn: "Trevirke", poster: ["stenderverk", "bjelkelag", "mellombjelker", "sperrer", "takstoler", "lekter"] },
    { navn: "Statikk", poster: ["statikk", "signering"] }] },
  { id: "sys", navn: "Systemer", grupper: [
    { navn: "Elektro", poster: ["elektro", "lampe", "kabel"] },
    { navn: "VVS og ventilasjon", poster: ["kanal", "ror", "stige", "ventil", "aggregat", "fall"] }] },
  { id: "int", navn: "Interiør", grupper: [
    { navn: "Innredning", poster: ["kjokken", "garderobe", "bad", "mobler", "sanitaer", "lamper", "gulvdekke"] },
    { navn: "Universell utforming", poster: ["snusirkel", "snurektangel", "wcplass", "uudor", "uuterskel", "uurampe", "uusoner", "uuauto"] }] },
  { id: "tomt", navn: "Tomt og landskap", grupper: [
    { navn: "Terreng", poster: ["terreng", "terrengpunkt", "terrengflate"] },
    { navn: "Landskap", poster: ["vegetasjon", "kantstein", "stottemur", "gjerde", "parkering", "utemobler"] },
    { navn: "Tomt", poster: ["grense", "nabobygg", "vei"] },
    { navn: "Analyse", poster: ["byggegrop", "masseberegning", "fallanalyse", "mua", "landskapsliste"] }] },
  { id: "mer", navn: "Merknader", grupper: [
    { navn: "Mål", poster: ["maal", "automaal", "vinkelmaal", "radiusmaal", "kote"] },
    { navn: "Detalj", poster: ["linje", "bue", "sirkel", "spline", "skravur", "sky", "bilde"] },
    { navn: "Tekst og merker", poster: ["tekst", "etikett", "hotspot", "nordpil", "nord"] }] },
  { id: "vis", navn: "Visning", grupper: [
    { navn: "Opprett", poster: ["snitt", "fasade", "innvendig", "detalj", "maal3d"] },
    { navn: "Vinduer", poster: [{ id: "_plan", navn: "Plan", ikon: "M4 4h16v16H4z", gjor: "plan" }, { id: "_3d", navn: "3D-vindu", ikon: "M12 3l8 4.5v9L12 21l-8-4.5v-9z", gjor: "3d" },
      { id: "_tegn", navn: "Tegninger", ikon: "M5 3h11l3 3v15H5z M8 9h8 M8 13h8", gjor: "tegning" }, { id: "_lister", navn: "Lister", ikon: "M4 6h16 M4 12h16 M4 18h16", gjor: "lister" },
      { id: "_kontroll", navn: "Kontroll", ikon: "M5 12l4 4 10-10", gjor: "kontroll" }, { id: "_render", navn: "Render", ikon: "M12 3v2 M12 19v2 M4 12H2 M22 12h-2 M12 7a5 5 0 1 0 0 10 5 5 0 1 0 0-10z", gjor: "render" }] }] },
  { id: "endre", navn: "Endre", grupper: [
    { navn: "Endre", poster: ["flytt", "kopier", "roter", "speil", "del", "forleng", "trim"] },
    { navn: "Egenskaper", poster: ["pipette", "sproyte", "malflate"] },
    { navn: "Mer", poster: [{ id: "_hev", navn: "Hev …", ikon: "M12 20V4 M6 10l6-6 6 6", gjor: "hev" }, { id: "_storr", navn: "Endre størrelse …", ikon: "M4 20L20 4 M14 4h6v6 M10 20H4v-6", gjor: "storrelse" },
      { id: "_multi", navn: "Multipliser …", ikon: "M4 4h6v6H4z M14 4h6v6h-6z M4 14h6v6H4z M14 14h6v6h-6z", gjor: "multi" },
      { id: "_forskyv", navn: "Forskyv …", ikon: "M4 18L18 4 M8 20L20 8", gjor: "forskyv" }, { id: "_grupper", navn: "Grupper", ikon: "M3 3h8v8H3z M13 13h8v8h-8z M11 7h6v6", gjor: "grupper" },
      { id: "_opphev", navn: "Opphev gruppe", ikon: "M3 3h8v8H3z M13 13h8v8h-8z", gjor: "opphev" }, { id: "_3dvalgt", navn: "3D av valgte deler", ikon: "M12 3l8 4.5v9L12 21l-8-4.5v-9z M12 12l8-4.5 M12 12v9 M12 12L4 7.5", gjor: "3dvalgt" }, { id: "_slett", navn: "Slett", ikon: "M5 7h14 M9 7V4h6v3 M7 7l1 13h8l1-13", gjor: "slett" }] }] },
];
/** Hurtigtaster med to bokstaver i båndoppsettet: bokstavene skrives etter hverandre. */
const TOBOKSTAV: Record<string, string> = { WA: "vegg", DR: "dor", WN: "vindu", CL: "soyle", BM: "bjelke", RM: "rom", CM: "objekt", DI: "maal", TX: "tekst", EL: "kote",
  GR: "akse", RP: "hjelpelinje", LI: "linje", DL: "linje", TG: "etikett", MV: "flytt", CO: "kopier", CC: "kopier", RO: "roter", MM: "speil", TR: "forleng", SL: "del",
  MA: "pipette", OF: "!forskyv", GP: "!grupper", UG: "!opphev", DE: "!slett", AR: "!multi", ZA: "!tilpass", ZE: "!tilpass", ZF: "!tilpass", VV: "!modellvisning", SE: "snitt", EV: "fasade" };
const VERKTOYKAT = [{ id: "bygg", navn: "Bygningsdeler" }, { id: "aapning", navn: "Åpninger og objekter" }, { id: "rom", navn: "Rom og tomt" }, { id: "tekn", navn: "Tekniske fag" }, { id: "dok", navn: "Dokumentasjon" }, { id: "red", navn: "Rediger" }];
function kategoriAv(v: { id: string; gruppe: number }) {
  if (v.gruppe === 1) return ROM_OG_TOMT.has(v.id) ? "rom" : AAPNINGER.has(v.id) ? "aapning" : "bygg";
  return ({ 2: "tekn", 3: "dok", 4: "red" } as Record<number, string>)[v.gruppe] || "";
}
const ELNAVN: Record<string, [string, string]> = { "stikkontakt": ["Stikkontakt", "Kraft"], "dobbel stikkontakt": ["Dobbel stikkontakt", "Kraft"], "datauttak": ["Datauttak", "Svakstrøm"], "bryter": ["Lysbryter", "Lys"], "dimmer": ["Dimmer", "Lys"], "lampe": ["Lampe (tak/vegg)", "Lys"], "spot": ["Spot / downlight", "Lys"], "røykvarsler": ["Røykvarsler", "Sikkerhet"], "koblingsboks": ["Koblingsboks", "Kraft"], "tavle": ["Sikringsskap / tavle", "Fordeling"] };
const ELTYPER = ["stikkontakt", "dobbel stikkontakt", "datauttak", "bryter", "dimmer", "lampe", "spot", "røykvarsler", "koblingsboks", "tavle"].map((sym) => ({ navn: (ELNAVN[sym] || [sym])[0], gruppe: (ELNAVN[sym] || ["", "Elektro"])[1], p: { sym }, bilde: { art: "elsymbol", sym } }));
const KANALTYPER = [
  ["Tilluft Ø125", "Tilluft", "rund", 0.125, 0, 0, "#3b82f6"], ["Tilluft Ø160", "Tilluft", "rund", 0.16, 0, 0, "#3b82f6"], ["Avtrekk Ø125", "Avtrekk", "rund", 0.125, 0, 0, "#f59e0b"], ["Avtrekk Ø160", "Avtrekk", "rund", 0.16, 0, 0, "#f59e0b"],
  ["Tilluft 400 × 200", "Tilluft", "rekt", 0, 0.4, 0.2, "#3b82f6"], ["Avtrekk 400 × 200", "Avtrekk", "rekt", 0, 0.4, 0.2, "#f59e0b"],
].map(([navn, sys, form, d, b, h, farge]) => ({ navn: navn as string, gruppe: sys === "Tilluft" ? "Tilluft" : "Avtrekk", p: { kanalSystem: sys, kanalForm: form, ...(form === "rund" ? { kanalD: d } : { kanalB: b, kanalH: h }) }, bilde: { art: "vvs", form: "kanal", rund: form === "rund", farge } }));
const RORTYPER = [
  ["Spillvann Ø110", "Spillvann", 0.11, "#78716c", 6], ["Spillvann Ø75", "Spillvann", 0.075, "#78716c", 5], ["Spillvann Ø50", "Spillvann", 0.05, "#78716c", 4],
  ["Kaldt tappevann PEX 15", "Tappevann kaldt", 0.015, "#0ea5e9", 2], ["Varmt tappevann PEX 15", "Tappevann varmt", 0.015, "#ef4444", 2],
  ["Varme tur 20", "Varme tur", 0.02, "#dc2626", 2.5], ["Varme retur 20", "Varme retur", 0.02, "#2563eb", 2.5], ["Sprinkler Ø32", "Sprinkler", 0.032, "#e11d48", 3],
].map(([navn, sys, d, farge, tyk]) => ({ navn: navn as string, gruppe: String(sys).startsWith("Spill") ? "Avløp" : String(sys).startsWith("Tapp") ? "Tappevann" : String(sys).startsWith("Varme") ? "Varme" : "Brann", p: { rorSystem: sys, rorD: d }, bilde: { art: "vvs", form: "ror", farge, d: tyk } }));
const VENTILTYPER = [["Tilluft 30 m³/h", "Tilluft", 30, 0.1], ["Tilluft 60 m³/h", "Tilluft", 60, 0.125], ["Avtrekk bad 54 m³/h", "Avtrekk", 54, 0.125], ["Avtrekk kjøkken 108 m³/h", "Avtrekk", 108, 0.16]]
  .map(([navn, sys, q, d]) => ({ navn: navn as string, gruppe: sys as string, p: { ventilSystem: sys, ventilQ: q, ventilD: d }, bilde: { art: "vvs", form: "ventil", pil: sys === "Tilluft" ? "inn" : "ut", farge: sys === "Tilluft" ? "#3b82f6" : "#f59e0b" } }));
/** Dørens slagretning delt i art (slagdør, skyvedør …) og hengselside, så de kan velges hver for seg. */
const DORART: [string, string, string | null][] = [["slag", "Slagdør", "SINGLE_SWING_"], ["pendel", "Pendeldør", "DOUBLE_SWING_"], ["dobbel", "Dobbel slagdør", null], ["skyve", "Skyvedør", "SLIDING_TO_"], ["dobbelskyve", "Dobbel skyvedør", null], ["leddport", "Leddport (garasjeport)", null]];
const DORART_FAST: Record<string, string> = { dobbel: "DOUBLE_DOOR_SINGLE_SWING", dobbelskyve: "DOUBLE_DOOR_SLIDING", leddport: "ROLLINGUP" };
function dorArt(slag: string) { if (/^SINGLE_SWING/.test(slag)) return "slag"; if (/^DOUBLE_SWING_/.test(slag)) return "pendel"; if (/^SLIDING_TO/.test(slag)) return "skyve"; if (slag === "DOUBLE_DOOR_SLIDING") return "dobbelskyve"; if (slag === "ROLLINGUP") return "leddport"; return "dobbel"; }
function dorSide(slag: string): "LEFT" | "RIGHT" | null { return /LEFT$/.test(slag) ? "LEFT" : /RIGHT$/.test(slag) ? "RIGHT" : null; }
function slagAv(art: string, side: "LEFT" | "RIGHT") { const a = DORART.find((x) => x[0] === art); return a && a[2] ? a[2] + side : DORART_FAST[art] || "SINGLE_SWING_LEFT"; }
/** Velger for dørtype og hengselside – brukes både når døren plasseres og etterpå. */
function Dorslag({ slag, sett }: { slag: string; sett: (s: string) => void }) {
  const art = dorArt(slag), side = dorSide(slag);
  return <>
    <Felt tittel={t("Dørtype")}><select value={art} onChange={(e) => sett(slagAv(e.target.value, side || "LEFT"))}>{DORART.map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></Felt>
    {side && <Felt tittel={art === "skyve" ? t("Skyves mot") : t("Hengsler")}><div className="va-segment" title={t("Shift+F bytter side mens du plasserer")}>
      <button className={side === "LEFT" ? "på" : ""} onClick={() => sett(slagAv(art, "LEFT"))}>{t("Venstre")}</button>
      <button className={side === "RIGHT" ? "på" : ""} onClick={() => sett(slagAv(art, "RIGHT"))}>{t("Høyre")}</button></div></Felt>}
  </>;
}
const SLAG_SPEIL: Record<string, string> = { SINGLE_SWING_LEFT: "SINGLE_SWING_RIGHT", SINGLE_SWING_RIGHT: "SINGLE_SWING_LEFT", DOUBLE_SWING_LEFT: "DOUBLE_SWING_RIGHT", DOUBLE_SWING_RIGHT: "DOUBLE_SWING_LEFT", SLIDING_TO_LEFT: "SLIDING_TO_RIGHT", SLIDING_TO_RIGHT: "SLIDING_TO_LEFT" };
const MORPHMAT: [string, string][] = [["betong", "Betong"], ["tre", "Tre"], ["stål", "Stål"], ["glass", "Glass"], ["murstein", "Tegl"], ["stein", "Naturstein"], ["hvit", "Hvit overflate"], ["gress", "Gress"]];
const FLATETYPER = [
  ["gress", "Gress", "#6b9a4d"], ["plen_kunst", "Kunstgress", "#4d9e4d"], ["grus", "Grus", "#b3a894"], ["sand", "Sand", "#dccc9e"],
  ["asfalt", "Asfalt", "#404247"], ["heller", "Belegningsstein", "#9a8f85"], ["fjell", "Fjell i dagen", "#85857f"], ["vann", "Vann", "#4d85b8"],
].map(([art, navn, farge]) => ({ navn, gruppe: art === "vann" || art === "fjell" ? "Naturlig" : art === "asfalt" || art === "heller" ? "Harde flater" : "Myke flater", p: { art }, bilde: { art: "flate", farge, monster: art } }));
const VEGTYPER = [
  { navn: "Løvtre 8 m", gruppe: "Trær", p: { art: "lovtre", hoyde: 8, krone: 5 }, bilde: { art: "vegetasjon", form: "kule" } },
  { navn: "Bjørk 10 m", gruppe: "Trær", p: { art: "bjork", hoyde: 10, krone: 4 }, bilde: { art: "vegetasjon", form: "egg", lys: true } },
  { navn: "Gran 12 m", gruppe: "Trær", p: { art: "bartre", hoyde: 12, krone: 4.5 }, bilde: { art: "vegetasjon", form: "kjegle" } },
  { navn: "Furu 14 m", gruppe: "Trær", p: { art: "furu", hoyde: 14, krone: 5 }, bilde: { art: "vegetasjon", form: "paraply" } },
  { navn: "Frukttre 4 m", gruppe: "Trær", p: { art: "frukttre", hoyde: 4, krone: 3.5 }, bilde: { art: "vegetasjon", form: "kule", lav: true } },
  { navn: "Busk 1,2 m", gruppe: "Busker og hekk", p: { art: "busk", hoyde: 1.2, krone: 1.5 }, bilde: { art: "vegetasjon", form: "busk" } },
  { navn: "Hekk 1,4 m", gruppe: "Busker og hekk", p: { art: "hekk", hoyde: 1.4, krone: 0.7 }, bilde: { art: "vegetasjon", form: "hekk" } },
];
const VVS_SYSTEMER = ["Tilluft", "Avtrekk", "Kaldtvann", "Varmtvann", "Spillvann", "Varme tur", "Varme retur", "Sprinkler"];
const ELSYMBOLER = ["stikkontakt", "dobbel stikkontakt", "datauttak", "bryter", "dimmer", "lampe", "spot", "røykvarsler", "koblingsboks", "tavle"];
/** Lagrede innstillinger for grensesnittet (bredder, størrelse) – per maskin, ikke i prosjektfila. */
const lesUi = (k: string, std: number) => { try { const v = parseFloat(localStorage.getItem("va.ui." + k) || ""); return Number.isFinite(v) ? v : std; } catch { return std; } };
const skrivUi = (k: string, v: number) => { try { localStorage.setItem("va.ui." + k, String(v)); } catch { /* lagring ikke tilgjengelig */ } };
/** Startstørrelse: på store skjermer uten skalering i operativsystemet blir alt for smått på 100 %. */
function startZoom() {
  const lagret = lesUi("zoom", 0); if (lagret) return lagret;
  const dpr = window.devicePixelRatio || 1; const bredde = window.screen.width * dpr;
  return dpr < 1.2 && bredde >= 2400 ? 1.25 : 1;
}
const Ikon = ({ d }: { d: string }) => (
  <svg viewBox="0 0 24 24" style={{ width: "var(--va-ikon, 18px)", height: "var(--va-ikon, 18px)" }} fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d={d} /></svg>
);

/** Lengdefelt: millimeter i metriske prosjekter, fot og tommer (12'-6") i imperiale. Verdien er alltid i meter. */
function Lengde({ verdi, sett, steg = 10, plassholder, vedSlipp = false }: { verdi: number | null | undefined; sett: (m: number) => void; steg?: number; plassholder?: string; vedSlipp?: boolean }) {
  const [tekst, settTekst] = useState<string | null>(null);
  // vedSlipp: verdien brukes først når feltet forlates (for felt som bygger delen på nytt)
  if (!imperialNaa() && vedSlipp) return <><input type="number" step={steg} placeholder={plassholder} value={tekst ?? (verdi == null ? "" : Math.round(verdi * 1000))} onChange={(e) => settTekst(e.target.value)}
    onBlur={() => { if (tekst != null && tekst !== "") sett((parseFloat(tekst) || 0) / 1000); settTekst(null); }} onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} /><i>mm</i></>;
  if (!imperialNaa()) return <><input type="number" step={steg} placeholder={plassholder} value={verdi == null ? "" : Math.round(verdi * 1000)} onChange={(e) => sett((parseFloat(e.target.value) || 0) / 1000)} /><i>mm</i></>;
  const vis = tekst ?? (verdi == null ? "" : visLengde(verdi));
  const bruk = () => { if (tekst == null) return; const m = tolkLengde(tekst); if (Number.isFinite(m)) sett(m); settTekst(null); };
  return <input className="va-lengde" value={vis} placeholder={plassholder} onChange={(e) => settTekst(e.target.value)} onBlur={bruk} onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} title={t("Skriv f.eks. 12'6\" eller 8' eller 30\"")} />;
}

/** Dra-kant mellom paneler: endrer bredden mens man drar, og lagrer den. */
function DraKant({ side, bredde, sett, min, maks }: { side: "venstre" | "hoyre"; bredde: number; sett: (b: number) => void; min: number; maks: number }) {
  return <div className={`va-drakant ${side}`} title={t("Dra for å endre bredden. Dobbeltklikk for standard.")}
    style={side === "venstre" ? { left: bredde - 3 } : { right: bredde - 3 }}
    onDoubleClick={() => sett(side === "venstre" ? 84 : 300)}
    onPointerDown={(e) => {
      e.preventDefault(); const x0 = e.clientX, b0 = bredde; const el = e.currentTarget; try { el.setPointerCapture(e.pointerId); } catch { /* ingen aktiv peker */ } el.classList.add("aktiv");
      const flytt = (m: PointerEvent) => { const d = side === "venstre" ? m.clientX - x0 : x0 - m.clientX; sett(Math.round(Math.min(maks, Math.max(min, b0 + d)))); };
      // slippes musen utenfor vinduet eller fanges pekeren av noe annet, skal kanten likevel slutte å lyse
      const slipp = () => {
        el.removeEventListener("pointermove", flytt); el.removeEventListener("pointerup", slipp); el.removeEventListener("pointercancel", slipp); el.removeEventListener("lostpointercapture", slipp);
        window.removeEventListener("blur", slipp); el.classList.remove("aktiv"); window.dispatchEvent(new Event("resize"));
      };
      el.addEventListener("pointermove", flytt); el.addEventListener("pointerup", slipp); el.addEventListener("pointercancel", slipp); el.addEventListener("lostpointercapture", slipp); window.addEventListener("blur", slipp);
    }} />;
}

export default function App() {
  const flateRef = useRef<HTMLDivElement>(null);
  const tf = useRef<Tegneflate | null>(null);
  const [, settOmtegn] = useState(0);
  const [status, settStatus] = useState<Status | null>(null);
  const [motorInfo, settMotorInfo] = useState<string>("");
  const [melding, settMelding] = useState<string>(t("Starter tegnemotoren …"));
  const [feil, settFeil] = useState<string>("");
  const feilInfo = useRef<FeilInfo>(null);
  const [veilHint, settVeilHint] = useState<Hint[]>([]);
  const [skjulteHint, settSkjulteHint] = useState<Set<string>>(new Set());
  const [modus, settModus] = useState<"plan" | "3d" | "tegning" | "lister" | "kontroll" | "render">("plan");
  const [snittboks, settSnittboks] = useState(false);
  // «Mer»: Design og Dokumentasjon åpne, tilleggsgruppene foldet sammen til de åpnes
  const [oppsett, settOppsettS] = useState<"verktoykasse" | "band">(() => { try { return (localStorage.getItem("va.ui.oppsett") as any) || "verktoykasse"; } catch { return "verktoykasse"; } });
  const [oppsettValgt, settOppsettValgt] = useState(() => { try { return !!localStorage.getItem("va.ui.oppsett"); } catch { return true; } });
  const settOppsett = (o: "verktoykasse" | "band") => { settOppsettS(o); settOppsettValgt(true); try { localStorage.setItem("va.ui.oppsett", o); } catch { /* ok */ } };
  const oppsettRef = useRef(oppsett); oppsettRef.current = oppsett;
  const toBokstav = useRef({ tegn: "", tid: 0 });
  const [bandFane, settBandFane] = useState("ark");
  const bandForrige = useRef("ark");
  const [paletter, settPaletter] = useState<Record<string, boolean>>(() => { try { return { verktoy: true, info: true, navigator: true, egenskaper: true, ...JSON.parse(localStorage.getItem("va.ui.paletter") || "{}") }; } catch { return { verktoy: true, info: true, navigator: true, egenskaper: true }; } });
  const vekslPalett = (k: string, v?: boolean) => settPaletter((p) => { const n = { ...p, [k]: v ?? !p[k] }; try { localStorage.setItem("va.ui.paletter", JSON.stringify(n)); } catch { /* ok */ } return n; });
  const [lukkedeKat, settLukkedeKat] = useState<string[]>(() => { try { const v = localStorage.getItem("va.ui.lukkedeKat2"); return v ? JSON.parse(v) : ["byggdeler", "trevirke", "takfasade", "interior", "lark", "uu", "tekn", "annet"]; } catch { return []; } });
  const vekslKat = (k: string) => settLukkedeKat((l) => { const n = l.includes(k) ? l.filter((x) => x !== k) : [...l, k]; try { localStorage.setItem("va.ui.lukkedeKat2", JSON.stringify(n)); } catch { /* ok */ } return n; });
  const [vtyper, settVtyper] = useState<Record<string, any[]>>({});
  const [typebeh, settTypebeh] = useState<string | null>(null);
  const [typebehStart, settTypebehStart] = useState<string | null>(null);
  const [elementDlg, settElementDlg] = useState(false);
  const [rammeverk, settRammeverk] = useState<{ auto: boolean; vis2d: boolean }>({ auto: true, vis2d: false });
  useEffect(() => { const h = (e: Event) => settMelding(String((e as CustomEvent).detail || "")); window.addEventListener("va-melding", h); return () => window.removeEventListener("va-melding", h); }, []);
  const [elInnst, settElInnst] = useState(false);
  const [solPanel, settSolPanel] = useState(false);
  const altNede = useRef(false); const gruppeUtvider = useRef(false);
  useEffect(() => { const ned = (e: KeyboardEvent | PointerEvent) => { altNede.current = e.altKey; }; window.addEventListener("keydown", ned); window.addEventListener("keyup", ned); window.addEventListener("pointerdown", ned, true); return () => { window.removeEventListener("keydown", ned); window.removeEventListener("keyup", ned); window.removeEventListener("pointerdown", ned, true); }; }, []);
  const [verktoyStil, settVerktoyStil] = useState<string>(() => { try { return localStorage.getItem("va.verktoystil") || "liste"; } catch { return "liste"; } });
  const [verktoyB, settVerktoyB0] = useState(() => { const b = lesUi("verktoy", 168); try { return (localStorage.getItem("va.verktoystil") || "liste") === "liste" && b < 140 ? 168 : b; } catch { return b; } });
  const [sideB, settSideB0] = useState(() => lesUi("side", 300));
  const [uiZoom, settUiZoom0] = useState(1);
  const settVerktoyB = (b: number) => { settVerktoyB0(b); skrivUi("verktoy", b); };
  const settSideB = (b: number) => { settSideB0(b); skrivUi("side", b); };
  const settUiZoom = (z: number) => { const f = (window.vidde as any).settZoom?.(z) ?? z; settUiZoom0(f); skrivUi("zoom", f); setTimeout(() => window.dispatchEvent(new Event("resize")), 50); };
  useEffect(() => { const r = document.documentElement.style; r.setProperty("--va-verktoy-b", verktoyB + "px"); r.setProperty("--va-side-b", sideB + "px"); }, [verktoyB, sideB]);
  useEffect(() => { const z = startZoom(); const f = (window.vidde as any).settZoom?.(z) ?? 1; settUiZoom0(f); }, []);
  const [tekstDialog, settTekstDialog] = useState<{ art: "tekst" | "snitt" | "sky" | "fasade"; punkter: [number, number][]; verdi: string } | null>(null);
  const [etasjeId, settEtasjeId] = useState<string | null>(null);
  const [verktoy, settVerktoy] = useState<Verktoy>("velg");
  const [valgt, settValgt] = useState<string[]>([]);
  const [egenskaper, settEgenskaper] = useState<Egenskaper | null>(null);
  const [koord, settKoord] = useState<[number, number]>([0, 0]);
  const [buffer, settBuffer] = useState("");
  const [mork, settMork] = useState(true);
  const [rutenett, settRutenett] = useState(false);
  const [param, settParam] = useState({
    veggType: "", dekkeType: "", dorType: "", vinduType: "", hoyde: 0, dorB: 1.0, dorH: 2.1, vinduB: 1.2, vinduH: 1.2, brystning: 0.9, slag: "SINGLE_SWING_LEFT",
    taktype: "saltak", takvinkel: 30, taktykkelse: 0.3, utstikk: 0.5,
    bjBue: "ekte", bjSeg: 6, linjeForm: "polylinje",
    veggHelning: "loddrett", veggVinkel: 10, veggVinkel2: 5,
    fallMedDusj: true, fallDusjF: 50, fallRomF: 100, fallSlukT: 10,
    veggProfil: "", bjKompleks: "", soKompleks: "", bildeData: "", bildeNavn: "", bildeAspekt: 1,
    morphH: 1000, morphUk: 0, morphMat: "betong", skallArt: "tonne", skallPil: 1500, skallT: 250, skallFot: 0,
    vegArt: "lovtre", vegH: 0, vegK: 0, flateArt: "gress", flatePlan: false, flateH: 0,
    lArt: "kantstein", kantArt: "granitt", murArt: "betong", murH: 1.0, murFast: false, murTopp: 0, murT: 0, gjerdeArt: "staket", gjerdeH: 1.2,
    arkType: "saltak", arkB: 2400, arkH: 1600, arkVinkel: "" as string, arkUtstikk: 300, arkVindu: true,
    utForm: "rektangel", utB: 200, utH: 200, utUk: 1200, utNisje: false, utDybde: 100, utSide: "inne",
    soyleForm: "rektangel", soyleB: 0.2, soyleD: 0.2, soyleMat: "betong",
    bjelkeB: 0.115, bjelkeH: 0.36, bjelkeMat: "tre",
    bjSystem: "Limtre GL30c", bjDim: "115×360", bjPos: "overkant", bjOk: "", bjSk: "", bjBaer: true, bjUte: false,
    soSystem: "Betong rektangulær", soDim: "300×300", soH: "", soVinkel: "0", soBaer: true, soUte: false,
    etikettInnhold: "oppbygging", etikettKode: "", rampeB: 1.2, rampeH: 0, rampeHand: true, tvB: 780, tvL: 1180, detaljNr: "D1", detaljNavn: "", detaljSkala: 10, koteFast: false, koteVerdi: "0", aPlass: "utvendig", aBrann: "", aLyd: "", aU: "", aTilg: true, vFelt: "SINGLE_PANEL", vForm: "rett", sjaktTil: "", tekstStil: "Standard", inFront: "Hvit", inBenk: "Laminat grå", inHandtak: "Bøyle", gaSkyve: false, gaH: 2100, linjeType: "Heltrukken", linjeTykk: 0, dSidefelt: 0, dSidefeltSide: "venstre", cpH: 2400, cpTak: "pult", kjOppvask: true, kjKomfyr: true, kjOverskap: true, balT: 200, balSenk: 20, balH: 1000, balFyll: "glass", pipeForm: "rektangel", pipeB: 600, pipeD: 600, pipeLop: 200, pipeOver: 800, pipeMat: "tegl", vApning: "Sidehengslet", vSprosser: "", bjForm: "rett", naboNavn: "Nabobygg", naboH: "", himlingH: 2.4, himlingMat: "Gips på stålprofiler (nedforet)", himlingHeng: "", terrengZ: 0,
    trappB: 1.0, trappForm: "rett" as "rett" | "L" | "U" | "spiral", spiralR: 1.0, spiralMotKlokka: true, trappVende: 0, rekkverkH: 1.0, rekkverkFyll: "spiler", rekkverkMat: "stål", trappMat: "tre", glassProfil: 0.06, glassDybde: 0.15,
    typeNavn: {} as Record<string, string>, takTypeId: "", romNavn: "Rom", romModus: "finn", romNr: "", romKat: "OPP", romMetode: "innerkant", romTopp: true, romH: 2.4,
    romStempel: ["nummer", "navn", "areal"] as string[], romGulv: "", romVegg: "", romHimling: "", objekt: "", objektVinkel: 0,
    elSymbol: "stikkontakt", elHoyde: 0, kurs: "", kabelArt: "kabel", kabelH: 2.3, kabelTillegg: 0,
    kanalSystem: "Tilluft", kanalForm: "rund", kanalD: 0.16, kanalB: 0.3, kanalH: 0.2, kanalZ: 2.6,
    rorSystem: "Kaldtvann", rorD: 0.022, rorZ: 0.3, ventilSystem: "Tilluft", ventilQ: 50, ventilD: 0.125,
    veggRef: "ute", tegnemaate: "kjede", glassRute: 1.2, glassLosholt: 2.1, soneType: "snusirkel", soneVinkel: 0, hjelpAvstand: 0, skravur: "Betong", skravurAreal: false, nordVinkel: 0, kopiAntall: 1, stigeArt: "ror", stigeSystem: "Spillvann", stigeForm: "rund", stigeD: 0.11, stigeB: 0.3, stigeH: 0.2, stigeTil: "", parkB: 2500, parkL: 5000, parkHc: 0, parkHcB: 4500, parkSide: 1, malMat: "Maling", malFarge: "#c8b89a", malViske: false,
  });
  const [faner, settFaner] = useState<Fane[]>([]);
  const [kontekstArk, settKontekstArk] = useState<{ id: string; navn: string; x: number; y: number } | null>(null);
  const [aktivFane, settAktivFane] = useState("");
  const [favoritter, settFavoritter] = useState<Record<string, Favoritt[]>>({});
  const [tegningsListe, settTegningsListe] = useState<{ id: string; navn: string; type: string }[]>([]);
  const [startTegning, settStartTegning] = useState<string | null>(null);
  const [innstillinger, settInnstillinger] = useState(false);
  const [lagKomb, settLagKomb] = useState("alle");
  const [plan2d, settPlan2d] = useState(true);
  const [bareKjerne, settBareKjerne] = useState(false); // delvis visning av konstruksjon i planen
  // meldinger forsvinner av seg selv etter en stund (ikke «Starter …»/«Laster …» mens motoren jobber)
  useEffect(() => { if (!melding || melding.endsWith("…")) return; const id = setTimeout(() => settMelding(""), 7000); return () => clearTimeout(id); }, [melding]);
  const [geoTeller, settGeoTeller] = useState(0);
  const [kontekst, settKontekst] = useState<null | { x: number; y: number; id: string | null }>(null);
  const [taster, settTaster] = useState(false);
  const [bok, settBok] = useState<{ sok?: string; verktoy?: string; id?: string } | null>(null);
  useEffect(() => { const h = (e: Event) => settBok((e as CustomEvent).detail || {}); window.addEventListener("va-bruksanvisning", h); return () => window.removeEventListener("va-bruksanvisning", h); }, []);
  const [omDialog, settOmDialog] = useState(false);
  const [prosjektDialog, settProsjektDialog] = useState(false);
  const [bmatDialog, settBmatDialog] = useState(false);
  const [lagDialog, settLagDialog] = useState(false);
  const [beDialog, settBeDialog] = useState(false);
  const [grafDialog, settGrafDialog] = useState(false);
  const [sporsmal, settSporsmal] = useState<Sporsmal | null>(null);
  const [tstDlg, settTstDlg] = useState(false);
  const [ltDlg, settLtDlg] = useState(false);
  const [ftDlg, settFtDlg] = useState(false);
  const [fylltypeNavn, settFylltypeNavn] = useState<string[]>(["Betong", "Tre", "Mur", "Terreng", "Fliser", "Kryss"]);
  useEffect(() => { motor("fylltyper").then((r: any) => r?.typer && settFylltypeNavn(r.typer.map((x: any) => x.navn))).catch(() => {}); }, [status?.sti, ftDlg]); // eslint-disable-line react-hooks/exhaustive-deps
  const [attrDlg, settAttrDlg] = useState<string | null>(null);
  const [altDlg, settAltDlg] = useState(false);
  const [finnDialog, settFinnDialog] = useState(false);
  const [visninger, settVisninger] = useState<any[]>([]);
  const brukLag = (l: { navn: string; synlig: boolean; last: boolean }[]) => tf.current?.settLagTilstand(l.filter((x) => !x.synlig).map((x) => x.navn), l.filter((x) => x.last).map((x) => x.navn));
  const [importDialog, settImportDialog] = useState<null | { sti?: string | null }>(null);
  const [modulDialog, settModulDialog] = useState(false);
  const [etasjeDialog, settEtasjeDialog] = useState(false);
  const [mittBibl, settMittBibl] = useState<any[]>([]);
  const forslagImport = useRef<ImportValg | null>(null);
  const [forskyv, settForskyv] = useState<null | { ids: string[]; avstand: string; kopi: boolean }>(null);
  const [multi, settMulti] = useState<null | { ids: string[]; art: "rekke" | "polar"; antall: string; dx: string; dy: string; vinkel: string; cx: string; cy: string; fordel: boolean }>(null);
  const aapneMultiRef = useRef<(ids: string[]) => void>(() => {});
  const aapneMulti = (ids: string[]) => { const c = tf.current?.kontekstPunkt || tf.current?.valgtSenter() || [0, 0]; settMulti({ ids, art: "rekke", antall: "3", dx: "1200", dy: "0", vinkel: "90", cx: String(Math.round(c[0] * 1000)), cy: String(Math.round(c[1] * 1000)), fordel: false }); };
  aapneMultiRef.current = aapneMulti;
  const valgteIdsA = () => (tf.current ? [...tf.current.valgt].filter((i) => !i.startsWith("ref:")) : []);
  const [malDlg, settMalDlg] = useState(false);
  const [faseDlg, settFaseDlg] = useState(false);
  const [geoDlg, settGeoDlg] = useState(false);
  const [kvalDlg, settKvalDlg] = useState(false);
  const [hkDlg, settHkDlg] = useState(false);
  const [statikkDlg, settStatikkDlg] = useState(false);
  const [signDlg, settSignDlg] = useState(false);
  const [kontoDlg, settKontoDlg] = useState(false);
  const [konto, settKonto] = useState<KontoStatus | null>(null);
  useEffect(() => {
    const kt = (window.vidde as any).konto;
    if (!kt) { settKonto({ status: "midlertidig", paakrevd: false }); return; }
    void kt.hent().then((s: KontoStatus) => { settKonto(s); if (s.konto) void kt.forny(false).then(settKonto); });
    const iv = setInterval(() => void kt.forny(false).then(settKonto), 3600 * 1000);
    return () => clearInterval(iv);
  }, []);
  const [geo, settGeo] = useState<any>(null);
  const [faseInfo, settFaseInfo] = useState<any>(null);
  const [fase3d, settFase3d] = useState("");
  const brukVisningRef = useRef<(v: any) => Promise<void>>(async () => {});
  const lagreVisningRef = useRef<() => void>(() => {});
  const hevRef = useRef<() => void>(() => {});
  hevRef.current = () => { const ids = valgteIdsA(); if (!ids.length) return;
    settSporsmal({ tittel: t("Hev"), tekst: t("Hvor mye skal de valgte delene heves (mm)? Negativ verdi senker."), verdi: "0", ok: async (sv: string) => {
      const dz = parseFloat(sv.replace(",", ".")) / 1000; if (!dz) return; await kjor("flytt", { ids, dx: 0, dy: 0, dz }); } }); };
  const endreStorrelseRef = useRef<() => void>(() => {});
  endreStorrelseRef.current = () => { const ids = valgteIdsA(); if (!ids.length) return;
    settSporsmal({ tittel: t("Endre størrelse"), tekst: t("Faktor eller prosent (1,5 eller 150 %). Vegger beholder tykkelsen, dører og vinduer beholder størrelsen og flyttes med. Skaleres fra nederste venstre hjørne av utvalget."), verdi: "100 %", ok: async (sv: string) => {
      const txt = sv.replace(",", ".").trim(); let f = parseFloat(txt); if (txt.endsWith("%")) f = f / 100;
      if (!(f > 0)) { settFeil(t("Skriv en faktor, f.eks. 1,5 eller 150 %")); return; }
      await kjor("skaler", { ids, faktor: f }); } }); };
  const [nokkelDialog, settNokkelDialog] = useState(false);
  const [nokler, settNokler] = useState<{ kode: string; tekst: string }[]>([]);
  const noklerRef = useRef(nokler); noklerRef.current = nokler;
  const [bjh, settBjh] = useState<null | { id: string; form: string; d: string; b: string; h: string; avst: string; senter: string }>(null);
  const [hjv, settHjv] = useState<null | { ids: string[]; b1: string; b2: string; h: string; br: string; plass: string }>(null);
  const [soknadDialog, settSoknadDialog] = useState(false);
  const [eksportDialog, settEksportDialog] = useState(false);
  const [larkDlg, settLarkDlg] = useState<string | null>(null);
  const [sjekkDlg, settSjekkDlg] = useState<{ auto: any[]; manuelt: any[]; valg: string[]; rettet?: Record<string, any>; opptatt?: boolean } | null>(null);
  useEffect(() => { if (status) void motor("georeferanse").then(settGeo).catch(() => {}); }, [status?.kanAngre, status?.sti]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (status) void motor("faser").then(settFaseInfo).catch(() => {}); }, [status?.antall, status?.kanAngre, status?.sti]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { const h = () => { void lastHele(); }; window.addEventListener("va-last-hele", h); return () => window.removeEventListener("va-last-hele", h); }); // eslint-disable-line react-hooks/exhaustive-deps
  const aapneSjekk = async () => { try { settMelding(t("Sjekker modellen …")); const r = await motor("ifcSjekk", {}); settMelding(""); settSjekkDlg({ ...r, valg: r.auto.map((x: any) => x.id) }); } catch (e) { settMelding(""); settFeil(String((e as Error).message)); } };
  const [konvDlg, settKonvDlg] = useState<{ sti: string; analyse: any; rapport?: any; opptatt?: boolean } | null>(null);
  const [etasjeDialog2, settEtasjeDialog2] = useState(false);
  const [nyttDialog, settNyttDialog] = useState(false);
  const [automaalDialog, settAutomaalDialog] = useState(false);
  const maalMal = useRef<{ id: string; fjern: boolean } | null>(null);
  const [aktivVariant, settAktivVariant] = useState<string | null>(null);
  useEffect(() => { if (aktivVariant) { const p = PALETT.flatMap((k) => k.poster).find((x) => typeof x !== "string" && x.id === aktivVariant) as any; if (!p || p.base !== verktoy) settAktivVariant(null); } }, [verktoy]);
  /** Klikk på en post i verktøykassa: verktøy, verktøy med forhåndsvalg, eller en handling på det som er valgt. */
  useEffect(() => { if (oppsett !== "band") return;
    if (valgt.length && bandFane !== "endre") { bandForrige.current = bandFane; settBandFane("endre"); }
    else if (!valgt.length && bandFane === "endre") settBandFane(bandForrige.current === "endre" ? "ark" : bandForrige.current); }, [valgt.length, oppsett]);
  const postAv = (id: string): Palettpost | null => { for (const k of PALETT) for (const p of k.poster) { if ((typeof p === "string" ? p : p.id) === id) return p; } return VERKTOY.some((v) => v.id === id) ? id : null; };
  const bandHandling = (h: string) => {
    const ids = tf.current ? [...tf.current.valgt].filter((i) => !i.startsWith("ref:")) : [];
    if (h === "plan" || h === "3d" || h === "tegning" || h === "lister" || h === "kontroll" || h === "render") { settModus(h as any); return; }
    if (h === "hev") hevRef.current(); else if (h === "storrelse") endreStorrelseRef.current();
    else if (h === "multi") { if (ids.length) aapneMulti(ids); } else if (h === "slett") kommando("slett");
    else if (h === "tilpass") tf.current?.tilpass(); else if (h === "modellvisning") settMvoDialog(true);
    else if (h === "forskyv") { if (ids.length) settForskyv({ ids, avstand: "100", kopi: false }); }
    else if (h === "grupper") { if (ids.length > 1) void kjor("grupper", { ids }); } else if (h === "opphev") { if (ids.length) void kjor("opphevGruppe", { ids }); }
    else if (h === "3dvalgt") { settModus("3d"); if (ids.length) setTimeout(() => tf.current?.snittboksRundtValgte(), 50); }
  };
  const bandRef = useRef<{ postAv: typeof postAv; bandHandling: typeof bandHandling; brukPalett: (p: Palettpost) => void }>({ postAv, bandHandling, brukPalett: () => {} });
  const brukPalett = async (p: Palettpost) => {
    if (typeof p === "string") { settAktivVariant(null); if (p === "maal3d") settModus("3d"); else if (modus !== "plan" && modus !== "3d") settModus("plan"); settVerktoy(p as Verktoy); return; }
    if (p.base) {
      if (p.param) settParam((x) => ({ ...x, ...(p.param as any) }));
      if (modus !== "plan" && modus !== "3d") settModus("plan");
      settVerktoy(p.base as Verktoy); settAktivVariant(p.id); if (p.tips) settMelding(t(p.tips)); return;
    }
    const h = p.handling || ""; const ids = [...valgt];
    const klasser = await Promise.all(ids.map(async (id) => { try { return (await motor("egenskaper", { id })).klasse as string; } catch { return ""; } }));
    const av = (k: RegExp) => ids.filter((_, i) => k.test(klasser[i] || ""));
    const tak = av(/IfcRoof/)[0];
    const trengTak = () => { if (!tak) settMelding(t("Velg taket først, og trykk så på {0} igjen.", t(p.navn))); return !!tak; };
    try {
      if (h === "vindski" || h === "forkantbord") { if (!trengTak()) return; const e = await motor("egenskaper", { id: tak }); const kb = e.kantbord || {};
        await kjor("kantbord", { id: tak, forkant: h === "forkantbord" ? true : !!kb.forkant, vindski: h === "vindski" ? true : !!kb.vindski }); settMelding(t("{0} er lagt på. Bredde og tykkelse endres i egenskapene til taket.", t(p.navn))); }
      else if (h === "snofanger") { if (!trengTak()) return; const r = await kjor("snofangere", { id: tak }); if (r) settMelding(t("Snøfangere langs takfoten: {0} m, {1} konsoller.", String(r.lengde).replace(".", ","), r.konsoller)); }
      else if (h === "stigetrinn") { if (!trengTak()) return; const r = await kjor("stigetrinn", { id: tak }); if (r) settMelding(t("{0} stigetrinn opp til pipa{1}.", r.trinn, r.plattform ? t(" med plattform") : "")); }
      else if (h === "masseberegning" || h === "landskapsliste" || h === "mua" || h === "fallanalyse" || h === "byggegrop") { settLarkDlg(h); return; }
      else if (h === "kassebord") { if (!trengTak()) return; const r = await kjor("kassebord", { id: tak }); if (r) settMelding(t("Gesims/kassebord under utstikket: {0} m².", String(r.areal).replace(".", ","))); }
      else if (h === "takrenner") { if (!trengTak()) return; await kjor("takrenner", { id: tak }); }
      else if (h === "torvlist") { if (!trengTak()) return; const r = await kjor("torvlist", { id: tak }); if (r) settMelding(t("Torvlist langs takfoten: {0} m, {1} kroker.", String(r.lengde).replace(".", ","), r.kroker)); }
      else if (h === "takstoler") { if (!trengTak()) return; const r = await kjor("takstoler", { id: tak }); if (r) settMelding(t("{0} takstoler, {1} lm. Takstolene dimensjoneres av leverandøren.", r.takstoler, String(r.lopemeter).replace(".", ","))); }
      else if (h === "lekter") { if (!trengTak()) return; const r = await kjor("lekter", { id: tak }); if (r) settMelding(t("{0} sløyfer og {1} lekter, {2} lm.", r.sloyfer, r.lekter, String(r.lopemeter).replace(".", ","))); }
      else if (h === "sperrer") { if (!trengTak()) return; const r = await kjor("sperrer", { id: tak }); if (r) settMelding(t("{0} sperrer og {1} vekslinger, {2} lm.", r.sperrer, r.vekslinger, String(r.lopemeter).replace(".", ","))); }
      else if (h === "bjelkelag") { const dk = av(/IfcSlab/); if (!dk.length) { settMelding(t("Velg dekkene først, og trykk så på {0} igjen.", t(p.navn))); return; }
        for (const id of dk) { const r = await kjor("bjelkelag", { id }); if (r) settMelding(t("{0} bjelker og {1} vekslinger, {2} lm.", r.bjelker, r.vekslinger, String(r.lopemeter).replace(".", ","))); } }
      else if (h === "stenderverk") { const v = av(/IfcWall/); if (!v.length) { settMelding(t("Velg veggene først, og trykk så på {0} igjen.", t(p.navn))); return; }
        const r = await kjor("stenderverk", { ids: v }); if (r) settMelding(t("Stenderverk lagt inn i {0} vegger. Det følger veggen, dørene og vinduene når de endres.", r.vegger)); }
      else if (h === "paneltype") { const v = av(/IfcWall/); if (!v.length) { settMelding(t("Velg veggene først, og trykk så på {0} igjen.", t(p.navn))); return; }
        const r = await motor("paneltyper", {}); const typer = (r.typer || []) as { id: string; navn: string }[];
        settSporsmal({ tittel: t("Paneltype"), tekst: t("Skriv nummeret: {0}", typer.map((x, i) => `${i + 1} ${t(x.navn)}`).join(" · ")), verdi: "1", ok: async (svar: string) => { const x = typer[parseInt(svar, 10) - 1]; if (x) await kjor("settPaneltype", { ids: v, type: x.id }); } }); }
      else if (h === "gulvdekke") { const dk = av(/IfcSlab/); if (!dk.length) { settMelding(t("Velg dekkene først, og trykk så på {0} igjen.", t(p.navn))); return; }
        const r = await motor("gulvtyper", {}); const typer = (r.typer || []) as { navn: string }[];
        settSporsmal({ tittel: t("Gulv på dekke"), tekst: t("Skriv nummeret: {0}", typer.map((x, i) => `${i + 1} ${t(x.navn)}`).join(" · ")), verdi: "1", ok: async (svar: string) => { const x = typer[parseInt(svar, 10) - 1]; if (x) await kjor("gulvPaaDekke", { ids: dk, gulv: x.navn }); } }); }
      else if (h === "omramming") { const a = av(/IfcDoor|IfcWindow/); if (!a.length) { settMelding(t("Velg dørene og vinduene først, og trykk så på {0} igjen.", t(p.navn))); return; } for (const id of a) await kjor("endreAapning", { id, omramming: 0.098 }); }
      else if (h === "statikk") settStatikkDlg(true);
      else if (h === "signering") settSignDlg(true);
      else if (h === "mellombjelker") { const b = av(/IfcBeam|IfcMember/); if (b.length < 2) { settMelding(t("Velg minst to bjelker først, og trykk så på {0} igjen.", t(p.navn))); return; }
        settSporsmal({ tittel: t("Plater mellom bjelker"), tekst: t("1 = plate oppe (22 mm), 2 = plate nede, 3 = kubbing 48 mm c/c 600"), verdi: "1", ok: async (svar: string) => {
          const n = svar.trim(); const r = await kjor("mellomBjelker", n === "3" ? { ids: b, art: "kubbing", tykkelse: 0.048, cc: 0.6 } : { ids: b, art: "plate", plassering: n === "2" ? "bunn" : "topp", tykkelse: 0.022 });
          if (r) settMelding(t("{0} deler i {1} felt.", r.antall, r.felt)); } }); }
      else if (h === "hjornevindu") { const v = av(/IfcWall/); if (v.length !== 2) { settMelding(t("Velg de to veggene som møtes i hjørnet, og trykk så på {0} igjen.", t(p.navn))); return; } settHjv({ ids: v, b1: "1500", b2: "1500", h: "1400", br: "800", plass: "senter" }); }
      else if (h === "automaal") { if (modus !== "plan") settModus("plan"); settAutomaalDialog(true); }
      else if (h === "aksesystem") settAksDialog(true);
      else if (h === "plassersnu") { const r = await kjor("plasserSnusirkler", {}); if (r) settMelding((r.plassert ? t("{0} snusirkler er plassert i bad og WC.", r.plassert) : t("Ingen nye snusirkler å plassere.")) + (r.uten ? " " + t("Får ikke plass i: {0}.", (r.mangler || []).join(", ")) : "")); }
      else if (h === "sjekksoner") { const r = await motor("sjekkSoner", {}); const alle = (r?.soner || []) as any[]; const feil = alle.filter((x) => !x.ok);
        settMelding(!alle.length ? t("Det er ingen tilgjengelighetssoner ennå. Tegn en snusirkel eller plass ved WC først.") : feil.length ? t("{0} soner er ikke frie.", feil.length) : t("Alle tilgjengelighetssonene er frie."));
        if (feil.length) tf.current?.settValgt(feil.flatMap((x) => [x.id, ...x.hinder.map((h: any) => h.id)])); }
      else if (h.startsWith("uu:")) { const kode = h.slice(3); const r = await motor("regelkontroll", {}); const f = ((r?.funn || []) as any[]).filter((x) => x.id === kode);
        if (!f.length) settMelding(t("{0}: ingen avvik ({1}).", t(p.navn), r?.regelsett || "")); else { settMelding(f.map((x) => feilTekst(x.tekst).tekst).join(" · ")); tf.current?.settValgt(f.flatMap((x) => x.ids)); } }
    } catch (e) { settFeil(String((e as Error).message)); }
  };
  useEffect(() => { const f = (e: Event) => { maalMal.current = (e as CustomEvent).detail; settModus("plan"); settVerktoy("maalpunkt" as any); }; window.addEventListener("va-maalpunkt", f); return () => window.removeEventListener("va-maalpunkt", f); }, []);
  const [hjkDialog, settHjkDialog] = useState(false);
  const [kommandoSok, settKommandoSok] = useState(false);
  const [bolsk, settBolsk] = useState(false);
  const [aksDialog, settAksDialog] = useState(false);
  // bilde i tegningen: leses og skaleres ned (maks 1600 px) før det lagres i prosjektet
  const velgBilde = () => {
    const inp = document.createElement("input"); inp.type = "file"; inp.accept = "image/png,image/jpeg,image/webp,image/svg+xml";
    inp.onchange = () => {
      const fil = inp.files?.[0]; if (!fil) return;
      const les = new FileReader();
      les.onload = () => {
        const url = String(les.result); const img = new Image();
        img.onload = () => {
          const k = Math.min(1, 1600 / Math.max(img.width, img.height)); const c = document.createElement("canvas");
          c.width = Math.max(1, Math.round(img.width * k)); c.height = Math.max(1, Math.round(img.height * k));
          const g = c.getContext("2d")!; g.drawImage(img, 0, 0, c.width, c.height);
          const data = fil.type === "image/png" || fil.type === "image/svg+xml" ? c.toDataURL("image/png") : c.toDataURL("image/jpeg", 0.85);
          settParam((p) => ({ ...p, bildeData: data, bildeNavn: fil.name, bildeAspekt: img.width / img.height }));
          if (tf.current) tf.current.bildeAspekt = img.width / img.height;
        };
        img.onerror = () => settFeil(t("Bildet kunne ikke leses. Bruk PNG, JPG eller WebP."));
        img.src = url;
      };
      les.readAsDataURL(fil);
    };
    inp.click();
  };
  useEffect(() => { if (verktoy === "bilde") { if (tf.current) tf.current.bildeAspekt = param.bildeAspekt || 1; if (!param.bildeData) velgBilde(); } }, [verktoy]);
  useEffect(() => { if (tf.current) tf.current.fallDusj = !!param.fallMedDusj; }, [param.fallMedDusj]);
  const [skyggeDlg, settSkyggeDlg] = useState(false);
  const [egbeh, settEgbeh] = useState(false);
  const [profbeh, settProfbeh] = useState(false);
  const [kompProf, settKompProf] = useState<{ navn: string; bruk: string[] }[]>([]);
  const hentKompProf = async () => { try { const r = await window.vidde.motor("kompleksProfiler", {}); if (r.ok) settKompProf(r.result as any); } catch { /* */ } };
  useEffect(() => { if (verktoy === "vegg" || verktoy === "bjelke" || verktoy === "soyle") hentKompProf(); }, [verktoy, status?.sti]);
  const [maalI3d, settMaalI3d] = useState(() => { try { return localStorage.getItem("va-maal3d") === "1"; } catch { return false; } });
  useEffect(() => {
    if (!maalI3d) { tf.current?.settPlanMaal(null); return; }
    const id = setTimeout(async () => { const r = await window.vidde.motor("maal3d", {}); if (r.ok) tf.current?.settPlanMaal(r.result as any); }, 150);
    return () => clearTimeout(id);
  }, [maalI3d, status]);
  const [visOp, settVisOp] = useState(false);
  const [kuttHoyde, settKuttHoyde] = useState(1.2);
  const [sporing, settSporing] = useState(true);
  const [sam, settSam] = useState<any>({ aktiv: false });
  const [samDialog, settSamDialog] = useState(false);
  const [samSkjema, settSamSkjema] = useState({ mappe: "", bruker: "", melding: "", chat: "" });
  const [visRes, settVisRes] = useState(false);
  const [elektro, settElektro] = useState<any>(null);
  const [nyKurs, settNyKurs] = useState<null | { navn: string; tavle: string; sikring: string; kabeltype: string }>(null);
  const [bibliotek, settBibliotek] = useState<string[]>([]);
  const [biblKat, settBiblKat] = useState<Record<string, BiblObjekt[]>>({});
  const [visRom3d, settVisRom3d] = useState(false);
  const [kveld, settKveld] = useState(false);
  const [visAnalytisk, settVisAnalytisk] = useState(false);
  useEffect(() => { if (!visAnalytisk) { (tf.current as any)?.settAnalytisk(null); return; } void motor("analytiskGeometri", {}).then((g: any) => (tf.current as any)?.settAnalytisk(g)).catch(() => {}); }, [visAnalytisk, status]);
  const [mvoDialog, settMvoDialog] = useState(false);
  const [oversDialog, settOversDialog] = useState(false);
  const [kappDialog, settKappDialog] = useState(false);
  // avstandshjelpen (avstand til nærmeste kant i fire retninger rundt markøren) er av som standard – den fylte opp rundt pekeren
  const [avstHjelp, settAvstHjelp] = useState(() => { try { return localStorage.getItem("va.avsthjelp2") === "1"; } catch { return false; } });
  useEffect(() => { try { localStorage.setItem("va.avsthjelp2", avstHjelp ? "1" : "0"); } catch { /* */ } if (tf.current) (tf.current as any).avstandshjelpPaa = avstHjelp; }, [avstHjelp]);
  const [underlag, settUnderlag] = useState<null | { sti: string; type: string; x: number; y: number; rot: number; skala: number; synlighet: number }>(null);
  const [underlagDialog, settUnderlagDialog] = useState(false);
  const underlagData = useRef<{ sti: string; linjer?: Float32Array; bilde?: HTMLCanvasElement; pw?: number; ph?: number } | null>(null);
  const [nyEtasje, settNyEtasje] = useState<{ navn: string; kote: string } | null>(null);
  const [nyType, settNyType] = useState<{ klasse: string; navn: string; lag: { materiale: string; tykkelse: string }[] } | null>(null);
  const [oppd, settOppd] = useState<Oppdatering>(null);
  const [oppdFremdrift, settOppdFremdrift] = useState<number | null>(null);
  const opptatt = useRef(false);

  const statusRef = useRef<Status | null>(null); statusRef.current = status;
  const paramRef = useRef(param); paramRef.current = param;
  const etasjeRef = useRef(etasjeId); etasjeRef.current = etasjeId;

  // et arbeidsark åpnes som en egen tegneflate uten modell (kote 0)
  const etasje = useMemo(() => status?.etasjer.find((e) => e.id === etasjeId) || (() => { const a = ((status as any)?.arbeidsark || []).find((x: any) => x.id === etasjeId); return a ? { id: a.id, navn: a.navn, kote: 0, hoyde: 3 } as any : null; })(), [status, etasjeId]);
  const paaArk = !!((status as any)?.arbeidsark || []).find((x: any) => x.id === etasjeId);

  // ---------- motor ----------
  const motor = useCallback(async (cmd: string, args?: unknown) => {
    const r: any = await window.vidde.motor(cmd, args);
    if (!r.ok) {
      const e = Object.assign(new Error(r.error || "Feil"), { art: r.art, spor: r.spor, cmd: r.cmd || cmd, type: r.type });
      feilInfo.current = { melding: e.message, art: r.art, spor: r.spor, cmd: r.cmd || cmd, type: r.type };
      throw e;
    }
    return r.result;
  }, []);
  const hentMittBibl = useCallback(async () => { try { const m = await window.vidde.bibliotekMappe(); const r = await motor("mittBibliotek", { mappe: m }); settMittBibl(r.objekter); } catch { /* */ } }, [motor]);
  useEffect(() => { hentMittBibl(); }, [hentMittBibl]);
  useEffect(() => { motor("nokkelnotater").then((r: any) => settNokler(r.nokkelnotater || [])).catch(() => {}); }, [motor, status?.sti, nokkelDialog]);
  const brukGeometri = (g?: Geometri) => {
    if (!g || !tf.current) return;
    settGeoTeller((n) => n + 1);
    tf.current.fjern(g.borte || [], false);
    tf.current.leggTil(g.elementer || []);
  };
  const brukStatus = (s?: Status) => {
    if (!s) return;
    settStatus(s);
    if (!s.etasjer.find((e) => e.id === etasjeRef.current) && !((s as any).arbeidsark || []).find((a: any) => a.id === etasjeRef.current)) settEtasjeId(s.etasjer[0]?.id ?? null);
    settParam((p) => ({
      ...p,
      veggType: s.typer.find((x) => x.id === p.veggType) ? p.veggType : s.typer.find((x) => x.klasse === "IfcWallType")?.id || "",
      dekkeType: s.typer.find((x) => x.id === p.dekkeType) ? p.dekkeType : s.typer.find((x) => x.klasse === "IfcSlabType")?.id || "",
      ...(() => {
        // standard dør og vindu fra malen, med målene fra typen
        if (s.typer.find((x) => x.id === p.dorType) && s.typer.find((x) => x.id === p.vinduType)) return {};
        const d = (s.typer.find((x) => x.navn === "Innerdør 9×21") || s.typer.find((x) => x.klasse === "IfcDoorType")) as any;
        const v = (s.typer.find((x) => x.navn === "Vindu 12×12") || s.typer.find((x) => x.klasse === "IfcWindowType")) as any;
        return {
          dorType: s.typer.find((x) => x.id === p.dorType) ? p.dorType : d?.id || "", ...(d?.bredde && !s.typer.find((x) => x.id === p.dorType) ? { dorB: d.bredde, dorH: d.hoyde || p.dorH } : {}),
          vinduType: s.typer.find((x) => x.id === p.vinduType) ? p.vinduType : v?.id || "", ...(v?.bredde && !s.typer.find((x) => x.id === p.vinduType) ? { vinduB: v.bredde, vinduH: v.hoyde || p.vinduH, brystning: v.brystning ?? p.brystning } : {}),
        };
      })(),
    }));
  };
  // veilederen sjekker modellen på nytt kort tid etter hver endring
  useEffect(() => {
    if (!status) { settVeilHint([]); return; }
    const id = setTimeout(() => { motor("veileder").then((r) => settVeilHint(r.hint || [])).catch(() => {}); }, 700);
    return () => clearTimeout(id);
  }, [status, motor]);
  const kjorRef = useRef<((c: string, a?: unknown) => Promise<any>) | null>(null);
  const kjor = useCallback(async (cmd: string, args?: unknown) => {
    if (opptatt.current) return null;
    opptatt.current = true; settFeil("");
    try { const r = await motor(cmd, args); brukGeometri(r?.geometri); brukStatus(r?.status); if (r?.annotasjoner) tf.current?.settAnnotasjoner(r.annotasjoner); if (cmd === "settModellvisning" && Array.isArray(r?.skjul)) (tf.current as any)?.settModellvisning?.(r.skjul); if (r?.lastHele) setTimeout(() => window.dispatchEvent(new Event("va-last-hele")), 0); return r; }
    catch (e) { settFeil(String((e as Error).message)); return null; }
    finally { opptatt.current = false; }
  }, [motor]);
  kjorRef.current = kjor;

  const lastHele = useCallback(async () => {
    tf.current?.tom();
    settMelding(t("Laster modellen …"));
    await motor("geometri", { strom: true });
    settMelding("");
    tf.current?.tilpass();
  }, [motor]);

  const nyModell = useCallback(async (oppsett?: { navn: string; rader: { navn: string; hoyde: number }[]; nederste: number }) => {
    try { const s = await motor("ny", oppsett ? { navn: oppsett.navn, rader: oppsett.rader, nederste: oppsett.nederste } : { etasjer: 2, etasjehoyde: 3.0, navn: t("Nytt prosjekt") }); if (oppsett) { const f = s.etasjer.find((e: any) => Math.abs(e.kote) < 1e-6); if (f) { brukStatus(s); settEtasjeId(f.id); await lastHele(); return; } } brukStatus(s); settEtasjeId(s.etasjer[0]?.id ?? null); await lastHele(); }
    catch (e) { settFeil(String((e as Error).message)); }
  }, [motor, lastHele]);
  const aapneSti = useCallback(async (sti: string) => {
    try {
      settMelding(t("Laster modellen …")); const s = await motor("aapne", { sti }); brukStatus(s);
      const ui = (s as any).ui || {}; settEtasjeId((ui.etasje && s.etasjer.some((e: any) => e.id === ui.etasje)) ? ui.etasje : (s.etasjer[0]?.id ?? null)); await lastHele();
      const mangler: string[] = (s as any).manglendeReferanser || [];
      if (mangler.length) settFeil(t("Fant ikke disse referansemodellene: {0}. Legg dem til på nytt under Referansemodeller hvis de er flyttet.", mangler.join(", ")));
      if (/\.ifc$/i.test(sti)) { settMelding(t("IFC-fila er åpnet. Lagre gir et ViddeArch-prosjekt (.vidarch); IFC lages med Fil → Eksporter.")); setTimeout(() => settMelding(""), 5000);
        try { const r = await motor("ifcSjekk", {}); if (r.auto.length || r.manuelt.length) settSjekkDlg({ ...r, valg: r.auto.map((x: any) => x.id) }); } catch { /* */ } }
    }
    catch (e) { settMelding(""); settFeil(String((e as Error).message)); }
  }, [motor, lastHele]);
  const aapne = useCallback(async () => { const sti = await window.vidde.aapneDialog(); if (sti) await aapneSti(sti); }, [aapneSti]);
  const lagre = useCallback(async (som = false) => {
    let sti = statusRef.current?.sti || null;
    if (sti && !/\.vidarch$/i.test(sti)) sti = null; // en åpnet IFC lagres som prosjekt; IFC eksporteres
    if (som || !sti) { let forslag = statusRef.current?.navn || "Prosjekt"; try { forslag = (await motor("filnavn")).navn; } catch { /* */ } sti = await window.vidde.lagreSomDialog(forslag + ".vidarch"); }
    if (!sti) return false;
    let miniatyr: string | undefined; try { miniatyr = tf.current?.bilde3d(480, 300); } catch { /* */ }
    const r = await kjor("lagre", { sti, miniatyr, ui: { etasje: etasjeRef.current } }); if (r) { settStatus(r as Status); settMelding(t("Lagret")); setTimeout(() => settMelding(""), 1500); }
    return !!r;
  }, [kjor, motor]);

  // ---------- oppstart ----------
  useEffect(() => {
    const flate = new Tegneflate(flateRef.current!, {
      velg: (ids) => {
        settValgt(ids);
        // klikk på en del i en gruppe (takopplett, modul, egen gruppe) velger hele gruppen; Alt-klikk velger bare delen
        if (ids.length === 1 && !altNede.current && !gruppeUtvider.current) {
          const id = ids[0];
          motor("gruppeAv", { id }).then((r: any) => {
            if (r?.ids?.length > 1 && tf.current && [...tf.current.valgt].join() === id) { gruppeUtvider.current = true; tf.current.settValgt(r.ids); gruppeUtvider.current = false; }
          }).catch(() => {});
        }
      },
      hint: () => settOmtegn((x) => x + 1),
      koordinat: (x, y) => settKoord([x, y]),
      lengdeBuffer: (s) => settBuffer(s),
      vegg: async (p1, p2) => { const p = paramRef.current; if (tf.current?.snudd) [p1, p2] = [p2, p1];
        if (p.veggHelning !== "loddrett") { await kjor("skraaVegg", { p1, p2, etasje: etasjeRef.current, tykkelse: (statusRef.current?.typer || []).find((x: any) => x.id === p.veggType)?.tykkelse || 0.2, hoyde: p.hoyde > 0 ? p.hoyde : null, vinkel: Number(p.veggVinkel) || 0, vinkel2: p.veggHelning === "dobbel" ? Number(p.veggVinkel2) || 0 : null }); return; }
        if (p.veggProfil) { await kjor("kompleksElement", { art: "vegg", p1, p2, etasje: etasjeRef.current, profil: p.veggProfil, hoyde: p.hoyde > 0 ? p.hoyde : null }); return; }
        await kjor("vegg", { p1, p2, etasje: etasjeRef.current, type: p.veggType || null, hoyde: p.hoyde > 0 ? p.hoyde : null, ref: p.veggRef }); },
      ferdig: async (v, pkt) => {
        const p = paramRef.current; const etasje = etasjeRef.current;
        if ((v as string) === "nord") {
          // vinkelen fra prosjektets y-akse til nord, mot klokka (samme regel som sann nord i IFC)
          const [a, b] = pkt; const vinkel = Math.round(((Math.atan2(-(b[0] - a[0]), b[1] - a[1]) * 180) / Math.PI) * 10) / 10;
          const r = await kjor("settProsjektinfo", { verdier: { nordvinkel: vinkel } });
          if (r) { settParam((q) => ({ ...q, nordVinkel: vinkel })); settVerktoy("velg"); window.dispatchEvent(new Event("va-last-hele")); setTimeout(() => settMelding(t("Nord er satt: {0}° fra opp, mot klokka. Nordpil, sol og skygge bruker den nå.", String(vinkel).replace(".", ","))), 300); }
          return;
        }
        if (v === "dekke") await kjor("dekke", { punkter: pkt, etasje, type: p.dekkeType || null });
        else if (v === "carport") {
          const r = await kjor("carport", { p1: pkt[0], p2: pkt[1], etasje, hoyde: p.cpH / 1000, tak: p.cpTak, vinkel: p.cpTak === "saltak" ? 22 : 3 });
          if (r?.antall) settMelding(t("{0} deler laget og gruppert.", r.antall));
        }
        else if (v === "kjokken") {
          const r = await kjor("kjokkenrad", { p1: pkt[0], p2: pkt[1], etasje, oppvask: p.kjOppvask, komfyr: p.kjKomfyr, overskap: p.kjOverskap, param: { frontfarge: p.inFront, benkeplate: p.inBenk, handtak: p.inHandtak } });
          if (r?.antall) settMelding(r.rest > 0.005 ? t("Kjøkkenrad med {0} moduler, {1} mm til tilpasning.", r.antall, Math.round(r.rest * 1000)) : t("Kjøkkenrad med {0} moduler.", r.antall));
        }
        else if (v === "garderobe") {
          const r = await kjor("garderoberad", { p1: pkt[0], p2: pkt[1], etasje, skyvedorer: p.gaSkyve, param: { frontfarge: p.inFront, handtak: p.inHandtak, hoyde: p.gaH / 1000, dybde: p.gaSkyve ? 0.65 : 0.6 } });
          if (r?.nye) settMelding(r.rest > 0.005 ? t("Garderobe på {0} mm, {1} mm til tilpasning.", Math.round(r.lengde * 1000), Math.round(r.rest * 1000)) : t("Garderobe på {0} mm.", Math.round(r.lengde * 1000)));
        }
        else if (v === "sjakt") {
          const r = await kjor("sjakt", { punkter: pkt, fra: etasje, til: p.sjaktTil || null });
          if (r?.hull) settMelding(t("Sjakt på {0} m² laget: hull i {1} dekker og tak.", String(r.areal).replace(".", ","), r.hull));
        }
        else if (v === "balkong") {
          const r = await kjor("balkong", { punkter: pkt, etasje, tykkelse: p.balT / 1000, senk: p.balSenk / 1000, hoyde: p.balH / 1000, fylling: p.balFyll });
          if (r?.id) settMelding(t("Balkong laget med rekkverk på {0} frie kanter.", r.frie));
        }
        else if (v === "tak") {
          const r = await kjor("tak", { punkter: pkt, etasje, taktype: p.taktype, vinkel: p.takvinkel, tykkelse: p.taktykkelse, utstikk: p.utstikk, typeNavn: p.typeNavn.tak || null, typeId: p.takTypeId || null });
          // «Trim to roof»: veggene under taket føres opp til undersiden (gavler lukkes). Angre fjerner det.
          if (r?.id && p.taktype !== "flatt") { try { await kjor("tilpassTilTak", { vegger: [], tak: r.id }); settMelding(t("Veggene er ført opp til taket. Angre for å oppheve.")); } catch { /* */ } }
        }
        else if (v === "pipe") {
          const r = await kjor("skorstein", { punkt: pkt[0], etasje, form: p.pipeForm, bredde: p.pipeB / 1000, dybde: p.pipeD / 1000, lop: p.pipeLop / 1000, overTak: p.pipeOver / 1000, materiale: p.pipeMat });
          if (r?.topp != null) settMelding(t("Pipe satt inn. Toppen er på kote {0} m og hull er laget i dekker og tak.", r.topp.toFixed(2).replace(".", ",")));
        }
        else if (v === "soyle" && p.soKompleks) await kjor("kompleksElement", { art: "soyle", p1: pkt[0], etasje, profil: p.soKompleks, hoyde: p.soH === "" ? null : Number(p.soH) / 1000 });
        else if (v === "bjelke" && p.bjKompleks) await kjor("kompleksElement", { art: "bjelke", p1: pkt[0], p2: pkt[1], etasje, profil: p.bjKompleks, overkant: p.bjOk === "" ? null : Number(p.bjOk) / 1000 });
        else if (v === "soyle") await kjor("profilsoyle", { punkt: pkt[0], etasje, system: p.soSystem, dim: p.soDim, hoyde: p.soH === "" ? null : Number(p.soH) / 1000, vinkel: Number(p.soVinkel) || 0, baerende: p.soBaer, utvendig: p.soUte });
        else if (v === "bjelke") await kjor("profilbjelke", { p1: pkt[0], p2: pkt[1], etasje, system: p.bjSystem, dim: p.bjDim, posisjon: p.bjPos,
          overkant: p.bjOk === "" ? null : Number(p.bjOk) / 1000, sluttkant: p.bjSk === "" ? null : Number(p.bjSk) / 1000, baerende: p.bjBaer, utvendig: p.bjUte });
        else if (v === "trapp" && p.trappForm === "spiral") {
          const r = await kjor("spiraltrapp", { senter: pkt[0], etasje, radius: p.spiralR, motKlokka: p.spiralMotKlokka, materiale: p.trappMat === "betong" ? "betong" : p.trappMat === "tre" ? "tre" : "stål" });
          if (r?.trinn) settMelding(t("Spiraltrapp: {0} opptrinn à {1} mm, inntrinn {2} mm på ganglinjen", r.trinn, Math.round(r.opptrinn * 1000), Math.round(r.inntrinn * 1000)));
        }
        else if (v === "trapp") {
          const r = await kjor("trappLop", { punkter: pkt, etasje, bredde: p.trappB, materiale: p.trappMat, typeNavn: p.typeNavn.trapp || null, vendetrinn: p.trappVende || 0 });
          if (r?.formel) settMelding(t("Trapp: {0} opptrinn à {1} mm, inntrinn {2} mm. 2 × opptrinn + inntrinn = {3} mm (vanlig anbefaling er 600–630).", r.trinn, Math.round(r.opptrinn * 1000), Math.round(r.inntrinn * 1000), Math.round(r.formel * 1000)));
        }
        else if (v === "rekkverk") await kjor("rekkverk", { punkter: pkt, etasje, hoyde: p.rekkverkH, fylling: p.rekkverkFyll, materiale: p.rekkverkMat, typeNavn: p.typeNavn.rekkverk || null });
        else if (v === "objekt" && forslagImport.current) { const iv = forslagImport.current; await kjor("importer", { ...iv, punkt: pkt[0], etasje, vinkel: p.objektVinkel }); }
        else if (v === "objekt" && p.objekt) await kjor("objekt", { navn: p.objekt, punkt: pkt[0], etasje, vinkel: p.objektVinkel });
        else if (v === "elektro") {
          const r = await kjor("elpunkt", { symbol: p.elSymbol, punkt: pkt[0], etasje, hoyde: p.elHoyde > 0 ? p.elHoyde : null });
          if (r?.id && p.kurs && p.elSymbol !== "tavle") { const k = await kjor("tilKurs", { ids: [r.id], kurs: p.kurs }); if (k?.elektro) settElektro(k.elektro); }
          else motor("elektro").then(settElektro).catch(() => {});
        }
        else if (v === "kanal") await kjor("kanal", { punkter: pkt, etasje, system: p.kanalSystem, form: p.kanalForm, d: p.kanalD, b: p.kanalB, h: p.kanalH, hoyde: p.kanalZ, art: "kanal" });
        else if (v === "ror") await kjor("kanal", { punkter: pkt, etasje, system: p.rorSystem, form: "rund", d: p.rorD, hoyde: p.rorZ, art: "ror" });
        else if ((v as string) === "stige") {
          const til = p.stigeTil && (status?.etasjer || []).some((x: any) => x.id === p.stigeTil) ? p.stigeTil : etasje;
          await kjor("stigeledning", { punkt: pkt[0], fra: etasje, til, art: p.stigeArt, system: p.stigeSystem, form: p.stigeForm, d: p.stigeD, b: p.stigeB, h: p.stigeH });
        }
        else if (v === "ventil") await kjor("ventil", { punkt: pkt[0], etasje, system: p.ventilSystem, luftmengde: p.ventilQ, d: p.ventilD });
        else if (v === "aggregat") await kjor("aggregat", { punkt: pkt[0], etasje });
        else if ((v as string) === "buebjelke") { const r = await kjor("buetBjelke", { p1: pkt[0], p2: pkt[1], p3: pkt[2], etasje, system: p.bjSystem, dim: p.bjDim, segmenter: p.bjBue === "segmentert" ? Number(p.bjSeg) || 6 : 0, posisjon: p.bjPos,
          overkant: p.bjOk === "" ? null : Number(p.bjOk) / 1000, baerende: p.bjBaer, utvendig: p.bjUte }); if (r?.radius) settMelding(t("Buet bjelke: radius {0} mm, lengde {1} mm", Math.round(r.radius * 1000), Math.round(r.lengde * 1000))); }
        else if ((v as string) === "buevegg") { const r = await kjor("buetVegg", { p1: tf.current?.snudd ? pkt[2] : pkt[0], p2: pkt[1], p3: tf.current?.snudd ? pkt[0] : pkt[2], etasje, type: p.veggType || null, hoyde: p.hoyde > 0 ? p.hoyde : null, ref: p.veggRef }); if (r?.radius) settMelding(t("Buet vegg: radius {0} mm, lengde {1} mm", Math.round(r.radius * 1000), Math.round(r.lengde * 1000))); }
        else if ((v as string) === "skall") { const r = await kjor("skall", { art: p.skallArt, punkter: pkt, etasje, pil: p.skallPil / 1000, tykkelse: p.skallT / 1000, fot: p.skallFot ? p.skallFot / 1000 : null, materiale: p.morphMat }); if (r?.radius) settMelding(t("Radius {0} mm", Math.round(r.radius * 1000))); }
        else if ((v as string) === "morph") await kjor("morph", { punkter: pkt, etasje, hoyde: p.morphH / 1000, underkant: p.morphUk / 1000, materiale: p.morphMat });
        else if ((v as string) === "innmaal") { const r = await kjor("automaalInnvendig", { etasje, p1: pkt[0], p2: pkt[1] }); if (r?.annotasjoner) tf.current?.settAnnotasjoner?.(r.annotasjoner); }
        else if ((v as string) === "landskap") {
          if (p.lArt === "kantstein") await kjor("kantstein", { punkter: pkt, etasje, art: p.kantArt });
          else if (p.lArt === "stottemur") await kjor("stottemur", { punkter: pkt, etasje, art: p.murArt, hoyde: p.murH, toppkote: p.murFast ? p.murTopp : null, tykkelse: p.murT > 0 ? p.murT : null });
          else if (p.lArt === "parkering") {
            let n = 0, hc = 0;
            for (let i = 0; i + 1 < pkt.length; i++) { const r = await kjor("parkering", { p1: pkt[i], p2: pkt[i + 1], etasje, bredde: p.parkB / 1000, lengde: p.parkL / 1000, side: p.parkSide, hc: i === 0 ? p.parkHc : 0, hcBredde: p.parkHcB / 1000 }); if (r) { n += r.antall; hc += r.hc; } }
            if (n) settMelding(t("{0} parkeringsplasser, {1} HC-plasser.", n, hc));
          }
          else await kjor("gjerde", { punkter: pkt, etasje, art: p.gjerdeArt, hoyde: p.gjerdeH });
        }
        else if ((v as string) === "terrengflate") await kjor("terrengflate", { punkter: pkt, etasje, art: p.flateArt, hoyde: p.flatePlan ? p.flateH : null });
        else if ((v as string) === "vegetasjon") {
          const a = pkt[0], b = pkt[1]; const hekk = p.vegArt === "hekk";
          await kjor("vegetasjon", { punkt: a, etasje, art: p.vegArt, hoyde: p.vegH > 0 ? p.vegH : null, krone: p.vegK > 0 ? p.vegK : null,
            ...(hekk && b ? { lengde: Math.hypot(b[0] - a[0], b[1] - a[1]), retning: Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI } : {}) });
        }
        else if (v === "rampe") { const r = await kjor("rampe", { p1: pkt[0], p2: pkt[1], etasje, bredde: p.rampeB, hoyde: p.rampeH > 0 ? p.rampeH : null, handloper: p.rampeHand }); if (r) settMelding(r.for_bratt ? t("Rampen har stigning {0}. Det er brattere enn 1:12, som er vanlig grense for universell utforming.", r.forhold) : t("Rampe med stigning {0}.", r.forhold)); }
        else if (v === "himling") await kjor("himling", { punkter: pkt, etasje, hoyde: p.himlingH, materiale: p.himlingMat, nedheng: p.himlingHeng === "" ? null : Number(p.himlingHeng) / 1000 });
        else if (v === "terreng") await kjor("terreng", { omriss: pkt });
        else if (v === "sonegrense") await kjor("sonegrense", { punkter: pkt, etasje: etasjeId });
        else if ((v as string) === "takopplett") { const r = await kjor("takopplett", { punkt: pkt[0], taktype: p.arkType, bredde: p.arkB / 1000, fronthoyde: p.arkH / 1000, vinkel: p.arkVinkel === "" ? null : Number(p.arkVinkel), utstikk: p.arkUtstikk / 1000, vindu: p.arkVindu });
          if (r) settMelding(t("Takopplett satt inn: {0} mm dypt, takvinkel {1}°", Math.round(r.dybde * 1000), String(r.vinkel).replace(".", ","))); }
        else if (v === "takvindu") await kjor("takvindu", { punkt: pkt[0], bredde: p.tvB / 1000, lengde: p.tvL / 1000 });
        else if (v === "grense" || v === "nabobygg" || v === "vei") await kjor("situasjonselement", { art: v, punkter: pkt, navn: v === "nabobygg" ? p.naboNavn : null, hoyde: v === "nabobygg" && p.naboH !== "" ? Number(p.naboH) / 1000 : null });
        else if ((v as string) === "fall") {
          const r = await kjor("fallMotSluk", { punkt: pkt[0], sluk: pkt[0], etasje, dusj: p.fallMedDusj && pkt.length >= 3 ? [pkt[1], pkt[2]] : null, fallDusj: 1 / (Number(p.fallDusjF) || 50), fallRom: 1 / (Number(p.fallRomF) || 100), tykkelseSluk: (Number(p.fallSlukT) || 10) / 1000 });
          if (r?.maks != null) settMelding(t("Fallgulv laget: {0} mm høyere ved veggene enn ved sluket", Math.round(r.maks * 1000)));
        }
        else if ((v as string) === "innvendig") { const r = await kjor("innvendigOppriss", { punkt: pkt[0], etasje }); if (r?.vegger) settMelding(t("{0} oppriss laget – se Interiøroppriss i prosjektkartet", r.vegger)); }
        else if ((v as string) === "maalpunkt") {
          const m = maalMal.current; const a = m && ((await motor("annotasjoner", { etasje })).annotasjoner || []).find((x: any) => x.id === m.id);
          if (!m || !a) { settVerktoy("velg"); return; }
          const P: number[][] = a.punkter.map((q: number[]) => [q[0], q[1]]); const plass = P[P.length - 1]; const mp = P.slice(0, -1); const q = pkt[0];
          if (m.fjern) {
            if (mp.length <= 2) { settMelding(t("Et mål må ha minst to punkter.")); return; }
            let best = 0, bd = Infinity; mp.forEach((r, i) => { const d = Math.hypot(r[0] - q[0], r[1] - q[1]); if (d < bd) { bd = d; best = i; } });
            mp.splice(best, 1);
          } else {
            const d0 = mp[0], d1 = mp[mp.length - 1]; let ux = d1[0] - d0[0], uy = d1[1] - d0[1]; const l = Math.hypot(ux, uy) || 1; ux /= l; uy /= l;
            if (mp.some((r) => Math.hypot(r[0] - q[0], r[1] - q[1]) < 0.001)) return;
            mp.push(q); mp.sort((r, s2) => ((r[0] - d0[0]) * ux + (r[1] - d0[1]) * uy) - ((s2[0] - d0[0]) * ux + (s2[1] - d0[1]) * uy));
          }
          const r = await kjor("endreAnnotasjon", { id: m.id, punkter: [...mp, plass], etasje }); if (r?.annotasjoner) tf.current?.settAnnotasjoner?.(r.annotasjoner);
        }
        else if ((v as string) === "hjelpelinje") {
          const a = pkt[0], b = pkt[1]; const d = Number(p.hjelpAvstand || 0) / 1000;
          const L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; const nx = -(b[1] - a[1]) / L, ny = (b[0] - a[0]) / L;
          const ny_ = [a[0] + nx * d, a[1] + ny * d, b[0] + nx * d, b[1] + ny * d];
          const alle = (await motor("hjelpelinjer", {})).hjelpelinjer || {};
          const r = await kjor("settHjelpelinjer", { etasje, linjer: [...(alle[etasje as string] || []), ny_] }); if (r?.hjelpelinjer) (tf.current as any)?.settHjelpelinjer(r.hjelpelinjer);
        }
        else if (v === "terrengpunkt") { try { await kjor("terrengpunkt", { x: pkt[0][0], y: pkt[0][1], z: p.terrengZ }); } catch (e) { settFeil(String((e as Error).message)); } }
        else if (v === "hull") { try { await kjor("hull", { punkter: pkt, etasje }); } catch (e) { settFeil(String((e as Error).message)); } }
        else if (v === "glassfasade") await kjor("glassfasade", { p1: pkt[0], p2: pkt[1], etasje, profil: p.glassProfil, dybde: p.glassDybde, typeNavn: p.typeNavn.glassfasade || null, rute: p.glassRute, losholt: p.glassLosholt > 0 ? p.glassLosholt : null, hoyde: p.hoyde > 0 ? p.hoyde : null });
        else if (v === "kabel") { await kjor("kabel", { punkter: pkt, etasje, art: p.kabelArt, hoyde: p.kabelH, kurs: p.kurs || null, tillegg: p.kabelTillegg }); motor("elektro").then(settElektro).catch(() => {}); }
        else if (v === "rom") {
          try {
            const punkter = p.romMetode === "innerkant" ? (await motor("finnRom", { punkt: pkt[0], etasje })).punkter
              : p.romMetode === "referanselinje" ? (await motor("finnRomRef", { punkt: pkt[0], etasje })).punkter : pkt;
            await kjor("sone", { punkter, etasje, navn: p.romNavn, nummer: p.romNr || null, kategori: p.romKat, topp: p.romTopp, hoyde: p.romH,
              stempel: p.romStempel, gulv: p.romGulv || null, vegg: p.romVegg || null, himling: p.romHimling || null });
            if (p.romNr) settParam({ ...p, romNr: "" });
          } catch (e) { settFeil(String((e as Error).message)); }
        }
      },
      aapning: async (vegg, avstand, speil) => {
        const p = paramRef.current; const dor = flate.verktoy === "dor";
        if (flate.verktoy === "utsparing") {
          const r = await kjor("utsparing", { vegg, avstand, form: p.utForm, bredde: p.utB / 1000, hoyde: p.utH / 1000, underkant: p.utUk / 1000, dybde: p.utNisje ? p.utDybde / 1000 : null, side: p.utSide });
          if (r) settMelding(r.nisje ? t("Nisje satt inn") : t("Utsparing satt inn")); return;
        }
        await kjor("aapning", { vegg, avstand, art: dor ? "dor" : "vindu", bredde: dor ? p.dorB : p.vinduB, hoyde: dor ? p.dorH : p.vinduH,
          brystning: dor ? 0 : p.brystning, type: (dor ? p.dorType : p.vinduType) || null, slag: p.slag, speil: dor ? speil : false,
          egen: { plassering: p.aPlass, brannklasse: p.aBrann || null, lydklasse: p.aLyd || null, uverdi: p.aU === "" ? null : Number(String(p.aU).replace(",", ".")),
            felt: dor ? undefined : p.vFelt, apning: dor ? undefined : p.vApning, sprosser: dor ? undefined : (p.vSprosser || undefined), form: dor || p.vForm === "rett" ? undefined : p.vForm, tilgjengelig: dor ? p.aTilg : undefined,
            sidefelt: dor && p.dSidefelt > 0 ? p.dSidefelt / 1000 : undefined, sidefeltSide: dor && p.dSidefelt > 0 ? p.dSidefeltSide : undefined } });
      },
      flytt: async (ids, dx, dy, kopi) => { const n = paramRef.current.kopiAntall; if (kopi && n > 1) await kjor("flerkopi", { ids, dx, dy, antall: n }); else await kjor(kopi ? "kopier" : "flytt", { ids, dx, dy }); },
      speil: async (ids, p1, p2) => { await kjor("speil", { ids, p1, p2, kopi: paramRef.current.kopiAntall > 0 && (window as any).__speilKopi === true }); },
      forleng: async (vegg, mal) => { await kjor("veggTilVegg", { id: vegg, mal }); },
      sproyte: async (kilde, ids) => { const r = await kjor("sproyte", { kilde, ids }); if (r?.endret != null) { settMelding(t("Innstillingene er overført til {0} deler.", r.endret)); settVerktoy("velg"); } },
      forlengLinje: async (id, punkt, mal, malPunkt) => { const r = await kjor("forlengLinje", { id, punkt, mal, malPunkt, etasje: etasjeRef.current }); if (r?.annotasjoner) flate.settAnnotasjoner(r.annotasjoner); },
      kontekst: (x, y, id) => settKontekst({ x, y, id }),
      strekk: async (vegg, ende, punkt) => { await kjor("strekkVegg", { id: vegg, ende, punkt }); },
      endreOmriss: async (id, punkter) => { await kjor("endreOmriss", { id, punkter }); },
      forskyvKant: async (id, indeks, avstand) => { await kjor("forskyvKant", { id, indeks, avstand }); },
      bueKant: async (id, indeks, punkt) => { await kjor("bueKant", { id, indeks, punkt }); },
      del: async (vegg, punkt) => { await kjor("delVegg", { id: vegg, punkt }); },
      tilVelg: () => settVerktoy("velg"),
      snuValgte: async (ids, side) => { await snuDeler(ids, side); },
      tryllestav: async (v, punkt) => {
        try {
          const r = await motor("tryllestav", { punkt, etasje: etasjeRef.current });
          settMelding(r.art === "rom" ? t("Tryllestav: innerkanten av rommet") : t("Tryllestav: ytterkanten av bygget")); setTimeout(() => settMelding(""), 2000);
          await (flate as any).h.ferdig(v, r.punkter); return true;
        } catch (e) { settFeil(String((e as Error).message)); return false; }
      },
      endreHoyde: async (id, hoyde) => { const r = await kjor("settHoyder", { id, hoyde }); if (r?.id && r.id !== id) tf.current?.settValgt([r.id]); },
      snuUnderTegning: (hva) => {
        if (hva === "side") {
          const p = paramRef.current; const ny = SLAG_SPEIL[p.slag] || p.slag;
          settParam({ ...p, slag: ny }); settMelding(t("Hengslene byttet side (Shift+F)")); setTimeout(() => settMelding(""), 1600); return;
        }
        settSnudd(hva === "snudd"); settMelding(hva === "snudd" ? t("Snudd: legges på motsatt side (F)") : t("Normal side (F)")); setTimeout(() => settMelding(""), 1600);
      },
      dobbeltklikk: (id) => { if (id) setTimeout(() => settElInnst(true), 150); },
      snittboks: (paa) => settSnittboks(paa),
      endreMaal: async (id, endring) => {
        const r = endring.punkter ? await kjor("endreAnnotasjon", { id, punkter: endring.punkter, etasje: etasjeRef.current })
          : await kjor("endreMaal", { id, plass: endring.plass, tekstplass: endring.tekstplass, etasje: etasjeRef.current });
        if (r?.annotasjoner) flate.settAnnotasjoner(r.annotasjoner);
      },
      trim: async (id, punkt) => { const r = await kjor("trimLinje", { id, punkt, etasje: etasjeRef.current }); if (r?.annotasjoner) flate.settAnnotasjoner(r.annotasjoner); if (r?.areal != null) settMelding(t("Trimmet – arealet er nå {0} m²", r.areal.toFixed(2).replace(".", ","))); },
      malFlate: async (id, normal) => {
        const p = paramRef.current as any;
        const r = await kjor("malFlate", { id, normal, materiale: p.malMat || "Maling", farge: p.malViske ? "" : (p.malFarge || "#c8b89a") });
        if (r) settMelding(p.malViske ? t("Malingen er fjernet fra flaten.") : t("Flaten er malt. {0} malte flater på delen.", r.flater));
      },
      pipette: async (id) => {
        try {
          const r = await motor("pipette", { id });
          if (!r.verktoy) { settMelding(t("Pipetten kan ikke hente innstillinger fra denne delen.")); return; }
          settParam((p) => {
            const n: any = { ...p };
            if (r.verktoy === "vegg") { if (r.type) n.veggType = r.type; if (r.ref) n.veggRef = r.ref; }
            if (r.verktoy === "dekke" && r.type) n.dekkeType = r.type;
            if (r.verktoy === "dor") { if (r.type) n.dorType = r.type; if (r.bredde) n.dorB = r.bredde; if (r.hoyde) n.dorH = r.hoyde; }
            if (r.verktoy === "vindu") { if (r.type) n.vinduType = r.type; if (r.bredde) n.vinduB = r.bredde; if (r.hoyde) n.vinduH = r.hoyde; }
            if (r.verktoy === "trapp") { if (r.bredde) n.trappB = r.bredde; if (r.form) n.trappForm = r.form; }
            if (r.verktoy === "objekt" && r.objekt) n.objekt = r.objekt;
            return n;
          });
          settVerktoy(r.verktoy);
          settMelding(t("Innstillingene er hentet. Tegn videre med samme oppsett."));
        } catch (e) { settFeil(String((e as Error).message)); }
      },
      roter: async (ids, vinkel, senter) => { await kjor("roter", { ids, vinkel, senter }); },
      annotasjon: async (art, punkter) => {
        if (art === "maal") { const r = await kjor("annotasjon", { etasje: etasjeRef.current, art: "maal", punkter }); if (r?.annotasjoner) flate.settAnnotasjoner(r.annotasjoner); }
        else if (art === "tekst") settTekstDialog({ art: "tekst", punkter, verdi: "" });
        else if (art === "bilde") {
          const p = paramRef.current; if (!p.bildeData) { settFeil(t("Velg bildefilen først (knappen «Velg bilde …» i verktøylinjen).")); return; }
          const r = await kjor("annotasjon", { etasje: etasjeRef.current, art: "bilde", punkter, tekst: p.bildeNavn || "", ekstra: { Data: p.bildeData } }); if (r?.annotasjoner) flate.settAnnotasjoner(r.annotasjoner);
        }
        else if (art === "hotspot") { const r = await kjor("annotasjon", { etasje: etasjeRef.current, art: "hotspot", punkter }); if (r?.annotasjoner) flate.settAnnotasjoner(r.annotasjoner); }
        else if (["linje", "bue", "skravur", "kote", "nordpil", "sone", "etikett", "akse", "vinkel", "radius", "sirkel", "spline", "detalj"].includes(art)) {
          const p = paramRef.current; const etasje = etasjeRef.current; const et = statusRef.current?.etasjer.find((x) => x.id === etasje);
          let tekst: string | undefined; let pts = punkter; let hoyde: number | undefined;
          if (art === "skravur") tekst = p.skravur;
          if (art === "nordpil") tekst = String(p.nordVinkel);
          if (art === "kote") hoyde = p.koteFast ? (et?.kote ?? 0) + (Number(String(p.koteVerdi).replace(",", ".")) || 0) : undefined;
          if (art === "sone") {
            if (p.soneType === "snusirkel") tekst = "Ø1500";
            else if (p.soneType === "snurektangel") { const [c] = punkter; const [w, h] = p.soneVinkel === 90 ? [1.8, 1.3] : [1.3, 1.8]; pts = [[c[0] - w / 2, c[1] - h / 2], [c[0] + w / 2, c[1] + h / 2]]; tekst = `${Math.round(w * 1000)} × ${Math.round(h * 1000)}`; }
            else if (p.soneType.startsWith("band")) {
              // bånd med fast bredde til venstre for linjen fra første til andre klikk
              const B = parseInt(p.soneType.slice(4)) / 1000; const [a2, b2] = punkter; const L = Math.hypot(b2[0] - a2[0], b2[1] - a2[1]) || 1;
              const nx = -(b2[1] - a2[1]) / L * B, ny = (b2[0] - a2[0]) / L * B;
              pts = [a2, b2, [b2[0] + nx, b2[1] + ny], [a2[0] + nx, a2[1] + ny]];
              tekst = `${Math.round(B * 1000)} × ${Math.round(L * 1000)}`;
            }
            else { const [a2, b2] = punkter; tekst = `${Math.round(Math.abs(b2[0] - a2[0]) * 1000)} × ${Math.round(Math.abs(b2[1] - a2[1]) * 1000)}`; }
          }
          let ekstra: Record<string, string> | undefined;
          if (art === "skravur" && p.skravurAreal) ekstra = { VisAreal: "1" };
          if (["linje", "bue", "sirkel", "spline"].includes(art) && (p.linjeType !== "Heltrukken" || p.linjeTykk)) ekstra = { ...(ekstra || {}), Linjetype: p.linjeType, Stiplet: p.linjeType !== "Heltrukken" ? "1" : "", ...(p.linjeTykk ? { Tykkelse: String(p.linjeTykk) } : {}) };
          if (art === "detalj") { tekst = p.detaljNavn || ""; ekstra = { Nummer: p.detaljNr || "D1", Skala: String(p.detaljSkala || 10) }; settParam({ ...p, detaljNr: nesteDetalj(p.detaljNr || "D1") }); }
          if (art === "etikett" && p.etikettInnhold === "nokkel") {
            const kode = p.etikettKode || noklerRef.current[0]?.kode; if (!kode) { settFeil(t("Lag nøkkelnotater under Dokument → Nøkkelnotater først.")); return; }
            tekst = kode; ekstra = { Innhold: "nokkel", Kode: kode };
          } else if (art === "etikett") { try { const r = await motor("etikettTekst", { punkt: punkter[0], etasje, innhold: p.etikettInnhold }); tekst = r.tekst || ""; if (r.id) ekstra = { Element: r.id, Innhold: p.etikettInnhold, ...(r.sjikt != null ? { Sjikt: r.sjikt } : {}) }; } catch (x: any) { if (x?.art === "bruker") { settFeil(t(x.message)); return; } tekst = ""; } if (!tekst) { settFeil(t("Fant ingen del ved punktet. Klikk på en vegg eller del.")); return; } }
          if (art === "akse") {
            const [a2, b2] = punkter; const loddrett = Math.abs(b2[1] - a2[1]) > Math.abs(b2[0] - a2[0]);
            let navn = loddrett ? "1" : "A"; try { navn = (await motor("nesteAkse", { retning: loddrett ? "tall" : "bokstav" })).tekst; } catch { /* */ }
            const r = await kjor("akse", { p1: a2, p2: b2, tekst: navn, etasje }); if (r?.annotasjoner) flate.settAnnotasjoner(r.annotasjoner); return;
          }
          const r = await kjor("annotasjon", { etasje, art, punkter: pts, tekst, hoyde, ekstra }); if (r?.annotasjoner) flate.settAnnotasjoner(r.annotasjoner);
        }
        else if (art === "sky") { let rev = "A"; try { const r = await motor("revisjoner"); rev = r.revisjoner.at(-1)?.rev || "A"; } catch { /* */ } settTekstDialog({ art: "sky", punkter, verdi: rev }); }
        else if (art === "fasade") { const n = (statusRef.current as any)?.antallSnitt ?? 0; settTekstDialog({ art: "fasade", punkter, verdi: `${t("Fasade")} ${n + 1}` }); }
        else { const n = (statusRef.current as any)?.antallSnitt ?? 0; settTekstDialog({ art: "snitt", punkter, verdi: `Snitt ${String.fromCharCode(65 + n)}-${String.fromCharCode(65 + n)}` }); }
      },
    });
    tf.current = flate;
    (window as any).__vaFlate = flate;
    (window as any).__vaKjor = (c: string, a?: unknown) => kjorRef.current?.(c, a);
    (window as any).__vaVisningsmaler = () => settMalDlg(true);
    (window as any).__vaGeo = () => settGeoDlg(true);
    (window as any).__vaModellInfo = () => { const st: any = statusRef.current; return st ? `${st.skjema || "IFC"} · ${st.antall ?? "?"} deler · ${st.etasjer?.length ?? 0} etasjer` : "ingen modell"; };
    window.vidde.onMotor((m) => {
      if (m.event === "meshes") flate.leggTil(m.data.elementer);
      if (m.event === "stoppet") settFeil(t("Tegnemotoren stoppet. Start programmet på nytt."));
    });
    window.vidde.onAapneFil((f) => aapneSti(f));
    window.vidde.update.onAvailable((u) => settOppd(u));
    window.vidde.update.onProgress((p) => settOppdFremdrift(p));
    (async () => {
      const pr = await window.vidde.profil();
      if (pr.sprak) { settSprak(pr.sprak); }
      if (pr.samBruker) settSamSkjema((x) => ({ ...x, bruker: pr.samBruker }));
      if (pr.favoritter) settFavoritter(pr.favoritter);
      if (pr.tema === "lys") settMork(false);
      const info = await window.vidde.motorKlar();
      try { const b = await motor("bibliotek"); settBibliotek(b.objekter); settBiblKat(b.kategorier || {}); settParam((p) => ({ ...p, objekt: p.objekt || b.objekter[0] || "" })); } catch { /* */ }
      settMotorInfo(`IfcOpenShell ${info?.ifcopenshell ?? ""}`);
      const start = await window.vidde.startfil();
      if (start) await aapneSti(start); else await nyModell();
    })();
    return () => flate.dispose();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => { document.documentElement.dataset.theme = mork ? "dark" : "light"; tf.current?.settTema(mork); }, [mork]);
  useEffect(() => { if (tf.current && !["tegning", "lister", "render"].includes(modus)) { tf.current.settModus(modus === "kontroll" ? "3d" : (modus as "plan" | "3d")); tf.current.tilpass(); } }, [modus]);
  // ---------- samarbeid ----------
  const hentSam = useCallback(async () => { try { const r = await motor("samStatus"); settSam(r); return r; } catch { return null; } }, [motor]);
  useEffect(() => { if (!sam.aktiv) return; const id = setInterval(hentSam, 15000); return () => clearInterval(id); }, [sam.aktiv, hentSam]);
  useEffect(() => {
    if (!tf.current || modus === "kontroll") return;
    if (visRes && sam.aktiv) { const f: Record<string, number> = {}; const far = (sam.farger || {}) as Record<string, string>; (sam.mine || []).forEach((g: string) => { f[g] = 0x22c55e; });
      Object.entries(sam.andre || {}).forEach(([g, b]) => { f[g] = parseInt(String(far[b as string] || "#ef4444").slice(1), 16); }); tf.current.settFarger(f); }
    else tf.current.settFarger(null);
  }, [visRes, sam, modus]);
  const samKjor = async (cmd: string, args?: any) => {
    try {
      settMelding(t("Arbeider …"));
      const r = await motor(cmd, args); settSam(r?.aktiv !== undefined ? r : await hentSam());
      if (r?.status) brukStatus(r.status);
      if (cmd === "samSend" || cmd === "samHent" || (cmd === "samKoble" && r?.lastetInn)) { await lastHele(); if (r?.status) settEtasjeId((e) => (r.status.etasjer.find((x: any) => x.id === e) ? e : r.status.etasjer[0]?.id ?? null)); }
      settMelding(""); return r;
    } catch (e) { settMelding(""); settFeil(String((e as Error).message)); return null; }
  };
  useEffect(() => { if (verktoy === "elektro" || verktoy === "kabel" || valgt.length) motor("elektro").then(settElektro).catch(() => {}); }, [verktoy, valgt, status?.sti, motor]);
  // ---------- tegnehjelp og visning til tegneflaten ----------
  const veggTypeInfo = (status?.typer || []).find((x) => x.id === param.veggType) as TypeInfo | undefined;
  useEffect(() => {
    const f = tf.current; if (!f) return;
    f.veggTykkelse = veggTypeInfo?.tykkelse || 0.2; f.veggRef = param.veggRef as any; f.tegnemaate = param.tegnemaate as any; f.bjelkeBue = param.bjForm === "bue";
    f.soneForm = param.soneType === "fri" || param.soneType.startsWith("band") ? "rektangel" : "sirkel"; f.sporing = sporing;
    f.trappPunkter = param.trappForm === "spiral" ? 1 : param.trappForm === "U" ? 4 : param.trappForm === "L" ? 3 : 2; f.trappBredde = param.trappB; f.romMetode = param.romMetode as any;
  }, [veggTypeInfo?.tykkelse, param.veggRef, param.tegnemaate, param.bjForm, param.soneType, sporing, param.trappForm, param.trappB]);
  useEffect(() => { tf.current?.settKuttHoyde(kuttHoyde); }, [kuttHoyde]);
  useEffect(() => { motor("lagliste").then((r) => brukLag(r.lag)).catch(() => {}); }, [motor, status?.sti, (status as any)?.antall]);
  useEffect(() => {
    const grupper: Record<string, (k: string) => boolean> = {
      alle: () => true,
      arkitekt: (k) => !/Outlet|Switching|LightFixture|Alarm|JunctionBox|Distribution|Cable|Duct|Pipe|AirTerminal|UnitaryEquipment|Flow/.test(k),
      konstruksjon: (k) => /Wall|Slab|Column|Beam|Roof|Footing|Member|Stair|Pile/.test(k),
      elektro: (k) => /Outlet|Switching|LightFixture|Alarm|JunctionBox|Distribution|Cable|Wall|Slab/.test(k),
      vvs: (k) => /Duct|Pipe|AirTerminal|UnitaryEquipment|Flow|Sanitary|Wall|Slab/.test(k),
      utenInventar: (k) => !/Furniture|Furnishing/.test(k),
    };
    tf.current?.settLagFilter(lagKomb === "alle" ? null : grupper[lagKomb]);
  }, [lagKomb]);
  useEffect(() => { motor("tegninger").then((r) => settTegningsListe(r.tegninger)).catch(() => {}); }, [motor, (status as any)?.antallSnitt, (status as any)?.antallDetaljer, status?.sti, status?.antall]);
  // faner: én for etasjen som er åpen, pluss det du åpner fra navigatoren
  const apneFane = useCallback((f: Fane) => {
    settFaner((l) => (l.find((x) => x.id === f.id) ? l : [...l, f]));
    settAktivFane(f.id);
    if (f.etasje) settEtasjeId(f.etasje);
    if (f.tegning) settStartTegning(f.tegning);
    settModus(f.modus);
  }, []);
  const lukkFane = (f: Fane) => {
    settFaner((l) => { const ny = l.filter((x) => x.id !== f.id); if (aktivFane === f.id && ny.length) setTimeout(() => apneFane(ny[ny.length - 1]), 0); return ny; });
  };
  useEffect(() => {
    if (!status) return;
    const e = status.etasjer.find((x) => x.id === etasjeId);
    if (e && !faner.length) { settFaner([{ id: "plan:" + e.id, navn: e.navn, modus: "plan", etasje: e.id }, { id: "3d", navn: t("3D-vindu"), modus: "3d" }]); settAktivFane("plan:" + e.id); }
    // navnet på etasjefanene følger etasjene
    const flater = [...status.etasjer, ...((status as any).arbeidsark || [])] as { id: string; navn: string }[];
    settFaner((l) => l.filter((f) => !f.etasje || flater.find((x) => x.id === f.etasje)).map((f) => (f.etasje ? { ...f, navn: flater.find((x) => x.id === f.etasje)!.navn } : f)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status?.etasjer, (status as any)?.arbeidsark, etasjeId]);
  const velgType = (klasse: string, id: string, ti?: TypeInfo) => {
    if (klasse === "IfcWallType") settParam((p) => ({ ...p, veggType: id }));
    else if (klasse === "IfcSlabType") settParam((p) => ({ ...p, dekkeType: id }));
    else if (klasse === "IfcDoorType") settParam((p) => ({ ...p, dorType: id, ...(ti?.bredde ? { dorB: ti.bredde, dorH: ti.hoyde || p.dorH } : {}), ...(ti?.slag && /SWING|SLIDING|ROLLINGUP/.test(ti.slag) ? { slag: ti.slag } : {}) }));
    else settParam((p) => ({ ...p, vinduType: id, ...(ti?.bredde ? { vinduB: ti.bredde, vinduH: ti.hoyde || p.vinduH, brystning: ti.brystning ?? p.brystning } : {}) }));
  };
  /** Bruk et element fra Elementer-vinduet: velg verktøyet og typen. */
  const brukElement = (v: string, ti: TypeInfo, bibliotek: boolean) => {
    if (modus !== "plan" && modus !== "3d") settModus("plan");
    settAktivVariant(null); settVerktoy(v as Verktoy);
    if (!bibliotek && ["IfcWallType", "IfcSlabType", "IfcDoorType", "IfcWindowType"].includes(ti.klasse)) { velgType(ti.klasse, ti.id, ti); return; }
    const p = ti.p || {};
    if (v === "tak") settParam((x) => ({ ...x, takTypeId: bibliotek ? "" : ti.id, typeNavn: { ...x.typeNavn, tak: bibliotek ? ti.navn : "" }, taktykkelse: ti.tykkelse || x.taktykkelse, taktype: /^Flatt|flatt/.test(ti.navn) ? "flatt" : x.taktype === "flatt" ? "saltak" : x.taktype }));
    else if (v === "glassfasade" && bibliotek) settParam((x) => ({ ...x, typeNavn: { ...x.typeNavn, glassfasade: ti.navn }, glassRute: p.rute, glassLosholt: p.losholt || 0, glassProfil: p.profil, glassDybde: p.dybde }));
    else if (v === "trapp" && bibliotek) settParam((x) => ({ ...x, typeNavn: { ...x.typeNavn, trapp: ti.navn }, trappForm: p.form, trappB: p.bredde, trappMat: p.materiale }));
    else if (v === "rekkverk" && bibliotek) settParam((x) => ({ ...x, typeNavn: { ...x.typeNavn, rekkverk: ti.navn }, rekkverkH: p.hoyde, rekkverkFyll: p.fylling, rekkverkMat: p.materiale }));
    settElementDlg(false); settMelding(t("{0} er valgt. Tegn i planen.", ti.navn));
  };
  const lagreFavoritt = async (navn: string) => {
    const nokler: Record<string, string[]> = {
      vegg: ["veggType", "hoyde", "veggRef", "tegnemaate"], dekke: ["dekkeType"], dor: ["dorType", "dorB", "dorH", "slag"], vindu: ["vinduType", "vinduB", "vinduH", "brystning"],
      tak: ["taktype", "takvinkel", "taktykkelse", "utstikk"], soyle: ["soSystem", "soDim", "soH", "soVinkel", "soBaer", "soUte"], bjelke: ["bjSystem", "bjDim", "bjPos", "bjOk", "bjSk", "bjBaer", "bjUte"],
      kanal: ["kanalSystem", "kanalForm", "kanalD", "kanalB", "kanalH", "kanalZ"], ror: ["rorSystem", "rorD", "rorZ"], ventil: ["ventilSystem", "ventilQ", "ventilD"], glassfasade: ["glassRute", "glassLosholt", "hoyde"],
    };
    const fp: Record<string, unknown> = {}; for (const k of nokler[verktoy] || []) fp[k] = (param as any)[k];
    const ny = { ...favoritter, [verktoy]: [...(favoritter[verktoy] || []), { navn, param: fp }] };
    settFavoritter(ny); await window.vidde.settProfil({ favoritter: ny });
  };
  const slettFavoritt = async (i: number) => { const ny = { ...favoritter, [verktoy]: (favoritter[verktoy] || []).filter((_, j) => j !== i) }; settFavoritter(ny); await window.vidde.settProfil({ favoritter: ny }); };

  const visDel = useCallback((id: string) => { settModus("3d"); setTimeout(() => { tf.current?.settValgt([id]); }, 50); }, []);
  const hentAnnotasjoner = useCallback(async () => {
    if (!etasjeRef.current || !tf.current) return;
    try { const r = await motor("annotasjoner", { etasje: etasjeRef.current }); tf.current.settAnnotasjoner(r.annotasjoner); } catch { /* ingen modell ennå */ }
  }, [motor]);
  useEffect(() => { hentAnnotasjoner(); }, [etasjeId, status, geoTeller, hentAnnotasjoner]);
  useEffect(() => { motor("visninger").then((r) => settVisninger(r.visninger || [])).catch(() => settVisninger([])); }, [motor, status?.sti]);
  // Plantegningen (2D-symboler som på arket) hentes på nytt når modellen, etasjen eller kutthøyden endres
  useEffect(() => {
    if (!tf.current) return;
    if (!plan2d || !etasjeId || !status) { tf.current.settPlanvisning(null); return; }
    let aktiv = true;
    const tid = setTimeout(async () => {
      try { const r = await motor("planvisning", { etasje: etasjeId, kutt: kuttHoyde, konstruksjon: bareKjerne ? "kjerne" : "hele" }); if (aktiv) tf.current?.settPlanvisning(r); } catch { /* ingen modell ennå */ }
    }, 120);
    return () => { aktiv = false; clearTimeout(tid); };
  }, [plan2d, etasjeId, kuttHoyde, status, geoTeller, motor, bareKjerne]);
  useEffect(() => { if (tf.current && etasje) tf.current.settEtasje({ id: etasje.id, kote: etasje.kote, hoyde: etasje.hoyde }); }, [etasje?.id, etasje?.kote]);
  useEffect(() => { if (tf.current) tf.current.festRutenett = rutenett; }, [rutenett]);
  useEffect(() => { tf.current?.settVisRom3d(visRom3d); }, [visRom3d]);
  useEffect(() => { (tf.current as any)?.settKveld?.(kveld); }, [kveld]);
  // punktskyene i prosjektet lastes når prosjektet åpnes
  useEffect(() => { void (async () => { try { const r = await motor("punktskyer", {}); for (const p of (r?.punktskyer || []) as any[]) { try { const d = await motor("lesPunktsky", { sti: p.sti, enhet: p.enhet }); (tf.current as any)?.settPunktsky(p.sti, d.punkter, d.farger); } catch { /* filen er flyttet */ } } } catch { /* */ } })(); }, [status?.etasjer?.map((e) => e.id).join()]);
  // modellvisningen følger prosjektet
  useEffect(() => { void motor("modellvisning", {}).then((r: any) => (tf.current as any)?.settModellvisning?.(r?.skjul || [])).catch(() => {}); }, [status?.etasjer?.map((e) => e.id).join()]);
  // hjelpelinjene følger prosjektet (lastes når et prosjekt åpnes eller etasjene endres)
  useEffect(() => { void motor("hjelpelinjer", {}).then((r: any) => (tf.current as any)?.settHjelpelinjer?.(r?.hjelpelinjer || {})).catch(() => {}); }, [status?.etasjer?.map((e) => e.id).join()]);
  useEffect(() => {
    let aktiv = true;
    (async () => {
      if (!underlag) { tf.current?.settUnderlag(null); return; }
      try {
        if (!underlagData.current || underlagData.current.sti !== underlag.sti) {
          const r = await motor("underlag", { sti: underlag.sti });
          if (r.type === "pdf") {
            const pdfjs = await import("pdfjs-dist");
            pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();
            const bytes = Uint8Array.from(atob(r.data), (c) => c.charCodeAt(0));
            const doc = await pdfjs.getDocument({ data: bytes }).promise; const side = await doc.getPage(1);
            const vp0 = side.getViewport({ scale: 1 }); const k = Math.min(4, 4096 / Math.max(vp0.width, vp0.height));
            const vp = side.getViewport({ scale: k }); const c = document.createElement("canvas"); c.width = vp.width; c.height = vp.height;
            await side.render({ canvasContext: c.getContext("2d")!, viewport: vp, canvas: c } as any).promise;
            underlagData.current = { sti: underlag.sti, bilde: c, pw: vp0.width * 25.4 / 72, ph: vp0.height * 25.4 / 72 };
          } else {
            const bin = atob(r.v); const u8 = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
            underlagData.current = { sti: underlag.sti, linjer: new Float32Array(u8.buffer) };
          }
        }
        if (!aktiv) return;
        const d = underlagData.current!;
        if (d.bilde) tf.current?.settUnderlag({ bilde: d.bilde, bredde: (d.pw! * underlag.skala) / 1000, hoyde: (d.ph! * underlag.skala) / 1000, x: underlag.x, y: underlag.y, rot: underlag.rot, skala: 1, synlighet: underlag.synlighet });
        else tf.current?.settUnderlag({ linjer: d.linjer, x: underlag.x, y: underlag.y, rot: underlag.rot, skala: underlag.skala, synlighet: underlag.synlighet });
      } catch (e) { settFeil(String((e as Error).message)); }
    })();
    return () => { aktiv = false; };
  }, [underlag, motor]);
  useEffect(() => { if (tf.current) { tf.current.settVerktoy(verktoy); }
    // Mal flate virker bare i 3D: bytt til 3D-vinduet i stedet for at klikkene i planen ikke gjør noe
    // nordpilen starter med prosjektets nord, så pilen og sol/skygge peker samme vei
    if (verktoy === "nordpil") void motor("prosjektinfo").then((pi: any) => { if (pi && pi.nordvinkel != null) settParam((q) => ({ ...q, nordVinkel: Number(pi.nordvinkel) || 0 })); }).catch(() => {});
    if ((verktoy as string) === "malflate" && modus === "plan") { settModus("3d"); settMelding(t("Mal flate virker i 3D-vinduet – byttet dit.")); }
  }, [verktoy]);
  const [snudd, settSnudd] = useState(false);
  settImperial((status as any)?.enheter === "imperial");
  const lagreObjekt = (ids: string[]) => {
    if (!ids.length) { settMelding(t("Velg delene som skal bli et objekt først.")); return; }
    settSporsmal({ tittel: t("Lagre som objekt"), tekst: t("Delene lagres som ett objekt i Mitt bibliotek og kan settes inn igjen med Objekt-verktøyet – også i andre prosjekter. Origo blir nederst i midten."), verdi: "", ok: async (navn: string) => {
      if (!navn.trim()) return;
      try { const mappe = await window.vidde.bibliotekMappe(); const r = await motor("lagreSomObjekt", { ids, mappe, navn: navn.trim() }); await hentMittBibl(); settMelding(t("«{0}» er lagret i Mitt bibliotek ({1} deler)", r.navn, r.deler)); }
      catch (e) { settFeil(String((e as Error).message)); }
    } });
  };
  const [spok, settSpok] = useState<"av" | "under" | "over">(() => { try { return (localStorage.getItem("va.spok2") as any) || "under"; } catch { return "under"; } });
  useEffect(() => {
    try { localStorage.setItem("va.spok2", spok); } catch { /* */ }
    const l = [...(status?.etasjer || [])].sort((a, b) => a.kote - b.kote); const i = l.findIndex((e) => e.id === etasjeId);
    const n = spok === "av" || i < 0 ? null : l[spok === "under" ? i - 1 : i + 1];
    tf.current?.settSpokelse(n ? { id: n.id, kote: n.kote } : null);
  }, [spok, etasjeId, status?.etasjer?.map((e) => e.id + e.kote).join()]);
  const snuDeler = async (ids: string[], side: boolean) => {
    const kl = (i: string) => tf.current?.klasseAv(i) || "";
    const vegger = ids.filter((i) => /Wall/.test(kl(i))), aapn = ids.filter((i) => /Door|Window/.test(kl(i)));
    if (!vegger.length && !aapn.length) { settMelding(t("Velg vegger, dører eller vinduer for å snu dem (F).")); return; }
    if (vegger.length && !side) await kjor("snuVegg", { ids: vegger });
    if (aapn.length) { const r = await kjor("snuAapning", { ids: aapn, hva: side ? "venstre_hoyre" : "inn_ut" }); if (r?.ids) tf.current?.settValgt([...vegger, ...r.ids]); }
  };
  useEffect(() => { if (tf.current) tf.current.snudd = snudd; }, [snudd]);
  useEffect(() => { if (tf.current) tf.current.skallArt = param.skallArt as any; }, [param.skallArt]);
  useEffect(() => { if (tf.current) tf.current.vegetasjonLinje = param.vegArt === "hekk"; }, [param.vegArt]);
  useEffect(() => { if (tf.current) tf.current.aapningBredde = verktoy === "vindu" ? param.vinduB : verktoy === "utsparing" ? param.utB / 1000 : param.dorB; }, [verktoy, param.dorB, param.vinduB, param.utB]);
  useEffect(() => {
    if (valgt.length !== 1) { settEgenskaper(null); return; }
    motor("egenskaper", { id: valgt[0] }).then(settEgenskaper).catch(() => settEgenskaper(null));
  }, [valgt, status, motor]);

  // tittel og ulagret-flagg til hovedprosessen
  useEffect(() => {
    if (!status) return;
    const fil = status.sti ? status.sti.split(/[\\/]/).pop() : t("Ikke lagret");
    window.vidde.endret(status.endret, `${status.endret ? "• " : ""}${fil} – ViddeArch`);
  }, [status]);

  // ---------- menyen og hurtigtaster ----------
  const kommando = useCallback(async (id: string) => {
    switch (id) {
      case "ny": settNyttDialog(true); break;
      case "aapne": await aapne(); break;
      case "lagre": await lagre(false); break;
      case "lagreSom": await lagre(true); break;
      case "lagreOgLukk": if (await lagre(false)) await window.vidde.lukkEtterLagring(); break;
      case "angre": if (statusRef.current?.kanAngre) await kjor("angre"); break;
      case "gjorOm": if (statusRef.current?.kanGjorOm) await kjor("gjorOm"); break;
      case "plan": settModus("plan"); break;
      case "3d": settModus("3d"); break;
      case "tilpass": tf.current?.tilpass(); break;
      case "tema": settMork((m) => { window.vidde.settProfil({ tema: m ? "lys" : "mork" }); return !m; }); break;
      case "slett": { const ids = tf.current ? [...tf.current.valgt].filter((i) => !i.startsWith("ref:")) : []; if (ids.length) { await kjor("slett", { ids }); tf.current?.settValgt([]); } break; }
    }
  }, [nyModell, aapne, lagre, kjor]);
  const kommandoRef = useRef(kommando); kommandoRef.current = kommando;
  useEffect(() => { window.viddeMeny.onKommando((id) => kommandoRef.current(id)); }, []);
  useEffect(() => {
    window.viddeMeny.status({ sprak: sprak(), kommandoer: ["ny", "aapne", "lagre", "lagreSom", "angre", "gjorOm", "plan", "3d", "tilpass", "tema"] });
  });
  useEffect(() => {
    const tast = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement)?.closest?.("input, textarea, select")) return;
      const k = e.key.toLowerCase(); const mod = e.ctrlKey || e.metaKey;
      if (mod && k === "s") { e.preventDefault(); kommandoRef.current(e.shiftKey ? "lagreSom" : "lagre"); return; }
      if (mod && k === "o") { e.preventDefault(); kommandoRef.current("aapne"); return; }
      if (mod && k === "n") { e.preventDefault(); kommandoRef.current("ny"); return; }
      if (mod && k === "z") { e.preventDefault(); kommandoRef.current(e.shiftKey ? "gjorOm" : "angre"); return; }
      if (mod && k === "y") { e.preventDefault(); kommandoRef.current("gjorOm"); return; }
      if (mod && k === "g") { e.preventDefault(); const ids = tf.current ? [...tf.current.valgt] : []; if (ids.length) kjor(e.shiftKey ? "opphevGruppe" : "grupper", { ids }); return; }
      if (mod && k === "t") { e.preventDefault(); if (tf.current?.valgt.size) settElInnst(true); else settInnstillinger(true); return; }
      if (mod && k === "f") { e.preventDefault(); settFinnDialog(true); return; }
      if (mod && e.shiftKey && k === "k") { e.preventDefault(); settKommandoSok(true); return; }
      if (mod && e.shiftKey && k === "e") { e.preventDefault(); settEksportDialog(true); return; }
      //: Ctrl+D dra, Ctrl+Shift+D dra en kopi, Ctrl+E roter, Ctrl+M speil, Ctrl+K endre størrelse, Ctrl+9 hev
      if (mod && k === "d") { e.preventDefault(); if (tf.current?.valgt.size) settVerktoy(e.shiftKey ? "kopier" : "flytt"); return; }
      if (mod && k === "e") { e.preventDefault(); if (tf.current?.valgt.size) settVerktoy("roter"); return; }
      if (mod && k === "m") { e.preventDefault(); if (tf.current?.valgt.size) settVerktoy("speil"); return; }
      if (mod && k === "k") { e.preventDefault(); if (tf.current?.valgt.size) endreStorrelseRef.current(); return; }
      if (mod && k === "9") { e.preventDefault(); if (tf.current?.valgt.size) hevRef.current(); return; }
      if (mod && k === "7") { e.preventDefault(); settEtasjeDialog2(true); return; }
      if (mod && k === "a") { e.preventDefault(); tf.current?.velgAlle(); return; }
      if (mod && k === "u") { e.preventDefault(); const ids = tf.current ? [...tf.current.valgt] : []; if (ids.length) aapneMultiRef.current(ids); return; }
      if (mod && e.shiftKey && k === "h") { e.preventDefault(); kommandoRef.current("tilpass"); return; }
      if (e.key === "F1") { e.preventDefault(); settBok({ verktoy }); return; }
      if (e.key === "F2") { e.preventDefault(); settModus("plan"); return; }
      if (e.key === "F3") { e.preventDefault(); settModus("3d"); return; }
      if (e.key === "F4") { e.preventDefault(); settModus("tegning"); return; }
      if (e.key === "F5") { e.preventDefault(); settModus("3d"); if (tf.current?.valgt.size) setTimeout(() => tf.current?.snittboksRundtValgte(), 50); return; }
      if (e.key === "F8") { e.preventDefault(); settModus("lister"); return; }
      if (e.key === "F6") { e.preventDefault(); settModus("kontroll"); return; }
      if (e.key === "F7") { e.preventDefault(); settModus("render"); return; }
      if (mod || e.altKey) return;
      if ((e.key === "Delete" || (e.key === "Backspace" && tf.current?.verktoy === "velg")) && tf.current?.valgt.size && !tf.current?.holderHjorne()) { e.preventDefault(); kommandoRef.current("slett"); return; }
      if (tf.current && tf.current.verktoy !== "velg" && /^[0-9,]$/.test(e.key)) return; // lengde skrives inn
      if (oppsettRef.current === "band") {
        if (!/^[a-z]$/.test(k)) return;
        const naa = Date.now(); const b = toBokstav.current;
        const kode = (b.tid && naa - b.tid < 1500 ? b.tegn : "") + k.toUpperCase();
        if (kode.length === 2) {
          toBokstav.current = { tegn: "", tid: 0 }; settBuffer("");
          const m = TOBOKSTAV[kode]; if (!m) return;
          if (m.startsWith("!")) bandRef.current.bandHandling(m.slice(1));
          else { const p = bandRef.current.postAv(m); if (p) bandRef.current.brukPalett(p); }
        } else { toBokstav.current = { tegn: kode, tid: naa }; }
        return;
      }
      const v = VERKTOY.find((x) => x.tast.toLowerCase() === k); if (v) { settVerktoy(v.id); }
    };
    window.addEventListener("keydown", tast);
    return () => window.removeEventListener("keydown", tast);
  }, []);

  const byttSprak = async (s: Sprak) => { settSprak(s); await window.vidde.settProfil({ sprak: s }); settOmtegn((x) => x + 1); };

  const np = (tf.current as any)?.antallPunkter?.() ?? 0;
  const hint = (() => {
    switch (verktoy) {
      case "velg": return t("Klikk på et element for å velge det. Shift legger til.");
      case "vegg": return buffer || np ? t("Klikk neste punkt, eller skriv lengden i mm og trykk Enter. Esc avslutter.") : t("Klikk startpunktet for veggen.");
      case "dekke": return t("Klikk hjørnene i dekket. Klikk det første punktet eller trykk Enter for å lukke.") + " " + t("Mellomrom + klikk: tryllestav (etter veggene).");
      case "hull": return t("Klikk hjørnene i hullet. Det skjæres i dekket eller taket under. Klikk det første punktet eller trykk Enter for å lukke.");
      case "sproyte" as any: return t("Klikk delen du vil hente innstillingene fra. De valgte delene av samme slag får typen og målene.");
      case "pipette": return t("Klikk på en del for å hente typen og innstillingene.");
      case "malflate" as any: return t("Klikk på en flate i 3D. Flaten får materialet og fargen du har valgt, uten at delen eller typen endres.");
      case "del": return t("Klikk på veggen der den skal deles.");
      case "forleng" as any: return t("Vegg: klikk veggen som skal forlenges eller kuttes, så veggen den skal møte. 2D-linje: klikk nær enden som skal forlenges, så linjen eller veggen den skal treffe.");
      case "trim": return t("Klikk på den delen av en 2D-linje, et dekke, et rom eller en skravur som skal bort. Den kuttes langs kryssende linjer og veggflater.");
      case "vinkelmaal": return np === 0 ? t("Klikk toppunktet i vinkelen.") : np === 1 ? t("Klikk et punkt på første arm.") : t("Klikk et punkt på andre arm.");
      case "radiusmaal": return np === 0 ? t("Klikk sentrum.") : t("Klikk et punkt på buen.");
      case "rampe": return np ? t("Klikk der rampen slutter øverst.") : t("Klikk der rampen begynner nederst, på senterlinjen.");
      case "carport": return t("Klikk to motsatte hjørner. Stolper, dragere og tak lages som én gruppe.");
      case "hotspot": return t("Klikk der festepunktet skal stå. Det kan festes til når du tegner, men kommer ikke med på tegningene.");
      case "kjokken": return t("Klikk start og slutt langs veggen. Skapene settes mot veggen og vender inn i rommet.");
      case "garderobe": return t("Klikk start og slutt langs veggen. Garderobeskapene settes mot veggen og vender inn i rommet.");
      case "sjakt": return t("Klikk hjørnene i sjakten. Den går fra denne etasjen opp gjennom alle dekker og tak til etasjen du har valgt.");
      case "balkong": return t("Klikk hjørnene i balkongen. Kanter mot vegg får ikke rekkverk. Klikk det første punktet eller trykk Enter for å lukke.");
      case "pipe": return t("Klikk der pipa skal stå. Den går fra etasjen opp gjennom dekker og tak.");
      case "himling": return t("Klikk hjørnene i himlingen. Klikk det første punktet eller trykk Enter for å lukke.");
      case "terreng": return t("Klikk hjørnene i tomten/terrenget. Legg til høydepunkter etterpå med Høydepunkt.");
      case "grense": return t("Klikk hjørnene i eiendomsgrensen. Klikk det første punktet eller trykk Enter for å lukke.");
      case "nabobygg": return t("Klikk hjørnene i nabobygget. Sett mønehøyden i infoboksen.");
      case "vei": return t("Klikk punktene langs veikanten. Trykk Enter for å avslutte.");
      case "flyttHjorne" as any: return t("Klikk der hjørnet skal ligge. Delete fjerner hjørnet, Esc avbryter.");
      case "nyttHjorne" as any: return t("Klikk der det nye hjørnet skal ligge. Esc avbryter. Tips: hold Alt når du tar tak i kanten for å forskyve hele kanten, eller Shift for å gjøre kanten til en bue.");
      case "maalLinje" as any: return t("Dra målelinjen ut eller inn og slipp (eller klikk). Esc avbryter.");
      case "maalTekst" as any: return t("Flytt teksten langs målelinjen og slipp. Esc avbryter.");
      case "maalpunkt" as any: return maalMal.current?.fjern ? t("Klikk på punktet som skal fjernes fra målekjeden. Esc avslutter.") : t("Klikk punktene som skal legges til i målekjeden. Esc avslutter.");
      case "maalPunkt" as any: return t("Flytt målepunktet og slipp. Esc avbryter.");
      case "bueKant" as any: return t("Klikk et punkt som buen skal gå gjennom. Esc avbryter.");
      case "forskyvKant" as any: return t("Klikk der kanten skal ligge. Nabokantene beholder retningen. Esc avbryter.");
      case "detalj": return t("Klikk to hjørner for detaljrammen. Detaljtegningen kommer i Tegningsboken med alle sjikt.");
      case "sirkel": return t("Klikk sentrum, så et punkt på sirkelen (eller skriv radius).");
      case "spline": return t("Klikk punktene kurven skal gå gjennom. Trykk Enter for å avslutte.");
      case "utsparing" as any: return t("Klikk på veggen der utsparingen eller nisjen skal stå (midten).");
      case "fall" as any: return param.fallMedDusj ? t("Klikk der sluket skal stå, så to hjørner av dusjsonen.") : t("Klikk der sluket skal stå. Rommet finnes fra veggene.");
      case "bilde" as any: return param.bildeData ? t("Klikk nedre venstre hjørne, så bredden. Høyden følger bildet.") : t("Velg bildefilen først (knappen «Velg bilde …» i verktøylinjen).");
      case "innvendig" as any: return t("Klikk inne i et rom. Hver vegg blir et oppriss med markør i planen.");
      case "skall" as any: return param.skallArt === "kuppel" ? t("Klikk sentrum, så kanten av kuppelen.") : t("Klikk start og slutt på spennet (buen), så lengden på tønnetaket.");
      case "morph" as any: return t("Klikk hjørnene i formen. Klikk første punkt eller Enter for å lukke.");
      case "innmaal" as any: return t("Klikk to punkter på tvers av rommene. Alle veggflater linjen krysser, måles.");
      case "landskap" as any: return param.lArt === "stottemur" ? t("Klikk punktene langs muren. Enter avslutter. Terrenget ligger på venstre side av tegneretningen.") : param.lArt === "gjerde" ? t("Klikk punktene langs gjerdet. Enter avslutter.") : param.lArt === "parkering" ? t("Klikk langs kjørebanen. Enter avslutter.") : t("Klikk punktene langs kantsteinen. Enter avslutter. Den følger terrenget.");
      case "terrengflate" as any: return t("Klikk hjørnene i flaten. Klikk første punkt eller Enter for å lukke.");
      case "vegetasjon" as any: return param.vegArt === "hekk" ? t("Klikk start og slutt på hekken.") : t("Klikk der treet eller busken skal stå. Den settes på terrenget.");
      case "takopplett" as any: return t("Klikk på takflaten der fronten av opplettet skal stå (midten). Vanger, tak, vindu og åpning i taket lages automatisk.");
      case "takvindu": return t("Klikk på takflaten der takvinduet skal sitte (midten). Åpningen gjennom taket lages automatisk.");
      case "sonegrense": return t("Klikk punktene der rommet skal deles, fra vegg til vegg. Trykk Enter for å avslutte. Bruk så Rom med «klikk i rom» på hver side.");
      case "terrengpunkt": return t("Klikk der høydepunktet skal stå. Koten settes i infoboksen.");
      case "tak": return t("Klikk hjørnene i takflaten. Første kant er takfoten. Enter lukker.");
      case "soyle": return t("Klikk der søylen skal stå.");
      case "bjelke": return np ? t("Klikk sluttpunktet.") : t("Klikk startpunktet.");
      case "trapp": {
        const tot = param.trappForm === "U" ? 4 : param.trappForm === "L" ? 3 : 2;
        if (!np) return t("Klikk der trappen begynner nederst, på senterlinjen.");
        return np + 1 < tot ? t("Klikk midt i reposet der trappen svinger.") : t("Klikk der trappen slutter øverst.");
      }
      case "rekkverk": return t("Klikk punktene langs rekkverket. Enter avslutter.");
      case "rom": return t("Klikk inne i et rom omsluttet av vegger.");
      case "objekt": return t("Klikk der objektet skal stå.");
      case "dor": case "vindu": return t("Pek på en vegg og klikk for å sette inn.");
      case "flytt": return valgt.length ? (np ? t("Klikk punktet du flytter til.") : t("Klikk punktet du flytter fra.")) : t("Velg det som skal flyttes først.");
      case "kopier": return valgt.length ? (np ? t("Klikk der kopien skal ligge.") : t("Klikk punktet du kopierer fra.")) : t("Velg det som skal kopieres først.");
      case "speil": return valgt.length ? (np ? t("Klikk det andre punktet på speilaksen.") : t("Klikk det første punktet på speilaksen.")) : t("Velg det som skal speiles først.");
      case "maal": return [t("Klikk første punkt."), t("Klikk andre punkt. Hold Ctrl for å legge til flere punkter i en målekjede."), t("Klikk der målelinjen skal ligge – eller Ctrl-klikk neste punkt i kjeden.")][Math.min(np, 2)] || "";
      case "tekst": return t("Klikk der teksten skal stå.");
      case "sky": return t("Klikk hjørnene rundt det som er endret. Enter lukker skyen.");
      case "snitt": return np ? t("Klikk sluttpunktet. Snittet ser mot venstre side av linjen.") : t("Klikk startpunktet for snittlinjen.");
      case "maal3d" as any: return t("Klikk to punkter på modellen i 3D. Punktet fester seg til nærmeste hjørne. Esc fjerner målene.");
      case "fasade": return np ? t("Klikk sluttpunktet. Fasaden ser mot venstre side av linjen (mot bygget).") : t("Klikk startpunktet for fasadelinjen, foran den delen av bygget du vil vise.");
      case "elektro": return t("Klikk der punktet skal sitte. Høyden er over gulvet.");
      case "kabel": return t("Klikk punktene langs kabelføringen. Enter avslutter.");
      case "kanal": case "ror": return t("Klikk punktene langs føringen. Bend lages i knekkene. Enter avslutter.");
      case "ventil": return t("Klikk der ventilen skal sitte i taket.");
      case "stige" as any: return t("Klikk der stigeledningen skal gå. Den går fra gulvet i denne etasjen til taket i etasjen du har valgt.");
      case "aggregat": return t("Klikk der aggregatet skal stå.");
      case "glassfasade": return np ? t("Klikk sluttpunktet for glassfasaden.") : t("Klikk startpunktet for glassfasaden.");
      case "akse": return np ? t("Klikk sluttpunktet for aksen.") : t("Klikk startpunktet for aksen. Aksene nummereres fortløpende.");
      case "etikett": return np ? t("Klikk der etiketten skal stå.") : t("Klikk på delen etiketten skal vise.");
      case "kote": return t("Klikk der kotemålet skal stå. Høyden hentes fra modellen.");
      case "nordpil": return t("Klikk der nordpilen skal stå. Retningen følger prosjektets nordvinkel.");
      case "nord" as any: return np ? t("Klikk et punkt rett mot nord.") : t("Pek ut nord: klikk et punkt, så et punkt rett mot nord (for eksempel langs nordpilen på kartunderlaget).");
      case "bue": return [t("Klikk startpunktet for buen."), t("Klikk et punkt på buen."), t("Klikk sluttpunktet for buen.")][np] || "";
      case "linje": return param.linjeForm === "polylinje" ? t("Klikk punktene langs linjen. Trykk Enter for å avslutte.") : param.linjeForm === "rotert" ? [t("Klikk starten på en kant."), t("Klikk slutten på kanten."), t("Klikk bredden.")][np] || "" : (np ? t("Klikk det motsatte hjørnet.") : t("Klikk det første hjørnet."));
      case "skravur": return t("Klikk hjørnene i flaten som skal skraveres. Klikk første punkt eller Enter for å lukke.");
      case "sone": return param.soneType === "fri" || String(param.soneType).startsWith("band") ? (np ? t("Klikk det motsatte hjørnet av sonen.") : t("Klikk det første hjørnet av sonen.")) : t("Klikk der sonen skal ligge (midten).");
      case "hjelpelinje": return t("Klikk to punkter. Med avstand blir linjen parallell, forskjøvet til venstre for retningen du klikket.");
      case "roter": return valgt.length ? [t("Klikk dreiepunktet."), t("Klikk retningen du dreier fra."), t("Klikk retningen du dreier til.")][np] || "" : t("Velg det som skal roteres først.");
    }
  })();

  useEffect(() => { if (status) motor("verktoytyper").then((r: any) => settVtyper(r.typer || {})).catch(() => {}); }, [!!status, motor]);
  useEffect(() => { if (status) motor("rammeverk").then((r: any) => r && settRammeverk(r)).catch(() => {}); }, [status?.sti, !!status, motor]);
  const typerAv = (k: string) => (status?.typer || []).filter((x) => x.klasse === k);

  // ---------- skjermbildet ----------
  // ---------- menylinje og hurtigmeny ----------
  const verktoyPunkter = (g: number): MenyPunkt[] => VERKTOY.filter((v) => v.gruppe === g).map((v) => ({ navn: t(v.navn), ikon: v.ikon, tast: v.tast || undefined, haket: verktoy === v.id, gjor: () => { settModus(v.id === "maal3d" ? "3d" : "plan"); settVerktoy(v.id); } }));
  const valgteIds = () => (tf.current ? [...tf.current.valgt].filter((i) => !i.startsWith("ref:")) : []);
  const alleKommandoer = (): Kommando[] => {
    const ut: Kommando[] = [];
    const gaa = (pk: MenyPunkt[], sti: string) => { for (const p of pk) { if (p.skille) continue; if (p.under) gaa(p.under, sti + " › " + p.navn); else if (p.gjor) ut.push({ navn: p.navn, sti, tast: p.tast, av: p.av, gjor: p.gjor }); } };
    for (const m of menyer) gaa(m.punkter, m.navn);
    for (const v of VERKTOY) if (!ut.some((k) => k.navn === t(v.navn))) ut.push({ navn: t(v.navn), sti: t("Verktøy"), tast: v.tast || undefined, gjor: () => { settModus(v.id === "maal3d" ? "3d" : "plan"); settVerktoy(v.id); } });
    return ut;
  };
  bandRef.current = { postAv, bandHandling, brukPalett: (p) => void brukPalett(p) };
  brukVisningRef.current = async (v: any) => {
          if (v.etasje) settEtasjeId(v.etasje);
          if (typeof v.kutt === "number") settKuttHoyde(v.kutt);
          if (v.synligeLag) { const lag = await motor("lagliste"); for (const l of lag.lag) { const skal = v.synligeLag.includes(l.navn); if (skal !== l.synlig) await kjor("settLaginnstilling", { navn: l.navn, synlig: skal }); } const ny = await motor("lagliste"); brukLag(ny.lag); }
          if (v.pennsett) await kjor("settPennsett", { navn: v.pennsett });
          settModus(v.modus === "3d" ? "3d" : "plan"); setTimeout(() => tf.current?.settKameraTilstand(v.kamera), 150);
  };
  lagreVisningRef.current = () => settSporsmal({ tittel: t("Lagre visning"), tekst: t("Lagrer etasje, kamera, synlige lag og pennsett. Visningen følger prosjektfila."), verdi: "", ok: async (navn) => {
        if (!navn.trim() || !tf.current) return;
        const lag = await motor("lagliste").catch(() => null); const pen = await motor("pennsett").catch(() => null);
        const r = await kjor("lagreVisning", { visning: { navn: navn.trim(), modus: tf.current.modus, etasje: etasjeId, kutt: kuttHoyde, kamera: tf.current.kameraTilstand(),
          synligeLag: lag ? lag.lag.filter((l: any) => l.synlig).map((l: any) => l.navn) : null, pennsett: pen?.aktiv || null } });
        if (r?.visninger) settVisninger(r.visninger);
      } });
  const menyer: { navn: string; punkter: MenyPunkt[] }[] = [
    { navn: t("Fil"), punkter: [
      { navn: t("Nytt prosjekt"), tast: "Ctrl+N", gjor: () => kommando("ny") },
      { navn: t("Åpne …"), tast: "Ctrl+O", gjor: () => kommando("aapne") },
      { navn: t("Terreng fra målepunkter (CSV, XYZ, LandXML) …"), av: !status, gjor: async () => {
        const sti = await window.vidde.velgFil([{ name: t("Målepunkter"), extensions: ["csv", "txt", "xyz", "xml", "landxml"] }]); if (!sti) return;
        const r = await kjor("terrengFraFil", { sti });
        if (r) { settMelding(t("Terreng fra {0} punkter (kote {1}–{2}){3}.", r.punkter, String(r.min).replace(".", ","), String(r.maks).replace(".", ","), r.kart ? t(", omregnet fra kartkoordinater") : "")); window.dispatchEvent(new Event("va-last-hele")); }
      } },
      { navn: t("Høydekurver …"), av: !status, gjor: () => settHkDlg(true) },
      { navn: t("Vegger fra plantegning (DWG/DXF) …"), gjor: async () => {
        if (!etasjeId) return;
        const sti = await (((window as any).__vaVelgFil as typeof window.vidde.velgFil) || window.vidde.velgFil)([{ name: "DWG, DXF", extensions: ["dwg", "dxf"] }]); if (!sti) return;
        settMelding(t("Finner vegger i tegningen …"));
        const r = await kjor("planTilVegger", { sti, etasje: etasjeId }); settMelding("");
        if (r) { brukStatus(r.status); await lastHele(); settMelding(t("{0} vegger, {1} dører og {2} vinduer fra plantegningen.", r.vegger, r.dorer, r.vinduer)); setTimeout(() => settMelding(""), 6000); } } },
      { navn: t("IFC-kvalitet …"), gjor: () => settKvalDlg(true) },
      { navn: t("IFC-sjekk og reparasjon …"), gjor: () => { void aapneSjekk(); } },
      { navn: t("Åpne IFC fra annet program og konverter …"), gjor: async () => {
        const sti = await (((window as any).__vaVelgFil as typeof window.vidde.velgFil) || window.vidde.velgFil)([{ name: "IFC", extensions: ["ifc"] }]); if (!sti) return;
        try { settMelding(t("Leser fila …")); const a = await motor("ifcAnalyse", { sti }); settMelding(""); settKonvDlg({ sti, analyse: a }); } catch (e) { settMelding(""); settFeil(String((e as Error).message)); } } },
      { skille: true, navn: "" },
      { navn: t("Lagre"), tast: "Ctrl+S", gjor: () => kommando("lagre") },
      { navn: t("Lagre som …"), tast: "Ctrl+Shift+S", gjor: () => kommando("lagreSom") },
      { navn: t("Eksporter …"), tast: "Ctrl+Shift+E", gjor: () => settEksportDialog(true) },
      { navn: t("Punktsky …"), gjor: async () => {
        const sti = await window.vidde.velgFil([{ name: t("Punktsky"), extensions: ["las", "ply", "xyz", "pts", "txt", "csv", "asc"] }]); if (!sti) return;
        settMelding(t("Leser punktskyen …"));
        try { const r = await kjor("leggTilPunktsky", { sti }); if (r?.sky) { (tf.current as any)?.settPunktsky(sti, r.sky.punkter, r.sky.farger); settMelding(t("Punktsky «{0}»: {1} punkter vises (av {2}). Snitt ved kutthøyden i planen.", r.sky.navn, r.sky.antall.toLocaleString("nb-NO"), r.sky.originalt.toLocaleString("nb-NO"))); } }
        catch (e) { settFeil(String((e as Error).message)); } } },
      { skille: true, navn: "" },
      { navn: t("Prosjektinformasjon …"), gjor: () => settProsjektDialog(true) },
      { navn: t("Bruksenheter …"), gjor: () => settBeDialog(true) },
      { navn: t("Importer møbler og utstyr …"), gjor: () => settImportDialog({}) },
      { navn: t("Tegninger til byggesøknad …"), gjor: () => settSoknadDialog(true) },
      { skille: true, navn: "" },
      { navn: t("Tegninger og eksport"), tast: "F4", gjor: () => settModus("tegning") },
      { navn: t("Lister og regneark"), tast: "F8", gjor: () => settModus("lister") },
      { navn: t("Referansemodeller og BCF"), tast: "F6", gjor: () => settModus("kontroll") },
    ] },
    { navn: t("Rediger"), punkter: [
      { navn: t("Angre"), tast: "Ctrl+Z", av: !status?.kanAngre, gjor: () => kommando("angre") },
      { navn: t("Gjør om"), tast: "Ctrl+Shift+Z", av: !status?.kanGjorOm, gjor: () => kommando("gjorOm") },
      { skille: true, navn: "" },
      { navn: t("Slett"), tast: "Del", av: !valgt.length, gjor: () => kommando("slett") },
      { navn: t("Velg alt"), tast: "Ctrl+A", gjor: () => tf.current?.velgAlle() },
      { navn: t("Snu (vegg, dør, vindu)"), tast: "F", av: !valgt.length, gjor: () => snuDeler(valgt, false) },
      { navn: t("Bytt hengselside"), tast: "Shift+F", av: !valgt.length, gjor: () => snuDeler(valgt, true) },
      { navn: t("Dra"), tast: "Ctrl+D", av: !valgt.length, gjor: () => settVerktoy("flytt") },
      { navn: t("Dra en kopi"), tast: "Ctrl+Shift+D", av: !valgt.length, gjor: () => settVerktoy("kopier") },
      { navn: t("Roter"), tast: "Ctrl+E", av: !valgt.length, gjor: () => settVerktoy("roter") },
      { navn: t("Speil"), tast: "Ctrl+M", av: !valgt.length, gjor: () => settVerktoy("speil") },
      { navn: t("Hev …"), tast: "Ctrl+9", av: !valgt.length, gjor: () => hevRef.current() },
      { navn: t("Multipliser …"), tast: "Ctrl+U", av: !valgt.length, gjor: () => aapneMulti(valgt) },
      { navn: t("Del opp i 2D"), av: !valgt.length || modus !== "plan", gjor: async () => { const r = await kjor("eksploder", { ids: valgt, etasje: etasjeId }); if (r?.annotasjoner) tf.current?.settAnnotasjoner(r.annotasjoner); if (r?.nye != null) settMelding(t("{0} 2D-elementer laget. Originalen er fjernet (Ctrl+Z angrer).", r.nye)); } },
      { navn: t("Endre størrelse …"), tast: "Ctrl+K", av: !valgt.length, gjor: () => endreStorrelseRef.current() },
      { navn: t("Skaler …"), av: !valgt.length, gjor: () => settSporsmal({ tittel: t("Skaler"), tekst: t("Faktor eller prosent (1,5 eller 150 %). Vegger beholder tykkelsen, dører og vinduer beholder størrelsen og flyttes med. Skaleres fra nederste venstre hjørne av utvalget."), verdi: "1,5", ok: async (sv) => {
        const txt = sv.replace(",", ".").trim(); let f = parseFloat(txt); if (txt.endsWith("%")) f = f / 100;
        if (!(f > 0)) { settFeil(t("Skriv en faktor, f.eks. 1,5 eller 150 %")); return; }
        await kjor("skaler", { ids: valgt, faktor: f });
      } }) },
      { navn: t("Legg øverst"), av: !valgt.length, gjor: () => kjor("visningsrekkefolge", { ids: valgt, hvor: "overst" }) },
      { navn: t("Legg nederst"), av: !valgt.length, gjor: () => kjor("visningsrekkefolge", { ids: valgt, hvor: "nederst" }) },
      { navn: t("Kopier til etasjer …"), av: !valgt.length, gjor: () => settEtasjeDialog(true) },
      { navn: t("Moduler (like leiligheter) …"), gjor: () => settModulDialog(true) },
      { navn: t("Velg alle av samme type"), av: valgt.length !== 1, gjor: async () => { const r = await motor("sammeType", { id: valgt[0] }); tf.current?.settValgt(r.ids); } },
      { navn: t("Finn og velg …"), tast: "Ctrl+F", gjor: () => settFinnDialog(true) },
      { skille: true, navn: "" },
      { navn: t("Hev/senk …"), av: !valgt.length, gjor: () => settSporsmal({ tittel: t("Hev/senk valgte deler"), tekst: t("Positiv verdi hever, negativ senker."), enhet: "mm", verdi: "0", tall: true, ok: (v) => kjor("flytt", { ids: valgt, dx: 0, dy: 0, dz: Number(v) / 1000 }) }) },
      { navn: t("Juster"), av: valgt.length < 2, under: [
        { navn: t("Venstre kant"), gjor: () => kjor("juster", { ids: valgt, kant: "venstre" }) },
        { navn: t("Høyre kant"), gjor: () => kjor("juster", { ids: valgt, kant: "hoyre" }) },
        { navn: t("Øvre kant"), gjor: () => kjor("juster", { ids: valgt, kant: "topp" }) },
        { navn: t("Nedre kant"), gjor: () => kjor("juster", { ids: valgt, kant: "bunn" }) },
        { navn: t("Midt vannrett"), gjor: () => kjor("juster", { ids: valgt, kant: "midtY" }) },
        { navn: t("Midt loddrett"), gjor: () => kjor("juster", { ids: valgt, kant: "midtX" }) },
      ] },
      { navn: t("Fordel"), av: valgt.length < 3, under: [
        { navn: t("Lik avstand vannrett"), gjor: () => kjor("fordel", { ids: valgt, akse: "x" }) },
        { navn: t("Lik avstand loddrett"), gjor: () => kjor("fordel", { ids: valgt, akse: "y" }) },
      ] },
      { navn: t("Avrund hjørner …"), av: valgt.length !== 1, gjor: () => settSporsmal({ tittel: t("Avrund hjørner"), tekst: t("Gjelder alle hjørnene i flaten. Angre (Ctrl+Z) hvis resultatet ikke ble som ønsket."), enhet: "mm", verdi: "500", tall: true, ok: (v) => kjor("avrundHjorner", { id: valgt[0], radius: Number(v) / 1000 }) }) },
      { navn: t("Hull i bjelke …"), av: valgt.length !== 1 || !/Beam/.test(tf.current?.klasseAv(valgt[0]) || ""), gjor: () => settBjh({ id: valgt[0], form: "rund", d: "110", b: "200", h: "120", avst: "1000", senter: "" }) },
      { navn: t("Hjørnevindu …"), av: valgt.length !== 2, gjor: () => settHjv({ ids: valgt, b1: "1500", b2: "1500", h: "1400", br: "800", plass: "senter" }) },
      { navn: t("Bytt gjennomgående vegg i hjørnet"), av: valgt.length !== 1, gjor: () => kjor("byttGjennomgaende", { id: valgt[0] }) },
      { navn: t("Avrund vegghjørne …"), av: valgt.length !== 2, gjor: () => settSporsmal({ tittel: t("Avrund vegghjørne"), tekst: t("Velg to vegger som møtes i et hjørne. Veggene kortes inn og en buet vegg av samme type settes inn mellom dem. Radien måles til referanselinjen."), enhet: "mm", verdi: "1500", tall: true, ok: (v) => kjor("avrundVegghjorne", { id1: valgt[0], id2: valgt[1], radius: Number(v) / 1000 }) }) },
      { navn: t("Fas hjørner …"), av: valgt.length !== 1, gjor: () => settSporsmal({ tittel: t("Fas hjørner"), tekst: t("Avstanden fra hjørnet langs hver kant."), enhet: "mm", verdi: "300", tall: true, ok: (v) => kjor("avrundHjorner", { id: valgt[0], radius: Number(v) / 1000, fas: true }) }) },
      { skille: true, navn: "" },
      { navn: t("Lås"), av: !valgt.length, gjor: () => kjor("las", { ids: valgt, last: true }) },
      { navn: t("Lås opp"), av: !valgt.length, gjor: () => kjor("las", { ids: valgt, last: false }) },
      { skille: true, navn: "" },
      ...verktoyPunkter(4),
    ] },
    { navn: t("Vis"), punkter: [
      { navn: t("Modellvisning …"), gjor: () => settMvoDialog(true) },
      { navn: t("Avstandshjelp"), haket: avstHjelp, gjor: () => settAvstHjelp((v) => !v) },
      { navn: t("Verktøykasse som liste"), haket: verktoyStil === "liste", gjor: () => { const ny = verktoyStil === "liste" ? "ikoner" : "liste"; settVerktoyStil(ny); try { localStorage.setItem("va.verktoystil", ny); } catch { /* */ } settVerktoyB(ny === "liste" ? 168 : 84); } },
      { navn: t("Stenderverk og sperrer automatisk"), haket: rammeverk.auto, gjor: async () => { const r = await kjor("settRammeverk", { auto: !rammeverk.auto }); if (r) settRammeverk(r); } },
      { navn: t("Vis bare trevirket (skjul vegger, dekker og tak)"), gjor: async () => {
        const r: any = await motor("modellvisning", {}); const na: string[] = r?.skjul || []; const bare = ["vegger", "dekker", "tak", "kledning"];
        const paa = bare.every((k) => na.includes(k));
        await kjor("settModellvisning", { skjul: paa ? na.filter((k) => !bare.includes(k)) : Array.from(new Set([...na, ...bare])) }); } },
      { navn: t("Bygg alt trevirke på nytt"), gjor: async () => { const r = await kjor("byggRammeverkPaaNytt", {}); if (r) settMelding(t("{0} deler med trevirke er bygget på nytt.", r.bygget)); } },
      { navn: t("Vis stenderverk og sperrer i plan og snitt"), haket: rammeverk.vis2d, gjor: async () => { const r = await kjor("settRammeverk", { vis2d: !rammeverk.vis2d }); if (r) settRammeverk(r); } },
      { navn: t("Plan"), tast: "F2", haket: modus === "plan", gjor: () => settModus("plan") },
      { navn: t("3D-vindu"), tast: "F3", haket: modus === "3d", gjor: () => settModus("3d") },
      { navn: t("Tegninger"), tast: "F4", haket: modus === "tegning", gjor: () => settModus("tegning") },
      { navn: t("Lister"), tast: "F8", haket: modus === "lister", gjor: () => settModus("lister") },
      { navn: t("Kontroll"), tast: "F6", haket: modus === "kontroll", gjor: () => settModus("kontroll") },
      { navn: t("Render"), tast: "F7", haket: modus === "render", gjor: () => settModus("render") },
      { skille: true, navn: "" },
      { navn: t("Vis alt"), tast: "Ctrl+Shift+H", gjor: () => kommando("tilpass") },
      { navn: t("Sol og skygge …"), haket: solPanel, gjor: () => { if (solPanel) { settSolPanel(false); tf.current?.settSol(null); } else { settModus("3d"); settSolPanel(true); } } },
      { navn: t("Snittboks i 3D"), haket: snittboks, gjor: () => { if (snittboks) tf.current?.settSnittboks(null); else { settModus("3d"); setTimeout(() => tf.current?.settSnittboks("modell"), 50); } } },
      { navn: t("3D av valgte deler"), tast: "F5", av: !valgt.length, gjor: () => { settModus("3d"); setTimeout(() => tf.current?.snittboksRundtValgte(), 50); } },
      { skille: true, navn: "" },
      ...[1, 1.25, 1.5, 1.75, 2].map((z) => ({ navn: t("Grensesnitt {0} %", Math.round(z * 100)), haket: Math.abs(uiZoom - z) < 0.01, gjor: () => settUiZoom(z) })),
      { navn: t("Standard panelbredder"), gjor: () => { settVerktoyB(84); settSideB(300); } },
      { skille: true, navn: "" },
      { navn: t("Lagre visning …"), av: !status, gjor: () => lagreVisningRef.current() },
      { navn: t("Visninger"), av: !visninger.length, under: [
        ...visninger.map((v: any) => ({ navn: v.navn, gjor: () => void brukVisningRef.current(v) })),
        { skille: true, navn: "" },
        ...visninger.filter((v: any) => v.modus === "plan").map((v: any) => ({ navn: t("Målestokk for «{0}» (1:{1}) …", v.navn, v.skala || 100), gjor: () => settSporsmal({ tittel: t("Målestokk for visningen"), tekst: t("Visningen legges på arkene med denne målestokken (skriv f.eks. 50 for 1:50)."), verdi: String(v.skala || 100), ok: async (sv) => {
          const n = parseInt(sv, 10); if (!(n >= 1 && n <= 5000)) { settFeil(t("Skriv målestokken som et tall, f.eks. 100")); return; }
          const r = await kjor("lagreVisning", { visning: { ...v, skala: n } }); if (r?.visninger) settVisninger(r.visninger);
        } }) })),
        { skille: true, navn: "" },
        ...visninger.filter((v: any) => v.modus === "plan").map((v: any) => ({ navn: t("Renovering og fase for «{0}»", v.navn), under: [
          ...([["", "Alt, uten tegnestil"], ["alle", "Alt med tegnestil"], ["eksisterende", "Før (eksisterende og rives)"], ["ny", "Etter (eksisterende og nytt)"]] as const).map(([k, n]) => ({ navn: t(n), haket: (v.renovering || "") === k, gjor: async () => { const r = await kjor("lagreVisning", { visning: { ...v, renovering: k } }); if (r?.visninger) settVisninger(r.visninger); } })),
          ...((faseInfo?.faser || []) as string[]).flatMap((fn, i) => (["vis", "ferdig", "for", "ny"] as const).map((fl) => ({ navn: `${fn}: ${t(faseInfo.filtre[fl])}`, haket: v.renovering === `fase:${i}:${fl}`,
            gjor: async () => { const r = await kjor("lagreVisning", { visning: { ...v, renovering: `fase:${i}:${fl}` } }); if (r?.visninger) settVisninger(r.visninger); } }))),
        ] })),
        { skille: true, navn: "" },
        ...visninger.map((v: any) => ({ navn: t("Slett «{0}»", v.navn), gjor: async () => { const r = await kjor("slettVisning", { navn: v.navn }); if (r?.visninger) settVisninger(r.visninger); } })),
      ] },
      { navn: t("Visningsmaler …"), av: !status, gjor: () => settMalDlg(true) },
      { navn: t("Fase i 3D"), av: !status || !faseInfo, under: [
        { navn: t("Alle deler"), haket: !fase3d, gjor: () => { settFase3d(""); (tf.current as any)?.settModellvisning?.([]); } },
        ...((faseInfo?.faser || []) as string[]).flatMap((fn, i) => (["ferdig", "vis", "for", "ny"] as const).map((fl) => ({ navn: `${fn}: ${t(faseInfo.filtre[fl])}`, haket: fase3d === `${i}:${fl}`,
          gjor: async () => { const r = await motor("faseStatus", { fase: i, filter: fl }); settFase3d(`${i}:${fl}`); (tf.current as any)?.settModellvisning?.(r.skjul); } }))),
      ] },
      { navn: t("Plansymboler"), haket: plan2d, gjor: () => settPlan2d(!plan2d) },
      { navn: t("Skyggediagram på ark …"), av: !status, gjor: () => settSkyggeDlg(true) },
      { navn: t("Mål fra planen i 3D"), haket: maalI3d, gjor: () => { const v = !maalI3d; settMaalI3d(v); try { localStorage.setItem("va-maal3d", v ? "1" : "0"); } catch { /* */ } } },
      { navn: t("Vis skjulte operatorer"), haket: visOp, gjor: () => { settVisOp(!visOp); tf.current?.settVisOperatorer(!visOp); } },
      { navn: t("Vis etasjen under (konturer)"), haket: spok === "under", gjor: () => settSpok(spok === "under" ? "av" : "under") },
      { navn: t("Vis etasjen over (konturer)"), haket: spok === "over", gjor: () => settSpok(spok === "over" ? "av" : "over") },
      { navn: t("Bare kjerne (delvis konstruksjon)"), haket: bareKjerne, gjor: () => { settBareKjerne(!bareKjerne); if (!plan2d) settPlan2d(true); } },
      { navn: t("Sporing"), haket: sporing, gjor: () => settSporing(!sporing) },
      { navn: t("Rutenett"), haket: rutenett, gjor: () => settRutenett(!rutenett) },
      { skille: true, navn: "" },
      { navn: mork ? t("Lyst tema") : t("Mørkt tema"), gjor: () => kommando("tema") },
    ] },
    { navn: t("Design"), punkter: [...verktoyPunkter(1), { skille: true, navn: "" }, { navn: t("Typer og sjikt …"), gjor: () => settTypebeh("IfcWallType") },
      { navn: t("Etasjeinnstillinger …"), tast: "Ctrl+7", gjor: () => settEtasjeDialog2(true) },
      { navn: t("Hjørnekasser …"), gjor: () => settHjkDialog(true) },
      { navn: t("Designalternativer …"), gjor: () => settAltDlg(true) },
      { navn: t("Lagre utvalg som objekt …"), av: !valgt.length, gjor: () => lagreObjekt(valgt) },
      { navn: t("Bolske operasjoner …"), gjor: () => settBolsk(true) },
      { navn: t("Fundament under valgte vegger …"), av: !valgt.length, gjor: () => settSporsmal({ tittel: t("Fundament"), tekst: t("Ringmur 250 mm i lettklinker langs ytterkanten av veggene, med såle 500 × 200 mm i betong under. Skriv dybden fra terreng til underkant ringmur (frostfritt)."), enhet: "mm", verdi: "800", tall: true,
        ok: async (v) => { const r = await kjor("fundament", { ids: valgt, dybde: Number(v) / 1000 }); if (r?.lengde != null) settMelding(t("Fundament laget: {0} m såle, underkant på kote {1} m.", String(r.lengde).replace(".", ","), String(r.bunn).replace(".", ","))); } }) },
      { navn: t("Snu (vegg, dør, vindu)"), tast: "F", av: !valgt.length, gjor: () => snuDeler(valgt, false) }] },
    { navn: t("Tekniske fag"), punkter: [...verktoyPunkter(2), { skille: true, navn: "" },
      { navn: t("Statikk …"), av: !status, gjor: () => settStatikkDlg(true) },
      { navn: t("Signering …"), av: !status, gjor: () => settSignDlg(true) },
      { navn: t("Analytisk konstruksjonsmodell"), under: [
        { navn: t("Lag / oppdater fra de bærende delene"), gjor: async () => { const r = await kjor("analytiskModell", {}); if (r) { settMelding(t("Analytisk modell: {0} staver, {1} flater, {2} knutepunkter, {3} opplager.", r.staver, r.flater, r.knuter, r.opplager)); settModus("3d"); settVisAnalytisk(true); (tf.current as any)?.settAnalytisk(r.geometri3); } } },
        { navn: t("Vis i 3D"), haket: visAnalytisk, gjor: () => { settModus("3d"); settVisAnalytisk((v) => !v); } },
        { navn: t("Fjern"), gjor: async () => { const r = await kjor("fjernAnalytiskModell", {}); if (r) { settVisAnalytisk(false); settMelding(t("Den analytiske modellen er fjernet.")); } } },
      ] }] },
    { navn: t("Dokument"), punkter: [
      { navn: t("Laginnstillinger …"), gjor: () => settLagDialog(true) },
      { navn: t("Bruk linjetype på valgte …"), av: !valgt.length, gjor: async () => { const r = await motor("linjetyper"); settSporsmal({ tittel: t("Linjetype"), tekst: t("Navnet på linjetypen: {0}", r.typer.map((x: any) => t(x.navn)).join(", ")), verdi: "Stiplet", ok: (v) => kjor("settLinjetype", { ids: valgt, linjetype: v.trim() }) }); } },
      { navn: t("Bruk tekststil på valgte …"), av: !valgt.length, gjor: async () => { const r = await motor("tekststiler"); settSporsmal({ tittel: t("Tekststil"), tekst: t("Navnet på stilen: {0}", r.stiler.map((x: any) => x.navn).join(", ")), verdi: r.stiler[0]?.navn || "", ok: (v) => kjor("settTekststil", { ids: valgt, stil: v.trim() }) }); } },
      { navn: t("Nøkkelnotater …"), gjor: () => settNokkelDialog(true) },
      { navn: t("Oversendelser …"), gjor: () => settOversDialog(true) },
      { navn: t("Kappliste for trevirke …"), gjor: () => settKappDialog(true) },
      { navn: t("Montasjeplan for veggelementer (PDF) …"), gjor: async () => { const r = await motor("montasjeplan", {}); if (r?.sider?.length) { const sti = await window.vidde.lagPdf(r.sider.map((x: any) => ({ svg: x.svg, w: x.w, h: x.h })), `${t("Montasjeplan")}.pdf`); if (sti) settMelding(t("Lagret") + ": " + sti); } } },
      { navn: t("Elementtegninger for alle vegger (PDF) …"), gjor: async () => { const r = await motor("elementtegninger", {}); if (r?.sider?.length) { const sti = await window.vidde.lagPdf(r.sider.map((x: any) => ({ svg: x.svg, w: x.w, h: x.h })), `${t("Elementtegninger")}.pdf`); if (sti) settMelding(t("{0} elementtegninger lagret: {1}", r.sider.length, sti)); } } },
      { navn: t("Automatisk målsetting …"), gjor: () => settAutomaalDialog(true) },
      { navn: t("Aksesystem …"), gjor: () => settAksDialog(true) },
      { navn: t("Innvendig målkjede"), gjor: () => { settModus("plan"); settVerktoy("innmaal" as any); } },
      ...verktoyPunkter(3),
      { skille: true, navn: "" },
      { navn: t("Gi etasjene norske navn (01, 02, K1 …)"), gjor: () => kjor("norskeEtasjenavn") },
      { navn: t("Nummerer rom (etasje + løpenummer)"), gjor: async () => { const r = await kjor("nummererRom"); settMelding(t("Nummererte {0} rom", r?.antall || 0)); } },
      { navn: t("Nummerer dører og vinduer"), gjor: async () => { const a = await kjor("nummerer", { art: "dor" }); const b = await kjor("nummerer", { art: "vindu" }); settMelding(t("Nummererte {0} dører og vinduer", (a?.antall || 0) + (b?.antall || 0))); } },
      { navn: t("Tegninger og publisering"), tast: "F4", gjor: () => settModus("tegning") },
      { navn: t("Tegninger til byggesøknad …"), gjor: () => settSoknadDialog(true) },
      { navn: t("Sjekk mot norske krav"), tast: "F6", gjor: () => settModus("kontroll") },
    ] },
    { navn: t("Alternativer"), punkter: [
      { navn: t("Elementattributter"), under: [
          { navn: t("Laginnstillinger …"), gjor: () => settLagDialog(true) },
          { navn: t("Linjetyper …"), gjor: () => settLtDlg(true) },
          { navn: t("Fylltyper …"), gjor: () => settFtDlg(true) },
          { navn: t("Pennsett og overstyringer …"), gjor: () => settGrafDialog(true) },
          { navn: t("Bygningsmaterialer …"), gjor: () => settBmatDialog(true) },
          { navn: t("Komplekse profiler …"), gjor: () => settProfbeh(true) },
          { navn: t("Tekststiler …"), gjor: () => settTstDlg(true) },
      ] },
      { navn: t("Hent attributter fra prosjekt …"), gjor: async () => { const sti = await window.vidde.velgFil([{ name: "ViddeArch / IFC", extensions: ["vidarch", "ifc"] }]); if (sti) settAttrDlg(sti); } },
      { navn: t("Egenskapsbehandler …"), av: !status, gjor: () => settEgbeh(true) },
      { navn: t("Faser …"), av: !status, gjor: () => settFaseDlg(true) },
      { skille: true, navn: "" },
      { navn: t("Prosjektinnstillinger"), under: [
          { navn: t("Koordinatsystem og nullpunkt …"), av: !status, gjor: () => settGeoDlg(true) },
          { navn: t("Pek ut nord i planen"), av: !status, gjor: () => { settModus("plan"); settVerktoy("nord" as any); } },
          { navn: t("Nord er opp"), av: !status, gjor: async () => { const r = await kjor("settProsjektinfo", { verdier: { nordvinkel: 0 } }); if (r) { settParam((q) => ({ ...q, nordVinkel: 0 })); settMelding(t("Nord er satt rett opp i planen.")); window.dispatchEvent(new Event("va-last-hele")); } } },
          { navn: t("Stikningsdata (CSV) …"), av: !status || !geo?.satt, gjor: async () => {
            try { const r = await motor("utsettingCsv"); const sti = await window.vidde.velgLagre([{ name: "CSV", extensions: ["csv"] }], `${t("Stikningsdata")}.csv`);
              if (sti) { await window.vidde.lagreBase64(sti, "data:text/csv;base64," + btoa(unescape(encodeURIComponent(r.csv)))); settMelding(t("{0} punkter lagret ({1}).", r.antall, r.system)); } }
            catch (e) { settFeil(t(String((e as Error).message))); } } },
          { navn: t("Enheter"), under: [
            { navn: t("Metrisk (millimeter)"), haket: (status as any)?.enheter !== "imperial", gjor: () => kjor("settEnhetssystem", { system: "metrisk" }) },
            { navn: t("Imperialt (fot og tommer, USA)"), haket: (status as any)?.enheter === "imperial", gjor: () => kjor("settEnhetssystem", { system: "imperial" }) },
          ] },
          { navn: t("Regelsett for kontroll"), under: [
            { navn: t("Automatisk (etter enhetene)"), haket: (status as any)?.regelvalg === "auto", gjor: () => kjor("settRegelsett", { valg: "auto" }) },
            { navn: t("Norge (TEK17-veiledning)"), haket: (status as any)?.regelvalg === "norge", gjor: () => kjor("settRegelsett", { valg: "norge" }) },
            { navn: t("USA (IRC, boliger)"), haket: (status as any)?.regelvalg === "usa", gjor: () => kjor("settRegelsett", { valg: "usa" }) },
          ] },
      ] },
      { navn: t("Innstillinger for verktøyet …"), tast: "Ctrl+T", gjor: () => { if (tf.current?.valgt.size) settElInnst(true); else settInnstillinger(true); } },
    ] },
    { navn: t("Vindu"), punkter: [
      { navn: t("Arbeidsoppsett"), under: [
        { navn: t("Verktøykasse og infoboks"), haket: oppsett === "verktoykasse", gjor: () => settOppsett("verktoykasse") },
        { navn: t("Bånd og egenskapspanel"), haket: oppsett === "band", gjor: () => settOppsett("band") },
      ] },
      { skille: true, navn: "" },
      { navn: t("Paletter"), under: [
        { navn: t("Verktøykasse"), haket: paletter.verktoy, gjor: () => vekslPalett("verktoy") },
        { navn: t("Infoboks"), haket: paletter.info, gjor: () => vekslPalett("info") },
        { navn: t("Navigator"), haket: paletter.navigator, gjor: () => vekslPalett("navigator") },
        { navn: t("Egenskaper"), haket: paletter.egenskaper, gjor: () => vekslPalett("egenskaper") },
      ] },
      { navn: t("Vis alle paletter"), gjor: () => { for (const k of ["verktoy", "info", "navigator", "egenskaper"]) vekslPalett(k, true); } },
      { navn: t("Skjul alle paletter"), gjor: () => { for (const k of ["verktoy", "info", "navigator", "egenskaper"]) vekslPalett(k, false); } },
      { skille: true, navn: "" },
      { navn: t("Plan"), tast: "F2", gjor: () => settModus("plan") },
      { navn: t("3D-vindu"), tast: "F3", gjor: () => settModus("3d") },
      { navn: t("Tegninger"), tast: "F4", gjor: () => settModus("tegning") },
      { navn: t("Lister"), tast: "F8", gjor: () => settModus("lister") },
    ] },
    { navn: t("Hjelp"), punkter: [
      { navn: t("Søk etter funksjon …"), tast: "Ctrl+Shift+K", gjor: () => settKommandoSok(true) },
      { navn: t("Bruksanvisning"), tast: "F1", gjor: () => settBok({}) },
      { navn: t("Hurtigtaster"), gjor: () => settTaster(true) },
      { navn: t("Konto …"), gjor: () => settKontoDlg(true) },
      { navn: t("Se etter oppdatering"), gjor: async () => {
        settMelding(t("Ser etter oppdatering …"));
        try { const u: any = await window.vidde.update.check(true); if (u?.feil) throw new Error(u.feil); if (u) { settOppd(u); settMelding(""); } else settMelding(t("Du har den nyeste versjonen.")); }
        catch { settMelding(t("Fikk ikke kontakt med oppdateringstjenesten. Sjekk nettet og prøv igjen.")); } } },
      { skille: true, navn: "" },
      { navn: t("Om ViddeArch"), gjor: () => settOmDialog(true) },
    ] },
  ];
  const kontekstPunkter = (): MenyPunkt[] => {
    const ids = valgteIds(); const en = ids.length === 1 ? ids[0] : null;
    if (!ids.length) return [
      { navn: t("Vis alt"), tast: "Ctrl+Shift+H", gjor: () => kommando("tilpass") },
      { navn: t("Lim inn innstillinger med pipetten"), gjor: () => settVerktoy("pipette") },
      { navn: t("Overfør innstillinger til valgte (sprøyte)"), av: !valgt.length, gjor: () => { settVerktoy("sproyte" as any); settMelding(t("Klikk delen du vil hente innstillingene fra.")); } },
      { skille: true, navn: "" },
      { navn: t("Plansymboler"), haket: plan2d, gjor: () => settPlan2d(!plan2d) },
      { navn: t("Rutenett"), haket: rutenett, gjor: () => settRutenett(!rutenett) },
    ];
    return [
      { navn: t("Innstillinger …"), av: !en, gjor: () => settInnstillinger(true) },
      { navn: t("Innstillinger for valgte …"), tast: "Ctrl+T", av: !en, gjor: () => settElInnst(true) },
      { navn: t("Hent innstillinger (pipette)"), av: !en, gjor: () => en && tf.current?.kjorPipette(en) },
      { navn: t("Velg alle av samme type"), av: !en, gjor: async () => { const r = await motor("sammeType", { id: en }); tf.current?.settValgt(r.ids); } },
      { skille: true, navn: "" },
      { navn: t("Flytt"), under: [
        { navn: t("Dra"), tast: "Ctrl+D", gjor: () => settVerktoy("flytt") },
        { navn: t("Roter"), tast: "Ctrl+E", gjor: () => settVerktoy("roter") },
        { navn: t("Speil"), tast: "Ctrl+M", gjor: () => settVerktoy("speil") },
        { navn: t("Hev …"), tast: "Ctrl+9", gjor: () => hevRef.current() },
        { skille: true, navn: "" },
        { navn: t("Dra en kopi"), tast: "Ctrl+Shift+D", gjor: () => settVerktoy("kopier") },
        { navn: t("Multipliser …"), tast: "Ctrl+U", gjor: () => aapneMulti(ids) },
        { navn: t("Forskyv …"), gjor: () => settForskyv({ ids, avstand: "100", kopi: false }) },
      ] },
      { navn: t("Endre størrelse …"), tast: "Ctrl+K", gjor: () => endreStorrelseRef.current() },
      { skille: true, navn: "" },
      ...(ids.some((i) => /Wall/.test(tf.current?.klasseAv(i) || "")) ? [
        { navn: t("Snu vegg (sjiktene bytter side)"), tast: "F", gjor: () => kjor("snuVegg", { ids: ids.filter((i) => /Wall/.test(tf.current?.klasseAv(i) || "")) }) },
        { navn: t("Referanselinje"), under: [["ute", "Ytterkant"], ["senter", "Senter"], ["inne", "Innerkant"]].map(([k, n]) => ({ navn: t(n), gjor: () => kjor("byttReferanse", { ids, ref: k }) })) },
        { navn: t("Del vegg"), gjor: () => settVerktoy("del") },
        ...(ids.length === 1 ? [{ navn: t("Bytt gjennomgående vegg i hjørnet"), gjor: () => kjor("byttGjennomgaende", { id: ids[0], punkt: tf.current?.kontekstPunkt || undefined }) }] : []),
        ...(ids.length === 2 ? [{ navn: t("Hjørnevindu …"), gjor: () => settHjv({ ids, b1: "1500", b2: "1500", h: "1400", br: "800", plass: "senter" }) }] : []),
      ] as MenyPunkt[] : []),
      ...(ids.some((i) => /Door|Window/.test(tf.current?.klasseAv(i) || "")) ? [
        { navn: t("Snu inn/ut (slår til andre siden)"), tast: "F", gjor: () => snuDeler(ids, false) },
        { navn: t("Bytt hengselside (venstre/høyre)"), tast: "Shift+F", gjor: () => snuDeler(ids, true) },
      ] as MenyPunkt[] : []),
      { navn: t("Lagre som objekt i Mitt bibliotek …"), gjor: () => lagreObjekt(ids) },
      { navn: t("Gjør om til morph (fri form)"), gjor: () => kjor("tilMorph", { ids }) },
      ...(ids.length === 1 && /Slab|Space|Covering|Roof|Geographic/.test(tf.current?.klasseAv(ids[0]) || "") ? [{ navn: t("Forskyv alle kanter …"), gjor: () => settSporsmal({ tittel: t("Forskyv alle kanter"), tekst: t("Alle kantene flyttes parallelt. Pluss = utover, minus = innover."), enhet: "mm", verdi: "100", tall: true, ok: (v) => kjor("forskyvOmriss", { id: ids[0], avstand: Number(v) / 1000 }) }) }] : []),
      { navn: t("Kopier til etasjer …"), gjor: () => settEtasjeDialog(true) },
      { navn: t("Lag modul (like leiligheter) …"), gjor: () => settModulDialog(true) },
      { navn: t("Grupper"), tast: "Ctrl+G", av: ids.length < 2, gjor: () => kjor("grupper", { ids }) },
      { navn: t("Opphev gruppe"), tast: "Ctrl+Shift+G", gjor: () => kjor("opphevGruppe", { ids }) },
      { skille: true, navn: "" },
      { navn: t("Renovering"), under: [["NEW", "Ny"], ["EXISTING", "Eksisterende"], ["DEMOLISH", "Rives"], ["TEMPORARY", "Midlertidig"], ["", "Ingen status"]].map(([k, n]) => ({ navn: t(n), gjor: () => kjor("settStatus", { ids, status: k }) })) },
      { navn: t("Topp følger etasjen over"), under: [{ navn: t("På"), gjor: () => kjor("toppkobling", { ids, kobling: true }) }, { navn: t("Av"), gjor: () => kjor("toppkobling", { ids, kobling: false }) }] },
      { skille: true, navn: "" },
      { navn: t("3D av valgte deler"), tast: "F5", gjor: () => { settModus("3d"); setTimeout(() => { tf.current?.settValgt(ids); tf.current?.snittboksRundtValgte(); }, 50); } },
      { navn: t("Slett"), tast: "Del", gjor: () => kommando("slett") },
    ];
  };

  return (
    <div className={"va" + (oppsett === "band" ? " va-bandoppsett" : "")} style={{ gridTemplateRows: `40px 30px ${oppsett === "band" ? "104px " : ""}${paletter.info ? "48px" : "0px"} 1fr 34px 28px` }}>
      <header className="va-topp">
        <div className="va-merke"><img src="./icon.png" alt="" /><span>ViddeArch</span></div>
        <Menylinje menyer={menyer} />
        <span className="va-skille" />
        <button className="va-ikonknapp" onClick={() => settKommandoSok(true)} title={t("Søk etter funksjon …") + " (Ctrl+K)"}><Ikon d="M11 4a7 7 0 1 0 0 14 7 7 0 1 0 0-14z M21 21l-5-5" /></button>
        <button className="va-ikonknapp" onClick={() => kommando("ny")} title={t("Nytt prosjekt") + " (Ctrl+N)"}><Ikon d="M6 3h9l4 4v14H6z M14 3v5h5 M12 11v6 M9 14h6" /></button>
        <button className="va-ikonknapp" onClick={() => kommando("aapne")} title={t("Åpne") + " (Ctrl+O)"}><Ikon d="M3 7h6l2 2h10v10H3z" /></button>
        <button className="va-ikonknapp" onClick={() => kommando("lagre")} title={t("Lagre") + " (Ctrl+S)"}><Ikon d="M5 3h12l3 3v15H5z M8 3v6h8V3 M8 21v-7h8v7" /></button>
        <span className="va-skille" />
        <button className="va-ikonknapp" onClick={() => kommando("angre")} disabled={!status?.kanAngre} title={t("Angre") + " (Ctrl+Z)"}><Ikon d="M9 7L4 12l5 5 M4 12h11a5 5 0 0 1 0 10h-3" /></button>
        <button className="va-ikonknapp" onClick={() => kommando("gjorOm")} disabled={!status?.kanGjorOm} title={t("Gjør om") + " (Ctrl+Shift+Z)"}><Ikon d="M15 7l5 5-5 5 M20 12H9a5 5 0 0 0 0 10h3" /></button>
        <Historikkliste kjor={kjor} motor={motor} av={!status?.kanAngre && !status?.kanGjorOm} />
        <span className="va-skille" />
        <button className="va-ikonknapp" onClick={() => kommando("tilpass")} title={t("Vis alt") + " (Ctrl+Shift+H)"}><Ikon d="M4 9V4h5 M15 4h5v5 M20 15v5h-5 M9 20H4v-5" /></button>
        <button className={sam.aktiv ? "va-sam på" : "va-sam"} onClick={() => { settSamDialog(true); hentSam(); }} title={t("Flere redigerer samme modell")}>
          {t("Samarbeid")}{sam.aktiv ? ` · v${sam.versjon}${sam.fjernVersjon > sam.versjon ? " ↓" : ""}` : ""}
          {sam.aktiv && (sam.tilMeg || []).length > 0 && <b className="va-merke" title={t("Forespørsler til deg")}>{(sam.tilMeg || []).length}</b>}</button>
        <div className="va-fyll" />
        <select value={sprak()} onChange={(e) => byttSprak(e.target.value as Sprak)} title={t("Språk")}>
          {SPRAK.map((s) => <option key={s.kode} value={s.kode}>{s.navn}</option>)}
        </select>
        <button className="va-ikonknapp" onClick={() => kommando("tema")} title={mork ? t("Lyst tema") : t("Mørkt tema")}><Ikon d={mork ? "M12 4V2 M12 22v-2 M4 12H2 M22 12h-2 M5 5l1.5 1.5 M17.5 17.5L19 19 M5 19l1.5-1.5 M17.5 6.5L19 5 M12 8a4 4 0 1 0 .01 0" : "M20 14A8 8 0 1 1 10 4a7 7 0 0 0 10 10z"} /></button>
      </header>
      <Faner faner={faner} aktiv={aktivFane} velg={apneFane} lukk={lukkFane} />
      {oppsett === "band" && <div className="va-band">
        <div className="va-band-faner">{BAND.map((f) => <button key={f.id} className={(bandFane === f.id ? "på" : "") + (f.id === "endre" ? " va-band-kontekst" : "")} onClick={() => { settBandFane(f.id); bandForrige.current = f.id; }}>{t(f.navn)}</button>)}</div>
        <div className="va-band-innhold" onWheel={(e) => { const el = e.currentTarget; if (el.scrollWidth > el.clientWidth && Math.abs(e.deltaY) > Math.abs(e.deltaX)) el.scrollLeft += e.deltaY; }}>{(BAND.find((f) => f.id === bandFane) || BAND[0]).grupper.map((g) => <div key={g.navn} className="va-band-gruppe">
          <div className="va-band-knapper">{g.poster.map((b) => {
            if (typeof b !== "string" && "gjor" in b) return <button key={b.id} onClick={() => bandHandling(b.gjor)} title={t(b.navn)}><Ikon d={b.ikon} /><span>{t(b.navn)}</span></button>;
            const p = postAv(b as string); if (!p) return null;
            const i = typeof p === "string" ? vInfo(p) : { ...p, tast: "" };
            const aktivt = typeof p === "string" ? verktoy === p && !aktivVariant : (p.base ? verktoy === p.base && aktivVariant === p.id : false);
            const kode = Object.entries(TOBOKSTAV).find(([, v]) => v === (typeof p === "string" ? p : p.id))?.[0];
            return <button key={i.id} className={aktivt ? "på" : ""} onClick={() => void brukPalett(p)} title={`${t(i.navn)}${kode ? ` (${kode})` : ""}${(i as any).tips ? " – " + t((i as any).tips) : ""}`}><Ikon d={i.ikon} /><span>{t(i.navn)}</span></button>;
          })}</div>
          <div className="va-band-gruppenavn">{t(g.navn)}</div></div>)}</div>
      </div>}
      {kontekstArk && <Kontekstmeny x={kontekstArk.x} y={kontekstArk.y} lukk={() => settKontekstArk(null)} punkter={[
        { navn: t("Gi nytt navn …"), gjor: () => { const a = kontekstArk; settSporsmal({ tittel: t("Gi nytt navn"), tekst: t("Navnet på arbeidsarket."), verdi: a.navn, ok: (v) => kjor("endreArbeidsark", { id: a.id, navn: v }) }); } },
        { navn: t("Slett arbeidsark"), gjor: async () => {
          const a = kontekstArk; const r = await kjor("slettArbeidsark", { id: a.id });
          const e0 = r?.status?.etasjer?.[0]; if (r && etasjeRef.current === a.id && e0) apneFane({ id: "plan:" + e0.id, navn: e0.navn, modus: "plan", etasje: e0.id });
        } },
      ]} />}
      {solPanel && modus === "3d" && <Solpanel motor={motor} kjor={kjor} flate={() => tf.current} lukk={() => { settSolPanel(false); tf.current?.settSol(null); }} melding={settMelding} />}
      {paaArk && modus === "plan" && (() => { const a = ((status as any)?.arbeidsark || []).find((x: any) => x.id === etasjeId);
        return a?.kilde ? <div className="va-arkmerke">{t("2D på tegningen «{0}»", String(a.navn).replace(/^2D – /, ""))} · <button className="va-lenke" onClick={() => { settModus("tegning"); }}>{t("Tilbake til tegningen")}</button></div>
          : <div className="va-arkmerke">{t("Arbeidsark – bare 2D")}</div>; })()}

      <div className="va-info" style={!paletter.info ? { overflow: "hidden", visibility: "hidden", borderBottom: "none" } : modus === "plan" || modus === "3d" ? undefined : { visibility: "hidden" }}>
        <span className="va-verktoynavn"><Ikon d={vInfo(verktoy).ikon} />{t(vInfo(verktoy).navn)}</span>
        {avsnittForVerktoy(verktoy) && <button className="va-hjelpknapp" title={t("Bruksanvisning for verktøyet")} onClick={() => settBok({ verktoy })}>?</button>}
        {verktoy !== "velg" && <Favoritter verktoy={vInfo(verktoy).navn} liste={favoritter[verktoy] || []} bruk={(f) => settParam((p) => ({ ...p, ...(f.param as any) }))} lagre={lagreFavoritt} slett={slettFavoritt} />}
        {verktoy === "vegg" && <>
          <Felt tittel={t("Geometrimetode")}><Valg verdi={param.tegnemaate} sett={(v) => settParam({ ...param, tegnemaate: v })} valg={[["enkel", t("Enkel vegg"), "M4 12h16"], ["kjede", t("Kjede av vegger"), "M3 18l6-10h6l6 10"], ["rektangel", t("Rektangel"), "M4 6h16v12H4z"], ["bue", t("Buet vegg (start, slutt, punkt på buen)"), "M4 18a10 10 0 0 1 16 0"]]} /></Felt>
          <Felt tittel={t("Referanselinje")}><Valg verdi={param.veggRef} sett={(v) => settParam({ ...param, veggRef: v })} valg={[["ute", t("Ytterkant"), "M4 8h16 M4 14h16 M4 8v6 M20 8v6 M4 8l16 0"], ["senter", t("Senter"), "M4 8h16v8H4z M4 12h16"], ["inne", t("Innerkant"), "M4 8h16v8H4z M4 16h16"]]} /></Felt>
          <Felt tittel={t("Snu")}><button className={"va-snuknapp" + (snudd ? " paa" : "")} title={t("Snu til motsatt side (F). Shift+F bytter hengselside på dører og vinduer.")} onClick={() => { const n = !snudd; settSnudd(n); if (tf.current) tf.current.snudd = n; }}><Ikon d="M7 4v16 M17 4v16 M3 8l4-4 4 4 M13 16l4 4 4-4" /> F</button></Felt>
          <Felt tittel={t("Helning")}><Valg verdi={param.veggHelning} sett={(v) => settParam({ ...param, veggHelning: v })} valg={[["loddrett", t("Loddrett"), "M8 4v16 M14 4v16"], ["skraa", t("Skrå"), "M6 20l4-16 M12 20l4-16"], ["dobbel", t("Dobbeltskrå"), "M5 20l3-16 M19 20l-3-16"]]} /></Felt>
          {param.veggHelning !== "loddrett" && <label title={t("Vinkel fra loddrett. Positiv heller mot venstre side av tegneretningen.")}>{param.veggHelning === "dobbel" ? t("Venstre side") : t("Vinkel")}<input type="number" step={1} min={-45} max={45} value={param.veggVinkel} onChange={(e) => settParam({ ...param, veggVinkel: Number(e.target.value) })} style={{ width: 52 }} /><i>°</i></label>}
          {param.veggHelning === "dobbel" && <label title={t("Positive vinkler på begge sider gjør veggen smalere oppover")}>{t("Høyre side")}<input type="number" step={1} min={-45} max={45} value={param.veggVinkel2} onChange={(e) => settParam({ ...param, veggVinkel2: Number(e.target.value) })} style={{ width: 52 }} /><i>°</i></label>}
          <Felt tittel={t("Kompleks profil")}><select value={param.veggProfil} onChange={(e) => settParam({ ...param, veggProfil: e.target.value })}><option value="">{t("Ingen (lagoppbygging)")}</option>{kompProf.filter((x) => x.bruk.includes("vegg")).map((x) => <option key={x.navn} value={x.navn}>{x.navn}</option>)}</select><button title={t("Komplekse profiler …")} onClick={() => settProfbeh(true)}>…</button></Felt>
          {!param.veggProfil && <Felt tittel={t("Struktur")}><Typevelger typer={typerAv("IfcWallType") as TypeInfo[]} verdi={param.veggType} sett={(id, ti) => velgType("IfcWallType", id, ti)} onBehandle={() => settTypebeh("IfcWallType")} onNy={() => settNyType({ klasse: "IfcWallType", navn: "", lag: [{ materiale: "", tykkelse: "" }] })} /></Felt>}
          <Felt tittel={t("Høyde")}><Lengde steg={10} verdi={param.hoyde > 0 ? param.hoyde : null} plassholder={mm(etasje?.hoyde)} sett={(v) => settParam({ ...param, hoyde: v })} /></Felt>
        </>}
        {verktoy === "dekke" && <>
          <Felt tittel={t("Struktur")}><Typevelger typer={typerAv("IfcSlabType") as TypeInfo[]} verdi={param.dekkeType} sett={(id, ti) => velgType("IfcSlabType", id, ti)} onBehandle={() => settTypebeh("IfcSlabType")} onNy={() => settNyType({ klasse: "IfcSlabType", navn: "", lag: [{ materiale: "", tykkelse: "" }] })} /></Felt>
        </>}
        {verktoy === "dor" && <>
          <Felt tittel={t("Type")}><Typevelger typer={typerAv("IfcDoorType") as TypeInfo[]} verdi={param.dorType} sett={(id, ti) => velgType("IfcDoorType", id, ti)} /></Felt>
          <Felt tittel={t("Bredde")}><Lengde verdi={param.dorB} steg={10} sett={(v) => settParam({ ...param, dorB: v })} /></Felt>
          <Felt tittel={t("Høyde")}><Lengde verdi={param.dorH} steg={10} sett={(v) => settParam({ ...param, dorH: v })} /></Felt>
          <Dorslag slag={param.slag} sett={(v) => settParam({ ...param, slag: v })} />
          <Felt tittel={t("Sidefelt")}><Mm verdi={param.dSidefelt} tittel={t("Fast glassfelt ved siden av døren (0 = uten). Døren blir smalere, åpningen beholder bredden.")} sett={(v) => settParam({ ...param, dSidefelt: Number(v) || 0 })} /></Felt>
          {param.dSidefelt > 0 && <Felt tittel={t("Side")}><select value={param.dSidefeltSide} onChange={(e) => settParam({ ...param, dSidefeltSide: e.target.value })}><option value="venstre">{t("Venstre")}</option><option value="hoyre">{t("Høyre")}</option><option value="begge">{t("Begge sider")}</option></select></Felt>}
          {!/SLIDING|ROLLINGUP/.test(param.slag) && <Felt tittel={t("Slår")}><div className="va-segment" title={t("Døren slår mot den siden av veggen markøren er på. F snur.")}>
            <button className={!snudd ? "på" : ""} onClick={() => { settSnudd(false); if (tf.current) tf.current.snudd = false; }}>{t("Mot markøren")}</button>
            <button className={snudd ? "på" : ""} onClick={() => { settSnudd(true); if (tf.current) tf.current.snudd = true; }}>{t("Bort fra markøren")} (F)</button></div></Felt>}
          <Aapningsegenskaper p={param} sett={(x) => settParam({ ...param, ...x })} dor />
        </>}
        {verktoy === "vindu" && <>
          <Felt tittel={t("Type")}><Typevelger typer={typerAv("IfcWindowType") as TypeInfo[]} verdi={param.vinduType} sett={(id, ti) => velgType("IfcWindowType", id, ti)} /></Felt>
          <Felt tittel={t("Bredde")}><Lengde verdi={param.vinduB} steg={10} sett={(v) => settParam({ ...param, vinduB: v })} /></Felt>
          <Felt tittel={t("Høyde")}><Lengde verdi={param.vinduH} steg={10} sett={(v) => settParam({ ...param, vinduH: v })} /></Felt>
          <Felt tittel={t("Snu")}><button className={"va-snuknapp" + (snudd ? " paa" : "")} title={t("Snu til motsatt side (F). Shift+F bytter hengselside på dører og vinduer.")} onClick={() => { const n = !snudd; settSnudd(n); if (tf.current) tf.current.snudd = n; }}><Ikon d="M7 4v16 M17 4v16 M3 8l4-4 4 4 M13 16l4 4 4-4" /> F</button></Felt>
          <Felt tittel={t("Brystning")}><Lengde verdi={param.brystning} steg={10} sett={(v) => settParam({ ...param, brystning: v })} /></Felt>
          <Felt tittel={t("Form")}><select value={param.vForm} onChange={(e) => settParam({ ...param, vForm: e.target.value, ...(e.target.value === "rund" ? { vinduH: param.vinduB } : {}) })}>
            <option value="rett">{t("Rektangulært")}</option><option value="rund">{t("Rundt (koøye)")}</option><option value="bue">{t("Rundbuet")}</option><option value="trekant">{t("Trekant (gavlvindu)")}</option></select></Felt>
          {param.vForm === "rett" && <><Felt tittel={t("Inndeling")}><select value={param.vFelt} onChange={(e) => settParam({ ...param, vFelt: e.target.value })}>
            <option value="SINGLE_PANEL">{t("Ett felt")}</option><option value="DOUBLE_PANEL_VERTICAL">{t("To felt side om side")}</option><option value="DOUBLE_PANEL_HORIZONTAL">{t("To felt over hverandre")}</option>
            <option value="TRIPLE_PANEL_VERTICAL">{t("Tre felt side om side")}</option><option value="TRIPLE_PANEL_TOP">{t("Overlys over to felt")}</option><option value="TRIPLE_PANEL_BOTTOM">{t("To felt over ett")}</option></select></Felt></>}
          <Felt tittel={t("Åpning")}><select value={param.vApning} onChange={(e) => settParam({ ...param, vApning: e.target.value })}>
            {["Fast", "Sidehengslet", "Topphengslet", "Vippevindu", "Dreie-/kippvindu", "Skyvevindu"].map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></Felt>
          <Felt tittel={t("Sprosser")}><select value={param.vSprosser} onChange={(e) => settParam({ ...param, vSprosser: e.target.value })}>
            <option value="">{t("Ingen")}</option>{["2x2", "2x3", "3x2", "3x3", "1x2", "2x1", "4x3"].map((x) => <option key={x} value={x}>{x.replace("x", " × ")}</option>)}</select></Felt>
          <Aapningsegenskaper p={param} sett={(x) => settParam({ ...param, ...x })} />
        </>}
        {verktoy === "glassfasade" && <>
          <Felt tittel={t("Type")}><Verktoytype verktoy="glassfasade" vt={vtyper} verdi={param.typeNavn.glassfasade || ""} sett={(ti) => settParam({ ...param, typeNavn: { ...param.typeNavn, glassfasade: ti.navn }, glassRute: ti.p!.rute, glassLosholt: ti.p!.losholt || 0, glassProfil: ti.p!.profil, glassDybde: ti.p!.dybde })} /></Felt>
          <Felt tittel={t("Feltbredde")}><Lengde verdi={param.glassRute} steg={50} sett={(v) => settParam({ ...param, glassRute: v })} /></Felt>
          <Felt tittel={t("Losholt i høyde")}><Lengde steg={50} verdi={param.glassLosholt > 0 ? param.glassLosholt : null} plassholder={t("ingen")} sett={(v) => settParam({ ...param, glassLosholt: v })} /></Felt>
          <Felt tittel={t("Høyde")}><Lengde steg={10} verdi={param.hoyde > 0 ? param.hoyde : null} plassholder={mm(etasje?.hoyde)} sett={(v) => settParam({ ...param, hoyde: v })} /></Felt>
        </>}
        {verktoy === "sone" && <>
          <Felt tittel={t("Sone")}><select value={param.soneType} onChange={(e) => settParam({ ...param, soneType: e.target.value })}>
            <option value="snusirkel">{t("Snusirkel Ø1500")}</option><option value="snurektangel">{t("Snurektangel 1300 × 1800")}</option><option value="band900">{t("Fri plass ved WC / fri passasje 900")}</option><option value="band500">{t("Fri sideplass ved dør 500")}</option><option value="band300">{t("Fri sideplass ved dør 300")}</option><option value="fri">{t("Fri sone (to hjørner)")}</option></select></Felt>
          {param.soneType.startsWith("band") && <span className="va-tom">{t("Klikk to punkter langs siden. Sonen legges til venstre for linjen.")}</span>}
          {param.soneType === "snurektangel" && <Felt tittel={t("Retning")}><select value={param.soneVinkel} onChange={(e) => settParam({ ...param, soneVinkel: +e.target.value })}><option value={0}>{t("Langs y")}</option><option value={90}>{t("Langs x")}</option></select></Felt>}
          <span className="va-tom">{t("Mål etter TEK17-veiledningen. Sjekk gjeldende krav for bygget.")}</span>
        </>}
        {(verktoy as string) === "hjelpelinje" && <>
          <label>{t("Avstand")}<Lengde steg={100} verdi={param.hjelpAvstand ? param.hjelpAvstand / 1000 : null} plassholder="0" sett={(v) => settParam({ ...param, hjelpAvstand: v == null ? 0 : Math.round(v * 1000) })} /></label>
          <button onClick={async () => { const r = await kjor("settHjelpelinjer", { etasje: etasjeId, linjer: [] }); if (r?.hjelpelinjer) (tf.current as any)?.settHjelpelinjer(r.hjelpelinjer); }}>{t("Fjern hjelpelinjene i etasjen")}</button>
          <span className="va-tom">{t("Hjelpelinjene vises bare i planen og kommer ikke på tegningene.")}</span>
        </>}
        {verktoy === "maal" && <MaalStandard motor={motor} kjor={kjor} />}
        {verktoy === "maal" && <button onClick={() => settAutomaalDialog(true)} title={t("Mål ytterveggene, åpningene og aksene automatisk")}>{t("Automatisk målsetting …")}</button>}
        {verktoy === "tekst" && <Felt tittel={t("Tekststil")}><TekststilVelger verdi={param.tekstStil} sett={(v) => settParam({ ...param, tekstStil: v })} /></Felt>}
        {verktoy === "skravur" && <Felt tittel={t("Mønster")}><select value={param.skravur} onChange={(e) => settParam({ ...param, skravur: e.target.value })}>
          {["Isolasjon", ...fylltypeNavn].map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></Felt>}
        {verktoy === "skravur" && <Felt tittel={t("Areal")}><label className="va-hake" title={t("Viser arealet midt i skravuren. Følger formen når den endres.")}><input type="checkbox" checked={!!param.skravurAreal} onChange={(e) => settParam({ ...param, skravurAreal: e.target.checked })} />{t("Vis areal")}</label></Felt>}
        {verktoy === "detalj" && <>
          <Felt tittel={t("Nummer")}><input value={param.detaljNr} onChange={(e) => settParam({ ...param, detaljNr: e.target.value })} style={{ width: 60 }} /></Felt>
          <Felt tittel={t("Navn")}><input value={param.detaljNavn} placeholder={t("f.eks. Hjørne yttervegg")} onChange={(e) => settParam({ ...param, detaljNavn: e.target.value })} /></Felt>
          <Felt tittel={t("Målestokk")}><select value={param.detaljSkala} onChange={(e) => settParam({ ...param, detaljSkala: Number(e.target.value) })}>
            {[1, 2, 5, 10, 20].map((x) => <option key={x} value={x}>1:{x}</option>)}</select></Felt>
        </>}
        {verktoy === "utsparing" && <>
          <Felt tittel={t("Form")}><select value={param.utForm} onChange={(e) => settParam({ ...param, utForm: e.target.value })}><option value="rektangel">{t("Rektangel")}</option><option value="rund">{t("Rund")}</option></select></Felt>
          <Felt tittel={param.utForm === "rund" ? t("Diameter") : t("Bredde")}><Mm steg={10} verdi={param.utB} sett={(v) => settParam({ ...param, utB: v === "" ? 0 : v })} /></Felt>
          {param.utForm !== "rund" && <Felt tittel={t("Høyde")}><Mm steg={10} verdi={param.utH} sett={(v) => settParam({ ...param, utH: v === "" ? 0 : v })} /></Felt>}
          <Felt tittel={t("Underkant")}><Mm steg={10} verdi={param.utUk} sett={(v) => settParam({ ...param, utUk: v === "" ? 0 : v })} /></Felt>
          <Felt tittel={t("Type")}><select value={param.utNisje ? "nisje" : "gjennom"} onChange={(e) => settParam({ ...param, utNisje: e.target.value === "nisje" })}><option value="gjennom">{t("Gjennomgående")}</option><option value="nisje">{t("Nisje")}</option></select></Felt>
          {param.utNisje && <><Felt tittel={t("Dybde")}><Mm steg={10} verdi={param.utDybde} sett={(v) => settParam({ ...param, utDybde: v === "" ? 0 : v })} /></Felt>
            <Felt tittel={t("Fra")}><select value={param.utSide} onChange={(e) => settParam({ ...param, utSide: e.target.value })}><option value="inne">{t("Innsiden")}</option><option value="ute">{t("Utsiden")}</option></select></Felt></>}
          <span className="va-tom">{t("Klikk på veggen der utsparingen skal stå. Underkant måles fra gulvet.")}</span>
        </>}
        {verktoy === ("fall" as any) && <>
          <label className="va-hake"><input type="checkbox" checked={param.fallMedDusj} onChange={(e) => settParam({ ...param, fallMedDusj: e.target.checked })} />{t("Med dusjsone")}</label>
          <label title={t("Minst 1:50 i dusjsonen")}>{t("Fall i dusj")} 1:<input type="number" min={10} max={50} step={5} value={param.fallDusjF} onChange={(e) => settParam({ ...param, fallDusjF: Number(e.target.value) })} style={{ width: 56 }} /></label>
          <label title={t("Minst 1:100 mot sluket ellers i rommet")}>{t("Fall i rommet")} 1:<input type="number" min={10} max={100} step={10} value={param.fallRomF} onChange={(e) => settParam({ ...param, fallRomF: Number(e.target.value) })} style={{ width: 56 }} /></label>
          <label>{t("Tykkelse ved sluket")}<Mm steg={1} verdi={param.fallSlukT} sett={(v) => settParam({ ...param, fallSlukT: Number(v) || 10 })} /></label>
        </>}
        {["linje", "bue", "sirkel", "spline"].includes(verktoy) && <><Felt tittel={t("Linjetype")}><LinjetypeVelger verdi={param.linjeType} sett={(v) => settParam({ ...param, linjeType: v })} /></Felt>
          <Felt tittel={t("Strek")}><select value={param.linjeTykk} onChange={(e) => settParam({ ...param, linjeTykk: Number(e.target.value) })}><option value={0}>{t("Etter pennsett")}</option>{[0.1, 0.13, 0.18, 0.25, 0.35, 0.5, 0.7, 1.0].map((x) => <option key={x} value={x}>{String(x).replace(".", ",")} mm</option>)}</select></Felt></>}
        {verktoy === "linje" && <Felt tittel={t("Geometrimetode")}><Valg verdi={param.linjeForm} sett={(v) => { settParam({ ...param, linjeForm: v }); if (tf.current) tf.current.linjeForm = v as any; }} valg={[["polylinje", t("Linje / polylinje"), "M4 18l6-8 4 4 6-8"], ["rektangel", t("Rektangel"), "M4 6h16v12H4z"], ["rotert", t("Rotert rektangel"), "M4 14l8-8 8 8-8 8z"], ["ellipse", t("Ellipse"), "M3 12a9 5 0 1 0 18 0a9 5 0 1 0-18 0"]]} /></Felt>}
        {verktoy === "bilde" && <>
          <Felt tittel={t("Bilde")}><button onClick={() => velgBilde()}>{param.bildeNavn ? param.bildeNavn : t("Velg bilde …")}</button></Felt>
          {param.bildeData && <img src={param.bildeData} alt="" style={{ height: 34, borderRadius: 4, border: "1px solid var(--border)" }} />}
        </>}
        {verktoy === "skall" && <>
          <Felt tittel={t("Form")}><Valg verdi={param.skallArt} sett={(v) => settParam({ ...param, skallArt: v })} valg={[["tonne", t("Tønnetak / hvelv"), "M3 18c0-7 4-12 9-12s9 5 9 12"], ["kuppel", t("Kuppel"), "M4 18a8 8 0 0 1 16 0z"]]} /></Felt>
          <Felt tittel={t("Pilhøyde")}><Mm steg={50} verdi={param.skallPil} sett={(v) => settParam({ ...param, skallPil: v === "" ? 0 : v })} /></Felt>
          <Felt tittel={t("Tykkelse")}><Mm steg={10} verdi={param.skallT} sett={(v) => settParam({ ...param, skallT: v === "" ? 0 : v })} /></Felt>
          <Felt tittel={t("Fot over etasjen")}><Mm steg={10} plassholder={t("Etasjehøyden")} verdi={param.skallFot || ""} sett={(v) => settParam({ ...param, skallFot: v === "" ? 0 : v })} /></Felt>
          <Felt tittel={t("Materiale")}><select value={param.morphMat} onChange={(e) => settParam({ ...param, morphMat: e.target.value })}>{MORPHMAT.map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></Felt>
        </>}
        {verktoy === "morph" && <>
          <Felt tittel={t("Høyde")}><Mm steg={10} verdi={param.morphH} sett={(v) => settParam({ ...param, morphH: v === "" ? 0 : v })} /></Felt>
          <Felt tittel={t("Underkant")}><Mm steg={10} verdi={param.morphUk} sett={(v) => settParam({ ...param, morphUk: v === "" ? 0 : v })} /></Felt>
          <Felt tittel={t("Materiale")}><select value={param.morphMat} onChange={(e) => settParam({ ...param, morphMat: e.target.value })}>{MORPHMAT.map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></Felt>
          <span className="va-tom">{t("Klikk hjørnene i formen. Høyden kan endres etterpå i innstillingene (Ctrl+T).")}</span>
        </>}
        {(verktoy as string) === "malflate" && <>
          <Felt tittel={t("Materiale")}><input value={param.malMat ?? "Maling"} onChange={(e) => settParam({ ...param, malMat: e.target.value })} style={{ width: 140 }} /></Felt>
          <Felt tittel={t("Farge")}><input type="color" value={param.malFarge || "#c8b89a"} onChange={(e) => settParam({ ...param, malFarge: e.target.value })} /></Felt>
          <Felt tittel={t("Viskelær")}><label className="va-avkryss"><input type="checkbox" checked={!!param.malViske} onChange={(e) => settParam({ ...param, malViske: e.target.checked })} />{t("Fjern malingen fra flaten")}</label></Felt>
          <span className="va-tom">{t("Malt areal per materiale står i Lister → Malte flater.")}</span>
        </>}
        {(verktoy as string) === "landskap" && <>
          <Felt tittel={t("Hva")}><select value={param.lArt} onChange={(e) => settParam({ ...param, lArt: e.target.value })}>
            <option value="kantstein">{t("Kantstein")}</option><option value="stottemur">{t("Støttemur")}</option><option value="gjerde">{t("Gjerde")}</option><option value="parkering">{t("Parkeringsplasser")}</option></select></Felt>
          {param.lArt === "parkering" && <>
            <Felt tittel={t("Bredde")}><Mm steg={50} verdi={param.parkB} sett={(v) => settParam({ ...param, parkB: v === "" ? 2500 : v })} /></Felt>
            <Felt tittel={t("Lengde")}><Mm steg={50} verdi={param.parkL} sett={(v) => settParam({ ...param, parkL: v === "" ? 5000 : v })} /></Felt>
            <Felt tittel={t("HC-plasser")}><input type="number" min={0} max={50} value={param.parkHc} onChange={(e) => settParam({ ...param, parkHc: Math.max(0, parseInt(e.target.value) || 0) })} style={{ width: 60 }} /></Felt>
            <Felt tittel={t("Bredde HC")}><Mm steg={50} verdi={param.parkHcB} sett={(v) => settParam({ ...param, parkHcB: v === "" ? 4500 : v })} /></Felt>
            <Felt tittel={t("Side")}><select value={param.parkSide} onChange={(e) => settParam({ ...param, parkSide: Number(e.target.value) })}><option value={1}>{t("Venstre for linjen")}</option><option value={-1}>{t("Høyre for linjen")}</option></select></Felt>
            <span className="va-tom">{t("Klikk langs kjørebanen. Plassene legges på valgt side av linjen. Målene er egne utgangsverdier – kommunens krav gjelder.")}</span>
          </>}
          {param.lArt === "kantstein" && <Felt tittel={t("Type")}><select value={param.kantArt} onChange={(e) => settParam({ ...param, kantArt: e.target.value })}>
            {([["granitt", "Kantstein granitt"], ["granitt_skraa", "Kantstein granitt, skrå (nedsenket)"], ["betong", "Kantstein betong"], ["staal", "Kantlist stål"], ["tre", "Kantlist tre"]] as const).map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></Felt>}
          {param.lArt === "stottemur" && <>
            <Felt tittel={t("Type")}><select value={param.murArt} onChange={(e) => settParam({ ...param, murArt: e.target.value })}>
              {([["betong", "Støttemur betong"], ["naturstein", "Støttemur naturstein"], ["blokk", "Støttemur betongblokk"], ["gabion", "Gabionmur"]] as const).map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></Felt>
            <Felt tittel={t("Høyde")}><label className="va-avkryss"><input type="checkbox" checked={param.murFast} onChange={(e) => settParam({ ...param, murFast: e.target.checked })} />{t("Fast toppkote")}</label>
              {param.murFast ? <><input type="number" step="0.05" value={param.murTopp} onChange={(e) => settParam({ ...param, murTopp: parseFloat(e.target.value) || 0 })} /><i>m</i></>
                : <Lengde verdi={param.murH} steg={50} sett={(v) => settParam({ ...param, murH: v })} />}</Felt>
            <Felt tittel={t("Tykkelse")}><Lengde verdi={param.murT} steg={10} sett={(v) => settParam({ ...param, murT: v })} /></Felt>
            <span className="va-tom">{param.murFast ? t("Toppen ligger flatt i valgt kote.") : t("Toppen følger terrenget i valgt høyde over det. Tykkelse 0 gir vanlig tykkelse for typen.")}</span>
          </>}
          {param.lArt === "gjerde" && <>
            <Felt tittel={t("Type")}><select value={param.gjerdeArt} onChange={(e) => settParam({ ...param, gjerdeArt: e.target.value })}>
              {([["staket", "Stakittgjerde"], ["plank", "Levegg / plankegjerde"], ["netting", "Nettinggjerde"], ["spiler", "Spilegjerde stål"]] as const).map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></Felt>
            <Felt tittel={t("Høyde")}><Lengde verdi={param.gjerdeH} steg={50} sett={(v) => settParam({ ...param, gjerdeH: v })} /></Felt>
          </>}
        </>}
        {verktoy === "terrengflate" && <>
          <Felt tittel={t("Type")}><Verktoytype verktoy="terrengflate" vt={{ terrengflate: FLATETYPER }} verdi={FLATETYPER.find((x) => x.p.art === param.flateArt)?.navn || ""} sett={(ti) => settParam({ ...param, flateArt: ti.p!.art })} /></Felt>
          <Felt tittel={t("Høyde")}><label className="va-avkryss"><input type="checkbox" checked={param.flatePlan} onChange={(e) => settParam({ ...param, flatePlan: e.target.checked })} />{t("Planert (flat)")}</label>
            {param.flatePlan && <><input type="number" step="0.05" value={param.flateH} onChange={(e) => settParam({ ...param, flateH: parseFloat(e.target.value) || 0 })} /><i>m</i></>}</Felt>
          <span className="va-tom">{param.flatePlan ? t("Flaten legges flatt i valgt høyde.") : t("Flaten følger terrenget.")}</span>
        </>}
        {verktoy === "vegetasjon" && <>
          <Felt tittel={t("Type")}><Verktoytype verktoy="vegetasjon" vt={{ vegetasjon: VEGTYPER }} verdi={VEGTYPER.find((x) => x.p.art === param.vegArt)?.navn || ""} sett={(ti) => settParam({ ...param, vegArt: ti.p!.art, vegH: 0, vegK: 0 })} /></Felt>
          <Felt tittel={t("Høyde")}><input type="number" step="0.5" placeholder={String(VEGTYPER.find((x) => x.p.art === param.vegArt)?.p.hoyde ?? "")} value={param.vegH || ""} onChange={(e) => settParam({ ...param, vegH: parseFloat(e.target.value) || 0 })} /><i>m</i></Felt>
          <Felt tittel={param.vegArt === "hekk" ? t("Bredde") : t("Kronediameter")}><input type="number" step="0.5" placeholder={String(VEGTYPER.find((x) => x.p.art === param.vegArt)?.p.krone ?? "")} value={param.vegK || ""} onChange={(e) => settParam({ ...param, vegK: parseFloat(e.target.value) || 0 })} /><i>m</i></Felt>
          <span className="va-tom">{param.vegArt === "hekk" ? t("Klikk start og slutt på hekken.") : t("Klikk der treet eller busken skal stå. Den settes på terrenget.")}</span>
        </>}
        {verktoy === "takopplett" && <>
          <Felt tittel={t("Tak")}><select value={param.arkType} onChange={(e) => settParam({ ...param, arkType: e.target.value })}><option value="saltak">{t("Saltak (ark)")}</option><option value="pulttak">{t("Pulttak (takopplett)")}</option><option value="flatt">{t("Flatt")}</option></select></Felt>
          <Felt tittel={t("Bredde")}><Mm steg={50} verdi={param.arkB} sett={(v) => settParam({ ...param, arkB: v === "" ? 0 : v })} /></Felt>
          <Felt tittel={t("Fronthøyde")}><Mm steg={50} verdi={param.arkH} sett={(v) => settParam({ ...param, arkH: v === "" ? 0 : v })} /></Felt>
          {param.arkType !== "flatt" && <Felt tittel={t("Takvinkel")}><input type="number" step="1" placeholder={param.arkType === "saltak" ? t("som hovedtaket") : t("auto")} value={param.arkVinkel} onChange={(e) => settParam({ ...param, arkVinkel: e.target.value })} /><i>°</i></Felt>}
          <Felt tittel={t("Utstikk")}><Mm steg={50} verdi={param.arkUtstikk} sett={(v) => settParam({ ...param, arkUtstikk: v === "" ? 0 : v })} /></Felt>
          <Felt tittel={t("Vindu i fronten")}><input type="checkbox" checked={param.arkVindu} onChange={(e) => settParam({ ...param, arkVindu: e.target.checked })} /></Felt>
        </>}
        {verktoy === "takvindu" && <>
          <Felt tittel={t("Størrelse")}><select value={`${param.tvB}x${param.tvL}`} onChange={(e) => { const [b, l] = e.target.value.split("x").map(Number); settParam({ ...param, tvB: b, tvL: l }); }}>
            {[[550, 780], [660, 1180], [780, 980], [780, 1180], [780, 1400], [940, 1600], [1140, 1180], [1340, 980]].map(([b, l]) => <option key={b + "x" + l} value={`${b}x${l}`}>{b / 10} × {l / 10} cm</option>)}</select></Felt>
          <Felt tittel={t("Bredde")}><Mm steg={10} verdi={param.tvB} sett={(v) => settParam({ ...param, tvB: v === "" ? 0 : v })} /></Felt>
          <Felt tittel={t("Lengde")}><Mm steg={10} verdi={param.tvL} sett={(v) => settParam({ ...param, tvL: v === "" ? 0 : v })} /></Felt>
        </>}
        {verktoy === "kote" && <>
          <Felt tittel={t("Kotemål")}><select value={param.koteFast ? "fast" : "auto"} onChange={(e) => settParam({ ...param, koteFast: e.target.value === "fast" })}>
            <option value="auto">{t("Assosiativ – leser flaten i modellen")}</option><option value="fast">{t("Fast høyde over etasjenivå")}</option></select></Felt>
          {param.koteFast && <Felt tittel={t("Høyde over etasjenivå")}><input value={param.koteVerdi} onChange={(e) => settParam({ ...param, koteVerdi: e.target.value })} /><i>m</i></Felt>}
        </>}
        {verktoy === "nordpil" && <Felt tittel={t("Vinkel fra opp")}><input type="number" step="1" value={param.nordVinkel} onChange={(e) => settParam({ ...param, nordVinkel: parseFloat(e.target.value) || 0 })} /><i>°</i></Felt>}
        {(verktoy === "kopier") && <Felt tittel={t("Antall kopier")}><input type="number" min="1" step="1" value={param.kopiAntall} onChange={(e) => settParam({ ...param, kopiAntall: Math.max(1, parseInt(e.target.value) || 1) })} /></Felt>}
        {verktoy === "speil" && <label className="va-hake"><input type="checkbox" defaultChecked={false} onChange={(e) => { (window as any).__speilKopi = e.target.checked; }} />{t("Lag kopi")}</label>}
        {["vegg", "dekke", "dor", "vindu"].includes(verktoy) && <button className="va-innst" onClick={() => settInnstillinger(true)} title={t("Innstillinger for verktøyet")}>⚙ {t("Innstillinger")}</button>}
        {verktoy === "tak" && <>
          <Felt tittel={t("Type")}><Verktoytype verktoy="tak" vt={vtyper} ekstra={typerAv("IfcRoofType") as TypeInfo[]} verdi={param.takTypeId || param.typeNavn.tak || ""} onBehandle={() => settTypebeh("IfcRoofType")}
            sett={(ti) => settParam({ ...param, takTypeId: ti.id.startsWith("vt:") ? "" : ti.id, typeNavn: { ...param.typeNavn, tak: ti.id.startsWith("vt:") ? ti.navn : "" }, taktykkelse: ti.tykkelse || param.taktykkelse, taktype: /^Flatt/.test(ti.navn) ? "flatt" : param.taktype === "flatt" ? "saltak" : param.taktype })} /></Felt>
          <label>{t("Taktype")}<select value={param.taktype} onChange={(e) => settParam({ ...param, taktype: e.target.value })}>
            <option value="saltak">{t("Saltak")}</option><option value="valm">{t("Valmtak")}</option><option value="pult">{t("Pulttak")}</option><option value="flatt">{t("Flatt tak")}</option></select></label>
          {param.taktype !== "flatt" && <label>{t("Takvinkel")}<input type="number" step="1" value={param.takvinkel} onChange={(e) => settParam({ ...param, takvinkel: parseFloat(e.target.value) || 0 })} /><i>°</i></label>}
          <label>{t("Tykkelse")}<Lengde verdi={param.taktykkelse} steg={10} sett={(v) => settParam({ ...param, taktykkelse: v })} /></label>
          <label>{t("Utstikk")}<Lengde verdi={param.utstikk} steg={10} sett={(v) => settParam({ ...param, utstikk: v })} /></label>
        </>}
        {verktoy === "carport" && <>
          <Felt tittel={t("Høyde")}><Mm verdi={param.cpH} sett={(v) => settParam({ ...param, cpH: Number(v) || 0 })} /></Felt>
          <Felt tittel={t("Tak")}><select value={param.cpTak} onChange={(e) => settParam({ ...param, cpTak: e.target.value })}><option value="pult">{t("Pulttak")}</option><option value="flatt">{t("Flatt tak")}</option><option value="saltak">{t("Saltak")}</option><option value="ingen">{t("Pergola (bare lekter)")}</option></select></Felt>
        </>}
        {verktoy === "kjokken" && <>
          <label className="va-hake"><input type="checkbox" checked={!!param.kjOppvask} onChange={(e) => settParam({ ...param, kjOppvask: e.target.checked })} />{t("Oppvaskkum")}</label>
          <label className="va-hake"><input type="checkbox" checked={!!param.kjKomfyr} onChange={(e) => settParam({ ...param, kjKomfyr: e.target.checked })} />{t("Komfyr")}</label>
          <label className="va-hake"><input type="checkbox" checked={!!param.kjOverskap} onChange={(e) => settParam({ ...param, kjOverskap: e.target.checked })} />{t("Overskap og ventilator")}</label>
          <Innredningsvalg p={param} sett={(x) => settParam({ ...param, ...x })} benk />
        </>}
        {verktoy === "garderobe" && <>
          <Felt tittel={t("Dører")}><div className="va-segment"><button className={!param.gaSkyve ? "på" : ""} onClick={() => settParam({ ...param, gaSkyve: false })}>{t("Hengslet")}</button><button className={param.gaSkyve ? "på" : ""} onClick={() => settParam({ ...param, gaSkyve: true })}>{t("Skyvedører")}</button></div></Felt>
          <Felt tittel={t("Høyde")}><Mm verdi={param.gaH} sett={(v) => settParam({ ...param, gaH: Number(v) || 2100 })} /></Felt>
          <Innredningsvalg p={param} sett={(x) => settParam({ ...param, ...x })} />
        </>}
        {verktoy === "sjakt" && <Felt tittel={t("Opp til")}><select value={param.sjaktTil} onChange={(e) => settParam({ ...param, sjaktTil: e.target.value })}>
          <option value="">{t("Øverste etasje (og taket)")}</option>{(status?.etasjer || []).map((x: any) => <option key={x.id} value={x.id}>{x.navn}</option>)}</select></Felt>}
        {verktoy === "balkong" && <>
          <Felt tittel={t("Tykkelse")}><Mm verdi={param.balT} sett={(v) => settParam({ ...param, balT: Number(v) || 0 })} /></Felt>
          <Felt tittel={t("Under gulvet")}><Mm verdi={param.balSenk} sett={(v) => settParam({ ...param, balSenk: Number(v) || 0 })} /></Felt>
          <Felt tittel={t("Rekkverk")}><Mm verdi={param.balH} sett={(v) => settParam({ ...param, balH: Number(v) || 0 })} /></Felt>
          <Felt tittel={t("Fylling")}><select value={param.balFyll} onChange={(e) => settParam({ ...param, balFyll: e.target.value })}><option value="glass">{t("Glass")}</option><option value="spiler">{t("Spiler")}</option><option value="ingen">{t("Bare håndløper")}</option><option value="uten">{t("Ingen rekkverk")}</option></select></Felt>
        </>}
        {verktoy === "pipe" && <>
          <Felt tittel={t("Form")}><select value={param.pipeForm} onChange={(e) => settParam({ ...param, pipeForm: e.target.value })}><option value="rektangel">{t("Rektangulær")}</option><option value="rund">{t("Rund")}</option></select></Felt>
          <Felt tittel={t(param.pipeForm === "rund" ? "Diameter" : "Bredde")}><Mm verdi={param.pipeB} sett={(v) => settParam({ ...param, pipeB: Number(v) || 0 })} /></Felt>
          {param.pipeForm === "rektangel" && <Felt tittel={t("Dybde")}><Mm verdi={param.pipeD} sett={(v) => settParam({ ...param, pipeD: Number(v) || 0 })} /></Felt>}
          <Felt tittel={t("Røykløp")}><Mm verdi={param.pipeLop} sett={(v) => settParam({ ...param, pipeLop: Number(v) || 0 })} /></Felt>
          <Felt tittel={t("Over taket")}><Mm verdi={param.pipeOver} sett={(v) => settParam({ ...param, pipeOver: Number(v) || 0 })} /></Felt>
          <Felt tittel={t("Materiale")}><select value={param.pipeMat} onChange={(e) => settParam({ ...param, pipeMat: e.target.value })}><option value="tegl">{t("Tegl")}</option><option value="puss">{t("Pusset")}</option><option value="stal">{t("Stål")}</option></select></Felt>
        </>}
        {verktoy === "soyle" && <>
          <Felt tittel={t("Kompleks profil")}><select value={param.soKompleks} onChange={(e) => settParam({ ...param, soKompleks: e.target.value })}><option value="">{t("Ingen (standardprofil)")}</option>{kompProf.filter((x) => x.bruk.includes("soyle")).map((x) => <option key={x.navn} value={x.navn}>{x.navn}</option>)}</select><button title={t("Komplekse profiler …")} onClick={() => settProfbeh(true)}>…</button></Felt>
          <Profilvalg motor={motor} system={param.soSystem} dim={param.soDim} sett={(sy, d) => settParam({ ...param, soSystem: sy, soDim: d })} />
          <label>{t("Høyde")}<Mm steg={10} plassholder={t("Etasje")} verdi={param.soH} sett={(v) => settParam({ ...param, soH: String(v) })} /></label>
          <label>{t("Vinkel")}<input type="number" step="5" value={param.soVinkel} onChange={(e) => settParam({ ...param, soVinkel: e.target.value })} /><i>°</i></label>
          <label className="va-hake"><input type="checkbox" checked={param.soBaer} onChange={(e) => settParam({ ...param, soBaer: e.target.checked })} />{t("Bærende")}</label>
          <label className="va-hake"><input type="checkbox" checked={param.soUte} onChange={(e) => settParam({ ...param, soUte: e.target.checked })} />{t("Utvendig")}</label>
        </>}
        {verktoy === "bjelke" && <>
          <Felt tittel={t("Kompleks profil")}><select value={param.bjKompleks} onChange={(e) => settParam({ ...param, bjKompleks: e.target.value })}><option value="">{t("Ingen (standardprofil)")}</option>{kompProf.filter((x) => x.bruk.includes("bjelke")).map((x) => <option key={x.navn} value={x.navn}>{x.navn}</option>)}</select><button title={t("Komplekse profiler …")} onClick={() => settProfbeh(true)}>…</button></Felt>
          <Profilvalg motor={motor} system={param.bjSystem} dim={param.bjDim} sett={(sy, d) => settParam({ ...param, bjSystem: sy, bjDim: d })} />
          <Felt tittel={t("Geometrimetode")}><Valg verdi={param.bjForm} sett={(v) => settParam({ ...param, bjForm: v })} valg={[["rett", t("Rett bjelke"), "M4 12h16"], ["bue", t("Buet bjelke (start, slutt, punkt på buen)"), "M4 18a10 10 0 0 1 16 0"]]} /></Felt>
          {param.bjForm === "bue" && <><Felt tittel={t("Bue")}><select value={param.bjBue} onChange={(e) => settParam({ ...param, bjBue: e.target.value })}><option value="ekte">{t("Ekte bue")}</option><option value="segmentert">{t("Segmentert (rette biter)")}</option></select></Felt>
            {param.bjBue === "segmentert" && <label>{t("Segmenter")}<input type="number" min={2} max={64} value={param.bjSeg} onChange={(e) => settParam({ ...param, bjSeg: Number(e.target.value) })} style={{ width: 56 }} /></label>}</>}
          <label>{t("Ankerpunkt")}<select value={param.bjPos} onChange={(e) => settParam({ ...param, bjPos: e.target.value })}>
            <option value="overkant">{t("Overkant")}</option><option value="senter">{t("Senter")}</option><option value="underkant">{t("Underkant")}</option></select></label>
          <label>{t("Høyde start")}<Mm steg={10} plassholder={t("Etasje")} verdi={param.bjOk} sett={(v) => settParam({ ...param, bjOk: String(v) })} /></label>
          <label title={t("Annen høyde i sluttpunktet gir skrå bjelke")}>{t("Høyde slutt")}<Mm steg={10} plassholder={t("Som start")} verdi={param.bjSk} sett={(v) => settParam({ ...param, bjSk: String(v) })} /></label>
          <label className="va-hake"><input type="checkbox" checked={param.bjBaer} onChange={(e) => settParam({ ...param, bjBaer: e.target.checked })} />{t("Bærende")}</label>
          <label className="va-hake"><input type="checkbox" checked={param.bjUte} onChange={(e) => settParam({ ...param, bjUte: e.target.checked })} />{t("Utvendig")}</label>
        </>}
        {verktoy === "etikett" && param.etikettInnhold === "nokkel" && <Felt tittel={t("Kode")}><select value={param.etikettKode} onChange={(e) => settParam({ ...param, etikettKode: e.target.value })}>
          {!nokler.length && <option value="">{t("Ingen koder – lag dem under Dokument → Nøkkelnotater")}</option>}
          {nokler.map((x) => <option key={x.kode} value={x.kode}>{x.kode} – {x.tekst}</option>)}</select></Felt>}
        {verktoy === "etikett" && <Felt tittel={t("Innhold")}><select value={param.etikettInnhold} onChange={(e) => settParam({ ...param, etikettInnhold: e.target.value })}>
          <option value="oppbygging">{t("Type og oppbygging")}</option><option value="sjikt">{t("Materiale i sjiktet")}</option><option value="nokkel">{t("Nøkkelnotat (kode)")}</option><option value="type">{t("Type")}</option><option value="merke">{t("Merke og størrelse (dør/vindu)")}</option>
          <option value="overflater">{t("Overflater (rom)")}</option><option value="uverdi">{t("U-verdi")}</option><option value="brann">{t("Brannklasse")}</option></select></Felt>}
        {verktoy === "rampe" && <>
          <label>{t("Bredde")}<Lengde verdi={param.rampeB} steg={10} sett={(v) => settParam({ ...param, rampeB: v })} /></label>
          <label>{t("Stigning opp")}<Lengde steg={10} verdi={param.rampeH > 0 ? param.rampeH : null} plassholder={t("til etasjen over")} sett={(v) => settParam({ ...param, rampeH: v })} /></label>
          <label className="va-hake" title={t("Håndløpere på begge sider i 900 og 700 mm høyde, forlenget 300 mm vannrett i endene (universell utforming)")}><input type="checkbox" checked={!!param.rampeHand} onChange={(e) => settParam({ ...param, rampeHand: e.target.checked })} />{t("Håndløpere")}</label>
        </>}
        {verktoy === "nabobygg" && <>
          <label>{t("Navn")}<input value={param.naboNavn} onChange={(e) => settParam({ ...param, naboNavn: e.target.value })} /></label>
          <label>{t("Mønehøyde (relativ kote)")}<Mm steg={10} plassholder="—" verdi={param.naboH} sett={(v) => settParam({ ...param, naboH: String(v) })} /></label>
        </>}
        {verktoy === "himling" && <>
          <label>{t("Høyde over gulv")}<Lengde verdi={param.himlingH} steg={10} sett={(v) => settParam({ ...param, himlingH: v })} /></label>
          <Himlingsvalg motor={motor} verdi={param.himlingMat} sett={(v) => settParam({ ...param, himlingMat: v })} />
          <label title={t("Avstand fra underkant himling til konstruksjonen over. Tomt = opp til etasjen over.")}>{t("Nedheng")}<Mm steg={10} plassholder={t("Auto")} verdi={param.himlingHeng} sett={(v) => settParam({ ...param, himlingHeng: String(v) })} /></label>
        </>}
        {verktoy === "terrengpunkt" && <label>{t("Kote")}<Lengde verdi={param.terrengZ} steg={10} sett={(v) => settParam({ ...param, terrengZ: v })} /></label>}
        {verktoy === "trapp" && <>
          <Felt tittel={t("Type")}><Verktoytype verktoy="trapp" vt={vtyper} verdi={param.typeNavn.trapp || ""} sett={(ti) => settParam({ ...param, typeNavn: { ...param.typeNavn, trapp: ti.navn }, trappForm: ti.p!.form, trappB: ti.p!.bredde, trappMat: ti.p!.materiale })} /></Felt>
          <Felt tittel={t("Form")}><Valg verdi={param.trappForm} sett={(v) => settParam({ ...param, trappForm: v })} valg={[
            ["rett", t("Rett trapp"), "M5 20V4 M19 20V4 M5 8h14 M5 12h14 M5 16h14"],
            ["L", t("L-trapp med repos"), "M4 20V8h12 M8 20v-8h8 M4 8V4h16v8h-4"],
            ["U", t("U-trapp med repos"), "M4 20V4h16v16 M10 20V10h4v10 M4 8h6 M14 8h6"],
            ["spiral", t("Spiraltrapp"), "M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0 M12 12L21 12 M12 12l6.4 6.4 M12 12L12 21 M12 12l-6.4 6.4 M12 12L3 12"]]} /></Felt>
          {param.trappForm === "spiral" && <><label>{t("Radius")}<Lengde verdi={param.spiralR} steg={50} sett={(v) => settParam({ ...param, spiralR: v })} /></label>
            <label className="va-hake"><input type="checkbox" checked={param.spiralMotKlokka} onChange={(e) => settParam({ ...param, spiralMotKlokka: e.target.checked })} />{t("Mot klokka opp")}</label></>}
          <label>{t("Bredde")}<Lengde verdi={param.trappB} steg={10} sett={(v) => settParam({ ...param, trappB: v })} /></label>
          {(param.trappForm === "L" || param.trappForm === "U") && <Felt tittel={t("Hjørne")}><select value={String(param.trappVende)} onChange={(e) => settParam({ ...param, trappVende: Number(e.target.value) })}>
            <option value="0">{t("Repos")}</option><option value="2">{t("2 vendetrinn")}</option><option value="3">{t("3 vendetrinn")}</option><option value="4">{t("4 vendetrinn")}</option></select></Felt>}
        </>}
        {verktoy === "rekkverk" && <Felt tittel={t("Type")}><Verktoytype verktoy="rekkverk" vt={vtyper} verdi={param.typeNavn.rekkverk || ""} sett={(ti) => settParam({ ...param, typeNavn: { ...param.typeNavn, rekkverk: ti.navn }, rekkverkH: ti.p!.hoyde, rekkverkFyll: ti.p!.fylling, rekkverkMat: ti.p!.materiale })} /></Felt>}
        {verktoy === "rekkverk" && <label>{t("Høyde")}<Lengde verdi={param.rekkverkH} steg={10} sett={(v) => settParam({ ...param, rekkverkH: v })} /></label>}
        {verktoy === "rom" && <Romvalg motor={motor} p={param} sett={(x) => settParam({ ...param, ...x })} />}
        {verktoy === "objekt" && <>
          <Felt tittel={t("Bibliotek")}><Objektvelger kategorier={{ ...biblKat, ...(mittBibl.length ? { [t("Mitt bibliotek")]: mittBibl.map((o) => ({ navn: o.navn, farge: [0.8, 0.8, 0.82], deler: o.storrelse ? [[0, 0, 0, o.storrelse[0] * o.enhet, (o.opp === "y" ? o.storrelse[2] : o.storrelse[1]) * o.enhet, (o.opp === "y" ? o.storrelse[1] : o.storrelse[2]) * o.enhet]] : [[0, 0, 0, 0.6, 0.6, 0.6]] })) } : {}) }}
            verdi={forslagImport.current ? forslagImport.current.navn || "" : param.objekt}
            sett={(v) => { const m = mittBibl.find((o) => o.navn === v); forslagImport.current = m ? { sti: m.fil, navn: m.navn, enhet: m.enhet, opp: m.opp, valgte: m.valgte || undefined, hoyde: m.hoyde ?? undefined } : null; settParam({ ...param, objekt: m ? param.objekt : v }); settOmtegn((x) => x + 1); }} /></Felt>
          <button className="va-lenke" onClick={() => settImportDialog({})}>{t("Importer …")}</button>
          <label>{t("Vinkel")}<input type="number" step="90" value={param.objektVinkel} onChange={(e) => settParam({ ...param, objektVinkel: parseFloat(e.target.value) || 0 })} /><i>°</i></label>
        </>}
        {verktoy === "elektro" && <>
          <Felt tittel={t("Symbol")}><Verktoytype verktoy="el" vt={{ el: ELTYPER }} verdi={ELTYPER.find((x) => x.p.sym === param.elSymbol)?.navn || ""} sett={(ti) => settParam({ ...param, elSymbol: ti.p!.sym, elHoyde: 0 })} /></Felt>
          <label>{t("Høyde")}<Lengde steg={10} verdi={param.elHoyde > 0 ? param.elHoyde : null} plassholder={t("standard")} sett={(v) => settParam({ ...param, elHoyde: v })} /></label>
          {param.elSymbol !== "tavle" && <><label>{t("Kurs")}<select value={param.kurs} onChange={(e) => settParam({ ...param, kurs: e.target.value })}>
            <option value="">{t("Ingen")}</option>{(elektro?.kurser || []).map((k: any) => <option key={k.id} value={k.id}>{k.navn}{k.tavleNavn ? ` · ${k.tavleNavn}` : ""}</option>)}</select></label>
          <button onClick={() => settNyKurs({ navn: `Kurs ${(elektro?.kurser?.length || 0) + 1}`, tavle: elektro?.tavler?.[0]?.id || "", sikring: "16", kabeltype: "PR 3G1,5" })}>{t("Ny kurs")}</button></>}
        </>}
        {verktoy === "kabel" && <>
          <label>{t("Art")}<select value={param.kabelArt} onChange={(e) => settParam({ ...param, kabelArt: e.target.value })}>
            <option value="kabel">{t("Kabel")}</option><option value="rør">{t("Trekkerør")}</option></select></label>
          <label>{t("Høyde")}<Lengde verdi={param.kabelH} steg={10} sett={(v) => settParam({ ...param, kabelH: v })} /></label>
          <label title={t("Ekstra lengde for opp- og nedføringer til punktene")}>{t("Tillegg")}<input type="number" step="0.5" value={param.kabelTillegg} onChange={(e) => settParam({ ...param, kabelTillegg: parseFloat(e.target.value) || 0 })} /><i>m</i></label>
          <label>{t("Kurs")}<select value={param.kurs} onChange={(e) => settParam({ ...param, kurs: e.target.value })}>
            <option value="">{t("Ingen")}</option>{(elektro?.kurser || []).map((k: any) => <option key={k.id} value={k.id}>{k.navn}{k.tavleNavn ? ` · ${k.tavleNavn}` : ""}</option>)}</select></label>
          <button onClick={() => settNyKurs({ navn: `Kurs ${(elektro?.kurser?.length || 0) + 1}`, tavle: elektro?.tavler?.[0]?.id || "", sikring: "16", kabeltype: "PR 3G1,5" })}>{t("Ny kurs")}</button>
        </>}
        {verktoy === "kanal" && <>
          <Felt tittel={t("Type")}><Verktoytype verktoy="kanal" vt={{ kanal: KANALTYPER }} verdi={""} sett={(ti) => settParam({ ...param, ...ti.p })} /></Felt>
          <label>{t("System")}<select value={param.kanalSystem} onChange={(e) => settParam({ ...param, kanalSystem: e.target.value })}>{VVS_SYSTEMER.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></label>
          <label>{t("Form")}<select value={param.kanalForm} onChange={(e) => settParam({ ...param, kanalForm: e.target.value })}><option value="rund">{t("Rund")}</option><option value="rekt">{t("Rektangulær")}</option></select></label>
          {param.kanalForm === "rund" ? <label>Ø<Lengde verdi={param.kanalD} steg={5} sett={(v) => settParam({ ...param, kanalD: v })} /></label>
            : <><label>{t("Bredde")}<Lengde verdi={param.kanalB} steg={10} sett={(v) => settParam({ ...param, kanalB: v })} /></label>
              <label>{t("Høyde")}<Lengde verdi={param.kanalH} steg={10} sett={(v) => settParam({ ...param, kanalH: v })} /></label></>}
          <label title={t("Senter over gulvet")}>{t("Senter")}<Lengde verdi={param.kanalZ} steg={10} sett={(v) => settParam({ ...param, kanalZ: v })} /></label>
        </>}
        {verktoy === "ror" && <>
          <Felt tittel={t("Type")}><Verktoytype verktoy="ror" vt={{ ror: RORTYPER }} verdi={RORTYPER.find((x) => x.p.rorSystem === param.rorSystem && Math.abs(Number(x.p.rorD) - param.rorD) < 1e-4)?.navn || ""} sett={(ti) => settParam({ ...param, ...ti.p })} /></Felt>
          <label>{t("System")}<select value={param.rorSystem} onChange={(e) => settParam({ ...param, rorSystem: e.target.value })}>{VVS_SYSTEMER.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></label>
          <label>Ø<Lengde verdi={param.rorD} steg={1} sett={(v) => settParam({ ...param, rorD: v })} /></label>
          <label title={t("Senter over gulvet")}>{t("Senter")}<Lengde verdi={param.rorZ} steg={10} sett={(v) => settParam({ ...param, rorZ: v })} /></label>
        </>}
        {(verktoy as string) === "stige" && <>
          <label>{t("Føring")}<select value={param.stigeArt} onChange={(e) => settParam({ ...param, stigeArt: e.target.value, stigeSystem: e.target.value === "kanal" ? "Avtrekk" : "Spillvann" })}><option value="ror">{t("Rør")}</option><option value="kanal">{t("Kanal")}</option></select></label>
          <label>{t("System")}<select value={param.stigeSystem} onChange={(e) => settParam({ ...param, stigeSystem: e.target.value })}>{VVS_SYSTEMER.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></label>
          {param.stigeArt === "kanal" && <label>{t("Form")}<select value={param.stigeForm} onChange={(e) => settParam({ ...param, stigeForm: e.target.value })}><option value="rund">{t("Rund")}</option><option value="rekt">{t("Rektangulær")}</option></select></label>}
          {param.stigeArt === "ror" || param.stigeForm === "rund" ? <label>Ø<Lengde verdi={param.stigeD} steg={5} sett={(v) => settParam({ ...param, stigeD: v })} /></label>
            : <><label>{t("Bredde")}<Lengde verdi={param.stigeB} steg={10} sett={(v) => settParam({ ...param, stigeB: v })} /></label>
              <label>{t("Høyde")}<Lengde verdi={param.stigeH} steg={10} sett={(v) => settParam({ ...param, stigeH: v })} /></label></>}
          <label>{t("Til etasje")}<select value={param.stigeTil || etasjeId || ""} onChange={(e) => settParam({ ...param, stigeTil: e.target.value })}>{(status?.etasjer || []).map((x: any) => <option key={x.id} value={x.id}>{x.navn}</option>)}</select></label>
        </>}
        {verktoy === "ventil" && <>
          <Felt tittel={t("Type")}><Verktoytype verktoy="ventil" vt={{ ventil: VENTILTYPER }} verdi={VENTILTYPER.find((x) => x.p.ventilSystem === param.ventilSystem && x.p.ventilQ === param.ventilQ)?.navn || ""} sett={(ti) => settParam({ ...param, ...ti.p })} /></Felt>
          <label>{t("System")}<select value={param.ventilSystem} onChange={(e) => settParam({ ...param, ventilSystem: e.target.value })}><option value="Tilluft">{t("Tilluft")}</option><option value="Avtrekk">{t("Avtrekk")}</option></select></label>
          <label>{t("Luftmengde")}<input type="number" step="5" value={param.ventilQ} onChange={(e) => settParam({ ...param, ventilQ: parseFloat(e.target.value) || 0 })} /><i>m³/h</i></label>
          <label>Ø<Lengde verdi={param.ventilD} steg={5} sett={(v) => settParam({ ...param, ventilD: v })} /></label>
        </>}
        <div className="va-fyll" />
        {sam.aktiv && <label className="va-hake"><input type="checkbox" checked={visRes} onChange={(e) => settVisRes(e.target.checked)} />{t("Vis reservasjoner")}</label>}
        {modus === "3d" && <label className="va-hake" title={t("Stavene, flatene og knutepunktene i den analytiske konstruksjonsmodellen")}><input type="checkbox" checked={visAnalytisk} onChange={(e) => settVisAnalytisk(e.target.checked)} />{t("Analytisk modell")}</label>}
        {modus === "3d" && <label className="va-hake" title={t("Demper dagslyset og tenner lampene i modellen med lysstrøm og fargetemperatur")}><input type="checkbox" checked={kveld} onChange={(e) => settKveld(e.target.checked)} />{t("Kveld – lamper på")}</label>}
        {modus === "3d" && <label className="va-hake"><input type="checkbox" checked={visRom3d} onChange={(e) => settVisRom3d(e.target.checked)} />{t("Vis rom")}</label>}
        {modus === "plan" && <button onClick={() => settUnderlagDialog(true)}>{t("Underlag")}{underlag ? " ✓" : ""}</button>}
      </div>

      <div className="va-midt" style={{ ...(oppsett === "band" ? { gridTemplateColumns: (paletter.navigator || paletter.egenskaper) && modus !== "kontroll" && modus !== "render" ? "var(--va-side-b, 300px) 1fr 0px" : "0px 1fr 0px" } : {}), ["--va-verktoy-b" as any]: (paletter.verktoy ? verktoyB : 0) + "px", ["--va-side-b" as any]: sideB + "px", ["--va-ikon" as any]: Math.round(Math.min(30, Math.max(18, verktoyB / 4.2))) + "px", ["--va-verktoy-tekst" as any]: Math.min(14, Math.max(10, verktoyB / 7)).toFixed(1) + "px" }}>
        {oppsett !== "band" && paletter.verktoy && <DraKant side="venstre" bredde={verktoyB} sett={settVerktoyB} min={56} maks={280} />}
        {oppsett === "band" && modus !== "kontroll" && modus !== "render" && (paletter.navigator || paletter.egenskaper) && <DraKant side="venstre" bredde={sideB} sett={settSideB} min={240} maks={720} />}
        {oppsett !== "band" && modus !== "kontroll" && modus !== "render" && (paletter.navigator || paletter.egenskaper) && <DraKant side="hoyre" bredde={sideB} sett={settSideB} min={240} maks={720} />}
        <nav className={"va-verktoy" + (verktoyStil === "liste" ? " liste" : verktoyB >= 140 ? " to-kolonner" : "")} style={paletter.verktoy ? undefined : { width: 0, minWidth: 0, padding: 0, border: "none", overflow: "hidden", visibility: "hidden" }}>
          <button className="va-elementknapp" onClick={() => settElementDlg(true)} title={t("Alle elementer: se, bruk, rediger, lag nye og egne grupper")}><Ikon d="M4 4h7v7H4z M13 4h7v7h-7z M4 13h7v7H4z M13 13h7v7h-7z" /><span>{t("Elementer")}</span></button>
          {PALETT.map((kat) => {
            const lukket = lukkedeKat.includes(kat.id);
            const info = (p: Palettpost) => typeof p === "string" ? { ...vInfo(p), base: p, param: undefined as Record<string, unknown> | undefined, handling: undefined as string | undefined, tips: undefined as string | undefined } : { tast: "", ...p, base: p.base, param: p.param, handling: p.handling, tips: p.tips };
            const aktiv = (p: Palettpost) => { const i = info(p); return !i.handling && verktoy === (i.base || i.id) && (typeof p === "string" ? !aktivVariant || aktivVariant === p : aktivVariant === i.id); };
            const synlige = lukket ? kat.poster.filter(aktiv) : kat.poster;
            return <Fragment key={kat.id}>
              <button className={"va-verktoy-seksjon" + (lukket ? " lukket" : "")} onClick={() => vekslKat(kat.id)} title={lukket ? t("Vis verktøyene") : t("Skjul verktøyene")}>
                <i>{lukket ? "▸" : "▾"}</i>{t(kat.navn)}{lukket && <small>{kat.poster.length}</small>}</button>
              {synlige.map((p) => { const i = info(p); return (
                <button key={kat.id + i.id} className={aktiv(p) ? "på" : ""} onClick={() => brukPalett(p)} title={`${t(i.navn)}${i.tast ? ` (${i.tast})` : ""}${i.tips ? " – " + t(i.tips) : ""}`}>
                  <Ikon d={i.ikon} /><span>{t(i.navn)}</span>
                </button>); })}
            </Fragment>;
          })}
        </nav>
        {modus === "tegning" && <Tegninger motor={motor} kjor={kjor} status={status} start={startTegning} valgteDeler={valgt} velgDel={(id) => tf.current?.settValgt(id ? [id] : [])} bilde3d={() => tf.current?.bilde3d()} kamera3d={() => { const k = tf.current?.kameraMal(); return k ? { pos: k.pos.toArray(), mal: k.mal.toArray(), fov: k.fov } : null; }}
          bilde3dFra={(k) => { const f = tf.current as any; if (!f) return null; const gml = f.kameraMal(); f.settKameraMal(k); const d = f.bilde3d(); f.settKameraMal({ pos: gml.pos.toArray(), mal: gml.mal.toArray(), fov: gml.fov }); return d; }} apne2D={(id) => { settEtasjeId(id); settModus("plan"); settMelding(t("Du tegner nå rett på tegningen. Tekst, etiketter, mål, linjer og skravur kommer med på arket.")); }} />}
        {modus === "lister" && <Lister motor={motor} kjor={kjor} status={status} visDel={visDel} />}
        {modus === "render" && <Render tf={() => tf.current} />}
        <main className="va-flate" ref={flateRef} style={["tegning", "lister", "render"].includes(modus) ? { display: "none" } : undefined}>
          {status && status.antallDeler === 0 && modus === "plan" && !underlag && <div className="va-tomstart">
            <b>{t("Tomt prosjekt")}</b>
            <span>{t("Begynn med Vegg i båndet, eller åpne eller importer en modell under Fil. F1 åpner bruksanvisningen.")}</span>
          </div>}
          {melding && <div className="va-melding" onClick={() => settMelding("")} title={t("Klikk for å lukke")}>{melding}</div>}
          {feil && <Feilboks info={feilInfo.current && feilInfo.current.melding === feil ? feilInfo.current : { melding: feil, art: "bruker" }} lukk={() => settFeil("")} />}
        </main>
        {modus === "kontroll" && <Kontroll motor={motor} kjor={kjor} tf={() => tf.current} status={status} />}
        <aside className="va-side" style={modus === "kontroll" || modus === "render" || (!paletter.navigator && !paletter.egenskaper) ? { display: "none" } : undefined}>
          <section className="va-nav-seksjon" style={paletter.navigator ? undefined : { display: "none" }}>
            <Navigator status={status} tegninger={tegningsListe} apne={apneFane} aktiv={aktivFane}
              kartNavn={oppsett === "band" ? "Prosjektleser" : undefined} visninger={visninger} brukVisning={(v) => void brukVisningRef.current(v)} lagreVisning={() => lagreVisningRef.current()}
              publiser={(art) => { settModus("tegning"); setTimeout(() => window.dispatchEvent(new CustomEvent("va-publiser", { detail: art })), 400); }}
              nyttArk={async () => { const r = await kjor("nyttArbeidsark", {}); if (r?.id) apneFane({ id: "plan:" + r.id, navn: r.navn, modus: "plan", etasje: r.id }); }}
              arkMeny={(id, navn, x, y) => settKontekstArk({ id, navn, x, y })} antallHint={veilHint.filter((h) => !skjulteHint.has(h.id) && h.alvor !== "info").length}
              veileder={<><button className="va-kval-knapp" onClick={() => settKvalDlg(true)}>{t("IFC-kvalitet …")}</button><Veileder hint={veilHint} skjult={skjulteHint} settSkjult={settSkjulteHint} vis={(ids) => { tf.current?.settValgt(ids); settModus("plan"); }} gjor={async (h) => {
                if (h.handling === "dialog:prosjektinfo") { settProsjektDialog(true); return; }
                if (h.handling === "dialog:signering") { settSignDlg(true); return; }
                if (h.handling === "verktoy:nord") { settModus("plan"); settVerktoy("nord" as any); return; }
                if (h.handling === "dialog:bygningsmaterialer") { settBmatDialog(true); return; }
                if (h.handling === "dialog:bruksenheter") { settBeDialog(true); return; }
                if (h.handling === "trekkInnDekkeAlle") { for (const id of h.ids || []) await kjor("trekkInnDekke", { id }); return; }
                if (h.handling === "nummerer") { await kjor("nummerer", { art: "dor", bareUten: true }); await kjor("nummerer", { art: "vindu", bareUten: true }); return; }
                if (!h.handling) return;
                const r = await kjor(h.handling, h.args || {});
                if (!r) return;
                if (h.handling === "romAutomatisk" && !r.laget) { settMelding(t("Fant ingen lukkede områder i etasjen. Veggene må møtes i hjørnene for at et rom kan lages.")); return; }
                // sjekk om hintet fortsatt gjelder, så knappen aldri ser ut som den ikke gjorde noe
                const ny = await motor("veileder").catch(() => null);
                if (ny?.hint) { settVeilHint(ny.hint); if (ny.hint.some((x: Hint) => x.id === h.id)) { settMelding(t("Utført, men «{0}» gjelder fortsatt for noen deler. Trykk Vis for å se hvilke.", t(h.knapp || ""))); return; } }
                settMelding(t("Utført: {0}", t(h.knapp || "")));
              }} /></>} />
            {nyEtasje ? (
              <div className="va-skjema">
                <input autoFocus value={nyEtasje.navn} placeholder={t("Navn")} onChange={(e) => settNyEtasje({ ...nyEtasje, navn: e.target.value })} />
                <Mm verdi={nyEtasje.kote} plassholder={t("Kote")} sett={(v) => settNyEtasje({ ...nyEtasje, kote: String(v) })} />
                <div className="va-rad">
                  <button className="hoved" onClick={async () => { await kjor("nyEtasje", { navn: nyEtasje.navn || t("Ny etasje"), kote: (parseFloat(nyEtasje.kote) || 0) / 1000 }); settNyEtasje(null); }}>{t("Legg til")}</button>
                  <button onClick={() => settNyEtasje(null)}>{t("Avbryt")}</button>
                </div>
              </div>
            ) : (
              <button className="va-lenke" onClick={() => {
                const s2 = status?.etasjer || []; const top = s2[s2.length - 1];
                settNyEtasje({ navn: `Plan ${s2.length + 1}`, kote: mm(top ? top.kote + top.hoyde : 0) });
              }}>+ {t("Ny etasje")}</button>
            )}
            {!nyEtasje && (
              <button className="va-lenke" onClick={() => settEtasjeDialog2(true)}>{t("Etasjeinnstillinger …")}</button>
            )}
          </section>
          <section className="va-egenskaper" style={paletter.egenskaper ? undefined : { display: "none" }}>
            <h3>{t("Egenskaper")}</h3>
            {!valgt.length && <p className="va-tom">{t("Ingenting valgt")}</p>}
            {valgt.length > 1 && <p className="va-tom">{t("{0} valgt", valgt.length)}</p>}
            {valgt.length === 1 && !tf.current?.erAnno(valgt[0]) && <button className="va-lenke" onClick={async () => { const r = await motor("sammeType", { id: valgt[0] }); tf.current?.settValgt(r.ids); }}>{t("Velg alle av samme type")}</button>}
            {valgt.length === 1 && tf.current?.erAnno(valgt[0]) && <Anno2DPanel a={tf.current.annoAv(valgt[0])!} etasje={etasjeId} kjor={kjor} />}
            {egenskaper && !(valgt.length === 1 && tf.current?.erAnno(valgt[0])) && <><button className="va-lenke va-innstknapp" onClick={() => settElInnst(true)}>{t("Alle innstillinger …")} <kbd>Ctrl+T</kbd></button><Egenskapsvisning e={egenskaper} kjor={kjor} /></>}
            {valgt.length > 0 && !!elektro?.kurser?.length && (elektro.punkter.concat(elektro.kabler).some((p: any) => valgt.includes(p.id) && p.symbol !== "tavle")) && (
              <label className="va-tf"><span>{t("Kurs")}</span>
                <select value={(elektro.punkter.concat(elektro.kabler).find((p: any) => valgt.includes(p.id)) || {}).kurs || ""}
                  onChange={async (e) => { const r = await kjor("tilKurs", { ids: valgt, kurs: e.target.value || null }); if (r?.elektro) settElektro(r.elektro); }}>
                  <option value="">{t("Ingen")}</option>{elektro.kurser.map((k: any) => <option key={k.id} value={k.id}>{k.navn}</option>)}</select></label>)}
            {valgt.length > 0 && <button className="va-fare" onClick={() => kommando("slett")}>{t("Slett")}</button>}
          </section>
        </aside>
      </div>

      <div className="va-redigerlinje" aria-label={t("Rediger")}>
        <span className="va-redigerlinje-tittel">{t("Rediger")}</span>
        {VERKTOY.filter((v) => kategoriAv(v) === "red").map((v) => (
          <button key={v.id} className={verktoy === v.id ? "på" : ""} disabled={["tegning", "lister", "render"].includes(modus)} onClick={() => { if (modus !== "plan" && modus !== "3d") settModus("plan"); settVerktoy(v.id); }} title={`${t(v.navn)}${v.tast ? ` (${v.tast})` : ""}`}>
            <Ikon d={v.ikon} /><span>{t(v.navn)}</span>
          </button>))}
      </div>
      <footer className="va-bunn">
        <span className="va-hint" title={typeof hint === "string" ? hint : undefined}>{hint}</span>
        {buffer && <span className="va-buffer">{buffer} mm</span>}
        <div className="va-fyll" />
        <label className="va-hv" title={t("Lagkombinasjon")}>{t("Lag")}<select value={lagKomb} onChange={(e) => settLagKomb(e.target.value)}>
          <option value="alle">{t("Alle")}</option><option value="arkitekt">{t("Arkitekt")}</option><option value="konstruksjon">{t("Konstruksjon")}</option>
          <option value="elektro">{t("Elektro")}</option><option value="vvs">{t("VVS")}</option><option value="utenInventar">{t("Uten inventar")}</option></select>
          <button className="va-ikonknapp" title={t("Laginnstillinger …")} onClick={() => settLagDialog(true)}>☰</button></label>
        <label className="va-hv" title={t("Planen kuttes i denne høyden over gulvet")}>{t("Kutthøyde")}<Lengde steg={50} verdi={kuttHoyde} sett={(v) => settKuttHoyde(Math.max(0.1, v || 1.2))} /></label>
        <label className="va-hake" title={t("Konturene av en annen etasje i planen, med festepunkter")}>{t("Spøkelse")}<select value={spok} onChange={(e) => settSpok(e.target.value as any)}><option value="av">{t("Av")}</option><option value="under">{t("Etasjen under")}</option><option value="over">{t("Etasjen over")}</option></select></label>
        <label className="va-hake va-hv" title={t("Vis planen med symboler som på tegningen (dørslag, trapper, merker). Av: vis 3D-formene ovenfra.")}><input type="checkbox" checked={plan2d} onChange={(e) => settPlan2d(e.target.checked)} />{t("Plansymboler")}</label>
        <label className="va-hake va-hv"><input type="checkbox" checked={sporing} onChange={(e) => settSporing(e.target.checked)} />{t("Sporing")}</label>
        <label className="va-hake va-hv"><input type="checkbox" checked={rutenett} onChange={(e) => settRutenett(e.target.checked)} />{t("Rutenett")}</label>
        <span className="va-koord" title={t("Markørens posisjon")}><i>X</i><b>{visLengde(koord[0])}</b><i>Y</i><b>{visLengde(koord[1])}</b><i>{(status as any)?.enheter === "imperial" ? "" : "mm"}</i></span>
        {geo?.satt && (() => { const a = geo.rotasjon * Math.PI / 180, x = koord[0], y = koord[1]; const o = geo.ost + x * Math.cos(a) - y * Math.sin(a), n = geo.nord + x * Math.sin(a) + y * Math.cos(a);
          const f = (v: number) => v.toLocaleString("nb-NO", { minimumFractionDigits: 3, maximumFractionDigits: 3 });
          return <span className="va-koord" title={t("Markørens posisjon i kartet ({0})", geo.systemer?.[geo.epsg] || geo.epsg)}><i>N</i><b>{f(n)}</b><i>Ø</i><b>{f(o)}</b></span>; })()}
        <span className="va-fast-tall">{t("{0} elementer", status?.antallDeler ?? status?.antall ?? 0)}</span>
        <button className="va-konto-status" onClick={() => settKontoDlg(true)} title={t("Konto")}>{konto?.konto ? `${konto.konto.navn}${konto.konto.bedrift ? " · " + konto.konto.bedrift : ""}` : t("Uten konto")}</button>
        <span>{status?.skjema}</span>
        <span className="va-utvikling">{t("Versjon 1 – under testing")}</span>
      </footer>

      {innstillinger && (
        <div className="va-dialog-bak" onClick={() => settInnstillinger(false)}>
          <div className="va-dialog va-innst-dialog" onClick={(e) => e.stopPropagation()}>
            <h3>{t("Innstillinger")} – {t(vInfo(verktoy).navn)}</h3>
            <div className="va-innst-kropp">
              <div className="va-innst-forhand">
                {verktoy === "vegg" && <VeggForhand lag={(veggTypeInfo?.lag || []) as any} ref_={param.veggRef} hoyde={param.hoyde > 0 ? param.hoyde : (etasje?.hoyde || 3)} />}
                {verktoy === "dekke" && (() => { const ti = (status?.typer || []).find((x) => x.id === param.dekkeType) as TypeInfo | undefined; return ti?.lag ? <><LagSnitt lag={ti.lag} bredde={60} hoyde={200} vertikal /><ul className="va-laglinjer">{ti.lag.map((l, i) => <li key={i}>{mm(l.tykkelse)} {l.materiale}</li>)}</ul></> : null; })()}
                {verktoy === "dor" && <AapningForhand b={param.dorB} h={param.dorH} brystning={0} dor slag={param.slag} />}
                {verktoy === "vindu" && <AapningForhand b={param.vinduB} h={param.vinduH} brystning={param.brystning} dor={false} slag="" />}
              </div>
              <div className="va-innst-felt">
                <h4>{t("Geometri og plassering")}</h4>
                {verktoy === "vegg" && <>
                  <label>{t("Struktur")}<Typevelger typer={typerAv("IfcWallType") as TypeInfo[]} verdi={param.veggType} sett={(id, ti) => velgType("IfcWallType", id, ti)} /></label>
                  <label>{t("Høyde")}<input type="number" step="10" value={param.hoyde > 0 ? mm(param.hoyde) : ""} placeholder={mm(etasje?.hoyde)} onChange={(e) => settParam({ ...param, hoyde: (parseFloat(e.target.value) || 0) / 1000 })} /></label>
                  <label>{t("Referanselinje")}<Valg verdi={param.veggRef} sett={(v) => settParam({ ...param, veggRef: v })} valg={[["ute", t("Ytterkant"), "M4 8h16 M4 14h16 M4 8v6 M20 8v6"], ["senter", t("Senter"), "M4 8h16v8H4z M4 12h16"], ["inne", t("Innerkant"), "M4 8h16v8H4z M4 16h16"]]} /></label>
                  <label>{t("Geometrimetode")}<Valg verdi={param.tegnemaate} sett={(v) => settParam({ ...param, tegnemaate: v })} valg={[["enkel", t("Enkel vegg"), "M4 12h16"], ["kjede", t("Kjede av vegger"), "M3 18l6-10h6l6 10"], ["rektangel", t("Rektangel"), "M4 6h16v12H4z"]]} /></label>
                </>}
                {verktoy === "dekke" && <label>{t("Struktur")}<Typevelger typer={typerAv("IfcSlabType") as TypeInfo[]} verdi={param.dekkeType} sett={(id, ti) => velgType("IfcSlabType", id, ti)} /></label>}
                {verktoy === "dor" && <>
                  <label>{t("Type")}<Typevelger typer={typerAv("IfcDoorType") as TypeInfo[]} verdi={param.dorType} sett={(id, ti) => velgType("IfcDoorType", id, ti)} /></label>
                  <label>{t("Bredde")}<input type="number" step="10" value={mm(param.dorB)} onChange={(e) => settParam({ ...param, dorB: (parseFloat(e.target.value) || 0) / 1000 })} /></label>
                  <label>{t("Høyde")}<input type="number" step="10" value={mm(param.dorH)} onChange={(e) => settParam({ ...param, dorH: (parseFloat(e.target.value) || 0) / 1000 })} /></label>
                  <label>{t("Slagretning")}<select value={param.slag} onChange={(e) => settParam({ ...param, slag: e.target.value })}><option value="SINGLE_SWING_LEFT">{t("Venstre")}</option><option value="SINGLE_SWING_RIGHT">{t("Høyre")}</option><option value="DOUBLE_DOOR_SINGLE_SWING">{t("Dobbel")}</option></select></label>
                </>}
                {verktoy === "vindu" && <>
                  <label>{t("Type")}<Typevelger typer={typerAv("IfcWindowType") as TypeInfo[]} verdi={param.vinduType} sett={(id, ti) => velgType("IfcWindowType", id, ti)} /></label>
                  <label>{t("Bredde")}<input type="number" step="10" value={mm(param.vinduB)} onChange={(e) => settParam({ ...param, vinduB: (parseFloat(e.target.value) || 0) / 1000 })} /></label>
                  <label>{t("Høyde")}<input type="number" step="10" value={mm(param.vinduH)} onChange={(e) => settParam({ ...param, vinduH: (parseFloat(e.target.value) || 0) / 1000 })} /></label>
                  <label>{t("Brystning")}<input type="number" step="10" value={mm(param.brystning)} onChange={(e) => settParam({ ...param, brystning: (parseFloat(e.target.value) || 0) / 1000 })} /></label>
                </>}
                <h4>{t("Klassifisering")}</h4>
                <p className="va-tom">{(() => { const id = verktoy === "vegg" ? param.veggType : verktoy === "dekke" ? param.dekkeType : verktoy === "dor" ? param.dorType : param.vinduType; const ti = (status?.typer || []).find((x) => x.id === id) as TypeInfo | undefined; return ti ? `${t("Gruppe")}: ${t(ti.gruppe || "–")}. ${t("NS 3451 foreslås ut fra delen og kan skrives inn i IFC-fila fra Lister.")}` : t("Uten type"); })()}</p>
              </div>
            </div>
            <div className="va-rad va-slutt">
              <button onClick={() => settSporsmal({ tittel: t("Navn på favoritten"), verdi: "", ok: (n) => { if (n.trim()) lagreFavoritt(n.trim()); } })}>★ {t("Lagre som favoritt")}</button>
              <button className="hoved" onClick={() => settInnstillinger(false)}>{t("OK")}</button>
            </div>
          </div>
        </div>
      )}

      {nyType && (
        <div className="va-dialog-bak" onClick={() => settNyType(null)}>
          <div className="va-dialog" onClick={(e) => e.stopPropagation()}>
            <h3>{t("Ny type")} – {nyType.klasse === "IfcWallType" ? t("Vegg") : t("Dekke")}</h3>
            <label>{t("Navn")}<input autoFocus value={nyType.navn} onChange={(e) => settNyType({ ...nyType, navn: e.target.value })} /></label>
            <h4>{t("Lag")}</h4>
            {nyType.lag.map((l, i) => (
              <div className="va-rad" key={i}>
                <input value={l.materiale} placeholder={t("Materiale")} onChange={(e) => { const lag = [...nyType.lag]; lag[i] = { ...l, materiale: e.target.value }; settNyType({ ...nyType, lag }); }} />
                <Mm steg={1} verdi={l.tykkelse} plassholder={t("Tykkelse")} sett={(v) => { const lag = [...nyType.lag]; lag[i] = { ...l, tykkelse: String(v) }; settNyType({ ...nyType, lag }); }} />
                <button onClick={() => settNyType({ ...nyType, lag: nyType.lag.filter((_, j) => j !== i) })}>×</button>
              </div>
            ))}
            <button className="va-lenke" onClick={() => settNyType({ ...nyType, lag: [...nyType.lag, { materiale: "", tykkelse: "" }] })}>+ {t("Legg til lag")}</button>
            <div className="va-rad va-slutt">
              <button onClick={() => settNyType(null)}>{t("Avbryt")}</button>
              <button className="hoved" disabled={!nyType.navn || !nyType.lag.some((l) => parseFloat(l.tykkelse) > 0)} onClick={async () => {
                const lag = nyType.lag.filter((l) => parseFloat(l.tykkelse) > 0).map((l) => ({ materiale: l.materiale || "Materiale", tykkelse: parseFloat(l.tykkelse) / 1000 }));
                const r = await kjor("lagType", { klasse: nyType.klasse, navn: nyType.navn, lag });
                if (r?.id) settParam((p) => (nyType.klasse === "IfcWallType" ? { ...p, veggType: r.id } : { ...p, dekkeType: r.id }));
                settNyType(null);
              }}>{t("Opprett")}</button>
            </div>
          </div>
        </div>
      )}

      {elInnst && egenskaper && <Elementinnstillinger e={egenskaper} kjor={kjor} lukk={() => settElInnst(false)} typebeh={settTypebeh} />}
      {skyggeDlg && <Skyggedialog motor={async (c, a) => window.vidde.motor(c, a)} kjor={kjor} lukk={() => settSkyggeDlg(false)} />}
      {altDlg && <Designalternativdialog kjor={kjor} valgt={valgt} lukk={() => settAltDlg(false)} />}
      {attrDlg && <Attributtdialog sti={attrDlg} kjor={kjor} lukk={() => settAttrDlg(null)} />}
      {ftDlg && <Fylltypedialog kjor={kjor} lukk={() => settFtDlg(false)} />}
      {ltDlg && <Linjetypedialog kjor={kjor} lukk={() => settLtDlg(false)} />}
      {tstDlg && <Tekststildialog motor={async (c, a) => window.vidde.motor(c, a)} kjor={kjor} lukk={() => settTstDlg(false)} />}
      {egbeh && <Egenskapsbehandler motor={async (c, a) => window.vidde.motor(c, a)} kjor={kjor} lukk={() => settEgbeh(false)} />}
      {profbeh && <Profilbehandler motor={async (c, a) => window.vidde.motor(c, a)} kjor={kjor} lukk={() => { settProfbeh(false); hentKompProf(); }} ferdig={hentKompProf} />}
      {elementDlg && <Elementdialog typer={(status?.typer || []) as TypeInfo[]} vt={vtyper} kjor={kjor} lukk={() => settElementDlg(false)}
        rediger={(k, id) => { settTypebehStart(id || null); settTypebeh(k); }} bruk={brukElement} />}
      {typebeh && <Typebehandler klasse={typebeh} settKlasse={settTypebeh} typer={(status?.typer || []) as TypeInfo[]} motor={motor} kjor={kjor} lukk={() => { settTypebeh(null); settTypebehStart(null); }} startId={typebehStart} />}
      {multi && (() => {
        const kjorMulti = async () => { const m = multi; settMulti(null); const r = await kjor("multipliser", { ids: m.ids, art: m.art, antall: parseInt(m.antall) || 0, dx: (parseFloat(m.dx) || 0) / 1000, dy: (parseFloat(m.dy) || 0) / 1000, vinkel: parseFloat(m.vinkel) || 0, senter: [(parseFloat(m.cx) || 0) / 1000, (parseFloat(m.cy) || 0) / 1000], fordel: m.fordel }); if (r?.nye) settMelding(t("{0} kopier laget", r.nye.length)); };
        const n = parseInt(multi.antall) || 0;
        return <div className="va-dialog-bak" onClick={() => settMulti(null)}>
          <div className="va-dialog" style={{ width: 400 }} onClick={(e) => e.stopPropagation()} onKeyDown={(e) => { if (e.key === "Enter") kjorMulti(); }}>
            <h3>{t("Multipliser")}</h3>
            <p className="va-tom">{t("Lager flere kopier på én gang. Dører og vinduer i vegger følger med.")}</p>
            <label>{t("Måte")}<select value={multi.art} onChange={(e) => settMulti({ ...multi, art: e.target.value as any })}><option value="rekke">{t("I rekke")}</option><option value="polar">{t("Rundt et punkt")}</option></select></label>
            <label>{t("Antall nye kopier")}<input autoFocus type="number" min={1} max={500} value={multi.antall} onChange={(e) => settMulti({ ...multi, antall: e.target.value })} /></label>
            <label className="va-hake"><input type="checkbox" checked={multi.fordel} onChange={(e) => settMulti({ ...multi, fordel: e.target.checked })} />{multi.art === "rekke" ? t("Fordel kopiene over avstanden (avstanden er til siste kopi)") : t("Fordel kopiene over vinkelen (360° = hel sirkel)")}</label>
            {multi.art === "rekke" ? <>
              <label>{t("Avstand X (mm)")}<input type="number" step="10" value={multi.dx} onChange={(e) => settMulti({ ...multi, dx: e.target.value })} /></label>
              <label>{t("Avstand Y (mm)")}<input type="number" step="10" value={multi.dy} onChange={(e) => settMulti({ ...multi, dy: e.target.value })} /></label>
            </> : <>
              <label>{t("Vinkel (°)")}<input type="number" step="1" value={multi.vinkel} onChange={(e) => settMulti({ ...multi, vinkel: e.target.value })} /></label>
              <label>{t("Senter X (mm)")}<input type="number" step="10" value={multi.cx} onChange={(e) => settMulti({ ...multi, cx: e.target.value })} /></label>
              <label>{t("Senter Y (mm)")}<input type="number" step="10" value={multi.cy} onChange={(e) => settMulti({ ...multi, cy: e.target.value })} /></label>
            </>}
            <p className="va-dempet"><small>{n > 0 && multi.art === "rekke" ? t("Siste kopi havner {0} mm unna.", Math.round(Math.hypot(parseFloat(multi.dx) || 0, parseFloat(multi.dy) || 0) * (multi.fordel ? 1 : n))) : ""}</small></p>
            <div className="va-dialog-knapper"><button onClick={() => settMulti(null)}>{t("Avbryt")}</button><button className="hoved" onClick={kjorMulti}>{t("Multipliser")}</button></div>
          </div>
        </div>;
      })()}
      {forskyv && (
        <div className="va-dialog-bak" onClick={() => settForskyv(null)}>
          <div className="va-dialog" style={{ width: 340 }} onClick={(e) => e.stopPropagation()}>
            <h3>{t("Forskyv parallelt")}</h3>
            <label>{t("Avstand (mm, minus = motsatt side)")}<input autoFocus type="number" step="10" value={forskyv.avstand} onChange={(e) => settForskyv({ ...forskyv, avstand: e.target.value })}
              onKeyDown={async (e) => { if (e.key === "Enter") { const f = forskyv; settForskyv(null); await kjor("forskyv", { ids: f.ids, avstand: (parseFloat(f.avstand) || 0) / 1000, kopi: f.kopi }); } }} /></label>
            <label className="va-hake"><input type="checkbox" checked={forskyv.kopi} onChange={(e) => settForskyv({ ...forskyv, kopi: e.target.checked })} />{t("Lag kopi")}</label>
            <div className="va-dialog-knapper"><button onClick={() => settForskyv(null)}>{t("Avbryt")}</button>
              <button className="hoved" onClick={async () => { const f = forskyv; settForskyv(null); await kjor("forskyv", { ids: f.ids, avstand: (parseFloat(f.avstand) || 0) / 1000, kopi: f.kopi }); }}>{t("Forskyv")}</button></div>
          </div>
        </div>
      )}
      {nokkelDialog && <Nokkeldialog liste={nokler} lukk={() => settNokkelDialog(false)} lagre={async (l) => { const r = await kjor("settNokkelnotater", { liste: l }); if (r) { settNokler(r.nokkelnotater); settNokkelDialog(false); } }} />}
      {bjh && (
        <div className="va-dialog-bak" onClick={() => settBjh(null)}>
          <div className="va-dialog" style={{ width: 380 }} onClick={(e) => e.stopPropagation()}>
            <h3>{t("Hull i bjelke")}</h3>
            <p className="va-tom">{t("Gjennomføring for rør eller kanal, på tvers gjennom bjelken. Kontroller kapasiteten med den som prosjekterer konstruksjonen.")}</p>
            <label>{t("Form")}<select value={bjh.form} onChange={(e) => settBjh({ ...bjh, form: e.target.value })}><option value="rund">{t("Rund")}</option><option value="firkant">{t("Firkantet")}</option></select></label>
            {bjh.form === "rund" ? <label>{t("Diameter")}<Mm steg={5} verdi={bjh.d} sett={(v) => settBjh({ ...bjh, d: String(v) })} /></label> : <>
              <label>{t("Bredde")}<Mm steg={5} verdi={bjh.b} sett={(v) => settBjh({ ...bjh, b: String(v) })} /></label>
              <label>{t("Høyde")}<Mm steg={5} verdi={bjh.h} sett={(v) => settBjh({ ...bjh, h: String(v) })} /></label></>}
            <label>{t("Avstand fra bjelkens start til senter")}<Mm steg={10} verdi={bjh.avst} sett={(v) => settBjh({ ...bjh, avst: String(v) })} /></label>
            <label>{t("Senter over underkant (tom = midt i)")}<Mm steg={5} plassholder="—" verdi={bjh.senter} sett={(v) => settBjh({ ...bjh, senter: String(v) })} /></label>
            <div className="va-dialog-knapper"><button onClick={() => settBjh(null)}>{t("Avbryt")}</button>
              <button className="hoved" onClick={async () => { const d = bjh; settBjh(null); const n = (x: string) => (parseFloat(x) || 0) / 1000;
                await kjor("bjelkehull", { id: d.id, form: d.form, diameter: n(d.d), bredde: n(d.b), hoyde: n(d.h), avstand: n(d.avst), senter: d.senter === "" ? null : n(d.senter) }); }}>{t("Lag hull")}</button></div>
          </div>
        </div>
      )}
      {hjv && (
        <div className="va-dialog-bak" onClick={() => settHjv(null)}>
          <div className="va-dialog" style={{ width: 380 }} onClick={(e) => e.stopPropagation()}>
            <h3>{t("Hjørnevindu")}</h3>
            <p className="va-tom">{t("To glassfelt som møtes i hjørnet uten post. Veggene åpnes helt ut i hjørnet. Bredden måles fra der glassene møtes.")}</p>
            {([["b1", "Bredde langs første vegg"], ["b2", "Bredde langs andre vegg"], ["h", "Høyde"], ["br", "Brystning"]] as const).map(([k, n]) => (
              <label key={k}>{t(n)}<Mm verdi={(hjv as any)[k]} sett={(v) => settHjv({ ...hjv, [k]: String(v) })} /></label>))}
            <label>{t("Plassering i veggen")}<select value={hjv.plass} onChange={(e) => settHjv({ ...hjv, plass: e.target.value })}>
              <option value="utvendig">{t("Mot utside (i vindsperreplanet)")}</option><option value="senter">{t("Senter")}</option><option value="innvendig">{t("Mot innside")}</option></select></label>
            <div className="va-dialog-knapper"><button onClick={() => settHjv(null)}>{t("Avbryt")}</button>
              <button className="hoved" onClick={async () => { const d = hjv; settHjv(null); const n = (x: string) => (parseFloat(x) || 0) / 1000;
                await kjor("hjornevindu", { id1: d.ids[0], id2: d.ids[1], bredde1: n(d.b1), bredde2: n(d.b2), hoyde: n(d.h), brystning: n(d.br), plassering: d.plass }); }}>{t("Sett inn")}</button></div>
          </div>
        </div>
      )}
      {importDialog && <Importer motor={motor} start={importDialog.sti} lukk={() => settImportDialog(null)} plasser={(v) => { forslagImport.current = v; settModus("plan"); settVerktoy("objekt"); hentMittBibl(); settMelding(t("Klikk i planen der objektet skal stå.")); }} />}
      {modulDialog && <Moduler motor={motor} kjor={kjor} valgt={valgt} etasjer={(status?.etasjer || []).map((e) => ({ id: e.id, navn: e.navn }))} lukk={() => settModulDialog(false)} melding={settMelding} />}
      {etasjeDialog && <KopierEtasjer kjor={kjor} valgt={valgt} etasjer={(status?.etasjer || []).map((e) => ({ id: e.id, navn: e.navn }))} aktiv={etasjeId} lukk={() => settEtasjeDialog(false)} />}
      {prosjektDialog && <Prosjektinfo motor={motor} kjor={kjor} lukk={() => settProsjektDialog(false)} />}
      {sporsmal && <Inndata s={sporsmal} lukk={() => settSporsmal(null)} />}
      {finnDialog && <FinnOgVelg motor={motor} etasje={etasjeId} lukk={() => settFinnDialog(false)} velg={(ids, leggTil) => tf.current?.settValgt(leggTil ? [...new Set([...valgt, ...ids])] : ids)} />}
      {grafDialog && <Grafikk motor={motor} kjor={kjor} lukk={() => settGrafDialog(false)} />}
      {beDialog && <Bruksenheter motor={motor} kjor={kjor} valgt={valgt} klasseAv={(id) => tf.current?.klasseAv(id) || ""} lukk={() => settBeDialog(false)} />}
      {lagDialog && <Laginnstillinger motor={motor} kjor={kjor} valgt={valgt} lukk={() => settLagDialog(false)} endret={brukLag} />}
      {bmatDialog && <Bygningsmaterialer motor={motor} kjor={kjor} lukk={() => settBmatDialog(false)} />}
      {soknadDialog && <Byggesoknad motor={motor} lukk={() => settSoknadDialog(false)} />}
      {eksportDialog && <Eksportdialog lukk={() => settEksportDialog(false)} motor={motor} navn={(status?.navn || "Prosjekt").replace(/[\\/:*?"<>|]/g, "")}
        bilde3d={(b, h) => tf.current!.bilde3d(b, h)} eksporter3d={(f) => tf.current!.eksporter3d(f)}
        tilTegninger={() => settModus("tegning")} tilLister={() => settModus("lister")} tilRender={() => settModus("render")}
        melding={(m, feil) => (feil ? settFeil(m) : settMelding(m))} />}
      {etasjeDialog2 && status && <Etasjedialog etasjer={status.etasjer as any} kjor={kjor} lukk={() => settEtasjeDialog2(false)} ferdig={() => { void lastHele(); }} />}
      {nyttDialog && <NyttProsjekt lukk={() => settNyttDialog(false)} lag={async (o) => { if (statusRef.current?.endret && !window.confirm(t("Prosjektet har endringer som ikke er lagret. Starte nytt likevel?"))) return; await nyModell(o); }} />}
      {kappDialog && <Kapplistedialog motor={motor} lukk={() => settKappDialog(false)} melding={settMelding} />}
      {oversDialog && <Oversendelsesdialog motor={motor} kjor={kjor} lukk={() => settOversDialog(false)} melding={settMelding} />}
      {!oppsettValgt && <div className="va-dialog-bak"><div className="va-dialog" style={{ width: 720 }}>
        <h3>{t("Velg arbeidsoppsett")}</h3>
        <p className="va-tom">{t("Velg oppsettet du kjenner deg best igjen i. Du kan bytte når som helst under Vindu → Arbeidsoppsett.")}</p>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
          {([["verktoykasse", "Verktøykasse og infoboks", "Verktøykassen til venstre, infoboks med verktøyets innstillinger øverst og navigator med egenskaper til høyre. Hurtigtaster med Ctrl (Ctrl+D dra, Ctrl+E roter …)."],
            ["band", "Bånd og egenskapspanel", "Faner med store knapper øverst (Arkitektur, Konstruksjon, Systemer …), egenskaper og prosjektkart til venstre, og en Endre-fane når du velger noe. Hurtigtaster med to bokstaver (WA vegg, DR dør, MV flytt …)."]] as const).map(([k, n, b]) =>
            <button key={k} className="va-oppsettkort" onClick={() => settOppsett(k)}><b>{t(n)}</b><span>{t(b)}</span></button>)}
        </div></div></div>}
      {statikkDlg && <Statikk motor={motor} kjor={kjor} valgt={valgt} vis={(ids) => tf.current?.settValgt(ids)} farg={(f) => tf.current?.settFarger(f, !!f)} lukk={() => settStatikkDlg(false)} />}
      {signDlg && <Signering motor={motor} kjor={kjor} konto={konto} lukk={() => settSignDlg(false)} />}
      {kontoDlg && konto && <KontoDialog status={konto} endret={(s) => { settKonto(s); if (s.status !== "gyldig") settKontoDlg(false); }} lukk={() => settKontoDlg(false)} />}
      {konto && ["ingen", "utlopt", "betaling"].includes(konto.status) && <KontoStart status={konto} ferdig={settKonto} />}
      {hkDlg && <HoydekurveDialog motor={motor} kjor={kjor} lukk={() => settHkDlg(false)} />}
      {geoDlg && <GeoDialog lukk={() => settGeoDlg(false)} kjor={kjor} endret={settGeo} />}
      {faseDlg && <FaseDialog lukk={() => settFaseDlg(false)} kjor={kjor} endret={settFaseInfo} />}
      {malDlg && <VisningsmalDialog lukk={() => settMalDlg(false)} endret={(v) => settVisninger(v)} />}
      {larkDlg && <Larkdialog fane={larkDlg} lukk={() => settLarkDlg(null)} />}
      {kvalDlg && <IfcKvalitet motor={motor} oversett={sjekkTekst} lukk={() => settKvalDlg(false)} vis={(ids) => { tf.current?.settValgt(ids); settModus("plan"); }} gjor={async (p) => {
          const f = p.fiks || "";
          if (f === "dialog:prosjektinfo") { settProsjektDialog(true); return false; }
          if (f === "dialog:georef") { settGeoDlg(true); return false; }
          if (f === "dialog:etasjer") { settEtasjeDialog2(true); return false; }
          if (f === "verktoy:nord") { settKvalDlg(false); settModus("plan"); settVerktoy("nord" as any); return false; }
          if (f === "verktoy:rom") { settKvalDlg(false); settModus("plan"); settVerktoy("rom" as any); return false; }
          if (f.startsWith("liste:")) { settKvalDlg(false); settModus("lister"); return false; }
          if (f.startsWith("bruk:")) { const r = await kjor("brukIfcKvalitetForslag", { art: f.slice(5), ids: p.ids }); if (r) await lastHele(); return !!r; }
          if (f.startsWith("ifc:")) { const r = await kjor("ifcFiks", { valg: [f.slice(4)] }); if (r) { brukStatus(r.status); await lastHele(); } return !!r; }
          if (f === "kjor:skrivMengder") { const r = await kjor("skrivMengder", { ns: true }); return !!r; }
          if (f.startsWith("kjor:")) { const r = await kjor(f.slice(5), {}); return !!r; }
          return false; }} />}
        {sjekkDlg && <div className="va-dialog-bak"><div className="va-dialog" style={{ width: 640, maxHeight: "86vh", overflow: "auto" }}>
        <h3>{t("IFC-sjekk og reparasjon")}</h3>
        {sjekkDlg.rettet && <p>{t("Rettet: {0}.", Object.entries(sjekkDlg.rettet).map(([k, v]) => `${t(SJEKKNAVN[k] || k)} ${typeof v === "number" ? v : "–"}`).join(", "))}</p>}
        <h4>{t("Kan fikses automatisk")}</h4>
        {!sjekkDlg.auto.length ? <p className="va-tom">{t("Ingenting å fikse automatisk.")}</p> :
          <table className="va-tabell"><tbody>{sjekkDlg.auto.map((x: any) => <tr key={x.id}>
            <td style={{ width: 24 }}><input type="checkbox" checked={sjekkDlg.valg.includes(x.id)} onChange={(e) => settSjekkDlg({ ...sjekkDlg, valg: e.target.checked ? [...sjekkDlg.valg, x.id] : sjekkDlg.valg.filter((v) => v !== x.id) })} /></td>
            <td style={{ whiteSpace: "normal" }}><b>{sjekkTekst(x.tekst)}</b><br /><small>{t(x.forslag)}</small></td>
            <td>{!!x.ids?.length && <button onClick={() => { tf.current?.settValgt(x.ids); settModus("plan"); }}>{t("Vis")}</button>}</td></tr>)}</tbody></table>}
        <h4>{t("Må fikses manuelt")}</h4>
        {!sjekkDlg.manuelt.length ? <p className="va-tom">{t("Ingenting som må fikses manuelt.")}</p> :
          <table className="va-tabell"><tbody>{sjekkDlg.manuelt.map((x: any) => <tr key={x.id}>
            <td style={{ whiteSpace: "normal" }}><b>{sjekkTekst(x.tekst)}</b><br /><small>{t(x.forslag)}</small>
              {!!x.eksempler?.length && <small style={{ display: "block", color: "var(--subtle)" }}>{x.eksempler.slice(0, 3).join(" · ")}</small>}</td>
            <td>{!!x.ids?.length && <button onClick={() => { tf.current?.settValgt(x.ids); settModus("plan"); }}>{t("Vis")}</button>}</td></tr>)}</tbody></table>}
        <div className="va-dialog-knapper"><button onClick={() => settSjekkDlg(null)}>{t("Lukk")}</button>
          {!!sjekkDlg.auto.length && <button className="hoved" disabled={!sjekkDlg.valg.length || sjekkDlg.opptatt} onClick={async () => {
            settSjekkDlg({ ...sjekkDlg, opptatt: true });
            const r = await kjor("ifcFiks", { valg: sjekkDlg.valg });
            if (r) { brukStatus(r.status); await lastHele(); const ny = await motor("ifcSjekk", {}); settSjekkDlg({ ...ny, valg: ny.auto.map((x: any) => x.id), rettet: r.rettet }); } else settSjekkDlg({ ...sjekkDlg, opptatt: false });
          }}>{sjekkDlg.opptatt ? t("Fikser …") : t("Fiks valgte ({0})", sjekkDlg.valg.length)}</button>}</div>
      </div></div>}
      {konvDlg && <div className="va-dialog-bak"><div className="va-dialog" style={{ width: 560 }}>
        <h3>{t("Konverter IFC fra annet program")}</h3>
        {!konvDlg.rapport ? <>
          <p className="va-tom">{konvDlg.sti.split(/[\\/]/).pop()} · {konvDlg.analyse.schema}{konvDlg.analyse.program ? ` · ${konvDlg.analyse.program}` : ""}</p>
          <table className="va-tabell"><tbody>
            {Object.entries(konvDlg.analyse.klasser || {}).map(([k, n]: any) => <tr key={k}><td>{klasseNavn(k)}</td><td>{n}</td></tr>)}
          </tbody></table>
          <h4>{t("Dette rettes")}</h4>
          <ul style={{ margin: "4px 0 8px", paddingLeft: 18, lineHeight: 1.5 }}>
            <li>{t("Vegger, dekker, dører og vinduer bygges på nytt som redigerbare ViddeArch-elementer med sjikt og typer – stenderverk, mengder og kappliste virker")}</li>
            {konvDlg.analyse.schema !== "IFC4" && <li>{t("Skjemaet gjøres om fra {0} til IFC4", konvDlg.analyse.schema)}</li>}
            {!!konvDlg.analyse.dobleGuid && <li>{t("{0} doble GUID-er får nye, unike GUID-er", konvDlg.analyse.dobleGuid)}</li>}
            {!!konvDlg.analyse.utenEtasje && <li>{t("{0} deler uten etasje plasseres i riktig etasje etter høyden", konvDlg.analyse.utenEtasje)}</li>}
            {!!konvDlg.analyse.veggerUtenParametre && <li>{t("{0} vegger som bare er trekanter (uten parametre) får lengde, høyde og tykkelse", konvDlg.analyse.veggerUtenParametre)}</li>}
            <li>{t("Resten (tak, trapper, møbler, utstyr …) kopieres med form, navn og egenskaper")}</li>
          </ul>
          <p className="va-tom">{t("Kildefila endres ikke. Resultatet er et nytt prosjekt som du lagrer selv.")}</p>
          <div className="va-dialog-knapper"><button onClick={() => settKonvDlg(null)}>{t("Avbryt")}</button>
            <button className="hoved" disabled={konvDlg.opptatt} onClick={async () => {
              settKonvDlg({ ...konvDlg, opptatt: true }); settMelding(t("Konverterer …"));
              try { const r = await motor("konverterIfc", { sti: konvDlg.sti }); brukStatus(r.status); settEtasjeId(r.status?.etasjer?.[0]?.id ?? null); await lastHele(); settMelding(""); settKonvDlg({ ...konvDlg, opptatt: false, rapport: r }); }
              catch (e) { settMelding(""); settFeil(String((e as Error).message)); settKonvDlg(null); } }}>{konvDlg.opptatt ? t("Konverterer …") : t("Konverter")}</button></div>
        </> : <>
          <p>{t("{0} vegger, {1} dekker, {2} dører og {3} vinduer er bygget på nytt, {4} deler er kopiert med formen, og {5} typer er laget.", konvDlg.rapport.vegger, konvDlg.rapport.dekker, konvDlg.rapport.dorer, konvDlg.rapport.vinduer, konvDlg.rapport.kopiert, konvDlg.rapport.typer)}</p>
          {!!(konvDlg.rapport.advarsler || []).length && <><h4>{t("Kontroller")}</h4><ul style={{ margin: "4px 0 8px", paddingLeft: 18, lineHeight: 1.5 }}>{konvDlg.rapport.advarsler.map((a: any, i: number) => <li key={i}>{typeof a === "string" ? a : `${a.navn}: ${a.verdi !== undefined ? t(a.tekst, a.verdi) : t(a.tekst)}`}</li>)}</ul></>}
          <div className="va-dialog-knapper"><button className="hoved" onClick={() => settKonvDlg(null)}>{t("Ferdig")}</button></div>
        </>}
      </div></div>}
      {mvoDialog && <Modellvisningsdialog motor={motor} kjor={kjor} lukk={() => settMvoDialog(false)} bruk={(sk) => (tf.current as any)?.settModellvisning?.(sk)} />}
      {automaalDialog && etasjeId && <Automaaldialog kjor={kjor} etasje={etasjeId} angre={async (n) => { for (let i = 0; i < n; i++) await kjor("angre"); const r = await motor("annotasjoner", { etasje: etasjeId }); if (r?.annotasjoner) tf.current?.settAnnotasjoner(r.annotasjoner); }} lukk={() => settAutomaalDialog(false)} innvendig={() => { settModus("plan"); settVerktoy("innmaal" as any); }} />}
      {hjkDialog && etasjeId && <Hjornekassedialog kjor={kjor} etasje={etasjeId} valgte={valgt.filter((i) => /Wall/.test(tf.current?.klasseAv(i) || ""))} lukk={() => settHjkDialog(false)} />}
      {aksDialog && etasjeId && <Aksedialog kjor={kjor} etasje={etasjeId} lukk={() => settAksDialog(false)} />}
      {bolsk && <Bolskdialog kjor={kjor} valgte={() => (tf.current ? [...tf.current.valgt].filter((i) => !i.startsWith("ref:")) : [])} navnAv={(id) => tf.current?.navnAv?.(id) || id.slice(0, 6)} lukk={() => settBolsk(false)} />}
      {bok && <Bruksanvisning start={bok} lukk={() => settBok(null)} />}
      {kommandoSok && <Kommandosok kommandoer={alleKommandoer()} lukk={() => settKommandoSok(false)} />}
      {kontekst && <Kontekstmeny x={kontekst.x} y={kontekst.y} punkter={kontekstPunkter()} lukk={() => settKontekst(null)} />}
      {taster && (
        <div className="va-dialog-bak" onClick={() => settTaster(false)}>
          <div className="va-dialog" onClick={(e) => e.stopPropagation()} style={{ width: 640 }}>
            <h3>{t("Hurtigtaster")}</h3>
            <div className="va-taster">
              {[["Ctrl+N", "Nytt prosjekt"], ["Ctrl+O", "Åpne"], ["Ctrl+S", "Lagre"], ["Ctrl+Z", "Angre"], ["Ctrl+Shift+Z", "Gjør om"], ["Ctrl+Shift+H", "Vis alt"], ["Del", "Slett"], ["Esc", "Avbryt tegning / fjern valg"],
                ["Tab", "Bytt mellom lengde og vinkel"], ["Shift", "Lås til 45°"], ["Enter", "Lukk formen"], ["F2", "Plan"], ["F3", "3D-vindu"], ["F4", "Tegninger"], ["F5", "3D av valgte deler"], ["F8", "Lister"], ["Ctrl+D", "Dra"], ["Ctrl+Shift+D", "Dra en kopi"], ["Ctrl+E", "Roter"], ["Ctrl+M", "Speil"], ["Ctrl+K", "Endre størrelse"], ["Ctrl+9", "Hev"], ["Ctrl+U", "Multipliser"], ["Ctrl+T", "Innstillinger for verktøy eller valgte deler"], ["F6", "Kontroll"], ["F7", "Render"],
                ...VERKTOY.filter((v) => v.tast).map((v) => [v.tast, v.navn])].map(([k, n]) => <div key={k + n}><span>{t(n)}</span><kbd>{k}</kbd></div>)}
            </div>
            <div className="va-dialog-knapper"><button className="hoved" onClick={() => settTaster(false)}>{t("Lukk")}</button></div>
          </div>
        </div>
      )}
      {omDialog && (
        <div className="va-dialog-bak" onClick={() => settOmDialog(false)}>
          <div className="va-dialog" onClick={(e) => e.stopPropagation()} style={{ width: 420, textAlign: "center" }}>
            <img src="./icon.png" alt="" style={{ width: 72, height: 72 }} />
            <h3>ViddeArch {VERSJON}</h3>
            <p className="va-tom">{t("BIM-modellering med åpen IFC. Del av Vidde-familien.")}</p>
            <p className="va-tom">GPL-3.0 · Høve Automasjon &amp; Design</p>
            <div className="va-dialog-knapper"><button className="hoved" onClick={() => settOmDialog(false)}>{t("Lukk")}</button></div>
          </div>
        </div>
      )}
      {samDialog && (
        <div className="va-dialog-bak" onClick={() => settSamDialog(false)}>
          <div className="va-dialog va-sam-dialog" onClick={(e) => e.stopPropagation()}>
            <h3>{t("Samarbeid")}</h3>
            {!sam.aktiv ? <>
              <p className="va-tom">{t("Velg en felles prosjektmappe, for eksempel en mappe i Filer på MTN-reg som synkes med MTN-Filer, eller en nettverksmappe. Finnes det en modell der, åpnes den. Ellers legges modellen du har åpen, inn.")}</p>
              <div className="va-rad"><input className="va-fyll" value={samSkjema.mappe} placeholder={t("Prosjektmappe")} onChange={(e) => settSamSkjema({ ...samSkjema, mappe: e.target.value })} />
                <button onClick={async () => { const m = await window.vidde.velgMappe(); if (m) settSamSkjema({ ...samSkjema, mappe: m }); }}>{t("Velg")}</button></div>
              <label>{t("Ditt navn")}<input value={samSkjema.bruker} onChange={(e) => settSamSkjema({ ...samSkjema, bruker: e.target.value })} /></label>
              <div className="va-rad va-slutt"><button onClick={() => settSamDialog(false)}>{t("Avbryt")}</button>
                <button className="hoved" disabled={!samSkjema.mappe || !samSkjema.bruker} onClick={async () => {
                  await window.vidde.settProfil({ samBruker: samSkjema.bruker });
                  await samKjor("samKoble", { mappe: samSkjema.mappe, bruker: samSkjema.bruker });
                }}>{t("Koble til")}</button></div>
            </> : <>
              <p>{t("Prosjekt")}: <b>{sam.mappe}</b><br />{t("Du er")} <b>{sam.bruker}</b> · {t("din versjon")} {sam.versjon} · {t("siste felles")} {sam.fjernVersjon}{sam.fjernAv ? ` (${sam.fjernAv})` : ""}</p>
              {sam.fjernVersjon > sam.versjon && <p className="va-ok">{t("Det finnes en nyere versjon. Hent den for å se endringene til de andre.")}</p>}
              <p className="va-tom">{t("Du har reservert {0} deler. Andre har reservert {1}.", (sam.mine || []).length, Object.keys(sam.andre || {}).length)}</p>
              <label>{t("Melding med det du sender")}<input value={samSkjema.melding} onChange={(e) => settSamSkjema({ ...samSkjema, melding: e.target.value })} /></label>
              <div className="va-rad">
                <button className="hoved" onClick={async () => { const r = await samKjor("samSend", { melding: samSkjema.melding }); if (r) settSamSkjema({ ...samSkjema, melding: "" }); }}>{t("Send og hent")}</button>
                <button onClick={() => samKjor("samHent")}>{t("Hent")}</button>
                <button onClick={() => samKjor("samFrigi", {})}>{t("Frigi mine reservasjoner")}</button>
              </div>
              {!!(sam.tilMeg || []).length && <><h4>{t("Forespørsler til deg")}</h4>
                <ul className="va-sakliste">{(sam.tilMeg || []).map((f: any) => <li key={f.id}><b>{f.fra}</b> {t("ber om {0} deler", f.ids.length)}<small>{String(f.tid).replace("T", " ")}</small>{f.melding && <p>{f.melding}</p>}
                  <div className="va-rad"><button onClick={() => tf.current?.settValgt(f.ids)}>{t("Vis delene")}</button><button className="hoved" onClick={() => samKjor("samSvar", { id: f.id, gi: true })}>{t("Gi fra meg")}</button><button onClick={() => samKjor("samSvar", { id: f.id, gi: false })}>{t("Avslå")}</button></div></li>)}</ul></>}
              {(() => { const andreValgt = valgt.filter((g) => (sam.andre || {})[g]); return andreValgt.length ? <div className="va-rad"><span className="va-tom">{t("{0} av de valgte delene er reservert av andre.", andreValgt.length)}</span>
                <button onClick={() => samKjor("samBeOm", { ids: andreValgt, melding: samSkjema.melding })}>{t("Be om å få dem")}</button></div> : null; })()}
              <h4>{t("Hvem har hva")}</h4>
              <div className="va-rad" style={{ flexWrap: "wrap", gap: 10 }}>{Object.entries((sam.farger || {}) as Record<string, string>).map(([b, c]) => <span key={b} style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                <i style={{ width: 10, height: 10, borderRadius: 3, background: b === sam.bruker ? "#22c55e" : c, display: "inline-block" }} />{b}{b === sam.bruker ? ` (${t("deg")})` : ""} · {b === sam.bruker ? (sam.mine || []).length : Object.values(sam.andre || {}).filter((x) => x === b).length}</span>)}
                <label className="va-hake"><input type="checkbox" checked={visRes} onChange={(e) => settVisRes(e.target.checked)} />{t("Vis i modellen")}</label></div>
              <h4>{t("Meldinger")}</h4>
              <ul className="va-sakliste" style={{ maxHeight: 160, overflow: "auto" }}>{(sam.meldinger || []).map((m: any, i: number) => <li key={i}><b>{m.fra}</b><small>{String(m.tid).replace("T", " ")}</small><p>{m.tekst}</p></li>)}</ul>
              <div className="va-rad"><input className="va-fyll" value={samSkjema.chat || ""} placeholder={t("Skriv en melding til de andre")} onChange={(e) => settSamSkjema({ ...samSkjema, chat: e.target.value })}
                onKeyDown={async (e) => { if (e.key === "Enter" && (samSkjema.chat || "").trim()) { const r = await samKjor("samMelding", { tekst: samSkjema.chat }); if (r) settSamSkjema({ ...samSkjema, chat: "" }); } }} />
                <button disabled={!(samSkjema.chat || "").trim()} onClick={async () => { const r = await samKjor("samMelding", { tekst: samSkjema.chat }); if (r) settSamSkjema({ ...samSkjema, chat: "" }); }}>{t("Send")}</button></div>
              <h4>{t("Logg")}</h4>
              <ul className="va-sakliste">{[...(sam.logg || [])].reverse().map((l: any) => <li key={l.versjon}><b>v{l.versjon} · {l.bruker}</b><small>{l.tid.replace("T", " ")}{l.antall != null ? ` · ${l.antall} ${t("deler")}` : ""}</small>{l.melding && <p>{l.melding}</p>}</li>)}</ul>
              <div className="va-rad va-slutt"><button onClick={() => samKjor("samFrakoble")}>{t("Koble fra")}</button><button className="hoved" onClick={() => settSamDialog(false)}>{t("Lukk")}</button></div>
            </>}
          </div>
        </div>
      )}

      {nyKurs && (
        <div className="va-dialog-bak" onClick={() => settNyKurs(null)}>
          <div className="va-dialog" onClick={(e) => e.stopPropagation()}>
            <h3>{t("Ny kurs")}</h3>
            <label>{t("Navn")}<input autoFocus value={nyKurs.navn} onChange={(e) => settNyKurs({ ...nyKurs, navn: e.target.value })} /></label>
            <label>{t("Tavle")}<select value={nyKurs.tavle} onChange={(e) => settNyKurs({ ...nyKurs, tavle: e.target.value })}>
              <option value="">{t("Ingen")}</option>{(elektro?.tavler || []).map((x: any) => <option key={x.id} value={x.id}>{x.navn}</option>)}</select></label>
            <div className="va-rad">
              <label>{t("Sikring")} (A)<input type="number" value={nyKurs.sikring} onChange={(e) => settNyKurs({ ...nyKurs, sikring: e.target.value })} /></label>
              <label>{t("Kabeltype")}<input value={nyKurs.kabeltype} onChange={(e) => settNyKurs({ ...nyKurs, kabeltype: e.target.value })} /></label>
            </div>
            <div className="va-rad va-slutt">
              <button onClick={() => settNyKurs(null)}>{t("Avbryt")}</button>
              <button className="hoved" disabled={!nyKurs.navn} onClick={async () => {
                const r = await kjor("lagKurs", { navn: nyKurs.navn, tavle: nyKurs.tavle || null, sikring: parseFloat(nyKurs.sikring) || null, kabeltype: nyKurs.kabeltype });
                if (r?.elektro) { settElektro(r.elektro); settParam((p) => ({ ...p, kurs: r.id })); }
                settNyKurs(null);
              }}>{t("Opprett")}</button>
            </div>
          </div>
        </div>
      )}

      {underlagDialog && (
        <div className="va-dialog-bak" onClick={() => settUnderlagDialog(false)}>
          <div className="va-dialog" onClick={(e) => e.stopPropagation()}>
            <h3>{t("Underlag")}</h3>
            <div className="va-rad">
              <span className="va-fyll" style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{underlag?.sti.split(/[\\/]/).pop() || t("Ingen fil valgt")}</span>
              <button onClick={async () => {
                const sti = await window.vidde.velgFil([{ name: "PDF, DWG, DXF", extensions: ["pdf", "dwg", "dxf"] }]); if (!sti) return;
                const pdf = /\.pdf$/i.test(sti);
                settUnderlag({ sti, type: pdf ? "pdf" : "cad", x: 0, y: 0, rot: 0, skala: pdf ? 100 : 1, synlighet: 0.6 });
              }}>{t("Velg fil")}</button>
            </div>
            {underlag && <>
              <label>{underlag.type === "pdf" ? t("Målestokk på tegningen") + " (1:x)" : t("Skala")}<input type="number" value={underlag.skala} onChange={(e) => settUnderlag({ ...underlag, skala: parseFloat(e.target.value) || 1 })} /></label>
              <div className="va-rad">
                <label>X (mm)<input type="number" value={Math.round(underlag.x * 1000)} onChange={(e) => settUnderlag({ ...underlag, x: (parseFloat(e.target.value) || 0) / 1000 })} /></label>
                <label>Y (mm)<input type="number" value={Math.round(underlag.y * 1000)} onChange={(e) => settUnderlag({ ...underlag, y: (parseFloat(e.target.value) || 0) / 1000 })} /></label>
                <label>{t("Vinkel")} (°)<input type="number" value={underlag.rot} onChange={(e) => settUnderlag({ ...underlag, rot: parseFloat(e.target.value) || 0 })} /></label>
              </div>
              <label>{t("Synlighet")}<input type="range" min="0.1" max="1" step="0.05" value={underlag.synlighet} onChange={(e) => settUnderlag({ ...underlag, synlighet: parseFloat(e.target.value) })} /></label>
            </>}
            <div className="va-rad va-slutt">
              {underlag && <button onClick={() => { settUnderlag(null); underlagData.current = null; }}>{t("Fjern underlag")}</button>}
              <button className="hoved" onClick={() => settUnderlagDialog(false)}>{t("Lukk")}</button>
            </div>
          </div>
        </div>
      )}

      {tekstDialog && (
        <div className="va-dialog-bak" onClick={() => settTekstDialog(null)}>
          <div className="va-dialog" onClick={(e) => e.stopPropagation()}>
            <h3>{tekstDialog.art === "tekst" ? t("Tekst") : tekstDialog.art === "sky" ? t("Revisjonssky") : tekstDialog.art === "fasade" ? t("Ny fasade") : t("Nytt snitt")}</h3>
            <label>{tekstDialog.art === "tekst" ? t("Tekst") : tekstDialog.art === "sky" ? t("Revisjon") : t("Navn")}<input autoFocus value={tekstDialog.verdi} onChange={(e) => settTekstDialog({ ...tekstDialog, verdi: e.target.value })}
              onKeyDown={(e) => { if (e.key === "Enter") (document.querySelector(".va-dialog .hoved") as HTMLButtonElement)?.click(); }} /></label>
            <div className="va-rad va-slutt">
              <button onClick={() => settTekstDialog(null)}>{t("Avbryt")}</button>
              <button className="hoved" disabled={!tekstDialog.verdi} onClick={async () => {
                const d = tekstDialog; settTekstDialog(null);
                if (d.art === "tekst" || d.art === "sky") { const r = await kjor("annotasjon", { etasje: etasjeRef.current, art: d.art, punkter: d.punkter, tekst: d.verdi, ...(d.art === "tekst" && paramRef.current.tekstStil ? { ekstra: { Stil: paramRef.current.tekstStil } } : {}) }); if (r?.annotasjoner) tf.current?.settAnnotasjoner(r.annotasjoner); }
                else await kjor("nyttSnitt", { navn: d.verdi, p1: d.punkter[0], p2: d.punkter[1], art: d.art === "fasade" ? "fasade" : "snitt" });
              }}>{t("Opprett")}</button>
            </div>
          </div>
        </div>
      )}

      {oppd && (
        <div className="va-oppdatering">
          <span>{t("Ny versjon {0} er klar", oppd.version)}</span>
          {oppdFremdrift != null ? <span>{t("Laster ned …")} {Math.round(oppdFremdrift * 100)} %</span> : <>
            <button className="hoved" onClick={() => { settOppdFremdrift(0); window.vidde.update.install(); }}>{t("Oppdater nå")}</button>
            <button onClick={() => { window.vidde.update.skip(oppd.version); settOppd(null); }}>{t("Senere")}</button>
          </>}
        </div>
      )}
    </div>
  );
}

const statusAv = (e: Egenskaper) => { for (const [n, v] of Object.entries(e.psets || {})) if (n.endsWith("Common") && (v as any).Status) return String((v as any).Status); return ""; };
function Egenskapsvisning({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [navn, settNavn] = useState(e.navn);
  const [hoyde, settHoyde] = useState(mm(e.hoyde));
  useEffect(() => { settNavn(e.navn); settHoyde(mm(e.hoyde)); }, [e.id, e.navn, e.hoyde]);
  const vegg = e.klasse === "IfcWall" || e.klasse === "IfcWallStandardCase";
  return (
    <div className="va-felt">
      <div><span>{t("Klasse")}</span><b>{klasseNavn(e.klasse)}</b></div>
      <label><span>{t("Navn")}</span><input value={navn} onChange={(x) => settNavn(x.target.value)} onBlur={() => navn !== e.navn && kjor("navn", { id: e.id, navn })} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /></label>
      <Typebytte e={e} kjor={kjor} />
      <div><span>{t("Etasje")}</span><b>{e.etasje || "–"}</b></div>
      <Hoydefelt e={e} kjor={kjor} />
      {vegg && <>
        {e.lengde != null && <div><span>{t("Lengde")}</span><b>{mm(e.lengde)} mm</b></div>}
        {e.tykkelse != null && <div><span>{t("Tykkelse")}</span><b>{mm(e.tykkelse)} mm</b></div>}
        {e.hoyde == null && !e.parametrisk ? null : imperialNaa() ? <label><span>{t("Høyde")}</span><Lengde verdi={e.hoyde} sett={(v) => v > 0 && kjor("vegghoyde", { id: e.id, hoyde: v })} /></label> :
        <label><span>{t("Høyde")}</span><input type="number" value={hoyde} onChange={(x) => settHoyde(x.target.value)}
          onBlur={() => hoyde !== mm(e.hoyde) && parseFloat(hoyde) > 0 && kjor("vegghoyde", { id: e.id, hoyde: parseFloat(hoyde) / 1000 })}
          onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>mm</i></label>}
        {(e as any).veggende && <Veggendefelt id={e.id} d={(e as any).veggende} kjor={kjor} />}
        <div><span></span><small>{e.parametrisk ? t("Parametrisk") : t("Kan ikke endres parametrisk (modellen har fri form).")}</small></div>
      </>}
      <label><span>{t("Renovering")}</span><select value={statusAv(e)} onChange={(x) => kjor("settStatus", { ids: [e.id], status: x.target.value })}>
        <option value="">–</option><option value="NEW">{t("Ny")}</option><option value="EXISTING">{t("Eksisterende")}</option><option value="DEMOLISH">{t("Rives")}</option><option value="TEMPORARY">{t("Midlertidig")}</option></select></label>
      <Fasefelt id={e.id} kjor={kjor} />
      {vegg && <label className="va-hake"><span></span><input type="checkbox" checked={!!e.psets?.ViddeArch_Topp?.TilEtasjenOver} onChange={(x) => kjor("toppkobling", { ids: [e.id], kobling: x.target.checked })} />{t("Topp følger etasjen over")}</label>}
      {e.klasse === "IfcSpace" && <Romfelt e={e} kjor={kjor} />}
      {e.klasse === "IfcSpace" && <Flisefelt id={e.id} kjor={kjor} />}
      {e.klasse === "IfcSpace" && <Branncellefelt id={e.id} kjor={kjor} />}
      {/^Ifc(Wall|WallStandardCase|Slab)$/.test(e.klasse) && <Lydklassefelt id={e.id} verdi={(e.psets && Object.entries(e.psets).find(([k]) => /Common$/.test(k))?.[1] as any)?.AcousticRating || ""} kjor={kjor} />}
      {/^Ifc(Wall|WallStandardCase|Slab|Door|Window|CurtainWall)$/.test(e.klasse) && <Brannklassefelt id={e.id} klasse={e.klasse} verdi={(e.psets && Object.entries(e.psets).find(([k]) => /Common$/.test(k))?.[1] as any)?.FireRating || ""} kjor={kjor} />}
      {e.klasse === "IfcSpace" && <Veggflisefelt id={e.id} kjor={kjor} />}
      {e.klasse === "IfcSpace" && <Himlingsrasterfelt id={e.id} kjor={kjor} />}
      {e.klasse === "IfcRoof" && (e as any).tak && <Takfelt e={e} kjor={kjor} />}
      {e.klasse === "IfcChimney" && (e as any).skorstein && <Skorsteinfelt id={e.id} d={(e as any).skorstein} kjor={kjor} />}
      {e.klasse === "IfcStair" && (e as any).trapp && <Trappfelt e={e} kjor={kjor} />}
      {e.klasse === "IfcRailing" && (e as any).rekkverk && <Rekkverkfelt e={e} kjor={kjor} />}
      {e.klasse === "IfcRoof" && <div><span></span><button onClick={() => kjor("tilpassTilTak", { vegger: [], tak: e.id })}>{t("Tilpass veggene til taket")}</button></div>}
      {(e.klasse === "IfcDoor" || e.klasse === "IfcWindow") && <Aapningsmaal e={e} kjor={kjor} />}
      {e.klasse === "IfcBeam" && <Bjelkekontroll id={e.id} kjor={kjor} />}
      {/^Ifc(Beam|Slab|Wall|WallStandardCase)$/.test(e.klasse) && <Armeringsfelt id={e.id} klasse={e.klasse} kjor={kjor} />}
      {/^Ifc(Furniture|FurnishingElement|SystemFurnitureElement|SanitaryTerminal|LightFixture)$/.test(e.klasse) && <Produktfelt id={e.id} kjor={kjor} />}
      {(e.klasse === "IfcDoor" || e.klasse === "IfcWindow") && <Klaringsfelt id={e.id} dor={e.klasse === "IfcDoor"} kjor={kjor} />}
      {e.klasse === "IfcOpeningElement" && (e as any).utsparing && <Utsparingfelt e={e} kjor={kjor} />}
      {(e as any).innredning && <Innredningsfelt e={e} kjor={kjor} />}
      {e.klasse === "IfcWall" && <Paneltypefelt e={e} kjor={kjor} />}
      {e.klasse === "IfcWall" && (e as any).harStendersjikt && <Stenderverkfelt id={e.id} d={(e as any).stenderverk} kjor={kjor} />}
      {(e as any).lys && <Lysfelt e={e} kjor={kjor} />}
      {e.klasse === "IfcSlab" && <Gulvfelt e={e} kjor={kjor} />}
      {e.klasse === "IfcSlab" && <Randsonefelt e={e} kjor={kjor} />}
      {e.klasse === "IfcSlab" && (e as any).harBjelkesjikt && <Bjelkelagfelt id={e.id} d={(e as any).bjelkelag} kjor={kjor} />}
      {!/IfcSpace|IfcAnnotation|IfcOpeningElement|IfcVirtualElement|IfcGrid/.test(e.klasse) && <Fargefelt e={e} kjor={kjor} />}
      {(e as any).takopplett && <Takoppletfelt e={e} kjor={kjor} />}
      {(e as any).bueradius && <Bueradius e={e} kjor={kjor} />}
      {/* de samme feltene som i Alle innstillinger (Ctrl+T), så de vanligste valgene er rett i sidepanelet */}
      {(e as any).glassfasade && <><h4>{t("Glassfasade")}</h4><Glassfasadefelt id={e.id} d={(e as any).glassfasade} kjor={kjor} /></>}
      {(e as any).skraavegg && <><h4>{t("Skrå vegg")}</h4><Skraaveggfelt id={e.id} d={(e as any).skraavegg} kjor={kjor} /></>}
      {(e as any).fall && <><h4>{t("Fall mot sluk")}</h4><Fallfelt id={e.id} d={(e as any).fall} kjor={kjor} /></>}
      {(e as any).skall && <><h4>{t("Skall")}</h4><Skallfelt id={e.id} d={(e as any).skall} kjor={kjor} /></>}
      {(e as any).morph && <><h4>{t("Morph")}</h4><Morphfelt id={e.id} d={(e as any).morph} kjor={kjor} /></>}
      {(e as any).terrengflate && <><h4>{t("Terrengflate")}</h4><Terrengflatefelt id={e.id} d={(e as any).terrengflate} kjor={kjor} /></>}
      {(e as any).vegetasjon && <><h4>{t("Tre, busk eller hekk")}</h4><Vegetasjonfelt id={e.id} d={(e as any).vegetasjon} kjor={kjor} /></>}
      {/IfcSlab|IfcSpace|IfcCovering|IfcRoof/.test(e.klasse) && !(e as any).fall && <BuedeKanter id={e.id} kjor={kjor} />}
      <EgneEgenskaper id={e.id} kjor={kjor} />
      {e.lag.length > 0 && <>
        <h4>{t("Lag")}</h4>
        {e.lag.map((l, i) => <div key={i}><span>{l.materiale}</span><b>{mm(l.tykkelse)} mm</b></div>)}
      </>}
      {Object.keys(e.psets).length > 0 && <>
        <h4>{t("Egenskapssett")}</h4>
        {Object.entries(e.psets).map(([navn, v]) => (
          <details key={navn}><summary>{navn}</summary>
            {Object.entries(v).map(([k, x]) => <div key={k}><span>{k}</span><b>{String(x ?? "")}</b></div>)}
          </details>
        ))}
      </>}
    </div>
  );
}

function Materialvalg({ verdi, sett }: { verdi: string; sett: (v: string) => void }) {
  return (
    <label>{t("Materiale")}<select value={verdi} onChange={(e) => sett(e.target.value)}>
      <option value="betong">{t("Betong")}</option><option value="tre">{t("Tre")}</option><option value="stål">{t("Stål")}</option></select></label>
  );
}

function Romfelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [nr, settNr] = useState(e.nummer || "");
  const [navn, settNavn] = useState(e.langtNavn || "");
  useEffect(() => { settNr(e.nummer || ""); settNavn(e.langtNavn || ""); }, [e.id, e.nummer, e.langtNavn]);
  return <>
    <label><span>{t("Romnummer")}</span><input value={nr} onChange={(x) => settNr(x.target.value)} onBlur={() => nr !== e.nummer && kjor("endreRom", { id: e.id, nummer: nr })} /></label>
    <label><span>{t("Romnavn")}</span><input value={navn} onChange={(x) => settNavn(x.target.value)} onBlur={() => navn !== e.langtNavn && kjor("endreRom", { id: e.id, navn })} /></label>
    <div><span>{t("Areal")}</span><b>{e.areal != null ? e.areal.toFixed(2).replace(".", ",") + " m²" : "–"}</b></div>
    {(e as any).maleverdig && (e as any).maleverdig.ALH > 0 && <>
      <div title={t("Fri høyde minst 1,9 m i minst 0,6 m bredde, og 0,6 m utenfor 1,9 m-linjen under skrått tak (NS 3940)")}><span>{t("Måleverdig (BRA)")}</span><b>{(e as any).maleverdig.BRA.toFixed(2).replace(".", ",")} m²</b></div>
      <div><span>{t("Lav himlingshøyde (ALH)")}</span><b>{(e as any).maleverdig.ALH.toFixed(2).replace(".", ",")} m²</b></div>
      <div><span>{t("Fri høyde")}</span><b>{(e as any).maleverdig.minHoyde?.toFixed(2).replace(".", ",")} – {(e as any).maleverdig.maksHoyde?.toFixed(2).replace(".", ",")} m</b></div>
    </>}
  </>;
}

type TegningDef = { id: string; type: "plan" | "fasade" | "snitt"; navn: string; etasje?: string; p1?: number[]; p2?: number[] };
const SKALAER_M = [1, 2, 5, 10, 20, 50, 100, 200, 500];
// amerikanske målestokker (arkitekt og ingeniør), vist som 1/4" = 1'-0"
const US_SKALA: [number, string][] = [[12, '1" = 1\'-0"'], [16, '3/4" = 1\'-0"'], [24, '1/2" = 1\'-0"'], [32, '3/8" = 1\'-0"'], [48, '1/4" = 1\'-0"'], [64, '3/16" = 1\'-0"'], [96, '1/8" = 1\'-0"'], [128, '3/32" = 1\'-0"'], [192, '1/16" = 1\'-0"'], [120, '1" = 10\''], [240, '1" = 20\''], [480, '1" = 40\''], [1200, '1" = 100\'']];
const skalaer = () => (imperialNaa() ? [...US_SKALA.map((x) => x[0]).sort((a, b) => a - b), ...SKALAER_M.filter((x) => x <= 10)] : SKALAER_M);
const skalaNavn = (x: number) => (imperialNaa() && US_SKALA.find((s) => s[0] === x)?.[1]) || `1:${x}`;
const ARK_MM: Record<string, [number, number]> = { A4: [297, 210], A3: [420, 297], A2: [594, 420], A1: [841, 594], A0: [1189, 841] };

function Tegninger({ motor, kjor, status, start, valgteDeler = [], velgDel, apne2D, bilde3d, kamera3d, bilde3dFra }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; status: Status | null; start?: string | null; valgteDeler?: string[]; velgDel?: (id: string | null) => void; apne2D?: (id: string) => void; bilde3d?: () => string | undefined;
  kamera3d?: () => { pos: number[]; mal: number[]; fov: number } | null; bilde3dFra?: (k: { pos: number[]; mal: number[]; fov?: number }) => string | null | undefined }) {
  const klikkStart = useRef<[number, number] | null>(null);
  const [liste, settListe] = useState<TegningDef[]>([]);
  const [valgt, settValgt] = useState<string | null>(start ?? null);
  useEffect(() => { if (start) settValgt(start); }, [start]);
  const [svg, settSvg] = useState("");
  // layoutbok: ark med flere tegninger
  const [layouter, settLayouter] = useState<any[]>([]);
  const [layout, settLayout] = useState<string | null>(null);
  const [nyTegning, settNyTegning] = useState({ tegning: "", skala: 100 });
  const hentLayouter = useCallback(() => motor("layouter").then((r) => settLayouter(r.layouter)).catch(() => {}), [motor]);
  useEffect(() => { hentLayouter(); }, [hentLayouter, status?.sti]);
  const lay = layouter.find((l) => l.id === layout) || null;
  const lagreLayouter = async (l: any[]) => { settLayouter(l); await kjor("settLayouter", { liste: l }); };
  const dragLay = useRef<null | { id: string; mx: number; my: number; x: number; y: number; mmPerPx: number }>(null);
  // dra en valgt del i snitt, fasade eller oppriss: flyttes langs tegningens retning og i høyden
  const dragDel = useRef<null | { id: string; mx: number; my: number; enhetPerPx: number; k: number }>(null);
  const [skala, settSkala] = useState(100);
  const [ark, settArk] = useState("A3");
  const [felt, settFelt] = useState<Record<string, string>>({});
  const [laster, settLaster] = useState(false);
  const [melding, settMelding] = useState("");
  const [zoom, settZoom] = useState(1);
  const [tfb, settTfb] = useState(false);
  const [tsprak, settTsprak] = useState("nb");
  useEffect(() => { motor("tegningssprak").then((r: any) => settTsprak(r?.sprak || "nb")).catch(() => {}); }, [motor, status?.sti]);
  const [mastere, settMastere] = useState<any[]>([]);
  const [masterDlg, settMasterDlg] = useState(false);
  useEffect(() => { motor("masterark").then((r: any) => settMastere(r?.master || [])).catch(() => {}); }, [status?.endret, masterDlg]);
  const [oppfrisk, settOppfrisk] = useState(0);
  const [pan, settPan] = useState<[number, number]>([0, 0]);
  const dra = useRef<[number, number, number, number] | null>(null);
  const [kanDwg, settKanDwg] = useState(false);
  const [renovering, settRenovering] = useState("");
  const [faserT, settFaserT] = useState<any>(null);
  useEffect(() => { void motor("faser").then(settFaserT).catch(() => {}); }, [status?.kanAngre]); // eslint-disable-line react-hooks/exhaustive-deps
  const [sjikt, settSjikt] = useState<"auto" | "alltid" | "aldri">("auto");
  const [konstruksjon, settKonstruksjon] = useState<"hele" | "kjerne">("hele");
  const [markor, settMarkor] = useState("iso");
  const [dmarkor, settDmarkor] = useState("sirkel");
  const [hoydemaal, settHoydemaal] = useState(false);
  const [fargeFasade, settFargeFasade] = useState(false);
  const [nivaa, settNivaa] = useState("soknad");
  useEffect(() => { motor("tegningsnivaa").then((r: any) => settNivaa(r?.nivaa || "soknad")).catch(() => {}); }, [motor, status?.sti]);
  useEffect(() => { motor("markorer").then((r: any) => { settMarkor(r.snitt); settDmarkor(r.detalj || "sirkel"); settHoydemaal(!!r.hoydemaal); settFargeFasade(!!r.farger); }).catch(() => {}); }, [motor, status?.sti]);
  const [velgDetalj, settVelgDetalj] = useState(false);
  const detaljStart = useRef<null | { x: number; y: number }>(null);
  const [detaljRamme, settDetaljRamme] = useState<null | { x: number; y: number; w: number; h: number }>(null);
  const [nesteNr, settNesteNr] = useState("D1");

  useEffect(() => { window.vidde.profil().then((p) => { if (p.tittelfelt) settFelt(p.tittelfelt); if (p.skala) settSkala(p.skala); if (p.ark) settArk(p.ark); }); motor("kanDwg").then((r) => settKanDwg(!!r.dwg)).catch(() => {}); }, [motor]);
  useEffect(() => {
    motor("tegninger").then((r) => { settListe(r.tegninger); if (!valgt || !r.tegninger.find((x: TegningDef) => x.id === valgt)) settValgt(r.tegninger[0]?.id ?? null); }).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, motor]);
  const def = liste.find((x) => x.id === valgt) || null;
  // detaljer åpnes i målestokken de ble tegnet med (1:5, 1:10 …)
  useEffect(() => { if (def && (def as any).type === "detalj" && (def as any).skala) settSkala((def as any).skala); }, [def?.id]);
  const lagre = (p: Record<string, unknown>) => window.vidde.settProfil(p);
  useEffect(() => {
    if (lay) {
      let aktiv = true; settLaster(true);
      motor("svgLayout", { layout: lay.id, felt: { ...felt, prosjekt: felt.prosjekt || status?.navn } }).then((r) => { if (aktiv) { settSvg(r.svg); settArk(r.ark); } }).catch((e) => aktiv && settMelding(String(e.message))).finally(() => aktiv && settLaster(false));
      return () => { aktiv = false; };
    }
    if (!def) { settSvg(""); return; }
    let aktiv = true; settLaster(true);
    motor("tegnSvg", { tegning: { ...def, renovering, sjikt, konstruksjon }, ark: true, skala, format: ark, felt: { ...felt, prosjekt: felt.prosjekt || status?.navn } })
      .then((r) => { if (aktiv) { settSvg(r.svg); settZoom(1); settPan([0, 0]); } })
      .catch((e) => aktiv && settMelding(String(e.message)))
      .finally(() => aktiv && settLaster(false));
    return () => { aktiv = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [def?.id, skala, lay ? JSON.stringify(lay) : ark, JSON.stringify(felt), status, renovering, sjikt, konstruksjon, layout, oppfrisk]);

  const [w, h] = ARK_MM[ark] || ARK_MM.A3;
  const eksporterPdf = async (alle: boolean) => {
    const defs = alle ? liste : def ? [def] : [];
    if (!defs.length) return;
    settMelding(t("Lager PDF …"));
    try {
      const r = await motor("eksporter", { format: "svg", tegninger: defs.map((d) => ({ ...d, renovering, sjikt, konstruksjon })), stier: defs.map(() => ""), skala, ark, felt: { ...felt, prosjekt: felt.prosjekt || status?.navn } });
      const sti = await window.vidde.lagPdf(r.filer.map((x: string) => ({ svg: x, w, h })), alle ? `${status?.navn || "Tegninger"}.pdf` : `${def!.navn}.pdf`);
      settMelding(sti ? t("Lagret") + ": " + sti : "");
    } catch (e) { settMelding(String((e as Error).message)); }
  };
  const eksporterCad = async (format: "dxf" | "dwg", alle: boolean) => {
    const defs = alle ? liste : def ? [def] : [];
    if (!defs.length) return;
    let stier: string[] = [];
    if (alle) { const mappe = await window.vidde.velgMappe(); if (!mappe) return; stier = defs.map((d) => `${mappe}/${d.navn.replace(/[\\/:*?"<>|]/g, "-")}.${format}`); }
    else { const s = await window.vidde.velgLagre([{ name: format.toUpperCase(), extensions: [format] }], `${def!.navn}.${format}`); if (!s) return; stier = [/\.(dxf|dwg)$/i.test(s) ? s : `${s}.${format}`]; }
    settMelding(t("Lagrer …"));
    try { const r = await motor("eksporter", { format, tegninger: defs, stier }); settMelding(t("Lagret") + ": " + r.filer.join(", ")); }
    catch (e) { settMelding(String((e as Error).message)); }
  };
  // publisering fra Navigatoren (Publiseringssett)
  const eksRef = useRef({ eksporterPdf, eksporterCad }); eksRef.current = { eksporterPdf, eksporterCad };
  useEffect(() => { const h = (e: Event) => { const art = (e as CustomEvent).detail; if (art === "pdf") void eksRef.current.eksporterPdf(true); else if (art === "dxf") void eksRef.current.eksporterCad("dxf", true); };
    window.addEventListener("va-publiser", h); return () => window.removeEventListener("va-publiser", h); }, []);

  return (
    <main className="va-tegning">
      <div className="va-tegning-liste">
        <h3>{t("Tegninger")}</h3>
        <ul className="va-liste">
          {liste.map((d) => <li key={d.id} className={d.id === valgt ? "på" : ""} onClick={() => settValgt(d.id)}><span>{d.navn}</span>
            {(d.type === "snitt" || (d as any).egen) && <button className="va-lenke" title={t("Slett")} onClick={(e) => { e.stopPropagation(); kjor("slett", { ids: [(d as any).snittId] }); }}>×</button>}</li>)}
        </ul>
        <p className="va-tom">{t("Lag nye snitt med Snitt-verktøyet i planen.")}</p>
        <h3>{t("Ark (layoutbok)")}</h3>
        <ul className="va-liste">
          {layouter.map((l) => <li key={l.id} className={l.id === layout ? "på" : ""} onClick={() => settLayout(l.id)}><span>{l.nummer ? `${l.nummer} · ` : ""}{l.navn}</span>
            <button className="va-lenke" title={t("Slett")} onClick={(e) => { e.stopPropagation(); lagreLayouter(layouter.filter((x) => x.id !== l.id)); if (layout === l.id) settLayout(null); }}>×</button></li>)}
        </ul>
        <button className="va-lenke" onClick={async () => { const r = await kjor("nyLayout", { navn: `${t("Ark")} ${layouter.length + 1}`, ark: "A2", tegninger: def ? [{ tegning: def.id, skala }] : [], master: (layouter.find((l) => l.id === layout) || layouter.at(-1))?.master || null }); settLayouter(r.layouter); settLayout(r.layouter.at(-1).id); }}>+ {t("Nytt ark")}</button>
        {layout && <button className="va-lenke" onClick={() => settLayout(null)}>← {t("Tilbake til enkelttegning")}</button>}
        <button className="va-lenke" title={t("Felles mal for mange ark: arkstørrelse, tittelfelt, logo og faste tekster. Endrer du masteren, endres alle arkene som bruker den.")} onClick={() => settMasterDlg(true)}>{t("Masterark …")}</button>
        {masterDlg && <Masterarkdialog motor={motor} kjor={kjor} lukk={() => { settMasterDlg(false); settOppfrisk((x: number) => x + 1); }} />}
        <Revisjoner motor={motor} kjor={kjor} status={status} />
        <h3>{t("Tittelfelt")}</h3>
        <button className="va-lenke" onClick={() => settTfb(true)}>{t("Tittelfeltbygger …")}</button>
        <label className="va-tf" title={t("Språket på etikettene i tittelfeltet (Prosjekt, Tegning, Målestokk …)")}><span>{t("Språk i tittelfeltet")}</span>
          <select value={tsprak} onChange={async (e) => { const r = await kjor("settTegningssprak", { sprak: e.target.value }); if (r) { settTsprak(r.sprak); settOppfrisk((x: number) => x + 1); } }}>
            <option value="nb">Norsk</option><option value="en">English</option><option value="de">Deutsch</option><option value="pl">Polski</option></select></label>
        <button className="va-lenke" title={t("Logoen lagres i profilen din og kommer med i tittelfeltet på tegningene i alle prosjektene dine")} onClick={async () => { const d = await (window as any).vidde.velgBilde(); if (d) { const f = { ...felt, logo: d }; settFelt(f); lagre({ tittelfelt: f }); } }}>{felt.logo ? t("Bytt logo …") : t("Last opp logo …")}</button>
        {felt.logo && <button className="va-lenke" onClick={() => { const f = { ...felt, logo: "" }; settFelt(f); lagre({ tittelfelt: f }); }}>{t("Fjern logo")}</button>}
        <label className="va-hake va-tf"><input type="checkbox" checked={felt.arealtabell === "1"} onChange={(e) => { const f = { ...felt, arealtabell: e.target.checked ? "1" : "" }; settFelt(f); lagre({ tittelfelt: f }); }} />{t("Arealtabell på arket (BYA, BTA, BRA)")}</label>
        {tfb && <Tittelfeltbygger motor={motor} kjor={kjor} lukk={() => { settTfb(false); settOppfrisk((x: number) => x + 1); }} harLogo={!!felt.logo}
          velgLogo={async () => { const d = await (window as any).vidde.velgBilde(); if (d) { const f = { ...felt, logo: d }; settFelt(f); await lagre({ tittelfelt: f }); } }} />}
        {[["prosjekt", "Prosjekt"], ["nummer", "Tegningsnr."], ["revisjon", "Revisjon"], ["vedlegg", "Vedleggsnr."], ["tegnet", "Tegnet av"], ["firma", "Firma"]].map(([k, n]) => (
          <label key={k} className="va-tf"><span>{t(n)}</span><input value={felt[k] || ""} placeholder={k === "prosjekt" ? status?.navn : ""} onChange={(e) => { const f = { ...felt, [k]: e.target.value }; settFelt(f); lagre({ tittelfelt: f }); }} /></label>
        ))}
      </div>
      <div className="va-tegning-midt">
        <div className="va-info">
          {lay && <>
            <label>{t("Navn")}<input value={lay.navn} onChange={(e) => settLayouter(layouter.map((l) => l.id === lay.id ? { ...l, navn: e.target.value } : l))} onBlur={() => lagreLayouter(layouter)} /></label>
            <label>{t("Nr.")}<input style={{ width: 120 }} value={lay.nummer || ""} onChange={(e) => settLayouter(layouter.map((l) => l.id === lay.id ? { ...l, nummer: e.target.value } : l))} onBlur={() => lagreLayouter(layouter)} /></label>
            <label>{t("Masterark")}<select value={lay.master || ""} onChange={async (e) => { const r = await kjor("settLayoutMaster", { layouter: [lay.id], master: e.target.value || null }); if (r?.layouter) settLayouter(r.layouter); }}>
              <option value="">{t("Ingen")}</option>{mastere.map((m) => <option key={m.id} value={m.id}>{m.navn}</option>)}</select></label>
            <label>{t("Ark")}<select disabled={!!lay.master} title={lay.master ? t("Arkstørrelsen kommer fra masterarket") : undefined} value={lay.ark} onChange={(e) => lagreLayouter(layouter.map((l) => l.id === lay.id ? { ...l, ark: e.target.value } : l))}>{Object.keys(ARK_MM).map((x) => <option key={x}>{x}</option>)}</select></label>
            <label className="va-hake" title={t("Liten plan av hele bygget over tittelfeltet, med utsnittene på arket markert.")}><input type="checkbox" checked={!!lay.nokkelplan} onChange={(e) => lagreLayouter(layouter.map((l) => l.id === lay.id ? { ...l, nokkelplan: e.target.checked } : l))} />{t("Nøkkelplan")}</label>
            <label title={t("Tittelen under hver tegning på arket. «Med nummer» gir tegningsnummer i sirkel, som i vanlige tegningssett.")}>{t("Tegningstittel")}<select value={lay.tittelstil || "standard"} onChange={(e) => lagreLayouter(layouter.map((l) => l.id === lay.id ? { ...l, tittelstil: e.target.value } : l))}>
              <option value="standard">{t("Standard")}</option><option value="nummer">{t("Med nummer")}</option><option value="ingen">{t("Ingen tittel")}</option></select></label>
            <label>{t("Legg til")}<select value={nyTegning.tegning} onChange={(e) => settNyTegning({ ...nyTegning, tegning: e.target.value })}><option value="">{t("Velg tegning …")}</option>{liste.map((d) => <option key={d.id} value={d.id}>{d.navn}</option>)}</select></label>
            <select value={nyTegning.skala} onChange={(e) => settNyTegning({ ...nyTegning, skala: +e.target.value })}>{skalaer().map((x) => <option key={x} value={x}>{skalaNavn(x)}</option>)}</select>
            <button disabled={!nyTegning.tegning} onClick={async () => { const r = await kjor("leggPaaLayout", { layout: lay.id, tegning: nyTegning.tegning, skala: nyTegning.skala }); settLayouter(r.layouter); }}>+</button>
            <button title={t("Legg et bilde på arket: illustrasjon, render, kartutsnitt")} onClick={async () => {
              const d = await (window as any).vidde.velgBilde(); if (!d) return;
              const img = new Image(); img.src = d; await img.decode().catch(() => {});
              const b = 90; const hh = img.naturalWidth ? Math.round(b * img.naturalHeight / img.naturalWidth) : 68;
              const r = await kjor("leggBildePaaLayout", { layout: lay.id, data: d, bredde: b, hoyde: hh }); if (r?.layouter) settLayouter(r.layouter);
            }}>{t("Bilde …")}</button>
            {bilde3d && <button title={t("Legger 3D-visningen (det siste 3D-kameraet) på arket som bilde")} onClick={async () => {
              const d = bilde3d(); if (!d) return;
              const r = await kjor("leggBildePaaLayout", { layout: lay.id, data: d, bredde: 120, hoyde: 75 });
              const k = kamera3d?.();
              if (r?.layouter && k) { const ny = r.layouter.map((l: any) => l.id === lay.id ? { ...l, bilder: (l.bilder || []).map((b: any, i: number, arr: any[]) => i === arr.length - 1 ? { ...b, kamera: k } : b) } : l); lagreLayouter(ny); }
              else if (r?.layouter) settLayouter(r.layouter);
            }}>{t("3D-visning")}</button>}
            {bilde3dFra && layouter.some((l) => (l.bilder || []).some((b: any) => b.kamera)) && <button title={t("Tegner alle 3D-visningene på arkene på nytt fra sine kameraer, så de viser modellen slik den er nå")} onClick={async () => {
              let n = 0; const ny = layouter.map((l) => ({ ...l, bilder: (l.bilder || []).map((b: any) => { if (!b.kamera) return b; const d = bilde3dFra(b.kamera); if (!d) return b; n++; return { ...b, data: d }; }) }));
              await lagreLayouter(ny); settMelding(t("{0} 3D-visninger er oppdatert.", n));
            }}>{t("Oppdater 3D-visninger")}</button>}
            {(lay.bilder || []).map((b: any, i: number) => <button key={b.id} title={t("Fjern bildet fra arket")} onClick={() => lagreLayouter(layouter.map((l) => l.id === lay.id ? { ...l, bilder: (l.bilder || []).filter((x: any) => x.id !== b.id) } : l))}>× {t("Bilde")} {i + 1}</button>)}
            <span className="va-tom">{t("Dra tegningene på arket for å flytte dem.")}</span>
            <button className="hoved" onClick={async () => { const r = await motor("svgLayout", { layout: lay.id, felt }); const [w2, h2] = ARK_MM[r.ark] || ARK_MM.A3; const sti = await window.vidde.lagPdf([{ svg: r.svg, w: w2, h: h2 }], `${lay.navn}.pdf`); settMelding(sti ? t("Lagret") + ": " + sti : ""); }}>PDF</button>
          </>}
          {!lay && <><label>{t("Målestokk")}<select value={skala} onChange={(e) => { settSkala(+e.target.value); lagre({ skala: +e.target.value }); }}>{skalaer().map((x) => <option key={x} value={x}>{skalaNavn(x)}</option>)}</select></label>
          <label>{t("Ark")}<select value={ark} onChange={(e) => { settArk(e.target.value); lagre({ ark: e.target.value }); }}>{Object.keys(ARK_MM).map((x) => <option key={x}>{x}</option>)}</select></label>
          <label title={t("Forenklet fyll i 1:100 og 1:200, hvert sjikt med skravur i 1:50 og mer detaljert")}>{t("Sjikt")}<select value={sjikt} onChange={(e) => settSjikt(e.target.value as any)}>
            <option value="auto">{t("Etter målestokk")}</option><option value="alltid">{t("Alltid alle sjikt")}</option><option value="aldri">{t("Forenklet fyll")}</option></select></label>
          <label title={t("Delvis visning av konstruksjon: «Bare kjerne» viser bare stendere, isolasjon, betong og mur – uten gips, kledning og membraner")}>{t("Konstruksjon")}<select value={konstruksjon} onChange={(e) => settKonstruksjon(e.target.value as any)}>
            <option value="hele">{t("Hele fliser")}</option><option value="kjerne">{t("Bare kjerne")}</option></select></label>
          <label title={t("Hvordan snittlinjer vises i planene: ISO 128 (strek-prikk-linje med tykke ender og piler), bare endene med piler, eller sirkel med bokstav. Gjelder hele prosjektet.")}>{t("Snittmarkør")}<select value={markor} onChange={async (e) => { const v = e.target.value; settMarkor(v); await kjor("settMarkorer", { snitt: v }); settOppfrisk((x: number) => x + 1); }}>
            <option value="iso">ISO 128</option><option value="kort">{t("Bare ender")}</option><option value="sirkel">{t("Sirkel")}</option></select></label>
          <label title={t("Hvordan detaljmerker vises: sirkel i hjørnet, boble med detaljnummer og arknummer, eller merkelapp under utsnittet. Gjelder hele prosjektet.")}>{t("Detaljmerke")}<select value={dmarkor} onChange={async (e) => { const v = e.target.value; settDmarkor(v); await kjor("settMarkorer", { detalj: v }); settOppfrisk((x: number) => x + 1); }}>
            <option value="sirkel">{t("Sirkel")}</option><option value="boble">{t("Boble med arknummer")}</option><option value="merkelapp">{t("Merkelapp")}</option></select></label>
          <label title={t("Arbeidstegninger: alle sjikt med skravur, oppbygging av vegger, dekker og tak i snitt, høydemål og dør- og vindusmerker med mål og brystning i plan. Gjelder hele prosjektet.")}>{t("Nivå")}<select value={nivaa} onChange={async (e) => { const v = e.target.value; settNivaa(v); await kjor("settTegningsnivaa", { nivaa: v }); if (v === "arbeid") settHoydemaal(true); settOppfrisk((x: number) => x + 1); }}>
            <option value="soknad">{t("Søknad")}</option><option value="arbeid">{t("Arbeidstegning")}</option></select></label>
          <label className="va-hake" title={t("Fasader og snitt i farger: flatene får fargen til materialet som vender mot deg (kledning, vinduer, tak), med delenes egne farger. Gjelder hele prosjektet.")}><input type="checkbox" checked={fargeFasade} onChange={async (e) => { const v = e.target.checked; settFargeFasade(v); await kjor("settMarkorer", { farger: v }); settOppfrisk((x: number) => x + 1); }} />{t("Farger")}</label>
          <label className="va-hake" title={t("Automatiske mål: én målekjede i fasader og snitt med terreng, etasjer, brystning og overkant av vinduer og dører, gesims og møne, og totalhøyden. Gjelder hele prosjektet.")}><input type="checkbox" checked={hoydemaal} onChange={async (e) => { const v = e.target.checked; settHoydemaal(v); await kjor("settMarkorer", { hoydemaal: v }); settOppfrisk((x: number) => x + 1); }} />{t("Høydemål")}</label>
          <label title={t("Hva planen viser ved ombygging")}>{t("Renovering")}<select value={renovering} onChange={(e) => settRenovering(e.target.value)}>
            <option value="">{t("Alt, uten tegnestil")}</option><option value="alle">{t("Alt med tegnestil")}</option><option value="eksisterende">{t("Før (eksisterende og rives)")}</option><option value="ny">{t("Etter (eksisterende og nytt)")}</option>
            {(faserT?.faser || []).map((fn: string, i: number) => <optgroup key={i} label={t("Fase: {0}", fn)}>{(["vis", "ferdig", "for", "ny"] as const).map((fl) => <option key={fl} value={`fase:${i}:${fl}`}>{fn} – {t(faserT.filtre[fl])}</option>)}</optgroup>)}</select></label>
          <span className="va-skille" />
          <button onClick={() => eksporterPdf(false)} disabled={!def}>PDF</button>
          <button onClick={() => eksporterCad("dxf", false)} disabled={!def}>DXF</button>
          {def && ((def as any).type === "snitt" || (def as any).type === "fasade") && <button className={velgDetalj ? "aktiv" : ""} title={t("Dra en ramme på tegningen for å lage en detalj i stor målestokk")}
            onClick={() => settVelgDetalj(!velgDetalj)}>{velgDetalj ? t("Dra en ramme …") : t("Detalj …")}</button>}
          {def && ["snitt", "fasade", "oppriss"].includes((def as any).type) && apne2D && <button title={t("Åpner tegningen i tegneflaten, så du kan sette etiketter, tekst, mål, linjer og skravur rett på snittet eller fasaden")}
            onClick={async () => { const r = await kjor("visningsark", { tegning: def.id }); if (r?.id) apne2D(r.id); }}>{t("Tegn 2D …")}</button>}
          <button onClick={() => eksporterCad("dwg", false)} disabled={!def || !kanDwg} title={kanDwg ? "" : t("DWG-eksport er ikke tilgjengelig i denne installasjonen")}>DWG</button>
          <span className="va-skille" />
          <button onClick={() => eksporterPdf(true)} className="hoved">{t("Publiser alle som PDF")}</button>
          <button onClick={() => eksporterCad("dxf", true)}>{t("Alle som DXF")}</button>
          {kanDwg && <button onClick={() => eksporterCad("dwg", true)}>{t("Alle som DWG")}</button>}</>}
          <div className="va-fyll" />
          {laster && <span className="va-tom">{t("Tegner …")}</span>}
          {melding && <span className="va-tom" onClick={() => settMelding("")}>{melding}</span>}
        </div>
        <div className="va-ark-flate"
          onWheel={(e) => { const f = e.deltaY < 0 ? 1.15 : 1 / 1.15; settZoom((z) => Math.min(20, Math.max(0.2, z * f))); }}
          onPointerDown={(e) => {
            // klikk på en strek i tegningen velger delen (vegg, dør, mål …) – dra flytter arket
            klikkStart.current = [e.clientX, e.clientY];
            const hit = !lay && !velgDetalj ? (document.elementFromPoint(e.clientX, e.clientY) as Element | null)?.closest?.("[data-el]") : null;
            (e.currentTarget as any).__treff = hit?.getAttribute("data-el") || null;
            dra.current = [e.clientX, e.clientY, pan[0], pan[1]]; (e.currentTarget as HTMLElement).setPointerCapture?.(e.pointerId);
          }}
          onPointerMove={(e) => { if (dra.current) { const [x, y, px, py] = dra.current; settPan([px + e.clientX - x, py + e.clientY - y]); } }}
          onPointerUp={(e) => {
            dra.current = null; const st = klikkStart.current; klikkStart.current = null;
            if (!st || Math.hypot(e.clientX - st[0], e.clientY - st[1]) > 4 || lay || velgDetalj) return;
            const id = (e.currentTarget as any).__treff as string | null;
            velgDel?.(id);
          }}
          onDoubleClick={() => { settZoom(1); settPan([0, 0]); }}>
          {valgteDeler.length > 0 && !lay && <style>{valgteDeler.map((id) => `.va-ark [data-el="${id.replace(/["\\]/g, "")}"]`).join(",") + "{stroke:#6366f1 !important;stroke-width:0.5px;fill-opacity:.85}" + valgteDeler.map((id) => `.va-ark text[data-el="${id.replace(/["\\]/g, "")}"]`).join(",") + "{fill:#6366f1 !important;stroke:none !important}"}</style>}
          {detaljRamme && <div className="va-detaljramme" style={{ left: detaljRamme.x, top: detaljRamme.y, width: detaljRamme.w, height: detaljRamme.h }} />}
          <div className={"va-ark" + (velgDetalj ? " va-krysskursor" : "")} style={{ aspectRatio: `${w} / ${h}`, transform: `translate(${pan[0]}px, ${pan[1]}px) scale(${zoom})` }} dangerouslySetInnerHTML={{ __html: svg }}
            onPointerDown={(e) => {
              if (!lay && !velgDetalj && def && ["snitt", "fasade", "oppriss"].includes((def as any).type) && (def as any).p1) {
                const hit = (e.target as Element).closest?.("[data-el]"); const id = hit?.getAttribute("data-el");
                if (id && valgteDeler.includes(id)) {
                  const el = (e.currentTarget as HTMLElement).querySelector("svg"); if (el) {
                    e.stopPropagation(); const r = el.getBoundingClientRect(); const vb = el.viewBox.baseVal;
                    dragDel.current = { id, mx: e.clientX, my: e.clientY, enhetPerPx: vb.width / r.width, k: +(el.getAttribute("data-k") || 1) };
                    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId); return;
                  }
                }
              }
              if (velgDetalj && !lay) { e.stopPropagation(); detaljStart.current = { x: e.clientX, y: e.clientY }; settDetaljRamme({ x: e.clientX, y: e.clientY, w: 0, h: 0 }); (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId); return; }
              if (!lay) return; const g = (e.target as Element).closest?.("g[data-tegning]"); if (!g) return;
              e.stopPropagation(); const id = g.getAttribute("data-tegning")!; const p = lay.tegninger.find((x: any) => x.tegning === id) || (lay.bilder || []).find((x: any) => "bilde:" + x.id === id); if (!p) return;
              const r = (e.currentTarget as HTMLElement).getBoundingClientRect(); const mmPerPx = w / r.width;
              dragLay.current = { id, mx: e.clientX, my: e.clientY, x: p.x, y: p.y, mmPerPx }; (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
            }}
            onPointerMove={(e) => {
              const dd = dragDel.current;
              if (dd) {
                e.stopPropagation(); const tx = (e.clientX - dd.mx) * dd.enhetPerPx, ty = (e.clientY - dd.my) * dd.enhetPerPx;
                (e.currentTarget as HTMLElement).querySelectorAll(`[data-el="${dd.id.replace(/["\\]/g, "")}"]`).forEach((n) => n.setAttribute("transform", `translate(${tx} ${ty})`));
                const dx = Math.round((tx / dd.k) * 100) / 100, dz = Math.round((-ty / dd.k) * 100) / 100;
                settMelding(`${t("Flytt")}: ${visLengde(dx)} / ${visLengde(dz)}`); return;
              }
              if (velgDetalj && detaljStart.current) { e.stopPropagation(); const a = detaljStart.current; settDetaljRamme({ x: Math.min(a.x, e.clientX), y: Math.min(a.y, e.clientY), w: Math.abs(e.clientX - a.x), h: Math.abs(e.clientY - a.y) }); return; }
              const d = dragLay.current; if (!d || !lay) return; e.stopPropagation();
              const g = (e.currentTarget as HTMLElement).querySelector(`g[data-tegning="${d.id}"]`) as SVGGElement | null;
              if (g) g.setAttribute("transform", `translate(${(e.clientX - d.mx) * d.mmPerPx} ${(e.clientY - d.my) * d.mmPerPx})`);
            }}
            onPointerUp={async (e) => {
              const dd = dragDel.current;
              if (dd && def) {
                e.stopPropagation(); dragDel.current = null;
                const tx = (e.clientX - dd.mx) * dd.enhetPerPx, ty = (e.clientY - dd.my) * dd.enhetPerPx;
                const dl = Math.round((tx / dd.k) * 100) / 100, dz = Math.round((-ty / dd.k) * 100) / 100; settMelding("");
                if (Math.abs(dl) < 0.005 && Math.abs(dz) < 0.005) { (e.currentTarget as HTMLElement).querySelectorAll("[data-el]").forEach((n) => n.removeAttribute("transform")); return; }
                const p1 = (def as any).p1, p2 = (def as any).p2; const L = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) || 1; const ux = (p2[0] - p1[0]) / L, uy = (p2[1] - p1[1]) / L;
                await kjor("flytt", { ids: valgteDeler, dx: ux * dl, dy: uy * dl, dz }); settOppfrisk((x: number) => x + 1);
                return;
              }
              if (velgDetalj && detaljStart.current && def) {
                e.stopPropagation(); const a = detaljStart.current; detaljStart.current = null; settDetaljRamme(null);
                const el = (e.currentTarget as HTMLElement).querySelector("svg"); if (!el) return;
                const r = el.getBoundingClientRect(); const vb = el.viewBox.baseVal; const ox = +(el.getAttribute("data-ox") || 0), oy = +(el.getAttribute("data-oy") || 0), k = +(el.getAttribute("data-k") || 1);
                const tilModell = (cx: number, cy: number) => { const mx = ((cx - r.left) / r.width) * vb.width, my = ((cy - r.top) / r.height) * vb.height; return [(mx - ox) / k, (oy - my) / k]; };
                const [x0, y0] = tilModell(a.x, a.y), [x1, y1] = tilModell(e.clientX, e.clientY);
                if (Math.abs(e.clientX - a.x) < 8 || Math.abs(e.clientY - a.y) < 8) return;
                const res = await kjor("lagreSnittdetalj", { kilde: def.id, boks: [x0, y0, x1, y1], nummer: nesteNr, navn: "", skala: 10 });
                if (res) { settVelgDetalj(false); settNesteNr(nesteDetalj(nesteNr)); settMelding(t("Detaljen ligger i Prosjektkartet under «Detaljer».")); }
                return;
              }
              const d = dragLay.current; if (!d || !lay) return; e.stopPropagation(); dragLay.current = null;
              const nx = d.x + (e.clientX - d.mx) * d.mmPerPx, ny = d.y + (e.clientY - d.my) * d.mmPerPx;
              lagreLayouter(layouter.map((l) => l.id === lay.id ? { ...l, tegninger: l.tegninger.map((x: any) => x.tegning === d.id ? { ...x, x: Math.round(nx), y: Math.round(ny) } : x),
                bilder: (l.bilder || []).map((x: any) => "bilde:" + x.id === d.id ? { ...x, x: Math.round(nx), y: Math.round(ny) } : x) } : l));
            }} />
        </div>
      </div>
    </main>
  );
}

function Revisjoner({ motor, kjor, status }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; status: Status | null }) {
  type Rev = { rev: string; dato: string; tekst: string; sign: string; omfang?: "alle" | "skyer" | "valgte"; tegninger?: string[] };
  const [liste, settListe] = useState<Rev[]>([]);
  const [skyer, settSkyer] = useState<Record<string, { id: string; sted: string }[]>>({});
  const [ark, settArk] = useState<string[]>([]);
  const [apen, settApen] = useState<number | null>(null);
  useEffect(() => { motor("revisjoner").then((r) => { settListe(r.revisjoner); settSkyer(r.skyer || {}); }).catch(() => {}); }, [motor, status?.sti, status?.kanAngre]);
  useEffect(() => { motor("layouter").then((r) => settArk((r.layouter || []).map((l: any) => l.navn))).catch(() => {}); }, [motor, status?.kanAngre]);
  const lagre = async (l: Rev[]) => { settListe(l); await kjor("settRevisjoner", { liste: l }); };
  const endre = (i: number, r: Partial<Rev>, straks = false) => { const l = [...liste]; l[i] = { ...l[i], ...r }; if (straks) void lagre(l); else settListe(l); };
  // norsk praksis: 01, 02 … for foreløpige, A, B … under arbeid, Z som bygget
  const [skjema, settSkjema] = useState<"arbeid" | "forelopig" | "sombygget">("arbeid");
  const neste = (r?: string) => {
    if (skjema === "sombygget") return "Z";
    if (skjema === "forelopig") { const n = r && /^\d+$/.test(r) ? +r + 1 : 1; return String(n).padStart(2, "0"); }
    return !r || /^\d+$/.test(r) || r === "Z" ? "A" : /^[A-Y]$/.test(r) ? String.fromCharCode(r.charCodeAt(0) + 1) : r + "1";
  };
  return (<>
    <h3>{t("Revisjoner")}</h3>
    {liste.map((r, i) => {
      const sk = skyer[r.rev] || [];
      return (
        <div key={i} className="va-revblokk">
          <div className="va-rev">
            <input value={r.rev} onChange={(e) => endre(i, { rev: e.target.value })} onBlur={() => lagre(liste)} />
            <input value={r.dato} onChange={(e) => endre(i, { dato: e.target.value })} onBlur={() => lagre(liste)} />
            <input className="va-fyll" value={r.tekst} placeholder={t("Beskrivelse")} onChange={(e) => endre(i, { tekst: e.target.value })} onBlur={() => lagre(liste)} />
            <input value={r.sign} placeholder={t("Sign.")} onChange={(e) => endre(i, { sign: e.target.value })} onBlur={() => lagre(liste)} />
            <button className="va-lenke" title={t("Hvilke ark revisjonen gjelder")} onClick={() => settApen(apen === i ? null : i)}>{apen === i ? "▴" : "▾"}</button>
            <button className="va-lenke" onClick={() => lagre(liste.filter((_, j) => j !== i))}>×</button>
          </div>
          <div className="va-revinfo">{(r.omfang || "alle") === "alle" ? t("Gjelder alle ark") : (r.omfang === "skyer" ? t("Gjelder ark med sky {0}", r.rev) : t("Gjelder {0} valgte ark og ark med sky {1}", (r.tegninger || []).length, r.rev))}
            {" · "}{sk.length ? t("{0} skyer: {1}", sk.length, [...new Set(sk.map((x) => x.sted))].join(", ")) : t("ingen skyer")}</div>
          {apen === i && (
            <div className="va-revomfang">
              <select value={r.omfang || "alle"} onChange={(e) => endre(i, { omfang: e.target.value as any }, true)}>
                <option value="alle">{t("Alle ark")}</option><option value="skyer">{t("Bare ark med revisjonssky {0}", r.rev)}</option><option value="valgte">{t("Valgte ark (og ark med sky)")}</option>
              </select>
              {r.omfang === "valgte" && <div className="va-revark">{ark.length ? ark.map((n) => (
                <label key={n} className="va-avkryss"><input type="checkbox" checked={(r.tegninger || []).includes(n)} onChange={(e) => endre(i, { tegninger: e.target.checked ? [...(r.tegninger || []), n] : (r.tegninger || []).filter((x) => x !== n) }, true)} />{n}</label>
              )) : <span className="va-tom">{t("Ingen ark i tegningsboken ennå.")}</span>}</div>}
            </div>
          )}
        </div>
      );
    })}
    <label className="va-tf"><span>{t("Neste")}</span><select value={skjema} onChange={(e) => settSkjema(e.target.value as any)}>
      <option value="forelopig">{t("Foreløpig (01, 02 …)")}</option><option value="arbeid">{t("Arbeidstegning (A, B …)")}</option><option value="sombygget">{t("Som bygget (Z)")}</option></select></label>
    <button className="va-lenke" onClick={() => lagre([...liste, { rev: neste(liste.at(-1)?.rev), dato: new Date().toLocaleDateString("nb-NO"), tekst: "", sign: "", omfang: "skyer" }])}>+ {t("Ny revisjon")}</button>
    <p className="va-tom">{t("Hvert ark viser bare revisjonene som gjelder det, og tittelfeltet får arkets siste revisjon. Tegn skyer med Revisjonssky (H) og skriv revisjonskoden, så kommer revisjonen automatisk på arkene skyen vises på.")}</p>
  </>);
}

let profilCache: any[] | null = null;
/** Profilsystem og dimensjon (tre, stål, betong) – profiler, med ekte IFC-profiler. */
function Profilvalg({ motor, system, dim, sett }: { motor: (c: string, a?: unknown) => Promise<any>; system: string; dim: string; sett: (system: string, dim: string) => void }) {
  const [sys, settSys] = useState<any[]>(profilCache || []);
  useEffect(() => { if (!profilCache) motor("profilsystemer").then((r) => { profilCache = r.systemer; settSys(r.systemer); }).catch(() => {}); }, [motor]);
  const valgt = sys.find((x) => x.navn === system);
  const grupper = Array.from(new Set(sys.map((x) => x.gruppe)));
  const fri = valgt?.fri && !valgt.dimensjoner.includes(dim);
  return <>
    <label>{t("Profil")}<select value={system} onChange={(e) => { const n = sys.find((x) => x.navn === e.target.value); sett(e.target.value, n?.dimensjoner[0] || dim); }}>
      {grupper.map((g) => <optgroup key={g} label={t(g)}>{sys.filter((x) => x.gruppe === g).map((x) => <option key={x.navn} value={x.navn}>{t(x.navn)}</option>)}</optgroup>)}</select></label>
    <label>{t("Dimensjon")}<select value={fri ? "__fri" : dim} onChange={(e) => sett(system, e.target.value === "__fri" ? (valgt?.form === "sirkel" ? "Ø350" : "350×350") : e.target.value)}>
      {(valgt?.dimensjoner || [dim]).map((d: string) => <option key={d} value={d}>{d}</option>)}
      {valgt?.fri && <option value="__fri">{t("Egen størrelse …")}</option>}</select></label>
    {fri && <label>{valgt.form === "sirkel" ? t("Diameter") : t("B×H")}<input value={dim} onChange={(e) => sett(system, e.target.value)} /><i>mm</i></label>}
  </>;
}

let himlingCache: any[] | null = null;
/** Himlingssystem med sjikt, med oppbyggingen vist som strek. */
function Himlingsvalg({ motor, verdi, sett }: { motor: (c: string, a?: unknown) => Promise<any>; verdi: string; sett: (v: string) => void }) {
  const [sys, settSys] = useState<any[]>(himlingCache || []);
  useEffect(() => { if (!himlingCache) motor("himlingssystemer").then((r) => { himlingCache = r.systemer; settSys(r.systemer); }).catch(() => {}); }, [motor]);
  const v = sys.find((x) => x.navn === verdi);
  const grupper = Array.from(new Set(sys.map((x) => x.gruppe)));
  return <>
    <label>{t("System")}<select value={verdi} onChange={(e) => sett(e.target.value)}>
      {grupper.map((g) => <optgroup key={g} label={t(g)}>{sys.filter((x) => x.gruppe === g).map((x) => <option key={x.navn} value={x.navn}>{t(x.navn)}</option>)}</optgroup>)}</select></label>
    {v && <span className="va-oppbygging" title={v.lag.map((l: any) => `${Math.round(l.tykkelse * 1000 * 10) / 10} ${l.materiale}`).join("\n")}>
      {Math.round(v.tykkelse * 1000)} mm · {v.lag.length} {t("sjikt")}</span>}
  </>;
}

let romkatCache: any[] | null = null;
let overflateCache: any = null;
/** Rom-verktøyet: metode, kategori med farge, navn, nummer, høyde, stempelinnhold og overflater. */
function Romvalg({ motor, p, sett }: { motor: (c: string, a?: unknown) => Promise<any>; p: any; sett: (x: any) => void }) {
  const [kat, settKat] = useState<any[]>(romkatCache || []);
  const [ovf, settOvf] = useState<any>(overflateCache);
  const [stempelApen, settStempelApen] = useState<null | { x: number; y: number }>(null);
  useEffect(() => {
    if (!romkatCache) motor("romkategorier").then((r) => { romkatCache = r.kategorier; settKat(r.kategorier); }).catch(() => {});
    if (!overflateCache) motor("overflater").then((r) => { overflateCache = r; settOvf(r); }).catch(() => {});
  }, [motor]);
  const k = kat.find((x) => x.kode === p.romKat);
  const METODER: [string, string, string][] = [["innerkant", "Innerkant (klikk inni)", "M4 4h16v16H4z M8 8h8v8H8z"], ["referanselinje", "Referanselinje (klikk inni)", "M4 4h16v16H4z M4 12h16 M12 4v16"],
    ["rektangel", "Rektangel", "M5 6h14v12H5z"], ["polygon", "Polygon", "M4 18L7 5l10 2 3 11z"]];
  const STEMPEL: [string, string][] = [["nummer", "Nummer"], ["navn", "Navn"], ["areal", "Areal"], ["hoyde", "Romhøyde"], ["kategori", "Kategori"], ["arealtype", "Arealtype (NS 3940)"], ["gulv", "Gulvbelegg"]];
  const liste = (n: string) => (ovf?.[n] || ovf?.bibliotek?.[n] || []).map((x: any) => (typeof x === "string" ? x : x.navn));
  return <>
    <span className="va-metoder">{METODER.map(([id, n, ikon]) => <button key={id} title={t(n)} className={p.romMetode === id ? "på" : ""} onClick={() => sett({ romMetode: id })}>
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.6"><path d={ikon} /></svg></button>)}</span>
    <label>{t("Kategori")}<span className="va-katrad"><i className="va-katprøve" style={{ background: k?.farge || "#ddd" }} />
      <select value={p.romKat} onChange={(e) => { const nk = kat.find((x) => x.kode === e.target.value); sett({ romKat: e.target.value, romNavn: p.romNavn === "Rom" || kat.some((x) => x.navn === p.romNavn) ? (nk?.navn.split(" (")[0].split("/")[0] || p.romNavn) : p.romNavn }); }}>
        {kat.map((x) => <option key={x.kode} value={x.kode}>{t(x.navn)} · {x.arealtype}</option>)}</select></span></label>
    <label>{t("Navn")}<input value={p.romNavn} onChange={(e) => sett({ romNavn: e.target.value })} /></label>
    <label>{t("Nummer")}<input value={p.romNr} placeholder={t("Neste ledige")} style={{ width: 80 }} onChange={(e) => sett({ romNr: e.target.value })} /></label>
    <label className="va-hake"><input type="checkbox" checked={p.romTopp} onChange={(e) => sett({ romTopp: e.target.checked })} />{t("Til etasjen over")}</label>
    {!p.romTopp && <label>{t("Høyde")}<Lengde verdi={p.romH} sett={(v) => sett({ romH: v })} /></label>}
    <span className="va-nedtrekk"><button onClick={(e) => { const r = (e.currentTarget as HTMLElement).getBoundingClientRect(); settStempelApen(stempelApen ? null : { x: r.left, y: r.bottom + 4 }); }}>{t("Romstempel")} ▾</button>
      {stempelApen && <div className="va-nedtrekk-panel" style={{ left: stempelApen.x, top: stempelApen.y }} onMouseLeave={() => settStempelApen(null)}>
        {STEMPEL.map(([id, n]) => <label key={id} className="va-hake"><input type="checkbox" checked={p.romStempel.includes(id)}
          onChange={(e) => sett({ romStempel: e.target.checked ? [...p.romStempel, id] : p.romStempel.filter((x: string) => x !== id) })} />{t(n)}</label>)}
        <hr />
        <label>{t("Gulv")}<select value={p.romGulv} onChange={(e) => sett({ romGulv: e.target.value })}><option value="">—</option>{liste("gulv").map((x: string) => <option key={x}>{x}</option>)}</select></label>
        <label>{t("Vegg")}<select value={p.romVegg} onChange={(e) => sett({ romVegg: e.target.value })}><option value="">—</option>{liste("vegg").map((x: string) => <option key={x}>{x}</option>)}</select></label>
        <label>{t("Himling")}<select value={p.romHimling} onChange={(e) => sett({ romHimling: e.target.value })}><option value="">—</option>{liste("himling").map((x: string) => <option key={x}>{x}</option>)}</select></label>
      </div>}</span>
  </>;
}

/** Egenskaper for dører og vinduer som skrives i IFC (Pset_DoorCommon / Pset_WindowCommon) og brukes i lister og kalkyle. */
function Aapningsegenskaper({ p, sett, dor }: { p: any; sett: (x: any) => void; dor?: boolean }) {
  const [apen, settApen] = useState<null | { x: number; y: number }>(null);
  return <span className="va-nedtrekk"><button onClick={(e) => { const r = (e.currentTarget as HTMLElement).getBoundingClientRect(); settApen(apen ? null : { x: r.left, y: r.bottom + 4 }); }}>{t("Egenskaper")} ▾</button>
    {apen && <div className="va-nedtrekk-panel" style={{ left: apen.x, top: apen.y }} onMouseLeave={() => settApen(null)}>
      <label>{t("Plassering i veggen")}<select value={p.aPlass} onChange={(e) => sett({ aPlass: e.target.value })}>
        <option value="utvendig">{t("Mot utside (i vindsperreplanet)")}</option><option value="senter">{t("Senter")}</option><option value="innvendig">{t("Mot innside")}</option></select></label>
      <label>{t("Brannklasse")}<select value={p.aBrann} onChange={(e) => sett({ aBrann: e.target.value })}>
        {["", "E30", "EI30", "EI60", "EI90", "EI2 30-C", "EI2 60-C", "EI2 30-Sa", "EI2 60-Sa"].map((x) => <option key={x} value={x}>{x || "—"}</option>)}</select></label>
      <label>{t("Lydklasse (R'w dB)")}<input value={p.aLyd} placeholder="—" onChange={(e) => sett({ aLyd: e.target.value })} /></label>
      <label>{t("U-verdi (W/m²K)")}<input value={p.aU} placeholder={dor ? "1,2" : "0,8"} onChange={(e) => sett({ aU: e.target.value })} /></label>
      {dor && <label className="va-hake"><input type="checkbox" checked={p.aTilg} onChange={(e) => sett({ aTilg: e.target.checked })} />{t("Universelt utformet (tilgjengelig)")}</label>}
    </div>}</span>;
}

const ANNONAVN: Record<string, string> = { tekst: "Tekst", linje: "Linje", bue: "Bue", skravur: "Skravur", maal: "Mål", kote: "Kotemål", etikett: "Etikett", sky: "Revisjonssky",
  nordpil: "Nordpil", vinkel: "Vinkelmål", radius: "Radiusmål", sone: "Tilgjengelighet", snitt: "Snitt", grense: "Eiendomsgrense", nabobygg: "Nabobygg", vei: "Vei" };
/** Infoboks for valgt 2D-element: type, tekst som kan endres, lengde/areal og sletting. Flytt, kopier, roter og speil virker som for andre deler. */
function Anno2DPanel({ a, etasje, kjor }: { a: { id?: string; art: string; punkter: number[][]; tekst: string; situasjon?: boolean }; etasje: string | null; kjor: (c: string, x?: any) => Promise<any> }) {
  const [tekst, settTekst] = useState(a.tekst);
  useEffect(() => { settTekst(a.tekst); }, [a.id, a.tekst]);
  const harTekst = ["tekst", "etikett", "sky", "nabobygg", "grense", "vei"].includes(a.art);
  const P = a.punkter; let lengde = 0; for (let i = 0; i + 1 < P.length; i++) lengde += Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]);
  const lukket = ["skravur", "sky", "grense", "nabobygg"].includes(a.art) && P.length > 2;
  if (lukket) lengde += Math.hypot(P[0][0] - P[P.length - 1][0], P[0][1] - P[P.length - 1][1]);
  const areal = lukket ? Math.abs(P.reduce((s, p, i) => { const q = P[(i + 1) % P.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0)) / 2 : 0;
  const tall = (v: number, d = 2) => v.toFixed(d).replace(".", ",");
  return <div className="va-infoboks">
    <div className="va-tf"><span>{t("Type")}</span><b>{t(ANNONAVN[a.art] || a.art)}</b></div>
    {harTekst && <label className="va-tf"><span>{a.situasjon ? t("Navn") : t("Tekst")}</span>
      <input value={tekst} onChange={(e) => settTekst(e.target.value)} onBlur={() => { if (tekst !== a.tekst && a.id) kjor("endreAnnotasjon", { id: a.id, tekst, etasje }); }}
        onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} /></label>}
    {a.art === "kote" && <div className="va-tf"><span>{t("Kote")}</span><b>{a.tekst}</b></div>}
    {P.length >= 2 && a.art !== "maal" && <div className="va-tf"><span>{t("Lengde")}</span><b>{tall(lengde)} m</b></div>}
    {a.art === "maal" && a.id && <Maalvalg id={a.id} stil={(a as any).maalstil} punkter={P} etasje={etasje} kjor={kjor} />}
    {lukket && <div className="va-tf"><span>{t("Areal")}</span><b>{tall(areal)} m²</b></div>}
    {P.length === 1 && <div className="va-tf"><span>{t("Punkt")}</span><b>X {Math.round(P[0][0] * 1000)} · Y {Math.round(P[0][1] * 1000)}</b></div>}
    <p className="va-dempet"><small>{t("Flytt, kopier, roter og speil virker som for andre deler. Delete sletter.")}</small></p>
  </div>;
}

const ENDEMERKER: [string, string][] = [["skraastrek", "Skråstrek"], ["pil", "Pil"], ["prikk", "Prikk"], ["sirkel", "Sirkel"]];
/** Utseendet på ett mål (endemerke, tekst, enhet, desimaler, prefiks/suffiks, hjelpelinjer, totalmål) – og knapp for å gjøre det til standard for nye mål. */
export function Maalvalg({ id, stil, punkter, etasje, kjor, standard }: { id?: string; stil: any; punkter?: number[][]; etasje?: string | null; kjor: (c: string, x?: any) => Promise<any>; standard?: boolean }) {
  const [s, settS] = useState<any>(stil || {});
  useEffect(() => { settS(stil || {}); }, [id, JSON.stringify(stil)]);
  const sett = (k: string, v: any) => {
    const ny = { ...s, [k]: v }; settS(ny);
    if (standard) kjor("settMaalstil", { stil: { [k]: v } }); else kjor("endreMaal", { id, stil: { [k]: v }, etasje });
  };
  const kjede = (punkter?.length || 0) > 3;
  const L = punkter && punkter.length >= 3 ? Math.hypot(punkter[punkter.length - 2][0] - punkter[0][0], punkter[punkter.length - 2][1] - punkter[0][1]) : 0;
  return <>
    {!standard && <div className="va-tf"><span>{t(kjede ? "Målekjede" : "Mål")}</span><b>{Math.round(L * 1000).toLocaleString("nb-NO")} mm{kjede ? ` · ${punkter!.length - 2} ${t("deler")}` : ""}</b></div>}
    <div className="va-tf"><span>{t("Endemerke")}</span><div className="va-endemerker">{ENDEMERKER.map(([k, n]) =>
      <button key={k} className={s.stil === k ? "aktiv" : ""} title={t(n)} onClick={() => sett("stil", k)}><svg viewBox="0 0 28 12" width="28" height="12">
        <line x1="2" y1="6" x2="26" y2="6" stroke="currentColor" strokeWidth="1" /><line x1="6" y1="1" x2="6" y2="11" stroke="currentColor" strokeWidth=".8" />
        {k === "skraastrek" && <line x1="3.5" y1="9" x2="8.5" y2="3" stroke="currentColor" strokeWidth="2" />}
        {k === "pil" && <path d="M6 6 L13 3.8 L13 8.2Z" fill="currentColor" />}
        {k === "prikk" && <circle cx="6" cy="6" r="2" fill="currentColor" />}
        {k === "sirkel" && <circle cx="6" cy="6" r="2.2" fill="none" stroke="currentColor" strokeWidth="1" />}</svg></button>)}</div></div>
    <label className="va-tf"><span>{t("Teksthøyde")}</span><select value={String(s.tekst ?? 2.5)} onChange={(e) => sett("tekst", parseFloat(e.target.value))}>
      {[1.8, 2, 2.5, 3, 3.5, 5].map((h) => <option key={h} value={h}>{String(h).replace(".", ",")} mm</option>)}</select></label>
    <label className="va-tf"><span>{t("Enhet")}</span><select value={s.enhet || "mm"} onChange={(e) => sett("enhet", e.target.value)}><option value="mm">mm</option><option value="cm">cm</option><option value="m">m</option><option value="ftin">{t("fot og tommer")}</option><option value="ft">{t("fot (desimal)")}</option><option value="in">{t("tommer")}</option></select></label>
    <label className="va-tf"><span>{t("Desimaler")}</span><select value={String(s.desimaler ?? 0)} onChange={(e) => sett("desimaler", parseInt(e.target.value))}>{[0, 1, 2, 3].map((d) => <option key={d}>{d}</option>)}</select></label>
    <label className="va-tf"><span>{t("Hjelpelinjer")}</span><select value={s.hjelpelinje || "kort"} onChange={(e) => sett("hjelpelinje", e.target.value)}>
      <option value="kort">{t("Korte")}</option><option value="hel">{t("Helt inn (med avstand)")}</option><option value="ingen">{t("Ingen")}</option></select></label>
    {s.hjelpelinje === "hel" && <label className="va-tf"><span>{t("Avstand til målepunkt")}</span><select value={String(s.hjelpeavstand ?? 2)} onChange={(e) => sett("hjelpeavstand", parseFloat(e.target.value))}>{[0, 1, 2, 3, 5].map((d) => <option key={d} value={d}>{d} mm</option>)}</select></label>}
    <Tekstfelt navn={t("Prefiks")} verdi={s.prefiks || ""} sett={(v) => sett("prefiks", v)} />
    <Tekstfelt navn={t("Suffiks")} verdi={s.suffiks || ""} sett={(v) => sett("suffiks", v)} />
    {(kjede || standard) && <label className="va-tf va-sjekk"><input type="checkbox" checked={!!s.total} onChange={(e) => sett("total", e.target.checked)} /><span>{t("Totalmål utenfor kjeden")}</span></label>}
    {!standard && <button onClick={() => kjor("settMaalstil", { stil: s })}>{t("Bruk som standard for nye mål")}</button>}
    {!standard && id && <div className="va-rad">
      <button onClick={() => window.dispatchEvent(new CustomEvent("va-maalpunkt", { detail: { id, fjern: false } }))}>{t("Legg til punkt")}</button>
      <button disabled={(punkter?.length || 0) <= 3} onClick={() => window.dispatchEvent(new CustomEvent("va-maalpunkt", { detail: { id, fjern: true } }))}>{t("Fjern punkt")}</button></div>}
    {!standard && id && <Maallaasfelt id={id} kjor={kjor} />}
    {!standard && <p className="va-dempet"><small>{t("Dra håndtakene: linjen ut/inn, teksten langs linjen, punktene for å måle noe annet.")}</small></p>}
  </>;
}
/** Verktøyinnstillinger for Mål: utseendet nye mål får (prosjektets standard). */
function MaalStandard({ motor, kjor }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const [s, settS] = useState<any>(null);
  useEffect(() => { motor("maalstil").then((r) => settS(r.maalstil)).catch(() => {}); }, [motor]);
  if (!s) return null;
  const sett = async (k: string, v: any) => { settS({ ...s, [k]: v }); const r = await kjor("settMaalstil", { stil: { [k]: v } }); if (r?.maalstil) settS(r.maalstil); };
  return <>
    <Felt tittel={t("Endemerke")}><select value={s.stil} onChange={(e) => sett("stil", e.target.value)}>{ENDEMERKER.map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></Felt>
    <Felt tittel={t("Enhet")}><select value={s.enhet} onChange={(e) => sett("enhet", e.target.value)}><option>mm</option><option>cm</option><option>m</option></select></Felt>
    <Felt tittel={t("Desimaler")}><select value={String(s.desimaler)} onChange={(e) => sett("desimaler", parseInt(e.target.value))}>{[0, 1, 2, 3].map((d) => <option key={d}>{d}</option>)}</select></Felt>
    <Felt tittel={t("Teksthøyde")}><select value={String(s.tekst)} onChange={(e) => sett("tekst", parseFloat(e.target.value))}>{[1.8, 2, 2.5, 3, 3.5, 5].map((h) => <option key={h} value={h}>{String(h).replace(".", ",")} mm</option>)}</select></Felt>
    <Felt tittel={t("Hjelpelinjer")}><select value={s.hjelpelinje} onChange={(e) => sett("hjelpelinje", e.target.value)}><option value="kort">{t("Korte")}</option><option value="hel">{t("Helt inn (med avstand)")}</option><option value="ingen">{t("Ingen")}</option></select></Felt>
    <MaalSkala motor={motor} kjor={kjor} />
    <span className="va-tom">{t("Ctrl-klikk: målekjede · Shift-klikk: velg · Esc: tilbake til Velg")}</span>
  </>;
}
/** Egen målstil for detaljer (1:20 og mer detaljert) og 1:50, som egne favoritter per målestokk. */
function MaalSkala({ motor, kjor }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const [ps, settPs] = useState<Record<string, any>>({});
  useEffect(() => { motor("maalstilerSkala").then((r) => settPs(r.perSkala || {})).catch(() => {}); }, [motor]);
  const felt = (sk: string, navn: string) => {
    const v = ps[sk]; const verdi = v ? `${v.stil || "skraastrek"}|${v.enhet || "mm"}` : "";
    return <Felt tittel={navn}><select value={verdi} title={t("Mål i tegninger med denne målestokken (og mer detaljert) får dette utseendet")} onChange={async (e) => {
      const [stil, enhet] = e.target.value.split("|"); const r = await kjor("settMaalstilSkala", { skala: Number(sk), stil: e.target.value ? { stil, enhet } : null }); if (r?.perSkala) settPs(r.perSkala);
    }}><option value="">{t("Som standard")}</option><option value="pil|mm">{t("Pil")} · mm</option><option value="pil|cm">{t("Pil")} · cm</option><option value="skraastrek|mm">{t("Skråstrek")} · mm</option><option value="prikk|mm">{t("Prikk")} · mm</option></select></Felt>;
  };
  return <>{felt("20", t("Detaljer (≤ 1:20)"))}{felt("50", t("1:50"))}</>;
}
function Tekstfelt({ navn, verdi, sett }: { navn: string; verdi: string; sett: (v: string) => void }) {
  const [v, settV] = useState(verdi); useEffect(() => settV(verdi), [verdi]);
  return <label className="va-tf"><span>{navn}</span><input value={v} maxLength={20} onChange={(e) => settV(e.target.value)} onBlur={() => v !== verdi && sett(v)} onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} /></label>;
}

/** Type kan byttes etter plassering (vegg, dekke, himling, dør, vindu, søyle, bjelke); lagene og tykkelsen følger den nye typen. */
function Typebytte({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [typer, settTyper] = useState<{ typer: { id: string; navn: string }[]; aktiv: string | null } | null>(null);
  useEffect(() => { let a = true; window.vidde.motor("typerFor", { id: e.id }).then((r: any) => { if (a && r.ok) settTyper(r.result); }); return () => { a = false; }; }, [e.id, e.type]);
  if (!typer || typer.typer.length < 2) return <div><span>{t("Type")}</span><b>{e.type || "–"}</b></div>;
  return <label><span>{t("Type")}</span><select value={typer.aktiv || ""} onChange={(x) => x.target.value && kjor("byttType", { ids: [e.id], type: x.target.value })}>
    {!typer.aktiv && <option value="">–</option>}
    {typer.typer.map((y) => <option key={y.id} value={y.id}>{y.navn}</option>)}</select></label>;
}

const FRONTFARGER = ["Hvit", "Lys grå", "Grå", "Antrasitt", "Sort", "Eik", "Valnøtt", "Grønn", "Blå", "Beige"];
const BENKEPLATER = ["Laminat grå", "Laminat hvit", "Eik heltre", "Kompaktlaminat sort", "Kvarts hvit", "Kvarts sort", "Rustfritt stål"];
const HANDTAK = ["Bøyle", "Knott", "Grep i front", "Uten (trykk)"];
/** Frontfarge, benkeplate og håndtak – når kjøkken/garderobe tegnes. */
function Innredningsvalg({ p, sett, benk }: { p: any; sett: (x: any) => void; benk?: boolean }) {
  return <>
    <Felt tittel={t("Fronter")}><select value={p.inFront} onChange={(e) => sett({ inFront: e.target.value })}>{FRONTFARGER.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></Felt>
    {benk && <Felt tittel={t("Benkeplate")}><select value={p.inBenk} onChange={(e) => sett({ inBenk: e.target.value })}>{BENKEPLATER.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></Felt>}
    <Felt tittel={t("Håndtak")}><select value={p.inHandtak} onChange={(e) => sett({ inHandtak: e.target.value })}>{HANDTAK.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></Felt>
  </>;
}
const INNR_ARTER: [string, string][] = [["toalett_gulv", "Toalett gulvstående"], ["toalett_vegg", "Toalett vegghengt med innbyggingssisterne"], ["servant", "Servant vegghengt"], ["servantskap", "Servant med skap"], ["speilskap", "Speilskap"], ["dusjhjorne", "Dusjhjørne med glassvegger"], ["dusjvegg", "Dusjvegg walk-in"], ["badekar", "Badekar"], ["baderomsskap", "Høyskap bad"], ["benkeskap", "Benkeskap"], ["skuffeskap", "Skuffeskap"], ["oppvaskkum", "Benkeskap med oppvaskkum"], ["komfyr", "Komfyr med koketopp"], ["oppvaskmaskin", "Oppvaskmaskin integrert"], ["hjorneskap", "Hjørneskap benk"], ["overskap", "Overskap"], ["ventilator", "Ventilator"], ["hoyskap", "Høyskap"], ["kjoleskap", "Høyskap med kjøl og frys"], ["ovnstaarn", "Høyskap med stekeovn og mikro"], ["kjokkenoy", "Kjøkkenøy"], ["garderobe", "Garderobeskap"], ["garderobe_skyve", "Garderobe med skyvedører"]];
/** Kjøkken- og garderobeskap kan endres etterpå: type, mål, fronter, benkeplate og håndtak. */
function Innredningsfelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const d = (e as any).innredning;
  const endre = (param: any) => kjor("endreInnredning", { id: e.id, param });
  const mmF = (k: string, n: string) => <label key={k}><span>{t(n)}</span><input type="number" defaultValue={Math.round((d[k] || 0) * 1000)} key={e.id + k + d[k]} onBlur={(x) => { const v = parseFloat(x.target.value); if (!isNaN(v) && Math.abs(v / 1000 - d[k]) > 0.0005) endre({ [k]: v / 1000 }); }} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>mm</i></label>;
  const gruppe = (a: string) => /^garderobe/.test(a) ? "g" : /^(toalett|servant|speilskap|dusj|badekar|baderomsskap)/.test(a) ? "b" : "k";
  const garderobe = gruppe(d.art) !== "k";
  return <>
    <label><span>{t("Skap")}</span><select value={d.art} onChange={(x) => endre({ art: x.target.value })}>{INNR_ARTER.filter(([k]) => gruppe(k) === gruppe(d.art)).map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></label>
    {mmF("bredde", "Bredde")}{d.art !== "ventilator" && mmF("hoyde", "Høyde")}{mmF("dybde", "Dybde")}
    {(d.art === "overskap" || d.art === "speilskap") && mmF("underkant", "Underkant")}
    {!/^(toalett|dusj|badekar)/.test(d.art) && <label><span>{t("Fronter")}</span><select value={d.frontfarge} onChange={(x) => endre({ frontfarge: x.target.value })}>{FRONTFARGER.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></label>}
    {!garderobe && <label><span>{t("Benkeplate")}</span><select value={d.benkeplate} onChange={(x) => endre({ benkeplate: x.target.value })}>{BENKEPLATER.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></label>}
    <label><span>{t("Håndtak")}</span><select value={d.handtak} onChange={(x) => endre({ handtak: x.target.value })}>{HANDTAK.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></label>
  </>;
}

/** Farger: hvert materiale på delen (kledning, takstein, karm, dørblad …) kan få egen farge – bare for de valgte delene,
 *  eller for materialet i hele prosjektet. */
/** Oversendelser: hvilke ark som er sendt til hvem, når og med hvilken revisjon. */
function Oversendelsesdialog({ motor, kjor, lukk, melding }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; lukk: () => void; melding: (s: string) => void }) {
  const [d, settD] = useState<any>(null);
  const [valgte, settValgte] = useState<string[]>([]);
  const [f, settF] = useState({ mottaker: "", firma: "", formal: "Til orientering", format: "PDF", merknad: "" });
  const hent = async () => { const r = await motor("oversendelser", {}); settD(r); };
  useEffect(() => { void hent(); }, []);
  if (!d) return null;
  const ark = (d.ark || []) as any[];
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 720, maxHeight: "86vh", overflow: "auto" }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Oversendelser")}</h3>
    {!ark.length && <p className="va-tom">{t("Prosjektet har ingen ark ennå. Lag ark i Tegningsbok først.")}</p>}
    {!!ark.length && <>
      <h4>{t("Ark")}</h4>
      <table className="va-tabell"><thead><tr><th></th><th>{t("Nr.")}</th><th>{t("Ark")}</th><th>{t("Rev.")}</th><th>{t("Sist sendt")}</th></tr></thead><tbody>
        {ark.map((a) => <tr key={a.id}><td><input type="checkbox" checked={valgte.includes(a.id)} onChange={(x) => settValgte(x.target.checked ? [...valgte, a.id] : valgte.filter((y) => y !== a.id))} /></td>
          <td>{a.nummer || "–"}</td><td>{a.navn}</td><td>{a.rev || "–"}</td>
          <td>{a.sist ? `${a.sist.dato} · ${a.sist.mottaker}` : t("Ikke sendt")}{a.endret && <b style={{ color: "#f59e0b" }}> · {t("ny revisjon")}</b>}</td></tr>)}
      </tbody></table>
      <div className="va-rad"><button onClick={() => settValgte(ark.map((a) => a.id))}>{t("Velg alle")}</button><button onClick={() => settValgte(ark.filter((a) => !a.sist || a.endret).map((a) => a.id))}>{t("Velg nye og endrede")}</button></div>
      <h4>{t("Ny oversendelse")}</h4>
      <div className="va-skjema">
      <label className="va-tf"><span>{t("Til")}</span><input value={f.mottaker} onChange={(x) => settF({ ...f, mottaker: x.target.value })} /></label>
      <label className="va-tf"><span>{t("Firma")}</span><input value={f.firma} onChange={(x) => settF({ ...f, firma: x.target.value })} /></label>
      <label className="va-tf"><span>{t("Formål")}</span><select value={f.formal} onChange={(x) => settF({ ...f, formal: x.target.value })}>{(d.formal || []).map((x: string) => <option key={x} value={x}>{t(x)}</option>)}</select></label>
      <label className="va-tf"><span>{t("Format")}</span><select value={f.format} onChange={(x) => settF({ ...f, format: x.target.value })}>{["PDF", "DWG", "DXF", "IFC", "Papir"].map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></label>
      <label className="va-tf"><span>{t("Merknad")}</span><input value={f.merknad} onChange={(x) => settF({ ...f, merknad: x.target.value })} /></label>
      </div>
      <div className="va-dialog-knapper"><button className="hoved" disabled={!valgte.length || !f.mottaker.trim()} onClick={async () => { const r = await kjor("nyOversendelse", { ...f, ark: valgte }); if (r) { melding(t("Oversendelse nr. {0} er registrert.", r.oversendelse.nr)); settValgte([]); await hent(); } }}>{t("Registrer oversendelse")}</button></div>
    </>}
    {!!(d.oversendelser || []).length && <><h4>{t("Tidligere oversendelser")}</h4>
      <table className="va-tabell"><thead><tr><th>{t("Nr.")}</th><th>{t("Dato")}</th><th>{t("Til")}</th><th>{t("Formål")}</th><th>{t("Ark")}</th><th></th></tr></thead><tbody>
        {[...d.oversendelser].reverse().map((o: any) => <tr key={o.id}><td>{o.nr}</td><td>{o.dato}</td><td>{o.mottaker}{o.firma ? ` – ${o.firma}` : ""}</td><td>{t(o.formal)}</td><td>{o.ark.length}</td>
          <td><button onClick={async () => { const r = await motor("oversendelseSvg", { id: o.id }); const sti = await window.vidde.lagPdf([{ svg: r.svg, w: 210, h: 297 }], `${t("Oversendelse")} ${o.nr}.pdf`); if (sti) melding(t("Lagret") + ": " + sti); }}>PDF</button>
            <button onClick={async () => { const r = await motor("oversendelseCsv", { id: o.id }); const sti = await window.vidde.velgLagre([{ name: "CSV", extensions: ["csv"] }], `${t("Oversendelse")} ${o.nr}.csv`); if (sti) { await window.vidde.lagreBase64(sti, "data:text/csv;base64," + btoa(unescape(encodeURIComponent(r.csv)))); melding(t("Lagret") + ": " + sti); } }}>CSV</button>
            <button onClick={async () => { await kjor("slettOversendelse", { id: o.id }); await hent(); }}>{t("Slett")}</button></td></tr>)}
      </tbody></table></>}
    <div className="va-dialog-knapper"><button onClick={lukk}>{t("Lukk")}</button></div>
  </div></div>;
}

const SJEKKNAVN: Record<string, string> = { guid: "GUID", etasje: "Etasje", navn: "Navn", predef: "Typebeskrivelse", relasjoner: "Tomme relasjoner", aapninger: "Åpninger uten vegg", doble: "Doble deler", proxy: "Proxy til riktig klasse", mengder: "Mengder", merker: "Merker" };
/** Sjekktekstene har antallet først: «12 deler mangler navn» slås opp som «{0} deler mangler navn». */
function sjekkTekst(s: string) { const m = s.match(/^(\d+) (.+)$/); if (!m) return t(s); const nokkel = ["{0}", m[2]].join(" "); return t(nokkel, m[1]); }

const ELEMENTKAT: { k: string; v: string; navn: string }[] = [
  { k: "IfcWallType", v: "vegg", navn: "Vegger" }, { k: "IfcSlabType", v: "dekke", navn: "Dekker" }, { k: "IfcRoofType", v: "tak", navn: "Tak" },
  { k: "IfcDoorType", v: "dor", navn: "Dører" }, { k: "IfcWindowType", v: "vindu", navn: "Vinduer" }, { k: "IfcColumnType", v: "soyle", navn: "Søyler" },
  { k: "IfcRailingType", v: "rekkverk", navn: "Rekkverk" }, { k: "IfcCurtainWallType", v: "glassfasade", navn: "Glassfasader" }, { k: "IfcStairType", v: "trapp", navn: "Trapper" },
];
type Elementgruppe = { id: string; navn: string; elementer: { k: string; navn: string }[] };
type Elementrad = { nokkel: string; kat: (typeof ELEMENTKAT)[number]; ti: TypeInfo; bibliotek: boolean; vk?: string };

/** Elementer: alle typer (vegger, dekker, tak, dører, vinduer …) i ett vindu – søk, se, bruk, rediger, lag nye og samle dem i egne grupper. */
function Elementdialog({ typer, vt, kjor, lukk, rediger, bruk }: { typer: TypeInfo[]; vt: Record<string, any[]>; kjor: (c: string, a?: unknown) => Promise<any>; lukk: () => void;
  rediger: (klasse: string, id?: string) => void; bruk: (v: string, ti: TypeInfo, bibliotek: boolean) => void }) {
  const [valgtKat, settValgtKat] = useState<string>("alle");
  const [sok, settSok] = useState("");
  const [valgt, settValgt] = useState<string | null>(null);
  const [grupper, settGrupper] = useState<Elementgruppe[]>([]);
  const [nyGruppe, settNyGruppe] = useState<string | null>(null);
  const [omdop, settOmdop] = useState<{ id: string; navn: string } | null>(null);
  useEffect(() => { void window.vidde.profil().then((p: any) => settGrupper(p.elementgrupper || [])); }, []);
  const lagreGr = async (g: Elementgruppe[]) => { settGrupper(g); await window.vidde.settProfil({ elementgrupper: g }); };
  const rader: Elementrad[] = [];
  for (const kat of ELEMENTKAT) {
    for (const ti of typer.filter((x) => x.klasse === kat.k)) rader.push({ nokkel: kat.k + "|" + ti.navn, kat, ti, bibliotek: false });
    for (const x of vt[kat.v] || []) if (!rader.some((r) => r.kat.k === kat.k && r.ti.navn === x.navn))
      rader.push({ nokkel: kat.k + "|" + x.navn, kat, ti: { id: "vt:" + x.navn, klasse: kat.k, navn: x.navn, tykkelse: x.tykkelse ?? null, gruppe: x.gruppe, lag: x.lag, bilde: x.bilde, p: x.p } as TypeInfo, bibliotek: true });
  }
  // dekketyper for tak (flate tak, sperretak som dekke) vises under Tak, der man leter etter dem
  for (const r of rader) if (r.kat.k === "IfcSlabType" && (r.ti.gruppe === "Tak" || /^(tak|roof)/i.test(r.ti.gruppe || ""))) r.vk = "IfcRoofType";
  const gr = grupper.find((g) => "g:" + g.id === valgtKat);
  const q = sok.trim().toLowerCase();
  const vis = rader.filter((r) => (valgtKat === "alle" || (r.vk || r.kat.k) === valgtKat || (gr && gr.elementer.some((e) => e.k === r.kat.k && e.navn === r.ti.navn))) &&
    (!q || `${r.ti.navn} ${t(r.ti.navn)} ${r.ti.gruppe || ""} ${t(r.kat.navn)}`.toLowerCase().includes(q)));
  const v = rader.find((r) => r.nokkel === valgt) || null;
  const antall = (k: string) => rader.filter((r) => (r.vk || r.kat.k) === k).length;
  const iGruppe = (g: Elementgruppe, r: Elementrad) => g.elementer.some((e) => e.k === r.kat.k && e.navn === r.ti.navn);
  const veksleGruppe = async (g: Elementgruppe, r: Elementrad) => lagreGr(grupper.map((x) => x.id !== g.id ? x : { ...x, elementer: iGruppe(x, r) ? x.elementer.filter((e) => !(e.k === r.kat.k && e.navn === r.ti.navn)) : [...x.elementer, { k: r.kat.k, navn: r.ti.navn }] }));
  const kopier = async (r: Elementrad) => {
    if (r.ti.lag?.length) { const res = await kjor("nyType", { klasse: r.kat.k, navn: `${r.ti.navn} (${t("kopi")})`, gruppe: "Egne typer", lag: r.ti.lag.map((l) => ({ materiale: l.materiale, tykkelse: l.tykkelse })) }); if (res?.id) { settValgt(r.kat.k + "|" + `${r.ti.navn} (${t("kopi")})`); rediger(r.kat.k, res.id); } }
    else if (!r.bibliotek) { const res = await kjor("dupliserType", { id: r.ti.id }); if (res?.id) rediger(r.kat.k, res.id); }
  };
  const sjikt = ["IfcWallType", "IfcSlabType", "IfcRoofType"];
  const kanRedigere = (r: Elementrad) => !r.bibliotek && [...sjikt, "IfcDoorType", "IfcWindowType", "IfcColumnType"].includes(r.kat.k);
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog va-elementer" onClick={(e) => e.stopPropagation()}>
    <div className="va-el-topp"><h3>{t("Elementer")}</h3><input className="va-el-sok" placeholder={t("Søk i alle elementer …")} value={sok} onChange={(x) => settSok(x.target.value)} autoFocus /></div>
    <div className="va-el-kropp">
      <nav className="va-el-tre">
        <button className={valgtKat === "alle" ? "på" : ""} onClick={() => settValgtKat("alle")}>{t("Alle elementer")}<small>{rader.length}</small></button>
        <div className="va-el-overskrift">{t("Kategorier")}</div>
        {ELEMENTKAT.map((k) => <button key={k.k} className={valgtKat === k.k ? "på" : ""} onClick={() => settValgtKat(k.k)}>{t(k.navn)}<small>{antall(k.k)}</small></button>)}
        <div className="va-el-overskrift">{t("Mine grupper")}</div>
        {grupper.map((g) => omdop?.id === g.id
          ? <input key={g.id} className="va-el-ny" value={omdop.navn} autoFocus onChange={(x) => settOmdop({ ...omdop, navn: x.target.value })}
              onKeyDown={(x) => { if (x.key === "Enter" && omdop.navn.trim()) { void lagreGr(grupper.map((y) => y.id === g.id ? { ...y, navn: omdop.navn.trim() } : y)); settOmdop(null); } if (x.key === "Escape") settOmdop(null); }} onBlur={() => settOmdop(null)} />
          : <button key={g.id} className={valgtKat === "g:" + g.id ? "på" : ""} onClick={() => settValgtKat("g:" + g.id)} onDoubleClick={() => settOmdop({ id: g.id, navn: g.navn })} title={t("Dobbeltklikk for å gi nytt navn")}>{g.navn}<small>{g.elementer.length}</small></button>)}
        {nyGruppe === null ? <button className="va-lenke" onClick={() => settNyGruppe("")}>+ {t("Ny gruppe")}</button>
          : <input className="va-el-ny" placeholder={t("Navn på gruppen")} value={nyGruppe} autoFocus onChange={(x) => settNyGruppe(x.target.value)} onBlur={() => settNyGruppe(null)}
              onKeyDown={(x) => { if (x.key === "Enter" && nyGruppe.trim()) { const g = { id: Date.now().toString(36), navn: nyGruppe.trim(), elementer: [] }; void lagreGr([...grupper, g]); settValgtKat("g:" + g.id); settNyGruppe(null); } if (x.key === "Escape") settNyGruppe(null); }} />}
        {gr && <button className="va-lenke va-el-slettgr" onClick={() => { void lagreGr(grupper.filter((x) => x.id !== gr.id)); settValgtKat("alle"); }}>{t("Slett gruppen «{0}»", gr.navn)}</button>}
      </nav>
      <div className="va-el-liste">
        {!vis.length && <p className="va-tom">{gr ? t("Gruppen er tom. Velg et element og legg det i gruppen med knappen til høyre.") : t("Ingen elementer passer søket.")}</p>}
        {vis.map((r) => <button key={r.nokkel} className={"va-el-kort" + (valgt === r.nokkel ? " på" : "")} onClick={() => settValgt(r.nokkel)} onDoubleClick={() => bruk(r.kat.v, r.ti, r.bibliotek)}>
          <span className="va-el-bilde"><TypeBilde ti={r.ti} bredde={64} hoyde={36} /></span>
          <span className="va-el-tekst"><b>{t(r.ti.navn)}</b><small>{t(r.kat.navn)}{r.ti.gruppe ? " · " + t(r.ti.gruppe) : ""}{r.bibliotek ? " · " + t("bibliotek") : (r.ti.brukt ? " · " + t("i bruk {0}", r.ti.brukt) : "")}</small></span>
        </button>)}
      </div>
      <aside className="va-el-detalj">
        {!v ? <p className="va-tom">{t("Velg et element for å se det. Dobbeltklikk bruker det i tegningen.")}</p> : <>
          <div className="va-el-stortbilde"><TypeBilde ti={v.ti} bredde={220} hoyde={90} /></div>
          <h4>{t(v.ti.navn)}</h4>
          <p className="va-tom">{t(v.kat.navn)}{v.ti.gruppe ? " · " + t(v.ti.gruppe) : ""}{v.ti.tykkelse ? ` · ${Math.round(v.ti.tykkelse * 1000)} mm` : ""}{v.ti.bredde ? ` · ${Math.round(v.ti.bredde * 1000)} × ${Math.round((v.ti.hoyde || 0) * 1000)} mm` : ""}</p>
          {!!v.ti.lag?.length && <table className="va-tabell va-el-lag"><tbody>{v.ti.lag.map((l, i) => <tr key={i}><td title={t(l.materiale)}>{t(l.materiale)}</td><td>{Math.round(l.tykkelse * 10000) / 10} mm</td></tr>)}</tbody></table>}
          <div className="va-el-knapper">
            <button className="hoved" onClick={() => bruk(v.kat.v, v.ti, v.bibliotek)}>{t("Bruk i tegningen")}</button>
            {kanRedigere(v) && <button onClick={() => rediger(v.kat.k, v.ti.id)}>{t("Rediger …")}</button>}
            {(v.ti.lag?.length || !v.bibliotek) && <button onClick={() => kopier(v)}>{v.bibliotek ? t("Lag egen kopi") : t("Dupliser")}</button>}
            {[...sjikt, "IfcDoorType", "IfcWindowType", "IfcColumnType"].includes(v.kat.k) && <button onClick={() => rediger(v.kat.k)}>{t("Ny type …")}</button>}
          </div>
          {v.bibliotek && !v.ti.lag?.length && <p className="va-tom">{t("Elementet kommer fra biblioteket. Innstillingene endres i verktøyet når du bruker det.")}</p>}
          {!!grupper.length && <><h4>{t("Mine grupper")}</h4>
            {grupper.map((g) => <label key={g.id} className="va-sjekk"><input type="checkbox" checked={iGruppe(g, v)} onChange={() => void veksleGruppe(g, v)} />{g.navn}</label>)}</>}
          {!grupper.length && <p className="va-tom">{t("Lag en gruppe til venstre for å samle elementene du bruker mest.")}</p>}
        </>}
      </aside>
    </div>
    <div className="va-dialog-knapper"><button onClick={lukk}>{t("Lukk")}</button></div>
  </div></div>;
}

/** Kappliste for stenderverk og sperrer, med bestillingsforslag i handelslengder. */
function Kapplistedialog({ motor, lukk, melding }: { motor: (c: string, a?: unknown) => Promise<any>; lukk: () => void; melding: (s: string) => void }) {
  const [d, settD] = useState<any>(null);
  useEffect(() => { void motor("kappliste", {}).then(settD); }, []);
  if (!d) return null;
  const n = (x: number) => String(x).replace(".", ",");
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 760, maxHeight: "86vh", overflow: "auto" }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Kappliste for trevirke")}</h3>
    {!d.stykker && !(d.plater || []).length && <p className="va-tom">{t("Ingen stenderverk eller sperrer i modellen ennå. Legg dem inn med Stenderverk og Sperrer i verktøykassa.")}</p>}
    {(!!d.stykker || !!(d.plater || []).length) && <>
      {!!d.stykker && <table className="va-tabell"><thead><tr><th>{t("Dimensjon")}</th><th>{t("Fra")}</th><th>{t("Del")}</th><th>{t("Lengde")}</th><th title={t("Loddsnitt i endene av skrå deler, i grader fra rett kapp")}>{t("Kappvinkel")}</th><th>{t("Antall")}</th><th>lm</th></tr></thead><tbody>
        {d.rader.map((r: any, i: number) => <tr key={i}><td>{r.dimensjon}</td><td>{t(r.kilde)}</td><td>{t(r.del)}</td><td>{Math.round(r.lengde * 1000)} mm</td><td title={typeof r.vinkel === "string" ? t("Loddsnitt / sidekapp mot grat eller kilerenne") : undefined}>{r.vinkel ? (typeof r.vinkel === "string" ? r.vinkel.split("/").map((x: string) => `${n(Number(x))}°`).join(" / ") : `${n(r.vinkel)}°`) : "–"}</td><td>{r.antall}</td><td>{n(r.lm)}</td></tr>)}
      </tbody></table>}
      {!!(d.perKilde || []).length && <><h4>{t("Fordelt på bygningsdel")}</h4>
      <table className="va-tabell"><thead><tr><th>{t("Del")}</th><th>{t("Stykker")}</th><th>{t("Netto")}</th><th>{t("Volum")}</th></tr></thead><tbody>
        {d.perKilde.map((k: any) => <tr key={k.kilde}><td>{t(k.kilde)}</td><td>{k.stykker}</td><td>{n(k.lm)} lm</td><td>{n(k.volum)} m³</td></tr>)}
      </tbody></table></>}
      {!!d.stykker && <h4>{t("Bestilling i handelslengder")}</h4>}
      {!!d.stykker && <table className="va-tabell"><thead><tr><th>{t("Dimensjon")}</th><th>{t("Lengder")}</th><th>{t("Netto")}</th><th>{t("Brutto")}</th><th>{t("Svinn")}</th><th>{t("Volum")}</th><th>{t("Vekt")}</th><th>{t("kr/lm")}</th><th>{t("Sum")}</th></tr></thead><tbody>
        {d.bestilling.map((b: any) => <tr key={b.dimensjon}><td>{b.dimensjon}</td><td style={{ whiteSpace: "normal", minWidth: 150 }}>{b.lengder.map((l: any) => `${l.antall} × ${n(l.lengde)} m`).join(", ")}{b.skjotes ? ` · ${t("skjøtes")}: ${n(b.skjotes)} lm` : ""}</td>
          <td>{n(b.netto)} lm</td><td>{n(b.brutto)} lm</td><td>{n(b.svinn)} %</td><td>{n(b.volum)} m³</td><td>{n(b.vekt)} kg</td>
          <td><input type="number" min={0} step="0.5" style={{ width: 64 }} defaultValue={b.prisLm ?? ""} title={t("Egen pris i kr per løpemeter for denne dimensjonen")}
            onBlur={async (x) => { const v = x.target.value === "" ? null : Number(x.target.value); if (v !== (b.prisLm ?? null)) { await motor("settPris", { dimensjon: b.dimensjon, pris: v }); settD(await motor("kappliste", {})); } }} /></td>
          <td>{b.pris != null ? `${n(b.pris)} kr` : "–"}</td></tr>)}
        <tr><td colSpan={5}><b>{t("Sum trevirke")}</b></td><td><b>{n(d.volum)} m³</b></td><td><b>{n(d.vekt)} kg</b></td><td></td><td><b>{d.pris != null ? `${n(d.pris)} kr` : ""}</b></td></tr>
      </tbody></table>}
      {!!(d.plater || []).length && <><h4>{t("Plater")}</h4>
      <table className="va-tabell"><thead><tr><th>{t("Materiale")}</th><th>{t("Platemål")}</th><th>{t("Antall")}</th><th>{t("Netto")}</th><th>{t("Brutto")}</th><th>{t("Svinn")}</th></tr></thead><tbody>
        {d.plater.map((p: any, i: number) => <tr key={i}><td>{t(p.materiale)}</td><td>{Math.round(p.bredde * 1000)} × {Math.round(p.lengde * 1000)}</td><td>{p.antall}</td><td>{n(p.netto)} m²</td><td>{n(p.brutto)} m²</td><td>{n(p.svinn)} %</td></tr>)}
      </tbody></table></>}
      {!!(d.isolasjon || []).length && <><h4>{t("Isolasjon (mineralull)")}</h4>
      <table className="va-tabell"><thead><tr><th>{t("Tykkelse")}</th><th>{t("Netto")}</th><th>{t("Plater 565 × 1170")}</th></tr></thead><tbody>
        {d.isolasjon.map((x: any) => <tr key={x.tykkelse}><td>{x.tykkelse} mm</td><td>{n(x.netto)} m²</td><td>{x.plater}</td></tr>)}
      </tbody></table></>}
      {!!(d.raahull || []).length && <><h4 title={t("Karmmål pluss klaring til kiler og fuging på sidene og over (og under vinduer)")}>{t("Råhull for dører og vinduer")}</h4>
      <table className="va-tabell"><thead><tr><th>{t("Merke")}</th><th>{t("Dør/vindu")}</th><th>{t("Element")}</th><th>{t("Karm")}</th><th>{t("Råhull")}</th><th>{t("Underkant råhull")}</th></tr></thead><tbody>
        {d.raahull.map((r: any) => <tr key={r.id}><td>{r.merke || "–"}</td><td>{t(r.art)}</td><td>{r.element || "–"}</td><td>{Math.round(r.karmB * 1000)} × {Math.round(r.karmH * 1000)}</td><td>{Math.round(r.raaB * 1000)} × {Math.round(r.raaH * 1000)}</td><td>{Math.round(r.underkant * 1000)} mm</td></tr>)}
      </tbody></table></>}
      {!!(d.beslag || []).length && <><h4 title={t("Anslag etter tommelfingerregler – endelig beslag velges etter leverandørens og konstruktørens anvisninger")}>{t("Beslag (anslag)")}</h4>
      <table className="va-tabell"><thead><tr><th>{t("Beslag")}</th><th>{t("Fra")}</th><th>{t("Antall")}</th></tr></thead><tbody>
        {d.beslag.map((b: any, i: number) => <tr key={i}><td>{t(b.beslag)}</td><td>{t(b.kilde)}</td><td>{b.antall}</td></tr>)}
      </tbody></table></>}
      {!!(d.elementer || []).length && <><h4>{t("Veggelementer")}</h4>
      <table className="va-tabell"><thead><tr><th>{t("Element")}</th><th>{t("Type")}</th><th>{t("Etasje")}</th><th>{t("Lengde")}</th><th>{t("Høyde")}</th><th>{t("Vekt")}</th></tr></thead><tbody>
        {d.elementer.map((e: any) => <tr key={e.id}><td>{e.nr}</td><td>{t(e.type)}</td><td>{e.etasje}</td><td>{Math.round(e.lengde * 1000)} mm</td><td>{Math.round(e.hoyde * 1000)} mm</td><td>{e.vekt ? `${n(e.vekt)} kg` : "–"}</td></tr>)}
      </tbody></table></>}
      <p className="va-tom">{t("Lengdene er kappmål fra modellen med 4 mm sagsnitt. Kontroller mot statiske beregninger og leverandørens lengder før bestilling.")}</p>
    </>}
    <div className="va-dialog-knapper">
      {(!!d.stykker || !!(d.plater || []).length) && <button onClick={async () => { const sti = await window.vidde.velgLagre([{ name: t("Regneark"), extensions: ["xlsx"] }], `${t("Kappliste")}.xlsx`); if (sti) { await motor("kapplisteExcel", { sti }); melding(t("Lagret") + ": " + sti); } }}>Excel</button>}
      {(!!d.stykker || !!(d.plater || []).length) && <button onClick={async () => { const r = await motor("kapplisteCsv", {}); const sti = await window.vidde.velgLagre([{ name: "CSV", extensions: ["csv"] }], `${t("Kappliste")}.csv`); if (sti) { await window.vidde.lagreBase64(sti, "data:text/csv;base64," + btoa(unescape(encodeURIComponent(r.csv)))); melding(t("Lagret") + ": " + sti); } }}>CSV</button>}
      <button onClick={lukk}>{t("Lukk")}</button></div>
  </div></div>;
}

/** Modellvisning: grupper av deler som vises eller skjules i plan, snitt, fasader og 3D. */
function Modellvisningsdialog({ motor, kjor, lukk, bruk }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; lukk: () => void; bruk: (s: string[]) => void }) {
  const [d, settD] = useState<{ kategorier: { id: string; navn: string }[]; skjul: string[] } | null>(null);
  useEffect(() => { void motor("modellvisning", {}).then(settD); }, []);
  if (!d) return null;
  const veksle = async (id: string) => { const sk = d.skjul.includes(id) ? d.skjul.filter((x) => x !== id) : [...d.skjul, id]; const r = await kjor("settModellvisning", { skjul: sk }); if (r) { settD({ ...d, skjul: r.skjul }); bruk(r.skjul); } };
  return <div className="va-dialog-bak va-dialog-side" ><div className="va-dialog" style={{ width: 380 }}>
    <h3>{t("Modellvisning")}</h3>
    <p className="va-tom">{t("Det som slås av, vises ikke i plan, snitt, fasader og 3D. Delene ligger fortsatt i modellen og i IFC.")}</p>
    {d.kategorier.map((k) => <label key={k.id} className="va-avkryss"><input type="checkbox" checked={!d.skjul.includes(k.id)} onChange={() => veksle(k.id)} />{t(k.navn)}</label>)}
    <div className="va-dialog-knapper"><button onClick={async () => { const r = await kjor("settModellvisning", { skjul: [] }); if (r) { settD({ ...d, skjul: [] }); bruk([]); } }}>{t("Vis alt")}</button><button className="hoved" onClick={lukk}>{t("Ferdig")}</button></div>
  </div></div>;
}

/** Randsone på plate på mark: L-elementer av EPS langs kanten. */
function Randsonefelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const r = (e as any).randsone as { hoyde: number; tykkelse: number; fot: number; lengde: number } | null;
  const sett = (x: Record<string, number>) => kjor("lElementer", { id: e.id, hoyde: r?.hoyde ?? 0.4, tykkelse: r?.tykkelse ?? 0.1, fot: r?.fot ?? 0.5, ...x });
  return <>
    <label className="va-tf" title={t("L-elementer av EPS langs kanten av platen på mark: forskaling som blir stående og isolerer randsonen. Følger dekket når det endres.")}><span>{t("Randsone")}</span>
      <select value={r ? String(Math.round(r.hoyde * 1000)) : ""} onChange={(x) => x.target.value ? sett({ hoyde: Number(x.target.value) / 1000 }) : r && kjor("fjernLElementer", { id: e.id })}>
        <option value="">{t("Ingen L-elementer")}</option>{[300, 400, 500, 600, 700].map((v) => <option key={v} value={v}>{t("L-element {0} mm", v)}</option>)}
      </select>{r ? <small> {String(r.lengde).replace(".", ",")} m</small> : null}</label>
    {r && <label className="va-tf"><span>{t("Tykkelse")}</span><select value={String(Math.round(r.tykkelse * 1000))} onChange={(x) => sett({ tykkelse: Number(x.target.value) / 1000 })}>
      {[50, 100, 150, 200].map((v) => <option key={v} value={v}>{v} mm</option>)}</select></label>}
    {r && <label className="va-tf"><span>{t("Fot inn under platen")}</span><select value={String(Math.round(r.fot * 1000))} onChange={(x) => sett({ fot: Number(x.target.value) / 1000 })}>
      {[0, 300, 400, 500, 600, 900].map((v) => <option key={v} value={v}>{v} mm</option>)}</select></label>}
  </>;
}

/** Gulvbelegg oppå dekket, mellom veggene som står på det. */
function Gulvfelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [typer, settTyper] = useState<{ navn: string; tykkelse: number }[]>([]);
  useEffect(() => { void window.vidde.motor("gulvtyper", {}).then((r: any) => settTyper(r?.result?.typer || [])); }, []);
  const g = (e as any).gulvPaa as { gulv: string; areal: number; id: string } | null;
  return <label className="va-tf" title={t("Gulvbelegg oppå dekket, mellom veggene. Følger dekket og veggene når de endres, og kommer med i mengdene.")}><span>{t("Gulv oppå")}</span>
    <select value={g?.gulv || ""} onChange={(x) => x.target.value ? kjor("gulvPaaDekke", { ids: [e.id], gulv: x.target.value }) : g && kjor("slett", { ids: [g.id] })}>
      <option value="">{t("Ingen")}</option>{typer.map((x) => <option key={x.navn} value={x.navn}>{t(x.navn)}{x.tykkelse ? ` (${Math.round(x.tykkelse * 1000)} mm)` : ""}</option>)}
    </select>{g ? <small> {String(g.areal).replace(".", ",")} m²</small> : null}</label>;
}

/** Lampen som lyskilde: lysstrøm, fargetemperatur, spredning og av/på (brukes i kveldsvisning og render). */
function Lysfelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const l = (e as any).lys as { lumen: number; kelvin: number; paa: boolean; spredning: string };
  const sett = (x: Record<string, unknown>) => kjor("settLys", { ids: [e.id], ...x });
  return <>
    <h4>{t("Lys")}</h4>
    <label className="va-hake"><input type="checkbox" checked={l.paa} onChange={(x) => sett({ paa: x.target.checked })} />{t("Lyser")}</label>
    <label className="va-tf"><span>{t("Lysstrøm")}</span><select value={String(l.lumen)} onChange={(x) => sett({ lumen: Number(x.target.value) })}>
      {[...new Set([200, 400, 600, 800, 1100, 1600, 2500, 4000, l.lumen])].sort((a, b) => a - b).map((v) => <option key={v} value={v}>{v} lm</option>)}</select></label>
    <label className="va-tf"><span>{t("Fargetemperatur")}</span><select value={String(l.kelvin)} onChange={(x) => sett({ kelvin: Number(x.target.value) })}>
      {[...new Set([2200, 2700, 3000, 3500, 4000, 5000, 6500, l.kelvin])].sort((a, b) => a - b).map((v) => <option key={v} value={v}>{v} K{v <= 2700 ? " – " + t("varm") : v >= 5000 ? " – " + t("kald") : ""}</option>)}</select></label>
    <label className="va-tf"><span>{t("Spredning")}</span><select value={l.spredning} onChange={(x) => sett({ spredning: x.target.value })}>
      <option value="rundt">{t("Rundt (pære)")}</option><option value="ned">{t("Ned (bred)")}</option><option value="spot">{t("Spot (smal)")}</option></select></label>
  </>;
}

/** Paneltype for den utvendige kledningen: profilen bygges i 3D og gir mengder. */
function Paneltypefelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [typer, settTyper] = useState<{ id: string; navn: string; retning: string }[]>([]);
  useEffect(() => { void window.vidde.motor("paneltyper", {}).then((r: any) => settTyper(r?.result?.typer || [])); }, []);
  const k = (e as any).kledning as { type: string } | null;
  return <label className="va-tf" title={t("Profilen på den utvendige kledningen i 3D, render og mengder (løpemeter bord og lekter). Kuttes rundt dører og vinduer.")}><span>{t("Paneltype")}</span>
    <select value={k?.type || ""} onChange={(x) => kjor("settPaneltype", { ids: [e.id], type: x.target.value })}>
      <option value="">{t("Flat (ingen profil)")}</option>
      {["liggende", "staende"].map((r) => <optgroup key={r} label={t(r === "liggende" ? "Liggende" : "Stående")}>
        {typer.filter((x) => x.retning === r).map((x) => <option key={x.id} value={x.id}>{t(x.navn)}</option>)}</optgroup>)}
    </select></label>;
}

function Fargefelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [m, settM] = useState<{ materiale: string; farge: string; endret: boolean; glass: boolean }[]>([]);
  const [apen, settApen] = useState(false);
  const hent = () => window.vidde.motor("fargerFor", { id: e.id }).then((r: any) => { if (r?.ok) settM(r.result.materialer.filter((x: any) => !x.glass)); });
  useEffect(() => { if (apen) hent(); }, [e.id, apen]);
  const ids = () => { const v = [...((window as any).__vaFlate?.valgt || [])] as string[]; return v.includes(e.id) ? v.filter((i) => !i.startsWith("ref:")) : [e.id]; };
  const sett = async (mat: string, farge: string | null) => { const r = await kjor("settFarge", { ids: ids(), materiale: mat, farge }); if (r) hent(); };
  return <>
    <div><span>{t("Farger")}</span><button className="va-lenke" onClick={() => settApen(!apen)}>{apen ? t("Skjul") : t("Endre farger …")}</button></div>
    {apen && m.map((x) => <label key={x.materiale} title={x.materiale}><span>{t(x.materiale)}</span>
      <span className="va-fargerad"><input type="color" value={x.farge} onChange={(v) => settM(m.map((y) => (y.materiale === x.materiale ? { ...y, farge: v.target.value } : y)))} onBlur={(v) => sett(x.materiale, v.target.value)} />
        {x.endret && <button title={t("Tilbake til materialets egen farge")} onClick={() => sett(x.materiale, null)}>↺</button>}
        <button title={t("Gi materialet denne fargen i hele prosjektet")} onClick={async () => { await sett(x.materiale, null); await kjor("settMaterialegenskaper", { navn: x.materiale, felt: { farge: x.farge } }); hent(); }}>{t("Alle")}</button></span></label>)}
  </>;
}

/** Bredde, høyde, brystning og slagretning på dører og vinduer kan endres etter plassering. */
function Aapningsmaal({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const dor = e.klasse === "IfcDoor";
  const [b, settB] = useState(String(Math.round((e.bredde || 0) * 1000)));
  const [h, settH] = useState(String(Math.round((e.hoyde || 0) * 1000)));
  const [br, settBr] = useState(String(Math.round(((e as any).brystning || 0) * 1000)));
  useEffect(() => { settB(String(Math.round((e.bredde || 0) * 1000))); settH(String(Math.round((e.hoyde || 0) * 1000))); settBr(String(Math.round(((e as any).brystning || 0) * 1000))); }, [e.id, e.bredde, e.hoyde]);
  // døren/vinduet bygges på nytt med ny id: velg den nye, så infoboksen blir stående
  const endre = async (felt: Record<string, unknown>) => { const r = await kjor("endreAapning", { id: e.id, ...felt }); if (r?.id) setTimeout(() => (window as any).__vaFlate?.settValgt([r.id]), 50); };
  const snu = async () => { const r = await kjor("snuAapning", { ids: [e.id], hva: "inn_ut" }); if (r?.ids?.[0]) setTimeout(() => (window as any).__vaFlate?.settValgt([r.ids[0]]), 50); };
  const send = (felt: string, v: string, gammel: number) => { const n = parseFloat(v); if (!isNaN(n) && Math.abs(n - gammel * 1000) > 0.5) endre({ [felt]: n / 1000 }); };
  const inn = (verdi: string, sett: (v: string) => void, felt: string, gammel: number) => imperialNaa() ? <Lengde verdi={gammel} sett={(v) => Math.abs(v - gammel) > 0.0005 && endre({ [felt]: v })} /> : <input type="number" value={verdi} onChange={(x) => sett(x.target.value)}
    onBlur={() => send(felt, verdi, gammel)} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} />;
  return <>
    <label><span>{t("Bredde")}</span>{inn(b, settB, "bredde", e.bredde || 0)}{!imperialNaa() && <i>mm</i>}</label>
    <label><span>{t("Høyde")}</span>{inn(h, settH, "hoyde", e.hoyde || 0)}{!imperialNaa() && <i>mm</i>}</label>
    {!dor && <label><span>{t("Brystning")}</span>{inn(br, settBr, "brystning", (e as any).brystning || 0)}{!imperialNaa() && <i>mm</i>}</label>}
    {dor && <div className="va-dorslag"><Dorslag slag={(e as any).slag || "SINGLE_SWING_LEFT"} sett={(v) => v !== (e as any).slag && endre({ slag: v })} />
      {!/SLIDING|ROLLINGUP/.test((e as any).slag || "") && <Felt tittel={t("Slår")}>{(e as any).slaar ? <div className="va-segment">
        {(["inn", "ut"] as const).map((v) => <button key={v} className={(e as any).slaar === v ? "på" : ""} onClick={() => (e as any).slaar !== v && snu()}>{v === "inn" ? t("Innover") : t("Utover")}</button>)}</div>
        : <button title={t("Bladet slår til den andre siden av veggen")} onClick={snu}>{t("Snu slagside")}</button>}</Felt>}</div>}
    {!/SLIDING|ROLLINGUP/.test((e as any).slag || "") && <label title={t("Viser døren eller vinduet åpent i 3D, render og snitt. 0° = lukket.")}><span>{t("Åpen i 3D")}</span><select value={String(Math.round((e as any).apen || 0))} onChange={(x) => endre({ apen: Number(x.target.value) })}>
      {[0, 15, 30, 45, 60, 90, ...(dor ? [120] : [])].map((g) => <option key={g} value={g}>{g ? `${g}°` : t("Lukket")}</option>)}</select></label>}
    <label className="va-hake" title={t("Foring i smygen, innvendig sålbenk og gerikt rundt (norsk montasje)")}><input type="checkbox" checked={(e as any).foring !== false} onChange={(x) => endre({ foring: x.target.checked })} />{t("Foring og gerikt")}</label>
    <label className="va-tf" title={t("Utvendige bord rundt døren/vinduet utenpå kledningen, med beslag over. Automatisk: 98 mm på yttervegger med trekledning.")}><span>{t("Utvendig omramming")}</span>
      <select value={(e as any).omramming == null ? "" : String(Math.round((e as any).omramming * 1000))} onChange={(x) => endre({ omramming: x.target.value === "" ? "" : Number(x.target.value) / 1000 })}>
        <option value="">{t("Automatisk")}</option><option value="0">{t("Ingen")}</option>{[48, 73, 98, 123, 148].map((v) => <option key={v} value={v}>21 × {v} mm</option>)}</select></label>
    {dor && <label><span>{t("Terskel")}</span><select value={String(Math.round(((e as any).terskel || 0) * 1000))} onChange={(x) => endre({ terskel: Number(x.target.value) / 1000 })}>
      <option value="0">{t("Ingen")}</option><option value="15">15 mm</option><option value="20">20 mm</option><option value="25">{t("25 mm (maks. trinnfri, TEK17 – skråskåret kant)")}</option><option value="40">40 mm</option></select></label>}
    {!dor && <label title={t("Sprosser i hver rute: ruter i bredden × ruter i høyden")}><span>{t("Sprosser")}</span><select value={(e as any).sprosser || ""} onChange={(x) => endre({ sprosser: x.target.value })}>
      <option value="">{t("Ingen")}</option>{["2x2", "2x3", "3x2", "3x3", "1x2", "2x1", "4x3"].map((x) => <option key={x} value={x}>{x.replace("x", " × ")}</option>)}</select></label>}
  </>;
}

/** Taket kan endres etter plassering: taktype, vinkel, tykkelse, utstikk og høyde for takfoten. Hjørnehåndtakene endrer omrisset. */
/** Høyder for alle deler: underkant og overkant over etasjen, og høyde der delen har det (vegg, søyle). */
function Hoydefelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [h, settH] = useState<any>(null); const [f, settF] = useState({ underkant: "", overkant: "", hoyde: "" });
  const mm0 = (v: number | null | undefined) => (v == null ? "" : String(Math.round(v * 1000)));
  const hent = () => window.vidde.motor("hoydeinfo", { id: e.id }).then((r: any) => { if (r.ok) { settH(r.result); settF({ underkant: mm0(r.result.underkant), overkant: mm0(r.result.overkant), hoyde: mm0(r.result.hoyde) }); } });
  useEffect(() => { hent(); }, [e.id, e.hoyde, (e as any).brystning]);
  if (!h?.kan || /IfcSpace|IfcAnnotation|IfcGeographicElement|IfcChimney|IfcOpeningElement$/.test(e.klasse) && !(e as any).utsparing) return null;
  if ((e as any).takrennedel) return null;
  const sett = async (k: "underkant" | "overkant" | "hoyde") => {
    const v = parseFloat(f[k]); if (isNaN(v) || f[k] === mm0(h[k])) return;
    const r = await kjor("settHoyder", { id: e.id, [k]: v / 1000 }); if (r?.id && r.id !== e.id) (window as any).__vaFlate?.settValgt([r.id]); hent();
  };
  const felt = (k: "underkant" | "overkant" | "hoyde", navn: string, av = false, tips = "") => imperialNaa() && !av
    ? <label title={tips}><span>{navn}</span><Lengde verdi={h[k]} sett={async (v) => { const r = await kjor("settHoyder", { id: e.id, [k]: v }); if (r?.id && r.id !== e.id) (window as any).__vaFlate?.settValgt([r.id]); hent(); }} /></label>
    : <label title={tips}><span>{navn}</span><input type="number" step="10" disabled={av} value={f[k]}
    onChange={(x) => settF({ ...f, [k]: x.target.value })} onBlur={() => sett(k)} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>mm</i></label>;
  return <>
    {felt("underkant", t("Underkant"), false, t("Over gulvet i etasjen ({0})", h.etasje || "–"))}
    {felt("overkant", t("Overkant"), false, t("Over gulvet i etasjen ({0})", h.etasje || "–"))}
    {felt("hoyde", e.klasse === "IfcSlab" || e.klasse === "IfcRoof" || e.klasse === "IfcCovering" ? t("Tykkelse") : t("Høyde"), !h.hoydeEndres, h.hoydeEndres ? "" : t("Styres av typen eller formen"))}
  </>;
}

/** Innstillinger for valgt del: alt som kan endres, ordnet i faner. */
function Elementinnstillinger({ e, kjor, lukk, typebeh }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any>; lukk: () => void; typebeh: (k: string) => void }) {
  const [fane, settFane] = useState<"geo" | "modell" | "egen">("geo");
  const tk: Record<string, string> = { IfcWall: "IfcWallType", IfcWallStandardCase: "IfcWallType", IfcSlab: "IfcSlabType", IfcRoof: "IfcRoofType" };
  return <div className="va-dialog-bak" onClick={lukk}>
    <div className="va-dialog va-elinnst" onClick={(x) => x.stopPropagation()}>
      <div className="va-typebeh-topp"><h3>{klasseNavn(e.klasse)}{e.navn ? ` – ${e.navn}` : ""}</h3>
        <div className="va-tbseg">{([["geo", t("Geometri og plassering")], ["modell", t("Modell og type")], ["egen", t("Egenskaper og IFC")]] as const).map(([k, n]) =>
          <button key={k} className={fane === k ? "aktiv" : ""} onClick={() => settFane(k)}>{n}</button>)}</div>
        <button className="va-lenke" onClick={lukk}>×</button></div>
      <div className="va-elinnst-kropp va-felt">
        {fane === "geo" && <>
          {!/IfcGeographicElement|IfcSpace|IfcAnnotation/.test(e.klasse) && <><h4>{t("Høyder")}</h4><Hoydefelt e={e} kjor={kjor} /></>}
          {e.klasse === "IfcRoof" && (e as any).tak && <><h4>{t("Tak")}</h4><Takfelt e={e} kjor={kjor} /></>}
          {e.klasse === "IfcStair" && (e as any).trapp && <><h4>{t("Trapp")}</h4><Trappfelt e={e} kjor={kjor} /></>}
          {e.klasse === "IfcRailing" && (e as any).rekkverk && <><h4>{t("Rekkverk")}</h4><Rekkverkfelt e={e} kjor={kjor} /></>}
          {(e.klasse === "IfcDoor" || e.klasse === "IfcWindow") && <><h4>{t("Mål og åpning")}</h4><Aapningsmaal e={e} kjor={kjor} /></>}
          {e.klasse === "IfcOpeningElement" && (e as any).utsparing && <Utsparingfelt e={e} kjor={kjor} />}
          {(e as any).takopplett && <Takoppletfelt e={e} kjor={kjor} />}
          {(e as any).bueradius && <Bueradius e={e} kjor={kjor} />}
          {e.klasse === "IfcSpace" && <Romfelt e={e} kjor={kjor} />}
          {/IfcSlab|IfcSpace|IfcCovering|IfcRoof/.test(e.klasse) && !(e as any).fall && <BuedeKanter id={e.id} kjor={kjor} />}
          {(e as any).glassfasade && <><h4>{t("Glassfasade")}</h4><Glassfasadefelt id={e.id} d={(e as any).glassfasade} kjor={kjor} /></>}
          {(e as any).fall && <><h4>{t("Fall mot sluk")}</h4><Fallfelt id={e.id} d={(e as any).fall} kjor={kjor} /></>}
          {(e as any).skall && <><h4>{t("Skall")}</h4><Skallfelt id={e.id} d={(e as any).skall} kjor={kjor} /></>}
          {(e as any).morph && <><h4>{t("Morph")}</h4><Morphfelt id={e.id} d={(e as any).morph} kjor={kjor} /></>}
          {(e as any).terreng && <><h4>{t("Høydepunkter")}</h4><Terrengpunktfelt data={(e as any).terreng} kjor={kjor} /></>}
          {(e as any).terrengflate && <><h4>{t("Terrengflate")}</h4><Terrengflatefelt id={e.id} d={(e as any).terrengflate} kjor={kjor} /></>}
          {(e as any).vegetasjon && <><h4>{t("Tre, busk eller hekk")}</h4><Vegetasjonfelt id={e.id} d={(e as any).vegetasjon} kjor={kjor} /></>}
        </>}
        {fane === "modell" && <>
          <Typebytte e={e} kjor={kjor} />
          {e.lag.length > 0 && <><h4>{t("Sjikt")}</h4>
            <LagSnitt lag={e.lag as any} bredde={360} hoyde={36} merk />
            {e.lag.map((l, i) => <div key={i}><span>{l.materiale}</span><b>{Math.round(l.tykkelse * 10000) / 10} mm</b></div>)}</>}
          {tk[e.klasse] && <div><span></span><button onClick={() => { lukk(); typebeh(tk[e.klasse]); }}>{t("Typer og sjikt …")}</button></div>}
        </>}
        {fane === "egen" && <Egenskapsvisning e={e} kjor={kjor} />}
      </div>
      <div className="va-dialog-knapper"><button className="hoved" onClick={lukk}>{t("Ferdig")}</button></div>
    </div>
  </div>;
}

/** Høydepunktene i terrenget: endre x, y og kote, legg til og fjern. Flater, trær og busker følger terrenget. */
function Terrengpunktfelt({ data, kjor }: { data: { punkter: number[][]; tykkelse: number }; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const [pk, settPk] = useState(() => data.punkter.map((p) => p.map((v) => String(Math.round(v * 1000)))));
  const lagre = async (l: string[][]) => { await kjor("settTerrengpunkter", { punkter: l.map((p) => p.map((v) => (parseFloat(v) || 0) / 1000)) }); };
  return <>
    <table className="va-etasjetabell"><thead><tr><th>#</th><th>X (mm)</th><th>Y (mm)</th><th>{t("Kote")} (mm)</th><th></th></tr></thead><tbody>
      {pk.map((p, i) => <tr key={i}><td>{i + 1}</td>{p.map((v, j) => <td key={j}><input type="number" step="10" value={v} onChange={(e) => { const l = pk.map((q) => [...q]); l[i][j] = e.target.value; settPk(l); }} onBlur={() => lagre(pk)} /></td>)}
        <td><button className="va-lenke" onClick={() => { const l = pk.filter((_, j) => j !== i); settPk(l); void lagre(l); }}>×</button></td></tr>)}
    </tbody></table>
    <div><span></span><button onClick={() => { const l = [...pk, ["0", "0", "0"]]; settPk(l); }}>+ {t("Høydepunkt")}</button></div>
    <p className="va-tom">{t("Endringer bygger terrenget på nytt. Terrengflater og vegetasjon følger med; planerte flater ligger i ro.")}</p>
  </>;
}
function EgneEgenskaper({ id, kjor }: { id: string; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const [l, settL] = useState<any[]>([]);
  const hent = () => window.vidde.motor("egneEgenskaper", { id }).then((r) => { if (r.ok) settL((r.result as any).egenskaper || []); });
  useEffect(() => { hent(); }, [id]);
  if (!l.length) return null;
  const sett = async (x: any, v: any) => { await kjor("settEgenEgenskap", { ids: [id], gruppe: x.gruppe, navn: x.navn, verdi: v }); hent(); };
  const grupper = [...new Set(l.map((x) => x.gruppe))];
  return <>{grupper.map((g) => <div key={g}><h4>{g}</h4>
    {l.filter((x) => x.gruppe === g).map((x) => <div key={x.navn} title={x.beskrivelse || ""}><span>{x.navn}</span>
      {x.type === "formel" ? <b title={x.feil ? t(x.feil) : x.formel} style={{ color: x.feil ? "#f59e0b" : undefined }}>{x.feil ? "–" : String(x.verdi).replace(".", ",")}</b>
        : x.type === "janei" ? <input type="checkbox" checked={!!x.verdi} onChange={(e) => sett(x, e.target.checked)} />
        : x.type === "liste" ? <select value={x.verdi ?? ""} onChange={(e) => sett(x, e.target.value || null)}><option value="">–</option>{x.valg.map((v: string) => <option key={v}>{v}</option>)}</select>
        : <input defaultValue={x.verdi ?? ""} key={id + x.navn + String(x.verdi)} onBlur={(e) => { if (e.target.value !== String(x.verdi ?? "")) sett(x, e.target.value); }} onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} />}
    </div>)}</div>)}</>;
}
function Skraaveggfelt({ id, d, kjor }: { id: string; d: { tykkelse: number; hoyde: number; vinkel: number; vinkel2: number; dobbel: boolean }; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const vfelt = (k: "vinkel" | "vinkel2", navn: string) => <div><span>{navn}</span><input type="number" step={1} min={-45} max={45} defaultValue={d[k]} key={id + k + d[k]} style={{ width: 60 }}
    onBlur={(e) => { const v = Number(e.target.value); if (v !== d[k]) kjor("endreSkraaVegg", { id, [k]: v }); }} onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} /><i>°</i></div>;
  return <>
    <div><span>{t("Tykkelse ved foten")}</span><Lengde vedSlipp verdi={d.tykkelse} sett={(v) => v > 0 && kjor("endreSkraaVegg", { id, tykkelse: v })} /></div>
    <div><span>{t("Høyde")}</span><Lengde vedSlipp verdi={d.hoyde} sett={(v) => v > 0 && kjor("endreSkraaVegg", { id, hoyde: v })} /></div>
    {vfelt("vinkel", d.dobbel ? t("Venstre side") : t("Vinkel"))}
    {d.dobbel && vfelt("vinkel2", t("Høyre side"))}
  </>;
}
function Glassfasadefelt({ id, d, kjor }: { id: string; d: { hoyde: number; rute: number; felt: number; losholter: number[]; profil: number; dybde: number; paneler: Record<string, string> }; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const sett = async (a: Record<string, unknown>) => { const r = await kjor("endreGlassfasade", { id, ...a }); if (r?.id) (window as any).__vaFlate?.settValgt([r.id]); };
  const [lh, settLh] = useState(d.losholter.map((z) => Math.round(z * 1000)).join(", "));
  useEffect(() => settLh(d.losholter.map((z) => Math.round(z * 1000)).join(", ")), [id, JSON.stringify(d.losholter)]);
  const rader = [0, ...d.losholter, d.hoyde]; const W = 220, Hs = 120; const kx = W / d.felt, ky = Hs / d.hoyde;
  const neste = (art: string, j: number) => art === "glass" ? "tett" : art === "tett" && j === 0 ? "dor" : "glass";
  return <>
    <div><span>{t("Feltbredde")}</span><Lengde vedSlipp verdi={d.rute} sett={(v) => v > 0 && sett({ rute: v })} /></div>
    <div title={t("Høyder over foten, skilt med komma (mm)")}><span>{t("Losholter")}</span><input value={lh} onChange={(e) => settLh(e.target.value)} onBlur={() => { const l = lh.split(/[,;\s]+/).map((x) => parseFloat(x) / 1000).filter((x) => x > 0); sett({ losholter: l }); }} onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} /></div>
    <div><span>{t("Profilbredde")}</span><Lengde vedSlipp verdi={d.profil} sett={(v) => v > 0 && sett({ profil: v })} /></div>
    <div><span>{t("Profildybde")}</span><Lengde vedSlipp verdi={d.dybde} sett={(v) => v > 0 && sett({ dybde: v })} /></div>
    <div className="va-gfrute"><span>{t("Felt (klikk for å bytte)")}</span>
      <svg viewBox={`-2 -2 ${W + 4} ${Hs + 4}`} width={W} height={Hs}>
        {Array.from({ length: d.felt }).flatMap((_, i) => rader.slice(0, -1).map((z0, j) => {
          const art = d.paneler[`${i},${j}`] || "glass"; const z1 = rader[j + 1];
          return <rect key={`${i},${j}`} x={i * kx + 1} y={Hs - z1 * ky + 1} width={kx - 2} height={(z1 - z0) * ky - 2} rx={1.5}
            fill={art === "glass" ? "#9cc7e8" : art === "tett" ? "#5c616b" : "#c9a36a"} stroke="#1b1e2b" strokeWidth={0.8} style={{ cursor: "pointer" }}
            onClick={() => sett({ panel: [`${i},${j}`, neste(art, j)] })}><title>{t(art === "glass" ? "Glass" : art === "tett" ? "Tett felt" : "Dør")}</title></rect>;
        }))}
      </svg></div>
    <small className="va-tom">{t("Glass → tett felt → dør (nederste rad) → glass")}</small>
  </>;
}
function BuedeKanter({ id, kjor }: { id: string; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const [buer, settBuer] = useState<{ radius: number }[]>([]);
  useEffect(() => { let av = false; window.vidde.motor("buedeKanter", { id }).then((r) => { if (!av && r.ok) settBuer(r.result as any); }); return () => { av = true; }; }, [id]);
  if (!buer.length) return null;
  return <>
    <h4>{t("Buede kanter")}</h4>
    {buer.map((b, i) => <div key={i} title={t("Endepunktene står fast; buen bøyer samme vei")}><span>{t("Radius bue {0}", i + 1)}</span><Lengde vedSlipp verdi={b.radius} sett={async (v) => { const r = await kjor("endreKantradius", { id, nr: i, radius: v }); if (r) { const n = await window.vidde.motor("buedeKanter", { id }); if (n.ok) settBuer(n.result as any); } }} /></div>)}
  </>;
}
function Fallfelt({ id, d, kjor }: { id: string; d: { fallDusj: number; fallRom: number; maks: number; dusj: any }; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const sett = async (a: Record<string, unknown>) => { const r = await kjor("endreFall", { id, ...a }); if (r?.id) (window as any).__vaFlate?.settValgt([r.id]); };
  return <>
    {d.dusj && <div><span>{t("Fall i dusj")}</span><select value={Math.round(1 / d.fallDusj)} onChange={(e) => sett({ fallDusj: 1 / Number(e.target.value) })}>{[20, 25, 30, 40, 50].map((n) => <option key={n} value={n}>1:{n}</option>)}</select></div>}
    <div><span>{t("Fall i rommet")}</span><select value={Math.round(1 / d.fallRom)} onChange={(e) => sett({ fallRom: 1 / Number(e.target.value) })}>{[40, 50, 60, 80, 100].map((n) => <option key={n} value={n}>1:{n}</option>)}</select></div>
    <div><span>{t("Høydeforskjell")}</span><b>{visLengde(d.maks)} {imperialNaa() ? "" : "mm"}</b></div>
  </>;
}
function Veggendefelt({ id, d, kjor }: { id: string; d: { start: string; slutt: string; vinkelStart: number; vinkelSlutt: number; koblet: string[] }; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const rad = (ende: "start" | "slutt") => {
    const koblet = d.koblet.includes(ende === "start" ? "ATSTART" : "ATEND");
    const form = ende === "start" ? d.start : d.slutt; const v = ende === "start" ? d.vinkelStart : d.vinkelSlutt;
    return <div key={ende} title={koblet ? t("Enden er koblet til en annen vegg") : ""}><span>{ende === "start" ? t("Veggende start") : t("Veggende slutt")}</span>
      <select disabled={koblet} value={koblet ? "rett" : form} onChange={(x) => kjor("veggende", { ids: [id], ende, form: x.target.value, vinkel: v })}>
        <option value="rett">{t("Rett")}</option><option value="rund">{t("Rund")}</option><option value="skra">{t("Skrå")}</option></select>
      {form === "skra" && !koblet && <><input type="number" step="5" min={5} max={75} defaultValue={v} style={{ width: 54 }} onBlur={(x) => { const n = parseFloat(x.target.value); if (n && n !== v) kjor("veggende", { ids: [id], ende, form: "skra", vinkel: n }); }} /><i>°</i></>}
    </div>;
  };
  return <>{rad("start")}{rad("slutt")}</>;
}
function Skallfelt({ id, d, kjor }: { id: string; d: { pil: number; tykkelse: number; fot: number; materiale: string }; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const sett = async (a: Record<string, unknown>) => { const r = await kjor("endreSkall", { id, ...a }); if (r?.id) (window as any).__vaFlate?.settValgt([r.id]); };
  return <>
    <div><span>{t("Pilhøyde")}</span><Lengde vedSlipp verdi={d.pil} sett={(v) => sett({ pil: v })} /></div>
    <div><span>{t("Tykkelse")}</span><Lengde vedSlipp verdi={d.tykkelse} sett={(v) => sett({ tykkelse: v })} /></div>
    <div><span>{t("Fot over etasjen")}</span><Lengde vedSlipp verdi={d.fot} sett={(v) => sett({ fot: v })} /></div>
    <div><span>{t("Materiale")}</span><select value={d.materiale || "betong"} onChange={(e) => sett({ materiale: e.target.value })}>{MORPHMAT.map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></div>
  </>;
}
function Morphfelt({ id, d, kjor }: { id: string; d: { materiale: string; fri: boolean; omriss?: number[][]; hoyde?: number; hjorner?: number[] | null }; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const n = d.omriss?.length || 0;
  const hj = d.hjorner && d.hjorner.length === n ? d.hjorner : Array(n).fill(Number(d.hoyde) || 1);
  const settHj = (i: number, v: number) => { const ny = [...hj]; ny[i] = v; kjor("endreMorph", { id, hjorner: ny }); };
  return <>
    <div><span>{t("Materiale")}</span><select value={d.materiale || "betong"} onChange={(e) => kjor("endreMorph", { id, materiale: e.target.value })}>{MORPHMAT.map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></div>
    {!d.fri && n >= 3 && n <= 24 && <>
      <div title={t("Høyden på toppflaten i hvert hjørne – gir skrå eller vridde toppflater")}><span>{t("Hjørnehøyder")}</span>{d.hjorner ? <button onClick={() => kjor("endreMorph", { id, hjorner: [] })}>{t("Flat topp")}</button> : <small>{t("flat")}</small>}</div>
      {hj.map((h, i) => <div key={i}><span>{t("Hjørne {0}", i + 1)}</span><Lengde vedSlipp verdi={h} sett={(v) => v > 0 && settHj(i, v)} /></div>)}
    </>}
    {d.fri ? <p className="va-tom">{t("Fri form (gjort om fra en annen del). Flytt, roter og speil den med de vanlige verktøyene.")}</p>
      : <p className="va-tom">{t("Endre høyde og underkant under Høyder over. Formen bygges på nytt.")}</p>}
  </>;
}
function Terrengflatefelt({ id, d, kjor }: { id: string; d: { art: string; planert: string; areal: number }; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const [h, settH] = useState(d.planert ? String(Math.round(parseFloat(d.planert) * 1000)) : "");
  return <>
    <div><span>{t("Type")}</span><select value={d.art} onChange={(e) => kjor("endreTerrengflate", { id, art: e.target.value })}>{FLATETYPER.map((x) => <option key={x.p.art} value={x.p.art}>{t(x.navn)}</option>)}</select></div>
    <div><span>{t("Planert (flat)")}</span><input type="checkbox" checked={!!d.planert} onChange={(e) => kjor("endreTerrengflate", { id, planert: e.target.checked, hoyde: (parseFloat(h) || 0) / 1000 })} /></div>
    {!!d.planert && imperialNaa() && <div><span>{t("Kote")}</span><Lengde verdi={parseFloat(d.planert) || 0} sett={(v) => kjor("endreTerrengflate", { id, planert: true, hoyde: v })} /></div>}
    {!!d.planert && !imperialNaa() && <div><span>{t("Kote")}</span><input type="number" step="10" value={h} onChange={(e) => settH(e.target.value)} onBlur={() => kjor("endreTerrengflate", { id, planert: true, hoyde: (parseFloat(h) || 0) / 1000 })} /><i>mm</i></div>}
    <div><span>{t("Areal")}</span><b>{(d.areal || 0).toFixed(1).replace(".", ",")} m²</b></div>
  </>;
}
function Vegetasjonfelt({ id, d, kjor }: { id: string; d: { art: string; hoyde: number; krone: number }; kjor: (c: string, a?: unknown) => Promise<any> }) {
  const [h, settH] = useState(String(d.hoyde ?? "")); const [k, settK] = useState(String(d.krone ?? ""));
  return <>
    <div><span>{t("Type")}</span><select value={d.art} onChange={(e) => kjor("endreVegetasjon", { id, art: e.target.value })}>{VEGTYPER.map((x) => <option key={x.p.art} value={x.p.art}>{t(x.navn)}</option>)}</select></div>
    <div><span>{t("Høyde")}</span><input type="number" step="0.5" value={h} onChange={(e) => settH(e.target.value)} onBlur={() => kjor("endreVegetasjon", { id, hoyde: parseFloat(h) || null })} /><i>m</i></div>
    <div><span>{d.art === "hekk" ? t("Bredde") : t("Kronediameter")}</span><input type="number" step="0.5" value={k} onChange={(e) => settK(e.target.value)} onBlur={() => kjor("endreVegetasjon", { id, krone: parseFloat(k) || null })} /><i>m</i></div>
  </>;
}

/** Typer og sjikt: lag, endre, dupliser og slett egne typer for vegger, dekker og tak. Endringer slår gjennom på alle
 * deler av typen. Materialene velges fra materialbiblioteket (med farge og egenskaper til mengder og energi). */
const TB_KLASSER: [string, string][] = [["IfcWallType", "Vegger"], ["IfcSlabType", "Dekker"], ["IfcRoofType", "Tak"], ["IfcDoorType", "Dører"], ["IfcWindowType", "Vinduer"], ["IfcColumnType", "Søyler"]];
function Typebehandler(props: { klasse: string; settKlasse: (k: string) => void; typer: TypeInfo[]; motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; lukk: () => void; startId?: string | null; startNy?: boolean }) {
  if (["IfcDoorType", "IfcWindowType", "IfcColumnType"].includes(props.klasse)) return <ParamTypebehandler {...props} />;
  return <SjiktTypebehandler {...props} />;
}
/** Egne typer for dører, vinduer og søyler: mål, slagretning, ute/inne, tverrsnitt og materiale. Endringer oppdaterer alle delene av typen. */
function ParamTypebehandler({ klasse, settKlasse, motor, kjor, lukk, startId }: { klasse: string; settKlasse: (k: string) => void; typer: TypeInfo[]; motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; lukk: () => void; startId?: string | null; startNy?: boolean }) {
  type P = { id?: string; navn: string; gruppe: string; bredde: string; hoyde: string; brystning: string; slag: string; ute: boolean; form: string; dybde: string; materiale: string; brukt?: number };
  const [liste, settListe] = useState<any[]>([]);
  const [valgtId, settValgtId] = useState<string | null>(null);
  const [u, settU] = useState<P | null>(null);
  const [ny, settNy] = useState(false);
  const last = async (velg?: string | null) => { const r = await motor("paramtyper", { klasse }); settListe(r.typer || []); const v = velg !== undefined ? velg : ((startId && (r.typer || []).some((y: any) => y.id === startId)) ? startId : (r.typer?.[0]?.id ?? null)); settValgtId(v); };
  useEffect(() => { void last(); settNy(false); }, [klasse]);
  const mmS = (v: any) => (v == null || v === "" ? "" : String(Math.round(Number(v) * 1000)));
  useEffect(() => {
    if (ny) return; const x = liste.find((y) => y.id === valgtId);
    settU(x ? { id: x.id, navn: x.navn, gruppe: x.gruppe, bredde: mmS(x.bredde), hoyde: mmS(x.hoyde), brystning: mmS(x.brystning), slag: x.slag || "SINGLE_SWING_LEFT", ute: x.ute !== false, form: x.form || "rektangel", dybde: mmS(x.dybde), materiale: x.materiale || "betong", brukt: x.brukt } : null);
  }, [valgtId, liste, ny]);
  const verdier = (x: P) => ({ bredde: (parseFloat(x.bredde) || 0) / 1000, hoyde: (parseFloat(x.hoyde) || 0) / 1000, brystning: x.brystning === "" ? null : (parseFloat(x.brystning) || 0) / 1000, slag: x.slag, ute: x.ute, form: x.form, dybde: (parseFloat(x.dybde) || 0) / 1000, materiale: x.materiale });
  const lagre = async () => {
    if (!u) return;
    if (ny) { const r = await kjor("nyParamtype", { klasse, navn: u.navn, gruppe: u.gruppe || "Egne typer", verdier: verdier(u) }); if (r?.id) { settNy(false); await last(r.id); } }
    else if (u.id) { const r = await kjor("endreParamtype", { id: u.id, navn: u.navn, gruppe: u.gruppe, verdier: verdier(u) }); if (r) await last(u.id); }
  };
  const dorvindu = klasse !== "IfcColumnType";
  const forhand = u && (dorvindu
    ? { id: "f", klasse, navn: u.navn, tykkelse: null, bilde: klasse === "IfcDoorType" ? { art: "dor", slag: u.slag } : { art: "vindu" }, bredde: (parseFloat(u.bredde) || 0) / 1000, hoyde: (parseFloat(u.hoyde) || 0) / 1000, slag: u.slag } as any
    : { id: "f", klasse, navn: u.navn, tykkelse: null, bilde: { art: "soyle", form: u.form, mat: u.materiale } } as any);
  return <div className="va-dialog-bak" onClick={lukk}>
    <div className="va-dialog va-typebeh" onClick={(e) => e.stopPropagation()}>
      <div className="va-typebeh-topp"><h3>{t("Typer og sjikt")}</h3>
        <div className="va-tbseg">{TB_KLASSER.map(([k, n]) => <button key={k} className={k === klasse ? "aktiv" : ""} onClick={() => settKlasse(k)}>{t(n)}</button>)}</div>
        <button className="va-lenke" onClick={lukk}>×</button></div>
      <div className="va-typebeh-kropp">
        <div className="va-typebeh-liste">
          {liste.map((x) => <button key={x.id} className={x.id === valgtId && !ny ? "på" : ""} onClick={() => { settNy(false); settValgtId(x.id); }}>
            <TypeBilde ti={{ id: x.id, klasse, navn: x.navn, tykkelse: null, bilde: dorvindu ? (klasse === "IfcDoorType" ? { art: "dor", slag: x.slag } : { art: "vindu" }) : { art: "soyle", form: x.form, mat: x.materiale }, bredde: x.bredde, hoyde: x.hoyde, slag: x.slag } as any} bredde={40} hoyde={30} />
            <span>{x.navn}<small>{x.bredde ? `${mmS(x.bredde)}${x.hoyde ? " × " + mmS(x.hoyde) : x.dybde ? " × " + mmS(x.dybde) : ""}` : ""}{x.brukt ? ` · ${t("brukt {0}", x.brukt)}` : ""}</small></span></button>)}
          {!liste.length && <p className="va-tom">{t("Ingen typer ennå")}</p>}
        </div>
        <div className="va-typebeh-redig">
          {u ? <>
            <label>{t("Navn")}<input value={u.navn} onChange={(e) => settU({ ...u, navn: e.target.value })} /></label>
            <label>{t("Gruppe")}<input value={u.gruppe} placeholder={t("Egne typer")} onChange={(e) => settU({ ...u, gruppe: e.target.value })} /></label>
            {forhand && <div className="va-typebeh-forh"><TypeBilde ti={forhand} bredde={120} hoyde={90} /></div>}
            {dorvindu ? <>
              <label>{t("Bredde")} (mm)<input type="number" step="10" value={u.bredde} onChange={(e) => settU({ ...u, bredde: e.target.value })} /></label>
              <label>{t("Høyde")} (mm)<input type="number" step="10" value={u.hoyde} onChange={(e) => settU({ ...u, hoyde: e.target.value })} /></label>
              {klasse === "IfcWindowType" && <label>{t("Brystning")} (mm)<input type="number" step="10" value={u.brystning} onChange={(e) => settU({ ...u, brystning: e.target.value })} /></label>}
              {klasse === "IfcDoorType" && <label>{t("Slagretning")}<select value={u.slag} onChange={(e) => settU({ ...u, slag: e.target.value })}>
                {[["SINGLE_SWING_LEFT", "Venstre"], ["SINGLE_SWING_RIGHT", "Høyre"], ["DOUBLE_DOOR_SINGLE_SWING", "Dobbel"], ["SLIDING_TO_LEFT", "Skyvedør mot venstre"], ["SLIDING_TO_RIGHT", "Skyvedør mot høyre"], ["DOUBLE_DOOR_SLIDING", "Dobbel skyvedør"]].map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></label>}
              <label className="va-avkryss"><input type="checkbox" checked={u.ute} onChange={(e) => settU({ ...u, ute: e.target.checked })} />{klasse === "IfcDoorType" ? t("Ytterdør") : t("I yttervegg")}</label>
            </> : <>
              <label>{t("Form")}<select value={u.form} onChange={(e) => settU({ ...u, form: e.target.value })}><option value="rektangel">{t("Rektangulær")}</option><option value="rund">{t("Rund")}</option></select></label>
              <label>{u.form === "rund" ? t("Diameter") : t("Bredde")} (mm)<input type="number" step="10" value={u.bredde} onChange={(e) => settU({ ...u, bredde: e.target.value })} /></label>
              {u.form !== "rund" && <label>{t("Dybde")} (mm)<input type="number" step="10" value={u.dybde} onChange={(e) => settU({ ...u, dybde: e.target.value })} /></label>}
              <label>{t("Materiale")}<select value={u.materiale} onChange={(e) => settU({ ...u, materiale: e.target.value })}><option value="betong">{t("Betong")}</option><option value="stål">{t("Stål")}</option><option value="tre">{t("Tre")}</option></select></label>
            </>}
            {!ny && (u.brukt || 0) > 0 && <p className="va-dempet"><small>{t("Endringer gjelder alle {0} deler av typen.", u.brukt || 0)}</small></p>}
            {!dorvindu && <p className="va-dempet"><small>{t("Egne søyletyper ligger øverst i typevelgeren i Søyle-verktøyet.")}</small></p>}
          </> : <p className="va-tom">{t("Velg en type til venstre, eller lag en ny.")}</p>}
        </div>
      </div>
      <div className="va-dialog-knapper">
        <button onClick={() => { settNy(true); settU({ navn: "", gruppe: "Egne typer", bredde: dorvindu ? (klasse === "IfcDoorType" ? "1000" : "1200") : "200", hoyde: klasse === "IfcDoorType" ? "2100" : "1200", brystning: "900", slag: "SINGLE_SWING_LEFT", ute: true, form: "rektangel", dybde: "200", materiale: "betong" }); }}>+ {t("Ny type")}</button>
        {u?.id && !ny && <button onClick={async () => { const r = await kjor("dupliserParamtype", { id: u.id }); if (r?.id) await last(r.id); }}>{t("Dupliser")}</button>}
        {u?.id && !ny && <button disabled={(u.brukt || 0) > 0} title={(u.brukt || 0) > 0 ? t("Typen er i bruk") : ""} onClick={async () => { const r = await kjor("slettParamtype", { id: u.id }); if (r) await last(); }}>{t("Slett")}</button>}
        <span className="va-fyll" />
        <button onClick={lukk}>{t("Lukk")}</button>
        <button className="hoved" disabled={!u || !u.navn.trim()} onClick={lagre}>{ny ? t("Opprett") : t("Lagre")}</button>
      </div>
    </div>
  </div>;
}
function SjiktTypebehandler({ klasse, settKlasse, typer, motor, kjor, lukk, startId }: { klasse: string; settKlasse: (k: string) => void; typer: TypeInfo[]; motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; lukk: () => void; startId?: string | null; startNy?: boolean }) {
  const liste = typer.filter((x) => x.klasse === klasse);
  const [valgtId, settValgtId] = useState<string | null>((startId && liste.some((x) => x.id === startId) ? startId : null) || liste[0]?.id || null);
  const [utkast, settUtkast] = useState<{ navn: string; gruppe: string; lag: { materiale: string; tykkelse: string; farge?: number[] | null }[] } | null>(null);
  const [mats, settMats] = useState<{ navn: string; farge?: number[]; kategori?: string }[]>([]);
  const [ny, settNy] = useState(false);
  useEffect(() => { motor("materialer").then((r: any) => settMats((r.materialer || []).map((m: any) => ({ navn: m.navn, farge: m.farge, kategori: m.kategori })))).catch(() => {}); }, [motor]);
  const valgt = liste.find((x) => x.id === valgtId);
  useEffect(() => {
    if (ny) return;
    if (valgt) settUtkast({ navn: valgt.navn, gruppe: valgt.gruppe || "", lag: (valgt.lag || []).map((l) => ({ materiale: l.materiale, tykkelse: String(Math.round(l.tykkelse * 10000) / 10), farge: l.farge })) });
    else settUtkast(null);
  }, [valgtId, klasse, JSON.stringify(valgt?.lag), ny]);
  const farge = (n: string) => mats.find((m) => m.navn === n)?.farge || null;
  const lagForh = (utkast?.lag || []).map((l) => ({ materiale: l.materiale, tykkelse: (parseFloat(l.tykkelse) || 0) / 1000, farge: l.farge || farge(l.materiale) }));
  const sum = lagForh.reduce((a, b) => a + b.tykkelse, 0);
  const endreLag = (i: number, f: Partial<{ materiale: string; tykkelse: string }>) => utkast && settUtkast({ ...utkast, lag: utkast.lag.map((l, j) => (j === i ? { ...l, ...f, ...(f.materiale ? { farge: farge(f.materiale) } : {}) } : l)) });
  const flytt = (i: number, d: number) => { if (!utkast) return; const l = [...utkast.lag]; const j = i + d; if (j < 0 || j >= l.length) return; [l[i], l[j]] = [l[j], l[i]]; settUtkast({ ...utkast, lag: l }); };
  const lagre = async () => {
    if (!utkast) return; const lag = utkast.lag.map((l) => ({ materiale: l.materiale, tykkelse: (parseFloat(l.tykkelse) || 0) / 1000 }));
    if (ny) { const r = await kjor("nyType", { klasse, navn: utkast.navn, gruppe: utkast.gruppe || "Egne typer", lag }); if (r?.id) { settNy(false); settValgtId(r.id); } }
    else if (valgt) await kjor("endreType", { id: valgt.id, navn: utkast.navn, gruppe: utkast.gruppe, lag });
  };
  const navnKl: Record<string, string> = { IfcWallType: t("Vegger"), IfcSlabType: t("Dekker"), IfcRoofType: t("Tak") };
  const innside = klasse === "IfcWallType" ? [t("Utside"), t("Innside")] : [t("Overside"), t("Underside")];
  return <div className="va-dialog-bak" onClick={lukk}>
    <div className="va-dialog va-typebeh" onClick={(e) => e.stopPropagation()}>
      <div className="va-typebeh-topp"><h3>{t("Typer og sjikt")}</h3>
        <div className="va-tbseg">{TB_KLASSER.map(([k, n]) => <button key={k} className={k === klasse ? "aktiv" : ""} onClick={() => { settNy(false); settKlasse(k); settValgtId(typer.find((x) => x.klasse === k)?.id || null); }}>{navnKl[k] || t(n)}</button>)}</div>
        <button className="va-lenke" onClick={lukk}>×</button></div>
      <div className="va-typebeh-kropp">
        <div className="va-typebeh-liste">
          {liste.map((x) => <button key={x.id} className={x.id === valgtId && !ny ? "på" : ""} onClick={() => { settNy(false); settValgtId(x.id); }}>
            <TypeBilde ti={x} bredde={70} hoyde={22} /><span>{x.navn}<small>{x.tykkelse ? `${Math.round(x.tykkelse * 1000)} mm` : ""}{x.brukt ? ` · ${t("brukt {0}", x.brukt)}` : ""}</small></span></button>)}
          {!liste.length && <p className="va-tom">{t("Ingen typer ennå")}</p>}
        </div>
        <div className="va-typebeh-redig">
          {utkast ? <>
            <label>{t("Navn")}<input value={utkast.navn} onChange={(e) => settUtkast({ ...utkast, navn: e.target.value })} /></label>
            <label>{t("Gruppe")}<input value={utkast.gruppe} placeholder={t("Egne typer")} onChange={(e) => settUtkast({ ...utkast, gruppe: e.target.value })} /></label>
            <div className="va-typebeh-forh"><span>{innside[0]}</span><LagSnitt lag={lagForh} bredde={420} hoyde={48} merk /><span>{innside[1]}</span></div>
            <p className="va-dempet"><small>{t("Total tykkelse {0} mm · {1} sjikt", Math.round(sum * 10000) / 10, lagForh.length)}</small></p>
            <div className="va-typebeh-lag">
              {utkast.lag.map((l, i) => <div key={i} className="va-typebeh-rad">
                <span className="va-farge" style={{ background: l.farge || farge(l.materiale) ? `rgb(${(l.farge || farge(l.materiale))!.map((x) => Math.round(x * 255)).join(",")})` : "#ccc" }} />
                <input list="va-matliste" value={l.materiale} placeholder={t("Materiale")} onChange={(e) => endreLag(i, { materiale: e.target.value })} />
                <Mm steg={0.5} verdi={l.tykkelse} sett={(v) => endreLag(i, { tykkelse: String(v) })} />
                <button title={t("Flytt opp")} onClick={() => flytt(i, -1)}>↑</button><button title={t("Flytt ned")} onClick={() => flytt(i, 1)}>↓</button>
                <button title={t("Fjern sjiktet")} onClick={() => settUtkast({ ...utkast, lag: utkast.lag.filter((_, j) => j !== i) })}>×</button>
              </div>)}
              <datalist id="va-matliste">{mats.map((m) => <option key={m.navn} value={m.navn} />)}</datalist>
              <button className="va-lenke" onClick={() => settUtkast({ ...utkast, lag: [...utkast.lag, { materiale: "", tykkelse: "" }] })}>+ {t("Legg til sjikt")}</button>
            </div>
            {valgt && !ny && (valgt.brukt || 0) > 0 && <p className="va-dempet"><small>{t("Endringer gjelder alle {0} deler av typen. Veggene og dekkene bygges på nytt.", valgt.brukt || 0)}</small></p>}
          </> : <p className="va-tom">{t("Velg en type til venstre, eller lag en ny.")}</p>}
        </div>
      </div>
      <div className="va-dialog-knapper">
        <button onClick={() => { settNy(true); settUtkast({ navn: "", gruppe: "Egne typer", lag: [{ materiale: "", tykkelse: "" }] }); }}>+ {t("Ny type")}</button>
        {valgt && !ny && <button onClick={async () => { const r = await kjor("dupliserType", { id: valgt.id }); if (r?.id) settValgtId(r.id); }}>{t("Dupliser")}</button>}
        {valgt && !ny && <button disabled={(valgt.brukt || 0) > 0} title={(valgt.brukt || 0) > 0 ? t("Typen er i bruk") : ""} onClick={async () => { const r = await kjor("slettType", { id: valgt.id }); if (r) settValgtId(null); }}>{t("Slett")}</button>}
        <span style={{ flex: 1 }} />
        <button onClick={lukk}>{t("Lukk")}</button>
        <button className="hoved" disabled={!utkast || !utkast.navn.trim() || !lagForh.some((l) => l.tykkelse > 0)} onClick={lagre}>{ny ? t("Opprett") : t("Lagre")}</button>
      </div>
    </div>
  </div>;
}

/** Typevelger for verktøy med ferdige typer (tak, glassfasade, trapp, rekkverk), med forhåndsbilder; tak får også egne typer fra prosjektet. */
function Verktoytype({ verktoy, vt, ekstra = [], verdi, sett, onBehandle }: { verktoy: string; vt: Record<string, any[]>; ekstra?: TypeInfo[]; verdi: string; sett: (ti: TypeInfo) => void; onBehandle?: () => void }) {
  const liste: TypeInfo[] = [...ekstra.map((x) => ({ ...x, gruppe: x.gruppe || t("Egne typer") })), ...(vt[verktoy] || []).map((x: any) => ({ id: "vt:" + verktoy + ":" + x.navn, klasse: "", navn: x.navn, tykkelse: x.tykkelse ?? null, gruppe: x.gruppe, lag: x.lag, bilde: x.bilde, p: x.p }))];
  const valgt = liste.find((x) => x.id === verdi || x.navn === verdi);
  return <Typevelger typer={liste} verdi={valgt?.id || ""} sett={(_, ti) => ti && sett(ti)} onBehandle={onBehandle} />;
}

/** Sol- og skyggestudie: solen etter dato, klokkeslett og tomtas posisjon; skyggediagram som bilder (vanlig i byggesaker). */
function Solpanel({ motor, kjor, flate, lukk, melding }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; flate: () => any; lukk: () => void; melding: (m: string) => void }) {
  const idag = new Date(); const [dato, settDato] = useState(`${idag.getFullYear()}-06-23`);
  const [kl, settKl] = useState(15); const [pos, settPos] = useState({ b: "59.91", l: "10.75", nord: 0 });
  const [tider, settTider] = useState("09 12 15 18");
  useEffect(() => { motor("prosjektinfo").then((p: any) => settPos({ b: p.breddegrad != null ? String(p.breddegrad) : "59.91", l: p.lengdegrad != null ? String(p.lengdegrad) : "10.75", nord: Number(p.nordvinkel) || 0 })).catch(() => {}); }, [motor]);
  const tidspunkt = (timer: number) => { const [y, m, d] = dato.split("-").map(Number); return new Date(y, (m || 1) - 1, d || 1, Math.floor(timer), Math.round((timer % 1) * 60)); };
  const sp = solposisjon(tidspunkt(kl), parseFloat(pos.b) || 0, parseFloat(pos.l) || 0);
  useEffect(() => { flate()?.settSol(solretning(sp.asimut, sp.hoyde, pos.nord)); }, [dato, kl, pos.b, pos.l, pos.nord]);
  const klTekst = (x: number) => `${String(Math.floor(x)).padStart(2, "0")}:${String(Math.round((x % 1) * 60)).padStart(2, "0")}`;
  const lagrePos = (b: string, l: string) => { if (!isNaN(parseFloat(b)) && !isNaN(parseFloat(l))) kjor("settProsjektinfo", { verdier: { breddegrad: parseFloat(b), lengdegrad: parseFloat(l) } }); };
  const diagram = async () => {
    const mappe = await (window as any).vidde.velgMappe(); if (!mappe) return;
    const liste = tider.split(/[\s,;]+/).map((x) => parseFloat(x.replace(":", "."))).filter((x) => x >= 0 && x <= 24);
    let n = 0;
    for (const timer of liste) {
      const p = solposisjon(tidspunkt(timer), parseFloat(pos.b) || 0, parseFloat(pos.l) || 0);
      flate()?.settSol(solretning(p.asimut, p.hoyde, pos.nord)); await new Promise((r) => setTimeout(r, 120));
      const data = flate()?.bilde(); if (!data) continue;
      await (window as any).vidde.lagreBase64(`${mappe}/Skygge ${dato} kl ${klTekst(timer).replace(":", "")}.png`, data); n++;
    }
    flate()?.settSol(solretning(sp.asimut, sp.hoyde, pos.nord));
    melding(t("{0} skyggebilder lagret i {1}", n, mappe));
  };
  return <div className="va-solpanel">
    <div className="va-solpanel-topp"><b>{t("Sol og skygge")}</b><button className="va-lenke" onClick={lukk}>×</button></div>
    <label>{t("Dato")}<input type="date" value={dato} onChange={(e) => settDato(e.target.value)} /></label>
    <div className="va-solknapper">{[["03-21", "Vårjevndøgn"], ["06-23", "Sankthans"], ["09-23", "Høstjevndøgn"], ["12-21", "Vintersolverv"]].map(([md, n]) =>
      <button key={md} onClick={() => settDato(`${dato.slice(0, 4)}-${md}`)} className={dato.endsWith(md) ? "aktiv" : ""}>{t(n)}</button>)}</div>
    <label>{t("Klokkeslett")} <b>{klTekst(kl)}</b><input type="range" min={3} max={23} step={0.25} value={kl} onChange={(e) => settKl(parseFloat(e.target.value))} /></label>
    <div className="va-solrad"><label>{t("Breddegrad")}<input value={pos.b} onChange={(e) => settPos({ ...pos, b: e.target.value })} onBlur={() => lagrePos(pos.b, pos.l)} /></label>
      <label>{t("Lengdegrad")}<input value={pos.l} onChange={(e) => settPos({ ...pos, l: e.target.value })} onBlur={() => lagrePos(pos.b, pos.l)} /></label></div>
    <p className="va-dempet"><small>{sp.hoyde > 0 ? t("Sola står i {0}° (fra nord) og {1}° over horisonten.", Math.round(sp.asimut), Math.round(sp.hoyde)) : t("Sola er under horisonten.")} {t("Lokal tid på denne maskinen. Sann nord fra prosjektinformasjonen ({0}°).", pos.nord)}</small></p>
    <label>{t("Skyggediagram kl.")}<input value={tider} onChange={(e) => settTider(e.target.value)} /></label>
    <button className="hoved" onClick={diagram}>{t("Lagre skyggediagram …")}</button>
  </div>;
}

/** Buet vegg: radien kan endres; endene står fast. */
function Bueradius({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const r0 = String(Math.round((e as any).bueradius * 1000)); const [r, settR] = useState(r0);
  useEffect(() => settR(r0), [e.id, r0]);
  if (imperialNaa()) return <label><span>{t("Radius")}</span><Lengde verdi={(e as any).bueradius} sett={async (v) => { if (v > 0) { const res = await kjor("endreBueradius", { id: e.id, radius: v }); if (res?.id) (window as any).__vaFlate?.settValgt([res.id]); } }} /></label>;
  return <label><span>{t("Radius")}</span><input type="number" step="50" value={r} onChange={(x) => settR(x.target.value)}
    onBlur={async () => { if (r !== r0 && parseFloat(r) > 0) { const res = await kjor("endreBueradius", { id: e.id, radius: parseFloat(r) / 1000 }); if (res?.id) (window as any).__vaFlate?.settValgt([res.id]); } }}
    onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>mm</i></label>;
}

/** Takopplett: taktype, mål, vinkel, utstikk og vindu kan endres etter plassering (bygges på nytt på samme sted). */
function Takoppletfelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const o = (e as any).takopplett; const mm = (v: number | null | undefined) => (v == null ? "" : String(Math.round(v * 1000)));
  const [f, settF] = useState({ bredde: mm(o.bredde), fronthoyde: mm(o.fronthoyde), utstikk: mm(o.utstikk), vinkel: o.vinkel != null ? String(Math.round(o.vinkel * 10) / 10) : "" });
  useEffect(() => settF({ bredde: mm(o.bredde), fronthoyde: mm(o.fronthoyde), utstikk: mm(o.utstikk), vinkel: o.vinkel != null ? String(Math.round(o.vinkel * 10) / 10) : "" }), [o.gruppe, o.bredde, o.fronthoyde, o.vinkel]);
  const endre = async (ekstra: Record<string, unknown>) => { const r = await kjor("endreTakopplett", { id: o.gruppe, ...ekstra }); if (r?.deler) (window as any).__vaFlate?.settValgt(r.deler); };
  const tall = (k: "bredde" | "fronthoyde" | "utstikk", navn: string) => imperialNaa() ? <label><span>{navn}</span><Lengde verdi={o[k]} sett={(v) => v >= 0 && endre({ [k]: v })} /></label> : <label><span>{navn}</span><input type="number" step="50" value={f[k]} onChange={(x) => settF({ ...f, [k]: x.target.value })}
    onBlur={() => { const v = parseFloat(f[k]); if (v >= 0 && f[k] !== mm(o[k])) endre({ [k]: v / 1000 }); }} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>mm</i></label>;
  return <>
    <h4>{t("Takopplett")}</h4>
    <label><span>{t("Tak")}</span><select value={o.taktype} onChange={(x) => endre({ taktype: x.target.value })}><option value="saltak">{t("Saltak (ark)")}</option><option value="pulttak">{t("Pulttak (takopplett)")}</option><option value="flatt">{t("Flatt")}</option></select></label>
    {tall("bredde", t("Bredde"))}{tall("fronthoyde", t("Fronthøyde"))}
    {o.taktype !== "flatt" && <label><span>{t("Takvinkel")}</span><input type="number" step="1" value={f.vinkel} onChange={(x) => settF({ ...f, vinkel: x.target.value })}
      onBlur={() => { const v = parseFloat(f.vinkel); if (v > 0 && Math.abs(v - (o.vinkel || 0)) > 0.05) endre({ vinkel: v }); }} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>°</i></label>}
    {tall("utstikk", t("Utstikk"))}
    <label className="va-hake"><span></span><input type="checkbox" checked={!!o.vindu} onChange={(x) => endre({ vindu: x.target.checked })} />{t("Vindu i fronten")}</label>
    <h4>{t("Trevirke")}</h4>
    {o.trevirke ? <div className="va-rad" style={{ alignItems: "center", gap: 6 }}><span style={{ flex: 1 }}>{o.trevirke.deler} {t("deler")} · {String(o.trevirke.lopemeter).replace(".", ",")} lm</span>
      <button onClick={() => kjor("fjernOpplettsverk", { id: o.gruppe })}>{t("Fjern")}</button></div>
      : <button onClick={() => kjor("opplettsverk", { id: o.gruppe })}>{t("Legg inn stendere og sperrer")}</button>}
  </>;
}

/** Utsparing/nisje: mål og type kan endres etter plassering (bygges på nytt på samme sted i veggen). */
function Utsparingfelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const u = (e as any).utsparing; const mm = (v: number | null | undefined) => (v == null ? "" : String(Math.round(v * 1000)));
  const [f, settF] = useState({ bredde: mm(u.bredde), hoyde: mm(u.hoyde), underkant: mm(u.underkant), dybde: mm(u.dybde) || "100" });
  useEffect(() => settF({ bredde: mm(u.bredde), hoyde: mm(u.hoyde), underkant: mm(u.underkant), dybde: mm(u.dybde) || "100" }), [e.id]);
  const endre = async (ekstra: Record<string, unknown>) => { const r = await kjor("endreUtsparing", { id: e.id, ...ekstra }); if (r?.id) (window as any).__vaFlate?.settValgt([r.id]); };
  const tall = (k: keyof typeof f, navn: string, felt: string) => imperialNaa() ? <label><span>{navn}</span><Lengde verdi={u[felt]} sett={(v) => v >= 0 && endre({ [felt]: v })} /></label> : <label><span>{navn}</span><input type="number" step="10" value={f[k]} onChange={(x) => settF({ ...f, [k]: x.target.value })}
    onBlur={() => { const v = parseFloat(f[k]); if (v >= 0 && String(f[k]) !== mm(u[felt])) endre({ [felt]: v / 1000 }); }} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>mm</i></label>;
  return <>
    <h4>{u.nisje ? t("Nisje") : t("Utsparing")}</h4>
    <label><span>{t("Form")}</span><select value={u.form} onChange={(x) => endre({ form: x.target.value })}><option value="rektangel">{t("Rektangel")}</option><option value="rund">{t("Rund")}</option></select></label>
    {tall("bredde", u.form === "rund" ? t("Diameter") : t("Bredde"), "bredde")}
    {u.form !== "rund" && tall("hoyde", t("Høyde"), "hoyde")}
    {tall("underkant", t("Underkant"), "underkant")}
    <label><span>{t("Type")}</span><select value={u.nisje ? "nisje" : "gjennom"} onChange={(x) => endre({ dybde: x.target.value === "nisje" ? (parseFloat(f.dybde) || 100) / 1000 : null })}><option value="gjennom">{t("Gjennomgående")}</option><option value="nisje">{t("Nisje")}</option></select></label>
    {u.nisje && <>{tall("dybde", t("Dybde"), "dybde")}
      <label><span>{t("Fra")}</span><select value={u.side} onChange={(x) => endre({ side: x.target.value })}><option value="inne">{t("Innsiden")}</option><option value="ute">{t("Utsiden")}</option></select></label></>}
  </>;
}

function Takfelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const d = (e as any).tak as { taktype: string; vinkel: number; tykkelse: number; utstikk: number; fot: number | null; punkter: number[][]; gavler: number[]; vinkler?: Record<string, number> };
  const [v, settV] = useState({ vinkel: String(d.vinkel), tykkelse: String(Math.round(d.tykkelse * 1000)), utstikk: String(Math.round(d.utstikk * 1000)), fot: d.fot == null ? "" : String(Math.round(d.fot * 1000)) });
  useEffect(() => { settV({ vinkel: String(d.vinkel), tykkelse: String(Math.round(d.tykkelse * 1000)), utstikk: String(Math.round(d.utstikk * 1000)), fot: d.fot == null ? "" : String(Math.round(d.fot * 1000)) }); }, [e.id, d.vinkel, d.tykkelse, d.utstikk, d.fot]);
  const endre = async (x: Record<string, unknown>) => { const r = await kjor("endreTak", { id: e.id, ...x }); if (r?.id) setTimeout(() => (window as any).__vaFlate?.settValgt([r.id]), 50); };
  const felt = (navn: keyof typeof v, tittel: string, enhet: string, tilVerdi: (n: number) => number, gammel: number) => (
    <label><span>{t(tittel)}</span><input type="number" value={v[navn]} onChange={(x) => settV({ ...v, [navn]: x.target.value })}
      onBlur={() => { const n = parseFloat(v[navn]); if (!isNaN(n) && Math.abs(tilVerdi(n) - gammel) > 1e-6) endre({ [navn]: tilVerdi(n) }); }}
      onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>{enhet}</i></label>);
  return <>
    <label><span>{t("Taktype")}</span><select value={d.taktype} onChange={(x) => endre({ taktype: x.target.value })}>
      <option value="valm">{t("Valmtak (alle kanter)")}</option><option value="saltak">{t("Saltak")}</option><option value="pult">{t("Pulttak")}</option><option value="flatt">{t("Flatt tak")}</option></select></label>
    {d.taktype !== "flatt" && felt("vinkel", "Takvinkel", "°", (n) => n, d.vinkel)}
    {felt("tykkelse", "Tykkelse", "mm", (n) => n / 1000, d.tykkelse)}
    {felt("utstikk", "Utstikk", "mm", (n) => n / 1000, d.utstikk)}
    {felt("fot", "Takfot over etasjen", "mm", (n) => n / 1000, d.fot ?? -1)}
    <Takrennefelt id={e.id} d={(e as any).takrenne} kjor={kjor} flatt={d.taktype === "flatt"} />
    <Solcellefelt id={e.id} d={(e as any).solceller} kjor={kjor} />
    <Kantbordfelt id={e.id} d={(e as any).kantbord} kjor={kjor} />
    <Takutstyrfelt id={e.id} d={(e as any).takutstyr || {}} g={(e as any).grontTak} kjor={kjor} />
    {(e as any).harSperresjikt && !(e as any).takstoler && <Sperrefelt id={e.id} d={(e as any).sperrer} kjor={kjor} />}
    {(e as any).takstoler ? <><h4>{t("Takstoler (W)")}</h4>
      <div className="va-rad"><span>{(e as any).takstoler.takstoler} {t("takstoler")}{(e as any).takstoler.gavlstigetrinn ? ` · ${t("gavlstiger med {0} trinn", (e as any).takstoler.gavlstigetrinn)}` : ""} · {String((e as any).takstoler.lopemeter).replace(".", ",")} lm</span></div>
      <label className="va-tf"><span>{t("Senteravstand")}</span><select value={String((e as any).takstoler.cc)} onChange={(x) => kjor("takstoler", { id: e.id, cc: Number(x.target.value) })}>
        {[0.6, 0.9, 1.2].map((v) => <option key={v} value={v}>c/c {Math.round(v * 1000)}</option>)}</select></label>
      <button onClick={() => kjor("fjernTakstoler", { id: e.id })}>{t("Fjern takstoler")}</button></>
      : e.klasse === "IfcRoof" && ["saltak", "pult"].includes((e as any).tak?.taktype) && <button onClick={() => kjor("takstoler", { id: e.id })}>{t("Bruk takstoler i stedet for sperrer")}</button>}
    {(e as any).harLektesjikt && <Lektefelt id={e.id} d={(e as any).lekter} kjor={kjor} />}
    {d.taktype === "flatt" && <Attikkfelt id={e.id} d={(e as any).attikk} kjor={kjor} />}
    {d.taktype === "valm" && d.punkter?.length > 2 && <>
      <h4>{t("Kanter")}</h4>
      <p className="va-dempet"><small>{t("Kryss av kantene som skal være gavl. To motstående gavler gir saltak, én gir halvvalm. Hver kant kan ha egen takvinkel (tomt = taket sin).")}</small></p>
      {d.punkter.map((p, i) => { const q = d.punkter[(i + 1) % d.punkter.length]; const L = Math.hypot(q[0] - p[0], q[1] - p[1]); const pa = (d.gavler || []).includes(i);
        const vk = d.vinkler?.[String(i)];
        const settVk = (txt: string) => { const ny = { ...(d.vinkler || {}) }; const n = parseFloat(txt.replace(",", ".")); if (txt.trim() === "" || isNaN(n)) delete ny[String(i)]; else ny[String(i)] = n;
          if (JSON.stringify(ny) !== JSON.stringify(d.vinkler || {})) endre({ vinkler: ny }); };
        return <div key={i} className="va-takkant"><label className="va-hake"><span></span><input type="checkbox" checked={pa} onChange={() => endre({ gavler: pa ? d.gavler.filter((x) => x !== i) : [...(d.gavler || []), i] })} />
          {t("Kant {0}", i + 1)} ({L.toFixed(2).replace(".", ",")} m)</label>
          {!pa && <input key={String(vk)} type="number" title={t("Takvinkel for kanten")} placeholder={String(d.vinkel)} defaultValue={vk ?? ""} onBlur={(x) => settVk(x.target.value)} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} />}{!pa && <i>°</i>}</div>; })}
    </>}
  </>;
}

/** Pipe: mål, røykløp og høyde over taket. Toppen følger taket når den ikke er låst til en kote. */
function Skorsteinfelt({ id, d, kjor }: { id: string; d: { form: string; bredde: number; dybde: number; lop: number; overTak: number; topp: number | null; toppNaa: number; materiale: string }; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const e = (x: Record<string, unknown>) => kjor("endreSkorstein", { id, ...x });
  return <>
    <h4>{t("Pipe")}</h4>
    <label><span>{t("Form")}</span><select value={d.form} onChange={(x) => e({ form: x.target.value })}><option value="rektangel">{t("Rektangulær")}</option><option value="rund">{t("Rund")}</option></select></label>
    <MmFelt tittel={d.form === "rund" ? "Diameter" : "Bredde"} verdi={d.bredde} send={(v) => e({ bredde: v })} />
    {d.form === "rektangel" && <MmFelt tittel="Dybde" verdi={d.dybde} send={(v) => e({ dybde: v })} />}
    <MmFelt tittel="Røykløp" verdi={d.lop} send={(v) => e({ lop: v })} />
    <label><span>{t("Materiale")}</span><select value={d.materiale} onChange={(x) => e({ materiale: x.target.value })}><option value="tegl">{t("Tegl")}</option><option value="puss">{t("Pusset")}</option><option value="stal">{t("Stål")}</option></select></label>
    <label className="va-hake"><span></span><input type="checkbox" checked={d.topp == null} onChange={(x) => e({ topp: x.target.checked ? null : d.toppNaa })} />{t("Toppen følger taket")}</label>
    {d.topp == null ? <MmFelt tittel="Over taket" verdi={d.overTak} send={(v) => e({ overTak: v })} /> : <MmFelt tittel="Toppkote" verdi={d.topp} send={(v) => e({ topp: v })} />}
  </>;
}

/** Bjelkelagsplan eller sperreplan som PDF. */
async function lagRammeplan(id: string, navn: string) {
  const r: any = await window.vidde.motor("rammeplan", { id }); const x = r?.result || r;
  if (x?.svg) { const sti = await window.vidde.lagPdf([{ svg: x.svg, w: x.w, h: x.h }], `${navn}.pdf`); if (sti) window.dispatchEvent(new CustomEvent("va-melding", { detail: t("Lagret") + ": " + sti })); }
  else if (r?.error) window.dispatchEvent(new CustomEvent("va-melding", { detail: t(String(r.error)) }));
}

/** Bjelkelag i dekket: av/på, c/c og mengder. */
function Bjelkelagfelt({ id, d, kjor }: { id: string; d?: { cc: number; bjelker?: number; rader?: number; vekslinger?: number; kubbinger?: number; lopemeter?: number; dimensjon?: string } | null; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  return <>
    <h4>{t("Bjelkelag")}</h4>
    {!d ? <button onClick={() => kjor("bjelkelag", { id })}>{t("Legg inn bjelkelag")}</button> : <>
      <div className="va-rad"><span>{d.dimensjon} · {d.rader && d.bjelker && d.rader < d.bjelker ? t("{0} bjelker ({1} biter, skjøtt over vegg)", d.rader, d.bjelker) : `${d.bjelker} ${t("bjelker")}`} · {d.vekslinger} {t("vekslinger")}{d.kubbinger ? ` · ${d.kubbinger} ${t("kubbinger")}` : ""} · {n(d.lopemeter)} lm</span></div>
      <label className="va-tf"><span>{t("Senteravstand")}</span><select value={String(d.cc)} onChange={(x) => kjor("bjelkelag", { id, cc: Number(x.target.value) })}>
        {[0.3, 0.4, 0.6, 0.9, 1.2].map((v) => <option key={v} value={v}>c/c {Math.round(v * 1000)}</option>)}</select></label>
      <div className="va-rad"><button onClick={() => kjor("bjelkelag", { id, roter: !(d as any).roter })}>{t("Snu spennretningen")}</button>
      <button onClick={() => lagRammeplan(id, t("Bjelkelagsplan"))}>{t("Bjelkelagsplan (PDF)")}</button>
      <button onClick={() => kjor("fjernBjelkelag", { id })}>{t("Fjern bjelkelag")}</button></div>
      <Spennkontroll id={id} nokkel={`${d.dimensjon}|${d.cc}|${d.lopemeter}`} kjor={kjor} /></>}
  </>;
}

/** Klaring mellom karm og råhull (til kiler og fuging): per dør/vindu eller prosjektets standard. */
function Klaringsfelt({ id, dor, kjor }: { id: string; dor: boolean; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [k, settK] = useState<any>(null);
  useEffect(() => { void window.vidde.motor("klaring", { id }).then((r: any) => settK(r?.ok ? r.result : null)); }, [id]);
  if (!k) return null;
  const sett = async (felt: string, mm: number) => { const r = await kjor("settKlaring", { ids: [id], [felt]: mm / 1000 }); if (r) { settK(r.klaring); window.dispatchEvent(new Event("va-last-hele")); } };
  const f = (felt: string, navn: string) => <label key={felt}><span>{t(navn)}</span>
    <input type="number" min={0} max={100} step={1} defaultValue={Math.round(k[felt] * 1000)} key={`${felt}${k[felt]}`} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()}
      onBlur={(x) => { const v = Number(x.target.value); if (v >= 0 && v !== Math.round(k[felt] * 1000)) void sett(felt, v); }} /><i>mm</i></label>;
  return <>
    <h4 title={t("Glippen mellom karmen og råhullet i stenderverket, til kiler, drevmasse og fuging. Råhullsliste og stenderverk følger.")}>{t("Klaring mot råhull")}</h4>
    {f("side", "Sidene")}{f("topp", "Over")}{!dor && f("bunn", "Under")}
    <div className="va-rad">
      <button onClick={async () => { const r = await kjor("settKlaring", { ids: null, side: k.side, topp: k.topp, bunn: k.bunn }); if (r) window.dispatchEvent(new Event("va-last-hele")); }}>{t("Bruk som standard i prosjektet")}</button>
      {k.egen && <button onClick={async () => { const r = await kjor("settKlaring", { ids: [id], fjern: true }); if (r) { settK(r.klaring); window.dispatchEvent(new Event("va-last-hele")); } }}>{t("Bruk prosjektets standard")}</button>}</div>
  </>;
}

/** Veggfliser i rommet (våtrom): flisemål, fuge, flisehøyde og start – antall per vegg minus dører og vinduer. */
function Veggflisefelt({ id, kjor }: { id: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [f, settF] = useState<any>(undefined);
  const [b, settB] = useState(0.3); const [l, settL] = useState(0.6); const [fu, settFu] = useState(0.002);
  const [hel, settHel] = useState(true); const [h, settH] = useState(2.4); const [st, settSt] = useState("hjorne");
  useEffect(() => { void window.vidde.motor("veggfliser", { id }).then((r: any) => { const x = r?.ok ? r.result : null; settF(x);
    if (x) { settB(x.bredde); settL(x.lengde); settFu(x.fuge); settHel(x.hoyde == null); if (x.hoyde != null) settH(x.hoyde); settSt(x.start); } }); }, [id]);
  if (f === undefined) return null;
  const bruk = async () => { const r = await kjor("settVeggfliser", { ids: [id], bredde: b, lengde: l, fuge: fu, hoyde: hel ? null : h, start: st }); if (r) settF(r.veggfliser[0]); };
  return <>
    <h4>{t("Veggfliser")}</h4>
    <label><span>{t("Flis")}</span><Lengde verdi={b} steg={10} sett={settB} /><span>×</span><Lengde verdi={l} steg={10} sett={settL} /></label>
    <label><span>{t("Fuge")}</span><Lengde verdi={fu} steg={1} sett={settFu} /></label>
    <label><span>{t("Flisehøyde")}</span><label className="va-avkryss"><input type="checkbox" checked={hel} onChange={(x) => settHel(x.target.checked)} />{t("Til himlingen")}</label>
      {!hel && <Lengde verdi={h} steg={50} sett={settH} />}</label>
    <label><span>{t("Start")}</span><select value={st} onChange={(x) => settSt(x.target.value)}>
      <option value="hjorne">{t("Hel flis fra gulvet i hjørnet")}</option><option value="fuge_senter">{t("Fuge midt på veggen")}</option><option value="senter">{t("Flis midt på veggen")}</option></select></label>
    <div className="va-rad"><button onClick={() => void bruk()}>{f ? t("Oppdater veggfliser") : t("Legg veggfliser")}</button>
      {f && <button onClick={async () => { const r = await kjor("settVeggfliser", { ids: [id], fjern: true }); if (r) settF(null); }}>{t("Fjern")}</button>}</div>
    {f && <>
      <table className="va-tabell"><thead><tr><th>{t("Vegg")}</th><th>{t("Areal")}</th><th>{t("Hele fliser")}</th><th>{t("Kappede fliser")}</th><th>{t("Minste kapp")}</th></tr></thead>
        <tbody>{f.vegger.map((v: any) => <tr key={v.vegg}><td>{v.vegg}</td><td>{String(v.areal).replace(".", ",")} m²</td><td>{v.hele}</td><td>{v.kappede}</td><td>{v.minsteKapp != null ? Math.round(v.minsteKapp * 1000) + " mm" : ""}</td></tr>)}</tbody></table>
      <div className="va-rad"><small>{t("{0} hele og {1} kappede fliser – bestill {2} med 10 % svinn", f.hele, f.kappede, f.bestilling)}</small></div>
      {f.smal && <div className="va-rad"><span style={{ color: "#dc2626" }}>⚠ {t("Minste kapp {0} mm", Math.round(f.minsteKapp * 1000))} – {t("prøv en annen start")}</span></div>}
    </>}
  </>;
}

/** Raster for himlingsplater i rommet: tas fra himlingstypen, eller settes her. */
function Himlingsrasterfelt({ id, kjor }: { id: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [r, settR] = useState<any>(undefined);
  const [b, settB] = useState(0.6); const [l, settL] = useState(0.6); const [st, settSt] = useState("fuge_senter");
  const hent = () => void window.vidde.motor("himlingsraster", { id }).then((x: any) => { const v = x?.ok ? x.result : null; settR(v); if (v) { settB(v.bredde); settL(v.lengde); settSt(v.start); } });
  useEffect(hent, [id]);
  if (r === undefined) return null;
  return <>
    <h4 title={t("Vises i himlingsplanen. Uten eget raster brukes målene i himlingstypen, for eksempel «Himlingsplater 600 × 600».")}>{t("Himlingsraster")}</h4>
    <label><span>{t("Plate")}</span><Lengde verdi={b} steg={50} sett={settB} /><span>×</span><Lengde verdi={l} steg={50} sett={settL} /></label>
    <label><span>{t("Start")}</span><select value={st} onChange={(x) => settSt(x.target.value)}>
      <option value="fuge_senter">{t("Fuge midt i rommet")}</option><option value="senter">{t("Flis midt i rommet")}</option><option value="hjorne">{t("Hel flis i hjørnet")}</option></select></label>
    <div className="va-rad"><button onClick={async () => { const x = await kjor("settHimlingsraster", { ids: [id], bredde: b, lengde: l, start: st }); if (x) hent(); }}>{r?.egen ? t("Oppdater raster") : t("Bruk eget raster")}</button>
      {r?.egen && <button onClick={async () => { const x = await kjor("settHimlingsraster", { ids: [id], fjern: true }); if (x) hent(); }}>{t("Bruk himlingstypen")}</button>}</div>
    {!r && <div className="va-rad"><small>{t("Ingen raster – himlingen er ikke av plater")}</small></div>}
  </>;
}

/** Fliseplan på gulvet i rommet: flisemål, fuge, start, vinkel og forbandt – med antall, minste kapp og forslag. */
function Flisefelt({ id, kjor }: { id: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [f, settF] = useState<any>(undefined);
  const [b, settB] = useState(0.6); const [l, settL] = useState(0.6); const [fu, settFu] = useState(0.003);
  const [st, settSt] = useState("senter"); const [v, settV] = useState(0); const [fs, settFs] = useState(0);
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  useEffect(() => { void window.vidde.motor("fliseplan", { id }).then((r: any) => { const x = r?.ok ? r.result : null; settF(x);
    if (x) { settB(x.bredde); settL(x.lengde); settFu(x.fuge); settSt(x.start); settV(x.vinkel); settFs(x.forskyv); } }); }, [id]);
  if (f === undefined) return null;
  const bruk = async (o: Record<string, unknown> = {}) => { const r = await kjor("settFliseplan", { ids: [id], bredde: b, lengde: l, fuge: fu, start: st, vinkel: v, forskyv: fs, ...o });
    if (r) { const x = r.fliser[0]; settF(x); if (x) { settSt(x.start); settFs(x.forskyv); } window.dispatchEvent(new Event("va-last-hele")); } };
  return <>
    <h4>{t("Fliseplan")}</h4>
    <label><span>{t("Flis")}</span><Lengde verdi={b} steg={10} sett={settB} /><span>×</span><Lengde verdi={l} steg={10} sett={settL} /></label>
    <label><span>{t("Fuge")}</span><Lengde verdi={fu} steg={1} sett={settFu} /></label>
    <label><span>{t("Start")}</span><select value={st} onChange={(x) => settSt(x.target.value)}>
      <option value="senter">{t("Flis midt i rommet")}</option><option value="fuge_senter">{t("Fuge midt i rommet")}</option><option value="hjorne">{t("Hel flis i hjørnet")}</option></select></label>
    <label><span>{t("Forbandt")}</span><select value={String(fs)} onChange={(x) => settFs(Number(x.target.value))}>
      <option value="0">{t("Rett (kryssfuge)")}</option><option value="0.5">{t("Halv forskyvning")}</option><option value="0.333">{t("Tredjedels forskyvning")}</option></select></label>
    <label><span>{t("Vinkel")}</span><input type="number" step={5} value={v} onChange={(x) => settV(Number(x.target.value) || 0)} /><i>°</i></label>
    <div className="va-rad"><button onClick={() => void bruk()}>{f ? t("Oppdater fliseplan") : t("Legg fliseplan")}</button>
      {f && <button onClick={async () => { const r = await kjor("settFliseplan", { ids: [id], fjern: true }); if (r) { settF(null); window.dispatchEvent(new Event("va-last-hele")); } }}>{t("Fjern")}</button>}</div>
    {f && <>
      <div className="va-rad"><small>{t("{0} hele og {1} kappede fliser – bestill {2} med 10 % svinn", f.hele, f.kappede, f.bestilling)}</small></div>
      {f.minsteKapp != null && <div className="va-rad"><span style={{ color: f.smal ? "#dc2626" : "var(--ok, #16a34a)" }}>{f.smal ? "⚠ " : "✓ "}{t("Minste kapp {0} mm", Math.round(f.minsteKapp * 1000))}</span></div>}
      {f.smal && f.forslag && <div className="va-rad"><button onClick={() => { settSt(f.forslag.start); settFs(f.forslag.forskyv); void bruk({ start: f.forslag.start, forskyv: f.forslag.forskyv }); }}>
        {t("Bruk «{0}» – ingen kapp under en tredjedel av flisen", t(f.forslag.start === "senter" ? "Flis midt i rommet" : f.forslag.start === "fuge_senter" ? "Fuge midt i rommet" : "Hel flis i hjørnet"))}</button></div>}
      {f.smal && !f.forslag && <div className="va-rad"><small>{t("Smale kapp kan ikke unngås med disse flisene – vurder et annet flisemål")}</small></div>}
    </>}
  </>;
}

/** Armering i betongdeler: overdekning, jern og senteravstand, med bøyeliste og vekt. Vises bare for betong. */
function Maallaasfelt({ id, kjor }: { id: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [d, settD] = useState<any>(null); const [konf, settKonf] = useState(false);
  const hent = () => void window.vidde.motor("maallaas", { id }).then((r: any) => settD(r?.ok ? r.result : null));
  useEffect(hent, [id]);
  if (!d) return null;
  const mm = (m: number) => Math.round(m * 1000);
  const etter = (r: any) => { settKonf(!!r?.konflikt?.length); hent(); };
  return <>
    <h4>{t("Låste mål")}</h4>
    {!d.tilknyttet && <p className="va-tom">{t("Målet er ikke knyttet til deler – bare målepunktene flyttes.")}</p>}
    {d.segmenter.map((sg: any) => <div key={sg.nr} className="va-rad">
      <label><input type="checkbox" checked={sg.laast != null} onChange={async (x) => etter(await kjor("laasMaal", { id, segment: sg.nr, laas: x.target.checked }))} /> {t("Segment {0}", sg.nr + 1)}</label>
      <input type="number" step={10} style={{ width: 80 }} defaultValue={mm(sg.laast ?? sg.lengde)} key={`${sg.nr}-${sg.laast ?? sg.lengde}`}
        onBlur={async (x) => { const v = Number(x.target.value) / 1000; if (v > 0 && Math.abs(v - (sg.laast ?? sg.lengde)) > 1e-4) etter(await kjor("laasMaal", { id, segment: sg.nr, verdi: v })); }} /> <i>mm</i>
    </div>)}
    <div className="va-rad"><label><input type="checkbox" checked={d.eq} onChange={async (x) => etter(await kjor("likAvstand", { id, paa: x.target.checked }))} /> {t("Lik avstand (EQ)")}</label>
      {d.eq && <label><input type="checkbox" checked={d.visEq} onChange={async (x) => etter(await kjor("likAvstand", { id, paa: true, visEq: x.target.checked }))} /> {t("Skriv «EQ» på tegningen")}</label>}</div>
    {konf && <p style={{ color: "#b45309" }}>{t("Låste mål og lik avstand kan ikke oppfylles samtidig – de låste målene går foran.")}</p>}
    <p className="va-tom">{t("Første punkt står fast. Delene i kjeden flyttes langs målet når modellen endres, så låste mål og lik avstand holder.")}</p>
  </>;
}

function Armeringsfelt({ id, klasse, kjor }: { id: string; klasse: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [o, settO] = useState<any>(null);
  const [liste, settListe] = useState<any>(null);
  const [betong, settBetong] = useState(false);
  useEffect(() => { void window.vidde.motor("armeringsoppsett", { id }).then((r: any) => { settO(r?.ok ? r.result : null); settBetong(!!r?.result?.betong); });
    void window.vidde.motor("boyeliste", { id }).then((r: any) => settListe(r?.ok ? r.result : null)); }, [id]);
  if (!o || !betong) return null;
  const bjelke = klasse === "IfcBeam";
  const n = (x: number) => String(x).replace(".", ",");
  const jern = [6, 8, 10, 12, 16, 20, 25, 32];
  const armer = async (ekstra: Record<string, unknown> = {}) => { const r = await kjor("armer", { id, oppsett: { ...o, ...ekstra } }); if (r) { settListe(r.liste); settO({ ...o, ...ekstra }); } };
  return <>
    <h4 title={t("Lengdejern og bøyler i bjelker, armeringsnett i dekker og vegger. Veiledende – armeringen prosjekteres av statiker.")}>{t("Armering")}</h4>
    <label><span>{t("Overdekning")}</span><Lengde verdi={o.dekning} steg={5} sett={(v) => settO({ ...o, dekning: v })} /></label>
    {bjelke ? <>
      <label><span>{t("Underkant")}</span><input value={o.ub || ""} placeholder={t("fra spennkontrollen")} onChange={(x) => settO({ ...o, ub: x.target.value || null })} /></label>
      <label><span>{t("Overkant")}</span><input value={o.ob || ""} onChange={(x) => settO({ ...o, ob: x.target.value })} /></label>
      <label><span>{t("Bøyler")}</span><select value={o.boyle} onChange={(x) => settO({ ...o, boyle: Number(x.target.value) })}>{jern.slice(0, 4).map((d) => <option key={d} value={d}>Ø{d}</option>)}</select>
        <Lengde verdi={o.boyleCc} steg={25} sett={(v) => settO({ ...o, boyleCc: v })} /></label>
    </> : <>
      <label><span>{t("Nett")}</span><select value={o.nett} onChange={(x) => settO({ ...o, nett: Number(x.target.value) })}>{jern.map((d) => <option key={d} value={d}>Ø{d}</option>)}</select>
        <Lengde verdi={o.nettCc} steg={25} sett={(v) => settO({ ...o, nettCc: v })} /></label>
      {klasse === "IfcSlab" && <label className="va-avkryss"><input type="checkbox" checked={!!o.topp} onChange={(x) => settO({ ...o, topp: x.target.checked })} />{t("Nett i overkant også")}</label>}
    </>}
    <div className="va-rad"><button onClick={() => void armer()}>{liste?.rader?.length ? t("Oppdater armering") : t("Legg inn armering")}</button>
      {!!liste?.rader?.length && <button onClick={async () => { const r = await kjor("fjernArmering", { id }); if (r) settListe(null); }}>{t("Fjern")}</button>}</div>
    {!!liste?.rader?.length && <>
      <table className="va-tabell"><thead><tr><th>{t("Pos")}</th><th>Ø</th><th>{t("Form")}</th><th>{t("Lengde")}</th><th>{t("Antall")}</th><th>{t("Vekt")}</th></tr></thead>
        <tbody>{liste.rader.map((r: any) => <tr key={r.pos}><td>{r.pos}</td><td>{r.diameter}</td><td>{t(r.form)}</td><td>{n(r.lengde)} m</td><td>{r.antall}</td><td>{n(r.vekt)} kg</td></tr>)}</tbody></table>
      <div className="va-rad"><small>{t("Totalt {0} kg armering", n(liste.vekt))}</small></div></>}
  </>;
}

/** Produktinfo for møbelliste (FF&E): produsent, produkt, artikkelnummer, farge, leverandør, pris og lenke. */
function Produktfelt({ id, kjor }: { id: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [p, settP] = useState<any>(null);
  useEffect(() => { void window.vidde.motor("produkt", { id }).then((r: any) => settP(r?.ok ? r.result : null)); }, [id]);
  if (!p) return null;
  const ids = () => { const v = [...((window as any).__vaFlate?.valgt || [])] as string[]; return v.includes(id) ? v.filter((i) => !i.startsWith("ref:")) : [id]; };
  const f = (k: string, navn: string) => <label key={k}><span>{t(navn)}</span><input defaultValue={p[k] ?? ""} key={`${k}${p[k]}`} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()}
    onBlur={async (x) => { if (x.target.value !== String(p[k] ?? "")) { const r = await kjor("settProdukt", { ids: ids(), verdier: { [k]: x.target.value } }); if (r) settP({ ...p, [k]: x.target.value }); } }} />{k === "pris" && <i>kr</i>}</label>;
  return <>
    <h4 title={t("Kommer med i møbellisten (FF&E) under Lister. Gjelder alle valgte deler.")}>{t("Produkt (FF&E)")}</h4>
    {f("produsent", "Produsent")}{f("produkt", "Produkt")}{f("artikkelnr", "Artikkelnr.")}{f("farge", "Farge")}{f("leverandor", "Leverandør")}{f("pris", "Enhetspris")}{f("lenke", "Lenke")}{f("merknad", "Merknad")}
  </>;
}

/** Spennkontroll for en enkelt bjelke (drager, bjelke over åpning): lastbredde og lastart, med forslag til større dimensjon. */
function Bjelkekontroll({ id, kjor }: { id: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [k, settK] = useState<any>(null);
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  useEffect(() => { let av = false; void window.vidde.motor("bjelkekontroll", { id }).then((r: any) => { if (!av) settK(r?.ok ? r.result : null); }).catch(() => settK(null)); return () => { av = true; }; }, [id]);
  if (!k) return null;
  if (!k.stottes) return <><h4>{t("Spennkontroll")}</h4><div className="va-rad"><small>{t("Spennkontroll gjelder bjelker i tre, stål og betong med rektangulært tverrsnitt")}</small></div></>;
  const last = async (felt: Record<string, unknown>) => { const r = await kjor("settBjelkelast", { id, ...felt }); if (r) settK(r.kontroll); };
  const bruk = async (dim: string) => { const r = await kjor("brukBjelkedimensjon", { id, dimensjon: dim }); if (r) { settK(r.kontroll); window.dispatchEvent(new Event("va-last-hele")); } };
  return <>
    <h4 title={[t("Egen beregning for en fritt opplagt bjelke med jevnt fordelt last (bøyning og nedbøyning). Veiledende – kontroller med statiker."),
      k.materiale === "S355" ? t("Stål S355, profilverdier regnet ut av nominelle mål. Forutsetter at overflensen er avstivet mot vipping.") : k.materiale === "B30" ? t("Betong B30 med armering B500NC. Nedbøyning etter forholdet spenn/effektiv høyde. Skjær og forankring er ikke kontrollert.") : ""].join(" ")}>{t("Spennkontroll")}</h4>
    {k.materiale === "S355" && <label><span>{t("Stålprofil")}</span><select value={k.dimensjon} onChange={(x) => void bruk(x.target.value)}>
      {k.profiler.map((p: string) => <option key={p} value={p}>{p}</option>)}</select></label>}
    <label title={t("Bredden av dekket eller taket bjelken bærer: halve spennet til bjelkene på hver side")}><span>{t("Lastbredde")}</span>
      <input type="number" min={50} max={20000} step={100} defaultValue={Math.round(k.lastbredde * 1000)} key={`lb${k.lastbredde}`} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()}
        onBlur={(x) => { const v = Number(x.target.value); if (v > 0 && v !== Math.round(k.lastbredde * 1000)) void last({ lastbredde: v / 1000 }); }} /><i>mm</i></label>
    <label><span>{t("Bærer")}</span><select value={k.lastart} onChange={(x) => void last({ lastart: x.target.value })}>
      <option value="dekke">{t("Dekke (egenlast og nyttelast)")}</option><option value="tak">{t("Tak (egenlast og snø)")}</option></select></label>
    {k.lastart === "tak" && <label><span>{t("Takvinkel")}</span><input type="number" min={0} max={60} step={1} defaultValue={k.vinkel} key={`v${k.vinkel}`} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()}
      onBlur={(x) => { const v = Number(x.target.value); if (v >= 0 && v !== k.vinkel) void last({ vinkel: v }); }} /><i>°</i></label>}
    <div className="va-rad"><span style={{ color: k.ok ? "var(--ok, #16a34a)" : "#dc2626" }}>{k.ok ? "✓ " : "⚠ "}{t("{0} {1}: spenn {2} m – tåler {3} m ({4} %, {5})", k.materiale, k.dimensjon, n(k.spenn), n(k.maks), k.utnyttelse, t(k.styrende))}</span></div>
    {k.materiale === "B30" && <div className="va-rad"><small>{k.jern ? t("Armering i underkant: {0} mm², for eksempel {1}", k.armering, k.jern) : t("Tverrsnittet er for lite til å armeres")}</small></div>}
    {!k.ok && <div className="va-rad">{k.forslag.map((f: any, i: number) => <button key={i} onClick={() => void bruk(f.dimensjon)}>{t("Bruk {0} ({1} m)", f.dimensjon, n(f.spenn))}</button>)}
      {k.trengerOpplegg && <span>{t("Ingen vanlig dimensjon holder – legg inn en søyle eller bærevegg under")}</span>}</div>}
  </>;
}

/** Spennkontroll for bjelkelag og sperrer: spennet mot egen beregning (C24, prosjektets laster) med forslag. */
function Spennkontroll({ id, nokkel, kjor }: { id: string; nokkel: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [k, settK] = useState<any>(null);
  const [lastDlg, settLastDlg] = useState(false);
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  useEffect(() => { let av = false; void window.vidde.motor("spennkontroll", { id }).then((r: any) => { if (!av) settK(r?.ok ? r.result : null); }).catch(() => settK(null)); return () => { av = true; }; }, [id, nokkel]);
  if (!k) return null;
  const bruk = async (f: any) => { const r = await kjor("brukDimensjon", { id, dimensjon: f.dimensjon !== k.dimensjon ? f.dimensjon : undefined, cc: f.cc }); if (r) { settK(r.kontroll); window.dispatchEvent(new Event("va-last-hele")); } };
  return <>
    <div className="va-rad" title={t("Egen beregning for C24 med prosjektets laster (bøyning og nedbøyning). Veiledende – kontroller med statiker.")}>
      <span style={{ color: k.ok ? "var(--ok, #16a34a)" : "#dc2626" }}>{k.ok ? "✓ " : "⚠ "}{t("Spenn {0} m – tåler {1} m ({2} %, {3})", n(k.spenn), n(k.maks), k.utnyttelse, t(k.styrende))}</span></div>
    {!k.ok && <div className="va-rad">{k.forslag.map((f: any, i: number) => <button key={i} onClick={() => void bruk(f)}>{f.cc && f.dimensjon === (k.dimensjon || f.dimensjon) && i > 0 ? t("Bruk c/c {0} ({1} m)", Math.round(f.cc * 1000), n(f.spenn)) : t("Bruk {0} ({1} m)", f.dimensjon, n(f.spenn))}</button>)}
      {k.trengerOpplegg && <span>{t("Ingen dimensjon i C24 holder – legg inn en bærevegg eller bjelke under, eller bruk limtre")}</span>}</div>}
    <div className="va-rad"><button className="va-lenke" onClick={() => settLastDlg(true)}>{t("Laster og spenntabell …")}</button></div>
    {lastDlg && <Lastdialog lukk={() => { settLastDlg(false); void window.vidde.motor("spennkontroll", { id }).then((r: any) => settK(r?.ok ? r.result : null)); }} kjor={kjor} />}
  </>;
}

/** Laster for spennkontrollen og egen spenntabell for prosjektet. */
/** Landskap (LARK): masseberegning mot terrenget og beplantnings- og mengdeliste. */
function Branncellefelt({ id, kjor }: { id: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [d, settD] = useState<any>(null); const [alle, settAlle] = useState<any>(null);
  const hent = () => { void window.vidde.motor("brannCelleFor", { id }).then((r: any) => settD(r?.ok ? r.result : null)); void window.vidde.motor("brannceller", {}).then((r: any) => settAlle(r?.ok ? r.result : null)); };
  useEffect(hent, [id]);
  if (!d || !alle) return null;
  const sett = async (ny: any) => { const v = { ...d, ...ny }; await kjor("settBranncelle", { ids: [id], celle: v.celle, type: v.type, klasse: v.klasse }); hent(); };
  return <>
    <h4>{t("Branncelle")}</h4>
    <label><span>{t("Celle")}</span><input list={"bc-" + id} defaultValue={d.celle} key={d.celle} placeholder={t("f.eks. BC1")} onBlur={(x) => x.target.value !== d.celle && void sett({ celle: x.target.value })} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} />
      <datalist id={"bc-" + id}>{alle.celler.map((c: any) => <option key={c.celle} value={c.celle} />)}</datalist></label>
    {d.celle && <>
      <label><span>{t("Type")}</span><select value={d.type} onChange={(x) => void sett({ type: x.target.value })}>{alle.typer.map((k: string) => <option key={k} value={k}>{t(k)}</option>)}</select></label>
      <label><span>{t("Brannmotstand")}</span><select value={d.klasse} onChange={(x) => void sett({ klasse: x.target.value })}><option value="">–</option>{alle.klasser.map((k: string) => <option key={k}>{k}</option>)}</select></label>
    </>}
  </>;
}

function Lydklassefelt({ id, verdi, kjor }: { id: string; verdi: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const tall = (v: string) => (String(v).match(/(\d{2})/) || [])[1] || "";
  return <label><span>{t("Lydklasse")}</span><span style={{ display: "flex", gap: 6, alignItems: "center" }}><i>R'w</i>
    <input type="number" min={20} max={80} step={1} defaultValue={tall(verdi)} key={id + verdi} style={{ width: 70 }} onBlur={async (x) => { if (x.target.value !== tall(verdi)) await kjor("settLydklasse", { ids: [id], verdi: x.target.value }); }} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>dB</i></span></label>;
}

function Brannklassefelt({ id, klasse, verdi, kjor }: { id: string; klasse: string; verdi: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [v, settV] = useState(verdi);
  useEffect(() => settV(verdi), [id, verdi]);
  const liste = /Door|Window/.test(klasse) ? ["EI2 30-Sa", "EI2 30-CSa", "EI2 60-Sa", "EI2 60-CSa", "EI2 90-CSa", "E 30-Sa", "EI 30", "EI 60"] : ["EI 15", "EI 30", "EI 60", "EI 90", "EI 120", "REI 30", "REI 60", "REI 90", "REI 120"];
  return <label><span>{t("Brannklasse")}</span><select value={v} onChange={async (x) => { settV(x.target.value); await kjor("settBrannklasse", { ids: [id], klasse: x.target.value }); }}>
    <option value="">–</option>{[...new Set([...(v && !liste.includes(v) ? [v] : []), ...liste])].map((k) => <option key={k}>{k}</option>)}</select></label>;
}

function Fasefelt({ id, kjor }: { id: string; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [d, settD] = useState<any>(null);
  const hent = () => void window.vidde.motor("faseFor", { id }).then((r: any) => settD(r?.ok ? r.result : null));
  useEffect(hent, [id]);
  if (!d) return null;
  const sett = async (a: any) => { await kjor("settFase", { ids: [id], ...a }); hent(); };
  return <>
    <label><span>{t("Bygges i fase")}</span><select value={d.opprettet} onChange={(x) => void sett({ opprettet: Number(x.target.value), ...(d.revet != null && d.revet < Number(x.target.value) ? { revet: null } : {}) })}>
      {d.faser.map((f: string, i: number) => <option key={i} value={i}>{f}</option>)}</select></label>
    <label><span>{t("Rives i fase")}</span><select value={d.revet ?? ""} onChange={(x) => void sett({ revet: x.target.value === "" ? null : Number(x.target.value) })}>
      <option value="">{t("Rives ikke")}</option>{d.faser.map((f: string, i: number) => i >= d.opprettet ? <option key={i} value={i}>{f}</option> : null)}</select></label>
  </>;
}

function GeoDialog({ lukk, kjor, endret }: { lukk: () => void; kjor: (cmd: string, args?: unknown) => Promise<any>; endret: (v: any) => void }) {
  const [g, settG] = useState<any>(null); const [v, settV] = useState<any>({ epsg: "EPSG:25832", ost: "", nord: "", hoyde: 0, rotasjon: 0 }); const [feil, settFeil] = useState(""); const [konv, settKonv] = useState<number | null>(null);
  useEffect(() => { void window.vidde.motor("georeferanse", {}).then((r: any) => { if (r?.ok) { settG(r.result); if (r.result.satt) settV({ epsg: r.result.epsg, ost: r.result.ost, nord: r.result.nord, hoyde: r.result.hoyde, rotasjon: r.result.rotasjon }); } }); }, []);
  if (!g) return null;
  const foresla = async () => { settFeil(""); const r = await window.vidde.motor("foreslaaGeoreferanse", { epsg: v.epsg }); if (r?.ok) { settV({ epsg: r.result.epsg, ost: r.result.ost, nord: r.result.nord, hoyde: r.result.hoyde, rotasjon: r.result.rotasjon }); settKonv(r.result.konvergens); } else settFeil(t(String(r?.error || ""))); };
  const lagre = async () => { settFeil(""); const r = await kjor("settGeoreferanse", { epsg: v.epsg, ost: Number(v.ost), nord: Number(v.nord), hoyde: Number(v.hoyde), rotasjon: Number(v.rotasjon) }); if (r) { endret(r); lukk(); } };
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 560 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Koordinatsystem og nullpunkt")}</h3>
    <p className="va-tom">{t("Prosjektets nullpunkt (0, 0, 0) knyttes til et punkt i kartet. Modellen blir liggende nær nullpunktet, og koordinatene lagres i IFC-fila, så modellen havner riktig i kart og hos andre fag.")}</p>
    <div className="va-tf"><span>{t("System")}</span><select value={v.epsg} onChange={(e) => settV({ ...v, epsg: e.target.value })}>{Object.entries(g.systemer).map(([k, n]) => <option key={k} value={k}>{n as string} ({k})</option>)}</select></div>
    <div className="va-tf"><span>{t("Nord")}</span><span style={{ display: "flex", gap: 6, alignItems: "center" }}><input type="number" step={0.001} value={v.nord} style={{ width: 170 }} onChange={(e) => settV({ ...v, nord: e.target.value })} /><i>m</i></span></div>
    <div className="va-tf"><span>{t("Øst")}</span><span style={{ display: "flex", gap: 6, alignItems: "center" }}><input type="number" step={0.001} value={v.ost} style={{ width: 170 }} onChange={(e) => settV({ ...v, ost: e.target.value })} /><i>m</i></span></div>
    <div className="va-tf"><span>{t("Høyde (NN2000)")}</span><span style={{ display: "flex", gap: 6, alignItems: "center" }}><input type="number" step={0.01} value={v.hoyde} style={{ width: 170 }} onChange={(e) => settV({ ...v, hoyde: e.target.value })} /><i>m</i></span></div>
    <div className="va-tf"><span>{t("Rotasjon")}</span><span style={{ display: "flex", gap: 6, alignItems: "center" }}><input type="number" step={0.0001} value={v.rotasjon} style={{ width: 170 }} onChange={(e) => settV({ ...v, rotasjon: e.target.value })} /><i>°</i></span></div>
    <p className="va-tom">{t("Rotasjonen er vinkelen fra kartets øst-akse til prosjektets x-akse, mot klokka.")}</p>
    {konv != null && <p className="va-tom">{t("Forslaget tar med meridiankonvergensen ({0}°) og nordvinkelen i prosjektinformasjonen.", String(konv).replace(".", ","))}</p>}
    {feil && <p style={{ color: "#dc2626" }}>{feil}</p>}
    <div className="va-rad"><button onClick={() => void foresla()}>{t("Foreslå fra breddegrad og lengdegrad")}</button>
      {g.satt && <button onClick={async () => { const r = await kjor("fjernGeoreferanse", {}); if (r) { endret(r); lukk(); } }}>{t("Fjern")}</button>}</div>
    <div className="va-rad" style={{ justifyContent: "flex-end" }}><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" disabled={!v.ost || !v.nord} onClick={() => void lagre()}>{t("Lagre")}</button></div>
  </div></div>;
}

function FaseDialog({ lukk, kjor, endret }: { lukk: () => void; kjor: (cmd: string, args?: unknown) => Promise<any>; endret: (v: any) => void }) {
  const [liste, settListe] = useState<string[]>([]); const [aktiv, settAktiv] = useState(0); const [feil, settFeil] = useState("");
  useEffect(() => { void window.vidde.motor("faser", {}).then((r: any) => { if (r?.ok) { settListe(r.result.faser); settAktiv(r.result.aktiv); } }); }, []);
  const lagre = async () => { settFeil(""); const r = await kjor("settFaser", { faser: liste, aktiv }); if (r) { endret(r); lukk(); } else settFeil(t("Kunne ikke lagre fasene")); };
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 520 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Faser")}</h3>
    <p className="va-tom">{t("Fasene i rekkefølge. Hver del bygges i én fase og kan rives i en senere. Nye deler havner i den aktive fasen. Tegninger og visninger velger fase og filter under Renovering.")}</p>
    {liste.map((f, i) => <div key={i} className="va-rad">
      <label title={t("Aktiv fase")}><input type="radio" checked={aktiv === i} onChange={() => settAktiv(i)} /></label>
      <input value={f} onChange={(e) => settListe(liste.map((x, j) => j === i ? e.target.value : x))} style={{ flex: 1 }} />
      {i === liste.length - 1 && liste.length > 1 && <button onClick={() => { settListe(liste.slice(0, -1)); settAktiv(Math.min(aktiv, liste.length - 2)); }}>{t("Fjern")}</button>}
    </div>)}
    <div className="va-rad"><button onClick={() => settListe([...liste, t("Fase {0}", liste.length)])}>{t("Ny fase")}</button></div>
    {feil && <p style={{ color: "#dc2626" }}>{feil}</p>}
    <div className="va-rad" style={{ justifyContent: "flex-end" }}><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={() => void lagre()}>{t("Lagre")}</button></div>
  </div></div>;
}

function VisningsmalDialog({ lukk, endret }: { lukk: () => void; endret: (v: any[]) => void }) {
  const [maler, settMaler] = useState<any[]>([]); const [vis, settVis] = useState<any[]>([]);
  const [valgtMal, settValgtMal] = useState(""); const [kryss, settKryss] = useState<string[]>([]);
  const [nyFra, settNyFra] = useState(""); const [nyNavn, settNyNavn] = useState(""); const [feil, settFeil] = useState("");
  const svar = (r: any) => { if (!r?.ok) { settFeil(String(r?.error || "")); return; } settFeil(""); if (r.result?.maler) settMaler(r.result.maler); if (r.result?.visninger) { settVis(r.result.visninger); endret(r.result.visninger); } };
  useEffect(() => { void window.vidde.motor("visningsmaler", {}).then(svar); void window.vidde.motor("visninger", {}).then((r: any) => r?.ok && settVis(r.result.visninger)); }, []);
  const m = maler.find((x) => x.navn === valgtMal);
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 640 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Visningsmaler")}</h3>
    <p className="va-tom">{t("En mal holder synlige lag, pennsett, målestokk og snitthøyde. Visninger som bruker malen, følger den når malen endres. Endrer du en visning selv, slipper den malen.")}</p>
    <div className="va-rad"><label>{t("Ny mal fra visning")} <select value={nyFra} onChange={(e) => settNyFra(e.target.value)}><option value="">–</option>{vis.map((v) => <option key={v.navn} value={v.navn}>{v.navn}</option>)}</select></label>
      <input placeholder={t("Navn på malen")} value={nyNavn} onChange={(e) => settNyNavn(e.target.value)} />
      <button disabled={!nyFra || !nyNavn.trim()} onClick={async () => { svar(await window.vidde.motor("malFraVisning", { visning: nyFra, navn: nyNavn.trim() })); settValgtMal(nyNavn.trim()); settNyNavn(""); }}>{t("Opprett")}</button></div>
    <div className="va-rad"><label>{t("Mal")} <select value={valgtMal} onChange={(e) => { settValgtMal(e.target.value); const mm = maler.find((x) => x.navn === e.target.value); settKryss(mm ? mm.brukes : []); }}><option value="">–</option>{maler.map((x) => <option key={x.navn} value={x.navn}>{x.navn}</option>)}</select></label>
      {m && <span className="va-tom">{t("1:{0} · {1} lag · pennsett {2}", m.skala || 100, (m.synligeLag || []).length, m.pennsett || "–")}</span>}
      {m && <button onClick={async () => { svar(await window.vidde.motor("slettVisningsmal", { navn: m.navn })); settValgtMal(""); }}>{t("Slett")}</button>}</div>
    {m && <>
      <div style={{ maxHeight: 220, overflow: "auto", border: "1px solid var(--va-kant)", padding: 6 }}>
        {vis.map((v) => <label key={v.navn} style={{ display: "block" }}><input type="checkbox" checked={kryss.includes(v.navn)} onChange={(e) => settKryss(e.target.checked ? [...kryss, v.navn] : kryss.filter((x) => x !== v.navn))} /> {v.navn}{v.mal ? <i> · {t("mal")}: {v.mal}</i> : null}</label>)}
      </div>
      <div className="va-rad"><button className="hoved" disabled={!kryss.length} onClick={async () => svar(await window.vidde.motor("brukVisningsmal", { navn: m.navn, visninger: kryss }))}>{t("Bruk malen på {0} visninger", kryss.length)}</button>
        <button disabled={!kryss.length} onClick={async () => svar(await window.vidde.motor("brukVisningsmal", { navn: null, visninger: kryss }))}>{t("Koble fra malen")}</button></div>
    </>}
    {feil && <p style={{ color: "#dc2626" }}>{t(feil)}</p>}
    <div className="va-rad" style={{ justifyContent: "flex-end" }}><button onClick={lukk}>{t("Lukk")}</button></div>
  </div></div>;
}

function ByggegropFane() {
  const [d, settD] = useState<any>(undefined);
  const [bk, settBk] = useState(-0.3); const [ar, settAr] = useState(0.5); const [sk, settSk] = useState(1.0);
  const [feil, settFeil] = useState("");
  const n = (x: number) => String(x).replace(".", ",");
  const hent = () => void window.vidde.motor("byggegropData", {}).then((r: any) => { const v = r?.ok ? r.result : null; settD(v); if (v) { settBk(v.bunnkote); settAr(v.arbeidsrom); settSk(v.skraning); } });
  useEffect(hent, []);
  if (d === undefined) return null;
  const lag = async () => { settFeil(""); const r = await window.vidde.motor("byggegrop", { bunnkote: bk, arbeidsrom: ar, skraning: sk });
    if (!r?.ok) { settFeil(String(r?.error || t("Kunne ikke lage byggegropen"))); return; } window.dispatchEvent(new Event("va-last-hele")); hent(); };
  return <>
    <p className="va-tom">{t("Terrenget graves ut under bygget med flat bunn, arbeidsrom rundt og skråninger opp til terrenget. Skråningen er horisontal lengde per meter høyde (1 = 1:1). Geoteknikeren bestemmer skråningene.")}</p>
    <div className="va-rad"><label>{t("Bunnkote")} <input type="number" step={0.05} value={bk} style={{ width: 80 }} onChange={(x) => settBk(Number(x.target.value))} /> m</label>
      <label>{t("Arbeidsrom")} <input type="number" step={0.1} value={ar} style={{ width: 70 }} onChange={(x) => settAr(Number(x.target.value))} /> m</label>
      <label>{t("Skråning 1:")} <input type="number" step={0.1} value={sk} style={{ width: 70 }} onChange={(x) => settSk(Number(x.target.value))} /></label></div>
    <div className="va-rad"><button className="hoved" onClick={() => void lag()}>{d ? t("Oppdater byggegropen") : t("Lag byggegrop under bygget")}</button>
      {d && <button onClick={async () => { await window.vidde.motor("fjernByggegrop", {}); window.dispatchEvent(new Event("va-last-hele")); hent(); }}>{t("Fjern")}</button>}</div>
    {feil && <p style={{ color: "#dc2626" }}>{t(feil)}</p>}
    {d && <p>{t("Uttak {0} m³ (faste masser) · bunn {1} m² · åpning i terrenget {2} m²", n(d.volum), n(d.areal), n(d.toppareal))}</p>}
  </>;
}

function FallFane() {
  const [a, settA] = useState<any>(null);
  const [minfall, settMinfall] = useState(2); const [bredde, settBredde] = useState(3);
  useEffect(() => { void window.vidde.motor("fallanalyse", { minfall: minfall / 100, bredde }).then((r: any) => settA(r?.ok ? r.result : null)); }, [minfall, bredde]);
  if (!a) return null;
  const n = (x: number) => String(Math.round(x * 1000) / 10).replace(".", ",");
  return <>
    <p className="va-tom">{t("Fallet bort fra bygget måles langs fasadene, fra veggen og ut. Vanlig veiledning er minst 1:50 (2 %) de første 3 m – sjekk kravene i prosjektet.")}</p>
    <div className="va-rad"><label>{t("Minste fall")} <input type="number" step={0.5} value={minfall} style={{ width: 70 }} onChange={(x) => settMinfall(Number(x.target.value) || 0)} /> %</label>
      <label>{t("Avstand fra veggen")} <input type="number" step={0.5} value={bredde} style={{ width: 70 }} onChange={(x) => settBredde(Number(x.target.value) || 1)} /> m</label></div>
    {!a.fasader.length ? <p className="va-tom">{t("Trenger både yttervegger og terreng for å måle fallet.")}</p> : <>
      <p style={{ color: a.darlige ? "#dc2626" : "var(--ok, #16a34a)" }}>{a.darlige ? "⚠ " : "✓ "}{a.darlige ? t("{0} av {1} målepunkter langs fasadene har for lite fall bort fra bygget (minst {2} %).", a.darlige, a.fasader.length, n(a.minste ?? 0)) : t("Fallet bort fra bygget er minst {0} % rundt hele bygget.", n(a.minste ?? 0))}</p>
      {a.darlige > 0 && <p className="va-tom">{t("Punktene vises som røde stiplede streker i situasjonsplanen.")}</p>}</>}
    <p>{t("{0} fallpiler på terrengflatene og {1} lavpunkter (LP) der vann kan bli stående – vist i situasjonsplanen.", a.piler.length, a.lavpunkter.length)}</p>
    {!!a.lavpunkter.length && <table className="va-tabell"><thead><tr><th>{t("Lavpunkt")}</th><th>X</th><th>Y</th><th>{t("Kote")}</th></tr></thead>
      <tbody>{a.lavpunkter.map((l: any, i: number) => <tr key={i}><td>LP {i + 1}</td><td>{n(l.p[0] / 100)}</td><td>{n(l.p[1] / 100)}</td><td>{String(l.kote).replace(".", ",")}</td></tr>)}</tbody></table>}
  </>;
}

function MuaFane({ vis }: { vis: (id: string) => void }) {
  const [u, settU] = useState<any>(null);
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  const hent = () => void window.vidde.motor("mua", {}).then((r: any) => settU(r?.ok ? r.result : null));
  useEffect(hent, []);
  if (!u) return null;
  const k = u.kriterier;
  const sett = async (kriterier: Record<string, unknown>) => { const r = await window.vidde.motor("settMuaKriterier", { kriterier }); if (r?.ok) settU(r.result); };
  const ARTER = [["gress", "Gress"], ["heller", "Belegningsstein"], ["grus", "Grus"], ["sand", "Sand"], ["plen_kunst", "Kunstgress"], ["asfalt", "Asfalt"], ["fjell", "Fjell i dagen"], ["vann", "Vann"]];
  const valgt = new Set(String(k.arter).split(","));
  const ls = { display: "flex", alignItems: "center", gap: 6 } as const;
  const tall = (felt: string, navn: string, enhet: string, faktor = 1) => <label style={ls} key={felt}><span style={{ minWidth: 150 }}>{t(navn)}</span>
    <input type="number" style={{ width: 90 }} defaultValue={Math.round(k[felt] * faktor * 100) / 100} key={`${felt}${k[felt]}`} onBlur={(x) => { const v = Number(x.target.value) / faktor; if (v !== k[felt]) void sett({ [felt]: v }); }} /><small>{enhet}</small></label>;
  return <>
    <p className="va-tom">{t("Kriteriene står i planbestemmelsene for tomten og varierer fra kommune til kommune. Sett dem her – ViddeArch har ingen faste krav.")}</p>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, margin: "8px 0" }}>{tall("minBredde", "Minste bredde", "m")}{tall("maksHelning", "Største helning", "%", 100)}{tall("kravPerEnhet", "Krav per boenhet", "m²")}
      <label style={ls}><span style={{ minWidth: 150 }}>{t("Boenheter")}</span><input type="number" style={{ width: 90 }} defaultValue={u.enheter} key={`e${u.enheter}`} onBlur={(x) => { const v = Number(x.target.value); if (v !== u.enheter) void sett({ enheter: v }); }} /></label></div>
    <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 14px", margin: "6px 0" }}>{ARTER.map(([a, nv]) => <label key={a} style={{ ...ls, whiteSpace: "nowrap" }}><input type="checkbox" style={{ width: "auto", height: "auto" }} checked={valgt.has(a)} onChange={(x) => {
      const ny = new Set(valgt); if (x.target.checked) ny.add(a); else ny.delete(a); void sett({ arter: [...ny].join(",") }); }} />{t(nv)}</label>)}</div>
    {!u.rader.length ? <p className="va-tom">{t("Ingen terrengflater. Tegn terrengflater for utearealene.")}</p> :
      <table className="va-tabell"><thead><tr><th>{t("Flate")}</th><th>{t("Areal")}</th><th>{t("Teller som MUA")}</th><th>{t("Trukket fra")}</th><th></th></tr></thead><tbody>
        {u.rader.map((r: any) => <tr key={r.id}><td>{t(r.navn)}</td><td>{n(r.areal)} m²</td><td>{n(r.mua)} m²</td>
          <td>{r.grunn === "type" ? t("Typen teller ikke") : r.grunn.split("/").filter(Boolean).map((g: string) => t(g === "bratt" ? "For bratt" : "For smal")).join(", ")}</td>
          <td><button className="va-lenke" onClick={() => vis(r.id)}>{t("Vis")}</button></td></tr>)}</tbody></table>}
    <p><b>{t("Uteoppholdsareal: {0} m²", n(u.sum))}</b>{u.krav != null && <span style={{ color: u.oppfylt ? "var(--ok, #16a34a)" : "#dc2626" }}> – {u.oppfylt ? "✓ " : "⚠ "}{t("krav {0} m² ({1} boenheter)", n(u.krav), u.enheter)}</span>}</p>
  </>;
}

function Larkdialog({ fane: start, lukk }: { fane: string; lukk: () => void }) {
  const [fane, settFane] = useState(start);
  const [m, settM] = useState<any>(null);
  const [l, settL] = useState<any>(null);
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  useEffect(() => { void window.vidde.motor("masseberegning", {}).then((r: any) => settM(r?.ok ? r.result : null)); void window.vidde.motor("landskapsliste", {}).then((r: any) => settL(r?.ok ? r.result : null)); }, []);
  const vis = (id: string) => (window as any).__vaFlate?.settValgt?.([id]);
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 640, maxHeight: "86vh", overflow: "auto" }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Landskap (LARK)")}</h3>
    <div className="va-rad"><button className={fane === "masseberegning" ? "hoved" : ""} onClick={() => settFane("masseberegning")}>{t("Masseberegning")}</button>
      <button className={fane === "landskapsliste" ? "hoved" : ""} onClick={() => settFane("landskapsliste")}>{t("Beplantning og mengder")}</button>
      <button className={fane === "mua" ? "hoved" : ""} onClick={() => settFane("mua")}>{t("Uteoppholdsareal (MUA)")}</button>
      <button className={fane === "fallanalyse" ? "hoved" : ""} onClick={() => settFane("fallanalyse")}>{t("Fall og overvann")}</button>
      <button className={fane === "byggegrop" ? "hoved" : ""} onClick={() => settFane("byggegrop")}>{t("Byggegrop")}</button></div>
    {fane === "byggegrop" && <ByggegropFane />}
    {fane === "mua" && <MuaFane vis={vis} />}
    {fane === "fallanalyse" && <FallFane />}
    {fane === "masseberegning" && m && <>
      {!m.rader.length ? <p className="va-tom">{t("Ingen planerte terrengflater. Tegn en terrengflate med «Planert (flat)», så regnes skjæring og fylling mot terrenget.")}</p> : <>
        <table className="va-tabell"><thead><tr><th>{t("Flate")}</th><th>{t("Areal")}</th><th>{t("Planert kote")}</th><th>{t("Skjæring")}</th><th>{t("Fyllmasse")}</th><th></th></tr></thead><tbody>
          {m.rader.map((r: any) => <tr key={r.id}><td>{t(r.navn)}{r.utenTerreng ? " ⚠" : ""}</td><td>{n(r.areal)} m²</td><td>{n(r.planert)}</td><td>{n(r.skjaering)} m³</td><td>{n(r.fylling)} m³</td>
            <td><button className="va-lenke" onClick={() => vis(r.id)}>{t("Vis")}</button></td></tr>)}
          <tr><td><b>{t("Sum")}</b></td><td></td><td></td><td><b>{n(m.skjaering)} m³</b></td><td><b>{n(m.fylling)} m³</b></td><td></td></tr></tbody></table>
        <p>{m.netto >= 0 ? t("Netto {0} m³ masse må tilføres.", n(m.netto)) : t("Netto {0} m³ masse til overs.", n(-m.netto))}</p>
        <p className="va-tom">{t("Faste masser mellom planert flate og terrenget, uten oppfluffing og komprimering. ⚠ = deler av flaten ligger utenfor terrenget.")}</p></>}
    </>}
    {fane === "landskapsliste" && l && <>
      <h4>{t("Beplantning")}</h4>
      {!l.planter.length ? <p className="va-tom">{t("Ingen trær, busker eller hekker.")}</p> :
        <table className="va-tabell"><thead><tr><th>{t("Art")}</th><th>{t("Antall")}</th><th>{t("Lengde")}</th></tr></thead><tbody>
          {l.planter.map((r: any) => <tr key={r.art}><td>{t(r.navn)}</td><td>{r.antall || ""}</td><td>{r.lengde ? `${n(r.lengde)} m` : ""}</td></tr>)}</tbody></table>}
      <h4>{t("Flater")}</h4>
      {!l.flater.length ? <p className="va-tom">{t("Ingen terrengflater.")}</p> :
        <table className="va-tabell"><thead><tr><th>{t("Flate")}</th><th>{t("Antall")}</th><th>{t("Areal")}</th></tr></thead><tbody>
          {l.flater.map((r: any) => <tr key={r.art}><td>{t(r.navn)}</td><td>{r.antall}</td><td>{n(r.areal)} m²</td></tr>)}</tbody></table>}
      <h4>{t("Kantstein, murer og gjerder")}</h4>
      {!l.linjer.length ? <p className="va-tom">{t("Ingen kantstein, murer eller gjerder.")}</p> :
        <table className="va-tabell"><thead><tr><th>{t("Del")}</th><th>{t("Antall")}</th><th>{t("Lengde")}</th><th>{t("Synlig murareal")}</th></tr></thead><tbody>
          {l.linjer.map((r: any) => <tr key={r.navn}><td>{t(r.navn)}</td><td>{r.antall}</td><td>{n(r.lengde)} m</td><td>{r.areal ? `${n(r.areal)} m²` : ""}</td></tr>)}</tbody></table>}
    </>}
    <div className="va-dialog-knapper"><button className="hoved" onClick={lukk}>{t("Ferdig")}</button></div>
  </div></div>;
}

function Lastdialog({ lukk, kjor }: { lukk: () => void; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [l, settL] = useState<any>(null);
  const [art, settArt] = useState<"dekke" | "tak">("dekke");
  const [cc, settCc] = useState(0.6);
  const [vinkel, settVinkel] = useState(30);
  const [tab, settTab] = useState<any>(null);
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  useEffect(() => { void window.vidde.motor("laster", {}).then((r: any) => settL(r?.ok ? r.result : null)); }, []);
  useEffect(() => { void window.vidde.motor("spenntabell", { art, cc, vinkel }).then((r: any) => settTab(r?.ok ? r.result : null)); }, [art, cc, vinkel, l]);
  if (!l) return null;
  const felt = (k: string, navn: string, enhet: string) => <label className="va-tf" key={k}><span>{t(navn)}</span>
    <input type="number" step="0.1" defaultValue={l[k]} onBlur={async (x) => { const v = Number(x.target.value); if (v !== l[k]) { const r = await kjor("settLaster", { laster: { [k]: v } }); if (r) settL(r.laster); } }} /><small>{enhet}</small></label>;
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 560 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Laster og spenntabell")}</h3>
    <div className="va-felt">{felt("egenlastDekke", "Egenlast dekke", "kN/m²")}{felt("nyttelast", "Nyttelast dekke", "kN/m²")}{felt("nedboyningDekke", "Nedbøyning dekke L /", "")}
      {felt("egenlastTak", "Egenlast tak", "kN/m²")}{felt("snolast", "Snølast på mark (sk)", "kN/m²")}{felt("nedboyningTak", "Nedbøyning tak L /", "")}</div>
    <div className="va-rad"><select value={art} onChange={(x) => settArt(x.target.value as any)}><option value="dekke">{t("Bjelkelag")}</option><option value="tak">{t("Sperrer")}</option></select>
      <select value={String(cc)} onChange={(x) => settCc(Number(x.target.value))}>{[0.3, 0.4, 0.6].map((v) => <option key={v} value={v}>c/c {Math.round(v * 1000)}</option>)}</select>
      {art === "tak" && <label className="va-tf"><span>{t("Takvinkel")}</span><input type="number" value={vinkel} onChange={(x) => settVinkel(Number(x.target.value))} /><small>°</small></label>}</div>
    {tab && <table className="va-tabell"><thead><tr><th>{t("Dimensjon")}</th><th>{t("Største spenn")}</th><th>{t("Styrende")}</th></tr></thead><tbody>
      {tab.rader.map((r: any) => <tr key={r.dimensjon}><td>{r.dimensjon}</td><td>{n(r.spenn)} m</td><td>{t(r.styrende)}</td></tr>)}</tbody></table>}
    <p className="va-tom">{t("Egen beregning for fritt opplagte bjelker i C24 med jevnt fordelt last (bøyning og nedbøyning med kryp). Sperrespenn regnes vannrett. Veiledende – den som prosjekterer har ansvaret, og statiker skal kontrollere.")}</p>
    <div className="va-dialog-knapper"><button className="hoved" onClick={lukk}>{t("Ferdig")}</button></div>
  </div></div>;
}

/** Sløyfer og lekter på taket: av/på, lekteavstand og mengder. */
function Lektefelt({ id, d, kjor }: { id: string; d?: { cc: number; lekter?: number; sloyfer?: number; lopemeter?: number } | null; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  return <>
    <h4>{t("Sløyfer og lekter")}</h4>
    {!d ? <button onClick={() => kjor("lekter", { id })}>{t("Legg inn sløyfer og lekter")}</button> : <>
      <div className="va-rad"><span>{d.sloyfer} {t("sløyfer")} · {d.lekter} {t("lekter")} · {n(d.lopemeter)} lm</span></div>
      <label className="va-tf"><span>{t("Lekteavstand")}</span><select value={String(d.cc)} onChange={(x) => kjor("lekter", { id, cc: Number(x.target.value) })}>
        {[0.25, 0.3, 0.32, 0.35, 0.37, 0.4, 0.6].map((v) => <option key={v} value={v}>c/c {Math.round(v * 1000)}</option>)}</select></label>
      <button onClick={() => kjor("fjernLekter", { id })}>{t("Fjern sløyfer og lekter")}</button></>}
  </>;
}

/** Sperrer i taket: av/på, c/c og mengder. */
function Sperrefelt({ id, d, kjor }: { id: string; d?: { cc: number; sperrer?: number; vekslinger?: number; lopemeter?: number; dimensjon?: string; hanebjelker?: boolean; saltak?: boolean } | null; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  return <>
    <h4>{t("Sperrer")}</h4>
    {!d ? <button onClick={() => kjor("sperrer", { id })}>{t("Legg inn sperrer")}</button> : <>
      <div className="va-rad"><span>{d.dimensjon} · {d.sperrer} {t("sperrer")} · {d.vekslinger} {t("vekslinger")} · {n(d.lopemeter)} lm</span></div>
      <label className="va-tf"><span>{t("Senteravstand")}</span><select value={String(d.cc)} onChange={(x) => kjor("sperrer", { id, cc: Number(x.target.value) })}>
        {[0.3, 0.4, 0.6, 0.9, 1.2].map((v) => <option key={v} value={v}>c/c {Math.round(v * 1000)}</option>)}</select></label>
      {d.saltak && <label className="va-hake" title={t("Vannrett bjelke mellom motstående sperrer en tredjedel ned fra mønet")}><span></span><input type="checkbox" checked={!!d.hanebjelker} onChange={(x) => kjor("sperrer", { id, cc: d.cc, hanebjelker: x.target.checked })} />{t("Hanebjelker")}</label>}
      <div className="va-rad"><button onClick={() => lagRammeplan(id, t("Sperreplan"))}>{t("Sperreplan (PDF)")}</button>
      <button onClick={() => kjor("fjernSperrer", { id })}>{t("Fjern sperrer")}</button></div>
      <Spennkontroll id={id} nokkel={`${d.dimensjon}|${d.cc}|${d.lopemeter}`} kjor={kjor} /></>}
  </>;
}

/** Stenderverk i veggen: av/på, c/c og mengder. */
function Stenderverkfelt({ id, d, kjor }: { id: string; d?: { cc: number; stendere?: number; lopemeter?: number; dimensjon?: string; maksElement?: number; skjoter?: number[]; elementnr?: string; egetNr?: boolean } | null; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  return <>
    <h4>{t("Stenderverk")}</h4>
    {!d ? <button onClick={() => kjor("stenderverk", { ids: [id] })}>{t("Legg inn stenderverk")}</button> : <>
      <div className="va-rad"><span>{d.dimensjon} · {d.stendere} {t("stendere")} · {n(d.lopemeter)} lm</span></div>
      <label className="va-tf"><span>{t("Senteravstand")}</span><select value={String(d.cc)} onChange={(x) => kjor("stenderverk", { ids: [id], cc: Number(x.target.value) })}>
        {[0.3, 0.4, 0.6, 0.9, 1.2].map((v) => <option key={v} value={v}>c/c {Math.round(v * 1000)}</option>)}</select></label>
      <label className="va-tf" title={t("Gjelder alle vegger i prosjektet. Elementene skjøtes aldri i en åpning.")}><span>{t("Største elementlengde")}</span><select value={String(d.maksElement || 0)} onChange={(x) => kjor("settRammeverk", { maksElement: Number(x.target.value) })}>
        {[0, 2.4, 3.6, 4.8, 6, 7.2, 8.4, 9.6, 12].map((v) => <option key={v} value={v}>{v ? `${String(v).replace(".", ",")} m` : t("Veggene deles ikke")}</option>)}</select></label>
      {!!(d.skjoter || []).length && <div className="va-rad"><span>{(d.skjoter || []).length + 1} {t("elementer")}</span></div>}
      <label className="va-tf" title={t("Tomt felt gir automatisk nummer (V1, V2 …)")}><span>{t("Elementnr.")}</span><input key={`${id}-${d.elementnr}`} defaultValue={d.egetNr ? d.elementnr : ""} placeholder={d.elementnr || ""}
        onBlur={(x) => { const v = x.target.value.trim(); if (v !== (d.egetNr ? d.elementnr : "")) kjor("settElementnummer", { id, nr: v }); }} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /></label>
      <div className="va-rad"><button onClick={async () => { const r = await window.vidde.motor("elementtegningerVegg", { id }); const x = (r as any)?.result || r; if (x?.sider?.length) { const sti = await window.vidde.lagPdf(x.sider.map((s: any) => ({ svg: s.svg, w: s.w, h: s.h })), `${t("Elementtegning")}.pdf`); if (sti) window.dispatchEvent(new CustomEvent("va-melding", { detail: t("Lagret") + ": " + sti })); } }}>{t("Elementtegning (PDF)")}</button>
      <button onClick={() => kjor("fjernStenderverk", { ids: [id] })}>{t("Fjern stenderverk")}</button></div></>}
  </>;
}

/** Snøfangere, stigetrinn til pipa og gesims/kassebord på taket. */
function Takutstyrfelt({ id, d, g, kjor }: { id: string; d: Record<string, any>; g?: { art: string; tykkelse: number; last: number } | null; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const rad = (art: string, navn: string, cmd: string, ekstra: React.ReactNode) => <div className="va-rad" style={{ alignItems: "center", gap: 6 }}>
    <span style={{ flex: 1 }}>{t(navn)}{ekstra}</span>
    {d[art] ? <button onClick={() => kjor("fjernTakutstyr", { id, art })}>{t("Fjern")}</button> : <button onClick={() => kjor(cmd, { id })}>{t("Legg på")}</button>}
  </div>;
  const n = (x: unknown) => String(x ?? "").replace(".", ",");
  return <>
    <h4>{t("Takutstyr")}</h4>
    {rad("snofanger", "Snøfangere", "snofangere", d.snofanger ? ` · ${n(d.snofanger.Lengde)} m` : "")}
    {d.snofanger && <label className="va-tf"><span>{t("Fra takfoten")}</span><select value={String(d.snofanger.Avstand)} onChange={(x) => kjor("snofangere", { id, avstand: Number(x.target.value), rader: d.snofanger.Rader })}>
      {[0.3, 0.45, 0.6, 0.8, 1.0, 1.2].map((v) => <option key={v} value={v}>{Math.round(v * 1000)} mm</option>)}</select></label>}
    {d.snofanger && <label className="va-tf"><span>{t("Rader")}</span><select value={String(d.snofanger.Rader)} onChange={(x) => kjor("snofangere", { id, avstand: d.snofanger.Avstand, rader: Number(x.target.value) })}>
      {[1, 2, 3].map((v) => <option key={v} value={v}>{v}</option>)}</select></label>}
    {rad("stigetrinn", "Stigetrinn til pipe", "stigetrinn", d.stigetrinn ? ` · ${d.stigetrinn.Trinn} ${t("trinn")}` : "")}
    {rad("kassebord", "Gesims/kassebord", "kassebord", d.kassebord ? ` · ${n(d.kassebord.Areal)} m²` : "")}
    {g && <>
      <h4>{t(g.art === "sedum" ? "Sedumtak" : "Torvtak")}</h4>
      <div className="va-rad"><span>{t("Grønt sjikt")}: {Math.round(g.tykkelse * 1000)} mm · {t("vannmettet egenvekt")} {n(g.last)} kN/m²</span></div>
      {rad("torvlist", "Torvlist med kroker", "torvlist", d.torvlist ? ` · ${n(d.torvlist.Lengde)} m · ${d.torvlist.Kroker} ${t("kroker")}` : "")}
    </>}
  </>;
}

/** Forkantbord og vindskier langs takkantene. */
type Bord = { hoyde: number | null; tykkelse: number; lengde?: number } | null;
function Kantbordfelt({ id, d, kjor }: { id: string; d: { forkant?: Bord; vindski?: Bord; hoyde: number | null; tykkelse: number } | null; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const fk = d?.forkant ?? null, vs = d?.vindski ?? null;
  const send = (x: { forkant?: boolean; vindski?: boolean; fH?: number | null; vH?: number | null; fT?: number; vT?: number }) => {
    const forkant = x.forkant ?? !!fk, vindski = x.vindski ?? !!vs;
    if (!forkant && !vindski) return kjor("fjernKantbord", { id });
    return kjor("kantbord", { id, forkant, vindski, forkantHoyde: x.fH !== undefined ? x.fH : fk?.hoyde ?? null, vindskiHoyde: x.vH !== undefined ? x.vH : vs?.hoyde ?? null,
      forkantTykkelse: x.fT ?? fk?.tykkelse ?? 0.023, vindskiTykkelse: x.vT ?? vs?.tykkelse ?? 0.023 });
  };
  const BREDDER = [98, 123, 148, 173, 198, 223, 248, 298];
  const rad = (navn: string, b: Bord, paa: (v: boolean) => void, h: (v: number | null) => void, tk: (v: number) => void) => <>
    <label className="va-hake"><input type="checkbox" checked={!!b} onChange={(e) => paa(e.target.checked)} />{t(navn)}{b?.lengde ? ` · ${Number(b.lengde).toLocaleString("nb-NO")} m` : ""}</label>
    {b && <label className="va-tf"><span>{t("Bordbredde")}</span><select value={b.hoyde == null ? "" : String(Math.round(b.hoyde * 1000))} onChange={(e) => h(e.target.value === "" ? null : Number(e.target.value) / 1000)}>
      <option value="">{t("Automatisk (dekker endeflaten)")}</option>{BREDDER.map((v) => <option key={v} value={v}>{v} mm</option>)}</select></label>}
    {b && <MmFelt tittel="Tykkelse" verdi={b.tykkelse} send={tk} />}
  </>;
  return <>
    <h4>{t("Forkantbord og vindskier")}</h4>
    {!d && <p className="va-dempet"><small>{t("Forkantbord langs takfoten og vindskier langs gavlene, utenpå takets endeflate. Lengdene kommer med i mengdene.")}</small></p>}
    {!d && <button onClick={() => send({ forkant: true, vindski: true })}>{t("Legg på forkantbord og vindskier")}</button>}
    {d && <>
      {rad("Forkantbord", fk, (v) => send({ forkant: v }), (v) => send({ fH: v }), (v) => send({ fT: v }))}
      {rad("Vindski", vs, (v) => send({ vindski: v }), (v) => send({ vH: v }), (v) => send({ vT: v }))}
      <button onClick={() => kjor("fjernKantbord", { id })}>{t("Fjern forkantbord og vindskier")}</button>
    </>}
  </>;
}

/** Attikk langs kanten av flate tak. */
function Attikkfelt({ id, d, kjor }: { id: string; d: { hoyde: number; tykkelse: number } | null; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const lag = (x: Record<string, unknown>) => kjor("attikk", { id, ...(d || {}), ...x });
  return <>
    <h4>{t("Attikk")}</h4>
    {!d && <><p className="va-dempet"><small>{t("Lav vegg langs takkanten med beslag på toppen, minst 300 mm over takflaten så tekkingen kan brettes opp.")}</small></p>
      <button onClick={() => lag({})}>{t("Legg på attikk")}</button></>}
    {d && <>
      <MmFelt tittel="Høyde over taket" verdi={d.hoyde} send={(v) => lag({ hoyde: v })} />
      <MmFelt tittel="Tykkelse" verdi={d.tykkelse} send={(v) => lag({ tykkelse: v })} />
      <button onClick={() => kjor("fjernAttikk", { id })}>{t("Fjern attikk")}</button>
    </>}
  </>;
}

/** Solcellepaneler på én takflate: antall og effekt vises, flaten kan byttes. */
function Solcellefelt({ id, d, kjor }: { id: string; d: { flate: number | null; staende: boolean; bredde: number; hoyde: number; kant: number; watt: number; antall: number; kwp: number } | null; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [flater, settFlater] = useState(0);
  const lag = async (x: Record<string, unknown>) => { const r = await kjor("solceller", { id, ...(d ? { flate: d.flate, staende: d.staende, bredde: d.bredde, hoyde: d.hoyde, kant: d.kant, watt: d.watt } : {}), ...x }); if (r?.flater) settFlater(r.flater); };
  return <>
    <h4>{t("Solceller")}</h4>
    {!d && <><p className="va-dempet"><small>{t("Fyller takflaten som vender mest mot sør med paneler, med fri kant rundt og utenom piper og takvinduer.")}</small></p>
      <button onClick={() => lag({})}>{t("Legg på solceller")}</button></>}
    {d && <>
      <p className="va-dempet"><small>{t("{0} paneler, {1} kWp", d.antall, String(d.kwp).replace(".", ","))}</small></p>
      <label><span>{t("Takflate")}</span><select value={d.flate == null ? "" : String(d.flate)} onChange={(x) => lag({ flate: x.target.value === "" ? null : Number(x.target.value) })}>
        <option value="">{t("Mest mot sør")}</option>{Array.from({ length: Math.max(flater, (d.flate ?? 0) + 1) }, (_, i) => <option key={i} value={i}>{t("Flate {0}", i + 1)}</option>)}</select></label>
      <label><span>{t("Retning")}</span><select value={d.staende ? "1" : "0"} onChange={(x) => lag({ staende: x.target.value === "1" })}><option value="1">{t("Stående")}</option><option value="0">{t("Liggende")}</option></select></label>
      <MmFelt tittel="Panelbredde" verdi={d.bredde} send={(v) => lag({ bredde: v })} />
      <MmFelt tittel="Panelhøyde" verdi={d.hoyde} send={(v) => lag({ hoyde: v })} />
      <MmFelt tittel="Fri kant" verdi={d.kant} send={(v) => lag({ kant: v })} />
      <MmFelt tittel="Effekt per panel" verdi={d.watt} enhet="W" skala={1} send={(v) => lag({ watt: v })} />
      <button onClick={() => kjor("fjernSolceller", { id })}>{t("Fjern solceller")}</button>
    </>}
  </>;
}

/** Takrenner og nedløp langs takfoten. */
function Takrennefelt({ id, d, kjor, flatt }: { id: string; d: { diameter: number; nedlop: number } | null; kjor: (cmd: string, args?: unknown) => Promise<any>; flatt: boolean }) {
  const lag = (x: Record<string, unknown>) => kjor("takrenner", { id, diameter: d?.diameter ?? 0.125, nedlop: d?.nedlop ?? 0.075, ...x });
  return <>
    <h4>{t("Takrenner")}</h4>
    {!d && <><p className="va-dempet"><small>{flatt ? t("Flate tak får renner rundt hele kanten. Bruk sluk på taket hvis vannet skal ledes innvendig.") : t("Renner langs takfoten og nedløp ned til bakken (ett nedløp per renne, to når rennen er over 12 m).")}</small></p>
      <button onClick={() => lag({})}>{t("Legg på takrenner")}</button></>}
    {d && <>
      <label><span>{t("Renne")}</span><select value={Math.round(d.diameter * 1000)} onChange={(x) => lag({ diameter: Number(x.target.value) / 1000 })}>
        {[100, 125, 150, 180].map((n) => <option key={n} value={n}>Ø{n} mm</option>)}</select></label>
      <label><span>{t("Nedløp")}</span><select value={Math.round(d.nedlop * 1000)} onChange={(x) => lag({ nedlop: Number(x.target.value) / 1000 })}>
        {[63, 75, 90, 110].map((n) => <option key={n} value={n}>Ø{n} mm</option>)}</select></label>
      <button onClick={() => kjor("fjernTakrenner", { id })}>{t("Fjern takrenner")}</button>
    </>}
  </>;
}

/** Felles: tallfelt i mm som sender ved Enter/forlat og velger den nye delen etterpå (delen bygges på nytt). */
function MmFelt({ tittel, verdi, send, enhet = "mm", skala = 1000 }: { tittel: string; verdi: number; send: (v: number) => void; enhet?: string; skala?: number }) {
  const [v, settV] = useState(String(Math.round(verdi * skala)));
  useEffect(() => { settV(String(Math.round(verdi * skala))); }, [verdi]);
  return <label><span>{t(tittel)}</span><input type="number" value={v} onChange={(x) => settV(x.target.value)}
    onBlur={() => { const n = parseFloat(v); if (!isNaN(n) && Math.abs(n / skala - verdi) > 1e-6) send(n / skala); }}
    onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>{enhet}</i></label>;
}
const velgNy = (r: any) => { if (r?.id) setTimeout(() => (window as any).__vaFlate?.settValgt([r.id]), 50); };

/** Trappen kan endres etter plassering: bredde, høyde og største opptrinn. Trinnene regnes ut på nytt (trappeformelen vises). */
function Trappfelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const d = (e as any).trapp as { bredde: number; hoyde: number; maksOpptrinn: number; trinn?: number; opptrinn?: number; inntrinn?: number; punkter?: number[][]; vendetrinn?: number };
  const endre = async (x: Record<string, unknown>) => velgNy(await kjor("endreTrapp", { id: e.id, ...x }));
  const formel = d.opptrinn && d.inntrinn ? 2 * d.opptrinn + d.inntrinn : null;
  return <>
    <MmFelt tittel="Bredde" verdi={d.bredde} send={(v) => endre({ bredde: v })} />
    <MmFelt tittel="Høyde" verdi={d.hoyde} send={(v) => endre({ hoyde: v })} />
    <MmFelt tittel="Største opptrinn" verdi={d.maksOpptrinn} send={(v) => endre({ maksOpptrinn: v })} />
    {(d.punkter?.length || 0) > 2 && <label><span>{t("Hjørne")}</span><select value={String(d.vendetrinn || 0)} onChange={(x) => endre({ vendetrinn: Number(x.target.value) })}>
      <option value="0">{t("Repos")}</option><option value="2">{t("2 vendetrinn")}</option><option value="3">{t("3 vendetrinn")}</option><option value="4">{t("4 vendetrinn")}</option></select></label>}
    {d.trinn && <div><span>{t("Trinn")}</span><b>{d.trinn} × {Math.round((d.opptrinn || 0) * 1000)} / {Math.round((d.inntrinn || 0) * 1000)} mm</b></div>}
    {formel && <div title={t("Trappeformelen: 2 × opptrinn + inntrinn bør ligge mellom 600 og 640 mm")}><span>{t("2R + G")}</span><b style={{ color: formel < 0.6 || formel > 0.64 ? "#f59e0b" : undefined }}>{Math.round(formel * 1000)} mm</b></div>}
    {d.punkter && <Trapperekkverkfelt id={e.id} d={(e as any).trapperekkverk} kjor={kjor} />}
  </>;
}

/** Rekkverk som følger trappeløpene på skrå og går rundt reposet. */
function Trapperekkverkfelt({ id, d, kjor }: { id: string; d: { side: string; hoyde: number; fylling: string; materiale: string } | null; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const lag = (x: Record<string, unknown>) => kjor("trapperekkverk", { id, ...(d || {}), ...x });
  return <>
    <h4>{t("Rekkverk på trappen")}</h4>
    {!d && <><p className="va-dempet"><small>{t("Følger løpene på skrå, 900 mm over inntrinnsforkanten, og går rundt reposet på yttersiden av svingen.")}</small></p>
      <button onClick={() => lag({})}>{t("Legg på rekkverk")}</button></>}
    {d && <>
      <label><span>{t("Side")}</span><select value={d.side} onChange={(x) => lag({ side: x.target.value })}><option value="begge">{t("Begge sider")}</option><option value="venstre">{t("Venstre (sett oppover)")}</option><option value="hoyre">{t("Høyre (sett oppover)")}</option></select></label>
      <label><span>{t("Fylling")}</span><select value={d.fylling} onChange={(x) => lag({ fylling: x.target.value })}><option value="spiler">{t("Spiler")}</option><option value="ingen">{t("Bare håndløper")}</option></select></label>
      <label><span>{t("Materiale")}</span><select value={d.materiale} onChange={(x) => lag({ materiale: x.target.value })}><option value="stål">{t("Stål")}</option><option value="tre">{t("Tre")}</option></select></label>
      <MmFelt tittel="Høyde" verdi={d.hoyde} send={(v) => lag({ hoyde: v })} />
      <button onClick={() => kjor("fjernTrapperekkverk", { id })}>{t("Fjern rekkverket")}</button>
    </>}
  </>;
}

function Rekkverkfelt({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const d = (e as any).rekkverk as { hoyde: number };
  return <MmFelt tittel="Høyde" verdi={d.hoyde} send={async (v) => velgNy(await kjor("endreRekkverk", { id: e.id, hoyde: v }))} />;
}

/** D1 → D2, A → B: neste detaljnummer. */
function nesteDetalj(n: string) { const m = n.match(/^(.*?)(\d+)$/); return m ? m[1] + (parseInt(m[2]) + 1) : n + "2"; }


/** Angrehistorikk: liste over stegene, klikk et steg for å gå tilbake (eller fram) dit med ett klikk. */
function Historikkliste({ kjor, motor, av }: { kjor: (c: string, a?: any) => Promise<any>; motor: (c: string, a?: any) => Promise<any>; av: boolean }) {
  const [apen, settApen] = useState<{ x: number; y: number } | null>(null);
  const [h, settH] = useState<{ angre: string[]; gjorOm: string[] }>({ angre: [], gjorOm: [] });
  const apne = async (e: React.MouseEvent) => {
    if (apen) { settApen(null); return; }
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
    try { settH(await motor("historikk")); } catch { settH({ angre: [], gjorOm: [] }); }
    settApen({ x: r.left, y: r.bottom + 4 });
  };
  const ga = async (antall: number) => { settApen(null); if (antall) await kjor("angreTil", { antall }); };
  const angre = [...h.angre].reverse(); // nyeste først
  return <span className="va-nedtrekk">
    <button className="va-ikonknapp va-histknapp" disabled={av} onClick={apne} title={t("Angrehistorikk")}>▾</button>
    {apen && <div className="va-nedtrekk-panel va-historikk" style={{ left: apen.x, top: apen.y }} onMouseLeave={() => settApen(null)}>
      {h.gjorOm.length > 0 && <div className="va-hist-tittel">{t("Kan gjøres om")}</div>}
      {[...h.gjorOm].reverse().map((n, i, l) => <button key={"g" + i} className="va-hist-rad framtid" onClick={() => ga(-(l.length - i))} title={t("Gjør om hit")}>{t(n)}</button>)}
      <div className="va-hist-naa">{t("Nå")}</div>
      {angre.map((n, i) => <button key={"a" + i} className="va-hist-rad" onClick={() => ga(i + 1)} title={t("Angre hit")}>{t(n)}</button>)}
      {angre.length === 0 && <div className="va-hist-tom">{t("Ingenting å angre ennå.")}</div>}
    </div>}
  </span>;
}


/** Prosjektets nøkkelnotater: kode og tekst (for eksempel postnummer fra beskrivelsen). Etiketter viser koden, nøkkellisten forklarer den. */
function Nokkeldialog({ liste, lukk, lagre }: { liste: { kode: string; tekst: string }[]; lukk: () => void; lagre: (l: { kode: string; tekst: string }[]) => void }) {
  const [l, settL] = useState(liste.length ? liste : [{ kode: "", tekst: "" }]);
  const sett = (i: number, k: "kode" | "tekst", v: string) => settL(l.map((x, j) => (j === i ? { ...x, [k]: v } : x)));
  return <div className="va-dialog-bak" onClick={lukk}>
    <div className="va-dialog" style={{ width: 560 }} onClick={(e) => e.stopPropagation()}>
      <h3>{t("Nøkkelnotater")}</h3>
      <p className="va-tom">{t("Koder med tekst, for eksempel postnummer fra beskrivelsen. Etiketter med innhold «Nøkkelnotat» viser koden, og «Nøkkelliste» i Tegningsboken kan legges på arket.")}</p>
      <div className="va-nokler">
        {l.map((x, i) => <div key={i} className="va-rad">
          <input style={{ width: 90 }} placeholder={t("Kode")} value={x.kode} onChange={(e) => sett(i, "kode", e.target.value)} />
          <input style={{ flex: 1 }} placeholder={t("Tekst")} value={x.tekst} onChange={(e) => sett(i, "tekst", e.target.value)} />
          <button title={t("Fjern")} onClick={() => settL(l.filter((_, j) => j !== i))}>×</button></div>)}
      </div>
      <button className="va-lenke" onClick={() => settL([...l, { kode: "", tekst: "" }])}>+ {t("Ny kode")}</button>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={() => lagre(l)}>{t("Lagre")}</button></div>
    </div>
  </div>;
}

/** Tekststiler for prosjektet: høyde på arket, fet, kursiv og skrift. Tekster med stil følger endringene. */
function Tekststildialog({ motor, kjor, lukk }: { motor: (c: string, a?: any) => Promise<any>; kjor: (c: string, a?: any) => Promise<any>; lukk: () => void }) {
  const [liste, settListe] = useState<{ navn: string; hoyde: number; fet: boolean; kursiv: boolean; skrift: string }[]>([]);
  const [skrifter, settSkrifter] = useState<string[]>([]);
  useEffect(() => { motor("tekststiler").then((r: any) => { const x = r?.ok === false ? null : (r?.result ?? r); if (x) { settListe(x.stiler); settSkrifter(x.skrifter); } }); }, []);
  const endre = (i: number, x: Record<string, unknown>) => settListe(liste.map((s, j) => (j === i ? { ...s, ...x } : s)));
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 620 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Tekststiler")}</h3>
    <table className="va-tabell"><thead><tr><th>{t("Navn")}</th><th>{t("Høyde (mm på arket)")}</th><th>{t("Fet")}</th><th>{t("Kursiv")}</th><th>{t("Skrift")}</th><th /></tr></thead><tbody>
      {liste.map((s, i) => <tr key={i}>
        <td><input value={s.navn} onChange={(e) => endre(i, { navn: e.target.value })} /></td>
        <td><input type="number" step={0.1} value={s.hoyde} style={{ width: 70 }} onChange={(e) => endre(i, { hoyde: Number(e.target.value) })} /></td>
        <td><input type="checkbox" checked={s.fet} onChange={(e) => endre(i, { fet: e.target.checked })} /></td>
        <td><input type="checkbox" checked={s.kursiv} onChange={(e) => endre(i, { kursiv: e.target.checked })} /></td>
        <td><select value={s.skrift} onChange={(e) => endre(i, { skrift: e.target.value })}>{skrifter.map((f) => <option key={f} value={f}>{f || t("Standard")}</option>)}</select></td>
        <td><button onClick={() => settListe(liste.filter((_, j) => j !== i))}>✕</button></td></tr>)}
    </tbody></table>
    <div className="va-rad"><button onClick={() => settListe([...liste, { navn: t("Ny stil"), hoyde: 2.5, fet: false, kursiv: false, skrift: "" }])}>{t("Ny stil")}</button></div>
    <div className="va-rad va-slutt"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={async () => { const r = await kjor("settTekststiler", { liste }); if (r) lukk(); }}>{t("Lagre")}</button></div>
  </div></div>;
}

function TekststilVelger({ verdi, sett }: { verdi: string; sett: (v: string) => void }) {
  const [stiler, settStiler] = useState<string[]>([]);
  useEffect(() => { window.vidde.motor("tekststiler", {}).then((r: any) => { if (r?.ok) settStiler(r.result.stiler.map((x: any) => x.navn)); }); }, []);
  return <select value={verdi} onChange={(e) => sett(e.target.value)}>{stiler.map((n) => <option key={n} value={n}>{t(n)}</option>)}</select>;
}

function LinjetypeVelger({ verdi, sett }: { verdi: string; sett: (v: string) => void }) {
  const [typer, settTyper] = useState<string[]>(["Heltrukken"]);
  useEffect(() => { window.vidde.motor("linjetyper", {}).then((r: any) => { if (r?.ok) settTyper(r.result.typer.map((x: any) => x.navn)); }); }, []);
  return <select value={verdi} onChange={(e) => sett(e.target.value)}>{typer.map((n) => <option key={n} value={n}>{t(n)}</option>)}</select>;
}

/** Egne linjetyper: navn og strekmønster i mm på arket (strek, mellomrom …). De faste typene vises øverst. */
function Linjetypedialog({ kjor, lukk }: { kjor: (c: string, a?: any) => Promise<any>; lukk: () => void }) {
  const [faste, settFaste] = useState<{ navn: string; monster: number[] }[]>([]);
  const [egne, settEgne] = useState<{ navn: string; monster: string }[]>([]);
  useEffect(() => { window.vidde.motor("linjetyper", {}).then((r: any) => { if (r?.ok) { settFaste(r.result.typer.filter((x: any) => x.fast)); settEgne(r.result.typer.filter((x: any) => !x.fast).map((x: any) => ({ navn: x.navn, monster: x.monster.join(" ") }))); } }); }, []);
  const prov = (m: number[] | string) => { const a = Array.isArray(m) ? m : String(m).replace(/,/g, ".").split(/\s+/).filter(Boolean).map(Number); return <svg width="120" height="10"><line x1="2" y1="5" x2="118" y2="5" stroke="currentColor" strokeWidth="1.2" strokeDasharray={a.length ? a.map((v) => v * 3).join(" ") : undefined} /></svg>; };
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 560 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Linjetyper")}</h3>
    <table className="va-tabell"><tbody>
      {faste.map((x) => <tr key={x.navn}><td>{t(x.navn)}</td><td>{prov(x.monster)}</td><td /></tr>)}
      {egne.map((x, i) => <tr key={"e" + i}><td><input value={x.navn} onChange={(e) => settEgne(egne.map((y, j) => (j === i ? { ...y, navn: e.target.value } : y)))} /></td>
        <td><input value={x.monster} title={t("Strek og mellomrom i mm på arket, f.eks. 4 1 0,5 1")} onChange={(e) => settEgne(egne.map((y, j) => (j === i ? { ...y, monster: e.target.value } : y)))} /> {prov(x.monster)}</td>
        <td><button onClick={() => settEgne(egne.filter((_, j) => j !== i))}>✕</button></td></tr>)}
    </tbody></table>
    <div className="va-rad"><button onClick={() => settEgne([...egne, { navn: t("Ny linjetype"), monster: "4 1 0,5 1" }])}>{t("Ny linjetype")}</button></div>
    <div className="va-rad va-slutt"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={async () => { const r = await kjor("settLinjetyper", { egne }); if (r) lukk(); }}>{t("Lagre")}</button></div>
  </div></div>;
}

/** Attributtbehandler: henter tekststiler, linjetyper, lagkombinasjoner, materialer m.m. fra et annet prosjekt. */
function Attributtdialog({ sti, kjor, lukk }: { sti: string; kjor: (c: string, a?: any) => Promise<any>; lukk: () => void }) {
  const [kat, settKat] = useState<{ id: string; navn: string; elementer: string[]; finnes: string[] }[] | null>(null);
  const [valgt, settValgt] = useState<Record<string, boolean>>({});
  const [erstatt, settErstatt] = useState(false);
  const [feil, settFeil] = useState("");
  useEffect(() => { window.vidde.motor("attributterIFil", { sti }).then((r: any) => { if (r?.ok) { settKat(r.result.kategorier); settValgt(Object.fromEntries(r.result.kategorier.map((k: any) => [k.id, k.elementer.length > k.finnes.length]))); } else settFeil(feilTekst(r?.error || "").tekst); }); }, [sti]);
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 560 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Hent attributter fra prosjekt")}</h3>
    <div className="va-hint">{sti.split(/[\\/]/).pop()}</div>
    {feil && <div className="va-feil">{feil}</div>}
    {!kat && !feil && <div>{t("Leser fila …")}</div>}
    {kat && !kat.length && <div>{t("Fila har ingen attributter å hente")}</div>}
    {kat && kat.map((k) => <label key={k.id} className="va-rad" title={k.elementer.map((x) => t(x)).join(", ")}><input type="checkbox" checked={!!valgt[k.id]} onChange={(e) => settValgt({ ...valgt, [k.id]: e.target.checked })} />
      {t(k.navn)} <span className="va-hint">{t("{0} i fila, {1} med samme navn her", k.elementer.length, k.finnes.length)}</span></label>)}
    {kat && !!kat.length && <label className="va-rad"><input type="checkbox" checked={erstatt} onChange={(e) => settErstatt(e.target.checked)} />{t("Erstatt de som har samme navn")}</label>}
    <div className="va-rad va-slutt"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" disabled={!kat || !Object.values(valgt).some(Boolean)} onClick={async () => { const r = await kjor("hentAttributter", { sti, kategorier: Object.keys(valgt).filter((k) => valgt[k]), erstatt }); if (r) lukk(); }}>{t("Hent")}</button></div>
  </div></div>;
}

/** Masterark: felles maler for ark (arkstørrelse, tittelfelt, tittelstil, logo/bilder og faste tekster med autotekst som {prosjekt} og {side}). */
function Masterarkdialog({ motor, kjor, lukk }: { motor: (c: string, a?: any) => Promise<any>; kjor: (c: string, a?: any) => Promise<any>; lukk: () => void }) {
  const [liste, settListe] = useState<any[]>([]);
  const [auto, settAuto] = useState<string[]>([]);
  const [maler, settMaler] = useState<string[]>([]);
  const [i, settI] = useState(0);
  useEffect(() => {
    motor("masterark").then((r: any) => { settListe(r.master || []); settAuto(r.autotekst || []); });
    motor("tittelfeltmaler").then((r: any) => settMaler([...(r.innebygde || []), ...(r.egne || [])].map((m: any) => m.navn))).catch(() => {});
  }, []);
  const m = liste[i];
  const endre = (f: any) => settListe(liste.map((x, j) => (j === i ? { ...x, ...f } : x)));
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 760 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Masterark")}</h3>
    <div className="va-rad">
      <select value={i} onChange={(e) => settI(+e.target.value)} disabled={!liste.length}>{liste.map((x, j) => <option key={j} value={j}>{x.navn}</option>)}</select>
      <button onClick={() => { settListe([...liste, { navn: `${t("Masterark")} ${liste.length + 1}`, ark: "A2", tittelfelt: "", tittelstil: "standard", skalastav: true, tekster: [], bilder: [] }]); settI(liste.length); }}>{t("Nytt masterark")}</button>
      {m && <button onClick={() => { settListe(liste.filter((_, j) => j !== i)); settI(0); }}>{t("Slett")}</button>}
    </div>
    {m && <>
      <div className="va-rad">
        <label>{t("Navn")}<input value={m.navn} onChange={(e) => endre({ navn: e.target.value })} /></label>
        <label>{t("Ark")}<select value={m.ark} onChange={(e) => endre({ ark: e.target.value })}>{["A4", "A3", "A2", "A1", "A0"].map((x) => <option key={x}>{x}</option>)}</select></label>
        <label>{t("Tittelfelt")}<select value={m.tittelfelt || ""} onChange={(e) => endre({ tittelfelt: e.target.value })}><option value="">{t("Prosjektets aktive tittelfelt")}</option>{maler.map((n) => <option key={n} value={n}>{t(n)}</option>)}</select></label>
        <label>{t("Tegningstittel")}<select value={m.tittelstil || "standard"} onChange={(e) => endre({ tittelstil: e.target.value })}><option value="standard">{t("Standard")}</option><option value="nummer">{t("Med nummer")}</option><option value="ingen">{t("Ingen tittel")}</option></select></label>
        <label className="va-hake"><input type="checkbox" checked={m.skalastav !== false} onChange={(e) => endre({ skalastav: e.target.checked })} />{t("Skalastav")}</label>
      </div>
      <h4>{t("Faste tekster")}</h4>
      <div className="va-hint">{t("Autotekst: {0}", auto.map((a) => `{${a}}`).join(" "))}</div>
      <table className="va-tabell"><thead><tr><th>{t("Tekst")}</th><th>x (mm)</th><th>y (mm)</th><th>{t("Høyde")} (mm)</th><th>{t("Fet")}</th><th /></tr></thead><tbody>
        {(m.tekster || []).map((tx: any, j: number) => { const sett = (f: any) => endre({ tekster: m.tekster.map((y: any, k: number) => (k === j ? { ...y, ...f } : y)) });
          return <tr key={j}><td><input style={{ width: 300 }} value={tx.tekst} onChange={(e) => sett({ tekst: e.target.value })} /></td>
            {(["x", "y", "h"] as const).map((k) => <td key={k}><input style={{ width: 60 }} value={tx[k]} onChange={(e) => sett({ [k]: e.target.value.replace(",", ".") })} /></td>)}
            <td><input type="checkbox" checked={!!tx.fet} onChange={(e) => sett({ fet: e.target.checked })} /></td>
            <td><button onClick={() => endre({ tekster: m.tekster.filter((_: any, k: number) => k !== j) })}>✕</button></td></tr>; })}
      </tbody></table>
      <div className="va-rad"><button onClick={() => endre({ tekster: [...(m.tekster || []), { tekst: "{prosjekt} · {ark} · {side}/{antall}", x: 25, y: 17, h: 3, fet: false }] })}>{t("Ny tekst")}</button>
        <button onClick={async () => { const d = await (window as any).vidde.velgBilde(); if (d) endre({ bilder: [...(m.bilder || []), { id: Math.random().toString(36).slice(2, 10), data: d, x: 25, y: 14, b: 40, h: 20 }] }); }}>{t("Logo eller bilde …")}</button>
        {(m.bilder || []).map((b: any, j: number) => <span key={b.id || j}>{t("Bilde")} {j + 1} x<input style={{ width: 50 }} value={b.x} onChange={(e) => endre({ bilder: m.bilder.map((y: any, k: number) => (k === j ? { ...y, x: +e.target.value.replace(",", ".") || 0 } : y)) })} />
          y<input style={{ width: 50 }} value={b.y} onChange={(e) => endre({ bilder: m.bilder.map((y: any, k: number) => (k === j ? { ...y, y: +e.target.value.replace(",", ".") || 0 } : y)) })} />
          <button onClick={() => endre({ bilder: m.bilder.filter((_: any, k: number) => k !== j) })}>✕</button></span>)}
      </div>
    </>}
    {!liste.length && <p className="va-tom">{t("Ingen masterark ennå. Et masterark er en felles mal for mange ark.")}</p>}
    <div className="va-rad va-slutt"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={async () => { const r = await kjor("settMasterark", { liste }); if (r) lukk(); }}>{t("Lagre")}</button></div>
  </div></div>;
}

/** Designalternativer: sett med alternativer (f.eks. «Kjøkken»: «Åpent» / «Lukket»). Det aktive alternativet vises i 3D, plan, tegninger og lister. */
function Designalternativdialog({ kjor, valgt, lukk }: { kjor: (c: string, a?: any) => Promise<any>; valgt: string[]; lukk: () => void }) {
  const [sett, settSett] = useState<any[]>([]);
  const [endret, settEndret] = useState(false);
  const last = () => window.vidde.motor("designalternativer", {}).then((r: any) => { if (r?.ok) { settSett(r.result.sett); settEndret(false); } });
  useEffect(() => { last(); }, []);
  const endre = (i: number, f: any) => { settSett(sett.map((x, j) => (j === i ? { ...x, ...f } : x))); settEndret(true); };
  const lagre = async () => { const r = await kjor("settDesignalternativer", { sett }); if (r) await last(); return !!r; };
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 640 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Designalternativer")}</h3>
    <p className="va-hint">{t("Deler som ikke ligger i noe alternativ er hovedmodellen og vises alltid. Velg hvilket alternativ som vises i hvert sett.")}</p>
    {!sett.length && <p className="va-tom">{t("Ingen sett ennå.")}</p>}
    {sett.map((s, i) => <fieldset key={s.id || i} className="va-altsett">
      <legend><input value={s.navn} onChange={(e) => endre(i, { navn: e.target.value })} /> <button title={t("Slett settet")} onClick={() => { settSett(sett.filter((_, j) => j !== i)); settEndret(true); }}>✕</button></legend>
      {s.alternativer.map((a: any, k: number) => <div key={a.id || k} className="va-rad">
        <input type="radio" name={"alt" + i} checked={s.aktiv === a.id} disabled={!a.id || endret} title={endret ? t("Lagre først") : t("Vis dette alternativet")} onChange={async () => { await kjor("velgDesignalternativ", { sett: s.id, alternativ: a.id }); last(); }} />
        <input value={a.navn} onChange={(e) => endre(i, { alternativer: s.alternativer.map((x: any, m: number) => (m === k ? { ...x, navn: e.target.value } : x)) })} />
        <span className="va-hint">{t("{0} deler", a.antall || 0)}</span>
        {!!a.id && !endret && <>
          <button disabled={!valgt.length} title={t("Flytter de valgte delene inn i alternativet")} onClick={async () => { await kjor("leggIDesignalternativ", { ids: valgt, sett: s.id, alternativ: a.id }); last(); }}>{t("Flytt valgte hit")}</button>
          <button disabled={!valgt.length} title={t("Lager en kopi av de valgte delene i alternativet – originalen blir der den er")} onClick={async () => { await kjor("leggIDesignalternativ", { ids: valgt, sett: s.id, alternativ: a.id, kopi: true }); last(); }}>{t("Kopier valgte hit")}</button></>}
        {!a.antall && <button title={t("Slett")} onClick={() => endre(i, { alternativer: s.alternativer.filter((_: any, m: number) => m !== k) })}>✕</button>}
      </div>)}
      <button className="va-lenke" onClick={() => endre(i, { alternativer: [...s.alternativer, { navn: `${t("Alternativ")} ${s.alternativer.length + 1}` }] })}>+ {t("Nytt alternativ")}</button>
    </fieldset>)}
    <div className="va-rad">
      <button onClick={() => { settSett([...sett, { navn: `${t("Sett")} ${sett.length + 1}`, alternativer: [{ navn: "A" }, { navn: "B" }] }]); settEndret(true); }}>{t("Nytt sett")}</button>
      <button disabled={!valgt.length} title={t("Tar de valgte delene ut av alternativet sitt, så de vises alltid")} onClick={async () => { await kjor("leggIDesignalternativ", { ids: valgt }); last(); }}>{t("Valgte til hovedmodellen")}</button>
    </div>
    <div className="va-rad va-slutt"><button onClick={lukk}>{t("Lukk")}</button>{endret && <button className="hoved" onClick={lagre}>{t("Lagre")}</button>}</div>
  </div></div>;
}

/** Fylltyper: egne skraveringsmønstre med én eller flere linjefamilier (vinkel, avstand, forskyvning, strek) i mm. */
function Fylltypedialog({ kjor, lukk }: { kjor: (c: string, a?: any) => Promise<any>; lukk: () => void }) {
  const [alle, settAlle] = useState<any[]>([]);
  const [egne, settEgne] = useState<any[]>([]);
  const [i, settI] = useState(0);
  useEffect(() => { window.vidde.motor("fylltyper", {}).then((r: any) => { if (r?.ok) { settAlle(r.result.typer); settEgne(r.result.typer.filter((x: any) => !x.fast).map((x: any) => ({ ...x, linjer: x.linjer.map((l: any) => ({ ...l, strek: (l.strek || []).join(" ") })) }))); } }); }, []);
  const f = egne[i];
  const endre = (x: any) => settEgne(egne.map((y, j) => (j === i ? { ...y, ...x } : y)));
  const forhand = (ft: any) => { const W = 120, H = 60; const k = ft.ark ? 4 : 0.06; const ls: React.ReactElement[] = [];
    (ft.linjer || []).forEach((l: any, fi: number) => { const a = (l.vinkel || 0) * Math.PI / 180, d = Math.max(1, (parseFloat(l.avstand) || 10) * k); const ux = Math.cos(a), uy = Math.sin(a);
      const st = String(l.strek || "").split(/\s+/).filter(Boolean).map((x: string) => parseFloat(x.replace(",", ".")) * k);
      for (let j = -40; j <= 40; j++) { const ox = W / 2 - uy * d * j + ux * (parseFloat(l.forskyvning) || 0) * k * j, oy = H / 2 + ux * d * j + uy * (parseFloat(l.forskyvning) || 0) * k * j;
        ls.push(<line key={fi + "-" + j} x1={ox - ux * 300} y1={oy - uy * 300} x2={ox + ux * 300} y2={oy + uy * 300} stroke="currentColor" strokeWidth="0.6" strokeDasharray={st.length ? st.join(" ") : undefined} />); } });
    return <svg width={W} height={H} style={{ border: "1px solid var(--border)" }}><defs><clipPath id="ftk"><rect width={W} height={H} /></clipPath></defs><g clipPath="url(#ftk)">{ls}</g></svg>; };
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog" style={{ width: 700 }} onClick={(e) => e.stopPropagation()}>
    <h3>{t("Fylltyper")}</h3>
    <div className="va-rad" style={{ flexWrap: "wrap", gap: 8 }}>{alle.filter((x) => x.fast).map((x) => <span key={x.navn} title={t(x.navn)}>{forhand(x)}<br /><small>{t(x.navn)}</small></span>)}</div>
    <h4>{t("Egne fylltyper")}</h4>
    <div className="va-rad">
      <select value={i} disabled={!egne.length} onChange={(e) => settI(+e.target.value)}>{egne.map((x, j) => <option key={j} value={j}>{x.navn}</option>)}</select>
      <button onClick={() => { settEgne([...egne, { navn: `${t("Fylltype")} ${egne.length + 1}`, ark: false, linjer: [{ vinkel: 45, avstand: 100, forskyvning: 0, strek: "" }] }]); settI(egne.length); }}>{t("Ny fylltype")}</button>
      {f && <button onClick={() => { settEgne(egne.filter((_, j) => j !== i)); settI(0); }}>{t("Slett")}</button>}
    </div>
    {f && <>
      <div className="va-rad"><label>{t("Navn")}<input value={f.navn} onChange={(e) => endre({ navn: e.target.value })} /></label>
        <label className="va-hake" title={t("Mål i mm på arket: mønsteret ser likt ut i alle målestokker. Ellers mm i virkeligheten.")}><input type="checkbox" checked={!!f.ark} onChange={(e) => endre({ ark: e.target.checked })} />{t("Mål på arket")}</label>{forhand(f)}</div>
      <table className="va-tabell"><thead><tr><th>{t("Vinkel")} °</th><th>{t("Avstand")} mm</th><th>{t("Forskyvning")} mm</th><th>{t("Strek og mellomrom")} mm</th><th /></tr></thead><tbody>
        {f.linjer.map((l: any, j: number) => { const s_ = (x: any) => endre({ linjer: f.linjer.map((y: any, k: number) => (k === j ? { ...y, ...x } : y)) });
          return <tr key={j}>{(["vinkel", "avstand", "forskyvning"] as const).map((k) => <td key={k}><input style={{ width: 70 }} value={l[k] ?? ""} onChange={(e) => s_({ [k]: e.target.value })} /></td>)}
            <td><input style={{ width: 140 }} value={l.strek || ""} onChange={(e) => s_({ strek: e.target.value })} /></td>
            <td><button disabled={f.linjer.length < 2} onClick={() => endre({ linjer: f.linjer.filter((_: any, k: number) => k !== j) })}>✕</button></td></tr>; })}
      </tbody></table>
      <button className="va-lenke" onClick={() => endre({ linjer: [...f.linjer, { vinkel: 0, avstand: 100, forskyvning: 0, strek: "" }] })}>+ {t("Ny linjefamilie")}</button>
    </>}
    <div className="va-rad va-slutt"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={async () => {
      const r = await kjor("settFylltyper", { egne: egne.map((x) => ({ ...x, linjer: x.linjer.map((l: any) => ({ ...l, strek: String(l.strek || "").split(/\s+/).filter(Boolean) })) })) }); if (r) lukk(); }}>{t("Lagre")}</button></div>
  </div></div>;
}

/** Høydekurver på terrenget i situasjonsplanen: av/på og ekvidistanse. */
function HoydekurveDialog({ motor, kjor, lukk }: { motor: (k: string, a?: any) => Promise<any>; kjor: (k: string, a?: any) => Promise<any>; lukk: () => void }) {
  const [d, settD] = useState<{ vis: boolean; ekvidistanse: number } | null>(null);
  useEffect(() => { void motor("hoydekurver", {}).then(settD); }, []);
  if (!d) return null;
  return (
    <div className="va-dialog-bak" onMouseDown={(e) => { if (e.target === e.currentTarget) lukk(); }}>
      <div className="va-dialog" style={{ width: 420 }}>
        <h3>{t("Høydekurver")}</h3>
        <p className="va-kval-intro">{t("Kotelinjer på terrenget i situasjonsplanen. Hver femte kurve er tykkere, og hele meter får kotetall.")}</p>
        <label className="va-kval-mottaker"><input type="checkbox" checked={d.vis} onChange={(e) => settD({ ...d, vis: e.target.checked })} />{t("Vis høydekurver")}</label>
        <label className="va-kval-mottaker">{t("Ekvidistanse")}
          <select value={String(d.ekvidistanse)} onChange={(e) => settD({ ...d, ekvidistanse: parseFloat(e.target.value) })}>
            {[0.25, 0.5, 1, 2, 5].map((v) => <option key={v} value={String(v)}>{String(v).replace(".", ",")} m</option>)}</select></label>
        <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button>
          <button className="hoved" onClick={async () => { const r = await kjor("settHoydekurver", d); if (r) { window.dispatchEvent(new Event("va-last-hele")); lukk(); } }}>{t("Bruk")}</button></div>
      </div>
    </div>
  );
}
