// Driving in the browser: the car's parts, the camera, dust, sound and the crew's display. The physics is in car.js, the rules in rally.js.
import { T, W, material } from './world.js';
import { ray, floor } from './walk.js';
import { Car, Road, pilot, H } from './car.js';
import { Rally, FREE, STAGED, RUN, DONE, COURSES, show, icon, words } from './rally.js';
import * as A from './sound.js';
const V3 = T.Vector3, Q4 = T.Quaternion, SURF = { deck: 0, gravel: 1, snowpath: 2, grate: 3 };
export const D = { on: false, k: 0, view: 0, auto: false, voice: true, in: { gas: 0, brake: 0, steer: 0, hand: 0 }, look: 0, lookY: 0, shake: 0, car: null, road: null, rally: null, eye: new V3(), yaw: 0, kmh: 0 };
let cars, cur, acc = 0, a0 = null, a1 = null, bad = 0, chase = null, dust, puffs = [], hooks = {}, talk = Promise.resolve(), landed = 0, popT = 0;
const X = new V3(1, 0, 0), Y = new V3(0, 1, 0), Z = new V3(0, 0, 1), q0 = new Q4(), q1 = new Q4(), FLIP = new Q4().setFromAxisAngle(Y, Math.PI);

export function init(h) {
  hooks = h; const R = W.head.rally; D.road = new Road(R); D.car = new Car(ray); cars = R.cars.map(c => ({ o: W.nodes.get(c.node), body: W.nodes.get(c.body), wheels: c.wheels.map(w => W.nodes.get(w)), hand: W.nodes.get(c.hand), tail: W.nodes.get(c.tail), rest: W.nodes.get(c.hand).quaternion.clone(), number: c.number })); cars.forEach(c => { c.p = c.o.position.clone(); c.q = c.o.quaternion.clone(); });
  D.rally = new Rally(D.road, said); D.cars = cars; D.lamps = R.stages.map(s => [...s.lamps, s.go].map(p => W.nodes.get(p))); D.icons = Object.fromEntries(['now', 'next'].map(k => [k, Object.fromEntries(R.cockpit[k].map(p => [p.split('/').pop().slice(2), W.nodes.get(p)]))])); D.cockpit = W.nodes.get(R.cockpit.node);
  const n = 260, g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(n * 12), 3)); g.setAttribute('normal', new T.BufferAttribute(new Float32Array(n * 12).fill(1), 3)); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(n * 8).map((_, i) => [0, 0, 0, 1, 1, 1, 1, 0][i % 8]), 2)); g.setAttribute('kcol', new T.BufferAttribute(new Uint8Array(n * 16), 4, true)); g.setIndex(new T.BufferAttribute(new Uint16Array(n * 6).map((_, i) => [0, 1, 2, 0, 2, 3][i % 6] + Math.floor(i / 6) * 4), 1)); dust = new T.Mesh(g, material('dust')); dust.frustumCulled = false; dust.renderOrder = 7; W.scene.add(dust); dust.visible = false; for (let i = 0; i < n; i++) puffs.push({ t: 1, life: 1, p: new V3(), v: new V3(), s: 0, a: 0, c: [0, 0, 0], r: 0 }); return D;
}
const yawPitch = (yaw, grade) => new Q4().setFromAxisAngle(Y, yaw).multiply(q0.setFromAxisAngle(X, -grade));
/** sits in car k; keeps it where it stands unless a place is given */
export function enter(k = 0) { cur = cars[k]; D.k = k; D.on = true; D.car.place(cur.p.toArray(), cur.q.toArray()); D.road.find(cur.p.x, cur.p.y, cur.p.z, true); D.rally.free(); cur.body.add(D.cockpit); D.cockpit.position.set(0, 0, 0); D.cockpit.quaternion.identity(); D.cockpit.visible = true; settle(); hooks.changed?.(); }
export function leave() { if (!D.on || Math.abs(D.car.speed) > 1.5) return null; D.on = false; D.auto = false; D.rally.free(); D.cockpit.visible = false; A.engine(null); const R = D.car.R, o = D.car.origin(); store(); hooks.changed?.(); return { p: new V3(o[0] + R[0] * 1.75, o[1] + .4, o[2] + R[2] * 1.75), yaw: Math.atan2(R[6], R[8]) }; }
function store() { cur.p.fromArray(D.car.origin()); cur.q.fromArray(D.car.q); }
function settle() { acc = 0; a0 = a1 = null; chase = null; bad = 0; D.car.surface = SURF[at(D.road.s)]; D.car.locked = true; for (let i = 0; i < 50; i++) D.car.step(); D.car.locked = false; snap(); snap(); }
/** puts the car on the road at s */
export function put(s, off = 0) { const a = D.road.at(s, off); D.car.place([a.x, a.y + .06, a.z], yawPitch(a.yaw, a.grade).toArray()); D.road.find(a.x, a.y, a.z, true); settle(); D.rally.aim(); hooks.moved?.(); }
export function toStart(c = D.rally.course) { D.rally.select(c); put(D.rally.box(), 0); }
export function recover() { const s = D.road.s, run = D.rally.phase === RUN; put(Math.min(s, 23985), 0); if (run) D.rally.reset(); }
const at = s => { let m = 'gravel'; for (const [a, k] of W.head.surface) if (s >= a) m = k; return m; };
function snap() { a0 = a1; a1 = { o: D.car.origin(), q: [...D.car.q], hub: [...D.car.hub], turn: [...D.car.turn] }; }

