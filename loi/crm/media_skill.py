"""Phòng Media: các skill làm video dùng chung cho mọi dự án. Chỉ có dữ liệu. Skill gắn với một dự án thì khai ở du_an/<mã>/media.json.

chi: 0 không tốn tiền, 1 tốn ít hoặc chỉ một bước, 2 tốn theo từng ảnh, từng clip. ton_tien = chi > 0: phải có người duyệt trần chi.
chi_nganh: chỉ gợi ý cho đúng ngành đã khai, trừ các dạng ghi ở moi_nganh.
viec: skill đứng ra làm được việc nào của media_lenh.VIEC. manh: dạng làm tốt nhất. lieu: có một trong các nguyên liệu này thì mới chạy tốt.
dan: dòng dặn thêm, chép vào lệnh khi gọi skill đó; dan_dung chỉ dành cho việc dựng, sửa. CRM không biết máy nào đã cài skill nào, nên lệnh luôn dặn cách xử lý khi thiếu.
Khảo sát trên máy công ty ngày 28/12/2026.
"""

SKILL = {
    'autovideo-son': dict(
        ten='Autovideo (tạo cảnh bằng AI)', goi='autovideo-son', lam_gi='Đạo diễn trọn video AI: chọn dạng, viết lời, tạo ảnh rồi clip nhân vật, dựng, kiểm và giao bản cuối',
        viec=['phan_tich', 'kich_ban', 'hinh', 'dung', 'sua'], dang=['nguoi_noi', 'review', 'mac_thu', 'meo_tay', 'hoi_dap', 'qc_15s', 'xem_nha', 'thong_so_3d', 'hd_phan_mem'],
        manh=['nguoi_noi', 'mac_thu', 'xem_nha', 'meo_tay'], nganh=['thoi_trang', 'my_pham', 'gia_dung', 'thuc_pham', 'giao_duc', 'bat_dong_san', 'dich_vu', 'noi_that'],
        lieu=['anh_sp', 'chua_co', 'ban_ve'], can=['Ảnh thật của món hàng đủ mặt trước, nghiêng, chi tiết', 'Tài khoản công cụ tạo ảnh, video còn hạn mức', 'Người duyệt ảnh cả loạt trước khi tạo clip'],
        tra=['Bản cuối mp4', 'Tờ khung hình để soát', 'Báo cáo chi phí đã dùng'], chi=2, chay='claude_code',
        uu_diem='Chưa có cảnh quay vẫn làm được, giữ nhân vật giống nhau suốt video, có bốn lần dừng cho người duyệt',
        han_che='Tốn tiền theo từng ảnh, clip. Cảnh AI không dùng làm bằng chứng và phải gắn nhãn nội dung AI. Cần máy có trình duyệt đăng nhập sẵn công cụ',
        dan=['Skill có các cổng chờ duyệt. Lời trong lệnh này đã duyệt, nên cổng duyệt lời chỉ còn duyệt dự toán. Vẫn dừng ở cổng duyệt ảnh cả loạt và cổng clip thử.',
             'Skill có bước tự gửi video mẫu lên dịch vụ xem video bên ngoài. Không làm bước đó khi chưa hỏi tôi.',
             'Clip đã ra mà lỗi thì báo giây nào, lỗi gì, giá làm lại rồi chờ tôi, không tự tạo lại.',
             'Skill có thể tự chuyển bản cuối sang thư mục thành phẩm chung. Được, miễn là ghi đường dẫn cuối cùng vào báo cáo.']),
    'video-ads-hpg': dict(
        ten='Video phần mềm từ ảnh màn hình', goi='video-ads-hpg', lam_gi='Dựng video hướng dẫn, quảng cáo phần mềm từ ảnh chụp màn hình: con trỏ, khoanh sáng, phụ đề, xuất ba khổ từ một kịch bản',
        viec=['kich_ban', 'dung', 'sua'], dang=['hd_phan_mem', 'qc_15s', 'hoi_dap', 'truoc_sau'], manh=['hd_phan_mem', 'qc_15s'], nganh=['phan_mem'], lieu=['man_hinh'], chi_nganh=True, moi_nganh=['hd_phan_mem'],
        can=['Bản phần mềm mẫu chạy trên máy với dữ liệu bịa', 'Danh sách bước bấm', 'Gói giọng đọc trả phí nếu video dùng để bán hàng'], tra=['mp4 ngang, dọc, 4:5', 'Ảnh ghép để soát', 'kich-ban.json để sửa về sau'], chi=1, chay='claude_code',
        uu_diem='Chỉ tốn tiền ở bước giọng đọc thật, sửa một câu không phải dựng lại từ đầu, một kịch bản ra đủ ba khổ',
        han_che='Chỉ hợp video phần mềm, không có cảnh người thật. Giọng nháp chỉ để canh nhịp, giọng gói miễn phí không được dùng để bán hàng',
        dan_dung=['Chuyển bảng phân cảnh dưới đây thành kich-ban.json, đừng viết lại chuyển động từ đầu.', 'Chỉ chụp bản mẫu ở 127.0.0.1 có dữ liệu bịa, xem lại từng ảnh trước khi dùng.',
             'Xem ảnh ghép và sửa tới khi đạt rồi mới xuất bản cuối, xuất một lần.', 'Khuôn có sẵn logo và màu của công ty làm khuôn: thay bằng logo dự án trong đề bài, không có tệp logo thì hỏi.',
             'Giọng thật chỉ tạo một lần, sau khi lời đã chốt và tôi đồng ý chi.']),
    'tiktok-video': dict(
        ten='Dựng video dọc giữ người xem', goi='tiktok-video', lam_gi='Nhịp cắt, câu móc, phụ đề nhảy theo từng chữ, thanh tên cho video dọc ngắn, dựng từ cảnh có sẵn',
        viec=['phan_tich', 'kich_ban', 'dung', 'sua'], dang=['review', 'mac_thu', 'truoc_sau', 'khach_ke', 'lam_ra', 'hau_truong', 'hoi_dap', 'meo_tay', 'qc_15s', 'su_kien', 'xem_nha', 'nguoi_noi'],
        manh=['review', 'mac_thu', 'truoc_sau', 'lam_ra', 'hau_truong', 'su_kien', 'meo_tay', 'qc_15s', 'xem_nha'], nganh=['thoi_trang', 'my_pham', 'gia_dung', 'thuc_pham', 'noi_that', 'dich_vu', 'bat_dong_san', 'su_kien', 'giao_duc'],
        lieu=['canh_that', 'nguoi_noi', 'loi_khach'], can=['Cảnh quay gốc, đặt tên theo số cảnh', 'Máy có ffmpeg', 'Người đọc soát phụ đề tiếng Việt'], tra=['mp4 dọc có phụ đề', 'Tệp phụ đề .srt'], chi=0, chay='claude_code',
        uu_diem='Dùng cảnh thật nên không tốn tiền tạo hình, mạnh ở nhịp cắt và phụ đề, hai thứ giữ người xem khi tắt tiếng',
        han_che='Phải có cảnh quay. Bản cài trên máy chỉ có phần tóm tắt, bộ mã gốc nằm ở kho tệp trên claude.ai; công cụ dựng Remotion cần giấy phép với công ty trên ba người',
        dan_dung=['Không thấy bộ mã gốc của skill thì dựng bằng ffmpeg theo các nguyên tắc trong skill, không tự tải mã từ mạng.', 'Phụ đề hiện một đến bốn chữ mỗi lần, chữ đang đọc nổi màu.']),
    'video-edit': dict(
        ten='Dựng clip người nói', goi='video-edit', lam_gi='Từ clip quay người nói: chọn lần nói hay nhất, cắt khoảng lặng, phụ đề, chữ nằm sau người, soát từng cú cắt',
        viec=['dung', 'sua'], dang=['nguoi_noi', 'khach_ke', 'hoi_dap'], manh=['nguoi_noi', 'khach_ke', 'hoi_dap'], nganh=['giao_duc', 'dich_vu', 'cong_nghiep', 'my_pham', 'bat_dong_san', 'phan_mem'],
        lieu=['nguoi_noi', 'loi_khach', 'canh_that'], can=['Clip gốc quay người nói, tiếng rõ', 'Máy có ffmpeg, Node, Python'], tra=['mp4 dọc đã cắt gọn', 'Danh sách đoạn đã chọn'], chi=0, chay='claude_code',
        uu_diem='Biến một buổi quay nói dài thành bản gọn, không tốn tiền, giữ đúng giọng và mặt người thật',
        han_che='Chỉ hợp clip một người nói, khổ dọc. Bản cài trên máy chỉ có phần tóm tắt, thiếu bộ mã gốc; máy không có card đồ họa thì tách nền rất chậm',
        dan_dung=['Chép lời bằng bản nhận dạng nhiều thứ tiếng, đặt tiếng Việt, rồi soát lại dấu và tên riêng.', 'Không thấy bộ mã gốc của skill thì cắt và ghép bằng ffmpeg, bỏ phần chữ sau người.', 'Không cắt câu làm đổi ý người nói.']),
    'video-review-do-gia-dung': dict(
        ten='Review đồ gia dụng', goi='video-review-do-gia-dung', lam_gi='Phân tích món đồ, đề xuất câu móc, phân cảnh, viết sẵn lệnh tạo ảnh và clip, bảng dựng, chú thích đăng bài',
        viec=['phan_tich', 'kich_ban', 'hinh'], dang=['review', 'truoc_sau', 'qc_15s', 'meo_tay'], manh=['review'], nganh=['gia_dung'], chi_nganh=True, lieu=['anh_sp', 'canh_that'],
        can=['Hai đến bốn góc ảnh thật của món đồ', 'Ảnh người mẫu đã đồng ý', 'Cách mua và ba công năng muốn khoe'], tra=['Phân cảnh', 'Lệnh tạo ảnh, clip theo từng cảnh', 'Bảng dựng', 'Hai bản chú thích'], chi=1, chay='ca_hai',
        uu_diem='Viết riêng cho đồ gia dụng, có kho câu móc và cách tránh món đồ bị méo trong clip AI',
        han_che='Chỉ viết lệnh, người làm tự bấm tạo ảnh, clip ở công cụ ngoài và tự dựng. Mặc định 45 đến 60 giây',
        dan=['Đề bài trong lệnh này thay cho phiếu sản phẩm của skill. Còn thiếu gì thì hỏi gộp một lần.', 'Thời lượng theo lệnh này, không theo mức 45 đến 60 giây của skill.',
             'Cảnh lắc, chà, đổ đầy, thử bền: đánh dấu tự quay bằng điện thoại, không để AI dựng.']),
    'quy-trinh-video-muse-gia-dung': dict(
        ten='Ghép clip Muse cho đồ gia dụng', goi='quy-trinh-video-muse-gia-dung', lam_gi='Hậu kỳ các clip đã tạo bằng Muse: ghép, chèn đặc điểm, tiếng động, chú thích',
        viec=['hinh', 'dung'], dang=['review', 'qc_15s'], manh=[], nganh=['gia_dung'], chi_nganh=True, lieu=['anh_sp'], can=['Clip đã tạo ở Muse', 'Ảnh món đồ, ảnh người dẫn'], tra=['mp4 đã ghép', 'Chú thích, hashtag'], chi=1, chay='ca_hai',
        uu_diem='Nhanh khi đã có sẵn clip Muse', han_che='Dựa vào một skill khác (tvc30s-museai) chưa thấy cài trên máy công ty. Mẫu lời có câu đoán giá nhiều mốc, dễ gây hiểu lầm nên không dùng',
        dan=['Bỏ câu nêu nhiều mốc giá trong mẫu lời của skill, dùng đúng lời trong bảng phân cảnh dưới đây.', 'Thiếu skill tvc30s-museai thì bỏ qua phần viết lời, chỉ làm hậu kỳ.']),
    'tu_lam': dict(
        ten='Đội tự quay, tự dựng', goi='', lam_gi='Claude viết danh sách cảnh quay, lời, bảng dựng; người trong đội quay và dựng',
        viec=['phan_tich', 'kich_ban', 'hinh', 'dung', 'sua'], dang=['case_b2b', 'khach_ke', 'lam_ra', 'hau_truong', 'su_kien', 'nguoi_noi', 'thong_so_3d', 'xem_nha', 'truoc_sau', 'review', 'mac_thu', 'hoi_dap', 'meo_tay', 'qc_15s', 'hd_phan_mem'],
        manh=['case_b2b', 'thong_so_3d', 'lam_ra', 'hau_truong'], nganh=[], lieu=['canh_that', 'nguoi_noi', 'ho_so', 'ban_ve', 'loi_khach'], can=['Người quay, người dựng', 'Máy quay hoặc điện thoại tốt, mic'],
        tra=['Danh sách cảnh quay', 'Bảng dựng từng giây', 'Phụ đề .srt'], chi=0, chay='ca_hai', uu_diem='Không cần cài skill, làm được mọi dạng, cảnh thật nên dùng làm bằng chứng được',
        han_che='Nhanh hay chậm tùy người trong đội', dan=['Không có skill dựng cho việc này. Trả ra danh sách cảnh quay, bảng dựng và phụ đề để người trong đội làm, đừng tự tạo hình thay cảnh thật.']),
}
for _d in SKILL.values():
    _d['ton_tien'] = _d['chi'] > 0
