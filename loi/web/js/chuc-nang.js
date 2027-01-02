'use strict';
/* Danh mục chức năng: một hộp bày đủ module, màn và chức năng phụ nằm trong từng màn, gõ là ra, bấm là tới. Dùng chung cho mọi dự án và Trung tâm, bấm mới tải.
   App.chucNang({ noi, nhom: [[tên nhóm, [mã màn]]], ten(mã), con: [[mã màn cha, [mã màn nằm trong]]], duAn: [{ ten, duong, anh }] })
   Màn nào hiện do nơi gọi đã lọc theo quyền. Chức năng phụ chỉ là lối tắt: [tên, phần sau dấu ?, chữ hay gõ khác, quyền]. Bài kiểm chuc_nang.py bắt phần nào trỏ tới thẻ không có thật */
(() => {
  /* Dùng ở trong từng dự án */
  const PHU_DA = {
    'san-xuat': [['Bài website', 'loai=web', 'bài viết'], ['Case study', 'loai=case', 'bài dự án'], ['Video', 'loai=video', 'kịch bản clip'], ['Sale kit', 'loai=kit', 'tài liệu bán hàng'], ['Tin tức, sự kiện', 'loai=tin'], ['Tư liệu dự án', 'loai=tu_lieu', 'ảnh chụp']],
    'cham-lai-khach-hang': [['Khách tới kỳ', 'tab=toi-ky', 'nên gọi lại'], ['Đường quay lại', 'tab=duong'], ['So sánh nhóm', 'tab=nhom']],
    'san-pham': [['Combo', 'tab=combo', 'bán kèm trọn gói'], ['Khuyến mại', 'tab=km', 'chương trình ưu đãi giảm giá tặng']],
    'pos-hoan': [['Đơn cần cứu', 'tab=cuu', 'giao hụt'], ['Đơn đang về', 'tab=ve', 'chuyển hoàn'], ['Đơn đã hoàn', 'tab=da'], ['Phiếu đổi trả', 'tab=phieu', 'đổi hàng']],
    'pos-kho': [['Xuất nhập tồn', 'tab=xnt'], ['Gợi ý nhập hàng', 'tab=nhap', 'đặt hàng sắp hết'], ['Khách chờ hàng', 'tab=cho']],
    'hoan-hang': [['Tỷ lệ hoàn', 'the=ty-le', 'phần trăm hoàn', 'ms_hoan_ty_le']],
    'lai-that': [['Hàng chậm bán', 'tab=cham', 'tồn lâu']],
    'khai-thac': [['Hàng mới về', 'the=hang'], ['Kéo mua lần 2', 'the=lan2', 'mua lại']],
    'mkt-noi-dung': [['Kho bài', 'tab=kho'], ['Kênh đăng', 'tab=kenh', 'page tiktok']],
    'phong-media': [['Kế hoạch video', 'tab=ke-hoach'], ['Kho mẫu video', 'tab=mau'], ['Kết quả video', 'tab=ket-qua']],
    'mkt-quang-cao': [['Kế hoạch camp', 'tab=camp', 'chiến dịch ads'], ['Chi theo ngày', 'tab=chi', 'tiền quảng cáo nhập chi phí']],
    'dao-ads': [['Nhân bản camp', 'the=nhan-ban', '', 'ms_camp'], ['Mẫu và theo dõi', 'the=mau', '', 'ms_camp'], ['Tra cứu camp', 'the=tra-cuu', '', 'ms_ads']],
    'bao-cao': [['Doanh số', 'muc=doanh-so', 'doanh thu', 'bc_doanh_so'], ['Khách hàng', 'muc=khach-hang', 'báo cáo khách', 'bc_khach_hang'], ['Sản phẩm', 'muc=san-pham', 'báo cáo hàng bán chạy', 'bc_san_pham'], ['Hiệu quả', 'muc=hieu-qua', 'nguồn phễu chiến dịch', 'bc_hieu_qua'], ['Nhân sự', 'muc=nhan-su', 'xếp hạng nhân viên bán nhiều nhất', 'bc_nhan_su'], ['Hội thoại', 'muc=hoi-thoai', 'cuộc gọi tin nhắn', 'bc_hoi_thoai']],
    'cai-dat': [['Chính sách', 'tab=chinh-sach', 'giảm giá đổi trả', 'cd_gia'], ['Quy trình chăm lại', 'tab=quy-trinh', 'mốc gọi khách', 'cd_gia'], ['Tỷ lệ hoàn từng kỳ', 'tab=ty-le-hoan', 'phần trăm hoàn hoa hồng', 'cd_hoan'], ['Nhân viên', 'tab=nhan-vien', 'tài khoản vai trò', 'cd_nhan_vien'], ['Phân quyền', 'tab=phan-quyen', 'vai trò', 'quanly'], ['Bộ nhận diện', 'tab=nhan-dien', 'màu logo', 'quanly'], ['Dữ liệu và sao lưu', 'tab=du-lieu', 'nhập xuất excel backup', 'cd_du_lieu'], ['Nhật ký', 'tab=nhat-ky', 'lịch sử ai đã sửa dữ liệu', 'cd_nhat_ky']],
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
    'thu-hang': [['Bảng xếp hạng', 'tab=bang', 'thi đua'], ['Thang bậc', 'tab=bac', 'lên bậc']],
    'tong-quan': [['Dòng tiền', 'xem=tien', 'đã thu tiền'], ['Khách cũ', 'xem=khach', 'mua lại'], ['Quảng cáo, hoa hồng', 'xem=ads', 'roas chi ads']],
    'don-tu': [['Ngày lễ và phép', 'tab=phep', 'phép năm nghỉ lễ', 'qt-hr']],
    'muc-tieu': [['Việc của tôi', 'tab=toi'], ['Việc hôm nay', 'tab=ngay'], ['Mục tiêu', 'tab=muc-tieu', 'kpi chỉ tiêu'], ['Bảng việc', 'tab=giao', 'giao việc kanban'], ['Phản hồi việc', 'tab=phan-hoi'], ['Tổng hợp mục tiêu', 'tab=tong', '', 'ql'], ['Mẫu làm theo', 'tab=mau']],
    'bo-nao': [['Ưu tiên', 'xem=uu-tien'], ['Roadmap', 'xem=roadmap', 'lộ trình quý'], ['Tra cứu tri thức', 'xem=tra-cuu']],
    'gui-tb': [['Tin đã gửi', 'tab=da-gui'], ['Theo dõi đã nhận', 'tab=theo-doi']],
    'phong-lap-trinh': [['Điều phối', 'the=dieu-phoi', 'giao việc'], ['Đội agent', 'the=doi'], ['Bản đồ 5D', 'the=ban-do', 'luồng dữ liệu'], ['Luồng GitHub', 'the=github', 'nhánh'], ['Từng người làm', 'the=bao-cao', 'báo cáo đội'], ['Chi phí AI, GitHub', 'the=chi-phi', 'hóa đơn tiền mỗi việc mỗi lượt kiểm'], ['Bài học', 'the=kinh-nghiem', 'kinh nghiệm']],
    'cau-truc': [['So dự án', 'xem=tinh-nang', 'bảng tính năng dự án nào có đang bật tắt']],
    'so-yeu-cau': [['Duyệt việc', 'tab=duyet', 'chờ duyệt yêu cầu']],
    'phong-marketing': [['Ấn phẩm', 'the=an-pham', 'landing ảnh slide'], ['Đội Marketing', 'the=doi', 'agent'], ['Khách để lại tin', 'buoc=5&the=khach', 'landing'], ['Bán CRM theo ngành', 'buoc=6&the=nganh']],
    'phong-media': [['Ấn phẩm', 'the=an-pham', 'ảnh video'], ['Đội Media', 'the=doi', 'agent']],
    'phong-quang-cao': [['Đội Quảng cáo', 'the=doi', 'agent'], ['Camp từng dự án', 'buoc=5&the=du-an', 'chiến dịch ads'], ['Luật đã học', 'buoc=6&the=luat']],
    'khach-web': [['Nơi nhận khách', 'tab=noi', 'landing webcake', 'chu']],
    'khach-thue': [['Gói và tính năng', 'the=goi', 'bảng giá'], ['Theo ngành', 'the=nganh'], ['Khách mẫu', 'the=mau']],
    'gioi-thieu': [['Khách được giới thiệu', 'the=khach'], ['Hoa hồng', 'the=khoan', 'chi trả'], ['Chính sách, tỷ lệ', 'the=chinh-sach']],
    'bang-cong': [['Công cả tháng', 'tab=thang'], ['Ngoài giờ', 'tab=ngoai-gio', 'tăng ca'], ['Lịch sử lỗi công', 'tab=loi']],
    'cai-dat-ht': [['Thông báo', 'muc=tb', 'tắt thông báo'], ['Công ty', 'muc=cty', 'phòng ban'], ['Trang của tôi', 'muc=tt'], ['Trợ lý', 'muc=tl', 'nhắc việc'], ['Giờ làm', 'muc=gio', 'ca văn phòng'], ['Đăng nhập, bảo mật', 'muc=bm', 'mật khẩu'], ['Kết nối', 'muc=kn', 'pos facebook'], ['Sao lưu', 'muc=sl', 'google drive backup']],
    'suc-khoe': [['Lịch sử Golive', 'the=golive', 'duyệt đưa lên bản mới', 'chu'], ['Tri thức hỏi AI', 'the=tri-thuc', '', 'man:so-yeu-cau'], ['Độ ổn định', 'the=on-dinh', 'sự cố', 'chu']],
    'nhat-ky': [['Lượt truy cập', 'xem=truy-cap'], ['Việc đã làm', 'xem=viec']],
  };
  /* Chữ nhân viên hay gõ cho từng màn, khi tên màn không có sẵn chữ đó. Chung cho hai khu, màn không có ở khu nào thì bỏ qua */
  const HAY_GO = {
    'dashboard': 'doanh thu doanh số tổng quan trang chủ', 'viec': 'gọi cho khách phải gọi nhắc việc', 'tin-nhan': 'chat khách inbox hội thoại', 'don': 'danh sách đơn hàng lên đơn tạo đơn chốt đơn giao hàng ship vận đơn phí ship đơn kẹt giao không được', 'pos-hoan': 'bom hàng trả hàng', 'hoan-hang': 'bom hàng trả hàng vận đơn', 'khach': 'hồ sơ khách 360 độ thêm khách tìm khách số điện thoại danh bạ xuất excel danh sách khách', 'bao-cao': 'báo cáo 360 độ toàn cảnh dự án tỷ lệ chốt đơn của sale', 'san-pham': 'mã hàng giá bán thêm sản phẩm mới', 'pos-kho': 'kho hàng', 'so-khieu-nai': 'phàn nàn', 'lich': 'lịch hẹn', 'mkt-quang-cao': 'tốn bao nhiêu tiền quảng cáo chi phí ads', 'tro-ly': 'gọi điện kịch bản', 'chia-khach': 'phân khách giao khách', 'cham-diem': 'đánh giá nhân viên', 'ban-do': 'tỉnh nào mua nhiều', 'kinh-doanh': 'báo giá cho khách', 'an-pham': 'đặt làm ảnh', 'lai-that': 'lợi nhuận lãi lỗ', 'cho-duyet': 'duyệt bài', 'lich-noi-dung': 'bài viết content kế hoạch đăng bài', 'chien-dich': 'campaign', 'cuoc-hop': 'họp biên bản',
    'thu-hang': 'kpi chấm điểm nhân viên đánh giá', 'tong-quan': 'báo cáo 360 độ toàn cảnh công ty lãi lỗ doanh thu doanh số so sánh tháng trước dashboard trang chủ', 'chat-nb': 'nhắn tin cho đồng nghiệp trao đổi thêm người vào nhóm chat', 'nhan-su': 'phân quyền tạo tài khoản thêm nhân viên vai trò khóa tài khoản người nghỉ việc thêm người mới đổi mật khẩu', 'nhan-vien': 'thêm nhân viên thêm người mới hồ sơ hợp đồng lao động hết hạn nghỉ việc', 'don-tu': 'nghỉ phép xin nghỉ đi muộn về sớm làm thêm giờ quên chấm công đơn nghỉ', 'phieu-luong': 'tiền lương thưởng hoa hồng', 'bang-cong': 'chấm công giờ làm cả nhóm nhân viên đi muộn đi trễ', 'cham-cong': 'chấm công vào ca tan ca', 'bang-luong': 'tiền lương thưởng phiếu lương', 'du-an': 'bật tắt dự án thêm dự án tạo dự án', 'suc-khoe': 'máy chủ chậm', 'so-loi': 'báo lỗi lỗi phần mềm lỗi hệ thống', 'khach-thue': 'khách thuê sắp hết hạn gói', 'xep-ca': 'đổi lịch làm việc ca làm', 'khoa-ket-noi': 'api token facebook pos', 'nhat-ky': 'lịch sử thao tác ai đã sửa dữ liệu ai xóa', 'yeu-cau': 'báo lỗi phần mềm bị treo góp ý đề xuất', 'muc-tieu': 'giao việc cho nhân viên', 'cham-lai-khach-hang': 'khách lâu chưa mua lại', 'trang-toi': 'đổi mật khẩu đổi ảnh đại diện thông tin cá nhân', 'so-yeu-cau': 'yêu cầu góp ý duyệt',
  };
  const gon = s => String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
  /* Trong dự án hỏi quyền của dự án, ở Trung tâm hỏi vai của tài khoản. 'man:<mã>' là phải vào được màn đó */
  const RIENG = { 'qt-hr': () => QT && App.me.ns.hr, ql: () => App.la('chu', 'lanh_dao') || App.me.ns.ql }; /* luật riêng của vài thẻ ở Trung tâm */
  const duoc = (q, tt) => !q || (q.startsWith('man:') ? App.duocVao(q.slice(4)) : tt ? RIENG[q]?.() ?? App.la(q) : q === 'quanly' ? App.me.role === 'quanly' : App.co(q));

  App.chucNang = ({ noi, nhom, ten, con = [], duAn = [] }) => {
    if ($('dialog.cn-hop')) return;
    const tt = typeof App.la === 'function', PHU = tt ? PHU_TT : PHU_DA, cua = new Map(con);
    const phu = (i, cha = '') => (PHU[i] || []).filter(p => duoc(p[3], tt)).map(([t, q, tu = '']) => ({ ten: t, duong: `#${i}?${q}`, tu, duoi: cha || ten(i), icon: App.pages[i].icon }));
    const muc = nhom.map(([t, ds]) => ({ ten: t || 'Chung', ds: ds.map(i => ({ ma: i, ten: ten(i), dai: App.pages[i].ten, duong: '#' + i, icon: App.pages[i].icon, con: [...phu(i), ...(cua.get(i) || []).flatMap(c => [{ ten: ten(c), duong: '#' + c, tu: HAY_GO[c] || '', duoi: ten(i), icon: App.pages[c].icon }, ...phu(c, ten(i))])] })) }));
    if (duAn.length) muc.push({ ten: 'Dự án', ds: duAn.map(d => ({ ten: d.ten, dai: 'Vào dự án ' + d.ten, duong: d.duong, anh: d.logo, icon: 'hop', con: [] })) });
    const phang = muc.flatMap(m => m.ds.flatMap(x => [{ ...x, tu: `${x.dai} ${HAY_GO[x.ma] || ''}`, o: m.ten }, ...x.con.map(c => ({ ...c, o: `${m.ten} › ${c.duoi}` }))]));
    for (const x of phang) { x.t1 = gon(x.ten); x.t2 = gon(` ${x.ten} ${x.tu} ${x.o}`); }
    const hinh = x => x.anh ? html`<img class="cn-anh" src="${x.anh}" alt="">` : icon(x.icon);
    const bang = () => html`<div class="cn-cot">${muc.map(m => html`<section><h3>${m.ten}</h3><ul>${m.ds.map(x => html`<li><a class="cn-man" href="${x.duong}">${hinh(x)}<span>${x.ten}</span></a>${x.con.length ? html`<div class="cn-phu">${x.con.map(c => html`<a href="${c.duong}">${c.ten}</a>`)}</div>` : ''}</li>`)}</ul></section>`)}</div>`;
    const kq = chu => {
      const tu = gon(chu).split(/\s+/).filter(Boolean), q = tu.join(' ');
      const diem = x => x.t1 === q ? 0 : x.t1.startsWith(q) ? 1 : x.t1.includes(q) ? 2 : tu.every(t => x.t1.includes(t)) ? 3 : 4;
      const ds = phang.filter(x => tu.every(t => x.t2.includes(' ' + t))).map(x => [diem(x), x]).sort((a, b) => a[0] - b[0]).slice(0, 30);
      return { duong: ds.map(([, x]) => x.duong), ve: ds.length ? html`<ul class="cn-kq">${ds.map(([, x]) => html`<li><a href="${x.duong}">${hinh(x)}<b>${x.ten}</b><small>${x.o}</small></a></li>`)}</ul>` : '' };
    };
    /* Hỏi cả hệ thống: câu hỏi lời thường, màn ở dự án khác, màn chưa được mở kèm lý do (trung_tam/tim_chuc_nang.py). Đường dẫn của chính nơi đang đứng thì rút về phần sau dấu # */
    const day = tt ? location.pathname === '/' ? '/?o=1#' : location.pathname + '#' : `/${document.documentElement.dataset.ma || ''}/#`, coTT = tt || App.trungTam;
    const hoi = async chu => { const q = 'cua-toi/chuc-nang?q=' + encodeURIComponent(chu), d = await (tt ? api.get('/tt/api/' + q) : trungTam(q)); return d.ds.map(x => ({ ...x, duong: x.duong.startsWith(day) ? x.duong.slice(day.length - 1) : x.duong })); };
    const veXa = (ds, co) => { const con = ds.filter(x => !x.duong || !co.includes(x.duong)); return con.length ? html`<h3 class="cn-xa">${co.length ? 'Ở nơi khác, hoặc bạn chưa mở được' : 'Có ở những nơi này'}</h3><ul class="cn-kq">${con.map(x => { const o = html`${icon(x.icon)}<span><b>${x.ten}</b>${x.vi ? html`<em>${x.vi}</em>` : ''}</span><small>${[x.noi, x.duoi].filter(Boolean).join(' › ')}</small>`; return x.duong ? html`<li><a href="${x.duong}">${o}</a></li>` : html`<li class="cn-khoa">${o}</li>`; })}</ul>` : ''; };
    const KHONG = () => trong('Không có chức năng nào khớp', 'Thử gõ ngắn hơn hoặc gọi bằng tên khác, không cần dấu.');
    App.modal({
      tieuDe: 'Chức năng, ' + noi, rong: 'rong cn-hop', than: html`<div class="cn-tim">${icon('tim')}<input type="search" placeholder="Hỏi: xem tồn kho ở đâu" maxlength="120" aria-label="Tìm chức năng" autocomplete="off" enterkeyhint="go"></div><div data-cn-than aria-live="polite"></div>`,
      mo: d => {
        const o = $('input', d), el = $('[data-cn-than]', d), di = a => { const u = a.getAttribute('href'); d.dong(); u[0] === '#' ? diHash(u) : App.roi(u); };
        let luot = 0, hen = 0;
        const veLai = () => {
          const chu = o.value.trim(), nay = ++luot; clearTimeout(hen);
          if (!chu) return ve(el, bang());
          const gan = kq(chu), xa = coTT && chu.length > 1;
          ve(el, html`${gan.ve}<div data-cn-xa>${xa ? html`<p class="mo cn-cho">Đang tìm ở các nơi khác...</p>` : gan.ve ? '' : KHONG()}</div>`);
          if (!xa) return;
          hen = setTimeout(async () => {
            let v; try { v = veXa(await hoi(chu), gan.duong) || (gan.ve ? '' : KHONG()); } catch (e) { v = html`<p class="mo cn-cho">Chưa tìm được ở các nơi khác: ${e.message}</p>`; }
            if (nay === luot && d.open) ve($('[data-cn-xa]', el), v);
          }, 300);
        };
        veLai(); o.addEventListener('input', veLai);
        on(d, 'click', '[data-cn-than] a', (a, e) => { if (e.ctrlKey || e.metaKey || e.shiftKey) return; e.preventDefault(); di(a); });
        d.addEventListener('keydown', e => {
          if (e.key === 'Enter' && e.target === o) { e.preventDefault(); const a = o.value.trim() && $('.cn-kq a', el); if (a) di(a); return; }
          if (e.target !== o && e.key.length === 1 && e.key !== ' ' && !e.ctrlKey && !e.metaKey && !e.altKey) return o.focus(); /* đang chọn kết quả mà gõ tiếp thì chữ vào lại ô tìm */
          if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
          const ds = [o, ...$$('a', el)], k = ds.indexOf(document.activeElement) + (e.key === 'ArrowDown' ? 1 : -1); e.preventDefault(); ds[Math.max(0, Math.min(ds.length - 1, k))].focus();
        });
      },
    });
  };
})();
