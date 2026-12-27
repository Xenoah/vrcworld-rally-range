// ambience beds that follow the altitude, sources with a place, one-shots. Starts only after a click.
import { W } from './world.js';
let ac, out, beds = {}, spots = [], buf = {}, tones = [], extra = {}, on = false; const g = v => { const n = ac.createGain(); n.gain.value = v; return n; };
const load = n => buf[n] ||= fetch(`./snd/${n}.mp3`).then(r => r.arrayBuffer()).then(b => ac.decodeAudioData(b));
const loop = async (n, dst) => { const b = await load(n), s = ac.createBufferSource(); s.buffer = b; s.loop = true; s.loopStart = .03; s.loopEnd = b.duration - .03; s.connect(dst); s.start(0, Math.random() * b.duration * .8); return s; };
const pan = (at, near, far) => { const p = ac.createPanner(); p.panningModel = 'equalpower'; p.distanceModel = 'linear'; p.refDistance = near; p.maxDistance = far; p.positionX.value = at[0]; p.positionY.value = at[1]; p.positionZ.value = -at[2]; return p; };
export async function begin() {
  if (ac) { ac.resume(); on = true; return; } ac = new (window.AudioContext || window.webkitAudioContext)(); on = true; out = g(1); const lim = ac.createDynamicsCompressor(); out.connect(lim); lim.connect(ac.destination); const h = W.head.sound;
  for (const k in h.beds) { beds[k] = g(0); beds[k].connect(out); loop(k, beds[k]); }
  for (const s of h.spots) { const v = g(0), p = pan(s.at, s.near, s.far); v.connect(p); p.connect(out); spots.push({ ...s, g: v }); loop(s.clip, v); }
  const at = p => W.nodes.get(p).matrixWorld.elements.slice(12, 15); const place = (k, clip, node, near, far) => { const v = g(0), p = pan([...at(node)], near, far); v.connect(p); p.connect(out); extra[k] = v; loop(clip, v); };
  place('wheel', 'wheel', W.head.wire.hydro.wheel, 2, 28); place('steam', 'steam', W.head.wire.hut.steam, .6, 7); const sp = W.head.wire.radio.speaker; place('static', 'static', sp, 1, 14); place('low', 'tone_low', sp, 1, 16); place('high', 'tone_high', sp, 1, 16);      // steady tones, gated by update()
}
export function mute(m) { on = !m; if (ac) out.gain.setTargetAtTime(m ? 0 : 1, ac.currentTime, .1); } export const live = () => !!ac && on;
export function ambience(s, eye, yaw, level, quiet, S) {
  if (!ac) return; const t = ac.currentTime, l = ac.listener, f = [Math.sin(yaw), 0, -Math.cos(yaw)]; if (l.positionX) { l.positionX.value = eye.x; l.positionY.value = eye.y; l.positionZ.value = -eye.z; l.forwardX.value = f[0]; l.forwardY.value = 0; l.forwardZ.value = f[2]; l.upY.value = 1; } else { l.setPosition(eye.x, eye.y, -eye.z); l.setOrientation(...f, 0, 1, 0); }
  const i = Math.min(31, Math.floor(s / 750)), a = s / 750 - i, v = level * (quiet ? .5 : 1), h = W.head.sound.beds; for (const k in beds) beds[k].gain.setTargetAtTime((h[k][i] * (1 - a) + h[k][i + 1] * a) * .5 * v, t, .5); for (const q of spots) q.g.gain.setTargetAtTime(q.vol * .8 * v, t, .4);
  extra.wheel.gain.setTargetAtTime(Math.min(1, S.rpm || 0) * .8 * v, t, .2); extra.steam.gain.setTargetAtTime(S.v.kettle ? .25 * v : 0, t, .6); const T = S.tone || [0, 0]; extra.static.gain.setTargetAtTime((S.v['radio.relay'] ? .02 : .16) * v, t, .1); extra.low.gain.setTargetAtTime(.22 * T[0], t, .015); extra.high.gain.setTargetAtTime(.22 * T[1], t, .015);
}
export async function play(n, node, vol = 1) { if (!live()) return; const b = await load(n), s = ac.createBufferSource(), v = g(vol * .6); s.buffer = b; s.connect(v); const o = node && W.nodes.get(node); if (o) { const p = pan([...o.matrixWorld.elements.slice(12, 15)], 2, n === 'brass' || n === 'bell' ? 60 : 18); v.connect(p); p.connect(out); } else v.connect(out); s.start(); }
let last = 0; export function foot(mat, y) { if (!live()) return; const k = /deck|timber/.test(mat) ? 'wood' : /grate|steel/.test(mat) ? 'metal' : /snow/.test(mat) || (mat === 'terrain' && y > -900) ? 'snow' : /stone|ice/.test(mat) ? 'stone' : 'gravel'; last = (last + 1 + (Math.random() * 2 | 0)) % 3; play(`step_${k}${last}`, null, .32); }
