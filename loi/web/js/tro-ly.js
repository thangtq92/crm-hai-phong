'use strict';
/* Trợ lý cuộc gọi. Ba màn: chọn khách (không có khach), đang gọi (?khach=&viec=), đọc kịch bản (?xem=1 hoặc không có quyền ghi) */
(() => {
  const LOAI_GOI = ['goi', 'follow', 'cskh', 'khac'];
  const GOI_Y = {
    budget: ['Dưới 300.000đ', '300.000–600.000đ', '600.000đ–1 triệu', 'Trên 1 triệu'],
    remaining: ['Còn nhiều', 'Còn một nửa', 'Sắp hết', 'Đã hết'],
    consent_time: ['Buổi sáng', 'Buổi trưa', 'Buổi chiều', 'Buổi tối'],
  };
  const TEN = { wish: 'Mong muốn', current_product: 'Đang dùng sản phẩm gì', budget: 'Ngân sách', solution: 'Bộ đã tư vấn', concern: 'Băn khoăn', lost_reason: 'Lý do chưa mua',
    consent: 'Đồng ý được chăm sóc', consent_channel: 'Kênh khách muốn', consent_time: 'Giờ khách muốn', remaining: 'Lượng còn', runout: 'Dự kiến hết' };
  const tenO = k => TEN[k] || hoSo.o(k)?.nhan || hoSo.o(k)?.ten || k;
  /* Câu nào trong phần Khai thác thì cần ghi ô nào; kịch bản của dự án ghi rõ hơn bằng mục "o" của từng câu */
  const O_THEO_CAU = { 'Sản phẩm hiện tại': ['current_product', 'concern'], 'Tiêu chí, ngân sách': ['budget', 'wish'], 'Tóm tắt nhu cầu': ['current_product', 'wish'] };
  /* Kịch bản có thể thiếu mục */
  const KB = { buoc: [], nhanh: {}, tu_choi: [], chot: [], follow: [], cskh: [], san_pham: [], thuong_hieu: [], quy_tac: {}, khong_noi: {}, tai_lieu: {}, role_play: {} };
  /* Gợi ý theo hành vi mua (crm/khach_vang.py) thì bắt đầu nói từ bước nào; nhóm không có ở đây mở hồ sơ để xem đơn */
  const BUOC_GOI_Y = { de_so: 'khai-thac', huy: 'khai-thac', hoi_tham: 'moc', moi_them: 'giai-phap', lau: 'moc' };
  const TOI_DA_GIA = 40; // số mã hiện trong bảng giá
  const khongDau = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase();
  const chu = v => Array.isArray(v) ? v.join('\n') : String(v || '');
  const thuong = x => x && x[0].toLowerCase() + x.slice(1);
  const hepNgang = () => matchMedia('(max-width: 860px)').matches, veDau = () => App.diToi(App.duocVao('viec') ? 'viec' : 'tro-ly');

  /* Chữ chưa lưu của từng khách. Giữ ngoài màn hình để vẽ lại, mất mạng hay phải đăng nhập lại cũng không mất.
     goc: giá trị lúc mở phiếu của ô đang sửa; lech: người khác vừa sửa cùng ô; het: khách đã giao người khác; mat: chữ của mình bị bản mới thay */
  const kho = new Map();
  const layKho = c => {
    const k = App.me.id + ':' + c;
    if (!kho.has(k)) kho.set(k, { id: c, nhap: {}, goc: {}, mat: [], cho: Promise.resolve(true), bao: null });
    return kho.get(k);
  };
  const conNhap = k => Object.keys(k.nhap).length > 0;
  /* Gửi lần lượt; trả true khi không còn gì chưa lưu */
  const luu = k => k.cho = k.cho.then(async () => {
    if (k.het) return false;
    const gui = { ...k.nhap };
    if (!Object.keys(gui).length) return true;
    k.bao?.('dang');
    try {
      const goc = { ...k.goc };
      await api.post('/api/khach/luu', { id: k.id, ...gui, goc });
      for (const t in gui) if (k.nhap[t] === gui[t]) { delete k.nhap[t]; delete k.goc[t]; } else k.goc[t] = gui[t];
      k.lech = false;
      k.bao?.('xong', '', gui);
      return !conNhap(k);
    } catch (e) {
      k.lech = e.ma === 409;
      if (e.ma === 404) { k.het = true; k.nhap = {}; k.goc = {}; }
      if (k.bao) k.bao('loi', e.message); else App.toast('Phiếu ghi nhanh chưa lưu được: ' + e.message, 'loi');
      return false;
    }
  });
  /* Vừa tải hồ sơ mới: ô nào người khác đã đổi thì lấy bản mới, giữ lại chữ của mình để xem */
  const chuan = v => JSON.stringify(typeof v === 'string' ? v.trim() : v ?? '');
  const doiChieu = (k, kh) => {
    k.het = k.lech = false;
    for (const t in k.nhap) if (chuan(kh[t]) !== chuan(k.goc[t])) {
      if (chuan(kh[t]) !== chuan(k.nhap[t])) k.mat.push([t, k.nhap[t]]);
      delete k.nhap[t]; delete k.goc[t];
    }
  };
  addEventListener('hashchange', () => { if (App.me) for (const [ten, k] of kho) if (ten.startsWith(App.me.id + ':') && conNhap(k) && !k.lech) luu(k); });
  addEventListener('beforeunload', e => { if ([...kho.values()].some(conNhap)) e.preventDefault(); });

  /* Bước, câu, nhánh nhu cầu, câu đã tick của cuộc gọi đang mở; vẽ lại màn vẫn đứng đúng chỗ */
  let phien = { khoa: '' };
  const layHang = q => api.get('/api/viec/hom_nay', { goi: 1, ...q });

  App.page('tro-ly', {
    ten: 'Trợ lý cuộc gọi', icon: 'goi',
    async render(el, q) {
      const id = Number(q.khach) || 0, ghi = App.co('ghi');
      if (!id) return ghi && !q.xem ? veChonKhach(el, q) : veGoi(el, null, null, ghi);
      const k = layKho(id);
      await k.cho;
      let d;
      try { d = await api.get('/api/khach/xem', { id }); }
      catch (e) {
        if (e.ma === 404) Object.assign(k, { het: true, nhap: {}, goc: {} });
        ve(el, trong('Chưa mở được khách này', e.message, html`<button type="button" class="nut" data-khac>${ghi ? 'Chọn khách khác' : 'Đọc kịch bản'}</button>`));
        on(el, 'click', '[data-khac]', () => App.diToi('tro-ly'));
        return;
      }
      doiChieu(k, d.khach);
      veGoi(el, d, q.viec ? Number(q.viec) : null, ghi);
    },
  });

  const hanViec = v => html`<span class="${v.due < homNay() ? 'qua-han' : 'mo'}">${v.gio && v.due === homNay() ? 'Hẹn ' + v.gio : hanChu(v.due)}</span>`;
  const goiAi = v => ({ ten: v.name, id: v.customer_id || v.id, viec: v.customer_id && v.id, dnc: v.dnc });
  const moKhachGoi = b => App.diToi('tro-ly', b.dataset.viec ? { khach: b.dataset.mo, viec: b.dataset.viec } : { khach: b.dataset.mo });

  /* ================= Chọn khách ================= */
  async function veChonKhach(el, q) {
    const het = App.co('xem_het'), trang = Number(q.trang) || 1, moi = soDong(), owner = het ? q.owner || '' : '', loc = ['qua_han', 'hom_nay', 'hen_sau'].includes(q.loc) ? q.loc : '';
    const d = await layHang({ owner, loc, trang, moi_trang: moi }), tongLoc = d.tong_loc ?? d.tong;
    if (!d.ds.length && tongLoc && trang > 1) return veChonKhach(el, { ...q, trang: Math.ceil(tongLoc / moi) });
    const dau = trang === 1 ? d.ds[0] : null, di = x => App.diToi('tro-ly', Object.fromEntries(Object.entries({ owner, loc, trang, ...x }).filter(([n, v]) => v && !(n === 'trang' && +v === 1))));
    const bang = (ds, chan) => html`<div class="bang the tro-ly-bang">${chan}<table><thead><tr><th>Khách</th><th>Việc</th><th>Hạn</th><th>Trạng thái</th>${het && !owner ? html`<th>Phụ trách</th>` : ''}<th></th></tr></thead><tbody>
      ${ds.map(v => html`<tr data-id="${v.customer_id || v.id}"><td class="dau-the"><div class="co-dd">${ddKhach(v)}<div>${tenGoi(html`<b>${v.name}</b>`, v.phone, goiAi(v))}<small class="so">${soMang(v.phone, goiAi(v))}</small></div></div></td>
        <td class="ca-dong ${v.title ? '' : 'mo'}">${v.title || v.next_title || 'Chưa có lịch'}</td><td class="goc-the">${v.due ? hanViec(v) : v.next_due ? hanViec({ due: v.next_due }) : ''}</td><td class="bo-dd">${nhanTT(v.c_status || v.status)}</td>${het && !owner ? html`<td class="bo-dd">${v.owner_id ? html`<div class="co-dd">${ddNV(v.owner_id)}<span>${v.owner_name}</span></div>` : v.owner_name || 'Chưa giao'}</td>` : ''}
        <td class="phai-chu bo-dd"><button type="button" class="nut be" data-mo="${v.customer_id || v.id}" data-viec="${v.customer_id ? v.id : ''}">${icon('goi')}Gọi</button></td></tr>`)}</tbody></table></div>`;

    const ca = d.tong + d.xong, nutTrong = [['viec', 'Xem việc hôm nay', 'viec'], ['khach', 'Chọn từ danh sách khách', 'khach']].filter(x => App.duocVao(x[0]));
    ve(el, html`<div class="dau"><h1>Trợ lý cuộc gọi</h1>
        <button type="button" class="nut" data-xem>Đọc kịch bản</button></div>
      ${d.tong && 'hom_nay' in d ? Tam.nhom({ thuoc: 'data-muc-goi', dang: loc, nhan: 'Khách cần gọi theo hạn', ds: [{ khoa: '', ten: 'Cần gọi', so: d.tong, icon: 'goi', mau: 'xanh', phu: 'Quá hạn xếp trước' }, { khoa: 'qua_han', ten: 'Quá hạn', so: d.qua_han, icon: 'canh', mau: d.qua_han ? 'do' : 'xam', phu: d.qua_han ? 'Gọi trước' : 'Không trễ ai' },
        { khoa: 'hom_nay', ten: 'Hôm nay', so: d.hom_nay, icon: 'lich', mau: 'la', phu: 'Gọi được ngay' }, { khoa: 'hen_sau', ten: 'Hẹn giờ', so: d.hen_sau, icon: 'dong_ho', mau: 'tim', phu: 'Chưa tới giờ khách hẹn' }] }) : ''}
      ${dau ? html`<section class="tm-the tm-tien tro-ly-ke"><div class="tro-ly-ke-ai">${ddKhach(dau, 'to')}<div><small>${dau.sau ? 'Hẹn sớm nhất' : 'Gọi tiếp theo'}</small>${tenGoi(html`<h2><button type="button" data-ho-so="${dau.customer_id}" title="Mở hồ sơ">${dau.xung_ho} ${dau.name}</button></h2>`, dau.phone, goiAi(dau))}
          <p><b>${dau.title}</b>, ${hanViec(dau)}</p><p class="mo"><span class="so">${soMang(dau.phone, goiAi(dau))}</span>${dau.wish ? `, mong muốn ${thuong(dau.wish)}` : ''}</p></div></div>
        <button type="button" class="nut chinh" data-mo="${dau.customer_id}" data-viec="${dau.id}">${icon('goi')}Bắt đầu gọi</button>
        <div class="tro-ly-tien"><span class="so">Đã gọi ${fmt.so(d.xong)}/${fmt.so(ca)}</span>${BD.vach(d.xong, ca, 'var(--vang-hp-771)')}<span class="so">Còn ${fmt.so(d.tong)} khách</span></div></section>` : ''}
      <div class="loc tro-ly-loc"><input type="search" data-tim-khach placeholder="Tìm tên hoặc số" aria-label="Tìm khách khác để gọi" autocomplete="off">
        ${het ? chon('owner', dsSale(owner), maSale(owner), { rong: 'Tất cả nhân viên', nhan: 'Lọc theo nhân viên' }) : ''}</div>
      <div data-kq hidden></div><div data-hang class="${dau ? 'co-ke' : ''}">${d.ds.length ? bang(d.ds, phanTrang({ tong: tongLoc, trang, moi }))
        : loc && d.tong ? html`<div class="khoi">${trong('Không có khách nào ở mục này', '', html`<button type="button" class="nut" data-muc-goi="">Xem ${fmt.so(d.tong)} khách cần gọi</button>`)}</div>`
        : html`<div class="khoi">${trong(d.xong ? 'Đã gọi hết khách cần gọi hôm nay' : 'Hôm nay chưa có khách nào cần gọi', 'Gõ tên hoặc số ở ô phía trên để gọi thêm.', nutTrong.length ? html`<div class="nhom-nut tro-ly-trong">${nutTrong.map(([m, ten, ic]) => html`<button type="button" class="nut" data-sang="${m}">${icon(ic)}${ten}</button>`)}</div>` : '')}</div>`}</div>`);

    const viecCua = new Map(d.ds.map(v => [String(v.customer_id), v.id]));
    on(el, 'click', '[data-xem]', () => App.diToi('tro-ly', { xem: 1 }));
    on(el, 'click', '[data-muc-goi]', b => di({ loc: b.dataset.mucGoi, trang: 1 }));
    on(el, 'click', '[data-mo]', moKhachGoi);
    on(el, 'click', '[data-ho-so]', b => App.moKhach(b.dataset.hoSo));
    on(el, 'click', '[data-sang]', b => App.diToi(b.dataset.sang));
    on(el, 'click', 'tr[data-id]', (tr, e) => { if (!e.target.closest('button,a')) { const v = tr.closest('[data-hang]') && viecCua.get(tr.dataset.id); App.diToi('tro-ly', v ? { khach: tr.dataset.id, viec: v } : { khach: tr.dataset.id }); } });
    on(el, 'click', '[data-hang] .phan-trang [data-trang]', b => di({ trang: b.dataset.trang }));
    on(el, 'change', '[data-hang] .phan-trang [name=moi]', () => di({ trang: 1 }));
    on(el, 'change', '[name=owner]', s => di({ owner: s.value, trang: 1 }));
    const tim = $('[data-tim-khach]', el), kq = $('[data-kq]', el), hang = $('[data-hang]', el);
    const timKhach = async (tr = 1) => {
      const s = tim.value.trim();
      if (s.length < 2) { kq.hidden = true; hang.hidden = false; return; }
      try {
        const mk = soDong(), r = await api.get('/api/khach', { q: s, owner, trang: tr, moi_trang: mk });
        if (tim.value.trim() !== s) return;
        const ds = r.ds.filter(x => !x.dnc);
        ve(kq, ds.length ? bang(ds, phanTrang({ tong: r.tong, trang: tr, moi: mk })) : html`<div class="khoi">${trong(r.ds.length ? 'Khách này đã từ chối liên hệ' : 'Không có khách nào khớp', r.ds.length ? '' : 'Thử gõ vài số cuối điện thoại.')}</div>`);
      } catch (e) { ve(kq, html`<p class="qua-han">${e.message}</p>`); }
      kq.hidden = false; hang.hidden = true;
    };
    tim.addEventListener('input', tre(() => timKhach()));
    on(kq, 'click', '[data-trang]', b => timKhach(+b.dataset.trang));
    on(kq, 'change', '[name=moi]', () => timKhach());
    tim.addEventListener('keydown', e => { if (e.key === 'Enter' && !kq.hidden) $('[data-mo]', kq)?.click(); });
  }

  /* ================= Đang gọi, hoặc chỉ đọc kịch bản ================= */
  function veGoi(el, d, viecId, ghi) {
    const kb = { ...KB, ...App.meta.kich_ban }, da = App.meta.du_an, st = App.meta.settings, c = d ? d.khach : {}, coKhach = !!d, khoa = coKhach && !!c.dnc, sua = coKhach && ghi && !khoa;
    const k = coKhach ? layKho(c.id) : null;
    if (khoa || (k && !ghi)) Object.assign(k, { nhap: {}, goc: {}, mat: [] }); else if (k) Object.assign(c, k.nhap);
    /* Ô chia nhóm khách quyết định bước "nhánh" (kich_ban.nhanh); dg = luật tạm dừng bán của dự án */
    const dg = da.tam_dung || {}, oN = hoSo.oNhom(), dsNhanh = oN?.lua_chon && Object.keys(kb.nhanh).length ? hoSo.luaChon(oN) : [], tenN = da.nhom_khach?.ten || oN?.ten;
    const dangCo = () => hoSo.chon(c, oN), GAP = dg.khi?.[oN?.khoa] || [];
    const RIENG = hoSo.hien().filter(t => t.goi !== false && !t.cung), DAU = (nh => RIENG.filter(t => t.nhom === nh).map(t => t.khoa))((oN || RIENG[0])?.nhom), SAU = RIENG.map(t => t.khoa).filter(x => !DAU.includes(x));
    let chanBan = d?.chan_ban || [], ke = null, tongHang = null;
    let mayDung = d?.tam_dung_ban || null; // dự án không khai "tam_dung" thì theo máy chủ
    const dungBan = () => da.tam_dung ? hoSo.tamDung(c) : !!mayDung;

    const viecTim = viecId && d ? d.viec.find(v => v.id === viecId) : null;
    /* Mở thẳng từ khách: lấy việc đến hạn để ghi kết quả xong là việc cũng xong */
    const viec = viecId ? viecTim : (d?.viec || []).find(v => v.status === 'cho' && LOAI_GOI.includes(v.kind) && v.due <= homNay());
    const viecGhi = viec && viec.status === 'cho' && LOAI_GOI.includes(viec.kind) ? viec : null;
    /* Khách đã mua thì ghi phiếu và nhắn theo hướng chăm sóc, mua lại */
    const daMua = viec?.kind === 'cskh' || d?.mua?.so_lan > 0, coMoc = daMua || viec?.kind === 'follow';

    /* [mã, tên, tên ngắn trên điện thoại] */
    const BUOC = [
      ['mo-dau', 'Mở đầu'], ...(coMoc ? [['moc', ['follow', 'cskh'].includes(viec?.kind) ? 'Lời nhắn' : 'Mua lại']] : []),
      ['khai-thac', 'Khai thác'], ...(dsNhanh.length ? [['nhanh', tenN, da.nhom_khach.ngan]] : []), ['giai-phap', 'Giải pháp'], ['chot', 'Chốt đơn', 'Chốt'],
      ...(sua ? [['ket-qua', 'Kết quả']] : []),
    ];
    const nhanhDau = () => dangCo().find(m => GAP.includes(m)) || dangCo()[0] || (sua ? '' : dsNhanh[0]?.[0] || '');
    const khoaPhien = App.me.id + ':' + (c.id || 0) + ':' + (viec?.id || 0);
    if (phien.khoa !== khoaPhien) phien = { khoa: khoaPhien, tab: coMoc && d?.goi_y?.nhom !== 'su_co' ? 'moc' : 'mo-dau', cau: 0, re: '', nhanh: nhanhDau(), tick: new Set(), qua: new Set() };
    const p = phien;
    if (!p.nhanh) p.nhanh = nhanhDau();
    if (!BUOC.some(b => b[0] === p.tab)) Object.assign(p, { tab: BUOC[0][0], cau: 0, re: '' });

    /* ---------- Kịch bản ---------- */
    const dien = s => App.dienLoi(s, c);
    /* Chỗ còn [ngoặc vuông] là phần sale phải tự điền khi nói */
    const chuDien = s => dien(s).split(/(\[[^\]]+\])/).map((x, i) => i % 2 ? html`<mark>${x}</mark>` : x);
    const noi = (s, co = '') => html`<div class="tro-ly-noi ${co}"><p class="xuong" data-mau="${chu(s)}">${chuDien(chu(s))}</p>
      <button type="button" class="nut-icon" data-chep title="Chép lời thoại" aria-label="Chép lời thoại">${icon('chep')}</button></div>`;
    const coChu = s => { const n = dien(chu(s)).length; return n < 150 ? 'to' : n < 380 ? 'vua' : 'dai'; };
    /* Đang tạm dừng bán thì bỏ các câu chào bán (ban) */
    const boc = ds => dungBan() ? ds.filter(x => !x.ban) : ds;
    const buoc = so => boc(kb.buoc).filter(b => String(b.buoc).trim().startsWith(so)).map(b => ({ ten: b.tinh_huong, loi: b.loi, sau: b.thao_tac }));
    const kham = () => dungBan() ? [{ ten: dg.cau || 'Tạm dừng bán', loi: kb.nhanh[dangCo().find(m => GAP.includes(m) && kb.nhanh[m])]?.loi || kb.khuyen_kham || '', sau: dg.sau || mayDung?.ly_do || '' }] : [];
    const nguyenTac = m => kb.quy_tac[m] && html`<details class="tro-ly-nt"><summary>Nguyên tắc</summary><p>${kb.quy_tac[m]}</p></details>`;
    const ntMo = m => kb.quy_tac[m] ? html`<p class="tro-ly-nt-mo">${kb.quy_tac[m]}</p>` : '';
    const khongNoi = m => kb.khong_noi[m]?.length ? html`<p class="tro-ly-khong"><b>Không nói</b>${kb.khong_noi[m].join(' · ')}</p>` : '';
    const bangGia = () => {
      const sp = App.meta.san_pham, so = g => g == null ? html`<span class="mo">Chờ duyệt</span>` : fmt.tien(g), dong = (ten, g, s) => html`<tr><td>${s ? html`<div class="co-dd">${anhSP(s, 'be')}<span>${ten}</span></div>` : ten}</td><td class="so phai-chu">${so(g)}</td></tr>`;
      if (!sp.length) return html`<p class="mo">Chưa có sản phẩm nào trong danh mục.</p>`;
      return html`<table class="tro-ly-gia"><thead><tr><th>Sản phẩm</th><th class="phai-chu">Giá niêm yết</th></tr></thead><tbody>
        ${sp.slice(0, TOI_DA_GIA).map(s => dong(s.ten, App.giaSP(s.ma), s))}${da.combo.map(b => dong(b.ten, App.giaCombo(b)))}</tbody></table>${sp.length > TOI_DA_GIA ? html`<p class="mo">Còn ${fmt.so(sp.length - TOI_DA_GIA)} mã nữa, tìm khi lên đơn.</p>` : ''}`;
    };
    const nhacGia = than => /\[giá chờ duyệt\]|>Chờ duyệt</.test(String(than)) ? html`<p class="nhac vang">${icon('canh')}<span>Có giá chưa được quản lý duyệt. Hỏi lại trước khi báo khách.</span></p>` : '';
    const doiMoc = t => ({ ten: t.ten, loi: t.loi, truoc: t.muc_tieu, sau: t.ghi ? 'Cần ghi lại: ' + t.ghi : '', noi_bo: t.noi_bo });

    /* Mỗi bước: chinh = các câu nói lần lượt, re = câu dùng khi khách nói khác đi, cuoi = phần nhắc cho sale */
    const CAU = {
      moc: () => {
        const loai = daMua ? 'cskh' : 'follow', moc = viec?.kind === loai ? viec.milestone : null;
        const dung = kb[loai].filter(t => moc != null && t.moc === moc), chung = boc(kb[loai].filter(t => t.moc == null && !t.noi_bo)).map(doiMoc);
        const chinh = [...kham(), ...boc(dung).map(doiMoc)], them = dung.length && !daMua ? [] : chung;
        return { chinh: chinh.length ? chinh : them.slice(0, 1), re: chinh.length ? them : them.slice(1), cuoi: nguyenTac(loai) };
      },
      'mo-dau': () => { const ds = buoc('1'), re = x => x.ten.startsWith('Khách '); return { chinh: [...kham(), ...ds.filter(x => !re(x))], re: ds.filter(re), cuoi: nguyenTac('telesale') }; },
      'khai-thac': () => ({ chinh: buoc('2'), re: [] }),
      nhanh: () => {
        const n = kb.nhanh[p.nhanh];
        if (!n) return { chinh: [{ ten: 'Câu hỏi cho khách', chua: true }], re: [] };
        return { chinh: [{ ten: 'Câu hỏi cho khách', hoi: n.hoi || [] }, ...(dungBan() ? kham() : [{ ten: 'Tư vấn', loi: n.loi, huong: n.giai_phap }])], re: [], cuoi: nguyenTac('nhanh') };
      },
      'giai-phap': () => ({ chinh: dungBan() ? kham() : buoc('3'), re: [], cuoi: khongNoi('giai_phap') }),
      chot: () => {
        const ds = kb.chot.map(t => ({ ten: t.ten, loi: t.loi, truoc: t.khi, sau: t.dat })), re = x => x.ten.startsWith('Chốt ');
        return { chinh: dungBan() ? kham() : [...buoc('4'), ...ds.filter(x => !re(x))], re: dungBan() ? [] : ds.filter(re), cuoi: html`${khongNoi('chot')}${nguyenTac('chot')}` };
      },
      'ket-qua': () => ({ chinh: [{ ten: 'Ghi kết quả' }], re: [] }),
    };
    const chonNhanh = () => html`<div class="tro-ly-chip" role="group" aria-label="${tenN}">${dsNhanh.filter(([m]) => !sua || !dangCo().length || dangCo().includes(m) || m === p.nhanh).map(([m, ten]) => html`<button type="button" data-nhanh="${m}" aria-pressed="${String(m === p.nhanh)}">${ten}</button>`)}</div>`;
    const canhBao = () => {
      const n = p.tab === 'nhanh' && kb.nhanh[p.nhanh], gap = GAP.includes(p.nhanh), nhac = (a, b) => html`<div class="nhac do" role="alert">${icon('canh')}<div><b>${a}</b> ${b}</div></div>`;
      return html`${p.tab !== 'nhanh' ? '' : dungBan() ? nhac(dg.canh || 'Đang tạm dừng bán cho khách này.', dg.canh_dan || mayDung?.ly_do) : n && gap ? nhac(dg.canh_nhanh || dg.canh || 'Chưa chốt đơn.', c[dg.tru] ? dg.canh_da_on : '') : ''}
        ${n?.an_toan ? html`<div class="nhac ${gap ? 'do' : 'vang'}">${icon('canh')}<div><b>Lưu ý an toàn:</b> ${chu(n.an_toan)}</div></div>` : ''}`;
    };

    /* ---------- Ô ghi câu trả lời ---------- */
    const goiY = { ...GOI_Y, ...Object.fromEntries(RIENG.map(t => [t.khoa, t.goi_y])), solution: [...da.combo, ...App.meta.san_pham].slice(0, 8).map(b => b.ten) };
    const oChu = ten => html`<div class="tro-ly-f"><label><span>${tenO(ten)}</span>${ten === 'concern' || hoSo.o(ten)?.kieu === 'dai' ? html`<textarea name="${ten}" rows="2" maxlength="2000">${c[ten] || ''}</textarea>` : html`<input name="${ten}" value="${c[ten] || ''}" maxlength="${['wish', 'solution'].includes(ten) ? 2000 : 300}" autocomplete="off">`}</label>
      ${goiY[ten] ? html`<div class="tro-ly-chip">${goiY[ten].map(x => html`<button type="button" data-dien="${ten}" data-gt="${x}" aria-pressed="${String(c[ten] === x)}">${x}</button>`)}</div>` : ''}</div>`;
    const lyDo = App.meta.ly_do.includes(c.lost_reason) || !c.lost_reason ? App.meta.ly_do : [c.lost_reason, ...App.meta.ly_do];
    const kenh = c.consent_channel && !App.meta.kenh.includes(c.consent_channel) ? [c.consent_channel, ...App.meta.kenh] : App.meta.kenh;
    /* Ô riêng của dự án, vẽ theo kiểu. Ô kèm (cung) nằm ngay dưới; ô xác nhận "đã ổn" chỉ sửa trong hồ sơ */
    const oKem = t => hoSo.kem(t.khoa).filter(x => x.khoa !== dg.tru && x.kieu === 'co').map(x => html`<label class="kiem tro-ly-kem"><input type="checkbox" name="${x.khoa}" ${c[x.khoa] ? 'checked' : ''}><span>${x.nhan || x.ten} ${x.giai ? html`<small class="mo">${x.giai}…</small>` : ''}</span></label>`);
    const veRieng = t => {
      const ten = tenO(t.khoa), v = c[t.khoa], lc = t.kieu === 'chon' && v && !t.lua_chon.includes(v) ? [v, ...t.lua_chon] : t.lua_chon;
      if (t.kieu === 'nhieu') return html`<div class="tro-ly-f" role="group" aria-label="${ten}"><span class="tro-ly-nhan">${ten}</span><div class="tro-ly-nhieu">${hoSo.luaChon(t).map(([m, x]) => html`<label class="the-chon"><input type="checkbox" name="${t.khoa}" data-ds value="${m}" ${v?.includes(m) ? 'checked' : ''}>${x}</label>`)}</div>${oKem(t)}</div>`;
      return html`${t.kieu === 'chon' ? o(ten, chon(t.khoa, lc, v, { rong: 'Chưa có' })) : t.kieu === 'ngay' ? o(ten, oNgay(t.khoa, v)) : t.kieu === 'co' ? html`<label class="cong-tac"><span>${ten}</span><input type="checkbox" role="switch" name="${t.khoa}" ${v ? 'checked' : ''}></label>`
        : t.kieu === 'so' ? o(ten, html`<input type="number" step="1" name="${t.khoa}" value="${v || ''}" autocomplete="off">`) : oChu(t.khoa)}${oKem(t)}`;
    };
    const veO1 = ten => ({
      lost_reason: () => o(TEN.lost_reason, chon('lost_reason', lyDo, c.lost_reason, { rong: 'Chưa có' })),
      runout: () => o(TEN.runout, oNgay('runout', c.runout), { goi: 'Tự nhắc hỏi khách trước 7 ngày' }),
      consent: () => html`${o(TEN.consent, chon('consent', ['Chưa hỏi', 'Đồng ý', 'Từ chối'], c.consent))}
        <div class="tro-ly-kenh" data-kenh ${c.consent === 'Đồng ý' ? '' : 'hidden'}>${o(TEN.consent_channel, chon('consent_channel', kenh, c.consent_channel, { rong: 'Chưa rõ' }))}${oChu('consent_time')}</div>`,
    }[ten] || (() => hoSo.o(ten) ? veRieng(hoSo.o(ten)) : oChu(ten)))();
    const O_CAN = daMua ? ['remaining', 'runout', 'concern', ...(oN ? [oN.khoa] : []), 'consent'] : [...DAU, 'wish', 'current_product', ...SAU, 'budget', 'solution', 'concern', 'lost_reason', 'consent'];
    const O_HET = [...new Set([...O_CAN, ...DAU, ...SAU, 'wish', 'current_product', 'budget', 'solution', 'concern', ...(daMua ? [] : ['lost_reason']), 'consent'])];
    const oCau = ten => { const ds = kb.buoc.find(b => b.o && b.tinh_huong === ten)?.o?.filter(x => TEN[x] || RIENG.some(t => t.khoa === x)); return ds?.length ? ds : O_THEO_CAU[ten]; };
    const oCuaBuoc = ten => ({ moc: daMua ? ['remaining', 'runout', 'concern'] : ['concern', 'lost_reason', 'consent'], 'mo-dau': ['consent'], nhanh: DAU,
      'giai-phap': ['solution', 'concern'], chot: ['solution', 'concern', 'lost_reason'], 'ket-qua': daMua ? ['consent', 'concern'] : ['consent', 'lost_reason'],
      'khai-thac': [...new Set([...(oCau(ten) || (DAU.length ? DAU : ['wish'])), ...(ten === 'Tóm tắt nhu cầu' && oN && !dangCo().length ? [oN.khoa] : [])])] })[p.tab];
    const chuO = ten => hoSo.o(ten) ? hoSo.chu(hoSo.o(ten), c[ten]) : ten === 'runout' ? fmt.ngay(c.runout) : ten === 'consent' ? (c.consent === 'Chưa hỏi' ? '' : c.consent === 'Đồng ý' ? lienHe() : c.consent) : c[ten] || '';
    const lienHe = () => c.consent !== 'Đồng ý' ? 'Chưa xin phép chăm sóc' : [c.consent_channel, c.consent_channel ? thuong(c.consent_time) : c.consent_time].filter(Boolean).join(', ') || 'Đã đồng ý, chưa hỏi kênh và giờ';
    /* Ghi chú gần nhất; nội dung cuộc gọi có "[tên việc] " ở đầu thì bỏ */
    const lanTruoc = (() => {
      for (const a of d?.lich_su || []) if (['lien_he', 'ghi_chu'].includes(a.type)) {
        const t = String(a.content || '').replace(/^\[[^\]]*\]\s*/, '');
        if (t) return fmt.ngayNgan(a.created) + ': ' + t;
      }
      return c.note || '';
    })();
    const noiChan = () => chanBan.length ? html`<div class="nhac do">${icon('canh')}<div><b>Chưa được chốt đơn</b>${chanBan.map(x => html`<br>${x}`)}</div></div>` : '';

    /* ---------- Khung ---------- */
    const goiC = { ten: c.name, dnc: c.dnc }; /* màn này tự có ô ghi kết quả nên không mở thêm hộp ghi */
    const dauKhach = () => html`<header class="tro-ly-khach"><div class="tro-ly-ai">${ddKhach(c)}<div><div class="tro-ly-ten">${tenGoi(html`<button type="button" data-ho-so title="Mở hồ sơ">${c.xung_ho} ${c.name}</button>`, c.phone, sua && goiC)}${nhanTT(c.status)}</div><span class="tro-ly-sdt-dt so">${soMang(c.phone, sua && goiC)}</span>
        <p class="tro-ly-viec">${viecTim === undefined && viecId ? 'Việc này đã xong hoặc đã hủy.' : viec ? html`${viec.title} · ${viec.status === 'tam_dung' ? 'Tạm dừng' : hanViec(viec)}` : khoa ? '' : 'Gọi ngoài lịch'}</p></div></div>
      ${khoa ? '' : html`<dl class="tro-ly-nho">${lanTruoc ? html`<div><dt>Lần trước</dt><dd title="${lanTruoc}">${lanTruoc}</dd></div>` : ''}<div data-o-lh class="${c.consent === 'Đồng ý' ? '' : 'chua'}"><dt>Liên hệ</dt><dd data-lien-he>${lienHe()}</dd></div></dl>`}
      <div class="tro-ly-goi"><span class="tro-ly-sdt so">${soMang(c.phone, sua && goiC)}</span>
        ${ghi ? html`<button type="button" class="nut tro-ly-nut-hang" data-mo-hang aria-label="Danh sách chờ gọi">${icon('viec')}<span>Chờ gọi</span><b class="so" data-so-hang></b></button>` : ''}
        ${khoa ? '' : html`<button type="button" class="nut-icon" data-them aria-label="Thao tác khác">${icon('ba_cham')}</button>`}</div></header>`;
    const gy = d?.goi_y?.nhom === 'dang' ? null : d?.goi_y, buocGy = gy && (BUOC_GOI_Y[gy.nhom] ? BUOC.find(b => b[0] === BUOC_GOI_Y[gy.nhom]) || BUOC[0] : null);
    const veGy = () => gy ? html`<button type="button" class="tro-ly-gy ${gy.gap ? 'gap' : ''}" ${buocGy ? html`data-gy="${buocGy[0]}"` : html`data-ho-so`}><span><b>${gy.ten}.</b> ${gy.lam}${gy.moi.length ? ` Mời thêm: ${gy.moi.map(x => x[1]).join(', ')}.` : ''}</span><em>${buocGy ? buocGy[2] || buocGy[1] : gy.nhom === 'su_co' ? 'Xem sự cố' : 'Xem đơn'}${icon('phai')}</em></button>` : '';
    const dauDoc = () => html`<div class="dau"><div><h1>Kịch bản cuộc gọi</h1></div>${ghi ? html`<button type="button" class="nut" data-khac>${icon('trai')}Danh sách chờ gọi</button>` : ''}</div>`;

    ve(el, html`<div class="tro-ly-man ${coKhach ? '' : 'doc'}">${coKhach ? dauKhach() : dauDoc()}
      ${khoa ? html`<div class="khoi">${trong('Khách đã từ chối liên hệ', 'Không gọi, không nhắn tin cho khách này. Nếu khách chủ động liên hệ lại, nhờ quản lý mở lại trong hồ sơ.', ghi ? html`<button type="button" class="nut" data-khac>Chọn khách khác</button>` : '')}</div>` : html`
      ${veGy()}<nav class="tro-ly-buoc" aria-label="Các bước cuộc gọi">${BUOC.map(([m, ten, ngan], i) => html`<button type="button" data-tab="${m}"><i>${i + 1}</i><span>${ngan ? html`<b class="dai">${ten}</b><b class="ngan">${ngan}</b>` : ten}</span></button>`)}</nav>
      <div class="tro-ly-cot"><aside class="tro-ly-hang" data-hang aria-label="Danh sách chờ gọi" hidden></aside>
        <section class="tro-ly-kb" data-kb><div class="tro-ly-cac-cau" data-cac-cau role="group" aria-label="Các câu trong bước này"></div><div class="tro-ly-than" data-than></div>
          <footer class="tro-ly-nut"><button type="button" class="nut tro-ly-lui" data-lui aria-label="Lùi một câu">${icon('trai')}</button>
            ${sua ? html`<button class="nut tro-ly-goi-dd" ${nutBamGoi(c.phone, goiC)}>${icon('goi')}Gọi</button>` : ''}
            <button type="button" class="nut" data-tu-choi>${icon('chat')}<span class="dai">Khách từ chối</span><span class="ngan">Từ chối</span></button>
            <button type="button" class="nut tro-ly-tra" data-tra>${icon('tim')}Giá, sản phẩm</button>
            <button type="button" class="nut chinh" data-tiep></button></footer></section>
        <aside class="tro-ly-phieu" data-phieu aria-label="${sua ? 'Ghi câu trả lời' : 'Câu khách hay từ chối'}"></aside></div>`}</div>`);

    on(el, 'click', '[data-khac]', () => App.diToi('tro-ly'));
    on(el, 'click', '[data-ho-so]', () => App.moKhach(c.id));
    if (ghi && coKhach) ganHang();
    if (khoa) return;

    /* ---------- Vẽ bước hiện tại ---------- */
    const oThan = $('[data-than]', el), oPhieu = $('[data-phieu]', el), oCacCau = $('[data-cac-cau]', el), nutTiep = $('[data-tiep]', el), nutLui = $('[data-lui]', el);
    const viTri = () => BUOC.findIndex(b => b[0] === p.tab);
    const cauNay = () => { const b = CAU[p.tab](); p.cau = Math.max(0, Math.min(p.cau, b.chinh.length - 1)); return { b, x: b.re.find(r => r.ten === p.re) || b.chinh[p.cau] || { ten: '', rong: true } }; };

    const thanCau = x => html`${x.rong ? html`<p class="tro-ly-chua">Sổ tay chưa có lời thoại cho bước này. Nhờ quản lý bổ sung.</p>` : ''}${x.truoc ? html`<p class="tro-ly-truoc">${x.truoc}</p>` : ''}
      ${x.chua ? html`<p class="tro-ly-chua">Hỏi khách đang gặp vấn đề gì, rồi chọn ${tenN.toLowerCase()}. Câu hỏi phù hợp sẽ hiện ra.</p>` : ''}
      ${x.hoi ? html`<div class="tro-ly-ds-hoi">${x.hoi.map((h, i) => html`<label class="tro-ly-hoi"><input type="checkbox" data-tick="${p.nhanh + i}" ${p.tick.has(p.nhanh + i) ? 'checked' : ''}><span data-mau="${h}">${chuDien(h)}</span></label>`)}</div>` : ''}
      ${x.noi_bo ? html`<p class="tro-ly-huong">${x.loi}</p>` : x.loi ? noi(x.loi, coChu(x.loi)) : ''}
      ${x.huong ? html`<p class="tro-ly-huong"><b>Hướng giải pháp</b>${chu(x.huong)}</p>` : ''}
      ${x.sau ? html`<p class="tro-ly-sau">${chu(x.sau)}</p>` : ''}
      ${p.tab === 'giai-phap' && (x.rong || x.ten === 'Đề xuất sản phẩm') && !dungBan() ? html`${bangGia()}${nguyenTac('gia')}` : ''}`;
    const thanKetQua = () => {
      const co = O_CAN.filter(chuO), thieu = O_CAN.filter(t => !chuO(t) && t !== 'lost_reason');
      return html`<h2 class="tro-ly-kq-ten">Trước khi gác máy</h2>
        ${co.length ? html`<dl class="tro-ly-tom">${co.map(t => html`<div><dt>${tenO(t)}</dt><dd>${chuO(t)}</dd></div>`)}</dl>` : html`<p class="mo">Chưa ghi được câu trả lời nào.</p>`}
        ${thieu.length ? html`<h3 class="tro-ly-phu">Chưa hỏi</h3><div class="tro-ly-chip">${thieu.map(t => html`<button type="button" data-thieu="${t}">${tenO(t)}</button>`)}</div>` : ''}
        <div class="nhom-nut tro-ly-kq-nut"><button type="button" class="nut" data-ket-thuc>Ghi kết quả rồi nghỉ</button>${App.lenDon() ? html`<button type="button" class="nut" data-tao-don>${icon('don')}Tạo đơn</button>` : ''}</div>
        <p class="tro-ly-sau" data-ke></p>`;
    };
    const veKe = () => { const x = $('[data-ke]', el); if (x) ve(x, ke ? html`Khách kế: <b>${ke.name}</b>, ${thuong(ke.title)}` : tongHang == null ? '' : 'Sau khách này là hết danh sách chờ.'); };
    const veThan = () => {
      const { b, x } = cauNay(), i = viTri(), cuoi = i === BUOC.length - 1, kq = p.tab === 'ket-qua';
      $$('.tro-ly-buoc button', el).forEach((n, j) => { n.toggleAttribute('data-qua', p.qua.has(n.dataset.tab) && j !== i); if (j === i) n.setAttribute('aria-current', 'step'); else n.removeAttribute('aria-current'); });
      ve(oCacCau, !kq ? html`${b.chinh.map((y, j) => html`<button type="button" data-cau="${j}" aria-pressed="${String(!p.re && j === p.cau)}">${y.ten}</button>`)}` : '');
      oCacCau.hidden = !oCacCau.children.length;
      const dang = $('[aria-pressed=true]', oCacCau); if (dang) oCacCau.scrollLeft = dang.offsetLeft - oCacCau.offsetLeft - 60;
      const than = kq ? thanKetQua() : html`${p.tab === 'nhanh' ? chonNhanh() : ''}${canhBao()}${['giai-phap', 'chot'].includes(p.tab) ? noiChan() : ''}${thanCau(x)}
        ${b.re.length ? html`<h3 class="tro-ly-phu">${p.tab === 'chot' ? 'Cách chốt khác' : p.tab === 'moc' ? 'Khi khách nói thêm' : 'Tình huống khác'}</h3><div class="tro-ly-chip">${b.re.map(r => html`<button type="button" data-re="${r.ten}" aria-pressed="${String(r.ten === p.re)}">${r.ten}</button>`)}</div>` : ''}${b.cuoi || ''}`;
      ve(oThan, html`${nhacGia(than)}${than}`);
      /* Nút Tiếp nói luôn câu sắp tới */
      const sau = !p.re && p.cau < b.chinh.length - 1 ? b.chinh[p.cau + 1].ten : p.re && b.chinh.length > 1 && p.cau < b.chinh.length - 1 ? b.chinh[p.cau + 1].ten : BUOC[i + 1]?.[1];
      ve(nutTiep, kq ? html`<span class="dai">Ghi kết quả, sang khách kế</span><span class="ngan">Ghi kết quả</span>` : html`<span>Tiếp<span class="dai">: ${sau}</span></span>${icon('phai')}`);
      nutTiep.hidden = cuoi && !kq && p.cau >= b.chinh.length - 1;
      nutLui.disabled = i === 0 && p.cau === 0 && !p.re;
      $('.tro-ly-nut', el).classList.toggle('kq', kq);
      if (kq) veKe();
      veChan();
    };
    const huongNhanh = () => ['giai-phap', 'chot'].includes(p.tab) ? dsNhanh.filter(([m]) => dangCo().includes(m) && kb.nhanh[m]).map(([m, ten]) => html`<section class="tro-ly-nen"><h3>${ten}</h3>${dungBan() && !GAP.includes(m) ? '' : html`<p>${chu(kb.nhanh[m].giai_phap)}</p>`}${kb.nhanh[m].an_toan ? html`<p class="tro-ly-an-toan"><b>Lưu ý an toàn:</b> ${chu(kb.nhanh[m].an_toan)}</p>` : ''}</section>`) : '';
    const daBiet = () => { const ds = O_CAN.filter(t => chuO(t) && !oCuaBuoc('').includes(t)); return ds.length ? html`<section class="tro-ly-nen"><h3>Đã biết về khách</h3><dl class="tro-ly-tom">${ds.map(t => html`<div><dt>${tenO(t)}</dt><dd>${chuO(t)}</dd></div>`)}</dl></section>` : ''; };
    const vePhieu = () => {
      if (!sua) return ve(oPhieu, html`${coKhach && O_CAN.some(chuO) ? html`<div class="tro-ly-phieu-dau"><h2>Đã biết về khách</h2></div><dl class="tro-ly-tom">${O_CAN.filter(chuO).map(t => html`<div><dt>${tenO(t)}</dt><dd>${chuO(t)}</dd></div>`)}</dl>` : ''}${huongNhanh()}
        <div class="tro-ly-phieu-dau"><h2>Khách hay nói</h2></div><div class="tro-ly-ds-tc">${boc(kb.tu_choi).map(t => html`<button type="button" data-tc="${t.khach_noi}">${t.khach_noi}${icon('phai')}</button>`)}</div>`);
      ve(oPhieu, html`<div class="tro-ly-phieu-dau"><h2>Ghi câu trả lời</h2><button type="button" class="nut phu be" data-ca-phieu>Cả phiếu</button></div>
        <div class="tro-ly-luu" role="status" data-luu></div>
        ${k.mat.length ? html`<div class="nhac vang" data-mat><div><b>Người khác vừa sửa, phiếu đã lấy bản mới.</b> Bạn đã nhập:${k.mat.map(([t, v]) => html`<br>${tenO(t)}: ${hoSo.o(t) ? hoSo.chu(hoSo.o(t), v) || (hoSo.o(t).kieu === 'co' ? 'Không' : '(trống)') : t === 'runout' ? fmt.ngay(v) || '(trống)' : v || '(trống)'}`)}
          <br><button type="button" class="nut be" data-da-xem>Đã xem</button></div></div>` : ''}
        <div data-chan></div>
        <fieldset class="tro-ly-o" ${k.het ? 'disabled' : ''}>${oCuaBuoc(cauNay().x.ten).map(veO1)}</fieldset>
        ${p.tab !== 'chot' ? '' : App.lenDon() ? html`<button type="button" class="nut" data-tao-don>${icon('don')}Tạo đơn</button>` : App.meta.don_ngoai ? html`<p class="mo">${App.dayBat() ? `Khách chốt thì nhờ người được lên đơn tạo đơn ở CRM, đơn tự sang ${App.meta.don_ngoai.ten}.` : `Khách chốt thì lên đơn ở ${App.meta.don_ngoai.ten}, CRM tự lấy về.`}</p>` : ''}${huongNhanh()}${['mo-dau', 'moc'].includes(p.tab) ? daBiet() : ''}`);
      veLuu(); veChan();
    };
    /* Chỉ thay chữ, giữ nguyên nút và ô để không mất con trỏ hay hụt cú bấm */
    const capNhatLoi = () => $$('[data-mau]', oThan).forEach(x => ve(x, chuDien(x.dataset.mau)));
    const capNhatLoiCham = tre(capNhatLoi, 200);
    const veChan = () => {
      const x = $('[data-chan]', el);
      if (x) ve(x, ['giai-phap', 'chot'].includes(p.tab) ? '' : noiChan());
      $$('[data-tao-don]', el).forEach(n => { n.disabled = !!k.het || chanBan.length > 0 || dungBan(); n.title = chanBan[0] || ''; });
      if (sua && p.tab === 'ket-qua') $$('[data-tiep],[data-ket-thuc]', el).forEach(n => { n.disabled = !!k.het; }); else nutTiep.disabled = false;
    };
    let ttLuu = null;
    const veLuu = () => { const x = $('[data-luu]', el); if (x) ve(x, ttLuu || (k && conNhap(k) ? html`<span class="qua-han">Có nội dung chưa lưu</span><button type="button" class="nut be" data-luu-lai>Lưu lại</button>` : '')); };

    const veHet = () => { veThan(); vePhieu(); };
    /* Đổi bước: chữ đang gõ đã nằm trong k.nhap, gửi lưu rồi mới vẽ ô khác */
    const di = (tab, cau = 0, re = '') => {
      const giu = ['lui', 'tiep', 'tab', 'cau', 're'].find(x => document.activeElement?.dataset && x in document.activeElement.dataset);
      if (tab !== p.tab) p.qua.add(p.tab);
      Object.assign(p, { tab, cau, re });
      if (sua && conNhap(k) && !k.lech) luu(k);
      veHet();
      oThan.scrollTop = 0; oPhieu.scrollTop = 0;
      if (hepNgang()) { const y = $('.tro-ly-buoc', el).parentElement.offsetTop + $('.tro-ly-khach,.dau', el).offsetHeight; if (scrollY > y) scrollTo(0, y); }
      if (giu) $(giu === 'tab' ? `[data-tab="${tab}"]` : giu === 'cau' ? `[data-cau="${p.cau}"]` : giu === 're' ? `[data-re="${re}"]` : `[data-${giu}]`, el)?.focus({ preventScroll: true });
    };
    const tiep = () => {
      const { b } = cauNay(), i = viTri();
      if (p.cau < b.chinh.length - 1) di(p.tab, p.cau + 1); else if (i < BUOC.length - 1) di(BUOC[i + 1][0]);
    };
    const lui = () => {
      const i = viTri();
      if (p.re) di(p.tab, p.cau); else if (p.cau > 0) di(p.tab, p.cau - 1); else if (i > 0) di(BUOC[i - 1][0], 99);
    };

    on(el, 'click', '[data-tab]', b => di(b.dataset.tab));
    on(el, 'click', '[data-gy]', b => di(b.dataset.gy));
    on(el, 'click', '[data-cau]', b => di(p.tab, +b.dataset.cau));
    on(el, 'click', '[data-re]', b => di(p.tab, p.cau, p.re === b.dataset.re ? '' : b.dataset.re));
    on(el, 'click', '[data-lui]', lui);
    on(el, 'click', '[data-tiep]', b => p.tab === 'ket-qua' ? ghiXong(b, () => goiTiep(c)) : tiep());
    on(el, 'click', '[data-nhanh]', b => { p.nhanh = b.dataset.nhanh; p.cau = 0; veHet(); $(`[data-nhanh="${p.nhanh}"]`, oThan)?.focus({ preventScroll: true }); });
    const chep = b => App.chep(dien($('[data-mau]', b.parentElement).dataset.mau));
    on(el, 'click', '[data-chep]', chep);
    on(el, 'change', '[data-tick]', i => p.tick[i.checked ? 'add' : 'delete'](i.dataset.tick));
    on(el, 'click', '[data-tu-choi]', () => moTuChoi());
    on(el, 'click', '[data-tc]', b => moTuChoi(b.dataset.tc));
    on(el, 'click', '[data-tra]', () => moTra());
    /* Phím mũi tên trên máy tính, vuốt ngang trên điện thoại */
    const phim = e => {
      if (!el.isConnected) return removeEventListener('keydown', phim);
      if (e.ctrlKey || e.altKey || e.metaKey || e.target.closest?.('input,textarea,select,dialog,.menu,[contenteditable]') || $('dialog[open]')) return;
      if (e.key === 'ArrowRight' && !nutTiep.hidden && p.tab !== 'ket-qua') { e.preventDefault(); tiep(); } else if (e.key === 'ArrowLeft') { e.preventDefault(); lui(); }
    };
    addEventListener('keydown', phim);
    let cham = null;
    const vung = $('[data-kb]', el);
    vung.addEventListener('touchstart', e => { cham = e.touches.length === 1 && !e.target.closest('.tro-ly-cac-cau,.tro-ly-nut') ? [e.touches[0].clientX, e.touches[0].clientY] : null; }, { passive: true });
    vung.addEventListener('touchend', e => {
      if (!cham) return;
      const x = e.changedTouches[0].clientX - cham[0], y = e.changedTouches[0].clientY - cham[1]; cham = null;
      if (Math.abs(x) < 60 || Math.abs(x) < Math.abs(y) * 2 || String(getSelection())) return;
      if (x > 0) lui(); else if (p.tab !== 'ket-qua') tiep();
    }, { passive: true });

    /* ---------- Khách từ chối: danh sách bên trái, lời đáp to bên phải ---------- */
    function moTuChoi(san = '') {
      const ds = [...kham().map(x => ({ ...x, nhom: '' })), ...boc(kb.tu_choi).map(t => ({ ten: t.khach_noi, truoc: t.muc_tieu, loi: t.loi, sau: t.tiep ? 'Tiếp theo: ' + t.tiep : '', tim: khongDau(' ' + t.khach_noi + ' ' + t.muc_tieu + ' ' + t.tim), ghi: true })),
        ...buoc('5').map(x => ({ ...x, chung: true }))].map(x => ({ tim: khongDau(' ' + x.ten), ...x }));
      const dl = App.modal({ tieuDe: 'Khách từ chối', huongDan: 'tro-ly.tu-choi', keo: true, rong: 'tro-ly-tc', than: html`<div class="tro-ly-tc-trai"><input type="search" data-loc placeholder="Khách nói gì? Gõ: đắt, để nghĩ…" aria-label="Lọc câu từ chối" autocomplete="off">
          <div class="tro-ly-ds-tc">${ds.map((x, i) => html`${x.chung && !ds[i - 1]?.chung ? html`<h3 class="tro-ly-phu">Câu dùng chung</h3>` : ''}<button type="button" data-i="${i}">${x.ten}${icon('phai')}</button>`)}</div><p class="mo" data-khong hidden>Không có câu nào khớp. Thử từ ngắn hơn, ví dụ “giá”.</p></div>
        <div class="tro-ly-tc-phai" data-dap></div>`,
        mo: x => { if (!matchMedia('(hover: hover)').matches) $('[data-i]', x)?.focus({ preventScroll: true }); } });
      const dap = $('[data-dap]', dl), than = $('.than', dl), nhac = html`${khongNoi('tu_choi')}${ntMo('tu_choi')}`;
      const xem = i => {
        const x = ds[i];
        $$('[data-i]', dl).forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.i === i)));
        than.classList.toggle('dang-xem', !!x);
        if (!x) return ve(dap, nhac);
        const nd = html`<button type="button" class="nut phu be tro-ly-tc-ve" data-ve>${icon('trai')}Câu khác</button><h2>${x.ten}</h2>${x.truoc ? html`<p class="tro-ly-truoc">${x.truoc}</p>` : ''}${noi(x.loi, coChu(x.loi) === 'dai' ? 'dai' : 'vua')}${x.sau ? html`<p class="tro-ly-sau">${x.sau}</p>` : ''}
          ${sua && x.ghi ? html`<button type="button" class="nut be tro-ly-tc-ghi" data-ghi-bk ${String(c.concern || '').includes(x.ten) ? 'disabled' : ''}>${String(c.concern || '').includes(x.ten) ? 'Đã ghi vào Băn khoăn' : 'Ghi vào Băn khoăn'}</button>` : ''}${nhac}`;
        ve(dap, html`${nhacGia(nd)}${nd}`); than.scrollTop = 0;
      };
      let dang = ds.findIndex(x => x.ten === san), cuonDs = 0;
      xem(dang);
      on(dl, 'click', '[data-i]', b => { dang = +b.dataset.i; cuonDs = than.scrollTop; xem(dang); });
      on(dl, 'click', '[data-ve]', () => { xem(-1); than.scrollTop = cuonDs; });
      on(dl, 'click', '[data-chep]', chep);
      on(dl, 'click', '[data-ghi-bk]', () => { dat('concern', [c.concern, ds[dang].ten].filter(Boolean).join('; ')); luu(k); xem(dang); vePhieu(); });
      on(dl, 'input', '[data-loc]', i => {
        const tu = khongDau(i.value).split(/\s+/).filter(Boolean), nut = $$('[data-i]', dl);
        /* Khớp đủ các chữ; không câu nào đủ thì khớp một chữ cũng hiện */
        const khop = b => tu.filter(t => ds[b.dataset.i].tim.includes(' ' + t)).length, can = nut.some(b => khop(b) === tu.length) ? tu.length : 1;
        nut.forEach(b => { b.hidden = khop(b) < can; });
        const con = nut.filter(b => !b.hidden);
        if (tu.length && con.length === 1 && !hepNgang()) { dang = +con[0].dataset.i; xem(dang); }
        $('[data-khong]', dl).hidden = con.length > 0; $$('h3', $('.tro-ly-ds-tc', dl)).forEach(h => { h.hidden = tu.length > 0; });
      });
      on(dl, 'keydown', '[data-loc]', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); $('[data-i]:not([hidden])', dl)?.click(); } });
    }

    /* ---------- Tra cứu: giá, sản phẩm, chính sách, thương hiệu, lời nhắn, cuộc gọi mẫu, tài liệu ---------- */
    function moTra() {
      const muc = (ten, s, { truoc = '', sau = '' } = {}) => html`<section class="tro-ly-muc"><h3>${ten}</h3>${truoc ? html`<p class="tro-ly-truoc">${truoc}</p>` : ''}${s ? noi(s, 'dai') : ''}${sau ? html`<p class="tro-ly-sau">${chu(sau)}</p>` : ''}</section>`;
      const vKham = () => kham().map(x => muc(x.ten, x.loi, { sau: x.sau }));
      const ve1 = t => t.noi_bo ? html`<section class="tro-ly-muc"><h3>${t.ten}</h3><p class="tro-ly-truoc">${t.muc_tieu}, chỉ để sale biết</p><p class="tro-ly-huong">${t.loi}</p></section>` : muc(t.ten, t.loi, { truoc: t.muc_tieu, sau: t.ghi ? 'Cần ghi lại: ' + t.ghi : '' });
      const TAB = {
        gia: ['Giá', () => html`${dungBan() ? vKham() : html`${bangGia()}${ntMo('gia')}`}
          ${[['Ưu đãi', 'chinh_sach_uu_dai'], ['Đổi trả', 'chinh_sach_doi_tra'], ['Giao hàng', 'chinh_sach_giao_hang']].map(([ten, m]) => html`<section class="tro-ly-muc"><h3>${ten}</h3><p class="xuong ${st[m] ? '' : 'mo'}">${st[m] || 'Chưa có nội dung. Hỏi quản lý trước khi hứa với khách.'}</p></section>`)}`],
        ...(!kb.san_pham.length ? {} : { sp: ['Sản phẩm', () => html`${dungBan() ? vKham() : ''}${ntMo('san_pham')}${boc(kb.san_pham).map(s => muc(s.ten, s.loi, { truoc: s.vai_tro, sau: s.cach_dung }))}`] }),
        ...(!kb.thuong_hieu.length ? {} : { th: ['Thương hiệu', () => boc(kb.thuong_hieu).map(t => t.noi_bo ? html`<section class="tro-ly-muc"><h3>${t.ten}</h3><p class="tro-ly-truoc">Chỉ để sale biết</p><p>${t.noi_dung}</p><p class="tro-ly-sau">Lưu ý: ${t.loi}</p></section>` : muc(t.ten, t.loi, { sau: t.noi_dung }))] }),
        moc: ['Nhắn theo mốc', () => html`<h2 class="tro-ly-nhom">Theo dõi khách chưa mua</h2>${ntMo('follow')}${boc(kb.follow).map(ve1)}<h2 class="tro-ly-nhom">Chăm sóc sau mua</h2>${ntMo('cskh')}${boc(kb.cskh).map(ve1)}`],
        ...(dungBan() || !kb.role_play.cau?.length ? {} : { mau: ['Cuộc gọi mẫu', () => html`<h2 class="tro-ly-nhom">${kb.role_play.ten}</h2><div class="tro-ly-mau">${kb.role_play.cau.map(x => html`<p class="${x.ai === 'Sale' ? 'sale' : ''}"><b>${x.ai}</b>${App.dienLoi(x.loi)}</p>`)}</div>`] }),
        ...(!kb.tai_lieu.muc?.length ? {} : { tl: ['Tài liệu', () => html`${ntMo('thuong_hieu')}<ol class="tro-ly-tai-lieu">${kb.tai_lieu.muc.map(x => html`<li>${x}</li>`)}</ol>
          ${kb.tai_lieu.nguon?.length || kb.tai_lieu.website ? html`<p class="tro-ly-sau">Nguồn: ${(kb.tai_lieu.nguon || []).join(', ')}${kb.tai_lieu.website ? html`${kb.tai_lieu.nguon?.length ? ', ' : ''}<a href="${kb.tai_lieu.website}" target="_blank" rel="noopener">website nhãn hàng</a>` : ''}</p>` : ''}`] }),
      };
      const dl = App.modal({ tieuDe: 'Tra cứu', keo: true, rong: 'tro-ly-tra-cuu', than: html`<div class="tab gach" role="group" aria-label="Mục tra cứu">${Object.entries(TAB).map(([m, [ten]]) => html`<button type="button" data-muc="${m}">${ten}</button>`)}</div><div data-nd></div>` });
      const xem = m => { const nd = html`${TAB[m][1]()}`; ve($('[data-nd]', dl), html`${nhacGia(nd)}${nd}`); $$('[data-muc]', dl).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.muc === m))); $('.than', dl).scrollTop = 0; };
      on(dl, 'click', '[data-muc]', b => { xem(b.dataset.muc); b.scrollIntoView({ block: 'nearest', inline: 'nearest' }); });
      on(dl, 'click', '[data-chep]', chep);
      xem('gia');
    }

    /* ---------- Danh sách chờ gọi: cột trái trên màn rộng, tấm trượt trên màn hẹp ---------- */
    function ganHang() {
      const cot = $('[data-hang]', el), rong = () => cot && matchMedia('(min-width: 1181px)').matches;
      let trang = 1, moCot = (nho.lay('tro-ly-hang') ?? (innerWidth >= 1700 ? '1' : '0')) === '1', du = null, hop = null;
      const veDs = () => du && html`<h2>Chờ gọi ${dem(du.tong)}</h2>${phanTrang({ tong: du.tong, trang, moi: soDong() })}${du.ds.length ? html`<div class="tro-ly-ds">${du.ds.map(v => html`<button type="button" data-mo="${v.customer_id}" data-viec="${v.id}" ${v.customer_id === c.id ? html`aria-current="true"` : ''}><b class="cat">${v.name}</b>${hanViec(v)}<small class="mo cat">${v.title}</small></button>`)}</div>` : html`<p class="mo">Không còn khách nào cần gọi hôm nay.</p>`}`;
      const veCot = () => {
        if (cot) { cot.hidden = !(moCot && rong() && du); if (!cot.hidden) ve(cot, veDs()); }
        $('[data-mo-hang]', el).setAttribute('aria-expanded', String(!!cot && !cot.hidden));
        if (hop?.isConnected) ve($('.than', hop), veDs());
      };
      const tai = async () => {
        try { du = await layHang({ owner: App.co('xem_het') ? c.owner_id || '' : '', trang, moi_trang: soDong() }); } catch { return; }
        tongHang = du.tong; if (trang === 1) ke = du.ds.find(v => v.customer_id !== c.id && !v.sau) || null;
        $('[data-so-hang]', el).textContent = du.tong ? `(${fmt.so(du.tong)})` : '';
        veCot(); veKe2();
      };
      const veKe2 = () => { if (!khoa && phien === p && p.tab === 'ket-qua') veKe(); };
      const gan = h => { on(h, 'click', '[data-mo]', b => { hop?.dong?.(); moKhachGoi(b); }); on(h, 'click', '[data-trang]', b => { trang = +b.dataset.trang; tai(); }); on(h, 'change', '[name=moi]', () => { trang = 1; tai(); }); };
      if (cot) gan(cot);
      on(el, 'click', '[data-mo-hang]', async () => {
        if (rong()) { moCot = cot.hidden; nho.dat('tro-ly-hang', moCot ? '1' : '0'); if (!du) await tai(); return veCot(); }
        if (!du) await tai();
        if (!du) return App.toast('Chưa tải được danh sách chờ gọi', 'loi');
        hop = App.modal({ tieuDe: 'Danh sách chờ gọi', rong: 'nho tro-ly-hop-hang', than: veDs() }); gan(hop);
      });
      tai();
    }

    veHet();
    if (!coKhach || !ghi) { on(el, 'click', '[data-them]', b => App.menu(b, [{ ten: 'Mở hồ sơ', icon: 'nguoi', lam: () => App.moKhach(c.id) }, { ten: 'Giá, sản phẩm', icon: 'tim', lam: moTra }])); return; }

    /* ---------- Tự lưu ---------- */
    const taiChan = async () => {
      try { const m = await api.get('/api/khach/xem', { id: c.id }); const cu = dungBan(); chanBan = m.chan_ban || []; mayDung = m.tam_dung_ban; if (dg.tru) c[dg.tru] = m.khach[dg.tru]; if (cu !== dungBan() || ['giai-phap', 'chot'].includes(p.tab)) veThan(); veChan(); }
      catch { /* máy chủ vẫn chặn khi tạo đơn */ }
    };
    k.bao = (tt, msg, gui) => {
      if (tt === 'loi') {
        if (!el.isConnected) return App.toast(`Phiếu của ${c.name} chưa lưu được: ${msg}`, 'loi');
        if (k.het) { $('.tro-ly-o', el).disabled = true; veChan(); }
        ttLuu = k.het ? html`<span class="qua-han">Khách đã giao người khác, phiếu ngừng lưu.</span>`
          : html`<span class="qua-han">Chưa lưu: ${msg}</span>${k.lech ? html`<button type="button" class="nut be" data-lay-moi>Tải lại</button>` : html`<button type="button" class="nut be" data-luu-lai>Lưu lại</button>`}`;
        if (hepNgang()) App.toast('Phiếu chưa lưu được: ' + msg, 'loi');
        return veLuu();
      }
      ttLuu = tt === 'dang' ? html`<span class="mo">Đang lưu…</span>` : html`<span class="tro-ly-da-luu">${icon('xong')}Đã lưu</span>`;
      veLuu();
      if (!gui || !el.isConnected) return;
      if (gui.consent === 'Từ chối') { $('dialog.tro-ly-ca-phieu')?.dong(); App.lamMoi(); }
      else if (Object.keys(gui).some(x => da.tam_dung ? x in (dg.khi || {}) : hoSo.o(x))) taiChan();
    };
    const dat = (ten, v) => { if (!(ten in k.goc)) k.goc[ten] = c[ten]; c[ten] = v; k.nhap[ten] = v; };
    const luuCham = tre(() => luu(k), 900);
    const veLienHe = host => { $('[data-lien-he]', el).textContent = lienHe(); $('[data-o-lh]', el).classList.toggle('chua', c.consent !== 'Đồng ý'); $$('[data-kenh]', host).forEach(x => { x.hidden = c.consent !== 'Đồng ý'; }); };
    const veChip = (host, ten) => $$(`[data-dien="${ten}"]`, host).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.gt === c[ten])));
    const sauDoi = () => { if (p.tab === 'ket-qua') veThan(); else capNhatLoi(); };

    /* Gắn cho ô bên cạnh kịch bản và cả ngăn "Cả phiếu" */
    const ganO = host => {
      on(host, 'input', '.tro-ly-o [name]', i => {
        const t = hoSo.o(i.name);
        if (['consent', 'runout'].includes(i.name) || ['nhieu', 'co', 'chon', 'ngay'].includes(t?.kieu)) return;
        dat(i.name, t?.kieu === 'so' ? Number(i.value) || 0 : i.value); veChip(host, i.name); capNhatLoiCham();
      });
      on(host, 'click', '[data-dien]', b => {
        const ten = b.dataset.dien, v = c[ten] === b.dataset.gt ? '' : b.dataset.gt;
        $(`[name="${ten}"]`, b.closest('.tro-ly-f')).value = v;
        dat(ten, v); veChip(host, ten); veLienHe(host); sauDoi(); luu(k);
      });
      on(host, 'change', '.tro-ly-o [name]', async i => {
        const truoc = dungBan(), t = hoSo.o(i.name), kieu = t?.kieu;
        if (kieu === 'nhieu' || kieu === 'chon') {
          const cu = p.nhanh;
          dat(i.name, kieu === 'chon' ? i.value : $$(`[name=${i.name}]:checked`, host).map(x => x.value));
          if (t === oN) {
            if (kieu === 'chon' ? i.value : i.checked) p.nhanh = i.value; else if (kieu === 'chon' || p.nhanh === i.value) p.nhanh = nhanhDau();
            const gap = dangCo().find(m => GAP.includes(m));
            if (gap && !dangCo().includes(cu)) p.nhanh = gap;
          }
          if (truoc !== dungBan() || t === oN && ['nhanh', 'giai-phap', 'chot'].includes(p.tab)) veThan(); else sauDoi();
          veChan();
        } else if (i.name === 'consent') {
          const mat = i.value === 'Từ chối' ? await App.hoiMat({ tieuDe: 'Khách từ chối liên hệ', nut: 'Dừng liên hệ', cu: c.lost_reason, nhac: 'Mọi lịch gọi và chăm sóc của khách sẽ dừng. Chỉ quản lý mở lại được.' }) : {};
          if (!mat) { i.value = c.consent; return; }
          if (mat.lost_reason) { dat('lost_reason', mat.lost_reason); k.nhap.lost_note = mat.lost_note; }
          dat('consent', i.value); veLienHe(host); sauDoi();
        } else if (kieu === 'co') { dat(i.name, i.checked ? 1 : 0); if (truoc !== dungBan()) veThan(); else sauDoi(); veChan(); }
        else if (i.name === 'runout' || kieu === 'ngay') {
          /* Đang gõ dở năm (0002, 0020...) thì chưa ghi; chờ gõ xong mới lưu */
          if (i.value && i.value < (kieu ? '1900' : '2000')) return;
          dat(i.name, i.value); sauDoi(); return luuCham();
        } else { dat(i.name, kieu === 'so' ? Number(i.value) || 0 : i.value); veLienHe(host); sauDoi(); }
        luu(k);
      });
    };
    ganO(oPhieu);

    const moCaPhieu = o1 => {
      const dl = App.modal({ tieuDe: 'Phiếu của ' + c.name, keo: true, rong: 'tro-ly-ca-phieu', than: html`<fieldset class="tro-ly-o" ${k.het ? 'disabled' : ''}>${O_HET.map(veO1)}</fieldset>` });
      ganO(dl);
      if (o1) { const x = $(`[name="${o1}"]`, dl); x?.scrollIntoView({ block: 'center' }); x?.focus({ preventScroll: true }); }
      dl.addEventListener('close', () => { if (el.isConnected) { if (conNhap(k) && !k.lech) luu(k); veHet(); } });
    };
    on(el, 'click', '[data-ca-phieu]', () => moCaPhieu());
    on(el, 'click', '[data-thieu]', b => moCaPhieu(b.dataset.thieu));
    on(el, 'click', '[data-luu-lai]', () => luu(k));
    on(el, 'click', '[data-lay-moi]', () => App.lamMoi()); // không đặt tên data-tai-lai: core.js nghe tên đó để mở lại cả trang, mất chữ đang giữ
    on(el, 'click', '[data-da-xem]', () => { k.mat = []; $('[data-mat]', el).remove(); });

    const luuXongMoi = (nut, fn) => App.lam(nut, async () => {
      if (!await luu(k)) throw new Error(k.het ? 'Khách này đã giao người khác, không ghi thêm được' : k.lech ? 'Có người vừa sửa hồ sơ này. Bấm "Tải lại" rồi thử tiếp' : 'Phiếu ghi nhanh chưa lưu được. Bấm "Lưu lại" rồi thử tiếp');
      fn();
    });
    const ghiXong = (b, xong) => luuXongMoi(b, () => { if (el.isConnected) App.ghiNhan({ customer: c, task: viecGhi, xong, motCham: false }); });
    const taoDon = async b => { await luuXongMoi(b, () => { if (el.isConnected) App.taoDon(c, () => App.lamMoi(), viecGhi?.id); }); veChan(); };
    on(el, 'click', '[data-ket-thuc]', b => ghiXong(b, veDau));
    on(el, 'click', '[data-tao-don]', taoDon);
    on(el, 'click', '[data-them]', b => App.menu(b, [{ ten: 'Mở hồ sơ', icon: 'nguoi', lam: () => App.moKhach(c.id) }, { ten: 'Giá, sản phẩm', icon: 'tim', lam: moTra }, { ten: 'Cả phiếu ghi nhanh', icon: 'sua', lam: () => moCaPhieu() },
      App.lenDon() && !chanBan.length && !dungBan() && !k.het && { ten: 'Tạo đơn', icon: 'don', lam: () => taoDon() }, { ten: 'Đổi khách', icon: 'khach', lam: () => App.diToi('tro-ly') },
      { ten: App.chuSuCo().nut, icon: 'canh', do: true, lam: () => App.baoSuCo(c, () => App.lamMoi()) }]));
    if (conNhap(k)) luu(k);
  }

  /* Khách kế tiếp trong hàng chờ; khách hẹn giờ chưa tới thì chưa gọi */
  async function goiTiep(c) {
    try {
      const d = await layHang({ owner: App.co('xem_het') ? c.owner_id || '' : '', moi_trang: 2 }), con = d.ds.filter(v => v.customer_id !== c.id), v = con.find(x => !x.sau);
      if (v) return App.diToi('tro-ly', { khach: v.customer_id, viec: v.id });
      App.toast(con.length ? `Còn ${d.hen_sau} khách hẹn giờ sau, sớm nhất ${con[0].gio}` : 'Đã gọi hết khách cần gọi hôm nay');
    } catch (e) { App.toast(e.message, 'loi'); }
    veDau();
  }
})();
