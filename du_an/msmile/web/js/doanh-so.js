'use strict';
/* Doanh số hàng ngày: số của ngày hoặc khoảng đang chọn, so với giai đoạn liền trước, và bảng từng ngày */
(() => {
  const { vach } = App.bieuDo;
  const roas = v => v == null ? '–' : v.toLocaleString('vi-VN', { maximumFractionDigits: 2 });
  const so = (a, b, ten) => { if (!b) return ''; const p = Math.round((a / b - 1) * 100); return html`<small class="${p < 0 ? 'ds-giam' : 'ds-tang'}">${p < 0 ? 'Giảm' : 'Tăng'} ${Math.abs(p)}% so với ${ten}</small>`; };
  const NHOM = { sale: ['Theo sale', 'Sale', t => MS.oNguoi(chuDau(t, 'be', App.meta.users.find(u => u.name === t)), t)], page: ['Theo Page', 'Page', t => t], ma: ['Theo mã', 'Mã', t => t === 'Chưa rõ' ? t : MS.oMa(t)] };
  const bangNhom = (k, ds) => html`<div class="ds-cuon"><table class="bc-bang"><thead><tr><th>${NHOM[k][1]}</th><th class="phai-chu">Đơn</th><th class="phai-chu">Bộ</th><th class="phai-chu">Doanh số</th></tr></thead>
    <tbody>${ds.map(r => html`<tr><td>${NHOM[k][2](r.ten)}</td><td class="phai-chu so">${fmt.so(r.don)}</td><td class="phai-chu so">${fmt.so(r.bo)}</td><td class="phai-chu so"><b>${fmt.tien(r.dt)}</b></td></tr>`)}</tbody></table></div>`;
  const oSoNgay = r => html`<td class="phai-chu so">${fmt.so(r.don)}</td><td class="phai-chu so">${fmt.so(r.bo)}</td><td class="phai-chu so"><b>${fmt.tien(r.dt)}</b></td>`;
  const oSoSau = r => html`<td class="phai-chu so">${fmt.tien(r.dt_qc)}</td><td class="phai-chu so">${fmt.tien(r.dt_khac)}</td><td class="phai-chu so">${fmt.tien(r.dt_doi)}</td><td class="phai-chu so">${fmt.tien(r.chi)}</td><td class="phai-chu so">${roas(r.roas)}</td>`;

  App.page('doanh-so', {
    ten: 'Doanh số hàng ngày', icon: 'tien', nhom: 'Số liệu', quyen: ['ms_doanh_so'],
    async render(el, q) {
      if (q.ngay && !q.ky) q = { ky: 'chon', tu: q.ngay, den: q.ngay }; /* đường dẫn kiểu cũ */
      const [k, tu, den] = ky.doc(q), d = await api.get('/api/doanh_so/ngay', { tu, den });
      const di = r => App.diToi('doanh-so', MS.sach(ky.q(r.ky, r.tu, r.den)));
      ganKy(el, di); MS.ganXem(el, di);
      const dau = html`<div class="dau"><h1>Doanh số hàng ngày</h1></div>${thanhKy(k, tu, den)}`;
      if (!d.co_du_lieu) return ve(el, html`${dau}<section class="khoi">${trong('Chưa có số doanh số', 'Tạo đơn trong CRM, hoặc nạp dữ liệu cũ là có.', MS.nutNap())}</section>`);
      const c = d.chon, t = d.truoc, mot = tu === den, max = Math.max(...d.theo_ngay.map(r => r.dt), 1), tenTruoc = mot ? 'hôm trước' : `${fmt.so(soNgay(tu, den) + 1)} ngày liền trước`;
      const the = (ten, so1, phu) => html`<div class="khoi ds-the"><span>${ten}</span><strong>${so1}</strong>${phu}</div>`;
      const sanh = (a, b, f) => d.du ? so(a, b, tenTruoc) : html`<small>${mot ? 'Cả ngày hôm trước' : tenTruoc[0].toUpperCase() + tenTruoc.slice(1)}: ${f(b)}</small>`;
      const nguon = d.tu_crm ? 'Lấy từ đơn trong CRM, gồm đơn POS Cake' : `Đến ${fmt.ngay(d.cu_den)} lấy từ bảng Doanh số cũ${d.nap_luc ? `, nạp lúc ${fmt.gio(d.nap_luc)}` : ''}${den > d.cu_den ? '; ngày sau đó lấy từ đơn trong CRM' : ''}`;
      const coDon = c.don || c.dt, thieuChi = den > d.chi_den && c.chi === 0;
      ve(el, html`${dau}<p class="mo ds-nguon">${nguon}.</p>
        ${!coDon ? html`<section class="khoi ds-trong">${trong(k === 'nay' ? 'Hôm nay chưa có đơn chốt nào' : 'Khoảng này chưa có đơn chốt nào', `Ngày gần nhất có đơn là ${fmt.ngay(d.moi_nhat)}.`, MS.nutXem(d.moi_nhat <= homNay() ? d.moi_nhat : ''))}</section>`
          : !d.du ? html`<p class="nhac vang ds-nhac">${icon('canh')}<span>${den > d.cu_den ? 'Hôm nay chưa hết ngày, số còn tăng.' : 'Ngày cuối chưa đủ số, chỉ gồm đơn có trong Sheet lúc nạp.'}</span></p>` : ''}
        ${coDon || c.chi ? html`<div class="ds-hang">
          ${the('Doanh số', fmt.tien(c.dt), html`${sanh(c.dt, t.dt, fmt.tien)}${d.tb7 ? html`<small>Trung bình 7 ngày trước: ${fmt.tien(d.tb7.dt)}</small>` : html`<small>Trung bình mỗi ngày: ${fmt.tien(Math.round(c.dt / (soNgay(tu, den) + 1)))}</small>`}`)}
          ${the('Đơn chốt', fmt.so(c.don), html`${sanh(c.don, t.don, fmt.so)}<small>${fmt.so(c.bo)} bộ, trung bình ${c.don ? fmt.tien(Math.round(c.dt / c.don)) : '–'} mỗi đơn</small>`)}
          ${the('Từ quảng cáo', fmt.tien(c.dt_qc), html`<small>Khách cũ, tự nhiên: ${fmt.tien(c.dt_khac)}</small>${c.dt_doi ? html`<small>Thu thêm khi đổi hàng: ${fmt.tien(c.dt_doi)}</small>` : ''}`)}
          ${the('Chi ads', thieuChi ? '–' : fmt.tien(c.chi), html`<small>${d.chi_den && den > d.chi_den ? `Số chi mới có tới ${fmt.ngay(d.chi_den)}` : `ROAS ${roas(c.roas)}`}</small>`)}
        </div>
        <div class="ds-ba">${Object.entries(NHOM).map(([n, [tieu]]) => html`<section class="khoi"><h2>${tieu}</h2><div data-nhom="${n}"></div></section>`)}</div>` : ''}
        <section class="khoi"><h2>Từng ngày${mot ? ` trong ${d.ky.ten}` : ''} <small class="mo">${ky.chu(mot ? d.ky.tu : tu, mot ? d.ky.den : den)}</small></h2><div data-ngay-ds></div></section>`);
      for (const n of Object.keys(NHOM)) { const host = $(`[data-nhom="${n}"]`, el); if (host) { const ds = d['theo_' + n]; if (ds.length) App.chiaTrang(host, ds, x => bangNhom(n, x)); else ve(host, html`<p class="mo">Chưa có đơn chốt.</p>`); } }
      App.chiaTrang($('[data-ngay-ds]', el), d.theo_ngay, ds => html`<div class="ds-cuon"><table class="bc-bang ds-ngay"><thead><tr><th>Ngày</th><th class="phai-chu">Đơn</th><th class="phai-chu">Bộ</th><th class="phai-chu">Doanh số</th><th><span class="bc-an">Độ lớn</span></th><th class="phai-chu">Từ quảng cáo</th><th class="phai-chu">Khách cũ, tự nhiên</th><th class="phai-chu">Đổi hàng</th><th class="phai-chu">Chi ads</th><th class="phai-chu">ROAS</th></tr></thead>
          <tbody><tr class="ds-tong"><td><b>${mot ? 'Cả kỳ' : 'Cả khoảng'}</b></td>${oSoNgay(d.tong)}<td></td>${oSoSau(d.tong)}</tr>
          ${ds.map(r => html`<tr class="${mot && r.ngay === tu ? 'ds-dang' : ''}"><td><button type="button" class="ds-nut" data-xem="${r.ngay}">${thuNgay(r.ngay)}</button></td>${oSoNgay(r)}<td class="ds-vach">${vach(r.dt, max)}</td>${oSoSau(r)}</tr>`)}</tbody></table></div>`);
    },
  });
})();
