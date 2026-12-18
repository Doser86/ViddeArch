// ViddeArch – fotorealistisk render med stisporing (three-gpu-pathtracer, MIT) på skjermkortet.
// For interiørarkitekter: materialer med teksturer (parkett, fliser, tekstil, betong …), lamper fra modellen,
// kameraer i øyehøyde per rom, to-punkts perspektiv, stiler (foto, hvit modell) og bilder i høy oppløsning.
// Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import { feilTekst } from "./feil";
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { kelvinTilRgb, lysStyrke, type Lys } from "./lysfarge";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { WebGLPathTracer, GradientEquirectTexture } from "three-gpu-pathtracer";
import { t } from "./i18n";
import type { Tegneflate } from "./viewport";

type Mat = { farge: number[]; gjennomsiktig: number; navn: string };
type Art = "parkett" | "fliser" | "betong" | "puss" | "tekstil" | "tre" | "tegl" | "stein" | "metall" | "glass" | "keramikk" | "plast" | "maling";

// ---------- prosedyrale teksturer (lages i nettleseren, ingen filer å laste ned) ----------
const teksturCache = new Map<string, THREE.CanvasTexture>();
function lerret(n = 512) { const c = document.createElement("canvas"); c.width = c.height = n; return [c, c.getContext("2d")!] as const; }
function stoy(g: CanvasRenderingContext2D, n: number, styrke: number, korn = 1) {
  const d = g.getImageData(0, 0, n, n); let s = 12345;
  for (let i = 0; i < d.data.length; i += 4) { s = (s * 16807) % 2147483647; const v = ((s / 2147483647) - 0.5) * styrke * korn; d.data[i] += v; d.data[i + 1] += v; d.data[i + 2] += v; }
  g.putImageData(d, 0, 0);
}
function tekstur(art: Art, farge: THREE.Color): THREE.CanvasTexture | null {
  const key = art + farge.getHexString(); const c0 = teksturCache.get(key); if (c0) return c0;
  const n = 512; const [c, g] = lerret(n);
  const hex = (f: THREE.Color, k = 1) => `#${f.clone().multiplyScalar(k).getHexString()}`;
  g.fillStyle = hex(farge); g.fillRect(0, 0, n, n);
  if (art === "parkett") {
    // bord 140 mm brede, forskjøvet, med årer
    const rader = 8, h = n / rader;
    for (let r = 0; r < rader; r++) {
      let x = -((r * 173) % n);
      while (x < n) {
        const L = 220 + ((r * 97 + x) % 160);
        const k = 0.86 + (((r * 31 + x * 7) % 23) / 23) * 0.28;
        g.fillStyle = hex(farge, k); g.fillRect(x, r * h, L, h - 1.5);
        g.strokeStyle = hex(farge, k * 0.82); g.lineWidth = 1;
        for (let a = 0; a < 6; a++) { g.beginPath(); const y = r * h + 4 + a * (h / 6); g.moveTo(x, y); g.bezierCurveTo(x + L * 0.3, y + 3, x + L * 0.6, y - 3, x + L, y + 1); g.stroke(); }
        g.fillStyle = hex(farge, 0.55); g.fillRect(x + L - 1.5, r * h, 1.5, h);
        x += L;
      }
      g.fillStyle = hex(farge, 0.5); g.fillRect(0, r * h + h - 1.5, n, 1.5);
    }
    stoy(g, n, 18);
  } else if (art === "fliser") {
    const fuge = 6, felt = n / 4;
    g.fillStyle = "#c8c6c0"; g.fillRect(0, 0, n, n);
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { g.fillStyle = hex(farge, 0.96 + ((i * 3 + j * 5) % 7) * 0.012); g.fillRect(i * felt + fuge / 2, j * felt + fuge / 2, felt - fuge, felt - fuge); }
    stoy(g, n, 6);
  } else if (art === "tegl") {
    const h = n / 8, b = n / 3;
    g.fillStyle = "#cfc8bd"; g.fillRect(0, 0, n, n);
    for (let r = 0; r < 8; r++) for (let x = (r % 2) * -b / 2; x < n; x += b) { g.fillStyle = hex(farge, 0.85 + ((r * 7 + x) % 11) * 0.03); g.fillRect(x + 4, r * h + 4, b - 8, h - 8); }
    stoy(g, n, 30);
  } else if (art === "tre") {
    const b = n / 4;
    for (let i = 0; i < 4; i++) { g.fillStyle = hex(farge, 0.92 + i * 0.03); g.fillRect(i * b, 0, b - 2, n); g.fillStyle = hex(farge, 0.6); g.fillRect(i * b + b - 2, 0, 2, n); }
    g.strokeStyle = hex(farge, 0.8); for (let a = 0; a < 60; a++) { g.beginPath(); const x = (a * 37) % n; g.moveTo(x, 0); g.bezierCurveTo(x + 6, n * 0.3, x - 6, n * 0.6, x + 3, n); g.stroke(); }
    stoy(g, n, 16);
  } else if (art === "tekstil") {
    for (let y = 0; y < n; y += 4) { g.fillStyle = hex(farge, y % 8 ? 0.94 : 1.04); g.fillRect(0, y, n, 2); }
    for (let x = 0; x < n; x += 4) { g.fillStyle = hex(farge, x % 8 ? 0.97 : 1.02); g.globalAlpha = 0.5; g.fillRect(x, 0, 2, n); }
    g.globalAlpha = 1; stoy(g, n, 22);
  } else if (art === "betong") { stoy(g, n, 34, 1); for (let i = 0; i < 40; i++) { g.fillStyle = hex(farge, 0.7); g.beginPath(); g.arc((i * 131) % n, (i * 71) % n, 1.5 + (i % 3), 0, 7); g.fill(); } }
  else if (art === "puss" || art === "stein") stoy(g, n, art === "stein" ? 40 : 14);
  else if (art === "maling") stoy(g, n, 4);
  else return null;
  const tx = new THREE.CanvasTexture(c); tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8;
  teksturCache.set(key, tx); return tx;
}
// størrelse på én tekstur i meter (hvor ofte den gjentas)
const FLIS: Partial<Record<Art, number>> = { parkett: 1.12, fliser: 1.2, tegl: 0.75, tre: 0.6, tekstil: 0.25, betong: 2, puss: 1.5, stein: 1, maling: 2 };

