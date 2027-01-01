'use strict';
/* Hóa đơn tự tính. Công thức:
   nhận được = đơn × giá trị × (1 − hoàn); lãi gộp = nhận được × % lãi gộp
   còn lại = lãi gộp − số đơn hoàn × phí mỗi đơn hoàn − tiền quảng cáo
   hòa vốn = 1 / % lãi gộp, chưa tính phí đơn hoàn */
const may = lay('#may'), TEN = { qc: 'Tiền quảng cáo', don: 'Số đơn', gia: 'Giá trị mỗi đơn', hoan: 'Tỷ lệ hoàn', lai: 'Lãi gộp', phi: 'Phí mỗi đơn hoàn' }, PT = ['hoan', 'lai'], TOI_DA = { qc: 5e9, don: 2e4, gia: 5e7, phi: 5e6, hoan: 100, lai: 100 };
const tien = n => (Math.round(n) < 0 ? '−' : '') + soVN(Math.abs(Math.round(n))) + 'đ', le = (n, k = 2) => new Intl.NumberFormat('vi-VN', { maximumFractionDigits: k }).format(n);
const dat = (k, v) => { lay(`[data-g="${k}"]`).textContent = v; }, ghi = (k, v) => { lay(`[data-f="${k}"]`).textContent = v; };

/* Trả về số, hoặc câu lỗi. Tiền và số đơn: dấu chấm, phẩy là ngăn nghìn. Phần trăm: dấu phẩy, chấm là phần lẻ */
function doc(k) {
  const s = may[k].value.replace(/\s|đ|%/g, '');
  if (!s) return `Ô ${TEN[k]} đang trống.`;
  if (/^[-−]/.test(s)) return `${TEN[k]} phải từ 0 trở lên.`;
  const t = PT.includes(k) ? s.replace(',', '.') : s.replace(/[.,]/g, '');
  if (!/^\d+(\.\d+)?$/.test(t)) return `${TEN[k]} chỉ nhận chữ số.`;
  return +t > TOI_DA[k] ? `${TEN[k]} ở đây nhập nhiều nhất ${soVN(TOI_DA[k])}${PT.includes(k) ? '%' : k === 'don' ? ' đơn' : 'đ'}.` : +t;
}
function tinhSo({ qc, don, gia, hoan, lai, phi }) {
  const dt = don * gia, donHoan = don * hoan / 100, tienHoan = dt * hoan / 100, nhan = dt - tienHoan, gop = nhan * lai / 100, tongPhi = donHoan * phi;
  return { dt, donHoan, tienHoan, nhan, gop, tongPhi, con: Math.round(gop - tongPhi - qc), roas: qc ? nhan / qc : null, hv: lai ? 100 / lai : null, toiDa: gop - tongPhi };
}
let cho, daSua = false;
function ve() {
  const v = {}, loi = [];
  for (const k in TEN) { const r = doc(k); const sai = typeof r === 'string'; may[k].setAttribute('aria-invalid', String(sai)); if (sai) loi.push(r); else v[k] = r; }
  lay('#loi').textContent = loi[0] || '';
  const kq = lay('#kq');
  if (loi.length) {
    for (const e of het('[data-g]')) e.textContent = '...';
    for (const e of het('[data-f]')) e.textContent = '';
    kq.dataset.loai = 'cho'; lay('#kq-chu').textContent = 'Chưa đủ số'; lay('#kq-so').textContent = ''; lay('#loi-ket').textContent = loi[0];
    lay('#vua').textContent = lay('#dinh-kq').textContent = 'Chưa đủ số'; veCot(null); return;
  }
  const r = tinhSo(v), chu = r.con > 0 ? 'Lãi' : r.con < 0 ? 'Lỗ' : 'Hòa vốn', so = r.con ? tien(Math.abs(r.con)) : '0đ', gon = r.con ? `${chu} ${so}` : chu;
  dat('dt', tien(r.dt)); ghi('dt', `${soVN(v.don)} đơn × ${tien(v.gia)}`);
  dat('hoan', tien(-r.tienHoan)); ghi('hoan', `${le(v.hoan)}%, tức ${le(r.donHoan, 1)} đơn`);
  dat('nhan', tien(r.nhan)); dat('gop', tien(r.gop)); ghi('gop', `${le(v.lai)}% của doanh thu nhận được`);
  dat('phi', tien(-r.tongPhi)); ghi('phi', `${le(r.donHoan, 1)} đơn × ${tien(v.phi)}`); dat('qc', tien(-v.qc));
  dat('roas', r.roas === null ? 'Không chi' : le(r.roas) + ' đồng'); dat('hv', r.hv === null ? 'Không có' : le(r.hv) + ' đồng');
  kq.dataset.loai = r.con > 0 ? 'lai' : r.con < 0 ? 'lo' : 'hoa'; lay('#kq-chu').textContent = chu; lay('#kq-so').textContent = so;
  kq.classList.toggle('dai', so.length > 12); lay('#giay').classList.toggle('so-lon', r.dt >= 1e10 || v.qc >= 1e9);
  let ket;
  if (!v.qc && !r.dt) ket = 'Chưa chi quảng cáo và chưa có đơn.';
  else if (!r.dt) ket = 'Chưa có đơn nào nên tiền quảng cáo đang là lỗ trọn.';
  else if (!r.nhan) ket = 'Đơn hoàn hết, không còn doanh thu để bù chi phí.';
  else if (!v.lai) ket = 'Lãi gộp bằng 0 thì bán bao nhiêu cũng không bù được tiền quảng cáo.';
  else if (r.con >= 0) ket = v.qc ? `Với số đơn này, tiền quảng cáo tới ${tien(r.toiDa)} thì vẫn chưa lỗ.` : 'Ngày này không tốn tiền quảng cáo.';
  else if (r.toiDa <= 0) ket = 'Phí đơn hoàn đã ăn hết lãi gộp, chưa kể tiền quảng cáo.';
  else if (r.roas >= r.hv) ket = `Trên mức hòa vốn mà vẫn lỗ, vì phí đơn hoàn. Chi từ ${tien(r.toiDa)} trở xuống mới không lỗ.`;
  else ket = `Với số đơn này, chi quảng cáo từ ${tien(r.toiDa)} trở xuống mới không lỗ.`;
  lay('#loi-ket').textContent = ket; lay('#vua').textContent = lay('#dinh-kq').textContent = gon;
  clearTimeout(cho); cho = setTimeout(() => { lay('#doc').textContent = `Còn lại: ${gon}. ${ket}`; }, 700);
  veCot(v.lai, r.roas);
}
may.addEventListener('input', () => { chon = null; daSua = true; for (const e of het('[data-ten-phieu]')) e.textContent = 'Phiếu của anh chị'; ve(); });
may.addEventListener('submit', e => e.preventDefault());
may.addEventListener('focusout', e => { const k = e.target.name, n = k && doc(k); if (typeof n === 'number' && !PT.includes(k)) e.target.value = soVN(n); });
may.addEventListener('focusin', e => e.target.select?.());

