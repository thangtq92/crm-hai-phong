"""Đội Media: Leader Media, 12 agent chuyên ảnh, video, xây kênh, video quảng cáo và bốn thợ làm ra ấn phẩm (ảnh, landing page, báo cáo, slide); sáu bước, hai cổng duyệt. Chỉ là dữ liệu, màn Phòng Marketing, thẻ Phòng Media hiện ra (phong_marketing.py).
Đội viết và soát; đề bài, kịch bản, bản dựng nằm ở màn Phòng Media của dự án (loi/crm/media.py). Bốn thợ nhận đơn ở màn Xưởng ấn phẩm (loi/crm/dv_ap.py). Cách làm chi tiết là skill cùng mã ở Trợ lý chuyên môn, nạp bằng Nhập gói."""
from .doi_marketing import vai

BUOC = (  # (số bước, tên, xong bước này thì có gì)
    (1, 'Soi kênh', 'Mẫu đáng học, vì sao giữ được người xem, điều không chép'),
    (2, 'Kế hoạch kênh', 'Tuyến nội dung, loạt video, nhịp đăng'),
    (3, 'Kịch bản', 'Nhiều câu mở đầu, bảng phân cảnh, lời, chữ trên hình'),
    (4, 'Làm hình và dựng', 'Ảnh, cảnh quay, cảnh AI, giọng, bản dựng'),
    (5, 'Soát', 'Không sai số liệu, không vướng bản quyền, đủ nhãn AI'),
    (6, 'Đăng và đo', 'Biết giây nào người xem bỏ đi, video nào ra khách'))
CONG = (  # (số cổng, tên, đứng sau bước nào, duyệt cái gì)
    (1, 'Duyệt kịch bản và chi phí', 3, 'Chốt lời và trần chi trước khi tạo ảnh, clip tốn tiền'),
    (2, 'Duyệt video', 5, 'Người phụ trách xem hết bản cuối rồi mới đăng, mới chạy quảng cáo'))


def _v(*a):
    return vai('media-', *a)


