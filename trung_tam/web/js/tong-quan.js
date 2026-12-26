'use strict';
/* Tổng quan: mọi dự án cạnh nhau. Chỉ số dự án không nộp hiện "chưa có", không hiện 0 */
(() => {
  const SO = [['doanh_so', 'Doanh số', 'tien'], ['don_moi', 'Đơn', 'so'], ['khach_moi', 'Khách mới', 'so']];
  const CHUA = html`<span class="mo tq-chua">chưa có</span>`;
  const viet = (n, dang) => n == null ? CHUA : dang === 'tien' ? fmt.tien(n) : fmt.so(n);
  const gop = (ds, lay) => { const co = ds.map(lay).filter(v => v != null); return co.length ? co.reduce((a, b) => a + b, 0) : null; };
  const gio = s => s ? (s.slice(0, 10) === homNay() ? s.slice(11, 16) : fmt.gio(s)) : '';

  App.page('tong-quan', {
    ten: 'Tổng quan', icon: 'dong_ho',
    async render(el, q) {
      const [k, tu, den] = ky.doc(q), so = SO.find(x => x[0] === q.so) || SO[0];
      const lay = () => api.get('/tt/api/tong-quan', { tu, den });
      const di = them => App.diToi('tong-quan', Object.fromEntries(Object.entries({ ...ky.q(k, tu, den), so: q.so, ...them }).filter(([, v]) => v)));
      let d = await lay();
      const ve_ = () => {
        const ds = d.ds, motNgay = k === 'nay', trongKy = k === 'chon' ? 'Trong kỳ' : ky.DS.find(x => x[0] === k)[1], tat = ds.filter(x => x.trang_thai !== 'chay'), truocChu = `So với ${ky.chu(...d.truoc)}`;
        const tong = (khoa, ten, dang, them = {}) => {
          const co = ds.filter(x => khoa in x.ky), n = gop(co, x => x.ky[khoa]), t = gop(co, x => x.truoc[khoa]);
          return oSo({ ten, so: n == null ? 'Chưa có' : viet(n, dang), doi: n == null ? '' : doiKy(n, t), phu: co.length < ds.length && co.length ? `${co.length}/${ds.length} dự án có số` : '', giai: truocChu, ...them });
        };
        const nay = khoa => gop(ds, x => x.nay[khoa]);
        const dong = x => html`<tr><td class="dau-the"><div class="co-dd">${ttLogo(x)}<div><b>${x.ten}</b>${x.trang_thai !== 'chay' ? html`<small class="qua-han">${x.trang_thai === 'tat' ? 'Đang tắt' : 'Đang mở lại'}</small>` : x.mo_ta ? html`<small>${x.mo_ta}</small>` : ''}</div></div></td>
          ${motNgay ? '' : SO.map(([kh, ten, dg]) => html`<td class="phai-chu so" data-nhan="${ten} hôm nay" title="${x.ghi_chu[kh] || ''}">${viet(x.hom_nay[kh], dg)}</td>`)}
          ${SO.map(([kh, ten, dg], i) => html`<td class="phai-chu so ${i ? '' : 'tq-ngan'}" data-nhan="${ten}${motNgay ? '' : ' trong kỳ'}" title="${x.ghi_chu[kh] || ''}">${viet(x.ky[kh], dg)}${x.ky[kh] != null ? html` ${doiKy(x.ky[kh], x.truoc[kh])}` : ''}</td>`)}
          <td class="phai-chu so tq-ngan" data-nhan="Tổng khách">${viet(x.nay.khach_tong)}</td>
          <td class="phai-chu so ${x.nay.qua_han ? 'qua-han' : ''}" data-nhan="Việc quá hạn">${viet(x.nay.qua_han)}</td>
          <td class="goc-the">${x.vao ? html`<a class="nut be" href="/${x.ma}/">Vào</a>` : App.la('chu') ? html`<a class="nut be phu" href="#nhan-su?id=${App.me.id}" title="Bạn chưa có hồ sơ trong dự án này">Thêm tôi</a>` : ''}</td></tr>`;
        const tongDong = html`<tr class="tq-tong"><td class="dau-the"><b>Tổng</b></td>${motNgay ? '' : SO.map(([kh, ten, dg]) => html`<td class="phai-chu so" data-nhan="${ten} hôm nay">${viet(gop(ds, x => x.hom_nay[kh]), dg)}</td>`)}
          ${SO.map(([kh, ten, dg], i) => html`<td class="phai-chu so ${i ? '' : 'tq-ngan'}" data-nhan="${ten} trong kỳ">${viet(gop(ds, x => x.ky[kh]), dg)}</td>`)}
          <td class="phai-chu so tq-ngan" data-nhan="Tổng khách" title="Tổng hồ sơ: một người mua ở hai dự án được đếm hai lần">${viet(nay('khach_tong'))}</td><td class="phai-chu so" data-nhan="Việc quá hạn">${viet(nay('qua_han'))}</td><td></td></tr>`;
        const luc = ds.map(x => x.luc).filter(Boolean).sort()[0];
        ve(el, html`<div class="dau"><h1>Tổng quan</h1><span class="mo nho-chu" data-luc title="${ds.map(x => `${x.ten}: ${x.luc ? gio(x.luc) : 'chưa lấy được'}`).join('\n')}">${ds.some(x => x.dang_lay) ? 'Đang lấy số mới…' : luc ? 'Số lúc ' + gio(luc) : ''}</span></div>
          ${thanhKy(k, tu, den)}
          ${!ds.length ? html`<div class="khoi">${trong('Chưa có dự án nào để xem', App.la('chu') ? 'Mở mục Dự án để thêm dự án đầu tiên.' : 'Nhờ Chủ hệ thống cho bạn xem tổng quan của dự án.')}</div>` : html`
          ${tat.length ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>${tat.map(x => `${x.ten} ${x.trang_thai === 'tat' ? 'đang tắt' : 'đang mở lại'}, ${x.luc ? 'số dưới đây lấy lúc ' + gio(x.luc) : 'chưa lấy được số'}`).join('. ')}.</span></p>` : ''}
          <div class="dai-so">${tong('doanh_so', 'Doanh số', 'tien', { chinh: true })}${tong('don_moi', 'Đơn', 'so')}${tong('khach_moi', 'Khách mới', 'so')}
            ${oSo({ ten: 'Tổng khách', so: viet(nay('khach_tong')), giai: 'Tổng hồ sơ: một người mua ở hai dự án được đếm hai lần' })}${oSo({ ten: 'Việc quá hạn', so: html`<span class="${nay('qua_han') ? 'qua-han' : ''}">${viet(nay('qua_han'))}</span>` })}</div>
          ${k !== 'thang' && ds.some(x => x.luc) && SO.every(([kh]) => !gop(ds, x => x.ky[kh])) ? html`<p class="nhac tt-duoi tq-trong"><span>${motNgay ? 'Hôm nay' : 'Khoảng ngày này'} chưa có đơn và khách mới.</span><button type="button" class="nut be" data-thang>Xem Tháng này</button></p>` : ''}
          <div class="bang the tq-bang ${motNgay ? 'mot-ky' : ''}"><table><thead><tr><th rowspan="2">Dự án</th>${motNgay ? '' : html`<th colspan="3" class="tq-nhom">Hôm nay</th>`}<th colspan="3" class="tq-nhom tq-ngan">${trongKy}</th><th rowspan="2" class="phai-chu tq-ngan">Tổng khách</th><th rowspan="2" class="phai-chu">Quá hạn</th><th rowspan="2"></th></tr>
            <tr>${motNgay ? '' : SO.map(x => html`<th class="phai-chu">${x[1]}</th>`)}${SO.map((x, i) => html`<th class="phai-chu ${i ? '' : 'tq-ngan'}">${x[1]}</th>`)}</tr></thead><tbody>${ds.map(dong)}${ds.length > 1 ? tongDong : ''}</tbody></table></div>
          ${d.ngay.length < 2 ? '' : html`<section class="khoi tq-ngay"><div class="khoi-dau"><h2>Từng ngày</h2><div class="tab" role="group" aria-label="Chỉ số">${SO.map(([v, t]) => html`<button type="button" data-so="${v}" aria-pressed="${v === so[0]}">${t}</button>`)}</div></div>
            <div data-hinh></div><div data-bang class="bang"></div></section>`}`}`);
        if (!ds.length || d.ngay.length < 2) return; // một ngày thì các thẻ số đã đủ
        /* Màu đi theo dự án (thứ tự cố định), không theo hạng */
        const co = ds.map((x, i) => ({ x, mau: BD.MAU[i] || BD.XAM })).filter(({ x }) => x.ngay[so[0]]), nhan = d.ngay.map(fmt.ngayNgan);
        const loat = co.slice(0, 5).map(({ x, mau }) => ({ ten: x.ten, so: x.ngay[so[0]], mau }));
        if (co.length > 5) loat.push({ ten: 'Khác', mau: BD.XAM, so: d.ngay.map((_, i) => co.slice(5).reduce((a, { x }) => a + x.ngay[so[0]][i], 0)) });
        if (!co.length) return ve($('[data-hinh]', el), trong('Chưa dự án nào nộp số này'));
        ve($('[data-hinh]', el), html`${loat.length > 1 ? BD.chuGiai(loat) : ''}<div data-bd></div>`);
        BD.cot($('[data-bd]', el), { nhan, loat, dang: so[2], chong: true, cao: 240, moTa: so[1] + ' từng ngày' });
        const thieu = ds.filter(x => !x.ngay[so[0]]), hang = d.ngay.map((n, i) => ({ n, so: ds.map(x => x.ngay[so[0]]?.[i] ?? null) })).reverse();
        const o_ = v => html`<td class="phai-chu so ${v ? '' : 'mo'}">${viet(v, so[2])}</td>`, cong = a => a.reduce((t, v) => t + (v || 0), 0);
        App.chiaTrang($('[data-bang]', el), hang, ds1 => html`<table><thead><tr><th>Ngày</th>${ds.length > 1 ? html`<th class="phai-chu">Tổng</th>` : ''}${ds.map(x => html`<th class="phai-chu">${x.ten}</th>`)}</tr></thead>
          <tbody><tr class="tq-tong"><td><b>Cả kỳ</b></td>${ds.length > 1 ? o_(cong(ds.map(x => x.ky[so[0]]))) : ''}${ds.map(x => o_(x.ky[so[0]] ?? null))}</tr>
          ${ds1.map(h => html`<tr><td class="so">${fmt.ngay(h.n)}</td>${ds.length > 1 ? o_(cong(h.so)) : ''}${h.so.map(o_)}</tr>`)}</tbody></table>`);
        if (thieu.length) $('[data-bang]', el).insertAdjacentHTML('beforebegin', html`<p class="mo nho-chu tt-duoi">Tổng chưa gồm ${thieu.map(x => x.ten).join(', ')}, dự án này chưa nộp số.</p>`.s);
      };
      ve_();
      ganKy(el, r => di(ky.q(r.ky, r.tu, r.den)));
      on(el, 'click', '[data-thang]', () => di(ky.q('thang')));
      on(el, 'click', '[data-so]', b => di({ so: b.dataset.so }));
      /* Số tươi về sau thì tự vẽ lại; để màn mở cả ngày thì 2 phút lấy một lần */
      let lan = 0;
      const theo = async () => {
        if (lan && !el.isConnected) return;
        const cho = d.ds.some(x => x.dang_lay) && lan++ < 15 ? 2000 : (lan = 1, 120000);
        setTimeout(async () => {
          if (!el.isConnected) return;
          if (!document.hidden) {
            const moi = await lay().catch(() => null), dau = x => JSON.stringify(x.ds.map(y => [y.luc, y.trang_thai, y.dang_lay]));
            if (moi && el.isConnected && dau(moi) !== dau(d)) { d = moi; ve_(); }
          }
          lan = Math.max(lan, 1); theo();
        }, cho);
      };
      theo();
    },
  });
})();
