import { Mm } from "./mmfelt";
import { sokBok } from "./Bruksanvisning";
// Dialoger: eksport, etasjeinnstillinger, nytt prosjekt, automatisk målsetting, hjørnekasser og kommandosøk.
import { useEffect, useMemo, useRef, useState } from "react";
import { t } from "./i18n";
import { tolkLengde, imperial, visLengde } from "./enheter";

type Motor = (c: string, a?: unknown) => Promise<any>;
type Etasje = { id: string; navn: string; kote: number; hoyde: number };

function Ramme({ tittel, lukk, bredde = 460, children, side }: { tittel: string; lukk: () => void; bredde?: number; children: React.ReactNode; side?: boolean }) {
  return (
    <div className={"va-dialog-bak" + (side ? " va-dialog-side" : "")} onClick={side ? undefined : lukk}>
      <div className="va-dialog" style={{ width: bredde }} onClick={(e) => e.stopPropagation()} onKeyDown={(e) => { if (e.key === "Escape") lukk(); }}>
        <h3>{tittel}</h3>
        {children}
      </div>
    </div>
  );
}

// ---------- eksport ----------
const BILDESTR: [string, number, number][] = [["HD 1920 × 1080", 1920, 1080], ["4K 3840 × 2160", 3840, 2160], ["A3 liggende, 300 dpi", 4961, 3508], ["A4 liggende, 300 dpi", 3508, 2480], ["Kvadrat 2000 × 2000", 2000, 2000]];
export function Eksportdialog({ lukk, motor, navn, bilde3d, eksporter3d, tilTegninger, tilLister, tilRender, melding }: {
  lukk: () => void; motor: Motor; navn: string; bilde3d: (b: number, h: number) => string; eksporter3d: (f: "glb" | "obj" | "stl" | "usdz") => Promise<string>;
  tilTegninger: () => void; tilLister: () => void; tilRender: () => void; melding: (m: string, feil?: boolean) => void;
}) {
  const [str, settStr] = useState(0);
  const [opptatt, settOpptatt] = useState("");
  const v = (window as any).vidde;
  const lagre = async (hva: string, filtre: { name: string; extensions: string[] }[], forslag: string, lag: (sti: string) => Promise<void>) => {
    const sti = await v.velgLagre(filtre, forslag); if (!sti) return;
    settOpptatt(hva);
    try { await lag(sti); melding(t("Lagret") + ": " + sti); lukk(); }
    catch (e) { melding(String((e as Error).message), true); }
    finally { settOpptatt(""); }
  };
  const modell = async (f: "ifc" | "glb" | "obj" | "stl" | "usdz") => {
    const ext = f;
    await lagre(f, [{ name: f.toUpperCase(), extensions: [ext] }], `${navn}.${ext}`, async (sti) => {
      if (f === "ifc") { await motor("eksporterIfc", { sti }); return; }
      const b = await eksporter3d(f); await v.lagreBase64(sti, b);
    });
  };
  const bilde = async () => {
    const [n, b, h] = BILDESTR[str];
    await lagre("bilde", [{ name: "JPEG", extensions: ["jpg"] }], `${navn} – 3D.jpg`, async (sti) => { void n; await v.lagreBase64(sti, bilde3d(b, h)); });
  };
  const Knapp = ({ id, tittel, tekst, gjor }: { id: string; tittel: string; tekst: string; gjor: () => void }) => (
    <button className="va-eksportvalg" disabled={!!opptatt} onClick={gjor}><b>{opptatt === id ? t("Lagrer …") : tittel}</b><span>{tekst}</span></button>
  );
  return (
    <Ramme tittel={t("Eksporter")} lukk={lukk} bredde={560}>
      <h4>{t("Modell")}</h4>
      <div className="va-eksportrutenett">
        <Knapp id="ifc" tittel="IFC 4 (.ifc)" tekst={t("Til rådgivere, byggesøknad og andre BIM-program")} gjor={() => modell("ifc")} />
        <Knapp id="glb" tittel="glTF (.glb)" tekst={t("Til visualisering, spillmotorer og nettvisning")} gjor={() => modell("glb")} />
        <Knapp id="obj" tittel="OBJ (.obj)" tekst={t("Til de fleste 3D-program")} gjor={() => modell("obj")} />
        <Knapp id="stl" tittel="STL (.stl)" tekst={t("Til 3D-printing av modellen")} gjor={() => modell("stl")} />
        <Knapp id="usdz" tittel="USDZ (.usdz)" tekst={t("Til AR på iPhone og iPad")} gjor={() => modell("usdz")} />
      </div>
      <h4>{t("Illustrasjonsbilde")}</h4>
      <div className="va-rad">
        <select value={str} onChange={(e) => settStr(parseInt(e.target.value))}>{BILDESTR.map(([n], i) => <option key={i} value={i}>{t(n)}</option>)}</select>
        <button className="hoved" disabled={!!opptatt} onClick={bilde}>{opptatt === "bilde" ? t("Lagrer …") : t("Lagre bilde fra 3D …")}</button>
      </div>
      <p className="va-tom">{t("Bildet tas fra det siste 3D-kameraet, med skygger og uten hjelpelinjer. Fotorealistisk bilde lages under Render.")}</p>
      <h4>{t("Tegninger og lister")}</h4>
      <div className="va-eksportrutenett">
        <Knapp id="teg" tittel={t("Tegninger (PDF, DXF, SVG)")} tekst={t("Planer, snitt, fasader og ark med tittelfelt")} gjor={() => { lukk(); tilTegninger(); }} />
        <Knapp id="lister" tittel={t("Lister (regneark)")} tekst={t("Dører, vinduer, rom, mengder")} gjor={() => { lukk(); tilLister(); }} />
        <Knapp id="render" tittel={t("Render")} tekst={t("Fotorealistiske bilder")} gjor={() => { lukk(); tilRender(); }} />
      </div>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Lukk")}</button></div>
    </Ramme>
  );
}

