/* Hình khối phòng máy chủ cho sa bàn Sức khỏe hệ thống. ve-phong-may.js gọi để tính ánh sáng rồi ra ảnh.
   Đơn vị mét. x sang phải, y lên, z về phía người xem. kieu 'ngang' cho màn rộng, 'doc' cho điện thoại.
   Thứ gì đổi theo số liệu (đèn nhỏ, màn hình, luồng chạy) không vẽ ở đây mà ghi tọa độ vào `moc`, trình duyệt vẽ lên sau. */
import { CANH } from './phong-may-tranh.js';
export const BO = {
  ngang: { W: 1920, H: 1200, goc: 1040, may: { p: [0, 6.9, 12.6], t: [0, 1.02, -.5], f: 30.5 }, giua: -.1, sau: -3.7, truoc: 2.35, khe: [-7.2, -4.8, -2.4, 0, 2.4, 4.8, 7.2], tu: 22, ben: 9.4, nutX: [-4.5, -2.2, 2.35, 4.45], ai: [0, 4.2], man: [4.6, .92, 3.02] },
  doc: { W: 900, H: 1620, goc: 1260, // goc: bề cao của khung nhìn, phần dư nối thêm sàn ở dưới để có chỗ cho Phòng AI
    may: { p: [0, 10.6, 13.6], t: [0, .85, -.5], f: 32 }, giua: -.5, sau: -4.4, truoc: 3.5, khe: [-2.9, -1.45, 0, 1.45, 2.9], tu: 14, ben: 5.2, nutX: [-2.06, -.78, .82, 2.24], ai: [0, 6.25], man: [3.5, .85, 2.95] },
};
const VL = { // màu phản xạ, độ nhám, phản chiếu nhìn thẳng, kim loại
  san: { a: [.1, .17, .275], r: .15, f: .06, hoa: 'san' }, sanmo: { a: [.12, .2, .32], r: .62, f: .03, hoa: 'san' }, tuong: { a: [.11, .2, .35], r: .5, f: .03, hoa: 'tuong' }, tuongs: { a: [.5, .56, .64], r: .4, f: .03 },
  den: { a: [.085, .095, .115], r: .3, f: .06 }, denmo: { a: [.07, .08, .098], r: .5, f: .04 }, xam: { a: [.3, .33, .38], r: .35, f: .05 }, sang: { a: [.66, .7, .76], r: .3, f: .05 },
  thep: { a: [.56, .59, .63], r: .2, f: .6, kim: 1 }, thepmo: { a: [.38, .41, .46], r: .36, f: .5, kim: 1 }, luoi: { a: [.2, .23, .28], r: .4, f: .05 }, kinh: { kinh: 1, a: [.86, .92, .97], f: .045 },
  go: { a: [.42, .27, .16], r: .3, f: .045, hoa: 'go' }, manden: { a: [.008, .01, .014], r: .08, f: .05 }, vai: { a: [.05, .075, .13], r: .8, f: .02 }, xanh: { a: [.03, .2, .5], r: .35, f: .05 }, ngoc: { a: [.05, .42, .46], r: .35, f: .05 }, cam: { a: [.65, .3, .05], r: .35, f: .05 },
  mang: { a: [.05, .07, .1], r: .1, f: .06 }, dai: { a: [.75, .78, .82], r: .4, f: .04 }, tranh: { a: [0, 0, 0], r: 1, f: 0, tranh: 1 },
};
export const vatLieu = canh => Object.entries(VL).map(([k, v]) => ({ ...v, ...CANH[canh].vl?.[k] })); const SO = Object.fromEntries(Object.keys(VL).map((k, i) => [k, i]));
let hat = 7; const ng = () => { hat = Math.imul(hat ^ hat >>> 15, 2246822519) + 0x9e3779b9 | 0; const t = Math.imul(hat ^ hat >>> 13, 3266489917); return ((t ^ t >>> 16) >>> 0) / 4294967296; };

