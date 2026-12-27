'use strict';
/* Phần vẽ của sa bàn điều hành (sa-ban.js gọi). Chỉ vẽ những gì được đưa vào, không tự nghĩ ra số.
   Phòng máy là ảnh tính sẵn (ban-cat/ghep-phong-may.py): một ảnh phòng, ba tệp đèn tốt, nên xem, nguy. Trình duyệt chỉ chồng miếng đèn của từng nút lên ảnh phòng,
   không tính điểm ảnh. Hai lớp: lớp tĩnh chỉ vẽ lại khi số đổi, lớp động trong suốt chỉ có đèn nháy và chấm chạy. Quầng của nút có chuyện do CSS nhấp nháy. */
window.SaBanVe = (canvas, tinh, oQuang, xong) => {
  const CHU = { tot: '#58b4ff', canh: '#ffb23e', nguy: '#ff5546', tat: '#5b6b80', xanh: '#3fe39a' };
  const KHE = { ngang: [[], [1], [1, 5], [1, 3, 5], [0, 2, 4, 6], [0, 1, 3, 5, 6], [0, 1, 2, 4, 5, 6], [0, 1, 2, 3, 4, 5, 6]], doc: [[], [2], [1, 3], [0, 2, 4], [0, 1, 3, 4], [0, 1, 2, 3, 4]] };
  const g = canvas.getContext('2d'), n = tinh.getContext('2d'), tao = (w, h) => Object.assign(document.createElement('canvas'), { width: Math.max(1, Math.round(w)), height: Math.max(1, Math.round(h)) }), kho = {};
  let W = 0, H = 0, P = 1, bo = { nut: [], canh: [], vong: [], quay: 0 }, cham = [], c = null, daVe = false, khoaQ = '', tb = 0, nac = 0, tl = 1, lx = 0, ly = 0;
  let PT = 1; const sd = { khung: 0, tong: 0, max: 0, mau: [] };

  /* ---------- Tải ảnh và tọa độ của kiểu rộng hoặc kiểu dọc. Đèn vàng, đỏ chỉ tải khi có nút cần ---------- */
  const anh = t => new Promise((ok, hong) => { const i = new Image(); i.onload = () => ok(i); i.onerror = hong; i.src = '/tt/img/' + t; });
  const nap = k => kho[k] ||= Promise.all([window.PhongMay?.[k] ? 0 : new Promise((ok, hong) => document.head.append(Object.assign(document.createElement('script'), { src: `/tt/js/pm-${k}.js`, onload: ok, onerror: hong }))), anh(`phong-${k}.jpg`), anh(`phong-${k}-tot.jpg`)]).then(([, nen, tot]) => ({ m: PhongMay[k], k, nen, w: nen.naturalWidth, h: nen.naturalHeight, den: { tot } })).catch(e => { kho[k] = null; throw e; });
  const tep = m => m === 'canh' || m === 'nguy' ? m : 'tot', layDen = m => { const x = c, t = tep(m); if (x.den[t] === undefined) { x.den[t] = null; anh(`phong-${x.k}-${t}.jpg`).then(i => { x.den[t] = i; if (c === x) veTinh(); }, () => { delete x.den[t]; }); } return x.den[t]; };

  /* Màu đèn của từng nhóm trong ảnh theo tình trạng nút đang đứng ở đó */
  const dat_ = () => { const r = {}, da = bo.nut.filter(o => o.loai === 'du_an'), ke = KHE[c.k][Math.min(da.length, KHE[c.k].length - 1)]; for (const o of bo.nut) { o.cho = o.loai === 'du_an' ? 'k' + ke[Math.min(da.indexOf(o), ke.length - 1)] : o.k; const m = o.muc === 'tot' && (o.k === 'sao' || o.k === 'api') ? 'xanh' : o.muc; r[o.cho] = m; } return r; };
  /* ---------- Chữ và hình trên các màn hình trong phòng. Mọi con số đều là số được đưa vào ---------- */
  const trong = (x, q, w, h, ve) => { const [a, b, , e] = q.map(px); x.save(); x.transform((b[0] - a[0]) / w, (b[1] - a[1]) / w, (e[0] - a[0]) / h, (e[1] - a[1]) / h, a[0], a[1]); ve(x, w, h); x.restore(); };
  const manHinh = () => {
    const ng = bo.nut.find(o => o.k === 'nguoi'), v = bo.vong, m = tao(tinh.width, tinh.height), x = m.getContext('2d'); x.fillRect(0, 0, m.width, m.height); x.setTransform(PT, 0, 0, PT, 0, 0); const nen = (x, w, h, s = 1) => { const k = x.createLinearGradient(0, 0, 0, h); k.addColorStop(0, s ? '#0d3a68' : '#0a1420'); k.addColorStop(1, s ? '#0a2342' : '#070d16'); x.fillStyle = k; x.fillRect(0, 0, w, h); };
    /* Màn lớn: nhịp 5 phút qua, mỗi cột 5 giây, đỏ là lượt hỏng */
    trong(x, c.m.man, 460, 120, (x, w, h) => { nen(x, w, h, !bo.mat); if (bo.mat) return; const max = Math.max(6, ...v.map(r => r[0])), b = (w - 24) / Math.max(1, v.length); x.strokeStyle = 'rgba(140,190,240,.22)'; x.lineWidth = 1; for (const t of [.33, .66]) { x.beginPath(); x.moveTo(12, h * t); x.lineTo(w - 12, h * t); x.stroke(); } v.forEach((r, i) => { const l = r[0] ? 4 + (h - 26) * r[0] / max : 2, y = h - 10 - l, k = x.createLinearGradient(0, h - 10, 0, 12); k.addColorStop(0, '#2b87e0'); k.addColorStop(1, '#a5dcff'); x.fillStyle = r[0] ? k : 'rgba(140,190,240,.35)'; x.fillRect(12 + i * b, y, b * .66, l); if (r[1]) { x.fillStyle = CHU.nguy; x.fillRect(12 + i * b, y, b * .66, Math.max(5, l * r[1] / r[0])); } }); });
    /* Bàn điều hành: mỗi màn sáng là một người đang dùng, tối đa tám */
    c.m.nguoi.forEach((q, i) => trong(x, q, 120, 70, (x, w, h) => { const co = !bo.mat && i < (ng?.so || 0); nen(x, w, h, co); if (!co) return; x.fillStyle = '#e9f4ff'; x.fillRect(0, 0, w, 9); x.fillStyle = '#12548f'; x.fillRect(0, 9, 22, h); for (let j = 0; j < 5; j++) { x.fillStyle = j === i % 5 ? '#7cc4ff' : 'rgba(255,255,255,.4)'; x.fillRect(4, 16 + j * 10, 14, 3.5); } if (i % 2) for (let j = 0; j < 6; j++) { x.fillStyle = j % 2 ? 'rgba(255,255,255,.62)' : 'rgba(255,255,255,.86)'; x.fillRect(28, 15 + j * 9, w - 34, 6); } else { for (let j = 0; j < 3; j++) { x.fillStyle = '#f4f9ff'; x.fillRect(28 + j * 30, 15, 26, 16); } x.fillStyle = '#d9ebfb'; x.fillRect(28, 36, 86, 28); } }));
    /* Chỗ màn hình bị ghế che thì đen, rồi cộng vào ảnh phòng */
    x.globalCompositeOperation = 'multiply'; mieng(x, 'tot', 'che'); return m;
  };
  const mieng = (x, muc, nut) => { const i = c.den[muc], d = c.m.den[muc][nut]; if (i && d) x.drawImage(i, d[0], d[1], d[2], d[3], lx + d[4] * c.w * tl, ly + d[5] * c.h * tl, d[6] * c.w * tl, d[7] * c.h * tl); };
  const veTinh = () => {
    if (!c || !W) return; const x = n, w = c.w * tl, h = c.h * tl, ai = bo.nut.length ? dat_() : {};
    x.setTransform(PT, 0, 0, PT, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.imageSmoothingQuality = 'high'; x.drawImage(c.nen, lx, ly, w, h); if (!daVe) { daVe = true; xong(true); } if (!bo.nut.length) return;
    x.globalCompositeOperation = 'screen'; for (const k in ai) if (ai[k] !== 'tat' && layDen(ai[k])) mieng(x, tep(ai[k]), k);
    const m = manHinh(); x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'lighter'; x.drawImage(m, 0, 0); x.setTransform(PT, 0, 0, PT, 0, 0);
    /* Lõi cáp quang chìm trong rãnh sàn: màu theo tình trạng, chỗ bị vật che thì đứt */
    x.lineCap = 'round'; for (const e of bo.canh) { const ds = c.m.ong[e.cho]; if (!ds || e.muc === 'tat') continue; for (const [r, a] of [[5, .12], [1.5, .5]]) { x.globalAlpha = a; x.strokeStyle = CHU[e.muc]; x.lineWidth = r * Math.max(.8, w / 1150); x.beginPath(); let co = false; for (const p of ds) { if (!p[2]) { co = false; continue; } const [u, v] = px(p); co ? x.lineTo(u, v) : x.moveTo(u, v); co = true; } x.stroke(); } }
    x.globalAlpha = 1; if (bo.mat) { x.globalCompositeOperation = 'source-over'; x.fillStyle = 'rgba(9,18,32,.58)'; x.fillRect(0, 0, W, H); }
    veQuang();
  };
  /* Quầng của nút đang có chuyện: miếng đèn thu nhỏ có nền trong, đặt đúng chỗ, CSS cho sáng lên xuống nên không tốn lượt vẽ nào */
  const veQuang = () => {
    const ds = bo.nut.filter(o => o.goi && layDen(o.muc)), kh = [c.k, W, H, ...ds.map(o => o.cho + o.muc)].join(); if (kh === khoaQ) return; khoaQ = kh; oQuang.replaceChildren(...ds.map(o => {
      const d = c.m.den[tep(o.muc)][o.cho], e = tao(d[2] / 3, d[3] / 3), x = e.getContext('2d', { willReadFrequently: true }); x.drawImage(c.den[tep(o.muc)], d[0], d[1], d[2], d[3], 0, 0, e.width, e.height);
      const z = x.getImageData(0, 0, e.width, e.height), a = z.data; for (let p = 0; p < a.length; p += 4) { const v = Math.max(a[p], a[p + 1], a[p + 2]); if (v) { a[p] *= 255 / v; a[p + 1] *= 255 / v; a[p + 2] *= 255 / v; } a[p + 3] = v; } x.putImageData(z, 0, 0);
      Object.assign(e.style, { left: lx + d[4] * c.w * tl + 'px', top: ly + d[5] * c.h * tl + 'px', width: d[6] * c.w * tl + 'px', height: d[7] * c.h * tl + 'px' }); return e;
    }));
  };

  /* ---------- Mỗi khung ---------- */
  const px = p => [lx + p[0] * c.w * tl, ly + p[1] * c.h * tl], hatM = {}, hat = m => hatM[m] ||= (() => { const e = tao(64, 64), x = e.getContext('2d'), k = x.createRadialGradient(32, 32, 0, 32, 32, 32); k.addColorStop(0, '#ffffff'); k.addColorStop(.16, '#ffffff'); k.addColorStop(.3, CHU[m] + 'cc'); k.addColorStop(.6, CHU[m] + '33'); k.addColorStop(1, CHU[m] + '00'); x.fillStyle = k; x.fillRect(0, 0, 64, 64); return e; })();
  const den = (p, m, r, a = 1) => { if (!p || p[2] === 0 || m === 'tat') return; const [x, y] = px(p); g.globalAlpha = a; g.fillStyle = CHU[m]; g.fillRect(x - r, y - r * .62, r * 2, r * 1.24); }, bam = (a, b) => { const s = Math.sin(a * 12.99 + b * 78.23) * 43758.5; return s - Math.floor(s); };
  const denTu = (hang, tiLe, m, t, i, nhanh) => hang.forEach((l, j) => { /* đèn trên mặt máy: phần sáng theo số thật, nhấp nháy khi có lượt */ const s = (j + .5) / hang.length <= tiLe, k = bam(j, i * 7 + Math.floor(t / 170 * (.6 + bam(j, i)))); den(l[0], s ? m : 'tat', kt, s ? 1 : .7); if (s) { den(l[1], m, kt, nhanh ? k > .45 ? 1 : .2 : .8); den(l[2], m, kt * .8, .75); } });
  let kt = 1;
  const khung = (t, dung) => {
    const a0 = performance.now(); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, canvas.width, canvas.height); if (!daVe || !c || !bo.nut.length) return 0;
    g.setTransform(P, 0, 0, P, 0, 0); kt = Math.max(.8, c.w * tl / 1150);
    g.globalCompositeOperation = 'lighter';
    if (!bo.mat) for (const o of bo.nut) {
      const m = o.muc === 'tot' ? 'tot' : o.muc; if (o.muc === 'tat') continue;
      if (o.loai === 'du_an') { const i = +o.cho.slice(1), n = c.m.tu.length, N = c.m.nhom.filter(x => /^k\d$/.test(x)).length, a = n / 2 - 1 + (i - (N - 1) / 2) * (c.k === 'doc' ? 2 : 3); for (const j of [Math.round(a), Math.round(a) + 1]) if (c.m.tu[j]) denTu(c.m.tu[j], .35 + .65 * (o.cao || 0), m, t, j, o.phut > 0 && !dung); }
      else if (o.k === 'may') o.vong.forEach((v, i) => c.m.loi[i] && denTu(c.m.loi[i], v.so == null ? 0 : v.so / 100, v.muc === 'tot' ? 'xanh' : v.muc, t, 50 + i, o.phut > 0 && !dung));
      else if (o.k === 'kho') { const ds = c.m.kho; ds.forEach((p, i) => den(p, m, kt * 1.1, o.ghi && t - o.ghi < 1500 && bam(i, Math.floor(t / 90)) > .5 ? 1 : .55)); }
      else if (o.k === 'sao') o.tang.forEach((s, i) => den(c.m.sao[Math.round(3 + (i - (o.tang.length - 1) / 2) * (o.tang.length > 4 ? 1 : 1.6))], s === 'tot' ? 'xanh' : s, kt * 1.9));
      else if (o.k === 'api') o.he.forEach((s, i) => { const l = c.m.api[c.m.api.length - 1 - i % c.m.api.length]; den(l[0], s === 'tot' ? 'xanh' : s, kt * 1.7); den(l[1], s === 'tot' ? 'xanh' : s, kt * 1.7, .8); });
    }
    if (dung) cham = bo.canh.flatMap(e => Array.from({ length: e.tinh || 0 }, (_, i) => ({ e, dau: 0, lau: 1, nguoc: e.nguoc, muc: e.muc, co: 4, p: (i + .5) / e.tinh })));
    let dang = 0; for (const v of cham) { const p = v.p ?? (t - v.dau) / v.lau; if (p < 0) continue; if (p >= 1) { v.xong = 1; continue; } dang++; const ds = c.m.ong[v.e.cho]; if (!ds) continue; const n = ds.length - 1, f = (v.nguoc ? 1 - p : p) * n, s = v.nguoc ? 1 : -1, r = v.co * kt * 1.9;
      for (let j = nac ? 1 : 4; j >= 0; j--) { const e = f + s * j * .55; if (e < 0 || e > n) continue; const i = Math.floor(e), a = ds[i], b = ds[Math.min(n, i + 1)]; if (!a[2] || !b[2]) continue; const [x, y] = px([a[0] + (b[0] - a[0]) * (e - i), a[1] + (b[1] - a[1]) * (e - i)]), q = r * (1 - j * .13); g.globalAlpha = j ? .42 - j * .085 : 1; g.drawImage(hat(v.muc), x - q, y - q * .62, q * 2, q * 1.24); } }
    g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; if (dung) cham = []; else if (cham.some(v => v.xong)) cham = cham.filter(v => !v.xong);
    const ms = performance.now() - a0; tb = tb ? tb * .95 + ms * .05 : ms; sd.khung++; sd.tong += ms; sd.max = Math.max(sd.max, ms); if (sd.mau.push(ms) > 600) sd.mau.shift();
    /* Máy yếu: bớt nét rồi bớt đuôi, giữ đủ số chấm vì chấm là số thật */
    if (!dung && tb > 11 && nac < 2 && sd.khung > 40) { nac++; tb = 0; co(W, H); } return dang;
  };
  const canChinh = () => { if (!c) return; tl = Math.max(W / c.w, H / c.h); lx = (W - c.w * tl) / 2; ly = (H - c.h * tl) / 2; };
  const co = (w, h) => {
    if (!w || !h) return; W = w; H = h; const dpr = devicePixelRatio || 1, vua = s => Math.sqrt(s / (w * h)); P = Math.min(dpr, [1.25, 1, .8][nac], vua(1.8e6)); PT = Math.min(dpr, 2, vua(3.2e6)); canvas.width = Math.round(w * P); canvas.height = Math.round(h * P); tinh.width = Math.round(w * PT); tinh.height = Math.round(h * PT);
    const kieu = () => W < 640 ? 'doc' : 'ngang', k = kieu(); if (c?.k === k) { canChinh(); veTinh(); return; } nap(k).then(x => { if (kieu() !== k) return; c = x; canChinh(); daVe = false; veTinh(); }, () => xong(false));
  };

  return {
    co, khung, sd, nac: () => nac, sanSang: () => !!(c && daVe), dangChay: () => cham.length > 0,
    /* b = {nut: [máy chủ trước tiên, ...], canh: [{tu, den, muc, tinh}], vong, mat}. Vệt sáng chạy theo rãnh cáp trên sàn tới chỗ của nút */
    dat(b) { const cu = Object.fromEntries(bo.nut.map(o => [o.k, o])); for (const o of b.nut) o.ghi = cu[o.k]?.ghi; bo = b; if (c) dat_(); for (const e of b.canh) { const o = b.nut.find(x => x.k === e.den); Object.defineProperty(e, 'cho', { get: () => o.cho }); } const moi = Object.fromEntries(b.canh.map(e => [e.den, e])); cham = cham.filter(v => moi[v.e.den]); for (const v of cham) v.e = moi[v.e.den]; veTinh(); },
    /* Thả một chấm: trên đường tới nút den, bắt đầu lúc dau, chạy trong lau ms */
    tha(den, v) { const e = bo.canh.find(x => x.den === den); if (den === 'kho') { const o = bo.nut.find(x => x.k === 'kho'); if (o) o.ghi = v.dau; } if (e && cham.length < 400) cham.push({ e, ...v }); },
    /* Chỗ đặt nhãn: chân vật, riêng tủ dự án thì trên nóc */
    nhan(o) { if (!c || !o.cho) return null; const k = c.m.khung[o.cho]; return o.loai === 'du_an' ? [...px([(k[0][0] + k[1][0]) / 2, k[0][1]]), 1] : [...px(c.m.nut[o.cho]), 0]; },
    trung(x, y) { const o = c && [...bo.nut].reverse().find(o => { const k = c.m.khung[o.cho]; if (!k) return false; const a = px(k[0]), b = px(k[1]); return x > Math.min(a[0], b[0]) && x < Math.max(a[0], b[0]) && y > a[1] && y < b[1]; }); return o?.k; },
  };
};
