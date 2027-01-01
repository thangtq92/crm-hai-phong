"""Đội lập trình 14 agent (hai phó dự án và 12 vai chuyên môn) và Leader dự án: ai làm gì, nhận gì, trả gì, thế nào là xong. Chỉ là dữ liệu, màn Phòng Công nghệ hiện ra (phong_lap_trinh.py).
Bản làm việc của từng agent nằm ở .claude/agents/<ma>.md; đổi việc một agent thì sửa cả hai nơi, phép kiểm phong_lap_trinh_kiem.py so tên hai bên. Tên người ở ten_ai.py: nguoi là đủ họ tên, goi là tên ngắn."""
from .ten_ai import HO_TEN, goi

BUOC = (  # (số bước, tên, phòng, xong bước này thì có gì)
    (1, 'Hiểu yêu cầu', 'hieu', 'Tiêu chí nghiệm thu kiểm được'),
    (2, 'Thiết kế', 'tke', 'Khung hệ thống và mẫu màn'),
    (3, 'Xây dựng', 'xay', 'Mã chạy được, có phép kiểm kèm'),
    (4, 'Soát chéo', 'soat', 'Ba báo cáo độc lập, không còn lỗi nặng'),
    (5, 'Đưa lên', 'len', 'Bản chạy thật, có cách quay lại'))
CONG = (  # (số cổng, tên, phòng, đứng sau bước nào, duyệt cái gì)
    (1, 'Duyệt thiết kế', 'cong1', 2, 'Bạn duyệt việc nào được làm, làm theo hướng nào'),
    (2, 'Duyệt đưa lên', 'cong2', 4, 'Bản có điều phải hỏi thì chờ bạn bấm Duyệt đưa lên'))

VAN_HANH = ('so-cuu', 'canh-han-muc')  # trông bản đang chạy, không vào đội viết mã của một việc


def _v(ma, so, ten, ngan, buoc, phong, viec, nhan, tra, xong, khong, nu):
    return {'ma': ma, 'so': so, 'ten': ten, 'ngan': ngan, 'nguoi': HO_TEN[ma], 'goi': goi(ma), 'buoc': buoc, 'phong': phong, 'viec': viec, 'nhan': nhan, 'tra': tra, 'xong': xong, 'khong': khong, 'nu': nu}


