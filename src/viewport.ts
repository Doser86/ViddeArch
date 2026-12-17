// Tegneflaten: plan og 3D med three.js. Z peker opp, som i IFC, og alle mål er i meter.
// Tegner bare når noe har endret seg, så den er rolig på svake PC-er.
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);

export type ElementPakke = {
  id: string; klasse: string; navn: string; etasje: string | null;
  v: string; f: string; m: string; mat: { farge: number[]; gjennomsiktig: number; navn: string }[];
  akse?: [number, number, number, number]; tykkelse?: number; y0?: number; kote?: number;
  rom?: { nummer: string; navn: string; areal: number | null };
  ref?: string;
};
export type Verktoy = "velg" | "vegg" | "dekke" | "dor" | "vindu" | "flytt" | "kopier" | "roter" | "soyle" | "bjelke" | "tak" | "trapp" | "rekkverk" | "rom" | "objekt" | "maal" | "tekst" | "snitt" | "elektro" | "kabel" | "kanal" | "ror" | "ventil" | "aggregat" | "sky";
export type Hendelser = {
  velg: (ids: string[]) => void;
  hint: (tekst: string) => void;
  koordinat: (x: number, y: number) => void;
  vegg: (p1: [number, number], p2: [number, number]) => Promise<void>;
  /** Et verktøy er ferdig med punktene sine (dekke, tak, søyle, trapp, rekkverk, rom, objekt). */
  ferdig: (verktoy: Verktoy, punkter: [number, number][]) => Promise<void>;
  aapning: (vegg: string, avstand: number, speil: boolean) => Promise<void>;
  flytt: (ids: string[], dx: number, dy: number, kopi: boolean) => Promise<void>;
  roter: (ids: string[], vinkel: number, senter: [number, number]) => Promise<void>;
  annotasjon: (art: "maal" | "tekst" | "snitt" | "sky", punkter: [number, number][]) => Promise<void>;
  lengdeBuffer: (tekst: string) => void;
};

const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);

function fraB64<T extends Float32Array | Uint32Array | Int32Array>(s: string, C: { new (b: ArrayBuffer): T }): T {
  const bin = atob(s); const u = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  return new C(u.buffer);
}

type Element = { pakke: ElementPakke; gruppe: THREE.Group; masker: THREE.Mesh[]; kanter: THREE.LineSegments | null };

