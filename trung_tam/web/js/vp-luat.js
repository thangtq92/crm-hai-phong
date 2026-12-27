'use strict';
/* Màn Văn phòng, phần 9: ai ngồi đâu, đi đường nào, khi nào họp. Có mặt hay vắng, đang mở màn nào là số thật từ CRM;
   chuyện đi lại, họp, uống nước là minh họa cho dễ hình dung (màn có ghi rõ). */
(() => {
  const VP = window.VP, O = .2, NX = Math.round(VP.RONG / O), NZ = Math.round(VP.SAU / O), P2 = Math.PI * 2, gocGan = (a, b, k) => { let d = (b - a) % P2; if (d > Math.PI) d -= P2; if (d < -Math.PI) d += P2; return a + d * k; }, m2 = x => x * x * (3 - 2 * x);
  const AO = [[.028, .042, .085], [.74, .76, .79], [.085, .09, .1], [.46, .6, .78], [.3, .055, .085], [.78, .72, .62], [.16, .2, .26], [.12, .23, .22]], QUAN = [[.022, .026, .04], [.045, .047, .052], [.16, .13, .1], [.05, .065, .1]], TOC = [[.012, .01, .01], [.032, .017, .012], [.055, .03, .018]], DA = [[.64, .41, .3], [.58, .36, .25], [.68, .45, .34]];
  const boDau = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').trim();
  VP.phongCua = ten => { const t = ' ' + boDau(ten).replace(/^phong /, '') + ' '; if (!t.trim()) return null; return VP.PHONG.find(p => p.khop?.some(k => k.length < 4 ? t.includes(' ' + k + ' ') : t.includes(k)))?.id || null; };
  const bam = s => { let h = 7; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0; return h; };

  VP.Luat = class {
    constructor(canh) {
      this.c = canh; this.ds = []; this.gio = 0; this.hen = 6; this.hop = null; const L = this.luoi = new Uint8Array(NX * NZ), n = .19; for (const [a, b, c, d] of canh.can) for (let j = Math.max(0, Math.floor((b - n) / O)); j <= Math.min(NZ - 1, (d + n) / O); j++) for (let i = Math.max(0, Math.floor((a - n) / O)); i <= Math.min(NX - 1, (c + n) / O); i++) { const x = (i + .5) * O, z = (j + .5) * O; if (x > a - n && x < c + n && z > b - n && z < d + n) L[j * NX + i] = 1; }
      canh.ghe.forEach((g, i) => { g.i = i; if (g.loai === 'ban') L[(g.z / O | 0) * NX + (g.x / O | 0)] ||= 2; }); this.rd = VP.rd(20261227);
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
    /* Danh sách người của lượt này: {id, ph, nu, that, mat ('ban' | 'nghi' | ''), kieu}. Người cũ giữ chỗ và đang làm gì thì làm tiếp */
    dat(ds, lanDau) {
      const cu = new Map(this.ds.map(p => [p.id, p])), chiem = new Set(), ghe = this.c.ghe, moi = []; for (const n of ds) { const p = cu.get(n.id); if (p && p.ph === n.ph) chiem.add(p.ghe); }
      for (const n of ds) {
        let p = cu.get(n.id); if (!p || p.ph !== n.ph) { const h = bam(n.id), tim = ph => ghe.find(g => g.loai === 'ban' && g.ph === ph && !chiem.has(g.i)), g = tim(n.ph) || ['vh', 'sale', 'mkt', 'it', 'media'].map(tim).find(Boolean); if (!g) continue; chiem.add(g.i); const nu = n.nu, k = h >>> 3; p = { id: n.id, ph: n.ph, ghe: g.i, h: h % 997 / 50, kieu: nu ? n.kieu || 1 + k % 2 : 0, ti: (nu ? .925 : .99) + h % 7 * .008, ao: AO[k % 8], quan: QUAN[(k >> 3) % 4], toc: TOC[nu ? (k >> 5) % 3 : 0], da: DA[(k >> 7) % 3], vest: (k >> 2) % 5 < 3, caVat: nu ? 0 : 1 + (k >> 4) % 2, x: g.x, z: g.z, y: 0, r: g.r, dang: null, viec: 'ban', het: 5 + this.rd() * 40, pha: 0, toc_: 0 }; p.an = 1; }
        const truoc = p.mat; p.that = n.that; p.mat = n.mat; if (n.mat && !truoc) { if (lanDau || !cu.has(n.id) && this.gio < 1) this.ngoiNgay(p, n.mat); else this.vao(p); } else if (!n.mat && truoc) this.ve(p); else if (truoc && truoc !== n.mat) { p.hop = 0; n.mat === 'nghi' ? this.nghi(p) : this.veBan(p); } moi.push(p);
      }
      this.ds = moi; if (lanDau) this.moDau();
    }
    ngoiNgay(p, mat) { const g = this.c.ghe[p.ghe]; p.an = 0; p.viec = 'ban'; p.x = g.x; p.z = g.z; p.r = g.r; p.kd = this.kieuBan(p); p.dang = null; if (mat === 'nghi') this.nghi(p, 1); }
    kieuBan(p) { const x = this.rd(); return p.ph === 'sale' || p.ph === 'le' ? x < .4 ? 'goi' : 'go' : x < .1 ? 'goi' : x < .2 ? 'nghe' : 'go'; }
    chuyen(p, kd, cham = .5) { if (p.kd === kd && p.dang) return; p.tu = p.dang && [...p.dang]; p.kd = kd; p.tron = 0; p.cham = cham; }
    /* Bảo một người đi tới (x, z), tới nơi thì gọi xong */
    di(p, x, z, xong) { if (p.ngoi) { const g = p.ngoi; p.ngoi = null; p.dung_ = { tu: [p.x, p.z], den: g.ra, t: 0 }; this.chuyen(p, 'dung', .6); } const tu = p.dung_ ? p.dung_.den : [p.x, p.z], d = this.duong(tu[0], tu[1], x, z); p.duong = d && d.length > 1 ? d.slice(1) : [[x, z]]; if (d) p.duong.push([x, z]); p.xong = xong; p.v = 0; }
    ngoiVao(p, g, kd) { p.ngoi = g; p.ve_ = { tu: [p.x, p.z], den: [g.x, g.z], r: g.r, t: 0 }; this.chuyen(p, kd, .7); }
    veBan(p) { this.tra(p); const g = this.c.ghe[p.ghe]; p.viec = 'di'; this.di(p, ...g.ra, () => { p.viec = 'ban'; this.ngoiVao(p, g, this.kieuBan(p)); p.het = this.gio + 18 + this.rd() * 45; }); }
    vao(p) { const c = this.c.dung.find(d => d.viec === 'cua'); p.an = 0; p.ngoi = null; p.x = c.x + (this.rd() - .5) * .8; p.z = c.z; p.r = 0; p.dang = null; p.kd = 'dung'; this.veBan(p); if (p.mat === 'nghi') this.nghi(p); }
    ve(p) { this.tra(p); const c = this.c.dung.find(d => d.viec === 'cua'); p.viec = 've'; this.di(p, c.x, c.z, () => { p.an = 1; p.kd = ''; }); }
    tra(p) { if (p.cho) { p.cho.ai = null; p.cho = null; } if (p.gap) { const q = p.gap; p.gap = null; q.gap = null; } }
    nghi(p, ngay) { const c = [...this.c.ghe.filter(g => g.loai === 'nghi' && g.ph === 'tra'), ...this.c.dung.filter(d => d.viec === 'uong')].find(d => !d.ai); if (!c) return; this.tra(p); c.ai = p; p.cho = c; p.viec = 'nghi'; const toi = () => { if (c.loai) this.ngoiVao(p, c, 'thu'); else { p.rDich = c.r; this.chuyen(p, 'uong'); } p.het = p.mat === 'nghi' ? 1e9 : this.gio + 14 + this.rd() * 12; }; if (ngay) { p.x = c.x; p.z = c.z; p.r = c.r; p.dang = null; toi(); if (c.loai) p.ve_ = null; } else this.di(p, ...(c.ra || [c.x, c.z]), toi); }
    toiCho(p, viec, dang, lau) { const c = this.c.dung.filter(d => !d.ai && viec.includes(d.viec) && (d.ph === p.ph || d.ph === 'tra')); if (!c.length) return false; const d = c[this.rd() * c.length | 0]; d.ai = p; p.cho = d; p.viec = 'cho'; this.di(p, d.x, d.z, () => { p.rDich = d.r; this.chuyen(p, dang[d.viec] || 'dung'); p.het = this.gio + lau; }); return true; }
    /* Sang bàn đồng nghiệp trao đổi */
    sang(p) { const q = this.ds.filter(o => o !== p && o.viec === 'ban' && !o.gap && !o.an && o.mat === 'ban' && !o.duong); if (!q.length) return false; const o = q[this.rd() * q.length | 0], g = this.c.ghe[o.ghe]; p.gap = o; o.gap = p; p.viec = 'sang'; const [x, z] = g.ra; this.di(p, x, z, () => { p.rDich = Math.atan2(-(g.x - p.x), -(g.z - p.z)); this.chuyen(p, 'noi'); p.het = this.gio + 9 + this.rd() * 10; if (o.viec === 'ban') { this.chuyen(o, 'nghe'); o.het = Math.max(o.het, p.het + 4); } }); return true; }
    /* Gọi một nhóm vào phòng họp */
    goiHop(ngay, phong) { const ph = phong || (this.rd() < .55 ? 'hop2' : 'hop1'), ghe = this.c.ghe.filter(g => g.ph === ph), n = Math.min(ghe.length, 3 + (this.rd() * (ph === 'hop1' ? 5 : 3) | 0)), ung = this.ds.filter(p => p.mat === 'ban' && !p.an && p.viec === 'ban' && !p.gap && p.ph !== 'le').sort((a, b) => bam(a.id + this.gio) - bam(b.id + this.gio)); const tong = this.ds.filter(p => p.mat).length, nhom = ung.slice(0, Math.min(n, Math.floor(tong * .45))); if (nhom.length < 2) return; this.hop = { ph, nhom, het: this.gio + (ngay ? 30 : 48) + this.rd() * 20 }; const tv = this.c.dung.find(d => d.ph === ph);
      nhom.forEach((p, i) => { p.viec = 'hop'; p.het = 1e9; if (!i && nhom.length > 2) { if (ngay) { p.ngoi = null; p.x = tv.x; p.z = tv.z; p.r = tv.r; p.rDich = tv.r; p.dang = null; this.chuyen(p, 'trinh'); } else this.di(p, tv.x, tv.z, () => { p.rDich = tv.r; this.chuyen(p, 'trinh'); }); return; } const g = ghe[(i * 2 + (i * 2 >= ghe.length ? 1 : 0)) % ghe.length], kd = i % 3 === 1 ? 'hop' : 'nghe'; if (ngay) { p.ngoi = g; p.x = g.x; p.z = g.z; p.r = g.r; p.dang = null; p.kd = kd; } else this.di(p, ...g.ra, () => this.ngoiVao(p, g, kd)); }); }
    moDau() { for (const p of this.ds) if (!p.an && p.viec === 'ban') p.ngoi = this.c.ghe[p.ghe]; if (this.ds.filter(p => p.mat).length > 7) this.goiHop(1, 'hop1'); let n = 0; for (const p of this.ds) if (p.viec === 'ban' && !p.an && n < 4 && this.rd() < .3) { n++; p.het = this.gio + this.rd() * 5; } }
    chon(p) { const x = this.rd(); if (p.mat === 'nghi') return; if (x < .3 && this.sang(p)) return; if (x < .52 && this.toiCho(p, ['pha'], { pha: 'dong' }, 7)) return; if (x < .72 && this.toiCho(p, ['quay', 'dong', 'ke', 'bang', 'may'], { quay: 'quay', dong: 'dong', ke: 'dong', bang: 'trinh', may: 'dong' }, 14 + this.rd() * 14)) return; this.chuyen(p, this.kieuBan(p)); p.het = this.gio + 15 + this.rd() * 30; }
    buoc(dt) {
      this.gio += dt; if (this.hop) { if (this.gio > this.hop.het) { for (const p of this.hop.nhom) if (p.viec === 'hop' && p.mat) this.veBan(p); this.hop = null; this.hen = this.gio + 16 + this.rd() * 14; } } else if (this.gio > this.hen) { this.goiHop(); this.hen = this.gio + 20; }
      const dang = this.ds.filter(p => p.duong || p.dung_).length;
      for (const p of this.ds) {
        if (p.an) continue; if (p.viec !== 'hop' && p.viec !== 've' && this.gio > p.het && !p.duong && !p.dung_ && !p.ve_) { if (p.viec === 'ban') { if (dang > Math.max(3, this.ds.length * .22)) p.het = this.gio + 4 + this.rd() * 8; else this.chon(p); } else { this.veBan(p); } }
        if (p.dung_) { const d = p.dung_; d.t = Math.min(1, d.t + dt / .75); const k = m2(d.t); p.x = d.tu[0] + (d.den[0] - d.tu[0]) * k; p.z = d.tu[1] + (d.den[1] - d.tu[1]) * k; if (d.t >= 1) p.dung_ = null; }
        else if (p.duong) this.buocDi(p, dt);
        else if (p.ve_) { const d = p.ve_; d.t = Math.min(1, d.t + dt / .85); const k = m2(d.t); p.x = d.tu[0] + (d.den[0] - d.tu[0]) * k; p.z = d.tu[1] + (d.den[1] - d.tu[1]) * k; p.r = gocGan(p.r, d.r, Math.min(1, dt * 6)); if (d.t >= 1 && Math.abs(Math.sin((p.r - d.r) / 2)) < .01) { p.r = d.r; p.ve_ = null; } }
        else if (p.rDich != null && !p.ngoi) p.r = gocGan(p.r, p.rDich, Math.min(1, dt * 5));
        const t = VP.DANG[p.kd || 'dung'](this.gio, p.h, p.ti, p.pha); if (p.tu) { p.tron = Math.min(1, p.tron + dt / p.cham); const k = m2(p.tron); for (let i = 0; i < 26; i++) t[i] = p.tu[i] + (t[i] - p.tu[i]) * k; if (p.tron >= 1) p.tu = null; } p.dang = t;
      }
    }
    buocDi(p, dt) {
      if (p.kd !== 'di') { this.chuyen(p, 'di', .3); p.rDich = null; } const [x, z] = p.duong[0], dx = x - p.x, dz = z - p.z, d = Math.hypot(dx, dz), cuoi = p.duong.length === 1; let v = 1.18; if (cuoi && d < .5) v = .45 + d * 1.4; for (const q of this.ds) if (q !== p && q.duong && !q.an) { const a = q.x - p.x, b = q.z - p.z, l = Math.hypot(a, b); if (l < .75 && l > .01 && (a * dx + b * dz) / (l * (d || 1)) > .5) { if (p.id < q.id) v *= .55; const k = .35 * dt; p.x += dz / (d || 1) * k * -1; p.z -= dx / (d || 1) * k * -1; } }
      const gd = Math.atan2(-dx, -dz), lech = Math.cos(gd - p.r); v *= Math.max(.25, lech); p.v += (v - p.v) * Math.min(1, dt * 6); const s = Math.min(d, p.v * dt); if (d > .001) { p.x += dx / d * s; p.z += dz / d * s; p.r = gocGan(p.r, gd, Math.min(1, dt * 7)); } p.pha = (p.pha + s / VP.NHIP / p.ti) % 1; if (d - s < (cuoi ? .02 : .12)) { p.duong.shift(); if (!p.duong.length) { p.duong = null; this.chuyen(p, 'dung', .35); const f = p.xong; p.xong = null; f?.(); } }
    }
    get hien() { return this.ds.filter(p => !p.an && p.dang); }
    bong(ds) { const o = this._b ||= new Float32Array(72 * 16), n = Math.min(72, ds.length); for (let i = 0; i < n; i++) { const p = ds[i], di = p.kd === 'di', c = p.ngoi; o.set([p.x, .016, p.z, p.r, c ? .5 : .36, c ? .5 : di ? .5 : .3, c ? .3 : .5, 0], i * 16); o.set([p.x, .017, p.z, p.r, .19, di ? .34 : .2, c ? 0 : .5, 0], i * 16 + 8); } return o.subarray(0, n * 16); }
    man() { const a = new Array(256).fill(0); a[255] = 255; for (const p of this.ds) if (p.mat) a[p.ghe] = 255; return a; }
  };
  VP.DANG.thu = (g, h, s) => { const a = VP.DANG.nghe(g, h, s); a[1] = .5 / s; a[5] = .16; a[8] = -.08; a[12] = a[15] = .64 / s; a[13] = a[16] = -.24; a[17] = -.13; a[19] = a[22] = -.44; return a; };
})();
