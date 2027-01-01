'use strict';
/* Ô lọc dự án dùng chung của các màn báo cáo: mặc định Tất cả, tích được nhiều dự án, có logo trước tên.
   LocDa.nut(ds, chon) trả nút; LocDa.gan(el, ds, chon, xong) mở bảng chọn khi bấm, xong(mã[]) chạy khi bấm Áp dụng, [] là tất cả. ds: [{ma, ten, logo, loai?}] */
const LocDa = {
  logo: d => d.logo ? html`<img class="logo-da" src="${d.logo}" alt="">` : html`<span class="logo-da ld-chu" aria-hidden="true">${d.ten.slice(0, 1)}</span>`,
  nut(ds, chon) {
    const c = chon.length ? ds.filter(d => chon.includes(d.ma)) : ds, ten = !chon.length ? 'Tất cả dự án' : c.length === 1 ? c[0].ten : `${fmt.so(c.length)} dự án`;
    return html`<button type="button" class="nut ld-nut" data-loc-da aria-haspopup="dialog" aria-label="Lọc dự án: ${ten}" title="${c.map(d => d.ten).join(', ')}"><span class="ld-day">${c.slice(0, 4).map(LocDa.logo)}</span><b>${ten}</b>${icon('xuong')}</button>`;
  },
  gan(el, ds, chon, xong) {
    on(el, 'click', '[data-loc-da]', nut => {
      const dt = dienThoai(), m = document.createElement(dt ? 'dialog' : 'div'), nhom = [['dich_vu', 'Dự án dịch vụ'], ['ban_le', 'Dự án bán hàng']].map(([k, t]) => [t, ds.filter(d => d.loai === k)]).filter(n => n[1].length);
      m.className = 'menu ld-bang'; m.setAttribute('role', 'dialog'); m.setAttribute('aria-label', 'Chọn dự án'); if (!dt) m.popover = 'auto';
      const dong = d => html`<label class="ld-dong"><input type="checkbox" value="${d.ma}" ${chon.includes(d.ma) ? 'checked' : ''}>${LocDa.logo(d)}<span>${d.ten}</span></label>`;
      ve(m, html`<label class="ld-dong ld-het"><input type="checkbox" value="" ${chon.length ? '' : 'checked'}><span>Tất cả dự án</span></label>
        <div class="ld-ds">${nhom.length > 1 ? nhom.map(([t, n]) => html`<small>${t}</small>${n.map(dong)}`) : ds.map(dong)}</div><p class="ld-chan"><button type="button" class="nut chinh" data-ld-ok>Áp dụng</button></p>`);
      document.body.append(m);
      const dong_ = () => dt ? m.close() : m.hidePopover(), het = $('[value=""]', m), o = $$('.ld-ds input', m), tra = () => { dong_(); nut.focus({ preventScroll: true }); };
      /* Tích một dự án thì bỏ Tất cả; bỏ hết hoặc tích đủ thì quay về Tất cả */
      on(m, 'change', 'input', i => { const co = o.filter(x => x.checked); if (i === het || !co.length || co.length === o.length) { het.checked = true; for (const x of o) x.checked = false; } else het.checked = false; });
      on(m, 'click', '[data-ld-ok]', () => { const moi = o.filter(x => x.checked).map(x => x.value); tra(); if (moi.join() !== chon.join()) xong(moi); });
      if (dt) { m.addEventListener('close', () => m.remove()); m.addEventListener('click', e => { if (e.target === m && e.clientY < m.getBoundingClientRect().top) m.close(); }); m.showModal(); }
      else {
        m.addEventListener('toggle', e => { if (e.newState === 'closed') m.remove(); }); m.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); tra(); } });
        m.showPopover(); const r = nut.getBoundingClientRect(); m.style.left = Math.max(8, Math.min(innerWidth - m.offsetWidth - 8, r.left)) + 'px'; m.style.top = Math.max(8, Math.min(innerHeight - m.offsetHeight - 8, r.bottom + 6)) + 'px';
      }
      $('input', m).focus({ preventScroll: true });
    });
  },
};
