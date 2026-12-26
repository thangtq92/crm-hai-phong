'use strict';
/* Chia khách cũ cho sale theo đợt: chọn nhóm, người nhận, số khách mỗi ngày; xem trước rồi mới chia. Mỗi khách nhận luôn chuỗi việc chăm sau mua */
(() => {
  const tr = n => { n = n >= 1e6 && n < 1e9 ? Math.round(n / 1e5) * 1e5 : n || 0; return BD.tienGon(n, n); };
  const o1 = (ten, v, dau, phai, { bat, tat, nho } = {}) => html`<label class="ck-o ${tat ? 'tat' : ''}"><input type="checkbox" name="${ten}" value="${v}" ${bat ? 'checked' : ''} ${tat ? 'disabled' : ''}><span class="ck-ten"><b>${dau}</b>${nho ? html`<small>${nho}</small>` : ''}</span><span class="ck-so so">${phai}</span></label>`;

  const mau = d => html`<form class="ck-hai" novalidate>
      <section class="khoi"><div class="khoi-dau"><h2>1. Chia nhóm khách nào</h2><small>Nhóm đứng trên được gọi trước</small></div>
        <div class="ck-ds">${d.nhom.map(n => o1('nhom', n.khoa, n.ten, fmt.so(n.so) + ' khách', { bat: n.san && n.so, tat: !n.so, nho: html`${n.mo_ta}${n.tien ? html`. Đã mua ${tr(n.tien)}` : ''}` }))}</div>
        ${d.cho ? html`<p class="mo nho-chu">${fmt.so(d.cho)} khách vừa mua, đang chờ nhận hàng nên chưa chia.</p>` : ''}
        ${!Object.keys(d.hang).length ? '' : html`<fieldset class="ck-hang"><legend>Chỉ lấy hạng (bỏ trống là lấy hết)</legend>${Object.entries(d.hang).map(([h, n]) => html`<label><input type="checkbox" name="hang" value="${h}" ${n ? '' : 'disabled'}>${App.nhanHang(h)} ${dem(n)}</label>`)}</fieldset>`}</section>
      <section class="khoi"><div class="khoi-dau"><h2>2. Ai nhận, bao nhiêu</h2></div>
        <div class="ck-ds">${d.nguoi.map(u => o1('nguoi', u.id, html`${ddNV(u.id)}${u.name}`, u.viec ? fmt.so(u.viec) + ' việc hôm nay' : 'Chưa có việc', { bat: u.chinh, nho: `Đang giữ ${fmt.so(u.giu)} khách` }))}</div>
        <div class="luoi ba ck-nhap">${o('Mỗi người mỗi ngày', html`<input type="number" name="moi_ngay" inputmode="numeric" min="1" max="100" value="${d.moi_ngay}">`, { goi: 'Đã trừ việc có sẵn' })}
          ${o('Chia cho mấy ngày', html`<input type="number" name="so_ngay" inputmode="numeric" min="1" max="30" value="5">`)}${o('Bắt đầu từ', oNgay('tu', homNay(), { min: homNay(), max: congNgay(homNay(), 60) }))}</div>
        <label class="ck-tuy"><input type="checkbox" name="ve_sale_cu" checked>Khách từng mua của ai thì về lại người đó, nếu còn chỗ</label>
        <label class="ck-tuy"><input type="checkbox" name="ca_chu_nhat">Gọi cả Chủ nhật</label>
        <button class="nut chinh ck-xem">${icon('tim')}Xem trước</button><p class="mo nho-chu ck-chan">Chưa giao gì cho ai cho tới khi bạn bấm Chia khách.</p></section></form>`;

  const dongXem = ds => html`<div class="bang the ck-bang"><table><thead><tr><th>Khách</th><th>Nhóm</th><th>Người nhận</th><th>Gọi ngày</th><th>Việc đầu tiên</th></tr></thead>
    <tbody>${ds.map(c => html`<tr data-id="${c.id}"><td class="dau-the"><div class="co-dd">${ddKhach(c)}<div><b>${c.name}</b><small class="so">${fmt.sdt(c.phone)}</small></div></div></td><td data-nhan="Nhóm">${c.nhom}${c.hang ? html`<br>${App.nhanHang(c.hang)}` : ''}</td><td data-nhan="Người nhận"><span class="ck-nguoi">${ddNV(c.nv_id)}<span>${c.nv}</span></span></td>
      <td class="so" data-nhan="Gọi ngày">${fmt.ngay(c.ngay)}</td><td class="ca-dong" data-nhan="Việc đầu tiên">${c.viec}${c.sau ? html`<small>Rồi thêm ${c.sau} lần nhắc sau đó</small>` : ''}</td></tr>`)}</tbody></table></div>`;
  const veXem = r => !r.so ? html`<section class="khoi">${trong('Không có khách nào để chia', r.co ? 'Người nhận đã kín việc trong những ngày này. Tăng số khách mỗi ngày hoặc chọn thêm ngày.' : 'Chọn thêm nhóm khách, hoặc bỏ bớt điều kiện hạng.')}</section>`
    : html`<section class="khoi ck-kq"><div class="khoi-dau"><h2>Sẽ chia ${fmt.so(r.so)} khách</h2><small>${r.co > r.so ? `Còn ${fmt.so(r.co - r.so)} khách để dành đợt sau` : 'Hết khách của các nhóm đã chọn'}</small></div>
      <div class="ck-tom"><div><h3>Theo người</h3><ul>${r.nguoi.map(u => html`<li><span>${u.name}</span><b class="so">${fmt.so(u.so)}</b>${u.ve_cu ? html`<small>${fmt.so(u.ve_cu)} khách cũ của mình</small>` : ''}</li>`)}</ul></div>
        <div><h3>Theo nhóm</h3><ul>${r.nhom.map(u => html`<li><span>${u.ten}</span><b class="so">${fmt.so(u.so)}</b></li>`)}</ul></div>
        <div><h3>Theo ngày gọi</h3><ul>${r.ngay.map(u => html`<li><span>${thuNgay(u.ngay)}</span><b class="so">${fmt.so(u.so)}</b></li>`)}</ul></div></div>
      <h3>Các khách gọi trước</h3>${dongXem(r.dau_ds)}
      <div class="ck-chot"><p>${r.viec_sau ? `Kèm ${fmt.so(r.viec_sau)} lần nhắc sau đó, đúng các mốc trong Quy trình chăm lại. Khách mua đơn mới thì lịch tự tính lại.` : 'Mỗi khách có một việc gọi.'}</p><button type="button" class="nut chinh" data-chia>${icon('nguoi')}Chia ${fmt.so(r.so)} khách</button></div></section>`;

  const bangDot = ds => html`<div class="bang the ck-bang"><table><thead><tr><th>Đợt</th><th class="phai-chu">Khách</th><th class="phai-chu">Đã gọi</th><th class="phai-chu">Đã mua lại</th><th class="phai-chu">Doanh số</th><th><span class="bc-an">Thao tác</span></th></tr></thead>
    <tbody>${ds.map(d => { const con = d.so - d.thu_hoi; return html`<tr><td class="dau-the"><b>Đợt ${d.id}</b><small>${fmt.gio(d.luc)}, ${d.nguoi_chia || 'Không rõ'}</small></td><td class="phai-chu so" data-nhan="Khách">${fmt.so(con)}${d.thu_hoi ? html`<small>Đã thu hồi ${fmt.so(d.thu_hoi)}</small>` : ''}</td>
      <td class="phai-chu so" data-nhan="Đã gọi">${fmt.so(d.da_goi)}<small>${con ? fmt.pt(d.da_goi, con) : ''}</small></td><td class="phai-chu so" data-nhan="Đã mua lại">${fmt.so(d.da_mua)}<small>${con ? fmt.pt(d.da_mua, con) : ''}</small></td><td class="phai-chu so" data-nhan="Doanh số">${fmt.tien(d.tien)}</td>
      <td class="phai-chu ca-dong">${con > 0 ? html`<button type="button" class="nut be" data-thu="${d.id}">Thu hồi</button>` : ''}</td></tr>`; })}</tbody></table></div>`;

  App.page('chia-khach', {
    thanhKhach: true, ten: 'Chia khách cũ', icon: 'nguoi', nhom: 'Chăm khách', quyen: ['khach_giao'],
    async render(el) {
      let d = await api.get('/api/chia_khach'), xem = null, gui = null, luot = 0;
      ve(el, html`<div class="dau"><div><h1>Chia khách cũ</h1><p>Khách chưa giao cho ai được chia cho sale, mỗi người mỗi ngày một số vừa sức.</p></div>${App.co('cd_gia') ? html`<a class="nut" href="#cai-dat?tab=quy-trinh">${icon('lap')}Quy trình chăm lại</a>` : ''}</div>
        <div data-canh></div><div data-mau></div><div data-xem aria-live="polite"></div><section class="khoi ck-dot"><h2>Các đợt đã chia</h2><div data-dot></div></section>`);
      const oMau = $('[data-mau]', el), oXem = $('[data-xem]', el);
      const veDot = () => { const h = $('[data-dot]', el); if (d.dot.length) App.chiaTrang(h, d.dot, bangDot); else ve(h, html`<p class="mo">Chưa chia đợt nào.</p>`); };
      const veHet = () => {
        const co = d.nhom.some(n => n.so);
        ve($('[data-canh]', el), d.chua_duyet_gia ? html`<p class="nhac vang ck-canh">${icon('canh')}<span>${fmt.so(d.chua_duyet_gia)} mã đang bán chưa duyệt giá. Duyệt giá ở Sản phẩm trước khi cho sale gọi.</span></p>` : '');
        ve(oMau, !co ? html`<section class="khoi">${trong('Không còn khách nào chờ chia', 'Khách vừa liên hệ trong 7 ngày, đang có đơn chưa giao hoặc đã từ chối liên hệ không nằm ở đây.')}</section>`
          : !d.nguoi.length ? html`<section class="khoi">${trong('Chưa có ai nhận được khách', 'Thêm tài khoản sale hoặc CSKH ở Cài đặt trước.')}</section>` : mau(d));
        veDot();
      };
      const lai = async () => { d = await api.get('/api/chia_khach'); xem = gui = null; luot++; ve(oXem, ''); veHet(); App.demViec(); };
      const doc = f => {
        const lay = t => $$(`[name=${t}]:checked`, f).map(i => i.value), so = t => Number($(`[name=${t}]`, f).value);
        return { nhom: lay('nhom'), hang: lay('hang'), nguoi: lay('nguoi').map(Number), moi_ngay: so('moi_ngay'), so_ngay: so('so_ngay'), tu: $('[name=tu]', f).value, ve_sale_cu: $('[name=ve_sale_cu]', f).checked, ca_chu_nhat: $('[name=ca_chu_nhat]', f).checked };
      };
      veHet();
      on(oMau, 'submit', 'form', (f, e) => {
        e.preventDefault();
        App.lam($('.ck-xem', f), async () => {
          const l = ++luot, b = doc(f), r = await api.post('/api/chia_khach/xem', b);
          if (l !== luot) return;
          gui = b; xem = r; ve(oXem, veXem(r)); oXem.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
      });
      /* Đổi lựa chọn thì bản xem trước không còn đúng: bỏ đi, bắt xem lại */
      on(oMau, 'change', 'input', () => { luot++; if (xem) { xem = gui = null; ve(oXem, html`<p class="nhac ck-canh">${icon('canh')}<span>Lựa chọn vừa đổi. Bấm Xem trước lại để thấy danh sách mới.</span></p>`); } });
      on(oXem, 'click', '[data-chia]', b => App.lam(b, async () => {
        const r = await api.post('/api/chia_khach/luu', { ...gui, dau: xem.dau });
        App.toast(`Đã chia ${fmt.so(r.so)} khách, đợt ${r.dot}`);
        await lai();
      }));
      on(el, 'click', '[data-thu]', async b => {
        if (!await App.hoi(`Thu hồi khách của đợt ${b.dataset.thu}?`, { nut: 'Thu hồi', nguy: true, giaiThich: 'Khách chưa ai gọi trở về chưa giao cho ai và hết lịch nhắc. Khách đã gọi, đã có đơn hoặc có việc thêm tay thì giữ nguyên người phụ trách.' })) return;
        App.lam(b, async () => { const r = await api.post('/api/chia_khach/thu_hoi', { dot: +b.dataset.thu }); App.toast(`Đã thu hồi ${fmt.so(r.so)} khách${r.giu ? `, giữ lại ${fmt.so(r.giu)} khách đã có người chăm` : ''}`); await lai(); });
      });
    },
  });
})();
