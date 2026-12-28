'use strict';
/* Hộp Khách chờ ở màn Tin nhắn, cho người chia khách: khách chưa ai phụ trách kèm người nên giao, và số khách bị bỏ sót theo ca.
   Khách lấy từ dự án (/api/chat/cho), ca làm lấy từ Trung tâm (/tt/api/cho-khach). CRM chỉ gợi ý, bấm Giao mới giao */
App.moChoKhach = ({ ngay = '', sau } = {}) => {
  const ma = document.documentElement.dataset.ma, S = { ngay: /^\d{4}-\d\d-\d\d$/.test(ngay) ? ngay : homNay(), trang: 1, ca: null };
  const phut = s => Math.max(0, Math.floor((Date.now() - Date.parse(s)) / 60000)), lau = p => p < 60 ? `${p} phút` : p < 1440 ? `${Math.floor(p / 60)} giờ` : `${Math.floor(p / 1440)} ngày`;
  const so1 = n => n === null ? '' : `${String(n).replace('.', ',')} phút`;
  const veDs = (o, d) => {
    const nguoi = [...d.nguoi].sort((a, b) => b.ca - a.ca || a.cho - b.cho || a.nay - b.nay), chon = r => html`<select data-ai aria-label="Giao cho ai">${r.goi_y ? '' : html`<option value="">Chọn người</option>`}${nguoi.map(n => html`<option value="${n.id}" ${n.id === r.goi_y ? 'selected' : ''}>${App.tenNV(n.id)}${S.ca && !n.ca ? ' (ngoài ca)' : ''}, giữ ${n.cho}</option>`)}</select>`;
    ve(o, html`${d.ds.length ? html`<p class="mo">${S.ca ? 'Người gợi ý đang trong ca và giữ ít khách chờ nhất.' : 'Chưa biết ai đang trong ca nên chưa gợi ý được.'} Bấm Giao thì mới giao.</p>
      <ul class="ck-ds">${d.ds.map(r => html`<li data-khach="${r.id}"><div><b class="cat">${r.ten || 'Khách chưa rõ tên'}</b><span class="ck-lau ${phut(r.cho_tu) >= 15 ? 'lau' : ''}">Chờ ${lau(phut(r.cho_tu))}</span><p class="cat mo">${r.trich || 'Ảnh hoặc nhãn dán'}</p></div><div class="ck-giao">${chon(r)}<button type="button" class="nut chinh" data-giao>Giao</button></div></li>`)}</ul>${d.tong > d.moi ? phanTrang({ tong: d.tong, trang: d.trang, moi: d.moi, coTrang: [d.moi] }) : ''}`
      : trong('Khách nào cũng đã có người phụ trách')}`);
  };
  const COT = [['khach', 'Khách nhắn'], ['phut', 'Trả lời sau'], ['qua', 'Chờ quá 5 phút'], ['sot', 'Bỏ sót'], ['con', 'Chưa trả lời']];
  const veCa = (o, d) => ve(o, html`${d.ca.length ? html`<div class="bang the"><table><thead><tr><th>Ca</th>${COT.map(([, t]) => html`<th class="phai-chu">${t}</th>`)}</tr></thead><tbody>${[...d.ca, ...(d.ca.length > 1 ? [{ ten: 'Cả ngày', gio: '', ...d.tong, cuoi: 1 }] : [])].map(c => html`<tr class="${c.cuoi ? 'dong-tong' : ''}"><td class="dau-the"><b>${c.ten}</b> <small class="mo">${c.gio}</small></td>${COT.map(([k, t]) => html`<td class="phai-chu so ${k === 'sot' && c.sot ? 'ck-sot' : ''}" data-nhan="${t}">${k === 'phut' ? so1(c.phut) || 'Chưa có' : fmt.so(c[k])}</td>`)}</tr>`)}</tbody></table></div>
    <p class="mo">Bỏ sót là khách chờ quá ${d.nguong[1]} phút trong giờ làm mà chưa ai trả lời. Khách nhắn ngoài giờ tính từ đầu ca sau. Trả lời sau là mức giữa của các lần trả lời.</p>` : trong('Ngày này không có ca làm')}`);
  return App.modal({
    tieuDe: 'Khách chờ trả lời', rong: 'rong ck-hop', than: html`<section><h3>Chưa ai phụ trách</h3><div data-ds><p class="mo">Đang tải...</p></div></section><section data-phan-ca hidden><div class="ck-dau"><h3>Theo ca</h3>${oNgay('ngay', S.ngay, { max: homNay(), min: congNgay(homNay(), -60), nhan: 'Ngày xem' })}</div><div data-ca></div></section>`,
    mo: d => {
      const oDs = $('[data-ds]', d), oCa = $('[data-ca]', d), hong = o => e => ve(o, html`<p class="nhac do" role="alert">${icon('canh')}<span>${e.message}</span></p>`);
      const taiDs = async () => { const m = await api.get('/api/chat/cho', { trang: S.trang, ca: (S.ca || []).join(',') }); S.trang = m.trang; veDs(oDs, m); };
      const taiCa = async () => { const n = S.ngay, m = await trungTam(`cho-khach?ma=${encodeURIComponent(ma)}&ngay=${n}`); if (n !== S.ngay) return; S.ca = m.trong_ca; veCa(oCa, m); };
      (async () => {
        if (App.trungTam) { $('[data-phan-ca]', d).hidden = false; ve(oCa, html`<p class="mo">Đang tải...</p>`); await taiCa().catch(hong(oCa)); } /* cần biết ai trong ca trước rồi mới gợi ý */
        await taiDs().catch(hong(oDs));
      })();
      on(d, 'change', '[name=ngay]', i => { if (!i.value) return; S.ngay = i.value; App.nap(oCa, taiCa).catch(hong(oCa)); });
      on(d, 'click', '.phan-trang [data-trang]', b => { S.trang = +b.dataset.trang; App.nap(oDs, taiDs).catch(hong(oDs)); });
      on(d, 'click', '[data-giao]', b => {
        const li = b.closest('[data-khach]'), uid = +$('[data-ai]', li).value; if (!uid) return App.toast('Chọn người nhận khách', 'loi');
        App.lam(b, async () => { try { await api.post('/api/chat/giao', { id: li.dataset.khach, uid }); } finally { await taiDs().catch(() => { }); } sau?.(); }, `Đã giao cho ${App.tenNV(uid)}`);
      });
    }
  });
};