// ---- what the rules tell the crew
function voice(list) { if (!D.voice) return; talk = talk.then(async () => { for (const w of list) await A.say(w); }); }
function said(e, v) {
  if (e === 'count') { A.play('beep', null, .5); } else if (e === 'go') { A.play('beep_go', null, .6); if (D.voice) A.say('c0'); hooks.toast?.('スタート！', COURSES[D.rally.course]); } else if (e === 'false') { A.play('beep_go', null, .6); voice(['v_false']); hooks.toast?.('フライング', '+5 秒'); }
  else if (e === 'ready') { talk = Promise.resolve(); hooks.toast?.(COURSES[D.rally.course], '停止したまま、合図を待ちます'); } else if (e === 'reset') { talk = Promise.resolve(); voice(['v_reset']); hooks.toast?.('コースへ戻しました', '+10 秒'); }
  else if (e === 'note') voice(words(D.road.notes[v])); else if (e === 'split') hooks.split?.(v); else if (e === 'done') { talk = Promise.resolve(); voice([D.rally.record && D.rally.delta ? 'v_best' : 'v_done']); hooks.done?.(v); } else if (e === 'light') D.lamps.forEach((L, i) => L.forEach((o, k) => { o.visible = v >= 0 && i === (D.rally.course === 4 ? 0 : D.rally.course) && (k < 5 ? k <= v && v < 5 : v === 5); })); hooks.event?.(e, v);
}
function display() { const n = D.road.notes, r = D.rally, a = n[r.note], b = n[r.note + 1]; for (const [k, x] of [['now', a], ['next', b]]) { const w = x ? icon(x) : ''; if (D['i' + k] !== w) { const I = D.icons[k]; if (I[D['i' + k]]) I[D['i' + k]].visible = false; if (I[w]) I[w].visible = true; D['i' + k] = w; } } D.noteNow = a; D.noteNext = b; }

