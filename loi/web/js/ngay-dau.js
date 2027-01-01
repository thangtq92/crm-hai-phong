'use strict';
/* Chủ công ty thuê phần mềm: năm việc ngày đầu ở Dashboard (App.ngayDau) và trang kết quả tuần đầu (màn tuan-dau).
   Việc nào xong do máy chủ đọc từ dữ liệu (loi/crm/ngay_dau.py), ở đây không có nút nào để tự đánh dấu. */
(() => {
  const VIEC = {
    nguoi: ['Thêm người', 'Tạo tài khoản cho nhân viên đầu tiên', 'nguoi'],
    khach: ['Nạp khách cũ', 'Từ tệp Excel hoặc Google Sheet', 'len'],
    san_pham: ['Thêm sản phẩm', 'Điền giá rồi duyệt giá thì mới bán được', 'hop'],
    don: ['Lên đơn đầu tiên', 'Chọn khách, chọn hàng, xem tổng tiền', 'don'],
    viec: ['Xem việc hôm nay', 'Ai cần gọi, cần chăm trong ngày', 'viec'],
  };
  const LINK = { nguoi: '/admin#nhan-su', khach: '#khach', san_pham: '#san-pham', don: '#don', viec: '#viec' }, CHO_DUYET = '#san-pham?loc=chua_duyet';
  /* Sang màn rồi mới mở hộp: hộp mở trước khi màn đổi sẽ bị đóng theo màn cũ */
  const toiMan = man => new Promise(xong => {
    const het = Date.now() + 8000, xem = () => App.hien === man ? xong(true) : Date.now() > het ? xong(false) : setTimeout(xem, 60);
    App.diToi(man); xem();
  });
  const DI = {
    nguoi: () => App.roi(LINK.nguoi),
    khach: async () => { if (await toiMan('khach') && App.co('khach_nhap')) await App.nhapKhach(); },
    don: async () => { if (await toiMan('don') && App.lenDon()) await App.taoDon(); },
  };
  const nut = phan => html`<button type="button" class="nut-icon" data-nd-an="${phan}" title="Ẩn" aria-label="${phan === 'viec' ? 'Ẩn danh sách việc ngày đầu' : 'Ẩn lời mời xem tuần đầu'}">${icon('dong')}</button>`;

  App.ngayDau = async el => {
    const host = document.createElement('div'); $('.dau', el).after(host);
    let mo = false; // có lời mời xem tuần đầu thì danh sách việc thu lại một dòng, bấm mũi tên mới mở
    const link = (khoa, choDuyet) => khoa === 'san_pham' && choDuyet ? CHO_DUYET : LINK[khoa];
    const veViec = ({ viec: ds, tuan, co_khach: coKhach, cho_duyet: choDuyet }) => {
      const xong = ds.filter(v => v.xong), con = ds.filter(v => !v.xong), gon = tuan && !mo;
      return html`<section class="khoi nd-khoi" aria-label="Việc ngày đầu"><div class="khoi-dau">${BD.tieu('Năm việc ngày đầu', { icon: 'viec' })}<small class="so">Xong ${xong.length}/${ds.length}</small>${tuan ? html`<button type="button" class="nut-icon" data-nd-mo aria-expanded="${String(!gon)}" title="${gon ? 'Xem' : 'Thu gọn'}" aria-label="${gon ? 'Xem' : 'Thu gọn'} năm việc ngày đầu">${icon('xuong')}</button>` : ''}${nut('viec')}</div>${gon ? '' : html`
        ${xong.length ? html`<p class="nd-xong">${icon('xong')}<span>Đã xong: ${xong.map(({ khoa }, i) => html`${i ? ', ' : ''}<a href="${LINK[khoa]}" data-nd="${khoa}">${VIEC[khoa][0]}</a>`)}</span></p>` : ''}
        <ol class="nd-ds">${con.map(({ khoa }, i) => {
          const [ten, moTa, hinh] = VIEC[khoa], can = khoa === 'viec' && !coKhach ? 'Cần có khách trước' : khoa === 'san_pham' && choDuyet ? 'Đã có hàng, còn chờ duyệt giá' : '';
          return html`<li class="${i ? '' : 'ke'}"><a href="${link(khoa, choDuyet)}" data-nd="${khoa}"><i>${icon(hinh)}</i><span><b>${ten}</b><small class="${can ? 'nd-can' : ''}">${can || moTa}</small></span>${icon('phai')}</a></li>`;
        })}</ol>`}</section>`;
    };
    const veTuan = t => html`<div class="nhac nd-tuan">${icon('lich')}<span>${t.tron ? 'Tuần đầu đã có kết quả' : 'Hôm nay tròn một tuần'}</span><a class="nut be" href="#tuan-dau">Xem tuần đầu</a>${nut('tuan')}</div>`;
    let d;
    const hien = () => ve(host, html`${d.tuan ? veTuan(d.tuan) : ''}${d.viec.length ? veViec(d) : ''}`);
    const tai = async () => {
      try { d = await api.get('/api/ngay_dau'); hien(); }
      catch (e) { ve(host, html`<div class="nhac nd-tuan">${icon('canh')}<span>Chưa tải được việc ngày đầu. ${e.message}</span><button type="button" class="nut be" data-nd-lai>Thử lại</button></div>`); }
    };
    on(host, 'click', '[data-nd-lai]', b => App.lam(b, tai));
    on(host, 'click', '[data-nd-mo]', () => { mo = !mo; hien(); $('[data-nd-mo]', host).focus(); });
    on(host, 'click', 'a[data-nd]', (a, e) => { if (e.ctrlKey || e.metaKey || e.shiftKey || !DI[a.dataset.nd]) return; e.preventDefault(); App.lam(null, DI[a.dataset.nd]); });
    on(host, 'click', '[data-nd-an]', b => App.lam(b, async () => {
      const phan = b.dataset.ndAn; await api.post('/api/ngay_dau/an', { phan, an: true }); await tai();
      App.toast('Đã ẩn', 'ok', { nut: [['Hiện lại', () => App.lam(null, async () => { await api.post('/api/ngay_dau/an', { phan, an: false }); await tai(); })]], lau: 6000 });
    }));
    await tai();
  };

  const ai = c => ({ ten: c.name, id: c.id, dnc: c.dnc });
  const hen = c => c.dnc ? 'Khách không muốn liên hệ' : !c.hen ? 'Chưa có lịch hẹn' : c.hen < homNay() ? `Quá hẹn từ ${fmt.ngay(c.hen)}` : `Hẹn ${fmt.ngay(c.hen)}`;
  const bang = (g, trang, moi) => html`<div class="bang the nd-bang">${phanTrang({ tong: g.tong, trang, moi })}<table><thead><tr><th>Khách</th><th>Trạng thái</th><th>Phụ trách</th><th>Ngày vào</th><th>Lịch gọi</th></tr></thead><tbody>${g.ds.map(c => html`<tr data-id="${c.id}" tabindex="0">
    <td class="dau-the"><div class="co-dd">${ddKhach(c, 'be')}<div>${tenGoi(html`<b class="cat">${c.name}</b>`, c.phone, ai(c))}<small class="so">${soMang(c.phone, ai(c))}</small></div></div></td>
    <td class="bo-dd">${nhanTT(c.status)}</td><td data-nhan="Phụ trách">${c.owner_name || 'Chưa giao'}</td><td class="so bo-dd">${fmt.ngay(c.created)}</td>
    <td data-nhan="Lịch gọi" class="${c.dnc || c.hen >= homNay() ? '' : 'nd-quen'}">${hen(c)}</td></tr>`)}</tbody></table></div>`;

  App.page('tuan-dau', {
    ngoaiMenu: true, ten: 'Kết quả tuần đầu', icon: 'lich', quyen: ['bc_tong_quan'],
    async render(el) {
      const dau = phu => html`<div class="dau"><div><h1>Kết quả tuần đầu</h1><p class="so">${phu}</p></div></div>`;
      if (!App.meta.du_an.ngay_dau) return ve(el, html`${dau('')}${trong('Trang này dành cho chủ công ty', 'Xem số của bạn ở Dashboard.', html`<a class="nut" href="#dashboard">Về Dashboard</a>`)}`);
      let trang = 1, moi = soDong();
      const lay = () => api.get('/api/tuan_dau', { trang, moi_trang: moi }), d = await lay();
      if (d.mo_tu) return ve(el, html`${dau('')}${trong('Chưa đủ một tuần', `Trang này mở từ ${fmt.ngay(d.mo_tu)}.`, html`<a class="nut" href="#dashboard">Về Dashboard</a>`)}`);
      if (!d.khach && !d.so_don) return ve(el, html`${dau(`Từ ${fmt.ngay(d.tu)} tới ${fmt.ngay(d.den)}`)}${trong('Chưa có số', 'Tuần đầu chưa có khách mới và chưa có đơn nào.', App.duocVao('khach') ? html`<a class="nut" href="#khach">Mở Khách hàng</a>` : '')}`);
      const quen = d.khach - d.da_goi, g = d.chua_goi;
      ve(el, html`${dau(`Từ ${fmt.ngay(d.tu)} tới ${fmt.ngay(d.den)}${d.tron ? '' : ', hôm nay chưa hết ngày'}`)}
        ${d.co_mau ? html`<p class="nhac vang">${icon('canh')}<span>Số đang lẫn dữ liệu mẫu, chưa phải số thật. ${App.co('cd_du_lieu') ? html`<a href="#cai-dat?tab=du-lieu">Xóa dữ liệu mẫu</a>` : ''}</span></p>` : ''}
        <div class="dai-so nd-so">${oSo({ ten: 'Khách đã được gọi', so: d.khach ? fmt.so(d.da_goi) : 'Chưa có số', phu: `trong ${fmt.so(d.khach)} khách mới`, chinh: true, giai: 'Khách vào trong tuần đầu đã có ít nhất một lần gọi, nhắn' })}
          ${oSo({ ten: 'Đơn đã lên', so: fmt.so(d.so_don), phu: 'không tính đơn hủy, hoàn' })}${oSo({ ten: 'Khách chưa ai gọi', so: d.khach ? fmt.so(quen) : 'Chưa có số', phu: g?.khong_hen ? `${fmt.so(g.khong_hen)} khách chưa có lịch hẹn` : '' })}</div>
        ${App.duocVao('bao-cao') ? html`<p class="nd-nguon"><a href="#bao-cao?${new URLSearchParams({ muc: 'tong-quan', ky: 'chon', tu: d.tu, den: d.den })}">Mở Báo cáo đúng tuần này</a></p>` : ''}
        ${g ? html`<section class="khoi"><div class="khoi-dau">${BD.tieu('Khách còn chưa ai gọi')}</div><div data-nd-khach></div></section>` : ''}`);
      const cho = $('[data-nd-khach]', el); if (!cho) return;
      const veDs = k => ve(cho, k.tong ? bang(k, trang, moi) : trong(d.khach ? 'Khách nào cũng đã được gọi' : 'Tuần đầu chưa có khách mới', d.khach ? '' : 'Thêm khách hoặc nạp từ tệp ở màn Khách hàng.'));
      const tai = () => App.lam(null, async () => veDs((await App.nap(cho, lay)).chua_goi));
      on(cho, 'click', '.phan-trang [data-trang]', b => { trang = +b.dataset.trang; tai(); });
      on(cho, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; trang = 1; tai(); });
      on(cho, 'click', 'tr[data-id]', r => { if (!String(getSelection())) App.moKhach(+r.dataset.id); });
      on(cho, 'keydown', 'tr[data-id]', (r, e) => { if (e.key === 'Enter' && e.target === r) { e.preventDefault(); App.moKhach(+r.dataset.id); } });
      veDs(g);
    },
  });
})();
