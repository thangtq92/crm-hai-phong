"""Tên, mô tả, ảnh đại diện của từng màn, để link gửi qua Zalo, Facebook, Slack hiện đúng màn đó.
Link của một màn: /<mã dự án>/<mã màn>, /admin/<mã màn>, /toi/<mã màn>. Trang này ai cũng mở được nên CHỈ có tên màn và mô tả chung:
không tên dự án, không số liệu, không cho biết dự án có thật hay không. Đăng nhập rồi thì được đưa vào thẳng màn.
Thêm màn mới: thêm một dòng vào MAN rồi chạy: node huong-dan/cong-cu/ve-anh-xem.mjs <mã màn>. Google bị chặn ở may_chu.tra (X-Robots-Tag) và thẻ robots."""
import html
import re

TEN = 'CRM Hải Phong'
MO = 'Phần mềm quản lý bán hàng và chăm sóc khách hàng của Hải Phong Global: khách, đơn, kho, quảng cáo, nhân sự trong một nơi.'
# mã màn: (tên, mô tả một câu, biểu tượng ở core.js, kiểu hình minh họa, màu)
MAN = {
    'dashboard': ('Dashboard', 'Doanh thu, đơn hàng và việc cần xử lý trong ngày, xem gọn trên một màn hình.', 'dong_ho', 'cot', '#2f7de1'),
    'ke-hoach': ('Kế hoạch và hạng mục', 'Từng hạng mục của dự án: ai làm, hạn nào, đang ở bước nào.', 'viec', 'bang', '#2f7de1'),
    'cho-duyet': ('Chờ duyệt', 'Phần đang chờ Hải Phong duyệt và phần đang chờ khách duyệt.', 'xong', 'the', '#1f9d6b'),
    'phoi-hop': ('Phối hợp hai bên', 'Yêu cầu của khách, việc đang chờ bên nào và mỗi bên phải làm gì.', 'nguoi', 'bang', '#1f9bb5'),
    'ho-so-da': ('Hồ sơ dự án', 'Master Context, gói sản phẩm, kênh triển khai và mục tiêu dài hạn, ngắn hạn.', 'kho', 'the', '#c99d3e'),
    'nguon-luc': ('Nguồn lực', 'Năng lực đội nội bộ hai bên và các đơn vị đang thuê ngoài.', 'khach', 'bang', '#1f9d6b'),
    'skill': ('Skill dự án', 'Cách làm dùng lại cho từng loại việc và lệnh soạn sẵn cho AI.', 'viec', 'the', '#7a5bd0'),
    'hop-dong': ('Hợp đồng', 'Hợp đồng, phụ lục, điều khoản và phần đã giao so với cam kết từng kỳ.', 'chep', 'the', '#2f62b5'),
    'doi-ngu': ('Đội ngũ dự án', 'Ai đang quá tải, ai còn rảnh, việc nào chưa ai làm.', 'khach', 'bang', '#2f7de1'),
    'chien-dich': ('Chiến dịch', 'Mục tiêu, kênh, thời gian, chỉ số cần đạt và ngân sách của từng chiến dịch.', 'loa', 'the', '#1f9d6b'),
    'khach-muc-tieu': ('Khách mục tiêu', 'Công ty cần thắng: ai quyết định, đã tiếp cận tới đâu, việc tiếp theo là gì.', 'dich', 'cot', '#1f8f7a'),
    'kinh-doanh': ('Kinh doanh', 'Khách từ marketing sang kinh doanh: bàn giao, cơ hội, báo giá, hồ sơ khách.', 'dich', 'cot', '#2f62b5'),
    'lich-noi-dung': ('Lịch nội dung', 'Bài nào, kênh nào, đăng ngày nào, ai viết, đã duyệt chưa.', 'lich', 'lich', '#e2852a'),
    'website': ('Website', 'Website có ổn không, bài nào chờ lên, việc nên sửa tiếp theo và ai làm.', 'may', 'the', '#1f8f7a'),
    'kenh-lanh-dao': ('Kênh LinkedIn lãnh đạo', 'Hồ sơ từng kênh LinkedIn, chủ đề mỗi tuần, đăng có đều không và bài nào được chú ý.', 'loa', 'the', '#0f6a8f'),
    'san-xuat': ('Sản xuất nội dung', 'Bài website, case study, video, sale kit, tin tức, tư liệu: ai làm, đang ở bước nào.', 'sua', 'bang', '#7a5bd0'),
    'tro-ly-cm': ('Trợ lý chuyên môn', 'Giao việc viết, dịch, soi bài cho AI theo cách làm của dự án, luôn có người kiểm chéo trước khi duyệt.', 'nao', 'the', '#2f7de1'),
    'an-pham': ('Xưởng ấn phẩm', 'Đặt làm ảnh, landing page, báo cáo, slide. Thợ làm xong có hai người soát, mở link xem rồi duyệt.', 'bang_mau', 'the', '#c2703d'),
    'kpi': ('Chỉ số', 'Mục tiêu và kết quả theo tuần, tháng, quý, năm, có kịp tiến độ hay không.', 'bieudo', 'duong', '#2f62b5'),
    'rui-ro': ('Rủi ro và vấn đề', 'Chuyện có thể làm trễ dự án, ai xử lý, hạn nào.', 'canh', 'bang', '#cf4a3f'),
    'cuoc-hop': ('Cuộc họp', 'Biên bản, điều đã quyết và việc phải làm sau họp.', 'nguoi', 'the', '#7d68c4'),
    'bao-cao-nguoi': ('Báo cáo công việc', 'Từng người trong đội xong gì, đang làm gì, trễ và vướng ở đâu, theo ngày hoặc tuần.', 'viec', 'bang', '#2f7de1'),
    'bao-cao-tuan': ('Báo cáo tuần dự án', 'Tuần này xong gì, tuần tới làm gì, đang vướng ở đâu.', 'lich', 'the', '#1f9d6b'),
    'tri-thuc': ('Kho tri thức', 'Tài liệu, số liệu đã chốt và câu không được dùng của dự án.', 'kho', 'the', '#7a5bd0'),
    'tuan-dau': ('Kết quả tuần đầu', 'Sau bảy ngày dùng: bao nhiêu khách được gọi, bao nhiêu đơn, khách nào chưa ai gọi.', 'lich', 'cot', '#1f9d6b'),
    'viec': ('Việc hôm nay', 'Danh sách khách cần gọi, cần chăm trong ngày, việc gấp nằm trên đầu.', 'viec', 'bang', '#2f7de1'),
    'tin-nhan': ('Tin nhắn khách', 'Đọc và trả lời tin nhắn của khách từ các trang bán hàng, lên đơn ngay trong khung chat.', 'chat', 'chat', '#1f9bb5'),
    'lich': ('Lịch chăm sóc', 'Lịch hẹn gọi lại và chăm khách theo ngày, theo tuần, theo từng người.', 'lich', 'lich', '#d98a16'),
    'tro-ly': ('Trợ lý cuộc gọi', 'Kịch bản từng bước và câu trả lời gợi ý khi đang nói chuyện với khách.', 'goi', 'chat', '#1f9d6b'),
    'ban-giao': ('Bàn giao ca', 'Khách đang chờ, đơn đang kẹt và lịch hẹn giao lại cho người ca sau.', 'hai_chieu', 'bang', '#e2852a'),
    'mkt-nghien-cuu': ('Nghiên cứu thị trường', 'Đối thủ, khách hàng và ý tưởng bán hàng được gom về một chỗ.', 'tim', 'the', '#7a5bd0'),
    'mkt-noi-dung': ('Nội dung và kênh', 'Kế hoạch bài đăng theo kênh, ai viết, ai duyệt, khi nào đăng.', 'sua', 'lich', '#7a5bd0'),
    'phong-media': ('Phòng Media', 'Video nào đang ở bước nào, từ mẫu tham khảo, đề bài, kịch bản tới hàng đợi làm.', 'loa', 'cot', '#c9508a'),
    'mkt-quang-cao': ('Quảng cáo', 'Chi phí, khách và đơn từ quảng cáo theo ngày, theo kênh.', 'loa', 'cot', '#d0583f'),
    'dao-ads': ('Tăng, tắt, lên camp', 'Gợi ý nên tăng, giữ hay tắt từng chiến dịch dựa trên chi phí, đơn và tỷ lệ hoàn.', 'loa', 'bang', '#d0583f'),
    'ads-pos': ('Ads từ POS, Facebook', 'So tiền quảng cáo với doanh thu thật từ đơn hàng, tới từng chiến dịch.', 'loc', 'cot', '#d0583f'),
    'phan-tich': ('Phân tích Ads', 'Hiệu quả quảng cáo theo mã hàng, trang và tài khoản.', 'bieudo', 'duong', '#d0583f'),
    'khach': ('Khách hàng', 'Hồ sơ khách, lịch sử mua và lần chăm gần nhất.', 'khach', 'bang', '#2f7de1'),
    'tien-trinh': ('Tiến trình', 'Khách đang ở bước nào, từ mới biết tới mua lại.', 'cot', 'cot', '#1f9bb5'),
    'khai-thac': ('Khai thác khách', 'Khách cũ nên chào gì: size, màu, mã đã mua và lúc nào nên gọi.', 'dich', 'the', '#1f9d6b'),
    'chia-khach': ('Chia khách cũ', 'Chia đều khách chưa có người chăm cho từng nhân viên.', 'nguoi', 'vong', '#7a5bd0'),
    'don': ('Đơn hàng', 'Lên đơn, theo dõi giao hàng và xử lý đơn vướng theo từng trạng thái.', 'don', 'bang', '#d98a16'),
    'hoan-hang': ('Hoàn hàng', 'Đơn hoàn, lý do hoàn và tỷ lệ hoàn theo mã hàng.', 'lui', 'vong', '#c8453b'),
    'pos-hoan': ('Hàng hoàn', 'Đơn cần cứu, đơn đang về và đơn đã hoàn.', 'lui', 'vong', '#c8453b'),
    'san-pham': ('Sản phẩm', 'Danh mục hàng, giá bán, combo và ưu đãi.', 'hop', 'the', '#1f9d6b'),
    'mot-san-pham': ('Một sản phẩm', 'Bán, tồn, hoàn, quảng cáo và lý do khách chê của một mã trên cùng một trang.', 'hop', 'cot', '#1f9d6b'),
    'so-khieu-nai': ('Sổ khiếu nại', 'Nhiều khách cùng báo một lỗi ở một lô hàng thì thấy ngay để xử lý.', 'canh', 'bang', '#c8453b'),
    'pos-kho': ('Tồn kho', 'Còn bao nhiêu hàng, mã nào sắp hết, nhập xuất trong ngày.', 'kho', 'cot', '#1f9d6b'),
    'bao-cao': ('Báo cáo', 'Doanh số, khách, sản phẩm và nhân viên theo kỳ bạn chọn.', 'bieudo', 'duong', '#2f7de1'),
    'cham-lai-khach-hang': ('Chăm lại khách hàng', 'Khách mua lại theo từng tháng, nhóm nào đang rơi mất.', 'tim_yeu', 'duong', '#c8457f'),
    'cham-lai': ('Hiệu quả chăm lại', 'Mỗi lần chăm lại đem về bao nhiêu đơn, bao nhiêu doanh thu.', 'lap', 'cot', '#c8457f'),
    'ban-do': ('Bản đồ giao hàng', 'Đơn hàng, doanh số và tỷ lệ hoàn của từng tỉnh trên bản đồ.', 'xe', 'vong', '#1f9bb5'),
    'lai-that': ('Lãi thật', 'Mỗi đơn còn lại bao nhiêu tiền, hàng chậm bán còn giảm được mấy phần.', 'tien', 'bang', '#1f9d6b'),
    'pos-doi-chieu': ('Đối chiếu POS', 'So số đơn, số tiền giữa CRM và POS, chỉ ra chỗ lệch.', 'hai_ben', 'bang', '#1f9bb5'),
    'kiem-so': ('Số liệu, kiểm tra dữ liệu', 'Số nào tin được, số nào lệch, gốc ở đâu và việc nào cần xử lý.', 'dich', 'the', '#c8453b'),
    'tu-lam': ('CRM làm thay', 'Việc CRM soạn sẵn chờ bấm, số lần đúng sai và giờ đỡ được.', 'may', 'the', '#1f9bb5'),
    'cham-diem': ('Chấm điểm', 'Chấm cuộc gọi, xem điểm mạnh và chỗ cần luyện của từng người.', 'diem', 'vong', '#d98a16'),
    'ket-noi': ('Kết nối', 'Nối CRM với phần mềm bán hàng, quảng cáo và tin nhắn.', 'tai', 'the', '#5b6f8c'),
    'dong-bo': ('Đồng bộ POS', 'Đơn và hàng đi về giữa CRM và POS, mục nào còn kẹt.', 'hai_chieu', 'bang', '#5b6f8c'),
    'nap-so-lieu': ('Nạp dữ liệu cũ', 'Đưa số liệu cũ từ tệp vào CRM, kiểm trước khi ghi.', 'len', 'bang', '#5b6f8c'),
    'cai-dat': ('Cài đặt', 'Quy trình chăm khách, phân quyền và cách làm việc của dự án.', 'caidat', 'the', '#5b6f8c'),
    'trang-toi': ('Trang của tôi', 'Số của bạn hôm nay, việc được giao, chấm công và bảng vinh danh.', 'diem', 'the', '#c08a1c'),
    'yeu-cau': ('Sổ yêu cầu', 'Góp ý, báo lỗi, đề xuất cho phần mềm và xem đã làm tới đâu.', 'chep', 'bang', '#2f62b5'),
    'chon': ('Vào dự án', 'Chọn dự án bạn đang phụ trách để bắt đầu làm việc.', 'phai', 'the', '#2f7de1'),
    'tong-quan': ('Tổng quan', 'Tình hình cả công ty trên một màn: doanh thu, đơn, nhân sự, rủi ro.', 'dong_ho', 'duong', '#2f7de1'),
    'bao-sang': ('Báo cáo sáng', 'Đầu ngày làm việc, nhiều nhất ba việc cần quyết, xếp theo số tiền ảnh hưởng.', 'dich', 'the', '#d98a16'),
    'muc-tieu': ('Mục tiêu và giao việc', 'Mục tiêu từng quý, kết quả cần đạt và việc của từng người.', 'dich', 'cot', '#2f7de1'),
    'chat-nb': ('Chat nội bộ', 'Nhắn tin riêng, nhóm theo phòng, theo dự án và giao việc trong chat.', 'chat', 'chat', '#2f7de1'),
    'van-phong': ('Văn phòng', 'Từng phòng, từng người đang làm gì trong lúc này.', 'van_phong', 'the', '#1f9bb5'),
    'van-phong-ai': ('Văn phòng Agent', 'Bốn phòng AI ngồi chung một văn phòng: ai đang làm, ai đang chờ, ai đang vướng.', 'van_phong', 'the', '#2f7de1'),
    'bo-nao': ('Bản đồ bộ não', 'Tri thức mọi dự án trên một bộ não: việc nào làm trước, đường đi từng quý, tra cứu trong vài giây.', 'nao', 'vong', '#7a5bd0'),
    'nhan-vien': ('Nhân viên', 'Hồ sơ, phòng ban, vị trí và hợp đồng của từng người.', 'khach', 'bang', '#7a5bd0'),
    'cham-cong': ('Chấm công', 'Bắt đầu, tạm dừng, kết thúc ca làm và xem giờ đã làm.', 'xong', 'vong', '#1f9d6b'),
    'don-tu': ('Đơn từ', 'Xin nghỉ, đi muộn, làm thêm giờ và duyệt đơn.', 'chep', 'the', '#d98a16'),
    'bang-cong': ('Bảng công', 'Ngày công, giờ làm và ngày nghỉ trong tháng.', 'lich', 'lich', '#1f9d6b'),
    'thu-hang': ('Điểm và thứ hạng', 'Điểm tháng, thứ hạng, bậc của từng người và cách chấm.', 'diem', 'cot', '#7a5bd0'),
    'xep-ca': ('Gợi ý xếp ca', 'Giờ nào khách nhắn nhiều mà thiếu người trực, giờ nào đang thừa.', 'dong_ho', 'cot', '#1f9bb5'),
    'bang-luong': ('Bảng lương', 'Lập, duyệt và gửi phiếu lương hàng tháng.', 'tien', 'bang', '#d98a16'),
    'phieu-luong': ('Phiếu lương', 'Phiếu lương từng tháng của riêng bạn.', 'tien', 'bang', '#d98a16'),
    'ho-so-toi': ('Hồ sơ của tôi', 'Thông tin làm việc, phòng ban và hợp đồng của bạn.', 'nguoi', 'the', '#7a5bd0'),
    'du-an': ('Dự án', 'Các dự án đang chạy, mở thêm hoặc tạm dừng dự án.', 'hop', 'the', '#2f7de1'),
    'khach-thue': ('Khách thuê phần mềm', 'Công ty đang thuê CRM: gói, hạn dùng, tên miền và tình trạng.', 'hop', 'bang', '#7a5bd0'),
    'gioi-thieu': ('Đối tác giới thiệu', 'Cộng tác viên giới thiệu khách: hợp đồng, khách, hoa hồng và tình trạng chi trả.', 'hai_ben', 'bang', '#1f9d6b'),
    'nhan-su': ('Tài khoản', 'Ai được vào dự án nào, giữ vai gì.', 'khoa', 'bang', '#5b6f8c'),
    'cai-dat-ht': ('Cài đặt hệ thống', 'Thông báo, bảo mật và sao lưu cho cả công ty.', 'caidat', 'the', '#5b6f8c'),
    'gui-tb': ('Gửi thông báo, giao việc', 'Gửi tin, giao việc và theo dõi ai đã nhận, đã xem, đã làm xong.', 'loa', 'chat', '#7a5bd0'),
    'noi-chuyen': ('Nói chuyện riêng', 'Lịch 15 phút, hai tuần một lần, giữa quản lý và từng người trong nhóm.', 'hai_ben', 'lich', '#1f9d6b'),
    'thong-bao': ('Thông báo của tôi', 'Tin mới và việc đang chờ bạn xử lý.', 'chuong', 'chat', '#d98a16'),
    'suc-khoe': ('Sức khỏe hệ thống', 'Máy chủ, tốc độ, kết nối và sao lưu đang chạy ra sao.', 'may', 'duong', '#1f9d6b'),
    'so-loi': ('Sổ lỗi', 'Lỗi phần mềm được tự ghi lại, đang sửa tới đâu.', 'canh', 'bang', '#c8453b'),
    'khach-web': ('Khách từ landing', 'Khách để lại thông tin ở trang giới thiệu: ai mới, ai đang lo, đã liên hệ chưa.', 'khach', 'bang', '#1f9d6b'),
    'khoa-ket-noi': ('Kết nối và khóa', 'Mọi khóa nối CRM với POS, Facebook, AI, Google, email ở một chỗ.', 'khoa', 'the', '#2f62b5'),
    'so-yeu-cau': ('Sổ yêu cầu', 'Từng việc đã giao cho trợ lý phần mềm: kết quả, vấn đề gặp phải và cách làm tốt hơn.', 'chep', 'bang', '#2f62b5'),
    'phong-claude': ('Phòng Claude', 'Claude đang làm việc gì, tới bước nào, việc nào đang chờ bạn duyệt.', 'may', 'duong', '#2f62b5'),
    'phong-marketing': ('Phòng Marketing', 'Đội Marketing đang ở bước nào, việc gì chờ duyệt, ngành nào ra khách.', 'loa', 'duong', '#c9508a'),
    'phong-quang-cao': ('Phòng Quảng cáo', 'Quảng cáo từng dự án lãi hay lỗ, camp nào nên tắt, nên tăng, đội đang làm gì.', 'cot', 'cot', '#1f9d6b'),
    'phong-lap-trinh': ('Phòng Công nghệ', 'Từ kế hoạch, giao việc, làm, lên bản tới báo cáo và rút kinh nghiệm.', 'may', 'duong', '#7a5bd0'),
    'cau-truc': ('Cấu trúc mã', 'Phần mềm nối với nhau ra sao, sửa một chỗ thì đụng tới đâu, nên dọn chỗ nào trước.', 'may', 'duong', '#7a5bd0'),
    'dieu-hanh': ('Điều hành', 'Cả công ty đang thế nào, hôm nay xử lý gì trước, bấm là tới chỗ làm.', 'dich', 'cot', '#2f62b5'),
    'van-hanh': ('Vận hành', 'Đội làm tới đâu, việc nào có bằng chứng, chỗ nào hay vướng, học được gì.', 'bieudo', 'cot', '#2f62b5'),
    'dac-ta': ('Hồ sơ sản phẩm', 'Đặc tả và kế hoạch CRM Hải Phong Core, sửa và duyệt từng phần.', 'chep', 'duong', '#2f62b5'),
    'lo-trinh': ('Lộ trình phần mềm', 'Cả hành trình làm CRM: đã làm gì, đang làm gì, sắp làm gì.', 'lich', 'duong', '#2f62b5'),
    'nhat-ky': ('Nhật ký', 'Ai đã làm gì, lúc nào.', 'viec', 'bang', '#5b6f8c'),
}
# Google phải đọc được trang thì mới thấy lệnh đừng ghi lại (noindex), nên không cấm Google vào ở đây. Máy gom dữ liệu cho AI thì cấm hẳn
# Lời đề nghị cho máy biết điều. Chặn thật nằm ở cua_vao.py
CAM_MAY = ('GPTBot', 'ChatGPT-User', 'OAI-SearchBot', 'ClaudeBot', 'Claude-User', 'Claude-SearchBot', 'anthropic-ai', 'CCBot', 'Google-Extended', 'Applebot-Extended', 'Bytespider', 'PerplexityBot', 'Perplexity-User',
           'Amazonbot', 'meta-externalagent', 'meta-externalfetcher', 'FacebookBot', 'cohere-ai', 'Diffbot', 'ImagesiftBot', 'omgili', 'Timpibot', 'YouBot', 'DeepSeekBot', 'MistralAI-User', 'PetalBot',
           'AhrefsBot', 'SemrushBot', 'MJ12bot', 'DotBot', 'DataForSeoBot')
