import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Tegneflate, type ElementPakke, type Verktoy } from "./viewport";
import { SPRAK, settSprak, sprak, t, klasseNavn, type Sprak } from "./i18n";

type Etasje = { id: string; navn: string; kote: number; hoyde: number };
type Type = { id: string; klasse: string; navn: string; tykkelse: number | null };
type Status = { sti: string | null; navn: string; skjema: string; endret: boolean; kanAngre: boolean; kanGjorOm: boolean; etasjer: Etasje[]; typer: Type[]; antall: number };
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
      update: { check: (m?: boolean) => Promise<any>; install: () => Promise<any>; skip: (v: string) => Promise<boolean>; onAvailable: (cb: (i: any) => void) => void; onProgress: (cb: (p: number) => void) => void };
    };
    viddeMeny: { status: (s: { sprak: string; kommandoer: string[] }) => void; onKommando: (cb: (id: string) => void) => void };
  }
}

const mm = (m?: number | null) => (m == null ? "" : String(Math.round(m * 1000)));
const VERKTOY: { id: Verktoy; navn: string; tast: string; ikon: string; gruppe: number }[] = [
  { id: "velg", navn: "Velg", tast: "V", ikon: "M5 3l13 7-6 1.6L9 18z", gruppe: 0 },
  { id: "vegg", navn: "Vegg", tast: "W", ikon: "M3 9h18v6H3z M7 9v6 M12 9v6 M17 9v6", gruppe: 1 },
  { id: "dekke", navn: "Dekke", tast: "S", ikon: "M3 15l9-5 9 5-9 5z M3 15v2l9 5 9-5v-2", gruppe: 1 },
  { id: "tak", navn: "Tak", tast: "T", ikon: "M2 13l10-8 10 8 M5 11v8h14v-8", gruppe: 1 },
  { id: "soyle", navn: "Søyle", tast: "C", ikon: "M9 3h6v18H9z M7 3h10 M7 21h10", gruppe: 1 },
  { id: "bjelke", navn: "Bjelke", tast: "B", ikon: "M3 9h18v5H3z M3 9l3-3h18l-3 3 M21 14l3-3V6", gruppe: 1 },
  { id: "dor", navn: "Dør", tast: "D", ikon: "M4 20h16 M6 20V6h7v14 M13 6a9 9 0 0 1 7 14", gruppe: 2 },
  { id: "vindu", navn: "Vindu", tast: "N", ikon: "M5 5h14v14H5z M12 5v14 M5 12h14", gruppe: 2 },
  { id: "trapp", navn: "Trapp", tast: "A", ikon: "M3 20h4v-4h4v-4h4V8h4V4h2", gruppe: 2 },
  { id: "rekkverk", navn: "Rekkverk", tast: "L", ikon: "M3 7h18 M3 19h18 M5 7v12 M9 7v12 M13 7v12 M17 7v12 M21 7v12", gruppe: 2 },
  { id: "rom", navn: "Rom", tast: "R", ikon: "M4 4h16v16H4z M8 10h8 M8 14h5", gruppe: 3 },
  { id: "objekt", navn: "Objekt", tast: "O", ikon: "M4 14h16v4H4z M6 14V9h12v5 M6 18v2 M18 18v2", gruppe: 3 },
  { id: "flytt", navn: "Flytt", tast: "M", ikon: "M12 3v18 M3 12h18 M12 3l-3 3 M12 3l3 3 M12 21l-3-3 M12 21l3-3 M3 12l3-3 M3 12l3 3 M21 12l-3-3 M21 12l-3 3", gruppe: 4 },
  { id: "kopier", navn: "Kopier", tast: "K", ikon: "M8 8h12v12H8z M4 16V4h12", gruppe: 4 },
  { id: "roter", navn: "Roter", tast: "E", ikon: "M20 12a8 8 0 1 1-3-6.2 M20 4v5h-5", gruppe: 4 },
];
const Ikon = ({ d }: { d: string }) => (
  <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d={d} /></svg>
);