// ---------- etasjeinnstillinger ----------
type Rad = { id?: string; navn: string; hoyde: string };
export function Etasjedialog({ etasjer, kjor, lukk, ferdig }: { etasjer: Etasje[]; kjor: Motor; lukk: () => void; ferdig: () => void }) {
  // vises øverst → nederst
  const [rader, settRader] = useState<Rad[]>(() => [...etasjer].reverse().map((e) => ({ id: e.id, navn: e.navn, hoyde: String(Math.round(e.hoyde * 1000)) })));
  const [nederste, settNederste] = useState(String(Math.round((etasjer[0]?.kote ?? 0) * 1000)));
  const [valgt, settValgt] = useState(0);
  const [slettInnhold, settSlettInnhold] = useState(false);
  const koter = useMemo(() => {
    const ut: number[] = []; let k = parseFloat(nederste) || 0;
    for (let i = rader.length - 1; i >= 0; i--) { ut[i] = k; k += parseFloat(rader[i].hoyde) || 0; }
    return ut;
  }, [rader, nederste]);
  const sett = (i: number, r: Partial<Rad>) => settRader(rader.map((x, j) => (j === i ? { ...x, ...r } : x)));
  const settInn = (over: boolean) => {
    const i = over ? valgt : valgt + 1; const n = [...rader];
    n.splice(i, 0, { navn: t("Ny etasje"), hoyde: rader[valgt]?.hoyde || "3000" });
    if (!over && valgt === rader.length - 1) settNederste(String((parseFloat(nederste) || 0) - (parseFloat(rader[valgt]?.hoyde) || 3000)));
    settRader(n); settValgt(i);
  };
  const lagre = async () => {
    const r = await kjor("etasjeoppsett", { rader: [...rader].reverse().map((x) => ({ id: x.id, navn: x.navn, hoyde: (parseFloat(x.hoyde) || 0) / 1000 })), nederste: (parseFloat(nederste) || 0) / 1000, slettInnhold });
    if (r) { lukk(); ferdig(); }
  };
  return (
    <Ramme tittel={t("Etasjeinnstillinger")} lukk={lukk} bredde={600}>
      <table className="va-etasjetabell">
        <thead><tr><th>{t("Nr.")}</th><th>{t("Navn")}</th><th>{t("Kote")}{imperial ? "" : " (mm)"}</th><th>{t("Høyde til neste")}{imperial ? "" : " (mm)"}</th></tr></thead>
        <tbody>
          {rader.map((r, i) => (
            <tr key={i} className={i === valgt ? "valgt" : ""} onClick={() => settValgt(i)}>
              <td>{rader.length - 1 - i}</td>
              <td><input value={r.navn} onChange={(e) => sett(i, { navn: e.target.value })} /></td>
              <td>{i === rader.length - 1 ? <Mm verdi={nederste} sett={(v) => settNederste(String(v))} tittel={t("Koten til nederste etasje. De andre regnes ut fra høydene.")} /> : <span className="va-kote">{imperial ? visLengde(koter[i] / 1000) : Math.round(koter[i])}</span>}</td>
              <td><Mm verdi={r.hoyde} sett={(v) => sett(i, { hoyde: String(v) })} /></td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="va-rad">
        <button onClick={() => settInn(true)}>{t("Sett inn over")}</button>
        <button onClick={() => settInn(false)}>{t("Sett inn under")}</button>
        <button disabled={rader.length < 2} onClick={() => { settRader(rader.filter((_, j) => j !== valgt)); settValgt(Math.max(0, valgt - 1)); }}>{t("Slett")}</button>
      </div>
      <label className="va-avkryss"><input type="checkbox" checked={slettInnhold} onChange={(e) => settSlettInnhold(e.target.checked)} />{t("Slett også innholdet i etasjer som fjernes")}</label>
      <p className="va-tom">{t("Endrer du høyden på en etasje, flyttes etasjene over med alt innhold. Vegger som går til etasjen over, følger med.")}</p>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={lagre}>{t("OK")}</button></div>
    </Ramme>
  );
}

// ---------- nytt prosjekt ----------
export function NyttProsjekt({ lukk, lag }: { lukk: () => void; lag: (a: { navn: string; rader: { navn: string; hoyde: number }[]; nederste: number }) => void }) {
  const [navn, settNavn] = useState(t("Nytt prosjekt"));
  const [antall, settAntall] = useState("2");
  const [kjeller, settKjeller] = useState(false);
  const [loft, settLoft] = useState(false);
  const [h, settH] = useState("3000");
  const [hk, settHk] = useState("2700");
  const n = Math.max(1, Math.min(60, parseInt(antall) || 1));
  const rader = [
    ...(kjeller ? [{ navn: t("Kjeller"), hoyde: (parseFloat(hk) || 2700) / 1000 }] : []),
    ...Array.from({ length: n }, (_, i) => ({ navn: `${i + 1}. ${t("etasje")}`, hoyde: (parseFloat(h) || 3000) / 1000 })),
    ...(loft ? [{ navn: t("Loft"), hoyde: 2.4 }] : []),
  ];
  return (
    <Ramme tittel={t("Nytt prosjekt")} lukk={lukk} bredde={420}>
      <label>{t("Prosjektnavn")}<input autoFocus value={navn} onChange={(e) => settNavn(e.target.value)} /></label>
      <label>{t("Etasjer over terreng")}<input type="number" min="1" max="60" value={antall} onChange={(e) => settAntall(e.target.value)} /></label>
      <label>{t("Etasjehøyde")}<Mm steg={10} verdi={h} sett={(v) => settH(String(v))} /></label>
      <label className="va-avkryss"><input type="checkbox" checked={kjeller} onChange={(e) => settKjeller(e.target.checked)} />{t("Kjeller")}</label>
      {kjeller && <label>{t("Kjellerhøyde")}<Mm steg={10} verdi={hk} sett={(v) => settHk(String(v))} /></label>}
      <label className="va-avkryss"><input type="checkbox" checked={loft} onChange={(e) => settLoft(e.target.checked)} />{t("Loft")}</label>
      <p className="va-tom">{t("1. etasje får kote 0. Du kan endre alt senere under Design → Etasjeinnstillinger.")}</p>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button>
        <button className="hoved" onClick={() => { lukk(); lag({ navn: navn.trim() || t("Nytt prosjekt"), rader, nederste: kjeller ? -rader[0].hoyde : 0 }); }}>{t("Opprett")}</button></div>
    </Ramme>
  );
}

// ---------- automatisk målsetting ----------
const AUTOMAAL_FORSLAG: { navn: string; kjeder: string[]; avstand: number; mellom: number }[] = [
  { navn: "Fullt sett: åpninger, sprang og totalmål", kjeder: ["aapninger", "hjorner", "total"], avstand: 1000, mellom: 600 },
  { navn: "Søknadstegning: sprang og totalmål", kjeder: ["hjorner", "total"], avstand: 1000, mellom: 600 },
  { navn: "Bare totalmål", kjeder: ["total"], avstand: 1000, mellom: 600 },
  { navn: "Åpninger og totalmål", kjeder: ["aapninger", "total"], avstand: 800, mellom: 500 },
  { navn: "Tett arbeidstegning: alle kjeder nær fasaden", kjeder: ["aapninger", "hjorner", "total"], avstand: 600, mellom: 400 },
  { navn: "Luftig: alle kjeder langt ut", kjeder: ["aapninger", "hjorner", "total"], avstand: 1500, mellom: 800 },
];

export function Automaaldialog({ kjor, etasje, lukk, innvendig, angre }: { kjor: Motor; etasje: string; lukk: () => void; innvendig: () => void; angre?: (n: number) => Promise<void> }) {
  const [sider, settSider] = useState<Record<string, boolean>>({ sor: true, nord: true, vest: true, ost: true });
  const [kjeder, settKjeder] = useState<Record<string, boolean>>({ aapninger: true, hjorner: true, total: true });
  const [avstand, settAvstand] = useState("1000");
  const [mellom, settMellom] = useState("600");
  const [forslag, settForslag] = useState(-1);
  const [provd, settProvd] = useState(0);
  const kjorMed = async (kj: Record<string, boolean>, av: string, me: string) =>
    kjor("automaalUtvendig", { etasje, sider: Object.keys(sider).filter((k) => sider[k]), kjeder: Object.keys(kj).filter((k) => kj[k]), avstand: (parseFloat(av) || 1000) / 1000, mellomrom: (parseFloat(me) || 600) / 1000 });
  const lag = async () => { const r = await kjorMed(kjeder, avstand, mellom); if (r) lukk(); };
  const bla = async (steg: number) => {
    const i = ((forslag < 0 ? (steg > 0 ? -1 : 0) : forslag) + steg + AUTOMAAL_FORSLAG.length) % AUTOMAAL_FORSLAG.length; const f = AUTOMAAL_FORSLAG[i];
    const kj = { aapninger: f.kjeder.includes("aapninger"), hjorner: f.kjeder.includes("hjorner"), total: f.kjeder.includes("total") };
    settForslag(i); settKjeder(kj); settAvstand(String(f.avstand)); settMellom(String(f.mellom));
    const r = await kjorMed(kj, String(f.avstand), String(f.mellom)); if (r) settProvd((n) => n + 1);
  };
  const avbryt = async () => { if (provd && angre) await angre(provd); lukk(); };
  const Kryss = ({ obj, sett, k, n }: { obj: Record<string, boolean>; sett: (o: Record<string, boolean>) => void; k: string; n: string }) => (
    <label className="va-avkryss"><input type="checkbox" checked={obj[k]} onChange={(e) => sett({ ...obj, [k]: e.target.checked })} />{t(n)}</label>
  );
  return (
    <Ramme tittel={t("Automatisk målsetting")} lukk={avbryt} bredde={440} side>
      <h4>{t("Forslag")}</h4>
      <div className="va-rad" style={{ alignItems: "center" }}>
        <button onClick={() => bla(-1)} title={t("Forrige forslag – vises rett i planen")}>◀</button>
        <span style={{ flex: 1, textAlign: "center" }}>{forslag < 0 ? t("Bla gjennom forslagene og se dem i planen") : `${forslag + 1}/${AUTOMAAL_FORSLAG.length} · ${t(AUTOMAAL_FORSLAG[forslag].navn)}`}</span>
        <button onClick={() => bla(1)} title={t("Neste forslag – vises rett i planen")}>▶</button>
      </div>
      <h4>{t("Sider")}</h4>
      <div className="va-rad">{[["nord", "Nord"], ["sor", "Sør"], ["vest", "Vest"], ["ost", "Øst"]].map(([k, n]) => <Kryss key={k} obj={sider} sett={settSider} k={k} n={n} />)}</div>
      <h4>{t("Målkjeder (innerst først)")}</h4>
      <Kryss obj={kjeder} sett={settKjeder} k="aapninger" n="Dører og vinduer" />
      <Kryss obj={kjeder} sett={settKjeder} k="hjorner" n="Sprang og hjørner" />
      <Kryss obj={kjeder} sett={settKjeder} k="total" n="Totalmål" />
      <label>{t("Avstand fra fasaden")}<Mm steg={100} verdi={avstand} sett={(v) => settAvstand(String(v))} /></label>
      <label>{t("Avstand mellom kjedene")}<Mm steg={50} verdi={mellom} sett={(v) => settMellom(String(v))} /></label>
      <p className="va-tom">{t("Målene følger veggene når de flyttes. Kjører du på nytt, erstattes de forrige automatiske målene i etasjen.")}</p>
      <div className="va-dialog-knapper">
        <button onClick={() => { lukk(); innvendig(); }}>{t("Innvendig kjede …")}</button>
        <button onClick={avbryt}>{t("Avbryt")}</button>
        {provd > 0 && <button onClick={lukk}>{t("Behold dette")}</button>}
        <button className="hoved" onClick={lag}>{t("Mål opp")}</button></div>
    </Ramme>
  );
}

// ---------- hjørnekasser ----------
export function Hjornekassedialog({ kjor, etasje, valgte, lukk }: { kjor: Motor; etasje: string; valgte: string[]; lukk: () => void }) {
  const [b, settB] = useState("123");
  const [tk, settT] = useState("23");
  const [farge, settFarge] = useState("hvit");
  const [inn, settInn] = useState(false);
  const [bareValgte, settBareValgte] = useState(valgte.length > 0);
  return (
    <Ramme tittel={t("Hjørnekasser")} lukk={lukk} bredde={400}>
      <svg viewBox="0 0 120 70" className="va-hkbilde"><rect x="30" y="20" width="70" height="40" fill="#d9c7a3" /><rect x="22" y="12" width="8" height="38" fill="#fff" stroke="#555" /><rect x="22" y="12" width="40" height="8" fill="#fff" stroke="#555" /><text x="62" y="10" fontSize="7">{b} mm</text></svg>
      <label>{t("Synlig bredde")}<Mm steg={1} verdi={b} sett={(v) => settB(String(v))} /></label>
      <label>{t("Tykkelse")}<Mm steg={1} verdi={tk} sett={(v) => settT(String(v))} /></label>
      <label>{t("Farge")}<select value={farge} onChange={(e) => settFarge(e.target.value)}>
        {[["hvit", "Hvit"], ["svart", "Svart"], ["gra", "Grå"], ["antrasitt", "Antrasitt"], ["rod", "Rød"], ["natur", "Ubehandlet"]].map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></label>
      <label className="va-avkryss"><input type="checkbox" checked={inn} onChange={(e) => settInn(e.target.checked)} />{t("Hjørnelist i innvendige hjørner")}</label>
      {valgte.length > 0 && <label className="va-avkryss"><input type="checkbox" checked={bareValgte} onChange={(e) => settBareValgte(e.target.checked)} />{t("Bare hjørner på valgte vegger")}</label>}
      <p className="va-tom">{t("Bordene overlapper, så synlig bredde blir lik fra begge sider. Kjører du på nytt, erstattes kassene i etasjen.")}</p>
      <div className="va-dialog-knapper">
        <button onClick={async () => { if (await kjor("fjernHjornekasser", { etasje })) lukk(); }}>{t("Fjern alle")}</button>
        <button onClick={lukk}>{t("Avbryt")}</button>
        <button className="hoved" onClick={async () => { const r = await kjor("hjornekasser", { etasje, bredde: (parseFloat(b) || 123) / 1000, tykkelse: (parseFloat(tk) || 23) / 1000, farge, innvendige: inn, ids: bareValgte ? valgte : null }); if (r) lukk(); }}>{t("Sett på")}</button>
      </div>
    </Ramme>
  );
}

// ---------- kommandosøk ----------
// vanlige ord brukere skriver, også fra andre BIM-programmer og engelsk, koblet til våre navn
const SYNONYMER: Record<string, string[]> = {
  flipp: ["snu"], flippe: ["snu"], flip: ["snu"], speilvend: ["snu", "speil"], mirror: ["speil"], vend: ["snu"],
  etg: ["etasje"], storey: ["etasje"], story: ["etasje"], niva: ["etasje", "kote"], level: ["etasje", "kote"],
  export: ["eksporter"], eksport: ["eksporter"], pdf: ["tegninger", "eksporter"], dwg: ["tegninger"], dxf: ["tegninger"], ifc: ["eksporter", "ifc"],
  dim: ["mal", "maal"], dimension: ["mal"], malsetting: ["mal"], maling: ["mal"], hjornekasse: ["hjornekasser"], kledning: ["hjornekasser", "typer"],
  sjikt: ["typer og sjikt"], lag: ["lag"], layer: ["lag"], copy: ["kopier"], move: ["flytt"], rotate: ["roter"], delete: ["slett"], undo: ["angre"],
  tre: ["traer og busker"], traer: ["traer og busker"], busk: ["traer og busker"], gress: ["terrengflate"], asfalt: ["terrengflate"], grus: ["terrengflate"],
  revisjon: ["revisjon"], sky: ["revisjonssky"], tittel: ["tittelfelt", "tegninger"], render: ["render"], bilde: ["bilde", "render", "eksporter"],
};
export type Kommando = { navn: string; sti: string; tast?: string; av?: boolean; gjor: () => void };
export function Kommandosok({ kommandoer, lukk }: { kommandoer: Kommando[]; lukk: () => void }) {
  const [q, settQ] = useState("");
  const [i, settI] = useState(0);
  const inp = useRef<HTMLInputElement>(null);
  useEffect(() => { inp.current?.focus(); }, []);
  const norm = (s: string) => s.toLowerCase().replace(/æ/g, "ae").replace(/ø/g, "o").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[…\.]/g, "");
  const treff = useMemo(() => {
    const ord = norm(q).split(/\s+/).filter(Boolean);
    const sett = new Set<string>();
    const l = kommandoer.map((k) => {
      if (sett.has(k.navn)) return null;
      const tekst = norm(k.navn + " " + k.sti); if (!ord.every((o) => tekst.includes(o) || (SYNONYMER[o] || []).some((x) => tekst.includes(x)))) return null;
      sett.add(k.navn);
      const start = ord.length && norm(k.navn).startsWith(ord[0]) ? 0 : 1;
      return { k, p: (k.av ? 1000 : 0) + start * 100 + norm(k.navn).length };
    }).filter(Boolean) as { k: Kommando; p: number }[];
    const bok: Kommando[] = q.trim().length > 2 ? sokBok(q, 6).map(({ a }) => ({ navn: a.tittel, sti: t("Bruksanvisning") + " › " + a.kapittel,
      gjor: () => window.dispatchEvent(new CustomEvent("va-bruksanvisning", { detail: { id: a.id, sok: q } })) })) : [];
    return [...l.sort((a, b) => a.p - b.p).slice(0, 34).map((x) => x.k), ...bok];
  }, [q, kommandoer]);
  const kjor = (k?: Kommando) => { if (!k || k.av) return; lukk(); setTimeout(() => k.gjor(), 0); };
  return (
    <div className="va-dialog-bak va-kommandobak" onClick={lukk}>
      <div className="va-kommandosok" onClick={(e) => e.stopPropagation()}>
        <input ref={inp} value={q} placeholder={t("Søk etter en funksjon … (f.eks. «snu», «etasje», «eksport»)")} onChange={(e) => { settQ(e.target.value); settI(0); }}
          onKeyDown={(e) => {
            if (e.key === "Escape") lukk();
            else if (e.key === "ArrowDown") { e.preventDefault(); settI(Math.min(treff.length - 1, i + 1)); }
            else if (e.key === "ArrowUp") { e.preventDefault(); settI(Math.max(0, i - 1)); }
            else if (e.key === "Enter") kjor(treff[i]);
          }} />
        <div className="va-kommandoliste">
          {treff.map((k, j) => (
            <button key={k.sti + k.navn} className={(j === i ? "valgt" : "") + (k.av ? " av" : "")} title={k.av ? t("Ikke tilgjengelig nå – velg det funksjonen gjelder først.") : undefined} onMouseEnter={() => settI(j)} onClick={() => kjor(k)}>
              <span>{k.navn}</span><small>{k.sti}</small>{k.tast && <kbd>{k.tast}</kbd>}
            </button>
          ))}
          {!treff.length && <p className="va-tom">{t("Fant ingen funksjon med det navnet.")}</p>}
        </div>
      </div>
    </div>
  );
}

// ---------- bolske operasjoner ----------
export function Bolskdialog({ kjor, valgte, navnAv, lukk }: { kjor: Motor; valgte: () => string[]; navnAv: (id: string) => string; lukk: () => void }) {
  const [mal, settMal] = useState<string[]>([]);
  const [ops, settOps] = useState<string[]>([]);
  const [handling, settHandling] = useState("skjul");
  const liste = (ids: string[]) => ids.length ? ids.slice(0, 6).map(navnAv).join(", ") + (ids.length > 6 ? ` … (+${ids.length - 6})` : "") : t("ingen ennå");
  return (
    <div className="va-dialog-bak va-ikkemodal" onClick={(e) => e.stopPropagation()}>
      <div className="va-dialog va-bolsk" onClick={(e) => e.stopPropagation()}>
        <h3>{t("Bolske operasjoner")}</h3>
        <p className="va-tom">{t("Velg delene i modellen, og trykk knappene under. Dialogen kan stå åpen mens du velger.")}</p>
        <div className="va-bolsk-rad"><b>{t("Mål")}</b><span>{liste(mal)}</span><button onClick={() => settMal(valgte())}>{t("Bruk valgte")}</button></div>
        <div className="va-bolsk-rad"><b>{t("Operator")}</b><span>{liste(ops)}</span><button onClick={() => settOps(valgte())}>{t("Bruk valgte")}</button></div>
        <label>{t("Operatoren etterpå")}<select value={handling} onChange={(e) => settHandling(e.target.value)}>
          <option value="skjul">{t("Skjules (kan vises i Vis-menyen), hullet følger den")}</option>
          <option value="behold">{t("Synlig, hullet følger den")}</option>
          <option value="slett">{t("Slettes (hullet blir stående)")}</option></select></label>
        <div className="va-dialog-knapper">
          <button onClick={async () => { const ids = mal.length ? mal : valgte(); if (await kjor("fjernOperasjoner", { ids: [...ids, ...ops] })) lukk(); }}>{t("Fjern operasjoner")}</button>
          <button onClick={lukk}>{t("Lukk")}</button>
          <button className="hoved" disabled={!mal.length || !ops.length} onClick={async () => { if (await kjor("trekkFra", { mal, operatorer: ops, operator: handling })) lukk(); }}>{t("Trekk fra")}</button>
        </div>
        <h4>{t("Lag ny form av de valgte")}</h4>
        <div className="va-rad">
          <button title={t("Ny morph av det som er felles for delene")} onClick={async () => { const ids = [...new Set([...mal, ...ops])]; if (await kjor("snittFormer", { ids: ids.length >= 2 ? ids : valgte(), behold: handling !== "slett" })) lukk(); }}>{t("Snitt (behold overlappet)")}</button>
          <button title={t("Ny morph av alle delene slått sammen")} onClick={async () => { const ids = [...new Set([...mal, ...ops])]; if (await kjor("slaaSammen", { ids: ids.length >= 2 ? ids : valgte(), behold: handling !== "slett" })) lukk(); }}>{t("Slå sammen")}</button>
        </div>
      </div>
    </div>
  );
}

// ---------- aksesystem ----------
export function Aksedialog({ kjor, etasje, lukk }: { kjor: Motor; etasje: string; lukk: () => void }) {
  const [x, settX] = useState("4800 4800 4800");
  const [y, settY] = useState("5400 5400");
  const [st, settSt] = useState("1"); const [sb, settSb] = useState("A");
  const [vinkel, settVinkel] = useState("0"); const [utstikk, settUtstikk] = useState("1500");
  const [erstatt, settErstatt] = useState(false);
  const les = (s: string) => s.split(/[\s;]+/).filter(Boolean).flatMap((d) => { const m = d.match(/^(\d+)\*(.+)$/); return m ? Array(parseInt(m[1])).fill(m[2]) : [d]; }).map((d) => tolkLengde(d)).filter((v) => Number.isFinite(v) && v > 0);
  const ax = les(x), ay = les(y);
  const W = 260, H = 150; const sx = ax.reduce((a, b) => a + b, 0) || 1, sy = ay.reduce((a, b) => a + b, 0) || 1; const k = Math.min((W - 40) / sx, (H - 40) / sy);
  let cx = 20; const xs = [20, ...ax.map((a) => (cx += a * k))]; let cy = H - 20; const ys = [H - 20, ...ay.map((a) => (cy -= a * k))];
  return (
    <Ramme tittel={t("Aksesystem")} lukk={lukk} bredde={460}>
      <svg viewBox={`0 0 ${W} ${H}`} className="va-aksebilde">
        {xs.map((v, i) => <g key={"x" + i}><line x1={v} y1={8} x2={v} y2={H - 8} stroke="currentColor" strokeDasharray="6 2 1 2" /><text x={v} y={7} fontSize="7" textAnchor="middle">{(parseInt(st) || 1) + i}</text></g>)}
        {ys.map((v, i) => <g key={"y" + i}><line x1={8} y1={v} x2={W - 8} y2={v} stroke="currentColor" strokeDasharray="6 2 1 2" /><text x={4} y={v + 2} fontSize="7">{String.fromCharCode((sb || "A").charCodeAt(0) + i)}</text></g>)}
      </svg>
      <label>{t("Avstander mellom tallaksene (1, 2, 3 …)")}<input value={x} onChange={(e) => settX(e.target.value)} placeholder="4800 4800 6000 / 3*4800" /></label>
      <label>{t("Avstander mellom bokstavaksene (A, B, C …)")}<input value={y} onChange={(e) => settY(e.target.value)} placeholder="5400 5400" /></label>
      <div className="va-rad">
        <label>{t("Første tall")}<input value={st} onChange={(e) => settSt(e.target.value)} /></label>
        <label>{t("Første bokstav")}<input value={sb} maxLength={2} onChange={(e) => settSb(e.target.value.toUpperCase())} /></label>
        <label>{t("Vinkel")} (°)<input type="number" value={vinkel} onChange={(e) => settVinkel(e.target.value)} /></label>
        <label>{t("Utstikk")}<input value={utstikk} onChange={(e) => settUtstikk(e.target.value)} /></label>
      </div>
      <label className="va-avkryss"><input type="checkbox" checked={erstatt} onChange={(e) => settErstatt(e.target.checked)} />{t("Erstatt aksene som finnes")}</label>
      <p className="va-tom">{t("Skriv avstandene med mellomrom. 3*4800 gir tre like felt. Origo er prosjektets nullpunkt; flytt aksene etterpå om du vil.")}</p>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button>
        <button className="hoved" disabled={!ax.length && !ay.length} onClick={async () => { if (await kjor("aksesystem", { x: ax, y: ay, startTall: st, startBokstav: sb, vinkel: parseFloat(vinkel) || 0, utstikk: tolkLengde(utstikk) || 1.5, erstatt, etasje })) lukk(); }}>{t("Lag akser")}</button></div>
    </Ramme>
  );
}

// ---------- Komplekse profiler ----------
type ProfDel = { materiale: string; pkt: number[][] };
type Prof = { navn: string; bruk: string[]; strekk?: number; deler: ProfDel[] };
const PROFMAT: Record<string, string> = { Betong: "#b8b8b8", Puss: "#e6e0d6", Tre: "#d9b37a", "Stål": "#8c949e", Isolasjon: "#f2e699", Tegl: "#b25c47", Stein: "#999994", Gips: "#ededE8", Aluminium: "#c7ccd4" };

export function Profilbehandler({ motor, kjor, lukk, ferdig }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; lukk: () => void; ferdig?: () => void }) {
  const [liste, settListe] = useState<Prof[]>([]);
  const [valgt, settValgt] = useState<number>(0);
  const [utkast, settUtkast] = useState<Prof | null>(null);
  const [gammelt, settGammelt] = useState<string | null>(null);
  const [del, settDel] = useState(0);
  const [feil, settFeil] = useState("");
  const hent = async (navn?: string) => {
    const r = await motor("kompleksProfiler", {}); const l = (r?.ok ? r.result : r) as Prof[]; if (!Array.isArray(l)) return;
    settListe(l); const i = Math.max(0, navn ? l.findIndex((x) => x.navn === navn) : 0); settValgt(i);
    settUtkast(l[i] ? JSON.parse(JSON.stringify(l[i])) : null); settGammelt(l[i]?.navn ?? null); settDel(0);
  };
  useEffect(() => { hent(); }, []);
  const velg = (i: number) => { settValgt(i); settUtkast(JSON.parse(JSON.stringify(liste[i]))); settGammelt(liste[i].navn); settDel(0); settFeil(""); };
  const endre = (f: (p: Prof) => void) => { if (!utkast) return; const n = JSON.parse(JSON.stringify(utkast)) as Prof; f(n); settUtkast(n); };
  const lagre = async () => {
    if (!utkast) return; settFeil("");
    try { await kjor("lagreKompleksProfil", { profil: utkast, gammelt }); await hent(utkast.navn); ferdig?.(); } catch (e) { settFeil(String((e as Error).message)); }
  };
  const ny = () => { const p: Prof = { navn: t("Ny profil"), bruk: ["vegg"], strekk: 1.5, deler: [{ materiale: "Betong", pkt: [[0, 0], [0.2, 0], [0.2, 3], [0, 3]] }] }; settUtkast(p); settGammelt(null); settDel(0); };
  const dupliser = () => { if (!utkast) return; settUtkast({ ...JSON.parse(JSON.stringify(utkast)), navn: utkast.navn + " " + t("(kopi)") }); settGammelt(null); };
  const slett = async () => { if (!gammelt) return; try { await kjor("slettKompleksProfil", { navn: gammelt }); await hent(); } catch (e) { settFeil(String((e as Error).message)); } };
  // tegneflaten: profilen skalert inn i en rute med rutenett per 100 mm
  const W = 340, H = 340;
  const alle = (utkast?.deler || []).flatMap((d) => d.pkt);
  const xs = alle.map((p) => p[0]), ys = alle.map((p) => p[1]);
  const x0 = Math.min(0, ...xs) - 0.1, x1 = Math.max(0.1, ...xs) + 0.1, y0 = Math.min(0, ...ys) - 0.1, y1 = Math.max(0.1, ...ys) + 0.1;
  const k = Math.min(W / (x1 - x0), H / (y1 - y0));
  const sx = (x: number) => (x - x0) * k + (W - (x1 - x0) * k) / 2, sy = (y: number) => H - ((y - y0) * k + (H - (y1 - y0) * k) / 2);
  const klikk = (e: React.MouseEvent<SVGSVGElement>) => {
    const r = (e.currentTarget as SVGSVGElement).getBoundingClientRect();
    const px = ((e.clientX - r.left) / r.width) * W, py = ((e.clientY - r.top) / r.height) * H;
    const x = Math.round(((px - (W - (x1 - x0) * k) / 2) / k + x0) * 200) / 200, y = Math.round(((H - py - (H - (y1 - y0) * k) / 2) / k + y0) * 200) / 200;
    endre((p) => { p.deler[del].pkt.push([x, y]); });
  };
  const rutenett: React.ReactNode[] = [];
  for (let g = Math.ceil(x0 * 10); g <= x1 * 10; g++) rutenett.push(<line key={"x" + g} x1={sx(g / 10)} x2={sx(g / 10)} y1={0} y2={H} stroke={g === 0 ? "#6b7280" : "#2a2f3a"} strokeWidth={g === 0 ? 1 : 0.5} />);
  for (let g = Math.ceil(y0 * 10); g <= y1 * 10; g++) rutenett.push(<line key={"y" + g} y1={sy(g / 10)} y2={sy(g / 10)} x1={0} x2={W} stroke={g === 0 ? "#6b7280" : "#2a2f3a"} strokeWidth={g === 0 ? 1 : 0.5} />);
  const d = utkast?.deler[del];
  return (
    <Ramme tittel={t("Komplekse profiler")} lukk={lukk} bredde={900}>
      <div className="va-profilbeh">
        <div className="va-profilliste">
          {liste.map((p, i) => <button key={p.navn} className={i === valgt && gammelt === p.navn ? "valgt" : ""} onClick={() => velg(i)}>{p.navn}<small>{p.bruk.map((b) => t({ vegg: "Vegg", bjelke: "Bjelke", soyle: "Søyle" }[b] || b)).join(", ")}</small></button>)}
          <div className="va-rad"><button onClick={ny}>{t("Ny")}</button><button onClick={dupliser} disabled={!utkast}>{t("Dupliser")}</button><button onClick={slett} disabled={!gammelt}>{t("Slett")}</button></div>
        </div>
        {utkast && <>
          <div>
            <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} className="va-profilflate" onClick={klikk}>
              {rutenett}
              {utkast.deler.map((dl, i) => dl.pkt.length >= 2 && <polygon key={i} points={dl.pkt.map((p) => `${sx(p[0])},${sy(p[1])}`).join(" ")} fill={PROFMAT[dl.materiale] || "#aaa"} fillOpacity={i === del ? 0.95 : 0.6} stroke={i === del ? "#8b7cf6" : "#111"} strokeWidth={i === del ? 2 : 1} onClick={(e) => { e.stopPropagation(); settDel(i); }} />)}
              {d?.pkt.map((p, j) => <circle key={j} cx={sx(p[0])} cy={sy(p[1])} r={3.5} fill="#8b7cf6" />)}
              {utkast.strekk != null && utkast.bruk.includes("vegg") && <line x1={0} x2={W} y1={sy(utkast.strekk)} y2={sy(utkast.strekk)} stroke="#f59e0b" strokeDasharray="6 4" />}
            </svg>
            <p className="va-tom">{t("Klikk i ruten for å legge til punkter i valgt del (rutenett 100 mm, fester til 5 mm). Klikk en del for å velge den.")}</p>
          </div>
          <div className="va-profilfelt">
            <label>{t("Navn")}<input value={utkast.navn} onChange={(e) => endre((p) => { p.navn = e.target.value; })} /></label>
            <div className="va-rad">{(["vegg", "bjelke", "soyle"] as const).map((b) => <label key={b} className="va-avkryss"><input type="checkbox" checked={utkast.bruk.includes(b)} onChange={(e) => endre((p) => { p.bruk = e.target.checked ? [...p.bruk, b] : p.bruk.filter((x) => x !== b); })} />{t({ vegg: "Vegg", bjelke: "Bjelke", soyle: "Søyle" }[b])}</label>)}</div>
            {utkast.bruk.includes("vegg") && <label title={t("Delen over denne høyden flyttes opp når veggen er høyere enn profilen")}>{t("Strekkhøyde")}<Mm verdi={utkast.strekk != null ? Math.round(utkast.strekk * 1000) : ""} sett={(v) => endre((p) => { p.strekk = v === "" ? undefined : Number(v) / 1000; })} /></label>}
            <h4>{t("Deler")}</h4>
            <div className="va-rad">{utkast.deler.map((dl, i) => <button key={i} className={i === del ? "valgt" : ""} onClick={() => settDel(i)}>{i + 1}. {t(dl.materiale)}</button>)}
              <button onClick={() => endre((p) => { p.deler.push({ materiale: "Betong", pkt: [] }); settDel(p.deler.length - 1); })}>+ {t("Del")}</button></div>
            {d && <>
              <label>{t("Materiale")}<select value={d.materiale} onChange={(e) => endre((p) => { p.deler[del].materiale = e.target.value; })}>{Object.keys(PROFMAT).map((m) => <option key={m} value={m}>{t(m)}</option>)}</select></label>
              <table className="va-punkttabell"><thead><tr><th>#</th><th>x</th><th>y</th><th></th></tr></thead><tbody>
                {d.pkt.map((p, j) => <tr key={j}><td>{j + 1}</td>
                  <td><Mm verdi={Math.round(p[0] * 1000)} sett={(v) => endre((q) => { q.deler[del].pkt[j][0] = Number(v) / 1000; })} /></td>
                  <td><Mm verdi={Math.round(p[1] * 1000)} sett={(v) => endre((q) => { q.deler[del].pkt[j][1] = Number(v) / 1000; })} /></td>
                  <td><button title={t("Slett punktet")} onClick={() => endre((q) => { q.deler[del].pkt.splice(j, 1); })}>×</button></td></tr>)}
              </tbody></table>
              <div className="va-rad"><button disabled={utkast.deler.length < 2} onClick={() => endre((p) => { p.deler.splice(del, 1); settDel(0); })}>{t("Slett delen")}</button>
                <button onClick={() => endre((p) => { p.deler[del].pkt = []; })}>{t("Tøm punktene")}</button></div>
            </>}
            {feil && <p className="va-feil-tekst">{feil}</p>}
          </div>
        </>}
      </div>
      <p className="va-tom">{t("Vegg: x på tvers (0 = referanselinjen), y = høyde. Bjelke: toppen av profilen er overkanten. Søyle: x og y i planet. Endrer du en profil, oppdateres alle delene som bruker den.")}</p>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Lukk")}</button><button className="hoved" onClick={lagre} disabled={!utkast}>{t("Lagre profil")}</button></div>
    </Ramme>
  );
}

// ---------- Skyggediagram sett ovenfra (tegning som kan legges på ark) ----------
export function Skyggedialog({ motor, kjor, lukk }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; lukk: () => void }) {
  const [dato, settDato] = useState(`${new Date().getFullYear()}-03-20`);
  const [tider, settTider] = useState<number[]>([9, 12, 15, 18]);
  useEffect(() => { motor("skyggeinnstillinger", {}).then((r: any) => { const v = r?.ok ? r.result : r; if (v?.dato) { settDato(v.dato); settTider(v.tider); } }).catch(() => {}); }, []);
  const aar = dato.slice(0, 4);
  const snarvei = (md: string) => settDato(`${aar}-${md}`);
  const lagre = async () => { const r = await kjor("settSkyggeinnstillinger", { dato, tider, aktiv: true }); if (r) lukk(); };
  return (
    <Ramme tittel={t("Skyggediagram på ark")} lukk={lukk} bredde={520}>
      <p className="va-tom">{t("Skyggene bygget kaster på bakken, sett ovenfra, for valgte klokkeslett. Tegningen kommer under Tegninger og kan legges på ark sammen med situasjonsplanen. Posisjon og sann nord hentes fra prosjektinformasjonen.")}</p>
      <label>{t("Dato")}<input type="date" value={dato} onChange={(e) => settDato(e.target.value)} /></label>
      <div className="va-rad"><button onClick={() => snarvei("03-20")}>{t("Vårjevndøgn")}</button><button onClick={() => snarvei("06-21")}>{t("Sankthans")}</button><button onClick={() => snarvei("09-22")}>{t("Høstjevndøgn")}</button><button onClick={() => snarvei("12-21")}>{t("Vintersolverv")}</button></div>
      <div className="va-rad" style={{ flexWrap: "wrap" }}>{[6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21].map((h) => <label key={h} className="va-avkryss"><input type="checkbox" checked={tider.includes(h)} onChange={(e) => settTider(e.target.checked ? [...tider, h].sort((a, b) => a - b) : tider.filter((x) => x !== h))} />{String(h).padStart(2, "0")}:00</label>)}</div>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" disabled={!tider.length} onClick={lagre}>{t("Lag skyggediagram")}</button></div>
    </Ramme>
  );
}

