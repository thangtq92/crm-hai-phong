'use strict';
/* Phóng riêng ảnh đang mở lớn: chụm hai ngón, chạm đúp, kéo để xem góc khác. khung-app.js gọi App.phongAnh(e) mỗi lần chạm vào ảnh */
{
  const kep = (v, m) => Math.max(-m, Math.min(m, v)); let a = null, cu = null, chamCuoi = 0, dang = false;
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
  App.phongAnh = e => {
    const i = e.target; if (a?.i !== i) a = { i, k: 1, x: 0, y: 0 };
    cu = do_(e); if (e.touches.length > 1) dang = true;
  };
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
}
