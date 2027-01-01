'use strict';
/* Phần Đề xuất làm tiếp của tab Tri thức hỏi AI (tri-thuc.js tải khi mở). Máy chủ đo, xếp mức và gắn nhãn (dx_xep.py), ở đây chỉ bày ra, lọc và mở hộp đưa vào Sổ yêu cầu */
const DX_KIEU = { rat: 'xau', quan: 'chu-y', nen: '' };
const dxTen = (ds, k) => ds.find(x => x[0] === k)?.[1] || '';
const dxGhep = c => c.loai === 'hoi' ? `${fmt.so(c.so)} câu đã hỏi` : `${fmt.so(c.so)} ${c.ten[0].toLowerCase()}${c.ten.slice(1)}`;

/* Việc đã đưa vào Sổ: số lúc đề xuất cạnh số bây giờ, kể cả số đã về dưới mốc */
const dxSoSanh = r => { const ds = [...r.can, ...r.duoi].filter(c => c.truoc != null); return ds.length ? html`<ul class="dx-sanh">${ds.map(c => html`<li>${c.ten}: <b class="so">${fmt.so(c.truoc)}</b> lúc đề xuất, nay <b class="so ${c.so < c.truoc ? 'tot' : ''}">${fmt.so(c.so)}</b></li>`)}</ul>` : ''; };

const dxCanCu = c => html`<li class="${c.nang ? 'nang' : ''}"><b class="so">${fmt.so(c.so)}</b><div><strong>${c.ten}</strong>${c.nang ? html` <span class="tt xau">Mức nặng</span>` : ''}
    <small class="mo">${c.ky}. ${c.loai === 'hoi' ? '' : `Đáng lo từ ${fmt.so(c.moc)}${c.muc_nang > c.moc ? `, nặng từ ${fmt.so(c.muc_nang)}` : ''}. `}${c.vi}.</small>
    ${c.vd.length ? html`<ul class="dx-vd">${c.vd.map(v => html`<li>${v.link ? html`<a href="${v.link}">${v.chu}</a> <small class="mo so">${trtNgay(v.luc)}</small>` : v.chu}</li>`)}</ul>${c.so > c.vd.length ? html`<small class="mo">Và ${fmt.so(c.so - c.vd.length)} chỗ khác.</small>` : ''}` : ''}
    <a class="dx-nguon" href="${c.link}">Nguồn: ${c.nguon}</a></div></li>`;

const dxNut = (r, i) => {
  const mo = v => `#so-yeu-cau?tab=duyet&ma=${v.ma}`, dua = (chu, lop) => html`<button type="button" class="nut ${lop}" data-dx-dua="${i}">${chu}</button>`;
  if (r.viec) return html`<a class="nut" href="${mo(r.viec)}">${r.viec.ma}: ${r.viec.ten}</a>${r.viec.tt === 'xong' && r.can.some(c => c.loai === 'do') ? dua('Đề xuất làm tiếp đợt nữa', '') : ''}`;
  return r.trung.length ? html`<p class="mo dx-trung">Có thể đã nằm trong việc đang mở: ${r.trung.map((v, j) => html`${j ? ', ' : ''}<a href="${mo(v)}">${v.ma}</a> (${v.ten.toLowerCase()})`)}</p>${dua('Vẫn đưa thành việc mới', '')}` : dua('Đưa vào Sổ yêu cầu', 'chinh');
};

const dxThe = (d, r) => html`<article class="khoi dx-the ${r.muc}"><div class="dx-nhan"><span class="tt ${DX_KIEU[r.muc]}">${dxTen(d.muc, r.muc)}</span><span class="dx-nhom">${dxTen(d.nhom, r.nhom)}</span>${r.nhan.map(([chu, kieu]) => html`<span class="tt ${kieu}">${chu}</span>`)}</div>
    <h2>${r.ten}</h2><p>${r.lam}</p>
    <div class="dx-vi"><h3>Vì sao đề xuất</h3><p><b>${r.can.length ? r.can.map(dxGhep).join('. ') : 'Mọi số đo đã xuống dưới mốc'}.</b> ${r.can.length ? r.rui : ''}</p></div>
    ${dxSoSanh(r)}<details><summary>${r.can.length ? `Xem ${r.can.length} chứng cứ` : 'Xem chi tiết'}</summary><ul class="dx-can">${r.can.map(dxCanCu)}</ul>
      ${r.duoi.length ? html`<p class="mo">Đã đo mà dưới mốc: ${r.duoi.map(c => `${c.ten[0].toLowerCase()}${c.ten.slice(1)} ${fmt.so(c.so)}`).join(', ')}.</p>` : ''}${r.thieu.length ? html`<p class="mo">Chưa đo được: ${r.thieu.map(t => t[0].toLowerCase() + t.slice(1)).join(', ')}.</p>` : ''}
      <p><b>Xếp mức này vì:</b> ${r.ly}.</p><p><b>Cơ sở chuyên môn:</b> ${r.co_so.y} <a href="${r.co_so.link}" target="_blank" rel="noopener noreferrer">${r.co_so.nguon}</a></p></details>
    <dl><dt>Được gì</dt><dd>${r.duoc}</dd><dt>Ai đang chịu</dt><dd>${r.ai}</dd><dt>Hiện có</dt><dd>${r.vi}</dd><dt>Xong khi</dt><dd>${r.dich}</dd><dt>Công</dt><dd>${r.cong}</dd></dl>
    <div class="dx-nut">${dxNut(r, d.ds.indexOf(r))}</div></article>`;

