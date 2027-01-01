'use strict';
/* Bản đồ 5D: vật cần vẽ và khung máy quay. Bộ vẽ là c5Ve, phép chiếu là C5V (cau-truc-5d-ve.js), màu là c5Mau (cau-truc-5d-canh.js).
   Có khung riêng thay vì c5San vì cần máy quay bay tới từng chặng, tên không bị ẩn khi đứng sát nhau, và bấm được vào dây.
   Thứ đang chọn là một chuỗi: n|<nơi>, d|<đường>, a|<phòng>|<agent>. Mức nào cũng có màu cho nền tối, màu cho nền sáng */
const B5D_MUC = { tot: ['Chạy tốt', '#35b58a', '#1d8a63'], canh: ['Cần xem', '#f0a23c', '#c06a10'], nguy: ['Đang hỏng', '#ef5148', '#cf3029'], tat: ['Chưa nối hoặc đang tắt', '#8492a8', '#76849a'] };
const B5D_AI = { hong: 'nguy', dang: 'tot', doan: 'canh', cho: 'canh', ranh: 'ranh', tat: 'tat', chua: 'tat', khong_ro: 'tat' }, B5D_RANH = ['Agent sẵn sàng', '#8fbdf0', '#5b8fce'], B5D_THU = ['', '#5fd4ff', '#1c74c4'];
const B5D_KIEU = {
  toi: { ten: 'Ban đêm', nen: 'radial-gradient(90% 90% at 50% 42%, #1d3a70 0%, #101f45 48%, #070d22 100%)', suong: '#0c1836', sang: 0, luoi: '#6f95d8', be: '#26406f', nha: '#5d86c4', tt: '#5d9bf0' },
  sang: { ten: 'Ban ngày', nen: 'radial-gradient(90% 90% at 50% 40%, #ffffff 0%, #eaf1fa 50%, #cddbee 100%)', suong: '#e6eef8', sang: 1, luoi: '#7f9cc8', be: '#b9cbe4', nha: '#7fa3d6', tt: '#3f78c9' },
  /* Ba bối cảnh chung với các màn luồng việc khác: màu lấy ở luong-canh.js, chỗ đứng ở b5dChoCanh */
  ...Object.fromEntries(Object.entries(LC_KIEU).map(([k, c]) => [k, { ...c, sang: 1, luoi: '#6f8fbf', be: '#f3f6fb', nha: '#7fa3d6', tt: '#3f78c9' }])),
};
const b5dMau = (muc, sang) => (muc === 'ranh' ? B5D_RANH : muc === 'thu' ? B5D_THU : B5D_MUC[muc] || B5D_MUC.tat)[sang ? 2 : 1];

/* Chỗ đứng [x, z]. Màn ngang: hệ ngoài bên trái, đội AI bên phải. Màn dọc: hệ ngoài phía sau, đội AI phía trước. Người dùng luôn ở trước nhất */
const b5dCho = (d, doc) => {
  const o = {}, theo = t => d.nut.filter(n => n.tang === t), ngoai = theo('ngoai'), da = theo('da'), ai = theo('ai'), cot = doc ? 3 : 2, hang = Math.ceil(ngoai.length / cot), buoc = doc ? 25 : Math.min(20, 88 / Math.max(1, hang));
  ngoai.forEach((n, i) => { const c = i % cot, h = Math.floor(i / cot), le = doc && h === hang - 1 ? (ngoai.length - 1) % cot + 1 : cot; o[n.id] = doc ? [(c - (le - 1) / 2) * 32, -40 - (hang - 1 - h) * buoc - (c === 1 ? buoc / 2 : 0)] : [-58 + c * 19, (h - (hang - 1) / 2) * buoc + (c ? .25 : -.25) * buoc]; });
  const rx = Math.max(doc ? 29 : 20, da.length * (doc ? 2.4 : 2.7)), rz = doc ? 17 : Math.max(20, da.length * 2.3); da.forEach((n, i) => { const g = Math.PI / 2 + (i + .5) / da.length * Math.PI * 2; o[n.id] = [Math.cos(g) * rx, Math.sin(g) * rz]; });
  ai.forEach((n, i) => { o[n.id] = doc ? [(i % 2 ? 1 : -1) * 23, 42 + Math.floor(i / 2) * 25] : [36 + (i % 2) * 23, -24 + Math.floor(i / 2) * 36 + (i % 2) * 5]; });
  for (const n of theo('tt')) o[n.id] = [0, 0]; for (const n of theo('nguoi')) o[n.id] = doc ? [0, 88] : [0, 43];
  return o;
};

