'use strict';
/* Màn đầu: kéo giờ, từng khách nguội theo số phút chờ. Bật "Có người giữ" thì cùng ngày đó ai cũng được gọi đúng hẹn */
const manDau = lay('.ngay'), oGio = lay('#gio'), nutGat = lay('#gat'), dongKhach = het('.khach li').map(li => ({ li, o: lay('span', li), den: +li.dataset.den, goi: +li.dataset.goi, ai: li.dataset.ai }));
const gioChu = p => `${Math.floor(p / 60)}:${String(p % 60).padStart(2, '0')}`, SO_CHU = ['Chưa', 'Một', 'Hai', 'Ba', 'Bốn', 'Năm', 'Sáu', 'Bảy'];
const lau = p => p < 60 ? `${p} phút` : `${Math.floor(p / 60)} giờ${p % 60 ? ' ' + String(p % 60).padStart(2, '0') : ''}`;
const bac = (x, moc) => moc.filter(m => x >= m).length;
const NGUOI = [60, 105, 165, 240, 330], MAN = [750, 840, 900, 960, 1020]; // phút chờ của khách, giờ của nền màn đầu

function veNgay() {
  const t = +oGio.value, giu = nutGat.getAttribute('aria-checked') === 'true';
  let den = 0, cho = 0, lauNhat = 0;
  for (const k of dongKhach) {
    const xong = giu && t >= k.goi, doi = t - k.den;
    k.li.className = doi < 0 ? 'chua' : xong ? 'xong' : '';
    k.li.dataset.muc = doi < 0 || xong ? 0 : bac(doi, NGUOI);
    k.o.textContent = doi < 0 ? 'chưa tới' : xong ? `${k.ai} gọi ${gioChu(k.goi)}` : doi ? `chờ ${lau(doi)}` : 'vừa tới';
    if (doi >= 0) { den++; if (!xong) { cho++; lauNhat = Math.max(lauNhat, doi); } }
  }
  manDau.classList.toggle('giu', giu);
  manDau.dataset.muc = giu ? 0 : bac(t, MAN);
  lay('#dong-ho').textContent = gioChu(t);
  const ke = !den ? 'Chưa có khách nào để lại số.' : `${SO_CHU[den]} khách để lại số` + (!cho ? ', ai cũng đã được gọi.' : giu ? `, còn ${SO_CHU[cho].toLowerCase()} người đang tới lượt.` : `, chưa ai gọi. Lâu nhất đã chờ ${lau(lauNhat)}.`);
  lay('#ke').textContent = ke;
  oGio.setAttribute('aria-valuetext', `${gioChu(t)}. ${ke}`);
}
let tuChay = 0;
const dung = () => { cancelAnimationFrame(tuChay); tuChay = 0; };
oGio.addEventListener('pointerdown', dung);
oGio.addEventListener('keydown', dung);
oGio.addEventListener('input', veNgay);
nutGat.addEventListener('click', () => { dung(); nutGat.setAttribute('aria-checked', nutGat.getAttribute('aria-checked') !== 'true'); veNgay(); });
/* Lúc mở trang, giờ tự chạy một lần từ 9 tới 12 giờ để thấy khách nguội dần, chạm vào là dừng */
if (!matchMedia('(prefers-reduced-motion:reduce)').matches) {
  const dau = performance.now() + 350;
  const buoc = n => { const p = Math.min(Math.max((n - dau) / 2400, 0), 1); oGio.value = 545 + 175 * p; veNgay(); tuChay = p < 1 ? requestAnimationFrame(buoc) : 0; };
  tuChay = requestAnimationFrame(buoc);
}
veNgay();

/* Câu tính tiền */
const so = id => +lay('#' + id).value.replace(/\D/g, '') || 0;
const GIA_MAX = 1e7;
function veTien() {
  const khach = so('so'), quen = Math.min(so('quen'), khach), ngay = quen * so('gia');
  for (const k of ['so', 'gia', 'quen']) lay('#' + k).style.width = Math.max(k === 'gia' ? 6 : 3, lay('#' + k).value.length) * .64 + 1.1 + 'em';
  const qua = so('gia') > GIA_MAX; lay('#gia').setAttribute('aria-invalid', String(qua));
  if (qua) { lay('#tong').textContent = 'Chưa tính'; lay('#tong').dataset.dai = 0; lay('#ngay').textContent = `Tiền quảng cáo cho một số nhập nhiều nhất ${soVN(GIA_MAX)} đ.`; return; }
  lay('#tong').textContent = soVN(ngay * 26) + ' đ';
  lay('#tong').dataset.dai = ngay * 26 >= 1e10 ? 2 : ngay * 26 >= 1e8 ? 1 : 0;
  lay('#ngay').textContent = `${soVN(ngay)} đ mỗi ngày` + (so('quen') > khach ? '. Số chưa gọi đang lớn hơn số khách, tính theo số khách.' : '');
  const cham = Math.min(khach, 60), lanh = khach ? Math.round(quen / khach * cham) : 0;
  lay('#cham').innerHTML = Array.from({ length: cham }, (_, i) => `<i${i >= cham - lanh ? ' class="q"' : ''}></i>`).join('');
  lay('#cham-ti').textContent = khach > 60 ? `60 chấm chia theo tỷ lệ của ${soVN(khach)} khách` : '';
}
lay('#cau').addEventListener('input', veTien);
lay('#cau').addEventListener('submit', e => e.preventDefault());
lay('#gia').addEventListener('change', e => { e.target.value = soVN(so('gia')); veTien(); });
veTien();

/* Nút dính dưới màn điện thoại: ẩn khi nút màn đầu hoặc mẫu đăng ký đang hiện */
const thay = new Set(), dinh = lay('.dinh');
const nhin = new IntersectionObserver(ds => { for (const d of ds) thay[d.isIntersecting ? 'add' : 'delete'](d.target); dinh.hidden = thay.size > 0; });
[lay('.keo'), lay('.loi .nut'), lay('#dang-ky')].forEach(e => nhin.observe(e));
