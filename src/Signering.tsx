// ViddeArch – signering i skjermbildet: oversikt over signerte beregninger og kontroller (statikk, brann, U-verdi og energi,
// lyd, universell utforming), signer med den innloggede kontoen, se om noe er endret etter signering, og lagre rapport.
import { useEffect, useState } from "react";
import { t } from "./i18n";
import type { KontoStatus } from "./Konto";

type Rad = { fag: string; navn: string; status: "usignert" | "gyldig" | "endret"; ansvarlig?: string; merknad?: string;
  signatur: { navn: string; rolle: string; bedrift: string; orgnr: string; dato: string; fingeravtrykk: string; verifisert: string; kommentar: string } | null };

const ROLLER = ["ARK", "RIB", "RIBr", "RIAku", "RIV", "RIE", "LARK", "IARK", "UU", "Energirådgiver"];
const STATUS: Record<string, [string, string]> = { gyldig: ["Gyldig", "#1d7a3a"], endret: ["Endret etter signering", "#b3261e"], usignert: ["Ikke signert", "#666"] };

export function Signering({ motor, kjor, konto, lukk }: { motor: (k: string, a?: any) => Promise<any>; kjor: (k: string, a?: any) => Promise<any>;
  konto: KontoStatus | null; lukk: () => void }) {
  const [rader, settRader] = useState<Rad[] | null>(null);
  const [feil, settFeil] = useState("");
  const [opptatt, settOpptatt] = useState("");
  const kt = konto?.status === "gyldig" ? konto.konto : undefined;
  const [hvem, settHvem] = useState({ navn: kt?.navn || "", rolle: localStorage.getItem("va.signering.rolle") || "", bedrift: kt?.bedrift || "", orgnr: kt?.orgnr || "", kommentar: "" });
  const hent = async () => { try { settRader((await motor("signaturer", {})) as Rad[]); } catch (e) { settFeil(String((e as Error).message)); } };
  useEffect(() => { void hent(); }, []);
  const signer = async (fag: string) => {
    if (!hvem.navn.trim()) { settFeil(t("Du må være innlogget for å signere – navnet til den som signerer mangler")); return; }
    settOpptatt(fag); settFeil("");
    try {
      try { localStorage.setItem("va.signering.rolle", hvem.rolle); } catch { /* */ }
      const r = await kjor("signer", { fag, navn: hvem.navn, rolle: hvem.rolle, bedrift: hvem.bedrift, orgnr: hvem.orgnr, epost: kt?.epost || "",
        brukerId: kt?.brukerId || "", kommentar: hvem.kommentar, verifisert: !!kt });
      if (r) await hent();
    } finally { settOpptatt(""); }
  };
  const fjern = async (fag: string) => { if (await kjor("fjernSignatur", { fag })) await hent(); };
  const rapport = async () => {
    const sti = await window.vidde.velgLagre([{ name: "HTML", extensions: ["html"] }], t("Signaturer") + ".html");
    if (!sti) return;
    const r = await motor("signaturrapport", { sti });
    if (r) await window.vidde.aapneSti(sti);
  };
  return (
    <div className="va-dialog-bak" onMouseDown={(e) => { if (e.target === e.currentTarget) lukk(); }}>
      <div className="va-dialog va-signering" style={{ width: 900, maxHeight: "88vh", overflow: "auto" }}>
        <h3>{t("Signering")}</h3>
        <p className="va-kval-intro">{t("Den ansvarlige signerer beregningene og kontrollene. Er bedriften oppgitt, står bedriften som ansvarlig, og personen som signerte vises. Endres modellen slik at resultatet blir et annet, merkes signaturen «endret etter signering».")}</p>
        <div className="va-signering-hvem">
          <label>{t("Signeres av")}<input value={hvem.navn} disabled={!!kt} onChange={(e) => settHvem({ ...hvem, navn: e.target.value })} /></label>
          <label>{t("Rolle")}<input list="va-signering-roller" value={hvem.rolle} onChange={(e) => settHvem({ ...hvem, rolle: e.target.value })} /></label>
          <datalist id="va-signering-roller">{ROLLER.map((r) => <option key={r} value={r} />)}</datalist>
          <label>{t("Bedrift")}<input value={hvem.bedrift} disabled={!!kt} onChange={(e) => settHvem({ ...hvem, bedrift: e.target.value })} /></label>
          <label>{t("Organisasjonsnummer")}<input value={hvem.orgnr} disabled={!!kt} onChange={(e) => settHvem({ ...hvem, orgnr: e.target.value })} /></label>
          <label className="bred">{t("Kommentar")}<input value={hvem.kommentar} onChange={(e) => settHvem({ ...hvem, kommentar: e.target.value })} /></label>
        </div>
        {!kt && <p className="va-konto-melding">{t("Du er ikke innlogget. Signaturen blir merket «ikke verifisert konto».")}</p>}
        {feil && <p className="va-konto-feil">{feil}</p>}
        <table className="va-tabell">
          <thead><tr><th>{t("Fag")}</th><th>{t("Status")}</th><th>{t("Signert av")}</th><th>{t("Ansvarlig")}</th><th>{t("Dato")}</th><th></th></tr></thead>
          <tbody>{(rader || []).map((r) => {
            const [st, farge] = STATUS[r.status];
            const s = r.signatur;
            return (
              <tr key={r.fag}>
                <td>{t(r.navn)}</td>
                <td style={{ color: farge, fontWeight: 600 }}>{t(st)}{s && s.verifisert !== "ja" ? ` · ${t("ikke verifisert konto")}` : ""}</td>
                <td>{s ? `${s.navn}${s.rolle ? ` (${s.rolle})` : ""}` : "–"}</td>
                <td>{r.ansvarlig || "–"}</td>
                <td>{s?.dato || "–"}</td>
                <td style={{ whiteSpace: "nowrap" }}>
                  <button className="va-primar" disabled={!!opptatt} onClick={() => void signer(r.fag)}>{opptatt === r.fag ? t("Beregner …") : r.status === "usignert" ? t("Signer") : t("Signer på nytt")}</button>
                  {s && <button onClick={() => void fjern(r.fag)}>{t("Fjern")}</button>}
                </td>
              </tr>);
          })}</tbody>
        </table>
        {!rader && !feil && <p>{t("Beregner …")}</p>}
        <div className="va-dialog-knapper">
          <button onClick={() => void rapport()}>{t("Lagre rapport")}</button>
          <button className="va-primar" onClick={lukk}>{t("Lukk")}</button>
        </div>
      </div>
    </div>
  );
}
