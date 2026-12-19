// ViddeArch – hovedprosessen. Starter tegnemotoren (Python + IfcOpenShell) og viser skjermbildet.
// Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
const { app, BrowserWindow, ipcMain, dialog, shell, protocol, net } = require("electron");
const { spawn } = require("node:child_process");
const { pathToFileURL } = require("node:url");
const path = require("node:path");
const fs = require("node:fs");
const readline = require("node:readline");
const { settOppMeny } = require("./meny.cjs");
const updater = require("./updater.cjs");

protocol.registerSchemesAsPrivileged([{ scheme: "app", privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);
const DIST = path.join(__dirname, "..", "dist");
let mainWin = null;
let endret = false; // skjermbildet melder om modellen har ulagrede endringer

// ---------- innstillinger ----------
const PROFIL = () => path.join(app.getPath("userData"), "viddearch.json");
let profilMinne = null;
function profil() { if (profilMinne) return profilMinne; try { profilMinne = JSON.parse(fs.readFileSync(PROFIL(), "utf8")); } catch { profilMinne = {}; } return profilMinne; }
function settProfil(p) { profilMinne = { ...profil(), ...p }; fs.mkdirSync(path.dirname(PROFIL()), { recursive: true }); fs.writeFileSync(PROFIL(), JSON.stringify(profilMinne, null, 2)); return profilMinne; }

// ---------- tegnemotoren ----------
// Ferdig pakket: Python og motoren ligger i resources/. Under utvikling: python3 fra maskinen (VIDDEARCH_PYTHON kan overstyre).
function motorSti() {
  if (app.isPackaged) {
    const res = process.resourcesPath;
    // Linux: python/bin/python3 – Windows: python/python.exe (python-build-standalone)
    const kandidater = process.platform === "win32"
      ? [path.join(res, "python", "python.exe")]
      : ["python3", "python3.12", "python"].map((n) => path.join(res, "python", "bin", n));
    const python = kandidater.find((p) => fs.existsSync(p)) || kandidater[0];
    return { python, skript: path.join(res, "engine", "viddearch_engine.py") };
  }
  return { python: process.env.VIDDEARCH_PYTHON || "python3", skript: path.join(__dirname, "..", "engine", "viddearch_engine.py") };
}
let motor = null; let nesteId = 1; const venter = new Map(); let motorKlar = null;
function startMotor() {
  const { python, skript } = motorSti();
  motor = spawn(python, ["-I", "-u", skript], { stdio: ["pipe", "pipe", "pipe"], env: { ...process.env, PYTHONIOENCODING: "utf-8" } });
  motorKlar = new Promise((res) => {
    const rl = readline.createInterface({ input: motor.stdout, crlfDelay: Infinity });
    rl.on("line", (l) => {
      let m; try { m = JSON.parse(l); } catch { return; }
      if (m.event) { if (m.event === "klar") res(m.data); if (mainWin) mainWin.webContents.send("motor-hendelse", m); return; }
      const v = venter.get(m.id); if (!v) return; venter.delete(m.id);
      if (m.ok) v.res(m.result); else v.rej(Object.assign(new Error(m.error), { spor: m.spor, art: m.art, type: m.type }));
    });
  });
  motor.stderr.on("data", (d) => { if (process.env.VIDDEARCH_LOGG) process.stderr.write(d); });
  motor.on("exit", (kode) => {
    for (const v of venter.values()) v.rej(new Error("Tegnemotoren stoppet"));
    venter.clear();
    if (mainWin && !mainWin.isDestroyed()) mainWin.webContents.send("motor-hendelse", { event: "stoppet", data: { kode } });
  });
  motor.on("error", (e) => { if (mainWin) mainWin.webContents.send("motor-hendelse", { event: "feil", data: { melding: String(e.message) } }); });
}
// De siste kommandoene (bare navn, tid og om de gikk bra) – tas med i en feilrapport så feilen kan gjenskapes
const sisteKommandoer = [];
function loggKommando(cmd, ok, ms) { if (process.env.VIDDEARCH_TID) console.log(`[motor] ${cmd} ${ms} ms`); sisteKommandoer.push({ cmd, ok, ms, t: new Date().toISOString() }); if (sisteKommandoer.length > 40) sisteKommandoer.shift(); }
function tilMotor(cmd, args) {
  return new Promise((res, rej) => {
    if (!motor || motor.exitCode !== null) { rej(new Error("Tegnemotoren kjører ikke")); return; }
    const id = nesteId++; venter.set(id, { res, rej });
    motor.stdin.write(JSON.stringify({ id, cmd, args: args || {} }) + "\n");
  });
}
ipcMain.handle("motor", async (_e, cmd, args) => {
  const t0 = Date.now();
  try { const r = await tilMotor(String(cmd), args); loggKommando(String(cmd), true, Date.now() - t0); return { ok: true, result: r }; }
  catch (e) {
    loggKommando(String(cmd), false, Date.now() - t0);
    const stoppet = !motor || motor.exitCode !== null;
    return { ok: false, error: String(e.message || e), art: stoppet ? "uventet" : (e.art || "uventet"), type: e.type || "", spor: e.spor || "", cmd: String(cmd) };
  }
});

// Bilde (logo) som data-URI, så det følger med i tegningene uten å avhenge av fila senere
ipcMain.handle("velg-bilde", async () => {
  const r = await dialog.showOpenDialog(mainWin, { properties: ["openFile"], filters: [{ name: "Bilde", extensions: ["png", "jpg", "jpeg", "svg"] }] });
  if (r.canceled || !r.filePaths[0]) return null;
  const f = r.filePaths[0]; const ext = path.extname(f).slice(1).toLowerCase();
  if (fs.statSync(f).size > 4 * 1024 * 1024) throw new Error("Bildet er større enn 4 MB");
  const type = ext === "svg" ? "image/svg+xml" : ext === "png" ? "image/png" : "image/jpeg";
  return `data:${type};base64,${fs.readFileSync(f).toString("base64")}`;
});

// ---------- feilrapport ----------
// Samler skjermbilde og teknisk informasjon (ingen modellfil, ingen personopplysninger) når noe uventet skjer.
// Rapporten lagres alltid lokalt. Sendes den, går den til en mottaker i MTN-regs Backend-side som oppretter saken på GitHub
// (nøkkelen til GitHub skal aldri ligge i programmet). Uten mottaker åpnes en ferdig utfylt sak på GitHub i nettleseren.
const FEIL_MOTTAKER = process.env.VIDDEARCH_FEIL_URL || "";
ipcMain.handle("feilrapport-lag", async (_e, info) => {
  const dir = path.join(app.getPath("userData"), "feilrapporter", new Date().toISOString().replace(/[:.]/g, "-"));
  fs.mkdirSync(dir, { recursive: true });
  let bilde = null;
  try { const img = await mainWin.webContents.capturePage(); bilde = path.join(dir, "skjermbilde.png"); fs.writeFileSync(bilde, img.toPNG()); } catch { /* */ }
  const os = require("node:os");
  const rapport = {
    versjon: app.getVersion(), electron: process.versions.electron, plattform: `${process.platform} ${os.release()} ${process.arch}`,
    pakke: process.env.APPIMAGE ? "AppImage" : process.platform === "win32" ? "Windows" : "deb", sprak: profil().sprak || "nb",
    skjerm: (() => { try { const d = require("electron").screen.getPrimaryDisplay(); return `${d.size.width}×${d.size.height} @${d.scaleFactor}`; } catch { return ""; } })(),
    minne: `${Math.round(os.totalmem() / 1e9)} GB`, motorKjorer: !!motor && motor.exitCode === null, tid: new Date().toISOString(),
    sisteKommandoer: sisteKommandoer.slice(-25), ...info,
  };
  fs.writeFileSync(path.join(dir, "rapport.json"), JSON.stringify(rapport, null, 2));
  return { mappe: dir, bilde, rapport };
});
ipcMain.handle("feilrapport-send", async (_e, { mappe, rapport, beskrivelse }) => {
  const tittel = `[Feilrapport ${rapport.versjon}] ${String(rapport.feil || "").slice(0, 80)}`;
  const tekst = [
    beskrivelse ? `**Hva brukeren gjorde:**\n${beskrivelse}\n` : "",
    `**Feil:** ${rapport.feil}`, `**Kommando:** ${rapport.kommando || "–"}  ·  **Type:** ${rapport.type || "–"}`,
    `**Versjon:** ${rapport.versjon} (${rapport.pakke}) · Electron ${rapport.electron} · ${rapport.plattform} · ${rapport.skjerm} · ${rapport.minne} · språk ${rapport.sprak}`,
    `**Modell:** ${rapport.modell || "–"}`,
    "", "**Siste kommandoer:**", "```", ...(rapport.sisteKommandoer || []).map((k) => `${k.t.slice(11, 19)} ${k.ok ? "ok " : "FEIL"} ${k.cmd} (${k.ms} ms)`), "```",
    "", "<details><summary>Teknisk spor</summary>", "", "```", String(rapport.spor || "").slice(-2500), "```", "</details>",
  ].join("\n");
  if (FEIL_MOTTAKER) {
    try {
      const bilde = path.join(mappe, "skjermbilde.png");
      const r = await net.fetch(FEIL_MOTTAKER, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tittel, tekst, rapport, skjermbilde: fs.existsSync(bilde) ? fs.readFileSync(bilde).toString("base64") : null }) });
      if (r.ok) { const d = await r.json().catch(() => ({})); return { sendt: true, lenke: d.lenke || null }; }
    } catch { /* faller tilbake til GitHub i nettleseren */ }
  }
  const url = `https://github.com/Doser86/ViddeArch/issues/new?labels=feilrapport&title=${encodeURIComponent(tittel)}&body=${encodeURIComponent(tekst.slice(0, 6000) + "\n\n_Skjermbildet ligger i mappen som ble åpnet – dra det inn her._")}`;
  await shell.openExternal(url);
  shell.showItemInFolder(path.join(mappe, "skjermbilde.png"));
  return { sendt: false, nettleser: true };
});
ipcMain.handle("motor-klar", async () => motorKlar);
require("./konto.cjs").registrer(ipcMain);

