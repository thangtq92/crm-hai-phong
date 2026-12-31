'use strict';
/* Tab Tri thức hỏi AI của màn Sức khỏe hệ thống (suc-khoe.js gọi). Máy chủ xếp chủ đề, đếm và ghép căn cứ (tri_thuc.py), ở đây chỉ bày ra, chép chữ và mở hộp đưa vào Sổ yêu cầu */
let _trtKieu; const trtTaiKieu = () => _trtKieu ||= new Promise((ok, hong) => { const e = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: '/tt/css/tri-thuc.css', onload: ok, onerror: () => { e.remove(); _trtKieu = null; hong(new Error(loiMang())); } }); document.head.append(e); });
const TRT = '/tt/api/suc-khoe/tri-thuc', TRT_PHAN = [['ban-do', 'Bản đồ tri thức'], ['lenh', 'Ra lệnh tốt hơn'], ['bai', 'Hiểu mã và AI'], ['de-xuat', 'Đề xuất làm tiếp']];
const trtNgay = s => fmt.ngay(s.slice(0, 10));
/* Vài câu thật trong Sổ làm căn cứ, bấm là mở đúng dòng */
const trtCanCu = (ds, so) => ds.length ? html`<ul class="trt-cu">${ds.map(d => html`<li><a href="${d.link}">${d.hoi}</a><small class="mo so">${trtNgay(d.luc)}</small></li>`)}</ul>${so > ds.length ? html`<small class="mo">Và ${fmt.so(so - ds.length)} câu khác</small>` : ''}` : html`<p class="mo">Chưa có câu nào trong Sổ.</p>`;
const trtNutChep = (chu, nhan = 'Chép') => html`<button type="button" class="nut be" data-trt-chep="${chu}">${icon('chep')}<span>${nhan}</span></button>`;

const trtBanDo = (d, q) => {
  const nay = d.cd.find(c => c.ma === d.chon), chua = d.cd.find(c => c.ma === 'chua');
  return html`<div class="loc trt-loc"><input type="search" name="trt-tim" maxlength="80" placeholder="Tìm trong câu đã hỏi và câu trả lời" aria-label="Tìm tri thức" value="${q.tim || ''}">${chon('trt-thang', d.thang.map(t => [t, `Tháng ${+t.slice(5)}/${t.slice(0, 4)}`]), q.thang || '', { rong: 'Mọi tháng', nhan: 'Tháng' })}</div>
    <p class="mo trt-tom">${fmt.so(d.tong)} câu hỏi và yêu cầu, ${fmt.so(chua.so)} câu chưa xếp được chủ đề.</p>
    <div class="trt-chia"><nav class="trt-cd" aria-label="Chủ đề">${d.cd.map(c => html`<button type="button" data-trt-cd="${c.ma}" aria-pressed="${String(c.ma === d.chon)}" ${c.so ? '' : 'disabled'}><span>${c.ten}</span><b class="so">${fmt.so(c.so)}</b></button>`)}</nav>
      <section class="khoi trt-ds"><div class="khoi-dau"><div><h2>${nay.ten}</h2><small class="mo">${nay.mo}</small></div></div>
        ${d.ds.length ? html`${nay.so > d.cum ? html`<p class="mo">${fmt.so(nay.so)} câu, gộp câu trùng ý còn ${fmt.so(d.cum)} mục.</p>` : ''}${d.ds.map(c => html`<article><a class="trt-hoi" href="${c.link}">${c.hoi}</a><p>${c.dap}</p><small class="mo so">${trtNgay(c.luc)}</small>${c.so > 1 ? html`<details><summary>${fmt.so(c.so - 1)} câu cùng ý</summary>${trtCanCu(c.ds, c.so - 1)}</details>` : ''}</article>`)}${phanTrang({ tong: d.cum, trang: d.trang, moi: d.moi })}`
          : trong('Không có câu nào khớp', 'Bỏ bớt chữ trong ô tìm hoặc chọn Mọi tháng.')}
        ${d.hoc.length ? html`<div class="trt-hoc"><h3>Bài học AI đã ghi ở chủ đề này</h3><ul>${d.hoc.map(h => html`<li><b>${h.loi}</b><p>${h.lam}</p></li>`)}</ul><a href="#phong-lap-trinh?the=kinh-nghiem">Xem mọi bài học</a></div>` : ''}</section></div>`;
};

