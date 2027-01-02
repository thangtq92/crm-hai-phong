'use strict';
/* Chăm sau mua: khách tới mốc nên nhắn, tin soạn sẵn. Người chép gửi bằng điện thoại, Zalo của mình rồi bấm Đã gửi; phần mềm không gửi gì ra ngoài. */
(() => {
  const PT = ([so, mua]) => `${fmt.so(Math.round(mua / so * 1000) / 10)}%`;
  const chuSoSanh = s => {
    const [so, , nhan] = s.nhan, [rieng] = s.rieng;
    if (s.ket === 'chua_du') return `Chưa đủ số để kết luận. Mỗi nhóm cần ít nhất ${s.du} khách đã qua ${s.ngay} ngày và có đủ khách mua lại; hiện có ${fmt.so(so)} khách trong danh sách, ${fmt.so(rieng)} khách để riêng.`;
    if (s.ket === 'it_nhan') return `Chưa kết luận được vì mới nhắn ${fmt.so(nhan)} trong ${fmt.so(so)} khách của danh sách.`;
    const hai = `Trong ${s.ngay} ngày, nhóm có nhắn mua lại ${PT(s.nhan)}, nhóm để riêng ${PT(s.rieng)}.`;
    return `${hai} ${s.ket === 'chua_ro' ? 'Chênh ít, chưa nói được là nhờ nhắn tin.' : s.ket === 'hon' ? 'Nhắn tin có ích.' : 'Nhắn tin chưa có ích, nên xem lại lời nhắn.'}`;
  };

  App.moSauMua = () => {
    let trang = 1, moi = soDong(), d, luot = 0;
    const mon = c => (c.lan_truoc || '').replace(/ x1(?=,|$)/g, '');
    const tin = c => App.dienLoi(c.lan_truoc ? d.tin.replace(/\[(?:mẫu|món|sản phẩm|hàng) đã mua\]/gi, () => mon(c)) : d.tin, c), thieu = c => /\[[^\]]+\]/.test(tin(c));
    const lyDo = c => d.kieu === 'het' ? `Dự kiến hết hàng ${fmt.ngay(c.runout)}` : `Nhận hàng ${fmt.ngay(c.nhan)}, tới mốc ${d.moc} ngày`;
    const dong = c => html`<li><div class="sm-khach">${ddKhach(c)}<div><b class="cat">${c.name}</b><small class="so">${soMang(c.phone)}</small></div></div>
      <div class="sm-tin"><small>${lyDo(c)}${c.so_tin ? `. Đã nhắn ${c.so_tin} tin trong tháng` : ''}</small>${c.lan_truoc ? html`<small class="cat" title="${mon(c)}">Lần trước lấy: ${mon(c)}</small>` : ''}<p>${tin(c)}</p>${thieu(c) ? html`<small class="qua-han">Điền chỗ trong ngoặc vuông trước khi gửi.</small>` : ''}</div>
      <div class="sm-nut"><button type="button" class="nut" data-sm-chep="${c.id}">${icon('chep')}Chép tin</button>${App.co('ghi') ? html`<button type="button" class="nut" data-sm-gui="${c.id}">Đã gửi</button>` : ''}<button type="button" class="nut" data-sm-khach="${c.id}">Hồ sơ</button></div></li>`;
    const than = () => d.kieu === 'mac' && d.moc == null
      ? trong('Chưa đặt mốc mua lại', App.co('cd_gia') ? 'Chọn sau khi nhận hàng bao nhiêu ngày thì mời khách mua lại, danh sách mới có khách.' : 'Nhờ quản lý chọn ngày mời khách mua lại, danh sách mới có khách.',
        App.co('cd_gia') ? html`<div class="nhom-nut sm-moc"><button type="button" class="nut chinh" data-sm-moc>Dùng ngày ${d.mac_dinh}</button><a class="nut" href="#cai-dat?tab=quy-trinh">Chọn ngày khác</a></div>` : '')
      : html`${d.ds.length ? html`${phanTrang({ tong: d.tong, trang: d.trang, moi })}<ul class="sm-ds">${d.ds.map(dong)}</ul>` : trong('Chưa có khách nào cần nhắn', 'Khách tới mốc sẽ tự hiện ở đây.')}
        ${d.so_sanh ? html`<div class="sm-so"><b>Nhắn tin có giúp khách mua lại không?</b><p>${chuSoSanh(d.so_sanh)}</p><small>Cứ 10 khách thì khoảng 1 khách được để riêng để so, không hiện trong danh sách.</small></div>` : ''}`;
    const hop = App.modal({ tieuDe: 'Chăm sau mua', rong: 'rong sm-hop', than: html`<p class="mo sm-dan">Chép tin, gửi cho khách bằng Zalo hoặc Facebook, gửi xong thì bấm Đã gửi. Việc nhắc mua lại tới hạn của khách đó ở Việc hôm nay cũng đóng theo.</p><div class="sm-than"></div>` });
    const host = $('.sm-than', hop);
    const tai = async () => {
      const l = ++luot, r = await api.get('/api/sau_mua', { trang, moi_trang: moi });
      if (l !== luot || !hop.open) return;
      d = r; trang = r.trang; ve(host, than());
      $('.sm-dan', hop).hidden = !d.ds.length;
    };
    const lay = () => App.nap(host, tai).catch(e => { if (hop.open) d ? App.toast(e.message, 'loi') : ve(host, trong('Chưa mở được danh sách', e.message)); });
    const cua = id => d.ds.find(c => c.id === +id);
    on(host, 'click', '[data-trang]', b => { trang = +b.dataset.trang; lay().then(() => { $('.than', hop).scrollTop = 0; }); });
    on(host, 'change', '[name=moi]', s => { moi = +s.value; trang = 1; lay(); });
    on(host, 'click', '[data-sm-chep]', b => App.chep(tin(cua(b.dataset.smChep)), 'Đã chép tin, gửi xong nhớ bấm Đã gửi'));
    on(host, 'click', '[data-sm-khach]', b => App.moKhach(+b.dataset.smKhach));
    on(host, 'click', '[data-sm-moc]', b => App.lam(b, async () => {
      const q = await api.get('/api/quy_trinh'), bo = k => q[k].map(m => ({ n: m.n, ten: m.ten, loi: m.loi, cu: m.n }));
      await api.post('/api/quy_trinh/luu', { chon: true, phien: q.phien, follow: bo('follow'), cskh: bo('cskh'), mua_lai: d.mac_dinh, hoi_lai: q.hoi_lai, dinh_ky: q.dinh_ky });
      await lay();
    }, 'Đã đặt mốc mua lại'));
    on(host, 'click', 'a[href]', () => hop.close());
    on(host, 'click', '[data-sm-gui]', b => App.lam(b, async () => {
      try { await api.post('/api/sau_mua/gui', { id: +b.dataset.smGui }); }
      finally { await lay(); }
    }, 'Đã ghi một tin'));
    lay();
  };
})();
