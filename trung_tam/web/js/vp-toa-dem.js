'use strict';
/* Màn Văn phòng, bối cảnh Trụ sở về đêm: bốn tầng sáng ấm dưới chân tháp cao, dải đèn chạy theo mép nhà, phố đã lên đèn, xe bật pha.
   Vũng sáng dưới đèn đường ghi thẳng vào từng đỉnh mặt đất nên không tốn thêm phép vẽ nào. */
(() => {
  const VP = window.VP, CL = VP.CL, DO = VP.DO, DONG = '#c99d4e', KHUNG = '#1c2836', THAN = '#2b3746', AM = '#c98a3e', R = 24;
  const DEN = [[-27, 5.9], [-15, 5.9], [-4, 5.9], [28, 5.9], [39, 5.9], [51, 5.9]];
  VP.toa_dem = () => ({
    ten: 'Trụ sở về đêm', tang: [{ y: .2, h: 4.4, tran: 4 }, { y: 4.6, h: 3.5, tran: 3.1 }, { y: 8.1, h: 3.5, tran: 3.1 }, { y: 11.6, h: 3.5, tran: 3.1 }],
    phong: { le: [.1, 0, 0], tra: [6.5, -4.4, 0], hop1: [13.2, -2.2, 0, 1], vh: [.1, 0, 1], sale: [9.4, 0, 1], mkt: [.1, -2.2, 2], media: [7.1, -2.2, 2], it: [14.8, -2.2, 2], hop2: [.1, -2.2, 3], gd: [7.4, -2.2, 3] },
    thang: { x: 22.3, z: -3.6 }, hanhTruoc: -1.1, hanhSau: -11.3, khung: [0, R, 0, 15.4, -12.4, 0], nhin: [-1, R + 1, 0, 18, -4, .5], nhan: { le: 2.6 }, goc: [.1, .27], gocHep: [.1, .16], gan: { x: 7, y: 6, z: -2, d: 19, nga: .16, xoay: .4 },
    tam: [11, 6, 0], tamR: 42, xa: 60, sang: .24, den: 5,
    nang: { huong: [.5, .72, .66], mau: [.2, .27, .44] }, troi: { dinh: [.012, .024, .07], chan: [.10, .12, .22], suong: [.13, .15, .26], dat: [.07, .065, .07], may: [.8, .6, 2.3, 5.1] },
    bien: () => VP.bienTen(VP.tenCty().toUpperCase(), '700 $px "Be Vietnam Pro",system-ui,sans-serif'), dung,
  });
  /* Rọi đèn lên các đỉnh vừa dựng từ số thứ tự a: mỗi đèn [x, z], tỏa bán kính r, mạnh nhất k */
  const roi = (T, a, ds, r, k) => { for (let i = a; i < T.nv; i++) { let s = 0; for (const [x, z] of ds) { const d = Math.hypot(T.p[i * 3] - x, T.p[i * 3 + 2] - z) / r; if (d < 1) s += (1 - d * d) ** 2; } T.c[i * 4 + 3] = Math.min(255, T.c[i * 4 + 3] + s * k); } };
  function dung(T, bc) {
    const r = VP.rd(47), C = bc.tang, H = C[3].y + C[3].h, trong = (y, x, z, g, f) => T.trong(235, () => T.dat(x, y, z, g, f)), day = (x, y, z, w, h, d, m = AM) => T.hop(x, y, z, w, h, d, CL.den, m, { r: 0, tho: 1 });
    C.forEach((t, i) => {
      if (i) T.san(-.2, R + .2, -12.4, .4, t.y, { vien: THAN }); else T.san(-.4, R + .4, -12.4, .4, t.y, { mau: '#cfc7ba', tran: 0, day: .2, vien: THAN });
      T.tuongSau(0, 21.1, i < 2 ? -12.3 : -9.25, t.y, t.h - .3, { mau: i ? '#e6e0d5' : '#d9cbb4', khung: '#3a4654', troi: '#22314c' });
      T.vach(0, 0, 21.1, .2, t.y, t.h - .3, { buoc: i ? 2.65 : 4.2, mau: KHUNG, r: .06 }); for (const x of [0, R]) T.vach(1, -12.3, .2, x, t.y, t.h - .3, { buoc: 3.1, mau: KHUNG, r: .06, bo1: 1 });
      if (i) day(R / 2, t.y - .2, .43, R + .3, .05, .03);
    });
    T.san(-.5, R + .5, -12.7, .9, H, { ngoai: 1, day: .45, cl: CL.via, mau: '#4a5563', vien: THAN }); day(R / 2, H - .26, .93, R + .9, .06, .03);
    /* Nan đứng trước mặt kính, chỉ ở ba tầng trên; hai mép nhà có dải đèn */
    for (let k = 0; k <= 16; k++) T.hop(k * 1.32, C[1].y - .1, .72, .05, H - C[1].y, .22, CL.kim, '#5b6675', { r: 0, tho: 1 }); for (const x of [-.32, 21.45, R + .32]) T.hop(x, .2, .5, .34, H - .2, .5, CL.son, THAN, { r: .02 }); for (const x of [-.32, R + .32]) day(x, .3, .77, .07, H - .6, .03, '#e0a452');
    T.tuongSau(21.2, R, -12.3, C[0].y, H - .4, { kin: 1, mau: '#3c4856' });
    /* Vách giữa các phòng, chỗ nghỉ */
    for (const [x, t] of [[13.05, 0], [19.75, 0], [14.3, 2], [19.95, 2], [7.25, 3], [13.5, 3]]) T.tuong(1, -9.2, -2.2, x, C[t].y, C[t].h - .3); T.tuong(0, 13.1, 19.7, -8.35, C[0].y, 4.1, '#7a5a3e', { cl: CL.go, den: 200 }); T.tuong(1, -12.3, -1.2, 20.55, C[1].y, 3.2);
    trong(C[3].y, 17.4, -4.6, 0, () => { DO.tham(T, 3.6, 2.8, '#33496a', 1); T.vao(0, -1.3, 0, () => DO.sofa(T, 2.3)); T.vao(0, .3, 0, () => DO.banTra(T, .5)); }); [[0, 12.7], [0, 20.4], [1, 9.2], [2, 14.4], [2, 20.5], [3, 6.9], [3, 14], [3, 20.6]].forEach(([t, x], i) => trong(C[t].y, x, -.85, 0, () => DO.cay(T, r, i % 2, 1.35 + i % 3 * .15)));
    T.thang(bc, { cao: H - .1, mau: DONG, rong: 1.05, y0: .2 });
    /* Sân mái: bồn cây, tên công ty hắt sáng */
    for (const x of [2.2, 21.8]) T.bon(x, H, -.6, 3, .7, r, { h: .4, cao: .5, day: 7, cl: CL.son, mau: THAN, la: ['#39583c', '#4c6c48', '#2f4c36'] }); T.hop(12, H, -.35, 13, .16, .2, CL.kim, '#5b6675', { r: 0, tho: 1 }); day(12, H + .16, -.33, 12.8, .04, .06, '#e0a452'); T.trong(255, () => T.bien(12, H + .3, -.24, 1.5, '#ffe2ab', 8));
    /* Mái đón */
    T.hop(6.6, 3.75, 1.9, 6.4, .2, 3, CL.son, THAN, { r: .03 }); day(6.6, 3.8, 3.42, 6.4, .08, .03, '#e0a452'); T.trong(140, () => T.mat([[3.5, 3.74, .5], [9.7, 3.74, .5], [9.7, 3.74, 3.3], [3.5, 3.74, 3.3]], [0, -1, 0], CL.tran, '#e9dcc4')); for (const x of [3.8, 9.4]) T.tru(x, .15, 3, .08, 3.6, CL.kim, DONG, 12);
    pho(T, r);
  }
  function pho(T, r) {
    const DAT = [...DEN, [6.6, 2.4], [6.6, 4]], a = T.nv; T.dat_(-46, 70, -14, 7, .15, CL.via, '#8d8f95', 1.25); T.dat_(-46, 70, 7.15, 16, .02, CL.duong, '#4d525a', 1.5); roi(T, a, DAT, 6.2, 150); T.hop(12, 0, 7.05, 116, .17, .2, CL.da, '#8b8c90', { r: 0, tho: 1 }); T.dat_(-46, 70, 16, 26, .12, CL.via, '#7b7e86', 4); T.mat([[-300, -.03, -340], [320, -.03, -340], [320, -.03, 60], [-300, -.03, 60]], [0, 1, 0], CL.duong, '#565b66', 12, 8);
    for (let x = -44; x < 68; x += 4.5) T.hop(x, .02, 11.6, 2.2, .006, .13, CL.son, '#b9bcc2', { r: 0, tho: 1 });
    for (const [x, z] of DEN) T.denDuong(x, z, 5, '#20262e'); const la = ['#38553a', '#486a45', '#2d4a36'], c = T.nv; for (const x of [-21, -9.5, 33.5, 45]) T.cayPho(x, 4.4, 6 + r() * 1.2, 1.9, r, { n: 120, la }); for (const x of [13.5, 18.5]) T.bon(x, .15, 3.2, 3, .9, r, { h: .5, cao: .55, day: 7, cl: CL.son, mau: '#3a4452', la }); roi(T, c, DEN, 7, 46);
    /* Tháp sau lưng và thành phố: các khối trơn, cửa sổ sáng do phần tô vẽ */
    const M = ['#3d4654', '#495260', '#353f50', '#545a6a', '#2f3a4a']; T.nha(8, -30, 18, 15, 60, M[0]); T.nha(-30, -52, 17, 15, 21, M[3]).nha(47, -50, 19, 16, 27, M[2]).nha(-58, -56, 18, 15, 15, M[1]).nha(76, -56, 18, 15, 18, M[4]);
    for (let i = 0; i < 40; i++) T.nha(-190 + i * 10.2 + r() * 5, -86 - r() * 80, 9 + r() * 9, 9 + r() * 7, 13 + r() ** 2 * 50, M[r() * 5 | 0]);
    /* Sao thưa, trăng */
    for (let i = 0; i < 60; i++) { const g = -2.6 + r() * 2.1, y = 34 + r() * 110, k = .16 + r() * .2; T.mat([[Math.cos(g) * 230 - k, y + k, Math.sin(g) * 230], [Math.cos(g) * 230 + k, y + k, Math.sin(g) * 230], [Math.cos(g) * 230 + k, y - k, Math.sin(g) * 230], [Math.cos(g) * 230 - k, y - k, Math.sin(g) * 230]], [0, 0, 1], CL.den, '#8f9bbd'); }
    const chay = (v, z, h, le) => t => { const L = 124, s = ((t * v + le) % L + L) % L; return [[h > 0 ? -50 + s : 74 - s, .02, z, h > 0 ? Math.PI / 2 : -Math.PI / 2]]; }; T.dong(chay(6, 13.8, 1, 20), () => T.xe('#26364d'), [1, 2.4]); T.dong(t => [...chay(5.2, 9.4, -1, 40)(t), ...chay(5.2, 9.4, -1, 97)(t)], () => T.xe('#7a7f88'), [1, 2.4]);
  }
})();
