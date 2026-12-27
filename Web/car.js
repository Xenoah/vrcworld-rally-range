// The car: a rigid body on four rays. The same steps, in the same order, as Unity's KagamiCar.cs.
// Plain numbers only: x right, y up, z ahead, metres, seconds. No other module is needed, so it also runs in tests.
export const H = 1 / 60;
export const SPEC = { mass: 1240, ix: 1750, iy: 1950, iz: 620, com: .47, track: .775, front: 1.30, rear: -1.26, radius: .33,
  top: .68, reach: .80, spring: 25300, damp: 2500, stop: 150000, stopAt: .20, roll: 9000,
  power: 225000, push: 9300, brake: 13500, drag: .45, rolling: 330, down: .35,
  gears: [14, 21, 29, 38, 47, 57] };
//              dry stone/wood, gravel, snow, steel, off the road, off the road in snow
export const GRIP = [.76, .80, .66, .80, .62, .50];
const PROBE = [[-.86, .03, 2.0], [.86, .03, 2.0], [0, -.06, 2.08], [-.86, .06, -1.96], [.86, .06, -1.96], [-.93, .03, 0], [.93, .03, 0], [-.55, .92, .15], [.55, .92, .15], [-.55, .90, -1.2], [.55, .90, -1.2]];
const clamp = (x, a, b) => x < a ? a : x > b ? b : x;

