// Dialoger: eksport, etasjeinnstillinger, nytt prosjekt, automatisk målsetting, hjørnekasser og kommandosøk.
import { useEffect, useMemo, useRef, useState } from "react";
import { t } from "./i18n";
import { tolkLengde } from "./enheter";

type Motor = (c: string, a?: unknown) => Promise<any>;
type Etasje = { id: string; navn: string; kote: number; hoyde: number };

function Ramme({ tittel, lukk, bredde = 460, children }: { tittel: string; lukk: () => void; bredde?: number; children: React.ReactNode }) {
  return (
    <div className="va-dialog-bak" onClick={lukk}>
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
        <Knapp id="glb" tittel="glTF (.glb)" tekst={t("Til Blender, Twinmotion, Unreal og nettvisning")} gjor={() => modell("glb")} />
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
        <Knapp id="lister" tittel={t("Lister (Excel)")} tekst={t("Dører, vinduer, rom, mengder")} gjor={() => { lukk(); tilLister(); }} />
        <Knapp id="render" tittel={t("Render")} tekst={t("Fotorealistiske bilder")} gjor={() => { lukk(); tilRender(); }} />
      </div>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Lukk")}</button></div>
    </Ramme>
  );
}

// ---------- etasjeinnstillinger ----------
type Rad = { id?: string; navn: string; hoyde: string };
export function Etasjedialog({ etasjer, kjor, lukk, ferdig }: { etasjer: Etasje[]; kjor: Motor; lukk: () => void; ferdig: () => void }) {
  // vises øverst → nederst, som i ArchiCAD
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
        <thead><tr><th>{t("Nr.")}</th><th>{t("Navn")}</th><th>{t("Kote")} (mm)</th><th>{t("Høyde til neste")} (mm)</th></tr></thead>
        <tbody>
          {rader.map((r, i) => (
            <tr key={i} className={i === valgt ? "valgt" : ""} onClick={() => settValgt(i)}>
              <td>{rader.length - 1 - i}</td>
              <td><input value={r.navn} onChange={(e) => sett(i, { navn: e.target.value })} /></td>
              <td>{i === rader.length - 1 ? <input type="number" step="10" value={nederste} onChange={(e) => settNederste(e.target.value)} title={t("Koten til nederste etasje. De andre regnes ut fra høydene.")} /> : <span className="va-kote">{Math.round(koter[i])}</span>}</td>
              <td><input type="number" step="10" value={r.hoyde} onChange={(e) => sett(i, { hoyde: e.target.value })} /></td>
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
      <label>{t("Etasjehøyde")} (mm)<input type="number" step="10" value={h} onChange={(e) => settH(e.target.value)} /></label>
      <label className="va-avkryss"><input type="checkbox" checked={kjeller} onChange={(e) => settKjeller(e.target.checked)} />{t("Kjeller")}</label>
      {kjeller && <label>{t("Kjellerhøyde")} (mm)<input type="number" step="10" value={hk} onChange={(e) => settHk(e.target.value)} /></label>}
      <label className="va-avkryss"><input type="checkbox" checked={loft} onChange={(e) => settLoft(e.target.checked)} />{t("Loft")}</label>
      <p className="va-tom">{t("1. etasje får kote 0. Du kan endre alt senere under Design → Etasjeinnstillinger.")}</p>
      <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button>
        <button className="hoved" onClick={() => { lukk(); lag({ navn: navn.trim() || t("Nytt prosjekt"), rader, nederste: kjeller ? -rader[0].hoyde : 0 }); }}>{t("Opprett")}</button></div>
    </Ramme>
  );
}

// ---------- automatisk målsetting ----------
export function Automaaldialog({ kjor, etasje, lukk, innvendig }: { kjor: Motor; etasje: string; lukk: () => void; innvendig: () => void }) {
  const [sider, settSider] = useState<Record<string, boolean>>({ sor: true, nord: true, vest: true, ost: true });
  const [kjeder, settKjeder] = useState<Record<string, boolean>>({ aapninger: true, hjorner: true, total: true });
  const [avstand, settAvstand] = useState("1000");
  const [mellom, settMellom] = useState("600");
  const lag = async () => {
    const r = await kjor("automaalUtvendig", { etasje, sider: Object.keys(sider).filter((k) => sider[k]), kjeder: Object.keys(kjeder).filter((k) => kjeder[k]), avstand: (parseFloat(avstand) || 1000) / 1000, mellomrom: (parseFloat(mellom) || 600) / 1000 });
    if (r) lukk();
  };
  const Kryss = ({ obj, sett, k, n }: { obj: Record<string, boolean>; sett: (o: Record<string, boolean>) => void; k: string; n: string }) => (
    <label className="va-avkryss"><input type="checkbox" checked={obj[k]} onChange={(e) => sett({ ...obj, [k]: e.target.checked })} />{t(n)}</label>
  );
  return (
    <Ramme tittel={t("Automatisk målsetting")} lukk={lukk} bredde={440}>
      <h4>{t("Sider")}</h4>
      <div className="va-rad">{[["nord", "Nord"], ["sor", "Sør"], ["vest", "Vest"], ["ost", "Øst"]].map(([k, n]) => <Kryss key={k} obj={sider} sett={settSider} k={k} n={n} />)}</div>
      <h4>{t("Målkjeder (innerst først)")}</h4>
      <Kryss obj={kjeder} sett={settKjeder} k="aapninger" n="Dører og vinduer" />
      <Kryss obj={kjeder} sett={settKjeder} k="hjorner" n="Sprang og hjørner" />
      <Kryss obj={kjeder} sett={settKjeder} k="total" n="Totalmål" />
      <label>{t("Avstand fra fasaden")} (mm)<input type="number" step="100" value={avstand} onChange={(e) => settAvstand(e.target.value)} /></label>
      <label>{t("Avstand mellom kjedene")} (mm)<input type="number" step="50" value={mellom} onChange={(e) => settMellom(e.target.value)} /></label>
      <p className="va-tom">{t("Målene følger veggene når de flyttes. Kjører du på nytt, erstattes de forrige automatiske målene i etasjen.")}</p>
      <div className="va-dialog-knapper">
        <button onClick={() => { lukk(); innvendig(); }}>{t("Innvendig kjede …")}</button>
        <button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" onClick={lag}>{t("Mål opp")}</button></div>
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
      <label>{t("Synlig bredde")} (mm)<input type="number" step="1" value={b} onChange={(e) => settB(e.target.value)} /></label>
      <label>{t("Tykkelse")} (mm)<input type="number" step="1" value={tk} onChange={(e) => settT(e.target.value)} /></label>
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
// vanlige ord brukere skriver, også fra ArchiCAD og engelsk, koblet til våre navn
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
    return l.sort((a, b) => a.p - b.p).slice(0, 40).map((x) => x.k);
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
