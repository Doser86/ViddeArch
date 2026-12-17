// ViddeArch – steg 6: fotorealistisk render med stisporing (three-gpu-pathtracer, MIT) på skjermkortet.
// Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { WebGLPathTracer, GradientEquirectTexture } from "three-gpu-pathtracer";
import { t } from "./i18n";
import type { Tegneflate } from "./viewport";

type Mat = { farge: number[]; gjennomsiktig: number; navn: string };

/** Materialet ut fra navn og farge i modellen. Glass når delen er gjennomsiktig eller heter glass. */
function pbr(m: Mat, klasse: string): THREE.Material {
  const n = (m.navn || "").toLowerCase();
  const farge = new THREE.Color().setRGB(m.farge[0], m.farge[1], m.farge[2], THREE.SRGBColorSpace);
  if (m.gjennomsiktig > 0.3 || /glass|glas|rute|pane/.test(n)) {
    return new THREE.MeshPhysicalMaterial({ color: 0xffffff, transmission: 0.96, roughness: 0.02, metalness: 0, ior: 1.5, thickness: 0.006, transparent: false });
  }
  if (/stål|steel|alu|metal|metall|sink|blikk/.test(n)) return new THREE.MeshStandardMaterial({ color: farge, metalness: 0.85, roughness: 0.35 });
  if (/tre|wood|kledning|parkett|eik|furu|gran/.test(n)) return new THREE.MeshStandardMaterial({ color: farge, metalness: 0, roughness: 0.65 });
  if (/betong|concrete|mur|tegl|brick|stein|stone/.test(n)) return new THREE.MeshStandardMaterial({ color: farge, metalness: 0, roughness: 0.92 });
  if (/IfcSanitaryTerminal/.test(klasse) || /porselen|keramikk|flis/.test(n)) return new THREE.MeshPhysicalMaterial({ color: farge, roughness: 0.15, clearcoat: 0.6 });
  return new THREE.MeshStandardMaterial({ color: farge, metalness: 0, roughness: 0.8 });
}

