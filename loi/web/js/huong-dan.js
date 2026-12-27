'use strict';
/* Nút Hướng dẫn nhỏ cạnh tên màn, tự có ở mọi màn: mở đúng bài của màn đó ở thẻ mới. Màn nào ứng với bài nào khai ở huong-dan/muc-luc.json (mục "man"), không khai ở đây.
   Màn có tab thì gửi kèm tab: cai-dat.quy-trinh. Hộp thoại có bài riêng thì khai huongDan: 'don.len' lúc gọi App.modal. Chạy một mình, không có Trung tâm thì không có nút. */
const nutHuongDan = (khoa, ten = '') => {
  const a = document.createElement('a'); a.className = 'nut-hd'; a.target = '_blank'; a.rel = 'noopener'; a.href = '/huong-dan/man/' + khoa;
  a.title = 'Xem hướng dẫn'; a.setAttribute('aria-label', 'Hướng dẫn' + (ten ? ': ' + ten : ''));
  ve(a, new An('<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.6 2.3c-.8.4-1.2 1-1.2 1.8M12 16.8v.1"/></svg>'));
  return a;
};
(() => {
  const co = () => App.trungTam || document.documentElement.dataset.ma === 'tt';
  const dat = () => {
    if (!App.me || !App.hien || !co()) return;
    const h = $('#trang .dau h1') || $('#trang h1'); if (!h) return;
    const q = new URLSearchParams(location.hash.split('?')[1]), tab = q.get('tab') || q.get('muc') || q.get('xem') || q.get('the'), khoa = App.hien + (/^[a-z0-9-]+$/.test(tab || '') ? '.' + tab : ''), cu = $('.nut-hd', h);
    if (cu) { if (!cu.href.endsWith('/' + khoa)) cu.href = '/huong-dan/man/' + khoa; return; }
    h.append(nutHuongDan(khoa, h.textContent.trim()));
  };
  new MutationObserver(dat).observe(document.body, { childList: true, subtree: true });
  addEventListener('hashchange', dat);
})();
