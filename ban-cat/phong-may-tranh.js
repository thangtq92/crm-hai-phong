/* Ba bối cảnh khác của phòng máy: cảnh ngoài cửa kính sau dãy tủ, màu sàn, màu tường, màu đèn. ve-phong-may.js gọi. Vật trong phòng giữ nguyên chỗ nên mọi bối cảnh dùng chung tọa độ và lớp đèn.
   tranh(x, y): độ sáng của cảnh tại điểm x, y mét trên tường sau; phần thấy được là y từ 2,1 tới 4,7. */
const kep = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v, muot = (a, b, v) => { const t = kep((v - a) / (b - a)); return t * t * (3 - 2 * t); }, tron = (a, b, t) => [0, 1, 2].map(i => a[i] + (b[i] - a[i]) * t);
const bam = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
const nhieu = (x, y) => { const a = Math.floor(x), b = Math.floor(y), u = x - a, v = y - b, p = u * u * (3 - 2 * u), q = v * v * (3 - 2 * v), m = (i, j) => bam(a + i, b + j); return (m(0, 0) * (1 - p) + m(1, 0) * p) * (1 - q) + (m(0, 1) * (1 - p) + m(1, 1) * p) * q; };
const may = (x, y) => nhieu(x, y) * .53 + nhieu(x * 2.1, y * 2.1) * .27 + nhieu(x * 4.3, y * 4.3) * .13 + nhieu(x * 8.7, y * 8.7) * .07;
const net = (x, y, ax, ay, bx, by, r) => { const u = bx - ax, v = by - ay, t = kep(((x - ax) * u + (y - ay) * v) / (u * u + v * v)); return Math.hypot(x - ax - u * t, y - ay - v * t) < r; };
const o_ = (x, y, a, b, c, d) => x >= a && x <= c && y >= b && y <= d;

/* Cảng lúc hoàng hôn: trời cam sang tím, cẩu bờ, bãi container, cầu dây văng, mặt nước loang nắng */
const CAU = [-7.6, -5.9, -4.1, 6.3, 8.1], NUOC = 2.86;
const troiCang = (x, y) => { const t = kep((y - NUOC) / 1.75), c = tron([1.05, .42, .13], t < .45 ? [.42, .2, .24] : [.075, .1, .22], t < .45 ? t / .45 : (t - .45) / .55); const m = c, s = Math.exp(-((x - 4.6) ** 2 / 5 + (y - NUOC - .12) ** 2 / .12)), v = muot(.5, .74, may(x * .55 + 3, y * 3.2)) * muot(.1, .5, t); return [m[0] + s * 1.3 + v * .24, m[1] + s * .62 + v * .085, m[2] + s * .2 + v * .07]; };
const vatCang = (x, y) => {
  if (y < NUOC + .035 && Math.abs(x) > 2.9) return [.018, .02, .032];
  for (const [i, c] of CAU.entries()) { const h = 1.02 + .12 * (i % 2), g = NUOC, e = x - c, f = i > 2 ? -1 : 1; if (o_(e, y, -.3, g, -.26, g + h * .62) || o_(e, y, .26, g, .3, g + h * .62) || o_(e, y, -.3, g + h * .3, .3, g + h * .33) || o_(e * f, y, -.62, g + h * .62, 1.35, g + h * .665) || net(e * f, y, -.05, g + h, 1.25, g + h * .65, .009) || net(e * f, y, -.05, g + h, -.58, g + h * .65, .009) || net(e, y, -.28, g + h * .6, -.05 * f, g + h, .014) || net(e, y, .28, g + h * .6, -.05 * f, g + h, .014)) return [.02, .022, .036]; if (Math.hypot(e + .05 * f, y - g - h - .015) < .02) return [2.6, .4, .2]; if (Math.hypot(e * f - 1.3, y - g - h * .68) < .014) return [2.2, 1.5, .7]; }
  if (y < NUOC + .4 && (x < -3.3 || x > 5.5)) { const a = Math.floor(x / .36), b = Math.floor((y - NUOC) / .1), n = 1 + Math.floor(bam(a, 5) * 3.6); if (b < n && b >= 0) { const u = x / .36 - a, w = (y - NUOC) / .1 - b, m = [[.16, .05, .03], [.03, .07, .13], [.14, .1, .04], [.05, .09, .08], [.12, .12, .12]][Math.floor(bam(a, b + 9) * 5)], k = u < .04 || w < .08 ? .3 : .8 + .2 * Math.sin(u * 60); return m.map(v => v * k); } }
  { const g = NUOC + .3, cot = [.2, 2.6]; for (const c of cot) { if (o_(x, y, c - .035, NUOC, c + .035, g + .92)) return [.05, .035, .045]; for (let k = 1; k < 8; k++) for (const s of [-1, 1]) if (net(x, y, c, g + .9 - k * .02, c + s * k * .165, g, .0045)) return [.16, .1, .09]; } if (o_(x, y, -2.9, g - .02, 5.4, g + .018)) return [.045, .034, .046]; if (Math.abs(y - g - .035) < .009 && Math.abs(x) < 5.4 && x > -2.9 && ((x * 4 % 1) + 1) % 1 < .08) return [2.4, 1.6, .8]; if (y < g && x > -2.9 && x < 5.4 && Math.abs(((x / .8 % 1) + 1) % 1 - .5) < .03 && Math.abs(x - 1.4) > 1.3) return [.04, .03, .04]; }
  if (y < NUOC + .16 + .16 * nhieu(x * .5, 2) && y > NUOC) return [.16, .085, .1];
  return null;
};
const cang = (x, y) => { if (y > NUOC) return vatCang(x, y) || troiCang(x, y); const s = NUOC - y, g = .02 * Math.sin(y * 210 + 4 * nhieu(x * 3, y * 40)) * (1 + s * 3), yy = NUOC + s * 1.25 + g + .01, v = vatCang(x + g, yy), c = (v ? v.map(k => Math.min(k, .5)) : troiCang(x + g, yy)), k = .55 - s * .25 + .16 * nhieu(x * 5, y * 60); return [c[0] * k, c[1] * k + .004, c[2] * k + .012]; };

