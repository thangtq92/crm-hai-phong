'use strict';
/* Nhập bảng cũ (Lark, Excel, CSV): chọn bảng và tệp, xem trước, khớp người hai bên, ghi từng loạt. Mở bằng App.nhapBang(mã bảng).
   Bật "Cập nhật dòng đã có" thì hỏi máy chủ tính thử (xem: true, không ghi) để hiện đúng dòng nào đổi gì; đổi người khớp thì tính lại. */
App.nhapBang = async (bang = 'hm') => {
  let c; try { c = await api.get('/api/dv/nhap'); } catch (e) { return App.toast(e.message, 'loi'); }
  const MUC = { ten: 'Tên', lam: 'Người làm', tt: 'Trạng thái', tt_duyet: 'Trạng thái duyệt', han: 'Hạn', ngay: 'Ngày đăng' }, HIEN = 10;
  let x = null, thu = null, luot = 0, daGhi = 0; const ma = Dv.maMoi();
  const VI = { trung: 'Có từ hai người cùng tên ở một hoặc cả hai bên, hãy chọn đúng người', quyen: 'Tên này ở phía khách. Cần quyền Quản lý người phía khách để giao' };
  const oNguoi = (n, i) => o(n.ten, chon('ng' + i, [...Mk.dsNguoi(), ...Mk.locKhach(x.dt)], n.id || '', { rong: n.vi_sao === 'trung' ? 'Trùng tên, chọn người' : 'Chưa khớp ai, để vào ghi chú' }), { goi: VI[n.vi_sao] || '' });
  const nhieu = (ds, ve1) => html`<ul class="dv-gon">${ds.slice(0, HIEN).map(ve1)}</ul>${ds.length > HIEN ? html`<details class="dv-nhap-them"><summary>Xem thêm ${ds.length - HIEN} dòng</summary><ul class="dv-gon">${ds.slice(HIEN).map(ve1)}</ul></details>` : ''}`;
  const dongMoi = r => html`<li><div><b>${r.v.ten}</b><small class="mo">${['tt', 'tt_duyet', 'lam', 'han', 'ngay'].filter(k => r.v[k]).map(k => `${MUC[k]}: ${k === 'han' || k === 'ngay' ? fmt.ngay(r.v[k]) : r.v[k]}`).join(', ')}</small></div><span class="mk-tt la">Mới</span></li>`;
  const doiChu = k => html`<small class="dv-doi"><b>${k.muc}:</b> <s>${k.cu || 'trống'}</s> → ${k.moi}</small>`;
  const dongSua = ({ r, k }) => html`<li><div><b>${r.v.ten}</b>${k.doi.map(doiChu)}${k.giu.map(g => html`<small class="mo">${g}</small>`)}</div><span class="mk-tt xanh">Cập nhật</span></li>`;
  const dongLoi = r => html`<li><div><b>${r.v.ten}</b><small class="dv-tra">${r.loi}</small></div><span class="mk-tt cam">Không nhập</span></li>`;
  const cu = () => x.dong.filter(r => r.trung), moi = () => x.dong.filter(r => !r.trung && !r.loi), dongLoiDs = () => x.dong.filter(r => r.loi);
  const nguoi = d => Object.fromEntries(x.nguoi.map((n, i) => [n.ten, $(`[name=ng${i}]`, d)?.value || '']));
  const gon = ds => ds.map(({ v, lan }) => ({ v, lan }));

  const phanDong = () => {
    const sua = thu?.filter(t => t.k.kieu === 'sua') || [], giu = thu?.filter(t => t.k.kieu !== 'sua' && t.k.giu.length) || [], m = moi(), l = dongLoiDs();
    return html`<div class="dv-nx-so"><span><b class="so">${m.length}</b> dòng mới</span>${thu ? html`<span><b class="so">${sua.length}</b> cập nhật</span>` : ''}<span><b class="so">${x.trung - sua.length}</b> đã có, ${thu ? 'không đổi' : 'bỏ qua'}</span>${l.length ? html`<span><b class="so">${l.length}</b> sai Mã CRM</span>` : ''}${x.bo_trong ? html`<span><b class="so">${x.bo_trong}</b> dòng không có tên</span>` : ''}</div>
      ${l.length ? html`<h3>Dòng không nhập được</h3>${nhieu(l, dongLoi)}` : ''}${sua.length ? html`<h3>Dòng cập nhật</h3>${nhieu(sua, dongSua)}` : ''}${giu.length ? html`<h3>Dòng đã có, giữ nguyên</h3>${nhieu(giu, ({ r, k }) => html`<li><div><b>${r.v.ten}</b>${k.giu.map(g => html`<small class="mo">${g}</small>`)}</div></li>`)}` : ''}${m.length ? html`<h3>Dòng mới</h3>${nhieu(m, dongMoi)}` : ''}`;
  };
  const xemTruoc = () => { const chep = x.cot.filter(k => !k.muc).map(k => k.ten); return html`<p class="mo">Đã hiểu ${x.cot.length - chep.length} trên ${x.cot.length} cột.${chep.length ? ` Chép vào ghi chú của dòng mới: ${chep.join(', ')}.` : ''}</p>
    ${x.nguoi.length ? html`<h3>Khớp người trên bảng cũ với hai bên</h3><p class="mo">Chọn tài khoản của đội mình hoặc người phía khách. Để trống thì tên được ghi vào ghi chú, việc chưa giao cho ai.</p><div class="luoi">${x.nguoi.map(oNguoi)}</div>` : ''}
    ${x.trung ? html`<label class="cong-tac dv-nhap-cn"><input type="checkbox" data-cap-nhat><span>Cập nhật dòng đã có<small class="mo">Đổi người, ngày, trạng thái, link theo tệp. Ô trống không xóa gì, việc đã xong giữ nguyên trạng thái</small></span></label>` : ''}<div data-cac-dong>${phanDong()}</div>
    ${bang === 'hm' ? html`<p class="nhac vang">${icon('chuong')}<span>Việc chưa xong đã khớp người và có hạn thì người làm nhận phiếu giao việc ngay. Việc đã xong lấy ngày kết thúc làm ngày xong.</span></p>${x.dt.length ? html`<p class="nhac vang">${icon('hai_ben')}<span>Việc chỉ có người phía khách phụ trách thì khách thấy tên việc, hạn và link ở cổng đối tác. Ghi chú của bảng cũ nằm ở lịch sử nội bộ, khách không thấy.</span></p>` : ''}` : ''}`; };

  App.modal({ tieuDe: 'Nhập bảng cũ', rong: 'rong', nut: 'Nhập vào dự án', than: html`<div class="luoi">${o('Bảng này là', chon('bang', c.ds.map(b => [b.ma, b.ten]), bang), { bat: true })}${o('Tệp Excel hoặc CSV', html`<input type="file" data-tep accept=".xlsx,.csv">`, { bat: true, goi: `Trên Lark: mở bảng, bấm ba chấm ở tên bảng, xuất ra Excel hoặc CSV. Tối đa ${c.dong} dòng. Tệp đính kèm không đi theo, chỉ giữ tên và link` })}</div><div class="dv-nhap-xem" data-xem></div>`,
    mo: d => {
      const xem = async () => {
        const f = $('[data-tep]', d).files[0], noi = $('[data-xem]', d); bang = $('[name=bang]', d).value; x = thu = null; luot++; ve(noi, ''); if (!f) return;
        const l = luot; ve(noi, html`<p class="mo">Đang đọc tệp</p>`);
        try { const kq = await api.tep('/api/dv/nhap/xem?bang=' + bang, f); if (l === luot) { x = kq; ve(noi, xemTruoc()); } } catch (e) { if (l === luot) ve(noi, html`<p class="nhac do">${icon('canh')}<span>${e.message}</span></p>`); }
      };
      const tinhThu = async () => {
        const l = ++luot, noi = $('[data-cac-dong]', d), ds = cu(), ai = nguoi(d); thu = null; if (!$('[data-cap-nhat]', d)?.checked) return ve(noi, phanDong());
        ve(noi, html`<p class="mo">Đang so với dữ liệu trong dự án</p>`);
        try {
          const kq = [];
          for (let i = 0; i < ds.length; i += c.loat) { const r = await api.post('/api/dv/nhap', { bang, ds: gon(ds.slice(i, i + c.loat)), nguoi: ai, cap_nhat: true, xem: true }); if (l !== luot) return; kq.push(...r.dong.map((k, n) => ({ r: ds[i + n], k }))); }
          thu = kq; ve(noi, phanDong());
        } catch (e) { if (l === luot) ve(noi, html`<p class="nhac do">${icon('canh')}<span>${e.message}</span></p>`); }
      };
      on(d, 'change', '[data-tep], [name=bang]', xem);
      on(d, 'change', '[data-cap-nhat], [name^=ng]', tinhThu);
    },
    luu: async (f, d) => {
      if (!x) throw new Error('Chọn tệp trước');
      const cn = !!$('[data-cap-nhat]', d)?.checked; if (cn && !thu) throw new Error('Đợi so xong với dữ liệu trong dự án rồi bấm lại');
      const ds = gon([...(cn ? cu() : []), ...moi()]); /* dòng cập nhật đi trước: dòng mới trùng tên thêm vào sau mới không làm lẫn */
      if (!ds.length) throw new Error(cu().length ? 'Mọi dòng trong tệp đều đã có trong dự án. Muốn đổi theo tệp thì bật Cập nhật dòng đã có' : 'Không có dòng nào nhập được');
      const ai = nguoi(d), tong = { moi: 0, cap_nhat: 0, chua: 0 };
      for (let i = 0; i < ds.length; i += c.loat) { /* loạt nào hỏng thì các loạt trước vẫn giữ, bấm lại chỉ ghi phần còn thiếu */
        const r = await api.post('/api/dv/nhap', { bang, ds: ds.slice(i, i + c.loat), nguoi: ai, ...(cn ? { cap_nhat: true } : {}), ma_gui: `${ma}-${daGhi++}` }); tong.moi += r.moi; tong.cap_nhat += r.cap_nhat; tong.chua += r.chua_giao;
      }
      App.toast(`Đã nhập ${tong.moi} dòng mới${cn ? `, cập nhật ${tong.cap_nhat} dòng` : ''}${tong.chua ? `. ${tong.chua} việc chưa có hạn nên chưa giao được người` : ''}`); await App.lamMoi();
    } });
};
