'use strict';
/* Cài đặt hệ thống, mục Đăng nhập và bảo mật: chặn truy cập lạ. Ba mức theo nước, ba mức với máy quét, người đi công tác, danh sách cho qua và chặn tay */
App.caiDatCuaVao = async (el, D, { dong }) => {
  const MUC = [[0, 'Tắt'], [1, 'Chỉ ghi lại'], [2, 'Chặn']], HAN = [[1, '1 ngày'], [7, '7 ngày'], [30, '30 ngày'], [90, '90 ngày'], [365, '1 năm']], DI = [3, 7, 14, 30, 60].map(n => [n, `${n} ngày`]);
  let d;
  const con = ds => ds.filter(i => i.con).length, han = i => i.con ? `Tới ${fmt.ngay(i.het.slice(0, 10))}` : 'Đã hết hạn';
  const MO = { 0: 'Không xét người dùng đang ở nước nào', 1: 'Chưa chặn ai, chỉ đếm để xem ở Sức khỏe hệ thống', 2: 'Người ở ngoài Việt Nam chỉ thấy một trang từ chối' };
  const MO_MAY = { 0: 'Không xét, không đếm', 1: 'Chưa chặn ai, chỉ đếm GPTBot, ClaudeBot, curl, sqlmap và nơi dò phá', 2: 'GPTBot, ClaudeBot, curl, sqlmap bị từ chối, nơi dò phá bị khóa tạm. Xem trước link trên Facebook, Zalo vẫn được' };
  const MO_DT = { 0: 'Không xét khách của cổng đối tác đang ở nước nào', 1: 'Vẫn cho vào, chỉ ghi lại để bạn quyết', 2: 'Khách ở ngoài Việt Nam không mở được cổng đối tác' };
  const khachNgoai = () => d.khach.slice(0, 3).join('; ') + (d.khach.length > 3 ? ` và ${d.khach.length - 3} lượt khác` : '');
  const chonMuc = (ten, nhan, v, khoa) => html`<select name="${ten}" aria-label="${nhan}" ${khoa ? 'disabled' : ''}>${MUC.map(([k, t]) => html`<option value="${k}" ${k === v ? 'selected' : ''}>${t}</option>`)}</select>`;
  const ve_ = () => ve(el, html`<h2>Chặn truy cập lạ</h2>
    ${dong('Truy cập từ ngoài Việt Nam', d.loi ? `${d.loi}. Phần này đang tắt, không chặn ai` : MO[D.chan_nuoc], chonMuc('muc_nuoc', 'Truy cập từ ngoài Việt Nam', d.loi ? 0 : D.chan_nuoc, d.loi))}
    ${dong('Máy quét, máy AI và nơi dò phá', MO_MAY[D.chan_may], chonMuc('muc_may', 'Máy quét, máy AI và nơi dò phá', D.chan_may))}
    ${D.cong_dt && !d.loi ? dong('Khách đối tác ở ngoài Việt Nam', [MO_DT[D.chan_nuoc_dt], d.khach.length && D.chan_nuoc_dt < 2 && `7 ngày qua: ${khachNgoai()}`].filter(Boolean).join('. '), chonMuc('muc_dt', 'Khách đối tác ở ngoài Việt Nam', D.chan_nuoc_dt)) : ''}
    ${dong('Đi công tác nước ngoài', con(d.ct) ? `Đang mở cho ${d.ct.filter(i => i.con).map(i => i.ten).join(', ')}` : 'Chưa mở cho ai', html`<button type="button" class="nut be" data-ds="ct">${con(d.ct) ? 'Xem, mở thêm' : 'Mở cho một người'}</button>`)}
    ${dong('Địa chỉ luôn cho qua', con(d.cho) ? `${con(d.cho)} địa chỉ` : 'Ví dụ máy chủ đối tác ở nước ngoài', html`<button type="button" class="nut be" data-ds="cho">${d.cho.length ? 'Xem, thêm' : 'Thêm'}</button>`)}
    ${dong('Địa chỉ bị chặn tay', con(d.cam) ? `${con(d.cam)} địa chỉ` : 'Chưa chặn địa chỉ nào', html`<button type="button" class="nut be" data-ds="cam">${d.cam.length ? 'Xem, thêm' : 'Thêm'}</button>`)}`);
  const tai = async () => { d = await api.get('/tt/api/cua-vao'); ve_(); };
  const luu = (khoa, gia_tri, chu) => App.lam(null, async () => { await api.post('/tt/api/cai-dat-ht', { khoa, gia_tri }); D[khoa] = gia_tri; return true; }, chu);
  /* Trước khi chặn thật: nói rõ ai đang dùng từ nước ngoài sẽ không vào được */
  const hoiChan = () => App.hoi('Chặn mọi truy cập từ ngoài Việt Nam?', { nut: 'Chặn', huy: 'Để sau', nguy: d.ngoai.length > 0, giaiThich: (d.ngoai.length ? `7 ngày qua có ${d.ngoai.length} người đăng nhập từ nước ngoài: ${d.ngoai.map(i => `${i.ten} (${i.noi})`).join(', ')}. Họ sẽ không vào được, trừ khi bạn mở ở dòng Đi công tác nước ngoài.` : '7 ngày qua không có ai của mình đăng nhập từ nước ngoài.') + ' Người đang bật VPN nước ngoài cũng bị chặn.' });
  const TEN = { cho: ['Địa chỉ luôn cho qua', 'Cho qua'], cam: ['Địa chỉ bị chặn tay', 'Chặn'], ct: ['Đi công tác nước ngoài', 'Mở'] };
  const moDs = k => {
    const m = App.modal({ tieuDe: TEN[k][0], huongDan: 'cai-dat-he-thong', nut: TEN[k][1], than: html`<div class="cv-them">${k === 'ct' ? o('Người đi công tác', chon('tk', d.nguoi.map(i => [i.id, i.ten]), '', { rong: 'Chọn người' }), { bat: true }) : o('Địa chỉ', html`<input name="dai" maxlength="60" required autocomplete="off" placeholder="1.2.3.4 hoặc 1.2.3.0/24">`, { bat: true })}
        ${o('Trong', chon('ngay', k === 'ct' ? DI : HAN, k === 'ct' ? 7 : 30))}${o('Ghi chú', html`<input name="ghi" maxlength="120" autocomplete="off" placeholder="${k === 'ct' ? 'Đi Thái Lan gặp khách' : 'Vì sao thêm'}">`)}</div>
        ${k === 'ct' ? html`<p class="mo">Trong thời gian này người đó đăng nhập được từ nước ngoài bằng mật khẩu của mình. Hết hạn thì tự đóng.</p>` : ''}
        ${d[k].length ? html`<ul class="cv-ds">${d[k].map(i => html`<li class="${i.con ? '' : 'mo'}"><div><b>${k === 'ct' ? i.ten : i.dai}</b><small class="mo">${[han(i), i.ghi, i.ai && `${i.ai} thêm`].filter(Boolean).join(', ')}</small></div><button type="button" class="nut be" data-bo="${i.id}">Bỏ</button></li>`)}</ul>` : ''}`,
      luu: async dl => {
        const gui = chac => api.post(k === 'ct' ? '/tt/api/cua-vao/cong-tac' : '/tt/api/cua-vao/them', { ...dl, loai: k, tk: +dl.tk || 0, ngay: +dl.ngay, chac });
        try { await gui(false); } catch (e) { if (e.ma !== 409 || !await App.hoi('Vẫn chặn địa chỉ này?', { nut: 'Chặn', nguy: true, giaiThich: e.message + '.' })) throw e; await gui(true); }
        App.toast('Đã lưu'); await tai();
      } });
    on(m, 'click', '[data-bo]', b => App.lam(b, async () => { await api.post('/tt/api/cua-vao/bo', { loai: k, id: b.dataset.bo }); b.closest('li').remove(); await tai(); return true; }, 'Đã bỏ'));
  };
  on(el, 'change', '[name=muc_nuoc]', async s => { const v = +s.value; if (v === 2 && !await hoiChan() || !await luu('chan_nuoc', v, 'Đã lưu')) { s.value = D.chan_nuoc; return; } ve_(); });
  on(el, 'change', '[name=muc_may]', async s => { if (!await luu('chan_may', +s.value, 'Đã lưu')) { s.value = D.chan_may; return; } ve_(); });
  on(el, 'change', '[name=muc_dt]', async s => { const v = +s.value; if (v === 2 && d.khach.length && !await App.hoi('Chặn khách đối tác ở ngoài Việt Nam?', { nut: 'Chặn', huy: 'Để sau', nguy: true, giaiThich: `7 ngày qua có khách vào từ nước ngoài: ${khachNgoai()}. Họ sẽ không mở được cổng.` }) || !await luu('chan_nuoc_dt', v, 'Đã lưu')) { s.value = D.chan_nuoc_dt; return; } ve_(); });
  on(el, 'click', '[data-ds]', b => moDs(b.dataset.ds));
  try { await tai(); } catch (e) { ve(el, html`<h2>Chặn truy cập lạ</h2><p class="mo">${e.message}</p>`); }
};
