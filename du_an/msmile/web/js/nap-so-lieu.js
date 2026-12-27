'use strict';
/* Nạp dữ liệu cũ: dán link Google Sheet (App.oSheet ở lõi), hoặc thả tệp Excel. Số mới thay số cũ của đúng các ngày có trong tệp */
(() => {
  const TOI_DA = 12e6;
  const BANG = { ads: 'Quảng cáo', ds: 'Doanh số', vd: 'Vận đơn' }, HINH = { ads: 'loa', ds: 'tien', vd: 'xe' };
  const ten = t => BANG[t] || t;
  const ngayChu = (tu, den) => tu ? tu === den || !den ? fmt.ngay(tu) : `${fmt.ngay(tu)} – ${fmt.ngay(den)}` : '–';
  /* canh_bao có thể là mảng hoặc chuỗi JSON đọc thẳng từ bảng */
  const dsChu = v => { if (Array.isArray(v)) return v; try { const a = JSON.parse(v || '[]'); return Array.isArray(a) ? a : []; } catch { return v ? [v] : []; } };
  const moi = v => (v && typeof v === 'object' ? v.den || v.ngay : v) || '';

  const ketQua = (tep, bang) => {
    const co = bang.filter(b => b.so > 0), canh = bang.reduce((n, b) => n + dsChu(b.canh_bao).length, 0);
    return html`<div class="nhac ${co.length ? canh ? 'vang' : 'nap-ok' : 'do'}" role="status">${icon(co.length && !canh ? 'xong' : 'canh')}<span><b>${co.length ? `Đã nạp ${co.length} bảng` : 'Chưa nạp được bảng nào'}</b> từ ${tep}.${canh ? ` Có ${fmt.so(canh)} điều cần xem lại bên dưới.` : ''}</span></div>
      ${bang.length ? html`<div class="bang nap-kq"><table><thead><tr><th>Bảng</th><th class="phai-chu">Số dòng</th><th>Từ ngày đến ngày</th><th>Cần xem lại</th></tr></thead><tbody>${bang.map(b => { const c = dsChu(b.canh_bao); return html`<tr><td><b>${ten(b.ten)}</b></td><td class="phai-chu so">${fmt.so(b.so)}</td><td class="so">${ngayChu(b.tu, b.den)}</td><td>${c.length ? html`<ul class="nap-canh">${c.map(x => html`<li>${x}</li>`)}</ul>` : html`<span class="nap-on">Ổn</span>`}</td></tr>`; })}</tbody></table></div>` : ''}
      ${co.length ? html`<div class="nhom-nut"><a class="nut chinh" href="#phan-tich">Xem Phân tích Ads</a><a class="nut" href="#dao-ads">Xem Tăng, tắt, lên camp</a><button type="button" class="nut phu" data-lai>Nạp tệp khác</button></div>` : html`<button type="button" class="nut" data-lai>Chọn tệp khác</button>`}`;
  };

  const lichSu = d => {
    const m = d.moi_nhat || {}, ds = d.ds || [];
    return html`${Tam.nhom({ nhan: 'Số mới nhất đang có', ds: Object.entries(BANG).map(([k, t]) => { const n = moi(m[k]), cu = n ? soNgay(n, homNay()) : null; return { ten: t, so: n ? fmt.ngay(n) : 'Chưa có', phu: n ? cu <= 0 ? 'Có số hôm nay' : cu === 1 ? 'Đến hôm qua' : `Cũ ${fmt.so(cu)} ngày` : 'Cần nạp', icon: HINH[k], mau: !n ? 'xam' : cu <= 1 ? 'la' : cu <= 7 ? 'vang' : 'do' }; }) })}
      <h2>Lịch sử nạp</h2>${ds.length ? html`<div class="bang nap-ls" tabindex="0" role="region" aria-label="Lịch sử nạp"><table><thead><tr><th>Lúc</th><th>Bảng</th><th class="phai-chu">Số dòng</th><th>Từ ngày đến ngày</th><th>Tệp</th><th>Người nạp</th><th>Cần xem lại</th></tr></thead>
      <tbody>${ds.map(x => { const c = dsChu(x.canh_bao); return html`<tr><td class="so">${fmt.gio(x.luc)}</td><td>${ten(x.bang)}</td><td class="phai-chu so">${fmt.so(x.so)}</td><td class="so">${ngayChu(x.tu, x.den)}</td><td class="nap-tep" title="${x.tep}">${x.tep || '–'}</td><td>${x.user_name || (x.user_id ? App.tenNV(x.user_id) : '–')}</td><td>${c.length ? html`<details><summary>${fmt.so(c.length)} điều</summary><ul class="nap-canh">${c.map(y => html`<li>${y}</li>`)}</ul></details>` : html`<span class="mo">Không</span>`}</td></tr>`; })}</tbody></table></div>` : html`<p class="mo">Chưa nạp lần nào.</p>`}`;
  };

  App.page('nap-so-lieu', {
    ten: 'Nạp dữ liệu cũ', icon: 'len', nhom: 'Kết nối và cài đặt', quyen: ['ms_nap'],
    async render(el) {
      const [d, s] = await Promise.all([api.get('/api/nap_ads'), api.get('/api/nhap_sheet', { loai: 'du_an' })]);
      let dang = false;
      ve(el, html`<div class="dau"><div><h1>Nạp dữ liệu cũ</h1><p>Dán link Google Sheet cũ, CRM tự lấy số mới về. Đơn mới tạo thẳng trong CRM.</p></div></div>
        <section class="khoi" data-sheet></section>
        <details class="nap-tay"><summary>Không dùng Sheet? Nạp bằng tệp Excel</summary>
          ${App.co('xem_het') ? html`<section class="khoi nap-noi"><div><h2>Khách và đơn cũ</h2><p class="mo">Tệp khach-hang-da-lam-sach.xlsx. Nạp lại không bị nhân đôi.</p></div><button type="button" class="nut" data-nap-khach>${icon('len')}Nạp khách và đơn</button></section>` : ''}
          <section class="khoi"><h2>Quảng cáo, doanh số, vận đơn</h2><p class="mo">Tệp có tab Data Ads MSmile, Data Doanh số và tab vận đơn. Ngày có trong tệp được thay bằng số mới, vận đơn cập nhật theo mã.</p><div class="nap-vung" aria-live="polite"></div></section></details>
        <section class="khoi" data-ls>${lichSu(d)}</section>`);
      const vung = $('.nap-vung', el), oSheet = $('[data-sheet]', el);
      App.oSheet(oSheet, { loai: 'du_an', tt: s, goi: 'CRM tự nhận các tab Quảng cáo, Doanh số, Vận đơn, Khách hàng và Đơn hàng cũ.', xong: async () => { try { ve($('[data-ls]', el), lichSu(await api.get('/api/nap_ads'))); } catch { /* lần mở màn sau sẽ có */ } } });
      on(el, 'click', '[data-nap-khach]', () => App.napKhachCu());
      const oTha = (loi = '') => ve(vung, html`<label class="nap-tha"><input type="file" accept=".xlsx" class="bc-an" aria-label="Chọn tệp Excel">${icon('len')}<b>Kéo tệp vào đây hoặc bấm để chọn</b><span class="mo">Tệp .xlsx, tối đa 12 MB</span></label>${loi ? html`<div class="nhac do" role="alert">${icon('canh')}<span>${loi}</span></div>` : ''}`);
      const nap = async f => {
        if (!f || dang) return;
        if (!/\.xlsx$/i.test(f.name)) return oTha('Tệp này không phải .xlsx. Trong Google Sheet, chọn Tệp, Tải xuống, Microsoft Excel (.xlsx).');
        if (f.size > TOI_DA) return oTha('Tệp lớn hơn 12 MB. Bớt các tab không dùng rồi tải lại.');
        dang = true;
        ve(vung, html`<p class="nap-cho" role="status"><b>Đang nạp ${f.name}</b><span class="mo">Tệp lớn có thể mất một, hai phút. Đừng đóng màn này.</span></p>`);
        try {
          const kq = await api.upload('/api/nap_ads', f);
          ve(vung, ketQua(f.name, kq.bang || []));
          try { ve($('[data-ls]', el), lichSu(await api.get('/api/nap_ads'))); } catch { App.toast('Đã nạp xong nhưng chưa tải lại được lịch sử', 'loi'); }
        } catch (e) { oTha(e.message); }
        finally { dang = false; }
      };
      oTha();
      on(vung, 'change', 'input[type=file]', i => nap(i.files[0]));
      on(vung, 'click', '[data-lai]', () => { oTha(); $('input', vung).focus(); });
      /* Thả lệch ra ngoài ô vẫn nhận, tránh trình duyệt mở tệp đè lên phần mềm */
      const sang = b => $('.nap-tha', el)?.classList.toggle('dang', b);
      el.addEventListener('dragover', e => { e.preventDefault(); sang(true); });
      el.addEventListener('dragleave', e => { if (!el.contains(e.relatedTarget)) sang(false); });
      el.addEventListener('drop', e => { e.preventDefault(); sang(false); $('.nap-tay', el).open = true; nap(e.dataTransfer.files[0]); });
    },
  });
})();