function artAv(m: Mat, klasse: string): Art {
  const n = (m.navn || "").toLowerCase();
  if (m.gjennomsiktig > 0.3 || /glass|glas|rute|pane/.test(n)) return "glass";
  if (/parkett|eik|ask|laminat|gulvbord|heltre/.test(n)) return "parkett";
  if (/flis|keram|klinker/.test(n)) return "fliser";
  if (/tegl|murstein|brick/.test(n)) return "tegl";
  if (/stål|steel|alu|metal|metall|sink|blikk|krom/.test(n)) return "metall";
  if (/kledning|panel|tre|wood|furu|gran|sponplate/.test(n)) return "tre";
  if (/betong|concrete|påstøp|hulldekke|mikrosement/.test(n)) return "betong";
  if (/puss|mur|leca|lettklinker/.test(n)) return "puss";
  if (/stoff|tekstil|tepp|sofa|stol|seng|fabric|gardin/.test(n) || /Sofa|Lenestol|Seng/.test(m.navn)) return "tekstil";
  if (/stein|takstein|skifer|granitt/.test(n)) return "stein";
  if (/IfcSanitaryTerminal/.test(klasse) || /porselen|servant|wc/.test(n)) return "keramikk";
  if (/maling|malt|gips/.test(n)) return "maling";
  return "plast";
}

function pbr(m: Mat, klasse: string, stil: "foto" | "hvit"): THREE.Material {
  const art = artAv(m, klasse);
  if (art === "glass") return new THREE.MeshPhysicalMaterial({ color: 0xffffff, transmission: 0.96, roughness: 0.02, metalness: 0, ior: 1.5, thickness: 0.006 });
  if (stil === "hvit") return new THREE.MeshStandardMaterial({ color: 0xf2f2f0, roughness: 0.85 });
  const farge = new THREE.Color().setRGB(m.farge[0], m.farge[1], m.farge[2], THREE.SRGBColorSpace);
  const kart = tekstur(art, farge);
  const p: Record<Art, [number, number]> = { parkett: [0, 0.45], fliser: [0, 0.18], tegl: [0, 0.9], metall: [0.9, 0.3], tre: [0, 0.6], betong: [0, 0.88], puss: [0, 0.95],
    tekstil: [0, 0.98], stein: [0, 0.8], keramikk: [0, 0.12], maling: [0, 0.85], plast: [0, 0.55], glass: [0, 0] };
  const [metal, rough] = p[art];
  const mat = art === "keramikk" || art === "fliser"
    ? new THREE.MeshPhysicalMaterial({ color: kart ? 0xffffff : farge, map: kart, roughness: rough, clearcoat: 0.5, clearcoatRoughness: 0.15 })
    : new THREE.MeshStandardMaterial({ color: kart ? 0xffffff : farge, map: kart, metalness: metal, roughness: rough });
  (mat as any).userData = { flis: FLIS[art] || 1 };
  return mat;
}

