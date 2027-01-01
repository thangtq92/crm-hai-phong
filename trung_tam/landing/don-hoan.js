'use strict';
/* Bốn phiếu ví dụ, tên và số đặt ra. nen: gọi trước, gửi được, hay khách mới chưa có gì để xét. Cách xét theo loi/crm/don_xl.py, don_chan.py */
const PHIEU = [
  { tinh: 'Nam Định', ma: 'VD 0001 2214', ten: 'Anh Tuấn', dc: 'Số 18 đường Mẫu, phường Mẫu, Nam Định', hang: 'Áo khoác dù, 1 cái', thu: 420000, ghi: 'Giao giờ hành chính', nhan: 1, hoan: 3, huy: 0, nen: 'goi', dau: 'Gọi trước', cau: 'Phiếu nhìn bình thường, mà khách đã hoàn 3 trên 4 đơn. Gọi xác nhận rồi hãy gửi.' },
  { tinh: 'Lai Châu', ma: 'VD 0002 7360', ten: 'Chị Mai', dc: 'Xóm 3, xã Mẫu, Lai Châu', hang: 'Nồi đất, 2 cái', thu: 380000, ghi: 'Nhà xa đường lớn, gọi trước khi tới', nhan: 5, hoan: 0, huy: 0, nen: 'gui', dau: 'Gửi được', cau: 'Nhà xa, trông dễ hoàn. Thật ra là khách quen, nhận đủ 5 đơn.' },
  { tinh: 'Cần Thơ', ma: 'VD 0003 5108', ten: 'Chị Thu', dc: 'Số 7 hẻm Mẫu, phường Mẫu, Cần Thơ', hang: 'Son dưỡng, 3 thỏi', thu: 297000, ghi: 'Không có', nhan: 1, hoan: 0, huy: 3, nen: 'goi', dau: 'Gọi trước', cau: 'Chưa hoàn lần nào, nhưng đã hủy 3 đơn. Hỏi lại cho chắc rồi hãy gói.' },
  { tinh: 'Hà Nội', ma: 'VD 0004 9926', ten: 'Anh Long', dc: 'Số 52 ngõ Mẫu, phường Mẫu, Hà Nội', hang: 'Máy xay, 1 cái', thu: 1250000, ghi: 'Cho xem hàng', nhan: 0, hoan: 0, huy: 0, nen: '', dau: 'Khách mới', cau: 'Khách mới, chưa có gì để xét. CRM không đoán thay. Đơn nhiều tiền thì anh chị nên tự gọi.' },
];
let thu = 0, trung = 0;
const nhe = matchMedia('(prefers-reduced-motion:reduce)').matches;
const cuon = () => lay('.chong').scrollIntoView({ block: 'start', behavior: nhe ? 'auto' : 'smooth' }); // màn hẹp: phiếu và lịch sử cùng nằm trong một màn
const phieu = lay('#phieu'), tra = lay('#tra'), dongDau = lay('#dong'), nutTiep = lay('#tiep'), nutChon = het('.xe button');
const CHU = { tinh: 'p-tinh', ma: 'p-ma', ten: 'p-ten', dc: 'p-dc', hang: 'p-hang', ghi: 'p-ghi' };

