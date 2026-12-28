'use strict';
/* Sức khỏe hệ thống, khối Bảo mật: hôm nay chặn bao nhiêu, từ đâu, địa chỉ nào đáng ngờ, chặn hoặc bỏ chặn ngay tại chỗ */
App.baoMat = async el => {
  const muc = () => d.muc === 2 && d.muc_may === 2 ? ['Đang chặn', 'tot'] : d.muc === 2 ? ['Đang chặn nước ngoài', 'tot'] : d.muc_may === 2 ? ['Đang chặn máy quét', 'tot'] : d.muc || d.muc_may ? ['Mới ghi lại, chưa bật chặn', 'chu-y'] : ['Đang tắt', 'chu-y'];
  let d, het = false;
  const nuocKhac = t => t === 'nước ngoài' ? 'nước khác' : t; // bảng địa chỉ chỉ biết tên các nước châu Á, Thái Bình Dương
  const gio = s => `${s.slice(11, 13)}h`, gon = ds => ds.length > 2 ? `${ds.slice(0, 2).join(', ')} và ${ds.length - 2} dấu hiệu khác` : ds.join(', ');
  const nut = r => r.gop ? '' : r.cam ? html`<button type="button" class="nut be" data-bo="${r.cam}">Bỏ chặn</button>` : html`${r.khoa ? html`<button type="button" class="nut be" data-mo="${r.ip}">Mở khóa</button>` : ''}${r.ip === d.toi || r.vung === 'nha' ? '' : html`<button type="button" class="nut be" data-chan="${r.ip}">Chặn</button>`}`;
  const dong = r => html`<li><div><b>${r.ip}</b><small class="mo">${[r.nuoc === 'nước ngoài' ? 'Nước ngoài' : r.nuoc, r.ip === d.toi && 'Máy bạn đang dùng', r.quen && 'Từng có người của mình đăng nhập', r.cam ? 'Đang chặn' : r.khoa && `Khóa tới ${r.khoa.slice(11, 16)}`].filter(Boolean).join(', ') || 'Chưa rõ nơi'}</small></div><p>${gon(r.loai)}</p><span class="so">${fmt.so(r.lan)} lượt<small class="mo">${gio(r.cuoi)}</small></span><div class="bm-nut">${nut(r)}</div></li>`;
  const ve_ = () => {
    const [chu, mau] = muc(), hien = het ? d.dia : d.dia.slice(0, 4), n = d.dem;
    ve(el, html`<div class="khoi-dau"><h2>Bảo mật hôm nay</h2><span class="tt ${mau}" title="${d.loi || ''}">${chu}</span><a class="nut be" href="#cai-dat-ht?muc=bm">${icon('caidat')}Cài đặt chặn</a></div>
      <div class="sk-ba bm-ba"><div><b class="so">${fmt.so(d.chan)}</b><span>Lượt đã chặn</span><small>${d.khoa ? `${d.khoa} địa chỉ đang bị khóa tạm` : 'Không có địa chỉ nào đang bị khóa'}</small></div><div><b class="so">${fmt.so(n.may_quet + n.may_ghi)}</b><span>Máy quét, máy AI</span><small>${[n.do_duong + n.khoa ? `${fmt.so(n.do_duong + n.khoa)} lượt dò đường dẫn lạ` : 'Không ai dò đường dẫn lạ', d.muc_may === 1 && n.may_ghi && 'chưa chặn, chỉ đếm'].filter(Boolean).join(', ')}</small></div>
        <div><b class="so">${fmt.so(d.muc === 2 ? n.nuoc : n.nuoc_ghi)}</b><span>Từ ngoài Việt Nam</span><small>${d.nuoc.filter(([t]) => t !== 'Trong nước').slice(0, 3).map(([t, s]) => `${nuocKhac(t)} ${fmt.so(s)}`).join(', ') || (d.loi ? 'Chưa có bảng địa chỉ' : d.muc === 2 ? 'Chưa phải chặn ai' : 'Chưa chặn, chỉ đếm')}</small></div><div><b class="so">${fmt.so(n.sai_mk + n.bi_chan)}</b><span>Lượt sai mật khẩu</span><small>${n.bi_chan ? `${fmt.so(n.bi_chan)} lượt bị chặn vì thử nhiều` : 'Không ai bị chặn vì thử nhiều'}</small></div></div>
      ${d.dia.length ? html`<h3>Địa chỉ đáng ngờ nhất</h3><ul class="bm-ds">${hien.map(dong)}</ul>${d.dia.length > hien.length ? html`<button type="button" class="nut be" data-het>Xem cả ${d.dia.length} địa chỉ</button>` : ''}` : html`<p class="mo">Hôm nay chưa có địa chỉ nào đáng ngờ.</p>`}
      ${d.nuoc_dt.length ? html`<p class="mo">Khách đối tác vào từ ngoài Việt Nam: ${fmt.so(n.nuoc_dt)} lượt (${d.nuoc_dt.map(([t, s]) => `${nuocKhac(t)} ${fmt.so(s)}`).join(', ')}). Đếm riêng, không tính là đáng ngờ. <a href="#cai-dat-ht?muc=bm">Chọn cho vào hay chặn</a></p>` : ''}
      ${d.nha.length ? html`<details class="bm-nha"><summary>Người trong công ty mở phần chưa có quyền: ${fmt.so(n.cam_nha)} lượt<small class="mo">Màn hình hỏi thừa, không phải tấn công</small></summary><ul>${d.nha.map(r => html`<li><div><b>${skTen(r.duong.replace(/ \/[^/]+/, ' '))}</b><small class="mo">${r.duong}, ${r.noi}</small></div><p>${r.ai.join(', ')}${r.so_ai > r.ai.length ? ` và ${r.so_ai - r.ai.length} người khác` : ''}</p><span class="so">${fmt.so(r.lan)} lượt</span></li>`)}</ul></details>` : ''}
      <form class="bm-ma"><label for="bm-ma">Có người báo bị chặn?</label><input id="bm-ma" name="ma" maxlength="9" placeholder="Mã 8 ký tự" autocomplete="off" required><button class="nut be">Tìm</button><p class="mo" data-kq aria-live="polite"></p></form>`);
  };
  const tai = async () => { d = await api.get('/tt/api/cua-vao/hom-nay'); ve_(); };
  const chan = async (ip, chac) => { try { await api.post('/tt/api/cua-vao/them', { loai: 'cam', dai: ip, ngay: 30, ghi: 'Chặn từ Sức khỏe hệ thống', chac }); return true; } catch (e) { if (e.ma !== 409) throw e; return await App.hoi('Vẫn chặn địa chỉ này?', { nut: 'Chặn', nguy: true, giaiThich: e.message + '.' }) && chan(ip, true); } };
  on(el, 'click', '[data-chan]', b => App.lam(b, async () => { if (!await chan(b.dataset.chan, false)) return false; await tai(); App.toast('Đã chặn trong 30 ngày'); return true; }));
  on(el, 'click', '[data-bo]', b => App.lam(b, async () => { await api.post('/tt/api/cua-vao/bo', { loai: 'cam', id: b.dataset.bo }); await tai(); return true; }, 'Đã bỏ chặn'));
  on(el, 'click', '[data-mo]', b => App.lam(b, async () => { await api.post('/tt/api/cua-vao/mo-khoa', { ip: b.dataset.mo }); await tai(); return true; }, 'Đã mở khóa'));
  on(el, 'click', '[data-het]', () => { het = true; ve_(); });
  el.addEventListener('submit', async e => {
    e.preventDefault(); const f = e.target, kq = $('[data-kq]', f);
    await App.lam($('button', f), async () => { const r = (await api.get('/tt/api/cua-vao/hom-nay?ma=' + encodeURIComponent(f.ma.value.trim()))).tim; kq.textContent = r ? `${r.ip}${r.noi ? `, ${r.noi}` : ''}. ${r.vi.join(', ')}, ${fmt.so(r.lan)} lượt, gần nhất ${gio(r.cuoi)} ${fmt.ngayNgan(r.cuoi.slice(0, 10))}` : 'Không thấy mã này trong hai ngày qua'; return true; });
  });
  try { await tai(); } catch (e) { ve(el, html`<h2>Bảo mật hôm nay</h2><p class="mo">${e.message}</p>`); }
};
