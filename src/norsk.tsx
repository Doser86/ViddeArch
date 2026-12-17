// ViddeArch – prosjektinformasjon, byggesøknad og sjekk mot norske krav.
import { useEffect, useState } from "react";
import { t } from "./i18n";

type Motor = (c: string, a?: unknown) => Promise<any>;
const ARK: Record<string, [number, number]> = { A4: [297, 210], A3: [420, 297], A2: [594, 420], A1: [841, 594] };

const FELT: [string, string, string?][] = [
  ["prosjekt", "Prosjektnavn"], ["byggnavn", "Byggnavn"], ["adresse", "Adresse"], ["gnrbnr", "Gnr./bnr."],
  ["tiltak", "Tiltakets art", "F.eks. nytt bolighus, tilbygg"], ["tiltakshaver", "Tiltakshaver"], ["ansvarlig", "Ansvarlig foretak"],
  ["firma", "Firma"], ["tegnet", "Tegnet av"], ["eiendomsnr", "Eiendomsnummer"], ["byggnr", "Byggnummer", "01 hovedbygg, 02 neste …"],
];

export function Prosjektinfo({ motor, kjor, lukk }: { motor: Motor; kjor: Motor; lukk: () => void }) {
  const [v, settV] = useState<any>(null);
  useEffect(() => { motor("prosjektinfo").then(settV).catch(() => settV({})); }, [motor]);
  if (!v) return null;
  const sett = (k: string, x: any) => settV({ ...v, [k]: x });
  const lagre = async () => { await kjor("settProsjektinfo", { verdier: v }); lukk(); };
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog va-prosjekt-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>{t("Prosjektinformasjon")}</h3>
        <p className="va-tom">{t("Brukes i tittelfelt, tegningsnummer, filnavn og IFC.")}</p>
        <div className="va-to-kol">
          {FELT.map(([k, n, ph]) => <label key={k}>{t(n)}<input value={v[k] ?? ""} placeholder={ph ? t(ph) : ""} onChange={(e) => sett(k, e.target.value)} /></label>)}
        </div>
        <h4>{t("Plassering")}</h4>
        <div className="va-to-kol">
          <label>{t("Sann nord (grader mot klokka fra planens y-akse)")}<input type="number" step="0.5" value={v.nordvinkel ?? 0} onChange={(e) => sett("nordvinkel", e.target.value)} /></label>
          <label>{t("Kote for nullnivå (NN2000, m)")}<input type="number" step="0.01" value={v.kote0 ?? ""} placeholder="—" onChange={(e) => sett("kote0", e.target.value)} /></label>
          <label>{t("Terreng i forhold til nullnivå (m)")}<input type="number" step="0.05" value={v.terreng ?? 0} onChange={(e) => sett("terreng", e.target.value)} /></label>
          <label title={t("TEK17 § 6-2: gesims- og mønehøyde måles fra gjennomsnittlig planert terreng rundt bygningen.")}>{t("Gjennomsnittlig planert terreng (m, relativt)")}<input type="number" step="0.01" value={v.gpt ?? ""} placeholder={t("Som terreng")} onChange={(e) => sett("gpt", e.target.value)} /></label>
          <label>{t("Koter vises")}<select value={v.koteref || "prosjekt"} onChange={(e) => sett("koteref", e.target.value)}>
            <option value="prosjekt">{t("Relativt (±0,000) med c+ i parentes")}</option><option value="hav">{t("Over havet (c+) med relativt i parentes")}</option></select></label>
        </div>
        <h4>{t("Referansenivåer")}</h4>
        <p className="va-tom">{t("Egne nivåer (f.eks. OK grunnmur, OK fundament) vises som stiplede linjer med kote i snitt og fasader.")}</p>
        <div className="va-refniva">
          {(v.referansenivaer || []).map((r: any, i: number) => <div key={i} className="va-refniva-rad">
            <input value={r.navn} placeholder={t("Navn")} onChange={(e) => sett("referansenivaer", v.referansenivaer.map((x: any, j: number) => (j === i ? { ...x, navn: e.target.value } : x)))} />
            <input type="number" step="0.01" value={r.z} onChange={(e) => sett("referansenivaer", v.referansenivaer.map((x: any, j: number) => (j === i ? { ...x, z: e.target.value } : x)))} /><i>m</i>
            <button title={t("Fjern")} onClick={() => sett("referansenivaer", v.referansenivaer.filter((_: any, j: number) => j !== i))}>×</button>
          </div>)}
          <button onClick={() => sett("referansenivaer", [...(v.referansenivaer || []), { navn: t("OK grunnmur"), z: -0.25 }])}>+ {t("Legg til nivå")}</button>
        </div>
        <h4>{t("Standarder")}</h4>
        <div className="va-to-kol">
          <label>{t("Tegningsnummer")}<select value={v.nummerering || "enkel"} onChange={(e) => sett("nummerering", e.target.value)}>
            <option value="enkel">{t("Enkel (A-201, A-401 …)")}</option><option value="norsk">{t("Norsk mønster (Eiendom-Bygg-Etasje-A-Type-Løpenr)")}</option></select></label>
          <label>{t("Prefiks for egne egenskapssett")}<input value={v.prefiks || "NO"} onChange={(e) => sett("prefiks", e.target.value)} /></label>
        </div>
        <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={lagre}>{t("Lagre")}</button></div>
      </div>
    </div>
  );
}

