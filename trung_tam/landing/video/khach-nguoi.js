'use strict';
/* Ly cà phê nguội: nền nguội từ đỏ sang xanh theo giờ khách phải chờ */
(() => {
  const { di, dat, len, chu, $, $$, e } = V, MAU = [[229, 52, 29], [240, 122, 78], [214, 150, 132], [126, 158, 184], [72, 118, 156]];
  const nen = k => { const i = Math.min(3, Math.floor(k * 4)), p = k * 4 - i; $('#nen').style.background = `rgb(${MAU[i].map((v, j) => Math.round(v + (MAU[i + 1][j] - v) * p)).join()})`; };
  const khoi = (t, o) => { $$('#khoi path').forEach((p, i) => { const x = 210 + i * 115, a = s => 26 * Math.sin(t * 3.2 + i * 1.7 + s); p.setAttribute('d', `M${x} 215C${x + a(0)} 165 ${x + a(1.6)} 120 ${x + a(2.8)} 70`); p.style.opacity = o * (.55 + .3 * Math.sin(t * 2.6 + i * 2)); }); };
  const MOC = [[3, 542, ''], [3.5, 660, 'Đang bận, lát gọi.'], [5, 840, 'Ăn trưa xong đã.'], [6.5, 1020, 'Ơ, khách này ai giữ?']];
  V.phim({
    dai: 20, nhac: { nhip: 104, goc: 146.83, hop: [[0, 7, 12, 16], [-3, 4, 9, 12], [-7, 0, 5, 9], [-5, 2, 7, 11]], trong: 1, tat: [[8.1, 9.9]] },
    tieng: [[.25, 'bao', .9], [3.05, 'vut', .7], [3.5, 'tich', .8], [3.7, 'tich', .6], [5, 'tich', .8], [5.2, 'tich', .6], [6.5, 'tich', .8], [6.7, 'tich', .6], [8.15, 'bam', .6], [8.75, 'bam', .8], [9.5, 'xuong', .8], [10.6, 'vut', .9], [10.95, 'bum', .6], [13.35, 'bam', 1], [13.5, 'ting', .8], [14.4, 'vut', .4], [16.6, 'vut', .7], [16.9, 'bum', .7], [18.4, 'bam', .9], [18.5, 'ting', .7]],
    canh: [
      { id: 'ban', tu: 0, den: 8, ve(t) {
        const lanh = di(t, 3.3, 7.4, 0, 1, e.deu); nen(lanh); khoi(t, 1 - di(t, 3.4, 5.6, 0, 1, e.deu));
        $('#nuoc').setAttribute('fill', `rgb(${Math.round(91 - 40 * lanh)},${Math.round(44 - 4 * lanh)},${Math.round(20 + 22 * lanh)})`);
        dat('#ly', { y: di(t, 3, 3.6, 0, -40), s: di(t, 0, 8, 1, 1.06, e.deu) }); const v = di(t, .2, .65, 0, 1, e.nay); dat('#tin', { y: (1 - v) * 220 + di(t, 2.9, 3.3, 0, -60, e.vao), o: Math.min(1, v * 2) * (1 - di(t, 2.9, 3.2)), r: t > .65 && t < 1.15 ? Math.sin(t * 60) * 1.1 * (1.15 - t) * 2 : 0 });
        dat('#c1', { o: 1 - di(t, 2.85, 3.1), y: di(t, 2.85, 3.1, 0, -50, e.vao) });
        let i = 0; while (i < 3 && t >= MOC[i + 1][0]) i++; const cu = MOC[Math.max(0, i - 1)], m = i ? di(t, MOC[i][0], MOC[i][0] + .55, cu[1], MOC[i][1], e.hai) : 542, g = Math.floor(m / 60), p = Math.floor(m % 60);
        chu('#gio', `${g}:${String(p).padStart(2, '0')}`); len('#gio', t, 3.05); chu('#ly-do', MOC[i][2]); if (i) len('#ly-do', t, MOC[i][0] + .25, MOC[i + 1]?.[0] - .22 || 1e9); else dat('#ly-do', { o: 0 });
      } },
      { id: 'mat', tu: 8, den: 10.8, ve(t) {
        $('#nen').style.background = '#cfe3f1'; for (const [b, a] of [['#b1', .12], ['#b2', .72]]) { const v = di(t, a, a + .32, 0, 1, e.nay); dat(b, { s: Math.max(.01, v), o: Math.min(1, v * 3) }); } len('#c2', t, 1.4);
      } },
      { id: 'lai', tu: 10.8, den: 16.6, ve(t) {
        $('#nen').style.background = '#ffffff'; len('#c3', t, .02, 1.45, { nhanh: .35 });
        const v = di(t, 1.45, 2.05), z = di(t, 2.1, 2.7, 0, 1, e.hai) * (1 - di(t, 3.5, 4, 0, 1, e.hai)); dat('#may', { y: (1 - v) * 1400 + z * 240, x: -z * 60, s: 1 + z * .42, r: (1 - v) * 5 });
        len('#d1', t, 1.7, 3.45); len('#d2', t, 3.75);
        /* nút Gọi trong ảnh ở 85,2% bề ngang, 626/1280 chiều cao */
        const px = 190 + 14 + 612 * .852, py = 500 + 14 + 612 / 624 * 626, ox = 190 + 320, oy = 500 + 524, x = ox + (px - ox) * (1 + z * .42) - z * 60, y = oy + (py - oy) * (1 + z * .42) + z * 240 + (1 - v) * 1400, b = di(t, 2.55, 2.85, 0, 1, e.hai), nhan = di(t, 2.5, 2.57, 0, 1) * (1 - di(t, 2.62, 2.8));
        $('#tay').style.left = x - 40 + 'px'; $('#tay').style.top = y + 8 + 'px'; dat('#tay', { x: di(t, 2, 2.45, 300, 0), y: di(t, 2, 2.45, 500, 0), s: 1.25 - nhan * .2, o: di(t, 1.95, 2.1) * (1 - di(t, 3.1, 3.35)) });
        $('#vong').style.left = x + 'px'; $('#vong').style.top = y + 'px'; dat('#vong', { s: .4 + b * 1.9, o: t > 2.55 ? 1 - b : 0 });
      } },
      { id: 'cuoi', tu: 16.6, den: 21, ve(t) {
        nen(0); V.ket('#cuoi', t);
      } },
    ],
  });
})();
