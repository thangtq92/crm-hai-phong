'use strict';
/* Website, tab Kế hoạch: sáu đợt việc có sẵn, chọn rồi nạp thành hạng mục ở màn Kế hoạch. Việc đã nạp thì không chọn lại được. */
(() => {
  /* Nạp vào Kế hoạch chưa phải là xong: dấu tích chỉ dành cho việc đã xong thật */
  const BUOC = { chua: ['cam', 'Chưa giao ai'], lam: ['xanh', 'Đang làm'], duyet: ['xanh', 'Chờ duyệt'], khach: ['troi', 'Chờ khách'], xong: ['la', 'Xong'] };
  const dungLai = v => [v.hoan && ['xam', 'Đang hoãn'], v.vuong && ['cam', 'Đang vướng']].filter(Boolean);
  const nhan = v => [...(v.buoc === 'lam' && dungLai(v).length ? [] : [BUOC[v.buoc]]), ...dungLai(v)]; /* hoãn, vướng thì nói thẳng, không ghi Đang làm */
  const tinhTrang = v => html`${nhan(v).map(([m, t]) => html`<span class="tc-chip ${m}">${t}</span>`)}${v.tre || v.khach_tre ? html`<span class="tc-chip do">${v.tre ? 'Trễ' : 'Khách trễ'} hạn ${fmt.ngay(v.han)}</span>` : v.buoc === 'xong' ? '' : html`<small>${v.han ? `Hạn ${fmt.ngay(v.han)}` : 'Chưa có hạn'}</small>`}`;
  const viec = (v, q) => html`<li class="${v.buoc === 'xong' ? 'co' : ''}"><label>${v.buoc === 'xong' ? html`<i class="wb-tich">${icon('xong')}</i>` : v.da_co ? html`<i class="wb-cham-nho"></i>` : q ? html`<input type="checkbox" data-kh="${v.ma}">` : html`<i class="wb-cham-nho"></i>`}<span><b>${v.ten}</b><span class="wb-dau-viec">${Wb.nguoi(v.nguoi)}${v.can_duyet ? html`<span class="tc-chip cam">Cần chủ dự án duyệt</span>` : ''}${v.da_co ? tinhTrang(v) : ''}</span>${v.cach ? html`<small>${v.cach}</small>` : ''}<small><b>Xong khi:</b> ${v.xong_khi}</small></span></label></li>`;
  Wb.TAB.ke = {
    ten: 'Kế hoạch',
    async dung(k) {
      let d; const q = () => Wb.T().quyen.ke_hoach;
      const tre = x => x.viec.some(v => v.tre || v.khach_tre); /* đợt có việc trễ thì mở sẵn */
      const xem = () => {
        const s = d.so, het = d.dot.flatMap(x => x.viec), co = het.filter(v => v.da_co).length, mo = d.dot.findIndex(x => x.viec.some(v => !v.da_co));
        const cau = s.chua_giao ? `${s.chua_giao} việc chưa giao ai nên chưa ai làm.${q() ? ' Mở Kế hoạch để giao người và đặt hạn.' : ''}` : co === het.length ? 'Không còn việc nào chưa giao.' : s.tre || s.khach_tre ? '' : q() ? 'Chọn việc hợp với website của bạn rồi nạp. CRM tạo hạng mục, bạn giao người và hạn ở màn Kế hoạch.' : 'Quản lý dự án chọn việc để nạp vào Kế hoạch.';
        ve(k, !het.length ? html`<div class="khoi">${trong('Chưa có kế hoạch mẫu')}</div>` : html`<section class="khoi wb-kh-dau"><div><h2>${co ? `Đã xong ${s.xong}/${co} việc website` : `${het.length} việc chia sáu đợt, làm lần lượt`}</h2>${Wb.treKe(s)}${cau ? html`<p class="mo">${cau}</p>` : ''}${co ? Wb.caDuAn() : ''}${Mk.thanh(co ? s.xong / co * 100 : 0)}</div><a class="nut" href="${s.chua_giao && q() ? Wb.GIAO : '#ke-hoach'}">${s.chua_giao && q() ? 'Giao người làm' : 'Mở Kế hoạch'}</a></section>
          ${d.dot.map((x, i) => { const con = x.viec.filter(v => !v.da_co).length; return html`<details class="khoi wb-dot" data-dot="${i}" ${i === (mo < 0 ? 0 : mo) || tre(x) ? html`open` : ''}><summary><i class="so">${i + 1}</i><span><b>${x.ten}</b><small class="mo">${x.viec.length} việc${con < x.viec.length ? `, xong ${x.viec.filter(v => v.buoc === 'xong').length}` : ''}</small></span>${icon('xuong')}</summary>${q() && con > 1 ? html`<p class="wb-ca-dot"><button type="button" class="nut be" data-ca="${i}">Chọn cả đợt</button></p>` : ''}<ul class="wb-kh">${x.viec.map(v => viec(v, q()))}</ul></details>`; })}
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
