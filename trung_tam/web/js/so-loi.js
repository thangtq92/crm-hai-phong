'use strict';
App.page('so-loi', {
  ten: 'Sổ lỗi', icon: 'canh',
  async render(el, q) {
    const tt = ['mo', 'da_sua', 'bo_qua'].includes(q.tt) ? q.tt : 'mo', moi = soDong(), d = await api.get('/tt/api/so-loi', { tt, ma: q.ma });
    const trang = Math.max(1, Math.min(+q.trang || 1, Math.ceil(d.ds.length / moi))); /* xử lý xong dòng cuối của trang cuối thì lùi về trang trước */
    const di = them => App.diToi('so-loi', Object.fromEntries(Object.entries({ ...q, trang: '', ...them }).filter(([, v]) => v)));
    const MAU = { tai_phat: 'xau', moi: 'moi', da_sua: 'tot', bo_qua: '' }, NOI = { 'may-chu': 'Máy chủ', 'trinh-duyet': 'Trình duyệt' };
    const TEN = { TimeoutError: 'Quá thời gian chờ', 'Chậm': 'Mạng hoặc máy chủ chậm', ReferenceError: 'Màn hình thiếu phần mã', TypeError: 'Màn hình gặp dữ liệu thiếu', NetworkError: 'Mất kết nối' };
    const KQ = [['xong', 'Đã tự sửa', 'tot'], ['doi', 'Chưa xong, lát nữa bấm lại', 'moi'], ['cho', 'Cần sửa mã, đã xếp hàng chờ', 'chu-y']];
    /* Thử lại, kiểm từng lỗi rồi nói rõ lỗi nào xong, lỗi nào phải sửa mã */
    const tuSua = async (n, than) => {
      const chu = $('span', n); let r; n.classList.add('dang-quay'); chu.textContent = 'Đang kiểm tra';
      const duoc = await App.lam(n, async () => { r = await api.post('/tt/api/so-loi/tu-sua', than, { signal: AbortSignal.timeout(60000) }); });
      n.classList.remove('dang-quay'); chu.textContent = 'Tự sửa lỗi'; if (!duoc) return false;
      const h = App.modal({ tieuDe: 'Kết quả tự sửa', huongDan: 'so-loi', than: html`${KQ.map(([k, t, m]) => { const ds = r.ds.filter(x => x.kq === k); return ds.length ? html`<section class="sl-kq"><h3><span class="tt ${m}">${ds.length} lỗi</span>${t}</h3>${ds.map(x => { const s = d.ds.find(y => y.id === x.id); return html`<div><b>${s ? `${ten(s)}, ${s.ten}` : 'Lỗi mới'}</b>${s ? html`<small>${[s.noi, s.loi].filter(Boolean).join(': ')}</small>` : ''}<p>${x.ly}</p></div>`; })}</section>` : ''; })}` });
      h.addEventListener('close', () => App.lamMoi()); return true;
    };
    const ten = s => s.muc === 'cham' ? 'Trả lời quá chậm' : s.muc === 'canh-bao' ? 'Cảnh báo' : TEN[s.loai] || s.loai;
    const hinh = s => s.tt === 'tai_phat' ? ['lui', 'do'] : s.cho ? ['caidat', 'vang'] : s.muc === 'loi' ? ['canh', 'do'] : ['dong_ho', 'vang'], cho = d.ds.filter(s => s.cho).length, toLan = Math.max(1, ...d.ds.map(s => s.lan));
    const tom = [tt === 'mo' && d.dem.tai_phat && `${d.dem.tai_phat} lỗi sửa rồi gặp lại`, tt === 'mo' && cho && `${cho} lỗi chờ sửa mã`].filter(Boolean).join('. ');
    const h = d.hinh, N14 = h?.theo_ngay || [], tong14 = N14.reduce((a, n) => a + n.lan, 0), tuan = ds => ds.reduce((a, n) => a + n.lan, 0), nayLan = N14.at(-1)?.lan, daLoi = (h ? d.du_an : []).filter(x => h.theo_da[x.ma]).map(x => ({ khoa: x.ma, ten: x.ten, so: h.theo_da[x.ma], chu: `${h.theo_da[x.ma]} lỗi` })).sort((a, b) => b.so - a.so);
    const hinhLoi = Tam.luoi([tong14 ? Tam.tien({ icon: 'canh', ten: 'Số lần gặp lỗi', so: fmt.so(nayLan), phu: 'lần hôm nay', cot: N14.map(n => ({ nhan: fmt.ngayNgan(n.ngay), so: n.lan, chu: `${fmt.so(n.lan)} lần` })), duoi: [[fmt.so(tuan(N14.slice(-7))), '7 ngày qua'], [fmt.so(tuan(N14.slice(0, 7))), '7 ngày trước đó'], [fmt.so(Math.max(...N14.map(n => n.lan))), 'ngày nhiều nhất']] }) : '', daLoi.length ? Tam.the({ icon: 'hop', ten: 'Lỗi ở dự án nào', phu: 'Bấm để lọc' }, NS.thanh(daLoi, { thuoc: 'data-loc-da', dang: q.ma })) : '']);
    ve(el, html`<div class="dau"><div><h1>Sổ lỗi</h1>${tom ? html`<p>${tom}</p>` : ''}</div>${tt === 'mo' && d.ds.length ? html`<button type="button" class="nut chinh" data-tu-sua title="Thử lại từng lỗi rồi báo lỗi nào đã xong, lỗi nào cần sửa mã">${icon('lap')}<span>Tự sửa lỗi</span></button>` : ''}</div>
      ${Tam.nhom({ thuoc: 'data-tt', dang: tt, nhan: 'Trạng thái', ds: [['mo', 'Chưa sửa', 'canh', 'do', d.dem.mo ? [`${fmt.so(d.dem.phan_mem)} lỗi phần mềm`, d.dem.mo > d.dem.phan_mem && `${fmt.so(d.dem.mo - d.dem.phan_mem)} báo chậm, cảnh báo`].filter(Boolean).join(', ') : 'Không có gì chờ sửa'], ['da_sua', 'Đã sửa', 'xong', 'la', 'Gặp lại thì tự mở lại'], ['bo_qua', 'Bỏ qua', 'dong', 'xam', 'Không cần xử lý']].map(([khoa, ten, i, mau, phu]) => ({ khoa, ten, icon: i, mau: d.dem[khoa] ? mau : 'xam', so: d.dem[khoa], phu })) })}
      ${hinhLoi ? NS.khoiHinh('so-loi', 'Lỗi nhiều lên hay ít đi', hinhLoi) : ''}<div class="sl-loc">${chon('ma', d.du_an.map(x => [x.ma, x.ten]), q.ma, { rong: 'Tất cả dự án', nhan: 'Dự án' })}${hinhLoi ? NS.nutHinh('so-loi') : ''}</div>
      ${d.day ? html`<p class="nhac vang">${icon('canh')}<span>Sổ lỗi đã đầy ${fmt.so(d.day)} lỗi khác nhau nên lỗi mới không ghi vào được. Lỗi quá 90 ngày không gặp lại thì tự bỏ để lấy chỗ.</span></p>` : ''}${d.dem[tt] > d.ds.length ? html`<p class="mo">Đang hiện ${fmt.so(d.ds.length)} trong ${fmt.so(d.dem[tt])} lỗi, lỗi cần xem trước nằm trên. Chọn một dự án để xem hẹp hơn.</p>` : ''}<div class="bang the sl-bang">${d.ds.length ? html`${phanTrang({ tong: d.ds.length, trang, moi })}<table><thead><tr><th>Lỗi</th><th>Dự án</th><th>Số lần</th><th class="so">Người gặp</th><th>Gần nhất</th><th>Trạng thái</th></tr></thead>
        <tbody>${d.ds.slice((trang - 1) * moi, trang * moi).map(s => { const [i, m] = hinh(s); return html`<tr data-id="${s.id}"><td class="dau-the"><button type="button" class="sl-ten" data-mo="${s.id}"><i class="o-icon ${m}">${icon(i)}</i><span><b>${ten(s)}</b><small>${[s.noi, s.loi].filter(Boolean).join(': ')}</small></span></button></td><td class="sl-da">${s.ten}<small class="mo sl-nho">${NOI[s.nguon] || ''}</small></td>
          <td data-dv="lần"><span class="so">${fmt.so(s.lan)}</span>${toLan > 4 ? html`<i class="sl-vach"><u style="width:${Math.max(3, s.lan / toLan * 100)}%"></u></i>` : ''}<small class="mo sl-nho">${s.nay ? `Hôm nay ${fmt.so(s.nay)}` : ''}</small></td><td class="so ${s.nguoi ? '' : 'bo-dd'}" data-dv="người gặp">${s.nguoi || '–'}</td><td>${fmt.gio(s.cuoi)}</td>
          <td class="sl-tt"><span class="tt ${s.ten_tt === 'Chờ sửa mã' ? 'chu-y' : MAU[s.tt]}">${s.ten_tt}</span>${s.sua_ban ? html`<small class="mo sl-nho">Bản ${s.sua_ban}</small>` : s.ghi.startsWith('Tự sửa') ? html`<small class="mo sl-nho">Tự sửa</small>` : ''}</td></tr>`; })}</tbody></table>`
        : trong(tt === 'mo' ? 'Không có lỗi nào chưa sửa' : 'Chưa có lỗi nào ở mục này')}</div>
      <p class="mo sl-ghi">CRM tự ghi khi phần mềm hỏng, gộp lỗi giống nhau. Không lưu tên, số điện thoại hay nội dung khách.</p><div class="sl-khoa"></div>`); veKhoaXem($('.sl-khoa', el));
    on(el, 'click', '[data-tt]', b => di({ tt: b.dataset.tt === 'mo' ? '' : b.dataset.tt }));
    NS.ganHinh(el); on(el, 'click', '[data-loc-da]', b => di({ ma: b.dataset.locDa === q.ma ? '' : b.dataset.locDa }));
    on(el, 'change', '[name=ma]', s => di({ ma: s.value }));
    on(el, 'change', '[name=moi]', () => di({}));
    on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang }));
    on(el, 'click', '[data-tu-sua]', b => tuSua(b, { ma: q.ma || '' }));
    on(el, 'click', '[data-mo]', b => {
      const s = d.ds.find(x => x.id === +b.dataset.mo), dat = async (n, tt2) => { if (await App.lam(n, () => api.post('/tt/api/so-loi/danh-dau', { id: s.id, tt: tt2 }), 'Đã lưu')) { m.close(); App.lamMoi(); } };
      const m = App.modal({ tieuDe: ten(s), huongDan: 'so-loi', keo: true, than: html`<dl class="sl-ct"><dt>Dự án</dt><dd>${s.ten}, ${(NOI[s.nguon] || '').toLowerCase()}</dd><dt>Chỗ gặp</dt><dd>${s.noi || '–'}</dd><dt>Nội dung</dt><dd>${s.loi || '–'}</dd>
        <dt>Lần đầu</dt><dd>${fmt.gio(s.dau_tien)}</dd><dt>Gần nhất</dt><dd>${fmt.gio(s.cuoi)}, ${fmt.so(s.lan)} lần</dd>${s.kem.may ? html`<dt>Thiết bị</dt><dd>${s.kem.may}</dd>` : ''}<dt>Loại</dt><dd>${s.loai}</dd><dt>Mã bản</dt><dd>${s.ban || '–'}</dd>${s.ghi ? html`<dt>Ghi chú</dt><dd>${s.ghi}</dd>` : ''}</dl>
        ${s.dau.length ? html`<h3>Vết trong mã</h3><pre class="sl-vet">${s.dau.join('\n')}</pre>` : ''}
        <div class="sl-nut">${s.tt === 'bo_qua' || s.tt === 'da_sua' ? html`<button type="button" class="nut" data-dat="moi">Mở lại</button>` : html`<button type="button" class="nut" data-dat="bo_qua">Bỏ qua lỗi này</button><button type="button" class="nut chinh" data-tu-sua>${icon('lap')}<span>Tự sửa lỗi</span></button>`}</div>` });
      on(m, 'click', '[data-tu-sua]', async n => { if (await tuSua(n, { id: s.id })) m.close(); });
      on(m, 'click', '[data-dat]', n => dat(n, n.dataset.dat));
    });
  },
});