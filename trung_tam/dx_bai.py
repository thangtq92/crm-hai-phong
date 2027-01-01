"""Danh mục đề xuất của phần Đề xuất làm tiếp, chia năm nhóm. Chỉ có chữ và tên căn cứ; số đo nằm ở dx_do.py, cách xếp mức ở dx_xep.py.

Mỗi đề xuất khai: do (các số đo làm chứng cứ, xem dx_do.SO_DO), hoi (mẫu tìm câu đã hỏi trong Sổ), viec (mẫu tìm việc đang mở trùng ý), co (cơ sở chuyên môn).
sua=1: việc sửa chỗ hỏng, phải có số đo vượt mốc mới đề xuất, chỉ có câu hỏi cũ thì không đủ. ai: 'dung' người dùng đang gặp, 'chu' chủ dự án đang phải chờ, 'doi' chỉ đội làm phần mềm chịu. Mẫu viết không dấu, chữ thường."""

NHOM = (('chuc_nang', 'Chức năng'), ('he_thong', 'Hệ thống'), ('code', 'Code'), ('quy_trinh', 'Quy trình'), ('giao_dien', 'Giao diện'))

AI = {'dung': 'Người đang dùng CRM', 'chu': 'Bạn, vì phải chờ hoặc phải hỏi lại', 'doi': 'Đội làm phần mềm, chưa chạm tới người dùng'}

# mã: (ý chính, tên nguồn, link). Đã mở đọc từng trang ngày 01/01/2027
CO_SO = {
    'cham': ('Màn trả lời trong 1 giây thì người dùng không bị đứt mạch suy nghĩ, quá 10 giây thì mất tập trung.', 'Nielsen Norman Group, Response Time Limits', 'https://www.nngroup.com/articles/website-response-times/'),
    'thay': ('Hệ thống nên luôn cho người dùng biết chuyện gì đang diễn ra. Người dùng nhận ra thì dễ hơn phải nhớ.', 'Nielsen Norman Group, 10 nguyên tắc dễ dùng', 'https://www.nngroup.com/articles/ten-usability-heuristics/'),
    'loi': ('Ngăn lỗi từ đầu tốt hơn báo lỗi hay. Câu báo lỗi phải dùng lời thường và chỉ cách xử lý.', 'Nielsen Norman Group, 10 nguyên tắc dễ dùng', 'https://www.nngroup.com/articles/ten-usability-heuristics/'),
    'deu': ('Người dùng không nên phải đoán xem hai chữ, hai nút khác nhau có cùng nghĩa không.', 'Nielsen Norman Group, 10 nguyên tắc dễ dùng', 'https://www.nngroup.com/articles/ten-usability-heuristics/'),
    'phac': ('Vẽ vài phương án song song rồi chọn bản tốt nhất để sửa tiếp cho kết quả dễ dùng hơn 56% so với trung bình các bản đầu, theo một nghiên cứu năm 1996.', 'Nielsen Norman Group, Parallel and Iterative Design', 'https://www.nngroup.com/articles/parallel-and-iterative-design/'),
    'nho': ('Chia việc thành phần nhỏ thì nhận phản hồi sớm hơn và dễ tìm ra chỗ hỏng hơn.', 'DORA, Working in small batches', 'https://dora.dev/capabilities/working-in-small-batches/'),
    'goc': ('Sau sự cố phải hiểu nguyên nhân gốc và có biện pháp để nó khó lặp lại.', 'Google SRE Book, Postmortem Culture', 'https://sre.google/sre-book/postmortem-culture/'),
    'nong': ('Phần lớn công sức dồn vào một ít tệp. Tệp vừa khó đọc vừa sửa nhiều thì tốn kém nhất, nên dọn trước.', 'CodeScene, Hotspots', 'https://codescene.io/docs/guides/technical/hotspots.html'),
    'lap': ('Nhiều lượt hỏi dữ liệu nhỏ cộng lại làm hệ thống chậm rõ rệt.', 'Microsoft Azure Architecture Center, Chatty I/O', 'https://learn.microsoft.com/en-gb/azure/architecture/antipatterns/chatty-io'),
    'quyen': ('Quyền phải được kiểm ở mọi lượt gọi, có phép kiểm tự động, và định kỳ xem lại ai đang có quyền thừa.', 'OWASP, Authorization Cheat Sheet', 'https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html'),
    'chi_phi': ('Đặt chi phí cạnh giá trị nhận được mới biết tiền bỏ ra có đáng không.', 'FinOps Foundation, Unit Economics', 'https://www.finops.org/framework/capabilities/measure-unit-costs/'),
}

