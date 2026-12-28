'use strict';
/* Màn Văn phòng, phần 1: bộ dựng khối. Mọi đồ vật trong văn phòng ghép từ các khối ở đây, đơn vị mét, y hướng lên, z hướng về phía người xem.
   Chạy được cả ngoài trình duyệt: ban-cat/nuong-van-phong.js dùng đúng tệp này để tính trước ánh sáng, nên thứ tự các đỉnh phải luôn như nhau. */
(() => {
  const VP = window.VP ||= {};
  /* Chất liệu, khớp với phần tô ở vp-canh.js */
  VP.CL = { son: 0, go: 1, tham: 2, san: 3, vai: 4, kim: 5, bong: 6, la: 7, den: 8, man: 9, phim: 10, giay: 11, van: 12, tranh: 13, led: 14 };
  VP.rd = hat => () => { hat = hat + 0x6D2B79F5 | 0; let t = Math.imul(hat ^ hat >>> 15, 1 | hat); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const mau = m => typeof m === 'string' ? [1, 3, 5].map(i => parseInt(m.slice(i, i + 2), 16)) : m;

  VP.Dung = class {
    constructor() { this.p = []; this.u = []; this.n = []; this.c = []; this.i = []; this.g = []; this.m = [[1, 0, 0, 0]]; this.can = []; this.ghe = 255; this.o = []; this.ph = 0; } // ph: khối hiện tại thuộc phòng số mấy (VP.KHU), để bối cảnh khác dời cả phòng đi chỗ khác
    get nv() { return this.p.length / 3; }
    /* Đặt gốc mới tại (x, z), quay r quanh trục đứng */
    vao(x, z, r = 0, lam) { const [c, s, X, Z] = this.m.at(-1), a = Math.cos(r), b = Math.sin(r); this.m.push([c * a - s * b, s * a + c * b, X + x * c + z * s, Z - x * s + z * c]); lam(); this.m.pop(); return this; }
    ra(x, z) { const [c, s, X, Z] = this.m.at(-1); return [X + x * c + z * s, Z - x * s + z * c]; }
    huong(r = 0) { const [c, s] = this.m.at(-1); return Math.atan2(s, c) + r; }
    dinh(x, y, z, nx, ny, nz, u, v, cl, m) {
      const [c, s, X, Z] = this.m.at(-1), l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l;
      this.p.push(X + x * c + z * s, y, Z - x * s + z * c); this.n.push((nx * c + nz * s) * 127, ny * 127, (-nx * s + nz * c) * 127, cl); this.u.push(u, v); this.c.push(m[0], m[1], m[2], this.ghe); this.o.push(this.ph); return this.nv - 1;
    }
    tam(a, b, c, kinh) { (kinh ? this.g : this.i).push(a, b, c); }
    /* Chỗ người không đi qua được */
    chan(x, z, w, d, le = 0) { const q = [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]].map(([a, b]) => this.ra(x + a, z + b)), X = q.map(k => k[0]), Z = q.map(k => k[1]); this.can.push([Math.min(...X) - le, Math.min(...Z) - le, Math.max(...X) + le, Math.max(...Z) + le]); return this; }
    /* Hộp cạnh vát: tâm (x, z), đáy ở y. r = độ vát; o.luoi = cạnh ô lưới ở mặt trên để bóng đổ mịn */
    hop(x, y, z, w, h, d, cl, m, o = {}) {
      m = mau(m); const r = Math.min(o.r ?? .006, w / 2.01, h / 2.01, d / 2.01), X = w / 2, Y = h / 2, Z = d / 2, cy = y + Y, truc = [X, Y, Z], dau = [], doc = w >= d ? (w >= h ? 0 : 1) : d >= h ? 2 : 1;
      if (o.tren) o.tren = mau(o.tren);
      for (let t = 0; t < 3; t++) for (const s of [-1, 1]) {
        const a = (t + 1) % 3, b = (t + 2) % 3, n = [0, 0, 0]; n[t] = s; if (o.bo && o.bo.includes(t * 2 + (s > 0 ? 1 : 0))) { dau.push(null); continue; }
        const g = o.luoi && t === 1 && s > 0 ? o.luoi : 1e9, na = Math.max(1, Math.round(truc[a] * 2 / g)), nb = Math.max(1, Math.round(truc[b] * 2 / g)), id = [], mm = t === 1 && s > 0 && o.tren || m;
        for (let j = 0; j <= nb; j++) for (let i = 0; i <= na; i++) {
          const q = [0, 0, 0]; q[t] = s * truc[t]; q[a] = (truc[a] - r) * (2 * i / na - 1); q[b] = (truc[b] - r) * (2 * j / nb - 1);
          const ua = doc === b ? q[b] : q[a], ub = doc === b ? q[a] : q[b]; id.push(this.dinh(x + q[0], cy + q[1], z + q[2], ...n, ua + (o.u || 0), ub + s * .37 + t * .71 + (o.v || 0), cl, mm));
        }
        for (let j = 0; j < nb; j++) for (let i = 0; i < na; i++) { const k = j * (na + 1) + i, [p, q, v, e] = [id[k], id[k + 1], id[k + na + 2], id[k + na + 1]]; if (s > 0) { this.tam(p, q, v); this.tam(p, v, e); } else { this.tam(p, v, q); this.tam(p, e, v); } }
        dau.push({ g: [id[0], id[na], id[nb * (na + 1) + na], id[nb * (na + 1)]] });
      }
      if (r > 0 && !o.tho) {
        const goc = (t, s, sa, sb) => { const f = dau[t * 2 + (s > 0 ? 1 : 0)]; return f && f.g[sa < 0 ? (sb < 0 ? 0 : 3) : (sb < 0 ? 1 : 2)]; };
        for (let t = 0; t < 3; t++) { const a = (t + 1) % 3, b = (t + 2) % 3; // cạnh chạy dọc trục t, giữa mặt a và mặt b
          for (const sa of [-1, 1]) for (const sb of [-1, 1]) { const A0 = goc(a, sa, sb, -1), A1 = goc(a, sa, sb, 1), B0 = goc(b, sb, -1, sa), B1 = goc(b, sb, 1, sa); if ([A0, A1, B0, B1].some(k => k == null)) continue; if (sa * sb > 0) { this.tam(A0, B1, B0); this.tam(A0, A1, B1); } else { this.tam(A0, B0, B1); this.tam(A0, B1, A1); } } }
        for (const sx of [-1, 1]) for (const sy of [-1, 1]) for (const sz of [-1, 1]) { const q = [goc(0, sx, sy, sz), goc(1, sy, sz, sx), goc(2, sz, sx, sy)]; if (q.some(k => k == null)) continue; sx * sy * sz > 0 ? this.tam(...q) : this.tam(q[0], q[2], q[1]); }
      }
      return this;
    }
    /* Khối tròn xoay: nét [bán kính, cao], n cạnh */
    xoay(x, z, net, n, cl, m, o = {}) {
      m = mau(m); const id = []; let v = 0;
      net.forEach(([r, y], k) => {
        const a = net[Math.max(0, k - 1)], b = net[Math.min(net.length - 1, k + 1)]; let nr = b[1] - a[1], ny = a[0] - b[0]; if (o.trong) { nr = -nr; ny = -ny; } if (k) v += Math.hypot(r - net[k - 1][0], y - net[k - 1][1]);
        for (let i = 0; i <= n; i++) { const g = i / n * Math.PI * 2, c = Math.cos(g), s = Math.sin(g); id.push(this.dinh(x + r * c, y, z + r * s, nr * c, ny, nr * s, i / n * 6.283 * Math.max(r, .05), v, cl, m)); }
      });
      for (let k = 0; k < net.length - 1; k++) for (let i = 0; i < n; i++) { const a = id[k * (n + 1) + i], b = id[k * (n + 1) + i + 1], c = id[(k + 1) * (n + 1) + i], d = id[(k + 1) * (n + 1) + i + 1]; if (o.trong) { this.tam(a, b, c); this.tam(b, d, c); } else { this.tam(a, c, b); this.tam(b, c, d); } }
      return this;
    }
    tru(x, y, z, r, h, cl, m, n = 14, r2 = r) { const v = Math.min(.006, r * .3, h * .3); this.xoay(x, z, [[r, y], [r2, y + h - v]], n, cl, m); return this.xoay(x, z, [[r2, y + h - v], [r2 - v, y + h], [0, y + h]], n, cl, m); }
    /* Khối mềm: đệm, gối, mặt ghế. e nhỏ thì vuông, e gần 1 thì tròn */
    mem(x, y, z, w, h, d, cl, m, e = .35, o = {}) {
      m = mau(m); const nu = o.n || 16, nv = o.k || 8, id = [], sg = (v, k) => Math.sign(v) * Math.abs(v) ** k, c = Math.cos(o.nga || 0), s = Math.sin(o.nga || 0), cy = y + h / 2;
      for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
        const a = i / nu * Math.PI * 2, b = (j / nv - .5) * Math.PI, cb = Math.cos(b), sb = Math.sin(b), ca = Math.cos(a), sa = Math.sin(a), q = [w / 2 * sg(cb, e) * sg(ca, e), h / 2 * sg(sb, e), d / 2 * sg(cb, e) * sg(sa, e)], n = [sg(cb, 2 - e) * sg(ca, 2 - e) / w, sg(sb, 2 - e) / h, sg(cb, 2 - e) * sg(sa, 2 - e) / d];
        if (o.cong) q[2] += o.cong * (q[0] * 2 / w) ** 2; // lưng ghế ôm người
        const t = v => [v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c], Q = t(q), N = t(n); id.push(this.dinh(x + Q[0], cy + Q[1], z + Q[2], ...N, q[0], q[2] + q[1], cl, m));
      }
      for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, k = a + nu + 1, l = k + 1; this.tam(id[a], id[k], id[b]); this.tam(id[b], id[k], id[l]); }
      return this;
    }
    /* Ống tròn theo đường gấp khúc [[x, y, z]...] */
    ong(ds, r, cl, m, n = 8) {
      m = mau(m); const id = []; let t0 = null, a = null, v = 0;
      ds.forEach((q, k) => {
        const A = ds[Math.max(0, k - 1)], B = ds[Math.min(ds.length - 1, k + 1)], l = Math.hypot(B[0] - A[0], B[1] - A[1], B[2] - A[2]) || 1, t = [0, 1, 2].map(i => (B[i] - A[i]) / l);
        if (!t0) a = Math.abs(t[1]) > .9 ? [1, 0, 0] : [0, 1, 0]; const dt = a[0] * t[0] + a[1] * t[1] + a[2] * t[2]; a = a.map((x, i) => x - dt * t[i]); const la = Math.hypot(...a); a = a.map(x => x / la); t0 = t;
        const b = [t[1] * a[2] - t[2] * a[1], t[2] * a[0] - t[0] * a[2], t[0] * a[1] - t[1] * a[0]]; if (k) v += Math.hypot(...[0, 1, 2].map(i => q[i] - ds[k - 1][i]));
        for (let i = 0; i <= n; i++) { const g = i / n * Math.PI * 2, c = Math.cos(g), s = Math.sin(g), w = [0, 1, 2].map(j => a[j] * c + b[j] * s); id.push(this.dinh(q[0] + w[0] * r, q[1] + w[1] * r, q[2] + w[2] * r, ...w, v, i / n, cl, m)); }
      });
      for (let k = 0; k < ds.length - 1; k++) for (let i = 0; i < n; i++) { const p = id[k * (n + 1) + i], q = id[k * (n + 1) + i + 1], s = id[(k + 1) * (n + 1) + i], t = id[(k + 1) * (n + 1) + i + 1]; this.tam(p, q, s); this.tam(q, t, s); }
      return this;
    }
    /* Mặt phẳng nằm hay đứng theo bốn góc, chia lưới na x nb; uv chạy 0..1 nhân o.uv */
    mat(q, n, cl, m, na = 1, nb = 1, o = {}) {
      m = mau(m); const id = [], uv = o.uv || [0, 0, 1, 1], kinh = o.kinh;
      for (let j = 0; j <= nb; j++) for (let i = 0; i <= na; i++) { const a = i / na, b = j / nb, w = [(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b], P = [0, 1, 2].map(k => q[0][k] * w[0] + q[1][k] * w[1] + q[2][k] * w[2] + q[3][k] * w[3]); id.push(this.dinh(...P, ...n, uv[0] + (uv[2] - uv[0]) * a, uv[1] + (uv[3] - uv[1]) * b, cl, m)); }
      const e = [0, 1, 2].map(k => q[1][k] - q[0][k]), f = [0, 1, 2].map(k => q[3][k] - q[0][k]), thuan = (e[1] * f[2] - e[2] * f[1]) * n[0] + (e[2] * f[0] - e[0] * f[2]) * n[1] + (e[0] * f[1] - e[1] * f[0]) * n[2] > 0;
      for (let j = 0; j < nb; j++) for (let i = 0; i < na; i++) { const a = id[j * (na + 1) + i], b = a + 1, c = a + na + 2, d = a + na + 1; if (thuan) { this.tam(a, b, c, kinh); this.tam(a, c, d, kinh); } else { this.tam(a, c, b, kinh); this.tam(a, d, c, kinh); } }
      return this;
    }
    /* Tấm phẳng viền cong (mặt bàn họp, thảm tròn): các điểm viền ngược chiều kim đồng hồ nhìn từ trên */
    phang(vien, y, h, cl, m, vong = 5) {
      m = mau(m); const n = vien.length, cx = vien.reduce((s, q) => s + q[0], 0) / n, cz = vien.reduce((s, q) => s + q[1], 0) / n, id = [];
      for (let k = 0; k <= vong; k++) for (const [x, z] of vien) { const t = k / vong * .995; id.push(this.dinh(cx + (x - cx) * t, y + h, cz + (z - cz) * t, 0, 1, 0, x * t, z * t, cl, m)); }
      const day = []; for (const yy of [y + h * .8, y]) vien.forEach(([x, z], i) => { const a = vien[(i + n - 1) % n], b = vien[(i + 1) % n], nx = b[1] - a[1], nz = a[0] - b[0], s = (nx * (x - cx) + nz * (z - cz)) > 0 ? 1 : -1; day.push(this.dinh(x, yy, z, nx * s, yy > y ? .3 * Math.hypot(nx, nz) : -.2, nz * s, i * .2, yy, cl, m)); });
      const noi = (A, B) => { for (let i = 0; i < n; i++) { const j = (i + 1) % n, [a, b, c, d] = [A(i), A(j), B(i), B(j)]; const P = k => [this.p[k * 3], this.p[k * 3 + 1], this.p[k * 3 + 2]], e = P(b).map((v, k) => v - P(a)[k]), f = P(c).map((v, k) => v - P(a)[k]), N = [this.n[c * 4], this.n[c * 4 + 1], this.n[c * 4 + 2]], th = (e[1] * f[2] - e[2] * f[1]) * N[0] + (e[2] * f[0] - e[0] * f[2]) * N[1] + (e[0] * f[1] - e[1] * f[0]) * N[2] > 0; th ? (this.tam(a, b, c), this.tam(b, d, c)) : (this.tam(a, c, b), this.tam(b, c, d)); } };
      for (let k = 0; k < vong; k++) noi(i => id[k * n + i], i => id[(k + 1) * n + i]); noi(i => id[vong * n + i], i => day[i]); noi(i => day[i], i => day[n + i]); return this;
    }
    /* Lá cây: gốc, hướng, dài, rộng, độ rủ. Hai mặt */
    la(x, y, z, g, len, w, dung, ru, m, gap = .25) {
      m = mau(m); const k = 5, c = Math.cos(g), s = Math.sin(g), id = [[], []];
      for (const mat of [0, 1]) for (let i = 0; i <= k; i++) { const t = i / k, a = dung - ru * t, r = len * t, X = r * Math.cos(dung - ru * t * .5), Y = r * Math.sin(dung - ru * t * .5), b = w * Math.sin(Math.PI * Math.min(1, t * .93 + .07) ** .8) * .5; for (const e of [-1, 0, 1]) { const q = [X * c - e * b * s, Y + Math.abs(e) * b * gap, X * s + e * b * c], f = mat ? -1 : 1, ng = -Math.sin(a), nd = Math.cos(a); id[mat].push(this.dinh(x + q[0], y + q[1], z + q[2], f * (ng * c + e * gap * s), f * nd, f * (ng * s - e * gap * c), t, e * .5 + .5, VP.CL.la, m)); } }
      for (const mat of [0, 1]) for (let i = 0; i < k; i++) for (const e of [0, 1]) { const a = id[mat][i * 3 + e], b = id[mat][i * 3 + e + 1], p = id[mat][i * 3 + e + 3], q = id[mat][i * 3 + e + 4]; mat ? (this.tam(a, p, b), this.tam(b, p, q)) : (this.tam(a, b, p), this.tam(b, q, p)); }
      return this;
    }
    xong() { return { p: new Float32Array(this.p), u: new Float32Array(this.u), n: new Int8Array(this.n), c: new Uint8Array(this.c), i: new Uint32Array(this.i), g: new Uint32Array(this.g), can: this.can, o: new Uint8Array(this.o), nv: this.nv }; }
  };
})();
