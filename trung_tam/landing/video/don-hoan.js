'use strict';
/* Góc kho hàng hoàn: thùng rơi xếp đống, hai phiếu cùng một số, CRM báo trước khi gói */
(() => {
  const { di, dat, len, bat, $, e } = V, T = [[70, 1420, -2, 0], [500, 1428, 1.5, .28], [270, 1118, -1, .62], [-60, 1122, 3, .9], [620, 1130, -3, 1.15], [110, 812, 2, 1.5], [500, 824, -2, 1.8]];
  V.phim({
    dai: 20.4, nhac: { nhip: 108, goc: 155.56, hop: [[0, 3, 7, 12], [0, 3, 8, 12], [-2, 3, 7, 10], [-5, 2, 5, 11]], trong: 1, tat: [[7.5, 8.9]] },
    tieng: [...T.map(x => [.92 + x[3], 'bum', .8]), [3.8, 'vut', .8], [4.1, 'giay', 1], [5.4, 'giay', 1], [6.3, 'tich', .8], [6.7, 'tich', .8], [7.5, 'bum', 1], [8.9, 'vut', .8], [9.5, 'bam', .7], [10.7, 'ting', .8], [12.3, 'bum', 1.3], [15.9, 'vut', .7], [16.2, 'bum', .7], [17.7, 'bam', .9], [17.8, 'ting', .7]],
    canh: [
      { id: 'kho', tu: 0, den: 3.8, ve(t) { len('#h1', t, -1); T.forEach(([x, y, r, a], i) => { const v = di(t - .5, a, a + .42, 0, 1, e.vao), n = t - .5 - a - .42; $('#t' + i).style.left = x + 'px'; $('#t' + i).style.top = y + 'px'; dat('#t' + i, { y: (1 - v) * -1700 + (n > 0 && n < .2 ? -Math.sin(n / .2 * Math.PI) * 26 : 0), r: r + (1 - v) * 14 }); }); dat('#kho', { s: di(t, 0, 3.8, 1, 1.03, e.deu) }); } },
      { id: 'phieu', tu: 3.8, den: 8.9, ve(t) { len('#h2', t, .02); for (const [p, a, r] of [['#p1', .25, -2], ['#p2', 1.55, 1.5]]) { const v = di(t, a, a + .4); dat(p, { x: (1 - v) * 1200, r: r + (1 - v) * 10 }); } ['#p1 em', '#p2 em'].forEach((s, i) => { $(s).style.backgroundSize = di(t, 2.5 + i * .4, 2.85 + i * .4, 0, 100) + '% 52%'; }); bat('#h3', t, 3.68); } },
      { id: 'crm', tu: 8.9, den: 15.9, ve(t) { len('#h4', t, .02); const v = di(t, .5, .95, 0, 1, e.nay); dat('#a1', { y: (1 - v) * 500, o: Math.min(1, v * 2) }); const k = di(t, 1.75, 2.1); dat('#khoanh', { s: 1.9 - k * .9, o: k, r: -4 }); const m = di(t, 3.2, 3.42, 0, 1, e.vao); dat('#tem', { s: 2.4 - 1.4 * m, o: m, r: -5, x: t > 3.42 && t < 3.7 ? Math.sin(t * 90) * 8 : 0 }); } },
      { id: 'cuoi', tu: 15.9, den: 23, ve: t => V.ket('#cuoi', t) },
    ],
  });
})();
