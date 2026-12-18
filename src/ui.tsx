// ViddeArch – deler av brukergrensesnittet som ligner ArchiCAD: typevelger med snitt av oppbyggingen,
// innstillingsvindu per verktøy, favoritter, navigator (prosjektkart og tegningsbok), faner og hurtigvalg.
// Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { t } from "./i18n";

export type Lag = { materiale: string; tykkelse: number; farge: number[] | null };
export type TypeInfo = { id: string; klasse: string; navn: string; tykkelse: number | null; gruppe?: string; lag?: Lag[]; bredde?: number | null; hoyde?: number | null; brystning?: number | null; slag?: string | null; type?: string | null };

const rgb = (f: number[] | null | undefined, standard = "#ccc") => (f ? `rgb(${Math.round(f[0] * 255)},${Math.round(f[1] * 255)},${Math.round(f[2] * 255)})` : standard);
const isolasjon = (m: string) => /isolasjon|mineralull|eps|stendere|bjelkelag|sperrer/i.test(m);
const mm = (m?: number | null) => (m == null ? "" : String(Math.round(m * 1000 * 10) / 10).replace(".", ","));

/** Snitt gjennom oppbyggingen: lagene side om side med farge og skravur for isolasjon. */
export function LagSnitt({ lag, bredde = 120, hoyde = 36, vertikal = false, merk = false }: { lag: Lag[]; bredde?: number; hoyde?: number; vertikal?: boolean; merk?: boolean }) {
  const sum = lag.reduce((s, l) => s + l.tykkelse, 0) || 1;
  const min = 1.2; // tynne lag (folier) får en strek
  let pos = 0;
  const L = vertikal ? hoyde : bredde, B = vertikal ? bredde : hoyde;
  const deler = lag.map((l, i) => {
    const w = Math.max(min, (l.tykkelse / sum) * L); const x = pos; pos += w;
    const id = `sk${i}${Math.round(Math.random() * 1e6)}`;
    const r = vertikal ? { x: 0, y: x, width: B, height: w } : { x, y: 0, width: w, height: B };
    return (
      <g key={i}>
        {isolasjon(l.materiale) && <defs><pattern id={id} width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 3 L1.5 0 L4.5 6 L6 3" fill="none" stroke="rgba(0,0,0,.35)" strokeWidth="0.6" /></pattern></defs>}
        <rect {...r} fill={rgb(l.farge)} stroke="rgba(0,0,0,.45)" strokeWidth="0.4"><title>{`${mm(l.tykkelse)} mm ${l.materiale}`}</title></rect>
        {isolasjon(l.materiale) && <rect {...r} fill={`url(#${id})`} />}
      </g>
    );
  });
  const skala = L / pos;
  return (
    <svg className="va-lagsnitt" width={vertikal ? B : L} height={vertikal ? L : B + (merk ? 0 : 0)} viewBox={vertikal ? `0 0 ${B} ${pos}` : `0 0 ${pos} ${B}`} preserveAspectRatio="none" style={{ display: "block" }}>
      <g transform={`scale(${skala === Infinity ? 1 : 1})`}>{deler}</g>
    </svg>
  );
}

/** Nedtrekk for type (vegg, dekke, dør, vindu) med snitt av oppbyggingen og gruppering som i ArchiCAD. */
export function Typevelger({ typer, verdi, sett, onNy }: { typer: TypeInfo[]; verdi: string; sett: (id: string, t?: TypeInfo) => void; onNy?: () => void }) {
  const [apen, settApen] = useState(false);
  const [sok, settSok] = useState("");
  const ref = useRef<HTMLDivElement>(null);
  const [pos, settPos] = useState<{ top: number; left: number }>({ top: 0, left: 0 });
  const apne = () => { const r = ref.current?.getBoundingClientRect(); if (r) settPos({ top: r.bottom + 4, left: Math.min(r.left, window.innerWidth - 460) }); settApen(!apen); };
  useEffect(() => { const lukk = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) settApen(false); }; document.addEventListener("mousedown", lukk); return () => document.removeEventListener("mousedown", lukk); }, []);
  const valgt = typer.find((x) => x.id === verdi);
  const grupper = useMemo(() => {
    const m = new Map<string, TypeInfo[]>();
    for (const x of typer.filter((x) => !sok || x.navn.toLowerCase().includes(sok.toLowerCase()))) { const g = x.gruppe || t("Andre"); m.set(g, [...(m.get(g) || []), x]); }
    return [...m.entries()];
  }, [typer, sok]);
  return (
    <div className="va-typevelger" ref={ref}>
      <button className="va-typeknapp" onClick={apne} title={valgt?.navn}>
        {valgt?.lag?.length ? <LagSnitt lag={valgt.lag} bredde={44} hoyde={16} /> : <span className="va-typeikon" />}
        <span className="va-typenavn">{valgt?.navn || t("Uten type")}</span>
        {valgt?.tykkelse ? <small>{mm(valgt.tykkelse)}</small> : null}
        <i>▾</i>
      </button>
      {apen && (
        <div className="va-typeliste" style={{ position: "fixed", top: pos.top, left: pos.left }}>
          <input autoFocus placeholder={t("Søk")} value={sok} onChange={(e) => settSok(e.target.value)} />
          <div className="va-typeliste-rull">
            {grupper.map(([g, liste]) => (
              <div key={g}>
                <h5>{t(g)}</h5>
                {liste.map((x) => (
                  <button key={x.id} className={x.id === verdi ? "på" : ""} onClick={() => { sett(x.id, x); settApen(false); }}>
                    {x.lag?.length ? <LagSnitt lag={x.lag} bredde={90} hoyde={18} /> : <span className="va-typeikon" />}
                    <span>{x.navn}</span>
                    <small>{x.tykkelse ? `${mm(x.tykkelse)} mm` : x.bredde ? `${mm(x.bredde)} × ${mm(x.hoyde)}` : ""}</small>
                  </button>
                ))}
              </div>
            ))}
            {!grupper.length && <p className="va-tom">{t("Ingen treff")}</p>}
          </div>
          {onNy && <button className="va-lenke" onClick={() => { settApen(false); onNy(); }}>+ {t("Ny type")}</button>}
        </div>
      )}
    </div>
  );
}