DE_XUAT = (
    # ---------- Chức năng ----------
    dict(ma='tim-chuc-nang', nhom='chuc_nang', ten='Ô hỏi chức năng này ở đâu, trả về link mở thẳng', ai='dung', cong='vua', chung=1, do=('tu_choi',), co='thay',
         hoi=r'o dau|vao dau|vao link nao|chuc nang nao|cho toi link|khong thay (?:dau|co)|toi k thay', viec=r'chuc nang nay o dau',
         lam='Gõ lời thường như báo cáo 360 độ, CRM trả về màn, dự án, link và lý do nếu tài khoản chưa được mở. Tìm bằng luật, không gọi AI.', duoc='Đỡ phải hỏi AI mỗi lần có tính năng mới. Nhân viên cũng dùng được.',
         rui='Tính năng làm xong mà không ai tìm thấy thì coi như chưa có.', vi='Trang Hướng dẫn đã có ô tìm, chưa nói được vì sao một màn không hiện.', dich='Câu hỏi ở đâu trong Sổ giảm hẳn sau hai tuần.'),
    dict(ma='quyen-ai-thay', nhom='chuc_nang', ten='Xem thử CRM dưới vai trò khác', ai='dung', cong='lon', rieng=1, chung=1, do=('tu_choi',), co='quyen',
         hoi=r'phan quyen|vai tro|quyen xem|khong hien thi|cac cap khac', viec=r'duoi vai tro khac',
         lam='Chọn một vai trò để xem danh sách màn và nút người đó thấy, kèm lý do bị ẩn. Chỉ xem, không đăng nhập thay, không lộ dữ liệu của họ.', duoc='Đặt quyền xong kiểm được ngay, không cần mượn tài khoản.',
         rui='Quyền đặt sai chỉ lộ ra khi nhân viên báo thiếu màn, hoặc tệ hơn là thấy thừa.', vi='Cổng đối tác đã có Xem như khách, phần nhân viên chưa có.', dich='Số chức năng bị từ chối với nhiều người giảm về 0.'),
    dict(ma='tinh-nang-du-an', nhom='chuc_nang', ten='Bảng tính năng nào đã có ở dự án nào', ai='chu', cong='nho', chung=1, do=(), co='thay',
         hoi=r'(?:cac|nhung) du an khac|ca ba du an|cho (?:cac|toan|moi) du an|eia va vinalift', viec=r'tinh nang nao da co o du an',
         lam='Bảng hàng là tính năng, cột là dự án: đang bật, đang tắt, chưa có, kèm lý do. Lấy từ khai báo thật của từng dự án.', duoc='Biết ngay chỗ thiếu khi đem một tính năng sang dự án khác.',
         rui='Mỗi lần mở dự án mới lại phải dò tay xem còn thiếu gì.', vi='Cấu trúc mã đã xem được theo từng dự án, chưa có bảng so ngang.', dich='Trả lời được dự án nào thiếu gì mà không cần hỏi AI.'),
    dict(ma='noi-tung-buoc', nhom='chuc_nang', ten='Hướng dẫn nối từng bước, thử khóa ngay tại chỗ', ai='dung', cong='vua', chung=1, do=(), co='loi',
         hoi=r'huong dan (?:ntn|ket noi|noi)|lay duoc ma|dan khoa|co ma roi|api key|dien the nao|ket noi (?:va|ntn|toi|voi|sang)|nhu nay dung chua|thu khong duoc|tao ntn', viec=r'huong dan noi tung buoc',
         lam='Mỗi bên ngoài có các bước kèm ảnh. Dán khóa vào thì CRM thử ngay và nói đúng chỗ sai: nhầm loại khóa, nhầm dự án, thiếu quyền.', duoc='Bớt các lượt gửi ảnh hỏi đúng chưa khi nối dịch vụ mới.',
         rui='Mỗi shop mới nối POS, Facebook lại mất một buổi hỏi qua lại.', vi='Khóa kết nối đã có trạng thái, chưa chỉ ra nguyên nhân khóa bị từ chối cho mọi bên.', dich='Người không rành kỹ thuật tự nối xong một bên mới.'),
    # ---------- Hệ thống ----------
    dict(ma='sua-duong-hong', nhom='he_thong', sua=1, ten='Sửa dứt các chức năng đang trả lỗi', ai='dung', cong='vua', chung=1, do=('loi_nang', 'hong', 'loi_mo'), co='goc',
         hoi=r'\b(?:van|nhieu|bao|gap|con|de|dang|bi) loi\b|loi nghiem trong|\bhong\b', viec=r'sua cho dang hong|dong nhat viec toi uu cac loi',
         lam='Lấy danh sách lỗi có nhiều người gặp nhất, tìm nguyên nhân gốc từng lỗi, sửa và thêm phép kiểm. Lỗi sửa rồi gặp lại thì làm trước.', duoc='Nhân viên không bị ngắt giữa chừng khi lên đơn, chăm khách.',
         rui='Lỗi lặp lại làm nhân viên bỏ CRM, quay về ghi tay.', vi='Kiểm soát lỗi ban đêm đã tự gom lỗi và tạo việc. Chưa có ai chốt khi nào hết hẳn.', dich='Không còn lỗi từ ba người gặp, không còn lỗi sửa rồi gặp lại.'),
    dict(ma='nhanh-duong-cham', nhom='he_thong', sua=1, ten='Làm nhanh các chức năng chậm nhất', ai='dung', cong='vua', chung=1, do=('rat_cham', 'cham'), co='cham',
         hoi=r'dang cham|chay cham|\bload\b|toc do (?:xu ly|tren|tai|web|load)', viec=r'toi uu database|toi uu du lieu qua lon',
         lam='Xử lý lần lượt từng chức năng trong danh sách: gộp câu hỏi dữ liệu, thêm chỉ mục, tính sẵn phần nặng. Đo lại sau mỗi chỗ.', duoc='Màn hay dùng mở nhanh hơn cho mọi người, mọi dự án.',
         rui='Dữ liệu tăng từng ngày nên chỗ đang chậm sẽ còn chậm thêm.', vi='Khối Cải tiến mỗi ngày đã nêu tối đa năm chỗ nên sửa, chưa theo tới lúc hết chậm.', dich='95 trong 100 lượt của mọi chức năng xong dưới 0,8 giây.'),
    dict(ma='canh-bao-lap', nhom='he_thong', ten='Xử lý tận gốc các cảnh báo cứ lặp lại', ai='dung', cong='vua', chung=1, do=('canh_bao_lap',), co='goc', hoi='', viec=r'tien trinh phu',
         lam='Mỗi cảnh báo lặp lại có một lần tìm nguyên nhân gốc và một cách chặn. Cảnh báo không cần làm gì thì bỏ hẳn cho đỡ nhiễu.', duoc='Chuông chỉ kêu khi thật sự cần bạn.',
         rui='Chuông kêu mãi một chuyện thì lần có chuyện thật cũng dễ bị bỏ qua.', vi='Báo cáo ổn định đã nêu nguyên nhân và phương án từng vụ.', dich='Không cảnh báo nào lặp lại từ hai lần trong bảy ngày.'),
    dict(ma='toc-do-ban', nhom='he_thong', ten='Báo cáo tốc độ trước và sau mỗi bản', ai='doi', cong='nho', chung=1, do=('cham',), co='nho',
         hoi=r'toc do (?:xu ly|tren|tai|web|load|va bang)|dang cham|chay cham|\bload\b|cache|chay on nhanh', viec=r'toc do truoc va sau moi ban',
         lam='Mỗi bản lên có một dòng: mười màn hay mở nhất nhanh lên hay chậm đi bao nhiêu, bản nào gây ra. Chậm quá mức thì báo.', duoc='Có số để biết tối ưu có tác dụng, thay cho hỏi đã nhanh chưa.',
         rui='Một bản làm chậm đi mà không ai biết bản nào, phải dò lại từ đầu.', vi='Khối Cải tiến mỗi ngày đã so hôm qua với bảy ngày trước, chưa so theo từng bản.', dich='Bản nào cũng có số trước và sau trong vòng một ngày.'),
    dict(ma='chi-phi-ai', nhom='he_thong', ten='Báo cáo chi phí AI và GitHub theo tháng', ai='chu', cong='nho', do=(), co='chi_phi',
         hoi=r'\btoken\b|chi phi (?:github|ai|moi thang)|het phut|goi ultra|mien phi', viec=r'chi phi ai va github',
         lam='Bạn nhập số hóa đơn mỗi tháng, CRM chia theo số việc đã xong và số lượt kiểm để ra chi phí mỗi việc.', duoc='Có căn cứ chọn gói và chọn việc nên giao AI.',
         rui='Hết hạn mức giữa lúc đang làm mà không biết trước.', vi='Điều phối đã ghi mức token còn nhiều hay ít, chưa có tiền. Số tiền phải nhập tay.', dich='Cuối tháng biết một việc tốn trung bình bao nhiêu tiền.'),
    # ---------- Code ----------
    dict(ma='kiem-tep-hay-loi', nhom='code', ten='Thêm phép kiểm cho tệp hay phải sửa lỗi', ai='doi', cong='vua', chung=1, do=('hay_loi', 'chua_kiem'), co='goc', hoi='', viec=r'dung luoi an toan',
         lam='Mỗi lỗi đã sửa ở các tệp này có một phép kiểm riêng. Đường ghi dữ liệu chưa có phép kiểm thì viết trước.', duoc='Sửa chỗ này không làm hỏng lại chỗ đã sửa.',
         rui='Lỗi thường quay lại đúng chỗ từng lỗi, và người dùng là người phát hiện.', vi='Mỗi lần gộp đã chạy trọn bộ kiểm. Các tệp này vẫn là chỗ phải sửa lỗi nhiều nhất.', dich='Đường nào cũng có phép kiểm, lần sửa lỗi ở các tệp này không tăng.'),
    dict(ma='tach-tep-nong', nhom='code', sua=1, ten='Tách các tệp vừa dài vừa sửa liên tục', ai='doi', cong='lon', chung=1, do=('nong', 'dai'), co='nong', hoi=r'cau truc (?:code|ma)|code (?:sach|dai|roi)', viec=r'tach tep va ham lon',
         lam='Mỗi lần tách một tệp, tệp sửa nhiều nhất trước, có phép kiểm che sẵn. Không đổi cách chạy.', duoc='Nhiều phiên làm song song mà ít phải chờ nhau.',
         rui='Hai phiên cùng sửa một tệp dài thì phải gỡ chỗ trùng, bản lên chậm hơn.', vi='Quy tắc chung đã chặn tệp mới quá 300 dòng. Tệp cũ vẫn còn.', dich='Không tệp nào vừa quá 300 dòng vừa sửa từ 12 lần trở lên.'),
    dict(ma='go-vong', nhom='code', ten='Gỡ chỗ mã gọi vòng, gọi ngược lớp', ai='doi', cong='lon', chung=1, do=('vong', 'nguoc'), co='nong', hoi='', viec=r'go vong',
         lam='Dời phần hai bên cùng cần vào một tệp ở lớp trong, để màn hình gọi nghiệp vụ và không có chiều ngược lại.', duoc='Một phép tính dùng lại được ở nhiều màn, số không lệch nhau.',
         rui='Thứ tự nạp sai là phần mềm không mở được.', vi='Nhóm kiểm lop chặn chỗ gọi ngược mới. Chỗ cũ chưa gỡ hết.', dich='Cả hai số về 0.'),
    dict(ma='hoi-theo-lo', nhom='code', ten='Bỏ kiểu hỏi dữ liệu trong vòng lặp', ai='doi', cong='vua', chung=1, do=('lap', 'cham'), co='lap', hoi='', viec=r'gom viec doc, ghi',
         lam='Lấy cả lô bằng một câu rồi ghép trong bộ nhớ. Vòng lặp chỉ vài phần tử cố định thì để nguyên.', duoc='Shop nhiều đơn vẫn mở nhanh như shop ít đơn.',
         rui='Đơn càng nhiều thì càng chậm, lộ ra đúng lúc bán chạy.', vi='Quy tắc cấm đã có trong tài liệu, chưa có phép kiểm chặn chỗ mới.', dich='Chỉ còn các vòng lặp có số phần tử cố định, mỗi chỗ ghi lý do.'),
    dict(ma='mot-noi-ghi', nhom='code', ten='Mỗi bảng dữ liệu chỉ một nơi được ghi', ai='doi', cong='lon', rieng=1, chung=1, do=('nhieu_ghi',), co='nong', hoi='', viec=r'gom viec doc, ghi',
         lam='Gom việc ghi của từng bảng vào một tệp, nơi khác gọi vào. Bắt đầu từ bảng nhiều nơi ghi nhất.', duoc='Số sai thì tìm ra ngay chỗ đã ghi.',
         rui='Nhiều nơi cùng sửa một con số thì khó biết số cuối do ai đổi.', vi='Bảng phân tích đã chỉ ra từng bảng và các tệp đang ghi.', dich='Không bảng nào có từ năm tệp cùng ghi.'),
    # ---------- Quy trình ----------
    dict(ma='tien-do', nhom='quy_trinh', ten='Báo cáo việc đang giao: tới bước nào, chờ ai, dự kiến khi nào xong', ai='chu', cong='vua', do=('mo_lau', 'lau'), co='thay',
         hoi=r'xong (?:het )?chua|bao gio .*xong|bao lau|dang lam gi|lam gi (?:tiep|sao)|sao lau|tac vu gi|con lenh gi|len het chua|sao roi', viec=r'bao cao viec dang giao',
         lam='Một bảng trên điện thoại: mỗi việc một dòng gồm bước hiện tại, đang chờ ai, giờ dự kiến tính từ các việc cùng loại đã xong. Tự báo chuông khi trễ hơn dự kiến.', duoc='Không phải hỏi xong chưa. Biết ngay việc nào kẹt vì chờ bạn duyệt.',
         rui='Việc đã duyệt nằm im nhiều ngày mà không ai thấy.', vi='Phòng Claude và Điều phối đã có bước đang làm, chưa có giờ dự kiến và báo trễ.', dich='Không việc đã duyệt nào nằm quá hai ngày mà không có lý do.'),
    dict(ma='thoi-gian-cho', nhom='quy_trinh', ten='Báo cáo thời gian chờ trong một yêu cầu', ai='chu', cong='vua', do=('cho', 'lau'), co='nho',
         hoi=r'cho (?:doi )?nhau|doi lau|sao lau|lau (?:the|qua|vay)|de lau|keo dai|cham qua', viec=r'thoi gian cho trong mot yeu cau',
         lam='Tách thời gian mỗi việc thành: AI làm, chờ kiểm, chờ phiên khác, chờ bạn duyệt. Nêu khâu chờ nhiều nhất trong tuần.', duoc='Biết phải gỡ khâu nào để nhanh hơn, thay vì chỉ tăng số luồng.',
         rui='Thêm luồng mà khâu chờ vẫn đó thì tốn thêm, không nhanh hơn.', vi='Sổ có giờ từng bước, Từng người làm chưa cộng theo khâu chờ.', dich='Số việc phải chờ trong bảy ngày giảm một nửa.'),
    dict(ma='duyet-phac', nhom='quy_trinh', ten='Bước duyệt bản phác trước khi dựng giao diện', ai='chu', cong='vua', do=('sai_gd',), co='phac',
         hoi=r'xau qua|\bxau\b|so sai va tho|tho xau|vien vuong lo|don dieu|bi roi|dang roi|roi, nhin|roi nhieu|kho hieu|vien xung quanh', viec=r'duyet ban phac',
         lam='Việc giao diện có thêm bước Bản phác: AI gửi hai ảnh, bạn chọn hoặc khoanh chỗ chưa ưng ngay trên ảnh, sau đó mới viết mã.', duoc='Ít vòng làm lại.',
         rui='Dựng xong cả màn mới biết chưa ưng thì phải làm lại từ đầu.', vi='Yêu cầu đã đính được ảnh, chưa có bước chọn phương án.', dich='Không còn việc giao diện phải làm lại từ lần thứ hai.'),
    dict(ma='may-chan-loi', nhom='quy_trinh', sua=1, ten='Biến bài học thành phép kiểm để máy tự chặn', ai='doi', cong='vua', chung=1, do=('chua_chan', 'hoc_lap'), co='goc', hoi=r'khong lap lai|lap lai loi|rut kinh nghiem|tu hoc', viec=r'bai hoc thanh phep kiem',
         lam='Soát từng bài học mới chỉ ghi thành quy tắc. Bài nào máy kiểm được thì viết phép kiểm, bài nào không thì ghi rõ lý do.', duoc='Phiên mới không lặp lại lỗi của phiên cũ.',
         rui='Phiên AI mới không nhớ chuyện cũ, nên quy tắc phải nhớ sẽ có lúc bị quên.', vi='Màn Bài học đã ghi bài nào máy chặn, bài nào phải nhớ.', dich='Mỗi bài học đều có phép kiểm hoặc lý do không kiểm được.'),
    # ---------- Giao diện ----------
    dict(ma='man-bao-loi', nhom='giao_dien', sua=1, ten='Sửa các màn đang báo lỗi trên máy người dùng', ai='dung', cong='vua', chung=1, do=('loi_man', 'loi_man_nhieu'), co='loi', hoi=r'man (?:hinh )?trang|bam khong|khong bam duoc|khong hien', viec=r'dong nhat viec toi uu cac loi',
         lam='Mở lại từng màn trong danh sách trên đúng loại máy đã gặp lỗi, sửa và thêm phép thử mở màn đó.', duoc='Bấm là chạy, không phải tải lại trang.',
         rui='Người dùng thường tải lại chứ không báo, nên lỗi nằm đó rất lâu.', vi='Sổ lỗi đã tự ghi lỗi trên trình duyệt, kèm màn và số người gặp.', dich='Không màn nào còn lỗi mở trong bảy ngày liền.'),
    dict(ma='nut-bi-tu-choi', nhom='giao_dien', sua=1, ten='Ẩn nút bấm vào bị từ chối, hoặc nói rõ vì sao', ai='dung', cong='nho', rieng=1, chung=1, do=('tu_choi',), co='loi', hoi=r'chua duoc mo|khong co quyen|chua co quyen|bi tu choi', viec=r'bam vao bi tu choi',
         lam='Soát từng chức năng trong danh sách: người không có quyền thì không hiện nút. Cần hiện thì ghi ai mở được và xin ở đâu. Không mở thêm quyền cho ai.', duoc='Nhân viên không mất công bấm rồi bị báo không được.',
         rui='Nhân viên tưởng CRM hỏng, và lượt từ chối thật bị lẫn trong đống lượt thừa.', vi='Khối Bảo mật hôm nay đã đếm lượt người trong công ty mở phần chưa có quyền.', dich='Không chức năng nào từ chối từ hai người trở lên trong bảy ngày.'),
    dict(ma='man-mau', nhom='giao_dien', ten='Bộ màn mẫu đã ưng để màn mới làm theo', ai='chu', cong='nho', chung=1, do=('sai_gd',), co='deu', hoi=r'ap dung cach lam|lam giong|giong giao dien|theo mau', viec=r'bo man mau',
         lam='Chọn năm màn bạn đã khen, ghi vì sao ưng, chụp ở máy tính và điện thoại. Mọi việc giao diện phải nêu đang theo màn mẫu nào.', duoc='Màn mới ra đúng ý ngay từ bản đầu.',
         rui='Mỗi phiên AI tự nghĩ một kiểu, CRM thành nhiều mảnh ghép khác nhau.', vi='Đã có tài liệu quy tắc giao diện bằng chữ, chưa có ảnh màn mẫu.', dich='Việc giao diện mới nào cũng nêu được màn mẫu.'),
    dict(ma='soat-di-dong', nhom='giao_dien', ten='Soát từng màn trên điện thoại theo một danh sách', ai='dung', cong='vua', chung=1, do=(), co='deu', hoi=r'di dong|mobile|dien thoai', viec=r'ban di dong|loi hien thi bo cuc',
         lam='Mở mọi màn ở hai cỡ điện thoại, ghi chỗ tràn ngang, chữ bị cắt, nút khó bấm. Sửa theo nhóm màn dùng nhiều trước.', duoc='Sale đi ngoài vẫn làm việc được trên điện thoại.',
         rui='Sửa từng chỗ khi có người báo thì không bao giờ hết.', vi='Đã có lệnh mở thử mọi màn để bắt màn trắng và tràn ngang, chưa có danh sách theo dõi trên CRM.', dich='Không màn nào tràn ngang ở cỡ 390 và 360.'),
)
CONG = {'nho': 'Nhỏ, nửa phiên', 'vua': 'Vừa, một phiên', 'lon': 'Lớn, vài phiên'}
