// Collision for the preview: the same colliders Unity gets, kept in a grid of 6 m cells.
import { T, W, meshData } from './world.js';
const C = 6, grid = new Map(), key = (x, z) => (Math.floor(x / C) + 2048) * 4096 + Math.floor(z / C) + 2048; let tri = []; const kind = [];
export function buildColliders() {
  const v = new T.Vector3(), cache = {}; const add = (o, pos, idx, mat) => { const e = o.matrixWorld, t = []; const p = new Float32Array(pos.length); for (let i = 0; i < pos.length; i += 3) { v.set(pos[i], pos[i + 1], pos[i + 2]).applyMatrix4(e); p[i] = v.x; p[i + 1] = v.y; p[i + 2] = v.z; }
    for (let i = 0; i < idx.length; i += 3) { const a = idx[i] * 3, b = idx[i + 1] * 3, c = idx[i + 2] * 3, k = tri.length; kind.push(mat); tri.push(p[a], p[a + 1], p[a + 2], p[b], p[b + 1], p[b + 2], p[c], p[c + 1], p[c + 2]); const x0 = Math.floor(Math.min(p[a], p[b], p[c]) / C), x1 = Math.floor(Math.max(p[a], p[b], p[c]) / C), z0 = Math.floor(Math.min(p[a + 2], p[b + 2], p[c + 2]) / C), z1 = Math.floor(Math.max(p[a + 2], p[b + 2], p[c + 2]) / C); for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) { const q = (x + 2048) * 4096 + z + 2048; let g = grid.get(q); if (!g) grid.set(q, g = []); g.push(k); } } };
  const BOX = [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3];
  for (const o of W.list) { const n = o.userData; if (n.col && n.mesh) { const d = cache[n.mesh] ||= meshData(W.meshes[n.mesh]); for (const s of d.subs) if (s.mat !== 'mist') add(o, d.pos, s.index, s.mat); } else if (n.box.length && !/button|resume/.test(n.tag)) { const b = n.box, p = []; for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) p.push(b[0] + x * b[3] / 2, b[1] + y * b[4] / 2, b[2] + z * b[5] / 2); add(o, p, BOX, 'none'); } }
  // tree trunks and larger rocks near the trail stay soft: the rails already keep people on the way
  tri = new Float32Array(tri); return tri.length / 9;
}
/** highest surface below (x, y0, z); null when there is none within `deep` */
export function floor(x, y0, z, deep = 60) {
  const g = grid.get(key(x, z)); if (!g) return null; let best = null, slope = 1, mat = ''; for (const k of g) { const ax = tri[k], ay = tri[k + 1], az = tri[k + 2], bx = tri[k + 3] - ax, by = tri[k + 4] - ay, bz = tri[k + 5] - az, cx = tri[k + 6] - ax, cy = tri[k + 7] - ay, cz = tri[k + 8] - az, d = bz * cx - bx * cz; if (Math.abs(d) < 1e-7) continue; const px = x - ax, pz = z - az, u = (pz * cx - px * cz) / d, w = (bz * px - bx * pz) / d; if (u < -1e-5 || w < -1e-5 || u + w > 1.00001) continue; const y = ay + u * by + w * cy; if (y <= y0 && y > y0 - deep && (best === null || y > best)) { best = y; mat = kind[k / 9]; const nx = by * cz - bz * cy, ny = bz * cx - bx * cz, nz = bx * cy - by * cx; slope = Math.abs(ny) / Math.hypot(nx, ny, nz); } }
  return best === null ? null : { y: best, up: slope, mat };
}
/** moves a sphere out of steep surfaces, sideways only */
export function push(p, r, y) {
  for (let it = 0; it < 3; it++) { let moved = false; const seen = new Set(); for (const dx of [-r, r]) for (const dz of [-r, r]) { const g = grid.get(key(p.x + dx, p.z + dz)); if (!g || seen.has(g)) continue; seen.add(g);
      for (const k of g) { const ax = tri[k], ay = tri[k + 1], az = tri[k + 2], bx = tri[k + 3], by = tri[k + 4], bz = tri[k + 5], cx = tri[k + 6], cy = tri[k + 7], cz = tri[k + 8]; if (Math.max(ay, by, cy) < y - r || Math.min(ay, by, cy) > y + r) continue; const nx = (by - ay) * (cz - az) - (bz - az) * (cy - ay), ny = (bz - az) * (cx - ax) - (bx - ax) * (cz - az), nz = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax), nl = Math.hypot(nx, ny, nz); if (nl < 1e-9 || Math.abs(ny) / nl > .62) continue;
        const q = closest(p.x, y, p.z, k); const ex = p.x - q[0], ey = y - q[1], ez = p.z - q[2], d2 = ex * ex + ey * ey + ez * ez; if (d2 >= r * r) continue; const h = Math.hypot(ex, ez), want = Math.sqrt(Math.max(r * r - ey * ey, 0)); if (h < 1e-5) { p.x += nx / nl * .02; p.z += nz / nl * .02; } else { p.x += ex / h * (want - h); p.z += ez / h * (want - h); } moved = true; } }
    if (!moved) break; } return p;
}
function closest(px, py, pz, k) {   // closest point on a triangle (Ericson)
  const ax = tri[k], ay = tri[k + 1], az = tri[k + 2], bx = tri[k + 3], by = tri[k + 4], bz = tri[k + 5], cx = tri[k + 6], cy = tri[k + 7], cz = tri[k + 8]; const abx = bx - ax, aby = by - ay, abz = bz - az, acx = cx - ax, acy = cy - ay, acz = cz - az, apx = px - ax, apy = py - ay, apz = pz - az; const d1 = abx * apx + aby * apy + abz * apz, d2 = acx * apx + acy * apy + acz * apz; if (d1 <= 0 && d2 <= 0) return [ax, ay, az];
  const bpx = px - bx, bpy = py - by, bpz = pz - bz, d3 = abx * bpx + aby * bpy + abz * bpz, d4 = acx * bpx + acy * bpy + acz * bpz; if (d3 >= 0 && d4 <= d3) return [bx, by, bz]; const vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) { const v = d1 / (d1 - d3); return [ax + abx * v, ay + aby * v, az + abz * v]; }
  const cpx = px - cx, cpy = py - cy, cpz = pz - cz, d5 = abx * cpx + aby * cpy + abz * cpz, d6 = acx * cpx + acy * cpy + acz * cpz; if (d6 >= 0 && d5 <= d6) return [cx, cy, cz]; const vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) { const w = d2 / (d2 - d6); return [ax + acx * w, ay + acy * w, az + acz * w]; }
  const va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { const w = (d4 - d3) / (d4 - d3 + d5 - d6); return [bx + (cx - bx) * w, by + (cy - by) * w, bz + (cz - bz) * w]; } const dn = 1 / (va + vb + vc), v = vb * dn, w = vc * dn; return [ax + abx * v + acx * w, ay + aby * v + acy * w, az + abz * v + acz * w];
}
/** nearest front face along a short ray: { d, x, y, z (normal), mat } or null. Same rule as Physics.Raycast on mesh colliders */
const hitR = { d: 0, x: 0, y: 0, z: 0, mat: '' };
export function ray(ox, oy, oz, dx, dy, dz, len) {
  let best = len, found = -1; const x0 = Math.floor(Math.min(ox, ox + dx * len) / C), x1 = Math.floor(Math.max(ox, ox + dx * len) / C), z0 = Math.floor(Math.min(oz, oz + dz * len) / C), z1 = Math.floor(Math.max(oz, oz + dz * len) / C);
  for (let cx = x0; cx <= x1; cx++) for (let cz = z0; cz <= z1; cz++) { const g = grid.get((cx + 2048) * 4096 + cz + 2048); if (!g) continue;
    for (let q = 0; q < g.length; q++) { const k = g[q], ax = tri[k], ay = tri[k + 1], az = tri[k + 2], e1x = tri[k + 3] - ax, e1y = tri[k + 4] - ay, e1z = tri[k + 5] - az, e2x = tri[k + 6] - ax, e2y = tri[k + 7] - ay, e2z = tri[k + 8] - az;
      const px = dy * e2z - dz * e2y, py = dz * e2x - dx * e2z, pz = dx * e2y - dy * e2x, det = e1x * px + e1y * py + e1z * pz; if (det < 1e-9) continue;
      const tx = ox - ax, ty = oy - ay, tz = oz - az, u = tx * px + ty * py + tz * pz; if (u < 0 || u > det) continue; const rx = ty * e1z - tz * e1y, ry = tz * e1x - tx * e1z, rz = tx * e1y - ty * e1x, v = dx * rx + dy * ry + dz * rz; if (v < 0 || u + v > det) continue; const t = (e2x * rx + e2y * ry + e2z * rz) / det; if (t >= 0 && t < best) { best = t; found = k; } } }
  if (found < 0) return null; const k = found, ax = tri[k], ay = tri[k + 1], az = tri[k + 2], bx = tri[k + 3] - ax, by = tri[k + 4] - ay, bz = tri[k + 5] - az, cx = tri[k + 6] - ax, cy = tri[k + 7] - ay, cz = tri[k + 8] - az; let nx = by * cz - bz * cy, ny = bz * cx - bx * cz, nz = bx * cy - by * cx; const l = Math.hypot(nx, ny, nz); hitR.d = best; hitR.x = nx / l; hitR.y = ny / l; hitR.z = nz / l; hitR.mat = kind[k / 9]; return hitR;
}
