"use client";

// The 3D car of the part picker: a dark garage turntable, paint in the user's colour,
// spin with a finger, tap a body panel to pick it. Each panel of the model is its own UV
// island, so every triangle is labelled with a panel id once, after loading.

import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { Reflector } from "three/addons/objects/Reflector.js";
import { MESH } from "@/lib/parts";

type Props = {
  paint: string;
  selected: number;
  /** Turns the car to show this panel; the nonce lets the same panel be asked twice. */
  turnTo: { mesh: number; nonce: number } | null;
  onPick: (mesh: number) => void;
  onMiss: () => void;
  labels: { loading: string; no3d: string; hint: string; aria: string };
};

const ASSET = "/car/";
const REAR_HIGH = 16, REAR_LOW = 17;

/** The rear quarters share islands with the boot (upper) and the rear bumper (lower): decide by position. */
function resolve(id: number, x: number, y: number, z: number): number {
  if (id < REAR_HIGH) return id;
  if (Math.abs(x) > 72 && z > -238) return x > 0 ? MESH.rql : MESH.rqr;
  return id === REAR_LOW || y < 80 ? MESH.rb : MESH.trunk;
}

function labelParts(mesh: THREE.Mesh): Record<number, [number, number]> {
  const g = mesh.geometry, pos = g.attributes.position, uv = g.attributes.uv, n = pos.count, oy = mesh.position.y;
  const parent = new Int32Array(n).map((_, i) => i);
  const find = (a: number) => { while (parent[a] !== a) { parent[a] = parent[parent[a]]; a = parent[a]; } return a; };
  const uni = (a: number, c: number) => { a = find(a); c = find(c); if (a !== c) parent[a] = c; };
  const seen = new Map<string, number>();
  for (let i = 0; i < n; i++) {
    const k = uv.getX(i).toFixed(5) + "," + uv.getY(i).toFixed(5);
    const s = seen.get(k);
    if (s === undefined) seen.set(k, i); else uni(i, s);
  }
  for (let t = 0; t < n; t += 3) { uni(t, t + 1); uni(t + 1, t + 2); }
  const box = new Map<number, { min: number[]; max: number[] }>();
  for (let i = 0; i < n; i++) {
    const r = find(i);
    let b = box.get(r);
    if (!b) box.set(r, (b = { min: [1e9, 1e9, 1e9], max: [-1e9, -1e9, -1e9] }));
    const p = [pos.getX(i), pos.getY(i) + oy, pos.getZ(i)];
    for (let a = 0; a < 3; a++) { b.min[a] = Math.min(b.min[a], p[a]); b.max[a] = Math.max(b.max[a], p[a]); }
  }
  const part = new Float32Array(n);
  const sum: Record<number, [number, number, number]> = {};
  for (let t = 0; t < n; t += 3) {
    const b = box.get(find(t))!;
    const c = [0, 1, 2].map((a) => (pos.getComponent(t, a) + pos.getComponent(t + 1, a) + pos.getComponent(t + 2, a)) / 3);
    c[1] += oy;
    const cx = (b.min[0] + b.max[0]) / 2, left = cx > 0, side = Math.abs(cx) > 70 && b.max[0] - b.min[0] < 25;
    let id = 0;
    if (side && b.min[1] > 25 && b.max[1] < 112) {
      if (b.min[2] > -30 && b.max[2] < 100) id = left ? MESH.fdl : MESH.fdr;
      else if (b.min[2] > -136 && b.max[2] < -10) id = left ? MESH.rdl : MESH.rdr;
      else if (b.min[2] > 85 && b.max[2] < 216) id = left ? MESH.ffl : MESH.ffr;
    } else if (Math.abs(cx) > 80 && b.min[1] > 95 && b.max[1] < 118 && b.min[2] > 45 && b.max[2] < 80) id = left ? MESH.ml : MESH.mr;
    else if (b.min[2] > 85 && b.min[1] > 73 && b.max[1] < 106) id = MESH.hood;
    else if (b.min[1] > 134) id = MESH.roof;
    else if (b.min[2] > 200 && b.max[1] < 95) id = MESH.fb;
    else if (b.max[2] < -120) id = b.min[1] < 35 ? REAR_LOW : REAR_HIGH;
    part[t] = part[t + 1] = part[t + 2] = id;
    const real = resolve(id, c[0], c[1], c[2]);
    if (real) { const s = (sum[real] ||= [0, 0, 0]); s[0] += c[0]; s[1] += c[2]; s[2]++; }
  }
  g.setAttribute("aPart", new THREE.BufferAttribute(part, 1));
  const centre: Record<number, [number, number]> = {};
  for (const id in sum) centre[id] = [sum[id][0] / sum[id][2], sum[id][1] / sum[id][2]];
  return centre;
}

