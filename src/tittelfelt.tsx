// ViddeArch – tittelfeltbygger: lag egne tittelfelt med kolonner, rader, celler som spenner over flere kolonner/rader,
// valgfritt felt i hver celle, skriftstørrelse, fet skrift og logo. Forhåndsvisning med prosjektets egne verdier.
import { useEffect, useState } from "react";
import { t } from "./i18n";

type Motor = (c: string, a?: unknown) => Promise<any>;
type Celle = { felt: string; spenn?: number; radspenn?: number; storrelse?: number; fet?: boolean; etikett?: string; tekst?: string; visEtikett?: boolean };
type Rad = { hoyde: number; celler: Celle[] };
type Mal = { navn: string; bredde?: number; kolonner: number[]; rader: Rad[] };

export function Tittelfeltbygger({ motor, kjor, lukk, velgLogo, harLogo }: { motor: Motor; kjor: Motor; lukk: () => void; velgLogo?: () => Promise<void>; harLogo?: boolean }) {
  const [data, settData] = useState<any>(null);
  const [egne, settEgne] = useState<Mal[]>([]);
  const [bibl, settBibl] = useState<Mal[]>([]);
  const [melding, settMelding] = useState("");
  useEffect(() => { void window.vidde.profil().then((p: any) => settBibl(p.tittelfeltmaler || [])).catch(() => {}); }, []);
  const [aktiv, settAktiv] = useState("");
  const [mal, settMal] = useState<Mal | null>(null);
  const [valgt, settValgt] = useState<[number, number] | null>(null);
  const [svg, settSvg] = useState("");
  const [feil, settFeil] = useState("");
  useEffect(() => { motor("tittelfeltmaler").then((d) => { settData(d); settEgne(d.egne); settAktiv(d.aktiv); const m = [...d.egne, ...d.innebygde].find((x: Mal) => x.navn === d.aktiv) || d.innebygde[0]; settMal(JSON.parse(JSON.stringify(m))); }); }, [motor]);
  useEffect(() => {
    if (!mal) return;
    const id = setTimeout(() => motor("tittelfeltForhandsvis", { mal }).then((r) => { settSvg(r.svg); settFeil(""); }).catch((e) => settFeil(String(e.message))), 200);
    return () => clearTimeout(id);
  }, [mal, motor]);
  if (!data || !mal) return null;
  const innebygd = data.innebygde.some((x: Mal) => x.navn === mal.navn);
  const endre = (f: (m: Mal) => void) => { const m = JSON.parse(JSON.stringify(mal)); f(m); settMal(m); };
  const celle = valgt ? mal.rader[valgt[0]]?.celler[valgt[1]] : null;
  const settCelle = (x: Partial<Celle>) => valgt && endre((m) => { Object.assign(m.rader[valgt[0]].celler[valgt[1]], x); });
  const lagre = async (bruk: boolean) => {
    let navn = mal.navn;
    if (innebygd) navn = `${mal.navn} (${t("egen")})`;
    const ny = { ...mal, navn };
    const liste = [...egne.filter((x) => x.navn !== navn), ny];
    const r = await kjor("settTittelfeltmaler", { egne: liste, aktiv: bruk ? navn : aktiv });
    if (r) { settEgne(liste); settMal(ny); if (bruk) settAktiv(navn); }
  };
  const FELT: Record<string, string> = data.felt;
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog va-tfb" onClick={(e) => e.stopPropagation()}>
        <h3>{t("Tittelfeltbygger")}</h3>
        <div className="va-tfb-topp">
          <label>{t("Mal")}<select value={mal.navn} onChange={(e) => { const m = [...egne, ...bibl, ...data.innebygde].find((x: Mal) => x.navn === e.target.value); if (m) { settMal(JSON.parse(JSON.stringify(m))); settValgt(null); } }}>
            <optgroup label={t("Innebygde")}>{data.innebygde.map((x: Mal) => <option key={x.navn} value={x.navn}>{t(x.navn)}</option>)}</optgroup>
            {egne.length > 0 && <optgroup label={t("Egne")}>{egne.map((x) => <option key={x.navn} value={x.navn}>{x.navn}</option>)}</optgroup>}
            {bibl.filter((x) => !egne.some((y) => y.navn === x.navn)).length > 0 && <optgroup label={t("Mitt bibliotek")}>{bibl.filter((x) => !egne.some((y) => y.navn === x.navn)).map((x) => <option key={x.navn} value={x.navn}>{x.navn}</option>)}</optgroup>}</select></label>
          <label>{t("Navn")}<input value={mal.navn} onChange={(e) => endre((m) => { m.navn = e.target.value; })} /></label>
          <span className="va-tom">{t("I bruk")}: <b>{t(aktiv)}</b></span>
        </div>
        <div className="va-tfb-forhand" onClick={(e) => {
          // klikk i forhåndsvisningen velger cellen under markøren
          const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
          const B = mal.kolonner.reduce((a, b) => a + Number(b), 0), H = mal.rader.reduce((a, b) => a + Number(b.hoyde), 0);
          const x = ((e.clientX - r.left) / r.width) * (B + 4) - 2, y = ((e.clientY - r.top) / r.height) * (H + 4) - 2;
          let ry = 0, ri = mal.rader.findIndex((rr) => (ry += Number(rr.hoyde)) > y); if (ri < 0) return;
          let kx = 0; const ki = mal.kolonner.findIndex((k) => (kx += Number(k)) > x); if (ki < 0) return;
          // finn cellen i raden som dekker kolonnen
          let c = 0; const ci = mal.rader[ri].celler.findIndex((cc) => { const s = cc.spenn || 1; const treff = ki >= c && ki < c + s; c += s; return treff; });
          if (ci >= 0) settValgt([ri, ci]);
        }} dangerouslySetInnerHTML={{ __html: svg }} />
        {feil && <p className="va-advarsel">{feil}</p>}
        <div className="va-tfb-hoved">
          <div>
            <h4>{t("Kolonner (mm)")}</h4>
            <div className="va-tfb-rad">{mal.kolonner.map((k, i) => <input key={i} type="number" min={5} value={k} onChange={(e) => endre((m) => { m.kolonner[i] = Number(e.target.value) || 5; })} />)}
              <button onClick={() => endre((m) => { m.kolonner.push(40); })}>+</button>
              {mal.kolonner.length > 1 && <button onClick={() => endre((m) => { m.kolonner.pop(); })}>−</button>}</div>
            <p className="va-tom">{t("Bredde")}: {mal.kolonner.reduce((a, b) => a + Number(b), 0)} mm</p>
            <h4>{t("Rader")}</h4>
            {mal.rader.map((r, ri) => <div key={ri} className="va-tfb-rad">
              <span>{ri + 1}</span><input type="number" min={4} step={0.5} value={r.hoyde} onChange={(e) => endre((m) => { m.rader[ri].hoyde = Number(e.target.value) || 4; })} /><i>mm</i>
              <button title={t("Legg til celle")} onClick={() => endre((m) => { m.rader[ri].celler.push({ felt: "tekst", tekst: "" }); })}>+ {t("celle")}</button>
              <button title={t("Fjern rad")} onClick={() => endre((m) => { m.rader.splice(ri, 1); })}>×</button>
            </div>)}
            <button onClick={() => endre((m) => { m.rader.push({ hoyde: 10, celler: [{ felt: "tekst", tekst: "" }] }); })}>+ {t("Legg til rad")}</button>
          </div>
          <div>
            <h4>{t("Valgt celle")}</h4>
            {!celle ? <p className="va-tom">{t("Klikk på en celle i forhåndsvisningen.")}</p> : <div className="va-to-kol">
              <label>{t("Innhold")}<select value={celle.felt} onChange={(e) => settCelle({ felt: e.target.value })}>
                {Object.entries(FELT).map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></label>
              {celle.felt === "tekst" && <label>{t("Tekst")}<input value={celle.tekst || ""} onChange={(e) => settCelle({ tekst: e.target.value })} /></label>}
              {celle.felt !== "tekst" && celle.felt !== "logo" && <label>{t("Etikett")}<input value={celle.etikett ?? ""} placeholder={t(FELT[celle.felt] || "")} onChange={(e) => settCelle({ etikett: e.target.value })} /></label>}
              <label>{t("Kolonner den dekker")}<input type="number" min={1} max={mal.kolonner.length} value={celle.spenn || 1} onChange={(e) => settCelle({ spenn: Number(e.target.value) || 1 })} /></label>
              <label>{t("Rader den dekker")}<input type="number" min={1} max={mal.rader.length} value={celle.radspenn || 1} onChange={(e) => settCelle({ radspenn: Number(e.target.value) || 1 })} /></label>
              {celle.felt !== "logo" && <label>{t("Skriftstørrelse (mm)")}<input type="number" min={1.5} max={12} step={0.2} value={celle.storrelse ?? ""} placeholder={t("Auto")} onChange={(e) => settCelle({ storrelse: e.target.value === "" ? undefined : Number(e.target.value) })} /></label>}
              {celle.felt !== "logo" && <label className="va-hake"><input type="checkbox" checked={!!celle.fet} onChange={(e) => settCelle({ fet: e.target.checked })} />{t("Fet skrift")}</label>}
              {celle.felt !== "logo" && celle.felt !== "tekst" && <label className="va-hake"><input type="checkbox" checked={celle.visEtikett !== false} onChange={(e) => settCelle({ visEtikett: e.target.checked })} />{t("Vis etikett")}</label>}
              <button onClick={() => valgt && (endre((m) => { m.rader[valgt[0]].celler.splice(valgt[1], 1); }), settValgt(null))}>{t("Fjern cellen")}</button>
            </div>}
            {celle?.felt === "logo" && <div className="va-rad">{velgLogo && <button onClick={() => void velgLogo().then(() => settMal({ ...mal }))}>{harLogo ? t("Bytt logo …") : t("Last opp logo …")}</button>}
              <span className="va-tom">{t("Logoen lagres i profilen din og brukes i alle prosjektene.")}</span></div>}
          </div>
        </div>
        <div className="va-dialog-knapper">
          {melding && <span className="va-tom">{melding}</span>}
          <button onClick={lukk}>{t("Lukk")}</button>
          {egne.some((x) => x.navn === mal.navn) && <button onClick={async () => { const liste = egne.filter((x) => x.navn !== mal.navn); const r = await kjor("settTittelfeltmaler", { egne: liste, aktiv: aktiv === mal.navn ? (data.innebygde[0]?.navn || "") : aktiv }); if (r) { settEgne(liste); settMal(JSON.parse(JSON.stringify(data.innebygde[0]))); if (aktiv === mal.navn) settAktiv(data.innebygde[0]?.navn || ""); } }}>{t("Slett malen")}</button>}
          <button title={t("Malen blir tilgjengelig i alle prosjektene dine")} onClick={async () => { const ny = { ...mal, navn: innebygd ? `${mal.navn} (${t("egen")})` : mal.navn }; const liste = [...bibl.filter((x) => x.navn !== ny.navn), ny]; await window.vidde.settProfil({ tittelfeltmaler: liste }); settBibl(liste); settMelding(t("Lagret i mitt bibliotek.")); setTimeout(() => settMelding(""), 3000); }}>{t("Lagre i mitt bibliotek")}</button>
          {bibl.some((x) => x.navn === mal.navn) && <button onClick={async () => { const liste = bibl.filter((x) => x.navn !== mal.navn); await window.vidde.settProfil({ tittelfeltmaler: liste }); settBibl(liste); }}>{t("Fjern fra biblioteket")}</button>}
          <button onClick={() => lagre(false)}>{t("Lagre som egen mal")}</button>
          <button className="hoved" onClick={() => lagre(true)}>{t("Lagre og bruk i prosjektet")}</button>
        </div>
      </div>
    </div>
  );
}
