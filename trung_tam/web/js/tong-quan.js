'use strict';
/* Tổng quan 360 độ của cả công ty. Hai nguồn: /tt/api/tong-quan (số gom sẵn, hiện ngay) và /tt/api/toan-canh (hỏi từng dự án, chấm công, quảng cáo, sức khỏe; về sau vài giây).
   Chỗ nào chưa có nguồn thì ghi "chưa có", không hiện 0 */
(() => {
  const SO = [['doanh_so', 'Doanh số', 'tien'], ['don_moi', 'Đơn', 'so'], ['khach_moi', 'Khách mới', 'so']];
  const CHUA = html`<span class="mo tq-chua">chưa có</span>`;
  const viet = (n, dang) => n == null ? CHUA : dang === 'tien' ? html`<span title="${fmt.tien(n)}" data-du>${BD.tienThe(n)}</span>` : dang === 'gon' ? BD.tienGon(n) : dang === 'pt' ? `${String(Math.round(n * 10) / 10).replace('.', ',')}%` : dang === 'lan' ? String(Math.round(n * 100) / 100).replace('.', ',') : fmt.so(n);
  /* Dự án chưa gom đủ tới hết kỳ (du là false): ô trống ghi Chưa có số, số cộng được thì ghi rõ chưa gồm dự án nào. CHUA ở trên là dự án không có nguồn cho số đó */
  const THIEU = html`<span class="mo tq-chua">Chưa có số</span>`, moiToi = x => x.luc ? `Số mới có tới ${gio(x.luc)}` : 'Chưa lấy được số';
  /* Chủ hệ thống đã tắt (tat) thì không phải đang thiếu số: ghi đã tắt */
  const conThieu = ds => ds.filter(x => x.du === false && !x.tat).map(x => x.ten), daTat = ds => ds.filter(x => x.du === false && x.tat).map(x => x.ten);
  const ghiThieu = ds => [conThieu(ds).length && `chưa gồm đủ ${conThieu(ds).join(', ')}`, daTat(ds).length && `${daTat(ds).join(', ')} đã tắt`].filter(Boolean).join(', ');
  const gop = (ds, lay) => { const co = ds.map(lay).filter(v => v != null); return co.length ? co.reduce((a, b) => a + b, 0) : null; };
  const gio = s => s ? (s.slice(0, 10) === homNay() ? s.slice(11, 16) : fmt.gio(s)) : '';
  /* Kỳ trước lấy quảng cáo từ nguồn khác, hoặc có số quá ít ngày, thì so tăng giảm sẽ sai */
  const soAds = x => !/Kỳ trước:/.test(x?.ads_nguon || '') && x?.truoc?.ads && !(x.truoc.ads.ngay < (x.nay?.ads?.ngay || 0) * .7);
  const adsTruoc = x => soAds(x) ? x.truoc.ads.chi : null;
  const hhTruoc = x => x?.hoa_hong_cach !== 'rieng' || soAds(x) ? x?.hoa_hong_truoc : null;
  const hong_ = y => y?.hoan == null || y.huy == null ? null : y.hoan + y.huy;
  const pt = (a, b) => a == null || !b ? null : a / b * 100;
  const DUOI = { nguy: ['canh', 'Gấp'], canh: ['canh', 'Nên xem'], tin: ['bieudo', 'Để biết'], tot: ['xong', 'Tốt'] };
  /* Tình trạng một người lúc này: đang dùng CRM là chắc nhất, rồi mới tới chấm công */
  const TT = { on: ['Đang mở CRM', 'tot'], lam: ['Trong ca, chưa mở CRM', 'xanh'], roi: ['Hôm nay đã vào', 'tin'], nghi: ['Nghỉ', 'cho'], le: ['Ngày nghỉ', ''], chua: ['Chưa vào', ''], khoa: ['Đã khóa', ''] };
  const TT_HINH = { on: ['may', 'la'], lam: ['viec', 'xanh'], roi: ['dong_ho', 'troi'], nghi: ['lich', 'cam'], le: ['lich', 'xam'], chua: ['nguoi', 'xam'], khoa: ['khoa', 'xam'] };
  const tinhTrang = n => n.tt === 'online' ? 'on' : n.tt === 'khoa' ? 'khoa' : n.tt === 'dang_lam' ? 'lam' : n.tt === 'nghi' ? 'nghi' : n.cong && ['nghi_don', 'nua'].includes(n.cong.tt) ? 'nghi' : n.cong?.tt === 'dang' ? 'lam' : n.giay > 0 || (n.cuoi || '').slice(0, 10) === homNay() ? 'roi' : n.cong && ['nghi', 'le'].includes(n.cong.tt) ? 'le' : 'chua';
  const vong = (tu, mau, chu, nho) => html`<div class="tq-vong" style="--p:${Math.max(0, Math.min(100, tu || 0)).toFixed(1)};--v:${mau}"><b class="so">${chu}</b><small>${nho}</small></div>`;

  /* Phần chi tiết của kỳ đã xem: mở lại, đổi tab hay số vừa đổi thì vẽ ngay bằng số lần trước, không để trống rồi chờ. Tải lại trang là hết */
  const nhoT = new Map(), NHO_T = 8;

  App.page('tong-quan', {
    ten: 'Tổng quan', icon: 'dong_ho',
    async render(el, q) {
      const [k, tu, den] = ky.doc(q, 'nay'), so = SO.find(x => x[0] === q.so) || SO[0], xem = ['tien', 'khach', 'ads'].includes(q.xem) ? q.xem : 'ban';
      const lay = () => api.get('/tt/api/tong-quan', { tu, den }), khoaT = `${tu} ${den}`;
      const layT = async () => { const t = await api._layMoi(`/tt/api/toan-canh?tu=${tu}&den=${den}`); nhoT.delete(khoaT); nhoT.set(khoaT, t); if (nhoT.size > NHO_T) nhoT.delete(nhoT.keys().next().value); return t; };
      const di = them => App.diToi('tong-quan', Object.fromEntries(Object.entries({ ...(q.ky ? ky.q(k, tu, den) : {}), so: q.so, xem: q.xem, ...them }).filter(([, v]) => v)));
      /* Hai lượt hỏi đi cùng lúc, không lượt nào chờ lượt nào */
      const dauT = layT().then(t => ({ t }), e => ({ e }));
      /* Đọc nhoT sau khi có d: phần chi tiết về trước thì vẽ luôn trong lượt đầu, vì lúc đó màn chưa gắn vào trang nên lamT chưa vẽ được */
      let d = await lay(), T = nhoT.get(khoaT) || null, hongT = '', locN = '';
      const cua = ma => T?.du_an.find(x => x.ma === ma), gk = (f, truoc) => T && !(truoc && T.du_an.some(x => x.truoc_thieu)) ? gop(T.du_an, x => x[truoc ? 'truoc' : 'nay'] ? f(x[truoc ? 'truoc' : 'nay'], x) : null) : null;

      const cho_ = html`<span class="mo tq-chua" aria-label="Đang tính">…</span>`, vT = (...a) => T ? viet(...a) : cho_;
      const veTren = ds => {
        const tong = kh => gop(ds, x => x.ky[kh]), khuyet = ds.filter(x => x.truoc_thieu).map(x => x.ten), lech = ds.filter(x => x.lech_ky).map(x => x.ten + (x.tat ? ' đã tắt nên' : '')), nayChua = ds.filter(x => !x.tat && (x.hom_nay.doanh_so === null || x.luc === '')).map(x => x.ten), tr = kh => khuyet.length || lech.length ? null : gop(ds, x => x.truoc[kh]), nay = kh => gop(ds, x => x.hom_nay[kh]), M = T?.thang, mDa = M && (M.da_bat === undefined ? M.da : M.da_bat), caNgay = d.tu === d.den && d.den === homNay(), truocChu = khuyet.length ? `Không so với kỳ trước: ${khuyet.join(', ')} chưa có đủ số của ${ky.chu(...d.truoc)}` : lech.length ? `Không so với kỳ trước: ${lech.join(', ')} chưa có đủ số của kỳ này` : caNgay ? 'Hôm nay mới tính tới lúc này, so với cả ngày hôm qua' : `So với ${ky.chu(...d.truoc)}`;
        const daGiao = gk(y => y.da_giao), daThu = gk(y => y.da_thu), hong = gk(hong_), hongT_ = gk(hong_, 1), donH = gk(y => hong_(y) == null ? null : y.don), donHT = gk(y => hong_(y) == null ? null : y.don, 1);
        const lai = pt(gk(y => y.don_cu), gk(y => y.don_dem)), laiT = pt(gk(y => y.don_cu, 1), gk(y => y.don_dem, 1)), hp = pt(hong, donH + hong), hpT = pt(hongT_, donHT + hongT_), coH = T?.du_an.filter(x => hong_(x.nay) != null).length;
        const coAds = T?.du_an.filter(x => x.nay?.ads) || [], chi = gop(coAds, x => x.nay.ads.chi), dtAds = gop(coAds, x => x.nay.ads.dt), chiT = coAds.some(x => adsTruoc(x) == null) ? null : gop(coAds, adsTruoc), hh = T && gop(T.du_an, x => x.hoa_hong), coHhT = T?.du_an.filter(x => x.hoa_hong != null).every(x => hhTruoc(x) != null), hhT = coHhT ? gop(T.du_an, hhTruoc) : null, coHh = T?.du_an.filter(x => x.hoa_hong != null).length;
        const dang = T && gop(T.du_an, x => x.ton?.dang_giao?.tien), cho = T ? '' : 'dang-nap', thieu = (n, t) => T && n < T.du_an.length && n ? `${n}/${T.du_an.length} dự án ${t}` : '';
        const dem = f => T ? T.du_an.filter(x => x.nay && f(x) != null).length : 0, buoc = (ten, n, giai, co) => html`<div title="${giai}"><span>${ten}</span><b class="so">${T ? viet(n, 'gon') : '…'}</b><i style="--w:${Math.min(100, pt(n, tong('doanh_so')) || 0).toFixed(1)}%"></i>${thieu(co, 'có số') ? html`<small>${thieu(co, 'có số')}</small>` : ''}</div>`;
        return html`<div class="tq-dau"><section class="tq-lon"><div class="tq-ds"><span>Doanh số ${k === 'chon' ? 'trong kỳ' : ky.DS.find(x => x[0] === k)[1].toLowerCase()}</span><b class="so">${tong('doanh_so') == null && ds.some(x => x.du === false) ? THIEU : viet(tong('doanh_so'), 'tien')}</b><p title="${truocChu}">${doiKy(tong('doanh_so'), tr('doanh_so'))} ${caNgay && tr('doanh_so') ? html`<span data-ca-ngay>so với cả ngày hôm qua</span>` : ''} ${k === 'nay' ? '' : nay('doanh_so') == null ? 'Hôm nay chưa có số' : html`Hôm nay <b class="so">${viet(nay('doanh_so'), 'gon')}</b>, ${fmt.so(nay('don_moi') || 0)} đơn${nayChua.length ? `, chưa gồm ${nayChua.join(', ')}` : ''}`}</p>${conThieu(ds).length ? html`<p data-chua-du>Chưa gồm đủ số của ${conThieu(ds).join(', ')}</p>` : ''}${daTat(ds).length ? html`<p data-da-tat>${daTat(ds).join(', ')} đã tắt</p>` : ''}</div>
            <div class="tq-tia" data-tia></div>
            <div class="tq-buoc ${cho}">${buoc('Đã giao xong', daGiao, 'Đơn giao xong trong kỳ, kể cả đơn lên từ kỳ trước', dem(x => x.nay.da_giao))}${buoc('Đã thu tiền', daThu, 'Tiền ghi nhận thu trong kỳ. POS Cake không báo lúc thu tiền nên dự án lấy đơn từ đó chưa có số này', dem(x => x.nay.da_thu))}${buoc('Đang trên đường', dang, 'Tiền các đơn đang giao lúc này, chưa chắc thu được', dem(x => x.ton?.dang_giao))}</div></section>
          <section class="tq-dich ${cho}">${M ? html`${vong(M.muc_tieu ? pt(mDa, M.muc_tieu) : pt(mDa, M.du_bao), '#1f8f7a', M.muc_tieu ? viet(pt(mDa, M.muc_tieu), 'pt') : viet(M.da, 'gon'), M.muc_tieu ? 'mục tiêu tháng' : `tháng ${+M.thang.slice(5)}`)}
            <dl><dt>Từ đầu tháng</dt><dd class="so">${viet(M.da, 'gon')}</dd>${M.da_tat?.length ? html`<dt title="Không gồm ${M.da_tat.join(', ')}. Vòng tròn, dự báo và mục tiêu đều tính trên số này">Của dự án đang bật</dt><dd class="so" data-da-bat>${viet(M.da_bat, 'gon')}</dd>` : ''}<dt title="Tính theo nhịp bán của các ngày đã qua, xét cả thứ trong tuần">Dự báo hết tháng</dt><dd class="so">${viet(M.du_bao, 'gon')}</dd><dt>Mục tiêu</dt><dd class="so">${M.muc_tieu ? viet(M.muc_tieu, 'gon') : App.la('chu') ? html`<button type="button" class="nut be" data-dat>Đặt mục tiêu</button>` : 'Chưa đặt'}</dd>${M.chua_du?.length || M.chua_bao?.length || M.da_tat?.length ? html`<dd class="mo nho-chu tq-thieu">${[M.chua_du?.length && `Từ đầu tháng chưa đủ số của ${M.chua_du.join(', ')}`, M.chua_bao?.length && `Chưa dự báo được cho ${M.chua_bao.join(', ')}`, M.da_tat?.length && `Vòng tròn, dự báo, mục tiêu không gồm ${M.da_tat.join(', ')} đã tắt`].filter(Boolean).join('. ')}.</dd>` : ''}</dl>` : html`<p class="mo">Đang tính dự báo…</p>`}</section></div>
          <div class="dai-so tq-so ${cho}">${oSo({ ten: 'Đơn', so: viet(tong('don_moi')), doi: doiKy(tong('don_moi'), tr('don_moi')), phu: [tong('don_moi') ? `${BD.tienGon(tong('doanh_so') / tong('don_moi'))} mỗi đơn` : '', ghiThieu(ds)].filter(Boolean).join(', '), giai: truocChu })}
            ${oSo({ ten: 'Khách mới', so: viet(tong('khach_moi')), doi: doiKy(tong('khach_moi'), tr('khach_moi')), phu: html`Tổng ${viet(gop(ds, x => x.nay.khach_tong))} khách${ghiThieu(ds) && `, ${ghiThieu(ds)}`}`, giai: `Khách còn trong kho mà đã có đơn thì tính vào cả Khách mới và Tổng, như màn Khách. Khách trong kho chưa có đơn thì không. ${truocChu}` })}
            ${oSo({ ten: 'Khách cũ mua lại', so: vT(lai, 'pt'), doi: lai != null && laiT != null ? doiKy(lai, laiT, { diem: true }) : '', phu: T && gk(y => y.don_cu) != null ? html`${viet(gk(y => y.don_cu))} đơn` : '', giai: 'Phần đơn đến từ khách đã từng mua' })}
            ${oSo({ ten: 'Hoàn, hủy', so: vT(hp, 'pt'), doi: hp != null && hpT != null ? doiKy(hp, hpT, { diem: true, nguoc: true }) : '', phu: T && hong != null ? [`${fmt.so(gk(y => y.hoan))} hoàn, ${fmt.so(gk(y => y.huy))} hủy`, thieu(coH, 'có số')].filter(Boolean).join(', ') : '', giai: `Trong các đơn lên trong kỳ, tới lúc này bao nhiêu đơn đã hoàn, hủy. Đơn mới lên còn đang giao nên số của kỳ này có thể còn tăng. ${truocChu}` })}
            ${oSo({ ten: 'Chi quảng cáo', so: vT(chi, 'gon'), doi: chi != null && chiT != null ? doiKy(chi, chiT) : '', phu: chi ? html`ROAS ${viet(dtAds / chi, 'lan')}` : '', giai: thieu(coAds.length, 'có số quảng cáo') || truocChu })}
            ${oSo({ ten: 'Hoa hồng ước tính', so: vT(hh, 'gon'), doi: hh != null && hhT > 0 ? doiKy(hh, hhT) : '', phu: thieu(coHh, 'có mức'), giai: 'Dự án có bảng Google Sheet thì theo công thức trên đó, dự án khác theo mức đã đặt ở Mục tiêu, hoa hồng' })}</div>`;
      };

      const veCanh = () => html`<section class="khoi tq-canh"><div class="khoi-dau"><h2>Cần chú ý</h2><small class="mo">Máy tự soi từ số thật</small></div>${T.canh.length ? html`<ul>${T.canh.map(c => html`<li class="${c.muc}"><i>${icon(DUOI[c.muc][0])}</i><div><b>${c.ten}</b><p>${c.ct}</p></div>${c.man ? html`<a class="nut be" href="${c.man}">Mở</a>` : ''}</li>`)}</ul>` : trong('Không có gì bất thường')}</section>`;
      const veNay = () => {
        const Q = T.quan_so, H = T.he_thong, on_ = T.nguoi.filter(n => ['on', 'lam'].includes(tinhTrang(n))), nghi = T.nguoi.filter(n => tinhTrang(n) === 'nghi'), M = { tot: ['Hệ thống ổn', '#1f8f7a'], canh: ['Có chỗ nên xem', '#c08a1e'], nguy: ['Cần xử lý ngay', '#b3261e'] };
        return html`<section class="khoi tq-nay"><h2>Lúc này</h2><div class="tq-nay-o">${vong(pt(Q.online, Q.tong), '#2f62b5', html`${Q.online}<em>/${Q.tong}</em>`, 'online')}
            <div class="tq-ai">${on_.length ? html`<ul>${on_.slice(0, 5).map(n => html`<li>${chuDau(n.ten, '', n)}<div><b>${n.ten}</b><small>${n.dang_o || TT[tinhTrang(n)][0]}</small></div><i class="tq-cham"></i></li>`)}</ul>${on_.length > 5 ? html`<small class="mo">và ${on_.length - 5} người nữa</small>` : ''}` : html`<p class="mo">Chưa ai mở CRM lúc này</p>`}</div></div>
          <p class="tq-qs"><span><b class="so">${Q.dang_lam}</b> đang làm việc</span><span><b class="so">${Q.nghi}</b> nghỉ${nghi.length ? `: ${nghi.slice(0, 3).map(n => n.ten).join(', ')}` : ''}</span>${Q.chua_cham ? html`<span><b class="so">${Q.chua_cham}</b> chưa vào ca</span>` : ''}</p>
          ${H ? html`<a class="tq-he" href="#suc-khoe">${vong(pt(H.tot, H.tong), M[H.muc][1], html`${H.tot}<em>/${H.tong}</em>`, 'mục tốt')}<div><b>${M[H.muc][0]}</b><small>${[H.viec.length ? H.viec.slice(0, 2).map(v => v.ten).join(', ') : 'Tốc độ, bảo mật, dữ liệu đều tốt', H.loi_mo ? `${H.loi_mo} lỗi chưa sửa` : ''].filter(Boolean).join('. ')}</small></div>${icon('phai')}</a>` : ''}</section>`;
      };

      const veNguoi = () => {
        const dem = {}, max = Math.max(1, ...T.nguoi.map(n => n.tien || 0)), maxV = Math.max(1, ...T.nguoi.map(n => (n.qua_han || 0) + (n.viec_nay || 0) + (n.sap || 0)));
        T.nguoi.forEach(n => { const t = tinhTrang(n); dem[t] = (dem[t] || 0) + 1; });
        const ds = T.nguoi.filter(n => !locN || tinhTrang(n) === locN), cg = T.chua_gan.filter(x => x.don || x.viec), P = ma => cua(ma)?.ten || d.dv?.find(x => x.ma === ma)?.ten || ma;
        const o = $('[data-nguoi]', el);
        ve(o, html`<div class="khoi-dau"><h2>Từng người</h2></div><div class="tq-loc">${Tam.nhom({ thuoc: 'data-loc-n', dang: locN, nhan: 'Tình trạng', ds: [{ khoa: '', ten: 'Tất cả', so: T.nguoi.length, icon: 'khach', mau: 'tim' }, ...Object.entries(TT).filter(([t]) => dem[t]).map(([t, v]) => ({ khoa: t, ten: v[0], so: dem[t], icon: TT_HINH[t][0], mau: TT_HINH[t][1] }))] })}</div>
          ${cg.length ? html`<p class="nhac vang tq-cg">${icon('canh')}<span>${[cg.some(x => x.don) && `Đơn chưa rõ người bán, chưa tính vào bảng dưới: ${cg.filter(x => x.don).map(x => `${P(x.ma)} ${fmt.so(x.don)} đơn, ${BD.tienGon(x.tien)}`).join('; ')}`, cg.some(x => x.viec) && `Việc chưa giao cho ai: ${cg.filter(x => x.viec).map(x => `${P(x.ma)} ${fmt.so(x.viec)}`).join(', ')}`].filter(Boolean).join('. ')}.</span></p>` : ''}<div class="bang the" data-bn></div>`);
        const viec = n => { const [a, b, c] = [n.qua_han || 0, n.viec_nay || 0, n.sap || 0], t = a + b + c; return t ? html`<div class="tq-viec" title="Quá hạn ${a}, hôm nay ${b}, sắp tới ${c}. Dự án Dịch vụ chỉ tính việc chưa gửi duyệt"><span style="width:${(t / maxV * 100).toFixed(1)}%">${[[a, 'do'], [b, 'vang'], [c, 'xanh']].map(([v, m]) => v ? html`<i class="${m}" style="flex:${v}"></i>` : '')}</span></div><small>${[a ? html`<b class="qua-han">${a} quá hạn</b>` : '', b ? `${b} hôm nay` : '', c ? `${c} sắp tới` : ''].filter(Boolean).map((x, i) => html`${i ? ', ' : ''}${x}`)}</small>` : n.chua?.length ? html`<span class="mo">${n.chua.every(m => [...d.ds, ...d.dv || []].find(x => x.ma === m)?.tat) ? 'Dự án đã tắt' : 'Chưa lấy được số'}</span>` : html`<span class="mo">Không có việc chờ</span>`; };
        /* Dự án chưa trả lời thì số của người ở đó là chưa biết, không phải 0 và không phải không bán hàng */
        const sn = (n, v) => v == null && n.chua?.length ? '–' : fmt.so(v || 0), chuaBan = n => (n.chua || []).map(m => d.ds.find(x => x.ma === m)).filter(Boolean), chuBan = (n, dau) => { const [c, t] = [false, true].map(v => chuaBan(n).filter(x => !!x.tat === v).map(x => x.ten).join(', ')); return [c && `${dau} ${c}`, t && `${t} đã tắt`].filter(Boolean).join(', '); };
        const bang = ds1 => html`<table><thead><tr><th>Nhân viên</th><th>Lúc này</th><th>Việc được giao</th><th class="phai-chu">Đã làm trong kỳ</th><th class="phai-chu">Khách phụ trách</th><th class="phai-chu">Đơn</th><th>Doanh số</th></tr></thead><tbody>${ds1.map(n => { const t = tinhTrang(n); return html`<tr>
          <td class="dau-the"><div class="co-dd">${chuDau(n.ten, '', n)}<div><b>${n.ten}</b><small>${[n.chuc || n.phong, n.cua.map(x => P(x.ma)).join(', ')].filter(Boolean).join(' · ')}</small></div></div></td>
          <td data-nhan="Lúc này"><span class="nhan ${TT[t][1]}">${TT[t][0]}</span><small class="mo tq-nho">${t === 'on' ? n.dang_o : t === 'nghi' ? n.cong?.ly_do || '' : n.cuoi ? `CRM ${gio(n.cuoi)}` : ''}${n.giay >= 60 ? `, dùng ${n.giay >= 3600 ? `${Math.floor(n.giay / 3600)} giờ ` : ''}${Math.floor(n.giay % 3600 / 60)} phút` : ''}</small></td>
          <td class="tq-cv" data-nhan="Việc được giao">${viec(n)}</td><td class="phai-chu so" data-nhan="Đã làm trong kỳ">${sn(n, n.xong)} việc<small class="mo tq-nho">${sn(n, n.lien_he)} lần liên hệ</small></td><td class="phai-chu so" data-nhan="Khách phụ trách">${sn(n, n.khach)}</td><td class="phai-chu so" data-nhan="Đơn">${sn(n, n.don)}</td>
          ${n.tien == null ? html`<td class="mo" data-nhan="Doanh số">${chuaBan(n).length ? chuBan(n, 'Chưa lấy được số của') : 'Không bán hàng'}</td>` : html`<td class="tq-tien" data-nhan="Doanh số" title="${n.cua.map(x => `${P(x.ma)}: ${fmt.tien(x.tien || 0)}`).join('\n')}"><div><b class="so">${BD.tienThe(n.tien || 0)}</b> ${n.tien_truoc ? doiKy(n.tien, n.tien_truoc) : ''}</div>${chuaBan(n).length ? html`<small class="mo tq-nho">${chuBan(n, 'chưa gồm')}</small>` : ''}${BD.vach(n.tien || 0, max)}</td>`}</tr>`; })}</tbody></table>`;
        ds.length ? App.chiaTrang($('[data-bn]', o), ds, bang) : ve($('[data-bn]', o), trong('Không có ai ở mục này'));
      };

      /* Bốn góc nhìn theo dự án, mỗi góc một bảng gọn: [tên cột, lấy số từ (gom sẵn, toàn cảnh), dạng, kỳ trước, tăng là xấu] */
      const GOC = {
        ban: ['Bán hàng', [['Doanh số', x => x.ky.doanh_so, 'tien', x => x.truoc.doanh_so], ['Đơn', x => x.ky.don_moi, 'so', x => x.truoc.don_moi], ['Trung bình mỗi đơn', x => x.ky.don_moi ? x.ky.doanh_so / x.ky.don_moi : null, 'gon'], ['Khách mới', x => x.ky.khach_moi, 'so', x => x.truoc.khach_moi], ['Hoàn, hủy', (x, t) => hong_(t?.nay) == null ? null : pt(hong_(t.nay), t.nay.don + hong_(t.nay)), 'pt'], ['Việc quá hạn', x => x.nay.qua_han, 'xau']]],
        tien: ['Dòng tiền', [['Doanh số', x => x.ky.doanh_so, 'tien'], ['Đã giao xong', (x, t) => t?.nay?.da_giao, 'gon'], ['Đã thu tiền', (x, t) => t?.nay?.da_thu, 'gon'], ['Đang giao', (x, t) => t?.ton?.dang_giao?.tien, 'gon'], ['Tiền hoàn, hủy về trong kỳ', (x, t) => t?.nay?.tien_hoan == null ? null : t.nay.tien_hoan + t.nay.tien_huy, 'gon'], ['Giảm giá', (x, t) => t?.nay?.giam, 'gon'], ['Phí vận chuyển', (x, t) => t?.nay?.phi_vc, 'gon']]],
        khach: ['Khách cũ', [['Khách đã mua', (x, t) => t?.khach?.da_mua, 'so'], ['Mua từ 2 lần', (x, t) => t?.khach?.mua_lai, 'so'], ['Tỷ lệ quay lại', (x, t) => pt(t?.khach?.mua_lai, t?.khach?.da_mua), 'pt'], ['Đơn khách cũ trong kỳ', (x, t) => pt(t?.nay?.don_cu, t?.nay?.don_dem), 'pt', (x, t) => pt(t?.truoc?.don_cu, t?.truoc?.don_dem)], ['Tiền từ khách cũ', (x, t) => t?.nay?.tien_cu, 'gon'], ['Quá 90 ngày chưa mua', (x, t) => t?.khach?.ngu, 'so'], ['Chưa ai chăm', (x, t) => t?.khach?.chua_giao, 'so']]],
        ads: ['Quảng cáo, hoa hồng', [['Chi quảng cáo', (x, t) => t?.nay?.ads?.chi, 'gon', (x, t) => adsTruoc(t)], ['Doanh thu từ quảng cáo', (x, t) => t?.nay?.ads?.dt, 'gon'], ['ROAS', (x, t) => t?.nay?.ads?.roas, 'lan'], ['ROAS hòa vốn', (x, t) => t?.nay?.ads?.hoa_von, 'lan'], ['Chi mỗi đơn', (x, t) => t?.nay?.ads?.don ? t.nay.ads.chi / t.nay.ads.don : null, 'gon'], ['Hoa hồng ước tính', (x, t) => t?.hoa_hong, 'gon', (x, t) => hhTruoc(t) > 0 ? hhTruoc(t) : null]]],
      };
      const veDuAn = ds => {
        const cot = GOC[xem][1], o = $('[data-da]', el), cong = c => ['tien', 'gon', 'so', 'xau'].includes(c[2]) && !/Trung bình|mỗi/.test(c[0]) ? gop(ds, x => c[1](x, cua(x.ma))) : undefined;
        ve(o, html`<div class="khoi-dau"><h2>Theo dự án</h2><div class="tab" role="group" aria-label="Góc nhìn">${Object.entries(GOC).map(([v, g]) => html`<button type="button" data-xem="${v}" aria-pressed="${String(v === xem)}">${g[0]}</button>`)}</div></div>
          <div class="bang the"><table><thead><tr><th>Dự án</th>${cot.map(c => html`<th class="phai-chu">${c[0]}</th>`)}<th></th></tr></thead><tbody>${ds.map(x => { const t = cua(x.ma); return html`<tr><td class="dau-the"><div class="co-dd">${ttLogo(x)}<div><b>${x.ten}</b>${x.trang_thai !== 'chay' ? html`<small class="qua-han">${x.tat ? 'Đã tắt' : x.trang_thai === 'tat' ? 'Đang tắt' : 'Đang mở lại'}</small>` : x.du === false ? html`<small class="qua-han">${moiToi(x)}</small>` : t?.loi ? html`<small class="qua-han">${t.loi}</small>` : html`<small>${xem === 'ads' ? t?.ads_nguon || (t ? 'Chưa nối số quảng cáo' : '') : t?.nguon ? ['Nguồn: ' + t.nguon.chu, t.nguon.cho?.chu].filter(Boolean).join('. ') : x.mo_ta || ''}</small>`}</div></div></td>
            ${cot.map(c => { const v = c[1](x, t), tr = x.truoc_thieu || x.lech_ky && c[1].length === 1 ? null : c[3]?.(x, t); return html`<td class="phai-chu so ${c[2] === 'xau' && v ? 'qua-han' : ''}" data-nhan="${c[0]}">${!T && c[1].length > 1 ? '…' : v == null && x.du === false && c[1].length === 1 ? x.tat ? html`<span class="mo tq-chua">Đã tắt</span>` : THIEU : viet(v, c[2])}${v != null && tr != null ? html` ${doiKy(v, tr, { diem: c[2] === 'pt' })}` : ''}</td>`; })}
            <td class="goc-the">${x.vao ? html`<a class="nut be" href="/${x.ma}/">Vào</a>` : App.la('chu') ? html`<a class="nut be phu" href="#nhan-su?id=${App.me.id}" title="Bạn chưa có hồ sơ trong dự án này">Thêm tôi</a>` : ''}</td></tr>`; })}
            ${ds.length > 1 ? html`<tr class="tq-tong"><td class="dau-the"><b>Tổng</b>${ghiThieu(ds) ? html`<small class="mo tq-nho">${ghiThieu(ds)}</small>` : ''}</td>${cot.map(c => { const v = cong(c); return html`<td class="phai-chu so" data-nhan="${c[0]}">${v === undefined ? '' : viet(v, c[2])}</td>`; })}<td></td></tr>` : ''}</tbody></table></div>`);
      };

      /* Dự án Dịch vụ không có doanh số nên không nằm trong các số ở trên: xem tiến độ và chỗ đang chờ */
      const veDv = dv => html`<section class="khoi" data-dv-khoi><div class="khoi-dau"><h2>Dự án dịch vụ</h2><small class="mo">Tính tới lúc này, không theo kỳ đang chọn</small></div><div class="bang the"><table><thead><tr><th>Dự án</th><th>Tiến độ</th><th class="phai-chu">Chờ Hải Phong duyệt</th><th class="phai-chu">Chờ khách duyệt</th><th class="phai-chu">Trễ hạn</th><th class="phai-chu">Chưa giao</th><th></th></tr></thead><tbody>${dv.map(x => { const s = x.so, o = (k, ten, xau) => html`<td class="phai-chu so ${xau && s?.[k] ? 'qua-han' : ''}" data-nhan="${ten}">${s ? fmt.so(s[k]) : CHUA}</td>`; return html`<tr>
          <td class="dau-the"><div class="co-dd">${ttLogo(x)}<div><b>${x.ten}</b>${x.trang_thai !== 'chay' ? html`<small class="qua-han">${x.trang_thai === 'tat' ? 'Đang tắt' : 'Đang mở lại'}</small>` : html`<small>${s?.khach ? 'Làm cho ' + s.khach : x.mo_ta}</small>`}</div></div></td>
          <td class="tq-dv" data-nhan="Tiến độ">${!s ? CHUA : s.tong ? html`<div><b class="so">${s.xong}/${s.tong}</b> hạng mục</div>${BD.vach(s.xong, s.tong)}` : html`<span class="mo">Chưa có hạng mục</span>`}</td>
          ${o('cho_hp', 'Chờ Hải Phong duyệt')}${o('cho_khach', 'Chờ khách duyệt')}${o('tre', 'Trễ hạn', true)}${o('chua_giao', 'Chưa giao')}
          <td class="goc-the">${x.vao ? html`<a class="nut be" href="/${x.ma}/">Vào</a>` : App.la('chu') ? html`<a class="nut be phu" href="#nhan-su?id=${App.me.id}" title="Bạn chưa có hồ sơ trong dự án này">Thêm tôi</a>` : ''}</td></tr>`; })}</tbody></table></div></section>`;

      const veNgay = ds => {
        /* Màu đi theo dự án (thứ tự cố định), không theo hạng */
        const co = ds.map((x, i) => ({ x, mau: BD.MAU[i] || BD.XAM })).filter(({ x }) => x.ngay[so[0]]), nhan = d.ngay.map(fmt.ngayNgan);
        const loat = co.slice(0, 5).map(({ x, mau }) => ({ ten: x.ten, so: x.ngay[so[0]], mau }));
        if (co.length > 5) loat.push({ ten: 'Khác', mau: BD.XAM, so: d.ngay.map((_, i) => gop(co.slice(5), ({ x }) => x.ngay[so[0]][i])) });
        const thieu = d.ngay.map(n => ds.filter(x => !x.tat && x.thieu_tu && n >= x.thieu_tu).map(x => x.ten));
        const h = $('[data-hinh]', el);
        if (!h) return;
        if (!co.length) return ve(h, trong('Chưa dự án nào nộp số này'));
        ve(h, html`${loat.length > 1 ? BD.chuGiai(loat) : ''}<div data-bd></div>${thieu.some(t => t.length) ? html`<p class="mo nho-chu">Ngày có khung nét đứt là chưa đủ số mọi dự án.</p>` : ''}${BD.bangSo({ nhan: nhan.map((t, i) => thieu[i].length ? html`${t} <small class="mo">chưa đủ số: ${thieu[i].join(', ')}</small>` : t), loat, dang: so[2], dau: 'Ngày' })}`);
        BD.cot($('[data-bd]', h), { nhan, loat, dang: so[2], chong: true, cao: 230, thieu, moTa: so[1] + ' từng ngày' });
      };

      const ve_ = () => {
        const ds = d.ds, dv = d.dv || [], luc = [...ds, ...dv].filter(x => !x.tat).map(x => x.luc).filter(Boolean).sort()[0], tat = ds.filter(x => x.trang_thai !== 'chay'), cu = ds.filter(x => x.trang_thai === 'chay' && x.du === false), P = T?.luong;
        if (!ds.length && dv.length) return ve(el, html`<div class="dau"><div><h1>Tổng quan</h1><p class="mo tq-luc"><i class="tq-cham"></i>${luc ? 'Số lúc ' + gio(luc) : ''}, ${dv.length} dự án</p></div></div>${veDv(dv)}${T ? html`<div class="tq-hai">${veCanh()}${veNay()}</div>` : ''}`);
        if (!ds.length) return ve(el, html`<div class="dau"><h1>Tổng quan</h1></div><div class="khoi">${trong('Chưa có dự án nào để xem', App.la('chu') ? 'Mở mục Dự án để thêm dự án đầu tiên.' : 'Nhờ Chủ hệ thống cho bạn xem tổng quan của dự án.')}</div>`);
        ve(el, html`<div class="dau"><div><h1>Tổng quan</h1><p class="mo tq-luc"><i class="tq-cham"></i>${ds.some(x => x.dang_lay) ? 'Đang lấy số mới' : luc ? 'Số lúc ' + gio(luc) : ''}, ${ds.length + dv.length} dự án</p></div>${App.la('chu') ? html`<button type="button" class="nut" data-dat>${icon('diem')}Mục tiêu, hoa hồng</button>` : ''}</div>
          ${thanhKy(k, tu, den)}
          ${tat.length ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>${tat.map(x => `${x.ten} ${x.tat ? 'đã tắt' : x.trang_thai === 'tat' ? 'đang tắt' : 'đang mở lại'}, ${x.luc ? 'số dưới đây lấy lúc ' + gio(x.luc) : 'chưa lấy được số'}`).join('. ')}.</span></p>` : ''}
          ${cu.length ? html`<p class="nhac vang tt-duoi" data-cu>${icon('canh')}<span>${cu.map(x => `${x.ten}: ${moiToi(x).toLowerCase()}`).join('. ')}. CRM tự lấy lại mỗi vài phút, phần thiếu chưa có trong các số dưới đây.</span></p>` : ''}
          ${T?.du_an.some(x => x.mau) ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>${T.du_an.filter(x => x.mau).map(x => x.ten).join(', ')} đang có dữ liệu mẫu. Các số dưới đây không tính phần mẫu.</span></p>` : ''}
          ${hongT ? html`<p class="nhac do tt-duoi">${icon('canh')}<span>Chưa lấy được phần chi tiết: ${hongT}</span></p>` : ''}
          ${veTren(ds)}
          ${T ? html`<div class="tq-hai">${veCanh()}${veNay()}</div>` : hongT ? '' : html`<div class="tq-hai"><section class="khoi tq-cho"></section><section class="khoi tq-cho"></section></div>`}
          ${T ? html`<section class="khoi" data-nguoi></section>` : ''}<section class="khoi" data-da></section>${dv.length ? veDv(dv) : ''}
          ${d.ngay.length < 2 ? '' : html`<section class="khoi tq-ngay"><div class="khoi-dau"><h2>Từng ngày</h2><div class="tab" role="group" aria-label="Chỉ số">${SO.map(([v, t]) => html`<button type="button" data-so="${v}" aria-pressed="${String(v === so[0])}">${t}</button>`)}</div></div><div data-hinh></div></section>`}
          ${P ? html`<p class="mo nho-chu tt-tren">Chi phí lương tháng ${+P.thang.slice(5)}${P.chot ? '' : P.dang_chay ? ', tạm tính tới hôm nay, gồm cả ngày lễ và phép đã duyệt sắp tới' : ', tạm tính vì lương chưa duyệt'}: <b class="so">${fmt.tien(P.tong)}</b>${P.chua_muc ? `, chưa gồm ${P.chua_muc} người chưa có mức lương` : ''}${P.thieu_cong ? `, chưa gồm ${P.thieu_cong} người không có trong bảng công đã chốt` : ''}. <a href="#bang-luong">Mở bảng lương</a></p>` : ''}`);
        /* Ngày còn dự án chưa gom trọn thì bỏ khỏi đường này, không kéo xuống 0 */
        const ngay = d.ngay.map((n, i) => ds.some(x => !x.tat && x.luc && x.thieu_tu && n >= x.thieu_tu) ? null : ds.reduce((a, x) => a + (x.ngay.doanh_so?.[i] || 0), 0)).filter(v => v != null);
        if (ngay.length > 2) ve($('[data-tia]', el), BD.tia(ngay, { rong: 420, cao: 64 }));
        veDuAn(ds); veNgay(ds); if (T) veNguoi();
      };

      const dat = () => {
        const m = App.modal({ tieuDe: 'Mục tiêu, hoa hồng', nut: 'Lưu', than: html`<p class="mo tt-duoi">Để trống ô nào thì Tổng quan ghi "chưa có" ở ô đó. Mức này chỉ để tính trên màn Tổng quan, không đổi bảng lương.</p>${(T?.du_an || []).map(x => html`<fieldset class="tq-dat"><legend>${x.ten}</legend>${o('Mục tiêu doanh số mỗi tháng', html`<input name="mt_${x.ma}" inputmode="numeric" placeholder="Ví dụ 900.000.000" value="${x.dat.muc_tieu ? fmt.so(x.dat.muc_tieu) : ''}">`)}
            ${x.hoa_hong_cach === 'rieng' ? html`<p class="mo nho-chu">Hoa hồng tính theo công thức riêng của dự án, giống màn Phân tích Ads.</p>` : html`${o('Hoa hồng công ty nhận, % trên tiền đã giao', html`<input name="hh_${x.ma}" inputmode="decimal" placeholder="Ví dụ 25" value="${x.dat.hoa_hong != null ? String(x.dat.hoa_hong).replace('.', ',') : ''}">`)}<label class="chon"><input type="checkbox" name="ta_${x.ma}" ${x.dat.tru_ads ? 'checked' : ''}> Trừ chi quảng cáo</label>`}</fieldset>`)}`,
          luu: async f => {
            for (const x of T.du_an) {
              const mt = String(f['mt_' + x.ma] || '').replace(/\D/g, ''), hh = String(f['hh_' + x.ma] ?? '').trim().replace(',', '.');
              if (hh && !(+hh >= 0 && +hh <= 100)) throw new Error(`${x.ten}: phần trăm hoa hồng từ 0 đến 100`);
              const moi = { muc_tieu: mt ? +mt : null, hoa_hong: x.hoa_hong_cach === 'rieng' ? x.dat.hoa_hong : hh ? +hh : null, tru_ads: x.hoa_hong_cach === 'rieng' ? x.dat.tru_ads : !!f['ta_' + x.ma] };
              if (JSON.stringify(moi) !== JSON.stringify({ muc_tieu: x.dat.muc_tieu, hoa_hong: x.dat.hoa_hong, tru_ads: x.dat.tru_ads })) await api.post('/tt/api/toan-canh/dat', { ma: x.ma, ...moi });
            }
            App.toast('Đã lưu'); T = await layT(); ve_();
          } });
        return m;
      };
      const lamT = async (san, lan = 0) => {
        const { t, e } = await (san || layT().then(t => ({ t }), e => ({ e }))), giong = t && T && JSON.stringify({ ...t, luc: 0, dang_moi: 0 }) === JSON.stringify({ ...T, luc: 0, dang_moi: 0 });
        if (t) { T = t; hongT = ''; } else if (!T) hongT = e.message;
        if (t?.dang_moi && lan < 3) setTimeout(() => { if (el.isConnected && !document.hidden) lamT(null, lan + 1); }, 2000);
        if (el.isConnected && !giong && !$('dialog[open]')) ve_();
      };
      ve_();
      ganKy(el, r => di(ky.q(r.ky, r.tu, r.den)));
      on(el, 'click', '[data-so]', b => di({ so: b.dataset.so }));
      on(el, 'click', '[data-xem]', b => { const y = scrollY; di({ xem: b.dataset.xem === 'ban' ? '' : b.dataset.xem }); requestAnimationFrame(() => scrollTo(0, y)); });
      on(el, 'click', '[data-loc-n]', b => { locN = b.dataset.locN; veNguoi(); });
      on(el, 'click', '[data-dat]', dat);
      lamT(dauT);
      /* Số tươi về sau thì tự vẽ lại; để màn mở cả ngày thì một phút lấy một lần. Đang mở hộp hay lật trang thì thôi */
      const theo = lan => setTimeout(async () => {
        if (!el.isConnected) return;
        if (!document.hidden && !$('dialog[open]')) {
          const moi = await lay().catch(() => null), dau = x => JSON.stringify([...x.ds, ...x.dv].map(y => [y.luc, y.trang_thai, y.dang_lay, y.so]));
          if (moi && el.isConnected && dau(moi) !== dau(d)) { d = moi; await lamT(); }
        }
        theo(lan + 1);
      }, d.ds.some(x => x.dang_lay) && lan < 15 ? 2000 : 60000);
      theo(0);
    },
  });
})();
