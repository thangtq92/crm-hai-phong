'use strict';
/* Khách từ landing (khach_web.py): xem ai vừa để lại thông tin, gọi, đổi trạng thái, giao người, ghi chú. Tab Nơi nhận ở khach-web-noi.js */
(() => {
  const G = '/tt/api/khach-web', TT = { moi: ['khach', 'cam', 'chu-y'], goi: ['goi', 'xanh', 'moi'], hen: ['chat', 'troi', 'dang'], chot: ['xong', 'la', 'tot'], thoi: ['dong', 'xam', ''], rac: ['canh', 'do', 'xau'] };
  const lau = (luc, nay) => { const p = (new Date(nay) - new Date(luc)) / 60000; return p < 1 ? 'vừa xong' : p < 60 ? `${Math.floor(p)} phút trước` : p < 1440 ? `${Math.floor(p / 60)} giờ trước` : fmt.gio(luc); };
  const lienHe = k => html`${k.sdt ? html`<a class="nut chinh" href="tel:${k.sdt}">${icon('goi')}<span>${k.sdt}</span></a>` : ''}${k.email ? html`<a class="nut" href="mailto:${k.email}"><span>${k.email}</span></a>` : ''}`;
  const mo = (k, d, lai) => App.modal({ tieuDe: k.ten, huongDan: 'khach-web', nut: 'Lưu', than: html`<div class="kw-ct"><p class="kw-lh">${lienHe(k)}</p>
      ${k.nhu_cau ? html`<blockquote>${k.nhu_cau}</blockquote>` : ''}<p class="mo">${[k.cong_ty, k.form, `gửi ${fmt.gio(k.luc)}`, k.lan > 1 && `gửi ${k.lan} lần`, [k.utm_source, k.utm_campaign].filter(Boolean).join(' / ')].filter(Boolean).join(', ')}</p>
      <div class="luoi">${o('Trạng thái', chon('tt', Object.entries(d.ten), k.tt))}${o('Người phụ trách', chon('phu_trach', k.chon, k.phu_trach || '', { rong: 'Chưa giao' }))}</div>${o('Ghi chú', html`<textarea name="ghi_chu" rows="4" maxlength="2000">${k.ghi_chu}</textarea>`)}${d.chu ? html`<button type="button" class="nut be phu kw-xoa" data-kw-xoa>Xóa khách này</button>` : ''}</div>`,
    mo: h => on(h, 'click', '[data-kw-xoa]', async b => { if (await App.hoi('Xóa khách này?', { nut: 'Xóa', nguy: true, giaiThich: 'Tên, số và ghi chú bị xóa hẳn, không lấy lại được.' })) App.lam(b, async () => { await api.post(G + '/xoa', { id: k.id }); h.dong(); lai(); }, 'Đã xóa'); }),
    luu: async f => { await api.post(G, { id: k.id, sua: k.sua, tt: f.tt, phu_trach: +f.phu_trach || null, ghi_chu: f.ghi_chu }); App.toast('Đã lưu'); lai(); } });
  App.page('khach-web', {
    ten: 'Khách từ landing', icon: 'khach',
    async render(el, q) {
      const noi = q.tab === 'noi' && App.la('chu'), loc = { tt: TT[q.tt] ? q.tt : '', form: q.form || '', tim: q.tim || '' }, trang = +q.trang || 1, di = t => App.diToi('khach-web', Object.fromEntries(Object.entries({ ...loc, ...t }).filter(([, v]) => v)));
      const khung = than => html`<div class="dau"><h1>Khách từ landing</h1>${App.la('chu') ? html`<div class="tab">${[['', 'Khách'], ['noi', 'Nơi nhận']].map(([k, t]) => html`<button type="button" data-kw-tab="${k}" aria-pressed="${String(!!k === noi)}">${t}</button>`)}</div>` : ''}</div>${than}`;
      on(el, 'click', '[data-kw-tab]', b => App.diToi('khach-web', b.dataset.kwTab ? { tab: 'noi' } : {}));
      if (noi) { ve(el, khung(html`<div data-kw-noi></div>`)); return kwVeNoi($('[data-kw-noi]', el)); }
      const d = await api.get(G, { ...loc, ...(q.id ? { id: q.id } : {}), trang, moi: soDong() }), tong = Object.values(d.dem).reduce((a, b) => a + b, 0), dangLoc = loc.form || loc.tim || q.id;
      if (!d.ds.length && d.tong && trang > 1) return di({});
      if (!d.form.length) { ve(el, khung(trong('Chưa nối landing nào', 'Tạo nơi nhận, dán mã vào trang, khách để lại thông tin sẽ tự về đây.', html`<button type="button" class="nut chinh" data-kw-tab="noi">Tạo nơi nhận</button>`))); return; }
      ve(el, khung(html`${Tam.nhom({ thuoc: 'data-kw-tt', dang: loc.tt, nhan: 'Trạng thái', ds: [{ khoa: '', ten: 'Tất cả', icon: 'khach', mau: 'xanh', so: tong }, ...Object.entries(d.ten).filter(([k]) => k !== 'rac' || d.dem.rac || loc.tt === k).map(([k, t]) => ({ khoa: k, ten: t, icon: TT[k][0], mau: TT[k][1], so: d.dem[k] }))] })}
        <form class="kw-loc" role="search"><input type="search" name="tim" value="${loc.tim}" maxlength="60" placeholder="Tìm tên, số, công ty" aria-label="Tìm khách">${d.form.length > 1 ? chon('form', d.form.map(f => [f.id, f.ten]), loc.form, { rong: 'Mọi landing', nhan: 'Landing' }) : ''}${loc.tt === 'rac' && d.chu && d.dem.rac && !loc.tim && !q.id ? html`<button type="button" class="nut nguy" data-kw-don>${icon('xoa')}<span>Xóa hết ngăn này</span></button>` : ''}${q.id ? html`<button type="button" class="nut phu" data-kw-het>Xem tất cả</button>` : ''}</form>
        ${d.ds.length ? html`<div class="bang the">${phanTrang({ tong: d.tong, trang, moi: d.moi })}<table><thead><tr><th>Khách</th><th>Cần gì</th><th>Từ đâu</th><th>Phụ trách</th><th>Trạng thái</th></tr></thead><tbody>${d.ds.map((k, i) => html`<tr>
          <td class="dau-the"><button type="button" class="sl-ten" data-kw-mo="${i}"><b>${k.ten}</b></button><small class="mo so">${k.sdt || k.email}${k.cong_ty ? `, ${k.cong_ty}` : ''}</small></td><td data-nhan="Cần gì"><span class="kw-gon">${k.nhu_cau || 'Không ghi'}</span></td>
          <td data-nhan="Từ đâu">${k.form}<small class="mo">${lau(k.cuoi, d.nay)}${k.lan > 1 ? `, gửi ${k.lan} lần` : ''}</small></td><td data-nhan="Phụ trách">${k.phu_trach_ten || html`<span class="mo">Chưa giao</span>`}</td><td data-nhan="Trạng thái"><span class="tt ${TT[k.tt][2]}">${d.ten[k.tt]}</span></td></tr>`)}</tbody></table></div>`
          : trong(tong || dangLoc ? 'Không có khách nào khớp' : 'Chưa có khách nào', tong || dangLoc ? 'Bỏ bớt bộ lọc để xem thêm.' : 'Khách để lại thông tin ở landing sẽ hiện ở đây và báo chuông.')}`));
      on(el, 'click', '[data-kw-mo]', b => mo(d.ds[+b.dataset.kwMo], d, () => App.lamMoi())); on(el, 'click', '[data-kw-tt]', b => di({ tt: b.dataset.kwTt })); on(el, 'click', '[data-kw-het]', () => di({}));
      on(el, 'click', '[data-kw-don]', async b => { if (await App.hoi(`Xóa ${d.dem.rac} dòng nghi gửi rác?`, { nut: 'Xóa hết', nguy: true, giaiThich: 'Xem lướt trước kẻo sót khách thật. Khách thật thì mở ra đổi trạng thái sang Mới. Xóa rồi không lấy lại được.' })) App.lam(b, async () => { await api.post(G + '/xoa', { rac: true, form: +loc.form || null }); di({ tt: '' }); }, 'Đã xóa'); });
      on(el, 'change', '[name=form]', s => di({ form: s.value })); on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', () => App.lamMoi());
      $('.kw-loc', el).onsubmit = e => { e.preventDefault(); di({ tim: e.target.tim.value.trim() }); };
      if (q.id && d.ds.length) mo(d.ds[0], d, () => App.lamMoi());
    },
  });
})();
