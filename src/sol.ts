// Solposisjon (NOAA-forenklet, nøyaktig til ca. 0,5° – godt nok for sol- og skyggestudier i byggesaker).
// Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.

/** Solens asimut (grader fra nord, med klokka) og høyde over horisonten (grader) for et tidspunkt og et sted. */
export function solposisjon(tid: Date, breddegrad: number, lengdegrad: number): { asimut: number; hoyde: number } {
  const rad = Math.PI / 180;
  const jd = tid.getTime() / 86400000 + 2440587.5;
  const n = jd - 2451545.0;
  const L = (280.46 + 0.9856474 * n) % 360;
  const g = ((357.528 + 0.9856003 * n) % 360) * rad;
  const lambda = (L + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * rad;
  const eps = (23.439 - 0.0000004 * n) * rad;
  const ra = Math.atan2(Math.cos(eps) * Math.sin(lambda), Math.cos(lambda));
  const dekl = Math.asin(Math.sin(eps) * Math.sin(lambda));
  const gmst = (18.697374558 + 24.06570982441908 * n) % 24;
  const lst = (gmst * 15 + lengdegrad) * rad;
  const H = lst - ra;
  const phi = breddegrad * rad;
  const hoyde = Math.asin(Math.sin(phi) * Math.sin(dekl) + Math.cos(phi) * Math.cos(dekl) * Math.cos(H));
  const asimut = Math.atan2(-Math.sin(H), Math.tan(dekl) * Math.cos(phi) - Math.sin(phi) * Math.cos(H));
  return { asimut: ((asimut / rad) + 360) % 360, hoyde: hoyde / rad };
}

/** Retningen mot sola i prosjektets koordinater. nordvinkel = sann nord målt fra prosjektets +Y (grader, mot klokka). */
export function solretning(asimut: number, hoyde: number, nordvinkel: number): [number, number, number] {
  const rad = Math.PI / 180; const a = nordvinkel * rad;
  const N = [-Math.sin(a), Math.cos(a)], E = [Math.cos(a), Math.sin(a)];
  const az = asimut * rad, h = hoyde * rad;
  const x = (N[0] * Math.cos(az) + E[0] * Math.sin(az)) * Math.cos(h);
  const y = (N[1] * Math.cos(az) + E[1] * Math.sin(az)) * Math.cos(h);
  return [x, y, Math.sin(h)];
}
