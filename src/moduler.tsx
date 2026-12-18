// ViddeArch – dialoger for import av objekter, moduler (like leiligheter) og kopi til etasjer.
import { useEffect, useState } from "react";
import { t } from "./i18n";

type Motor = (c: string, a?: unknown) => Promise<any>;
export type ImportValg = { sti: string; valgte?: string[]; navn?: string; enhet: number; opp: "z" | "y"; hoyde?: number };

const PORTALER: [string, string][] = [["BIMobject", "https://www.bimobject.com"], ["Sketchfab (glTF)", "https://sketchfab.com/search?features=downloadable&type=models"], ["Poly Haven (modeller)", "https://polyhaven.com/models"]];

/** Import av møbler og utstyr: velg fil, se hva den inneholder, velg enhet og opp-akse, og legg det eventuelt i Mitt bibliotek. */
export function Importer({ motor, start, lukk, plasser }: { motor: Motor; start?: string | null; lukk: () => void; plasser: (v: ImportValg) => void }) {
  const [sti, settSti] = useState<string | null>(start || null);
  const [info, settInfo] = useState<any>(null);
  const [valgte, settValgte] = useState<Set<string>>(new Set());
  const [navn, settNavn] = useState("");
  const [enhet, settEnhet] = useState(1);
  const [opp, settOpp] = useState<"z" | "y">("y");
  const [kategori, settKategori] = useState("Importert");
  const [lagre, settLagre] = useState(true);
  const [feil, settFeil] = useState("");
  const [hoyde, settHoyde] = useState("900");
  const cad = info && (info.format === "dwg" || info.format === "dxf");
  const velg = async () => {
    const s = await window.vidde.velgFil([{ name: t("3D-objekter"), extensions: ["ifc", "dwg", "dxf", "glb", "gltf", "obj"] }]);
    if (s) settSti(s);
  };
  useEffect(() => { if (!start) velg(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!sti) return;
    settInfo(null); settFeil("");
    settNavn(sti.split("/").pop()!.replace(/\.[^.]+$/, ""));
    settOpp(/\.obj$/i.test(sti) ? "z" : "y");
    motor("importerVis", { sti }).then((r) => {
      settInfo(r);
      if (r.storrelse) { const m = Math.max(...r.storrelse); settEnhet(m > 50 ? 0.001 : m > 5 ? 0.01 : 1); }
      if (r.blokker) { settEnhet(r.enhet || 0.001); const forst = r.blokker.find((b: any) => b.id !== "*") || r.blokker[0]; settValgte(new Set([forst.id])); if (forst.id !== "*") settNavn(forst.navn); }
      if (r.objekter) settValgte(new Set(r.objekter.filter((o: any) => /Furniture|Sanitary|Appliance|Light|Proxy/.test(o.klasse)).map((o: any) => o.id)));
    }).catch((e) => settFeil(String(e.message)));
  }, [sti, motor]);
  const st = info?.storrelse ? info.storrelse.map((x: number) => Math.round(x * enhet * 1000)) : null;
  const ok = async () => {
    if (!sti) return;
    let fil = sti;
    const h = cad ? (parseFloat(hoyde) || 900) / 1000 : undefined;
    if (lagre && info?.format !== "ifc") {
      const mappe = await (window.vidde as any).bibliotekMappe();
      fil = (await motor("leggIBibliotek", { sti, mappe, navn, kategori, enhet, opp, valgte: cad ? [...valgte] : undefined, hoyde: h })).fil;
    }
    plasser({ sti: fil, valgte: info?.format === "ifc" || cad ? [...valgte] : undefined, navn, enhet, opp, hoyde: h });
    lukk();
  };
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog" style={{ width: 600 }} onClick={(e) => e.stopPropagation()}>
        <h3>{t("Importer møbler og utstyr")}</h3>
        <p className="va-tom">{t("IFC fra produsenter og BIM-portaler beholder egenskaper og typer. DWG og DXF: velg blokken – 3D-flater blir formen, 2D-linjene blir plansymbolet. OBJ og glTF/GLB blir trekantnett.")}</p>
        <div className="va-knapperad"><button onClick={velg}>{t("Velg fil …")}</button><span className="va-tom">{sti || t("Ingen fil valgt")}</span></div>
        <div className="va-knapperad"><span className="va-tom">{t("Finn objekter")}:</span>{PORTALER.map(([n, u]) => <button key={u} className="va-lenke" onClick={() => window.vidde.ekstern(u)}>{n} ↗</button>)}</div>
        {feil && <p className="va-advarsel">{feil}</p>}
        {info?.format === "ifc" && <>
          <h4>{t("Objekter i filen")}</h4>
          <ul className="va-sjekkliste">
            {info.objekter.map((o: any) => <li key={o.id}><label className="va-hake"><input type="checkbox" checked={valgte.has(o.id)} onChange={(e) => { const s = new Set(valgte); e.target.checked ? s.add(o.id) : s.delete(o.id); settValgte(s); }} />{o.navn} <small className="va-tom">{o.klasse}</small></label></li>)}
          </ul>
        </>}
        {cad && <>
          <h4>{t("Blokker i tegningen")}</h4>
          <ul className="va-sjekkliste">
            {info.blokker.map((b: any) => <li key={b.id}><label className="va-hake"><input type="checkbox" checked={valgte.has(b.id)} onChange={(e) => { const s = new Set(valgte); e.target.checked ? s.add(b.id) : s.delete(b.id); settValgte(s); if (e.target.checked && s.size === 1 && b.id !== "*") settNavn(b.navn); }} />{b.id === "*" ? t("Hele tegningen") : b.navn} <small className="va-tom">{b.flater ? t("3D, {0} flater", b.flater) : t("2D, {0} linjer", b.linjer)}</small></label></li>)}
          </ul>
          {info.solider > 0 && <p className="va-advarsel">{t("Tegningen har {0} 3D-solider (ACIS). De kommer ikke med ennå – 2D-linjene og 3D-flatene gjør det.", info.solider)}</p>}
          <div className="va-to-kol">
            <label>{t("Navn")}<input value={navn} onChange={(e) => settNavn(e.target.value)} /></label>
            <label>{t("Kategori")}<input value={kategori} onChange={(e) => settKategori(e.target.value)} /></label>
            <label title={info.enhetFraFil ? t("Hentet fra tegningen") : t("Anslått ut fra størrelsen – kontroller")}>{t("Enhet i filen")}<select value={enhet} onChange={(e) => settEnhet(+e.target.value)}><option value={0.001}>mm</option><option value={0.01}>cm</option><option value={1}>m</option><option value={0.0254}>{t("tommer")}</option></select></label>
            <label title={t("Brukes når blokken bare har 2D-linjer: omrisset løftes til denne høyden, og 2D-symbolet vises i planen")}>{t("Høyde for 2D-blokker")}<input type="number" value={hoyde} onChange={(e) => settHoyde(e.target.value)} /></label>
          </div>
          <label className="va-hake"><input type="checkbox" checked={lagre} onChange={(e) => settLagre(e.target.checked)} />{t("Legg i Mitt bibliotek")}</label>
        </>}
        {info && info.format !== "ifc" && !cad && <>
          <div className="va-to-kol">
            <label>{t("Navn")}<input value={navn} onChange={(e) => settNavn(e.target.value)} /></label>
            <label>{t("Kategori")}<input value={kategori} onChange={(e) => settKategori(e.target.value)} /></label>
            <label>{t("Enhet i filen")}<select value={enhet} onChange={(e) => settEnhet(+e.target.value)}><option value={0.001}>mm</option><option value={0.01}>cm</option><option value={1}>m</option><option value={0.0254}>{t("tommer")}</option></select></label>
            <label>{t("Opp i filen")}<select value={opp} onChange={(e) => settOpp(e.target.value as any)}><option value="y">{t("Y (glTF, de fleste)")}</option><option value="z">Z</option></select></label>
          </div>
          {st && <p className="va-tom">{t("Størrelse")}: {st[0]} × {opp === "y" ? st[2] : st[1]} × {opp === "y" ? st[1] : st[2]} mm · {info.trekanter} {t("trekanter")}</p>}
          <label className="va-hake"><input type="checkbox" checked={lagre} onChange={(e) => settLagre(e.target.checked)} />{t("Legg i Mitt bibliotek")}</label>
        </>}
        <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" disabled={!info || ((info.format === "ifc" || cad) && !valgte.size)} onClick={ok}>{t("Plasser i planen")}</button></div>
      </div>
    </div>
  );
}

