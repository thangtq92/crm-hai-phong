"""Chữ của Bản đồ 5D (pl_ban_do.py): mỗi đường chở dữ liệu gì, chạy tự động hay chờ người bấm, và các luồng mẫu. Chỉ là dữ liệu.

Đường nối hệ thống ngoài với dự án tự có theo loi/crm/ket_noi_api.py: thêm một kết nối ở đó là bản đồ tự hiện. Muốn ghi rõ chở gì, mấy chiều thì khai thêm ở HE."""

VAO, RA = 'vao', 'ra'
TU, SU, TAY = 'Tự động', 'Có việc là chạy', 'Chờ người bấm'

# mã hệ thống: [(chiều, chở gì, cách chạy, nhịp)]. vao: từ hệ thống ngoài vào dự án
HE = {
    'pancake': [(VAO, 'Đơn, khách, sản phẩm, tồn kho', TU, 'Khoảng 1 phút một lần')],
    'facebook': [(VAO, 'Tiền chi, kết quả từng camp', TU, 'Theo lịch của dự án'), (RA, 'Lệnh bật, tắt, lên camp', TAY, 'Người có quyền bấm mới gửi')],
    'chat': [(VAO, 'Tin nhắn khách gửi Page', TU, '30 giây một lần, nhanh hơn khi có người đang xem'), (RA, 'Tin trả lời khách', TAY, 'Nhân viên bấm gửi')],
    'claude': [(RA, 'Tin nhắn cần đọc', SU, 'Khi khách nhắn'), (VAO, 'Đơn nháp, tóm tắt', SU, 'Đọc xong là trả về')],
    'sheet': [(VAO, 'Số từ bảng tính', TU, 'Theo lịch đã đặt')],
}
SHEET_TAY = [(VAO, 'Số từ bảng tính', TAY, 'Chưa đặt lịch, bấm mới lấy')]
HE_LA = [(VAO, 'Dữ liệu đồng bộ', TU, '')]  # kết nối mới chưa khai ở trên
POS_DAY = (RA, 'Đơn tạo ở CRM', TU, 'Có đơn mới là đẩy')  # chỉ vẽ khi dự án bật đẩy đơn

PHONG = (  # (mã phòng, mã đội ở phong_marketing, tên, màn)
    ('cn', '', 'Phòng Công nghệ', '#phong-lap-trinh?the=doi'),
    ('mkt', 'mkt', 'Phòng Marketing', '#phong-marketing'),
    ('media', 'media', 'Phòng Media', '#phong-media'),
    ('qc', 'qc', 'Phòng Quảng cáo', '#phong-quang-cao'))