/* Chỗ đứng [x, z, y] trong ba bối cảnh chung. Các nhóm xếp theo đường đi của số: hệ ngoài, dự án, Trung tâm, đội AI, người dùng */
const B5D_THU_TU = ['ngoai', 'da', 'tt', 'ai', 'nguoi'];
const b5dChoCanh = (d, doc, kieu) => {
  const o = {}, nh = Object.fromEntries(B5D_THU_TU.map(t => [t, d.nut.filter(n => n.tang === t)]));
  /* Nhà máy: mỗi nhóm một khu dọc theo dây chuyền */
  if (kieu === 'nha-may') { const W = doc ? { ngoai: [-62, 3, 27, 17], da: [-20, 4, 21, 14], tt: [8, 1, 0, 0], ai: [33, 2, 46, 27], nguoi: [78, 1, 0, 0] } : { ngoai: [-64, 2, 18, 17], da: [-27, 2, 15, 15], tt: [2, 1, 0, 0], ai: [34, 2, 36, 23], nguoi: [76, 1, 0, 0] };
    for (const t of B5D_THU_TU) { const [x, c, b, s] = W[t], ds = nh[t], h = Math.ceil(ds.length / c); ds.forEach((n, i) => { const r = Math.floor(i / c), k = i % c, le = doc && r === h - 1 ? (ds.length - 1) % c + 1 : c; o[n.id] = doc ? [(k - (le - 1) / 2) * b, x + r * s, 0] : [x + k * s, (r - (h - 1) / 2) * b + (t === 'ai' || c < 2 ? 0 : (k ? .25 : -.25) * b), 0]; }); } return o; }
  /* Núi và tàu điện: mỗi nhóm một hàng ngang. Núi thì hàng sau cao hơn, người dùng ở đỉnh */
  const nui = kieu === 'nui', to = doc ? 4 : 99; let z = nui ? 66 : -50;
  B5D_THU_TU.forEach((t, b) => { const ds = nh[t], c = t === 'ai' ? doc ? 2 : 4 : to, h = Math.ceil(ds.length / c), kx = t === 'ai' ? doc ? 45 : 25 : doc ? 23 : Math.min(19, 124 / Math.max(1, ds.length)), kz = t === 'ai' ? 24 : 15, D = (h - 1) * kz + (t === 'ai' ? 26 : 21);
    ds.forEach((n, i) => { const r = Math.floor(i / c), le = Math.min(c, ds.length - r * c); o[n.id] = [(i % c - (le - 1) / 2) * kx, nui ? z - D / 2 + (h - 1) * kz / 2 - r * kz : z + D / 2 - (h - 1) * kz / 2 + r * kz, nui ? b * 7 : 5]; }); z += nui ? -D : D; (o._bac ||= []).push([nui ? z + D / 2 : z - D / 2, D, Math.max(t === 'ai' ? doc ? 86 : 98 : 20, Math.min(c, ds.length) * kx + 12)]); });
  return o;
};
/* Cảnh nền của ba bối cảnh đó. H: hộp, C: cầu */
const b5dNen = (kieu, cho, d, doc, { H, C, K }) => {
  const xs = d.nut.map(n => cho[n.id][0]), zs = d.nut.map(n => cho[n.id][1]), x1 = Math.min(...xs) - 16, x2 = Math.max(...xs) + 16, z1 = Math.min(...zs) - 16, z2 = Math.max(...zs) + 16, cay = (x, y, z, k) => { H(x, y, z, .5 * k, 1.6 * k, .5 * k, '#8a6a4c'); C(x, y + 2.5 * k, z, 1.4 * k, '#5fae74'); C(x + .4 * k, y + 3.6 * k, z, .95 * k, '#79c48a'); };
  H(0, -2.9, 0, 620, 1, 620, K.san);
  if (kieu === 'nha-may') { H((x1 + x2) / 2, -1.4, (z1 + z2) / 2, x2 - x1 + 16, .8, z2 - z1 + 16, '#e9eef6'); const bang = (x, z, w, s) => { H(x, -.6, z, w, .7, s, '#8ea2c0'); H(x, .1, z, w - (w > s ? 0 : 1), .12, s - (w > s ? 1 : 0), '#3c4e70'); }, doan = doc ? z2 - z1 : x2 - x1; bang(doc ? 0 : (x1 + x2) / 2, doc ? (z1 + z2) / 2 : 0, doc ? 6 : doan, doc ? doan : 6); for (let i = 0; i < doan / 4; i++) doc ? H(0, .22, z1 + 2 + i * 4, 5, .05, .25, '#5b6f94') : H(x1 + 2 + i * 4, .22, 0, .25, .05, 5, '#5b6f94');
    for (const k of [z1 - 5, z2 + 5]) H((x1 + x2) / 2, -.6, k, x2 - x1 + 12, .06, .8, '#f2b93b'); return; }
  const B = cho._bac;
  if (kieu === 'nui') { const sac = ['#8cc77f', '#a9cd85', '#d3cb9a', '#e4dcc8', '#f6f8fb'], cuoi = B[4]; B.forEach(([z, D, w], i) => { const sau = cuoi[0] - cuoi[1] / 2 - 6, truoc = z + D / 2, W = Math.max(w, ...B.slice(i).map((b, j) => b[2] + j * 7)); H(0, i ? i * 7 - 7.5 : -1.5, (truoc + sau) / 2, W, i ? 7 : .9, truoc - sau, sac[i]); for (const k of [-1, 1]) for (let j = 0; j < 3; j++) if (i < 4) cay(k * (W / 2 - 2), i * 7 - .5, truoc - 3 - j * D / 3.2, .9 + c5Ngau(i * 5 + j + k) * .5); });
    for (let i = 0; i < 4; i++) { const k = i % 2 ? 1 : -1; for (let j = 0; j < 4; j++) C(k * (26 + i * 8) + j * 3, 33 - i * 3 + j % 2 * 1.2, cuoi[0] - 12 + j % 3, 2.6 - Math.abs(j - 1.5) * .5, '#ffffff', .6); } H(9, 27.5, cuoi[0], .4, 11, .4, '#6b7891'); H(11.4, 35.4, cuoi[0], 4.6, 2.8, .25, '#e0523f', .9); H(11.4, 36.4, cuoi[0] + .05, 1.1, .9, .3, '#ffd35c', 1); return; }
  const mau = ['#e08a1e', '#1f9fd0', '#1f4b8f', '#8a5fd0', '#4aa84a'], zz = d.nut.reduce((a, n) => { const k = `${n.tang}|${cho[n.id][1]}`; (a[k] ||= []).push(cho[n.id][0]); return a; }, {}), tu = Math.min(...zs), den = Math.max(...zs), ray = (x, z, w, s, c) => { H(x, 3.4, z, w, .8, s, '#dfe5ee'); H(x, 4.2, z, w - (w > s ? 0 : .8), .16, s - (w > s ? .8 : 0), c, .5); const n = Math.max(1, Math.round(Math.max(w, s) / 15)); for (let i = 0; i <= n; i++) H(w > s ? x + (i / n - .5) * (w - 2) : x, -1.4, w > s ? z : z + (i / n - .5) * (s - 2), 1.3, 4.8, 1.3, '#c2ccda'); };
  ray(0, (tu + den) / 2, 3.6, den - tu, mau[2]); for (const [k, ds] of Object.entries(zz)) { const [t, z] = k.split('|'), a = Math.min(...ds, 0), b = Math.max(...ds, 0); if (b > a) ray((a + b) / 2, +z, b - a + 8, 3.4, mau[B5D_THU_TU.indexOf(t)]); }
  for (let i = 0; i < 16; i++) { const k = i % 2 ? 1 : -1, x = k * ((x2 - x1) / 2 + 4 + c5Ngau(i) * 12), z = z1 + (z2 - z1) * (i / 15); if (i % 3) cay(x, -1.4, z, 1.2); else H(x, -1.4, z, 6, 5 + c5Ngau(i + 4) * 8, 6, ['#f4d9b8', '#dfe8f5', '#f2c9b6'][i % 3], .3, 1); }
};

