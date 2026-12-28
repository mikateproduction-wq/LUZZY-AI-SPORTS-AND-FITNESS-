/** Lecteur 3D LUZZY : un personnage, un clip en boucle. Tout est embarqué, aucun accès réseau. */
import {
  AmbientLight, BufferAttribute, BufferGeometry, Bone, CircleGeometry, Color, DirectionalLight, DoubleSide, Group, HemisphereLight, Matrix4, Mesh,
  MeshStandardMaterial, PCFShadowMap, PerspectiveCamera, Quaternion, Scene, ShadowMaterial, Skeleton, SkinnedMesh, SRGBColorSpace, Vector3, WebGLRenderer,
} from 'three';
import { inflateSync } from 'fflate';

const send = (m) => {
  const s = JSON.stringify(m);
  if (window.ReactNativeWebView) window.ReactNativeWebView.postMessage(s);
  else if (window.parent !== window) window.parent.postMessage(s, '*');
};
const fail = (e) => send({ type: 'error', message: String((e && e.message) || e).slice(0, 200) });
window.addEventListener('error', (e) => fail(e.message));

const TYPES = { i1: Int8Array, u1: Uint8Array, i2: Int16Array, u2: Uint16Array, i4: Int32Array, f4: Float32Array };
function unpack(b64) {
  const bin = atob(b64); const raw = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i += 1) raw[i] = bin.charCodeAt(i);
  const u8 = inflateSync(raw); const buf = u8.buffer.slice(u8.byteOffset, u8.byteOffset + u8.byteLength);
  const n = new DataView(buf).getUint32(0, true); const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))); const base = 4 + n; const t = {};
  for (const [k, ty, off, len] of head.t) t[k] = new TYPES[ty](buf, base + off, len);
  return { head, t };
}

const canvas = document.getElementById('c');
const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'low-power' });
renderer.outputColorSpace = SRGBColorSpace; renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFShadowMap;
const scene = new Scene(); const camera = new PerspectiveCamera(30, 1, 0.1, 40);
const world = new Group(); world.rotation.x = -Math.PI / 2; scene.add(world); // Blender : Z vers le haut
scene.add(new HemisphereLight(0xffffff, 0x9aa3b5, 1.55), new AmbientLight(0xffffff, 0.25));
const key = new DirectionalLight(0xffffff, 2.3); key.position.set(2.2, 4.2, 2.6); key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 5; key.shadow.bias = -0.0006; key.shadow.normalBias = 0.02;
Object.assign(key.shadow.camera, { left: -2.2, right: 2.2, top: 2.2, bottom: -2.2, near: 0.5, far: 11 });
const rim = new DirectionalLight(0xbfd2ff, 1.0); rim.position.set(-2.5, 2.6, -2.8); scene.add(key, key.target, rim);
const ground = new Mesh(new CircleGeometry(6, 48), new ShadowMaterial({ opacity: 0.22 })); ground.rotation.x = -Math.PI / 2; ground.position.y = 0.0005; ground.receiveShadow = true; scene.add(ground);

const material = ([c, r]) => new MeshStandardMaterial({ color: new Color().setRGB(c[0], c[1], c[2]), roughness: r, metalness: 0 });
const bodies = {}; let clip = null; let who = 'homme'; let time = 0; let props = [];

