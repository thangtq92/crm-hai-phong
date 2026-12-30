'use strict';
/* ĐIỀN Ở ĐÂY, chờ chủ dự án. Để trống thì trang hiện ô ghi rõ "chờ điền".
   NOI_NHAN: địa chỉ nhận khách, dạng https://<tên miền CRM>/nhan/<mã>. Lấy ở CRM, Quản trị, Khách từ landing, thẻ Nơi nhận */
const NOI_NHAN = '';
const LIEN_HE = { sdt: '', zalo: '', email: '', mien: '' };

const lay = (s, g = document) => g.querySelector(s), het = (s, g = document) => [...g.querySelectorAll(s)];
const TEN_LH = { sdt: 'Số điện thoại', zalo: 'Zalo', email: 'Email', mien: 'Tên miền' };
const LINK_LH = { sdt: v => 'tel:' + v.replace(/[^\d+]/g, ''), zalo: v => 'https://zalo.me/' + v.replace(/\D/g, ''), email: v => 'mailto:' + v, mien: v => 'https://' + v };
for (const o of het('[data-lh]')) {
  const k = o.dataset.lh, v = LIEN_HE[k];
  o.textContent = '';
  const e = document.createElement(v ? 'a' : 'span');
  if (v) e.href = LINK_LH[k](v); else e.className = 'cho-dien';
  e.textContent = v || `${TEN_LH[k]}: chờ điền`;
  o.append(e);
}

/* Bộ chọn: bấm hoặc dùng phím mũi tên */
for (const bo of het('[data-chon]')) {
  const nut = het('[role=tab]', bo), khung = nut.map(n => document.getElementById(n.getAttribute('aria-controls')));
  const mo = i => nut.forEach((n, j) => { n.setAttribute('aria-selected', String(i === j)); n.tabIndex = i === j ? 0 : -1; khung[j].hidden = i !== j; });
  nut.forEach((n, i) => {
    n.addEventListener('click', () => mo(i));
    n.addEventListener('keydown', e => {
      const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
      if (!d) return;
      e.preventDefault();
      const k = (i + d + nut.length) % nut.length;
      mo(k); nut[k].focus();
    });
  });
}

/* Nút cố định dưới màn điện thoại: ẩn khi nút đầu trang hoặc mẫu liên hệ đang hiện */
const day = lay('.day');
if (day && window.IntersectionObserver) {
  const thay = new Set(), xem = new IntersectionObserver(ds => { for (const d of ds) thay[d.isIntersecting ? 'add' : 'delete'](d.target); day.classList.toggle('an-di', thay.size > 0); });
  for (const e of [lay('main .hang .nut'), lay('form[data-crm-nhan]')]) if (e) xem.observe(e);
}

