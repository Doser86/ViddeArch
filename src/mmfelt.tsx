import { useState } from "react";
import { t } from "./i18n";
import { visLengde, tolkLengde, imperial } from "./enheter";

const imperialNaa = () => imperial;

/** Felt for en lengde i millimeter (tall eller tekst i tilstanden). Viser fot og tommer i imperiale prosjekter. */
export function Mm({ verdi, sett, steg = 10, plassholder, tittel }: { verdi: number | string | null | undefined; sett: (mm: number | "") => void; steg?: number | string; plassholder?: string; tittel?: string }) {
  const [tekst, settTekst] = useState<string | null>(null);
  if (!imperialNaa()) return <><input type="number" step={steg} title={tittel} placeholder={plassholder} value={verdi ?? ""} onChange={(e) => sett(e.target.value === "" ? "" : parseFloat(e.target.value) || 0)} /><i>mm</i></>;
  const tall = verdi === "" || verdi == null ? NaN : Number(verdi);
  const ph = plassholder && /^-?\d+(\.\d+)?$/.test(plassholder) ? visLengde(parseFloat(plassholder) / 1000) : plassholder;
  const bruk = () => { if (tekst == null) return; if (tekst.trim() === "") sett(""); else { const m = tolkLengde(tekst); if (Number.isFinite(m)) sett(Math.round(m * 10000) / 10); } settTekst(null); };
  return <input className="va-lengde" title={tittel ?? t("Skriv f.eks. 12'6\" eller 8' eller 30\"")} value={tekst ?? (Number.isFinite(tall) ? visLengde(tall / 1000) : "")} placeholder={ph}
    onChange={(e) => settTekst(e.target.value)} onBlur={bruk} onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }} />;
}
