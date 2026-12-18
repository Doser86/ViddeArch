// ViddeArch – Bygningsmaterialer (som ArchiCADs Alternativer > Elementattributter > Bygningsmaterialer).
// Liste til venstre (sorterbar på navn eller prioritet), egenskaper til høyre. Endringer gjelder alle deler som bruker materialet.
import { useEffect, useMemo, useState } from "react";
import { t } from "./i18n";

type Motor = (c: string, a?: unknown) => Promise<any>;

const KATEGORIER: [string, string][] = [
  ["concrete", "Betong"], ["masonry", "Mur"], ["plaster", "Puss"], ["wood", "Tre"], ["gypsum", "Gips og plater"], ["mineral", "Mineralplater"],
  ["insulation", "Isolasjon"], ["membrane", "Sperresjikt"], ["ceramic", "Keramikk og stein"], ["aggregate", "Masser"], ["steel", "Stål"],
  ["glass", "Glass"], ["air", "Luft"], ["finish", "Overflate"], ["vegetation", "Vegetasjon"], ["soil", "Jord og vekstmedium"], ["plastic", "Plast"],
];
const ENHET: Record<string, string> = { m2: "m²", m3: "m³", lm: "lm", kg: "kg", stk: "stk" };
const farge = (f?: number[] | null) => (f ? `rgb(${f.map((x) => Math.round(x * 255)).join(",")})` : "#ccc");
const tall = (v: any) => (v === "" || v === null || v === undefined ? null : Number(String(v).replace(",", ".")));

