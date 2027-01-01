'use strict';
/* Hội đồng phản biện trong Hồ sơ sản phẩm (hoi_dong.py): ý của từng ghế đặt cạnh câu đặc tả đang viết, kèm căn cứ; nhận, bác, nhìn lại đúng sai. dac-ta.js gọi hdNhan, hdPhan, hdBam, hdTrang */
const HD = '/tt/api/lo-trinh/hoi-dong';
const HD_MUC = { chan: 'xau', nen: 'chu-y', sau: '' }, HD_MANH = { 3: 'Mạnh', 2: 'Vừa', 1: 'Yếu' };
const HD_CHAM = { dung: ['Đã đúng', 'tot'], mot_phan: ['Đúng một phần', 'chu-y'], sai: ['Đã sai', 'xau'] };
const hdGhe = (hd, k) => hd.ghe.find(g => g.k === k)?.ten || k;
const hdCua = (ma, hd) => hd.y.filter(y => y.o.includes(ma));
/* Nhãn trên dòng đang gập: biết có phản biện mà chưa cần mở */
const hdNhan = (r, hd) => { const ds = hdCua(r.ma, hd), cho = ds.filter(y => !y.quyet), chan = cho.filter(y => y.muc === 'chan').length; return !ds.length ? '' : !cho.length ? html`<span class="tt tot">Đã xem ${ds.length} phản biện</span>` : html`<span class="tt ${chan ? 'xau' : 'dang'}">${cho.length} phản biện${chan ? `, ${chan} phải xong trước` : ''}</span>`; };
const hdCanCu = y => html`<details class="hd-can"><summary>${icon('chep')}<span>Căn cứ: ${y.can.map(c => c.ten).filter((t, i, a) => a.indexOf(t) === i).join(', ').toLowerCase()}</span><span class="tt ${y.can[0].manh > 2 ? 'tot' : y.can[0].manh > 1 ? 'dang' : 'chu-y'}">${HD_MANH[y.can[0].manh]}</span>${icon('xuong')}</summary>
  <ul>${y.can.map(c => html`<li><b>${c.ten}.</b> ${c.chu}${c.link ? html` <a href="${c.link}" target="_blank" rel="noopener noreferrer">Mở nguồn</a>` : ''}</li>`)}</ul><p><b>Ý này có thể sai khi:</b> ${y.nguoc}</p>${y.du ? html`<p><b>Kiểm lại ngày ${fmt.ngay(y.du.ngay)}:</b> ${y.du.chu}</p>` : ''}</details>`;
const hdY = (y, hd, kemO) => html`<article class="hd-y ${y.quyet}" data-y="${y.k}"><header><b>${hdGhe(hd, y.ghe)}</b><span class="tt ${HD_MUC[y.muc]}">${hd.muc[y.muc]}</span><span class="tt">${hd.kieu[y.kieu]}</span>${y.quyet ? html`<span class="tt ${y.quyet === 'nhan' ? 'tot' : ''}">${y.quyet === 'nhan' ? 'Bạn đã nhận' : 'Bạn đã bác'}</span>` : ''}${y.cham ? html`<span class="tt ${HD_CHAM[y.cham][1]}">${HD_CHAM[y.cham][0]}</span>` : y.den_han ? html`<span class="tt chu-y">Tới ngày kiểm lại</span>` : ''}<small class="mo so">${y.k}</small></header>
  ${kemO ? html`<p class="mo">${y.o.map((m, i) => html`${i ? ', ' : 'Về '}<a href="#dac-ta?${m.startsWith('KH-') ? 'the=ke-hoach&' : ''}ma=${m}">${m}</a>`)}</p>` : ''}
  <div class="hd-so"><section><h5>Đặc tả đang viết</h5>${y.dang ? html`<p>${y.dang}</p>${y.cu ? html`<p class="mo">Câu này đã được sửa sau khi hội đồng nói.</p>` : ''}` : html`<p class="mo">Chưa nhắc tới</p>`}</section><section class="noi"><h5>Hội đồng nói</h5><p>${y.y}</p><p><b>Đề nghị:</b> ${y.sua}</p></section></div>
  ${y.dong.length ? html`<p class="mo">Cùng ý: ${y.dong.map(k => hdGhe(hd, k)).join(', ')}</p>` : ''}${hdCanCu(y)}
  ${y.ly && y.quyet ? html`<p class="mo">Bạn ghi: ${y.ly}</p>` : ''}${y.cham ? html`<p class="mo">Nhìn lại: ${y.cham_ly}</p>` : ''}
  <div class="hd-nut">${y.quyet !== 'nhan' ? html`<button type="button" class="nut" data-hd-nhan="${y.k}" aria-label="Nhận ý ${y.k}">${icon('xong')}<span>Nhận</span></button>` : ''}${y.quyet !== 'bac' ? html`<button type="button" class="nut" data-hd-bac="${y.k}" aria-label="Bác ý ${y.k}">${icon('dong')}<span>Bác</span></button>` : ''}${y.quyet || y.den_han ? html`<button type="button" class="nut" data-hd-cham="${y.k}" aria-label="Nhìn lại ý ${y.k}">${icon('dong_ho')}<span>${y.cham ? 'Chấm lại' : 'Nhìn lại đúng sai'}</span></button>` : ''}</div></article>`;