ROBOTS = ''.join(f'User-agent: {b}\nDisallow: /\n\n' for b in CAM_MAY) + 'User-agent: *\nDisallow: /*/api/\n'
_LINK = re.compile(r'/([a-z][a-z0-9-]{1,30})/([a-z][a-z0-9-]{1,30})')


def tach(d, cam):
    """'/msmile/don' -> ('msmile', 'don'); không phải link của một màn thì None."""
    m = _LINK.fullmatch(d)
    return (m[1], m[2]) if m and m[2] in MAN and (m[1] in ('admin', 'toi') or m[1] not in cam) else None


def dich(khu, man, q=''):
    """Địa chỉ thật của màn trong phần mềm."""
    return {'admin': '/admin#', 'toi': '/?o=1#'}.get(khu, f'/{khu}/#') + man + ('?' + q if q else '')


def goc(host, https):
    """Phần đầu của link. Host do người gọi gửi lên nên phải đúng dạng mới dùng."""
    return ('https://' if https else 'http://') + host if re.fullmatch(r'[a-z0-9.-]{1,120}(:\d{1,5})?', host or '', re.I) else ''


def dau(man, goc_, duong, anh):
    """Các thẻ trong <head>. anh(tên) trả đường dẫn ảnh có mã phiên bản, hoặc '' nếu chưa vẽ."""
    e = html.escape
    ten, mo = MAN[man][:2] if man in MAN else (TEN, MO)
    tieu, hinh = f'{ten} · {TEN}' if man in MAN else ten, man in MAN and anh(f'xem-{man}') or anh('xem-chung')
    the = [('og:type', 'website'), ('og:site_name', 'Hải Phong Global'), ('og:locale', 'vi_VN'), ('og:title', tieu), ('og:description', mo)]
    if goc_:
        the.append(('og:url', goc_ + duong))
        if hinh:
            the += [('og:image', goc_ + hinh), ('og:image:type', 'image/jpeg'), ('og:image:width', '1200'), ('og:image:height', '630'), ('og:image:alt', tieu)]
    return (f'<title>{e(tieu)}</title>\n<meta name="description" content="{e(mo)}">\n<meta name="robots" content="noindex,nofollow,noarchive">\n'
            '<meta name="twitter:card" content="summary_large_image">\n' + ''.join(f'<meta property="{k}" content="{e(v)}">\n' for k, v in the))
