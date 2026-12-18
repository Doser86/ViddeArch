// Fargetemperatur (kelvin) til RGB 0–1 – tilnærming etter svart legeme-kurven (gyldig 1000–40000 K).
export function kelvinTilRgb(k: number): [number, number, number] {
  const t = Math.max(1000, Math.min(40000, k)) / 100;
  let r: number, g: number, b: number;
  if (t <= 66) { r = 255; g = 99.4708025861 * Math.log(t) - 161.1195681661; b = t <= 19 ? 0 : 138.5177312231 * Math.log(t - 10) - 305.0447927307; }
  else { r = 329.698727446 * Math.pow(t - 60, -0.1332047592); g = 288.1221695283 * Math.pow(t - 60, -0.0755148492); b = 255; }
  const c = (x: number) => Math.max(0, Math.min(255, x)) / 255;
  return [c(r), c(g), c(b)];
}
export type Lys = { lumen: number; kelvin: number; paa: boolean; spredning: "rundt" | "ned" | "spot" };
/** Styrke for en three.js-lyskilde ut fra lysstrømmen (800 lm ≈ en vanlig 60 W-pære). */
export const lysStyrke = (lm: number) => (lm / 800) * 6;
