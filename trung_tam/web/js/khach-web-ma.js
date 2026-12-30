'use strict';
/* Đoạn mã dán vào landing page để gửi khách về CRM (api_khach_web.py). Chạy trên trang của người khác nên không dùng gì của CRM, không gọi thư viện ngoài. Ô website là bẫy máy gửi rác, người thật không thấy */
const KW_Y = 'Tôi đồng ý để công ty liên hệ theo thông tin trên';
const kwNoi = url => `<script>
(function () {
  document.querySelectorAll('form[data-crm-nhan]').forEach(function (f) {
    var bao = f.querySelector('[data-crm-bao]'), nut = f.querySelector('[type=submit]');
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var b = { trang: location.href }, q = new URLSearchParams(location.search);
      new FormData(f).forEach(function (v, k) { if (typeof v === 'string') b[k] = v; });
      b.dong_y = !!(f.elements.dong_y && f.elements.dong_y.checked);
      ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content'].forEach(function (k) { b[k] = q.get(k) || ''; });
      nut.disabled = true; bao.textContent = 'Đang gửi';
      fetch('${url}', { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify(b) })
        .then(function (r) { return r.json().then(function (d) { if (!r.ok) throw new Error(d.loi); f.reset(); bao.textContent = 'Đã nhận thông tin. Chúng tôi sẽ liên hệ sớm.'; }); })
        .catch(function (l) { bao.textContent = l instanceof TypeError ? 'Chưa gửi được, kiểm tra mạng rồi thử lại.' : l.message; })
        .then(function () { nut.disabled = false; });
    });
  });
})();
<\/script>`;
const kwForm = url => `<form data-crm-nhan>
  <p><label>Họ tên<br><input name="ten" autocomplete="name" maxlength="80" required></label></p>
  <p><label>Số điện thoại<br><input name="sdt" type="tel" autocomplete="tel" maxlength="20" required></label></p>
  <p><label>Email<br><input name="email" type="email" autocomplete="email" maxlength="120"></label></p>
  <p><label>Công ty<br><input name="cong_ty" autocomplete="organization" maxlength="120"></label></p>
  <p><label>Bạn cần gì?<br><textarea name="nhu_cau" rows="3" maxlength="1000"></textarea></label></p>
  <input name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px">
  <p><label><input name="dong_y" type="checkbox" required> ${KW_Y}</label></p>
  <p><button type="submit">Gửi thông tin</button> <span data-crm-bao role="status"></span></p>
</form>
${kwNoi(url)}`;
const kwLayMa = f => {
  const url = `${location.origin}/nhan/${f.ma}`, h = App.modal({ tieuDe: 'Mã dán vào trang', rong: 'rong', huongDan: 'khach-web', keo: true, than: html`<div class="tab kw-tab"><button type="button" data-kw-kieu="form" aria-pressed="true">Trang chưa có form</button><button type="button" data-kw-kieu="noi" aria-pressed="false">Trang có form rồi</button></div>
    <p data-kw-dan></p><pre class="kw-ma" tabindex="0"></pre><button type="button" class="nut chinh" data-kw-chep>${icon('chep')}<span>Chép mã</span></button><p class="mo">Chỉ nhận từ ${f.trang.join(', ')}. Dán xong, mở trang đó gửi thử một lượt, khách sẽ hiện ở màn này.</p>` });
  let ma = '';
  const doi = k => { ma = k === 'form' ? kwForm(url) : kwNoi(url); $('.kw-ma', h).textContent = ma; for (const b of $$('[data-kw-kieu]', h)) b.setAttribute('aria-pressed', String(b.dataset.kwKieu === k));
    ve($('[data-kw-dan]', h), k === 'form' ? html`Dán nguyên đoạn này vào chỗ muốn hiện form. Màu, chữ theo kiểu sẵn có của trang.` : html`Thêm chữ <code>data-crm-nhan</code> vào thẻ form, đặt tên ô là <code>ten</code>, <code>sdt</code>, <code>email</code>, <code>cong_ty</code>, <code>nhu_cau</code>, ô tích đồng ý là <code>dong_y</code>, thêm <code>&lt;span data-crm-bao&gt;</code> để hiện câu báo. Rồi dán đoạn này cuối trang.`); };
  on(h, 'click', '[data-kw-kieu]', b => doi(b.dataset.kwKieu)); on(h, 'click', '[data-kw-chep]', () => App.chep(ma, 'Đã chép mã')); doi('form');
};
