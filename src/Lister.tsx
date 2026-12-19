// ViddeArch – steg 4: skjema og mengder (dør- og vindusskjema, mangelliste, romskjema, mengder, elektro).
// Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import { Materialmengder } from "./materialer";
import { useCallback, useEffect, useMemo, useState } from "react";
import { t, klasseNavn } from "./i18n";

type Motor = (c: string, a?: unknown) => Promise<any>;
type Fane = "dorvindu" | "mangler" | "rom" | "ffe" | "farger" | "landskap" | "fliser" | "boyeliste" | "malte" | "brann" | "hull" | "lyd" | "overflater" | "arealer" | "mengder" | "materialer" | "elektro" | "vvs" | "energi";

const n1 = (x?: number | null, d = 2) => (x == null || !isFinite(x) ? "" : x.toLocaleString("nb-NO", { minimumFractionDigits: d, maximumFractionDigits: d }));
const mm = (x?: number | null) => (x == null ? "" : String(Math.round(x * 1000)));
const SLAG: Record<string, string> = { SINGLE_SWING_LEFT: "Venstre", SINGLE_SWING_RIGHT: "Høyre", DOUBLE_DOOR_SINGLE_SWING: "Dobbel", SLIDING_TO_LEFT: "Skyve venstre", SLIDING_TO_RIGHT: "Skyve høyre" };
const stor = (x: string) => (x ? x[0].toUpperCase() + x.slice(1) : x);
const jaNei = (v: any) => (v === true ? t("Ja") : v === false ? t("Nei") : "");