export function dung(kieu, canh = 'goc') {
  hat = 7; const B = BO[kieu], T = [], M = [], moc = { tu: [], loi: [], man: null, nguoi: [], api: [], kho: [], sao: [], nut: {} }, den = [], vien = {}, doc = kieu === 'doc';
  const tam = (a, b, c, m) => { T.push(...a, ...b, ...c); M.push(SO[m]); }, tu4 = (a, b, c, d, m) => { tam(a, b, c, m); tam(a, c, d, m); };
  /* Hộp có vát cạnh: mép bắt sáng thì mới ra đồ thật */
  const hop = (x, y, z, w, h, d, m, v = .006) => {
    v = Math.min(v, w / 3, h / 3, d / 3); const X = w / 2, Y = h / 2, Z = d / 2, p = (i, j, k) => [x + i, y + j, z + k];
    for (const s of [-1, 1]) {
      const q = (a, b, c, e) => s > 0 ? tu4(a, b, c, e, m) : tu4(e, c, b, a, m);
      q(p(-X + v, -Y + v, s * Z), p(X - v, -Y + v, s * Z), p(X - v, Y - v, s * Z), p(-X + v, Y - v, s * Z)); q(p(s * X, -Y + v, Z - v), p(s * X, -Y + v, -Z + v), p(s * X, Y - v, -Z + v), p(s * X, Y - v, Z - v)); q(p(-X + v, s * Y, Z - v), p(X - v, s * Y, Z - v), p(X - v, s * Y, -Z + v), p(-X + v, s * Y, -Z + v));
      if (v < .002) continue;
      for (const t of [-1, 1]) { tu4(p(s * X, -Y + v, t * (Z - v)), p(s * (X - v), -Y + v, t * Z), p(s * (X - v), Y - v, t * Z), p(s * X, Y - v, t * (Z - v)), m); tu4(p(-X + v, s * Y, t * (Z - v)), p(-X + v, s * (Y - v), t * Z), p(X - v, s * (Y - v), t * Z), p(X - v, s * Y, t * (Z - v)), m); tu4(p(s * X, t * (Y - v), -Z + v), p(s * (X - v), t * Y, -Z + v), p(s * (X - v), t * Y, Z - v), p(s * X, t * (Y - v), Z - v), m); for (const u of [-1, 1]) tam(p(s * X, t * (Y - v), u * (Z - v)), p(s * (X - v), t * Y, u * (Z - v)), p(s * (X - v), t * (Y - v), u * Z), m); }
    }
  };
  const cung = (tu, den_, n) => Array.from({ length: n + 1 }, (_, i) => tu + (den_ - tu) * i / n);
  /* Ống theo đường gấp khúc: dây mạng, tay quay, chân ghế */
  const ong = (ds, r, m, n = 8) => {
    const vong = ds.map((p, i) => { const a = ds[Math.max(0, i - 1)], b = ds[Math.min(ds.length - 1, i + 1)]; let t = [b[0] - a[0], b[1] - a[1], b[2] - a[2]]; const l = Math.hypot(...t) || 1; t = t.map(x => x / l); let u = Math.abs(t[1]) < .9 ? [t[2], 0, -t[0]] : [1, 0, 0]; const e = Math.hypot(...u); u = u.map(x => x / e); const w = [t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0]]; return cung(0, Math.PI * 2, n).slice(0, n).map(g => [0, 1, 2].map(k => p[k] + (u[k] * Math.cos(g) + w[k] * Math.sin(g)) * r)); });
    for (let i = 1; i < vong.length; i++) for (let j = 0; j < n; j++) tu4(vong[i - 1][j], vong[i - 1][(j + 1) % n], vong[i][(j + 1) % n], vong[i][j], m);
    for (const [v, p] of [[vong[0], ds[0]], [vong.at(-1), ds.at(-1)]]) for (let j = 0; j < n; j++) tam(p, v[j], v[(j + 1) % n], m);
  };
  const vienDen = (k, ...ds) => (vien[k] ||= []).push(...ds); // [x, y, z, ux, uy, uz, vx, vy, vz]: ô chữ nhật phát sáng theo tình trạng của nút k

  /* ---------- Phòng ---------- */
  const TT = 4.7, R = B.ben + (doc ? 1 : 2.2), S0 = B.sau - 1.15, S1 = B.may.p[2] + 3;
  tu4([-R, 0, S1], [R, 0, S1], [R, 0, S0], [-R, 0, S0], doc ? 'sanmo' : 'san'); const kinh = canh === 'goc' ? 0 : 2.06; tu4([-R, 0, S0], [R, 0, S0], [R, kinh || TT, S0], [-R, kinh || TT, S0], 'tuong'); if (kinh) tu4([-R, kinh, S0], [R, kinh, S0], [R, TT, S0], [-R, TT, S0], 'tranh');
  tu4([-R, 0, S1], [-R, 0, S0], [-R, TT, S0], [-R, TT, S1], 'tuong'); tu4([R, 0, S0], [R, 0, S1], [R, TT, S1], [R, TT, S0], 'tuong'); tu4([-R, TT, S0], [R, TT, S0], [R, TT, S1], [-R, TT, S1], 'tuongs');
  /* Đèn trần chạy dài, hắt bóng xuống sàn */
  const dn = doc ? [-3.1, 0, 3.1] : [-7.6, -3.8, 0, 3.8, 7.6]; for (const x of dn) den.push([x - .35, TT - .02, S0 + 1.6, .7, 0, 0, 0, 0, S1 - S0 - 3.4]);
  /* Tường sau: nẹp đứng, màn hình lớn, khe đèn trên nóc tủ */
  for (let x = -Math.floor(R / 1.2) * 1.2; x <= R; x += 1.2) hop(x, TT / 2, S0 + .02, .018, TT, .04, 'thepmo', .003);
  { const [w, h, y] = B.man, z = S0 + .16; hop(0, y + h / 2, z, w + .1, h + .1, .12, 'den', .02); hop(0, y + h / 2, z + .062, w, h, .008, 'manden', .001); moc.man = [[-w / 2, y + h, z + .07], [w / 2, y + h, z + .07], [w / 2, y, z + .07], [-w / 2, y, z + .07]]; }
  den.push([-R + .4, 2.46, S0 + .1, 2 * R - .8, 0, 0, 0, .05, 0]);

  /* ---------- Tủ máy chủ: khung, máy bên trong, cửa kính ---------- */
  const tu = (x, z, w, h, d, day, o = {}) => { // z là mặt trước
    const t = .03, zg = z - d / 2, y0 = o.y0 || 0, led = []; hop(x - w / 2 + t / 2, y0 + h / 2, zg, t, h, d, 'den'); hop(x + w / 2 - t / 2, y0 + h / 2, zg, t, h, d, 'den'); hop(x, y0 + h - .03, zg, w - .01, .06, d, 'den', .008); hop(x, y0 + .04, zg, w - .01, .08, d, 'den'); hop(x, y0 + h / 2, z - d + .02, w - .02, h - .04, .03, 'denmo');
    const wi = w - .13; let y = y0 + .11; const cao = y0 + h - .1; for (const s of [-1, 1]) hop(x + s * (wi / 2 + .022), y0 + h / 2, z - .1, .026, h - .16, .05, 'thepmo', .003);
    while (y < cao - .04) {
      const k = ng(), u = Math.min(cao - y, k < .2 ? .088 : k < .62 ? .178 : k < .86 ? .222 : .266), yy = y + u / 2; y += u;
      if (day && ng() < .07) { hop(x, yy, z - .12, wi, u - .004, .02, 'denmo', .002); continue; }
      hop(x, yy, z - .4, wi, u - .006, .6, 'xam', .002);
      /* mỗi máy: mặt trước sáng, khe gió tối, tay nắm; to vừa đủ để nhìn từ xa vẫn rõ, không thành hạt */
      if (k < .2) { hop(x, yy, z - .092, wi - .01, u - .016, .02, 'den', .004); hop(x - wi * .1, yy, z - .08, wi * .62, .03, .008, 'manden', .002); }
      else if (k < .62) { hop(x, yy, z - .092, wi - .01, u - .016, .02, 'sang', .006); hop(x - wi * .08, yy, z - .08, wi * .7, u * .5, .008, 'den', .003); }
      else if (k < .86) { hop(x, yy, z - .092, wi - .01, u - .016, .02, 'xam', .006); for (let i = 0; i < 4; i++) hop(x - wi * .33 + i * wi * .18, yy, z - .082, wi * .15, u - .06, .018, 'sang', .005); }
      else { hop(x, yy, z - .092, wi - .01, u - .016, .02, 'xam', .006); hop(x - wi * .08, yy, z - .08, wi * .7, u - .07, .012, 'luoi', .005); }
      led.push([[x + wi / 2 - .035, yy + (u > .06 ? .016 : 0), z - .078], [x + wi / 2 - .06, yy + (u > .06 ? .016 : 0), z - .078], [x - wi / 2 + .024, yy, z - .078]]);
    }
    if (o.kinh !== 0) { const f = .035; for (const s of [-1, 1]) hop(x + s * (w / 2 - f / 2 - .004), y0 + h / 2, z + .012, f, h - .05, .024, 'den', .004); for (const yy of [y0 + .05, y0 + h - .05]) hop(x, yy, z + .012, w - .08, .05, .024, 'den', .004); tu4([x - w / 2 + f, y0 + .07, z + .016], [x + w / 2 - f, y0 + .07, z + .016], [x + w / 2 - f, y0 + h - .07, z + .016], [x - w / 2 + f, y0 + h - .07, z + .016], 'kinh'); hop(x + w / 2 - .05, y0 + h * .52, z + .04, .016, .2, .02, 'thep', .005); }
    return led;
  };
  const cot = (k, x, z, h, y0 = 0) => vienDen(k, [x - .009, y0 + .06, z, .018, 0, 0, 0, h - .12, 0]), vach = (k, x, y, z, w) => vienDen(k, [x - w / 2, y, z, w, 0, 0, 0, .016, 0]);

  /* Dãy tủ sau: mỗi dự án nhận hai tủ quanh một khe */
  const rong = doc ? .725 : .8, H1 = 2.1; for (let i = 0; i < B.tu; i++) { const x = (i - (B.tu - 1) / 2) * rong; moc.tu.push(tu(x, B.sau, rong - .012, H1, 1.02, 1)); }
  B.khe.forEach((x, i) => { cot('k' + i, x - rong, B.sau + .032, H1); cot('k' + i, x + rong, B.sau + .032, H1); vach('k' + i, x, H1 - .02, B.sau + .032, rong * 2); moc.nut['k' + i] = [x, 0, B.sau]; });
  hop(0, H1 + .09, B.sau - .52, B.tu * rong, .035, .34, 'thepmo'); // máng cáp trên nóc
  for (let i = 0; i < 9; i++) ong(cung(-B.tu * rong / 2, B.tu * rong / 2, 40).map((x, j) => [x, H1 + .13 + .012 * Math.sin(j * 1.7 + i), B.sau - .66 + i * .034 + .01 * Math.sin(j + i * 2)]), .014, ['xanh', 'ngoc', 'denmo'][i % 3], 6);

  /* Máy chủ chính ở giữa: bục, ba tủ thấp hơn */
  { const z = B.giua, w = .86, h = 1.72; hop(0, .06, z - .1, 3.5, .12, 2.0, 'dai', .012); vach('may', 0, .035, z + .905, 3.4); for (const s of [-1, 1]) vienDen('may', [s * 1.752, .035, z - 1.0, 0, 0, 1.85, 0, .016, 0]);
    for (const i of [-1, 0, 1]) moc.loi.push(tu(i * w, z + .42, w - .012, h, 1.0, 0, { y0: .12 })); for (const x of [-1.5, -.5, .5, 1.5]) cot('may', x * w, z + .452, h, .12); vach('may', 0, h + .1, z + .452, w * 3); hop(0, h + .15, z - .08, 2.4, .06, .8, 'xam', .01); for (let i = 0; i < 6; i++) hop(-1.0 + i * .4, h + .185, z - .08, .3, .012, .6, 'luoi', .002); moc.nut.may = [0, 0, z + 1]; }

  const [nx, ax, kx, sx] = B.nutX, z = B.truoc, tl = doc ? .66 : 1;
  /* Người dùng: bàn điều hành, tám màn hình, hai ghế */
  { const w = 2.6 * tl, zb = z - .35; hop(nx, .73, zb, w, .035, .8 * tl, 'go', .008); for (const s of [-1, 1]) hop(nx + s * (w / 2 - .05), .355, zb, .04, .71, .7 * tl, 'sang', .006); hop(nx, .45, zb - .3 * tl, w - .14, .5, .02, 'sang', .004);
    for (let r = 0; r < 2; r++) for (let c = 0; c < 4; c++) { const x = nx + (c - 1.5) * .63 * tl, y = .98 + r * .39 * tl, zz = zb - .2 - r * .03, W = .6 * tl, H = .35 * tl; hop(x, y, zz, W, H, .025, 'den', .006); hop(x, y, zz + .0135, W - .016, H - .02, .003, 'manden', .001); moc.nguoi.push([[x - W / 2 + .01, y + H / 2 - .012, zz + .016], [x + W / 2 - .01, y + H / 2 - .012, zz + .016], [x + W / 2 - .01, y - H / 2 + .012, zz + .016], [x - W / 2 + .01, y - H / 2 + .012, zz + .016]]); if (!r) hop(x, .87, zz - .05, .04, .5, .03, 'thepmo', .004); }
    for (const s of [-1, 1]) { const x = nx + s * .62 * tl; hop(x, .757, zb + .16, .42 * tl, .016, .14, 'denmo', .004); hop(x + .29 * tl, .757, zb + .17, .055, .02, .09, 'den', .006); const c = zb + .72; hop(x, .47, c, .46 * tl, .07, .44, 'vai', .03); hop(x, .82, c + .23, .43 * tl, .56, .05, 'vai', .022); ong([[x, .43, c], [x, .1, c]], .025, 'thep'); for (const g of cung(0, 5.03, 4)) { ong([[x, .1, c], [x + Math.cos(g) * .27 * tl, .05, c + Math.sin(g) * .27]], .016, 'thepmo', 6); hop(x + Math.cos(g) * .27 * tl, .025, c + Math.sin(g) * .27, .04, .045, .04, 'den', .012); } for (const t of [-1, 1]) { hop(x + t * .26 * tl, .68, c + .03, .045, .025, .26, 'den', .01); ong([[x + t * .26 * tl, .67, c + .03], [x + t * .22 * tl, .47, c + .05]], .011, 'thepmo', 6); } }
    ong(cung(0, 6.283, 14).map(g => [nx + 1.02 * tl + Math.cos(g) * .035, .8, zb + .22 + Math.sin(g) * .035]), .008, 'sang', 6); vach('nguoi', nx, .7, zb + .4 * tl + .004, w - .02); vach('nguoi', nx, .69, zb - .29 * tl, w - .16); moc.nut.nguoi = [nx, 0, z + .62]; }

  /* Kết nối API: tủ mạng mở, dây nhiều màu cắm vào từng hàng */
  { const w = 1.12 * tl, h = 1.36, zf = z + .1; for (const s of [-1, 1]) { hop(ax + s * w / 2, h / 2, zf - .06, .05, h, .1, 'den'); hop(ax + s * w / 2, h / 2, zf - .62, .05, h, .1, 'den'); hop(ax + s * w / 2, .05, zf - .34, .05, .06, .66, 'den'); } hop(ax, h - .02, zf - .34, w + .05, .05, .68, 'den', .008); hop(ax, .03, zf - .34, w + .05, .05, .68, 'den', .008);
    for (let r = 0; r < 6; r++) { const y = .2 + r * .205, wi = w - .08; hop(ax, y, zf - .28, wi, .085, .5, r % 2 ? 'xam' : 'thepmo', .005); const c = 16; for (let i = 0; i < c; i++) hop(ax - wi / 2 + .05 + i * (wi - .2) / c, y, zf - .026, .03 * tl, .036, .008, 'manden', .002); moc.api.push([[ax + wi / 2 - .05, y + .018, zf - .02], [ax + wi / 2 - .08, y + .018, zf - .02]]);
      for (let i = r % 2; i < c; i += 2) { const x = ax - wi / 2 + .05 + i * (wi - .2) / c, s = i < c / 2 ? -1 : 1, ex = ax + s * (w / 2 - .02), v = .03 + .035 * ng(); ong(cung(0, 1, 9).map(t => [x + (ex - x) * t * t, y - .008 - Math.sin(t * Math.PI) * v - t * .05, zf - .01 + Math.sin(t * Math.PI) * .07]), .0065, ['xanh', 'ngoc', 'cam', 'xanh', 'sang'][(r + (i >> 2)) % 5], 6); } }
    for (const s of [-1, 1]) for (let i = 0; i < 5; i++) ong(cung(.06, h - .1, 12).map(y => [ax + s * (w / 2 - .025 + i * .011), y, zf + .008 + .013 * (i % 3) + .006 * Math.sin(y * 9 + i)]), .0075, ['xanh', 'ngoc', 'cam'][i % 3], 6);
    cot('api', ax - w / 2, zf + .003, h); cot('api', ax + w / 2, zf + .003, h); moc.nut.api = [ax, 0, z + .16]; }

  /* Kho dữ liệu: tủ ổ đĩa, mỗi khay là một ổ rút ra được */
  { const w = 1.5 * tl, h = 1.36, zf = z + .08; hop(kx, h / 2, zf - .38, w, h, .74, 'den', .012); const cot_ = doc ? 9 : 12; for (let r = 0; r < 5; r++) { const y = .2 + r * .245; hop(kx, y, zf - .006, w - .08, .225, .012, 'xam', .004); for (let c = 0; c < cot_; c++) { const wi = (w - .13) / cot_, x = kx - (w - .13) / 2 + (c + .5) * wi; hop(x, y - .008, zf + .012, wi - .012, .19, .03, 'den', .005); hop(x, y + .035, zf + .03, wi - .035, .075, .006, 'luoi', .002); hop(x, y - .058, zf + .033, wi - .045, .034, .014, 'thep', .004); moc.kho.push([x, y - .09, zf + .03]); } }
    cot('kho', kx - w / 2 + .012, zf + .002, h); cot('kho', kx + w / 2 - .012, zf + .002, h); moc.nut.kho = [kx, 0, z + .14]; }

  /* Bản sao lưu: két thép, cửa dày, tay quay */
  { const w = 1.4 * tl, h = 1.36, zf = z + .02, cx = sx - .04, cy = h * .5, R2 = .235 * tl; hop(sx, h / 2 + .02, zf - .4, w, h - .04, .8, 'thepmo', .03); hop(sx, h / 2 + .02, zf + .012, w - .13, h - .17, .05, 'thep', .014); hop(sx, h / 2 + .02, zf + .045, w - .27, h - .31, .03, 'thepmo', .01); for (const y of [.36, 1.02]) ong([[sx - w / 2 + .05, y - .1, zf + .05], [sx - w / 2 + .05, y + .1, zf + .05]], .032, 'thep', 12);
    ong(cung(0, 6.2832, 32).map(g => [cx + Math.cos(g) * R2, cy + Math.sin(g) * R2, zf + .17]), .02, 'thep', 10); for (const g of [.3, 1.347, 2.394]) ong([[cx - Math.cos(g) * R2, cy - Math.sin(g) * R2, zf + .17], [cx + Math.cos(g) * R2, cy + Math.sin(g) * R2, zf + .17]], .013, 'thep', 8); ong([[cx, cy, zf + .05], [cx, cy, zf + .2]], .055 * tl, 'thep', 18);
    hop(sx, h - .2, zf + .066, w * .46, .085, .012, 'manden', .004); for (let i = 0; i < 7; i++) moc.sao.push([sx + (i - 3) * w * .056, h - .2, zf + .075]); for (const s of [-1, 1]) for (const y of [.09, h - .06]) hop(sx + s * (w / 2 - .06), y, zf + .008, .035, .035, .02, 'thep', .008);
    vienDen('sao', [sx - w / 2 + .055, .11, zf + .04, .016, 0, 0, 0, h - .2, 0], [sx + w / 2 - .071, .11, zf + .04, .016, 0, 0, 0, h - .2, 0]); vach('sao', sx, h - .095, zf + .04, w - .11); vach('sao', sx, .1, zf + .04, w - .11); moc.nut.sao = [sx, 0, z + .14]; }

  /* Phòng AI: bục riêng phía trước, màn hình lớn hiện Sổ yêu cầu, hai cột máy hai bên, mỗi hàng đèn một luồng Claude */
  { const [x, zf] = B.ai, k = doc ? .92 : 1, w = 2.5 * k, zm = zf - .42; hop(x, .05, zf - .4, w, .1, 1.06, 'dai', .012); vach('ai', x, .03, zf + .135, w - .04); for (const s of [-1, 1]) vienDen('ai', [x + s * (w / 2 + .003), .03, zf - .9, 0, 0, 1.0, 0, .016, 0]);
    const mw = 1.62 * k, mh = .74; hop(x, .1 + .06, zm, mw * .6, .12, .16, 'den', .01); hop(x, .24 + mh / 2, zm, mw + .07, mh + .07, .07, 'den', .014); hop(x, .24 + mh / 2, zm + .037, mw, mh, .006, 'manden', .001); const z1 = zm + .046; moc.ai = [[x - mw / 2 + .012, .24 + mh - .012, z1], [x + mw / 2 - .012, .24 + mh - .012, z1], [x + mw / 2 - .012, .252, z1], [x - mw / 2 + .012, .252, z1]];
    moc.aiDen = []; for (const s of [-1, 1]) { const c = x + s * (mw / 2 + .21) , cw = .23; hop(c, .1 + .5, zm - .04, cw, 1.0, .34, 'den', .02); hop(c, .1 + .5, zm + .134, cw - .05, .9, .012, 'luoi', .003); for (let i = 0; i < 7; i++) { const y = .96 - i * .125; hop(c, y, zm + .146, cw - .07, .085, .014, 'xam', .005); moc.aiDen.push([[c + .055, y, zm + .16], [c + .015, y, zm + .16], [c - .055, y, zm + .16]]); } vienDen('ai', [c + s * (cw / 2 - .012) - .008, .16, zm + .142, .016, 0, 0, 0, .9, 0]); }
    vach('ai', x, .24 + mh + .045, zm + .04, mw + .05); hop(x, .1 + .2, zf - .02, .9 * k, .025, .24, 'sang', .006); for (const s of [-1, 1]) hop(x + s * .4 * k, .2, zf - .02, .03, .2, .2, 'thepmo', .004); hop(x, .32, zf - .02, .42 * k, .014, .13, 'denmo', .004); moc.nut.ai = [x, 0, zf + .16]; }

  /* Rãnh cáp quang chìm dưới sàn, trình duyệt cho ánh sáng chạy trên đó */
  const ranh = (x0, z0, x1, z1) => { const w = Math.abs(x1 - x0) + .1, d = Math.abs(z1 - z0) + .1, x = (x0 + x1) / 2, zz = (z0 + z1) / 2; tu4([x - w / 2, .003, zz + d / 2], [x + w / 2, .003, zz + d / 2], [x + w / 2, .003, zz - d / 2], [x - w / 2, .003, zz - d / 2], 'mang'); };
  const zs = B.sau + .62, zt = B.giua + 1.36, bx = 2.05; for (const s of [-1, 1]) { ranh(s * 1.78, B.giua, s * bx, B.giua); ranh(s * bx, B.giua, s * bx, zs); ranh(s * .95, B.giua + .92, s * .95, zt); }
  ranh(B.khe[0], zs, B.khe.at(-1), zs); ranh(nx, zt, sx, zt); for (const x of B.nutX) ranh(x, zt, x, z - .5); B.khe.forEach(x => ranh(x, zs, x, B.sau + .05)); moc.ranh = { zs, zt, bx, giua: B.giua, sau: B.sau, truoc: z };
  return { B, T: new Float32Array(T), M: new Uint8Array(M), den, vien, moc };
}
