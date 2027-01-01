"""Chữ viết sẵn của tab Tri thức hỏi AI: chủ đề, yếu tố của một câu lệnh, mẫu câu, bài ngắn. Đề xuất nằm ở dx_bai.py. tri_thuc.py tính số và ghép câu thật trong Sổ vào.

Mẫu tìm viết không dấu, chữ thường, vì câu đã bỏ dấu trước khi so. Tệp nêu ở BAI phải có thật, bài kiểm tri_thuc_kiem.py xét."""

# mã: (tên, giải thích, mẫu tìm, mảng bài học). Bằng điểm thì chủ đề đứng trước thắng
CHU_DE = {
    'ket_noi': ('Kết nối ngoài', 'POS Cake, Facebook, Pancake, hãng giao hàng, Google Sheet, khóa kết nối', r'pos ?cake|\bpos\b|pancake|facebook|\bfb\b|\bapi\b|webhook|google sheet|gg sheet|\bsheet\b|slack|zalo|telegram|j&t|viettel|webcake|landing|ket noi|ma hoa don|drive\b|cake\b', ()),
    'bao_mat': ('Bảo mật, phân quyền', 'Ai xem được gì, mật khẩu, khóa, thử tấn công, sao lưu', r'bao mat|phan quyen|quyen (?:xem|cua|theo|han)|mat khau|pentest|tan cong|sao luu|ro ri|khoa (?:doc|bi|dang|ket noi|cua)|vai tro|dang nhap|duoc xem', ('bao_mat',)),
    'git': ('Git và đưa lên trang chính', 'Nhánh, gộp, kiểm trên GitHub, máy chủ, lên bản', r'\bgit\b|github|golive|\bvps\b|may chu|subdomain|ten mien|domain|hosting|commit|\bnhanh (?:viec|main|git)|xung dot|dua (?:thang )?len|day (?:thang |xong )?len|len ban|ban (?:chinh|that|moi|\d)|localhost|\blocal\b|\bmain\b|clou|\broots?\b|\d\.\d+ len', ('git', 'kiem')),
    'ai': ('AI và đội agent', 'Phiên Claude, luồng song song, skill, giao việc cho đội', r'claude|\bagent\b|\bluong\b|da luong|song song|skill|token|\bphien\b|chatgpt|\bai\b(?= (?:chat|phan|tu|lam|thuc|doc|co|khong|de))|soi-phien|tri thuc|prompt|leader|\bdoi (?:lap trinh|agent|voi crm|phong)|noi doi|so yeu cau|tat may|off may|khoa may|uy quyen|tu dong (?:duyet|phe duyet)|tu hoc|tu dong lam', ('quy_trinh', 'hieu')),
    'du_lieu': ('Dữ liệu và số liệu', 'Báo cáo, cách tính, nạp dữ liệu, tốc độ kho dữ liệu', r'bao cao|du lieu|so lieu|dashboard|\bdata\b|database|doanh (?:so|thu)|thong ke|chi so|\broas\b|lai that|chi phi|bieu do|ty le|dong bo|phan tich|bo loc|dong tien|nap (?:so|du|khach)|excel', ('du_lieu',)),
    'giao_dien': ('Giao diện', 'Bố cục, màu, điện thoại, dễ nhìn dễ dùng', r'giao dien|\bux\b|\bui\b|mau sac|di dong|mobile|dien thoai|\bpopup\b|\bmenu\b|\bnut\b|\blogo\b|\b[35]d\b|bo cuc|man hinh|\bcot\b|\bicon\b|\bchu\b(?= (?:bi|chim|nho|to))|xau|roi mat|\bcss|hieu ung|nen\b(?= (?:anh|toi))|hien thi|thiet ke|\bvien\b|\broi nhieu|avatar|header|\bo loc|canh ngan ha|bo tich|cup vao', ('giao_dien',)),
    'nghiep_vu': ('Nghiệp vụ bán hàng, dịch vụ, nhân sự', 'Đơn, khách, chăm lại, quảng cáo, dự án dịch vụ, chấm công, lương', r'don hang|\bdon\b|khach|\bsale\b|cham lai|\bcamp\b|quang cao|cham cong|\bluong thang|bang luong|nhan (?:vien|su)|diem danh|chuc (?:danh|vu)|van don|giao hang|hoan hang|san pham|\bkho\b|hop dong|vinalift|\beia\b|thezela|msmile|an cung|muc tieu|giao viec|\bviec\b|\bpage\b|\bca lam|quy trinh|nghi phep|vinh danh|van hoa|dia chi giao|hang muc|\bnv-\d|tin tuc|\bvideo\b|\bslide\b|du an moi|du an trien khai|tao luon du an|\bcmo\b|\babm\b|chat', ()),
    'phan_mem': ('Cách phần mềm chạy', 'Cấu trúc mã, lõi chung, bộ nhớ đệm, lỗi, tốc độ', r'cau truc|\bcode\b|\bma nguon|\bcore\b|\bloi\b|module|cache|toc do|\bcham\b|thuat toan|realtime|phan mem|tinh nang|chuc nang|he thong|\btest\b|kiem tra|so loi|toi uu', ('ma', 'kiem')),
}