export default function Render({ tf }: { tf: () => Tegneflate | null }) {
  const vert = useRef<HTMLDivElement>(null);
  const [prover, settProver] = useState(0);
  const [maks, settMaks] = useState(400);
  const [sol, settSol] = useState({ retning: 210, hoyde: 35, styrke: 2.5, himmel: 0.9 });
  const [melding, settMelding] = useState("");
  const tilstand = useRef<{ r: THREE.WebGLRenderer; pt: WebGLPathTracer; scene: THREE.Scene; kam: THREE.PerspectiveCamera; lys: THREE.DirectionalLight; ktr: OrbitControls; stopp: boolean } | null>(null);
  const maksRef = useRef(maks); maksRef.current = maks;

  useEffect(() => {
    const el = vert.current!; const f = tf();
    const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    r.setPixelRatio(1); r.toneMapping = THREE.ACESFilmicToneMapping; r.outputColorSpace = THREE.SRGBColorSpace;
    el.appendChild(r.domElement);
    const scene = new THREE.Scene();
    const himmel = new GradientEquirectTexture(); himmel.topColor.set(0x8fb8ec); himmel.bottomColor.set(0xf2efe8); himmel.exponent = 1.6; himmel.update();
    scene.environment = himmel; scene.background = himmel;
    scene.environmentRotation.x = Math.PI / 2; scene.backgroundRotation.x = Math.PI / 2; // modellen har z opp
    const deler = f?.renderDeler() || [];
    const boks = new THREE.Box3();
    for (const d of deler) {
      const mats = d.mat.length ? d.mat.map((m) => pbr(m, d.klasse)) : [pbr({ farge: [0.8, 0.8, 0.8], gjennomsiktig: 0, navn: "" }, d.klasse)];
      const mesh = new THREE.Mesh(d.geo, mats.length === 1 ? mats[0] : mats);
      scene.add(mesh); d.geo.computeBoundingBox(); if (d.geo.boundingBox) boks.union(d.geo.boundingBox);
    }
    if (boks.isEmpty()) boks.set(new THREE.Vector3(-5, -5, 0), new THREE.Vector3(5, 5, 3));
    const str = boks.getSize(new THREE.Vector3()); const midt = boks.getCenter(new THREE.Vector3());
    const bakke = new THREE.Mesh(new THREE.CircleGeometry(Math.max(str.x, str.y) * 6 + 50, 64), new THREE.MeshStandardMaterial({ color: 0x8a9a7a, roughness: 1 }));
    bakke.position.set(midt.x, midt.y, boks.min.z - 0.01); scene.add(bakke);
    const lys = new THREE.DirectionalLight(0xfff4e0, sol.styrke); scene.add(lys, lys.target);
    const kam = new THREE.PerspectiveCamera(45, 1, 0.05, 5000); kam.up.set(0, 0, 1);
    const km = f?.kameraMal();
    if (km) { kam.position.copy(km.pos); kam.fov = km.fov; } else kam.position.set(midt.x + 15, midt.y - 20, midt.z + 10);
    const ktr = new OrbitControls(kam, r.domElement); ktr.target.copy(km ? km.mal : midt); ktr.update();
    const pt = new WebGLPathTracer(r);
    pt.tiles.set(2, 2); pt.minSamples = 1; pt.renderDelay = 0; pt.fadeDuration = 0; pt.bounces = 6; pt.filterGlossyFactor = 0.5;
    const st = { r, pt, scene, kam, lys, ktr, stopp: false };
    tilstand.current = st;
    const storrelse = () => { const w = el.clientWidth || 1, h = el.clientHeight || 1; r.setSize(w, h); kam.aspect = w / h; kam.updateProjectionMatrix(); pt.updateCamera(); };
    storrelse();
    const obs = new ResizeObserver(storrelse); obs.observe(el);
    try { pt.setScene(scene, kam); } catch (e) { settMelding(t("Skjermkortet støtter ikke stisporing: {0}", String((e as Error).message))); }
    ktr.addEventListener("change", () => pt.updateCamera());
    const loop = () => {
      if (st.stopp) return;
      if (pt.samples < maksRef.current) { try { pt.renderSample(); } catch { /* */ } settProver(Math.floor(pt.samples)); }
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
    (window as any).__vaRender = st;
    return () => { st.stopp = true; obs.disconnect(); ktr.dispose(); pt.dispose(); r.dispose(); el.removeChild(r.domElement); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const st = tilstand.current; if (!st) return;
    const a = (sol.retning * Math.PI) / 180, h = (sol.hoyde * Math.PI) / 180;
    const m = st.ktr.target; const R = 200;
    // retning: 0 = nord (+y), 90 = øst (+x)
    st.lys.position.set(m.x + R * Math.sin(a) * Math.cos(h), m.y + R * Math.cos(a) * Math.cos(h), m.z + R * Math.sin(h));
    st.lys.target.position.copy(m); st.lys.intensity = sol.styrke;
    st.scene.environmentIntensity = sol.himmel;
    st.pt.updateLights(); st.pt.updateEnvironment(); st.pt.reset();
  }, [sol]);

  const lagre = async () => {
    const st = tilstand.current; if (!st) return;
    const sti = await window.vidde.velgLagre([{ name: "PNG", extensions: ["png"] }], `${t("Render")}.png`); if (!sti) return;
    await window.vidde.lagreBase64(/\.png$/i.test(sti) ? sti : sti + ".png", st.r.domElement.toDataURL("image/png"));
    settMelding(t("Lagret"));
  };

  return (
    <main className="va-render">
      <div className="va-info">
        <label>{t("Solretning")}<input type="range" min="0" max="360" value={sol.retning} onChange={(e) => settSol({ ...sol, retning: +e.target.value })} /><i>{sol.retning}°</i></label>
        <label>{t("Solhøyde")}<input type="range" min="2" max="85" value={sol.hoyde} onChange={(e) => settSol({ ...sol, hoyde: +e.target.value })} /><i>{sol.hoyde}°</i></label>
        <label>{t("Sol")}<input type="range" min="0" max="6" step="0.1" value={sol.styrke} onChange={(e) => settSol({ ...sol, styrke: +e.target.value })} /></label>
        <label>{t("Himmel")}<input type="range" min="0" max="2" step="0.05" value={sol.himmel} onChange={(e) => settSol({ ...sol, himmel: +e.target.value })} /></label>
        <label>{t("Kvalitet")}<select value={maks} onChange={(e) => settMaks(+e.target.value)}>
          <option value={100}>{t("Rask")} (100)</option><option value={400}>{t("God")} (400)</option><option value={1500}>{t("Best")} (1500)</option></select></label>
        <div className="va-fyll" />
        <span className="va-tom">{t("{0} av {1} prøver", prover, maks)}</span>
        {melding && <span className="va-tom" onClick={() => settMelding("")}>{melding}</span>}
        <button className="hoved" onClick={lagre}>{t("Lagre bilde")}</button>
      </div>
      <div className="va-render-flate" ref={vert} />
    </main>
  );
}
