/* Tính trước ánh sáng cho màn Văn phòng: node ban-cat/nuong-van-phong.js <thư mục ra> [chất lượng 1..4] [pl]
   pl: tính cho Phòng Lập Trình (pl-mat-bang.js) thay vì Văn phòng.
   Chạy lại mỗi khi đổi hình khối ở trung_tam/web/js/vp-hinh.js, vp-do.js, vp-thiet-bi.js, vp-mat-bang.js. Ra san.raw, dinh.raw; ban-cat/nuong-anh.py đổi thành ảnh.
   Tia từ mỗi điểm bắn đều lên nửa cầu: gặp đèn trần, trời ngoài cửa kính, hoặc đồ vật đã sáng ở lượt trước. Nắng tính riêng, có bóng. */
import { Worker, isMainThread, workerData, parentPort } from 'worker_threads';
import fs from 'fs'; import path from 'path'; import vm from 'vm'; import { fileURLToPath } from 'url';
const TEP = fileURLToPath(import.meta.url), JS = path.join(path.dirname(TEP), '..', 'trung_tam', 'web', 'js');
const TRAN = 2.75, NANG = [3.6, 2.9, 2.05], TROI = [1.55, 1.85, 2.25], DEN = [10.5, 9.8, 8.7], SW = 960, SH = 600, LUONG = 6;
const goi = (a, n) => { const s = new SharedArrayBuffer(n * 4), f = new Float32Array(s); if (a) f.set(a); return s; };

/* Lọc hạt: trung bình các đỉnh cùng mặt phẳng ở gần, trừ khi sáng tối chênh hẳn (mép bóng nắng) */
function min(P, N, B, nv) {
  const o = .14, luoi = new Map(), k = (x, y, z) => (x * 73856093 ^ y * 19349663 ^ z * 83492791) | 0, f = i => Math.floor(P[i] / o), A = B.slice(); for (let i = 0; i < nv; i++) { const q = k(f(i * 3), f(i * 3 + 1), f(i * 3 + 2)); (luoi.get(q) || luoi.set(q, []).get(q)).push(i); }
  for (let i = 0; i < nv; i++) { const a = i * 3, b = i * 4, x = P[a], y = P[a + 1], z = P[a + 2], l = Math.sqrt(A[a] + 1e-3), t = [0, 0, 0]; let w = 0; for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) for (let s = -1; s < 2; s++) { const ds = luoi.get(k(f(a) + u, f(a + 1) + v, f(a + 2) + s)); if (!ds) continue; const buoc = Math.max(1, ds.length >> 5); for (let e = 0; e < ds.length; e += buoc) { const j = ds[e], c = j * 3, d = j * 4; if (N[b] * N[d] + N[b + 1] * N[d + 1] + N[b + 2] * N[d + 2] < .93 || N[b + 3] !== N[d + 3]) continue; const dx = P[c] - x, dy = P[c + 1] - y, dz = P[c + 2] - z, h = Math.abs(dx * N[b] + dy * N[b + 1] + dz * N[b + 2]), r = dx * dx + dy * dy + dz * dz; if (h > .012 || r > o * o) continue; const m = Math.sqrt(A[c] + 1e-3) - l, g = Math.exp(-r / (o * o) * 2.5 - m * m / .035); w += g; t[0] += A[c] * g; t[1] += A[c + 1] * g; t[2] += A[c + 2] * g; } } if (w > 0) for (let e = 0; e < 3; e++) B[a + e] = t[e] / w; }
}

