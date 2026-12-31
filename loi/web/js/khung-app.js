'use strict';
/* Khung như ứng dụng, dùng chung cho mọi dự án và Trung tâm: nút Chat cố định góc trên bên phải, và trên điện thoại thì menu bên trái
   thành ngăn trượt ra từ mép trái, tên màn thay logo khi cuộn, chạm lại thẻ đang mở để về đầu. App.mo gọi App.khungApp ngay sau khi vẽ khung */
(() => {
  const goc = () => $('.khung'), dangMo = () => !!goc()?.classList.contains('mo-ben'), HTML = document.documentElement; let tu = null;

  /* ---------- Ngăn menu trên điện thoại ---------- */
  App.nganMo = dangMo;
  App.ngan = mo => {
    const g = goc(); if (!g || mo === dangMo() || mo && !dienThoai()) return;
    if (mo) tu = document.activeElement;
    const b = $('.ben', g); b.style.transform = ''; g.classList.toggle('mo-ben', mo);
    for (const p of [$('.phai', g), $('.duoi', g)]) if (p) p.inert = mo; /* phía sau không bấm trúng, trình đọc màn hình cũng bỏ qua */
    $('[data-mo-ngan]', g)?.setAttribute('aria-expanded', String(mo));
    if (mo) { $('a.muc[aria-current]', b)?.scrollIntoView({ block: 'nearest' }); $('#gon', b)?.focus({ preventScroll: true }); } else if (tu?.isConnected) tu.focus({ preventScroll: true });
    setTimeout(lopHop, 30); /* nút Lùi, vuốt mép iPhone: đóng ngăn chứ không rời màn (core.js) */
  };
  /* Vuốt sang trái để đóng, ngăn đi theo ngón tay */
  const vuot = b => {
    let c = null;
    b.addEventListener('touchstart', e => { const t = e.touches[0]; c = dangMo() && e.touches.length === 1 ? { x: t.clientX, y: t.clientY, dx: 0, luc: performance.now() } : null; }, { passive: true });
    b.addEventListener('touchmove', e => {
      if (!c) return;
      const dx = e.touches[0].clientX - c.x, dy = e.touches[0].clientY - c.y;
      if (!c.keo) { if (Math.hypot(dx, dy) < 8) return; if (dx > 0 || Math.abs(dy) >= -dx) { c = null; return; } c.keo = true; b.style.transition = 'none'; }
      c.dx = Math.min(0, dx); b.style.transform = `translateX(${c.dx}px)`;
    }, { passive: true });
    for (const ev of ['touchend', 'touchcancel']) b.addEventListener(ev, () => {
      const k = c; c = null; if (!k?.keo) return;
      b.style.transition = ''; const nhanh = -k.dx / (performance.now() - k.luc) > .5;
      requestAnimationFrame(() => { b.style.transform = ''; if (ev === 'touchend' && (k.dx < -b.offsetWidth * .3 || nhanh && k.dx < -30)) App.ngan(false); });
    });
  };
  /* Thu gọn còn biểu tượng chỉ có trên máy tính; xoay máy, kéo cửa sổ qua mức 860px thì trả lại đúng như trước */
  const theoMay = () => {
    const g = goc(); if (!g) return;
    if (dienThoai()) { if (g.classList.contains('gon')) { g.dataset.gonMay = '1'; g.classList.remove('gon'); } }
    else { App.ngan(false); if (g.dataset.gonMay) { delete g.dataset.gonMay; g.classList.add('gon'); } }
  };
  matchMedia('(max-width: 860px)').addEventListener('change', theoMay);

  App.khungApp = () => {
    const g = goc(), tren = $('.tren', g), ben = $('.ben', g); if (!tren || !ben) return;
    tren.insertAdjacentHTML('afterbegin', String(html`<button type="button" class="nut-icon nut-ngan" data-mo-ngan aria-expanded="false" aria-label="Mở menu" title="Mở menu">${icon('menu')}</button>`));
    const coChat = !!$('[data-nav="chat-nb"]', g); HTML.classList.toggle('co-chat', coChat);
    if (coChat) tren.insertAdjacentHTML('beforeend', String(html`<a class="nut-chat" href="#chat-nb" data-nav="chat-nb" aria-label="Chat nội bộ">${icon('chat')}<span>Chat</span><em data-dem="chat-nb"></em></a>`));
    const man = document.createElement('div'); man.className = 'ben-man'; ben.after(man);
    man.addEventListener('click', () => App.ngan(false)); man.addEventListener('touchmove', e => { if (e.cancelable) e.preventDefault(); }, { passive: false });
    vuot(ben); theoMay();
    on(g, 'click', '[data-mo-ngan], [data-them-man]', () => App.ngan(true));
    on(g, 'click', '.ben a.muc', () => App.ngan(false));
  };
  /* Trên điện thoại nút thu gọn là nút đóng ngăn, không đổi lựa chọn đã nhớ cho máy tính */
  addEventListener('click', e => { if (dangMo() && e.target.closest?.('.ben #gon')) { e.stopPropagation(); App.ngan(false); } }, true);
  addEventListener('keydown', e => { if (e.key === 'Escape' && dangMo() && !$('dialog[open]')) App.ngan(false); });

  /* Vuốt mép để lùi trên iPhone: máy đã tự trượt màn, CRM không trượt thêm lần nữa */
  let _hen; addEventListener('popstate', e => { HTML.classList.toggle('may-lui', !!e.hasUAVisualTransition); clearTimeout(_hen); _hen = setTimeout(() => HTML.classList.remove('may-lui'), 500); }, true);

  /* ---------- Cuộn trang ---------- */
  let daCuon = false;
  addEventListener('scroll', () => { const c = scrollY > 56; if (c !== daCuon) HTML.classList.toggle('da-cuon', daCuon = c); }, { passive: true });
  /* Chạm lại thẻ đang mở ở thanh dưới: đang cuộn xuống thì về đầu trang, như ứng dụng iPhone */
  addEventListener('click', e => {
    const a = e.target.closest?.('.duoi a[aria-current]'); if (!a) return;
    const o = [document.scrollingElement, ...$$('.cnb-ds .cnb-cuon')].find(x => x.scrollTop > 8); if (!o) return;
    e.preventDefault(); e.stopPropagation(); o.scrollTo({ top: 0, behavior: HTML.classList.contains('nhe') ? 'auto' : 'smooth' });
  }, true);
})();

