'use strict';
/* Khóa chỉ đọc cho phiên Claude trên cloud: một dòng ở cuối Sổ lỗi, chỉ người duyệt bản mới thấy (xem_tu_xa.py). Phòng Claude dùng lại với x = lời và đường riêng */
const KHOA_XEM = { D: '/tt/api/so-loi/khoa', ten: 'Khóa xem từ xa', mo: 'Cho Claude trên cloud đọc Sổ lỗi khi máy của bạn tắt', tao: 'Phiên Claude trên cloud đọc được Sổ lỗi, tốc độ, CPU, RAM. Không đọc được khách, đơn, nhân sự và không sửa được gì.', bo: 'Phiên Claude trên cloud không xem được Sổ lỗi nữa.', dong: 'X-Xem-Key' };
const veKhoaXem = async (kh, x = KHOA_XEM) => {
  const { D } = x, tenThuong = x.ten.toLowerCase(), doi = () => { veKhoaXem(kh, x); kh.dispatchEvent(new Event('khoa-doi', { bubbles: true })); }; let k; /* khoa-doi: màn Kết nối và khóa nghe để xếp lại nhóm */
  try { k = await api.get(D); } catch { return; }
  if (!k.duoc || !kh.isConnected) return;
  const oMk = o('Mật khẩu của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi: 'Nhập lại để chắc là bạn' });
  const tao = () => App.modal({ tieuDe: `Tạo ${tenThuong}`, rong: 'nho', nut: 'Tạo khóa', than: html`<p>${x.tao}</p>
    <p class="mo">Khóa dùng 90 ngày.${k.co ? ' Khóa cũ hỏng ngay.' : ''}</p>${oMk}`, luu: async f => { const r = await api.post(D, { viec: 'tao', mat_khau: f.mat_khau }); setTimeout(() => hien(r.khoa)); } });
  const hien = khoa => { const m = App.modal({ tieuDe: 'Khóa chỉ hiện lần này', rong: 'nho', keo: true, than: html`${x.dong ? html`<p>Chép khóa, mở môi trường trên claude.ai/code, vào Network secrets, bấm Add secret rồi điền:</p><ul><li>Website: <b>${location.hostname}</b></li><li>Header: <b>${x.dong}</b></li><li>Prefix: để trống</li><li>Value: khóa dưới đây</li></ul><p>Đừng dán khóa vào chat.</p>` : html`<p>Chép rồi dán vào ô bảo mật Claude mở ra. Đừng dán vào chat.</p>`}<pre class="sl-vet">${khoa}</pre><div class="sl-nut"><button type="button" class="nut chinh" data-chep>${icon('chep')}<span>Chép khóa</span></button></div>` });
    on(m, 'click', '[data-chep]', () => App.chep(khoa, 'Đã chép khóa')); m.addEventListener('close', doi); };
  const bo = () => App.modal({ tieuDe: `Bỏ ${tenThuong}`, rong: 'nho', nut: 'Bỏ khóa', than: html`<p>${x.bo}</p>${oMk}`, luu: async f => { await api.post(D, { viec: 'bo', mat_khau: f.mat_khau }); App.toast('Đã bỏ khóa'); doi(); } });
  ve(kh, html`<section class="khoi xtx">${icon('khoa')}<div><b>${x.ten}</b><small>${k.co ? `Dùng tới ${fmt.ngay(k.het)}. ${k.dung ? `Lần cuối ${fmt.gio(k.dung)}` : 'Chưa dùng lần nào'}` : x.mo}</small></div>
    <span>${k.het ? html`<button type="button" class="nut" data-bo>Bỏ khóa</button>` : ''}<button type="button" class="nut" data-tao>${k.co ? 'Đổi khóa' : 'Tạo khóa'}</button></span></section>`);
  $('[data-tao]', kh).onclick = tao; if (k.het) $('[data-bo]', kh).onclick = bo;
};
