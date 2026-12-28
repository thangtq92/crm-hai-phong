'use strict';
/* Đơn phải gọi xác nhận trước khi gửi: hộp gọi (App.hopChan), dòng rủi ro trong hộp đơn (App.oRuiRo), dải ở Việc hôm nay (App.daiChan), số đo.
   Máy chủ mới là nơi chặn; ở đây chỉ dẫn người dùng tới đúng việc phải làm. */
(() => {
  const MAU = { cao: 'xau', nen: 'chu-y', thap: 'tot' }, MOI = 20;
  const vuaLam = r => r.qua === 'goi' ? 'Đã gọi xác nhận, gửi được' : r.qua === 'bo_qua' ? `Quản lý cho gửi: ${r.bo_ly_do}` : '';

  /* Điểm và lý do của đơn chưa gửi. Rủi ro thấp mà không có gì để nói thì không hiện */
  App.oRuiRo = r => !r || r.muc === 'thap' && !r.ly_do.length && !r.vi ? '' : html`<div class="dc-rui"><span class="tt ${r.vi && r.muc === 'thap' ? 'chu-y' : MAU[r.muc]}">${r.vi && r.muc === 'thap' ? 'Thiếu địa chỉ' : r.muc_ten}, ${r.diem} điểm</span>
    <p>${[...r.ly_do, r.coc && !r.qua && 'Nên xin khách đặt cọc'].filter(Boolean).join('. ')}</p>
    ${r.chan ? html`<p class="qua-han">Phải gọi xác nhận mới gửi được</p>` : r.qua ? html`<p class="mo">${vuaLam(r)}</p>` : ''}</div>`;

  const the = d => html`<li data-don="${d.id}"><div class="dc-dau"><div><b class="cat">${d.ten}</b><small class="so">#${d.id}, ${fmt.tien(d.tong)}</small></div>
      ${d.dnc ? soMang(d.sdt) : html`<button class="nut be" ${nutBamGoi(d.sdt, { ten: d.ten, id: d.customer_id })}>${icon('goi')}${fmt.sdt(d.sdt)}</button>`}</div>
    <small>${d.hang}</small><small>${d.dia_chi || 'Chưa có địa chỉ'}</small>
    ${App.oRuiRo(d)}${d.goi_lan ? html`<small>Lần gọi gần nhất: ${d.goi_ten.toLowerCase()}</small>` : ''}
    <div class="dc-nut">${App.co('don_tao') ? html`<button type="button" class="nut chinh" data-xac-nhan>Đã gọi xác nhận</button><button type="button" class="nut" data-khong-nghe>Không nghe máy</button>` : ''}
      ${d.chan && App.co('don_lui') ? html`<button type="button" class="nut" data-bo-qua aria-expanded="false">Bỏ qua</button>` : ''}</div>
    <div class="dc-bo" hidden>${o('Vì sao gửi mà không gọi', html`<input name="ly_do" maxlength="300" autocomplete="off" placeholder="Ví dụ: khách đã nhắn xác nhận">`, { bat: true })}<button type="button" class="nut" data-luu-bo>Cho gửi</button></div></li>`;

  /* ids: chỉ các đơn này, null thì mọi đơn chưa gửi. xong(): gọi khi đóng hộp, nếu có đơn vừa đổi */
  App.hopChan = (ids, xong = App.lamMoi, owner = '') => {
    let trang = 1, doi = false;
    const dlg = App.modal({ tieuDe: 'Gọi xác nhận trước khi gửi', rong: 'dc-hop', than: html`<div data-dc-than><p class="mo">Đang tải…</p></div>` }), than = $('[data-dc-than]', dlg);
    const tai = async () => {
      const r = await api.get('/api/don/chan', { ...(ids ? { ids: ids.slice(0, 100).join(',') } : {}), ...(owner ? { owner } : {}), trang, moi_trang: ids ? 100 : MOI });
      trang = r.trang;
      ve(than, !r.ds.length ? trong(doi ? 'Đã gọi xong các đơn này' : r.bat ? 'Không có đơn nào phải gọi' : 'Không có đơn nào nên gọi trước', doi ? 'Giờ gửi đơn được rồi.' : '')
        : html`<p class="mo">${r.bat ? 'Khách từng hoàn nhiều hoặc đơn thiếu địa chỉ thì phải gọi trước. Đơn rủi ro cao khác thì nên gọi.' : 'Các đơn này dễ bị hoàn, nên gọi khách trước khi gửi.'}</p>
          ${phanTrang({ tong: r.tong, trang: r.trang, moi: r.moi, coTrang: [r.moi] })}<ul class="dc-ds">${r.ds.map(the)}</ul>`);
    };
    const ma = b => +b.closest('[data-don]').dataset.don;
    const lam = (b, viec, bao) => App.lam(b, async () => { await viec(); doi = true; await tai(); }, bao);
    on(than, 'click', '[data-xac-nhan]', b => lam(b, () => api.post('/api/don/goi', { id: ma(b), tt: 'da_xac_nhan', ghi: '' }), `Đơn #${ma(b)}: đã gọi xác nhận`));
    on(than, 'click', '[data-khong-nghe]', b => lam(b, () => api.post('/api/don/goi', { id: ma(b), tt: 'khong_nghe', ghi: '' }), `Đơn #${ma(b)}: không nghe máy`));
    on(than, 'click', '[data-bo-qua]', b => { const h = $('.dc-bo', b.closest('li')); h.hidden = !h.hidden; b.setAttribute('aria-expanded', String(!h.hidden)); if (!h.hidden) $('input', h).focus(); });
    on(than, 'click', '[data-luu-bo]', b => lam(b, () => api.post('/api/don/chan/bo_qua', { id: ma(b), ly_do: $('input', b.closest('.dc-bo')).value.trim() }), `Đơn #${ma(b)}: cho gửi không cần gọi`));
    on(than, 'keydown', '.dc-bo input', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); $('[data-luu-bo]', i.closest('.dc-bo')).click(); } });
    on(than, 'click', '[data-trang]', b => { trang = +b.dataset.trang; App.lam(b, tai); });
    dlg.thuDong = dlg.dong; /* từng việc lưu ngay khi bấm, đóng thì khỏi hỏi lại */
    dlg.addEventListener('close', () => { if (doi) xong(); }, { once: true });
    tai().catch(e => ve(than, html`<div class="nhac do">${icon('canh')}<span>${e.message}</span></div>`));
    return dlg;
  };

  /* Nút trong khung "Bỏ qua n đơn" của Đi đơn và gửi hàng loạt: đóng hộp đang mở rồi mở hộp gọi */
  App.nutChan = ds => { const ids = ds.filter(x => x.chan).map(x => x.id); return ids.length ? html`<button type="button" class="nut be" data-hop-chan="${ids.join(',')}">Gọi xác nhận ${fmt.so(ids.length)} đơn</button>` : ''; };
  on(document, 'click', '[data-hop-chan]', b => {
    const ids = b.dataset.hopChan.split(',').map(Number), dlg = b.closest('dialog'), mo = () => App.hopChan(ids);
    if (!dlg) return mo();
    dlg.addEventListener('close', mo, { once: true }); dlg.dong();
  });

  /* ---------- Dải ở Việc hôm nay ---------- */
  App.daiChan = async (el, owner = '') => {
    if (!el || !App.co('don')) return;
    const r = await api.get('/api/don/chan', { ...(owner ? { owner } : {}), moi_trang: 1 }).catch(() => null);
    if (!r || !el.isConnected) return;
    const nen = r.tong - r.chan;
    el.hidden = !r.tong && !App.co('xem_het');
    ve(el, html`${r.tong ? html`<div class="nhac ${r.chan ? 'do' : 'vang'}">${icon('goi')}<div><b>${r.chan ? `${fmt.so(r.chan)} đơn phải gọi xác nhận mới gửi được` : `${fmt.so(nen)} đơn nên gọi trước khi gửi`}</b>
      ${r.chan && nen ? html`<p>Thêm ${fmt.so(nen)} đơn rủi ro cao nên gọi</p>` : ''}</div><button type="button" class="nut be" data-mo-chan>Xem đơn</button></div>` : ''}
      ${App.co('xem_het') ? html`<button type="button" class="nut be dc-do-nut" data-do-chan>Số đo đơn dễ hoàn</button>` : ''}`);
    el.onclick = e => { if (e.target.closest('[data-mo-chan]')) App.hopChan(null, App.lamMoi, owner); const b = e.target.closest('[data-do-chan]'); if (b) App.lam(b, xemDo); };
  };

  /* ---------- Số đo ---------- */
  const pt = x => x == null ? 'Chưa có' : `${String(x).replace('.', ',')}%`;
  const bang = (dau, ds) => html`<div class="bang dc-bang"><table><thead><tr>${dau.map((x, i) => html`<th class="${i ? 'phai' : ''}">${x}</th>`)}</tr></thead><tbody>${ds.map(r => html`<tr>${r.map((x, i) => html`<td class="${i ? 'phai so' : ''}">${x}</td>`)}</tr>`)}</tbody></table></div>`;
  async function xemDo() {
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
  }
})();
