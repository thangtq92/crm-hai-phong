'use strict';
/* Kiểu xem Theo người của Kế hoạch: mỗi người một hàng, cột là việc trễ từ trước, bảy ngày của tuần, việc chưa có hạn. Máy chủ: /api/dv/theo-nguoi, việc đặt ở ngày tới hạn. Nạp sau dv-kieu.js. */
(() => {
  const MOI_O = 3, MAU = [1, 3, 2, 5], THU = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật'];
  const S = { ky: '', tg: null };
  /* Lần đầu mở theo kỳ đang chọn ở ô Thời gian: kỳ đó có hôm nay thì là tuần này, không thì tuần đầu của kỳ */
  DvXem.loc.nguoi = ({ tg }) => {
    if (S.tg !== tg) { S.tg = tg; const [a, b] = tg ? DvKy.khoang(tg) : ['', '9']; S.ky = a <= homNay() && homNay() <= b ? '' : DvKy.ma('tuan', a); }
    return S.ky ? { ky: S.ky } : {};
  };
  const vien = h => html`<button type="button" class="mk-vien dv-vien t${h.chua ? 0 : MAU[h.tt]} ${h.tre ? 'tre' : ''}" data-dv-mo="${h.id}" title="${[h.ten, h.han && `hạn ${fmt.ngay(h.han)}`, DvCung.meo(h)].filter(Boolean).join('. ')}"><span>${h.ten}</span></button>`;
  const ten = r => r.ten || ({ 0: 'Chưa giao', n: 'Đội ngoài công ty', k: `Phía ${Dv.khach()}` })[r.id] || App.tenNV(+r.id.slice(1));

  DvXem.nguoi = (el, d, { loc, tai }) => {
    DvXem.dat(d.ds);
    const co = new Map(d.ds.map(h => [h.id, h])), nay = homNay(), cot = [['tre', 'Trễ trước đó'], ...d.cot.map((n, i) => [n, THU[i], fmt.ngay(n).slice(0, 5)]), ['khong', 'Chưa có hạn']], cuon = $('.ng-khung', el)?.scrollLeft || 0;
    const o1 = (r, [k, t, n]) => { const x = r.o[k]; if (!x) return html`<td class="${k === nay ? 'nay' : ''} rong"></td>`; const mo = x.so - x.xong; return html`<td class="${k === nay ? 'nay' : ''} ${mo > 4 ? 'm2' : mo > 2 ? 'm1' : ''}" data-nhan="${n ? `${t}, ${n}` : t}"><div>${x.ids.slice(0, MOI_O).map(i => vien(co.get(i)))}${x.so > Math.min(MOI_O, x.ids.length) ? html`<button type="button" class="mk-nua" data-ng-nua="${r.id}|${k}">${x.so - Math.min(MOI_O, x.ids.length)} việc nữa</button>` : ''}</div></td>`; };
    const hang = r => html`<tr class="${r.nhieu ? 'nhieu' : ''}"><th scope="row"><div class="ng-ai">${r.id[0] === 'u' ? ddNV(+r.id.slice(1)) : html`<i class="o-icon ${r.id === '0' ? 'cam' : 'xam'}">${icon(r.id[0] === 'k' ? 'khach' : r.id[0] === 'a' ? 'nao' : 'nguoi')}</i>`}<div><b>${ten(r)}</b>${r.id[0] === 'k' && r.ten ? html`<em class="dv-uu kh-lam">Khách</em>` : ''}<small class="so">${r.mo ? `${r.mo} việc phải xong` : 'Tuần này trống'}${r.tre ? html`, <span class="qua-han">${r.tre} trễ</span>` : ''}</small>${r.nhieu ? html`<em class="dv-uu vuong">Dồn việc</em>` : ''}</div></div></th>${cot.map(c => o1(r, c))}</tr>`;
    const coHang = new Set(d.nguoi.map(r => r.id)), ranh = App.co('xem_het') && !Object.values(loc).some(Boolean) ? App.meta.users.filter(u => u.active && !coHang.has('u' + u.id)) : [];
    ve(el, html`<div class="ng"><div class="mk-thang"><button type="button" class="nut-icon" data-ng-ky="${d.truoc}" aria-label="Tuần trước">${icon('trai')}</button><b>${d.ten}</b><button type="button" class="nut-icon" data-ng-ky="${d.sau}" aria-label="Tuần sau">${icon('phai')}</button>${d.ky === d.nay ? '' : html`<button type="button" class="nut" data-ng-ky="${d.nay}">Về tuần này</button>`}</div>
      ${d.nguoi.length ? html`<div class="ng-khung" tabindex="0" role="region" aria-label="Việc theo người, ${d.ten}"><table class="ng-bang"><thead><tr><th>Người làm</th>${cot.map(([k, t, n]) => html`<th class="${k === nay ? 'nay' : ''}">${t}${n ? html`<small>${k === nay ? 'Hôm nay' : n}</small>` : ''}</th>`)}</tr></thead><tbody>${d.nguoi.map(hang)}</tbody></table></div>` : trong('Tuần này chưa có việc nào', 'Sang tuần khác hoặc bỏ bớt bộ lọc.')}
      ${d.thieu ? html`<p class="nhac">${icon('canh')}<span>Còn ${d.thieu} việc chưa hiện vì quá dài. Lọc bớt để xem đủ. Các con số vẫn đếm đủ.</span></p>` : ''}
      ${ranh.length ? html`<p class="ng-ranh"><b>Không có việc nào:</b> ${ranh.slice(0, 20).map(u => u.name).join(', ')}${ranh.length > 20 ? ` và ${ranh.length - 20} người khác` : ''}</p>` : ''}
      <p class="mk-ghichu"><span class="mk-vien t0">Chưa bắt đầu</span><span class="mk-vien t1">Đang làm</span><span class="mk-vien t3">Chờ Hải Phong</span><span class="mk-vien t2">Chờ ${Dv.khach()}</span><span class="mk-vien t5">Xong</span></p><p class="mo">Việc đặt ở ngày tới hạn. Việc nhiều người làm hiện ở hàng của từng người.${App.co('xem_het') ? '' : ' Chỉ gồm việc bạn được xem.'}</p></div>`);
    const ng = $('.ng', el), kh = $('.ng-khung', el); if (kh) kh.scrollLeft = cuon;
    on(ng, 'click', '[data-ng-ky]', b => { S.ky = b.dataset.ngKy; return tai(); });
    on(ng, 'click', '[data-ng-nua]', b => {
      const [i, k] = b.dataset.ngNua.split('|'), hg = d.nguoi.find(r => r.id === i), x = hg.o[k], c = cot.find(q => q[0] === k), con = x.so - x.ids.length;
      const h = App.modal({ tieuDe: `${ten(hg)}: ${c[2] ? `${c[1]}, ${c[2]}` : c[1].toLowerCase()}`, than: html`<div class="ng-hop">${x.ids.map(j => vien(co.get(j)))}${con ? html`<p class="mo">Còn ${con} việc chưa hiện, lọc bớt để xem đủ.</p>` : ''}</div>` });
      on(h, 'click', '[data-dv-mo]', v => { h.dong(); Dv.mo(+v.dataset.dvMo); });
    });
  };
})();
