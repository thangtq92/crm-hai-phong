'use strict';
/* Ba bối cảnh dùng chung cho mọi hình luồng việc: Dây chuyền nhà máy, Đường lên đỉnh núi, Tuyến tàu điện. Vẽ bằng bộ 5D chung (cau-truc-5d-*.js).
   Màn nào có luồng việc thì đổi số của mình sang dạng dưới đây rồi gọi LC_CANH[<mã>].lam(m, dang), không vẽ lại cảnh:
   m.nguon: nơi việc bắt đầu [{id, nut, ten, mau}]. m.tram: các chặng theo thứ tự [{id, ten, mau, cong, ban}], ban là số việc đang làm ở chặng, cho là số việc chờ duyệt ở cổng.
   m.viec: [{id, ten, mau, o, lan, cao, sang, nguoi, mo}]. o là chỗ đứng: 2 là đang ở chặng thứ ba, 1.5 là đã qua chặng hai và đang chờ chặng ba. lan: thuộc nơi bắt đầu thứ mấy. nguoi: vẽ người, không thì vẽ kiện hàng.
   m.ro(id): vật có liên quan tới thứ đang chọn không. m.chon: mã đang chọn. m.vong: làm xong thì quay về chặng đầu.
   dang: đoạn đang có việc chạy [{tu, den, mau, mauDam, nhip}]. Màn có bố cục riêng (Bản đồ 5D) thì lấy màu ở LC_KIEU */