# mã: (tên, mẫu tìm trong câu, nên viết thế nào)
YEU_TO = {
    'man': ('Nói rõ màn nào', r'\bman (?:hinh )?\w+|\bmuc (?!do|uu|tieu)\w+|\btab\b|\btrang (?!thai)\w+|https?://|/admin|#\w|dashboard|\bo (?:cho|phan|cot|nut)\b', 'Ghi tên màn hoặc dán link đang mở'),
    'ai_dung': ('Nói rõ ai dùng', r'\bsale\b|nhan vien|quan ly|giam doc|\bceo\b|ke toan|khach hang|nhan su|tai khoan|vai tro|truong (?:phong|nhom)|nguoi dung|\bdoi\b|marketing', 'Ghi vai trò sẽ dùng: Sale, quản lý, kế toán'),
    'so': ('Có số mong muốn', r'\d+ ?(?:%|px|k\b|h\b|ngay|gio|phut|giay|dong|thang|tuan|nguoi|don|trieu|muc|man|cot|tieu chi|bang|phuong an)', 'Ghi số: mấy ngày, bao nhiêu dòng, hạn mấy giờ'),
    'anh': ('Kèm ảnh', r'kem (?:\d+ )?anh|gui anh|anh kem|\(anh', 'Chụp màn đang nói tới, khoanh chỗ cần sửa'),
    'mau': ('Có mẫu để theo', r'vi du|\bmau\b|tham khao|giong|nhu (?:ben|ban|man|file|hinh)|https?://', 'Chỉ một màn, một trang đã ưng ý để làm theo'),
    'xong': ('Nói rõ thế nào là xong', r'\bde (?:xem|biet|nhin|quan ly|theo doi|toi|nhan vien|sale|de )|muc dich|ket qua|sao cho|dat duoc|truoc \d+[h:]', 'Ghi xong thì ai làm được việc gì'),
}

# Mẫu đầu viết có dấu, vì bỏ dấu thì rối lẫn với rồi, thô lẫn với thợ. Tìm bằng nguyen_nhan()
# (tên, mẫu tìm trong cột Vấn đề của các việc hiểu chưa đúng, ai sửa được gì). Trúng mẫu nào trước thì thuộc mẫu đó
NGUYEN_NHAN = (
    ('Giao diện chưa ưng, phải làm lại', r'\b(?:thô|xấu|(?<!rắc )(?<!bối )rối|chìm)\b|đơn điệu|sơ sài|ô thừa', 'Gửi mẫu đã ưng và đòi xem bản phác trước khi dựng.'),
    ('AI không nói rõ hoặc hướng dẫn thiếu bước', r'khong noi|chua noi|khong bao truoc|thieu buoc|chua tra loi|kho thay|khong thay|chi bao loi|ma khong|tat san|hai cho', 'Lỗi phía AI. Yêu cầu trả lời kèm link và từng bước.'),
    ('AI đoán sai hoặc hiểu nhầm phạm vi', r'\bdoan\b|hieu nham|la sai|nham|chi dem|tung tep|tu tim', 'Ghi rõ phạm vi và điều không được làm.'),
    ('Nhập nhầm chỗ, nhầm loại', r'bi dan|dan o|chon nham|khoa', 'Gửi ảnh màn đang mở trước khi dán khóa hay đổi cài đặt.'),
)