function addBody(name, b64) {
  const { head, t } = unpack(b64); const n = t.p.length / 3; const pos = new Float32Array(n * 3);
  for (let i = 0; i < n * 3; i += 1) pos[i] = head.lo[i % 3] + (t.p[i] / 65535) * (head.hi[i % 3] - head.lo[i % 3]);
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(pos, 3)); g.setAttribute('normal', new BufferAttribute(t.n, 3, true)); g.setAttribute('skinIndex', new BufferAttribute(t.s, 4)); g.setAttribute('skinWeight', new BufferAttribute(t.w, 4, true)); g.setIndex(new BufferAttribute(t.i, 1));
  const bones = head.bones.map(([x, , bx, by, bz]) => { const b = new Bone(); b.name = x; b.userData.h = new Vector3(bx, by, bz); return b; });
  head.bones.forEach(([, p], i) => { const b = bones[i]; if (p < 0) b.position.copy(b.userData.h); else { b.position.copy(b.userData.h).sub(bones[p].userData.h); bones[p].add(b); } });
  const used = head.groups.map(([m]) => m); head.groups.forEach(([, s, c], i) => g.addGroup(s, c, i));
  const mesh = new SkinnedMesh(g, used.map((m) => material(head.mats[m]))); mesh.add(bones[0]);
  mesh.bind(new Skeleton(bones, bones.map((b) => new Matrix4().makeTranslation(-b.userData.h.x, -b.userData.h.y, -b.userData.h.z))), new Matrix4());
  mesh.frustumCulled = false; mesh.castShadow = true; mesh.receiveShadow = true; mesh.visible = false; world.add(mesh); bodies[name] = { mesh, bones, pelvis: bones.findIndex((b) => b.name === 'pelvis'), root: bones[0].userData.h };
}

function setClip(b64) {
  const { head, t } = unpack(b64); const tracks = {};
  for (const w of Object.keys(head.who)) {
    const { mv, frames: N, dur } = head.who[w]; const q = new Int16Array(mv.length * 4 * N); const d = t[`${w}.dq`];
    for (let k = 0; k < mv.length * 4; k += 1) { let v = 0; for (let f = 0; f < N; f += 1) { v = ((v + d[k * N + f]) << 16) >> 16; q[(f * mv.length + (k >> 2)) * 4 + (k & 3)] = v; } }
    tracks[w] = { mv, N, dur, q, q0: t[`${w}.q0`], p: t[`${w}.p`], lo: head.who[w].lo, hi: head.who[w].hi, props: head.who[w].props.map((p, j) => ({ ...p, v: t[`${w}.v${j}`], i: t[`${w}.i${j}`], m: t[`${w}.m${j}`] })) };
  }
  clip = { ...head, tracks }; time = 0; yaw = 0; show(who);
}

function show(name) {
  who = name; for (const k of Object.keys(bodies)) bodies[k].mesh.visible = k === name;
  props.forEach((p) => { world.remove(p.mesh); p.mesh.geometry.dispose(); p.mesh.material.forEach((m) => m.dispose()); }); props = [];
  if (!clip || !bodies[name] || !clip.tracks[name]) return;
  const tr = clip.tracks[name]; time %= tr.dur; const b = bodies[name]; for (let i = 0; i < b.bones.length; i += 1) b.bones[i].quaternion.fromArray(tr.q0, i * 4).normalize();
  for (const p of tr.props) {
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(p.v, 3)); g.setIndex(new BufferAttribute(p.i, 1)); const flat = g.toNonIndexed(); g.dispose(); flat.computeVertexNormals();
    p.groups.forEach(([m, s, c]) => flat.addGroup(s, c, m)); const mats = p.col.map(material); if (p.kind === 'mur' || p.kind === 'cadre') mats.forEach((m) => { m.transparent = true; m.opacity = 0.45; m.side = DoubleSide; });
    const mesh = new Mesh(flat, mats); mesh.castShadow = p.kind !== 'mur' && p.kind !== 'tapis'; mesh.receiveShadow = true; mesh.matrixAutoUpdate = false; if (!p.dyn) mesh.updateMatrix(); mesh.frustumCulled = false; world.add(mesh); props.push({ mesh, m: p.m });
  }
  frame();
}

