// The mountain in the browser: reads the same Park data and the same shader source as the Unity kit.
// All positions in this file are Unity's (left-handed, metres); only the view transform is mirrored for WebGL.
import * as T from './three.module.min.js';
import CORE from './shader.js';
export { T };
const $m = new T.Matrix4(), $v = new T.Vector3(), $q = new T.Quaternion(), $s = new T.Vector3();
export const W = { nodes: new Map(), mats: {}, uni: {}, casters: [], cull: [], head: null };

// Linear light in all buffers, as in Unity's linear colour space; the last step to the screen turns it into display values.
const ENC = 'vec3 kencode(vec3 c) { return mix(c * 12.92, 1.055 * pow(max(c, vec3(.0031308)), vec3(1. / 2.4)) - .055, step(.0031308, c)); }\n';
const PRE = `precision highp float; precision highp int; precision highp sampler2D; precision highp sampler2DShadow; precision highp samplerCube;
#define float2 vec2
#define float3 vec3
#define float4 vec4
#define lerp mix
#define frac fract
#define saturate(x) clamp(x, 0., 1.)
#define ddx dFdx
#define ddy dFdy
#define tex2D texture
#define KCUBE(d) texture(_Cube, vec3(-(d).x, (d).y, (d).z)).rgb
uniform float KTIME; uniform vec4 KSTATE, KSTATEB; uniform float KFAR; uniform float KSWAY;
uniform sampler2D _Main, _Nrm, _KMacro, _KMacroN; uniform samplerCube _Cube; uniform vec3 KTINT; uniform vec4 KPAR; uniform float KTILE, KGLOW;
`;
const VERT = `
in vec4 kcol; in vec4 inst; uniform vec3 kcam; out vec3 vp; out vec3 vn; out vec2 vu; out vec4 vc; out vec3 vo; out vec3 vs; uniform mat4 kshadow; uniform mat4 kvp;
void main() {
  vec4 q = vec4(position, 1.); vec3 n = normal; vc = kcol; vu = uv; vo = vec3(0.);
#ifdef USE_INSTANCING
  q = instanceMatrix * q; n = mat3(instanceMatrix) * n; vc.rgb *= inst.x;
#endif
#ifdef KSKYDOME
  vp = position * 20000. + kcam; vn = normal; gl_Position = kvp * vec4(position * 20000., 1.); gl_Position.z = gl_Position.w * .99999; return;
#endif
  vo = modelMatrix[3].xyz; n = normalize(mat3(modelMatrix) * n);
#ifdef USE_INSTANCING
  q.xyz -= kcam;
#else
  q.xyz = mat3(modelMatrix) * position + (vo - kcam);            // relative to the eye: no jitter 5 km from the origin
#endif
  vec3 rel = q.xyz; q.xyz += kcam; vp = KMove(q.xyz, n, vc, vu, kcam); rel += vp - q.xyz; vn = n;
#if KIND == 7 || KIND == 22
  vu = sign(vu);
#endif
  vs = (kshadow * vec4(vp + n * .05, 1.)).xyz * .5 + .5; gl_Position = kvp * vec4(rel, 1.);
}`;
const FRAG = `
in vec3 vp; in vec3 vn; in vec2 vu; in vec4 vc; in vec3 vo; in vec3 vs; uniform vec3 kcam; uniform sampler2DShadow kmap; uniform float kshade; out vec4 o;
float shadow() {
  if (kshade < .5 || vs.x < .01 || vs.y < .01 || vs.x > .99 || vs.y > .99 || vs.z > 1.) return 1.;
  float s = 0., e = 1. / 2048.; vec3 p = vs; p.z -= .0005; float a = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5) * 6.2832; vec2 r = vec2(cos(a), sin(a)) * e * 1.3;
  s += texture(kmap, vec3(p.xy + r, p.z)) + texture(kmap, vec3(p.xy - r, p.z)) + texture(kmap, vec3(p.xy + vec2(-r.y, r.x), p.z)) + texture(kmap, vec3(p.xy + vec2(r.y, -r.x), p.z)); s *= .25;
  vec2 b = abs(vs.xy * 2. - 1.); return mix(s, 1., smoothstep(.82, .98, max(b.x, b.y)));
}
void main() {
  KIn i; i.p = vp; i.n = vn; i.cam = kcam; i.uv = vu; i.col = vc; i.obj = vo; i.sh = shadow();
#ifdef KTWO
  if (gl_FrontFacing) i.n = -i.n;   // the view is mirrored
#endif
  vec4 c = KSurface(i);
#ifdef KCUT
  { float w = fwidth(c.a); c.a = (c.a - KCUT) / max(w, .0001) + .5; if (c.a < .5) discard; c.a = 1.; }
#endif
#ifdef KADD
  c.a = 0.;
#endif
#ifdef KBLEND
  c.rgb *= c.a;
#endif
  o = c;
}`;
const DEPTHF = `precision highp float; in vec2 vu; out vec4 o; uniform sampler2D _Main; void main() { o = vec4(1.);
#ifdef KCUT
  if (texture(_Main, vu).a < KCUT) discard;
#endif
}`;
const KIND = 'std terrain massif far leaf sign glow halo flame star beam lake stream fall mist cloud ice core band mirror glass sky snow bird dust'.split(' ');

