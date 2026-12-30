'use strict';
/* Danh sách tệp Word, Excel, PDF của một bản ghi, dùng ở hồ sơ nhân viên, hợp đồng, hồ sơ dự án.
   duong: đường API nhận tệp; q: phần nói rõ gắn vào đâu; tệp tải về ở duong + '/tai', bỏ ở duong + '/bo'. Xong mỗi lượt phát sự kiện doi-tep để màn tải lại.
   Tệp quá TEP_TOI_DA thì cảnh báo rõ tên, dung lượng và không gửi đi; máy chủ (loi/crm/kho_tep.py) kiểm lại */
const TEP_MB = 1048576, TEP_TOI_DA = 10 * TEP_MB, TEP_DUOI = { pdf: 'PDF', doc: 'Word', docx: 'Word', xls: 'Excel', xlsx: 'Excel' };
const nangTep = n => n >= TEP_MB ? `${(n / TEP_MB).toFixed(1).replace('.', ',')} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;
const oTep = ({ ds, sua, duong, q = {}, rong = 'Chưa có tệp nào.', goi = '' }) => html`<div class="kho-tep" data-kho-tep="${duong}" data-q="${new URLSearchParams(q)}">
  ${ds.length ? html`<ul>${ds.map(t => html`<li><i class="${TEP_DUOI[t.duoi]}" aria-hidden="true">${TEP_DUOI[t.duoi]}</i><div><a href="${duong.startsWith('/tt/') ? '' : GOC}${duong}/tai?id=${t.id}" download="${t.ten}">${t.ten}</a><small>${nangTep(t.nang)}, ${fmt.ngay(t.luc.slice(0, 10))}</small></div>${sua ? html`<button type="button" class="nut-icon" data-bo-tep="${t.id}" data-ten="${t.ten}" aria-label="Bỏ tệp ${t.ten}" title="Bỏ tệp">${icon('xoa')}</button>` : ''}</li>`)}</ul>` : rong ? html`<p class="mo">${rong}</p>` : ''}
  ${sua ? html`<div class="kho-tep-them"><button type="button" class="nut be" data-chon-tep>${icon('len')}<span>Tải tệp lên</span></button><small class="mo">Word, Excel, PDF, tối đa ${TEP_TOI_DA / TEP_MB} MB mỗi tệp${goi ? '. ' + goi : ''}</small></div>` : ''}</div>`;
const baoTep = (tieuDe, ds, chu) => App.modal({ tieuDe, rong: 'nho', than: html`<div class="kho-tep-bao"><ul>${ds.map(([t, v]) => html`<li><b>${t}</b><span>${v}</span></li>`)}</ul><p class="mo">${chu}</p><button type="button" class="nut chinh" data-dong>Đã hiểu</button></div>` });
async function guiTep(khung, nut, cac) {
  const nang = cac.filter(f => f.size > TEP_TOI_DA), gui = cac.filter(f => f.size <= TEP_TOI_DA), hong = []; let xong = 0, trung = 0;
  if (nang.length) baoTep(`Cảnh báo: ${nang.length > 1 ? `${nang.length} tệp` : 'tệp'} nặng quá ${TEP_TOI_DA / TEP_MB} MB`, nang.map(f => [f.name, nangTep(f.size)]), `Tệp này chưa được tải lên. Nén lại, giảm chất lượng bản quét hoặc tách thành nhiều tệp nhỏ rồi tải lại.${gui.length ? ' Các tệp còn lại vẫn đang được tải lên.' : ''}`);
  if (!gui.length) return;
  const chu = $('span', nut), cu = chu.textContent; nut.disabled = true;
  for (const [i, f] of gui.entries()) {
    chu.textContent = gui.length > 1 ? `Đang tải ${i + 1}/${gui.length}` : 'Đang tải lên';
    try { const r = await api.upload(khung.dataset.khoTep, f, khung.dataset.q, 180000); if (r.da_co) trung++; else xong++; } catch (e) { hong.push([f.name, e.message]); if (e.ma === 401) break; }
  }
  nut.disabled = false; chu.textContent = cu;
  if (xong || trung) App.toast([xong && `Đã tải lên ${xong} tệp`, trung && `${trung} tệp đã có sẵn, không thêm lại`].filter(Boolean).join('. '));
  if (hong.length) baoTep('Có tệp chưa tải lên được', hong, 'Sửa theo lời báo ở từng tệp rồi tải lại.');
  if (xong || trung) khung.dispatchEvent(new Event('doi-tep', { bubbles: true }));
}
document.addEventListener('click', async e => {
  const nut = e.target.closest?.('[data-chon-tep], [data-bo-tep]'), khung = nut?.closest('[data-kho-tep]'); if (!khung) return;
  e.preventDefault();
  if ('chonTep' in nut.dataset) { const i = document.createElement('input'); i.type = 'file'; i.multiple = true; i.accept = Object.keys(TEP_DUOI).map(d => '.' + d).join(); i.onchange = () => { if (i.files.length) guiTep(khung, nut, [...i.files]); }; return i.click(); }
  if (await App.hoi('Bỏ tệp này?', { nut: 'Bỏ tệp', nguy: true, giaiThich: `${nut.dataset.ten} không còn hiện ở đây nữa.` })) await App.lam(nut, async () => { await api.post(khung.dataset.khoTep + '/bo', { id: +nut.dataset.boTep }); App.toast('Đã bỏ tệp'); khung.dispatchEvent(new Event('doi-tep', { bubbles: true })); });
});