/* Mốc nhắc sau mua theo ngành: chép đúng từ trung_tam/linh_vuc.py, đổi ở đó thì đổi ở đây */
const NGANH = {
  'Thời trang': [[0, 'Báo đơn, dặn cách giặt'], [3, 'Hỏi vừa size không'], [15, 'Gợi ý phối thêm'], [45, 'Báo mẫu mới']],
  'Mỹ phẩm, chăm sóc cơ thể': [[0, 'Hướng dẫn dùng'], [7, 'Hỏi trải nghiệm tuần đầu'], [25, 'Hỏi lượng còn'], [40, 'Mời mua tiếp']],
  'Mẹ và bé': [[0, 'Hướng dẫn dùng'], [7, 'Hỏi bé dùng hợp không'], [20, 'Hỏi lượng còn'], [30, 'Mời mua tiếp']],
  'Thực phẩm, đồ uống': [[0, 'Dặn cách bảo quản'], [3, 'Hỏi có ngon không'], [15, 'Hỏi lượng còn'], [30, 'Mời mua tiếp']],
  'Nội thất, gia dụng': [[0, 'Hẹn giao, lắp đặt'], [3, 'Hỏi dùng ổn không'], [30, 'Nhắc quyền bảo hành'], [90, 'Gợi ý món đi cùng']],
  'Máy tính, điện tử': [[0, 'Hướng dẫn cài đặt'], [7, 'Hỏi máy chạy ổn không'], [30, 'Nhắc quyền bảo hành'], [180, 'Mời vệ sinh, nâng cấp'], [365, 'Hỏi nhu cầu đổi máy']],
  'Spa, làm đẹp': [[0, 'Dặn cách chăm tại nhà'], [3, 'Hỏi cảm nhận sau buổi làm'], [20, 'Nhắc lịch buổi tới'], [45, 'Mời gói tiếp theo']],
  'Giáo dục, đào tạo': [[0, 'Gửi lịch và tài liệu'], [7, 'Hỏi tuần học đầu'], [30, 'Hỏi tiến độ học'], [90, 'Mời khóa tiếp theo']],
  'Dược, chăm sóc sức khỏe': [[0, 'Dặn cách dùng'], [7, 'Hỏi dùng có hợp không'], [25, 'Hỏi lượng còn'], [45, 'Mời mua tiếp']],
  'Xe, phụ tùng': [[0, 'Hẹn giao, lắp đặt'], [7, 'Hỏi xe chạy ổn không'], [90, 'Nhắc bảo dưỡng'], [180, 'Gợi ý phụ tùng thay thế']],
  'Máy móc, thiết bị': [[0, 'Hẹn giao, chạy thử'], [7, 'Hỏi máy chạy ổn không'], [90, 'Nhắc bảo trì'], [365, 'Hỏi nhu cầu đầu tư thêm']],
};
const nganh = lay('#nganh');
if (nganh) {
  const ds = lay('#moc'), ve = ten => {
    ds.textContent = '';
    for (const [n, viec] of NGANH[ten]) {
      const li = document.createElement('li'), b = document.createElement('b'), s = document.createElement('span');
      b.textContent = n ? `Ngày ${n}` : 'Ngày nhận hàng'; s.textContent = viec;
      li.append(b, s); ds.append(li);
    }
    for (const n of het('button', nganh)) n.setAttribute('aria-pressed', String(n.textContent === ten));
  };
  for (const ten of Object.keys(NGANH)) {
    const n = document.createElement('button');
    n.type = 'button'; n.textContent = ten; n.addEventListener('click', () => ve(ten)); nganh.append(n);
  }
  ve('Thời trang');
}

/* Bao lâu thì gọi hết khách cũ: phép chia trên số người xem tự nhập */
const tinh = lay('#tinh');
if (tinh) {
  const so = n => new Intl.NumberFormat('vi-VN').format(n), chay = () => {
    const [k, n, m] = ['khach', 'nguoi', 'ngay'].map(t => Math.max(1, Math.floor(+tinh.elements[t].value) || 1)), d = Math.ceil(k / (n * m));
    lay('#kq-so').textContent = `${so(d)} ngày`;
    lay('#kq-chu').textContent = `${so(k)} khách, ${so(n)} người, mỗi người ${so(m)} cuộc một ngày.`;
  };
  tinh.addEventListener('input', chay); tinh.addEventListener('submit', e => e.preventDefault()); chay();
}

/* Gửi khách về CRM: theo đúng đoạn mã CRM cấp (khach-web-ma.js, bản 7.4). Chưa có NOI_NHAN thì nói thật là chưa gửi */
for (const f of het('form[data-crm-nhan]')) {
  const bao = lay('[data-crm-bao]', f), nut = lay('[type=submit]', f);
  f.addEventListener('submit', e => {
    e.preventDefault();
    if (!NOI_NHAN) { bao.textContent = 'Trang đang là bản xem trước, mẫu này chưa nối về CRM nên thông tin chưa được gửi.'; return; }
    const b = { trang: location.href }, q = new URLSearchParams(location.search);
    new FormData(f).forEach((v, k) => { if (typeof v === 'string') b[k] = v; });
    b.dong_y = !!(f.elements.dong_y && f.elements.dong_y.checked);
    for (const k of ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content']) b[k] = q.get(k) || '';
    nut.disabled = true; bao.textContent = 'Đang gửi';
    fetch(NOI_NHAN, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify(b) })
      .then(r => r.json().then(d => { if (!r.ok) throw new Error(d.loi); f.reset(); bao.textContent = 'Đã nhận thông tin. Chúng tôi sẽ liên hệ sớm.'; }))
      .catch(l => { bao.textContent = l instanceof TypeError ? 'Chưa gửi được, kiểm tra mạng rồi thử lại.' : l.message; })
      .then(() => { nut.disabled = false; });
  });
}
