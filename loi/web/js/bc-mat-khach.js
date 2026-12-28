'use strict';
/* Báo cáo Vì sao mất khách: lý do khách dừng, chia theo sale, mức giá, sản phẩm. Số do bc_mat_khach.py tính, dòng ít khách thì máy chủ không trả tỷ lệ */
(() => {
  const CHIA = [['sale', 'Theo sale'], ['gia', 'Mức giá'], ['san_pham', 'Sản phẩm']], DS = '/api/bao_cao/mat_khach/ds';
  const COT = { sale: 'Người phụ trách', gia: 'Mức giá', san_pham: 'Sản phẩm' };
  let dang = 'sale';

  App.baoCao('mat-khach', {
    ten: 'Vì sao mất khách', quyen: ['bc_khach_hang', 'bc_hoi_thoai'],
    async ve(than, st) {
      const loc = { tu: st.tu, den: st.den, owner: st.owner }, d = await api.get('/api/bao_cao/mat_khach', loc), xem = App.co('khach');
      const nut = (loai, r) => xem ? html`<button type="button" class="bcb-lk" data-mat-ds="${loai}" data-khoa="${r.khoa ?? r.ten}" data-ten="${r.ten}">${r.ten}</button>` : r.ten;
      const thieu = [d.chua_ghi && ['Chưa ghi lý do', d.chua_ghi, 'đóng từ trước khi bắt buộc chọn'], d.chua_co && ['Chưa có lý do', d.chua_co, 'nạp từ ngoài vào']].filter(Boolean);
      const lyDo = r => r.du ? r.ly_do.map((l, i) => html`${i ? ', ' : ''}<span class="mat-ly">${l.ten} <b class="so">${fmt.pt(l.so, r.co)}</b></span>`) : html`<span class="mo">Chưa đủ số</span>`;
      const veBang = () => {
        ve($('[data-mat-chia]', than), html`${BCB.tab('mat-chia', CHIA, dang, 'Chia theo')}<div data-mat-bang></div>`);
        App.chiaTrang($('[data-mat-bang]', than), d[dang], ds => html`<div class="bang the"><table><thead><tr><th scope="col">${COT[dang]}</th><th scope="col" class="phai-chu">Khách dừng</th><th scope="col" class="phai-chu">Có lý do</th><th scope="col">Lý do hay gặp</th></tr></thead>
          <tbody>${ds.map(r => html`<tr><td class="dau-the">${nut(dang, r)}</td><td class="phai-chu so" data-nhan="Khách dừng">${fmt.so(r.tong)}</td><td class="phai-chu so" data-nhan="Có lý do">${fmt.so(r.co)}</td><td class="ca-dong" data-nhan="Lý do hay gặp">${lyDo(r)}</td></tr>`)}</tbody></table></div>`);
      };
      if (!d.tong) return ve(than, html`${st.rong('khách nào dừng')}`);
      const max = Math.max(0, ...d.ly_do.map(l => l.so));
      ve(than, html`<div class="o-luoi mat-bc">
        ${BCB.khoi('', 'Khách dừng vì gì', html`${d.du ? '' : html`<p class="nhac">Chưa đủ số để kết luận: mới có ${fmt.so(d.co)} khách ghi lý do, cần từ ${fmt.so(d.it_mau)} khách.</p>`}
          ${d.ly_do.length ? html`<ul class="ngang" style="--n:${d.ly_do.length}">${d.ly_do.map(l => html`<li><span class="cat">${nut('ly_do', l)}</span><span class="thanh" aria-hidden="true"><i style="width:${BD.phan(l.so, max).toFixed(1)}%"></i></span><b class="so">${fmt.so(l.so)}${d.du ? html`<small>${fmt.pt(l.so, d.co)}</small>` : ''}</b></li>`)}</ul>` : ''}
          ${thieu.length ? html`<p class="mo">${thieu.map(([ten, so, vi], i) => html`${i ? '. ' : ''}${nut('ly_do', { ten })}: ${fmt.so(so)} khách, ${vi}`)}.</p>` : ''}`, { phu: `${fmt.so(d.tong)} khách không nhu cầu hoặc từ chối liên hệ trong kỳ, đến nay chưa quay lại` })}
        ${BCB.khoi('', 'Chia theo', html`<div data-mat-chia></div><p class="mo">Tỷ lệ tính trên khách có ghi lý do. Dưới ${fmt.so(d.it_mau)} khách thì chưa đủ số. Sản phẩm và giá lấy từ đơn gần nhất hoặc món đã tư vấn.</p>`)}</div>`);
      veBang();
      on(than, 'click', '[data-mat-chia] [data-mat-chia]', b => { dang = b.dataset.matChia; veBang(); $(`[data-mat-chia="${dang}"]`, than)?.focus({ preventScroll: true }); });
      on(than, 'click', '[data-mat-ds]', b => App.bcKhach.moDanhSach({ ten: `Khách dừng: ${b.dataset.ten}`, duong: DS, q: { ...loc, loai: b.dataset.matDs, khoa: b.dataset.khoa } }));
    },
  });
})();