# (mã, tên, tả, [(từ, tới, câu)]). 'da:<mã hệ thống>' là dự án đang nối hệ thống đó, 'da:nha' là dự án của công ty nơi ba đội làm việc
LUONG = (
    ('don', 'Một đơn hàng', 'Từ POS Cake tới số trên màn Tổng quan', [
        ('he:pancake', 'da:pancake', 'Dự án hỏi POS Cake, lấy đơn, sản phẩm và tồn kho vừa đổi'),
        ('da:pancake', 'tt', 'Dự án xếp loại đơn, tính doanh số. Trung tâm gom số về 5 phút một lần'),
        ('tt', 'nguoi', 'Số lên Tổng quan. Có việc cần người xem thì chuông báo'),
        ('tt', 'he:drive', 'Mỗi đêm gửi một bản sao lưu đã mã hóa lên Google Drive')]),
    ('tin', 'Một tin nhắn', 'Khách nhắn Page, AI đọc, nhân viên trả lời', [
        ('he:chat', 'da:chat', 'Dự án lấy tin nhắn mới của các Page đang nối'),
        ('da:chat', 'he:claude', 'Bật AI thì tin được gửi cho Claude đọc'),
        ('he:claude', 'da:chat', 'Claude trả về đơn nháp, chờ người kiểm'),
        ('nguoi', 'da:chat', 'Nhân viên đọc lại, sửa rồi bấm gửi hoặc lên đơn'),
        ('da:chat', 'he:chat', 'Tin trả lời đi ngược về Page')]),
    ('khach', 'Một khách từ landing', 'Khách để lại tin tới lúc có người gọi', [
        ('he:landing', 'tt', 'Khách bấm gửi ở landing. Trung tâm kiểm trang gửi, bỏ tin rác, lưu lại'),
        ('tt', 'nguoi', 'Chuông báo người được giao nhận khách'),
        ('tt', 'da:ban', 'Khách sang màn Khách hàng của dự án bán hàng: tự chuyển nếu đã bật, không thì bấm tay')]),
    ('qc', 'Tiền quảng cáo', 'Từ số Facebook tới quyết định tăng, tắt', [
        ('he:facebook', 'da:facebook', 'Dự án lấy tiền chi và kết quả từng camp'),
        ('da:facebook', 'ph:qc', 'Phòng Quảng cáo so với mức hòa vốn, chỉ ra camp nên tăng, nên tắt'),
        ('ph:qc', 'nguoi', 'Phòng chỉ đề xuất, người có quyền đọc lý do rồi quyết'),
        ('nguoi', 'da:facebook', 'Người bấm duyệt ở dự án'),
        ('da:facebook', 'he:facebook', 'Lệnh bật, tắt, đổi tiền gửi sang Facebook')]),
    ('giao-ai', 'Một việc giao nhân sự AI', 'Nhắc tên trong nhóm chat tới bản nháp ở dự án', [
        ('nguoi', 'tt', 'Nhắc tên một nhân sự AI kèm việc. Thiếu ô nào thì được hỏi lại, đủ mới vào Sổ yêu cầu'),
        ('nguoi', 'tt', 'Chủ hệ thống duyệt. Chưa duyệt thì không ai làm'),
        ('tt', 'da:nha', 'CRM mở đúng một lượt ở Trợ lý chuyên môn của dự án, đứng tên người giao'),
        ('da:nha', 'tt', 'CRM hỏi dự án hai phút một lần, báo chờ duyệt, xong, vướng trong đúng chủ đề')]),
    ('bai', 'Một bài, một video', 'Đội Marketing và Media làm, người duyệt', [
        ('da:nha', 'ph:mkt', 'Đề bài và bối cảnh của dự án vào Trợ lý chuyên môn'),
        ('ph:mkt', 'da:nha', 'Agent Marketing viết, tự soát, nộp bản nháp'),
        ('da:nha', 'ph:media', 'Đề bài video sang đội Media'),
        ('ph:media', 'da:nha', 'Đội Media nộp kịch bản, bảng dựng'),
        ('nguoi', 'da:nha', 'Người phụ trách duyệt rồi mới đăng')]),
    ('hoi', 'Một câu hỏi cho nhân sự AI', 'Hỏi trong nhóm chat, AI trả lời ngay', [
        ('nguoi', 'tt', 'Nhắc tên một nhân sự AI kèm câu hỏi trong nhóm chat'),
        ('tt', 'he:ai-noi', 'CRM bỏ câu có thông tin khách, tiền, che tên viết hoa, giữ chỗ tiền trong mức tháng rồi mới gửi. Hết mức thì trả lời theo sổ việc'),
        ('he:ai-noi', 'tt', 'Câu trả lời vào đúng chủ đề. AI không tạo việc, không duyệt, không đổi tiền')]),
    ('yc', 'Một yêu cầu sửa CRM', 'Từ câu yêu cầu tới bản mới đang chạy', [
        ('he:doc', 'tt', 'CRM đọc tài liệu yêu cầu 10 phút một lần, việc mới vào ngăn Chờ duyệt'),
        ('nguoi', 'tt', 'Chủ hệ thống duyệt. Chưa duyệt thì không ai làm'),
        ('tt', 'ph:cn', 'Việc đã duyệt giao cho đội agent: tự giao nếu đã bật ở Duyệt việc, không thì bấm Giao cho đội'),
        ('ph:cn', 'tt', 'Đội báo tiến độ từng bước về CRM'),
        ('ph:cn', 'he:github', 'Mã viết xong gửi lên GitHub, máy ở đó kiểm lại từ đầu'),
        ('he:github', 'tt', 'Kiểm đạt và được duyệt thì máy chủ nhận bản mới')]),
)
