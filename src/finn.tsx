// ViddeArch – Finn og velg (som ArchiCADs Find & Select): velg deler etter klasse, type, lag, materiale og egenskap.
import { useEffect, useState } from "react";
import { t } from "./i18n";

type Motor = (c: string, a?: unknown) => Promise<any>;
const KLASSER: [string, string][] = [["", "Alle"], ["IfcWall", "Vegger"], ["IfcSlab", "Dekker"], ["IfcRoof", "Tak"], ["IfcColumn", "Søyler"], ["IfcBeam", "Bjelker"],
  ["IfcDoor", "Dører"], ["IfcWindow", "Vinduer"], ["IfcSpace", "Rom"], ["IfcCovering", "Himlinger og belegg"], ["IfcStair", "Trapper"], ["IfcRailing", "Rekkverk"],
  ["IfcFurnishingElement", "Inventar"], ["IfcAnnotation", "2D-elementer"], ["IfcVirtualElement", "Sonegrenser"]];

export function FinnOgVelg({ motor, etasje, velg, lukk }: { motor: Motor; etasje: string | null; velg: (ids: string[], leggTil: boolean) => void; lukk: () => void }) {
  const [k, settK] = useState({ klasse: "", typenavn: "", lag: "", materiale: "", egenskap: "", verdi: "", bareEtasje: true });
  const [lag, settLag] = useState<string[]>([]);
  const [antall, settAntall] = useState<number | null>(null);
  useEffect(() => { motor("lagliste").then((r) => settLag(r.lag.map((l: any) => l.navn))).catch(() => {}); }, []);
  const sok = async () => (await motor("finn", { ...k, etasje: k.bareEtasje ? etasje : null })) as { ids: string[]; antall: number };
  useEffect(() => { const tid = setTimeout(() => sok().then((r) => settAntall(r.antall)).catch(() => settAntall(null)), 200); return () => clearTimeout(tid); }, [k]);
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog va-finn" onClick={(e) => e.stopPropagation()}>
        <h3>{t("Finn og velg")}</h3>
        <label className="va-tf"><span>{t("Klasse")}</span><select value={k.klasse} onChange={(e) => settK({ ...k, klasse: e.target.value })}>{KLASSER.map(([v, n]) => <option key={v} value={v}>{t(n)}</option>)}</select></label>
        <label className="va-tf"><span>{t("Type inneholder")}</span><input value={k.typenavn} onChange={(e) => settK({ ...k, typenavn: e.target.value })} placeholder="198" /></label>
        <label className="va-tf"><span>{t("Lag")}</span><select value={k.lag} onChange={(e) => settK({ ...k, lag: e.target.value })}><option value="">{t("Alle")}</option>{lag.map((l) => <option key={l} value={l}>{l}</option>)}</select></label>
        <label className="va-tf"><span>{t("Materiale inneholder")}</span><input value={k.materiale} onChange={(e) => settK({ ...k, materiale: e.target.value })} placeholder={t("betong")} /></label>
        <label className="va-tf"><span>{t("Egenskap (Pset.Navn)")}</span><input value={k.egenskap} onChange={(e) => settK({ ...k, egenskap: e.target.value })} placeholder="Pset_WallCommon.FireRating" /></label>
        <label className="va-tf"><span>{t("Verdi inneholder")}</span><input value={k.verdi} onChange={(e) => settK({ ...k, verdi: e.target.value })} placeholder="EI60" /></label>
        <label className="va-hake"><input type="checkbox" checked={k.bareEtasje} onChange={(e) => settK({ ...k, bareEtasje: e.target.checked })} />{t("Bare i denne etasjen")}</label>
        <p className="va-dempet">{antall === null ? "" : t("{0} deler passer", antall)}</p>
        <div className="va-rad va-slutt">
          <button onClick={lukk}>{t("Lukk")}</button>
          <button disabled={!antall} onClick={async () => { const r = await sok(); velg(r.ids, true); lukk(); }}>{t("Legg til i valget")}</button>
          <button className="va-primar" disabled={!antall} onClick={async () => { const r = await sok(); velg(r.ids, false); lukk(); }}>{t("Velg")}</button>
        </div>
      </div>
    </div>);
}