/* Cột hòa vốn: cao bằng số đồng phải thu về trên một đồng quảng cáo */
const MUC = [20, 30, 40, 50, 60, 70]; let chon = null, dang = { lai: null, roas: null };
function veCot(lai, roas = dang.roas) {
  dang = { lai, roas };
  /* Mức người xem nhập đứng thành một cột riêng. Lãi gộp quá mỏng thì cột chạm trần, số trên cột vẫn đúng */
  const ds = lai && !MUC.includes(lai) ? [...MUC, lai].sort((a, b) => a - b) : MUC, m = chon ?? lai, tran = Math.max(5, Math.min(10, 100 / (lai || 20)));
  lay('#cot').style.setProperty('--n', ds.length);
  lay('#cot').innerHTML = ds.map(x => `<button type="button" data-m="${x}" aria-pressed="${x === m}" aria-label="Lãi gộp ${le(x)}%, hòa vốn ${le(100 / x)} đồng"><b>${le(100 / x)}</b><i></i><span>${le(x)}%</span></button>`).join('');
  het('#cot i').forEach((e, i) => e.style.setProperty('--c', Math.min(1, 100 / ds[i] / tran)));
  lay('#cot-loi').textContent = !m ? 'Chọn một mức lãi gộp để xem điểm hòa vốn.' : `Lãi gộp ${le(m)}%: chi 1 triệu quảng cáo thì cần thu về khoảng ${tien(Math.round(1e8 / m / 1e3) * 1e3)}.` + (chon === null && roas ? ` ${daSua ? 'Phiếu của anh chị' : 'Phiếu ví dụ'} đang thu ${le(roas)} đồng trên mỗi đồng quảng cáo.` : '');
}
lay('#cot').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; chon = +b.dataset.m; veCot(dang.lai); lay(`[data-m="${chon}"]`).focus(); });

lay('#g-luc').textContent = 'In lúc ' + new Date().toLocaleString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', year: 'numeric' });
ve();
new IntersectionObserver(([e]) => lay('#dinh').classList.toggle('an', e.isIntersecting || e.boundingClientRect.top < 0)).observe(lay('#dang-ky'));