function vach(ma) { // vạch giả sinh từ mã phiếu, không quét được
  let x = 0, s = '', h = 7;
  for (let i = 0; x < 236; i++) { h = (h * 31 + ma.charCodeAt(i % ma.length)) % 97; const r = 1 + h % 4; if (i % 2 === 0) s += `<rect x="${x}" width="${r}" height="60"/>`; x += r + (i % 2 ? .6 : 0); }
  return s;
}
function bay() { // bày phiếu mới, che lịch sử
  const p = PHIEU[thu];
  for (const k in CHU) lay('#' + CHU[k]).textContent = p[k];
  lay('#p-thu').textContent = soVN(p.thu) + ' đ';
  lay('#p-vach').innerHTML = vach(p.ma);
  lay('#p-so').textContent = `Phiếu ví dụ ${thu + 1} trên ${PHIEU.length}`;
  for (const k of ['nhan', 'hoan', 'huy']) { const o = lay('#l-' + k); o.textContent = '?'; o.parentElement.classList.remove('co'); }
  tra.dataset.kin = '';
  lay('#ket').textContent = 'Chọn một nút trên phiếu để lật phần này.';
  dongDau.hidden = nutTiep.hidden = true;
  for (const n of nutChon) { n.disabled = false; n.removeAttribute('aria-pressed'); }
}
for (const n of nutChon) n.addEventListener('click', () => {
  const p = PHIEU[thu], dung = p.nen && n.dataset.chon === p.nen, cuoi = thu === PHIEU.length - 1;
  if (dung) trung++;
  for (const k of ['nhan', 'hoan', 'huy']) { const o = lay('#l-' + k); o.textContent = p[k]; o.parentElement.classList.toggle('co', k !== 'nhan' && p[k] > 1); }
  delete tra.dataset.kin;
  dongDau.textContent = p.dau; dongDau.classList.toggle('den', p.nen !== 'goi'); dongDau.hidden = false;
  lay('#ket').textContent = p.cau + (cuoi ? ` Ba phiếu có lịch sử, anh chị chọn khớp ${trung} phiếu.` : '');
  nutTiep.textContent = cuoi ? 'Xem lại từ đầu' : 'Lật phiếu tiếp theo'; nutTiep.hidden = false;
  if (innerWidth < 1000) cuon();
  nutTiep.focus({ preventScroll: true }); // nút vừa bấm bị khóa, đưa con trỏ bàn phím tới nút kế
  for (const m of nutChon) { m.disabled = true; m.setAttribute('aria-pressed', m === n); }
});
nutTiep.addEventListener('click', () => {
  thu = (thu + 1) % PHIEU.length; if (!thu) trung = 0;
  const xong = () => { bay(); phieu.classList.replace('bay', 'vao'); phieu.offsetWidth; phieu.classList.remove('vao'); nutChon[0].focus({ preventScroll: true }); };
  phieu.classList.add('bay'); setTimeout(xong, nhe ? 0 : 300);
  if (innerWidth < 1000) cuon();
});
bay();

/* Biên lai tự tính */
const so = id => +lay('#' + id).value.replace(/\D/g, '') || 0;
const TOI_DA = { di: 1e7, ve: 1e7, goi: 1e7, don: 1e4 };
lay('#bien').addEventListener('input', () => {
  const qua = Object.keys(TOI_DA).filter(k => so(k) > TOI_DA[k]), k = qua[0], tong = lay('#tong');
  for (const i in TOI_DA) lay('#' + i).setAttribute('aria-invalid', String(qua.includes(i)));
  lay('#b-loi').textContent = k ? `Ô này nhập nhiều nhất ${soVN(TOI_DA[k])} ${k === 'don' ? 'đơn' : 'đ'}.` : '';
  tong.textContent = k ? 'Chưa tính' : soVN((so('di') + so('ve') + so('goi')) * so('don')) + ' đ';
  tong.classList.toggle('dai', tong.textContent.length > 13);
});
lay('#bien').addEventListener('change', e => { e.target.value = soVN(so(e.target.id)); });
lay('#bien').addEventListener('submit', e => e.preventDefault());

/* Nút dính dưới màn điện thoại: ẩn khi đang soi phiếu hoặc mẫu đăng ký đang hiện */
const thay = new Set(), dinh = lay('.dinh');
const nhin = new IntersectionObserver(ds => { for (const d of ds) thay[d.isIntersecting ? 'add' : 'delete'](d.target); dinh.hidden = thay.size > 0; });
[lay('.ban'), lay('#dang-ky')].forEach(e => nhin.observe(e));
