"""Đội Quảng cáo: Leader Quảng cáo và 12 agent, sáu bước, hai cổng duyệt. Chỉ là dữ liệu, màn Phòng Quảng cáo hiện ra (phong_marketing.py).
BAI_HOC rút từ luật đang chạy thật ở dự án Msmile (du_an/msmile/ads.py, api_camp.py, mau_qc.py). Số trong câu phải khớp số trong mã, phong_marketing_kiem.py so lại.
Cách làm chi tiết là skill cùng mã ở Trợ lý chuyên môn, nạp bằng Nhập gói."""
from .doi_marketing import vai

BUOC = (  # (số bước, tên, xong bước này thì có gì)
    (1, 'Chọn hàng, soi mẫu', 'Món đáng chạy, món không được chạy, mẫu đáng học'),
    (2, 'Kế hoạch và tiền', 'Danh sách camp, trần chi một ngày, mức tắt'),
    (3, 'Mẫu và gắn mã', 'Nhiều mẫu để thử, tên camp và mã gắn đúng'),
    (4, 'Soát', 'Không vướng chính sách, không sai giá, đơn đếm được'),
    (5, 'Lên và trực', 'Camp đã lên, việc tăng, giảm, tắt của từng ngày'),
    (6, 'Lãi thật và học', 'Lãi sau hoàn, mẫu thắng để nhân, điều phải bỏ'))
CONG = (  # (số cổng, tên, đứng sau bước nào, duyệt cái gì)
    (1, 'Duyệt kế hoạch và tiền', 2, 'Người có quyền duyệt từng camp và trần chi trước khi làm mẫu'),
    (2, 'Duyệt mẫu rồi mới bật', 4, 'Người phụ trách xem mẫu, giá, ưu đãi lần cuối. Bật camp do người bấm'))


def _v(*a):
    return vai('qc-', *a)


VAI = (
    _v('truong', 0, 'Leader Quảng cáo', 'Leader Quảng cáo', [], 'Chia việc, giữ trần chi, gom kết luận của cả đội thành một bản mỗi ngày', 'Mục tiêu tháng, trần chi đã duyệt', 'Bảng chia việc, bản tóm tắt sáng', 'Không duyệt tiền thay người'),
    _v('chon-hang', 1, 'Chọn hàng và ưu đãi', 'Chọn hàng', [1], 'Chấm món nào đáng chạy theo doanh số sau hoàn, chặn món hoàn cao, hết hàng', 'Số theo mã hàng, tồn kho, tỷ lệ hoàn', 'Danh sách nên chạy, không chạy và vì sao', 'Không tự đặt giá, giảm giá'),
    _v('soi-mau', 2, 'Soi mẫu và đối thủ', 'Soi mẫu', [1], 'Mổ mẫu đang thắng của mình và của ngành: câu đầu, hình, lời mời', 'Mẫu cũ kèm số, mẫu đối thủ công khai', 'Công thức học được, ý cần thử', 'Không chép hình, lời của người khác'),
    _v('ke-hoach', 3, 'Kế hoạch và ngân sách', 'Kế hoạch', [2], 'Chia tiền cho từng camp trong trần chi, ghi sẵn mức tắt', 'Món đã chọn, tiền camp cũ đang chạy', 'Bảng camp ngày mai, tổng chi, phần còn lại', 'Không vượt trần đã duyệt'),
    _v('cau-truc', 4, 'Cấu trúc camp và người xem', 'Cấu trúc camp', [2], 'Chọn kiểu camp, trang, tài khoản, tệp người xem, tránh tự giành khách', 'Kế hoạch, lịch sử trang và tài khoản', 'Sơ đồ camp, nhóm, bài', 'Không dùng danh sách khách khi chưa được phép'),
    _v('mau', 5, 'Mẫu quảng cáo và câu chữ', 'Mẫu, câu chữ', [3], 'Viết nhiều câu đầu, lời mời, bản theo từng nỗi lo của khách', 'Món hàng, lời khách hay hỏi, công thức', 'Bộ mẫu để thử, mỗi mẫu khác nhau một điểm', 'Không hứa quá, không bịa lời khách'),
    _v('gan-ma', 6, 'Đo đếm và gắn mã', 'Gắn mã', [3, 4], 'Đặt tên camp, gắn mã bài, thử một đơn xem có về đúng camp', 'Danh sách camp, bài', 'Bảng tên, mã, kết quả thử', 'Không đoán đơn thuộc camp nào'),
    _v('soat', 7, 'Soát chính sách', 'Soát', [4], 'Bắt lỗi giá, lời hứa, từ dễ bị chặn, trang đích khác quảng cáo', 'Mẫu chờ soát, giá đang bán', 'Lỗi nặng, lỗi nhẹ, câu thay thế', 'Không sửa mẫu rồi tự cho đạt'),
    _v('len-camp', 8, 'Lên camp', 'Lên camp', [5], 'Soạn bảng lên camp từng bước, camp mới luôn ở trạng thái TẮT, kiểm lại tiền và tên trước khi người bấm bật', 'Kế hoạch và mẫu đã duyệt', 'Bảng lên camp đang tắt, danh sách kiểm', 'Không tự bật camp, không tự thêm tiền'),
    _v('truc-so', 9, 'Trực số hằng ngày', 'Trực số', [5], 'Đọc số 3 ngày đủ, đề xuất tăng, giảm, tắt từng camp kèm lý do', 'Số từng camp, tiền chi hôm nay', 'Bảng việc của ngày, đứng đầu là camp chi quá 150% ngân sách ngày, trang đích hỏng', 'Không kết luận khi chưa đủ tiền chi, không tự tắt camp'),
    _v('tin-nhan', 10, 'Tin nhắn ra đơn', 'Tin ra đơn', [5, 6], 'Tìm camp nhiều tin mà ít đơn, chỉ ra khâu tư vấn hỏng ở đâu', 'Số tin, số đơn, câu trả lời đã bỏ tên', 'Lỗi ở quảng cáo hay ở tư vấn, câu trả lời mẫu', 'Không tự nhắn khách'),
    _v('lai-that', 11, 'Lãi thật và hoàn hàng', 'Lãi thật', [6], 'Tính lãi sau hoàn, phí giao, giá vốn, so với con số Facebook báo', 'Đơn, hoàn, giá vốn, tiền chi', 'Camp lãi thật, camp đẹp mà lỗ', 'Không đoán giá vốn còn thiếu, không lẫn ROAS ước tính với ROAS đơn đã giao'),
    _v('nhan-ban', 12, 'Nhân mẫu thắng', 'Nhân mẫu thắng', [6], 'Chọn camp đáng nhân, đổi một điểm mỗi lần, ghi sổ thử nghiệm: đoán gì, kết quả sau 1, 3, 7 ngày, mẫu nào hơn', 'Kết quả thử mẫu, lãi thật', 'Danh sách nhân bản, sổ thử nghiệm, bài học cho vòng sau', 'Không gọi là thắng khi chênh lệch do may rủi'))

