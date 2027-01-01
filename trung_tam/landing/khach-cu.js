'use strict';
/* Lịch bloc: mốc chép từ trung_tam/linh_vuc.py (my_pham, me_be, thuc_pham, lam_dep, thoi_trang, suc_khoe). Đổi mốc ở đó thì sửa theo ở đây.
   Mỗi mốc: [ngày, việc, câu nhắn ví dụ] */
const LICH = {
  my_pham: ['Mỹ phẩm', 'nhận hàng', [
    [0, 'Hướng dẫn dùng', 'Chị [tên] nhận kem chưa ạ? Tối rửa mặt xong chị lấy một lượng bằng hạt đậu thôi nhé.'],
    [7, 'Hỏi trải nghiệm tuần đầu', 'Chị dùng được một tuần rồi, da có khô hay châm chích chỗ nào không ạ?'],
    [25, 'Hỏi lượng còn', 'Hũ kem của chị còn nhiều không ạ? Còn ít thì em gửi sớm cho khỏi đứt ngày.'],
    [40, 'Mời mua tiếp', 'Lần trước chị hợp loại da khô. Em gửi lại đúng loại đó cho chị nhé?']]],
  me_be: ['Mẹ và bé', 'nhận hàng', [
    [0, 'Hướng dẫn dùng', 'Mẹ [tên] nhận tã rồi ạ? Mẹ dán hai bên đều nhau cho bé đỡ hằn đùi nhé.'],
    [7, 'Hỏi bé dùng hợp không', 'Bé mặc tã mới một tuần rồi, có chỗ nào hăm hay chật không mẹ?'],
    [20, 'Hỏi lượng còn', 'Nhà mình còn mấy bịch ạ? Bé lên cân rồi thì em xem lại size giúp mẹ.'],
    [30, 'Mời mua tiếp', 'Em chuẩn bị đơn như tháng trước cho bé nhé? Mẹ báo cân nặng mới giúp em.']]],
  thuc_pham: ['Thực phẩm', 'nhận hàng', [
    [0, 'Dặn cách bảo quản', 'Trà mở túi rồi anh kẹp kín, để chỗ khô giúp em. Đừng để gần bếp anh nhé.'],
    [3, 'Hỏi có ngon không', 'Anh pha thử chưa ạ? Nếu thấy chát thì anh bớt thời gian ngâm lại chút.'],
    [15, 'Hỏi lượng còn', 'Nhà mình uống tới đâu rồi anh? Còn ít thì em giữ phần mẻ tới cho.'],
    [30, 'Mời mua tiếp', 'Mẻ mới về rồi ạ. Em gửi loại anh uống lần trước nhé?']]],
  lam_dep: ['Spa, làm đẹp', 'làm buổi đầu', [
    [0, 'Dặn cách chăm tại nhà', 'Tối nay chị chỉ rửa mặt bằng nước ấm thôi nhé, mai hãy trang điểm lại.'],
    [3, 'Hỏi cảm nhận sau buổi làm', 'Da chị mấy hôm nay thấy sao ạ? Có chỗ nào đỏ thì chụp em xem.'],
    [20, 'Nhắc lịch buổi tới', 'Sắp tới buổi sau của chị rồi. Chiều thứ Năm hay sáng thứ Bảy tiện hơn ạ?'],
    [45, 'Mời gói tiếp theo', 'Chị làm gần xong gói rồi. Hôm tới em soi da lại rồi mình bàn bước sau nhé?']]],
  thoi_trang: ['Thời trang', 'nhận hàng', [
    [0, 'Báo đơn, dặn cách giặt', 'Váy của chị tới rồi ạ. Lần đầu chị giặt riêng, lộn trái giúp em nhé.'],
    [3, 'Hỏi vừa size không', 'Chị mặc thử chưa ạ? Phần eo có vừa không để em ghi lại số đo cho lần sau.'],
    [15, 'Gợi ý phối thêm', 'Váy be lần trước đi với áo khoác ngắn này hợp lắm. Em gửi ảnh chị xem nhé?'],
    [45, 'Báo mẫu mới', 'Có mẫu mới đúng kiểu chị hay mặc, còn size của chị. Em gửi chị xem trước nhé?']]],
  suc_khoe: ['Dược, sức khỏe', 'nhận hàng', [
    [0, 'Dặn cách dùng', 'Bác nhận hàng chưa ạ? Cách dùng có ghi trên nhãn, chỗ nào chưa rõ bác gọi cháu.'],
    [7, 'Hỏi dùng có hợp không', 'Bác dùng một tuần rồi, trong người có thấy gì khác lạ không ạ?'],
    [25, 'Hỏi lượng còn', 'Hộp của bác còn nhiều không ạ? Bác đang uống thuốc gì mới thì báo cháu biết với.'],
    [45, 'Mời mua tiếp', 'Bác có muốn dùng tiếp không ạ? Cần hỏi bác sĩ trước thì cháu đợi, bác đừng vội.']]],
};
const THU = ['Chủ nhật', 'Thứ hai', 'Thứ ba', 'Thứ tư', 'Thứ năm', 'Thứ sáu', 'Thứ bảy'];
const hai = n => String(n).padStart(2, '0'), ngayVN = d => `${hai(d.getDate())}/${hai(d.getMonth() + 1)}/${d.getFullYear()}`;
const sau = n => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + n); return d; };
const it = matchMedia('(prefers-reduced-motion:reduce)').matches;
const bloc = lay('#bloc'), tren = lay('.tren', bloc), duoi = lay('.duoi', bloc), nutXe = lay('#xe'), hangMoc = lay('#moc-nut');
/* Mở ra ở tờ thứ ba: lúc hàng sắp hết, tờ hay bị quên nhất */
const DAU = 2;
let nganh = 'my_pham', vt = DAU;

