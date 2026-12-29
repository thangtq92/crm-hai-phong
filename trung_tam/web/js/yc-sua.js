'use strict';
/* Thêm, sửa, xóa yêu cầu và mức ưu tiên trong thẻ Duyệt việc (yc_sua.py) */
const YCS = '/tt/api/so-yeu-cau/muc';
const YCS_MAU = { 1: 'do', 2: 'cam', 3: 'xanh', 4: 'mo' };
const ycUu = (r, ten) => html`<span class="yc-uu ${YCS_MAU[r.uu]}">${ten[r.uu]}</span>`;
const ycMucChon = (ten, uu) => html`<div class="o ca"><span>Mức ưu tiên</span><div class="yc-muc" role="radiogroup" aria-label="Mức ưu tiên">${Object.entries(ten).map(([k, t]) => html`<label class="${YCS_MAU[k]}"><input type="radio" name="uu" value="${k}" ${+k === uu ? 'checked' : ''}>${t}</label>`)}</div></div>`;

/* r trống là thêm mới. Thêm thì kèm ảnh được luôn */
const ycSoan = async (ten, r) => {
  await App.viecChung(); let anh;
  return App.modal({ tieuDe: r ? `Sửa ${r.ma}` : 'Thêm yêu cầu', nut: r ? 'Lưu' : 'Thêm', huongDan: 'so-yeu-cau', keo: true, than: html`
    ${o('Cần Claude làm gì', html`<textarea name="hoi" rows="6" maxlength="2000" required>${r ? r.hoi : ''}</textarea>`, { bat: true, ca: true, goi: r?.tt === 'gui' ? 'Việc này đã gửi Claude. Sửa chữ thì nó về lại ô Chờ gọi Claude để gửi lại.' : 'Ghi rõ màn nào, muốn khác hiện nay ở chỗ nào.' })}${ycMucChon(ten, r ? r.uu : 3)}
    ${r ? '' : html`<div class="yc-them" data-them></div><label class="yc-duyet-luon"><input type="checkbox" name="duyet" checked> Duyệt luôn, đưa vào ô Chờ gọi Claude</label>`}`,
    mo: h => { if (!r) anh = App.VC.oTep($('[data-them]', h), { anh: 10, link: 0, duong: YCA }); },
    luu: async f => {
      const chung = { hoi: f.hoi, uu: +f.uu };
      if (r) { const k = await api.post(YCS, { viec: 'sua', id: r.id, ...chung }); App.toast(k.ve_hang ? `Đã lưu, ${r.ma} về ô Chờ gọi Claude` : 'Đã lưu'); return App.lamMoi(); }
      const t = await anh.lay(), k = await api.post(YCS, { viec: 'them', ...chung, tt: f.duyet ? 'hang' : 'moi' });
      if (t.anh.length) await api.post(YCA + '/sua', { viec: 'them', yc: k.id, anh: t.anh }).catch(e => App.toast(`Đã thêm ${k.ma} nhưng ảnh chưa lưu được: ${e.message}`, 'loi'));
      App.toast(`Đã thêm ${k.ma}`); App.diToi('so-yeu-cau', { tab: 'duyet', ...(f.duyet ? { ngan: 'hang' } : {}) }); App.lamMoi();
    } });
};
const ycXoa = async (ids, ten) => {
  if (!await App.hoi(`Xóa ${ten}? Ảnh kèm theo cũng xóa, không lấy lại được.`, { nut: 'Xóa', nguy: true })) return;
  const r = await api.post(YCS, { viec: 'xoa', ids }); App.toast(`Đã xóa ${r.so} yêu cầu`); App.lamMoi();
};
