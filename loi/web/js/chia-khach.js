'use strict';
/* Chia khách cũ cho sale theo đợt: chọn nhóm, người nhận, số khách mỗi ngày; xem trước rồi mới chia. Mỗi khách nhận luôn chuỗi việc chăm sau mua.
   Thanh dưới cùng ước tính ngay trên máy; số đúng do máy chủ xếp khi bấm Xem trước */
(() => {
  const tr = n => { n = n >= 1e6 && n < 1e9 ? Math.round(n / 1e5) * 1e5 : n || 0; return BD.tienGon(n, n); };
  /* Mỗi nhóm một hình, một màu */
  const HINH = { vua_mua: ['don', 'la'], keo: ['hai_chieu', 'ngoc'], quen: ['tim_yeu', 'tim'], nguoi: ['dong_ho', 'vang'], lau: ['lich', 'do'], xac_minh: ['diem', 'vang'], chua_mua: ['chat', 'xanh'] };
  const hinh = (i, mau) => html`<i class="o-icon ${mau}" aria-hidden="true">${icon(i)}</i>`;
  const vach = (a, b, lop = '') => html`<span class="ck-vach ${lop}" aria-hidden="true"><i style="width:${BD.phan(a, b).toFixed(1)}%"></i></span>`;
  const cong = (ds, k) => ds.reduce((t, x) => t + x[k], 0);

  /* ---------- Dải tổng ---------- */
  const daiTong = d => {
    const so = cong(d.nhom, 'so'), san = cong(d.nhom.filter(n => n.san), 'so');
    return html`<div class="dai-so ck-dai">
      ${oSo({ ten: 'Khách chờ chia', so: fmt.so(so), phu: san ? `${fmt.so(san)} khách nên chia trước` : 'Chưa ai phụ trách', chinh: true, icon: 'khach' })}
      ${oSo({ ten: 'Tiền họ đã mua', so: tr(cong(d.nhom, 'tien')), phu: 'Tổng các đơn trước đây', giai: fmt.tien(cong(d.nhom, 'tien')) })}
      <div data-suc></div><div data-het></div></div>`;
  };

  /* ---------- Bước 1: nhóm khách ---------- */
  const theNhom = (n, i, max) => { const [h, mau] = HINH[n.khoa] || ['khach', 'xanh']; return html`<label class="ck-nhom ${n.so ? '' : 'tat'}"><input type="checkbox" name="nhom" value="${n.khoa}" ${n.san && n.so ? 'checked' : ''} ${n.so ? '' : 'disabled'}>
      ${hinh(h, mau)}<span class="ck-ten"><b>${i + 1}. ${n.ten}</b><small>${n.mo_ta}</small></span>
      <span class="ck-so"><b class="so">${fmt.so(n.so)}</b> khách${n.tien ? html`<small title="${fmt.tien(n.tien)}">Đã mua ${tr(n.tien)}</small>` : ''}</span>
      ${vach(n.so, max, mau)}${n.san && n.so ? html`<em class="ck-nhan">${icon('xong')}Nên chia trước</em>` : ''}</label>`; };

  /* ---------- Bước 2: người nhận ---------- */
  const theNguoi = u => html`<label class="ck-nv"><input type="checkbox" name="nguoi" value="${u.id}" ${u.chinh ? 'checked' : ''}>${ddNV(u.id, '')}<span class="ck-ten"><b>${u.name}</b><small>Đang giữ ${fmt.so(u.giu)} khách</small></span><span class="ck-tai" data-tai="${u.id}"></span></label>`;
  /* Hôm nay đã có bao nhiêu việc trên sức mỗi ngày: kín thì đổi màu và đổi chữ */
  const taiNguoi = (u, m) => { const con = Math.max(0, m - u.viec); return html`${vach(u.viec, m, con ? 'xanh' : 'do')}<small>${u.viec ? `${fmt.so(u.viec)} việc hôm nay, ` : 'Hôm nay '}${con ? html`còn nhận <b class="so">${fmt.so(con)}</b>` : html`<b class="ck-kin">đã kín</b>`}</small>`; };
  const oTang = (ten, name, v, max, buoc, goi) => html`<div class="o"><span id="ck-l-${name}">${ten}</span><div class="ck-tang"><button type="button" data-tang="-${buoc}" aria-label="Giảm ${ten.toLowerCase()}">−</button><input type="number" name="${name}" inputmode="numeric" min="1" max="${max}" value="${v}" aria-labelledby="ck-l-${name}"><button type="button" data-tang="${buoc}" aria-label="Tăng ${ten.toLowerCase()}">+</button></div><small>${goi}</small></div>`;

  const mau = d => { const max = Math.max(1, ...d.nhom.map(n => n.so)), co = Object.values(d.hang).some(Boolean); return html`${daiTong(d)}<form class="ck-form" novalidate><div class="ck-hai">
      <section class="khoi"><div class="khoi-dau"><h2>1. Chia nhóm khách nào</h2><small>Gọi theo thứ tự 1, 2, 3</small></div>
        <div class="ck-luoi">${d.nhom.map((n, i) => theNhom(n, i, max))}</div>
        ${co ? html`<fieldset class="ck-hang"><legend>Chỉ lấy hạng (bỏ trống là lấy hết)</legend>${Object.entries(d.hang).map(([h, n]) => html`<label class="the-chon"><input type="checkbox" name="hang" value="${h}" ${n ? '' : 'disabled'}>${App.nhanHang(h)} ${dem(n)}</label>`)}</fieldset>` : ''}
        ${d.cho ? html`<p class="mo nho-chu ck-cho">${icon('xe')}${fmt.so(d.cho)} khách vừa mua, đang chờ nhận hàng nên chưa chia.</p>` : ''}</section>
      <section class="khoi"><div class="khoi-dau"><h2>2. Ai nhận, bao nhiêu</h2>${d.nguoi.length > 2 ? html`<button type="button" class="nut phu be" data-ca-doi>Chọn cả đội</button>` : ''}</div>
        <div class="ck-doi">${d.nguoi.map(theNguoi)}</div>
        <div class="ck-nhap">${oTang('Mỗi người mỗi ngày', 'moi_ngay', d.moi_ngay, 100, 5, 'Đã trừ việc có sẵn')}${oTang('Chia cho mấy ngày', 'so_ngay', 5, 30, 1, 'Tối đa 30 ngày')}${o('Bắt đầu từ', oNgay('tu', homNay(), { min: homNay(), max: congNgay(homNay(), 60) }))}</div>
        <label class="ck-tuy"><input type="checkbox" name="ve_sale_cu" checked>Khách từng mua của ai thì về lại người đó, nếu còn chỗ</label>
        <label class="ck-tuy"><input type="checkbox" name="ca_chu_nhat">Gọi cả Chủ nhật</label></section></div>
      <div class="ck-thanh"><div class="ck-tin" aria-live="polite"></div><button class="nut chinh ck-xem">${icon('tim')}Xem trước</button></div></form>`; };

  /* ---------- Hết khách: nói vì sao, chỉ chỗ làm tiếp, xem sức của đội ---------- */
  const nutSang = (id, q, ten, i) => App.duocVao(id) ? html`<a class="nut" href="#${id}${q}">${icon(i)}${ten}</a>` : '';
  const hetKhach = d => html`<div class="ck-het ${d.nguoi.length ? '' : 'mot'}"><section class="khoi"><div class="ck-het-dau">${hinh('xong', 'la')}<div><h2>Không còn khách nào chờ chia</h2><p class="mo">Mọi khách gọi được đều đã có người phụ trách hoặc đã có lịch chăm.</p></div></div>
      <h3>Khách nào không nằm ở đây</h3><ul class="ck-vi"><li>${icon('goi')}Vừa liên hệ trong 7 ngày</li><li>${icon('xe')}Đang có đơn chưa giao${d.cho ? html`, hoặc vừa mua chờ nhận hàng ${dem(d.cho)}` : ''}</li><li>${icon('khoa')}Đã từ chối liên hệ, sai số, không nhu cầu</li><li>${icon('canh')}Đang có sự cố chưa xử lý xong</li></ul>
      <h3>Làm tiếp</h3><div class="nhom-nut ck-tiep">${nutSang('khai-thac', '', 'Khai thác khách', 'dich')}${nutSang('khach', '?loc=qua_han', 'Khách quá hạn', 'canh')}${nutSang('khach', '?loc=khong_lich', 'Khách chưa có lịch', 'lich')}${nutSang('khach', '', 'Khách hàng', 'khach')}</div></section>
    ${d.nguoi.length ? html`<section class="khoi"><div class="khoi-dau"><h2>Sức của đội hôm nay</h2><small>Tính ${d.moi_ngay} khách mỗi người</small></div><div class="ck-doi">${d.nguoi.map(u => html`<div class="ck-nv xem">${ddNV(u.id, '')}<span class="ck-ten"><b>${u.name}</b><small>Đang giữ ${fmt.so(u.giu)} khách</small></span><span class="ck-tai">${taiNguoi(u, d.moi_ngay)}</span></div>`)}</div></section>` : ''}</div>`;

  /* ---------- Xem trước ---------- */
  const dongXem = ds => html`<div class="bang the ck-bang"><table><thead><tr><th>Khách</th><th>Nhóm</th><th>Người nhận</th><th>Gọi ngày</th><th>Việc đầu tiên</th></tr></thead>
    <tbody>${ds.map(c => html`<tr data-id="${c.id}"><td class="dau-the"><div class="co-dd">${ddKhach(c)}<div><b>${c.name}</b><small class="so">${fmt.sdt(c.phone)}</small></div></div></td><td data-nhan="Nhóm">${c.nhom}${c.hang ? html`<br>${App.nhanHang(c.hang)}` : ''}</td><td data-nhan="Người nhận"><span class="ck-nguoi">${ddNV(c.nv_id)}<span>${c.nv}</span></span></td>
      <td class="so" data-nhan="Gọi ngày">${fmt.ngay(c.ngay)}</td><td class="ca-dong" data-nhan="Việc đầu tiên">${c.viec}${c.sau ? html`<small>Rồi thêm ${c.sau} lần nhắc sau đó</small>` : ''}</td></tr>`)}</tbody></table></div>`;
  const cot = (ten, ds) => { const max = Math.max(1, ...ds.map(x => x.so)); return html`<div><h3>${ten}</h3><ul>${ds.map(x => html`<li>${x.dau || ''}<span class="cat">${x.ten}</span><b class="so">${fmt.so(x.so)}</b>${vach(x.so, max, 'xanh')}${x.phu ? html`<small>${x.phu}</small>` : ''}</li>`)}</ul></div>`; };
  const veXem = r => !r.so ? html`<section class="khoi">${trong('Không có khách nào để chia', r.co ? 'Người nhận đã kín việc trong những ngày này. Tăng số khách mỗi ngày hoặc chọn thêm ngày.' : 'Chọn thêm nhóm khách, hoặc bỏ bớt điều kiện hạng.')}</section>`
    : html`<section class="khoi ck-kq"><div class="khoi-dau"><h2>Sẽ chia ${fmt.so(r.so)} khách</h2><small>${r.co > r.so ? `Còn ${fmt.so(r.co - r.so)} khách để dành đợt sau` : 'Hết khách của các nhóm đã chọn'}</small></div>
      <div class="ck-tom">${cot('Theo người', r.nguoi.map(u => ({ ten: u.name, so: u.so, dau: ddNV(u.id), phu: u.ve_cu ? `${fmt.so(u.ve_cu)} khách cũ của mình` : '' })))}${cot('Theo nhóm', r.nhom)}${cot('Theo ngày gọi', r.ngay.map(u => ({ ten: thuNgay(u.ngay), so: u.so })))}</div>
      <h3>Các khách gọi trước</h3>${dongXem(r.dau_ds)}</section>
      <div class="ck-thanh ck-chot"><div class="ck-tin"><b>Sẽ chia ${fmt.so(r.so)} khách</b><small>${r.viec_sau ? `Kèm ${fmt.so(r.viec_sau)} lần nhắc sau đó, đúng các mốc trong Quy trình chăm lại. Khách mua đơn mới thì lịch tự tính lại.` : 'Mỗi khách có một việc gọi.'}</small></div><button type="button" class="nut chinh" data-chia>${icon('nguoi')}Chia ${fmt.so(r.so)} khách</button></div>`;

  /* ---------- Các đợt đã chia ---------- */
  const tienDo = (a, b, mau) => html`<span class="ck-td"><b class="so">${fmt.so(a)}</b><small class="so">${b ? fmt.pt(a, b) : ''}</small>${vach(a, b, mau)}</span>`;
  const tinhTrang = (d, con) => { const chua = con - d.da_goi; return !con ? html`<span class="mo">Đã thu hồi hết</span>` : !chua ? html`<span class="ck-tt la">${icon('xong')}Gọi xong</span>` : d.den < homNay() ? html`<span class="ck-tt do">${icon('canh')}Trễ, còn ${fmt.so(chua)}</span>` : html`<span class="ck-tt xanh">${icon('goi')}Còn ${fmt.so(chua)}</span>`; };
  const bangDot = ds => html`<div class="bang the ck-bang"><table><thead><tr><th>Đợt</th><th class="phai-chu">Khách</th><th>Đã gọi</th><th>Tình trạng</th><th>Đã mua lại</th><th class="phai-chu">Doanh số</th><th><span class="bc-an">Thao tác</span></th></tr></thead>
    <tbody>${ds.map(d => { const con = d.so - d.thu_hoi; return html`<tr><td class="dau-the"><b>Đợt ${d.id}</b><small>${fmt.gio(d.luc)}, ${d.nguoi_chia || 'Không rõ'}</small></td><td class="phai-chu so" data-nhan="Khách">${fmt.so(con)}${d.thu_hoi ? html`<small>Đã thu hồi ${fmt.so(d.thu_hoi)}</small>` : ''}</td>
      <td data-nhan="Đã gọi">${tienDo(d.da_goi, con, 'xanh')}</td><td data-nhan="Tình trạng" title="Gọi từ ${fmt.ngay(d.tu)} đến ${fmt.ngay(d.den)}">${tinhTrang(d, con)}</td><td data-nhan="Đã mua lại">${tienDo(d.da_mua, con, 'la')}</td><td class="phai-chu so" data-nhan="Doanh số">${fmt.tien(d.tien)}</td>
      <td class="phai-chu ca-dong">${con > 0 ? html`<button type="button" class="nut be" data-thu="${d.id}">Thu hồi</button>` : ''}</td></tr>`; })}</tbody></table></div>`;

  App.page('chia-khach', {
    thanhKhach: true, ten: 'Chia khách cũ', icon: 'nguoi', nhom: 'Chăm khách', quyen: ['khach_giao'],
    async render(el) {
      let d = await api.get('/api/chia_khach'), xem = null, gui = null, luot = 0;
      ve(el, html`<div class="dau"><div><h1>Chia khách cũ</h1><p>Khách chưa giao cho ai được chia cho sale, mỗi người mỗi ngày một số vừa sức.</p></div>${App.co('cd_gia') ? html`<a class="nut" href="#cai-dat?tab=quy-trinh">${icon('lap')}Quy trình chăm lại</a>` : ''}</div>
        <div data-canh></div><div data-mau></div><div data-xem aria-live="polite"></div><section class="khoi ck-dot"><h2>Các đợt đã chia</h2><div data-dot></div></section>`);
      const oMau = $('[data-mau]', el), oXem = $('[data-xem]', el);
      const veDot = () => { const h = $('[data-dot]', el); if (d.dot.length) App.chiaTrang(h, d.dot, bangDot); else ve(h, html`<p class="mo">Chưa chia đợt nào. Chia xong, tiến độ gọi và doanh số của từng đợt hiện ở đây.</p>`); };
      const doc = f => {
        const lay = t => $$(`[name=${t}]:checked`, f).map(i => i.value), so = t => Number($(`[name=${t}]`, f).value);
        return { nhom: lay('nhom'), hang: lay('hang'), nguoi: lay('nguoi').map(Number), moi_ngay: so('moi_ngay'), so_ngay: so('so_ngay'), tu: $('[name=tu]', f).value, ve_sale_cu: $('[name=ve_sale_cu]', f).checked, ca_chu_nhat: $('[name=ca_chu_nhat]', f).checked };
      };
      /* Ước tính trên máy: việc có sẵn dồn vào ngày đầu như máy chủ; lần nhắc sau của chính đợt này chưa tính nên số thật có thể thấp hơn */
      const tinh = () => {
        const f = $('form', oMau); if (!f) return;
        const b = doc(f), kep = (v, max) => Math.max(0, Math.min(max, Math.floor(v) || 0)), m = kep(b.moi_ngay, 100), n = kep(b.so_ngay, 30);
        const nguoi = d.nguoi.filter(u => b.nguoi.includes(u.id)), khach = d.nhom.filter(x => b.nhom.includes(x.khoa)).reduce((t, x) => t + (b.hang.length ? b.hang.reduce((s, h) => s + (x.hang?.[h] || 0), 0) : x.so), 0);
        const suc = n ? nguoi.reduce((t, u) => t + Math.max(0, m - u.viec) + m * (n - 1), 0) : 0, chia = Math.min(khach, suc, d.toi_da), con = khach - chia;
        d.nguoi.forEach(u => ve($(`[data-tai="${u.id}"]`, f), taiNguoi(u, m)));
        const ngayDoi = nguoi.length * m, tong = cong(d.nhom, 'so'), can = ngayDoi ? Math.ceil(tong / ngayDoi) : 0;
        ve($('[data-suc]', oMau), oSo({ ten: 'Đội nhận mỗi ngày', so: fmt.so(ngayDoi) + ' khách', phu: `${fmt.so(nguoi.length)} người, hôm nay còn ${fmt.so(nguoi.reduce((t, u) => t + Math.max(0, m - u.viec), 0))} chỗ`, icon: 'nguoi', mau: 'ngoc', giai: 'Số người đang chọn nhân với số khách mỗi người mỗi ngày' }));
        ve($('[data-het]', oMau), oSo({ ten: 'Gọi hết khách chờ', so: can ? `${fmt.so(can)} ngày` : '–', phu: can ? 'Ước tính theo sức đội đang chọn' : 'Chọn người nhận trước', icon: 'dong_ho', mau: 'vang' }));
        const thieu = !b.nhom.length ? 'Chọn ít nhất một nhóm khách' : !nguoi.length ? 'Chọn ít nhất một người nhận' : !m || !n ? 'Nhập số khách mỗi ngày và số ngày' : !khach ? 'Không có khách nào thuộc hạng đã chọn' : '';
        ve($('.ck-tin', f), thieu ? html`<b>${thieu}</b><small>Chưa giao gì cho ai cho tới khi bạn bấm Chia khách.</small>`
          : html`<b>Chia được <span class="so">${fmt.so(chia)}</span> khách${con ? html`, còn lại <span class="so">${fmt.so(con)}</span>` : ', hết nhóm đã chọn'}</b><small>Chọn ${fmt.so(khach)} khách, ${fmt.so(nguoi.length)} người, ${m} khách mỗi ngày, ${n} ngày. Ước tính, bấm Xem trước để có số đúng.</small>`);
        $('.ck-xem', f).disabled = !!thieu;
        $$('[data-tang]', f).forEach(x => { const i = $('input', x.parentElement), v = +i.value; x.disabled = +x.dataset.tang < 0 ? v <= 1 : v >= +i.max; });
        const ca = $('[data-ca-doi]', f); if (ca) ca.textContent = nguoi.length === d.nguoi.length ? 'Bỏ chọn cả đội' : 'Chọn cả đội';
      };
      const veHet = () => {
        const co = d.nhom.some(n => n.so);
        ve($('[data-canh]', el), d.chua_duyet_gia ? html`<div class="nhac vang ck-canh">${icon('canh')}<span>${fmt.so(d.chua_duyet_gia)} mã đang bán chưa duyệt giá. Duyệt giá trước khi cho sale gọi.</span>${App.duocVao('san-pham') ? html`<a class="nut be" href="#san-pham?loc=chua_duyet">${icon('hop')}Mở Sản phẩm</a>` : ''}</div>` : '');
        ve(oMau, !co ? hetKhach(d) : !d.nguoi.length ? html`${daiTong(d)}<section class="khoi">${trong('Chưa có ai nhận được khách', 'Thêm tài khoản sale hoặc CSKH ở Cài đặt trước.')}</section>` : mau(d));
        tinh(); veDot();
      };
      const lai = async () => { d = await api.get('/api/chia_khach'); xem = gui = null; luot++; ve(oXem, ''); veHet(); App.demViec(); };
      /* Đổi lựa chọn thì bản xem trước không còn đúng: bỏ đi, bắt xem lại */
      const doiChon = () => { luot++; tinh(); if (xem) { xem = gui = null; ve(oXem, html`<p class="nhac ck-canh">${icon('canh')}<span>Lựa chọn vừa đổi. Bấm Xem trước lại để thấy danh sách mới.</span></p>`); } };
      veHet();
      on(oMau, 'submit', 'form', (f, e) => {
        e.preventDefault();
        App.lam($('.ck-xem', f), async () => {
          const l = ++luot, b = doc(f), r = await api.post('/api/chia_khach/xem', b);
          if (l !== luot) return;
          gui = b; xem = r; ve(oXem, veXem(r)); oXem.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
      });
      on(oMau, 'change', 'input', doiChon);
      on(oMau, 'input', 'input[type=number]', doiChon);
      on(oMau, 'click', '[data-tang]', b => { const i = $('input', b.parentElement), k = +b.dataset.tang, v = Math.floor(+i.value) || 0; i.value = Math.max(1, Math.min(+i.max, k > 0 ? (Math.floor(v / k) + 1) * k : (Math.ceil(v / -k) - 1) * -k)); doiChon(); });
      on(oMau, 'click', '[data-ca-doi]', () => { const ds = $$('[name=nguoi]', oMau), het = ds.every(i => i.checked); ds.forEach(i => { i.checked = !het; }); doiChon(); });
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
