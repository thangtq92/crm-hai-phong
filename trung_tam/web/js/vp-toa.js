'use strict';
/* Màn Văn phòng, bối cảnh nhiều tầng, phần dựng khối: sàn tầng, vách kính, cột, cây phố, xe, nhà xa. Đơn vị mét; mặt tiền ở z = 0, phố ở z dương, y hướng lên.
   Ba tệp vp-toa-thap.js, vp-toa-co.js, vp-toa-cang.js dùng các hàm này để dựng ba tòa nhà. */
(() => {
  const VP = window.VP, CL = VP.CL, DO = VP.DO;
  /* Cửa ra vào của từng phòng trên mặt bằng gốc (vp-mat-bang.js): [x, z, hướng ra ngoài] */
  const CUA = { gd: [4.9, 7, 1], mkt: [11.8, 7, 1], media: [14.1, 7, 1], it: [24.1, 7, 1], hop2: [26.1, 7, 1], vh: [7.6, 9.6, -1], sale: [11, 9.6, -1], hop1: [25.3, 9.6, -1], tra: [29.3, 9.6, -1], le: [29.3, 9.6, -1] };

  VP.Toa = class extends VP.Dung {
    constructor() { super(); this.ghe = 0; this.vat = []; } // ghe: mức đèn trong nhà rọi tới (0 ngoài trời, 255 trong phòng)
    trong(v, f) { const g = this.ghe; this.ghe = v; f(); this.ghe = g; return this; }
    /* Nâng cả nhóm lên cao y */
    nang(y, f) { const p = this.p.length; f(); for (let i = p + 1; i < this.p.length; i += 3) this.p[i] += y; return this; }
    dat(x, y, z, r, f) { return this.nang(y, () => this.vao(x, z, r, f)); }
    /* Vật chuyển động: o(giờ) trả danh sách [x, y, z, góc]; bong: nửa rộng, nửa dài của bóng dưới gầm */
    dong(o, f, bong) { const a = this.i.length; f(); this.vat.push({ o, bong, i: this.i.splice(a) }); return this; }
    /* Mặt lưới mềm từ các hàng điểm, pháp tuyến tự tính. kin: hàng khép vòng */
    luoiMat(R, cl, m, kin = true) {
      const n = R[0].length, id = R.map(() => []), at = (i, j) => R[Math.max(0, Math.min(R.length - 1, i))][kin ? (j + n) % n : Math.max(0, Math.min(n - 1, j))];
      m = typeof m === 'string' ? [1, 3, 5].map(i => parseInt(m.slice(i, i + 2), 16)) : m;
      R.forEach((h, i) => { for (let j = 0; j < n + (kin ? 1 : 0); j++) { const p = at(i, j), a = at(i + 1, j), b = at(i - 1, j), c = at(i, j + 1), d = at(i, j - 1), e = [0, 1, 2].map(k => a[k] - b[k]), f = [0, 1, 2].map(k => c[k] - d[k]); id[i].push(this.dinh(...p, f[1] * e[2] - f[2] * e[1], f[2] * e[0] - f[0] * e[2], f[0] * e[1] - f[1] * e[0], j / n, i, cl, m)); } });
      for (let i = 0; i < R.length - 1; i++) for (let j = 0; j < id[i].length - 1; j++) { const [a, b, c, d] = [id[i][j], id[i][j + 1], id[i + 1][j], id[i + 1][j + 1]]; this.tam(a, b, c); this.tam(b, d, c); }
      return this;
    }
    dia(x, y, z, r, truc, cl, m, n = 16) { const t = truc[0] ? 0 : 2, s = truc[t]; m = typeof m === 'string' ? [1, 3, 5].map(i => parseInt(m.slice(i, i + 2), 16)) : m; const c = this.dinh(x, y, z, ...truc, 0, 0, cl, m), v = []; for (let i = 0; i <= n; i++) { const a = i / n * 6.2832, p = Math.cos(a) * r, q = Math.sin(a) * r; v.push(t ? this.dinh(x + p, y + q, z, ...truc, 1, 0, cl, m) : this.dinh(x, y + q, z - p, ...truc, 1, 0, cl, m)); } for (let i = 0; i < n; i++) s > 0 ? this.tam(c, v[i], v[i + 1]) : this.tam(c, v[i + 1], v[i]); return this; }

    /* ---------- Phần nhà ---------- */
    /* Sàn một tầng: mặt trên lát đá, mặt dưới là trần có đèn âm */
    san(x0, x1, z0, z1, y, o = {}) {
      const w = x1 - x0, d = z1 - z0, x = (x0 + x1) / 2, z = (z0 + z1) / 2, day = o.day || .3; this.trong(o.ngoai ? 0 : 235, () => this.mat([[x0, y - .012, z0], [x1, y - .012, z0], [x1, y - .012, z1], [x0, y - .012, z1]], [0, 1, 0], o.cl ?? CL.san, o.mau || '#d9d4ca', Math.ceil(w / .9), Math.ceil(d / .9)));
      this.hop(x, y - day, z, w, day - .02, d, CL.son, o.vien || '#e9e6df', { r: 0, tho: 1 }); if (o.tran !== 0) this.trong(200, () => this.mat([[x0, y - day - .006, z0], [x1, y - day - .006, z0], [x1, y - day - .006, z1], [x0, y - day - .006, z1]], [0, -1, 0], CL.tran, '#f4efe6')); return this;
    }
    /* Vách kính theo trục x (doc = false) hoặc trục z. a, b: hai đầu; c: vị trí mặt vách */
    vach(doc, a, b, c, y, h, o = {}) {
      const n = Math.max(1, Math.round((b - a) / (o.buoc || 1.6))), m = o.mau || '#2a3a4c', r = o.r || .06, s = o.sau || .12, cl = o.cl ?? CL.kim, hop = (t, w, y0, k, e) => doc ? this.hop(c, y0, t, e, k, w, cl, m, { r: .004 }) : this.hop(t, y0, c, w, k, e, cl, m, { r: .004 });
      for (let i = o.bo0 ? 1 : 0; i <= n - (o.bo1 ? 1 : 0); i++) hop(a + (b - a) * i / n, r, y, h, s); if (o.ngang !== 0) { hop((a + b) / 2, b - a, y, .06, s * .8); hop((a + b) / 2, b - a, y + h - .06, .06, s * .8); }
      if (!o.trong) for (let i = 0; i < n; i++) { const p = a + (b - a) * i / n + r / 2, q = a + (b - a) * (i + 1) / n - r / 2; this.mat(doc ? [[c, y + h, p], [c, y + h, q], [c, y, q], [c, y, p]] : [[p, y + h, c], [q, y + h, c], [q, y, c], [p, y, c]], doc ? [1, 0, 0] : [0, 0, 1], CL.bong, '#dfeef2', 1, 1, { kinh: 1 }); } return this;
    }
    /* Tường trong nhà, sáng đèn */
    tuong(doc, a, b, c, y, h, m = '#efe9df', o = {}) { return this.trong(o.den ?? 215, () => { const w = b - a, t = (a + b) / 2, d = o.day || .1; doc ? this.hop(c, y, t, d, h, w, o.cl ?? CL.son, m, { r: .004 }) : this.hop(t, y, c, w, h, d, o.cl ?? CL.son, m, { r: .004 }); }); }
    /* Tường sau có cửa sổ lớn nhìn ra trời */
    tuongSau(x0, x1, z, y, h, o = {}) {
      const n = Math.max(1, Math.round((x1 - x0) / 2.3)), b = (x1 - x0) / n, m = o.mau || '#efe9df'; this.tuong(0, x0, x1, z - .06, y, h, m, { cl: o.cl }); if (o.kin) return this;
      for (let i = 0; i < n; i++) { const x = x0 + b * (i + .5), w = b * .66, y0 = y + .85, k = h - 1.35; this.trong(120, () => this.mat([[x - w / 2, y0 + k, z + .004], [x + w / 2, y0 + k, z + .004], [x + w / 2, y0, z + .004], [x - w / 2, y0, z + .004]], [0, 0, 1], CL.den, o.troi || '#8fa9bd')); for (const s of [-1, 0, 1]) this.trong(200, () => this.hop(x + s * w / 2, y0 - .04, z + .03, .05, k + .08, .06, CL.son, o.khung || '#fbfaf7', { r: 0, tho: 1 })); this.trong(200, () => this.hop(x, y0 - .07, z + .05, w + .16, .06, .14, CL.son, o.khung || '#fbfaf7', { r: 0, tho: 1 })); }
      return this;
    }
    /* Lan can kính tay vịn */
    lanCan(doc, a, b, c, y, m = '#C99D3E', h = 1) { const w = b - a, t = (a + b) / 2; doc ? this.hop(c, y + h, t, .05, .045, w, CL.kim, m, { r: .008 }) : this.hop(t, y + h, c, w, .045, .05, CL.kim, m, { r: .008 }); this.mat(doc ? [[c, y + h, a], [c, y + h, b], [c, y + .04, b], [c, y + .04, a]] : [[a, y + h, c], [b, y + h, c], [b, y + .04, c], [a, y + .04, c]], doc ? [1, 0, 0] : [0, 0, 1], CL.bong, '#dfeef2', 1, 1, { kinh: 1 }); return this; }
    /* Giếng thang máy kính và buồng thang. Buồng đứng ở tầng có người đi, không ai đi thì ở tầng trệt */
    thang(bc, o = {}) {
      const { x, z } = bc.thang, w = o.rong || 1.05, H = o.cao, m = o.mau || '#C99D3E', y0 = o.y0 || 0; for (const a of [-1, 1]) for (const b of [-1, 1]) this.hop(x + a * w, y0, z + b * w, .07, H - y0, .07, CL.kim, m, { r: .01 }); for (const t of bc.tang) for (const a of [-1, 1]) this.hop(x + a * w, t.y - .16, z, .06, .1, w * 2, CL.kim, m, { r: 0, tho: 1 }).hop(x, t.y - .16, z + a * w, w * 2, .1, .06, CL.kim, m, { r: 0, tho: 1 });
      return this.dong(() => { const ds = (bc.buong?.() || []).slice(0, 4); return (ds.length ? ds : [0]).map(y => [x, y, z, 0]); }, () => this.trong(255, () => { const q = w - .09; this.hop(0, -.1, 0, q * 2, .1, q * 2, CL.kim, m, { r: .02 }).hop(0, 2.45, 0, q * 2, .12, q * 2, CL.kim, m, { r: .02 }).mat([[-q, 2.44, -q], [q, 2.44, -q], [q, 2.44, q], [-q, 2.44, q]], [0, -1, 0], CL.den, '#ffe9c4').mat([[-q, .01, -q], [q, .01, -q], [q, .01, q], [-q, .01, q]], [0, 1, 0], CL.go, '#8a5f3c'); for (const a of [-1, 1]) for (const b of [-1, 1]) this.hop(a * q, 0, b * q, .05, 2.45, .05, CL.kim, m, { r: 0, tho: 1 }); this.hop(0, .95, -q, q * 2, .05, .05, CL.kim, m, { r: 0, tho: 1 }); }));
    }
    /* Chữ nổi tên công ty, cao h, giữa ở x */
    bien(x, y, z, h, m, tiLe) { const w = h * tiLe; return this.mat([[x - w / 2, y + h, z], [x + w / 2, y + h, z], [x + w / 2, y, z], [x - w / 2, y, z]], [0, 0, 1], CL.bien, m); }

    /* ---------- Cây, phố ---------- */
    tam2(p, t, b, n, cl, m) { const q = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => this.dinh(p[0] + t[0] * i + b[0] * j, p[1] + t[1] * i + b[1] * j, p[2] + t[2] * i + b[2] * j, ...n, i * .5 + .5, j * .5 + .5, cl, m)); this.tam(q[0], q[1], q[2]); this.tam(q[0], q[2], q[3]); this.tam(q[0], q[2], q[1]); this.tam(q[0], q[3], q[2]); }
    /* Khối lá: n chùm rải quanh khối bầu dục rx, ry */
    la_(x, y, z, rx, ry, n, r, m, co = .42) { const M = m.map(v => [1, 3, 5].map(i => parseInt(v.slice(i, i + 2), 16))); for (let i = 0; i < n; i++) { const u = r() * 2 - 1, a = r() * 6.2832, k = .62 + r() * .38, s = Math.sqrt(1 - u * u), d = [Math.cos(a) * s, u, Math.sin(a) * s], p = [x + d[0] * rx * k, y + d[1] * ry * k, z + d[2] * rx * k], e = co * (.7 + r() * .6), b = r() * 6.28, c = r() * 2 - 1, t = [Math.cos(b) * e, c * e * .5, Math.sin(b) * e], q = [-Math.sin(b) * c * e, e * (.75 + r() * .25), Math.cos(b) * c * e]; this.tam2(p, t, q, [d[0], d[1] + .35, d[2]], CL.tan, M[r() * M.length | 0]); } }
    cayPho(x, z, h, R, r, o = {}) { const y = o.y || 0, t = h - R * .9, m = o.la || ['#5f8f4e', '#74a35a', '#4c7d47']; this.ong([[x, y, z], [x + .04, y + t * .5, z], [x + (r() - .5) * .2, y + t, z + (r() - .5) * .2]], .09 + h * .008, CL.go, '#7a6350', 7); for (let i = 0; i < 4; i++) { const a = i * 1.7 + r(), l = R * .55; this.ong([[x, y + t * .82, z], [x + Math.cos(a) * l, y + t + R * .35, z + Math.sin(a) * l]], .04, CL.go, '#7a6350', 5); } this.la_(x, y + t + R * .55, z, R, R * (o.det || .82), o.n || 150, r, m, R * .24); return this; }
    /* Cọ cảnh ven nước */
    co(x, z, h, r, y = 0) { const X = [[x, y, z], [x + .1, y + h * .5, z], [x + .3, y + h, z]]; this.ong(X, .13, CL.go, '#9a846a', 8); for (let i = 0; i < 15; i++) this.la(x + .3, y + h, z, i * 2.4 + r(), 1.7 + r() * .7, .42, .9 - r() * .8, 1.5 + r() * .5, r() < .5 ? '#5d8f52' : '#3f7446', .35); return this; }
    /* Bồn cây: thành đá, bụi lá */
    bon(x, y, z, w, d, r, o = {}) { const h = o.h ?? .45; this.hop(x, y, z, w, h, d, o.cl ?? CL.da, o.mau || '#ddd6c8', { r: .02 }); const k = Math.max(3, Math.round(w * d * (o.day || 9))), b = o.cao || .55; for (let i = 0; i < k; i++) this.la_(x + (r() - .5) * (w - .25), y + h + b * .35, z + (r() - .5) * (d - .2), .3, b * .6, 7, r, o.la || ['#4f8148', '#6b9b55', '#3d6e42', '#86ac62'], .2); return this; }
    /* Xe con, đầu xe hướng +z */
    xe(m, o = {}) {
      const vong = (z, w, y0, y1, e = .55) => Array.from({ length: 20 }, (_, j) => { const a = j / 20 * 6.2832, c = Math.cos(a), s = Math.sin(a), g = v => Math.sign(v) * Math.abs(v) ** e; return [g(c) * w, (y0 + y1) / 2 + g(s) * (y1 - y0) / 2, z]; }), k = o.dai || 1, S = (ds, cl, mm, e) => this.luoiMat(ds.map(([z, w, a, b]) => vong(z * k, w, a, b, e)), cl, mm);
      S([[-2.44, .3, .5, .7], [-2.42, .74, .4, .82], [-2.25, .88, .28, .96], [-1.5, .94, .22, 1.0], [-.3, .95, .2, .98], [.8, .94, .2, .95], [1.6, .92, .22, .87], [2.15, .85, .26, .77], [2.4, .7, .34, .66], [2.43, .3, .42, .58]], CL.xe, m, .5);
      S([[-1.95, .5, .9, .96], [-1.2, .67, .86, 1.36], [-.7, .69, .86, 1.44], [0, .69, .86, 1.45], [.45, .67, .86, 1.36], [1.25, .6, .84, .92]], CL.guong, '#141b24', .62); S([[-1.18, .3, 1.33, 1.375], [-1.1, .52, 1.33, 1.4], [-.6, .56, 1.39, 1.475], [0, .56, 1.4, 1.48], [.38, .52, 1.33, 1.41], [.44, .3, 1.34, 1.37]], CL.xe, m, .8);
      for (const s of [-1, 1]) { for (const z of [-1.42, 1.45]) { this.ong([[s * .74, .33, z * k], [s * .95, .33, z * k]], .33, CL.son, '#15171a', 18).dia(s * .952, .33, z * k, .33, [s, 0, 0], CL.son, '#15171a').dia(s * .958, .33, z * k, .22, [s, 0, 0], CL.kim, '#cfd4da'); } this.hop(s * .62, .58, 2.33 * k, .34, .09, .12, CL.den, '#fff3dc', { r: .02 }).hop(s * .62, .66, -2.38 * k, .36, .07, .1, CL.den, '#e2453a', { r: .02 }).hop(s * .955, .5, 0, .012, .03, 2.6 * k, CL.kim, '#cfd4da', { r: 0, tho: 1 }); } return this;
    }
    denDuong(x, z, h = 5, m = '#33404f') { this.tru(x, 0, z, .07, h, CL.kim, m, 10, .05).hop(x, h, z, .5, .07, .5, CL.kim, m, { r: .02 }).hop(x, h - .22, z, .3, .2, .3, CL.den, '#ffe6b8', { r: .04 }); return this; }
    /* Nhà ở xa: khối trơn có lưới cửa sổ do phần tô vẽ */
    nha(x, z, w, d, h, m = '#c9d2da') { this.hop(x, 0, z, w, h, d, CL.xa, m, { r: .05 }); if (h > 16) this.hop(x + w * .1, h, z, w * .5, 1.6, d * .5, CL.son, m, { r: 0, tho: 1 }); return this; }
    /* Mặt đất chia lưới dày dần về gần tòa nhà để bóng chân nhà mịn */
    dat_(x0, x1, z0, z1, y, cl, m, o = 1.2) { return this.mat([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], [0, 1, 0], cl, m, Math.min(90, Math.ceil((x1 - x0) / o)), Math.min(60, Math.ceil((z1 - z0) / o))); }
    xong() { return { ...super.xong(), vat: this.vat }; }
  };

  /* Từ khai báo chỗ đặt phòng ra bảng dời phòng và mọi điểm đi lại. bc.phong: {mã: [mép trái x, mặt trước z, số tầng, quay 180 độ?]} */
  VP.datPhong = bc => {
    const K = VP.KHU, doi = new Float32Array(128); for (const k of [K.hanh, K.bao]) doi[k * 8 + 1] = -999; bc.doi = doi; bc.cua = {};
    for (const p of VP.PHONG) { const [X, Zf, t, q] = bc.phong[p.id], [a, b, c, d] = p.o, y = bc.tang[t].y, k = K[p.id] * 8; doi.set(q ? [X + c, y, Zf + b, Math.PI, bc.tang[t].tran || 2.8] : [X - a, y, Zf - d, 0, bc.tang[t].tran || 2.8], k); }
    /* Phòng chờ nằm cùng khối với lễ tân nên khai cùng một chỗ đặt */
    bc.ngoai = (k, x, z, y = 0) => { const o = k * 8, c = Math.cos(doi[o + 3]), s = Math.sin(doi[o + 3]); return [x * c + z * s + doi[o], y + doi[o + 1], -x * s + z * c + doi[o + 2]]; };
    bc.vao = (k, X, Z) => { const o = k * 8, c = Math.cos(doi[o + 3]), s = Math.sin(doi[o + 3]); X -= doi[o]; Z -= doi[o + 2]; return [X * c - Z * s, X * s + Z * c]; };
    for (const id in CUA) { const [x, z, h] = CUA[id], k = K[id], q = bc.phong[id][3]; bc.cua[k] = { trong: [x, z - h * .4], ngoai: bc.ngoai(k, x, z + h * .55), hanh: h > 0 !== !!q ? bc.hanhTruoc : bc.hanhSau, tang: bc.phong[id][2] }; }
    /* Khung của phòng ở ngoài: [x0, y0, z sau, x1, y1, z trước] */
    bc.hop = id => { const p = VP.PHONG.find(p => p.id === id), k = K[id], u = bc.ngoai(k, p.o[0], p.o[1]), v = bc.ngoai(k, p.o[2], p.o[3]), t = bc.tang[bc.phong[id][2]]; return [Math.min(u[0], v[0]), t.y, Math.min(u[2], v[2]), Math.max(u[0], v[0]), t.y + t.h, Math.max(u[2], v[2])]; };
    return bc;
  };
  /* Biển tên công ty: chữ trắng trên nền trong, màu lấy ở chỗ gắn biển */
  VP.bienTen = (ten, font) => { const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = 1024; c.height = 128; let co = 92; do { g.font = `${font.replace('$', co)}`; co -= 2; } while (g.measureText(ten).width > 1000 && co > 20); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(ten, 512, 68); return c; };
})();
