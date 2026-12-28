'use strict';
/* Nghiên cứu thị trường: mỗi thẻ một điều rút ra, kèm link tài liệu và chỗ áp dụng */
(() => {
  const { oLink, sach, nutChan } = Mkt, MAN = 'mkt-nghien-cuu', LOAI = ['Khách hàng', 'Đối thủ', 'Xu hướng', 'Sản phẩm', 'Kênh KOC'], HINH = { 'Khách hàng': ['khach', 'xanh'], 'Đối thủ': ['dich', 'do'], 'Xu hướng': ['bieudo', 'la'], 'Sản phẩm': ['hop', 'vang'], 'Kênh KOC': ['loa', 'ngoc'] };
  const suaThe = (t = null) => {
    const m = App.modal({
      tieuDe: t ? 'Sửa thẻ nghiên cứu' : 'Thêm nghiên cứu', nut: 'Lưu',
      than: html`<div class="luoi">${o('Loại', chon('loai', LOAI, t?.loai || LOAI[0]))}${o('Ngày', oNgay('ngay', t?.ngay || homNay()))}
        ${o('Tiêu đề', html`<input name="tieu_de" value="${t?.tieu_de || ''}" maxlength="200" placeholder="Ví dụ: Khách 35 đến 50 tuổi lo nhất điều gì">`, { bat: true, ca: true })}
        ${[0, 1, 2].map(i => o('Ý chính ' + (i + 1), html`<textarea name="y${i}" rows="2" maxlength="500">${t?.y[i] || ''}</textarea>`, { ca: true, bat: !i }))}
        ${o('Áp dụng vào đâu', html`<input name="ap_dung" value="${t?.ap_dung || ''}" maxlength="500" placeholder="Ví dụ: đổi hook video, thêm câu hỏi cho Sale">`, { ca: true })}
        ${o('Link tài liệu', html`<input type="url" name="link" inputmode="url" autocomplete="off" value="${t?.link || ''}" placeholder="https://docs.google.com/...">`, { ca: true, goi: 'Tài liệu để ở Drive, đây chỉ giữ link' })}${o('Người làm', nvChon('nguoi', t?.nguoi || App.me.id))}</div>`,
      luu: async f => { await api.post('/api/mkt/nghien_cuu/luu', { ...f, id: t?.id, y: [f.y0, f.y1, f.y2] }); App.toast('Đã lưu'); App.lamMoi(); },
    });
    if (t) nutChan(m, 'Xóa', async n => { if (await App.hoi('Xóa thẻ này?', { nut: 'Xóa', nguy: true, giaiThich: 'Tài liệu trên Drive không bị xóa.' })) App.lam(n, async () => { await api.post('/api/mkt/nghien_cuu/xoa', { id: t.id }); m.dong(); App.lamMoi(); }, 'Đã xóa'); }, 'phu');
  };
  App.page(MAN, {
    ten: 'Nghiên cứu thị trường', tenMenu: 'Nghiên cứu', icon: 'tim',
    async render(el, q) {
      const sua = App.co('ghi'), d = await api.get('/api/mkt/nghien_cuu', { q: q.q, loai: q.loai, nguoi: q.nguoi, trang: q.trang, moi: soDong() }), di = them => App.diToi(MAN, sach({ ...q, ...them }));
      const tong = Object.values(d.dem).reduce((a, b) => a + b, 0);
      ve(el, html`<div class="dau mk-dau"><div><h1>Nghiên cứu thị trường</h1><p>Ghi điều rút ra và chỗ áp dụng, tài liệu để ở Drive</p></div>${sua ? html`<button type="button" class="nut chinh" data-them>${icon('them')}Thêm<span class="mk-may">&nbsp;nghiên cứu</span></button>` : ''}</div>
        ${tong ? Tam.nhom({ thuoc: 'data-loai', dang: q.loai, nhan: 'Loại nghiên cứu', ds: [{ khoa: '', ten: 'Tất cả', so: tong, icon: 'tim', mau: 'troi' }, ...LOAI.map(l => ({ khoa: l, ten: l, so: d.dem[l] || 0, icon: HINH[l][0], mau: HINH[l][1] }))] }) : ''}
        <div class="loc"><input type="search" name="q" value="${q.q || ''}" placeholder="Tìm trong nghiên cứu" aria-label="Tìm">${nvChon('nguoi', +q.nguoi || '', { rong: 'Tất cả người làm', nhan: 'Người làm' })}</div>
        ${phanTrang(d)}
        ${d.ds.length ? html`<div class="mk-nc">${d.ds.map(t => html`<article class="khoi ${t.ghim ? 'ghim' : ''}"><div class="mk-nc-dau"><i class="o-icon ${HINH[t.loai]?.[1] || 'xanh'}">${icon(HINH[t.loai]?.[0] || 'tim')}</i><b>${t.loai}</b>${t.ghim ? html`<span class="mo">Đã ghim</span>` : ''}${sua ? html`<button type="button" class="nut-icon" data-menu="${t.id}" aria-label="Thao tác với ${t.tieu_de}" aria-haspopup="menu">${icon('ba_cham')}</button>` : ''}</div>
          <h2>${t.tieu_de}</h2><ul>${t.y.map(y => html`<li>${y}</li>`)}</ul>${t.ap_dung ? html`<p class="mk-ap"><b>Áp dụng:</b> ${t.ap_dung}</p>` : ''}
          <div class="mk-nc-chan"><span class="co-dd">${ddNV(t.nguoi)}<small class="mo">${App.tenNV(t.nguoi)}, ${fmt.ngay(t.ngay)}${t.mau ? ', dữ liệu mẫu' : ''}</small></span>${oLink(t.link)}</div></article>`)}</div>`
        : html`<div class="khoi mk-trong">${q.q || q.loai || q.nguoi ? trong('Không có nghiên cứu nào khớp') : trong('Chưa có nghiên cứu nào', 'Mỗi lần tìm hiểu khách, đối thủ hay xu hướng, ghi lại 1 đến 3 ý chính để cả đội dùng.', sua ? html`<button type="button" class="nut chinh" data-them>Thêm nghiên cứu</button>` : '')}</div>`}`);
      on(el, 'click', '[data-them]', () => suaThe());
      on(el, 'click', '[data-loai]', b => di({ loai: b.dataset.loai, trang: '' })); on(el, 'change', '[name=q]', i => di({ q: i.value.trim(), trang: '' })); on(el, 'change', '[name=nguoi]', s => di({ nguoi: s.value, trang: '' }));
      on(el, 'click', '.phan-trang [data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '.phan-trang [name=moi]', () => { if (q.trang) di({ trang: '' }); else App.lamMoi(); });
      on(el, 'click', '[data-menu]', b => { const t = d.ds.find(x => x.id === +b.dataset.menu); App.menu(b, [{ ten: 'Sửa', icon: 'sua', lam: () => suaThe(t) }, { ten: t.ghim ? 'Bỏ ghim' : 'Ghim lên đầu', icon: 'len', lam: () => App.lam(null, async () => { await api.post('/api/mkt/nghien_cuu/ghim', { id: t.id }); App.lamMoi(); }) }]); });
    },
  });
})();