const HD_THU = { chan: 0, nen: 1, sau: 2 }, hdXep = ds => [...ds].sort((a, b) => !!a.quyet - !!b.quyet || HD_THU[a.muc] - HD_THU[b.muc] || b.can[0].manh - a.can[0].manh);
/* Khối nằm ngay dưới nội dung từng phần, hiện sẵn */
const hdPhan = (r, hd) => {
  const ds = hdXep(hdCua(r.ma, hd)), nhan = ds.filter(y => y.quyet === 'nhan');
  return html`<section class="hd-khoi" aria-label="Hội đồng phản biện ${r.ma}"><header><div><h4>${icon('chat')}Hội đồng phản biện</h4><p class="mo">${ds.length ? html`${ds.length} ý từ ${new Set(ds.map(y => y.ghe)).size} ghế, mỗi ý kèm căn cứ. Đây là lời cố vấn, bạn quyết.` : hd.hong ? 'Chưa tải được ý phản biện, bấm Tải lại để thử lần nữa.' : 'Chưa có ý nào về phần này.'}</p></div><button type="button" class="nut" data-hd-hop="${r.ma}">${icon('lap')}<span>${ds.length ? 'Phản biện lại' : 'Mời phản biện'}</span></button></header>
    ${ds.slice(0, 3).map(y => hdY(y, hd))}${ds.length > 3 ? html`<details class="hd-nua"><summary>Xem thêm ${ds.length - 3} ý</summary>${ds.slice(3).map(y => hdY(y, hd))}</details>` : ''}
    ${nhan.length ? html`<button type="button" class="nut chinh" data-hd-sua="${r.ma}">${icon('sua')}<span>Nhờ đội sửa theo ${nhan.length} ý đã nhận</span></button>` : ''}</section>`;
};
const hdBam = (el, hd, cua) => {
  const mot = k => hd.y.find(y => y.k === k);
  const gui = async (b, cau) => { const k = await api.post(HD, b); App.toast(typeof cau === 'function' ? cau(k) : cau); await App.lamMoi(); return k; };
  const ly = (nhan, bat, san) => o(nhan, html`<textarea name="ly" rows="4" maxlength="500" ${bat ? 'required minlength="5"' : ''}>${san}</textarea>`, { bat });
  on(el, 'click', '[data-hd-nhan]', b => App.lam(b, () => gui({ viec: 'quyet', k: b.dataset.hdNhan, v: 'nhan', ly: '' }, `Đã nhận ${b.dataset.hdNhan}`)));
  on(el, 'click', '[data-hd-bac]', b => { const y = mot(b.dataset.hdBac); App.modal({ tieuDe: `Bác ý ${y.k}`, rong: 'nho', nut: 'Bác ý này', than: html`<p>${y.y}</p>${ly('Vì sao bạn không đồng ý', true, y.quyet === 'bac' ? y.ly : '')}<p class="mo">Lý do này đi kèm lời giao của vòng sau để hội đồng rút kinh nghiệm.</p>`, luu: f => gui({ viec: 'quyet', k: y.k, v: 'bac', ly: f.ly || '' }, `Đã bác ${y.k}`) }); });
  on(el, 'click', '[data-hd-cham]', b => { const y = mot(b.dataset.hdCham); App.modal({ tieuDe: `Nhìn lại ${y.k}`, rong: 'nho', nut: 'Lưu', than: html`<p>${y.y}</p>${y.du ? html`<p class="mo">Hội đồng đoán: ${y.du.chu}</p>` : ''}${o('Thực tế cho thấy', chon('v', [['dung', 'Ý này đúng'], ['mot_phan', 'Đúng một phần'], ['sai', 'Ý này sai']], y.cham || 'dung'))}${ly('Dựa vào đâu', true, y.cham_ly)}`, luu: f => gui({ viec: 'cham', k: y.k, v: f.v, ly: f.ly || '' }, `Đã chấm ${y.k}`) }); });
  on(el, 'click', '[data-hd-hop]', b => { const ma = b.dataset.hdHop; App.modal({ tieuDe: ma ? `Phản biện lại ${ma}` : 'Mở vòng phản biện mới', rong: 'nho', nut: 'Giao hội đồng', than: html`<p class="mo">Thành một việc đã duyệt ở Duyệt việc. Các ý bạn đã bác, đã chấm sai được gửi kèm.</p>${ly('Muốn hội đồng soi kỹ điều gì', false, '')}`, luu: f => gui({ viec: 'hop', o: ma, chu: f.ly || '' }, k => `Đã giao, mã việc ${k.ma}`) }); });
  on(el, 'click', '[data-hd-sua]', b => App.lam(b, () => { const r = cua[b.dataset.hdSua], ds = hdCua(r.ma, hd).filter(y => y.quyet === 'nhan').map(y => `${y.k}: ${y.sua}`); while (ds.join('\n').length > 1000) ds.pop(); return dtGop(r, async (x, cau) => { const k = await api.post(DT, x); App.toast(cau(k)); await App.lamMoi(); return k; }, ds.join('\n')); }));
};
/* Thẻ Hội đồng: việc tới hạn nhìn lại, điểm từng ghế, bài học, mọi ý */
const hdTrang = async (el, q) => {
  const hd = await api.get(HD), LOC = { cho: y => !y.quyet, chan: y => y.muc === 'chan', nhan: y => y.quyet === 'nhan', bac: y => y.quyet === 'bac', han: y => y.den_han };
  const loc = Object.hasOwn(LOC, q.loc || '') ? q.loc : '', ghe = hd.ghe.some(g => g.k === q.ghe) ? q.ghe : '', hien = hdXep(hd.y.filter(y => (!loc || LOC[loc](y)) && (!ghe || y.ghe === ghe)));
  const di = x => App.diToi('dac-ta', Object.fromEntries(Object.entries({ the: 'hoi-dong', loc, ghe, ...x }).filter(([, v]) => v))), o1 = (khoa, ten, ic, mau) => ({ khoa, ten, icon: ic, mau, so: hd.y.filter(LOC[khoa]).length });
  ve(el, html`${plThe('dac-ta', 'hoi-dong')}<div class="dau"><h1>Hội đồng phản biện</h1><button type="button" class="nut" data-hd-hop="">${icon('lap')}<span>Mở vòng mới</span></button></div>
    <p class="mo dt-loi">Mỗi ghế soi riêng rồi mới so với nhau. Hội đồng cũng có thể sai, nên ý nào cũng ghi căn cứ và lúc nào thì sai. Bạn bác hoặc chấm lại, vòng sau học từ đó.</p>
    ${Tam.nhom({ thuoc: 'data-loc', dang: loc, nhan: 'Lọc ý phản biện', ds: [o1('cho', 'Chờ bạn xem', 'dong_ho', 'cam'), o1('chan', 'Phải xong trước khi bán', 'canh', 'do'), o1('nhan', 'Đã nhận', 'xong', 'la'), o1('bac', 'Đã bác', 'dong', 'xanh'), o1('han', 'Tới ngày kiểm lại', 'diem', 'tim')] })}
    <section class="dt-nhom"><header><div><h2>Các ghế</h2><p class="mo">Độ tin chỉ hiện khi đã chấm từ ${hd.du_cham} ý trở lên. Bấm một ghế để xem riêng ý của ghế đó.</p></div></header><div class="hd-ghe">${hd.ghe.map(g => html`<button type="button" class="tm-the" data-ghe="${g.k}" aria-pressed="${String(g.k === ghe)}"><b>${g.ten}</b><small>${g.soi}</small><span>${g.so} ý, nhận ${g.nhan}, bác ${g.bac}</span><span>${g.tin === null ? `Đã chấm ${g.da_cham} trên ${hd.du_cham} ý, chưa đủ để nói độ tin` : `Đúng ${g.tin}% trên ${g.da_cham} ý đã chấm`}</span></button>`)}</div></section>
    <section class="dt-nhom"><header><div><h2>Bài học hội đồng tự rút</h2></div></header><ul class="hd-bai">${hd.bai.map(b => html`<li><small class="mo">${fmt.ngay(b.luc)}</small> ${b.chu}</li>`)}</ul></section>
    <section class="dt-nhom"><header><div><h2>${ghe ? hdGhe(hd, ghe) : 'Mọi ý'}</h2><p class="mo">${hien.length} ý</p></div></header>${hien.length ? hien.map(y => hdY(y, hd, true)) : trong('Không có ý nào ở mục này', 'Bấm lại ô đang chọn để xem tất cả.')}</section>`);
  hdBam(el, hd, {});
  on(el, 'click', '[data-loc]', b => di({ loc: b.dataset.loc === loc ? '' : b.dataset.loc })); on(el, 'click', '[data-ghe]', b => di({ ghe: b.dataset.ghe === ghe ? '' : b.dataset.ghe }));
};