const TRT_KET = { it: ['Chưa đủ số', ''], chua: ['Chưa thấy khác rõ', ''], thieu: ['Hay thiếu ở lệnh hiểu sai', 'chu-y'], nguoc: ['Có vẫn bị hiểu sai', ''] };
const trtLenh = d => {
  const { tot, sai, cho } = d.so, ro = d.yeu_to.filter(y => y.ket === 'thieu'), it = Math.min(tot, sai) < d.du, khac = d.vi_sao.find(v => !v.ten);
  return html`<section class="khoi"><h2>Lệnh xong ngay và lệnh bị hiểu sai</h2>
      <div class="sk-ba trt-ba"><div><b class="so">${fmt.so(tot)}</b><span>Xong ngay</span><small>Không hiểu sai, không phải chờ</small></div><div><b class="so">${fmt.so(sai)}</b><span>Hiểu chưa đúng</span><small>Phải làm lại hoặc giải thích lại</small></div><div><b class="so">${fmt.so(cho)}</b><span>Phải chờ</span><small>Chờ lượt kiểm, chờ phiên khác, chờ duyệt. Phần lớn không do câu lệnh</small></div></div>
      <p class="nhac trt-ket">${icon('canh')}<span>${it ? `Chưa đủ số để kết luận. Cần ít nhất ${d.du} việc mỗi bên.` : ro.length ? `Lệnh bị hiểu sai hay thiếu: ${ro.map(y => y.ten.toLowerCase()).join(', ')}.` : `Mới có ${fmt.so(sai)} việc bị hiểu sai, chưa thấy yếu tố nào chênh rõ. Bảng dưới để tham khảo, chưa phải kết luận.`}</span></p>
      <div class="bang the"><table><thead><tr><th>Câu lệnh có</th><th class="so">Xong ngay</th><th class="so">Hiểu sai</th><th>Nhận xét</th><th>Nên viết</th></tr></thead><tbody>${d.yeu_to.map(y => html`<tr><td class="dau-the">${y.ten}</td><td class="so" data-nhan="Xong ngay">${y.pt[0]}% <small class="mo">${fmt.so(y.tot)} việc</small></td><td class="so" data-nhan="Hiểu sai">${y.pt[1]}% <small class="mo">${fmt.so(y.sai)} việc</small></td><td data-nhan="Nhận xét"><span class="tt ${TRT_KET[y.ket][1]}">${TRT_KET[y.ket][0]}</span></td><td data-nhan="Nên viết">${y.goi}</td></tr>`)}</tbody></table></div>
      <small class="mo">Đếm theo việc, nhận ra từng yếu tố bằng từ khóa nên có thể sót vài câu.</small></section>
    ${d.vi_sao.length ? html`<section class="khoi"><h2>Vì sao bị hiểu sai</h2><ul class="trt-vs">${d.vi_sao.filter(v => v.ten).map(v => html`<li><b class="so">${fmt.so(v.so)}</b><div><strong>${v.ten}</strong><p>${v.lam}</p></div></li>`)}</ul>${khac ? html`<small class="mo">${fmt.so(khac.so)} việc còn lại mỗi việc một lý do riêng.</small>` : ''}</section>` : ''}
    ${d.vi_du.length ? html`<section class="khoi"><h2>Ví dụ thật, trước và sau</h2><p class="mo">Câu trước lấy trong Sổ. Câu sau là gợi ý viết lại, chưa từng gửi.</p>${d.vi_du.map(v => html`<article class="trt-vd"><div><h3>Đã gửi</h3><p>${v.hoi}</p><small class="mo">Vướng: ${v.vi}</small><a href="${v.link}">Mở dòng trong Sổ</a></div><div class="sau"><h3>Viết lại</h3><p>${v.sau}</p>${trtNutChep(v.sau)}</div></article>`)}</section>` : ''}
    <section class="khoi"><h2>Mẫu câu theo loại việc</h2><p class="mo">Chép rồi thay phần trong ngoặc vuông.</p><div class="trt-mau">${d.mau.map(m => html`<article><h3>${m.ten}</h3><small class="mo">${m.khi}</small><p>${m.chu}</p>${trtNutChep(m.chu, 'Chép mẫu')}</article>`)}</div></section>`;
};

const trtBai = d => html`<p class="mo trt-tom">${d.ds.length} bài, đọc theo thứ tự. Mỗi bài chừng một phút.</p><ol class="trt-bai">${d.ds.map((b, i) => html`<li><details class="khoi" ${i ? '' : 'open'}><summary><i class="so">${i + 1}</i><strong>${b.ten}</strong><small class="mo">${b.so ? `${fmt.so(b.so)} câu liên quan` : ''}</small></summary>
  <div class="trt-than">${b.y.map(y => html`<p>${y}</p>`)}<p class="trt-thu"><b>Làm thử:</b> ${b.thu}</p>
    <div class="trt-hai"><div><h3>Chỗ thật trong hệ thống</h3><ul class="trt-cho">${b.cho.map(([ten, d_]) => html`<li>${d_.startsWith('#') ? html`<a href="${d_}">${ten}</a><small class="mo">Màn hình</small>` : html`<span>${ten}</span><code>${d_}</code>`}</li>`)}</ul></div><div><h3>Bạn đã hỏi</h3>${trtCanCu(b.ds, b.so)}</div></div></div></details></li>`)}</ol>`;