// ---- each frame
export function frame(dt) {
  const c = D.car, r = D.road, I = D.in; if (D.auto) { pilot(c, r, .93, D.rally.phase === RUN || D.rally.phase === FREE ? D.rally.to() + 5 : D.rally.phase === STAGED ? D.rally.box() - 9 : -1); if (D.rally.phase === STAGED) { c.throttle = c.brake = 0; c.hand = 1; } } else { c.throttle = I.gas; c.brake = I.brake; c.steer = I.steer; c.hand = I.hand; }
  const o = c.origin(); r.find(o[0], o[1], o[2]); const over = Math.abs(r.off) - r.wide; c.surface = over > .5 ? r.s > 10800 ? 5 : 4 : SURF[at(r.s)]; acc += dt; let n = 0; const air = c.air; while (acc >= H && n < 5) { snap(); c.step(); acc -= H; n++; if (n === 1 || D.rally.phase === RUN) { const q = c.origin(); r.find(q[0], q[1], q[2]); } D.rally.update(H, c.speed); } if (n) { const last = a1; a0 = last; a1 = { o: c.origin(), q: [...c.q], hub: [...c.hub], turn: [...c.turn] }; } if (n === 5) acc = 0;
  if (air > .35 && c.contacts > 1) { A.play('clunk', null, Math.min(1, air * .7)); D.shake = Math.min(1, air); } if (c.hit > 2 && performance.now() > landed) { landed = performance.now() + 250; A.play('crash', null, Math.min(1, c.hit / 9)); D.shake = Math.min(1, c.hit / 8); } D.shake *= Math.exp(-dt * 6);
  // upside down, far off, or falling: back to the road
  const lost = c.R[4] < .25 || r.far > 27 || o[1] < r.at(r.s).y - 14 || D.auto && Math.abs(c.speed) < .4 && c.throttle > .5; bad = lost ? bad + dt : 0; if (bad > (r.far > 60 ? .2 : 1.6)) recover();
  pose(acc / H, dt); display(); D.kmh = Math.abs(c.speed) * 3.6; smoke(dt); A.engine({ rpm: c.rpm, gas: Math.max(0, c.throttle), speed: Math.abs(c.speed), slide: c.contacts ? c.slide : 0, soft: c.surface === 2 || c.surface === 5, hard: c.surface === 0 || c.surface === 3, ground: c.contacts / 4, inside: D.view === 0 }); if (c.cut > .11 && performance.now() > popT) { popT = performance.now() + 900; Math.random() < .55 && A.play('pop', null, .5); }
}
function pose(f, dt) {
  const A0 = a0 || a1, L = (a, b) => a + (b - a) * f; cur.o.position.set(L(A0.o[0], a1.o[0]), L(A0.o[1], a1.o[1]), L(A0.o[2], a1.o[2])); cur.o.quaternion.fromArray(A0.q).slerp(q1.fromArray(a1.q), f); const c = D.car; cur.wheels.forEach((w, i) => { w.position.y = .68 - L(A0.hub[i], a1.hub[i]); w.quaternion.setFromAxisAngle(Y, i < 2 ? c.angle : 0).multiply(q0.setFromAxisAngle(X, L(A0.turn[i], a1.turn[i]) % 6.283185)); if (!(i & 1)) w.quaternion.multiply(FLIP); }); cur.hand.quaternion.copy(cur.rest).multiply(q0.setFromAxisAngle(Z, -c.angle * 6.5)); cur.tail.visible = c.brake > .05 && !c.reverse || c.hand > .5; cur.o.updateMatrixWorld(true); D.P = cur.o.position; view(dt);
}
const m4 = new T.Matrix4(), fw = new V3(), rt = new V3(), up = new V3();
function view(dt) {
  const e = cur.o.matrixWorld.elements, c = D.car; if (D.view === 0) { const E = W.head.rally.eye[0]; D.eye.set(E[0], E[1] + .05, E[2] + .2).applyMatrix4(cur.o.matrixWorld); rt.set(e[0], e[1], e[2]); up.set(e[4], e[5], e[6]); fw.set(e[8], e[9], e[10]); const a = D.look, cy = Math.cos(a), sy = Math.sin(a), f2 = fw.clone().multiplyScalar(cy).addScaledVector(rt, sy); rt.crossVectors(up, f2).normalize(); fw.copy(f2); const p = D.lookY - .04; fw.multiplyScalar(Math.cos(p)).addScaledVector(up, Math.sin(p)).normalize(); up.crossVectors(fw, rt).normalize(); }
  else { const v = Math.hypot(c.v[0], c.v[2]), yaw = v > 3 && c.speed > 0 ? Math.atan2(c.v[0] * .55 + e[8] * v * .45, c.v[2] * .55 + e[10] * v * .45) : Math.atan2(e[8], e[10]); if (chase === null) chase = yaw; let d = yaw - chase; d = Math.atan2(Math.sin(d), Math.cos(d)); chase += d * (1 - Math.exp(-(dt || 1) * 5)); const a = chase + D.look, far = 5.5, g = Math.asin(Math.max(-.6, Math.min(.6, e[9]))); fw.set(Math.sin(a), 0, Math.cos(a)); D.eye.copy(cur.o.position).addScaledVector(fw, -far); D.eye.y += 2.05 - Math.tan(g) * far * .75 + D.lookY * -3; const f = floor(D.eye.x, D.eye.y + 3, D.eye.z, 9); if (f && D.eye.y < f.y + .55) D.eye.y = f.y + .55; fw.copy(cur.o.position).add(rt.set(0, 1.05 + Math.tan(g) * 2.2, 0)).addScaledVector(up.set(Math.sin(a), 0, Math.cos(a)), 2.2).sub(D.eye).normalize(); rt.crossVectors(Y, fw).normalize(); up.crossVectors(fw, rt); }
  if (D.shake > .02) { const k = D.shake * .05; D.eye.addScaledVector(up, (Math.random() - .5) * k).addScaledVector(rt, (Math.random() - .5) * k); } D.yaw = Math.atan2(fw.x, fw.z); D.matrix = m4.set(rt.x, rt.y, rt.z, -rt.dot(D.eye), up.x, up.y, up.z, -up.dot(D.eye), -fw.x, -fw.y, -fw.z, fw.dot(D.eye), 0, 0, 0, 1); D.right = rt; D.up = up;
}
export const fov = tall => (D.view === 0 ? 66 : 58) + Math.min(12, D.kmh * .06) + (tall ? 14 : 0);
let rate = 0; function smoke(dt) {
  const c = D.car, s = c.surface, snow = s === 2 || s === 5, soft = snow || s === 1 || s === 4, v = Math.abs(c.speed), e = cur.o.matrixWorld.elements; rate += soft && c.contacts ? dt * Math.min(70, v * 1.5 + c.slide * 55 * Math.min(1, .3 + v / 6)) : 0; while (rate > 1) { rate--; const i = Math.random() < .8 ? 2 + (Math.random() * 2 | 0) : Math.random() * 2 | 0; if (!c.load[i]) continue; const q = puffs.find(p => p.t >= p.life); if (!q) break; q.p.set((i & 1 ? 1 : -1) * .78, .12, i < 2 ? 1.2 : -1.45).applyMatrix4(cur.o.matrixWorld); q.v.set(c.v[0] * .22 + (Math.random() - .5) * 1.5, .5 + Math.random() * 1.1, c.v[2] * .22 + (Math.random() - .5) * 1.5); q.t = 0; q.life = .9 + Math.random() * 1.3; q.s = .35 + Math.random() * .3; q.g = 1.3 + Math.random() * 1.5 + v * .03; q.a = (snow ? .52 : .66) * Math.min(1, .25 + v / 16 + c.slide * .4); q.c = snow ? [238, 244, 250] : s === 4 ? [128, 112, 84] : [182, 160, 126]; q.r = Math.random() * 6.3; }
  const g = dust.geometry, P = g.attributes.position, K = g.attributes.kcol; let on = 0; dust.position.copy(D.P); dust.updateMatrixWorld(true); puffs.forEach((q, i) => { let a = 0, z = 0; if (q.t < q.life) { q.t += dt; q.p.addScaledVector(q.v, dt); q.v.multiplyScalar(Math.exp(-dt * 1.8)); const f = Math.min(1, q.t / q.life); z = q.s + q.g * Math.sqrt(f); a = q.a * Math.min(1, f * 9) * (1 - f) ** 1.3; on++; } const cs = Math.cos(q.r + q.t * .4) * z, sn = Math.sin(q.r + q.t * .4) * z; for (let k = 0; k < 4; k++) { const x = [-1, -1, 1, 1][k], y = [-1, 1, 1, -1][k], u = (x * cs - y * sn) / 2, w = (x * sn + y * cs) / 2, j = i * 4 + k; P.setXYZ(j, q.p.x - D.P.x + D.right.x * u + D.up.x * w, q.p.y - D.P.y + D.right.y * u + D.up.y * w, q.p.z - D.P.z + D.right.z * u + D.up.z * w); K.array[j * 4] = q.c[0]; K.array[j * 4 + 1] = q.c[1]; K.array[j * 4 + 2] = q.c[2]; K.array[j * 4 + 3] = a * 255; } }); P.needsUpdate = K.needsUpdate = true; dust.visible = on > 0;
}
export function idle(dt) { if (dust?.visible && D.P && D.right) { D.car.speed = 0; D.car.contacts = 0; smoke(dt); } }
export { FREE, STAGED, RUN, DONE, COURSES, show, icon };
