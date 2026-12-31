'use strict';
/* Thêm, sửa, xóa yêu cầu và mức ưu tiên trong thẻ Duyệt việc (yc_sua.py) */
const YCS = '/tt/api/so-yeu-cau/muc';
const YCS_MAU = { 1: 'do', 2: 'cam', 3: 'xanh', 4: 'mo' };
const ycUu = (r, ten) => html`<span class="yc-uu ${YCS_MAU[r.uu]}">${ten[r.uu]}</span>`;

/* r trống là thêm mới, san là phần điền sẵn. Thêm thì kèm ảnh được luôn; sửa thì ảnh nằm ở hộp chi tiết. Form dùng chung với nhân viên (yc-form.js) */
const ycSoan = (d, r, san) => App.ycForm({
  tieuDe: r ? `Sửa ${r.ma}` : 'Thêm yêu cầu', nut: r ? 'Lưu' : 'Thêm', ten: d, r: r ? { ...r, anh: [] } : san && { tieu: '', loai: '', uu: 3, anh: [], ...san }, cu: !!r && !(r.tieu && r.loai), mo: 1870, anh: 10, duong: r ? '' : YCA,
  dan: r?.tt === 'gui' ? 'Việc này đã giao đội. Sửa chữ thì nó về lại ô Chờ đội nhận.' : r?.nguoi ? 'Người gửi và cả công ty đọc được phần chữ này.' : 'Ghi rõ màn nào, muốn khác hiện nay ở chỗ nào.',
  them: r ? '' : html`<label class="yc-duyet-luon"><input type="checkbox" name="duyet" checked> Duyệt luôn, đưa vào ô Chờ đội nhận</label>`,
  luu: async ({ anh, bo, ...v }, f) => {
    if (r) { const k = await api.post(YCS, { viec: 'sua', id: r.id, ...v }); App.toast(k.ve_hang ? `Đã lưu, ${r.ma} về ô Chờ đội nhận` : 'Đã lưu'); return App.lamMoi(); }
    const k = await api.post(YCS, { viec: 'them', ...v, tt: f.duyet ? 'hang' : 'moi' });
    if (anh.length) await api.post(YCA + '/sua', { viec: 'them', yc: k.id, anh }).catch(e => App.toast(`Đã thêm ${k.ma} nhưng ảnh chưa lưu được: ${e.message}`, 'loi'));
    App.toast(`Đã thêm ${k.ma}`); App.diToi('so-yeu-cau', { tab: 'duyet', ...(f.duyet ? { ngan: 'hang' } : {}) }); App.lamMoi();
  } });
const ycXoa = async (ids, ten, nv) => {
  if (!await App.hoi(`Xóa ${ten}? Ảnh kèm theo cũng xóa, không lấy lại được.${nv ? ' Người gửi không được báo. Muốn báo lý do thì chọn Loại trừ.' : ''}`, { nut: 'Xóa', nguy: true })) return;
  const r = await api.post(YCS, { viec: 'xoa', ids }); App.toast(`Đã xóa ${r.so} yêu cầu`); App.lamMoi();
};
