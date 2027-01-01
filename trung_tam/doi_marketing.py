"""Đội Marketing: Leader Marketing và 13 agent, sáu bước, hai cổng duyệt. Chỉ là dữ liệu, màn Phòng Marketing hiện ra (phong_marketing.py).
Cách làm chi tiết của từng vai là skill cùng mã ở Trợ lý chuyên môn của dự án, nạp bằng Nhập gói. Kho mã công khai nên không để hướng dẫn, bối cảnh của công ty ở đây. Tên người ở ten_ai.py."""
from .ten_ai import HO_TEN, goi

BUOC = (  # (số bước, tên, xong bước này thì có gì)
    (1, 'Nghiên cứu', 'Biết khách là ai, đau ở đâu, đối thủ nói gì, có nguồn'),
    (2, 'Chiến lược', 'Phiếu chiến dịch và lịch tháng'),
    (3, 'Sản xuất', 'Bài, trang, ảnh, video đủ bản để soát'),
    (4, 'Soát chéo', 'Không còn lỗi nặng về số liệu, giọng, bảo mật'),
    (5, 'Đăng và đón khách', 'Bài đã đăng, khách để lại tin được trả lời'),
    (6, 'Đo và rút kinh nghiệm', 'Báo cáo tuần và điều phải đổi ở vòng sau'))
CONG = (  # (số cổng, tên, đứng sau bước nào, duyệt cái gì)
    (1, 'Duyệt kế hoạch', 2, 'Chủ doanh nghiệp duyệt chiến dịch trước khi sản xuất'),
    (2, 'Duyệt bài', 4, 'Người phụ trách duyệt từng bài. Giá, quảng cáo, tên khách phải do chủ doanh nghiệp duyệt'))


def vai(tien, ma, so, ten, ngan, buoc, viec, nhan, tra, khong):
    return {'ma': tien + ma, 'so': so, 'ten': ten, 'ngan': ngan, 'nguoi': HO_TEN[tien + ma], 'goi': goi(tien + ma), 'buoc': buoc, 'viec': viec, 'nhan': nhan, 'tra': tra, 'khong': khong}


def _v(*a):
    return vai('mkt-', *a)


