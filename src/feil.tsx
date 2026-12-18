// ViddeArch – feilvisning. Forventede meldinger sier alltid hva som er årsaken og hva du gjør (på alle språk).
// Uventede feil (som ikke skal skje) viser hva som skjedde og en knapp for å sende feilrapport med skjermbilde.
import { useState } from "react";
import { t } from "./i18n";

export type FeilInfo = { melding: string; art?: string; spor?: string; cmd?: string; type?: string } | null;

/** Mønster i meldingen -> [årsak, hva du gjør]. Tekstene oversettes med t(). */
const FIKS: [RegExp, string, string][] = [
  [/ikke inne i et lukket rom|ikke inne i et rom/i, "Det er en åpning i veggene rundt punktet, eller punktet ligger utenfor bygget.", "Lukk veggene rundt rommet (bruk sporing for å treffe hjørnene), eller tegn rommet med Rektangel eller Polygon i infoboksen."],
  [/Fant ingen vegger/i, "Det finnes ingen vegger i denne etasjen å finne rommet fra.", "Tegn veggene først, eller tegn rommet med Rektangel eller Polygon."],
  [/allerede et rom her/i, "To rom på samme sted gir dobbelt areal i lister, IFC og kalkyle.", "Velg rommet som finnes og endre navn, nummer eller kategori i Egenskaper."],
  [/Romnummer .* i bruk/i, "Romnummer må være unike i etasjen.", "Velg et annet nummer, eller la feltet stå tomt for neste ledige."],
  [/for kort/i, "Start- og sluttpunktet ligger (nesten) på samme sted.", "Klikk et sluttpunkt lenger unna, eller skriv lengden i lengdefeltet."],
  [/ugyldig omriss/i, "Omrisset krysser seg selv eller er for lite.", "Tegn hjørnene i rekkefølge rundt flaten uten at kantene krysser hverandre."],
  [/Ingen modell er åpen/i, "Det er ikke åpnet eller laget noe prosjekt ennå.", "Velg Fil → Nytt prosjekt eller Fil → Åpne."],
  [/DWG/i, "DWG kommer med vår egen DWG-skriver og -leser.", "Bruk DXF – det åpnes i alle CAD-programmer."],
  [/Binær DXF/i, "Fila er lagret som binær DXF.", "Lagre fila som ASCII-DXF i programmet den kom fra, og prøv igjen."],
  [/typen finnes ikke/i, "Typen er slettet eller finnes ikke lenger.", "Velg en annen type i infoboksen."],
  [/Delen finnes ikke lenger/i, "Delen er slettet, eller angre/gjør om har fjernet den.", "Klikk i tegneflaten for å oppdatere valget, og prøv igjen."],
  [/Ukjent dimensjon/i, "Dimensjonen finnes ikke i profiltabellen, eller er skrevet feil.", "Velg en dimensjon fra listen, eller skriv egen størrelse som bredde×høyde i mm (f.eks. 300×500)."],
  [/høyde over 0/i, "Høyden er 0 eller negativ.", "Skriv en høyde i mm, eller la feltet stå tomt for etasjehøyden."],
  [/krysser hverandre|tre ulike hjørner|arealet er for lite/i, "Omrisset krysser seg selv, har for få hjørner eller er for lite.", "Tegn hjørnene i rekkefølge rundt flaten uten at kantene krysser hverandre."],
  [/Ukjent materiale/i, "Materialet finnes ikke i prosjektet eller biblioteket.", "Velg et materiale fra listen i Bygningsmaterialer."],
  [/stopp|Tegnemotoren/i, "Tegnemotoren har stoppet.", "Lagre arbeidet hvis du kan, og start programmet på nytt."],
];

