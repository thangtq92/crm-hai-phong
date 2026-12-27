'use strict';
/* Dự án Dịch vụ: phần dùng chung của các màn. Dv.bang(ds) bảng hạng mục, Dv.gan(el) gắn nút, Dv.mo(id) ngăn chi tiết, Dv.sua(h?) thêm hoặc sửa.
   Nút nào hiện do máy chủ quyết (h.nut), màn không tự đoán quyền. */
const Dv = (() => {
  const khach = () => App.meta.du_an.dich_vu.khach || 'Khách';
  const TT = () => ['Đang làm', 'Chờ Hải Phong duyệt', `Chờ ${khach()} duyệt`, 'Xong'];
  const NUT = { gui: ['Gửi duyệt', 'len'], duyet: ['Duyệt', 'xong'], tra: ['Trả sửa', 'lui'], khach_duyet: ['Khách đã duyệt', 'xong'], khach_tra: ['Khách yêu cầu sửa', 'lui'], mo_lai: ['Mở lại', 'lap'] };
  const CHINH = ['gui', 'duyet', 'khach_duyet'];
  const nhan = h => html`<span class="dv-tt t${h.tt}">${TT()[h.tt]}</span>`;
  const han = h => !h.han ? html`<span class="mo">Chưa có hạn</span>` : h.tt === 3 ? fmt.ngay(h.han) : html`<span class="${h.tre ? 'qua-han' : ''}">${fmt.ngay(h.han)}<small>${hanChu(h.han)}</small></span>`;
  const lam = h => h.lam_id ? html`<span class="co-dd">${ddNV(h.lam_id)}<span>${App.tenNV(h.lam_id)}</span></span>` : h.lam_ngoai ? html`<span>${h.lam_ngoai}<small class="mo">Ngoài công ty</small></span>` : html`<span class="dv-chua">Chưa giao</span>`;
  const nutViec = (h, ds = h.nut) => ds.filter(v => NUT[v]).map(v => html`<button type="button" class="nut ${CHINH.includes(v) ? 'chinh' : ''}" data-dv-viec="${v}" data-id="${h.id}">${NUT[v][0]}</button>`);
  const bang = ds => html`<table class="dv-bang"><thead><tr><th>Hạng mục</th><th>Người làm</th><th>Hạn</th><th>Trạng thái</th><th><span class="an-chu">Thao tác</span></th></tr></thead><tbody>${ds.map(h => html`<tr data-dv-mo="${h.id}">
    <td class="dau-the"><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${[h.gd, h.nhom].filter(Boolean).join(' · ')}</small>${h.tt === 0 && h.tra ? html`<small class="dv-tra">Cần sửa: ${h.tra}</small>` : ''}</td>
    <td data-nhan="Người làm">${lam(h)}</td><td data-nhan="Hạn">${han(h)}</td><td data-nhan="Trạng thái">${nhan(h)}</td>
    <td class="dv-nut ${h.nut.some(v => NUT[v]) ? '' : 'bo-dd'}"><div>${nutViec(h, h.nut.filter(v => v !== 'mo_lai'))}</div></td></tr>`)}</tbody></table>`;
  const xong = () => App.lamMoi();

  /* Một bước duyệt. Bước cần chữ thì hỏi trong hộp, bước Duyệt phía Hải Phong hỏi lại một câu */
  const buoc = async (h, viec, sau = xong) => {
    const gui = f => api.post('/api/dv/hm/buoc', { id: h.id, viec, ...f });
    const oLink = (ten, goi) => o(ten, html`<input name="link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${viec === 'gui' ? h.link || '' : ''}">`, { goi });
    const oChu = (ten, them = {}) => o(ten, html`<textarea name="nd" rows="3" maxlength="2000"></textarea>`, them);
    if (viec === 'duyet') {
      if (await App.hoi(`Duyệt "${h.ten}"?`, { nut: 'Duyệt', giaiThich: h.khach_duyet ? `Duyệt xong, hạng mục chuyển sang chờ ${khach()} duyệt.` : 'Hạng mục này không cần khách duyệt, duyệt xong là hoàn thành.' })) await App.lam(null, async () => { await gui({}); await sau(); }, 'Đã duyệt');
      return;
    }
    const than = { gui: () => html`${oLink('Link kết quả', 'Người duyệt mở link này để xem')}${oChu('Ghi chú cho người duyệt')}`,
      khach_duyet: () => html`${o(`Người duyệt phía ${khach()}`, html`<input name="khach_ten" maxlength="80" autocomplete="off">`, { bat: true })}${o('Ngày khách duyệt', oNgay('khach_ngay', homNay(), { max: homNay() }), { bat: true })}${oLink('Bằng chứng', 'Link email, tin nhắn hoặc biên bản. Không có link thì ghi rõ ở ô dưới')}${oChu('Khách xác nhận thế nào')}`,
    }[viec] || (() => oChu({ tra: 'Cần sửa gì', khach_tra: `${khach()} yêu cầu sửa gì`, mo_lai: 'Vì sao mở lại' }[viec], { bat: true, goi: 'Người làm sẽ thấy lời này ở việc của họ' }));
    App.modal({ tieuDe: NUT[viec][0], rong: 'nho', nut: { gui: 'Gửi duyệt', khach_duyet: 'Ghi khách đã duyệt', mo_lai: 'Mở lại' }[viec] || 'Trả về cho người làm',
      than: html`<div class="luoi mot"><p class="mo">${h.ten}</p>${than()}</div>`,
      luu: async f => { await gui(f); App.toast(viec === 'gui' ? 'Đã gửi duyệt' : 'Đã lưu'); await sau(); } });
  };

  const buocHinh = h => html`<ol class="dv-buoc">${['Đang làm', 'Hải Phong duyệt', ...(h.khach_duyet ? [`${khach()} duyệt`] : []), 'Xong'].map((t, i, a) => { const vt = h.tt === 3 ? a.length - 1 : h.tt; return html`<li class="${i < vt || h.tt === 3 ? 'qua' : i === vt ? 'nay' : ''}"><i>${i < vt || h.tt === 3 ? icon('xong') : i + 1}</i><span>${t}</span></li>`; })}</ol>`;
  const chiTiet = h => html`${buocHinh(h)}
    ${h.tt === 0 && h.tra ? html`<p class="nhac vang">${icon('canh')}<span><b>Cần sửa:</b> ${h.tra}</span></p>` : ''}
    <div class="dv-viec">${nutViec(h)}${h.nut.includes('sua') ? html`<button type="button" class="nut" data-dv-sua>${icon('sua')}Sửa</button>` : ''}${h.nut.includes('bo') ? html`<button type="button" class="nut-icon" data-dv-bo aria-label="Bỏ hạng mục" title="Bỏ hạng mục">${icon('xoa')}</button>` : ''}</div>
    <dl class="dv-tin"><div><dt>Người làm</dt><dd>${lam(h)}</dd></div><div><dt>Hạn</dt><dd>${han(h)}</dd></div><div><dt>Người duyệt Hải Phong</dt><dd>${h.duyet_id ? App.tenNV(h.duyet_id) : 'Ai có quyền duyệt cũng được'}</dd></div><div><dt>Giai đoạn</dt><dd>${h.gd || 'Chưa xếp'}</dd></div>
      ${h.nhom ? html`<div><dt>Loại</dt><dd>${h.nhom}</dd></div>` : ''}${h.khach_ten ? html`<div><dt>${khach()} duyệt</dt><dd>${h.khach_ten}, ${fmt.ngay(h.khach_ngay)}</dd></div>` : ''}</dl>
    ${h.link ? html`<a class="nut dv-link" href="${h.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở kết quả</a>` : ''}
    ${h.mo_ta ? html`<h3>Mô tả</h3><p class="xuong">${h.mo_ta}</p>` : ''}${h.xong_khi ? html`<h3>Xong khi</h3><p class="xuong">${h.xong_khi}</p>` : ''}
    <h3>Lịch sử</h3><div class="dv-ghi"><input name="nd" maxlength="2000" autocomplete="off" placeholder="Ghi chú nội bộ, khách không thấy" aria-label="Ghi chú nội bộ"><button type="button" class="nut" data-dv-ghi>Ghi</button></div>
    ${h.lich_su.length ? '' : html`<p class="mo">Chưa có thay đổi nào.</p>`}<ul class="dv-ls">${h.lich_su.map(b => html`<li>${b.user_id ? ddNV(b.user_id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}<div><p><b>${b.user_id ? App.tenNV(b.user_id) : 'Hệ thống'}</b> ${b.viec}<small class="mo">${fmt.gio(b.luc)}</small></p>${b.nd ? html`<p class="xuong">${b.nd}</p>` : ''}${b.link ? html`<a href="${b.link}" target="_blank" rel="noopener noreferrer">Mở link kèm theo</a>` : ''}</div></li>`)}</ul>`;

  const mo = async id => {
    let h; try { h = await api.get('/api/dv/hm/mot', { id }); } catch (e) { return App.toast(e.message, 'loi'); }
    const d = App.modal({ tieuDe: h.ten, keo: true, than: html`<div class="dv-ct"></div>` }), noi = $('.dv-ct', d);
    const lai = async () => { h = await api.get('/api/dv/hm/mot', { id }); $('h2', d).textContent = h.ten; ve(noi, chiTiet(h)); App.lamMoi(); };
    ve(noi, chiTiet(h));
    on(d, 'click', '[data-dv-viec]', b => buoc(h, b.dataset.dvViec, lai));
    on(d, 'click', '[data-dv-sua]', () => sua(h, lai));
    on(d, 'click', '[data-dv-bo]', async b => { if (await App.hoi(`Bỏ "${h.ten}"?`, { nut: 'Bỏ hạng mục', nguy: true, giaiThich: 'Hạng mục không còn trong kế hoạch, phiếu giao việc đi kèm cũng đóng lại. Nhật ký vẫn giữ.' })) await App.lam(b, async () => { await api.post('/api/dv/hm/bo', { id: h.id }); d.dong(); await App.lamMoi(); }, 'Đã bỏ hạng mục'); });
    /* Ngăn kéo đã là một biểu mẫu nên ô ghi chú không lồng biểu mẫu thứ hai */
    const ghi = () => App.lam($('[data-dv-ghi]', d), async () => { await api.post('/api/dv/hm/loi', { id: h.id, nd: $('.dv-ghi input', d).value.trim() }); await lai(); }, 'Đã ghi');
    on(d, 'click', '[data-dv-ghi]', ghi);
    on(d, 'keydown', '.dv-ghi input', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); ghi(); } });
  };

  const sua = async (h = null, sau = xong, dat = {}) => {
    let c; try { c = await api.get('/api/dv/chon'); } catch (e) { return App.toast(e.message, 'loi'); }
    const x = h || { khach_duyet: 1, lam_ngoai: App.meta.du_an.dich_vu.doi_lam, ...dat }, nhom = [...new Set([...App.meta.du_an.dich_vu.nhom, ...c.nhom])];
    const nguoi = App.meta.users.filter(u => u.active || u.id === x.lam_id), duyet = nguoi.filter(u => c.nguoi_duyet.includes(u.id));
    App.modal({ tieuDe: h ? 'Sửa hạng mục' : 'Thêm hạng mục', nut: h ? 'Lưu' : 'Thêm hạng mục',
      than: html`<div class="luoi">${o('Tên hạng mục', html`<input name="ten" maxlength="160" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}
        ${o('Giai đoạn', chon('gd_id', c.gd.map(g => [g.id, g.ten]), x.gd_id || '', { rong: 'Chưa xếp' }))}${o('Loại', html`<input name="nhom" maxlength="40" list="dv-nhom" autocomplete="off" value="${x.nhom || ''}"><datalist id="dv-nhom">${nhom.map(n => html`<option value="${n}"></option>`)}</datalist>`, { goi: 'Chọn hoặc gõ loại mới' })}
        ${o('Người làm', chon('lam', [...nguoi.map(u => [u.id, u.name]), ['ngoai', 'Đội ngoài công ty']], x.lam_id || (x.lam_ngoai ? 'ngoai' : ''), { rong: 'Chưa giao' }), { goi: 'Giao người trong công ty thì họ nhận phiếu giao việc ngay' })}
        ${o('Tên đội ngoài', html`<input name="lam_ngoai" maxlength="60" autocomplete="off" value="${x.lam_ngoai || ''}">`)}
        ${o('Người duyệt Hải Phong', chon('duyet_id', duyet.map(u => [u.id, u.name]), x.duyet_id || '', { rong: 'Ai có quyền duyệt cũng được' }))}
        ${o('Hạn', oNgay('han', x.han))}${o('Bắt đầu', oNgay('tu', x.tu))}
        <label class="kiem ca"><input type="checkbox" name="khach_duyet" ${x.khach_duyet ? 'checked' : ''}><span>Cần ${khach()} duyệt trước khi tính là xong</span></label>
        ${o('Mô tả', html`<textarea name="mo_ta" rows="3" maxlength="4000">${x.mo_ta || ''}</textarea>`, { ca: true })}${o('Xong khi', html`<textarea name="xong_khi" rows="2" maxlength="1000">${x.xong_khi || ''}</textarea>`, { ca: true, goi: 'Điều kiện kiểm được bằng có hoặc không' })}
        ${o('Link tài liệu', html`<input name="link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${x.link || ''}">`, { ca: true })}</div>`,
      mo: d => { const xem = () => { $('[name=lam_ngoai]', d).closest('.o').hidden = $('[name=lam]', d).value !== 'ngoai'; }; xem(); on(d, 'change', '[name=lam]', xem); },
      luu: async (f, d) => {
        if (!f.ten) { $('[name=ten]', d).focus(); throw new Error('Nhập tên hạng mục'); }
        if (f.lam === 'ngoai' && !f.lam_ngoai) { $('[name=lam_ngoai]', d).focus(); throw new Error('Nhập tên đội làm'); }
        const { lam: ai, ...g } = f;
        await api.post('/api/dv/hm', { ...g, ...(h ? { id: h.id, updated: h.updated } : {}), lam_id: ai === 'ngoai' ? '' : ai, lam_ngoai: ai === 'ngoai' ? f.lam_ngoai : '' });
        App.toast(h ? 'Đã lưu' : 'Đã thêm hạng mục'); await sau();
      } });
  };

  /* Gắn một lần cho cả màn. tim(id) trả hạng mục đang hiện */
  const gan = (el, tim) => {
    on(el, 'click', '[data-dv-viec]', (b, e) => { e.stopPropagation(); buoc(tim(+b.dataset.id), b.dataset.dvViec); });
    on(el, 'click', '[data-dv-mo]', (r, e) => { if (!e.target.closest('[data-dv-viec], a')) mo(+r.dataset.dvMo); });
  };
  return { khach, TT, nhan, han, lam, bang, buoc, mo, sua, gan, nutViec };
})();
App.moHangMuc = Dv.mo;