/** Moduler: like leiligheter eller enheter. Én original, mange kopier som oppdateres fra originalen. */
export function Moduler({ motor, kjor, valgt, etasjer, lukk, melding }: { motor: Motor; kjor: Motor; valgt: string[]; etasjer: { id: string; navn: string }[]; lukk: () => void; melding: (s: string) => void }) {
  const [liste, settListe] = useState<any[]>([]);
  const [navn, settNavn] = useState("Leilighet A");
  const [plass, settPlass] = useState<Record<string, { dx: string; dy: string; vinkel: string; etasje: string }>>({});
  const hent = () => motor("moduler").then((r) => settListe(r.moduler)).catch(() => {});
  useEffect(() => { hent(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog" style={{ width: 640 }} onClick={(e) => e.stopPropagation()}>
        <h3>{t("Moduler – like leiligheter og enheter")}</h3>
        <p className="va-tom">{t("Gjør én leilighet til en modul og plasser kopier. Endrer du originalen, oppdaterer du alle kopiene med ett klikk. Dører og vinduer følger med.")}</p>
        <div className="va-knapperad">
          <input value={navn} onChange={(e) => settNavn(e.target.value)} style={{ width: 200 }} />
          <button className="hoved" disabled={!valgt.length} onClick={async () => { await kjor("lagModul", { ids: valgt, navn }); hent(); melding(t("Modulen er laget av {0} deler", valgt.length)); }}>{t("Lag modul av valgte ({0})", valgt.length)}</button>
        </div>
        {!liste.length && <p className="va-tom">{t("Ingen moduler ennå. Velg veggene, dørene og innredningen i én leilighet først.")}</p>}
        {liste.map((m) => {
          const p = plass[m.id] || { dx: "0", dy: "0", vinkel: "0", etasje: "" };
          const sett = (k: string, v: string) => settPlass({ ...plass, [m.id]: { ...p, [k]: v } });
          return (
            <div key={m.id} className="va-modulkort">
              <b>{m.navn}</b> <small className="va-tom">{t("Original")}: {m.original?.antall ?? 0} {t("deler")} · {m.kopier.length} {t("kopier")}</small>
              <div className="va-knapperad">
                <label className="va-tf"><span>Δx mm</span><input type="number" value={p.dx} onChange={(e) => sett("dx", e.target.value)} /></label>
                <label className="va-tf"><span>Δy mm</span><input type="number" value={p.dy} onChange={(e) => sett("dy", e.target.value)} /></label>
                <label className="va-tf"><span>{t("Vinkel")} °</span><input type="number" step="90" value={p.vinkel} onChange={(e) => sett("vinkel", e.target.value)} /></label>
                <label className="va-tf"><span>{t("Etasje")}</span><select value={p.etasje} onChange={(e) => sett("etasje", e.target.value)}><option value="">{t("Samme")}</option>{etasjer.map((e) => <option key={e.id} value={e.id}>{e.navn}</option>)}</select></label>
              </div>
              <div className="va-knapperad">
                <button onClick={async () => { await kjor("plasserModul", { modul: m.id, dx: (+p.dx || 0) / 1000, dy: (+p.dy || 0) / 1000, vinkel: +p.vinkel || 0, etasje: p.etasje || null }); hent(); }}>{t("Plasser kopi")}</button>
                <button onClick={async () => { const andre = etasjer.filter((e) => e.navn !== m.original?.etasje); for (const e of andre) await kjor("plasserModul", { modul: m.id, dx: (+p.dx || 0) / 1000, dy: (+p.dy || 0) / 1000, vinkel: +p.vinkel || 0, etasje: e.id }); hent(); }}>{t("Kopi i alle andre etasjer")}</button>
                <button className="hoved" disabled={!m.kopier.length} onClick={async () => { const r = await kjor("oppdaterModuler", { modul: m.id }); hent(); melding(t("Oppdaterte {0} kopier", m.kopier.length)); void r; }}>{t("Oppdater alle kopier")}</button>
                <button disabled={!valgt.length} onClick={async () => { await kjor("leggTilModul", { modul: m.id, ids: valgt }); hent(); }}>{t("Legg valgte til originalen")}</button>
              </div>
            </div>
          );
        })}
        <div className="va-dialog-knapper"><button onClick={lukk}>{t("Lukk")}</button></div>
      </div>
    </div>
  );
}

/** Kopier valgte deler til andre etasjer, på samme sted i planen. */
export function KopierEtasjer({ kjor, valgt, etasjer, aktiv, lukk }: { kjor: Motor; valgt: string[]; etasjer: { id: string; navn: string }[]; aktiv: string | null; lukk: () => void }) {
  const [mal, settMal] = useState<Set<string>>(new Set(etasjer.filter((e) => e.id !== aktiv).map((e) => e.id)));
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog" style={{ width: 380 }} onClick={(e) => e.stopPropagation()}>
        <h3>{t("Kopier til etasjer")}</h3>
        <p className="va-tom">{t("{0} deler kopieres til samme sted i etasjene du velger. Dører og vinduer følger med.", valgt.length)}</p>
        <ul className="va-sjekkliste">{etasjer.filter((e) => e.id !== aktiv).map((e) => <li key={e.id}><label className="va-hake"><input type="checkbox" checked={mal.has(e.id)} onChange={(x) => { const s = new Set(mal); x.target.checked ? s.add(e.id) : s.delete(e.id); settMal(s); }} />{e.navn}</label></li>)}</ul>
        <div className="va-dialog-knapper"><button onClick={lukk}>{t("Avbryt")}</button><button className="hoved" disabled={!mal.size || !valgt.length} onClick={async () => { await kjor("kopierTilEtasjer", { ids: valgt, etasjer: [...mal] }); lukk(); }}>{t("Kopier")}</button></div>
      </div>
    </div>
  );
}
