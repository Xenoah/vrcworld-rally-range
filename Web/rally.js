// Stages, clock, penalties and pace notes. The same rules as Unity's KagamiRally.cs. No drawing in here, so it also runs in tests.
export const FREE = 0, STAGED = 1, RUN = 2, DONE = 3;
export const COURSES = ['SS1 湖畔', 'SS2 雲海', 'SS3 氷河', 'SS4 頂稜', '全線 24 km'];
const COUNT = 6, FALSE = 5, RESET = 10, NOSE = 2.05;
export class Rally {
  /** say(event, value): count n, go, false, split i, done, reset, note i, light k */
  constructor(road, say) { this.road = road; this.say = say || (() => {}); this.course = 0; this.phase = FREE; this.time = 0; this.penalty = 0; this.left = 0; this.gate = 0; this.splits = []; this.delta = null; this.best = [0, 0, 0, 0, 0]; this.bestSplits = [[], [], [], [], []]; this.last = 0; this.note = 0; this.called = -1; this.lamp = -1; this.s0 = 0; this.record = false; }
  from(c = this.course) { return this.road.stages[c === 4 ? 0 : c].start; }
  to(c = this.course) { return this.road.stages[c === 4 ? 3 : c].finish; }
  select(c) { this.course = (c + 5) % 5; this.free(); }
  free() { this.phase = FREE; this.time = 0; this.penalty = 0; this.delta = null; this.lights(-1); this.aim(); }
  lights(k) { if (k !== this.lamp) { this.lamp = k; this.say('light', k); } }
  aim() { const n = this.road.notes, s = this.road.s; let k = 0; while (k < n.length && n[k][1] < s) k++; this.note = k; this.called = k - 1; }
  /** at the start line of the chosen course: where the car's middle stands */
  box() { return this.from() - this.road.back; }
  reset() { if (this.phase === RUN) { this.penalty += RESET; this.say('reset'); } this.aim(); }
  update(dt, speed) {
    const s = this.road.s, nose = s + NOSE; if (this.phase === FREE || this.phase === DONE) {
      if (speed < .35 && Math.abs(this.road.off) < this.road.wide + .5) for (let i = 0; i < 4; i++) { const a = this.road.stages[i].start; if (nose > a - 4.6 && nose < a + .1) { if (i !== (this.course === 4 ? 0 : this.course)) this.course = i; this.phase = STAGED; this.left = COUNT; this.penalty = 0; this.time = 0; this.delta = null; this.say('ready'); this.aim(); } }
    } else if (this.phase === STAGED) {
      const was = Math.ceil(this.left); this.left -= dt; const n = Math.ceil(this.left); if (n !== was && n > 0 && n < 6) { this.say('count', n); this.lights(5 - n); }
      const a = this.from(); if (nose < a - 6 || Math.abs(this.road.off) > this.road.wide + 3) this.free(); else if (this.left <= 0) { this.lights(5); this.begin(-this.left); this.say('go'); } else if (nose > a + .35) { this.begin(0); this.penalty = FALSE; this.say('false'); }
    } else if (this.phase === RUN) {
      const t0 = this.time; this.time += dt; if (this.time > 3) this.lights(-1); const f = x => t0 + dt * Math.min(1, Math.max(0, (x - this.n0) / Math.max(1e-6, nose - this.n0)));
      while (this.gate * 750 < nose && this.gate * 750 < this.to()) { const v = f(this.gate * 750) + this.penalty, i = this.splits.length, b = this.bestSplits[this.course][i]; this.splits.push(v); this.delta = b ? v - b : null; this.say('split', this.gate); this.gate++; }
      if (nose >= this.to() && this.n0 < this.to()) { this.last = f(this.to()) + this.penalty; this.phase = DONE; const b = this.best[this.course]; this.record = !b || this.last < b; this.delta = b ? this.last - b : null; if (this.record) { this.best[this.course] = this.last; this.bestSplits[this.course] = this.splits; } this.say('done', this.last); }
    }
    this.n0 = nose; const N = this.road.notes; if (this.note < N.length) { const n = N[this.note]; if (this.called < this.note && n[0] - s < 26 + 2.1 * Math.max(speed, 0)) { this.called = this.note; this.say('note', this.note); } if (s > n[1] - 2 || s > n[0] + 12 && this.note + 1 < N.length && N[this.note + 1][0] - s < 26 + speed) this.note++; }
  }
  begin(t) { this.phase = RUN; this.time = t; this.penalty = 0; this.splits = []; this.gate = Math.ceil((this.from() + 1) / 750); }
  clock() { return this.phase === RUN ? this.time + this.penalty : this.phase === DONE ? this.last : 0; }
}
export const show = t => { if (!(t > 0)) return '0:00.0'; const m = Math.floor(t / 60), s = t - m * 60; return m + ':' + (s < 10 ? '0' : '') + (Math.floor(s * 10) / 10).toFixed(1); };
/** picture and words of one pace note: [start, end, direction, kind, flags, metres to the next] */
export const icon = n => n[3] > 6 ? ['crest', 'jump', 'bridge', 'tunnel', 'finish'][n[3] - 7] : (n[2] < 0 ? 'l' : 'r') + (n[4] & 8 ? 'sq' : n[3] ? n[3] : 'hair');
export const words = n => { const o = ['n_' + icon(n)]; if (n[4] & 1) o.push('m_long'); if (n[4] & 2) o.push('m_tight'); if (n[4] & 4) o.push('m_open'); const d = [30, 50, 70, 100, 150, 200, 300].filter(q => q <= n[5] * 1.12); if (d.length && n[5] >= 28) o.push('d' + d.at(-1)); return o; };
