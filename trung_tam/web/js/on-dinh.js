'use strict';
/* Báo cáo ổn định: thẻ của Sức khỏe hệ thống (suc-khoe.js gọi). Số và nguyên nhân do trung_tam/on_dinh.py tính, ở đây chỉ bày ra, chép thành chữ và soạn sẵn việc */
let _odKieu; const odTaiKieu = () => _odKieu ||= new Promise((ok, hong) => { const e = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: '/tt/css/on-dinh.css', onload: ok, onerror: () => { e.remove(); _odKieu = null; hong(new Error(loiMang())); } }); document.head.append(e); });
const OD_MUC = { nguy: ['Cần xử lý ngay', 'xau'], canh: ['Nên xem', 'chu-y'], tot: ['Ổn', 'tot'] };
const odLuc = s => `${s.slice(11, 16)} ngày ${s.slice(8, 10)}/${s.slice(5, 7)}`;
const odKhi = v => v.den ? `Từ ${odLuc(v.tu)} đến ${odLuc(v.den)}` : `Từ ${odLuc(v.tu)}, chưa hết`;
const odMa = g => g?.tep ? `${g.tep}${g.dong ? ` dòng ${g.dong}` : ''}` : '';
const odHien = v => [odKhi(v), v.ct, v.lai > 1 ? `Bị ${v.lai} lần trong 7 ngày` : '', v.nhan ? `${v.nhan} đang lo${v.ghi ? `: ${v.ghi}` : ''}` : ''].filter(Boolean);
/* Cả báo cáo thành chữ, đúng khung hiện trạng, nguyên nhân, yếu tố nặng thêm, hướng xử lý. Không kèm tên người */
const odChu = d => [`BÁO CÁO ỔN ĐỊNH CRM, ${odLuc(d.luc)}`, d.nay.map(n => `${n.ten} ${Math.round(n.so)}%`).join(', '), ...d.vu.flatMap((v, i) => ['', `${i + 1}. ${v.tieu}`, `Hiện trạng: ${odHien({ ...v, nhan: '' }).join('. ')}`,
  `Nguyên nhân: ${v.goc.length ? v.goc.map(g => g.chu + (odMa(g) ? ` [${odMa(g)}]` : '')).join('; ') : `chưa đủ số để kết luận, hay gặp nhất: ${v.pa.goc}`}`, v.nang.length ? `Làm nặng thêm: ${v.nang.join('; ')}` : '', `Làm ngay: ${v.pa.a.join(' ')}`, `Làm cho hết hẳn: ${v.pa.b.join(' ')}`].filter((t, j) => t || !j)),
  ...(d.som.length ? ['', 'Cảnh báo sớm', ...d.som.map(r => `- ${r.tieu}. ${r.ct}`)] : []), '', 'Sẵn sàng', ...d.san.map(r => `- ${r.dat ? 'Đạt' : 'Thiếu'}: ${r.ten}. ${r.ct}`)].join('\n');
const odGiao = v => App.modal({ tieuDe: 'Đưa vào Duyệt việc', nut: 'Đưa vào', huongDan: 'suc-khoe',
  than: html`<label class="o"><span>Nội dung yêu cầu</span><textarea name="hoi" rows="9" maxlength="2000" required>${`Xử lý tận gốc: ${v.tieu}. ${v.ct || ''}\n${(v.goc || []).length ? `Nguyên nhân nghi: ${v.goc.map(g => g.chu + (odMa(g) ? ` (${odMa(g)})` : '')).join('; ')}\n` : odMa(v.cho) ? `Chỗ cần xem: ${odMa(v.cho)}\n` : ''}Hướng làm: ${v.pa.b.join(' ')}\nThêm phép kiểm cho đúng tình huống này, kiểm đủ trước khi lên.`.slice(0, 1990)}</textarea></label><label class="o"><span>Mức ưu tiên</span>${chon('uu', [[1, 'Gấp'], [2, 'Cao'], [3, 'Thường'], [4, 'Khi rảnh']], v.muc === 'nguy' ? 1 : 2)}</label>`,
  luu: async f => { const r = await api.post('/tt/api/so-yeu-cau/muc', { viec: 'them', hoi: f.hoi, uu: +f.uu, tt: 'moi' }); App.toast(`Đã đưa vào Duyệt việc, mã ${r.ma}`); } });
