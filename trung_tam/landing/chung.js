'use strict';
/* Phần chung của các trang landing. Khi đăng ra ngoài, điền hai chỗ dưới. Không gọi thư viện, không gọi địa chỉ nào khác.
   NOI_NHAN: địa chỉ nhận khách dạng https://<tên miền CRM>/nhan/<mã>, lấy ở Quản trị, Khách từ landing, Nơi nhận. Trống thì mẫu nói rõ là chưa gửi
   ĐO: trang phát sự kiện 'ld' trên document (loai: xem | bam | gui) để gắn mã đo của Facebook, Google sau này */
const NOI_NHAN = '', LIEN_HE = { sdt: '', zalo: '' };
const lay = (s, g = document) => g.querySelector(s), het = (s, g = document) => [...g.querySelectorAll(s)];
const QS = new URLSearchParams(location.search), BAN = QS.get('v') === 'b' ? 'b' : 'a', MA = document.body.dataset.ma;
const doi = loai => document.dispatchEvent(new CustomEvent('ld', { detail: { loai, ma: MA, ban: BAN } }));
const soVN = n => new Intl.NumberFormat('vi-VN').format(n);

/* Thử tiêu đề: thêm ?v=b vào link là hiện câu ở data-b */
if (BAN === 'b') for (const e of het('[data-b]')) e.textContent = e.dataset.b;

/* Mẫu đăng ký: bốn ô, một ô đồng ý. data-nut: chữ trên nút; data-hoi: câu hỏi thêm; data-chon: các lựa chọn cách nhau dấu | */
for (const f of het('form[data-crm-nhan]')) {
  const o = (ten, nhan, them = '') => `<label>${nhan}<input id="ld-${ten}" name="${ten}" ${them}></label>`;
  const chon = (f.dataset.chon || '').split('|').filter(Boolean);
  f.innerHTML = `<div class="hai">${o('ten', 'Họ tên', 'autocomplete="name" maxlength="80" required')}${o('sdt', 'Số điện thoại', 'type="tel" inputmode="tel" autocomplete="tel" maxlength="20" required')}</div>
    ${o('cong_ty', 'Tên shop hoặc công ty', 'autocomplete="organization" maxlength="120"')}
    <label>${f.dataset.hoi || 'Anh chị đang vướng gì nhất?'}<select id="ld-nhu_cau" name="nhu_cau">${chon.map(c => `<option>${c}</option>`).join('')}</select></label>
    <input class="bay" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <label class="dong-y"><input id="ld-dong_y" name="dong_y" type="checkbox" required><span>Tôi đồng ý để công ty liên hệ theo thông tin trên</span></label>
    <button class="nut" type="submit">${f.dataset.nut || 'Đăng ký xem thử'}</button><p data-crm-bao role="status"></p>`;
  const bao = lay('[data-crm-bao]', f), nut = lay('[type=submit]', f);
  f.addEventListener('submit', async e => {
    e.preventDefault();
    if (!NOI_NHAN) { bao.textContent = 'Đây là bản xem trước, mẫu chưa nối về CRM nên thông tin chưa được gửi.'; return; }
    const b = { trang: location.href };
    new FormData(f).forEach((v, k) => { if (typeof v === 'string') b[k] = v; });
    b.dong_y = lay('[name=dong_y]', f).checked;
    for (const k of ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content']) b[k] = QS.get(k) || '';
    b.utm_campaign ||= 'crm-' + MA; b.utm_content = [b.utm_content, 'ban-' + BAN].filter(Boolean).join('.');
    nut.disabled = true; bao.textContent = 'Đang gửi';
    try {
      const r = await fetch(NOI_NHAN, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify(b) }), d = await r.json();
      if (!r.ok) throw new Error(d.loi);
      f.reset(); doi('gui'); bao.textContent = 'Đã nhận. Hải Phong sẽ gọi lại để hẹn giờ xem thử.';
    } catch (l) { bao.textContent = l instanceof TypeError ? 'Chưa gửi được. Kiểm tra mạng rồi thử lại.' : l.message; }
    nut.disabled = false;
  });
}
addEventListener('click', e => { if (e.target.closest?.('a[href="#dang-ky"]')) doi('bam'); });
doi('xem');
