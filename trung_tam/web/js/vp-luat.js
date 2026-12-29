'use strict';
/* Màn Văn phòng, phần 9: ai đứng ngồi ở đâu, đi đường nào. Mỗi lần đi đều có lý do thật: khung màn cho biết từng người
   đang ở phòng nào (theo màn CRM đang mở, xem vp-phong.js), đổi phòng thì đi sang. Không có đi lại, họp, nghỉ ngẫu nhiên. */
(() => {
  const VP = window.VP, O = .2, NX = Math.round(VP.RONG / O), NZ = Math.round(VP.SAU / O), P2 = Math.PI * 2, gocGan = (a, b, k) => { let d = (b - a) % P2; if (d > Math.PI) d -= P2; if (d < -Math.PI) d += P2; return a + d * k; }, m2 = x => x * x * (3 - 2 * x);
  const TOC = [[.012, .01, .01], [.032, .017, .012], [.055, .03, .018]], DA = [[.70, .44, .32], [.65, .395, .28], [.75, .49, .37]];
  const boDau = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').trim();
  VP.phongCua = ten => { const t = ' ' + boDau(ten).replace(/^phong /, '') + ' '; if (!t.trim()) return null; return VP.PHONG.find(p => p.khop?.some(k => k.length < 4 ? t.includes(' ' + k + ' ') : t.includes(k)))?.id || null; };
  const bam = s => { let h = 7; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0; return h; };

  VP.Luat = class {
    constructor(canh) {
      this.c = canh; this.thangNay = new Date().getMonth() + 1; this.ds = []; this.gio = 0; this.luoi_ = {}; const L = this.luoi = new Uint8Array(NX * NZ), n = .19; for (const [a, b, c, d] of canh.can) for (let j = Math.max(0, Math.floor((b - n) / O)); j <= Math.min(NZ - 1, (d + n) / O); j++) for (let i = Math.max(0, Math.floor((a - n) / O)); i <= Math.min(NX - 1, (c + n) / O); i++) { const x = (i + .5) * O, z = (j + .5) * O; if (x > a - n && x < c + n && z > b - n && z < d + n) L[j * NX + i] = 1; }
      for (const g of canh.dung) g.ai = null; canh.ghe.forEach((g, i) => { g.i = i; g.ai = g.chu = null; if (g.loai === 'ban') L[(g.z / O | 0) * NX + (g.x / O | 0)] ||= 2; });
    }
    trongO(x, z) { return x > 0 && z > 0 && x < VP.RONG && z < VP.SAU && this.luoi[(z / O | 0) * NX + (x / O | 0)] !== 1; }
    thang(a, b) { const d = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(d / .08); for (let i = 0; i <= n; i++) if (!this.trongO(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) return false; return true; }
    ganO(x, z) { const i0 = Math.max(0, Math.min(NX - 1, x / O | 0)), j0 = Math.max(0, Math.min(NZ - 1, z / O | 0)); for (let r = 0; r < 14; r++) { let t = -1, m = 1e9; for (let j = Math.max(0, j0 - r); j <= Math.min(NZ - 1, j0 + r); j++) for (let i = Math.max(0, i0 - r); i <= Math.min(NX - 1, i0 + r); i++) { if (this.luoi[j * NX + i] === 1) continue; const d = ((i + .5) * O - x) ** 2 + ((j + .5) * O - z) ** 2; if (d < m) { m = d; t = j * NX + i; } } if (t >= 0) return t; } return j0 * NX + i0; }
    /* Tìm đường ngắn nhất tránh tường, bàn, rồi nắn thẳng */
    duong(x0, z0, x1, z1) {
      const s = this.ganO(x0, z0), e = this.ganO(x1, z1), g = this._g ||= new Float32Array(NX * NZ), cha = this._c ||= new Int32Array(NX * NZ); g.fill(1e9); g[s] = 0; cha[s] = -1; const ex = e % NX, ez = e / NX | 0, h = k => { const a = Math.abs(k % NX - ex), b = Math.abs((k / NX | 0) - ez); return Math.max(a, b) + .414 * Math.min(a, b); }, dong = [[h(s), s]];
      const day = v => { let i = dong.push(v) - 1; while (i) { const p = i - 1 >> 1; if (dong[p][0] <= v[0]) break; dong[i] = dong[p]; i = p; } dong[i] = v; }, lay = () => { const r = dong[0], v = dong.pop(); if (dong.length) { let i = 0; for (;;) { let k = 2 * i + 1; if (k >= dong.length) break; if (k + 1 < dong.length && dong[k + 1][0] < dong[k][0]) k++; if (dong[k][0] >= v[0]) break; dong[i] = dong[k]; i = k; } dong[i] = v; } return r; };
      while (dong.length) { const [f, k] = lay(); if (k === e) break; if (f > g[k] + h(k) + 1e-3) continue; const x = k % NX, z = k / NX | 0; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { if (!a && !b) continue; const u = x + a, v = z + b; if (u < 0 || v < 0 || u >= NX || v >= NZ) continue; const t = v * NX + u; if (this.luoi[t] === 1 || a && b && (this.luoi[z * NX + u] === 1 || this.luoi[v * NX + x] === 1)) continue; let gia = a && b ? 1.414 : 1; if (this.luoi[t] === 2) gia += 3; if (this.luoi[Math.min(NZ - 1, v + 1) * NX + u] === 1 || this.luoi[Math.max(0, v - 1) * NX + u] === 1 || this.luoi[v * NX + Math.min(NX - 1, u + 1)] === 1 || this.luoi[v * NX + Math.max(0, u - 1)] === 1) gia += .7; const m = g[k] + gia; if (m < g[t] - 1e-4) { g[t] = m; cha[t] = k; day([m + h(t), t]); } } }
      if (g[e] > 1e8) return null; const o = []; for (let k = e; k >= 0; k = cha[k]) o.push([(k % NX + .5) * O, ((k / NX | 0) + .5) * O]); o.reverse(); const ra = [o[0]]; let i = 0; while (i < o.length - 1) { let j = Math.min(o.length - 1, i + 40); while (j > i + 1 && !this.thang(o[i], o[j])) j--; ra.push(o[j]); i = j; } return ra;
    }
    /* Bo tròn góc đường đi để rẽ lượn chứ không gập; chỗ sát tường thì giữ góc cũ */
    uon(d) { for (let l = 0; l < 3 && d && d.length > 2; l++) { const o = [d[0]]; for (let i = 1; i < d.length - 1; i++) { const [a, b, c] = [d[i - 1], d[i], d[i + 1]], g = (p, q) => { const n = Math.hypot(q[0] - p[0], q[1] - p[1]), k = Math.min(.25, .45 / (l + 1) / (n || 1)); return [q[0] + (p[0] - q[0]) * k, q[1] + (p[1] - q[1]) * k]; }, u = g(a, b), v = g(c, b); this.thang(u, v) ? o.push(u, v) : o.push(b); } o.push(d.at(-1)); d = o; } return d; }
    /* Danh sách người của lượt này: {id, ph: phòng mình, o: phòng đang ở, nu, that, kieu}. Người không đổi phòng thì giữ nguyên chỗ */
    dat(ds) {
      const cu = new Map(this.ds.map(p => [p.id, p])), ghe = this.c.ghe, moi = []; for (const p of this.ds) if (!ds.some(n => n.id === p.id && n.ph === p.ph)) { this.tra(p); if (p.ghe) p.ghe.chu = null; cu.delete(p.id); }
      for (const n of ds) {
        let p = cu.get(n.id); if (!p) { const h = bam(n.id), nu = n.nu, k = h >>> 3; p = { id: n.id, ph: n.ph, ghe: ghe.find(g => g.loai === 'ban' && g.ph === n.ph && !g.chu && !g.ai) || null, h: h % 997 / 50, kieu: nu ? n.kieu || 1 + k % 2 : 0, ti: (nu ? .925 : .99) + h % 7 * .008, toc: TOC[nu ? (k >> 5) % 3 : 0], da: DA[(k >> 7) % 3], x: 0, z: 0, y: 0, r: 0, dang: null, pha: 0 }; if (p.ghe) p.ghe.chu = p; }
        p.that = n.that; Object.assign(p, n.mac || VP.dongPhuc(n.ph, n.nu, this.thangNay, p.h)); if (n.anh !== p.anh) { p.anh = n.anh; if (n.anh) VP.sacAnh(n.anh, n.oAnh).then(k => { if (k && p.anh === n.anh) { p.da = k.da; p.toc = k.toc; if (n.nu && k.dai != null) p.kieu = k.dai ? 1 : 2; } }); } moi.push(p); if (p.o === n.o) continue; this.tra(p); p.o = n.o; const c = this.cho(n.o, p); c.goc.ai = p; p.noi = c; cu.has(n.id) ? this.toi(p, c) : this.datNgay(p, c);
      }
      this.ds = moi;
    }
    tra(p) { if (p.noi?.goc.ai === p) p.noi.goc.ai = null; p.noi = null; }
    /* Chỗ cho một người ở phòng ph: bàn mình, rồi bàn trống, ghế, chỗ đứng, cuối cùng là khoảng sàn trống */
    cho(ph, p) {
      const ngoi = (g, kd) => ({ goc: g, x: g.x, z: g.z, r: g.r, ra: g.ra, ngoi: 1, kd }), dung = (d, kd) => ({ goc: d, x: d.x, z: d.z, r: d.r, kd }), KD = { ban: 'go', hop: p.h % 2 < 1 ? 'nghe' : 'hop', nghi: 'thu' };
      if (ph === p.ph && p.ghe) return ngoi(p.ghe, 'go'); for (const loai of ['ban', 'hop', 'nghi']) { const g = this.c.ghe.find(g => g.ph === ph && g.loai === loai && !g.ai && !g.chu); if (g) return ngoi(g, KD[loai]); }
      const d = this.c.dung.find(d => d.ph === ph && !d.ai && !['cua', 'pha'].includes(d.viec)); if (d) return dung(d, { uong: 'uong', quay: 'quay', dong: 'dong' }[d.viec] || 'dung'); const o = this.san(ph); return dung(o.find(d => !d.ai) || { ...o[p.h * 50 % o.length | 0] }, 'dung');
    }
    /* Các điểm đứng được trên sàn của một phòng, cách bàn ghế và cách nhau. Phòng chờ thông với sảnh nên dùng thêm sảnh khi đông */
    san(ph) {
      return this.luoi_[ph] ||= (() => { const ra = [], vung = ph === 'tra' ? [[26.8, 10, 30.6, 15.2], [20.8, 17.9, 31.2, 19.4]] : [(this.c.phong || VP.PHONG).find(p => p.id === ph).o]; for (const [a, b, c, d] of vung) for (let z = b + .7; z < d - .5; z += .95) for (let x = a + .7; x < c - .5; x += .95) if (this.luoi[(z / O | 0) * NX + (x / O | 0)] === 0 && !this.c.ghe.some(g => Math.hypot(g.x - x, g.z - z) < .8) && !this.c.dung.some(g => Math.hypot(g.x - x, g.z - z) < .6)) ra.push({ x, z, r: (ra.length % 5 - 2) * .5 }); return ra.length ? ra : [{ x: (vung[0][0] + vung[0][2]) / 2, z: (vung[0][1] + vung[0][3]) / 2, r: 0 }]; })();
    }
    datNgay(p, c) { p.x = c.x; p.z = c.z; p.r = c.r; p.ngoi = c.ngoi ? c : null; p.kd = c.kd; p.dang = null; }
    toi(p, c) { this.di(p, ...(c.ra || [c.x, c.z]), () => { if (c.ngoi) this.ngoiVao(p, c, c.kd); else { p.rDich = c.r; this.chuyen(p, c.kd); } }); }
    chuyen(p, kd, cham = .5) { if (p.kd === kd && p.dang) return; p.tu = p.dang && [...p.dang]; p.kd = kd; p.tron = 0; p.cham = cham; }
    /* Bảo một người đi tới (x, z), tới nơi thì gọi xong */
    di(p, x, z, xong) { if (p.ngoi) { const g = p.ngoi; p.ngoi = null; p.ve_ = null; p.dung_ = { tu: [p.x, p.z], den: g.ra, t: 0 }; this.chuyen(p, 'dung', .6); } const tu = p.dung_ ? p.dung_.den : [p.x, p.z], d = this.uon(this.duong(tu[0], tu[1], x, z)); p.duong = d && d.length > 1 ? d.slice(1) : [[x, z]]; if (d) p.duong.push([x, z]); p.xong = xong; p.v = 0; }
    ngoiVao(p, g, kd) { p.ngoi = g; p.ve_ = { tu: [p.x, p.z], den: [g.x, g.z], r: g.r, t: 0 }; this.chuyen(p, kd, .7); }
    buoc(dt) {
      this.gio += dt;
      for (const p of this.ds) {
        if (p.dung_) { const d = p.dung_; d.t = Math.min(1, d.t + dt / .75); const k = m2(d.t); p.x = d.tu[0] + (d.den[0] - d.tu[0]) * k; p.z = d.tu[1] + (d.den[1] - d.tu[1]) * k; if (d.t >= 1) p.dung_ = null; }
        else if (p.duong) this.buocDi(p, dt);
        else if (p.ve_) { const d = p.ve_; d.t = Math.min(1, d.t + dt / .85); const k = m2(d.t); p.x = d.tu[0] + (d.den[0] - d.tu[0]) * k; p.z = d.tu[1] + (d.den[1] - d.tu[1]) * k; p.r = gocGan(p.r, d.r, Math.min(1, dt * 6)); if (d.t >= 1 && Math.abs(Math.sin((p.r - d.r) / 2)) < .01) { p.r = d.r; p.ve_ = null; } }
        else if (p.rDich != null && !p.ngoi) p.r = gocGan(p.r, p.rDich, Math.min(1, dt * 5));
        const t = VP.DANG[p.kd || 'dung'](this.gio, p.h, p.ti, p.pha, p.sai); if (p.tu) { p.tron = Math.min(1, p.tron + dt / p.cham); const k = m2(p.tron); for (let i = 0; i < 26; i++) t[i] = p.tu[i] + (t[i] - p.tu[i]) * k; if (p.tron >= 1) p.tu = null; } p.dang = t;
      }
    }
    buocDi(p, dt) {
      if (p.kd !== 'di') { this.chuyen(p, 'di', .35); p.rDich = null; p.v = p.w = 0; } const D = p.duong; let d = Math.hypot(D[0][0] - p.x, D[0][1] - p.z), con = d, nx = D[0][0], nz = D[0][1];
      /* Còn bao xa thì tới, và điểm mắt nhìn cách chừng nửa mét để quay người từ từ trước khi rẽ */
      for (let i = 1, thay = d > .5; i < D.length && (con < .9 || !thay); i++) { con += Math.hypot(D[i][0] - D[i - 1][0], D[i][1] - D[i - 1][1]); if (!thay) { nx = D[i][0]; nz = D[i][1]; thay = con > .5; } }
      let v = Math.min(1.2, .32 + con * 1.15); const dx = nx - p.x, dz = nz - p.z, l0 = Math.hypot(dx, dz) || 1; for (const q of this.ds) if (q !== p && q.duong && q.k === p.k && q.y === p.y) { const a = q.x - p.x, b = q.z - p.z, l = Math.hypot(a, b); if (l < .85 && l > .01 && (a * dx + b * dz) / (l * l0) > .5) { if (p.id < q.id) v *= .55; const k = .35 * dt; p.x -= dz / l0 * k; p.z += dx / l0 * k; } }
      const gd = Math.atan2(-dx, -dz), lech = Math.cos(gd - p.r); v *= Math.max(.04, lech) ** 1.5; p.v += (v - p.v) * (1 - Math.exp(-dt * 4.5)); /* tốc độ quay cũng tăng giảm dần, tối đa nửa vòng một giây */ p.w += (Math.max(-3.4, Math.min(3.4, gocGan(0, gd - p.r, 1) * 5.5)) - p.w) * (1 - Math.exp(-dt * 11)); p.r += p.w * dt; let s = p.v * dt; p.sai = Math.max(.3, Math.min(1, p.v / 1.2)); p.pha = (p.pha + (s + Math.abs(p.w) * .1 * dt) / VP.NHIP / p.sai / p.ti) % 1;
      while (D.length) { const a = D[0][0] - p.x, b = D[0][1] - p.z; d = Math.hypot(a, b); if (d > s) { p.x += a / d * s; p.z += b / d * s; break; } p.x = D[0][0]; p.z = D[0][1]; s = Math.max(0, s - d); D.shift(); } if (D.length === 1 && Math.hypot(D[0][0] - p.x, D[0][1] - p.z) < .004) D.length = 0;
      if (!D.length) { p.duong = null; this.chuyen(p, 'dung', .45); const f = p.xong; p.xong = null; f?.(); }
    }
    /* Chỗ đứng thật ngoài không gian [x, y, z, hướng]; bối cảnh nhiều tầng tính khác, xem vp-toa-di.js */
    viTri(p) { return [p.x, 0, p.z, p.r]; }
    get hien() { return this.ds.filter(p => p.dang); }
    bong(ds) { const o = this._b ||= new Float32Array(72 * 16), n = Math.min(72, ds.length); for (let i = 0; i < n; i++) { const p = ds[i], di = p.kd === 'di', c = p.ngoi; o.set([p.x, .016, p.z, p.r, c ? .5 : .36, c ? .5 : di ? .5 : .3, c ? .3 : .5, 0], i * 16); o.set([p.x, .017, p.z, p.r, .19, di ? .34 : .2, c ? 0 : .5, 0], i * 16 + 8); } return o.subarray(0, n * 16); }
    /* Màn hình nào sáng: bàn đang có người làm */
    man() { const a = new Array(256).fill(0); a[255] = 255; for (const p of this.ds) { const g = p.noi?.goc; if (g?.loai === 'ban' && !p.duong) a[g.i] = 255; } return a; }
  };
  VP.DANG.thu = (g, h, s) => { const a = VP.DANG.nghe(g, h, s); a[1] = .5 / s; a[5] = .16; a[8] = -.08; a[12] = a[15] = .64 / s; a[13] = a[16] = -.24; a[17] = -.13; a[19] = a[22] = -.44; return a; };
})();