/** Liten seksjon i infoboksen med overskrift, som i ArchiCAD. */
export function Felt({ tittel, children }: { tittel: string; children: React.ReactNode }) {
  return <div className="va-felt-ib"><small>{tittel}</small><div>{children}</div></div>;
}

/** Knapperad der bare én kan være valgt. */
export function Valg<T extends string>({ verdi, sett, valg }: { verdi: T; sett: (v: T) => void; valg: [T, string, string][] }) {
  return (
    <div className="va-valg">
      {valg.map(([v, tittel, ikon]) => (
        <button key={v} className={verdi === v ? "på" : ""} title={tittel} onClick={() => sett(v)}>
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d={ikon} /></svg>
        </button>
      ))}
    </div>
  );
}

export type Favoritt = { navn: string; param: Record<string, unknown> };
/** Favoritter per verktøy: lagrede innstillinger du henter med ett klikk. */
export function Favoritter({ verktoy, liste, bruk, lagre, slett }: { verktoy: string; liste: Favoritt[]; bruk: (f: Favoritt) => void; lagre: (navn: string) => void; slett: (i: number) => void }) {
  const [apen, settApen] = useState(false);
  const [navn, settNavn] = useState("");
  const ref = useRef<HTMLDivElement>(null);
  const [pos, settPos] = useState<{ top: number; left: number }>({ top: 0, left: 0 });
  useEffect(() => { const lukk = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) settApen(false); }; document.addEventListener("mousedown", lukk); return () => document.removeEventListener("mousedown", lukk); }, []);
  return (
    <div className="va-typevelger" ref={ref}>
      <button className="va-favknapp" onClick={() => { const r = ref.current?.getBoundingClientRect(); if (r) settPos({ top: r.bottom + 4, left: r.left }); settApen(!apen); }} title={t("Favoritter")}>★ <i>▾</i></button>
      {apen && (
        <div className="va-typeliste va-favliste" style={{ position: "fixed", top: pos.top, left: pos.left }}>
          <h5>{t("Favoritter")} – {t(verktoy)}</h5>
          {!liste.length && <p className="va-tom">{t("Ingen favoritter ennå. Lagre innstillingene du bruker ofte.")}</p>}
          {liste.map((f, i) => (
            <div key={i} className="va-favrad"><button onClick={() => { bruk(f); settApen(false); }}>{f.navn}</button><button className="va-lenke" onClick={() => slett(i)}>×</button></div>
          ))}
          <div className="va-rad"><input value={navn} placeholder={t("Navn på favoritten")} onChange={(e) => settNavn(e.target.value)} />
            <button disabled={!navn} onClick={() => { lagre(navn); settNavn(""); }}>{t("Lagre")}</button></div>
        </div>
      )}
    </div>
  );
}

