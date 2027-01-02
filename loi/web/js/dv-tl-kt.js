'use strict';
/* Tài liệu kỹ thuật, một mục của Kho tri thức. DvKt.man(el, q, tab) vẽ cả màn */
const DvKt = (() => {
  const TT = { cong_khai: ['Dùng công khai', 'la'], noi_bo: ['Chỉ nội bộ', 'xanh'], cho: ['Chờ xác nhận', 'cam'] };
  const man = async (el, q, tab) => {
    const L = { q: '', nhom: '', tt: '', tg: DvKy.doc('tl-kt', q), trang: 1, moi_trang: soDong() }; let d;
    ve(el, html`<div class="dau"><h1>Kho tri thức</h1><div class="nhom-nut">${App.duocVao('san-xuat') ? html`<a class="nut" href="#san-xuat?loai=tu_lieu">${icon('kho')}Tư liệu dự án</a>` : ''}${App.co('tri_sua') ? html`${App.co('hm_giao') && App.co('hm_duyet') ? html`<button type="button" class="nut" data-nhap>${icon('len')}Nhập bảng cũ</button>` : ''}<button type="button" class="nut chinh" data-them>${icon('them')}Thêm tài liệu</button>` : ''}</div></div>
      <div class="tab gach" role="group" aria-label="Phần" data-tab></div><div data-o></div>
      <div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm trong tài liệu kỹ thuật" aria-label="Tìm" enterkeyhint="search">${DvKy.o('tl-kt', L.tg)}<span data-nhom></span></div>${DvKy.dong('tl-kt')}<div class="bang the" data-bang></div>`);
    const bang = $('[data-bang]', el);
    const tai = Mk.taiBao(el, bang, async () => {
      const [r, k] = await App.nap(bang, () => Promise.all([api.get('/api/dv/tl-kt', L), api.get('/api/dv/tri', { loai: 'tl', moi_trang: 1 })])); d = r; DvKy.cap(el, 'tl-kt', L.tg, 'ngày tài liệu');
      ve($('[data-tab]', el), html`${tab('kt', k.so)}`);
      veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-tt', dang: L.tt, nhan: 'Phạm vi dùng', ds: [['cong_khai', 'xong', 'gửi khách, đăng được'], ['noi_bo', 'khoa', 'không gửi ra ngoài'], ['cho', 'dong_ho', 'chưa dùng ra ngoài']].map(([m, i, phu]) => ({ khoa: m, ten: TT[m][0], so: d.so[m], icon: i, mau: d.so[m] ? TT[m][1] : 'xam', phu })) }));
      ve($('[data-nhom]', el), d.nhom.length ? chon('nhom', d.nhom.map(n => [n, n]), L.nhom, { rong: 'Mọi nhóm thiết bị', nhan: 'Nhóm thiết bị' }) : '');
      veEm(bang, html`${phanTrang(d)}${d.ds.length ? html`<table><thead><tr><th>Tài liệu</th><th>Nhóm thiết bị</th><th>Phiên bản</th><th>Ngày</th><th>Phạm vi dùng</th><th>Ghi chú</th>${d.sua ? html`<th><span class="an-chu">Thao tác</span></th>` : ''}</tr></thead><tbody>${d.ds.map(r => html`<tr><td class="dau-the">${r.link ? html`<a href="${r.link}" target="_blank" rel="noopener noreferrer"><b>${r.ten}</b></a>` : html`<b>${r.ten}</b> <span class="mo">Chưa có link</span>`}</td>
        <td data-nhan="Nhóm thiết bị">${r.nhom || html`<span class="mo">Chưa xếp</span>`}</td><td data-nhan="Phiên bản">${r.phien_ban || html`<span class="mo">Không ghi</span>`}</td><td data-nhan="Ngày">${r.ngay ? fmt.ngay(r.ngay) : html`<span class="mo">Không ghi</span>`}</td><td data-nhan="Phạm vi dùng"><span class="mk-tt ${TT[r.tt][1]}">${TT[r.tt][0]}</span></td><td data-nhan="Ghi chú" class="xuong ${r.ghi_chu ? '' : 'bo-dd'}">${r.ghi_chu}</td>
        ${d.sua ? html`<td class="goc-the phai-chu"><button type="button" class="nut-icon" data-viec="${r.id}" aria-label="Thao tác với ${r.ten}">${icon('ba_cham')}</button></td>` : ''}</tr>`)}</tbody></table>`
        : trong(L.q || L.nhom || L.tt || L.tg ? 'Không có tài liệu nào khớp' : 'Chưa có tài liệu kỹ thuật nào', L.q || L.nhom || L.tt || L.tg ? '' : 'Bản vẽ, thông số, chứng chỉ, hướng dẫn vận hành để ở đây, kèm phiên bản và phạm vi được dùng.')}`);
    });
    Mk.ganLoc(el, L, tai);
    on(el, 'click', '[data-tt]', b => { L.tt = L.tt === b.dataset.tt ? '' : b.dataset.tt; L.trang = 1; tai(); });
    on(el, 'click', '[data-phan]', b => App.diToi('tri-thuc', { tab: b.dataset.phan }));
    on(el, 'click', '[data-them]', () => sua(d));
    on(el, 'click', '[data-nhap]', () => App.nhapBang('kt'));
    on(el, 'click', '[data-viec]', b => { const r = d.ds.find(x => x.id === +b.dataset.viec); App.menu(b, [{ ten: 'Sửa', icon: 'sua', lam: () => sua(d, r) }, { ten: 'Bỏ', icon: 'xoa', do: true, lam: () => Mk.boMuc(r.ten, '/api/dv/tl-kt/bo', r.id, 'Tài liệu này không còn hiện trong kho. Tệp gốc ở link vẫn còn.', () => App.lamMoi()) }]); });
    await tai();
  };
  const sua = (d, r = {}) => {
    const ma = Dv.maMoi(), chu = (nhan, name, dai, them, kieu = '') => o(nhan, html`<input name="${name}" maxlength="${dai}" autocomplete="off" value="${r[name] || ''}" ${new An(kieu)}>`, them);
    App.modal({ tieuDe: r.id ? 'Sửa tài liệu kỹ thuật' : 'Thêm tài liệu kỹ thuật', than: html`<div class="luoi">${chu('Tên tài liệu', 'ten', 200, { bat: true })}${chu('Nhóm thiết bị', 'nhom', 80, { goi: 'Chọn nhóm đã có hoặc gõ nhóm mới' }, 'list="kt-nhom"')}${chu('Link tài liệu gốc', 'link', 500, { goi: 'Bắt đầu bằng https://' })}${chu('Phiên bản', 'phien_ban', 40)}${o('Ngày tài liệu', html`<input type="date" name="ngay" value="${r.ngay || ''}">`)}
      ${o('Phạm vi dùng', chon('tt', Object.entries(TT).map(([k, v]) => [k, v[0]]), r.tt || 'cho'), { goi: 'Chưa ai xác nhận thì để Chờ xác nhận' })}${o('Ghi chú', html`<textarea name="ghi_chu" rows="3" maxlength="4000">${r.ghi_chu || ''}</textarea>`)}</div><datalist id="kt-nhom">${(d?.nhom || []).map(n => html`<option value="${n}">`)}</datalist>`,
      luu: async f => { await Dv.khiLech(api.post('/api/dv/tl-kt', { ...f, ...(r.id ? { id: r.id, updated: r.updated } : { ma_gui: ma }) })); App.toast('Đã lưu'); await App.lamMoi(); } });
  };
  return { man };
})();
