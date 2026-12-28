'use strict';
/* Màn Văn phòng, bối cảnh Tháp kính mặt phố: năm tầng kính trong, sảnh cao, mái đón, vỉa hè cây xanh, phố ban ngày. */
(() => {
  const VP = window.VP, CL = VP.CL, DO = VP.DO, DONG = '#b98d4b', KHUNG = '#33475c', R = 18.7;
  VP.toa_thap = () => ({
    ten: 'Tháp kính mặt phố', tang: [{ y: .15, h: 4.5, tran: 4.1 }, { y: 4.65, h: 3.5, tran: 3.1 }, { y: 8.15, h: 3.5, tran: 3.1 }, { y: 11.65, h: 3.5, tran: 3.1 }, { y: 15.15, h: 3.5, tran: 3.1 }],
    phong: { le: [0, 0, 0], tra: [6.4, -4.4, 0], sale: [0, 0, 1], it: [11.15, -2.2, 1], vh: [0, 0, 2], hop1: [9.3, -2.2, 2, 1], mkt: [0, -2.2, 3], media: [7, -2.2, 3], gd: [0, -2.2, 4], hop2: [6.15, -2.2, 4] },
    thang: { x: 17.45, z: -3.6 }, hanhTruoc: -1.1, hanhSau: -11.3, khung: [0, R, 0, 20.6, -12.4, 0], nhin: [-.6, R + .6, .4, 20.4, -4, .5], nhan: { le: 2.4 }, goc: [.1, -.3], gocHep: [.12, -.16], gan: { x: 5.5, y: 6.2, z: -2, d: 19, nga: .2, xoay: -.42 },
    tam: [9, 6, 0], tamR: 40, xa: 27, sang: .1, den: .25,
    nang: { huong: [-.62, .78, .74], mau: [2.15, 1.98, 1.72] }, troi: { dinh: [.10, .29, .66], chan: [.46, .66, .88], suong: [.98, 1, 1.02], dat: [.34, .35, .35], may: [1.15, .85, 3.1, 7.7] },
    bien: () => VP.bienTen(VP.tenCty().toUpperCase(), '700 $px "Be Vietnam Pro",system-ui,sans-serif'), dung,
  });
  function dung(T, bc) {
    const r = VP.rd(11), trong = (y, x, z, g, f) => T.trong(235, () => T.dat(x, y, z, g, f)), C = bc.tang;
    /* ---- Tầng ---- */
    C.forEach((t, i) => {
      if (i) T.san(0, R, -12.4, .35, t.y, { vien: '#f1efea' }); else T.san(-.3, R + .3, -12.4, .3, t.y, { mau: '#ded8cc', tran: 0, day: .15 });
      T.tuongSau(0, 16.1, [-12.3, -12.3, -12.3, -9.25, -9.25][i], t.y, t.h - .3, { mau: i ? '#eceae4' : '#e6ddcd', khung: '#d9d4c8', troi: '#a9c4d8' });
      T.vach(0, 0, 16.1, .16, t.y, t.h - .3, { buoc: i ? 2.3 : 4, mau: KHUNG, r: .05 }); T.vach(1, -12.3, .16, 0, t.y, t.h - .3, { buoc: 2.4, mau: KHUNG, r: .05, bo1: 1 }); T.vach(1, -12.3, .16, R, t.y, t.h - .3, { buoc: 2.4, mau: KHUNG, r: .05, bo1: 1 });
      if (i) T.hop(R / 2, t.y - .1, .42, R + .2, .07, .06, CL.kim, DONG, { r: .01 });
    });
    for (const x of [.02, 16.2, R - .02]) T.hop(x, .15, .2, .2, 18.6, .3, CL.son, '#eeece6', { r: .02 });
    T.tuong(1, -12.3, -9.2, 16.15, C[0].y, 18.4, '#e4e1da'); T.tuongSau(16.2, R, -12.3, C[0].y, 18.4, { kin: 1, mau: '#d9d6cf' });
    /* Vách giữa các phòng còn thiếu ở mặt bằng gốc */
    T.tuong(1, -9.2, -2.2, 16.15, C[1].y, 3.2); T.tuong(1, -9.2, -2.2, 14.06, C[3].y, 3.2); T.tuong(1, -9.2, -2.2, 13.2, C[4].y, 3.2); T.tuong(1, -9.2, -2.2, 15.75, C[2].y, 3.2); T.tuong(0, 9.3, 15.7, -8.35, C[2].y, 3.2, '#e9e4da');
    /* ---- Sảnh ---- */
    T.tuong(1, -12.3, -3.2, 12.2, C[0].y, 4.2, '#8a6a4a', { cl: CL.go, den: 190 }); for (let i = 0; i < 9; i++) T.trong(230, () => T.hop(12.3, C[0].y, -11.8 + i, .06, 4.2, .1, CL.kim, DONG, { r: 0, tho: 1 }));
    trong(C[0].y, 14.2, -3.2, 0, () => { DO.tham(T, 3, 2.6, '#c9b999', 1); T.vao(0, -1.2, 0, () => DO.sofa(T, 2.1)); T.vao(0, .3, 0, () => DO.banTra(T, .5)); }); trong(C[0].y, 13, -1, 0, () => DO.cay(T, r, 0, 2.1)); trong(C[0].y, 15.4, -1, 0, () => DO.cay(T, r, 1, 1.9));
    trong(C[0].y, 14.2, -7, 0, () => { for (let i = 0; i < 3; i++) T.vao(-1.2 + i * 1.2, -2, 0, () => DO.khung(T, 11 + i % 3, .9, 1.3, 1.1)); });
    for (const [x, z, n] of [[14.2, -3, 7], [6, -1.6, 9]]) for (let i = 0; i < n; i++) { const a = i / n * 6.28, k = .55 + i % 2 * .25, h = 3.05 + (i * 7 % n) * .1; T.trong(255, () => T.ong([[x + Math.cos(a) * k, 4.3, z + Math.sin(a) * k], [x + Math.cos(a) * k, h + .2, z + Math.sin(a) * k]], .006, CL.kim, DONG, 4).xoay(x + Math.cos(a) * k, z + Math.sin(a) * k, [[0, h - .1], [.09, h - .02], [.1, h + .08], [.04, h + .18], [0, h + .2]], 12, CL.den, '#ffe0a6')); }
    /* Góc nghỉ cuối tầng */
    trong(C[3].y, 15.1, -4.5, -Math.PI / 2, () => DO.sofa(T, 1.9)); trong(C[3].y, 15, -2.6, 0, () => DO.cay(T, r, 1, 1.7)); trong(C[4].y, 14.7, -5.2, 0, () => { T.vao(0, -1.2, 0, () => DO.sofa(T, 1.9)); DO.banTra(T); }); trong(C[4].y, 15.5, -2.4, 0, () => DO.cay(T, r, 0, 1.8));
    [[1, 10.6], [2, .7], [2, 15.6], [3, .6], [3, 13.6], [4, .6], [4, 12.6]].forEach(([t, x], i) => trong(C[t].y, x, -.75, 0, () => DO.cay(T, r, i % 2, 1.3 + i % 3 * .15)));
    T.thang(bc, { cao: 18.6, mau: DONG, rong: 1.02, y0: .15 });
    /* ---- Mái, vườn trên mái, tên công ty ---- */
    T.san(-.25, R + .25, -12.6, .5, 18.65, { ngoai: 1, day: .4, cl: CL.via, mau: '#cfcac0', vien: '#f4f2ec' }); T.lanCan(0, -.1, R + .1, .35, 18.65, DONG); T.lanCan(1, -12.4, .35, -.1, 18.65, DONG); T.lanCan(1, -12.4, .35, R + .1, 18.65, DONG);
    for (const x of [2, 16.7]) T.bon(x, 18.65, -.45, 3, .7, r, { cao: .5, h: .4, day: 7 }); for (const x of [1.4, 17.2]) T.cayPho(x, -4.4, 3.1, 1.25, r, { y: 18.65, n: 90 }); T.hop(9.3, 18.65, -7, 12, 2.1, 5, CL.son, '#33475c', { r: .03 }).hop(9.3, 20.75, -7, 12.6, .18, 5.8, CL.kim, '#e9ecee', { r: .03 });
    for (const y of [18.95, 19.95]) T.hop(9.3, y, -.32, 10.6, .05, .05, CL.kim, '#6d7c8b', { r: 0, tho: 1 }); for (const x of [4.2, 7.6, 11, 14.4]) T.hop(x, 18.65, -.36, .06, 1.35, .06, CL.kim, '#6d7c8b', { r: 0, tho: 1 }); T.bien(9.3, 18.85, -.26, 1.35, '#c99d3e', 8);
    /* ---- Mái đón ---- */
    T.hop(6, 3.95, 1.4, 5.4, .16, 2.4, CL.son, '#f3f1eb', { r: .04 }).hop(6, 3.93, 2.62, 5.44, .22, .07, CL.kim, DONG, { r: .02 }); T.mat([[3.4, 3.94, .3], [8.6, 3.94, .3], [8.6, 3.94, 2.5], [3.4, 3.94, 2.5]], [0, -1, 0], CL.tran, '#f4efe6'); for (const x of [3.6, 8.4]) T.tru(x, .15, 2.4, .07, 3.8, CL.kim, DONG, 16); T.hop(6, .15, 1.8, 2.2, .015, 3.2, CL.tham, '#8d2f33', { r: 0, tho: 1 }); for (const x of [2.7, 9.3]) T.bon(x, .15, 1.3, .7, .7, r, { h: .65, cao: 1, day: 14, mau: '#3c4650', cl: CL.son });
    pho(T, r, bc);
  }
  /* ---------- Phố ---------- */
  function pho(T, r, bc) {
    T.dat_(-46, 66, -14, 6.4, .12, CL.via, '#d6d1c6'); T.hop(10, 0, 6.5, 112, .15, .22, CL.da, '#c4c0b7', { r: 0, tho: 1 }); T.dat_(-46, 66, 6.6, 15.6, .02, CL.duong, '#6b7076'); T.hop(10, 0, 15.7, 112, .15, .22, CL.da, '#c4c0b7', { r: 0, tho: 1 }); T.dat_(-46, 66, 15.8, 24, .12, CL.via, '#d6d1c6', 2); T.mat([[-260, -.02, -300], [280, -.02, -300], [280, -.02, 60], [-260, -.02, 60]], [0, 1, 0], CL.via, '#c9ccc9', 24, 16);
    for (let x = -44; x < 64; x += 4.5) T.hop(x, .02, 11.1, 2.2, .006, .13, CL.son, '#e9e9e4', { r: 0, tho: 1 }); for (const z of [6.95, 15.25]) T.hop(10, .02, z, 112, .006, .1, CL.son, '#dcdcd6', { r: 0, tho: 1 }); for (let i = 0; i < 9; i++) T.hop(21.6, .021, 7.3 + i, 3, .006, .5, CL.son, '#eeeeea', { r: 0, tho: 1 });
    for (const x of [-29, -21, -13, -5.4, 24.5, 32, 40, 48]) { T.cayPho(x, 4.6, 6.2 + r() * 1.2, 2 + r() * .4, r, { n: 190 }); T.hop(x, .12, 4.6, 1.5, .04, 1.5, CL.co, '#6f9a56', { r: 0, tho: 1 }); } for (const x of [12.8, 16.6]) T.bon(x, .12, 3.4, 2.8, .9, r, { cao: .55 }); for (const x of [-9, 11, 28, 44, -25]) T.denDuong(x, 5.7);
    T.cayPho(-2.9, 1.2, 5, 1.6, r, { n: 150 }); T.cayPho(21.3, 1, 5.2, 1.6, r, { n: 150 });
    /* Nhà hai bên và phía xa */
    const M = ['#cdd5dc', '#dcd7cc', '#bcc9d4', '#e3e0d9', '#c6cfd3', '#d8cfc0']; T.nha(-24, -20, 26, 12, 6.6, M[1]).nha(44, -20, 28, 12, 6.2, M[3]); for (const x of [-34, -27, -19, -11, -5, 24, 30, 37, 46, 54]) T.cayPho(x, -9 - r() * 3, 5 + r() * 2, 2.1, r, { n: 80 }); for (let i = 0; i < 34; i++) { const x = -150 + i * 9.4 + r() * 5, z = -52 - r() * 60; T.nha(x, z, 10 + r() * 9, 9 + r() * 8, 9 + r() ** 2 * 30, M[r() * 6 | 0]); }
    /* Xe: chạy đều hai chiều; một xe đỗ đón khách */
    const chay = (v, z, h, le) => t => [0, 1].map(i => { const L = 120, s = ((t * v + le + i * 61) % L + L) % L; return [h > 0 ? -50 + s : 70 - s, .02, z, h > 0 ? Math.PI / 2 : -Math.PI / 2]; });
    T.dong(chay(6.2, 13.2, 1, 10), () => T.xe('#27425f'), [1, 2.4]); T.dong(chay(5.4, 9, -1, 34), () => T.xe('#e9ebec'), [1, 2.4]); T.dong(chay(6.8, 13.2, 1, 40), () => T.xe('#8e2f35'), [1, 2.4]); T.dong(() => [[5.4, .02, 7.95, Math.PI / 2]], () => T.xe('#1a2027', { dai: 1.08 }), [1, 2.6]);
  }
})();
