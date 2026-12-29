'use strict';
/* Không gian 5D: ba phân cảnh. Mỗi hàm nhận số liệu và thứ đang chọn, trả các vật cần vẽ (hop, kinh, cau, day, hat), vật bấm được (vat), nhãn (nhan) và chỗ đặt máy quay */
const c5Mau = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const C5_MUC = [['Chưa ai gọi', '#8492a8'], ['Chạy tốt', '#35b58a'], ['Trả lời chậm', '#f0a23c'], ['Đang lỗi', '#ef5148']], C5M = C5_MUC.map(([, m]) => c5Mau(m));
const C5_LOP = ['Màn hình', 'Đường API', 'Nghiệp vụ', 'Bảng dữ liệu'], C5_DAY = [c5Mau('#8fb4ff'), c5Mau('#5fd4ff'), c5Mau('#ffab5c')], C5_DAY_SANG = [c5Mau('#5577b8'), c5Mau('#1c86b8'), c5Mau('#d5661a')];
const c5Ngau = n => { const x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); }, c5Nhat = (m, k) => m.map(x => x * k);
/* Chọn một thứ thì chỉ nó và những gì nối thẳng với nó còn sáng */
const c5Lien = (d, chon) => { if (!chon) return null; if (chon.cn != null) return new Set(d.cn[chon.cn][6]); const s = new Set([chon.nut]); d.day.forEach(([a, b]) => { if (a === chon.nut) s.add(b); if (b === chon.nut) s.add(a); }); return s; };
/* Dây và hạt sáng: nhiều lượt gọi thì dây dày, hạt nhiều và nhanh */
const c5Noi = (d, chon, lien, o, { nhieu, vong, mau, co, hat, mo }) => {
  const day = [], ra = [], lon = Math.log1p(Math.max(1, ...d.day.map(r => r[3]))), ds = lien ? d.day.filter(([a, b]) => chon.cn != null ? lien.has(a) && lien.has(b) : a === chon.nut || b === chon.nut).slice(0, 260) : d.day.slice(0, nhieu);
  ds.forEach(([a, b, k, n], i) => { const p = o[a], q = o[b]; if (!p || !q) return; const v = Math.log1p(n) / lon, m = mau[k], c = vong(p, q); day.push(...p, ...q, c, lien ? 1.4 + 1.6 * v : .8 + 1.5 * v, ...m, lien ? .75 : mo + .3 * v);
    if (n) for (let j = 0, x = 1 + Math.round(2 * v); j < x; j++) ra.push(...p, ...q, c, c5Ngau(i * 7 + j), .07 + .2 * v, co * (.7 + .6 * v), ...(hat || mau)[k], .95); });
  return [day, ra];
};
const c5Chia = (ds, x, z, w, h) => { if (!ds.length) return []; if (ds.length === 1) return [[ds[0], x, z, w, h]]; const tong = ds.reduce((a, r) => a + r.to, 0); let i = 0, a = 0; while (i < ds.length - 1 && (a + ds[i].to / 2 < tong / 2 || !i)) a += ds[i++].to; const k = a / tong; return w > h ? [...c5Chia(ds.slice(0, i), x, z, w * k, h), ...c5Chia(ds.slice(i), x + w * k, z, w * (1 - k), h)] : [...c5Chia(ds.slice(0, i), x, z, w, h * k), ...c5Chia(ds.slice(i), x, z + h * k, w, h * (1 - k))]; };
const c5Gom = d => { const g = d.mang.map((ten, i) => ({ ten, i, nut: [] })); d.nut.forEach((n, i) => g[n[2]].nut.push(i)); return g.filter(x => x.nut.length); };
const C5_CANH = {
  /* Mỗi mảng là một khu phố, mỗi tệp một tòa nhà: cao theo số dòng, cửa sổ sáng theo lượt gọi. Bảng dữ liệu là bồn thấp màu xanh dương */
  pho: { ten: 'Thành phố mã', ta: 'Mỗi khu là một mảng, mỗi tòa nhà là một tệp. Nhà càng cao tệp càng dài, cửa sổ càng sáng càng nhiều lượt gọi. Bồn thấp xanh dương là bảng dữ liệu.', nen: 'linear-gradient(#0f1a38 0%, #4a4478 4%, #dd9470 8%, #6a557c 12%, #3b3f68 100%)', lam: (d, chon) => {
    const lien = c5Lien(d, chon), hop = [], vat = [], nhan = [], dinh = [], lon = Math.log1p(Math.max(1, ...d.nut.map(n => n[5])));
    hop.push(0, -1.6, 0, 1500, 1, 1500, ...c5Mau('#1b2745'), 1, 0, 0);
    for (const [g, x, z, w, h] of c5Chia(c5Gom(d).map(g => ({ ...g, to: g.nut.length + 5 })).sort((a, b) => b.to - a.to), -56, -44, 112, 88)) {
      const W = w - 2.6, H = h - 2.6, cx = x + w / 2, cz = z + h / 2, n = g.nut.length; let cot = Math.max(1, Math.round(Math.sqrt(n * W / H))); const hang = Math.ceil(n / cot), bx = W / cot, bz = H / hang, r = Math.min(bx, bz) * .7;
      hop.push(cx, -.6, cz, W, .6, H, ...c5Mau(g.i % 2 ? '#33456f' : '#2b3c64'), 1, 0, 0); nhan.push({ p: [cx, .4, z + h - 1], chu: g.ten, cap: 1 });
      [...g.nut].sort((a, b) => d.nut[b][3] - d.nut[a][3]).forEach((i, k) => { const t = d.nut[i], bang = t[1] === 3, cao = bang ? .9 : 1.2 + Math.sqrt(t[3]) * .52, px = cx - W / 2 + bx * (k % cot + .5), pz = cz - H / 2 + bz * (Math.floor(k / cot) + .5), v = Math.log1p(t[5]) / lon, to = bang ? r * 1.12 : r, mo = lien && !lien.has(i);
        const m = c5Nhat(bang && t[4] < 2 ? c5Mau('#5d86c4') : t[4] ? C5M[t[4]] : c5Mau('#6f7f9e'), mo ? .28 : 1); hop.push(px, 0, pz, to, cao, to, ...m, 1, mo ? 0 : v, bang ? 0 : 1); dinh[i] = [px, cao + .1, pz]; vat.push({ nut: i, x: px, y: 0, z: pz, w: to, h: cao, d: to }); });
    }
    const [day, hat] = c5Noi(d, chon, lien, dinh, { nhieu: 130, vong: (p, q) => 2 + Math.hypot(p[0] - q[0], p[2] - q[2]) * .26, mau: C5_DAY, co: .62, mo: .1 });
    return { hop, day, hat, vat, nhan, dinh, suong: c5Mau('#6a557c'), xaS: 235, sang: 0, may: { t: [0, 7, 2], xoay: .42, cao: .35, xa: 112 } }; } },
  /* Mỗi mảng là một mặt trời, mỗi chức năng một hành tinh: cỡ theo số đường API, màu theo tình trạng */
  sao: { ten: 'Dải ngân hà', ta: 'Mỗi mặt trời là một mảng, mỗi hành tinh là một chức năng. Hành tinh càng to càng nhiều đường API. Dây giữa hai mặt trời là hai mảng gọi nhau.', nen: 'radial-gradient(90% 120% at 30% 20%, #2b2256 0%, #12143a 45%, #05060f 100%)', lam: (d, chon) => {
    const cau = [], day = [], hat = [], vat = [], nhan = [], tam = {}, nhom = {}; d.cn.forEach((c, i) => (nhom[c[2]] ??= []).push(i));
    const xep = Object.entries(nhom).sort((a, b) => b[1].length - a[1].length), rong = ds => 5 + ds.length * 1.25, da = [];
    xep.forEach(([m, ds], k) => { const R = rong(ds); let x = 0, z = 0; for (let s = 0; s < 900; s++) { const g = s * .35, r = s * .16; x = Math.cos(g) * r * 1.35; z = Math.sin(g) * r; if (da.every(o => Math.hypot(o[0] - x, o[1] - z) > o[2] + R + 3)) break; } da.push([x, z, R]); const y = (c5Ngau(k + 3) - .5) * 12; tam[m] = [x, y, z];
      const im = chon?.cn != null && !ds.includes(chon.cn); cau.push(x, y, z, 1.7 + Math.sqrt(ds.length) * .32, 0, 0, 0, 0, ...c5Nhat(c5Mau('#ffcf7a'), im ? .5 : 1), im ? .3 : 1); nhan.push({ p: [x, y + 4.2, z], chu: d.mang[m], cap: 1 });
      [...ds].sort((a, b) => d.cn[b][4] - d.cn[a][4]).forEach((i, j) => { const c = d.cn[i], v = { cn: i, x, y, z, R: 4.2 + j * 1.25, pha: c5Ngau(i + 1) * 6.28, nhanh: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : .16 / Math.sqrt(1 + j), nghieng: .16, r: .5 + Math.sqrt(c[5]) * .19 }, sang = !chon || chon.cn === i; vat.push(v);
        cau.push(x, y, z, v.r, v.R, v.pha, v.nhanh, v.nghieng, ...c5Nhat(C5M[c[3]], sang ? 1 : .4), c[3] === 3 ? 1 : sang ? .45 : .05); day.push(x, y, z, v.R, v.nghieng, 0, -1, .7, ...c5Mau('#9aa8e8'), chon?.cn === i ? .85 : .3); }); });
    const goi = {}; d.day.forEach(([a, b, k, n]) => { const x = d.nut[a][2], y = d.nut[b][2]; if (x !== y && tam[x] && tam[y]) { const o = goi[`${x}/${y}`] ??= [x, y, 0, 0, 0]; o[2]++; o[3] += n; if (k === 2) o[4] = 1; } });
    const lon = Math.log1p(Math.max(1, ...Object.values(goi).map(o => o[3])));
    Object.values(goi).forEach(([x, y, n, l, ghi], i) => { const v = Math.log1p(l) / lon, m = C5_DAY[ghi ? 2 : 1], c = 7; day.push(...tam[x], ...tam[y], c, 1 + Math.min(4, Math.sqrt(n) * .5), ...m, .26); if (l) for (let j = 0; j < 2 + v * 4; j++) hat.push(...tam[x], ...tam[y], c, c5Ngau(i * 9 + j), .05 + .12 * v, .55, ...m, .95); });
    for (let i = 0; i < 700; i++) { const g = c5Ngau(i) * 6.28, u = c5Ngau(i + 900) * 2 - 1, r = 230 + c5Ngau(i + 5000) * 90, s = Math.sqrt(1 - u * u), p = [Math.cos(g) * s * r, u * r, Math.sin(g) * s * r]; hat.push(...p, ...p, 0, 0, 0, .35 + c5Ngau(i + 77) * .75, ...c5Mau(i % 5 ? '#cfd9ff' : '#ffdca8'), .4 + c5Ngau(i + 31) * .5); }
    return { cau, day, hat, vat, nhan, dinh: [], suong: c5Mau('#0d0f2a'), xaS: 420, sang: 0, may: { t: [0, 0, 0], xoay: .4, cao: .66, xa: Math.max(48, ...da.map(o => (Math.hypot(o[0] / 1.35, o[1]) + o[2]) * 1.95)) } }; } },
  /* Bốn mặt kính chồng nhau, từ màn hình xuống bảng dữ liệu; lượt gọi rơi từ trên xuống */
  tang: { ten: 'Bốn tầng dữ liệu', ta: 'Bốn tầng từ màn hình xuống bảng dữ liệu, cùng một mảng thì đứng thẳng hàng. Hạt rơi là lượt gọi: xanh là đọc, cam là ghi.', nen: 'linear-gradient(#f7fafe 0%, #e4ecf7 60%, #cfdcee 100%)', chuToi: true, lam: (d, chon) => {
    const lien = c5Lien(d, chon), hop = [], kinh = [], cau = [], vat = [], nhan = [], o = [], W = 104, D = 40, CAO = [45, 30, 15, 0], mauT = ['#2f62b5', '#7d68c4', '#2a8a5c', '#b9791f'].map(c5Mau), lon = Math.log1p(Math.max(1, ...d.nut.map(n => n[5])));
    const gom = c5Gom(d), tong = gom.reduce((a, g) => a + Math.sqrt(g.nut.length) + 1.4, 0); let x = -W / 2;
    gom.forEach((g, k) => { const w = W * (Math.sqrt(g.nut.length) + 1.4) / tong; nhan.push({ p: [x + w / 2, CAO[3], D / 2 + 4], chu: g.ten, cap: 1 }); if (k % 2) CAO.forEach(y => kinh.push(x + w / 2, y - .1, 0, w, .12, D, ...c5Mau('#7f9cc8'), .13, 0, 0));
      for (let l = 0; l < 4; l++) { const ds = g.nut.filter(i => d.nut[i][1] === l).sort((a, b) => d.nut[b][5] - d.nut[a][5]), rong = w - 1.4, cot = Math.max(1, Math.round(Math.sqrt(ds.length * rong / (D - 4)))), hang = Math.max(1, Math.ceil(ds.length / cot)), bx = rong / cot, bz = Math.min(5, (D - 4) / hang);
        ds.forEach((i, j) => { const t = d.nut[i], v = Math.log1p(t[5]) / lon, s = Math.min(bx, bz) * (.42 + .4 * Math.min(1, Math.sqrt(t[3] || 200) / 26)), px = x + .7 + bx * (j % cot + .5), pz = (Math.floor(j / cot) - (hang - 1) / 2) * bz, mo = lien && !lien.has(i), y = CAO[l], m = (t[4] > 1 ? C5M[t[4]] : t[4] ? mauT[l] : c5Mau('#a9b6c9')).map(c => mo ? c * .2 + .72 : c), h = l === 0 ? s * .3 : l === 2 ? s : s * .5;
          if (l === 1) { cau.push(px, y + s * .6, pz, s * .56, 0, 0, 0, 0, ...m, v); vat.push({ nut: i, x: px, y: y + s * .6, z: pz, r: s * .56 }); } else { hop.push(px, y, pz, s, h, l === 0 ? s * .72 : s, ...m, 1, v, 0); vat.push({ nut: i, x: px, y, z: pz, w: s, h, d: s }); } o[i] = [px, y + h / 2, pz]; }); }
      x += w; });
    CAO.forEach((y, l) => { kinh.push(0, y - .35, 0, W + 4, .3, D + 4, ...mauT[l], .1, 0, 0); nhan.push({ p: [-W / 2 - 4, y + 1.5, D / 2], chu: C5_LOP[l], cap: 0 }); });
    const [day, hat] = c5Noi(d, chon, lien, o, { nhieu: 520, vong: () => 0, mau: C5_DAY_SANG, co: .55, mo: .07 });
    return { hop, kinh, cau, day, hat, vat, nhan, dinh: o, suong: c5Mau('#dfe8f4'), xaS: 420, sang: 1, may: { t: [0, 19, 0], xoay: .3, cao: .34, xa: 112 } }; } },
};