const veOnDinh = async (el, q) => {
  const [d] = await Promise.all([api.get('/tt/api/on-dinh'), odTaiKieu()]), dang = d.vu.filter(v => !v.den), thieu = d.san.filter(r => !r.dat);
  const ds = l => html`<ul>${l.map(t => html`<li>${t}</li>`)}</ul>`, soan = l => html`<ol>${l.map(t => html`<li>${t}</li>`)}</ol>`;
  const nutMa = g => g?.tep ? html`<button type="button" class="ond-ma" data-ond-tep="${g.tep}">${odMa(g)}</button>${g.yeu?.length ? html`<small class="mo">Chỗ yếu của tệp này: ${g.yeu.join('; ')}</small>` : ''}` : '';
  const pa = p => html`<div class="ond-hai"><div class="ond-a"><h4>Làm ngay</h4>${soan(p.a)}</div><div class="ond-b"><h4>Làm cho hết hẳn</h4>${soan(p.b)}</div></div><p class="ond-dung">${icon('canh')}<span>${p.dung}</span></p>`;
  const nut = (loai, i, p) => html`<div class="ond-nut">${d.giao ? html`<button type="button" class="nut be" data-ond-giao="${loai}|${i}">Đưa vào Duyệt việc</button>` : ''}${p.man && p.man !== 'suc-khoe' ? html`<a class="nut be" href="#${p.man}">Mở màn xử lý</a>` : ''}</div>`;
  const vu = (v, i) => html`<details class="khoi ond-vu ${v.den ? 'da-het' : v.muc}" ${i === 0 && !v.den ? 'open' : ''}><summary><span><strong>${v.tieu}</strong><small class="mo">${odKhi(v)}</small></span><span class="tt ${v.den ? 'tot' : OD_MUC[v.muc][1]}">${v.den ? 'Đã hết' : OD_MUC[v.muc][0]}</span></summary>
    <div class="ond-bon"><section><h3>1. Hiện trạng</h3>${ds(odHien(v))}</section>
      <section><h3>2. Nguyên nhân</h3>${v.goc.length ? html`<ul class="ond-goc">${v.goc.map((g, j) => html`<li><span class="tt ${g.chac === 'ro' ? 'xau' : 'chu-y'}">${g.chac === 'ro' ? 'Số đo chỉ thẳng' : 'Nghi ngờ'}</span><p>${g.chu}</p>${nutMa(v.goc.findIndex(x => x.tep === g.tep) < j ? { ...g, yeu: [] } : g)}${g.su_co ? html`<a href="#so-loi">Mở Sổ lỗi</a>` : ''}</li>`)}</ul>` : html`<p>Chưa đủ số để kết luận. Loại này hay gặp nhất: ${v.pa.goc}</p>`}</section>
      <section><h3>3. Làm nặng thêm</h3>${v.nang.length ? ds(v.nang) : html`<p class="mo">Không đo thấy yếu tố nào khác cùng lúc.</p>`}</section></div>
    <section class="ond-xl"><h3>4. Phương án</h3>${pa(v.pa)}${nut('vu', i, v.pa)}</section></details>`;
  ve(el, html`<div class="dau"><h1>Sức khỏe hệ thống</h1><button type="button" class="nut" data-ond-chep>${icon('chep')}Chép báo cáo</button></div>${skThe('on-dinh')}
    <section class="khoi ond-ket ${dang.some(v => v.muc === 'nguy') ? 'nguy' : dang.length || d.som.length ? 'canh' : 'tot'}"><div><h2>${dang.length ? `${dang.length} vụ việc chưa hết` : d.som.length ? 'Đang chạy ổn, có điều cần để ý' : 'Đang chạy ổn'}</h2><p>${d.vu.length - dang.length} vụ đã hết trong ${d.ngay} ngày, ${d.som.length} cảnh báo sớm, thiếu ${thieu.length} trên ${d.san.length} điều cần chuẩn bị.</p></div>
      <dl>${d.nay.map(n => html`<div class="${n.muc}"><dt>${n.ten}</dt><dd>${Math.round(n.so)}%</dd><small>nguy từ ${n.nguy}%</small></div>`)}${d.chay ? html`<div><dt>Web chạy</dt><dd>${fmt.so(d.chay.pt)}%</dd><small>dừng ${fmt.so(d.chay.phut)} phút, 7 ngày</small></div>` : ''}</dl></section>
    <h2 class="ond-muc">Vụ việc trong ${d.ngay} ngày</h2>${d.vu.length ? d.vu.map(vu) : html`<p class="khoi mo">Không có vụ việc nào.</p>`}
    <h2 class="ond-muc">Cảnh báo sớm</h2>${d.som.length ? html`<div class="khoi ond-som">${d.som.map((r, i) => html`<article><span class="tt ${OD_MUC[r.muc][1]}">${OD_MUC[r.muc][0]}</span><div><b>${r.tieu}</b><p>${r.ct}</p>${nutMa(r.cho)}<p class="mo">${r.pa.b[0]}</p></div>${nut('som', i, r.pa)}</article>`)}</div>` : html`<p class="khoi mo">Chưa thấy dấu hiệu nào đang đi về phía sự cố.</p>`}
    <h2 class="ond-muc">Đã chuẩn bị tới đâu</h2><ul class="khoi ond-san">${d.san.map(r => html`<li class="${r.dat ? 'dat' : 'thieu'}">${icon(r.dat ? 'xong' : 'canh')}<div><b>${r.ten}</b><p>${r.ct}</p>${r.lam ? html`<p class="mo">${r.lam}</p>` : ''}</div>${r.man ? html`<a class="nut be" href="#${r.man}">Mở</a>` : ''}</li>`)}</ul>
    <h2 class="ond-muc">Phương án chuẩn bị sẵn</h2><div class="ond-kich">${d.kich.map(p => html`<details class="khoi"><summary><span><strong>${p.ten}</strong><small class="mo">${p.nay || p.som}</small></span>${p.tt ? html`<span class="tt ${p.tt === 'dang' ? 'xau' : 'chu-y'}">${p.tt === 'dang' ? 'Đang xảy ra' : 'Đang tới gần'}</span>` : ''}</summary><p><b>Dấu hiệu:</b> ${p.som}</p><p><b>Hay do:</b> ${p.goc}</p>${pa(p)}</details>`)}</div>
    <p class="mo ond-chan">Nguyên nhân lấy từ số đo, gồm bản vừa lên, lượt gọi, lỗi, RAM. CRM không tự sửa mã: bấm Đưa vào Duyệt việc, duyệt rồi mới có người làm.${d.co_ma ? '' : ' Đang đọc mã lần đầu nên chưa chỉ được tệp, chừng nửa phút nữa mở lại.'}</p>`);
  skDoiThe(el);
  on(el, 'click', '[data-ond-chep]', async () => { try { await navigator.clipboard.writeText(odChu(d)); App.toast('Đã chép báo cáo'); } catch { App.toast('Trình duyệt không cho chép'); } });
  on(el, 'click', '[data-ond-giao]', b => { const [k, i] = b.dataset.ondGiao.split('|'); odGiao(d[k][i]); });
  on(el, 'click', '[data-ond-tep]', async b => { await ctTaiKieu(); ctMoTep(b.dataset.ondTep); });
};