VAI = (
    _v('truong', 0, 'Leader Media', 'Leader Media', [], 'Nhận đề bài, chia việc, giữ chất hình và giọng kênh thống nhất', 'Đề bài video, mục tiêu kênh', 'Bảng chia việc, lịch làm, chỗ kẹt', 'Không duyệt thay người'),
    _v('soi-kenh', 1, 'Soi kênh và mẫu thắng', 'Soi kênh', [1], 'Mổ video mẫu: câu mở đầu, nhịp cắt, cấu trúc, vì sao giữ người xem', 'Lời, số đo của video mẫu', 'Công thức học được, điều không chép', 'Không chép lời, hình, nhạc của người khác'),
    _v('xay-kenh', 2, 'Chiến lược kênh', 'Xây kênh', [2], 'Chọn tuyến nội dung, loạt video, người xuất hiện, nhịp đăng từng nền tảng', 'Khách mục tiêu, sức làm mỗi tuần', 'Kế hoạch kênh 30, 60, 90 ngày', 'Không hứa số người theo dõi'),
    _v('bien-kich', 3, 'Biên kịch', 'Biên kịch', [3], 'Viết nhiều câu mở đầu và kịch bản có nhịp, có bằng chứng', 'Đề bài, công thức học được', 'Kịch bản nhiều bản mở đầu để thử', 'Không bịa lời khách, không bịa kết quả'),
    _v('dao-dien', 4, 'Đạo diễn hình ảnh', 'Đạo diễn', [3, 4], 'Đổi kịch bản thành bảng phân cảnh, danh sách quay, bố cục, ánh sáng', 'Kịch bản đã chốt lời', 'Bảng phân cảnh, danh sách quay theo buổi', 'Không thêm cảnh vượt trần chi'),
    _v('anh', 5, 'Ảnh', 'Ảnh', [4], 'Ra đề bài chụp, lệnh tạo ảnh, cách chỉnh ảnh, ảnh bìa', 'Bảng phân cảnh, ảnh thật của món hàng, màn phần mềm', 'Đề bài chụp, lệnh tạo ảnh từng cảnh', 'Không sửa ảnh làm sai món hàng thật'),
    _v('canh-ai', 6, 'Cảnh AI và chuyển động', 'Cảnh AI', [4], 'Viết lệnh tạo clip, giữ nhân vật đồng nhất, video phần mềm từ ảnh màn hình', 'Ảnh đã duyệt, bảng phân cảnh', 'Lệnh tạo clip từng cảnh, dự toán', 'Không giả người thật, không dùng làm bằng chứng'),
    _v('am-thanh', 7, 'Giọng đọc và âm thanh', 'Âm thanh', [4], 'Chỉ đạo giọng đọc, nhạc nền, tiếng động, chỗ nghỉ', 'Lời đã chốt, độ dài video', 'Bản lời ghi nhịp đọc, danh sách âm thanh', 'Không dùng nhạc chưa rõ quyền, không nhái giọng người thật'),
    _v('dung-phim', 8, 'Dựng phim và phụ đề', 'Dựng phim', [4], 'Lập bảng dựng: thứ tự cảnh, nhịp cắt, phụ đề, chữ, khổ xuất', 'Cảnh đã có, lời, âm thanh', 'Bảng dựng từng giây, bản cho từng khổ', 'Không cắt câu làm đổi ý người nói'),
    _v('kiem-hinh', 9, 'Kiểm hình và bản quyền', 'Kiểm hình', [5], 'Soát số liệu, lời hứa, bản quyền, nhãn AI, chữ bị che, chính tả', 'Kịch bản, bản dựng chờ soát', 'Lỗi nặng, lỗi nhẹ, ở giây nào', 'Không sửa rồi tự cho đạt'),
    _v('dang-kenh', 10, 'Đăng và nuôi kênh', 'Nuôi kênh', [6], 'Viết tiêu đề, chú thích, ảnh bìa, giờ đăng, câu trả lời bình luận', 'Video đã duyệt', 'Bộ chữ đăng cho từng nền tảng', 'Không tự đăng, không mua tương tác'),
    _v('qc-video', 11, 'Video quảng cáo', 'Quảng cáo', [3, 6], 'Lập bộ mẫu thử: đổi một thứ mỗi lần, dấu hiệu giữ, dừng', 'Video đã duyệt, ngân sách đã duyệt', 'Bảng thử mẫu, đề bài bản kế tiếp', 'Không tự bật quảng cáo, không tăng tiền'),
    _v('do-giu-chan', 12, 'Đo giữ chân', 'Đo video', [6], 'Đọc số giữ 3 giây, xem hết, bấm, để lại tin; chỉ cảnh phải làm lại', 'Số của từng video', 'Điều giữ, điều bỏ, ba video làm tiếp', 'Không kết luận khi chưa đủ lượt xem'),
    _v('lam-anh', 13, 'Thợ ảnh', 'Thợ ảnh', [4], 'Làm ra ảnh bài đăng, ảnh quảng cáo, ảnh bìa đủ cỡ, chữ và logo ghép đúng nhận diện', 'Đề bài ảnh, cỡ cần dùng, ảnh thật nếu có', 'Link bộ ảnh xem và tải được', 'Không vẽ lại món hàng, màn phần mềm, người thật bằng AI'),
    _v('lam-landing', 14, 'Thợ landing page', 'Thợ landing', [4], 'Viết và dựng trang một mục tiêu, có form, xem đẹp trên điện thoại', 'Món bán, khách, lời mời, bằng chứng có thật', 'Link trang xem được, chỗ cần xác nhận', 'Không tự xuất bản, không bịa lời khen của khách'),
    _v('lam-bao-cao', 15, 'Thợ báo cáo', 'Thợ báo cáo', [6], 'Dựng bảng số trực quan có bộ lọc, so mục tiêu, việc cần làm tiếp', 'Bảng số, câu hỏi người đọc cần trả lời', 'Link bảng số, ba kết luận, chỗ thiếu số', 'Không đoán số còn thiếu'),
    _v('lam-slide', 16, 'Thợ slide', 'Thợ slide', [4], 'Dựng bộ trình chiếu theo nhận diện, mỗi trang một ý', 'Người nghe, việc muốn họ quyết, tài liệu gốc', 'Link bộ slide, lời nói từng trang', 'Không đưa số chưa có nguồn'))
