"""Mục tiêu và việc mẫu để làm theo. Chỉ là lời gợi ý điền sẵn vào hộp Đặt mục tiêu, Giao việc: không tự ghi gì vào dữ liệu.
Mức đầu kỳ và đích luôn để trống (dau, dich là None), người đặt nhập số thật của mình; chieu: 'len' hay 'xuong' là hướng cần đi. Kết quả có nguon thì CRM tự lấy số (mt_so.NGUON)."""
from .nen import route


def _v(ten, vi_tri, xong_khi, mo_ta, muc, con=(), ngay=5, uu=False):
    """vi_tri: ai thường làm. ngay: số ngày tới hạn. con: [(tên việc con, vị trí)]."""
    return {'ten': ten, 'vi_tri': vi_tri, 'xong_khi': xong_khi, 'mo_ta': mo_ta, 'muc': list(muc), 'con': [{'ten': t, 'vi_tri': v} for t, v in con], 'ngay': ngay, 'uu': uu}


def _k(ten, nguon, dv, chieu, viec):
    return {'ten': ten, 'nguon': nguon, 'dv': dv, 'dau': None, 'dich': None, 'chieu': chieu, 'viec': viec}


MAU = [
    {'khoa': 'khach-cu', 'ten': 'Khách đã mua quay lại nhiều hơn', 'vi_sao': 'Khách cũ đã tin mình, bán lại không tốn tiền quảng cáo.', 'ai': 'Trưởng nhóm Sale, CSKH', 'kq': [
        _k('Khách đã mua quay lại mua tiếp', 'mua_lai', '%', 'len', [
            _v('Gọi lại khách mua cách đây 60 ngày', 'CSKH', 'Mỗi khách trong danh sách đều có ghi kết quả cuộc gọi trên CRM', 'Lấy danh sách ở màn Khai thác khách. Hỏi thăm việc dùng hàng trước, rồi mới mời mua tiếp.',
               ('Lọc danh sách khách mua cách đây 50 tới 70 ngày', 'Soạn 3 câu mở đầu, đọc thử thành tiếng', 'Gọi mỗi ngày 15 khách, ghi kết quả ngay sau cuộc gọi', 'Hẹn ngày gọi lại cho khách chưa quyết', 'Gửi trưởng nhóm 3 câu khách từ chối nhiều nhất'),
               (('Chuẩn bị ưu đãi cho khách mua lại', 'Trưởng nhóm'), ('Gọi 50 khách mua nhiều tiền nhất', 'CSKH'), ('Nhắn tin cho khách không nghe máy', 'CSKH')), 5, True),
            _v('Tìm 5 lý do khách mua một lần rồi thôi', 'CSKH', 'Một trang có 5 lý do, mỗi lý do kèm số khách nói', 'Hỏi thật, không bào chữa. Ghi nguyên lời khách.', ('Chọn 30 khách mua một lần', 'Gọi hỏi, ghi nguyên lời', 'Gom lại thành 5 lý do', 'Đề xuất cách sửa cho 2 lý do đầu'), (), 7)]),
        _k('Việc chăm khách làm đúng hẹn', 'dung_hen', '%', 'len', [
            _v('Dọn hết việc chăm khách quá hạn', 'Sale', 'Màn Việc hôm nay không còn việc quá hạn', 'Làm việc trễ lâu nhất trước. Khách không còn nhu cầu thì ghi rõ lý do rồi đóng việc.', ('Mở Việc hôm nay, lọc quá hạn', 'Xử lý 20 việc trễ lâu nhất', 'Dời hẹn việc chưa làm được, ghi lý do'), (), 3, True)]),
        _k('Doanh số từ khách mua lại', 'tien_cu', 'triệu', 'len', [
            _v('Làm combo riêng cho khách đã mua', 'Trưởng nhóm', 'Combo đã có trên CRM và cả nhóm biết cách chào', 'Dựa vào món khách hay mua kèm. Tính đủ tiền ship và khả năng hoàn trước khi chốt giá.', ('Xem 5 món hay mua cùng nhau', 'Tính giá và lãi từng combo', 'Xin quản lý duyệt giá', 'Tạo combo trên CRM', 'Hướng dẫn nhóm cách chào'), (), 5)])]},
    {'khoa': 'giam-hoan', 'ten': 'Giảm đơn hoàn mà không giảm số đơn', 'vi_sao': 'Mỗi đơn hoàn mất tiền ship hai chiều và mất luôn khách.', 'ai': 'Trưởng nhóm Sale, Vận đơn', 'kq': [
        _k('Tỷ lệ đơn hoàn, hủy', 'hoan', '%', 'xuong', [
            _v('Hỏi lý do 20 đơn hoàn gần nhất', 'Vận đơn', 'Bảng 20 đơn, đơn nào cũng có lý do khách nói', 'Gọi trong giờ hành chính. Không nghe máy thì nhắn tin, thử lại 2 lần.', ('Lấy 20 đơn hoàn mới nhất', 'Gọi từng khách, ghi lý do', 'Gom theo nhóm: đổi ý, sai hàng, giao chậm, không liên lạc được', 'Báo quản lý nhóm nhiều nhất'),
               (('Gọi khách hỏi lý do', 'Vận đơn'), ('Xem lại lời tư vấn của 5 đơn khách đổi ý', 'Trưởng nhóm')), 4, True)]),
        _k('Đơn được gọi xác nhận trước khi gửi', '', '%', 'len', [
            _v('Gọi xác nhận mọi đơn trước 10 giờ sáng', 'Sale', 'Đơn nào gửi đi cũng có ghi chú đã gọi xác nhận', 'Xác nhận đủ: tên hàng, số tiền, địa chỉ, giờ nhận tiện nhất.', ('Mở đơn mới của hôm qua và sáng nay', 'Gọi xác nhận đủ 4 điều', 'Ghi chú vào đơn', 'Giữ lại đơn không gọi được, thử lại buổi chiều'), (), 5, True),
            _v('Viết lại lời xác nhận đơn', 'Trưởng nhóm', 'Bản mới dưới 40 giây, cả nhóm đang dùng', '', ('Nghe lại 5 cuộc gọi', 'Viết bản mới', 'Cho 2 bạn dùng thử một ngày', 'Sửa rồi gửi cả nhóm'), (), 4)])]},
    {'khoa': 'quang-cao', 'ten': 'Quảng cáo ra khách mới mà vẫn có lãi', 'vi_sao': 'Tăng tiền chỉ có ích khi mẫu đang chạy còn lãi sau hoàn.', 'ai': 'Marketing', 'kq': [
        _k('Khách mới', 'khach_moi', 'khách', 'len', [
            _v('Lên 5 mẫu quảng cáo mới trong tuần', 'Marketing', '5 mẫu đã chạy, mỗi mẫu ghi rõ đánh vào nỗi lo nào của khách', 'Chữ và video phải nói cùng một ý. Mỗi mẫu chỉ thử một điều mới để biết điều gì làm nên khác biệt.', ('Xem 3 mẫu đang tốt nhất', 'Chọn 5 nỗi lo của khách', 'Viết chữ, chọn video cho từng mẫu', 'Xin duyệt nội dung', 'Lên camp, ghi mã vào bảng'),
               (('Viết 5 bài quảng cáo', 'Content'), ('Dựng 5 video dưới 30 giây', 'Media'), ('Lên camp và theo dõi 3 ngày', 'Marketing')), 6, True)]),
        _k('Doanh số', 'doanh_so', 'triệu', 'len', [
            _v('Tắt hoặc giảm tiền camp đang lỗ', 'Marketing', 'Không còn camp nào lỗ 3 ngày liền mà vẫn chạy', 'Xem số sau hoàn. Hôm nay chưa hết ngày nên không kết luận theo số hôm nay.', ('Mở màn Tăng, tắt, lên camp', 'Lọc camp lỗ 3 ngày', 'Tắt hoặc giảm, ghi lý do', 'Chuyển tiền sang camp đang lãi'), (), 1, True)]),
        _k('Tin nhắn được trả lời trong 5 phút', '', '%', 'len', [
            _v('Chia ca trực tin nhắn', 'Trưởng nhóm', 'Lịch trực cả tuần, giờ nào cũng có người', '', ('Xem giờ khách nhắn nhiều nhất', 'Xếp ca, có người thay khi nghỉ', 'Gửi lịch vào nhóm chat'), (), 2)])]},
    {'khoa': 'doi-ngu', 'ten': 'Đội ngũ vào nếp, việc không rơi', 'vi_sao': 'Ai cũng biết hôm nay làm gì, làm tới đâu là xong.', 'ai': 'Quản lý, Nhân sự', 'kq': [
        _k('Việc được giao xong đúng hạn', '', '%', 'len', [
            _v('Họp đầu tuần 20 phút, mỗi người chọn 3 việc ưu tiên', 'Trưởng nhóm', 'Ai trong nhóm cũng có 1 tới 3 việc ưu tiên trên CRM', 'Nhìn mục tiêu quý trước rồi mới chọn việc. Việc nào không giúp mục tiêu nào thì cân nhắc có cần làm không.', ('Xem kết quả nào đang chậm nhịp', 'Mỗi người nêu 3 việc quan trọng nhất', 'Ghi lên CRM ngay trong buổi họp', 'Hỏi ai đang vướng gì'), (), 1, True)]),
        _k('Nhân viên mới tự làm được việc sau 30 ngày', '', '%', 'len', [
            _v('Kèm nhân viên mới tuần đầu', 'Trưởng nhóm', 'Bạn mới tự chăm được 10 khách, đúng quy trình', '', ('Tạo tài khoản, gắn đúng dự án, đúng quản lý', 'Đọc bài hướng dẫn Một ngày với CRM', 'Nghe 5 cuộc gọi của người làm tốt', 'Gọi thử có người kèm', 'Tự gọi 10 khách'),
               (('Chuẩn bị tài khoản, máy, chỗ ngồi', 'Nhân sự'), ('Kèm gọi 2 buổi', 'Sale giỏi nhất nhóm')), 7)]),
        _k('Bảng công chốt trước ngày 3', '', '%', 'len', [
            _v('Chốt bảng công tháng trước', 'Nhân sự', 'Mọi ngày thiếu công đều có lý do, bảng công đã khóa', '', ('Lọc ngày thiếu giờ vào, giờ ra', 'Nhắn từng người bổ sung đơn', 'Quản lý duyệt đơn', 'Khóa bảng công'), (), 3)])]},
]
NHIP = [('Đầu quý', 'Giám đốc chọn 1 tới 3 mục tiêu cho công ty, trưởng phòng đề xuất cho phòng mình. Mỗi mục tiêu 2 tới 4 kết quả đo bằng số'), ('Thứ Hai', 'Mỗi người chọn tối đa 3 việc ưu tiên, việc nào cũng giúp một kết quả'), ('Hằng ngày', 'Tích bước đã xong, vướng thì viết ngay trong phiếu'), ('Thứ Sáu', 'Báo xong, quản lý duyệt, nhập số mới cho kết quả nhập tay')]


@route('GET', '/tt/api/viec/mau')
def mau(x):
    return {'ds': MAU, 'nhip': NHIP}
