'use strict';
/* Đón người mới 30 ngày, nằm ở Trang của tôi: phần của người mới (bốn mốc) và phần của quản lý (ai tới mốc nào, bấm Bắt đầu). Chỉ tải khi máy chủ báo có phần này. Dữ liệu: nguoi_moi.py */
App.nguoiMoi = async host => {
  const U = '/tt/api/nguoi-moi', TT = { xong: ['Xong', 'tot'], lam: ['Đang làm', 'dang'], tre: ['Trễ', 'xau'], sau: ['Chưa tới', 'dung'] }, BUOC = ['Chờ nhận', 'Đang làm', 'Chờ duyệt', 'Đã xong'];
  let D, q = { trang: 1, moi: 10 };
  const taiViec = async () => { const p = App.pages['muc-tieu']; if (p._sau) await taiJs(p._sau); };
  const nhan = tt => html`<span class="tt ${TT[tt][1]}">${TT[tt][0]}</span>`;

  /* ---------- Người mới xem phần của mình ---------- */
  const dongViec = (M, v) => {
    if (v.k === 'viec') return html`<li class="${v.xong ? 'xong' : ''}">${v.xong ? icon('xong') : icon('viec')}<span>${v.ten}${M.viec ? html`<small>${M.viec.ten}. ${BUOC[M.viec.tt]}, hạn ${fmt.ngay(M.viec.han)}</small>` : html`<small>Quản lý sẽ giao cho bạn</small>`}</span>${M.viec ? html`<button type="button" class="nut be" data-nm-mo="${M.viec.id}">Mở việc</button>` : ''}</li>`;
    if (v.k === 'y') return html`<li class="${v.xong ? 'xong' : ''}">${v.xong ? icon('xong') : icon('sua')}<span>${v.ten}${M.y_mo ? '' : html`<small>Mở từ ${fmt.ngay(M.moc.at(-1).ngay)}</small>`}</span>${M.y_mo ? html`<button type="button" class="nut be" data-nm-y>${v.xong ? 'Xem, sửa' : 'Viết'}</button>` : ''}</li>`;
    return html`<li class="${v.xong ? 'xong' : ''}"><label><input type="checkbox" data-nm-xong="${v.k}" ${v.xong ? 'checked' : ''}><span>${v.ten}</span></label>${v.bai && M.co_bai ? html`<a href="/huong-dan/${v.bai}.html" target="_blank" rel="noopener" aria-label="Mở bài: ${v.ten}">Đọc bài</a>` : ''}</li>`;
  };
  const veMinh = M => Tam.the({ icon: 'nguoi', ten: '30 ngày đầu của bạn', phu: M.ngay <= 30 ? `Ngày ${M.ngay}/30` : 'Đã qua 30 ngày' }, html`<p class="nm-kem">Người đi kèm: <b>${M.kem_ten}</b>${M.kem_nghi ? ' (đã nghỉ việc)' : ''}${M.ql_ten ? html`. Quản lý: <b>${M.ql_ten}</b>` : ''}. ${M.kem_nghi ? 'Nhờ quản lý chọn người đi kèm khác.' : 'Vướng gì cứ hỏi hai người này.'}</p>
    <div class="nm-moc">${M.moc.map(m => html`<section class="nm-${m.tt} ${m.so === 30 && M.y_mo ? 'nm-bung' : ''}"><h4>Ngày ${m.so}<small>${fmt.ngayNgan(m.ngay)}</small>${nhan(m.tt)}</h4><ul>${m.viec.map(v => dongViec(M, v))}</ul></section>`)}</div>`, 'nm-toi');
  const vietY = M => App.modal({
    tieuDe: 'Một điều nên sửa ở công ty', nut: 'Gửi',
    than: html`${o('Theo bạn, điều gì nên sửa trước', html`<textarea name="y" rows="5" maxlength="1000" placeholder="Ví dụ: Người mới không biết hỏi ai khi thiếu hàng mẫu">${M.y}</textarea>`, { ca: true, bat: true, goi: M.ai_doc })}`,
    luu: async f => { if (f.y.length < 10) throw new Error('Viết ít nhất một câu, để người đọc hiểu cần sửa gì'); await api.post(U + '/y', { y: f.y }); App.toast('Đã gửi. Cảm ơn bạn'); await lai(); },
  });

  /* ---------- Quản lý, Nhân sự xem tiến độ ---------- */
  const moc = r => html`<ol class="nm-cham" aria-label="Bốn mốc">${r.moc.map(m => html`<li class="nm-${m.tt}" title="Ngày ${m.so} (${fmt.ngayNgan(m.ngay)}): ${TT[m.tt][0]}, ${m.viec.filter(v => v.xong).length}/${m.viec.length} mục"><b>Ngày ${m.so}</b><small>${m.viec.filter(v => v.xong).length}/${m.viec.length}</small><span class="an-chu">${TT[m.tt][0]}</span></li>`)}</ol>`;
  const ai = (r, phu) => html`<div class="nm-ai"><b>${r.ten}</b><small>${phu}</small></div>`;
  const viecDau = r => r.viec ? `Việc đầu tiên: ${r.viec.ten}, ${BUOC[r.viec.tt].toLowerCase()}` : 'Chưa giao việc đầu tiên';
  const dong = r => html`<li>${ai(r, [r.phong, r.ngay <= 30 ? `ngày ${r.ngay}/30` : 'đã qua 30 ngày', `đi kèm: ${r.kem_ten}${r.kem_nghi ? ' (đã nghỉ việc, cần đổi người)' : ''}`].filter(Boolean).join(', '))}${moc(r)}<div class="nm-viec"><small>${viecDau(r)}</small>${r.y ? html`<button type="button" class="nut be" data-nm-doc="${r.id}">Đọc điều nên sửa</button>` : r.y_co ? html`<small>Đã viết điều nên sửa</small>` : ''}</div>
    <div class="nm-nut">${r.bam && r.giao && !r.viec ? html`<button type="button" class="nut be" data-nm-giao="${r.id}">Giao việc đầu tiên</button>` : ''}${r.bam ? html`<button type="button" class="nut-icon" data-nm-khac="${r.id}" aria-label="Thao tác khác với ${r.ten}">${icon('ba_cham')}</button>` : ''}</div></li>`;
  const cho = r => html`<li>${ai(r, [r.phong, `vào làm ${fmt.ngay(r.ngay_vao)}, ngày ${r.ngay}/30`].filter(Boolean).join(', '))}<div class="nm-viec"><small>${!r.tk ? 'Chưa có tài khoản CRM, tạo tài khoản trước' : r.trung ? 'Ngày vào trùng ngày lập hồ sơ. Người làm lâu rồi thì đừng bấm, nhờ Nhân sự sửa ngày vào' : 'Chưa bắt đầu'}</small></div><div class="nm-nut">${r.tk ? html`<button type="button" class="nut be" data-nm-bat="${r.id}">Bắt đầu</button>` : ''}</div></li>`;
  const veQL = () => !D.ds.length && !D.tong && !D.cho.length && !D.thieu.length ? '' : Tam.the({ icon: 'khach', ten: 'Người mới', phu: D.tong ? `${D.tong} người đã bắt đầu` : '' }, html`${phanTrang({ tong: D.tong, trang: D.trang, moi: D.moi })}
    <ul class="nm-ds">${D.ds.map(dong)}${D.cho.map(cho)}</ul>${D.thieu.length ? html`<p class="nm-thieu">${icon('canh')}<span>Hồ sơ thiếu ngày vào làm nên chưa tính được mốc: ${D.thieu.map(n => n.ten).join(', ')}. ${App.la('chu', 'nhan_su') ? html`<a href="/admin#nhan-vien">Mở Nhân viên để điền</a>` : 'Nhờ Nhân sự điền.'}</span></p>` : ''}`, 'nm-ql');
  const hopKem = (tieuDe, nut, nv, gui) => App.modal({
    tieuDe, nut, than: html`${o('Người đi kèm', chon('kem', D.kem.filter(k => k.id !== nv.id).map(k => [k.id, k.ten + (k.phong ? ` (${k.phong})` : '')]), '', { rong: 'Chọn một người' }), { ca: true, bat: true, goi: 'Người này nhận một tin báo và không được thêm quyền xem nào.' })}`,
    luu: async f => { if (!f.kem) throw new Error('Chọn người đi kèm'); await gui(+f.kem); await lai(); },
  });

  const ve1 = () => ve(host, html`${D.minh && D.minh.ngay <= 45 ? veMinh(D.minh) : ''}${veQL()}`);
  const lai = async () => { D = await api.get(U, q); ve1(); };
  const tim = id => D.ds.find(r => r.id === +id);
  on(host, 'change', '[data-nm-xong]', i => App.lam(i, async () => { try { await api.post(U + '/xong', { khoa: i.dataset.nmXong, xong: i.checked }); } catch (e) { i.checked = !i.checked; throw e; } await lai(); }));
  on(host, 'click', '.nm-moc h4', h => h.parentElement.classList.toggle('nm-bung')); /* điện thoại: mốc đã xong, chưa tới thì gập, chạm tên mốc để mở */
  on(host, 'click', '[data-nm-mo]', b => App.lam(b, async () => { await taiViec(); MT.moViec(+b.dataset.nmMo); }));
  on(host, 'click', '[data-nm-y]', () => vietY(D.minh));
  on(host, 'click', '[data-nm-doc]', b => { const r = tim(b.dataset.nmDoc); App.modal({ tieuDe: `Điều nên sửa, ${r.ten} viết`, than: html`<p class="xuong">${r.y}</p><p class="mo">Viết ngày ${fmt.ngay(r.y_luc.slice(0, 10))}. Chỉ người viết, Quản trị nhân sự và Chủ hệ thống đọc được.</p>` }); });
  on(host, 'click', '[data-nm-bat]', b => { const n = D.cho.find(r => r.id === +b.dataset.nmBat); hopKem(`Đón ${n.ten} trong 30 ngày đầu`, 'Bắt đầu', n, async kem_id => { await api.post(U + '/bat-dau', { nv_id: n.id, kem_id }); App.toast('Đã bắt đầu, hai người nhận được tin báo'); }); });
  on(host, 'click', '[data-nm-giao]', b => App.lam(b, async () => { const r = tim(b.dataset.nmGiao); await taiViec(); await MT.giao({ ai: r.tk, sau: async viec_id => { await api.post(U + '/viec', { id: r.id, viec_id }); await lai(); } }); }));
  on(host, 'click', '[data-nm-khac]', b => { const r = tim(b.dataset.nmKhac); App.menu(b, [
    { ten: 'Đổi người đi kèm', icon: 'nguoi', lam: () => hopKem(`Đổi người đi kèm ${r.ten}`, 'Đổi', { id: r.nv_id }, kem_id => api.post(U + '/doi-kem', { id: r.id, kem_id })) },
    { ten: 'Dừng theo dõi', icon: 'dong', do: true, lam: async () => { if (await App.hoi(`Dừng theo dõi ${r.ten}?`, { nut: 'Dừng', nguy: true, giaiThich: 'Dùng khi bấm nhầm. Các mục đã đánh dấu thôi hiện, muốn làm lại thì bấm Bắt đầu.' })) await App.lam(null, async () => { await api.post(U + '/dung', { id: r.id }); await lai(); }); } }]); });
  on(host, 'click', '.phan-trang [data-trang]', b => { q.trang = +b.dataset.trang; App.lam(b, lai); });
  on(host, 'change', '.phan-trang [name=moi]', s => { q = { trang: 1, moi: +s.value }; App.lam(null, lai); });
  await lai();
};
