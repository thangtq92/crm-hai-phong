'use strict';
/* Nhân sự: tài khoản, vai trò ở từng dự án, khóa, nối hồ sơ cũ */
(() => {
  const KHONG = '', XEM = '__xem', GIOI = [['nam', 'Nam'], ['nu', 'Nữ']];
  const goiTen = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase().trim().split(/\s+/).filter(Boolean);
  const baoLoi = kq => { if (kq?.loi?.length) App.toast(kq.loi.join('. '), 'loi'); };
  let D = null;
  const da = ma => D.du_an.find(x => x.ma === ma) || { ten: ma, vai_tro: [], ten_vai_tro: {} };
  const tenVai = v => v.chi_xem ? 'Chỉ xem tổng quan' : da(v.ma).ten_vai_tro[v.vai_tro] || (da(v.ma).loi ? 'đang tắt' : 'chưa rõ');
  const vaiHT = v => ({ chu: 'Chủ hệ thống', lanh_dao: 'Giám đốc', ke_toan: 'Kế toán', nhan_su: 'Quản trị nhân sự', thanh_vien: 'Thành viên' }[v]);

  const MAU_VAI = { chu: 'chu-y', lanh_dao: 'dang', ke_toan: 'moi', nhan_su: 'tot' }; /* thành viên thường thì không cần nhãn */
  const hienTai = (t, ma) => { const v = t?.du_an.find(x => x.ma === ma); return !v ? KHONG : v.chi_xem ? XEM : v.vai_tro; };

  /* Khách còn đứng tên tài khoản đã khóa, mọi dự án */
  const conKhach = t => !t || t.hoat_dong ? 0 : t.du_an.reduce((a, v) => a + (v.so_khach || 0), 0);

  /* Hỏi người nhận khách ở các dự án trong cac (bỏ trống = mọi dự án). Trả {ma: id} hoặc null nếu thôi */
  const hoiKhach = async (t, { cac, tieuDe, giai, nut }) => {
    const ds = (await api.get('/tt/api/nhan-su/khach', { id: t.id })).ds.filter(x => !cac || cac.includes(x.ma)), con = ds.filter(x => x.so_khach);
    return new Promise(res => {
      let kq = null;
      const d = App.modal({
        tieuDe, huongDan: 'nhan-su', rong: 'nho', nut, than: html`<p>${giai}</p>${ds.filter(x => x.loi).map(x => html`<p class="nhac vang tt-tren">${x.loi}, chưa đếm được khách đang giữ ở đó.</p>`)}
          ${con.length ? html`<div class="luoi mot tt-cach">${con.map(x => o(`${x.ten}: còn ${fmt.so(x.so_khach)} khách, giao cho`, chon(x.ma, [...x.nguoi.map(n => [n.id, n.ten]), [0, 'Để nguyên, chia sau']], '', { rong: 'Chọn người nhận' })))}</div>` : ''}`,
        luu: async f => { if (con.some(x => f[x.ma] === '')) throw new Error('Chọn người nhận khách ở từng dự án'); kq = Object.fromEntries(con.map(x => [x.ma, +f[x.ma]])); },
      });
      $('footer .chinh', d).classList.add('nguy');
      d.addEventListener('close', () => res(kq));
    });
  };

  /* cu = vai đang có, dang = vai đang chọn trong hộp (đổi vai hệ thống thì vẽ lại ô, không mất lựa chọn) */
  const chonVai = (p, vaiHe, cu, dang = cu) => {
    const ds = p.vai_tro.map(r => [r.id, r.ten]);
    if (cu && cu !== XEM && !ds.some(r => r[0] === cu)) ds.push([cu, p.ten_vai_tro[cu] || cu]);
    return chon('da_' + p.ma, [[KHONG, 'Không vào'], ...(['lanh_dao', 'ke_toan'].includes(vaiHe) ? [[XEM, 'Chỉ xem tổng quan']] : []), ...ds], dang, { nhan: 'Vai trò ở ' + p.ten });
  };

  /* Thêm người (t = null) hoặc sửa: mọi thứ trong một hộp, bấm Lưu mới ghi, ghi xong hết mới đóng */
  const hopNguoi = (t, lai) => {
    const minh = t?.id === App.me.id, sua = !t || t.sua, khoa = !!t && !t.hoat_dong, chanDA = !sua || khoa,
      chu = sua && t?.du_an.filter(v => v.chi_chu).map(v => `${tenVai(v)} ở ${da(v.ma).ten}`).join(', '); /* có chữ = giữ vai xem khách cả đội, chỉ Chủ đụng được */
    let doiRoi = false;
    const khoaTen = chu || t && t.id === App.me.id && !(App.la('chu') && t.kieu_cu);
    const mac = (ten, gioi) => chuDau(ten || '?', 'lon', { gioi });
    const vaiO = (p, vaiHe, dang) => { const cu = hienTai(t, p.ma), v = t?.du_an.find(x => x.ma === p.ma); return p.loi || chanDA || v?.chi_chu ? html`<span class="mo">${v ? tenVai(v) : p.loi ? '' : 'Không vào'}</span>` : chonVai(p, vaiHe, cu, dang); };
    const luu = async (f, d) => {
      const bao = $('[data-bao]', d); bao.hidden = true;
      const doi = {}; for (const p of D.du_an) { const v = f['da_' + p.ma]; if (v !== undefined && v !== hienTai(t, p.ma)) doi[p.ma] = v; }
      const rut = Object.keys(doi).filter(ma => { const cu = hienTai(t, ma); return cu && cu !== XEM && (doi[ma] === KHONG || doi[ma] === XEM); });
      let giao = {};
      if (rut.length) {
        giao = await hoiKhach(t, { cac: rut, tieuDe: `Rút ${t.ten} khỏi ${rut.map(ma => da(ma).ten).join(', ')}?`, giai: 'Người này không vào được dự án nữa. Lịch sử chăm khách vẫn giữ nguyên.', nut: 'Rút và lưu' });
        if (!giao) throw new Error('Chưa lưu gì');
      }
      const { ten, ten_dang_nhap, mat_khau, anh, gioi, email, ngay_sinh } = f;
      const kq = await api.post('/tt/api/nhan-su/luu', { id: t?.id, ten, ten_dang_nhap, mat_khau, anh, gioi, email, ngay_sinh, vai_he_thong: f.vai_he_thong || t?.vai_he_thong || 'thanh_vien', du_an: doi, giao_cho: giao });
      doiRoi = true;
      if (kq.loi.length) {
        /* Phần nào vào được thì đã vào: lấy lại trạng thái thật để bấm Lưu lần nữa chỉ gửi phần còn thiếu */
        ve(bao, html`${icon('canh')}<span><b>Đã lưu:</b> ${kq.da_luu.join(', ')}.<br><b>Chưa lưu:</b> ${kq.loi.join('. ')}.<br>Bấm Lưu để thử lại phần chưa lưu.</span>`); bao.hidden = false; bao.scrollIntoView({ block: 'nearest' });
        const moi = await api.get('/tt/api/nhan-su').catch(() => null);
        if (moi) { D = moi; t = D.ds.find(x => x.id === kq.id) || t; }
        const m = $('[data-mk-dau]', d); if (m) m.remove();
        $('footer .chinh', d).textContent = 'Lưu';
        throw new Error('Mới lưu được một phần');
      }
      App.toast([t ? 'Đã lưu' : 'Đã tạo tài khoản', ...kq.bao].join('. '));
    };
    const d = App.modal({
      tieuDe: t ? t.ten : 'Thêm người', huongDan: 'nhan-su', keo: true, rong: 'ns-keo', nut: t ? 'Lưu' : 'Tạo tài khoản', luu: sua ? luu : undefined,
      than: html`<p class="nhac do tt-duoi" role="alert" data-bao data-loi hidden></p>${khoa ? html`<p class="nhac do tt-duoi">${icon('khoa')}Tài khoản đang khóa, không vào được dự án nào.${conKhach(t) ? ` Còn ${fmt.so(conKhach(t))} khách đứng tên người này, chưa có ai chăm.` : ''}</p>` : ''}
        ${sua ? html`<div class="ns-anh">${oAnh('anh', t?.anh || '', mac(t?.ten, t?.gioi))}</div>` : ''}
        <div class="luoi tt-cach">${o('Tên', html`<input name="ten" value="${t?.ten || ''}" autocomplete="off" ${sua ? '' : 'disabled'}>`, { bat: !t })}${o('Giới tính', sua ? chon('gioi', GIOI, t?.gioi || '', { rong: 'Chưa chọn' }) : html`<input value="${Object.fromEntries(GIOI)[t.gioi] || 'Chưa chọn'}" disabled>`)}
          ${o('Tên đăng nhập', html`<input name="ten_dang_nhap" value="${t?.ten_dang_nhap || ''}" autocomplete="off" autocapitalize="none" ${sua ? khoaTen ? 'readonly' : '' : 'disabled'}>`, { bat: !t, goi: chu ? 'Chỉ Chủ hệ thống đổi được' : khoaTen ? 'Không tự đổi được tên đăng nhập của mình' : t?.kieu_cu ? 'Tên kiểu cũ, nên đổi sang email hoặc số điện thoại. Mật khẩu giữ nguyên' : 'Email hoặc số điện thoại' })}
          ${o('Email', html`<input name="email" type="email" value="${t?.email || ''}" autocomplete="off" autocapitalize="none" ${sua ? '' : 'disabled'}>`, { goi: t ? '' : 'Để trống nếu trùng tên đăng nhập' })}${o('Ngày sinh', sua ? oNgay('ngay_sinh', t?.ngay_sinh || '') : html`<input value="${t.ngay_sinh ? fmt.ngay(t.ngay_sinh) : ''}" disabled>`)}
          ${sua && D.vai.length > 1 ? o('Vai hệ thống', chon('vai_he_thong', D.vai, t?.vai_he_thong || 'thanh_vien')) : t ? o('Vai hệ thống', html`<input value="${vaiHT(t.vai_he_thong)}" disabled>`) : ''}
          ${t ? '' : html`<div class="ca" data-mk-dau>${o('Mật khẩu ban đầu', html`<input name="mat_khau" type="text" autocomplete="off">`, { bat: true, goi: 'Ít nhất 8 ký tự, vai quản trị 10 ký tự' })}</div>`}</div>
        <h3 class="ns-h3">Vai trò ở từng dự án</h3>${chanDA ? '' : html`<p class="mo nho-chu">Chọn đủ các dự án rồi bấm ${t ? 'Lưu' : 'Tạo tài khoản'} một lần.</p>`}
        <ul class="ns-da">${D.du_an.map(p => { const v = t?.du_an.find(x => x.ma === p.ma); return html`<li><div class="co-dd">${ttLogo(p)}<div><b>${p.ten}</b><small class="${p.loi || v?.khoa ? 'qua-han' : 'mo'}">${p.loi || (v?.khoa ? 'Hồ sơ đang khóa trong dự án, đổi vai trò để mở lại' : v?.so_khach ? `Đang giữ ${fmt.so(v.so_khach)} khách` : '')}</small></div></div>
          <span data-o="${p.ma}">${vaiO(p, t?.vai_he_thong || 'thanh_vien')}</span></li>`; })}</ul>
        ${!t ? '' : chu ? html`<p class="mo tt-tren">${t.ten} là ${chu}, xem được khách cả đội. Chỉ Chủ hệ thống đổi vai trò, đặt lại mật khẩu hoặc khóa được.</p>` : sua ? html`<h3 class="ns-h3">Đăng nhập</h3><div class="nhom-nut">${minh ? html`<button type="button" class="nut" data-doi>Đổi mật khẩu</button>` : html`<button type="button" class="nut" data-mk>Đặt lại mật khẩu</button>
          <button type="button" class="nut ${khoa ? '' : 'ns-khoa'}" data-khoa>${khoa ? 'Mở khóa' : 'Khóa tài khoản'}</button>${conKhach(t) ? html`<button type="button" class="nut chinh" data-chia-khach>Chia khách</button>` : ''}`}</div>` : html`<p class="mo tt-tren">Chỉ Chủ hệ thống sửa được tài khoản này.</p>`}`,
    });
    d.addEventListener('close', () => { if (doiRoi) lai(); });
    if (!sua) return;
    const xong = () => { doiRoi = true; d.dong(); };
    /* Hình mặc định đi theo tên và giới tính cho tới khi có ảnh thật */
    const hinh = () => { const h = $('[data-o-anh]', d), m = String(mac($('[name=ten]', d).value, $('[name=gioi]', d).value)); $('template', h).innerHTML = m; if (!$('[name=anh]', h).value) $('[data-xem]', h).innerHTML = m; };
    on(d, 'change', '[name=gioi]', hinh); on(d, 'input', '[name=ten]', hinh);
    on(d, 'change', '[name=vai_he_thong]', s => { for (const p of D.du_an) { const h = $(`[data-o="${p.ma}"]`, d), c = $('select', h); if (c) ve(h, vaiO(p, s.value, c.value)); } });
    on(d, 'click', '[data-doi]', () => App.doiMatKhau());
    on(d, 'click', '[data-mk]', () => App.modal({
      tieuDe: 'Đặt lại mật khẩu', huongDan: 'nhan-su', rong: 'nho', nut: 'Đặt mật khẩu', than: html`<p class="mo">${t.ten} sẽ bị đăng xuất ở mọi máy và dùng mật khẩu này để vào lại.</p><div class="tt-tren">${o('Mật khẩu mới', html`<input name="mat_khau" type="text" autocomplete="off">`, { goi: `Ít nhất ${t.vai_he_thong === 'thanh_vien' ? 8 : 10} ký tự` })}</div>`,
      luu: async f => { await api.post('/tt/api/nhan-su/mk', { id: t.id, ...f }); App.toast('Đã đặt lại mật khẩu'); },
    }));
    on(d, 'click', '[data-chia-khach]', b => App.lam(b, async () => {
      const giao = await hoiKhach(t, { tieuDe: `Chia khách của ${t.ten}`, giai: 'Khách và việc đang chờ của từng khách chuyển sang người nhận. Tài khoản này vẫn khóa.', nut: 'Chia khách' });
      if (!giao) return;
      if (!Object.values(giao).some(Boolean)) throw new Error('Chưa chọn ai nhận khách nên chưa chia');
      const kq = await api.post('/tt/api/nhan-su/chia-khach', { id: t.id, giao_cho: giao });
      kq.loi.length ? baoLoi(kq) : App.toast(kq.con ? `Đã chia khách, còn ${fmt.so(kq.con)} khách để chia sau` : 'Đã chia hết khách'); xong();
    }));
    on(d, 'click', '[data-khoa]', b => App.lam(b, async () => {
      if (d.dangBan()) throw new Error('Bạn đang sửa dở. Bấm Lưu hoặc Hủy trước');
      if (khoa) { const kq = await api.post('/tt/api/nhan-su/mo', { id: t.id }); App.toast(['Đã mở khóa', ...kq.bao].join('. '), 'ok', kq.bao.length ? { lau: 9000 } : {}); baoLoi(kq); return xong(); }
      const giao = await hoiKhach(t, { tieuDe: `Khóa ${t.ten}?`, giai: 'Người này bị đăng xuất ngay và không vào được dự án nào nữa.', nut: 'Khóa tài khoản' });
      if (!giao) return;
      baoLoi(await api.post('/tt/api/nhan-su/khoa', { id: t.id, giao_cho: giao })); App.toast('Đã khóa tài khoản'); xong();
    }));
  };

  /* Một người hai hồ sơ: chuyển khách và việc sang hồ sơ đang dùng, khóa hồ sơ cũ */
  const gop = async (ma, n, t) => {
    const ok = await App.hoi(`Gộp hai hồ sơ ${n.ten}?`, { nut: 'Đúng một người, gộp', nguy: true, giaiThich: `Ở ${da(ma).ten}: ${fmt.so(n.so_khach)} khách và mọi việc đang chờ của hồ sơ cũ (${n.vai_tro}) chuyển sang hồ sơ ${t.ten} đang dùng (${t.ho_so.vai_tro}, đang giữ ${fmt.so(t.ho_so.so_khach)} khách). Hồ sơ cũ bị khóa, không còn hiện trong bộ lọc nhân viên. Lịch sử và đơn cũ giữ nguyên. Không tách lại được.` });
    if (!ok) return false;
    await api.post('/tt/api/nhan-su/gop', { ma, nguoi_id: n.id, tai_khoan_id: t.id });
    App.toast(`Đã gộp hồ sơ ${n.ten}`); return true;
  };

  const noi = (ma, n, taiKhoan, lai) => {
    const d = App.modal({
      tieuDe: `Nối hồ sơ ${n.ten}`, huongDan: 'nhan-su.cu', nut: 'Xác nhận nối', than: html`<p class="mo">Hồ sơ ${n.vai_tro} ở ${da(ma).ten}${n.so_khach ? `, đang giữ ${fmt.so(n.so_khach)} khách` : ''}. Khách, đơn, lịch sử cũ giữ nguyên.</p>
        ${n.trung ? html`<p class="nhac vang tt-tren">Đã có tài khoản tên đăng nhập "${n.ten_dang_nhap}". Trùng tên chưa chắc là một người, hãy hỏi lại trước khi nối.</p>` : ''}
        <div class="cac-chon tt-cach"><label class="the-chon"><input type="radio" name="cach" value="moi" ${n.trung ? '' : 'checked'}>Tạo tài khoản mới</label><label class="the-chon"><input type="radio" name="cach" value="co" ${n.trung ? 'checked' : ''}>Người này đã có tài khoản</label></div><div data-o></div><p class="nhac vang tt-tren" data-gop hidden></p>`,
      luu: async f => {
        if (f.cach === 'co' && !f.tai_khoan_id) throw new Error('Chọn tài khoản của người này');
        const co = f.cach === 'co' && taiKhoan.find(t => t.id === +f.tai_khoan_id);
        if (co?.ho_so) { if (!co.ho_so.dung) throw new Error(`Hồ sơ của ${co.ten} ở dự án này đang khóa. Cấp lại vai trò cho người này trước rồi gộp`); if (!await gop(ma, n, co)) throw new Error('Chưa gộp'); return lai(); }
        await api.post('/tt/api/nhan-su/noi', { ma, nguoi_id: n.id, ...(f.cach === 'co' ? { tai_khoan_id: +f.tai_khoan_id } : { ten: f.ten, ten_dang_nhap: f.ten_dang_nhap, giu_mk: !!f.giu_mk, mat_khau: f.mat_khau }) });
        App.toast('Đã nối hồ sơ'); lai();
      },
    });
    const oMk = () => { const g = $('[name=giu_mk]', d), h = $('[data-mk-moi]', d); if (h) { h.hidden = !!g?.checked; $('input', h).disabled = !!g?.checked; } };
    const doi = () => {
      ve($('[data-o]', d), $('[name=cach]:checked', d).value === 'co' ? o('Tài khoản', html`${chon('tai_khoan_id', taiKhoan.map(t => [t.id, `${t.ten} (${t.ten_dang_nhap})${t.ho_so ? ', đã có hồ sơ' : ''}`]), '', { rong: 'Chọn đúng người' })}`)
        : html`<div class="luoi">${o('Tên', html`<input name="ten" value="${n.ten}">`)}${o('Tên đăng nhập', html`<input name="ten_dang_nhap" autocapitalize="none" value="${n.trung || !/@|^0\d{9,10}$/.test(n.ten_dang_nhap || '') ? '' : n.ten_dang_nhap}">`, { goi: 'Email hoặc số điện thoại' })}
          ${n.co_mk ? html`<label class="kiem ca"><input type="checkbox" name="giu_mk" checked>Giữ mật khẩu người này đang dùng</label>` : ''}<div class="ca" data-mk-moi>${o('Mật khẩu mới', html`<input name="mat_khau" type="text" autocomplete="off">`, { goi: 'Ít nhất 8 ký tự' })}</div></div>`);
      oMk(); nutGop();
    };
    /* Người đã có hồ sơ trong dự án thì không nối thêm được, chỉ gộp */
    const nutGop = () => {
      const t = taiKhoan.find(x => x.id === +$('[name=tai_khoan_id]', d)?.value), h = $('[data-gop]', d); $('footer .chinh', d).textContent = t?.ho_so ? 'Gộp hồ sơ' : 'Xác nhận nối';
      h.hidden = !t?.ho_so; if (t?.ho_so) h.textContent = `${t.ten} đã có hồ sơ ${t.ho_so.vai_tro} ở dự án này. Nếu là cùng một người, khách và việc của hồ sơ cũ sẽ chuyển sang hồ sơ đó, hồ sơ cũ bị khóa.`;
    };
    on(d, 'change', '[name=tai_khoan_id]', nutGop); on(d, 'change', '[name=cach]', doi); on(d, 'change', '[name=giu_mk]', oMk); doi();
  };

  App.page('nhan-su', {
    ten: 'Tài khoản', icon: 'khoa',
    async render(el, q) {
      D = await api.get('/tt/api/nhan-su');
      const tab = q.tab === 'cu' ? 'cu' : 'tk', soCu = D.du_an.reduce((a, p) => a + p.chua_noi, 0), lai = () => App.lamMoi();
      ve(el, html`<div class="dau"><h1>Tài khoản</h1>${soCu || tab === 'cu' ? html`<div class="tab ns-tab"><button type="button" data-tab="tk" aria-pressed="${tab === 'tk'}">Tài khoản ${dem(D.ds.length)}</button><button type="button" data-tab="cu" aria-pressed="${tab === 'cu'}">Hồ sơ cũ chưa nối ${soCu ? html`<em class="ns-dem so">${soCu}</em>` : ''}</button></div>` : ''}<button type="button" class="nut" data-vai aria-label="Vai nào làm gì">${icon('khoa')}<span class="ns-dai">Vai nào làm gì</span></button><button type="button" class="nut chinh" data-them>${icon('them')}Thêm người</button></div><div data-than></div>`);
      const than = $('[data-than]', el);
      on(el, 'click', '[data-them]', () => hopNguoi(null, lai)); on(el, 'click', '[data-vai]', () => NS.bangVai());
      on(el, 'click', '[data-tab]', b => App.diToi('nhan-su', b.dataset.tab === 'cu' ? { tab: 'cu' } : {}));
      if (tab === 'cu') {
        const ds = await Promise.all(D.du_an.filter(p => p.chua_noi).map(async p => ({ p, ...await api.get('/tt/api/nhan-su/cu', { ma: p.ma }).catch(e => ({ loi: e.message, ds: [] })) })));
        const tat = D.du_an.filter(p => p.loi);
        /* Trùng tên hoặc tên đăng nhập với một tài khoản đang có hồ sơ khác ở dự án này: rất có thể là một người */
        const trung = (k, tk) => (tk || []).find(t => t.ho_so?.dung && (goiTen(t.ten).join(' ') === goiTen(k.ten).join(' ') || (k.ten_dang_nhap && t.ten_dang_nhap === k.ten_dang_nhap)));
        ve(than, html`${tat.length ? html`<p class="nhac vang tt-duoi">${tat.map(p => p.loi).join('. ')}, chưa xem được hồ sơ ở đó.</p>` : ''}${ds.length ? html`<p class="mo tt-duoi">Đây là hồ sơ nhân viên tạo trong dự án từ trước, chưa gắn với tài khoản đăng nhập nào. Một người có cả hồ sơ cũ và hồ sơ mới thì tên hiện hai lần trong bộ lọc nhân viên: bấm Gộp để chỉ còn một. Người chưa có tài khoản thì bấm Nối.</p>
          ${ds.map(({ p, ds: n, loi, tai_khoan: tk }) => html`<section class="khoi"><div class="khoi-dau"><h2 class="co-dd">${ttLogo(p)}<span>${p.ten} ${dem(n.length)}</span></h2></div>
          ${loi ? html`<p class="nhac do">${loi}</p>` : html`<ul class="ns-da ns-cu">${n.map(k => { const t = trung(k, tk); return html`<li><div class="co-dd">${chuDau(k.ten, '', k)}<div><b>${k.ten}</b><small class="mo">${[k.vai_tro, k.ten_dang_nhap, k.so_khach && fmt.so(k.so_khach) + ' khách'].filter(Boolean).join(' · ')}</small>
              ${t ? html`<small class="ns-trung">Trùng với tài khoản ${t.ten} (${t.ten_dang_nhap}), đang dùng hồ sơ ${t.ho_so.vai_tro}${t.ho_so.so_khach ? `, giữ ${fmt.so(t.ho_so.so_khach)} khách` : ''}</small>` : ''}</div></div>
            ${k.chi_chu ? html`<span class="mo nho-chu">Chủ hệ thống nối</span>` : html`<div class="nhom-nut">${t ? html`<button type="button" class="nut be chinh" data-gop="${p.ma}:${k.id}:${t.id}">Đây là cùng một người, gộp</button>` : ''}<button type="button" class="nut be" data-noi="${p.ma}:${k.id}">${t ? 'Người khác, nối riêng' : 'Nối'}</button></div>`}</li>`; })}</ul>`}</section>`)}`
          : html`<div class="khoi">${trong('Mọi hồ sơ đã được nối', 'Ai cũng đăng nhập được bằng một tài khoản chung.')}</div>`}`);
        on(than, 'click', '[data-gop]', b => App.lam(b, async () => { const [ma, id, tid] = b.dataset.gop.split(':'), k = ds.find(x => x.p.ma === ma); if (await gop(ma, k.ds.find(n => n.id === +id), k.tai_khoan.find(t => t.id === +tid))) lai(); }));
        on(than, 'click', '[data-noi]', b => { const [ma, id] = b.dataset.noi.split(':'), k = ds.find(x => x.p.ma === ma); noi(ma, k.ds.find(n => n.id === +id), k.tai_khoan, lai); });
        return;
      }
      ve(than, html`<div data-o-tk></div><div class="loc"><input type="search" name="tim" placeholder="Tìm tên, tên đăng nhập" aria-label="Tìm nhân viên">${chon('da', D.du_an.map(p => [p.ma, p.ten]), '', { rong: 'Tất cả dự án', nhan: 'Dự án' })}${chon('cu', [['1', 'Tên đăng nhập kiểu cũ']], '', { rong: 'Tất cả tên đăng nhập', nhan: 'Tên đăng nhập' })}</div><div class="bang the" data-ds></div>`);
      /* Mỗi tài khoản thuộc đúng một ô: đang dùng, bỏ lâu, chưa vào, đã khóa. Số trên ô theo dự án và chữ đang tìm */
      const moc = congNgay(homNay(), -7), nhomTK = x => !x.hoat_dong ? 'khoa' : !x.vao_luc ? 'chua' : x.vao_luc.slice(0, 10) > moc ? 'dang' : 'lau', O_TK = [['', 'Tất cả', 'khach', 'xanh', 'tài khoản'], ['dang', 'Đang dùng', 'xong', 'la', 'vào trong 7 ngày'], ['lau', 'Lâu chưa vào', 'dong_ho', 'cam', 'từ 7 ngày trở lên'], ['chua', 'Chưa vào lần nào', 'canh', 'do', 'nhắc đăng nhập'], ['khoa', 'Đã khóa', 'khoa', 'xam', 'không vào được']];
      let xem = '';
      const loc = () => {
        const f = App.form($('.loc', than)), t = goiTen(f.tim).join(' '), co = D.ds.filter(x => (!t || (goiTen(x.ten).join(' ') + ' ' + x.ten_dang_nhap + ' ' + x.email).includes(t)) && (!f.cu || (x.kieu_cu && x.hoat_dong)) && (!f.da || x.du_an.some(v => v.ma === f.da)));
        ve($('[data-o-tk]', than), Tam.nhom({ thuoc: 'data-nhom-tk', dang: xem, nhan: 'Lọc tài khoản', ds: O_TK.map(([k, ten, i, mau, phu]) => { const n = k ? co.filter(x => nhomTK(x) === k).length : co.length; return { khoa: k, ten, icon: i, mau: n ? mau : 'xam', so: n, phu }; }) }));
        return co.filter(x => !xem || nhomTK(x) === xem);
      };
      const doi = App.chiaTrang($('[data-ds]', than), loc(), ds => ds.length ? html`<table><thead><tr><th>Người</th><th>Vai hệ thống</th><th>Dự án và vai trò</th><th>Vào gần nhất</th><th></th></tr></thead><tbody>${ds.map(t => html`<tr data-id="${t.id}" ${t.hoat_dong ? '' : html`class="ns-tat" tabindex="0" data-enter`}>
        <td class="dau-the"><div class="co-dd">${chuDau(t.ten, '', t)}<div><b>${t.ten}</b><small>${t.ten_dang_nhap}</small>${t.kieu_cu && t.hoat_dong && t.sua ? html`<small class="mo">Nên đổi sang email hoặc số điện thoại</small>` : ''}</div></div></td><td class="${!t.hoat_dong || !MAU_VAI[t.vai_he_thong] ? 'bo-dd' : 'goc-the'}">${MAU_VAI[t.vai_he_thong] ? html`<span class="tt ${MAU_VAI[t.vai_he_thong]}">${vaiHT(t.vai_he_thong)}</span>` : html`<span class="mo">${vaiHT(t.vai_he_thong)}</span>`}</td>
        <td class="ca-dong"><div class="ns-chip">${t.du_an.length ? t.du_an.map(v => html`<span class="${v.khoa ? 'ns-loi' : ''}" title="${v.khoa ? 'Hồ sơ đang khóa trong dự án' : ''}">${da(v.ma).logo ? html`<img class="logo-da" src="${da(v.ma).logo}" alt="">` : ''}<b>${da(v.ma).ten}</b> ${tenVai(v)}${v.khoa ? ', đang khóa' : ''}</span>`) : html`<i class="mo">Chưa vào dự án nào</i>`}</div></td>
        <td class="so mo bo-dd">${t.vao_luc ? fmt.gio(t.vao_luc) : 'Chưa vào'}</td><td class="${t.hoat_dong ? 'bo-dd' : 'goc-the'} phai-chu">${t.hoat_dong ? html`<button type="button" class="nut be">${t.sua ? 'Sửa' : 'Xem'}</button>` : html`<span class="tt dung">Đã khóa</span>${conKhach(t) ? html`<small class="qua-han">Còn ${fmt.so(conKhach(t))} khách chưa chia</small>` : ''}`}</td></tr>`)}</tbody></table>` : trong('Không có ai khớp', 'Thử bỏ bớt điều kiện lọc.'));
      const locLai = () => doi(loc());
      on(than, 'input', '[name=tim]', tre(locLai, 120)); on(than, 'change', '.loc select', locLai); on(than, 'click', '[data-nhom-tk]', b => { xem = b.dataset.nhomTk; locLai(); });
      on(than, 'click', 'tr[data-id]', r => hopNguoi(D.ds.find(t => t.id === +r.dataset.id), lai));
      const mo = D.ds.find(t => t.id === +q.id);
      if (mo) { history.replaceState(null, '', '#nhan-su'); setTimeout(() => hopNguoi(mo, lai)); }
    },
  });
})();
