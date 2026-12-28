'use strict';
/* Màn Văn phòng, bối cảnh nhiều tầng, phần đi lại. Trong một phòng vẫn theo luật ở vp-luat.js; sang phòng ở tầng khác thì ra cửa,
   theo hành lang tới thang máy, lên xuống rồi vào phòng kia. p.k: người đang tính theo hệ của phòng nào (VP.KHU), ở hành lang là hệ chung bên ngoài. */
(() => {
  const VP = window.VP, NGOAI = VP.KHU.ngoai, m2 = x => x * x * (3 - 2 * x), NHANH = 3.2; // thang máy, mét một giây
  VP.LuatToa = class extends VP.Luat {
    constructor(canh, bc) { super(canh); this.bc = bc; bc.buong = () => { const o = []; for (const p of this.ds) if (p.thang && !o.some(y => Math.abs(y - p.y) < 2.7)) o.push(p.y); return o; }; }
    khu(ph) { return VP.KHU[ph]; }
    /* Hai phòng cùng khối (dời như nhau) thì đi thẳng trong mặt bằng gốc */
    cung(a, b) { const d = this.bc.doi; return a === b || a < NGOAI && b < NGOAI && [0, 1, 2, 3].every(i => Math.abs(d[a * 8 + i] - d[b * 8 + i]) < .001); }
    viTri(p) { if (p.k === NGOAI) return [p.x, p.y, p.z, p.r]; const v = this.bc.ngoai(p.k, p.x, p.z); return [...v, p.r + this.bc.doi[p.k * 8 + 3]]; }
    datNgay(p, c) { p.k = this.khu(p.o); p.y = 0; p.thang = p.sau = null; super.datNgay(p, c); }
    raNgoai(p) { const [x, y, z, r] = this.viTri(p); Object.assign(p, { x, y, z, r, k: NGOAI }); }
    /* Đi theo các điểm cho sẵn ở hành lang, không cần tìm đường */
    diThang(p, ds, xong) { p.duong = ds.map(v => [...v]); p.xong = xong; p.v = 0; }
    toi(p, c) {
      const den = this.khu(p.o); if (p.thang) { p.sau = c; return; } if (this.cung(p.k, den)) { p.k = den; p.sau = null; return super.toi(p, c); }
      p.sau = c; if (p.k === NGOAI) { p.duong = null; this.quaThang(p); return; }
      const cua = this.bc.cua[p.k]; this.di(p, ...cua.trong, () => { this.raNgoai(p); p.o_ = cua; this.diThang(p, [[cua.ngoai[0], cua.ngoai[2]], [cua.ngoai[0], cua.hanh]], () => this.quaThang(p)); });
    }
    /* Đang ở hành lang tầng nào đó: đích cùng tầng thì đi thẳng, khác tầng thì vào thang */
    quaThang(p) {
      const T = this.bc.tang, den = this.bc.cua[this.khu(p.o)], { x, z } = this.bc.thang, nay = p.y; if (Math.abs(T[den.tang].y - nay) < .1) return this.vaoPhong(p, den);
      const hl = p.o_?.hanh ?? this.bc.hanhTruoc; this.diThang(p, Math.hypot(p.x - x, p.z - z) < .3 ? [[x, z]] : [[x, hl], [x, z]], () => { const moi = this.bc.cua[this.khu(p.o)], y = T[moi.tang].y; p.rDich = Math.PI; p.thang = { tu: p.y, den: y, t: -.5, dai: Math.max(.6, Math.abs(y - p.y) / NHANH) }; });
    }
    vaoPhong(p, den) {
      const { x, z } = this.bc.thang, o = Math.hypot(p.x - x, p.z - z) < .3, ds = []; if (!o && Math.abs(p.z - den.hanh) > .4) ds.push([x, p.z]); if (o || ds.length) ds.push([x, den.hanh]); /* khác hành lang thì vòng qua lối thang máy */ ds.push([den.ngoai[0], den.hanh], [den.ngoai[0], den.ngoai[2]]); p.o_ = den;
      this.diThang(p, ds, () => { const k = this.khu(p.o), c = p.sau; if (this.bc.cua[k] !== den) return this.quaThang(p); const [a, b] = this.bc.vao(k, p.x, p.z); Object.assign(p, { x: a, z: b, y: 0, k, r: p.r - this.bc.doi[k * 8 + 3], sau: null }); if (c) super.toi(p, c); });
    }
    buoc(dt) {
      super.buoc(dt); for (const p of this.ds) { const g = p.thang; if (!g) continue; g.t += dt / g.dai; p.y = g.tu + (g.den - g.tu) * m2(Math.max(0, Math.min(1, g.t))); if (g.t < 1.15) continue; p.y = g.den; p.thang = null; const den = this.bc.cua[this.khu(p.o)]; Math.abs(this.bc.tang[den.tang].y - p.y) < .1 ? this.vaoPhong(p, den) : this.quaThang(p); }
    }
    bong(ds) { const w = ds.map(p => { const [x, y, z, r] = this.viTri(p); return { x, z, r, y, kd: p.kd, ngoi: p.ngoi }; }), o = super.bong(w); w.slice(0, 72).forEach((p, i) => { o[i * 16 + 1] += p.y; o[i * 16 + 9] += p.y; }); return o; }
  };
})();