/* buoc: chặng đang chạy thử {tu, den, qua: [các chặng trước]}, không có thì null */
const b5dLam = (d, { chon, buoc, kieu, doc, im }) => {
  const K = B5D_KIEU[kieu], S = K.sang, hop = [], kinh = [], cau = [], day = [], hat = [], vat = [], nhan = [], duong = [], o = {}, rieng = !!LC_KIEU[kieu], cho = rieng ? b5dChoCanh(d, doc, kieu) : b5dCho(d, doc), [loai, a1, a2] = (chon || '').split('|');
  const rChon = loai === 'd' && d.day.find(r => r.id === a1), gan = !chon && !buoc ? null : new Set(buoc ? [buoc.tu, buoc.den] : rChon ? [rChon.tu, rChon.den] : loai === 'a' ? ['ph:' + a1] : [a1, ...d.day.filter(r => r.tu === a1 || r.den === a1).flatMap(r => [r.tu, r.den])]);
  const qua = new Set(buoc ? buoc.qua.flatMap(b => [b.tu, b.den]) : []), ro = id => !gan || gan.has(id) ? 1 : qua.has(id) ? .7 : .34;
  const nhat = (m, k) => S ? m.map(c => c * k + .8 * (1 - k)) : c5Nhat(m, k), mau = (muc, k = 1) => nhat(c5Mau(b5dMau(muc, S)), k), H = (x, y, z, w, h, s, m, den = 0, cua = 0) => hop.push(x, y + Y, z, w, h, s, ...m, 1, den, cua), C = (x, y, z, r, m, sang = .3, R = 0, pha = 0, nhanh = 0) => cau.push(x, y + Y, z, r, R, pha, nhanh, .25, ...m, sang);
  let Y = 0; /* độ cao của bậc đang dựng */
  const V = (id, x, z, w, h, s) => vat.push({ id, x, y: Y, z, w, h, d: s }), vong = (R, k, x = 0, z = 0) => day.push(x, -.3, z, R, 0, 0, -1, 1.2, ...c5Mau(K.luoi), k);
  /* Lưới sàn và vòng quanh Trung tâm */
  if (rieng) b5dNen(kieu, cho, d, doc, { K, H: (x, y, z, w, h, s, m, ...k) => H(x, y, z, w, h, s, c5Mau(m), ...k), C: (x, y, z, r, m, ...k) => C(x, y, z, r, c5Mau(m), ...k) });
  else { for (let i = -8; i <= 8; i++) day.push(i * 12, -.6, -100, i * 12, -.6, 100, 0, .7, ...c5Mau(K.luoi), S ? .2 : .13, -100, -.6, i * 12, 100, -.6, i * 12, 0, .7, ...c5Mau(K.luoi), S ? .2 : .13); vong(9.5, .7); vong(11, .3); vong(doc ? 13 : 15, .2); }
  for (const n of d.nut) {
    const [x, z, cao0 = 0] = cho[n.id], k = ro(n.id), m = mau(n.muc, k); Y = cao0; const den = n.muc === 'tat' ? .05 : gan?.has(n.id) ? .9 : .5, id = 'n|' + n.id; let cao = 5;
    if (n.tang === 'tt') { const t = nhat(c5Mau(K.tt), k); cao = 19; H(x, -.4, z, 14, 1, 14, nhat(c5Mau(K.be), k), .4); H(x, .6, z, 10.5, 1.2, 10.5, t, .5); H(x, 1.8, z, 7.4, 9, 7.4, t, .85, 1); H(x, 10.8, z, 5.2, 2.2, 5.2, t, 1); C(x, 15.4, z, 2.4, m, 1); if (!im) { C(x, 15.4, z, .5, mau('thu', k), 1, 4.4, 0, .9); C(x, 15.4, z, .5, mau('thu', k), 1, 4.4, 3.14, .9); } V(id, x, z, 14, 18, 14); o[n.id] = { r: 7.2, y: 5 }; }
    else if (n.tang === 'da') { cao = 8.4; H(x, -.4, z, 7, .7, 7, nhat(c5Mau(K.be), k)); H(x, .3, z, 4.6, 6, 4.6, nhat(c5Mau(K.nha), n.muc === 'tat' ? k * .6 : k), n.muc === 'tat' ? .05 : .7, 1); H(x, 6.3, z, 5, .9, 5, m, 1); V(id, x, z, 7, 7.4, 7); o[n.id] = { r: 3.4, y: 3 }; }
    else if (n.tang === 'nguoi') { cao = 7; [[-3.4, 1], [0, -.6], [3.4, 1]].forEach(([dx, dz]) => { H(x + dx, -.4, z + dz, 2, 3.4, 1.7, nhat(c5Mau(K.tt), k), .4); C(x + dx, 4.4, z + dz, 1.15, mau('ranh', k), .25); }); V(id, x, z, 10, 6, 5); o[n.id] = { r: 5, y: 2.4 }; }
    else if (n.tang === 'ai') { const p = d.phong.find(q => 'ph:' + q.ma === n.id), ds = p?.vai || [], c = doc ? 7 : 5, h = Math.ceil(ds.length / c) || 1, w = doc ? 40 : 19, s = Math.max(2, h) * 3.5 + 1.4, b = (w - 2) / c; cao = 5.4;
      H(x, -.6, z, w, 1, s, nhat(c5Mau(K.be), k), .3); H(x, -.62, z, w + .8, .4, s + .8, m, .8); V(id, x, z, w, .6, s); o[n.id] = { w: w / 2, s: s / 2, y: .8 };
      ds.forEach((v, i) => { const id2 = `a|${p.ma}|${v.ma}`, muc = B5D_AI[v.tt] || 'tat', px = x - w / 2 + 1 + b * (i % c + .5), pz = z + (Math.floor(i / c) - (h - 1) / 2) * 3.5, k2 = loai === 'a' ? id2 === chon ? 1 : .4 : k, lam = v.tt === 'dang', y = lam ? 3 : v.tt === 'hong' ? 2.6 : muc === 'tat' ? .7 : 1.4;
        H(px, .4, pz, 1.9, y, 1.9, mau(muc, k2), lam ? 1 : .3); if (lam || v.tt === 'hong') C(px, y + 1.3, pz, .6, mau(muc, k2), 1); if (lam && !im) C(px, y + 1.3, pz, .24, mau('thu', k2), 1, 1.3, i, 3); V(id2, px, pz, 2.2, y + 1.6, 2.2);
        if (id2 === chon || chon === id && (lam || v.tt === 'hong')) nhan.push({ id: id2, p: [px, y + 2.4 + Y, pz], chu: `${v.goi}, ${v.ngan}`, cap: id2 === chon ? 0 : 2 }); }); nhan.push({ id, p: [x, 1.2 + Y, z - s / 2], chu: n.ten.replace(/^Phòng /, ''), muc: n.muc, cap: gan?.has(n.id) ? 0 : 1 }); continue; }
    else { H(x, -.4, z, 5.6, .7, 5.6, nhat(c5Mau(K.be), k), .3); H(x, .3, z, 2.6, 1.1, 2.6, m, .6); C(x, 3.3, z, 1.75, m, den); V(id, x, z, 5.6, 5.4, 5.6); o[n.id] = { r: 2.9, y: 2.6 }; }
    nhan.push({ id, p: [x, cao + Y, z], chu: n.ten, muc: n.muc, cap: gan?.has(n.id) ? 0 : 1, to: n.tang === 'tt' });
  }
  /* Đầu dây nằm ở mép vật, lệch sang phải theo chiều đi để hai chiều không trùng nhau */
  const mep = (id, dx, dz) => { const v = o[id], [x, z, y = 0] = cho[id], r = v.r ?? Math.min(v.w / Math.max(1e-4, Math.abs(dx)), v.s / Math.max(1e-4, Math.abs(dz))); return [x + dx * r - dz * .9, v.y + y, z + dz * r + dx * .9]; };
  const Noi = (tu, den, m, k, rong) => { if (!o[tu] || !o[den]) return null; const [x, z] = cho[tu], [u, w] = cho[den], xa = Math.hypot(u - x, w - z) || 1, dx = (u - x) / xa, dz = (w - z) / xa, p = mep(tu, dx, dz), q = mep(den, -dx, -dz); q[0] -= dz * 1.8; q[2] += dx * 1.8; const l = 2 + xa * .13; day.push(...p, ...q, l, rong, ...m, k); return { p, q, l }; };
  const Hat = (n, m, so, co) => { if (n && !im) for (let j = 0; j < so; j++) hat.push(...n.p, ...n.q, n.l, j / so, .26, co, ...m, .95); };
  for (const n of d.nut) for (const m of n.o || []) if (o[m] && !d.day.some(r => r.tu === n.id && r.den === m || r.den === n.id && r.tu === m)) Noi(n.id, m, c5Mau(K.luoi), gan ? .07 : S ? .3 : .2, .9);
  for (const r of d.day) {
    const dang = buoc && buoc.tu === r.tu && buoc.den === r.den, cua = !buoc && (!chon || (rChon ? r === rChon : loai === 'n' && (r.tu === a1 || r.den === a1))); if (dang) continue;
    const m = c5Mau(b5dMau(r.muc, S)), xau = r.muc === 'nguy' || r.muc === 'canh', n = Noi(r.tu, r.den, m, !cua ? .1 : r.muc === 'tat' ? .28 : r.vua || rChon ? .85 : xau ? .7 : .42, !cua ? 1 : r === rChon ? 3.6 : r.vua || xau ? 2.4 : 1.5);
    if (!n) continue; duong.push({ id: 'd|' + r.id, ...n }); if (cua && r.vua) Hat(n, m, 4, .85);
    if (cua && xau && (!doc || r.muc === 'nguy' || rChon)) nhan.push({ id: 'd|' + r.id, p: [(n.p[0] + n.q[0]) / 2, (n.p[1] + n.q[1]) / 2 + n.l, (n.p[2] + n.q[2]) / 2], muc: r.muc, cap: 3 });
  }
  if (buoc) { const m = c5Mau(b5dMau('thu', S)); for (const b of buoc.qua) Noi(b.tu, b.den, m, .3, 2); Hat(Noi(buoc.tu, buoc.den, m, .95, 4), m, 6, 1.15); }
  const tam = id => [cho[id][0], 4 + (cho[id][2] || 0), cho[id][1]], nhin = buoc ? [buoc.tu, buoc.den] : rChon ? [rChon.tu, rChon.den] : gan && cho[loai === 'a' ? 'ph:' + a1 : a1] ? [loai === 'a' ? 'ph:' + a1 : a1] : [];
  return { chay: !!buoc, hop, kinh, cau, day, hat, vat, nhan, duong, nhin: nhin.filter(i => cho[i]).map(tam), suong: c5Mau(K.suong), xaS: rieng ? 620 : 330, sang: S };
};

