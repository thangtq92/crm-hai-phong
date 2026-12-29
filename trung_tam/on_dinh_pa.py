"""Phương án chuẩn bị sẵn cho Báo cáo ổn định (on_dinh.py). Chỉ có chữ, không chạy gì.

Mỗi loại sự cố: tên, dấu hiệu sớm, gốc hay gặp, làm ngay (A), làm cho hết hẳn (B), điều không nên làm, màn để mở.
Khóa loại trùng phần đầu của khóa cảnh báo ở giam_sat.xet(). Thêm loại cảnh báo mới thì thêm một dòng ở đây."""

PA = {
    'cpu': ('CPU cao, mọi màn cùng chậm', 'Một đường API bị gọi dồn, hoặc việc nặng chạy đúng giờ đông.', 'Một chỗ tính quá nặng, hoặc trang gọi đi gọi lại không dừng.',
            ['Xem dòng Nguyên nhân: đường nào chiếm nhiều thời gian nhất.', 'Bấm Tăng tốc ở thẻ Tình trạng để bản tính sẵn được dùng lại.', 'Vừa lên bản mới mà bị thì về bản trước ở thẻ Lịch sử Golive.'],
            ['Sửa đúng đường nặng nhất: gộp câu hỏi dữ liệu, nhớ kết quả ít đổi.', 'Đường bị gọi dồn thì chặn ở trang: gọi hỏng phải giãn dần, không gọi lại ngay.', 'Vẫn cao đều cả ngày sau khi sửa thì mới nâng thêm nhân.'],
            'Đừng mở lại CRM nhiều lần liền: mỗi lần mở là mất bản tính sẵn, máy phải tính lại từ đầu và còn nặng hơn.', 'suc-khoe'),
    'ram': ('RAM gần hết', 'RAM thấp nhất của mỗi giờ cứ dâng dần, hoặc máy bắt đầu dùng ổ đĩa thay RAM.', 'Một chương trình giữ lại không nhả, hoặc đọc cả tệp lớn vào bộ nhớ.',
            ['Xem chương trình nào đang giữ nhiều nhất ở dòng Nguyên nhân.', 'Mở lại riêng dự án đó ở màn Dự án, các dự án khác vẫn chạy.'],
            ['Tìm chỗ giữ lại ở chương trình tăng đều, đọc tệp lớn theo từng khúc.', 'Đã sạch mà vẫn cao thì thêm RAM.'],
            'Đừng đợi tới lúc hết hẳn: hệ điều hành sẽ tự tắt một chương trình bất kỳ.', 'du-an'),
    'dia': ('Ổ đĩa đầy', 'Dự báo ở mục Cảnh báo sớm báo còn ít ngày.', 'Bản sao lưu cũ, ảnh tải lên hoặc nhật ký dồn lại.',
            ['Mở nhóm Máy chủ ở thẻ Tình trạng xem nơi nào nặng nhất.', 'Báo kỹ thuật dọn tệp tạm, bản cài cũ. Bản sao lưu chỉ dọn khi đã có một bản ở ngoài.'],
            ['Đưa bản sao ra ngoài máy chủ rồi giữ ít bản trên máy.', 'Đặt hạn giữ cho tệp tạm và nhật ký, hoặc tăng ổ.'],
            'Đừng xóa tay tệp trong thư mục dữ liệu: nhầm một tệp là mất đơn.', 'cai-dat-ht?muc=sl'),
    'tat': ('Một dự án không chạy', 'Dự án tự dừng rồi mở lại vài lần trong ngày.', 'Lỗi mã ở bản mới, hết RAM, hoặc tệp dữ liệu đang kẹt.',
            ['Mở màn Dự án, bấm Mở lại.', 'Vẫn hỏng thì xem Sổ lỗi quanh giờ dừng.', 'Mới lên bản thì về bản trước ở thẻ Lịch sử Golive.'],
            ['Sửa lỗi gây dừng và thêm phép kiểm cho đúng tình huống đó.'],
            'Đừng nhập lại đơn vào chỗ khác trong lúc chờ: mở lại xong dễ trùng.', 'du-an'),
    'web': ('Không mở được trang CRM', 'Chương trình trông bên ngoài báo hỏi mà không thấy trả lời.', 'Trung tâm bận hết chỗ hoặc đang mở lại.',
            ['Chờ năm phút: chương trình trông tự mở lại khi hỏi liền nhiều lần không thấy trả lời.', 'Vẫn chưa được thì gọi kỹ thuật xem dịch vụ trên máy chủ.'],
            ['Tìm đường chiếm nhiều thời gian nhất ngay trước lúc dừng rồi sửa.', 'Việc lâu chuyển sang chạy nền, không bắt người mở trang chờ.'],
            'Đừng bảo mọi người bấm tải lại liên tục: dồn thêm lượt vào lúc máy đang nghẽn.', 'suc-khoe'),
    'loi': ('Nhiều lượt mở bị hỏng', 'Sổ lỗi có lỗi mới, nhiều người gặp cùng lúc.', 'Bản mới có lỗi, hoặc nơi khác như Pancake, Facebook trả lời lạ.',
            ['Mở Sổ lỗi, xem lỗi nhiều người gặp nhất.', 'Lỗi bắt đầu ngay sau khi lên bản thì về bản trước ở thẻ Lịch sử Golive.'],
            ['Sửa đúng chỗ, thêm phép kiểm dựng lại lỗi đó để không quay lại.'],
            'Đừng đánh dấu Đã sửa khi chưa lên bản vá: lỗi quay lại sẽ thành Tái phát.', 'so-loi'),
    'lap': ('Một chỗ bị gọi dồn, nghi lặp không dừng', 'Số lượt một giờ gấp nhiều lần ngày thường.', 'Trang tự gọi lại ngay khi hỏng, hoặc hai nơi gọi lẫn nhau. Mỗi lượt giữ một chỗ xử lý nên máy nghẽn dần.',
            ['Nhờ người đang mở màn đó đóng thẻ trình duyệt, xem số lượt có giảm không.', 'Bấm Tăng tốc ở thẻ Tình trạng để trả lời nhanh hơn.'],
            ['Gọi hỏng thì giãn dần rồi dừng, không gọi lại ngay.', 'Nhiều người hỏi cùng một số thì máy chủ chỉ tính một lần.', 'Chặn số lần gọi mỗi phút của một người ở đường đó.'],
            'Đừng nâng máy chủ trước khi tìm ra vòng lặp: máy mạnh hơn thì lặp nhanh hơn.', 'suc-khoe'),
    'tep': ('Mở quá nhiều tệp cùng lúc', 'Số tệp đang mở tăng đều mà không xuống.', 'Có chỗ mở tệp, mở kết nối mà không đóng.',
            ['Mở lại riêng dự án đó ở màn Dự án.'], ['Tìm chỗ không đóng tệp ở chương trình tăng đều.'], 'Đừng chỉ nâng mức tối đa: chậm lại chứ không hết.', 'du-an'),
    'mk': ('Có người dò mật khẩu', 'Sai mật khẩu nhiều lần trong một giờ, từ nơi lạ.', 'Mật khẩu yếu hoặc trùng nơi khác bị lộ, máy lạ thử lần lượt.',
           ['Mở nhóm Bảo mật ở thẻ Tình trạng, xem thử vào tài khoản nào.', 'Đặt lại mật khẩu tài khoản đó, mọi máy đang vào sẽ bị đăng xuất.'], ['Khóa tài khoản không ai dùng, giữ ít người có toàn quyền.'], 'Đừng gửi mật khẩu mới qua nhóm chat.', 'nhan-su'),
    'sao': ('Sao lưu không chạy', 'Bản mới nhất quá một ngày.', 'Ổ đĩa đầy hoặc dự án đang tắt.', ['Kiểm ổ còn chỗ, mở lại dự án để nó tự sao lưu.', 'Bấm Kiểm lại ở thẻ Tình trạng để thử mở bản vừa tạo.'],
            ['Nối Google Drive để luôn có một bản ở ngoài máy chủ.'], 'Đừng lên bản mới khi chưa có bản sao trong ngày.', 'cai-dat-ht?muc=sl'),
    'hong': ('Dữ liệu một dự án bị hỏng', 'Lần thử mở hằng ngày báo sai.', 'Mất điện giữa lúc ghi, ổ đĩa lỗi.', ['Dừng nhập liệu ở dự án đó ngay.', 'Gọi kỹ thuật chép lại bản sao tốt gần nhất.'],
             ['Giữ thêm bản sao ở ngoài máy chủ, thử mở lại mỗi tuần.'], 'Đừng chép đè khi chưa giữ riêng tệp đang hỏng: có thể còn cứu được đơn mới.', 'cai-dat-ht?muc=sl'),
    'ssl': ('Chứng chỉ https sắp hết hạn', 'Còn dưới 20 ngày mà chưa tự gia hạn.', 'Máy chủ web chưa gia hạn được.', ['Nhờ kỹ thuật xem dịch vụ web và gia hạn tay.'], ['Kiểm việc tự gia hạn sau mỗi lần đổi tên miền.'],
            'Đừng bảo mọi người bấm bỏ qua cảnh báo của trình duyệt.', 'suc-khoe'),
    'ma': ('Tệp phần mềm bị sửa ngoài lần cập nhật', 'Mã trên máy chủ khác bản đã lên.', 'Có người sửa thẳng trên máy chủ, hoặc máy bị xâm nhập.', ['Gọi kỹ thuật ngay, đổi khóa vào máy chủ.', 'Đưa lại bản đang chạy từ GitHub.'],
           ['Mọi thay đổi đi qua GitHub và bộ kiểm.'], 'Đừng xóa tệp lạ trước khi giữ lại một bản để tra.', 'suc-khoe')}
CUNG = {'ram_tang': 'ram', 'inode': 'dia', 'sap': 'web', 'su_co': 'loi'}  # loại dùng chung phương án


def cua(loai):
    ten, som, goc, a, b, dung, man = PA[CUNG.get(loai, loai) if CUNG.get(loai, loai) in PA else 'loi']
    return dict(ten=ten, som=som, goc=goc, a=a, b=b, dung=dung, man=man)