/** Meldinger med variable deler: mønster -> mal med {0}, {1} (malene oversettes med t()). */
const DYN: [RegExp, string][] = [
  [/^(.+) trenger minst tre ulike hjørner$/, "{0} trenger minst tre ulike hjørner"],
  [/^(.+) har kanter som krysser hverandre$/, "{0} har kanter som krysser hverandre"],
  [/^(.+): arealet er for lite$/, "{0}: arealet er for lite"],
  [/^Ukjent dimensjon «(.+)» for (.+)$/, "Ukjent dimensjon «{0}» for {1}"],
  [/^Det ligger allerede et rom her \((.+)\)\..*$/, "Det ligger allerede et rom her ({0}). Velg det og endre det i stedet."],
  [/^Romnummer (.+) er allerede i bruk i etasjen$/, "Romnummer {0} er allerede i bruk i etasjen"],
  [/^Bruksenhetsnummeret (.+) er allerede brukt$/, "Bruksenhetsnummeret {0} er allerede brukt"],
  [/^(.+) er låst\. Lås den opp først \(Rediger → Lås opp\)\.$/, "{0} er låst. Lås den opp først (Rediger → Lås opp)."],
  [/^Egenskapen «(.+)» finnes to ganger i gruppen «(.+)»$/, "Egenskapen «{0}» finnes to ganger i gruppen «{1}»"],
  [/^Egenskapen «(.+)» er en liste og trenger minst ett valg$/, "Egenskapen «{0}» er en liste og trenger minst ett valg"],
  [/^«(.+)» må være et tall$/, "«{0}» må være et tall"],
  [/^«(.+)» er ikke et av valgene for «(.+)»$/, "«{0}» er ikke et av valgene for «{1}»"],
  [/^Fant ikke profilen «(.+)»$/, "Fant ikke profilen «{0}»"],
  [/^Formelen bruker «(.+)», som ikke finnes for denne delen$/, "Formelen bruker «{0}», som ikke finnes for denne delen"],
  [/^«(.+)» er ikke et tall og kan ikke brukes i formelen$/, "«{0}» er ikke et tall og kan ikke brukes i formelen"],
  [/^«(.+)» regnes ut av formelen og kan ikke skrives inn$/, "«{0}» regnes ut av formelen og kan ikke skrives inn"],
  [/^Egenskapen «(.+)» er en formel og trenger et uttrykk, f\.eks\. \{arealNetto\} \* 1,1$/, "Egenskapen «{0}» er en formel og trenger et uttrykk, f.eks. {arealNetto} * 1,1"],
  [/^Formelen for «(.+?)»: (.+)$/, "Formelen for «{0}»: {1}"],
  [/^Tekststilen «(.+)» finnes to ganger$/, "Tekststilen «{0}» finnes to ganger"],
  [/^Linjetypen «(.+)» finnes allerede$/, "Linjetypen «{0}» finnes allerede"],
  [/^Fylltypen «(.+)» finnes allerede$/, "Fylltypen «{0}» finnes allerede"],
  [/^Masterarket «(.+)» finnes to ganger$/, "Masterarket «{0}» finnes to ganger"],
  [/^Settet «(.+)» finnes to ganger$/, "Settet «{0}» finnes to ganger"],
  [/^Alternativet «(.+)» finnes to ganger i settet$/, "Alternativet «{0}» finnes to ganger i settet"],
  [/^Alternativet «(.+)» har deler\. Flytt delene til hovedmodellen eller slett dem først\.$/, "Alternativet «{0}» har deler. Flytt delene til hovedmodellen eller slett dem først."],
];

function oversett(m: string) {
  const hel = t(m);
  if (hel !== m) return hel;
  for (const [re, mal] of DYN) {
    const x = m.match(re);
    if (x) return t(mal, ...x.slice(1).map((d) => t(d)));
  }
  // meldinger med tall: tallene byttes med {0}, {1} … og teksten slås opp
  const tall = m.match(/\d+(?:[.,]\d+)?/g);
  if (tall) { let i = 0; const nokkel = m.replace(/\d+(?:[.,]\d+)?/g, () => `{${i++}}`); const o = t(nokkel, ...tall); if (o !== nokkel.replace(/\{(\d+)\}/g, (_, k) => tall[+k])) return o; }
  return m;
}

