/* Tính ánh sáng phòng máy chủ cho sa bàn Sức khỏe hệ thống: node ban-cat/ve-phong-may.js <thư mục ra> <ngang|doc> [cỡ 0..1] [số tia mỗi điểm] [bối cảnh: goc, cang, dem, vuon]
   Dò đường ánh sáng thật: đèn trần, phản chiếu, xuyên kính, bóng mềm. Đèn báo của từng nút tính thành LỚP RIÊNG, trình duyệt nhân màu theo tình trạng
   nên đèn đỏ thì sàn và tủ bên cạnh cũng ửng đỏ. Ra tho.raw và moc.json; ban-cat/anh-phong-may.py lọc hạt rồi ghi ảnh. Hình khối ở phong-may-canh.js. */
import { Worker, isMainThread, workerData, parentPort } from 'worker_threads';
import fs from 'fs'; import os from 'os'; import path from 'path'; import { fileURLToPath } from 'url';
import { BO, dung, vatLieu } from './phong-may-canh.js'; import { CANH } from './phong-may-tranh.js';
const TEP = fileURLToPath(import.meta.url), LUONG = 5, DEN = 199, DENT = 198, NHOM = 200, KENH = 25, BC = isMainThread ? process.argv[6] || 'goc' : workerData.bc, { tranh } = CANH[BC]; // kênh: 0-2 nền, 3-16 lớp đèn và mặt nạ màn hình, 17-19 màu vật, 20-22 hướng mặt, 23 xa gần, 24 lớp đèn Phòng AI khi đã đủ 13 lớp
const MAY_DEN = CANH[BC].den || [[2.1, 2.15, 2.25], [1.1, 1.6, 2.3]], TROI = CANH[BC].troi || [1, 1.12, 1.3], KE = g => g === 13 ? 24 : 3 + g;
const chung = (a, L = Float32Array) => { const s = new L(new SharedArrayBuffer(a.length * L.BYTES_PER_ELEMENT)); s.set(a); return s; };

/* ---------- Cây hộp bao ---------- */
function cay(T, M) {
  const n = M.length, id = new Uint32Array(n).map((_, i) => i), tam = new Float32Array(n * 3), hop = []; for (let i = 0; i < n * 3; i++) { const t = (i / 3 | 0) * 9 + i % 3; tam[i] = (T[t] + T[t + 3] + T[t + 6]) / 3; }
  const nut = (a, b) => {
    const me = hop.length / 8, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], cl = lo.slice(), ch = hi.slice(); for (let i = a; i < b; i++) for (let k = 0; k < 3; k++) { const t = id[i]; for (let j = k; j < 9; j += 3) { const v = T[t * 9 + j]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } const g = tam[t * 3 + k]; if (g < cl[k]) cl[k] = g; if (g > ch[k]) ch[k] = g; }
    hop.push(...lo.map(v => v - 1e-5), ...hi.map(v => v + 1e-5), a, b); if (b - a <= 4) return me;
    let tot = 1e30, kt = 0, ct = 0; for (let k = 0; k < 3; k++) { const e = ch[k] - cl[k]; if (e < 1e-6) continue; const N = 10, d = Array.from({ length: N }, () => [0, 1e9, 1e9, 1e9, -1e9, -1e9, -1e9]); for (let i = a; i < b; i++) { const t = id[i], q = d[Math.min(N - 1, (tam[t * 3 + k] - cl[k]) / e * N | 0)]; q[0]++; for (let j = 0; j < 9; j++) { const x = j % 3, v = T[t * 9 + j]; if (v < q[1 + x]) q[1 + x] = v; if (v > q[4 + x]) q[4 + x] = v; } }
      const S = q => { if (!q[0]) return 0; const x = q[4] - q[1], y = q[5] - q[2], z = q[6] - q[3]; return (x * y + y * z + z * x) * q[0]; }, gop = (p, q) => p.map((v, i) => i ? i < 4 ? Math.min(v, q[i]) : Math.max(v, q[i]) : v + q[0]), ph = []; let r = d[N - 1]; for (let i = N - 1; i > 0; i--) { if (i < N - 1) r = gop(d[i], r); ph[i] = S(r); } let l = d[0]; for (let i = 1; i < N; i++) { if (i > 1) l = gop(l, d[i - 1]); const g = S(l) + ph[i]; if (l[0] && l[0] < b - a && g < tot) { tot = g; kt = k; ct = cl[k] + e * i / N; } } }
    let i = a, j = b - 1; while (i <= j) { if (tam[id[i] * 3 + kt] < ct) i++; else { const x = id[i]; id[i] = id[j]; id[j--] = x; } } if (i <= a || i >= b) i = (a + b) >> 1; nut(a, i); const p = nut(i, b); hop[me * 8 + 6] = p; hop[me * 8 + 7] = -1; return me;
  };
  nut(0, n); const T2 = new Float32Array(n * 9), M2 = new Uint8Array(n); for (let i = 0; i < n; i++) { T2.set(T.subarray(id[i] * 9, id[i] * 9 + 9), i * 9); M2[i] = M[id[i]]; } return { hop: chung(hop), T: chung(T2), M: chung(M2, Uint8Array) };
}

