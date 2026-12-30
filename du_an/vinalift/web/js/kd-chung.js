'use strict';
/* Phần dùng chung của màn Kinh doanh (Vinalift): danh mục do máy chủ khai, nhãn bước, tiền nhiều loại, cảnh báo, giờ bên khách */
const Kd = (() => {
  let k = null;
  const MAU = ['xam', 'xanh', 'cam', 'tim', 'la', 'do', 'xam'], MAU_G = ['cam', 'la', 'do', 'xam'], MAU_BG = ['xam', 'cam', 'xanh', 'la', 'do'];
  const nap = async () => k ||= await api.get('/api/dv/kd/khai');
  const buoc = i => html`<span class="mk-tt ${MAU[i]}">${k.buoc[i]}</span>`;
  const so1 = (n, le = 1) => n.toLocaleString('vi-VN', { maximumFractionDigits: le });
  /* Số lớn viết gọn: 12,5 tỷ, 800 triệu */
  const gon = n => n == null ? '' : n >= 1e9 ? so1(n / 1e9) + ' tỷ' : n >= 1e6 ? so1(n / 1e6) + ' triệu' : fmt.so(n) + 'đ';
  const tien = (n, te = 'VND') => n == null ? html`<span class="mo">Chưa có giá</span>` : html`<span class="so">${te === 'VND' ? gon(n) : `${so1(n)} ${te}`}</span>`;
  const giaTri = h => !k.quyen.tien ? '' : html`${tien(h.gia_tri, h.tien_te)}${h.gia_tri != null && h.tien_te !== 'VND' ? html`<small class="mo">${h.vnd == null ? 'Chưa có tỷ giá' : `khoảng ${gon(h.vnd)}`}</small>` : ''}`;
  const canh = (ds, n = 2) => html`${ds.slice(0, n).map(c => html`<em class="mk-co ${c.m}">${c.t}</em>`)}${ds.length > n ? html`<em class="mk-co">thêm ${ds.length - n}</em>` : ''}`;
  const ngay = s => s ? fmt.ngay(s) : html`<span class="mo">Chưa đặt</span>`;
  /* Mã nước đã chọn ở hồ sơ, chưa chọn thì dò theo tên nước marketing đã ghi */
  const boDau = s => (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase().trim();
  const nuoc = (ma, ten) => k.nuoc[ma] || Object.values(k.nuoc).find(n => boDau(n.ten) === boDau(ten)) || null;
  const gioKhach = n => {
    const d = new Date(), o = (x, t) => new Intl.DateTimeFormat('en-US', { timeZone: n.mui, ...x }).format(d), gio = new Intl.DateTimeFormat('vi-VN', { timeZone: n.mui, hour: '2-digit', minute: '2-digit', hour12: false }).format(d);
    const thu = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(o({ weekday: 'short' })), h = +gio.slice(0, 2), nghi = n.nghi.includes(thu), lam = !nghi && h >= 8 && h < 17;
    return { gio, lam, chu: nghi ? 'ngày nghỉ bên khách' : lam ? 'đang giờ làm việc' : 'ngoài giờ làm việc' };
  };
  const oChu = (ten, v = '', dai = 200, them = {}) => html`<input name="${ten}" maxlength="${dai}" autocomplete="off" inputmode="${them.so ? 'decimal' : 'text'}" placeholder="${them.goi || ''}" value="${v ?? ''}">`;
  const oDai = (ten, v = '', dai = 2000, dong = 3) => html`<textarea name="${ten}" rows="${dong}" maxlength="${dai}">${v || ''}</textarea>`;
  const oLink = (ten, v = '') => html`<input name="${ten}" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${v || ''}">`;
  /* Ô tiền: gõ tới đâu thêm dấu chấm tới đó để khỏi đếm số không */
  const oTien = (ten, v) => html`<input name="${ten}" data-tien inputmode="numeric" maxlength="20" autocomplete="off" value="${v == null ? '' : fmt.so(v)}">`;
  const ganTien = d => on(d, 'input', '[data-tien]', i => { const s = i.value.replace(/\D/g, ''); i.value = s ? fmt.so(s) : ''; });
  const doi = o2 => Object.entries(o2), gui = (duong, b) => api.post('/api/dv/kd' + duong, b);
  return { nap, k: () => k, MAU, MAU_G, MAU_BG, buoc, gon, tien, giaTri, canh, ngay, nuoc, gioKhach, oChu, oDai, oLink, oTien, ganTien, doi, gui, so1 };
})();
