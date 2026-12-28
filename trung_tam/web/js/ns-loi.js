'use strict';
/* Lịch sử lỗi theo ngày: đi trễ, về sớm, vắng, quên bấm giờ, trượt điểm danh. Dùng cho hai màn: Chấm công (của mình) và Bảng công (người quản lý).
   NS.veLoi(el, q, man): man = 'cham-cong' hoặc 'bang-cong'. Dữ liệu: /tt/api/ns/dd/loi (NHAN-SU.md) */
(() => {
  const MAU = { muon: 'chu-y', som: 'chu-y', vang: 'xau', quen: 'moi', dd: 'xau' }, API = '/tt/api/ns/dd/';
  const mieuTa = r => r.loai === 'muon' ? `Trễ ${NS.phut(r.phut)}, vào lúc ${r.vao}` : r.loai === 'som' ? `Về sớm ${NS.phut(r.phut)}, ra lúc ${r.ra}` : r.loai === 'vang' ? r.cong === .5 ? 'Vắng nửa ngày, không có đơn' : `Vắng ${NS.cong(r.cong)} công, không có đơn`
    : r.loai === 'quen' ? r.thieu === 'ra' ? `Vào ${r.vao}, không bấm Kết thúc` : `Ra ${r.ra}, không bấm Bắt đầu` : `Gọi lúc ${r.goi.slice(11, 16)}, hết giờ lúc ${r.het.slice(11, 16)}, không bấm`;
  const ketQua = r => r.bo_luc ? NS.nhan(r.bo ? ['Đã bỏ lỗi', 'tot'] : ['Giữ nguyên', 'dung']) : r.gt_luc ? NS.nhan(['Chờ xem giải trình', 'chu-y']) : '';
  const chiTiet = r => html`${mieuTa(r)}${r.giai_trinh ? html`<small class="nx-gt">Giải trình: ${r.giai_trinh}</small>` : ''}${r.bo_luc ? html`<small class="mo">${r.bo_ten || 'Quản lý'} ${r.bo ? 'bỏ lỗi' : 'giữ nguyên'}${r.bo_ly_do ? `: ${r.bo_ly_do}` : ''}</small>` : ''}`;

  const hopGiaiTrinh = (r, han) => App.modal({
    tieuDe: 'Giải trình lỡ điểm danh', rong: 'nho', nut: 'Gửi giải trình',
    than: html`<p>${thuNgay(r.ngay)}, gọi lúc ${r.goi.slice(11, 16)}.</p><div class="tt-tren">${o('Lúc đó bạn đang làm gì', html`<textarea name="nd" rows="4" maxlength="500" placeholder="Ví dụ: đang họp với khách ở phòng họp"></textarea>`, { bat: true, goi: `Chỉ gửi được một lần, trong ${han} ngày` })}</div>`,
    luu: async f => { await api.post(API + 'giai-trinh', { id: r.id, nd: f.nd }); App.toast('Đã gửi giải trình cho người quản lý'); setTimeout(App.lamMoi); },
  });
  const hopXet = r => {
    const gui = (bo, d) => api.post(API + 'xet', { id: r.id, bo, ly_do: $('[name=ly_do]', d).value }).then(() => { App.toast(bo ? 'Đã bỏ lỗi' : 'Đã giữ nguyên lỗi'); setTimeout(App.lamMoi); });
    const d = App.modal({
      tieuDe: 'Xét lỗi điểm danh', rong: 'nho', nut: 'Bỏ lỗi', luu: (f, d_) => gui(true, d_),
      than: html`<div class="nx-xet">${NS.nguoi(r.nv)}</div><p class="tt-tren">${thuNgay(r.ngay)}. ${mieuTa(r)}.</p>${r.giai_trinh ? html`<blockquote class="nx-trich">${r.giai_trinh}</blockquote>` : html`<p class="mo">Người này chưa gửi giải trình.</p>`}
        ${o('Lý do', html`<input name="ly_do" maxlength="300" autocomplete="off" value="${r.bo_ly_do}">`, { goi: 'Bỏ lỗi thì phải ghi lý do. Người bị ghi lỗi sẽ đọc được' })}`,
    });
    const b = document.createElement('button'); b.type = 'button'; b.className = 'nut'; b.textContent = 'Giữ nguyên';
    $('footer .chinh', d).before(b); b.addEventListener('click', () => App.lam(b, () => gui(false, d)).then(ok => ok && d.dong()));
  };

  const so = (v, chu, mau) => v ? html`<span class="nx-so ${mau}">${chu}</span>` : '';
  const the = (t, chon_) => html`<button type="button" class="nx-the" data-nv="${t.nv.id}" aria-pressed="${String(chon_)}">${NS.nguoi(t.nv)}<div class="nx-cong"><b class="so">${t.ngay_du}<i>/${t.so_ngay_phai_lam}</i></b><small>ngày đủ</small></div>
    <div class="nx-dem">${so(t.vang, `Vắng ${NS.cong(t.vang)}`, 'do')}${so(t.dd_lo, `Trượt điểm danh ${t.dd_lo}`, 'do')}${so(t.lan_muon, `Trễ ${t.lan_muon} lần, ${NS.phut(t.phut_muon)}`, 'vang')}${so(t.lan_som, `Về sớm ${t.lan_som}`, 'vang')}${so(t.quen, `Quên bấm ${t.quen}`, 'xanh')}${so(t.dd_bo, `Đã bỏ ${t.dd_bo} lỗi`, '')}${coLoi(t) ? '' : so(1, 'Không có lỗi', 'tot')}</div></button>`;
  const coLoi = t => t.vang || t.dd_lo || t.lan_muon || t.lan_som || t.quen;

  NS.veLoi = async (el, q, man) => {
    const toi = man === 'cham-cong', trang = +q.trang || 1, moi = soDong(), D = await api.get(API + 'loi', { thang: q.thang, nv: toi ? 'toi' : q.nv, loai: q.loai, trang, moi });
    const di = them => App.diToi(man, NS.sach({ tab: 'loi', thang: q.thang, nv: toi ? '' : q.nv, loai: q.loai, ...them }));
    const tong = Object.keys(D.loai).reduce((s, k) => s + D.so[k], 0), nut = (k, ten, n) => html`<button type="button" data-loai="${k}" aria-pressed="${String((q.loai || '') === k)}">${ten}${n ? html` <b class="so">${n}</b>` : ''}</button>`;
    const nguoi = toi ? [] : [...D.tom].sort((a, b) => a.nv.ten.localeCompare(b.nv.ten, 'vi')), ds = toi ? [] : D.tom.filter(t => q.nv || coLoi(t)), sach = D.tom.length - D.tom.filter(coLoi).length;
    const locNguoi = toi ? '' : q.nv ? html`<button type="button" class="nut be" data-moi-nguoi>${icon('dong')}${D.tom[0]?.nv.ten || 'Một người'}</button>` : nguoi.length > 1 ? chon('nv', nguoi.map(t => [t.nv.id, t.nv.ten]), '', { rong: 'Tất cả nhân viên', nhan: 'Nhân viên' }) : '';
    const lam = r => r.duoc_gt ? html`<button type="button" class="nut be chinh" data-gt="${r.id}">Giải trình</button>` : r.duoc_xet && !toi ? html`<button type="button" class="nut be ${r.gt_luc && !r.bo_luc ? 'chinh' : ''}" data-xet="${r.id}">${r.bo_luc ? 'Xét lại' : 'Xét lỗi'}</button>`
      : toi && ['quen', 'vang'].includes(r.loai) ? html`<a class="nut be" href="#don-tu?tao=sua_cong&amp;ngay=${r.ngay}">Bổ sung giờ</a>` : '';
    const me = toi ? D.tom[0] : null;
    ve(el, html`<div class="nx-thanh">${NS.thanhThang(D.thang)}<div class="nx-loc"><div class="tab" role="group" aria-label="Loại lỗi">${nut('', 'Tất cả', tong)}${Object.entries(D.loai).map(([k, t]) => nut(k, t, D.so[k]))}${D.so.cho || q.loai === 'cho' ? nut('cho', 'Chờ xem giải trình', D.so.cho) : ''}</div>${locNguoi}</div></div>
      ${me ? html`<dl class="nx-toi">${[['Ngày đủ công', `${me.ngay_du}/${me.so_ngay_phai_lam}`], ['Đi trễ', me.lan_muon ? `${me.lan_muon} lần, ${NS.phut(me.phut_muon)}` : '0'], ['Vắng', NS.cong(me.vang)], ['Điểm danh', me.dd_goi ? `${me.dd_dat}/${me.dd_goi} lần` : 'Chưa có']].map(([t, v]) => html`<div><dt>${t}</dt><dd class="so">${v}</dd></div>`)}</dl>` : ''}
      ${ds.length ? html`<div class="nx-luoi">${ds.map((t, i) => i < 6 || q.nv ? the(t, !!q.nv) : '')}</div><p class="mo nho-chu nx-phu">${[ds.length > 6 && !q.nv && `Còn ${ds.length - 6} người có lỗi, chọn tên ở ô lọc để xem`, !q.nv && sach && `${sach} người không có lỗi nào`].filter(Boolean).join('. ')}</p>` : ''}
      ${D.ds.length ? html`<div class="bang the nx-bang">${phanTrang({ tong: D.tong, trang, moi })}<table><thead><tr><th>Ngày</th>${toi ? '' : html`<th>Nhân viên</th>`}<th>Lỗi</th><th>Chi tiết</th><th>Kết quả</th><th></th></tr></thead><tbody>${D.ds.map(r => html`<tr class="${r.bo ? 'nx-bo' : ''}">
        <td class="${toi ? 'dau-the' : 'nx-ngay'} so">${thuNgay(r.ngay)}</td>${toi ? '' : html`<td class="dau-the">${NS.nguoi(r.nv, r.nv.phong)}</td>`}<td class="goc-the">${NS.nhan([D.loai[r.loai], MAU[r.loai]])}</td><td class="ca-dong nx-ct">${chiTiet(r)}</td><td class="nx-kq">${ketQua(r)}</td><td class="phai-chu nx-lam">${lam(r)}</td></tr>`)}</tbody></table></div>`
        : html`<div class="khoi">${trong(q.loai ? 'Không có lỗi loại này' : toi ? 'Tháng này bạn chưa có lỗi nào' : 'Tháng này chưa có lỗi nào', q.loai ? 'Chọn Tất cả để xem các loại khác.' : 'Đi trễ, về sớm, vắng, quên bấm giờ và trượt điểm danh sẽ hiện ở đây.')}</div>`}
      <p class="mo nho-chu tt-tren">${D.bat ? 'Điểm danh ngẫu nhiên đang bật: mỗi ngày làm hỏi một lần trong ca.' : 'Điểm danh ngẫu nhiên đang tắt.'} Các lỗi ở đây chỉ để theo dõi, không tự trừ công hay lương.</p>`);
    const tim = id => D.ds.find(r => r.loai === 'dd' && r.id === +id);
    NS.ganThang(el, t => di({ thang: t === D.nay.slice(0, 7) ? '' : t }));
    on(el, 'click', '[data-loai]', b => di({ loai: b.dataset.loai }));
    on(el, 'click', '[data-nv]', b => di({ nv: q.nv ? '' : b.dataset.nv }));
    on(el, 'click', '[data-moi-nguoi]', () => di({ nv: '' }));
    on(el, 'change', '[name=nv]', s => di({ nv: s.value }));
    on(el, 'click', '[data-gt]', b => hopGiaiTrinh(tim(b.dataset.gt), D.gt_ngay));
    on(el, 'click', '[data-xet]', b => hopXet(tim(b.dataset.xet)));
    if (toi) { on(el, 'click', '.phan-trang [data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '.phan-trang [name=moi]', () => (q.trang ? di({}) : App.lamMoi())); }
    $('.nx-loc [aria-pressed=true]', el)?.scrollIntoView({ block: 'nearest', inline: 'center' });
  };
})();
