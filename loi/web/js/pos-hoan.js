'use strict';
/* Hàng hoàn: đơn cần cứu, đang hoàn về, đã hoàn, phiếu đổi trả (màn pos-hoan), và mục báo cáo Hàng hoàn. Dùng BCB trong bc-doanh-so.js */
(() => {
  const TT_PHIEU = { 0: ['Mới', 'moi'], 1: ['Xong', 'tot'], 2: ['Đã gửi', 'dang'], 4: ['Đã hủy', 'dung'] };
  const GAP = App.gapHinh('pos-hoan-hinh');
  /* Phần hình: tỷ lệ hoàn 8 tuần, hàng về đã chờ bao lâu, vì sao giao hụt */
  const CHO = ['Tới 3 ngày', '4 đến 7', '8 đến 10', 'Quá 10'];
  const hinh = (d, s, mau) => { const { cho, ly_do, tuan, cuu } = d.hinh, w = tuan.at(-1), du = mau >= 20, co = du ? [s.hoan, mau] : [w.hoan, w.hoan + w.xong];
    return Tam.luoi([
      tuan.some(t => t.hoan + t.xong) ? Tam.tien({ icon: 'bieudo', ten: 'Hoàn trên đơn đã xong', so: fmt.pt(...co), phu: `${du ? '' : '7 ngày gần nhất, '}${fmt.so(co[0])} trong ${don(co[1])}`, cot: tuan.map(t => ({ nhan: `Tuần ${fmt.ngayNgan(t.tu)}`, so: t.hoan / (t.hoan + t.xong || 1), chu: t.hoan + t.xong ? `hoàn ${fmt.pt(t.hoan, t.hoan + t.xong)}, ${fmt.so(t.hoan)} trong ${don(t.hoan + t.xong)}` : 'chưa có đơn kết thúc' })) }) : '',
      cuu.some(t => t.don) ? Tam.tien({ icon: 'goi', ten: 'Tiền cứu được', so: BD.tienGon(cuu.at(-1).tien), phu: `7 ngày gần nhất, ${fmt.so(cuu.at(-1).cuu)} trong ${don(cuu.at(-1).don)} đã gọi`, cot: cuu.map(t => ({ nhan: `Tuần ${fmt.ngayNgan(t.tu)}`, so: t.tien, chu: t.don ? `${fmt.tien(t.tien)}, cứu ${fmt.so(t.cuu)} trong ${don(t.don)}` : 'chưa có đơn nào' })) }) : '',
      s.ve ? Tam.cot({ icon: 'lich', ten: 'Hàng về đã chờ bao lâu', phu: 'mọi ngày', ds: cho.map((n, i) => ({ ten: CHO[i], so: n, giai: i === 3 ? 'Nên đòi đơn vị vận chuyển' : '' })) }) : '',
      ly_do.length ? Tam.dai({ icon: 'canh', ten: 'Vì sao giao chưa được', phu: don(s.cuu), ds: ly_do.map(r => ({ ten: r.ten, so: r.so, chu: fmt.so(r.so), giai: r.ten })) }) : '',
    ]); };
  /* Mỗi sàn gọi trạng thái một kiểu, gom về vài chữ dễ hiểu */
  const ttSan = s => { const t = String(s || '').toUpperCase(); return /CANCEL/.test(t) ? ['Đã hủy', 'dung'] : /REJECT/.test(t) ? ['Bị từ chối', 'dung'] : /COMPLET|REFUND_PAID|SUCCESS|CLOSED/.test(t) ? ['Xong', 'tot'] : /REQUEST|PENDING|AWAIT/.test(t) ? ['Đang chờ', 'chu-y'] : t ? ['Đang xử lý', 'dang'] : ['Chưa rõ', '']; };
  const nhan = ([t, lop]) => html`<span class="tt ${lop}">${t}</span>`;
  const cho = s => s ? Math.max(0, soNgay(s.slice(0, 10), homNay())) : null, choChu = n => n == null ? 'Chưa rõ' : n ? `${n} ngày` : 'Hôm nay';
  const caDoi = () => App.co('xem_het'), don = n => fmt.so(n) + ' đơn';

  const goiAi = r => ({ ten: r.name, id: r.customer_id, dnc: r.dnc });
  const oKhach = r => html`<td class="dau-the">${r.customer_id ? tenGoi(html`<button type="button" class="pos-hoan-ten cat ten-nguoi" data-khach="${r.customer_id}">${r.name}</button>`, r.phone, goiAi(r)) : tenGoi(html`<b>${r.name || 'Chưa rõ khách'}</b>`, r.phone, goiAi(r))}
    ${r.phone ? html`<small class="so">${soMang(r.phone, goiAi(r))}${r.dnc ? html` · <span class="qua-han">Không liên hệ</span>` : ''}</small>` : ''}</td>`;
  const oDon = r => html`<td data-nhan="Đơn POS Cake"><b class="so">${r.ma_ngoai || '#' + r.id}</b>${r.ma_vd ? html`<small class="so">${r.van_chuyen ? r.van_chuyen + ' ' : ''}${r.ma_vd}</small>` : html`<small>Chưa có mã vận đơn</small>`}</td>`;
  const oHang = r => html`<td class="ca-dong pos-hoan-hang" data-nhan="Hàng"><span title="${r.hang}">${r.hang || 'Chưa rõ sản phẩm'}</span><small>${[r.cua_hang, caDoi() && r.user_name, r.cu && 'Đơn cũ'].filter(Boolean).join(', ')}</small></td>`;
  const oTien = n => html`<td class="phai-chu so" data-nhan="Tiền"><b>${fmt.tien(n)}</b></td>`;
  const nutGoi = r => goiDuoc(r.phone, goiAi(r)) ? html`<button class="nut be" ${nutBamGoi(r.phone, goiAi(r))}>${icon('goi')}Gọi</button>` : '';
  const nutViec = r => html`<td class="ca-dong"><div class="nhom-nut pos-hoan-nut">${nutGoi(r)}${r.customer_id ? html`<button type="button" class="nut be" data-khach="${r.customer_id}">Hồ sơ</button>` : ''}${r.ma_vd ? html`<button type="button" class="nut be" data-chep="${r.ma_vd}">${icon('chep')}Mã vận đơn</button>` : ''}</div></td>`;
  const dauBang = (...cot) => html`<thead><tr>${cot.map(c => html`<th class="${['Tiền', 'Phí', 'Thu hộ'].includes(c) ? 'phai-chu' : ''}">${c}</th>`)}<th><span class="an-chu">Việc làm được</span></th></tr></thead>`;

  const luc = s => s ? `${s.slice(11, 16)} ${fmt.ngayNgan(s)}` : '';
  /* Lý do hụt mới nhất, lời hãng ghi sau cùng nếu đang giao lại, và nút gọi bưu tá */
  const oHut = r => html`${r.hut_ly_do ? html`<small class="pos-hoan-hut" title="${r.hut_ly_do}">${luc(r.hut_luc)}: ${r.hut_ly_do}</small>` : ''}${r.giao_lai ? html`<small class="pos-hoan-hut">Đang giao lại${r.hang_luc ? `, hãng báo lúc ${luc(r.hang_luc)}` : ''}</small>` : ''}
    ${r.buu_ta_sdt ? html`<button class="nut be pos-hoan-bt" ${nutBamGoi(r.buu_ta_sdt, { ten: 'bưu tá' })} title="${[r.buu_ta, fmt.sdt(r.buu_ta_sdt)].filter(Boolean).join(', ')}">${icon('goi')}Gọi bưu tá${nhanMang(r.buu_ta_sdt)}</button>` : ''}`;

  /* Cứu đơn: kết quả gọi ghi vào sổ gọi của đơn, tin nhắn soạn theo lý do hụt, người gọi tự chép gửi */
  const KQ = [['da_xac_nhan', 'Giao lại'], ['khach_huy', 'Khách hủy'], ['khong_nghe', 'Chưa nghe máy']], TEN_KQ = { ...Object.fromEntries(KQ), hen_lai: 'Hẹn gọi lại', sai_so: 'Sai số' };
  const oGoi = r => html`<td class="ca-dong pos-cuu" data-nhan="Kết quả gọi">${r.dnc || !App.co('don_tao') || !App.co('ghi') ? html`<b>${r.goi ? TEN_KQ[r.goi.tt] : 'Chưa gọi'}</b>` : html`<div class="tab" role="group" aria-label="Kết quả gọi ${r.name}">${KQ.map(([k, t]) => html`<button type="button" data-kq="${k}" data-don="${r.id}" aria-pressed="${String(r.goi?.tt === k)}">${t}</button>`)}</div>`}
    <small>${r.goi ? [r.goi.ai, luc(r.goi.luc)].filter(Boolean).join(', ') : 'Chưa ai gọi từ lần hụt này'}</small>${r.goi?.ghi ? html`<small>${r.goi.ghi}</small>` : ''}
    ${r.dnc ? '' : html`<button type="button" class="nut be" data-tin="${r.tin}" title="${r.tin}">${icon('chep')}Chép tin nhắn</button>`}</td>`;
  const oThu = r => html`<td class="phai-chu so" data-nhan="Thu hộ"><b>${fmt.tien(r.thu)}</b></td>`;

  const BANG = {
    cuu: d => html`<table>${dauBang('Khách', 'Đơn POS Cake', 'Hàng', ...(d.tab === 'cuu' ? ['Thu hộ', 'Giao hàng', 'Kết quả gọi'] : ['Tiền', 'Giao hàng']))}<tbody>${d.ds.map(r => html`<tr class="${['da_xac_nhan', 'khach_huy'].includes(r.goi?.tt) ? 'pos-cuu-xong' : ''}">${oKhach(r)}${oDon(r)}${oHang(r)}${d.tab === 'cuu' ? oThu(r) : oTien(r.total)}
      <td data-nhan="Giao hàng"><b class="${r.lan_giao > 1 ? 'qua-han' : ''}">${r.lan_giao ? `Đã thử ${r.lan_giao} lần` : 'Giao chưa được'}</b><small>${cho(r.loi_giao) ? `Hụt lần đầu ${cho(r.loi_giao)} ngày trước` : 'Hụt lần đầu hôm nay'}</small>${oHut(r)}</td>${d.tab === 'cuu' ? oGoi(r) : ''}${nutViec(r)}</tr>`)}</tbody></table>`,
    ve: d => html`<table>${dauBang('Khách', 'Đơn POS Cake', 'Hàng', 'Tiền', 'Đã chờ')}<tbody>${d.ds.map(r => { const n = cho(r.ve_luc), lau = n > d.doi_hang; return html`<tr class="${lau ? 'pos-hoan-lau' : ''}">${oKhach(r)}${oDon(r)}${oHang(r)}${oTien(r.total)}
      <td data-nhan="Đã chờ"><b class="${lau ? 'qua-han' : ''}">${choChu(n)}</b><small>${lau ? 'Cần đòi đơn vị vận chuyển' : r.ve_luc ? `Từ ${fmt.ngay(r.ve_luc)}` : ''}</small>${r.ly_do ? html`<small>${r.ly_do}</small>` : ''}</td>${nutViec(r)}</tr>`; })}</tbody></table>`,
    da: d => html`<table>${dauBang('Khách', 'Đơn POS Cake', 'Hàng', 'Tiền', 'Hoàn')}<tbody>${d.ds.map(r => { const phan = r.tt_goc === 15; return html`<tr>${oKhach(r)}${oDon(r)}${oHang(r)}${oTien(phan ? r.tien_tra : r.total)}
      <td data-nhan="Hoàn">${nhan(phan ? ['Hoàn một phần', 'chu-y'] : ['Hoàn cả đơn', 'xau'])}<small class="so">${fmt.ngay(r.hoan_luc)}</small><small>${r.ly_do || 'Chưa ghi lý do'}</small></td>${nutViec(r)}</tr>`; })}</tbody></table>`,
    phieu: d => html`<table>${dauBang('Khách', 'Phiếu', 'Hàng khách trả', 'Tiền', 'Phí', 'Tình trạng')}<tbody>${d.ds.map(r => html`<tr>${oKhach(r)}
      <td data-nhan="Phiếu"><b class="so">${r.so}</b><small class="so">${r.goc_so ? `Đơn gốc ${r.goc_so}` : 'Không ghi đơn gốc'}${r.goc_so && !r.goc_id ? ' (chưa có trong CRM)' : ''}</small>${r.doi_so ? html`<small class="so">Đổi sang đơn ${r.doi_so}</small>` : ''}</td>${oMon(r)}${oTien(r.tien)}
      <td class="phai-chu so" data-nhan="Phí">${r.phi ? fmt.tien(r.phi) : '0'}</td><td data-nhan="Tình trạng">${nhan(TT_PHIEU[r.tt] || ['Chưa rõ', ''])}<small class="so">${fmt.ngay(r.xong || r.tao)}</small>${r.ly_do ? html`<small>${r.ly_do}</small>` : ''}</td>${nutViec(r)}</tr>`)}</tbody></table>`,
    san: d => html`<table>${dauBang('Khách', 'Đơn trên sàn', 'Hàng khách trả', 'Tiền', 'Tình trạng')}<tbody>${d.ds.map(r => html`<tr>${oKhach(r)}
      <td data-nhan="Đơn trên sàn"><b class="so">${r.don_san || r.goc_so || r.ma}</b><small>${r.ten_san}</small>${r.ma_vd ? html`<small class="so">${r.ma_vd}</small>` : ''}</td>${oMon(r)}${oTien(r.tien)}
      <td data-nhan="Tình trạng">${nhan(ttSan(r.tt))}<small class="so">${fmt.ngay(r.tao)}</small>${r.ly_do || r.ghi_chu ? html`<small>${[r.ly_do, r.ghi_chu].filter(Boolean).join('. ')}</small>` : ''}</td>${nutViec(r)}</tr>`)}</tbody></table>`,
  };
  BANG.lai = BANG.cuu;
  const oMon = r => html`<td class="ca-dong pos-hoan-hang" data-nhan="Hàng khách trả"><span>${r.hang.length ? r.hang.map(h => `${[h.ten, ...[h.mau_sac, h.size].filter(v => v && !h.ten.includes(v))].join(' ')} x${h.so_luong}`).join(', ') : 'Phiếu không ghi món nào'}</span>${r.cua_hang ? html`<small>${r.cua_hang}</small>` : ''}</td>`;

  const RONG = {
    cuu: ['Không có đơn nào cần cứu', 'Khi đơn vị vận chuyển báo giao chưa được, đơn sẽ hiện ở đây để gọi khách ngay.'],
    lai: ['Không có đơn nào đang giao lại', 'Đơn từng giao hụt mà hãng đang đi giao lại sẽ hiện ở đây.'],
    ve: ['Không có đơn nào đang hoàn về', 'Đơn POS Cake báo đang hoàn sẽ hiện ở đây cho tới khi kho nhận lại hàng.'],
    da: ['Không có đơn hoàn trong khoảng ngày này', 'Tính theo ngày nhận lại hàng. Thử xem khoảng ngày rộng hơn.'],
    phieu: ['Không có phiếu đổi trả trong khoảng ngày này', 'Tính theo ngày lập phiếu ở POS Cake. Thử xem khoảng ngày rộng hơn.'],
    san: ['Không có yêu cầu trả hàng trên sàn trong khoảng ngày này', 'Tính theo ngày khách gửi yêu cầu.'],
  };

  App.page('pos-hoan', {
    thanhKhach: true, ten: 'Hàng hoàn', icon: 'lui', nhom: 'Đơn và kho', quyen: ['don'],
    async render(el, q) {
      const [k, tu, den] = ky.doc(q), tab = q.tab in BANG ? q.tab : 'cuu', moi = soDong(), cuaHang = App.meta.cua_hang || [], owner = caDoi() ? q.owner || '' : '';
      const d = await api.get('/api/pos/hoan', { tab, tu, den, owner, cua_hang: q.cua_hang, q: q.q, trang: q.trang, moi_trang: moi, ...(GAP.mo() ? { hinh: 1 } : {}) }), s = d.so;
      const di = them => App.diToi('pos-hoan', Object.fromEntries(Object.entries({ ...q, tab, ky: k, ...them }).filter(([, v]) => v !== '' && v != null)));
      const mau = s.xong + s.hoan, nhomPhieu = tab === 'phieu' || tab === 'san', dem_ = { da: s.hoan + s.phan + s.hoan_doi + s.phan_doi }, dangLoc = q.q || q.cua_hang || owner;
      const loi = nhomPhieu && (tab === 'phieu' ? d.loi : d.san_loi);
      ve(el, html`<div class="pos-hoan"><div class="dau"><div><h1>${App.pages['pos-hoan'].ten}</h1><p>Theo đơn ở POS Cake${caDoi() ? '' : ', chỉ khách của bạn'}</p></div>${GAP.nut()}</div>
        ${thanhKy(k, tu, den, { them: html`${caDoi() ? chon('owner', dsSale(owner), maSale(owner), { rong: 'Tất cả nhân viên', nhan: 'Nhân viên' }) : ''}${cuaHang.length > 1 ? chon('cua_hang', cuaHang, q.cua_hang, { rong: 'Tất cả cửa hàng', nhan: 'Cửa hàng' }) : ''}` })}
        ${d.bat ? '' : html`<p class="nhac vang">${icon('canh')}<span>Kết nối POS Cake đang tắt, số ở đây không còn được cập nhật.${App.duocVao('ket-noi') ? html` <a href="#ket-noi">Mở Kết nối</a>` : ''}</span></p>`}
        ${Tam.nhom({ thuoc: 'data-tab', dang: tab === 'san' ? 'phieu' : tab, nhan: 'Loại hàng hoàn', ds: [
          { khoa: 'cuu', ten: 'Cần cứu', so: s.cuu, phu: s.cuu ? `${BD.tienGon(s.cuu_tien)}, gọi ngay` : 'không có đơn hụt', icon: 'goi', mau: 'do', giai: 'Đơn đang giao mà đơn vị vận chuyển báo giao chưa được, trừ đơn hãng đang đi giao lại. Không theo khoảng ngày' },
          s.lai || tab === 'lai' ? { khoa: 'lai', ten: 'Đang giao lại', so: s.lai, phu: 'chưa cần gọi', icon: 'xe', mau: 'troi', giai: 'Đơn từng giao hụt, hãng đang đi giao lại' } : null,
          { khoa: 've', ten: 'Đang hoàn về', so: s.ve, phu: s.ve_lau ? `${fmt.so(s.ve_lau)} đơn quá ${d.doi_hang} ngày` : s.ve ? BD.tienGon(s.ve_tien) : 'không có đơn nào', icon: 'lui', mau: 'cam', giai: `${fmt.tien(s.ve_tien)}. Hàng đang trên đường về kho. Không theo khoảng ngày` },
          { khoa: 'da', ten: 'Đã hoàn', so: dem_.da, phu: s.hoan_tien ? BD.tienGon(s.hoan_tien) : 'trong ngày đang xem', icon: 'kho', mau: 'tim', giai: `Hoàn xong trong khoảng ngày đang xem: ${don(s.hoan)} hoàn cả đơn, ${don(s.phan)} hoàn một phần${s.hoan_doi + s.phan_doi ? `, ${don(s.hoan_doi + s.phan_doi)} đổi` : ''}. Tiền của đơn hoàn cả đơn: ${fmt.tien(s.hoan_tien)}` },
          { khoa: 'phieu', ten: 'Phiếu đổi trả', so: d.co_san || d.san_loi ? s.phieu || 'Xem' : s.phieu ?? 'Xem', phu: 'ở cửa hàng, trên sàn', icon: 'hai_chieu', mau: 'ngoc', giai: 'Theo ngày lập phiếu ở POS Cake' }].filter(Boolean) })}
        ${GAP.mo() && d.hinh ? hinh(d, s, mau) : ''}
        <div class="loc"><input type="search" name="q" value="${q.q || ''}" placeholder="Mã đơn, mã vận đơn, SĐT, tên" title="Tìm ở mọi ngày" aria-label="Tìm đơn ở mọi ngày" enterkeyhint="search">
          ${nhomPhieu && (d.co_san || d.san_loi) ? html`<div class="tab" role="group" aria-label="Nơi trả hàng"><button type="button" data-tab="phieu" aria-pressed="${String(tab === 'phieu')}">Ở cửa hàng</button><button type="button" data-tab="san" aria-pressed="${String(tab === 'san')}">Trên sàn</button></div>` : ''}
          ${dangLoc ? html`<button type="button" class="nut phu" data-bo-loc>Bỏ lọc</button>` : ''}<p class="mo pos-hoan-chu">Cần cứu và Đang hoàn về luôn hiện đủ mọi ngày. Tính cả đơn cũ có từ trước lúc bật kết nối${s.don_cu ? ` (${don(s.don_cu)} trong khoảng ngày này)` : ''}.</p></div>
        ${loi ? html`<p class="nhac vang">${icon('canh')}<span>Chưa lấy được phần này: ${loi}. Đơn hàng và các tab khác vẫn đúng.</span></p>` : ''}
        ${phanTrang({ tong: d.tong, trang: d.trang, moi })}
        <div class="bang the">${d.ds.length ? BANG[tab]({ ...d, tab }) : dangLoc ? trong('Không có đơn nào khớp', 'Thử bỏ bớt điều kiện lọc.', html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>`) : trong(...RONG[tab])}</div></div>`);
      $$('.thanh-ky select', el).forEach(i => i.classList.toggle('dang-loc', !!i.value));
      ganKy(el, r => di({ ...ky.q(r.ky, r.tu, r.den), trang: '' }));
      on(el, 'change', '.thanh-ky select', i => di({ [i.name]: i.value, trang: '' }));
      on(el, 'change', '.loc [name=q]', i => di({ q: i.value.trim(), trang: '' }));
      on(el, 'click', '[data-bo-loc]', () => di({ q: '', cua_hang: '', owner: '', trang: '' }));
      on(el, 'click', '[data-tab]', b => di({ tab: b.dataset.tab, trang: '' }));
      on(el, 'click', '.phan-trang [data-trang]', b => di({ trang: b.dataset.trang }));
      on(el, 'change', '.phan-trang [name=moi]', () => q.trang ? di({ trang: '' }) : App.lamMoi());
      on(el, 'click', '[data-gap]', () => { GAP.doi(); App.lamMoi(); });
      on(el, 'click', '[data-khach]', b => App.moKhach(+b.dataset.khach));
      on(el, 'click', '[data-tin]', b => App.chep(b.dataset.tin, 'Đã chép tin nhắn'));
      on(el, 'click', '[data-kq]', async b => {
        b.closest('.tab').querySelectorAll('button').forEach(n => { n.disabled = true; });
        try { await api.post('/api/don/goi', { id: +b.dataset.don, tt: b.getAttribute('aria-pressed') === 'true' ? 'chua' : b.dataset.kq }); App.toast('Đã lưu'); } catch (e) { App.toast(e.message, 'loi'); }
        App.lamMoi();
      });
      on(el, 'click', '[data-chep]', b => App.chep(b.dataset.chep, 'Đã chép mã vận đơn'));
    },
  });

  /* ---------- Báo cáo ---------- */
  App.baoCao('pos-hoan', {
    ten: 'Hàng hoàn', quyen: 'bc_doanh_so',
    async ve(than, st) {
      const d = await api.get('/api/pos/hoan/bao_cao', { tu: st.tu, den: st.den, owner: st.owner }), t = d.tong, cu = d.truoc;
      on(than, 'click', '[data-90]', () => st.di(ky.q('90')));
      if (!t.don) return ve(than, html`<section class="khoi">${trong(`${st.tu === st.den ? 'Ngày này' : 'Kỳ này'} chưa có đơn nào giao xong hay hoàn`, 'Tỷ lệ hoàn tính trên đơn đã có kết quả. Đơn còn đang giao thì chưa tính, chọn kỳ dài hơn để có số.', html`<div class="nhom-nut giua-nut">${st.ky === '90' ? '' : html`<button type="button" class="nut chinh" data-90>Xem 90 ngày</button>`}${App.duocVao('pos-hoan') ? html`<a class="nut" href="#pos-hoan">Mở màn Hàng hoàn</a>` : ''}</div>`)}</section>`);
      const tyLe = r => r.it ? html`<span class="mo">ít đơn</span>` : BD.oVach(html`<b>${fmt.pt(r.hoan, r.don)}</b>`, r.hoan, r.don), trongKy = BCB.trong('Không có đơn nào hoàn trong kỳ này.');
      const so = [{ ten: 'Đơn', phai: 1, v: r => fmt.so(r.don), csv: r => r.don }, { ten: 'Hoàn', phai: 1, v: r => fmt.so(r.hoan), csv: r => r.hoan }, { ten: 'Hoàn trên đơn xong', phai: 1, v: tyLe, csv: r => r.it ? 'ít đơn' : Math.round(r.hoan / r.don * 1000) / 10 }];
      const cot = ten => [{ ten, v: r => r.ten }, ...so, { ten: 'Tiền hoàn', phai: 1, an: 1, v: r => BD.tienGon(r.tien), csv: r => r.tien }], mon = { ten: 'Món trả', phai: 1, an: 1, v: r => fmt.so(r.mon), csv: r => r.mon };
      const COT = { san_pham: [{ ten: 'Sản phẩm', v: r => r.ten }, ...so, mon], bien_the: [{ ten: 'Sản phẩm', v: r => r.ten }, { ten: 'Màu', v: r => r.mau_sac || '–' }, { ten: 'Size', v: r => r.size || '–' }, ...so, mon],
        cua_hang: cot('Cửa hàng'), van_chuyen: cot('Đơn vị vận chuyển'), tinh: cot('Tỉnh'), nhan_vien: cot('Nhân viên'),
        ly_do: [{ ten: 'Lý do', v: r => r.ten }, { ten: 'Đơn hoàn', csv: r => r.hoan }, { ten: 'Tiền', csv: r => r.tien }] };
      const itHoan = t.hoan < d.it, coBT = d.bien_the.some(r => r.mau_sac || r.size);
      const bang = (k, rong, ten, phu = '') => BCB.khoi(rong, ten, html`<div class="pos-hoan-bang" data-bang="${k}"></div>`, { phu: [phu, d.so_dong[k] > d[k].length && `${fmt.so(d[k].length)} dòng đầu trong ${fmt.so(d.so_dong[k])} dòng`].filter(Boolean).join('. '), phai: BCB.nutTai(k) });
      const ld = d.ly_do[0], sp = d.san_pham.filter(r => !r.it && r.hoan).sort((a, b) => b.hoan / b.don - a.hoan / a.don)[0], duSo = cu.don >= d.it && t.don >= d.it, hon = duSo ? Math.round(t.hoan / t.don * 100 - cu.hoan / cu.don * 100) : 0;
      const ket = BD.ket([duSo && hon ? { muc: hon > 0 ? 'xau' : 'tot', chu: `Tỷ lệ hoàn ${hon > 0 ? 'tăng' : 'giảm'} ${Math.abs(hon)} điểm`, phu: `Từ ${fmt.pt(cu.hoan, cu.don)} sang ${fmt.pt(t.hoan, t.don)}${t.phi ? `, đã mất ${BD.tienGon(t.phi)} phí giao` : ''}` } : null,
        ld && !itHoan && ld.ten === 'Chưa ghi lý do' ? { muc: 'y', chu: `${don(ld.hoan)} hoàn chưa ghi lý do`, phu: `${fmt.pt(ld.hoan, t.hoan)} đơn hoàn. Ghi đủ mới biết chỗ cần sửa`, href: App.duocVao('pos-hoan') ? '#pos-hoan' : '' } : ld && !itHoan ? { muc: 'y', chu: `Xử lý trước: ${ld.ten}`, phu: `Lý do nhiều nhất, ${don(ld.hoan)}, ${fmt.pt(ld.hoan, t.hoan)} đơn hoàn` } : null,
        sp ? { muc: 'tin', chu: `${sp.ten} hoàn nhiều nhất`, phu: `${fmt.pt(sp.hoan, sp.don)}, ${fmt.so(sp.hoan)} trong ${don(sp.don)}` } : null]);
      st.soVoi(cu.ky);
      ve(than, html`<div class="dai-so">
          ${oSo({ ten: 'Hoàn trên đơn đã xong', so: fmt.pt(t.hoan, t.don), chinh: true, doi: cu.don >= d.it && t.don >= d.it ? doiKy(t.hoan / t.don * 100, cu.hoan / cu.don * 100, { nguoc: true, diem: true }) : '', phu: cu.don ? `kỳ trước ${fmt.pt(cu.hoan, cu.don)}` : '', giai: `Đơn hoàn chia cho đơn giao xong cộng đơn hoàn, theo ngày kết thúc, gồm cả đơn cũ. Khác số Hoàn trên đơn lên ở mục Nguồn bán. Báo cáo ở mục Phân tích theo mốc ngày chọn ở đó và có thể bỏ đơn cũ, nên số có thể khác. Kỳ trước: ${ky.chu(...cu.ky)}` })}
          ${oSo({ ten: 'Đơn hoàn', so: fmt.so(t.hoan), phu: `trong ${don(t.don)} đã kết thúc${d.doi.so ? `, thêm ${fmt.so(d.doi.so)} đơn đổi` : ''}`, giai: 'Không đếm đơn đổi hàng, như các báo cáo khác' })}
          ${oSo({ ten: 'Tiền hoàn', so: BD.tienThe(t.tien), phu: t.phi ? `phí giao đã mất ${BD.tienGon(t.phi)}` : '', giai: `${fmt.tien(t.tien)}. Tổng tiền các đơn hoàn cả đơn${d.doi.so ? `, gồm ${fmt.tien(d.doi.tien)} của đơn đổi` : ''}` })}
          ${oSo({ ten: 'Hoàn một phần', so: fmt.so(t.phan), phu: 'đơn, tính là giao xong' })}</div>
        ${ket}<p class="mo pos-hoan-chu">Tính theo ngày giao xong hoặc hoàn xong, gồm cả đơn cũ có từ trước lúc bật kết nối${t.cu ? ` (${don(t.cu)})` : ''}. Dòng dưới ${d.it} đơn ghi "ít đơn" và không xếp hạng.</p>
        <div class="o-luoi">
          ${BCB.khoi('r6', 'Vì sao hoàn', d.ly_do.length ? html`${itHoan ? html`<p class="mo">Mới có ${don(t.hoan)} hoàn, ít đơn nên chưa kết luận được.</p>` : ''}${BD.ngang(d.ly_do.slice(0, 10).map(r => ({ ten: r.ten, so: r.hoan, phu: itHoan ? '' : fmt.pt(r.hoan, t.hoan) })), { dang: don })}` : trongKy, { phai: d.ly_do.length ? BCB.nutTai('ly_do') : '' })}
          ${bang('cua_hang', 'r6', 'Cửa hàng')}
          ${bang('san_pham', coBT ? 'r6' : '', 'Sản phẩm', 'đơn hoàn một phần chỉ tính món khách trả')}
          ${coBT ? bang('bien_the', 'r6', 'Theo màu, size') : ''}
          ${bang('van_chuyen', 'r6', 'Đơn vị vận chuyển')}${bang('tinh', 'r6', 'Tỉnh')}${bang('nhan_vien', '', 'Nhân viên')}
        </div>`);
      for (const h of $$('[data-bang]', than)) { const k = h.dataset.bang; if (d[k].length) App.chiaTrang(h, d[k], ds => BCB.bang(COT[k], ds)); else ve(h, BCB.trong('Chưa có đơn nào ghi rõ sản phẩm.')); }
      BCB.ganTai(than, st, Object.fromEntries(Object.entries(COT).map(([k, c]) => [k, ['hoan-theo-' + k.replace('_', '-'), c.map(x => x.v === tyLe ? { ...x, ten: x.ten + ' (%)' } : x), d[k]]])));
    },
  });
})();
