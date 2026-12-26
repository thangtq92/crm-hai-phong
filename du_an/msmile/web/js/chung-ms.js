'use strict';
/* Msmile: hằng số, hình và khối vẽ dùng chung cho các màn riêng. Nạp đầu tiên */
const MS = {
  nhom_mua: { moi: 'Mới mua', can_cham: 'Cần chăm', nguoi: 'Nguội', ngu_dong: 'Ngủ đông' },
  hang_khach: ['VIP', 'Thân thiết', 'Quen', 'Mới'],
  mau_sac: ['Xanh', 'Xanh than', 'Đen', 'Đỏ', 'Hồng', 'Cam', 'Nâu', 'Ghi', 'Tím', 'Vàng', 'Cốm', 'Trắng', 'Be'],
  size: ['S', 'M', 'L', 'XL', '2XL', '3XL'],
  ly_do_doi: ['Không vừa size', 'Không ưng màu, mẫu', 'Hàng lỗi', 'Giao sai hàng', 'Đổi ý'],
  /* Mảnh html tính lúc vẽ, vì lúc nạp tệp chưa biết ai đang đăng nhập */
  muon: fn => Object.defineProperty(new An(''), 's', { get: () => _v(fn()) }),
  /* Chỉ người có quyền nạp mới thấy nút; người khác được nhắc nhờ quản lý */
  nutNap: (chu = 'Nạp dữ liệu cũ', lop = 'nut chinh') => App.co('ms_nap') ? html`<a class="${lop}" href="#nap-so-lieu">${chu}</a>` : html`<span class="mo">Nhờ quản lý nạp số</span>`,
  /* Ghi bộ lọc vào đường dẫn mà không vẽ lại màn. Chỉ gọi khi người dùng bấm, không gọi trong lúc render */
  sach: q => Object.fromEntries(Object.entries(q).filter(([, v]) => v !== '' && v != null)),
  ghiQ(man, q) { const p = new URLSearchParams(MS.sach(q)).toString(); history.replaceState(null, '', '#' + man + (p ? '?' + p : '')); },
  /* Ảnh nhỏ đứng trước mã hàng */
  /* Ảnh của một mã hàng: ảnh trong danh mục, chưa có thì ảnh lấy từ quảng cáo (anh_qc trong trả lời của máy chủ, nhớ lại bằng MS.nhoAnh) */
  _anhQc: {}, nhoAnh: d => { Object.assign(MS._anhQc, d?.anh_qc); return d; },
  anh: (ma, co = 'be') => { const a = MS._anhQc[ma]; return anhSP(a && !App.meta.san_pham.find(x => x.ma === ma)?.anh?.length ? { ma, anh: [a] } : ma || '', co); },
  oMa: (ma, chu = ma, co = 'be') => ma ? html`<span class="ms-ma">${MS.anh(ma, co)}<span>${chu}</span></span>` : '–',
  oNguoi: (hinh, chu) => html`<span class="ms-ma">${hinh}<span>${chu}</span></span>`,
  /* Nút trong ô trống: xem một ngày cụ thể hoặc cả tháng. Gắn bằng MS.ganXem(el, doi), doi nhận {ky, tu, den} như ganKy */
  nutXem: ngay => html`<span class="nhom-nut ms-xem">${ngay ? html`<button type="button" class="nut chinh" data-xem="${ngay}">Xem ngày ${fmt.ngay(ngay)}</button>` : ''}<button type="button" class="nut" data-xem="thang">Xem tháng này</button></span>`,
  ganXem: (el, doi) => on(el, 'click', '[data-xem]', b => { const v = b.dataset.xem; if (v === 'thang') { const [tu, den] = ky.khoang(v); return doi({ ky: v, tu, den }); } doi({ ky: v === homNay() ? 'nay' : v === congNgay(homNay(), -1) ? 'qua' : 'chon', tu: v, den: v }); }),
  /* Màn chấm điểm không lọc theo ngày: nói rõ đang tính trên những ngày nào */
  moc(ngayDu, them = '') {
    if (!ngayDu) return '';
    const [n, t, d] = ngayDu.split('-').map(Number), dau = new Date(n, t - 1 - (d < 15 ? 1 : 0), 15), tuKy = `${dau.getFullYear()}-${String(dau.getMonth() + 1).padStart(2, '0')}-15`;
    return html`<p class="ms-moc">${icon('lich')}<span>Tính theo <b>3 ngày đủ số</b>: ${ky.chu(congNgay(ngayDu, -2), ngayDu)}. Độ đều, xu hướng: 7 ngày. Cả kỳ: từ ${fmt.ngay(tuKy)}. Một ngày chưa đủ để kết luận nên màn này không lọc theo ngày.${them}</span></p>`;
  },
};
Object.assign(_i, {
  ao: 'M8 4L3 7l2 4 2-1v10h10V10l2 1 2-4-5-3a4 4 0 0 1-8 0', sao: 'M12 4l2.4 5 5.6.7-4.1 3.8 1.1 5.5-5-2.8L7 19l1.1-5.5L4 9.7 9.6 9z',
  cup: 'M8 4h8v6a4 4 0 0 1-8 0zM8 6H4v1a4 4 0 0 0 4 4M16 6h4v1a4 4 0 0 1-4 4M12 14v4M8 20h8', loa: 'M4 10v4h3l8 4V6l-8 4zM18 9a4 4 0 0 1 0 6',
  hoan: 'M9 7L4 12l5 5M4 12h11a5 5 0 0 1 5 5v1', nhip: 'M3 12h4l3-7 4 14 3-7h4',
});
(() => {
  const phan = (a, b) => b > 0 ? Math.max(0, Math.min(100, a / b * 100)) : 0;
  const vach = (a, max) => html`<span class="bc-vach" aria-hidden="true"><i style="width:${phan(a, max).toFixed(1)}%"></i></span>`;

  /* Vạch chia tròn số cho trục tiền */
  function truc(max) {
    const tho = max / 4, mu = 10 ** Math.floor(Math.log10(tho)), buoc = [1, 2, 5, 10].find(k => k * mu >= tho) * mu;
    const vs = []; for (let i = 0; i <= Math.ceil(max / buoc - 1e-9); i++) vs.push(i * buoc);
    return vs;
  }
  const tienGon = (n, max) => {
    const [chia, dv] = max >= 1e9 ? [1e9, ' tỷ'] : max >= 1e6 ? [1e6, ' tr'] : max >= 1e4 ? [1e3, 'k'] : [1, 'đ'];
    return n ? (n / chia).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + dv : '0';
  };

  App.bieuDo = { phan, vach, truc, tienGon, kyChu: ky.chu };
})();