export function feilTekst(m: string) {
  // oversett hele meldingen, eller mønsteret med de variable delene
  const tekst = oversett(m);
  const f = FIKS.find(([re]) => re.test(m));
  return { tekst, aarsak: f ? t(f[1]) : "", fiks: f ? t(f[2]) : "" };
}

export function Feilboks({ info, lukk }: { info: FeilInfo; lukk: () => void }) {
  const [sender, settSender] = useState<"" | "lager" | "klar" | "sendt" | "nettleser" | "feil">("");
  const [beskrivelse, settBeskrivelse] = useState("");
  const [rapport, settRapport] = useState<any>(null);
  if (!info) return null;
  const uventet = info.art === "uventet";
  const { tekst, aarsak, fiks } = feilTekst(info.melding);
  const lag = async () => {
    settSender("lager");
    try {
      const r = await (window as any).vidde.feilrapportLag({ feil: info.melding, kommando: info.cmd || "", type: info.type || "", spor: info.spor || "",
        modell: (window as any).__vaModellInfo?.() || "" });
      settRapport(r); settSender("klar");
    } catch { settSender("feil"); }
  };
  const send = async () => {
    try { const r = await (window as any).vidde.feilrapportSend({ mappe: rapport.mappe, rapport: rapport.rapport, beskrivelse }); settSender(r.sendt ? "sendt" : "nettleser"); }
    catch { settSender("feil"); }
  };
  if (!uventet) {
    return (
      <div className="va-feil va-feil-rik" role="alert">
        <div className="va-feil-tekst"><b>{tekst}</b>
          {aarsak && <span><em>{t("Årsak")}:</em> {aarsak}</span>}
          {fiks && <span><em>{t("Slik løser du det")}:</em> {fiks}</span>}
        </div>
        <button className="va-feil-lukk" onClick={lukk} title={t("Lukk")}>×</button>
      </div>
    );
  }
  return (
    <div className="va-dialog-bak">
      <div className="va-dialog va-feilrapport" role="alertdialog">
        <h3>{t("Noe gikk galt som ikke skal skje")}</h3>
        <p>{t("Arbeidet ditt er ikke borte. Lagre gjerne nå. Feilen er i programmet, ikke noe du har gjort feil.")}</p>
        <div className="va-feil-detalj"><b>{tekst}</b>{info.cmd && <span> · {t("Handling")}: {info.cmd}</span>}</div>
        {sender === "" && <p className="va-tom">{t("Send en feilrapport, så blir den rettet. Rapporten inneholder et skjermbilde, versjon, operativsystem og de siste handlingene – ikke selve modellen.")}</p>}
        {sender === "klar" && <>
          {rapport?.bilde && <img className="va-feil-bilde" src={`file://${rapport.bilde}`} alt="" />}
          <label>{t("Hva holdt du på med? (valgfritt)")}<textarea rows={3} value={beskrivelse} onChange={(e) => settBeskrivelse(e.target.value)} /></label>
        </>}
        {sender === "sendt" && <p className="va-ok">{t("Takk! Feilrapporten er sendt og blir behandlet.")}</p>}
        {sender === "nettleser" && <p className="va-ok">{t("Saken er fylt ut i nettleseren. Trykk «Create» der, og dra skjermbildet fra mappen som ble åpnet inn i saken.")}</p>}
        {sender === "feil" && <p className="va-advarsel">{t("Kunne ikke lage rapporten. Prøv igjen.")}</p>}
        <div className="va-dialog-knapper">
          <button onClick={lukk}>{t("Lukk")}</button>
          {sender === "" && <button className="hoved" onClick={lag}>{t("Lag feilrapport …")}</button>}
          {sender === "lager" && <button className="hoved" disabled>{t("Lager rapport …")}</button>}
          {sender === "klar" && <button className="hoved" onClick={send}>{t("Send feilrapport")}</button>}
        </div>
      </div>
    </div>
  );
}
