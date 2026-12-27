'use strict';
/* Hỏi Trợ lý cách dùng CRM. App.troLyHoi() mở hộp: gõ câu hỏi, Enter, ra tối đa 3 mục trong Hướng dẫn, mở ở thẻ mới. Không có mục nào thì gửi câu hỏi cho quản lý
   qua Chat nội bộ, luôn hiện sẽ gửi cho ai và gửi câu gì trước khi bấm. Máy chủ: trung_tam/tro_ly_hoi.py */
(() => {
  /* Câu nào cũng phải ra bài thật, tro_ly_hoi_kiem.py đọc danh sách này để kiểm */
  const GOI_Y = ['Quên chấm công thì làm sao', 'Xin nghỉ phép ở đâu', 'Xem phiếu lương tháng này', 'Đổi mật khẩu thế nào', 'Nhận và báo xong việc được giao'];
  const KIEU = `.tlh-o { display: flex; gap: 8px; } .tlh-o input { flex: 1; min-width: 0; } .tlh-ra { margin-top: 14px; display: grid; gap: 10px; } .tlh-ra > * { min-width: 0; overflow-wrap: anywhere; }
    .tlh .cac-chon .nut { white-space: normal; text-align: left; } .tlh-the { display: block; padding: 12px 14px; border: 1px solid var(--vien); border-radius: var(--bo-to); color: inherit; text-decoration: none; } .tlh-the:hover { border-color: var(--chinh); }
    .tlh-the b { display: block; color: var(--chinh); } .tlh-the small { display: block; color: var(--chu-mo); } .tlh-the span { display: block; margin-top: 4px; } .tlh-gui { display: grid; gap: 8px; justify-items: start; } .tlh-gui p { margin: 0; } .tlh-gui .nut { white-space: normal; }
    @media (max-width: 860px) { .tlh .nut { min-height: 44px; } }`;
  const khoaMoi = () => Array.from(crypto.getRandomValues(new Uint8Array(12)), b => b.toString(16).padStart(2, '0')).join('');

  App.troLyHoi = () => {
    let luot = 0, hoi = '', gui = null, khoa = '';
    const goiY = html`<p class="mo">Thử một câu:</p><div class="cac-chon">${GOI_Y.map(c => html`<button type="button" class="nut be" data-goi-y>${c}</button>`)}</div>`;
    const the = r => html`<a class="tlh-the" href="${r.duong}" target="_blank" rel="noopener"><b>${r.muc}</b><small>${r.bai}</small>${r.trich ? html`<span>${r.trich}</span>` : ''}</a>`;
    const khoiGui = () => !gui ? html`<p class="mo">Bạn là Chủ hệ thống nên không có ai ở trên để gửi câu hỏi. Xem thêm ở <a href="/huong-dan/" target="_blank" rel="noopener">mục lục Hướng dẫn</a>.</p>`
      : html`<div class="tlh-gui"><p>Gửi câu này cho <b>${gui.ten}</b> trong Chat nội bộ: “${hoi}”</p><p class="mo">Đừng ghi tên, số điện thoại khách. Dãy số giống số điện thoại sẽ được che. Cần sửa câu thì sửa ở ô trên rồi bấm Tìm lại.</p><button type="button" class="nut chinh" data-gui>Gửi quản lý ${gui.ten}</button></div>`;

    const d = App.modal({
      tieuDe: 'Hỏi Trợ lý', rong: 'tlh', than: html`<style>${new An(KIEU)}</style><div class="tlh-o"><input type="search" name="q" maxlength="300" autocomplete="off" enterkeyhint="search" aria-label="Câu hỏi về cách dùng CRM" placeholder="Hỏi cách dùng CRM"><button type="submit" class="nut chinh">Tìm</button></div>
        <div class="tlh-ra" role="status" aria-live="polite">${goiY}</div>`,
      mo: h => $('[name=q]', h).focus({ preventScroll: true }),
    });
    const o = $('[name=q]', d), ra = $('.tlh-ra', d);
    api.get('/tt/api/tro-ly/hoi', { q: GOI_Y[0] }).catch(() => { }); /* máy chủ vừa mở lại thì đọc Hướng dẫn ngay lúc người dùng còn đang gõ */

    const tim = async () => {
      const cau = o.value.trim(), n = ++luot; /* câu sau thắng câu trước dù câu trước trả lời muộn hơn */
      if (cau.length < 2) { ve(ra, goiY); return; }
      ve(ra, html`<p class="mo">Đang tìm…</p>`);
      try {
        const kq = await api.get('/tt/api/tro-ly/hoi', { q: cau });
        if (n !== luot) return;
        hoi = cau; gui = kq.gui; khoa = khoaMoi();
        ve(ra, kq.ds.length ? html`${kq.ds.map(the)}${gui ? html`<div data-cho-gui><button type="button" class="nut phu be" data-mo-gui>Chưa đúng ý bạn? Hỏi quản lý</button></div>` : ''}`
          : html`<p><b>Hướng dẫn chưa có phần này.</b> Thử gõ ngắn hơn, hoặc dùng đúng chữ trên màn hình.</p>${khoiGui()}`);
      } catch (e) {
        if (n === luot) ve(ra, html`<div class="nhac do"><span>${e.message}</span><button type="button" class="nut be" data-thu-lai>Thử lại</button></div>`);
      }
    };

    $('form', d).addEventListener('submit', tim);
    on(d, 'click', '[data-thu-lai]', tim);
    on(d, 'click', '[data-goi-y]', b => { o.value = b.textContent; tim(); });
    on(d, 'click', '[data-mo-gui]', b => ve(b.closest('[data-cho-gui]'), khoiGui()));
    on(d, 'click', '[data-gui]', b => App.lam(b, async () => { /* cùng một khóa: mạng chậm bấm lại vẫn là một tin */
      const n = luot, kq = await api.post('/tt/api/tro-ly/hoi', { nd: hoi, khoa, den: gui.id });
      if (n === luot) ve(ra, html`<div class="nhac"><span>Đã gửi cho <b>${kq.nguoi.ten}</b>. Câu trả lời sẽ tới trong Chat nội bộ.</span></div><div><a class="nut" href="${kq.duong}" data-mo-chat>Mở cuộc trò chuyện</a></div>`);
      return true;
    }));
    on(d, 'click', '[data-mo-chat]', (a, e) => { e.preventDefault(); d.dong(); App.diToi('chat-nb', Object.fromEntries(new URLSearchParams(a.getAttribute('href').split('?')[1]))); });
    return d;
  };
})();
