'use strict';
/* Phần chung của các trang landing. Khi đăng ra ngoài, điền các chỗ dưới. Không gọi thư viện, không gọi địa chỉ nào khác.
   NOI_NHAN: địa chỉ nhận khách dạng https://<tên miền CRM>/nhan/<mã>, lấy ở Quản trị, Khách từ landing, Nơi nhận. Trống thì mẫu nói rõ là chưa gửi
   LIEN_HE: hiện ở chân trang, ô nào trống thì không hiện. chinh_sach: link https tới trang chính sách dữ liệu đã được chủ dự án duyệt
   ĐO: trang phát sự kiện 'ld' trên document (loai: xem | bam | gui) để gắn mã đo của Facebook, Google sau này */
const NOI_NHAN = '', LIEN_HE = { sdt: '', zalo: '', chinh_sach: '' };
const lay = (s, g = document) => g.querySelector(s), het = (s, g = document) => [...g.querySelectorAll(s)];
const QS = new URLSearchParams(location.search), BAN = QS.get('v') === 'b' ? 'b' : 'a', MA = document.body.dataset.ma;
const doi = loai => document.dispatchEvent(new CustomEvent('ld', { detail: { loai, ma: MA, ban: BAN } }));
const soVN = n => new Intl.NumberFormat('vi-VN').format(n);

/* Thử tiêu đề: thêm ?v=b vào link là hiện câu ở data-b */
if (BAN === 'b') for (const e of het('[data-b]')) e.textContent = e.dataset.b;

/* Chân trang: số gọi, Zalo, chính sách dữ liệu, lấy từ LIEN_HE */
for (const e of het('[data-lien-he]')) {
  const so = s => s.replace(/[^\d+]/g, ''), ds = [[LIEN_HE.sdt, 'Gọi ' + LIEN_HE.sdt, 'tel:' + so(LIEN_HE.sdt)], [LIEN_HE.zalo, 'Zalo ' + LIEN_HE.zalo, 'https://zalo.me/' + so(LIEN_HE.zalo)], [LIEN_HE.chinh_sach, 'Chính sách dữ liệu', LIEN_HE.chinh_sach]].filter(d => d[0]);
  e.append(...ds.map(([, chu, href]) => Object.assign(document.createElement('a'), { textContent: chu, href })));
  e.hidden = !ds.length;
}

/* Số điện thoại: cùng luật với _so trong trung_tam/khach_web.py, để báo ngay tại ô trước khi gửi */
const dungSo = v => {
  const s = v.trim(); let n = s.replace(/\D/g, '');
  if (!/^\+?[0-9 ().-]{8,30}$/.test(s)) return false;
  if (s[0] === '+' && !n.startsWith('84')) return n.length >= 8 && n.length <= 15;
  if (n.startsWith('84') && n.length >= 11) n = '0' + n.slice(2).replace(/^0/, '');
  return /^0\d{9,10}$/.test(n);
};
const XET = {
  ten: o => o.value.trim().length < 2 && 'Ghi giúp họ tên.',
  sdt: o => !o.value.trim() ? 'Ghi giúp số điện thoại để Hải Phong gọi lại.' : !dungSo(o.value) && 'Số điện thoại chưa đúng. Số di động có 10 chữ số, bắt đầu bằng 0.',
  dong_y: o => !o.checked && 'Tích ô này thì Hải Phong mới được gọi lại.',
};

/* Mẫu đăng ký: bốn ô, một ô đồng ý. data-nut: chữ trên nút; data-hoi: câu hỏi thêm; data-chon: các lựa chọn cách nhau dấu | */
for (const f of het('form[data-crm-nhan]')) {
  const loi = ten => XET[ten] ? `<p class="o-loi" id="ld-${ten}-loi" role="alert"></p>` : '';
  const o = (ten, nhan, them = '') => `<div><label>${nhan}<input id="ld-${ten}" name="${ten}" ${them}></label>${loi(ten)}</div>`;
  const chon = (f.dataset.chon || '').split('|').filter(Boolean);
  f.innerHTML = `<div class="hai">${o('ten', 'Họ tên', 'autocomplete="name" maxlength="80" required')}${o('sdt', 'Số điện thoại', 'type="tel" inputmode="tel" autocomplete="tel" maxlength="20" required')}</div>
    ${o('cong_ty', 'Tên shop hoặc công ty', 'autocomplete="organization" maxlength="120"')}
    <label>${f.dataset.hoi || 'Anh chị đang vướng gì nhất?'}<select id="ld-nhu_cau" name="nhu_cau">${chon.map(c => `<option>${c}</option>`).join('')}</select></label>
    <input class="bay" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <div><label class="dong-y"><input id="ld-dong_y" name="dong_y" type="checkbox" required><span>Tôi đồng ý để Hải Phong Global gọi lại hẹn giờ xem thử CRM</span></label>${loi('dong_y')}</div>
    <button class="nut" type="submit">${f.dataset.nut || 'Đăng ký xem thử'}</button><p data-crm-bao role="status"></p>`;
  const bao = lay('[data-crm-bao]', f), nut = lay('[type=submit]', f);
  f.noValidate = true; // tự báo bằng tiếng Việt, ngay dưới ô sai
  const xet = ten => {
    const i = lay(`[name=${ten}]`, f), chu = XET[ten](i) || '';
    lay(`#ld-${ten}-loi`, f).textContent = chu; i.setAttribute('aria-invalid', String(!!chu)); i.setAttribute('aria-describedby', `ld-${ten}-loi`);
    return chu && i;
  };
  f.addEventListener('input', e => { if (e.target.getAttribute('aria-invalid') === 'true') xet(e.target.name); });
  f.addEventListener('submit', async e => {
    e.preventDefault();
    const sai = Object.keys(XET).map(xet).filter(Boolean);
    if (sai.length) { bao.textContent = ''; sai[0].focus(); return; }
    if (!NOI_NHAN) { bao.textContent = 'Đây là bản xem trước, mẫu chưa nối về CRM nên thông tin chưa được gửi.'; return; }
    const b = { trang: location.origin + location.pathname };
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
