'use strict';
/* Báo cáo Sản phẩm. Dùng BCB trong bc-doanh-so.js */
(() => {
  const tr = n => BD.tienGon(n), motSo = n => n.toLocaleString('vi-VN', { maximumFractionDigits: 1 });
  const hoa = s => s ? s[0].toUpperCase() + s.slice(1) : '', pt = (a, b) => b ? Math.round(a / b * 100) : 0;
  const thuong = s => /^\p{Lu}\p{Ll}/u.test(s) ? s[0].toLowerCase() + s.slice(1) : s;
  let kyXem = {}; /* mở trang một sản phẩm đúng kỳ đang xem */
  const tenSP = r => html`<div class="co-dd bc-san-pham-ten">${anhSP(r.ma || '', 'be')}<span>${r.ma && App.duocVao('mot-san-pham') ? html`<a href="#mot-san-pham?${new URLSearchParams({ ma: r.ma, ...kyXem })}" title="Xem đủ số của sản phẩm này">${r.ten}</a>` : r.ten}</span></div>`;
  /* Màu vẽ trên dải theo tên màu của món; tên lạ thì màu xám */
  const MAU = { trắng: '#f1f1ee', be: '#e3d3b4', kem: '#f2e6c8', vàng: '#edc23f', cam: '#ec8a3a', hồng: '#ee8fb0', đỏ: '#cc3b3b', 'đỏ đô': '#8e2438', tím: '#8a68bd', xanh: '#3f8fd0', 'xanh than': '#24416f', 'xanh lá': '#4b9a5a', cốm: '#a9c46c', rêu: '#6d7a45', nâu: '#8a5e3f', ghi: '#9aa2ad', xám: '#9aa2ad', đen: '#2b2f36' }, mauCua = t => MAU[String(t).trim().toLowerCase()] || 'var(--xam-806)';
  const CO_AO = ['XS', 'S', 'M', 'L', 'XL', 'XXL', '2XL', 'XXXL', '3XL', '4XL'], thuCo = t => { const i = CO_AO.indexOf(String(t).toUpperCase()); return i < 0 ? 99 : i; };
  let theo = 'mon';

  App.baoCao('san-pham', {
    ten: 'Sản phẩm', quyen: 'bc_san_pham',
    async ve(than, st) {
      const d = await api.get('/api/bao_cao/san_pham', { tu: st.tu, den: st.den, owner: st.owner });
      kyXem = { ky: 'chon', tu: d.tu, den: d.den };
      const { nay, truoc } = d.tong, soNgay = d.ngay.length, coDon = nay.mon > 0, trongKy = BCB.trong('Chưa có đơn trong kỳ này.');
      const DV = App.meta.du_an.don_vi, DVH = hoa(DV), SL = DVH === 'Sản phẩm' ? 'Số lượng' : DVH, cotMa = d.sp.filter(s => s[0] !== '*'); /* '*' = các mã còn lại, chỉ có ở biểu đồ */
      const mon1 = nay.so_don ? nay.mon / nay.so_don : 0, mon0 = truoc.so_don ? truoc.mon / truoc.so_don : 0, sc = t => t.mon ? t.su_co / t.mon * 100 : null;
      const suCo = [...d.bang.filter(r => r.ma && r.su_co.so).map(r => ({ ma: r.ma, ten: r.ten, mon: r.mon, ...r.su_co })), ...(d.su_co_nhieu.so ? [{ ten: 'Nhiều sản phẩm', ...d.su_co_nhieu, mon: null }] : [])].sort((x, y) => y.so - x.so);
      const COT = {
        sp: [{ ten: 'Sản phẩm', v: tenSP, csv: r => r.ten }, { ten: SL, phai: 1, v: r => html`<b>${fmt.so(r.mon)}</b>`, csv: r => r.mon }, { ten: 'Tiền', phai: 1, v: r => tr(r.tien), csv: r => r.tien }, ...(d.nhieu_ma ? [{ ten: 'Đơn', phai: 1, an: 1, v: r => fmt.so(r.don), csv: r => r.don }] : []), { ten: 'So kỳ trước', phai: 1, v: r => doiKy(r.mon, r.truoc) || '–', csv: r => r.truoc }],
        kieu: [{ ten: 'Kiểu mua', v: r => r.ten }, { ten: 'Đơn', phai: 1, v: r => fmt.so(r.so_don) }, { ten: 'Tiền hàng mỗi đơn', phai: 1, v: r => r.so_don ? fmt.tien(Math.round(r.tien / r.so_don)) : '–' },
          { ten: `${DVH} mỗi đơn`, phai: 1, an: 1, v: r => r.so_don ? motSo(r.mon / r.so_don) : '–' }, { ten: 'So kỳ trước', phai: 1, an: 1, v: r => doiKy(r.so_don, r.truoc) || '–' }],
        toHop: [{ ten: 'Mua cùng nhau', v: r => hoa(r.ten) }, { ten: 'Đơn', v: r => r.so_don }, { ten: 'Tiền hàng', v: r => r.tien }],
        suCo: [{ ten: 'Sản phẩm', v: tenSP, csv: r => r.ten }, { ten: 'Sự cố', phai: 1, v: r => fmt.so(r.so), csv: r => r.so }, { ten: 'Nặng', phai: 1, v: r => r.nang ? html`<span class="qua-han">${r.nang}</span>` : '0', csv: r => r.nang }, { ten: 'Đang xử lý', phai: 1, an: 1, v: r => fmt.so(r.dang_mo), csv: r => r.dang_mo }, { ten: `Trên 100 ${DV}`, phai: 1, v: r => r.mon ? motSo(r.so / r.mon * 100) : '–', csv: r => r.mon ? Math.round(r.so / r.mon * 1000) / 10 : null }],
      };
      const muc = BCB.muc(soNgay), cacMuc = BCB.cacMuc(soNgay);
      const cotSP = n => cotMa.map(([k]) => pt(n.co[k] || 0, n.so_don)), soLai = [{ ten: `Đơn đầu (${fmt.so(d.dau.so_don)})`, so: cotSP(d.dau) }, { ten: `Mua lại (${fmt.so(d.lai.so_don)})`, so: cotSP(d.lai) }];
      const tenNhom = d.nhom?.ten.toLowerCase(), cachTinh = html`<details class="bang-so"><summary>Cách tính tiền</summary><p class="mo bcb-chan">Đơn có giảm giá thì số giảm chia cho từng món theo giá trị món đó trong đơn. Phí giao không tính vào sản phẩm, nên tiền hàng mỗi đơn thấp hơn TB mỗi đơn ở mục Doanh số.${nay.so_doi ? ` Có ${fmt.so(nay.so_doi)} lần đổi hàng: hàng trả về đã trừ, hàng đổi đã cộng.` : ''}</p></details>`;
      const bienThe = [['mau_sac', 'Màu nào bán nhiều'], ['size', 'Size nào bán nhiều']].filter(([k]) => d.bien_the?.[k]?.length);
      const soKhoi = 5 + bienThe.length + (d.nhom ? 1 : 0) + (d.nhieu_ma ? 1 : 0); /* lẻ thì khối cuối trải hết hàng */

      const chay = [...d.bang].sort((a, b) => b.mon - a.mon)[0], nhieu = d.kieu[0], motLoai = d.kieu[2], tbKieu = k => k.so_don ? k.tien / k.so_don : 0, gap = tbKieu(motLoai) ? tbKieu(nhieu) / tbKieu(motLoai) : 0;
      const ket = BD.ket([chay && nay.mon >= 10 ? { muc: 'tin', chu: `${chay.ten} bán chạy nhất`, phu: `${fmt.so(chay.mon)} ${DV}, ${fmt.pt(chay.mon, nay.mon)} số bán ra${BD.tangGiam(chay.mon, chay.truoc) ? ', ' + BD.tangGiam(chay.mon, chay.truoc) : ''}` } : null,
        nhieu !== motLoai && nhieu.so_don >= 5 && motLoai.so_don >= 5 && gap >= 1.2 ? { muc: 'y', chu: 'Mời khách mua thêm loại khi chốt', phu: `Đơn ${thuong(nhieu.ten)} lớn gấp ${motSo(gap)} lần đơn ${thuong(motLoai.ten)}` } : null,
        nay.su_co >= 5 && truoc.su_co && nay.su_co > truoc.su_co ? { muc: 'xau', chu: `Sự cố tăng lên ${fmt.so(nay.su_co)}`, phu: `Kỳ trước ${fmt.so(truoc.su_co)} sự cố` } : d.dung.so >= 5 ? { muc: 'y', chu: `Nhắc mua lại trước ngày thứ ${d.dung.ngay}`, phu: `Một nửa số lần mua lại diễn ra trong ${d.dung.ngay} ngày sau khi nhận hàng` } : null]);
      st.soVoi(d.truoc);
      ve(than, html`${coDon ? '' : st.rong('đơn nào')}<div class="dai-so bcb-so">
          ${oSo({ ten: `Số ${DV} đã bán`, so: fmt.so(nay.mon), icon: 'hop', chinh: true, doi: doiKy(nay.mon, truoc.mon), phu: truoc.mon ? 'kỳ trước ' + fmt.so(truoc.mon) : '', giai: `Trong các đơn không hủy, không hoàn. Kỳ trước: ${ky.chu(...d.truoc)}` })}
          ${oSo({ ten: 'Tiền hàng', so: BD.tienThe(nay.tien), doi: doiKy(nay.tien, truoc.tien), phu: nay.ship ? `phí giao ${tr(nay.ship)}` : '', giai: `${fmt.tien(nay.tien)}. Đã trừ giảm giá. Cộng phí giao thì bằng doanh thu ở mục Doanh số` })}
          ${oSo({ ten: `${DVH} mỗi đơn`, so: motSo(mon1), doi: doiKy(mon1, mon0), phu: fmt.so(nay.so_don) + ' đơn' })}
          ${oSo({ ten: d.ten_bo, so: fmt.pt(nay.bo, nay.so_don), doi: truoc.so_don && nay.so_don ? doiKy(nay.bo / nay.so_don * 100, truoc.bo / truoc.so_don * 100, { diem: true }) : '', phu: fmt.so(nay.bo) + ' đơn' })}
          ${oSo({ ten: `Sự cố trên 100 ${DV}`, so: sc(nay) == null ? '–' : motSo(sc(nay)), ...BCB.soNho(sc(nay) || 0, sc(truoc), truoc.su_co, 'sự cố', fmt.so(nay.su_co) + ' sự cố'), giai: `${fmt.so(nay.su_co)} sự cố trên ${fmt.so(nay.mon)} ${DV} đã bán trong kỳ` })}</div>
        ${ket}<div class="o-luoi">
          ${BCB.khoi(d.nhieu_ma ? '' : 'r7', soNgay > 1 ? 'Bán ra theo thời gian' : 'Bán ra trong ngày', html`<div data-chinh></div>`, { phai: coDon ? html`<div class="nhom-nut">${BCB.tab('theo', [['mon', DVH], ['tien', 'Tiền']], theo, 'Tính theo')}${cacMuc.length > 1 ? BCB.tab('gop', cacMuc, muc, 'Gộp theo') : ''}</div>` : '' })}
          ${BCB.khoi(d.nhieu_ma ? 'r6' : 'r5', 'Sản phẩm nào bán nhiều', coDon ? html`${d.nhieu_ma ? '' : BD.ty(d.bang.map(s => ({ ten: s.ten, so: s.mon })))}<div class="${d.nhieu_ma ? '' : 'bcb-cach'}" data-sp></div>${cachTinh}` : trongKy, { phu: d.nhieu_ma && coDon ? `${fmt.so(d.ma_ban)} mã có bán` : '', phai: coDon ? BCB.nutTai('sp') : '' })}
          ${BCB.khoi('r6', 'Mua bộ hay mua lẻ', nay.so_don ? html`${BD.ty(d.kieu.map(r => ({ ten: r.ten, so: r.so_don })), { dang: n => fmt.so(n) + ' đơn' })}<div class="bcb-cach">${BCB.bang(COT.kieu, d.kieu)}</div>` : trongKy)}
          ${bienThe.map(([k, ten]) => BCB.khoi('r6', ten, html`${k === 'size' ? Hinh.cot([...d.bien_the[k]].sort((a, b) => b.mon - a.mon).slice(0, 8).sort((a, b) => thuCo(a.ten) - thuCo(b.ten)).map(r => ({ ten: r.ten, so: r.mon }))) : Hinh.dai(d.bien_the[k].map(r => ({ ten: r.ten, so: r.mon, mau: mauCua(r.ten) })))}<div class="bcb-cach" data-bt="${k}"></div>`))}
          ${BCB.khoi('r6', 'Khách hay mua món gì cùng nhau', d.to_hop.length ? d.nhieu_ma ? BCB.bang([COT.toHop[0], { ten: 'Đơn', phai: 1, v: r => fmt.so(r.so_don) }, { ten: 'Tiền hàng', phai: 1, v: r => tr(r.tien) }], d.to_hop) : html`<div class="bc-san-pham-cung">${BD.ngang(d.to_hop.map(r => ({ ten: hoa(r.ten), so: r.so_don, phu: fmt.pt(r.so_don, nay.so_don) })), { dang: n => fmt.so(n) + ' đơn' })}</div>` : coDon ? BCB.trong('Chưa có đơn nào mua nhiều mã.') : trongKy, { phai: d.to_hop.length ? BCB.nutTai('toHop') : '' })}
          ${d.nhom ? BCB.khoi('r6', `${d.nhom.ten} nào mua món nào`, d.nhom.ds.length ? html`<div class="bc-san-pham-toc">${BD.nhiet({ hang: d.nhom.ds.map(t => `${t.ten} (${t.so_don} đơn)`), cot: cotMa.map(s => s[1]), so: d.nhom.ds.map(cotSP), dang: 'pt', ghi: (i, j, v) => `${d.nhom.ds[i].co[cotMa[j][0]] || 0} trên ${d.nhom.ds[i].so_don} đơn (${v}%)` })}</div>` : BCB.trong(`Chưa có đơn nào của khách đã ghi ${tenNhom}.`), { phu: '% đơn có món đó' }) : ''}
          ${BCB.khoi('r6', 'Mua lại thì lấy món gì', d.lai.so_don ? html`${BD.chuGiai(soLai)}<div class="bcb-do" data-lai></div>` : BCB.trong('Chưa có đơn mua lại trong kỳ này.'), { phu: '% đơn có món đó' })}
          ${BCB.khoi('r6', 'Bao lâu thì mua lại', d.dung.so ? html`<p class="bcb-lon" title="Tính từ ngày nhận đơn trước tới ngày đặt đơn sau. Một nửa số lần nhanh hơn mức này"><b class="so">${d.dung.ngay} ngày</b> sau khi nhận hàng, ${fmt.so(d.dung.so)} lần mua lại</p>${Hinh.cot(d.dung.khoang.map(r => ({ ten: r.ten, so: r.so })), { dang: n => n + ' lần' })}<dl class="bcb-dl bc-san-pham-dung">${d.dung.sp.map(r => html`<div title="Đơn trước có ${r.ten}: ${r.so} lần mua lại"><dt>Đơn có ${thuong(r.ten)}</dt><dd class="so">${r.ngay == null ? '–' : r.ngay + ' ngày'}</dd></div>`)}</dl>` : BCB.trong('Chưa có khách nào nhận hàng rồi mua lại trong kỳ này.'))}
          ${BCB.khoi(soKhoi % 2 ? '' : 'r6', 'Sản phẩm nào hay có sự cố', suCo.length ? html`<div data-su-co></div>` : BCB.trong('Không có sự cố nào trong kỳ này.'), { phai: suCo.length ? BCB.nutTai('suCo') : '' })}
        </div>`);
      const chia = (cho, cot, ds) => { const h = $(cho, than); if (h) App.chiaTrang(h, ds, t => BCB.bang(cot, t)); };
      chia('[data-sp]', COT.sp, d.bang); chia('[data-su-co]', COT.suCo, suCo);
      for (const [k] of bienThe) chia(`[data-bt=${k}]`, [{ ten: k === 'size' ? 'Size' : 'Màu', v: r => k === 'size' ? r.ten : html`<span class="co-dd">${Hinh.cham(mauCua(r.ten))}${r.ten}</span>` }, { ten: DVH, phai: 1, v: r => fmt.so(r.mon) }, { ten: 'Tỷ lệ', phai: 1, v: r => fmt.pt(r.mon, nay.mon) }, { ten: 'Tiền', phai: 1, v: r => tr(r.tien) }], d.bien_the[k]);

      const noi = $('[data-chinh]', than);
      const veChinh = m => {
        if (!coDon) return ve(noi, trongKy);
        const { nhan, vao } = BCB.gop(d.ngay.map(n => n[0]), m), loat = d.sp.map(([, ten], i) => ({ ten, so: BCB.cong(d.ngay.map(n => n[i + 1][theo === 'tien' ? 1 : 0]), vao, nhan.length) }));
        if (soNgay === 1) return ve(noi, BD.ngang(loat.map((l, i) => ({ ten: l.ten, so: l.so[0], mau: BD.MAU[i] || BD.XAM })), { dang: theo === 'tien' ? 'tien' : n => `${fmt.so(n)} ${DV}` }));
        const o = { nhan, loat, dang: theo === 'tien' ? 'tien' : 'so', chong: true, cao: 250, moTa: 'Bán ra từng sản phẩm' };
        ve(noi, html`${BD.chuGiai(loat)}<div class="bcb-do"></div>${BD.bangSo({ ...o, dau: 'Ngày' })}`); BD.cot($('.bcb-do', noi), o);
      };
      veChinh(muc);
      on(than, 'click', '[data-gop]', b => { BCB.mucXem = b.dataset.gop; BCB.bamTab(than, b); veChinh(BCB.mucXem); });
      on(than, 'click', '[data-theo]', b => { theo = b.dataset.theo; BCB.bamTab(than, b); veChinh(BCB.muc(soNgay)); });
      if (d.lai.so_don) BD.cot($('[data-lai]', than), { nhan: cotMa.map(s => s[1]), loat: soLai, dang: 'pt', cao: 200 });
      const cotCSV = COT.sp.map(c => c.ten === 'So kỳ trước' ? { ...c, ten: `${SL} kỳ trước` } : c);
      BCB.ganTai(than, st, { sp: ['san-pham', cotCSV, d.bang], toHop: ['to-hop-mua', COT.toHop, d.to_hop], suCo: ['su-co-theo-san-pham', COT.suCo, suCo] });
    },
  });
})();
