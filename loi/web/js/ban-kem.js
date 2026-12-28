'use strict';
/* Gợi ý bán kèm trong form lên đơn: vài món khách hay lấy chung với món đang chọn. don.js chỉ gọi App.banKem mỗi lần giỏ đổi.
   Bảng gợi ý do máy chủ tính sẵn (crm/ban_kem.py), mỗi lần mở phần mềm chỉ lấy một lần. Không có gì đáng gợi ý thì không hiện gì. */
(() => {
  const TOI_DA = 3, GIU = 6 * 36e5, CHO = 3e3;
  let kem = {}, han = 0, dang = null, lan = 0;
  const lay = () => dang ||= api.get('/api/don/ban_kem').then(r => { kem = r.kem; han = r.san || ++lan > 5 ? Date.now() + GIU : 0; }, () => { han = Date.now() + GIU; }).finally(() => { dang = null; });

  App.banKem = (dlg, gio, kho, them) => {
    const veGoiY = () => {
      const co = new Set(gio.map(g => g.ma)), diem = new Map();
      for (const ma of co) for (const [y, pt] of kem[ma] || []) if (!co.has(y) && kho.get(y)?.gia_duyet) diem.set(y, Math.max(pt, diem.get(y) || 0));
      const ds = [...diem].sort((a, b) => b[1] - a[1]).slice(0, TOI_DA).map(([ma]) => kho.get(ma));
      let o = $('.ban-kem', dlg);
      if (!o) {
        if (!ds.length) return;
        o = document.createElement('div'); o.className = 'ban-kem'; $('.don-hang', dlg).after(o);
        on(o, 'click', '[data-ban-kem]', b => o._them(b.dataset.banKem));
      }
      o._them = them; o.hidden = !ds.length;
      const khoa = ds.map(s => s.ma).join('|');
      if (o.dataset.co === khoa) return;
      o.dataset.co = khoa;
      ve(o, html`<b>Khách hay lấy cùng</b><div>${ds.map(s => html`<button type="button" class="nut" data-ban-kem="${s.ma}" aria-label="Thêm ${s.ten}" title="${s.ten}"><span>${s.ten}</span><small class="so">${fmt.tien(s.gia)}</small></button>`)}</div>`);
    };
    veGoiY();
    dlg._banKem = veGoiY; // số về sau thì vẽ theo giỏ mới nhất
    /* Máy chủ đang tính ở nền thì lát nữa hỏi lại, vài lần chưa có thì thôi */
    const hoi = () => lay().then(() => { if (!dlg.open) return; dlg._banKem(); if (!han) { clearTimeout(dlg._hoiKem); dlg._hoiKem = setTimeout(hoi, CHO); } });
    if (gio.length && Date.now() >= han) hoi();
  };
})();