export async function load(progress) {
  const get = async (u, w) => { const r = await fetch(u); if (!r.ok) throw Error(u + ' ' + r.status); const rd = r.body.getReader(), out = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; out.push(value); n += value.length; progress?.(w, n); } return new Blob(out); };
  const blob = await get('./data/park.bin', 'park'); const raw = await new Response(blob.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const n = new DataView(raw).getUint32(4, true); const head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 8, n))); W.head = head; W.buf = raw; W.base = 8 + n; return head;
}
const arr = (C, o, n) => new C(W.buf, W.base + o, n);
function geometry(m) {
  const g = new T.BufferGeometry(), n = m.count; let pos;
  if (m.quant) { const q = arr(Uint16Array, m.pos, n * 4), l = m.lo, s = m.sc; pos = new Float32Array(n * 3); for (let i = 0; i < n; i++) { pos[i * 3] = q[i * 4] * s[0] + l[0]; pos[i * 3 + 1] = q[i * 4 + 1] * s[1] + l[1]; pos[i * 3 + 2] = q[i * 4 + 2] * s[2] + l[2]; } }
  else pos = arr(Float32Array, m.pos, n * 3);
  g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.setAttribute('normal', new T.BufferAttribute(arr(Int8Array, m.nrm, n * 4), 4, true));
  g.setAttribute('uv', new T.BufferAttribute(m.uv < 0 ? new Float32Array(n * 2) : arr(Float32Array, m.uv, n * 2), 2)); g.setAttribute('kcol', new T.BufferAttribute(m.col < 0 ? new Uint8Array(n * 4).fill(255) : arr(Uint8Array, m.col, n * 4), 4, true)); return g;
}
const subs = m => m.sub.map(s => ({ mat: s.mat, index: arr(m.wide ? Uint32Array : Uint16Array, s.first, s.count) }));
export const meshData = m => { const g = geometry(m); return { pos: g.attributes.position.array, subs: subs(m) }; };

