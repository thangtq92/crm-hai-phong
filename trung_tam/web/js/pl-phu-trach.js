'use strict';
/* Người phụ trách của bốn đội AI (nv_ai_phu_trach.py), nằm ở Báo cáo đội AI: mỗi đội, mỗi dự án chọn một người thật. toi: mở từ nút Chọn người ở tin thì cuộn tới đây */
const PPT = '/tt/api/doi-ai/phu-trach';
const vePhuTrach = async (el, toi) => {
  let d;
  try { d = await api.get(PPT); } catch (e) { return ve(el, html`<h2>${icon('khach')}Người phụ trách</h2><p class="mo">${e.message}</p>`); }
  const dong = (k, n) => {
    const cu = n.tk && n.loi ? [[n.tk, `${d.nguoi[n.tk] || 'Người đã xóa'}, không dùng được`]] : [], co = n.chon.map(i => [i, d.nguoi[i]]);
    const nhac = n.loi ? `${n.loi}. Chọn người khác.` : n.vuong ? `${fmt.so(n.vuong)} việc người này chưa mở được màn nên chưa giao` : '';
    return html`<li><span>${n.ten}</span>${chon('tk', [...cu, ...co], n.tk || '', { rong: n.chon.length ? 'Chưa chọn' : 'Chưa có ai vào được dự án này', nhan: `Người phụ trách ${k.ten}, ${n.ten}` })}${nhac ? html`<small class="xau">${nhac}</small>` : ''}</li>`;
  };
  const hien = () => {
    const thieu = d.doi.reduce((t, k) => t + k.noi.filter(n => !n.tk || n.loi).length, 0);
    ve(el, html`<h2>${icon('khach')}Người phụ trách${thieu ? html` <span class="tt chu-y">${fmt.so(thieu)} chỗ chưa có</span>` : ''}</h2>
      <p class="mo">Chỗ nào có số kẹt thì đội AI nhắc người này và gợi ý cách làm. Người đó bấm Tôi nhận mới tính là đã giao. Chưa chọn thì mỗi ngày nhóm chỉ có một tin đếm số việc.</p>
      <div class="pdb-pt-luoi">${d.doi.map(k => html`<div data-doi="${k.ma}"><h3>${k.ten}</h3><ul>${k.noi.map(n => dong(k, n))}</ul></div>`)}</div>`);
    $$('[data-doi]', el).forEach((h, i) => $$('select', h).forEach((s, j) => { s.dataset.da = d.doi[i].noi[j].da; s.disabled = s.options.length < 2; }));
  };
  hien();
  el.onchange = async e => {
    const s = e.target.closest('select'); if (!s) return;
    const tk = +s.value || 0;
    await App.lam(s, async () => { d = await api.post(PPT, { doi: s.closest('[data-doi]').dataset.doi, da: s.dataset.da, tk }); App.toast(tk ? 'Đã chọn người phụ trách' : 'Đã bỏ chọn'); });
    hien();
  };
  if (!toi) return;
  /* Khung màn gắn vào trang rồi mới cuộn về đầu, khối phía trên còn cao thêm khi có số: cuộn lại tới khi yên, người dùng đã tự cuộn thì thôi */
  const dung = new AbortController(); ['wheel', 'touchstart', 'keydown'].forEach(s => addEventListener(s, () => dung.abort(), { once: true, passive: true, signal: dung.signal }));
  for (const cho of [0, 150, 400, 900, 1600]) { await new Promise(r => setTimeout(r, cho)); if (dung.signal.aborted) return; if (el.isConnected) el.scrollIntoView({ block: 'start' }); }
  dung.abort();
};
