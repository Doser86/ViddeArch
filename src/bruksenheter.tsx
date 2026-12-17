// ViddeArch – bruksenheter (boenheter) med matrikkelens nummerformat og areal etter NS 3940 per enhet.
import { useEffect, useState } from "react";
import { t } from "./i18n";

type Motor = (c: string, a?: unknown) => Promise<any>;
const tall = (v: number) => (v ?? 0).toFixed(1).replace(".", ",");

export function Bruksenheter({ motor, kjor, valgt, klasseAv, lukk }: { motor: Motor; kjor: Motor; valgt: string[]; klasseAv: (id: string) => string; lukk: () => void }) {
  const [data, settData] = useState<any>({ enheter: [], romUtenEnhet: [], typer: {} });
  const [ny, settNy] = useState({ nummer: "", navn: "", art: "bolig" });
  const [endre, settEndre] = useState<any>(null);
  const hent = () => motor("bruksenheter").then(settData).catch(() => {});
  useEffect(() => { hent(); }, []);
  const valgteRom = valgt.filter((id) => klasseAv(id) === "IfcSpace");
  const sum = (k: string) => data.enheter.reduce((s: number, e: any) => s + (e[k] || 0), 0);
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog va-bedialog" onClick={(e) => e.stopPropagation()}>
        <h3>{t("Bruksenheter")}</h3>
        <p className="va-dempet">{t("Bruksenhetsnummer etter matrikkelen: H (hovedetasje), U (underetasje), K (kjeller) eller L (loft), to siffer for etasjen og to for løpenummeret, f.eks. H0101.")}</p>
        <table className="va-tabell">
          <thead><tr><th>{t("Nummer")}</th><th>{t("Navn")}</th><th>{t("Type")}</th><th>{t("Rom")}</th><th>BRA-i</th><th>BRA-e</th><th>BRA-b</th><th>ALH</th><th>GUA</th><th></th></tr></thead>
          <tbody>
            {data.enheter.map((e: any) => (
              <tr key={e.id}>
                <td><b>{e.nummer}</b></td><td>{e.navn}</td><td>{t(data.typer[e.art] || e.art)}</td>
                <td className="va-dempet">{e.rom.map((r: any) => `${r.nummer} ${r.navn}`.trim()).join(", ")}</td>
                <td>{tall(e["BRA-i"])}</td><td>{tall(e["BRA-e"])}</td><td>{tall(e["BRA-b"])}</td><td>{tall(e.ALH)}</td><td><b>{tall(e.GUA)}</b></td>
                <td><button onClick={() => settEndre({ id: e.id, nummer: e.nummer, navn: e.navn, art: e.art, rom: e.rom.map((r: any) => r.id) })}>{t("Endre")}</button>
                  <button onClick={async () => { await kjor("slettBruksenhet", { id: e.id }); hent(); }}>×</button></td>
              </tr>))}
            {data.enheter.length > 0 && <tr className="va-sum"><td colSpan={4}>{t("Sum")}</td><td>{tall(sum("BRA-i"))}</td><td>{tall(sum("BRA-e"))}</td><td>{tall(sum("BRA-b"))}</td><td>{tall(sum("ALH"))}</td><td><b>{tall(sum("GUA"))}</b></td><td></td></tr>}
          </tbody>
        </table>
        {data.romUtenEnhet.length > 0 && <p className="va-dempet">{t("Rom uten bruksenhet")}: {data.romUtenEnhet.map((r: any) => `${r.nummer} ${r.navn}`.trim()).join(", ")}</p>}
        {endre && <div className="va-rad">
          <input value={endre.nummer} onChange={(e) => settEndre({ ...endre, nummer: e.target.value.toUpperCase() })} style={{ width: 80 }} />
          <input value={endre.navn} placeholder={t("Navn")} onChange={(e) => settEndre({ ...endre, navn: e.target.value })} />
          <select value={endre.art} onChange={(e) => settEndre({ ...endre, art: e.target.value })}>{Object.entries(data.typer).map(([k, v]) => <option key={k} value={k}>{t(v as string)}</option>)}</select>
          <button onClick={async () => { await kjor("bruksenhet", { id: endre.id, rom: valgteRom.length ? valgteRom : endre.rom, nummer: endre.nummer, navn: endre.navn, art: endre.art }); settEndre(null); hent(); }}>{valgteRom.length ? t("Lagre med valgte rom") : t("Lagre")}</button>
          <button onClick={() => settEndre(null)}>{t("Avbryt")}</button>
        </div>}
        <div className="va-rad">
          <input value={ny.nummer} placeholder={t("Nummer (tomt = foreslås)")} onChange={(e) => settNy({ ...ny, nummer: e.target.value.toUpperCase() })} style={{ width: 160 }} />
          <input value={ny.navn} placeholder={t("Navn, f.eks. Leilighet A")} onChange={(e) => settNy({ ...ny, navn: e.target.value })} />
          <select value={ny.art} onChange={(e) => settNy({ ...ny, art: e.target.value })}>{Object.entries(data.typer).map(([k, v]) => <option key={k} value={k}>{t(v as string)}</option>)}</select>
          <button disabled={!valgteRom.length} title={valgteRom.length ? "" : t("Velg rommene i planen først (Shift for flere)")}
            onClick={async () => { await kjor("bruksenhet", { rom: valgteRom, ...ny }); settNy({ nummer: "", navn: "", art: ny.art }); hent(); }}>{t("Ny bruksenhet av valgte rom")} ({valgteRom.length})</button>
        </div>
        <div className="va-rad va-slutt"><button className="va-primar" onClick={lukk}>{t("Ferdig")}</button></div>
      </div>
    </div>);
}
