'use strict';
/* Hộp Số đo đơn dễ hoàn (App.doChan), mở từ dải ở Việc hôm nay. Tải khi bấm. Kiểu ở don-chan.css */
(() => {
  const pt = x => x == null ? 'Chưa có' : `${String(x).replace('.', ',')}%`;
  const bang = (dau, ds) => html`<div class="bang dc-bang"><table><thead><tr>${dau.map((x, i) => html`<th class="${i ? 'phai' : ''}">${x}</th>`)}</tr></thead><tbody>${ds.map(r => html`<tr>${r.map((x, i) => html`<td class="${i ? 'phai so' : ''}">${x}</td>`)}</tr>`)}</tbody></table></div>`;
  App.doChan = async () => {
    const d = await api.get('/api/don/chan/do'), ky = (ten, k) => [ten, fmt.so(k.gui), fmt.so(k.dang), html`<b>${pt(k.tl)}</b>`], t = d.thu, so = (ten, k) => [ten, fmt.so(k.so), fmt.so(k.hoan), html`<b>${pt(k.tl)}</b>`];
    const dlg = App.modal({ tieuDe: 'Số đo đơn dễ hoàn', rong: 'dc-hop', than: html`
      ${App.co('cd_gia') ? html`<label class="cong-tac dc-bat"><input type="checkbox" role="switch" data-bat-chan ${d.bat ? 'checked' : ''}><span>Chặn gửi đơn dễ hoàn<small class="mo">Bật thì khách hoàn nhiều hoặc đơn thiếu địa chỉ phải gọi xác nhận mới gửi được</small></span></label>`
        : html`<p class="mo">${d.bat ? 'Đang bật chặn gửi đơn dễ hoàn.' : 'Đang tắt chặn gửi đơn dễ hoàn.'}</p>`}
      <h3>Trước và sau một tháng</h3>
      ${d.moc ? html`<p class="mo">Bắt đầu chặn từ ${fmt.ngay(d.moc)}${d.bat ? '' : ', hiện đã tắt'}. ${d.du_thang ? '' : 'Chưa đủ một tháng nên chưa kết luận được. '}Đơn đang đi chưa tính vào tỷ lệ hoàn.</p>` : html`<p class="mo">${d.bat ? 'Chưa có đơn nào gửi từ CRM kể từ lúc bật chặn.' : 'Chưa bật chặn nên chưa có số để so.'}</p>`}
      ${bang(['Đơn gửi đi', 'Số đơn', 'Đang đi', 'Tỷ lệ hoàn'], [ky('30 ngày trước', d.truoc), ...(d.sau ? [ky('Từ khi chặn', d.sau)] : []), ky('Phải gọi, đã gọi rồi gửi', d.qua.goi), ky('Phải gọi, quản lý bỏ qua', d.qua.bo_qua)])}
      <h3>Thử lại trên đơn đã xong ${t.ngay} ngày qua</h3>
      <p class="mo">Chấm điểm bằng những gì đã biết lúc lên đơn, rồi so với kết quả thật.</p>
      ${bang(['Nhóm', 'Đơn xong', 'Bị hoàn', 'Tỷ lệ hoàn'], [...t.muc.map(m => so(m.ten, m)), so('Đơn sẽ bị chặn', t.chan), so('Đơn không bị chặn', t.khong_chan)])}` });
    on(dlg, 'change', '[data-bat-chan]', async i => {
      const bat = i.checked;
      if (!await App.lam(i, () => api.post('/api/don/chan/bat', { bat }), bat ? 'Đã bật chặn gửi đơn dễ hoàn' : 'Đã tắt chặn, đơn gửi như thường')) { i.checked = !bat; return; }
      dlg.addEventListener('close', () => App.lamMoi(), { once: true }); dlg.dong();
    });
  };
})();