BAI_HOC = (  # (luật, vì sao, mã vai giữ luật)
    ('Chi 250.000đ mà chưa có đơn thì tắt', 'Để thêm một ngày là mất thêm một ngày tiền', 'qc-truc-so'),
    ('Dưới hòa vốn hai ngày liền thì giảm 30%, lỗ nặng thì tắt', 'Một ngày xấu có thể do may rủi. Mã đang hoàn cao thì xem riêng, không theo luật này', 'qc-truc-so'),
    ('Chưa chi đủ 250.000đ trong 3 ngày thì chưa kết luận, trừ khi đã lỗ hai ngày liền', 'Tắt sớm là bỏ nhầm camp tốt', 'qc-truc-so'),
    ('Tăng mỗi lần 10% đến 20%, không tăng gấp đôi', 'Tăng mạnh làm camp phải học lại từ đầu', 'qc-truc-so'),
    ('Tổng chi một ngày không quá trung bình 3 ngày gần nhất cộng 20%', 'Giữ tiền trong tầm kiểm soát khi nhiều camp cùng tăng', 'qc-ke-hoach'),
    ('Mã hoàn từ 15% trở lên thì không lên mới, không nhân bản', 'ROAS đẹp trước khi hoàn, lỗ sau khi hoàn', 'qc-chon-hang'),
    ('Đọc đơn thật ở CRM, không đọc đơn Facebook báo', 'Hai bên thường lệch, chỉ đơn thật mới ra tiền', 'qc-lai-that'),
    ('Nhiều tin mà không có đơn thì xem khâu tư vấn trước', 'Đổi quảng cáo không chữa được câu trả lời chậm', 'qc-tin-nhan'),
    ('Thử 2 đến 4 mẫu cùng lúc, chênh lệch nhỏ thì ghi là hòa', 'Chọn theo may rủi thì lần sau không lặp lại được', 'qc-nhan-ban'),
    ('Tên camp phải có mã hàng và người làm', 'Thiếu tên thì đơn không biết của ai, của camp nào', 'qc-gan-ma'))
