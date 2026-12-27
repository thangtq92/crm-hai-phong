'use strict';
/* Phần vẽ của sa bàn điều hành (sa-ban.js gọi). Chỉ vẽ những gì được đưa vào, không tự nghĩ ra số.
   Mặt bàn, bệ, đường nối nằm ở một tấm vẽ sẵn, chỉ vẽ lại khi số hoặc cỡ màn đổi. Mỗi khung chỉ thêm chấm chạy, vòng báo và quả cầu, nên nhẹ. */
window.SaBanVe = canvas => {
  const DET = .42, MAU = { tot: ['#7cc0f2', '#2f7fd0', '#1f5fa8'], canh: ['#ffd08a', '#e8952f', '#b86a12'], nguy: ['#ff9f95', '#dc4a3e', '#a82a20'], tat: ['#d5dde7', '#aab7c7', '#8796aa'], xanh: ['#8fe0c2', '#27a57a', '#167454'] };
  const g = canvas.getContext('2d'), tam = document.createElement('canvas'), n = tam.getContext('2d');
  let W = 0, H = 0, S = 1, P = 1, bo = { nut: [], canh: [], vong: [], quay: 0 }, cham = [], goc = 0, truoc = 0, tb = 0, nac = 0, mucCu = {}, doiToi = 0;
  const sd = { khung: 0, tong: 0, max: 0, mau: [] };

  /* ---------- Hình khối. Mọi vòng tròn nằm trên mặt bàn đều dẹt theo DET để ra chiều sâu ---------- */
  const elip = (c, x, y, r) => { c.beginPath(); c.ellipse(x, y, r, r * DET, 0, 0, 7); };
  const ngang = (c, x, r, m) => { const k = c.createLinearGradient(x - r, 0, x + r, 0); k.addColorStop(0, m[2]); k.addColorStop(.28, m[0]); k.addColorStop(.62, m[1]); k.addColorStop(1, m[2]); return k; };
  const tru = (c, x, y, r, h, m, mat = m[0]) => {
    c.beginPath(); c.ellipse(x, y, r, r * DET, 0, 0, Math.PI); c.lineTo(x - r, y - h); c.ellipse(x, y - h, r, r * DET, 0, Math.PI, 0, true); c.closePath(); c.fillStyle = ngang(c, x, r, m); c.fill();
    elip(c, x, y - h, r); c.fillStyle = mat; c.fill();
  };
  const bong = (c, x, y, r, do_ = .2) => { c.save(); c.translate(x, y); c.scale(1, DET); const k = c.createRadialGradient(0, 0, r * .4, 0, 0, r); k.addColorStop(0, `rgba(38,84,140,${do_})`); k.addColorStop(1, 'rgba(38,84,140,0)'); c.fillStyle = k; c.beginPath(); c.arc(0, 0, r, 0, 7); c.fill(); c.restore(); };
  const BE = ['#ffffff', '#e6eff9', '#b7cde6'];
  const be = (c, x, y, r) => { bong(c, x, y + 9 * S, r * 1.5); tru(c, x, y, r, 7 * S, BE, '#fbfdff'); elip(c, x, y - 7 * S, r * .84); c.strokeStyle = '#c4d8ee'; c.lineWidth = 1; c.stroke(); };
  const kinh = (c, x, y, r, h) => { /* ống kính: nhìn thấy mực bên trong */
    const k = c.createLinearGradient(x - r, 0, x + r, 0); k.addColorStop(0, 'rgba(120,165,215,.42)'); k.addColorStop(.2, 'rgba(255,255,255,.62)'); k.addColorStop(.45, 'rgba(255,255,255,.12)'); k.addColorStop(1, 'rgba(110,155,205,.4)');
    c.beginPath(); c.ellipse(x, y, r, r * DET, 0, 0, Math.PI); c.lineTo(x - r, y - h); c.ellipse(x, y - h, r, r * DET, 0, Math.PI, 0, true); c.closePath(); c.fillStyle = k; c.fill();
    elip(c, x, y - h, r); c.fillStyle = 'rgba(255,255,255,.6)'; c.fill(); c.strokeStyle = 'rgba(120,160,205,.75)'; c.lineWidth = 1.2; c.stroke();
  };
  const VE = {
    /* Dự án: mực trong ống là số lượt gọi mỗi phút so với nơi đông nhất */
    du_an(c, o, x, y) { const m = MAU[o.muc], r = 24 * S, h = 62 * S, v = o.cao || 0; if (v > .005) tru(c, x, y, r - 3 * S, h * v, m); kinh(c, x, y, r, h); },
    /* Kho: mỗi tầng là dữ liệu của một nơi, dày theo dung lượng */
    kho(c, o, x, y) { let z = y; for (const t of o.tang) { const h = (6 + 14 * t) * S; tru(c, x, z, 27 * S, h, MAU[o.muc]); z -= h + 2.5 * S; } },
    /* Sao lưu: mỗi đĩa là một nơi, xanh khi bản mới còn trong hạn, đặt trong chuông kính */
    sao(c, o, x, y) {
      let z = y; for (const t of o.tang) { tru(c, x, z, 20 * S, 5 * S, MAU[t === 'tot' ? 'xanh' : t]); z -= 8 * S; }
      const r = 29 * S, h = 30 * S; c.beginPath(); c.moveTo(x - r, y); c.lineTo(x - r, y - h); c.bezierCurveTo(x - r, y - h - 34 * S, x + r, y - h - 34 * S, x + r, y - h); c.lineTo(x + r, y); c.ellipse(x, y, r, r * DET, 0, 0, Math.PI); c.closePath();
      const k = c.createLinearGradient(x - r, 0, x + r, 0); k.addColorStop(0, 'rgba(120,170,215,.34)'); k.addColorStop(.25, 'rgba(255,255,255,.5)'); k.addColorStop(.5, 'rgba(255,255,255,.08)'); k.addColorStop(1, 'rgba(120,170,215,.34)'); c.fillStyle = k; c.fill(); c.strokeStyle = 'rgba(120,160,205,.6)'; c.lineWidth = 1.1; c.stroke();
    },
    /* Người: mỗi hình là một người đang dùng, tối đa 12 */
    nguoi(c, o, x, y) {
      const so = Math.min(12, o.so), hang = so <= 3 ? [so] : so <= 7 ? [Math.floor(so / 2), Math.ceil(so / 2)] : [Math.floor(so / 3), Math.floor((so + 1) / 3), Math.ceil(so / 3)];
      if (!so) { c.setLineDash([4 * S, 4 * S]); elip(c, x, y, 18 * S); c.strokeStyle = '#9fb6d0'; c.lineWidth = 1.4; c.stroke(); c.setLineDash([]); }
      hang.forEach((k, j) => { for (let i = 0; i < k; i++) {
        const px = x + (i - (k - 1) / 2) * 16 * S + (hang[j + 1] === k ? 8 * S : 0), py = y + (j - (hang.length - 1) / 2) * 12 * S, r = 6.2 * S, m = MAU[o.muc === 'tat' ? 'tot' : o.muc];
        c.beginPath(); c.moveTo(px - r, py); c.bezierCurveTo(px - r, py - 22 * S, px + r, py - 22 * S, px + r, py); c.ellipse(px, py, r, r * DET, 0, 0, Math.PI); c.fillStyle = ngang(c, px, r, m); c.fill();
        c.beginPath(); c.arc(px, py - 22 * S, 5 * S, 0, 7); c.fillStyle = '#ffd9b0'; c.fill(); c.strokeStyle = '#ffffff'; c.lineWidth = 1; c.stroke();
      } });
    },
    /* Kết nối API: khối hộp có hai mũi tên lấy và gửi, trên bệ mỗi viên ngọc là một hệ thống đang nối, màu theo tình trạng */
    api(c, o, x, y) {
      o.he.forEach((m, i) => { const g_ = (i + .5) / o.he.length * Math.PI * .92 + Math.PI * .04, px = x + Math.cos(g_) * 47 * S, py = y + Math.sin(g_) * 47 * S * DET + 2 * S, k = c.createRadialGradient(px - 2 * S, py - 7 * S, 1, px, py - 5 * S, 7 * S), f = MAU[m === 'tot' ? 'xanh' : m]; k.addColorStop(0, '#fff'); k.addColorStop(.45, f[0]); k.addColorStop(1, f[1]); c.beginPath(); c.arc(px, py - 5 * S, 5.6 * S, 0, 7); c.fillStyle = k; c.fill(); });
      const a = 25 * S, h = 30 * S, k = DET * 1.25, m = MAU[o.muc === 'tot' ? 'xanh' : o.muc], mat = (ds, f) => { c.beginPath(); ds.forEach(([u, v], i) => i ? c.lineTo(u, v) : c.moveTo(u, v)); c.closePath(); c.fillStyle = f; c.fill(); }, t = y - h;
      mat([[x - a, y], [x, y + a * k], [x, t + a * k], [x - a, t]], m[1]); mat([[x + a, y], [x, y + a * k], [x, t + a * k], [x + a, t]], m[2]); mat([[x - a, t], [x, t + a * k], [x + a, t], [x, t - a * k]], m[0]);
      c.strokeStyle = 'rgba(255,255,255,.92)'; c.lineWidth = 2.4 * S; c.lineCap = c.lineJoin = 'round'; c.beginPath();
      const u = x - a / 2, v = y - h / 2 + a * k / 2; c.moveTo(u, v + 8 * S); c.lineTo(u, v - 8 * S); c.moveTo(u - 4 * S, v - 5 * S); c.lineTo(u, v - 9 * S); c.lineTo(u + 4 * S, v - 2 * S);
      const w = x + a / 2; c.moveTo(w, v - 8 * S); c.lineTo(w, v + 8 * S); c.moveTo(w - 4 * S, v + 5 * S); c.lineTo(w, v + 9 * S); c.lineTo(w + 4 * S, v + 2 * S); c.stroke();
    },
    /* Máy chủ: ba vòng trên bệ là CPU, RAM, ổ đĩa đang dùng; ba tầng máy ở giữa */
    may(c, o, x, y) {
      o.vong.forEach((v, i) => { const r = (96 - i * 11) * S; c.lineCap = 'butt'; c.lineWidth = 6.5 * S; c.strokeStyle = '#dbe7f4'; elip(c, x, y, r); c.stroke(); if (v.so != null) { c.beginPath(); c.ellipse(x, y, r, r * DET, 0, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * Math.min(1, v.so / 100)); c.strokeStyle = v.muc === 'tot' ? ['#2f7fd0', '#27a57a', '#7d74cf'][i] : MAU[v.muc][1]; c.stroke(); } });
      let z = y - 2 * S; for (let i = 0; i < 4; i++) {
        tru(c, x, z, 34 * S, 5 * S, ['#c9def4', '#8fb3da', '#6a93c4']); tru(c, x, z - 5 * S, 45 * S, 14 * S, o.mat ? MAU.tat : ['#5f9fe0', '#2a65ad', '#173f78'], o.mat ? '#dfe6ee' : i === 3 ? '#dcecfc' : '#8dbcec');
        for (let j = -3; j <= 3; j++) { const px = x + j * 10.5 * S, py = z - 12 * S + Math.sqrt(1 - (j * 10.5 / 45) ** 2) * 45 * S * DET; c.fillStyle = j > 1 ? MAU[o.muc === 'tot' ? 'xanh' : o.muc][1] : 'rgba(255,255,255,.85)'; c.fillRect(px - 3.2 * S, py - 1.6 * S, 6.4 * S, 3.2 * S); }
        z -= 21 * S;
      }
    },
  };

  /* ---------- Đường nối: nhô lên khỏi mặt bàn, cắt sẵn thành 48 điểm để chấm chạy khỏi phải tính ---------- */
  const duong = (a, b) => { const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2 - 46 * S, ds = []; for (let i = 0; i <= 48; i++) { const t = i / 48, u = 1 - t; ds.push([u * u * a.x + 2 * u * t * mx + t * t * b.x, u * u * a.y + 2 * u * t * my + t * t * b.y]); } return ds; };
  const net = (c, ds, tu = 0, den = 48) => { c.beginPath(); c.moveTo(...ds[tu]); for (let i = tu + 1; i <= den; i++) c.lineTo(...ds[i]); };
  const cot = (c, x, y, truocMat) => { /* vòng nhịp 5 phút: mỗi vạch là 5 giây, cao theo số lượt */
    const v = bo.vong, max = Math.max(6, ...v.map(r => r[0])), R = 136 * S;
    v.forEach((r, i) => {
      const a = -Math.PI / 2 + i / v.length * Math.PI * 2, s = Math.sin(a); if ((s > 0) !== truocMat) return;
      const px = x + Math.cos(a) * R, py = y + s * R * DET, h = r[0] ? (4 + 30 * r[0] / max) * S : 0, moi = .3 + .7 * i / v.length; c.lineCap = 'round'; c.lineWidth = 4 * S;
      if (!h) { c.globalAlpha = .55; c.fillStyle = '#a9c0da'; c.beginPath(); c.arc(px, py, 1.5 * S, 0, 7); c.fill(); }
      else { c.globalAlpha = moi; c.strokeStyle = r[1] ? MAU.nguy[1] : '#4a97dd'; c.beginPath(); c.moveTo(px, py); c.lineTo(px, py - h); c.stroke(); }
      c.globalAlpha = 1;
    });
  };
  const veTam = () => {
    n.setTransform(P, 0, 0, P, 0, 0); n.clearRect(0, 0, W, H); if (!bo.nut.length) return;
    const l = bo.nut[0], mr = Math.max(...bo.nut.map(o => Math.abs(o.x - l.x))) + 84 * S, tren = l.y - Math.min(...bo.nut.map(o => o.y)), duoi = Math.max(...bo.nut.map(o => o.y)) - l.y, cao = Math.max(tren, duoi) + 46 * S;
    /* Mặt bàn */
    n.save(); n.translate(l.x, l.y); n.scale(1, cao / mr);
    let k = n.createRadialGradient(0, 0, mr * .1, 0, 0, mr); k.addColorStop(0, 'rgba(255,255,255,.95)'); k.addColorStop(.55, 'rgba(240,247,255,.8)'); k.addColorStop(.93, 'rgba(203,223,245,.75)'); k.addColorStop(1, 'rgba(190,214,240,0)'); n.fillStyle = k; n.beginPath(); n.arc(0, 0, mr, 0, 7); n.fill();
    n.lineWidth = 1.2; for (const [t, m] of [[.93, '#a9c8ea'], [.72, '#c5dbf2'], [.5, '#d3e4f6']]) { n.strokeStyle = m; n.beginPath(); n.arc(0, 0, mr * t, 0, 7); n.stroke(); }
    n.strokeStyle = '#9dbfe4'; for (let i = 0; i < 72; i++) { const a = i / 72 * Math.PI * 2, r = mr * .93, d = i % 6 ? 6 : 13; n.beginPath(); n.moveTo(Math.cos(a) * r, Math.sin(a) * r); n.lineTo(Math.cos(a) * (r - d * S), Math.sin(a) * (r - d * S)); n.stroke(); }
    n.restore();
    for (const e of bo.canh) { /* bóng của ống trên mặt bàn, ống, rồi lõi: lõi dày theo số byte mỗi phút */
      n.lineCap = 'round'; n.beginPath(); n.moveTo(e.a.x, e.a.y + 5 * S); n.lineTo(e.b.x, e.b.y + 5 * S); n.strokeStyle = 'rgba(60,105,160,.09)'; n.lineWidth = 9 * S; n.stroke();
      net(n, e.ds); n.strokeStyle = 'rgba(150,187,226,.5)'; n.lineWidth = 11 * S; n.stroke(); n.strokeStyle = 'rgba(255,255,255,.9)'; n.lineWidth = 8.5 * S; n.stroke();
      n.strokeStyle = e.muc === 'tat' ? '#cdd8e4' : MAU[e.muc][e.muc === 'tot' ? 0 : 1]; n.globalAlpha = e.muc === 'tat' ? .8 : .6; n.lineWidth = Math.max(1.4, e.day * 6.5) * S; if (e.muc === 'tat') n.setLineDash([5 * S, 7 * S]); n.stroke(); n.setLineDash([]); n.globalAlpha = 1;
    }
    for (const o of [...bo.nut].sort((a, b) => a.y - b.y)) {
      const la = o === l; if (la) cot(n, o.x, o.y, false);
      be(n, o.x, o.y, (la ? 108 : 48) * S); if (o.muc === 'canh' || o.muc === 'nguy') { elip(n, o.x, o.y - 7 * S, (la ? 105 : 43) * S); n.strokeStyle = MAU[o.muc][1]; n.lineWidth = 2.6 * S; n.stroke(); }
      VE[o.loai](n, o, o.x, o.y - 7 * S); if (la) cot(n, o.x, o.y, true);
    }
  };

  /* ---------- Mỗi khung ---------- */
  const cau = (x, y, r) => { /* quả cầu Trung tâm, quay nhanh theo số lượt gọi, không có lượt thì đứng */
    const k = g.createRadialGradient(x - r * .35, y - r * .45, r * .1, x, y, r); k.addColorStop(0, '#ffffff'); k.addColorStop(.5, bo.mat ? '#d5dde7' : '#a5d0f6'); k.addColorStop(1, bo.mat ? '#9aa9bb' : '#3d86cf'); g.fillStyle = k; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
    g.strokeStyle = 'rgba(255,255,255,.75)'; g.lineWidth = 1.1 * S; for (let i = 0; i < 4; i++) { const c = Math.cos(goc + i * Math.PI / 4); g.beginPath(); g.ellipse(x, y, Math.abs(c) * r, r, 0, 0, 7); g.stroke(); } g.beginPath(); g.ellipse(x, y, r, r * .3, 0, 0, 7); g.stroke();
  };
  const khung = (t, dung) => {
    const a0 = performance.now(), dt = Math.min(.1, (t - truoc) / 1000); truoc = t;
    if (doiToi) { let con = t < doiToi; for (const o of bo.nut) if (o.dich != null) { o.cao = dung || !con ? o.dich : o.cao + (o.dich - o.cao) * .16; } veTam(); if (!con || dung) doiToi = 0; }
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, canvas.width, canvas.height); g.drawImage(tam, 0, 0); g.setTransform(P, 0, 0, P, 0, 0);
    if (!bo.nut.length) return;
    const l = bo.nut[0];
    for (const o of bo.nut) if (o.goi) { /* nút đang có chuyện: vòng lan trên mặt bàn */
      const m = MAU[o.muc][1], r0 = (o === l ? 110 : 50) * S; for (const p of dung ? [.4] : [0, .5]) { const v = (t / 2600 + p) % 1; g.globalAlpha = (1 - v) * .6; g.strokeStyle = m; g.lineWidth = 3 * S; elip(g, o.x, o.y - 3 * S, r0 * (1 + v * .5)); g.stroke(); } g.globalAlpha = 1;
    }
    if (!bo.mat) { const tho = dung ? .5 : .5 + .5 * Math.sin(t / 1500); g.globalAlpha = .1 + .16 * tho; g.strokeStyle = MAU[l.muc][1]; g.lineWidth = 7 * S; elip(g, l.x, l.y - 5 * S, 111 * S); g.stroke(); g.globalAlpha = 1; }
    goc += dt * Math.min(2.2, bo.quay); cau(l.x, l.y - 122 * S, 23 * S);
    if (dung) cham = bo.canh.flatMap(e => Array.from({ length: e.tinh || 0 }, (_, i) => ({ e, dau: 0, lau: 1, nguoc: e.nguoc, muc: e.muc, co: 4, p: (i + .5) / e.tinh })));
    let dang = 0; g.lineCap = 'round';
    for (const c of cham) {
      const p = c.p ?? (t - c.dau) / c.lau; if (p < 0) continue; if (p >= 1) { c.xong = 1; continue; } dang++;
      const f = p * 48, i = Math.floor(f), ds = c.e.ds, vt = j => { j = Math.max(0, Math.min(48, j)); return ds[c.nguoc ? 48 - j : j]; }, a = vt(i), b = vt(i + 1), x = a[0] + (b[0] - a[0]) * (f - i), y = a[1] + (b[1] - a[1]) * (f - i), m = MAU[c.muc], r = c.co * S;
      if (nac < 2 && !dung) { g.globalAlpha = .32; g.strokeStyle = m[1]; g.lineWidth = r * 1.5; g.beginPath(); g.moveTo(...vt(i - 4)); g.lineTo(...vt(i - 2)); g.lineTo(x, y); g.stroke(); g.globalAlpha = 1; }
      g.fillStyle = m[1]; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 1.2 * S; g.stroke();
    }
    if (dung) cham = []; else if (cham.some(c => c.xong)) cham = cham.filter(c => !c.xong);
    const ms = performance.now() - a0; tb = tb ? tb * .95 + ms * .05 : ms; sd.khung++; sd.tong += ms; sd.max = Math.max(sd.max, ms); if (sd.mau.push(ms) > 600) sd.mau.shift();
    /* Máy yếu: bớt nét rồi bớt đuôi, giữ đủ số chấm vì chấm là số thật */
    if (!dung && tb > 11 && nac < 2 && sd.khung > 40) { nac++; tb = 0; co(W, H); }
    return dang;
  };
  const co = (w, h) => { W = w; H = h; P = Math.min(devicePixelRatio || 1, [2, 1.25, 1][nac], Math.sqrt(3.2e6 / Math.max(1, w * h))); for (const c of [canvas, tam]) { c.width = Math.round(w * P); c.height = Math.round(h * P); } veTam(); };

  return {
    co, khung, sd, dangChay: () => cham.length > 0 || doiToi > 0 || bo.nut.some(o => o.goi), nac: () => nac,
    /* b = {nut: [máy chủ trước tiên, ...], canh: [{tu, den, muc, day 0..1, tinh}], vong, quay, mat, S} */
    dat(b) {
      S = b.S; const theo = Object.fromEntries(b.nut.map(o => [o.k, o]));
      for (const o of b.nut) if (o.cao != null) { o.dich = o.cao; o.cao = mucCu[o.k] ?? 0; mucCu[o.k] = o.dich; }
      for (const e of b.canh) { e.a = theo[e.tu]; e.b = theo[e.den]; e.ds = duong({ x: e.a.x, y: e.a.y - (e.tu === 'may' ? 30 : 14) * S }, { x: e.b.x, y: e.b.y - 14 * S }); }
      const moi = Object.fromEntries(b.canh.map(e => [e.den, e])); cham = cham.filter(c => moi[c.e.den]); for (const c of cham) c.e = moi[c.e.den];
      bo = b; doiToi = performance.now() + 700;
    },
    /* Thả một chấm: trên đường tới nút den, bắt đầu lúc dau, chạy trong lau ms */
    tha(den, c) { const e = bo.canh.find(x => x.den === den); if (e && cham.length < 400) cham.push({ e, ...c }); },
  };
};
