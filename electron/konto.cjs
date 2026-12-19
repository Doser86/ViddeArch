// ViddeArch – konto og lisens. Brukeren logger inn med MTN-reg-kontoen sin (portalbruker eller egen ViddeArch-konto).
// Backend (api.mtn-reg.no) svarer med en signert lisens (Ed25519) som programmet kontrollerer selv med den innebygde
// offentlige nøkkelen – derfor virker programmet uten nett så lenge lisensen gjelder (7 dager), og lisensen kan ikke
// forfalskes ved å endre fila. Med nett fornyes lisensen stille. Passordet lagres aldri – bare lisensen.
// Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const { app, net } = require("electron");

const API = process.env.VIDDEARCH_API || "https://api.mtn-reg.no/vidde";
const OFFENTLIG_NOKKEL = `-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEAlsj78FljeTMfRCb3X7R/ep6uDNP9ptsz0c6KyUxlRLM=
-----END PUBLIC KEY-----`;
// Kontoene i backend er ikke satt i drift ennå. Så lenge dette er false kan brukeren fortsette uten konto;
// signaturer blir da merket «ikke verifisert konto». Settes til true når backend svarer.
const KONTO_PAAKREVD = false;
const FORNY_ETTER_MS = 6 * 3600 * 1000;

const fil = () => path.join(app.getPath("userData"), "konto.json");
const les = () => { try { return JSON.parse(fs.readFileSync(fil(), "utf8")); } catch { return {}; } };
const skriv = (d) => { fs.mkdirSync(path.dirname(fil()), { recursive: true }); fs.writeFileSync(fil(), JSON.stringify(d), { mode: 0o600 }); };

function kontroller(lisens) {
  // lisens = base64url(payload-json) + "." + base64url(signatur)
  if (typeof lisens !== "string" || !lisens.includes(".")) return null;
  const [p, s] = lisens.split(".");
  try {
    const ok = crypto.verify(null, Buffer.from(p, "utf8"), OFFENTLIG_NOKKEL, Buffer.from(s, "base64url"));
    if (!ok) return null;
    const d = JSON.parse(Buffer.from(p, "base64url").toString("utf8"));
    return d && d.program === "viddearch" ? d : null;
  } catch { return null; }
}

function status() {
  if (process.env.VIDDEARCH_TEST_JS || process.env.VIDDEARCH_KONTO_AV) return { status: "midlertidig", paakrevd: false };
  const d = les();
  const l = d.lisens ? kontroller(d.lisens) : null;
  const naa = Date.now();
  if (!l) return { status: d.midlertidig && !KONTO_PAAKREVD ? "midlertidig" : "ingen", paakrevd: KONTO_PAAKREVD };
  const konto = { brukerId: l.brukerId, navn: l.navn, epost: l.epost, rolle: l.rolle || "", bedrift: l.bedrift || "", orgnr: l.orgnr || "",
    kundeId: l.kundeId || "", plan: l.plan, proveTil: l.proveTil || null, gyldigTil: l.gyldigTil, utstedt: l.utstedt };
  if (naa > Date.parse(l.gyldigTil)) return { status: "utlopt", konto, paakrevd: KONTO_PAAKREVD };
  if (l.plan === "prove" && l.proveTil && naa > Date.parse(l.proveTil)) return { status: "betaling", konto, paakrevd: KONTO_PAAKREVD };
  if (l.plan === "stengt") return { status: "betaling", konto, paakrevd: KONTO_PAAKREVD };
  return { status: "gyldig", konto, paakrevd: KONTO_PAAKREVD };
}

async function post(sti, kropp) {
  let r;
  try {
    r = await net.fetch(API + sti, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(kropp) });
  } catch {
    return { feil: "Får ikke kontakt med MTN-reg. Sjekk nettforbindelsen og prøv igjen." };
  }
  let j = {};
  try { j = await r.json(); } catch { /* tomt svar */ }
  if (r.status === 404) return { feil: "Kontotjenesten er ikke satt i drift ennå." };
  if (!r.ok) return { feil: j.feil || `MTN-reg svarte med feil (${r.status}).` };
  return j;
}

function taImot(j) {
  if (j.feil) return j;
  if (!kontroller(j.lisens)) return { feil: "Svaret fra MTN-reg kunne ikke kontrolleres. Prøv igjen senere." };
  skriv({ lisens: j.lisens, fornyet: Date.now() });
  return status();
}

const maskin = () => crypto.createHash("sha256").update(require("os").hostname() + app.getPath("userData")).digest("hex").slice(0, 16);

async function forny(tving) {
  const d = les();
  if (!d.lisens || !kontroller(d.lisens)) return status();
  if (!tving && Date.now() - (d.fornyet || 0) < FORNY_ETTER_MS) return status();
  const j = await post("/forny", { lisens: d.lisens, maskin: maskin() });
  if (j.lisens) return taImot(j);
  return status();   // uten nett: gammel lisens gjelder til den går ut
}

function registrer(ipcMain) {
  ipcMain.handle("konto.hent", () => status());
  ipcMain.handle("konto.forny", (_e, tving) => forny(!!tving));
  ipcMain.handle("konto.logginn", async (_e, { epost, passord }) => taImot(await post("/innlogging", { epost, passord, program: "viddearch", maskin: maskin() })));
  ipcMain.handle("konto.lag", async (_e, v) => taImot(await post("/registrer", { navn: v.navn, epost: v.epost, passord: v.passord, bedrift: v.bedrift || "",
    orgnr: v.orgnr || "", program: "viddearch", maskin: maskin() })));
  ipcMain.handle("konto.glemt", async (_e, epost) => post("/glemt-passord", { epost }));
  ipcMain.handle("konto.betal", async (_e, plan) => {
    const d = les();
    const j = await post("/betal", { lisens: d.lisens, plan: plan === "aar" ? "aar" : "maned" });
    if (j.url && /^https:\/\//.test(j.url)) { require("electron").shell.openExternal(j.url); return { ok: true }; }
    return j.feil ? j : { feil: "Fikk ingen betalingslenke fra MTN-reg." };
  });
  ipcMain.handle("konto.loggut", () => { skriv({}); return status(); });
  ipcMain.handle("konto.midlertidig", () => { if (KONTO_PAAKREVD) return status(); skriv({ midlertidig: true }); return status(); });
}

module.exports = { registrer, kontroller, status, forny };
