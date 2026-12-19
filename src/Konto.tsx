// ViddeArch – konto i skjermbildet: innlogging med MTN-reg-kontoen (portalbruker eller egen ViddeArch-konto), ny konto med
// prøveperiode, betaling per måned eller år, og kontovinduet. Lisensen kontrolleres i electron/konto.cjs.
import { useState } from "react";
import { t } from "./i18n";

export type Konto = { brukerId: string; navn: string; epost: string; rolle: string; bedrift: string; orgnr: string; kundeId: string;
  plan: string; proveTil: string | null; gyldigTil: string; utstedt: string };
export type KontoStatus = { status: "ingen" | "midlertidig" | "gyldig" | "utlopt" | "betaling"; konto?: Konto; paakrevd: boolean };

const k = () => (window.vidde as any).konto;
const dato = (s?: string | null) => (s ? new Date(s).toLocaleDateString() : "–");
const PLAN: Record<string, string> = { portal: "Med i portalpakken", prove: "Prøveperiode", maned: "Betaling per måned", aar: "Betaling per år", gratis: "Gratis bruker", stengt: "Stengt" };

function Betaling({ ferdig }: { ferdig: (s: KontoStatus) => void }) {
  const [melding, settMelding] = useState("");
  const betal = async (plan: string) => {
    const r = await k().betal(plan);
    settMelding(r.feil ? t(r.feil) : t("Betalingen åpnes i nettleseren. Kom tilbake hit når den er fullført."));
  };
  return (
    <div className="va-konto-betal">
      <div className="va-konto-knapper">
        <button className="va-primar" onClick={() => void betal("maned")}>{t("Betal per måned")}</button>
        <button className="va-primar" onClick={() => void betal("aar")}>{t("Betal per år")}</button>
        <button onClick={async () => ferdig(await k().forny(true))}>{t("Jeg har betalt – sjekk igjen")}</button>
      </div>
      {melding && <p className="va-konto-melding">{melding}</p>}
    </div>
  );
}