/** Forhåndsvisning av en vegg sett ovenfra med lagene og referanselinjen markert. */
export function VeggForhand({ lag, ref_, hoyde }: { lag: Lag[]; ref_: string; hoyde: number }) {
  const T = lag.reduce((s, l) => s + l.tykkelse, 0) || 0.2;
  const H = 240; const k = H / Math.max(T, 0.12);
  const ys: number[] = []; let y = 0;
  for (const l of lag) { ys.push(y); y += Math.max(1, l.tykkelse * k); }
  const tot = y;
  // etiketter spres så de ikke overlapper
  const ety: number[] = []; let sist = -99;
  lag.forEach((l, i) => { const midt = ys[i] + Math.max(1, l.tykkelse * k) / 2; const e = Math.max(midt, sist + 13); ety.push(e); sist = e; });
  const forskyv = Math.max(0, sist - tot + 6);
  const refY = ref_ === "ute" ? 0 : ref_ === "senter" ? tot / 2 : tot;
  return (
    <svg viewBox={`-10 -14 420 ${Math.max(tot, sist) + 44}`} className="va-forhand">
      {lag.map((l, i) => { const h = Math.max(1, l.tykkelse * k); return <g key={i}>
        <rect x={0} y={ys[i]} width={170} height={h} fill={rgb(l.farge)} stroke="#333" strokeWidth={0.5} />
        {isolasjon(l.materiale) && h > 6 && <path d={Array.from({ length: 17 }, (_, j) => `${j ? "L" : "M"}${j * 10} ${ys[i] + (j % 2 ? 2 : h - 2)}`).join(" ")} fill="none" stroke="rgba(0,0,0,.35)" strokeWidth={0.8} />}
        <path d={`M172 ${ys[i] + h / 2} L190 ${ety[i] - forskyv * (i / Math.max(1, lag.length - 1))} L198 ${ety[i] - forskyv * (i / Math.max(1, lag.length - 1))}`} fill="none" stroke="currentColor" strokeWidth={0.5} opacity={0.6} />
        <text x={202} y={ety[i] - forskyv * (i / Math.max(1, lag.length - 1)) + 3.5} fontSize={10} fill="currentColor">{mm(l.tykkelse)} {l.materiale}</text>
      </g>; })}
      <line x1={-8} x2={180} y1={refY} y2={refY} stroke="#ef4444" strokeWidth={1.6} strokeDasharray="6 3" />
      <text x={0} y={Math.max(tot, sist) + 22} fontSize={10.5} fill="currentColor">{t("Rød linje = referanselinjen")} · {t("Total")} {mm(T)} mm · {t("Høyde")} {mm(hoyde)} mm</text>
    </svg>
  );
}

