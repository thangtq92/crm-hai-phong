'use strict';
/* Báo cáo Tổng quan: tóm tắt cả kỳ, mỗi khối dẫn sang báo cáo con có số chi tiết. Ai không vào được báo cáo con thì khối hiện đủ dòng ngay tại đây */
(() => {
  const TOP = 5;
  const choGoi = h => h == null ? '–' : h < .1 ? 'Vài phút' : h < 1 ? `${Math.round(h * 60)} phút` : h < 48 ? `${fmt.so(h)} giờ` : `${fmt.so(Math.round(h / 24))} ngày`;
  const pt = (a, b) => b ? Math.round(a / b * 100) : null;

  /* Theo ngày; quá 62 ngày thì gộp theo tuần, từ thứ Hai */
  const gop = ds => {
    if (ds.length <= 62) return { kieu: 'ngày', cot: ds.map(x => ({ tu: x.ngay, den: x.ngay, tien: x.doanh_thu, moi: x.data_moi })) };
    const cot = [];
    ds.forEach((x, i) => {
      if (!i || new Date(x.ngay + 'T00:00').getDay() === 1) cot.push({ tu: x.ngay, den: x.ngay, tien: 0, moi: 0 });
      const c = cot.at(-1); c.den = x.ngay; c.tien += x.doanh_thu; c.moi += x.data_moi;
    });
    return { kieu: 'tuần', cot };
  };

  const khoi = (ten, href, than, them = '') => html`<section class="khoi"><div class="khoi-dau">${BD.tieu(ten, href ? { than: html`<a href="${href}">${ten}${icon('phai')}</a>` } : {})}${them}</div>${than}</section>`;
  const rong = chu => html`<p class="mo">${chu}</p>`;
  /* Có báo cáo con để xem đủ thì chỉ hiện vài dòng đầu, không thì phần còn lại mở ra tại chỗ */
  const dsNgang = (ds, { top = TOP, ...opt }, href) => {
    const max = opt.max ?? Math.max(0, ...ds.map(d => d.so));
    const ve1 = ds.some(d => d.dd) ? ngangAnh : BD.ngang;
    return html`${ve1(ds.slice(0, top), { ...opt, max })}${ds.length > top && !href ? html`<details class="bc-tong-quan-them"><summary>Xem thêm ${dem(ds.length - top)}</summary>${ve1(ds.slice(top), { ...opt, max })}</details>` : ''}`;
  };
  /* Như BD.ngang nhưng đứng đầu dòng là ảnh nhân viên hoặc ảnh sản phẩm: {dd, ten, so, phu, href} */
  const ngangAnh = (ds, { dang = 'so', max }) => html`<ul class="ngang">${ds.map(d => html`<li><span class="co-dd">${d.dd}<span class="cat" title="${d.ten}">${d.href ? html`<a href="${d.href}">${d.ten}</a>` : d.ten}</span></span><span class="thanh" aria-hidden="true"><i style="width:${BD.phan(d.so, max).toFixed(1)}%"></i></span><b class="so">${BD.chu(dang, d.so)}<small>${d.phu}</small></b></li>`)}</ul>`;
  const dongSo = ds => html`<dl class="bc-tong-quan-dong">${ds.filter(Boolean).map(([ten, so, phu, giai]) => html`<div title="${giai || ''}"><dt>${ten}</dt><dd><b class="so">${so}</b>${phu ? html`<small class="so">${phu}</small>` : ''}</dd></div>`)}</dl>`;

  App.baoCao('tong-quan', {
    ten: 'Tổng quan', quyen: 'bc_tong_quan',
    async ve(than, st) {
      const d = await api.get('/api/bao_cao', { tu: st.tu, den: st.den, owner: st.owner, so_sanh: 1 }), a = d.tong, b = d.truoc.tong;
      const den = (muc, them = {}) => App.co('bc_' + muc.replace('-', '_')) ? '#bao-cao?' + new URLSearchParams(Object.entries({ muc, ky: st.ky, ...(st.ky === 'chon' ? { tu: st.tu, den: st.den } : {}), owner: st.owner, ...them }).filter(([, v]) => v)) : '';
      const ngay = d.theo_ngay, g = gop(ngay);
      /* Đường nhỏ, gộp cùng nhịp với biểu đồ; chia = ra tỷ lệ */
      const nho = (ds, chia) => {
        const cong = m => { const kq = []; ngay.forEach((x, i) => { if (g.cot.some(c => c.tu === x.ngay)) kq.push(0); kq[kq.length - 1] += m[i]; }); return kq; }, t = cong(ds), c = chia && cong(chia);
        return t.length > 1 ? BD.tia(c ? t.map((v, i) => c[i] ? v / c[i] : 0) : t, { cao: 24 }) : '';
      }, moi = ngay.map(x => x.data_moi);

      const so = html`<div class="dai-so bc-tong-quan-so">${[
        { ten: 'Doanh thu', so: BD.tienThe(a.doanh_thu), doi: doiKy(a.doanh_thu, b.doanh_thu), tia: nho(ngay.map(x => x.doanh_thu)), chinh: true, href: den('doanh-so'), giai: `${fmt.tien(a.doanh_thu)}. Đơn tạo trong kỳ, đã trừ giảm giá, gồm phí giao. Không tính đơn hủy, đơn hoàn và đơn cũ nhập từ tệp. Kỳ trước ${fmt.tien(b.doanh_thu)}` },
        { ten: 'Đơn hàng', so: fmt.so(a.so_don), doi: doiKy(a.so_don, b.so_don), phu: a.so_don ? `TB ${BD.tienGon(a.tb_don)}` : '', tia: nho(d.tia.so_don), href: den('doanh-so'), giai: `Đơn tạo trong kỳ, trừ đơn hủy, đơn hoàn. TB: trung bình mỗi đơn, ${fmt.tien(a.tb_don)}. Kỳ trước ${fmt.so(b.so_don)} đơn` },
        { ten: 'Khách mới', so: fmt.so(a.data_moi), doi: doiKy(a.data_moi, b.data_moi), phu: a.data_moi ? `${fmt.so(a.da_noi_chuyen)} đã nói chuyện` : '', tia: nho(moi), href: den('khach-hang'), giai: `Khách được thêm trong kỳ. Kỳ trước ${fmt.so(b.data_moi)}` },
        { ten: 'Tỷ lệ chốt', so: fmt.pt(a.chot, a.data_moi), doi: a.data_moi ? doiKy(pt(a.chot, a.data_moi), pt(b.chot, b.data_moi), { diem: true }) : '', phu: a.data_moi ? `${fmt.so(a.chot)}/${fmt.so(a.data_moi)} khách mới` : '', tia: nho(d.tia.chot, moi), href: den('hieu-qua'), giai: 'Khách mới trong kỳ có ít nhất một đơn không hủy, không hoàn, chia cho tổng khách mới. Khách kỳ trước có nhiều thời gian để chốt hơn nên thường cao hơn' },
      ].map(oSo)}</div>`;

      const tenSP = App.tenGonDs(d.san_pham.map(x => x.ten)), coGi = a.data_moi || a.so_don || a.hoan_huy || a.hoan_trong_ky;
      const tien = khoi('Tiền của kỳ', '', html`${a.doanh_thu ? BD.ty([{ ten: 'Đã thu', so: a.da_nhan_tien, mau: BD.MAU[2] }, { ten: 'Đã giao, chưa thu', so: a.giao_chua_thu, mau: BD.MAU[1] }, { ten: 'Chưa giao, chưa thu', so: a.doanh_thu - a.da_nhan_tien - a.giao_chua_thu, mau: BD.XAM }], { dang: BD.tienThe }) : rong('Chưa có doanh thu')}
        ${dongSo([
          ['Đã giao', BD.tienThe(a.da_giao), a.doanh_thu ? `${fmt.pt(a.da_giao, a.doanh_thu)} doanh thu` : '', `${fmt.tien(a.da_giao)}. Phần doanh thu trong kỳ mà khách đã nhận hàng. Kỳ trước tính tới cùng thời điểm như hôm nay`],
          App.meta.don_ngoai && a.giao_chua_thu ? ['Đã giao, chưa thu', BD.tienThe(a.giao_chua_thu), 'gồm đơn cũ', `${fmt.tien(a.giao_chua_thu)}. Gồm cả đơn có từ trước khi nối ${App.meta.don_ngoai.ten}, vì nơi đó không ghi lúc nào tiền về. Ô Chưa thu ở màn Đơn hàng không tính các đơn cũ này nên thấp hơn`] : null,
          ['Khách mua lại', BD.tienThe(a.doanh_thu_mua_lai), doiKy(a.doanh_thu_mua_lai, b.doanh_thu_mua_lai), `${fmt.tien(a.doanh_thu_mua_lai)}. Doanh thu trong kỳ từ lần mua thứ hai trở đi của mỗi khách. Đơn lên cùng ngày mua đầu thì chưa tính`],
          ['Hoàn, hủy về trong kỳ', `${fmt.so(a.hoan_trong_ky)} đơn`, a.hoan_trong_ky || b.hoan_trong_ky ? html`${a.tien_hoan ? BD.tienGon(a.tien_hoan) + ' ' : ''}${doiKy(a.hoan_trong_ky, b.hoan_trong_ky, { nguoc: true })}` : '', `Đơn bị hủy hoặc hoàn về trong kỳ, kể cả đơn đã lên từ kỳ trước, trị giá ${fmt.tien(a.tien_hoan)}. Riêng các đơn lên trong kỳ, tới lúc này ${fmt.so(a.hoan_huy)} đơn đã hủy, hoàn`],
        ])}`);

      const [sale, ql] = tachQL(d.theo_sale, ['doanh_thu', 'so_don']), nv = App.co('xem_het') && !st.owner ? sale.filter(x => x.id && (x.doanh_thu || x.data_moi || x.viec_qua_han || x.lien_he)) : [], dNV = den('nhan-su'), dHQ = den('hieu-qua'), dKH = den('khach-hang');
      const nguonKhach = kieu => {
        const cd = kieu === 'chien_dich', ds = (cd ? d.theo_chien_dich : d.theo_nguon).filter(x => x.data_moi || x.doanh_thu).sort((x, y) => y.doanh_thu - x.doanh_thu || y.data_moi - x.data_moi);
        /* Dải chia đủ mọi nguồn; dòng chữ kể năm nguồn đứng đầu, phần gộp trong dải màu xám */
        const gon1 = App.tenGonDs(ds.map(y => y.name)), mau = i => Tam.MAU[i < TOP ? i : 7], dong = (m, k = 0) => dongSo(m.map((x, i) => [html`${Hinh.cham(mau(i + k))}<span class="cat">${cd ? App.oTen(x.name, gon1(x.name)) : App.oNguon(x.name, { ds: ds.map(y => y.name) })}</span>`, BD.tienGon(x.doanh_thu), `${fmt.so(x.data_moi)} khách, chốt ${fmt.pt(x.chot, x.data_moi)}`]));
        return ds.length ? html`${ds.some(x => x.doanh_thu > 0) ? Hinh.dai(ds.map((x, i) => ({ ten: x.name, so: x.doanh_thu, mau: mau(i) }))) : ''}<div class="bc-tong-quan-nguon">${dong(ds.slice(0, TOP))}${ds.length > TOP && !dHQ ? html`<details class="bc-tong-quan-them"><summary>Xem thêm ${dem(ds.length - TOP)}</summary>${dong(ds.slice(TOP), TOP)}</details>` : ''}</div>` : rong('Chưa có số liệu');
      };
      /* Ba người đầu đứng bục, còn lại là thanh so với người đứng đầu */
      const phuNV = x => html`chốt ${fmt.pt(x.chot, x.data_moi)}${x.viec_qua_han ? html`<span class="qua-han">${fmt.so(x.viec_qua_han)} quá hạn</span>` : ''}`, xep = [...nv].sort((x, y) => y.doanh_thu - x.doanh_thu), buc = Hinh.buc(xep.map(x => ({ ten: x.name, dd: ddNV(x.id), so: x.doanh_thu, chu: BD.tienGon(x.doanh_thu), phu: phuNV(x), href: den('nhan-su', { owner: x.id }) }))), sau = buc ? xep.slice(xep.slice(0, 3).filter(x => x.doanh_thu > 0).length) : xep;
      const cum = coGi || nv.length || a.viec_qua_han ? [
        nv.length ? khoi('Nhân viên', dNV, html`${buc}${sau.length ? dsNgang(sau.map(x => ({ dd: ddNV(x.id), ten: x.name, so: x.doanh_thu, phu: html`chốt ${fmt.pt(x.chot, x.data_moi)}${x.viec_qua_han ? html`, <span class="qua-han">${fmt.so(x.viec_qua_han)} quá hạn</span>` : ''}`, href: den('nhan-su', { owner: x.id }) })), { dang: BD.tienGon, max: xep[0].doanh_thu, top: buc ? 2 : TOP }, dNV) : ''}${ghiQL(ql)}${ghiChuaRo(d.theo_sale)}`) : '',
        khoi('Phễu khách mới', dHQ, a.data_moi ? Hinh.pheu(d.pheu.map(x => ({ ten: x.name, so: x.so }))) : rong('Kỳ này chưa có khách mới')),
        khoi('Nguồn khách', dHQ, html`<div data-nguon>${nguonKhach('nguon')}</div>`, html`<div class="tab" role="group" aria-label="Xem theo"><button type="button" data-nhom="nguon" aria-pressed="true">Nguồn</button><button type="button" data-nhom="chien_dich" aria-pressed="false">Chiến dịch</button></div>`),
        khoi('Lý do chưa mua', dKH, d.ly_do.length ? dsNgang(d.ly_do.map(x => ({ ten: x.name, so: x.so, mau: 'var(--m2)' })), {}, dKH) : rong('Chưa ghi lý do nào cho khách mới trong kỳ')),
        khoi('Sản phẩm bán ra', den('san-pham'), d.san_pham.some(x => x.so) ? html`<div class="tm-hang bc-tong-quan-mon ${d.san_pham.length > 4 ? '' : 'mot'}">${[...d.san_pham].sort((x, y) => y.so - x.so).map((x, i) => html`<div>${anhSP(x.ma)}<span><b class="cat">${App.oTen(x.ten, tenSP(x.ten))}</b><small class="so">${fmt.so(x.so)} ${App.meta.du_an.don_vi}</small></span><em class="so ${i < 3 ? 'dau' : ''}">${i + 1}</em></div>`)}</div>` : rong('Kỳ này chưa có đơn')),
        khoi('Gọi và chăm khách', den('hoi-thoai'), (() => {
          const t = k => d.theo_sale.reduce((s, x) => s + x[k], 0);
          const o = (pt_, chu, ghi, mau, giai) => html`<div title="${giai}">${Tam.vong({ pt: pt_, so: pt_ == null ? '–' : pt_ + '%', chu, mau })}<small class="so">${ghi}</small></div>`;
          const vong = [t('cuoc_goi') && o(pt(t('nghe_may'), t('cuoc_goi')), 'nghe máy', `${fmt.so(t('cuoc_goi'))} cuộc gọi`, '#1f8f7a', 'Cuộc gọi đã ghi trong kỳ, không tính tin nhắn'), a.khach_da_mua && o(pt(a.khach_mua_lai, a.khach_da_mua), 'mua lại', `${fmt.so(a.khach_mua_lai)}/${fmt.so(a.khach_da_mua)} khách từng mua`, '#7d68c4', 'Khách đã nhận hàng từ 2 lần mua trên tổng khách đã nhận hàng, nhiều đơn lên cùng ngày là một lần mua, từ trước tới nay, gồm cả sổ đơn cũ, không theo kỳ đang chọn')].filter(Boolean);
          return html`${vong.length ? html`<div class="bc-tong-quan-vong">${vong}</div>` : ''}${dongSo([
            ...(t('cuoc_goi') ? [] : [['Cuộc gọi', '0', '', 'Cuộc gọi đã ghi trong kỳ, không tính tin nhắn']]),
            ['Phản hồi khách mới', choGoi(a.gio_phan_hoi), '', 'Từ lúc có khách tới lần gọi, nhắn đầu tiên. Một nửa số khách được liên hệ nhanh hơn mức này. Tính cả giờ nghỉ, không tính khách chưa liên hệ'],
            ['Việc quá hạn', html`<span class="${a.viec_qua_han ? 'qua-han' : ''}">${fmt.so(a.viec_qua_han)}</span>`, '', 'Tính đến hôm nay, không theo kỳ đang chọn'],
          ])}`;
        })()),
      ].filter(Boolean) : [];

      /* Đọc nhanh: vì sao doanh thu đổi, khách kẹt nhiều nhất ở bước nào, việc đang tồn. Chỉ ghép từ các số đã có ở dưới */
      const roi = d.pheu.slice(0, -1).map((x, i) => i ? { ten: x.name, truoc: d.pheu[i - 1].name, mat: d.pheu[i - 1].so - x.so, tu: d.pheu[i - 1].so } : { mat: 0 }).reduce((m, x) => x.mat > m.mat ? x : m), tre = nv.filter(x => x.viec_qua_han).sort((x, y) => y.viec_qua_han - x.viec_qua_han)[0];
      const ket = BD.ket([BD.viSao(a, b, den('doanh-so')),
        a.data_moi >= 20 && roi.mat ? { muc: 'tin', chu: `Khách kẹt nhiều nhất ở bước ${roi.truoc}`, phu: `${fmt.so(roi.mat)} trong ${fmt.so(roi.tu)} khách chưa tới bước ${roi.ten}, ${fmt.pt(roi.mat, roi.tu)}`, href: dHQ } : null,
        a.viec_qua_han ? { muc: 'y', chu: `${fmt.so(a.viec_qua_han)} việc quá hạn cần làm`, phu: tre ? `Nhiều nhất: ${tre.name}, ${fmt.so(tre.viec_qua_han)} việc` : 'Tính tới hôm nay', href: App.duocVao('viec') ? '#viec?muc=qua_han' : dNV } : null]);
      st.soVoi([d.truoc.tu, d.truoc.den]);

      const coBieuDo = coGi && ngay.length > 1;
      ve(than, html`${coGi ? '' : st.rong('khách mới hay đơn nào')}${so}${ket}${coGi ? html`<div class="o-luoi bc-tong-quan-tren">${coBieuDo ? html`<section class="khoi r8"><div class="khoi-dau">${BD.tieu(`Theo ${g.kieu}`)}<div class="tab" role="group" aria-label="Biểu đồ"><button type="button" data-loat="tien">Doanh thu</button><button type="button" data-loat="moi">Khách mới</button></div></div><div data-bd></div><div data-bang></div></section>` : ''}<div class="${coBieuDo ? 'r4' : 'r12'}">${tien}</div></div>`
        : ''}
        <div class="bc-tong-quan-cum n${cum.length}">${cum}</div>`);

      const veBD = loat => {
        $$('[data-loat]', than).forEach(x => x.setAttribute('aria-pressed', String(x.dataset.loat === loat)));
        const l = [{ ten: loat === 'tien' ? 'Doanh thu' : 'Khách mới', so: g.cot.map(c => c[loat]) }], dang = loat === 'tien' ? 'tien' : 'so';
        BD.cot($('[data-bd]', than), { nhan: g.cot.map(c => fmt.ngayNgan(c.tu)), loat: l, dang, cao: 210, moTa: `${l[0].ten} theo ${g.kieu}` });
        ve($('[data-bang]', than), BD.bangSo({ nhan: g.cot.map(c => ky.chu(c.tu, c.den)), loat: l, dang, dau: g.kieu === 'ngày' ? 'Ngày' : 'Tuần' }));
      };
      if (coBieuDo) { veBD('tien'); on(than, 'click', '[data-loat]', x => veBD(x.dataset.loat)); }
      on(than, 'click', '[data-nhom]', x => { $$('[data-nhom]', than).forEach(y => y.setAttribute('aria-pressed', String(y === x))); ve($('[data-nguon]', than), nguonKhach(x.dataset.nhom)); });
    },
  });
})();
