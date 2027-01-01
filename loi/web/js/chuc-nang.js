'use strict';
/* Danh mục chức năng: một hộp bày đủ module, màn và chức năng phụ nằm trong từng màn, gõ là ra, bấm là tới. Dùng chung cho mọi dự án và Trung tâm, bấm mới tải.
   App.chucNang({ noi, nhom: [[tên nhóm, [mã màn]]], ten(mã), con: [[mã màn cha, [mã màn nằm trong]]], duAn: [{ ten, duong, anh }] })
   Màn nào hiện do nơi gọi đã lọc theo quyền. Chức năng phụ chỉ là lối tắt: [tên, phần sau dấu ?, chữ hay gõ khác, quyền]. Bài kiểm chuc_nang.py bắt phần nào trỏ tới thẻ không có thật */
(() => {
  /* Dùng ở trong từng dự án */
  const PHU_DA = {
    'san-pham': [['Combo', 'tab=combo', 'bán kèm trọn gói'], ['Khuyến mại', 'tab=km', 'ưu đãi giảm giá tặng']],
    'pos-hoan': [['Đơn cần cứu', 'tab=cuu', 'giao hụt'], ['Đơn đang về', 'tab=ve', 'chuyển hoàn'], ['Đơn đã hoàn', 'tab=da'], ['Phiếu đổi trả', 'tab=phieu', 'đổi hàng']],
    'pos-kho': [['Xuất nhập tồn', 'tab=xnt'], ['Gợi ý nhập hàng', 'tab=nhap', 'đặt hàng sắp hết'], ['Khách chờ hàng', 'tab=cho']],
    'hoan-hang': [['Tỷ lệ hoàn', 'the=ty-le', 'phần trăm hoàn', 'ms_hoan_ty_le']],
    'lai-that': [['Hàng chậm bán', 'tab=cham', 'tồn lâu']],
    'khai-thac': [['Hàng mới về', 'the=hang'], ['Kéo mua lần 2', 'the=lan2', 'mua lại']],
    'mkt-noi-dung': [['Kho bài', 'tab=kho'], ['Kênh đăng', 'tab=kenh', 'page tiktok']],
    'phong-media': [['Kế hoạch video', 'tab=ke-hoach'], ['Kho mẫu video', 'tab=mau'], ['Kết quả video', 'tab=ket-qua']],
    'mkt-quang-cao': [['Kế hoạch camp', 'tab=camp', 'chiến dịch ads'], ['Chi theo ngày', 'tab=chi', 'tiền quảng cáo nhập chi phí']],
    'dao-ads': [['Nhân bản camp', 'the=nhan-ban', '', 'ms_camp'], ['Mẫu và theo dõi', 'the=mau', '', 'ms_camp'], ['Tra cứu camp', 'the=tra-cuu', '', 'ms_ads']],
    'bao-cao': [['Doanh số', 'muc=doanh-so', 'doanh thu', 'bc_doanh_so'], ['Khách hàng', 'muc=khach-hang', 'báo cáo khách', 'bc_khach_hang'], ['Sản phẩm', 'muc=san-pham', 'báo cáo hàng bán chạy', 'bc_san_pham'], ['Hiệu quả', 'muc=hieu-qua', 'nguồn phễu chiến dịch', 'bc_hieu_qua'], ['Nhân sự', 'muc=nhan-su', 'xếp hạng nhân viên', 'bc_nhan_su'], ['Hội thoại', 'muc=hoi-thoai', 'cuộc gọi tin nhắn', 'bc_hoi_thoai']],
    'cai-dat': [['Chính sách', 'tab=chinh-sach', 'giảm giá đổi trả', 'cd_gia'], ['Quy trình chăm lại', 'tab=quy-trinh', 'mốc gọi khách', 'cd_gia'], ['Nhân viên', 'tab=nhan-vien', 'tài khoản vai trò', 'cd_nhan_vien'], ['Phân quyền', 'tab=phan-quyen', 'vai trò', 'quanly'], ['Bộ nhận diện', 'tab=nhan-dien', 'màu logo', 'quanly'], ['Dữ liệu và sao lưu', 'tab=du-lieu', 'nhập xuất excel', 'cd_du_lieu'], ['Nhật ký', 'tab=nhat-ky', 'lịch sử', 'cd_nhat_ky']],
    'website': [['Bài lên web', 'tab=bai', 'đăng bài wordpress'], ['Sức khỏe web', 'tab=do', 'tốc độ seo'], ['Kế hoạch website', 'tab=ke']],
    'ke-hoach': [['Roadmap', 'xem=roadmap', 'lộ trình'], ['Bảng việc', 'xem=bang', 'kanban'], ['Dòng thời gian', 'xem=tg', 'gantt'], ['Lịch việc', 'xem=lich'], ['Theo người', 'xem=nguoi']],
    'phoi-hop': [['Ai lo mảng nào', 'tab=mang'], ['Yêu cầu của khách', 'tab=yc'], ['Người hai bên', 'tab=nguoi', 'liên hệ'], ['Ma trận việc', 'tab=ma-tran']],
    'ho-so-da': [['Gói sản phẩm', 'tab=goi', 'dịch vụ giá'], ['Kênh triển khai', 'tab=kenh'], ['Mục tiêu dự án', 'tab=dich'], ['Tài liệu hồ sơ', 'tab=tep', 'word excel pdf tệp']],
    'hop-dong': [['Điều khoản', 'tab=dk'], ['Cam kết từng kỳ', 'tab=ky'], ['Vượt phạm vi', 'tab=vuot'], ['Thu tiền', 'tab=tien', 'thanh toán công nợ', 'hd_tien']],
    'nguon-luc': [['Đội mình', 'tab=u'], ['Đơn vị thuê ngoài', 'tab=ag', 'agency']],
    'tri-thuc': [['Tài liệu kỹ thuật', 'tab=kt'], ['Sổ số liệu', 'tab=so'], ['Câu cấm', 'tab=cam'], ['Bài học', 'tab=bh', 'kinh nghiệm']],
    'tro-ly-cm': [['Lịch sử chạy', 'tab=luot'], ['Kho bối cảnh', 'tab=kho'], ['Bộ skill', 'tab=skill']],
    'kenh-lanh-dao': [['Ma trận tuần', 'tab=tuan'], ['Nhịp đăng', 'tab=nhip'], ['Kết quả kênh', 'tab=kq']],
    'kinh-doanh': [['Bàn giao', 'tab=giao'], ['Cơ hội', 'tab=co-hoi', 'báo giá'], ['Khách 360', 'tab=khach'], ['Bằng chứng', 'tab=bang-chung'], ['Phân tích', 'tab=phan-tich']],
  };
  /* Dùng ở Trung tâm: Quản trị và Trang làm việc */
  const PHU_TT = {
    'muc-tieu': [['Việc của tôi', 'tab=toi'], ['Việc hôm nay', 'tab=ngay'], ['Bảng việc', 'tab=giao', 'giao việc kanban'], ['Phản hồi việc', 'tab=phan-hoi'], ['Mẫu làm theo', 'tab=mau']],
    'bo-nao': [['Ưu tiên', 'xem=uu-tien'], ['Roadmap', 'xem=roadmap', 'lộ trình quý'], ['Tra cứu tri thức', 'xem=tra-cuu']],
    'gui-tb': [['Tin đã gửi', 'tab=da-gui'], ['Theo dõi đã nhận', 'tab=theo-doi']],
    'phong-lap-trinh': [['Điều phối', 'the=dieu-phoi', 'giao việc'], ['Đội agent', 'the=doi'], ['Bản đồ 5D', 'the=ban-do', 'luồng dữ liệu'], ['Luồng GitHub', 'the=github', 'nhánh'], ['Từng người làm', 'the=bao-cao', 'báo cáo đội'], ['Bài học', 'the=kinh-nghiem', 'kinh nghiệm']],
    'so-yeu-cau': [['Duyệt việc', 'tab=duyet', 'chờ duyệt yêu cầu']],
    'phong-marketing': [['Ấn phẩm', 'the=an-pham', 'landing ảnh slide'], ['Đội Marketing', 'the=doi', 'agent'], ['Khách để lại tin', 'buoc=5&the=khach', 'landing'], ['Bán CRM theo ngành', 'buoc=6&the=nganh']],
    'phong-media': [['Ấn phẩm', 'the=an-pham', 'ảnh video'], ['Đội Media', 'the=doi', 'agent']],
    'phong-quang-cao': [['Đội Quảng cáo', 'the=doi', 'agent'], ['Camp từng dự án', 'buoc=5&the=du-an', 'chiến dịch ads'], ['Luật đã học', 'buoc=6&the=luat']],
    'khach-web': [['Nơi nhận khách', 'tab=noi', 'landing webcake', 'chu']],
    'khach-thue': [['Gói và tính năng', 'the=goi', 'bảng giá'], ['Theo ngành', 'the=nganh'], ['Khách mẫu', 'the=mau']],
    'gioi-thieu': [['Khách được giới thiệu', 'the=khach'], ['Hoa hồng', 'the=khoan', 'chi trả'], ['Chính sách, tỷ lệ', 'the=chinh-sach']],
    'bang-cong': [['Công cả tháng', 'tab=thang'], ['Ngoài giờ', 'tab=ngoai-gio', 'tăng ca'], ['Lịch sử lỗi công', 'tab=loi']],
    'cai-dat-ht': [['Thông báo', 'muc=tb'], ['Công ty', 'muc=cty', 'phòng ban'], ['Trang của tôi', 'muc=tt'], ['Trợ lý', 'muc=tl', 'nhắc việc'], ['Giờ làm', 'muc=gio', 'ca văn phòng'], ['Đăng nhập, bảo mật', 'muc=bm', 'mật khẩu'], ['Kết nối', 'muc=kn', 'pos facebook'], ['Sao lưu', 'muc=sl', 'google drive']],
    'suc-khoe': [['Lịch sử Golive', 'the=golive', 'duyệt đưa lên bản mới', 'chu'], ['Tri thức hỏi AI', 'the=tri-thuc', '', 'man:so-yeu-cau'], ['Độ ổn định', 'the=on-dinh', 'sự cố', 'chu']],
    'nhat-ky': [['Lượt truy cập', 'xem=truy-cap'], ['Việc đã làm', 'xem=viec']],
  };
  const gon = s => String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
  /* Trong dự án hỏi quyền của dự án, ở Trung tâm hỏi vai của tài khoản. 'man:<mã>' là phải vào được màn đó */
  const duoc = (q, tt) => !q || (q.startsWith('man:') ? App.duocVao(q.slice(4)) : tt ? App.la(q) : q === 'quanly' ? App.me.role === 'quanly' : App.co(q));

  App.chucNang = ({ noi, nhom, ten, con = [], duAn = [] }) => {
    if ($('dialog.cn-hop')) return;
    const tt = typeof App.la === 'function', PHU = tt ? PHU_TT : PHU_DA, cua = new Map(con);
    const phu = (i, cha = '') => (PHU[i] || []).filter(p => duoc(p[3], tt)).map(([t, q, tu = '']) => ({ ten: t, duong: `#${i}?${q}`, tu, duoi: cha || ten(i), icon: App.pages[i].icon }));
    const muc = nhom.map(([t, ds]) => ({ ten: t || 'Chung', ds: ds.map(i => ({ ten: ten(i), dai: App.pages[i].ten, duong: '#' + i, icon: App.pages[i].icon, con: [...phu(i), ...(cua.get(i) || []).flatMap(c => [{ ten: ten(c), duong: '#' + c, tu: '', duoi: ten(i), icon: App.pages[c].icon }, ...phu(c, ten(i))])] })) }));
    if (duAn.length) muc.push({ ten: 'Dự án', ds: duAn.map(d => ({ ten: d.ten, dai: 'Vào dự án ' + d.ten, duong: d.duong, anh: d.logo, icon: 'hop', con: [] })) });
    const phang = muc.flatMap(m => m.ds.flatMap(x => [{ ...x, tu: x.dai, o: m.ten }, ...x.con.map(c => ({ ...c, o: `${m.ten} › ${c.duoi}` }))]));
    for (const x of phang) { x.t1 = gon(x.ten); x.t2 = gon(`${x.ten} ${x.tu} ${x.o}`); }
    const hinh = x => x.anh ? html`<img class="cn-anh" src="${x.anh}" alt="">` : icon(x.icon);
    const bang = () => html`<div class="cn-cot">${muc.map(m => html`<section><h3>${m.ten}</h3><ul>${m.ds.map(x => html`<li><a class="cn-man" href="${x.duong}">${hinh(x)}<span>${x.ten}</span></a>${x.con.length ? html`<div class="cn-phu">${x.con.map(c => html`<a href="${c.duong}">${c.ten}</a>`)}</div>` : ''}</li>`)}</ul></section>`)}</div>`;
    const kq = chu => {
      const tu = gon(chu).split(/\s+/).filter(Boolean), q = tu.join(' ');
      const diem = x => x.t1 === q ? 0 : x.t1.startsWith(q) ? 1 : x.t1.includes(q) ? 2 : tu.every(t => x.t1.includes(t)) ? 3 : 4;
      const ds = phang.filter(x => tu.every(t => x.t2.includes(t))).map(x => [diem(x), x]).sort((a, b) => a[0] - b[0]).slice(0, 30);
      return ds.length ? html`<ul class="cn-kq">${ds.map(([, x]) => html`<li><a href="${x.duong}">${hinh(x)}<b>${x.ten}</b><small>${x.o}</small></a></li>`)}</ul>` : trong('Không có chức năng nào khớp', 'Thử gõ ngắn hơn, không cần dấu. Chức năng bạn chưa được mở quyền thì không hiện ở đây.');
    };
    App.modal({
      tieuDe: 'Chức năng, ' + noi, rong: 'rong cn-hop', than: html`<div class="cn-tim">${icon('tim')}<input type="search" placeholder="Gõ tên chức năng, không cần dấu" aria-label="Tìm chức năng" autocomplete="off" enterkeyhint="go"></div><div data-cn-than aria-live="polite"></div>`,
      mo: d => {
        const o = $('input', d), el = $('[data-cn-than]', d), di = a => { d.dong(); a.getAttribute('href')[0] === '#' ? location.hash = a.getAttribute('href') : App.roi(a.getAttribute('href')); };
        const veLai = () => ve(el, o.value.trim() ? kq(o.value) : bang());
        veLai(); o.addEventListener('input', veLai);
        on(d, 'click', '[data-cn-than] a', (a, e) => { if (e.ctrlKey || e.metaKey || e.shiftKey) return; e.preventDefault(); di(a); });
        d.addEventListener('keydown', e => {
          if (e.key === 'Enter' && e.target === o) { e.preventDefault(); const a = o.value.trim() && $('.cn-kq a', el); if (a) di(a); return; }
          if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
          const ds = [o, ...$$('a', el)], k = ds.indexOf(document.activeElement) + (e.key === 'ArrowDown' ? 1 : -1); e.preventDefault(); ds[Math.max(0, Math.min(ds.length - 1, k))].focus();
        });
      },
    });
  };
})();