export class Car {
  constructor(ray) {
    this.ray = ray; this.p = [0, 0, 0]; this.q = [0, 0, 0, 1]; this.v = [0, 0, 0]; this.w = [0, 0, 0];
    this.throttle = this.brake = this.hand = 0; this.steer = 0;          // what the driver asks for
    this.angle = 0; this.gear = 1; this.rpm = 1100; this.cut = 0; this.reverse = false; this.surface = 1; this.locked = false;
    this.hub = [.35, .35, .35, .35]; this.turn = [0, 0, 0, 0]; this.load = [0, 0, 0, 0]; this.slip = [0, 0, 0, 0]; this.contacts = 0; this.speed = 0; this.side = 0; this.air = 0; this.hit = 0; this.slide = 0; this.R = new Float64Array(9); this.axes();
  }
  axes() {   // columns: right, up, ahead
    const [x, y, z, w] = this.q, R = this.R; R[0] = 1 - 2 * (y * y + z * z); R[1] = 2 * (x * y + z * w); R[2] = 2 * (x * z - y * w); R[3] = 2 * (x * y - z * w); R[4] = 1 - 2 * (x * x + z * z); R[5] = 2 * (y * z + x * w); R[6] = 2 * (x * z + y * w); R[7] = 2 * (y * z - x * w); R[8] = 1 - 2 * (x * x + y * y);
  }
  /** puts the car down: origin = point on the ground between the axles */
  place(o, q) { this.q = [...q]; this.axes(); const R = this.R; this.p = [o[0] + R[3] * SPEC.com, o[1] + R[4] * SPEC.com, o[2] + R[5] * SPEC.com]; this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.angle = 0; this.gear = 1; this.reverse = false; this.air = 0; this.hub = [.35, .35, .35, .35]; }
  origin() { const R = this.R, p = this.p; return [p[0] - R[3] * SPEC.com, p[1] - R[4] * SPEC.com, p[2] - R[5] * SPEC.com]; }
  mass(rx, ry, rz, dx, dy, dz) {   // how heavy the car feels at r in direction d
    const cx = ry * dz - rz * dy, cy = rz * dx - rx * dz, cz = rx * dy - ry * dx, R = this.R, a = cx * R[0] + cy * R[1] + cz * R[2], b = cx * R[3] + cy * R[4] + cz * R[5], c = cx * R[6] + cy * R[7] + cz * R[8]; return 1 / (1 / SPEC.mass + a * a / SPEC.ix + b * b / SPEC.iy + c * c / SPEC.iz);
  }
  push(rx, ry, rz, jx, jy, jz) {   // impulse j at r
    const v = this.v, w = this.w, R = this.R; v[0] += jx / SPEC.mass; v[1] += jy / SPEC.mass; v[2] += jz / SPEC.mass; const cx = ry * jz - rz * jy, cy = rz * jx - rx * jz, cz = rx * jy - ry * jx, a = (cx * R[0] + cy * R[1] + cz * R[2]) / SPEC.ix, b = (cx * R[3] + cy * R[4] + cz * R[5]) / SPEC.iy, c = (cx * R[6] + cy * R[7] + cz * R[8]) / SPEC.iz; w[0] += R[0] * a + R[3] * b + R[6] * c; w[1] += R[1] * a + R[4] * b + R[7] * c; w[2] += R[2] * a + R[5] * b + R[8] * c;
  }
  step() {
    const { p, v, w, R } = this, S = SPEC, h = H; const vf = v[0] * R[6] + v[1] * R[7] + v[2] * R[8], vs = v[0] * R[0] + v[1] * R[1] + v[2] * R[2]; this.speed = vf; this.side = vs; const fast = Math.hypot(v[0], v[1], v[2]);
    // pedals: the brake becomes reverse once the car stands
    let gas = this.throttle, stop = this.brake; if (this.reverse) { if (gas > .05 && vf > -.6 || stop < .05 && vf > -.3) this.reverse = false; else { const g = gas; gas = -stop * .55; stop = g; } } else if (stop > .05 && gas < .05 && vf < .5) this.reverse = true;
    if (this.locked) { gas = 0; stop = 1; } const idle = Math.abs(gas) < .03, still = fast < .7 && (idle || this.locked); if (still) stop = 1;
    // steering: less lock at speed, and the wheels follow the slide a little
    const lim = clamp(Math.atan(31 / Math.max(vf * vf, 1)) + .13, .13, .58); let want = this.steer * lim; if (vf > 5) want += clamp(Math.atan2(vs, vf), -.6, .6) * .72; want = clamp(want, -.60, .60); const rate = (Math.abs(want) < Math.abs(this.angle) ? 5.5 : 3.6) * h; this.angle += clamp(want - this.angle, -rate, rate);
    // engine: six gears, only heard, apart from the gap while they change
    const spin = Math.max(this.slip[0], this.slip[2], this.slip[3]), top = S.gears[this.gear - 1], a = Math.abs(vf) * (1 + spin * .35); let rpm = Math.max(1100 + 1500 * Math.abs(gas) * (fast < 3 ? 1.6 : 0), a / top * 7600); if (this.cut > 0) this.cut -= h; else if (rpm > 7350 && this.gear < 6 && !this.reverse) { this.gear++; this.cut = .13; } else if (this.gear > 1 && a / S.gears[this.gear - 2] * 7600 < 6100) { this.gear--; this.cut = .07; } this.rpm += (Math.min(rpm, 7700) - this.rpm) * Math.min(1, 14 * h);
    let drive = gas * Math.min(S.push, S.power / Math.max(Math.abs(vf), 5)); if (this.cut > 0) drive *= .25; if (vf < -8 && drive < 0 || vf > 57) drive = 0;
    v[1] -= 9.81 * h; const d = 1 - (S.drag * fast) * h / S.mass; v[0] *= d; v[1] *= d; v[2] *= d;
    // springs
    const hx = [], C = []; this.contacts = 0; let down = 0; for (let i = 0; i < 4; i++) {
      const lx = i & 1 ? S.track : -S.track, ly = S.top - S.com, lz = i < 2 ? S.front : S.rear, ox = p[0] + R[0] * lx + R[3] * ly + R[6] * lz, oy = p[1] + R[1] * lx + R[4] * ly + R[7] * lz, oz = p[2] + R[2] * lx + R[5] * ly + R[8] * lz; const g = this.ray(ox, oy, oz, -R[3], -R[4], -R[5], S.reach); hx[i] = 0; this.load[i] = 0;
      if (g && g.x * R[3] + g.y * R[4] + g.z * R[5] > .4) { hx[i] = S.reach - g.d; C[i] = [ox - R[3] * g.d - p[0], oy - R[4] * g.d - p[1], oz - R[5] * g.d - p[2], g.x, g.y, g.z]; this.contacts++; }
      const t = clamp(S.reach - hx[i] - S.radius, .22, .47); this.hub[i] = t; }
    for (let i = 0; i < 4; i++) { if (!C[i]) continue; const c = C[i], cvx = v[0] + w[1] * c[2] - w[2] * c[1], cvy = v[1] + w[2] * c[0] - w[0] * c[2], cvz = v[2] + w[0] * c[1] - w[1] * c[0], up = cvx * c[3] + cvy * c[4] + cvz * c[5]; let f = S.spring * hx[i] - S.damp * up * (up > 0 ? 1.15 : .85) + S.roll * (hx[i] - hx[i ^ 1]); if (hx[i] > S.stopAt) f += S.stop * (hx[i] - S.stopAt) - S.damp * 1.6 * Math.min(up, 0); f = clamp(f, 0, 42000); this.load[i] = f; down += f; }
    for (let i = 0; i < 4; i++) { const f = this.load[i]; if (f > 0) { const c = C[i], j = f * h; this.push(c[0], c[1], c[2], c[3] * j, c[4] * j, c[5] * j); } }
    // tyres
    const mu = GRIP[this.surface], sa = Math.sin(this.angle), ca = Math.cos(this.angle); let slide = 0; for (let i = 0; i < 4; i++) {
      const N = this.load[i]; if (N <= 0) { this.slip[i] += (0 - this.slip[i]) * .1; this.turn[i] += (Math.abs(gas) > .1 ? vf + 6 * gas : vf) / S.radius * h; continue; } const c = C[i], front = i < 2; let fx = R[6], fy = R[7], fz = R[8]; if (front) { fx = R[6] * ca + R[0] * sa; fy = R[7] * ca + R[1] * sa; fz = R[8] * ca + R[2] * sa; } const nd = fx * c[3] + fy * c[4] + fz * c[5]; fx -= c[3] * nd; fy -= c[4] * nd; fz -= c[5] * nd; const l = 1 / Math.hypot(fx, fy, fz); fx *= l; fy *= l; fz *= l; const sx = c[4] * fz - c[5] * fy, sy = c[5] * fx - c[3] * fz, sz = c[3] * fy - c[4] * fx;
      const cvx = v[0] + w[1] * c[2] - w[2] * c[1], cvy = v[1] + w[2] * c[0] - w[0] * c[2], cvz = v[2] + w[0] * c[1] - w[1] * c[0], along = cvx * fx + cvy * fy + cvz * fz, across = cvx * sx + cvy * sy + cvz * sz; const best = mu * N * h, ml = this.mass(c[0], c[1], c[2], fx, fy, fz), ms = this.mass(c[0], c[1], c[2], sx, sy, sz); let jf = drive * (front ? .225 : .275) * h, js, lock = !front && this.hand > .5 && !still, sl = 0;
      const hold = stop * S.brake * (front ? .29 : .21) * h + S.rolling * .25 * h * (this.surface > 3 ? 4 : 1); jf -= clamp(along * ml * (still ? .5 : 1), -hold, hold);
      if (lock) { const t = Math.hypot(along, across) + 1e-6, k = Math.min(best * .88, t * Math.min(ml, ms)); jf = -along / t * k; js = -across / t * k; sl = Math.min(1, t * .2); }
      else { if (Math.abs(jf) > best) { sl = Math.min(1, Math.abs(jf) / best - 1 + .15); jf = Math.sign(jf) * best * .93; } const slipA = Math.atan(Math.abs(across) / Math.max(Math.abs(along), 1.6)), curve = still ? 1 : Math.sin(1.36 * Math.atan(7.2 * slipA)), room = Math.sqrt(Math.max(.05, 1 - .80 * (jf / best) * (jf / best))); js = -Math.sign(across) * Math.min(best * curve * room, Math.abs(across) * ms * .85); }
      this.slip[i] += (sl - this.slip[i]) * .3; slide = Math.max(slide, sl, clamp((Math.abs(across) - .9) / 5, 0, 1)); this.push(c[0], c[1], c[2], fx * jf + sx * js, fy * jf + sy * js, fz * jf + sz * js); this.turn[i] += (lock ? 0 : along + (gas < 0 ? -1 : 1) * sl * 7) / S.radius * h; }
    this.slide += (slide - this.slide) * .25; if (down > 0) { const f = S.down * vf * vf * h / S.mass; v[0] -= R[3] * f; v[1] -= R[4] * f; v[2] -= R[5] * f; }
    // helpers: a calm yaw, level flight
    const y = w[0] * R[3] + w[1] * R[4] + w[2] * R[5]; if (this.contacts) { this.air = 0; const k = y * (this.hand > .5 ? .5 : 1.7) * h; w[0] -= R[3] * k; w[1] -= R[4] * k; w[2] -= R[5] * k; } else { this.air += h; const k = 1.6 * h, dm = 1 - .9 * h; w[0] = w[0] * dm + -R[5] * k; w[2] = w[2] * dm + R[3] * k; w[1] *= dm; }
    // bodywork
    this.hit *= .85; const n = R[4] > .75 && this.contacts > 1 ? 7 : 11; for (let i = 0; i < n; i++) { const q = PROBE[i], ix = q[0] * .3, iz = q[2] * .5, iy = i > 6 ? 0 : q[1], ax = p[0] + R[0] * ix + R[3] * iy + R[6] * iz, ay = p[1] + R[1] * ix + R[4] * iy + R[7] * iz, az = p[2] + R[2] * ix + R[5] * iy + R[8] * iz; let dx = p[0] + R[0] * q[0] + R[3] * q[1] + R[6] * q[2] - ax, dy = p[1] + R[1] * q[0] + R[4] * q[1] + R[7] * q[2] - ay, dz = p[2] + R[2] * q[0] + R[5] * q[1] + R[8] * q[2] - az; const L = Math.hypot(dx, dy, dz); dx /= L; dy /= L; dz /= L; const g = this.ray(ax, ay, az, dx, dy, dz, L); if (!g) continue;
      const nx = g.x, ny = g.y, nz = g.z, deep = (g.d - L) * (dx * nx + dy * ny + dz * nz), rx = ax + dx * g.d - p[0], ry = ay + dy * g.d - p[1], rz = az + dz * g.d - p[2], cx = v[0] + w[1] * rz - w[2] * ry, cy = v[1] + w[2] * rx - w[0] * rz, cz = v[2] + w[0] * ry - w[1] * rx, vn = cx * nx + cy * ny + cz * nz;
      if (vn < 0) { const j = -1.18 * vn * this.mass(rx, ry, rz, nx, ny, nz); this.push(rx, ry, rz, nx * j, ny * j, nz * j); let tx = cx - nx * vn, ty = cy - ny * vn, tz = cz - nz * vn; const t = Math.hypot(tx, ty, tz); if (t > .01) { tx /= t; ty /= t; tz /= t; const k = Math.min(.28 * j, t * this.mass(rx, ry, rz, tx, ty, tz)); this.push(rx, ry, rz, -tx * k, -ty * k, -tz * k); } if (-vn > this.hit) { this.hit = -vn; this.hitAt = i + g.mat; } }
      const k = Math.min(deep, .3) * .5; p[0] += nx * k; p[1] += ny * k; p[2] += nz * k; }
    const spinMax = 7, wl = Math.hypot(w[0], w[1], w[2]); if (wl > spinMax) { const k = spinMax / wl; w[0] *= k; w[1] *= k; w[2] *= k; }
    if (still && this.contacts > 2 && fast < .12) { v[0] *= .5; v[1] *= .5; v[2] *= .5; w[0] *= .5; w[1] *= .5; w[2] *= .5; }
    p[0] += v[0] * h; p[1] += v[1] * h; p[2] += v[2] * h; const Q = this.q, [qx, qy, qz, qw] = Q, hh = h / 2; let a0 = qx + hh * (w[0] * qw + w[1] * qz - w[2] * qy), a1 = qy + hh * (w[1] * qw + w[2] * qx - w[0] * qz), a2 = qz + hh * (w[2] * qw + w[0] * qy - w[1] * qx), a3 = qw - hh * (w[0] * qx + w[1] * qy + w[2] * qz); const ql = 1 / Math.hypot(a0, a1, a2, a3); Q[0] = a0 * ql; Q[1] = a1 * ql; Q[2] = a2 * ql; Q[3] = a3 * ql; this.axes();
  }
}

