'use strict';
/* Bản đồ 5D: vật cần vẽ và khung máy quay. Bộ vẽ là c5Ve, phép chiếu là C5V (cau-truc-5d-ve.js), màu là c5Mau (cau-truc-5d-canh.js).
   Có khung riêng thay vì c5San vì cần máy quay bay tới từng chặng, tên không bị ẩn khi đứng sát nhau, và bấm được vào dây.
   Thứ đang chọn là một chuỗi: n|<nơi>, d|<đường>, a|<phòng>|<agent>. Mức nào cũng có màu cho nền tối, màu cho nền sáng */
const B5D_MUC = { tot: ['Chạy tốt', '#35b58a', '#1d8a63'], canh: ['Cần xem', '#f0a23c', '#c06a10'], nguy: ['Đang hỏng', '#ef5148', '#cf3029'], tat: ['Chưa nối hoặc đang tắt', '#8492a8', '#76849a'] };
const B5D_AI = { hong: 'nguy', dang: 'tot', doan: 'canh', cho: 'canh', ranh: 'ranh', tat: 'tat', chua: 'tat', khong_ro: 'tat' }, B5D_RANH = ['Agent sẵn sàng', '#8fbdf0', '#5b8fce'], B5D_THU = ['', '#5fd4ff', '#1c74c4'];
const B5D_KIEU = {
  toi: { ten: 'Ban đêm', nen: 'radial-gradient(90% 90% at 50% 42%, #1d3a70 0%, #101f45 48%, #070d22 100%)', suong: '#0c1836', sang: 0, luoi: '#6f95d8', be: '#26406f', nha: '#5d86c4', tt: '#5d9bf0' },
  sang: { ten: 'Ban ngày', nen: 'radial-gradient(90% 90% at 50% 40%, #ffffff 0%, #eaf1fa 50%, #cddbee 100%)', suong: '#e6eef8', sang: 1, luoi: '#7f9cc8', be: '#b9cbe4', nha: '#7fa3d6', tt: '#3f78c9' },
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

/* buoc: chặng đang chạy thử {tu, den, qua: [các chặng trước]}, không có thì null */
const b5dLam = (d, { chon, buoc, kieu, doc, im }) => {
  const K = B5D_KIEU[kieu], S = K.sang, hop = [], kinh = [], cau = [], day = [], hat = [], vat = [], nhan = [], duong = [], o = {}, cho = b5dCho(d, doc), [loai, a1, a2] = (chon || '').split('|');
  const rChon = loai === 'd' && d.day.find(r => r.id === a1), gan = !chon && !buoc ? null : new Set(buoc ? [buoc.tu, buoc.den] : rChon ? [rChon.tu, rChon.den] : loai === 'a' ? ['ph:' + a1] : [a1, ...d.day.filter(r => r.tu === a1 || r.den === a1).flatMap(r => [r.tu, r.den])]);
  const qua = new Set(buoc ? buoc.qua.flatMap(b => [b.tu, b.den]) : []), ro = id => !gan || gan.has(id) ? 1 : qua.has(id) ? .7 : .34;
  const nhat = (m, k) => S ? m.map(c => c * k + .8 * (1 - k)) : c5Nhat(m, k), mau = (muc, k = 1) => nhat(c5Mau(b5dMau(muc, S)), k), H = (x, y, z, w, h, s, m, den = 0, cua = 0) => hop.push(x, y, z, w, h, s, ...m, 1, den, cua), C = (x, y, z, r, m, sang = .3, R = 0, pha = 0, nhanh = 0) => cau.push(x, y, z, r, R, pha, nhanh, .25, ...m, sang);
  const V = (id, x, z, w, h, s) => vat.push({ id, x, y: 0, z, w, h, d: s }), vong = (R, k, x = 0, z = 0) => day.push(x, -.3, z, R, 0, 0, -1, 1.2, ...c5Mau(K.luoi), k);
  /* Lưới sàn và vòng quanh Trung tâm */
  for (let i = -8; i <= 8; i++) day.push(i * 12, -.6, -100, i * 12, -.6, 100, 0, .7, ...c5Mau(K.luoi), S ? .2 : .13, -100, -.6, i * 12, 100, -.6, i * 12, 0, .7, ...c5Mau(K.luoi), S ? .2 : .13); vong(9.5, .7); vong(11, .3); vong(doc ? 13 : 15, .2);
  for (const n of d.nut) {
    const [x, z] = cho[n.id], k = ro(n.id), m = mau(n.muc, k), den = n.muc === 'tat' ? .05 : gan?.has(n.id) ? .9 : .5, id = 'n|' + n.id; let cao = 5;
    if (n.tang === 'tt') { const t = nhat(c5Mau(K.tt), k); cao = 19; H(x, -.4, z, 14, 1, 14, nhat(c5Mau(K.be), k), .4); H(x, .6, z, 10.5, 1.2, 10.5, t, .5); H(x, 1.8, z, 7.4, 9, 7.4, t, .85, 1); H(x, 10.8, z, 5.2, 2.2, 5.2, t, 1); C(x, 15.4, z, 2.4, m, 1); if (!im) { C(x, 15.4, z, .5, mau('thu', k), 1, 4.4, 0, .9); C(x, 15.4, z, .5, mau('thu', k), 1, 4.4, 3.14, .9); } V(id, x, z, 14, 18, 14); o[n.id] = { r: 7.2, y: 5 }; }
    else if (n.tang === 'da') { cao = 8.4; H(x, -.4, z, 7, .7, 7, nhat(c5Mau(K.be), k)); H(x, .3, z, 4.6, 6, 4.6, nhat(c5Mau(K.nha), n.muc === 'tat' ? k * .6 : k), n.muc === 'tat' ? .05 : .7, 1); H(x, 6.3, z, 5, .9, 5, m, 1); V(id, x, z, 7, 7.4, 7); o[n.id] = { r: 3.4, y: 3 }; }
    else if (n.tang === 'nguoi') { cao = 7; [[-3.4, 1], [0, -.6], [3.4, 1]].forEach(([dx, dz]) => { H(x + dx, -.4, z + dz, 2, 3.4, 1.7, nhat(c5Mau(K.tt), k), .4); C(x + dx, 4.4, z + dz, 1.15, mau('ranh', k), .25); }); V(id, x, z, 10, 6, 5); o[n.id] = { r: 5, y: 2.4 }; }
    else if (n.tang === 'ai') { const p = d.phong.find(q => 'ph:' + q.ma === n.id), ds = p?.vai || [], c = doc ? 7 : 5, h = Math.ceil(ds.length / c) || 1, w = doc ? 40 : 19, s = Math.max(2, h) * 3.5 + 1.4, b = (w - 2) / c; cao = 5.4;
      H(x, -.6, z, w, 1, s, nhat(c5Mau(K.be), k), .3); H(x, -.62, z, w + .8, .4, s + .8, m, .8); V(id, x, z, w, .6, s); o[n.id] = { w: w / 2, s: s / 2, y: .8 };
      ds.forEach((v, i) => { const id2 = `a|${p.ma}|${v.ma}`, muc = B5D_AI[v.tt] || 'tat', px = x - w / 2 + 1 + b * (i % c + .5), pz = z + (Math.floor(i / c) - (h - 1) / 2) * 3.5, k2 = loai === 'a' ? id2 === chon ? 1 : .4 : k, lam = v.tt === 'dang', y = lam ? 3 : v.tt === 'hong' ? 2.6 : muc === 'tat' ? .7 : 1.4;
        H(px, .4, pz, 1.9, y, 1.9, mau(muc, k2), lam ? 1 : .3); if (lam || v.tt === 'hong') C(px, y + 1.3, pz, .6, mau(muc, k2), 1); if (lam && !im) C(px, y + 1.3, pz, .24, mau('thu', k2), 1, 1.3, i, 3); V(id2, px, pz, 2.2, y + 1.6, 2.2);
        if (id2 === chon || chon === id && (lam || v.tt === 'hong')) nhan.push({ id: id2, p: [px, y + 2.4, pz], chu: `${v.goi}, ${v.ngan}`, cap: id2 === chon ? 0 : 2 }); }); nhan.push({ id, p: [x, 1.2, z - s / 2], chu: n.ten.replace(/^Phòng /, ''), muc: n.muc, cap: gan?.has(n.id) ? 0 : 1 }); continue; }
    else { H(x, -.4, z, 5.6, .7, 5.6, nhat(c5Mau(K.be), k), .3); H(x, .3, z, 2.6, 1.1, 2.6, m, .6); C(x, 3.3, z, 1.75, m, den); V(id, x, z, 5.6, 5.4, 5.6); o[n.id] = { r: 2.9, y: 2.6 }; }
    nhan.push({ id, p: [x, cao, z], chu: n.ten, muc: n.muc, cap: gan?.has(n.id) ? 0 : 1, to: n.tang === 'tt' });
  }
  /* Đầu dây nằm ở mép vật, lệch sang phải theo chiều đi để hai chiều không trùng nhau */
  const mep = (id, dx, dz) => { const v = o[id], [x, z] = cho[id], r = v.r ?? Math.min(v.w / Math.max(1e-4, Math.abs(dx)), v.s / Math.max(1e-4, Math.abs(dz))); return [x + dx * r - dz * .9, v.y, z + dz * r + dx * .9]; };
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
  const tam = id => [cho[id][0], 4, cho[id][1]], nhin = buoc ? [buoc.tu, buoc.den] : rChon ? [rChon.tu, rChon.den] : gan && cho[loai === 'a' ? 'ph:' + a1 : a1] ? [loai === 'a' ? 'ph:' + a1 : a1] : [];
  return { chay: !!buoc, hop, kinh, cau, day, hat, vat, nhan, duong, nhin: nhin.filter(i => cho[i]).map(tam), suong: c5Mau(K.suong), xaS: 330, sang: S };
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
  return { dung };  /* dung(true): dựng lại và bay tới thứ đang chọn; dung(): chỉ thay số, giữ nguyên chỗ đang nhìn */
};
/* Dấu tình trạng: mỗi mức một hình, không chỉ khác màu */
const b5dDau = (muc, sang = 1) => html`<i class="b5d-d ${muc}" style="--m:${b5dMau(muc, sang)}"></i>`;
