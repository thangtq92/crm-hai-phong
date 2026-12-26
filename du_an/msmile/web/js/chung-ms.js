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
};
Object.assign(_i, {
  sao: 'M12 4l2.4 5 5.6.7-4.1 3.8 1.1 5.5-5-2.8L7 19l1.1-5.5L4 9.7 9.6 9z',
  loa: 'M4 10v4h3l8 4V6l-8 4zM18 9a4 4 0 0 1 0 6',
  hoan: 'M9 7L4 12l5 5M4 12h11a5 5 0 0 1 5 5v1',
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

  App.bieuDo = { phan, vach, truc, tienGon };

  /* App.ads: hàm nhỏ dùng chung cho Phân tích Ads và Tăng, tắt, lên camp */
  const co = n => n != null && n !== '' && isFinite(n);
  const roas = n => co(n) ? Number(n).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) : '–';
  /* "20,8 tr" */
  const tien = n => {
    n = Number(n || 0); const a = Math.abs(n);
    const [chia, dv] = a >= 1e9 ? [1e9, ' tỷ'] : a >= 1e6 ? [1e6, ' tr'] : a >= 1e4 ? [1e3, 'k'] : [1, 'đ'];
    return n ? (n / chia).toLocaleString('vi-VN', { maximumFractionDigits: a >= 1e9 ? 2 : 1 }) + dv : '0';
  };
  const chuaCo = MS.muon(() => html`<section class="khoi">${trong('Chưa có số quảng cáo', 'Tải Google Sheet về thành Excel rồi nạp vào, màn này sẽ tự có số.', MS.nutNap())}</section>`);
  App.ads = { co, roas, tien, chuaCo };
})();
/* Sáu màn đã gỡ: đường dẫn cũ tự sang màn thay. Người không có quyền xem màn thay thì khung tự về màn đầu của họ */
(() => {
  const THAY = { 'kinh-doanh': 'phan-tich', 'ma-win': 'phan-tich', 'doanh-so': 'phan-tich', 'bao-cao-hang': 'phan-tich', 'bao-cao': 'phan-tich', 'camp-chay': 'dao-ads' };
  const doi = () => { const m = THAY[location.hash.slice(1).split('?')[0]]; if (m) history.replaceState(history.state, '', '#' + m); };
  doi(); addEventListener('hashchange', doi, true);
})();
