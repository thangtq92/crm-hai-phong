'use strict';
/* Báo cáo Chăm khách: hôm nay nên chăm ai, sáu chỉ số khách hàng, món nào mời kèm món nào. Số do bc_khach_vang.py tính */
(() => {
  const xem = { nhom: '' }, ICON = [[/hủy|hoàn/i, 'lui', 'do'], [/số/i, 'goi', 'ngoc'], [/kiểm|gửi/i, 'canh', 'vang'], [/nhận/i, 'hop', 'la'], [/lâu/i, 'lich', 'tim'], [/thêm/i, 'them', 'xanh']], hinh = t => ICON.find(x => x[0].test(t)) || [0, 'khach', 'xanh'];
  const pt = (a, b) => b ? a / b * 100 : null, ptChu = v => v == null ? '–' : `${v.toLocaleString('vi-VN', { maximumFractionDigits: 1 })}%`;
  const mon = g => html`${g.kem.map(([ten, n], i) => html`${i ? ', ' : ''}${ten} <small class="kv-cung">(${fmt.so(n)} khách)</small>`)}`;
  const COT = [{ ten: 'Mua lần đầu', v: g => html`<span class="co-dd">${anhSP(g.ma || '', 'be')}<b>${g.ten}</b></span>`, csv: g => g.ten }, { ten: 'Khách', phai: 1, v: g => fmt.so(g.khach), csv: g => g.khach },
    { ten: 'Quay lại mua', phai: 1, v: g => html`${ptChu(pt(g.lai, g.khach))}<small>${fmt.so(g.lai)} khách</small>`, csv: g => g.lai }, { ten: 'Nên mời kèm', v: g => g.kem.length ? mon(g) : html`<span class="mo">Chưa đủ khách để gợi ý</span>`, csv: g => g.kem.map(k => k[0]).join(', ') }];

  const dongKhach = ds => html`<ul class="kv-ds">${ds.map(c => html`<li><button type="button" class="kv-ai" data-khach="${c.id}">${ddKhach(c, 'be')}<span><b>${c.name}</b><small>${c.vi.join('. ')}${c.hang ? html`. ${c.hang}` : ''}</small></span></button>
    <button class="nut be" ${nutBamGoi(c.phone, { ten: c.name, id: c.id })}>${icon('goi')}<span class="so">${soMang(c.phone)}</span></button></li>`)}</ul>`;

  App.baoCao('khach-vang', {
    ten: 'Chăm khách', quyen: 'bc_khach_hang',
    async ve(than, st) {
      const loc = { tu: st.tu, den: st.den, owner: st.owner }, d = await api.get('/api/bao_cao/khach_vang', loc), { nay, cu } = d;
      const con = d.nhom.filter(n => n.so), chon1 = con.find(n => n.k === xem.nhom) || con[0];
      const o = (ten, gt, truoc, k, giai, phu, dang = ptChu) => oSo({ ten, so: dang(gt), doi: gt != null && truoc != null ? doiKy(gt, truoc, k) : '', phu, giai });
      const tyLe = (ten, a, b, k, giai) => o(ten, pt(nay[a], nay[b]), cu && cu[b] >= 20 ? pt(cu[a], cu[b]) : null, { diem: true, ...k }, giai, `${fmt.so(nay[a])} trên ${fmt.so(nay[b])}`);
      const tien = v => v == null ? '–' : fmt.tien(v);
      st.soVoi(d.truoc);
      ve(than, html`<div class="o-luoi">
        ${BCB.khoi('', 'Hôm nay nên chăm ai', con.length ? html`<div class="kv-nhom">${Tam.nhom({ thuoc: 'data-nhom', dang: chon1.k, nhan: 'Nhóm khách', ds: d.nhom.map(n => ({ khoa: n.k, ten: n.ten, so: n.so, icon: hinh(n.ten)[1], mau: n.gap ? 'do' : hinh(n.ten)[2], giai: n.lam })) })}</div><div data-kv-ds></div>`
          : BCB.trong('Hôm nay không còn khách nào cần chăm.'), { phu: `khách đã liên hệ trong ${d.da_cham} ngày qua không hiện lại, đang có sự cố thì xử lý xong mới hiện` })}
        ${BCB.khoi('', 'Sáu chỉ số khách hàng', html`<div class="dai-so kv-so">
          ${tyLe('Tỷ lệ mất đơn', 'mat', 'len_', { nguoc: true }, 'Đơn hủy thật trên mọi đơn lên trong kỳ, đã bỏ đơn khách đặt trùng')}
          ${tyLe('Cứu được khách hụt', 'cuu', 'hut', {}, 'Khách có lượt đặt đầu bị hủy hoặc chỉ để lại số, sau đó vẫn mua')}
          ${o('Trung bình mỗi đơn', nay.gt_don, cu?.gt_don, {}, 'Doanh số chia số đơn', '', tien)}
          ${tyLe('Đơn mua từ hai loại', 'nhieu', 'don_mon', {}, 'Đơn có từ hai sản phẩm khác nhau trở lên, đo việc bán kèm')}
          ${tyLe('Mua lại trong 30 ngày', 'lai', 'dau', {}, 'Khách mua lần đầu đã đủ 30 ngày mà quay lại mua trong 30 ngày đó')}
          ${'lai_khach' in nay ? o('Lãi mỗi khách', nay.lai_khach, cu?.lai_khach, {}, 'Doanh số trừ giá vốn, trừ phí trả hãng, chia số khách mua. Chi quảng cáo cho một khách mua vượt số này là lỗ', nay.don_thieu ? `${fmt.so(nay.don_thieu)} đơn thiếu món hoặc giá vốn, chưa tính được` : 'trước quảng cáo', tien) : ''}</div>`)}
        ${BCB.khoi('', 'Bán kèm món gì', d.mon.length ? html`<div data-kv-mon></div>` : BCB.trong('Chưa có đơn nào có món hàng.'), { phu: 'tính trên mọi khách đã mua', phai: d.mon.length ? BCB.nutTai('mon') : '' })}
      </div>`);
      if (d.mon.length) App.chiaTrang($('[data-kv-mon]', than), d.mon, ds => html`<div class="bang the kv-mon"><table><thead><tr>${COT.map(c => html`<th class="${c.phai ? 'phai-chu' : ''}">${c.ten}</th>`)}</tr></thead><tbody>${ds.map(g => html`<tr>${COT.map((c, i) => html`<td class="${i ? '' : 'dau-the'} ${c.phai ? 'phai-chu so' : ''}" data-nhan="${i ? c.ten : ''}">${c.v(g)}</td>`)}</tr>`)}</tbody></table></div>`);
      BCB.ganTai(than, st, { mon: ['ban-kem', COT, d.mon] });

      const host = $('[data-kv-ds]', than); if (!host) return;
      let nhom = chon1, moi = soDong(), luot = 0;
      const tai = trang => {
        const l = ++luot, dau = html`<p class="kv-lam">${icon('viec')}<span>${nhom.lam}</span></p>`;
        if (!d.xem_ds) return ve(host, html`${dau}<p class="mo">Bạn chưa có quyền xem danh sách khách.</p>`);
        return App.nap(host, async () => { const r = await api.get('/api/bao_cao/khach_vang/ds', { ...loc, nhom: nhom.k, trang, moi_trang: moi }); if (l === luot) ve(host, html`${dau}${r.ds.length ? html`${phanTrang({ tong: r.tong, trang: r.trang, moi })}${dongKhach(r.ds)}` : BCB.trong('Nhóm này đã chăm hết.')}`); }).catch(e => App.toast(e.message, 'loi'));
      };
      on(host, 'click', '[data-khach]', b => App.moKhach(+b.dataset.khach));
      on(than, 'click', '[data-nhom]', b => { xem.nhom = b.dataset.nhom; nhom = d.nhom.find(n => n.k === xem.nhom); BCB.bamTab(than, b); tai(1); });
      on(host, 'click', '[data-trang]', b => tai(+b.dataset.trang));
      on(host, 'change', '[name=moi]', s => { moi = +s.value; tai(1); });
      await tai(1);
    },
  });
})();