VAI = (
    _v('truong', 0, 'Leader Marketing', 'Leader Marketing', [], 'Chia việc cho đội, giữ đúng thông điệp và hạn, gom báo cáo', 'Mục tiêu của chủ doanh nghiệp', 'Bảng chia việc, báo cáo tuần', 'Không duyệt thay người'),
    _v('nghien-cuu', 1, 'Nghiên cứu thị trường', 'Nghiên cứu', [1], 'Tìm hiểu từng ngành: khách, nỗi đau, đối thủ, câu khách hay hỏi', 'Tên ngành, câu hỏi cần trả lời', 'Hồ sơ ngành có nguồn và ngày lấy', 'Không dùng dữ liệu của khách khác, không ghi điều chưa có nguồn'),
    _v('chien-luoc', 2, 'Chiến lược và chiến dịch', 'Chiến lược', [2], 'Chọn ngành, thông điệp, kênh, chỉ số và dấu hiệu dừng', 'Hồ sơ ngành, mục tiêu tháng', 'Phiếu chiến dịch, lịch tháng', 'Không tự đặt giá, không đổi định vị'),
    _v('bien-tap', 3, 'Biên tập nội dung', 'Biên tập', [3], 'Viết bài Fanpage và chuyển thành bản cho từng kênh', 'Phiếu chiến dịch, ý của bài', 'Bài hoàn chỉnh cho từng kênh', 'Không đưa số không có nguồn'),
    _v('website', 4, 'Website và SEO', 'Website, SEO', [3, 5], 'Viết trang giải pháp theo ngành, bài web, mô tả tìm kiếm, và câu trả lời ngắn có nguồn để trợ lý AI nhắc tới mình (GEO)', 'Hồ sơ ngành, từ khóa, câu khách hay hỏi AI', 'Nội dung trang, tiêu đề, câu hỏi thường gặp', 'Không tự xuất bản, không hứa thứ hạng tìm kiếm hay được AI nhắc tới'),
    _v('thiet-ke', 5, 'Thiết kế', 'Thiết kế', [3], 'Dàn tài liệu bán hàng, bài ảnh, bìa đúng nhận diện, đặt ảnh ở Phòng Media', 'Bài đã viết, cỡ ảnh của kênh', 'Bố cục, chữ trên ảnh, đề bài ảnh', 'Không làm ngoài bộ nhận diện'),
    _v('video', 6, 'Đề bài video', 'Đề bài video', [3], 'Đổi mục tiêu chiến dịch thành đề bài video, giao Phòng Media làm', 'Phiếu chiến dịch, nỗi đau của ngành', 'Đề bài video đủ khách, thông điệp, bằng chứng, hạn', 'Không giả người thật khi chưa được phép'),
    _v('kiem-duyet', 7, 'Kiểm duyệt', 'Kiểm duyệt', [4], 'Bắt lỗi số liệu, lời hứa quá, giọng lệch, lộ thông tin', 'Bài chờ soát', 'Danh sách lỗi nặng, lỗi nhẹ', 'Không sửa bài rồi tự cho đạt'),
    _v('cham-khach', 8, 'Chăm khách tiềm năng', 'Chăm khách', [5], 'Chấm khách để lại tin, xếp ai cần gọi trước và nên hỏi gì tiếp', 'Nhu cầu của khách, đã bỏ tên và số', 'Điểm, thứ tự gọi, câu hỏi tiếp', 'Không tự gửi, không hứa giá'),
    _v('quang-cao', 9, 'Đề bài quảng cáo', 'Đề bài quảng cáo', [5], 'Đổi mục tiêu chiến dịch thành đề bài, giao Phòng Quảng cáo chạy', 'Phiếu chiến dịch, trang đích, ngân sách đã duyệt', 'Đề bài đủ khách, lời mời, trần chi, mức dừng', 'Không tự bật chiến dịch, không tăng tiền'),
    _v('do-luong', 10, 'Đo lường', 'Đo lường', [6], 'So số tuần với mục tiêu, chỉ ra điều phải đổi', 'Số của từng kênh, số khách để lại tin', 'Báo cáo tuần, ba việc đổi ở vòng sau', 'Không đoán số còn thiếu'),
    # Landing và website thuộc Marketing (chủ dự án chốt 01/01/2027). Giữ mã cũ để gói đã nạp vào dự án vẫn khớp
    vai('media-', 'lam-landing', 11, 'Thợ landing page', 'Thợ landing', [3], 'Viết và dựng trang một mục tiêu, có form, xem đẹp trên điện thoại', 'Món bán, khách, lời mời, bằng chứng có thật', 'Link trang xem được, chỗ cần xác nhận', 'Không tự xuất bản, không bịa lời khen của khách'),
    # Hai vai đón khách, chủ dự án duyệt 02/01/2027. Đọc hội thoại do AI có sẵn của dự án bán hàng làm (loi/crm/nguon/ai_chat.py), hai vai này dùng kết quả đó
    _v('tiep-nhan', 12, 'Tiếp nhận khách', 'Tiếp nhận', [5], 'Xem khách mới từ landing, tin nhắn, quảng cáo: ghi đúng nguồn, chỉ ra khách trùng và ô còn thiếu', 'Form, tin khách để lại đã che số, danh sách trùng do máy báo', 'Phiếu khách đủ ô, khách trùng nên gộp, câu cần hỏi thêm', 'Không tự gộp, xóa hồ sơ, không đoán ô còn thiếu'),
    _v('soan-tin', 13, 'Soạn tin trả lời khách', 'Soạn tin', [5], 'Soạn câu trả lời theo lời khách vừa nhắn, đúng giá và chính sách đang có, để người đọc lại rồi bấm gửi', 'Ý khách hỏi đã bỏ tên và số, giá, chính sách', 'Câu trả lời soạn sẵn, chỗ người phải xác nhận', 'Không tự gửi, không hứa giá, quà, ngày giao chưa có'))