# (mã dòng trong Sổ, câu viết lại). Câu viết lại là gợi ý, màn nói rõ là chưa từng gửi
VI_DU = (
    ('may-2612-306', 'Màn Lên camp ngày mai (kèm ảnh) đang rối. Người chạy quảng cáo mở lên cần trả lời được ba câu: tắt camp nào, giữ camp nào, tăng tiền camp nào. Đưa ba nhóm đó lên đầu, phần còn lại gập vào. Cho tôi xem bản phác trước khi làm.'),
    ('may-2712-381', 'Màn đăng nhập: giữ bố cục hiện có, đổi nền sang cảnh cảng biển ban đêm, màu xanh đậm và vàng của Hải Phong, không quá ba chi tiết chuyển động. Mẫu tôi thích là ảnh kèm theo. Đưa hai phương án để tôi chọn trước.'),
    ('may-2512-129', 'Nhân viên vào CRM chưa thấy chỗ bấm bắt đầu ca. Đặt nút Bắt đầu làm việc ngay trang đầu, cho mọi vai trò trừ quản lý. Bấm xong thì ghi giờ vào bảng công. Kèm ảnh mẫu.'),
    ('may-2812-499', 'Dự án EIA và Vinalift thiếu phần quản lý việc. Trưởng dự án cần: giao việc có hạn, xem ai đang trễ, duyệt kết quả. Làm ba việc này trước, liệt kê phần còn thiếu để tôi chọn đợt sau.'),
    ('may-2512-212', 'Tôi là quản lý, muốn xem hồ sơ 360 độ của một khách. Mở màn nào, bấm chỗ nào? Trả lời bằng link và từng bước, chưa cần sửa gì.'),
    ('may-2512-161', 'Tôi dán khóa POS Cake ở màn Kết nối của dự án Thezela, bấm Thử thì báo lỗi (kèm ảnh cả màn, đã che khóa). Tìm nguyên nhân rồi chỉ tôi dán lại ở đâu.'),
)

# (loại việc, khi nào dùng, mẫu câu)
MAU = (
    ('Hỏi để hiểu', 'Chưa muốn sửa gì', 'Câu hỏi, chưa phải yêu cầu làm: [điều muốn biết]. Trả lời bằng lời thường, nêu ví dụ ở màn [tên màn] của CRM, và cho link tới chỗ đó.'),
    ('Báo lỗi', 'Đang chạy sai', 'Màn [tên màn] của dự án [tên dự án] bị lỗi. Tôi làm: [các bước]. Tôi thấy: [điều xảy ra]. Đúng ra phải: [điều mong muốn]. Bị lúc [giờ], trên [máy tính hoặc điện thoại]. Kèm ảnh. Tìm nguyên nhân gốc, sửa, thêm phép kiểm để không lặp lại.'),
    ('Thêm tính năng', 'Có việc mới cần làm trên CRM', '[Vai trò] cần [việc phải làm được] ở màn [tên màn]. Hiện đang làm bằng [cách cũ], mất [bao lâu]. Xong nghĩa là: [ai] bấm [gì] thì thấy [gì]. Ai không được xem: [vai trò]. Phân tích và đưa phương án trước, tôi chọn rồi mới viết mã.'),
    ('Sửa giao diện', 'Khó nhìn, khó dùng', 'Màn [tên màn] (kèm ảnh, khoanh chỗ chưa ổn). Người xem là [vai trò], mở lên cần thấy ngay [một đến ba điều]. Làm giống [màn đã ưng ý]. Giữ nguyên [phần không đổi]. Cho xem bản phác ở máy tính và điện thoại trước khi dựng.'),
    ('Làm báo cáo', 'Cần số để quyết định', 'Báo cáo để [vai trò] quyết định [việc gì], xem mỗi [ngày hoặc tuần]. Các số cần có: [liệt kê]. Cách tính [số dễ nhầm] là [công thức]. So với [kỳ trước hoặc mục tiêu]. Số nào chưa có nguồn thì ghi là chưa có, không ước lượng.'),
    ('Nối với bên ngoài', 'Facebook, POS, hãng giao hàng', 'Nối [tên bên ngoài] cho dự án [tên dự án] để lấy [dữ liệu gì], [bao lâu] một lần. Chỉ đọc, chưa ghi ngược. Hướng dẫn tôi từng bước lấy khóa, dán ở màn nào, bấm gì để thử. Tôi không gửi khóa trong chat.'),
    ('Đưa lên trang chính', 'Đã xem và ưng ý', 'Đưa [tên việc] lên trang chính. Kiểm đủ, sao lưu trước. Có đổi giá, lương, quyền hay xóa dữ liệu thì dừng lại hỏi tôi. Lên xong báo: số bản, giờ lên, mở màn nào để xem.'),
)

