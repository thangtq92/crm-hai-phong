'use strict';
/* Phần vẽ của sa bàn điều hành (sa-ban.js gọi). Chỉ vẽ những gì được đưa vào, không tự nghĩ ra số.
   Phòng máy là ảnh tính sẵn (ban-cat/anh-phong-may.py): một ảnh phòng, ba tệp đèn tốt, nên xem, nguy. Trình duyệt chỉ chồng miếng đèn của từng nút lên ảnh phòng,
   không tính điểm ảnh. Hai lớp: lớp tĩnh chỉ vẽ lại khi số đổi, lớp động trong suốt có đèn nháy, dòng dữ liệu chảy và chấm chạy. Máy yếu thì dòng chảy đứng yên. Quầng của nút có chuyện do CSS nhấp nháy. */
window.SaBanVe = (canvas, tinh, oQuang, xong) => {
  const CHU = { tot: '#58b4ff', canh: '#ffb23e', nguy: '#ff5546', tat: '#5b6b80', xanh: '#3fe39a', tim: '#b3a4ff' };
  const KHE = { ngang: [[], [1], [1, 5], [1, 3, 5], [0, 2, 4, 6], [0, 1, 3, 5, 6], [0, 1, 2, 4, 5, 6], [0, 1, 2, 3, 4, 5, 6]], doc: [[], [2], [1, 3], [0, 2, 4], [0, 1, 3, 4], [0, 1, 2, 3, 4]] };
  const g = canvas.getContext('2d'), n = tinh.getContext('2d'), tao = (w, h) => Object.assign(document.createElement('canvas'), { width: Math.max(1, Math.round(w)), height: Math.max(1, Math.round(h)) }), kho = {};
  let W = 0, H = 0, P = 1, bo = { nut: [], canh: [], vong: [], quay: 0 }, cham = [], c = null, daVe = false, khoaQ = '', tb = 0, nac = 0, tl = 1, lx = 0, ly = 0;
  let PT = 1; const sd = { khung: 0, tong: 0, max: 0, mau: [] };

  /* Đường truyền trên không, từ máy chủ tới nút: mỗi đoạn là đường cong bốn điểm. Rãnh sàn của các nút này bị vật che gần hết nên dữ liệu chạy trong rãnh thì không ai thấy */
  const KHONG = { ngang: { nguoi: [[.405, .46, .34, .45, .19, .45, .125, .5], [.125, .5, .125, .53, .125, .56, .125, .6]], api: [[.403, .57, .37, .57, .36, .527, .318, .527], [.318, .527, .318, .56, .318, .6, .318, .64]], kho: [[.594, .57, .63, .57, .64, .527, .694, .527], [.694, .527, .694, .56, .694, .6, .694, .64]], sao: [[.694, .527, .75, .527, .8, .527, .867, .527], [.867, .527, .867, .56, .867, .6, .867, .64]], k3: [[.5, .385, .5, .36, .5, .33, .5, .29]], ai: [[.613, .665, .634, .69, .634, .73, .612, .8]] },
    doc: { nguoi: [[.305, .55, .25, .55, .19, .575, .145, .575], [.145, .575, .14, .62, .136, .67, .136, .73]], api: [[.305, .45, .285, .45, .287, .47, .287, .52], [.287, .52, .287, .62, .33, .68, .366, .74]], kho: [[.685, .45, .713, .45, .713, .47, .713, .52], [.713, .52, .713, .62, .67, .68, .64, .74]], sao: [[.855, .45, .855, .5, .855, .54, .855, .575], [.855, .575, .86, .62, .884, .68, .884, .74]], k2: [[.5, .405, .5, .38, .5, .36, .5, .32]], ai: [[.5, .625, .5, .7, .5, .85, .5, .985]] } };
  const THE = { ngang: { nguoi: [.125, .516], api: [.318, .516], kho: [.694, .516], sao: [.867, .516] }, doc: { api: [.145, .45], nguoi: [.145, .575], kho: [.855, .45], sao: [.855, .575] } }; // chỗ đặt nhãn xử lý
  /* Tọa độ của KHONG và THE đo trên khung nhìn gốc; hình nối thêm sàn ở dưới cho Phòng AI nên bề cao nhân với ty */
  const cong = (ds, ty) => ds.flatMap(([a, b, e, f, m, n, u, v]) => Array.from({ length: 14 }, (_, i) => { const t = i / 13, s = 1 - t, q = [s * s * s, 3 * s * s * t, 3 * s * t * t, t * t * t]; return [q[0] * a + q[1] * e + q[2] * m + q[3] * u, q[0] * b + q[1] * f + q[2] * n + q[3] * v, 1]; })).map(p => [p[0], p[1] * ty, 1]);

  /* ---------- Tải ảnh và tọa độ của kiểu rộng hoặc kiểu dọc. Đèn vàng, đỏ chỉ tải khi có nút cần ---------- */
  const anh = t => new Promise((ok, hong) => { const i = new Image(); i.onload = () => ok(i); i.onerror = hong; i.src = '/tt/img/' + t; });
  /* Bối cảnh: chỉ khác ảnh phòng, tọa độ và đèn dùng chung. Ảnh của cảnh đang chọn không tải được thì dùng cảnh gốc */
  let canhMa = 'goc'; const tenNen = (k, m) => `phong-${k}${m === 'goc' ? '' : '-' + m}.webp`, layNen = k => anh(tenNen(k, canhMa)).catch(e => canhMa === 'goc' ? Promise.reject(e) : anh(tenNen(k, 'goc')));
  const nap = k => kho[k] ||= Promise.all([window.PhongMay?.[k] ? 0 : new Promise((ok, hong) => document.head.append(Object.assign(document.createElement('script'), { src: `/tt/js/pm-${k}.js`, onload: ok, onerror: hong }))), layNen(k), anh(`phong-${k}-tot.webp`)]).then(([, nen, tot]) => ({ m: { ...PhongMay[k], ong: { ...PhongMay[k].ong, ...Object.fromEntries(Object.entries(KHONG[k]).map(([t, d]) => [t, cong(d, PhongMay[k].ty)])) } }, k, nen, w: nen.naturalWidth, h: nen.naturalHeight, den: { tot } })).catch(e => { kho[k] = null; throw e; });
  const tep = m => m === 'canh' || m === 'nguy' ? m : 'tot', layDen = m => { const x = c, t = tep(m); if (x.den[t] === undefined) { x.den[t] = null; anh(`phong-${x.k}-${t}.webp`).then(i => { x.den[t] = i; if (c === x) veTinh(); }, () => { delete x.den[t]; }); } return x.den[t]; };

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
    /* Màn của Phòng AI: mỗi cột một chặng, số to và vạch màu */
    const ai = bo.nut.find(o => o.k === 'ai'); trong(x, c.m.ai, 460, 210, (x, w, h) => { const co = !bo.mat && ai?.man?.length; nen(x, w, h, co); if (!co) return; const n = ai.man.length, b = (w - 20) / n; x.textAlign = 'center'; ai.man.forEach(([ten, so, m], i) => { const g_ = 10 + b * (i + .5), sang = so && so !== '0'; x.fillStyle = 'rgba(150,190,240,.1)'; x.beginPath(); x.roundRect(10 + b * i + 4, 14, b - 8, h - 28, 12); x.fill(); x.fillStyle = sang ? '#fff' : 'rgba(200,220,245,.5)'; let co_ = 68; do x.font = `700 ${co_}px "Be Vietnam Pro",system-ui,sans-serif`; while (x.measureText(so).width > b - 18 && (co_ -= 4) > 20); x.fillText(so, g_, 104); x.font = '600 27px "Be Vietnam Pro",system-ui,sans-serif'; x.fillStyle = '#cfe0f7'; x.fillText(ten, g_, 150); x.fillStyle = sang ? CHU[m] : 'rgba(140,190,240,.28)'; x.fillRect(10 + b * i + 16, 170, b - 32, 9); if (i < n - 1) { x.fillStyle = 'rgba(200,220,245,.6)'; x.beginPath(); x.moveTo(6 + b * (i + 1), 86); x.lineTo(15 + b * (i + 1), 94); x.lineTo(6 + b * (i + 1), 102); x.fill(); } }); });
    /* Chỗ màn hình bị ghế che thì đen, rồi cộng vào ảnh phòng */
    x.globalCompositeOperation = 'multiply'; mieng(x, 'tot', 'che'); return m;
  };
  const mieng = (x, muc, nut) => { const i = c.den[muc], d = c.m.den[muc][nut]; if (i && d) x.drawImage(i, d[0], d[1], d[2], d[3], lx + d[4] * c.w * tl, ly + d[5] * c.h * tl, d[6] * c.w * tl, d[7] * c.h * tl); };
  const veTinh = () => {
    if (!c || !W) return; const x = n, w = c.w * tl, h = c.h * tl, ai = bo.nut.length ? dat_() : {};
    x.setTransform(PT, 0, 0, PT, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.imageSmoothingQuality = 'high'; x.drawImage(c.nen, lx, ly, w, h); if (!daVe) { daVe = true; xong(true); } if (!bo.nut.length) return;
    x.globalCompositeOperation = 'screen'; for (const k in ai) if (ai[k] !== 'tat' && layDen(ai[k])) mieng(x, tep(ai[k]), k);
    const m = manHinh(); x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'lighter'; x.drawImage(m, 0, 0); x.setTransform(PT, 0, 0, PT, 0, 0);
    /* Lõi đường truyền: màu theo tình trạng, chỗ bị vật che thì đứt */
    x.lineCap = 'round'; for (const e of bo.canh) { const ds = c.m.ong[e.cho]; e.net = null; if (!ds || e.muc === 'tat') continue; const net = new Path2D(); let co = false; for (const p of ds) { if (!p[2]) { co = false; continue; } const [u, v] = px(p); co ? net.lineTo(u, v) : net.moveTo(u, v); co = true; } e.net = net; for (const [r, a] of [[11, .07], [5, .13], [1.5, .5]]) { x.globalAlpha = a; x.strokeStyle = CHU[e.muc]; x.lineWidth = r * Math.max(.8, w / 1150); x.stroke(net); } }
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
  /* Màn Phòng Claude: mỗi hàng đèn là một luồng, đang chạy thì nháy, hàng không có luồng thì tối */
  const denLuong = (hang, ds, t, dung) => hang.forEach((l, j) => { const m = ds[j]; if (!m) return den(l[0], 'tat', kt, .7); const nhay = (m === 'tot' || m === 'tim') && !dung, k = bam(j, Math.floor(t / 170 * (.6 + bam(j, 3)))); den(l[0], m, kt * 1.25); den(l[1], m, kt * 1.15, nhay && k < .45 ? .2 : 1); den(l[2], m, kt, .85); });
  let kt = 1; const xenKe = ds => ds.slice(0, ds.length / 2).flatMap((l, i) => [l, ds[i + ds.length / 2]]); // hai cột của Phòng AI: sáng đều từ trên xuống
  /* Dòng chảy trong mỗi đường truyền đang thông: vệt dài đi theo chiều dữ liệu, hạt nhỏ đi chiều trả lời. Càng nhiều lượt càng nhanh, càng sáng; đường đứt thì không có gì chạy */
  const dongChay = t => { g.lineCap = 'round'; for (const e of bo.canh) { if (!e.net) continue; const n = e.tinh || 0, s = (e.nguoc ? 1 : -1) * t / 1000 * (46 + n * 13) * kt; g.strokeStyle = CHU[e.muc]; g.setLineDash([20 * kt, 52 * kt]); g.lineDashOffset = s; g.globalAlpha = .28 + n * .02; g.lineWidth = 6 * kt; g.stroke(e.net); g.globalAlpha = .75 + n * .025; g.lineWidth = 2.1 * kt; g.stroke(e.net);
    g.strokeStyle = '#e4f3ff'; g.setLineDash([.1, 24 * kt]); g.lineDashOffset = -s * .7; g.globalAlpha = .6; g.lineWidth = 2.6 * kt; g.stroke(e.net); } g.setLineDash([]); };
  /* Vạch sáng quét dọc mặt tủ đang làm việc */
  const quet = (a, b, t, m, s) => { const [x, y] = px(a), [u, v] = px(b), d = (v - y) * .22, p = y - d + (v - y + d) * (t / 2600 % 1), k = g.createLinearGradient(0, p, 0, p + d); k.addColorStop(0, CHU[m] + '00'); k.addColorStop(.9, CHU[m]); k.addColorStop(1, CHU[m] + '00'); g.globalAlpha = s; g.fillStyle = k; const tren = Math.max(y, p); g.fillRect(x, tren, u - x, Math.max(0, Math.min(v, p + d) - tren)); };
  const khongAi = t => { /* tủ chưa có dự án: đèn chờ nhấp nháy mờ */ const co = new Set(bo.nut.filter(o => o.loai === 'du_an').flatMap(cotTu)); c.m.tu.forEach((hang, j) => { if (!co.has(j)) hang.forEach((l, i) => { if ((i + j) % 2 && bam(i * 3 + j, Math.floor(t / 420 + bam(j, i) * 9)) > .45) den(l[0], 'tot', kt * .8, .5); }); }); };
  const cotTu = o => { const i = +o.cho.slice(1), n = c.m.tu.length, N = c.m.nhom.filter(x => /^k\d$/.test(x)).length, a = Math.round(n / 2 - 1 + (i - (N - 1) / 2) * (c.k === 'doc' ? 2 : 3)); return [a, a + 1].filter(j => c.m.tu[j]); };
  const khung = (t, dung) => {
    const a0 = performance.now(); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, canvas.width, canvas.height); if (!daVe || !c || !bo.nut.length) return 0;
    g.setTransform(P, 0, 0, P, 0, 0); kt = Math.max(.8, c.w * tl / 1150);
    g.globalCompositeOperation = 'lighter';
    if (!bo.mat) for (const o of bo.nut) {
      const m = o.muc === 'tot' ? 'tot' : o.muc; if (o.muc === 'tat') continue;
      if (o.loai === 'du_an') { const k = c.m.khung[o.cho]; if (o.phut > 0 && !dung) quet([k[0][0] + .012, k[0][1]], [k[1][0] - .012, k[1][1]], t + o.cho.charCodeAt(1) * 700, m, .16); if (o.den) denLuong(cotTu(o).flatMap(j => c.m.tu[j]), o.den, t, dung); else for (const j of cotTu(o)) denTu(c.m.tu[j], .35 + .65 * (o.cao || 0), m, t, j, o.phut > 0 && !dung); }
      else if (o.k === 'may') { if (o.phut > 0 && !dung) quet(...c.m.khung.may, t, m, .2); o.vong.forEach((v, i) => c.m.loi[i] && denTu(c.m.loi[i], v.so == null ? 0 : v.so / 100, v.muc === 'tot' ? 'xanh' : v.muc, t, 50 + i, o.phut > 0 && !dung)); }
      else if (o.k === 'ai') denLuong(xenKe(c.m.aiDen), (o.den || []).map(m => m === 'tot' ? 'tim' : m), t, dung);
      else if (o.k === 'kho') { const ds = c.m.kho; ds.forEach((p, i) => den(p, m, kt * 1.1, o.ghi && t - o.ghi < 1500 && bam(i, Math.floor(t / 90)) > .5 ? 1 : .55)); }
      else if (o.k === 'sao') o.tang.forEach((s, i) => den(c.m.sao[Math.round(3 + (i - (o.tang.length - 1) / 2) * (o.tang.length > 4 ? 1 : 1.6))], s === 'tot' ? 'xanh' : s, kt * 1.9));
      else if (o.k === 'api') o.he.forEach((s, i) => { const l = c.m.api[c.m.api.length - 1 - i % c.m.api.length]; den(l[0], s === 'tot' ? 'xanh' : s, kt * 1.7); den(l[1], s === 'tot' ? 'xanh' : s, kt * 1.7, .8); });
    }
    if (!bo.mat) { dongChay(dung || nac > 1 ? 0 : t); if (!dung) { khongAi(t); const q = c.m.man, [x, y] = px(q[0]), [u, v] = px(q[2]), r = (u - x) * .16, p = x - r + (u - x + r) * (t / 5000 % 1), k = g.createLinearGradient(p, 0, p + r, 0); k.addColorStop(0, '#7cc4ff00'); k.addColorStop(1, '#7cc4ff'); g.globalAlpha = .2; g.fillStyle = k; const tr = Math.max(x + 4, p); g.fillRect(tr, y, Math.max(0, Math.min(u - 2, p + r) - tr), v - y); } }
    if (dung) cham = bo.canh.flatMap(e => Array.from({ length: e.tinh || 0 }, (_, i) => ({ e, dau: 0, lau: 1, nguoc: e.nguoc, muc: e.muc, co: 4, p: (i + .5) / e.tinh })));
    let dang = 0; for (const v of cham) { const p = v.p ?? (t - v.dau) / v.lau; if (p < 0) continue; if (p >= 1) { v.xong = 1; continue; } dang++; const ds = c.m.ong[v.e.cho]; if (!ds) continue; const n = ds.length - 1, f = (v.nguoc ? 1 - p : p) * n, s = v.nguoc ? 1 : -1, r = v.co * kt * 1.9;
      for (let j = nac ? 1 : 4; j >= 0; j--) { const e = f + s * j * .55; if (e < 0 || e > n) continue; const i = Math.floor(e), a = ds[i], b = ds[Math.min(n, i + 1)]; if (!a[2] || !b[2]) continue; const [x, y] = px([a[0] + (b[0] - a[0]) * (e - i), a[1] + (b[1] - a[1]) * (e - i)]), q = r * (1 - j * .13); g.globalAlpha = j ? .42 - j * .085 : 1; g.drawImage(hat(v.muc), x - q, y - q * .62, q * 2, q * 1.24); } }
    g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; if (dung) cham = []; else if (cham.some(v => v.xong)) cham = cham.filter(v => !v.xong);
    const ms = performance.now() - a0; tb = tb ? tb * .95 + ms * .05 : ms; sd.khung++; sd.tong += ms; sd.max = Math.max(sd.max, ms); if (sd.mau.push(ms) > 600) sd.mau.shift();
    /* Máy yếu: bớt nét rồi bớt đuôi, giữ đủ số chấm vì chấm là số thật */
    if (!dung && tb > 11 && nac < 2 && sd.khung > 40) { nac++; tb = 0; co(W, H); } return dang;
  };
  const canChinh = () => { if (!c) return; tl = Math.max(W / c.w, H / c.h); lx = (W - c.w * tl) / 2; ly = bo.nut.some(o => o.k === 'ai') ? (H - c.h * tl) * .35 : 0; /* người không có Phòng AI thì hình cắt bớt phần sàn phía trước */ };
  const co = (w, h) => {
    if (!w || !h) return; W = w; H = h; const dpr = devicePixelRatio || 1, vua = s => Math.sqrt(s / (w * h)); P = Math.min(dpr, [1.25, 1, .8][nac], vua(1.8e6)); PT = Math.min(dpr, 2, vua(3.2e6)); canvas.width = Math.round(w * P); canvas.height = Math.round(h * P); tinh.width = Math.round(w * PT); tinh.height = Math.round(h * PT);
    const kieu = () => W < 640 ? 'doc' : 'ngang', k = kieu(); if (c?.k === k) { canChinh(); veTinh(); return; } nap(k).then(x => { if (kieu() !== k) return; c = x; canChinh(); daVe = false; veTinh(); }, () => xong(false));
  };

  return {
    co, khung, sd, nac: () => nac, sanSang: () => !!(c && daVe), dangChay: () => cham.length > 0 || !bo.mat && nac < 2,
    /* b = {nut: [máy chủ trước tiên, ...], canh: [{tu, den, muc, tinh}], vong, mat}. Vệt sáng chạy theo rãnh cáp trên sàn tới chỗ của nút */
    dat(b) { const cu = Object.fromEntries(bo.nut.map(o => [o.k, o])); for (const o of b.nut) o.ghi = cu[o.k]?.ghi; bo = b; if (c) { canChinh(); dat_(); } for (const e of b.canh) if (e.den === 'ai' && e.muc === 'tot') e.muc = 'tim'; for (const e of b.canh) { const o = b.nut.find(x => x.k === e.den); Object.defineProperty(e, 'cho', { get: () => o.cho }); } const moi = Object.fromEntries(b.canh.map(e => [e.den, e])); cham = cham.filter(v => moi[v.e.den]); for (const v of cham) v.e = moi[v.e.den]; veTinh(); },
    /* Đổi bối cảnh. Ảnh về rồi mới đổi nên không có lúc nào trống; không tải được thì giữ cảnh cũ và báo lỗi */
    async canh(ma) { const cu = canhMa, x = c; canhMa = ma; for (const k in kho) if (kho[k] && x?.k !== k) delete kho[k]; if (!x) return; try { const i = await anh(tenNen(x.k, ma)); if (canhMa === ma) { x.nen = i; if (c === x) veTinh(); } } catch (e) { if (canhMa === ma) canhMa = cu; throw e; } },
    /* Thả một chấm: trên đường tới nút den, bắt đầu lúc dau, chạy trong lau ms */
    tha(den, v) { const e = bo.canh.find(x => x.den === den); if (den === 'kho') { const o = bo.nut.find(x => x.k === 'kho'); if (o) o.ghi = v.dau; } if (e && cham.length < 400) cham.push({ e, ...v }); },
    /* Chỗ đặt nhãn: chân vật, riêng tủ dự án thì trên nóc */
    nhan(o) { if (!c || !o.cho) return null; const k = c.m.khung[o.cho]; return o.loai === 'du_an' ? [...px([(k[0][0] + k[1][0]) / 2, k[0][1]]), 1] : [...px(c.m.nut[o.cho]), 0]; },
    /* Chỗ của nhãn xử lý, và chỗ con số bay lên khi nút vừa có việc */
    the(k) { const t = c && THE[c.k][k]; return t ? px([t[0], t[1] * c.m.ty]) : null; },
    bay(k) { const o = c && bo.nut.find(x => x.k === k), h = o && c.m.khung[o.cho]; return h ? px([(h[0][0] + h[1][0]) / 2, h[0][1] + (h[1][1] - h[0][1]) * .45]) : null; },
    trung(x, y) { const o = c && [...bo.nut].reverse().find(o => { const k = c.m.khung[o.cho]; if (!k) return false; const a = px(k[0]), b = px(k[1]); return x > Math.min(a[0], b[0]) && x < Math.max(a[0], b[0]) && y > a[1] && y < b[1]; }); return o?.k; },
  };
};
/* Đặt nhãn cạnh đúng vật, dùng chung cho Sức khỏe hệ thống và Phòng Claude. ban: khung hình, nut: các nút đã đưa vào ve_.dat */
window.SaBanXep = (ban, nut, ve_) => {
  const W = $('canvas', ban).clientWidth, H = $('canvas', ban).clientHeight;
  /* Bốn hàng: dự án trên nóc tủ, máy chủ ở giữa, hàng trước, Phòng AI. Cùng hàng thì đẩy ngang cho khỏi đè nhau */
  const nhan = nut.map(o => { const e = $(`[data-k="${CSS.escape(o.k)}"]`, ban), v = ve_.nhan(o); return e && v && { e, x: v[0], y: v[1], w: e.offsetWidth + 5, h: e.offsetHeight, hang: o.loai === 'du_an' ? 0 : o.k === 'may' ? 1 : o.k === 'ai' ? 3 : 2 }; }).filter(Boolean);
  /* Nhãn xử lý: đặt giữa đúng chỗ trên đường truyền, cùng hàng thì cũng đẩy ngang */
  const xl = $$('[data-xl]', ban).map(e => { const v = ve_.the(e.dataset.xl); return v && { e, x: v[0], y: v[1], w: e.offsetWidth + 6 }; }).filter(Boolean); for (const y of new Set(xl.map(n => n.y))) { const ds = xl.filter(n => n.y === y).sort((p, q) => p.x - q.x); let b = 3; for (const n of ds) { n.x = Math.max(n.x, b + n.w / 2); b = n.x + n.w / 2; } b = W - 3; for (const n of ds.reverse()) { n.x = Math.min(n.x, b - n.w / 2); b = n.x - n.w / 2; n.e.style.left = n.x + 'px'; n.e.style.top = y + 'px'; } }
  for (const hang of [0, 1, 2, 3]) {
    const ds = nhan.filter(n => n.hang === hang).sort((p, q) => p.x - q.x); let bien = 3; for (const n of ds) { n.x = Math.max(n.x, bien + n.w / 2); bien = n.x + n.w / 2; } bien = W - 3; for (const n of [...ds].reverse()) { n.x = Math.min(n.x, bien - n.w / 2); bien = n.x - n.w / 2; }
    if (!ds.length) continue; const y = Math.max(...ds.map(n => n.y)), cao = Math.max(...ds.map(n => n.h)); for (const n of ds) { n.e.style.left = n.x + 'px'; n.e.style.top = (hang ? Math.min(H - cao - 5, y + 4) : y - n.h - 6) + 'px'; }
  }
};
