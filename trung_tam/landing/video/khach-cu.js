'use strict';
/* Bóc lịch: tờ lịch bóc dần tới ngày 60, rồi dán ngược về ngày 25 */
(() => {
  const { di, dat, len, $, e } = V, BOC = { 1: 2.6, 7: 4.3, 25: 6.1, 40: 7.7 }, LUI = { 40: 10.05, 25: 10.4 };
  V.phim({
    dai: 18, nhac: { nhip: 100, goc: 174.61, hop: [[0, 4, 7, 11], [-3, 0, 4, 9], [-7, -3, 0, 5], [-5, -1, 2, 7]], trong: 1, tat: [[7.9, 9.9]] },
    tieng: [[.1, 'bum', .5], ...Object.values(BOC).map(a => [a, 'giay', 1.3]), [8.05, 'bum', .9], [8.1, 'xuong', .7], ...Object.values(LUI).map(a => [a, 'giay', .9]), [10.75, 'ting', .9], [11.9, 'vut', .7], [12.5, 'bam', .7], [14.6, 'vut', .7], [14.9, 'bum', .6], [16.4, 'bam', .9], [16.5, 'ting', .7]],
    canh: [
      { id: 'lich', tu: 0, den: 11.9, ve(t) {
        for (const n of [1, 7, 25, 40]) { const p = di(t, BOC[n], BOC[n] + .6, 0, 1, e.vao), l = LUI[n] ? di(t, LUI[n], LUI[n] + .35, 0, 1) : 0, k = p * (1 - l), h = n % 2 ? 1 : -1; dat('#n' + n, { x: k * 620 * h, y: k * 1500, r: k * 42 * h, o: k > .99 ? 0 : 1, them: `perspective(1600px) rotateX(${Math.min(1, k * 2.2) * -38}deg)` }); }
        const r = t > 8.05 && t < 8.5 ? Math.sin(t * 90) * 12 * (8.5 - t) * 2 : 0; dat('#n60', { x: r }); const z = di(t, 10.8, 11.3, 0, 1, e.nay); dat('#lich', { s: 1 + z * .03 });
      } },
      { id: 'crm', tu: 11.9, den: 14.6, ve(t) { len('#h2', t, .02); const v = di(t, .45, .95, 0, 1, e.nay); dat('#a1', { y: (1 - v) * 400, o: Math.min(1, v * 2) }); len('#h3', t, .95); } },
      { id: 'cuoi', tu: 14.6, den: 20, ve: t => V.ket('#cuoi', t) },
    ],
  });
})();
