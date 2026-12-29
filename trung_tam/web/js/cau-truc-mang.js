'use strict';
/* Cấu trúc mã: các mảng nghiệp vụ nói chuyện với nhau ra sao (bảng ô vuông), và phép soi theo từng vai */
const CT_NOI = { ghi: 'ghi vào bảng', doc: 'đọc bảng', api: 'gọi API', nap: 'dùng hàm', ten: 'dùng phần chung' };
const ctMang = async (noi, d, q, di) => {
  const r = await api.get(CTM + '/mang'), n = r.ten.length, o = {}, tong = ([, , a, b, c]) => a + b + c, lon = Math.max(1, ...r.o.map(tong));
  r.o.forEach(x => { o[ctO(x[0], x[1])] = x; });
  const chung = new Set(['Dùng chung', 'Chạy nền, tiện ích'].map(t => r.ten.indexOf(t))), cap = r.o.filter(x => !chung.has(x[0]) && !chung.has(x[1])).sort((a, b) => b[4] - a[4] || tong(b) - tong(a));
  ve(noi, html`<section class="khoi"><div class="khoi-dau"><h2>Mảng nào đang dựa vào mảng nào</h2></div><p class="mo">Hàng là bên gọi, cột là bên được gọi. Ô càng đậm càng nhiều mối nối. Chấm cam là có ghi thẳng vào dữ liệu của mảng kia.</p>
      <div class="ctm-cuon"><table class="ctm-mang"><thead><tr><th></th>${r.ten.map((t, i) => html`<th scope="col"><span>${t}</span></th>`)}</tr></thead><tbody>${r.ten.map((t, a) => html`<tr><th scope="row">${t}<small class="mo">${r.tep[a]} tệp và bảng</small></th>${r.ten.map((u, b) => { const x = o[ctO(a, b)]; return a === b ? html`<td class="ctm-tu"></td>` : x ? html`<td><button type="button" data-ctm-cap="${ctO(a, b)}" aria-label="${t} gọi ${u}, ${tong(x)} mối nối" style="--dam:${Math.round(12 + 78 * Math.sqrt(tong(x) / lon))}%">${tong(x)}${x[4] ? html`<i></i>` : ''}</button></td>` : html`<td></td>`; })}</tr>`)}</tbody></table></div></section>
    <div data-ctm-chon></div>
    <section class="khoi"><div class="khoi-dau"><h2>Dính nhau nhất giữa hai mảng</h2></div><p class="mo">Không tính phần dùng chung. Mảng này ghi thẳng dữ liệu của mảng kia là chỗ dễ sai số nhất, nên gọi qua hàm của bên giữ dữ liệu.</p><ul class="ctm-capds">${cap.slice(0, 8).map(x => html`<li><button type="button" class="ctm-lien" data-ctm-cap="${ctO(x[0], x[1])}"><b>${r.ten[x[0]]}</b> sang <b>${r.ten[x[1]]}</b></button><span>${x[2]} lần gọi, ${x[3]} lần đọc${x[4] ? html`, <b class="ctm-ghi">${x[4]} lần ghi</b>` : ''}</span></li>`)}</ul></section>`);
  on(noi, 'click', '[data-ctm-cap]', async b => { const [a, c] = b.dataset.ctmCap.split('/'), k = await api.get(CTM + '/mang', { a, b: c }), host = $('[data-ctm-chon]', noi);
    ve(host, html`<section class="khoi"><div class="khoi-dau"><h2>${r.ten[a]} sang ${r.ten[c]}</h2></div><div class="bang the" data-ctm-bang></div>${k.tong > k.ds.length ? html`<p class="mo">Đang hiện ${k.ds.length} mối nối chính trong ${fmt.so(k.tong)}.</p>` : ''}</section>`);
    App.chiaTrang($('[data-ctm-bang]', host), k.ds, t => html`<table><thead><tr><th>Bên gọi</th><th>Kiểu</th><th>Bên được gọi</th><th class="phai-chu">Số chỗ</th></tr></thead><tbody>${t.map(([x, y, l, s]) => html`<tr><td class="dau-the"><button type="button" class="ctm-lien" data-ctm-tep="${x}">${ctTen(x)}</button></td><td data-nhan="Kiểu">${l === 'ghi' ? html`<b class="ctm-ghi">${CT_NOI[l]}</b>` : CT_NOI[l]}</td><td data-nhan="Bên được gọi"><button type="button" class="ctm-lien" data-ctm-tep="${y}">${ctTen(y)}</button></td><td class="so phai-chu" data-nhan="Số chỗ">${fmt.so(s)}</td></tr>`)}</tbody></table>`);
    host.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); });
};
/* ---------- Góc nhìn theo vai ---------- */
const CT_VAI = { dev: 'Mã thừa, mã chép, chỗ chậm: thứ nên dọn trước khi viết thêm.', leader: 'Chỗ tốn công nhất và rủi ro nhất, để xếp việc cho đội.', ba: 'Chức năng ai dùng, dữ liệu nào nhiều nơi cùng sửa, quyền khai ở đâu.', qa: 'Bản này cần thử lại gì, đường nào chưa có phép kiểm, tệp nào hay lỗi.', qc: 'Chất lượng đang chạy thật: lỗi, tốc độ, quyền.' };
const ctVai = async (noi, d, q, di) => {
  const r = await api.get(CTM + '/vai'), vai = CT_VAI[q.vai] ? q.vai : 'dev', ds = r.phep.filter(p => p.vai.includes(vai)), so = Object.fromEntries(r.phep.map(p => [p.k, p.so]));
  const the = { dev: [['Hàm không nơi nào gọi', so.ham_thua], ['Đường API không màn nào gọi', so.api_thua], ['Chỗ hỏi dữ liệu trong vòng lặp', so.lap]], leader: [['Chức năng đang lỗi', so.cn_loi], ['Tệp dài mà sửa liên tục', so.nong], ['Chức năng không ai mở', so.cn_im]], ba: [['Chức năng không ai mở', so.cn_im], ['Bảng nhiều nơi cùng ghi', so.nhieu_ghi], ['Đường ghi không khai quyền ở cửa', so.chi_dang_nhap]],
    qa: [[`Chức năng đổi ở bản ${r.ban || 'này'}`, so.can_thu], ['Đường API có phép kiểm', `${r.kiem[0]}/${r.kiem[1]}`], ['Tệp hay phải sửa lỗi', so.hay_loi]], qc: [['Chức năng đang lỗi', so.cn_loi], ['Chức năng trả lời chậm', so.cn_cham], ['Chỗ hỏi dữ liệu trong vòng lặp', so.lap]] }[vai];
  ve(noi, html`<div class="ctm-da" role="group" aria-label="Vai">${r.vai.map(([k, t]) => html`<button type="button" data-ctm-vai="${k}" aria-pressed="${k === vai}">${t}</button>`)}</div><p class="ctm-loi-vai">${CT_VAI[vai]}</p>
    <div class="ctm-the">${the.map(([t, s]) => html`<div><b>${typeof s === 'number' ? fmt.so(s) : s}</b><span>${t}</span></div>`)}</div><div data-ctm-phepds></div>`);
  on(noi, 'click', '[data-ctm-vai]', b => di({ xem: 'vai', vai: b.dataset.ctmVai }));
  ctToiUu($('[data-ctm-phepds]', noi), { ...d, ...r, phep: ds, laVai: vai }, di);
};
