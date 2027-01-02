'use strict';
/* Chạy ngầm trong trình duyệt để báo tin khi CRM đã đóng. Không giữ bản lưu, không đụng vào việc tải trang.
   Gói đẩy tới không có nội dung (trung_tam/day_may.py): ở đây tự hỏi máy chủ bằng phiên đăng nhập của máy này rồi mới hiện */
const ANH = '/tt/img/icon-192.png', MOI = 120000, UA = self.navigator.userAgent, PHAI_HIEN = /Safari\//.test(UA) && !/Chrom|Android|Edg/.test(UA); /* Safari rút quyền nếu có gói mà không hiện gì */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

const hien = (tieu, them) => self.registration.showNotification(tieu, { icon: ANH, badge: ANH, lang: 'vi', vibrate: [120, 70, 120], silent: false, ...them });
async function bao() {
  const trang = await self.clients.matchAll({ type: 'window', includeUncontrolled: true }), nhin = trang.find(c => c.visibilityState === 'visible' && c.focused);
  for (const c of trang) c.postMessage({ hp: 'moi' });
  if (nhin && !PHAI_HIEN) return; /* đang nhìn CRM: trang tự kêu và hiện thẻ báo */
  let ds = null;
  try { const r = await fetch('/tt/api/tb/day', { credentials: 'include', cache: 'no-store' }); if (r.ok) ds = (await r.json()).ds; } catch { /* mất mạng: hiện câu chung */ }
  if (!ds) return hien('CRM có thông báo mới', { body: 'Mở CRM và đăng nhập để xem.', tag: 'tin-chung', renotify: true, data: { mo: '/' } });
  if (!ds.length) return PHAI_HIEN ? hien('CRM', { body: 'Bạn đã đọc hết thông báo.', tag: 'tin-chung', data: { mo: '/' } }) : undefined;
  const nay = Date.now(), moi = ds.filter((t, i) => !i || nay - Date.parse(t.luc) < MOI).reverse();
  for (const t of moi) await hien(t.tieu, { body: t.nd, tag: 'tin-' + t.id, renotify: true, requireInteraction: t.muc === 'gap', ...(t.noi === 'Bản mới CRM' ? { vibrate: [400] } : {}), timestamp: Date.parse(t.luc) || nay, data: { mo: t.mo } });
}
self.addEventListener('push', e => e.waitUntil(bao()));

self.addEventListener('notificationclick', e => {
  e.notification.close(); const mo = e.notification.data?.mo || '/';
  e.waitUntil((async () => {
    const c = (await self.clients.matchAll({ type: 'window', includeUncontrolled: true }))[0];
    if (c) try { await c.focus(); return c.postMessage({ hp: 'mo', mo }); } catch { /* không đưa lên trước được thì mở cửa sổ mới */ }
    return self.clients.openWindow(mo);
  })());
});