/* Ngày rơi vào Chủ nhật thì số màu đỏ, như lịch bloc thật */
function veTo(el, i) {
  const [ten, goc, moc] = LICH[nganh], [n, viec, cau] = moc[i], d = sau(n);
  el.classList.toggle('cn', d.getDay() === 0);
  el.innerHTML = `<div class="to-dau"><span>${ten}</span><span>Tờ ${i + 1} trong ${moc.length}</span></div>
    <p class="ngay"><small>Ngày thứ</small><b>${n}</b></p><p class="viec">${viec}</p><p class="nhan">${cau}</p>
    <div class="to-chan"><span>Nếu ${goc} hôm nay</span><span>${THU[d.getDay()]}, ${ngayVN(d)}</span></div>`;
}
function ve() {
  const moc = LICH[nganh][2], cuoi = vt === moc.length - 1;
  veTo(tren, vt); veTo(duoi, cuoi ? 0 : vt + 1);
  bloc.style.setProperty('--con', moc.length - vt);
  bloc.classList.toggle('da-xe', vt > 0);
  nutXe.textContent = cuoi ? 'Treo lịch mới' : 'Xé tờ này';
  hangMoc.innerHTML = moc.map(([n], i) => `<button type="button" data-i="${i}" aria-pressed="${i === vt}" aria-label="Ngày ${n}">${n}</button>`).join('');
}
/* Tờ cũ rơi xuống, tờ sau đã nằm sẵn bên dưới. tu: vị trí tay đang kéo */
function xe(tu = { x: 0, y: 0 }) {
  if (!it && tren.animate) {
    const roi = tren.cloneNode(true), huong = tu.x < 0 ? -1 : 1;
    roi.removeAttribute('aria-live'); roi.setAttribute('aria-hidden', 'true'); roi.classList.add('roi'); roi.style.transform = '';
    bloc.append(roi);
    roi.animate([
      { transform: keo(tu.x, tu.y), opacity: 1, easing: 'cubic-bezier(.3,0,.6,1)' },
      { transform: `translate(${tu.x + huong * 50}px,${tu.y + 30}px) rotate(${huong * 9}deg)`, opacity: 1, offset: .35, easing: 'cubic-bezier(.5,0,.9,.6)' },
      { transform: `translate(${tu.x + huong * 170}px,${innerHeight * .8}px) rotate(${huong * 34}deg)`, opacity: 0 }], { duration: 720 }).onfinish = () => roi.remove();
  }
  vt = (vt + 1) % LICH[nganh][2].length; ve();
}
const keo = (x, y) => `translate(${x}px,${y}px) rotate(${x / 26}deg)`;