/* Thành phố về đêm: ba lớp nhà lùi dần, cửa sổ sáng tối khác nhau, tháp có đèn viền, trời tím than */
const dem = (x, y) => {
  const t = kep((y - 2.3) / 2.4); let c = tron([.13, .09, .24], [.012, .018, .055], Math.pow(t, .7)); const s = may(x * .5, y * 1.6); c = c.map((v, i) => v + [.03, .02, .06][i] * muot(.45, .8, s) * (1 - t)); if (bam(Math.floor(x * 42), Math.floor(y * 42)) > .9965 && y > 3.7) c = c.map(v => v + .35);
  for (const [lop, rong, thap, cao, mo] of [[0, .46, 2.55, 1.25, .55], [1, .62, 2.35, 1.35, .28], [2, .86, 2.1, 1.2, 0]]) {
    const i = Math.floor(x / rong + lop * .37), u = x / rong + lop * .37 - i, h = thap + cao * Math.pow(bam(i, lop * 7 + 1), 1.5), le = .04 + .08 * bam(i, lop + 3); if (u < le || u > 1 - le) continue; const dinh = h + (bam(i, 12 + lop) > .6 && Math.abs(u - .5) < .012 ? .2 : 0); if (y > dinh) continue;
    if (y > h) { c = [.05, .05, .08]; continue; } const nen = tron([.012, .016, .032], [.055, .045, .11], mo), cx = lop === 2 ? .062 : lop ? .05 : .04, cy = lop === 2 ? .075 : lop ? .058 : .046, a = Math.floor((u - le) * rong / cx), b = Math.floor((h - y) / cy), p = (u - le) * rong / cx - a, q = (h - y) / cy - b, r = bam(a + i * 31, b + lop * 57), tang = bam(b, i + 77) > .82; c = nen;
    if (p > .22 && p < .84 && q > .28 && q < .82 && (r > .6 || tang && r > .15)) { const m = bam(i, 21 + lop) > .55 ? [.52, .72, 1.05] : [1.1, .74, .36], k = (.35 + .8 * bam(a + 3, b * 5 + i)) * (1 - mo * .75); c = m.map((v, j) => nen[j] + v * k); }
    if (lop > 0 && h - y < .014 && bam(i, 40) > .5) c = bam(i, 41) > .5 ? [.25, .9, 1.7] : [1.4, .45, 1.5];
  }
  return c;
};

