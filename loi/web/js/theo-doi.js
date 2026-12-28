'use strict';
/* Đếm màn nào được dùng, bao lâu, lưu mấy lần, gửi gộp về Trung tâm mỗi phút (trung_tam/su_dung.py). Chỉ gửi tên màn và con số:
   không gửi chữ đang gõ, tham số đường dẫn, tên hay số điện thoại khách. Hỏng thì im lặng, không làm chậm việc đang làm. */
(() => {
  const h = document.documentElement.dataset, ma = h.ma, NGHI = 120000, u = navigator.userAgent;
  if (ma !== 'tt' && !h.goc) return; /* dự án chạy riêng: không có Trung tâm để gửi */
  const may = /Zalo/i.test(u) ? 'Zalo' : /FBA[NV]/.test(u) ? 'Facebook' : /coc_coc/i.test(u) ? 'Cốc Cốc' : /Edg/.test(u) ? 'Edge' : /Firefox|FxiOS/.test(u) ? 'Firefox' : /Chrome|CriOS/.test(u) ? 'Chrome' : /Safari/.test(u) ? 'Safari' : '';
  const dt = /Mobi|Android|iPhone|iPad/.test(u) || (navigator.maxTouchPoints > 1 && /Macintosh/.test(u));
  let ds = [], man = '', moc = Date.now(), dong = Date.now(), guiLuc = Date.now() - 50000; /* lượt đầu gửi sau 10 giây để biết ngay ai đang dùng */
  const o = k => { const c = ds.at(-1); if (c && c[0] === k) return c; const m = [k, 0, 0, 0]; ds.push(m); return m; };
  /* Cộng thời gian từ lần đo trước. Trang bị ẩn, máy ngủ hay 2 phút không động tới thì không tính */
  const do_ = () => {
    const nay = Date.now(), k = document.hidden || !App.me ? '' : App.hien;
    if (man && nay - dong < NGHI && nay - moc < 15000) o(man)[2] += nay - moc;
    moc = nay;
    if (k && k !== man) { man = k; o(k)[1]++; }
  };
  const gui = () => {
    guiLuc = Date.now();
    const g = ds.map(([k, l, ms, v]) => [k, l, Math.round(ms / 1000), v]).filter(x => x[1] || x[2] || x[3]).slice(-20); ds = [];
    if (!g.length || !App.me) return;
    try { fetch('/tt/api/dung', { method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify({ ma, may, dt, ds: g }) }).catch(() => { }); } catch { }
  };
  for (const ev of ['pointerdown', 'keydown', 'wheel', 'touchmove', 'scroll']) addEventListener(ev, () => { dong = Date.now(); }, { passive: true, capture: true });
  setInterval(() => { do_(); if (Date.now() - guiLuc >= 60000) gui(); }, 3000);
  document.addEventListener('visibilitychange', () => { if (document.hidden) { const k = man; if (k && Date.now() - dong < NGHI && Date.now() - moc < 15000) o(k)[2] += Date.now() - moc; moc = Date.now(); gui(); } else moc = dong = Date.now(); });
  addEventListener('pagehide', () => { if (!document.hidden) do_(); gui(); });
  /* Mỗi lần lưu thành công. Lượt phần mềm tự gửi và lượt chỉ xem trước, tính thử thì bỏ */
  const TU_GUI = /^\/(tt\/)?api\/(nhip|hoi-tham|tuy[_-]chon|dung|su-co|cong|vao|ra|login|logout)\b|\/chat\/(doc|da_xem|tai)$|\/(xem|kiem|phi|mau|anh_mau|cay|cache|lay_ngay|lay_lai|dong_bo)$/, cu = api._goi;
  api._goi = function (path, opt) { const kq = cu.apply(this, arguments); if (opt?.method === 'POST' && !TU_GUI.test(path)) kq.then(() => { if (App.hien) o(App.hien)[3]++; }, () => { }); return kq; };
})();
