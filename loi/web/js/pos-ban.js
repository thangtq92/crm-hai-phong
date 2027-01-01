'use strict';
/* Báo cáo Nguồn bán: nơi nào ra đơn, ra tiền. Dùng BCB trong bc-doanh-so.js */
(() => {
  const CHIEU = [['cua_hang', 'Cửa hàng'], ['page', 'Page'], ['nguon', 'Nguồn đơn'], ['camp', 'Chiến dịch'], ['quang_cao', 'Quảng cáo'], ['bai_viet', 'Bài viết'], ['marketer', 'Marketer']];
  const XEP = [['tien', 'Doanh số cao trước'], ['so_don', 'Nhiều đơn trước'], ['bo', 'Hủy, hoàn nhiều trước']];
  const TOI_DA = 4; /* số cửa hàng có màu riêng trên biểu đồ */
  const xem = { chieu: 'cua_hang', xep: 'tien' };
  const tr = n => BD.tienGon(n), het = r => r.so_don + r.huy + r.hoan, tb = (t, n) => n ? Math.round(t / n) : 0, pt1 = (a, b) => b ? Math.round(a / b * 1000) / 10 : 0;
  const cu = t => Object.fromEntries(['so_don', 'tien', 'giao_so', 'giao_tien', 'huy', 'hoan'].map(k => [k, t['truoc_' + k]]));
  const tyLe = (n, t) => t ? html`${fmt.pt(n, t)}${n ? html`<small>${fmt.so(n)} đơn</small>` : ''}` : '–';
  const soVoi = r => doiKy(r.tien, r.truoc_tien) || (r.tien ? 'Mới có' : '–');

  /* Trang đầu, xếp theo tiền: dải chia doanh số, phần của các dòng sau gộp thành Còn lại. Màu trong bảng khớp với dải */
  const daiNguon = (x, t) => { const con = t.tien - x.ds.reduce((a, r) => a + r.tien, 0), ds = x.ds.map((r, i) => ({ ten: r.ten, so: r.tien, mau: r.mau || BD.XAM })); return x.ds[0]?.mau ? Hinh.dai(con > 0 ? [...ds, { ten: 'Còn lại', so: con, mau: 'var(--lam-871)' }] : ds) : ''; };
  /* Tiền viết gọn, chạm hoặc rê chuột thấy số đủ. Nguồn đơn là logo, Page theo số thứ tự, còn lại giữ tên */
  const tien0 = n => html`<span title="${fmt.tien(n)}" data-du>${BD.tienThe(n)}</span>`;
  const tenO = (r, ds) => r.trong ? r.ten : xem.chieu === 'nguon' ? App.oNguon(r.ten, { ds: ds.map(x => x.ten) }) : xem.chieu === 'page' ? App.oPage(r.ten, r.page) : r.ten;
  const bangNguon = (ds, t) => html`<div class="bang the pos-ban-bang"><table><thead><tr><th>${CHIEU.find(c => c[0] === xem.chieu)[1]}</th><th class="phai-chu">Đơn</th><th class="phai-chu">Doanh số</th><th class="phai-chu">Đã giao</th><th class="phai-chu" title="Trên mọi đơn lên trong kỳ">Hủy</th><th class="phai-chu" title="Trên mọi đơn lên trong kỳ">Hoàn</th><th class="phai-chu">TB mỗi đơn</th><th class="phai-chu">So kỳ trước</th></tr></thead><tbody>${ds.map(r => html`<tr>
    <td class="dau-the ${r.trong ? 'mo' : ''}">${r.mau ? Hinh.cham(r.mau) : ''}${r.link ? html`<a href="${r.link}" target="_blank" rel="noopener noreferrer">${r.ten}</a>` : tenO(r, ds)}${r.phu ? html`<small>${xem.chieu === 'bai_viet' ? App.oPage(r.phu, r.page) : r.phu}</small>` : ''}</td>
    <td class="phai-chu so" data-nhan="Đơn">${fmt.so(r.so_don)}</td><td class="phai-chu so" data-nhan="Doanh số">${BD.oVach(html`<b>${tien0(r.tien)}</b>`, r.tien, t.tien, `${fmt.pt(r.tien, t.tien)} doanh số cả kỳ`)}</td>
    <td class="phai-chu so" data-nhan="Đã giao">${tien0(r.giao_tien)}${r.giao_so ? html`<small>${fmt.so(r.giao_so)} đơn</small>` : ''}</td>
    <td class="phai-chu so" data-nhan="Hủy">${tyLe(r.huy, het(r))}</td><td class="phai-chu so" data-nhan="Hoàn">${tyLe(r.hoan, het(r))}</td>
    <td class="phai-chu so" data-nhan="TB mỗi đơn">${r.so_don ? tien0(tb(r.tien, r.so_don)) : '–'}</td><td class="phai-chu so" data-nhan="So kỳ trước">${soVoi(r)}</td></tr>`)}<tr class="dong-tong"><td class="dau-the">Tổng cả kỳ</td><td class="phai-chu so" data-nhan="Đơn">${fmt.so(t.so_don)}</td><td class="phai-chu so" data-nhan="Doanh số">${tien0(t.tien)}</td><td class="phai-chu so" data-nhan="Đã giao">${tien0(t.giao_tien)}</td>
    <td class="phai-chu so" data-nhan="Hủy">${fmt.pt(t.huy, het(t))}</td><td class="phai-chu so" data-nhan="Hoàn">${fmt.pt(t.hoan, het(t))}</td><td class="phai-chu so" data-nhan="TB mỗi đơn">${t.so_don ? tien0(tb(t.tien, t.so_don)) : '–'}</td><td class="phai-chu so" data-nhan="So kỳ trước">${soVoi(t)}</td></tr></tbody></table></div>`;

  const bangDoi = ds => html`<div class="bang the"><table><thead><tr><th>Ngày lên đơn</th><th class="phai-chu">Đơn POS Cake</th><th class="phai-chu">Đơn CRM</th><th class="phai-chu">Tiền POS Cake</th><th class="phai-chu">Tiền CRM</th><th>Kết quả</th></tr></thead><tbody>${ds.map(r => html`<tr class="${r.lech && !r.dang ? 'pos-ban-lech' : ''}">
    <td class="dau-the so">${fmt.ngay(r.ngay)}${r.chua ? html`<small>${fmt.so(r.chua)} đơn chưa xác nhận, chưa tính</small>` : ''}</td><td class="phai-chu so" data-nhan="Đơn POS Cake">${fmt.so(r.so_pos)}</td><td class="phai-chu so" data-nhan="Đơn CRM">${fmt.so(r.so_crm)}</td>
    <td class="phai-chu so" data-nhan="Tiền POS Cake">${fmt.tien(r.tien_pos)}</td><td class="phai-chu so" data-nhan="Tiền CRM">${fmt.tien(r.tien_crm)}</td>
    <td class="goc-the">${!r.lech ? html`<span class="tt tot">Khớp</span>` : r.dang ? html`<span class="tt">Đang bán</span>` : html`<span class="tt xau">Lệch ${r.tien_crm === r.tien_pos ? fmt.so(Math.abs(r.so_crm - r.so_pos)) + ' đơn' : tr(Math.abs(r.tien_crm - r.tien_pos))}</span>`}</td></tr>`)}</tbody></table></div>`;

  const tienQC = (n, te) => te === 'VND' ? fmt.tien(Math.round(n)) : `${n.toLocaleString('vi-VN')} ${te}`;
  /* Màn Quảng cáo dùng lại bảng này. Không có gì để hiện thì để trống */
  App.qcPos = async host => {
    const { qc } = await api.get('/api/pos/ban/qc').catch(() => ({}));
    if (!qc?.ds.length || !host.isConnected) return;
    ve(host, html`<section class="khoi"><div class="khoi-dau">${BD.tieu('Chiến dịch lấy từ POS Cake')}</div><p class="mo mk-duoi">Chi tiêu từ ${fmt.ngayNgan(qc.tu)} tới ${fmt.gio(qc.luc)}. Đơn và doanh số tính theo mã quảng cáo hoặc UTM ghi trên đơn.</p><div data-qc></div></section>`);
    App.chiaTrang($('[data-qc]', host), qc.ds, bangQC);
  };
  const bangQC = ds => html`<div class="bang the"><table><thead><tr><th>Chiến dịch</th><th class="phai-chu">Đã chi</th><th class="phai-chu">Đơn</th><th class="phai-chu">Doanh số</th><th class="phai-chu">Chi trên doanh số</th></tr></thead><tbody>${ds.map(c => html`<tr>
    <td class="dau-the">${c.ten}${c.tk ? html`<small>${c.tk}</small>` : ''}</td><td class="phai-chu so" data-nhan="Đã chi">${tienQC(c.chi, c.tien_te)}</td><td class="phai-chu so" data-nhan="Đơn">${fmt.so(c.so_don)}</td><td class="phai-chu so" data-nhan="Doanh số">${fmt.tien(c.tien)}</td>
    <td class="phai-chu so" data-nhan="Chi trên doanh số">${c.tien_te !== 'VND' || !c.chi ? '–' : c.tien ? fmt.pt(c.chi, c.tien) : html`<span class="qua-han">Chưa ra đơn</span>`}</td></tr>`)}</tbody></table></div>`;

  App.baoCao('pos-ban', {
    ten: 'Nguồn bán', quyen: 'bc_hieu_qua',
    async ve(than, st) {
      const ca_cu = st.q.ca_cu === '1' ? 1 : '', loc = { tu: st.tu, den: st.den, owner: st.owner, ca_cu };
      const layBang = (trang, moi) => api.get('/api/pos/ban/bang', { ...loc, chieu: xem.chieu, xep: xem.xep, trang, moi_trang: moi });
      const [d, dau] = await Promise.all([api.get('/api/pos/ban', loc), layBang(1, soDong())]);
      const nay = d.tong, truoc = cu(nay), coDon = het(nay) > 0 || nay.tien > 0, soNgayKy = d.theo_gio ? 1 : d.moc.length;
      const muc = BCB.muc(soNgayKy), cacMuc = BCB.cacMuc(soNgayKy), bat = d.moc_bat ? ` POS Cake (${fmt.ngay(d.moc_bat)})` : '';
      const oBo = (ten, k, giai) => oSo({ ten, so: fmt.pt(nay[k], het(nay)), giai, ...(truoc[k] >= 5 && het(nay) ? { doi: doiKy(nay[k] / het(nay) * 100, truoc[k] / het(truoc) * 100, { nguoc: true, diem: true }), phu: fmt.so(nay[k]) + ' đơn' } : { phu: `${fmt.so(nay[k])} đơn, kỳ trước ${fmt.so(truoc[k])}` }) });
      const doi = d.doi, lech = doi?.ds.filter(r => r.lech && !r.dang).length || 0;

      const top = xem.xep === 'tien' ? dau.ds.find(r => !r.trong) : null, bo = nay.huy + nay.hoan, bo0 = truoc.huy + truoc.hoan;
      const ket = BD.ket([BD.viSao({ doanh_thu: nay.tien, so_don: nay.so_don }, { doanh_thu: truoc.tien, so_don: truoc.so_don }, '', 'Doanh số'),
        top?.tien && nay.so_don >= 5 ? { muc: 'tin', chu: `${xem.chieu === 'page' ? App.tenPage(top.ten, top.page) : top.ten} ra tiền nhiều nhất`, phu: `${tr(top.tien)}, ${fmt.pt(top.tien, nay.tien)} doanh số` } : null,
        bo >= 5 && bo / het(nay) >= .1 ? { muc: 'xau', chu: `${fmt.so(bo)} đơn hủy, hoàn, ${fmt.pt(bo, het(nay))} đơn lên`, phu: `Kỳ trước ${fmt.so(bo0)} đơn. Xem lý do ở tab Hàng hoàn`, href: App.co('bc_doanh_so') ? '#bao-cao?' + new URLSearchParams({ muc: 'pos-hoan', ky: st.ky, ...(st.ky === 'chon' ? { tu: st.tu, den: st.den } : {}), ...(st.owner ? { owner: st.owner } : {}) }) : '' } : null,
        lech ? { muc: 'xau', chu: `${fmt.so(lech)} ngày lệch với POS Cake`, phu: 'Mở Đối chiếu POS để xem từng đơn', href: App.duocVao('pos-doi-chieu') ? '#pos-doi-chieu' : '' } : null]);
      st.soVoi(d.truoc);
      ve(than, html`${d.noi ? '' : html`<p class="nhac vang pos-ban-nhac">${icon('canh')}<span>Chưa nối POS Cake nên chưa biết đơn đến từ Page, quảng cáo nào.</span>${App.duocVao('ket-noi') ? html`<a class="nut be" href="#ket-noi">Mở Kết nối</a>` : ''}</p>`}${coDon ? '' : st.rong(d.don_cu && !ca_cu ? 'đơn nào lên từ lúc nối POS Cake' : 'đơn nào')}
        ${d.don_cu || ca_cu ? html`<div class="pos-ban-cu"><label class="cong-tac"><input type="checkbox" role="switch" data-ca-cu ${ca_cu ? 'checked' : ''}><span>Tính cả đơn trước lúc nối</span></label><small class="mo">${ca_cu ? `Đang gồm ${fmt.so(d.don_cu)} đơn cũ, nên cao hơn báo cáo Doanh số.` : `Kỳ này có ${fmt.so(d.don_cu)} đơn lên trước lúc nối${bat}, chưa tính.`}</small></div>` : ''}
        <div class="dai-so pos-ban-so">
          ${oSo({ ten: 'Doanh số lên đơn', so: BD.tienThe(nay.tien), chinh: true, doi: doiKy(nay.tien, truoc.tien), phu: truoc.tien ? 'kỳ trước ' + tr(truoc.tien) : '', giai: `${fmt.tien(nay.tien)}. Đơn lên trong kỳ, không tính đơn hủy, hoàn. Kỳ trước: ${ky.chu(...d.truoc)}` })}
          ${oSo({ ten: 'Đã giao thành công', so: BD.tienThe(nay.giao_tien), doi: doiKy(nay.giao_tien, truoc.giao_tien), phu: fmt.so(nay.giao_so) + ' đơn', giai: `${fmt.tien(nay.giao_tien)}. Đơn lên trong kỳ mà khách đã nhận. Kỳ trước tính tới cùng thời điểm như hôm nay` })}
          ${oSo({ ten: 'Số đơn', so: fmt.so(nay.so_don), doi: doiKy(nay.so_don, truoc.so_don), phu: 'không tính hủy, hoàn' })}
          ${oSo({ ten: 'Trung bình mỗi đơn', so: BD.tienThe(tb(nay.tien, nay.so_don)), doi: doiKy(tb(nay.tien, nay.so_don), tb(truoc.tien, truoc.so_don)), giai: fmt.tien(tb(nay.tien, nay.so_don)) })}
          ${oBo('Hủy trên đơn lên', 'huy', 'Đơn đã hủy trên mọi đơn lên trong kỳ')}${oBo('Hoàn trên đơn lên', 'hoan', 'Đơn đã hoàn trên mọi đơn lên trong kỳ. Đơn mới gửi chưa biết có hoàn không, nên kỳ gần đây thường thấp hơn. Muốn xem trên đơn đã có kết quả thì mở mục Hàng hoàn')}</div>
        ${ket}<div class="o-luoi">
          ${BCB.khoi('', d.theo_gio ? 'Doanh số theo giờ' : 'Doanh số theo cửa hàng', html`<div data-chinh></div>`, { phai: !d.theo_gio && cacMuc.length > 1 ? BCB.tab('gop', cacMuc, muc, 'Gộp theo') : '' })}
          ${BCB.khoi('', 'Đơn đến từ đâu', html`<div class="pos-ban-chon">${BCB.tab('chieu', CHIEU, xem.chieu, 'Xem theo')}${chon('xep', XEP, xem.xep, { nhan: 'Xếp theo' })}</div><div data-bang></div>`, { phai: coDon ? BCB.nutTai('nguon') : '' })}
          ${d.qc ? BCB.khoi('', 'Chi quảng cáo', html`${d.qc.tk_dung ? html`<p class="nhac vang pos-ban-nhac">${icon('canh')}<span>${fmt.so(d.qc.tk_dung)} tài khoản quảng cáo đang bị khóa hoặc vướng thanh toán.</span></p>` : ''}<div data-qc></div>`, { phu: `từ ${fmt.ngayNgan(d.qc.tu)} tới ${fmt.gio(d.qc.luc)}` }) : ''}
          ${doi ? BCB.khoi('', 'So với thống kê POS Cake', html`${doi.ds.length && doi.loi ? html`<p class="nhac vang pos-ban-nhac">${icon('canh')}<span>Số POS Cake chưa cập nhật được: ${doi.loi}.</span></p>` : ''}<div data-doi></div><p class="mo bcb-chan">Bảng này đếm đơn đã xác nhận, không tính đơn hủy, hoàn. Tiền hàng đã trừ giảm giá, chưa gồm phí giao, tính cả đơn trước lúc nối. Hai bên có thể khác vì có đơn chưa vào được CRM, đơn đang hoàn về, hoặc đơn vừa sửa sau lần so gần nhất${doi.luc ? ` (${fmt.gio(doi.luc)})` : ''}.${App.duocVao('pos-doi-chieu') ? html` <a href="#pos-doi-chieu">Mở Đối chiếu POS</a> để so từng đơn.` : ''}</p>`,
            { phai: doi.ds.length ? lech ? html`<span class="tt xau">${fmt.so(lech)} ngày lệch</span>` : html`<span class="tt tot">Khớp</span>` : '' }) : ''}
        </div>`);

      /* Biểu đồ chồng theo cửa hàng, cửa hàng nhỏ gộp lại */
      const lon = d.duong.slice(0, TOI_DA), nho = d.duong.slice(TOI_DA);
      const cot = nho.length > 1 ? [...lon, [`${nho.length} cửa hàng khác`, d.moc.map((_, i) => nho.reduce((t, c) => t + c[1][i], 0))]] : [...lon, ...nho];
      const veChinh = m => {
        const noi = $('[data-chinh]', than); if (!cot.length) return ve(noi, BCB.trong('Chưa có đơn trong kỳ này.'));
        let nhan, loat;
        if (d.theo_gio) { const co = d.moc.map((_, i) => i).filter(i => (i >= 7 && i <= 21) || cot.some(c => c[1][i])), a = co[0], b = co.at(-1) + 1; nhan = d.moc.slice(a, b).map(h => +h + 'h'); loat = cot.map(([ten, so]) => ({ ten, so: so.slice(a, b) })); }
        else { const g = BCB.gop(d.moc, m); nhan = g.nhan; loat = cot.map(([ten, so]) => ({ ten, so: BCB.cong(so, g.vao, nhan.length) })); }
        const o = { nhan, loat, dang: 'tien', chong: true, cao: 250, moTa: 'Doanh số theo cửa hàng' };
        ve(noi, html`${loat.length > 1 ? BD.chuGiai(loat) : ''}<div class="bcb-do"></div>${BD.bangSo({ ...o, dau: d.theo_gio ? 'Giờ' : 'Ngày' })}`); BD.cot($('.bcb-do', noi), o);
      };
      veChinh(muc);
      on(than, 'click', '[data-gop]', b => { BCB.mucXem = b.dataset.gop; BCB.bamTab(than, b); veChinh(BCB.mucXem); });
      on(than, 'change', '[data-ca-cu]', i => st.di({ ca_cu: i.checked ? 1 : '' }));

      const host = $('[data-bang]', than); let moi = soDong(), lan = 0;
      const veBang = x => { if (xem.xep === 'tien' && x.trang === 1 && x.ds.filter(r => r.tien > 0).length > 1) x.ds.forEach((r, i) => { if (r.tien > 0) r.mau = r.trong ? BD.XAM : Tam.MAU[i] || BD.XAM; }); return ve(host, x.ds.length ? html`${daiNguon(x, nay)}${phanTrang({ tong: x.tong, trang: x.trang, moi })}${bangNguon(x.ds, nay)}` : BCB.trong('Chưa có đơn trong kỳ này.')); };
      const taiBang = trang => { const l = ++lan; return App.nap(host, async () => { const x = await layBang(trang, moi); if (l === lan) veBang(x); }).catch(e => App.toast(e.message, 'loi')); };
      veBang(dau);
      on(than, 'click', '[data-chieu]', b => { xem.chieu = b.dataset.chieu; BCB.bamTab(than, b); taiBang(1); });
      on(than, 'change', '[name=xep]', s => { xem.xep = s.value; taiBang(1); });
      on(host, 'click', '[data-trang]', b => taiBang(+b.dataset.trang));
      on(than, 'click', '[data-tai=nguon]', b => App.lam(b, async () => {
        const het1 = []; for (let t = 1; t <= 50; t++) { const x = await layBang(t, 100); het1.push(...x.ds); if (het1.length >= x.tong || !x.ds.length) break; }
        const so1 = (ten, k) => ({ ten, csv: r => r[k] });
        BCB.taiBang('nguon-ban', `${xem.chieu.replace('_', '-')}-${st.tu}-${st.den}`, [{ ten: CHIEU.find(c => c[0] === xem.chieu)[1], csv: r => r.ten }, so1('Đơn', 'so_don'), so1('Doanh số', 'tien'), so1('Đơn đã giao', 'giao_so'), so1('Tiền đã giao', 'giao_tien'), so1('Đơn hủy', 'huy'), so1('Đơn hoàn', 'hoan'),
          { ten: 'Hủy trên đơn lên (%)', csv: r => pt1(r.huy, het(r)) }, { ten: 'Hoàn trên đơn lên (%)', csv: r => pt1(r.hoan, het(r)) }, { ten: 'TB mỗi đơn', csv: r => tb(r.tien, r.so_don) }, so1('Doanh số kỳ trước', 'truoc_tien')], het1);
      }));
      on(host, 'change', '[name=moi]', s => { moi = +s.value; taiBang(1); });

      if (d.qc) { const h = $('[data-qc]', than); d.qc.ds.length ? App.chiaTrang(h, d.qc.ds, bangQC) : ve(h, BCB.trong('Không có chiến dịch nào chi tiền trong 7 ngày qua.')); }
      if (doi) {
        const h = $('[data-doi]', than);
        if (doi.ds.length) App.chiaTrang(h, doi.ds, bangDoi);
        else ve(h, BCB.trong(doi.loi ? `Chưa có số thống kê: ${doi.loi}.` : 'Chưa có số thống kê của POS Cake cho kỳ này. CRM đọc 7 ngày gần nhất mỗi giờ, 31 ngày mỗi đêm.'));
      }
    },
  });
})();