export function KontoStart({ status, ferdig }: { status: KontoStatus; ferdig: (s: KontoStatus) => void }) {
  const [fane, settFane] = useState<"inn" | "ny">("inn");
  const [v, settV] = useState({ navn: "", epost: status.konto?.epost || "", passord: "", bedrift: "", orgnr: "" });
  const [feil, settFeil] = useState("");
  const [opptatt, settOpptatt] = useState(false);
  const sett = (n: string) => (e: React.ChangeEvent<HTMLInputElement>) => settV({ ...v, [n]: e.target.value });
  const gjor = async (f: () => Promise<any>) => {
    settOpptatt(true); settFeil("");
    try { const r = await f(); if (r.feil) settFeil(t(r.feil)); else ferdig(r); } finally { settOpptatt(false); }
  };
  const loggInn = () => gjor(() => k().logginn(v.epost.trim(), v.passord));
  const lag = () => {
    if (!v.navn.trim() || !v.epost.includes("@") || v.passord.length < 8) { settFeil(t("Fyll inn navn, e-post og et passord på minst 8 tegn.")); return; }
    void gjor(() => k().lag({ ...v, epost: v.epost.trim() }));
  };
  if (status.status === "betaling") return (
    <div className="va-konto-bak"><div className="va-konto">
      <h2>{t("Prøveperioden er over")}</h2>
      <p>{t("Velg om du vil betale per måned eller per år for å fortsette å bruke ViddeArch. Betalingen skjer hos Stripe.")}</p>
      <Betaling ferdig={ferdig} />
      <button className="va-konto-lenke" onClick={async () => ferdig(await k().loggut())}>{t("Logg ut")}</button>
    </div></div>
  );
  return (
    <div className="va-konto-bak"><div className="va-konto">
      <h2>ViddeArch</h2>
      {status.status === "utlopt" && <p className="va-konto-melding">{t("Programmet har vært uten nett i mer enn 7 dager. Logg inn på nytt med nett for å fortsette.")}</p>}
      <div className="va-konto-faner">
        <button className={fane === "inn" ? "aktiv" : ""} onClick={() => settFane("inn")}>{t("Logg inn")}</button>
        <button className={fane === "ny" ? "aktiv" : ""} onClick={() => settFane("ny")}>{t("Lag konto")}</button>
      </div>
      {fane === "inn" ? (
        <form onSubmit={(e) => { e.preventDefault(); void loggInn(); }}>
          <p>{t("Har bedriften MTN-reg-portalen, logger du inn med portalbrukeren din. ViddeArch er da med i portalpakken.")}</p>
          <label>{t("E-post")}<input type="email" autoComplete="username" value={v.epost} onChange={sett("epost")} autoFocus /></label>
          <label>{t("Passord")}<input type="password" autoComplete="current-password" value={v.passord} onChange={sett("passord")} /></label>
          <button className="va-primar" type="submit" disabled={opptatt}>{t("Logg inn")}</button>
          <button type="button" className="va-konto-lenke" onClick={async () => { const r = await k().glemt(v.epost.trim()); settFeil(r.feil ? t(r.feil) : t("Har du en konto, får du en e-post med lenke for nytt passord.")); }}>{t("Glemt passordet?")}</button>
        </form>
      ) : (
        <form onSubmit={(e) => { e.preventDefault(); lag(); }}>
          <p>{t("Du får 14 dagers gratis prøveperiode. Etterpå velger du betaling per måned eller per år.")}</p>
          <label>{t("Navn")}<input value={v.navn} onChange={sett("navn")} autoFocus /></label>
          <label>{t("E-post")}<input type="email" autoComplete="username" value={v.epost} onChange={sett("epost")} /></label>
          <label>{t("Passord")}<input type="password" autoComplete="new-password" value={v.passord} onChange={sett("passord")} /></label>
          <label>{t("Bedrift")}<input value={v.bedrift} onChange={sett("bedrift")} /></label>
          <label>{t("Organisasjonsnummer")}<input inputMode="numeric" value={v.orgnr} onChange={sett("orgnr")} /></label>
          <p className="va-konto-smaa">{t("Registrerer du en bedrift, er det bedriften som står ansvarlig for det som signeres i programmet.")}</p>
          <button className="va-primar" type="submit" disabled={opptatt}>{t("Lag konto")}</button>
        </form>
      )}
      {feil && <p className="va-konto-feil">{feil}</p>}
      {!status.paakrevd && <button className="va-konto-lenke" onClick={async () => ferdig(await k().midlertidig())}>{t("Fortsett uten konto (inntil kontoene er satt i drift)")}</button>}
    </div></div>
  );
}

export function KontoDialog({ status, endret, lukk }: { status: KontoStatus; endret: (s: KontoStatus) => void; lukk: () => void }) {
  const kt = status.konto;
  return (
    <div className="va-dialog-bak" onMouseDown={(e) => { if (e.target === e.currentTarget) lukk(); }}>
      <div className="va-dialog" style={{ width: 460 }}>
        <h3>{t("Konto")}</h3>
        {kt ? (
          <table className="va-konto-tabell"><tbody>
            <tr><th>{t("Navn")}</th><td>{kt.navn}</td></tr>
            <tr><th>{t("E-post")}</th><td>{kt.epost}</td></tr>
            <tr><th>{t("Bedrift")}</th><td>{kt.bedrift || "–"}{kt.orgnr ? ` (${kt.orgnr})` : ""}</td></tr>
            <tr><th>{t("Abonnement")}</th><td>{t(PLAN[kt.plan] || kt.plan)}{kt.plan === "prove" && kt.proveTil ? ` – ${t("til")} ${dato(kt.proveTil)}` : ""}</td></tr>
            <tr><th>{t("Virker uten nett til")}</th><td>{dato(kt.gyldigTil)}</td></tr>
          </tbody></table>
        ) : <p>{t("Du bruker programmet uten konto. Signaturer blir merket «ikke verifisert konto».")}</p>}
        {kt?.plan === "prove" && <Betaling ferdig={endret} />}
        <div className="va-dialog-knapper">
          {kt && <button onClick={async () => endret(await k().forny(true))}>{t("Oppdater")}</button>}
          <button onClick={async () => endret(await k().loggut())}>{kt ? t("Logg ut") : t("Logg inn")}</button>
          <button className="va-primar" onClick={lukk}>{t("Lukk")}</button>
        </div>
      </div>
    </div>
  );
}
