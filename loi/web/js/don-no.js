'use strict';
/* Báo cáo nợ hàng ở màn Đơn hàng: tổng doanh số, số đơn, số món nợ và từng mã nợ. Hiện khi đang lọc Nợ hàng, nằm ngay trên bảng đơn.
   App.baoNo(el, {bat, loc, ma, ky, doiMa}): bat: đang lọc nợ hàng; loc: tham số đang lọc; ma: các mã đang chọn; ky: chữ nói khoảng ngày; doiMa(chuỗi mã): lọc lại bảng; hetNgay(): xem mọi ngày, null khi đang xem mọi ngày. Kiểu ở don-no.css */
App.baoNo = (() => {
  const MOI = 5, LOAI = 6; /* số mã, số loại màu size hiện sẵn */
  let luot = 0, het = false;
  const loai = (x, nhieu) => html`<span>${[x.mau, x.size].filter(Boolean).join(' ') || (nhieu ? 'Chưa rõ loại' : 'Một loại')} <b class="so">x${fmt.so(x.mon)}</b></span>`;
  const hang = (r, dang) => html`<button type="button" class="bno-hang" data-no-ma="${r.ma}" aria-pressed="${String(dang)}" title="${r.ten}. ${dang ? 'Bấm để xem lại mọi mã' : 'Bấm để xem các đơn nợ mã này'}">
    ${anhSP(r.ma)}<span class="bno-ten"><b>${r.gon}</b><span class="bno-loai">${(dang ? r.loai : r.loai.slice(0, LOAI)).map(x => loai(x, r.loai.length > 1))}${!dang && r.loai.length > LOAI ? html`<span>và ${fmt.so(r.loai.length - LOAI)} loại nữa</span>` : ''}</span></span>
    <span class="bno-so"><b class="so">${fmt.so(r.mon)}</b><small>món</small></span><span class="bno-so"><b class="so">${fmt.so(r.don)}</b><small>đơn</small></span><span class="bno-tien so">${fmt.tien(r.tien)}</span></button>`;
  const ve1 = (o, d, { ma, ky, loc, hetNgay }) => {
    const hien = het ? d.ds : d.ds.filter((r, i) => i < MOI || ma.includes(r.ma));
    ve(o, html`<div class="bno"><div>${Tam.tien({ icon: 'kho', ten: 'Tổng doanh số nợ', so: fmt.tien(d.doanh_so), phu: hetNgay ? `đơn ${loc.ngay_theo ? 'đi' : 'lên'} ${ky}` : ky,
      duoi: [[fmt.so(d.don), 'đơn nợ'], [fmt.so(d.mon), 'món nợ', 'Mọi món trong các đơn nợ, không tính hàng tặng kèm'], [fmt.so(d.so_ma), 'mã nợ']] })}${hetNgay ? html`<button type="button" class="nut bno-het-ngay" data-no-ngay>Xem nợ của mọi ngày</button>` : ''}</div>
      ${Tam.the({ icon: 'hop', ten: 'Nợ theo từng mã', phu: 'bấm mã để lọc đơn' }, html`<div class="bno-ds" role="group" aria-label="Các mã đang nợ">${hien.map(r => hang(r, ma.includes(r.ma)))}</div>
        ${d.ds.length > MOI ? html`<button type="button" class="nut be phu bno-them" data-no-het aria-expanded="${String(het)}">${het ? 'Thu gọn' : `Xem đủ ${fmt.so(d.ds.length)} mã`}</button>` : ''}
        <p class="mo bno-chu">Tính các đơn nợ trong bảng bên dưới${App.co('xem_het') ? '' : ', là đơn của khách bạn đang phụ trách, kể cả đơn người khác bán'}. Đơn nợ được đánh dấu cho cả đơn nên ở đây đếm mọi món trong đơn. Doanh số là tổng tiền các đơn, tiền từng mã thì chưa trừ giảm giá, chưa gồm phí giao.${d.chua_ro ? ` ${fmt.so(d.chua_ro)} đơn chưa có mã sản phẩm.` : ''}${d.so_ma > d.ds.length ? ` Chỉ hiện ${fmt.so(d.ds.length)} mã nợ nhiều nhất.` : ''}</p>`)}</div>`);
  };
  return async (el, t) => {
    const l = ++luot, kq = $('.don-kq', el);
    let o = $('[data-bao-no]', el);
    if (!t.bat) { o?.remove(); het = false; return; }
    if (!o) { kq.insertAdjacentHTML('beforebegin', '<div data-bao-no aria-label="Báo cáo nợ hàng" role="region"></div>'); o = $('[data-bao-no]', el); }
    let d;
    try { d = await api.get('/api/don/no_hang', t.loc); } catch (e) { if (l === luot && o.isConnected) ve(o, html`<p class="nhac vang">${icon('canh')}<span>Chưa tải được báo cáo nợ hàng. ${e.message}</span></p>`); return; }
    if (l !== luot || !o.isConnected) return;
    if (!d.don) return ve(o, '');
    ve1(o, d, t);
    o.onclick = e => {
      const b = e.target.closest('[data-no-ma], [data-no-het], [data-no-ngay]'); if (!b) return;
      if ('noNgay' in b.dataset) return t.hetNgay();
      if (b.dataset.noMa) return t.doiMa(t.ma.length === 1 && t.ma[0] === b.dataset.noMa ? '' : b.dataset.noMa);
      het = !het; ve1(o, d, t); $('[data-no-het]', o)?.focus({ preventScroll: true });
    };
  };
})();
