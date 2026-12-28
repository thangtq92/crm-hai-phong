'use strict';
/* Khóa chỉ đọc cho phiên Claude trên cloud: một dòng ở cuối Sổ lỗi, chỉ người duyệt bản mới thấy (xem_tu_xa.py) */
const veKhoaXem = async kh => {
  const D = '/tt/api/so-loi/khoa'; let k;
  try { k = await api.get(D); } catch { return; }
  if (!k.duoc || !kh.isConnected) return;
  const oMk = o('Mật khẩu của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi: 'Nhập lại để chắc là bạn' });
  const tao = () => App.modal({ tieuDe: 'Tạo khóa xem từ xa', rong: 'nho', nut: 'Tạo khóa', than: html`<p>Phiên Claude trên cloud đọc được Sổ lỗi, tốc độ, CPU, RAM. Không đọc được khách, đơn, nhân sự và không sửa được gì.</p>
    <p class="mo">Khóa dùng 90 ngày.${k.co ? ' Khóa cũ hỏng ngay.' : ''}</p>${oMk}`, luu: async f => { const r = await api.post(D, { viec: 'tao', mat_khau: f.mat_khau }); setTimeout(() => hien(r.khoa)); } });
  const hien = khoa => { const m = App.modal({ tieuDe: 'Khóa chỉ hiện lần này', rong: 'nho', keo: true, than: html`<p>Chép rồi dán vào ô bảo mật Claude mở ra. Đừng dán vào chat.</p><pre class="sl-vet">${khoa}</pre><div class="sl-nut"><button type="button" class="nut chinh" data-chep>${icon('chep')}<span>Chép khóa</span></button></div>` });
    on(m, 'click', '[data-chep]', () => App.chep(khoa, 'Đã chép khóa')); m.addEventListener('close', () => veKhoaXem(kh)); };
  const bo = () => App.modal({ tieuDe: 'Bỏ khóa xem từ xa', rong: 'nho', nut: 'Bỏ khóa', than: html`<p>Phiên Claude trên cloud không xem được Sổ lỗi nữa.</p>${oMk}`, luu: async f => { await api.post(D, { viec: 'bo', mat_khau: f.mat_khau }); App.toast('Đã bỏ khóa'); veKhoaXem(kh); } });
  ve(kh, html`<section class="khoi xtx">${icon('khoa')}<div><b>Khóa xem từ xa</b><small>${k.co ? `Dùng tới ${fmt.ngay(k.het)}. ${k.dung ? `Lần cuối ${fmt.gio(k.dung)}` : 'Chưa dùng lần nào'}` : 'Cho Claude trên cloud đọc Sổ lỗi khi máy của bạn tắt'}</small></div>
    <span>${k.co ? html`<button type="button" class="nut" data-bo>Bỏ khóa</button>` : ''}<button type="button" class="nut" data-tao>${k.co ? 'Đổi khóa' : 'Tạo khóa'}</button></span></section>`);
  $('[data-tao]', kh).onclick = tao; if (k.co) $('[data-bo]', kh).onclick = bo;
};
