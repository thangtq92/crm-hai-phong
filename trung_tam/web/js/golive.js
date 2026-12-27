'use strict';
/* Lịch sử Golive: một thẻ của màn Sức khỏe hệ thống (suc-khoe.js gọi). Tổng quan trước, bấm một bản mới ra chi tiết */
const GL_NHOM = [['moi', 'Cập nhật', 'them', 'tot'], ['sua', 'Đã sửa lỗi', 'xong', 'xanh'], ['ton', 'Lỗi chưa sửa', 'canh', 'hong'], ['nguy', 'Cần lưu ý', 'chuong', 'cho']];
const skThe = dang => html`<div class="tab sk-the" role="group" aria-label="Phần xem">${[['', 'Tình trạng'], ['golive', 'Lịch sử Golive']].map(([k, t]) => html`<button type="button" data-the-sk="${k}" aria-pressed="${k === dang}">${t}</button>`)}</div>`;
const skDoiThe = el => on(el, 'click', '[data-the-sk]', b => App.diToi('suc-khoe', b.dataset.theSk ? { the: b.dataset.theSk } : {}));
const veGolive = async (el, q) => {
  const { ds } = await api.get('/tt/api/golive'), nay = ds[0];
  const ngay = b => { const m = b.luc.match(/^(\d+)\/(\d+)\/(\d+)/); return m ? `${m[3]}-${m[2]}-${m[1]}` : ''; }, tuan = ds.filter(b => ngay(b) > congNgay(homNay(), -7));
  const tong = (d, k) => d.reduce((a, b) => a + b[k].length, 0);
  ve(el, html`<div class="dau"><div><h1>Sức khỏe hệ thống</h1><p class="mo">Mỗi lần đưa bản mới lên trang chính được ghi lại ở đây</p></div></div>${skThe('golive')}
    ${nay ? html`<div class="gl-tren"><section class="gl-nay"><small>Đang chạy</small><b>Bản ${nay.so}</b><p>${nay.tom}</p><span>Lên lúc ${nay.luc}</span></section>
      ${[[tuan.length, 'lần lên trong 7 ngày'], [tong(tuan, 'moi'), 'cập nhật trong 7 ngày'], [tong(tuan, 'sua'), 'lỗi đã sửa trong 7 ngày'], [ds.length, 'bản từ trước tới nay']].map(([n, t]) => html`<div class="gl-so"><b class="so">${fmt.so(n)}</b><span>${t}</span></div>`)}</div>
    <div class="gl-loc"><input type="search" data-tim placeholder="Tìm: Msmile, đơn hàng, 3.4..." aria-label="Tìm trong lịch sử Golive" autocomplete="off"><div class="tab" role="group" aria-label="Loại">${[['', 'Tất cả'], ...GL_NHOM].map(([k, t]) => html`<button type="button" data-loai="${k}" aria-pressed="${String(!k)}">${t}</button>`)}</div></div>
    <div class="bang the" data-bang></div>` : trong('Chưa có lịch sử Golive', 'Lịch sử hiện sau lần đưa bản mới lên kế tiếp.')}`);
  skDoiThe(el);
  if (!nay) return;
  let loai = '', tim = '';
  const khop = t => !tim || boDau(t).includes(tim);
  /* Đang lọc theo loại hoặc tìm chữ thì hiện luôn các dòng khớp dưới tên bản, không phải mở từng bản */
  const dong = b => loai || tim ? GL_NHOM.filter(([k]) => !loai || k === loai).flatMap(([k, , , m]) => b[k].filter(t => khop(t) || khop(b.so) || khop(b.tom)).map(t => [t, m])) : [];
  const bang = trang_ => html`<table><thead><tr><th>Phiên bản</th><th>Lên lúc</th><th>Nội dung chính</th><th>Gồm có</th></tr></thead><tbody>${trang_.map(b => html`<tr><td class="dau-the"><button type="button" class="sl-ten" data-mo="${ds.indexOf(b)}"><b>${b.so}</b></button>${b === nay ? html` <span class="nhan tot">Đang chạy</span>` : ''}</td>
    <td class="gl-luc" data-nhan="Lên lúc">${b.luc}</td><td class="gl-tom"><button type="button" class="sl-ten" data-mo="${ds.indexOf(b)}">${b.tom || 'Xem chi tiết'}</button>${dong(b).length ? html`<ul>${dong(b).slice(0, 4).map(([t, m]) => html`<li class="${m}">${t}</li>`)}${dong(b).length > 4 ? html`<li class="mo">Còn ${dong(b).length - 4} mục, bấm để xem</li>` : ''}</ul>` : ''}</td>
    <td class="gl-gom" data-nhan="Gồm có">${GL_NHOM.filter(([k]) => b[k].length).map(([k, t, i, m]) => html`<span class="gl-nhan ${m}" title="${t}">${icon(i)}${b[k].length}</span>`)}</td></tr>`)}</tbody></table>`;
  const veBang = () => { const o = $('[data-bang]', el), r = ds.filter(b => loai || tim ? dong(b).length || !loai && (khop(b.so) || khop(b.tom)) : true); r.length ? App.chiaTrang(o, r, bang) : ve(o, trong('Không có bản nào khớp')); };
  veBang();
  $('[data-tim]', el).addEventListener('input', tre(e => { tim = boDau(e.target.value.trim()); veBang(); }, 200));
  on(el, 'click', '[data-loai]', b => { loai = b.dataset.loai; $$('[data-loai]', el).forEach(x => x.setAttribute('aria-pressed', String(x === b))); veBang(); });
  on(el, 'click', '[data-mo]', n => { const b = ds[+n.dataset.mo]; App.modal({ tieuDe: `Bản ${b.so}`, keo: true, than: html`<p class="gl-dau"><b>${b.tom}</b><small class="mo">Lên lúc ${b.luc}</small></p>${GL_NHOM.filter(([k]) => b[k].length).map(([k, t, i, m]) => html`<section class="gl-ct ${m}"><h3>${icon(i)}${t}</h3><ul>${b[k].map(x => html`<li>${x}</li>`)}</ul></section>`)}` }); });
};