/** Dør eller vindu sett forfra. */
export function AapningForhand({ b, h, brystning, dor, slag }: { b: number; h: number; brystning: number; dor: boolean; slag: string }) {
  const k = 160 / Math.max(b, h + brystning, 1);
  const W = b * k, H = h * k, B = brystning * k, gulv = 200;
  const y0 = gulv - B - H;
  const venstre = /LEFT/.test(slag);
  return (
    <svg viewBox="-30 -10 260 240" className="va-forhand">
      <line x1={-20} x2={220} y1={gulv} y2={gulv} stroke="currentColor" strokeWidth={1} />
      <rect x={20} y={y0} width={W} height={H} fill={dor ? "rgba(176,120,80,.35)" : "rgba(120,180,230,.35)"} stroke="currentColor" strokeWidth={1.4} />
      {dor ? <path d={venstre ? `M${20 + W} ${y0} L20 ${y0 + H / 2} L${20 + W} ${y0 + H}` : `M20 ${y0} L${20 + W} ${y0 + H / 2} L20 ${y0 + H}`} fill="none" stroke="currentColor" strokeDasharray="4 3" />
        : <><line x1={20 + W / 2} x2={20 + W / 2} y1={y0} y2={y0 + H} stroke="currentColor" /><line x1={20} x2={20 + W} y1={y0 + H / 2} y2={y0 + H / 2} stroke="currentColor" /></>}
      <text x={20} y={gulv + 16} fontSize={10} fill="currentColor">{mm(b)} × {mm(h)} mm{!dor ? ` · ${t("brystning")} ${mm(brystning)}` : ""}</text>
    </svg>
  );
}

/** Navigator: prosjektkart og tegningsbok. */
export function Navigator({ status, tegninger, apne, aktiv, veileder, antallHint = 0, nyttArk, arkMeny }: { status: any; tegninger: { id: string; navn: string; type: string }[]; apne: (f: Fane) => void; aktiv: string; veileder?: ReactNode; antallHint?: number; nyttArk?: () => void; arkMeny?: (id: string, navn: string, x: number, y: number) => void }) {
  const [fane, settFane] = useState<"kart" | "bok" | "veileder">("kart");
  const [lukket, settLukket] = useState<Record<string, boolean>>({});
  // rommenes interiøroppriss er lukket til de åpnes, alt annet er åpent
  const erLukket = (id: string) => (id.startsWith("i:") ? lukket[id] !== false : !!lukket[id]);
  const gren = (id: string, tittel: string, barn: ReactNode) => (
    <li className="va-gren"><button className="va-gren-tittel" onClick={() => settLukket({ ...lukket, [id]: !erLukket(id) })}>{erLukket(id) ? "▸" : "▾"} {tittel}</button>{!erLukket(id) && <ul>{barn}</ul>}</li>
  );
  const blad = (f: Fane, ikon: string) => <li key={f.id} className={aktiv === f.id ? "på" : ""} onClick={() => apne(f)}><span className="va-blad-ikon">{ikon}</span>{f.navn}</li>;
  const etasjer = [...(status?.etasjer || [])].reverse();
  return (
    <div className="va-navigator">
      <div className="va-segment va-full"><button className={fane === "kart" ? "på" : ""} onClick={() => settFane("kart")}>{t("Prosjektkart")}</button><button className={fane === "bok" ? "på" : ""} onClick={() => settFane("bok")}>{t("Tegningsbok")}</button>
        <button className={fane === "veileder" ? "på" : ""} onClick={() => settFane("veileder")}>{t("Veileder")}{antallHint ? <i className="va-merke-tall">{antallHint}</i> : null}</button></div>
      {fane === "veileder" ? veileder : fane === "kart" ? (
        <ul className="va-tre">
          {gren("p", status?.navn || t("Prosjekt"), <>
            {gren("e", t("Etasjer"), etasjer.map((e: any) => blad({ id: "plan:" + e.id, navn: e.navn, modus: "plan", etasje: e.id }, "▭")))}
            {gren("s", t("Snitt"), tegninger.filter((x) => x.type === "snitt").map((x) => blad({ id: "tegning:" + x.id, navn: x.navn, modus: "tegning", tegning: x.id }, "⊟")))}
            {gren("f", t("Fasader"), tegninger.filter((x) => x.type === "fasade").map((x) => blad({ id: "tegning:" + x.id, navn: x.navn, modus: "tegning", tegning: x.id }, "⊡")))}
            {tegninger.some((x) => x.type === "oppriss") && gren("i", t("Interiøroppriss"), (() => {
              const per = new Map<string, { id: string; navn: string }[]>();
              for (const x of tegninger.filter((y) => y.type === "oppriss")) { const [r, v] = x.navn.replace(/^Oppriss\s+/, "").split(" – "); (per.get(r) || per.set(r, []).get(r)!).push({ id: x.id, navn: v || x.navn }); }
              return [...per.entries()].map(([r, l]) => gren("i:" + r, r, l.map((x) => blad({ id: "tegning:" + x.id, navn: x.navn, modus: "tegning", tegning: x.id }, "⊟"))));
            })())}
            {tegninger.some((x) => x.type === "detalj") && gren("d", t("Detaljer"), tegninger.filter((x) => x.type === "detalj").map((x) => blad({ id: "tegning:" + x.id, navn: x.navn, modus: "tegning", tegning: x.id }, "◳")))}
            {gren("a", t("Arbeidsark"), <>
              {(status?.arbeidsark || []).filter((a: any) => !a.kilde).map((a: any) => <li key={a.id} className={aktiv === "plan:" + a.id ? "på" : ""} onClick={() => apne({ id: "plan:" + a.id, navn: a.navn, modus: "plan", etasje: a.id })}
                onContextMenu={(e) => { e.preventDefault(); arkMeny?.(a.id, a.navn, e.clientX, e.clientY); }} title={t("Høyreklikk for å gi nytt navn eller slette")}><span className="va-blad-ikon">▢</span>{a.navn}</li>)}
              {nyttArk && <li className="va-ny" onClick={nyttArk}><span className="va-blad-ikon">+</span>{t("Nytt arbeidsark")}</li>}
            </>)}
            {tegninger.some((x) => x.type === "situasjon") && blad({ id: "tegning:situasjon", navn: t("Situasjonsplan"), modus: "tegning", tegning: "situasjon" }, "▱")}
            {blad({ id: "3d", navn: t("3D-vindu"), modus: "3d" }, "◈")}
            {gren("l", t("Lister og mengder"), <>{blad({ id: "lister", navn: t("Lister"), modus: "lister" }, "☰")}</>)}
            {gren("k", t("Kontroll"), <>{blad({ id: "kontroll", navn: t("Kontroll"), modus: "kontroll" }, "✓")}{blad({ id: "render", navn: t("Render"), modus: "render" }, "☀")}</>)}
          </>)}
        </ul>
      ) : (
        <ul className="va-tre">
          {tegninger.map((x, i) => blad({ id: "tegning:" + x.id, navn: `A${String(i + 1).padStart(2, "0")} ${x.navn}`, modus: "tegning", tegning: x.id }, "▤"))}
        </ul>
      )}
    </div>
  );
}

