'use strict';
/* Việc hôm nay: trả lời "còn bao nhiêu, giờ làm gì trước". Trên cùng là ô đếm theo hạn, việc kế tiếp và phần việc theo loại, dưới là danh sách. Máy chủ xếp thứ tự và chia trang; bộ lọc nằm trên đường dẫn
   (#viec?muc=qua_han&kind=goi&nhom=vip&owner=2&trang=2) nên vẽ lại sau mỗi lần lưu vẫn giữ nguyên chỗ. */
(() => {
  const LOAI = [['goi', 'Gọi điện', 'goi'], ['follow', 'Follow', 'chat'], ['cskh', 'CSKH', 'nguoi'], ['giao', 'Giao hàng', 'xe'], ['su_co', 'Sự cố', 'canh'], ['khac', 'Khác', 'viec']];
  const MUC = [['can_lam', 'Cần làm', 'viec', 'xanh'], ['qua_han', 'Quá hạn', 'canh', 'do'], ['sap_toi', '3 ngày tới', 'lich', 'cam'], ['xong', 'Đã xong', 'xong', 'la']];
  const MAU_LOAI = { goi: 'var(--m1)', follow: '#2d9bc7', cskh: '#1f8f7a', giao: '#e2852a', su_co: '#cf4a3f', khac: 'var(--lam-602)' };
  const NHOM = { den_gio: 'Đến giờ hẹn', su_co: 'Sự cố', qua_han: 'Quá hạn', hom_nay: 'Hôm nay', sap_toi: 'Chưa tới hẹn' };
  const MAU_NHOM = { do: 'xau', cam: 'chu-y', la: 'tot', ngoc: 'moi' }; // màu ô nhóm khách -> màu nhãn trên dòng việc
  const QUA_NHIEU = 5; // từ ngần này việc quá hạn thì nhắc quản lý về sale đó
  const dienThoai = matchMedia('(max-width: 860px)');
  let lucDuyet = 0; // bấm đúp Đồng ý, Từ chối: cú thứ hai rơi trúng phiếu vừa dồn lên thì bỏ qua

  const loaiCua = k => LOAI.find(l => l[0] === k) || LOAI[5];
  const loiNhan = v => v.milestone == null ? '' : ((App.meta.kich_ban[v.kind] || []).find?.(m => m.moc === v.milestone)?.loi || '');
  const tenNhom = v => { const t = hoSo.oNhom(); return t ? hoSo.chu(t, hoSo.gt(v, t.khoa)) : ''; };
  const khachCua = v => ({ id: v.customer_id, name: v.name, phone: v.phone, anh: v.anh, xung_ho: v.xung_ho, o: v.o, status: v.c_status, dnc: v.dnc });
  const muonLienHe = v => [v.consent_channel, v.consent_time && v.consent_time[0].toLowerCase() + v.consent_time.slice(1)].filter(Boolean).join(', ');
  const tong = o => Object.values(o).reduce((a, n) => a + n, 0);

  /* ---------- Một việc ---------- */
  /* Tối đa hai nút, còn lại trong "⋯". Mỗi loại việc một nút chính đúng với việc đó */
  const nutViec = v => {
    const ghi = App.co('ghi'), them = html`<button type="button" class="nut-icon" data-lam="them" aria-label="Thao tác khác với ${v.name}" aria-haspopup="menu">${icon('ba_cham')}</button>`;
    if (v.kind === 'giao' && App.co('don_tao')) return html`<button type="button" class="nut be viec-chinh" data-lam="don">${icon('xe')}${App.meta.don_ngoai ? 'Xem đơn' : 'Cập nhật đơn'}</button>${them}`;
    if (v.kind === 'su_co' || v.kind === 'giao') return html`<button type="button" class="nut be viec-chinh" data-lam="ho-so">Mở hồ sơ</button>${them}`;
    return html`<button type="button" class="nut be viec-chinh" data-lam="goi" aria-label="Gọi ${v.name}">${icon('goi')}<span>Gọi</span></button>
      ${ghi ? html`<button type="button" class="nut be" data-lam="ghi">Ghi<span> kết quả</span></button>` : ''}${them}`;
  };
  /* Nhãn hạn: đỏ là trễ, vàng là đến giờ, xanh đậm là hôm nay, xanh nhạt là sắp tới, xanh lá là xong */
  const hen = (v, muc) => {
    const [mau, chu] = muc === 'xong' ? ['tot', 'Xong ' + v.done_at.slice(11, 16)] : v.due < homNay() ? ['xau', `Trễ ${soNgay(v.due, homNay())} ngày`]
      : v.uu === 'den_gio' ? ['chu-y', 'Đến giờ ' + v.gio] : [v.due === homNay() ? 'dang' : 'moi', v.gio ? 'Hẹn ' + v.gio : hanChu(v.due)];
    return html`<span class="tt so ${mau}" title="Hẹn ${v.gio} ${fmt.ngay(v.due)}">${chu}</span>`;
  };
  const goiAi = v => ({ ten: v.name, id: v.customer_id, viec: ['giao', 'su_co'].includes(v.kind) ? 0 : v.id, dnc: v.dnc });
  /* Nhãn nhóm khách trên dòng việc: nhóm dự án khai, đang lọc nhóm nào thì bớt nhãn đó */
  const nhanNhom = (v, ds = [], bo) => ds.filter(n => n.ma !== bo && v.nhom_kh?.includes(n.ma)).map(n => html`<span class="tt viec-nk ${MAU_NHOM[n.mau] || 'dang'}" title="${n.giai}">${n.ten.replace(/^Khách /, '').replace(/^./, c => c.toUpperCase())}</span>`);
  const dong = (v, muc, caDoi, nk) => {
    const l = loaiCua(v.kind), tien = muonLienHe(v), xong = muc === 'xong';
    const phu = xong ? [v.result || 'Đã xong'] : [v.so_lan_doi >= 2 && `Đã dời ${v.so_lan_doi} lần`, v.c_status, tien && 'Tiện: ' + tien].filter(Boolean);
    return html`<li class="viec-dong ${xong ? 'viec-da-xong' : ''}" data-viec="${v.id}">
      <span class="viec-mat" title="${l[1]}">${ddKhach(v)}<i class="viec-loai viec-l-${v.kind}">${icon(xong ? 'xong' : l[2])}</i></span>
      <div class="viec-khach">${tenGoi(html`<button type="button" class="viec-ten" data-lam="ho-so">${v.name}</button>`, v.phone, goiAi(v))}<span class="so mo">${soMang(v.phone, goiAi(v))}</span></div>
      <div class="viec-gi"><div><b title="${v.title}">${v.title}</b>${v.muc ? html`<span class="tt ${v.muc === 'Nhẹ' ? 'chu-y' : 'xau'}">${v.muc}</span>` : ''}${nk ? nhanNhom(v, nk.ds, nk.dang) : ''}</div><small class="mo" title="${tenNhom(v)}">${phu.join(' · ')}</small></div>
      <div class="viec-han">${hen(v, muc)}${caDoi ? html`<small class="mo viec-ai">${ddNV(v.owner_id)}<span>${v.owner_name || 'Chưa giao'}</span></small>` : ''}</div>
      ${xong ? '' : html`<div class="viec-nut">${nutViec(v)}</div>`}</li>`;
  };
  const danhSach = (d, muc, caDoi, ke, kind, nhom) => {
    /* Việc kế tiếp đã đứng riêng ở trên: chỉ bớt khi nó thuộc mục và loại đang xem */
    const bot = k => ke?.uu === k && (!kind || ke.kind === kind) && (muc === 'can_lam' || ke.due < homNay());
    const khoa = v => muc === 'xong' ? '' : muc === 'sap_toi' ? v.due : v.uu;
    const ten = k => muc === 'sap_toi' ? html`${thuNgay(k).replace(/\/\d{4}$/, '')}` : html`${NHOM[k]} ${dem(d.uu[k] - bot(k))}`;
    let cu = '';
    return html`<ul class="viec-ds ${caDoi ? 'viec-ca-doi' : ''}">${d.ds.filter(v => v.id !== ke?.id).map(v => {
      const k = khoa(v), moi = k !== cu; cu = k;
      return html`${moi ? html`<li class="viec-nhom"><h2 class="viec-n-${muc === 'sap_toi' ? 'sap_toi' : k}">${ten(k)}</h2></li>` : ''}${dong(v, muc, caDoi, { ds: d.nhom_kh, dang: nhom })}`;
    })}</ul>`;
  };

  /* ---------- Cần bạn quyết ---------- */
  const khoiQuyet = (d, giam, loc) => {
    const don = loc.owner ? [] : (([a, b]) => b ? [...a, b] : a)(tachQL(d.qua_nv, ['n'])).filter(x => x.n >= QUA_NHIEU), max = Math.max(...don.map(x => x.n));
    const phan = [
      giam.length && html`<section><h3>${giam.some(g => g.don_id) ? 'Xin giảm giá, thu thiếu' : 'Xin giảm giá'} ${dem(giam.length)}</h3><ul>${giam.map((g, i) => html`<li class="viec-giam" data-giam="${g.id}" ${i > 1 ? 'data-du' : ''}>
        <div><b class="so">${fmt.tien(g.discount)}</b><span class="ten-nguoi">${g.user_name}</span></div>
        ${g.don_id ? html`<span class="tt chu-y">Đơn đổi hàng thu thiếu</span>` : ''}<p>${g.ly_do}</p>
        <small class="mo"><button type="button" class="viec-lien ten-nguoi" data-khach="${g.customer_id}">${g.name}</button>${g.so_don ? `, đã mua ${g.so_don} đơn` : ', chưa mua'}</small>
        <div class="viec-hai"><button type="button" class="nut be" data-duyet="0">Từ chối</button><button type="button" class="nut be viec-chinh" data-duyet="1">Đồng ý</button></div></li>`)}</ul>
        ${giam.length > 2 ? html`<button type="button" class="nut phu be viec-du" data-xem-du>Xem thêm ${giam.length - 2} phiếu</button>` : ''}</section>`,
      d.chua_giao && html`<section class="viec-hang-q" title="Khách đang theo dõi mà chưa có người phụ trách, không tính khách cũ còn trong kho"><h3>${fmt.so(d.chua_giao)} khách chưa giao ai</h3><a class="nut be" href="#khach?owner=0">Giao khách</a></section>`,
      don.length && html`<section><h3>Đang dồn việc quá hạn</h3><ul class="viec-don">${don.slice(0, 5).map(x => html`<li><button type="button" data-xem-nv="${x.id}" title="Xem việc quá hạn của ${x.name}">${ddNV(x.id) || chuDau(x.name, 'be')}<span>${x.name}</span><i><u style="width:${Math.round(x.n / max * 100)}%"></u></i><b class="so">${x.n}</b></button></li>`)}</ul></section>`,
    ].filter(Boolean);
    return { so: giam.length + (d.chua_giao ? 1 : 0) + don.length, than: phan };
  };

  App.page('viec', {
    ten: 'Việc hôm nay', icon: 'viec',
    async render(el, q) {
      const het = App.co('xem_het');
      const tai = (l, trang, moi) => Promise.all([api.get('/api/viec', { ...l, trang, moi_trang: moi }), App.co('don_giam') ? api.get('/api/giam') : { ds: [] }]);
      let loc, theoId, quyet, dangVe, ke, luot = 0; // những gì đang hiện trên màn. ke = việc kế tiếp, đổi mục hay loại vẫn đứng yên

      const veLai = (l, trang, moi, kq) => {
      const [d, { ds: giam }] = kq, so = d.so, muc = l.muc, caDoi = het && !l.owner;
      if (l.owner !== loc?.owner) ke = null;
      if (muc === 'can_lam' && !l.kind && !l.nhom && d.trang === 1) ke = d.ds[0];
      loc = l; theoId = new Map([ke, ...d.ds].filter(Boolean).map(v => [v.id, v])); dangVe = [l, trang, moi, kq];
      el._dau = { tai: () => tai(l, trang, moi), cu: JSON.stringify(kq), hash: location.hash };
      const n = { qua_han: tong(so.qua_han), sap_toi: tong(so.sap_toi), xong: tong(so.xong) }, nay = tong(so.hom_nay);
      n.can_lam = n.qua_han + nay;
      const caNgay = n.can_lam + n.xong, pt = x => (caNgay ? x / caNgay * 100 : 0) + '%';
      const theoLoai = k => muc === 'can_lam' ? (so.qua_han[k] || 0) + (so.hom_nay[k] || 0) : so[muc][k] || 0;
      const nhieu = k => { const [t, m] = Object.entries(so[k]).sort((a, b) => b[1] - a[1])[0] || []; return m ? `${loaiCua(t)[1]} nhiều nhất` : ''; };
      const PHU = { can_lam: nay ? `${fmt.so(nay)} hẹn hôm nay` : '', qua_han: n.qua_han ? nhieu('qua_han') : 'Không trễ việc nào', sap_toi: nhieu('sap_toi'), xong: !n.xong ? 'Chưa xong việc nào' : caNgay ? `${fmt.pt(n.xong, caNgay)} việc cả ngày` : '' };
      const cacLoai = LOAI.filter(([k]) => theoLoai(k) || k === loc.kind);
      quyet = khoiQuyet(d, giam, loc);
      const coLoai = cacLoai.length > 1 || loc.kind, keDs = loc.nhom ? null : ke, conLai = d.ds.some(v => v.id !== keDs?.id); // lọc nhóm khách thì danh sách đủ mọi việc, kể cả việc kế tiếp, để bằng số trên ô
      const chuaLich = d.chua_lich && App.co('khach') && (caNgay || n.sap_toi); // không có việc nào thì nút này nằm ngay trong khung trống

      const trongDs = () => {
        const nut = (ds, chu) => html`<button type="button" class="nut" data-di="${JSON.stringify(ds)}">${chu}</button>`;
        if (loc.nhom) return trong('Không có việc nào của nhóm khách này', '', n[muc] ? nut({ nhom: '' }, `Xem ${n[muc]} việc mọi nhóm`) : '');
        if (loc.kind) return trong(muc === 'xong' ? 'Chưa xong việc nào loại này' : 'Hết việc loại này', '', n[muc] ? nut({ kind: '' }, `Xem ${n[muc]} việc loại khác`) : '');
        if (muc === 'qua_han') return trong('Không có việc quá hạn', '', nay ? nut({ muc: '' }, `Làm ${nay} việc hôm nay`) : '');
        if (muc === 'sap_toi') return trong('3 ngày tới chưa có lịch');
        if (muc === 'xong') return trong('Hôm nay chưa xong việc nào', '', n.can_lam ? nut({ muc: '' }, 'Xem việc cần làm') : '');
        return n.xong ? trong(html`<i class="viec-het">${icon('xong')}</i>Đã xong hết việc hôm nay`, '', n.sap_toi ? nut({ muc: 'sap_toi' }, 'Xem việc 3 ngày tới') : '')
          : trong('Hôm nay chưa có việc nào', App.co('ghi') ? 'Thêm khách mới thì việc gọi lần đầu sẽ hiện ở đây.' : '', n.sap_toi ? nut({ muc: 'sap_toi' }, 'Xem việc 3 ngày tới')
            : d.chua_lich && App.co('khach') ? html`<a class="nut" href="#khach?loc=khong_lich${loc.owner ? '&owner=' + loc.owner : ''}">Đặt lịch cho ${fmt.so(d.chua_lich)} khách chưa có lịch</a>` : '');
      };

      ve(el, html`${d.sao_luu_loi ? html`<div class="nhac do viec-nhac" role="alert">${icon('canh')}<span>${d.sao_luu_loi}</span></div>` : ''}
        <div class="dau viec-dau-trang"><h1>Việc hôm nay</h1><div class="viec-cu">${het ? html`<div class="viec-nv">${chon('owner', dsSale(loc.owner), maSale(loc.owner), { rong: 'Tất cả nhân viên', nhan: 'Lọc theo nhân viên' })}</div>` : ''}
          ${quyet.so ? html`<button type="button" class="nut viec-mo-q" data-mo-quyet>Cần bạn quyết ${dem(quyet.so)}</button>` : ''}
          ${chuaLich ? html`<a class="nut viec-chua" href="#khach?loc=khong_lich${loc.owner ? '&owner=' + loc.owner : ''}" title="${d.chua_lich} khách còn chăm nhưng chưa có việc nào tiếp theo">${icon('lich')}${fmt.so(d.chua_lich)} khách chưa có lịch</a>` : ''}<button type="button" class="nut" data-sau-mua>Chăm sau mua</button></div></div>
        ${!MUC.some(m => n[m[0]]) ? '' : Tam.nhom({ thuoc: 'data-muc', dang: muc, nhan: 'Xem việc theo hạn', ds: MUC.map(([khoa, ten, icon, mau]) => ({ khoa, ten, icon, mau: khoa === 'qua_han' && !n[khoa] ? 'xam' : mau, so: n[khoa], phu: PHU[khoa], chay: 'viec-' + khoa })) })}
        <div class="dc-dai" data-dai-chan hidden></div>
        ${ke || coLoai ? html`<div class="viec-tren ${ke ? 'co-ke' : ''}">
          ${ke ? html`<section class="tm-the tm-tien viec-ke" aria-label="Việc kế tiếp"><h3>${icon('goi')}<span>Việc kế tiếp</span><small class="so">Đã xong ${fmt.so(n.xong)}/${fmt.so(caNgay)}</small></h3><ul class="viec-ds">${dong(ke, 'can_lam', caDoi, { ds: d.nhom_kh })}</ul>
            <div class="viec-thanh" role="img" aria-label="Đã xong ${n.xong}, quá hạn ${n.qua_han}, còn trong hôm nay ${nay}"><i class="x" style="width:${pt(n.xong)}"></i></div></section>` : ''}
          ${coLoai ? Tam.dai({ icon: 'viec', ten: 'Loại việc', thuoc: 'data-kind', dang: loc.kind, phu: loc.kind ? '' : 'Bấm để lọc', nut: loc.kind ? html`<button type="button" data-kind="">Xem tất cả</button>` : '',
            ds: cacLoai.map(([khoa, ten]) => ({ khoa, ten, so: theoLoai(khoa), chu: fmt.so(theoLoai(khoa)), mau: MAU_LOAI[khoa] })) }) : ''}</div>` : ''}
        ${d.nhom_kh && (caNgay || n.sap_toi || loc.nhom || d.nhom_kh.some(x => x.so)) ? html`<section class="viec-nhom-kh" aria-label="Nhóm khách"><h2>Nhóm khách<small>${loc.nhom ? html`<button type="button" data-nhom="">Xem tất cả</button>` : 'Bấm để xem danh sách của nhóm'}</small></h2>
          ${Tam.nhom({ thuoc: 'data-nhom', dang: loc.nhom, nhan: 'Lọc theo nhóm khách', ds: d.nhom_kh.map(x => ({ ...x, khoa: x.ma })) })}</section>` : ''}
        <div class="viec-khung ${quyet.so ? 'co-q' : ''}"><div class="viec-trai">
          <section class="bang viec-bang" aria-label="Danh sách việc">${d.ds.length ? html`${phanTrang({ tong: d.tong, trang: d.trang, moi })}${conLai ? danhSach(d, muc, caDoi, keDs, loc.kind, loc.nhom) : trong('Chỉ còn việc ở trên', muc === 'can_lam' && !loc.kind ? 'Làm xong là hết việc hôm nay.' : '')}` : trongDs()}</section></div>
          ${quyet.so ? html`<aside class="khoi viec-quyet" aria-label="Cần bạn quyết"><h2>Cần bạn quyết</h2>${quyet.than}</aside>` : ''}</div>`);
      if (quyet.so) ganQuyet($('.viec-quyet', el));
      App.daiChan($('[data-dai-chan]', el), loc.owner);
      };

      /* Lọc, phân trang ngay tại chỗ: nút sáng liền, danh sách cũ đứng yên tới khi có danh sách mới, chỗ đang cuộn giữ nguyên.
         Không nói trang thì về trang 1. tieu = phần tử nhận lại tiêu điểm sau khi vẽ */
      const di = async (them, tieu) => {
        const l = { ...loc, ...them }, trang = +l.trang || 1, moi = soDong(), l1 = ++luot, cu = el._dau.hash; delete l.trang;
        const p = new URLSearchParams(Object.entries({ ...l, muc: l.muc === 'can_lam' ? '' : l.muc, trang: trang > 1 ? trang : '' }).filter(([, v]) => v !== ''));
        history.replaceState(null, '', '#viec' + (p.size ? '?' + p : ''));
        const h = location.hash, con = () => l1 === luot && el.isConnected && location.hash === h;
        for (const [k, v] of [['muc', l.muc], ['kind', l.kind], ['nhom', l.nhom]]) $$(`[data-${k}]`, el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset[k] === v)));
        try {
          const kq = await App.nap($('.viec-bang', el), () => tai(l, trang, moi));
          if (!con()) return;
          const HANG = ['.tm-nhom[aria-label="Xem việc theo hạn"]', '.viec-tren .tm-chu', '.viec-nhom-kh .tm-nhom'], cuon = HANG.map(h => $(h, el)?.scrollLeft || 0);
          veLai(l, kq[0].trang, moi, kq);
          /* Hàng nào vuốt ngang thì giữ chỗ đang vuốt, ô đang chọn luôn trong tầm nhìn */
          HANG.forEach((h, i) => {
            const t = $(h, el), b = t && $('[aria-pressed=true]', t); if (!t) return;
            t.scrollLeft = cuon[i]; if (!b) return;
            const x = b.getBoundingClientRect().left - t.getBoundingClientRect().left + t.scrollLeft;
            if (x < t.scrollLeft || x + b.offsetWidth > t.scrollLeft + t.clientWidth) t.scrollLeft = x - 60;
          });
          if (tieu) $(tieu, el)?.focus({ preventScroll: true });
        } catch (e) {
          if (!con()) return;
          history.replaceState(null, '', cu || '#viec'); veLai(...dangVe); App.toast(e.message, 'loi');
        }
      };
      on(el, 'click', '[data-muc]', b => di({ muc: b.dataset.muc, kind: '', nhom: '' }, `[data-muc=${b.dataset.muc}]`));
      /* Bấm lại loại đang chọn là bỏ lọc */
      on(el, 'click', '[data-kind]', b => di({ kind: b.dataset.kind === loc.kind ? '' : b.dataset.kind, nhom: '' }, `[data-kind="${b.dataset.kind || loc.kind}"]`));
      /* Nhóm khách: mỗi lúc lọc một kiểu, chọn nhóm thì bỏ loại việc, nên số trên ô luôn bằng danh sách mở ra */
      on(el, 'click', '[data-nhom]', b => di({ nhom: b.dataset.nhom === loc.nhom ? '' : b.dataset.nhom, kind: '' }, `.viec-nhom-kh .tm-nhom [data-nhom="${b.dataset.nhom || loc.nhom}"]`));
      on(el, 'change', '[name=owner]', s => di({ owner: s.value, kind: '' }, '[name=owner]'));
      on(el, 'change', '[name=moi]', () => di({}, '[name=moi]'));
      on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang }, '.viec-ten'));
      on(el, 'click', '[data-di]', b => di(JSON.parse(b.dataset.di)));

      /* Khu "Cần bạn quyết": cùng một nội dung, máy tính ở cột phải, màn hẹp trong tấm trượt */
      const ganQuyet = (goc, dong) => {
        on(goc, 'click', '[data-xem-du]', b => { $$('[data-du]', goc).forEach(x => x.removeAttribute('data-du')); b.remove(); });
        on(goc, 'click', '[data-khach]', b => { dong?.(); App.moKhach(+b.dataset.khach); });
        on(goc, 'click', '[data-xem-nv]', b => { dong?.(); di({ owner: b.dataset.xemNv, muc: 'qua_han', kind: '', nhom: '' }); });
        on(goc, 'click', 'a', () => dong?.());
        on(goc, 'click', '[data-duyet]', b => Date.now() - lucDuyet > 600 && App.lam(b, async () => {
          const ok = b.dataset.duyet === '1';
          try { await api.post('/api/giam/duyet', { id: +b.closest('[data-giam]').dataset.giam, ok }); }
          catch (e) { if (e.ma === 409) { dong?.(); App.lamMoi(); } throw e; }
          lucDuyet = Date.now();
          App.toast(ok ? 'Đã đồng ý' : 'Đã từ chối');
          if (dong && $$('[data-giam]', goc).length > 1) { b.closest('[data-giam]').remove(); $('[data-du]', goc)?.removeAttribute('data-du'); $('.viec-du', goc)?.remove(); goc.doi = true; $('section h3 .so', goc).textContent = `(${$$('[data-giam]', goc).length})`; }
          else { dong?.(); App.lamMoi(); }
        }));
      };
      on(el, 'click', '[data-sau-mua]', () => App.moSauMua());
      on(el, 'click', '[data-mo-quyet]', () => {
        const h = App.modal({ tieuDe: 'Cần bạn quyết', huongDan: 'viec.quyet', rong: 'nho', than: html`<div class="viec-quyet">${quyet.than}</div>` });
        ganQuyet(h, h.dong);
        h.addEventListener('close', () => { if (h.doi) App.lamMoi(); });
      });

      /* Thao tác trên một việc */
      const moGoi = v => App.diToi('tro-ly', { khach: v.customer_id, viec: v.id });
      const lam = {
        'ho-so': v => App.moKhach(v.customer_id),
        ghi: v => App.ghiNhan({ customer: khachCua(v), task: v }),
        /* Điện thoại: mở bảng chọn cách gọi, gọi xong quay lại thì hộp ghi kết quả tự mở (App.choGoi). Máy tính: mở trợ lý cuộc gọi */
        goi: (v, b) => !dienThoai.matches && App.co('tro-ly') ? moGoi(v) : v.dnc ? App.toast('Khách đã từ chối liên hệ', 'loi') : App.bangGoi(b, { goiSo: soGon(v.phone), goiK: v.customer_id, goiV: v.id }),
        don: (v, b) => App.lam(b, async () => {
          const kh = await api.get('/api/khach/xem', { id: v.customer_id }), don = kh.don.find(x => x.id === v.order_id);
          if (!don) throw new Error('Không tìm thấy đơn của việc này');
          App.capNhatDon({ ...don, name: v.name, dnc: kh.khach.dnc });
        }),
        doi: v => App.doiLich(v),
        chep: async v => {
          const loi = App.dienLoi(loiNhan(v), v), thieu = loi.match(/\[[^\]]+\]/);
          await App.chep(loi);
          if (thieu) App.toast(`Nhớ điền ${thieu[0]} trước khi gửi`);
        },
        huy: async v => {
          if (!await App.hoi('Bỏ việc này khỏi lịch?', { nut: 'Bỏ việc này', nguy: true, giaiThich: `${v.name}: ${v.title}, hẹn ${fmt.ngay(v.due)}. Các việc khác của khách vẫn giữ nguyên.` })) return;
          if (await App.lam(null, () => api.post('/api/viec/huy', { id: v.id }), 'Đã bỏ việc')) App.lamMoi();
        },
        them: (v, b) => {
          const goi = !['giao', 'su_co'].includes(v.kind), ghi = App.co('ghi');
          App.menu(b, [
            { ten: 'Mở hồ sơ', icon: 'nguoi', lam: () => lam['ho-so'](v) },
            goi && dienThoai.matches && App.co('tro-ly') && { ten: 'Mở kịch bản gọi', icon: 'chat', lam: () => moGoi(v) },
            goi && loiNhan(v) && { ten: 'Chép lời nhắn', icon: 'chep', lam: () => lam.chep(v) },
            ghi && v.kind !== 'su_co' && { ten: 'Dời lịch', icon: 'lich', lam: () => lam.doi(v) },
            ghi && goi && { ten: 'Bỏ việc này', icon: 'xoa', do: true, lam: () => lam.huy(v) },
          ]);
        },
      };
      on(el, 'click', '[data-viec]', (li, e) => {
        const v = theoId.get(+li.dataset.viec), b = e.target.closest('[data-lam]');
        if (b) lam[b.dataset.lam](v, b, e);
        else if (!String(getSelection())) App.moKhach(v.customer_id); // đang bôi đen để chép số thì thôi
      });

      const l0 = { muc: MUC.some(m => m[0] === q.muc) ? q.muc : 'can_lam', kind: LOAI.some(l => l[0] === q.kind) ? q.kind : '', nhom: /^[a-z_]{1,20}$/.test(q.nhom || '') ? q.nhom : '', owner: het && /^(\d+|ql)$/.test(q.owner || '') ? q.owner : '' };
      const t0 = Math.max(1, parseInt(q.trang, 10) || 1), m0 = soDong(), kq0 = await tai(l0, t0, m0).catch(e => { if (!l0.nhom || e.ma !== 400) throw e; l0.nhom = ''; return tai(l0, 1, m0); }); // link có nhóm khách mà dự án này không dùng thì mở danh sách đủ
      veLai(l0, kq0[0].trang, m0, kq0);
    },
  });

  /* Màn mở cả ngày: có việc mới, tới giờ hẹn hay đồng đội làm xong thì tự cập nhật, chỉ vẽ lại khi số liệu đổi và không ai đang thao tác */
  let dangXem = false;
  const xemLai = async () => {
    const dau = () => $('#trang .trang-viec')?._dau, o = dau(), ranh = () => App.me && App.hien === 'viec' && dau() === o && location.hash === o?.hash && !document.hidden && !$('dialog[open],.menu') && !document.activeElement?.matches('select,input');
    if (dangXem || !o || !ranh()) return;
    dangXem = true;
    try { if (JSON.stringify(await o.tai()) !== o.cu && ranh()) App.lamMoi(); } catch { } finally { dangXem = false; }
  };
  setInterval(xemLai, 60000); addEventListener('so-moi', xemLai);
  document.addEventListener('visibilitychange', xemLai);

  /* Kết quả làm dừng lịch nhắc: không hỏi ngày hẹn, không hỏi trạng thái */
  const DUNG = ['Không nhu cầu', 'Sai số', 'Từ chối liên hệ'];
  const SAU_MUA = ['Đang CSKH', 'Đến kỳ Resale', 'Khách mua lại', 'Khách trung thành'];
  const HEN = [['Chiều nay', 0, '15:00'], ['Tối nay', 0, '19:30'], ['Ngày mai', 1, ''], ['3 ngày', 3, ''], ['1 tuần', 7, '']];
  const TIN = {
    'Không nghe máy': 'Chào chị [Tên KH], em là [Tên Sale] bên [Dự án]. Em vừa gọi nhưng chưa gặp được chị. Khi nào tiện, chị nhắn giúp em giờ phù hợp để em gọi lại ạ.',
    'Từ chối liên hệ': 'Dạ em cảm ơn chị [Tên KH] đã phản hồi. [Dự án] sẽ không gọi hay nhắn thêm cho chị nữa. Khi cần hỗ trợ, chị nhắn lại giúp em ạ.',
  };
  const gioNay = () => new Date().toTimeString().slice(0, 5);
  const goiY = (name, gt, ds, them = '') => html`<input name="${name}" value="${gt}" maxlength="300" autocomplete="off" list="viec-gy-${name}" ${them}><datalist id="viec-gy-${name}">${ds.map(x => html`<option value="${x}">`)}</datalist>`;
  let dangMo = false;

  /* Bấm số điện thoại trên điện thoại: khi người dùng rời trang để gọi rồi quay lại thì chạy fn. Không gọi thật thì thôi */
  let choGoi = null;
  App.choGoi = fn => { if (camUng() && App.co('ghi')) choGoi = { fn, luc: Date.now(), hop: $$('dialog[open]').at(-1) }; };
  document.addEventListener('visibilitychange', () => {
    const c = choGoi; if (!c) return;
    if (document.hidden) { if (Date.now() - c.luc < 60000) c.di = true; else choGoi = null; return; }
    choGoi = null;
    if (c.di && App.me && $$('dialog[open]').at(-1) === c.hop) setTimeout(c.fn, 250);
  });
  document.addEventListener('goi-khach', e => { if (!e.target.closest?.('dialog.hs')) App.choGoi(() => App.ghiNhan({ customer: { id: e.detail.id }, tuViec: e.detail.viec || true })); });

  let ghiCho = null; /* kết quả "Không nghe máy" đang chờ vài giây để còn hoàn tác */
  const guiCho = () => ghiCho?.();
  document.addEventListener('visibilitychange', () => { if (document.hidden) guiCho(); });
  addEventListener('pagehide', guiCho);

  /* tuViec: tự lấy việc tới hạn của khách (true) hoặc đúng mã việc. motCham: "Không nghe máy" chạm là lưu, có Hoàn tác */
  App.ghiNhan = async ({ customer, task: t, xong, tuViec, motCham = true } = {}) => {
    if (dangMo) return;
    dangMo = true;
    let x;
    await guiCho();
    /* Lấy hồ sơ mới nhất: khách đã mua chưa, đang có sự cố không, đã trả lời những gì */
    const lay = () => api.get('/api/khach/xem', { id: customer.id });
    try { x = await lay().catch(e => { if (!tuViec) throw e; return new Promise(r => setTimeout(r, 1500)).then(lay); }); } /* vừa gọi xong, mạng có thể chưa kịp nối lại */
    catch (e) { return App.toast(e.message, 'loi'); }
    finally { dangMo = false; }
    const c = x.khach, m = App.meta;
    if (tuViec) { const goi = v => v.status === 'cho' && !['giao', 'su_co'].includes(v.kind); t = x.viec.find(v => goi(v) && v.id === tuViec) || x.viec.find(v => goi(v) && v.due <= homNay()); }
    if (c.dnc) return App.toast('Khách đã từ chối liên hệ, không ghi thêm cuộc gọi', 'loi');
    const suCo = x.su_co.some(s => s.status === 'Đang xử lý'), dangGiao = x.don.some(d => ['Chờ giao', 'Đang giao'].includes(d.status));
    const daMua = dangGiao || x.don.some(d => d.status === 'Giao thành công');
    const tt = [...m.pipeline, ...m.ngoai_le].filter(s => !m.tu_dong.includes(s) && !m.ket_qua.includes(s) && s !== c.status && SAU_MUA.includes(s) === daMua);
    const hoiCon = t && (t.kind === 'cskh' || t.title.startsWith('Hỏi lượng còn'));
    let canTai = false, daGhi = false, tuChonKenh = false, chot = false;
    const chotDuoc = App.lenDon() && !x.chan_ban?.length;
    /* Phần nào hiện với kết quả nào */
    const HIEN = {
      'tu-choi': kq => kq === 'Từ chối liên hệ',
      dung: kq => kq === 'Sai số' || kq === 'Không nhu cầu',
      'ly-do': kq => kq === 'Từ chối liên hệ' || kq === 'Không nhu cầu' && !daMua,
      tin: kq => !!TIN[kq],
      hen: kq => !DUNG.includes(kq),
      nho: kq => kq === 'Không nghe máy',
      tt: kq => !suCo && !dangGiao && tt.length > 0 && kq !== 'Không nghe máy' && !DUNG.includes(kq),
      'dong-y': kq => kq === 'Đã nói chuyện' && c.consent === 'Chưa hỏi',
      con: kq => kq === 'Đã nói chuyện' && hoiCon,
      'ban-khoan': kq => kq === 'Đã nói chuyện' && !daMua,
    };

    const d = App.modal({
      tieuDe: 'Ghi kết quả: ' + c.name, huongDan: 'viec.ghi', rong: 'viec-hop',
      nut: 'Lưu kết quả',
      than: html`<div class="viec-ghi">
        <div class="viec-dau"><p class="mo"><span class="so">${soMang(c.phone, { ten: c.name })}${t?.title ? ' · ' : ''}</span>${t?.title || ''}</p>${suCo ? '' : html`<button type="button" class="nut be" data-su-co>${App.chuSuCo().nut}</button>`}</div>
        <div role="radiogroup" data-bo-chon aria-label="Kết quả" class="viec-kq">${m.ket_qua.map((k, i) => html`<label class="the-chon"><input type="radio" name="result" value="${k}"><kbd>${i + 1}</kbd>${k}</label>`)}${chotDuoc ? html`<button type="button" class="nut viec-chot" data-chot>${icon('don')}Khách chốt đơn</button>` : ''}</div>
        ${o('Chi tiết cuộc gọi', html`<textarea name="note" rows="3" maxlength="2000" placeholder="Khách nói gì, hẹn gì, cần nhớ gì cho lần sau. Gõ được ngay trong lúc gọi"></textarea>`)}
        <div class="viec-sau" hidden><div class="nhac do" data-phan="tu-choi" role="alert" hidden>${icon('canh')}<span>Lưu xong sẽ dừng mọi lịch gọi, nhắn và chăm sóc khách này. Chỉ quản lý mở lại được.</span></div>
        <div class="nhac vang" data-phan="dung" hidden>${icon('canh')}<span></span></div>
        <div data-phan="ly-do" hidden>${App.oMat(c.lost_reason)}</div>
        <div class="viec-tin" data-phan="tin" hidden><p></p><button type="button" class="nut be" data-chep-tin>${icon('chep')}Chép tin nhắn</button></div>
        <div data-phan="hen" hidden><div class="viec-nhan">Hẹn liên hệ lại<b class="bat" hidden> *</b></div>
          <div class="nhom-nut">${HEN.filter(([, , gio]) => !gio || gio > gioNay()).map(([ten, n, gio]) => html`<button type="button" class="nut viec-hen" data-hen="${congNgay(homNay(), n)}" data-gio="${gio}" aria-pressed="false">${ten}</button>`)}</div>
          <div class="viec-ngay">${oNgay('next_due', '', { min: homNay(), nhan: 'Ngày hẹn' })}<input type="time" name="next_gio" aria-label="Giờ hẹn"></div>
          <small class="mo" data-phan="nho" hidden>Để trống thì tự nhắc gọi lại, tối đa ${m.settings.so_lan_goi_nho} lần gọi.</small></div>
        <div class="viec-hang"><div><div class="viec-nhan">Kênh</div><div role="radiogroup" aria-label="Kênh" class="cac-chon">${m.kenh.map((k, i) => html`<label class="the-chon"><input type="radio" name="channel" value="${k}" ${i === 0 ? 'checked' : ''}>${k}</label>`)}</div></div>
          <div data-phan="tt" hidden>${o('Chuyển trạng thái', chon('status', tt, '', { rong: 'Giữ theo quy trình' }))}</div></div>
        <div class="viec-hang viec-hoi"><div data-phan="dong-y" role="group" aria-labelledby="viec-nhan-dy" hidden><div class="viec-nhan" id="viec-nhan-dy">Khách đồng ý nhận chăm sóc qua kênh nào, lúc nào?</div>
          <div class="viec-doi">${chon('consent_channel', m.kenh, '', { rong: 'Chưa hỏi', nhan: 'Kênh khách đồng ý' })}${goiY('consent_time', '', ['Buổi sáng', 'Giờ nghỉ trưa', 'Buổi chiều', 'Sau 19h'], html`placeholder="Giờ khách tiện" aria-label="Giờ khách tiện"`)}</div></div>
          <div data-phan="ban-khoan" hidden>${o('Khách băn khoăn gì', goiY('concern', c.concern, m.ly_do))}</div></div>
        <div class="viec-doi" data-phan="con" hidden>${o('Lượng còn', goiY('remaining', c.remaining, ['Còn nhiều', 'Còn một nửa', 'Sắp hết', 'Đã hết']))}${o('Dự kiến hết', oNgay('runout', c.runout))}</div></div></div>`,
      luu: async f => {
        const loi = (cau, name) => { if (name) $(`[name=${name}]`, d).focus(); throw new Error(cau); };
        if (!f.result) loi('Chọn kết quả liên hệ');
        const co = k => HIEN[k](f.result), gui = { customer_id: c.id, task_id: t?.id || null, channel: f.channel, result: f.result, note: f.note };
        if (co('ly-do')) Object.assign(gui, App.docMat(d));
        if (co('hen')) {
          if (!f.next_due && (f.next_gio || f.result === 'Khách hẹn gọi lại')) loi('Chọn ngày hẹn gọi lại', 'next_due');
          if (f.next_due === homNay() && f.next_gio && f.next_gio <= gioNay()) loi('Giờ hẹn đã qua, chọn giờ khác', 'next_gio');
          Object.assign(gui, { next_due: f.next_due, next_gio: f.next_gio });
        }
        if (co('tt')) gui.status = f.status;
        if (co('dong-y')) {
          if (f.consent_time && !f.consent_channel) loi('Chọn kênh khách đồng ý', 'consent_channel');
          if (f.consent_channel) Object.assign(gui, { consent: 'Đồng ý', consent_channel: f.consent_channel, consent_time: f.consent_time });
        }
        for (const [k, phan] of [['remaining', 'con'], ['runout', 'con'], ['concern', 'ban-khoan']]) if (co(phan) && f[k] !== (c[k] || '')) gui[k] = f[k];
        /* 409: màn đang cũ hoặc lượt trước còn chạy, kết quả này chưa chắc đã lưu. Giữ hộp để không mất ghi chú, đóng hộp thì chỉ tải lại màn */
        try { await api.post('/api/khach/ghi_nhan', gui); } catch (e) { if (e.ma === 409) canTai = true; throw e; }
        canTai = daGhi = true;
        App.toast('Đã ghi kết quả');
      },
    });
    /* Việc vừa ghi xong đổi xanh tại chỗ một nhịp rồi danh sách mới dồn lên */
    const veSau = async () => {
      const dongViec = daGhi && t && $(`#trang [data-viec="${t.id}"]`);
      if (dongViec) { dongViec.classList.add('viec-vua-xong'); const l = $('.viec-loai', dongViec); if (l) ve(l, icon('xong')); await new Promise(r => setTimeout(r, 550)); }
      (xong || App.lamMoi)();
    };
    d.addEventListener('close', async () => {
      if (!canTai) return;
      if (!chot || !daGhi) return veSau(); // chưa ghi được thì không lên đơn
      /* Kết quả đã lưu, giờ lên đơn. Máy chủ thấy hôm nay đã ghi nói chuyện nên không ghi thêm lần nữa */
      const mo = await App.taoDon(c, () => { }), h = mo && $$('dialog[open]').at(-1);
      if (h) h.addEventListener('close', veSau, { once: true }); else veSau();
    });

    const phan = k => $(`[data-phan="${k}"]`, d), ngay = $('[name=next_due]', d), gio = $('[name=next_gio]', d), nut = $('footer .chinh', d);
    const dangChon = b => b.dataset.hen === ngay.value && (b.dataset.gio ? b.dataset.gio === gio.value : true);
    const veHen = () => $$('[data-hen]', d).forEach(b => b.setAttribute('aria-pressed', String(dangChon(b))));
    const doiKQ = kq => {
      $('.viec-sau', d).hidden = false;
      for (const k in HIEN) phan(k).hidden = !HIEN[k](kq);
      const tuChoi = kq === 'Từ chối liên hệ';
      $('span', phan('dung')).textContent = kq === 'Không nhu cầu' && (daMua || suCo) ? 'Lịch chăm sóc còn lại của khách vẫn giữ nguyên.' : 'Lưu xong sẽ hủy các lịch nhắc còn lại của khách này.';
      if (TIN[kq]) $('p', phan('tin')).textContent = App.dienLoi(TIN[kq], c);
      $('.bat', phan('hen')).hidden = kq !== 'Khách hẹn gọi lại';
      nut.classList.toggle('nguy', tuChoi);
      nut.textContent = tuChoi ? 'Lưu và dừng liên hệ' : 'Lưu kết quả';
      if (!tuChonKenh) $(`[name=channel][value="${kq === 'Đã gửi tin nhắn' ? 'Zalo' : 'Gọi điện'}"]`, d).checked = true;
    };
    const ghiNgay = () => {
      const gui = { customer_id: c.id, task_id: t?.id || null, channel: 'Gọi điện', result: 'Không nghe máy', note: '' };
      let roi = false; const moLai = () => App.ghiNhan({ customer: c, task: t, xong, motCham: false }), man = location.hash;
      const nghi = () => { roi = true; clearTimeout(hen); if (ghiCho === gui_) ghiCho = null; };
      const gui_ = async () => {
        if (roi) return; nghi(); tat();
        try { await api.post('/api/khach/ghi_nhan', gui, { keepalive: true }); daGhi = true; App.toast(`Đã ghi: ${c.name} không nghe máy`); if (xong || location.hash === man) veSau(); }
        catch (e) { App.toast(`Chưa ghi được "Không nghe máy" của ${c.name}. ${e.message}`, 'loi'); if (e.ma === 409) { if (xong || location.hash === man) veSau(); } else if (!$('dialog[open]')) moLai(); }
      };
      d.dong(); ghiCho = gui_;
      const tat = App.toast(`${c.name}: không nghe máy`, 'ok', { lau: 5000, nut: [['Hoàn tác', () => { nghi(); moLai(); }], ['Chép tin nhắn', () => App.chep(App.dienLoi(TIN['Không nghe máy'], c), 'Đã chép tin nhắn')]] });
      const hen = setTimeout(gui_, 5000);
    };
    on(d, 'change', '[name=result]', i => { if (!i.checked) $('.viec-sau', d).hidden = true; else if (i.value === 'Không nghe máy' && motCham && camUng() && !$('[name=note]', d).value.trim() && !ngay.value) ghiNgay(); else doiKQ(i.value); });
    on(d, 'click', '[data-chot]', () => { $('[name=result][value="Đã nói chuyện"]', d).checked = true; doiKQ('Đã nói chuyện'); chot = true; $('form', d).requestSubmit(); });
    nut.addEventListener('click', () => { chot = false; });
    on(d, 'change', '[name=channel]', () => { tuChonKenh = true; });
    on(d, 'change', '[name=next_due],[name=next_gio]', veHen);
    on(d, 'click', '[data-hen]', b => {
      const bo = dangChon(b);
      ngay.value = bo ? '' : b.dataset.hen;
      if (bo || b.dataset.gio || HEN.some(h => h[2] && h[2] === gio.value)) gio.value = bo ? '' : b.dataset.gio;
      ngay.dispatchEvent(new Event('input', { bubbles: true })); // cập nhật chữ thứ, ngày bên cạnh
      veHen();
    });
    on(d, 'click', '[data-chep-tin]', () => App.chep($('p', phan('tin')).textContent));
    on(d, 'click', '[data-su-co]', () => {
      App.baoSuCo(c, () => { canTai = true; d.dong(); });
      $$('dialog [name=description]').pop().value = $('[name=note]', d).value; // đang ghi dở thì mang sang
    });
    d.addEventListener('keydown', e => {
      if (e.key === 'Enter' && e.ctrlKey) { e.preventDefault(); $('form', d).requestSubmit(); return; }
      if (e.ctrlKey || e.altKey || e.metaKey || e.target.matches('textarea,select,input:not([type=radio])')) return;
      const i = /^[1-9]$/.test(e.key) && $$('[name=result]', d)[e.key - 1];
      if (i) { e.preventDefault(); i.checked = true; i.focus(); doiKQ(i.value); }
    });
    $('[name=result]', d).focus();
  };
})();
