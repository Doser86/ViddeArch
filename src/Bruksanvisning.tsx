/// <reference types="vite/client" />
// ViddeArch – bruksanvisningen i programmet: kapitlene i docs/bruksanvisning leses inn ved bygging, deles i avsnitt
// og kan søkes i (ord i titler teller mer enn ord i teksten). Verktøy kobles til avsnitt med <!-- verktøy: id -->.
// Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { t, sprak } from "./i18n";

const filer = import.meta.glob("../docs/bruksanvisning/*/*.md", { query: "?raw", import: "default", eager: true }) as Record<string, string>;

export type Avsnitt = { id: string; kapittel: string; tittel: string; tekst: string; verktoy: string[] };

type Bok = { kapitler: { tittel: string; avsnitt: Avsnitt[] }[]; alle: Avsnitt[] };
function lesInn(sp: string): Bok {
  const kapitler: { tittel: string; avsnitt: Avsnitt[] }[] = [];
  for (const sti of Object.keys(filer).filter((f) => f.includes(`/bruksanvisning/${sp}/`)).sort()) {
    const linjer = filer[sti].split("\n");
    let kap = "", cur: Avsnitt | null = null; const liste: Avsnitt[] = [];
    for (const l of linjer) {
      if (l.startsWith("# ")) { kap = l.slice(2).trim(); continue; }
      if (l.startsWith("## ")) { cur = { id: `${sti.split("/").pop()}#${liste.length}`, kapittel: kap, tittel: l.slice(3).trim(), tekst: "", verktoy: [] }; liste.push(cur); continue; }
      const m = l.match(/^<!--\s*verktøy:\s*([^>]*)-->/);
      if (m && cur) { cur.verktoy = m[1].split(",").map((x) => x.trim()).filter(Boolean); continue; }
      if (cur) cur.tekst += l + "\n";
    }
    kapitler.push({ tittel: kap, avsnitt: liste });
  }
  return { kapitler, alle: kapitler.flatMap((k) => k.avsnitt) };
}
const BOKER: Record<string, Bok> = {};
/** Bruksanvisningen på språket appen bruker (norsk når språket mangler). */
function bok(): Bok {
  const sp = Object.keys(filer).some((f) => f.includes(`/bruksanvisning/${sprak()}/`)) ? sprak() : "nb";
  return (BOKER[sp] ||= lesInn(sp));
}