if (isMainThread) {
  globalThis.window = globalThis; const PL_ = process.argv[4] === 'pl'; for (const f of ['vp-hinh', 'vp-do', 'vp-thiet-bi', 'vp-mat-bang', ...(PL_ ? ['pl-mat-bang'] : [])]) vm.runInThisContext(fs.readFileSync(path.join(JS, f + '.js'), 'utf8'));
  const c = PL_ ? PL.dungCanh() : VP.dungCanh(), ra = process.argv[2], q = +(process.argv[3] || 2), nv = c.nv, W = PL_ ? PL.NHA.W : VP.RONG, H = PL_ ? PL.NHA.H : VP.SAU, t0 = Date.now();
  const nT = c.i.length / 3, T = new Float32Array(nT * 9); for (let i = 0; i < c.i.length; i++) { const v = c.i[i] * 3; T[i * 3] = c.p[v]; T[i * 3 + 1] = c.p[v + 1]; T[i * 3 + 2] = c.p[v + 2]; }
  /* Cây hộp bao: chia đôi theo trục dài nhất */
  const id = new Uint32Array(nT).map((_, i) => i), tam = new Float32Array(nT * 3), hop = []; for (let i = 0; i < nT; i++) for (let k = 0; k < 3; k++) tam[i * 3 + k] = (T[i * 9 + k] + T[i * 9 + 3 + k] + T[i * 9 + 6 + k]) / 3;
  const nut = (a, b) => {
    const me = hop.length / 8, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], cl = [1e9, 1e9, 1e9], ch = [-1e9, -1e9, -1e9]; for (let i = a; i < b; i++) { const t = id[i]; for (let k = 0; k < 3; k++) { for (let j = 0; j < 3; j++) { const v = T[t * 9 + j * 3 + k]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } const g = tam[t * 3 + k]; if (g < cl[k]) cl[k] = g; if (g > ch[k]) ch[k] = g; } }
    hop.push(lo[0] - 1e-4, lo[1] - 1e-4, lo[2] - 1e-4, hi[0] + 1e-4, hi[1] + 1e-4, hi[2] + 1e-4, a, b); if (b - a <= 4) return me;
    const e = [0, 1, 2].map(k => ch[k] - cl[k]), k = e.indexOf(Math.max(...e)); let m; { // chia theo giá nhỏ nhất trên 12 lát
      const N = 12, dem = Array.from({ length: N }, () => [0, 1e9, 1e9, 1e9, -1e9, -1e9, -1e9]), o = t => Math.min(N - 1, (tam[t * 3 + k] - cl[k]) / (e[k] || 1) * N | 0); for (let i = a; i < b; i++) { const t = id[i], d = dem[o(t)]; d[0]++; for (let j = 0; j < 9; j++) { const x = j % 3, v = T[t * 9 + j]; if (v < d[1 + x]) d[1 + x] = v; if (v > d[4 + x]) d[4 + x] = v; } }
      const S = d => d[0] ? ((d[4] - d[1]) * (d[5] - d[2]) + (d[5] - d[2]) * (d[6] - d[3]) + (d[6] - d[3]) * (d[4] - d[1])) * d[0] : 0, gop = (p, d) => [p[0] + d[0], ...[1, 2, 3].map(i => Math.min(p[i], d[i])), ...[4, 5, 6].map(i => Math.max(p[i], d[i]))], ph = Array(N); let r = [0, 1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; for (let i = N - 1; i > 0; i--) { r = gop(r, dem[i]); ph[i] = S(r); } let l = [0, 1e9, 1e9, 1e9, -1e9, -1e9, -1e9], tot = 1e30, cat = 1; for (let i = 1; i < N; i++) { l = gop(l, dem[i - 1]); const g = S(l) + ph[i]; if (l[0] && l[0] < b - a && g < tot) { tot = g; cat = i; } }
      let i = a, j = b - 1; while (i <= j) { if (o(id[i]) < cat) i++; else { const x = id[i]; id[i] = id[j]; id[j--] = x; } } m = i; }
    if (m <= a || m >= b) m = (a + b) >> 1; nut(a, m); const ph = nut(m, b); hop[me * 8 + 6] = ph; hop[me * 8 + 7] = -1; return me;
  };
  nut(0, nT); const TT = new Float32Array(nT * 9), VI = new Float32Array(nT * 3); for (let i = 0; i < nT; i++) { TT.set(T.subarray(id[i] * 9, id[i] * 9 + 9), i * 9); for (let k = 0; k < 3; k++) VI[i * 3 + k] = c.i[id[i] * 3 + k]; }
  const N = new Float32Array(nv * 4); for (let i = 0; i < nv * 4; i++) N[i] = i % 4 === 3 ? c.n[i] : c.n[i] / 127; const mau = new Float32Array(nv * 3); for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) mau[i * 3 + k] = (c.c[i * 4 + k] / 255) ** 2.2 * .9;
  const d = { hop: goi(hop, hop.length), T: goi(TT, TT.length), VI: goi(VI, VI.length), P: goi(c.p, nv * 3), N: goi(N, nv * 4), mau: goi(mau, nv * 3), A: goi(null, nv * 3), B: goi(null, nv * 3), S: goi(null, SW * SH * 3), dem: new SharedArrayBuffer(8), nv, W, H, den: PL_ ? PL.NHA.DEN : VP.DEN, nang: VP.NANG };
  console.log('dựng cây', Date.now() - t0, 'ms', nT, 'tam giác'); const tho = Array.from({ length: LUONG }, () => new Worker(TEP, { workerData: d })), dem = new Int32Array(d.dem);
  const chay = m => { dem[0] = 0; return Promise.all(tho.map(w => new Promise((k, h) => { w.once('message', k); w.once('error', h); w.postMessage(m); }))); }, A = new Float32Array(d.A), B = new Float32Array(d.B);
  for (const n of [16, 24]) { await chay({ viec: 'dinh', n: n * q }); A.set(B); console.log('lượt đỉnh', Date.now() - t0); } await chay({ viec: 'dinh', n: 40 * q }); console.log('đỉnh xong', Date.now() - t0); await chay({ viec: 'san', n: 24 * q }); console.log('sàn xong', Date.now() - t0); tho.forEach(w => w.terminate());
  min(c.p, N, B, nv); console.log('lọc hạt', Date.now() - t0);
  fs.mkdirSync(ra, { recursive: true }); fs.writeFileSync(path.join(ra, 'dinh.raw'), Buffer.from(d.B)); fs.writeFileSync(path.join(ra, 'san.raw'), Buffer.from(d.S)); fs.writeFileSync(path.join(ra, 'so.json'), JSON.stringify({ nv, SW, SH }));
} else {
  const w = workerData, F = b => new Float32Array(b), hop = F(w.hop), T = F(w.T), VI = F(w.VI), P = F(w.P), N = F(w.N), mau = F(w.mau), A = F(w.A), B = F(w.B), S = F(w.S), dem = new Int32Array(w.dem), nap = new Int32Array(64);
  const dl = Math.hypot(...w.nang), L = w.nang.map(x => x / dl), oden = new Uint8Array(w.W * 10 * w.H * 10); for (const [x, z, a, b] of w.den) for (let i = Math.round((x - a / 2) * 10); i < (x + a / 2) * 10; i++) for (let j = Math.round((z - b / 2) * 10); j < (z + b / 2) * 10; j++) if (i >= 0 && j >= 0 && i < w.W * 10 && j < w.H * 10) oden[j * w.W * 10 + i] = 1;
  const nd = w.den.length, cong = new Float64Array(nd); let gt, gu, gv, gi; /* Tia: trả true nếu trúng trong khoảng max */
  const tia = (ox, oy, oz, dx, dy, dz, max, bong) => {
    const ix = 1 / dx, iy = 1 / dy, iz = 1 / dz; let sp = 0; nap[sp++] = 0; gt = max; gi = -1;
    while (sp) { const n = nap[--sp], h = n * 8; let a = (hop[h] - ox) * ix, b = (hop[h + 3] - ox) * ix, lo = a < b ? a : b, hi = a < b ? b : a; a = (hop[h + 1] - oy) * iy; b = (hop[h + 4] - oy) * iy; if (a > b) { const t = a; a = b; b = t; } if (a > lo) lo = a; if (b < hi) hi = b; a = (hop[h + 2] - oz) * iz; b = (hop[h + 5] - oz) * iz; if (a > b) { const t = a; a = b; b = t; } if (a > lo) lo = a; if (b < hi) hi = b; if (hi < lo || hi < 0 || lo > gt) continue;
      if (hop[h + 7] < 0) { const r = hop[h + 6], t = n + 1, k = T, q = hop; if ((q[t * 8] + q[t * 8 + 3] - q[r * 8] - q[r * 8 + 3]) * dx + (q[t * 8 + 1] + q[t * 8 + 4] - q[r * 8 + 1] - q[r * 8 + 4]) * dy + (q[t * 8 + 2] + q[t * 8 + 5] - q[r * 8 + 2] - q[r * 8 + 5]) * dz > 0) { nap[sp++] = t; nap[sp++] = r; } else { nap[sp++] = r; nap[sp++] = t; } continue; }
      for (let i = hop[h + 6]; i < hop[h + 7]; i++) { const t = i * 9, ax = T[t], ay = T[t + 1], az = T[t + 2], e1 = T[t + 3] - ax, e2 = T[t + 4] - ay, e3 = T[t + 5] - az, f1 = T[t + 6] - ax, f2 = T[t + 7] - ay, f3 = T[t + 8] - az, p1 = dy * f3 - dz * f2, p2 = dz * f1 - dx * f3, p3 = dx * f2 - dy * f1, D = e1 * p1 + e2 * p2 + e3 * p3; if (D > -1e-12 && D < 1e-12) continue; const v = 1 / D, s1 = ox - ax, s2 = oy - ay, s3 = oz - az, u = (s1 * p1 + s2 * p2 + s3 * p3) * v; if (u < 0 || u > 1) continue; const q1 = s2 * e3 - s3 * e2, q2 = s3 * e1 - s1 * e3, q3 = s1 * e2 - s2 * e1, g = (dx * q1 + dy * q2 + dz * q3) * v; if (g < 0 || u + g > 1) continue; const d = (f1 * q1 + f2 * q2 + f3 * q3) * v; if (d > 1e-4 && d < gt) { gt = d; gu = u; gv = g; gi = i; if (bong) return true; } } }
    return gi >= 0;
  };
  /* Chỗ tia ra khỏi nhà: qua trần (đèn hay trần trắng) hay qua tường kính (trời) */
  const ngoai = (ox, oy, oz, dx, dy, dz, kq) => { const x = dy > 1e-6 ? (TRAN - oy) / dy : 1e9, X = ox + dx * x, Z = oz + dz * x; if (X > 0 && Z > 0 && X < w.W && Z < w.H && dy > 0) { const s = oden[(Z * 10 | 0) * w.W * 10 + (X * 10 | 0)]; for (let k = 0; k < 3; k++) kq[k] = s ? 0 : .34; return; } const s = dy > 0 ? 1 - dy * .3 : .28; for (let k = 0; k < 3; k++) kq[k] = TROI[k] * s; };
  const E = [0, 0, 0], R = [0, 0, 0]; let hat = 1; const rd = () => { hat = Math.imul(hat ^ hat >>> 15, 2246822519) + 0x9e3779b9 | 0; let t = Math.imul(hat ^ hat >>> 13, 3266489917); return ((t ^ t >>> 16) >>> 0) / 4294967296; };
  const chieu = (x, y, z, nx, ny, nz, n, la) => {
    E[0] = E[1] = E[2] = 0; const s = nz < 0 ? -1 : 1, a = -1 / (s + nz), b = nx * ny * a, tx = 1 + s * nx * nx * a, ty = s * b, tz = -s * nx, bx = b, by = s + ny * ny * a, bz = -ny, u0 = rd(), v0 = rd(); let trong = 0, dem2 = 0;
    for (let i = 0; i < n; i++) { const u = (i + u0) / n, v = (i * .6180339887 + v0) % 1, r = Math.sqrt(u), f = 6.2831853 * v, c = r * Math.cos(f), d = r * Math.sin(f), e = Math.sqrt(1 - u), dx = tx * c + bx * d + nx * e, dy = ty * c + by * d + ny * e, dz = tz * c + bz * d + nz * e;
      if (!tia(x, y, z, dx, dy, dz, 60)) { ngoai(x, y, z, dx, dy, dz, R); E[0] += R[0]; E[1] += R[1]; E[2] += R[2]; dem2++; continue; }
      const i3 = gi * 3, A0 = VI[i3], A1 = VI[i3 + 1], A2 = VI[i3 + 2], k0 = 1 - gu - gv, cl = N[A0 * 4 + 3], mt = N[A0 * 4] * dx + N[A0 * 4 + 1] * dy + N[A0 * 4 + 2] * dz > .05; dem2++; if (mt && cl !== 7) { trong++; continue; } if (cl === 8) { E[0] += 3.2; E[1] += 2.7; E[2] += 2; continue; } if (cl === 9) { E[0] += .35; E[1] += .42; E[2] += .55; continue; }
      for (let k = 0; k < 3; k++) E[k] += mau[A0 * 3 + k] * (A[A0 * 3 + k] * k0 + A[A1 * 3 + k] * gu + A[A2 * 3 + k] * gv); }
    const g = 1 / Math.max(1, dem2 - trong * .85); E[0] *= g; E[1] *= g; E[2] *= g; // tia chui vào trong đồ vật không tính là tối
    { // đèn trần: chọn 8 tấm theo mức đóng góp, bắn tia bóng tới từng tấm. Ít hạt hơn hẳn so với chờ tia ngẫu nhiên trúng đèn
      let tong = 0; for (let k = 0; k < nd; k++) { const l = w.den[k], dx = l[0] - x, dy = TRAN - y, dz = l[1] - z, r2 = dx * dx + dy * dy + dz * dz, c = la ? Math.abs(dx * nx + dy * ny + dz * nz) * .6 : dx * nx + dy * ny + dz * nz; tong += c > 0 && dy > 0 ? c * dy * l[2] * l[3] / (r2 * r2 * 3.14159) : 0; cong[k] = tong; }
      if (tong > 0) { let t = 0; const m = 8, u = rd(); for (let i = 0, k = 0; i < m; i++) { const c = (i + u) / m * tong; while (cong[k] < c && k < nd - 1) k++; const l = w.den[k], dx = l[0] + (rd() - .5) * l[2] - x, dy = TRAN - y, dz = l[1] + (rd() - .5) * l[3] - z, r = Math.hypot(dx, dy, dz); if (!tia(x, y, z, dx / r, dy / r, dz / r, r, true)) t++; } for (let k = 0; k < 3; k++) E[k] += DEN[k] * tong * t / m; } }
    let co = nx * L[0] + ny * L[1] + nz * L[2]; if (la) co = Math.abs(co) * .8; if (co > 0) { let t = 0; const m = 4; for (let i = 0; i < m; i++) { const j = .018, dx = L[0] + (rd() - .5) * j, dy = L[1] + (rd() - .5) * j, dz = L[2] + (rd() - .5) * j; const q = (TRAN - y) / dy, X = x + dx * q, Z = z + dz * q; if (X > 0 && Z > 0 && X < w.W && Z < w.H) continue; if (!tia(x, y, z, dx, dy, dz, 60, true)) t++; } co *= t / m; for (let k = 0; k < 3; k++) E[k] += NANG[k] * co; }
  };
  parentPort.on('message', m => {
    if (m.viec === 'dinh') for (let a; (a = Atomics.add(dem, 0, 512)) < w.nv;) for (let i = a; i < Math.min(w.nv, a + 512); i++) { hat = i * 7919 + m.n; const p = i * 3, q = i * 4; let ln = Math.hypot(N[q], N[q + 1], N[q + 2]) || 1; const nx = N[q] / ln, ny = N[q + 1] / ln, nz = N[q + 2] / ln, e = .004; chieu(P[p] + nx * e, P[p + 1] + ny * e, P[p + 2] + nz * e, nx, ny, nz, m.n, N[q + 3] === 7); B[p] = E[0]; B[p + 1] = E[1]; B[p + 2] = E[2]; }
    else for (let a; (a = Atomics.add(dem, 0, 4)) < SH;) for (let j = a; j < Math.min(SH, a + 4); j++) for (let i = 0; i < SW; i++) { hat = j * SW + i + 99; chieu((i + .5) / SW * w.W, .018, (j + .5) / SH * w.H, 0, 1, 0, m.n, 0); const o = (j * SW + i) * 3; S[o] = E[0]; S[o + 1] = E[1]; S[o + 2] = E[2]; }
    parentPort.postMessage(1);
  });
}
