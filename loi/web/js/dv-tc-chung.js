'use strict';
/* Trợ lý chuyên môn: phần dùng chung của các tab (dv-tc-*.js). Kiểu ở css/dv-tro-ly-cm.css, đường dữ liệu /api/dv/tc.
   Tc.nap() đọc /tong một lần, Tc.d() trả bản đang giữ. Tc.TAB[mã] = { dung(el, q), hien?(q) }: dung chạy một lần cho mỗi lần mở màn, hien chạy mỗi lần quay lại tab.
   Tc.moLuot(id) mở một lượt, Tc.sangTab(mã, q) đổi tab không tải lại. Hai hàm này do dv-tc.js gắn vào. */
const Tc = (() => {
  const G = '/api/dv/tc';
  let tong = null;
  const TANG = [['dieu_phoi', 'Điều phối', 'dich', 'Lập kế hoạch, giao đúng người, giữ hướng chung'], ['lam', 'Thực thi', 'sua', 'Viết, dịch, dựng nội dung cụ thể'], ['kiem', 'Kiểm duyệt', 'xong', 'Soi lại bài đã có trước khi dùng']];
  const TT = { nhap: ['Bản nháp', 'xam'], cho_ai: ['Chờ AI làm', 'troi'], dang: ['Đang chạy', 'xanh'], cho_duyet: ['Chờ duyệt', 'cam'], dat: ['Đạt', 'la'], tra_lai: ['Trả lại', 'tim'], hong: ['Bị hỏng', 'do'], huy: ['Đã hủy', 'xam'], nop: ['Nộp về Kế hoạch', 'tim'], qua: ['Đã qua bước', 'la'] };
  /* Bước: tên ngắn, tên đủ, hình. soi = một người kiểm làm cả hai phần */
  const BUOC = { lam: ['Người làm', 'Bản nháp', 'sua'], soi_so: ['Kiểm số liệu', 'Kiểm số liệu và nguồn', 'bieudo'], soi_loi: ['Kiểm giọng', 'Kiểm giọng, từ cấm, bảo mật', 'loa'], soi: ['Người kiểm', 'Kiểm số liệu, giọng, bảo mật', 'tim'], chot: ['Bản chốt', 'Bản chốt, đã sửa theo các bản kiểm', 'xong'], may: ['Máy soi', 'Máy soi: CRM tự dò, không tốn tiền', 'may'], duyet: ['Người duyệt', 'Quyết định của người duyệt', 'nguoi'] };
  const buoc = k => BUOC[k] || (String(k).startsWith('soi') ? BUOC.soi : [k, k, 'viec']);
  /* Trạng thái một bước, gom về năm loại để vẽ */
  const ttBuoc = t => ({ dang: 'dang', chay: 'dang', xong: 'xong', dat: 'xong', hong: 'hong', loi: 'hong', cho_ai: 'cho', huy: 'bo', bo: 'bo' })[t] || 'cho';
  const dangChay = l => l.tt === 'cho_ai' || l.tt === 'dang';
  const chip = (chu, mau = 'xam', ic = '') => html`<span class="tc-chip ${mau}">${ic ? icon(ic) : ''}${chu}</span>`;
  const nhanTt = l => { const [t, m] = l.tt === 'hong' && l.hen ? [`Chờ thử lại lúc ${l.hen.slice(11, 16)}`, 'cam'] : TT[l.tt] || [l.tt, 'xam']; return html`<span class="tc-chip cham ${m}">${t}</span>`; };
  const skill = ma => tong?.skill.find(s => s.ma === ma), cong = ma => tong?.cong.find(c => c.ma === ma), tenCong = ma => cong(ma)?.ten || { may: 'CRM' }[ma] || ma || '';
  const hinhTang = t => (TANG.find(x => x[0] === t) || TANG[1])[2];
  const usd = n => n == null ? 'Chưa có giá' : n > 0 && n < .01 ? 'dưới 0,01 USD' : `${Number(n).toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USD`;
  const luc = s => s ? Date.parse(String(s).replace(' ', 'T')) : NaN;
  const lau = giay => { giay = Math.max(0, Math.round(giay)); return giay >= 3600 ? `${Math.floor(giay / 3600)} giờ ${Math.floor(giay % 3600 / 60)} phút` : `${Math.floor(giay / 60)}:${String(giay % 60).padStart(2, '0')}`; };
  /* Đồng hồ của bước đang chạy. Giờ máy khách lệch máy chủ thì tính từ lúc trang thấy bước này lần đầu */
  const _thay = new Map();
  const daChay = b => { const k = `${b.id}|${b.bat_dau}`, a = luc(b.bat_dau), n = Date.now(); if (!_thay.has(k)) _thay.set(k, a <= n && n - a < 36e5 ? a : n); return (n - _thay.get(k)) / 1000; };
  const thoiGian = b => ttBuoc(b.tt) === 'dang' ? lau(daChay(b)) : b.bat_dau && b.xong ? lau((luc(b.xong) - luc(b.bat_dau)) / 1000) : '';
  const nguong = () => tong?.han?.nguong || 85;
  /* Vòng điểm nhỏ trên 100 */
  const diem = (n, { nang = 0, to = false } = {}) => n == null ? '' : html`<span class="tc-diem ${n >= nguong() && !nang ? 'la' : n >= nguong() - 15 && !nang ? 'cam' : 'do'} ${to ? 'to' : ''}" role="img" aria-label="${n} trên 100 điểm"><svg viewBox="0 0 36 36" aria-hidden="true"><circle cx="18" cy="18" r="15.5" pathLength="100"/><circle class="v" cx="18" cy="18" r="15.5" pathLength="100" style="stroke-dasharray:${Math.max(0, Math.min(100, n))} 100"/></svg><b>${n}</b></span>`;
  const khongDau = s => String(s ?? '').normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase();
  const chuCua = x => typeof x === 'string' ? x : x?.chu || x?.ten || x?.ly_do || x?.cho || '';
  const so = x => Array.isArray(x) ? x.length : typeof x === 'number' ? x : 0;
  /* Khung chờ có dáng của nội dung sắp hiện, chỉ hiện khi mạng chậm hơn 0,2 giây */
  const cho = (loai = 'the', n = 6) => html`<div class="tc-khung ${loai}" role="status" aria-label="Đang tải">${Array.from({ length: n }, () => html`<i></i>`)}</div>`;
  const taiCham = async (el, fn, khung) => { const h = el.firstElementChild ? 0 : setTimeout(() => ve(el, khung), 200); try { return await fn(); } finally { clearTimeout(h); } };
  const loi = (e, nut = true) => trong('Chưa tải được', e.message, nut ? html`<button type="button" class="nut" data-tc-lai>Thử lại</button>` : '');
  /* Công tắc dùng cho skill và tệp bối cảnh */
  const congTac = (ten, bat, thuoc, khoa = false) => html`<label class="cong-tac tc-tac"><input type="checkbox" role="switch" ${thuoc} ${bat ? 'checked' : ''} ${khoa ? 'disabled' : ''} aria-label="${ten}"></label>`;
  const taiTep = (ten, chu, kieu = 'text/markdown') => { const a = document.createElement('a'), u = URL.createObjectURL(new Blob([chu], { type: kieu + ';charset=utf-8' })); a.href = u; a.download = khongDau(ten).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 80) + '.md'; a.click(); setTimeout(() => URL.revokeObjectURL(u), 5000); };
  /* Mọi thứ đang đếm giây trên màn, một nhịp chung. Bước có data-tu là mốc bắt đầu theo giờ máy này */
  setInterval(() => { if (!document.hidden) for (const e of $$('[data-tc-giay]')) { const t = lau((Date.now() - +e.dataset.tcGiay) / 1000); if (e.textContent !== t) e.textContent = t; } }, 1000);
  const dongHo = b => html`<time data-tc-giay="${Math.round(Date.now() - daChay(b) * 1000)}">${thoiGian(b)}</time>`;
  return {
    G, TANG, TT, BUOC, TAB: {}, buoc, ttBuoc, dangChay, chip, nhanTt, skill, cong, tenCong, hinhTang, usd, lau, thoiGian, dongHo, nguong, diem, khongDau, chuCua, so, cho, taiCham, loi, congTac, taiTep,
    d: () => tong, ql: () => !!tong?.quyen?.ql, duyet: () => !!tong?.quyen?.duyet, dung: () => tong?.quyen?.dung !== false && App.co('ghi'),
    async nap() { tong = await api.get(G + '/tong'); return tong; },
    get: (d, q) => api.get(G + d, q), post: (d, b) => api.post(G + d, b),
  };
})();