/** Plan-UV-er fra posisjon: hver trekant projiseres på aksen som står mest vinkelrett på den (kubisk projeksjon). */
function medUV(geo: THREE.BufferGeometry) {
  const g = geo.index ? geo.toNonIndexed() : geo.clone();
  const p = g.getAttribute("position"); const uv = new Float32Array(p.count * 2);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3();
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2);
    n.subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a)); const ax = Math.abs(n.x), ay = Math.abs(n.y), az = Math.abs(n.z);
    for (let k = 0; k < 3; k++) {
      const v = [a, b, c][k];
      const [u, w] = az >= ax && az >= ay ? [v.x, v.y] : ax >= ay ? [v.y, v.z] : [v.x, v.z];
      uv[(i + k) * 2] = u; uv[(i + k) * 2 + 1] = w;
    }
  }
  g.setAttribute("uv", new THREE.BufferAttribute(uv, 2)); g.computeVertexNormals();
  return g;
}

type Kamera = { navn: string; pos: THREE.Vector3; mal: THREE.Vector3; fov: number };

export default function Render({ tf }: { tf: () => Tegneflate | null }) {
  const vert = useRef<HTMLDivElement>(null);
  const [prover, settProver] = useState(0);
  const [maks, settMaks] = useState(400);
  const [sol, settSol] = useState({ retning: 210, hoyde: 35, styrke: 2.5, himmel: 0.9, eksponering: 1.0, lamper: 1.0 });
  const [stil, settStil] = useState<"foto" | "hvit">("foto");
  const [brennvidde, settBrennvidde] = useState(24);
  const [topunkt, settTopunkt] = useState(true);
  const [kameraer, settKameraer] = useState<Kamera[]>([]);
  const [bane, settBane] = useState({ sekunder: 20, fps: 30, lukket: false });
  const [spiller, settSpiller] = useState<"" | "spill" | "opptak">("");
  const avbrytBane = useRef(false);
  const [rom, settRom] = useState<any[]>([]);
  const [oppl, settOppl] = useState("skjerm");
  const [melding, settMelding] = useState("");
  const tilstand = useRef<{ r: THREE.WebGLRenderer; pt: WebGLPathTracer; scene: THREE.Scene; kam: THREE.PerspectiveCamera; lys: THREE.DirectionalLight; lamper: THREE.Light[]; ktr: OrbitControls; stopp: boolean; meshes: THREE.Mesh[] } | null>(null);
  const maksRef = useRef(maks); maksRef.current = maks;
  const topRef = useRef(topunkt); topRef.current = topunkt;

  // bygg scenen (på nytt når stilen endres)
  useEffect(() => {
    const el = vert.current!; const f = tf();
    // kameraene ligger i prosjektet (eldre versjoner lagret dem bare på denne maskinen)
    window.vidde.motor("kameraer", {}).then((r: any) => {
      let liste: any[] = r?.ok ? r.result.kameraer : [];
      if (r?.ok) settBane(r.result.bane);
      if (!liste.length) { try { liste = JSON.parse(localStorage.getItem("va-kameraer") || "[]"); } catch { /* */ } }
      settKameraer(liste.map((k) => ({ ...k, pos: new THREE.Vector3(...k.pos), mal: new THREE.Vector3(...k.mal) })));
    }).catch(() => {});
    settRom(f?.romListe?.() || []);
    const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    r.setPixelRatio(1); r.toneMapping = THREE.ACESFilmicToneMapping; r.outputColorSpace = THREE.SRGBColorSpace; r.toneMappingExposure = sol.eksponering;
    el.appendChild(r.domElement);
    const scene = new THREE.Scene();
    const himmel = new GradientEquirectTexture(); himmel.topColor.set(0x7fa9e6); himmel.bottomColor.set(0xf4efe6); himmel.exponent = 1.4; himmel.update();
    scene.environment = himmel; scene.background = himmel;
    scene.environmentRotation.x = Math.PI / 2; scene.backgroundRotation.x = Math.PI / 2; // modellen har z opp
    const deler = (f?.renderDeler() || []) as any[];
    const boks = new THREE.Box3(); const meshes: THREE.Mesh[] = []; const lamper: THREE.Light[] = [];
    for (const d of deler) {
      const mats = d.mat.length ? d.mat.map((m: Mat) => pbr(m, d.klasse, stil)) : [pbr({ farge: [0.8, 0.8, 0.8], gjennomsiktig: 0, navn: d.navn || "" }, d.klasse, stil)];
      const geo = mats.some((m: any) => m.map) ? medUV(d.geo) : d.geo;
      // gjentak etter materialets størrelse: UV-ene er i meter
      for (const m of mats) { const mm = m as THREE.MeshStandardMaterial; if (mm.map) { mm.map = mm.map.clone(); mm.map.needsUpdate = true; const s = 1 / ((m as any).userData?.flis || 1); mm.map.repeat.set(s, s); } }
      const mesh = new THREE.Mesh(geo, mats.length === 1 ? mats[0] : mats);
      scene.add(mesh); meshes.push(mesh); geo.computeBoundingBox(); if (geo.boundingBox) boks.union(geo.boundingBox);
      // lamper i modellen lyser (varmhvitt, 2700 K)
      const ly = d.lys as Lys | null | undefined;
      if ((ly && ly.paa) || (ly === undefined && (/IfcLightFixture/.test(d.klasse) || /lampe|pendel|spot|taklampe/i.test(d.navn || "")))) {
        const b = geo.boundingBox!; const c = b.getCenter(new THREE.Vector3());
        const [rr, gg, bb] = kelvinTilRgb(ly?.kelvin ?? 2700); const farge = new THREE.Color(rr, gg, bb); const sty = lysStyrke(ly?.lumen ?? 800);
        let l: THREE.Light;
        if (!ly || ly.spredning === "rundt") { const p = new THREE.PointLight(farge, sty, 0, 2); p.position.set(c.x, c.y, b.min.z - 0.05); l = p; }
        else { const sp = new THREE.SpotLight(farge, sty * (ly.spredning === "spot" ? 2.2 : 1.4), 0, ly.spredning === "spot" ? 0.45 : 1.1, 0.5, 2);
          sp.position.set(c.x, c.y, b.min.z - 0.05); sp.target.position.set(c.x, c.y, b.min.z - 3); scene.add(sp.target); l = sp; }
        (l as any).userData.grunn = sty / 6;
        scene.add(l); lamper.push(l);
        mats.forEach((m: any) => { if (m.emissive) { m.emissive = farge.clone(); m.emissiveIntensity = 2; } });
      }
    }
    if (boks.isEmpty()) boks.set(new THREE.Vector3(-5, -5, 0), new THREE.Vector3(5, 5, 3));
    const str = boks.getSize(new THREE.Vector3()); const midt = boks.getCenter(new THREE.Vector3());
    const bakke = new THREE.Mesh(new THREE.CircleGeometry(Math.max(str.x, str.y) * 6 + 50, 64), new THREE.MeshStandardMaterial({ color: stil === "hvit" ? 0xe9e9e6 : 0x7f8f6d, roughness: 1 }));
    bakke.position.set(midt.x, midt.y, boks.min.z - 0.01); scene.add(bakke);
    const lys = new THREE.DirectionalLight(0xfff1dc, sol.styrke); scene.add(lys, lys.target);
    const kam = new THREE.PerspectiveCamera(45, 1, 0.05, 5000); kam.up.set(0, 0, 1);
    const km = f?.kameraMal();
    if (km) { kam.position.copy(km.pos); kam.fov = km.fov; } else kam.position.set(midt.x + 15, midt.y - 20, midt.z + 10);
    const ktr = new OrbitControls(kam, r.domElement); ktr.target.copy(km ? km.mal : midt); ktr.update();
    const pt = new WebGLPathTracer(r);
    pt.tiles.set(2, 2); pt.minSamples = 1; pt.renderDelay = 0; pt.fadeDuration = 0; pt.bounces = 8; pt.filterGlossyFactor = 0.5;
    const st = { r, pt, scene, kam, lys, lamper, ktr, stopp: false, meshes };
    tilstand.current = st;
    const storrelse = () => { const w = el.clientWidth || 1, h = el.clientHeight || 1; r.setSize(w, h); kam.aspect = w / h; kam.updateProjectionMatrix(); pt.updateCamera(); };
    storrelse();
    const obs = new ResizeObserver(storrelse); obs.observe(el);
    try { pt.setScene(scene, kam); } catch (e) { settMelding(t("Skjermkortet støtter ikke stisporing: {0}", String((e as Error).message))); }
    ktr.addEventListener("change", () => {
      // to-punkts perspektiv: kameraet ser vannrett, så loddrette linjer står rett
      if (topRef.current) { ktr.target.z = kam.position.z; kam.lookAt(ktr.target); }
      pt.updateCamera();
    });
    const loop = () => {
      if (st.stopp) return;
      if ((st as any).bane) { requestAnimationFrame(loop); return; }
      if (pt.samples < maksRef.current) { try { pt.renderSample(); } catch { /* */ } settProver(Math.floor(pt.samples)); }
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
    (window as any).__vaRender = st;
    return () => { st.stopp = true; obs.disconnect(); ktr.dispose(); pt.dispose(); r.dispose(); el.removeChild(r.domElement); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stil]);

  useEffect(() => {
    const st = tilstand.current; if (!st) return;
    const a = (sol.retning * Math.PI) / 180, h = (sol.hoyde * Math.PI) / 180;
    const m = st.ktr.target; const R = 200;
    // retning: 0 = nord (+y), 90 = øst (+x)
    st.lys.position.set(m.x + R * Math.sin(a) * Math.cos(h), m.y + R * Math.cos(a) * Math.cos(h), m.z + R * Math.sin(h));
    st.lys.target.position.copy(m); st.lys.intensity = sol.styrke;
    st.lamper.forEach((l) => { l.intensity = 6 * ((l as any).userData.grunn ?? 1) * (l instanceof THREE.SpotLight ? ((l.angle < 0.6 ? 2.2 : 1.4)) : 1) * sol.lamper; });
    st.scene.environmentIntensity = sol.himmel; st.r.toneMappingExposure = sol.eksponering;
    st.pt.updateLights(); st.pt.updateEnvironment(); st.pt.reset();
  }, [sol]);

  useEffect(() => {
    const st = tilstand.current; if (!st) return;
    // brennvidde (fullformat 36 mm bredde) til vertikalt synsfelt
    const fovH = 2 * Math.atan(18 / brennvidde); st.kam.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(fovH / 2) / Math.max(st.kam.aspect, 0.1)));
    st.kam.updateProjectionMatrix(); st.pt.updateCamera();
  }, [brennvidde]);

  const settKamera = (pos: THREE.Vector3, mal: THREE.Vector3) => {
    const st = tilstand.current; if (!st) return;
    st.kam.position.copy(pos); st.ktr.target.copy(mal); st.kam.lookAt(mal); st.ktr.update(); st.pt.updateCamera();
  };
  const iRom = (r: any) => {
    // øyehøyde 1,6 m i et hjørne av rommet, mot motsatt hjørne
    const p = new THREE.Vector3(r.x - r.bredde * 0.38, r.y - r.dybde * 0.38, r.z + 1.6);
    settKamera(p, new THREE.Vector3(r.x + r.bredde * 0.5, r.y + r.dybde * 0.5, r.z + 1.6)); settBrennvidde(20);
  };
  const lagreKameraer = (ny: Kamera[], b = bane) => {
    settKameraer(ny);
    window.vidde.motor("settKameraer", { kameraer: ny.map((x) => ({ ...x, pos: x.pos.toArray(), mal: x.mal.toArray() })), bane: b }).then((r: any) => { if (!r?.ok) settMelding(feilTekst(r?.error || "").tekst); });
  };
  const lagreKamera = () => {
    const st = tilstand.current; if (!st) return;
    lagreKameraer([...kameraer, { navn: `${t("Kamera")} ${kameraer.length + 1}`, pos: st.kam.position.clone(), mal: st.ktr.target.clone(), fov: st.kam.fov }]);
  };
  const flytt = (i: number, d: number) => { const j = i + d; if (j < 0 || j >= kameraer.length) return; const ny = [...kameraer]; [ny[i], ny[j]] = [ny[j], ny[i]]; lagreKameraer(ny); };

  /** Kamerabane: myk kurve (Catmull-Rom) gjennom kameraene i rekkefølge; avspilling og opptak bruker vanlig 3D (ikke stisporing) så den går i sanntid. */
  const kjorBane = async (opptak: boolean) => {
    const st = tilstand.current; if (!st || kameraer.length < 2) return;
    let sti = "";
    if (opptak) { sti = (await window.vidde.velgLagre([{ name: "WebM", extensions: ["webm"] }], `${t("Kamerabane")}.webm`)) || ""; if (!sti) return; if (!/\.webm$/i.test(sti)) sti += ".webm"; }
    const pos = new THREE.CatmullRomCurve3(kameraer.map((k) => k.pos.clone()), bane.lukket, "centripetal");
    const mal = new THREE.CatmullRomCurve3(kameraer.map((k) => k.mal.clone()), bane.lukket, "centripetal");
    const fov0 = kameraer.map((k) => k.fov);
    const el = vert.current!; const w0 = el.clientWidth, h0 = el.clientHeight;
    const [w, h] = opptak && oppl !== "skjerm" ? ({ fullhd: [1920, 1080], "4k": [3840, 2160], a3: [1920, 1080] } as Record<string, number[]>)[oppl] : [w0, h0];
    (st as any).bane = true; avbrytBane.current = false; settSpiller(opptak ? "opptak" : "spill");
    st.r.setSize(w, h, false); st.kam.aspect = w / h; st.kam.updateProjectionMatrix();
    let rec: MediaRecorder | null = null; const biter: Blob[] = [];
    if (opptak) {
      const strom = st.r.domElement.captureStream(bane.fps);
      const type = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"].find((x) => MediaRecorder.isTypeSupported(x)) || "video/webm";
      rec = new MediaRecorder(strom, { mimeType: type, videoBitsPerSecond: Math.round(w * h * bane.fps * 0.12) });
      rec.ondataavailable = (e) => { if (e.data.size) biter.push(e.data); };
      rec.start(1000);
    }
    const start = performance.now(); const varighet = bane.sekunder * 1000;
    await new Promise<void>((ok) => {
      const steg = () => {
        const u = Math.min(1, (performance.now() - start) / varighet);
        if (avbrytBane.current) return ok();
        const p = pos.getPointAt(u), m = mal.getPointAt(u);
        const fi = u * (fov0.length - (bane.lukket ? 0 : 1)); const a = Math.floor(fi) % fov0.length, b = (a + 1) % fov0.length;
        st.kam.position.copy(p); st.kam.fov = fov0[a] + (fov0[b] - fov0[a]) * (fi - Math.floor(fi)); st.kam.updateProjectionMatrix();
        if (topRef.current) m.z = p.z;
        st.kam.lookAt(m);
        st.r.render(st.scene, st.kam);
        settProver(Math.round(u * 100));
        if (u >= 1) return ok();
        requestAnimationFrame(steg);
      };
      requestAnimationFrame(steg);
    });
    if (rec) {
      await new Promise<void>((ok) => { rec!.onstop = () => ok(); rec!.stop(); });
      if (!avbrytBane.current) {
        const blob = new Blob(biter, { type: "video/webm" });
        const data = await new Promise<string>((ok) => { const fr = new FileReader(); fr.onload = () => ok(String(fr.result)); fr.readAsDataURL(blob); });
        await window.vidde.lagreBase64(sti, data);
        settMelding(t("Lagret"));
      }
    }
    st.r.setSize(w0, h0); st.kam.aspect = w0 / h0; st.kam.updateProjectionMatrix();
    const k = kameraer[kameraer.length - 1]; settKamera(k.pos, k.mal);
    (st as any).bane = false; st.pt.updateCamera(); st.pt.reset(); settSpiller("");
  };

  const lagre = async () => {
    const st = tilstand.current; if (!st) return;
    const sti = await window.vidde.velgLagre([{ name: "PNG", extensions: ["png"] }], `${t("Render")}.png`); if (!sti) return;
    const el = vert.current!; const w0 = el.clientWidth, h0 = el.clientHeight;
    const mal: Record<string, [number, number]> = { skjerm: [w0, h0], fullhd: [1920, 1080], "4k": [3840, 2160], a3: [4961, 3508] };
    const [w, h] = mal[oppl] || mal.skjerm;
    if (oppl !== "skjerm") {
      settMelding(t("Rendrer i {0} × {1} …", w, h));
      st.r.setSize(w, h, false); st.kam.aspect = w / h; st.kam.updateProjectionMatrix(); st.pt.updateCamera(); st.pt.reset();
      const mål = Math.max(maksRef.current, 200);
      await new Promise<void>((ok) => { const steg = () => { if (st.pt.samples >= mål) return ok(); st.pt.renderSample(); settProver(Math.floor(st.pt.samples)); requestAnimationFrame(steg); }; steg(); });
    }
    await window.vidde.lagreBase64(/\.png$/i.test(sti) ? sti : sti + ".png", st.r.domElement.toDataURL("image/png"));
    if (oppl !== "skjerm") { st.r.setSize(w0, h0); st.kam.aspect = w0 / h0; st.kam.updateProjectionMatrix(); st.pt.updateCamera(); }
    settMelding(t("Lagret"));
  };

  return (
    <main className="va-render va-render-ny">
      <div className="va-render-flate" ref={vert} />
      <aside className="va-render-panel">
        <section><h4>{t("Kamera")}</h4>
          <label>{t("Gå til")}<select value="" onChange={(e) => { const v = e.target.value; if (v.startsWith("rom:")) iRom(rom[+v.slice(4)]); else if (v.startsWith("k:")) { const k = kameraer[+v.slice(2)]; settKamera(k.pos, k.mal); } e.target.value = ""; }}>
            <option value="">{t("Velg …")}</option>
            {rom.length > 0 && <optgroup label={t("Interiør (øyehøyde)")}>{rom.map((r, i) => <option key={i} value={"rom:" + i}>{r.navn}</option>)}</optgroup>}
            {kameraer.length > 0 && <optgroup label={t("Lagrede kameraer")}>{kameraer.map((k, i) => <option key={i} value={"k:" + i}>{k.navn}</option>)}</optgroup>}
          </select></label>
          <button onClick={lagreKamera}>{t("Lagre kamera")}</button>
          <label title={t("Brennvidde på fullformat")}>{t("Objektiv")} <i>{brennvidde} mm</i><input type="range" min="12" max="85" value={brennvidde} onChange={(e) => settBrennvidde(+e.target.value)} /></label>
          <label className="va-hake" title={t("Loddrette linjer står rett, som i arkitekturfoto")}><input type="checkbox" checked={topunkt} onChange={(e) => settTopunkt(e.target.checked)} />{t("To-punkts perspektiv")}</label>
        </section>
        <section><h4>{t("Kamerabane")}</h4>
          {kameraer.length === 0 && <span className="va-tom">{t("Lagre to eller flere kameraer – banen går gjennom dem i rekkefølge.")}</span>}
          <ol className="va-kameraliste">{kameraer.map((k, i) => <li key={i}>
            <input value={k.navn} onChange={(e) => settKameraer(kameraer.map((x, j) => (j === i ? { ...x, navn: e.target.value } : x)))} onBlur={() => lagreKameraer(kameraer)} />
            <button title={t("Gå til")} onClick={() => settKamera(k.pos, k.mal)}>◎</button>
            <button title={t("Flytt opp")} disabled={i === 0} onClick={() => flytt(i, -1)}>↑</button>
            <button title={t("Flytt ned")} disabled={i === kameraer.length - 1} onClick={() => flytt(i, 1)}>↓</button>
            <button title={t("Erstatt med kameraet nå")} onClick={() => { const st = tilstand.current; if (st) lagreKameraer(kameraer.map((x, j) => (j === i ? { ...x, pos: st.kam.position.clone(), mal: st.ktr.target.clone(), fov: st.kam.fov } : x))); }}>⟳</button>
            <button title={t("Slett")} onClick={() => lagreKameraer(kameraer.filter((_, j) => j !== i))}>×</button></li>)}</ol>
          <label>{t("Varighet")} <i>{bane.sekunder} s</i><input type="range" min="3" max="120" value={bane.sekunder} onChange={(e) => settBane({ ...bane, sekunder: +e.target.value })} onMouseUp={() => lagreKameraer(kameraer, bane)} /></label>
          <label>{t("Bilder per sekund")}<select value={bane.fps} onChange={(e) => { const b = { ...bane, fps: +e.target.value }; settBane(b); lagreKameraer(kameraer, b); }}>{[24, 25, 30, 60].map((x) => <option key={x} value={x}>{x}</option>)}</select></label>
          <label className="va-hake"><input type="checkbox" checked={bane.lukket} onChange={(e) => { const b = { ...bane, lukket: e.target.checked }; settBane(b); lagreKameraer(kameraer, b); }} />{t("Lukket bane (tilbake til start)")}</label>
          {spiller ? <button onClick={() => { avbrytBane.current = true; }}>{t("Stopp")}</button> : <>
            <button disabled={kameraer.length < 2} onClick={() => kjorBane(false)}>▶ {t("Spill av")}</button>
            <button disabled={kameraer.length < 2} title={t("Lagrer gjennomgangen som video (WebM) i valgt oppløsning")} onClick={() => kjorBane(true)}>{t("Lagre video …")}</button></>}
        </section>
        <section><h4>{t("Lys")}</h4>
          <label>{t("Solretning")} <i>{sol.retning}°</i><input type="range" min="0" max="360" value={sol.retning} onChange={(e) => settSol({ ...sol, retning: +e.target.value })} /></label>
          <label>{t("Solhøyde")} <i>{sol.hoyde}°</i><input type="range" min="2" max="85" value={sol.hoyde} onChange={(e) => settSol({ ...sol, hoyde: +e.target.value })} /></label>
          <label>{t("Sol")}<input type="range" min="0" max="6" step="0.1" value={sol.styrke} onChange={(e) => settSol({ ...sol, styrke: +e.target.value })} /></label>
          <label>{t("Himmel")}<input type="range" min="0" max="2" step="0.05" value={sol.himmel} onChange={(e) => settSol({ ...sol, himmel: +e.target.value })} /></label>
          <label>{t("Lamper")}<input type="range" min="0" max="4" step="0.1" value={sol.lamper} onChange={(e) => settSol({ ...sol, lamper: +e.target.value })} /></label>
          <label>{t("Eksponering")}<input type="range" min="0.3" max="3" step="0.05" value={sol.eksponering} onChange={(e) => settSol({ ...sol, eksponering: +e.target.value })} /></label>
        </section>
        <section><h4>{t("Stil")}</h4>
          <div className="va-segment"><button className={stil === "foto" ? "på" : ""} onClick={() => settStil("foto")}>{t("Foto")}</button><button className={stil === "hvit" ? "på" : ""} onClick={() => settStil("hvit")}>{t("Hvit modell")}</button></div>
        </section>
        <section><h4>{t("Bilde")}</h4>
          <label>{t("Kvalitet")}<select value={maks} onChange={(e) => settMaks(+e.target.value)}>
            <option value={100}>{t("Rask")} (100)</option><option value={400}>{t("God")} (400)</option><option value={1500}>{t("Best")} (1500)</option></select></label>
          <label>{t("Oppløsning")}<select value={oppl} onChange={(e) => settOppl(e.target.value)}><option value="skjerm">{t("Som skjermen")}</option><option value="fullhd">Full HD</option><option value="4k">4K</option><option value="a3">A3 300 dpi</option></select></label>
          <div className="va-render-fremdrift"><div style={{ width: `${Math.min(100, (prover / maks) * 100)}%` }} /></div>
          <span className="va-tom">{spiller ? t("Kamerabane {0} %", prover) : t("{0} av {1} prøver", prover, maks)}</span>
          {melding && <span className="va-tom" onClick={() => settMelding("")}>{melding}</span>}
          <button className="hoved" onClick={lagre}>{t("Lagre bilde")}</button>
        </section>
      </aside>
    </main>
  );
}