export function Bygningsmaterialer({ motor, kjor, lukk }: { motor: Motor; kjor: Motor; lukk: () => void }) {
  const [liste, settListe] = useState<any[]>([]);
  const [valgt, settValgt] = useState<string>("");
  const [sok, settSok] = useState("");
  const [sorter, settSorter] = useState<"navn" | "prioritet">("navn");
  const [bareBrukt, settBareBrukt] = useState(false);
  const [v, settV] = useState<any>(null);
  const [melding, settMelding] = useState("");
  const [fylltyper, settFylltyper] = useState<string[]>([]);
  useEffect(() => { motor("fylltyper").then((r: any) => settFylltyper((r?.typer || []).map((x: any) => x.navn))).catch(() => {}); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const hent = () => motor("materialer").then((r) => { settListe(r.materialer); if (!valgt && r.materialer.length) velg(r.materialer[0]); });
  useEffect(() => { hent(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const velg = (m: any) => { settValgt(m.navn); settV({ ...m, ramme: m.ramme ? { ...m.ramme } : null }); settMelding(""); };
  const vist = useMemo(() => {
    const s = sok.trim().toLowerCase();
    const l = liste.filter((m) => (!bareBrukt || m.brukt) && (!s || `${m.navn} ${m.id} ${m.beskrivelse}`.toLowerCase().includes(s)));
    return sorter === "navn" ? l : [...l].sort((a, b) => (b.prioritet ?? 0) - (a.prioritet ?? 0));
  }, [liste, sok, sorter, bareBrukt]);
  const sett = (k: string, x: any) => settV({ ...v, [k]: x });
  const settR = (k: string, x: any) => settV({ ...v, ramme: { ...(v.ramme || {}), [k]: x } });
  const lagre = async () => {
    const felt: any = {
      id: v.id, kategori: v.kategori, beskrivelse: v.beskrivelse, produsent: v.produsent, prioritet: Math.max(0, Math.min(999, Number(v.prioritet) || 0)),
      kollisjon: !!v.kollisjon, lambda: tall(v.lambda), tetthet: tall(v.tetthet), varmekapasitet: tall(v.varmekapasitet), enhet: v.enhet,
      fylltype: v.fylltype || "", ...(v.nyFarge ? { farge: v.nyFarge } : {}),
    };
    if (v.ramme) felt.ramme = { ...v.ramme, b: tall(v.ramme.b), h: tall(v.ramme.h), cc: tall(v.ramme.cc), svill: Number(v.ramme.svill) || 0 };
    const r = await kjor("settMaterialegenskaper", { navn: v.navn, felt });
    if (r) { settMelding(t("Lagret. Alle deler med dette materialet er oppdatert.")); hent(); }
  };
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog va-bmat" onClick={(e) => e.stopPropagation()}>
        <h3>{t("Bygningsmaterialer")}</h3>
        <div className="va-bmat-hoved">
          <div className="va-bmat-liste">
            <input placeholder={t("Søk navn, ID eller beskrivelse")} value={sok} onChange={(e) => settSok(e.target.value)} />
            <div className="va-bmat-valg">
              <label><input type="checkbox" checked={bareBrukt} onChange={(e) => settBareBrukt(e.target.checked)} /> {t("Bare brukt i prosjektet")}</label>
            </div>
            <div className="va-bmat-hode">
              <button className={sorter === "navn" ? "på" : ""} onClick={() => settSorter("navn")}>{t("Navn")}</button>
              <button className={sorter === "prioritet" ? "på" : ""} onClick={() => settSorter("prioritet")}>{t("Prioritet")}</button>
            </div>
            <div className="va-bmat-rader">
              {vist.map((m) => (
                <button key={m.navn} className={`va-bmat-rad ${valgt === m.navn ? "på" : ""}`} onClick={() => velg(m)}>
                  <span className="va-bmat-prøve" style={{ background: farge(m.farge) }} />
                  <span className="va-bmat-navn">{m.navn}{m.brukt ? <em> · {m.brukt}</em> : null}</span>
                  <span className="va-bmat-pri">{m.prioritet}</span>
                </button>
              ))}
            </div>
          </div>
          {v && <div className="va-bmat-egenskaper">
            <h4>{v.navn}</h4>
            <div className="va-to-kol">
              <label>ID<input value={v.id || ""} onChange={(e) => sett("id", e.target.value)} /></label>
              <label>{t("Kategori")}<select value={v.kategori || ""} onChange={(e) => sett("kategori", e.target.value)}>
                {KATEGORIER.map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}</select></label>
              <label>{t("Produsent")}<input value={v.produsent || ""} onChange={(e) => sett("produsent", e.target.value)} /></label>
              <label>{t("Beskrivelse")}<input value={v.beskrivelse || ""} onChange={(e) => sett("beskrivelse", e.target.value)} /></label>
              <label title={t("Mønsteret sjiktet får i snitt og plan. «Etter kategori» bruker standardmønsteret for materialtypen.")}>{t("Fylltype")}<select value={v.fylltype || ""} onChange={(e) => sett("fylltype", e.target.value)}>
                <option value="">{t("Etter kategori")}</option>{fylltyper.map((n) => <option key={n} value={n}>{t(n)}</option>)}</select></label>
              <label>{t("Farge")}<input type="color" value={v.nyFarge || (v.farge ? "#" + v.farge.map((x: number) => Math.round(x * 255).toString(16).padStart(2, "0")).join("") : "#cccccc")} onChange={(e) => sett("nyFarge", e.target.value)} /></label>
            </div>
            <h4>{t("Struktur og skjæring")}</h4>
            <div className="va-to-kol">
              <label>{t("Skjæringsprioritet (0–999)")}
                <span className="va-bmat-pri-rad"><input type="range" min={0} max={999} value={v.prioritet ?? 500} onChange={(e) => sett("prioritet", e.target.value)} />
                  <input type="number" min={0} max={999} value={v.prioritet ?? 500} onChange={(e) => sett("prioritet", e.target.value)} /></span></label>
              <label className="va-hake"><input type="checkbox" checked={!!v.kollisjon} onChange={(e) => sett("kollisjon", e.target.checked)} /> {t("Tas med i kollisjonskontroll")}</label>
            </div>
            <h4>{t("Fysiske egenskaper")}</h4>
            <div className="va-tre-kol">
              <label>{t("Varmekonduktivitet λ (W/mK)")}<input value={v.lambda ?? ""} onChange={(e) => sett("lambda", e.target.value)} /></label>
              <label>{t("Densitet (kg/m³)")}<input value={v.tetthet ?? ""} onChange={(e) => sett("tetthet", e.target.value)} /></label>
              <label>{t("Varmekapasitet (J/kgK)")}<input value={v.varmekapasitet ?? ""} onChange={(e) => sett("varmekapasitet", e.target.value)} /></label>
            </div>
            {v.kilde && <p className="va-tom">{t("Kilde")}: {v.kilde}</p>}
            <h4>{t("Kalkyle")}</h4>
            <div className="va-to-kol">
              <label>{t("Mengdeenhet")}<select value={v.enhet || "m2"} onChange={(e) => sett("enhet", e.target.value)}>
                {Object.entries(ENHET).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
              <label className="va-hake"><input type="checkbox" checked={!!v.ramme} onChange={(e) => sett("ramme", e.target.checked ? { virke: "Konstruksjonsvirke C24", b: 0.048, h: 0.198, cc: 0.6, fyll: "Mineralull 37", svill: 2 } : null)} /> {t("Rammeverk (stendere/lekter med fyll imellom)")}</label>
            </div>
            {v.ramme && <div className="va-tre-kol">
              <label>{t("Virke/profil")}<input value={v.ramme.virke || ""} onChange={(e) => settR("virke", e.target.value)} /></label>
              <label>{t("Bredde (m)")}<input value={v.ramme.b ?? ""} onChange={(e) => settR("b", e.target.value)} /></label>
              <label>{t("Høyde (m)")}<input value={v.ramme.h ?? ""} onChange={(e) => settR("h", e.target.value)} /></label>
              <label>{t("Senteravstand c/c (m)")}<input value={v.ramme.cc ?? ""} onChange={(e) => settR("cc", e.target.value)} /></label>
              <label>{t("Fyll imellom")}<select value={v.ramme.fyll || ""} onChange={(e) => settR("fyll", e.target.value)}>
                {liste.filter((m) => !m.ramme).map((m) => <option key={m.navn} value={m.navn}>{m.navn}</option>)}</select></label>
              <label>{t("Sviller (stk, vegg)")}<input type="number" min={0} max={4} value={v.ramme.svill ?? 0} onChange={(e) => settR("svill", e.target.value)} /></label>
            </div>}
            {melding && <p className="va-ok">{melding}</p>}
          </div>}
        </div>
        <div className="va-dialog-knapper"><button onClick={lukk}>{t("Lukk")}</button><button className="hoved" onClick={lagre} disabled={!v}>{t("Lagre materialet")}</button></div>
      </div>
    </div>
  );
}

/** Materialmengder for kalkylen: totaler per materiale, inkludert løpemeter virke og fyll fra rammeverk. */
export function Materialmengder({ motor }: { motor: Motor }) {
  const [d, settD] = useState<any>(null);
  useEffect(() => { motor("materialliste").then(settD).catch(() => settD({ totaler: [], rader: [] })); }, [motor]);
  if (!d) return null;
  if (!d.totaler.length) return <p className="va-tom va-sentrert">{t("Ingen deler med materialer ennå.")}</p>;
  const f = (x: number, n = 2) => (x ? x.toLocaleString("nb-NO", { maximumFractionDigits: n, minimumFractionDigits: n }) : "");
  return (
    <table className="va-tabell">
      <thead><tr><th>{t("Materiale")}</th><th>ID</th><th>{t("Areal m²")}</th><th>{t("Volum m³")}</th><th>{t("Lengde lm")}</th><th>{t("Vekt kg")}</th><th>{t("Deler")}</th></tr></thead>
      <tbody>{d.totaler.map((r: any) => <tr key={r.materiale}><td>{r.materiale}</td><td>{r.id}</td><td>{f(r.areal)}</td><td>{f(r.volum, 3)}</td><td>{f(r.lengde, 1)}</td><td>{f(r.vekt, 0)}</td><td>{r.deler}</td></tr>)}</tbody>
    </table>
  );
}
