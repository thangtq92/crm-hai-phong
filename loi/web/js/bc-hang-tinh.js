'use strict';
/* Tỉnh nào nên dùng hãng nào: phần đầu các báo cáo Giao hàng ở mục Phân tích. Chỉ gợi ý, không đổi hãng. Số do bc_hang_tinh.py tính */
(() => {
  const so = v => v.toLocaleString('vi-VN'), noi = ds => ds.join(', ');
  const nhan = (r, d) => ({
    goi_y: ['tot', `Nên dùng ${r.nen[0]}`, r.luu_y.join('. ')],
    tuong_duong: ['dang', 'Tương đương', `${noi(r.nen)} chênh ít, chưa chọn được.${r.kem.length ? ` ${noi(r.kem)} hoàn cao hơn rõ` : ''}`],
    mot_hang: ['chu-y', 'Chưa so được', `Chỉ ${r.hang[0].ten} đủ ${d.du} đơn`],
    chua_du: ['chu-y', 'Chưa đủ số', `Chưa hãng nào đủ ${d.du} đơn`],
  })[r.kl];
  /* Thiếu số thì nói thiếu, không ghi 0 */
  const ngay = h => h.ngay == null ? html`<span class="mo">thiếu ngày giao</span>` : html`<span title="Trung bình ${so(h.ngay_tb)} ngày, tính trên ${fmt.so(h.ngay_n)} đơn có đủ ngày gửi và ngày nhận">${so(h.ngay)} ngày</span>`;
  const phi = h => h.phi == null ? html`<span class="mo">thiếu phí</span>` : html`<span>phí ${fmt.tien(h.phi)}${h.phi_n < h.don ? html`<small>thiếu ${fmt.so(h.don - h.phi_n)} đơn</small>` : ''}</span>`;
  const dong = (h, r, d) => html`<li class="${r.kl === 'goi_y' && r.nen[0] === h.ten ? 'ht-chon' : ''}"><b>${h.ten}</b><span>${fmt.so(h.don)} đơn</span>${h.du ? html`<span>hoàn ${so(h.tl)}%</span>${ngay(h)}${d.phi ? phi(h) : ''}` : html`<span class="mo ht-it">chưa đủ số</span>`}</li>`;
  const bang = (d, ds) => html`<div class="bang the ht-bang"><table><thead><tr><th>Tỉnh</th><th>Gợi ý</th><th>Từng hãng</th></tr></thead><tbody>${ds.map(r => { const [mau, ten, vi] = nhan(r, d); return html`<tr>
    <td class="dau-the"><b>${r.tinh}</b><small>${fmt.so(r.don)} đơn</small></td><td class="ca-dong"><span class="tt ${mau}">${ten}</span><small>${vi}</small></td><td class="ca-dong"><ul class="ht-hang">${r.hang.map(h => dong(h, r, d))}</ul></td></tr>`; })}</tbody></table></div>`;

  App.hangTinh = (host, loc) => host && App.nap(host, async () => {
    const d = await api.get('/api/bao_cao/tuy_chinh/hang_tinh', loc);
    const sot = [d.dang && `${fmt.so(d.dang)} đơn đang giao`, d.khong_hang && `${fmt.so(d.khong_hang)} đơn chưa ghi hãng`, d.khong_tinh && `${fmt.so(d.khong_tinh)} đơn không rõ tỉnh`].filter(Boolean);
    ve(host, html`<section class="ht-khoi"><h3 class="tc-h3">Tỉnh nào nên dùng hãng nào</h3>
      <p class="mo">Đơn có kết quả từ ${fmt.ngay(d.tu)} đến ${fmt.ngay(d.den)}${d.doi ? `, lấy đủ ${soNgay(d.tu, d.den) + 1} ngày cho đủ đơn` : ''}. Chỉ là gợi ý theo tỷ lệ hoàn, CRM không tự đổi hãng.</p>
      ${d.ds.length ? html`<div data-ht-bang></div>` : BCB.trong('Chưa có đơn nào vừa có kết quả vừa ghi hãng và tỉnh.')}
      <p class="mo bcb-chan">Số ngày đếm từ ngày gửi tới ngày khách nhận${d.phi ? ', phí là phí trả hãng mỗi đơn' : ''}; ${d.phi ? 'cả hai lấy' : 'lấy'} số ở giữa. Tỉnh gộp theo 34 tỉnh mới. Phần này theo ngày đơn có kết quả nên số có thể khác các số còn lại của báo cáo.${sot.length ? ` Chưa tính ${noi(sot)}.` : ''}</p></section>`);
    if (d.ds.length) App.chiaTrang($('[data-ht-bang]', host), d.ds, ds => bang(d, ds));
  }).catch(e => App.toast(e.message, 'loi'));
})();
