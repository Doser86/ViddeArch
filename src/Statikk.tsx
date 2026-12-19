// ViddeArch – statikk i skjermbildet: beregn bæresystemet (søyler og bjelker), se utnyttelse per del, farg modellen
// etter utnyttelse og sett egne laster på valgte deler. Beregningen ligger i motoren (statikk.py og fem.py).
import { useEffect, useState } from "react";
import { t } from "./i18n";

type Rad = { id: string; navn: string; art: string; profil: string; materiale: string; lengde: number; utnyttelse: number; styrende: string; kombinasjon: string;
  M: number; V: number; N: number; nedboyning: number; nedboyningGrense: number | null; ok: boolean; detaljer: Record<string, number> };

const farge = (u: number) => (u > 1 ? 0xdc2626 : u > 0.7 ? 0xeab308 : 0x16a34a);
const fargeCss = (u: number) => (u > 1 ? "#dc2626" : u > 0.7 ? "#ca8a04" : "#16a34a");
const tall = (x: number, d = 1) => (Number.isFinite(x) ? x.toFixed(d).replace(".", ",") : "–");

export function Statikk({ motor, kjor, valgt, vis, farg, lukk }: { motor: (k: string, a?: any) => Promise<any>; kjor: (k: string, a?: any) => Promise<any>;
  valgt: string[]; vis: (ids: string[]) => void; farg: (f: Record<string, number> | null) => void; lukk: () => void }) {
  const [inn, settInn] = useState<any>(null);
  const [r, settR] = useState<any>(null);
  const [feil, settFeil] = useState("");
  const [opptatt, settOpptatt] = useState(false);
  const [last, settLast] = useState<any>(null);
  const [farget, settFarget] = useState(false);
  const [lg, settLg] = useState<any>(null);
  useEffect(() => { void motor("statikkInnstillinger", {}).then(settInn); void motor("lastgrunnlag", {}).then(settLg); }, []);
  const settL = async (k: string, v: any) => { const x = await kjor("settLastgrunnlag", { [k]: v }); if (x) settLg(x); };
  const Tall = ({ k, n, e, steg = "0.1" }: { k: string; n: string; e: string; steg?: string }) => (
    <label>{t(n)}<input type="number" step={steg} defaultValue={lg?.[k] ?? ""} key={k + String(lg?.[k])} onBlur={(x) => { const v = x.target.value; if (String(lg?.[k] ?? "") !== v) void settL(k, v === "" ? null : Number(v)); }} /><i>{e}</i></label>);
  useEffect(() => { if (valgt.length === 1) void motor("statikklaster", { id: valgt[0] }).then(settLast).catch(() => settLast(null)); else settLast(null); }, [valgt.join(",")]);
  const beregn = async () => {
    settOpptatt(true); settFeil("");
    try { const x = await motor("statikk", {}); settR(x); if (farget) farg(Object.fromEntries(x.deler.map((d: Rad) => [d.id, farge(d.utnyttelse)]))); }
    catch (e) { settFeil(String((e as Error).message)); settR(null); }
    finally { settOpptatt(false); }
  };
  const settI = async (k: string, v: any) => { const x = await kjor("settStatikk", { [k]: v }); if (x) settInn({ ...inn, [k]: v }); };
  const fargModell = (ja: boolean) => { settFarget(ja); farg(ja && r ? Object.fromEntries(r.deler.map((d: Rad) => [d.id, farge(d.utnyttelse)])) : null); };
  return (
    <div className="va-dialog-bak" onMouseDown={(e) => { if (e.target === e.currentTarget) { farg(null); lukk(); } }}>
      <div className="va-dialog va-statikk" style={{ width: 980, maxHeight: "88vh", overflow: "auto" }}>
        <h3>{t("Statikk")}</h3>
        <p className="va-kval-intro">{t("Rammeberegning av de bærende søylene og bjelkene med egenvekt, laster fra dekker og tak og egne laster, kombinert etter Eurokode. Kontroll av stål, tre og betong.")}</p>
        {lg && <details className="va-statikk-lg" open>
          <summary><b>{t("Lastgrunnlag for stedet")}</b> – {t("snølast på mark")} {tall(lg.sk, 2)} kN/m², {t("vindkasttrykk")} {tall(lg.qpTak, 2)} kN/m² ({t("byggehøyde")} {tall(lg.bygghoyde, 1)} m)</summary>
          <div className="va-statikk-inn">
            <label>{t("Kommune")}<input type="text" defaultValue={lg.kommune} key={"k" + lg.kommune} onBlur={(x) => { if (x.target.value !== lg.kommune) void settL("kommune", x.target.value); }} /></label>
            <Tall k="hoyde" n="Høyde over havet" e="m" steg="1" />
            <label>{t("Konsekvensklasse")}<select value={String(lg.konsekvensklasse)} onChange={(x) => void settL("konsekvensklasse", Number(x.target.value))}>{[1, 2, 3].map((k) => <option key={k} value={String(k)}>CC{k}</option>)}</select></label>
          </div>
          <div className="va-statikk-inn"><b>{t("Snø")}</b>
            <Tall k="sk0" n="sk,0" e="kN/m²" /><Tall k="Hg" n="Hg" e="m" steg="10" /><Tall k="dsk" n="Δsk" e="kN/m²" /><Tall k="skmaks" n="sk,maks" e="kN/m²" />
            <Tall k="ce" n="Ce" e="" steg="0.1" /><Tall k="ct" n="Ct" e="" steg="0.1" />
          </div>
          <div className="va-statikk-inn"><b>{t("Vind")}</b>
            <Tall k="vb0" n="vb,0" e="m/s" steg="1" />
            <label>{t("Terrengkategori")}<select value={String(lg.terreng)} onChange={(x) => void settL("terreng", Number(x.target.value))}>{[0, 1, 2, 3, 4].map((k) => <option key={k} value={String(k)}>{k} – {t(lg.terrengNavn[k])}</option>)}</select></label>
            <Tall k="cdir" n="cdir" e="" /><Tall k="cseason" n="cseason" e="" /><Tall k="co" n="co" e="" />
          </div>
          <div className="va-statikk-inn"><b>{t("Nyttelast")}</b>
            <label>{t("Standard for dekker")}<select value={lg.kategori} onChange={(x) => void settL("kategori", x.target.value)}>{lg.kategorier.filter((k: any) => k.id !== "H").map((k: any) => <option key={k.id} value={k.id}>{k.id} – {t(k.navn)} ({tall(k.qk, 1)} kN/m²)</option>)}</select></label>
            {valgt.length > 0 && <label>{t("For valgte dekker")}<select defaultValue="" onChange={async (x) => { await kjor("settNyttelastkategori", { ids: valgt, kategori: x.target.value }); }}>
              <option value="">{t("Som standard")}</option>{lg.kategorier.map((k: any) => <option key={k.id} value={k.id}>{k.id} – {t(k.navn)}</option>)}</select></label>}
          </div>
          <p className="va-tom">{t("Verdiene for kommunen (sk,0, Hg, Δsk, sk,maks og vb,0) hentes fra standarden for snø- og vindlast. Programmet regner snølast for høyden og vindkasttrykket for terrenget og byggehøyden.")}</p>
        </details>}
        {inn && <div className="va-statikk-inn">
          <label>{t("Opplager")}<select value={inn.opplager} onChange={(e) => void settI("opplager", e.target.value)}><option value="ledd">{t("Ledd")}</option><option value="innspent">{t("Innspent")}</option></select></label>
          <label>{t("Bjelke mot søyle")}<select value={inn.forbindelse} onChange={(e) => void settI("forbindelse", e.target.value)}>
            <option value="auto">{t("Ledd for tre, stiv for stål og betong")}</option><option value="stiv">{t("Stiv")}</option><option value="ledd">{t("Ledd")}</option></select></label>
          <label>{t("Klimaklasse")}<select value={String(inn.klimaklasse)} onChange={(e) => void settI("klimaklasse", Number(e.target.value))}>{[1, 2, 3].map((k) => <option key={k} value={String(k)}>{k}</option>)}</select></label>
          <label className="va-hake"><input type="checkbox" checked={inn.avstivet} onChange={(e) => void settI("avstivet", e.target.checked)} />{t("Avstivet av vegger og dekkeskiver")}</label>
          <label className="va-hake"><input type="checkbox" checked={inn.vindAuto} onChange={(e) => void settI("vindAuto", e.target.checked)} />{t("Vind på søylene")}</label>
          <label>{t("Belastningsbredde for vind")}<input type="number" step="0.5" min="0.2" value={inn.vindbredde} onChange={(e) => settInn({ ...inn, vindbredde: e.target.value })} onBlur={(e) => void settI("vindbredde", Number(e.target.value) || 3)} /><i>m</i></label>
          <label>{t("Eget vindtrykk")}<input type="number" step="0.1" min="0" value={inn.vind} onChange={(e) => settInn({ ...inn, vind: e.target.value })} onBlur={(e) => void settI("vind", Number(e.target.value) || 0)} /><i>kN/m²</i></label>
          <label>{t("Vindretning")}<input type="number" step="15" value={inn.vindretning} onChange={(e) => settInn({ ...inn, vindretning: e.target.value })} onBlur={(e) => void settI("vindretning", Number(e.target.value) || 0)} /><i>°</i></label>
        </div>}
        {last && <div className="va-statikk-inn">
          <b>{t("Egne laster på valgt del")}</b>
          {([["gLinje", "Permanent, fordelt", "kN/m"], ["qLinje", "Nyttelast, fordelt", "kN/m"], ["gPunkt", "Permanent, punkt", "kN"], ["qPunkt", "Nyttelast, punkt", "kN"]] as const).map(([k, n, e]) =>
            <label key={k}>{t(n)}<input type="number" step="0.5" value={last[k]} onChange={(x) => settLast({ ...last, [k]: x.target.value })} onBlur={async (x) => { await kjor("settStatikklast", { ids: valgt, [k]: Number(x.target.value) || 0 }); }} /><i>{e}</i></label>)}
        </div>}
        <div className="va-dialog-knapper" style={{ justifyContent: "flex-start" }}>
          <button className="hoved" disabled={opptatt} onClick={() => void beregn()}>{opptatt ? t("Regner …") : t("Beregn")}</button>
          <label className="va-hake"><input type="checkbox" checked={farget} disabled={!r} onChange={(e) => fargModell(e.target.checked)} />{t("Farg modellen etter utnyttelse")}</label>
        </div>
        {feil && <p className="va-kval-varsel">{t(feil)}</p>}
        {r && <>
          <p><b style={{ color: r.feil ? "#dc2626" : "#16a34a" }}>{r.feil ? t("{0} deler har for høy utnyttelse.", r.feil) : t("Alle delene er innenfor.")}</b> <small>{t("Lasttilfeller")}: {r.tilfeller.map((x: any) => t(x.navn)).join(", ")}</small></p>
          {!!r.ubaaret.length && <p className="va-kval-varsel">{t("{0} dekker eller tak har ingen bjelker under seg i beregningen. Lasten fra dem går til vegger, som ikke beregnes ennå.", r.ubaaret.length)}</p>}
          <table className="va-tabell"><thead><tr><th>{t("Del")}</th><th>{t("Profil")}</th><th>{t("Materiale")}</th><th className="tall">{t("Lengde")} m</th><th>{t("Utnyttelse")}</th><th>{t("Styrende")}</th>
            <th>{t("Kombinasjon")}</th><th className="tall">M kNm</th><th className="tall">V kN</th><th className="tall">N kN</th><th className="tall">{t("Nedbøyning")} mm</th></tr></thead>
            <tbody>{r.deler.map((d: Rad) => <tr key={d.id} onClick={() => vis([d.id])} title={Object.entries(d.detaljer).map(([k, v]) => `${t(k)}: ${tall(v * 100, 0)} %`).join(" · ")}>
              <td>{t(d.art === "søyle" ? "Søyle" : "Bjelke")} – {d.navn}</td><td>{d.profil}</td><td>{d.materiale}</td><td className="tall">{tall(d.lengde, 2)}</td>
              <td><span className="va-statikk-stolpe"><i style={{ width: Math.min(100, d.utnyttelse * 100) + "%", background: fargeCss(d.utnyttelse) }} /></span> <b style={{ color: fargeCss(d.utnyttelse) }}>{tall(d.utnyttelse * 100, 0)} %</b></td>
              <td>{t(d.styrende)}</td><td>{d.kombinasjon}</td><td className="tall">{tall(d.M)}</td><td className="tall">{tall(d.V)}</td><td className="tall">{tall(d.N)}</td>
              <td className="tall">{tall(d.nedboyning)}{d.nedboyningGrense ? ` / ${tall(d.nedboyningGrense)}` : ""}</td></tr>)}</tbody></table>
          <h4>{t("Laster fra dekker og tak")}</h4>
          <table className="va-tabell"><thead><tr><th>{t("Flate")}</th><th className="tall">{t("Areal")} m²</th><th className="tall">{t("Egenlast")} kN/m²</th><th>{t("Kilde")}</th><th>{t("Kategori")}</th><th className="tall">{t("Nyttelast")} kN/m²</th><th className="tall">{t("Takvinkel")}</th><th className="tall">{t("Snølast")} kN/m²</th></tr></thead>
            <tbody>{(r.lastgrunnlag || []).map((g: any) => <tr key={g.id} onClick={() => vis([g.id])}><td>{g.navn}</td><td className="tall">{tall(g.areal)}</td><td className="tall">{tall(g.egenlast, 2)}</td>
              <td>{t(g.egenlastKilde === "sjikt" ? "Fra sjiktene" : "Standardverdi")}</td><td>{g.kategori}</td><td className="tall">{tall(g.nyttelast)}</td><td className="tall">{g.tak ? tall(g.takvinkel, 0) + "°" : ""}</td><td className="tall">{g.tak ? tall(g.snolast, 2) : ""}</td></tr>)}</tbody></table>
          <h4>{t("Opplagerkrefter (bruddgrense)")}</h4>
          <table className="va-tabell"><thead><tr><th>{t("Knute")}</th><th>x, y, z m</th><th className="tall">Fz kN</th><th className="tall">Fx kN</th><th className="tall">Fy kN</th><th className="tall">{t("Fz karakteristisk")} kN</th></tr></thead>
            <tbody>{r.opplager.map((o: any) => <tr key={o.knute}><td>{o.knute + 1}</td><td>{o.p.map((c: number) => tall(c, 2)).join("; ")}</td><td className="tall">{tall(o.Fz)}</td><td className="tall">{tall(o.Fx)}</td><td className="tall">{tall(o.Fy)}</td><td className="tall">{tall(o.FzKar)}</td></tr>)}</tbody></table>
          <p className="va-tom">{t(r.merknad)}</p>
        </>}
        <div className="va-dialog-knapper"><button onClick={() => { farg(null); lukk(); }}>{t("Lukk")}</button></div>
      </div>
    </div>
  );
}
