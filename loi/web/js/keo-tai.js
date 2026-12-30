'use strict';
/* Điện thoại, máy tính bảng: đang ở đầu trang, vuốt xuống thì tải lại. Dùng chung cho Trung tâm và mọi dự án; chuong.js gọi tải sau khi đăng nhập.
   Lấy lại số của màn, số trên menu, chuông; màn cũ đứng yên tới khi có số mới nên không chớp trắng. Máy chủ đã sang bản mới thì mở lại hẳn trang.
   Không nhận khi: đang mở hộp, đang gõ hay còn chữ chưa lưu, đang tích chọn dòng, vuốt trong cảnh 3D, bản đồ, khung chat, khung tự cuộn. */
(() => {
  const DU = 64, XA = 96, THOI = '.cnb, .trang-tin-nhan, .dang-phong, dialog, [popover], canvas, input, textarea, select, [contenteditable]';
  const GO = 'input:not([type=checkbox], [type=radio], [type=button]), textarea, [contenteditable]';
  const kieu = document.createElement('style'), o = document.createElement('div');
  let c = null, dang = false;
  kieu.textContent = `@media (pointer: coarse) { html { overscroll-behavior-y: contain; } }
.keo-tai { position: fixed; z-index: 7; top: calc(var(--cao-tren, 0px) + env(safe-area-inset-top, 0px) - 52px); left: 50%; display: grid; place-items: center; width: 42px; height: 42px; margin-left: -21px; border-radius: 50%; background: var(--mat); color: var(--chinh); box-shadow: 0 0 0 1px var(--vien), var(--bong-noi); opacity: 0; pointer-events: none; }
.keo-tai .icon { width: 22px; height: 22px; } .keo-tai.ve { transition: transform .22s ease-out, opacity .22s; } .keo-tai.du { background: var(--chinh); color: var(--chinh-chu); }
.keo-tai.quay .icon { animation: quay-tai .8s linear infinite; }
@media (prefers-reduced-motion: reduce) { .keo-tai.ve { transition: none; } .keo-tai.quay .icon { animation-duration: 2.4s; } }`;
  o.className = 'keo-tai'; o.setAttribute('role', 'status'); ve(o, icon('lap'));
  document.head.append(kieu); document.body.append(o);

  const dat = (y, em = false) => {
    o.classList.toggle('ve', em); o.style.transform = `translateY(${y}px)`; o.style.opacity = Math.min(1, y / 40);
    o.firstElementChild.style.rotate = dang ? '' : y * 3 + 'deg';
  };
  const ban = t => !!t.closest(THOI) || !!$('dialog[open]') || document.documentElement.matches('.co-lon, .co-phim') || !!document.activeElement?.matches(GO)
    || $$('#trang textarea').some(x => x.value !== x.defaultValue) || !!$('#trang .bang input:checked');
  /* Khung tự cuộn dọc, hoặc chỗ dành riêng cho kéo thả, giữ cử chỉ của nó */
  const rieng = t => {
    for (let n = t; n && n !== document.body; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.touchAction === 'none' || n.scrollHeight > n.clientHeight + 1 && /auto|scroll/.test(s.overflowY)) return true;
    }
    return false;
  };
  const tai = async () => {
    dang = true; o.classList.add('quay', 'du'); o.setAttribute('aria-label', 'Đang tải lại'); dat(DU, true);
    try {
      if (navigator.onLine === false) { App.toast('Đang mất mạng, chưa tải lại được', 'loi'); return; }
      const [lech] = await Promise.all([App.lechBan(), App.lamMoi(), App.TB?.tai(), new Promise(x => setTimeout(x, 450))]);
      if (lech) await App.taiLai();
    } catch (e) { App.toast(e.message, 'loi'); } finally { dang = false; o.classList.remove('quay', 'du'); o.removeAttribute('aria-label'); dat(0, true); }
  };

  document.addEventListener('touchstart', e => {
    const t = e.touches[0], nhan = !dang && App.me && scrollY <= 0 && e.touches.length === 1 && e.target.closest?.('#trang, .tren') && !ban(e.target);
    c = nhan ? { x: t.clientX, y: t.clientY, t: e.target } : null;
  }, { passive: true });
  document.addEventListener('touchmove', e => {
    if (!c) return;
    const dx = e.touches[0].clientX - c.x, dy = e.touches[0].clientY - c.y;
    if (!c.keo) {
      if (!dx && !dy) return;
      if (e.touches.length > 1 || !e.cancelable || dy <= 0 || Math.abs(dx) >= dy || rieng(c.t)) { c = null; return; }
      c.keo = true;
    }
    if (e.cancelable) e.preventDefault();
    const y = XA * (1 - Math.exp(-Math.max(0, dy) / 130)), du = y >= DU; /* kéo càng xa càng nặng tay */
    if (du !== !!c.du) { c.du = du; o.classList.toggle('du', du); if (du) navigator.vibrate?.(8); }
    dat(y);
  }, { passive: false });
  document.addEventListener('touchend', () => { const v = c; c = null; if (v?.keo) { if (v.du) tai(); else dat(0, true); } });
  document.addEventListener('touchcancel', () => { const v = c; c = null; if (v?.keo) { o.classList.remove('du'); dat(0, true); } });
})();
