'use strict';
/* Cảnh ba chiều của Phòng Marketing, Media, Quảng cáo: sáu trạm nối nhau theo đúng thứ tự làm, hai cổng duyệt đứng giữa, Trưởng phòng ở phía sau. Vẽ bằng bộ 5D chung (cau-truc-5d-*.js).
   d: số của /tt/api/phong-marketing. dang: đoạn đường có hạt chạy [{tu, den, mau}]. Vật mang mã: b:<bước>, c:<cổng>, v:<mã vai> */
const PMK_TT = { yen: ['Sẵn sàng', '#8fd0c4'], dang: ['Đang làm', '#4aa3ff'], cho: ['Chờ duyệt', '#f0b13c'], loi: ['Bị dừng', '#ef5148'], chua: ['Chưa nạp, đang tắt', '#5b6b88'] };
const pmkTT = v => !v.nay || !v.nay.bat ? 'chua' : v.nay.dang ? 'dang' : v.nay.hong ? 'loi' : v.nay.cho ? 'cho' : 'yen';
/* Đường việc đi: sáu bước xen hai cổng, theo đúng số liệu khai ở đội */
const pmkDay = d => d.buoc.flatMap(b => [{ id: 'b:' + b.so, b }, ...d.cong.filter(c => c.sau === b.so).map(c => ({ id: 'c:' + c.so, c }))]);
const pmkDang = d => { const day = pmkDay(d), ra = []; day.forEach((t, i) => { const tu = i ? day[i - 1].id : 'truong', n = t.b ? t.b.dang : t.c.cho; if (n) ra.push({ tu, den: t.id, mau: PMK_TT[t.b ? 'dang' : 'cho'][1] }); }); return ra; };
const pmkCanh = (d, chon, dang, mau) => {
  const day = pmkDay(d), cach = 104 / day.length, hop = [], vat = [], nhan = [], nut = [], hat = [], cau = [], o = {}, c = chon?.nut, San = c5Mau(mau), vaiO = c?.startsWith('v:') && d.vai.find(v => 'v:' + v.ma === c), sang = id => !c || c === id || vaiO && id === 'b:' + vaiO.buoc[0] || id.startsWith('v:') && c === 'b:' + d.vai.find(v => 'v:' + v.ma === id).buoc[0] ? 1 : .34;
  const H = (x, y, z, w, h, r, m, k = 1, den = 0, cua = 0) => hop.push(x, y, z, w, h, r, ...c5Nhat(m, k), 1, den, cua), V = (nut, x, z, w, h, r, y = 0) => vat.push({ nut, x, y, z, w, h, d: r }), N = (p, chu, cap, id, cham) => nhan.push({ p, chu, mau: cham, cap: c === id ? 0 : cap });
  /* Một agent: bàn làm việc, thân, đầu; chồng hồ sơ cạnh bàn là số việc đang giữ */
  const nguoi = (v, x, z, to = 1.5) => { const id = 'v:' + v.ma, t = pmkTT(v), m = c5Mau(PMK_TT[t][1]), k = sang(id), giu = v.nay ? Math.min(5, v.nay.dang + v.nay.cho) : 0; H(x, 0, z, 2.7 * to, .35 * to, 2.7 * to, t === 'chua' ? c5Mau('#4a5d85') : m, k, .9); H(x, .35 * to, z, 1.2 * to, 2 * to, 1.2 * to, c5Nhat(t === 'chua' ? c5Mau('#4a5d85') : m, .62), k, .8); cau.push(x, 3.3 * to, z, .85 * to, 0, 0, 0, 0, ...c5Nhat(t === 'chua' ? c5Mau('#4a5d85') : m, k), t === 'chua' ? 0 : t === 'yen' ? .45 * k : k); for (let i = 0; i < giu; i++) H(x + 1.9 * to, i * .5, z + .2, .9, .36, .9, c5Mau('#ffcf7a'), k, .6); V(id, x, z + .7 * to, 3.2 * to, 4 * to, 3 * to); N([x, 4.5 * to, z], v.goi, to > 2 ? 1 : 2, id, PMK_TT[t][1]); };
  for (let i = -11; i <= 11; i++) { const k = .15 * (1 - Math.abs(i) / 14); nut.push(i * 12, -1, -132, i * 12, -1, 132, 0, .8, ...c5Mau('#6f95d8'), k, -132, -1, i * 12, 132, -1, i * 12, 0, .8, ...c5Mau('#6f95d8'), k); } H(0, -.9, 2, 128, .5, 9, c5Mau('#1c3566'), 1, .6);
  day.forEach((t, i) => { const x = (i - (day.length - 1) / 2) * cach, k = sang(t.id);
    if (t.c) { const m = c5Mau(t.c.cho ? '#ffc14d' : '#a98a4a'); H(x, 0, -6, 1.8, 11, 1.8, m, k, .8); H(x, 0, 10, 1.8, 11, 1.8, m, k, .8); H(x, 10.4, 2, 2.4, 2, 19, m, k, 1); V(t.id, x, 2, 4, 12.4, 19); o[t.id] = [x, 6, 2]; return N([x, 13, 2], `Cổng ${t.c.so}. ${t.c.cho ? `${fmt.so(t.c.cho)} việc chờ` : t.c.ten}`, 1, t.id, t.c.cho ? '#f0a23c' : '#8fbdf0'); }
    const ds = d.vai.filter(v => v.buoc[0] === t.b.so), w = cach * .84; H(x, -.4, 2, w, .4, 27, c5Nhat(San, .42), k, .9); H(x, 0, -9.6, w * .9, 5 + Math.min(6, (t.b.dang || 0) * 1.6), 2.6, c5Nhat(San, .6), k, t.b.dang ? 1 : .35, 1); V(t.id, x, 2, w, .5, 27, -.4); V(t.id, x, -9.6, w * .9, 6, 2.6); o[t.id] = [x, 2.2, 2]; N([x, 11.6, -9.6], `${t.b.so}. ${t.b.ten}`, 1, t.id, t.b.dang ? '#35b58a' : '#8fbdf0');
    ds.forEach((v, j) => { const cot = ds.length > 2 ? 2 : 1, hang = Math.ceil(ds.length / cot); nguoi(v, x + (cot > 1 ? (j % 2 ? 1 : -1) * w * .24 : 0), hang > 1 ? -3.4 + Math.floor(j / cot) * (15 / Math.max(1, hang - 1)) * .75 : 3); }); });
  const tr = d.vai.find(v => !v.buoc.length); if (tr) { H(0, -.4, -24, 20, .4, 13, San, .8); nguoi(tr, 0, -25, 2.4); o.truong = [0, 5, -24]; }
  const vong = (p, q) => 2 + Math.hypot(p[0] - q[0], p[2] - q[2]) * .16, noi = (a, b, m, dam, r) => { const p = o[a], q = o[b]; if (p && q) nut.push(...p, ...q, vong(p, q), r, ...m, dam); }, xam = c5Mau('#8fa6cf');
  day.forEach((t, i) => { if (i) noi(day[i - 1].id, t.id, xam, .5, 2.4); if (t.b) noi('truong', t.id, San, .22, 1.2); }); noi(day.at(-1).id, day[0].id, c5Mau('#7fe0b8'), .22, 1.4);
  dang.forEach(({ tu, den, mau: m0, nhip = .3 }, i) => { const p = o[tu], q = o[den], m = c5Mau(m0); if (!p || !q) return; noi(tu, den, m, .85, 3.4); for (let j = 0; j < 4; j++) for (let e = 0; e < 6; e++) hat.push(...p, ...q, vong(p, q), (1 + j / 4 + i * .13 - e * .011) % 1, nhip, 1.15 * .8 ** e, ...m, .95 * .74 ** e); });
  /* Điện thoại đứng: nhìn dọc theo luồng để đủ sáu trạm trong màn hẹp */
  return { hop, cau, day: nut, hat, vat, nhan, dinh: [], suong: c5Mau('#0c1836'), xaS: 330, sang: 0, vien: .9, lac: 1, may: innerWidth < 860 ? { t: [0, 0, 0], xoay: 1.45, cao: .95, xa: 62 } : { t: [0, 1, -4], xoay: .08, cao: .66, xa: 80 } };
};
/* Bốn bối cảnh: cảnh của phòng ở trên và ba cảnh chung ở luong-canh.js. lam(d, chon, dang, màu phòng) */
const pmkMoHinh = (d, chon, mau) => {
  const day = pmkDay(d), c = chon?.nut, tr = d.vai.find(v => !v.buoc.length), cho = v => day.findIndex(t => t.b?.so === v.buoc[0]), cua = c?.startsWith('v:') && d.vai.find(v => 'v:' + v.ma === c), ve1 = v => { const t = pmkTT(v); return { id: 'v:' + v.ma, ten: v.goi, mau: PMK_TT[t][1], nguoi: 1, mo: t === 'chua', cao: v.nay ? v.nay.dang + v.nay.cho : 0, sang: t === 'dang' || t === 'cho' }; };
  return { chon: c, vong: true, nguon: tr ? [{ id: 'truong', nut: 'v:' + tr.ma, ten: tr.goi, mau, viec: ve1(tr) }] : [], ro: id => !c || c === id || !!(cua && cua.buoc.length) && id === 'b:' + cua.buoc[0] || c.startsWith('b:') && d.vai.some(v => 'v:' + v.ma === id && 'b:' + v.buoc[0] === c),
    tram: day.map(t => t.c ? { id: t.id, ten: `Cổng ${t.c.so}. ${t.c.cho ? `${fmt.so(t.c.cho)} việc chờ` : t.c.ten}`, mau: '#d99a2b', cong: 1, ban: 0, cho: t.c.cho } : { id: t.id, ten: `${t.b.so}. ${t.b.ten}`, mau, ban: t.b.dang || 0 }), viec: d.vai.filter(v => v.buoc.length).map(v => ({ ...ve1(v), o: cho(v), lan: 0 })) };
};
const PMK_CANH = {
  phong: { ten: 'Sàn làm việc', ta: 'Sáu trạm nối nhau, hai cổng duyệt đứng giữa, Trưởng phòng ở phía sau.', nen: LC_NEN, lam: pmkCanh },
  ...Object.fromEntries(Object.entries({ 'nha-may': 'Mỗi bước là một máy trên dây chuyền, agent đứng phía trước. Cổng vàng là chỗ chờ bạn duyệt.', nui: 'Việc leo từ bước 1 ở chân núi lên bước 6 ở đỉnh. Cổng vàng là chỗ chờ bạn duyệt.', 'tau-dien': 'Mỗi bước là một ga, agent đứng trên sân ga. Hết vòng thì tàu quay về bước 1 với điều vừa học.' }).map(([k, ta]) => [k, { ten: LC_CANH[k].ten, ta, nen: LC_CANH[k].nen, lam: (d, chon, dang, mau) => LC_CANH[k].lam(pmkMoHinh(d, chon, mau), dang) }])),
};
