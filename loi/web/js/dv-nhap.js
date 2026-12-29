'use strict';
/* Nhập bảng cũ (Lark, Excel, CSV): chọn bảng và tệp, xem trước, khớp người, ghi từng loạt. Mở bằng App.nhapBang(mã bảng) */
App.nhapBang = async (bang = 'hm') => {
  let c; try { c = await api.get('/api/dv/nhap'); } catch (e) { return App.toast(e.message, 'loi'); }
  const MUC = { ten: 'Tên', lam: 'Người làm', lam2: 'Người làm video, bản nháp', dang: 'Người đăng', duyet: 'Người duyệt', gs: 'Người giám sát', ho_tro: 'Người hỗ trợ', tu: 'Bắt đầu', han: 'Hạn', ngay: 'Ngày đăng', tt: 'Trạng thái', tt_kb: 'Tình trạng kịch bản', tt_sp: 'Tình trạng bản dựng', tt_duyet: 'Trạng thái duyệt', cha: 'Việc cha', nhom: 'Loại', kenh: 'Kênh', nd: 'Nội dung', link: 'Link', thiet_ke: 'Link thiết kế', ghi_chu: 'Ghi chú', xong_ngay: 'Ngày hoàn thành' };
  let x = null, daGhi = 0; const ma = Dv.maMoi();
  const xemTruoc = () => { const chep = x.cot.filter(k => !k.muc).map(k => k.ten); return html`<div class="dv-nx-so"><span><b class="so">${x.moi}</b> dòng mới</span><span><b class="so">${x.trung}</b> đã có, bỏ qua</span>${x.bo_trong ? html`<span><b class="so">${x.bo_trong}</b> dòng không có tên</span>` : ''}</div>
    <p class="mo">Đã hiểu ${x.cot.length - chep.length} trên ${x.cot.length} cột.${chep.length ? ` Chép vào ghi chú: ${chep.join(', ')}.` : ''}</p>
    ${x.nguoi.length ? html`<h3>Khớp người trên bảng cũ với tài khoản</h3><p class="mo">Để trống thì tên được ghi vào ghi chú, việc chưa giao cho ai.</p><div class="luoi">${x.nguoi.map((n, i) => o(n.ten, chon('ng' + i, Mk.dsNguoi(), n.id || '', { rong: 'Chưa có tài khoản' })))}</div>` : ''}
    <h3>Vài dòng đầu</h3><ul class="dv-gon">${x.dong.slice(0, 5).map(r => html`<li><div><b>${r.v.ten}</b><small class="mo">${['tt', 'tt_duyet', 'lam', 'han'].filter(k => r.v[k]).map(k => `${MUC[k]}: ${k === 'han' ? fmt.ngay(r.v[k]) : r.v[k]}`).join(', ')}</small></div>${r.trung ? html`<span class="mk-tt xam">Đã có</span>` : ''}</li>`)}</ul>
    ${bang === 'hm' ? html`<p class="nhac vang">${icon('chuong')}<span>Việc chưa xong đã khớp người và có hạn thì người làm nhận phiếu giao việc ngay. Việc đã xong lấy ngày kết thúc làm ngày xong.</span></p>` : ''}`; };
  App.modal({ tieuDe: 'Nhập bảng cũ', rong: 'rong', nut: 'Nhập vào dự án', than: html`<div class="luoi">${o('Bảng này là', chon('bang', c.ds.map(b => [b.ma, b.ten]), bang), { bat: true })}${o('Tệp Excel hoặc CSV', html`<input type="file" data-tep accept=".xlsx,.csv">`, { bat: true, goi: `Trên Lark: mở bảng, bấm ba chấm ở tên bảng, xuất ra Excel hoặc CSV. Tối đa ${c.dong} dòng. Tệp đính kèm không đi theo, chỉ giữ tên và link` })}</div><div class="dv-nhap-xem" data-xem></div>`,
    mo: d => {
      const xem = async () => {
        const f = $('[data-tep]', d).files[0], noi = $('[data-xem]', d); bang = $('[name=bang]', d).value; x = null; ve(noi, ''); if (!f) return;
        ve(noi, html`<p class="mo">Đang đọc tệp</p>`);
        try { x = await api.tep('/api/dv/nhap/xem?bang=' + bang, f); ve(noi, xemTruoc()); } catch (e) { ve(noi, html`<p class="nhac do">${icon('canh')}<span>${e.message}</span></p>`); }
      };
      on(d, 'change', '[data-tep], [name=bang]', xem);
    },
    luu: async f => {
      if (!x) throw new Error('Chọn tệp trước');
      const moi = x.dong.filter(r => !r.trung).map(({ v, lan }) => ({ v, lan })); if (!moi.length) throw new Error('Mọi dòng trong tệp đều đã có trong dự án');
      const nguoi = Object.fromEntries(x.nguoi.map((n, i) => [n.ten, f['ng' + i] || ''])), tong = { moi: 0, chua: 0 };
      for (let i = 0; i < moi.length; i += c.loat) { /* loạt nào hỏng thì các loạt trước vẫn giữ, bấm lại chỉ ghi phần còn thiếu */
        const r = await api.post('/api/dv/nhap', { bang, ds: moi.slice(i, i + c.loat), nguoi, ma_gui: `${ma}-${daGhi++}` }); tong.moi += r.moi; tong.chua += r.chua_giao;
      }
      App.toast(`Đã nhập ${tong.moi} dòng${tong.chua ? `. ${tong.chua} việc chưa có hạn nên chưa giao được người` : ''}`); await App.lamMoi();
    } });
};
