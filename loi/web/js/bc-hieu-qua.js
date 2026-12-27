'use strict';
/* Báo cáo Hiệu quả. Dùng các mảnh trong App.bcKhach (bc-khach-hang.js) */
(() => {
  const THU = ['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];
  const DU_CUOC = 50; /* đủ số cuộc này mới nói khung giờ nào dễ hơn */
  const IT_CUOC = 10; /* khung giờ dưới số cuộc này thì không tô màu */
  const lau = h => h == null ? '–' : h < 1 ? `${Math.max(1, Math.round(h * 60))} phút` : h < 48 ? `${h.toLocaleString('vi-VN', { maximumFractionDigits: h < 10 ? 1 : 0 })} giờ` : `${(h / 24).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} ngày`;

  App.baoCao('hieu-qua', {
    ten: 'Hiệu quả', quyen: 'bc_hieu_qua',
    async ve(than, st) {
      const K = App.bcKhach, d = await api.get('/api/bao_cao/hieu_qua', { tu: st.tu, den: st.den, owner: st.owner });
      K.itMau = d.it_mau;
      const { nay, cu } = d, { it, IT } = K;

      /* Phễu: thanh = phần còn lại so với khách mới; nhãn giữa hai bước = tỷ lệ rơi */
      const buoc = (t, i) => {
        const n = nay.pheu[i], truoc = nay.pheu[i - 1], roi = i ? truoc - n : 0, mo = roi > 0 && App.co('khach');
        const chu = html`${fmt.so(roi)} khách chưa đi tiếp${it(truoc) ? '' : html` <b>(${fmt.pt(roi, truoc)})</b>`}`;
        return html`${roi > 0 ? html`<li class="roi">${mo ? html`<button type="button" data-ds="pheu" data-khoa="${i}" data-ten="${d.pheu[i - 1]}, chưa tới bước ${t}" title="Xem khách chưa tới bước ${t}">${chu}${icon('phai')}</button>` : html`<span>${chu}</span>`}</li>` : ''}
          <li class="buoc"><span class="ten">${t}</span><span class="thanh" aria-hidden="true"><i style="width:${BD.phan(n, nay.moi).toFixed(1)}%;--x:${Math.round(i / Math.max(1, d.pheu.length - 1) * 100)}%"></i></span><b class="so">${fmt.so(n)}</b><span class="so mo">${it(nay.moi) ? '' : fmt.pt(n, nay.moi)}</span></li>`;
      };
      const phan = (ds, tong) => ds.map(x => ({ ...x, phu: it(tong) ? '' : fmt.pt(x.so, tong) }));
      const ghiChu = chu => html`<p class="mo bc-khach-hang-con">${chu}</p>`;

      /* Giờ dễ gọi được */
      const o = Object.fromEntries(d.gio.map(([t, g, n, c]) => [t + '-' + g, [n, c]])), gio = [...new Set(d.gio.map(x => x[1]))].sort((a, b) => a - b), thu = [1, 2, 3, 4, 5, 6, 0].filter(t => d.gio.some(x => x[0] === t));
      const khung = g => `${g}–${g + 2}h`, 
        /* Câu kết luận gộp cả tuần theo khung giờ, vì từng ô có quá ít cuộc để nói chắc */
        nhat = gio.map(g => d.gio.filter(x => x[1] === g).reduce((t, x) => [g, t[1] + x[2], t[2] + x[3]], [g, 0, 0])).filter(x => x[1] >= DU_CUOC).sort((a, b) => b[2] / b[1] - a[2] / a[1]);

      const tongHen = d.hen.reduce((t, h) => ({ dung: t.dung + h.dung, tre: t.tre + h.tre, bo: t.bo + h.viec - h.dung - h.tre }), { dung: 0, tre: 0, bo: 0 });
      const moc = d.moc.filter(m => m.khoa != null || m.khach);

      /* Đọc nhanh: bước rơi nhiều nhất (không kể sau khi chốt, vì đơn còn đang giao), khách mới chưa gọi, giờ nên gọi */
      const cuoiPheu = d.pheu.findIndex(t => /chốt/i.test(t)), roi = nay.pheu.map((n, i) => i && i <= (cuoiPheu < 0 ? 99 : cuoiPheu) ? { i, mat: nay.pheu[i - 1] - n } : { i, mat: 0 }).reduce((m, x) => x.mat > m.mat ? x : m), chuaGoi = d.goi_dau.find(x => x.ten === 'Chưa gọi')?.so || 0, xemKhach = App.co('khach');
      const ket = BD.ket([roi.mat && !it(nay.pheu[roi.i - 1]) ? { muc: 'xau', chu: `Khách kẹt nhiều nhất ở bước ${d.pheu[roi.i - 1]}`, phu: `${fmt.so(roi.mat)} khách chưa tới bước ${d.pheu[roi.i]}, ${fmt.pt(roi.mat, nay.pheu[roi.i - 1])}`, nut: xemKhach ? { ds: 'pheu', khoa: roi.i, ten: `${d.pheu[roi.i - 1]}, chưa tới bước ${d.pheu[roi.i]}` } : null } : null,
        chuaGoi ? { muc: 'y', chu: `${fmt.so(chuaGoi)} khách mới chưa ai gọi`, phu: `Một nửa khách mới được gọi trong ${lau(nay.gio_goi)}, kỳ trước ${lau(cu.gio_goi)}` } : null,
        nhat.length > 1 ? { muc: 'tin', chu: `Gọi lúc ${khung(nhat[0][0])} dễ gặp khách nhất`, phu: `${fmt.pt(nhat[0][2], nhat[0][1])} cuộc có người nghe, thấp nhất là ${khung(nhat.at(-1)[0])}, ${fmt.pt(nhat.at(-1)[2], nhat.at(-1)[1])}` } : null]);
      st.soVoi(d.truoc);
      ve(than, html`${nay.moi || nay.cuoc || nay.viec ? '' : st.rong('khách mới hay cuộc gọi nào')}
        <div class="dai-so bc-khach-hang-so">
          ${oSo({ ten: 'Tỷ lệ chốt', so: K.oTyLe(nay.chot, nay.moi), ...K.phu(K.doiTyLe(nay, cu, 'chot', 'moi'), `${fmt.so(nay.chot)}/${fmt.so(nay.moi)} khách`, nay.moi), chinh: true, giai: 'Khách mới trong kỳ đã có đơn, không tính đơn hủy, hoàn. Khách kỳ trước có nhiều thời gian hơn để mua.' })}
          ${oSo({ ten: 'Đến cuộc gọi đầu', so: lau(nay.gio_goi), ...K.phu(it(cu.da_goi) ? '' : doiKy(nay.gio_goi, cu.gio_goi, { nguoc: true }), `kỳ trước ${lau(cu.gio_goi)}`, nay.da_goi), giai: 'Một nửa số khách mới được gọi hoặc nhắn trong khoảng này kể từ lúc nhận khách' })}
          ${oSo({ ten: 'Đến đơn đầu', so: lau(nay.gio_don), ...K.phu(it(cu.don_dau) ? '' : doiKy(nay.gio_don, cu.gio_don, { nguoc: true }), `kỳ trước ${lau(cu.gio_don)}`, nay.don_dau), giai: 'Một nửa số đơn đầu trong kỳ chốt được trong khoảng này kể từ lúc nhận khách' })}
          ${oSo({ ten: 'Gọi được', so: K.oTyLe(nay.nghe, nay.cuoc), ...K.phu(K.doiTyLe(nay, cu, 'nghe', 'cuoc'), `${fmt.so(nay.cuoc)} cuộc`, nay.cuoc), giai: 'Cuộc gọi có người nghe máy' })}
          ${oSo({ ten: 'Làm đúng hẹn', so: K.oTyLe(nay.dung, nay.viec), ...K.phu(K.doiTyLe(nay, cu, 'dung', 'viec'), `${fmt.so(nay.viec)} việc`, nay.viec), giai: 'Việc tới hạn trong kỳ được làm đúng ngày hoặc sớm hơn' })}
        </div>
        ${ket}<div class="o-luoi bc-hieu-qua">
          <section class="khoi r7"><div class="khoi-dau">${BD.tieu('Từ khách mới đến mua lại')}<small>Khách nhận trong kỳ</small></div>${nay.moi ? html`<ol class="bc-hieu-qua-pheu">${d.pheu.map(buoc)}</ol>` : K.rong('Chưa có khách mới trong kỳ này')}</section>
          <section class="khoi r5" data-chot></section>
          <section class="khoi r6">${BD.tieu('Giờ gọi dễ được')}${d.gio.length ? html`<p class="bc-hieu-qua-nhat">${nhat.length > 1 ? html`Dễ nhất: <b>${khung(nhat[0][0])}</b>, ${fmt.pt(nhat[0][2], nhat[0][1])} trong ${fmt.so(nhat[0][1])} cuộc có người nghe` : 'Ít dữ liệu, chưa nói được giờ nào dễ gọi hơn'}</p>
            ${K.nhiet({ hang: thu.map(t => THU[t]), cot: gio.map(khung), o: thu.map(t => gio.map(g => { const x = o[t + '-' + g]; return x ? { v: x[0] < IT_CUOC ? null : x[1] / x[0] * 100, chu: x[0] < IT_CUOC ? `${x[1]}/${x[0]}` : fmt.pt(x[1], x[0]), ghi: `${THU[t]}, ${khung(g)}: ${x[1]} trong ${x[0]} cuộc có người nghe${x[0] < IT_CUOC ? ', ' + IT : ''}` } : null; })) })}
            ${ghiChu('Tỷ lệ cuộc có người nghe. Ô xám dạng 2/5 là ít dữ liệu')}` : K.rong('Chưa có cuộc gọi trong kỳ này')}</section>
          <section class="khoi r6" data-toc-do></section>
          <section class="khoi r6"><div class="khoi-dau">${BD.tieu('Kết quả cuộc gọi')}<small>${fmt.so(nay.cuoc)} cuộc</small></div>${d.ket_qua.length ? Hinh.chia(phan(d.ket_qua, nay.cuoc)) : K.rong('Chưa có cuộc gọi trong kỳ này')}</section>
          <section class="khoi r6"><div class="khoi-dau">${BD.tieu('Làm đúng hẹn')}<small>${fmt.so(nay.viec)} việc tới hạn</small></div>${nay.viec ? html`${K.ty([{ ten: 'Đúng hẹn', so: tongHen.dung, mau: 'var(--m3)' }, { ten: 'Làm trễ', so: tongHen.tre, mau: 'var(--m2)' }, { ten: 'Chưa làm hoặc bỏ', so: tongHen.bo, mau: 'var(--m0)' }])}
            <div class="bc-hieu-qua-hen">${K.thanh(d.hen.filter(h => h.viec).map(h => it(h.viec) ? { ten: h.ten, so: 0, chu: `${h.dung}/${h.viec}`, phu: IT, nhat: true } : { ten: h.ten, so: h.dung / h.viec * 100, chu: fmt.pt(h.dung, h.viec), phu: `${fmt.so(h.dung)}/${fmt.so(h.viec)}`, mau: 'var(--m3)' }), { max: 100 })}</div>` : K.rong('Chưa có việc tới hạn trong kỳ này')}</section>
          <section class="khoi"><div class="khoi-dau">${BD.tieu('Từng mốc chăm sau bán')}<small>Theo ngày chăm trong kỳ</small></div>${moc.some(m => m.khach) ? html`<div class="bang bc-hieu-qua-moc"><table><thead><tr><th>Mốc</th><th class="phai-chu">Đã chăm</th><th class="phai-chu">Nói chuyện được</th><th class="phai-chu">Mua lại</th><th class="phai-chu" title="Chỉ tính đơn đã giao thành công">Doanh thu</th></tr></thead><tbody>${moc.map(m => { const [a, b] = m.name.split(': '); return html`<tr>
              <td><b>${a}</b>${b ? html`<small>${b}</small>` : ''}</td><td class="phai-chu so" data-nhan="Đã chăm">${fmt.so(m.khach)}</td>
              <td class="phai-chu so" data-nhan="Nói chuyện được">${K.oTyLe(m.noi, m.khach)}${it(m.khach) && m.khach ? html`<small>${IT}</small>` : ''}</td>
              <td class="phai-chu so" data-nhan="Mua lại">${fmt.so(m.chot)}${it(m.khach) ? '' : html`<small>${fmt.pt(m.chot, m.khach)}</small>`}</td><td class="phai-chu so" data-nhan="Doanh thu">${m.doanh_thu ? fmt.tien(m.doanh_thu) : '–'}</td></tr>`; })}</tbody></table></div>` : K.rong('Chưa chăm khách cũ nào trong kỳ này')}</section>
        </div>`);

      const chot = loai => () => d.chot[loai].length ? K.thanhChot(d.chot[loai], loai) : K.rong('Chưa có khách mới trong kỳ này');
      K.khoiTab($('[data-chot]', than), 'Tỷ lệ chốt', [['nguon', 'Nguồn', chot('nguon')], ...(App.meta.du_an.nhom_khach ? [['nhom_khach', App.meta.du_an.nhom_khach.ten || 'Nhóm khách', chot('nhom_khach')]] : [])]);
      const donDau = (ds, chu) => () => nay.don_dau ? html`${Hinh.cot(phan(ds, nay.don_dau))}${ghiChu(chu)}` : K.rong('Chưa có đơn đầu trong kỳ này');
      K.khoiTab($('[data-toc-do]', than), 'Nhanh hay chậm', [
        ['goi', 'Cuộc gọi đầu', () => nay.moi ? html`${Hinh.cot(phan(d.goi_dau, nay.moi).map(x => x.ten === 'Chưa gọi' ? { ...x, mau: 'var(--do)' } : x))}${ghiChu(`Từ lúc nhận khách, ${fmt.so(nay.moi)} khách mới`)}` : K.rong('Chưa có khách mới trong kỳ này')],
        ['don', 'Đơn đầu', donDau(d.don_dau, `Từ lúc nhận khách, ${fmt.so(nay.don_dau)} đơn đầu`)],
        ['cham', 'Số lần chạm', donDau(d.cham, `Số lần gọi, nhắn tới khi chốt, ${fmt.so(nay.don_dau)} đơn đầu`)]]);
      K.ganDs(than, st, { nguon: 'Khách mới từ ', nhom_khach: 'Khách mới: ' });
    },
  });
})();
