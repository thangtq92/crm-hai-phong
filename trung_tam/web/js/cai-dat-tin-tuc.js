'use strict';
/* Cài đặt hệ thống, mục Trang của tôi: bật tắt Tin tức ngoài giờ, thêm bớt báo, sửa từ lọc, xem báo nào đang lấy được và tin nào đã bị lọc */
App.caiDatTinTuc = async (el, dong) => {
  const { congTac } = App.tbPhan; let D = await api.get('/tt/api/tin-tuc/cai-dat'), hen;
  const dat = async (b, than, chu) => { const ok = await App.lam(b, async () => { D = await api.post('/tt/api/tin-tuc/cai-dat', than); }, chu); if (ok || 'bat' in than) hien(); return ok; }; /* lưu từ không được thì giữ nguyên chữ đang gõ */
  const tinhBao = b => !b.bat ? 'Đang tắt, tin của báo này không hiện' : !D.bat ? 'Chưa bật' : b.loi && !b.so ? b.loi : b.so ? `${fmt.so(b.so)} tin đang giữ, lọc bỏ ${fmt.so(b.bo)}${b.hong ? `. ${b.hong} chuyên mục chưa lấy được` : ''}` : D.dang ? 'Đang lấy tin' : 'Chưa có tin';
  const hien = () => {
    ve(el, html`<section class="khoi ct-khoi ctt">${dong('Tin tức ngoài giờ', 'Hiện ở Trang của tôi khi hết ca, nghỉ trưa, ngày nghỉ. Bật thì máy chủ tự lấy tiêu đề, tóm tắt, ảnh từ các báo dưới đây, 30 phút một lần', congTac('Bật tin tức ngoài giờ', D.bat, false, 'data-bat-tin'))}
      ${D.bat ? dong('Lượt lấy tin gần nhất', D.dang ? 'Đang lấy tin' : D.luc ? fmt.gio(D.luc) : 'Chưa lấy lượt nào', html`<button type="button" class="nut" data-lay ${D.dang ? 'disabled' : ''}>Lấy tin ngay</button>`) : ''}
      <div class="ctb-dau"><h3>Các báo được dùng</h3>${D.bao.filter(b => b.them).length < D.bao_toi_da ? html`<button type="button" class="nut" data-them-bao>${icon('them')}Thêm báo</button>` : ''}</div>
      ${D.bao.map(b => html`<div class="ch-dong ctb-dong ${b.bat ? '' : 'tat'}" data-ma="${b.ma}"><div><b>${b.ten}</b><small class="mo">${tinhBao(b)}</small></div><span class="mo">${b.may}</span>${b.them ? html`<button type="button" class="nut be" data-sua-bao>Sửa</button><button type="button" class="nut be" data-bo-bao>Bỏ</button>` : ''}${congTac('Dùng tin của ' + b.ten, b.bat, false, 'data-bat-bao')}</div>`)}
      <p class="mo">Ai đã tự chọn báo ở Trang của tôi thì phải tự chọn thêm báo mới.</p>
      <h3>Từ dùng để lọc tin</h3><p class="mo">Tin có một trong các từ này ở tiêu đề hoặc tóm tắt thì không hiện. Các từ cách nhau bằng dấu phẩy.</p>
      <textarea class="ctt-tu" name="tu" aria-label="Từ dùng để lọc tin">${D.tu.join(', ')}</textarea>
      <div class="ct-duoi"><button type="button" class="nut chinh" data-luu-tu>Lưu từ lọc</button>${D.san ? '' : html`<button type="button" class="nut" data-tu-san>Dùng lại danh sách có sẵn</button>`}</div>
      ${D.da_bo.length ? html`<h3>Tin vừa bị lọc</h3><ul class="ctt-bo">${D.da_bo.map(t => html`<li>${t.tieu}<small>${t.bao}, vì có từ “${t.bo}”</small></li>`)}</ul>` : ''}</section>`);
    /* Đang lấy tin thì hỏi lại cho tới khi xong, trừ lúc người dùng đang sửa từ */
    clearTimeout(hen); if (D.dang) hen = setTimeout(async () => { if (!el.isConnected || document.activeElement?.name === 'tu') return; try { D = await api.get('/tt/api/tin-tuc/cai-dat'); hien(); } catch { /* lần mở sau xem lại */ } }, 4000);
  };
  hien();
  on(el, 'change', '[data-bat-tin]', async c => { if (await dat(null, { bat: c.checked }, c.checked ? 'Đã bật, tin sẽ có sau ít phút' : 'Đã tắt') && D.bat) { D.dang = true; hien(); } });
  on(el, 'click', '[data-lay]', async b => { if (await dat(b, { lay: true }, 'Đang lấy tin')) { D.dang = true; hien(); } });
  on(el, 'click', '[data-luu-tu]', b => dat(b, { tu: $('[name=tu]', el).value.split(/[,\n]/).map(t => t.trim()).filter(Boolean) }, 'Đã lưu, áp dụng cho cả tin đang có'));
  /* Thêm, sửa, tắt, bỏ báo. Báo có sẵn chỉ tắt được */
  const cua = n => D.bao.find(b => b.ma === n.closest('[data-ma]').dataset.ma), nhan = r => { D = r; if (D.bat) D.dang = true; hien(); };
  on(el, 'click', '[data-them-bao]', () => App.hopBaoTin(D, null, nhan)); on(el, 'click', '[data-sua-bao]', n => App.hopBaoTin(D, cua(n), nhan));
  on(el, 'change', '[data-bat-bao]', async c => { const b = cua(c), bat = c.checked; if (!await App.lam(null, async () => { D = await api.post('/tt/api/tin-tuc/nguon/bat', { ma: b.ma, bat }); if (bat && D.bat) D.dang = true; }, bat ? `Đã bật ${b.ten}` : `Đã tắt ${b.ten}`)) { c.checked = !bat; return; } hien(); });
  on(el, 'click', '[data-bo-bao]', async n => { const b = cua(n); if (await App.hoi(`Bỏ ${b.ten}?`, { giaiThich: 'Tin đang có của báo này cũng bị xóa. Chỉ muốn tạm ngừng thì tắt công tắc.', nut: 'Bỏ báo', nguy: true })) App.lam(n, async () => { D = await api.post('/tt/api/tin-tuc/nguon/bo', { ma: b.ma }); hien(); }, `Đã bỏ ${b.ten}`); });
  on(el, 'click', '[data-tu-san]', async b => { if (await App.hoi('Dùng lại danh sách có sẵn?', { giaiThich: 'Các từ bạn đã thêm hoặc bỏ sẽ mất.', nut: 'Dùng lại', nguy: true })) dat(b, { san: true }, 'Đã dùng lại danh sách có sẵn'); });
};