// ---------- filer ----------
const IFC = [{ name: "IFC", extensions: ["ifc"] }];
const PROSJEKT = [{ name: "ViddeArch-prosjekt", extensions: ["vidarch"] }];
const AAPNE = [{ name: "ViddeArch-prosjekt og IFC", extensions: ["vidarch", "ifc"] }, ...PROSJEKT, ...IFC];
ipcMain.handle("fil-aapne", async () => {
  const r = await dialog.showOpenDialog(mainWin, { title: "Åpne", filters: AAPNE, properties: ["openFile"], defaultPath: profil().sistMappe });
  if (r.canceled || !r.filePaths[0]) return null;
  settProfil({ sistMappe: path.dirname(r.filePaths[0]) }); leggTilSist(r.filePaths[0]);
  return r.filePaths[0];
});
ipcMain.handle("fil-lagre-som", async (_e, forslag) => {
  const navn = String(forslag || "Prosjekt").replace(/\.(ifc|vidarch)$/i, "") + ".vidarch";
  const r = await dialog.showSaveDialog(mainWin, { title: "Lagre som", filters: PROSJEKT, defaultPath: path.join(profil().sistMappe || app.getPath("documents"), navn) });
  if (r.canceled || !r.filePath) return null;
  const sti = /\.vidarch$/i.test(r.filePath) ? r.filePath : r.filePath.replace(/\.ifc$/i, "") + ".vidarch";
  settProfil({ sistMappe: path.dirname(sti) }); leggTilSist(sti);
  return sti;
});
function leggTilSist(sti) { const l = [sti, ...(profil().sist || []).filter((s) => s !== sti)].slice(0, 10); settProfil({ sist: l }); }
let startFil = process.argv.slice(1).find((a) => /\.(ifc|vidarch)$/i.test(a) && fs.existsSync(a)) || null;
ipcMain.handle("startfil", () => { const s = startFil; startFil = null; return s; });
ipcMain.handle("profil", () => profil());
ipcMain.handle("sett-profil", (_e, p) => settProfil(p || {}));
ipcMain.on("endret", (_e, e, tittel) => { endret = !!e; if (mainWin && tittel) mainWin.setTitle(tittel); });
// ---------- PDF: arkene (SVG i mm) skrives ut med Chromium sin PDF-motor, én side per ark ----------
async function skrivPdf(filePath, ark) {
  const sider = ark.map((a) => `<section style="width:${a.w}mm;height:${a.h}mm;page-break-after:always;overflow:hidden">${a.svg}</section>`).join("");
  const w0 = ark[0].w, h0 = ark[0].h;
  const html = `<!doctype html><html><head><meta charset="utf-8"><style>@page{size:${w0}mm ${h0}mm;margin:0}html,body{margin:0;padding:0}section svg{width:100%;height:100%;display:block}</style></head><body>${sider}</body></html>`;
  const tmp = path.join(app.getPath("temp"), `viddearch-utskrift-${Date.now()}-${Math.random().toString(36).slice(2)}.html`);
  fs.writeFileSync(tmp, html);
  const pw = new BrowserWindow({ show: false, webPreferences: { offscreen: false } });
  try {
    await pw.loadFile(tmp);
    const pdf = await pw.webContents.printToPDF({ printBackground: true, pageSize: { width: w0 / 25.4, height: h0 / 25.4 }, margins: { marginType: "none" }, preferCSSPageSize: true });
    const sti = /\.pdf$/i.test(filePath) ? filePath : filePath + ".pdf";
    fs.writeFileSync(sti, pdf); return sti;
  } finally { pw.destroy(); fs.rmSync(tmp, { force: true }); }
}
// Byggesøknad: én PDF per tegning i en mappe, med samme navn på fil og tegning
ipcMain.handle("lag-pdf-mappe", async (_e, mappe, filer) => {
  const ut = [];
  for (const f of filer) { const navn = f.navn.replace(/[\\/:*?"<>|]/g, "-"); ut.push(await skrivPdf(path.join(mappe, navn + ".pdf"), f.ark)); }
  return ut;
});
ipcMain.handle("lag-pdf", async (_e, ark, forslag) => {
  const r = process.env.VIDDEARCH_PDF_STI ? { canceled: false, filePath: process.env.VIDDEARCH_PDF_STI }
    : await dialog.showSaveDialog(mainWin, { title: "Lagre PDF", filters: [{ name: "PDF", extensions: ["pdf"] }], defaultPath: path.join(profil().sistMappe || app.getPath("documents"), forslag || "Tegninger.pdf") });
  if (r.canceled || !r.filePath) return null;
  return skrivPdf(r.filePath, ark);
});
ipcMain.handle("bibliotek-mappe", () => { const m = path.join(app.getPath("userData"), "bibliotek"); fs.mkdirSync(m, { recursive: true }); return m; });
ipcMain.handle("velg-lagre", async (_e, filtre, forslag) => {
  const r = await dialog.showSaveDialog(mainWin, { filters: filtre, defaultPath: path.join(profil().sistMappe || app.getPath("documents"), forslag || "Tegning") });
  return r.canceled ? null : r.filePath;
});
ipcMain.handle("velg-fil", async (_e, filtre) => {
  const r = await dialog.showOpenDialog(mainWin, { properties: ["openFile"], filters: filtre, defaultPath: profil().sistMappe || app.getPath("documents") });
  return r.canceled ? null : r.filePaths[0];
});
ipcMain.handle("velg-mappe", async () => {
  const r = await dialog.showOpenDialog(mainWin, { properties: ["openDirectory", "createDirectory"], defaultPath: profil().sistMappe || app.getPath("documents") });
  return r.canceled ? null : r.filePaths[0];
});
ipcMain.handle("lagre-base64", (_e, sti, data) => { fs.writeFileSync(String(sti), Buffer.from(String(data).split(",").pop(), "base64")); return true; });
ipcMain.handle("aapne-sti", (_e, sti) => { const p = String(sti || ""); if (/\.(html?|pdf|xlsx|bcf|xml)$/i.test(p) && fs.existsSync(p)) shell.openPath(p); return true; });
ipcMain.handle("ekstern", (_e, url) => { if (/^https:\/\//.test(String(url))) shell.openExternal(String(url)); return true; });

ipcMain.handle("update.check", async (_e, manual) => { try { const u = await updater.check(); if (u && (manual || profil().updateSkip !== u.version)) return u; } catch (e) { console.log("update-check", e.message); if (manual) return { feil: String(e.message || e) }; } return null; });
ipcMain.handle("update.install", () => updater.install((p) => mainWin && mainWin.webContents.send("update-progress", p)));
ipcMain.handle("update.skip", (_e, v) => { settProfil({ updateSkip: v }); return true; });

const ORD_LUKK = {
  nb: { msg: "Du har endringer som ikke er lagret.", lagre: "Lagre", forkast: "Ikke lagre", avbryt: "Avbryt" },
  en: { msg: "You have unsaved changes.", lagre: "Save", forkast: "Don't save", avbryt: "Cancel" },
  de: { msg: "Es gibt ungespeicherte Änderungen.", lagre: "Speichern", forkast: "Nicht speichern", avbryt: "Abbrechen" },
  pl: { msg: "Masz niezapisane zmiany.", lagre: "Zapisz", forkast: "Nie zapisuj", avbryt: "Anuluj" },
};

function lagVindu() {
  const w = new BrowserWindow({
    width: 1600, height: 960, backgroundColor: "#161925", title: "ViddeArch",
    // Programmet har egen menylinje i vinduet; den innebygde skjules (tastene virker fortsatt).
    autoHideMenuBar: true,
    icon: path.join(__dirname, "..", "build", "icon.png"),
    webPreferences: { preload: path.join(__dirname, "preload.cjs"), contextIsolation: true, nodeIntegration: false },
  });
  if (process.env.VIDDEARCH_DEV) w.loadURL(process.env.VIDDEARCH_DEV); else w.loadURL("app://viddearch/index.html");
  if (process.env.VIDDEARCH_SHOT) setTimeout(async () => {
    try { const img = await w.webContents.capturePage(); fs.writeFileSync(process.env.VIDDEARCH_SHOT, img.toPNG()); console.log("SHOT-OK"); } catch (e) { console.log("shot-feil", e.message); }
    endret = false; app.quit();
  }, Number(process.env.VIDDEARCH_SHOT_MS || 5000));
  if (process.env.VIDDEARCH_TEST_JS) w.webContents.once("did-finish-load", () => setTimeout(() => w.webContents.executeJavaScript(fs.readFileSync(process.env.VIDDEARCH_TEST_JS, "utf8")).catch((e) => console.log("test-feil", e.message)), 2500));
  w.webContents.on("console-message", (_e, lvl, msg) => { if (process.env.VIDDEARCH_LOGG) console.log(`[r${lvl}] ${msg}`); });
  w.on("close", (e) => {
    if (!endret) return;
    const o = ORD_LUKK[profil().sprak] || ORD_LUKK.nb;
    const valg = dialog.showMessageBoxSync(w, { type: "question", buttons: [o.lagre, o.forkast, o.avbryt], defaultId: 0, cancelId: 2, message: o.msg });
    if (valg === 2) { e.preventDefault(); return; }
    if (valg === 0) { e.preventDefault(); w.webContents.send("meny", "lagreOgLukk"); }
  });
  ipcMain.removeHandler("lukk-etter-lagring");
  ipcMain.handle("lukk-etter-lagring", () => { endret = false; w.close(); return true; });
  mainWin = w;
  w.setMenuBarVisibility(false);
  // Ser etter ny versjon ved oppstart, hvert 30. minutt mens programmet står åpent, og når vinduet får fokus igjen (høyst hvert 10. minutt).
  let sistSjekk = 0;
  const sjekk = () => { sistSjekk = Date.now(); return updater.check().then((u) => { if (u && profil().updateSkip !== u.version) w.webContents.send("update", u); }).catch((e) => console.log("upd", e.message)); };
  if ((!process.env.VIDDEARCH_SHOT || process.env.VIDDEARCH_TEST_UPDATE) && !process.env.VIDDEARCH_NOUPDATE) {
    setTimeout(sjekk, 8000); setInterval(sjekk, 30 * 60 * 1000);
    w.on("focus", () => { if (Date.now() - sistSjekk > 10 * 60 * 1000) sjekk(); });
  }
  return w;
}

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on("second-instance", (_e, argv) => {
    const fil = argv.slice(1).find((a) => /\.(ifc|vidarch)$/i.test(a) && fs.existsSync(a));
    if (mainWin) { if (mainWin.isMinimized()) mainWin.restore(); mainWin.focus(); if (fil) mainWin.webContents.send("aapne-fil", fil); }
  });
  app.whenReady().then(() => {
    protocol.handle("app", (req) => {
      const rel = decodeURIComponent(new URL(req.url).pathname).replace(/^\/+/, "") || "index.html";
      const fil = path.normalize(path.join(DIST, rel));
      if (!fil.startsWith(DIST)) return new Response("Ikke tillatt", { status: 403 });
      if (!fs.existsSync(fil)) return new Response("Fant ikke " + rel, { status: 404 });
      return net.fetch(pathToFileURL(fil).toString());
    });
    startMotor();
    settOppMeny({
      navn: "ViddeArch", nettside: "https://github.com/Doser86/ViddeArch", oppdater: updater, bareVisTaster: true,
      visOppdatering: (u) => mainWin && mainWin.webContents.send("update", u),
      fil: [
        { id: "ny", tekst: "Nytt prosjekt", tast: "CmdOrCtrl+N" }, { id: "aapne", tekst: "Åpne …", tast: "CmdOrCtrl+O" }, "-",
        { id: "lagre", tekst: "Lagre", tast: "CmdOrCtrl+S" }, { id: "lagreSom", tekst: "Lagre som …", tast: "Shift+CmdOrCtrl+S" },
      ],
      vis: [{ id: "plan", tekst: "Plan", tast: "F2" }, { id: "3d", tekst: "3D", tast: "F3" }, { id: "tilpass", tekst: "Vis alt", tast: "CmdOrCtrl+Shift+H" }],
      ord: {
        "Nytt prosjekt": { en: "New project", de: "Neues Projekt", pl: "Nowy projekt" },
        "Åpne …": { en: "Open …", de: "Öffnen …", pl: "Otwórz …" },
        Lagre: { en: "Save", de: "Speichern", pl: "Zapisz" },
        "Lagre som …": { en: "Save as …", de: "Speichern unter …", pl: "Zapisz jako …" },
        Plan: { en: "Floor plan", de: "Grundriss", pl: "Rzut" },
        "Vis alt": { en: "Zoom to fit", de: "Alles zeigen", pl: "Pokaż wszystko" },
      },
    });
    lagVindu(); app.on("activate", () => { if (BrowserWindow.getAllWindows().length === 0) lagVindu(); });
  });
  app.on("window-all-closed", () => { try { motor && motor.kill(); } catch { /* */ } if (process.platform !== "darwin") app.quit(); });
}