export class Tegneflate {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private modell = new THREE.Group();
  private hjelp = new THREE.Group();
  private perspektiv: THREE.PerspectiveCamera;
  private orto: THREE.OrthographicCamera;
  private kontroll3d: OrbitControls;
  private kontrollPlan: OrbitControls;
  private elementer = new Map<string, Element>();
  private matCache = new Map<string, THREE.Material>();
  private bakMat = new THREE.MeshBasicMaterial({ color: 0x3b3f58, side: THREE.BackSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
  private valgtMat = new THREE.MeshLambertMaterial({ color: 0x8b8ff8, transparent: true, opacity: 0.85 });
  private kantMat = new THREE.LineBasicMaterial({ color: 0x1b1e2b });
  private kutt = new THREE.Plane(new THREE.Vector3(0, 0, -1), 1.2);
  private rutenett: THREE.GridHelper;
  private ray = new THREE.Raycaster();
  private skalRendre = true;
  private stoppet = false;
  private obs: ResizeObserver;

  modus: "plan" | "3d" = "plan";
  etasje: { id: string; kote: number; hoyde: number } | null = null;
  verktoy: Verktoy = "velg";
  valgt = new Set<string>();
  festRutenett = false;
  // pågående tegning
  private punkter: THREE.Vector3[] = [];
  private markor = new THREE.Vector3();
  private lengdeTekst = "";
  private forhand: THREE.Object3D | null = null;
  private festMerke: THREE.Mesh;
  private aapningForslag: { vegg: string; avstand: number; speil: boolean } | null = null;
  aapningBredde = 1.0;
  private merkelapp: HTMLDivElement;
  private etiketter: HTMLDivElement;
  visRom3d = false;
  private romMat = new THREE.MeshBasicMaterial({ color: 0x8b5cf6, transparent: true, opacity: 0.18, depthWrite: false, side: THREE.DoubleSide });
  private shift = false;

  constructor(private vert: HTMLElement, private h: Hendelser) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.localClippingEnabled = false;
    vert.appendChild(this.renderer.domElement);
    this.merkelapp = document.createElement("div");
    this.merkelapp.className = "va-merkelapp";
    vert.appendChild(this.merkelapp);
    this.etiketter = document.createElement("div");
    this.etiketter.className = "va-etiketter";
    vert.appendChild(this.etiketter);

    this.perspektiv = new THREE.PerspectiveCamera(45, 1, 0.05, 5000);
    this.perspektiv.position.set(25, -30, 20);
    this.orto = new THREE.OrthographicCamera(-10, 10, 10, -10, -1000, 1000);
    this.orto.position.set(0, 0, 500);
    this.orto.up.set(0, 1, 0);
    this.orto.lookAt(0, 0, 0);

    this.kontroll3d = new OrbitControls(this.perspektiv, this.renderer.domElement);
    this.kontroll3d.enableDamping = false;
    this.kontroll3d.addEventListener("change", () => this.rendre());
    this.kontrollPlan = new OrbitControls(this.orto, this.renderer.domElement);
    this.kontrollPlan.enableRotate = false;
    this.kontrollPlan.screenSpacePanning = true;
    this.kontrollPlan.mouseButtons = { LEFT: -1 as unknown as THREE.MOUSE, MIDDLE: THREE.MOUSE.PAN, RIGHT: THREE.MOUSE.PAN };
    this.kontrollPlan.zoomToCursor = true;
    this.kontrollPlan.addEventListener("change", () => this.rendre());
    this.kontroll3d.mouseButtons = { LEFT: THREE.MOUSE.ROTATE, MIDDLE: THREE.MOUSE.PAN, RIGHT: THREE.MOUSE.PAN };
    this.kontroll3d.zoomToCursor = true;

    this.scene.add(this.modell, this.hjelp);
    this.scene.add(new THREE.AmbientLight(0xffffff, 1.4));
    const sol = new THREE.DirectionalLight(0xffffff, 1.6); sol.position.set(30, -40, 60); this.scene.add(sol);
    const mot = new THREE.DirectionalLight(0xffffff, 0.5); mot.position.set(-30, 40, 20); this.scene.add(mot);

    this.rutenett = new THREE.GridHelper(200, 200, 0x6366f1, 0x6366f1);
    this.rutenett.rotation.x = Math.PI / 2;
    (this.rutenett.material as THREE.Material).transparent = true;
    (this.rutenett.material as THREE.Material).opacity = 0.12;
    this.hjelp.add(this.rutenett);

    this.festMerke = new THREE.Mesh(new THREE.RingGeometry(0.06, 0.1, 24), new THREE.MeshBasicMaterial({ color: 0x38bdf8, depthTest: false }));
    this.festMerke.renderOrder = 10; this.festMerke.visible = false; this.hjelp.add(this.festMerke);

    const c = this.renderer.domElement;
    c.addEventListener("pointermove", (e) => this.peker(e));
    c.addEventListener("pointerdown", (e) => this.klikk(e));
    c.addEventListener("contextmenu", (e) => { e.preventDefault(); this.avsluttTegning(); });
    window.addEventListener("keydown", this.tast);
    window.addEventListener("keyup", this.tastOpp);
    this.obs = new ResizeObserver(() => this.storrelse());
    this.obs.observe(vert);
    this.storrelse();
    this.settModus("plan");
    const loop = () => { if (this.stoppet) return; if (this.skalRendre) { this.skalRendre = false; this.tegn(); } requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  }

  dispose() {
    this.stoppet = true; this.obs.disconnect();
    window.removeEventListener("keydown", this.tast); window.removeEventListener("keyup", this.tastOpp);
    this.renderer.dispose(); this.vert.innerHTML = "";
  }

  settTema(mork: boolean) {
    this.renderer.setClearColor(mork ? 0x131521 : 0xf8fafc);
    this.kantMat.color.set(mork ? 0x0b0d14 : 0x1b1e2b);
    this.bakMat.color.set(mork ? 0x4a4f6e : 0x3b3f58);
    this.rendre();
  }

  rendre() { this.skalRendre = true; }
  /** Skjermpunkt (klientkoordinater) for et punkt i modellen – brukes av testene. */
  tilSkjerm(x: number, y: number, z = this.etasje?.kote ?? 0) {
    const v = new THREE.Vector3(x, y, z).project(this.kamera()); const r = this.renderer.domElement.getBoundingClientRect();
    return { x: r.left + ((v.x + 1) / 2) * r.width, y: r.top + ((1 - v.y) / 2) * r.height };
  }
  private kamera() { return this.modus === "plan" ? this.orto : this.perspektiv; }

  private storrelse() {
    const w = this.vert.clientWidth || 1, hh = this.vert.clientHeight || 1;
    this.renderer.setSize(w, hh, false);
    this.renderer.domElement.style.width = w + "px"; this.renderer.domElement.style.height = hh + "px";
    this.perspektiv.aspect = w / hh; this.perspektiv.updateProjectionMatrix();
    const halv = (this.orto.top - this.orto.bottom) / 2;
    const cy = (this.orto.top + this.orto.bottom) / 2, cx = (this.orto.left + this.orto.right) / 2;
    this.orto.left = cx - halv * (w / hh); this.orto.right = cx + halv * (w / hh); this.orto.top = cy + halv; this.orto.bottom = cy - halv;
    this.orto.updateProjectionMatrix();
    this.rendre();
  }

  private tegn() {
    const kam = this.kamera();
    if (this.modus === "plan" && this.etasje) {
      this.kutt.constant = this.etasje.kote + 1.2;
      this.renderer.clippingPlanes = [this.kutt];
    } else this.renderer.clippingPlanes = [];
    this.renderer.render(this.scene, kam);
    this.oppdaterMerkelapp();
    this.oppdaterEtiketter();
  }

  // ---------- modus og etasje ----------
  settModus(m: "plan" | "3d") {
    this.modus = m;
    this.kontroll3d.enabled = m === "3d";
    this.kontrollPlan.enabled = m === "plan";
    this.oppdaterSynlighet();
    this.rendre();
  }
  settEtasje(e: { id: string; kote: number; hoyde: number } | null) {
    this.etasje = e;
    this.rutenett.position.z = e ? e.kote : 0;
    this.avsluttTegning();
    this.oppdaterSynlighet();
    this.rendre();
  }
  private oppdaterSynlighet() {
    for (const el of this.elementer.values()) {
      const rom = el.pakke.klasse === "IfcSpace";
      el.gruppe.visible = this.modus === "3d" ? (!rom || this.visRom3d) : (!this.etasje || el.pakke.etasje === this.etasje.id);
      if (el.pakke.ref && this.skjulteRef.has(el.pakke.ref)) el.gruppe.visible = false;
    }
    this.rutenett.visible = this.modus === "plan";
    this.annoGruppe.visible = this.modus === "plan";
    if (this.underlagObj) { this.underlagObj.visible = this.modus === "plan"; this.underlagObj.position.z = (this.etasje?.kote ?? 0) + 0.002; }
  }

  // ---------- elementer ----------
  private materiale(farge: number[], gjennomsiktig: number) {
    const key = farge.map((x) => x.toFixed(3)).join(",") + "|" + gjennomsiktig.toFixed(2);
    let m = this.matCache.get(key);
    if (!m) {
      m = new THREE.MeshLambertMaterial({
        color: new THREE.Color(farge[0], farge[1], farge[2]), side: THREE.FrontSide,
        transparent: gjennomsiktig > 0.01, opacity: 1 - gjennomsiktig, depthWrite: gjennomsiktig < 0.5,
        polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1,
      });
      this.matCache.set(key, m);
    }
    return m;
  }

  leggTil(liste: ElementPakke[]) {
    for (const p of liste) {
      this.fjern([p.id], false);
      const v = fraB64(p.v, Float32Array), f = fraB64(p.f, Uint32Array), mi = fraB64(p.m, Int32Array);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(v, 3));
      // Sorter trekantene etter materiale så hvert materiale blir én gruppe
      const antall = f.length / 3; const rek = new Uint32Array(f.length);
      const orden = Array.from({ length: antall }, (_, i) => i).sort((a, b) => (mi[a] ?? 0) - (mi[b] ?? 0));
      let start = 0; let forrige = orden.length ? mi[orden[0]] ?? 0 : 0;
      orden.forEach((tri, i) => {
        rek[i * 3] = f[tri * 3]; rek[i * 3 + 1] = f[tri * 3 + 1]; rek[i * 3 + 2] = f[tri * 3 + 2];
        const m = mi[tri] ?? 0;
        if (m !== forrige) { geo.addGroup(start * 3, (i - start) * 3, Math.max(0, forrige)); start = i; forrige = m; }
      });
      if (antall) geo.addGroup(start * 3, (antall - start) * 3, Math.max(0, forrige));
      geo.setIndex(new THREE.BufferAttribute(rek, 1));
      geo.computeVertexNormals();
      geo.computeBoundingSphere();
      const erRom = p.klasse === "IfcSpace";
      const mats = p.ref ? [this.refMat] : erRom ? [this.romMat] : p.mat.length ? p.mat.map((m) => this.materiale(m.farge, m.gjennomsiktig)) : [this.materiale([0.8, 0.8, 0.8], 0)];
      const gruppe = new THREE.Group(); gruppe.userData.id = p.id;
      const mesh = new THREE.Mesh<THREE.BufferGeometry, THREE.Material | THREE.Material[]>(geo, erRom ? this.romMat : mats); mesh.userData.id = p.id;
      const masker: THREE.Mesh[] = [mesh];
      gruppe.add(mesh);
      if (p.ref) { geo.clearGroups(); mesh.material = this.refMat; }
      if (!erRom && !p.ref) { const bak = new THREE.Mesh(geo, this.bakMat); bak.userData.id = p.id; bak.renderOrder = -1; gruppe.add(bak); masker.push(bak); }
      else mesh.renderOrder = 2;
      let kanter: THREE.LineSegments | null = null;
      if (antall < 60000 && !erRom) { kanter = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 25), p.ref ? this.refKant : this.kantMat); gruppe.add(kanter); }
      mesh.userData.base = mesh.material;
      this.modell.add(gruppe);
      const el: Element = { pakke: p, gruppe, masker, kanter };
      this.elementer.set(p.id, el);
      if (this.valgt.has(p.id)) this.markerValgt(el, true);
      else if (this.farger) this.brukFarge(el);
    }
    this.oppdaterSynlighet();
    this.rendre();
  }

  fjern(ids: string[], rendre = true) {
    for (const id of ids) {
      const el = this.elementer.get(id); if (!el) continue;
      this.modell.remove(el.gruppe);
      el.gruppe.traverse((o) => { if ((o as THREE.Mesh).geometry) (o as THREE.Mesh).geometry.dispose(); });
      this.elementer.delete(id);
    }
    if (rendre) this.rendre();
  }

  tom() { this.fjern([...this.elementer.keys()]); this.valgt.clear(); this.h.velg([]); }

  private valgtBak = new THREE.MeshBasicMaterial({ color: 0x6366f1, side: THREE.BackSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
  private markerValgt(el: Element, ja: boolean) {
    el.masker.forEach((m, i) => {
      if (ja) { if (!m.userData.orig) m.userData.orig = m.material; m.material = i === 0 ? this.valgtMat : this.valgtBak; }
      else if (m.userData.orig) { m.material = m.userData.orig; delete m.userData.orig; }
    });
    if (!ja && this.farger) this.brukFarge(el);
  }
  settValgt(ids: string[]) {
    for (const id of this.valgt) { const el = this.elementer.get(id); if (el) this.markerValgt(el, false); }
    this.valgt = new Set(ids);
    for (const id of this.valgt) { const el = this.elementer.get(id); if (el) this.markerValgt(el, true); }
    this.h.velg([...this.valgt]);
    this.rendre();
  }

  // ---------- kontroll (steg 5) ----------
  private refMat = new THREE.MeshLambertMaterial({ color: 0x9ca3c9, transparent: true, opacity: 0.28, depthWrite: false });
  private refKant = new THREE.LineBasicMaterial({ color: 0x6b7194, transparent: true, opacity: 0.5 });
  private skjulteRef = new Set<string>();
  private farger: Map<string, THREE.Material> | null = null;
  private spokelse = false;
  private spokMat = new THREE.MeshLambertMaterial({ color: 0xc7cbe0, transparent: true, opacity: 0.12, depthWrite: false });
  private fargeCache = new Map<number, THREE.Material>();
  private brukFarge(el: Element) {
    const m = el.masker[0]; if (!m || el.pakke.ref && !this.farger?.has(el.pakke.id)) return;
    const f = this.farger?.get(el.pakke.id);
    m.material = f || (this.spokelse && !el.pakke.ref ? this.spokMat : m.userData.base);
    el.masker.slice(1).forEach((b) => { b.visible = !(this.spokelse && !f); });
    if (el.kanter) el.kanter.visible = !(this.spokelse && !f);
  }
  /** Farger deler (id -> farge). spokelse: alt annet vises nesten gjennomsiktig. null tilbakestiller. */
  settFarger(farger: Record<string, number> | null, spokelse = false) {
    this.farger = farger ? new Map(Object.entries(farger).map(([id, c]) => {
      if (!this.fargeCache.has(c)) this.fargeCache.set(c, new THREE.MeshLambertMaterial({ color: c }));
      return [id, this.fargeCache.get(c)!];
    })) : null;
    this.spokelse = !!farger && spokelse;
    for (const el of this.elementer.values()) {
      if (this.valgt.has(el.pakke.id)) continue;
      if (this.farger) this.brukFarge(el);
      else { const m = el.masker[0]; if (m?.userData.base) m.material = m.userData.base; el.masker.slice(1).forEach((b) => { b.visible = true; }); if (el.kanter) el.kanter.visible = true; }
    }
    this.rendre();
  }
  settRefSynlig(rid: string, synlig: boolean) { synlig ? this.skjulteRef.delete(rid) : this.skjulteRef.add(rid); this.oppdaterSynlighet(); this.rendre(); }
  fjernRef(rid: string) { this.fjern([...this.elementer.keys()].filter((id) => id.startsWith(`ref:${rid}:`))); }
  kameraInfo() {
    const k = this.perspektiv; const dir = new THREE.Vector3(); k.getWorldDirection(dir);
    return { pos: k.position.toArray(), dir: dir.toArray(), up: k.up.toArray(), fov: k.fov };
  }
  settKamera(k: { pos: number[]; dir: number[]; up?: number[]; fov?: number }) {
    if (this.modus !== "3d") this.settModus("3d");
    const p = new THREE.Vector3().fromArray(k.pos); const d = new THREE.Vector3().fromArray(k.dir).normalize();
    this.perspektiv.position.copy(p); if (k.fov) this.perspektiv.fov = k.fov;
    this.perspektiv.near = 0.05; this.perspektiv.far = 5000; this.perspektiv.updateProjectionMatrix();
    this.kontroll3d.target.copy(p.clone().addScaledVector(d, 5)); this.kontroll3d.update(); this.rendre();
  }
  /** Ser på et punkt fra skrått over, i 3D. */
  visPunkt(pt: number[], avstand = 6) {
    if (this.modus !== "3d") this.settModus("3d");
    const m = new THREE.Vector3().fromArray(pt); const r = new THREE.Vector3(0.75, -1, 0.7).normalize();
    this.perspektiv.position.copy(m).addScaledVector(r, avstand); this.perspektiv.near = 0.05; this.perspektiv.far = 5000; this.perspektiv.updateProjectionMatrix();
    this.kontroll3d.target.copy(m); this.kontroll3d.update(); this.rendre();
  }
  /** Delene til fotorealistisk render: geometri og materialer (bare synlige bygningsdeler, ikke rom og referanser). */
  renderDeler() {
    const ut: { geo: THREE.BufferGeometry; mat: ElementPakke["mat"]; klasse: string }[] = [];
    for (const el of this.elementer.values()) {
      if (el.pakke.ref || /IfcSpace|IfcAnnotation|IfcOpening|IfcSite/.test(el.pakke.klasse)) continue;
      ut.push({ geo: el.masker[0].geometry, mat: el.pakke.mat, klasse: el.pakke.klasse });
    }
    return ut;
  }
  kameraMal() { return { pos: this.perspektiv.position.clone(), mal: this.kontroll3d.target.clone(), fov: this.perspektiv.fov }; }
  /** Bilde av det som vises nå (PNG som data-URL). */
  bilde(): string { this.tegn(); return this.renderer.domElement.toDataURL("image/png"); }
  /** Midtpunktet av delene (for å se på dem). */
  midtAv(ids: string[]): number[] | null {
    const b = new THREE.Box3(); for (const id of ids) { const el = this.elementer.get(id); if (el) b.union(new THREE.Box3().setFromObject(el.gruppe)); }
    return b.isEmpty() ? null : b.getCenter(new THREE.Vector3()).toArray();
  }

  tilpass() {
    // Ser bort fra enkeltdeler langt unna resten (tomt, landmåling, glemte objekter i origo)
    const bokser: THREE.Box3[] = [];
    for (const el of this.elementer.values()) if (el.gruppe.visible && !/IfcSite|IfcAnnotation|IfcGrid/.test(el.pakke.klasse)) bokser.push(new THREE.Box3().setFromObject(el.gruppe));
    const midter = bokser.map((b) => b.getCenter(new THREE.Vector3()));
    const med = (k: "x" | "y" | "z") => { const l = midter.map((v) => v[k]).sort((a, b) => a - b); return l[Math.floor(l.length / 2)] ?? 0; };
    const m0 = new THREE.Vector3(med("x"), med("y"), med("z"));
    const avst = midter.map((v) => v.distanceTo(m0)).sort((a, b) => a - b);
    const grense = Math.max(20, (avst[Math.floor(avst.length * 0.9)] ?? 0) * 3);
    const boks = new THREE.Box3();
    bokser.forEach((b, i) => { if (midter[i].distanceTo(m0) <= grense) boks.union(b); });
    if (boks.isEmpty()) boks.set(new THREE.Vector3(-8, -8, 0), new THREE.Vector3(8, 8, 3));
    const midt = boks.getCenter(new THREE.Vector3()); const str = boks.getSize(new THREE.Vector3());
    if (this.modus === "plan") {
      const w = this.vert.clientWidth || 1, hh = this.vert.clientHeight || 1;
      const halv = Math.max(str.y / 2, (str.x / 2) * (hh / w)) * 1.15 + 1;
      this.orto.zoom = 1;
      this.orto.left = -halv * (w / hh); this.orto.right = halv * (w / hh); this.orto.top = halv; this.orto.bottom = -halv;
      this.orto.position.set(midt.x, midt.y, 500); this.kontrollPlan.target.set(midt.x, midt.y, 0);
      this.orto.updateProjectionMatrix(); this.kontrollPlan.update();
    } else {
      const r = Math.max(str.length() / 2, 3);
      const avst = r / Math.sin((this.perspektiv.fov * Math.PI) / 360) * 1.05;
      const retning = new THREE.Vector3(0.75, -1, 0.7).normalize();
      this.perspektiv.position.copy(midt).addScaledVector(retning, avst);
      this.perspektiv.near = Math.max(0.05, avst / 1000); this.perspektiv.far = avst * 20; this.perspektiv.updateProjectionMatrix();
      this.kontroll3d.target.copy(midt); this.kontroll3d.update();
    }
    this.rendre();
  }

  private annoGruppe = new THREE.Group();
  private annoTekster: { p: THREE.Vector3; tekst: string }[] = [];
  settAnnotasjoner(liste: { art: string; punkter: number[][]; tekst: string }[]) {
    this.hjelp.remove(this.annoGruppe);
    this.annoGruppe.traverse((o) => { const g = (o as THREE.Mesh).geometry; if (g) g.dispose(); });
    this.annoGruppe = new THREE.Group(); this.annoTekster = [];
    const z = (this.etasje?.kote ?? 0) + 0.05; const mat = new THREE.LineBasicMaterial({ color: 0x38bdf8, depthTest: false });
    const rodMat = new THREE.LineBasicMaterial({ color: 0xef4444, depthTest: false });
    const linjeRod = (a: number[], b: number[]) => { const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(a[0], a[1], z), new THREE.Vector3(b[0], b[1], z)]), rodMat); l.renderOrder = 8; this.annoGruppe.add(l); };
    const linje = (a: number[], b: number[]) => { const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(a[0], a[1], z), new THREE.Vector3(b[0], b[1], z)]), mat); l.renderOrder = 8; this.annoGruppe.add(l); };
    for (const a of liste) {
      if (a.art === "maal" && a.punkter.length === 3) {
        const [p, q, r] = a.punkter; const dx = q[0] - p[0], dy = q[1] - p[1]; const L = Math.hypot(dx, dy); if (L < 1e-6) continue;
        const nx = -dy / L, ny = dx / L; const off = (r[0] - p[0]) * nx + (r[1] - p[1]) * ny;
        const p2 = [p[0] + nx * off, p[1] + ny * off], q2 = [q[0] + nx * off, q[1] + ny * off];
        linje(p2, q2); linje(p, p2); linje(q, q2);
        this.annoTekster.push({ p: new THREE.Vector3((p2[0] + q2[0]) / 2, (p2[1] + q2[1]) / 2, z), tekst: String(Math.round(L * 1000)) });
      } else if (a.art === "sky" && a.punkter.length >= 3) {
        for (let i = 0; i < a.punkter.length; i++) linjeRod(a.punkter[i], a.punkter[(i + 1) % a.punkter.length]);
        this.annoTekster.push({ p: new THREE.Vector3(a.punkter[0][0], a.punkter[0][1], z), tekst: "△ " + a.tekst });
      } else if (a.art === "tekst" && a.punkter.length) this.annoTekster.push({ p: new THREE.Vector3(a.punkter[0][0], a.punkter[0][1], z), tekst: a.tekst });
    }
    this.hjelp.add(this.annoGruppe); this.oppdaterSynlighet(); this.rendre();
  }

  private underlagObj: THREE.Object3D | null = null;
  /** Underlag i planen: linjer fra DWG/DXF (meter) eller et bilde av en PDF-side. */
  settUnderlag(u: null | { linjer?: Float32Array; bilde?: HTMLCanvasElement; bredde?: number; hoyde?: number; x: number; y: number; rot: number; skala: number; synlighet: number }) {
    if (this.underlagObj) { this.hjelp.remove(this.underlagObj); this.underlagObj.traverse((o) => { const m = o as THREE.Mesh; m.geometry?.dispose(); (m.material as THREE.Material)?.dispose?.(); }); this.underlagObj = null; }
    if (u) {
      const g = new THREE.Group();
      if (u.linjer) {
        const pos = new Float32Array((u.linjer.length / 2) * 3);
        for (let i = 0, j = 0; i < u.linjer.length; i += 2, j += 3) { pos[j] = u.linjer[i]; pos[j + 1] = u.linjer[i + 1]; pos[j + 2] = 0; }
        const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
        g.add(new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: 0xf59e0b, transparent: true, opacity: u.synlighet, depthTest: false })));
      } else if (u.bilde && u.bredde && u.hoyde) {
        const tex = new THREE.CanvasTexture(u.bilde); tex.colorSpace = THREE.SRGBColorSpace;
        const m = new THREE.Mesh(new THREE.PlaneGeometry(u.bredde, u.hoyde), new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: u.synlighet, depthTest: false }));
        m.position.set(u.bredde / 2, u.hoyde / 2, 0); g.add(m);
      }
      g.scale.setScalar(u.skala); g.rotation.z = (u.rot * Math.PI) / 180; g.position.set(u.x, u.y, (this.etasje?.kote ?? 0) + 0.002);
      g.renderOrder = -5; g.traverse((o) => { o.renderOrder = -5; });
      this.underlagObj = g; this.hjelp.add(g);
    }
    this.oppdaterSynlighet(); this.rendre();
  }

  settVisRom3d(v: boolean) { this.visRom3d = v; this.oppdaterSynlighet(); this.rendre(); }
  private oppdaterEtiketter() {
    const ut: string[] = [];
    if (this.modus === "plan") {
      for (const el of this.elementer.values()) {
        const r = el.pakke.rom; if (!r || !el.gruppe.visible) continue;
        const bs = el.masker[0].geometry.boundingSphere; if (!bs) continue;
        const v = new THREE.Vector3(bs.center.x, bs.center.y, this.etasje?.kote ?? 0).project(this.orto);
        const x = ((v.x + 1) / 2) * this.vert.clientWidth, y = ((1 - v.y) / 2) * this.vert.clientHeight;
        const a = r.areal != null ? `${r.areal.toFixed(1).replace(".", ",")} m²` : "";
        ut.push(`<div style="left:${x}px;top:${y}px"><b>${r.nummer} ${esc(r.navn)}</b><span>${a}</span></div>`);
      }
    }
    if (this.modus === "plan") for (const a of this.annoTekster) {
      const v = a.p.clone().project(this.orto);
      ut.push(`<div class="anno" style="left:${((v.x + 1) / 2) * this.vert.clientWidth}px;top:${((1 - v.y) / 2) * this.vert.clientHeight}px">${esc(a.tekst)}</div>`);
    }
    this.etiketter.innerHTML = ut.join("");
  }

  // ---------- verktøy ----------
  settVerktoy(v: Verktoy) {
    this.verktoy = v; this.avsluttTegning();
    this.h.hint(v);
  }
  private avsluttTegning() {
    this.punkter = []; this.lengdeTekst = ""; this.h.lengdeBuffer("");
    this.settForhand(null); this.aapningForslag = null; this.festMerke.visible = false;
    this.merkelapp.style.display = "none";
    this.rendre(); this.h.hint(this.verktoy);
  }
  private settForhand(o: THREE.Object3D | null) {
    if (this.forhand) { this.hjelp.remove(this.forhand); this.forhand.traverse((x) => { const g = (x as THREE.Mesh).geometry; if (g) g.dispose(); }); }
    this.forhand = o; if (o) this.hjelp.add(o);
  }

  private ndc(e: PointerEvent | MouseEvent) {
    const r = this.renderer.domElement.getBoundingClientRect();
    return new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  }
  private planPunkt(e: PointerEvent | MouseEvent) {
    this.ray.setFromCamera(this.ndc(e), this.kamera());
    const z = this.etasje ? this.etasje.kote : 0;
    const p = new THREE.Vector3();
    return this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), -z), p) ? p : null;
  }
  /** Meter per skjermpunkt ved markøren, brukt for festeavstand. */
  private meterPerPx() {
    if (this.modus === "plan") return ((this.orto.top - this.orto.bottom) / this.orto.zoom) / (this.vert.clientHeight || 1);
    return this.perspektiv.position.distanceTo(this.kontroll3d.target) * 0.0015;
  }
  private festepunkter(): THREE.Vector3[] {
    const z = this.etasje ? this.etasje.kote : 0; const ut: THREE.Vector3[] = [];
    for (const el of this.elementer.values()) {
      const a = el.pakke.akse; if (!a || (this.etasje && el.pakke.etasje !== this.etasje.id)) continue;
      ut.push(new THREE.Vector3(a[0], a[1], z), new THREE.Vector3(a[2], a[3], z), new THREE.Vector3((a[0] + a[2]) / 2, (a[1] + a[3]) / 2, z));
    }
    for (const p of this.punkter) ut.push(p.clone());
    return ut;
  }
  private fest(p: THREE.Vector3): { p: THREE.Vector3; festet: boolean } {
    const tol = 12 * this.meterPerPx();
    let best: THREE.Vector3 | null = null, bestD = tol;
    for (const q of this.festepunkter()) { const d = Math.hypot(q.x - p.x, q.y - p.y); if (d < bestD) { bestD = d; best = q; } }
    if (best) return { p: best.clone(), festet: true };
    const ut = p.clone();
    // Vinkellås: Shift låser til 45°-trinn; ellers myk lås til 0/90° innenfor 2°
    if (this.punkter.length) {
      const a = this.punkter[this.punkter.length - 1]; const dx = ut.x - a.x, dy = ut.y - a.y; const L = Math.hypot(dx, dy);
      if (L > 1e-6) {
        let vinkel = Math.atan2(dy, dx); const trinn = this.shift ? Math.PI / 4 : Math.PI / 2;
        const runnet = Math.round(vinkel / trinn) * trinn;
        if (this.shift || Math.abs(runnet - vinkel) < (2 * Math.PI) / 180) vinkel = runnet;
        ut.x = a.x + Math.cos(vinkel) * L; ut.y = a.y + Math.sin(vinkel) * L;
      }
    }
    if (this.festRutenett) { ut.x = Math.round(ut.x * 10) / 10; ut.y = Math.round(ut.y * 10) / 10; }
    return { p: ut, festet: false };
  }

  private peker(e: PointerEvent) {
    this.shift = e.shiftKey;
    const p0 = this.planPunkt(e); if (!p0) return;
    this.h.koordinat(p0.x, p0.y);
    if (this.verktoy === "velg") return;
    const { p, festet } = this.fest(p0);
    this.markor.copy(p);
    this.festMerke.visible = festet; if (festet) { this.festMerke.position.copy(p); this.festMerke.position.z += 0.01; const s = this.meterPerPx() * 8; this.festMerke.scale.set(s / 0.1, s / 0.1, 1); }
    if (this.verktoy === "dor" || this.verktoy === "vindu") this.forhandAapning(p0);
    else this.forhandTegning();
    this.rendre();
  }

  private forhandTegning() {
    if (!this.punkter.length) { this.settForhand(null); this.merkelapp.style.display = "none"; return; }
    const z = (this.etasje?.kote ?? 0) + 0.02;
    const pts = [...this.punkter, this.markor].map((q) => new THREE.Vector3(q.x, q.y, z));
    if ((this.verktoy === "dekke" || this.verktoy === "tak" || this.verktoy === "sky") && this.punkter.length >= 2) pts.push(pts[0].clone());
    const g = new THREE.BufferGeometry().setFromPoints(pts);
    const linje = new THREE.Line(g, new THREE.LineBasicMaterial({ color: 0x38bdf8, depthTest: false }));
    linje.renderOrder = 9; this.settForhand(linje);
    const a = this.punkter[this.punkter.length - 1];
    const L = Math.hypot(this.markor.x - a.x, this.markor.y - a.y);
    this.merkelapp.textContent = this.lengdeTekst ? `${this.lengdeTekst} mm` : `${Math.round(L * 1000)} mm`;
    this.merkelapp.style.display = "block";
  }

  private oppdaterMerkelapp() {
    if (this.merkelapp.style.display === "none") return;
    const v = this.markor.clone().project(this.kamera());
    this.merkelapp.style.left = ((v.x + 1) / 2) * this.vert.clientWidth + 14 + "px";
    this.merkelapp.style.top = ((1 - v.y) / 2) * this.vert.clientHeight + 10 + "px";
  }

  private forhandAapning(p: THREE.Vector3) {
    this.aapningForslag = null; this.settForhand(null);
    let best: { el: Element; t: number; d: number; side: number } | null = null;
    for (const el of this.elementer.values()) {
      const a = el.pakke.akse; if (!a || (this.etasje && el.pakke.etasje !== this.etasje.id)) continue;
      const dx = a[2] - a[0], dy = a[3] - a[1]; const L = Math.hypot(dx, dy); if (L < 1e-6) continue;
      const ux = dx / L, uy = dy / L; const T = el.pakke.tykkelse ?? 0.2; const y0 = el.pakke.y0 ?? 0;
      // Veggkroppen ligger fra y0 til y0+T til venstre for aksen (veggens lokale y)
      const mx = a[0] - uy * (y0 + T / 2), my = a[1] + ux * (y0 + T / 2);
      const t = (p.x - a[0]) * ux + (p.y - a[1]) * uy;
      const n = -(p.x - mx) * uy + (p.y - my) * ux;
      if (t < 0 || t > L) continue;
      const d = Math.abs(n);
      if (d < T / 2 + 0.4 && (!best || d < best.d)) best = { el, t, d, side: n };
    }
    if (!best) { this.merkelapp.style.display = "none"; return; }
    const a = best.el.pakke.akse!; const T = best.el.pakke.tykkelse ?? 0.2; const y0 = best.el.pakke.y0 ?? 0;
    const L = Math.hypot(a[2] - a[0], a[3] - a[1]); const ux = (a[2] - a[0]) / L, uy = (a[3] - a[1]) / L;
    const B = this.aapningBredde; const t = Math.max(B / 2, Math.min(L - B / 2, best.t));
    const z = (this.etasje?.kote ?? 0) + 0.03;
    const s0 = t - B / 2, s1 = t + B / 2;
    const P = (s: number, n: number) => new THREE.Vector3(a[0] + ux * s - uy * n, a[1] + uy * s + ux * n, z);
    const pts = [P(s0, y0), P(s1, y0), P(s1, y0 + T), P(s0, y0 + T), P(s0, y0)];
    const linje = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0x38bdf8, depthTest: false }));
    linje.renderOrder = 9; this.settForhand(linje);
    this.aapningForslag = { vegg: best.el.pakke.id, avstand: t, speil: best.side < 0 };
    this.markor.copy(P(t, y0 + T / 2));
    this.merkelapp.textContent = `${Math.round(s0 * 1000)} | ${Math.round((L - s1) * 1000)} mm`;
    this.merkelapp.style.display = "block";
  }

  private async klikk(e: PointerEvent) {
    if (e.button !== 0) return;
    if (this.verktoy === "velg") { this.velgVed(e); return; }
    if (this.verktoy === "dor" || this.verktoy === "vindu") {
      const f = this.aapningForslag; if (!f) return;
      await this.h.aapning(f.vegg, f.avstand, f.speil);
      return;
    }
    const p = this.planPunkt(e); if (!p) return;
    this.settPunkt(this.fest(p).p);
  }

  private async settPunkt(p: THREE.Vector3) {
    this.lengdeTekst = ""; this.h.lengdeBuffer("");
    const v = this.verktoy;
    const xy = (q: THREE.Vector3) => [q.x, q.y] as [number, number];
    if (v === "vegg") {
      if (this.punkter.length) {
        const a = this.punkter[this.punkter.length - 1];
        if (Math.hypot(p.x - a.x, p.y - a.y) < 0.01) return;
        await this.h.vegg(xy(a), xy(p));
      }
      this.punkter.push(p);
    } else if (v === "dekke" || v === "tak" || v === "sky") {
      if (this.punkter.length >= 3 && Math.hypot(p.x - this.punkter[0].x, p.y - this.punkter[0].y) < 1e-6) { await this.lukkForm(); return; }
      this.punkter.push(p);
    } else if (v === "rekkverk" || v === "kabel" || v === "kanal" || v === "ror") {
      if (this.punkter.length >= 2 && Math.hypot(p.x - this.punkter[this.punkter.length - 1].x, p.y - this.punkter[this.punkter.length - 1].y) < 1e-6) { await this.lukkForm(); return; }
      this.punkter.push(p);
    } else if (v === "maal") {
      this.punkter.push(p);
      if (this.punkter.length === 3) { const pts = this.punkter.map(xy); this.avsluttTegning(); await this.h.annotasjon("maal", pts); return; }
    } else if (v === "tekst") {
      this.avsluttTegning(); await this.h.annotasjon("tekst", [xy(p)]); return;
    } else if (v === "snitt") {
      if (!this.punkter.length) this.punkter.push(p);
      else { const a = this.punkter[0]; this.avsluttTegning(); await this.h.annotasjon("snitt", [xy(a), xy(p)]); return; }
    } else if (v === "soyle" || v === "objekt" || v === "rom" || v === "elektro" || v === "ventil" || v === "aggregat") {
      this.avsluttTegning(); await this.h.ferdig(v, [xy(p)]); return;
    } else if (v === "bjelke" || v === "trapp") {
      if (!this.punkter.length) this.punkter.push(p);
      else { const a = this.punkter[0]; this.avsluttTegning(); if (Math.hypot(p.x - a.x, p.y - a.y) > 0.01) await this.h.ferdig(v, [xy(a), xy(p)]); return; }
    } else if (v === "flytt" || v === "kopier") {
      if (!this.valgt.size) return;
      if (!this.punkter.length) this.punkter.push(p);
      else { const a = this.punkter[0]; const ids = [...this.valgt]; this.avsluttTegning(); await this.h.flytt(ids, p.x - a.x, p.y - a.y, v === "kopier"); return; }
    } else if (v === "roter") {
      if (!this.valgt.size) return;
      this.punkter.push(p);
      if (this.punkter.length === 3) {
        const [c, f, t] = this.punkter; const ids = [...this.valgt];
        const vinkel = ((Math.atan2(t.y - c.y, t.x - c.x) - Math.atan2(f.y - c.y, f.x - c.x)) * 180) / Math.PI;
        this.avsluttTegning(); await this.h.roter(ids, vinkel, xy(c)); return;
      }
    }
    this.forhandTegning(); this.rendre(); this.h.hint(this.verktoy);
  }
  antallPunkter() { return this.punkter.length; }
  private async lukkForm() {
    const v = this.verktoy;
    const min = ["rekkverk", "kabel", "kanal", "ror"].includes(v) ? 2 : 3;
    if (this.punkter.length < min) return;
    const pts = this.punkter.map((q) => [q.x, q.y] as [number, number]); this.avsluttTegning();
    if (v === "sky") { await this.h.annotasjon("sky", pts); return; }
    await this.h.ferdig(v, pts);
  }

  private velgVed(e: PointerEvent) {
    this.ray.setFromCamera(this.ndc(e), this.kamera());
    const synlige = [...this.elementer.values()].filter((el) => el.gruppe.visible && !el.pakke.ref).flatMap((el) => el.masker);
    let treff = this.ray.intersectObjects(synlige, false);
    if (this.modus === "plan" && this.etasje) { const kutt = this.etasje.kote + 1.2 + 1e-4; treff = treff.filter((t) => t.point.z <= kutt); }
    // Like nære treff: vegger, dører og vinduer foran dekker (de møtes ofte i samme høyde)
    const prio = (id: string) => (/Slab|Covering|Roof/.test(this.elementer.get(id)?.pakke.klasse || "") ? 1 : 0);
    let id: string | undefined;
    if (treff.length) {
      const d0 = treff[0].distance;
      id = treff.filter((t) => t.distance - d0 < 0.005).map((t) => t.object.userData.id as string).sort((a, b) => prio(a) - prio(b))[0];
    }
    if (!id) { if (!e.shiftKey) this.settValgt([]); return; }
    if (e.shiftKey) { const s = new Set(this.valgt); s.has(id) ? s.delete(id) : s.add(id); this.settValgt([...s]); }
    else this.settValgt([id]);
  }

  private tast = (e: KeyboardEvent) => {
    if ((e.target as HTMLElement)?.closest?.("input, textarea, select")) return;
    this.shift = e.shiftKey;
    if (e.key === "Escape") { if (this.punkter.length) this.avsluttTegning(); else this.settValgt([]); return; }
    if (!this.punkter.length || this.verktoy === "velg") return;
    if (/^[0-9]$/.test(e.key) || (e.key === "," && !this.lengdeTekst.includes(","))) {
      this.lengdeTekst += e.key; this.h.lengdeBuffer(this.lengdeTekst); this.forhandTegning(); this.rendre(); e.preventDefault(); return;
    }
    if (e.key === "Backspace" && this.lengdeTekst) { this.lengdeTekst = this.lengdeTekst.slice(0, -1); this.h.lengdeBuffer(this.lengdeTekst); this.forhandTegning(); this.rendre(); e.preventDefault(); return; }
    if (e.key === "Enter") {
      e.preventDefault();
      if (this.lengdeTekst) {
        const L = parseFloat(this.lengdeTekst.replace(",", ".")) / 1000;
        const a = this.punkter[this.punkter.length - 1];
        let dx = this.markor.x - a.x, dy = this.markor.y - a.y; const d = Math.hypot(dx, dy) || 1;
        if (Math.hypot(dx, dy) < 1e-6) { dx = 1; dy = 0; }
        this.settPunkt(new THREE.Vector3(a.x + (dx / d) * L, a.y + (dy / d) * L, a.z));
      } else if (["dekke", "tak", "rekkverk", "kabel", "kanal", "ror", "sky"].includes(this.verktoy)) this.lukkForm();
      else this.avsluttTegning();
    }
  };
  private tastOpp = (e: KeyboardEvent) => { this.shift = e.shiftKey; };
}
