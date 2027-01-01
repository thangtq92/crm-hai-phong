'use strict';
/* Hóa đơn chạy dài: giấy trồi lên khỏi máy in từng dòng, màn máy in trừ dần số tiền còn lại. 100 - 18 - 35 - 9 - 40 = -2 */
(() => {
  const { di, dat, len, chu, $, e } = V, IN = [.35, 3.4, 5.2, 7, 8.8, 11.2], TRU = [0, 18, 35, 9, 40, 0], CAO = [276, 400, 524, 648, 772, 1036];
  const truot = (n, t, a) => { const v = di(t, a, a + .4); dat(n, { x: (1 - v) * 700, o: v }); };
  V.phim({
    dai: 24.4, nhac: { nhip: 112, goc: 164.81, hop: [[0, 7, 10, 15], [-2, 5, 8, 12], [-4, 3, 8, 12], [-5, 2, 7, 11]], trong: 1, tat: [[10.6, 13.3]] },
    tieng: [...IN.flatMap((a, i) => [[a, 'in', i === 5 ? 1 : .8], [a + .34, 'in', .6]]), [.95, 'ting', .7], [11.95, 'bum', 1.3], [11.98, 'xuong', .8], [13.4, 'giay', 1.2], [13.45, 'vut', .7], [14.05, 'bam', .7], [17.3, 'vut', .6], [17.7, 'bam', .7], [17.95, 'bam', .7], [21.1, 'vut', .7], [21.4, 'bum', .6], [22.88, 'bam', .9], [22.98, 'ting', .7]],
    canh: [
      { id: 'in', tu: 0, den: 13.75, ve(t) {
        let cao = 170, con = 100; IN.forEach((a, i) => { const p = Math.min(1, Math.max(0, (t - a) / .62)), b = Math.floor(p * 8) / 8; cao += (CAO[i] - (i ? CAO[i - 1] : 170)) * b; con -= TRU[i] * di(t, a + .45, a + 1.05, 0, 1, e.hai); });
        const xe = di(t, 13.4, 13.75, 0, 1, e.vao), rung = t > 11.95 && t < 12.4 ? Math.sin(t * 90) * 14 * (12.4 - t) * 2 : 0; dat('#giay', { x: rung, y: 1318 - cao - xe * 1900, r: -xe * 9 }); dat('#may', { x: rung, y: xe * 700 });
        chu('#so', V.so(con * 1e6) + 'đ'); $('#so').style.color = con < 0 ? '#ff5a3c' : '#fff'; len('#h1', t, -1, 3.3); len('#h1b', t, 3.6, 10.9);
      } },
      { id: 'crm', tu: 13.75, den: 17.3, ve(t) { len('#h2', t, .02); truot('#a1', t, .25); len('#h3', t, .4, 1e9, { nhanh: .3 }); len('#h4', t, .6, 1e9, { nhanh: .3 }); } },
      { id: 'camp', tu: 17.3, den: 21.1, ve(t) { len('#h5', t, .02); for (let i = 0; i < 4; i++) truot('#o' + i, t, .2 + i * .1); len('#h6', t, .5, 1e9, { nhanh: .3 }); } },
      { id: 'cuoi', tu: 21.1, den: 26, ve: t => V.ket('#cuoi', t) },
    ],
  });
})();
