const { contextBridge, ipcRenderer } = require("electron");
contextBridge.exposeInMainWorld("viddeMeny", {
  status: (s) => ipcRenderer.send("meny.status", s),
  onKommando: (cb) => ipcRenderer.on("meny", (_e, id) => cb(id)),
});
contextBridge.exposeInMainWorld("vidde", {
  motor: (cmd, args) => ipcRenderer.invoke("motor", cmd, args),
  motorKlar: () => ipcRenderer.invoke("motor-klar"),
  onMotor: (cb) => ipcRenderer.on("motor-hendelse", (_e, m) => cb(m)),
  aapneDialog: () => ipcRenderer.invoke("fil-aapne"),
  lagreSomDialog: (forslag) => ipcRenderer.invoke("fil-lagre-som", forslag),
  startfil: () => ipcRenderer.invoke("startfil"),
  onAapneFil: (cb) => ipcRenderer.on("aapne-fil", (_e, f) => cb(f)),
  profil: () => ipcRenderer.invoke("profil"),
  settProfil: (p) => ipcRenderer.invoke("sett-profil", p),
  endret: (e, tittel) => ipcRenderer.send("endret", e, tittel),
  lukkEtterLagring: () => ipcRenderer.invoke("lukk-etter-lagring"),
  ekstern: (url) => ipcRenderer.invoke("ekstern", url),
  aapneSti: (sti) => ipcRenderer.invoke("aapne-sti", sti),
  lagreBase64: (sti, data) => ipcRenderer.invoke("lagre-base64", sti, data),
  lagPdf: (ark, forslag) => ipcRenderer.invoke("lag-pdf", ark, forslag),
  bibliotekMappe: () => ipcRenderer.invoke("bibliotek-mappe"),
  lagPdfMappe: (mappe, filer) => ipcRenderer.invoke("lag-pdf-mappe", mappe, filer),
  velgLagre: (filtre, forslag) => ipcRenderer.invoke("velg-lagre", filtre, forslag),
  velgMappe: () => ipcRenderer.invoke("velg-mappe"),
  velgFil: (filtre) => ipcRenderer.invoke("velg-fil", filtre),
  update: {
    check: (manual) => ipcRenderer.invoke("update.check", manual),
    install: () => ipcRenderer.invoke("update.install"),
    skip: (v) => ipcRenderer.invoke("update.skip", v),
    onAvailable: (cb) => ipcRenderer.on("update", (_e, i) => cb(i)),
    onProgress: (cb) => ipcRenderer.on("update-progress", (_e, p) => cb(p)),
  },
});
