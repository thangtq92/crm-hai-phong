'use strict';
/* Kết quả nộp khi gửi duyệt (link, chữ, ảnh), các cấp duyệt nội bộ, khó khăn và giải pháp của một hạng mục. dv-chung.js gọi vào đây. */
const DvKq = (() => {
  const ANH = 10, TOI_DA = 20;
  const nhieuCap = h => h.so_cap > 1, cuoi = h => !nhieuCap(h) || h.cap_nay >= h.so_cap;
  const tenCap = i => i ? App.tenNV(i) : 'Ai có quyền duyệt cũng được';
  /* Dòng ngắn cho thẻ và bảng: đang chờ cấp nào, ai */
  const choCap = h => nhieuCap(h) && h.tt === 1 ? html`<span class="dv-cap-cho">Chờ cấp ${h.cap_nay}/${h.so_cap}: ${tenCap(h.cho_id)}</span>` : '';

  /* Các ô thêm kết quả trong hộp Gửi duyệt. Ô không đặt name nên không lẫn vào dữ liệu biểu mẫu, lay(d) gom lại lúc gửi */
  const oNop = () => html`<fieldset class="dv-nop"><legend>Kết quả khác</legend><small class="mo">Thêm được nhiều link, đoạn chữ, ảnh</small><ul data-kq-ds></ul>
    <div class="dv-nop-nut"><button type="button" class="nut" data-kq-them="link">${icon('them')}Thêm link</button><button type="button" class="nut" data-kq-them="chu">${icon('them')}Thêm đoạn chữ</button><label class="nut">${icon('len')}<span>Thêm ảnh</span><input type="file" class="an-chu" accept="image/jpeg,image/png,image/webp" multiple data-kq-tep></label></div></fieldset>`;
  const O = {
    link: () => html`<input type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" aria-label="Link" data-nd><input maxlength="120" autocomplete="off" placeholder="Tên link, ví dụ Bản dịch" aria-label="Tên link" data-ten>`,
    chu: () => html`<textarea rows="3" maxlength="4000" aria-label="Đoạn chữ" data-nd></textarea>`,
    anh: ma => html`<img src="${anhUrl(ma)}" alt=""><input type="hidden" value="${ma}" data-nd><input maxlength="120" autocomplete="off" placeholder="Tên ảnh" aria-label="Tên ảnh" data-ten>`,
  };
  const ganNop = d => {
    const noi = $('[data-kq-ds]', d), dem = l => $$(l ? `li[data-loai=${l}]` : 'li', noi).length;
    const them = (loai, ma) => {
      if (dem() >= TOI_DA) return App.toast(`Mỗi lần gửi tối đa ${TOI_DA} kết quả`, 'loi');
      const li = document.createElement('li'); li.dataset.loai = loai;
      ve(li, html`<div>${O[loai](ma)}</div><button type="button" class="nut-icon" data-kq-bo aria-label="Bỏ kết quả này">${icon('dong')}</button>`); noi.append(li);
      if (loai !== 'anh') $('[data-nd]', li).focus();
    };
    on(d, 'click', '[data-kq-them]', b => them(b.dataset.kqThem));
    on(d, 'click', '[data-kq-bo]', b => b.closest('li').remove());
    on(d, 'change', '[data-kq-tep]', async f => {
      const tep = [...f.files], hop = f.closest('.dv-nop'), gui = $('footer .chinh', d); f.value = '';
      if (dem('anh') + tep.length > ANH) return App.toast(`Mỗi lần gửi tối đa ${ANH} ảnh`, 'loi');
      hop.classList.add('dang-nap'); gui.disabled = true; /* chưa gửi xong ảnh thì chưa cho gửi duyệt, kẻo thiếu ảnh */
      try { for (const t of tep) them('anh', await App.taiAnh(t)); } catch (e) { App.toast(e.message, 'loi'); } finally { hop.classList.remove('dang-nap'); gui.disabled = false; }
    });
  };
  const lay = d => $$('[data-kq-ds] li', d).map(li => ({ loai: li.dataset.loai, nd: $('[data-nd]', li).value.trim(), ten: $('[data-ten]', li)?.value.trim() || '' })).filter(k => k.nd);

  const mot = k => k.loai === 'link' ? html`<li><a href="${k.nd}" target="_blank" rel="noopener noreferrer">${icon('ra')}<span>${k.ten || k.nd}</span></a></li>` : html`<li>${k.ten ? html`<b>${k.ten}</b>` : ''}<p class="xuong">${k.nd}</p></li>`;
  const lan = (n, ds) => { const anh = ds.filter(k => k.loai === 'anh'), khac = ds.filter(k => k.loai !== 'anh'), a = ds[0]; return html`<p class="dv-kq-dau"><b>Lần gửi ${n}</b><small class="mo">${App.tenNV(a.boi)}, ${fmt.gio(a.luc)}</small>${a.duyet ? html`<em class="dv-uu dv-da-duyet">${icon('xong')}Đã duyệt</em>` : ''}</p>
    ${khac.length ? html`<ul class="dv-kq">${khac.map(mot)}</ul>` : ''}${anh.length ? html`<div class="dv-kq-anh">${anh.map(k => html`<a href="${anhUrl(k.nd, false)}" target="_blank" rel="noopener" title="${k.ten || 'Mở ảnh lớn'}"><img src="${anhUrl(k.nd)}" alt="${k.ten || 'Ảnh kết quả'}" loading="lazy"></a>`)}</div>` : ''}`; };
  /* Lần gửi mới nhất hiện ngay, các lần trước gập lại */
  const ketQua = h => {
    const cac = [...new Set(h.ket_qua.map(k => k.lan))]; if (!cac.length) return '';
    const [dau, ...cu] = cac.map(n => lan(n, h.ket_qua.filter(k => k.lan === n)));
    return html`<h3>Kết quả</h3>${dau}${cu.length ? html`<details class="dv-kq-cu"><summary>Các lần gửi trước (${cu.length})</summary>${cu}</details>` : ''}`;
  };

  const capDuyet = h => !nhieuCap(h) ? '' : html`<h3>Các cấp duyệt</h3><ol class="dv-cap">${h.ds_duyet.map((c, i) => { const nay = h.tt === 1 && h.cap_nay === i + 1; return html`<li class="${c.luc ? 'qua' : nay ? 'nay' : ''}"><i>${c.luc ? icon('xong') : i + 1}</i><span><b>${tenCap(c.id)}</b><small class="mo">Cấp ${i + 1}, ${c.luc ? `đã duyệt ${fmt.gio(c.luc)}` : nay ? 'đang chờ' : 'chưa tới lượt'}</small></span></li>`; })}</ol>`;

  const nhanXet = h => !h.kho_khan && !h.giai_phap && !h.ghi_nx ? '' : html`${h.kho_khan ? html`<h3>Khó khăn</h3><p class="xuong">${h.kho_khan}</p>` : ''}${h.giai_phap ? html`<h3>Giải pháp</h3><p class="xuong">${h.giai_phap}</p>` : ''}${h.ghi_nx ? html`<button type="button" class="nut" data-dv-nx>${icon('sua')}${h.kho_khan || h.giai_phap ? 'Sửa khó khăn, giải pháp' : 'Ghi khó khăn, giải pháp'}</button>` : ''}`;
  const suaNx = (h, sau) => App.modal({ tieuDe: 'Khó khăn, giải pháp', rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot"><p class="mo">${h.ten}</p>${o('Khó khăn', html`<textarea name="kho_khan" rows="4" maxlength="2000">${h.kho_khan || ''}</textarea>`)}${o('Giải pháp', html`<textarea name="giai_phap" rows="4" maxlength="2000">${h.giai_phap || ''}</textarea>`, { goi: 'Cách xử lý đề xuất hoặc đã làm. Chỉ nội bộ thấy' })}</div>`,
    luu: async f => { await api.post('/api/dv/hm/nhan-xet', { id: h.id, updated: h.updated, ...f }); App.toast('Đã lưu'); await sau(); } });
  /* Cấp 1 tới cấp chưa phải cuối: chỉ hỏi lại một câu, chưa hỏi hạn khách */
  const duyetCap = async (h, gui, sau) => { if (await App.hoi(`Duyệt "${h.ten}"?`, { nut: `Duyệt cấp ${h.cap_nay}/${h.so_cap}`, giaiThich: `Duyệt xong thì chuyển sang cấp ${h.cap_nay + 1}: ${tenCap(h.ds_duyet[h.cap_nay].id)}.` })) await App.lam(null, async () => { await gui({}); await sau(); }, `Đã duyệt cấp ${h.cap_nay}/${h.so_cap}`); };
  return { cuoi, choCap, oNop, ganNop, lay, ketQua, capDuyet, nhanXet, suaNx, duyetCap };
})();
