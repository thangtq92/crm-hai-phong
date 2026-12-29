'use strict';
/* Tên hiện ngay trong màn Văn phòng, Bản đồ bộ não và thanh nút cạnh tin Chat nội bộ: rê chuột, đi tới bằng phím Tab, hoặc chạm giữ trên điện thoại. Không chờ như title của trình duyệt.
   Nút chỉ có hình mà có sẵn title hoặc aria-label thì không phải khai gì; muốn chữ khác thì đặt data-ten.
   Vùng ở CHUOT chỉ dùng chuột và bàn phím, chạm giữ ở đó để dành cho việc khác.
   TenNhanh.giu(khung, hien(e), tat()): chạm giữ trong cảnh 3D. hien trả false là chỗ đó không có gì; đã giữ thì nhả tay không tính là bấm. */
window.TenNhanh ||= (() => {
  const CHUOT = '.cnb-cong', VUNG = '.vp-san, .bn, ' + CHUOT, CHON = '[title], [data-ten], button[aria-label], a[aria-label]', GIU = 350, o = document.createElement('div');
  let cua = null, hen = 0, vuaBam = null; o.className = 'ten-nhanh'; o.setAttribute('role', 'tooltip'); o.id = 'ten-nhanh'; o.popover = 'manual';
  const gon = s => (s || '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim().toLowerCase();
  /* title chuyển sang data-ten để trình duyệt không hiện thêm một ô thứ hai */
  const tenCua = x => {
    const t = x.getAttribute('title'); if (t) { x.dataset.ten = t; x.removeAttribute('title'); if (!x.hasAttribute('aria-label')) x.setAttribute(gon(x.textContent) ? 'aria-description' : 'aria-label', t); }
    const kq = x.dataset.ten || (gon(x.innerText) ? '' : x.getAttribute('aria-label')) || ''; return gon(kq) === gon(x.innerText) ? '' : kq;
  };
  const tim = e => { const x = e.target.closest?.(CHON); return x?.closest(VUNG) ? x : null; };
  const tat = () => { clearTimeout(hen); if (!cua) return; cua = null; if (o.matches(':popover-open')) o.hidePopover(); };
  const hien = x => {
    const t = x && tenCua(x); if (!t) { tat(); return false; } clearTimeout(hen); cua = x; o.textContent = t; if (!o.isConnected) document.body.append(o); if (o.matches(':popover-open')) o.hidePopover(); o.showPopover();
    const r = x.getBoundingClientRect(), w = o.offsetWidth, h = o.offsetHeight, tren = r.top - h - 8, che = $('.cnb-bang-icon:popover-open')?.getBoundingClientRect(), y = che && che.bottom > tren && che.top < r.top ? -1 : tren; /* bảng icon đang mở phía trên thì tên nằm dưới nút */ o.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2)) + 'px'; o.style.top = (y < 8 ? r.bottom + 8 : y) + 'px'; return true;
  };
  const chanBam = () => { const f = e => { e.preventDefault(); e.stopPropagation(); }; addEventListener('click', f, { capture: true, once: true }); setTimeout(() => removeEventListener('click', f, true), 400); };
  const giu = (khung, bat, thoi) => {
    let cho = 0, dang = false, x = 0, y = 0; const het = e => { clearTimeout(cho); if (dang && e.isTrusted) { dang = false; if (e.type === 'pointerup') chanBam(); thoi(); } };
    khung.addEventListener('pointerdown', e => { clearTimeout(cho); if (e.pointerType !== 'touch' || !e.isPrimary) return; [x, y] = [e.clientX, e.clientY]; cho = setTimeout(() => { if (bat(e) === false) return; dang = true; /* cảnh 3D thôi coi đây là kéo hay bấm */ e.target.dispatchEvent(new PointerEvent('pointercancel', { pointerId: e.pointerId, pointerType: 'touch', bubbles: true })); }, GIU); });
    khung.addEventListener('pointermove', e => { if (Math.hypot(e.clientX - x, e.clientY - y) > 8) clearTimeout(cho); }); khung.addEventListener('pointerup', het); khung.addEventListener('pointercancel', het); khung.addEventListener('contextmenu', e => { if (dang) e.preventDefault(); });
  };
  document.addEventListener('pointerover', e => { if (e.pointerType !== 'mouse') return; const x = tim(e); if (x && x === vuaBam) return; /* vừa bấm thì thôi nhắc tên, tới khi rời nút */ vuaBam = null; if (x !== cua) hien(x); });
  document.documentElement.addEventListener('pointerleave', tat); document.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') { vuaBam = tim(e); tat(); } }); addEventListener('scroll', tat, true); addEventListener('hashchange', tat);
  document.addEventListener('focusin', e => { const x = e.target; if (x.matches?.(':focus-visible')) requestAnimationFrame(() => { if (x === document.activeElement) hien(tim(e)); }); }); /* đợi một khung hình: đóng bảng icon thì trình duyệt trả con trỏ về nút ngay giữa lúc đang đóng */ document.addEventListener('focusout', tat); document.addEventListener('keydown', e => { if (['Escape', 'Enter', ' '].includes(e.key)) tat(); });
  giu(document, e => { const x = tim(e); return !x?.closest(CHUOT) && hien(x); }, () => { hen = setTimeout(tat, 900); });
  return { giu, tat };
})();
