'use strict';
/* Màn Văn phòng, phần 2b: thiết bị văn phòng (điện thoại bàn, tai nghe, máy tính xách tay, máy in, cây nước, đồng hồ). Cách đặt như vp-do.js.
   Đổi hình khối ở đây thì phải chạy lại ban-cat/nuong-van-phong.js. */
(() => {
  const VP = window.VP, DO = VP.DO, M = VP.MAU, { son, kim, bong, den, man, phim, giay, vai } = VP.CL;
  const phimMat = (D, x0, z0, x1, z1, y, a, b) => D.mat([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], [0, 1, 0], phim, '#2f3237', 1, 1, { uv: [0, 0, a, b] });
  /* Điện thoại bàn: thân nghiêng, ống nghe, màn nhỏ, dây xoắn */
  DO.dienThoai = D => {
    D.mem(0, 0, 0, .19, .035, .2, bong, '#20242a', .2, { n: 14, k: 6 }); D.mem(-.062, .034, 0, .048, .026, .2, bong, '#2b3037', .6, { n: 12, k: 6 }); for (const z of [-.075, .075]) D.mem(-.062, .026, z, .056, .03, .052, bong, '#2b3037', .6, { n: 10, k: 6 });
    D.hop(.032, .035, -.062, .1, .004, .05, bong, '#0f1216', { r: .001 }).hop(.032, .0392, -.062, .088, .0008, .038, den, '#9cc8f5', { r: 0, tho: 1 }); phimMat(D, -.016, -.025, .08, .082, .0362, 4, 5);
    const day = []; for (let i = 0; i <= 40; i++) { const t = i / 40; day.push([-.07 - .05 * Math.sin(t * Math.PI) + Math.cos(i * 2.1) * .006, .008 + Math.sin(i * 2.1) * .006 + .006, .1 - t * .19]); } D.ong(day, .0022, bong, '#17191d', 4);
  };
  /* Tai nghe có micro, đặt nằm trên bàn */
  DO.taiNghe = D => { const v = []; for (let i = 0; i <= 14; i++) { const a = i / 14 * Math.PI; v.push([Math.cos(a) * .078, .018, -Math.sin(a) * .095]); } D.ong(v, .0065, bong, '#24282e', 6); for (const s of [-1, 1]) D.mem(s * .078, 0, .012, .03, .038, .062, vai, '#15181c', .8, { n: 10, k: 6 }); D.ong([[-.08, .018, .03], [-.075, .014, .08], [-.03, .01, .108]], .0025, bong, '#24282e', 5).mem(-.024, .003, .108, .02, .012, .012, bong, '#15181c', .8, { n: 8, k: 5 }); };
  /* Máy tính xách tay nhôm bạc, màn mở */
  DO.xachTay = (D, k = 0) => {
    D.hop(0, 0, 0, .315, .013, .22, kim, '#d3d7dc', { r: .005 }); phimMat(D, -.14, -.085, .14, .025, .0134, 14, 5); D.hop(0, .0131, .066, .1, .0006, .062, kim, '#bfc4ca', { r: 0, tho: 1 });
    const h = .205, g = .3, z = -.108, y = .013, q = (x, t, e) => [x, y + t * Math.cos(g) + e * Math.sin(g), z - t * Math.sin(g) + e * Math.cos(g)], n = [0, Math.sin(g), Math.cos(g)], u = k % 4 / 4, v = (k >> 2) / 3, X = .1575;
    D.mat([q(X, h, -.006), q(-X, h, -.006), q(-X, 0, -.006), q(X, 0, -.006)], n.map(a => -a), kim, '#d3d7dc'); D.mat([q(-X, h, 0), q(X, h, 0), q(X, 0, 0), q(-X, 0, 0)], n, bong, '#101215'); D.mat([q(-.15, h - .008, .0008), q(.15, h - .008, .0008), q(.15, .016, .0008), q(-.15, .016, .0008)], n, man, '#ffffff', 1, 1, { uv: [u + .002, v + .002, u + .248, v + .331] });
    D.mat([q(-X, h, 0), q(X, h, 0), q(X, h, -.006), q(-X, h, -.006)], [0, n[2], -n[1]], kim, '#e4e7ea'); for (const s of [-1, 1]) D.mat([q(s * X, h, 0), q(s * X, h, -.006), q(s * X, 0, -.006), q(s * X, 0, 0)], [s, 0, 0], kim, '#c4c9ce');
  };
  /* Máy in đa chức năng đứng sàn */
  DO.mayIn = D => {
    for (const a of [-1, 1]) for (const b of [-1, 1]) D.tru(a * .25, 0, b * .24, .025, .04, bong, '#202327', 10); D.hop(0, .04, 0, .58, .56, .6, bong, '#f3f5f7', { r: .014 }); for (let i = 0; i < 3; i++) D.hop(0, .06 + i * .17, .302, .54, .158, .008, bong, '#e6eaee', { r: .004 }).hop(0, .165 + i * .17, .308, .2, .016, .01, bong, '#5b6672', { r: .003 });
    D.hop(0, .6, -.02, .58, .2, .56, bong, '#f3f5f7', { r: .012 }).hop(-.03, .8, -.06, .46, .012, .4, bong, '#2a2f35', { r: .004 }); DO_nang(D, .812, () => { DO.toGiay(D); }); D.hop(-.27, .8, -.05, .04, .17, .5, bong, '#e6eaee', { r: .008 }).hop(0, .97, -.05, .58, .035, .5, bong, '#f3f5f7', { r: .01 }).mem(0, 1.004, -.06, .54, .1, .42, bong, '#dfe4e9', .25, { n: 18, k: 8 });
    D.hop(.12, .985, .235, .27, .02, .12, bong, '#1d2228', { r: .005 }).hop(.1, 1.0052, .235, .16, .0008, .085, den, '#7fb8f5', { r: 0, tho: 1 }); D.hop(.24, .7, .262, .06, .012, .004, den, '#7dffb0', { r: 0, tho: 1 }); D.chan(0, 0, .6, .64);
  };
  const DO_nang = (D, y, f) => { const p = D.p.length; D.vao(-.03, -.04, 0, f); for (let i = p + 1; i < D.p.length; i += 3) D.p[i] += y; };
  /* Cây nước nóng lạnh */
  DO.cayNuoc = D => { D.hop(0, 0, 0, .31, .98, .32, bong, '#f5f7f9', { r: .02 }).hop(0, .6, .155, .25, .27, .02, bong, '#2a323b', { r: .008 }).hop(0, .6, .19, .22, .015, .08, kim, '#c9ced4', { r: .004 }); for (const [x, m] of [[-.05, '#2F7FD0'], [.05, '#c9503f']]) D.hop(x, .79, .18, .024, .045, .04, bong, m, { r: .006 }); D.xoay(0, 0, [[.06, .98], [.07, 1], [.135, 1.05], [.137, 1.14], [.128, 1.16], [.137, 1.18], [.137, 1.3], [.12, 1.35], [0, 1.36]], 24, bong, '#a9d2f2'); D.chan(0, 0, .32, .34); };
  /* Đồng hồ treo tường */
  DO.dongHo = (D, y = 1.75) => { const n = 32, R = .17, dia = (r, z, cl, m) => { for (let i = 0; i < n; i++) { const a = i / n * 6.2832, b = (i + 1) / n * 6.2832; D.mat([[0, y, z], [Math.cos(a) * r, y + Math.sin(a) * r, z], [Math.cos(b) * r, y + Math.sin(b) * r, z], [0, y, z]], [0, 0, 1], cl, m); } }, v = []; for (let i = 0; i <= n; i++) v.push([Math.cos(i / n * 6.2832) * R, y + Math.sin(i / n * 6.2832) * R, .018]); D.ong(v, .012, kim, M.navy, 7); dia(R, .012, giay, '#ffffff'); for (let i = 0; i < 12; i++) { const a = i / 12 * 6.2832; D.ong([[Math.cos(a) * .135, y + Math.sin(a) * .135, .015], [Math.cos(a) * .152, y + Math.sin(a) * .152, .015]], i % 3 ? .002 : .004, son, M.navy, 4); } D.ong([[0, y, .018], [-.055, y + .055, .018]], .004, son, M.navy, 5).ong([[0, y, .02], [.05, y + .11, .02]], .003, son, M.navy, 5); };
})();