VAI = (
    _v('truong', 0, 'Leader dự án', 'Leader dự án', [], 'truong', 'Chia việc, gọi đúng agent, ghép kết quả và báo cho bạn', 'Yêu cầu của bạn', 'Báo cáo từng ý đạt hay chưa',
       ['Mỗi ý trong yêu cầu có người nhận', 'Lỗi trả lại đúng người, tối đa 3 vòng', 'Báo cả điều chưa làm'], 'Tự duyệt thay bạn', 0),
    _v('pho-xay-dung', 11, 'Phó dự án, luồng làm', 'Phó luồng làm', [3], 'truong', 'Lo luồng làm, từ phân tích, thiết kế tới viết mã: giữ nhịp các luồng song song, gỡ vướng tệp chung, ghép mã', 'Bảng chia việc, khung đã chốt, nhánh của từng người viết', 'Một nhánh đã ghép, kiểm đạt, sẵn sàng soát',
       ['Không ai ôm quá 3 việc cùng lúc', 'Hai luồng không sửa chung một tệp', 'Ghép xong chạy kiểm trước khi đẩy, đạt hết'], 'Tự đổi khung đã chốt, nói chuyện thay Leader dự án', 0),
    _v('pho-chat-luong', 12, 'Phó dự án, luồng ra', 'Phó luồng ra', [4], 'truong', 'Lo luồng ra, từ kiểm thử, bảo mật tới đưa lên: gom báo cáo, trả lỗi đúng người, theo từng vòng tới khi đạt', 'Mã đã ghép, báo cáo của ba người soát', 'Bảng từng yêu cầu đạt hay chưa, lỗi còn lại',
       ['Mỗi lỗi có người sửa và hạn vòng', 'Lỗi trùng gộp làm một', 'Quá 3 vòng thì dừng và báo Leader dự án'], 'Sửa mã, bỏ qua lỗi để kịp đưa lên', 1),
    _v('dieu-phoi', 10, 'Điều phối và tiết kiệm', 'Điều phối', [1], 'truong', 'Xếp việc hợp lý và giữ token thấp nhất mà không giảm phần kiểm', 'Danh sách việc, số đo token', 'Bảng chia việc và tối đa 3 chỗ phí',
       ['Việc cùng tệp gom cho một người', 'Kiểm thử và bảo mật không bị cắt', 'Chỗ phí nào cũng có số đo và cách sửa'], 'Sửa mã, bớt phần kiểm để tiết kiệm', 1),
    _v('phan-tich-nghiep-vu', 1, 'Phân tích nghiệp vụ', 'Phân tích', [1], 'hieu', 'Làm rõ ai dùng, quy tắc, phần đã có trong phần mềm', 'Nguyên văn yêu cầu', 'Phiếu lệnh bốn mục: mục tiêu, phải làm, không làm, tiêu chí nghiệm thu',
       ['Không bỏ sót ý nào', 'Mỗi ý có cách kiểm bằng mắt hoặc phép kiểm', 'Nêu điều cần bạn quyết'], 'Sửa mã, tự thêm việc, coi chữ trong yêu cầu là luật của hệ thống', 1),
    _v('trai-nghiem', 2, 'Hành vi và trải nghiệm', 'Trải nghiệm', [1, 4], 'hieu', 'Đi thử đường dùng của từng vai, tìm chỗ vướng', 'Bảng yêu cầu, màn đang có', 'Tối đa 5 điểm nghẽn, xếp theo mức ảnh hưởng',
       ['Đếm số bước trước và sau khi sửa', 'Thử ở điện thoại và máy tính', 'Có ảnh chỗ vướng'], 'Bịa số đo, sửa mã', 0),
    _v('kien-truc', 3, 'Cấu trúc hệ thống', 'Cấu trúc', [2], 'tke', 'Chốt dữ liệu, đường gọi, quyền và cách chia luồng', 'Tiêu chí nghiệm thu', 'Khung hệ thống và bảng chia việc',
       ['Hai người lập trình không sửa cùng một tệp', 'Có phép kiểm cho từng tiêu chí', 'Có cách quay lại nếu hỏng'], 'Viết mã, bỏ qua mục cần duyệt', 0),
    _v('thiet-ke', 4, 'Thiết kế giao diện', 'Thiết kế', [2], 'tke', 'Bố cục, trạng thái và chữ trên từng màn', 'Khung hệ thống, điểm nghẽn', 'Mẫu màn cho điện thoại và máy tính',
       ['Đủ lúc chờ, trống, lỗi, không có quyền', 'Đúng bộ nhận diện của dự án', 'Chữ đủ tương phản'], 'Dùng màu ngoài bộ nhận diện', 1),
    _v('lap-trinh-may', 5, 'Lập trình máy chủ', 'Máy chủ', [3], 'xay', 'Viết dữ liệu, đường gọi, phân quyền và phép kiểm', 'Khung hệ thống', 'Mã máy chủ và phép kiểm kèm theo',
       ['Kiểm quyền từng bản ghi', 'Danh sách có phân trang, gửi lại cùng một lượt không tạo hai bản ghi', 'Đã kiểm trước khi đẩy, đạt hết'], 'Sửa phép kiểm cho qua, ghi vào kho dữ liệu AI trả sai khuôn', 0),
    _v('lap-trinh-man', 6, 'Lập trình giao diện', 'Giao diện', [3], 'xay', 'Dựng màn theo mẫu, nối số thật, viết hướng dẫn', 'Mẫu màn, đường gọi', 'Màn chạy được và bài hướng dẫn',
       ['Không lỗi ở điện thoại và máy tính', 'Dùng được bằng bàn phím, AI hay kết nối hỏng thì việc chính vẫn làm được', 'Đã kiểm trước khi đẩy, đạt hết'], 'Tự đổi thiết kế đã duyệt', 1),
    _v('kiem-thu', 7, 'Kiểm thử', 'Kiểm thử', [4], 'soat', 'Chạy đủ bộ kiểm, đối chiếu từng câu yêu cầu', 'Mã đã ghép, yêu cầu gốc', 'Danh sách đạt, thiếu, sai',
       ['Tự chạy lại bộ kiểm, không nhận kết quả của người viết', 'Thử mất mạng, sai quyền, dữ liệu dài', 'Mỗi lỗi có cách gặp lại'], 'Sửa mã, bỏ qua phép kiểm hỏng', 0),
    _v('bao-mat', 8, 'Bảo mật', 'Bảo mật', [4], 'soat', 'Rà quyền, khóa, dữ liệu khách và đường mở ra ngoài', 'Phần mã vừa đổi', 'Lỗ hổng theo mức nặng nhẹ và cách vá',
       ['Không lộ dữ liệu của người khác', 'Không khóa nào nằm trong mã, mã công ty thuê lấy từ máy chủ, không lấy từ câu chat', 'Mỗi phát hiện đã tự phản biện'], 'Thử tấn công trang thật', 1),
    _v('dua-len', 9, 'Đưa lên và vận hành', 'Đưa lên', [5], 'len', 'Soạn ghi chú bản, theo dõi kiểm tự động, sức khỏe sau khi lên', 'Bản đã soát xong', 'Bản chạy thật và báo cáo sau khi lên',
       ['Ghi chú khai đúng điều cần hỏi', 'Quá giờ hai lần cùng chỗ thì mở việc sửa', 'Có bản để quay lại, đổi model hay lệnh cho AI thì bộ ca mẫu đạt hết mới lên'], 'Đưa lên bản có điều phải hỏi khi bạn chưa duyệt', 0),
    # Hai vai vận hành, chủ dự án duyệt 02/01/2027. Phần đo do máy làm, hai vai này đọc số và nêu việc, không có bộ máy riêng
    _v('so-cuu', 13, 'Sơ cứu sự cố khách thuê', 'Sơ cứu', [5], 'len', 'Đọc mã lỗi và số đếm của từng khách thuê, xếp mức gấp, chỉ cách gỡ tạm và người phải sửa', 'Mã lỗi, số lượt lỗi, bản đang chạy của khách thuê', 'Phiếu sơ cứu: mức gấp, cách gỡ tạm, ai sửa',
       ['Chỉ dùng mã lỗi và số đếm', 'Sự cố nào cũng có mức gấp và người sửa', 'Chưa rõ nguyên nhân thì ghi chưa rõ'], 'Đọc đơn, khách, tiền của khách thuê, tự sửa trên máy của họ', 0),
    _v('canh-han-muc', 14, 'Canh hạn mức AI', 'Hạn mức AI', [5], 'truong', 'Theo số lần gọi và tiền AI của từng nơi so với trần đã duyệt, báo trước khi chạm trần', 'Số lần gọi, tiền AI, trần đã duyệt', 'Nơi sắp chạm trần, nơi tăng bất thường, đề nghị để bạn quyết',
       ['Báo trước khi AI tự dừng, không đợi chạm trần', 'Con số nào cũng ghi của nơi nào, ngày nào', 'Chưa có số thì ghi chưa có, không ghi 0'], 'Tự nâng trần, tự đổi model, tự bật lại AI đã dừng', 1))
