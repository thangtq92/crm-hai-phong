'use strict';
/* Điện thoại không reo: một ngày của chủ, trời đổi màu từ sáng tới tối, mặt trời đi ngang */
(() => {
  const { di, dat, len, $, e } = V, TROI = [[0, [255, 181, 154], [255, 243, 230]], [.3, [124, 198, 242], [255, 243, 230]], [.62, [124, 198, 242], [226, 241, 250]], [.82, [255, 150, 120], [255, 214, 190]], [1, [43, 42, 107], [82, 74, 150]]];
  const troi = k => { let i = 0; while (i < 3 && k > TROI[i + 1][0]) i++; const p = Math.min(1, (k - TROI[i][0]) / (TROI[i + 1][0] - TROI[i][0])), m = j => 'rgb(' + TROI[i][j].map((v, n) => Math.round(v + (TROI[i + 1][j][n] - v) * p)).join() + ')'; $('#troi').style.background = `linear-gradient(${m(1)}, ${m(2)})`; const cao = k > .2 && k < .7; /* giữa ngày mặt trời ở góc phải trên, không nằm sau tiêu đề */ dat('#nang', { x: cao ? 50 + (k - .28) * 200 : -620 + k * 900, y: cao ? -440 : Math.max(k < .5 ? 240 : -999, 380 - Math.sin(Math.min(1, k * 1.15) * Math.PI) * 720), o: k > .9 ? .95 : .85, s: k > .9 ? .6 : 1 }); };
  const ca = (i, a, b, k) => ({ id: 'ca' + i, tu: a, den: b, ve(t, T) { troi(k + (T - a) * .02); len(`#ca${i} .gio`, t, .02, 1e9, { xa: 40 }); len(`#ca${i} .cc`, t, .1); const v = di(t, .35, .8, 0, 1, e.nay); dat(`#ca${i} .cat`, { y: (1 - v) * 500, o: Math.min(1, v * 2), s: di(t, .8, 3, 1, 1.02, e.deu) }); } });
  V.phim({
    dai: 22, nhac: { nhip: 92, goc: 130.81, hop: [[0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 5]], trong: 2, tat: [] },
    tieng: [[3.2, 'vut', .6], [3.9, 'bam', .7], [4.5, 'bam', .6], [4.8, 'bam', .6], [5.1, 'bam', .6], [7.3, 'vut', .6], [8.6, 'vut', .5], [9, 'bam', .6], [11.5, 'vut', .5], [11.9, 'bam', .6], [14.4, 'vut', .5], [14.8, 'bam', .6], [17.4, 'vut', .6], [17.7, 'ting', .6], [19.2, 'bam', .9], [19.3, 'ting', .7]],
    canh: [
      { id: 'sang', tu: 0, den: 3.2, ve(t) { troi(t * .012); len('#sang .gio', t, -1); len('#h1', t, -1); dat('#dt', { r: 8, y: di(t, 2.8, 3.2, 0, -260, e.vao), s: di(t, 2.8, 3.2, 1, 1.3, e.vao) }); } },
      { id: 'lat', tu: 3.2, den: 8.6, ve(t) { troi(.05 + t * .012); len('#h2', t, .1, 4.05); len('#h2b', t, 4.3); const v = di(t, .05, .65, 0, 1, e.ra), u = di(t, 4.1, 4.6, 0, 1, e.vao); dat('#may', { y: (1 - v) * 900 + u * 1300, them: `perspective(2200px) rotateY(${(1 - v) * 90}deg)` }); V.$$('.vi').forEach((d, i) => len(d, t, 1.25 + i * .3)); } },
      ca(0, 8.6, 11.5, .28), ca(1, 11.5, 14.4, .52), ca(2, 14.4, 17.4, .76),
      { id: 'cuoi', tu: 17.4, den: 24, ve(t) { troi(1); dat('#nang', { o: 0 }); V.ket('#cuoi', t); } },
    ],
  });
})();
