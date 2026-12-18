// Enhetssystem i skjermbildet: metrisk (mm) eller imperialt (fot og tommer, USA). Modellen er alltid i meter/mm.
export let imperial = false;
export function settImperial(v: boolean) { imperial = v; }
const TOMME = 0.0254, FOT = 0.3048;

function gcd(a: number, b: number): number { return b ? gcd(b, a % b) : a; }
/** 3,81 m -> 12'-6" (nærmeste 1/16 tomme). */
export function fotTommer(m: number, brok = 16): string {
  const neg = m < 0; let t = Math.round((Math.abs(m) / TOMME) * brok) / brok;
  let fot = Math.floor(t / 12); let rest = t - fot * 12; let hel = Math.floor(rest + 1e-9); let teller = Math.round((rest - hel) * brok); let nevner = brok;
  if (teller === brok) { hel += 1; teller = 0; } if (hel === 12) { fot += 1; hel = 0; }
  let s = `${hel}`; if (teller) { const g = gcd(teller, nevner); s += ` ${teller / g}/${nevner / g}`; }
  return (neg ? "-" : "") + `${fot}'-${s}"`;
}
/** Lengde for visning: mm-tall i metrisk, fot og tommer i imperialt. */
export function visLengde(m: number): string { return imperial ? fotTommer(m) : String(Math.round(m * 1000)); }
export function enhetNavn(): string { return imperial ? "" : "mm"; }
/** Leser 12'6", 12' 6 1/2", 6", 3.5', 10ft, 1,2m, 2400 (mm) – til meter. NaN om den ikke kan leses. */
export function tolkLengde(tekst: string): number {
  const s = tekst.trim().replace(/,/g, ".").replace(/″/g, '"').replace(/[′’]/g, "'");
  if (!s) return NaN;
  let m = s.match(/^(-?\d+(?:\.\d+)?)\s*'\s*-?\s*(?:(\d+(?:\.\d+)?)?(?:\s+(\d+)\/(\d+))?\s*"?)?$/);
  if (m && s.includes("'")) { const fot = parseFloat(m[1]); const tom = parseFloat(m[2] || "0") + (m[3] ? parseFloat(m[3]) / parseFloat(m[4]) : 0); return Math.sign(fot || 1) * (Math.abs(fot) * FOT + tom * TOMME); }
  m = s.match(/^(-?\d+(?:\.\d+)?)?(?:\s*(\d+)\/(\d+))?\s*"$/);
  if (m) return (parseFloat(m[1] || "0") + (m[2] ? parseFloat(m[2]) / parseFloat(m[3]) : 0)) * TOMME;
  for (const [suf, k] of [["mm", 0.001], ["cm", 0.01], ["ft", FOT], ["in", TOMME], ["m", 1]] as [string, number][]) if (s.toLowerCase().endsWith(suf)) return parseFloat(s.slice(0, -suf.length)) * k;
  // uten enhet: tommer i imperialt (som i ArchiCAD med fot/tommer), ellers millimeter
  return imperial ? parseFloat(s) * TOMME : parseFloat(s) / 1000;
}
