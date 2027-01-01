'use strict';
/* Phiếu lệnh chuẩn của một việc ở Duyệt việc: xem đúng chữ agent sẽ nhận, điền mục còn thiếu (yc_phieu.py) */
const YCP = '/tt/api/so-yeu-cau/phieu';
const ycPhieu = async r => {
  const d = await api.get(YCP, { id: r.id }), p = d.phieu, sua = r.tt !== 'gui' && r.tt !== 'xong', TEN = { muc_tieu: 'Mục tiêu', phai: 'Phải làm', khong: 'Không được làm', xong: 'Xong khi' };
  const doan = (k, nhan, goi) => o(nhan, html`<textarea name="${k}" rows="2" maxlength="600">${p[k]}</textarea>`, { ca: true, goi }), cau = (k, goi) => o(TEN[k], html`<textarea name="${k}" rows="3">${p[k].join('\n')}</textarea>`, { ca: true, goi }), tach = v => (v || '').split('\n').map(t => t.replace(/^\s*[-*•]\s*/, '').trim()).filter(Boolean);
  return App.modal({ tieuDe: `Phiếu lệnh ${d.ma}`, rong: 'dt-hop', nut: 'Lưu phiếu', keo: true, than: html`${d.thieu.length ? html`<p class="nhac vang">${icon('canh')}<span>Còn thiếu: ${d.thieu.map(k => TEN[k].toLowerCase()).join(', ')}. Để trống thì đội phải điền đủ trước khi viết mã.</span></p>` : html`<p class="nhac">${icon('xong')}<span>Đủ bốn mục bắt buộc.</span></p>`}
    ${sua ? html`<div class="luoi mot">${doan('muc_tieu', 'Mục tiêu')}${doan('pham_vi', 'Phạm vi', 'Màn nào, phần nào')}${cau('phai', 'Mỗi dòng một ý')}${cau('khong')}${cau('xong', 'Viết sao cho thử là biết đạt hay chưa')}${doan('vi_du', 'Ví dụ')}</div>` : html`<p class="mo">Việc đã giao đội nên phiếu không đổi được.</p>`}
    <details class="dt-tho"><summary>Xem đúng chữ agent nhận</summary><pre>${d.chu}</pre></details>`,
  luu: sua ? async f => { await api.post(YCP, { id: r.id, cau: d.cau, phieu: { muc_tieu: f.muc_tieu, pham_vi: f.pham_vi, vi_du: f.vi_du, phai: tach(f.phai), khong: tach(f.khong), xong: tach(f.xong) } }); App.toast(`Đã lưu phiếu ${d.ma}`); } : undefined });
};
