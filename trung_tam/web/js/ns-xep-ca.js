'use strict';
/* Gợi ý xếp ca: giờ nào khách nhắn nhiều mà thiếu người trực, giờ nào thừa. Chỉ xem, không có nút nào đổi ca ở đây. Mọi con số do máy chủ tính (ns_xep_ca.py) */
(() => {
  const THU = ['', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ nhật'], NGAN = ['', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'];
  const so1 = v => (v || 0).toLocaleString('vi-VN', { maximumFractionDigits: 1 }), gio = g => `${String(g).padStart(2, '0')}:00`;
  /* [1,2,3,4,5] -> "Thứ Hai đến Thứ Sáu"; rời nhau thì kể từng thứ */
  const cacThu = ds => ds.length === 7 ? 'Cả tuần' : ds.length > 2 && ds.at(-1) - ds[0] === ds.length - 1 ? `${THU[ds[0]]} đến ${THU[ds.at(-1)]}` : ds.map(t => ds.length > 2 ? NGAN[t] : THU[t]).join(', ');
  const chuCho = (x, D) => x.lau ? `${fmt.so(x.lau)} trong ${fmt.so(x.cho)} khách phải chờ hơn ${D.phut_lau} phút` : x.cho ? `${fmt.so(x.cho)} khách, không ai chờ quá ${D.phut_lau} phút` : '';
  const chuTruc = n => n ? `${so1(n)} người trực` : 'chưa có ai trực';

  const dong = (g, D) => html`<li class="${g.loai}"><span class="tt ${g.loai === 'thieu' ? 'xau' : 'moi'}">${g.loai === 'thieu' ? `Thêm ${g.it < g.nguoi ? g.it + ' đến ' : ''}${g.nguoi} người` : `Bớt được ${g.nguoi} người`}</span>
    <div><b>${cacThu(g.thu)}, ${gio(g.tu)} đến ${gio(g.den)}</b><small>${[`Khoảng ${so1(g.tin)} tin mỗi giờ, ${chuTruc(g.truc)}`, chuCho(g, D)].filter(Boolean).join('. ')}</small></div></li>`;
  const khoiGoiY = (loai, ten, khong, D) => { const ds = D.goi_y.filter(g => g.loai === loai), DAU = 5;
    return html`<section class="khoi"><div class="khoi-dau"><h2>${ten} ${ds.length ? dem(ds.length) : ''}</h2></div>${ds.length ? html`<ul class="xc-ds">${ds.slice(0, DAU).map(g => dong(g, D))}</ul>
      ${ds.length > DAU ? html`<details class="xc-them"><summary>Xem thêm ${ds.length - DAU} khung giờ</summary><ul class="xc-ds">${ds.slice(DAU).map(g => dong(g, D))}</ul></details>` : ''}` : html`<p class="mo">${khong}</p>`}</section>`; };

  /* Bảng thứ và giờ. Máy tính: giờ nằm ngang; điện thoại: giờ nằm dọc để khỏi tràn, chỉ đổi bằng CSS */
  const chuO = (c, D) => [`${THU[c.thu]}, ${gio(c.gio)} đến ${gio(c.gio + 1)}: khoảng ${so1(c.tin)} tin, ${chuTruc(c.truc)}`, chuCho(c, D)].filter(Boolean).join('. ');
  const bang = D => {
    const co = D.o.filter(c => c.tin >= 1 || c.truc).map(c => c.gio), a = Math.min(...co), b = Math.max(...co), tim = new Map(D.o.map(c => [c.thu + ':' + c.gio, c])), cacGio = Array.from({ length: b - a + 1 }, (_, i) => a + i);
    return html`<section class="khoi"><div class="khoi-dau"><h2>Từng giờ trong tuần</h2></div>
      <p class="chu-giai xc-giai"><span><b>12</b> số tin mỗi giờ</span><span><small>2</small> số người trực</span><span><i class="mau thieu"></i>Thiếu người</span><span><i class="mau thua"></i>Thừa người</span></p>
      <div class="xc-luoi" style="--n:${cacGio.length}">${cacGio.map((g, i) => html`<span class="xc-g" style="--g:${i + 2}">${g}h</span>`)}${[1, 2, 3, 4, 5, 6, 7].map(t => html`<span class="xc-t" style="--t:${t + 1}">${NGAN[t]}</span>${cacGio.map((g, i) => {
        const c = tim.get(t + ':' + g) || { thu: t, gio: g, tin: 0, truc: 0 }, chu = chuO(c, D);
        return html`<button type="button" class="xc-o ${c.loai || ''} ${c.tin || c.truc ? '' : 'rong'}" style="--t:${t + 1};--g:${i + 2}" data-chu="${chu}" title="${chu}" aria-label="${chu}"><b class="so">${c.tin ? so1(Math.round(c.tin)) : ''}</b><small class="so">${c.truc ? so1(c.truc) : ''}</small></button>`; })}`)}</div>
      <p class="mo xc-chu" data-chu-o aria-live="polite">Bấm vào một ô để xem chi tiết.</p></section>`;
  };

  const cachTinh = D => html`<details class="bang-so xc-them"><summary>Cách tính</summary><ul class="xc-cach">
      <li>Chỉ đếm tin khách nhắn vào hộp thư, từ ${fmt.ngay(D.tu)} đến ${fmt.ngay(D.den)}. Tin của cửa hàng, tin tự động và bình luận không tính.</li>
      <li>Mỗi ô lấy số đứng giữa của ${D.tuan} tuần, nên một ngày khách dồn về bất thường không làm lệch.</li>
      <li>Trung bình một người trực đang lo ${so1(D.muc)} tin mỗi giờ. Giờ nào lệch mức này từ một người trở lên thì có gợi ý.</li>
      <li>Người trực gồm sale có quyền Tin nhắn khách và quản lý đang được giao hội thoại: ${D.truc} người. Số người lấy theo ca đang đặt, không trừ người xin nghỉ, ngày lễ.</li>
      <li>Khách chờ là cộng cả ${D.tuan} tuần. ${D.bo ? `Còn ${fmt.so(D.bo)} lượt khách nhắn không thấy trả lời trong 12 giờ, không tính vào đây vì có thể khách chỉ nhắn cảm ơn.` : ''}</li></ul></details>`;
  const luuY = D => [D.it_tin && 'Khách nhắn còn ít, trung bình một người trực chưa tới 1 tin mỗi giờ. Chưa đủ số để so thừa thiếu, chỉ nêu giờ chưa có ai trực.', D.chung && `${D.chung} người trực còn làm ở dự án khác, thực tế có thể ít người hơn.`, D.thieu_hs && `${D.thieu_hs} người có quyền trả lời tin nhưng chưa có hồ sơ nhân viên nên chưa biết ca.`,
    D.page_loi && `${D.page_loi} Page đang không lấy được tin, số tin có thể thấp hơn thật.`].filter(Boolean);
  const than = D => {
    if (D.loi) return html`<div class="khoi">${trong('Chưa lấy được số tin nhắn', D.loi)}</div>`;
    if (!D.co) return html`<div class="khoi">${trong('Dự án này chưa nối tin nhắn khách')}</div>`;
    const nhac = D.du ? luuY(D) : D.page_loi ? [`${D.page_loi} Page đang không lấy được tin.`] : [];
    const khung = nhac.length ? html`<div class="nhac vang xc-nhac">${icon('canh')}<div>${nhac.map(c => html`<p>${c}</p>`)}</div></div>` : '';
    if (!D.du) return html`${khung}<div class="khoi">${trong('Chưa đủ số để gợi ý', `Cần ít nhất ${D.tuan_it} tuần tin nhắn, hiện có ${D.tuan} tuần. Đủ số thì gợi ý tự hiện ở đây.`)}</div>`;
    if (!D.truc) return html`${khung}<div class="khoi">${trong('Chưa có ai trực để so', 'Người trả lời tin cần có hồ sơ nhân viên và ca làm.')}</div>`;
    if (!D.o.some(c => c.tin >= 1 || c.truc)) return html`${khung}<div class="khoi">${trong('Khách nhắn còn ít, chưa có gì để gợi ý')}</div>`;
    return html`${khung}<div class="xc-hai">${khoiGoiY('thieu', 'Giờ thiếu người', D.it_tin ? 'Khách nhắn còn ít, chưa đủ số để so.' : 'Không có giờ nào thiếu người.', D)}${khoiGoiY('thua', 'Giờ thừa người', D.it_tin ? 'Khách nhắn còn ít, chưa đủ số để so.' : 'Không có giờ nào thừa người.', D)}</div>${bang(D)}${cachTinh(D)}`;
  };

  App.page('xep-ca', {
    ten: 'Gợi ý xếp ca', icon: 'dong_ho',
    async render(el, q) {
      const D = await api.get('/tt/api/ns/xep-ca', NS.sach({ ma: q.ma }));
      ve(el, html`<div class="dau"><h1>Gợi ý xếp ca</h1>${D.du_an.length > 1 ? chon('ma', D.du_an.map(d => [d.ma, d.ten]), D.ma, { nhan: 'Dự án' }) : ''}${D.sua_ca && QT ? html`<a class="nut" href="#cham-cong">${icon('sua')}<span>Mở ca làm việc</span></a>` : ''}</div>
        <p class="mo xc-dau">${D.du_an.length > 1 ? '' : `${D.du_an[0].ten}. `}Chỉ là gợi ý, CRM không tự đổi ca của ai.</p>${than(D)}`);
      on(el, 'change', '[name=ma]', s => App.diToi('xep-ca', { ma: s.value }));
      on(el, 'click', '[data-chu]', b => { $$('.xc-o[aria-pressed]', el).forEach(i => i.removeAttribute('aria-pressed')); b.setAttribute('aria-pressed', 'true'); $('[data-chu-o]', el).textContent = b.dataset.chu + '.'; });
    },
  });
})();