// Caméra : cadrée une fois pour tout le mouvement, puis tournée au doigt.
let yaw = 0; let dist = 4; const target = new Vector3();
function frame() {
  const { lo, hi } = clip.tracks[who]; target.set((lo[0] + hi[0]) / 2, (Math.max(0, lo[2]) + hi[2]) / 2, -(lo[1] + hi[1]) / 2);
  const w = Math.hypot(hi[0] - lo[0], hi[1] - lo[1]); const h = hi[2] - Math.min(0, lo[2]); const tan = Math.tan((camera.fov * Math.PI) / 360); const az = (clip.view * Math.PI) / 180;
  const ww = Math.abs(hi[0] - lo[0]) * Math.abs(Math.cos(az)) + Math.abs(hi[1] - lo[1]) * Math.abs(Math.sin(az)); dist = Math.max((h * 1.22) / 2 / tan, (Math.max(ww, w * 0.8) * 1.14) / 2 / tan / camera.aspect) + w * 0.25;
  key.target.position.copy(target).setY(0); key.position.set(target.x + 2.2, 4.2, target.z + 2.6);
}
function resize() { const w = window.innerWidth; const h = window.innerHeight; if (!w || !h) return; renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); if (clip) frame(); }
window.addEventListener('resize', resize);

let drag = null;
canvas.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, yaw }; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener('pointermove', (e) => { if (drag) yaw = drag.yaw - ((e.clientX - drag.x) / window.innerWidth) * Math.PI * 1.6; });
['pointerup', 'pointercancel'].forEach((n) => canvas.addEventListener(n, () => { drag = null; }));

const qa = new Quaternion(); const qb = new Quaternion();
function pose() {
  const tr = clip.tracks[who]; const b = bodies[who]; const { N } = tr; const x = (time / tr.dur) * N; const f = Math.floor(x) % N; const g = (f + 1) % N; const u = x - Math.floor(x); const n = tr.mv.length;
  for (let k = 0; k < n; k += 1) { qa.fromArray(tr.q, (f * n + k) * 4).normalize(); qb.fromArray(tr.q, (g * n + k) * 4).normalize(); b.bones[tr.mv[k]].quaternion.copy(qa.slerp(qb, u)); }
  const p = b.bones[b.pelvis].position; const l = (i) => (tr.p[f * 3 + i] * (1 - u) + tr.p[g * 3 + i] * u) / 10000; p.set(l(0) - b.root.x, l(1) - b.root.y, l(2) - b.root.z);
  for (const q of props) if (q.m) { q.mesh.matrix.fromArray(q.m, (u < 0.5 ? f : g) * 16); q.mesh.matrixWorldNeedsUpdate = true; }
  const az = (clip.view * Math.PI) / 180 + yaw; const el = (clip.elev * Math.PI) / 180;
  camera.position.set(target.x + Math.sin(az) * Math.cos(el) * dist, target.y + Math.sin(el) * dist, target.z + Math.cos(az) * Math.cos(el) * dist); camera.lookAt(target);
}

let last = 0; let playing = true; let still = false; let first = true;
function loop(now) {
  requestAnimationFrame(loop); const dt = Math.min(0.1, (now - last) / 1000); last = now; if (!clip || !bodies[who] || !clip.tracks[who]) return;
  if (playing && !still) time = (time + dt) % clip.tracks[who].dur;
  pose(); renderer.render(scene, camera); if (first) { first = false; send({ type: 'ready', duration: clip.tracks[who].dur }); }
}
canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); fail('webgl context lost'); });

window.luzzy = {
  body: (n, d) => { try { addBody(n, d); if (n === who) show(n); } catch (e) { fail(e); } },
  clip: (d) => { try { setClip(d); } catch (e) { fail(e); } },
  who: (n) => { try { show(n); } catch (e) { fail(e); } },
  play: (v) => { playing = v; }, seek: (t) => { playing = false; time = t; },
  still: (v, t) => { still = v; if (v) time = t || 0; },
};
window.addEventListener('message', (e) => { const m = e.data; if (m && typeof m === 'object' && typeof m.luzzy === 'string' && window.luzzy[m.luzzy]) window.luzzy[m.luzzy](...(m.args || [])); });
resize(); requestAnimationFrame(loop); send({ type: 'boot' });