export type Fane = { id: string; navn: string; modus: "plan" | "3d" | "tegning" | "lister" | "kontroll" | "render"; etasje?: string; tegning?: string };

/** Faner for åpne vinduer, som i ArchiCAD. */
export function Faner({ faner, aktiv, velg, lukk }: { faner: Fane[]; aktiv: string; velg: (f: Fane) => void; lukk: (f: Fane) => void }) {
  const ikon = (m: string) => ({ plan: "▭", "3d": "◈", tegning: "▤", lister: "☰", kontroll: "✓", render: "☀" } as Record<string, string>)[m] || "";
  return (
    <div className="va-faner">
      {faner.map((f) => (
        <div key={f.id} className={"va-fane" + (f.id === aktiv ? " på" : "")} onClick={() => velg(f)} onAuxClick={(e) => { if (e.button === 1) lukk(f); }}>
          <span className="va-fane-ikon">{ikon(f.modus)}</span><span>{f.navn}</span>
          {faner.length > 1 && <button onClick={(e) => { e.stopPropagation(); lukk(f); }} title={t("Lukk")}>×</button>}
        </div>
      ))}
    </div>
  );
}

export type BiblObjekt = { navn: string; deler: any[]; farge: number[] };

/** Plansymbol for et biblioteksobjekt: delene sett ovenfra (bokser som rektangler, sylindre som sirkler). */
export function ObjektSymbol({ o, str = 64 }: { o: BiblObjekt; str?: number }) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const d of o.deler) {
    if (d[0] === "c") { x0 = Math.min(x0, d[1] - d[4]); x1 = Math.max(x1, d[1] + d[4]); y0 = Math.min(y0, d[2] - d[4]); y1 = Math.max(y1, d[2] + d[4]); }
    else { x0 = Math.min(x0, d[0]); x1 = Math.max(x1, d[0] + d[3]); y0 = Math.min(y0, d[1]); y1 = Math.max(y1, d[1] + d[4]); }
  }
  const w = Math.max(x1 - x0, 0.05), h = Math.max(y1 - y0, 0.05);
  const k = (str - 8) / Math.max(w, h);
  const ox = (str - w * k) / 2, oy = (str - h * k) / 2;
  const fyll = `rgb(${o.farge.map((c) => Math.round(c * 255)).join(",")})`;
  // høyeste del tegnes sist, så det som er øverst ligger over
  const deler = [...o.deler].sort((a, b) => (a[0] === "c" ? a[3] + a[5] : a[2] + a[5]) - (b[0] === "c" ? b[3] + b[5] : b[2] + b[5]));
  return (
    <svg width={str} height={str} viewBox={`0 0 ${str} ${str}`} className="va-objsym">
      {deler.map((d, i) => d[0] === "c"
        ? <circle key={i} cx={ox + (d[1] - x0) * k} cy={str - oy - (d[2] - y0) * k} r={d[4] * k} fill={fyll} stroke="currentColor" strokeWidth="0.8" />
        : <rect key={i} x={ox + (d[0] - x0) * k} y={str - oy - (d[1] - y0 + d[4]) * k} width={d[3] * k} height={d[4] * k} fill={fyll} stroke="currentColor" strokeWidth="0.8" />)}
    </svg>
  );
}