export function textures(list, base, aniso, progress) {
  const L = new T.TextureLoader(), out = {}; let k = 0;
  return Promise.all(Object.entries(list).map(([n, f]) => new Promise((ok, no) => L.load(base + f, t => { t.wrapS = t.wrapT = /macro|signs|rally|trees|leaf/.test(n) ? T.ClampToEdgeWrapping : T.RepeatWrapping; t.anisotropy = aniso; t.colorSpace = /_n$|detail|cloud|ice$|fall|canvas_|water/.test(n) ? T.NoColorSpace : T.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; out[n] = t; progress?.('tex', ++k); ok(); }, undefined, no)))).then(() => out);
}
/** a drawing on the front of a node: w by h metres. Returns the function that draws it again. */
export function poster(nodes, w, h, paint) {
  const c = document.createElement('canvas'); c.width = Math.round(w * 400); c.height = Math.round(h * 400); const t = new T.CanvasTexture(c), like = W.tex.signs; t.colorSpace = like.colorSpace; t.flipY = like.flipY; t.anisotropy = like.anisotropy;
  const s = material('sign'), m = new T.RawShaderMaterial({ glslVersion: T.GLSL3, vertexShader: s.vertexShader, fragmentShader: s.fragmentShader, uniforms: { ...s.uniforms, _Main: { value: t } }, side: s.side }), g = new T.BufferGeometry(), x = w / 2, y = h / 2, v = like.flipY ? 1 : 0, f = (a, n, k) => new T.BufferAttribute(new a(n), k);
  g.setAttribute('position', f(Float32Array, [-x, -y, 0, -x, y, 0, x, y, 0, x, -y, 0], 3)); g.setAttribute('normal', f(Float32Array, [0, 0, -1, 0, 0, -1, 0, 0, -1, 0, 0, -1], 3)); g.setAttribute('uv', f(Float32Array, [0, 1 - v, 0, v, 1, v, 1, 1 - v], 2)); g.setAttribute('kcol', new T.BufferAttribute(new Uint8Array(16).fill(255), 4, true)); g.setIndex([0, 1, 2, 0, 2, 3]);
  for (const n of nodes) { const o = new T.Mesh(g, m); o.position.z = -.012; W.nodes.get(n).add(o); o.updateWorldMatrix(true, false); } return () => { paint(c.getContext('2d'), c.width, c.height); t.needsUpdate = true; };
}
export function material(name, local, inst) {
  const key = name + (local ? '@' : '') + (inst ? '#' : ''); if (W.mats[key]) return W.mats[key]; const d = W.head.mats[name]; if (!d) throw Error('material ' + name); const def = [`#define KIND ${d.wind === 2 ? 100 : KIND.indexOf(d.kind)}`]; const U = W.uni;
  if (local) def.push('#define KLOCAL'); if (inst) def.push('#define USE_INSTANCING'); if (d.tex) def.push('#define KTEX'); if (d.nrm) def.push('#define KNRM'); if (d.tex === 'metal') def.push('#define KPLAIN'); if (d.two && !d.blend) def.push('#define KTWO'); if (d.cut) def.push(`#define KCUT ${d.cut.toFixed(3)}`); if (d.blend === 'add') def.push('#define KADD'); if (d.blend === 'alpha') def.push('#define KBLEND'); if (d.kind === 'sky') def.push('#define KSKYDOME');
  const lin = new T.Color().setRGB(...d.tint, T.SRGBColorSpace); const m = new T.RawShaderMaterial({ glslVersion: T.GLSL3, vertexShader: def.join('\n') + '\n' + PRE + 'in vec3 position, normal; in vec2 uv; uniform mat4 modelMatrix;\n#ifdef USE_INSTANCING\nin mat4 instanceMatrix;\n#endif\n#define KVERTEX\n' + CORE.replace(/\bdFd[xy]\(/g, '(').replace(/ddx\(|ddy\(/g, '(') + VERT, fragmentShader: def.join('\n') + '\n' + PRE + CORE + FRAG,
    uniforms: { ...U, _Main: { value: d.tex ? W.tex[d.tex] : null }, _Nrm: { value: d.nrm ? W.tex[d.nrm] : null }, KTINT: { value: new T.Vector3(lin.r, lin.g, lin.b) }, KPAR: { value: new T.Vector4(d.rough, d.metal, d.bump, d.wind === 2 || d.glow && d.kind === 'std' ? d.glow : 0) }, KTILE: { value: d.tile }, KGLOW: { value: d.glow } },
    side: d.two ? T.DoubleSide : T.BackSide, transparent: !!d.blend, depthWrite: !d.blend });   // BackSide: the mirrored view turns the winding round
  if (d.blend) { m.blending = T.CustomBlending; m.blendSrc = T.OneFactor; m.blendDst = d.blend === 'add' ? T.OneFactor : T.OneMinusSrcAlphaFactor; }
  if (d.kind === 'sign') { m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -4; }
  if (d.kind === 'sky') { m.side = T.DoubleSide; m.depthWrite = false; }
  m.name = name; m.userData = d; return W.mats[key] = m;
}
const depthMats = {}; function depthMat(d, inst) {
  const k = (d.cut ? d.tex : '') + (inst ? '#' : ''), I = inst ? '#define USE_INSTANCING\n' : ''; return depthMats[k] ||= new T.RawShaderMaterial({ glslVersion: T.GLSL3, side: T.DoubleSide, colorWrite: true, uniforms: { kvp: W.uni.kshadow, _Main: { value: d.cut ? W.tex[d.tex] : null } }, vertexShader: I + 'precision highp float; in vec3 position; in vec2 uv; uniform mat4 modelMatrix, kvp;\n#ifdef USE_INSTANCING\nin mat4 instanceMatrix;\n#endif\nout vec2 vu; void main() { vu = uv; vec4 q = vec4(position, 1.);\n#ifdef USE_INSTANCING\nq = instanceMatrix * q;\n#endif\ngl_Position = kvp * modelMatrix * q; }', fragmentShader: (d.cut ? `#define KCUT ${d.cut.toFixed(3)}\n` : '') + DEPTHF });
}
export function setup(renderer) {
  const depth = new T.DepthTexture(2048, 2048, T.UnsignedIntType); depth.compareFunction = T.LessEqualCompare; depth.magFilter = depth.minFilter = T.LinearFilter;
  W.shadow = new T.WebGLRenderTarget(2048, 2048, { depthTexture: depth, generateMipmaps: false }); W.renderer = renderer;
  W.uni = { KTIME: { value: 0 }, KSTATE: { value: new T.Vector4(0, 0, 0, .5) }, KSTATEB: { value: new T.Vector4(.75, .25, 0, 0) }, KFAR: { value: 1 }, KSWAY: { value: 1 }, _KMacro: { value: W.tex.macro }, _KMacroN: { value: W.tex.macro_n }, _Cube: { value: null }, kcam: { value: new T.Vector3() }, kshadow: { value: new T.Matrix4() }, kvp: { value: new T.Matrix4() }, kmap: { value: depth }, kshade: { value: 1 } };
  W.uni._Cube.value = new T.WebGLCubeRenderTarget(1).texture;
}
export function build() {
  const h = W.head, scene = W.scene = new T.Scene(), geo = {}; scene.matrixAutoUpdate = false; const G = m => { if (!geo[m]) { const d = W.meshes[m]; const g = geometry(d); g.computeBoundingSphere(); geo[m] = subs(d).map(s => { const q = new T.BufferGeometry(); for (const k in g.attributes) q.setAttribute(k, g.attributes[k]); q.setIndex(new T.BufferAttribute(s.index, 1)); q.boundingSphere = g.boundingSphere; return { mat: s.mat, g: q }; }); } return geo[m]; };
  W.meshes = Object.fromEntries(h.meshes.map(m => [m.name, m])); W.G = G; W.list = [];
  h.nodes.forEach((n, i) => {
    const o = new T.Object3D(); o.name = n.name; o.position.fromArray(n.pos); o.quaternion.fromArray(n.rot); o.scale.fromArray(n.scale); const p = n.parent < 0 ? scene : W.list[n.parent]; p.add(o); W.list.push(o); const path = (n.parent < 0 ? '' : h.nodes[n.parent].path + '/') + n.name; n.path = path; W.nodes.set(path, o); o.visible = !n.off; o.userData = n; n.local = n.local || (n.parent >= 0 && h.nodes[n.parent].local);
    if (n.mesh) for (const s of G(n.mesh)) { if (s.mat === 'none') continue; const m = new T.Mesh(s.g, material(s.mat, n.local)); m.name = n.name; m.frustumCulled = !/^(halo|snowfall|bird)$/.test(s.mat); m.renderOrder = { cloudsea: 1, lake: 2, stream: 3, fall: 4, mist: 6, steam: 6, snowfall: 12, window: 5, core: 7, band: 8, beam: 9, halo: 10 }[s.mat] || 0; o.add(m); if (n.shadow && !W.head.mats[s.mat].blend && !/^(massif|far|lake|glow)$/.test(s.mat)) W.casters.push(m); if (n.lod) W.cull.push([m, n.lod]); }
  });
  scene.updateMatrixWorld(true); scene.matrixWorldAutoUpdate = false; const sky = W.sky = new T.Mesh(new T.IcosahedronGeometry(1, 5), material('sky')); sky.geometry.setAttribute('kcol', new T.BufferAttribute(new Uint8Array(sky.geometry.attributes.position.count * 4).fill(255), 4, true)); sky.frustumCulled = false; sky.renderOrder = -10; scene.add(sky); W.cull.forEach(c => { const m = c[0]; c[2] = m.geometry.boundingSphere.center.clone().applyMatrix4(m.matrixWorld); c[3] = m.geometry.boundingSphere.radius; });
  instances(); return scene;
}
// ---- planting: one instanced mesh per model, refilled with the chunks around the walker
const REC = 36; function record(o, k, m) {   // -> affine matrix, column major
  const f = W.rf, a = W.ri, i = (o + k * REC) / 4, j = i * 2; $v.set(f[i], f[i + 1], f[i + 2]); $q.set(a[j + 6] / 32767, a[j + 7] / 32767, a[j + 8] / 32767, a[j + 9] / 32767).normalize(); $s.set(f[i + 5], f[i + 6], f[i + 7]); $m.compose($v, $q, $s); const sh = a[j + 17] / 8192; if (sh) $m.elements[9] += sh * $s.z; $m.toArray(m.a, m.n * 16); m.t[m.n * 4] = W.rb[(o + k * REC) + 33] / 200; m.n++;
}
function instances() {
  const h = W.head, off = W.base, big = new Uint8Array(W.buf, off).slice(); W.rf = new Float32Array(big.buffer); W.ri = new Int16Array(big.buffer); W.rb = big; const near = h.inst[0], far = h.inst[1]; W.near = near; near.chunks.forEach(c => { let x = 0, y = 0, z = 0; for (let k = 0; k < c.count; k++) { const i = (near.at + (c.first + k) * REC) / 4; x += W.rf[i]; y += W.rf[i + 1]; z += W.rf[i + 2]; } c.c = new T.Vector3(x / c.count, y / c.count, z / c.count); });
  const make = (name, max) => { const parts = W.G('lib/' + name).map(s => { const g = new T.BufferGeometry(); for (const k in s.g.attributes) g.setAttribute(k, s.g.attributes[k]); g.setIndex(s.g.index); const m = new T.InstancedMesh(g, material(s.mat, false, true), max); m.frustumCulled = false; m.count = 0; W.scene.add(m); return m; }); const a = new Float32Array(max * 16), t = new Float32Array(max * 4), ia = new T.InstancedBufferAttribute(a, 16), it = new T.InstancedBufferAttribute(t, 4); for (const p of parts) { p.instanceMatrix = ia; p.geometry.setAttribute('inst', it); if (!/card|grass/.test(name)) W.casters.push(p); } return { name, parts, a, t, ia, it, n: 0, max }; };
  W.kit = h.protos.map(p => make(p, p.startsWith('card') ? 26000 : p.startsWith('grass') ? 7000 : /^(rail|bar|arrow|bale|tyres|cone)/.test(p) ? 900 : 1600));
  // forest beyond the trail and the trail's own trees seen from afar: static cards
  for (let k = 0; k < far.count; k++) { const p = W.kit[W.rb[far.at + k * REC + 32]]; if (p.n < p.max) record(far.at, k, p); } W.kit.forEach(p => { p.base = p.n; });
}
const R = { tree: 95, card: 1500, grass: 58, rock: 210, bush: 120, rail: 260, post: 420, stage: 420 };
export function plant(c, q = 1) {
  const h = W.head, near = W.near; W.kit.forEach(p => { p.n = p.base; }); const K = near.chunks; const lod = {};
  for (const ch of K) { const d = ch.c.distanceTo(c); if (d > 1560) continue; for (let k = 0; k < ch.count; k++) { const o = near.at + (ch.first + k) * REC, id = W.rb[o + 32], nm = h.protos[id], i = o / 4, dd = Math.hypot(W.rf[i] - c.x, W.rf[i + 1] - c.y, W.rf[i + 2] - c.z); const g = nm.slice(0, 4); let r = g === 'gras' ? R.grass * q : g === 'rock' ? R.rock : g === 'bush' ? R.bush * q : g === 'rail' ? R.rail : g === 'post' || g === 'penn' ? R.post : /^(bar_|arro|bale|tyre|cone)/.test(g) ? R.stage : R.tree * q;
      if (dd < r) { const p = W.kit[id]; if (p.n < p.max) record(near.at, ch.first + k, p); } else if (r === R.tree * q && dd < R.card) { const p = W.kit[lod[nm] ??= h.protos.indexOf('card_' + nm)]; if (p.n < p.max) record(near.at, ch.first + k, p); } } }
  for (const p of W.kit) { p.ia.needsUpdate = p.it.needsUpdate = true; for (const m of p.parts) { m.count = p.n; m.visible = p.n > 0; } }
}
// ---- frame
const cam = new T.PerspectiveCamera(), flip = new T.Matrix4().makeScale(1, 1, -1), sun = new T.Vector3(), ident = new T.Matrix4();
export function shadowPass(c) {
  const h = W.head, r = W.renderer; sun.fromArray(h.sun); const S = 62, fw = sun.clone().negate(), rt = new T.Vector3().crossVectors(new T.Vector3(0, 1, 0), fw).normalize(), up = new T.Vector3().crossVectors(fw, rt); const tx = 2 * S / 2048, a = Math.round(c.dot(rt) / tx) * tx, b = Math.round(c.dot(up) / tx) * tx, d = c.dot(fw), D = 230;
  W.uni.kshadow.value.set(rt.x / S, rt.y / S, rt.z / S, -a / S, up.x / S, up.y / S, up.z / S, -b / S, fw.x / D, fw.y / D, fw.z / D, -d / D, 0, 0, 0, 1); const hid = [], sw = []; const vis = new Set(W.casters);
  W.scene.traverse(o => { if (o.isMesh && !vis.has(o)) { if (o.visible) { hid.push(o); o.visible = false; } } }); const bs = new T.Vector3(); for (const m of W.casters) { if (!m.visible) continue; if (!m.isInstancedMesh) { bs.copy(m.geometry.boundingSphere.center).applyMatrix4(m.matrixWorld); if (bs.distanceTo(c) > S * 2.2 + m.geometry.boundingSphere.radius) { hid.push(m); m.visible = false; continue; } } sw.push([m, m.material, m.frustumCulled]); m.material = depthMat(m.material.userData, m.isInstancedMesh); m.frustumCulled = false; }
  r.setRenderTarget(W.shadow); r.setClearColor(0, 1); r.clear(); r.render(W.scene, cam); r.setRenderTarget(null); hid.forEach(o => { o.visible = true; }); sw.forEach(([m, k, f]) => { m.material = k; m.frustumCulled = f; });
}
function pass(near, far, view, aspect, fov) { cam.fov = fov; cam.aspect = aspect; cam.near = near; cam.far = far; cam.updateProjectionMatrix(); cam.matrixAutoUpdate = cam.matrixWorldAutoUpdate = false; cam.matrixWorldInverse.copy(view); cam.matrixWorld.copy(view).invert(); const rv = view.clone(); rv.elements[12] = rv.elements[13] = rv.elements[14] = 0; W.uni.kvp.value.multiplyMatrices(cam.projectionMatrix, rv); W.renderer.render(W.scene, cam); }
export function viewMatrix(p, yaw, pitch) { const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch); const f = new T.Vector3(sy * cp, sp, cy * cp), r = new T.Vector3(cy, 0, -sy), u = new T.Vector3().crossVectors(f, r); return new T.Matrix4().set(r.x, r.y, r.z, -r.dot(p), u.x, u.y, u.z, -u.dot(p), -f.x, -f.y, -f.z, f.dot(p), 0, 0, 0, 1); }
const size = new T.Vector2(), show = new T.Mesh(new T.BufferGeometry().setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)), new T.RawShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: { t: { value: null } }, vertexShader: 'in vec3 position; void main() { gl_Position = vec4(position, 1.); }', fragmentShader: 'precision highp float; uniform highp sampler2D t; out vec4 o; ' + ENC + 'void main() { o = vec4(kencode(texelFetch(t, ivec2(gl_FragCoord.xy), 0).rgb), 1.); }' })); show.frustumCulled = false;
export function render(p, view, aspect, fov, reach = 90000) {
  const r = W.renderer; r.autoClear = false; W.uni.kcam.value.copy(p); for (const [m, l, c, rad] of W.cull) m.visible = c.distanceTo(p) < l + rad; r.getDrawingBufferSize(size); if (!W.screen || W.screen.width !== size.x || W.screen.height !== size.y) { W.screen?.dispose(); W.screen = new T.WebGLRenderTarget(size.x, size.y, { samples: 4, colorSpace: T.SRGBColorSpace, minFilter: T.NearestFilter, magFilter: T.NearestFilter }); }
  r.setRenderTarget(W.screen); r.clear(); W.sky.visible = true; pass(38, reach, view, aspect, fov); r.clearDepth(); const far = [W.sky, ...W.kit.filter(k => k.name.startsWith('card')).flatMap(k => k.parts)].filter(o => o.visible); far.forEach(o => { o.visible = false; }); pass(.06, 40, view, aspect, fov); far.forEach(o => { o.visible = true; }); r.setRenderTarget(null); show.material.uniforms.t.value = W.screen.texture; r.render(show, cam);
}
// environment for the lake, windows and mirrors, taken once above the pier
export function bake(p, size = 512) {
  const rt = new T.WebGLCubeRenderTarget(size, { generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, type: T.HalfFloatType }), r = W.renderer, F = [[1, 0, 0, 0, -1, 0], [-1, 0, 0, 0, -1, 0], [0, 1, 0, 0, 0, 1], [0, -1, 0, 0, 0, -1], [0, 0, 1, 0, -1, 0], [0, 0, -1, 0, -1, 0]];
  const hide = ['Water', 'Trail', 'CP00'].map(k => W.nodes.get(k)); hide.forEach(o => { o.visible = false; }); W.uni.kshade.value = 0; W.uni.kcam.value.copy(p); r.autoClear = false; 
  F.forEach((q, i) => { const s = new T.Vector3(q[0], q[1], q[2]).cross(new T.Vector3(q[3], q[4], q[5])), f = new T.Vector3(-q[0], q[1], q[2]), u = new T.Vector3(-q[3], q[4], q[5]); s.x *= -1; const v = new T.Matrix4().set(s.x, s.y, s.z, -s.dot(p), u.x, u.y, u.z, -u.dot(p), -f.x, -f.y, -f.z, f.dot(p), 0, 0, 0, 1); r.setRenderTarget(rt, i); r.clear(); pass(4, 90000, v, 1, 90); }); r.setRenderTarget(null); hide.forEach(o => { o.visible = true; }); W.uni.kshade.value = 1; W.uni._Cube.value = rt.texture;
}