/* ---------- Bắn tia ---------- */
const HOA = { san: 1, tuong: 2, luoi: 3, go: 4, van: 5, nan: 6 }, VL = vatLieu(BC).map(v => ({ ...v, h: HOA[v.hoa] || 0 })), TRAN = VL.findIndex(v => v.a[0] === .5 && v.a[2] === .64), KINH = VL.findIndex(v => v.kinh), nap = new Int32Array(96);
let gt, gi; const tao = ({ hop, T, M, den }) => {
  const tia = (ox, oy, oz, dx, dy, dz, max, bong) => { // bong: chỉ hỏi có bị che không, kính và đèn cho qua
    const ix = 1 / dx, iy = 1 / dy, iz = 1 / dz; let sp = 1; nap[0] = 0; gt = max; gi = -1;
    while (sp) { const h = nap[--sp] * 8; let a = (hop[h] - ox) * ix, b = (hop[h + 3] - ox) * ix, lo = a < b ? a : b, hi = a < b ? b : a; a = (hop[h + 1] - oy) * iy; b = (hop[h + 4] - oy) * iy; if (a > b) { const t = a; a = b; b = t; } if (a > lo) lo = a; if (b < hi) hi = b; a = (hop[h + 2] - oz) * iz; b = (hop[h + 5] - oz) * iz; if (a > b) { const t = a; a = b; b = t; } if (a > lo) lo = a; if (b < hi) hi = b; if (hi < lo || hi < 0 || lo > gt) continue;
      if (hop[h + 7] < 0) { const r = hop[h + 6], t = h / 8 + 1, r8 = r * 8, t8 = t * 8; if ((hop[t8] + hop[t8 + 3] - hop[r8] - hop[r8 + 3]) * dx + (hop[t8 + 1] + hop[t8 + 4] - hop[r8 + 1] - hop[r8 + 4]) * dy + (hop[t8 + 2] + hop[t8 + 5] - hop[r8 + 2] - hop[r8 + 5]) * dz > 0) { nap[sp++] = t; nap[sp++] = r; } else { nap[sp++] = r; nap[sp++] = t; } continue; }
      for (let i = hop[h + 6]; i < hop[h + 7]; i++) { const m = M[i]; if (bong && (m >= DENT || m === KINH) || dy < 0 && (m === DEN || m === TRAN)) continue; const t = i * 9, ax = T[t], ay = T[t + 1], az = T[t + 2], e1 = T[t + 3] - ax, e2 = T[t + 4] - ay, e3 = T[t + 5] - az, f1 = T[t + 6] - ax, f2 = T[t + 7] - ay, f3 = T[t + 8] - az, p1 = dy * f3 - dz * f2, p2 = dz * f1 - dx * f3, p3 = dx * f2 - dy * f1, D = e1 * p1 + e2 * p2 + e3 * p3; if (D > -1e-13 && D < 1e-13) continue; const v = 1 / D, s1 = ox - ax, s2 = oy - ay, s3 = oz - az, u = (s1 * p1 + s2 * p2 + s3 * p3) * v; if (u < 0 || u > 1) continue; const q1 = s2 * e3 - s3 * e2, q2 = s3 * e1 - s1 * e3, q3 = s1 * e2 - s2 * e1, g = (dx * q1 + dy * q2 + dz * q3) * v; if (g < 0 || u + g > 1) continue; const d = (f1 * q1 + f2 * q2 + f3 * q3) * v; if (d > 1e-4 && d < gt) { gt = d; gi = i; if (bong) return true; } } }
    return gi >= 0;
  };
  let hat = 1; const rd = () => { hat ^= hat << 13; hat ^= hat >>> 17; hat ^= hat << 5; return (hat >>> 0) / 4294967296; };
  const nd = den.length / 11, cong = new Float64Array(nd), A = [0, 0, 0], bam = (a, b) => { const s = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return s - Math.floor(s); };
  const mau = (v, x, y, z, nx, ny, nz) => { // màu vật tại điểm chạm, có vân
    let g = 1; if (v.h === 1) { const o = .6, u = x / o + 100.5, w = z / o + 100, a = u - Math.floor(u), b = w - Math.floor(w), k = .006; g = a < k || b < k || a > 1 - k || b > 1 - k ? .28 : .93 + .12 * bam(Math.floor(u), Math.floor(w)); }
    else if (v.h === 2) { const u = Math.abs(nz) > .5 ? x : z; g = .8 + .3 * bam(Math.floor(u / 1.2 + .001), 3); if (y % .9 < .012) g *= .4; }
    else if (v.h === 3) { const o = .011, r = Math.floor(y / o), a = ((x + (r & 1) * o / 2) / o % 1 + 1) % 1 - .5, b = (y / o % 1) - .5; g = a * a + b * b < .13 ? .25 : 1.7; }
    else if (v.h === 4) { const u = z * 26 + 1.6 * Math.sin(x * 1.9 + z * 7) + .5 * Math.sin(x * 9); g = .82 + .26 * (.5 + .5 * Math.sin(u)) + .08 * bam(Math.floor(x * 260), Math.floor(z * 900)); }
    else if (v.h === 5) { const o = .19, i = Math.floor(z / o + 50), b = z / o + 50 - i, u = x / 1.7 + bam(i, 4) * 3 + 50, a = u - Math.floor(u); g = b < .025 || a < .003 ? .35 : (.8 + .34 * bam(i, Math.floor(u))) * (.92 + .1 * Math.sin(z * 90 + 3 * Math.sin(x * 1.3 + i)) + .05 * bam(Math.floor(z * 420), i)); }
    else if (v.h === 6) { const u = (Math.abs(nz) > .5 ? x : z) / .11 + 200, a = u - Math.floor(u); g = a < .3 ? .25 : .8 + .3 * bam(Math.floor(u), 8); }
    A[0] = v.a[0] * g; A[1] = v.a[1] * g; A[2] = v.a[2] * g;
  };
  /* Một đường sáng. o: ô kết quả của điểm ảnh, b: vị trí trong o */
  const duong = (ox, oy, oz, dx, dy, dz, o, b) => {
    let t0 = 1, t1 = 1, t2 = 1, guong = true, dau = true, sau = 0;
    for (let buoc = 0; buoc < 12; buoc++) {
      if (!tia(ox, oy, oz, dx, dy, dz, 80, false)) { const s = .55 + 1.1 * Math.max(0, Math.min(1, dy * 2.2 + .1)); o[b] += t0 * TROI[0] * s; o[b + 1] += t1 * TROI[1] * s; o[b + 2] += t2 * TROI[2] * s; return; } // phía trước để trống như tường kính, hắt sáng vào mặt tủ
      const i = gi, d = gt, m = M[i]; ox += dx * d; oy += dy * d; oz += dz * d;
      if (m >= DENT) { if (m >= NHOM) { const g = m - NHOM; if (dau) { if (g === 5) o[b + 16] += 1; o[b + 23] += .1; } if (guong) o[b + KE(g)] += Math.min(3, (t0 + t1 + t2) / 3) * (g === 5 ? .12 : 1); } else if (guong) { const e = MAY_DEN[DEN - m], c = dau ? 1 : .22 * Math.min(1, 2.5 / Math.max(t0, t1, t2)); /* đèn trần soi xuống sàn bóng chỉ còn vệt mờ */ o[b] += t0 * e[0] * c; o[b + 1] += t1 * e[1] * c; o[b + 2] += t2 * e[2] * c; } return; }
      const t = i * 9, e1 = T[t + 3] - T[t], e2 = T[t + 4] - T[t + 1], e3 = T[t + 5] - T[t + 2], f1 = T[t + 6] - T[t], f2 = T[t + 7] - T[t + 1], f3 = T[t + 8] - T[t + 2]; let nx = e2 * f3 - e3 * f2, ny = e3 * f1 - e1 * f3, nz = e1 * f2 - e2 * f1, l = Math.hypot(nx, ny, nz), c = nx * dx + ny * dy + nz * dz; if (c > 0) l = -l; nx /= l; ny /= l; nz /= l; c = Math.min(1, Math.abs(c / l)); const v = VL[m], x5 = (1 - c) ** 5, F = v.f + (1 - v.f) * x5;
      if (v.kinh) { const P = Math.max(.12, F); if (rd() < P) { const k = F / P; t0 *= k; t1 *= k; t2 *= k; dx += 2 * c * nx; dy += 2 * c * ny; dz += 2 * c * nz; dau = false; ox += nx * 1e-3; oy += ny * 1e-3; oz += nz * 1e-3; } else { const k = (1 - F) / (1 - P); t0 *= v.a[0] * k; t1 *= v.a[1] * k; t2 *= v.a[2] * k; ox -= nx * 1e-3; oy -= ny * 1e-3; oz -= nz * 1e-3; } guong = true; continue; }
      if (v.tranh) { const e = tranh(ox, oy); if (dau) { o[b + 20] += nx; o[b + 21] += ny; o[b + 22] += nz; o[b + 23] += .1; o[b + 17] += e[0]; o[b + 18] += e[1]; o[b + 19] += e[2]; } o[b] += t0 * e[0]; o[b + 1] += t1 * e[1]; o[b + 2] += t2 * e[2]; return; }
      mau(v, ox, oy, oz, nx, ny, nz); if (dau) { dau = false; o[b + 17] += A[0]; o[b + 18] += A[1]; o[b + 19] += A[2]; o[b + 20] += nx; o[b + 21] += ny; o[b + 22] += nz; o[b + 23] += 1 / d; }
      if (++sau > 5) return; ox += nx * 2e-4; oy += ny * 2e-4; oz += nz * 2e-4;
      const P = v.kim ? 1 : Math.min(.9, Math.max(.2, F)); if (rd() < P) { // phản chiếu, mờ theo độ nhám
        if (v.kim) { t0 *= A[0] + (1 - A[0]) * x5; t1 *= A[1] + (1 - A[1]) * x5; t2 *= A[2] + (1 - A[2]) * x5; } else { const k = F / P; t0 *= k; t1 *= k; t2 *= k; }
        const r = v.r * v.r * 1.6, z = rd() * 2 - 1, f = rd() * 6.2831853, q = Math.sqrt(1 - z * z), w = r * Math.sqrt(-Math.log(1 - rd() * .999)); dx += 2 * c * nx + q * Math.cos(f) * w; dy += 2 * c * ny + q * Math.sin(f) * w; dz += 2 * c * nz + z * w; const g = dx * nx + dy * ny + dz * nz; if (g < .02) { dx += nx * (.02 - g); dy += ny * (.02 - g); dz += nz * (.02 - g); } const e = Math.hypot(dx, dy, dz); dx /= e; dy /= e; dz /= e; guong = true;
      } else {
        const k = (1 - F) / (1 - P); t0 *= A[0] * k; t1 *= A[1] * k; t2 *= A[2] * k; // khuếch tán: hỏi thẳng một đèn phòng và một đèn báo
        for (let lop = 0; lop < 2; lop++) { let tong = 0; for (let j = 0; j < nd; j++) { const q = j * 11; let w = 0; if ((den[q + 9] >= NHOM) === (lop === 1)) { const ax = den[q] + den[q + 3] / 2 + den[q + 6] / 2 - ox, ay = den[q + 1] + den[q + 4] / 2 + den[q + 7] / 2 - oy, az = den[q + 2] + den[q + 5] / 2 + den[q + 8] / 2 - oz; w = den[q + 10] / (ax * ax + ay * ay + az * az + .15); } tong += w; cong[j] = tong; }
          if (!tong) continue; const u = rd() * tong; let j = 0; while (j < nd - 1 && cong[j] <= u) j++; const q = j * 11, pj = (cong[j] - (j ? cong[j - 1] : 0)) / tong, a = rd(), e = rd(); let lx = den[q] + den[q + 3] * a + den[q + 6] * e - ox, ly = den[q + 1] + den[q + 4] * a + den[q + 7] * e - oy, lz = den[q + 2] + den[q + 5] * a + den[q + 8] * e - oz; const r = Math.hypot(lx, ly, lz); lx /= r; ly /= r; lz /= r; const co = lx * nx + ly * ny + lz * nz; if (co <= 0) continue;
          const u1 = den[q + 3], u2 = den[q + 4], u3 = den[q + 5], w1 = den[q + 6], w2 = den[q + 7], w3 = den[q + 8], cl = Math.abs((u2 * w3 - u3 * w2) * lx + (u3 * w1 - u1 * w3) * ly + (u1 * w2 - u2 * w1) * lz); if (tia(ox, oy, oz, lx, ly, lz, r - .003, true)) continue; const G = Math.min(3, co * cl / (r * r + 1e-3) / pj / 3.14159), g = den[q + 9];
          if (g >= NHOM) o[b + KE(g - NHOM)] += (t0 + t1 + t2) / 3 * G * (g === NHOM + 5 ? .12 : 1); else { const s = MAY_DEN[DEN - g], H = co * cl / (r * r) / pj / 3.14159; o[b] += t0 * s[0] * H; o[b + 1] += t1 * s[1] * H; o[b + 2] += t2 * s[2] * H; } }
        const u = rd(), r = Math.sqrt(u), f = 6.2831853 * rd(), s = nz < 0 ? -1 : 1, a = -1 / (s + nz), q = nx * ny * a, X = r * Math.cos(f), Y = r * Math.sin(f), Z = Math.sqrt(1 - u); dx = (1 + s * nx * nx * a) * X + q * Y + nx * Z; dy = s * q * X + (s + ny * ny * a) * Y + ny * Z; dz = -s * nx * X - ny * Y + nz * Z; guong = false;
      }
      if (sau > 2) { const p = Math.min(.95, Math.max(t0, t1, t2)); if (rd() > p) return; t0 /= p; t1 /= p; t2 /= p; }
    }
  };
  return { tia, duong, rd, gieo: s => { hat = s | 0 || 1; } };
};
const mayAnh = (B, W, H) => { const { p, t, f } = B.may, a = t.map((v, i) => v - p[i]), l = Math.hypot(...a), z = a.map(v => v / l), q = Math.hypot(z[0], z[2]), x = [-z[2] / q, 0, z[0] / q], y = [x[1] * z[2] - x[2] * z[1], x[2] * z[0] - x[0] * z[2], x[0] * z[1] - x[1] * z[0]], HG = H * (B.goc || B.H) / B.H, k = Math.tan(f * Math.PI / 360) * 2 / HG; return { p, x, y, z, k, giua: HG / 2, chieu: v => { const d = v.map((c, i) => c - p[i]), s = d[0] * z[0] + d[1] * z[1] + d[2] * z[2]; return [(d[0] * x[0] + d[1] * x[1] + d[2] * x[2]) / s / k + W / 2, HG / 2 - (d[0] * y[0] + d[1] * y[1] + d[2] * y[2]) / s / k, l / s]; } }; };

