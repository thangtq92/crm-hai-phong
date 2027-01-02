'use strict';
/* Bảng Vinh danh ở Trang của tôi. Năm mặt, mỗi mặt năm người; danh hiệu theo hạng: 1 Kim cương, 2 Vàng, 3 Bạc, 4 và 5 Đồng */
(() => {
  const HANG = [['kc', 'Kim cương'], ['vg', 'Vàng'], ['bc', 'Bạc'], ['dg', 'Đồng'], ['dg', 'Đồng']];
  const KY = [['tuan', 'Tuần này'], ['thang', 'Tháng này'], ['thang_truoc', 'Tháng trước']];
  const MAT = {
    sale: { ten: 'Ngôi sao doanh số', icon: 'tien', mau: 'vang', so: d => d.tien == null ? '' : App.gonTien(d.tien), phu: d => d.don == null ? '' : `${fmt.so(d.don)} đơn`, luat: 'Tổng doanh số ở mọi dự án trong kỳ', khong: 'Kỳ này chưa có đơn nào.' },
    ads: { ten: 'Quảng cáo tối ưu', icon: 'loa', mau: 'tim', so: d => `${fmt.so(d.pt)}%`, phu: d => d.moi_don == null ? 'chi trên doanh thu' : `${App.gonTien(d.moi_don)} một đơn`, luat: 'Tiền quảng cáo chia doanh thu, càng thấp càng tốt. Từ 1 triệu tiền quảng cáo và 10 đơn trở lên', khong: 'Chưa ai đủ 1 triệu tiền quảng cáo và 10 đơn trong kỳ.' },
    cong: { ten: 'Chuyên cần', icon: 'lich', mau: 'la', so: d => `${fmt.so(d.cong)} công`, phu: d => `${fmt.so(d.gio)} giờ làm`, luat: 'Không vắng, không đi muộn, không ngày nào thiếu giờ vào, giờ ra trong kỳ, xếp theo số công', khong: 'Kỳ này chưa có ai trọn vẹn không vắng, không muộn, không thiếu giờ.' },
    tra_loi: { ten: 'Phản hồi nhanh', icon: 'chat', mau: 'troi', so: d => d.phut < 1 ? 'dưới 1 phút' : `${fmt.so(d.phut)} phút`, phu: d => `${fmt.so(d.luot)} lượt trả lời`, luat: 'Thời gian khách chờ trả lời ở mức giữa, tính khách nhắn từ 8 giờ tới 22 giờ. Từ 20 lượt trở lên', khong: 'Chưa ai đủ 20 lượt trả lời khách trong kỳ.' },
    viec: { ten: 'Hiệu suất công việc', icon: 'viec', mau: 'ngoc', so: d => `${d.pt}%`, phu: d => `${fmt.so(d.dung)}/${fmt.so(d.tong)} việc`, luat: 'Tỷ lệ việc làm đúng hẹn: việc người khác giao cộng việc chăm khách ở các dự án, không tính việc tự giao, việc được giao tính theo lúc nộp. Tháng 12/2026 còn tính cả việc tự giao. Từ 10 việc tới hạn trở lên', khong: 'Chưa ai đủ 10 việc tới hạn trong kỳ.' },
  };
  /* Huy hiệu: dải ruy băng và mặt lục giác, hạng nhất có thêm viên đá */
  const huyHieu = (hang, co = '') => { const [m, t] = HANG[Math.min(hang, 5) - 1]; return html`<span class="vd-hh vd-hh-${m} ${co}" title="Danh hiệu ${t}"><svg viewBox="0 0 48 56" aria-hidden="true"><path class="r" d="M13 32l-5 20 9-4 6 6 5-18zM35 32l5 20-9-4-6 6-5-18z"/><path class="v" d="M24 2l18 10v20L24 42 6 32V12z"/><path class="t" d="M24 7l13.500 7.500v15L24 37l-13.500-7.500v-15z"/><path class="s" d="M24 7l13.500 7.500L10.500 29.500v-15z"/>${hang === 1 ? html`<path class="d" d="M17 16h14l4 5-11 11-11-11zM13 21h22M20 16l-2 5 6 11 6-11-2-5"/>` : ''}</svg>${hang === 1 ? '' : html`<b>${hang}</b>`}<span class="an-chu">Hạng ${hang}, ${t}</span></span>`; };
  const mat = (d, co) => chuDau(d.ten, co, d);
  const minh = d => d.tk === App.me.id ? 'minh' : '';
  const buc = ds => html`<div class="vd-buc">${[1, 0, 2].map(i => { const d = ds[i]; return d ? html`<div class="vd-b${i + 1} ${minh(d)}"><div class="vd-mat">${mat(d, 'lon')}${huyHieu(d.hang)}</div><b>${d.ten}</b><small>${d.phong || HANG[i][1]}</small><strong class="so">${MAT.sale.so(d) || `Hạng ${d.hang}`}</strong><i>${MAT.sale.phu(d)}</i></div>` : html`<div class="vd-b${i + 1} trong-cho"></div>`; })}</div>`;
  const dong = (k, d) => html`<li class="${minh(d)}">${huyHieu(d.hang, 'be')}${mat(d, 'be')}<span><b>${d.ten}</b><small>${d.phong}</small></span><span class="vd-so"><b class="so">${MAT[k].so(d)}</b><small class="so">${MAT[k].phu(d)}</small></span></li>`;
  /* Hạng của mình khi chưa vào năm người đầu */
  const cuaToi = (k, m) => m.toi && m.toi.hang > 5 ? html`<p class="vd-toi">Bạn đang hạng <b class="so">${m.toi.hang}</b> trên ${fmt.so(m.tong)}${MAT[k].so(m.toi) ? `, ${MAT[k].so(m.toi)}` : ''}</p>` : '';
  const the = (k, m) => html`<section class="vd-the tm-${MAT[k].mau}"><header title="${MAT[k].luat}"><i>${icon(MAT[k].icon)}</i><h3>${MAT[k].ten}</h3></header>
      ${m.ds.length ? html`${k !== 'sale' ? html`<ol>${m.ds.map(d => dong(k, d))}</ol>${cuaToi(k, m)}` : m.ds.length < 4 ? buc(m.ds) : html`<div class="vd-doi">${buc(m.ds)}<div><ol>${m.ds.slice(3).map(d => dong(k, d))}</ol>${cuaToi(k, m)}</div></div>`}` : html`<p class="mo vd-khong">${m.co === false ? 'Chưa có số cho mục này.' : `Chưa có số. ${MAT[k].khong}`}</p>`}<footer>${MAT[k].luat}</footer></section>`;

  App.vinhDanh = async el => {
    let ky_ = nho.lay('vinh-danh') || 'thang', luot = 0; if (!KY.some(x => x[0] === ky_)) ky_ = 'thang';
    ve(el, html`<div class="tto-dau"><h2>${icon('dich')}Bảng vinh danh</h2><small class="mo" data-vd-ky></small><div class="tab" role="group" aria-label="Kỳ vinh danh">${KY.map(([v, t]) => html`<button type="button" data-vd="${v}">${t}</button>`)}</div></div><div data-vd-than><p class="mo">Đang tính bảng vinh danh…</p></div>`);
    const tai = async () => {
      const n = ++luot; $$('[data-vd]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.vd === ky_)));
      try {
        const D = await api.get('/tt/api/vinh-danh', { ky: ky_ }); if (n !== luot) return;
        $('[data-vd-ky]', el).textContent = [ky.chu(D.tu, D.den), ...(D.nguon || []).map(d => `${d.ten}: nguồn ${d.nguon.chu}`)].join('. ');
        ve($('[data-vd-than]', el), html`${D.thieu ? html`<p class="tto-hong">${icon('canh')}${D.thieu} dự án chưa trả lời, xếp hạng chưa gồm phần này.</p>` : ''}<div class="vd-luoi">${Object.keys(MAT).map(k => the(k, D.mat[k]))}</div>`);
      } catch (e) { if (n === luot) ve($('[data-vd-than]', el), html`<p class="mo">Chưa lấy được bảng vinh danh. ${e.message}</p>`); }
    };
    on(el, 'click', '[data-vd]', b => { ky_ = b.dataset.vd; nho.dat('vinh-danh', ky_); tai(); });
    await tai();
  };
})();
