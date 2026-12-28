'use strict';
/* Tổng quan dự án Dịch vụ: tiến độ, việc đang chờ ai, trễ hạn. Trùng mã màn 'dashboard' để đường dẫn chung vẫn đúng */
(() => {
  const pt = (a, b) => b ? Math.round(a / b * 100) : 0;
  const giaiDoan = g => { const nay = homNay(), dang = g.tu && g.den && g.tu <= nay && nay <= g.den; return html`<li><a href="#ke-hoach?gd=${g.id}"><span><b>${g.ten}</b>${dang ? html`<em class="dv-dang">Đang chạy</em>` : ''}<small>${g.tu || g.den ? `${fmt.ngay(g.tu) || '…'} đến ${fmt.ngay(g.den) || '…'}` : 'Chưa đặt ngày'}</small></span>
    <span class="dv-thanh"><i style="width:${pt(g.xong, g.tong)}%"></i></span><span class="so">${g.xong}/${g.tong}${g.tre ? html`<small class="qua-han">${g.tre} trễ</small>` : ''}</span></a></li>`; };
  const bam = h => h.nut.filter(v => ['duyet', 'khach_duyet'].includes(v) || v === 'gui' && h.lam_id === App.me.id);
  const ds1 = (ten, i, ds, href, rong) => Tam.the({ icon: i, ten, nut: ds.length ? html`<a href="${href}">Xem hết</a>` : '' }, ds.length ? html`<ul class="dv-gon">${ds.map(h => html`<li data-dv-mo="${h.id}"><div><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${[h.lam_id ? App.tenNV(h.lam_id) : h.lam_ngoai || 'Chưa giao', h.gd].filter(Boolean).join(' · ')}</small></div><span>${bam(h).length ? Dv.nutViec(h, bam(h)) : Dv.han(h)}</span></li>`)}</ul>` : html`<p class="mo">${rong}</p>`);

  /* Việc của người điều phối, xếp theo mức chặn dự án: chưa có người, chưa có hạn, vướng, trễ */
  const canLam = d => { const ds = [
    [d.chua_giao, 'chưa có người làm', 'Chưa ai nhận thì chưa chạy', 'nguoi', '#ke-hoach?tt=mo&lam=chua', 'Giao ngay'], [d.chua_han, 'chưa có hạn', 'Không có hạn thì không biết trễ hay đúng', 'lich', '#ke-hoach?tt=khong_han', 'Đặt hạn'],
    [d.vuong, 'đang vướng', 'Người làm chờ được gỡ', 'canh', '#ke-hoach?tt=vuong', 'Xem'], [d.tre, 'trễ hạn', 'Dời hạn hoặc thúc người làm', 'dong_ho', '#ke-hoach?tt=tre', 'Xem']].filter(x => x[0]);
    return ds.length ? Tam.the({ icon: 'canh', ten: 'Cần xử lý', phu: '' }, html`<ul class="dv-gon dv-can">${ds.map(([n, t, p, i, href, nut]) => html`<li><i class="o-icon">${icon(i)}</i><div><b><span class="so">${n}</span> ${t}</b><small class="mo">${p}</small></div><span><a class="nut" href="${href}">${nut}</a></span></li>`)}</ul>`) : ''; };
  const suc = d => { const cham = d.den_han - d.den_han_xong; return !d.den_han ? ['xam', 'Chưa có hạng mục nào tới hạn'] : cham ? [cham / d.den_han > .3 ? 'do' : 'cam', `Chậm ${cham} hạng mục: tới hôm nay phải xong ${d.den_han}, mới xong ${d.den_han_xong}`] : ['la', `Đúng kế hoạch: đã xong cả ${d.den_han} hạng mục tới hạn`]; };

  App.page('dashboard', {
    ten: 'Tổng quan', icon: 'bieudo',
    async render(el) {
      const d = await api.get('/api/dv/tong'), mo = d.tong - d.xong, moi = !d.tong;
      const nguoi = d.nguoi.map(n => ({ khoa: n.id || n.ngoai, ten: n.id ? App.tenNV(n.id) : n.ngoai || 'Chưa giao', phu: `${n.so} đang mở${n.tre ? `, ${n.tre} trễ` : ''}`, hinh: n.id ? ddNV(n.id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`, href: `#ke-hoach?tt=mo&lam=${n.id || (n.ngoai ? 'ngoai' : 'chua')}` }));
      ve(el, html`<div class="dau"><div><h1>${d.xem_het ? 'Tổng quan' : 'Việc của tôi ở dự án'}</h1>${moi || !d.xem_het ? html`<p class="mo">Khách hàng: ${Dv.khach()}</p>` : html`<p class="dv-suc ${suc(d)[0]}"><i></i>${suc(d)[1]}</p>`}</div>${App.co('hm_giao') ? html`<div class="nhom-nut"><a class="nut" href="#bao-cao-tuan">${icon('lich')}Báo cáo tuần</a><button type="button" class="nut chinh" data-them>${icon('them')}Thêm hạng mục</button></div>` : ''}</div>
        ${moi ? trong(d.xem_het ? 'Chưa có hạng mục nào' : 'Bạn chưa được giao hạng mục nào', d.xem_het ? 'Thêm hạng mục đầu tiên, giao người làm và đặt hạn.' : 'Khi được giao, việc hiện ở đây và ở Việc của tôi.') : html`
        ${Tam.nhom({ nhan: 'Tình trạng', ds: [
          { khoa: 'lam', ten: 'Đang làm', so: d.lam, icon: 'viec', mau: 'xanh', phu: d.chua_giao ? `${d.chua_giao} chưa giao ai` : 'đã có người làm', href: '#ke-hoach?tt=0' },
          { khoa: 'hp', ten: 'Chờ Hải Phong', so: d.cho_hp, icon: 'dong_ho', mau: 'cam', phu: 'chờ duyệt nội bộ', href: '#cho-duyet' },
          { khoa: 'kh', ten: `Chờ ${Dv.khach()}`, so: d.cho_khach, icon: 'khach', mau: 'tim', phu: 'chờ khách trả lời', href: '#cho-duyet?tab=khach' },
          { khoa: 'tre', ten: 'Trễ hạn', so: d.tre, icon: 'canh', mau: d.tre ? 'do' : 'xam', phu: d.tre ? 'cần xử lý trước' : 'không có', href: '#ke-hoach?tt=tre' }] })}
        <div class="dv-tq"><div>${App.co('hm_giao') ? canLam(d) : ''}${Tam.the({ icon: 'bieudo', ten: 'Tiến độ', phu: `${mo} hạng mục còn mở` }, html`<div class="dv-tong">${Tam.vong({ pt: pt(d.xong, d.tong), so: pt(d.xong, d.tong) + '%', chu: `${d.xong}/${d.tong} xong`, mau: '#1c9a6c' })}</div>${d.gd.length ? html`<ul class="dv-gd">${d.gd.map(giaiDoan)}</ul>` : ''}`)}${d.xem_het && nguoi.length ? Tam.hang({ icon: 'nguoi', ten: 'Ai đang giữ việc', ds: nguoi, nut: html`<a href="#doi-ngu">Xem đội ngũ</a>` }) : ''}</div><div>
          ${d.cho_hp ? ds1('Chờ Hải Phong duyệt', 'dong_ho', d.cho_hp_ds, '#cho-duyet', '') : ''}${d.cho_khach ? ds1(`Chờ ${Dv.khach()} duyệt`, 'khach', d.cho_khach_ds, '#cho-duyet?tab=khach', '') : ''}
          ${d.tre_ds.length ? ds1('Trễ hạn, chưa gửi duyệt', 'canh', d.tre_ds, '#ke-hoach?tt=tre', '') : ''}${ds1('Sắp tới hạn', 'lich', d.sap_ds, '#ke-hoach?tt=0', 'Không có hạng mục nào sắp tới hạn.')}</div></div>`}`);
      const co = [...d.cho_hp_ds, ...d.cho_khach_ds, ...d.tre_ds, ...d.sap_ds];
      Dv.gan(el, id => co.find(h => h.id === id));
      on(el, 'click', '[data-them]', () => Dv.sua());
    },
  });
})();
