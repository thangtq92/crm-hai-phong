'use strict';
/* Màn Văn phòng, phần nhận diện: đồng phục theo mùa và ấn phẩm in, theo Cẩm nang thương hiệu Hải Phong Global.
   Màu gốc: Biển sâu #0D2B4D, Sóng #2C5D91, Bình minh #C99D3E. Màu phụ: Trời #4FA3FF, Biển #2F7FD0, Sương #EAF4FF, Đá #41587A. Màu nội thất ở VP.MAU (vp-do.js). */
(() => {
  const VP = window.VP, NAVY = '#0D2B4D', SONG = '#2C5D91', VANG = '#C99D3E', TROI = '#4FA3FF', BIEN = '#2F7FD0', SUONG = '#EAF4FF', DA = '#41587A';
  /* ---------- Đồng phục ----------
     loai: 0 sơ mi trắng, 1 vest navy áo trong trắng, 2 áo gió vai xanh trời, 3 áo phông navy. Màu vải là giá trị tuyến tính cho máy vẽ */
  const VAI = { trang: [.8, .82, .85], navy: [.0085, .024, .062], gio: [.0075, .021, .054], than: [.017, .021, .03], den: [.012, .012, .015], be: [.5, .42, .31] };
  const MUA = t => t >= 11 || t <= 3 ? 'dong' : t === 4 || t === 10 ? 'giao' : 'he';
  VP.TEN_DO = ['Sơ mi trắng', 'Vest navy', 'Áo gió', 'Áo phông navy']; VP.TEN_MUA = { dong: 'mùa đông', giao: 'giao mùa', he: 'mùa hè' }; VP.muaCua = MUA;
  /* Giám đốc, Lễ tân mặc vest quanh năm. Mùa đông và giao mùa cả công ty mặc vest; riêng Vận hành cứ ba người có một người mặc áo gió để đi kho. Mùa nóng: sơ mi, Vận hành áo phông */
  VP.dongPhuc = (ph, nu, thang, h = 0) => {
    const m = MUA(thang), loai = ph === 'gd' || ph === 'le' ? 1 : m === 'he' ? ph === 'vh' ? 3 : 0 : ph === 'vh' && Math.floor(h * 50) % 3 === 0 ? 2 : 1;
    return { loai, ao: [VAI.trang, VAI.navy, VAI.gio, VAI.navy][loai], quan: loai === 3 ? VAI.be : loai === 2 || nu ? VAI.den : loai === 1 ? VAI.navy : VAI.than };
  };

  /* ---------- Nét riêng theo ảnh đại diện ----------
     Chỉ đọc màu da, màu tóc, tóc dài hay gọn từ ảnh ngay trên máy người xem để nhân vật giống người thật hơn. Không dán ảnh lên mặt, không gửi ảnh đi đâu */
  const sac = new Map(), tt = v => (v / 255) ** 2.2, giua = (a, k = .5) => a.sort((p, q) => p[0] + p[1] + p[2] - q[0] - q[1] - q[2])[a.length * k | 0], kep = (v, a, b) => Math.max(a, Math.min(b, v));
  VP.sacAnh = (u, o) => {
    const khoa = u + (o || ''); if (!sac.has(khoa)) sac.set(khoa, new Promise(xong => {
      const e = new Image(); e.onerror = () => xong(null); e.onload = () => { try {
        const n = 48, c = document.createElement('canvas'), g = c.getContext('2d', { willReadFrequently: true }); c.width = c.height = n; const [a, b, w, h] = o ? [o[0] * e.width, o[1] * e.height, o[2] * e.width, o[3] * e.height] : [0, 0, e.width, e.height]; g.drawImage(e, a, b, w, h, 0, 0, n, n); const d = g.getImageData(0, 0, n, n).data;
        const lay = (x0, y0, x1, y1, loc) => { const r = []; for (let y = y0 * n | 0; y < y1 * n; y++) for (let x = x0 * n | 0; x < x1 * n; x++) { const i = (y * n + x) * 4, p = [d[i], d[i + 1], d[i + 2]]; if (d[i + 3] > 200 && loc(p)) r.push(p); } return r; }, laDa = ([r, g_, b_]) => r > 95 && r > g_ && g_ > b_ * .92 && r - b_ > 18 && r - b_ < 130, toi = p => p[0] + p[1] + p[2] < 300;
        const da = lay(.3, .25, .7, .7, laDa), toc = lay(.25, .02, .75, .35, toi); if (da.length < 60) return xong(null); // không thấy mặt thì giữ nét mặc định
        const m = giua(da, .6), t = toc.length > 25 ? giua(toc) : null, D = m.map(tt), sang = .72 / Math.max(.3, D[0]), canh = lay(.12, .55, .3, .85, toi).length + lay(.7, .55, .88, .85, toi).length;
        xong({ da: [.72, kep(D[1] * sang, .40, .50), kep(D[2] * sang, .28, .38)], toc: t ? t.map((v, i) => kep(tt(v) * .55, [.01, .008, .007][i], [.11, .06, .035][i])) : [.018, .012, .01], dai: t ? canh > 90 : null });
      } catch { xong(null); } }; e.src = u; })); return sac.get(khoa);
  };

  /* ---------- Ấn phẩm ---------- */
  /* Sóng điểm: các ô vuông bo góc xếp thành ba dải sóng, nhạt ở trên, navy ở dưới, vài ô vàng ở đỉnh sóng */
  VP.songDiem = (g, x, y, w, h, o, hat = 3, day = .5) => {
    const r = VP.rd(hat), n = Math.ceil(w / o), m = Math.ceil(h / o), dai = [[TROI, .0, .30], [BIEN, .24, .3], ['#173F6E', .52, .34]];
    for (let i = 0; i < n; i++) for (const [mau, tu, day_] of dai) {
      const u = i / n, dinh = 1 - day + day * (tu + .20 * (1 - u) + .07 * Math.sin(u * 7 + tu * 9)), ro = Math.min(1, .16 + u * 1.25);
      for (let j = 0; j < m; j++) { const v = (j / m - dinh) / (day * day_); if (v < -.22 || v > 1.12) continue; const mep = v < 0 ? 1 + v * 4 : v > .85 ? 1 - (v - .85) * 3 : 1; if (r() > mep) continue; const c = o * (.86 - (1 - mep) * .5), vang = v < .14 && r() < .05; g.globalAlpha = ro * (.7 + r() * .3); g.fillStyle = vang ? '#E8B244' : mau; g.beginPath(); g.roundRect(x + i * o + (o - c) / 2, y + j * o + (o - c) / 2, c, c, c * .2); g.fill(); }
    }
    g.globalAlpha = 1;
  };
  /* Hai bản logo lấy nguyên nét từ tệp gốc: ngang bản màu và dọc bản trắng (nhuộm một màu để dập nhũ) */
  const NGANG = [22, 10, 980, 261], DOC = [22, 300, 480, 299], HINH = [22, 10, 262, 261];
  const logo = (g, A, o, x, y, w, k = 1) => g.drawImage(A.nd, ...o, x, y, w, w * o[3] / o[2] * k);
  const nhuom = (A, o, mau) => { const c = document.createElement('canvas'); c.width = o[2]; c.height = o[3]; const g = c.getContext('2d'); g.drawImage(A.nd, ...o, 0, 0, o[2], o[3]); g.globalCompositeOperation = 'source-in'; g.fillStyle = mau; g.fillRect(0, 0, o[2], o[3]); return c; };
  /* Mười hai ô 256 x 340, ô thứ i là hình số i + 5 trong vp-to.js. DO.an ở vp-do.js dán lên đồ vật */
  VP.anPham = (g, A) => {
    const chu = (t, x, y, co, m = NAVY, d = 700) => { g.fillStyle = m; g.font = `${d} ${co}px "Be Vietnam Pro",system-ui,sans-serif`; g.textAlign = 'left'; g.fillText(t, x, y); }, nen = m => { g.fillStyle = m; g.fillRect(0, 0, 256, 340); }, ke = (y0, n, b = 15) => { g.fillStyle = '#CFE0F3'; for (let i = 0; i < n; i++) if (i % 5 !== 4) g.fillRect(24, y0 + i * b, i % 5 === 3 ? 120 : 208, 3); };
    const nhu = nhuom(A, DOC, '#D9AE4F');
    const O = [
      () => { nen('#1D4676'); g.drawImage(nhu, 48, 120, 160, 100); }, // 5 sổ navy, logo dập nhũ
      () => { nen('#FDFEFF'); logo(g, A, NGANG, 20, 20, 104); chu('Báo cáo tuần', 24, 88, 17); ke(108, 11); VP.songDiem(g, 0, 250, 256, 90, 6, 4, .75); }, // 6 giấy tiêu đề
      () => { nen('#F4F9FF'); logo(g, A, NGANG, 20, 22, 118); chu('Hồ sơ', 22, 112, 38); chu('năng lực', 22, 154, 38); VP.songDiem(g, 0, 170, 256, 170, 8, 9, .85); g.fillStyle = VANG; g.fillRect(0, 0, 4, 340); }, // 7 hồ sơ năng lực
      () => { nen('#FFFFFF'); logo(g, A, HINH, 28, 70, 200); }, // 8 biểu tượng trên cốc, nhãn thùng
      () => { nen('#FFFFFF'); logo(g, A, NGANG, 40, 46, 150); VP.songDiem(g, 60, 80, 196, 72, 6, 5, .8); g.save(); g.translate(0, 170); nen('#FFFFFF'); logo(g, A, NGANG, 18, 22, 100); VP.songDiem(g, 90, 70, 166, 100, 6, 6, .8); g.restore(); }, // 9 trên: danh thiếp, dưới: phong bì
      () => { g.save(); g.scale(1, 340 / 576); g.fillStyle = '#F7FBFF'; g.fillRect(0, 0, 256, 576); logo(g, A, NGANG, 26, 34, 150); chu('Một hệ thống,', 26, 150, 27); chu('mọi màn hình', 26, 186, 27); g.fillStyle = VANG; g.fillRect(26, 206, 46, 4); VP.songDiem(g, 0, 230, 256, 346, 11, 7, .9); g.restore(); }, // 10 màn đứng .8 x 1.8 m
      () => { nen(NAVY); g.save(); g.beginPath(); g.rect(0, 0, 256, 340); g.clip(); for (let i = 0; i < 9; i++) { const a = Math.PI + (i + .5) / 9 * Math.PI; for (let k = 5; k < 26; k++) { const c = 2 + k * .22; g.globalAlpha = 1 - k / 28; g.fillStyle = '#E3B24E'; g.beginPath(); g.arc(128 + Math.cos(a) * k * 9, 226 + Math.sin(a) * k * 9, c, 0, 7); g.fill(); } } g.globalAlpha = 1; for (let k = 0; k < 4; k++) for (let i = 0; i < 26; i++) { g.fillStyle = ['#FFFFFF', TROI, BIEN, SONG][k]; g.beginPath(); g.roundRect(i * 10, 244 + k * 24 + Math.sin(i * .5 + k) * 6, 7, 7, 2); g.fill(); } g.restore(); }, // 11 tranh bình minh
      () => { nen('#FBFDFF'); VP.songDiem(g, 0, 40, 256, 300, 10, 12, .95); }, // 12 tranh sóng điểm
      () => { nen(SUONG); const h = [3, 5, 4, 7, 6, 9, 8, 12]; h.forEach((n, i) => { for (let j = 0; j < n; j++) { g.fillStyle = i === 7 && j === n - 1 ? VANG : ['#A9D2FF', TROI, BIEN, SONG, NAVY][Math.min(4, i * .62 | 0)]; g.beginPath(); g.roundRect(24 + i * 27, 292 - j * 21, 21, 16, 3); g.fill(); } }); }, // 13 tranh nhịp ô
      () => { nen('#FFFFFF'); const c = document.createElement('canvas'); c.width = 34; c.height = 34; const q = c.getContext('2d'); q.drawImage(A.nd, ...HINH, 0, 0, 34, 34); const d = q.getImageData(0, 0, 34, 34).data; for (let i = 0; i < 34; i++) for (let j = 0; j < 34; j++) { const k = (j * 34 + i) * 4; g.fillStyle = d[k + 3] > 90 ? j < 19 ? VANG : SONG : '#EEF4FA'; g.beginPath(); g.roundRect(9 + i * 7, 48 + j * 7, 5.6, 5.6, 1.4); g.fill(); } }, // 14 tranh logo ô
      () => { nen('#FFFFFF'); g.fillStyle = NAVY; g.fillRect(0, 0, 256, 92); g.drawImage(A.logo, 26, 28, 140, 140 * A.logo.height / A.logo.width); for (let j = 0; j < 5; j++) for (let i = 0; i < 7; i++) { g.fillStyle = i > 4 ? '#CFE0F3' : DA; g.globalAlpha = j === 4 && i > 3 ? 0 : 1; g.beginPath(); g.roundRect(24 + i * 31, 122 + j * 40, 16, 12, 3); g.fill(); } g.globalAlpha = 1; g.strokeStyle = VANG; g.lineWidth = 4; g.strokeRect(80, 234, 28, 28); }, // 15 lịch để bàn
      () => { nen('#143A66'); g.drawImage(nhu, 58, 130, 140, 87); g.fillStyle = VANG; g.fillRect(244, 0, 5, 340); }, // 16 bìa hồ sơ navy
    ];
    O.forEach((f, i) => { g.save(); g.translate(i % 8 * 256, 1260 + (i >> 3) * 350); g.beginPath(); g.rect(0, 0, 256, 340); g.clip(); f(); g.restore(); });
    g.drawImage(A.logo, 22, 1964, 292, 78); // logo chữ trắng in trên áo gió, áo phông
  };
})();
