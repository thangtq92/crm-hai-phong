'use strict';
/* Khung dựng video theo thời gian: mọi hình tính từ t (giây), không dùng đồng hồ thật, nên chụp lại lần nào cũng giống nhau. xuat.cjs gọi V.toi(t) rồi chụp từng khung hình.
   V.phim({dai, canh: [{id, tu, den, ve(p, t)}], tieng: [[giây, loại, độ lớn]]})   p: giây tính từ đầu cảnh
   Mở tệp html bằng trình duyệt để xem thử: phím cách chạy, dừng; ?t=7.5 đứng ở giây đó */
const V = {
  e: { ra: x => 1 - (1 - x) ** 3, vao: x => x ** 3, hai: x => x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2, nay: x => { const c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2; }, deu: x => x },
  /* giá trị đi từ x tới y trong khoảng giây a..b */
  di: (t, a, b, x = 0, y = 1, e = V.e.ra) => { const p = Math.min(1, Math.max(0, (t - a) / (b - a || 1e-6))); return x + (y - x) * e(p); },
  $: s => document.querySelector(s), $$: s => [...document.querySelectorAll(s)],
  /* đặt vị trí: {x, y, s (to nhỏ), r (độ), o (mờ), them (chuỗi transform)} */
  dat: (el, { x = 0, y = 0, s = 1, r = 0, o = 1, them = '' } = {}) => { el = typeof el === 'string' ? V.$(el) : el; if (!el) throw new Error('Thiếu phần tử'); el.style.transform = `translate(${x}px, ${y}px) rotate(${r}deg) scale(${s}) ${them}`; el.style.opacity = o; },
  /* chữ trồi lên từ giây a, lặn ở giây b (bỏ b thì ở lại) */
  len: (el, t, a, b = 1e9, { xa = 60, nhanh = .45 } = {}) => { const v = V.di(t, a, a + nhanh), h = V.di(t, b, b + .25, 0, 1, V.e.vao); V.dat(el, { y: (1 - v) * xa - h * 30, o: v * (1 - h) }); },
  chu: (el, s) => { el = typeof el === 'string' ? V.$(el) : el; if (el.textContent !== s) el.textContent = s; },
  so: n => Math.round(n).toLocaleString('vi-VN'),
  /* <div class="cat" data-o="x y rộng cao" data-rong="870"><img></div>: cắt một góc của ảnh màn hình, phóng cho vừa bề rộng */
  cat: d => { const [x, y, w, h] = d.dataset.o.split(' ').map(Number), k = d.dataset.rong / w, i = d.firstElementChild; d.style.width = w * k + 'px'; d.style.height = h * k + 'px'; i.style.cssText = `position:absolute;width:${i.naturalWidth * k}px;left:${-x * k}px;top:${-y * k}px`; },
  /* nhãn bấm tem, bật ra với độ nảy */
  bat: (el, t, a, { r = 0, nhanh = .38 } = {}) => { const v = V.di(t, a, a + nhanh, 0, 1, V.e.nay); V.dat(el, { s: Math.max(.01, v), o: Math.min(1, v * 3), r }); },
  /* cảnh cuối dùng chung: .hieu, .loi, .nut, .nho, .ghi nằm trong cảnh s */
  ket: (s, t) => { V.len(s + ' .hieu', t, .05); V.len(s + ' .loi', t, .28); const v = V.di(t, .75, 1.15, 0, 1, V.e.nay), n = V.di(t, 1.78, 1.86) * (1 - V.di(t, 1.92, 2.15)); V.dat(s + ' .nut', { s: Math.max(.01, v) * (1 - n * .07) * (1 + .018 * Math.sin(Math.max(0, t - 2.2) * 5)), o: Math.min(1, v * 2) }); V.len(s + ' .nho', t, 1.05); V.dat(s + ' .ghi', { o: V.di(t, .6, 1) * .9 }); },
  phim(p) { V.p = p; addEventListener('load', async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => { throw new Error('Thiếu ảnh ' + i.src); }))); V.$$('.cat').forEach(V.cat); V.san = true; const q = new URLSearchParams(location.search); V.toi(+q.get('t') || 0); let chay = 0, goc = 0, luc = +q.get('t') || 0; const b = n => { if (!chay) return; luc = (goc += 0, (n - chay) / 1000) % p.dai; V.toi(luc); requestAnimationFrame(b); }; addEventListener('keydown', e => { if (e.code === 'Space') { if (chay) chay = 0; else { chay = performance.now() - luc * 1000; requestAnimationFrame(b); } } }); }); },
  toi(t) { for (const c of V.p.canh) { const mo = t >= c.tu && t < c.den; V.$('#' + c.id).classList.toggle('mo', mo); if (mo) c.ve(t - c.tu, t); } },
};
