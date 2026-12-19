// ViddeArch – veilederen i skjermbildet: rolige hint om det som mangler for riktige tegninger, IFC og kalkyle.
// Reglene ligger i motoren (veileder.py). Hvert hint kan vise delene det gjelder og rette det med én knapp.
import { useState } from "react";
import { t, finnes } from "./i18n";

export type Hint = { id: string; alvor: "viktig" | "anbefalt" | "info"; tekst: string; hvorfor: string; ids: string[]; antall: number; handling: string | null; knapp: string | null; args: any };

const IKON: Record<string, string> = { viktig: "M12 3l9 16H3z M12 10v4 M12 17v.5", anbefalt: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 8v5 M12 16v.5", info: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 11v5 M12 8v.5" };

/** Oversetter hint med tall eller navn i (f.eks. «5 veggtyper mangler U-verdi»). */
function tekstAv(s: string) {
  const u = s.match(/^(\d+) veggtyper mangler U-verdi$/);
  if (u) return t("{0} veggtyper mangler U-verdi", u[1]);
  const mt = s.match(/^(\d+) materialer bruker typiske verdier$/);
  if (mt) return t("{0} materialer bruker typiske verdier", mt[1]);
  const k = s.match(/^(.+): ingen rom$/);
  if (k) return t("{0}: ingen rom", k[1]);
  const g = s.match(/^Bygget står (.+) m fra eiendomsgrensen \(krav (.+) m\)$/);
  if (g) return t("Bygget står {0} m fra eiendomsgrensen (krav {1} m)", g[1], g[2]);
  // regelkontroll: tall byttes ut med {0}, {1} … og teksten slås opp; ellers bare det første tallet (antallet)
  const forste = s.match(/^(\d+) /);
  if (forste && finnes(s.replace(/^\d+/, "{0}"))) return t(s.replace(/^\d+/, "{0}"), forste[1]);
  const mal = s.replace(/\d+/g, "#");
  {
    const tall = s.match(/\d+/g) || []; let i = 0; const nokkel = mal.replace(/#/g, () => `{${i++}}`);
    if (tall.length && (finnes(nokkel) || /^(Opptrinnet|Inntrinnet|2 × opptrinn|Trappen er|Rekkverket er|Rekkverket på|# dører|# oppholdsrom|# soverom|Grenseverdi fra)/.test(s))) return t(nokkel, ...tall);
  }
  const sg = s.match(/^Endret etter signering: (.+)$/);
  if (sg) return t("Endret etter signering: {0}", sg[1].split(", ").map((x) => t(x)).join(", "));
  const p = s.match(/^Prosjektinformasjon mangler: (.+)$/);
  if (p) return t("Prosjektinformasjon mangler: {0}", p[1].split(", ").map((x) => t(x)).join(", "));
  return t(s);
}

export function Veileder({ hint, vis, gjor, skjult, settSkjult }: { hint: Hint[]; vis: (ids: string[]) => void; gjor: (h: Hint) => Promise<void>; skjult: Set<string>; settSkjult: (s: Set<string>) => void }) {
  const [opptatt, settOpptatt] = useState("");
  const synlige = hint.filter((h) => !skjult.has(h.id));
  if (!synlige.length) return (
    <div className="va-veileder-tom">
      <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" strokeWidth="1.6"><path d="M5 12l4 4 10-10" /></svg>
      <b>{t("Alt ser riktig ut")}</b><span>{t("Veilederen sjekker modellen fortløpende mens du tegner.")}</span>
    </div>
  );
  return (
    <div className="va-veileder">
      {synlige.map((h) => (
        <div key={h.id} className={`va-vhint va-vhint-${h.alvor}`}>
          <svg className="va-vhint-ikon" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8"><path d={IKON[h.alvor]} /></svg>
          <div className="va-vhint-innhold">
            <b>{tekstAv(h.tekst)}{h.antall > 1 ? ` (${h.antall})` : ""}</b>
            <span>{tekstAv(h.hvorfor)}</span>
            <div className="va-vhint-knapper">
              {h.ids.length > 0 && <button onClick={() => vis(h.ids)}>{t("Vis")}</button>}
              {h.handling && h.knapp && <button className="hoved" disabled={opptatt === h.id} onClick={async () => { settOpptatt(h.id); try { await gjor(h); } finally { settOpptatt(""); } }}>{t(h.knapp)}</button>}
              <button className="va-vhint-skjul" title={t("Skjul dette hintet i denne økten")} onClick={() => settSkjult(new Set([...skjult, h.id]))}>{t("Ikke nå")}</button>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
