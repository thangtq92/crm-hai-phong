'use strict';
/* Kết nối: lấy đơn từ POS Cake. Khóa chỉ gửi đi một chiều, máy chủ chỉ trả lại 4 ký tự cuối */
(() => {
  const G = '/api/nguon/pancake', KHONG_THEO = '-';
  const NGAY = [[0, 'Chỉ đơn từ bây giờ'], [7, '7 ngày'], [30, '30 ngày'], [90, '90 ngày'], [180, '6 tháng'], [365, '1 năm']];
  const CHIA = [['page', 'Theo Page'], ['nguon', 'Theo nguồn đơn'], ['kho', 'Theo kho']];
  /* Bật, tắt kết nối làm đổi nút lên đơn ở các màn khác nên tải lại cả dữ liệu chung */
  const moiHet = async () => { await App.taiMeta(); App.lamMoi(); };
  const choDay = () => App.meta.du_an.ket_noi?.pancake?.day === true; /* dự án được đẩy đơn từ CRM sang POS Cake */
  let cho = 0; /* hẹn giờ xem lại khi đang lấy đơn */
  let nhay = false; /* vừa bấm một việc cần làm: vẽ xong thì cuộn tới bảng của việc đó */
  const toiTab = el => { nhay = false; $('[data-duoi]', el)?.scrollIntoView({ block: 'start', behavior: 'smooth' }); };

  App.page('ket-noi', {
    ten: 'Kết nối', icon: 'tai', nhom: 'Kết nối và cài đặt', quyen: ['cd_du_lieu'],
    async render(el, q) {
      clearTimeout(cho);
      const d = await api.get(G);
      ve(el, html`<div class="ket-noi"><div class="dau"><h1>Kết nối</h1><div class="nhom-nut">${choDay() ? html`<a class="nut" href="#dong-bo">Đồng bộ POS</a>` : ''}${d.bat ? html`<button type="button" class="nut-icon" data-them aria-label="Thao tác với kết nối">${icon('ba_cham')}</button>` : ''}</div></div>
        ${d.thu ? html`<p class="nhac do" role="alert">${icon('canh')}<span>Đây là bản xem thử, đơn trong này là mẫu. Đừng dán khóa POS Cake thật vào đây.</span></p>` : ''}
        <div data-tren></div><div data-duoi></div></div>`);
      on(el, 'click', '[data-ngay]', b => App.lam(b, async () => { await api.post(G + '/ngay', { ca_kho: true }); b.disabled = true; setTimeout(moiHet, 700); }));
      on(el, 'click', '[data-them]', b => App.menu(b, [{ ten: 'Đối chiếu lại 7 ngày', icon: 'lap', lam: () => App.lam(null, async () => { await api.post(G + '/ngay', { doi_chieu: true, ca_kho: true }); setTimeout(App.lamMoi, 700); }, 'Đang đọc lại 7 ngày') }, ...(d.thu || !App.laChu() ? [] : [{ ten: 'Đổi khóa', icon: 'khoa', lam: doiKhoa }]), { ten: 'Hướng dẫn', icon: 'chat', lam: () => huongDan(d) }, ...(App.co('cd_tien') ? [{ ten: 'Tắt kết nối', icon: 'dong', lam: tat }] : []), ...(App.laChu() ? [{ ten: 'Xóa khóa', icon: 'xoa', do: true, lam: xoaKhoa }] : [])]));
      on(el, 'click', '[data-huong-dan]', () => huongDan(d));
      on(el, 'click', '[data-doi-khoa]', doiKhoa);
      on(el, 'click', '[data-xoa-khoa]', xoaKhoa);
      const tren = $('[data-tren]', el);
      d.bat ? veDang(tren, d) : veCai(tren, d);
      if (d.bat || d.so_don || d.so_can) await veTab($('[data-duoi]', el), d, q);
      on(el, 'click', '.kn-viec a[href^="#ket-noi"]', a => { nhay = true; if (location.hash === a.getAttribute('href')) toiTab(el); });
      if (nhay) setTimeout(() => toiTab(el), 80);
      if (d.chay.dang) cho = setTimeout(() => { if (el.isConnected && !$('dialog[open]') && !el.contains(document.activeElement?.closest('select,input'))) App.lamMoi(); }, 2500);
    },
  });

  /* ---------- Hướng dẫn ---------- */
  function huongDan(d) {
    const buoc = [
      ['Tạo khóa ở POS Cake', html`<p>Vào Cấu hình › Nâng cao › Kết nối bên thứ ba › Webhook/API, tạo khóa mới${d.shop_khai ? html` trong đúng cửa hàng <b class="so">${d.shop_khai}</b>` : ''}.</p>${choDay() ? html`<ul><li><b>Chỉ lấy về:</b> chọn Chỉ đọc.</li><li><b>Muốn đẩy đơn từ CRM sang:</b> cho khóa thêm quyền ghi đơn hàng (tạo, sửa). Các phần khác vẫn chỉ xem.</li></ul><p>Cho xem: đơn hàng, khách hàng, sản phẩm, kho, khuyến mại, thống kê, nhân viên.</p><p>Đặt giới hạn IP, chỉ cho địa chỉ của máy chạy CRM dùng khóa. Khóa ghi được đơn mà lộ thì người khác sửa được đơn của shop.</p>` : html`<p>Chọn <b>Chỉ đọc</b>. Cho xem: đơn hàng, khách hàng, sản phẩm, kho, khuyến mại, thống kê, nhân viên.</p>`}`],
      ['Dán khóa vào CRM', html`<p>Chép khóa, dán vào ô Khóa API ở màn này rồi bấm Lưu khóa. Đang có khóa cũ thì bấm nút ba chấm, chọn Đổi khóa.</p><p class="mo">${choDay() ? 'Người giữ khóa tự dán ở màn này. ' : ''}Đừng gửi khóa qua chat, Zalo, email. Ai có khóa là xem được đơn và khách.</p>`],
      ['Kiểm tra và xem trước', html`<p>Bấm Kiểm tra kết nối, chọn lấy lùi bao nhiêu ngày, rồi bấm Xem trước. CRM chưa ghi gì ở bước này.</p><p>Mở vài đơn ở POS Cake, so mã, trạng thái và tổng tiền với bảng xem trước.</p>`],
      ['Bật kết nối', html`<p>Số khớp thì bấm Bật kết nối. Từ đó đơn tự về ${d.nhip} phút một lần. ${choDay() ? html`Chưa bật đẩy đi thì đơn vẫn lên và sửa ở POS Cake.</p><p>Muốn lên đơn ở CRM thì sang <a href="#dong-bo">màn Đồng bộ POS</a>, bấm Bật đẩy đi.` : 'Đơn chỉ lên và sửa ở POS Cake.'}</p>`],
      ['Làm nốt sau khi bật', html`<p>Tab Nhân viên: nối người ở POS Cake với người trong CRM để tính đúng doanh số.</p><p>Tab Sản phẩm: khớp mẫu nào còn sót. Tab Cần xử lý: đơn chưa vào được CRM và lý do.</p>`]];
    const loi = [['Không nhận khóa, hoặc thiếu quyền', 'Chép lại nguyên khóa. Vẫn lỗi thì mở thêm quyền xem cho khóa.'], ...(choDay() ? [['Lấy về được nhưng không đẩy đơn đi được', 'Khóa đang là chỉ đọc. Mở thêm quyền ghi đơn hàng, hoặc tạo khóa mới rồi Đổi khóa.']] : []), ['Chỉ cho phép một số địa chỉ mạng', 'Thêm địa chỉ của máy chạy CRM vào giới hạn IP của khóa.'], ['Số điện thoại bị che', 'Mở quyền xem khách hàng cho khóa.'], ['Khóa tạm 5 phút', 'Khóa sai nhiều lần. Chờ 5 phút rồi dán lại khóa đúng.']];
    App.modal({ tieuDe: 'Nối POS Cake với CRM', keo: true, rong: 'ket-noi-hd', than: html`<ol class="ket-noi-buoc">${buoc.map(([t, n]) => html`<li><h3>${t}</h3>${n}</li>`)}</ol><h3>Khi gặp lỗi</h3><dl class="ket-noi-loi">${loi.map(([t, n]) => html`<div><dt>${t}</dt><dd>${n}</dd></div>`)}</dl>` });
  }

  /* ---------- Đang bật ---------- */
  const lech = d => (d.doi.ds || []).filter(r => r.so_pos !== r.so_crm || r.tien_pos !== r.tien_crm), nvChua = d => d.nv.filter(v => !v.uid).length;
  /* Việc còn phải làm: [số, chữ, vì sao, đi đâu, màu, hình] */
  const viecCan = d => [[d.so_can, 'đơn chưa vào được CRM', 'Xem lý do, nhập nốt số còn thiếu', '#ket-noi?tab=can', 'do', 'don'], [d.so_trung, 'đơn có thể trùng', 'Chọn gộp hoặc giữ cả hai', '#ket-noi?tab=trung', 'do', 'hai_ben'],
    [d.so_sp, 'món chưa khớp mã', 'Đơn vẫn vào, đủ tiền', '#ket-noi?tab=sp', 'vang', 'hop'], [nvChua(d), 'nhân viên chưa nối', 'Nối để tính đúng doanh số từng người', '#ket-noi?tab=nv', 'vang', 'khach'], [lech(d).length, 'ngày lệch số với POS Cake', 'Xem ngày nào lệch', '#ket-noi?tab=doi', 'vang', 'lich'],
    [d.ngoai_pos, 'mã đang bán không có ở POS Cake', 'Đơn có mã này không đẩy sang được', '#san-pham?loc=ngoai_pos', 'vang', 'hop'], [d.chua_nhap ? 1 : 0, 'POS Cake chưa nhập tồn kho', 'CRM chưa báo được còn hay hết hàng', '', 'vang', 'kho']].filter(v => v[0]);
  function veDang(el, d) {
    const cuoi = d.lan.find(l => l.xong), loi = d.dung || (cuoi?.loi ?? ''), hong = d.phan.filter(p => p.loi).map(p => p.ten), viec = viecCan(d), c = d.chay;
    const lan = cuoi ? `Lấy gần nhất ${fmt.gio(cuoi.xong)}, tự lấy ${d.nhip} phút một lần` : `Chưa lấy lần nào, tự lấy ${d.nhip} phút một lần`;
    const nut = html`<button type="button" class="nut chinh" data-ngay ${c.dang ? 'disabled' : ''}>${icon('lap')}${c.dang ? 'Đang lấy đơn' : 'Lấy ngay'}</button>`;
    ve(el, html`<div class="kn-dau">${App.tinhTrangNoi(c.dang ? { mau: 'dang', ten: 'Đang lấy đơn về', phu: html`<span class="so">${fmt.so(c.da_doc)} trong ${fmt.so(c.tong)} đơn</span>${c.tong ? html`<progress max="${c.tong}" value="${c.da_doc}"></progress>` : ''}${App.luongPos(true)}`, nut }
      : d.dung ? { mau: 'do', ten: 'Đã tạm dừng lấy đơn', phu: html`${loi}. ${d.thu ? '' : html`${App.laChu() ? html`<a href="#" data-doi-khoa>Đổi khóa</a>` : 'Nhờ Chủ hệ thống đổi khóa'}, hoặc bấm Lấy ngay sau khi sửa xong ở POS Cake. `}${lan}`, nut }
      : loi || hong.length ? { mau: 'vang', ten: 'Đang chạy, có chỗ lỗi', phu: `${loi || `Chưa lấy được: ${hong.join(', ')}`}. ${lan}`, nut } : { mau: 'tot', ten: 'Đang chạy tốt', phu: lan, nut })}
      <div class="dai-so">${oSo({ ten: 'Đơn đã lấy về', icon: 'don', so: fmt.so(d.so_don), phu: d.ten_shop, href: '#don' })}
        ${oSo({ ten: 'Sản phẩm từ POS Cake', icon: 'hop', so: fmt.so(d.sp.co), phu: d.sp.co ? [d.sp.khop < d.sp.co ? `${fmt.so(d.sp.khop)} đã vào CRM` : 'Đã vào CRM hết', d.sp.anh ? `${fmt.so(d.sp.anh)} có ảnh` : 'POS Cake chưa có ảnh nào'].join(', ') : 'Chưa lấy được', href: '#san-pham' })}</div></div>
      <div class="o-luoi kn-hai"><section class="khoi r6"><h2>Việc cần làm</h2>${viec.length ? html`<ul class="kn-viec">${viec.map(([n, t, vi, toi, mau, hinh]) => html`<li><${toi ? html`a href="${toi}"` : html`div`}><i class="o-icon ${mau}">${icon(hinh)}</i><span><b>${toi ? `${fmt.so(n)} ` : ''}${t}</b><small>${vi}</small></span>${toi ? icon('phai') : ''}</${toi ? 'a' : 'div'}></li>`)}</ul>` : html`<p class="kn-het">${icon('xong')}Không có việc nào</p>`}</section>
        <section class="khoi r6"><h2>Từng phần dữ liệu</h2><ul class="kn-phan">${d.phan.map(p => html`<li class="${p.loi ? 'loi' : p.luc ? 'tot' : ''}"><i>${icon(p.loi ? 'canh' : p.luc ? 'xong' : 'dong_ho')}</i><span><b>${p.ten}</b><small>${p.loi || (p.luc ? `Đã lấy lúc ${fmt.gio(p.luc)}` : 'Chưa lấy lần nào')}</small></span></li>`)}</ul></section></div>`);
  }

  async function tat(b) {
    if (await App.hoi('Tắt kết nối POS Cake?', { nut: 'Tắt', giaiThich: `CRM thôi lấy đơn mới${App.meta.don_ngoai?.day ? ' và thôi đẩy đơn sang POS Cake' : ''}. Đơn đã lấy về vẫn còn và sửa được ngay trong CRM.${App.meta.don_ngoai?.day ? ' Đơn đang chờ báo Đã xác nhận sẽ bị bỏ, bật lại không tự gửi.' : ''}` }) && await App.lam(b, () => api.post(G + '/tat'), 'Đã tắt kết nối')) await moiHet();
  }
  async function xoaKhoa(b, e) {
    e?.preventDefault?.();
    if (await App.hoiMk('Xóa khóa POS Cake?', { nut: 'Xóa khóa', nguy: true, giaiThich: 'Kết nối cũng tắt theo. Đơn đã lấy về vẫn còn. Muốn khóa hết hiệu lực hẳn, hãy xóa cả ở POS Cake.' }, mat_khau => api.post(G + '/xoa_khoa', { mat_khau }))) { App.toast('Đã xóa khóa'); await moiHet(); }
  }
  const oKhoa = () => o('Khóa API', html`<input type="text" name="khoa" class="o-khoa" autocomplete="off" spellcheck="false" autocapitalize="none" data-1p-ignore data-lpignore="true" placeholder="Dán khóa vào đây">`);
  function doiKhoa(b, e) {
    e?.preventDefault?.();
    App.modal({ tieuDe: 'Đổi khóa POS Cake', rong: 'nho', nut: 'Lưu khóa', than: html`<div class="luoi mot">${oKhoa()}${App.oMk()}</div>`, luu: async f => { await api.post(G + '/khoa', f); App.toast('Đã lưu khóa'); App.lamMoi(); } });
  }

  /* ---------- Cài lần đầu, hoặc đang tắt ---------- */
  const BUOC = ['Dán khóa', 'Kiểm tra', 'Xem trước', 'Bật'];
  const veBuoc = (el, n) => ve($('[data-buoc]', el), html`<ol class="nhap-buoc kn-buoc">${BUOC.map((t, i) => html`<li class="${i + 1 < n ? 'xong' : ''}" ${i + 1 === n ? html`aria-current="step"` : ''}><b>${i + 1 < n ? icon('xong') : i + 1}</b><span>${t}</span></li>`)}</ol>`);
  const nutHD = html`<button type="button" class="nut phu" data-huong-dan>Hướng dẫn</button>`;
  function veCai(el, d) {
    if (d.thu) return ve(el, trong('Bản xem thử không nhận khóa', 'Mở bản nối thật để dán khóa POS Cake.', nutHD));
    if (!d.khoa && !App.laChu()) return ve(el, trong('Chưa nối POS Cake', App.chiChu, nutHD));
    if (!d.khoa) {
      ve(el, html`${App.tinhTrangNoi({ mau: 'tat', ten: 'Chưa nối POS Cake', phu: 'Dán khóa một lần, đơn, sản phẩm và tồn kho tự về CRM', nut: App.luongPos() })}<div data-buoc></div><div class="ket-noi-cai hai"><section class="khoi"><div class="khoi-dau"><h2>Lấy khóa ở POS Cake</h2>${nutHD}</div>
        <ol class="ket-noi-buoc gon"><li>Mở POS Cake, vào Cấu hình › Nâng cao › Kết nối bên thứ ba › Webhook/API.</li><li>Tạo khóa mới, chọn <b>Chỉ đọc</b> và cho xem đơn hàng, khách hàng, sản phẩm, kho, khuyến mại, thống kê, nhân viên.</li>${choDay() ? html`<li>Muốn đẩy đơn từ CRM sang POS Cake thì cho khóa thêm <b>quyền ghi đơn hàng</b>, và giới hạn IP theo địa chỉ máy chạy CRM.</li>` : ''}<li>Chép khóa rồi ${choDay() ? 'tự ' : ''}dán vào ô Khóa API.</li></ol></section>
        <section class="khoi"><h2>Dán khóa vào CRM</h2><form class="ket-noi-hang" novalidate>${oKhoa()}<button class="nut chinh">Lưu khóa</button></form><p class="mo kn-giu">Đừng gửi khóa qua chat, Zalo, email. Ai có khóa là xem được đơn và khách.</p></section></div>`); veBuoc(el, 1);
      $('form', el).addEventListener('submit', async e => {
        e.preventDefault(); const f = e.target, { khoa } = App.form(f); if (!khoa) { $('[name=khoa]', f).focus(); return App.toast('Dán khóa vào ô trước', 'loi'); }
        if (await App.hoiMk('Lưu khóa POS Cake', { nut: 'Lưu khóa', giaiThich: 'CRM hỏi thử POS Cake trước, khóa dùng được mới lưu.' }, mat_khau => api.post(G + '/khoa', { khoa, mat_khau }))) { f.reset(); App.toast('Đã lưu khóa'); App.lamMoi(); }
      });
      return;
    }
    ve(el, html`${App.tinhTrangNoi({ mau: 'tat', ten: 'Đang tắt, CRM không lấy đơn mới', phu: 'Đã có khóa. Kiểm tra, xem trước rồi bật' })}<div data-buoc></div><div class="ket-noi-cai"><section class="khoi"><div class="ket-noi-khoa">${icon('khoa')}<span>Đã lưu khóa, 4 ký tự cuối <b class="so">${d.khoa}</b></span>${App.laChu() ? html`<button type="button" class="nut be" data-doi-khoa>Đổi</button><button type="button" class="nut be" data-xoa-khoa>Xóa</button>` : ''}</div></section>
      <section class="khoi"><div class="khoi-dau"><h2>${d.shop ? 'Bật lại kết nối' : 'Chọn cửa hàng'}</h2><div class="nhom-nut">${nutHD}<button type="button" class="nut chinh" data-kiem>Kiểm tra kết nối</button></div></div><div data-chon><p class="mo">Bấm Kiểm tra kết nối để lấy danh sách cửa hàng.</p></div></section></div>`);
    if (d.so_mau) $('.ket-noi-cai', el).insertAdjacentHTML('afterbegin', String(html`<p class="nhac vang">${icon('canh')}<span>CRM đang có ${fmt.so(d.so_mau)} khách mẫu. <a href="#cai-dat?tab=du-lieu">Xóa dữ liệu mẫu</a> trước, rồi mới bật được kết nối.</span></p>`));
    const vung = $('[data-chon]', el); veBuoc(el, 2);
    on(el, 'click', '[data-kiem]', b => App.lam(b, async () => {
      const { ds } = await api.post(G + '/kiem');
      if (!ds.length) return ve(vung, trong('Khóa này chưa xem được cửa hàng nào', 'Tạo lại khóa trong đúng cửa hàng ở POS Cake.'));
      const khai = d.shop_khai && ds.find(s => s.id === d.shop_khai);
      if (d.shop_khai && !khai) return ve(vung, trong(`Khóa này không mở được cửa hàng ${d.shop_khai}`, `Khóa đang mở: ${ds.map(s => `${s.ten} (${s.id})`).join(', ')}. Tạo lại khóa trong đúng cửa hàng.`));
      ve(vung, html`<form class="ket-noi-hang" novalidate>${o('Cửa hàng', chon('shop', (khai ? [khai] : ds).map(s => [s.id, `${s.ten} (${s.id})`]), d.shop))}${o('Lấy lùi', chon('ngay', NGAY, d.ngay))}${o('Tách cửa hàng', chon('chia', CHIA, d.chia))}<button class="nut">Xem trước</button></form><div data-xem></div>`);
      on(vung, 'change', 'select', () => { ve($('[data-xem]', vung), ''); veBuoc(el, 3); }); veBuoc(el, 3);
    }, 'Kết nối được với POS Cake'));
    on(vung, 'submit', 'form', (f, e) => {
      e.preventDefault();
      const chonDang = App.form(f);
      App.lam($('button', f), async () => { veXem($('[data-xem]', vung), await api.post(G + '/xem', chonDang), chonDang); veBuoc(el, 4); });
    });
  }

  function veXem(el, x, chonDang) {
    ve(el, html`<div class="ket-noi-xem">
      <div><h3>${fmt.so(x.tong)} đơn có cập nhật trong khoảng này</h3><div class="ket-noi-tt">${x.tt.map(([t, n]) => html`<span>${nhanTT(t)}<b class="so">${fmt.so(n)}</b></span>`)}</div>${x.doc < x.tong ? html`<small class="mo">Đếm trên ${fmt.so(x.doc)} đơn mới nhất</small>` : ''}</div>
      ${x.chia[chonDang.chia].length ? html`<div><h3>Đơn theo cửa hàng</h3><div class="ket-noi-tt">${x.chia[chonDang.chia].map(([t, n]) => html`<span>${t}<b class="so">${fmt.so(n)}</b></span>`)}</div><small class="mo">Chưa đúng tên cửa hàng thì đổi ô Tách cửa hàng rồi xem lại</small></div>` : ''}
      ${x.lech ? html`<p class="nhac vang">${icon('canh')}<span>${x.lech} đơn có tổng tiền không khớp tiền thu hộ cộng tiền đã trả: ${x.lech_ma.join(', ')}. Mở các đơn này ở POS Cake xem lại trước khi bật.</span></p>` : ''}
      ${x.mau.length ? html`<div><h3>Đối chiếu thử với POS Cake</h3><div class="bang"><table><thead><tr><th>Mã POS Cake</th><th>Lúc tạo</th><th>Trạng thái</th><th class="phai-chu">Tổng tiền</th></tr></thead><tbody>${x.mau.map(m => html`<tr><td class="so">${m.ma}</td><td class="so">${fmt.gio(m.tao)}</td><td>${nhanTT(m.tt)}</td><td class="phai-chu so">${fmt.tien(m.tong)}</td></tr>`)}</tbody></table></div></div>` : ''}
      ${x.trung ? html`<p class="nhac">${icon('xong')}<span>${fmt.so(x.trung)} đơn đã có sẵn trong CRM. Các đơn này giữ nguyên, chỉ gắn thêm mã POS Cake, không tạo bản thứ hai.</span></p>` : ''}
      ${x.so_sp_chua ? html`<div><h3>${x.so_sp_chua} trong ${x.so_sp} mẫu hàng chưa có trong CRM</h3><p class="mo">${x.sp_chua.slice(0, 6).map(s => s[0]).join(', ')}${x.so_sp_chua > 6 ? '…' : ''}. Bật xong CRM tự lấy danh mục từ POS Cake, còn sót thì khớp tay.</p></div>` : ''}
      ${x.nv_chua.length ? html`<p class="mo">Nhân viên chưa nối: ${x.nv_chua.join(', ')}. Bật xong, ai trùng họ tên với nhân viên CRM thì tự nối, còn lại bạn chọn ở tab Nhân viên.</p>` : ''}
      ${x.che ? html`<p class="nhac vang">${icon('canh')}<span>${x.che} đơn bị che số điện thoại. Mở quyền xem khách hàng cho khóa ở POS Cake để lấy đủ số.</span></p>` : ''}
      ${x.hong ? html`<p class="nhac vang">${icon('canh')}<span>${x.hong} đơn CRM chưa đọc được, sẽ nằm ở mục Cần xử lý.</span></p>` : ''}
      <p class="mo">Chưa ghi gì vào CRM. ${App.meta.du_an.ket_noi?.pancake?.giu_don_cu ? 'Đơn tạo trước lúc bật chỉ lưu làm lịch sử mua: không tính doanh số, không sinh việc gọi.' : 'Đơn tạo trước lúc bật vẫn tính doanh số theo ngày lên đơn, không sinh việc gọi.'}</p>
      ${App.co('cd_tien') ? html`<button type="button" class="nut chinh" data-bat>Bật kết nối</button>` : html`<p class="nhac">${icon('khoa')}<span>${App.chiTien}</span></p>`}</div>`);
    $('[data-bat]', el)?.addEventListener('click', e => App.lam(e.currentTarget, async () => { await api.post(G + '/bat', chonDang); setTimeout(moiHet, 700); }, 'Đã bật, đang lấy đơn về'));
  }

  /* ---------- Cần xử lý, sản phẩm, nhân viên, các lần chạy ---------- */
  async function veTab(el, d, q) {
    const chua = nvChua(d), so = (t, n) => n ? `${t} (${fmt.so(n)})` : t;
    const TAB = [['can', so('Cần xử lý', d.so_can)], ...(d.so_trung ? [['trung', so('Có thể trùng', d.so_trung)]] : []), ['sp', so('Sản phẩm', d.so_sp)], ['nv', so('Nhân viên', chua)], ['doi', so('Đối chiếu', lech(d).length)], ['lan', 'Các lần lấy']];
    const tab = TAB.some(t => t[0] === q.tab) ? q.tab : d.so_can ? 'can' : d.so_sp ? 'sp' : chua ? 'nv' : 'lan';
    ve(el, html`<div class="tab gach">${TAB.map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div><div data-bang></div>`);
    const di = them => App.diToi('ket-noi', { tab, ...(q.moi ? { moi: q.moi } : {}), ...them }), bang = $('[data-bang]', el);
    on(el, 'click', '[data-tab]', b => App.diToi('ket-noi', { tab: b.dataset.tab }));
    if (['can', 'sp', 'trung'].includes(tab)) {
      on(bang, 'click', '.phan-trang [data-trang]', b => di({ trang: b.dataset.trang }));
      on(bang, 'change', '.phan-trang [name=moi]', s => di({ moi: s.value }));
    }
    await { can: veCan, trung: veTrung, sp: veSP, nv: veNV, doi: veDoi, lan: veLan }[tab](bang, d, { trang: +q.trang || 1, moi: +q.moi || 20 });
  }

  async function veCan(el, d, p) {
    const x = await api.get(G + '/can', { trang: p.trang, moi_trang: p.moi });
    ve(el, html`${phanTrang({ tong: x.tong, trang: x.trang, moi: p.moi })}<div class="bang the">${x.ds.length ? html`<table><thead><tr><th>Đơn POS Cake</th><th>Khách</th><th>Vướng gì</th><th class="phai-chu">Tổng tiền</th><th></th></tr></thead><tbody>${x.ds.map((r, i) => html`<tr>
      <td class="dau-the so" data-nhan="Đơn">${r.so}${r.tao ? html`<br><small class="mo">${fmt.ngay(r.tao)}</small>` : ''}</td><td data-nhan="Khách">${r.ten || 'Chưa rõ'}${r.sdt_goc ? html`<br><small class="mo so">${r.sdt_goc}${nhanMang(r.sdt_goc)}</small>` : ''}</td><td data-nhan="Vướng gì">${r.loi}</td><td class="phai-chu so" data-nhan="Tổng tiền">${r.tong == null ? '' : fmt.tien(r.tong)}</td>
      <td class="ca-dong"><div class="nhom-nut">${r.can_sdt ? html`<button type="button" class="nut be" data-so="${i}">Nhập số</button>` : ''}<button type="button" class="nut be phu" data-bo="${i}">Bỏ qua</button></div></td></tr>`)}</tbody></table>`
      : trong('Không có đơn nào vướng', 'Đơn bị che số điện thoại hoặc CRM chưa đọc được sẽ hiện ở đây.')}</div>`);
    const gui = (r, them) => api.post(G + '/xu_ly', { shop: r.shop, ma: r.ma_ngoai, ...them });
    on(el, 'click', '[data-so]', b => {
      const r = x.ds[b.dataset.so];
      App.modal({ tieuDe: `Số điện thoại đơn ${r.so}`, rong: 'nho', nut: 'Đưa đơn vào CRM', than: html`<div class="luoi mot">${o(`Số của ${r.ten || 'khách'}`, html`<input name="phone" type="tel" inputmode="tel" autocomplete="off">`, { goi: 'Xem số đầy đủ của đơn này ở POS Cake' })}</div>`, luu: async f => { await gui(r, f); App.toast('Đơn đã vào CRM'); App.lamMoi(); } });
    });
    on(el, 'click', '[data-bo]', async b => {
      const r = x.ds[b.dataset.bo];
      if (await App.hoi(`Bỏ qua đơn ${r.so}?`, { nut: 'Bỏ qua', giaiThich: 'Đơn này sẽ không vào CRM, kể cả khi POS Cake cập nhật.' }) && await App.lam(b, () => gui(r, { bo_qua: true }))) App.lamMoi();
    });
  }

  /* Đơn POS Cake gần giống một đơn đã nạp từ trước: người quản lý quyết định */
  async function veTrung(el, d, p) {
    const x = await api.get(G + '/trung', { trang: p.trang, moi_trang: p.moi });
    const don = (id, ngay, tien, hang, tt) => html`<b class="so">#${id}</b> <span class="mo so">${fmt.ngay(ngay)}</span><br>${hang}<br><span class="so">${fmt.tien(tien)}</span> ${nhanTT(tt)}`;
    ve(el, html`${phanTrang({ tong: x.tong, trang: x.trang, moi: p.moi })}<div class="bang the">${x.ds.length ? html`<table><thead><tr><th>Khách</th><th>Đơn đã có trong CRM</th><th>Đơn từ POS Cake</th><th></th></tr></thead><tbody>${x.ds.map((r, i) => html`<tr>
      <td class="dau-the" data-nhan="Khách">${r.receiver}<br><small class="mo so">${r.phone}${nhanMang(r.phone)}</small></td><td data-nhan="Đơn đã có">${don(r.cu_id, r.cu_created, r.cu_total, r.cu_hang, r.cu_status)}</td><td data-nhan="Đơn từ POS Cake">${don(r.id, r.created, r.total, r.hang, r.status)}</td>
      <td class="ca-dong"><div class="nhom-nut"><button type="button" class="nut be" data-gop="${i}">Là một đơn</button><button type="button" class="nut be phu" data-hai="${i}">Hai đơn khác nhau</button></div></td></tr>`)}</tbody></table>`
      : trong('Không còn đơn nào nghi trùng', 'Đơn POS Cake gần giống đơn đã nạp từ trước sẽ hiện ở đây.')}</div>`);
    const gui = (r, gop) => api.post(G + '/trung', { id: r.id, cu_id: r.cu_id, gop });
    on(el, 'click', '[data-gop]', async b => {
      const r = x.ds[b.dataset.gop];
      if (await App.hoi(`Gộp đơn #${r.id} vào đơn #${r.cu_id}?`, { nut: 'Gộp', giaiThich: `Đơn #${r.cu_id} được giữ nguyên. Đơn #${r.id} bị bỏ khỏi CRM, đơn ở POS Cake không đổi.` }) && await App.lam(b, () => gui(r, true), 'Đã gộp, giữ một bản')) App.lamMoi();
    });
    on(el, 'click', '[data-hai]', async b => { if (await App.lam(b, () => gui(x.ds[b.dataset.hai], false), 'Đã giữ cả hai đơn')) App.lamMoi(); });
  }

  async function veSP(el, d, p) {
    const x = await api.get(G + '/sp', { trang: p.trang, moi_trang: p.moi });
    const lua = [...x.sp.map(s => [s.ma, s.ten === s.ma ? s.ma : `${s.ten} (${s.ma})`]), [KHONG_THEO, 'Không theo dõi (quà, túi…)']];
    ve(el, html`${phanTrang({ tong: x.tong, trang: x.trang, moi: p.moi })}<div class="bang the">${x.ds.length ? html`<table><thead><tr><th>Sản phẩm ở POS Cake</th><th>Sản phẩm trong CRM</th></tr></thead><tbody>${x.ds.map(r => html`<tr><td class="dau-the">${r.ten}</td><td class="ca-dong" data-sp="${r.ma_ngoai}">${chon('ma', lua, r.ma, { rong: 'Chưa khớp', nhan: `Khớp ${r.ten}` })}</td></tr>`)}</tbody></table>`
      : trong('Chưa có sản phẩm nào', 'Sản phẩm trong đơn POS Cake sẽ hiện ở đây để khớp với CRM.')}</div>`);
    on(el, 'change', '[data-sp] select', s => App.lam(s, async () => {
      const r = await api.post(G + '/sp', { ma_ngoai: s.closest('[data-sp]').dataset.sp, ma: s.value });
      App.toast(!s.value ? 'Đã bỏ khớp' : r.giu_cu ? `Đã đổi cho đơn từ nay về sau${r.so_don ? ` và ${r.so_don} đơn đang chờ` : ''}. Đơn đã vào đủ giữ nguyên` : r.so_don ? `Đã khớp, cập nhật ${r.so_don} đơn` : 'Đã khớp');
    }).then(xong => xong || App.lamMoi()));
  }

  async function veNV(el, d) {
    ve(el, html`<div class="bang the">${d.nv.length ? html`<table><thead><tr><th>Nhân viên ở POS Cake</th><th>Nhân viên trong CRM</th></tr></thead><tbody>${d.nv.map(v => html`<tr><td class="dau-the">${v.ten || 'Không tên'}</td><td class="ca-dong" data-nv="${v.id}">${nvChon('uid', v.uid, { rong: 'Chưa nối', nhan: `Nối ${v.ten}` })}</td></tr>`)}</tbody></table>`
      : trong('Chưa có nhân viên nào', 'Người phụ trách đơn ở POS Cake sẽ hiện ở đây để nối với nhân viên CRM.')}</div>`);
    on(el, 'change', '[data-nv] select', s => App.lam(s, async () => {
      const r = await api.post(G + '/nv', { id: s.closest('[data-nv]').dataset.nv, uid: s.value });
      App.toast(!s.value ? 'Đã bỏ nối' : r.so_don ? `Đã nối, giao ${r.so_don} đơn` : 'Đã nối');
    }).then(xong => xong || App.lamMoi()));
  }

  /* Mỗi đêm so 7 ngày gần nhất. Không tính đơn hủy, đơn hoàn; theo ngày lên đơn */
  async function veDoi(el, d) {
    const ds = d.doi.ds || [], host = document.createElement('div'); el.replaceChildren(host);
    if (!ds.length) return ve(host, trong('Chưa đối chiếu lần nào', 'CRM tự so số đơn và tiền với POS Cake mỗi đêm. Muốn xem ngay, bấm nút ba chấm rồi chọn Đối chiếu lại 7 ngày.'));
    App.chiaTrang(host, ds, t => html`<div class="bang the"><table><thead><tr><th>Ngày lên đơn</th><th class="phai-chu">Đơn POS Cake</th><th class="phai-chu">Đơn CRM</th><th class="phai-chu">Tiền POS Cake</th><th class="phai-chu">Tiền CRM</th><th>Kết quả</th></tr></thead><tbody>${t.map(r => html`<tr>
      <td class="dau-the so">${fmt.ngay(r.ngay)}</td><td class="phai-chu so" data-nhan="Đơn POS Cake">${fmt.so(r.so_pos)}</td><td class="phai-chu so" data-nhan="Đơn CRM">${fmt.so(r.so_crm)}</td><td class="phai-chu so" data-nhan="Tiền POS Cake">${fmt.tien(r.tien_pos)}</td><td class="phai-chu so" data-nhan="Tiền CRM">${fmt.tien(r.tien_crm)}</td>
      <td class="goc-the">${lech(d).includes(r) ? html`<span class="tt xau">Lệch</span>` : html`<span class="tt tot">Khớp</span>`}</td></tr>`)}</tbody></table></div><p class="mo">Bảng này đếm mọi đơn không hủy, không hoàn, gồm cả đơn chưa xác nhận. Tiền là tổng tiền đơn, gồm phí giao. So lần cuối ${fmt.gio(d.doi.luc)}.${App.duocVao('pos-doi-chieu') ? html` <a href="#pos-doi-chieu">Mở Đối chiếu POS</a> để so từng đơn.` : ''}</p>`);
  }

  async function veLan(el, d) {
    const host = document.createElement('div'); el.replaceChildren(host);
    if (!d.lan.length) return ve(host, trong('Chưa lấy lần nào'));
    App.chiaTrang(host, d.lan, ds => html`<div class="bang the"><table><thead><tr><th>Lúc</th><th class="phai-chu">Đơn mới</th><th class="phai-chu">Cập nhật</th><th class="phai-chu">Vướng</th><th>Kết quả</th></tr></thead><tbody>${ds.map(l => html`<tr>
      <td class="dau-the so">${fmt.gio(l.bat_dau)}</td><td class="phai-chu so" data-nhan="Đơn mới">${fmt.so(l.so_moi)}</td><td class="phai-chu so" data-nhan="Cập nhật">${fmt.so(l.so_sua)}</td><td class="phai-chu so" data-nhan="Vướng">${fmt.so(l.so_loi)}</td>
      <td class="ca-dong">${l.loi ? html`<span class="qua-han">${l.loi}</span>` : l.xong ? html`<span class="tt tot">Xong</span>` : d.chay.dang && l === d.lan[0] ? html`<span class="tt dang">Đang lấy</span>` : html`<span class="tt">Bị ngắt giữa chừng</span>`}</td></tr>`)}</tbody></table></div>`);
  }
})();
