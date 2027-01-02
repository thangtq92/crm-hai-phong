'use strict';
/* Trang của tôi: màn đầu tiên sau khi đăng nhập. Câu của ngày, số của mình hôm nay, việc được giao, chấm công, bảng Vinh danh (vinh-danh.js) */
(() => {
  const KY = [['nay', 'Hôm nay'], ['7', '7 ngày'], ['thang', 'Tháng này']];
  const gonTien = n => { n = Number(n || 0); const a = Math.abs(n), v = (x, d) => (n / x).toLocaleString('vi-VN', { maximumFractionDigits: d }); return a >= 1e9 ? v(1e9, 2) + ' tỷ' : a >= 1e6 ? v(1e6, 1) + 'tr' : a >= 1e3 ? v(1e3, 0) + 'k' : fmt.so(n) + 'đ'; };
  const chao = () => { const g = new Date().getHours(); return g < 11 ? 'Chào buổi sáng' : g < 14 ? 'Chào buổi trưa' : g < 18 ? 'Chào buổi chiều' : 'Chào buổi tối'; };
  App.gonTien = gonTien;

  /* Mỗi ngày một câu, mỗi người một câu khác nhau; bấm nút thì sang câu kế */
  let nhich = 0;
  const cauNay = ds => ds.length ? ds[(Math.floor(Date.parse(homNay()) / 864e5) + App.me.id * 7 + nhich) % ds.length] : null;
  const veCau = c => c ? html`<blockquote><small>${c.ten}</small><p>${c.cau}</p></blockquote>` : '';
  const anhCau = c => `background-image:linear-gradient(90deg,#0b2347f2 0%,#0b2347c9 34%,#0b234740 62%,#0b234700 82%),url(/tt/img/cn-${c?.cd || 'khoi-dau'}.jpg)`;
  const bia = D => { const c = cauNay(D.cham_ngon), da = D.du_an.slice(0, 4); return html`<section class="tto-bia" style="${anhCau(c)}" data-bia>
      <div class="tto-chao">${chuDau(D.ten, 'lon', App.me)}<div><h1>${chao()}, ${D.ten.trim().split(/\s+/).at(-1)}</h1><p>${thuNgay(homNay())}${D.phong ? ` · ${D.phong}` : ''}</p></div></div>
      <div class="tto-cau" data-cau>${veCau(c)}</div>
      <div class="tto-vao">${da.map(d => html`<a href="${d.duong}" data-roi title="Vào ${d.ten}">${ttLogo(d)}<b>Vào ${d.ten}</b>${icon('phai')}</a>`)}${D.du_an.length > 4 ? html`<a href="#chon"><b>Xem đủ ${D.du_an.length} dự án</b>${icon('phai')}</a>` : ''}</div>
      ${D.cham_ngon.length > 1 ? html`<button type="button" class="nut-icon tto-doi" data-doi title="Câu khác" aria-label="Xem câu khác">${icon('lap')}</button>` : ''}</section>`; };

  const lech = (nay, truoc, chu) => truoc > 0 ? `${nay >= truoc ? 'Tăng' : 'Giảm'} ${Math.abs(Math.round((nay - truoc) * 100 / truoc))}% so với ${chu}` : '';
  const oSo = (D, s, k) => { const nay = k === 'nay', truoc = nay ? 'hôm qua' : 'kỳ trước', cty = s === D.cty; return Tam.nhom({ nhan: 'Số của kỳ đang xem', ds: [
    { ten: cty ? 'Doanh số công ty' : 'Doanh số của tôi', icon: 'tien', mau: 'xanh', so: s.tien == null ? '–' : gonTien(s.tien), phu: s.tien == null ? 'Chưa có số' : lech(s.tien, s.tien_truoc, truoc), giai: s.tien == null ? '' : fmt.tien(s.tien) },
    { ten: 'Đơn đã chốt', icon: 'don', mau: 'la', so: s.don == null ? '–' : s.don, phu: s.don > 0 && s.tien ? `Trung bình ${gonTien(s.tien / s.don)} một đơn` : s.don == null ? 'Chưa có số' : '' },
    { ten: 'Khách mới', icon: 'khach', mau: 'tim', so: (cty ? s.khach : s.khach_moi) ?? '–', phu: cty ? s.khach == null ? 'Chưa có số' : '' : `${fmt.so(s.lien_he)} lượt liên hệ` },
    ...(cty ? [] : [{ ten: 'Khách cần gọi', icon: 'goi', mau: 'troi', so: s.viec_nay, phu: `${fmt.so(s.xong)} việc đã xong` },
      { ten: 'Việc khách quá hạn', icon: 'dong_ho', mau: s.qua_han ? 'do' : 'xam', so: s.qua_han, phu: s.qua_han ? 'Làm trước việc khác' : 'Không có, rất tốt' }])] }); };

  /* Ngày chưa gom được thì x[2] là null: ghi Chưa có số, không vẽ thành 0 và không tính vào trung bình */
  const tong = ds => ds.reduce((t, x) => t + (x[2] || 0), 0);
  /* lech: {ngày: [dự án chưa gom trọn ngày đó]}, chỉ số công ty mới có. Ngày đó vẫn cộng phần đã có, nhưng không tính vào trung bình */
  const theBay = (bay, cty, lech = {}) => { const do_ = bay?.filter(x => x[2] != null && lech[x[0]]).length, thieu = bay?.filter(x => x[2] == null).length; return bay ? Tam.tien({ icon: 'bieudo', ten: cty ? 'Doanh số công ty 7 ngày' : 'Doanh số 7 ngày của tôi', so: thieu === bay.length ? 'Chưa có số' : gonTien(tong(bay)), phu: [thieu && `chưa có số ${thieu} ngày`, do_ && `${do_} ngày chưa đủ`].filter(Boolean).join(', '),
    cot: bay.map(x => ({ nhan: x[0] === homNay() ? 'Hôm nay' : fmt.ngayNgan(x[0]), so: x[2] || 0, chu: x[2] == null ? 'Chưa có số' : fmt.tien(x[2]) + (lech[x[0]] ? `, chưa đủ số của ${lech[x[0]].join(', ')}` : '') })),
    duoi: (() => { const co = bay.filter(x => x[2] != null && !lech[x[0]]); if (!co.length) return []; const max = co.reduce((a, b) => b[2] > a[2] ? b : a); return [[gonTien(tong(co) / co.length), do_ ? 'trung bình ngày đủ số' : 'trung bình ngày'], [gonTien(max[2]), max[2] ? 'cao nhất, ' + fmt.ngayNgan(max[0]) : 'cao nhất'], [`${co.filter(x => x[2] > 0).length}/${co.length}`, 'ngày có đơn']]; })() })
    : Tam.the({ icon: 'bieudo', ten: cty ? 'Doanh số công ty 7 ngày' : 'Doanh số 7 ngày của tôi' }, html`<p class="mo tto-khong">Chưa có số.</p>`); };

  const theViec = V => { const nay = V.nay, dang = V.mo_tong + V.chat.tong, ds = [...V.mo].sort((a, b) => (a.han > b.han) - (a.han < b.han)).slice(0, 5), tong = dang + V.cho_duyet.length;
    return Tam.the({ icon: 'viec', ten: 'Việc được giao', nut: html`<a href="#muc-tieu?tab=toi">Xem hết</a>` }, html`<p class="tto-dem"><span><b class="so">${dang}</b>đang làm</span><span class="${V.tre_tong ? 'xau' : ''}"><b class="so">${V.tre_tong}</b>trễ hạn</span><span><b class="so">${V.xong_tuan}</b>xong tuần này</span>${V.cho_duyet.length ? html`<a href="#muc-tieu?tab=toi"><b class="so">${V.cho_duyet.length}</b>chờ tôi duyệt</a>` : ''}</p>
      ${ds.length ? html`<ul class="tto-viec">${ds.map(v => html`<li><button type="button" data-viec="${v.id}"><span>${v.ten}</span><small class="${v.tre ? 'xau' : v.tt < 2 && v.han === nay ? 'nay' : ''}">${v.tt === 2 ? 'Chờ duyệt' : hanChu(v.han)}</small></button></li>`)}</ul>` : html`<p class="mo tto-khong">${tong ? 'Việc của bạn đang ở phần chat hoặc chờ duyệt.' : 'Chưa có việc nào được giao. Muốn tự ghi việc cho mình thì bấm Xem hết.'}</p>`}<p><a href="#muc-tieu?tab=ngay">Việc chính hôm nay, chỗ đang vướng</a></p>`); };

  /* Vào làm hay nghỉ việc giữa tháng thì công chuẩn không phải của cả tháng, phải nói rõ */
  const cauChuan = c => c.tu_vao || c.toi_nghi ? `Công hưởng lương trên công chuẩn ${[c.tu_vao && `từ ngày vào làm ${fmt.ngayNgan(c.tu_vao)}`, c.toi_nghi && `tới ngày nghỉ việc ${fmt.ngayNgan(c.toi_nghi)}`].filter(Boolean).join(' ')}, gồm cả ngày lễ và phép đã duyệt.` : 'Công hưởng lương trên công chuẩn cả tháng, gồm cả ngày lễ và phép đã duyệt.';
  const theCong = D => D.cong ? Tam.the({ icon: 'lich', ten: 'Công tháng này', nut: html`<a href="#bang-cong">Bảng công</a>` }, html`<div class="tto-cong">${Tam.vong({ pt: D.cong.chuan ? D.cong.cong * 100 / D.cong.chuan : 0, so: fmt.so(D.cong.cong), chu: D.cong.chuan ? `trên ${fmt.so(D.cong.chuan)} công` : 'công', mau: '#1c9a6c' })}
      <dl><div><dd class="so">${D.cong.chuoi}</dd><dt>ngày liền đúng giờ</dt></div><div><dd class="so">${fmt.so(D.cong.gio)}</dd><dt>giờ đã làm</dt></div><div><dd class="so ${D.cong.muon ? 'xau' : ''}">${D.cong.muon}</dd><dt>lần đi muộn</dt></div></dl></div><p class="mo nho-chu">${cauChuan(D.cong)}</p>`)
    : D.cty ? Tam.hang({ icon: 'hop', ten: 'Dự án trong kỳ', het: true, ds: [...[...D.cty.du_an].sort((a, b) => (b.tien || 0) - (a.tien || 0)).map(d => ({ ten: d.ten, phu: d.tien == null ? d.tat ? 'Đã tắt' : 'Chưa có số' : `${gonTien(d.tien)}, ${fmt.so(d.don)} đơn${d.tat && d.du === false ? ', đã tắt' : d.du === false ? ', chưa đủ kỳ' : ''}`, hinh: ttLogo(d) })),
      ...(D.cty.dv || []).map(d => ({ ten: d.ten, phu: d.so ? `${d.so.xong}/${d.so.tong} hạng mục xong${d.so.tre ? `, ${d.so.tre} trễ hạn` : ''}` : 'Chưa có số', hinh: ttLogo(d) }))] }) : '';

  const chuNguon = (ds, nay) => { const co = ds.filter(d => d.nguon); return co.length ? html`<p class="nguon-so">${co.map(d => html`<span>${d.ten}: nguồn ${d.nguon.chu}${nay && d.nguon.cho?.chu ? `. ${d.nguon.cho.chu}` : ''}</span>`)}</p>` : ''; };
  App.page('trang-toi', {
    ten: 'Trang của tôi', icon: 'nguoi',
    async render(el, q) {
      const coViec = App.me.quyen.includes('muc-tieu'), k = KY.some(x => x[0] === q.ky) ? q.ky : 'nay', [tu, den] = ky.khoang(k), D = await api.get('/tt/api/trang-toi', { tu, den });
      /* Quản lý xem số công ty; có bán hàng thì đổi qua lại được */
      const coMinh = D.so && (D.so.tien || D.so.viec_nay || D.so.qua_han || D.so.khach), xemCty = D.cty && !(q.xem === 'toi' && D.so), s = xemCty ? D.cty : D.so, hong = D.du_an.filter(d => d.loi);
      const nm = html`<div class="tto-giua" data-nguoi-moi></div>`;
      ve(el, html`${bia(D)}${D.nguoi_moi === 'toi' ? nm : ''}
        <div data-hoi-tham></div>
        <div class="tto-dau"><h2>${k === 'nay' ? 'Hôm nay' : k === 'thang' ? 'Tháng này' : '7 ngày qua'}</h2>
          ${D.cty && D.so && (coMinh || q.xem === 'toi') ? html`<div class="tab" role="group" aria-label="Xem số của ai">${[['', 'Công ty'], ['toi', 'Của tôi']].map(([v, t]) => html`<button type="button" data-xem="${v}" aria-pressed="${String((q.xem || '') === v)}">${t}</button>`)}</div>` : ''}
          <div class="tab" role="group" aria-label="Kỳ xem">${KY.map(([v, t]) => html`<button type="button" data-ky="${v}" aria-pressed="${String(v === k)}">${t}</button>`)}</div>${App.me.tro_ly ? html`<button type="button" class="nut" data-hoi-dung>Hỏi cách dùng</button>` : ''}</div>
        ${hong.length ? html`<p class="tto-hong">${icon('canh')}${hong.map(d => d.ten).join(', ')} chưa trả lời, số dưới đây chưa gồm phần này.</p>` : ''}
        ${xemCty && s.thieu?.length ? html`<p class="tto-hong" data-thieu>${icon('canh')}${s.tien == null ? 'Chưa có số của cả công ty' : 'Chưa gồm đủ số của mọi dự án'}. ${s.thieu.join('. ')}.</p>` : ''}${xemCty && s.da_tat?.length ? html`<p class="mo nho-chu" data-da-tat>${s.da_tat.join(', ')} đã tắt.</p>` : ''}
        ${s ? oSo(D, s, k) : html`<p class="mo tto-khong">Chưa có số. ${D.du_an.length ? 'Dự án của bạn chưa trả lời.' : 'Tài khoản của bạn chưa vào dự án nào.'}</p>`}${chuNguon(xemCty ? D.cty.du_an : D.du_an, k === 'nay')}
        <div class="tto-giua">${Tam.luoi([theBay(xemCty ? D.cty.bay : D.bay, xemCty, xemCty ? D.cty.bay_thieu : {}), coViec && Tam.the({ icon: 'viec', ten: 'Việc được giao' }, html`<p class="mo">Đang lấy việc…</p>`, 'cho'), theCong(D)].filter(Boolean))}</div>
        ${D.nguoi_moi === 'ql' ? nm : ''}<div data-khen></div><div data-tin-tuc></div><div data-vinh-danh></div>`);
      App.tinTuc($('[data-tin-tuc]', el)); /* không chờ: tin tức chậm hay không có mạng thì trang vẫn hiện như thường */
      const moi = D.nguoi_moi && taiJs('/tt/js/nguoi-moi.js').then(() => App.nguoiMoi($('[data-nguoi-moi]', el))).catch(e => { const h = $('[data-nguoi-moi]', el); if (h) h.textContent = 'Chưa lấy được phần Người mới. ' + e.message; });
      on(el, 'click', '[data-ky]', b => App.diToi('trang-toi', { ...q, ky: b.dataset.ky }));
      on(el, 'click', '[data-xem]', b => App.diToi('trang-toi', { ...q, xem: b.dataset.xem }));
      on(el, 'click', 'a[data-roi]', (a, e) => { if (e.ctrlKey || e.metaKey) return; e.preventDefault(); App.roi(a.getAttribute('href')); });
      on(el, 'click', '[data-hoi-dung]', b => App.lam(b, async () => { await taiJs('/tt/js/tro-ly-hoi.js'); App.troLyHoi(); }));
      on(el, 'click', '[data-doi]', () => { nhich++; const c = cauNay(D.cham_ngon); ve($('[data-cau]', el), veCau(c)); $('[data-bia]', el).style.cssText = anhCau(c); });
      on(el, 'click', '[data-viec]', async b => { await taiMan('muc-tieu'); MT.moViec(+b.dataset.viec); });
      const viec = coViec && api.get('/tt/api/viec/toi').then(V => { { const c = $('.tm-the.cho', el); if (c) c.outerHTML = String(theViec(V)); } }).catch(e => { const c = $('.tm-the.cho p', el); if (c) c.textContent = 'Chưa lấy được việc. ' + e.message; });
      if (D.hoi_tham) taiJs('/tt/js/hoi-tham.js').then(() => App.hoiTham($('[data-hoi-tham]', el))).catch(() => { });
      const khen = taiJs('/tt/js/loi-khen.js').then(() => App.khenCuaToi($('[data-khen]', el))).catch(() => { }); /* thiếu phần này thì trang vẫn dùng được */
      /* Màn vẽ xong mới gắn vào trang: chờ các phần này tối đa 0,5 giây cho đỡ nháy, lâu hơn thì hiện sau */
      await Promise.race([Promise.all([viec, moi, khen, App.vinhDanh($('[data-vinh-danh]', el))]), new Promise(r => setTimeout(r, 500))]);
    },
  });
  /* Hộp chi tiết việc nằm ở gói của màn Mục tiêu */
  const taiMan = async id => { if (App.pages[id]._sau) await taiJs(App.pages[id]._sau); };
})();
