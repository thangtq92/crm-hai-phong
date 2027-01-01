'use strict';
/* Nhiều người làm chung một hạng mục: ô chọn trong hộp thêm, sửa và cách ghi tên ở các màn. h.lam_id là người làm chính, h.cung là mã những người cùng làm. Nạp trước dv-chung.js. */
const DvCung = (() => {
  const TOI_DA = 10, KHAC = ['ngoai', 'ai'];
  const la = (h, id) => h.lam_id === id || (h.cung || []).includes(id);
  /* Một dòng chữ cho chỗ hẹp: "An +2" */
  const chu = (h, trongChu = 'Chưa giao') => h.lam_id ? App.tenNV(h.lam_id) + (h.cung?.length ? ` +${h.cung.length}` : '') : h.lam_ngoai || trongChu;
  const meo = h => h.cung?.length ? `Làm chính: ${App.tenNV(h.lam_id)}. Cùng làm: ${h.cung.map(i => App.tenNV(i)).join(', ')}` : '';
  const ten = h => html`<span class="co-dd" title="${meo(h)}">${ddNV(h.lam_id)}<span>${App.tenNV(h.lam_id)}${h.cung?.length ? html` <b class="cl-them so" aria-label="và ${h.cung.length} người cùng làm">+${h.cung.length}</b>` : ''}</span></span>`;
  const day = h => html`<span class="cl-day"><span class="co-dd">${ddNV(h.lam_id)}<span>${App.tenNV(h.lam_id)} <em class="cl-chinh">chính</em></span></span>${h.cung.map(i => html`<span class="co-dd">${ddNV(i)}<span>${App.tenNV(i)}</span></span>`)}</span>`;

  /* Ô chọn. Người bấm đầu tiên là chính; từ hai người trở lên thì hiện ô đổi người chính. Giá trị gửi đi nằm ở input ẩn lam: mã người chính, 'ngoai', 'ai' hoặc trống */
  const o = (x, nguoi) => html`<div class="o ca cl-o"><fieldset class="mk-chon"><legend>Người làm</legend>${nguoi.map(u => html`<label><input type="checkbox" data-cl="${u.id}" ${la(x, u.id) ? 'checked' : ''}><span>${u.name}<em class="cl-chinh" hidden>chính</em></span></label>`)}<label><input type="checkbox" data-cl="ngoai" ${!x.lam_id && x.lam_ngoai && !x.ai ? 'checked' : ''}><span>Đội ngoài công ty</span></label>${DvAi.bat() ? html`<label class="ai-chon"><input type="checkbox" data-cl="ai" ${x.ai ? 'checked' : ''}><span>${icon('nao')}Nhân sự AI</span></label>` : ''}</fieldset><div class="ai-o" hidden>${DvAi.bat() ? html`${DvAi.oChon('ai', x.ai || 'tu')}${DvAi.nhacCho()}` : ''}</div>
    <input type="hidden" name="lam" value="${x.lam_id || (x.ai ? 'ai' : x.lam_ngoai ? 'ngoai' : '')}"><small class="goi" data-cl-goi></small>
    <label class="cl-doi" hidden><span>Người làm chính, chịu trách nhiệm</span><select data-cl-chinh></select></label></div>`;

  /* Trả hàm đọc danh sách người cùng làm */
  const gan = (d, x, xem) => {
    const lam = $('[name=lam]', d), oChon = i => $(`[data-cl="${i}"]`, d); let ds = [x.lam_id, ...(x.cung || [])].filter(Boolean);
    const veLai = () => {
      if (!KHAC.includes(lam.value)) lam.value = ds[0] || ''; $('.ai-o', d).hidden = lam.value !== 'ai';
      $$('[data-cl]', d).forEach(i => { i.checked = KHAC.includes(i.dataset.cl) ? lam.value === i.dataset.cl : ds.includes(+i.dataset.cl); const c = $('.cl-chinh', i.parentElement); if (c) c.hidden = ds.length < 2 || ds[0] !== +i.dataset.cl; });
      $('.cl-doi', d).hidden = ds.length < 2; ve($('[data-cl-chinh]', d), html`${ds.map(i => html`<option value="${i}">${App.tenNV(i)}</option>`)}`); $('[data-cl-chinh]', d).value = ds[0] || '';
      $('[data-cl-goi]', d).textContent = ds.length > 1 ? `${ds.length} người làm. Người chính nhận phiếu giao việc, những người còn lại nhận chuông báo` : lam.value === 'ngoai' ? 'Ghi tên đội ở ô bên dưới' : lam.value === 'ai' ? DvAi.goi($('[name=ai]', d).value) : 'Chọn được nhiều người. Người chọn đầu tiên là người làm chính';
      xem();
    };
    on(d, 'change', '[data-cl]', i => {
      const k = i.dataset.cl;
      if (KHAC.includes(k)) { ds = []; lam.value = i.checked ? k : ''; }
      else if (!i.checked) ds = ds.filter(n => n !== +k);
      else if (ds.length > TOI_DA) App.toast(`Tối đa ${TOI_DA} người cùng làm`, 'loi');
      else { lam.value = ''; ds.push(+k); }
      veLai(); oChon(k).focus({ preventScroll: true });
    });
    on(d, 'change', '[name=ai]', veLai);
    on(d, 'change', '[data-cl-chinh]', s => { ds = [+s.value, ...ds.filter(n => n !== +s.value)]; veLai(); });
    veLai();
    return () => KHAC.includes(lam.value) ? [] : ds.slice(1);
  };
  return { la, chu, meo, ten, day, o, gan };
})();
