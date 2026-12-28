'use strict';
/* Gợi ý bộ tính năng theo lĩnh vực và mô hình kinh doanh của khách thuê. Chỉ gợi ý, người bấm mới đổi gói. Khai ở trung_tam/mo_hinh.py */
App.GoiY = (() => {
  /* {khóa tính năng: vì sao}, đúng thứ tự tính năng. Lý do của mô hình đứng trước lý do của lĩnh vực */
  const can = (S, lv, mh) => { const co = { ...S.linh_vuc.find(l => l.k === lv)?.can, ...S.mo_hinh.find(m => m.k === mh)?.can }; return S.tinh_nang.filter(t => co[t.k]).map(t => ({ ...t, vi: co[t.k] })); };
  /* Gói ít thừa nhất mà đủ phần cần. Gói dùng thử có đủ mọi thứ nhưng không phải gói để ở lâu */
  const goiDu = (S, ds) => S.goi.filter(g => g.ma !== 'dung_thu' && ds.every(t => g.tinh_nang.includes(t.k))).sort((a, b) => a.tinh_nang.length - b.tinh_nang.length)[0];

  /* Tấm gợi ý trong hộp Thêm khách, Sửa gói. co: tính năng khách đang được bật */
  const tam = (S, lv, mh, g, co) => {
    const ds = can(S, lv, mh); if (!ds.length) return html`<p class="mo nho-chu">Chọn lĩnh vực, mô hình kinh doanh để xem nên có những phần nào.</p>`;
    const thieu = ds.filter(t => !co.includes(t.k)), du = goiDu(S, ds);
    return html`<b>Nên có ${ds.length} phần này</b><ul>${ds.map(t => html`<li class="${co.includes(t.k) ? 'co' : ''}">${icon(co.includes(t.k) ? 'xong' : 'them')}<span><b>${t.ten}</b><small>${t.vi}</small></span></li>`)}</ul>
      <div class="gy-duoi"><span>${thieu.length ? `Đang thiếu ${thieu.length} phần.` : 'Khách đã có đủ.'}</span>${thieu.length ? html`${du && du.ma !== g.ma ? html`<button type="button" class="nut be chinh" data-gy-goi="${du.ma}">Dùng gói ${du.ten}</button>` : ''}<button type="button" class="nut be" data-gy-them>Bật thêm riêng khách này</button>` : ''}</div>`;
  };

  /* Thẻ Theo ngành: dòng là tính năng, cột là mô hình */
  const veBang = async (el, dau, lv0 = '') => {
    const R = await api.get('/tt/api/khach-thue/goi'), S = { ...R, goi: R.ds };
    let xem = 0, lv = lv0;
    const ve_ = () => {
      const cot = S.mo_hinh.map(m => { const ds = can(S, lv, m.k); return { ...m, ds, du: goiDu(S, ds) }; }), l = S.linh_vuc.find(x => x.k === lv);
      ve(el, html`${dau}<section class="khoi gtn gy-bang" style="--n:${cot.length}"><div class="gtn-tren"><p class="mo">Mỗi mô hình nên có những phần nào. Đây là gợi ý lúc tư vấn, không tự đổi gói của khách.</p>
          ${chon('linh_vuc', S.linh_vuc.map(x => [x.k, x.ten]), lv, { rong: 'Mọi lĩnh vực', nhan: 'Lĩnh vực' })}</div>
        <div class="tab gtn-chon" role="group" aria-label="Xem mô hình">${cot.map((m, i) => html`<button type="button" data-xem="${i}" aria-pressed="${String(i === xem)}">${m.ten}</button>`)}</div>
        <div class="gtn-cuon"><table class="gtn-bang"><thead><tr><th scope="col">Tính năng${l ? html`<small>${l.mo_ta}</small>` : ''}</th>${cot.map((m, i) => html`<th scope="col" class="${i === xem ? 'xem' : ''}"><b>${m.ten}</b><small>${m.mo_ta}</small><span class="gtn-gia">${m.du ? `Gói ${m.du.ten} là đủ` : 'Chưa gói nào đủ'}</span></th>`)}</tr></thead>
          <tbody>${S.tinh_nang.map(t => html`<tr><th scope="row"><b>${t.ten}</b><small>${t.mo_ta}</small></th>${cot.map((m, i) => { const c = m.ds.find(d => d.k === t.k); return html`<td class="${i === xem ? 'xem' : ''}">${c ? html`<span class="gy-co" title="${c.vi}">${icon('xong')}<small>${c.vi}</small></span>` : html`<span class="an-chu">Không cần</span>`}</td>`; })}</tr>`)}</tbody></table></div></section>`);
    };
    ve_();
    on(el, 'change', '[name=linh_vuc]', i => { lv = i.value; ve_(); });
    on(el, 'click', '[data-xem]', b => { xem = +b.dataset.xem; ve_(); });
  };
  return { can, tam, veBang };
})();