/** Biblioteksvelger som i ArchiCAD: pakker til venstre, søk, og objektene som plansymboler med mål. */
export function Objektvelger({ kategorier, verdi, sett }: { kategorier: Record<string, BiblObjekt[]>; verdi: string; sett: (navn: string) => void }) {
  const [apen, settApen] = useState(false);
  const [sok, settSok] = useState("");
  const alle = Object.keys(kategorier);
  const [kat, settKat] = useState<string>("");
  const ref = useRef<HTMLDivElement>(null);
  const [pos, settPos] = useState({ top: 0, left: 0 });
  useEffect(() => { const lukk = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) settApen(false); }; document.addEventListener("mousedown", lukk); return () => document.removeEventListener("mousedown", lukk); }, []);
  const valgt = useMemo(() => { for (const k of alle) { const o = kategorier[k].find((x) => x.navn === verdi); if (o) return { k, o }; } return null; }, [kategorier, verdi]);
  const apne = () => { const r = ref.current?.getBoundingClientRect(); if (r) settPos({ top: r.bottom + 4, left: Math.min(r.left, window.innerWidth - 620) }); settKat(kat || valgt?.k || alle[0] || ""); settApen(!apen); };
  const treff = sok ? alle.flatMap((k) => kategorier[k].filter((o) => (t(o.navn) + " " + o.navn).toLowerCase().includes(sok.toLowerCase()))) : (kategorier[kat] || []);
  const maal = (o: BiblObjekt) => {
    let x1 = 0, y1 = 0, z1 = 0;
    for (const d of o.deler) { if (d[0] === "c") { x1 = Math.max(x1, d[1] + d[4]); y1 = Math.max(y1, d[2] + d[4]); z1 = Math.max(z1, d[3] + d[5]); } else { x1 = Math.max(x1, d[0] + d[3]); y1 = Math.max(y1, d[1] + d[4]); z1 = Math.max(z1, d[2] + d[5]); } }
    return `${mm(x1)} × ${mm(y1)} × ${mm(z1)}`;
  };
  return (
    <div className="va-typevelger" ref={ref}>
      <button className="va-typeknapp" onClick={apne} title={verdi}>
        {valgt ? <ObjektSymbol o={valgt.o} str={20} /> : <span className="va-typeikon" />}
        <span className="va-typenavn">{t(verdi) || t("Velg objekt")}</span><i>▾</i>
      </button>
      {apen && (
        <div className="va-bibl" style={{ position: "fixed", top: pos.top, left: pos.left }}>
          <div className="va-bibl-kat">
            <input autoFocus placeholder={t("Søk i biblioteket")} value={sok} onChange={(e) => settSok(e.target.value)} />
            {alle.map((k) => <button key={k} className={!sok && k === kat ? "på" : ""} onClick={() => { settKat(k); settSok(""); }}>{t(k)}<small>{kategorier[k].length}</small></button>)}
          </div>
          <div className="va-bibl-rutenett">
            {treff.map((o) => (
              <button key={o.navn} className={o.navn === verdi ? "på" : ""} onClick={() => { sett(o.navn); settApen(false); }} title={maal(o) + " mm"}>
                <ObjektSymbol o={o} />
                <span>{t(o.navn)}</span><small>{maal(o)}</small>
              </button>
            ))}
            {!treff.length && <p className="va-tom">{t("Ingen treff")}</p>}
          </div>
        </div>
      )}
    </div>
  );
}