/* Safari trên iPhone bỏ qua user-scalable=no nên chặn thêm ở đây. Ảnh đang mở lớn thì phóng riêng ảnh: chụm hai ngón, chạm đúp, kéo để xem góc khác */
(() => {
  for (const k of ['gesturestart', 'gesturechange']) document.addEventListener(k, e => e.preventDefault(), { passive: false });
  const ANH = '.vc-xem img, .cnb-xem-anh img', kep = (v, m) => Math.max(-m, Math.min(m, v)); let a = null, cu = null, chamCuoi = 0, dang = false;
  const dat = () => {
    const mx = Math.max(0, (a.i.offsetWidth * a.k - a.i.parentElement.clientWidth) / 2), my = Math.max(0, (a.i.offsetHeight * a.k - a.i.parentElement.clientHeight) / 2);
    a.x = kep(a.x, mx); a.y = kep(a.y, my); a.i.style.transform = a.k > 1 ? `translate(${a.x}px, ${a.y}px) scale(${a.k})` : '';
  };
  /* Phóng quanh điểm (x, y) trên màn hình để chỗ đang chụm đứng yên */
  const phong = (k, x, y) => {
    k = Math.max(1, Math.min(6, k)); const r = a.i.getBoundingClientRect(), dx = x - r.left - r.width / 2, dy = y - r.top - r.height / 2, t = 1 - k / a.k;
    a.x += dx * t; a.y += dy * t; a.k = k; dat();
  };
  const do_ = e => { const [p, q] = e.touches; return q ? [(p.clientX + q.clientX) / 2, (p.clientY + q.clientY) / 2, Math.hypot(p.clientX - q.clientX, p.clientY - q.clientY)] : [p.clientX, p.clientY, 0]; };
  document.addEventListener('touchstart', e => {
    const i = e.target.closest?.(ANH); if (!i) { if (e.touches.length < 2) cu = null; return; }
    if (a?.i !== i) a = { i, k: 1, x: 0, y: 0 };
    cu = do_(e); if (e.touches.length > 1) dang = true;
  }, { capture: true, passive: true });
  document.addEventListener('touchmove', e => {
    if (!cu || !a || a.k === 1 && e.touches.length < 2) return;
    if (e.cancelable) e.preventDefault(); dang = true;
    const m = do_(e); if (cu[2] && m[2]) phong(a.k * m[2] / cu[2], m[0], m[1]); a.x += m[0] - cu[0]; a.y += m[1] - cu[1]; dat(); cu = m;
  }, { capture: true, passive: false });
  for (const ev of ['touchend', 'touchcancel']) document.addEventListener(ev, e => {
    if (!cu || !a) return;
    if (dang || a.k > 1) e.stopPropagation(); /* đang phóng thì vuốt là kéo ảnh, không sang ảnh khác */
    if (e.touches.length) { cu = do_(e); return; }
    const t = e.changedTouches[0], luc = performance.now(); cu = null;
    if (dang) { dang = false; chamCuoi = 0; return; }
    if (ev === 'touchend' && luc - chamCuoi < 300) { if (e.cancelable) e.preventDefault(); phong(a.k > 1 ? 1 : 2.5, t.clientX, t.clientY); chamCuoi = 0; } else chamCuoi = luc;
  }, { capture: true, passive: false });
})();
