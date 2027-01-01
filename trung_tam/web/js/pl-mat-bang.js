'use strict';
/* Phòng phát triển hệ thống 5D, phần 1: mặt bằng 26 x 16 m, dựng bằng khối, đồ đạc của Văn phòng 5D (vp-hinh, vp-do, vp-mat-bang).
   Việc chảy một vòng: Hiểu, Thiết kế, cổng duyệt 1, Xây dựng, Soát chéo, cổng duyệt 2, Đưa lên. Đổi hình khối ở đây thì chạy lại:
   node ban-cat/nuong-van-phong.js <thư mục> 2 pl  rồi  python ban-cat/nuong-anh.py <thư mục> pl */
(() => {
  const VP = window.VP, DO = VP.DO, M = VP.MAU, { son, go, tham, san, kim, bong, den, man } = VP.CL, P2 = Math.PI / 2, W = 26, H = 16;
  const PL = window.PL ||= {};
  /* Màu của năm bước theo Cẩm nang thương hiệu: dải xanh Biển, Trời, Sương sáng dần theo tiến độ; vàng Bình minh chỉ cho ban điều hành và hai cổng duyệt.
     Dùng cho dải sáng trên sàn, nhãn và trục thời gian. Xanh lá, đỏ để riêng cho đạt và hỏng. b: số bước, c: số cổng duyệt */
  PL.MAU = { 1: M.bien, 2: M.troi, 3: '#8AC2FF', 4: '#BCDCFF', 5: M.suong, truong: M.vang };
  PL.PHONG = [
    { id: 'hieu', ten: 'Hiểu yêu cầu', b: 1, cao: 3.7, o: [0, 0, 8, 6] }, { id: 'tke', ten: 'Thiết kế', b: 2, cao: 3.7, o: [8, 0, 17, 6] }, { id: 'truong', ten: 'Ban dự án', cao: 3.7, o: [17, 0, 26, 6] },
    { id: 'xay', ten: 'Xây dựng', b: 3, o: [16.5, 9.4, 26, 16] }, { id: 'soat', ten: 'Soát chéo', b: 4, o: [8, 9.4, 16.5, 16] }, { id: 'len', ten: 'Đưa lên', b: 5, o: [0, 9.4, 8, 16] },
    { id: 'cong1', ten: 'Duyệt thiết kế', c: 1, cao: 3, o: [17.2, 6.2, 20.8, 9.2] }, { id: 'cong2', ten: 'Duyệt đưa lên', c: 2, cao: 3, o: [5.8, 6.2, 9.4, 9.2] }];
  /* Đường việc đi trên sàn, [x, z] nối tiếp; mỗi đoạn thuộc bước nào */
  PL.DUONG = [
    { b: 1, d: [[3.4, 2.9], [7.9, 3.4]] }, { b: 2, d: [[8.1, 3.4], [12.2, 3], [15.6, 3.2], [15.6, 7.6], [18.6, 7.6]] }, { b: 3, d: [[18.8, 7.6], [21.6, 7.6], [21.6, 10.4], [21, 12.4], [18.8, 13.6], [16.6, 14.4]] },
    { b: 4, d: [[16.4, 14.4], [14.4, 13.6], [10, 12.4], [9.6, 10.6], [9.6, 7.7], [7.7, 7.7]] }, { b: 5, d: [[7.5, 7.7], [4, 7.7], [4, 10.6], [3.6, 12.2]] }];
  const DEN = PL.PHONG.filter(p => !p.c).flatMap(({ o: [a, b, c, d] }) => { const nx = Math.round((c - a) / 2.5), nz = Math.round((d - b) / 2.8), ds = []; for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) ds.push([a + (i + .5) * (c - a) / nx, b + (j + .5) * (d - b) / nz, 1.2, .3]); return ds; }).concat(Array.from({ length: 9 }, (_, i) => [1.6 + i * 2.85, 7.7, 1.6, .16]));
  PL.NHA = { W, H, DEN };

  PL.dungCanh = () => {
    const D = new VP.Dung(), r = VP.rd(11), ghe = [], dung = [], tuong = (...a) => VP.tuong(D, ...a);
    const cho = (ph, x, z, g, o = {}) => D.vao(x, z, g, () => { const k = ghe.length, [X, Z] = D.ra(0, (o.d || .75) / 2 + .18), [rx, rz] = D.ra(o.loi ?? .62, (o.d || .75) / 2 + .55); ghe.push({ ph, x: X, z: Z, r: D.huong(), ra: [rx, rz], loai: 'ban' }); DO.cho(D, k, r, o); D.chan(0, 0, o.w || 1.5, o.d || .75); });
    const hopGhe = (ph, ds) => ds.forEach(([x, z, g]) => ghe.push({ ph, x, z, r: g, ra: [x + Math.sin(g) * .55, z + Math.cos(g) * .55], loai: 'hop' })), diem = (ph, x, z, g) => dung.push({ ph, x, z, r: g });
    const nen = (x0, z0, x1, z1, cl, m) => D.mat([[x0, 0, z0], [x1, 0, z0], [x1, 0, z1], [x0, 0, z1]], [0, 1, 0], cl, m, Math.round((x1 - x0) / .25), Math.round((z1 - z0) / .25), { uv: [x0, z0, x1, z1] });
    const vach = (x, z, w, d, m) => D.hop(x, .004, z, w, .012, d, den, m, { r: 0, tho: 1 });
    /* ---- Nền, tường ---- */
    D.hop(W / 2, -.32, H / 2, W + .5, .3, H + .5, son, '#cfd3d8', { r: .02 });
    nen(0, 0, 8, 6, go, '#b08a5e'); nen(8, 0, 17, 6, san, '#ccd1d6'); nen(17, 0, 26, 6, go, '#a88258'); nen(0, 6, 26, 9.4, san, '#dfe2e5'); nen(0, 9.4, 8, 16, tham, '#6d7c8e'); nen(8, 9.4, 16.5, 16, san, '#d0d5da'); nen(16.5, 9.4, 26, 16, tham, '#7a8ba0');
    tuong(0, 0, W, 0, 'cua', [], { day: .2, buoc: 1.6, khung: '#f3f6f9' }); tuong(0, 0, 0, H, 'kinh', [], { buoc: 2, trong: 1 }); tuong(W, 0, W, H, 'cua', [], { day: .2, khung: '#f3f6f9' }); tuong(0, H, W, H, 'kinh', [], { buoc: 2, trong: 1 });
    tuong(8, 0, 8, 6, 'dac', [[3.9, 1.3]], { mau2: '#eef2f6' }); tuong(17, 0, 17, 6, 'dac', [], { mau2: M.navy }); tuong(8, 9.4, 8, H, 'dac', [], { mau: M.navy }); tuong(16.5, 9.4, 16.5, H, 'kinh', [[5.3, 1.3]], { canh: 0 });
    tuong(0, 6, 8, 6, 'kinh', [[6.4, 1.1]], { canh: -1 }); tuong(8, 6, 17, 6, 'kinh', [[7.6, 1.3]], { canh: -1 }); tuong(17, 6, 26, 6, 'kinh', [[5, 1.3]], { canh: -1 });
    tuong(0, 9.4, 8, 9.4, 'kinh', [[4, 1.4]], { canh: 0 }); tuong(8, 9.4, 16.5, 9.4, 'kinh', [[1.6, 1.3]], { canh: 0 }); tuong(16.5, 9.4, 26, 9.4, 'kinh', [[5.1, 1.4]], { canh: 0 });
    /* Dải sáng màu của từng bước, chạy dọc mép phòng */
    const C = PL.MAU; vach(4, 5.84, 7.6, .05, C[1]); vach(12.5, 5.84, 8.6, .05, C[2]); vach(21.5, 5.84, 8.6, .05, C.truong); vach(21.2, 9.56, 9.1, .05, C[3]); vach(12.2, 9.56, 8.1, .05, C[4]); vach(4, 9.56, 7.6, .05, C[5]);
    /* ---- Hai cổng duyệt ở hành lang: khung navy, viền vàng, đèn nền ---- */
    for (const x of [18.7, 7.6]) {
      for (const z of [6.32, 9.08]) D.hop(x, 0, z, .3, 2.3, .22, son, M.navy, { r: .02, luoi: .2 }).hop(x, .06, z, .32, 2.1, .03, den, C.truong, { r: 0, tho: 1 }).chan(x, z, .34, .24);
      D.hop(x, 2.3, 7.7, .34, .2, 3, son, M.navy, { r: .02, luoi: .2 }).hop(x, 2.505, 7.7, .1, .012, 2.8, den, C.truong, { r: 0, tho: 1 }); vach(x, 7.7, .07, 2.5, C.truong);
    }
    for (const [ph, x, s] of [['cong1', 18.7, -1], ['cong2', 7.6, 1]]) for (const [a, b] of [[1, 7], [1, 7.7], [1, 8.4], [1.8, 7.35]]) diem(ph, x + s * a, b, s * -P2);
    /* ---- 1. Hiểu: bàn trao đổi, bảng trắng, tủ hồ sơ ---- */
    cho('hieu', 2.1, 1.5, Math.PI, { w: 1.7, man: 0, man2: 1, haiMan: true }); cho('hieu', 5.7, 3.7, Math.PI, { w: 1.7, man: 1, man2: 0, haiMan: true });
    D.vao(2.2, 4.5, 0, () => { DO.tham(D, 2.6, 2.2, '#cfe0f3', 1); hopGhe('hieu', DO.banHop(D, 1.5, .9, 1, r, '#8a5f3c')); }); D.vao(.1, 2.7, P2, () => DO.bangTrang(D, 2)); D.vao(.3, .5, 0, () => DO.cay(D, r, 0, 1.5)); D.vao(5.6, .32, 0, () => DO.ke(D, r, 2.2, 1.5)); D.vao(7.4, 5.4, 0, () => DO.cay(D, r, 1, 1)); diem('hieu', .85, 3.4, P2);
    /* ---- 2. Thiết kế: bản vẽ hệ thống, bảng mẫu giao diện ---- */
    cho('tke', 10.4, 1.5, Math.PI, { w: 1.8, man: 2, man2: 3, haiMan: true }); cho('tke', 14, 3.7, Math.PI, { w: 1.8, man: 3, man2: 2, haiMan: true });
    D.vao(10.6, 4.7, 0, () => { D.hop(0, .92, 0, 2.2, .05, 1, go, M.soi, { r: .008, luoi: .12 }); for (const a of [-1, 1]) for (const b of [-1, 1]) D.hop(a * .98, 0, b * .4, .06, .92, .06, kim, M.song, { r: .004 }); D.vao(-.5, 0, .1, () => { const p = D.p.length; DO.toGiay(D); D.vao(.3, .05, -.2, () => DO.soIn(D)); for (let i = p + 1; i < D.p.length; i += 3) D.p[i] += .97; }); D.chan(0, 0, 2.2, 1); });
    diem('tke', 10.2, 3.85, Math.PI); diem('tke', 12.2, 4.7, P2); diem('tke', 9, 4.7, -P2); D.vao(16.9, 1.7, -P2, () => DO.tivi(D, 9, 2.1, .95)); D.vao(8.12, 1.2, P2, () => DO.bangTrang(D, 1.6)); D.vao(16.5, .5, 0, () => DO.cay(D, r, 2, 1.4)); D.vao(8.6, 5.4, 0, () => DO.cay(D, r, 0, 1.2));
    /* ---- Ban điều hành: Leader dự án, hai phó dự án ngồi cùng hàng, Điều phối phía sau, bàn họp nhỏ ---- */
    cho('truong', 19.3, 1.9, Math.PI, { w: 2.1, d: .9, mat: M.oc, ghe: M.navy, lung: M.navy, haiMan: true, man: 4, man2: 10, loi: .8 });
    cho('truong', 22.1, 1.9, Math.PI, { w: 1.6, ghe: M.navy, lung: M.navy, haiMan: true, man: 11, man2: 5 }); cho('truong', 24.4, 1.9, Math.PI, { w: 1.6, ghe: M.navy, lung: M.navy, haiMan: true, man: 7, man2: 8 });
    cho('truong', 19.2, 4.45, Math.PI, { w: 1.5, man: 10, man2: 4, haiMan: true });
    D.vao(24.1, 4.35, 0, () => { DO.tham(D, 2.8, 2.3, '#52647b'); hopGhe('truong', DO.banHop(D, 1.6, .9, 1, r)); }); D.vao(25.86, 4.3, -P2, () => DO.tivi(D, 10, 1.9, .85)); D.vao(24.1, 4.35, 0, () => DO.denTha(D, 1.95, M.vang)); D.vao(17.55, .55, 0, () => DO.cay(D, r, 0, 1.6)); D.vao(25.4, .55, 0, () => DO.cay(D, r, 2, 1.4)); D.vao(17.12, 4.4, P2, () => DO.khung(D, 11, .92, 1.2, .95));
    /* ---- 3. Xây dựng: hai bàn chính, một dãy bàn cho việc chạy song song ---- */
    cho('xay', 18.9, 11.5, 0, { w: 1.8, man: 5, man2: 11, haiMan: true }); cho('xay', 23, 12.9, 0, { w: 1.8, man: 6, man2: 3, haiMan: true });
    for (const x of [18.6, 20.2]) cho('xay', x, 14.9, 0, { w: 1.5, man: x < 21 ? 5 : 6, khongTu: true }); D.vao(25.86, 13.2, -P2, () => DO.bangTrang(D, 2)); D.vao(25.4, 15.4, 0, () => DO.cay(D, r, 0, 1.5)); D.vao(17, 10, 0, () => DO.cay(D, r, 1, 1)); D.vao(25.35, 10.1, 0, () => DO.mayIn(D));
    /* ---- 4. Soát chéo: ba bàn tách nhau, bàn thử máy, màn kết quả ---- */
    cho('soat', 10.6, 13.2, 0, { w: 1.6, man: 7, man2: 7, haiMan: true }); cho('soat', 13.2, 11.2, 0, { w: 1.6, man: 8, man2: 7, haiMan: true }); cho('soat', 12.9, 14.9, 0, { w: 1.5, man: 1, khongTu: true });
    D.vao(8.14, 12.6, P2, () => DO.tivi(D, 7, 2.1, .95)); D.vao(15.9, 10.6, 0, () => DO.cay(D, r, 2, 1.4)); D.vao(8.5, 15.4, 0, () => DO.cay(D, r, 0, 1.4));
    D.vao(15.6, 12.4, -P2, () => { D.hop(0, .9, 0, 1.7, .04, .6, bong, '#f4f6f8', { r: .006, luoi: .12 }).hop(0, .02, 0, 1.6, .88, .5, son, M.nem, { r: .005 }); for (const [x, w, h] of [[-.55, .09, .17], [-.36, .09, .17], [0, .26, .19], [.45, .36, .24]]) D.hop(x, .96, .02, w, h, .012, bong, '#15171a', { r: .004 }).hop(x, .975, .028, w - .012, h - .03, .003, den, '#7fb6ff', { r: 0, tho: 1 }); D.chan(0, 0, 1.7, .6); }); diem('soat', 14.8, 12.4, -P2);
    /* ---- 5. Đưa lên: tủ máy chủ, bàn trực ---- */
    for (let i = 0; i < 5; i++) D.vao(.62, 10.5 + i * .64, P2, () => DO.mayChu(D, r)); cho('len', 4.3, 12.4, 0, { w: 2, man: 8, man2: 10, haiMan: true }); cho('len', 4.3, 14.8, 0, { w: 1.5, man: 8, khongTu: true });
    D.vao(7.86, 12.6, -P2, () => DO.tivi(D, 8, 2.1, .95)); D.vao(7.4, 15.4, 0, () => DO.cay(D, r, 2, 1.5)); D.vao(.7, 15.3, 0, () => DO.cay(D, r, 1, 1.1)); diem('len', 1.6, 11.8, P2);
    /* ---- Hành lang ---- */
    D.vao(.6, 6.6, 0, () => DO.cay(D, r, 0, 1.3)); D.vao(25.4, 6.7, 0, () => DO.cay(D, r, 1, 1.2)); D.vao(12.6, 8.95, Math.PI, () => DO.sofa(D, 2)); D.vao(12.6, 7.9, 0, () => DO.banTra(D, .32)); D.vao(25.5, 8.7, -P2, () => DO.cayNuoc(D));
    return { ...D.xong(), ghe, dung, nha: PL.NHA, phong: PL.PHONG };
  };
})();
