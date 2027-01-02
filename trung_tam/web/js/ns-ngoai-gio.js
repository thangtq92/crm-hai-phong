'use strict';
/* Thẻ Ngoài giờ của màn Bảng công: trong tháng ai làm ngoài ca, những ngày nào, để chia lại việc. Dữ liệu: /tt/api/ns/ngoai-gio (trung_tam/ngoai_gio.py).
   Xếp theo tên, không xếp hạng, không tô đỏ ai */
(() => {
  const ngay = i => html`<li><span>${thuNgay(i.ngay).replace(/\/\d{4}$/, '')}${i.nghi ? html`<small class="mo">Ngày nghỉ</small>` : ''}</span><span class="so mo">${i.vao} tới ${i.ra}</span><b class="so">${NS.phut(i.phut)}</b></li>`;
  NS.veNgoaiGio = async (el, q) => {
    const trang = +q.trang || 1, moi = soDong(), D = await api.get('/tt/api/ns/ngoai-gio', { thang: q.thang, trang, moi }), di = them => App.diToi('bang-cong', NS.sach({ tab: 'ngoai-gio', thang: q.thang, ...them }));
    ve(el, html`${NS.thanhThang(D.thang)}
      <p class="mo nho-chu ng-chu">${D.tong ? `${D.tong} trong ${D.nguoi} người có làm ngoài giờ. ` : ''}Tính từ giờ Bắt đầu, Kết thúc, bỏ qua ngày lệch dưới ${D.tu} phút. Chỉ để chia lại việc, không tính vào công hay lương.${D.ca_nay ? ' Tháng này chốt công từ trước khi CRM giữ giờ ca, nên đang so với ca hiện nay. Đổi ca thì số ở đây đổi theo.' : ''}</p>
      ${D.ds.length ? html`<div class="bang the ng-bang">${phanTrang({ tong: D.tong, trang, moi })}<table><thead><tr><th>Nhân viên</th><th class="phai-chu">Số ngày</th><th class="phai-chu">Ngày nghỉ vẫn làm</th><th class="phai-chu">Giờ ngoài ca</th><th class="phai-chu">Đơn làm thêm đã duyệt</th><th></th></tr></thead><tbody>${D.ds.map((r, i) => html`<tr>
        <td class="dau-the">${NS.nguoi(r.nv, r.nv.phong)}</td><td class="phai-chu so" data-nhan="Số ngày">${r.so_ngay}</td><td class="phai-chu so" data-nhan="Ngày nghỉ vẫn làm">${r.ngay_nghi || '0'}</td><td class="phai-chu so" data-nhan="Giờ ngoài ca"><b>${NS.phut(r.phut)}</b></td><td class="phai-chu so" data-nhan="Đơn làm thêm đã duyệt">${r.them ? NS.phut(r.them) : 'Không có'}</td><td class="phai-chu ca-dong"><button type="button" class="nut be" data-ng="${i}">Xem ngày</button></td></tr>`)}</tbody></table></div>`
        : html`<div class="khoi">${trong('Tháng này không có ai làm ngoài giờ', 'Ai bấm Bắt đầu sớm, Kết thúc muộn hoặc làm ngày nghỉ sẽ hiện ở đây.')}</div>`}`);
    setTimeout(() => $('.ns-dau-tab .tab [data-tab=ngoai-gio][aria-pressed=true]')?.scrollIntoView({ block: 'nearest', inline: 'end' }), 400); /* thẻ cuối hàng: nút hướng dẫn hiện ra sau làm hàng thẻ hẹp lại, điện thoại bị cắt chữ */
    NS.ganThang(el, t => di({ thang: t === D.nay.slice(0, 7) ? '' : t }));
    on(el, 'click', '[data-ng]', b => { const r = D.ds[+b.dataset.ng]; App.modal({ tieuDe: r.nv.ten, rong: 'nho', than: html`<p class="mo">${NS.chuThang(D.thang)}: ${r.so_ngay} ngày, ${NS.phut(r.phut)} ngoài ca.</p><ul class="ng-ds">${r.ngay.map(ngay)}</ul>` }); });
  };
})();