export type MenyPunkt = { navn: string; ikon?: string; tast?: string; gjor?: () => void; av?: boolean; haket?: boolean; skille?: boolean; under?: MenyPunkt[] };

function MenyListe({ punkter, lukk }: { punkter: MenyPunkt[]; lukk: () => void }) {
  const [under, settUnder] = useState<number | null>(null);
  return (
    <div className="va-meny-liste" onMouseDown={(e) => e.stopPropagation()}>
      {punkter.map((p, i) => p.skille ? <div key={i} className="va-meny-skille" /> : (
        <div key={i} className="va-meny-rad" onMouseEnter={() => settUnder(p.under ? i : null)}>
          <button disabled={p.av} onClick={() => { if (p.under) return; lukk(); p.gjor?.(); }}>
            <span className="va-meny-hake">{p.haket ? "✓" : p.ikon ? <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d={p.ikon} /></svg> : ""}</span>
            <span className="va-meny-navn">{p.navn}</span>
            {p.tast && <kbd>{p.tast}</kbd>}{p.under && <span className="va-meny-pil">›</span>}
          </button>
          {p.under && under === i && <div className="va-meny-under"><MenyListe punkter={p.under} lukk={lukk} /></div>}
        </div>
      ))}
    </div>
  );
}

/** Menylinje som i et vanlig skrivebordsprogram: klikk åpner, flytt musen for å bytte meny, Esc lukker. */
export function Menylinje({ menyer }: { menyer: { navn: string; punkter: MenyPunkt[] }[] }) {
  const [apen, settApen] = useState<number | null>(null);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (apen == null) return;
    const lukk = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) settApen(null); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") settApen(null); };
    document.addEventListener("mousedown", lukk); window.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", lukk); window.removeEventListener("keydown", esc); };
  }, [apen]);
  return (
    <nav className="va-menylinje" ref={ref}>
      {menyer.map((m, i) => (
        <div key={m.navn} className="va-meny">
          <button className={apen === i ? "på" : ""} onClick={() => settApen(apen === i ? null : i)} onMouseEnter={() => apen != null && settApen(i)}>{m.navn}</button>
          {apen === i && <MenyListe punkter={m.punkter} lukk={() => settApen(null)} />}
        </div>
      ))}
    </nav>
  );
}

/** Hurtigmeny ved høyreklikk. Holdes innenfor vinduet. */
export function Kontekstmeny({ x, y, punkter, lukk }: { x: number; y: number; punkter: MenyPunkt[]; lukk: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const [pos, settPos] = useState({ x, y });
  useEffect(() => {
    const r = ref.current?.getBoundingClientRect();
    if (r) settPos({ x: Math.min(x, window.innerWidth - r.width - 6), y: Math.min(y, window.innerHeight - r.height - 6) });
    const ut = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) lukk(); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") lukk(); };
    document.addEventListener("mousedown", ut); window.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", ut); window.removeEventListener("keydown", esc); };
  }, [x, y, lukk]);
  return <div ref={ref} className="va-kontekst" style={{ left: pos.x, top: pos.y }}><MenyListe punkter={punkter} lukk={lukk} /></div>;
}
