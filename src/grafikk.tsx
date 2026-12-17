// ViddeArch – pennsett (strektykkelser etter NS-EN ISO 128-2) og grafiske overstyringer (som ArchiCADs Graphic Overrides):
// regler som fyller deler med farge etter klasse og egenskap, f.eks. brannklasse. Gjelder plan på skjermen, ark og PDF.
import { useEffect, useState } from "react";
import { t } from "./i18n";

type Motor = (c: string, a?: unknown) => Promise<any>;
const LAG = ["kutt", "projeksjon", "sjikt", "symbol", "maal", "tekst", "skravur"];
const LAGNAVN: Record<string, string> = { kutt: "Kuttlinjer", projeksjon: "Synlige linjer", sjikt: "Sjiktlinjer", symbol: "Symboler", maal: "Mål", tekst: "Tekst", skravur: "Skravur" };
const KLASSER = ["", "IfcWall", "IfcSlab", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow", "IfcRoof", "IfcStair", "IfcCovering"];

export function Grafikk({ motor, kjor, lukk }: { motor: Motor; kjor: Motor; lukk: () => void }) {
  const [d, settD] = useState<any>(null);
  const [regler, settRegler] = useState<any[]>([]);
  const [endret, settEndret] = useState(false);
  const hent = () => motor("pennsett").then((r) => { settD(r); settRegler(r.regler); settEndret(false); });
  useEffect(() => { hent(); }, []);
  if (!d) return null;
  const vis = d.sett[d.aktiv] || d.sett["Arkitekt 1:100"];
  const rett = (i: number, felt: any) => { const n = [...regler]; n[i] = { ...n[i], ...felt }; settRegler(n); settEndret(true); };
  const flytt = (i: number, dv: number) => { const n = [...regler]; const j = i + dv; if (j < 0 || j >= n.length) return; [n[i], n[j]] = [n[j], n[i]]; settRegler(n); settEndret(true); };
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog va-grafikk" onClick={(e) => e.stopPropagation()}>
        <h3>{t("Pennsett og grafiske overstyringer")}</h3>
        <h4>{t("Pennsett")}</h4>
        <div className="va-rad">
          <select value={d.aktiv} onChange={async (e) => { await kjor("settPennsett", { navn: e.target.value }); hent(); }}>
            {Object.keys(d.sett).map((k) => <option key={k} value={k}>{t(k)}</option>)}</select>
          <span className="va-dempet">{d.sett[d.aktiv] ? "" : t("Velger tykkelser ut fra tegningens målestokk")}</span>
        </div>
        <div className="va-pennrad">
          {LAG.map((l) => <div key={l}><svg width="60" height="14"><line x1="2" y1="7" x2="58" y2="7" stroke="currentColor" strokeWidth={Math.max(0.6, (vis[l] || 0.18) * 4)} /></svg><span>{t(LAGNAVN[l])}</span><b>{String(vis[l] ?? "").replace(".", ",")}</b></div>)}
        </div>
        <h4>{t("Grafiske overstyringer")}</h4>
        <p className="va-dempet">{t("Første regel som passer, bestemmer fargen. Gjelder plan, snitt og fasade på skjermen og på arket.")}</p>
        <div className="va-rad">
          {Object.keys(d.ferdige).map((k) => <button key={k} onClick={() => { settRegler([...regler, ...d.ferdige[k]]); settEndret(true); }}>+ {t(k)}</button>)}
          <button onClick={() => { settRegler([...regler, { navn: t("Ny regel"), klasse: "IfcWall", egenskap: "", inneholder: "", fyll: "#e8743b", aktiv: true }]); settEndret(true); }}>+ {t("Egen regel")}</button>
        </div>
        <table className="va-tabell">
          <thead><tr><th></th><th>{t("Navn")}</th><th>{t("Klasse")}</th><th>{t("Egenskap (Pset.Navn)")}</th><th>{t("Inneholder")}</th><th>{t("Fyll")}</th><th></th></tr></thead>
          <tbody>{regler.map((r, i) => (
            <tr key={i}>
              <td><input type="checkbox" checked={r.aktiv} onChange={(e) => rett(i, { aktiv: e.target.checked })} /></td>
              <td><input value={r.navn} onChange={(e) => rett(i, { navn: e.target.value })} /></td>
              <td><select value={r.klasse} onChange={(e) => rett(i, { klasse: e.target.value })}>{KLASSER.map((k) => <option key={k} value={k}>{k || t("Alle")}</option>)}</select></td>
              <td><input value={r.egenskap} placeholder="Pset_WallCommon.FireRating" onChange={(e) => rett(i, { egenskap: e.target.value })} /></td>
              <td><input value={r.inneholder} onChange={(e) => rett(i, { inneholder: e.target.value })} style={{ width: 70 }} /></td>
              <td><input type="color" value={r.fyll || "#ffffff"} onChange={(e) => rett(i, { fyll: e.target.value })} /></td>
              <td><button onClick={() => flytt(i, -1)}>↑</button><button onClick={() => flytt(i, 1)}>↓</button><button onClick={() => { settRegler(regler.filter((_, j) => j !== i)); settEndret(true); }}>×</button></td>
            </tr>))}</tbody>
        </table>
        <div className="va-rad va-slutt">
          <button disabled={!endret} onClick={async () => { await kjor("settOverstyringer", { regler }); hent(); }}>{t("Bruk")}</button>
          <button className="va-primar" onClick={async () => { if (endret) await kjor("settOverstyringer", { regler }); lukk(); }}>{t("Ferdig")}</button>
        </div>
      </div>
    </div>);
}