export default function Lister({ motor, kjor, status, visDel }: { motor: Motor; kjor: Motor; status: any; visDel: (id: string) => void }) {
  const [fane, settFane] = useState<Fane>("dorvindu");
  const [dv, settDv] = useState<any>(null);
  const [rom, settRom] = useState<any>(null);
  const [mg, settMg] = useState<any>(null);
  const [el, settEl] = useState<any>(null);
  const [vvs, settVvs] = useState<any>(null);
  const [en, settEn] = useState<any>(null);
  const [of, settOf] = useState<any>(null);
  const [ar, settAr] = useState<any>(null);
  const [ffe, settFfe] = useState<any>(null);
  const [rs, settRs] = useState<any>(null);
  const [lk, settLk] = useState<any>(null);
  const [fh, settFh] = useState<any>(null);
  const [bl, settBl] = useState<any>(null);
  const [fm, settFm] = useState<any>(null);
  const [hu, settHu] = useState<any>(null);
  const [ly, settLy] = useState<any>(null);
  const [br, settBr] = useState<any>(null); const [bk, settBk] = useState<any>(null); const [ra, settRa] = useState<any>(null);
  const [valgte, settValgte] = useState<string[]>([]);
  const [etasje, settEtasje] = useState("");
  const [netto, settNetto] = useState(true);
  const [grupper, settGrupper] = useState<"type" | "ns" | "klasse">("ns");
  const [alleDeler, settAlleDeler] = useState(false);
  const [melding, settMelding] = useState("");
  const [laster, settLaster] = useState(false);
  const [skriv, settSkriv] = useState<null | { ns: boolean }>(null);
  const [plan, settPlan] = useState<null | { rekkefolge: string; start: string }>(null);

  const hent = useCallback(async () => {
    settLaster(true);
    try {
      const [a, b, c, d, e, f, g, h] = await Promise.all([motor("dorvindu"), motor("romliste"), motor("mengder"), motor("elektro"), motor("vvs"), motor("energi"), motor("overflater"), motor("arealer")]);
      settDv(a); settRom(b); settMg(c); settEl(d); settVvs(e); settEn(f); settOf(g); settAr(h);
      const [i, j, k] = await Promise.all([motor("mobelliste"), motor("romskjema"), motor("landskapsliste")]);
      settFfe(i); settRs(j); settLk(k);
      settFh(await motor("fliserOgHimling"));
      settBl(await motor("boyeliste", {}));
      settFm(await motor("flatemalingsliste", {}));
      settHu(await motor("hullforslag", {}));
      settLy(await motor("lydkontroll", {}));
      settBr(await motor("brannceller", {})); settBk(await motor("brannkontroll", {}));
      try { settRa(await motor("romningsavstand", {})); } catch { settRa(null); }
    } catch (e) { settMelding(String((e as Error).message)); }
    settLaster(false);
  }, [motor]);
  useEffect(() => { hent(); }, [hent, status?.antall, status?.kanAngre, status?.kanGjorOm, status?.sti]);

  const etasjer: string[] = (status?.etasjer || []).map((e: any) => e.navn);
  const filt = <T extends { etasje?: string }>(r: T[]) => (etasje ? r.filter((x) => x.etasje === etasje) : r);

  const settFelt = async (id: string, felt: string, verdi: any) => { await kjor("settFelt", { id, felt, verdi }); };

  // ---------- mengder gruppert ----------
  const mengdeGrupper = useMemo(() => {
    if (!mg) return [];
    const m = new Map<string, { navn: string; antall: number; lengde: number; areal: number; volum: number; beregnet: boolean; ider: string[] }>();
    for (const r of filt(mg.rader as any[])) {
      const nokkel = grupper === "ns" ? (r.ns3451 ? `${r.ns3451} ${r.nsNavn}${r.nsKilde === "foreslått" ? " *" : ""}` : t("Uten NS 3451"))
        : grupper === "type" ? `${klasseNavn(r.klasse)} – ${r.type || t("Uten type")}` : klasseNavn(r.klasse);
      const g = m.get(nokkel) || { navn: nokkel, antall: 0, lengde: 0, areal: 0, volum: 0, beregnet: false, ider: [] };
      const q = r.mengde;
      g.antall += q.antall || 0; g.lengde += q.lengde || 0; g.volum += q.volum || 0;
      g.areal += (netto ? q.arealNetto : q.arealBrutto ?? q.arealNetto) || 0;
      if (Object.values(r.kilde || {}).includes("beregnet")) g.beregnet = true;
      g.ider.push(r.id); m.set(nokkel, g);
    }
    return [...m.values()].sort((a, b) => a.navn.localeCompare(b.navn, "nb", { numeric: true }));
  }, [mg, etasje, netto, grupper]);

  // ---------- eksport ----------
  const tabeller = () => {
    const ark: any[] = [];
    if (dv) ark.push({ navn: t("Dører og vinduer"), kolonner: [t("Merke"), t("Art"), t("Type"), t("Etasje"), t("Bredde") + " mm", t("Høyde") + " mm", t("Utvendig"), t("Brannklasse"), t("Lydklasse"), "U-verdi", t("Slagretning"), t("Vegg"), "GlobalId"],
      rader: filt(dv.rader).map((r: any) => [r.merke, t(r.art === "dør" ? "Dør" : "Vindu"), r.type, r.etasje, mm(r.bredde), mm(r.hoyde), jaNei(r.utvendig), r.brann, r.lyd, r.uverdi, t(SLAG[r.slag] || r.slag), r.vegg, r.id]) });
    if (dv) ark.push({ navn: t("Mangelliste"), kolonner: [t("Del"), t("Felt"), t("Mangel"), "GlobalId"], rader: filt(dv.mangler.map((m: any) => ({ ...m, etasje: (dv.rader.find((r: any) => r.id === m.id) || {}).etasje }))).map((m: any) => [m.del, t(m.felt), m.feil, m.id]) });
    if (ar) ark.push({ navn: t("Arealer"), kolonner: [t("Etasje"), "BTA m²", "BRA m²", t("Kilde")], tall: [1, 2], rader: ar.rader.map((r: any) => [r.etasje, r.BTA, r.BRA, t(r.kilde)]) });
    if (of) ark.push({ navn: t("Overflater"), kolonner: [t("Nummer"), t("Navn"), t("Etasje"), t("Gulv"), t("Vegg"), t("Himling"), t("List"), t("Gulv") + " m²", t("Himling") + " m²", t("Vegg netto") + " m²", t("Gulvlister") + " m"], tall: [7, 8, 9, 10],
      rader: filt(of.rader).map((r: any) => [r.nummer, r.navn, r.etasje, r.overflater.gulv, r.overflater.vegg, r.overflater.himling, r.overflater.list, r.mengde?.gulv, r.mengde?.himling, r.mengde?.veggNetto, r.mengde?.lister]) });
    if (ffe) ark.push({ navn: t("Møbelliste (FF&E)"), kolonner: [t("Del"), t("Produsent"), t("Produkt"), t("Artikkelnr."), t("Farge"), t("Leverandør"), t("Antall"), t("Enhetspris"), t("Sum"), t("Rom")], tall: [6, 7, 8],
      rader: ffe.rader.map((r: any) => [t(r.navn), r.produsent || "", r.produkt || "", r.artikkelnr || "", r.farge || "", r.leverandor || "", r.antall, r.pris, r.sum, r.rom.join(", ")]) });
    if (rs) ark.push({ navn: t("Farger og romkrav"), kolonner: [t("Nummer"), t("Navn"), t("Etasje"), t("Gulv"), t("Vegg"), t("Himling"), t("List"), t("Bruk av rommet"), t("Belysning (lux)"), t("Lydkrav"), t("Temperatur"), t("Merknad"), t("Møbler")],
      rader: filt(rs.rader).map((r: any) => [r.nummer, r.navn, r.etasje, ...["gulv", "vegg", "himling", "list"].map((f) => [r.overflater[f] ? t(r.overflater[f]) : "", r.farger[f].kode].filter(Boolean).join(" – ")),
        r.krav.bruk, r.krav.lux, r.krav.lyd, r.krav.temperatur, r.krav.merknad, r.mobler.map((m: any) => `${m.antall} × ${t(m.navn)}`).join(", ")]) });
    if (br?.celler?.length) ark.push({ navn: t("Brannceller"), kolonner: [t("Celle"), t("Type"), t("Brannmotstand"), t("Rom"), t("Areal") + " m²"], tall: [4],
      rader: br.celler.map((c: any) => [c.celle, t(c.type), c.klasse, c.rom.map((r: any) => r.navn).join(", "), c.areal]) });
    if (ly?.rader?.length) ark.push({ navn: t("Lyd"), kolonner: [t("Del"), t("Etasje"), t("Mellom"), t("Har"), t("Status")], tall: [],
      rader: ly.rader.map((r: any) => [t(r.del === "dekke" ? "Dekke" : "Vegg"), r.etasje, r.mellom, r.har, r.ok ? "OK" : t(r.melding.startsWith("Under") ? "Under kravet" : r.melding)]) });
    if (hu?.rader?.length) ark.push({ navn: t("Hull for føringer"), kolonner: [t("Nr"), t("Etasje"), t("Vegg"), t("Føring"), t("System"), t("Mål") + " mm", t("Senter") + " m", t("Underkant") + " m", t("Status")], tall: [6, 7],
      rader: hu.rader.map((r: any) => [r.nr, r.etasje, r.veggNavn, r.foringNavn, r.system, r.form === "rund" ? `Ø${Math.round(r.bredde * 1000)}` : `${Math.round(r.bredde * 1000)}×${Math.round(r.hoyde * 1000)}`, r.senter, r.underkant, r.laget ? t("Laget") : t("Foreslått")]) });
    if (fm?.rader?.length) ark.push({ navn: t("Malte flater"), kolonner: [t("Del"), t("Materiale"), t("Farge"), t("Areal") + " m²"], tall: [3],
      rader: fm.rader.map((r: any) => [r.navn, r.materiale, r.farge, r.areal]) });
    if (bl?.rader?.length) ark.push({ navn: t("Bøyeliste"), kolonner: [t("Pos"), t("Del"), "Ø", t("Form"), t("Lengde") + " m", t("Antall"), t("Lengde") + " " + t("totalt") + " m", t("Vekt") + " kg"], tall: [2, 4, 5, 6, 7],
      rader: bl.rader.map((r: any) => [r.pos, t(r.del), r.diameter, t(r.form), r.lengde, r.antall, r.totalLengde, r.vekt]) });
    if (fh) {
      ark.push({ navn: t("Fliser"), kolonner: [t("Rom"), t("Gulvfliser"), t("Hele fliser"), t("Kappede fliser"), t("Bestilling"), t("Veggfliser"), t("Areal") + " m²", t("Hele fliser"), t("Kappede fliser"), t("Bestilling")], tall: [2, 3, 4, 6, 7, 8, 9],
        rader: fh.fliser.map((r: any) => [r.rom, r.gulv ? `${mm(r.gulv.bredde)} × ${mm(r.gulv.lengde)}` : "", r.gulv?.hele, r.gulv?.kappede, r.gulv?.bestilling, r.vegg ? `${mm(r.vegg.bredde)} × ${mm(r.vegg.lengde)}` : "", r.vegg?.areal, r.vegg?.hele, r.vegg?.kappede, r.vegg?.bestilling]) });
      ark.push({ navn: t("Himling"), kolonner: [t("Rom"), t("Himling"), t("Himlingshøyde") + " mm", t("Areal") + " m²", t("Himlingsraster"), t("Plater")], tall: [2, 3],
        rader: fh.himling.map((r: any) => [r.rom, r.himling ? t(r.himling) : "", Math.round(r.hoyde * 1000), r.areal, r.raster ? `${mm(r.raster.bredde)} × ${mm(r.raster.lengde)}` : "", r.plater ? r.plater.hele + r.plater.kappede : null]) });
    }
    if (lk) {
      ark.push({ navn: t("Beplantning"), kolonner: [t("Art"), t("Antall"), t("Lengde") + " m"], tall: [1, 2], rader: lk.planter.map((r: any) => [t(r.navn), r.antall, r.lengde]) });
      ark.push({ navn: t("Landskap"), kolonner: [t("Del"), t("Antall"), t("Lengde") + " m", t("Areal") + " m²"], tall: [1, 2, 3],
        rader: [...lk.flater.map((r: any) => [t(r.navn), r.antall, null, r.areal]), ...lk.linjer.map((r: any) => [t(r.navn), r.antall, r.lengde, r.areal || null])] });
    }
    if (rom) ark.push({ navn: t("Romskjema"), kolonner: [t("Nummer"), t("Navn"), t("Etasje"), t("Areal") + " m²", t("Omkrets") + " m", t("Høyde") + " m", t("Volum") + " m³", t("Kilde")], tall: [3, 4, 5, 6],
      rader: filt(rom.rader).map((r: any) => [r.nummer, r.navn, r.etasje, r.areal, r.omkrets, r.hoyde, r.volum, t(r.kilde)]) });
    if (mg) {
      ark.push({ navn: t("Mengder"), kolonner: [t("Gruppe"), t("Antall"), t("Lengde") + " m", (netto ? t("Areal netto") : t("Areal brutto")) + " m²", t("Volum") + " m³"], tall: [2, 3, 4],
        rader: mengdeGrupper.map((g) => [g.navn, g.antall, g.lengde || null, g.areal || null, g.volum || null]) });
      ark.push({ navn: t("Alle deler"), kolonner: [t("Klasse"), t("Navn"), t("Type"), t("Etasje"), "NS 3451", t("Antall"), t("Lengde") + " m", t("Høyde") + " m", t("Tykkelse") + " m", t("Areal netto") + " m²", t("Areal brutto") + " m²", t("Volum") + " m³", t("Kilde"), "GlobalId"], tall: [6, 7, 8, 9, 10, 11],
        rader: filt(mg.rader).map((r: any) => { const q = r.mengde; return [klasseNavn(r.klasse), r.navn, r.type, r.etasje, r.ns3451 ? `${r.ns3451}${r.nsKilde === "foreslått" ? " (" + t("foreslått") + ")" : ""}` : "", q.antall, q.lengde, q.hoyde, q.tykkelse, q.arealNetto, q.arealBrutto, q.volum, Object.values(r.kilde || {}).includes("beregnet") ? t("beregnet") : "IFC", r.id]; }) });
      ark.push({ navn: "BTA", kolonner: [t("Etasje"), "BTA m²"], tall: [1], rader: mg.bta.map((b: any) => [b.etasje, b.bta]) });
    }
    if (el) {
      ark.push({ navn: t("Elektro"), kolonner: [t("Symbol"), t("Etasje"), t("Kurs"), t("Uttak"), t("Monteringshøyde") + " mm", "GlobalId"], rader: filt(el.punkter).map((p: any) => [t(p.symbol), p.etasje, p.kursNavn, p.uttak, mm(p.hoyde), p.id]) });
      ark.push({ navn: t("Kurser"), kolonner: [t("Tavle"), t("Kurs"), t("Sikring") + " A", t("Kabeltype"), t("Punkter"), t("Kabel") + " m", t("Trekkerør") + " m"], tall: [5, 6],
        rader: el.kurser.map((k: any) => [k.tavleNavn, k.navn, k.sikring, k.kabeltype, Object.entries(k.punkter).map(([s, n]) => `${n} ${t(s)}`).join(", "), k.kabel, k.ror]) });
    }
    if (vvs) {
      ark.push({ navn: "VVS", kolonner: [t("System"), t("Art"), t("Dimensjon"), t("Lengde") + " m", t("Deler"), t("Bend")], tall: [3],
        rader: vvs.strekk.map((x: any) => [t(x.system), t(x.art), x.dimensjon, x.lengde || null, x.deler || null, x.bend || null]) });
      ark.push({ navn: t("Luftmengder"), kolonner: [t("Rom"), t("Areal") + " m²", t("Tilluft") + " m³/h", t("Avtrekk") + " m³/h", "m³/h·m²"], tall: [1, 2, 3, 4],
        rader: vvs.rom.map((r: any) => [r.rom, r.areal, r.tilluft, r.avtrekk, r.areal ? Math.max(r.tilluft, r.avtrekk) / r.areal : null]) });
    }
    if (en) ark.push({ navn: t("Energigrunnlag"), kolonner: [t("Del"), t("Navn"), t("Type"), t("Etasje"), t("Retning"), t("Areal") + " m²", "U W/m²K", "U·A W/K", "GlobalId"], tall: [5, 6, 7],
      rader: en.deler.map((d: any) => [t(d.del), d.navn, d.type, d.etasje, d.retning ? t(d.retning) : "", d.areal, d.u, d.ua, d.id]) });
    return ark;
  };
  const tilExcel = async () => {
    const s = await window.vidde.velgLagre([{ name: t("Regneark"), extensions: ["xlsx"] }], `${status?.navn || "Prosjekt"} – ${t("lister")}.xlsx`); if (!s) return;
    try { const r = await motor("excel", { sti: /\.xlsx$/i.test(s) ? s : s + ".xlsx", ark: tabeller() }); settMelding(t("Lagret") + ": " + r.sti); }
    catch (e) { settMelding(String((e as Error).message)); }
  };
  const tilPlan = async () => {
    if (!plan) return;
    const s = await window.vidde.velgLagre([{ name: "MS Project XML", extensions: ["xml"] }], `${status?.navn || "Prosjekt"} – ${t("fremdrift")}.xml`); if (!s) return;
    try { const r = await motor("planXml", { sti: /\.xml$/i.test(s) ? s : s + ".xml", rekkefolge: plan.rekkefolge, start: plan.start }); settMelding(t("{0} aktiviteter lagret", r.aktiviteter)); settPlan(null); }
    catch (e) { settMelding(String((e as Error).message)); }
  };

  const Rad = ({ id, children, feil }: { id: string; children: any; feil?: boolean }) => (
    <tr className={feil ? "feil" : ""} onDoubleClick={() => visDel(id)} title={t("Dobbeltklikk for å vise i modellen")}>{children}</tr>
  );
  const Felt = ({ r, felt, verdi, bred }: { r: any; felt: string; verdi: any; bred?: boolean }) => (
    <input className={bred ? "bred" : ""} defaultValue={verdi ?? ""} key={r.id + felt + String(verdi)}
      onBlur={(e) => { const v = e.target.value; if (v !== String(verdi ?? "")) settFelt(r.id, felt, v); }}
      onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} />
  );

  const manglerPerId = useMemo(() => { const s = new Set<string>(); dv?.mangler.forEach((m: any) => s.add(m.id)); return s; }, [dv]);

  return (
    <main className="va-lister">
      <div className="va-info">
        <div className="va-segment">
          {([["dorvindu", "Dører og vinduer"], ["mangler", "Mangelliste"], ["rom", "Romskjema"], ["overflater", "Overflater"], ["farger", "Farger og romkrav"], ["ffe", "Møbelliste (FF&E)"], ["fliser", "Fliser og himling"], ["boyeliste", "Bøyeliste"], ["malte", "Malte flater"], ["brann", "Brann"], ["hull", "Hull for føringer"], ["lyd", "Lyd"], ["landskap", "Landskap"], ["arealer", "Arealer"], ["mengder", "Mengder"], ["materialer", "Materialmengder"], ["elektro", "Elektro"], ["vvs", "VVS"], ["energi", "Energi"]] as [Fane, string][]).map(([k, n]) => (
            <button key={k} className={fane === k ? "på" : ""} onClick={() => settFane(k)}>{t(n)}{k === "mangler" && dv?.mangler.length ? ` (${dv.mangler.length})` : ""}</button>
          ))}
        </div>
        <label>{t("Etasje")}<select value={etasje} onChange={(e) => settEtasje(e.target.value)}><option value="">{t("Alle")}</option>{etasjer.map((e) => <option key={e}>{e}</option>)}</select></label>
        {fane === "mengder" && <>
          <div className="va-segment"><button className={netto ? "på" : ""} onClick={() => settNetto(true)}>{t("Netto")}</button><button className={!netto ? "på" : ""} onClick={() => settNetto(false)}>{t("Brutto")}</button></div>
          <label>{t("Grupper etter")}<select value={grupper} onChange={(e) => settGrupper(e.target.value as any)}>
            <option value="ns">NS 3451</option><option value="type">{t("Type")}</option><option value="klasse">{t("Klasse")}</option></select></label>
          <label className="va-hake"><input type="checkbox" checked={alleDeler} onChange={(e) => settAlleDeler(e.target.checked)} />{t("Vis alle deler")}</label>
        </>}
        {fane === "dorvindu" && dv && <>
          <button onClick={async () => { const r = await kjor("nummerer", { art: "dor" }); const r2 = await kjor("nummerer", { art: "vindu" }); settMelding(t("Nummererte {0} dører og vinduer", (r?.antall || 0) + (r2?.antall || 0))); }}
            title={t("Gir alle dører og vinduer merker etasje for etasje: D101, D102 … og V101, V102 …")}>{t("Nummerer alle")}</button>
          <button onClick={async () => { const r = await kjor("nummerer", { art: "dor", bareUten: true }); const r2 = await kjor("nummerer", { art: "vindu", bareUten: true }); settMelding(t("Nummererte {0} dører og vinduer", (r?.antall || 0) + (r2?.antall || 0))); }}
            title={t("Gir merke bare til dører og vinduer som mangler det")}>{t("Nummerer de uten merke")}</button>
        </>}
        {fane === "overflater" && of && <>
          <button disabled={!valgte.length} onClick={async () => { const r = await kjor("lagBelegg", { ids: valgte }); settMelding(t("Laget {0} gulv, himlinger og gulvlister", (r?.nye || []).length)); }}
            title={t("Lager gulvbelegg, himling og gulvlister (avbrutt ved dørene) som egne deler i de valgte rommene")}>{t("Lag gulv, himling og lister")}</button>
        </>}
        <div className="va-fyll" />
        {laster && <span className="va-tom">{t("Regner …")}</span>}
        {melding && <span className="va-tom" onClick={() => settMelding("")}>{melding}</span>}
        {fane === "energi" && <button onClick={async () => {
          const st = await window.vidde.velgLagre([{ name: "gbXML", extensions: ["xml"] }], `${status?.navn || "Prosjekt"} – gbXML.xml`); if (!st) return;
          try { await motor("gbxml", { sti: /\.xml$/i.test(st) ? st : st + ".xml" }); settMelding(t("Lagret")); } catch (e) { settMelding(String((e as Error).message)); }
        }} title={t("Forenklet gbXML med rom og ytterflater")}>gbXML</button>}
        <button onClick={tilExcel}>{t("Regneark (.xlsx)")}</button>
        <button onClick={() => settSkriv({ ns: false })} title={t("Mengdene skrives inn i IFC-fila, så kalkylen i MTN-reg kan lese dem")}>{t("Mengder til IFC (kalkyle)")}</button>
        <button onClick={() => settPlan({ rekkefolge: "etasjevis", start: new Date().toISOString().slice(0, 10) })}>{t("Til planleggeren")}</button>
      </div>

      <div className="va-tabell-flate">
        {fane === "dorvindu" && dv && !dv.rader.length && <p className="va-tom va-sentrert">{t("Ingen dører eller vinduer ennå. Sett dem inn i en vegg med Dør- eller Vindu-verktøyet.")}</p>}
        {fane === "dorvindu" && dv && <table className="va-tabell">
          <thead><tr><th>{t("Merke")}</th><th>{t("Art")}</th><th>{t("Type")}</th><th>{t("Etasje")}</th><th className="tall">{t("Bredde")}</th><th className="tall">{t("Høyde")}</th>
            <th>{t("Utvendig")}</th><th>{t("Brannklasse")}</th><th>{t("Lydklasse")}</th><th>U-verdi</th><th>{t("Slagretning")}</th><th>{t("Vegg")}</th></tr></thead>
          <tbody>{filt(dv.rader as any[]).map((r) => <Rad key={r.id} id={r.id} feil={manglerPerId.has(r.id)}>
            <td><Felt r={r} felt="merke" verdi={r.merke} /></td><td>{t(r.art === "dør" ? "Dør" : "Vindu")}</td><td>{r.type}</td><td>{r.etasje}</td>
            <td className="tall">{mm(r.bredde)}</td><td className="tall">{mm(r.hoyde)}</td>
            <td><select value={r.utvendig == null ? "" : r.utvendig ? "1" : "0"} onChange={(e) => settFelt(r.id, "utvendig", e.target.value === "" ? "" : e.target.value === "1")}>
              <option value="">–</option><option value="1">{t("Ja")}</option><option value="0">{t("Nei")}</option></select></td>
            <td><Felt r={r} felt="brann" verdi={r.brann} /></td><td><Felt r={r} felt="lyd" verdi={r.lyd} /></td><td><Felt r={r} felt="uverdi" verdi={r.uverdi} /></td>
            <td>{r.slag && !/NOTDEFINED|USERDEFINED/.test(r.slag) ? t(SLAG[r.slag] || r.slag) : ""}</td><td>{r.vegg}</td>
          </Rad>)}</tbody>
        </table>}

        {fane === "mangler" && dv && (dv.mangler.length ? <table className="va-tabell">
          <thead><tr><th>{t("Del")}</th><th>{t("Felt")}</th><th>{t("Mangel")}</th></tr></thead>
          <tbody>{dv.mangler.filter((m: any) => !etasje || (dv.rader.find((r: any) => r.id === m.id) || {}).etasje === etasje).map((m: any, i: number) =>
            <Rad key={m.id + i} id={m.id}><td>{m.del}</td><td>{t(m.felt)}</td><td>{m.feil}</td></Rad>)}</tbody>
        </table> : <p className="va-tom va-sentrert">{t("Ingen mangler funnet i dører og vinduer.")}</p>)}

        {fane === "materialer" && <Materialmengder motor={motor} />}
        {fane === "ffe" && ffe && (!ffe.rader.length ? <p className="va-tom va-sentrert">{t("Ingen møbler, sanitær eller lamper ennå.")}</p> : <table className="va-tabell">
          <thead><tr><th>{t("Del")}</th><th>{t("Produsent")}</th><th>{t("Produkt")}</th><th>{t("Artikkelnr.")}</th><th>{t("Farge")}</th><th>{t("Leverandør")}</th><th className="tall">{t("Antall")}</th><th className="tall">{t("Enhetspris")}</th><th className="tall">{t("Sum")}</th><th>{t("Rom")}</th></tr></thead>
          <tbody>{(ffe.rader as any[]).map((r, i) => <tr key={i} onClick={() => visDel(r.ids[0])}>
            <td>{t(r.navn)}</td>
            {(["produsent", "produkt", "artikkelnr", "farge", "leverandor"] as const).map((f) => <td key={f}><input defaultValue={r[f] || ""} key={`${f}${r[f]}`} onClick={(e) => e.stopPropagation()}
              onBlur={(e) => { if (e.target.value !== (r[f] || "")) void kjor("settProdukt", { ids: r.ids, verdier: { [f]: e.target.value } }); }} /></td>)}
            <td className="tall">{r.antall}</td>
            <td className="tall"><input style={{ width: 90 }} defaultValue={r.pris ?? ""} key={`p${r.pris}`} onClick={(e) => e.stopPropagation()}
              onBlur={(e) => { if (e.target.value !== String(r.pris ?? "")) void kjor("settProdukt", { ids: r.ids, verdier: { pris: e.target.value } }); }} /></td>
            <td className="tall">{r.sum != null ? n1(r.sum, 0) : ""}</td><td>{r.rom.join(", ")}</td></tr>)}</tbody>
          <tfoot><tr><td colSpan={8}>{t("Sum")}{ffe.utenPris ? ` – ${t("{0} uten pris", ffe.utenPris)}` : ""}</td><td className="tall">{n1(ffe.sum, 0)}</td><td /></tr></tfoot>
        </table>)}
        {fane === "farger" && rs && (!rs.rader.length ? <p className="va-tom va-sentrert">{t("Ingen rom ennå. Tegn rom med Rom-verktøyet.")}</p> : <table className="va-tabell">
          <thead><tr><th>{t("Nummer")}</th><th>{t("Navn")}</th>{["Gulv", "Vegg", "Himling", "List"].map((f) => <th key={f}>{t(f)}</th>)}<th>{t("Bruk av rommet")}</th><th>{t("Belysning (lux)")}</th><th>{t("Lydkrav")}</th><th>{t("Merknad")}</th></tr></thead>
          <tbody>{filt(rs.rader as any[]).map((r) => <tr key={r.id}>
            <td>{r.nummer}</td><td>{r.navn}</td>
            {(["gulv", "vegg", "himling", "list"] as const).map((f) => <td key={f} title={r.overflater[f] ? t(r.overflater[f]) : ""}><span className="va-rad" style={{ gap: 4, flexWrap: "nowrap" }}>
              <input type="color" value={r.farger[f].farge || "#ffffff"} style={{ width: 26, height: 22, padding: 0, opacity: r.farger[f].farge ? 1 : 0.4 }} onChange={(e) => void kjor("settRomfarger", { ids: [r.id], verdier: { [f]: { farge: e.target.value } } })} />
              <input style={{ width: 110 }} placeholder={t("Fargekode")} defaultValue={r.farger[f].kode} key={`${f}${r.farger[f].kode}`} onBlur={(e) => { if (e.target.value !== r.farger[f].kode) void kjor("settRomfarger", { ids: [r.id], verdier: { [f]: { kode: e.target.value } } }); }} /></span></td>)}
            {(["bruk", "lux", "lyd", "merknad"] as const).map((k) => <td key={k}><input style={{ width: k === "merknad" ? 160 : 90 }} defaultValue={r.krav[k]} key={`${k}${r.krav[k]}`}
              onBlur={(e) => { if (e.target.value !== r.krav[k]) void kjor("settRomkrav", { ids: [r.id], verdier: { [k]: e.target.value } }); }} /></td>)}
          </tr>)}</tbody></table>)}
        {fane === "farger" && rs && !!rs.rader.length && <p className="va-tom">{t("Fargekoden er fri tekst fra fargekartet du bruker. Visningsfargen brukes på gulvbelegg og himling når de lages fra overflatene.")}</p>}
        {fane === "fliser" && fh && !(fh.fliser || []).length && !(fh.himling || []).length && <p className="va-tom va-sentrert">{t("Ingen fliser eller himlingsraster ennå. Velg et rom og sett gulvfliser, veggfliser eller himlingsraster i egenskapene.")}</p>}
        {fane === "fliser" && fh && <>
          <table className="va-tabell"><thead><tr><th>{t("Rom")}</th><th>{t("Gulvfliser")}</th><th className="tall">{t("Hele fliser")}</th><th className="tall">{t("Kappede fliser")}</th><th className="tall">{t("Bestilling")}</th>
            <th>{t("Veggfliser")}</th><th className="tall">{t("Areal")} m²</th><th className="tall">{t("Hele fliser")}</th><th className="tall">{t("Kappede fliser")}</th><th className="tall">{t("Bestilling")}</th></tr></thead>
            <tbody>{(fh.fliser as any[]).map((r) => <tr key={r.id} onClick={() => visDel(r.id)}><td>{r.rom}</td>
              <td>{r.gulv ? `${mm(r.gulv.bredde)} × ${mm(r.gulv.lengde)}` : ""}</td><td className="tall">{r.gulv?.hele ?? ""}</td><td className="tall">{r.gulv?.kappede ?? ""}</td><td className="tall">{r.gulv?.bestilling ?? ""}</td>
              <td>{r.vegg ? `${mm(r.vegg.bredde)} × ${mm(r.vegg.lengde)}` : ""}</td><td className="tall">{r.vegg ? n1(r.vegg.areal, 1) : ""}</td><td className="tall">{r.vegg?.hele ?? ""}</td><td className="tall">{r.vegg?.kappede ?? ""}</td><td className="tall">{r.vegg?.bestilling ?? ""}</td></tr>)}</tbody></table>
          <table className="va-tabell"><thead><tr><th>{t("Rom")}</th><th>{t("Himling")}</th><th className="tall">{t("Himlingshøyde")}</th><th className="tall">{t("Areal")} m²</th><th>{t("Himlingsraster")}</th><th className="tall">{t("Plater")}</th></tr></thead>
            <tbody>{(fh.himling as any[]).map((r) => <tr key={r.id} onClick={() => visDel(r.id)}><td>{r.rom}</td><td>{r.himling ? t(r.himling) : ""}</td><td className="tall">{mm(r.hoyde)}</td><td className="tall">{n1(r.areal, 1)}</td>
              <td>{r.raster ? `${mm(r.raster.bredde)} × ${mm(r.raster.lengde)}` : ""}</td><td className="tall">{r.plater ? `${r.plater.hele} + ${r.plater.kappede}` : ""}</td></tr>)}</tbody></table>
        </>}
        {fane === "boyeliste" && bl && (!bl.rader.length ? <p className="va-tom va-sentrert">{t("Ingen armering ennå. Velg en betongdel og trykk «Legg inn armering».")}</p> : <>
          <table className="va-tabell"><thead><tr><th>{t("Pos")}</th><th>{t("Del")}</th><th className="tall">Ø</th><th>{t("Form")}</th><th className="tall">{t("Lengde")} m</th><th className="tall">{t("Antall")}</th><th className="tall">{t("Lengde")} {t("totalt")} m</th><th className="tall">{t("Vekt")} kg</th></tr></thead>
            <tbody>{(bl.rader as any[]).map((r) => <tr key={r.pos}><td>{r.pos}</td><td>{t(r.del)}</td><td className="tall">{r.diameter}</td><td>{t(r.form)}</td><td className="tall">{n1(r.lengde)}</td><td className="tall">{r.antall}</td><td className="tall">{n1(r.totalLengde, 1)}</td><td className="tall">{n1(r.vekt, 1)}</td></tr>)}</tbody>
            <tfoot><tr><td colSpan={7}>{t("Sum")} – {Object.entries(bl.perDiameter).map(([d, v]) => `Ø${d}: ${n1(v as number, 1)} kg`).join(", ")}</td><td className="tall">{n1(bl.vekt, 1)}</td></tr></tfoot></table></>)}
        {fane === "brann" && br && (!br.celler.length ? <p className="va-tom va-sentrert">{t("Ingen brannceller ennå. Velg et rom og skriv inn celle under Branncelle i egenskapene.")}</p> : <>
          <table className="va-tabell"><thead><tr><th>{t("Celle")}</th><th>{t("Type")}</th><th>{t("Brannmotstand")}</th><th>{t("Rom")}</th><th className="tall">{t("Areal")} m²</th></tr></thead>
            <tbody>{(br.celler as any[]).map((c) => <tr key={c.celle}><td><span style={{ display: "inline-block", width: 12, height: 12, background: c.farge, border: "1px solid #999", verticalAlign: "middle" }} /> {c.celle}</td><td>{t(c.type)}</td><td>{c.klasse}</td><td>{c.rom.map((r: any) => r.navn).join(", ")}</td><td className="tall">{n1(c.areal, 1)}</td></tr>)}</tbody></table>
          {bk && <><p className={bk.feil ? "" : "va-tom"}>{bk.feil ? t("{0} brannskiller må sjekkes:", bk.feil) : t("Alle vegger og dører mellom brannceller har brannklasse.")}</p>
          <table className="va-tabell"><thead><tr><th>{t("Del")}</th><th>{t("Etasje")}</th><th>{t("Mellom")}</th><th>{t("Krav")}</th><th>{t("Har")}</th><th>{t("Status")}</th></tr></thead>
            <tbody>{(bk.funn as any[]).map((f) => <Rad key={f.id} id={f.id}><td>{t(f.del === "dør" ? "Dør" : "Vegg")}</td><td>{f.etasje}</td><td>{f.celler}</td><td>{f.krav}</td><td>{f.har || "–"}</td><td style={{ color: f.ok ? "#15803d" : "#b91c1c" }}>{f.ok ? "✓" : t(f.melding)}</td></Rad>)}</tbody></table></>}
          <p className="va-tom">{t("Veiledende kontroll med egne regler: skillevegger skal ha minst cellens brannmotstand, og dører i dem egen klasse. Brannrådgiveren bestemmer cellene og klassene.")}</p></>)}
        {fane === "brann" && ra && !!ra.rader.length && <>
          <h4>{t("Rømningsavstand")}</h4>
          <p className="va-tom">{t("Lengste gangavstand fra rommet til nærmeste utgang (dør i yttervegg, rømningsvei eller trapperom), rundt vegger og gjennom dører.")} {t("Grense")}: <input type="number" min={1} max={200} step={1} defaultValue={ra.maks} style={{ width: 60 }}
            onBlur={async (e) => { const v = Number(e.target.value); if (v > 0 && v !== ra.maks) { await motor("settRomningsgrense", { maks: v }); settRa(await motor("romningsavstand", {})); } }} /> m</p>
          <table className="va-tabell"><thead><tr><th>{t("Rom")}</th><th>{t("Etasje")}</th><th className="tall">{t("Lengste vei")} m</th><th>{t("Status")}</th></tr></thead>
            <tbody>{(ra.rader as any[]).map((r) => <Rad key={r.id} id={r.id}><td>{r.navn}</td><td>{r.etasje}</td><td className="tall">{r.lengst == null ? "–" : n1(r.lengst, 1)}</td>
              <td style={{ color: r.ok ? "#15803d" : "#b91c1c" }}>{r.ok ? "✓" : !r.utganger ? t("Ingen utgang i etasjen") : !r.naar ? t("Ingen vei ut") : t("Over grensen")}</td></Rad>)}</tbody></table></>}
        {fane === "lyd" && ly && (!ly.enheter ? <p className="va-tom va-sentrert">{t("Ingen bruksenheter ennå. Lydkontrollen sjekker vegger og dekker mellom bruksenhetene.")}</p> : <>
          <p>{t("Krav til luftlyd mellom enhetene")}: R'w ≥ <input type="number" min={20} max={80} step={1} defaultValue={ly.krav} style={{ width: 60 }} onBlur={async (e) => { const v = Number(e.target.value); if (v && v !== ly.krav) { await motor("settLydkrav", { luftlyd: v }); settLy(await motor("lydkontroll", {})); } }} /> dB · {ly.feil ? t("{0} skiller må sjekkes", ly.feil) : t("Alle skiller har lydklasse som holder.")}</p>
          <table className="va-tabell"><thead><tr><th>{t("Del")}</th><th>{t("Etasje")}</th><th>{t("Mellom")}</th><th>{t("Har")}</th><th>{t("Status")}</th></tr></thead>
            <tbody>{(ly.rader as any[]).map((r, i) => <Rad key={r.id + i} id={r.id}><td>{t(r.del === "dekke" ? "Dekke" : "Vegg")}</td><td>{r.etasje}</td><td>{r.mellom}</td><td>{r.har || "–"}</td>
              <td style={{ color: r.ok ? "#15803d" : "#b91c1c" }}>{r.ok ? "✓" : r.melding.startsWith("Under") ? t("Under kravet") : t(r.melding)}</td></Rad>)}</tbody></table>
          <p className="va-tom">{t("Veiledende kontroll med egne regler: vegger og dekker mellom bruksenheter, og mellom en enhet og fellesareal, skal ha lydklasse minst lik kravet. Akustikeren bestemmer kravene.")}</p></>)}
        {fane === "hull" && hu && (!hu.rader.length ? <p className="va-tom va-sentrert">{t("Ingen rør eller kanaler går gjennom vegger ennå.")}</p> : <>
          <div className="va-rad"><span>{t("{0} hull, {1} ikke laget ennå.", hu.rader.length, hu.mangler)}</span>
            <label>{t("Klaring")} <input type="number" min={0} max={500} step={10} defaultValue={Math.round(hu.klaring * 1000)} style={{ width: 60 }} onBlur={async (e) => settHu(await motor("hullforslag", { klaring: Number(e.target.value) / 1000 }))} /> mm</label>
            <button className="hoved" disabled={!hu.mangler} onClick={async () => { await motor("lagHull", { klaring: hu.klaring }); window.dispatchEvent(new Event("va-last-hele")); settHu(await motor("hullforslag", { klaring: hu.klaring })); }}>{t("Lag hullene som mangler")}</button></div>
          <table className="va-tabell"><thead><tr><th>{t("Nr")}</th><th>{t("Etasje")}</th><th>{t("Vegg")}</th><th>{t("Føring")}</th><th>{t("Mål")}</th><th className="tall">{t("Senter")} m</th><th className="tall">{t("Underkant")} m</th><th>{t("Status")}</th></tr></thead>
            <tbody>{(hu.rader as any[]).map((r) => <Rad key={r.nr} id={r.hull || r.foring}><td>{r.nr}</td><td>{r.etasje}</td><td>{r.veggNavn}</td><td>{r.foringNavn}</td><td>{r.form === "rund" ? `Ø${Math.round(r.bredde * 1000)}` : `${Math.round(r.bredde * 1000)}×${Math.round(r.hoyde * 1000)}`}</td>
              <td className="tall">{n1(r.senter, 2)}</td><td className="tall">{n1(r.underkant, 2)}</td><td style={{ color: r.laget ? "#15803d" : "#c2410c" }}>{r.laget ? t("Laget") : t("Foreslått")}</td></Rad>)}</tbody></table>
          <p className="va-tom">{t("Rør og kanaler som går gjennom vegger får et hull med klaring rundt. Hullplanen per etasje står i prosjektkartet. Loddrette føringer gjennom dekker er ikke med ennå.")}</p></>)}
        {fane === "malte" && fm && (!fm.rader.length ? <p className="va-tom va-sentrert">{t("Ingen malte flater ennå. Bruk «Mal flate» og klikk på en flate i 3D.")}</p> : <>
          <table className="va-tabell"><thead><tr><th>{t("Materiale")}</th><th>{t("Farge")}</th><th className="tall">{t("Areal")} m²</th></tr></thead>
            <tbody>{(fm.sum as any[]).map((r) => <tr key={r.materiale + r.farge}><td>{r.materiale}</td><td><span style={{ display: "inline-block", width: 12, height: 12, background: r.farge, border: "1px solid #999", verticalAlign: "middle" }} /> {r.farge}</td><td className="tall">{n1(r.areal, 1)}</td></tr>)}</tbody></table>
          <table className="va-tabell"><thead><tr><th>{t("Del")}</th><th>{t("Materiale")}</th><th className="tall">{t("Areal")} m²</th></tr></thead>
            <tbody>{(fm.rader as any[]).map((r, i) => <Rad key={r.id + i} id={r.id}><td>{t(r.navn)}</td><td>{r.materiale}</td><td className="tall">{n1(r.areal, 1)}</td></Rad>)}</tbody></table></>)}
        {fane === "landskap" && lk && <>
          <table className="va-tabell"><thead><tr><th>{t("Art")}</th><th className="tall">{t("Antall")}</th><th className="tall">{t("Lengde")} m</th></tr></thead>
            <tbody>{(lk.planter as any[]).map((r) => <tr key={r.art}><td>{t(r.navn)}</td><td className="tall">{r.antall || ""}</td><td className="tall">{r.lengde ? n1(r.lengde, 1) : ""}</td></tr>)}</tbody></table>
          <table className="va-tabell"><thead><tr><th>{t("Del")}</th><th className="tall">{t("Antall")}</th><th className="tall">{t("Lengde")} m</th><th className="tall">{t("Areal")} m²</th></tr></thead>
            <tbody>{(lk.flater as any[]).map((r) => <tr key={r.art}><td>{t(r.navn)}</td><td className="tall">{r.antall}</td><td /><td className="tall">{n1(r.areal, 1)}</td></tr>)}
              {(lk.linjer as any[]).map((r) => <tr key={r.navn}><td>{t(r.navn)}</td><td className="tall">{r.antall}</td><td className="tall">{n1(r.lengde, 1)}</td><td className="tall">{r.areal ? n1(r.areal, 1) : ""}</td></tr>)}</tbody></table>
          {!lk.planter.length && !lk.flater.length && !lk.linjer.length && <p className="va-tom va-sentrert">{t("Ingen landskapsdeler ennå.")}</p>}
        </>}
        {fane === "rom" && rom && !rom.rader.length && <p className="va-tom va-sentrert">{t("Ingen rom ennå. Tegn rom med Rom-verktøyet.")}</p>}
        {fane === "rom" && rom && <table className="va-tabell">
          <thead><tr><th>{t("Nummer")}</th><th>{t("Navn")}</th><th>{t("Etasje")}</th><th className="tall">{t("Areal")} m²</th><th className="tall">{t("Omkrets")} m</th><th className="tall">{t("Høyde")} m</th><th className="tall">{t("Volum")} m³</th><th>{t("Kilde")}</th></tr></thead>
          <tbody>{filt(rom.rader as any[]).map((r) => <Rad key={r.id} id={r.id}>
            <td>{r.nummer}</td><td>{r.navn}</td><td>{r.etasje}</td><td className="tall">{n1(r.areal, 1)}</td><td className="tall">{n1(r.omkrets)}</td><td className="tall">{n1(r.hoyde)}</td><td className="tall">{n1(r.volum)}</td><td>{t(r.kilde)}</td>
          </Rad>)}</tbody>
          <tfoot><tr><td colSpan={3}>{t("Sum")}</td><td className="tall">{n1(filt(rom.rader as any[]).reduce((s, r) => s + (r.areal || 0), 0), 1)}</td><td colSpan={4} /></tr></tfoot>
        </table>}

        {fane === "arealer" && ar && <>
          <table className="va-tabell">
            <thead><tr><th>{t("Etasje")}</th><th className="tall">BTA m²</th><th className="tall">BRA m²</th><th>{t("Kilde")}</th></tr></thead>
            <tbody>{(ar.rader as any[]).filter((r) => !etasje || r.etasje === etasje).map((r) => <tr key={r.id}><td>{r.etasje}</td><td className="tall">{n1(r.BTA, 1)}</td><td className="tall">{n1(r.BRA, 1)}</td><td>{t(r.kilde)}</td></tr>)}</tbody>
            <tfoot><tr><td>{t("Sum")}</td><td className="tall">{n1(ar.sum.BTA, 1)}</td><td className="tall">{n1(ar.sum.BRA, 1)}</td><td /></tr>
              {ar.BYA != null && <tr><td>BYA</td><td className="tall">{n1(ar.BYA, 1)}</td><td colSpan={2}><small>{t("Fotavtrykk av laveste etasje, uten utstikk og overbygg")}</small></td></tr>}</tfoot>
          </table>
          <p className="va-tom">{t(ar.merknad)}</p>
        </>}
        {fane === "overflater" && of && (() => {
          const rader = filt(of.rader as any[]);
          const sum = (k: string) => rader.reduce((s, r) => s + (r.mengde?.[k] || 0), 0);
          const velgOf = (art: string, r: any) => (
            <select value={r.overflater[art] || ""} onChange={(e) => kjor("settOverflater", { ids: valgte.includes(r.id) ? valgte : [r.id], verdier: { [art]: e.target.value } })}>
              <option value="">–</option>
              {[...new Set([...(of.bibliotek[art] || []), r.overflater[art]].filter(Boolean))].map((x: string) => <option key={x} value={x}>{t(x)}</option>)}
            </select>);
          return <table className="va-tabell">
            <thead><tr><th><input type="checkbox" checked={!!rader.length && valgte.length === rader.length} onChange={(e) => settValgte(e.target.checked ? rader.map((r) => r.id) : [])} /></th>
              <th>{t("Nummer")}</th><th>{t("Navn")}</th><th>{t("Etasje")}</th><th>{t("Gulv")}</th><th>{t("Vegg")}</th><th>{t("Himling")}</th><th>{t("List")}</th>
              <th className="tall">{t("Gulv")} m²</th><th className="tall">{t("Himling")} m²</th><th className="tall">{t("Vegg netto")} m²</th><th className="tall">{t("Gulvlister")} m</th></tr></thead>
            <tbody>{rader.map((r) => <Rad key={r.id} id={r.id}>
              <td><input type="checkbox" checked={valgte.includes(r.id)} onChange={(e) => settValgte(e.target.checked ? [...valgte, r.id] : valgte.filter((x) => x !== r.id))} /></td>
              <td>{r.nummer}</td><td>{r.navn}</td><td>{r.etasje}</td>
              <td>{velgOf("gulv", r)}</td><td>{velgOf("vegg", r)}</td><td>{velgOf("himling", r)}</td><td>{velgOf("list", r)}</td>
              <td className="tall">{n1(r.mengde?.gulv, 1)}</td><td className="tall">{n1(r.mengde?.himling, 1)}</td><td className="tall">{n1(r.mengde?.veggNetto, 1)}</td><td className="tall">{n1(r.mengde?.lister, 1)}</td>
            </Rad>)}</tbody>
            <tfoot><tr><td colSpan={8}>{t("Sum")}</td><td className="tall">{n1(sum("gulv"), 1)}</td><td className="tall">{n1(sum("himling"), 1)}</td><td className="tall">{n1(sum("veggNetto"), 1)}</td><td className="tall">{n1(sum("lister"), 1)}</td></tr></tfoot>
          </table>;
        })()}
        {fane === "overflater" && of && !of.rader.length && <p className="va-tom va-sentrert">{t("Ingen rom ennå. Tegn rom med Rom-verktøyet.")}</p>}

        {fane === "mengder" && mg && <>
          <div className="va-kort">
            {mg.bta.filter((b: any) => !etasje || b.etasje === etasje).map((b: any) => <div key={b.etasje}><small>BTA {b.etasje}</small><b>{n1(b.bta, 1)} m²</b></div>)}
            <div><small>BTA {t("sum")}</small><b>{n1(mg.bta.filter((b: any) => !etasje || b.etasje === etasje).reduce((s: number, b: any) => s + b.bta, 0), 1)} m²</b></div>
          </div>
          {!alleDeler ? <table className="va-tabell">
            <thead><tr><th>{t("Gruppe")}</th><th className="tall">{t("Antall")}</th><th className="tall">{t("Lengde")} m</th><th className="tall">{netto ? t("Areal netto") : t("Areal brutto")} m²</th><th className="tall">{t("Volum")} m³</th></tr></thead>
            <tbody>{mengdeGrupper.map((g) => <tr key={g.navn} onDoubleClick={() => g.ider[0] && visDel(g.ider[0])}>
              <td>{g.navn}{g.beregnet && <span className="va-kilde" title={t("Noen verdier er beregnet fra formen, ikke lest fra IFC-fila")}> ⓑ</span>}</td>
              <td className="tall">{g.antall}</td><td className="tall">{g.lengde ? n1(g.lengde) : ""}</td><td className="tall">{g.areal ? n1(g.areal) : ""}</td><td className="tall">{g.volum ? n1(g.volum, 3) : ""}</td></tr>)}</tbody>
          </table> : <table className="va-tabell">
            <thead><tr><th>{t("Klasse")}</th><th>{t("Navn")}</th><th>{t("Type")}</th><th>{t("Etasje")}</th><th>NS 3451</th><th className="tall">{t("Lengde")}</th><th className="tall">{t("Høyde")}</th><th className="tall">{t("Areal netto")}</th><th className="tall">{t("Areal brutto")}</th><th className="tall">{t("Volum")}</th><th>{t("Kilde")}</th></tr></thead>
            <tbody>{filt(mg.rader as any[]).map((r) => { const q = r.mengde; const ber = Object.values(r.kilde || {}).includes("beregnet"); return <Rad key={r.id} id={r.id}>
              <td>{klasseNavn(r.klasse)}</td><td>{r.navn}</td><td>{r.type}</td><td>{r.etasje}</td><td>{r.ns3451 ? `${r.ns3451}${r.nsKilde === "foreslått" ? " *" : ""}` : ""}</td>
              <td className="tall">{n1(q.lengde)}</td><td className="tall">{n1(q.hoyde)}</td><td className="tall">{n1(q.arealNetto)}</td><td className="tall">{n1(q.arealBrutto)}</td><td className="tall">{n1(q.volum, 3)}</td><td>{ber ? t("beregnet") : "IFC"}</td></Rad>; })}</tbody>
          </table>}
          <p className="va-tom">{t("* = NS 3451 foreslått ut fra delen (står ikke i fila). ⓑ = noen verdier er beregnet fra formen. Netto er uten dør- og vindusåpninger.")}</p>
        </>}

        {fane === "elektro" && el && !(el.punkter || []).length && !(el.kabler || []).length && <p className="va-tom va-sentrert">{t("Ingen elektropunkter ennå. Tegn stikk, brytere og lamper med Elektro-verktøyet under Systemer.")}</p>}
        {fane === "elektro" && el && <>
          <table className="va-tabell">
            <thead><tr><th>{t("Tavle")}</th><th>{t("Kurs")}</th><th className="tall">{t("Sikring")} A</th><th>{t("Kabeltype")}</th><th>{t("Punkter")}</th><th className="tall">{t("Kabel")} m</th><th className="tall">{t("Trekkerør")} m</th></tr></thead>
            <tbody>{el.kurser.map((k: any) => <tr key={k.id}><td>{k.tavleNavn}</td><td>{k.navn}</td><td className="tall">{k.sikring ?? ""}</td><td>{k.kabeltype}</td>
              <td>{Object.entries(k.punkter).map(([s, n]) => `${n} ${t(s)}`).join(", ")}</td><td className="tall">{n1(k.kabel, 1)}</td><td className="tall">{n1(k.ror, 1)}</td></tr>)}</tbody>
          </table>
          <h4>{t("Telling")}</h4>
          <table className="va-tabell">
            <thead><tr><th>{t("Symbol")}</th><th className="tall">{t("Antall")}</th><th className="tall">{t("Uten kurs")}</th></tr></thead>
            <tbody>{Object.entries(filt(el.punkter as any[]).reduce((m: any, p: any) => { m[p.symbol] = m[p.symbol] || [0, 0]; m[p.symbol][0]++; if (!p.kurs) m[p.symbol][1]++; return m; }, {})).map(([s, [n, u]]: any) =>
              <tr key={s}><td>{stor(t(s))}</td><td className="tall">{n}</td><td className="tall">{u || ""}</td></tr>)}</tbody>
            <tfoot><tr><td>{t("Kabel totalt")}</td><td className="tall" colSpan={2}>{n1(filt(el.kabler as any[]).filter((k) => k.symbol === "kabel").reduce((s, k) => s + (k.lengde || 0), 0), 1)} m</td></tr>
              <tr><td>{t("Rør totalt")}</td><td className="tall" colSpan={2}>{n1(filt(el.kabler as any[]).filter((k) => k.symbol === "rør").reduce((s, k) => s + (k.lengde || 0), 0), 1)} m</td></tr></tfoot>
          </table>
        </>}
      </div>

      {fane === "vvs" && vvs && !(vvs.strekk || []).length && <p className="va-tom va-sentrert">{t("Ingen rør eller kanaler ennå. Tegn dem med Rør- eller Kanal-verktøyet under Systemer.")}</p>}
        {fane === "vvs" && vvs && <div className="va-tabell-flate va-ekstra">
        <table className="va-tabell">
          <thead><tr><th>{t("System")}</th><th>{t("Art")}</th><th>{t("Dimensjon")}</th><th className="tall">{t("Lengde")} m</th><th className="tall">{t("Deler")}</th><th className="tall">{t("Bend")}</th></tr></thead>
          <tbody>{vvs.strekk.map((x: any, i: number) => <tr key={i}><td>{t(x.system)}</td><td>{t(x.art)}</td><td>{x.dimensjon}</td><td className="tall">{x.lengde ? n1(x.lengde) : ""}</td><td className="tall">{x.deler || ""}</td><td className="tall">{x.bend || ""}</td></tr>)}</tbody>
        </table>
        <h4>{t("Luftmengder per rom")}</h4>
        <table className="va-tabell">
          <thead><tr><th>{t("Rom")}</th><th className="tall">{t("Areal")} m²</th><th className="tall">{t("Tilluft")} m³/h</th><th className="tall">{t("Avtrekk")} m³/h</th><th className="tall">m³/h·m²</th></tr></thead>
          <tbody>{vvs.rom.map((r: any) => <Rad key={r.id} id={r.id}><td>{r.rom}</td><td className="tall">{n1(r.areal, 1)}</td><td className="tall">{n1(r.tilluft, 0)}</td><td className="tall">{n1(r.avtrekk, 0)}</td><td className="tall">{r.areal ? n1(Math.max(r.tilluft, r.avtrekk) / r.areal) : ""}</td></Rad>)}</tbody>
          <tfoot><tr><td>{t("Sum")}</td><td /><td className="tall">{n1(vvs.ventiler.filter((v: any) => v.system === "Tilluft").reduce((s: number, v: any) => s + (v.luftmengde || 0), 0), 0)}</td><td className="tall">{n1(vvs.ventiler.filter((v: any) => v.system === "Avtrekk").reduce((s: number, v: any) => s + (v.luftmengde || 0), 0), 0)}</td><td /></tr></tfoot>
        </table>
        <p className="va-tom">{t("Ventiler som ikke står i et rom, telles bare i summen.")}</p>
      </div>}

      {fane === "energi" && en && <div className="va-tabell-flate va-ekstra">
        <div className="va-kort">
          <div><small>{t("Oppvarmet areal")} ({t(en.braKilde)})</small><b>{n1(en.bra, 1)} m²</b></div>
          <div><small>Σ U·A</small><b>{n1(en.sumUA, 1)} W/K</b></div>
          <div><small>U·A / {t("areal")}</small><b>{en.uaPerBra != null ? n1(en.uaPerBra) : "–"} W/m²K</b></div>
          <div><small>{t("Vindu og dør av areal")}</small><b>{en.vinduDorAndel != null ? n1(en.vinduDorAndel * 100, 1) + " %" : "–"}</b></div>
          <div><small>{t("Uten U-verdi")}</small><b>{en.mangler}</b></div>
        </div>
        <table className="va-tabell">
          <thead><tr><th>{t("Del")}</th><th className="tall">{t("Areal")} m²</th><th className="tall">U·A W/K</th><th className="tall">{t("Uten U-verdi")}</th></tr></thead>
          <tbody>{en.perDel.map((d: any) => <tr key={d.del}><td>{t(d.del)}</td><td className="tall">{n1(d.areal)}</td><td className="tall">{n1(d.ua)}</td><td className="tall">{d.uten || ""}</td></tr>)}</tbody>
        </table>
        <h4>{t("Deler")}</h4>
        <table className="va-tabell">
          <thead><tr><th>{t("Del")}</th><th>{t("Navn")}</th><th>{t("Type")}</th><th>{t("Etasje")}</th><th>{t("Retning")}</th><th className="tall">{t("Areal")} m²</th><th>U W/m²K</th><th className="tall">U·A</th></tr></thead>
          <tbody>{en.deler.map((d: any) => <Rad key={d.id} id={d.id} feil={!d.u}><td>{t(d.del)}</td><td>{d.navn}</td><td>{d.type}</td><td>{d.etasje}</td><td>{d.retning ? t(d.retning) : ""}</td>
            <td className="tall">{n1(d.areal)}</td><td><Felt r={d} felt="uverdi" verdi={d.u} /></td><td className="tall">{n1(d.ua)}</td></Rad>)}</tbody>
        </table>
        <p className="va-tom">{t("Dette er et grunnlag fra modellen (arealer og U-verdier), ikke en beregning etter NS 3031. Kuldebroer, luftlekkasje og ventilasjon er ikke med. U-verdien endres på hver del.")}</p>
      </div>}

      {skriv && <div className="va-dialog-bak" onClick={() => settSkriv(null)}>
        <div className="va-dialog" onClick={(e) => e.stopPropagation()}>
          <h3>{t("Mengder til IFC (kalkyle)")}</h3>
          <p>{t("Mengdene vi har beregnet skrives inn i IFC-fila som standard mengdesett. Verdier som allerede står i fila, endres ikke. Lagre fila etterpå, og åpne den i kalkylen i MTN-reg.")}</p>
          <label className="va-hake"><input type="checkbox" checked={skriv.ns} onChange={(e) => settSkriv({ ns: e.target.checked })} />{t("Skriv også foreslått NS 3451 der fila mangler det")}</label>
          <div className="va-rad va-slutt">
            <button onClick={() => settSkriv(null)}>{t("Avbryt")}</button>
            <button className="hoved" onClick={async () => { const r = await kjor("skrivMengder", { ns: skriv.ns }); if (r) settMelding(t("Mengder skrevet på {0} deler, NS 3451 på {1}. Husk å lagre.", r.mengder, r.ns3451)); settSkriv(null); }}>{t("Skriv")}</button>
          </div>
        </div>
      </div>}

      {plan && <div className="va-dialog-bak" onClick={() => settPlan(null)}>
        <div className="va-dialog" onClick={(e) => e.stopPropagation()}>
          <h3>{t("Til planleggeren")}</h3>
          <p>{t("Lager en MS Project XML-fil med én aktivitet per etasje og bygningsdel (NS 3451). Varigheten settes til 1 dag – den settes i planleggeren eller kommer fra kalkylen.")}</p>
          <label>{t("Rekkefølge")}<select value={plan.rekkefolge} onChange={(e) => settPlan({ ...plan, rekkefolge: e.target.value })}>
            <option value="etasjevis">{t("Etasje for etasje (koblet)")}</option><option value="parallelt">{t("Uten koblinger")}</option></select></label>
          <label>{t("Startdato")}<input type="date" value={plan.start} onChange={(e) => settPlan({ ...plan, start: e.target.value })} /></label>
          <div className="va-rad va-slutt">
            <button onClick={() => settPlan(null)}>{t("Avbryt")}</button>
            <button className="hoved" onClick={tilPlan}>{t("Lagre")}</button>
          </div>
        </div>
      </div>}
    </main>
  );
}
