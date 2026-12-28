'use strict';
/* Màn Văn phòng, bối cảnh Nhà gỗ đồi thông: ba tầng gỗ trên chân đá, hai mái dốc quay ra trước, rừng thông và đồi chìm trong sương buổi sớm. */
(() => {
  const VP = window.VP, CL = VP.CL, DO = VP.DO, GO = '#a06c40', GO2 = '#7b5233', DA = '#a39c90', MAI = '#454b52', R = 31.2, LA = ['#3f6345', '#4d7450', '#35563f'];
  VP.toa_doi = () => ({
    ten: 'Nhà gỗ đồi thông', tang: [{ y: .5, h: 4, tran: 3.6 }, { y: 4.5, h: 3.5, tran: 3.1 }, { y: 8, h: 3.5, tran: 3.1 }],
    phong: { le: [.1, 0, 0], tra: [6.5, -4.4, 0], vh: [12.4, 0, 0], hop1: [24.4, -2.2, 0, 1], sale: [.1, 0, 1], mkt: [11.5, -2.2, 1], media: [23.9, -2.2, 1], it: [6, -2.2, 2], gd: [11.4, -2.2, 2], hop2: [23.9, -2.2, 2] },
    thang: { x: 22.6, z: -3.6 }, hanhTruoc: -1.1, hanhSau: -11.3, khung: [0, R, 0, 15, -12.4, 0], nhin: [-1, R + 1, -.8, 16.4, -4, 1], nhan: { le: 2.6 }, goc: [.12, .23], gocHep: [.12, .12], gan: { x: 14, y: 5, z: -1, d: 20, nga: .1, xoay: .4 },
    tam: [15.5, 5, 1], tamR: 42, xa: 25, sang: .1, den: .6,
    nang: { huong: [.8, .52, .5], mau: [2.35, 1.84, 1.3] }, troi: { dinh: [.27, .42, .60], chan: [.80, .82, .80], suong: [1, .95, .9], dat: [.27, .29, .24], may: [.7, .5, 3.3, 8.2] },
    bien: () => VP.bienTen(VP.tenCty().toUpperCase(), '700 $px "Be Vietnam Pro",system-ui,sans-serif'), dung,
  });
  /* Cây thông gần: các tầng cành xòe, nhỏ dần lên ngọn. Cây xa chỉ là ba nón chồng nhau */
  const thong = (T, x, z, h, r, y = 0, n = 84) => { T.ong([[x, y, z], [x, y + h * .9, z]], .07 + h * .012, CL.go, '#6b4d38', 6); for (let i = 0; i < n; i++) { const t = i / n, g = i * 2.4 + r() * .5, k = (1 - t) * h * .24 + .12, c = Math.cos(g), s = Math.sin(g), e = k * .62; T.tam2([x + c * k * .55, y + h * (.2 + t * .78) - k * .12, z + s * k * .55], [c * e, -e * .42, s * e], [-s * e * .72, e * .16, c * e * .72], [c * .7, .8, s * .7], CL.tan, [1, 3, 5].map(j => parseInt(LA[i % 3].slice(j, j + 2), 16))); } };
  const thongXa = (T, x, z, h, m) => { for (const [a, b, k] of [[.12, .5, .2], [.34, .76, .15], [.58, 1, .1]]) T.xoay(x, z, [[h * k, h * a], [0, h * b]], 6, CL.co, m); };
  /* Mái hồi quay ra trước: hai mặt dốc, mặt hồi lắp kính có khung gỗ */
  const maiHoi = (T, a, b, y, cao, z0, z1) => {
    const m = (a + b) / 2, e = .9, k = cao / ((b - a) / 2), q = y - e * k; for (const [s, x] of [[-1, a - e], [1, b + e]]) { const g = (d, c) => { const v = [[m, y + cao + d, z0], [m, y + cao + d, z1], [x, q + d, z1], [x, q + d, z0]]; return s * c > 0 ? v : [v[1], v[0], v[3], v[2]]; }; T.mat(g(.24, 1), [s * k, 1, 0], CL.mai, MAI, 14, 8).mat(g(0, -1), [-s * k, -1, 0], CL.go, '#b98a5c', 6, 4); T.ong([[m, y + cao + .1, z1], [x, q + .1, z1]], .16, CL.go, GO2, 6); }
    const n = Math.round((b - a) / 1.9); for (let i = 1; i < n; i++) { const x = a + (b - a) * i / n; T.hop(x, y, .1, .09, cao - Math.abs(x - m) * k, .12, CL.go, GO2, { r: 0, tho: 1 }); } T.mat([[m, y + cao, .1], [m, y + cao, .1], [b, y, .1], [a, y, .1]], [0, 0, 1], CL.bong, '#dfeef2', 1, 1, { kinh: 1 }); T.hop(m, y - .2, .15, b - a + .3, .3, .3, CL.go, GO2, { r: .02 }); T.trong(210, () => T.mat([[m, y + cao, -5], [m, y + cao, -5], [b, y, -5], [a, y, -5]], [0, 0, 1], CL.go, '#c79a6b'));
  };
  function dung(T, bc) {
    const r = VP.rd(83), C = bc.tang, H = C[2].y + C[2].h, trong = (y, x, z, g, f) => T.trong(238, () => T.dat(x, y, z, g, f)), X0 = [0, 0, 5.6];
    C.forEach((t, i) => {
      const a = X0[i], h = t.h - .3; if (i) T.san(X0[i - 1] - .3, R + .3, -12.6, 1.5, t.y, { vien: GO, cl: CL.go, mau: '#b98f66' }); else T.san(-.4, R + .4, -12.6, .8, t.y, { tran: 0, day: .5, mau: '#cfc6b8', vien: DA });
      T.tuongSau(a, 21.5, i < 2 ? -12.3 : -9.25, t.y, h, { cl: CL.go, mau: '#d3ab7d', khung: GO2, troi: '#c3cfca' }); T.tuongSau(23.7, R, i ? -9.25 : -8.35, t.y, h, { cl: CL.go, mau: '#d3ab7d', khung: GO2, troi: '#c3cfca' });
      T.vach(0, a, R, .06, t.y, h, { buoc: 2.6, mau: GO2, cl: CL.go, r: .09, sau: .12 }); for (const x of [a, R]) T.vach(1, -12.3, .06, x, t.y, h, { buoc: 3.1, mau: GO2, cl: CL.go, r: .09, sau: .12, bo1: 1 });
      if (i) { const x0 = X0[i - 1], n = Math.round((R - x0) / 1.95); T.hop((x0 + R) / 2, t.y + .95, 1.35, R - x0 + .5, .08, .1, CL.go, GO, { r: .01 }).hop((x0 + R) / 2, t.y + .5, 1.35, R - x0 + .5, .04, .05, CL.go, GO, { r: 0, tho: 1 }); for (let k = 0; k <= n; k++) T.hop(x0 + (R - x0) * k / n, t.y, 1.35, .08, .95, .08, CL.go, GO, { r: 0, tho: 1 }); }
    });
    T.tuongSau(21.5, 23.7, -12.3, C[0].y, H - .8, { kin: 1, cl: CL.go, mau: '#b98a5c' }); for (const [x, t] of [[12.2, 0], [21.45, 0], [11.3, 1], [18.6, 1], [23.75, 1], [11.2, 2], [17.5, 2], [23.75, 2], [5.85, 2]]) T.tuong(1, t ? -9.2 : -12.3, t ? -2.2 : -.2, x, C[t].y, C[t].h - .3, '#d9b78e', { cl: CL.go });
    /* Cột đá chân nhà, cột gỗ đỡ hiên */
    for (const x of [-.1, 5.6, 11.8, 17.6, 23.7, R + .1]) { T.hop(x, 0, 1.3, .8, 1.5, .8, CL.da, DA, { r: .05 }).hop(x, 1.5, 1.3, .3, (x < 5 ? C[2].y : H) - 1.8, .3, CL.go, GO, { r: .02 }); }
    /* Ống khói đá, hai mái hồi, hiên bên trái */
    T.hop(R + .9, 0, -6, 1.5, 17, 2.2, CL.da, DA, { r: .04 }).hop(R + .9, 17, -6, 1.8, .25, 2.5, CL.da, '#c2bbae', { r: .03 }); maiHoi(T, 5.4, 21.2, H, 3.9, -12.9, 1.9); maiHoi(T, 21.2, R + .1, H - .02, 2.9, -12.6, 1.7);
    for (const x of [.6, 4.4]) T.bon(x, C[2].y, .6, 1.8, .6, r, { h: .4, cao: .5, day: 8, cl: CL.go, mau: GO }); T.dat(2.6, C[2].y, -4.6, .3, () => { T.vao(0, -1.2, 0, () => DO.sofa(T, 2)); DO.banTra(T, .5); }); T.hop(13.3, H + .5, .24, 8.2, 1, .1, CL.go, '#5d3d26', { r: .02 }); T.trong(150, () => T.bien(13.3, H + .5, .31, 1, '#f2d8a4', 8));
    trong(C[1].y, 20, -5, 0, () => { T.vao(0, -.9, 0, () => DO.sofa(T, 1.9)); DO.banTra(T, .45); }); trong(C[2].y, 19.4, -5, 0, () => { T.vao(0, -.9, 0, () => DO.sofa(T, 1.9)); DO.banTra(T, .45); }); [[0, 12.7], [0, 24.1], [0, 30.7], [1, 11.4], [1, 18.9], [1, 30.8], [2, 6.2], [2, 17.7], [2, 23.6]].forEach(([t, x], i) => trong(C[t].y, x, -.85, 0, () => DO.cay(T, r, i % 2, 1.35 + i % 3 * .15))); T.thang(bc, { cao: H - .1, mau: '#8c7355', rong: 1, y0: .5 });
    rung(T, r);
  }
  function rung(T, r) {
    T.dat_(-46, 78, -15, 26, 0, CL.co, '#7d9a5c', 1.7); T.mat([[-320, -.05, -330], [350, -.05, -330], [350, -.05, 70], [-320, -.05, 70]], [0, 1, 0], CL.co, '#829c66', 14, 10);
    /* Lối đá dẫn vào sảnh, bậc thềm */
    for (let i = 0; i < 11; i++) T.hop(5.6 + Math.sin(i * .5) * 1.1, 0, 3 + i * 1.5, 2.6 - i % 3 * .3, .07, 1.2, CL.da, '#b9b2a5', { r: .03 }); for (let i = 0; i < 2; i++) T.hop(5.6, 0, 1.3 + i * .45, 5, .34 - i * .17, .5, CL.da, '#b9b2a5', { r: .02 });
    for (let i = 0; i < 16; i++) { const x = i % 2 ? 9 + r() * 24 : -14 + r() * 14, z = 3.4 + r() * 5, s = .3 + r() * .5; T.mem(x, -.1, z, s * 2, s * 1.2, s * 1.6, CL.da, '#a8a296', .7, { n: 8, k: 5 }); T.la_(x + s, .3, z + .2, .5, .3, 8, r, ['#6f8f4a', '#8aa65a', '#567a42'], .2); }
    for (const [x, z, h] of [[-4.6, 3.4, 9], [-8.4, -1, 12], [-13, 4, 10.5], [-18, -2, 13], [-25, 3, 11.5], [36, 2.4, 10], [40, -3, 13], [45, 4, 11], [51, -1, 12.5], [59, 3, 11]]) thong(T, x, z, h, r); for (const [x, z, h] of [[-6, -12, 14], [36, -13, 15]]) thong(T, x, z, h, r, 0, 70);
    /* Rừng sau nhà rồi các lớp đồi, sương che dần theo khoảng cách */
    for (let i = 0; i < 120; i++) { const z = -20 - r() * 62; thongXa(T, -110 + r() * 250, z, 10 + r() * 9, LA[i % 3]); } for (let i = 0; i < 18; i++) { const l = i % 3, w = 26 + l * 12 + r() * 14, h = 13 + l * 14 + r() * 9; T.xoay(-170 + i * 21 + r() * 12, -88 - l * 34, [[w, -1], [w * .8, h * .42], [w * .42, h * .86], [0, h]], 10, CL.co, ['#5f7f5c', '#64836a', '#6b887a'][l]); }
    for (const x of [-1.6, 12.4]) T.denDuong(x, 7.4, 2.6, '#4a3a2c');
  }
})();