const dxVe = (d, q) => {
  const nhom = d.nhom.some(n => n[0] === q.nhom) ? q.nhom : '', muc = d.muc.some(m => m[0] === q.muc) ? q.muc : '';
  const ds = d.ds.filter(r => (!nhom || r.nhom === nhom) && (!muc || r.muc === muc)), chua = d.chua.filter(r => !nhom || r.nhom === nhom);
  const dem = (k, v) => d.ds.filter(r => (!v || r[k] === v) && (k === 'nhom' ? !muc || r.muc === muc : !nhom || r.nhom === nhom)).length;
  const dai = (ten, k, ds_, chon_) => html`<div class="tab" role="group" aria-label="${ten}">${[['', 'Tất cả'], ...ds_].map(([v, t]) => html`<button type="button" data-dx-${k}="${v}" aria-pressed="${String(v === chon_)}">${t} <span class="so">${fmt.so(dem(k, v))}</span></button>`)}</div>`;
  return html`<div class="dx-loc">${dai('Nhóm', 'nhom', d.nhom, nhom)}${dai('Mức quan trọng', 'muc', d.muc, muc)}</div>
    <p class="mo trt-tom">Số đo lúc ${d.luc.slice(11)} ngày ${trtNgay(d.luc)}. Không có chứng cứ thì không đưa ra. Đưa vào Sổ thì việc nằm ở ngăn Chờ duyệt, chưa giao cho ai.</p>
    <details class="dx-luat"><summary>Mức quan trọng xếp theo luật nào</summary><ul><li><b>Rất quan trọng:</b> có từ hai căn cứ, và người dùng đang chịu với một số đo ở mức nặng, hoặc bạn đang chịu với hai số đo ở mức nặng.</li><li><b>Quan trọng:</b> có một số đo ở mức nặng, hoặc số đo vượt mốc mà người dùng đang chịu, hoặc từ hai căn cứ trong đó có số đo.</li><li><b>Nên làm:</b> phần còn lại. Chỉ có câu hỏi trong Sổ mà chưa có số đo thì nằm ở mức này.</li></ul><p class="mo">Mốc đáng lo lấy từ quy tắc dự án và các màn đang cảnh báo. Mức nặng là mức Claude đề xuất, bạn muốn đổi thì nhắn.</p></details>
    ${ds.length ? html`<div class="trt-dx">${ds.map(r => dxThe(d, r))}</div>` : trong('Không có đề xuất nào khớp', 'Chọn Tất cả ở hai hàng lọc phía trên.')}
    ${chua.length ? html`<details class="khoi dx-chua"><summary>${fmt.so(chua.length)} ý chưa đủ chứng cứ nên chưa đề xuất</summary><ul>${chua.map(r => html`<li><b>${r.ten}</b><small class="mo">${dxTen(d.nhom, r.nhom)}. ${r.ly}</small></li>`)}</ul></details>` : ''}`;
};

const dxDua = (d, r) => App.modal({ tieuDe: 'Đưa vào Sổ yêu cầu', nut: 'Đưa vào ngăn Chờ duyệt', huongDan: 'suc-khoe',
  than: html`${o('Tiêu đề', html`<input name="tieu" maxlength="120" required value="${r.ten}">`, { bat: true })}${o('Mô tả, đã điền sẵn chứng cứ', html`<textarea name="mo" rows="12" maxlength="1800">${r.mo}</textarea>`)}${o('Mức ưu tiên', chon('uu', [[1, 'Gấp'], [2, 'Cao'], [3, 'Thường'], [4, 'Khi rảnh']], { rat: 1, quan: 2, nen: 3 }[r.muc]))}`,
  luu: async f => { const k = await api.post('/tt/api/so-yeu-cau/muc', { viec: 'them', tieu: f.tieu, mo: f.mo, loai: 'de_xuat', uu: +f.uu, tt: 'moi' }); App.toast(`Đã đưa vào Sổ, mã ${k.ma}. Mở Duyệt việc để duyệt`); App.lamMoi(); } });

const dxGan = (el, d, di) => {
  on(el, 'click', '[data-dx-nhom]', b => di({ nhom: b.dataset.dxNhom })); on(el, 'click', '[data-dx-muc]', b => di({ muc: b.dataset.dxMuc }));
  on(el, 'click', '[data-dx-dua]', b => dxDua(d, d.ds[+b.dataset.dxDua]));
};