const trtDeXuat = d => d.ds.length ? html`<p class="mo trt-tom">Xếp theo số câu liên quan trong Sổ, đếm theo từ khóa. Bấm Đưa vào Sổ thì việc nằm ở ngăn Chờ duyệt, chưa giao cho ai.</p><div class="trt-dx">${d.ds.map((r, i) => html`<article class="khoi"><div class="khoi-dau"><h2>${r.ten}</h2><span class="tt">${r.loai}</span></div><p>${r.lam}</p>
    <dl><dt>Được gì</dt><dd>${r.duoc}</dd><dt>Công</dt><dd>${r.cong}</dd><dt>Hiện có</dt><dd>${r.vi}</dd></dl>
    <details><summary>Căn cứ: ${fmt.so(r.so)} câu liên quan</summary>${trtCanCu(r.ds, r.so)}</details>
    ${r.da ? html`<a class="nut" href="#so-yeu-cau?tab=duyet&ma=${r.da}">Đã đưa vào Sổ, mã ${r.da}</a>` : html`<button type="button" class="nut chinh" data-trt-dua="${i}">Đưa vào Sổ yêu cầu</button>`}</article>`)}</div>` : trong('Chưa có đề xuất', 'Cần ít nhất hai câu hỏi về cùng một chuyện mới có căn cứ.');
const trtDua = r => App.modal({ tieuDe: 'Đưa vào Sổ yêu cầu', nut: 'Đưa vào ngăn Chờ duyệt', huongDan: 'suc-khoe',
  than: html`${o('Tiêu đề', html`<input name="tieu" maxlength="120" required value="${r.ten}">`, { bat: true })}${o('Mô tả', html`<textarea name="mo" rows="9" maxlength="1800">${`${r.lam}\nĐược gì: ${r.duoc}\nHiện có: ${r.vi}\nCông: ${r.cong}\nCăn cứ: ${r.so} câu liên quan trong Sổ, ví dụ ${r.ds.map(d => d.link.split('ma=')[1]).join(', ')}`}</textarea>`)}${o('Mức ưu tiên', chon('uu', [[1, 'Gấp'], [2, 'Cao'], [3, 'Thường'], [4, 'Khi rảnh']], 3))}`,
  luu: async f => { const k = await api.post('/tt/api/so-yeu-cau/muc', { viec: 'them', tieu: f.tieu, mo: f.mo, loai: 'de_xuat', uu: +f.uu, tt: 'moi' }); App.toast(`Đã đưa vào Sổ, mã ${k.ma}. Mở Duyệt việc để duyệt`); App.lamMoi(); } });

const veTriThuc = async (el, q) => {
  const phan = TRT_PHAN.some(p => p[0] === q.phan) ? q.phan : 'ban-do', loc = phan === 'ban-do' ? { cd: q.cd, tim: q.tim, thang: q.thang, trang: q.trang, moi: soDong() } : {};
  const [d] = await Promise.all([api.get(TRT, { phan, ...Object.fromEntries(Object.entries(loc).filter(([, v]) => v)) }), trtTaiKieu()]);
  const di = them => App.diToi('suc-khoe', Object.fromEntries(Object.entries({ the: 'tri-thuc', phan, cd: q.cd, tim: q.tim, thang: q.thang, ...them }).filter(([, v]) => v)));
  ve(el, html`<div class="dau"><h1>Sức khỏe hệ thống</h1></div><div class="tab trt-phan" role="group" aria-label="Phần của tab Tri thức">${TRT_PHAN.map(([k, t]) => html`<button type="button" data-trt-phan="${k}" aria-pressed="${String(k === phan)}">${t}</button>`)}</div>
    <div class="trt">${{ 'ban-do': trtBanDo, lenh: trtLenh, bai: trtBai, 'de-xuat': trtDeXuat }[phan](d, q)}</div>`);
  on(el, 'click', '[data-trt-phan]', b => App.diToi('suc-khoe', { the: 'tri-thuc', ...(b.dataset.trtPhan === 'ban-do' ? {} : { phan: b.dataset.trtPhan }) }));
  on(el, 'click', '[data-trt-cd]', b => di({ cd: b.dataset.trtCd }));
  on(el, 'change', '[name=trt-tim]', s => di({ tim: s.value.trim(), cd: '' })); on(el, 'change', '[name=trt-thang]', s => di({ thang: s.value }));
  on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', () => di({}));
  on(el, 'click', '[data-trt-chep]', b => App.chep(b.dataset.trtChep, 'Đã chép, dán vào phiên AI'));
  on(el, 'click', '[data-trt-dua]', b => trtDua(d.ds[+b.dataset.trtDua]));
};
