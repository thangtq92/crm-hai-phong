'use strict';
/* Phần vẽ của sa bàn điều hành (sa-ban.js gọi). Chỉ vẽ những gì được đưa vào, không tự nghĩ ra số.
   Phòng máy là ảnh đã tính ánh sáng sẵn (ban-cat/ve-phong-may.js), đèn của mỗi nút là một lớp riêng: nhân màu theo tình trạng rồi cộng vào ảnh, nên tủ đỏ thì
   sàn và tủ bên cạnh cũng ửng đỏ. Chỉ ghép lại khi tình trạng đổi. Mỗi khung chỉ thêm đèn nhấp nháy, vệt sáng chạy trong cáp và quầng của nút đang có chuyện. */
window.SaBanVe = (canvas, xong) => {
  const MAU = { tot: [.1, .52, 1], canh: [1, .5, .07], nguy: [1, .09, .05], tat: [.03, .045, .07], xanh: [.05, .8, .42] }, CHU = { tot: '#58b4ff', canh: '#ffb23e', nguy: '#ff5546', tat: '#5b6b80', xanh: '#3fe39a' };
  const KHE = { ngang: [[], [1], [1, 5], [1, 3, 5], [0, 2, 4, 6], [0, 1, 3, 5, 6], [0, 1, 2, 4, 5, 6], [0, 1, 2, 3, 4, 5, 6]], doc: [[], [2], [1, 3], [0, 2, 4], [0, 1, 3, 4], [0, 1, 2, 3, 4]] };
  const g = canvas.getContext('2d'), tao = (w, h) => Object.assign(document.createElement('canvas'), { width: Math.max(1, Math.round(w)), height: Math.max(1, Math.round(h)) }), kho = {};
  let W = 0, H = 0, P = 1, bo = { nut: [], canh: [], vong: [], quay: 0 }, cham = [], c = null, tam = null, quang = {}, khoa = '', khoaMan = '', tb = 0, nac = 0, tl = 1, lx = 0, ly = 0;
  const sd = { khung: 0, tong: 0, max: 0, mau: [] };

  /* Đường truyền trên không, từ máy chủ tới nút: mỗi đoạn là đường cong bốn điểm. Rãnh sàn của các nút này bị vật che gần hết nên dữ liệu chạy trong rãnh thì không ai thấy */
  const KHONG = { ngang: { nguoi: [[.405, .46, .34, .45, .19, .45, .125, .5], [.125, .5, .125, .53, .125, .56, .125, .6]], api: [[.403, .57, .37, .57, .36, .527, .318, .527], [.318, .527, .318, .56, .318, .6, .318, .64]], kho: [[.594, .57, .63, .57, .64, .527, .694, .527], [.694, .527, .694, .56, .694, .6, .694, .64]], sao: [[.694, .527, .75, .527, .8, .527, .867, .527], [.867, .527, .867, .56, .867, .6, .867, .64]], k3: [[.5, .385, .5, .36, .5, .33, .5, .29]] },
    doc: { nguoi: [[.305, .55, .25, .55, .19, .575, .145, .575], [.145, .575, .14, .62, .136, .67, .136, .73]], api: [[.305, .45, .285, .45, .287, .47, .287, .52], [.287, .52, .287, .62, .33, .68, .366, .74]], kho: [[.685, .45, .713, .45, .713, .47, .713, .52], [.713, .52, .713, .62, .67, .68, .64, .74]], sao: [[.855, .45, .855, .5, .855, .54, .855, .575], [.855, .575, .86, .62, .884, .68, .884, .74]], k2: [[.5, .405, .5, .38, .5, .36, .5, .32]] } };
  const THE = { ngang: { nguoi: [.125, .516], api: [.318, .516], kho: [.694, .516], sao: [.867, .516] }, doc: { api: [.145, .45], nguoi: [.145, .575], kho: [.855, .45], sao: [.855, .575] } }; // chỗ đặt nhãn xử lý
  const cong = ds => ds.flatMap(([a, b, e, f, m, n, u, v]) => Array.from({ length: 14 }, (_, i) => { const t = i / 13, s = 1 - t, q = [s * s * s, 3 * s * s * t, 3 * s * t * t, t * t * t]; return [q[0] * a + q[1] * e + q[2] * m + q[3] * u, q[0] * b + q[1] * f + q[2] * n + q[3] * v, 1]; }));

  /* ---------- Tải ảnh và tọa độ của kiểu rộng hoặc kiểu dọc ---------- */
  const anh = t => new Promise((ok, hong) => { const i = new Image(); i.onload = () => ok(i); i.onerror = hong; i.src = '/tt/img/' + t; });
  const nap = k => kho[k] ||= (async () => { if (!window.PhongMay?.[k]) await new Promise((ok, hong) => document.head.append(Object.assign(document.createElement('script'), { src: `/tt/js/pm-${k}.js`, onload: ok, onerror: hong }))); const m = { ...PhongMay[k], ong: { ...PhongMay[k].ong, ...Object.fromEntries(Object.entries(KHONG[k]).map(([t, d]) => [t, cong(d)])) } }, ds = await Promise.all([`pm-${k}.jpg`, ...Array.from({ length: m.lop }, (_, i) => `pm-${k}-${i + 1}.jpg`)].map(anh)); return { m, ds, k }; })().catch(e => { kho[k] = null; throw e; });

  /* Đường cong ánh sáng của máy ảnh: chỗ quá sáng dịu dần chứ không bệt trắng */
  const CONG = new Uint8ClampedArray(4096); for (let i = 0; i < 4096; i++) { let x = (i / 4095) ** 2 * 8; x = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14); CONG[i] = Math.min(1, x) ** (1 / 2.2) * 255; }
  const diem = (i, w, h) => { const e = tao(w, h), x = e.getContext('2d', { willReadFrequently: true }); x.drawImage(i, 0, 0, w, h); return x.getImageData(0, 0, w, h); };

  /* Màu đèn của từng nhóm trong ảnh theo tình trạng nút đang đứng ở đó */
  const dat_ = () => { const r = {}, da = bo.nut.filter(o => o.loai === 'du_an'), ke = KHE[c.k][Math.min(da.length, KHE[c.k].length - 1)]; for (const o of bo.nut) { o.cho = o.loai === 'du_an' ? 'k' + ke[Math.min(da.indexOf(o), ke.length - 1)] : o.k; const m = o.muc === 'tot' && (o.k === 'sao' || o.k === 'api') ? 'xanh' : o.muc; r[o.cho] = m; } return r; };
  const ghep = () => {
    const ai = dat_(), kh = c.k + JSON.stringify(ai) + bo.mat; if (kh === khoa) return; khoa = kh; khoaMan = '';
    const w = c.ds[0].naturalWidth, h = c.ds[0].naturalHeight, n = diem(c.ds[0], w, h), d = n.data, L = w * h, tong = new Float32Array(L * 3), ds = c.m.nhom, nho = Math.round(w / 3), cao = Math.round(h / 3); quang = {};
    for (let l = 1; l < c.ds.length; l++) {
      const co = [0, 1, 2].map(i => { const k = ds[(l - 1) * 3 + i]; return !k ? null : k === 'man' ? bo.mat ? null : [.32, .62, 1] : ai[k] ? MAU[ai[k]] : null; }); if (!co.some(Boolean)) continue;
      const a = diem(c.ds[l], w, h).data; co.forEach((m, i) => { if (!m) return; const s = 2.3 / 65025, [r, v, b] = m.map(x => x * s); for (let p = 0, q = i, t = 0; p < L; p++, q += 4, t += 3) { const x = a[q]; if (x > 2) { const y = x * x; tong[t] += y * r; tong[t + 1] += y * v; tong[t + 2] += y * b; } } });
      /* Quầng của nút đang có chuyện, để nhịp sáng lên xuống */
      co.forEach((m, i) => { const o = bo.nut.find(x => x.cho === ds[(l - 1) * 3 + i] && x.goi); if (!m || !o) return; const e = tao(nho, cao), x = e.getContext('2d'), z = diem(c.ds[l], nho, cao); for (let p = 0; p < z.data.length; p += 4) { const v = z.data[p + i]; z.data[p] = m[0] * 255; z.data[p + 1] = m[1] * 255 + 25; z.data[p + 2] = m[2] * 255 + 15; z.data[p + 3] = Math.min(255, v * 1.15); } x.putImageData(z, 0, 0); quang[o.k] = e; });
    }
    const S = 4 / 65025, K = bo.mat ? .5 : 1.02; for (let p = 0, t = 0; p < L * 4; p += 4, t += 3) for (let i = 0; i < 3; i++) { const v = d[p + i], x = (v * v * S + tong[t + i]) * K; d[p + i] = CONG[x >= 8 ? 4095 : Math.sqrt(x / 8) * 4095 | 0]; }
    c.nen = tao(w, h); c.nen.getContext('2d').putImageData(n, 0, 0);
    if (!c.che) { /* chỗ màn hình không bị ghế che, lấy một lần */ const i = ds.length, q = diem(c.ds[1 + (i / 3 | 0)], w, h); for (let p = 0; p < q.data.length; p += 4) { q.data[p + 3] = q.data[p + i % 3]; q.data[p] = q.data[p + 1] = q.data[p + 2] = 255; } c.che = tao(w, h); c.che.getContext('2d').putImageData(q, 0, 0); }
  };

  /* ---------- Chữ và hình trên các màn hình trong phòng. Mọi con số đều là số được đưa vào ---------- */
  const trong = (x, q, w, h, ve) => { const [a, b, , e] = q.map(([u, v]) => [u * c.nen.width, v * c.nen.height]); x.save(); x.transform((b[0] - a[0]) / w, (b[1] - a[1]) / w, (e[0] - a[0]) / h, (e[1] - a[1]) / h, a[0], a[1]); ve(x, w, h); x.restore(); };
  const manHinh = () => {
    const ng = bo.nut.find(o => o.k === 'nguoi'), v = bo.vong, kh = khoa + (ng?.so || 0) + v.map(r => r.join()).join('|'); if (kh === khoaMan) return; khoaMan = kh;
    const m = tao(c.nen.width, c.nen.height), x = m.getContext('2d'), nen = (x, w, h, s = 1) => { const k = x.createLinearGradient(0, 0, 0, h); k.addColorStop(0, s ? '#0d3a68' : '#0a1420'); k.addColorStop(1, s ? '#0a2342' : '#070d16'); x.fillStyle = k; x.fillRect(0, 0, w, h); };
    /* Màn lớn: nhịp 5 phút qua, mỗi cột 5 giây, đỏ là lượt hỏng */
    trong(x, c.m.man, 460, 120, (x, w, h) => { nen(x, w, h, !bo.mat); if (bo.mat) return; const max = Math.max(6, ...v.map(r => r[0])), b = (w - 24) / Math.max(1, v.length); x.strokeStyle = 'rgba(140,190,240,.22)'; x.lineWidth = 1; for (const t of [.33, .66]) { x.beginPath(); x.moveTo(12, h * t); x.lineTo(w - 12, h * t); x.stroke(); } v.forEach((r, i) => { const l = r[0] ? 4 + (h - 26) * r[0] / max : 2, y = h - 10 - l, k = x.createLinearGradient(0, h - 10, 0, 12); k.addColorStop(0, '#2b87e0'); k.addColorStop(1, '#a5dcff'); x.fillStyle = r[0] ? k : 'rgba(140,190,240,.35)'; x.fillRect(12 + i * b, y, b * .66, l); if (r[1]) { x.fillStyle = CHU.nguy; x.fillRect(12 + i * b, y, b * .66, Math.max(5, l * r[1] / r[0])); } }); });
    /* Bàn điều hành: mỗi màn sáng là một người đang dùng, tối đa tám */
    c.m.nguoi.forEach((q, i) => trong(x, q, 120, 70, (x, w, h) => { const co = !bo.mat && i < (ng?.so || 0); nen(x, w, h, co); if (!co) return; x.fillStyle = '#e9f4ff'; x.fillRect(0, 0, w, 9); x.fillStyle = '#12548f'; x.fillRect(0, 9, 22, h); for (let j = 0; j < 5; j++) { x.fillStyle = j === i % 5 ? '#7cc4ff' : 'rgba(255,255,255,.4)'; x.fillRect(4, 16 + j * 10, 14, 3.5); } if (i % 2) for (let j = 0; j < 6; j++) { x.fillStyle = j % 2 ? 'rgba(255,255,255,.62)' : 'rgba(255,255,255,.86)'; x.fillRect(28, 15 + j * 9, w - 34, 6); } else { for (let j = 0; j < 3; j++) { x.fillStyle = '#f4f9ff'; x.fillRect(28 + j * 30, 15, 26, 16); } x.fillStyle = '#d9ebfb'; x.fillRect(28, 36, 86, 28); } }));
    const y = m.getContext('2d'); y.globalCompositeOperation = 'destination-in'; y.drawImage(c.che, 0, 0); c.man = m;
  };
  const veTam = () => { if (!c || !W || !bo.nut.length) return; ghep(); manHinh(); const e = tao(W * P, H * P), x = e.getContext('2d'); x.imageSmoothingQuality = 'high'; x.setTransform(P, 0, 0, P, 0, 0); const w = c.nen.width * tl, h = c.nen.height * tl; x.drawImage(c.nen, lx, ly, w, h); x.drawImage(c.man, lx, ly, w, h);
    /* Lõi đường truyền: màu theo tình trạng, chỗ bị vật che thì đứt */
    x.globalCompositeOperation = 'lighter'; x.lineCap = 'round'; for (const e of bo.canh) { const ds = c.m.ong[e.cho]; e.net = null; if (!ds || e.muc === 'tat') continue; const net = new Path2D(); let co = false; for (const p of ds) { if (!p[2]) { co = false; continue; } const [u, v] = px(p); co ? net.lineTo(u, v) : net.moveTo(u, v); co = true; } e.net = net; for (const [r, a] of [[11, .07], [5, .13], [1.5, .5]]) { x.globalAlpha = a; x.strokeStyle = CHU[e.muc]; x.lineWidth = r * Math.max(.8, w / 1150); x.stroke(net); } }
    tam = e; };

  /* ---------- Mỗi khung ---------- */
  const px = p => [lx + p[0] * c.nen.width * tl, ly + p[1] * c.nen.height * tl], hatM = {}, hat = m => hatM[m] ||= (() => { const e = tao(64, 64), x = e.getContext('2d'), k = x.createRadialGradient(32, 32, 0, 32, 32, 32); k.addColorStop(0, '#ffffff'); k.addColorStop(.16, '#ffffff'); k.addColorStop(.3, CHU[m] + 'cc'); k.addColorStop(.6, CHU[m] + '33'); k.addColorStop(1, CHU[m] + '00'); x.fillStyle = k; x.fillRect(0, 0, 64, 64); return e; })();
  const den = (p, m, r, a = 1) => { if (!p || p[2] === 0) return; const [x, y] = px(p); g.globalAlpha = a; g.fillStyle = CHU[m]; g.fillRect(x - r, y - r * .62, r * 2, r * 1.24); }, bam = (a, b) => { const s = Math.sin(a * 12.99 + b * 78.23) * 43758.5; return s - Math.floor(s); };
  const denTu = (hang, tiLe, m, t, i, nhanh) => hang.forEach((l, j) => { /* đèn trên mặt máy: phần sáng theo số thật, nhấp nháy khi có lượt */ const s = (j + .5) / hang.length <= tiLe, k = bam(j, i * 7 + Math.floor(t / 170 * (.6 + bam(j, i)))); den(l[0], s ? m : 'tat', kt, s ? 1 : .7); if (s) { den(l[1], m, kt, nhanh ? k > .45 ? 1 : .2 : .8); den(l[2], m, kt * .8, .75); } });
  let kt = 1;
  /* Dòng chảy trong mỗi đường truyền đang thông: vệt dài đi theo chiều dữ liệu, hạt nhỏ đi chiều trả lời. Càng nhiều lượt càng nhanh, càng sáng; đường đứt thì không có gì chạy */
  const dongChay = t => { g.lineCap = 'round'; for (const e of bo.canh) { if (!e.net) continue; const n = e.tinh || 0, s = (e.nguoc ? 1 : -1) * t / 1000 * (46 + n * 13) * kt; g.strokeStyle = CHU[e.muc]; g.setLineDash([20 * kt, 52 * kt]); g.lineDashOffset = s; g.globalAlpha = .28 + n * .02; g.lineWidth = 6 * kt; g.stroke(e.net); g.globalAlpha = .75 + n * .025; g.lineWidth = 2.1 * kt; g.stroke(e.net);
    g.strokeStyle = '#e4f3ff'; g.setLineDash([.1, 24 * kt]); g.lineDashOffset = -s * .7; g.globalAlpha = .6; g.lineWidth = 2.6 * kt; g.stroke(e.net); } g.setLineDash([]); };
  /* Vạch sáng quét dọc mặt tủ đang làm việc */
  const quet = (a, b, t, m, s) => { const [x, y] = px(a), [u, v] = px(b), d = (v - y) * .22, p = y - d + (v - y + d) * (t / 2600 % 1), k = g.createLinearGradient(0, p, 0, p + d); k.addColorStop(0, CHU[m] + '00'); k.addColorStop(.9, CHU[m]); k.addColorStop(1, CHU[m] + '00'); g.globalAlpha = s; g.fillStyle = k; const tren = Math.max(y, p); g.fillRect(x, tren, u - x, Math.max(0, Math.min(v, p + d) - tren)); };
  const khongAi = t => { /* tủ chưa có dự án: đèn chờ nhấp nháy mờ */ const co = new Set(bo.nut.filter(o => o.loai === 'du_an').flatMap(cotTu)); c.m.tu.forEach((hang, j) => { if (!co.has(j)) hang.forEach((l, i) => { if ((i + j) % 2 && bam(i * 3 + j, Math.floor(t / 420 + bam(j, i) * 9)) > .45) den(l[0], 'tot', kt * .8, .5); }); }); };
  const cotTu = o => { const i = +o.cho.slice(1), n = c.m.tu.length, N = c.m.nhom.filter(x => /^k\d$/.test(x)).length, a = Math.round(n / 2 - 1 + (i - (N - 1) / 2) * (c.k === 'doc' ? 2 : 3)); return [a, a + 1].filter(j => c.m.tu[j]); };
  const khung = (t, dung) => {
    const a0 = performance.now(); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, canvas.width, canvas.height); if (!tam || !c?.nen) return 0;
    g.drawImage(tam, 0, 0); g.setTransform(P, 0, 0, P, 0, 0); const w = c.nen.width * tl, h = c.nen.height * tl; kt = Math.max(.8, w / 1150);
    g.globalCompositeOperation = 'lighter'; for (const o of bo.nut) if (o.goi && quang[o.k]) { g.globalAlpha = dung ? .25 : .08 + .5 * (.5 + .5 * Math.sin(t / 620)) ** 1.5; g.drawImage(quang[o.k], lx, ly, w, h); }
    if (!bo.mat) for (const o of bo.nut) {
      const m = o.muc === 'tot' ? 'tot' : o.muc; if (o.muc === 'tat') continue;
      if (o.loai === 'du_an') { const k = c.m.khung[o.cho]; if (o.phut > 0 && !dung) quet([k[0][0] + .012, k[0][1]], [k[1][0] - .012, k[1][1]], t + o.cho.charCodeAt(1) * 700, m, .16); for (const j of cotTu(o)) denTu(c.m.tu[j], .35 + .65 * (o.cao || 0), m, t, j, o.phut > 0 && !dung); }
      else if (o.k === 'may') { if (o.phut > 0 && !dung) quet(...c.m.khung.may, t, m, .2); o.vong.forEach((v, i) => c.m.loi[i] && denTu(c.m.loi[i], v.so == null ? 0 : v.so / 100, v.muc === 'tot' ? 'xanh' : v.muc, t, 50 + i, o.phut > 0 && !dung)); }
      else if (o.k === 'kho') { const ds = c.m.kho; ds.forEach((p, i) => den(p, m, kt * 1.1, o.ghi && t - o.ghi < 1500 && bam(i, Math.floor(t / 90)) > .5 ? 1 : .55)); }
      else if (o.k === 'sao') o.tang.forEach((s, i) => den(c.m.sao[Math.round(3 + (i - (o.tang.length - 1) / 2) * (o.tang.length > 4 ? 1 : 1.6))], s === 'tot' ? 'xanh' : s, kt * 1.9));
      else if (o.k === 'api') o.he.forEach((s, i) => { const l = c.m.api[c.m.api.length - 1 - i % c.m.api.length]; den(l[0], s === 'tot' ? 'xanh' : s, kt * 1.7); den(l[1], s === 'tot' ? 'xanh' : s, kt * 1.7, .8); });
    }
    if (!bo.mat) { dongChay(dung ? 0 : t); if (!dung) { khongAi(t); const q = c.m.man, [x, y] = px(q[0]), [u, v] = px(q[2]), r = (u - x) * .16, p = x - r + (u - x + r) * (t / 5000 % 1), k = g.createLinearGradient(p, 0, p + r, 0); k.addColorStop(0, '#7cc4ff00'); k.addColorStop(1, '#7cc4ff'); g.globalAlpha = .2; g.fillStyle = k; const tr = Math.max(x + 4, p); g.fillRect(tr, y, Math.max(0, Math.min(u - 2, p + r) - tr), v - y); } }
    if (dung) cham = bo.canh.flatMap(e => Array.from({ length: e.tinh || 0 }, (_, i) => ({ e, dau: 0, lau: 1, nguoc: e.nguoc, muc: e.muc, co: 4, p: (i + .5) / e.tinh })));
    let dang = 0; for (const v of cham) { const p = v.p ?? (t - v.dau) / v.lau; if (p < 0) continue; if (p >= 1) { v.xong = 1; continue; } dang++; const ds = c.m.ong[v.e.cho]; if (!ds) continue; const n = ds.length - 1, f = (v.nguoc ? 1 - p : p) * n, s = v.nguoc ? 1 : -1, r = v.co * kt * 1.9;
      for (let j = nac ? 1 : 4; j >= 0; j--) { const e = f + s * j * .55; if (e < 0 || e > n) continue; const i = Math.floor(e), a = ds[i], b = ds[Math.min(n, i + 1)]; if (!a[2] || !b[2]) continue; const [x, y] = px([a[0] + (b[0] - a[0]) * (e - i), a[1] + (b[1] - a[1]) * (e - i)]), q = r * (1 - j * .13); g.globalAlpha = j ? .42 - j * .085 : 1; g.drawImage(hat(v.muc), x - q, y - q * .62, q * 2, q * 1.24); } }
    g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; if (dung) cham = []; else if (cham.some(v => v.xong)) cham = cham.filter(v => !v.xong);
    const ms = performance.now() - a0; tb = tb ? tb * .95 + ms * .05 : ms; sd.khung++; sd.tong += ms; sd.max = Math.max(sd.max, ms); if (sd.mau.push(ms) > 600) sd.mau.shift();
    /* Máy yếu: bớt nét rồi bớt đuôi, giữ đủ số chấm vì chấm là số thật */
    if (!dung && tb > 11 && nac < 2 && sd.khung > 40) { nac++; tb = 0; co(W, H); } return dang;
  };
  const canChinh = () => { if (!c) return; const w = c.ds[0].naturalWidth, h = c.ds[0].naturalHeight; tl = Math.max(W / w, H / h); lx = (W - w * tl) / 2; ly = (H - h * tl) / 2; };
  const co = (w, h) => { W = w; H = h; P = Math.min(devicePixelRatio || 1, [2, 1.25, 1][nac], Math.sqrt(3.2e6 / Math.max(1, w * h))); canvas.width = Math.round(w * P); canvas.height = Math.round(h * P); const k = W < 640 ? 'doc' : 'ngang'; if (c?.k === k) { canChinh(); veTam(); return; } nap(k).then(x => { if ((W < 640 ? 'doc' : 'ngang') !== k) return; c = x; khoa = ''; canChinh(); veTam(); xong(true); }, () => xong(false)); };

  return {
    co, khung, sd, nac: () => nac, sanSang: () => !!(c && tam), dangChay: () => !bo.mat,
    /* b = {nut: [máy chủ trước tiên, ...], canh: [{tu, den, muc, tinh}], vong, mat}. Vệt sáng chạy theo rãnh cáp trên sàn tới chỗ của nút */
    dat(b) { const cu = Object.fromEntries(bo.nut.map(o => [o.k, o])); for (const o of b.nut) o.ghi = cu[o.k]?.ghi; bo = b; if (c) dat_(); for (const e of b.canh) { const o = b.nut.find(x => x.k === e.den); Object.defineProperty(e, 'cho', { get: () => o.cho }); } const moi = Object.fromEntries(b.canh.map(e => [e.den, e])); cham = cham.filter(v => moi[v.e.den]); for (const v of cham) v.e = moi[v.e.den]; veTam(); },
    /* Thả một chấm: trên đường tới nút den, bắt đầu lúc dau, chạy trong lau ms */
    tha(den, v) { const e = bo.canh.find(x => x.den === den); if (den === 'kho') { const o = bo.nut.find(x => x.k === 'kho'); if (o) o.ghi = v.dau; } if (e && cham.length < 400) cham.push({ e, ...v }); },
    /* Chỗ đặt nhãn: chân vật, riêng tủ dự án thì trên nóc */
    nhan(o) { if (!c || !o.cho) return null; const k = c.m.khung[o.cho]; return o.loai === 'du_an' ? [...px([(k[0][0] + k[1][0]) / 2, k[0][1]]), 1] : [...px(c.m.nut[o.cho]), 0]; },
    /* Chỗ của nhãn xử lý, và chỗ con số bay lên khi nút vừa có việc */
    the(k) { return c && THE[c.k][k] ? px(THE[c.k][k]) : null; },
    bay(k) { const o = c && bo.nut.find(x => x.k === k), h = o && c.m.khung[o.cho]; return h ? px([(h[0][0] + h[1][0]) / 2, h[0][1] + (h[1][1] - h[0][1]) * .45]) : null; },
    trung(x, y) { const o = c && [...bo.nut].reverse().find(o => { const k = c.m.khung[o.cho]; if (!k) return false; const a = px(k[0]), b = px(k[1]); return x > Math.min(a[0], b[0]) && x < Math.max(a[0], b[0]) && y > a[1] && y < b[1]; }); return o?.k; },
  };
};
