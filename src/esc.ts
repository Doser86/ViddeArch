// ViddeArch – Esc lukker den øverste dialogen i hele programmet, også når fokus ikke står inne i dialogen.
// Trykker dialogens Avbryt- eller Lukk-knapp når den finnes, ellers bakgrunnen (som lukker dialogen der det er satt opp).
import { t } from "./i18n";

export function esc(e: KeyboardEvent) {
  if (e.key !== "Escape" || e.defaultPrevented) return;
  const bak = [...document.querySelectorAll<HTMLElement>(".va-dialog-bak")].filter((d) => d.offsetParent !== null || getComputedStyle(d).position === "fixed");
  const topp = bak[bak.length - 1]; if (!topp) return;
  const navn = new Set([t("Avbryt"), t("Lukk"), "Avbryt", "Lukk"]);
  const knapp = [...topp.querySelectorAll<HTMLButtonElement>("button")].reverse().find((b) => navn.has((b.textContent || "").trim()) && !b.disabled);
  e.preventDefault(); e.stopImmediatePropagation();
  if (knapp) { knapp.click(); return; }
  topp.dispatchEvent(new MouseEvent("mousedown", { bubbles: true })); topp.dispatchEvent(new MouseEvent("click", { bubbles: true }));
}
