'use strict';
/* Màn Văn phòng, phần 3: mặt bằng 32 x 20 m. x từ tây sang đông, z từ bắc (0) xuống nam (20, phía người xem).
   VP.dungCanh() trả hình khối và mọi chỗ ngồi, chỗ đứng, đường đi. Đổi ở đây thì chạy lại ban-cat/nuong-van-phong.js. */
(() => {
  const VP = window.VP, DO = VP.DO, M = VP.MAU, { son, go, tham, san, vai, kim, bong, den, man, tranh, giay } = VP.CL, P2 = Math.PI / 2;
  const W = VP.RONG = 32, H = VP.SAU = 20, CAO = VP.CAO = 2.4;
  /* khop: chữ không dấu trong tên phòng ở hồ sơ nhân sự */
  const PHONG = VP.PHONG = [
    { id: 'gd', ten: 'Giám đốc', khop: ['giam doc', 'lanh dao', 'dieu hanh', 'quan tri'], o: [0, 0, 6, 7] },
    { id: 'mkt', ten: 'Marketing', khop: ['marketing', 'quang cao', 'ads', 'content', 'noi dung', 'landing'], o: [6, 0, 13, 7] },
    { id: 'media', ten: 'Media', khop: ['media', 'video', 'thiet ke', 'hinh anh'], o: [13, 0, 20, 7] },
    { id: 'it', ten: 'IT', khop: ['it', 'cong nghe', 'ky thuat', 'du lieu'], o: [20, 0, 25, 7] },
    { id: 'hop2', ten: 'Phòng họp dự án', o: [25, 0, 32, 7], chung: 1 },
    { id: 'vh', ten: 'Vận hành', khop: ['van hanh', 'kho', 'giao', 'van don', 'ke toan', 'nhan su', 'hanh chinh'], o: [0, 9.6, 9, 20] },
    { id: 'sale', ten: 'Sale', khop: ['sale', 'ban hang', 'kinh doanh', 'cskh', 'cham soc', 'telesale'], o: [9, 9.6, 20, 20] },
    { id: 'hop1', ten: 'Phòng họp lớn', o: [20, 9.6, 26.4, 15.6], chung: 1 },
    { id: 'tra', ten: 'Phòng chờ', o: [26.4, 9.6, 32, 15.6], chung: 1 },
    { id: 'le', ten: 'Lễ tân', khop: ['le tan', 'tiep don'], o: [20, 15.6, 32, 20], chung: 1 }];

  /* Số của từng phòng trong bảng dời phòng (vp-canh.js): 1 tới 10 là phòng, 11 đồ ở hành lang, 12 nền và tường bao, 13 bên ngoài phòng */
  VP.KHU = Object.fromEntries([...PHONG.map(p => p.id), 'hanh', 'bao', 'ngoai'].map((k, i) => [k, i + 1])); const KHU = VP.KHU;

  /* Tường thẳng theo trục. kieu: dac (đặc), kinh (vách kính), cua (tường có cửa sổ). cua: [[vị trí giữa cửa, rộng]] đo từ đầu tường */
  const tuong = (D, x0, z0, x1, z1, kieu, cua = [], o = {}) => {
    const doc = x0 === x1, L = doc ? z1 - z0 : x1 - x0, day = o.day || (kieu === 'kinh' ? .05 : .12), cao = o.cao || CAO, doan = []; let a = 0;
    for (const [t, w] of [...cua].sort((p, q) => p[0] - q[0])) { doan.push([a, t - w / 2]); a = t + w / 2; } doan.push([a, L]);
    const hop = (t, w, y, h, d, cl, m, k) => doc ? D.hop(x0, y, z0 + t, d, h, w, cl, m, k) : D.hop(x0 + t, y, z0, w, h, d, cl, m, k);
    const kinh = (a, b, y0, y1) => { const q = doc ? [[x0, y1, z0 + a], [x0, y1, z0 + b], [x0, y0, z0 + b], [x0, y0, z0 + a]] : [[x0 + a, y1, z0], [x0 + b, y1, z0], [x0 + b, y0, z0], [x0 + a, y0, z0]]; D.mat(q, doc ? [1, 0, 0] : [0, 0, 1], bong, '#dfeef2', 1, 1, { kinh: 1, uv: [a, y1, b, y0] }); };
    for (const [p, q] of doan) {
      const w = q - p, t = (p + q) / 2; if (w < .02) continue; if (doc) D.can.push([x0 - day / 2, z0 + p, x0 + day / 2, z0 + q]); else D.can.push([x0 + p, z0 - day / 2, x0 + q, z0 + day / 2]);
      if (kieu === 'dac') { hop(t, w, 0, cao, day, son, o.mau || M.trang, { r: .004, luoi: .2 }); luoiTuong(D, doc, x0, z0, p, q, day, cao, o.mau || M.trang, o.mau2); hop(t, w, 0, .08, day + .02, son, '#dde2e7', { r: .003 }); continue; }
      const n = Math.max(1, Math.round(w / (o.buoc || 1.5))), y0 = kieu === 'cua' ? .75 : .07; if (kieu === 'cua') { hop(t, w, 0, y0, day, son, M.trang, { r: .004 }); luoiTuong(D, doc, x0, z0, p, q, day, y0, M.trang); hop(t, w, y0, .03, day + .12, son, '#f6f8fa', { r: .006, luoi: .2 }); }
      const kh = o.khung || '#1d3350'; hop(t, w, y0, .035, .05, kim, kh, { r: .003 }); hop(t, w, cao - .05, .05, .06, kim, kh, { r: .003 }); if (kieu === 'kinh') { hop(t, w, 0, .07, .05, kim, kh, { r: .003 }); if (!o.trong) hop(t, w, 2.02, .03, .045, kim, kh, { r: .003 }); }
      for (let i = 0; i <= n; i++) hop(p + w * i / n, .045, y0, cao - y0, .05, kim, kh, { r: .003 }); for (let i = 0; i < n; i++) kinh(p + w * i / n, p + w * (i + 1) / n, y0, cao);
    }
    for (const [t, w] of cua) { for (const s of [-1, 1]) hop(t + s * (w / 2 + .01), .05, 0, 2.1, day + .03, kim, '#1d3350', { r: .003 }); hop(t, w + .07, 2.1, .05, day + .03, kim, '#1d3350', { r: .003 }); if (kieu === 'dac') hop(t, w + .02, 2.15, cao - 2.15, day, son, o.mau || M.trang, { r: .004 }); if (o.canh === 0) continue; // cánh kính mở sẵn
      const e = o.canh || 1, c = t - w / 2, r = .03, C = w - .06; const q = doc ? [x0 + e * C / 2, z0 + c + r] : [x0 + c + r, z0 + e * C / 2]; D.hop(q[0], .02, q[1], doc ? C : .035, .06, doc ? .035 : C, kim, '#1d3350', { r: .003 }).hop(q[0], 2.02, q[1], doc ? C : .035, .06, doc ? .035 : C, kim, '#1d3350', { r: .003 }); const f = doc ? [[x0, 2.02, q[1]], [x0 + e * C, 2.02, q[1]], [x0 + e * C, .08, q[1]], [x0, .08, q[1]]] : [[q[0], 2.02, z0], [q[0], 2.02, z0 + e * C], [q[0], .08, z0 + e * C], [q[0], .08, z0]]; D.mat(f, doc ? [0, 0, 1] : [1, 0, 0], bong, '#dfeef2', 1, 1, { kinh: 1 }); D.ong(doc ? [[x0 + e * C * .9, .8, q[1] + .04], [x0 + e * C * .9, 1.3, q[1] + .04]] : [[q[0] + .04, .8, z0 + e * C * .9], [q[0] + .04, 1.3, z0 + e * C * .9]], .012, kim, '#c9ccce', 6); }
  };
  /* Hai mặt tường chia lưới mịn để ánh sáng, bóng đổ lên tường mềm */
  const luoiTuong = (D, doc, x0, z0, p, q, day, cao, m, m2) => { const na = Math.max(1, Math.round((q - p) / .16)), nb = Math.round(cao / .16), e = day / 2 + .004; for (const s of [-1, 1]) { const mm = s > 0 && m2 || m; doc ? D.mat([[x0 + s * e, cao - .005, z0 + p], [x0 + s * e, cao - .005, z0 + q], [x0 + s * e, 0, z0 + q], [x0 + s * e, 0, z0 + p]], [s, 0, 0], son, mm, na, nb) : D.mat([[x0 + p, cao - .005, z0 + s * e], [x0 + q, cao - .005, z0 + s * e], [x0 + q, 0, z0 + s * e], [x0 + p, 0, z0 + s * e]], [0, 0, s], son, mm, na, nb); } };

  VP.tuong = tuong; // pl-mat-bang.js dựng Phòng phát triển hệ thống bằng cùng loại tường

  VP.dungCanh = () => {
    const D = new VP.Dung(), r = VP.rd(7), ghe = [], dung = [], day = [];
    /* Chỗ ngồi bàn: trả số ghế; người ngồi ở sau bàn */
    const cho = (ph, x, z, g, o = {}) => D.vao(x, z, g, () => { const k = ghe.length, [X, Z] = D.ra(0, (o.d || .75) / 2 + .18), [rx, rz] = D.ra(o.loi ?? .62, (o.d || .75) / 2 + .55); ghe.push({ ph, x: X, z: Z, r: D.huong(), ra: [rx, rz], loai: 'ban' }); DO.cho(D, k, r, o); D.chan(0, 0, o.w || 1.5, o.d || .75); });
    const hopGhe = (ph, ds) => ds.forEach(([x, z, g]) => ghe.push({ ph, x, z, r: g, ra: [x + Math.sin(g) * .55, z + Math.cos(g) * .55], loai: 'hop' }));
    const ngoi = (ph, x, z, g, cao, ra) => ghe.push({ ph, x, z, r: g, ra, loai: 'nghi', cao }), diem = (ph, viec, x, z, g) => dung.push({ ph, viec, x, z, r: g });
    /* Cụm bàn đối mặt. ngang: các bàn xếp theo trục x */
    const cum = (ph, x, z, n, ngang, o = {}) => { const w = o.w || 1.5; for (let i = 0; i < n; i++) for (const s of [1, -1]) { const t = (i - (n - 1) / 2) * w; cho(ph, ngang ? x + t : x + s * .385, ngang ? z + s * .385 : z + t, ngang ? (s > 0 ? 0 : Math.PI) : s * P2, { man: r() * 9 | 0, man2: r() * 9 | 0, ghe: o.ghe, haiMan: r() < .35, khongTu: o.khongTu, ...o.bo }); } const L = n * w - .1; D.hop(x, .74, z, ngang ? L : .025, .36, ngang ? .025 : L, vai, '#eef2f6', { r: .008 }); D.hop(x, 1.1, z, ngang ? L : .03, .055, ngang ? .03 : L, vai, o.vach || M.song, { r: .008 }); }; // vách trắng, dải màu trên đỉnh

    /* Từ đây tới lần gọi sau, mọi khối thuộc phòng này. Bối cảnh nhiều tầng dời từng phòng theo số này; không đổi thứ tự đỉnh nên ánh sáng đã tính vẫn đúng */
    const cua = k => { D.ph = KHU[k]; }, T = (k, ...a) => { cua(k); tuong(D, ...a); };
    /* ---- Nền ---- */
    cua('bao');
    D.hop(W / 2, -.32, H / 2, W + .5, .3, H + .5, son, '#cfd3d8', { r: .02 });
    const nen = (k, x0, z0, x1, z1, cl, m) => cua(k) || D.mat([[x0, 0, z0], [x1, 0, z0], [x1, 0, z1], [x0, 0, z1]], [0, 1, 0], cl, m, Math.round((x1 - x0) / .25), Math.round((z1 - z0) / .25), { uv: [x0, z0, x1, z1] });
    nen('gd', 0, 0, 6, 7, go, '#b08a5e'); nen('mkt', 6, 0, 13, 7, tham, '#98a3af'); nen('media', 13, 0, 20, 7, san, '#ccd1d6'); nen('it', 20, 0, 25, 7, tham, '#6d7c8e'); nen('hop2', 25, 0, 32, 7, tham, '#9aa5b1'); nen('hanh', 0, 7, 32, 9.6, san, '#dfe2e5'); nen('vh', 0, 9.6, 9, 20, san, '#d0d5da'); nen('sale', 9, 9.6, 20, 20, tham, '#7a8ba0'); nen('hop1', 20, 9.6, 26.4, 15.6, tham, '#8f9baa'); nen('tra', 26.4, 9.6, 32, 15.6, go, '#c7a274'); nen('le', 20, 15.6, 32, 20, san, '#dfe2e5');
    /* ---- Tường ---- */
    T('bao', 0, 0, W, 0, 'cua', [], { day: .2, buoc: 1.6, khung: '#f3f6f9' }); T('bao', 0, 0, 0, H, 'kinh', [], { buoc: 2, khung: '#1d3350', trong: 1 }); T('bao', W, 0, W, 7, 'cua', [], { day: .2, khung: '#f3f6f9' }); T('le', W, 7, W, H, 'dac', [], { day: .2 });
    T('bao', 0, H, 20, H, 'kinh', [], { buoc: 2, trong: 1 }); T('bao', 20, H, W, H, 'kinh', [[6, 1.9]], { buoc: 2, trong: 1, canh: 0 });
    T('gd', 6, 0, 6, 7, 'dac', [], { mau: '#eef2f6', mau2: '#f1f4f7' }); T('mkt', 13, 0, 13, 7, 'dac', [], { mau2: '#eceff3' }); T('it', 20, 0, 20, 7, 'dac', [], { mau2: M.navy }); T('hop2', 25, 0, 25, 7, 'dac', []);
    T('gd', 0, 7, 6, 7, 'kinh', [[4.9, 1]], { canh: -1 }); T('mkt', 6, 7, 13, 7, 'kinh', [[5.8, 1.1]], { canh: -1 }); T('media', 13, 7, 20, 7, 'kinh', [[1.1, 1.1]], { canh: -1 }); T('it', 20, 7, 25, 7, 'kinh', [[4.1, 1]], { canh: -1 }); T('hop2', 25, 7, 32, 7, 'kinh', [[1.1, 1.1]], { canh: -1 });
    T('vh', 0, 9.6, 9, 9.6, 'kinh', [[7.6, 1.4]], {}); T('sale', 9, 9.6, 20, 9.6, 'kinh', [[2, 1.3], [9.6, 1.3]], {}); T('sale', 9, 9.6, 9, H, 'dac', [[6.6, 1.2]], { mau2: '#e6ebef' }); T('sale', 20, 9.6, 20, H, 'dac', [[8.2, 1.3]], { mau: '#e6ebef' });
    T('hop1', 20, 9.6, 26.4, 9.6, 'kinh', [[5.3, 1.1]], {}); T('tra', 26.4, 9.6, 26.4, 15.6, 'kinh', []); T('le', 20, 15.6, 26.4, 15.6, 'dac', [], { mau: M.song, mau2: '#f7f9fb' });

    /* ---- Giám đốc ---- */ cua('gd');
    D.vao(2.7, 3.1, 0, () => DO.tham(D, 4.2, 3.4, '#52647b')); cho('gd', 2.7, 2.7, Math.PI, { w: 2.1, d: .9, mat: M.oc, ghe: M.navy, lung: M.navy, haiMan: true, man: 0, man2: 5, dt: 1, loi: .8 });
    for (const x of [2.1, 3.3]) D.vao(x, 4.05, 0, () => DO.gheHop(D)), hopGhe('gd', [[x, 4.05, 0]]);
    D.vao(5.72, 2.2, -P2, () => DO.ke(D, r, 2.4, 2, { m: M.oc })); D.vao(.75, 5.6, P2, () => DO.sofa(D, 1.7, '#263c55')); ngoi('gd', .85, 5.6, -P2, .44, [1.6, 5.6]); D.vao(1.75, 5.65, 0, () => DO.banTra(D, .36)); D.vao(.5, .55, 0, () => DO.cay(D, r, 0, 1.7)); D.vao(5.93, 4.6, -P2, () => DO.khung(D, 11, .92, 1.2, .95)); D.vao(5.5, .5, 0, () => DO.cay(D, r, 1, 1));
    /* ---- Marketing ---- */ cua('mkt');
    cum('mkt', 9.2, 3.1, 2, false, { w: 1.6, vach: M.bien, bo: { haiMan: true, xach: 1 } }); cho('mkt', 11.9, 1.55, P2, { man: 2, w: 1.5, khongTu: true, loi: -.62 }); cho('mkt', 11.9, 3.25, P2, { man: 7, w: 1.5, khongTu: true });
    D.vao(6.1, 3.1, P2, () => DO.bangTrang(D, 2.4)); diem('mkt', 'bang', 6.75, 3.1, P2); D.vao(6.4, 6.2, P2, () => DO.ke(D, r, 1.2, 1.2, { tang: 3 })); D.vao(12.5, 5, 0, () => DO.cay(D, r, 2, 1.5)); D.vao(9.4, 6.4, 0, () => DO.cay(D, r, 1, .9));
    /* ---- Media: phông quay, bàn dựng ---- */ cua('media');
    D.vao(17.9, 1.75, 0, () => DO.phong(D)); D.vao(16.15, 2.5, -2.2 + Math.PI * 2, () => DO.denHop(D)); D.vao(19.55, 2.4, 2.3 + Math.PI * 2, () => DO.denHop(D, 1.9)); D.vao(17.8, 3.9, 0, () => DO.mayQuay(D)); diem('media', 'quay', 17.85, 4.45, 0);
    D.vao(17.9, 1.65, 0, () => { D.tru(0, 0, 0, .3, .72, son, '#f4f6f8', 32); D.chan(0, 0, .6, .6); for (const [x, z, h, m] of [[-.1, 0, .2, M.navy], [.04, .06, .16, M.vang], [.12, -.05, .22, '#f4f6f8']]) { D.tru(x, .72, z, .032, h, bong, m, 12); D.tru(x, .72 + h, z, .014, .04, bong, '#1b1d20', 8); } });
    cum('media', 14.35, 2.7, 2, false, { w: 1.6, khongTu: true, vach: M.song, bo: { haiMan: true, man: 6 } }); D.vao(19.7, 5.5, -P2, () => DO.ke(D, r, 1.7, 1.5, { tang: 4, m: '#f0f2f4' })); D.vao(17.4, 6.55, 0, () => DO.cay(D, r, 0, 1.4));
    /* ---- IT ---- */ cua('it');
    for (let i = 0; i < 3; i++) D.vao(24.4, .75 + i * .62, -P2, () => DO.mayChu(D, r)); cum('it', 21.75, 2.3, 2, false, { w: 1.6, khongTu: true, vach: M.navy, bo: { haiMan: true, man: 8 } }); diem('it', 'may', 23.55, 1.4, -P2); D.vao(20.08, 5.6, P2, () => DO.bangTrang(D, 1.6)); D.vao(24.4, 4.3, 0, () => DO.cay(D, r, 1, 1.1));
    /* ---- Họp dự án ---- */ cua('hop2');
    D.vao(28.7, 3.4, 0, () => { DO.tham(D, 5, 3.6, '#64768c'); hopGhe('hop2', DO.banHop(D, 3, 1.25, 3, r, '#8a5f3c')); }); D.vao(25.09, 3.4, P2, () => DO.tivi(D, 9, 1.9, .95)); diem('hop2', 'trinh', 26, 4.6, -P2 - .5); D.vao(31.4, .6, 0, () => DO.cay(D, r, 0, 1.6)); D.vao(31.35, 6.4, 0, () => DO.cay(D, r, 2, 1.3)); for (const x of [27.9, 29.5]) D.vao(x, 3.4, 0, () => DO.denTha(D, 1.95));
    /* ---- Hành lang ---- */ cua('hanh');
    for (const [x, k] of [[.6, 0], [14.6, 1], [19.4, 2], [31.3, 0]]) D.vao(x, x === 14.6 ? 9.15 : 7.5, 0, () => DO.cay(D, r, k, 1.3)); D.vao(16.6, 9.2, 0, () => { D.hop(0, 0, 0, 2.2, .42, .42, go, M.soi, { r: .01 }).mem(0, .4, 0, 2.16, .08, .42, vai, M.nem, .25); D.chan(0, 0, 2.2, .42); }); diem('hanh', 'noi', 7.2, 8.1, P2); diem('hanh', 'noi', 8.1, 8.1, -P2); diem('hanh', 'noi', 22.4, 8.2, P2); diem('hanh', 'noi', 23.3, 8.2, -P2);
    /* ---- Vận hành: kệ kho, bàn đóng gói, bàn làm việc ---- */ cua('vh');
    for (const z of [11.4, 14, 16.6]) D.vao(.5, z, P2, () => DO.keKho(D, r, 2.4)); D.vao(2.6, 19.35, Math.PI, () => DO.keKho(D, r, 2.6)); D.vao(3.1, 15.2, P2, () => { D.hop(0, .84, 0, 2.4, .04, .95, go, M.soi, { r: .005, luoi: .12 }); for (const a of [-1, 1]) for (const b of [-1, 1]) D.hop(a * 1.12, 0, b * .4, .06, .84, .06, kim, M.song, { r: .004 }); D.hop(0, .25, 0, 2.2, .03, .8, kim, '#b9bcc0', { r: .004 }); DO.thung(D, -.7, .88, -.1, .42, .3, .34); DO.thung(D, -.15, .88, -.2, .28, .18, .24); DO.thung(D, -.6, .28, 0, .5, .34, .4); DO.thung(D, .3, .28, 0, .45, .3, .4); D.xoay(.75, -.15, [[.03, .88], [.055, .88], [.055, .93], [.03, .93]], 14, bong, M.song); D.hop(.6, .88, .2, .28, .05, .2, kim, '#3a3e44', { r: .008 }); D.chan(0, 0, 2.4, .95); }); diem('vh', 'dong', 4, 14.7, P2); diem('vh', 'dong', 4, 15.7, P2); diem('vh', 'ke', 1.45, 11.6, P2); diem('vh', 'ke', 1.45, 16.4, P2);
    D.vao(3.1, 17.4, 0, () => { D.hop(0, .1, 0, 1.2, .04, .8, go, '#b98d5d', { r: .004 }).hop(0, 0, 0, 1.1, .1, .7, go, '#8a6a45', { r: .004 }); let y = .14; for (let i = 0; i < 3; i++) { DO.thung(D, -.28, y, 0, .5, .3, .6); DO.thung(D, .27, y, .02, .5, .3, .58); y += .3; } D.chan(0, 0, 1.2, .8); });
    cum('vh', 6.9, 13, 2, true, { w: 1.5, vach: '#8fbbe8' }); cum('vh', 6.7, 17.8, 2, true, { w: 1.5, vach: '#8fbbe8', khongTu: true }); D.vao(8.5, 19.4, 0, () => DO.cay(D, r, 1, 1)); D.vao(5.6, 10.1, 0, () => DO.mayIn(D)); D.vao(9.08, 14.6, P2, () => DO.dongHo(D));
    /* ---- Sale ---- */ cua('sale');
    for (const [x, z] of [[11.6, 13], [14.6, 13], [17.6, 13], [11.6, 17.4], [14.6, 17.4]]) cum('sale', x, z, 2, false, { w: 1.5, vach: [M.navy, M.bien, M.song][(x * 3 + z | 0) % 3], bo: { dt: 1, tai: 1 } });
    D.vao(19.9, 13.2, -P2, () => DO.tivi(D, 10, 2.1, 1)); diem('sale', 'bang', 18.95, 12.6, -P2); D.vao(17.75, 17.5, 0, () => { DO.tham(D, 2.4, 2.4, '#cfe0f3', 1); DO.banTra(D, .4); }); for (const [a, b] of [[0, 1], [2.1, 1], [4.2, 1]]) { const x = 17.75 + Math.sin(a) * b, z = 17.5 + Math.cos(a) * b; D.vao(x, z, a, () => DO.gheHop(D, M.nem)); ghe.push({ ph: 'sale', x, z, r: a, ra: [x + Math.sin(a) * .55, z + Math.cos(a) * .55], loai: 'hop' }); }
    D.vao(9.6, 19.35, 0, () => DO.cay(D, r, 0, 1.6)); D.vao(19.4, 10.2, 0, () => DO.cay(D, r, 2, 1.5)); D.vao(9.3, 12, P2, () => DO.ke(D, r, 2.2, 1.25, { tang: 3 })); D.vao(16.4, 19.5, 0, () => DO.cay(D, r, 1, 1));
    /* ---- Họp lớn ---- */ cua('hop1');
    D.vao(23.2, 12.6, 0, () => { DO.tham(D, 5, 3.9, '#5a6d85'); hopGhe('hop1', DO.banHop(D, 3.6, 1.4, 4, r)); }); D.vao(20.09, 12.6, P2, () => DO.tivi(D, 11, 2.2, .85)); diem('hop1', 'trinh', 20.85, 14.2, -P2 - .6); for (const x of [22.2, 23.2, 24.2]) D.vao(x, 12.6, 0, () => DO.denTha(D, 1.95, M.vang)); D.vao(25.9, 15.1, 0, () => DO.cay(D, r, 0, 1.5));
    /* ---- Khu trà ---- */ cua('tra');
    D.vao(31.55, 11.9, -P2, () => DO.quayTra(D, r, 3)); D.vao(31.5, 14.1, -P2, () => DO.tuLanh(D)); D.vao(31.65, 13.4, -P2, () => DO.cayNuoc(D)); D.vao(31.88, 11.4, -P2, () => DO.dongHo(D, 1.85)); diem('tra', 'pha', 30.9, 11, -P2); diem('tra', 'pha', 30.9, 12.2, -P2); D.vao(28.3, 11.4, 0, () => { D.xoay(0, 0, [[.26, 0], [.26, .02], [.03, .03], [.03, 1], [.42, 1.01], [.42, 1.04], [0, 1.04]], 30, go, M.soi); D.chan(0, 0, .7, .7); DO.denTha(D, 1.9, M.vang); }); for (const g of [.6, 2.7, 4.8]) { const x = 28.3 + Math.sin(g) * .72, z = 11.4 + Math.cos(g) * .72; D.vao(x, z, 0, () => DO.gheCao(D)); diem('tra', 'uong', 28.3 + Math.sin(g + .7) * .78, 11.4 + Math.cos(g + .7) * .78, g + .7); }
    D.vao(28.6, 14, 0, () => DO.tham(D, 3, 2.4, '#d5e3f2')); D.vao(28.6, 14.75, Math.PI, () => DO.sofa(D, 2.1)); for (const x of [28.1, 29.1]) ngoi('tra', x, 14.68, Math.PI, .44, [x, 13.95]); D.vao(28.6, 13.55, 0, () => DO.banTra(D, .38)); D.vao(26.85, 15, 0, () => DO.cay(D, r, 2, 1.6));
    /* ---- Lễ tân ---- */ cua('le');
    D.vao(23.2, 17.1, 0, () => { D.hop(0, 0, .2, 3, 1.05, .3, son, M.navy, { r: .01, luoi: .15 }).hop(0, 1.05, .16, 3.1, .04, .5, bong, '#f8fafc', { r: .006, luoi: .12 }).hop(0, .12, .353, 2.9, .03, .006, den, '#ffe2ae', { r: 0, tho: 1 }); D.chan(0, .2, 3, .4); }); cho('le', 23.2, 16.95, Math.PI, { w: 1.8, d: .6, khongTu: true, man: 1, dt: 1, khongChan: true }); D.mat([[21.7, 2.08, 15.71], [24.7, 2.08, 15.71], [24.7, 1.02, 15.71], [21.7, 1.02, 15.71]], [0, 0, 1], tranh, '#ffffff', 1, 1, { uv: [0, 0, 1, 1] });
    D.vao(30.3, 18.2, -P2, () => DO.sofa(D, 2, '#dfe5ec')); ngoi('le', 30.25, 17.8, P2, .44, [29.5, 17.8]); D.vao(29.1, 18.3, 0, () => DO.banTra(D, .38)); D.vao(31.4, 19.3, 0, () => DO.cay(D, r, 0, 1.7)); D.vao(20.6, 19.4, 0, () => DO.cay(D, r, 2, 1.6)); D.vao(26, 19.1, 0, () => D.hop(0, 0, 0, 2.2, .012, 1.1, tham, M.navy, { r: .004, luoi: .2 })); diem('le', 'cua', 26, 19.2, Math.PI); for (const [z, k] of [[16.6, 12], [9, 13], [8, 14]]) D.vao(31.89, z, -P2, () => DO.khung(D, k));
    for (let i = 0; i < 52; i++) D.hop(20.12 + i * .12, .09, 15.672, .085, CAO - .1, .01, son, '#fbfcfd', { r: .004 }); // tường trắng nan dọc sau chữ nổi
    D.vao(25.55, 16.15, .12, () => DO.manDung(D)); D.vao(24.35, 17.3, 0, () => { const p = D.p.length; D.vao(0, 0, -.1, () => DO.soIn(D, 7, .21, .297, .016)); D.vao(-.27, .02, .1, () => DO.danhThiep(D)); for (let i = p + 1; i < D.p.length; i += 3) D.p[i] += 1.0905; });
    return { ...D.xong(), ghe, dung };
  };
  /* Đèn trần: [x, z, rộng, sâu]. Chỉ dùng để tính ánh sáng và phản chiếu */
  VP.DEN = PHONG.flatMap(({ o: [a, b, c, d] }) => { const nx = Math.max(1, Math.round((c - a) / 2.6)), nz = Math.max(1, Math.round((d - b) / 2.8)), ds = []; for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) ds.push([a + (i + .5) * (c - a) / nx, b + (j + .5) * (d - b) / nz, 1.2, .3]); return ds; }).concat(Array.from({ length: 11 }, (_, i) => [1.5 + i * 2.9, 8.3, 1.6, .16]));
  VP.NANG = [-.62, .5, -.35]; // hướng tới mặt trời
})();