const norm = (s: string) => s.toLowerCase().replace(/[*`→«»"()]/g, " ");
/** Søk i bruksanvisningen: alle ordene må finnes (som begynnelsen av et ord). Treff i tittelen teller mest. */
export function sokBok(sok: string, maks = 30): { a: Avsnitt; poeng: number }[] {
  const ord = norm(sok).split(/\s+/).filter((o) => o.length > 1);
  if (!ord.length) return [];
  const ut: { a: Avsnitt; poeng: number }[] = [];
  for (const a of bok().alle) {
    const tit = norm(a.tittel), kap = norm(a.kapittel), txt = norm(a.tekst);
    let p = 0, alle = true;
    for (const o of ord) {
      const re = new RegExp(`(^|[^a-zæøå0-9])${o.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`, "g");
      const i = (tit.match(re) || []).length, k = (kap.match(re) || []).length, x = (txt.match(re) || []).length;
      if (!i && !k && !x) { alle = false; break; }
      p += i * 6 + k * 2 + Math.min(x, 5);
    }
    if (alle) ut.push({ a, poeng: p + 1000 });
    else if (ord.length > 1) {
      // treff på noen av ordene kommer etter treffene på alle
      let q = 0;
      for (const o of ord) {
        const re = new RegExp(`(^|[^a-zæøå0-9])${o.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`, "g");
        q += (tit.match(re) || []).length * 6 + (kap.match(re) || []).length * 2 + Math.min((txt.match(re) || []).length, 5);
      }
      if (q) ut.push({ a, poeng: q });
    }
  }
  return ut.sort((x, y) => y.poeng - x.poeng).slice(0, maks);
}
export const avsnittForVerktoy = (id: string) => bok().alle.find((a) => a.verktoy.includes(id));

function utdrag(tekst: string, sok: string) {
  const ren = tekst.replace(/\*\*|`/g, "").replace(/(^|\n)\s*(-|\d+\.)\s+/g, "$1").replace(/\s+/g, " ").trim();
  const o = norm(sok).split(/\s+/).filter((x) => x.length > 1)[0];
  const i = o ? norm(ren).indexOf(o) : -1;
  let s = Math.max(0, i - 50);
  if (s > 0) { const m = ren.lastIndexOf(" ", s); s = m > 0 ? m + 1 : 0; }  // start på et helt ord
  return (s > 0 ? "… " : "") + ren.slice(s, s + 160) + (ren.length > s + 160 ? " …" : "");
}

function Uthev({ tekst, sok }: { tekst: string; sok: string }) {
  const ord = norm(sok).split(/\s+/).filter((o) => o.length > 1);
  if (!ord.length) return <>{tekst}</>;
  const re = new RegExp(`(${ord.map((o) => o.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  return <>{tekst.split(re).map((d, i) => (i % 2 ? <mark key={i}>{d}</mark> : <span key={i}>{d}</span>))}</>;
}

function inline(s: string, sok: string): ReactNode[] {
  return s.split(/(\*\*[^*]+\*\*|`[^`]+`)/).map((d, i) => d.startsWith("**") ? <b key={i}><Uthev tekst={d.slice(2, -2)} sok={sok} /></b>
    : d.startsWith("`") ? <code key={i}>{d.slice(1, -1)}</code> : <Uthev key={i} tekst={d} sok={sok} />);
}
function Markdown({ tekst, sok }: { tekst: string; sok: string }) {
  const blokker: ReactNode[] = []; let liste: { nr: boolean; v: string[] } | null = null; let avsn: string[] = [];
  const tomAvsn = () => { if (avsn.length) blokker.push(<p key={blokker.length}>{inline(avsn.join(" "), sok)}</p>); avsn = []; };
  const tomListe = () => { if (liste) { const L = liste; blokker.push(L.nr ? <ol key={blokker.length}>{L.v.map((v, i) => <li key={i}>{inline(v, sok)}</li>)}</ol> : <ul key={blokker.length}>{L.v.map((v, i) => <li key={i}>{inline(v, sok)}</li>)}</ul>); } liste = null; };
  for (const l of tekst.split("\n")) {
    const pk = l.match(/^\s*-\s+(.*)/), nr = l.match(/^\s*\d+\.\s+(.*)/);
    if (pk || nr) { tomAvsn(); const er = !!nr; if (!liste || liste.nr !== er) { tomListe(); liste = { nr: er, v: [] }; } liste.v.push((pk || nr)![1]); continue; }
    if (!l.trim()) { tomAvsn(); tomListe(); continue; }
    tomListe(); avsn.push(l.trim());
  }
  tomAvsn(); tomListe();
  return <>{blokker}</>;
}

export function Bruksanvisning({ lukk, start }: { lukk: () => void; start?: { sok?: string; verktoy?: string; id?: string } }) {
  const [sok, settSok] = useState(start?.sok || "");
  const B = bok();
  const forste = (start?.id && B.alle.find((a) => a.id === start.id)) || (start?.verktoy && avsnittForVerktoy(start.verktoy)) || B.alle[0];
  const [valgt, settValgt] = useState<Avsnitt | undefined>(forste);
  const inn = useRef<HTMLInputElement>(null);
  useEffect(() => { inn.current?.focus(); }, []);
  const treff = useMemo(() => sokBok(sok), [sok]);
  const visSok = sok.trim().length > 1;
  useEffect(() => { if (visSok && treff.length && !treff.some((x) => x.a.id === valgt?.id)) settValgt(treff[0].a); }, [treff]); // eslint-disable-line react-hooks/exhaustive-deps
  return <div className="va-dialog-bak" onClick={lukk}><div className="va-dialog va-bok" onClick={(e) => e.stopPropagation()} onKeyDown={(e) => e.key === "Escape" && lukk()}>
    <div className="va-bok-topp"><h3>{t("Bruksanvisning")}</h3>
      <input ref={inn} type="search" placeholder={t("Søk i bruksanvisningen …")} value={sok} onChange={(e) => settSok(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter" && treff[0]) settValgt(treff[0].a); }} />
      <button onClick={lukk}>{t("Lukk")}</button></div>
    <div className="va-bok-midt">
      <nav className="va-bok-liste">
        {visSok ? (treff.length ? treff.map(({ a }) => <button key={a.id} className={valgt?.id === a.id ? "aktiv" : ""} onClick={() => settValgt(a)}>
          <b>{a.tittel}</b><small>{a.kapittel}</small><span className="utdrag"><Uthev tekst={utdrag(a.tekst, sok)} sok={sok} /></span></button>)
          : <p className="va-tom">{t("Ingen treff. Prøv færre eller andre ord.")}</p>)
          : B.kapitler.map((k) => <div key={k.tittel}><h4>{k.tittel}</h4>{k.avsnitt.map((a) => <button key={a.id} className={valgt?.id === a.id ? "aktiv" : ""} onClick={() => settValgt(a)}>{a.tittel}</button>)}</div>)}
      </nav>
      <article className="va-bok-tekst">{valgt && <><small>{valgt.kapittel}</small><h2>{valgt.tittel}</h2><Markdown tekst={valgt.tekst} sok={visSok ? sok : ""} /></>}</article>
    </div>
  </div></div>;
}
