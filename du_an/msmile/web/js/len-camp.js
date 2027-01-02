'use strict';
/* Thẻ "Quyết định ngày mai" của màn Tăng, tắt, lên camp (dao-ads.js gọi App.quyetDinh).
   Trên xuống: bốn ô việc, thanh tiền so với trần, camp đang chạy cần quyết, camp mới nên lên. Luật xếp việc ở api_camp.viec */
Object.assign(_i, {
  qd_cat: 'M12 3v9M6.500 7a8 8 0 1 0 11 0', qd_tang: 'M4 17l6-6 4 4 6-8M15 7h5v5', qd_giam: 'M4 7l6 6 4-4 6 8M15 17h5v-5', qd_moi: 'M12 15l-3-3c1-5 4-8 10-9-1 6-4 9-9 10zM9 12H5l2-4h4M12 15v4l4-2v-4M6 16l-2 4 4-2',
  qd_giu: 'M9 6v12M15 6v12', qd_cho: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M12 7v5l3 2', qd_tien: 'M3 7h18v10H3zM12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4M6 10v.1M18 14v.1',
});
/* Đường dẫn cũ #len-camp vẫn mở được, kể cả liên kết đã lưu */
(() => {
  const doi = () => { if (/^#len-camp\b/.test(location.hash)) history.replaceState(history.state, '', location.hash.replace('len-camp', 'dao-ads')); };
  doi(); addEventListener('hashchange', doi, true);
})();
(() => {
  const LOAI = ['CBO', 'ABO', 'Postwin'], MUC_TIEU = 'Tin nhắn mua hàng', NGAN_SACH = 250000;
  /* [tên, icon, một câu nói rõ nhóm] */
  const NHOM = { cat: ['Tắt, giảm', 'qd_cat', 'Đang mất tiền, làm trước'], tang: ['Tăng ngân sách', 'qd_tang', 'Lãi đều, đủ số để tin, hoàn thấp'], canh: ['Cảnh báo', 'canh', 'Chưa phải tắt, nhưng đừng tăng'], giu: ['Giữ nguyên', 'qd_giu', 'Ổn, không cần làm gì'], cho: ['Chờ thêm số', 'qd_cho', 'Chi còn ít, chưa kết luận'] };
  const CAN = ['cat', 'tang', 'canh'], TT = { de_xuat: ['Chờ duyệt', 'chu-y'], duyet: ['Đã duyệt', 'tot'], da_len: ['Đã lên', 'moi'] };
  const O = [['ma', 'Mã hàng', 'ma'], ['ngan_sach', 'Ngân sách/ngày'], ['tk', 'Tài khoản', 'tk'], ['page', 'Page', 'page'], ['loai', 'Loại'], ['muc_tieu', 'Mục tiêu', 'muc'], ['camp_goc', 'Camp gốc để nhân bản', 'camp'], ['ten_camp', 'Tên camp']];
  const rs = v => v == null ? '–' : v.toLocaleString('vi-VN', { maximumFractionDigits: v < 10 ? 2 : 1 }), pt = v => v == null ? '–' : v.toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + '%';
  const gon = n => !n ? '0đ' : Math.abs(n) >= 1e6 ? App.bieuDo.tienGon(n, Math.abs(n)) : Math.round(n / 1000) + 'k', tong = (a, f) => a.reduce((t, x) => t + f(x), 0), so = n => fmt.so(n);
  const soTien = s => Number(String(s).replace(/\D/g, '') || 0);
  const mauHoan = (v, nho) => v == null ? '' : v >= 15 && !nho ? 'qd-do' : v >= 10 ? 'qd-vang' : '';
  const lenh = r => r.hanh_dong === 'tat' ? 'Tắt camp' : r.hanh_dong === 'giam' ? `Giảm ${-r.pt}%` : r.hanh_dong === 'tang' ? `Tăng ${r.pt}%` : r.nhom === 'canh' ? r.hoan >= 15 && !r.mau_nho ? 'Không tăng' : 'Theo dõi sát' : r.hanh_dong === 'giu' ? 'Giữ nguyên' : 'Chờ thêm số';
  const MOC = [['nay', 'Hôm nay'], ['qua', 'Hôm qua'], ['ba', '3 ngày'], ['bay', '7 ngày']];
  const phaiLam = r => ['cat', 'tang'].includes(r.nhom);

  App.quyetDinh = async (el, q, { moCamp }) => {
    const mai = congNgay(homNay(), 1), ngay = /^\d{4}-\d\d-\d\d$/.test(q.ngay || '') ? q.ngay : mai, laMai = ngay === mai, ngayChu = laMai ? 'ngày mai' : fmt.ngayNgan(ngay);
    const lay = async () => MS.nhoAnh(await api.get('/api/camp/quyet_dinh', { ngay }));
    let [d] = await Promise.all([lay(), DK.tai()]), het = false;
    if (!d.co_du_lieu) return ve(el, App.ads.chuaCo);
    const ds = () => d.ds || [], chay = k => d.chay.filter(r => r.nhom === k), choDuyet = () => ds().filter(r => r.tt === 'de_xuat' && !r.du_phong), daDuyet = () => ds().filter(r => r.tt === 'duyet'), nbDuyet = () => daDuyet().filter(r => r.kieu === 'nb').length, vuot = () => d.vuot_tran && ds().length > 0;

    ve(el, html`<div data-v="nhac"></div><section class="qd-tq" data-v="tq" aria-label="Số tổng quan"></section><div class="qd-o" data-v="o"></div><section class="khoi qd-tien" data-v="tien"></section>
      <div data-v="fbmo"></div><section class="qd-khoi" id="qd-chay"><div class="qd-dau"><h2>Camp đang chạy</h2><span class="mo" data-v="tien-do"></span><button type="button" class="nut" data-het></button></div><p class="mo qd-ghi">Bốn cột ngày ghi ROAS: <b class="qd-tot">xanh là có lãi</b>, <b class="qd-do">đỏ là dưới hòa vốn</b>. Lời khuyên dựa trên cột 3 ngày, các cột khác để theo dõi.</p><div data-v="chay"></div></section>
      <section class="qd-khoi" id="qd-moi"><div class="qd-dau"><h2>Lên mới cho ${ngayChu}</h2><input type="date" name="ngay" value="${ngay}" aria-label="Ngày lên camp"><div class="nhom-nut" data-v="nut"></div></div><p class="mo qd-ghi" data-v="ghi"></p><div data-v="moi"></div></section>
      <div data-v="fb"></div><div data-v="them"></div><div data-v="goi-y"></div>`);
    const vung = k => $(`[data-v="${k}"]`, el);

    /* ---------- Đầu màn ---------- */
    const veNhac = () => {
      const t = [d.tre > 0 && html`Số mới đủ tới ${fmt.ngay(d.ngay_du)}, thiếu ${d.tre} ngày gần nhất. Nên cập nhật số trước khi tăng, tắt. ${App.co('ms_nap') ? MS.nutNap('Cập nhật số', '') : ''}`,
        d.lap_cu && 'Đã có số mới hơn lúc lập phần lên mới. Bấm "Lập lại" để đề xuất theo số mới.', ].filter(Boolean);
      ve(vung('nhac'), t.length ? html`<div class="nhac vang qd-nhac">${icon('canh')}<div>${t.map(x => html`<p>${x}</p>`)}</div></div>` : '');
    };
    /* Số tổng quan: lấy riêng để không giữ chân phần dưới, nhớ từng mốc đã xem. Cùng cách tính với Phân tích Ads */
    const tqNho = {}, sao = v => v == null ? '–' : fmt.tien(v); let tqKy = MOC.find(([k]) => d.moc[k].co)?.[0] || 'nay';
    const veTq = async () => {
      const k = tqKy, vao = x => {
        const m = d.moc[k], CHO = 'Chờ nạp đơn', cho = x?.co && !x.co_don, t = cho ? { chi: x.tong.chi } : x?.tong, the = [['qd_tien', 'xanh', 'Tổng doanh số', cho ? null : x?.chung?.doanh_so, cho ? CHO : t && `${so(x.don_tong)} đơn${x.chung.hoan_don ? `, thêm ${so(x.chung.hoan_don)} đơn hoàn` : ''}, từ ads ${so(t.don)}`, 'Mọi đơn đã chốt, cả khách cũ, Zalo và đơn sau đó bị hoàn, bỏ đơn hủy. Bằng ô Doanh số ở Dashboard'], ['loa', 'cam', 'Chi phí ads', t?.chi, cho ? CHO : t && (t.chi_don ? `${sao(t.chi_don)} mỗi đơn` : 'Chưa có đơn'), 'Quảng cáo tin nhắn, chưa gồm Shopee'],
          ['qd_tang', t?.roas == null ? 'xam' : t.roas < x.hoa_von ? 'do' : t.danh_gia === 'tot' ? 'la' : 'xanh', 'ROAS thật', t && rs(t.roas), cho ? CHO : t && `Hòa vốn ${rs(x.hoa_von)}, tỷ lệ ads ${pt(x.chung.ty_le == null ? null : x.chung.ty_le * 100)}`, 'Doanh thu đơn có gắn quảng cáo chia chi phí ads'],
          ['qd_moi', x?.chung?.hoa_hong < 0 ? 'do' : 'la', 'Hoa hồng', cho ? null : x?.chung?.hoa_hong, cho ? CHO : t && (x.chung.hoa_hong < 0 ? 'Đang âm' : 'Trên tổng doanh số'), `Bằng ô Hoa hồng ở Dashboard. Tổng doanh số ÷ 1,01 × ${MS.conLai(x)} × (42% − tỷ lệ ads)`], ['canh', !cho && x?.lang_phi?.chi ? 'do' : 'xam', 'Tiền lãng phí', cho ? null : x?.lang_phi?.chi, cho ? CHO : x?.lang_phi && `${so(x.lang_phi.camp)} camp không ra đơn, ${pt((x.lang_phi.pt || 0) * 100)} chi phí`, 'Chi phí của camp không có đơn nào trong khoảng này']];
        ve(vung('tq'), html`<div class="qd-tq-dau"><h2>Tổng quan</h2><div class="tab" role="group" aria-label="Khoảng ngày">${MOC.map(([i, c]) => html`<button type="button" data-tq="${i}" aria-pressed="${String(i === k)}">${c}</button>`)}</div><span class="mo">${ky.chu(m.tu, m.den)}${k === 'nay' && x?.co ? ', đơn còn về thêm' : ''}</span></div>
          ${x && !x.co ? html`<p class="nhac">${icon('dong_ho')}<span>Chưa có số ${MOC.find(y => y[0] === k)[1].toLowerCase()}. ${App.co('ms_nap') ? MS.nutNap('Cập nhật số', '') : ''}</span></p>` : html`<div class="qd-tq-o ${x ? '' : 'cho'}">${the.map(([i, mau, ten, v, phu, giai]) => html`<div class="${mau}" title="${giai}"><span>${icon(i)}${ten}</span><b class="so">${typeof v !== 'number' ? v || '–' : ten === 'Hoa hồng' ? fmt.tien(v) : MS.tienThe(v)}</b><small>${phu || (x ? '' : 'Đang tính…')}</small></div>`)}</div>`}`);
      };
      vao(tqNho[k]); if (tqNho[k]) return;
      try { tqNho[k] = await api.get('/api/camp/tong_quan', { ky: k }); if (k === tqKy) vao(tqNho[k]); } catch (e) { if (k === tqKy) ve(vung('tq'), ''); App.toast(e.message, 'loi'); }
    };
    const veO = () => {
      const cat = chay('cat'), tang = chay('tang'), canh = chay('canh'), chinh = ds().filter(r => !r.du_phong), xong = a => a.length ? `, xong ${a.filter(r => r.da_lam).length}/${a.length}` : '', lech = a => tong(a, r => Math.abs(r.ngan_sach_moi - r.ngan_sach));
      const o1 = (k, ten, n, phu) => html`<button type="button" class="qd-${k} ${n ? '' : 'khong'}" data-toi="${k}"><i>${icon(k === 'moi' ? 'qd_moi' : NHOM[k][1])}</i><span>${ten}</span><b class="so">${so(n)}</b><small>${phu}</small></button>`;
      ve(vung('o'), html`${o1('cat', 'Tắt, giảm', cat.length, cat.length ? `Bớt ${gon(lech(cat))}/ngày${xong(cat)}` : 'Không camp nào phải tắt')}${o1('tang', 'Tăng ngân sách', tang.length, tang.length ? `Thêm ${gon(lech(tang))}/ngày${xong(tang)}` : 'Chưa camp nào đủ điều kiện')}
        ${o1('canh', 'Cảnh báo', canh.length, canh.length ? `Đang tiêu ${gon(tong(canh, r => r.ngan_sach))}/ngày` : 'Không có gì đáng ngại')}${o1('moi', `Lên mới ${ngayChu}`, chinh.length, chinh.length ? `${gon(d.tong_ngan_sach)}, đã duyệt ${chinh.filter(r => r.tt !== 'de_xuat').length}/${chinh.length}` : 'Chưa lập đề xuất')}`);
    };
    const veTien = () => {
      const tran = d.tran_ngan_sach || 0, cu = d.dang_chi || 0, moi = d.tong_ngan_sach || 0, rong = Math.max(tran, cu + moi, 1), con = tran - cu - moi, w = v => `width:${(v / rong * 100).toFixed(2)}%`;
      const chu = (l, ten, v) => html`<span><i class="${l}"></i>${ten} <b class="so">${fmt.tien(v)}</b></span>`;
      ve(vung('tien'), html`<div class="qd-tien-dau">${icon('qd_tien')}<h2>Tiền chạy ${ngayChu}</h2><p class="so ${con < 0 ? 'qd-do' : ''}">${con < 0 ? html`Vượt trần <b>${fmt.tien(-con)}</b>` : html`Còn được chi thêm <b>${fmt.tien(con)}</b>`}</p></div>
        <div class="qd-thanh ${con < 0 ? 'vuot' : ''}" role="img" aria-label="Camp đang chạy ${fmt.tien(cu)}, camp mới ${fmt.tien(moi)}, trần ${fmt.tien(tran)}"><i class="cu" style="${w(cu)}"></i><i class="moi" style="${w(moi)}"></i>${con < 0 ? html`<em style="left:${(tran / rong * 100).toFixed(2)}%"></em>` : ''}</div>
        <p class="qd-chu">${chu('cu', 'Camp đang chạy, sau khi tăng tắt', cu)}${chu('moi', 'Camp mới', moi)}${chu('tran', 'Trần cả ngày', tran)}<span class="mo">Trần = trung bình 3 ngày gần nhất, thêm 20%</span></p>
        ${con < 0 ? html`<p class="qd-do">Giảm ngân sách, bỏ bớt dòng lên mới, hoặc tắt thêm camp cũ trước khi lên.</p>` : ''}`);
    };

    /* ---------- Camp đang chạy ---------- */
    /* Bốn mốc cạnh nhau để thấy đang lên hay xuống. Lời khuyên chỉ dựa trên cột 3 ngày */
    const oMoc = (r, k, ten) => { const x = r.theo[k], hv = r.hoa_von, mau = x.roas == null ? '' : x.chi < 100000 && !x.don ? '' : hv && x.roas < hv ? (k === 'nay' ? '' : 'qd-do') : 'qd-tot'; return html`<td class="phai-chu so qd-moc ${k}" data-nhan="${ten}">${!d.moc[k].co ? html`<span class="mo">Chưa có số</span>` : !x.chi && !x.don ? html`<span class="mo">–</span>` : html`<b class="${mau}">${rs(x.roas)}</b><small class="mo">${so(x.don)} đơn</small><small class="mo">chi ${gon(x.chi)}</small>`}</td>`; };
    const dongChay = r => { const i = d.chay.indexOf(r), daCo = r.nhan_ban && ds().some(x => x.camp_goc === r.camp); return html`<tr class="${r.da_lam ? 'qd-xong' : ''}">
      <td class="dau-the"><button type="button" class="qd-ten" data-camp="${i}" title="${r.camp}">${MS.anh(r.ma, 'be')}<span><b>${r.camp}</b><small>${[r.page && App.tenPage(r.page), r.tk, r.tuoi && `chạy ${r.tuoi} ngày`].filter(Boolean).join(' · ')}</small></span></button></td>
      <td class="qd-lenh ca-dong"><span class="qd-chip qd-${r.nhom}">${icon(r.hanh_dong === 'giam' ? 'qd_giam' : NHOM[r.nhom][1])}${lenh(r)}</span><p>${r.noi}</p>${r.canh.map(t => html`<p class="qd-kem">${icon('canh')}${t}</p>`)}${r.nhan_ban ? html`<p class="qd-kem nb">${icon('chep')}${daCo ? 'Đã có bản nhân ở phần lên mới' : 'Nên nhân bản thêm'}</p>` : ''}</td>
      <td class="phai-chu so qd-ns" data-nhan="Ngân sách ngày">${r.pt ? html`<span class="mo">${fmt.tien(r.ngan_sach)}</span><b class="${r.pt > 0 ? 'qd-tot' : 'qd-do'}">${r.pt <= -100 ? 'Tắt' : fmt.tien(r.ngan_sach_moi)}</b>` : r.ngan_sach ? fmt.tien(r.ngan_sach) : '–'}<small class="mo">${r.da_dat ? 'Đang đặt' : r.ngan_sach ? 'Đang tiêu' : 'Chưa có số'}</small></td>
      ${MOC.map(([k, t]) => oMoc(r, k, t))}
      <td class="phai-chu so" data-nhan="Hoàn"><b class="${mauHoan(r.hoan, r.mau_nho)}">${pt(r.hoan)}</b><small class="mo">${r.hoan == null ? '' : r.mau_nho ? 'Ít đơn' : r.hoan_theo_ma ? 'Theo mã' : 'Của camp'}</small><small class="mo">Hòa vốn ${rs(r.hoa_von)}</small></td>
      <td class="qd-lam goc-the">${DK.duoc() ? html`${phaiLam(r) && !r.da_lam ? html`<button type="button" class="nut be chinh qd-${r.nhom}" data-fb="${i}">${icon(r.hanh_dong === 'giam' ? 'qd_giam' : NHOM[r.nhom][1])}${r.hanh_dong === 'tat' ? 'Tắt camp' : `${r.pt > 0 ? 'Tăng' : 'Giảm'} ${Math.abs(r.pt)}%`}</button>` : r.da_lam ? html`<span class="tt tot">Đã làm</span>` : ''}<button type="button" class="nut be" data-dk="${i}" title="Bật tắt, đổi ngân sách, nhân bản camp, nhóm, bài">Mở camp</button>` : phaiLam(r) || r.da_lam ? html`<label><input type="checkbox" data-lam="${i}" ${r.da_lam ? 'checked' : ''}>Đã làm</label>` : ''}</td></tr>`; };
    const veChay = () => {
      const can = d.chay.filter(r => CAN.includes(r.nhom)), con = d.chay.length - can.length, hien = het || !can.length ? d.chay : can, lam = d.chay.filter(phaiLam), b = $('[data-het]', el), tot = d.chay.filter(r => r.trien_vong).length;
      vung('tien-do').textContent = lam.length ? `Đã làm ${lam.filter(r => r.da_lam).length}/${lam.length} việc` : '';
      b.hidden = !con || !can.length; b.textContent = het ? 'Chỉ xem camp cần quyết' : `Xem thêm ${con} camp giữ nguyên, chờ số${tot ? ` (${tot} đang tốt)` : ''}`;
      const h = document.createElement('div'); h.className = 'bang the qd-bang'; vung('chay').replaceChildren(h);
      if (!hien.length) return ve(h, trong('Không có camp nào đang chạy', 'Lập đề xuất ở phần lên mới bên dưới.'));
      App.chiaTrang(h, hien, tr => { let cu = ''; return html`<table><thead><tr><th>Chiến dịch</th><th>Nên làm và vì sao</th><th class="phai-chu">Ngân sách</th>${MOC.map(([k, t]) => html`<th class="phai-chu qd-moc ${k}" title="ROAS, ${ky.chu(d.moc[k].tu, d.moc[k].den)}">${t}</th>`)}<th class="phai-chu" title="Hòa vốn là ROAS cần đạt để không lỗ, đã tính hoàn">Hoàn, hòa vốn</th><th>Trên Facebook</th></tr></thead><tbody>${tr.map(r => { const dau = cu !== r.nhom; cu = r.nhom; return html`${dau ? html`<tr class="qd-nhom qd-${r.nhom}"><td colspan="9"><div>${icon(NHOM[r.nhom][1])}<b>${NHOM[r.nhom][0]}</b>${dem(chay(r.nhom).length)}<span>${NHOM[r.nhom][2]}</span></div></td></tr>` : ''}${dongChay(r)}`; })}</tbody></table>`; }, 20);
    };

    /* ---------- Lên mới ---------- */
    const khongLap = () => !(d.ma_chon || []).some(m => m.vai === 'chinh') ? 'Lúc này không mã nào đủ điều kiện. Xem lý do từng mã ở bên dưới.' : d.con_lai < NGAN_SACH ? `Tiền còn lại ${fmt.tien(Math.max(0, d.con_lai))}, chưa đủ cho một camp ${fmt.tien(NGAN_SACH)}. Tắt bớt camp yếu trước, hoặc bấm Thêm dòng để tự lên.` : '';
    const maTin = ma => (d.ma_chon || []).find(m => m.ma === ma);
    const nutDong = r => DK.duoc() && r.tt === 'duyet' ? html`<button type="button" class="nut be chinh" data-len>${icon('qd_moi')}Đưa lên</button><button type="button" class="nut be phu" data-tt="da_len">Đã tự lên</button><button type="button" class="nut be phu" data-tt="de_xuat">Bỏ duyệt</button>` : r.tt === 'da_len' ? html`<button type="button" class="nut be phu" data-tt="duyet">Bỏ đã lên</button>` : r.tt === 'duyet' ? html`<button type="button" class="nut be chinh" data-tt="da_len">Đã lên</button><button type="button" class="nut be phu" data-tt="de_xuat">Bỏ duyệt</button>` : html`<button type="button" class="nut be chinh" data-tt="duyet">Duyệt</button>`;
    const dongMoi = r => html`<tr data-dong="${r.id}" class="qd-tt-${r.tt} ${r.du_phong ? 'qd-phong' : ''}">
      <td class="dau-the"><button type="button" class="qd-ten" data-sua title="Bấm để sửa. ${r.ten_camp}">${MS.anh(r.ma, 'be')}<span><b>${r.ten_camp || r.ma}</b><small>${[r.page && App.tenPage(r.page), r.tk].filter(Boolean).join(' · ')}</small></span></button></td>
      <td class="qd-lenh ca-dong"><span class="qd-chip ${r.kieu === 'nb' ? 'qd-nb' : 'qd-moi'}">${icon(r.kieu === 'nb' ? 'chep' : 'them')}${r.kieu === 'nb' ? 'Nhân bản' : 'Làm mới'}</span> <span class="qd-loai">${r.loai}</span>${r.du_phong ? html` <span class="qd-loai">Dự phòng</span>` : ''}<p>${String(r.ly_do || '').replace(/^Dự phòng\. /, '')}</p>${r.cho_lai ? html`<p class="nhac vang">${icon('canh')}<span>${r.cho_lai}. Cần duyệt lại.</span></p>` : ''}</td>
      <td class="phai-chu so" data-nhan="Ngân sách ngày"><input class="o-tien so" data-ns inputmode="numeric" value="${so(r.ngan_sach)}" aria-label="Ngân sách ngày của ${r.ten_camp || r.ma}"></td>
      <td class="goc-the"><span class="tt ${TT[r.tt]?.[1] || ''}">${TT[r.tt]?.[0] || r.tt}</span></td>
      <td class="ca-dong"><div class="qd-nut">${nutDong(r)}<button type="button" class="nut be phu" data-sua>Sửa</button>${r.tt === 'da_len' ? '' : html`<button type="button" class="nut-icon" data-xoa title="Xóa dòng" aria-label="Xóa ${r.ten_camp || r.ma}">${icon('dong')}</button>`}</div></td></tr>`;
    const dauMa = r => { const m = maTin(r.ma); return html`<tr class="qd-nhom qd-moi"><td colspan="5"><div>${icon('qd_moi')}<b>${r.ma}</b>${m ? html`<span class="so">ROAS kỳ <b>${rs(m.roas_ky)}</b></span><span class="so">3 ngày <b>${rs(m.roas3)}</b></span><span class="so">Doanh số kỳ <b>${gon(m.dt_ky)}</b></span>${m.hoan == null ? html`<span>Chưa có số hoàn</span>` : html`<span class="so ${m.hoan >= 15 ? 'qd-do' : m.hoan >= 10 ? 'qd-vang' : ''}">${m.hoan >= 15 ? icon('canh') : ''}Hoàn <b>${pt(m.hoan)}</b>${m.mau_nho ? ', ít đơn' : ''}</span>`}` : html`<span class="qd-vang">Mã này không còn trong nhóm nên lên, xem lại</span>`}</div></td></tr>`; };
    /* Số người bấm đang nhìn, ghi lúc vẽ bảng. d có thể mới hơn bảng, nên khi duyệt phải gửi đúng số này để máy chủ so */
    let nhin = new Map(); const ghiNhin = r => nhin.set(r.id, { ma: r.ma, loai: r.loai, ngan_sach: r.ngan_sach, tk: r.tk, page: r.page, camp_goc: r.camp_goc });
    const veMoi = () => {
      nhin = new Map(); ds().forEach(ghiNhin);
      const n = ds().length, cho = choDuyet().length, ghi = (d.ghi_chu || []).filter(x => !x.startsWith('Số liệu mới đủ') && !x.includes('vượt mức')); vung('ghi').textContent = ghi.join('. '); vung('ghi').hidden = !ghi.length;
      ve(vung('nut'), n ? html`<button type="button" class="nut" data-them>${icon('them')}Thêm dòng</button><button type="button" class="nut" data-lap>Lập lại</button><button type="button" class="nut" data-chep>${icon('chep')}Chép bảng</button>${cho ? html`<button type="button" class="nut ${daDuyet().length && DK.duoc() ? '' : 'chinh'}" data-duyet-het>Duyệt tất cả ${dem(cho)}</button>` : ''}${DK.duoc() && nbDuyet() ? html`<button type="button" class="nut chinh" data-len-het>${icon('qd_moi')}Đưa camp nhân bản lên Facebook ${dem(nbDuyet())}</button>` : ''}` : html`<button type="button" class="nut" data-them>${icon('them')}Thêm dòng</button>`);
      const h = document.createElement('div'); h.className = 'bang the qd-bang'; vung('moi').replaceChildren(h);
      if (!n) return ve(h, trong(`Chưa có đề xuất cho ${ngayChu}`, khongLap() || 'CRM chọn mã, tài khoản, Page tốt rồi lập sẵn danh sách trong mức tiền còn lại, để bạn sửa và duyệt.', ngay >= homNay() && !khongLap() ? html`<button type="button" class="nut chinh" data-lap>Lập đề xuất</button>` : ''));
      const thu = [...new Set(ds().map(r => r.ma))], xep = [...ds()].sort((a, b) => a.du_phong - b.du_phong || thu.indexOf(a.ma) - thu.indexOf(b.ma) || a.stt - b.stt);
      App.chiaTrang(h, xep, tr => { let cu = ''; return html`<table><thead><tr><th>Camp mới</th><th>Cách lên và vì sao</th><th class="phai-chu">Ngân sách ngày</th><th>Trạng thái</th><th></th></tr></thead><tbody>${tr.map(r => { const k = r.ma + r.du_phong, dau = cu !== k; cu = k; return html`${dau ? dauMa(r) : ''}${dongMoi(r)}`; })}</tbody></table>`; }, 20);
    };
    const veThem = () => {
      const loai = d.ma_loai || [];
      ve(vung('them'), html`${loai.length ? html`<details class="khoi qd-them"><summary>Mã không nên lên lúc này và lý do ${dem(loai.length)}</summary><ul>${loai.map(m => html`<li><b>${MS.oMa(m.ma)}</b><span>${m.ly_do}</span></li>`)}</ul></details>` : ''}
        <details class="khoi qd-them"><summary>Cách CRM đưa ra đề xuất</summary><ol><li>Chỉ dùng 3 ngày gần nhất đã đủ số. Hòa vốn của từng camp đã tính cả tỷ lệ hoàn, nên mã hoàn nhiều thì mức hòa vốn cao hơn.</li>${(d.nguyen_tac || []).map(t => html`<li>${t}</li>`)}<li>Cảnh báo khi: mã hoàn từ 15%, chi 3 ngày từ 100.000đ mà chưa có đơn hoặc dưới hòa vốn, đã chi từ 150.000đ chưa có đơn nào, hoặc ROAS 3 ngày giảm hơn 15% so với trước đó.</li><li>Chi dưới 250.000đ trong 3 ngày thì chưa kết luận, dù ROAS đang cao.</li></ol><p class="mo">${DK.duoc() ? 'CRM chỉ đề xuất, không tự bật tắt gì. Mỗi lệnh chỉ chạy khi bạn bấm và xác nhận.' : 'CRM chỉ đề xuất. Bật, tắt, đổi ngân sách do bạn làm trên Facebook, xong đánh dấu "Đã làm" hoặc "Đã lên" để đo lại sau.'}</p></details>`);
      const gop = (...x) => [...new Set(x.flat().filter(Boolean))], ma = d.ma_chon || [], tenK = x => typeof x.khoa === 'string' ? x.khoa : x.ten;
      const goiY = { ma: gop(ma.map(m => m.ma)), tk: gop((d.tk || []).map(tenK), ds().map(r => r.tk)), page: gop((d.page || []).map(tenK), ds().map(r => r.page)), muc: gop(MUC_TIEU, ds().map(r => r.muc_tieu)), camp: gop(ma.flatMap(m => (m.camp_win || []).map(c => c.camp)), ds().map(r => r.camp_goc)) };
      ve(vung('goi-y'), Object.entries(goiY).map(([k, v]) => html`<datalist id="qd-ds-${k}">${v.map(t => html`<option value="${t}"></option>`)}</datalist>`));
    };
    const veTren = () => { veNhac(); veO(); veTien(); }, veHet = () => { veTren(); veChay(); veMoi(); veThem(); };
    veHet(); veTq();
    on(el, 'click', '[data-tq]', b => { tqKy = b.dataset.tq; veTq().then(() => $(`[data-tq="${tqKy}"]`, el)?.focus({ preventScroll: true })); });

    /* ---------- Bấm ---------- */
    const taiLai = async () => { d = await lay(); veHet(); };
    let taiFb = null; const xongFb = async () => { await taiFb?.(); await taiLai().catch(e => App.toast(e.message, 'loi')); };
    taiFb = DK.khoi(vung('fb'), () => taiLai().catch(e => App.toast(e.message, 'loi')), vung('fbmo'));
    on(el, 'click', '[data-fb]', b => { const r = d.chay[b.dataset.fb], tat = r.hanh_dong === 'tat'; DK.lenh(b, r, { viec: tat ? 'tat' : 'ngan_sach', pt: r.pt, vi_sao: r.noi, danh_dau: { camp: r.camp, tk: r.tk, hanh_dong: r.hanh_dong } }, xongFb); });
    on(el, 'click', '[data-dk]', b => DK.mo(b, d.chay[b.dataset.dk], xongFb));
    on(el, 'click', '[data-len]', b => DK.keHoach(b, cua(b), xongFb));
    on(el, 'click', '[data-len-het]', async b => {
      if (vuot() && !await App.hoi('Tổng ngân sách đang vượt trần', { nut: 'Vẫn đưa lên', nguy: true, giaiThich: `Camp mới ${fmt.tien(d.tong_ngan_sach)}, camp đang chạy ${fmt.tien(d.dang_chi)}, trần cả ngày ${fmt.tien(d.tran_ngan_sach)}.` })) return;
      DK.lenHet(b, daDuyet(), ngay, xongFb);
    });
    const lam = async (nut, fn, bao) => { if (await App.lam(nut, fn, bao)) await taiLai().catch(e => App.toast(e.message, 'loi')); };
    const cua = n => ds().find(r => r.id === +n.closest('[data-dong]').dataset.dong);
    on(el, 'click', '[data-toi]', b => { const k = b.dataset.toi; ($(`#qd-chay .qd-nhom.qd-${k}`, el) || $(k === 'moi' ? '#qd-moi' : '#qd-chay', el)).scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' }); });
    on(el, 'click', '[data-het]', () => { het = !het; veChay(); });
    on(el, 'click', '[data-camp]', b => { const r = d.chay[b.dataset.camp]; moCamp?.(b, r.camp, r.tk); });
    on(el, 'change', '[data-lam]', async i => {
      const r = d.chay[i.dataset.lam], da = i.checked;
      if (await App.lam(i, () => api.post('/api/camp/da_lam', { camp: r.camp, tk: r.tk, hanh_dong: r.hanh_dong, da_lam: da }), da ? 'Đã đánh dấu đã làm' : 'Đã bỏ đánh dấu')) { r.da_lam = da; veO(); veChay(); $(`[data-lam="${i.dataset.lam}"]`, el)?.focus(); } else i.checked = !da;
    });
    on(el, 'change', '[name=ngay]', i => { if (i.value) App.diToi('dao-ads', i.value === mai ? {} : { ngay: i.value }); });
    on(el, 'keydown', '[data-ns]', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); i.blur(); } });
    on(el, 'change', '[data-ns]', async i => {
      const r = cua(i), v = soTien(i.value); if (v === r.ngan_sach) return i.value = so(v);
      if (await App.lam(i, () => api.post('/api/camp/sua', { id: r.id, ngay, ngan_sach: v }), r.tt === 'duyet' ? 'Đã lưu. Dòng về chờ duyệt vì ngân sách đã đổi' : 'Đã lưu ngân sách')) { if (r.tt === 'duyet') return taiLai().catch(e => App.toast(e.message, 'loi')); nhin.get(r.id).ngan_sach = v; d = await lay(); veTren(); i.value = so(v); } else i.value = so(r.ngan_sach);
    });
    const duyet = (ids, tt) => async () => {
      try { await api.post('/api/camp/duyet', { ids, tt, ...(tt === 'de_xuat' ? {} : { thay: Object.fromEntries(ids.map(i => [i, nhin.get(i)])) }) }); }
      catch (e) { if (e.ma === 409) await taiLai().catch(() => {}); throw e; } /* số đã đổi: hiện số mới rồi mới báo */
    };
    on(el, 'click', '[data-tt]', b => { const id = +b.closest('[data-dong]').dataset.dong, t = b.dataset.tt; lam(b, duyet([id], t), t === 'da_len' ? 'Đã đánh dấu đã lên' : t === 'duyet' ? 'Đã duyệt' : 'Đã bỏ duyệt'); });
    on(el, 'click', '[data-duyet-het]', async b => {
      const ids = choDuyet().map(r => r.id).filter(i => nhin.has(i)); /* dòng người khác vừa thêm, chưa hiện trên bảng thì không duyệt */
      if (vuot() && !await App.hoi('Tổng ngân sách đang vượt trần', { nut: `Vẫn duyệt ${ids.length} dòng`, nguy: true, giaiThich: `Camp mới ${fmt.tien(d.tong_ngan_sach)}, camp đang chạy ${fmt.tien(d.dang_chi)}, trần cả ngày ${fmt.tien(d.tran_ngan_sach)}.` })) return;
      lam(b, duyet(ids, 'duyet'), `Đã duyệt ${ids.length} dòng`);
    });
    on(el, 'click', '[data-xoa]', async b => { const r = cua(b); if (await App.hoi('Xóa dòng này?', { nut: 'Xóa dòng', nguy: true, giaiThich: r.ten_camp || r.ma })) lam(b, () => api.post('/api/camp/xoa', { id: r.id }), 'Đã xóa dòng'); });
    on(el, 'click', '[data-lap]', async b => {
      const lai = ds().length > 0;
      if (lai && !await App.hoi('Lập lại đề xuất?', { nut: 'Lập lại', giaiThich: 'Dòng đã duyệt và đã lên giữ nguyên. Mọi dòng chờ duyệt sẽ bị thay, kể cả dòng bạn tự thêm hoặc vừa sửa. Muốn giữ dòng nào thì duyệt dòng đó trước.' })) return;
      lam(b, () => api.post('/api/camp/lap', { ngay, lam_lai: lai }), lai ? 'Đã lập lại đề xuất' : 'Đã lập đề xuất');
    });
    on(el, 'click', '[data-chep]', b => App.lam(b, async () => App.chep((await api.get('/api/camp/chep', { ngay })).chu)));
    /* Thêm hoặc sửa một dòng. Camp đã lên chỉ sửa tên và ngân sách */
    const hopDong = r => App.modal({
      tieuDe: r ? 'Sửa camp mới' : 'Thêm camp mới', huongDan: 'dao-ads.nhan-ban', nut: r ? 'Lưu' : 'Thêm dòng',
      than: html`<div class="luoi">${O.map(([k, t, goi]) => { const v = r ? k === 'ngan_sach' ? so(r[k]) : r[k] : k === 'muc_tieu' ? MUC_TIEU : k === 'ngan_sach' ? so(NGAN_SACH) : '', khoa = r?.tt === 'da_len' && !['ten_camp', 'ngan_sach'].includes(k) ? html`disabled` : '';
        return o(t, k === 'loai' ? html`<select name="loai" ${khoa}>${LOAI.map(l => html`<option ${l === (v || 'CBO') ? 'selected' : ''}>${l}</option>`)}</select>` : html`<input name="${k}" ${khoa} class="${k === 'ngan_sach' ? 'o-tien' : ''}" ${k === 'ngan_sach' ? html`inputmode="numeric"` : ''} ${goi ? html`list="qd-ds-${goi}"` : ''} value="${v}" maxlength="${['camp_goc', 'ten_camp'].includes(k) ? 200 : 80}" autocomplete="off">`,
          { bat: ['ma', 'tk', 'page', 'ngan_sach'].includes(k), ca: ['camp_goc', 'ten_camp'].includes(k), goi: k === 'camp_goc' ? 'Để trống nếu làm mới' : k === 'ten_camp' ? 'Để trống thì CRM tự đặt' : '' }); })}</div>`,
      luu: async f => {
        const b = Object.fromEntries(O.map(([k]) => k).filter(k => k in f && !(r?.tt === 'da_len' && !['ten_camp', 'ngan_sach'].includes(k))).map(k => [k, k === 'ngan_sach' ? soTien(f[k]) : String(f[k]).trim()]));
        if ('ma' in b && !b.ma) throw new Error('Nhập mã hàng');
        if (!b.ngan_sach) throw new Error('Nhập ngân sách');
        if ('camp_goc' in b) b.kieu = b.camp_goc ? 'nb' : 'moi';
        const kq = await api.post('/api/camp/sua', { id: r?.id ?? null, ngay, ...b });
        App.toast(!r ? 'Đã thêm dòng' : r.tt === 'duyet' && kq.dong.tt === 'de_xuat' ? 'Đã lưu. Dòng về chờ duyệt vì nội dung đã duyệt vừa đổi' : 'Đã lưu'); taiLai().catch(e => App.toast(e.message, 'loi'));
      },
    });
    on(el, 'click', '[data-them]', () => hopDong()); on(el, 'click', '[data-sua]', b => hopDong(cua(b)));
  };
})();