const LC_NEN = 'radial-gradient(90% 90% at 50% 42%, #1d3a70 0%, #101f45 48%, #070d22 100%)';
/* Nền đêm, cùng kiểu với Bản đồ 5D ban đêm: khối xanh thẫm viền sáng, chỉ tình trạng và nơi gửi mới mang màu */
const LC_KIEU = {
  'nha-may': { ten: 'Dây chuyền nhà máy', nen: LC_NEN, suong: '#0c1836', vien: .9 },
  nui: { ten: 'Đường lên đỉnh núi', nen: LC_NEN, suong: '#0c1836', vien: .9 },
  'tau-dien': { ten: 'Tuyến tàu điện', nen: LC_NEN, suong: '#0c1836', vien: .9 },
};
/* Đồ nghề chung: gom vật, làm nhạt thứ không liên quan, nối dây, ghi tên */
const lcBo = (m, K) => {
  const B = { hop: [], kinh: [], cau: [], day: [], hat: [], vat: [], nhan: [], o: {}, cham: Object.fromEntries([...m.nguon.map(x => [x.nut || x.id, x.viec?.mau || x.mau]), ...m.viec.map(x => [x.id, x.mau])]) }, mau = c => typeof c === 'string' ? c5Mau(c) : c, nhat = (c, r) => r ? c : c5Nhat(c, .34);
  B.H = (x, y, z, w, h, d, c, r = true, den = 0, cua = 0) => B.hop.push(x, y, z, w, h, d, ...nhat(mau(c), r), 1, den, cua);
  B.K = (x, y, z, w, h, d, c, k = .2) => B.kinh.push(x, y, z, w, h, d, ...mau(c), k, 0, 0);
  B.C = (x, y, z, r, c, ro = true, sang = .2) => B.cau.push(x, y, z, r, 0, 0, 0, 0, ...nhat(mau(c), ro), sang);
  B.V = (nut, x, y, z, w, h, d) => B.vat.push({ nut, x, y, z, w, h, d });
  B.N = (nut, p, chu, cap) => { const t = m.tram.find(x => x.id === nut); B.nhan.push({ p, chu, cap: m.chon === nut ? 0 : cap, mau: t ? t.ban ? '#35b58a' : t.cho ? '#f0a23c' : '#8fbdf0' : B.cham[nut], uu: t && (t.cho || t.ban) ? 1 : 0 }); }; /* uu: trạm đang có việc thì được giữ tên trước */
  /* Sàn: lưới sáng mờ dần ra xa, vài vòng tròn quanh giữa */
  B.san = (y, R = 26) => { const c = mau('#6f95d8'); for (let i = -11; i <= 11; i++) { const k = .15 * (1 - Math.abs(i) / 14); B.day.push(i * 12, y, -132, i * 12, y, 132, 0, .8, ...c, k, -132, y, i * 12, 132, y, i * 12, 0, .8, ...c, k); } for (const [q, k] of [[1, .3], [1.5, .17], [2.1, .1]]) B.day.push(0, y, 0, R * q, 0, 0, -1, 1.2, ...c, k); };
  /* Cột đèn nhỏ làm mốc hai bên đường */
  B.cay = (x, y, z, k = 1) => { B.H(x, y, z, .22 * k, 2.6 * k, .22 * k, '#35599a'); B.C(x, y + 2.9 * k, z, .42 * k, '#6fd0ff', true, .7); };
  B.mau = mau;
  /* Một việc: kiện hàng có nẹp màu của nơi gửi, hoặc một người có chồng hồ sơ là số việc đang giữ */
  B.viec = (v, x, y, z, to = 1) => {
    const r = m.ro(v.id), c = mau(v.mau); let cao;
    if (v.nguoi) { cao = 4.3 * to; const sac = v.mo ? mau('#4a5d85') : c; B.H(x, y, z, 2.5 * to, .35 * to, 2.5 * to, sac, r, .9); B.H(x, y + .35 * to, z, 1.15 * to, 2 * to, 1.15 * to, c5Nhat(sac, .62), r, .8); B.C(x, y + 3.3 * to, z, .82 * to, sac, r, v.mo ? 0 : v.sang ? 1 : .45); for (let i = 0; i < Math.min(5, v.cao || 0); i++) B.H(x + 1.75 * to, y + i * .5, z + .2, 1.1, .36, 1.3, '#ffcf7a', r, .6); B.V(v.id, x, y, z, 3 * to, cao, 2.6 * to); }
    else { const h = 1.5 + Math.min(4, v.cao || 1) * .7; cao = h + .5; B.H(x, y, z, 3.5, h, 3.5, c, r, v.sang ? .8 : .2); B.H(x, y + h * .42, z, 3.64, .5, 3.64, m.nguon[v.lan]?.mau || '#ffffff', r, .3); B.H(x, y + h, z, 2.2, .24, 2.2, c.map(q => q * .5 + .5), r, 1); B.V(v.id, x, y, z, 3.6, h + .3, 3.6); }
    B.o[v.id] = [x, y + cao * .7, z]; B.N(v.id, [x, y + cao + .3, z], v.ten, 2);
  };
  /* Nối các chặng, nối việc với chặng kế, thả hạt ở đoạn đang chạy, rồi trả cảnh */
  B.xong = (dang, vong, may, them) => {
    const noi = (a, b, c, k, r, l) => { const p = B.o[a], q = B.o[b]; if (p && q) B.day.push(...p, ...q, l ?? vong(p, q), r, ...mau(c), k); }, xam = '#6f95d8', T = m.tram;
    T.forEach((t, i) => { if (i) noi(T[i - 1].id, t.id, xam, .55, 2.6); }); if (m.vong) noi(T.at(-1).id, T[0].id, '#35b58a', .35, 1.8);
    m.viec.forEach(v => { if (v.nguoi) return; const r = m.ro(v.id), k = Math.ceil(v.o); noi(v.id, T[k].id, v.mau, r ? .5 : .1, 1.4); });
    dang.forEach(({ tu, den, mau: c0, nhip = .32 }, i) => { const p = B.o[tu], q = B.o[den], c = mau(c0); if (!p || !q) return; const l = vong(p, q); noi(tu, den, c, .85, 3.4, l); /* mỗi hạt kéo một vệt sáng nhỏ dần phía sau */ for (let j = 0; j < 4; j++) for (let e = 0; e < 6; e++) B.hat.push(...p, ...q, l, (1 + j / 4 + i * .13 - e * .011) % 1, nhip, 1.2 * .8 ** e, ...c, .95 * .74 ** e); });
    return { hop: B.hop, kinh: B.kinh, cau: B.cau, day: B.day, hat: B.hat, vat: B.vat, nhan: B.nhan, dinh: [], suong: mau(K.suong), xaS: 420, sang: 0, vien: K.vien, lac: 1, may, ...them };
  };
  return B;
};
/* Chia việc vào từng khoảng: trước chặng (đang chờ) và tại chặng. Khoảng trống thì bỏ, riêng khoảng đầu luôn giữ khi có nhiều nơi gửi */
const lcKhoang = m => m.tram.flatMap((t, k) => [k - .5, k].map(v => ({ k, tram: v === k ? t : null, ds: m.viec.filter(x => x.o === v) })).filter(s => s.tram || s.ds.length || !k && m.nguon.length > 1));
const lcTen = t => t.ban ? `${t.ten}, ${fmt.so(t.ban)} việc` : t.ten, lcHep = () => innerWidth < 860;
const LC_CANH = {
  /* Việc nằm trên băng chuyền, mỗi chặng một máy; chỗ nào kiện dồn lại là chỗ đang nghẽn */
  'nha-may': { ...LC_KIEU['nha-may'], lam: (m, dang) => {
    const B = lcBo(m, LC_KIEU['nha-may']), { H, K, C, V, N, o } = B, S = Math.max(1, m.nguon.length), nhieu = S > 1, rong = nhieu ? 9.4 : 7, Z = nhieu ? S * rong : rong, zL = l => nhieu ? (l - (S - 1) / 2) * rong : 0;
    const ks = lcKhoang(m).map(s => { const lan = Array.from({ length: S }, (_, l) => s.ds.filter(v => nhieu ? v.lan === l : true)), cot = s.ds[0]?.nguoi ? s.ds.length : Math.max(0, ...lan.map(x => Math.ceil(x.length / 2))); return { ...s, lan, cot, w: s.tram ? s.ds[0]?.nguoi ? Math.max(13, cot * 3.6 + 4) : 14 + cot * 4.6 : Math.max(12, cot * 4.6 + 9) }; });
    const L = ks.reduce((a, s) => a + s.w, 0), x0 = -L / 2; let x = x0;
    B.san(-.7, 34); H(0, -.6, 0, L + 34, .6, Z + 42, '#142850'); for (const z of [-1, 1]) H(0, 0, z * (Z / 2 + 15), L + 28, .06, .7, '#a9803a');
    /* Băng chuyền: thân, mặt băng, con lăn */
    for (let l = 0; l < S; l++) { const z = zL(l), w = nhieu ? 8 : 5; H(0, 0, z, L + 8, 1.5, w, '#1c3566'); H(0, 1.5, z, L + 8.4, .25, w - .8, '#101f45'); for (let i = 0; i < L / 4; i++) H(x0 + i * 4 + 2, 1.76, z, .25, .05, w - .8, '#2c4c88'); }
    m.nguon.forEach((n, l) => { const r = m.ro(n.nut || n.id);
      if (nhieu) { const z = zL(l), xx = x0 - 9; H(xx, 0, z, 9, 8, 7.4, n.mau, r, .5, 1); H(xx, 8, z, 9.8, .8, 8, '#35599a', r, .3); H(xx + 4.6, 1.7, z, .5, 4, 4.6, '#0b1734', r); V(n.nut || n.id, xx, 0, z, 9.8, 8.8, 8); o[n.id] = [xx + 5, 4, z]; N(n.nut || n.id, [xx, 9.2, z], n.ten, 1); }
      else { const z = -Z / 2 - 16; H(0, 0, z, 16, 6, 7, '#1f3a6e', r, .2, 1); H(0, 6, z, 18, .6, 8.6, n.mau, r, .5); K(0, 6.6, z, 16, 5, 7, '#6fa3dc', .22); H(0, 12, z, 18, .6, 8.6, '#35599a', r, .3); B.viec({ id: n.nut || n.id, ten: n.ten, mau: n.viec?.mau || n.mau, nguoi: 1, cao: n.viec?.cao, sang: n.viec?.sang }, 0, 6.6, z, 1.2); B.nhan.at(-1).p[1] = 13.4; B.nhan.at(-1).cap = m.chon === (n.nut || n.id) ? 0 : 1; o[n.id] = [0, 6.4, z + 5]; } });
    for (const s of ks) { const cx = x + s.w / 2, dat = (v, xx, z, y = 1.76) => B.viec(v, xx, y, z, 1.25);
      if (s.tram) { const t = s.tram, r = m.ro(t.id), nguoi = s.ds[0]?.nguoi, mx = nguoi || !s.cot ? cx : x + 5.5, c = t.mau, cao = nhieu ? 11 : t.cong ? 9 : 8, zz = Z / 2 + 1.4;
        for (const z of [-1, 1]) H(mx, 0, z * zz, t.cong ? 1.6 : nhieu ? 2.4 : 4.6, cao, 1.8, t.cong ? c : '#1f3a6e', r, .3); H(mx, cao, 0, t.cong ? 2.2 : nhieu ? 3 : 6, t.cong ? 1.6 : nhieu ? 2 : 2.8, zz * 2 + 3, c, r, t.ban ? 1 : .35); if (!t.cong) { H(mx, cao + (nhieu ? 2 : 2.8), 0, nhieu ? 1.8 : 4, .5, zz * 2, '#35599a', r, .3); K(mx, 2, 0, 4.4, cao - 2, zz * 2 - 2, c, .16); }
        for (const z of [-1, 1]) { H(mx, cao + (t.cong ? 1.6 : 3.3), z * zz * .8, .4, 1.4, .4, '#4a6aa8', r); C(mx, cao + (t.cong ? 3.5 : 5.2), z * zz * .8, .75, t.ban || t.cho ? t.cong ? '#f0a23c' : '#35b58a' : '#3a5488', r, t.ban || t.cho ? 1 : .1); }
        V(t.id, mx, cao, 0, 6, 3.6, zz * 2 + 3); V(t.id, mx, 0, -zz, 4.6, cao, 1.8); o[t.id] = [mx, 3.4, 0]; N(t.id, [mx, nhieu && lcHep() ? cao - 2 : cao + 5.4 + (nhieu ? 0 : s.k % 2 * 6), 0], lcTen(t), 1);
        if (nguoi) s.ds.forEach((v, i) => dat(v, cx + (i - (s.ds.length - 1) / 2) * 3.6, Z / 2 + (i % 2 ? 10.6 : 5.2), 0));
        else s.lan.forEach((ds, l) => ds.forEach((v, i) => dat(v, x + 14 + Math.floor(i / 2) * 4.6, zL(l) + (ds.length > 1 ? i % 2 ? 2 : -2 : 0)))); }
      else s.lan.forEach((ds, l) => ds.forEach((v, i) => dat(v, x + s.w - 9 - Math.floor(i / 2) * 4.6, zL(l) + (ds.length > 1 ? i % 2 ? 2 : -2 : 0))));
      x += s.w; }
    return B.xong(dang, (p, q) => 2.5 + Math.hypot(p[0] - q[0], p[2] - q[2]) * .1, lcHep() ? { t: [0, 2, 0], xoay: nhieu ? 1.45 : 1.2, cao: nhieu ? 1.12 : .95, xa: L * (nhieu ? .92 : .8) } : { t: [nhieu ? -5 : 4, 3, 0], xoay: nhieu ? -.1 : .12, cao: .7, xa: Math.max(78, L * (nhieu ? 1.12 : .96)) }); } },
  /* Mỗi chặng một bậc núi, việc leo dần từ chân lên đỉnh; nhìn độ cao là biết việc tới đâu */
  nui: { ...LC_KIEU.nui, lam: (m, dang) => {
    const B = lcBo(m, LC_KIEU.nui), { H, C, V, N, o } = B, S = m.nguon.length, ks = lcKhoang(m), n = ks.length, D = n > 6 ? 9.5 : 13, Y = n > 6 ? 4.4 : 6.4, moc = ['#12294f', '#15305b', '#193868', '#1e4177', '#254c88', '#2f5a9c', '#3d6db4', '#5486cf', '#86b0ec'], sac = i => moc[Math.round(i / Math.max(1, n - 1) * (moc.length - 1))];
    const can = s => { const hang = s.ds[0]?.nguoi ? 1 : 2; return (Math.ceil(s.ds.length / hang)) * (s.ds[0]?.nguoi ? 6.4 : 4.7) + 16; }, W = []; for (let i = n - 1; i >= 0; i--) W[i] = Math.max(can(ks[i]), i === n - 1 ? 22 : W[i + 1] + 7);
    const z0 = -(n - 1) * D * .5, zB = i => z0 + (n - 1 - i) * D, yB = i => (i + 1) * Y;
    B.san(-.3, W[0] * .62); ks.forEach((s, i) => { H(0, i ? yB(i - 1) - .2 : -.2, z0, W[i], i ? Y + .2 : Y + .2, 2 * (zB(i) - z0) + D, sac(i)); H(0, yB(i), z0, W[i] - .6, .12, 2 * (zB(i) - z0) + D - .6, B.mau(sac(i)).map(x => Math.min(1, x * 1.1))); });
    /* Cây ở chân và hai bên sườn, mây quanh đỉnh, mặt trời */
    ks.forEach((s, i) => { if (i < n * .7) for (const d of [-1, 1]) for (let j = 0; j < 2; j++) B.cay(d * (W[i] / 2 - 1.6 - j * 2.6), yB(i), zB(i) + (c5Ngau(i * 9 + j + d) - .5) * D * .5 - 1, .75 + c5Ngau(i + j * 5) * .4); }); for (let i = 0; i < 26; i++) { const g = c5Ngau(i + 40) * 6.28, r = W[0] * .62 + c5Ngau(i + 90) * 34; B.cay(Math.cos(g) * r * 1.1, -.2, z0 + Math.sin(g) * (r + n * D * .55), 1 + c5Ngau(i) * .8); }
    for (const [R, k] of [[.72, .5], [.95, .26]]) B.day.push(0, yB(n - 1) + 1.4, z0, W[n - 1] * R, .12, 0, -1, 1.4, ...B.mau('#6fd0ff'), k);
    for (let i = 0; i < 90; i++) { const g = c5Ngau(i + 11) * 6.28, R = 120 + c5Ngau(i + 300) * 90, p = [Math.cos(g) * R, 18 + c5Ngau(i + 500) * 90, z0 + Math.sin(g) * R]; B.hat.push(...p, ...p, 0, 0, 0, .35 + c5Ngau(i + 77) * .5, ...B.mau('#cfe0ff'), .5); }
    m.nguon.forEach((g, l) => { const nut = g.nut || g.id, r = m.ro(nut), x = S > 1 ? (l - (S - 1) / 2) * Math.min(34, W[0] / S) : 0, z = zB(0) + D / 2 + 9; H(x, -.2, z, 8, 3.6, 6, g.mau, r, .5, 1); H(x, 3.4, z, 9, .7, 7, '#35599a', r, .3); H(x, 4.1, z, 5.4, 1.5, 4.6, g.mau, r, .4); V(nut, x, 0, z, 9, 6, 7); o[g.id] = [x, 4, z - 3]; N(nut, [x, 6.4, z], g.ten, 1); });
    ks.forEach((s, i) => { const y = yB(i) + .1, z = zB(i), nguoi = s.ds[0]?.nguoi;
      if (s.tram) { const t = s.tram, r = m.ro(t.id), dinh = i === n - 1, zt = z - D * .2; if (t.cong) { for (const d of [-1, 1]) H(d * 3.4, y, zt, 1, 5, 1, t.mau, r, .5); H(0, y + 5, zt, 9.4, 1, 1.6, t.mau, r, 1); H(0, y + 6, zt, 7, .7, 1.3, '#35599a', r, .4); } else { H(0, y, zt, 6.6, 3, 3.6, t.mau, r, t.ban ? .9 : .4, 1); H(0, y + 3, zt, 7.6, .7, 4.6, '#35599a', r, .3); H(0, y + 3.7, zt, 4.6, .8, 2.8, t.mau, r, .5); }
        if (dinh) { H(0, y + 4, zt, .4, 9, .4, '#9fc0f5', r); H(2.3, y + 10.2, zt, 4.4, 2.6, .25, '#ff5a45', r, .9); H(2.3, y + 11.1, zt + .05, 1.1, .9, .3, '#ffd35c', r, 1); } C(-4.6, y + .8, zt + 1, .8, t.ban || t.cho ? t.cong ? '#f0a23c' : '#35b58a' : '#3a5488', r, t.ban || t.cho ? 1 : .1);
        V(t.id, 0, y, zt, 9.4, 6, 4.6); o[t.id] = [0, y + 3.4, zt + 1]; N(t.id, n > 6 ? [-W[i] / 2 + 5, y + 1.6, z + D * .3] : [dinh ? -6 : 0, y + 7, zt], lcTen(t), 1); }
      const hang = nguoi ? 1 : 2, giua = s.tram ? 6.6 : 0; s.ds.forEach((v, j) => { const cot = Math.floor(j / hang), nC = Math.ceil(s.ds.length / hang), b = nguoi ? 6 : 4.6, d = s.tram ? cot % 2 ? -1 : 1 : 0, x = s.tram ? d * (giua + Math.floor(cot / 2) * b + b * .35) : (cot - (nC - 1) / 2) * b; B.viec(v, x, y, nguoi ? z + D * .14 : z + (j % hang ? D * .28 : -D * .08), 1.2); }); });
    const ca = yB(n - 1); return B.xong(dang, (p, q) => 2 + Math.hypot(p[0] - q[0], p[2] - q[2]) * .1, { t: [0, ca * (n > 6 ? .36 : .44), lcHep() ? 14 : n > 6 ? 7 : 9], xoay: .2, cao: lcHep() ? .82 : .46, xa: Math.max(W[0] * (lcHep() ? .92 : 1), (ca + n * D * .55) * (lcHep() ? 1 : n > 6 ? 1.38 : 1.62)) }); } },
  /* Mỗi nơi gửi một tuyến màu, mỗi chặng một ga; hàng sau đi sang phải, hàng trước quay về trái */
  'tau-dien': { ...LC_KIEU['tau-dien'], lam: (m, dang) => {
    const B = lcBo(m, LC_KIEU['tau-dien']), { H, K, C, V, N, o } = B, S = Math.max(1, m.nguon.length), nhieu = S > 1, ks = lcKhoang(m), Y = 5, lan = 5, nguoi = m.viec.some(v => v.nguoi), G = nguoi ? 44 : 34;
    ks.forEach(s => { const d = nguoi || !nhieu ? [s.ds] : m.nguon.map((_, l) => s.ds.filter(v => v.lan === l)); s.nhom = d; s.w = s.tram ? Math.max(15, nguoi ? Math.ceil(s.ds.length / (s.ds.length > 3 ? 2 : 1)) * 5.4 + 5 : 15 + Math.max(0, ...d.map(x => x.length)) * 4.3) : Math.max(12, Math.max(0, ...d.map(x => x.length)) * 4.3 + 4); });
    const tong = ks.reduce((a, s) => a + s.w, 0); let moc = 0, a = 0; while (moc < ks.length - 1 && (a + ks[moc].w / 2 < tong / 2 || !moc)) a += ks[moc++].w; const L = Math.max(a, tong - a, 46), zS = -G / 2, zT = G / 2, mx = L / 2 + 5;
    B.san(-.3, L * .5); H(0, -.2, 0, L + 46, .15, 7, '#152a52'); for (let i = -8; i <= 8; i++) H(i * (L + 40) / 17, -.04, 0, 2.6, .06, .35, '#35599a'); H(0, -.2, zS - 20, L + 120, .1, 9, '#16407c');
    /* Phố giữa hai hàng ga và bên kia sông */
    for (let i = 0; i < 12; i++) { const x = (i - 5.5) * (L + 24) / 12, k = c5Ngau(i + 7); H(x, -.2, nguoi ? -9.5 : i % 2 ? 7.2 : -7.2, 4.6, 2 + k * 2.6, 4, ['#274478', '#2b4a82', '#223e74', '#30518c'][i % 4], true, .25, 1); } for (let i = 0; i < 20; i++) { const x = (i - 9.5) * (L + 90) / 20, k = c5Ngau(i + 21); H(x, -.2, zS - 31 - k * 9, 6, 5 + k * 15, 6, ['#1b3263', '#20396e', '#182d5a'][i % 3], true, .3, 1); if (i % 2) B.cay(x + 3, -.2, zS - 13.4, 1); }
    for (let i = 0; i < 14; i++) B.cay((i - 6.5) * (L + 50) / 14, -.2, zT + 19 + c5Ngau(i) * 12, 1 + c5Ngau(i + 3) * .7);
    /* Đường ray trên cao: dầm, hai thanh ray, trụ. Nằm theo trục ngang hoặc trục dọc */
    const ray = (x1, z1, x2, z2, c) => { const x = (x1 + x2) / 2, z = (z1 + z2) / 2, w = Math.abs(x2 - x1), d = Math.abs(z2 - z1), ng = w > d; H(x, Y - 1, z, ng ? w : 3.2, .8, ng ? 3.2 : d, '#1d3768'); H(x, Y - .2, z, ng ? w : 2.5, .16, ng ? 2.5 : d, c, true, .6); for (let i = 0, sl = Math.max(1, Math.round((ng ? w : d) / 13)); i <= sl; i++) H(ng ? x1 + (x2 - x1) * i / sl : x, -.2, ng ? z : z1 + (z2 - z1) * i / sl, 1.3, Y - .8, 1.3, '#1a3160'); };
    const chinh = '#3f7ae0', xGa = {}; let x = -L / 2; ks.forEach((s, i) => { if (i === moc) x = L / 2; const di = i < moc ? 1 : -1; s.x = x + di * s.w / 2; s.di = di; s.z = i < moc ? zS : zT; x += di * s.w; if (s.tram) { s.gx = nguoi || !s.ds.length ? s.x : s.x - di * (s.w / 2 - 6.5); xGa[s.k] = s.gx; } });
    const dau = xGa[0], z1 = l => zS + (l - (S - 1) / 2) * lan; ray(nhieu ? dau : -L / 2 - 4, zS, mx, zS, chinh); ray(mx, zS, mx, zT, chinh); ray(-L / 2 - 4, zT, mx, zT, chinh); if (m.vong) ray(-L / 2 - 4, zS, -L / 2 - 4, zT, '#35b58a');
    m.nguon.forEach((g, l) => { const nut = g.nut || g.id, r = m.ro(nut); if (nhieu) { const z = z1(l), xx = -L / 2 - 7; ray(xx, z, dau, z, g.mau); H(xx - 3, -.2, z, 6, Y + 4, 4.2, g.mau, r, .6, 1); H(xx - 3, Y + 3.8, z, 6.6, .6, 4.6, '#35599a', r, .3); V(nut, xx - 3, 0, z, 6.6, Y + 4.6, 4.6); o[g.id] = [xx, Y + 2, z]; N(nut, [xx - 3, Y + 4.8, z], g.ten, 1); }
      else { H(0, -.2, 0, 10, 4, 6, g.mau, r, .6, 1); H(0, 3.8, 0, 11, .6, 7, '#35599a', r, .3); B.viec({ id: nut, ten: g.ten, mau: g.viec?.mau || g.mau, nguoi: 1, cao: g.viec?.cao, sang: g.viec?.sang }, 0, 4.4, 0, 1.3); B.nhan.at(-1).cap = m.chon === nut ? 0 : 1; o[g.id] = [0, 4.6, 0]; } });
    for (const s of ks) { const { z, gx, di } = s, t = s.tram;
      if (t) { const r = m.ro(t.id), w = nguoi ? s.w - 2 : 11, d = nguoi ? t.cong ? 7 : 12 : nhieu && !s.k ? S * lan + 3 : 9, za = nguoi ? z - d / 2 - 1.6 : z; H(nguoi ? s.x : gx, nguoi ? Y - 1 : Y - 1.3, za, w, .9, d, '#1f3a6e', r, .2); H(nguoi ? s.x : gx, Y - .12, za + (nguoi ? d / 2 - .4 : 0), w, .08, nguoi ? .6 : d, nguoi ? '#a9803a' : t.mau, r, .4); for (const k of [-1, 1]) H((nguoi ? s.x : gx) + k * w * .36, -.2, za, 1.4, Y - 1, 1.4, '#1a3160', r);
        const zm = nguoi ? za - d / 2 + 1.2 : za, cao = t.cong ? 5.4 : 6.6; if (t.cong) { for (const k of [-1, 1]) H(gx, Y - .2, z + k * 2.6, 1, cao, 1, t.mau, r, .6); H(gx, Y + cao - .2, z, 1.8, 1.2, 7, t.mau, r, 1); } else { for (const k of [-1, 1]) H(gx + k * w * .4, Y - .2, zm, .6, cao, .6, '#4a6aa8', r); if (!nguoi) for (const k of [-1, 1]) for (const q of [-1, 1]) H(gx + k * w * .4, Y - .2, za + q * (d / 2 - .6), .6, cao, .6, '#4a6aa8', r); H(gx, Y + cao - .2, nguoi ? zm : za, w * .96, .7, nguoi ? 4.4 : d, t.mau, r, t.ban ? 1 : .4); H(gx, Y + cao + .5, nguoi ? zm : za, w * .7, .4, nguoi ? 2.6 : d * .6, '#35599a', r, .3); }
        C(gx + (t.cong ? 0 : w * .42), Y + cao + 1.8, t.cong ? z : zm, .8, t.ban || t.cho ? t.cong ? '#f0a23c' : '#35b58a' : '#3a5488', r, t.ban || t.cho ? 1 : .1); V(t.id, gx, Y + cao - .4, nguoi && !t.cong ? zm : za, t.cong ? 3 : w, 2.2, nguoi && !t.cong ? 4.4 : d); V(t.id, nguoi ? s.x : gx, Y - 1.2, za, w, 1, d); o[t.id] = [gx, Y + 1.4, z]; N(t.id, [gx, Y + cao + 2.6, t.cong ? z : zm], lcTen(t), 1);
        if (nguoi) { const h = s.ds.length > 3 ? 2 : 1, cot = Math.ceil(s.ds.length / h); s.ds.forEach((v, i) => B.viec(v, s.x + (Math.floor(i / h) - (cot - 1) / 2) * 5.4 + (h > 1 && i % 2 ? 2 : 0), Y - .1, za + (h > 1 ? i % 2 ? 3.4 : -1 : 0), 1.15)); continue; } }
      /* Kiện đi tàu: mỗi kiện một toa, đứng trên ray của tuyến mình */
      s.nhom.forEach((ds, l) => ds.forEach((v, i) => { const xx = t ? gx + di * (9 + i * 4.3) : s.x + di * (s.w / 2 - 4 - i * 4.3), zz = nhieu && z < 0 && !s.k && !t ? z1(l) : z + (nhieu ? (l - (S - 1) / 2) * lan : 0); if (zz !== z && !(nhieu && !s.k && !t)) H(xx, Y - .9, zz, 4.5, .7, 3.4, '#1d3768'); B.viec(v, xx, Y, zz); })); }
    const R = Math.max(nguoi ? 92 : 74, L + 14); return B.xong(dang, (p, q) => Math.abs(p[2] - q[2]) < .1 ? .8 : 3 + Math.hypot(p[0] - q[0], p[2] - q[2]) * .08, { t: [0, 3, 0], xoay: lcHep() ? .35 : .14, cao: lcHep() ? .95 : .66, xa: lcHep() ? R * .84 : R * 1.02 }); } },
};
