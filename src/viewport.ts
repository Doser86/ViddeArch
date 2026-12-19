// Tegneflaten: plan og 3D med three.js. Z peker opp, som i IFC, og alle mål er i meter.
// Tegner bare når noe har endret seg, så den er rolig på svake PC-er.
import * as THREE from "three";
import { kursorFor } from "./kursor";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { GTAOPass } from "three/examples/jsm/postprocessing/GTAOPass.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { t } from "./i18n";
import { kelvinTilRgb, lysStyrke, type Lys } from "./lysfarge";
const inntilTekst = () => t("inntil");
import { imperial, visLengde, enhetNavn, tolkLengde } from "./enheter";

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);

export type ElementPakke = {
  id: string; klasse: string; navn: string; etasje: string | null; ifcLag?: string; omriss?: number[][] | null; hull?: { id: string; omriss: number[][] }[];
  v: string; f: string; m: string; mat: { farge: number[]; gjennomsiktig: number; navn: string; kategori?: string }[];
  akse?: [number, number, number, number]; tykkelse?: number; y0?: number; kote?: number;
  rom?: { nummer: string; navn: string; areal: number | null };
  ref?: string;
  lys?: Lys | null;
};
export type Verktoy = "velg" | "vegg" | "dekke" | "dor" | "vindu" | "flytt" | "kopier" | "roter" | "soyle" | "bjelke" | "tak" | "trapp" | "rekkverk" | "rom" | "objekt" | "maal" | "utsparing" | "tekst" | "snitt" | "elektro" | "kabel" | "kanal" | "ror" | "ventil" | "aggregat" | "sky"
  | "glassfasade" | "garderobe" | "linje" | "bue" | "kote" | "akse" | "nordpil" | "skravur" | "etikett" | "sone" | "speil" | "forleng" | "hull" | "pipette" | "del" | "rampe" | "himling" | "terreng" | "terrengpunkt" | "vinkelmaal" | "radiusmaal" | "grense" | "nabobygg" | "vei" | "sonegrense" | "takvindu" | "takopplett" | "vegetasjon" | "terrengflate" | "innmaal" | "morph" | "skall" | "sirkel" | "spline" | "detalj" | "trim" | "fasade" | "maal3d" | "innvendig" | "bilde" | "fall" | "sproyte" | "pipe" | "balkong" | "sjakt" | "kjokken" | "carport" | "hotspot" | "maalpunkt" | "hjelpelinje" | "landskap" | "malflate" | "stige" | "nord";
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
  annotasjon: (art: string, punkter: [number, number][]) => Promise<void>;
  /** Speil valgte deler om linjen p1–p2. */
  speil: (ids: string[], p1: [number, number], p2: [number, number]) => Promise<void>;
  /** Forleng eller kutt veggen mot målveggen. */
  forleng: (vegg: string, mal: string) => Promise<void>;
  forlengLinje?: (id: string, punkt: [number, number], mal: string, malPunkt: [number, number]) => Promise<void>;
  sproyte?: (kilde: string, ids: string[]) => Promise<void>;
  /** Nytt omriss for en flate etter at et hjørne er flyttet, satt inn eller fjernet (håndtak på valgt dekke, rom, himling …). */
  endreOmriss?: (id: string, punkter: number[][]) => Promise<void>;
  /** Forskyv kanten nr. indeks parallelt (meter, + utover). */
  forskyvKant?: (id: string, indeks: number, avstand: number) => Promise<void>;
  /** Strekk: endepunktet til en vegg er dratt til et nytt punkt (håndtak på valgt vegg). */
  strekk?: (vegg: string, ende: "start" | "slutt", punkt: [number, number]) => Promise<void>;
  /** Del vegg ved punktet. */
  del?: (vegg: string, punkt: [number, number]) => Promise<void>;
  trim?: (id: string, punkt: [number, number]) => Promise<void>;
  bueKant?: (id: string, indeks: number, punkt: [number, number]) => Promise<void>;
  /** Snittboksen i 3D er slått av eller på. */
  snittboks?: (paa: boolean) => void;
  /** Dobbeltklikk på en del: åpne innstillingene for delen. */
  dobbeltklikk?: (id: string | null) => void;
  /** Esc uten noe på gang: tilbake til Velg-verktøyet. */
  tilVelg?: () => void;
  /** Brukeren trykket F (snu) eller Shift+F (bytt hengselside) under tegning. */
  snuUnderTegning?: (hva: "snudd" | "normal" | "side") => void;
  /** F med noe valgt: snu vegger (sjiktene bytter side) og dører/vinduer (inn/ut); Shift+F bytter hengselside. */
  snuValgte?: (ids: string[], side: boolean) => Promise<void>;
  /** Mellomrom + klikk med et flate-verktøy: lag delen etter veggene rundt punktet. true når den ble laget. */
  tryllestav?: (verktoy: Verktoy, punkt: [number, number]) => Promise<boolean>;
  /** Høydehåndtaket i 3D er sluppet: ny høyde (m) for delen. */
  endreHoyde?: (id: string, hoyde: number) => Promise<void>;
  /** Målet er dratt: ny plassering av linjen, tekstens forskyvning eller et nytt målepunkt. */
  endreMaal?: (id: string, endring: { plass?: [number, number]; tekstplass?: number; punkter?: number[][] }) => Promise<void>;
  lengdeBuffer: (tekst: string) => void;
  /** Pipetten har plukket opp en del. */
  pipette?: (id: string) => void;
  /** Mal flate: klikket flate på en del, med flatens retning (normal) i verden. */
  malFlate?: (id: string, normal: [number, number, number]) => void;
  /** Høyreklikk uten tegning i gang: vis hurtigmenyen. */
  kontekst?: (x: number, y: number, id: string | null) => void;
};

/** Geometrien til et mål eller en målekjede: punktene måles langs linjen fra første til siste målepunkt,
 * og siste punkt i listen er der målelinjen ligger. */
