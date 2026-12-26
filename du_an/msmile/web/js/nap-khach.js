'use strict';
/* Msmile: hộp nạp khách và đơn cũ từ Excel, mở từ màn Nạp dữ liệu cũ */
(() => {
  /* ---------- Nạp khách và đơn cũ: chọn tệp, xem trước số lượng, nạp, đối chiếu ---------- */
  const TEN_NAP = { khach: 'Khách đã mua', tiem_nang: 'Khách tiềm năng', vip: 'Khách chỉ có ở tab VIP', don: 'Đơn cũ', dong_hang: 'Món hàng trong đơn', ghi_chu: 'Lời tư vấn cũ', khach_dien_them: 'Khách đã có, điền thêm ô trống', ma_hang: 'Mã hàng mới, chờ duyệt giá' };
  const soChu = v => typeof v === 'number' ? fmt.so(v) : v ?? '–';

  App.napKhachCu = () => {
    let tep = null, ban = false, dangNap = false, daNap = false;
    const d = App.modal({ tieuDe: 'Nạp khách và đơn cũ', rong: 'rong nhap', than: '' });
    const than = $('.than', d), chan = document.createElement('footer');
    $('form', d).append(chan);
    d.thuDong = async () => { if (dangNap) App.toast('Đang nạp, chờ xong rồi đóng', 'loi'); else d.dong(); };
    d.addEventListener('close', () => { if (daNap) App.lamMoi(); });
    const bangSo = (tieu, ds) => ds.length ? html`<section><h3>${tieu}</h3><div class="bang nap-cu-so"><table><tbody>${ds.map(([t, n]) => html`<tr><td>${t}</td><td class="phai-chu so"><b>${soChu(n)}</b></td></tr>`)}</tbody></table></div></section>` : '';
    const theoTen = x => Object.entries(x || {}).map(([k, n]) => [TEN_NAP[k] || k, n]);

    const nhacNap = ds => ds?.length ? html`<div class="nhac vang">${icon('canh')}<div>${ds.map(c => html`<p>${c}</p>`)}</div></div>` : '';
    /* Máy chủ chỉ gửi 200 đơn đầu */
    const bangBo = ds => ds?.length ? html`<details class="nap-cu-bo"><summary>Xem ${ds.length >= 200 ? '200 đơn đầu' : `${fmt.so(ds.length)} đơn`} trong tệp không nạp</summary><div class="bang nap-ls"><table><thead><tr><th>Dòng</th><th>Mã đơn</th><th>Trạng thái</th><th class="phai-chu">Tiền</th><th>Lý do</th></tr></thead>
      <tbody>${ds.map(b => html`<tr><td class="so mo">${b.dong}</td><td>${b.ma_don}</td><td>${b.trang_thai}</td><td class="phai-chu so">${fmt.tien(b.tien)}</td><td>${b.ly_do}</td></tr>`)}</tbody></table></div></details>` : '';

    const buocChon = (loi = '') => {
      tep = null;
      ve(than, html`<label class="nap-tha"><input type="file" accept=".xlsx" class="bc-an">${icon('len')}<b>Kéo tệp vào đây hoặc bấm để chọn</b><span class="mo">Tệp khach-hang-da-lam-sach.xlsx, tối đa 12 MB</span></label>
        <div class="nhac do" role="alert" ${loi ? '' : 'hidden'}>${icon('canh')}<span>${loi}</span></div>
        <p class="mo">Tệp cần có các tab: Khách hàng CRM, Đơn hàng, Khách tiềm năng, Khách chỉ có ở tab VIP. Khách nạp vào chưa tự sinh việc gọi, bạn giao cho sale sau.</p>`);
      ve(chan, html`<button type="button" class="nut" data-dong>Hủy</button>`);
      $('input', than).focus();
    };

    const doc = async f => {
      if (!f || ban) return;
      if (!/\.xlsx$/i.test(f.name)) return buocChon('Chỉ nhận tệp .xlsx.');
      if (f.size > 12e6) return buocChon('Tệp lớn hơn 12 MB.');
      ban = true; tep = f;
      ve(than, html`<p class="nap-cho" role="status">Đang đọc ${f.name}. Tệp lớn có thể mất vài phút...</p>`); ve(chan, '');
      try { const kq = await api.upload('/api/nap_khach/xem', f); if (d.isConnected) buocXem(kq); }
      catch (e) { if (d.isConnected) buocChon(e.message); }
      finally { ban = false; }
    };

    const buocXem = kq => {
      ve(than, html`<div class="nhap-dau"><p><b>${tep.name}</b></p><button type="button" class="nut be phu" data-lai>Chọn tệp khác</button></div>
        ${nhacNap(kq.canh_bao)}
        <div class="nap-cu-hai">${bangSo('Số dòng trong tệp', Object.entries(kq.tab || {}))}${bangSo('Dự kiến nạp', theoTen(kq.du_kien))}</div>${bangBo(kq.don_bo_qua)}
        <p class="mo">Khách và đơn đã có trong phần mềm không bị nhân đôi, chỉ điền thêm ô còn trống.</p>`);
      ve(chan, html`<span class="nhap-loi" role="alert"></span><button type="button" class="nut" data-dong>Hủy</button><button type="button" class="nut chinh" data-nap>Nạp vào phần mềm</button>`);
      $('[data-nap]', chan).focus();
    };

    const buocXong = kq => {
      const dc = kq.doi_chieu || [], lech = dc.filter(x => !x.khop).length;
      ve(than, html`${!dc.length ? html`<div class="nhac vang">${icon('canh')}<span>Đã nạp xong nhưng chưa có số để đối chiếu.</span></div>`
          : lech ? html`<div class="nhac vang" role="status">${icon('canh')}<span><b>Đã nạp xong, có ${fmt.so(lech)} mục lệch</b> trong ${fmt.so(dc.length)} mục. Lý do ghi ở từng dòng.</span></div>`
            : html`<div class="nhac" role="status">${icon('xong')}<span><b>Đã nạp xong, khớp cả ${fmt.so(dc.length)} mục.</b></span></div>`}
        ${dc.length ? html`<section><h3>Đối chiếu tệp với phần mềm</h3><div class="bang nap-cu-so"><table><thead><tr><th>Mục</th><th class="phai-chu">Trong tệp</th><th class="phai-chu">Trong phần mềm</th><th>Kết quả</th><th>Lý do lệch</th></tr></thead>
          <tbody>${dc.map(x => html`<tr><td>${x.ten}</td><td class="phai-chu so">${soChu(x.tep)}</td><td class="phai-chu so">${soChu(x.crm)}</td><td><span class="tt ${x.khop ? 'tot' : 'xau'}">${x.khop ? 'Khớp' : 'Lệch'}</span></td><td class="nap-cu-ghi">${x.khop ? '' : x.ghi || 'Chưa rõ, cần kiểm lại'}</td></tr>`)}</tbody></table></div></section>` : ''}
        <div class="nap-cu-hai">${bangSo('Đã thêm', theoTen(kq.them))}${bangSo('Bỏ qua', Object.entries(kq.bo_qua || {}))}</div>${bangBo(kq.don_bo_qua)}${nhacNap(kq.canh_bao)}
        <p class="mo">Việc tiếp theo: kiểm và duyệt giá ở phần Sản phẩm trong Cài đặt, rồi giao khách cho sale ở trang Khách hàng.</p>`);
      ve(chan, html`<button type="button" class="nut" data-dong>Đóng</button><button type="button" class="nut chinh" data-sang-ma>Mở Cài đặt</button>`);
      $('[data-sang-ma]', chan).focus();
    };

    on(d, 'click', '[data-lai]', () => { if (!ban) buocChon(); });
    on(d, 'change', 'input[type=file]', i => doc(i.files[0]));
    on(d, 'click', '[data-sang-ma]', () => { daNap = false; d.dong(); App.diToi('cai-dat'); });
    on(d, 'click', '[data-nap]', async b => {
      if (ban) return;
      ban = dangNap = true; b.disabled = true; b.textContent = 'Đang nạp...';
      $('.nhap-loi', chan).textContent = ''; $('[data-lai]', than).disabled = true;
      try { const kq = await api.upload('/api/nap_khach/luu', tep); daNap = true; buocXong(kq); }
      catch (e) { $('.nhap-loi', chan).textContent = e.message; b.disabled = false; b.textContent = 'Nạp lại'; $('[data-lai]', than).disabled = false; }
      finally { ban = dangNap = false; }
    });
    /* Thả lệch ra ngoài ô vẫn nhận, tránh trình duyệt mở tệp đè lên phần mềm */
    d.addEventListener('dragover', e => { e.preventDefault(); $('.nap-tha', d)?.classList.add('dang'); });
    d.addEventListener('dragleave', e => { if (!d.contains(e.relatedTarget)) $('.nap-tha', d)?.classList.remove('dang'); });
    d.addEventListener('drop', e => { e.preventDefault(); if (!tep) doc(e.dataTransfer.files[0]); });
    buocChon();
  };
})();
