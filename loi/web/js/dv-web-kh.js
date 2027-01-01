'use strict';
/* Website, tab Kế hoạch: sáu đợt việc có sẵn, chọn rồi nạp thành hạng mục ở màn Kế hoạch. Việc đã nạp thì không chọn lại được. */
(() => {
  const viec = (v, q) => html`<li class="${v.da_co ? 'co' : ''}"><label>${v.da_co ? html`<i class="wb-tich">${icon('xong')}</i>` : q ? html`<input type="checkbox" data-kh="${v.ma}">` : html`<i class="wb-cham-nho"></i>`}<span><b>${v.ten}</b><span class="wb-dau-viec">${Wb.nguoi(v.nguoi)}${v.can_duyet ? html`<span class="tc-chip cam">Cần chủ dự án duyệt</span>` : ''}${v.da_co ? html`<span class="tc-chip la">Đã có trong Kế hoạch</span>` : ''}</span>${v.cach ? html`<small>${v.cach}</small>` : ''}<small><b>Xong khi:</b> ${v.xong_khi}</small></span></label></li>`;
  Wb.TAB.ke = {
    ten: 'Kế hoạch',
    async dung(k) {
      let d; const q = () => Wb.T().quyen.ke_hoach;
      const xem = () => {
        const het = d.dot.flatMap(x => x.viec), co = het.filter(v => v.da_co).length, mo = d.dot.findIndex(x => x.viec.some(v => !v.da_co));
        ve(k, !het.length ? html`<div class="khoi">${trong('Chưa có kế hoạch mẫu')}</div>` : html`<section class="khoi wb-kh-dau"><div><h2>${co ? `${co}/${het.length} việc đã vào Kế hoạch` : `${het.length} việc chia sáu đợt, làm lần lượt`}</h2><p class="mo">${q() ? 'Chọn việc hợp với website của bạn rồi nạp. CRM tạo hạng mục, bạn giao người và hạn ở màn Kế hoạch.' : 'Quản lý dự án chọn việc để nạp vào Kế hoạch.'}</p>${Mk.thanh(co / het.length * 100)}</div><a class="nut" href="#ke-hoach">Mở Kế hoạch</a></section>
          ${d.dot.map((x, i) => { const con = x.viec.filter(v => !v.da_co).length; return html`<details class="khoi wb-dot" data-dot="${i}" ${i === (mo < 0 ? 0 : mo) ? html`open` : ''}><summary><i class="so">${i + 1}</i><span><b>${x.ten}</b><small class="mo">${x.viec.length} việc${con < x.viec.length ? `, ${x.viec.length - con} đã nạp` : ''}</small></span>${icon('xuong')}</summary>${q() && con > 1 ? html`<p class="wb-ca-dot"><button type="button" class="nut be" data-ca="${i}">Chọn cả đợt</button></p>` : ''}<ul class="wb-kh">${x.viec.map(v => viec(v, q()))}</ul></details>`; })}
          ${q() && co < het.length ? html`<div class="wb-nap" data-nap-thanh hidden><b data-nap-so></b><button type="button" class="nut phu" data-bo-chon>Bỏ chọn</button><button type="button" class="nut chinh" data-nap>Nạp vào Kế hoạch</button></div>` : ''}`);
      };
      const chonDs = () => $$('[data-kh]:checked', k), dem = () => { const n = chonDs().length, t = $('[data-nap-thanh]', k); if (!t) return; t.hidden = !n; $('[data-nap-so]', t).textContent = `Đã chọn ${n} việc`; for (const b of $$('[data-ca]', k)) b.textContent = $$('[data-kh]', b.closest('details')).every(x => x.checked) ? 'Bỏ chọn cả đợt' : 'Chọn cả đợt'; };
      k._tai = async () => { d = await Wb.cho(k, 6, () => api.get(Wb.G + '/ke-hoach')); xem(); dem(); };
      on(k, 'change', '[data-kh]', dem);
      on(k, 'click', '[data-ca]', b => { const ds = $$('[data-kh]', b.closest('details')), bat = !ds.every(x => x.checked); ds.forEach(x => { x.checked = bat; }); dem(); });
      on(k, 'click', '[data-bo-chon]', () => { chonDs().forEach(x => { x.checked = false; }); dem(); });
      on(k, 'click', '[data-nap]', b => App.lam(b, async () => { const r = await api.post(Wb.G + '/ke-hoach', { ma: chonDs().map(x => x.dataset.kh) }); App.toast(`Đã thêm ${r.so} việc vào Kế hoạch`, 'ok', { nut: [['Mở Kế hoạch', () => App.diToi('ke-hoach')]], lau: 6000 }); await k._tai(); Wb.nap().then(() => $('[data-wb-tam="tong"]')?._ve?.()).catch(() => { }); }));
      await k._tai();
    },
    /* Quay lại tab thì giữ nguyên các ô đang chọn; kết nối đổi không ảnh hưởng kế hoạch */
  };
})();