# Theo thứ tự nên đọc. cho: (tên, '#màn' hoặc đường dẫn tệp). hoi: mẫu tìm các câu đã hỏi
BAI = (
    dict(ma='mot-lan-bam', ten='Một lần bấm nút đi qua những đâu', y=('Trình duyệt vẽ màn hình và gửi câu hỏi về máy chủ. Máy chủ xem bạn là ai, có quyền không, rồi mới đọc kho dữ liệu và trả số về.', 'Vì vậy một màn chậm có thể do ba nơi: mạng, máy chủ tính lâu, hoặc màn hình vẽ nhiều. Báo lỗi chậm nên kèm màn nào và lúc mấy giờ để tìm đúng nơi.'),
         cho=(('Cửa vào của máy chủ', 'trung_tam/may_chu.py'), ('Phần chung của mọi màn', 'loi/web/js/core.js')), thu='Mở Sức khỏe hệ thống, xem bảng Chỗ mở để biết màn nào mất lâu nhất.', hoi=r'toc do|dang cham|load du lieu|cache'),
    dict(ma='loi-va-du-an', ten='Phần lõi dùng chung và phần riêng của dự án', y=('Phần dùng chung nằm ở thư mục loi, mọi dự án cùng chạy. Phần riêng của từng dự án nằm ở du_an. Trung tâm giữ đăng nhập, nhân sự, thông báo.', 'Sửa ở lõi thì mọi dự án đổi theo. Khi giao việc hãy nói rõ: chỉ dự án này hay tất cả.'),
         cho=(('Cấu trúc mã theo dự án', '#cau-truc'), ('Danh sách dự án đang chạy', 'trung_tam/du_an.py')), thu='Mở Cấu trúc mã, chọn một dự án rồi xem dự án đó dùng những phần nào của lõi.', hoi=r'module|\bcore\b|loi chung|du an khac|cau truc (?:code|ma|thiet ke|he thong)|nhieu du an'),
    dict(ma='kho-du-lieu', ten='Dữ liệu nằm ở đâu, số tính lúc nào', y=('Mỗi dự án có một kho dữ liệu riêng, là một tệp trên máy chủ. Báo cáo không lưu số sẵn mà cộng lại từ đơn, khách, chi phí mỗi khi mở.', 'Số lệch thường do nguồn chưa về đủ hoặc hai bên hiểu một chỉ số khác nhau. Yêu cầu báo cáo nên ghi luôn cách tính.'),
         cho=(('Tìm số bất thường', '#kiem-so'), ('Cách mở kho dữ liệu', 'trung_tam/nen.py')), thu='Chọn một số trên Dashboard và hỏi AI: số này cộng từ bảng nào, bỏ những dòng nào.', hoi=r'database|big data|so lieu|cach tinh|bao cao (?:doanh|kinh)'),
    dict(ma='quyen', ten='Quyền được kiểm ở máy chủ', y=('Ẩn nút trên màn hình chỉ để gọn. Chặn thật nằm ở máy chủ: người không có quyền gọi thẳng cũng bị từ chối.', 'Khi thêm tính năng, hãy nói ai được xem, ai được sửa. Thiếu câu này là lý do hay gặp khiến có người không thấy màn.'),
         cho=(('Tài khoản và quyền theo dự án', '#nhan-su'), ('Danh sách màn theo vai trò', 'trung_tam/tai_khoan.py')), thu='Đăng nhập bằng một tài khoản Sale mẫu và so các màn thấy được với tài khoản của bạn.', hoi=r'phan quyen|vai tro|quyen xem|khong hien thi'),
    dict(ma='nhanh-va-gop', ten='Nhánh, commit và gộp', y=('Mỗi phiên AI làm trên một nhánh, như một bản nháp riêng. Commit là một lần lưu có ghi chú. Gộp là đưa bản nháp vào nhánh chính tên main.', 'Hai phiên sửa cùng một tệp thì phải xử lý chỗ trùng. Vì vậy giao việc nên tách theo màn, không giao hai phiên cùng một màn.'),
         cho=(('Luồng GitHub', '#phong-lap-trinh?the=github'), ('Lệnh xem ai đang sửa tệp nào', 'ban-cat/ai_lam.py')), thu='Mở Luồng GitHub, tìm một nhánh đang làm và xem nó thuộc yêu cầu nào.', hoi=r'\bgit\b|github|commit|xung dot|\bnhanh main'),
    dict(ma='kiem', ten='Vì sao phải chờ kiểm', y=('Trước khi vào main, GitHub chạy lại các bài kiểm: đăng nhập, quyền, tiền, từng màn hình, thử tấn công. Một bài hỏng là chưa được vào.', 'Bài kiểm giữ cho việc sửa chỗ này không làm hỏng chỗ khác. Lỗi đã gặp nên thành một bài kiểm mới để máy tự nhớ.'),
         cho=(('Bài học và nơi đang chặn', '#phong-lap-trinh?the=kinh-nghiem'), ('Lệnh kiểm trước khi đẩy', 'ban-cat/kiem_truoc.py')), thu='Khi giao sửa lỗi, thêm câu: thêm phép kiểm để không lặp lại.', hoi=r'\btest\b|pentest|tan cong|kiem (?:thu|nhanh)'),
    dict(ma='len-ban', ten='Từ main tới trang chính', y=('Vào main chưa phải là đã lên. Máy chủ lấy bản mới khi đã kiểm xong, sao lưu rồi mới đổi. Bản đụng quyền, giá, lương hay xóa dữ liệu phải chờ bạn duyệt.', 'Chỉ tính là đã lên khi bản đó có trong Lịch sử Golive.'),
         cho=(('Lịch sử Golive', '#suc-khoe?the=golive'), ('Phần duyệt bản mới', 'trung_tam/len_ban.py')), thu='Mở Lịch sử Golive, bấm bản mới nhất và đọc mục Cách xem.', hoi=r'golive|len ban|trang chinh|ban chinh|ban that'),
    dict(ma='phien-ai', ten='Một phiên AI nhớ được gì', y=('Mỗi phiên chỉ biết những gì có trong phiên đó và trong kho mã. Phiên mới không nhớ chuyện đã nói ở phiên cũ, trừ khi được ghi vào Sổ, tài liệu hoặc bộ nhớ.', 'Việc quan trọng nên nằm trong Sổ yêu cầu, đừng chỉ nói trong chat. Phiên dài quá thì tóm tắt lại sẽ rơi chi tiết.'),
         cho=(('Sổ yêu cầu', '#so-yeu-cau'), ('Quy tắc mọi phiên đều đọc', 'CLAUDE.md')), thu='Mở phiên mới và đưa mã yêu cầu trong Sổ thay vì kể lại từ đầu.', hoi=r'\bphien\b|tri thuc|tiep tuc phan|\bskill\b'),
    dict(ma='nhieu-luong', ten='Khi nào chia nhiều luồng thì nhanh', y=('Nhiều luồng chỉ nhanh khi các việc không chạm nhau. Cùng sửa một tệp hoặc cùng chờ một lượt kiểm thì thêm luồng không nhanh hơn, chỉ tốn thêm.', 'Thay vì ra lệnh chia 20 luồng, hãy liệt kê các việc và nói việc nào cần trước. AI tự chia phần nào chạy song song được.'),
         cho=(('Điều phối các phiên', '#phong-lap-trinh?the=dieu-phoi'), ('Cách chia việc', 'ban-cat/chia_viec.py')), thu='Lần tới viết ba việc kèm thứ tự ưu tiên và không ghi số luồng.', hoi=r'\d+ luong|da luong|song song|doc lap'),
    dict(ma='ket-noi', ten='Khóa kết nối và bên ngoài', y=('Nối với Facebook, POS Cake hay hãng giao hàng cần một khóa. Khóa giống chìa nhà: ai có là vào được, nên chỉ dán ở màn Kết nối, không gửi trong chat.', 'Bên ngoài có thể chậm, đổi luật hoặc khóa hết hạn. Khi số không về, xem trạng thái kết nối trước rồi mới nghi phần mềm lỗi.'),
         cho=(('Các khóa đang dùng', '#khoa-ket-noi'), ('Cách giữ khóa', 'trung_tam/khoa_ket_noi.py')), thu='Mở Khóa kết nối và xem khóa nào sắp hết hạn.', hoi=r'\bapi\b|webhook|pos ?cake|facebook|\bkhoa (?:doc|ket noi|dang)'),
)
