'use strict';
/* Điểm danh ngẫu nhiên trong ca: hộp giữa màn có đồng hồ đếm ngược, dùng chung cho Trung tâm và mọi dự án. Dữ liệu ở Trung tâm (/tt/api/ns/dd, trung_tam/ns_diem_danh.py).
   App.diemDanh(d): d = null (không có lượt nào) hoặc {id, het, con, tong}; con, tong tính bằng giây nên không phụ thuộc đồng hồ của máy. Gọi lại nhiều lần cùng id thì không dựng lại.
   chuong.js gọi mỗi phút; phần nào nhận tin nhanh hơn (chat) cứ gọi thẳng hàm này. */
(() => {
  const TT = document.documentElement.dataset.ma === 'tt';
  const goi = (duong, than) => TT ? api.post('/tt/api/' + duong, than) : trungTam(duong, than);
  let H = null, bo = 0; /* H: hộp đang mở {id, d, moc, tong, gio, het, nhip}; bo: lượt đã xong hoặc đã đóng trên máy này */
  const nho_ = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : localStorage.setItem(k, v); } catch { return null; } };
  const con = () => Math.max(0, Math.ceil((H.moc - Date.now()) / 1000));
  const chu = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

  /* ---------- Gây chú ý: tiếng chuông ngắn, tiêu đề thẻ nhấp nháy khi thẻ đang ẩn ---------- */
  const keu = id => {
    if (nho_('dd-keu') === String(id)) return; if (App.BM?.ting('dd' + id)) nho_('dd-keu', id); /* mở nhiều thẻ thì chỉ một thẻ kêu; thẻ chưa được phép kêu thì nhường thẻ khác */
  };
  const TIEU = 'Điểm danh ngay'; let goc = null;
  const nhay = () => {
    if (H && !H.het && document.hidden) { if (document.title !== TIEU) { goc = document.title; document.title = TIEU; } else document.title = goc; }
    else if (goc !== null) { if (document.title === TIEU) document.title = goc; goc = null; }
  };

  /* ---------- Hộp ---------- */
  const than = () => {
    const vanh = giua => html`<div class="dd-vanh"><svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="54" pathLength="100"/><circle class="dd-chay" cx="60" cy="60" r="54" pathLength="100"/></svg><div>${giua}</div></div>`;
    if (H.het) return html`<div class="dd-than"><span class="dd-hinh">${icon('dong_ho')}</span><h2 tabindex="-1">Đã hết giờ điểm danh</h2>
      <p>Lượt này kết thúc lúc ${H.gio}. Nếu lúc đó bạn đang làm việc, gửi giải trình để người quản lý xem.</p>
      <div class="dd-nut"><button type="button" class="nut" data-dd-dong>Đóng</button><button type="button" class="nut chinh" data-dd-gt>Gửi giải trình</button></div></div>`;
    return html`<div class="dd-than"><h2 tabindex="-1">Điểm danh</h2>${vanh(html`<b class="so" data-dd-con role="timer"></b><small>còn lại</small>`)}
      ${App.diDong ? html`<p><b>Mở CRM trên máy tính rồi bấm Tôi có mặt trước ${H.gio}.</b></p><p class="mo">Tắt ở đây chỉ để điện thoại thôi hỏi, không tính là đã điểm danh.</p><div class="dd-nut"><button type="button" class="nut chinh dd-to" data-dd-dong>Tắt trên điện thoại này</button></div>`
        : html`<p>Bấm trước ${H.gio} để xác nhận bạn đang làm việc.</p><p class="dd-loi" role="alert" hidden></p><div class="dd-nut"><button type="button" class="nut chinh dd-to" data-dd-bam>Tôi có mặt</button></div><p class="mo nho-chu">Mỗi ngày làm chỉ hỏi một lần. Việc bạn đang làm dở vẫn còn nguyên.</p>`}</div>`;
  };
  const dong = () => { if (!H) return; const h = H; H = null; clearInterval(h.nhip); nhay(); h.d.close(); h.d.remove(); };
  const tich = () => {
    if (!H) return;
    if (!H.d.isConnected) { clearInterval(H.nhip); H = null; return nhay(); } /* phiên hết hạn, trang đã dọn mọi hộp */
    nhay();
    if (H.het) return;
    const s = con();
    if (!s) { H.het = true; ve(H.d, than()); nhay(); return; }
    $('[data-dd-con]', H.d).textContent = chu(s);
    const v = $('.dd-chay', H.d); v.style.strokeDashoffset = (100 - s / H.tong * 100).toFixed(2); H.d.classList.toggle('gap', s <= 60);
    /* Hộp khác tự mở đè lên (đang tạm dừng, đơn mở theo đường dẫn): đưa hộp này lên trên, hộp kia vẫn mở bên dưới */
    if ($$('dialog[open]').at(-1) !== H.d) { const f = $('.dd-loi', H.d)?.textContent; H.d.close(); document.body.append(H.d); H.d.showModal(); if (f) loi(f); }
  };
  const loi = s => { const p = $('.dd-loi', H.d); if (p) { p.textContent = s; p.hidden = false; } };
  const bam = async b => {
    const id = H.id; b.disabled = true;
    try {
      const r = await goi('ns/dd/bam', { may: App.diDong ? 'dt' : 'pc' });
      bo = id; nho_('dd-xong', id); dong(); App.toast(r.bao, 'ok'); App.TB?.tai();
    } catch (e) { if (H?.id === id && !H.het) { b.disabled = false; loi(e.message); } }
  };
  const mo = d => {
    const h = document.createElement('dialog'); h.className = 'dd-hop'; h.setAttribute('aria-label', 'Điểm danh');
    H = { id: d.id, d: h, moc: Date.now() + d.con * 1000, tong: Math.max(d.tong || 0, d.con), gio: d.het.slice(11, 16), het: false };
    ve(h, than()); document.body.append(h);
    /* Máy tính: không đóng bằng Esc, nút Lùi hay bấm ra ngoài khi còn giờ. Điện thoại: tắt được, vì có bấm cũng không tính */
    h.thuDong = () => { if (H?.het || App.diDong) dongHan(); };
    h.addEventListener('cancel', e => { e.preventDefault(); h.thuDong(); });
    h.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); h.thuDong(); } });
    on(h, 'click', '[data-dd-bam]', bam);
    on(h, 'click', '[data-dd-dong]', () => dongHan());
    on(h, 'click', '[data-dd-gt]', () => { dongHan(); const m = 'cham-cong?tab=loi'; TT && !QT ? App.diToi('cham-cong', { tab: 'loi' }) : App.roi('/?o=1#' + m); });
    h.showModal();
    $('h2', h).focus({ preventScroll: true }); /* không để con trỏ ở nút: đang gõ dở mà nhấn Enter thì thành bấm nhầm */
    H.nhip = setInterval(tich, 1000); tich(); keu(d.id);
  };
  const dongHan = () => { if (H && !H.het) nho_('dd-tat', H.id); bo = H?.id || bo; dong(); }; /* dd-tat: lượt đã tắt trên điện thoại này, tải lại trang hay sang dự án khác cũng không hỏi lại. Không gửi gì lên máy chủ: lượt vẫn chờ bấm trên máy tính */

  App.diemDanh = d => {
    if (!App.me) return;
    if (!d) { if (H && !H.het) dong(); return; } /* đã bấm ở thẻ khác, hoặc công ty vừa tắt */
    if (d.id === bo || [nho_('dd-xong'), App.diDong && nho_('dd-tat')].includes(String(d.id))) return;
    if (H && H.id === d.id && H.d.isConnected) { if (!H.het) H.moc = Date.now() + d.con * 1000; return; }
    dong(); mo(d);
  };
  addEventListener('storage', e => { if (['dd-xong', 'dd-tat'].includes(e.key) && H && String(H.id) === e.newValue) { bo = H.id; dong(); } });
  document.addEventListener('visibilitychange', tich);
})();