lay('#nganh').innerHTML = Object.entries(LICH).map(([k, v]) => `<label><input type="radio" name="nganh" value="${k}"${k === nganh ? ' checked' : ''}><span>${v[0]}</span></label>`).join('');
lay('#nganh').addEventListener('change', e => {
  nganh = e.target.value; vt = DAU; ve();
  const o = lay('#ld-nhu_cau'); if (o) o.selectedIndex = Object.keys(LICH).indexOf(nganh);
});
hangMoc.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { vt = +b.dataset.i; ve(); lay(`[data-i="${vt}"]`, hangMoc).focus(); } });
nutXe.addEventListener('click', () => xe());

let dau = null, tay = { x: 0, y: 0 };
tren.addEventListener('pointerdown', e => { if (e.button) return; dau = { x: e.clientX, y: e.clientY }; tay = { x: 0, y: 0 }; tren.setPointerCapture(e.pointerId); });
tren.addEventListener('pointermove', e => { if (!dau) return; tay = { x: e.clientX - dau.x, y: Math.max(0, e.clientY - dau.y) * .6 }; tren.style.transform = keo(tay.x, tay.y); });
const tha = nhan => {
  if (!dau) return; dau = null;
  const di = Math.hypot(tay.x, tay.y), tu = tay; tay = { x: 0, y: 0 }; tren.style.transform = '';
  if (nhan && (di > 60 || di < 5)) xe(tu);
};
tren.addEventListener('pointerup', () => tha(true)); tren.addEventListener('pointercancel', () => tha(false));
ve();

/* Phép tính gọi hết một vòng. Mỗi ô là một ngày làm việc, nghỉ Chủ nhật */
const oT = ['khach', 'nguoi', 'cuoc'].map(k => lay('#t-' + k)), MAX_O = 100;
const doc = o => { const s = o.value.replace(/[.\s,]/g, ''); return /^\d+$/.test(s) ? +s : NaN; };
function tinh() {
  const ten = ['số khách', 'số người', 'số cuộc mỗi ngày'], so = oT.map(doc), sai = so.findIndex(n => !(n > 0)), bao = lay('#t-bao'), luoi = lay('#t-o');
  oT.forEach((o, i) => { o.setAttribute('aria-invalid', String(!(so[i] > 0))); o.style.width = Math.max(2, o.value.length + .6) + 'ch'; });
  if (sai >= 0) { lay('#t-so').textContent = '?'; bao.textContent = `Ô ${ten[sai]} cần một số nguyên lớn hơn 0.`; luoi.innerHTML = ''; return; }
  const n = Math.ceil(so[0] / (so[1] * so[2])); lay('#t-so').textContent = soVN(n); lay('#t-so').dataset.dai = n > 99999 ? 2 : n > 999 ? 1 : 0;
  if (n > 3000) bao.textContent = 'Quá dài để gọi hết một vòng. Cần chọn nhóm khách nên gọi trước.';
  else {
    const d = sau(0); let con = n;
    for (;;) { if (d.getDay()) con--; if (con <= 0) break; d.setDate(d.getDate() + 1); }
    bao.textContent = n === 1 ? 'Một ngày là gọi xong. Việc còn lại là gọi đúng lúc.' : `Bắt đầu hôm nay, nghỉ Chủ nhật, tới ${ngayVN(d)} mới gọi xong người cuối. Vì vậy gọi ai trước quan trọng hơn gọi cho hết.`;
  }
  luoi.innerHTML = Array.from({ length: Math.min(n, MAX_O) }, (_, i) => `<i>${i + 1}</i>`).join('') + (n > MAX_O ? `<em>và ${soVN(n - MAX_O)} ngày nữa</em>` : '');
}
oT.forEach(o => { o.addEventListener('input', tinh); o.addEventListener('blur', () => { const n = doc(o); if (n > 0) { o.value = soVN(n); tinh(); } }); });
tinh();

/* Nút dính: ẩn khi mẫu đăng ký đang hiện hoặc đã cuộn qua */
new IntersectionObserver(([e]) => lay('#dinh').classList.toggle('an', e.isIntersecting || e.boundingClientRect.top < 0)).observe(lay('#dang-ky'));