/* o: {lam(dọc hay ngang): cảnh, khi(chuỗi vừa bấm hoặc null)}. Trả null khi máy không vẽ được ba chiều */
const b5dSan = (noi, o) => {
  const im = matchMedia('(prefers-reduced-motion: reduce)').matches, cv = $('canvas', noi), khung = $('.c5-khung', noi), lop = $('.c5-nhan', noi); let bo;
  try { bo = c5Ve(cv); } catch { bo = null; }
  if (!bo) { const thay = document.createElement('div'); ve(thay, trong('Máy này chưa mở được hình 5D', 'Trình duyệt chưa bật phần vẽ ba chiều. Các danh sách bên dưới vẫn đủ thông tin.')); cv.replaceWith(thay); khung.classList.add('b5d-khong'); return null; }
  let canh, may, dich, goc, mq, w = 0, h = 0, t = 0, cu = 0, dua = !im, thay = true, hien = true, chan = [], nhan = []; const the = new Map(), ngon = new Map();
  /* Góc nhìn đầu: lùi tới khi mọi nơi lọt khung, rồi đưa về giữa */
  const datGoc = () => { const doc = w < h * 1.05, p = canh.vat.flatMap(v => [[v.x - v.w / 2, v.y + v.h, v.z], [v.x + v.w / 2, v.y, v.z + v.d / 2]]), m = { t: [0, 0, 0], xoay: doc ? 0 : -.12, cao: doc ? 1.16 : .94, xa: 60 }, le = doc ? [34, 84, 34, 84] : [58, 38, 40, 52];
    for (let i = 0; i < 90; i++) { const c = C5V.may(m, w / h), s = p.map(q => C5V.chieu(c, q, w, h)); if (s.some(x => !x)) { m.xa += 8; continue; } const x0 = Math.min(...s.map(a => a[0])), x1 = Math.max(...s.map(a => a[0])), y0 = Math.min(...s.map(a => a[1])), y1 = Math.max(...s.map(a => a[1])), dv = m.xa * .753 / h;
      m.t[0] += ((x0 + x1) / 2 - (w + le[0] - le[2]) / 2) * dv * .6; m.t[2] += ((y0 + y1) / 2 - (h + le[1] - le[3]) / 2) * dv / Math.sin(m.cao) * .6; const du = Math.max((x1 - x0) / (w - le[0] - le[2]), (y1 - y0) / (h - le[1] - le[3])); m.xa *= 1 + (du - 1) * .5; }
    goc = m; };
  const chep = m => ({ ...m, t: [...m.t] });
  const bay = () => { const n = canh.nhin; if (!n.length) dich = chep(goc); else { const g = [0, 1, 2].map(i => n.reduce((a, p) => a + p[i], 0) / n.length), r = n.length > 1 ? Math.hypot(n[0][0] - n[1][0], n[0][2] - n[1][2]) : 0; dich = { ...goc, t: [0, 1, 2].map(i => goc.t[i] * .25 + g[i] * .75), xa: Math.min(goc.xa, Math.max(goc.xa * .62, r * (w < h ? 2.6 : 1.7) + 26)) }; if (canh.chay) dich.t[2] += dich.xa * (w < h ? .13 : .07); } thay = true; };
  const dung = di => { if (!w) return; canh = o.lam(w < h * 1.05); bo.nap(canh); if (!goc) { datGoc(); may = chep(goc); dich = chep(goc); } if (di) { bay(); doChan(); }
    const con = new Set(canh.nhan.map(n => n.id)); for (const [id, e] of the) if (!con.has(id)) { e.remove(); the.delete(id); }
    nhan = canh.nhan.map(n => { let e = the.get(n.id); if (!e) { e = document.createElement('span'); lop.append(e); the.set(n.id, e); } const s = _v(html`${n.muc ? b5dDau(n.muc, canh.sang) : ''}${n.chu || ''}`); if (e._cu !== s) { e._cu = s; e.innerHTML = s; } e.className = `c5-n${n.cap === 3 ? 1 : n.cap}${n.to ? ' b5d-to' : ''}${n.cap === 3 ? ' b5d-bao' : ''}`; return { ...n, mo: n.cap === 1 && canh.nhin.length > 0, e, w: e.offsetWidth, h: e.offsetHeight, o: e._o || 0 }; }).sort((a, b) => a.cap - b.cap || !!b.to - !!a.to); thay = true; };
  const doChan = () => { const r = khung.getBoundingClientRect(); chan = $$('.c5-nut, .c5-chu, .b5d-chay', khung).filter(e => e.offsetWidth).map(e => { const q = e.getBoundingClientRect(); return [q.left - r.left - 4, q.top - r.top - 4, q.right - r.left + 4, q.bottom - r.top + 4]; }); };
  /* Tên đứng sát nhau thì nhích ra chỗ trống gần nhất chứ không ẩn. Giữ chỗ cũ trước để không nhảy qua lại */
  const datNhan = () => { const da = [...chan]; for (const n of nhan) { const p = C5V.chieu(mq, n.p, w, h); let xong = null;
    if (p && p[0] > -20 && p[0] < w + 20 && p[1] > -10 && p[1] < h + 20) { const H = n.h + 3, W = n.w / 2 + 12, thu = [[0, 0], [0, -H], [0, H], [W, 0], [-W, 0], [0, -2 * H], [0, 2 * H], [W, H], [-W, H], [W, -H], [-W, -H], [0, 3 * H], [0, -3 * H], [W, 2 * H], [-W, 2 * H], [W, -2 * H], [-W, -2 * H], [0, 4 * H], [0, -4 * H]], ds = n.cap >= 2 ? [0, 1, 2] : [n.o, ...thu.keys()];
      for (const i of ds) { const x = Math.max(3, Math.min(w - n.w - 3, p[0] - n.w / 2 + thu[i][0])), y = Math.max(3, Math.min(h - n.h - 3, p[1] - n.h - 2 + thu[i][1])), b = [x - 2, y - 1, x + n.w + 2, y + n.h + 1]; if (!da.some(c => b[0] < c[2] && b[2] > c[0] && b[1] < c[3] && b[3] > c[1])) { xong = b; n.o = n.e._o = i; break; } } }
    n.b = xong; n.e.style.opacity = xong ? n.mo ? .6 : 1 : 0; if (xong) { da.push(xong); n.e.style.transform = `translate(${(xong[0] + 2).toFixed(1)}px,${(xong[1] + 1).toFixed(1)}px)`; } } };
  /* Bấm trúng gì: tên trước, rồi vật gần mắt nhất, rồi dây cách dưới 11 điểm ảnh */
  const tim = (x, y) => { const ten = nhan.find(n => n.b && x >= n.b[0] && x <= n.b[2] && y >= n.b[1] && y <= n.b[3]); if (ten) return ten.id; const r = C5V.tia(mq, x / w * 2 - 1, 1 - y / h * 2); let gan = 1e9, ra = null;
    for (const v of canh.vat) { let a = -1e9, z = 1e9; [[v.x - v.w / 2, v.x + v.w / 2], [v.y, v.y + v.h], [v.z - v.d / 2, v.z + v.d / 2]].forEach(([m, n], i) => { const p = (m - mq.e[i]) / r[i], u = (n - mq.e[i]) / r[i]; a = Math.max(a, Math.min(p, u)); z = Math.min(z, Math.max(p, u)); }); if (a <= z && z > 0 && a < gan) { gan = a; ra = v.id; } } if (ra) return ra;
    gan = 11; for (const d of canh.duong) for (let i = 1; i < 24; i++) { const s = i / 24, p = C5V.chieu(mq, [0, 1, 2].map(j => d.p[j] + (d.q[j] - d.p[j]) * s + (j === 1 ? d.l * 4 * s * (1 - s) : 0)), w, h), g = p ? Math.hypot(p[0] - x, p[1] - y) : 99; if (g < gan) { gan = g; ra = d.id; } } return ra; };
  const dat = f => { if (!dich) return; f(dich); dich.cao = Math.max(.12, Math.min(1.45, dich.cao)); dich.xa = Math.max(goc.xa * .2, Math.min(goc.xa * 1.8, dich.xa)); thay = true; };
  let dau = null, chum = 0;
  cv.addEventListener('pointerdown', e => { ngon.set(e.pointerId, [e.offsetX, e.offsetY]); cv.setPointerCapture(e.pointerId); if (ngon.size === 1) dau = [e.offsetX, e.offsetY, 0]; chum = 0; });
  cv.addEventListener('pointermove', e => { const p = ngon.get(e.pointerId); if (!p) { if (e.pointerType === 'mouse' && mq) cv.style.cursor = tim(e.offsetX, e.offsetY) ? 'pointer' : 'grab'; return; } const dx = e.offsetX - p[0], dy = e.offsetY - p[1]; ngon.set(e.pointerId, [e.offsetX, e.offsetY]);
    if (ngon.size === 2) { const [a, b] = [...ngon.values()], c = Math.hypot(a[0] - b[0], a[1] - b[1]); if (chum) dat(m => { m.xa *= chum / c; }); chum = c; if (dau) dau[2] = 99; return; }
    if (dau) dau[2] += Math.abs(dx) + Math.abs(dy); dat(m => { if (e.shiftKey) { const c = Math.cos(m.xoay), s = Math.sin(m.xoay), z = m.xa * .0012; m.t = [m.t[0] - (dx * c + dy * s) * z, m.t[1], m.t[2] + (dx * s - dy * c) * z]; } else { m.xoay -= dx * .005; m.cao += dy * .004; } }); });
  cv.addEventListener('pointerup', e => { ngon.delete(e.pointerId); if (dau && dau[2] < 7 && !ngon.size && mq) o.khi(tim(e.offsetX, e.offsetY)); if (!ngon.size) dau = null; }); cv.addEventListener('pointercancel', e => { ngon.delete(e.pointerId); dau = null; });
  cv.addEventListener('wheel', e => { if (document.activeElement !== cv && !e.ctrlKey) return; e.preventDefault(); dat(m => { m.xa *= Math.exp(e.deltaY * .0011); }); }, { passive: false });
  cv.addEventListener('keydown', e => { const f = { ArrowLeft: m => { m.xoay += .16; }, ArrowRight: m => { m.xoay -= .16; }, ArrowUp: m => { m.cao += .1; }, ArrowDown: m => { m.cao -= .1; }, '+': m => { m.xa *= .85; }, '=': m => { m.xa *= .85; }, '-': m => { m.xa *= 1.18; } }[e.key]; if (f) { e.preventDefault(); dat(f); } else if (e.key === 'Escape') o.khi(null); });
  on(noi, 'click', '[data-b5d-may]', b => { const v = b.dataset.b5dMay; if (v === 'chay') { dua = !dua; b.setAttribute('aria-pressed', dua); } else if (v === 'dau') { o.khi(null); dich = goc && chep(goc); thay = true; } else dat(m => { m.xa *= v === 'gan' ? .78 : 1.28; }); });
  const ve1 = luc => { if (!cv.isConnected) { mat.disconnect(); ro.disconnect(); return bo.bo(); } requestAnimationFrame(ve1); const dt = Math.min(.05, (luc - cu) / 1000); cu = luc; if (!hien || document.hidden || !canh) return;
    if (dua) { t += dt; thay = true; } const e = im ? 1 : 1 - Math.exp(-dt * 4); for (const n of ['xoay', 'cao', 'xa']) { if (Math.abs(dich[n] - may[n]) > 1e-3) thay = true; may[n] += (dich[n] - may[n]) * e; } may.t = may.t.map((v, i) => { if (Math.abs(dich.t[i] - v) > .01) thay = true; return v + (dich.t[i] - v) * e; }); if (!thay) return; thay = false;
    mq = C5V.may({ ...may, xoay: may.xoay + Math.sin(t * .3) * .05 }, w / h); bo.ve({ ...mq, t, tl: cv.width / w }); datNhan(); };
  const doCo = () => { const r = khung.getBoundingClientRect(); if (!r.width) return; const doi = Math.abs(w - r.width) > 2 || Math.abs(h - r.height) > 2; w = r.width; h = r.height; const tl = Math.min(2, devicePixelRatio || 1); cv.width = Math.round(w * tl); cv.height = Math.round(h * tl); if (doi) goc = null; dung(); doChan(); };
  const mat = new IntersectionObserver(e => { hien = e.at(-1).isIntersecting; }), ro = new ResizeObserver(doCo); doCo(); mat.observe(cv); ro.observe(khung); requestAnimationFrame(ve1);
  return { dung, canh: () => { goc = null; dung(); } };  /* dung(true): dựng lại và bay tới thứ đang chọn; dung(): chỉ thay số, giữ nguyên chỗ đang nhìn; canh(): đã đổi bối cảnh, dựng lại và tính lại góc nhìn đầu */
};
/* Dấu tình trạng: mỗi mức một hình, không chỉ khác màu */
const b5dDau = (muc, sang = 1) => html`<i class="b5d-d ${muc}" style="--m:${b5dMau(muc, sang)}"></i>`;
