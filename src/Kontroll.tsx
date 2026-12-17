// ViddeArch – steg 5: kontroll. Referansemodeller, kollisjoner, BCF, IDS og sammenligning av revisjoner.
// Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import { useEffect, useState } from "react";
import { t, klasseNavn } from "./i18n";
import type { Tegneflate } from "./viewport";
import { NorskeKrav } from "./norsk";

type Motor = (c: string, a?: unknown) => Promise<any>;
type Fane = "kollisjon" | "norsk" | "tilgjengelighet" | "bcf" | "ids" | "revisjon";
const GRUPPER = [["alle", "Alle deler"], ["bygg", "Bygg"], ["baering", "Bærende"], ["elektro", "Elektro"], ["vvs", "VVS og ventilasjon"], ["inventar", "Inventar og sanitær"]];
const RØD = 0xef4444, GUL = 0xf59e0b, GRØNN = 0x22c55e, ORANSJE = 0xfb923c, BLÅ = 0x38bdf8;

export default function Kontroll({ motor, kjor, tf, status }: { motor: Motor; kjor?: Motor; tf: () => Tegneflate | null; status: any }) {
  const [fane, settFane] = useState<Fane>("kollisjon");
  const [refs, settRefs] = useState<any[]>([]);
  const [skjult, settSkjult] = useState<Set<string>>(new Set());
  const [opptatt, settOpptatt] = useState("");
  const [melding, settMelding] = useState("");
  // kollisjoner
  const [oppsett, settOppsett] = useState({ a: "bygg", b: "alle", modus: "kryss", toleranse: 10, avstand: 50 });
  const [kol, settKol] = useState<any[] | null>(null);
  const [aktiv, settAktiv] = useState<string | null>(null);
  // bcf
  const [bcf, settBcf] = useState<any[] | null>(null);
  // ids
  const [ids, settIds] = useState<any>(null);
  const [idsSti, settIdsSti] = useState("");
  // revisjon
  const [rev, settRev] = useState<any>(null);
  const [soner, settSoner] = useState<any[] | null>(null);
  const sjekkSoner = async () => { settOpptatt(t("Sjekker …")); try { const r = await motor("sjekkSoner"); settSoner(r.soner); const f: Record<string, number> = {}; for (const z of r.soner) for (const h of z.hinder) f[h.id] = RØD; tf()?.settFarger(Object.keys(f).length ? f : null, false); } catch (e) { settMelding(String((e as Error).message)); } settOpptatt(""); };

  useEffect(() => { motor("referanser").then((r) => settRefs(r.referanser)).catch(() => {}); }, [motor, status?.sti]);
  useEffect(() => () => { tf()?.settFarger(null); }, []);

  const kjorMed = async <T,>(tekst: string, fn: () => Promise<T>) => {
    settOpptatt(tekst); settMelding("");
    try { return await fn(); } catch (e) { settMelding(String((e as Error).message)); return null; } finally { settOpptatt(""); }
  };

  // ---------- referanser ----------
  const leggTilRef = async () => {
    const sti = await window.vidde.velgFil([{ name: "IFC", extensions: ["ifc"] }]); if (!sti) return;
    const r = await kjorMed(t("Laster referansemodellen …"), () => motor("leggTilReferanse", { sti }));
    if (r) { settRefs(r.referanser); settMelding(t("{0} deler lastet fra {1}", r.antall, r.navn)); }
  };
  const fjernRef = async (id: string) => { const r = await motor("fjernReferanse", { id }); tf()?.fjernRef(id); settRefs(r.referanser); };
  const byttSynlig = (id: string) => { const s = new Set(skjult); const synlig = s.has(id); synlig ? s.delete(id) : s.add(id); settSkjult(s); tf()?.settRefSynlig(id, synlig); };

  // ---------- kollisjoner ----------
  const kjorKollisjon = async () => {
    const r = await kjorMed(t("Leter etter kollisjoner …"), () => motor("kollisjoner", { a: oppsett.a, b: oppsett.b, modus: oppsett.modus, toleranse: oppsett.toleranse / 1000, avstand: oppsett.avstand / 1000 }));
    if (!r) return;
    settKol(r.kollisjoner); settAktiv(null);
    const farger: Record<string, number> = {};
    r.kollisjoner.forEach((c: any) => { farger[c.a] = RØD; farger[c.b] = GUL; });
    tf()?.settFarger(r.kollisjoner.length ? farger : null, false);
    settMelding(t("{0} kollisjoner ({1} mot {2} deler)", r.kollisjoner.length, r.antallA, r.antallB));
  };
  const visKollisjon = (c: any) => {
    settAktiv(c.id);
    const f = tf(); if (!f) return;
    f.settFarger({ [c.a]: RØD, [c.b]: GUL }, true);
    f.visPunkt(c.punkt, 4);
    f.settValgt([]);
  };
  const lagBcfAvKollisjoner = async () => {
    if (!kol?.length) return;
    const sti = await window.vidde.velgLagre([{ name: "BCF", extensions: ["bcf", "bcfzip"] }], `${status?.navn || "Prosjekt"} – ${t("kollisjoner")}.bcf`); if (!sti) return;
    const f = tf();
    const saker = kol.map((c) => {
      let bilde: string | undefined, kamera: any;
      if (f) { f.settFarger({ [c.a]: RØD, [c.b]: GUL }, true); f.visPunkt(c.punkt, 4); kamera = f.kameraInfo(); bilde = f.bilde(); }
      return { tittel: `${klasseNavn(c.aKlasse)} ${c.aNavn} / ${klasseNavn(c.bKlasse)} ${c.bNavn}`, beskrivelse: `${t("Kollisjon")} (${c.type}), ${t("dybde")} ${Math.round(c.dybde * 1000)} mm, ${c.etasje}`,
        ider: [c.a, c.b], punkt: c.punkt, kamera, bilde, type: "Clash", status: "Open" };
    });
    const r = await kjorMed(t("Lagrer BCF …"), () => motor("bcfUt", { sti: /\.bcf(zip)?$/i.test(sti) ? sti : sti + ".bcf", saker }));
    if (r) settMelding(t("{0} saker lagret i BCF", r.antall));
    if (aktiv) { const c = kol.find((x) => x.id === aktiv); if (c) visKollisjon(c); }
  };

  // ---------- BCF ----------
  const aapneBcf = async () => {
    const sti = await window.vidde.velgFil([{ name: "BCF", extensions: ["bcf", "bcfzip"] }]); if (!sti) return;
    const r = await kjorMed(t("Leser BCF …"), () => motor("bcfInn", { sti }));
    if (r) settBcf(r.saker);
  };
  const visSak = (s: any) => {
    const f = tf(); if (!f) return;
    const v = s.visninger[0]; if (!v) return;
    const ider = v.ider || [];
    f.settFarger(ider.length ? Object.fromEntries(ider.map((i: string) => [i, BLÅ])) : null, ider.length > 0);
    if (v.kamera) f.settKamera(v.kamera); else { const m = f.midtAv(ider); if (m) f.visPunkt(m); }
    f.settValgt(ider.filter((i: string) => !i.startsWith("ref:")));
  };

  // ---------- IDS ----------
  const aapneIds = async () => {
    const sti = await window.vidde.velgFil([{ name: "IDS", extensions: ["ids", "xml"] }]); if (!sti) return;
    settIdsSti(sti);
    const r = await kjorMed(t("Kontrollerer mot kravene …"), () => motor("ids", { sti }));
    if (r) { settIds(r); const feil = new Set<string>(r.spesifikasjoner.flatMap((s: any) => s.feilIder)); tf()?.settFarger(feil.size ? Object.fromEntries([...feil].map((i) => [i, RØD])) : null, feil.size > 0); }
  };
  const visSpek = (s: any) => { tf()?.settFarger(s.feilIder.length ? Object.fromEntries(s.feilIder.map((i: string) => [i, RØD])) : null, s.feilIder.length > 0); };
  const idsRapport = async () => {
    const html = await window.vidde.velgLagre([{ name: "HTML", extensions: ["html"] }], `${t("IDS-rapport")}.html`); if (!html) return;
    const r = await kjorMed(t("Lager rapport …"), () => motor("idsHtml", { sti: idsSti, html: /\.html?$/i.test(html) ? html : html + ".html" }));
    if (r) window.vidde.aapneSti(r.sti);
  };
  const idsTilBcf = async () => {
    if (!ids) return;
    const sti = await window.vidde.velgLagre([{ name: "BCF", extensions: ["bcf"] }], `${t("IDS-avvik")}.bcf`); if (!sti) return;
    const f = tf();
    const saker = ids.spesifikasjoner.filter((s: any) => !s.ok).map((s: any) => {
      let bilde, kamera, punkt;
      if (f) { f.settFarger(Object.fromEntries(s.feilIder.map((i: string) => [i, RØD])), true); punkt = f.midtAv(s.feilIder); if (punkt) f.visPunkt(punkt, 12); kamera = f.kameraInfo(); bilde = f.bilde(); }
      return { tittel: s.navn, beskrivelse: s.krav.filter((k: any) => !k.ok).map((k: any) => `${k.tekst} (${k.feil.length})`).join("\n"), ider: s.feilIder, punkt, kamera, bilde, type: "Requirement" };
    });
    const r = await kjorMed(t("Lagrer BCF …"), () => motor("bcfUt", { sti: /\.bcf$/i.test(sti) ? sti : sti + ".bcf", saker }));
    if (r) settMelding(t("{0} saker lagret i BCF", r.antall));
  };

  // ---------- revisjon ----------
  const sammenlign = async () => {
    const sti = await window.vidde.velgFil([{ name: "IFC", extensions: ["ifc"] }]); if (!sti) return;
    const r = await kjorMed(t("Sammenligner revisjonene …"), () => motor("sammenlign", { sti }));
    if (r) { settRev(r); fargeRev(r); }
  };
  const fargeRev = (r: any) => {
    const f: Record<string, number> = {};
    r.lagtTil.forEach((x: any) => { f[x.id] = GRØNN; }); r.endret.forEach((x: any) => { f[x.id] = ORANSJE; });
    tf()?.settFarger(Object.keys(f).length ? f : null, true);
  };
  const visDel = (id: string) => { const f = tf(); if (!f) return; const m = f.midtAv([id]); if (m) f.visPunkt(m, 5); f.settValgt([id]); };

  return (
    <aside className="va-side va-kontroll">
      <section>
        <h3>{t("Referansemodeller")}</h3>
        {!refs.length && <p className="va-tom">{t("Legg inn modellene fra de andre fagene (RIB, RIV, RIE …) for å se dem og kontrollere mot dem.")}</p>}
        <ul className="va-liste">
          {refs.map((r) => <li key={r.id}><label className="va-hake"><input type="checkbox" checked={!skjult.has(r.id)} onChange={() => byttSynlig(r.id)} />{r.navn}</label>
            <small>{r.antall}</small><button className="va-lenke" title={t("Fjern")} onClick={() => fjernRef(r.id)}>×</button></li>)}
        </ul>
        <button className="va-lenke" onClick={leggTilRef}>+ {t("Legg til referansemodell")}</button>
      </section>
      <section className="va-kontroll-hoved">
        <div className="va-segment va-full">
          {([["kollisjon", "Kollisjoner"], ["norsk", "Norske krav"], ["tilgjengelighet", "Tilgjengelighet"], ["bcf", "BCF"], ["ids", "IDS"], ["revisjon", "Revisjoner"]] as [Fane, string][]).map(([k, n]) =>
            <button key={k} className={fane === k ? "på" : ""} onClick={() => { settFane(k); tf()?.settFarger(null); }}>{t(n)}</button>)}
        </div>
        {opptatt && <p className="va-tom">{opptatt}</p>}
        {melding && <p className="va-tom" onClick={() => settMelding("")}>{melding}</p>}

        {fane === "kollisjon" && <>
          <label className="va-tf"><span>{t("Sjekk")}</span><select value={oppsett.a} onChange={(e) => settOppsett({ ...oppsett, a: e.target.value })}>
            {GRUPPER.map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}{refs.map((r) => <option key={r.id} value={"ref:" + r.id}>{r.navn}</option>)}</select></label>
          <label className="va-tf"><span>{t("mot")}</span><select value={oppsett.b} onChange={(e) => settOppsett({ ...oppsett, b: e.target.value })}>
            {GRUPPER.map(([k, n]) => <option key={k} value={k}>{t(n)}</option>)}{refs.map((r) => <option key={r.id} value={"ref:" + r.id}>{r.navn}</option>)}</select></label>
          <label className="va-tf"><span>{t("Type")}</span><select value={oppsett.modus} onChange={(e) => settOppsett({ ...oppsett, modus: e.target.value })}>
            <option value="kryss">{t("Går inn i hverandre")}</option><option value="klaring">{t("For liten avstand")}</option></select></label>
          {oppsett.modus === "kryss"
            ? <label className="va-tf"><span>{t("Toleranse")} (mm)</span><input type="number" value={oppsett.toleranse} onChange={(e) => settOppsett({ ...oppsett, toleranse: parseFloat(e.target.value) || 0 })} /></label>
            : <label className="va-tf"><span>{t("Minste avstand")} (mm)</span><input type="number" value={oppsett.avstand} onChange={(e) => settOppsett({ ...oppsett, avstand: parseFloat(e.target.value) || 0 })} /></label>}
          <div className="va-rad"><button className="hoved" onClick={kjorKollisjon} disabled={!!opptatt}>{t("Kjør kontroll")}</button>
            <button onClick={lagBcfAvKollisjoner} disabled={!kol?.length || !!opptatt}>{t("Lagre som BCF")}</button></div>
          {kol && <ul className="va-sakliste">
            {kol.map((c, i) => <li key={c.id} className={aktiv === c.id ? "på" : ""} onClick={() => visKollisjon(c)}>
              <b>{i + 1}. {klasseNavn(c.aKlasse)} {c.aNavn} <i>/</i> {klasseNavn(c.bKlasse)} {c.bNavn}</b>
              <small>{c.etasje} · {oppsett.modus === "klaring" ? t("avstand") : t("dybde")} {Math.round(c.dybde * 1000)} mm{(c.a + c.b).includes("ref:") ? " · " + t("referanse") : ""}</small></li>)}
            {!kol.length && <li className="va-tom">{t("Ingen kollisjoner funnet.")}</li>}
          </ul>}
        </>}

        {fane === "bcf" && <>
          <div className="va-rad"><button className="hoved" onClick={aapneBcf}>{t("Åpne BCF")}</button></div>
          {bcf && <ul className="va-sakliste">
            {bcf.map((s) => <li key={s.guid} onClick={() => visSak(s)}>
              {s.visninger[0]?.bilde && <img src={s.visninger[0].bilde} alt="" />}
              <b>{s.tittel}</b><small>{[s.status, s.type, s.forfatter, s.dato.slice(0, 10)].filter(Boolean).join(" · ")}</small>
              {s.beskrivelse && <p>{s.beskrivelse}</p>}
              {s.kommentarer.map((k: any, i: number) => <p key={i} className="va-kommentar"><small>{k.forfatter} {k.dato.slice(0, 10)}</small>{k.tekst}</p>)}
            </li>)}
            {!bcf.length && <li className="va-tom">{t("Fila har ingen saker.")}</li>}
          </ul>}
        </>}

        {fane === "ids" && <>
          <div className="va-rad"><button className="hoved" onClick={aapneIds}>{t("Åpne IDS og kontroller")}</button>
            <button onClick={idsRapport} disabled={!ids}>{t("Rapport")}</button><button onClick={idsTilBcf} disabled={!ids}>BCF</button></div>
          {ids && <ul className="va-sakliste">
            {ids.spesifikasjoner.map((s: any, i: number) => <li key={i} onClick={() => visSpek(s)}>
              <b><span className={s.ok ? "va-ok" : "va-feil-tekst"}>{s.ok ? "✓" : "✕"}</span> {s.navn}</b>
              <small>{t("{0} av {1} deler bestått", s.bestatt, s.gjelder)}</small>
              {s.krav.filter((k: any) => !k.ok).map((k: any, j: number) => <p key={j}>{k.tekst} – {k.feil.length} {t("feil")}</p>)}
            </li>)}
          </ul>}
        </>}

        {fane === "norsk" && <NorskeKrav motor={motor} kjor={kjor || motor} vis={(ids) => { const f = tf(); if (f) { const m: Record<string, number> = {}; ids.forEach((i) => { m[i] = RØD; }); f.settFarger(m, true); f.settValgt(ids); } }} />}
        {fane === "tilgjengelighet" && <>
          <p className="va-tom">{t("Sjekker at snusirkler, snurektangler og frie soner ikke har vegger, søyler eller innredning som står på gulvet inni seg. Deler som henger over gulvet (servant, overskap) regnes ikke som hinder.")}</p>
          <button className="hoved" onClick={sjekkSoner}>{t("Sjekk sonene")}</button>
          {soner && !soner.length && <p className="va-tom">{t("Ingen soner i modellen. Legg dem inn med Tilgjengelighet-verktøyet.")}</p>}
          {soner && soner.length > 0 && <ul className="va-sakliste">
            {soner.map((z) => <li key={z.id} className={z.ok ? "" : "feil"}>
              <b>{z.ok ? "✓" : "✕"} {z.sone}</b> <small>{z.etasje}</small>
              {z.hinder.map((h: any) => <div key={h.id}><button className="va-lenke" onClick={() => { const f = tf(); if (f) { f.settFarger({ [h.id]: RØD }, true); f.settValgt([h.id]); } }}>{h.navn}</button> <small>{t("{0} m² inne i sonen", (Math.round(h.areal * 1000) / 1000).toString().replace(".", ","))}</small></div>)}
            </li>)}
          </ul>}
        </>}

        {fane === "revisjon" && <>
          <p className="va-tom">{t("Sammenlign modellen som er åpen med en tidligere revisjon av samme fil.")}</p>
          <div className="va-rad"><button className="hoved" onClick={sammenlign}>{t("Velg tidligere revisjon")}</button>
            {rev && <button onClick={() => fargeRev(rev)}>{t("Fargelegg")}</button>}</div>
          {rev && <>
            <p className="va-tom">{t("Mot {0}", rev.gammel)}: <span className="va-ok">{rev.lagtTil.length} {t("nye")}</span> · <span style={{ color: "#fb923c" }}>{rev.endret.length} {t("endret")}</span> · <span className="va-feil-tekst">{rev.slettet.length} {t("slettet")}</span></p>
            <ul className="va-sakliste">
              {rev.lagtTil.map((x: any) => <li key={"n" + x.id} onClick={() => visDel(x.id)}><b><span className="va-ok">+</span> {klasseNavn(x.klasse)} {x.navn}</b><small>{x.etasje}</small></li>)}
              {rev.endret.map((x: any) => <li key={"e" + x.id} onClick={() => visDel(x.id)}><b><span style={{ color: "#fb923c" }}>~</span> {klasseNavn(x.klasse)} {x.navn}</b><small>{x.etasje} · {x.hva.map((h: string) => t(h)).join(", ")}</small></li>)}
              {rev.slettet.map((x: any) => <li key={"s" + x.id}><b><span className="va-feil-tekst">−</span> {klasseNavn(x.klasse)} {x.navn}</b><small>{x.etasje} · {t("finnes bare i den gamle")}</small></li>)}
            </ul>
          </>}
        </>}
      </section>
    </aside>
  );
}
