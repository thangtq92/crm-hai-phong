'use strict';
/* Bàn giao ca: phiếu chờ nhận, ca đang giữ, soạn phiếu từ việc đang dở, các phiếu trước đây */
(() => {
  const LOAI = [['cho', 'Khách đang chờ', 'chat', 'cam'], ['don', 'Đơn đang kẹt', 'canh', 'do'], ['hen', 'Lịch hẹn', 'lich', 'xanh']];
  const TT = { cho: ['Chờ nhận', 'chu-y'], nhan: ['Đang giữ ca', 'dang'], xong: ['Đã xong ca', 'tot'], tu_choi: ['Bị từ chối', 'xau'], huy: ['Đã rút lại', 'dung'], het_han: ['Đã quá giờ', 'dung'] };
  const nhan = t => html`<span class="tt ${TT[t][1]}">${TT[t][0]}</span>`;
  const nguoiMo = (d, m) => m.customer_id && (App.co('xem_het') || d?.mo_khach); /* người nhận chỉ mở được hồ sơ khi dự án cho phép */

  /* Một mục: khách, việc cần làm, tình trạng đơn, lời dặn */
  const muc = (m, { dau = '', nut = '', mo = false } = {}) => html`<li class="bg-muc ${m.da ? 'bg-da' : ''}">${dau}<div class="bg-chu">
      <div class="bg-ten">${mo ? html`<button type="button" class="viec-lien" data-khach="${m.customer_id}">${m.name}</button>` : html`<b>${m.name}</b>`}${m.phone ? html`<span class="so mo">${soMang(m.phone)}</span>` : ''}${m.ca_truoc ? html`<span class="tt">Từ ca trước</span>` : ''}</div>
      <p>${m.viec}</p>${m.don ? html`<small class="mo">Đơn <span class="so">${m.don}</span>${m.don_tt ? `, ${m.don_tt.toLowerCase()}` : ''}${m.hang ? `. ${m.hang}` : ''}</small>` : ''}
      ${m.ghi_chu ? html`<p class="bg-dan">Dặn: ${m.ghi_chu}</p>` : ''}${m.kq ? html`<p class="bg-kq">Đã làm: ${m.kq}</p>` : ''}</div>${nut}</li>`;
  const cacPhan = (ds, ve1) => LOAI.map(([k, ten]) => { const co = ds.filter(m => m.loai === k); return co.length ? html`<h3 class="bg-phan">${ten} ${dem(co.length)}</h3><ul class="bg-ds">${co.map(ve1)}</ul>` : ''; });
  const loiDan = g => g.ghi_chu ? html`<p class="nhac">${icon('chat')}<span>${g.ghi_chu}</span></p>` : '';
  const xongMay = g => { const n = g.muc.filter(m => m.da).length; return g.muc.length ? `Đã làm ${fmt.so(n)} trong ${fmt.so(g.muc.length)} mục` : 'Chỉ có lời dặn'; };

  const theNhan = (g, d) => g.tt === 'cho'
    ? html`<section class="khoi bg-cho" data-phieu="${g.id}"><div class="khoi-dau"><div><h2>${g.giao_ten} giao ca cho bạn</h2><small>${fmt.gio(g.luc_giao)}, ${fmt.so(g.muc.length)} mục. Nhận rồi mới thấy số điện thoại</small></div>
        <div class="nhom-nut"><button type="button" class="nut" data-tu-choi>Chưa nhận được</button><button type="button" class="nut chinh" data-nhan>Nhận ca</button></div></div>${loiDan(g)}${cacPhan(g.muc, m => muc(m))}</section>`
    : html`<section class="khoi" data-phieu="${g.id}"><div class="khoi-dau"><div><h2>Ca bạn đang giữ, nhận từ ${g.giao_ten}</h2><small>${xongMay(g)}. Tự khép lúc ${fmt.gio(g.han)}</small></div><button type="button" class="nut" data-het-ca>Kết thúc ca</button></div>
        ${loiDan(g)}${cacPhan(g.muc, m => muc(m, { mo: nguoiMo(d, m), nut: m.da ? html`<span class="tt tot">Đã xong</span>`
          : html`<div class="bg-nut">${goiDuoc(m.phone, { dnc: m.dnc }) ? html`<button class="nut be" ${nutBamGoi(m.phone, { ten: m.name, id: nguoiMo(d, m) ? m.customer_id : 0 })}>${icon('goi')}Gọi</button>` : ''}<button type="button" class="nut be" data-lam-xong="${m.id}">Ghi đã làm</button></div>` }))}</section>`;
  const theGiao = g => html`<section class="khoi" data-phieu="${g.id}"><div class="khoi-dau"><div><h2>Phiếu bạn giao cho ${g.nhan_ten}</h2><small>${g.tt === 'cho' ? `Giao lúc ${fmt.gio(g.luc_giao)}, đang chờ nhận` : g.tt === 'tu_choi' ? `Lý do: ${g.ly_do}` : `Nhận lúc ${fmt.gio(g.luc_nhan)}. ${xongMay(g)}`}</small></div>
      <div class="nhom-nut">${nhan(g.tt)}${g.tt === 'cho' ? html`<button type="button" class="nut be" data-rut>Rút lại</button>` : ''}<button type="button" class="nut be" data-xem="${g.id}">Xem phiếu</button></div></div></section>`;

  const soan = d => {
    const s = d.soan, tong = LOAI.reduce((t, [k]) => t + s[k].length, 0);
    const ngoai = Object.entries(s.du).map(([k, n]) => `${fmt.so(n)} mục ở phần ${LOAI.find(l => l[0] === k)[1].toLowerCase()}`);
    return html`<section class="khoi bg-soan"><div class="khoi-dau"><div><h2>Phiếu cho ca sau</h2><small>${tong ? 'CRM đã gom sẵn. Bỏ chọn mục không cần giao' : 'Bạn không còn việc nào đang dở'}</small></div></div>
      ${ngoai.length ? html`<p class="nhac vang">${icon('canh')}<span>Phiếu dài quá nên chưa kèm ${ngoai.join(', ')}. Xem ở màn Việc hôm nay.</span></p>` : ''}
      ${LOAI.map(([k, ten]) => html`<div class="bg-khoi" data-loai="${k}"><div class="bg-phan-dau"><h3 class="bg-phan">${ten} ${dem(s[k].length)}</h3>${s[k].length > 1 ? html`<button type="button" class="nut phu be" data-ca="${k}">Bỏ chọn hết</button>` : ''}</div>
        ${s[k].length ? html`<ul class="bg-ds">${s[k].map(m => muc({ ...m, ghi_chu: '' }, { dau: html`<input type="checkbox" data-khoa="${m.khoa}" checked aria-label="Giao ${m.name}">`,
          nut: html`<input class="bg-o-dan" data-dan="${m.khoa}" maxlength="300" value="${m.ghi_chu || ''}" placeholder="Dặn thêm" aria-label="Dặn thêm về ${m.name}">` }))}</ul>` : html`<p class="mo">Không có.</p>`}</div>`)}
      ${s.tre_lau ? html`<p class="mo bg-tre">Còn ${fmt.so(s.tre_lau)} việc trễ hơn 3 ngày không đưa vào phiếu. <a href="#viec?muc=qua_han">Xem việc quá hạn</a></p>` : ''}
      ${d.nguoi.length ? html`<div class="luoi bg-cuoi">${o('Người ca sau', chon('nhan_id', d.nguoi.map(n => [n.id, n.name]), '', { rong: 'Chọn người' }), { bat: true })}${o('Lời dặn chung', html`<textarea name="ghi_chu" rows="2" maxlength="2000"></textarea>`)}</div>
        <div class="bg-gui"><span class="mo" data-dem></span><button type="button" class="nut chinh" data-giao>Giao ca</button></div>` : html`<p class="mo">Dự án chưa có ai khác nhận được ca.</p>`}</section>`;
  };

  const xemPhieu = g => App.modal({ tieuDe: `${g.giao_ten} giao cho ${g.nhan_ten}`, rong: 'rong', than: html`<p>${nhan(g.tt)} <span class="mo">Giao lúc ${fmt.gio(g.luc_giao)}${g.luc_nhan ? `, nhận lúc ${fmt.gio(g.luc_nhan)}` : ''}</span></p>${g.ly_do ? html`<p>Lý do từ chối: ${g.ly_do}</p>` : ''}${loiDan(g)}
    ${g.muc.length ? cacPhan(g.muc, m => muc(m, { nut: m.tt === 'chuyen' ? html`<span class="tt">Đã giao tiếp</span>` : m.da ? html`<span class="tt tot">Đã xong</span>` : html`<span class="tt chu-y">Chưa làm</span>` })) : html`<p class="mo">Phiếu này chỉ có lời dặn.</p>`}` });

  App.page('ban-giao', {
    ten: 'Bàn giao ca', icon: 'hai_chieu', quyen: ['viec'], nhom: 'Hằng ngày',
    async render(el, q) {
      const moi = soDong(), [d, so] = await Promise.all([api.get('/api/ban_giao'), api.get('/api/ban_giao/so', { trang: q.trang, moi_trang: moi })]);
      const choNhan = d.giao.some(g => g.tt === 'cho'), ghi = App.co('ghi');
      ve(el, html`<div class="dau"><div><h1>Bàn giao ca</h1><p>Người phụ trách khách vẫn giữ nguyên, ca sau chỉ làm thay phần trong phiếu.</p></div></div>
        ${d.nhan.map(g => theNhan(g, d))}${d.giao.map(theGiao)}${ghi && !choNhan ? soan(d) : ''}
        <section class="khoi"><div class="khoi-dau"><h2>Các phiếu trước đây</h2></div>${so.ds.length ? html`${phanTrang({ tong: so.tong, trang: so.trang, moi })}<div class="bang the"><table><thead><tr><th>Người giao</th><th>Người nhận</th><th>Lúc giao</th><th class="phai-chu">Số mục</th><th>Tình trạng</th><th><span class="an-chu">Xem</span></th></tr></thead>
          <tbody>${so.ds.map(g => html`<tr><td class="dau-the"><b>${g.giao_ten || 'Đã nghỉ'}</b></td><td data-nhan="Người nhận">${g.nhan_ten || 'Đã nghỉ'}</td><td data-nhan="Lúc giao" class="so">${fmt.gio(g.luc_giao)}</td><td data-nhan="Số mục" class="phai-chu so">${fmt.so(g.so_muc)}</td><td data-nhan="Tình trạng">${nhan(g.tt)}</td><td><button type="button" class="nut be" data-xem="${g.id}">Xem</button></td></tr>`)}</tbody></table></div>`
          : trong('Chưa có phiếu bàn giao nào')}</section>`);

      const demChon = () => { const n = $$('[data-khoa]:checked', el).length, c = $('[data-dem]', el); if (c) c.textContent = n ? `Đang chọn ${fmt.so(n)} mục` : 'Chưa chọn mục nào';
        for (const k of $$('.bg-khoi', el)) { const b = $('[data-ca]', k); if (b) b.textContent = $('[data-khoa]:checked', k) ? 'Bỏ chọn hết' : 'Chọn hết'; } };
      demChon();
      const ma = b => +b.closest('[data-phieu]').dataset.phieu, gui = (b, duong, du, bao) => App.lam(b, async () => { try { await api.post('/api/ban_giao/' + duong, du); } finally { App.lamMoi(); } }, bao);
      on(el, 'change', '[data-khoa]', demChon);
      on(el, 'click', '[data-ca]', b => { const o1 = $$('[data-khoa]', b.closest('.bg-khoi')), co = o1.some(i => i.checked); o1.forEach(i => { i.checked = !co; }); demChon(); });
      on(el, 'click', '[data-giao]', async b => {
        const nhan_id = +$('[name=nhan_id]', el).value, ghi_chu = $('[name=ghi_chu]', el).value.trim(), ds = $$('[data-khoa]:checked', el).map(i => ({ khoa: i.dataset.khoa, ghi_chu: $('[data-dan]', i.closest('li')).value.trim() }));
        if (!nhan_id) return App.toast('Chọn người ca sau', 'loi');
        if (!ds.length && !ghi_chu) return App.toast('Chọn ít nhất một mục, hoặc ghi lời dặn', 'loi');
        const ten = d.nguoi.find(n => n.id === nhan_id).name;
        if (await App.hoi(`Giao ca cho ${ten}?`, { nut: 'Giao ca', giaiThich: `${ds.length ? `${fmt.so(ds.length)} mục` : 'Chỉ có lời dặn'}. ${ten} bấm nhận thì mới thành ca của họ.` })) App.lam(b, async () => { await api.post('/api/ban_giao/giao', { nhan_id, ghi_chu, muc: ds }); await App.lamMoi(); }, `Đã giao cho ${ten}, chờ nhận`);
      });
      on(el, 'click', '[data-nhan]', b => { if (b.dataset.nhan === '') gui(b, 'nhan', { id: ma(b), nhan: true }, 'Đã nhận ca'); });
      on(el, 'click', '[data-tu-choi]', b => App.modal({ tieuDe: 'Chưa nhận được ca', rong: 'nho', nut: 'Báo người giao', than: html`<div class="luoi mot">${o('Lý do', html`<textarea name="ly_do" rows="3" maxlength="300"></textarea>`, { bat: true })}</div>`,
        luu: async f => { if (!f.ly_do) throw new Error('Ghi lý do'); await api.post('/api/ban_giao/nhan', { id: ma(b), nhan: false, ly_do: f.ly_do }); App.toast('Đã báo người giao'); App.lamMoi(); } }));
      on(el, 'click', '[data-rut]', b => gui(b, 'rut', { id: ma(b) }, 'Đã rút phiếu'));
      on(el, 'click', '[data-het-ca]', async b => { const g = d.nhan.find(x => x.id === ma(b)), con = g.muc.filter(m => !m.da).length;
        if (await App.hoi('Kết thúc ca này?', { nut: 'Kết thúc ca', giaiThich: con ? `Còn ${fmt.so(con)} mục chưa làm, sẽ về lại người phụ trách. Muốn giao tiếp cho ca sau thì giao ở phần Phiếu cho ca sau trước.` : 'Mọi mục đã làm xong.' })) gui(b, 'xong', { id: g.id }, 'Đã kết thúc ca'); });
      on(el, 'click', '[data-lam-xong]', b => { const m = d.nhan.flatMap(g => g.muc).find(x => x.id === +b.dataset.lamXong);
        App.modal({ tieuDe: m.name, rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot"><p>${m.viec}</p>${o('Đã làm gì', html`<textarea name="kq" rows="3" maxlength="1000"></textarea>`, { bat: true, goi: m.customer_id ? 'Câu này vào lịch sử của khách để người phụ trách đọc' : '' })}</div>`,
          luu: async f => { if (!f.kq) throw new Error('Ghi đã làm gì với khách'); await api.post('/api/ban_giao/muc', { id: m.id, kq: f.kq }); App.toast('Đã ghi'); App.lamMoi(); } }); });
      on(el, 'click', '[data-xem]', b => App.lam(b, async () => { xemPhieu(await api.get('/api/ban_giao/phieu', { id: b.dataset.xem })); }));
      on(el, 'click', '[data-khach]', b => App.moKhach(+b.dataset.khach));
      on(el, 'click', '.phan-trang [data-trang]', b => App.diToi('ban-giao', { trang: b.dataset.trang }));
      on(el, 'change', '.phan-trang [name=moi]', () => q.trang ? App.diToi('ban-giao') : App.lamMoi());
    },
  });
})();
