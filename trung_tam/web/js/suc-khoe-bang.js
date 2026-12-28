/* Ba ô Lượt trả lời tốt, Lượt bị từ chối, Dữ liệu đã gửi đi: bấm mở bảng số liệu từng giờ. Dùng: skBang(loai, ky, laChu) */
window.skBang = (loai, ky, laChu) => {
  const TEN = { tot: 'Lượt trả lời tốt', tu_choi: 'Lượt bị từ chối', gui: 'Dữ liệu đã gửi đi' }, KY = { 1: '24 giờ qua', 7: '7 ngày qua', 30: '30 ngày qua' };
  const nang = n => n >= 2 ** 30 ? (n / 2 ** 30).toFixed(1).replace('.', ',') + ' GB' : n >= 2 ** 20 ? (n / 2 ** 20).toFixed(1).replace('.', ',') + ' MB' : fmt.so(Math.ceil(n / 1024)) + ' KB';
  const gio = s => html`${s.slice(11, 13)} giờ <small class="mo">${fmt.ngayNgan(s.slice(0, 10))}</small>`, luot = r => r.tot + r.tu_choi + r.hong, pt = (a, b) => b ? (a / b * 100).toFixed(1).replace('.', ',').replace(',0', '') + '%' : '–';
  const so = (nhan, v, lop = '') => html`<td class="so ${lop}" data-nhan="${nhan}">${v}</td>`, dau = (...c) => html`<thead><tr>${c.map((t, i) => html`<th class="${i && t !== 'Lý do' ? 'so' : ''}">${t}</th>`)}</tr></thead>`;
  const BANG = {
    tot: ds => html`${dau('Giờ', 'Trả lời tốt', 'Bị hỏng', 'Tỷ lệ hỏng')}<tbody>${ds.map(r => html`<tr><td class="dau-the">${gio(r.gio)}</td>${so('Trả lời tốt', fmt.so(r.tot))}${so('Bị hỏng', fmt.so(r.hong), r.hong ? 'qua-han' : '')}${so('Tỷ lệ hỏng', pt(r.hong, r.tot + r.hong))}</tr>`)}</tbody>`,
    tu_choi: ds => html`${dau(...['Giờ', 'Bị từ chối', laChu && 'Lý do'].filter(Boolean))}<tbody>${ds.map(r => { const con = r.tu_choi - (r.ly_do || []).reduce((a, v) => a + v[1], 0); return html`<tr><td class="dau-the">${gio(r.gio)}</td>${so('Bị từ chối', fmt.so(r.tu_choi))}${laChu ? html`<td data-nhan="Lý do" class="sk-ly-do">${[...r.ly_do, ...(con > 0 ? [['Lý do khác', con]] : [])].map(([t, n]) => html`<span>${t} <b class="so">${fmt.so(n)}</b></span>`)}</td>` : ''}</tr>`; })}</tbody>`,
    gui: ds => html`${dau('Giờ', 'Đã gửi đi', 'Số lượt', 'Mỗi lượt nặng')}<tbody>${ds.map(r => html`<tr><td class="dau-the">${gio(r.gio)}</td>${so('Đã gửi đi', nang(r.byte))}${so('Số lượt', fmt.so(luot(r)))}${so('Mỗi lượt nặng', luot(r) ? nang(r.byte / luot(r)) : '–')}</tr>`)}</tbody>`,
    chuc_nang: ds => html`${dau('Chức năng', 'Bị từ chối', 'Số người', 'Lần cuối')}<tbody>${ds.map(r => html`<tr><td class="dau-the" title="${r.duong}">${skTen(r.duong.replace(' /tt/', ' /'))}</td>${so('Bị từ chối', fmt.so(r.lan))}${so('Số người', fmt.so(r.nguoi))}${so('Lần cuối', gio(r.cuoi))}</tr>`)}</tbody>`
  };
  const GIAI = { tot: 'Mỗi dòng là một giờ. Bị hỏng là máy chủ không trả lời được.', tu_choi: 'Mỗi dòng là một giờ.', gui: 'Mỗi dòng là một giờ, tính cả trang, ảnh và tệp tải về.', chuc_nang: 'Người đã đăng nhập mở phần chưa có quyền. Lượt từ người lạ không nằm ở bảng này.' };
  let cach = 'gio', trang = 1, moi = 10, lan = 0;
  const m = App.modal({ tieuDe: `${TEN[loai]}, ${KY[ky]}`, huongDan: 'suc-khoe', keo: true, than: html`<div class="sk-bang">${loai === 'tu_choi' && laChu ? html`<div class="tab" role="group" aria-label="Cách xem"><button type="button" data-cach="gio" aria-pressed="true">Theo giờ</button><button type="button" data-cach="chuc_nang" aria-pressed="false">Theo chức năng</button></div>` : ''}<p class="mo" data-giai></p><div data-bang aria-live="polite"><p class="mo">Đang tải</p></div></div>` });
  const tai = async () => {
    const n = ++lan, o = $('[data-bang]', m), k = cach === 'gio' ? loai : cach; ve($('[data-giai]', m), GIAI[k]);
    let d; try { d = await api.get('/tt/api/suc-khoe/bang?' + new URLSearchParams({ loai, ky, cach, trang, moi })); } catch (e) { if (n === lan) ve(o, html`<p class="qua-han">${e.message}</p>`); return; }
    if (n === lan) ve(o, d.ds.length ? html`<div class="bang the">${phanTrang({ tong: d.tong, trang, moi })}<table>${BANG[k](d.ds)}</table></div>` : trong('Chưa có số nào', 'Trong khoảng thời gian này chưa ghi được lượt nào.'));
  };
  on(m, 'click', '[data-trang]', b => { trang = +b.dataset.trang; tai(); });
  on(m, 'change', '[name=moi]', b => { moi = +b.value; trang = 1; tai(); });
  on(m, 'click', '[data-cach]', b => { cach = b.dataset.cach; trang = 1; $$('[data-cach]', m).forEach(n => n.setAttribute('aria-pressed', String(n === b))); tai(); });
  tai();
};