/** Byggesøknad: plan for alle etasjer, snitt og alle fasader, én PDF per tegning med samme navn som tegningen. */
export function Byggesoknad({ motor, lukk }: { motor: Motor; lukk: () => void }) {
  const [liste, settListe] = useState<any[]>([]);
  const [valgt, settValgt] = useState<Set<string>>(new Set());
  const [skala, settSkala] = useState(100);
  const [ark, settArk] = useState("A3");
  const [info, settInfo] = useState<any>({});
  const [melding, settMelding] = useState("");
  const [opptatt, settOpptatt] = useState(false);
  useEffect(() => {
    motor("tegninger").then((r) => { const l = r.tegninger.filter((d: any) => d.type !== "oppriss"); settListe(l); settValgt(new Set(l.map((d: any) => d.id))); });
    motor("prosjektinfo").then(settInfo).catch(() => {});
  }, [motor]);
  const mangler: string[] = [];
  if (!info.tiltak) mangler.push(t("Tiltakets art"));
  if (!info.adresse) mangler.push(t("Adresse"));
  if (!info.tiltakshaver) mangler.push(t("Tiltakshaver"));
  if (!info.ansvarlig && !info.firma) mangler.push(t("Ansvarlig foretak"));
  const lag = async () => {
    const mappe = await window.vidde.velgMappe(); if (!mappe) return;
    settOpptatt(true); settMelding(t("Lager PDF …"));
    try {
      const defs = liste.filter((d) => valgt.has(d.id));
      const [w, h] = ARK[ark];
      const r = await motor("eksporter", { format: "svg", tegninger: defs, stier: defs.map(() => ""), skala, ark, felt: {} });
      const filer = defs.map((d, i) => ({ navn: d.navn.replace(/^Plan – /, "Plan "), ark: [{ svg: r.filer[i], w, h }] }));
      const ut = await (window.vidde as any).lagPdfMappe(mappe, filer);
      settMelding(t("Lagret {0} tegninger i {1}", ut.length, mappe));
    } catch (e) { settMelding(String((e as Error).message)); }
    settOpptatt(false);
  };
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog" style={{ width: 560 }} onClick={(e) => e.stopPropagation()}>
        <h3>{t("Tegninger til byggesøknad")}</h3>
        <p className="va-tom">{t("Kommunene ber om plan for alle etasjer, snitt og alle fasader i 1:100 (1:200 for store bygg), med tittelfelt, målestokk og nordpil. Fil og tegning får samme navn.")}</p>
        {mangler.length > 0 && <p className="va-advarsel">{t("Mangler i prosjektinformasjonen")}: {mangler.join(", ")}</p>}
        <div className="va-to-kol">
          <label>{t("Målestokk")}<select value={skala} onChange={(e) => settSkala(+e.target.value)}><option value={100}>1:100</option><option value={200}>1:200</option></select></label>
          <label>{t("Ark")}<select value={ark} onChange={(e) => settArk(e.target.value)}>{Object.keys(ARK).map((x) => <option key={x}>{x}</option>)}</select></label>
        </div>
        <ul className="va-sjekkliste">
          {liste.map((d) => <li key={d.id}><label className="va-hake"><input type="checkbox" checked={valgt.has(d.id)} onChange={(e) => { const s = new Set(valgt); e.target.checked ? s.add(d.id) : s.delete(d.id); settValgt(s); }} />{d.navn}</label></li>)}
        </ul>
        {!liste.some((d) => d.type === "snitt") && <p className="va-advarsel">{t("Modellen har ikke noe snitt. Tegn et med Snitt-verktøyet i planen.")}</p>}
        <p className="va-tom">{t("Situasjonsplan lages på kommunens kartgrunnlag og er ikke med her.")}</p>
        {melding && <p className="va-tom">{melding}</p>}
        <div className="va-dialog-knapper"><button onClick={lukk}>{t("Lukk")}</button><button className="hoved" disabled={opptatt || !valgt.size} onClick={lag}>{t("Lag PDF-er")}</button></div>
      </div>
    </div>
  );
}