// ---------- Egenskapsbehandler ----------
type EgDef = { navn: string; gruppe: string; type: string; valg: string[]; standard?: any; gjelder: string[]; beskrivelse?: string; formel?: string };
const EG_KLASSER: [string, string][] = [["IfcWall", "Vegg"], ["IfcSlab", "Dekke"], ["IfcRoof", "Tak"], ["IfcDoor", "Dør"], ["IfcWindow", "Vindu"], ["IfcColumn", "Søyle"], ["IfcBeam", "Bjelke"],
  ["IfcStair", "Trapp"], ["IfcRailing", "Rekkverk"], ["IfcSpace", "Rom"], ["IfcCovering", "Kledning"], ["IfcCurtainWall", "Glassfasade"], ["IfcFurnishingElement", "Objekt"], ["IfcBuildingElementProxy", "Annen del"]];
export function Egenskapsbehandler({ motor, kjor, lukk }: { motor: (c: string, a?: unknown) => Promise<any>; kjor: (c: string, a?: unknown) => Promise<any>; lukk: () => void }) {
  const [liste, settListe] = useState<EgDef[]>([]);
  const [valgt, settValgt] = useState(0);
  const [feil, settFeil] = useState("");
  useEffect(() => { motor("egenskapsdefinisjoner", {}).then((r: any) => { const v = r?.ok ? r.result : r; settListe(v?.definisjoner || []); }).catch(() => {}); }, []);
  const d = liste[valgt];
  const endre = (f: (x: EgDef) => void) => { const ny = JSON.parse(JSON.stringify(liste)) as EgDef[]; f(ny[valgt]); settListe(ny); };
  const lagre = async () => { settFeil(""); try { const r = await kjor("settEgenskapsdefinisjoner", { liste }); if (r) lukk(); } catch (e) { settFeil(String((e as Error).message)); } };
  return (
    <Ramme tittel={t("Egenskapsbehandler")} lukk={lukk} bredde={760}>
      <p className="va-tom">{t("Egne egenskaper for prosjektet, f.eks. brannklasse, leverandør eller kostnad. De vises i egenskapene til delene de gjelder, og følger med i IFC som et egenskapssett med gruppens navn.")}</p>
      <div className="va-egbeh">
        <div className="va-profilliste">
          {liste.map((x, i) => <button key={i} className={i === valgt ? "valgt" : ""} onClick={() => settValgt(i)}>{x.navn || t("(uten navn)")}<small>{x.gruppe} · {t({ formel: "Formel", tekst: "Tekst", tall: "Tall", janei: "Ja/nei", liste: "Liste" }[x.type] || x.type)}</small></button>)}
          <div className="va-rad"><button onClick={() => { settListe([...liste, { navn: t("Ny egenskap"), gruppe: liste[valgt]?.gruppe || "Prosjektdata", type: "tekst", valg: [], gjelder: [] }]); settValgt(liste.length); }}>{t("Ny")}</button>
            <button disabled={!d} onClick={() => { settListe(liste.filter((_, i) => i !== valgt)); settValgt(Math.max(0, valgt - 1)); }}>{t("Slett")}</button></div>
        </div>
        {d && <div className="va-profilfelt">
          <label>{t("Navn")}<input value={d.navn} onChange={(e) => endre((x) => { x.navn = e.target.value; })} /></label>
          <label>{t("Gruppe")}<input value={d.gruppe} onChange={(e) => endre((x) => { x.gruppe = e.target.value; })} /></label>
          <label>{t("Type")}<select value={d.type} onChange={(e) => endre((x) => { x.type = e.target.value; })}><option value="tekst">{t("Tekst")}</option><option value="tall">{t("Tall")}</option><option value="janei">{t("Ja/nei")}</option><option value="liste">{t("Liste")}</option><option value="formel">{t("Formel")}</option></select></label>
          {d.type === "formel" && <label title={t("Bruk mengdene i krøllparentes: {lengde}, {hoyde}, {tykkelse}, {arealNetto}, {arealBrutto}, {volum}, {antall} – og egne tallegenskaper etter navn, f.eks. {Pris per m2}. Tillatt: + − * / ^, parenteser, round, min, max, abs.")}>{t("Formel")}<input value={d.formel || ""} placeholder="{arealNetto} * 1,1" onChange={(e) => endre((x) => { x.formel = e.target.value; })} /></label>}
          {d.type === "liste" && <label title={t("Ett valg per linje")}>{t("Valg")}<textarea rows={4} value={d.valg.join("\n")} onChange={(e) => endre((x) => { x.valg = e.target.value.split("\n"); })} /></label>}
          <label>{t("Beskrivelse")}<input value={d.beskrivelse || ""} onChange={(e) => endre((x) => { x.beskrivelse = e.target.value; })} /></label>
          <h4>{t("Gjelder for (ingen valgt = alle deler)")}</h4>
          <div className="va-rad" style={{ flexWrap: "wrap" }}>{EG_KLASSER.map(([k, n]) => <label key={k} className="va-avkryss"><input type="checkbox" checked={d.gjelder.includes(k)} onChange={(e) => endre((x) => { x.gjelder = e.target.checked ? [...x.gjelder, k] : x.gjelder.filter((y) => y !== k); })} />{t(n)}</label>)}</div>
          {feil && <p className="va-feil-tekst">{feil}</p>}
        </div>}
      </div>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={lagre}>{t("Lagre")}</button></div>
    </Ramme>
  );
}
