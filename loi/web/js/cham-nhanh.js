'use strict';
/* Bắt đầu, tạm dừng, kết thúc làm việc: nút trên thanh đầu và màn xác nhận, dùng chung cho Trung tâm và mọi dự án. Dữ liệu ở Trung tâm (/tt/api/ns/cong).
   Chạy sau khi khung đã hiện. Trung tâm hỏng hoặc chậm thì không hiện gì, không chặn ai làm việc */
(() => {
  const TT = document.documentElement.dataset.ma === 'tt';
  /* Công ty chỉ ghi nhận chấm công trên máy tính. Xét theo loại máy, không theo bề rộng: cửa sổ hẹp trên máy tính vẫn là máy tính.
     iPad và điện thoại bật "Trang cho máy tính" tự khai là Mac hoặc Linux, nhận ra nhờ màn cảm ứng */
  const UA = navigator.userAgent, DI_DONG = App.diDong = /Android|iPhone|iPad|iPod|Mobile/i.test(UA) || navigator.maxTouchPoints > 1 && (/Macintosh/.test(UA) || /Linux/.test(UA) && !/CrOS/.test(UA) && camUng());
  let D = null, ai = null, luc = 0, lech = 0, dangTai = false, dangGui = false, hop = null, lanHong = 0;
  const goi = (duong, than) => TT ? than ? api.post('/tt/api/' + duong, than) : api._goi('/tt/api/' + duong) : trungTam(duong, than);
  const co = () => TT ? App.me?.quyen.includes('cham-cong') : App.duAn?.ns?.includes('cham-cong');
  const di = (man, q = '') => TT ? QT ? App.roi('/?o=1#' + man + q) : (location.hash = '#' + man + q) : App.roi((q ? '/?o=1#' : '/?toi=') + man + q);
  const nhan = d => { if (DI_DONG && d.buoc) d = { ...d, buoc: '' }; D = d; luc = Date.now(); if (d.gio) lech = Date.parse(d.gio) - luc; hien(); xet(); };
  const may = () => new Date(Date.now() + lech), bayGio = () => _iso(may()) + 'T' + may().toTimeString().slice(0, 8);
  const gio = s => s.slice(11, 16), phut = v => [v >= 60 && `${Math.floor(v / 60)} giờ`, (v % 60 || v < 60) && `${v % 60} phút`].filter(Boolean).join(' ');
  const tuLuc = s => Math.max(0, Math.floor((Date.parse(bayGio()) - Date.parse(s)) / 60000));

  /* ---------- Nút trên thanh đầu ---------- */
  const hien = () => {
    /* Trong dự án trên máy tính, nút nằm đầu menu bên trái nên màn nào cũng thấy, kể cả màn không có thanh trên */
    const tren = $('.tren'), oBen = !TT && !dienThoai() ? $('.ben') : null; let cu = $('[data-cham-nhanh]');
    if (cu && !TT && cu.classList.contains('o-ben') !== !!oBen) { cu.remove(); cu = null; }
    if (!tren || !co() || !D?.co_ho_so || D.khong || (D.nghi && !D.vao)) return cu?.remove();
    const b = cu || document.createElement('div'), tt = D.ra ? 'xong' : D.dung ? 'dung' : D.vao ? 'lam' : 'cho';
    b.className = `cn ${tt} ${TT ? 'giua' : oBen ? 'o-ben' : ''}`; b.dataset.chamNhanh = '';
    ve(b, DI_DONG && tt !== 'xong' ? html`<button type="button" class="cn-mot" data-cn="${tt === 'cho' ? 'nhac' : 'menu'}" ${tt === 'cho' ? '' : html`aria-haspopup="menu"`} title="Chấm công trên máy tính">${icon(tt === 'cho' ? 'canh' : 'dong_ho')}<span>${{ cho: 'Chưa chấm công', lam: 'Đang làm', dung: 'Đang tạm dừng' }[tt]}</span></button>`
      : tt === 'xong' ? html`<button type="button" data-cn="menu" aria-haspopup="menu" title="Bắt đầu ${gio(D.vao)}, kết thúc ${gio(D.ra)}"><span class="cn-rong">Đã kết thúc</span><span class="cn-hep">Xong</span> ${gio(D.ra)}</button>`
      : tt === 'cho' ? html`<button type="button" data-cn="vao" title="Bấm khi bạn bắt đầu làm việc hôm nay">Bắt đầu<span class="cn-rong">&nbsp;làm việc</span><i class="chay"></i></button>`
        : tt === 'dung' ? html`<small>${oBen ? 'Dừng' : 'Tạm dừng'} từ ${gio(D.dung)}</small><button type="button" data-cn="tiep" title="Tiếp tục làm việc">Tiếp tục<i class="chay"></i></button>`
          : html`<small>${oBen ? 'Làm' : 'Đang làm'} từ ${gio(D.vao)}${D.ngay !== D.hom_nay ? ' hôm qua' : ''}</small><button type="button" class="cn-rong" data-cn="dung" title="Tạm dừng">Tạm dừng<i class="nghi"></i></button><button type="button" class="cn-rong" data-cn="ra" title="Kết thúc làm việc">Kết thúc<i class="het"></i></button>
            <button type="button" class="cn-hep" data-cn="menu" aria-haspopup="menu">Đang làm${icon('xuong')}</button>`);
    if (cu) return;
    if (TT) tren.insertBefore(b, $('.chi-dd', tren));
    else if (oBen) ($('.ben-dau', oBen) || $('.o-du-an', oBen)).after(b);
    else {
      /* Đứng sát bên trái nhóm nút của thanh trên; nút Thêm khách không tự đẩy ra xa nữa */
      const them = $('#them-khach', tren);
      if (!$('.chip-mau', tren)) b.style.marginLeft = 'auto';
      if (them) them.style.marginLeft = '0';
      tren.insertBefore(b, $('[data-mo-tim]', tren) || $('[data-them-khach]', tren));
    }
    on(b, 'click', '[data-cn]', n => n.dataset.cn === 'menu' ? menu(n) : n.dataset.cn === 'nhac' ? moNhac() : App.cham(n, n.dataset.cn));
  };
  const menu = b => App.menu(b, [...(DI_DONG ? [{ ten: 'Chấm công trên máy tính', icon: 'canh', lam: () => moNhac() }] : D.ra ? [{ ten: 'Kết thúc lại lúc này', icon: 'ra', lam: () => App.cham(null, 'ra') }] : [{ ten: 'Tạm dừng', icon: 'dong_ho', lam: () => App.cham(null, 'dung') }, { ten: 'Kết thúc làm việc', icon: 'ra', lam: () => App.cham(null, 'ra') }]),
    { ten: 'Xin nghỉ', icon: 'lich', lam: () => di('don-tu', '?tao=phep') }, { ten: 'Bảng chấm công của tôi', icon: 'dong_ho', lam: () => di('cham-cong') }]);

  /* ---------- Bấm ---------- */
  const gui = async loai => {
    dangGui = true;
    try {
      const r = await goi('ns/cong/cham', { loai, may: DI_DONG ? 'dt' : 'pc' });
      nhan(r);
      App.toast(r.bao, 'ok', r.muon ? { lau: 7000, nut: [['Gửi đơn đi muộn', () => di('don-tu', `?tao=muon&ngay=${r.ngay}`)]] } : {});
      if (TT && ['cham-cong', 'bang-cong'].includes(App.hien)) App.lamMoi();
    } catch (e) { setTimeout(tai); throw e; } finally { dangGui = false; }
  };
  /* loai: vao | dung | tiep | ra. Bắt đầu thì mở màn xác nhận, kết thúc trước giờ tan thì hỏi lại, tạm dừng và tiếp tục thì làm luôn */
  App.cham = async (nut, loai) => {
    if (!D) return;
    if (DI_DONG) return moNhac();
    if (loai === 'vao') return moVao(false);
    if (loai === 'ra' && !await hoiKetThuc(D)) return;
    return App.lam(nut, () => gui(loai));
  };
  const hoiKetThuc = d => {
    if (!d.ra_tu || bayGio() >= d.ra_tu) return true;
    const som = Date.parse(d.ra_tu) - Date.parse(d.vao) > 600000;
    return App.hoi('Kết thúc làm việc bây giờ?', { nut: 'Kết thúc', huy: 'Làm tiếp', giaiThich: som ? `Ca hôm nay của bạn tới ${gio(d.ra_tu)}, kết thúc lúc này sẽ tính là về sớm. Chỉ nghỉ một lát thì dùng Tạm dừng.` : `Bạn bắt đầu từ ${gio(d.vao)}, mới được ít phút.` });
  };

  /* ---------- Màn xác nhận bắt đầu, màn đang tạm dừng ---------- */
  const dongHo = () => html`<div class="cn-gio so" role="timer"><b data-cn-gio>${bayGio().slice(11, 16)}</b><i>${bayGio().slice(16)}</i></div>`;
  const cauTre = () => {
    if (!D.bat_dau || D.ngay !== D.hom_nay || !D.ca || bayGio().slice(11, 16) >= D.ca.ra) return '';
    const v = tuLuc(`${D.hom_nay}T${D.bat_dau}:00`);
    return v > D.ca.muon_cho ? html`<span class="tt chu-y">Trễ ${phut(v)}</span>` : html`<span class="tt tot">Đúng giờ</span>`;
  };
  const loi = (...ds) => html`<div class="cn-loi">${ds.map(([m, t]) => html`<button type="button" data-loi-khac="${m}">${t}</button>`)}</div>`;
  const mo = (loai, buoc, o) => {
    const d = App.modal({ rong: 'nho cn-hop' + (buoc ? ' cn-buoc' : ''), huy: 'Để sau', ...o });
    /* Bắt buộc thì không đóng được bằng Esc, X hay vuốt; chỉ đi bằng các nút có sẵn */
    if (buoc) d.thuDong = () => { };
    hop = { d, loai, buoc };
    d.addEventListener('close', () => { if (hop?.d === d) hop = null; setTimeout(xet); });
    on(d, 'click', '[data-loi-khac]', async b => {
      const m = b.dataset.loiKhac;
      if (m === 'ra') return App.cham(null, 'ra');
      if (m === 'thoat') { if (await App.lam(b, async () => { await goi('ra', {}); return true; })) TT ? location.href = '/' : App.roi('/'); return; }
      if (TT) d.dong();
      di('don-tu', m === 'nghi' ? '?tao=phep' : m === 'them' ? `?tao=them_gio&ngay=${D.hom_nay}` : `?tao=sua_cong&ngay=${D.hom_nay}`);
    });
    return d;
  };
  const moVao = buoc => {
    if (hop) return;
    const ten = App.me.ten || App.me.name;
    mo('vao', buoc, {
      tieuDe: 'Xác nhận bắt đầu làm việc', nut: 'Bắt đầu làm việc', luu: () => gui('vao'),
      than: html`<div class="cn-than"><p>Chào <b>${ten}</b></p><p class="mo">${thuNgay(D.hom_nay)}</p>${dongHo()}
        <p>${D.ngay === D.hom_nay && D.ca && !D.nghi ? html`<span class="mo">${D.ca.ten} ${D.ca.vao} tới ${D.ca.ra}</span> <span data-cn-tre>${cauTre()}</span>` : html`<span class="mo">Hôm nay không có ca. Muốn tính làm thêm thì gửi đơn Làm thêm giờ.</span>`}</p>
        ${D.chan_mang ? html`<p class="nhac vang">Bạn đang ở ngoài mạng văn phòng nên chưa bắt đầu được. Nối wifi công ty rồi bấm lại.</p>` : D.vp ? '' : html`<p class="mo nho-chu">Bạn đang ở ngoài mạng văn phòng, lần bấm này sẽ ghi như vậy.</p>`}
        ${buoc ? html`<p class="mo nho-chu">Bắt đầu làm việc rồi mới dùng CRM.</p>${loi(D.nghi ? ['them', 'Gửi đơn làm thêm giờ'] : ['nghi', 'Hôm nay tôi nghỉ'], ['quen', 'Tôi quên bấm lúc đến'], ['thoat', 'Đăng xuất'])}` : ''}</div>`,
    });
  };
  const moDung = () => mo('dung', true, {
    tieuDe: 'Đang tạm dừng', nut: 'Tiếp tục làm việc', luu: () => gui('tiep'),
    than: html`<div class="cn-than"><p class="mo">Tạm dừng từ ${gio(D.dung)}</p><div class="cn-gio so"><b data-cn-dem>${phut(tuLuc(D.dung))}</b></div><p class="mo">Bấm tiếp tục khi bạn quay lại làm.</p>${loi(['ra', 'Kết thúc làm việc'], ['thoat', 'Đăng xuất'])}</div>`,
  });
  /* Điện thoại, máy tính bảng: nói rõ là không ghi nhận và chỉ cách làm */
  const moNhac = () => {
    if (hop) return;
    mo('nhac', false, {
      tieuDe: 'Chấm công trên máy tính',
      than: html`<div class="cn-than"><p class="nhac vang">${icon('canh')}<span><b>Chấm công bằng điện thoại, máy tính bảng không được ghi nhận.</b></span></p>
        <p>${D.ra ? `Hôm nay bạn đã kết thúc lúc ${gio(D.ra)}.` : D.dung ? `Bạn đang tạm dừng từ ${gio(D.dung)}. Khi làm tiếp, bấm Tiếp tục trên máy tính.` : D.vao ? `Bạn đang làm từ ${gio(D.vao)}. Trước khi về, bấm Kết thúc trên máy tính.` : 'Bạn chưa bắt đầu làm việc hôm nay. Giờ vào chỉ tính từ lúc bạn bấm trên máy tính.'}</p>
        <p class="mo">Mở <b>${location.host}</b> trên máy tính, đăng nhập rồi bấm${D.vao ? '' : ' Bắt đầu làm việc'}. Trên điện thoại bạn vẫn xem và làm các việc khác bình thường.</p>
        <button type="button" class="nut chinh cn-hieu" data-dong>Đã hiểu</button>${loi(['nghi', 'Xin nghỉ'], ['quen', 'Bổ sung giờ công'])}</div>`,
    });
  };
  /* Mỗi người mỗi ngày tự nhắc một lần, lúc đáng ra phải bắt đầu */
  const tuNhac = () => {
    const k = 'cn-nhac', v = `${App.me.id}.${D.hom_nay}`;
    try { if (localStorage.getItem(k) === v) return; localStorage.setItem(k, v); } catch { return; }
    moNhac();
  };
  /* Có cần chặn màn hình không. Màn Chấm công và Đơn từ luôn mở, để còn xin nghỉ hay bổ sung giờ */
  const xet = () => {
    const man = location.hash.slice(1).split('?')[0] || App.hien, duoc = App.me && co() && D?.co_ho_so && !(TT && !QT && ['cham-cong', 'don-tu'].includes(man)), can = duoc ? D.buoc : '';
    if (hop && (hop.buoc ? hop.loai !== can : hop.loai === 'vao' && D?.vao && !D.ra && D.ngay === D.hom_nay)) { const { d } = hop; hop = null; d.dong(); }
    if (can && !hop) can === 'vao' ? moVao(true) : moDung();
    else if (DI_DONG && duoc && !hop && D.nhac === 'vao') tuNhac();
  };

  const tai = async () => {
    if (dangTai || dangGui || !co()) return;
    dangTai = true;
    try { nhan(await goi('ns/cong/nay?gon=1')); } catch { if (!D) { hien(); if (lanHong++ < 5) setTimeout(tai, 15000); } /* mạng chớp lúc mở trang thì tự hỏi lại, khỏi mất nút cả buổi */ } finally { dangTai = false; }
  };
  /* Hai mục Nhân sự cho menu tài khoản và tấm Thêm. Người chỉ có một dự án vào phần Nhân sự qua đây */
  App.mucNS = () => [...(App.duAn ? [{ ten: 'Trang của tôi', icon: 'nguoi', duong: '/?o=1#trang-toi', lam: () => App.roi('/?o=1#trang-toi') }, { ten: 'Thông báo của tôi', icon: 'chuong', duong: '/?o=1#thong-bao', lam: () => App.roi('/?o=1#thong-bao') }] : []), ...(App.duAn && App.duAn.viec !== false ? [{ ten: 'Việc của tôi, mục tiêu', icon: 'dich', duong: '/?o=1#muc-tieu', lam: () => App.roi('/?o=1#muc-tieu') }] : []), ...[['cham-cong', 'Chấm công', 'dong_ho'], ['don-tu', 'Đơn từ', 'viec']].filter(m => App.duAn?.ns?.includes(m[0])).map(([id, ten, i]) => ({ ten, icon: i, duong: '/?toi=' + id, lam: () => App.roi('/?toi=' + id) })),
    ...(App.duAn?.tong_quan || App.duAn?.nhan_su ? [{ ten: 'Quản trị', icon: 'caidat', duong: '/admin', lam: () => App.roi('/admin') }] : [])];
  App.chamNhanh = () => { if (ai !== App.me?.id) { ai = App.me?.id; D = null; } if (D) hien(); tai(); };
  matchMedia('(max-width: 860px)').addEventListener('change', () => { if (D) hien(); });
  App.nhanCham = nhan; /* màn Chấm công vừa có số mới thì nút trên thanh đổi theo */

  /* Trang mở qua đêm, vừa quay lại, hoặc đã bấm ở thẻ khác: lấy lại trạng thái, không hỏi máy chủ khi trang đang ẩn */
  const xem = cho => { if (App.me && !document.hidden && D && (Date.now() - luc > cho || bayGio().slice(0, 10) !== D.hom_nay)) { luc = Date.now(); tai(); } };
  document.addEventListener('visibilitychange', () => xem(hop ? 1000 : 30000)); setInterval(() => xem(600000), 60000);
  addEventListener('hashchange', () => setTimeout(xet));
  setInterval(() => {
    if (!hop || document.hidden) return;
    const g = $('[data-cn-gio]', hop.d), n = $('[data-cn-dem]', hop.d), t = $('[data-cn-tre]', hop.d), s = bayGio();
    if (g) { g.textContent = s.slice(11, 16); g.nextElementSibling.textContent = s.slice(16); if (s.endsWith(':00')) ve(t || document.createElement('i'), html`${cauTre()}`); }
    if (n && D.dung) n.textContent = phut(tuLuc(D.dung));
  }, 1000);
})();
