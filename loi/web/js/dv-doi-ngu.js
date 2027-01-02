'use strict';
/* Đội ngũ dự án: ai quá tải, ai còn rảnh, ai đang trễ. Chỉ người xem được mọi hạng mục mới vào */
(() => {
  const MUC = { qua: ['Quá tải', 'do'], vua: ['Đang làm', 't0'], ranh: ['Còn rảnh', 't3'] };
  let ngay = 30, loc = '';
  App.page('doi-ngu', {
    ten: 'Đội ngũ', icon: 'khach', quyen: ['xem_het'],
    async render(el, q) {
      const tg = DvKy.doc('doi-ngu', q), d = await api.get('/api/dv/doi-ngu', { ngay, tg }), dem1 = k => d.ds.filter(n => n.muc === k).length;
      const tai = n => { const theoGio = n.gio > 0, p = theoGio ? n.gio / d.gio_tuan : n.tuan / d.nhieu; return html`<div class="dv-tai ${n.muc}"><span class="dv-thanh"><i style="width:${Math.min(100, Math.round(p * 100))}%"></i></span><small class="so">${n.tuan} hạng mục${theoGio ? `, ${fmt.so(n.gio)}/${d.gio_tuan} giờ` : ''}</small></div>`; };
      const so = (n, lop = '') => n ? html`<b class="so ${lop}">${n}</b>` : html`<span class="mo">0</span>`;
      const bang = ds => ds.length ? html`<table class="dv-doi"><thead><tr><th>Người làm</th><th>Phải xong trong 7 ngày tới</th><th class="phai-chu">Đang giữ</th><th class="phai-chu">Trễ, chưa gửi duyệt</th><th class="phai-chu">Vướng</th><th class="phai-chu">Chờ họ duyệt</th><th class="phai-chu">Đã xong</th><th class="phai-chu">Đúng hạn</th><th class="phai-chu">Bị trả sửa</th></tr></thead><tbody>${ds.map(n => html`<tr data-nguoi="${n.id}">
        <td class="dau-the"><a class="co-dd" href="#ke-hoach?tt=mo&lam=${n.id}${tg && `&ky=${tg}`}">${ddNV(n.id)}<span>${App.tenNV(n.id)}</span></a><span class="dv-tt ${MUC[n.muc][1]}">${MUC[n.muc][0]}</span></td><td data-nhan="7 ngày tới">${tai(n)}</td><td class="phai-chu" data-nhan="Đang giữ">${so(n.mo)}</td><td class="phai-chu" data-nhan="Trễ, chưa gửi duyệt">${so(n.tre, 'qua-han')}</td><td class="phai-chu" data-nhan="Vướng">${so(n.vuong)}</td>
        <td class="phai-chu" data-nhan="Chờ họ duyệt">${so(n.cho_duyet)}</td><td class="phai-chu" data-nhan="Đã xong">${so(n.xong)}</td><td class="phai-chu so" data-nhan="Đúng hạn">${n.co_han ? html`${n.dung}/${n.co_han}${n.lui ? html`<small class="mo"> lùi hạn ${n.lui} lần</small>` : ''}` : html`<span class="mo">Chưa có</span>`}</td><td class="phai-chu" data-nhan="Bị trả sửa">${so(n.sua)}</td></tr>`)}</tbody></table>` : trong('Không có ai ở nhóm này');
      const ve1 = () => { veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-muc', dang: loc, nhan: 'Mức việc', ds: [{ khoa: '', ten: 'Cả đội', so: d.ds.length, icon: 'khach', mau: 'xanh', phu: 'người trong dự án' }, { khoa: 'qua', ten: 'Quá tải', so: dem1('qua'), icon: 'canh', mau: dem1('qua') ? 'do' : 'xam', phu: 'nên chia bớt việc' }, { khoa: 'vua', ten: 'Đang làm', so: dem1('vua'), icon: 'viec', mau: 'troi', phu: 'trong sức' }, { khoa: 'ranh', ten: 'Còn rảnh', so: dem1('ranh'), icon: 'xong', mau: 'la', phu: 'giao thêm được' }] })); };
      ve(el, html`<div class="dau"><div><h1>Đội ngũ</h1><p class="mo">Ai quá tải, ai còn giao thêm được</p></div>${App.co('cd_nhan_vien') ? html`<div class="nhom-nut"><a class="nut" href="#cai-dat?tab=nhan-vien">${icon('them')}Thêm người</a></div>` : ''}</div>
        ${d.chua_giao ? html`<p class="nhac vang">${icon('canh')}<span><b>${d.chua_giao} hạng mục chưa có người làm.</b> ${d.ds.length < 2 ? 'Dự án mới có một người, thêm người rồi giao.' : ''}</span><a class="nut" href="#ke-hoach?tt=mo&lam=chua">Giao việc</a></p>` : ''}
        <div data-o></div><div class="loc dv-loc">${DvKy.o('doi-ngu', tg)}${tg ? '' : chon('ngay', [[7, '7 ngày qua'], [30, '30 ngày qua'], [90, '90 ngày qua']], ngay, { nhan: 'Kết quả trong' })}</div>${DvKy.dong('doi-ngu')}<p class="mo dv-ghi-chu">${tg ? 'Đang giữ, Trễ, Vướng, Đã xong, Bị trả sửa chỉ đếm việc có hạn trong kỳ, Đúng hạn đếm việc có hạn gốc trong kỳ. 7 ngày tới, mức việc và Chờ họ duyệt vẫn tính theo hôm nay.' : 'Khoảng ngày áp dụng cho Đã xong, Đúng hạn, Bị trả sửa.'} Đúng hạn so ngày gửi duyệt với hạn gốc, việc đã lùi hạn vẫn tính theo ngày hẹn đầu. Số để chia việc, không nối vào lương.</p><div class="bang the" data-bang></div>`);
      DvKy.cap(el, 'doi-ngu', tg, 'hạn'); on(el, 'change', '[name=tg]', () => App.lamMoi());
      ve1(); const doi = App.chiaTrang($('[data-bang]', el), d.ds.filter(n => !loc || n.muc === loc), bang);
      on(el, 'click', '[data-muc]', b => { loc = b.dataset.muc; ve1(); doi(d.ds.filter(n => !loc || n.muc === loc)); });
      on(el, 'change', '[name=ngay]', s => { ngay = +s.value; App.lamMoi(); });
    },
  });
})();
