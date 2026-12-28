'use strict';
/* Màn Văn phòng, bối cảnh Khu làm việc ven hồ: ba tầng trắng trải dài, mái mỏng vươn xa có pin mặt trời, nan gỗ, sàn gỗ ra mặt hồ, trưa nắng trong. */
(() => {
  const VP = window.VP, CL = VP.CL, DO = VP.DO, GO = '#b98a5c', TRANG = '#f6f7f5', KHUNG = '#8b979f', R = 33, LA = ['#6fa552', '#8bbd62', '#5a9048'];
  VP.toa_ho = () => ({
    ten: 'Khu làm việc ven hồ', tang: [{ y: .4, h: 4.1, tran: 3.7 }, { y: 4.5, h: 3.6, tran: 3.2 }, { y: 8.1, h: 3.6, tran: 3.2 }],
    phong: { sale: [.1, 0, 0], le: [11.4, 0, 0], tra: [17.8, -4.4, 0], hop1: [26.3, -2.2, 0, 1], vh: [.1, 0, 1], mkt: [9.4, -2.2, 1], media: [16.4, -2.2, 1], hop2: [25.9, -2.2, 1], gd: [12.2, -2.2, 2], it: [18.5, -2.2, 2] },
    thang: { x: 24.7, z: -3.6 }, hanhTruoc: -1.1, hanhSau: -11.3, khung: [0, R, 0, 12, -12.4, 0], nhin: [-1.4, R + 1.4, -1.6, 13.4, -4, 1], nhan: { le: 13.6 }, goc: [.13, -.24], gocHep: [.12, -.12], gan: { x: 13, y: 4.6, z: -1, d: 20, nga: .12, xoay: -.4 },
    tam: [16.5, 4, 1], tamR: 42, xa: 62, sang: .02, den: 0, matNuoc: -900 /* giữa trưa, mặt hồ chỉ soi trời */,
    nang: { huong: [.46, .95, .62], mau: [2.3, 2.2, 2.02] }, troi: { dinh: [.07, .27, .70], chan: [.52, .74, .92], suong: [1.05, 1.06, 1.08], dat: [.36, .38, .32], may: [.8, .95, 6.4, 1.2] },
    bien: () => VP.bienTen(VP.tenCty().toUpperCase(), '700 $px "Be Vietnam Pro",system-ui,sans-serif'), dung,
  });
  function dung(T, bc) {
    const r = VP.rd(61), C = bc.tang, trong = (y, x, z, g, f) => T.trong(235, () => T.dat(x, y, z, g, f)), X0 = [0, 0, 11.6], H = C[2].y + C[2].h;
    C.forEach((t, i) => {
      const a = X0[i], h = t.h - .3; if (i) T.san(X0[i - 1] - .9, R + .9, -12.6, 1.5, t.y, { vien: TRANG, cl: i === 2 ? CL.via : CL.san, mau: '#e3ded4' }); else T.san(-.5, R + .5, -12.6, .6, t.y, { tran: 0, day: .35, mau: '#e0dbd0', vien: '#d8d4ca' });
      T.tuongSau(a, 23.6, i < 1 ? -12.3 : i < 2 ? -12.3 : -9.25, t.y, h, { mau: '#f1eee7', troi: '#a5cbe0', khung: TRANG }); T.vach(0, a, i < 2 ? R : 26, .06, t.y, h, { buoc: 2.75, mau: KHUNG, r: .045, sau: .08 }); T.vach(1, -12.3, .06, a, t.y, h, { buoc: 3.1, mau: KHUNG, r: .045, sau: .08, bo1: 1 }); T.vach(1, -12.3, .06, i < 2 ? R : 26, t.y, h, { buoc: 3.1, mau: KHUNG, r: .045, sau: .08, bo1: 1 });
      if (i < 2) T.tuongSau(25.8, R, -9.25, t.y, h, { mau: '#f1eee7', troi: '#a5cbe0', khung: TRANG }); if (i) T.lanCan(0, X0[i - 1] - .8, R + .8, 1.4, t.y, '#dfe5e8', .95);
    });
    T.tuongSau(23.6, 25.8, -12.3, C[0].y, H - .7, { kin: 1, mau: '#e6e1d7' }); for (const [x, t] of [[11.25, 0], [23.5, 0], [26.1, 0], [32.85, 0], [9.25, 1], [23.5, 1], [25.8, 1], [12.05, 2], [18.35, 2], [23.65, 2]]) T.tuong(1, t || x > 24 ? -9.2 : -12.3, t === 0 && x < 24 ? -.2 : -2.2, x, C[t].y, C[t].h - .3, '#f1eee7'); T.tuong(0, 26.2, 32.8, -8.35, C[0].y, 3.8, '#f1eee7');
    /* Cột mảnh chữ V đỡ hiên; nan gỗ che nắng ở hai đầu nhà */
    for (let k = 0; k < 6; k++) { const x = 2.4 + k * 5.7; for (const s of [-1, 1]) T.ong([[x, .3, 1.35], [x + s * 1.1, C[1].y - .3, 1.35]], .075, CL.son, TRANG, 8); } for (let k = 0; k < 13; k++) for (const [x, i] of [[-.6 + k * .17, 1], [R + .6 - k * .17, 1], [R + .6 - k * .17, 0]]) T.hop(x, C[i].y, 1.12, .06, C[i].h - .3, .16, CL.go, GO, { r: 0, tho: 1 });
    /* Mái mỏng vươn xa, pin mặt trời */
    T.hop(18.9, H, -5.4, 17.6, .16, 15.6, CL.son, TRANG, { r: .05 }); T.trong(120, () => T.mat([[10.2, H - .01, -12.9], [27.6, H - .01, -12.9], [27.6, H - .01, 2.2], [10.2, H - .01, 2.2]], [0, -1, 0], CL.go, '#c49a6c')); for (let k = 0; k < 3; k++) { const x = 11.8 + k * 2.95; T.mat([[x - 1.4, H + .75, -11.4], [x + 1.4, H + .75, -11.4], [x + 1.4, H + .3, -8.6], [x - 1.4, H + .3, -8.6]], [0, 1, .16], CL.guong, '#16305a').hop(x, H + .1, -11.3, 2.6, .6, .06, CL.kim, '#aab4bb', { r: 0, tho: 1 }); }
    for (const x of [10.6, 27.2]) T.tru(x, C[2].y, 1.1, .09, C[2].h, CL.son, TRANG, 12); T.bien(22.8, H + .16, 2.3, 1.05, '#1d4468', 8);
    /* Vườn trên mái tầng hai */
    const y = C[2].y; T.hop(4.6, y, -5.6, 8.6, .16, 8.6, CL.co, '#7fae5c', { r: .02, luoi: 1 }); for (const [x, z, h] of [[2, -7.6, 3], [6.6, -8.4, 3.4], [3.2, -3, 2.6]]) T.cayPho(x, z, h, 1.25, r, { y, n: 80, la: LA }); T.bon(4.4, y, .7, 8.4, .5, r, { h: .3, cao: .45, day: 7, cl: CL.son, mau: TRANG, la: LA }); T.dat(8.2, y + .02, -2, .4, () => DO.banTra(T, .5)); T.bon(30, y, -3.6, 4.4, 5, r, { h: .35, cao: .6, day: 2.4, cl: CL.son, mau: TRANG, la: LA });
    trong(C[1].y, 20.2, -10.6, 0, () => DO.sofa(T, 2)); [[0, 11], [0, 23.9], [0, 25.9], [1, 9.1], [1, 23.8], [1, 25.6], [2, 12], [2, 18.2], [2, 23.4]].forEach(([t, x], i) => trong(C[t].y, x, -.85, 0, () => DO.cay(T, r, i % 2, 1.35 + i % 3 * .15))); T.thang(bc, { cao: H - .1, mau: '#aeb9bf', rong: 1, y0: .4 });
    ho(T, r);
  }
  const thuyen = T => T.luoiMat([[-2.2, .08], [-1.6, .5], [0, .66], [1.5, .5], [2.2, .06]].map(([z, w]) => [[-w, .5, z], [-w * .7, .05, z], [0, -.1, z], [w * .7, .05, z], [w, .5, z], [0, .3, z]]), CL.go, '#c98a4e').hop(0, .36, -.4, 1.1, .06, .3, CL.go, '#8c6240', { r: 0, tho: 1 }).hop(0, .36, .7, .9, .06, .3, CL.go, '#8c6240', { r: 0, tho: 1 });
  function ho(T, r) {
    T.mat([[-360, -.55, 8.4], [400, -.55, 8.4], [400, -.55, 120], [-360, -.55, 120]], [0, 1, 0], CL.nuoc, '#2f7f96', 4, 3); T.mat([[-360, -.5, -170], [-36, -.5, -170], [-36, -.5, -60], [-360, -.5, -60]], [0, 1, 0], CL.nuoc, '#2f7f96', 3, 2);
    T.dat_(-46, 80, -15, 6.4, .02, CL.co, '#7fae5c', 1.5); T.mat([[-360, -.02, -340], [400, -.02, -340], [400, -.02, -15], [-360, -.02, -15]], [0, 1, 0], CL.co, '#83ab63', 16, 12); T.mat([[-46, .02, 6.4], [80, .02, 6.4], [80, -.8, 8.8], [-46, -.8, 8.8]], [0, 1, .35], CL.co, '#8d9a68', 40, 2); for (const s of [-1, 1]) T.mat([[s < 0 ? -360 : 80, .0, -15], [s < 0 ? -46 : 400, .0, -15], [s < 0 ? -46 : 400, -.7, 8.8], [s < 0 ? -360 : 80, -.7, 8.8]], [0, 1, .03], CL.co, '#86ad62', 8, 4);
    /* Sàn gỗ trước nhà vươn ra hồ, cầu nhỏ */
    T.hop(16.5, .02, 3.6, 34, .3, 5, CL.go, '#c29a6e', { r: .02, luoi: 1.4 }).hop(17.5, -.3, 9.4, 9, .34, 7, CL.go, '#c29a6e', { r: .02, luoi: 1.4 }); for (const x of [13.4, 17.5, 21.6]) for (const z of [8.6, 12.4]) T.tru(x, -1.4, z, .1, 1.2, CL.go, '#7d5f42', 8); T.lanCan(1, 6.2, 12.7, 13.1, .04, '#dfe5e8', .9); T.lanCan(1, 6.2, 12.7, 21.9, .04, '#dfe5e8', .9);
    for (const x of [15.4, 19.6]) T.dat(x, .04, 10.4, x, () => DO.banTra(T, .5)); for (const [x, z] of [[4, 4.4], [9.4, 4.8], [25.4, 4.8], [30.4, 4.3]]) T.bon(x, .32, z, 2.4, .8, r, { h: .35, cao: .5, day: 8, cl: CL.son, mau: TRANG, la: LA });
    for (const x of [-26, -18.5, -11, -5, 38, 45, 53, 61]) T.cayPho(x, 1 + r() * 3.6, 6 + r() * 1.8, 2.2 + r() * .4, r, { n: 130, la: LA }); for (const x of [-34, -24, -13, 40, 50, 64]) T.cayPho(x, -9 - r() * 4, 7 + r() * 2, 2.6, r, { n: 80, la: LA });
    /* Lau sậy mép nước */
    for (let i = 0; i < 46; i++) { const x = r() < .5 ? -30 + r() * 40 : 24 + r() * 40, z = 8 + r() * 1.2; for (let k = 0; k < 4; k++) T.ong([[x + r() * .8, -.7, z + r() * .5], [x + r() * .9, .5 + r() * .9, z + r() * .6]], .022, CL.la, '#8fa35a', 3); }
    /* Rặng cây, đồi xa, cột gió */
    for (let i = 0; i < 24; i++) T.cayPho(-92 + i * 9 + r() * 5, -32 - r() * 26, 8 + r() * 4, 3.4 + r(), r, { n: 34, la: LA }); for (let i = 0; i < 16; i++) { const h = 14 + r() * 20, w = 34 + r() * 26; T.xoay(-240 + i * 34 + r() * 10, -190 - r() * 50, [[w, -1], [w * .82, h * .4], [w * .45, h * .85], [0, h]], 11, CL.co, '#7ba06a'); }
    for (const [x, z, g] of [[-74, -120, .3], [-48, -140, 1.2], [84, -130, .7], [112, -118, 1.7]]) { T.tru(x, 0, z, .8, 34, CL.son, '#f4f6f7', 8, .4); for (let k = 0; k < 3; k++) { const a = g + k * 2.0944; T.ong([[x, 34, z + 1], [x + Math.cos(a) * 15, 34 + Math.sin(a) * 15, z + 1]], .38, CL.son, '#f4f6f7', 4); } }
    T.dong(t => { const s = (t * .7 + 40) % 110; return [[-40 + s, -.5 + Math.sin(t * .9) * .04, 17, Math.PI / 2]]; }, () => thuyen(T)); T.dong(t => [[24.6, -.5 + Math.sin(t * .7) * .04, 11.4, .15]], () => thuyen(T));
  }
})();
