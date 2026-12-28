'use strict';
/* Tự báo lỗi của trang về Sổ lỗi ở Trung tâm. Nạp trước mọi tệp khác. Không hiện gì cho người dùng, không gửi chữ họ nhập, tên hay số điện thoại khách.
   Hỏng ở đây thì im lặng bỏ qua, không bao giờ làm hỏng trang. */
(() => {
  const h = document.documentElement.dataset, ma = h.ma;
  if (ma !== 'tt' && !h.goc) return; /* dự án chạy riêng: không có Trung tâm để báo */
  const da = new Map(); let tong = 0;
  /* Chữ quá dài bị cắt ngang thì mất dấu đóng ngoặc: phần còn hở cũng che */
  const che = s => (t => t.slice(0, 2000).replace(/'[^'\n]*'|"[^"\n]*"|“[^”\n]*”|`[^`\n]*`/g, '‹…›').replace(t.length > 2000 ? /['"“`][^\n]*$/ : /(?!)/, '‹…›'))(String(s ?? '')).replace(/\S+@\S+/g, '‹email›').replace(/\+?\d(?:[ .-]?\d){3,}/g, '#').slice(0, 300);
  /* Vết: "tênHàm (tệp:dòng:cột)", bỏ địa chỉ máy chủ và tham số */
  const vet = s => String(s || '').split('\n').map(d => { const m = d.match(/^\s*(?:at\s+)?(.*?)[ (@]*((?:https?|blob):[^)\s]+)\)?\s*$/); if (!m) return ''; const t = m[2].match(/\/([\w.-]+)(?:\?[^:]*)?(:\d+:\d+)$/); return `${m[1].replace(/[^\w$.<>[\] ]/g, '').trim() || 'trang'} (${t ? t[1] + t[2] : ''})`; }).filter(Boolean).slice(0, 8);
  const goi = () => (document.querySelector('script[src*="/goi/"]')?.src.match(/goi\/(\w+)/) || [...document.scripts].map(s => s.src.match(/\?v=(\w+)/)).filter(Boolean).pop() || [])[1] || '';
  const may = () => (/Mobi|Android|iPhone/.test(navigator.userAgent) ? 'Điện thoại ' : 'Máy tính ') + (navigator.userAgent.match(/(?:Edg|Chrome|Firefox|Version)\/\d+/)?.[0] || '');
  /* Trang mở từ trước lúc lên bản mới: gói cũ không còn, hoặc nửa cũ gặp nửa mới. App tự mở lại trang (App.lechBan ở core.js), không phải lỗi mã nên không ghi sổ */
  const trangCu = async loai => { try { return /^Không tải|Error$/.test(loai) && await App.lechBan(); } catch { return false; } };
  const gui = async (loai, loi, dau = [], duong = '') => {
    const k = loai + loi + dau[0] + duong, nay = Date.now(), c = da.get(k) || { luc: 0, lan: 0 };
    c.lan++; da.set(k, c);
    if (nay - c.luc < 300000 || tong >= 20) return;
    const lan = c.lan; c.luc = nay; c.lan = 0; tong++;
    const than = JSON.stringify({ ma, loai, loi, dau, duong, lan, man: location.hash.slice(1).split('?')[0], goi: goi(), may: may() });
    if (await trangCu(loai)) return;
    fetch('/tt/api/su-co', { method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: than }).catch(() => { });
  };
  /* e.ma: mã trả lời của máy chủ. Dưới 500 là lời nhắc bình thường (nhập thiếu, chưa có quyền). 500 thì máy chủ đã tự ghi đủ vết */
  window.baoLoi = (e, chacChan = false) => {
    try {
      if (typeof e === 'string') { if (/Cannot (read|set)|is not (a function|defined|iterable|an object)|undefined|null \(/.test(e)) gui('Hiện lỗi thô', che(e)); return; }
      if (!e || e._bao) return;
      if (e.mang) { if (e.mang === 'cham' && navigator.onLine) gui('Chậm', 'Quá thời gian chờ', [], e.duong); return; }
      if (e.ma) { if (e.ma > 500) gui('Mất nối dự án', 'Mã ' + e.ma, [], e.duong); return; }
      const ten = e.name || 'Error', s = String(e.stack || '');
      if (ten === 'TimeoutError') { if (navigator.onLine) gui('Chậm', 'Quá thời gian chờ'); return; } /* mạng chậm, không phải mã hỏng */
      /* Trình duyệt bỏ hiệu ứng chuyển trang (bấm nhanh, trang kia không có hiệu ứng): trang vẫn mở bình thường */
      if (ten === 'AbortError' || /^Transition was (aborted|skipped)/.test(e.message) || /-extension:\/\//.test(s) || (ten === 'Error' && !chacChan)) return;
      if (/\bzaloJSV2\b/.test(e.message)) return; /* trình duyệt trong Zalo tự chèn mã của nó vào trang, không phải mã CRM */
      try { e._bao = true; } catch { }
      gui(ten, che(e.message), vet(s));
    } catch { }
  };
  addEventListener('error', e => {
    const t = e.target;
    if (t && t !== window && /^(SCRIPT|LINK)$/.test(t.tagName)) return gui('Không tải được tệp', (t.src || t.href || '').replace(/^.*\//, '').replace(/\?.*/, '').replace(/^[0-9a-f]{16}/, 'gói'));
    if (e.error) baoLoi(e.error, true);
  }, true);
  addEventListener('unhandledrejection', e => { if (e.reason instanceof Error) baoLoi(e.reason, true); });
  const cu = console.error; console.error = (...a) => { cu.apply(console, a); const e = a.find(x => x instanceof Error); if (e) baoLoi(e, true); };
})();