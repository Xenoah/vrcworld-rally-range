// The nine exhibits, the signal relay and the settings desk. The rules are the ones of the UdonSharp scripts:
// every dial is one whole number, everything visible is computed from the dials and the shared clock.
import { T, W } from './world.js';
export const RELAY_STEP = .8, RELAY_ON = 2.4, RESEND = 15, LAST = 8.8;
export const S = { v: {}, sent: -1e6, replied: -1e6, serial: 0, arrive: -1e6, wind: { from: 0, speed: 6, ok: false }, aligned: {}, power: 0, lit: 0, seen: 0, relay: 0 };
const N = p => { const o = W.nodes.get(p); if (!o) throw Error('node ' + p); return o; }, base = new Map(), sm = {}, q1 = new T.Quaternion(), ax = new T.Vector3();
const show = (o, on) => { if (o.visible !== !!on) o.visible = !!on; };
const rest = o => { let b = base.get(o); if (!b) base.set(o, b = { p: o.position.clone(), q: o.quaternion.clone() }); return b; };
const spin = (o, x, y, z, deg) => { const b = rest(o); o.quaternion.copy(b.q).multiply(q1.setFromAxisAngle(ax.set(x, y, z), deg * Math.PI / 180)); o.updateMatrixWorld(true); };
const shift = (o, x, y, z) => { const b = rest(o); ax.set(x, y, z).applyQuaternion(b.q); o.position.copy(b.p).add(ax); o.updateMatrixWorld(true); };
const ease = (k, to, dt, r) => { const a = sm[k] ?? to; return sm[k] = a + (to - a) * (1 - Math.exp(-dt * r)); };
const needle = (o, f) => spin(o, 0, 0, 1, -240 * Math.min(1.04, Math.max(-.02, f)));
const rnd = n => { let x = Math.imul(n | 0, 0x27d4eb2d) ^ 0x165667b1; x = Math.imul(x ^ (x >>> 15), 0x2c1b3c6d); x = Math.imul(x ^ (x >>> 12), 0x297a2d39); return ((x ^ (x >>> 15)) >>> 0) / 4294967296; };
const yawOf = o => { const e = o.matrixWorld.elements; return Math.atan2(e[8], e[10]) * 180 / Math.PI; }, wrap = a => ((a + 180) % 360 + 360) % 360 - 180;
let w, fx = () => {}, clock = 0; const hint = t => { S.hint = t; S.hintEnd = clock + 3; return false; };
export function start(onSound) {
  w = W.head.wire; fx = onSound; for (const k in w.dials) if (!(k in S.v)) S.v[k] = w.dials[k].start;
}
export function resumeText(cp) { w.resume.plates.forEach((p, i) => show(N(p), i === cp)); show(N(w.resume.lamp), cp > 0); }
export function step(id, delta) { const d = w.dials[id]; let v = S.v[id] + delta; if (d.hi - d.lo === 1 && delta === 1 && /cover|kettle|window/.test(id)) v = S.v[id] ? 0 : 1; else if (d.wrap) v = v > d.hi ? d.lo : v < d.lo ? d.hi : v; else v = Math.min(d.hi, Math.max(d.lo, v)); const ch = v !== S.v[id]; S.v[id] = v; return ch; }
export function press(b, now) {
  fx('click', b.node); if (b.dial) { const ch = step(b.dial, b.delta); if (ch && /gate|window|shutter/.test(b.dial)) fx(b.dial === 'hydro.gate' ? 'clunk' : 'shutter', b.node); return ch; }
  if (b.call.endsWith(':Assist')) { const k = b.call.slice(0, 4); S.v[k + '.x'] = S.v[k + '.y'] = 4; return true; }
  if (b.call === 'signal:Send') return send(now); if (b.call === 'signal:Reply') return reply(now);
}
export function send(now, byFriend) { if (!byFriend && !(S.v['aim8.x'] === 4 && S.v['aim8.y'] === 4)) return hint('先に照準を湖へ合わせます'); if (now - S.sent < RESEND) return hint(`次の合図まで ${Math.ceil(RESEND - (now - S.sent))} 秒`); S.sent = now; S.serial++; S.replied = -1e6; fx('brass', 'Lookout/Signal/Send'); return true; }
export function canReply(now) { const dt = now - S.sent; return dt >= 6.4 && dt < 90 && S.replied < S.sent; }
export function reply(now) { if (!canReply(now)) return hint(now - S.sent < 6.4 ? '光はまだ尾根の途中です' : '返事を待つ合図はありません'); S.replied = now; fx('bell', w.receiver.needle.replace('/ReplyNeedle', '/Reply')); return true; }
const swing = t => t < 0 || t > 3.2 ? 0 : Math.sin(Math.min(t / .5, 1) * Math.PI / 2) * (t < .9 ? 1 : Math.exp(-(t - .9) * 1.7) * Math.cos((t - .9) * 2.2));
function aim(k, dt) {
  const c = w[k], x = S.v[c.x], y = S.v[c.y], sx = ease(c.x, x - 4, dt, 7), sy = ease(c.y, y - 4, dt, 7), ok = x === 4 && y === 4; shift(N(c.mark), sx * .055, sy * .055, 0); spin(N(c.yoke), 0, 1, 0, sx * 4); spin(N(c.mirror), 1, 0, 0, -sy * 3.2);
  needle(N(c.needle), Math.max(0, 1 - Math.hypot(sx, sy) / 5.2) * .92); show(N(c.ok), ok); if (ok && S.aligned[k] === false) fx('chime', c.mark); S.aligned[k] = ok; return ok;
}
export function update(dt, now, eye) {
  const st = W.uni.KSTATE.value, v = S.v; clock = now; if (S.hint && now > S.hintEnd) S.hint = '';
  // hut
  show(N(w.hut.steam), v.kettle); spin(N(w.hut.shutter), 0, 0, 1, -78 * ease('window', v.window, dt, 2.2));
  for (const k of ['snow', 'ambience', 'distance']) w.comfort[k].forEach((p, i) => show(N(p), i === v['set.' + k])); st.w = ease('snow', v['set.snow'] / 2, dt, 2);
  show(N(w.aim0.text), aim('aim0', dt)); aim('aim8', dt);
  // hydro: P = rho g Q H eta
  const gate = v['hydro.gate'], load = v['hydro.load'], P = S.power = 1000 * 9.81 * gate / 1000 * 5 * .6, lit = S.lit = Math.min(load, Math.floor(P / 25)); const r = ease('rpm', gate / 3, dt, gate > (sm.rpm || 0) * 3 ? .9 : .45); S.wheel = ((S.wheel || 0) + dt * r * 95) % 360; spin(N(w.hydro.wheel), 0, 0, 1, S.wheel); S.rpm = r;
  shift(N(w.hydro.sluice), 0, ease('sluice', gate, dt, 3) * .13, 0); spin(N(w.hydro.lid), 1, 0, 0, 118 * ease('lid', v['hydro.cover'], dt, 3)); const nd = w.hydro.needles; needle(N(nd[0]), ease('q', gate / 4, dt, 2)); needle(N(nd[1]), ease('p', r * 3 * 29.43 / 100, dt, 3)); needle(N(nd[2]), ease('s', Math.max(0, load * 25 - P) / 80, dt, 2));
  const on = ease('lamps', lit, dt, 1.4), up = Math.abs(on - lit) < .06 ? lit : on; st.x = up; w.hydro.lamps.forEach((p, i) => show(N(p), up > i + .35)); w.hydro.jets.forEach((p, i) => show(N(p), gate === i + 1)); w.hydro.leds.gate.forEach((p, i) => show(N(p), gate > i)); w.hydro.leds.permit.forEach(p => show(N(p), P >= 25)); w.hydro.leds.load.forEach((p, i) => show(N(p), lit > i));
  // wind: one direction for 90 s, the same for everybody because it follows the shared clock
  const k = Math.floor(now / 90), f = Math.min(1, Math.max(0, (now / 90 - k) * 90 / 8)), dir = n => Math.floor(rnd(n) * 16) * 22.5, a0 = dir(k - 1), from = a0 + wrap(dir(k) - a0) * f * f * (3 - 2 * f), sp = 4.6 + 5 * (rnd(k * 7 + 3) * f + rnd(k * 7 - 4) * (1 - f)) + .9 * Math.sin(now * .9) + .5 * Math.sin(now * 2.3), to = from + 180;
  const arrow = v['wind.arrow'] * 22.5, ok = f >= 1 && Math.abs(wrap(arrow - dir(k))) < 1; if (ok && !S.wind.ok) fx('chime', w.wind.needle); S.wind = { from: dir(k), speed: sp, ok, turning: f < 1 };
  const al = ease('flags', ok ? 1 : 0, dt, 1.2); sm.arrow = (sm.arrow ?? arrow) + wrap(arrow - (sm.arrow ?? arrow)) * (1 - Math.exp(-dt * 8)); spin(N(w.wind.needle), 0, 1, 0, sm.arrow - w.wind.yaw);
  const va = N(w.wind.vane); spin(va, 0, 1, 0, to + 7 * Math.sin(now * 1.1) * Math.sin(now * .37) - (S.vy ??= yawOf(va.parent))); S.cup = ((S.cup || 0) + dt * sp * 62) % 360; spin(N(w.wind.cups), 0, 1, 0, S.cup); needle(N(w.wind.speed), sp / 20); show(N(w.wind.ok), ok);
  w.wind.flags.forEach((p, i) => { const o = N(p); o.py ??= yawOf(o.parent); spin(o, 0, 1, 0, to + (1 - al) * (34 * Math.sin(now * (.5 + i * .13) + i * 2.1) + (i % 2 ? 18 : -18)) + al * 3 * Math.sin(now * 1.7 + i) - o.py); }); const wr = to * Math.PI / 180, ws = .35 + sp / 14; W.uni.KSTATEB.value.set(Math.sin(wr) * ws, Math.cos(wr) * ws, 0, 0);
  // clouds
  const lv = w.cloud.levels[v['cloud.base']], sheet = N(w.cloud.sheet), y = ease('sheet', (lv + 3300) * w.cloud.scale, dt, 3); shift(sheet, 0, y - rest(sheet).p.y, 0); S.seen = 0; w.cloud.heights.forEach((h, i) => { const s = h > lv; S.seen += s; show(N(w.cloud.peaks[i]), s); }); w.cloud.count.forEach((p, i) => show(N(p), i < S.seen));
  // ice core
  const li = ease('ice', v['ice.light'], dt, 5); st.z = li; const car = N(w.ice.carriage); shift(car, w.ice.x0 + w.ice.step * li - rest(car).p.x, 0, 0); w.ice.bands.forEach((p, i) => show(N(p), Math.abs(i - li) < .75)); w.ice.walls.forEach((p, i) => show(N(p), Math.abs(i - li) < .75));
  // stars
  const sh = v['stars.shutter']; st.y = ease('dome', sh / 4, dt, 1.6); w.stars.leaves.forEach((p, i) => show(N(p), i < sh)); w.stars.groups.forEach((p, i) => show(N(p), st.y > (i + .6) / 4.4));
  // radio: two tones; behind the ridge only pieces of the low one arrive
  const rel = v['radio.relay'], t2 = now % 2, lo = t2 < .9 ? 1 : 0, hi = t2 > 1.1 && t2 < 1.75 ? 1 : 0, cut = rnd(Math.floor(now * 5)) > .55 ? 1 : .15; S.tone = rel ? [lo * .9, hi * .9] : [lo * .45 * cut, hi * .06 * cut]; needle(N(w.radio.needles[0]), ease('n0', rel ? .3 + .5 * lo : .08 + S.tone[0] * .8, dt, 9)); needle(N(w.radio.needles[1]), ease('n1', rel ? .3 + .5 * hi : .05 + S.tone[1], dt, 9)); show(N(w.radio.labels[0]), !rel); show(N(w.radio.labels[1]), rel); show(N(w.radio.beacon), rel && now % 2.4 < 1.5);
  // range finder
  const an = v['range.angle'], im = ease('range', an - w.range.solution, dt, 7); shift(N(w.range.image), im * w.range.step, 0, 0); const hit = an === w.range.solution; show(N(w.range.ok), hit); show(N(w.range.text), hit); if (hit && S.hit === false) fx('chime', w.range.ok); S.hit = hit;
  // light relay down the ridge, computed from the time it was sent
  const el = now - S.sent, el2 = now - S.replied, test = now - S.arrive - 4; S.relay = el; w.relay.forEach((p, i) => { const d = el - i * RELAY_STEP; show(N(p), (d >= 0 && d < RELAY_ON) || (i === 0 && el > 30 && test >= 0 && test < RELAY_ON)); }); const human = S.replied > S.sent;
  show(N(w.receiver.signal), el >= 6.4 && el < 90); show(N(w.receiver.test), el > 30 && test >= 0 && test < 8); show(N(w.receiver.auto), el >= LAST && el < 90 && !human); show(N(w.receiver.human), human && el2 < 60); needle(N(w.receiver.needle), Math.max(human ? swing(el2) : 0, 0) * .85); needle(N(w.summit.needle), Math.max(human ? swing(el2) : 0, 0) * .85); show(N(w.summit.auto), el >= LAST && el < 90 && !human); show(N(w.summit.human), human && el2 < 60);
  if (el >= 6.4 && S.rang !== S.serial && el < 9) { S.rang = S.serial; fx('bell', w.receiver.needle); } if (el > 30 && test >= 0 && S.tested !== S.arrive) { S.tested = S.arrive; if (test < 1) fx('bell', w.receiver.needle, .35); }
}