export function maalGeo(P: number[][]) {
  if (P.length < 3) return null;
  const pts = P.slice(0, -1), r = P[P.length - 1], a = pts[0], b = pts[pts.length - 1];
  const L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L < 1e-6) return null;
  const u = [(b[0] - a[0]) / L, (b[1] - a[1]) / L], n = [-u[1], u[0]];
  const off = (r[0] - a[0]) * n[0] + (r[1] - a[1]) * n[1];
  const ts = pts.map((q) => (q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1]);
  const tmin = Math.min(...ts), tmax = Math.max(...ts);
  const ved = (t: number, ekstra = 0) => [a[0] + n[0] * (off + ekstra) + u[0] * t, a[1] + n[1] * (off + ekstra) + u[1] * t];
  return { a, u, n, off, ts, tmin, tmax, L, ved, pts, tekst: (flytt: number) => ved((tmin + tmax) / 2 + (pts.length === 2 ? flytt : 0)) };
}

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
  // baksider (synlige der modellen er kuttet): skjøvet litt bort, så de aldri tegnes over forsiden på tynne deler (dørblad, karmer)
  private utsMat = new THREE.MeshBasicMaterial({ color: 0x22d3ee, transparent: true, opacity: 0.18, depthWrite: false, side: THREE.DoubleSide });
  private utsKant = new THREE.LineBasicMaterial({ color: 0x0891b2, transparent: true, opacity: 0.9 });
  private bakMat = new THREE.MeshBasicMaterial({ color: 0x3b3f58, side: THREE.BackSide, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 2 });
  private valgtMat = new THREE.MeshLambertMaterial({ color: 0x8b8ff8, transparent: true, opacity: 0.85 });
  // tynne, dempede kanter i 3D, så materialene og lyset bærer bildet
  private kantMat = new THREE.LineBasicMaterial({ color: 0x3a3d4a, transparent: true, opacity: 0.18 });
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
  /** Midten av det som er valgt (i plan, meter) – standard senter for rotasjon og polar multiplisering. */
  valgtSenter(): [number, number] | null {
    const b = new THREE.Box3();
    for (const id of this.valgt) { const el = this.elementer.get(id); if (el) b.union(new THREE.Box3().setFromObject(el.gruppe)); else { const a = this.annoListe.find((x) => x.id === id); a?.punkter.forEach((q) => b.expandByPoint(new THREE.Vector3(q[0], q[1], 0))); } }
    if (b.isEmpty()) return null; const c = b.getCenter(new THREE.Vector3()); return [c.x, c.y];
  }
  /** Punktet i planen der hurtigmenyen ble åpnet (for kommandoer som gjelder nærmeste hjørne o.l.). */
  kontekstPunkt: [number, number] | null = null;
  private lengdeTekst = "";
  private forhand: THREE.Object3D | null = null;
  private festMerke: THREE.Mesh;
  private aapningForslag: { vegg: string; avstand: number; speil: boolean } | null = null;
  aapningBredde = 1.0;
  private merkelapp: HTMLDivElement;
  private grepPalett: HTMLDivElement;
  private etiketter: HTMLDivElement;
  visRom3d = false;
  private romMat = new THREE.MeshBasicMaterial({ color: 0x8b5cf6, transparent: true, opacity: 0.18, depthWrite: false, side: THREE.DoubleSide });
  private romMatFor = new Map<string, THREE.MeshBasicMaterial>();
  /** Rom farges etter kategori; uten kategori: standard lilla. */
  private romMateriale(farge?: string | null) {
    if (!farge) return this.romMat;
    let m = this.romMatFor.get(farge);
    if (!m) { m = new THREE.MeshBasicMaterial({ color: new THREE.Color(farge), transparent: true, opacity: document.documentElement.dataset.theme === "light" ? 0.55 : 0.32, depthWrite: false, side: THREE.DoubleSide }); this.romMatFor.set(farge, m); }
    return m;
  }
  private shift = false;
  private sol!: THREE.DirectionalLight;
  private himmel!: THREE.Texture;
  private hemi!: THREE.HemisphereLight;
  private mot!: THREE.DirectionalLight;
  private kveld = false;
  private lampeLys: THREE.Light[] = [];
  /** Kveldsvisning i 3D: dagslyset dempes og lampene i modellen lyser med sin lysstrøm og fargetemperatur. */
  settKveld(paa: boolean) { this.kveld = paa; this.byggLampelys(); this.rendre(); }
  private byggLampelys() {
    for (const l of this.lampeLys) { this.scene.remove(l); if ((l as THREE.SpotLight).target) this.scene.remove((l as THREE.SpotLight).target); l.dispose(); }
    this.lampeLys = [];
    const k = this.kveld && this.modus === "3d";
    this.hemi.intensity = k ? 0.06 : 0.9; this.sol.intensity = k ? 0.0 : 2.2; this.mot.intensity = k ? 0.03 : 0.45;
    this.scene.environmentIntensity = k ? 0.05 : 0.55;
    if (k) this.scene.background = new THREE.Color(0x0d1220); else if (this.modus === "3d") this.scene.background = this.himmel;
    if (!k) { for (const el of this.elementer.values()) if (el.pakke.lys) el.masker.forEach((m) => { const mm = m.material as THREE.MeshStandardMaterial; if (mm && "emissive" in mm) mm.emissiveIntensity = 0; }); return; }
    const boks = new THREE.Box3(); let n = 0;
    for (const el of this.elementer.values()) {
      const ly = el.pakke.lys; if (!ly || !ly.paa || !el.gruppe.visible) continue;
      if (n >= 32) break;  // nettleseren tåler et begrenset antall lys samtidig
      boks.setFromObject(el.gruppe); if (boks.isEmpty()) continue;
      const c = boks.getCenter(new THREE.Vector3()); const [r, g, b] = kelvinTilRgb(ly.kelvin); const farge = new THREE.Color(r, g, b);
      let l: THREE.Light;
      if (ly.spredning === "rundt") { const p = new THREE.PointLight(farge, lysStyrke(ly.lumen), 0, 2); p.position.set(c.x, c.y, boks.min.z - 0.03); l = p; }
      else { const sp = new THREE.SpotLight(farge, lysStyrke(ly.lumen) * (ly.spredning === "spot" ? 2.2 : 1.4), 0, ly.spredning === "spot" ? 0.45 : 1.1, 0.5, 2);
        sp.position.set(c.x, c.y, boks.min.z - 0.03); sp.target.position.set(c.x, c.y, boks.min.z - 3); this.scene.add(sp.target); l = sp; }
      this.scene.add(l); this.lampeLys.push(l); n++;
      el.masker.forEach((m) => { const mm = m.material as THREE.MeshStandardMaterial; if (mm && "emissive" in mm) { mm.emissive = farge; mm.emissiveIntensity = 1.2; } });
    }
  }
  private bakke!: THREE.Mesh;
  private lagHimmel(mork: boolean) {
    const c = document.createElement("canvas"); c.width = 2; c.height = 256; const g = c.getContext("2d")!;
    const gr = g.createLinearGradient(0, 0, 0, 256);
    // dagslyshimmel også i mørkt tema: modellen skal se ut som i virkeligheten, bare litt dempet
    if (mork) { gr.addColorStop(0, "#5f7fae"); gr.addColorStop(0.6, "#a9bdd6"); gr.addColorStop(1, "#d9dcd8"); }
    else { gr.addColorStop(0, "#8fb4e8"); gr.addColorStop(0.6, "#d6e4f5"); gr.addColorStop(1, "#f3f1ec"); }
    g.fillStyle = gr; g.fillRect(0, 0, 2, 256);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  }
  private taake = new THREE.Fog(0xd9dcd8, 90, 380);
  private composer: EffectComposer | null = null;
  private gtao: GTAOPass | null = null;
  private sistBevegelse = 0;
  private finTimer: number | null = null;
  private raskModus = false;
  /** Ett pent bilde (skygger og AO, full oppløsning) når kameraet har stått stille en liten stund. */
  private planleggFin() {
    if (this.finTimer != null) clearTimeout(this.finTimer);
    this.finTimer = window.setTimeout(() => { this.finTimer = null; this.rendre(); }, 220);
  }
  /** Pen 3D: skygger og ambient occlusion. Kan slås av på svake maskiner. */
  pen3d = true;

  constructor(private vert: HTMLElement, private h: Hendelser) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.localClippingEnabled = false;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping; this.renderer.toneMappingExposure = 1.05;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.shadowMap.enabled = true; this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.shadowMap.autoUpdate = false;  // skyggene regnes om når modellen endres, ikke for hvert bilde
    vert.appendChild(this.renderer.domElement);
    this.merkelapp = document.createElement("div");
    this.merkelapp.className = "va-merkelapp";
    vert.appendChild(this.merkelapp);
    this.grepPalett = document.createElement("div");
    this.grepPalett.className = "va-grep-palett";
    this.grepPalett.style.display = "none";
    this.grepPalett.addEventListener("pointerdown", (e) => e.stopPropagation());
    vert.appendChild(this.grepPalett);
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
    // mykt og flytende: demping når kameraet slippes, og rask visning (uten skyggeomregning og AO) mens det beveges
    this.kontroll3d.enableDamping = true; this.kontroll3d.dampingFactor = 0.14;
    this.kontroll3d.addEventListener("change", () => { this.sistBevegelse = performance.now(); this.rendre(); this.planleggFin(); });
    this.kontrollPlan = new OrbitControls(this.orto, this.renderer.domElement);
    this.kontrollPlan.enableRotate = false;
    this.kontrollPlan.screenSpacePanning = true;
    // plan: midtknappen panorerer, høyre knapp er hurtigmenyen
    this.kontrollPlan.mouseButtons = { LEFT: -1 as unknown as THREE.MOUSE, MIDDLE: THREE.MOUSE.PAN, RIGHT: -1 as unknown as THREE.MOUSE };
    this.kontrollPlan.zoomToCursor = true;
    this.kontrollPlan.addEventListener("change", () => this.rendre());
    this.kontroll3d.mouseButtons = { LEFT: THREE.MOUSE.ROTATE, MIDDLE: THREE.MOUSE.PAN, RIGHT: THREE.MOUSE.PAN };
    this.kontroll3d.zoomToCursor = true;

    this.scene.add(this.modell, this.hjelp);
    // lys som i et arkitektprogram: miljølys fra et rom (myke refleksjoner), sol med myke skygger i 3D
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.55;
    this.scene.environmentRotation.x = Math.PI / 2;
    this.hemi = new THREE.HemisphereLight(0xeef3ff, 0x8a8478, 0.9); this.scene.add(this.hemi);
    this.sol = new THREE.DirectionalLight(0xfff6e8, 2.2); this.sol.position.set(30, -40, 60);
    this.sol.castShadow = true; this.sol.shadow.mapSize.set(2048, 2048); this.sol.shadow.bias = -0.0004; this.sol.shadow.normalBias = 0.02; this.sol.shadow.radius = 3;
    this.scene.add(this.sol, this.sol.target);
    const mot = new THREE.DirectionalLight(0xdfe8ff, 0.45); mot.position.set(-30, 40, 20); this.scene.add(mot); this.mot = mot;
    // himmel og bakke i 3D (skjules i plan)
    this.himmel = this.lagHimmel(true);
    this.bakke = new THREE.Mesh(new THREE.CircleGeometry(400, 64), new THREE.MeshStandardMaterial({ color: 0x9aa58a, roughness: 1 }));
    this.leggTilMonster(this.bakke.material as THREE.MeshStandardMaterial, 4);
    this.bakke.receiveShadow = true; this.bakke.position.z = -0.02; this.bakke.renderOrder = -10; this.scene.add(this.bakke);

    this.rutenett = new THREE.GridHelper(200, 200, 0x6366f1, 0x6366f1);
    this.rutenett.rotation.x = Math.PI / 2;
    (this.rutenett.material as THREE.Material).transparent = true;
    (this.rutenett.material as THREE.Material).opacity = 0.12;
    this.hjelp.add(this.rutenett);

    this.festMerke = new THREE.Mesh(new THREE.RingGeometry(0.06, 0.1, 24), new THREE.MeshBasicMaterial({ color: 0x38bdf8, depthTest: false }));
    this.festMerke.renderOrder = 10; this.festMerke.visible = false; this.hjelp.add(this.festMerke);
    this.lagOrigo();

    const c = this.renderer.domElement;
    c.addEventListener("pointermove", (e) => this.peker(e));
    c.addEventListener("pointerleave", () => this.settSvev(null));
    c.addEventListener("pointerdown", (e) => this.klikk(e));
    // Hurtigmeny når høyre knapp slippes uten at musen er flyttet (i 3D panorerer høyre knapp når den dras)
    c.addEventListener("contextmenu", (e) => e.preventDefault());
    c.addEventListener("pointerdown", (e) => { if (e.button === 2) this.hoyreNed = [e.clientX, e.clientY]; });
    c.addEventListener("pointerup", (e) => {
      if (e.button !== 2 || !this.hoyreNed) return;
      const [x, y] = this.hoyreNed; this.hoyreNed = null;
      if (Math.hypot(e.clientX - x, e.clientY - y) > 4) return;
      if (this.punkter.length) { this.avsluttTegning(); return; }
      const id = this.annoVed(e) || this.treffId(e);
      const pp = this.planPunkt(e); this.kontekstPunkt = pp ? [pp.x, pp.y] : null;
      if (id && !this.valgt.has(id)) this.settValgt([id]);
      this.h.kontekst?.(e.clientX, e.clientY, id || null);
    });
    // Rammevalg: dra med Velg fra tomt område. Mot høyre = bare det som er helt innenfor, mot venstre = alt som berøres.
    this.ramme = document.createElement("div"); this.ramme.className = "va-ramme"; this.ramme.style.display = "none"; vert.appendChild(this.ramme);
    window.addEventListener("pointermove", (e) => this.rammeFlytt(e));
    window.addEventListener("pointerup", (e) => this.rammeSlutt(e));
    c.addEventListener("dblclick", (e) => { if (this.verktoy !== "velg" || this.punkter.length) return; const id = this.annoVed(e as any) || this.treffId(e as any); if (id) { this.settValgt([id]); this.h.dobbeltklikk?.(id); } });
    // håndtak kan også dras: trykk, dra og slipp (klikk–flytt–klikk virker fortsatt)
    c.addEventListener("pointerup", (e) => {
      if (e.button !== 0 || !this.grep || !this.grepNed) return;
      if (Math.hypot(e.clientX - this.grepNed[0], e.clientY - this.grepNed[1]) < 5) { this.grepNed = null; return; }
      this.peker(e); void this.slippGrep();
    });
    window.addEventListener("keydown", this.tast);
    window.addEventListener("keyup", this.tastOpp);
    this.obs = new ResizeObserver(() => this.storrelse());
    this.obs.observe(vert);
    this.storrelse();
    this.settModus("plan");
    const loop = () => {
      if (this.stoppet) return;
      if (this.modus === "3d" && this.kontroll3d.enabled) this.kontroll3d.update();  // demping: kameraet glir ut
      if (this.skalRendre) { this.skalRendre = false; this.tegn(); }
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }

  dispose() {
    this.stoppet = true; this.obs.disconnect();
    window.removeEventListener("keydown", this.tast); window.removeEventListener("keyup", this.tastOpp);
    this.renderer.dispose(); this.vert.innerHTML = "";
  }

  private mork = true;
  settTema(mork: boolean) {
    this.mork = mork;
    if (this.planData) this.settPlanvisning(this.planData);
    if (this.annoListe?.length) this.settAnnotasjoner(this.annoListe as any);  // mål og 2D får strekfargen for temaet
    this.renderer.setClearColor(mork ? 0x131521 : 0xf8fafc);
    this.himmel = this.lagHimmel(mork); if (this.modus === "3d") this.scene.background = this.himmel;
    this.taake.color.set(mork ? 0xd9dcd8 : 0xf3f1ec);
    (this.bakke.material as THREE.MeshStandardMaterial).color.set(mork ? 0x6b7563 : 0x9aa58a);
    this.kantMat.color.set(mork ? 0x05060a : 0x1b1e2b); this.kantMat.opacity = mork ? 0.45 : 0.28;
    this.bakMat.color.set(mork ? 0x4a4f6e : 0x3b3f58);
    this.rendre();
  }

  rendre() { this.skalRendre = true; if (performance.now() - this.sistBevegelse > 200) this.renderer.shadowMap.needsUpdate = true; this.plasserSnittGrep(); this.plasserHoydeGrep(); this.plasserFlateGrep(); }

  // ---------- trykk/trekk sideflatene på en valgt morph i 3D ----------
  private flateGrep: HTMLDivElement[] = [];
  private flateDel(): Element | null {
    if (this.modus !== "3d" || this.valgt.size !== 1) return null;
    const el = this.elementer.get([...this.valgt][0]);
    const ok = el && !el.pakke.ref && ((el.pakke.klasse === "IfcBuildingElementProxy" && /^Morph/.test(el.pakke.navn || "")) || /IfcSlab|IfcCovering|IfcSpace/.test(el.pakke.klasse));
    return ok && (el!.pakke as any).omriss?.length >= 3 && (el!.pakke as any).omriss.length <= 40 ? el! : null;
  }
  private plasserFlateGrep() {
    const el = this.flateDel();
    const om: number[][] = el ? (el.pakke as any).omriss : [];
    while (this.flateGrep.length < om.length) {
      const d = document.createElement("div"); d.className = "va-flategrep"; d.title = t("Dra for å trykke eller trekke sideflaten");
      const i = this.flateGrep.length; d.addEventListener("pointerdown", (e) => this.dragFlate(e, i)); this.vert.appendChild(d); this.flateGrep.push(d);
    }
    this.flateGrep.forEach((d, i) => { if (i >= om.length) d.style.display = "none"; });
    if (!el) return;
    const b = new THREE.Box3().setFromObject(el.gruppe); const zm = (b.min.z + b.max.z) / 2;
    om.forEach((a, i) => {
      const c = om[(i + 1) % om.length]; const q = new THREE.Vector3((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, zm);
      const v = q.project(this.perspektiv); const d = this.flateGrep[i];
      if (v.z > 1) { d.style.display = "none"; return; }
      d.style.display = "block"; d.style.left = `${((v.x + 1) / 2) * this.vert.clientWidth}px`; d.style.top = `${((1 - v.y) / 2) * this.vert.clientHeight}px`;
    });
  }
  private dragFlate(e: PointerEvent, i: number) {
    const el = this.flateDel(); if (!el) return;
    e.preventDefault(); e.stopPropagation();
    const om: number[][] = (el.pakke as any).omriss; const a = om[i], c = om[(i + 1) % om.length];
    // utover-normalen til kanten (omrisset går mot klokka)
    let areal = 0; for (let k = 0; k < om.length; k++) { const p = om[k], q = om[(k + 1) % om.length]; areal += p[0] * q[1] - q[0] * p[1]; }
    const ux = c[0] - a[0], uy = c[1] - a[1], L = Math.hypot(ux, uy) || 1; const sg = areal >= 0 ? 1 : -1;
    const n = new THREE.Vector3(sg * uy / L, -sg * ux / L, 0);
    const b = new THREE.Box3().setFromObject(el.gruppe); const start = new THREE.Vector3((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, (b.min.z + b.max.z) / 2);
    const plan = new THREE.Plane().setFromNormalAndCoplanarPoint(new THREE.Vector3(0, 0, 1), start);
    const pkt = (ev: PointerEvent) => { this.ray.setFromCamera(this.ndc(ev), this.perspektiv); const q = new THREE.Vector3(); return this.ray.ray.intersectPlane(plan, q) ? q : null; };
    const p0 = pkt(e); if (!p0) return;
    this.kontroll3d.enabled = false; const id = el.pakke.id; let dd = 0;
    const flytt = (ev: PointerEvent) => {
      const q = pkt(ev); if (!q) return;
      dd = Math.round(q.clone().sub(p0).dot(n) * 100) / 100;
      const g = this.flateGrep[i]; const v = start.clone().add(n.clone().multiplyScalar(dd)).project(this.perspektiv);
      g.style.left = `${((v.x + 1) / 2) * this.vert.clientWidth}px`; g.style.top = `${((1 - v.y) / 2) * this.vert.clientHeight}px`;
      if (this.hoydeLapp) { this.hoydeLapp.textContent = `${dd >= 0 ? "+" : ""}${visLengde(dd)} ${enhetNavn()}`; this.hoydeLapp.style.display = "block"; this.hoydeLapp.style.left = g.style.left; this.hoydeLapp.style.top = `${parseFloat(g.style.top) - 34}px`; }
    };
    const slipp = () => {
      window.removeEventListener("pointermove", flytt); window.removeEventListener("pointerup", slipp); this.kontroll3d.enabled = true;
      if (this.hoydeLapp) this.hoydeLapp.style.display = "none";
      if (Math.abs(dd) > 0.004) void this.h.forskyvKant?.(id, i, dd); else this.rendre();
    };
    window.addEventListener("pointermove", flytt); window.addEventListener("pointerup", slipp);
  }

  // ---------- høydehåndtak i 3D: dra toppen av en valgt vegg, søyle eller morph opp eller ned ----------
  private hoydeGrep: HTMLDivElement | null = null;
  private hoydeLapp: HTMLDivElement | null = null;
  private hoydeDz = 0;
  private hoydeDel(): Element | null {
    if (this.modus !== "3d" || this.valgt.size !== 1) return null;
    const el = this.elementer.get([...this.valgt][0]); if (!el || el.pakke.ref) return null;
    return /IfcWall|IfcColumn|IfcMember/.test(el.pakke.klasse) || (el.pakke.klasse === "IfcBuildingElementProxy" && /^Morph/.test(el.pakke.navn || "")) ? el : null;
  }
  private plasserHoydeGrep() {
    const el = this.hoydeDel();
    if (!this.hoydeGrep) {
      const d = document.createElement("div"); d.className = "va-hoydegrep"; d.title = t("Dra for å endre høyden"); this.vert.appendChild(d); this.hoydeGrep = d;
      d.addEventListener("pointerdown", (e) => this.dragHoyde(e));
      const l = document.createElement("div"); l.className = "va-fanglapp"; l.style.display = "none"; this.vert.appendChild(l); this.hoydeLapp = l;
    }
    if (!el) { this.hoydeGrep.style.display = "none"; return; }
    const b = new THREE.Box3().setFromObject(el.gruppe); const c = b.getCenter(new THREE.Vector3()); c.z = b.max.z + this.hoydeDz;
    const v = c.clone().project(this.perspektiv); if (v.z > 1) { this.hoydeGrep.style.display = "none"; return; }
    this.hoydeGrep.style.display = "block"; this.hoydeGrep.style.left = `${((v.x + 1) / 2) * this.vert.clientWidth}px`; this.hoydeGrep.style.top = `${((1 - v.y) / 2) * this.vert.clientHeight}px`;
  }
  private dragHoyde(e: PointerEvent) {
    const el = this.hoydeDel(); if (!el) return;
    e.preventDefault(); e.stopPropagation();
    const b = new THREE.Box3().setFromObject(el.gruppe); const start = b.getCenter(new THREE.Vector3()); start.z = b.max.z;
    const akse = new THREE.Vector3(0, 0, 1);
    const tilKam = this.perspektiv.position.clone().sub(start); const n = tilKam.sub(akse.clone().multiplyScalar(tilKam.dot(akse))).normalize();
    const plan = new THREE.Plane().setFromNormalAndCoplanarPoint(n, start);
    const pkt = (ev: PointerEvent) => { this.ray.setFromCamera(this.ndc(ev), this.perspektiv); const q = new THREE.Vector3(); return this.ray.ray.intersectPlane(plan, q) ? q : null; };
    const p0 = pkt(e); if (!p0) return;
    this.kontroll3d.enabled = false; const id = el.pakke.id; const H = b.max.z - b.min.z;
    const flytt = (ev: PointerEvent) => {
      const q = pkt(ev); if (!q) return;
      let dz = q.z - p0.z; dz = Math.round(dz * 100) / 100; if (H + dz < 0.05) dz = 0.05 - H; // hele centimeter
      this.hoydeDz = dz; el.gruppe.scale.z = (H + dz) / H; el.gruppe.position.z = b.min.z - b.min.z * el.gruppe.scale.z;
      if (this.hoydeLapp) { this.hoydeLapp.textContent = `${t("Høyde")} ${visLengde(H + dz)} ${enhetNavn()} (${dz >= 0 ? "+" : ""}${visLengde(dz)})`; this.hoydeLapp.style.display = "block"; this.hoydeLapp.style.left = this.hoydeGrep!.style.left; this.hoydeLapp.style.top = `${parseFloat(this.hoydeGrep!.style.top) - 34}px`; }
      this.rendre();
    };
    const slipp = () => {
      window.removeEventListener("pointermove", flytt); window.removeEventListener("pointerup", slipp); this.kontroll3d.enabled = true;
      const dz = this.hoydeDz; this.hoydeDz = 0; el.gruppe.scale.z = 1; el.gruppe.position.z = 0; if (this.hoydeLapp) this.hoydeLapp.style.display = "none";
      this.rendre(); if (Math.abs(dz) > 0.004) void this.h.endreHoyde?.(id, H + dz);
    };
    window.addEventListener("pointermove", flytt); window.addEventListener("pointerup", slipp);
  }

  // ---------- snittboks i 3D: seks kutteplan som kan dras ----------
  snittboks: THREE.Box3 | null = null;
  private snittPlan = [0, 1, 2, 3, 4, 5].map(() => new THREE.Plane());
  private snittboksLinjer: THREE.Box3Helper | null = null;
  private snittGrep: HTMLDivElement[] = [];
  private iSnittboks(p: THREE.Vector3) { const b = this.snittboks; return !b || this.modus !== "3d" || b.clone().expandByScalar(1e-4).containsPoint(p); }
  /** Slår snittboksen på (rundt hele modellen, eller rundt boksen som gis) eller av (null). */
  settSnittboks(b: THREE.Box3 | null | "modell") {
    if (b === "modell") { b = new THREE.Box3(); for (const el of this.elementer.values()) if (el.gruppe.visible && !/IfcSite|IfcAnnotation/.test(el.pakke.klasse)) b.union(new THREE.Box3().setFromObject(el.gruppe)); if (b.isEmpty()) b.set(new THREE.Vector3(-5, -5, 0), new THREE.Vector3(5, 5, 3)); b.expandByScalar(0.3); }
    this.snittboks = b ? b.clone() : null;
    if (!this.snittboks) this.planleggSnittLokk(true);
    if (!this.snittboksLinjer) { this.snittboksLinjer = new THREE.Box3Helper(new THREE.Box3(), 0x38bdf8); (this.snittboksLinjer.material as THREE.LineBasicMaterial).depthTest = false; this.snittboksLinjer.renderOrder = 9; this.hjelp.add(this.snittboksLinjer); }
    this.oppdaterSnittPlan();
    if (!this.snittGrep.length) for (let i = 0; i < 6; i++) {
      const d = document.createElement("div"); d.className = "va-snittgrep"; d.title = t("Dra for å flytte snittflaten"); this.vert.appendChild(d); this.snittGrep.push(d);
      d.addEventListener("pointerdown", (e) => this.dragSnittflate(e, i));
    }
    this.h.snittboks?.(!!this.snittboks);
    this.rendre();
  }
  // ---------- lukkede snittflater: der snittboksen skjærer gjennom en del, tegnes snittet som en fylt flate i delens farge ----------
  private snittLokk = new THREE.Group();
  private lokkMat = new Map<string, THREE.MeshBasicMaterial>();
  private lokkTimer: number | null = null;
  /** Bygger snittflatene på nytt (litt etter at boksen sist ble endret, så det ikke hakker mens en drar). */
  planleggSnittLokk(straks = false) {
    if (this.lokkTimer) window.clearTimeout(this.lokkTimer);
    if (straks) { this.byggSnittLokk(); return; }
    this.lokkTimer = window.setTimeout(() => { this.lokkTimer = null; this.byggSnittLokk(); this.rendre(); }, 120);
  }
  private byggSnittLokk() {
    for (const c of [...this.snittLokk.children]) { (c as THREE.Mesh).geometry?.dispose(); this.snittLokk.remove(c); }
    if (!this.snittLokk.parent) this.scene.add(this.snittLokk);
    const b = this.snittboks; if (!b) return;
    const ekspandert = b.clone().expandByScalar(1e-4);
    for (let pi = 0; pi < 6; pi++) {
      const plan = this.snittPlan[pi]; const n = plan.normal;
      // koordinatsystem i planet
      const u = Math.abs(n.z) > 0.9 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 0, 1).cross(n).normalize();
      const v = n.clone().cross(u).normalize();
      const o = n.clone().multiplyScalar(-plan.constant);
      for (const el of this.elementer.values()) {
        const p = el.pakke;
        if (p.ref || !el.gruppe.visible || /IfcSpace|IfcAnnotation|IfcOpening|IfcSite|IfcVirtualElement/.test(p.klasse) || (p as any).utsparing) continue;
        const m = el.masker[0]; const geo = m.geometry as THREE.BufferGeometry;
        if (!geo.boundingBox) geo.computeBoundingBox();
        const bb = geo.boundingBox!.clone().applyMatrix4(m.matrixWorld);
        if (!bb.intersectsPlane(plan) || !bb.intersectsBox(ekspandert)) continue;
        const pos = geo.getAttribute("position") as THREE.BufferAttribute; const idx = geo.getIndex();
        const grupper = geo.groups.length ? geo.groups : [{ start: 0, count: idx ? idx.count : pos.count, materialIndex: 0 }];
        const mats = Array.isArray(m.material) ? m.material : [m.material];
        const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3();
        for (const g of grupper) {
          const seg: number[][] = [];
          for (let t0 = g.start; t0 < g.start + g.count; t0 += 3) {
            const ia = idx ? idx.getX(t0) : t0, ib = idx ? idx.getX(t0 + 1) : t0 + 1, ic = idx ? idx.getX(t0 + 2) : t0 + 2;
            A.fromBufferAttribute(pos, ia).applyMatrix4(m.matrixWorld); B.fromBufferAttribute(pos, ib).applyMatrix4(m.matrixWorld); C.fromBufferAttribute(pos, ic).applyMatrix4(m.matrixWorld);
            const da = plan.distanceToPoint(A), db = plan.distanceToPoint(B), dc = plan.distanceToPoint(C);
            const pk: THREE.Vector3[] = [];
            const kant = (P: THREE.Vector3, Q: THREE.Vector3, dp: number, dq: number) => { if ((dp > 0) !== (dq > 0)) pk.push(P.clone().lerp(Q, dp / (dp - dq))); };
            kant(A, B, da, db); kant(B, C, db, dc); kant(C, A, dc, da);
            if (pk.length === 2) seg.push([pk[0].clone().sub(o).dot(u), pk[0].clone().sub(o).dot(v), pk[1].clone().sub(o).dot(u), pk[1].clone().sub(o).dot(v)]);
          }
          if (seg.length < 3) continue;
          const loops = snittLokker(seg);
          if (!loops.length) continue;
          const mat0 = mats[g.materialIndex ?? 0] as any; const farge: THREE.Color = mat0?.color ? mat0.color.clone() : new THREE.Color(0.6, 0.6, 0.6);
          const nokkel = farge.getHexString();
          let lm = this.lokkMat.get(nokkel);
          if (!lm) { lm = new THREE.MeshBasicMaterial({ color: farge.clone().multiplyScalar(0.8), side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 }); this.lokkMat.set(nokkel, lm); }
          const trekant = lokkTrekanter(loops);
          if (!trekant.length) continue;
          const arr = new Float32Array(trekant.length * 3); const inn = 0.0005; // et halvt millimeter innenfor planet, så det ikke kuttes bort selv
          trekant.forEach(([x, y], k) => { const q = o.clone().addScaledVector(u, x).addScaledVector(v, y).addScaledVector(n, inn); arr[k * 3] = q.x; arr[k * 3 + 1] = q.y; arr[k * 3 + 2] = q.z; });
          const lg = new THREE.BufferGeometry(); lg.setAttribute("position", new THREE.BufferAttribute(arr, 3));
          const lokk = new THREE.Mesh(lg, lm); lokk.userData.id = p.id; lokk.renderOrder = 1; this.snittLokk.add(lokk);
        }
      }
    }
  }
  /** Snittboksen rundt de valgte delene (eller hele modellen når ingenting er valgt). */
  snittboksRundtValgte() {
    const b = new THREE.Box3(); for (const id of this.valgt) { const el = this.elementer.get(id); if (el) b.union(new THREE.Box3().setFromObject(el.gruppe)); }
    this.settSnittboks(b.isEmpty() ? "modell" : b.expandByScalar(0.2));
  }
  private oppdaterSnittPlan() {
    const b = this.snittboks; if (!b) return;
    const N = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
    // planet beholder det som ligger på innsiden av boksen
    N.forEach((n, i) => { const v = new THREE.Vector3(...n); const kant = i % 2 === 0 ? b.min : b.max; this.snittPlan[i].set(v, -v.dot(kant)); });
    if (this.snittboksLinjer) { this.snittboksLinjer.box.copy(b); this.snittboksLinjer.updateMatrixWorld(true); }
    this.planleggSnittLokk();
  }
  private snittFlateMidt(i: number) {
    const b = this.snittboks!; const c = b.getCenter(new THREE.Vector3()); const ax = (["x", "y", "z"] as const)[Math.floor(i / 2)];
    c[ax] = i % 2 === 0 ? b.min[ax] : b.max[ax]; return c;
  }
  private plasserSnittGrep() {
    const vis = this.modus === "3d" && !!this.snittboks;
    this.snittGrep.forEach((d, i) => {
      if (!vis) { d.style.display = "none"; return; }
      const v = this.snittFlateMidt(i).project(this.perspektiv);
      if (v.z > 1) { d.style.display = "none"; return; }
      d.style.display = "block"; d.style.left = `${((v.x + 1) / 2) * this.vert.clientWidth}px`; d.style.top = `${((1 - v.y) / 2) * this.vert.clientHeight}px`;
    });
  }
  private dragSnittflate(e: PointerEvent, i: number) {
    if (!this.snittboks) return;
    e.preventDefault(); e.stopPropagation();
    const ax = (["x", "y", "z"] as const)[Math.floor(i / 2)]; const start = this.snittFlateMidt(i);
    const akse = new THREE.Vector3(ax === "x" ? 1 : 0, ax === "y" ? 1 : 0, ax === "z" ? 1 : 0);
    // planet som inneholder aksen og står mest mulig mot kameraet
    const tilKam = this.perspektiv.position.clone().sub(start); const n = tilKam.sub(akse.clone().multiplyScalar(tilKam.dot(akse))).normalize();
    const plan = new THREE.Plane().setFromNormalAndCoplanarPoint(n, start);
    const pkt = (ev: PointerEvent) => { this.ray.setFromCamera(this.ndc(ev), this.perspektiv); const q = new THREE.Vector3(); return this.ray.ray.intersectPlane(plan, q) ? q : null; };
    const p0 = pkt(e); if (!p0) return; const v0 = i % 2 === 0 ? this.snittboks.min[ax] : this.snittboks.max[ax];
    this.kontroll3d.enabled = false;
    const flytt = (ev: PointerEvent) => {
      const q = pkt(ev); if (!q || !this.snittboks) return; let ny = v0 + q.clone().sub(p0).dot(akse);
      if (i % 2 === 0) ny = Math.min(ny, this.snittboks.max[ax] - 0.05); else ny = Math.max(ny, this.snittboks.min[ax] + 0.05);
      if (i % 2 === 0) this.snittboks.min[ax] = ny; else this.snittboks.max[ax] = ny;
      this.oppdaterSnittPlan(); this.rendre();
    };
    const slipp = () => { window.removeEventListener("pointermove", flytt); window.removeEventListener("pointerup", slipp); this.kontroll3d.enabled = true; };
    window.addEventListener("pointermove", flytt); window.addEventListener("pointerup", slipp);
  }
  /** Skjermpunkt (klientkoordinater) for et punkt i modellen – brukes av testene. */
  tilSkjerm(x: number, y: number, z = this.etasje?.kote ?? 0) {
    const v = new THREE.Vector3(x, y, z).project(this.kamera()); const r = this.renderer.domElement.getBoundingClientRect();
    return { x: r.left + ((v.x + 1) / 2) * r.width, y: r.top + ((1 - v.y) / 2) * r.height };
  }
  private kamera() { return this.modus === "plan" ? this.orto : this.perspektiv; }

  private storrelse() {
    const w = this.vert.clientWidth || 1, hh = this.vert.clientHeight || 1;
    this.renderer.setSize(w, hh, false);
    this.composer?.setSize(w, hh); this.gtao?.setSize(w, hh);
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
    // mens kameraet beveges i 3D: lavere oppløsning, frosne skygger og uten AO – så det går flytende også med store modeller
    const rask = this.modus === "3d" && performance.now() - this.sistBevegelse < 200;
    if (rask !== this.raskModus) {
      this.raskModus = rask;
      const pr = rask ? Math.min(1, window.devicePixelRatio) : Math.min(window.devicePixelRatio, 2);
      if (this.renderer.getPixelRatio() !== pr) { this.renderer.setPixelRatio(pr); (this.composer as any)?.setPixelRatio?.(pr); }
      if (!rask) this.renderer.shadowMap.needsUpdate = true;
    }
    if (this.modus === "plan" && this.etasje) {
      this.kutt.constant = this.etasje.kote + this.kuttHoyde;
      this.renderer.clippingPlanes = [this.kutt];
    } else if (this.modus === "3d" && this.snittboks) this.renderer.clippingPlanes = this.snittPlan;
    else this.renderer.clippingPlanes = [];
    if (this.snittboksLinjer) this.snittboksLinjer.visible = this.modus === "3d" && !!this.snittboks;
    this.snittLokk.visible = this.modus === "3d" && !!this.snittboks;
    // dis mot horisonten i 3D, så bakken ikke slutter med en hard kant
    this.scene.fog = this.modus === "3d" ? this.taake : null;
    if (this.modus === "3d" && this.pen3d) {
      if (!this.composer) {
        try {
          const w = this.vert.clientWidth || 1, h = this.vert.clientHeight || 1;
          this.composer = new EffectComposer(this.renderer);
          this.composer.addPass(new RenderPass(this.scene, this.perspektiv));
          this.gtao = new GTAOPass(this.scene, this.perspektiv, w, h);
          this.gtao.updateGtaoMaterial({ radius: 0.6, distanceExponent: 1.5, thickness: 1, scale: 1.2, samples: 12 });
          this.gtao.blendIntensity = 0.9;
          this.composer.addPass(this.gtao);
          this.composer.addPass(new OutputPass());
          this.composer.setSize(w, h);
        } catch { this.composer = null; this.pen3d = false; }
      }
      this.sol.castShadow = true;
      this.composer && !rask ? this.composer.render() : this.renderer.render(this.scene, kam);
    } else {
      this.sol.castShadow = this.modus === "3d";
      this.renderer.render(this.scene, kam);
    }
    this.oppdaterMerkelapp();
    this.oppdaterEtiketter();
  }

  // ---------- modus og etasje ----------
  /** Kameraet som kan lagres i en visning og settes tilbake. */
  kameraTilstand() {
    return this.modus === "3d"
      ? { modus: "3d", pos: this.perspektiv.position.toArray(), mal: this.kontroll3d.target.toArray(), fov: this.perspektiv.fov }
      : { modus: "plan", pos: this.orto.position.toArray(), mal: this.kontrollPlan.target.toArray(), zoom: this.orto.zoom };
  }
  settKameraTilstand(k: any) {
    if (!k) return;
    if (k.modus === "3d") {
      this.settModus("3d"); this.perspektiv.position.fromArray(k.pos); if (k.fov) this.perspektiv.fov = k.fov; this.perspektiv.updateProjectionMatrix();
      this.kontroll3d.target.fromArray(k.mal); this.kontroll3d.update();
    } else {
      this.settModus("plan"); this.orto.position.fromArray(k.pos); if (k.zoom) this.orto.zoom = k.zoom; this.orto.updateProjectionMatrix();
      this.kontrollPlan.target.fromArray(k.mal); this.kontrollPlan.update();
    }
    this.rendre(); // lagret visning/kamera vises med en gang, ikke først når musa beveges
    this.rendre();
  }
  settModus(m: "plan" | "3d") {
    this.modus = m;
    this.planMaal.visible = m === "3d";
    this.scene.background = m === "3d" ? this.himmel : null;
    if (this.kveld || this.lampeLys.length) this.byggLampelys();
    if (this.guideGruppe) this.guideGruppe.visible = m === "plan";
    this.byggSkySnitt();
    this.skjulAvstandshjelp();
    if (this.fangLapp) this.fangLapp.style.display = "none";
    this.kontroll3d.enabled = m === "3d";
    this.kontrollPlan.enabled = m === "plan";
    this.oppdaterSynlighet();
    if (this.spokEtasje) this.byggSpokelse();
    this.rendre();
  }
  settEtasje(e: { id: string; kote: number; hoyde: number } | null) {
    this.etasje = e; this.fangCache = null; this.spor = [];
    if (this.spokEtasje) this.byggSpokelse();
    this.byggGuider();
    this.byggSkySnitt();
    this.rutenett.position.z = e ? e.kote : 0;
    this.origo.position.z = e ? e.kote + 0.01 : 0;
    this.avsluttTegning();
    this.oppdaterSynlighet();
    this.rendre();
  }
  // mål fra planene vist i 3D (som i et 3D-dokument): linjer og tekst på gulvet i hver etasje
  private planMaal = new THREE.Group();
  settPlanMaal(data: { kote: number; linjer: number[][]; tekster: { p: number[]; tekst: string; vinkel: number; h: number }[] }[] | null) {
    for (const c of this.planMaal.children) { const m = c as THREE.Mesh; m.geometry?.dispose(); const mt = m.material as any; mt?.map?.dispose?.(); mt?.dispose?.(); }
    this.planMaal.clear();
    if (data) {
      const mat = new THREE.LineBasicMaterial({ color: 0x1640b8 });
      for (const e of data) {
        const z = e.kote + 0.03;
        const pts: THREE.Vector3[] = [];
        for (const [x1, y1, x2, y2] of e.linjer) pts.push(new THREE.Vector3(x1, y1, z), new THREE.Vector3(x2, y2, z));
        if (pts.length) { const l = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), mat); l.renderOrder = 30; this.planMaal.add(l); }
        for (const t of e.tekster) {
          const c = document.createElement("canvas"); const g = c.getContext("2d")!; const fs = 64; g.font = `600 ${fs}px sans-serif`;
          const w = Math.ceil(g.measureText(t.tekst).width) + 16; c.width = w; c.height = fs + 16;
          g.font = `600 ${fs}px sans-serif`; g.fillStyle = "#1640b8"; g.textBaseline = "middle"; g.textAlign = "center"; g.fillText(t.tekst, w / 2, c.height / 2);
          const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
          const hm = Math.max(0.16, t.h * 0.13); // teksthøyde i mm på arket ved 1:100 -> meter
          const m = new THREE.Mesh(new THREE.PlaneGeometry(hm * (w / c.height), hm), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
          const v = (t.vinkel * Math.PI) / 180;
          m.position.set(t.p[0] - Math.sin(v) * hm * 0.7, t.p[1] + Math.cos(v) * hm * 0.7, z + 0.005); m.rotation.z = v; m.renderOrder = 31; this.planMaal.add(m);
        }
      }
    }
    if (!this.planMaal.parent) this.scene.add(this.planMaal);
    this.planMaal.visible = this.modus === "3d";
    this.rendre();
  }
  visOperatorer = false;
  settVisOperatorer(v: boolean) { this.visOperatorer = v; this.oppdaterSynlighet(); this.rendre(); }
  private oppdaterSynlighet() {
    for (const el of this.elementer.values()) {
      const rom = el.pakke.klasse === "IfcSpace";
      el.gruppe.visible = this.modus === "3d" ? (!rom || this.visRom3d) : (!this.etasje || el.pakke.etasje === this.etasje.id);
      if (el.pakke.ref && this.skjulteRef.has(el.pakke.ref)) el.gruppe.visible = false;
      if (this.lagFilter && !this.lagFilter(el.pakke.klasse)) el.gruppe.visible = false;
      if (el.pakke.ifcLag && this.skjulteLag.has(el.pakke.ifcLag)) el.gruppe.visible = false;
      if ((el.pakke as any).altSkjult) el.gruppe.visible = false; // designalternativ som ikke er aktivt
      if ((el.pakke as any).mvo && this.mvoSkjul.has((el.pakke as any).mvo)) el.gruppe.visible = false; // slått av i modellvisningen
      if (el.pakke.klasse === "IfcVirtualElement" && this.modus !== "plan") el.gruppe.visible = false; // sonegrenser vises bare i plan
      if ((el.pakke as any).operator && !this.visOperatorer) el.gruppe.visible = false; // skjulte operatorer fra bolske operasjoner
      // Plan med 2D-tegning: modellen tegnes som plansymboler; 3D-formene blir usynlige, men kan fortsatt velges
      const skjul2d = this.modus === "plan" && !!this.planGruppe && !rom && !el.pakke.ref && !this.valgt.has(el.pakke.id) && !this.farger?.has(el.pakke.id);
      el.masker.forEach((m) => { m.visible = !skjul2d; });
      if (el.kanter) el.kanter.visible = !skjul2d;
    }
    if (this.planGruppe) this.planGruppe.visible = this.modus === "plan";
    if (this.bakke) this.bakke.visible = this.modus === "3d";
    this.rutenett.visible = this.modus === "plan";
    this.annoGruppe.visible = this.modus === "plan";
    if (this.underlagObj) { this.underlagObj.visible = this.modus === "plan"; this.underlagObj.position.z = (this.etasje?.kote ?? 0) + 0.002; }
  }

  // ---------- elementer ----------
  /** Hvilket overflatemønster et materiale får i 3D, ut fra materialkategori, navn og hva slags del det er. */
  private monsterFor(klasse: string, m: { navn: string; kategori?: string; gjennomsiktig: number }): number {
    const k = (m.kategori || "").toLowerCase(), n = (m.navn || "").toLowerCase();
    if (m.gjennomsiktig > 0.3) return 0;
    if (/roof/i.test(klasse)) return /metal|steel|stål|plate/.test(k + n) ? 5 : /ceramic|stein|tegl|tile/.test(k + n) ? 2 : 6;
    if (/kledning|panel/.test(n) || (k === "wood" && /wall/i.test(klasse))) return 1;
    if (/brick|masonry|tegl|mur/.test(k + n)) return 3;
    if (/concrete|betong/.test(k + n)) return 4;
    return 0;
  }
  /** Prosedyremønstre i verdenskoordinater (delene har ikke teksturkoordinater): 1 stående kledning, 2 takstein,
   *  3 tegl i forband, 4 betong, 5 stålplater med falser, 6 takpapp. */
  private leggTilMonster(m: THREE.MeshStandardMaterial, mon: number) {
    if (!mon) return;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.vaMon = { value: mon };
      sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vaPos; varying vec3 vaN;")
        .replace("#include <project_vertex>", "#include <project_vertex>\nvaPos = (modelMatrix * vec4(transformed, 1.0)).xyz; vaN = normalize(mat3(modelMatrix) * objectNormal);");
      sh.fragmentShader = sh.fragmentShader.replace("#include <common>", `#include <common>
varying vec3 vaPos; varying vec3 vaN; uniform int vaMon;
float vaH(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vaStoy(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(vaH(i), vaH(i + vec2(1, 0)), f.x), mix(vaH(i + vec2(0, 1)), vaH(i + vec2(1, 1)), f.x), f.y); }
float vaFuge(float g, float b) { return smoothstep(0.0, b, g) * smoothstep(1.0, 1.0 - b, g); }`)
        .replace("#include <color_fragment>", `#include <color_fragment>
{
  vec3 n = normalize(vaN); float loddrett = 1.0 - smoothstep(0.55, 0.8, abs(n.z));
  float u = abs(n.x) > abs(n.y) ? vaPos.y : vaPos.x; float z = vaPos.z; float f = 1.0;
  if (abs(n.z) > 0.8 && vaMon == 4) { u = vaPos.x; z = vaPos.y; } // vannrette flater: mønster i planet, ikke striper
  if (vaMon == 1) { float b = u / 0.148; float g = fract(b);
    f = mix(1.0, mix(0.62, 1.0, vaFuge(g, 0.035)) * (0.94 + 0.1 * vaH(vec2(floor(b), 3.0))) * (0.96 + 0.06 * vaStoy(vec2(b * 4.0, z * 1.5))), loddrett); }
  else if (vaMon == 2) { float r = z / 0.085; float g = fract(r); float rad = floor(r);
    float s = fract(u / 0.3 + 0.5 * mod(rad, 2.0)); f = mix(0.68, 1.0, vaFuge(g, 0.12)) * mix(0.8, 1.0, vaFuge(s, 0.03)) * (0.92 + 0.12 * vaH(vec2(rad, floor(u / 0.3)))); }
  else if (vaMon == 3) { float r = z / 0.075; float rad = floor(r); float s = fract(u / 0.25 + 0.5 * mod(rad, 2.0));
    f = mix(1.0, mix(0.7, 1.0, vaFuge(fract(r), 0.12) * vaFuge(s, 0.04)) * (0.88 + 0.18 * vaH(vec2(rad, floor(u / 0.25 + 0.5 * mod(rad, 2.0))))), loddrett); }
  else if (vaMon == 4) { f = 0.93 + 0.1 * vaStoy(vec2(u, z) * 7.0) + 0.04 * vaStoy(vec2(u, z) * 40.0); }
  else if (vaMon == 5) { float s = fract(u / 0.475); f = mix(0.78, 1.0, vaFuge(s, 0.02)) * (0.97 + 0.04 * vaStoy(vec2(u, z) * 3.0)); }
  else if (vaMon == 6) { f = 0.9 + 0.12 * vaStoy(vec2(u, z) * 25.0); }
  diffuseColor.rgb *= f;
}`);
    };
    m.customProgramCacheKey = () => "vaMon" + mon;
  }
  private materiale(farge: number[], gjennomsiktig: number, monster = 0) {
    const key = farge.map((x) => x.toFixed(3)).join(",") + "|" + gjennomsiktig.toFixed(2) + "|" + monster;
    let m = this.matCache.get(key);
    if (!m) {
      const glass = gjennomsiktig > 0.3;
      m = new THREE.MeshStandardMaterial({ roughness: glass ? 0.04 : monster === 5 ? 0.45 : 0.82, metalness: glass ? 0.0 : monster === 5 ? 0.35 : 0,
        color: new THREE.Color().setRGB(farge[0], farge[1], farge[2], THREE.SRGBColorSpace), side: glass ? THREE.DoubleSide : THREE.FrontSide,
        transparent: gjennomsiktig > 0.01, opacity: glass ? Math.max(0.28, 1 - gjennomsiktig) : 1 - gjennomsiktig, depthWrite: gjennomsiktig < 0.5,
        envMapIntensity: glass ? 2.2 : 1.0,
        polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1,
      });
      this.leggTilMonster(m as THREE.MeshStandardMaterial, monster);
      this.matCache.set(key, m);
    }
    return m;
  }

  leggTil(liste: ElementPakke[]) {
    this.fangCache = null;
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
      // utsparinger og nisjer vises som en svak, gjennomsiktig boks så de kan velges, flyttes og slettes
      const erUts = !!(p as any).utsparing;
      const mats = erUts ? [this.utsMat] : p.ref ? [this.refMat] : erRom ? [this.romMat] : p.mat.length ? p.mat.map((m) => this.materiale(m.farge, m.gjennomsiktig, this.monsterFor(p.klasse, m))) : [this.materiale([0.8, 0.8, 0.8], 0)];
      const gruppe = new THREE.Group(); gruppe.userData.id = p.id;
      const mesh = new THREE.Mesh<THREE.BufferGeometry, THREE.Material | THREE.Material[]>(geo, erRom ? this.romMateriale((p as any).rom?.farge) : mats); mesh.userData.id = p.id;
      const masker: THREE.Mesh[] = [mesh];
      gruppe.add(mesh);
      if (p.ref) { geo.clearGroups(); mesh.material = this.refMat; }
      if (erUts) { geo.clearGroups(); mesh.material = this.utsMat; mesh.renderOrder = 3; }
      if (!erRom && !p.ref && !erUts) { const bak = new THREE.Mesh(geo, this.bakMat); bak.userData.id = p.id; bak.renderOrder = -1; gruppe.add(bak); masker.push(bak); }
      else mesh.renderOrder = 2;
      let kanter: THREE.LineSegments | null = null;
      if (antall < 60000 && !erRom) { kanter = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 25), erUts ? this.utsKant : p.ref ? this.refKant : this.kantMat); gruppe.add(kanter); }
      mesh.userData.base = mesh.material;
      if (!erRom && !p.ref && !erUts) { mesh.castShadow = !p.mat.some((m) => m.gjennomsiktig > 0.3); mesh.receiveShadow = true; }
      this.modell.add(gruppe);
      const el: Element = { pakke: p, gruppe, masker, kanter };
      this.elementer.set(p.id, el);
      if (this.valgt.has(p.id)) this.markerValgt(el, true);
      else if (this.farger) this.brukFarge(el);
    }
    this.oppdaterSynlighet();
    this.tilpassSkygge();
    if (this.snittboks) this.planleggSnittLokk();
    if (this.spokEtasje) this.byggSpokelse();
    if (this.kveld) this.byggLampelys();
    this.rendre();
  }

  private solRetn: THREE.Vector3 | null = null;
  /** Retningen mot sola (null = standard). Sola under horisonten gir ingen direkte sol. */
  settSol(retn: [number, number, number] | null) { this.solRetn = retn ? new THREE.Vector3(...retn) : null; this.tilpassSkygge(); this.rendre(); }
  /** Solens skyggekamera dekker hele modellen (ellers blir skyggene kuttet eller grove). */
  private tilpassSkygge() {
    const b = new THREE.Box3().setFromObject(this.modell); if (b.isEmpty()) return;
    const c = b.getCenter(new THREE.Vector3()); const r = Math.max(5, b.getSize(new THREE.Vector3()).length() / 2);
    // sol- og skyggestudie: retningen fra solposisjonen; ellers ettermiddagssol fra sørvest
    const retn = this.solRetn ? this.solRetn.clone().normalize() : new THREE.Vector3(-0.62, -0.55, 0.56).normalize();
    this.sol.intensity = this.solRetn && this.solRetn.z <= 0.01 ? 0 : 2.2;
    this.sol.position.copy(c).addScaledVector(retn, r * 3); this.sol.target.position.copy(c);
    this.bakke.position.set(c.x, c.y, b.min.z - 0.02);
    const k = this.sol.shadow.camera; k.left = -r; k.right = r; k.top = r; k.bottom = -r; k.near = 0.1; k.far = r * 6; k.updateProjectionMatrix();
  }

  fjern(ids: string[], rendre = true) {
    this.fangCache = null;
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
    this.settSvev(null);
    for (const id of this.valgt) { const el = this.elementer.get(id); if (el) this.markerValgt(el, false); }
    this.valgt = new Set(ids);
    for (const id of this.valgt) { const el = this.elementer.get(id); if (el) this.markerValgt(el, true); }
    if (this.planGruppe) { this.oppdaterSynlighet(); this.oppdaterPlanValg(); }
    if (this.annoListe.length) this.settAnnotasjoner(this.annoListe as any);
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
      if (el.pakke.ref || /IfcSpace|IfcAnnotation|IfcOpening|IfcSite|IfcVirtualElement/.test(el.pakke.klasse)) continue;
      ut.push({ geo: el.masker[0].geometry, mat: el.pakke.mat, klasse: el.pakke.klasse, navn: el.pakke.navn, lys: el.pakke.lys } as any);
    }
    return ut;
  }
  /** 3D-modellen som fil for andre program: glTF (.glb, til visualisering og nettvisning), OBJ, STL (3D-print)
   * eller USDZ (AR på iPhone/iPad). Bare bygningsdeler, ikke rom, åpninger eller referansemodeller. Returnerer base64. */
  async eksporter3d(format: "glb" | "obj" | "stl" | "usdz", medSkjulte = false): Promise<string> {
    const scene = new THREE.Scene(); const rot = new THREE.Group(); scene.add(rot);
    for (const el of this.elementer.values()) {
      if (el.pakke.ref || /IfcSpace|IfcAnnotation|IfcOpening|IfcVirtualElement/.test(el.pakke.klasse)) continue;
      if (!medSkjulte && !el.gruppe.visible) continue;
      const g = new THREE.Group(); g.name = `${el.pakke.navn || el.pakke.klasse} (${el.pakke.klasse})`;
      for (const m of el.masker) { const k = new THREE.Mesh(m.geometry, m.material); k.name = g.name; k.applyMatrix4(m.matrixWorld); g.add(k); }
      rot.add(g);
    }
    if (!rot.children.length) throw new Error("Modellen har ingen synlige bygningsdeler å eksportere");
    if (format === "glb" || format === "usdz") rot.rotation.x = -Math.PI / 2; // disse formatene har y opp; modellen har z opp
    scene.updateMatrixWorld(true);
    const b64 = (buf: ArrayBuffer | Uint8Array) => { const u = buf instanceof Uint8Array ? buf : new Uint8Array(buf); let s = ""; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode(...u.subarray(i, i + 0x8000)); return btoa(s); };
    if (format === "glb") {
      const { GLTFExporter } = await import("three/examples/jsm/exporters/GLTFExporter.js");
      const buf = await new GLTFExporter().parseAsync(scene, { binary: true }) as ArrayBuffer; return b64(buf);
    }
    if (format === "obj") { const { OBJExporter } = await import("three/examples/jsm/exporters/OBJExporter.js"); return b64(new TextEncoder().encode(new OBJExporter().parse(scene))); }
    if (format === "stl") { const { STLExporter } = await import("three/examples/jsm/exporters/STLExporter.js"); const r = new STLExporter().parse(scene, { binary: true }) as unknown as DataView; return b64(new Uint8Array(r.buffer, r.byteOffset, r.byteLength)); }
    const { USDZExporter } = await import("three/examples/jsm/exporters/USDZExporter.js");
    return b64(await new USDZExporter().parseAsync(scene));
  }
  /** Rommene med midtpunkt og gulvhøyde, for kameraer i øyehøyde (interiør). */
  romListe() {
    const ut: { navn: string; x: number; y: number; z: number; bredde: number; dybde: number }[] = [];
    for (const el of this.elementer.values()) {
      if (el.pakke.klasse !== "IfcSpace" || !el.pakke.rom) continue;
      const g = el.masker[0].geometry; g.computeBoundingBox(); const b = g.boundingBox; if (!b) continue;
      ut.push({ navn: `${el.pakke.rom.nummer} ${el.pakke.rom.navn}`.trim(), x: (b.min.x + b.max.x) / 2, y: (b.min.y + b.max.y) / 2, z: b.min.z, bredde: b.max.x - b.min.x, dybde: b.max.y - b.min.y });
    }
    return ut.sort((a, b) => a.navn.localeCompare(b.navn));
  }
  kameraMal() { return { pos: this.perspektiv.position.clone(), mal: this.kontroll3d.target.clone(), fov: this.perspektiv.fov }; }
  /** Setter 3D-kameraet (posisjon, punkt det ser mot, synsvinkel) – brukes når 3D-bilder på ark oppdateres. */
  settKameraMal(k: { pos: number[]; mal: number[]; fov?: number }) {
    this.perspektiv.position.set(k.pos[0], k.pos[1], k.pos[2]); this.kontroll3d.target.set(k.mal[0], k.mal[1], k.mal[2]);
    if (k.fov) { this.perspektiv.fov = k.fov; this.perspektiv.updateProjectionMatrix(); }
    this.perspektiv.lookAt(this.kontroll3d.target); this.kontroll3d.update(); this.rendre();
  }
  /** Bilde av det som vises nå (PNG som data-URL). */
  bilde(): string { this.tegn(); return this.renderer.domElement.toDataURL("image/png"); }
  /** 3D-bilde i høy oppløsning fra det siste 3D-kameraet (også når tegneflaten står i plan) – til ark og presentasjoner.
   * Hjelpelinjer, rutenett og origo tas ikke med. */
  bilde3d(bredde = 2000, hoyde = 1250): string {
    const gml = this.modus; const vis = this.hjelp.visible; const w0 = this.vert.clientWidth || 1, h0 = this.vert.clientHeight || 1;
    const pr = this.renderer.getPixelRatio();
    if (gml !== "3d") this.settModus("3d");
    this.hjelp.visible = false;
    this.renderer.setPixelRatio(1); this.renderer.setSize(bredde, hoyde, false);
    this.perspektiv.aspect = bredde / hoyde; this.perspektiv.updateProjectionMatrix();
    this.renderer.clippingPlanes = this.snittboks ? this.snittPlan : [];
    this.scene.fog = this.taake; this.scene.background = this.himmel;
    this.sol.castShadow = true; this.renderer.shadowMap.needsUpdate = true;
    this.renderer.render(this.scene, this.perspektiv);
    // JPEG holder arket (og prosjektfila) lite; kvaliteten er god nok for trykk på A3
    const data = this.renderer.domElement.toDataURL("image/jpeg", 0.9);
    this.hjelp.visible = vis; this.renderer.setPixelRatio(pr); this.renderer.setSize(w0, h0, false);
    this.perspektiv.aspect = w0 / h0; this.perspektiv.updateProjectionMatrix();
    if (gml !== "3d") this.settModus(gml);
    this.rendre();
    return data;
  }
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
    // i plan skal også mål og 2D-tegning være med i «Vis alt»
    if (this.modus === "plan" && !boks.isEmpty()) for (const a of this.annoListe) for (const q of a.punkter) if (Math.abs(q[0] - m0.x) < grense && Math.abs(q[1] - m0.y) < grense) boks.expandByPoint(new THREE.Vector3(q[0], q[1], boks.min.z));
    // arbeidsark og 2D på tegninger: underlaget (snittet/fasaden) og 2D-elementene bestemmer utsnittet
    if (this.modus === "plan" && boks.isEmpty()) {
      if (this.planGruppe) { const pb = new THREE.Box3().setFromObject(this.planGruppe); if (!pb.isEmpty()) boks.union(pb); }
      for (const a of this.annoListe) for (const q of a.punkter) boks.expandByPoint(new THREE.Vector3(q[0], q[1], 0));
    }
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
  private annoTekster: { p: THREE.Vector3; tekst: string; vinkel?: number; maal?: boolean }[] = [];
  /** 2D-elementene i etasjen (tekst, linjer, mål, koter, skyer, situasjon) – til treff, valg og markering */
  annoListe: { id?: string; art: string; punkter: number[][]; tekst: string; situasjon?: boolean; prim?: any[]; tekstplass?: number }[] = [];
  erAnno(id: string) { return this.annoListe.some((a) => a.id === id); }
  annoAv(id: string) { return this.annoListe.find((a) => a.id === id) || null; }
  /** Avstand i meter fra punktet til 2D-elementet (linjer, kanter og innsettingspunkt). */
  private annoAvstand(a: { art: string; punkter: number[][] }, x: number, y: number) {
    const P = a.punkter; if (!P.length) return Infinity;
    const seg = (p: number[], q: number[]) => { const dx = q[0] - p[0], dy = q[1] - p[1]; const L2 = dx * dx + dy * dy; let t = L2 > 1e-12 ? ((x - p[0]) * dx + (y - p[1]) * dy) / L2 : 0; t = Math.max(0, Math.min(1, t)); return Math.hypot(x - (p[0] + t * dx), y - (p[1] + t * dy)); };
    let d = Math.min(...P.map((p) => Math.hypot(x - p[0], y - p[1])));
    for (let i = 0; i + 1 < P.length; i++) d = Math.min(d, seg(P[i], P[i + 1]));
    if (["skravur", "sky", "grense", "nabobygg"].includes(a.art) && P.length > 2) d = Math.min(d, seg(P[P.length - 1], P[0]));
    if (a.art === "sirkel" && P.length === 2) { const r = Math.hypot(P[1][0] - P[0][0], P[1][1] - P[0][1]); return Math.abs(Math.hypot(x - P[0][0], y - P[0][1]) - r); }
    if (a.art === "spline" && P.length >= 2) { const sp = splinePunkter(P); for (let i = 0; i + 1 < sp.length; i++) d = Math.min(d, seg(sp[i], sp[i + 1])); }
    if (a.art === "bilde" && P.length >= 2) { const [p, q] = P; if (x >= Math.min(p[0], q[0]) && x <= Math.max(p[0], q[0]) && y >= Math.min(p[1], q[1]) && y <= Math.max(p[1], q[1])) return 0; }
    if ((a.art === "sone" || a.art === "detalj") && P.length >= 2) { const [p, q] = P; d = Math.min(d, seg(p, [q[0], p[1]]), seg([q[0], p[1]], q), seg(q, [p[0], q[1]]), seg([p[0], q[1]], p)); }
    if (a.art === "maal" && P.length >= 3) {
      const g = maalGeo(P); if (g) { d = Math.min(d, seg(g.ved(g.tmin), g.ved(g.tmax))); const tp = g.tekst((a as any).tekstplass || 0); d = Math.min(d, Math.hypot(x - tp[0], y - tp[1])); }
    }
    return d;
  }
  /** Nærmeste 2D-element ved markøren i plan, innenfor 8 skjermpunkter (tekst og punktelementer: 14). */
  private annoVed(e: PointerEvent | MouseEvent): string | undefined {
    if (this.modus !== "plan") return undefined;
    const p = this.planPunkt(e); if (!p) return undefined;
    const mpp = this.meterPerPx(); let best: string | undefined; let bd = Infinity;
    for (const a of this.annoListe) {
      if (!a.id || a.art === "akse") continue;
      const tol = (["tekst", "kote", "nordpil", "etikett", "hotspot"].includes(a.art) ? 14 : 8) * mpp;
      const d = this.annoAvstand(a, p.x, p.y);
      if (d <= tol && d < bd) { bd = d; best = a.id; }
    }
    return best;
  }
  settAnnotasjoner(liste: { art: string; punkter: number[][]; tekst: string }[]) {
    this.annoListe = liste as any; this.fangCache = null;
    this.hjelp.remove(this.annoGruppe);
    this.annoGruppe.traverse((o) => { const g = (o as THREE.Mesh).geometry; if (g) g.dispose(); });
    this.annoGruppe = new THREE.Group(); this.annoTekster = [];
    const z = (this.etasje?.kote ?? 0) + 0.05; const mat = new THREE.LineBasicMaterial({ color: this.mork ? 0xe5e7eb : 0x111111, depthTest: false });  // sort på lys bakgrunn, lys på mørk
    const rodMat = new THREE.LineBasicMaterial({ color: 0xef4444, depthTest: false });
    const linjeRod = (a: number[], b: number[]) => { const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(a[0], a[1], z), new THREE.Vector3(b[0], b[1], z)]), rodMat); l.renderOrder = 8; this.annoGruppe.add(l); };
    const valgtMat = new THREE.LineBasicMaterial({ color: 0x6366f1, depthTest: false });
    let aktiv = mat;
    const linje = (a: number[], b: number[]) => { const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(a[0], a[1], z), new THREE.Vector3(b[0], b[1], z)]), aktiv); l.renderOrder = 8; this.annoGruppe.add(l); };
    for (const a of liste as any[]) {
      aktiv = a.id && this.valgt.has(a.id) ? valgtMat : mat;
      if (a.situasjon) {
        // situasjonselementet tegnes av plantegningen; her vises bare markeringen når det er valgt
        if (aktiv === valgtMat) { for (let i = 0; i + 1 < a.punkter.length; i++) linje(a.punkter[i], a.punkter[i + 1]); if (a.art !== "vei" && a.punkter.length > 2) linje(a.punkter[a.punkter.length - 1], a.punkter[0]); }
        continue;
      }
      if (aktiv === valgtMat && ["tekst", "kote", "nordpil"].includes(a.art) && a.punkter.length) {
        const [x, y] = a.punkter[0]; const r = 0.15; linje([x - r, y - r], [x + r, y - r]); linje([x + r, y - r], [x + r, y + r]); linje([x + r, y + r], [x - r, y + r]); linje([x - r, y + r], [x - r, y - r]);
      }
      if (a.art === "maal" && a.punkter.length >= 3 && Array.isArray(a.prim)) {
        // samme linjer, endemerker og tekst som tegningen (motoren lager dem)
        for (const pr of a.prim) {
          if (pr.t === "linje") linje(pr.a, pr.b);
          else if (pr.t === "flate") for (let i = 0; i + 1 < pr.ytre.length; i++) linje(pr.ytre[i], pr.ytre[i + 1]);
          else if (pr.t === "tekst") this.annoTekster.push({ p: new THREE.Vector3(pr.p[0], pr.p[1], z), tekst: pr.tekst, vinkel: pr.vinkel || 0, maal: true });
        }
      } else if (a.art === "maal" && a.punkter.length >= 3) {
        const g = maalGeo(a.punkter); if (!g) continue;
        linje(g.ved(g.tmin), g.ved(g.tmax)); for (const q of a.punkter.slice(0, -1)) linje(q, g.ved((q[0] - g.a[0]) * g.u[0] + (q[1] - g.a[1]) * g.u[1]));
        this.annoTekster.push({ p: new THREE.Vector3(...g.tekst(0), z), tekst: visLengde(g.L) });
      } else if (a.art === "hotspot" && a.punkter.length) {
        // festepunkt: lite kryss med ring, kommer ikke med på tegningene
        const [x, y] = a.punkter[0]; const r = 0.08;
        linje([x - r, y], [x + r, y]); linje([x, y - r], [x, y + r]);
        for (let i = 0; i < 16; i++) { const v0 = (i / 16) * Math.PI * 2, v1 = ((i + 1) / 16) * Math.PI * 2; linje([x + r * 0.6 * Math.cos(v0), y + r * 0.6 * Math.sin(v0)], [x + r * 0.6 * Math.cos(v1), y + r * 0.6 * Math.sin(v1)]); }
      } else if (a.art === "linje" || a.art === "skravur") {
        for (let i = 0; i + 1 < a.punkter.length; i++) linje(a.punkter[i], a.punkter[i + 1]);
        if (a.art === "skravur" && a.punkter.length > 2) linje(a.punkter[a.punkter.length - 1], a.punkter[0]);
      } else if (a.art === "bilde" && a.punkter.length >= 2 && a.data) {
        const [p, q] = a.punkter; let tex = this.bildeTex.get(a.id);
        if (!tex) { tex = new THREE.TextureLoader().load(a.data, () => this.rendre()); tex.colorSpace = THREE.SRGBColorSpace; this.bildeTex.set(a.id, tex); }
        const m = new THREE.Mesh(new THREE.PlaneGeometry(Math.abs(q[0] - p[0]), Math.abs(q[1] - p[1])), new THREE.MeshBasicMaterial({ map: tex, depthTest: false, transparent: true, opacity: 0.95 }));
        m.position.set((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z - 0.01); m.renderOrder = -1; this.annoGruppe.add(m);
        if (aktiv === valgtMat) { linje(p, [q[0], p[1]]); linje([q[0], p[1]], q); linje(q, [p[0], q[1]]); linje([p[0], q[1]], p); }
      } else if (a.art === "detalj" && a.punkter.length === 2) {
        const [p, q] = a.punkter; linje(p, [q[0], p[1]]); linje([q[0], p[1]], q); linje(q, [p[0], q[1]]); linje([p[0], q[1]], p);
        this.annoTekster.push({ p: new THREE.Vector3(Math.max(p[0], q[0]), Math.max(p[1], q[1]), z), tekst: "◯ " + ((a as any).nummer || "D") + (a.tekst ? " " + a.tekst : "") });
      } else if (a.art === "sirkel" && a.punkter.length === 2) {
        const [c, q] = a.punkter; const r = Math.hypot(q[0] - c[0], q[1] - c[1]); const N = 72;
        for (let i = 0; i < N; i++) { const v0 = (i / N) * Math.PI * 2, v1 = ((i + 1) / N) * Math.PI * 2; linje([c[0] + r * Math.cos(v0), c[1] + r * Math.sin(v0)], [c[0] + r * Math.cos(v1), c[1] + r * Math.sin(v1)]); }
      } else if (a.art === "spline" && a.punkter.length >= 2) {
        const sp = splinePunkter(a.punkter); for (let i = 0; i + 1 < sp.length; i++) linje(sp[i], sp[i + 1]);
      } else if (a.art === "bue" && a.punkter.length === 3) {
        const bp = buePunkter(a.punkter[0], a.punkter[1], a.punkter[2]); for (let i = 0; i + 1 < bp.length; i++) linje(bp[i], bp[i + 1]);
      } else if (a.art === "akse" && a.punkter.length === 2) {
        linje(a.punkter[0], a.punkter[1]); this.annoTekster.push({ p: new THREE.Vector3(a.punkter[0][0], a.punkter[0][1], z), tekst: "◯ " + a.tekst }, { p: new THREE.Vector3(a.punkter[1][0], a.punkter[1][1], z), tekst: "◯ " + a.tekst });
      } else if (a.art === "sone" && a.punkter.length >= 1) {
        if (a.tekst.startsWith("Ø")) { const r = parseFloat(a.tekst.slice(1)) / 2000; const c = a.punkter[0]; for (let i = 0; i < 48; i++) { const v0 = (i / 48) * Math.PI * 2, v1 = ((i + 1) / 48) * Math.PI * 2; if (i % 2 === 0) linje([c[0] + r * Math.cos(v0), c[1] + r * Math.sin(v0)], [c[0] + r * Math.cos(v1), c[1] + r * Math.sin(v1)]); } }
        else if (a.punkter.length >= 2) { const [p, q] = a.punkter; linje(p, [q[0], p[1]]); linje([q[0], p[1]], q); linje(q, [p[0], q[1]]); linje([p[0], q[1]], p); }
        this.annoTekster.push({ p: new THREE.Vector3(a.punkter[0][0], a.punkter[0][1], z), tekst: a.tekst });
      } else if (a.art === "kote" && a.punkter.length) {
        this.annoTekster.push({ p: new THREE.Vector3(a.punkter[0][0], a.punkter[0][1], z), tekst: "▼ " + (a.tekst || ((a as any).hoyde ?? 0).toFixed(3).replace(".", ",")) });
      } else if (a.art === "nordpil" && a.punkter.length) {
        this.annoTekster.push({ p: new THREE.Vector3(a.punkter[0][0], a.punkter[0][1], z), tekst: "↑N" });
      } else if (a.art === "etikett" && a.punkter.length === 2) {
        linje(a.punkter[0], a.punkter[1]); this.annoTekster.push({ p: new THREE.Vector3(a.punkter[1][0], a.punkter[1][1], z), tekst: a.tekst.split("\n")[0] });
      } else if (a.art === "sky" && a.punkter.length >= 3) {
        for (let i = 0; i < a.punkter.length; i++) linjeRod(a.punkter[i], a.punkter[(i + 1) % a.punkter.length]);
        this.annoTekster.push({ p: new THREE.Vector3(a.punkter[0][0], a.punkter[0][1], z), tekst: "△ " + a.tekst });
      } else if ((a.art === "vinkel" || a.art === "radius") && a.punkter.length >= 2) {
        for (let i = 1; i < a.punkter.length; i++) linje(a.punkter[0], a.punkter[i]);
        if (a.art === "radius") { const L = Math.hypot(a.punkter[1][0] - a.punkter[0][0], a.punkter[1][1] - a.punkter[0][1]); this.annoTekster.push({ p: new THREE.Vector3((a.punkter[0][0] + a.punkter[1][0]) / 2, (a.punkter[0][1] + a.punkter[1][1]) / 2, z), tekst: "R" + visLengde(L) }); }
        else { const [c, p1, p2] = a.punkter; const v = Math.abs(((Math.atan2(p2[1] - c[1], p2[0] - c[0]) - Math.atan2(p1[1] - c[1], p1[0] - c[0]) + Math.PI * 3) % (Math.PI * 2)) - Math.PI); this.annoTekster.push({ p: new THREE.Vector3(c[0], c[1], z), tekst: ((v * 180) / Math.PI).toFixed(1).replace(".", ",") + "°" }); }
      } else if (a.art === "tekst" && a.punkter.length) this.annoTekster.push({ p: new THREE.Vector3(a.punkter[0][0], a.punkter[0][1], z), tekst: a.tekst });
    }
    this.hjelp.add(this.annoGruppe); this.oppdaterSynlighet(); this.rendre();
  }

  // ---------- plantegning i tegneflaten (som på arket) ----------
  private planGruppe: THREE.Group | null = null;
  private planData: any = null;
  private planTekster: { p: THREE.Vector3; tekst: string; ramme: boolean }[] = [];
  private planFlater = new Map<string, THREE.Mesh[]>();
  private planValgtMat = new THREE.MeshBasicMaterial({ color: 0x6366f1, depthTest: false, side: THREE.DoubleSide });
  // forhåndsmarkering: delen under pekeren lyser svakt opp før du klikker, så du ser hva som blir valgt
  private planSvevMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, depthTest: false, side: THREE.DoubleSide });
  private svevMat = new THREE.MeshLambertMaterial({ color: 0x7dd3fc, transparent: true, opacity: 0.9 });
  private svevId: string | null = null;
  private svevTid = 0;
  private svevLapp: HTMLDivElement | null = null;
  private static SVEV_VERKTOY = new Set(["velg", "pipette", "sproyte", "malflate", "trim", "del", "flytt", "kopier", "roter", "speil", "forleng"]);
  private settSvev(id: string | null, e?: PointerEvent) {
    if (id && this.valgt.has(id)) id = null;
    if (this.svevLapp) {
      const el = id ? this.elementer.get(id) : null;
      if (el && e) { const r = (this.svevLapp.offsetParent || this.renderer.domElement).getBoundingClientRect(); this.svevLapp.textContent = el.pakke.navn || el.pakke.klasse.replace(/^Ifc/, "");
        this.svevLapp.style.left = (e.clientX - r.left + 14) + "px"; this.svevLapp.style.top = (e.clientY - r.top + 16) + "px"; this.svevLapp.style.display = "block"; }
      else this.svevLapp.style.display = "none";
    }
    if (id === this.svevId) return;
    const gammel = this.svevId; this.svevId = id;
    for (const x of [gammel, id]) {
      if (!x || this.valgt.has(x)) continue;
      const pf = this.planFlater.get(x); if (pf) for (const m of pf) m.material = x === id ? this.planSvevMat : m.userData.base;
      const el = this.elementer.get(x); const m0 = el?.masker[0];
      if (m0 && !this.planFlater.get(x)) { if (x === id) { if (!m0.userData.svevOrig) m0.userData.svevOrig = m0.material; m0.material = this.svevMat; } else if (m0.userData.svevOrig) { m0.material = m0.userData.svevOrig; delete m0.userData.svevOrig; } }
    }
    this.rendre();
  }
  private svev(e: PointerEvent) {
    if (e.buttons || !Tegneflate.SVEV_VERKTOY.has(this.verktoy) || this.punkter.length || this.grep) { if (this.svevId || this.svevLapp?.style.display === "block") this.settSvev(null); return; }
    const naa = performance.now(); if (naa - this.svevTid < 40) return; this.svevTid = naa;
    if (!this.svevLapp) { this.svevLapp = document.createElement("div"); this.svevLapp.className = "va-svevlapp"; this.renderer.domElement.parentElement?.appendChild(this.svevLapp); }
    let id: string | undefined; try { id = this.annoVed(e) ? undefined : this.treffId(e); } catch { id = undefined; }
    this.settSvev(id || null, e);
  }
  private oppdaterPlanValg() {
    for (const [id, l] of this.planFlater) for (const m of l) m.material = this.valgt.has(id) ? this.planValgtMat : m.userData.base;
  }
  /** Viser plantegningen fra motoren: kuttede deler fylt, projeksjon, dørslag, trapper, merker og hull. null = vis 3D-formene. */
  settPlanvisning(d: null | { linjer: Record<string, number[]>; flater: { ytre: number[][]; hull: number[][][]; fyll: string | null; lag: string; stiplet: boolean }[]; tekster: { p: number[]; tekst: string; ramme: boolean }[] }) {
    if (this.planGruppe) { this.hjelp.remove(this.planGruppe); this.planGruppe.traverse((o) => { const m = o as THREE.Mesh; m.geometry?.dispose(); }); this.planGruppe = null; }
    this.planData = d; this.planTekster = []; this.planFlater.clear();
    if (d && this.etasje) {
      const z = this.etasje.kote + 0.012;
      const g = new THREE.Group();
      const M = this.mork;
      const strek = M ? 0xe3e7f2 : 0x161925, svak = M ? 0x9aa2bb : 0x5b6278;
      const fyllVegg = M ? 0x59607a : 0x3f4458, fyllDekke = M ? 0x3a3f55 : 0xb8bdcb, bak = M ? 0x131521 : 0xf8fafc, eks = M ? 0x7b8197 : 0xc9ccd4;
      const fyllMat = new Map<number, THREE.Material>();
      const fm = (c: number) => { let m = fyllMat.get(c); if (!m) { m = new THREE.MeshBasicMaterial({ color: c, depthTest: false, side: THREE.DoubleSide }); fyllMat.set(c, m); } return m; };
      for (const f of d.flater) {
        if (!f.fyll || f.fyll === "none") continue;
        // sjikt har egen materialfarge (som på arket); i mørkt tema dempes den litt mot bakgrunnen
        const egen = f.lag === "sjikt" && f.fyll.startsWith("#") ? new THREE.Color(f.fyll).lerp(new THREE.Color(bak), M ? 0.28 : 0).getHex() : null;
        // terrengflater og andre flater i projeksjon med egen farge: svak tone mot bakgrunnen, så de ikke dekker tegningen
        const kjent = ["#ffffff", "#c9ccd4", "#4a4f5c", "#7d8391", "#d4d7e0"].includes(f.fyll);
        const svakFarge = f.lag === "projeksjon" && f.fyll.startsWith("#") && !kjent ? new THREE.Color(f.fyll).lerp(new THREE.Color(bak), M ? 0.82 : 0.7).getHex() : null;
        const c = egen ?? svakFarge ?? (f.fyll === "#ffffff" ? bak : f.fyll === "#c9ccd4" ? eks : f.fyll === "#4a4f5c" || f.fyll === "#7d8391" ? fyllVegg : fyllDekke);
        const sh = new THREE.Shape(f.ytre.map(([x, y]) => new THREE.Vector2(x, y)));
        for (const h of f.hull || []) sh.holes.push(new THREE.Path(h.map(([x, y]) => new THREE.Vector2(x, y))));
        const m = new THREE.Mesh(new THREE.ShapeGeometry(sh), fm(c)); m.position.z = z; m.renderOrder = svakFarge != null ? 2 : 6; g.add(m);
        if ((f as any).el) { m.userData.base = m.material; const l = this.planFlater.get((f as any).el) || []; l.push(m); this.planFlater.set((f as any).el, l); }
      }
      // omriss av de kuttede flatene
      const kant: number[] = [], kantSt: number[] = [];
      for (const f of d.flater) {
        if (f.lag === "sjikt") continue; // sjiktgrensene kommer som egne tynne linjer
        const ut = f.stiplet ? kantSt : kant;
        for (const ring of [f.ytre, ...(f.hull || [])]) for (let i = 0; i + 1 < ring.length; i++) ut.push(ring[i][0], ring[i][1], ring[i + 1][0], ring[i + 1][1]);
      }
      const leggLinjer = (xy: number[], farge: number, stiplet: boolean, orden: number) => {
        if (!xy.length) return;
        const pos = new Float32Array((xy.length / 2) * 3);
        for (let i = 0, j = 0; i < xy.length; i += 2, j += 3) { pos[j] = xy[i]; pos[j + 1] = xy[i + 1]; pos[j + 2] = z + 0.001; }
        const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
        const mat = stiplet ? new THREE.LineDashedMaterial({ color: farge, dashSize: 0.08, gapSize: 0.06, depthTest: false }) : new THREE.LineBasicMaterial({ color: farge, depthTest: false });
        const l = new THREE.LineSegments(geo, mat); if (stiplet) l.computeLineDistances(); l.renderOrder = orden; g.add(l);
      };
      leggLinjer(kant, strek, false, 8); leggLinjer(kantSt, strek, true, 8);
      for (const [k, xy] of Object.entries(d.linjer)) {
        const [lag, st] = k.split("|");
        leggLinjer(xy, lag === "projeksjon" || lag === "skjult" ? svak : lag === "skravur" || lag === "sjikt" ? (M ? 0x2b2f44 : 0x5b6278) : strek, st === "1", lag === "skravur" || lag === "sjikt" ? 7.5 : 7);
      }
      for (const t of d.tekster) this.planTekster.push({ p: new THREE.Vector3(t.p[0], t.p[1], z), tekst: t.tekst, ramme: t.ramme });
      this.planGruppe = g; this.hjelp.add(g); this.oppdaterPlanValg();
    }
    this.oppdaterSynlighet(); this.rendre();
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
      // måltekst står over linjen og følger retningen (som på tegningen)
      const rot = a.maal ? `;transform:translate(-50%,-50%) rotate(${-(a.vinkel || 0)}deg) translateY(-8px)` : "";
      ut.push(`<div class="anno${a.maal ? " maaltekst" : ""}" style="left:${((v.x + 1) / 2) * this.vert.clientWidth}px;top:${((1 - v.y) / 2) * this.vert.clientHeight}px${rot}">${esc(a.tekst)}</div>`);
    }
    if (this.modus === "plan" && this.verktoy === "velg" && this.valgt.size === 1) for (const id of this.valgt) {
      const m = this.maalGrep(id); if (!m) continue;
      const pos = (q: number[]) => { const v = new THREE.Vector3(q[0], q[1], this.etasje?.kote ?? 0).project(this.orto); return `left:${((v.x + 1) / 2) * this.vert.clientWidth}px;top:${((1 - v.y) / 2) * this.vert.clientHeight}px`; };
      for (const g of m) ut.push(`<div class="grep ${g.art === "linje" ? "maallinje" : g.art === "tekst" ? "maaltekstgrep" : ""}" title="${esc(g.art === "linje" ? t("Dra målelinjen ut eller inn") : g.art === "tekst" ? t("Flytt teksten langs linjen") : t("Flytt målepunktet"))}" style="${pos(g.p)}"></div>`);
    }
    if (this.modus === "plan" && this.verktoy === "velg" && this.valgt.size === 1) for (const id of this.valgt) {
      const pos = (x: number, y: number) => { const v = new THREE.Vector3(x, y, this.etasje?.kote ?? 0).project(this.orto); return `left:${((v.x + 1) / 2) * this.vert.clientWidth}px;top:${((1 - v.y) / 2) * this.vert.clientHeight}px`; };
      for (const ring of this.ringer(id)) {
        const om = ring.pts; const kl = ring.hull ? " hull" : "";
        for (let i = 0; i < om.length; i++) {
          const q = om[(i + 1) % om.length];
          const bi = this.iBue(om, i), bj = this.iBue(om, (i + 1) % om.length);
          if (!bi) ut.push(`<div class="grep${kl}" style="${pos(om[i][0], om[i][1])}"></div>`);
          if (!bi && !bj) ut.push(`<div class="grep midt${kl}" style="${pos((om[i][0] + q[0]) / 2, (om[i][1] + q[1]) / 2)}"></div>`);
        }
      }
    }
    if (this.modus === "plan" && this.verktoy === "velg") for (const id of this.valgt) {
      const a = this.elementer.get(id)?.pakke.akse; if (!a) continue;
      for (const [x, y] of [[a[0], a[1]], [a[2], a[3]]]) {
        const v = new THREE.Vector3(x, y, this.etasje?.kote ?? 0).project(this.orto);
        ut.push(`<div class="grep" style="left:${((v.x + 1) / 2) * this.vert.clientWidth}px;top:${((1 - v.y) / 2) * this.vert.clientHeight}px"></div>`);
      }
    }
    if (this.modus === "plan" && this.planGruppe) for (const a of this.planTekster) {
      const v = a.p.clone().project(this.orto);
      ut.push(`<div class="${a.ramme ? "merke" : "anno"}" style="left:${((v.x + 1) / 2) * this.vert.clientWidth}px;top:${((1 - v.y) / 2) * this.vert.clientHeight}px">${esc(a.tekst)}</div>`);
    }
    {
      const o = new THREE.Vector3(0, 0, this.modus === "plan" ? (this.etasje?.kote ?? 0) : 0).project(this.kamera());
      if (o.z < 1 && Math.abs(o.x) <= 1 && Math.abs(o.y) <= 1) ut.push(`<div class="origo" style="left:${((o.x + 1) / 2) * this.vert.clientWidth}px;top:${((1 - o.y) / 2) * this.vert.clientHeight}px">0,0</div>`);
    }
    if (this.modus === "3d") for (const m of this.maalinger3d) {
      const c = m.a.clone().add(m.b).multiplyScalar(0.5).project(this.perspektiv); if (c.z > 1) continue;
      const L = m.a.distanceTo(m.b), dz = m.b.z - m.a.z;
      const mmTxt = (x: number) => (imperial ? visLengde(x) : Math.round(x * 1000).toLocaleString("nb-NO"));
      ut.push(`<div class="maal3d" style="left:${((c.x + 1) / 2) * this.vert.clientWidth}px;top:${((1 - c.y) / 2) * this.vert.clientHeight}px">${mmTxt(L)} ${enhetNavn()}${Math.abs(dz) > 0.0005 ? `<span>Δz ${dz > 0 ? "+" : ""}${mmTxt(dz)}</span>` : ""}</div>`);
    }
    this.etiketter.innerHTML = ut.join("");
  }

  // ---------- verktøy ----------
  settVerktoy(v: Verktoy) { this.skjulAvstandshjelp();
    this.settSvev(null); this.verktoy = v; try { this.renderer.domElement.style.cursor = kursorFor(v); } catch { /* */ } this.avsluttTegning(); this.grep = null; if (this.grepPalett) this.grepPalett.style.display = "none";
    if (this.fangLapp) this.fangLapp.style.display = "none";
    this.h.hint(v);
  }
  private avsluttTegning() {
    this.punkter = []; this.lengdeTekst = ""; this.vinkelTekst = ""; this.aktivtFelt = "lengde"; this.h.lengdeBuffer("");
    this.settForhand(null); this.aapningForslag = null; this.festMerke.visible = false;
    this.merkelapp.style.display = "none";
    this.rendre(); this.h.hint(this.verktoy);
  }
  nullstillSpor() { this.spor = []; this.sisteFang = { art: "", linjer: [] }; this.visHjelpelinjer(); this.rendre(); }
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
  // ---------- tegnehjelp: fangpunkter, hjelpelinjer og sporing ----------
  veggTykkelse = 0.2;
  kuttHoyde = 1.2;
  /** Lagkombinasjon: hvilke klasser som vises. null = alle. */
  lagFilter: ((klasse: string) => boolean) | null = null;
  settKuttHoyde(h: number) { this.kuttHoyde = h; this.fangCache = null; this.byggSkySnitt(); this.rendre(); }
  /** lag (IfcPresentationLayer) som er slått av, og lag som er låst (kan ses, men ikke velges eller endres) */
  skjulteLag = new Set<string>(); lasteLag = new Set<string>();
  settLagTilstand(skjult: string[], last: string[]) { this.skjulteLag = new Set(skjult); this.lasteLag = new Set(last); this.oppdaterSynlighet(); this.rendre(); }
  lagAv(id: string) { return this.elementer.get(id)?.pakke.ifcLag || ""; }
  private mvoSkjul = new Set<string>();
  /** Modellvisning: grupper av deler som ikke vises (innredning, elektro, takutstyr …). */
  settModellvisning(skjul: string[]) { this.mvoSkjul = new Set(skjul); this.fangCache = null; this.oppdaterSynlighet(); if (this.kveld) this.byggLampelys(); this.rendre(); }
  settLagFilter(f: ((klasse: string) => boolean) | null) { this.lagFilter = f; this.oppdaterSynlighet(); this.rendre(); }
  private forlengVegg: string | null = null;
  private forlengLinje: { id: string; punkt: [number, number] } | null = null;
  /** Veggen nærmest punktet (innenfor 12 skjermpunkter fra veggkroppen). */
  private veggVed(P: THREE.Vector3) {
    let best: string | null = null, bd = 12 * this.meterPerPx();
    for (const el of this.elementer.values()) {
      const a = el.pakke.akse; if (!a || (this.etasje && el.pakke.etasje !== this.etasje.id)) continue;
      const q = narmestPaaSeg(new THREE.Vector2(P.x, P.y), new THREE.Vector2(a[0], a[1]), new THREE.Vector2(a[2], a[3]));
      const d = Math.max(0, q.distanceTo(new THREE.Vector2(P.x, P.y)) - (el.pakke.tykkelse ?? 0.2));
      if (d < bd) { bd = d; best = el.pakke.id; }
    }
    return best;
  }
  veggRef: "ute" | "senter" | "inne" = "ute";
  /** F under tegning: veggen legges på den andre siden av linjen (sjiktene speiles), dører og vinduer slår til motsatt side. */
  snudd = false;
  /** Antall punkter i trappens senterlinje: 2 = rett, 3 = L, 4 = U. */
  trappPunkter = 2;
  trappBredde = 1.0;
  tegnemaate: "enkel" | "kjede" | "rektangel" | "bue" = "kjede";
  bjelkeBue = false; // bjelkeverktøyet tegner en bue (start, slutt, punkt på buen)
  /** Rom: innerkant/referanselinje = klikk inni (automatisk), rektangel = to hjørner, polygon = klikk hjørnene. */
  romMetode: "innerkant" | "referanselinje" | "rektangel" | "polygon" = "innerkant";
  sporing = true;
  soneForm: "sirkel" | "rektangel" = "sirkel";
  private spor: THREE.Vector3[] = [];
  private analytiskGruppe: THREE.Group | null = null;
  /** Analytisk konstruksjonsmodell i 3D: staver (rød), flater (blå) og knutepunkter/opplager (grønn). null skjuler. */
  settAnalytisk(g: { staver: number[][][]; flater: number[][][]; knuter: { p: number[]; opplager: boolean }[] } | null) {
    if (this.analytiskGruppe) { this.scene.remove(this.analytiskGruppe); this.analytiskGruppe.traverse((o) => { (o as THREE.Mesh).geometry?.dispose(); }); this.analytiskGruppe = null; }
    if (g) {
      const gr = new THREE.Group(); const V = (q: number[]) => new THREE.Vector3(q[0], q[1], q[2]);
      if (g.staver.length) { const pts: THREE.Vector3[] = []; for (const [a, b] of g.staver) pts.push(V(a), V(b));
        const l = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0xef4444, depthTest: false })); l.renderOrder = 11; gr.add(l); }
      for (const f of g.flater) {
        const ring = [...f, f[0]].map(V); const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints(ring), new THREE.LineBasicMaterial({ color: 0x3b82f6, depthTest: false })); l.renderOrder = 11; gr.add(l);
        if (f.length >= 3) { const pos: number[] = []; for (let i = 1; i < f.length - 1; i++) pos.push(...f[0], ...f[i], ...f[i + 1]);
          const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
          const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0x3b82f6, transparent: true, opacity: 0.18, side: THREE.DoubleSide, depthWrite: false })); m.renderOrder = 10; gr.add(m); }
      }
      for (const k of g.knuter) { const m = new THREE.Mesh(k.opplager ? new THREE.ConeGeometry(0.12, 0.2, 4) : new THREE.SphereGeometry(0.06, 10, 8), new THREE.MeshBasicMaterial({ color: k.opplager ? 0x22c55e : 0xfacc15, depthTest: false }));
        m.position.set(k.p[0], k.p[1], k.p[2] - (k.opplager ? 0.1 : 0)); if (k.opplager) m.rotation.x = -Math.PI / 2; m.renderOrder = 12; gr.add(m); }
      this.analytiskGruppe = gr; this.scene.add(gr);
    }
    this.rendre();
  }
  private guider: Record<string, number[][]> = {};
  // ---------- punktskyer (underlag) ----------
  private skyer = new Map<string, { punkter: THREE.Points; pos: Float32Array }>();
  private skySnitt: THREE.Points | null = null;
  private skyFang: THREE.Vector2[] = [];
  settPunktsky(id: string, b64: string | null, farger?: string | null) {
    const gml = this.skyer.get(id); if (gml) { this.scene.remove(gml.punkter); gml.punkter.geometry.dispose(); (gml.punkter.material as THREE.Material).dispose(); this.skyer.delete(id); }
    if (b64) {
      const bin = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)); const pos = new Float32Array(bin.buffer);
      const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
      let mat: THREE.PointsMaterial;
      if (farger) { const fb = Uint8Array.from(atob(farger), (c) => c.charCodeAt(0)); geo.setAttribute("color", new THREE.BufferAttribute(fb, 3, true)); mat = new THREE.PointsMaterial({ size: 2, sizeAttenuation: false, vertexColors: true }); }
      else mat = new THREE.PointsMaterial({ size: 2, sizeAttenuation: false, color: 0x9aa4b8 });
      geo.computeBoundingSphere();
      const p = new THREE.Points(geo, mat); p.renderOrder = 1; this.scene.add(p); this.skyer.set(id, { punkter: p, pos });
    }
    this.byggSkySnitt(); this.rendre();
  }
  /** I planen vises punktene i et tynt bånd rundt kutthøyden (som et snitt gjennom skyen), og de kan festes til. */
  private byggSkySnitt() {
    if (this.skySnitt) { this.hjelp.remove(this.skySnitt); this.skySnitt.geometry.dispose(); this.skySnitt = null; }
    this.skyFang = [];
    const plan = this.modus === "plan";
    for (const s of this.skyer.values()) s.punkter.visible = !plan;
    if (!plan || !this.skyer.size) return;
    const zc = (this.etasje?.kote ?? 0) + this.kuttHoyde; const ut: number[] = []; const zv = (this.etasje?.kote ?? 0) + 0.015;
    for (const s of this.skyer.values()) { const a = s.pos; for (let i = 0; i < a.length; i += 3) if (Math.abs(a[i + 2] - zc) < 0.05) ut.push(a[i], a[i + 1], zv); }
    if (!ut.length) return;
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(ut), 3));
    this.skySnitt = new THREE.Points(geo, new THREE.PointsMaterial({ size: 2, sizeAttenuation: false, color: 0xf472b6, depthTest: false })); this.skySnitt.renderOrder = 7; this.hjelp.add(this.skySnitt);
    const steg = Math.max(1, Math.floor(ut.length / 3 / 4000)); for (let i = 0; i < ut.length; i += 3 * steg) this.skyFang.push(new THREE.Vector2(ut[i], ut[i + 1]));
    this.fangCache = null;
  }
  private guideGruppe: THREE.Group | null = null;
  /** Hjelpelinjene for alle etasjer (fra prosjektet). */
  settHjelpelinjer(l: Record<string, number[][]>) { this.guider = l || {}; this.fangCache = null; this.byggGuider(); this.rendre(); }
  private guideSegmenter(): { a: THREE.Vector2; b: THREE.Vector2 }[] {
    const l = (this.etasje && this.guider[this.etasje.id]) || [];
    return l.map(([x1, y1, x2, y2]) => { const d = new THREE.Vector2(x2 - x1, y2 - y1).normalize(); const o = new THREE.Vector2(x1, y1);
      return { a: o.clone().addScaledVector(d, -300), b: o.clone().addScaledVector(d, 300) }; });
  }
  private byggGuider() {
    if (this.guideGruppe) { this.hjelp.remove(this.guideGruppe); this.guideGruppe.traverse((o) => (o as THREE.Line).geometry?.dispose()); this.guideGruppe = null; }
    const seg = this.guideSegmenter(); if (!seg.length) return;
    const z = (this.etasje?.kote ?? 0) + 0.02; const pts: THREE.Vector3[] = [];
    for (const g of seg) pts.push(new THREE.Vector3(g.a.x, g.a.y, z), new THREE.Vector3(g.b.x, g.b.y, z));
    const ls = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineDashedMaterial({ color: 0xf59e0b, dashSize: 0.25, gapSize: 0.15, depthTest: false, transparent: true, opacity: 0.85 }));
    ls.computeLineDistances(); ls.renderOrder = 8; ls.visible = this.modus === "plan";
    this.guideGruppe = new THREE.Group(); this.guideGruppe.add(ls); this.hjelp.add(this.guideGruppe);
  }
  private fangCache: { punkter: { p: THREE.Vector2; art: string }[]; kanter: { a: THREE.Vector2; b: THREE.Vector2 }[] } | null = null;
  private hjelpLinjer = new THREE.Group();
  private fangLapp!: HTMLDivElement;
  private vinkelTekst = "";
  private aktivtFelt: "lengde" | "vinkel" = "lengde";
  private sisteFang: { art: string; linjer: { o: THREE.Vector2; d: THREE.Vector2 }[] } = { art: "", linjer: [] };
  ugyldigFang() { this.fangCache = null; }

  // ---------- spøkelsesetasje: en annen etasje vist som svake konturer i planen, med festepunkter ----------
  private spokEtasje: { id: string; kote: number } | null = null;
  private spokelseGruppe: THREE.Group | null = null;
  /** Viser etasjen (konturene) under tegningen i planen, og lar en feste til hjørnene og kantene der. null = av. */
  settSpokelse(e: { id: string; kote: number } | null) { this.spokEtasje = e; this.fangCache = null; this.byggSpokelse(); this.rendre(); }
  private spokelseLinjer(): { a: THREE.Vector2; b: THREE.Vector2 }[] {
    const sp = this.spokEtasje; if (!sp) return [];
    const ut: { a: THREE.Vector2; b: THREE.Vector2 }[] = []; const zc = sp.kote + this.kuttHoyde + 1e-3;
    for (const el of this.elementer.values()) {
      if (el.pakke.etasje !== sp.id || el.pakke.ref || /IfcSpace|IfcAnnotation|IfcOpening|IfcSite|IfcGeographic/.test(el.pakke.klasse)) continue;
      const a = el.pakke.akse;
      if (a) {
        const dx = a[2] - a[0], dy = a[3] - a[1]; const L = Math.hypot(dx, dy); if (L < 1e-6) continue;
        const nx = -dy / L, ny = dx / L; const T = el.pakke.tykkelse ?? 0.2; const y0 = el.pakke.y0 ?? 0;
        for (const off of [y0, y0 + T]) ut.push({ a: new THREE.Vector2(a[0] + nx * off, a[1] + ny * off), b: new THREE.Vector2(a[2] + nx * off, a[3] + ny * off) });
        ut.push({ a: new THREE.Vector2(a[0] + nx * y0, a[1] + ny * y0), b: new THREE.Vector2(a[0] + nx * (y0 + T), a[1] + ny * (y0 + T)) });
        ut.push({ a: new THREE.Vector2(a[2] + nx * y0, a[3] + ny * y0), b: new THREE.Vector2(a[2] + nx * (y0 + T), a[3] + ny * (y0 + T)) });
        continue;
      }
      const k = el.kanter; if (!k) continue;
      const pos = k.geometry.getAttribute("position") as THREE.BufferAttribute; if (!pos || pos.count > 8000) continue;
      // nederste vannrette kanter (fotavtrykket) for søyler, dekker, trapper, utstyr …
      let zmin = Infinity; for (let i = 0; i < pos.count; i++) zmin = Math.min(zmin, pos.getZ(i));
      for (let i = 0; i < pos.count; i += 2) {
        const az = pos.getZ(i), bz = pos.getZ(i + 1);
        if (Math.abs(az - bz) > 1e-3 || az > zc || az > zmin + 0.6) continue;
        const p1 = new THREE.Vector2(pos.getX(i), pos.getY(i)), p2 = new THREE.Vector2(pos.getX(i + 1), pos.getY(i + 1));
        if (p1.distanceTo(p2) > 1e-3) ut.push({ a: p1, b: p2 });
      }
    }
    return ut;
  }
  private byggSpokelse() {
    if (this.spokelseGruppe) { this.hjelp.remove(this.spokelseGruppe); this.spokelseGruppe.traverse((o) => (o as THREE.LineSegments).geometry?.dispose()); this.spokelseGruppe = null; }
    if (!this.spokEtasje || this.modus !== "plan") return;
    const l = this.spokelseLinjer(); if (!l.length) return;
    const z = (this.etasje?.kote ?? 0) + 0.004; const arr = new Float32Array(l.length * 6);
    l.forEach((s2, i) => { arr.set([s2.a.x, s2.a.y, z, s2.b.x, s2.b.y, z], i * 6); });
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(arr, 3));
    const mat = new THREE.LineDashedMaterial({ color: 0x8aa0c8, dashSize: 0.12, gapSize: 0.08, transparent: true, opacity: 0.75, depthTest: false });
    const ls = new THREE.LineSegments(g, mat); ls.computeLineDistances(); ls.renderOrder = 5;
    this.spokelseGruppe = new THREE.Group(); this.spokelseGruppe.add(ls); this.hjelp.add(this.spokelseGruppe);
  }

  private byggFang() {
    const z0 = this.etasje ? this.etasje.kote : 0; const zc = z0 + this.kuttHoyde + 1e-3;
    const punkter: { p: THREE.Vector2; art: string }[] = []; const kanter: { a: THREE.Vector2; b: THREE.Vector2 }[] = [];
    const nokler = new Set<string>();
    const leggP = (x: number, y: number, art: string) => { const k = `${x.toFixed(3)},${y.toFixed(3)}`; if (nokler.has(k)) return; nokler.add(k); punkter.push({ p: new THREE.Vector2(x, y), art }); };
    for (const el of this.elementer.values()) {
      if (this.etasje && el.pakke.etasje !== this.etasje.id) continue;
      if (/IfcSpace|IfcAnnotation/.test(el.pakke.klasse)) continue;
      const a = el.pakke.akse;
      if (a) {
        const dx = a[2] - a[0], dy = a[3] - a[1]; const L = Math.hypot(dx, dy); if (L < 1e-6) continue;
        const ux = dx / L, uy = dy / L, nx = -uy, ny = ux; const T = el.pakke.tykkelse ?? 0.2; const y0 = el.pakke.y0 ?? 0;
        leggP(a[0], a[1], "Endepunkt"); leggP(a[2], a[3], "Endepunkt"); leggP((a[0] + a[2]) / 2, (a[1] + a[3]) / 2, "Midtpunkt");
        for (const off of [y0, y0 + T]) {
          const p1 = new THREE.Vector2(a[0] + nx * off, a[1] + ny * off), p2 = new THREE.Vector2(a[2] + nx * off, a[3] + ny * off);
          kanter.push({ a: p1, b: p2 }); leggP(p1.x, p1.y, "Hjørne"); leggP(p2.x, p2.y, "Hjørne"); leggP((p1.x + p2.x) / 2, (p1.y + p2.y) / 2, "Midtpunkt");
        }
        // grensene mellom sjiktene (kledning, lekter, vindsperre, stender, gips …): mål og linjer kan festes til hvert sjikt
        for (const off of ((el.pakke as any).sjikt || []) as number[]) {
          if (off <= y0 + 1e-4 || off >= y0 + T - 1e-4) continue;
          const p1 = new THREE.Vector2(a[0] + nx * off, a[1] + ny * off), p2 = new THREE.Vector2(a[2] + nx * off, a[3] + ny * off);
          kanter.push({ a: p1, b: p2 }); leggP(p1.x, p1.y, "Sjikt"); leggP(p2.x, p2.y, "Sjikt");
        }
        continue;
      }
      // andre deler: kantlinjene som ligger i planet under kuttet
      const k = el.kanter; if (!k) continue;
      const pos = k.geometry.getAttribute("position") as THREE.BufferAttribute; if (!pos || pos.count > 6000) continue;
      for (let i = 0; i < pos.count; i += 2) {
        const az = pos.getZ(i), bz = pos.getZ(i + 1);
        if (Math.abs(az - bz) > 1e-3 || az > zc || az < z0 - 0.5) continue;
        const p1 = new THREE.Vector2(pos.getX(i), pos.getY(i)), p2 = new THREE.Vector2(pos.getX(i + 1), pos.getY(i + 1));
        if (p1.distanceTo(p2) < 1e-3) continue;
        kanter.push({ a: p1, b: p2 }); leggP(p1.x, p1.y, "Hjørne"); leggP(p2.x, p2.y, "Hjørne");
      }
    }
    for (const q of this.skyFang) leggP(q.x, q.y, "Punktsky");
    // hjelpelinjer i etasjen: uendelige linjer man fester til, med kryss mot hverandre og delene
    for (const g of this.guideSegmenter()) kanter.push(g);
    // spøkelsesetasjen: hjørner, midtpunkter og kanter kan festes til (art «Etasjen under/over»)
    if (this.spokEtasje) {
      const art = this.etasje && this.spokEtasje.kote < this.etasje.kote ? "Etasjen under" : "Etasjen over";
      for (const sg of this.spokelseLinjer()) { kanter.push(sg); leggP(sg.a.x, sg.a.y, art); leggP(sg.b.x, sg.b.y, art); leggP((sg.a.x + sg.b.x) / 2, (sg.a.y + sg.b.y) / 2, "Midtpunkt"); }
    }
    // 2D-elementer: festepunkter (hotspot), endepunkter og midtpunkter på linjer og hjørner i skravurer
    for (const a of this.annoListe) {
      if (a.situasjon) continue;
      if (a.art === "hotspot" && a.punkter.length) leggP(a.punkter[0][0], a.punkter[0][1], "Festepunkt");
      else if ((a.art === "linje" || a.art === "skravur") && a.punkter.length >= 2) {
        for (let i = 0; i < a.punkter.length; i++) {
          const q = a.punkter[i]; leggP(q[0], q[1], "Endepunkt");
          const n2 = a.punkter[i + 1] ?? (a.art === "skravur" ? a.punkter[0] : null);
          if (n2) { const A = new THREE.Vector2(q[0], q[1]), B = new THREE.Vector2(n2[0], n2[1]); kanter.push({ a: A, b: B }); leggP((q[0] + n2[0]) / 2, (q[1] + n2[1]) / 2, "Midtpunkt"); }
        }
      }
    }
    // kryss mellom kantlinjer (bare når det ikke er altfor mange)
    if (kanter.length < 1500) {
      for (let i = 0; i < kanter.length; i++) for (let j = i + 1; j < kanter.length; j++) {
        const x = kryssSeg(kanter[i].a, kanter[i].b, kanter[j].a, kanter[j].b); if (x) leggP(x.x, x.y, "Kryss");
      }
    }
    this.fangCache = { punkter, kanter };
    return this.fangCache;
  }

  private fest(p: THREE.Vector3): { p: THREE.Vector3; festet: boolean } {
    const mpp = this.meterPerPx(); const tol = 10 * mpp;
    const z = p.z; const P = new THREE.Vector2(p.x, p.y);
    const c = this.fangCache || this.byggFang();
    const sist = this.grep ? new THREE.Vector2(this.grep.fast.x, this.grep.fast.y) : this.punkter.length ? new THREE.Vector2(this.punkter[this.punkter.length - 1].x, this.punkter[this.punkter.length - 1].y) : null;
    const ut = (q: THREE.Vector2, art: string, linjer: { o: THREE.Vector2; d: THREE.Vector2 }[] = []) => { this.sisteFang = { art: art ? t(art) : "", linjer }; return { p: new THREE.Vector3(q.x, q.y, z), festet: art !== "" }; };
    // Shift: bare 45°-retninger fra forrige punkt
    if (sist && this.shift) {
      const d = P.clone().sub(sist); const v = Math.round(Math.atan2(d.y, d.x) / (Math.PI / 4)) * (Math.PI / 4);
      const r = new THREE.Vector2(Math.cos(v), Math.sin(v)); return ut(sist.clone().addScaledVector(r, d.dot(r)), `${Math.round((v * 180) / Math.PI + 360) % 360}°`, [{ o: sist, d: r }]);
    }
    // 1. punkter
    let best: { p: THREE.Vector2; art: string } | null = null, bd = tol;
    for (const q of c.punkter) { const d = q.p.distanceTo(P); if (d < bd) { bd = d; best = q; } }
    for (const q of this.punkter) { const d = Math.hypot(q.x - P.x, q.y - P.y); if (d < bd) { bd = d; best = { p: new THREE.Vector2(q.x, q.y), art: "Tegnet punkt" }; } }
    if (best) { this.leggSpor(best.p, z); return ut(best.p, best.art); }
    // 2. hjelpelinjer: fra sporpunkter (vannrett/loddrett), vinkler fra forrige punkt, parallell/vinkelrett med kanter
    const linjer: { o: THREE.Vector2; d: THREE.Vector2; art: string }[] = [];
    if (this.sporing) for (const s of this.spor) { const o = new THREE.Vector2(s.x, s.y); linjer.push({ o, d: new THREE.Vector2(1, 0), art: "Spor" }, { o, d: new THREE.Vector2(0, 1), art: "Spor" }); }
    if (sist) {
      const d = P.clone().sub(sist); const L = d.length();
      if (L > 1e-6) {
        const v = Math.atan2(d.y, d.x); const trinn = Math.PI / 12; const rv = Math.round(v / trinn) * trinn;
        if (Math.abs(rv - v) < (3 * Math.PI) / 180) linjer.push({ o: sist, d: new THREE.Vector2(Math.cos(rv), Math.sin(rv)), art: `${Math.round((rv * 180) / Math.PI + 360) % 360}°` });
        const dn = d.clone().normalize();
        for (const k of c.kanter) {
          const kd = k.b.clone().sub(k.a).normalize(); const cos = Math.abs(kd.dot(dn));
          if (cos > Math.cos((1.5 * Math.PI) / 180) && Math.abs(kd.x) > 1e-6 && Math.abs(kd.y) > 1e-6) linjer.push({ o: sist, d: kd, art: "Parallell" });
          else if (cos < Math.sin((1.5 * Math.PI) / 180) && Math.abs(kd.x) > 1e-6 && Math.abs(kd.y) > 1e-6) linjer.push({ o: sist, d: new THREE.Vector2(-kd.y, kd.x), art: "Vinkelrett" });
        }
        // vinkelrett fotpunkt fra forrige punkt ned på en kant
        for (const k of c.kanter) {
          const f = fotpunkt(sist, k.a, k.b); if (f && f.distanceTo(P) < tol && f.distanceTo(sist) > 1e-4) { this.leggSpor(f, z); return ut(f, "Vinkelrett", [{ o: sist, d: f.clone().sub(sist).normalize() }]); }
        }
      }
    }
    if (this.sporing) for (const s of this.spor) {
      const o = new THREE.Vector2(s.x, s.y);
      for (const k of c.kanter) if (k.a.distanceTo(o) < 1e-4 || k.b.distanceTo(o) < 1e-4) linjer.push({ o, d: k.b.clone().sub(k.a).normalize(), art: "Forlengelse" });
    }
    const naer = linjer.map((l) => ({ ...l, dist: linjeAvstand(P, l.o, l.d) })).filter((l) => l.dist < tol).sort((a, b) => a.dist - b.dist);
    for (let i = 0; i < naer.length; i++) for (let j = i + 1; j < naer.length; j++) {
      if (Math.abs(naer[i].d.x * naer[j].d.y - naer[i].d.y * naer[j].d.x) < 0.05) continue;
      const x = kryssLinje(naer[i].o, naer[i].d, naer[j].o, naer[j].d); if (x && x.distanceTo(P) < tol * 1.5) return ut(x, "Kryss av hjelpelinjer", [naer[i], naer[j]]);
    }
    // 3. på en kant
    let kb: THREE.Vector2 | null = null, kd = tol * 0.7;
    for (const k of c.kanter) { const q = narmestPaaSeg(P, k.a, k.b); const d = q.distanceTo(P); if (d < kd) { kd = d; kb = q; } }
    if (naer.length) {
      const l = naer[0]; const q = l.o.clone().addScaledVector(l.d, P.clone().sub(l.o).dot(l.d));
      if (kb) { const x = kryssLinjeSeg(l.o, l.d, P, c.kanter); if (x) return ut(x, "Kryss", [l]); }
      return ut(this.festRutenett ? rundAvLangs(q, l) : q, l.art, [l]);
    }
    if (kb) return ut(kb, "På kant");
    // 4. rutenett
    if (this.festRutenett) return ut(new THREE.Vector2(Math.round(P.x * 10) / 10, Math.round(P.y * 10) / 10), "Rutenett");
    return ut(P, "");
  }
  private leggSpor(q: THREE.Vector2, z: number) {
    if (!this.sporing) return;
    if (this.spor.some((s) => Math.hypot(s.x - q.x, s.y - q.y) < 1e-4)) return;
    this.spor.push(new THREE.Vector3(q.x, q.y, z)); if (this.spor.length > 4) this.spor.shift();
  }
  private visHjelpelinjer() {
    this.hjelp.remove(this.hjelpLinjer); this.hjelpLinjer.traverse((o) => { const g = (o as THREE.Line).geometry; if (g) g.dispose(); });
    this.hjelpLinjer = new THREE.Group();
    const z = (this.etasje?.kote ?? 0) + 0.03;
    const mat = new THREE.LineDashedMaterial({ color: 0x22d3ee, dashSize: 6 * this.meterPerPx(), gapSize: 4 * this.meterPerPx(), depthTest: false, transparent: true, opacity: 0.9 });
    for (const l of this.sisteFang.linjer) {
      const a = l.o.clone().addScaledVector(l.d, -200), b = l.o.clone().addScaledVector(l.d, 200);
      const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(a.x, a.y, z), new THREE.Vector3(b.x, b.y, z)]);
      const li = new THREE.Line(g, mat); li.computeLineDistances(); li.renderOrder = 7; this.hjelpLinjer.add(li);
    }
    // sporpunkter som små kryss
    const sm = new THREE.LineBasicMaterial({ color: 0x22d3ee, depthTest: false }); const r = 4 * this.meterPerPx();
    for (const s of this.spor) {
      const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(s.x - r, s.y, z), new THREE.Vector3(s.x + r, s.y, z), new THREE.Vector3(s.x, s.y - r, z), new THREE.Vector3(s.x, s.y + r, z)]);
      const li = new THREE.LineSegments(g, sm); li.renderOrder = 7; this.hjelpLinjer.add(li);
    }
    this.hjelpLinjer.visible = this.modus === "plan" && (this.verktoy !== "velg" || !!this.grep);
    this.hjelp.add(this.hjelpLinjer);
    // navnet på fangpunktet ved markøren
    if (!this.fangLapp) { this.fangLapp = document.createElement("div"); this.fangLapp.className = "va-fanglapp"; this.vert.appendChild(this.fangLapp); }
    const art = this.verktoy === "velg" && !this.grep ? "" : this.sisteFang.art;
    this.fangLapp.textContent = art; this.fangLapp.style.display = art ? "block" : "none";
    if (art) { const v = this.markor.clone().project(this.kamera()); this.fangLapp.style.left = ((v.x + 1) / 2) * this.vert.clientWidth + 14 + "px"; this.fangLapp.style.top = ((1 - v.y) / 2) * this.vert.clientHeight - 26 + "px"; }
  }

  private peker(e: PointerEvent) {
    this.shift = e.shiftKey; this.svev(e);
    const p0 = this.planPunkt(e); if (!p0) return;
    this.h.koordinat(p0.x, p0.y);
    if (this.verktoy === "velg" && this.grep) {
      const { p } = this.fest(p0); this.markor.copy(p);
      const z = (this.etasje?.kote ?? 0) + 0.02;
      const g = new THREE.Group();
      const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(this.grep.fast.x, this.grep.fast.y, z), new THREE.Vector3(p.x, p.y, z)]), new THREE.LineBasicMaterial({ color: 0x38bdf8, depthTest: false }));
      l.renderOrder = 9; g.add(l);
      if (this.grep.maal) {
        const a = this.annoListe.find((x) => x.id === this.grep!.id); const geo = a && maalGeo(a.punkter);
        if (a && geo) {
          g.clear(); const strek = new THREE.LineBasicMaterial({ color: 0x38bdf8, depthTest: false });
          const L2 = (u: number[], v: number[]) => { const ln = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(u[0], u[1], z), new THREE.Vector3(v[0], v[1], z)]), strek); ln.renderOrder = 9; g.add(ln); };
          let P = a.punkter.map((q) => [q[0], q[1]]); let tekst = "";
          if (this.grep.maal.art === "linje") { P[P.length - 1] = [p.x, p.y]; }
          else if (this.grep.maal.art === "punkt") { P[this.grep.maal.i] = [p.x, p.y]; }
          const ny = maalGeo(P);
          if (ny) {
            L2(ny.ved(ny.tmin), ny.ved(ny.tmax)); for (let k = 0; k < ny.pts.length; k++) L2(ny.pts[k], ny.ved(ny.ts[k]));
            if (this.grep.maal.art === "linje") tekst = `<span><i>${t("Avstand")}</i>${visLengde(Math.abs(ny.off))}<i>${enhetNavn()}</i></span>`;
            else if (this.grep.maal.art === "punkt") tekst = `<span><i>L</i>${visLengde(ny.tmax - ny.tmin)}<i>${enhetNavn()}</i></span>`;
            else { const f = (p.x - geo.a[0]) * geo.u[0] + (p.y - geo.a[1]) * geo.u[1] - (geo.tmin + geo.tmax) / 2; const tp = geo.tekst(f); const r0 = 0.12; L2([tp[0] - r0, tp[1]], [tp[0] + r0, tp[1]]); L2([tp[0], tp[1] - r0], [tp[0], tp[1] + r0]); tekst = `<span><i>${t("Tekst")}</i>${f >= 0 ? "+" : ""}${visLengde(f)}<i>${enhetNavn()}</i></span>`; }
          }
          this.settForhand(g); this.merkelapp.innerHTML = tekst; this.merkelapp.style.display = tekst ? "flex" : "none";
          this.visHjelpelinjer(); this.rendre(); return;
        }
      }
      if (this.grep.node?.forskyv) {
        const n = this.grep.node; const a = n.pts[n.i], b = n.pts[(n.i + 1) % n.pts.length];
        const dx = b[0] - a[0], dy = b[1] - a[1]; const L = Math.hypot(dx, dy) || 1; const nx = -dy / L, ny = dx / L;
        const d = (p.x - a[0]) * nx + (p.y - a[1]) * ny;
        g.clear(); const l3 = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(a[0] + nx * d, a[1] + ny * d, z), new THREE.Vector3(b[0] + nx * d, b[1] + ny * d, z)]), new THREE.LineBasicMaterial({ color: 0x38bdf8, depthTest: false }));
        l3.renderOrder = 9; g.add(l3);
        this.settForhand(g); this.merkelapp.innerHTML = `<span><i>d</i>${visLengde(Math.abs(d))}<i>${enhetNavn()}</i></span>`; this.merkelapp.style.display = "flex";
        this.visHjelpelinjer(); this.rendre(); return;
      }
      if (this.grep.node) {
        const n = this.grep.node; const q = n.midt ? n.pts[(n.i + 1) % n.pts.length] : n.pts[(n.i + 1) % n.pts.length];
        const l2 = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(p.x, p.y, z), new THREE.Vector3(q[0], q[1], z)]), new THREE.LineBasicMaterial({ color: 0x38bdf8, depthTest: false }));
        l2.renderOrder = 9; g.add(l2);
      }
      this.settForhand(g);
      const L = Math.hypot(p.x - this.grep.fast.x, p.y - this.grep.fast.y);
      this.merkelapp.innerHTML = `<span><i>L</i>${visLengde(L)}<i>${enhetNavn()}</i></span>`; this.merkelapp.style.display = "flex";
      this.visHjelpelinjer(); this.rendre(); return;
    }
    if (this.verktoy === "velg") { if (this.fangLapp) this.fangLapp.style.display = "none"; return; }
    const { p, festet } = this.fest(p0);
    this.markor.copy(p);
    this.festMerke.visible = festet && !!this.sisteFang.art && !/Spor|°|Parallell|Forlengelse/.test(this.sisteFang.art);
    if (this.festMerke.visible) { this.festMerke.position.copy(p); this.festMerke.position.z += 0.01; const s = this.meterPerPx() * 8; this.festMerke.scale.set(s / 0.1, s / 0.1, 1); }
    if (this.verktoy === "dor" || this.verktoy === "vindu" || this.verktoy === "utsparing") this.forhandAapning(p0);
    else this.forhandTegning();
    this.visHjelpelinjer();
    this.visAvstandshjelp(p);
    this.rendre();
  }

  // ---------- avstandshjelp: avstand fra markøren til nærmeste kant i x og y ----------
  avstandshjelpPaa = false;
  private avstLapper: HTMLDivElement[] = [];
  private avstGruppe: THREE.Group | null = null;
  private skjulAvstandshjelp() {
    this.avstLapper.forEach((d) => { d.style.display = "none"; });
    if (this.avstGruppe) { this.hjelp.remove(this.avstGruppe); this.avstGruppe.traverse((o) => (o as THREE.Line).geometry?.dispose()); this.avstGruppe = null; }
  }
  private visAvstandshjelp(p: THREE.Vector3) {
    this.skjulAvstandshjelp();
    if (!this.avstandshjelpPaa || this.modus !== "plan" || this.verktoy === "velg" || this.verktoy === "dor" || this.verktoy === "vindu" || this.verktoy === "utsparing") return;
    const fc = this.fangCache; if (!fc) return;
    const P = new THREE.Vector2(p.x, p.y); const maks = 15;
    const z = (this.etasje?.kote ?? 0) + 0.025;
    const g = new THREE.Group(); const mat = new THREE.LineDashedMaterial({ color: 0x22d3ee, dashSize: 0.08, gapSize: 0.06, depthTest: false });
    let i = 0;
    for (const d of [new THREE.Vector2(1, 0), new THREE.Vector2(-1, 0), new THREE.Vector2(0, 1), new THREE.Vector2(0, -1)]) {
      let best = maks;
      for (const k of fc.kanter) {
        // stråle P + t·d mot segment a–b
        const e = k.b.clone().sub(k.a); const den = d.x * e.y - d.y * e.x; if (Math.abs(den) < 1e-9) continue;
        const w = k.a.clone().sub(P); const t1 = (w.x * e.y - w.y * e.x) / den; const u = (w.x * d.y - w.y * d.x) / den;
        if (t1 > 0.005 && t1 < best && u >= -1e-6 && u <= 1 + 1e-6) best = t1;
      }
      if (best >= maks) continue;
      const Q = P.clone().addScaledVector(d, best);
      const ln = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(P.x, P.y, z), new THREE.Vector3(Q.x, Q.y, z)]), mat);
      ln.computeLineDistances(); ln.renderOrder = 9; g.add(ln);
      let lapp = this.avstLapper[i];
      if (!lapp) { lapp = document.createElement("div"); lapp.className = "va-avstand"; this.vert.appendChild(lapp); this.avstLapper[i] = lapp; }
      const m = this.tilSkjerm((P.x + Q.x) / 2, (P.y + Q.y) / 2, z); const r = this.vert.getBoundingClientRect();
      lapp.textContent = visLengde(best); lapp.style.left = `${m.x - r.left}px`; lapp.style.top = `${m.y - r.top}px`; lapp.style.display = "block";
      i++;
    }
    if (g.children.length) { this.avstGruppe = g; this.hjelp.add(g); }
  }

  /** Veggkroppen for et strekk a–b slik veggen blir med valgt tykkelse og referanselinje. */
  private veggOmriss(a: THREE.Vector3, b: THREE.Vector3) {
    const dx = b.x - a.x, dy = b.y - a.y; const L = Math.hypot(dx, dy); if (L < 1e-6) return null;
    const nx = -dy / L, ny = dx / L; const T = this.veggTykkelse;
    let y0 = this.veggRef === "ute" ? 0 : this.veggRef === "senter" ? -T / 2 : -T;
    if (this.snudd) y0 = -(y0 + T);
    return [[a.x + nx * y0, a.y + ny * y0], [b.x + nx * y0, b.y + ny * y0], [b.x + nx * (y0 + T), b.y + ny * (y0 + T)], [a.x + nx * (y0 + T), a.y + ny * (y0 + T)]];
  }

  private forhandTegning() {
    if (!this.punkter.length) { this.settForhand(null); this.merkelapp.style.display = "none"; return; }
    const z = (this.etasje?.kote ?? 0) + 0.02;
    const gruppe = new THREE.Group();
    const strek = new THREE.LineBasicMaterial({ color: 0x38bdf8, depthTest: false });
    if (this.verktoy === "maal" && this.punkter.length >= 2) {
      // målelinjen følger musen; Ctrl-klikk legger til punkter i kjeden
      const P = [...this.punkter.map((q) => [q.x, q.y]), [this.markor.x, this.markor.y]]; const g = maalGeo(P);
      if (g) {
        const L2 = (u: number[], v: number[]) => { const ln = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(u[0], u[1], z), new THREE.Vector3(v[0], v[1], z)]), strek); ln.renderOrder = 9; gruppe.add(ln); };
        L2(g.ved(g.tmin), g.ved(g.tmax)); for (let k = 0; k < g.pts.length; k++) L2(g.pts[k], g.ved(g.ts[k]));
        this.settForhand(gruppe);
        const ts = [...g.ts].sort((x, y) => x - y); const deler = ts.slice(1).map((x, i) => Math.round((x - ts[i]) * 1000));
        this.merkelapp.innerHTML = `<span><i>L</i>${deler.join(" + ")}<i>mm</i></span>`; this.merkelapp.style.display = "flex"; return;
      }
    }
    let pts: THREE.Vector3[];
    if ((this.verktoy === "vegg" && this.tegnemaate === "rektangel") || (this.verktoy === "rom" && this.romMetode === "rektangel")) {
      const a = this.punkter[0], b = this.markor;
      pts = [new THREE.Vector3(a.x, a.y, z), new THREE.Vector3(b.x, a.y, z), new THREE.Vector3(b.x, b.y, z), new THREE.Vector3(a.x, b.y, z), new THREE.Vector3(a.x, a.y, z)];
    } else if (((this.verktoy === "vegg" && this.tegnemaate === "bue") || (this.verktoy === "bjelke" && this.bjelkeBue)) && this.punkter.length === 2) {
      pts = buePunkterTre(this.punkter[0], this.punkter[1], this.markor).map((q) => new THREE.Vector3(q.x, q.y, z));
    } else {
      pts = [...this.punkter, this.markor].map((q) => new THREE.Vector3(q.x, q.y, z));
      if ((["dekke", "balkong", "sjakt", "tak", "sky", "skravur", "hull", "himling", "terreng", "terrengflate", "morph", "grense", "nabobygg"].includes(this.verktoy) || (this.verktoy === "rom" && this.romMetode === "polygon")) && this.punkter.length >= 2) pts.push(pts[0].clone());
    }
    const linje = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), strek); linje.renderOrder = 9; gruppe.add(linje);
    if (this.verktoy === "vegg" && this.tegnemaate !== "bue") {
      // hele veggtykkelsen, fylt som i planen
      const fyll = new THREE.MeshBasicMaterial({ color: 0x6366f1, transparent: true, opacity: 0.35, depthTest: false, side: THREE.DoubleSide });
      const segs: [THREE.Vector3, THREE.Vector3][] = [];
      if (this.tegnemaate === "rektangel") { const r = rektangelHjorner(this.punkter[0], this.markor); for (let i = 0; i < 4; i++) segs.push([r[i], r[(i + 1) % 4]]); }
      else segs.push([this.punkter[this.punkter.length - 1], this.markor]);
      for (const [a, b] of segs) {
        const o = this.veggOmriss(a, b); if (!o) continue;
        const s = new THREE.Shape(o.map(([x, y]) => new THREE.Vector2(x, y)));
        const m = new THREE.Mesh(new THREE.ShapeGeometry(s), fyll); m.position.z = z; m.renderOrder = 8; gruppe.add(m);
      }
    }
    if (this.verktoy === "trapp") {
      // hele trappebredden langs senterlinjen, med repos i knekkene
      const fyll = new THREE.MeshBasicMaterial({ color: 0x6366f1, transparent: true, opacity: 0.3, depthTest: false, side: THREE.DoubleSide });
      const alle = [...this.punkter, this.markor]; const h = this.trappBredde / 2;
      for (let i = 0; i + 1 < alle.length; i++) {
        const a = alle[i], b = alle[i + 1]; const L = Math.hypot(b.x - a.x, b.y - a.y); if (L < 1e-3) continue;
        const ux = (b.x - a.x) / L, uy = (b.y - a.y) / L, vx = -uy * h, vy = ux * h;
        const s2 = new THREE.Shape([new THREE.Vector2(a.x - vx, a.y - vy), new THREE.Vector2(b.x - vx, b.y - vy), new THREE.Vector2(b.x + vx, b.y + vy), new THREE.Vector2(a.x + vx, a.y + vy)]);
        const m = new THREE.Mesh(new THREE.ShapeGeometry(s2), fyll); m.position.z = z; m.renderOrder = 8; gruppe.add(m);
      }
    }
    this.settForhand(gruppe);
    const a = this.punkter[this.punkter.length - 1];
    const L = Math.hypot(this.markor.x - a.x, this.markor.y - a.y);
    const vinkel = ((Math.atan2(this.markor.y - a.y, this.markor.x - a.x) * 180) / Math.PI + 360) % 360;
    const felt = (navn: string, verdi: string, aktiv: boolean, enhet: string) => `<span class="${aktiv ? "på" : ""}"><i>${navn}</i>${verdi}<i>${enhet}</i></span>`;
    if (this.verktoy === "vegg" && this.tegnemaate === "rektangel") {
      const b = this.markor; const p0 = this.punkter[0];
      this.merkelapp.innerHTML = felt("B", visLengde(Math.abs(b.x - p0.x)), false, "") + felt("D", visLengde(Math.abs(b.y - p0.y)), false, enhetNavn());
    } else {
      this.merkelapp.innerHTML = felt("L", this.lengdeTekst || visLengde(L), this.aktivtFelt === "lengde", this.lengdeTekst && imperial ? "" : enhetNavn())
        + felt("∠", this.vinkelTekst || vinkel.toFixed(1).replace(".", ","), this.aktivtFelt === "vinkel", "°");
    }
    this.merkelapp.style.display = "flex";
  }

  private oppdaterMerkelapp() {
    if (this.merkelapp.style.display === "none") return;
    const v = this.markor.clone().project(this.kamera());
    this.merkelapp.style.left = ((v.x + 1) / 2) * this.vert.clientWidth + 14 + "px";
    this.merkelapp.style.top = ((1 - v.y) / 2) * this.vert.clientHeight + 10 + "px";
  }

  private pikselTilMeter(px: number) {
    const h = this.renderer.domElement.clientHeight || 1;
    return px * (this.orto.top - this.orto.bottom) / this.orto.zoom / h;
  }

  /** Intervallene (langs veggen) som dører, vinduer og glassfasader allerede dekker i veggen. */
  private aapningerIVegg(vegg: Element, a: number[], ux: number, uy: number, y0: number, T: number): [number, number][] {
    const ut: [number, number][] = []; const L = Math.hypot(a[2] - a[0], a[3] - a[1]);
    const boks = new THREE.Box3();
    for (const el of this.elementer.values()) {
      if (el === vegg || !/IfcDoor|IfcWindow|IfcCurtainWall/.test(el.pakke.klasse) || (this.etasje && el.pakke.etasje !== this.etasje.id)) continue;
      boks.setFromObject(el.gruppe); if (boks.isEmpty()) continue;
      let s0 = Infinity, s1 = -Infinity, n0 = Infinity, n1 = -Infinity;
      for (const x of [boks.min.x, boks.max.x]) for (const y of [boks.min.y, boks.max.y]) {
        const s = (x - a[0]) * ux + (y - a[1]) * uy, n = -(x - a[0]) * uy + (y - a[1]) * ux;
        s0 = Math.min(s0, s); s1 = Math.max(s1, s); n0 = Math.min(n0, n); n1 = Math.max(n1, n);
      }
      // må ligge i veggen (overlappe veggkroppen på tvers) og langs veggen
      if (n1 < y0 - 0.15 || n0 > y0 + T + 0.15 || s1 < 0 || s0 > L) continue;
      // boksen til skrå vegger blir for stor: bruk bare deler som er omtrent parallelle
      if (s1 - s0 > L + 0.5) continue;
      const bw = (el.pakke as any).aapningsbredde as number | null | undefined;
      if (bw && bw > 0 && bw < s1 - s0 + 0.01) { const c = (s0 + s1) / 2; s0 = c - bw / 2; s1 = c + bw / 2; }  // selve åpningen, ikke gerikten
      ut.push([s0, s1]);
    }
    return ut;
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
    const B = this.aapningBredde; let t = Math.max(B / 2, Math.min(L - B / 2, best.t));
    // Fest inntil andre dører, vinduer og glassfasader i samme vegg (kant mot kant), og hold dem fra å overlappe
    const nabo = this.aapningerIVegg(best.el, a, ux, uy, y0, T);
    const tol = Math.max(0.12, this.pikselTilMeter(14));
    let fest: string | null = null;
    for (const [e0, e1] of nabo) {
      if (Math.abs((t - B / 2) - e1) < tol) { t = e1 + B / 2; fest = "kant"; }
      else if (Math.abs((t + B / 2) - e0) < tol) { t = e0 - B / 2; fest = "kant"; }
    }
    for (const [e0, e1] of nabo) {
      if (t + B / 2 > e0 + 1e-4 && t - B / 2 < e1 - 1e-4) { t = best.t < (e0 + e1) / 2 ? e0 - B / 2 : e1 + B / 2; fest = "kant"; }
    }
    if (t < B / 2 - 1e-6 || t > L - B / 2 + 1e-6) { this.merkelapp.style.display = "none"; return; }
    const z = (this.etasje?.kote ?? 0) + 0.03;
    const s0 = t - B / 2, s1 = t + B / 2;
    const P = (s: number, n: number) => new THREE.Vector3(a[0] + ux * s - uy * n, a[1] + uy * s + ux * n, z);
    const pts = [P(s0, y0), P(s1, y0), P(s1, y0 + T), P(s0, y0 + T), P(s0, y0)];
    const linje = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0x38bdf8, depthTest: false }));
    linje.renderOrder = 9; this.settForhand(linje);
    this.aapningForslag = { vegg: best.el.pakke.id, avstand: t, speil: (best.side < 0) !== this.snudd };
    this.markor.copy(P(t, y0 + T / 2));
    this.merkelapp.textContent = `${visLengde(s0)} | ${visLengde(L - s1)} ${enhetNavn()}${fest ? " · " + inntilTekst() : ""}`;
    this.merkelapp.style.display = "block";
  }

  private async klikk(e: PointerEvent) {
    if (e.button !== 0) return;
    // et klikk i tegneflaten flytter tastaturet hit, så lengde/vinkel kan skrives rett etterpå (også rett etter at et felt ble endret)
    const akt = document.activeElement as HTMLElement | null;
    if (akt && akt !== document.body && akt.closest?.("input, textarea, select")) akt.blur();
    if (this.verktoy === "maal3d" && this.modus === "3d") {
      const p = this.treff3d(e); if (!p) return;
      if (!this.maal3dStart) this.maal3dStart = p;
      else { this.maalinger3d.push({ a: this.maal3dStart, b: p }); this.maal3dStart = null; }
      this.tegnMaal3d(); return;
    }
    if (this.verktoy === "velg") {
      if (this.grep) { await this.slippGrep(); return; }
      const g = this.grepVed(e);
      if (g) { this.visGrepPalett(g, e); this.grep = g; this.grepNed = [e.clientX, e.clientY]; this.punkter = []; this.spor = []; this.fangCache = null; this.h.hint((g.maal ? (g.maal.art === "linje" ? "maalLinje" : g.maal.art === "tekst" ? "maalTekst" : "maalPunkt") : g.node ? (g.node.bue ? "bueKant" : g.node.forskyv ? "forskyvKant" : g.node.midt ? "nyttHjorne" : "flyttHjorne") : "strekk") as Verktoy); return; }
      this.velgVed(e); return;
    }
    if (this.verktoy === "trim") {
      const id = this.annoVed(e) || this.treffId(e); const p = this.planPunkt(e);
      if (id && p) await this.h.trim?.(id, [p.x, p.y]);
      return;
    }
    // Shift-klikk med et hvilket som helst verktøy velger det som er under markøren
    if (e.shiftKey && !this.punkter.length && this.modus === "plan" && (this.annoVed(e) || this.treffId(e))) { this.velgVed(e); return; }
    await this.klikkVerktoy(e);
  }
  /** Liten meny ved markøren når et hjørne eller en kant tas tak i: velg hva dragningen skal gjøre (kan også velges med Shift/Alt). */
  private visGrepPalett(g: any, e: PointerEvent | MouseEvent) {
    const P = this.grepPalett;
    if (!g?.node || this.modus !== "plan") { P.style.display = "none"; return; }
    const r = this.vert.getBoundingClientRect();
    const knapper: [string, string, string, () => void][] = g.node.midt ? [
      ["inn", t("Sett inn punkt"), "M4 12h16 M12 8v8", () => { g.node.forskyv = false; g.node.bue = false; }],
      ["forskyv", t("Forskyv kanten (Alt)"), "M4 16h16 M4 8h16 M12 8v8", () => { g.node.forskyv = true; g.node.bue = false; }],
      ["bue", t("Bue kanten (Shift)"), "M4 16C8 6 16 6 20 16", () => { g.node.bue = true; g.node.forskyv = false; }],
    ] : [
      ["flytt", t("Flytt hjørnet"), "M12 4v16 M4 12h16", () => {}],
      ["slett", t("Slett hjørnet (Delete)"), "M6 6l12 12 M18 6L6 18", () => {
        const gg = this.grep; const nd = gg?.node; if (!gg || !nd) return; this.grep = null; this.settForhand(null); this.merkelapp.style.display = "none"; P.style.display = "none";
        void this.h.endreOmriss?.(gg.id, nd.pts.filter((_: any, i: number) => i !== nd.i)); }],
    ];
    const aktiv = g.node.midt ? (g.node.bue ? "bue" : g.node.forskyv ? "forskyv" : "inn") : "flytt";
    P.innerHTML = "";
    for (const [k, navn, d, gjor] of knapper) {
      const b = document.createElement("button"); b.title = navn; b.className = k === aktiv ? "på" : "";
      b.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="${d}"/></svg>`;
      b.addEventListener("click", (ev) => { ev.stopPropagation(); gjor(); for (const x of Array.from(P.children)) x.classList.remove("på"); if (k !== "slett") b.classList.add("på"); this.rendre(); });
      P.appendChild(b);
    }
    P.style.left = `${e.clientX - r.left + 16}px`; P.style.top = `${e.clientY - r.top + 16}px`; P.style.display = "flex";
  }
  /** Håndtaket slippes: endringen sendes til motoren. */
  private async slippGrep() {
    {
      {
        const g = this.grep; this.grep = null; this.grepNed = null; this.settForhand(null); this.merkelapp.style.display = "none"; this.grepPalett.style.display = "none";
        if (!g) return;
        if (g.maal) {
          const a = this.annoListe.find((x) => x.id === g.id); const geo = a && maalGeo(a.punkter); if (!a || !geo) return;
          const m = [this.markor.x, this.markor.y];
          if (g.maal.art === "linje") await this.h.endreMaal?.(g.id, { plass: [m[0], m[1]] });
          else if (g.maal.art === "tekst") await this.h.endreMaal?.(g.id, { tekstplass: (m[0] - geo.a[0]) * geo.u[0] + (m[1] - geo.a[1]) * geo.u[1] - (geo.tmin + geo.tmax) / 2 });
          else { const P = a.punkter.map((q) => [q[0], q[1]]); P[g.maal.i] = m; await this.h.endreMaal?.(g.id, { punkter: P }); }
          return;
        }
        if (g.node?.bue) { await this.h.bueKant?.(g.id, g.node.i, [this.markor.x, this.markor.y]); return; }
        if (g.node?.forskyv) {
          const a = g.node.pts[g.node.i], b = g.node.pts[(g.node.i + 1) % g.node.pts.length];
          const dx = b[0] - a[0], dy = b[1] - a[1]; const L = Math.hypot(dx, dy) || 1;
          let ar = 0; for (let k = 0; k < g.node.pts.length; k++) { const p1 = g.node.pts[k], p2 = g.node.pts[(k + 1) % g.node.pts.length]; ar += p1[0] * p2[1] - p2[0] * p1[1]; }
          const ut = ar > 0 ? [dy / L, -dx / L] : [-dy / L, dx / L]; // utover-normalen
          const d = (this.markor.x - a[0]) * ut[0] + (this.markor.y - a[1]) * ut[1];
          await this.h.forskyvKant?.(g.id, g.node.i, d); return;
        }
        if (g.node) {
          const pts = g.node.pts.map((q) => [q[0], q[1]]); const ny = [this.markor.x, this.markor.y];
          if (g.node.midt) pts.splice(g.node.i + 1, 0, ny); else pts[g.node.i] = ny;
          await this.h.endreOmriss?.(g.id, pts); return;
        }
        await this.h.strekk?.(g.id, g.ende, [this.markor.x, this.markor.y]);
      }
    }
  }
  private sisteKlikk: PointerEvent | null = null;
  private async klikkVerktoy(e: PointerEvent) {
    this.sisteKlikk = e;
    // flytt, kopier, roter og speil uten noe valgt: første klikk velger delen under pekeren, neste klikk starter handlingen
    if (["flytt", "kopier", "roter", "speil"].includes(this.verktoy) && !this.valgt.size) {
      const id = this.annoVed(e) || this.treffId(e); if (id) { this.settValgt([id]); this.h.hint(this.verktoy); } return;
    }
    if (this.verktoy === "sproyte") {
      const id = this.treffId(e); if (!id) return;
      await this.h.sproyte?.(id, [...this.valgt]); return;
    }
    if (this.verktoy === "del") {
      const id = this.treffId(e); const p = this.planPunkt(e);
      if (id && p && this.elementer.get(id)?.pakke.akse) await this.h.del?.(id, [p.x, p.y]);
      return;
    }
    if (this.verktoy === "pipette") { const id = this.treffId(e); if (id) this.h.pipette?.(id); return; }
    if (this.verktoy === "malflate") {
      this.ray.setFromCamera(this.ndc(e), this.kamera());
      const synlige = [...this.elementer.values()].filter((el) => el.gruppe.visible && !el.pakke.ref).map((el) => el.masker[0]);
      const t = this.ray.intersectObjects(synlige, false).find((x) => this.iSnittboks(x.point));
      if (!t || !t.face) return;
      const n = t.face.normal.clone().transformDirection(t.object.matrixWorld);
      if (n.dot(this.ray.ray.direction) > 0) n.negate();
      this.h.malFlate?.(t.object.userData.id as string, [n.x, n.y, n.z]);
      return;
    }
    if (this.verktoy === "dor" || this.verktoy === "vindu" || this.verktoy === "utsparing") {
      const f = this.aapningForslag; if (!f) return;
      await this.h.aapning(f.vegg, f.avstand, f.speil);
      return;
    }
    const p = this.planPunkt(e); if (!p) return;
    this.kjedeKlikk = e.ctrlKey || e.metaKey; this.settPunkt(this.fest(p).p); this.kjedeKlikk = false;
  }

  private kjedeKlikk = false;
  /** Hekk tegnes som en linje (to punkter); trær og busker settes med ett klikk. */
  vegetasjonLinje = false;
  skallArt: "tonne" | "kuppel" = "tonne";
  bildeAspekt = 1;
  fallDusj = true;
  linjeForm: "polylinje" | "rektangel" | "rotert" | "ellipse" = "polylinje";
  private bildeTex = new Map<string, THREE.Texture>();
  private mellomrom = false;
  private async settPunkt(p: THREE.Vector3) {
    this.lengdeTekst = ""; this.h.lengdeBuffer("");
    const v = this.verktoy;
    const xy = (q: THREE.Vector3) => [q.x, q.y] as [number, number];
    // tryllestav (mellomrom + klikk): formen hentes fra veggene rundt punktet
    if (this.mellomrom && !this.punkter.length && TRYLLESTAV.includes(v) && this.h.tryllestav) {
      const ok = await this.h.tryllestav(v, xy(p)); if (ok) { this.avsluttTegning(); return; }
    }
    if ((v === "vegg" && this.tegnemaate === "bue") || (v === "bjelke" && this.bjelkeBue)) {
      // buet vegg eller bjelke: start, slutt, og et punkt på buen
      if (this.punkter.length && Math.hypot(p.x - this.punkter[this.punkter.length - 1].x, p.y - this.punkter[this.punkter.length - 1].y) < 0.01) return;
      this.punkter.push(p);
      if (this.punkter.length === 3) { const pts = this.punkter.map(xy); this.avsluttTegning(); await this.h.ferdig((v === "bjelke" ? "buebjelke" : "buevegg") as Verktoy, pts); return; }
    } else if (v === "takvindu" || v === "takopplett") {
      this.avsluttTegning(); await this.h.ferdig(v, [xy(p)]); return;
    } else if (v === "skall") {
      // tønnetak: start og slutt på spennet, så lengden; kuppel: sentrum og kanten
      if (this.punkter.length && Math.hypot(p.x - this.punkter[this.punkter.length - 1].x, p.y - this.punkter[this.punkter.length - 1].y) < 0.05) return;
      this.punkter.push(p);
      if (this.punkter.length >= (this.skallArt === "kuppel" ? 2 : 3)) { const pts = this.punkter.map(xy); this.avsluttTegning(); await this.h.ferdig(v, pts); }
      return;
    } else if (v === "innvendig") {
      this.avsluttTegning(); await this.h.ferdig(v, [xy(p)]); return;
    } else if (v === "rampe" || v === "kjokken" || v === "garderobe" || v === "carport" || v === "terrengpunkt" || v === "maalpunkt" || v === "hjelpelinje" || v === "vegetasjon" || v === "innmaal") {
      if (v === "vegetasjon" && !this.vegetasjonLinje) { this.avsluttTegning(); await this.h.ferdig(v, [xy(p)]); return; }
      if (v === "terrengpunkt" || v === "maalpunkt") { this.avsluttTegning(); await this.h.ferdig(v, [xy(p)]); return; }
      if (!this.punkter.length) this.punkter.push(p);
      else { const a = this.punkter[0]; this.avsluttTegning(); if (Math.hypot(p.x - a.x, p.y - a.y) > 0.3) await this.h.ferdig(v, [xy(a), xy(p)]); return; }
    } else if (v === "vegg") {
      if (this.punkter.length) {
        const a = this.punkter[this.punkter.length - 1];
        if (Math.hypot(p.x - a.x, p.y - a.y) < 0.01) return;
        if (this.tegnemaate === "rektangel") {
          const r = rektangelHjorner(a, p); this.avsluttTegning();
          if (Math.abs(r[0].x - r[2].x) > 0.01 && Math.abs(r[0].y - r[2].y) > 0.01) for (let i = 0; i < 4; i++) await this.h.vegg(xy(r[i]), xy(r[(i + 1) % 4]));
          return;
        }
        await this.h.vegg(xy(a), xy(p));
        if (this.tegnemaate === "enkel") { this.avsluttTegning(); return; }
        // lukket kjede: klikk på startpunktet avslutter
        if (this.punkter.length > 1 && Math.hypot(p.x - this.punkter[0].x, p.y - this.punkter[0].y) < 1e-6) { this.avsluttTegning(); return; }
      }
      this.punkter.push(p);
    } else if (v === "forleng") {
      // 2D-linjer: klikk enden som skal forlenges, så linjen eller veggen den skal treffe
      const an = this.sisteKlikk ? this.annoVed(this.sisteKlikk) : undefined;
      if (this.forlengLinje) {
        const mal = an || this.veggVed(p); const kilde = this.forlengLinje; this.forlengLinje = null; this.settValgt([]);
        if (mal && mal !== kilde.id) await this.h.forlengLinje?.(kilde.id, kilde.punkt, mal, xy(p));
        this.h.hint(v); return;
      }
      if (an && !this.forlengVegg && (this.annoListe as any[]).find((a: any) => a.id === an && a.art === "linje")) { this.forlengLinje = { id: an, punkt: xy(p) }; this.settValgt([an]); this.h.hint(v); return; }
      const w = this.veggVed(p); if (!w) return;
      if (!this.forlengVegg) { this.forlengVegg = w; this.settValgt([w]); this.h.hint(v); return; }
      const a = this.forlengVegg; this.forlengVegg = null; this.settValgt([]); if (a !== w) await this.h.forleng(a, w); this.h.hint(v); return;
    } else if (v === "speil") {
      if (!this.valgt.size) return;
      if (!this.punkter.length) this.punkter.push(p);
      else { const a = this.punkter[0]; const ids = [...this.valgt]; this.avsluttTegning(); if (Math.hypot(p.x - a.x, p.y - a.y) > 0.01) await this.h.speil(ids, xy(a), xy(p)); return; }
    } else if (v === "fall") {
      // sluket først; med dusjsone også to hjørner av sonen
      this.punkter.push(p);
      if (this.punkter.length >= (this.fallDusj ? 3 : 1)) { const pts = this.punkter.map(xy); this.avsluttTegning(); await this.h.ferdig(v, pts); }
      return;
    } else if (v === "bilde") {
      // to klikk: nedre venstre hjørne og bredden; høyden følger bildets sideforhold
      if (!this.punkter.length) this.punkter.push(p);
      else {
        const a = this.punkter[0]; this.avsluttTegning(); const w = p.x - a.x; if (Math.abs(w) < 0.05) return;
        const h = Math.abs(w) / (this.bildeAspekt || 1) * (p.y >= a.y ? 1 : -1);
        await this.h.annotasjon("bilde", [[Math.min(a.x, a.x + w), Math.min(a.y, a.y + h)], [Math.max(a.x, a.x + w), Math.max(a.y, a.y + h)]]);
        return;
      }
    } else if (v === "nord") {
      // pek ut nord: første klikk et punkt, andre klikk et punkt rett mot nord
      if (!this.punkter.length) this.punkter.push(p);
      else { const a = this.punkter[0]; this.avsluttTegning(); if (Math.hypot(p.x - a.x, p.y - a.y) > 0.01) await this.h.ferdig(v, [xy(a), xy(p)]); return; }
    } else if (v === "glassfasade" || v === "akse" || v === "etikett" || v === "sirkel" || v === "detalj" || (v === "sone" && this.soneForm === "rektangel")) {
      if (!this.punkter.length) this.punkter.push(p);
      else {
        const a = this.punkter[0]; this.avsluttTegning(); if (Math.hypot(p.x - a.x, p.y - a.y) < 0.01) return;
        if (v === "glassfasade") await this.h.ferdig(v, [xy(a), xy(p)]); else await this.h.annotasjon(v, [xy(a), xy(p)]);
        return;
      }
    } else if (v === "vinkelmaal") {
      this.punkter.push(p);
      if (this.punkter.length === 3) { const pts = this.punkter.map(xy); this.avsluttTegning(); await this.h.annotasjon("vinkel", pts); return; }
    } else if (v === "radiusmaal") {
      this.punkter.push(p);
      if (this.punkter.length === 2) { const pts = this.punkter.map(xy); this.avsluttTegning(); await this.h.annotasjon("radius", pts); return; }
    } else if (v === "bue") {
      this.punkter.push(p);
      if (this.punkter.length === 3) { const pts = this.punkter.map(xy); this.avsluttTegning(); await this.h.annotasjon("bue", pts); return; }
    } else if (v === "kote" || v === "nordpil" || v === "sone" || v === "hotspot") {
      this.avsluttTegning(); await this.h.annotasjon(v, [xy(p)]); return;
    } else if (v === "linje" && this.linjeForm !== "polylinje") {
      // rektangel og ellipse: to klikk (motsatte hjørner); rotert rektangel: tre klikk (en kant, så bredden)
      this.punkter.push(p);
      const behov = this.linjeForm === "rotert" ? 3 : 2;
      if (this.punkter.length >= behov) {
        const [a, b, c] = this.punkter.map(xy); this.avsluttTegning();
        let pts: number[][] = [];
        if (this.linjeForm === "rektangel") pts = [a, [b[0], a[1]], b, [a[0], b[1]], a];
        else if (this.linjeForm === "ellipse") {
          const cx = (a[0] + b[0]) / 2, cy = (a[1] + b[1]) / 2, rx = Math.abs(b[0] - a[0]) / 2, ry = Math.abs(b[1] - a[1]) / 2;
          for (let i = 0; i <= 72; i++) { const v2 = (i / 72) * Math.PI * 2; pts.push([cx + rx * Math.cos(v2), cy + ry * Math.sin(v2)]); }
        } else {
          const ux = b[0] - a[0], uy = b[1] - a[1], L = Math.hypot(ux, uy) || 1; const nx = -uy / L, ny = ux / L;
          const d = (c[0] - b[0]) * nx + (c[1] - b[1]) * ny;
          pts = [a, b, [b[0] + nx * d, b[1] + ny * d], [a[0] + nx * d, a[1] + ny * d], a];
        }
        if (pts.length >= 3) await this.h.annotasjon("linje", pts as [number, number][]);
      }
      return;
    } else if (v === "linje" || v === "skravur") {
      if (this.punkter.length >= (v === "linje" ? 2 : 3) && Math.hypot(p.x - this.punkter[0].x, p.y - this.punkter[0].y) < 1e-6) { await this.lukkForm(); return; }
      this.punkter.push(p);
    } else if (v === "dekke" || v === "balkong" || v === "sjakt" || v === "tak" || v === "sky" || v === "hull" || v === "himling" || v === "terreng" || v === "terrengflate" || v === "morph" || v === "grense" || v === "nabobygg") {
      if (this.punkter.length >= 3 && Math.hypot(p.x - this.punkter[0].x, p.y - this.punkter[0].y) < 1e-6) { await this.lukkForm(); return; }
      this.punkter.push(p);
    } else if (v === "rekkverk" || v === "kabel" || v === "kanal" || v === "ror" || v === "vei" || v === "sonegrense" || v === "landskap") {
      if (this.punkter.length >= 2 && Math.hypot(p.x - this.punkter[this.punkter.length - 1].x, p.y - this.punkter[this.punkter.length - 1].y) < 1e-6) { await this.lukkForm(); return; }
      this.punkter.push(p);
    } else if (v === "maal") {
      // Ctrl/⌘ legger til flere punkter i en målekjede; vanlig klikk etter to punkter plasserer linjen
      this.punkter.push(p);
      if (this.punkter.length >= 3 && !this.kjedeKlikk) { const pts = this.punkter.map(xy); this.avsluttTegning(); await this.h.annotasjon("maal", pts); return; }
    } else if (v === "tekst") {
      this.avsluttTegning(); await this.h.annotasjon("tekst", [xy(p)]); return;
    } else if (v === "snitt" || v === "fasade") {
      if (!this.punkter.length) this.punkter.push(p);
      else { const a = this.punkter[0]; this.avsluttTegning(); await this.h.annotasjon(v, [xy(a), xy(p)]); return; }
    } else if (v === "rom" && this.romMetode === "polygon") {
      if (this.punkter.length >= 3 && Math.hypot(p.x - this.punkter[0].x, p.y - this.punkter[0].y) < 1e-6) { await this.lukkForm(); return; }
      this.punkter.push(p);
    } else if (v === "rom" && this.romMetode === "rektangel") {
      if (!this.punkter.length) { this.punkter.push(p); }
      else { const r = rektangelHjorner(this.punkter[0], p); this.avsluttTegning(); await this.h.ferdig("rom", r.map((q) => [q.x, q.y] as [number, number])); return; }
    } else if (v === "soyle" || v === "pipe" || v === "objekt" || v === "rom" || v === "elektro" || v === "ventil" || v === "aggregat" || v === "stige") {
      this.avsluttTegning(); await this.h.ferdig(v, [xy(p)]); return;
    } else if (v === "trapp") {
      if (this.punkter.length && Math.hypot(p.x - this.punkter[this.punkter.length - 1].x, p.y - this.punkter[this.punkter.length - 1].y) < 0.01) return;
      this.punkter.push(p);
      if (this.punkter.length >= this.trappPunkter) { const pts = this.punkter.map(xy); this.avsluttTegning(); await this.h.ferdig("trapp", pts); return; }
    } else if (v === "bjelke") {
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
  kjorPipette(id: string) { this.h.pipette?.(id); }
  holderHjorne() { return !!this.grep?.node; }
  klasseAv(id: string) { return this.elementer.get(id)?.pakke.klasse || ""; }
  navnAv(id: string) { const p = this.elementer.get(id)?.pakke; return p ? (p.navn || p.klasse.replace(/^Ifc/, "")) : id.slice(0, 6); }
  /** Ctrl+A: alt synlig i etasjen (plan) eller hele modellen (3D), uten referansemodeller. */
  velgAlle() { this.settValgt([...this.elementer.values()].filter((el) => el.gruppe.visible && !el.pakke.ref && el.pakke.klasse !== "IfcSpace").map((el) => el.pakke.id)); }
  private async lukkForm() {
    const v = this.verktoy;
    const min = ["rekkverk", "kabel", "kanal", "ror", "linje", "vei", "sonegrense", "spline", "landskap"].includes(v) ? 2 : 3;
    if (this.punkter.length < min) return;
    const pts = this.punkter.map((q) => [q.x, q.y] as [number, number]); this.avsluttTegning();
    if (v === "sky" || v === "linje" || v === "skravur" || v === "spline") { await this.h.annotasjon(v, pts); return; }
    await this.h.ferdig(v, pts);
  }

  /** Indre punkt i en bue (korte kanter og liten knekk): får ikke eget håndtak, så buen oppfører seg som én kant. */
  private iBue(pts: number[][], i: number) {
    const n = pts.length, a = pts[(i - 1 + n) % n], b = pts[i], c = pts[(i + 1) % n];
    const l1 = Math.hypot(b[0] - a[0], b[1] - a[1]), l2 = Math.hypot(c[0] - b[0], c[1] - b[1]);
    if (l1 > 0.2 || l2 > 0.2 || l1 < 1e-6 || l2 < 1e-6) return false;
    const k = ((b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])) / (l1 * l2);
    return k > Math.cos((8 * Math.PI) / 180);
  }
  /** Omrisset til en valgt flate pluss hullene i den – hver ring får egne hjørne- og kanthåndtak. */
  private ringer(id: string): { id: string; pts: number[][]; hull: boolean }[] {
    const p = this.elementer.get(id)?.pakke; if (!p) return [];
    const ut: { id: string; pts: number[][]; hull: boolean }[] = [];
    if (p.omriss && p.omriss.length >= 3) ut.push({ id, pts: p.omriss, hull: false });
    for (const h of p.hull || []) if (h.omriss?.length >= 3) ut.push({ id: h.id, pts: h.omriss, hull: true });
    return ut;
  }
  private hoyreNed: [number, number] | null = null;
  /** Håndtak på valgte vegger: endepunktene kan dras (klikk, flytt, klikk) med fangpunkter og sporing. */
  private grep: { id: string; ende: "start" | "slutt"; fast: THREE.Vector3; node?: { i: number; midt: boolean; pts: number[][]; forskyv?: boolean; bue?: boolean }; maal?: { art: "linje" | "tekst" | "punkt"; i: number } } | null = null;
  /** Skjermpunktet der et håndtak ble grepet – slippes musen et stykke unna, er det et drag (ellers klikk–flytt–klikk). */
  private grepNed: [number, number] | null = null;
  /** Håndtakene på et valgt mål: linjen (dra ut/inn), teksten (flytt langs linjen) og hvert målepunkt. */
  private maalGrep(id: string) {
    const a = this.annoListe.find((x) => x.id === id); if (!a || a.art !== "maal") return null;
    const g = maalGeo(a.punkter); if (!g) return null;
    const ut: { art: "linje" | "tekst" | "punkt"; i: number; p: number[] }[] = [];
    const tm = (g.tmin + g.tmax) / 2;
    ut.push({ art: "linje", i: -1, p: g.ved(g.pts.length === 2 ? tm + (g.tmax - g.tmin) * 0.3 : tm) });
    if (g.pts.length === 2) ut.push({ art: "tekst", i: -1, p: g.tekst(a.tekstplass || 0) });
    g.pts.forEach((q, i) => ut.push({ art: "punkt", i, p: q }));
    return ut;
  }
  private grepVed(e: PointerEvent) {
    if (this.modus !== "plan") return null;
    const r = this.vert.getBoundingClientRect();
    const z0 = this.etasje?.kote ?? 0;
    const skjerm = (x: number, y: number) => { const v = new THREE.Vector3(x, y, z0).project(this.orto); return [((v.x + 1) / 2) * this.vert.clientWidth + r.left, ((1 - v.y) / 2) * this.vert.clientHeight + r.top]; };
    if (this.valgt.size === 1) for (const vid of this.valgt) {
      const m = this.maalGrep(vid); if (!m) continue;
      for (const g of m) {
        const [sx, sy] = skjerm(g.p[0], g.p[1]);
        if (Math.hypot(sx - e.clientX, sy - e.clientY) < 9) return { id: vid, ende: "start" as const, fast: new THREE.Vector3(g.p[0], g.p[1], z0), maal: { art: g.art, i: g.i } };
      }
    }
    if (this.valgt.size === 1) for (const vid of this.valgt) for (const ring of this.ringer(vid)) {
      const om = ring.pts, id = ring.id; if (om.length < 3) continue;
      for (let i = 0; i < om.length; i++) {
        if (this.iBue(om, i)) continue;
        const [sx, sy] = skjerm(om[i][0], om[i][1]);
        if (Math.hypot(sx - e.clientX, sy - e.clientY) < 9) return { id, ende: "start" as const, fast: new THREE.Vector3(om[(i - 1 + om.length) % om.length][0], om[(i - 1 + om.length) % om.length][1], z0), node: { i, midt: false, pts: om } };
      }
      for (let i = 0; i < om.length; i++) {
        if (this.iBue(om, i) || this.iBue(om, (i + 1) % om.length)) continue;
        const q = om[(i + 1) % om.length]; const [sx, sy] = skjerm((om[i][0] + q[0]) / 2, (om[i][1] + q[1]) / 2);
        if (Math.hypot(sx - e.clientX, sy - e.clientY) < 8) return { id, ende: "start" as const, fast: new THREE.Vector3(om[i][0], om[i][1], z0), node: { i, midt: true, pts: om, forskyv: e.altKey || e.ctrlKey, bue: e.shiftKey && !e.altKey && !e.ctrlKey } };
      }
    }
    for (const id of this.valgt) {
      const a = this.elementer.get(id)?.pakke.akse; if (!a) continue;
      const z = this.etasje?.kote ?? 0;
      for (const [ende, x, y] of [["start", a[0], a[1]], ["slutt", a[2], a[3]]] as ["start" | "slutt", number, number][]) {
        const v = new THREE.Vector3(x, y, z).project(this.orto);
        const sx = ((v.x + 1) / 2) * this.vert.clientWidth + r.left, sy = ((1 - v.y) / 2) * this.vert.clientHeight + r.top;
        if (Math.hypot(sx - e.clientX, sy - e.clientY) < 9) {
          const annen = ende === "start" ? new THREE.Vector3(a[2], a[3], z) : new THREE.Vector3(a[0], a[1], z);
          return { id, ende, fast: annen };
        }
      }
    }
    return null;
  }
  private ramme!: HTMLDivElement;
  private rammeStart: { x: number; y: number; shift: boolean } | null = null;
  private rammeFlytt(e: PointerEvent) {
    if (!this.rammeStart) return;
    const r = this.vert.getBoundingClientRect();
    const x0 = this.rammeStart.x, y0 = this.rammeStart.y, x1 = e.clientX, y1 = e.clientY;
    if (Math.hypot(x1 - x0, y1 - y0) < 4) { this.ramme.style.display = "none"; return; }
    Object.assign(this.ramme.style, { display: "block", left: `${Math.min(x0, x1) - r.left}px`, top: `${Math.min(y0, y1) - r.top}px`, width: `${Math.abs(x1 - x0)}px`, height: `${Math.abs(y1 - y0)}px` });
    this.ramme.classList.toggle("kryss", x1 < x0);
  }
  private rammeSlutt(e: PointerEvent) {
    const st = this.rammeStart; if (!st) return; this.rammeStart = null; this.ramme.style.display = "none";
    if (Math.hypot(e.clientX - st.x, e.clientY - st.y) < 4) { if (!st.shift) this.settValgt([]); return; }
    const r = this.vert.getBoundingClientRect();
    const ax = Math.min(st.x, e.clientX) - r.left, bx = Math.max(st.x, e.clientX) - r.left, ay = Math.min(st.y, e.clientY) - r.top, by = Math.max(st.y, e.clientY) - r.top;
    const kryss = e.clientX < st.x;
    const kam = this.kamera(); const W = this.vert.clientWidth, H = this.vert.clientHeight;
    const ut: string[] = [];
    const kutt = this.modus === "plan" && this.etasje ? this.etasje.kote + this.kuttHoyde : Infinity;
    for (const el of this.elementer.values()) {
      if (!el.gruppe.visible || el.pakke.ref || (el.pakke.ifcLag && this.lasteLag.has(el.pakke.ifcLag))) continue;
      const bb = new THREE.Box3();
      for (const m of el.masker) { m.geometry.computeBoundingBox(); if (m.geometry.boundingBox) bb.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld)); }
      if (bb.isEmpty() || bb.min.z > kutt) continue;
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const cx of [bb.min.x, bb.max.x]) for (const cy of [bb.min.y, bb.max.y]) for (const cz of [bb.min.z, Math.min(bb.max.z, kutt)]) {
        const v = new THREE.Vector3(cx, cy, cz).project(kam); const sx = ((v.x + 1) / 2) * W, sy = ((1 - v.y) / 2) * H;
        x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy);
      }
      const inne = x0 >= ax && x1 <= bx && y0 >= ay && y1 <= by;
      const berort = !(x1 < ax || x0 > bx || y1 < ay || y0 > by);
      if (kryss ? berort : inne) ut.push(el.pakke.id);
    }
    if (this.modus === "plan") {
      const z = this.etasje ? this.etasje.kote : 0;
      for (const a of this.annoListe) {
        if (!a.id || a.art === "akse" || !a.punkter.length) continue;
        const sp = a.punkter.map((q) => { const v = new THREE.Vector3(q[0], q[1], z).project(kam); return [((v.x + 1) / 2) * W, ((1 - v.y) / 2) * H]; });
        const alleInne = sp.every(([sx, sy]) => sx >= ax && sx <= bx && sy >= ay && sy <= by);
        const noen = sp.some(([sx, sy]) => sx >= ax && sx <= bx && sy >= ay && sy <= by);
        if (kryss ? noen : alleInne) ut.push(a.id);
      }
    }
    this.settValgt(st.shift ? [...new Set([...this.valgt, ...ut])] : ut);
  }

  // ---------- origo ----------
  private origo = new THREE.Group();
  private lagOrigo() {
    const akse = (x: number, y: number, z: number, farge: number) => {
      const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, 0), new THREE.Vector3(x, y, z)]),
        new THREE.LineBasicMaterial({ color: farge, depthTest: false, transparent: true, opacity: 0.95 }));
      l.renderOrder = 15; return l;
    };
    this.origo.add(akse(1, 0, 0, 0xef4444), akse(0, 1, 0, 0x22c55e), akse(0, 0, 1, 0x3b82f6));
    // ring og kryss: synlig i planen også når aksene ligger flatt
    const ring = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(Array.from({ length: 33 }, (_, i) => new THREE.Vector3(Math.cos((i / 32) * Math.PI * 2) * 0.25, Math.sin((i / 32) * Math.PI * 2) * 0.25, 0))),
      new THREE.LineBasicMaterial({ color: 0xe5e7eb, depthTest: false, transparent: true, opacity: 0.8 }));
    ring.renderOrder = 15; this.origo.add(ring);
    this.origo.userData.origo = true;
    this.hjelp.add(this.origo);
  }

  // ---------- måling i 3D ----------
  private maal3dStart: THREE.Vector3 | null = null;
  private maalinger3d: { a: THREE.Vector3; b: THREE.Vector3 }[] = [];
  private maal3dGruppe = new THREE.Group();
  /** Punktet på modellen under markøren; fester seg til nærmeste hjørne i trekanten når det er innen 10 piksler. */
  private treff3d(e: PointerEvent): THREE.Vector3 | null {
    this.ray.setFromCamera(this.ndc(e), this.kamera());
    const synlige = [...this.elementer.values()].filter((el) => el.gruppe.visible && !el.pakke.ref).map((el) => el.masker[0]);
    const t = this.ray.intersectObjects(synlige, false).find((x) => this.iSnittboks(x.point));
    if (!t) return null;
    let p = t.point.clone();
    if (t.face) {
      const pos = (t.object as THREE.Mesh).geometry.getAttribute("position");
      const r = this.renderer.domElement.getBoundingClientRect();
      let best = 10;
      for (const i of [t.face.a, t.face.b, t.face.c]) {
        const q = new THREE.Vector3().fromBufferAttribute(pos, i).applyMatrix4(t.object.matrixWorld);
        const s_ = q.clone().project(this.kamera());
        const d = Math.hypot(((s_.x + 1) / 2) * r.width + r.left - e.clientX, ((1 - s_.y) / 2) * r.height + r.top - e.clientY);
        if (d < best) { best = d; p = q; }
      }
    }
    return p;
  }
  private tegnMaal3d() {
    this.maal3dGruppe.clear();
    const mat = new THREE.LineBasicMaterial({ color: 0xf59e0b, depthTest: false });
    const prikk = new THREE.MeshBasicMaterial({ color: 0xf59e0b, depthTest: false });
    for (const m of this.maalinger3d) {
      const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints([m.a, m.b]), mat); l.renderOrder = 20; this.maal3dGruppe.add(l);
      for (const q of [m.a, m.b]) { const k = new THREE.Mesh(new THREE.SphereGeometry(0.025, 10, 8), prikk); k.position.copy(q); k.renderOrder = 20; this.maal3dGruppe.add(k); }
    }
    if (this.maal3dStart) { const k = new THREE.Mesh(new THREE.SphereGeometry(0.03, 10, 8), prikk); k.position.copy(this.maal3dStart); k.renderOrder = 20; this.maal3dGruppe.add(k); }
    if (!this.maal3dGruppe.parent) this.hjelp.add(this.maal3dGruppe);
    this.rendre();
  }
  /** Fjerner målene i 3D (Esc). */
  nullstillMaal3d() { this.maalinger3d = []; this.maal3dStart = null; this.tegnMaal3d(); }

  private treffId(e: PointerEvent): string | undefined {
    this.ray.setFromCamera(this.ndc(e), this.kamera());
    const synlige = [...this.elementer.values()].filter((el) => el.gruppe.visible && !el.pakke.ref && !(el.pakke.ifcLag && this.lasteLag.has(el.pakke.ifcLag))).flatMap((el) => el.masker);
    let treff = this.ray.intersectObjects(synlige, false);
    if (this.modus === "plan" && this.etasje) { const kutt = this.etasje.kote + this.kuttHoyde + 1e-4; treff = treff.filter((t) => t.point.z <= kutt); }
    if (this.modus === "3d") treff = treff.filter((t) => this.iSnittboks(t.point));
    // terreng og tomt velges bare når ingenting annet ligger under markøren (ellers tar terrenget klikket fra veggene)
    const erTerreng = (t: THREE.Intersection) => /IfcGeographic|IfcSite/.test(this.elementer.get(t.object.userData.id as string)?.pakke.klasse || "");
    if (treff.some((t) => !erTerreng(t))) treff = treff.filter((t) => !erTerreng(t));
    // Like nære treff: vegger, dører og vinduer foran dekker (de møtes ofte i samme høyde)
    const prio = (id: string) => (/Slab|Covering|Roof/.test(this.elementer.get(id)?.pakke.klasse || "") ? 1 : 0);
    let id: string | undefined;
    if (treff.length) {
      const d0 = treff[0].distance;
      id = treff.filter((t) => t.distance - d0 < 0.005).map((t) => t.object.userData.id as string).sort((a, b) => prio(a) - prio(b))[0];
    }
    return id;
  }

  private velgVed(e: PointerEvent) {
    const id = this.annoVed(e) || this.treffId(e);
    if (!id) {
      if (this.modus === "plan") this.rammeStart = { x: e.clientX, y: e.clientY, shift: e.shiftKey };
      else if (!e.shiftKey) this.settValgt([]);
      return;
    }
    if (e.shiftKey) { const s = new Set(this.valgt); s.has(id) ? s.delete(id) : s.add(id); this.settValgt([...s]); }
    else this.settValgt([id]);
  }

  private tast = (e: KeyboardEvent) => {
    if ((e.target as HTMLElement)?.closest?.("input, textarea, select")) return;
    this.shift = e.shiftKey;
    if (e.key === " " && TRYLLESTAV.includes(this.verktoy) && !(imperial && this.lengdeTekst)) { e.preventDefault(); if (!this.mellomrom) { this.mellomrom = true; this.vert.classList.add("va-tryllestav"); } return; }
    if ((e.key === "Delete" || e.key === "Backspace") && this.grep?.node && !this.grep.node.midt) {
      e.preventDefault(); e.stopImmediatePropagation();
      const g = this.grep; this.grep = null; this.settForhand(null); this.merkelapp.style.display = "none"; this.grepPalett.style.display = "none";
      const pts = g.node!.pts.filter((_, i) => i !== g.node!.i);
      void this.h.endreOmriss?.(g.id, pts); return;
    }
    if (e.key === "Escape" && this.verktoy === "maal3d") { this.nullstillMaal3d(); this.oppdaterEtiketter(); return; }
    if (e.key === "Escape") { if (this.grep) { this.grepPalett.style.display = "none"; this.grep = null; this.grepNed = null; this.settForhand(null); this.merkelapp.style.display = "none"; this.rendre(); return; } if (this.punkter.length) this.avsluttTegning(); else if (this.verktoy !== "velg") this.h.tilVelg?.(); else this.settValgt([]); return; }
    if ((e.key === "f" || e.key === "F") && !e.ctrlKey && !e.metaKey && !e.altKey && this.verktoy === "velg" && this.valgt.size && !this.punkter.length) {
      e.preventDefault(); e.stopImmediatePropagation(); void this.h.snuValgte?.([...this.valgt].filter((i) => !i.startsWith("ref:")), e.shiftKey); return;
    }
    if ((e.key === "f" || e.key === "F") && !e.ctrlKey && !e.metaKey && !e.altKey && ["vegg", "buevegg", "dor", "vindu"].includes(this.verktoy)) {
      e.preventDefault(); e.stopImmediatePropagation();
      if (e.shiftKey && (this.verktoy === "dor" || this.verktoy === "vindu")) this.h.snuUnderTegning?.("side");
      else { this.snudd = !this.snudd; this.h.snuUnderTegning?.(this.snudd ? "snudd" : "normal"); }
      this.forhandTegning(); this.rendre(); return;
    }
    if (!this.punkter.length || this.verktoy === "velg") return;
    if (e.key === "Tab") { e.preventDefault(); this.aktivtFelt = this.aktivtFelt === "lengde" ? "vinkel" : "lengde"; this.forhandTegning(); this.rendre(); return; }
    const felt = this.aktivtFelt === "lengde" ? "lengdeTekst" : "vinkelTekst";
    const imperialTegn = imperial && felt === "lengdeTekst" && (e.key === "'" || e.key === '"' || e.key === "/" || (e.key === " " && !!this[felt]) || (e.key === "-" && /'$/.test(this[felt])));
    if (/^[0-9]$/.test(e.key) || imperialTegn || ((e.key === "," || e.key === ".") && !this[felt].includes(",")) || (e.key === "-" && felt === "vinkelTekst" && !this[felt])) {
      this[felt] += e.key === "." && !imperial ? "," : e.key; if (felt === "lengdeTekst") this.h.lengdeBuffer(this.lengdeTekst); this.forhandTegning(); this.rendre(); e.preventDefault(); return;
    }
    if (e.key === "Backspace" && this[felt]) { this[felt] = this[felt].slice(0, -1); this.h.lengdeBuffer(this.lengdeTekst); this.forhandTegning(); this.rendre(); e.preventDefault(); return; }
    if (e.key === "Enter") {
      e.preventDefault();
      if (this.lengdeTekst || this.vinkelTekst) {
        const a = this.punkter[this.punkter.length - 1];
        let dx = this.markor.x - a.x, dy = this.markor.y - a.y; if (Math.hypot(dx, dy) < 1e-6) { dx = 1; dy = 0; }
        const Lt = this.lengdeTekst ? tolkLengde(this.lengdeTekst) : NaN;
        const L = this.lengdeTekst && Number.isFinite(Lt) ? Lt : Math.hypot(dx, dy);
        const v = this.vinkelTekst ? (parseFloat(this.vinkelTekst.replace(",", ".")) * Math.PI) / 180 : Math.atan2(dy, dx);
        this.vinkelTekst = ""; this.aktivtFelt = "lengde";
        this.settPunkt(new THREE.Vector3(a.x + Math.cos(v) * L, a.y + Math.sin(v) * L, a.z));
      } else if (["dekke", "tak", "rekkverk", "landskap", "kabel", "kanal", "ror", "sky", "linje", "skravur", "terrengflate", "terreng", "morph"].includes(this.verktoy)) this.lukkForm();
      else this.avsluttTegning();
    }
  };
  private tastOpp = (e: KeyboardEvent) => { this.shift = e.shiftKey; if (e.key === " ") { this.mellomrom = false; this.vert.classList.remove("va-tryllestav"); } };
}

// ---------- geometri for tegnehjelpen ----------
function linjeAvstand(p: THREE.Vector2, o: THREE.Vector2, d: THREE.Vector2) { const v = p.clone().sub(o); return Math.abs(v.x * d.y - v.y * d.x); }
function kryssLinje(o1: THREE.Vector2, d1: THREE.Vector2, o2: THREE.Vector2, d2: THREE.Vector2) {
  const n = d1.x * d2.y - d1.y * d2.x; if (Math.abs(n) < 1e-9) return null;
  const t = ((o2.x - o1.x) * d2.y - (o2.y - o1.y) * d2.x) / n; return o1.clone().addScaledVector(d1, t);
}
function kryssSeg(a: THREE.Vector2, b: THREE.Vector2, c: THREE.Vector2, d: THREE.Vector2) {
  const r = b.clone().sub(a), s = d.clone().sub(c); const n = r.x * s.y - r.y * s.x; if (Math.abs(n) < 1e-9) return null;
  const t = ((c.x - a.x) * s.y - (c.y - a.y) * s.x) / n, u = ((c.x - a.x) * r.y - (c.y - a.y) * r.x) / n;
  return t > 1e-6 && t < 1 - 1e-6 && u > 1e-6 && u < 1 - 1e-6 ? a.clone().addScaledVector(r, t) : null;
}
function narmestPaaSeg(p: THREE.Vector2, a: THREE.Vector2, b: THREE.Vector2) {
  const ab = b.clone().sub(a); const L2 = ab.lengthSq(); if (L2 < 1e-12) return a.clone();
  const t = Math.max(0, Math.min(1, p.clone().sub(a).dot(ab) / L2)); return a.clone().addScaledVector(ab, t);
}
function fotpunkt(p: THREE.Vector2, a: THREE.Vector2, b: THREE.Vector2) {
  const ab = b.clone().sub(a); const L2 = ab.lengthSq(); if (L2 < 1e-12) return null;
  const t = p.clone().sub(a).dot(ab) / L2; return t > 1e-4 && t < 1 - 1e-4 ? a.clone().addScaledVector(ab, t) : null;
}
function kryssLinjeSeg(o: THREE.Vector2, d: THREE.Vector2, p: THREE.Vector2, kanter: { a: THREE.Vector2; b: THREE.Vector2 }[]) {
  let best: THREE.Vector2 | null = null, bd = Infinity;
  for (const k of kanter) {
    const x = kryssLinje(o, d, k.a, k.b.clone().sub(k.a).normalize()); if (!x) continue;
    const q = narmestPaaSeg(x, k.a, k.b); if (q.distanceTo(x) > 1e-6) continue;
    const dd = x.distanceTo(p); if (dd < bd) { bd = dd; best = x; }
  }
  return best && bd < 0.3 ? best : null;
}
function rundAvLangs(q: THREE.Vector2, l: { o: THREE.Vector2; d: THREE.Vector2 }) { const t = Math.round(q.clone().sub(l.o).dot(l.d) * 10) / 10; return l.o.clone().addScaledVector(l.d, t); }
/** Hjørnene i et rektangel mot klokka, så ytterkanten havner ute med referanselinje «ute». */
function rektangelHjorner(a: THREE.Vector3, b: THREE.Vector3) {
  const x0 = Math.min(a.x, b.x), x1 = Math.max(a.x, b.x), y0 = Math.min(a.y, b.y), y1 = Math.max(a.y, b.y), z = a.z;
  return [new THREE.Vector3(x0, y0, z), new THREE.Vector3(x1, y0, z), new THREE.Vector3(x1, y1, z), new THREE.Vector3(x0, y1, z)];
}

function buePunkter(a: number[], b: number[], c: number[], n = 32): number[][] {
  const d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1])); if (Math.abs(d) < 1e-12) return [a, c];
  const ux = ((a[0] ** 2 + a[1] ** 2) * (b[1] - c[1]) + (b[0] ** 2 + b[1] ** 2) * (c[1] - a[1]) + (c[0] ** 2 + c[1] ** 2) * (a[1] - b[1])) / d;
  const uy = ((a[0] ** 2 + a[1] ** 2) * (c[0] - b[0]) + (b[0] ** 2 + b[1] ** 2) * (a[0] - c[0]) + (c[0] ** 2 + c[1] ** 2) * (b[0] - a[0])) / d;
  const r = Math.hypot(a[0] - ux, a[1] - uy); const T = 2 * Math.PI; const va = Math.atan2(a[1] - uy, a[0] - ux), vb = Math.atan2(b[1] - uy, b[0] - ux), vc = Math.atan2(c[1] - uy, c[0] - ux);
  const mod = (x: number) => ((x % T) + T) % T; const span = mod(vb - va) <= mod(vc - va) ? mod(vc - va) : -mod(va - vc);
  return Array.from({ length: n + 1 }, (_, i) => [ux + r * Math.cos(va + (span * i) / n), uy + r * Math.sin(va + (span * i) / n)]);
}

/** Bue fra a til b gjennom c, som punkter (forhåndsvisning av buet vegg). */
function buePunkterTre(a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3): THREE.Vector2[] {
  const d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y));
  if (Math.abs(d) < 1e-9) return [new THREE.Vector2(a.x, a.y), new THREE.Vector2(b.x, b.y)];
  const ux = ((a.x * a.x + a.y * a.y) * (b.y - c.y) + (b.x * b.x + b.y * b.y) * (c.y - a.y) + (c.x * c.x + c.y * c.y) * (a.y - b.y)) / d;
  const uy = ((a.x * a.x + a.y * a.y) * (c.x - b.x) + (b.x * b.x + b.y * b.y) * (a.x - c.x) + (c.x * c.x + c.y * c.y) * (b.x - a.x)) / d;
  const r = Math.hypot(a.x - ux, a.y - uy);
  const a1 = Math.atan2(a.y - uy, a.x - ux), a2 = Math.atan2(b.y - uy, b.x - ux), a3 = Math.atan2(c.y - uy, c.x - ux);
  const tau = Math.PI * 2; let dv = ((a2 - a1) % tau + tau) % tau; const d3 = ((a3 - a1) % tau + tau) % tau;
  if (d3 > dv) dv -= tau;
  const ut: THREE.Vector2[] = [];
  for (let i = 0; i <= 48; i++) { const v = a1 + (dv * i) / 48; ut.push(new THREE.Vector2(ux + r * Math.cos(v), uy + r * Math.sin(v))); }
  return ut;
}

/** Glatt kurve gjennom punktene (Catmull-Rom, sentripetal) – samme som motoren tegner på arket. */
export function splinePunkter(pts: number[][], steg = 12): number[][] {
  if (pts.length < 3) return pts.map((p) => [p[0], p[1]]);
  const P = [[2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1]], ...pts, [2 * pts[pts.length - 1][0] - pts[pts.length - 2][0], 2 * pts[pts.length - 1][1] - pts[pts.length - 2][1]]];
  const L = (a: number[], b: number[]) => Math.max(Math.hypot(b[0] - a[0], b[1] - a[1]), 1e-9) ** 0.5;
  const mix = (a: number[], b: number[], ta: number, tb: number, t: number) => [((tb - t) / (tb - ta)) * a[0] + ((t - ta) / (tb - ta)) * b[0], ((tb - t) / (tb - ta)) * a[1] + ((t - ta) / (tb - ta)) * b[1]];
  const ut: number[][] = [];
  for (let i = 1; i < P.length - 2; i++) {
    const p0 = P[i - 1], p1 = P[i], p2 = P[i + 1], p3 = P[i + 2];
    const t0 = 0, t1 = t0 + L(p0, p1), t2 = t1 + L(p1, p2), t3 = t2 + L(p2, p3);
    const n = steg + (i === P.length - 3 ? 1 : 0);
    for (let k = 0; k < n; k++) {
      const t = t1 + ((t2 - t1) * k) / steg;
      const A1 = mix(p0, p1, t0, t1, t), A2 = mix(p1, p2, t1, t2, t), A3 = mix(p2, p3, t2, t3, t);
      const B1 = mix(A1, A2, t0, t2, t), B2 = mix(A2, A3, t1, t3, t);
      ut.push(mix(B1, B2, t1, t2, t));
    }
  }
  return ut;
}

const TRYLLESTAV: string[] = ["dekke", "balkong", "sjakt", "tak", "morph", "terrengflate", "himling", "hull"];
/** Kobler snittlinjer (x1, y1, x2, y2) sammen til lukkede løkker. */
function snittLokker(seg: number[][]): [number, number][][] {
  const k = (x: number, y: number) => `${Math.round(x * 2000)},${Math.round(y * 2000)}`;
  const naboer = new Map<string, { p: [number, number]; s: number }[]>();
  seg.forEach((g, i) => {
    for (const [x, y] of [[g[0], g[1]], [g[2], g[3]]]) { const kk = k(x, y); if (!naboer.has(kk)) naboer.set(kk, []); naboer.get(kk)!.push({ p: [x, y], s: i }); }
  });
  const brukt = new Uint8Array(seg.length); const ut: [number, number][][] = [];
  for (let i = 0; i < seg.length; i++) {
    if (brukt[i]) continue; brukt[i] = 1;
    // følg kjeden begge veier: delte sjikt mangler flaten mellom seg, så kjeden kan være åpen – den lukkes med en rett linje
    const folg = (start: [number, number]) => {
      const del: [number, number][] = []; let cur = start;
      for (let n = 0; n < seg.length; n++) {
        const kand = (naboer.get(k(cur[0], cur[1])) || []).find((x) => !brukt[x.s]); if (!kand) break;
        brukt[kand.s] = 1; const g = seg[kand.s];
        const lik = Math.abs(g[0] - cur[0]) < 1e-3 && Math.abs(g[1] - cur[1]) < 1e-3;
        cur = lik ? [g[2], g[3]] : [g[0], g[1]]; del.push(cur);
      }
      return del;
    };
    const a: [number, number] = [seg[i][0], seg[i][1]], b: [number, number] = [seg[i][2], seg[i][3]];
    const frem = folg(b), bak = folg(a);
    const loop: [number, number][] = [...bak.reverse(), a, b, ...frem];
    if (loop.length >= 3) ut.push(loop);
  }
  return ut;
}
/** Trekanter for løkkene: de største er yttergrenser, løkker inni dem er hull (f.eks. hulprofiler). */
function lokkTrekanter(loops: [number, number][][]): [number, number][] {
  const areal = (l: [number, number][]) => { let a = 0; for (let i = 0; i < l.length; i++) { const p = l[i], q = l[(i + 1) % l.length]; a += p[0] * q[1] - q[0] * p[1]; } return a / 2; };
  const inni = (pt: [number, number], l: [number, number][]) => { let c = false; for (let i = 0, j = l.length - 1; i < l.length; j = i++) { const a = l[i], b = l[j]; if ((a[1] > pt[1]) !== (b[1] > pt[1]) && pt[0] < ((b[0] - a[0]) * (pt[1] - a[1])) / (b[1] - a[1]) + a[0]) c = !c; } return c; };
  const sortert = loops.filter((l) => Math.abs(areal(l)) > 1e-7).sort((a, b) => Math.abs(areal(b)) - Math.abs(areal(a)));
  const ytre: { l: [number, number][]; hull: [number, number][][] }[] = [];
  for (const l of sortert) {
    const eier = ytre.filter((y) => inni(l[0], y.l));
    if (eier.length % 2 === 1) eier[eier.length - 1].hull.push(l); else ytre.push({ l, hull: [] });
  }
  const ut: [number, number][] = [];
  for (const y of ytre) {
    const kontur = y.l.map(([a, b]) => new THREE.Vector2(a, b)); if (THREE.ShapeUtils.isClockWise(kontur)) kontur.reverse();
    const hull = y.hull.map((h) => { const v = h.map(([a, b]) => new THREE.Vector2(a, b)); if (!THREE.ShapeUtils.isClockWise(v)) v.reverse(); return v; });
    const alle = [...kontur, ...hull.flat()];
    for (const f of THREE.ShapeUtils.triangulateShape(kontur, hull)) for (const i of f) ut.push([alle[i].x, alle[i].y]);
  }
  return ut;
}
