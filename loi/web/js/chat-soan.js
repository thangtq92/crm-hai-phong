'use strict';
/* Phần đi kèm câu AI soạn ở màn Tin nhắn khách (chat.js): nhắc người tự trả lời, tồn kho của món khách hỏi, khung chứa số đo AI trong Cài đặt.
   Lời nhắc và số tồn do máy chủ tính (crm/nguon/chat_nhac.py), phần vẽ số đo ở chat-cham.js, tải sau */
(() => {
  const gio = s => s.slice(0, 10) === homNay() ? s.slice(11, 16) : `${s.slice(11, 16)} ${fmt.ngayNgan(s)}`;
  const loai = ([ten, co, n]) => html`<span class="${co ? '' : 'het'}">${ten || 'Còn lại'} <b class="so">${n == null ? co ? 'còn' : 'hết' : fmt.so(n)}</b></span>`;
  const tinh = m => m.tt === 'khong_ro' ? html`<i>chưa có số tồn</i>` : m.tt === 'het' ? html`<b class="het">hết hàng</b>` : html`<b class="con">còn${m.con == null ? ' hàng' : ` ${fmt.so(m.con)}`}</b>`;
  const mon = m => html`<div class="cs-mon"><span><b>${m.ma}</b>${[m.mau_sac, m.size].filter(Boolean).map(t => ` ${t}`).join('')} ${tinh(m)}</span>${m.o.length && m.tt === 'con' ? html`<span class="cs-o">${m.o.map(loai)}${m.them ? html`<span>và ${m.them} loại khác</span>` : ''}</span>` : ''}</div>`;

  window.ChatSoan = {
    /* Có lời nhắc thì giấu câu soạn sẵn */
    giau: d => !!d.soan?.nhac.length,
    canh: d => { const s = d.soan, t = s?.ton; return html`${s?.nhac.length ? html`<p class="cs-nhac" role="status">${icon('canh')}<span><b>${s.nhac.join('. ')}.</b> Bạn đọc kỹ rồi tự trả lời.</span></p>` : ''}${t ? html`<div class="cs-ton">${t.mon.map(mon)}<small class="mo">${t.luc ? `Tồn kho lúc ${gio(t.luc)}` : 'Chưa lấy được tồn kho'}</small></div>` : ''}`; },
    khungDo: () => html`<details class="tnk-them" data-cs-do><summary>Câu AI soạn được dùng tới đâu</summary><div data-cs-than><p class="mo" data-cs-cho>Đang tải...</p></div></details>
      <details class="tnk-them" data-cs-do><summary>AI đọc đúng tới đâu, so với đơn thật</summary><div data-cs-than="cham"><p class="mo" data-cs-cho>Đang tải...</p></div></details>`,
    ganDo: than => {
      /* Gói số đo tải hỏng thì còn nguyên chữ Đang tải: thay bằng nút thử lại */
      const taiDo = async (o, ngay) => { await App.doChat(o, ngay); if ($('[data-cs-cho]', o)) ve(o, html`<p class="mo">Chưa tải được số đo.</p><button type="button" class="nut be" data-cs-ngay="${ngay}">Thử lại</button>`); };
      than.addEventListener('toggle', e => { if (e.target.matches?.('[data-cs-do]') && e.target.open) taiDo($('[data-cs-than]', e.target), 30); }, true);
      on(than, 'click', '[data-cs-ngay]', b => taiDo(b.closest('[data-cs-than]'), +b.dataset.csNgay));
    },
  };
})();