/** The model is glTF JSON with its buffer inline. The page's CSP blocks fetching data: URLs,
 *  so the buffer is decoded here and handed to the loader as one GLB in memory. */
async function fetchGlb(url: string): Promise<ArrayBuffer> {
  const r = await fetch(url);
  if (!r.ok) throw new Error("model HTTP " + r.status);
  const j = await r.json();
  const uri: string = j.buffers[0].uri;
  const bin = Uint8Array.from(atob(uri.slice(uri.indexOf(",") + 1)), (ch) => ch.charCodeAt(0));
  delete j.buffers[0].uri;
  const js = new TextEncoder().encode(JSON.stringify(j));
  const jp = (4 - (js.length % 4)) % 4, bp = (4 - (bin.length % 4)) % 4;
  const total = 28 + js.length + jp + bin.length + bp;
  const buf = new ArrayBuffer(total), dv = new DataView(buf), u8 = new Uint8Array(buf);
  dv.setUint32(0, 0x46546c67, true); dv.setUint32(4, 2, true); dv.setUint32(8, total, true);
  dv.setUint32(12, js.length + jp, true); dv.setUint32(16, 0x4e4f534a, true); u8.set(js, 20); u8.fill(0x20, 20 + js.length, 20 + js.length + jp);
  const o = 20 + js.length + jp;
  dv.setUint32(o, bin.length + bp, true); dv.setUint32(o + 4, 0x004e4942, true); u8.set(bin, o + 8);
  return buf;
}

