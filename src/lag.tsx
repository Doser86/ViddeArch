// ViddeArch – Laginnstillinger (som ArchiCADs Lag-innstillinger): slå lag av/på, lås lag, gi nytt navn,
// flytt valgte deler til et lag og lagre egne lagkombinasjoner. Alt lagres i IFC (IfcPresentationLayerWithStyle).
import { useEffect, useState } from "react";
import { t } from "./i18n";

type Motor = (c: string, a?: unknown) => Promise<any>;
type LagRad = { navn: string; beskrivelse: string; synlig: boolean; last: boolean; deler: number; standard: boolean };

export function Laginnstillinger({ motor, kjor, valgt, lukk, endret }: { motor: Motor; kjor: Motor; valgt: string[]; lukk: () => void; endret: (lag: LagRad[]) => void }) {
  const [lag, settLag] = useState<LagRad[]>([]);
  const [komb, settKomb] = useState<Record<string, string[] | null>>({});
  const [nyKomb, settNyKomb] = useState("");
  const [nyttLag, settNyttLag] = useState("");
  const [omdop, settOmdop] = useState<{ fra: string; til: string } | null>(null);
  const [sok, settSok] = useState("");
  const hent = () => motor("lagliste").then((r) => { settLag(r.lag); settKomb(r.kombinasjoner); endret(r.lag); });
  useEffect(() => { hent(); }, []);
  const sett = async (navn: string, felt: any) => { await kjor("settLaginnstilling", { navn, ...felt }); hent(); };
  const brukKomb = async (k: string) => {
    const synlige = komb[k];
    for (const l of lag) { const skal = synlige === null || synlige === undefined ? true : synlige.includes(l.navn); if (skal !== l.synlig) await kjor("settLaginnstilling", { navn: l.navn, synlig: skal }); }
    hent();
  };
  const vis = lag.filter((l) => !sok || l.navn.toLowerCase().includes(sok.toLowerCase()) || (l.beskrivelse || "").toLowerCase().includes(sok.toLowerCase()));
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog va-lagdialog" onClick={(e) => e.stopPropagation()}>
        <h3>{t("Laginnstillinger")}</h3>
        <div className="va-rad">
          <label>{t("Lagkombinasjon")}<select value="" onChange={(e) => e.target.value && brukKomb(e.target.value)}>
            <option value="">{t("Velg …")}</option>{Object.keys(komb).map((k) => <option key={k} value={k}>{t(k)}</option>)}</select></label>
          <input value={sok} placeholder={t("Søk etter lag")} onChange={(e) => settSok(e.target.value)} />
        </div>
        <div className="va-lagliste">
          <div className="va-lagrad va-laghode"><span title={t("Synlig")}>👁</span><span title={t("Låst")}>🔒</span><span>{t("Navn")}</span><span>{t("Beskrivelse")}</span><span>{t("Deler")}</span></div>
          {vis.map((l) => (
            <div className={"va-lagrad" + (l.synlig ? "" : " va-lag-av")} key={l.navn}>
              <input type="checkbox" checked={l.synlig} title={t("Synlig")} onChange={(e) => sett(l.navn, { synlig: e.target.checked })} />
              <input type="checkbox" checked={l.last} title={t("Låst")} onChange={(e) => sett(l.navn, { last: e.target.checked })} />
              {omdop?.fra === l.navn
                ? <input autoFocus value={omdop.til} onChange={(e) => settOmdop({ ...omdop, til: e.target.value })}
                    onKeyDown={async (e) => { if (e.key === "Enter" && omdop.til.trim()) { await sett(l.navn, { nyttNavn: omdop.til.trim() }); settOmdop(null); } if (e.key === "Escape") settOmdop(null); }} onBlur={() => settOmdop(null)} />
                : <span onDoubleClick={() => settOmdop({ fra: l.navn, til: l.navn })} title={t("Dobbeltklikk for å gi nytt navn")}>{l.navn}</span>}
              <span className="va-dempet">{t(l.beskrivelse || "")}</span><span>{l.deler || ""}</span>
            </div>))}
        </div>
        <div className="va-rad">
          <input value={nyttLag} placeholder={t("Nytt lag, f.eks. A-Riving")} onChange={(e) => settNyttLag(e.target.value)} />
          <button disabled={!valgt.length || !nyttLag.trim()} title={valgt.length ? "" : t("Velg deler i modellen først")}
            onClick={async () => { await kjor("flyttTilLag", { ids: valgt, navn: nyttLag.trim() }); settNyttLag(""); hent(); }}>{t("Flytt valgte til lag")} ({valgt.length})</button>
        </div>
        <div className="va-rad">
          <input value={nyKomb} placeholder={t("Navn på lagkombinasjon")} onChange={(e) => settNyKomb(e.target.value)} />
          <button disabled={!nyKomb.trim()} onClick={async () => { await kjor("lagreLagkombinasjon", { navn: nyKomb.trim(), lag: lag.filter((l) => l.synlig).map((l) => l.navn) }); settNyKomb(""); hent(); }}>{t("Lagre synlige lag som kombinasjon")}</button>
        </div>
        <div className="va-rad va-slutt"><button className="va-primar" onClick={lukk}>{t("Ferdig")}</button></div>
      </div>
    </div>);
}
