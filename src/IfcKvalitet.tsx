// ViddeArch – IFC-kvalitet: sjekklisten fra motoren (modellkvalitet.py) i steg, med prosent og knapper som viser eller retter.
import { useEffect, useState } from "react";
import { t } from "./i18n";

type Punkt = { steg: string; id: string; ok: boolean; tekst: string; hvorfor: string; ids: string[]; antall: number; fiks: string | null; knapp: string | null };
type Steg = { id: string; navn: string; punkter: Punkt[]; ok: number; totalt: number };

export function IfcKvalitet({ motor, gjor, vis, lukk, oversett }: { motor: (k: string, a?: any) => Promise<any>; gjor: (p: Punkt) => Promise<boolean>; vis: (ids: string[]) => void; lukk: () => void; oversett: (s: string) => string }) {
  const [d, settD] = useState<{ steg: Steg[]; prosent: number; klar: boolean; mottakere: { id: string; navn: string }[]; idsNavn: string[] } | null>(null);
  const [varsel, settVarsel] = useState("");
  const [fs, settFs] = useState<{ punkt: string; art: string; forslag: any[]; valgt: Set<string> } | null>(null);
  const visForslag = async (p: Punkt) => { const art = (p.fiks || "").slice(8); const r = await motor("ifcKvalitetForslag", { art }); settFs({ punkt: p.id, art, forslag: r.forslag || [], valgt: new Set((r.forslag || []).map((x: any) => x.id)) }); };
  const [mottaker, settMottaker] = useState<string>(() => { try { return localStorage.getItem("va-kval-mottaker") || "alle"; } catch { return "alle"; } });
  const [opptatt, settOpptatt] = useState("");
  const [apen, settApen] = useState<string>("");
  const last = async (m = mottaker) => { const r = await motor("ifcKvalitet", { mottaker: m }); settD(r); if (!apen) settApen((r.steg.find((s: Steg) => s.ok < s.totalt) || r.steg[0])?.id || ""); };
  useEffect(() => { void last(); }, []);
  const tekster = () => {
    const tx: Record<string, string> = { "IFC-kvalitet": t("IFC-kvalitet"), "Klar for IFC": t("Klar for IFC") };
    if (!d) return tx;
    d.mottakere.forEach((m) => { tx[m.navn] = t(m.navn); });
    (d.idsNavn || []).forEach((n) => { tx[n] = t(n); });
    d.steg.forEach((s) => { tx[s.navn] = t(s.navn); s.punkter.forEach((p) => { tx[p.tekst] = oversett(p.tekst); if (p.hvorfor) tx[p.hvorfor] = t(p.hvorfor); }); });
    return tx;
  };
  return (
    <div className="va-dialog-bak" onMouseDown={(e) => { if (e.target === e.currentTarget) lukk(); }}>
      <div className="va-dialog va-kval" style={{ width: 640, maxHeight: "86vh", overflow: "auto" }}>
        <h3>{t("IFC-kvalitet")}</h3>
        <p className="va-kval-intro">{t("Gå gjennom stegene. Når alt er grønt, er IFC-modellen klar til bruk for alle fag.")}</p>
        {!d ? <p>{t("Sjekker modellen …")}</p> : <>
          <label className="va-kval-mottaker">{t("Modellen skal brukes av")}
            <select value={mottaker} onChange={(e) => { const m = e.target.value; settMottaker(m); try { localStorage.setItem("va-kval-mottaker", m); } catch { /* */ } settApen(""); void last(m); }}>
              {d.mottakere.map((m) => <option key={m.id} value={m.id}>{t(m.navn)}</option>)}</select></label>
          <div className="va-kval-total"><div className="va-kval-stolpe"><i style={{ width: d.prosent + "%", background: d.prosent >= 100 ? "#16a34a" : d.prosent >= 70 ? "#ca8a04" : "#dc2626" }} /></div>
            <b>{d.prosent} %</b>{d.klar && <span className="va-kval-klar">{t("Klar for IFC")}</span>}</div>
          {d.steg.map((s, i) => (
            <div key={s.id} className={"va-kval-steg" + (s.ok === s.totalt ? " ok" : "")}>
              <button className="va-kval-hode" onClick={() => settApen(apen === s.id ? "" : s.id)}>
                <span className="va-kval-nr">{s.ok === s.totalt ? "✓" : i + 1}</span><b>{t(s.navn)}</b><small>{s.ok} / {s.totalt}</small></button>
              {apen === s.id && s.punkter.map((p) => (
                <div key={p.id} className={"va-kval-punkt" + (p.ok ? " ok" : "")}>
                  <span className="va-kval-merke">{p.ok ? "✓" : "✗"}</span>
                  <div><b>{oversett(p.tekst)}{!p.ok && p.antall > 1 ? ` (${p.antall})` : ""}</b>{!p.ok && p.hvorfor && <small>{t(p.hvorfor)}</small>}
                    {!p.ok && <div className="va-vhint-knapper">
                      {p.ids.length > 0 && <button onClick={() => vis(p.ids)}>{t("Vis")}</button>}
                      {p.fiks && p.knapp && p.fiks !== "velg" && <button className="hoved" disabled={opptatt === p.id} onClick={async () => {
                        settOpptatt(p.id); try { if (p.fiks!.startsWith("forslag:")) await visForslag(p); else if (await gjor(p)) await last(); } finally { settOpptatt(""); } }}>{t(p.knapp)}</button>}
                    </div>}
                    {!p.ok && fs && fs.punkt === p.id && <div className="va-kval-forslag">
                      {!fs.forslag.length ? <small>{t("Ingen forslag – rett dette selv.")}</small> : <>
                        {fs.forslag.map((x) => <label key={x.id}><input type="checkbox" checked={fs.valgt.has(x.id)} onChange={(e) => { const v = new Set(fs.valgt); if (e.target.checked) v.add(x.id); else v.delete(x.id); settFs({ ...fs, valgt: v }); }} />
                          <span>{t(x.navn)}{x.fra ? <> <s>{x.fra}</s></> : null} → <b>{t(x.til)}</b></span></label>)}
                        <div className="va-vhint-knapper"><button className="hoved" disabled={!fs.valgt.size || opptatt === "fs"} onClick={async () => {
                          settOpptatt("fs"); try { await gjor({ ...p, fiks: "bruk:" + fs.art, ids: [...fs.valgt] }); settFs(null); await last(); } finally { settOpptatt(""); } }}>{t("Bruk de valgte ({0})", fs.valgt.size)}</button>
                          <button onClick={() => settFs(null)}>{t("Avbryt")}</button></div></>}
                    </div>}</div>
                </div>))}
            </div>))}
        </>}
        {varsel === "bekreft" && d && <p className="va-kval-varsel">{t("{0} punkter er ikke grønne ennå. Trykk på Eksporter igjen for å eksportere likevel.", d.steg.reduce((n, s) => n + s.totalt - s.ok, 0))}</p>}
        <div className="va-dialog-knapper">
          <button disabled={!d} title={t("IFC-fil, IDS-krav og kvalitetsrapport for mottakeren, lagret side om side")} onClick={async () => {
            if (!d) return;
            const rode = d.steg.reduce((n, s) => n + s.totalt - s.ok, 0);
            if (rode && varsel !== "bekreft") { settVarsel("bekreft"); return; }
            settVarsel(""); const v = (window as any).vidde; const sti = v?.velgLagre ? await v.velgLagre([{ name: "IFC", extensions: ["ifc"] }], `${t("Modell")}.ifc`) : null; if (!sti) return;
            const r = await motor("eksporterForMottaker", { sti, mottaker, tekster: tekster() }); if (r?.mappe && v?.aapneSti) v.aapneSti(r.mappe); }}>{t("Eksporter IFC for mottaker …")}</button>
          <button disabled={!d} onClick={async () => {
            const v = (window as any).vidde; const sti = v?.velgLagre ? await v.velgLagre([{ name: "IDS", extensions: ["ids"] }], `${t("IFC-krav")}.ids`) : null; if (!sti || !d) return;
            await motor("ifcKvalitetIds", { sti: /\.ids$/i.test(sti) ? sti : sti + ".ids", mottaker, tekster: tekster() }); }}>{t("Lag IDS-krav …")}</button>
          <button disabled={!d} onClick={async () => {
            const v = (window as any).vidde; const sti = v?.velgLagre ? await v.velgLagre([{ name: "HTML", extensions: ["html"] }], `${t("IFC-kvalitet")}.html`) : null; if (!sti || !d) return;
            const r = await motor("ifcKvalitetRapport", { sti: /\.html?$/i.test(sti) ? sti : sti + ".html", mottaker, tekster: tekster() }); if (r?.sti && v?.aapneSti) v.aapneSti(r.sti); }}>{t("Lagre rapport …")}</button>
          <button onClick={() => void last()}>{t("Sjekk på nytt")}</button><button className="hoved" onClick={lukk}>{t("Lukk")}</button></div>
      </div>
    </div>
  );
}
