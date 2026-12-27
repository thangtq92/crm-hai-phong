'use strict';
/* Màn Văn phòng, phần 6: nhân vật mặc đồ công sở. Thân người là khối mềm trộn từ các đoạn xương, đổi thành lưới một lần lúc mở màn;
   dáng (gõ máy, đi, nói chuyện, họp, uống nước) là bộ số nội suy được, tay chân tự tính khớp nên bàn chân không trượt khi đi. Người quay mặt về -z. */
(() => {
  const VP = window.VP, K = (a, b, ra, rb, reg, nh, o = {}) => ({ a, b, ra, rb, reg, nh, f: o.f || 1, k: o.k ?? .025, fy: o.fy || 1 });
  const DOI = [-1, 1]; // -1 tay trái (x âm), 1 tay phải
  const XUONG = nu => { const v = nu ? .146 : .166, h = nu ? .088 : .092; return { vai: s => [s * v, 1.382, .005], khuyu: s => [s * (v + .05), 1.13, .012], co: s => [s * (v + .078), .885, -.008], hong: s => [s * h, .9, 0], goi: s => [s * (h + .002), .49, -.008], mat: s => [s * (h + .004), .085, .015] }; };
  /* Vùng màu: 0 da, 1 áo, 3 quần hoặc váy, 4 giày, 5 tóc. Nhóm: 0 thân, 1 2 tay, 3 4 chân, 5 đầu */
  const than = (nu, vay) => {
    const X = XUONG(nu), p = [], n = nu;
    p.push(K([-.05, .945, .008], [.05, .945, .008], n ? .117 : .108, n ? .117 : .108, 3, 0, { f: .9, k: .05 }), K([-.035, 1.09, 0], [.035, 1.09, 0], n ? .09 : .108, n ? .09 : .108, 1, 0, { f: .8, k: .06 }), K([-.075, 1.27, 0], [.075, 1.27, 0], n ? .098 : .114, n ? .098 : .114, 1, 0, { f: .84, k: .06 }), K([-(n ? .088 : .108), 1.392, .006], [n ? .088 : .108, 1.392, .006], n ? .052 : .054, n ? .052 : .054, 1, 0, { k: .05 }), K([0, 1.4, .008], [0, 1.5, 0], n ? .045 : .054, n ? .042 : .05, 0, 0, { k: .018 }));
    if (n) for (const s of DOI) p.push(K([s * .058, 1.275, -.055], [s * .055, 1.262, -.062], .052, .05, 1, 0, { k: .04 }));
    p.push(K([-.062, 1.452, .012], [.062, 1.452, .012], .022, .022, 1, 0, { f: .5, k: .03 }));
    for (const s of DOI) { const q = s < 0 ? 1 : 2, l = s < 0 ? 3 : 4, V = X.vai(s), k = X.khuyu(s), c = X.co(s), r = n ? .85 : 1;
      p.push(K(V, V, .046 * r, .046 * r, 1, q, { k: .04 }), K(V, k, .046 * r, .041 * r, 1, q, { k: .03 }), K(k, c, .041 * r, .033 * r, 1, q), K(c, [c[0] + s * .006, .845, -.012], .024, .03 * r, 0, q, { k: .012 }), K([c[0] + s * .006, .845, -.018], [c[0] + s * .004, .79, -.024], .026 * r, .024 * r, 0, q, { k: .018 }), K([c[0] + s * .003, .8, -.024], [c[0], .73, -.036], .019 * r, .012 * r, 0, q, { k: .015 }), K([c[0] - s * .012, .85, -.03], [c[0] - s * .02, .79, -.058], .012, .009, 0, q, { k: .012 }));
      const h = X.hong(s), g = X.goi(s), m = X.mat(s); p.push(K(h, g, n ? .087 : .085, n && vay ? .074 : .062, 3, l, { k: vay ? .05 : .03 }), K(g, m, vay ? .046 : .059, vay ? .031 : .047, vay ? 0 : 3, l, { k: .02 }), K([m[0], .046, .035], [m[0] + s * .008, .034, -.135], .04, n ? .028 : .034, 4, l, { k: .02, fy: 1.15 }), K([m[0], .035, .04], [m[0], .02, .045], .032, .024, 4, l, { k: .01 })); }
    return p;
  };
  const elip = (p, c, r) => { const x = (p[0] - c[0]) / r[0], y = (p[1] - c[1]) / r[1], z = (p[2] - c[2]) / r[2], l = Math.hypot(x, y, z), g = Math.hypot(x / r[0], y / r[1], z / r[2]); return g ? l * (l - 1) / g : -Math.min(...r); };
  const doan = (p, q) => { const { a, b, f, fy } = q, A = [a[0], a[1] / fy, a[2] / f], B = [b[0], b[1] / fy, b[2] / f], P = [p[0], p[1] / fy, p[2] / f], d = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], e = [P[0] - A[0], P[1] - A[1], P[2] - A[2]], l = d[0] * d[0] + d[1] * d[1] + d[2] * d[2], t = l ? Math.max(0, Math.min(1, (e[0] * d[0] + e[1] * d[1] + e[2] * d[2]) / l)) : 0; return (Math.hypot(e[0] - d[0] * t, e[1] - d[1] * t, e[2] - d[2] * t) - (q.ra + (q.rb - q.ra) * t)) * Math.min(1, (f + 1) / 2); };
  const tron = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; };
  const tronTru = (a, b, k) => -tron(-a, b, k); // khoét b khỏi a, mép bo tròn
  /* Đầu: sọ, hàm, mũi, tai, tóc. kieu: 0 nam ngắn, 1 nữ dài, 2 nữ búi */
  const dau = kieu => p => {
    let d = elip(p, [0, 1.625, .008], [.073, .092, .09]); const x = Math.abs(p[0]), q = [x, p[1], p[2]]; d = tron(d, elip(p, [0, 1.572, -.026], [kieu ? .043 : .05, .06, .056]), .035); d = tron(d, elip(p, [0, 1.592, -.092], [.0105, .017, .015]), .012); d = tron(d, elip(p, [0, 1.562, -.078], [.021, .009, .01]), .008); d = Math.max(d, -(elip(q, [.031, 1.618, -.094], [.019, .012, .013]))); d = Math.min(d, elip(q, [.076, 1.6, .012], [.009, .028, .017])); d = tron(d, doan(p, K([0, 1.46, .008], [0, 1.55, 0], kieu ? .042 : .05, kieu ? .042 : .05)), .02);
    /* Khối tóc phải khớp hàm toc() trong vp-dang.js: máy vẽ dùng lại công thức này để kẻ chân tóc sắc nét */
    let t; if (!kieu) { t = tron(elip(p, [0, 1.642, .021], [.08, .09, .094]), elip(p, [.012, 1.708, -.036], [.06, .027, .05]), .035); t = tronTru(t, elip(p, [0, 1.584, -.105], [.09, .096, .1]), .008); t = Math.max(t, 1.6 - p[1] + Math.max(0, -p[2]) * .55 - Math.max(0, p[2] - .02) * .7); }
    else { t = elip(p, [0, 1.642, .02], [.088, .098, .101]); if (kieu === 1) { t = tron(t, doan(p, K([0, 1.62, .062], [0, 1.36, .092], .074, .055, 5, 5, { f: .62 })), .04); t = tron(t, doan(q, K([.074, 1.63, .02], [.088, 1.4, .02], .026, .02, 5, 5)), .03); } else t = tron(t, elip(p, [0, 1.7, .092], [.042, .04, .038]), .012); t = tronTru(t, elip(p, [.008, 1.582, -.105], [.08, .102, .096]), .008); if (kieu === 2) t = Math.max(t, 1.565 - p[1] - Math.max(0, p[2]) * .9); }
    return d < t ? [d, 0, 5] : [t, 5, 5];
  };
  /* Đổi khối thành lưới: mỗi ô có mặt đi qua cho một đỉnh ở giữa các chỗ cắt */
  const luoi = (ham, lo, hi, c, ra) => {
    const n = [0, 1, 2].map(k => Math.ceil((hi[k] - lo[k]) / c) + 1), [nx, ny, nz] = n, v = new Float32Array(nx * ny * nz), id = new Int32Array(nx * ny * nz).fill(-1), at = (i, j, k) => i + nx * (j + ny * k), P = (i, j, k) => [lo[0] + i * c, lo[1] + j * c, lo[2] + k * c];
    for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx;) { const d = v[at(i, j, k)] = ham(P(i, j, k))[0], s = Math.max(1, Math.floor(Math.abs(d) / c * .6)); for (let e = 1; e < s && i + e < nx; e++) v[at(i + e, j, k)] = d; i += s; }
    for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
      let s = [0, 0, 0], m = 0; for (let e = 0; e < 12; e++) { const t = e >> 2, a = e & 1, b = e >> 1 & 1, o = [0, 0, 0]; o[(t + 1) % 3] = a; o[(t + 2) % 3] = b; const x = v[at(i + o[0], j + o[1], k + o[2])]; const q = [...o]; q[t] = 1; const y = v[at(i + q[0], j + q[1], k + q[2])]; if (x < 0 !== y < 0) { const f = x / (x - y); m++; for (let r = 0; r < 3; r++) s[r] += o[r] + (r === t ? f : 0); } }
      if (m) { const p = [lo[0] + (i + s[0] / m) * c, lo[1] + (j + s[1] / m) * c, lo[2] + (k + s[2] / m) * c]; id[at(i, j, k)] = ra.dinh(p, ham); }
    }
    for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) { const d = v[at(i, j, k)] < 0; for (let t = 0; t < 3; t++) { const q = [i, j, k]; q[t]++; if (d === v[at(...q)] < 0) continue; const a = (t + 1) % 3, b = (t + 2) % 3, g = (x, y) => { const r = [i, j, k]; r[a] -= x; r[b] -= y; return id[at(...r)]; }, w = [g(1, 1), g(0, 1), g(0, 0), g(1, 0)]; if (w.some(x => x < 0)) continue; d ? ra.i.push(w[0], w[1], w[2], w[0], w[2], w[3]) : ra.i.push(w[0], w[2], w[1], w[0], w[3], w[2]); } }
  };
  const mem = (x, r) => { const t = Math.max(0, Math.min(1, (x + r) / (2 * r))); return t * t * (3 - 2 * t); };
  VP.lamNguoi = (kieu, tho = 1) => {
    const nu = kieu > 0, vay = false, X = XUONG(nu), ds = than(nu, vay), P = [], N = [], B = [], ra = { i: [], dinh: null };
    const ham = p => { let d = 9, g = 9, r = 0, nh = 0; for (const q of ds) { const e = doan(p, q); if (e < g) { g = e; r = q.reg; nh = q.nh; } d = d > 8 ? e : tron(d, e, q.nh === 0 && nh === 0 || q.nh === nh ? q.k : Math.min(q.k, q.nh < 3 && p[1] > 1.3 || q.nh > 2 ? q.k : .004)); } return [d, r, nh]; };
    const noi = (p, xs, kh) => { let b = [xs[0], xs[0], 0]; kh.forEach(([j, h, r], i) => { const t = (p[0] - j[0]) * h[0] + (p[1] - j[1]) * h[1] + (p[2] - j[2]) * h[2], w = mem(t, r); if (w > 0) b = [xs[i], xs[i + 1], w]; }); return b; };
    ra.dinh = (p, h) => {
      const e = .004, d = [0, 1, 2].map(k => { const a = [...p], b = [...p]; a[k] += e; b[k] -= e; return h(a)[0] - h(b)[0]; }), l = Math.hypot(...d) || 1, n = d.map(x => x / l), [, reg, nh] = h(p); let toi = 0; for (const s of [.025, .06, .11]) toi += Math.max(0, s - h([p[0] + n[0] * s, p[1] + n[1] * s, p[2] + n[2] * s])[0]) / s; const ao = Math.max(.25, 1 - toi / 3 * .95);
      let b; const s = p[0] < 0 ? -1 : 1, dau_ = h !== ham; if (dau_) b = reg === 5 && p[1] < 1.52 ? [2, 4, mem(p[1] - 1.44, .1)] : noi(p, [2, 3, 4], [[[0, 1.47, 0], [0, 1, 0], .03], [[0, 1.54, 0], [0, 1, 0], .03]]);
      else if (nh === 1 || nh === 2) { const o = nh === 1 ? 5 : 8, V = X.vai(s); b = noi(p, [2, o, o + 1, o + 2], [[[V[0] + s * .012, V[1] - .035, V[2]], [s * .42, -.9, 0], .06], [X.khuyu(s), [s * .12, -1, 0], .045], [X.co(s), [0, -1, 0], .018]]); }
      else if (nh > 2) { const o = nh === 3 ? 11 : 14; b = noi(p, [0, o, o + 1, o + 2], [[X.hong(s), [0, -1, 0], .075], [X.goi(s), [0, -1, 0], .055], [[0, .1, 0], [0, -1, 0], .03]]); }
      else { b = noi(p, [0, 1, 2, 3], [[[0, 1.02, 0], [0, 1, 0], .06], [[0, 1.18, 0], [0, 1, 0], .06], [[0, 1.47, 0], [0, 1, 0], .03]]); const V = X.vai(s), t = mem((p[0] - V[0] - s * .012) * s * .42 - (p[1] - V[1] + .035) * .9, .06); if (p[1] > 1.3 && t > 0) b = [2, s < 0 ? 5 : 8, t]; if (p[1] < .9) b = [0, s < 0 ? 11 : 14, mem(.9 - p[1], .075)]; }
      P.push(...p, b[2]); N.push(n[0] * 127, n[1] * 127, n[2] * 127, ao * 127); B.push(b[0], b[1], reg, nh); return P.length / 4 - 1;
    };
    luoi(ham, [-.36, -.012, -.21], [.36, 1.52, .19], .0145 * tho, ra); luoi(dau(kieu), [-.125, kieu === 1 ? 1.28 : 1.45, -.13], [.13, 1.79, .19], .0072 * tho, ra);
    return { p: new Float32Array(P), n: new Int8Array(N), b: new Uint8Array(B), i: new Uint32Array(ra.i), X };
  };

  /* ---------- Khớp xương ---------- */
  const tru = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cheo = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], cham = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], don = a => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
  const xoay = (x, y, z) => { const a = Math.cos(x), b = Math.sin(x), c = Math.cos(y), d = Math.sin(y), e = Math.cos(z), f = Math.sin(z); return [[c * e + d * b * f, a * f, -d * e + c * b * f], [-c * f + d * b * e, a * e, d * f + c * b * e], [d * a, -b, c * a]]; }; // ba cột
  const R_ = (R, v) => [0, 1, 2].map(i => R[0][i] * v[0] + R[1][i] * v[1] + R[2][i] * v[2]), RR = (A, B) => B.map(c => R_(A, c));
  const khung = (d, n) => { const z = don(cheo(d, n)); return [d, don(cheo(z, d)), z]; }, chuyen = (A, B) => { const T = [0, 1, 2].map(j => [A[0][j], A[1][j], A[2][j]]); return T.map(c => R_(B, c)); }; // quay khung A sang khung B
  /* Hai đoạn: từ gốc S tới đích T, khuỷu chĩa về cuc. Trả vị trí khớp giữa và đích với tới được */
  const haiDoan = (S, T, a, b, cuc) => { let d = tru(T, S), l = Math.hypot(...d); const m = Math.min(l, (a + b) * .998), u = don(d); const t = (a * a - b * b + m * m) / (2 * m), h = Math.sqrt(Math.max(0, a * a - t * t)), c = don(tru(cuc, u.map(x => x * cham(cuc, u)))); return [[0, 1, 2].map(i => S[i] + u[i] * t + c[i] * h), [0, 1, 2].map(i => S[i] + u[i] * m)]; };
  const dat = (o, k, R, tu, den) => { const q = R_(R, tu); for (let r = 0; r < 3; r++) { o[k * 12 + r * 4] = R[0][r]; o[k * 12 + r * 4 + 1] = R[1][r]; o[k * 12 + r * 4 + 2] = R[2][r]; o[k * 12 + r * 4 + 3] = den[r] - q[r]; } };
  /* t: dáng (28 số, xem VP.DANG). o: chỗ ghi 17 xương x 12 số */
  VP.khop = (X, t, o) => {
    const goc = [t[0], t[1], t[2]], J0 = [0, .94, 0], Rh = xoay(t[3], t[4], 0); dat(o, 0, Rh, J0, goc); const noi = (Rc, pc, jc, j) => { const v = R_(Rc, tru(j, jc)); return [pc[0] + v[0], pc[1] + v[1], pc[2] + v[2]]; };
    const Rs = RR(Rh, xoay(t[5] * .45, t[6] * .4, t[7] * .5)), ps = noi(Rh, goc, J0, [0, 1.02, 0]), Rn = RR(Rs, xoay(t[5] * .55, t[6] * .6, t[7] * .5)), pn = noi(Rs, ps, [0, 1.02, 0], [0, 1.18, 0]), Rc = RR(Rn, xoay(t[8] * .4, t[9] * .4, t[10] * .4)), pc = noi(Rn, pn, [0, 1.18, 0], [0, 1.47, 0]), Rd = RR(Rc, xoay(t[8] * .6, t[9] * .6, t[10] * .6)), pd = noi(Rc, pc, [0, 1.47, 0], [0, 1.54, 0]);
    dat(o, 1, Rs, [0, 1.02, 0], ps); dat(o, 2, Rn, [0, 1.18, 0], pn); dat(o, 3, Rc, [0, 1.47, 0], pc); dat(o, 4, Rd, [0, 1.54, 0], pd);
    DOI.forEach((s, i) => {
      const V = X.vai(s), K1 = X.khuyu(s), C = X.co(s), S = noi(Rn, pn, [0, 1.18, 0], V), T = [t[11 + i * 3], t[12 + i * 3], t[13 + i * 3]], cuc = R_(Rh, [s * .55, -.75, .75]), [E, W] = haiDoan(S, T, Math.hypot(...tru(K1, V)), Math.hypot(...tru(C, K1)), cuc), k = 5 + i * 3, n0 = [0, 0, 1], n1 = don(cheo(cheo(tru(W, S), cuc), tru(W, S)));
      const Ra = chuyen(khung(don(tru(K1, V)), n0), khung(don(tru(E, S)), n1)), Rb = chuyen(khung(don(tru(C, K1)), n0), khung(don(tru(W, E)), n1)); dat(o, k, Ra, V, S); dat(o, k + 1, Rb, K1, E); dat(o, k + 2, RR(Rb, xoay(t[23], 0, 0)), C, W);
      const h = X.hong(s), g = X.goi(s), m = X.mat(s), H = noi(Rh, goc, J0, h), F = [t[17 + i * 3], t[18 + i * 3], t[19 + i * 3]], dn = R_(Rh, [0, .25, -1]), [G, M] = haiDoan(H, F, Math.hypot(...tru(g, h)), Math.hypot(...tru(m, g)), dn), l = 11 + i * 3, w0 = [0, 0, -1], w1 = don(cheo(cheo(tru(M, H), dn), tru(M, H)));
      dat(o, l, chuyen(khung(don(tru(g, h)), w0), khung(don(tru(G, H)), w1)), h, H); dat(o, l + 1, chuyen(khung(don(tru(m, g)), w0), khung(don(tru(M, G)), w1)), g, G); dat(o, l + 2, xoay(t[24 + i], t[4], 0), m, M);
    });
  };
})();