if (isMainThread) {
  os.setPriority(os.constants.priority.PRIORITY_BELOW_NORMAL); // chạy lâu, nhường máy cho việc khác
  const ra = process.argv[2], kieu = process.argv[3], co = +(process.argv[4] || 1), n = +(process.argv[5] || 64), t0 = Date.now(), c = dung(kieu, BC), { B, moc } = c, W = Math.round(B.W * co), H = Math.round(B.H * co), T = [...c.T], M = [...c.M], den = [], nhom = ['may', 'nguoi', 'api', 'kho', 'sao', 'man', ...B.khe.map((_, i) => 'k' + i), 'ai'];
  const o4 = (r, m, w) => { const P = (a, b) => [r[0] + r[3] * a + r[6] * b, r[1] + r[4] * a + r[7] * b, r[2] + r[5] * a + r[8] * b], q = [P(0, 0), P(1, 0), P(1, 1), P(0, 1)]; T.push(...q[0], ...q[1], ...q[2], ...q[0], ...q[2], ...q[3]); M.push(m, m); den.push(...r, m, w * Math.hypot(r[4] * r[8] - r[5] * r[7], r[5] * r[6] - r[3] * r[8], r[3] * r[7] - r[4] * r[6])); };
  c.den.forEach((r, i) => o4(r, i === c.den.length - 1 ? DENT : DEN, i === c.den.length - 1 ? .6 : 1)); for (const [k, ds] of Object.entries(c.vien)) for (const r of ds) o4(r, NHOM + nhom.indexOf(k), 1); for (const q of [moc.man, ...moc.nguoi, moc.ai]) o4([...q[3], ...[0, 1, 2].map(i => q[2][i] - q[3][i]), ...[0, 1, 2].map(i => q[0][i] - q[3][i])], NHOM + 5, .12);
  const cb = cay(new Float32Array(T), new Uint8Array(M)), d = { ...cb, den: chung(den), kq: new Float32Array(new SharedArrayBuffer(W * H * KENH * 4)), dem: new Int32Array(new SharedArrayBuffer(4)), W, H, n, kieu, bc: BC }; console.log(M.length, 'tam giác, dựng cây', Date.now() - t0, 'ms');
  /* Tọa độ trên ảnh, tính theo phần của bề ngang và bề cao, kèm chỗ có bị che không */
  const g = tao(d), m = mayAnh(B, W, H), P = (v, hoi) => { const [x, y, s] = m.chieu(v), r = [+(x / W).toFixed(5), +(y / H).toFixed(5)]; if (hoi) { const e = v.map((a, i) => a - m.p[i]), l = Math.hypot(...e); r.push(g.tia(...m.p, ...e.map(a => a / l), l - .025, true) ? 0 : 1); } return r; };
  const day = ds => { const kq = []; for (let i = 1; i < ds.length; i++) { const [a, b] = [ds[i - 1], ds[i]], k = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / .12)); for (let j = i > 1 ? 1 : 0; j <= k; j++) kq.push(P(a.map((v, e) => v + (b[e] - v) * j / k), 1)); } return kq; }, { zs, zt, bx, giua, sau, truoc } = moc.ranh, y = .02, ong = {};
  B.khe.forEach((x, i) => { const s = x < 0 ? -1 : 1; ong['k' + i] = day([[s * 1.78, y, giua], [s * bx, y, giua], [s * bx, y, zs], [x, y, zs], [x, y, sau + .05]]); }); ['nguoi', 'api', 'kho', 'sao'].forEach((k, i) => { const x = B.nutX[i], s = x < 0 ? -1 : 1; ong[k] = day([[s * .95, y, giua + .92], [s * .95, y, zt], [x, y, zt], [x, y, truoc - .5]]); }); ong.sao = day([[B.nutX[2], y, truoc - .5], [B.nutX[2], y, zt], [B.nutX[3], y, zt], [B.nutX[3], y, truoc - .5]]);
  const den3 = ds => ds.map(l => l.map(v => P(v, 1))), so = { W, H, KENH, nhom, tl: B.W / B.H, ty: +((B.goc || B.H) / B.H).toFixed(5), nut: Object.fromEntries(Object.entries(moc.nut).map(([k, v]) => [k, P(v)])), man: moc.man.map(v => P(v)), nguoi: moc.nguoi.map(q => q.map(v => P(v))), tu: moc.tu.map(den3), loi: moc.loi.map(den3), api: den3(moc.api), kho: moc.kho.map(v => P(v, 1)), sao: moc.sao.map(v => P(v, 1)), ai: moc.ai.map(v => P(v)), aiDen: den3(moc.aiDen), ong, khung: Object.fromEntries([['may', [0, 1.84, giua + .4], 1.3], ...B.khe.map((x, i) => ['k' + i, [x, 2.1, sau], .8]), ...['nguoi', 'api', 'kho', 'sao'].map((k, i) => [k, [B.nutX[i], i ? 1.36 : 1.55, truoc], i ? .75 : 1.3])].map(([k, [x, h, z], r]) => [k, [P([x - r, h, z]), P([x + r, 0, z])]]).concat([['ai', [P([B.ai[0] - 1.25, 1.1, B.ai[1] - .4]), P([B.ai[0] + 1.25, 0, B.ai[1] + .1])]]])) };
  fs.mkdirSync(ra, { recursive: true }); fs.writeFileSync(path.join(ra, 'moc.json'), JSON.stringify(so)); const tho = Array.from({ length: LUONG }, () => new Worker(TEP, { workerData: d })); await Promise.all(tho.map(w => new Promise((k, h) => { w.once('message', k); w.once('error', h); }))); tho.forEach(w => w.terminate());
  fs.writeFileSync(path.join(ra, 'tho.raw'), Buffer.from(d.kq.buffer)); console.log(kieu, W, H, n, 'tia, xong', Date.now() - t0, 'ms');
} else {
  const { kq, dem, W, H, n, kieu } = workerData, g = tao(workerData), m = mayAnh(BO[kieu], W, H), { p, x, y, z, k, giua } = m;
  for (let j; (j = Atomics.add(dem, 0, 1)) < H;) for (let i = 0; i < W; i++) { const b = (j * W + i) * KENH; g.gieo(Math.imul(j * W + i + 1, 2654435761)); g.rd(); g.rd(); const c = Math.sqrt(n) | 0; for (let s = 0; s < n; s++) { const u = (i + (s % c + g.rd()) / c - W / 2) * k, v = (giua - j - ((s / c | 0) % c + g.rd()) / c) * k, a = x[0] * u + y[0] * v + z[0], e = x[1] * u + y[1] * v + z[1], f = x[2] * u + y[2] * v + z[2], l = Math.hypot(a, e, f); g.duong(p[0], p[1], p[2], a / l, e / l, f / l, kq, b); } for (let e = 0; e < KENH; e++) kq[b + e] /= n; }
  parentPort.postMessage(1);
}
