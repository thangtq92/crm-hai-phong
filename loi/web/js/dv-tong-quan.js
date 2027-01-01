'use strict';
/* Tổng quan dự án Dịch vụ: sức khỏe dự án kèm lý do, việc cần làm ngay, chiến dịch, bài tuần này, chỉ số, ai đang giữ việc. Mức đánh giá do máy chủ tính (dv_suc.py). Trùng mã màn 'dashboard' để đường dẫn chung vẫn đúng */
(() => {
  const pt = (a, b) => b ? Math.round(a / b * 100) : 0;
  const giaiDoan = g => { const nay = homNay(), dang = g.tu && g.den && g.tu <= nay && nay <= g.den; return html`<li><a href="#ke-hoach?gd=${g.id}"><span><b>${g.ten}</b>${dang ? html`<em class="dv-dang">Đang chạy</em>` : ''}<small>${g.tu || g.den ? `${fmt.ngay(g.tu) || '…'} đến ${fmt.ngay(g.den) || '…'}` : 'Chưa đặt ngày'}</small></span>
    <span class="dv-thanh"><i style="width:${pt(g.xong, g.tong)}%"></i></span><span class="so">${g.xong}/${g.tong}${g.tre ? html`<small class="qua-han">${g.tre} trễ</small>` : ''}</span></a></li>`; };
  const bam = h => h.nut.filter(v => ['duyet', 'khach_duyet'].includes(v) || v === 'gui' && DvCung.la(h, App.me.id));
  const ds1 = (ten, i, ds, href, rong) => Tam.the({ icon: i, ten, nut: ds.length ? html`<a href="${href}">Xem hết</a>` : '' }, ds.length ? html`<ul class="dv-gon">${ds.map(h => html`<li data-dv-mo="${h.id}"><div><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${[DvCung.chu(h), h.gd].filter(Boolean).join(' · ')}</small></div><span>${bam(h).length ? Dv.nutViec(h, bam(h)) : Dv.han(h)}</span></li>`)}</ul>` : html`<p class="mo">${rong}</p>`);
  const ICON = { tien_do: 'bieudo', tre: 'dong_ho', nguoi: 'nguoi', cho: 'xong', kpi: 'dich', cd: 'loa', bai: 'lich', rui_ro: 'canh' };
  const HINH = { la: ['Tốt', '#1c9a6c'], cam: ['Để ý', '#e2852a'], do: ['Nguy', '#cf4a3f'], xam: ['–', 'var(--lam-602)'] };

  /* Sức khỏe dự án: kết luận, ba lý do nặng nhất, rồi từng phần bấm tới được */
  const suc = (k, d) => html`<section class="tm-the mk-suc ${k.muc}"><div class="mk-suc-chinh"><div class="mk-suc-vong">${Tam.vong({ pt: pt(d.xong, d.tong), so: pt(d.xong, d.tong) + '%', chu: `${d.xong}/${d.tong} xong`, mau: HINH[k.muc][1] })}</div><div><small>Sức khỏe dự án</small><h2>${k.chu}</h2>${k.vi_sao.length ? html`<ul>${k.vi_sao.map(v => html`<li>${v[0].toUpperCase() + v.slice(1)}</li>`)}</ul>` : html`<p class="mo">${k.muc === 'la' ? 'Không có phần nào phải để ý.' : 'Đặt hạn cho hạng mục và mục tiêu cho chỉ số để CRM đánh giá được.'}</p>`}</div></div>
    <div class="mk-suc-phan">${k.phan.map(p => html`<a class="${p.muc}" href="${p.href}"><span>${icon(ICON[p.khoa])}${p.ten}<i title="${HINH[p.muc][0]}"></i></span><b class="so">${p.so}</b><small>${p.ly_do}</small></a>`)}</div></section>`;
  const canLam = ds => ds.length ? Tam.the({ icon: 'viec', ten: 'Cần làm ngay' }, html`<ul class="dv-gon dv-can">${ds.map(v => html`<li><i class="o-icon">${icon(v.icon)}</i><div><b><span class="so">${v.so}</span> ${v.ten}</b><small class="mo">${v.phu}</small></div><span><a class="nut" href="${v.href}">${v.nut}</a></span></li>`)}</ul>`) : '';
  const tuan = k => { const THU = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'], nay = homNay(); return Tam.the({ icon: 'lich', ten: 'Bài tuần này', nut: html`<a href="#lich-noi-dung">Mở lịch</a>` }, k.bai.length ? html`<div class="mk-tuan">${THU.map((t, i) => { const n = congNgay(k.tu, i), ds = k.bai.filter(b => b.ngay === n); return html`<div class="${n === nay ? 'nay' : ''} ${ds.length ? '' : 'rong'}"><header><b>${t}</b><small class="so">${Mk.ngay(n)}</small></header>${ds.map(b => html`<button type="button" class="mk-vien t${b.tt} ${b.tre ? 'tre' : ''}" data-bai="${b.id}" title="${b.ten}, ${Mk.TT_BAI[b.tt].toLowerCase()}">${Mk.o1(b.kenh)}<span>${b.ten}</span></button>`)}</div>`; })}</div>` : html`<p class="mo">Tuần này chưa có bài nào trong lịch.</p>`, 'mk-tuan-the'); };
  const chienDich = ds => ds.length ? Tam.the({ icon: 'loa', ten: 'Chiến dịch đang chạy', nut: html`<a href="#chien-dich">Xem hết</a>` }, html`<ul class="mk-cd-gon">${ds.map(c => html`<li><a href="#chien-dich?mo=${c.id}"><span class="mk-dong"><b>${c.ten}</b><small class="so">${c.dat == null ? 'chưa có kết quả' : `đạt ${c.dat}%`}</small></span>${Mk.thanh(c.dat, c.muc_do === 'xam' ? 'xanh' : c.muc_do, c.thoi_gian)}<small class="mo">${c.ly_do || Mk.khoang(c.tu, c.den)}</small></a></li>`)}</ul><p class="mk-chu-vach"><i></i>Vạch đứng là phần thời gian đã qua</p>`) : '';
  const chiSo = ds => { const co = ds.filter(k => k.muc != null || k.thuc != null); return co.length ? Tam.the({ icon: 'dich', ten: 'Chỉ số tháng này', nut: html`<a href="#kpi">Xem hết</a>` }, html`<ul class="mk-kpi-gon">${co.slice(0, 6).map(k => html`<li><span>${k.ten}</span><b class="so">${k.thuc == null ? '–' : Mk.so(k.thuc, k.don_vi === 'đồng' ? 'đồng' : '')}</b>${Mk.thanh(k.dat, k.muc_do === 'xam' ? 'xanh' : k.muc_do, k.can)}<small class="${k.muc_do}">${k.chu}</small></li>`)}</ul>`) : ''; };

  /* Điểm mù: máy chủ xếp sẵn, đã bỏ phần người này không có quyền. Điện thoại hiện ba dòng, máy tính năm dòng, còn lại sau nút Xem thêm */
  const MU = { do: 'Gấp', cam: 'Để ý', xam: 'Chưa đo được' };
  let muCu = {}; /* kết quả lần soi trước, chỉ dùng lại cho đúng người đang đăng nhập */
  const diemMu = (m, het) => {
    if (!m) return '';
    if (m.loi) return html`<p class="tm-the dm-khong">${icon('canh')}Chưa tải được phần Điểm mù. Tải lại trang để thử lại.</p>`;
    if (!m.ds.length) return html`<p class="tm-the dm-khong tot">${icon('xong')}Chưa thấy điểm mù</p>`;
    const dt = matchMedia('(max-width: 860px)').matches, n = dt ? 3 : m.hien, con = m.ds.length - n, them = con > 0 ? html`<button type="button" data-mu-het aria-expanded="${String(!!het)}">${het ? 'Thu gọn' : `Xem thêm ${con}`}</button>` : '';
    return html`<section class="tm-the dm-khoi ${het ? 'het' : ''}" aria-labelledby="dm-ten"><header><h2 id="dm-ten">Điểm mù</h2><p>${Object.keys(MU).filter(k => m.so[k]).map(k => html`<span class="${k}"><i></i>${m.so[k]} ${MU[k].toLowerCase()}</span>`)}</p>${dt ? '' : them}</header>
      <ul>${(het ? m.ds : m.ds.slice(0, n)).map(d => html`<li><a class="${d.muc}" href="${d.duong}"><i title="${MU[d.muc]}"></i><span><b>${d.chu}</b><small>${d.vi_sao}</small></span><em>${d.nen}</em>${icon('phai')}</a></li>`)}</ul>${dt ? them : ''}</section>`;
  };

  App.page('dashboard', {
    ten: 'Tổng quan', icon: 'bieudo',
    async render(el) {
      const hoi = api.get('/api/dv/diem-mu').then(r => r.mu, () => ({ loi: true })), d = await api.get('/api/dv/tong'), k = d.dk, moi = !d.tong && !k.cd.length && !k.bai.length, giao = App.co('hm_giao');
      const nguoi = d.nguoi.map(n => ({ khoa: n.id || n.ngoai, ten: n.id ? App.tenNV(n.id) : n.ngoai || 'Chưa giao', phu: `${n.so} ${n.id ? 'đang làm chính' : 'đang mở'}${n.tre ? `, ${n.tre} trễ` : ''}`, hinh: n.id ? ddNV(n.id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`, href: `#ke-hoach?tt=mo&lam=${n.id ? 'c' + n.id : n.ngoai ? 'n' + encodeURIComponent(n.ngoai) : 'chua'}` }));
      ve(el, html`<div class="dau"><div><h1>${d.xem_het ? 'Tổng quan' : 'Việc của tôi ở dự án'}</h1><p class="mo">Khách hàng: ${Dv.khach()}</p></div>${giao ? html`<div class="nhom-nut"><a class="nut" href="#bao-cao-tuan">${icon('lich')}Báo cáo tuần</a><button type="button" class="nut chinh" data-them>${icon('them')}Thêm hạng mục</button></div>` : ''}</div>
        ${moi ? trong(d.xem_het ? 'Chưa có hạng mục nào' : 'Bạn chưa được giao hạng mục nào', d.xem_het ? 'Thêm hạng mục đầu tiên, hoặc lấy kế hoạch marketing có sẵn rồi sửa.' : 'Khi được giao, việc hiện ở đây và ở Việc của tôi.', giao ? html`<button type="button" class="nut" data-mau>${icon('chep')}Dùng kế hoạch mẫu</button>` : '') : html`${k.muc ? suc(k, d) : Tam.nhom({ nhan: 'Tình trạng', ds: [
          { khoa: 'lam', ten: 'Đang làm', so: d.lam, icon: 'viec', mau: 'xanh', href: '#ke-hoach?tt=dang' }, { khoa: 'hp', ten: 'Chờ Hải Phong', so: d.cho_hp, icon: 'dong_ho', mau: 'cam', href: '#cho-duyet' }, { khoa: 'kh', ten: `Chờ ${Dv.khach()}`, so: d.cho_khach, icon: 'khach', mau: 'tim', href: '#cho-duyet?tab=khach' }, { khoa: 'tre', ten: 'Trễ hạn', so: d.tre, icon: 'canh', mau: d.tre ? 'do' : 'xam', href: '#ke-hoach?tt=tre' }] })}
        <div data-mu>${muCu.ai !== App.me.id ? d.xem_het ? html`<p class="tm-the dm-khong cho">Đang soi điểm mù</p>` : '' : diemMu(muCu.m)}</div>
        ${App.duocVao('lich-noi-dung') && (k.bai.length || d.xem_het) ? tuan(k) : ''}
        <div class="dv-tq"><div>${canLam(k.viec)}${d.cho_hp ? ds1('Chờ Hải Phong duyệt', 'dong_ho', d.cho_hp_ds, '#cho-duyet', '') : ''}${d.cho_khach ? ds1(`Chờ ${Dv.khach()} duyệt`, 'khach', d.cho_khach_ds, '#cho-duyet?tab=khach', '') : ''}${d.tre_ds.length ? ds1('Trễ hạn, chưa gửi duyệt', 'canh', d.tre_ds, '#ke-hoach?tt=tre', '') : ''}${ds1('Sắp tới hạn', 'lich', d.sap_ds, '#ke-hoach?tt=dang', 'Không có hạng mục nào sắp tới hạn.')}</div>
          <div>${chienDich(k.cd)}${chiSo(k.kpi)}${d.gd.length ? Tam.the({ icon: 'bieudo', ten: 'Tiến độ từng giai đoạn', phu: `${d.tong - d.xong} hạng mục còn mở` }, html`<ul class="dv-gd">${d.gd.map(giaiDoan)}</ul>`) : ''}${d.xem_het && nguoi.length ? Tam.hang({ icon: 'nguoi', ten: 'Ai đang giữ việc', ds: nguoi, nut: html`<a href="#doi-ngu">Xem đội ngũ</a>` }) : ''}</div></div>`}`);
      const co = [...d.cho_hp_ds, ...d.cho_khach_ds, ...d.tre_ds, ...d.sap_ds];
      Dv.gan(el, id => co.find(h => h.id === id));
      on(el, 'click', '[data-them]', () => Dv.sua());
      /* Soi cả dự án lâu hơn phần còn lại nên vẽ sau, không bắt cả màn chờ. Lần vẽ lại dùng tạm kết quả trước để màn không nhảy */
      hoi.then(m => { muCu = { ai: App.me.id, m }; const noi = $('[data-mu]', el); if (noi) ve(noi, diemMu(m)); });
      on(el, 'click', '[data-mu-het]', b => { ve($('[data-mu]', el), diemMu(muCu.m, b.getAttribute('aria-expanded') !== 'true')); $('[data-mu-het]', el)?.focus(); });
      on(el, 'click', '[data-mau]', () => App.keMau());
      on(el, 'click', '[data-bai]', b => App.moBai(+b.dataset.bai));
    },
  });
})();