/* Vườn trong sương sớm: rừng nhiều lớp mờ dần, nắng xiên qua tán */
const vuon = (x, y) => {
  let c = tron([.3, .42, .3], [.62, .7, .5], muot(2.4, 4.4, y)); const nang = Math.exp(-((x + 4 + (y - 3) * .8) ** 2) / 9); c = c.map((v, i) => v + nang * [.42, .36, .16][i]);
  for (const [lop, mau, rong, day] of [[0, [.24, .35, .25], .7, .05], [1, [.12, .21, .13], 1.05, .085], [2, [.035, .07, .04], 1.7, .13]]) {
    const i = Math.floor(x / rong + lop * .43), g = (i + .5 - lop * .43 + (bam(i, lop) - .5) * .6) * rong, w = day * (.6 + .7 * bam(i, lop + 5)), e = x - g - .04 * Math.sin(y * 2.3 + i); if (Math.abs(e) < w * (1.15 - (y - 2.2) * .14)) c = mau.map(v => v * (.75 + .5 * kep(.5 - e / w * .5) + .2 * nhieu(x * 30, y * 5)));
    const la = may(x * (2.6 - lop * .5) + lop * 9, y * (3 - lop * .5) + lop * 4), n = .69 - .17 * muot(3.2 + lop * .22, 4.7, y) - .2 * muot(2.95 - lop * .16, 2.2, y); if (la > n) { const s = muot(n, n + .12, la), v = .8 + .9 * nhieu(x * 17, y * 17); c = tron(c, [mau[0] * 1.15 * v, mau[1] * 1.45 * v, mau[2] * .95 * v], s); }
  }
  const tia = Math.pow(kep(Math.sin((x + (y - 3) * .8) * 3.1) * .5 + .5), 3) * .1 * muot(2.3, 4, y); return [c[0] + tia, c[1] + tia, c[2] + tia * .6];
};

/* vl: màu vật đổi so với phòng gốc. den: màu đèn trần, màu khe đèn trên nóc tủ. troi: ánh sáng phía trước */
export const CANH = {
  goc: {},
  cang: { tranh: cang, vl: { san: { a: [.19, .172, .172], r: .16, f: .06 }, sanmo: { a: [.22, .18, .165] }, tuong: { a: [.2, .15, .14] }, dai: { a: [.7, .6, .5] }, mang: { a: [.06, .05, .05] }, xam: { a: [.33, .32, .33] } }, den: [[1.75, 1.5, 1.25], [2.3, 1.15, .45]], troi: [1.1, .92, .82] },
  dem: { tranh: dem, vl: { san: { a: [.055, .06, .095], r: .09, f: .075 }, sanmo: { a: [.08, .085, .13], r: .4 }, tuong: { a: [.09, .08, .16] }, dai: { a: [.42, .43, .52] }, mang: { a: [.09, .09, .14] } }, den: [[1.35, 1.4, 1.9], [1.5, .7, 2.6]], troi: [.75, .8, 1.15] },
  vuon: { tranh: vuon, vl: { san: { a: [.25, .185, .125], r: .3, f: .045, hoa: 'van' }, sanmo: { a: [.27, .2, .135], r: .6, hoa: 'van' }, tuong: { a: [.3, .21, .13], hoa: 'nan' }, dai: { a: [.62, .62, .56] }, mang: { a: [.05, .05, .045] }, denmo: { a: [.07, .085, .078] } }, den: [[2.05, 2.05, 1.85], [1.15, 1.9, 1.15]], troi: [1.2, 1.24, 1.12] },
};
