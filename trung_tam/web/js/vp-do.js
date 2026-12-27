'use strict';
/* Màn Văn phòng, phần 2: đồ đạc. Mỗi hàm đặt một món quanh gốc hiện tại của bộ dựng D (vp-hinh.js). Mặt trước của món quay về +z.
   Người ngồi bàn quay mặt về -z (nhìn vào màn hình), ghế ở phía +z. Đổi hình khối ở đây thì phải chạy lại ban-cat/nuong-van-phong.js. */
(() => {
  const VP = window.VP, { son, go, tham, vai, kim, bong, la, den, man, phim, giay, van, tranh, led } = VP.CL;
  /* Màu theo Cẩm nang thương hiệu: nền trắng, nhịp xanh, vàng chỉ điểm vài chỗ. Gỗ sáng giữ ấm */
  const M = VP.MAU = { soi: '#d6b88f', soiDam: '#8a5f3c', oc: '#6b4a32', trang: '#f0f2f4', den: '#1d1f22', luoi: '#b9c4d0', navy: '#0D2B4D', song: '#2C5D91', bien: '#2F7FD0', troi: '#4FA3FF', suong: '#EAF4FF', nem: '#2d4763', da: '#41587A', vang: '#C99D3E', la: '#3f6b3a', laNon: '#6c9150', bia: '#c29a6c' };
  const SACH = [M.navy, M.song, '#f4f6f8', M.bien, M.suong, M.vang, M.da, '#9cc8f5', '#dfe5ec'];
  const DO = VP.DO = {};

  /* Ghế xoay văn phòng: chân năm nhánh, lưng lưới */
  DO.ghe = (D, m = M.luoi, o = {}) => {
    for (let i = 0; i < 5; i++) { const a = i * Math.PI * .4 + .3, c = Math.cos(a), s = Math.sin(a); D.ong([[c * .04, .09, s * .04], [c * .29, .062, s * .29]], .017, kim, '#e4e7ea', 5); D.tru(c * .29, 0, s * .29, .026, .05, bong, '#17181a', 7); }
    D.tru(0, .07, 0, .034, .2, kim, '#2b2d30', 9).tru(0, .26, 0, .02, .14, kim, '#b9bcc0', 8);
    D.hop(0, .385, 0, .26, .03, .28, bong, '#202225', { r: .01 }).mem(0, .41, -.01, .5, .085, .49, vai, m, .42);
    D.ong([[0, .4, .16], [0, .46, .27], [0, .62, .3], [0, .82, .3]], .016, kim, '#e4e7ea', 6);
    D.mem(0, .53, .262, .46, .48, .05, vai, o.lung || '#d9e0e8', .5, { cong: -.06, nga: -.1 });
    for (const s of [-1, 1]) { D.ong([[s * .2, .4, .06], [s * .275, .45, .06], [s * .275, .6, .05]], .013, kim, '#e4e7ea', 5); D.hop(s * .275, .605, .0, .06, .024, .23, bong, '#8e99a6', { r: .01 }); }
  };
  /* Ghế họp chân trượt, bọc vải */
  DO.gheHop = (D, m = '#dbe1e8') => {
    for (const s of [-1, 1]) D.ong([[s * .23, .42, .2], [s * .23, .03, .24], [s * .23, .015, .2], [s * .23, .015, -.22], [s * .23, .42, -.18]], .011, kim, '#c2c5c9', 5);
    D.mem(0, .41, 0, .48, .075, .47, vai, m, .4); D.mem(0, .5, .23, .46, .38, .06, vai, m, .45, { cong: -.05, nga: -.14 });
  };
  DO.gheCao = (D, m = M.soi) => { D.tru(0, 0, 0, .2, .015, kim, '#26282b', 18).tru(0, .01, 0, .018, .68, kim, '#26282b', 8).xoay(0, 0, [[.13, .27], [.145, .28], [.13, .29]], 16, kim, '#26282b').mem(0, .68, 0, .36, .06, .36, go, m, .7); };

  /* Màn hình máy tính. k: ô ảnh màn hình trong bảng ảnh 4 x 3 */
  DO.manHinh = (D, k, w = .61, y = 0) => {
    const h = w * .57, u = k % 4 / 4, v = (k >> 2) / 3; D.hop(0, y, -.02, .2, .008, .17, kim, '#d3d8de', { r: .003 }).hop(0, y, -.05, .045, .2, .012, kim, '#d3d8de', { r: .003 });
    D.hop(0, y + .13, -.026, w + .01, h + .02, .012, bong, '#15171a', { r: .004 }).mem(0, y + .17, -.05, w * .62, h * .66, .05, bong, '#e3e7eb', .25, { n: 14, k: 8 }).hop(0, y + .121, -.026, w + .01, .011, .014, kim, '#d3d8de', { r: .003 }); const a = y + .14, b = a + h, z = -.0185, x = w / 2;
    D.mat([[-x, b, z], [x, b, z], [x, a, z], [-x, a, z]], [0, 0, 1], man, '#ffffff', 1, 1, { uv: [u + .002, v + .002, u + .248, v + .331] });
  };
  DO.banPhim = D => { D.hop(0, 0, 0, .43, .014, .13, bong, '#26282c', { r: .005 }); D.mat([[-.205, .0148, -.058], [.205, .0148, -.058], [.205, .0148, .058], [-.205, .0148, .058]], [0, 1, 0], phim, '#2f3237', 1, 1, { uv: [0, 0, 15, 5] }); };
  DO.coc = (D, m = '#f8fafc') => { D.xoay(0, 0, [[.03, 0], [.037, .006], [.039, .09]], 12, bong, m).xoay(0, 0, [[.035, .09], [.034, .07], [0, .07]], 12, bong, '#4a2f1d').xoay(0, 0, [[.039, .09], [.035, .09]], 12, bong, m); D.ong([[.037, .07, 0], [.06, .066, 0], [.06, .03, 0], [.037, .024, 0]], .005, bong, m, 5); if (m === '#f8fafc') vong(D, 8, .0394, .02, .05); else { D.tru(0, .078, 0, .0397, .004, kim, M.vang, 14); D.tru(0, .004, 0, .0382, .003, kim, M.vang, 14); } };
  /* Bút ký thân navy, đai và kẹp vàng, đặt nằm */
  DO.but = D => { D.ong([[0, .005, -.066], [0, .005, .052]], .0046, bong, M.navy, 8).ong([[0, .005, .052], [0, .005, .066]], .0028, kim, M.vang, 6).ong([[0, .005, .002], [0, .005, .006]], .0051, kim, M.vang, 8).ong([[0, .0105, -.062], [0, .0105, -.026]], .0014, kim, M.vang, 4); };
  /* Ống bút trắng in biểu tượng, cắm bút navy, xanh, trắng */
  DO.ongBut = D => { D.xoay(0, 0, [[.036, 0], [.038, .004], [.038, .1], [.034, .1], [.034, .02], [0, .02]], 16, bong, '#f8fafc'); vong(D, 8, .0385, .024, .056); [[.012, .01, M.navy], [-.014, .006, M.bien], [.002, -.016, M.navy], [-.004, .018, '#f4f6f8']].forEach(([x, z, m]) => { D.ong([[x, .022, z], [x * 2.1, .15, z * 2.1]], .0042, bong, m, 6).ong([[x * 1.75, .117, z * 1.75], [x * 1.79, .121, z * 1.79]], .0048, kim, M.vang, 6); }); };
  /* Thùng rác navy viền vàng */
  DO.thungRac = D => { D.xoay(0, 0, [[.1, 0], [.125, .3], [.12, .3], [.098, .02], [0, .02]], 18, son, M.navy).tru(0, .288, 0, .1262, .008, kim, M.vang, 18); D.chan(0, 0, .24, .24); };
  DO.so = (D, m, w = .15, d = .21, h = .014) => D.hop(0, 0, 0, w, h, d, giay, m, { r: .003 }).hop(.003, h * .15, .002, w - .004, h * .7, d, giay, '#f3efe4', { tho: 1, r: 0 });
  DO.toGiay = (D, k = 6) => { D.hop(0, 0, 0, .21, .002, .297, giay, '#fbfcfe', { r: 0, tho: 1 }); DO.an(D, k, .21, .297, .0026); };
  /* Dán ấn phẩm (hình số k trong vp-nhan-dien.js) lên mặt nằm: đầu trang hướng -z, đọc được từ phía +z */
  DO.an = (D, k, w, d, y, uv = [k, 0, k + 1, 1]) => D.mat([[-w / 2, y, -d / 2], [w / 2, y, -d / 2], [w / 2, y, d / 2], [-w / 2, y, d / 2]], [0, 1, 0], tranh, '#ffffff', 1, 1, { uv });
  /* Sổ navy dập nhũ, hồ sơ năng lực, bìa hồ sơ */
  DO.soIn = (D, k = 5, w = .15, d = .21, h = .014) => { DO.so(D, k === 7 ? '#f4f6f8' : '#1D4676', w, d, h); DO.an(D, k, w - .003, d - .003, h + .0008); };
  DO.danhThiep = D => { for (const [x, z] of [[0, 0], [.004, -.003], [-.03, .062]]) D.hop(x, 0, z, .09, x > 0 ? .007 : .002, .054, giay, '#ffffff', { r: 0, tho: 1 }); DO.an(D, 9, .088, .052, .0078, [9, 0, 10, .46]); };
  DO.lich = D => { const a = .075, h = .13, z = .045; for (const s of [-1, 1]) D.mat([[-a, h, 0], [a, h, 0], [a, 0, s * z], [-a, 0, s * z]], [0, .33, s * .94], s > 0 ? tranh : giay, s > 0 ? '#ffffff' : M.navy, 1, 1, { uv: s > 0 ? [15, 0, 16, 1] : [0, 0, 1, 1] }); };
  DO.binh = D => { D.xoay(0, 0, [[.03, 0], [.034, .008], [.034, .17], [.026, .19]], 14, bong, '#fbfcfd').tru(0, .19, 0, .027, .035, kim, M.navy, 14).tru(0, .186, 0, .0285, .005, kim, M.vang, 14); vong(D, 8, .0345, .07, .05); };
  /* Biểu tượng in quanh thân tròn */
  const vong = (D, k, R, y, h) => { const n = 4, t = h * .75 / R / 2; for (let i = 0; i < n; i++) { const a = -t + i / n * 2 * t, b = a + 2 * t / n, g = (a + b) / 2, A = [Math.sin(a) * R, Math.cos(a) * R], B = [Math.sin(b) * R, Math.cos(b) * R]; D.mat([[A[0], y + h, A[1]], [B[0], y + h, B[1]], [B[0], y, B[1]], [A[0], y, A[1]]], [Math.sin(g), 0, Math.cos(g)], tranh, '#ffffff', 1, 1, { uv: [k + i / n, 0, k + (i + 1) / n, 1] }); } };
  /* Màn đứng giới thiệu .8 x 1.8 m */
  DO.manDung = D => { D.hop(0, 0, 0, .86, .07, .24, kim, '#dfe3e8', { r: .02 }).hop(0, .07, -.006, .8, 1.8, .006, giay, '#f7fbff', { r: 0 }); D.mat([[-.4, 1.87, 0], [.4, 1.87, 0], [.4, .07, 0], [-.4, .07, 0]], [0, 0, 1], tranh, '#ffffff', 2, 5, { uv: [10, 0, 11, 1] }); D.hop(0, 1.865, 0, .82, .025, .025, kim, '#dfe3e8', { r: .006 }); D.chan(0, 0, .86, .3); };
  DO.bonNho = (D, r, cao = .16) => { D.xoay(0, 0, [[.035, 0], [.05, .075], [.046, .075], [.044, .066], [0, .066]], 12, bong, ['#f4f6f8', '#f4f6f8', M.song][r() * 3 | 0]); for (let i = 0; i < 12; i++) D.la(0, .066, 0, r() * 6.3, cao * (.6 + r() * .5), .042, 1.35 - r() * .7, .9, r() < .5 ? M.la : M.laNon); };
  DO.denBan = D => { D.tru(0, 0, 0, .075, .015, kim, '#f2f4f6', 16); D.ong([[0, .01, 0], [-.03, .28, -.02], [.17, .43, 0]], .007, kim, '#e4e7ea', 6); D.xoay(.18, 0, [[.03, .455], [.062, .39]], 14, kim, '#f2f4f6').xoay(.18, 0, [[.056, .395], [0, .395]], 12, den, '#ffe9c4'); };

  /* Một chỗ ngồi: bàn w x .75, màn hình, bàn phím, ghế, đồ riêng. so: số ghế để tắt mở màn hình */
  DO.cho = (D, so, r, o = {}) => {
    const w = o.w || 1.5, d = o.d || .75, y = .72, gh = D.ghe;
    D.hop(0, y, 0, w, .028, d, go, o.mat || M.soi, { r: .004, luoi: .1, u: so * 1.7, v: so * .9 });
    if (!o.khongChan) for (const s of [-1, 1]) { D.hop(s * (w / 2 - .05), 0, 0, .04, y, .04, kim, '#f1f3f5', { r: .004 }).hop(s * (w / 2 - .05), 0, 0, .05, .02, d - .08, kim, '#f1f3f5', { r: .004 }).hop(s * (w / 2 - .05), y - .035, 0, .04, .035, d - .1, kim, '#f1f3f5', { r: .004 }); }
    const m = y + .028; D.ghe = so;
    if (o.haiMan) { D.vao(-.32, -.17, .16, () => DO.manHinh(D, o.man ?? 0, .56, m)); D.vao(.3, -.17, -.16, () => DO.manHinh(D, o.man2 ?? 5, .56, m)); } else D.vao(0, -.17, 0, () => DO.manHinh(D, o.man ?? 0, .64, m));
    D.ghe = gh; const dat = (x, z, g, f) => D.vao(x, z, g, () => { const p = D.p.length; f(); for (let i = p + 1; i < D.p.length; i += 3) D.p[i] += m; });
    D.hop(0, y + .003, d / 2, w - .01, .022, .004, son, M.navy, { r: 0, tho: 1 }); /* nẹp cạnh bàn navy */ dat(-.02, .16, 0, () => DO.banPhim(D)); dat(.31, .17, .08, () => D.mem(0, 0, 0, .06, .034, .105, bong, r() < .5 ? '#e8e8e6' : '#202327', .7, { n: 10, k: 6 })); dat(.31, .16, 0, () => D.hop(0, 0, .01, .22, .003, .19, vai, M.navy, { r: 0, tho: 1 }));
    if (!o.dt && r() < .8) dat(w / 2 - .2, -.02 - r() * .1, r() * 6, () => DO.coc(D, ['#f8fafc', '#f8fafc', M.navy][r() * 3 | 0]));
    if (!o.xach && r() < .75) dat(-w / 2 + .22, .12, .1 - r() * .4, () => { DO.soIn(D); D.vao(.1, .005, .06, () => DO.but(D)); });
    if (r() < .5) dat(-w / 2 + .25, -.17, r() * .5, () => { for (let i = 0; i < 3; i++) D.vao(r() * .01, 0, r() * .2, () => { const p = D.p.length; i < 2 ? DO.so(D, SACH[r() * 9 | 0], .16, .23, .022) : DO.soIn(D, r() < .6 ? 7 : 16, .16, .23, .022); for (let k = p + 1; k < D.p.length; k += 3) D.p[k] += i * .022; }); });
    else if (r() < .7) dat(-w / 2 + .18, -.2, r() * 6, () => DO.bonNho(D, r));
    if (!o.dt && r() < .55) dat(w / 2 - .33, .12, -.2 + r() * .5, () => DO.toGiay(D)); if (r() < .3) dat(w / 2 - .16, -.24, .5, () => DO.denBan(D));
    if (o.dt && r() < .75) dat(w / 2 - .4, -.02, r() * 6, () => DO.coc(D, r() < .6 ? '#f8fafc' : M.navy)); if (r() < .6) dat(-w / 2 + .1, -.06, r() - .5, () => DO.ongBut(D)); if (so % 3 === 0 && !o.khongChan) D.vao(-w / 2 + .2, .1, 0, () => DO.thungRac(D));
    if (o.dt) dat(w / 2 - .17, .12, -.15, () => DO.dienThoai(D)); if (o.tai && r() < .7) dat(-w / 2 + .3, .2, r() * 1.2 - .3, () => DO.taiNghe(D)); if (o.xach) dat(-w / 2 + .24, -.02, .35, () => DO.xachTay(D, (o.man ?? 0) + 2));
    if (r() < .45) dat(-w / 2 + .42, -.27, .15, () => DO.lich(D)); if (!o.dt && r() < .4) dat(w / 2 - .12, .16, r() - .5, () => DO.binh(D)); if (r() < .3) dat(-w / 2 + .1, .27, .2, () => DO.danhThiep(D));
    if (r() < .6) dat(w / 2 - .42 + r() * .1, .24, .2, () => D.hop(0, 0, 0, .072, .008, .15, bong, '#111316', { r: .003 }));
    D.vao(0, d / 2 + .2, (r() - .5) * .3, () => DO.ghe(D, o.ghe || M.luoi, o)); if (!o.khongTu) D.hop(w / 2 - .27, .04, .02, .38, .54, .5, son, '#f4f6f8', { r: .006 }).hop(w / 2 - .27, .4, .272, .1, .012, .012, kim, '#777b80', { r: .002 }).hop(w / 2 - .27, .22, .272, .1, .012, .012, kim, '#777b80', { r: .002 });
  };

  /* Tủ mở nhiều tầng, xếp sách, hộp, cây */
  DO.ke = (D, r, w = 1.6, h = 1.9, o = {}) => {
    const d = o.d || .34, m = o.m || M.soi, t = o.tang || 5, b = (h - .08) / t; for (const s of [-1, 1]) D.hop(s * (w / 2 - .014), 0, 0, .028, h, d, go, m); D.hop(0, 0, -d / 2 + .008, w - .05, h, .014, go, m, { v: 3 });
    for (let i = 0; i <= t; i++) { const y = .05 + i * b; D.hop(0, y - .025, 0, w - .056, .026, d - .01, go, m, { luoi: .16, v: i }); if (i === t) break; let x = -w / 2 + .06; while (x < w / 2 - .12) { const k = r(); if (k < .62) { const n = 3 + r() * 6 | 0; for (let j = 0; j < n && x < w / 2 - .06; j++) { const bw = .02 + r() * .03, bh = b * (.55 + r() * .28); D.hop(x + bw / 2, y, .02, bw, bh, .2, giay, SACH[r() * 9 | 0], { r: .003 }); x += bw + .001; } } else if (k < .74) { D.hop(x + .13, y, .01, .24, b * .55, .24, giay, ['#f4f6f8', M.song, '#cfe0f3'][r() * 3 | 0], { r: .008 }); x += .28; } else if (k < .84) { const X = x + .08; D.vao(X, .02, 0, () => { const p = D.p.length; DO.bonNho(D, r, .15); for (let q = p + 1; q < D.p.length; q += 3) D.p[q] += y; }); x += .2; } else x += .12 + r() * .15; } }
    D.chan(0, 0, w, d);
  };
  /* Kệ kho sắt, thùng hàng dán băng keo */
  DO.thung = (D, x, y, z, w, h, d) => { D.hop(x, y, z, w, h, d, giay, M.bia, { r: .004 }).hop(x, y + h, z, .05, .0015, d * .995, bong, M.song, { r: 0, tho: 1 }).hop(x, y + h * .55, z + d / 2, .05, h * .45, .0015, bong, M.song, { r: 0, tho: 1 }).hop(x + w * .24, y + h * .2, z + d / 2, w * .3, h * .35, .0015, giay, '#ffffff', { r: 0, tho: 1 }); const e = Math.min(w * .28, h * .34), X = x - w * .22, Y = y + h * .28, Z = z + d / 2 + .002; D.mat([[X - e * .4, Y + e, Z], [X + e * .4, Y + e, Z], [X + e * .4, Y, Z], [X - e * .4, Y, Z]], [0, 0, 1], tranh, '#ffffff', 1, 1, { uv: [8, 0, 9, 1] }); };
  DO.keKho = (D, r, w = 2.4, h = 2.1) => {
    const d = .55; for (const a of [-1, 0, 1]) for (const b of [-1, 1]) D.hop(a * (w / 2 - .02), 0, b * (d / 2 - .02), .04, h, .04, kim, M.song, { r: .003 });
    for (let i = 0; i < 4; i++) { const y = .12 + i * .52; D.hop(0, y, 0, w, .03, d, kim, '#c9ccce', { r: .003, luoi: .2 }); let x = -w / 2 + .05; while (x < w / 2 - .22) { const bw = .24 + r() * .22, bh = .16 + r() * .22; if (x + bw > w / 2) break; if (r() < .86) DO.thung(D, x + bw / 2, y + .03, (r() - .5) * .06, bw - .02, bh, .36 + r() * .1); x += bw; } } D.chan(0, 0, w, d);
  };

  /* Biểu tượng cỡ lớn trên bốn phía chậu cây */
  const vongTo = (D, R) => { for (let i = 0; i < 4; i++) D.vao(0, 0, i * Math.PI / 2, () => vong(D, 8, R * .955, .13, .17)); };
  /* Cây lớn trong chậu */
  DO.cay = (D, r, k = 0, cao = 1.5) => {
    const m = ['#f6f8fa', '#f6f8fa', '#dfe5ec'][k % 3], R = .2; D.xoay(0, 0, [[R * .74, 0], [R, .38], [R * .93, .38], [R * .9, .33], [0, .33]], 20, son, m).tru(0, .355, 0, R * 1.004, .008, kim, M.vang, 24); vongTo(D, R); D.chan(0, 0, .3, .3);
    if (k % 3 === 1) { for (let i = 0; i < 22; i++) { const g = r() * 6.3, l = cao * (.45 + r() * .4); D.vao(Math.cos(g) * r() * .1, Math.sin(g) * r() * .1, 0, () => D.la(0, .33, 0, g, l, .06, 1.5 - r() * .3, .35, r() < .5 ? '#4d7548' : '#7f9d5d', .5)); } return; } // lưỡi hổ
    const n = k % 3 ? 5 : 3; for (let j = 0; j < n; j++) { const g = j * 2.4 + r(), nga = .1 + r() * .16, H = cao * (.7 + r() * .3), q = t => [Math.cos(g) * nga * t * t, .33 + H * t * .62, Math.sin(g) * nga * t * t]; D.ong([0, .35, .7, 1].map(q), .011, go, '#6a5238', 5); for (let i = 0; i < 13; i++) { const t = .35 + i / 13 * .68, [x, y, z] = q(Math.min(1, t)); D.la(x, y, z, g + i * 2.4, .26 + r() * .2, k % 3 ? .1 : .2, .95 - r() * .5, 1.1 + r() * .5, r() < .35 ? M.laNon : r() < .5 ? '#2f5a34' : M.la); } }
  };

  DO.sofa = (D, w = 2, m = M.nem) => {
    D.hop(0, .1, 0, w, .2, .84, vai, m, { r: .03 }); const n = Math.round(w / .7), b = (w - .3) / n; for (let i = 0; i < n; i++) { const x = -w / 2 + .15 + b * (i + .5); D.mem(x, .27, .06, b + .01, .19, .7, vai, m, .3); D.mem(x, .4, -.27, b, .42, .2, vai, m, .38, { nga: -.16 }); }
    for (const s of [-1, 1]) { D.mem(s * (w / 2 - .08), .12, 0, .17, .46, .86, vai, m, .3); for (const z of [-.34, .34]) D.tru(s * (w / 2 - .1), 0, z, .018, .1, go, M.oc, 8); }
    D.mem(-w / 2 + .32, .47, -.1, .4, .36, .13, vai, m === M.nem ? M.suong : M.nem, .5, { nga: -.4 }).mem(w / 2 - .36, .47, -.1, .38, .34, .13, vai, M.vang, .5, { nga: -.45 }); D.chan(0, 0, w, .84);
  };
  DO.banTra = (D, r = .42) => { D.xoay(0, 0, [[r * .5, 0], [r * .5, .015], [.03, .02], [.03, .36], [r, .365], [r, .385], [0, .385]], 28, go, M.oc); D.vao(.1, .05, 0, () => { const p = D.p.length; D.so || 0; DO.soIn(D, 7, .2, .27, .012); D.vao(-.22, .08, 1, () => DO.coc(D)); for (let i = p + 1; i < D.p.length; i += 3) D.p[i] += .385; }); D.chan(0, 0, r * 1.7, r * 1.7); };
  DO.tham = (D, w, d, m, tron) => { if (tron) { const v = []; for (let i = 0; i < 40; i++) { const a = -i / 40 * 6.2832; v.push([Math.cos(a) * w / 2, Math.sin(a) * d / 2]); } D.phang(v, 0, .014, tham, m, 8); } else D.hop(0, 0, 0, w, .014, d, tham, m, { r: .006, luoi: .22 }); };

  /* Bàn họp bầu dục và ghế quanh bàn. so: chỗ ngồi trả về theo thứ tự */
  DO.banHop = (D, w, d, n, r, m = M.oc) => {
    const v = [], ghe = []; for (let i = 0; i < 56; i++) { const a = -i / 56 * 6.2832, e = .42; v.push([w / 2 * Math.sign(Math.cos(a)) * Math.abs(Math.cos(a)) ** e, d / 2 * Math.sign(Math.sin(a)) * Math.abs(Math.sin(a)) ** e]); } D.phang(v, .715, .035, go, m, 9);
    for (const s of w > d ? [-1, 1] : [0]) D.hop(s * w * .28, 0, 0, w > d ? .5 : w * .4, .72, w > d ? d * .42 : d * .5, son, '#eef1f4', { r: .02 }); D.hop(0, .75, 0, w * .16, .006, .1, kim, '#5b6066', { r: .002 }); D.chan(0, 0, w - .1, d - .1);
    const dai = w > d, L = dai ? w : d, N = dai ? d : w; for (const s of [-1, 1]) for (let i = 0; i < n; i++) { const t = (i + .5) / n * (L - .7) - (L - .7) / 2, x = dai ? t : s * (N / 2 + .27), z = dai ? s * (N / 2 + .27) : t, g = dai ? (s > 0 ? 0 : Math.PI) : (s > 0 ? Math.PI / 2 : -Math.PI / 2); D.vao(x, z, g + (r() - .5) * .16, () => DO.gheHop(D)); ghe.push([...D.ra(x, z), D.huong(g)]); const k = .2 + r() * .1, tx = dai ? x : s * (N / 2 - k), tz = dai ? s * (N / 2 - k) : z; if (r() < .7) D.vao(tx, tz, g, () => { const p = D.p.length; r() < .5 ? DO.toGiay(D) : DO.soIn(D, r() < .5 ? 5 : 16); D.vao(.2, -.06, 1, () => DO.coc(D)); for (let q = p + 1; q < D.p.length; q += 3) D.p[q] += .751; }); }
    return ghe;
  };

  /* Phòng quay: phông cong, đèn hộp, máy quay chân ba, bàn sản phẩm */
  DO.phong = D => { const n = 9, q = [[2.35, -1.2], [1.0, -1.2]]; for (let i = 0; i <= n; i++) { const a = i / n * Math.PI / 2; q.push([.75 * (1 - Math.sin(a)) + .003, -1.2 + .75 * (1 - Math.cos(a))]); } q.push([.003, 1.1]); for (let i = 0; i < q.length - 1; i++) { const [y0, z0] = q[i], [y1, z1] = q[i + 1]; D.mat([[-1.35, y0, z0], [1.35, y0, z0], [1.35, y1, z1], [-1.35, y1, z1]], [0, z1 - z0 + .001, y0 - y1 + .001], son, '#f3f5f7', 9, i === q.length - 2 ? 6 : i ? 1 : 5); } D.ong([[-1.5, 2.36, -1.2], [1.5, 2.36, -1.2]], .035, kim, '#c8cbce', 10); for (const s of [-1, 1]) D.ong([[s * 1.46, 0, -1.2], [s * 1.46, 2.36, -1.2]], .02, kim, '#24272b', 7); D.chan(0, -1.2, 3, .3); };
  DO.denHop = (D, h = 1.75) => { for (let i = 0; i < 3; i++) { const a = i * 2.1 + .5; D.ong([[0, .5, 0], [Math.cos(a) * .4, .01, Math.sin(a) * .4]], .011, kim, '#1f2225', 5); } D.ong([[0, .3, 0], [0, h, 0]], .014, kim, '#33373c', 7); D.vao(0, 0, 0, () => { const y = h - .1, q = (a, z) => [[-a, y + a, z], [a, y + a, z], [a, y - a, z], [-a, y - a, z]], T = q(.08, 0), S = q(.4, .34); for (let i = 0; i < 4; i++) { const j = (i + 1) % 4, n = [[0, 1, -.6], [1, 0, -.6], [0, -1, -.6], [-1, 0, -.6]][i]; D.mat([T[i], T[j], S[j], S[i]], n, vai, '#1a1c1f'); } D.mat(S, [0, 0, 1], den, '#fff4e2', 1, 1); }); D.chan(0, 0, .5, .5); };
  DO.mayQuay = D => { for (let i = 0; i < 3; i++) { const a = i * 2.094 + .5; D.ong([[0, 1.12, 0], [Math.cos(a) * .36, .01, Math.sin(a) * .36]], .014, kim, '#1c1e21', 6); } D.tru(0, 1.1, 0, .04, .1, kim, '#2b2e32', 10).hop(0, 1.2, 0, .13, .12, .17, bong, '#17191c', { r: .012 }).hop(0, 1.32, .02, .1, .025, .1, bong, '#17191c', { r: .008 }); D.ong([[0, 1.262, -.08], [0, 1.262, -.27]], .044, bong, '#101214', 14); D.ong([[0, 1.262, -.262], [0, 1.262, -.272]], .036, bong, '#3b4d74', 12); D.chan(0, 0, .5, .5); };
  /* Tủ máy chủ, đèn báo nhấp nháy */
  DO.mayChu = (D, r) => { D.hop(0, 0, 0, .6, 2, .8, kim, '#1b1d20', { r: .01, luoi: .2 }); for (let i = 0; i < 17; i++) { const y = .12 + i * .107; D.hop(0, y, .4, .5, .092, .012, bong, i % 5 === 3 ? '#4a4f56' : '#2a2d32', { r: .003 }); if (i % 5 !== 3) for (let j = 0; j < 5; j++) D.mat([[-.2 + j * .03, y + .055, .4125], [-.186 + j * .03, y + .055, .4125], [-.186 + j * .03, y + .04, .4125], [-.2 + j * .03, y + .04, .4125]], [0, 0, 1], led, r() < .7 ? '#4dff9a' : r() < .6 ? '#4db4ff' : '#ffb54d', 1, 1, { uv: [i * 7 + j, 0, i * 7 + j, 0] }); } D.chan(0, 0, .6, .8); };
  /* Tivi treo tường. k: ô ảnh màn hình */
  DO.tivi = (D, k, w = 1.9, y = 1.05) => { const h = w * .5625, u = k % 4 / 4, v = (k >> 2) / 3, x = w / 2; D.hop(0, y, 0, w + .03, h + .03, .045, bong, '#121417', { r: .006 }); D.mat([[-x, y + h + .015, .0235], [x, y + h + .015, .0235], [x, y + .015, .0235], [-x, y + .015, .0235]], [0, 0, 1], man, '#ffffff', 1, 1, { uv: [u + .002, v + .002, u + .248, v + .331] }); };
  DO.bangTrang = (D, w = 1.8) => { D.hop(0, .85, 0, w, 1.1, .025, bong, '#f5f6f6', { r: .006 }).hop(0, .84, .03, w * .8, .015, .06, kim, '#b9bcc0', { r: .004 }); const G = ['#EAC978', '#9cc8f5', '#cfe0f3', M.troi]; for (let i = 0; i < 12; i++) D.hop(-w * .4 + i % 6 * .13, 1.55 + (i / 6 | 0) * .13, .0135, .09, .09, .001, giay, G[i * 7 % 4], { r: 0, tho: 1 }); for (let i = 0; i < 4; i++) D.ong([[w * .1, 1.2 + i * .13, .015], [w * (.25 + i % 3 * .06), 1.2 + i * .13, .015]], .004, son, i % 2 ? M.navy : M.bien, 4); };
  /* Quầy pha chế: tủ dưới, mặt đá, máy cà phê, bồn rửa, tủ lạnh */
  DO.quayTra = (D, r, w = 3) => {
    D.hop(0, .08, 0, w, .78, .6, son, M.nem, { r: .004 }).hop(0, 0, -.03, w - .02, .08, .5, son, M.navy, { r: 0, tho: 1 }).hop(0, .86, .01, w + .04, .035, .66, bong, '#f4f6f8', { r: .006, luoi: .12 }); for (let i = 1; i < 5; i++) D.hop(-w / 2 + i * w / 5, .1, .302, .004, .74, .002, son, M.navy, { r: 0, tho: 1 });
    D.vao(-w * .3, -.05, 0, () => { D.hop(0, .895, 0, .36, .36, .38, kim, '#c5c8cb', { r: .02 }).hop(0, .92, .14, .3, .03, .16, bong, '#22252a', { r: .006 }).hop(0, 1.12, .17, .32, .1, .06, bong, '#1b1d20', { r: .01 }).hop(0, 1.255, -.02, .24, .13, .22, bong, '#3a2a1f', { r: .02 }); });
    for (let i = 0; i < 6; i++) D.vao(-w * .1 + i % 3 * .1, -.12 + (i / 3 | 0) * .1, i, () => { const p = D.p.length; DO.coc(D, i % 2 ? M.navy : '#f8fafc'); for (let q = p + 1; q < D.p.length; q += 3) D.p[q] += .895; }); D.hop(w * .25, .885, .02, .46, .012, .36, kim, '#9aa0a5', { r: .004 }).hop(w * .25, .897, .02, .4, .001, .3, kim, '#4b5056', { r: 0, tho: 1 }); D.ong([[w * .25, .89, -.2], [w * .25, 1.16, -.2], [w * .25, 1.2, -.14], [w * .25, 1.15, -.04]], .012, kim, '#d0d3d6', 8); D.chan(0, 0, w, .66);
  };
  DO.tuLanh = D => { D.hop(0, .02, 0, .72, 1.85, .68, kim, '#e6eaee', { r: .015, luoi: .2 }).hop(0, 1.17, .342, .715, .008, .004, son, '#4a4e52', { r: 0, tho: 1 }); for (const y of [.75, 1.25]) D.ong([[-.29, y, .37], [-.29, y + .36, .37]], .011, kim, '#e2e4e6', 7); D.chan(0, 0, .72, .7); };
  DO.denTha = (D, y = 2.05, m = '#f2f4f6') => { D.ong([[0, 2.75, 0], [0, y + .2, 0]], .004, son, '#1a1c1f', 4); D.xoay(0, 0, [[.03, y + .2], [.09, y + .16], [.19, y + .02], [.195, y]], 22, kim, m).xoay(0, 0, [[.188, y + .004], [0, y + .03]], 20, den, '#ffe7bd'); };
  DO.khung = (D, k, w = .78, h = 1.02, y = 1.05) => { D.hop(0, y, 0, w, h, .028, go, '#f4f5f6', { r: .004 }); const x = w / 2 - .03; D.mat([[-x, y + h - .03, .0145], [x, y + h - .03, .0145], [x, y + .03, .0145], [-x, y + .03, .0145]], [0, 0, 1], tranh, '#ffffff', 1, 1, { uv: [k, 0, k + 1, 1] }); };
})();
