// ViddeArch – musepekeren følger verktøyet: pipette, sprøyte, malebøtte, saks og så videre som egne pekere,
// trådkors for verktøy som tegner, og vanlig peker for Velg. Tegnet med hvit kant så pekeren synes på lys og mørk bakgrunn.
const svg = (sti: string, x: number, y: number, fallback = "crosshair") => {
  const s = `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke-linecap="round" stroke-linejoin="round">`
    + `<g stroke="#fff" stroke-width="4">${sti}</g><g stroke="#111" stroke-width="1.7">${sti}</g></svg>`;
  return `url("data:image/svg+xml,${encodeURIComponent(s)}") ${x} ${y}, ${fallback}`;
};

const PIPETTE = svg('<path d="M3 21l1.2-3.2L12 10l2 2-7.8 7.8z"/><path d="M11 9l4 4"/><path d="M13 11l3.5-3.5"/><path d="M14.5 5.5a2.5 2.5 0 0 1 4 4l-2 2-4-4z"/>', 3, 21);
const SPROYTE = svg('<path d="M4 20l3-3"/><path d="M7 17l-1-1 9-9 3 3-9 9z"/><path d="M14 4l6 6"/><path d="M17 7l3-3"/><path d="M9 12l1.5 1.5M11.5 9.5L13 11"/>', 4, 20);
const BOTTE = svg('<path d="M4 11l7-7 8 8-7 7z"/><path d="M4 11h15"/><path d="M20 15c0 1.5 1 2.5 1 3.5a1 1 0 0 1-2 0c0-1 1-2 1-3.5z"/><path d="M8 2l3 2"/>', 20, 20);
const SAKS = svg('<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M8.2 7.8L20 19M8.2 16.2L20 5"/>', 12, 12);
const KNIV = svg('<path d="M3 21L14 10"/><path d="M14 10l6-6c1 1 1 3 0 4l-4 4z"/>', 3, 21);
const ROTER = svg('<path d="M12 4a8 8 0 1 1-7.4 5"/><path d="M4 4v5h5"/><path d="M12 11v2M11 12h2"/>', 12, 12);
const SPEIL = svg('<path d="M12 2v20"/><path d="M9 6L3 18h6z"/><path d="M15 6l6 12h-6z"/>', 12, 12);
const FORLENG = svg('<path d="M2 12h14"/><path d="M12 8l4 4-4 4"/><path d="M20 4v16"/>', 20, 12);
const VELG_OG_KOPI = "copy";

const KURSOR: Partial<Record<string, string>> = {
  velg: "default", pipette: PIPETTE, sproyte: SPROYTE, malflate: BOTTE, trim: SAKS, del: KNIV,
  roter: ROTER, speil: SPEIL, forleng: FORLENG, flytt: "move", kopier: VELG_OG_KOPI, tekst: "text",
};

/** CSS-pekeren for et verktøy (trådkors for alt som tegner eller peker ut et punkt). */
export function kursorFor(verktoy: string): string {
  return KURSOR[verktoy] ?? "crosshair";
}
