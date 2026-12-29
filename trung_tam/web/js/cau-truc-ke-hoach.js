'use strict';
/* Kế hoạch tái cấu trúc tổng thể: các đợt nối nhau, duyệt cả gói một lần (trung_tam/ct_ke_hoach.py) */
const ctKeHoach = async (noi, d, q, di) => {
  const r = await api.get(CTM + '/ke-hoach'), dang = Object.values(r.da).some(v => v.tt !== 'xong'), tepNut = t => html`<button type="button" class="ctm-lien" data-ctm-tep="${t}">${ctTen(t)}</button>`;
  const ds = (ten, a, m = 8) => a.length ? html`<div><dt>${ten}</dt><dd class="ctm-kt">${a.slice(0, m).map(tepNut)}${a.length > m ? html`<span class="mo">và ${a.length - m} tệp nữa</span>` : ''}</dd></div>` : '';
  if (!r.dot.length) return ve(noi, trong('Không còn chỗ nào cần tái cấu trúc', 'CRM tự soi lại sau mỗi bản mới.'));
  ve(noi, html`<section class="khoi ctm-kh"><div class="khoi-dau"><h2>Tái cấu trúc toàn hệ thống, một kế hoạch</h2>${r.giao && !dang ? html`<button type="button" class="nut chinh" data-ctm-duyet>Duyệt cả kế hoạch</button>` : dang ? html`<a class="tt dang ctm-da-giao" href="#so-yeu-cau?tab=duyet&ngan=hang">Đã duyệt</a>` : ''}</div>
      <p>Đụng ${fmt.so(r.tong.tep)} trên ${fmt.so(r.tong.het_tep)} tệp, ảnh hưởng ${fmt.so(r.tong.man)} trên ${fmt.so(r.tong.het_man)} chức năng. Các phần dính nhau nên không giao sửa lẻ: làm đúng thứ tự dưới đây, đợt sau dựa vào đợt trước.</p>
      <ol class="ctm-kd">${r.dot.map(x => html`<li><a href="#" data-ctm-toi="${x.ma}"><b>${x.so}</b><span>${x.ten}</span><small class="mo">${x.tep} tệp, ${x.man} chức năng</small></a></li>`)}</ol>
      <h3>Quy tắc chung của mọi đợt</h3><ul class="ctm-kl">${r.luat.map(t => html`<li>${t}</li>`)}</ul></section>
    ${r.dot.map(x => { const v = r.da[x.ma]; return html`<section class="khoi ctm-kh" data-ctm-dot="${x.ma}"><div class="khoi-dau"><h2>Đợt ${x.so}. ${x.ten}</h2><span>${v ? html`<span class="tt ${v.tt === 'xong' ? 'tot' : 'dang'}">${v.ma}, ${v.ten_tt}</span> ` : ''}<span class="tt ${{ cao: 'xau', vua: 'chu-y', thap: 'tot' }[x.rui]}">Rủi ro ${{ cao: 'cao', vua: 'vừa', thap: 'thấp' }[x.rui]}</span></span></div>
      <p><b>${x.dich}</b> ${x.vi}</p><ul class="ctm-kv">${x.viec.map(w => html`<li><b class="so">${fmt.so(w.so)}</b><span><b>${w.ten}</b><small class="mo">${w.lam}</small></span></li>`)}</ul>
      <dl class="ctm-ka"><div><dt>Phạm vi</dt><dd>${x.tep} tệp, ${x.man} chức năng</dd></div><div><dt>Xong khi</dt><dd>${x.qua}</dd></div>${ds('Tệp gốc, làm riêng sau cùng', x.goc)}${ds('Hỏi bạn trước khi lên', x.hoi)}</dl>
      ${x.cum.length ? html`<details><summary>${x.so_cum} cụm tệp phải sửa trọn cùng nhau, ${x.le} tệp đứng riêng</summary><ol class="ctm-kc">${x.cum.map(c => html`<li class="ctm-kt">${c.slice(0, 14).map(tepNut)}${c.length > 14 ? html`<span class="mo">và ${c.length - 14} tệp nữa</span>` : ''}</li>`)}</ol></details>` : ''}</section>`; })}
    ${r.nhieu.length ? html`<section class="khoi ctm-kh"><h2>Tệp bị đụng ở nhiều đợt nhất</h2><p class="mo">Nơi dễ vỡ nhất. Đang tái cấu trúc thì không nhận tính năng mới ở các tệp này.</p><ul class="ctm-kl">${r.nhieu.map(([t, n]) => html`<li>${tepNut(t)}, ${n} đợt</li>`)}</ul></section>` : ''}`);
  on(noi, 'click', '[data-ctm-toi]', (b, e) => { e?.preventDefault(); $(`[data-ctm-dot="${b.dataset.ctmToi}"]`, noi).scrollIntoView({ block: 'start', behavior: 'smooth' }); });
  on(noi, 'click', '[data-ctm-duyet]', () => App.modal({ tieuDe: 'Duyệt cả kế hoạch', huongDan: 'suc-khoe', nut: `Duyệt ${r.dot.length} đợt`,
    than: html`<p>${r.dot.length} đợt vào Sổ yêu cầu cùng lúc, đúng thứ tự. Đợt trước chưa đạt điều kiện thì đợt sau chưa được làm.</p><p>Duyệt ở đây là đồng ý kế hoạch. Tệp về quyền, lương, tiền vẫn phải hỏi bạn trước khi đưa lên.</p>`,
    luu: async () => { const k = await api.post(CTM + '/ke-hoach', { dau: r.dau }); await ctKeHoach(noi, d, q, di); setTimeout(() => ctGiaoXong({ ma: k.ma.join(', '), ids: k.ids, khoa_doc: k.khoa_doc })); } }));
};