export default function App() {
  const flateRef = useRef<HTMLDivElement>(null);
  const tf = useRef<Tegneflate | null>(null);
  const [, settOmtegn] = useState(0);
  const [status, settStatus] = useState<Status | null>(null);
  const [motorInfo, settMotorInfo] = useState<string>("");
  const [melding, settMelding] = useState<string>(t("Starter tegnemotoren …"));
  const [feil, settFeil] = useState<string>("");
  const [modus, settModus] = useState<"plan" | "3d">("plan");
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
    soyleForm: "rektangel", soyleB: 0.2, soyleD: 0.2, soyleMat: "betong",
    bjelkeB: 0.115, bjelkeH: 0.36, bjelkeMat: "tre",
    trappB: 1.0, rekkverkH: 1.0, romNavn: "Rom", romModus: "finn", objekt: "", objektVinkel: 0,
  });
  const [bibliotek, settBibliotek] = useState<string[]>([]);
  const [visRom3d, settVisRom3d] = useState(false);
  const [nyEtasje, settNyEtasje] = useState<{ navn: string; kote: string } | null>(null);
  const [nyType, settNyType] = useState<{ klasse: string; navn: string; lag: { materiale: string; tykkelse: string }[] } | null>(null);
  const [oppd, settOppd] = useState<Oppdatering>(null);
  const [oppdFremdrift, settOppdFremdrift] = useState<number | null>(null);
  const opptatt = useRef(false);

  const statusRef = useRef<Status | null>(null); statusRef.current = status;
  const paramRef = useRef(param); paramRef.current = param;
  const etasjeRef = useRef(etasjeId); etasjeRef.current = etasjeId;

  const etasje = useMemo(() => status?.etasjer.find((e) => e.id === etasjeId) || null, [status, etasjeId]);

  // ---------- motor ----------
  const motor = useCallback(async (cmd: string, args?: unknown) => {
    const r = await window.vidde.motor(cmd, args);
    if (!r.ok) throw new Error(r.error || "Feil");
    return r.result;
  }, []);
  const brukGeometri = (g?: Geometri) => {
    if (!g || !tf.current) return;
    tf.current.fjern(g.borte || [], false);
    tf.current.leggTil(g.elementer || []);
  };
  const brukStatus = (s?: Status) => {
    if (!s) return;
    settStatus(s);
    if (!s.etasjer.find((e) => e.id === etasjeRef.current)) settEtasjeId(s.etasjer[0]?.id ?? null);
    settParam((p) => ({
      ...p,
      veggType: s.typer.find((x) => x.id === p.veggType) ? p.veggType : s.typer.find((x) => x.klasse === "IfcWallType")?.id || "",
      dekkeType: s.typer.find((x) => x.id === p.dekkeType) ? p.dekkeType : s.typer.find((x) => x.klasse === "IfcSlabType")?.id || "",
      dorType: s.typer.find((x) => x.id === p.dorType) ? p.dorType : s.typer.find((x) => x.klasse === "IfcDoorType")?.id || "",
      vinduType: s.typer.find((x) => x.id === p.vinduType) ? p.vinduType : s.typer.find((x) => x.klasse === "IfcWindowType")?.id || "",
    }));
  };
  const kjor = useCallback(async (cmd: string, args?: unknown) => {
    if (opptatt.current) return null;
    opptatt.current = true; settFeil("");
    try { const r = await motor(cmd, args); brukGeometri(r?.geometri); brukStatus(r?.status); return r; }
    catch (e) { settFeil(String((e as Error).message)); return null; }
    finally { opptatt.current = false; }
  }, [motor]);

  const lastHele = useCallback(async () => {
    tf.current?.tom();
    settMelding(t("Laster modellen …"));
    await motor("geometri", { strom: true });
    settMelding("");
    tf.current?.tilpass();
  }, [motor]);

  const nyModell = useCallback(async () => {
    try { const s = await motor("ny", { etasjer: 2, etasjehoyde: 3.0, navn: t("Nytt prosjekt") }); brukStatus(s); settEtasjeId(s.etasjer[0]?.id ?? null); await lastHele(); }
    catch (e) { settFeil(String((e as Error).message)); }
  }, [motor, lastHele]);
  const aapneSti = useCallback(async (sti: string) => {
    try { settMelding(t("Laster modellen …")); const s = await motor("aapne", { sti }); brukStatus(s); settEtasjeId(s.etasjer[0]?.id ?? null); await lastHele(); }
    catch (e) { settMelding(""); settFeil(String((e as Error).message)); }
  }, [motor, lastHele]);
  const aapne = useCallback(async () => { const sti = await window.vidde.aapneDialog(); if (sti) await aapneSti(sti); }, [aapneSti]);
  const lagre = useCallback(async (som = false) => {
    let sti = statusRef.current?.sti || null;
    if (som || !sti) sti = await window.vidde.lagreSomDialog((statusRef.current?.navn || "Prosjekt") + ".ifc");
    if (!sti) return false;
    const r = await kjor("lagre", { sti }); if (r) { settStatus(r as Status); settMelding(t("Lagret")); setTimeout(() => settMelding(""), 1500); }
    return !!r;
  }, [kjor]);

  // ---------- oppstart ----------
  useEffect(() => {
    const flate = new Tegneflate(flateRef.current!, {
      velg: (ids) => settValgt(ids),
      hint: () => settOmtegn((x) => x + 1),
      koordinat: (x, y) => settKoord([x, y]),
      lengdeBuffer: (s) => settBuffer(s),
      vegg: async (p1, p2) => { const p = paramRef.current; await kjor("vegg", { p1, p2, etasje: etasjeRef.current, type: p.veggType || null, hoyde: p.hoyde > 0 ? p.hoyde : null }); },
      ferdig: async (v, pkt) => {
        const p = paramRef.current; const etasje = etasjeRef.current;
        if (v === "dekke") await kjor("dekke", { punkter: pkt, etasje, type: p.dekkeType || null });
        else if (v === "tak") await kjor("tak", { punkter: pkt, etasje, taktype: p.taktype, vinkel: p.takvinkel, tykkelse: p.taktykkelse, utstikk: p.utstikk });
        else if (v === "soyle") await kjor("soyle", { punkt: pkt[0], etasje, form: p.soyleForm, bredde: p.soyleB, dybde: p.soyleD, materiale: p.soyleMat });
        else if (v === "bjelke") await kjor("bjelke", { p1: pkt[0], p2: pkt[1], etasje, bredde: p.bjelkeB, hoyde: p.bjelkeH, materiale: p.bjelkeMat });
        else if (v === "trapp") await kjor("trapp", { p1: pkt[0], p2: pkt[1], etasje, bredde: p.trappB });
        else if (v === "rekkverk") await kjor("rekkverk", { punkter: pkt, etasje, hoyde: p.rekkverkH });
        else if (v === "objekt" && p.objekt) await kjor("objekt", { navn: p.objekt, punkt: pkt[0], etasje, vinkel: p.objektVinkel });
        else if (v === "rom") {
          try { const r = await motor("finnRom", { punkt: pkt[0], etasje }); await kjor("rom", { punkter: r.punkter, etasje, navn: p.romNavn }); }
          catch (e) { settFeil(String((e as Error).message)); }
        }
      },
      aapning: async (vegg, avstand, speil) => {
        const p = paramRef.current; const dor = flate.verktoy === "dor";
        await kjor("aapning", { vegg, avstand, art: dor ? "dor" : "vindu", bredde: dor ? p.dorB : p.vinduB, hoyde: dor ? p.dorH : p.vinduH,
          brystning: dor ? 0 : p.brystning, type: (dor ? p.dorType : p.vinduType) || null, slag: p.slag, speil: dor ? speil : false });
      },
      flytt: async (ids, dx, dy, kopi) => { await kjor(kopi ? "kopier" : "flytt", { ids, dx, dy }); },
      roter: async (ids, vinkel, senter) => { await kjor("roter", { ids, vinkel, senter }); },
    });
    tf.current = flate;
    (window as any).__vaFlate = flate;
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
      if (pr.tema === "lys") settMork(false);
      const info = await window.vidde.motorKlar();
      try { const b = await motor("bibliotek"); settBibliotek(b.objekter); settParam((p) => ({ ...p, objekt: p.objekt || b.objekter[0] || "" })); } catch { /* */ }
      settMotorInfo(`IfcOpenShell ${info?.ifcopenshell ?? ""}`);
      const start = await window.vidde.startfil();
      if (start) await aapneSti(start); else await nyModell();
    })();
    return () => flate.dispose();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => { document.documentElement.dataset.theme = mork ? "dark" : "light"; tf.current?.settTema(mork); }, [mork]);
  useEffect(() => { if (tf.current) { tf.current.settModus(modus); tf.current.tilpass(); } }, [modus]);
  useEffect(() => { if (tf.current && etasje) tf.current.settEtasje({ id: etasje.id, kote: etasje.kote, hoyde: etasje.hoyde }); }, [etasje?.id, etasje?.kote]);
  useEffect(() => { if (tf.current) tf.current.festRutenett = rutenett; }, [rutenett]);
  useEffect(() => { tf.current?.settVisRom3d(visRom3d); }, [visRom3d]);
  useEffect(() => { if (tf.current) { tf.current.settVerktoy(verktoy); } }, [verktoy]);
  useEffect(() => { if (tf.current) tf.current.aapningBredde = verktoy === "vindu" ? param.vinduB : param.dorB; }, [verktoy, param.dorB, param.vinduB]);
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
      case "ny": await nyModell(); break;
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
      case "slett": { const ids = tf.current ? [...tf.current.valgt] : []; if (ids.length) { await kjor("slett", { ids }); tf.current?.settValgt([]); } break; }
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
      if (mod && e.shiftKey && k === "h") { e.preventDefault(); kommandoRef.current("tilpass"); return; }
      if (e.key === "F2") { e.preventDefault(); settModus("plan"); return; }
      if (e.key === "F3") { e.preventDefault(); settModus("3d"); return; }
      if (mod || e.altKey) return;
      if ((e.key === "Delete" || (e.key === "Backspace" && tf.current?.verktoy === "velg")) && tf.current?.valgt.size) { e.preventDefault(); kommandoRef.current("slett"); return; }
      if (tf.current && tf.current.verktoy !== "velg" && /^[0-9,]$/.test(e.key)) return; // lengde skrives inn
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
      case "dekke": return t("Klikk hjørnene i dekket. Klikk det første punktet eller trykk Enter for å lukke.");
      case "tak": return t("Klikk hjørnene i takflaten. Første kant er takfoten. Enter lukker.");
      case "soyle": return t("Klikk der søylen skal stå.");
      case "bjelke": return np ? t("Klikk sluttpunktet.") : t("Klikk startpunktet.");
      case "trapp": return np ? t("Klikk der trappen slutter øverst.") : t("Klikk der trappen begynner nederst.");
      case "rekkverk": return t("Klikk punktene langs rekkverket. Enter avslutter.");
      case "rom": return t("Klikk inne i et rom omsluttet av vegger.");
      case "objekt": return t("Klikk der objektet skal stå.");
      case "dor": case "vindu": return t("Pek på en vegg og klikk for å sette inn.");
      case "flytt": case "kopier": return valgt.length ? (np ? t("Klikk punktet du flytter til.") : t("Klikk punktet du flytter fra.")) : t("Velg det som skal flyttes først.");
      case "roter": return valgt.length ? [t("Klikk dreiepunktet."), t("Klikk retningen du dreier fra."), t("Klikk retningen du dreier til.")][np] || "" : t("Velg det som skal flyttes først.");
    }
  })();

  const typerAv = (k: string) => (status?.typer || []).filter((x) => x.klasse === k);

  // ---------- skjermbildet ----------
  return (
    <div className="va">
      <header className="va-topp">
        <div className="va-merke"><img src="./icon.png" alt="" /><span>ViddeArch</span></div>
        <div className="va-knapper">
          <button onClick={() => kommando("ny")} title={t("Nytt prosjekt") + " (Ctrl+N)"}>{t("Nytt prosjekt")}</button>
          <button onClick={() => kommando("aapne")} title={t("Åpne") + " (Ctrl+O)"}>{t("Åpne")}</button>
          <button onClick={() => kommando("lagre")} title={t("Lagre") + " (Ctrl+S)"}>{t("Lagre")}</button>
          <span className="va-skille" />
          <button onClick={() => kommando("angre")} disabled={!status?.kanAngre} title={t("Angre") + " (Ctrl+Z)"}>{t("Angre")}</button>
          <button onClick={() => kommando("gjorOm")} disabled={!status?.kanGjorOm} title={t("Gjør om") + " (Ctrl+Shift+Z)"}>{t("Gjør om")}</button>
        </div>
        <div className="va-segment">
          <button className={modus === "plan" ? "på" : ""} onClick={() => settModus("plan")} title="F2">{t("Plan")}</button>
          <button className={modus === "3d" ? "på" : ""} onClick={() => settModus("3d")} title="F3">{t("3D")}</button>
        </div>
        <button onClick={() => kommando("tilpass")} title={t("Vis alt")}>{t("Vis alt")}</button>
        <div className="va-fyll" />
        <select value={sprak()} onChange={(e) => byttSprak(e.target.value as Sprak)} title={t("Språk")}>
          {SPRAK.map((s) => <option key={s.kode} value={s.kode}>{s.navn}</option>)}
        </select>
        <button onClick={() => kommando("tema")} title={mork ? t("Lys") : t("Mørk")}>{mork ? t("Lys") : t("Mørk")}</button>
      </header>

      <div className="va-info">
        <span className="va-verktoynavn">{t(VERKTOY.find((v) => v.id === verktoy)!.navn)}</span>
        {verktoy === "vegg" && <>
          <label>{t("Veggtype")}<select value={param.veggType} onChange={(e) => settParam({ ...param, veggType: e.target.value })}>
            {typerAv("IfcWallType").map((x) => <option key={x.id} value={x.id}>{x.navn}{x.tykkelse ? ` · ${mm(x.tykkelse)}` : ""}</option>)}</select></label>
          <label>{t("Høyde")}<input type="number" step="10" value={param.hoyde > 0 ? mm(param.hoyde) : ""} placeholder={mm(etasje?.hoyde)} onChange={(e) => settParam({ ...param, hoyde: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
          <button onClick={() => settNyType({ klasse: "IfcWallType", navn: "", lag: [{ materiale: "", tykkelse: "" }] })}>{t("Ny type")}</button>
        </>}
        {verktoy === "dekke" && <>
          <label>{t("Dekketype")}<select value={param.dekkeType} onChange={(e) => settParam({ ...param, dekkeType: e.target.value })}>
            {typerAv("IfcSlabType").map((x) => <option key={x.id} value={x.id}>{x.navn}{x.tykkelse ? ` · ${mm(x.tykkelse)}` : ""}</option>)}</select></label>
          <button onClick={() => settNyType({ klasse: "IfcSlabType", navn: "", lag: [{ materiale: "", tykkelse: "" }] })}>{t("Ny type")}</button>
        </>}
        {verktoy === "dor" && <>
          <label>{t("Type")}<select value={param.dorType} onChange={(e) => settParam({ ...param, dorType: e.target.value })}>
            <option value="">{t("Uten type")}</option>{typerAv("IfcDoorType").map((x) => <option key={x.id} value={x.id}>{x.navn}</option>)}</select></label>
          <label>{t("Bredde")}<input type="number" step="10" value={mm(param.dorB)} onChange={(e) => settParam({ ...param, dorB: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
          <label>{t("Høyde")}<input type="number" step="10" value={mm(param.dorH)} onChange={(e) => settParam({ ...param, dorH: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
          <label>{t("Slagretning")}<select value={param.slag} onChange={(e) => settParam({ ...param, slag: e.target.value })}>
            <option value="SINGLE_SWING_LEFT">{t("Venstre")}</option><option value="SINGLE_SWING_RIGHT">{t("Høyre")}</option></select></label>
        </>}
        {verktoy === "vindu" && <>
          <label>{t("Type")}<select value={param.vinduType} onChange={(e) => settParam({ ...param, vinduType: e.target.value })}>
            <option value="">{t("Uten type")}</option>{typerAv("IfcWindowType").map((x) => <option key={x.id} value={x.id}>{x.navn}</option>)}</select></label>
          <label>{t("Bredde")}<input type="number" step="10" value={mm(param.vinduB)} onChange={(e) => settParam({ ...param, vinduB: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
          <label>{t("Høyde")}<input type="number" step="10" value={mm(param.vinduH)} onChange={(e) => settParam({ ...param, vinduH: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
          <label>{t("Brystning")}<input type="number" step="10" value={mm(param.brystning)} onChange={(e) => settParam({ ...param, brystning: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
        </>}
        {verktoy === "tak" && <>
          <label>{t("Taktype")}<select value={param.taktype} onChange={(e) => settParam({ ...param, taktype: e.target.value })}>
            <option value="saltak">{t("Saltak")}</option><option value="valm">{t("Valmtak")}</option><option value="pult">{t("Pulttak")}</option><option value="flatt">{t("Flatt tak")}</option></select></label>
          {param.taktype !== "flatt" && <label>{t("Takvinkel")}<input type="number" step="1" value={param.takvinkel} onChange={(e) => settParam({ ...param, takvinkel: parseFloat(e.target.value) || 0 })} /><i>°</i></label>}
          <label>{t("Tykkelse")}<input type="number" step="10" value={mm(param.taktykkelse)} onChange={(e) => settParam({ ...param, taktykkelse: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
          <label>{t("Utstikk")}<input type="number" step="10" value={mm(param.utstikk)} onChange={(e) => settParam({ ...param, utstikk: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
        </>}
        {verktoy === "soyle" && <>
          <label>{t("Form")}<select value={param.soyleForm} onChange={(e) => settParam({ ...param, soyleForm: e.target.value })}>
            <option value="rektangel">{t("Rektangulær")}</option><option value="rund">{t("Rund")}</option></select></label>
          <label>{param.soyleForm === "rund" ? t("Diameter") : t("Bredde")}<input type="number" step="10" value={mm(param.soyleB)} onChange={(e) => settParam({ ...param, soyleB: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
          {param.soyleForm !== "rund" && <label>{t("Dybde")}<input type="number" step="10" value={mm(param.soyleD)} onChange={(e) => settParam({ ...param, soyleD: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>}
          <Materialvalg verdi={param.soyleMat} sett={(v) => settParam({ ...param, soyleMat: v })} />
        </>}
        {verktoy === "bjelke" && <>
          <label>{t("Bredde")}<input type="number" step="5" value={mm(param.bjelkeB)} onChange={(e) => settParam({ ...param, bjelkeB: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
          <label>{t("Høyde")}<input type="number" step="5" value={mm(param.bjelkeH)} onChange={(e) => settParam({ ...param, bjelkeH: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>
          <Materialvalg verdi={param.bjelkeMat} sett={(v) => settParam({ ...param, bjelkeMat: v })} />
        </>}
        {verktoy === "trapp" && <label>{t("Bredde")}<input type="number" step="10" value={mm(param.trappB)} onChange={(e) => settParam({ ...param, trappB: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>}
        {verktoy === "rekkverk" && <label>{t("Høyde")}<input type="number" step="10" value={mm(param.rekkverkH)} onChange={(e) => settParam({ ...param, rekkverkH: (parseFloat(e.target.value) || 0) / 1000 })} /><i>mm</i></label>}
        {verktoy === "rom" && <label>{t("Navn")}<input value={param.romNavn} onChange={(e) => settParam({ ...param, romNavn: e.target.value })} /></label>}
        {verktoy === "objekt" && <>
          <label>{t("Objekt")}<select value={param.objekt} onChange={(e) => settParam({ ...param, objekt: e.target.value })}>
            {bibliotek.map((b) => <option key={b} value={b}>{t(b)}</option>)}</select></label>
          <label>{t("Vinkel")}<input type="number" step="90" value={param.objektVinkel} onChange={(e) => settParam({ ...param, objektVinkel: parseFloat(e.target.value) || 0 })} /><i>°</i></label>
        </>}
        <div className="va-fyll" />
        {modus === "3d" && <label className="va-hake"><input type="checkbox" checked={visRom3d} onChange={(e) => settVisRom3d(e.target.checked)} />{t("Vis rom")}</label>}
        <label className="va-hake"><input type="checkbox" checked={rutenett} onChange={(e) => settRutenett(e.target.checked)} />{t("Fest til rutenett")}</label>
      </div>

      <div className="va-midt">
        <nav className="va-verktoy">
          {VERKTOY.map((v, i) => (<Fragment key={v.id}>
            {i > 0 && VERKTOY[i - 1].gruppe !== v.gruppe && <span className="va-verktoy-skille" />}
            <button className={verktoy === v.id ? "på" : ""} onClick={() => settVerktoy(v.id)} title={`${t(v.navn)} (${v.tast})`}>
              <Ikon d={v.ikon} /><span>{t(v.navn)}</span>
            </button>
          </Fragment>))}
        </nav>
        <main className="va-flate" ref={flateRef}>
          {melding && <div className="va-melding">{melding}</div>}
          {feil && <div className="va-feil" onClick={() => settFeil("")}>{feil}</div>}
        </main>
        <aside className="va-side">
          <section>
            <h3>{t("Etasjer")}</h3>
            <ul className="va-liste">
              {[...(status?.etasjer || [])].reverse().map((e) => (
                <li key={e.id} className={e.id === etasjeId ? "på" : ""} onClick={() => settEtasjeId(e.id)}>
                  <span>{e.navn}</span><small>{mm(e.kote)}</small>
                </li>
              ))}
            </ul>
            {nyEtasje ? (
              <div className="va-skjema">
                <input autoFocus value={nyEtasje.navn} placeholder={t("Navn")} onChange={(e) => settNyEtasje({ ...nyEtasje, navn: e.target.value })} />
                <input type="number" value={nyEtasje.kote} placeholder={t("Kote")} onChange={(e) => settNyEtasje({ ...nyEtasje, kote: e.target.value })} /><i>mm</i>
                <div className="va-rad">
                  <button className="hoved" onClick={async () => { await kjor("nyEtasje", { navn: nyEtasje.navn || t("Ny etasje"), kote: (parseFloat(nyEtasje.kote) || 0) / 1000 }); settNyEtasje(null); }}>{t("Legg til")}</button>
                  <button onClick={() => settNyEtasje(null)}>{t("Avbryt")}</button>
                </div>
              </div>
            ) : (
              <button className="va-lenke" onClick={() => {
                const s = status?.etasjer || []; const top = s[s.length - 1];
                settNyEtasje({ navn: `Plan ${s.length + 1}`, kote: mm(top ? top.kote + top.hoyde : 0) });
              }}>+ {t("Ny etasje")}</button>
            )}
          </section>
          <section className="va-egenskaper">
            <h3>{t("Egenskaper")}</h3>
            {!valgt.length && <p className="va-tom">{t("Ingenting valgt")}</p>}
            {valgt.length > 1 && <p className="va-tom">{t("{0} valgt", valgt.length)}</p>}
            {egenskaper && <Egenskapsvisning e={egenskaper} kjor={kjor} />}
            {valgt.length > 0 && <button className="va-fare" onClick={() => kommando("slett")}>{t("Slett")}</button>}
          </section>
        </aside>
      </div>

      <footer className="va-bunn">
        <span className="va-hint">{hint}</span>
        {buffer && <span className="va-buffer">{buffer} mm</span>}
        <div className="va-fyll" />
        <span>X {mm(koord[0])} · Y {mm(koord[1])} mm</span>
        <span>{t("{0} elementer", status?.antall ?? 0)}</span>
        <span>{status?.skjema}</span>
        <span>{motorInfo}</span>
        <span className="va-utvikling">{t("Under utvikling – steg 2")}</span>
      </footer>

      {nyType && (
        <div className="va-dialog-bak" onClick={() => settNyType(null)}>
          <div className="va-dialog" onClick={(e) => e.stopPropagation()}>
            <h3>{t("Ny type")} – {nyType.klasse === "IfcWallType" ? t("Vegg") : t("Dekke")}</h3>
            <label>{t("Navn")}<input autoFocus value={nyType.navn} onChange={(e) => settNyType({ ...nyType, navn: e.target.value })} /></label>
            <h4>{t("Lag")}</h4>
            {nyType.lag.map((l, i) => (
              <div className="va-rad" key={i}>
                <input value={l.materiale} placeholder={t("Materiale")} onChange={(e) => { const lag = [...nyType.lag]; lag[i] = { ...l, materiale: e.target.value }; settNyType({ ...nyType, lag }); }} />
                <input type="number" value={l.tykkelse} placeholder={t("Tykkelse")} onChange={(e) => { const lag = [...nyType.lag]; lag[i] = { ...l, tykkelse: e.target.value }; settNyType({ ...nyType, lag }); }} /><i>mm</i>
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

function Egenskapsvisning({ e, kjor }: { e: Egenskaper; kjor: (cmd: string, args?: unknown) => Promise<any> }) {
  const [navn, settNavn] = useState(e.navn);
  const [hoyde, settHoyde] = useState(mm(e.hoyde));
  useEffect(() => { settNavn(e.navn); settHoyde(mm(e.hoyde)); }, [e.id, e.navn, e.hoyde]);
  const vegg = e.klasse === "IfcWall" || e.klasse === "IfcWallStandardCase";
  return (
    <div className="va-felt">
      <div><span>{t("Klasse")}</span><b>{klasseNavn(e.klasse)}</b></div>
      <label><span>{t("Navn")}</span><input value={navn} onChange={(x) => settNavn(x.target.value)} onBlur={() => navn !== e.navn && kjor("navn", { id: e.id, navn })} onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /></label>
      <div><span>{t("Type")}</span><b>{e.type || "–"}</b></div>
      <div><span>{t("Etasje")}</span><b>{e.etasje || "–"}</b></div>
      {vegg && <>
        <div><span>{t("Lengde")}</span><b>{mm(e.lengde)} mm</b></div>
        <div><span>{t("Tykkelse")}</span><b>{mm(e.tykkelse)} mm</b></div>
        <label><span>{t("Høyde")}</span><input type="number" value={hoyde} onChange={(x) => settHoyde(x.target.value)}
          onBlur={() => hoyde !== mm(e.hoyde) && parseFloat(hoyde) > 0 && kjor("vegghoyde", { id: e.id, hoyde: parseFloat(hoyde) / 1000 })}
          onKeyDown={(x) => x.key === "Enter" && (x.target as HTMLInputElement).blur()} /><i>mm</i></label>
        <div><span></span><small>{e.parametrisk ? t("Parametrisk") : t("Kan ikke endres parametrisk (modellen har fri form).")}</small></div>
      </>}
      {e.klasse === "IfcSpace" && <Romfelt e={e} kjor={kjor} />}
      {e.klasse === "IfcRoof" && <div><span></span><button onClick={() => kjor("tilpassTilTak", { vegger: [], tak: e.id })}>{t("Tilpass veggene til taket")}</button></div>}
      {(e.klasse === "IfcDoor" || e.klasse === "IfcWindow") && <>
        <div><span>{t("Bredde")}</span><b>{mm(e.bredde)} mm</b></div>
        <div><span>{t("Høyde")}</span><b>{mm(e.hoyde)} mm</b></div>
      </>}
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
  </>;
}