/** the road as the car's computer knows it: one point every `step` metres */
export class Road {
  constructor(h) { this.step = h.step; this.n = h.road.length / 3; Object.assign(this, h); this.k = 0; this.s = 0; this.off = 0; }
  /** follows the car; `far` = search everywhere */
  find(x, y, z, far) {
    const P = this.road; let best = 1e18, k = this.k; const a = far ? 0 : Math.max(0, k - 8), b = far ? this.n - 1 : Math.min(this.n - 1, k + 8); for (let i = a; i <= b; i++) { const d = (P[i * 3] - x) ** 2 + (P[i * 3 + 1] - y) ** 2 + (P[i * 3 + 2] - z) ** 2; if (d < best) { best = d; k = i; } } this.k = k; const i = Math.min(this.n - 2, k), f = (e => { const ux = P[e * 3 + 3] - P[e * 3], uz = P[e * 3 + 5] - P[e * 3 + 2]; return ((x - P[e * 3]) * ux + (z - P[e * 3 + 2]) * uz) / (ux * ux + uz * uz); }); let e = i, t = f(e); if (t < 0 && e > 0) { const t1 = f(e - 1); if (t1 < 1) { e--; t = t1; } else t = 0; } t = clamp(t, 0, 1); const ux = P[e * 3 + 3] - P[e * 3], uz = P[e * 3 + 5] - P[e * 3 + 2], l = Math.hypot(ux, uz); this.s = (e + t) * this.step; this.off = ((x - P[e * 3]) * uz - (z - P[e * 3 + 2]) * ux) / l; this.far = Math.sqrt(best); this.wide = this.half[e] + (this.half[e + 1] - this.half[e]) * t; return this.s;
  }
  at(s, off = 0) { const P = this.road, q = clamp(s / this.step, 0, this.n - 1.001), e = Math.floor(q), t = q - e, ux = P[e * 3 + 3] - P[e * 3], uy = P[e * 3 + 4] - P[e * 3 + 1], uz = P[e * 3 + 5] - P[e * 3 + 2], l = Math.hypot(ux, uz); return { x: P[e * 3] + ux * t + uz / l * off, y: P[e * 3 + 1] + uy * t, z: P[e * 3 + 2] + uz * t - ux / l * off, yaw: Math.atan2(ux, uz), grade: Math.atan2(uy, l) }; }
  get(a, s) { const q = clamp(s / this.step, 0, this.n - 1.001), e = Math.floor(q); return a[e] + (a[e + 1] - a[e]) * (q - e); }
}
/** a driver for the demonstration and for the tests: looks ahead along the racing line */
export function pilot(car, road, want = 1, last = 1e9) {
  const v = Math.max(car.speed, 0), L = clamp(3.6 + .36 * v, 5, 19), o = car.origin(), s = road.s, t = road.at(s + L, road.get(road.line, s + L)), dx = t.x - o[0], dz = t.z - o[2], R = car.R, r = dx * R[0] + dz * R[2], f = dx * R[6] + dz * R[8], al = Math.atan2(r, f), need = Math.atan2(2 * 2.56 * Math.sin(al), Math.hypot(r, f)), lim = clamp(Math.atan(31 / Math.max(v * v, 1)) + .13, .13, .58), as = v > 5 ? clamp(Math.atan2(car.side, v), -.6, .6) * .30 : 0; car.steer = clamp((need - as * .4) / lim, -1, 1);
  let goal = 60; for (let a = 0; a < 5; a++) goal = Math.min(goal, road.get(road.pace, s + 2 + a * 3 + v * .12) * want); if (s > last) goal = 0; const e = goal - v; car.throttle = clamp(e * .55 + .25, 0, 1) * (e > -.4 ? 1 : 0); car.brake = clamp(-e * .38 - .1, 0, 1); car.hand = 0; if (goal === 0 && v < 1) { car.brake = 0; car.throttle = 0; }
}