export default function Car3D({ paint, selected, turnTo, onPick, onMiss, labels }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const [state, setState] = useState<"loading" | "ready" | "failed">("loading");
  const live = useRef({ paint, selected, onPick, onMiss });
  live.current = { paint, selected, onPick, onMiss };
  const api = useRef<{ setPaint: (h: string) => void; setPart: (id: number) => void; turn: (id: number) => void } | null>(null);

  useEffect(() => {
    const el = host.current, holder = box.current;
    if (!el || !holder) return;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    } catch {
      setState("failed");
      return;
    }
    let disposed = false;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 0.92;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    renderer.domElement.style.cssText = "display:block;width:100%;height:100%";
    holder.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#06070a");
    scene.fog = new THREE.Fog("#06070a", 7, 16);
    // A dark studio of soft light panels: depth in the paint, streaks on the glass.
    const pmrem = new THREE.PMREMGenerator(renderer);
    const studio = new THREE.Scene();
    studio.background = new THREE.Color("#030304");
    const panel = (w: number, h: number, col: THREE.Color, p: [number, number, number], r: [number, number, number]) => {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide }));
      m.position.set(...p); m.rotation.set(...r); studio.add(m);
    };
    panel(7, 2.4, new THREE.Color(4.2, 4.2, 4.2), [0, 6, 0], [Math.PI / 2, 0, 0]);
    panel(0.7, 4.5, new THREE.Color(2.6, 2.6, 2.8), [-6, 2.5, 1], [0, Math.PI / 2, 0]);
    panel(0.7, 4.5, new THREE.Color(2.6, 2.6, 2.8), [6, 2.5, 1], [0, -Math.PI / 2, 0]);
    panel(5, 0.5, new THREE.Color(3.0, 0.9, 0.3), [0, 1.2, -7], [0, 0, 0]);
    scene.environment = pmrem.fromScene(studio, 0.03).texture;

    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 60);
    const mirror = new Reflector(new THREE.CircleGeometry(12, 48), { textureWidth: 512, textureHeight: 512, color: 0x3a3f48 });
    mirror.rotation.x = -Math.PI / 2;
    scene.add(mirror);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(12, 48), new THREE.MeshStandardMaterial({ color: "#090b0e", roughness: 0.6, metalness: 0.1, transparent: true, opacity: 0.9 }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = 0.002; floor.receiveShadow = true; scene.add(floor);
    const plate = new THREE.Mesh(new THREE.CylinderGeometry(2.05, 2.1, 0.04, 96), new THREE.MeshStandardMaterial({ color: "#0c0e12", roughness: 0.5, metalness: 0.3 }));
    plate.position.y = 0.02; plate.receiveShadow = true; scene.add(plate);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(2.08, 0.012, 8, 160), new THREE.MeshBasicMaterial({ color: "#ff6b2c" }));
    rim.rotation.x = Math.PI / 2; rim.position.y = 0.042; scene.add(rim);
    const glow = new THREE.Mesh(new THREE.RingGeometry(2.0, 2.9, 96), new THREE.MeshBasicMaterial({ color: "#ff6b2c", transparent: true, opacity: 0.08, depthWrite: false }));
    glow.rotation.x = -Math.PI / 2; glow.position.y = 0.005; scene.add(glow);

    const key = new THREE.SpotLight("#ffffff", 30, 14, Math.PI / 6, 0.75, 1.5);
    key.position.set(0.5, 5.2, 1.2); key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.bias = -0.0004;
    scene.add(key, key.target);
    const r1 = new THREE.PointLight("#ff6b2c", 40, 9, 1.6); r1.position.set(-2.4, 1.1, -2.6);
    const r2 = new THREE.PointLight("#ff6b2c", 26, 8, 1.6); r2.position.set(2.6, 0.8, -2.2);
    const edge = new THREE.DirectionalLight("#ffffff", 1.4); edge.position.set(-3, 2.5, 3);
    const fill = new THREE.PointLight("#9fb6ff", 5, 8, 2); fill.position.set(3, 1.6, 2.5);
    scene.add(r1, r2, edge, fill, new THREE.HemisphereLight("#c9d4ff", "#0b0b0b", 0.25));
    const c = document.createElement("canvas"); c.width = c.height = 128;
    const g2 = c.getContext("2d")!;
    const rg = g2.createRadialGradient(64, 64, 0, 64, 64, 64);
    rg.addColorStop(0, "rgba(255,107,44,0.55)"); rg.addColorStop(1, "rgba(255,107,44,0)");
    g2.fillStyle = rg; g2.fillRect(0, 0, 128, 128);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), depthWrite: false, transparent: true, opacity: 0.7 }));
    halo.scale.set(5.2, 1.6, 1); halo.position.set(0, 0.55, -2.4); scene.add(halo);

    const resize = () => {
      const w = el.clientWidth, h = el.clientHeight;
      if (!w || !h) return;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    };
    const ro = new ResizeObserver(resize);
    ro.observe(el);
    resize();

    // ---- the car ----
    const uniforms = { uOff: { value: new THREE.Vector3() }, uPart: { value: live.current.selected }, uTime: { value: 0 }, uPaint: { value: new THREE.Color(live.current.paint) }, maskMap: { value: null as THREE.Texture | null } };
    const manager = new THREE.LoadingManager();
    const tl = new THREE.TextureLoader(manager);
    const tex = (n: string, srgb = false) => { const t = tl.load(ASSET + n); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
    const maps = (k: string) => { const orm = tex(k + "_orm.jpg"); return { map: tex(k + "_color.jpg", true), normalMap: tex(k + "_normal.jpg"), aoMap: orm, roughnessMap: orm, metalnessMap: orm, emissiveMap: tex(k + "_emissive.jpg", true) }; };
    const bodyMaps = maps("body"), wheelMaps = maps("wheels");
    uniforms.maskMap.value = tex("body_masks.png");

    const paintable = (m: THREE.MeshPhysicalMaterial) => {
      m.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, uniforms);
        sh.vertexShader = sh.vertexShader
          .replace("#include <common>", "#include <common>\nattribute float aPart; varying float vPart; varying vec3 vObj; uniform vec3 uOff;")
          .replace("#include <begin_vertex>", "#include <begin_vertex>\nvPart = aPart; vObj = position + uOff;");
        sh.fragmentShader = sh.fragmentShader
          .replace("#include <common>", "#include <common>\nvarying float vPart; varying vec3 vObj; uniform float uPart; uniform float uTime; uniform vec3 uPaint; uniform sampler2D maskMap; float paintMask; float glassMask;")
          .replace("#include <map_fragment>", `#include <map_fragment>
            vec2 mk = texture2D(maskMap, vMapUv).rg; paintMask = mk.r; glassMask = mk.g;
            diffuseColor.rgb = mix(diffuseColor.rgb, uPaint, paintMask);
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.004, 0.005, 0.007), glassMask);`)
          .replace("#include <roughnessmap_fragment>", `#include <roughnessmap_fragment>
            roughnessFactor = mix(mix(roughnessFactor, 0.3, paintMask), 0.05, glassMask);`)
          .replace("#include <metalnessmap_fragment>", `#include <metalnessmap_fragment>
            metalnessFactor = mix(mix(metalnessFactor, 0.45, paintMask), 0.0, glassMask);`)
          .replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>
            float pid = vPart;
            if (vPart > 15.5) pid = (abs(vObj.x) > 72.0 && vObj.z > -238.0) ? (vObj.x > 0.0 ? 7.0 : 8.0) : ((vPart > 16.5 || vObj.y < 80.0) ? 12.0 : 13.0);
            float sel = step(0.5, uPart) * (1.0 - step(0.5, abs(pid - uPart))) * paintMask;
            float pulse = 0.6 + 0.4 * sin(uTime * 3.0);
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0, 0.33, 0.08), sel * 0.85);
            totalEmissiveRadiance += vec3(1.0, 0.27, 0.03) * sel * 0.4 * pulse;`);
      };
      return m;
    };

    let car: THREE.Object3D | null = null, body: THREE.Mesh | null = null, centre: Record<number, [number, number]> = {};
    let texturesDone = false, ready = false;
    const maybeReady = () => { if (car && texturesDone && !ready && !disposed) { ready = true; setState("ready"); } };
    manager.onLoad = () => { texturesDone = true; maybeReady(); };
    manager.onError = () => { if (!disposed) setState("failed"); };
    fetchGlb(ASSET + "car.gltf.json")
      .then((glb) => new GLTFLoader().parseAsync(glb, ""))
      .then((gltf) => {
        if (disposed) return;
        car = gltf.scene;
        car.traverse((o) => {
          const mesh = o as THREE.Mesh;
          if (!mesh.isMesh) return;
          mesh.castShadow = mesh.receiveShadow = true;
          const name = (mesh.material as THREE.Material).name;
          if (name === "Body") mesh.material = paintable(new THREE.MeshPhysicalMaterial({ ...bodyMaps, emissive: "#ffffff", roughness: 1, metalness: 1, clearcoat: 1, clearcoatRoughness: 0.05 }));
          else if (name === "Light Covers") mesh.material = new THREE.MeshPhysicalMaterial({ color: "#ffffff", roughness: 0.03, metalness: 0, transparent: true, opacity: 0.2, depthWrite: false, clearcoat: 1 });
          else mesh.material = new THREE.MeshPhysicalMaterial({ ...wheelMaps, emissive: "#ffffff", roughness: 1, metalness: 1 });
        });
        body = car.getObjectByName("BodyPaint") as THREE.Mesh;
        centre = labelParts(body);
        uniforms.uOff.value.copy(body.position);
        const size = new THREE.Box3().setFromObject(car).getSize(new THREE.Vector3());
        car.scale.setScalar(2.9 / Math.max(size.x, size.z));
        car.position.y = 0.04;
        scene.add(car);
        maybeReady();
      })
      .catch(() => { if (!disposed) setState("failed"); });

    // ---- motion and input ----
    let yaw = -0.62, yawVel = 0, pitch = 0.2, idle = true;
    let target: { yaw: number; pitch: number } | null = null;
    let down: { lx: number; ly: number; t: number; moved: number } | null = null;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const ray = new THREE.Raycaster();

    const onDown = (e: PointerEvent) => { if (!ready) return; el.setPointerCapture(e.pointerId); down = { lx: e.clientX, ly: e.clientY, t: performance.now(), moved: 0 }; yawVel = 0; target = null; idle = false; };
    const onMove = (e: PointerEvent) => {
      if (!down) return;
      const dx = e.clientX - down.lx, dy = e.clientY - down.ly;
      down.lx = e.clientX; down.ly = e.clientY; down.moved += Math.abs(dx) + Math.abs(dy);
      const k = (2 * Math.PI) / Math.max(el.clientWidth, 300);
      yaw += dx * k; yawVel = dx * k;
      pitch = Math.min(0.6, Math.max(0.05, pitch + dy * 0.004));
    };
    const onUp = (e: PointerEvent) => {
      if (!down) return;
      const tap = down.moved < 8 && performance.now() - down.t < 450;
      down = null;
      if (!tap || !car || !body) return;
      const r = el.getBoundingClientRect();
      ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
      const hit = ray.intersectObject(car, true)[0];
      if (!hit) return;
      let id = 0;
      if (hit.object === body && hit.face) {
        const lp = body.worldToLocal(hit.point.clone());
        id = resolve(body.geometry.attributes.aPart.getX(hit.face.a), lp.x, lp.y + body.position.y, lp.z);
      }
      if (id > 0) live.current.onPick(id); else live.current.onMiss();
    };
    const onCancel = () => { down = null; };
    el.addEventListener("pointerdown", onDown);
    el.addEventListener("pointermove", onMove);
    el.addEventListener("pointerup", onUp);
    el.addEventListener("pointercancel", onCancel);

    api.current = {
      setPaint: (h) => uniforms.uPaint.value.set(h),
      setPart: (id) => { uniforms.uPart.value = id; },
      turn: (id) => {
        idle = false;
        if (id === MESH.roof) { target = { yaw, pitch: 0.55 }; return; }
        const cc = centre[id];
        if (!cc) return;
        const [x, z] = cc, phi = Math.atan2(x, z);
        let tt = (Math.abs(x) > 60 ? 0.35 * Math.sign(x) : 0.5) - phi;
        while (tt - yaw > Math.PI) tt -= 2 * Math.PI;
        while (tt - yaw < -Math.PI) tt += 2 * Math.PI;
        target = { yaw: tt, pitch: 0.2 };
      },
    };

    let last = performance.now(), elapsed = 0;
    renderer.setAnimationLoop(() => {
      const now = performance.now(), dt = Math.min((now - last) / 1000, 0.05);
      last = now; elapsed += dt;
      if (target) {
        const a = 1 - Math.exp(-dt * 6);
        yaw += (target.yaw - yaw) * a; pitch += (target.pitch - pitch) * a;
        if (Math.abs(target.yaw - yaw) < 0.002 && Math.abs(target.pitch - pitch) < 0.002) target = null;
      } else if (!down) {
        yaw += yawVel; yawVel *= Math.pow(0.04, dt);
        if (idle && !reduce && ready) yaw += dt * 0.25;
      }
      if (car) car.rotation.y = yaw;
      uniforms.uTime.value = reduce ? 0.5 : elapsed;
      // Far enough that the 2.9 m-long car fits across the width at any angle.
      const hf = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(17)) * camera.aspect);
      const d = Math.max(1.75 / Math.tan(hf / 2), 5.4);
      camera.position.set(0, 0.55 + d * Math.sin(pitch), d * Math.cos(pitch));
      camera.lookAt(0, 0.62, 0);
      renderer.render(scene, camera);
    });

    return () => {
      disposed = true;
      api.current = null;
      renderer.setAnimationLoop(null);
      ro.disconnect();
      el.removeEventListener("pointerdown", onDown);
      el.removeEventListener("pointermove", onMove);
      el.removeEventListener("pointerup", onUp);
      el.removeEventListener("pointercancel", onCancel);
      scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.geometry) m.geometry.dispose();
        const mats = m.material ? (Array.isArray(m.material) ? m.material : [m.material]) : [];
        for (const mat of mats) { for (const v of Object.values(mat)) if (v instanceof THREE.Texture) v.dispose(); mat.dispose(); }
      });
      pmrem.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);

  useEffect(() => { api.current?.setPaint(paint); }, [paint]);
  useEffect(() => { api.current?.setPart(selected); }, [selected, state]);
  useEffect(() => { if (turnTo && state === "ready") api.current?.turn(turnTo.mesh); }, [turnTo, state]);

  return (
    <div ref={host} role="img" aria-label={labels.aria} style={{ position: "absolute", inset: 0, touchAction: "none", cursor: "grab" }}>
      <div ref={box} style={{ position: "absolute", inset: 0 }} />
      {state !== "ready" ? (
        <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 12, color: "#a3aab6", fontSize: 14, textAlign: "center", padding: "0 32px" }}>
          {state === "loading" ? <span className="spinner" /> : null}
          <span>{state === "loading" ? labels.loading : labels.no3d}</span>
        </div>
      ) : (
        <div style={{ position: "absolute", bottom: 12, insetInline: 0, display: "flex", justifyContent: "center", pointerEvents: "none" }}>
          <span style={{ fontSize: 13, padding: "6px 12px", borderRadius: 999, background: "rgba(21,24,30,.85)", border: "1px solid #2c313b", color: "#a3aab6" }}>{labels.hint}</span>
        </div>
      )}
    </div>
  );
}