/** Sjekk mot norske krav (SIMBA og kommunale BIM-krav), med snarveier for å rette det vanligste. */
export function NorskeKrav({ motor, kjor, vis }: { motor: Motor; kjor: Motor; vis: (ids: string[]) => void }) {
  const [r, settR] = useState<any>(null);
  const [mmi, settMmi] = useState("200");
  const sjekk = async () => settR(await motor("sjekkNorsk"));
  useEffect(() => { sjekk(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const grupper = r ? Object.entries((r.saker as any[]).reduce((m: Record<string, any[]>, s) => { (m[s.kategori] ||= []).push(s); return m; }, {})) : [];
  return (<>
    <p className="va-tom">{t("Sjekker modellen mot vanlige krav til arkitektmodeller i Norge: etasjer, romnummer, typer, egenskaper, klassifikasjon, MMI, duplikater og georeferanse.")}</p>
    <div className="va-knapperad">
      <button className="hoved" onClick={sjekk}>{t("Sjekk på nytt")}</button>
      <button onClick={async () => { await kjor("norskeEtasjenavn"); sjekk(); }}>{t("Gi etasjene norske navn")}</button>
      <button onClick={async () => { await kjor("nummererRom"); sjekk(); }}>{t("Nummerer rom")}</button>
      <span className="va-mmi"><select value={mmi} onChange={(e) => settMmi(e.target.value)}>{["100", "200", "300", "400", "500", "600"].map((x) => <option key={x}>{x}</option>)}</select>
        <button onClick={async () => { await kjor("settMmi", { verdi: mmi, bareUten: true }); sjekk(); }}>{t("Sett MMI der det mangler")}</button></span>
    </div>
    {r && <p className="va-tom"><b className={r.antall.feil ? "va-rod" : "va-gronn"}>{r.antall.feil} {t("feil")}</b> · {r.antall["råd"]} {t("råd")}</p>}
    {r && !r.saker.length && <p className="va-gronn">✓ {t("Ingen funn.")}</p>}
    {grupper.map(([kat, saker]) => (
      <details key={kat} open>
        <summary>{t(kat)} <small>({(saker as any[]).length})</small></summary>
        <ul className="va-sakliste">
          {(saker as any[]).slice(0, 60).map((s, i) => <li key={i} className={s.alvor === "feil" ? "feil" : ""}>
            <b>{s.alvor === "feil" ? "✕" : "•"}</b> {s.tekst} {s.ids.length > 0 && <button className="va-lenke" onClick={() => vis(s.ids)}>{t("Vis")}</button>}
          </li>)}
        </ul>
      </details>
    ))}
  </>);
}
