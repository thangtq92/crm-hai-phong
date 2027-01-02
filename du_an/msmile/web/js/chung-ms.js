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
  conLai: hoan => hoan == null ? '(100% − tỷ lệ hoàn)' : `${(100 - hoan).toLocaleString('vi-VN')}%`, /* phần còn lại sau hoàn, trong các câu giải thích công thức */
  nutNap: (chu = 'Nạp dữ liệu cũ', lop = 'nut chinh') => App.co('ms_nap') ? html`<a class="${lop}" href="#nap-so-lieu">${chu}</a>` : html`<span class="mo">Nhờ quản lý nạp số</span>`,
  /* Ghi bộ lọc vào đường dẫn mà không vẽ lại màn. Chỉ gọi khi người dùng bấm, không gọi trong lúc render */
  sach: q => Object.fromEntries(Object.entries(q).filter(([, v]) => v !== '' && v != null)),
  ghiQ(man, q) { const p = new URLSearchParams(MS.sach(q)).toString(); history.replaceState(null, '', '#' + man + (p ? '?' + p : '')); },
  /* Ảnh nhỏ đứng trước mã hàng */
  /* Ảnh của một mã hàng: ảnh trong danh mục, chưa có thì ảnh lấy từ quảng cáo (anh_qc trong trả lời của máy chủ, nhớ lại bằng MS.nhoAnh) */
  _anhQc: {}, nhoAnh: d => { Object.assign(MS._anhQc, d?.anh_qc); return d; },
  anh: (ma, co = 'be') => { const a = MS._anhQc[ma]; return anhSP(a && !App.meta.san_pham.find(x => x.ma === ma)?.anh?.length ? { ma, anh: [a] } : ma || '', co); },
  oMa: (ma, chu = ma, co = 'be') => ma ? html`<span class="ms-ma">${MS.anh(ma, co)}<span>${chu}</span></span>` : '–',
  /* Nhãn hạng khách: icon và màu riêng từng hạng. Khách chưa mua thì không có hạng */
  HANG: { VIP: ['vip', 'vuong_mien'], 'Thân thiết': ['than', 'tim_yeu'], Quen: ['quen', 'khach'], Mới: ['moi', 'mam'] },
  nhanHang: h => MS.HANG[h] ? html`<span class="ms-hang ${MS.HANG[h][0]}">${icon(MS.HANG[h][1])}${h}</span>` : '',
  /* Ô chọn có hình, thay cho <select> khi cần icon hoặc ảnh. ds = [{v, hinh, ten, phu}]; phu là chữ mờ đi sau. Ô ẩn cùng tên giữ giá trị cho biểu mẫu.
     Gắn một lần bằng MS.ganChonHinh(host, name => ds, (name, v) => {}) */
  oChonHinh: (name, nhan, ds, v) => { const x = ds.find(d => d.v === v) || ds[0]; return html`<span class="ms-chon" data-chon-hinh="${name}"><button type="button" class="${v ? 'dang-loc' : ''}" aria-haspopup="menu" aria-label="${nhan}: ${x.ten}${x.phu ? ', ' + x.phu : ''}" title="${x.phu ? `${x.ten}, ${x.phu}` : ''}">${MS._mucChon(x)}${icon('xuong')}</button><input type="hidden" name="${name}" value="${v}"></span>`; },
  _mucChon: x => html`<span class="ms-muc">${x.hinh || ''}<span class="ms-chu">${x.nhan || x.ten}${x.phu ? html` <small>${x.phu}</small>` : ''}</span></span>`,
  ganChonHinh: (host, layDs, doi) => on(host, 'click', '.ms-chon > button', b => {
    const o1 = b.parentElement, name = o1.dataset.chonHinh, ds = layDs(name), v = $('input', o1).value;
    App.menu(b, ds.map(x => ({ ten: MS._mucChon(x), dang: x.v === v, lam: () => {
      const t = document.createElement('div'); ve(t, MS.oChonHinh(name, b.getAttribute('aria-label').split(':')[0], ds, x.v));
      const moi = t.firstElementChild; o1.replaceWith(moi); $('button', moi).focus({ preventScroll: true }); if (x.v !== v) doi(name, x.v);
    } })));
    const m = $$('.menu').pop(); m.classList.add('ms-menu'); /* xếp thẳng mép trái ô chọn, dài quá thì cuộn */
    if (innerWidth > 860) m.style.left = Math.max(8, Math.min(innerWidth - m.offsetWidth - 8, b.getBoundingClientRect().left)) + 'px';
    $('[aria-current]', m)?.focus();
  }),
  oNguoi: (hinh, chu) => html`<span class="ms-ma">${hinh}<span>${chu}</span></span>`,
  /* Nút trong ô trống: xem một ngày cụ thể hoặc cả tháng. Gắn bằng MS.ganXem(el, doi), doi nhận {ky, tu, den} như ganKy */
  nutXem: ngay => html`<span class="nhom-nut ms-xem">${ngay ? html`<button type="button" class="nut chinh" data-xem="${ngay}">Xem ngày ${fmt.ngay(ngay)}</button>` : ''}<button type="button" class="nut" data-xem="thang">Xem tháng này</button></span>`,
  ganXem: (el, doi) => on(el, 'click', '[data-xem]', b => { const v = b.dataset.xem; if (v === 'thang') { const [tu, den] = ky.khoang(v); return doi({ ky: v, tu, den }); } doi({ ky: v === homNay() ? 'nay' : v === congNgay(homNay(), -1) ? 'qua' : 'chon', tu: v, den: v }); }),
};
App.nhanHang = MS.nhanHang;
/* Kỳ của Msmile: từ ngày 15 tới ngày 14 tháng sau, kỳ 11 là 15/12/2026 tới 14/01/2027. Cùng công thức với ky() ở ads.py, bài kiểm kiem_ky.py so hai bên */
MS.kyCua = ngay => {
  let [y, m, d] = ngay.split('-').map(Number); if (d < 15) m -= 1; if (!m) { y -= 1; m = 12; }
  const n = (a, b) => `${a}-${String(b).padStart(2, '0')}`;
  return { so: (y - 2026) * 12 + m - 1, tu: n(y, m) + '-15', den: (m === 12 ? n(y + 1, 1) : n(y, m + 1)) + '-14' };
};
{
  const moc = (ten, k) => ({ ...k, ten: `${ten} (kỳ ${k.so})`, gon: `Kỳ ${k.so}` });
  ky.them('ky_nay', tu => moc('Kỳ này', MS.kyCua(tu || homNay())));
  ky.them('ky_truoc', tu => moc('Kỳ trước', MS.kyCua(tu || congNgay(MS.kyCua(homNay()).tu, -1))));
}
Object.assign(_i, {
  dao_ads: 'M12 4v16M4 9l4-4 4 4M12 15l4 4 4-4',
  vuong_mien: 'M4 18h16M4 15L3 7l5 3.500L12 5l4 5.500L21 7l-1 8z', tim_yeu: 'M12 20C6 16 3.500 12.500 3.500 9A4.300 4.300 0 0 1 12 7.500 4.300 4.300 0 0 1 20.500 9c0 3.500-2.500 7-8.500 11', mam: 'M12 20v-9M12 13C12 8 9 6 4 6c0 5 3 7 8 7M12 11c0-4 2.500-6 8-6 0 4.500-3 6.500-8 6.500',
  trang_page: 'M5 21V4M5 5h12l-2.500 4L17 13H5', qua_cau: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M3 12h18M12 3c3 3 3.500 6 3.500 9s-.5 6-3.500 9c-3-3-3.500-6-3.500-9s.5-6 3.500-9', chua_giao: 'M10 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8M3 21a7 7 0 0 1 12-5M17 17l4 4M21 17l-4 4',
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
    const [chia, dv] = max >= 1e9 ? [1e9, ' tỷ'] : max >= 1e6 ? [1e6, 'tr'] : max >= 1e4 ? [1e3, 'k'] : [1, 'đ'];
    return n ? (n / chia).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + dv : '0';
  };

  App.bieuDo = { phan, vach, truc, tienGon };
  /* Tiền trên thẻ: viết gọn, rê chuột hoặc chạm thấy số đủ */
  MS.tienThe = n => n == null || !isFinite(n) ? '–' : html`<span title="${fmt.tien(n)}" data-du>${BD.tienThe(n)}</span>`;

  /* App.ads: hàm nhỏ dùng chung cho Phân tích Ads và Tăng, tắt, lên camp */
  const co = n => n != null && n !== '' && isFinite(n);
  const roas = n => co(n) ? Number(n).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) : '–';
  /* "20,8 tr" */
  const tien = n => {
    n = Number(n || 0); const a = Math.abs(n);
    const [chia, dv] = a >= 1e9 ? [1e9, ' tỷ'] : a >= 1e6 ? [1e6, ' tr'] : a >= 1e4 ? [1e3, 'k'] : [1, 'đ'];
    return n ? (n / chia).toLocaleString('vi-VN', { maximumFractionDigits: a >= 1e9 ? 2 : 1 }) + dv : '0';
  };
  const chuaCo = MS.muon(() => html`<section class="khoi">${trong('Chưa có số quảng cáo', 'Số lấy từ POS Cake và Facebook. Nối hai nơi này thì màn tự có số.', App.co('ms_ads') ? html`<a class="nut chinh" href="#ads-pos">Mở Ads từ POS, Facebook</a>` : '')}</section>`);
  App.ads = { co, roas, tien, chuaCo };
})();
/* Sáu màn đã gỡ: đường dẫn cũ tự sang màn thay. Người không có quyền xem màn thay thì khung tự về màn đầu của họ */
(() => {
  const THAY = { 'kinh-doanh': 'phan-tich', 'ma-win': 'phan-tich', 'doanh-so': 'phan-tich', 'bao-cao-hang': 'phan-tich', 'bao-cao': 'phan-tich', 'camp-chay': 'dao-ads' };
  const doi = () => { const m = THAY[location.hash.slice(1).split('?')[0]]; if (m) history.replaceState(history.state, '', '#' + m); };
  doi(); addEventListener('hashchange', doi, true);
})();
