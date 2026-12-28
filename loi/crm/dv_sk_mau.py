"""Sáu skill mẫu để bấm thêm vào dự án (dv_skill.them_mau). Đây là điểm bắt đầu: thêm vào là nháp, dùng thử trên việc thật rồi mới bật.
Mỗi dòng trong vao, buoc, ra, kiem là một mục riêng. mc: khóa các phần Master Context cần, xem dv_mc.PHAN."""


def _(ten, nhom, khi, khong, vao, buoc, ra, kiem, mc, duyet=1):
    return dict(ten=ten, nhom=nhom, khi=khi, khong=khong, vao='\n'.join(vao), buoc='\n'.join(buoc), ra='\n'.join(ra), kiem='\n'.join(kiem), mc=mc, duyet=duyet)


MAU = {
    'bai': _('Viết bài cho một kênh', 'Nội dung', 'Cần một bài đăng cho đúng một kênh, một nhóm người đọc, một mục đích',
             'Bài gửi cho một khách hàng cụ thể, bài có giá hoặc cam kết, bài kỹ thuật chưa có người chuyên môn duyệt',
             ['Kênh đăng và khổ bài', 'Viết cho ai đọc, họ đang ở bước nào: mới biết, đang so sánh, sắp mua', 'Một ý chính muốn người đọc nhớ', 'Bằng chứng được phép dùng cho ý đó', 'Việc muốn người đọc làm sau khi đọc'],
             ['Viết lại đề bài trong hai câu: cho ai, để họ làm gì. Thiếu thì hỏi, không đoán', 'Chọn một ý chính và một bằng chứng đỡ ý đó', 'Đưa ra ba câu mở đầu khác nhau hẳn về cách tiếp cận, chọn một, nói vì sao', 'Viết thân bài theo ý chính, mỗi đoạn một ý', 'Kết bằng một việc duy nhất người đọc cần làm'],
             ['Một bản hoàn chỉnh dùng đăng được', 'Hai câu mở đầu dự phòng', 'Gợi ý hình hoặc cảnh quay đi kèm, một câu', 'Danh sách câu nói về doanh nghiệp và nguồn của từng câu'],
             ['Bỏ tên thương hiệu đi, bài này có đúng với bất kỳ đối thủ nào không? Nếu có thì viết lại', 'Mỗi con số, tên dự án đều có trong phần sự thật đã chốt', 'Không có câu cấm, không có từ tuyệt đối thiếu tài liệu chứng minh', 'Chỉ có một lời kêu gọi', 'Đọc thành tiếng không vấp'],
             'dn,khach,van_de,dinh_vi,thong_diep,bang_chung,giong,phap_ly'),
    'brief': _('Viết brief thiết kế', 'Thiết kế', 'Cần giao một ấn phẩm hình ảnh cho người thiết kế hoặc đơn vị ngoài',
               'Chưa chốt chữ trên ấn phẩm, hoặc việc chỉ là đổi kích thước một mẫu đã duyệt',
               ['Ấn phẩm gì, dùng ở đâu, kích thước, định dạng nộp', 'Chữ cuối cùng sẽ nằm trên ấn phẩm', 'Link bộ nhận diện, ảnh gốc được phép dùng', 'Hạn nộp bản đầu, hạn chốt, ai duyệt'],
               ['Nêu mục đích: người xem nhìn trong ba giây thì hiểu gì, làm gì', 'Xếp thứ tự thông tin: nhìn thấy gì trước, sau, cuối', 'Ghi phần bắt buộc giữ và phần được tự do', 'Mô tả cảm giác mong muốn bằng việc nhìn thấy được, không dùng từ chung như sang, đẹp', 'Ghi rõ điều không làm'],
               ['Brief một trang: mục đích, người xem, thứ tự thông tin, chữ, kích thước, tài liệu kèm, hạn, tiêu chí nghiệm thu', 'Danh sách tài liệu còn thiếu và ai phải đưa'],
               ['Người chưa biết dự án đọc xong làm được ngay không', 'Tiêu chí nghiệm thu trả lời được bằng có hoặc không', 'Đủ kích thước, định dạng, hạn', 'Ảnh có mặt người đã có đồng ý sử dụng'],
               'dn,khach,thong_diep,giong,phap_ly'),
    'tuan': _('Báo cáo tuần', 'Báo cáo', 'Cuối tuần, cần bản tóm tắt để khách ra quyết định',
              'Báo cáo tháng, quý có đối chiếu cam kết hợp đồng; hoặc số liệu của tuần chưa nhập',
              ['Việc xong, trễ, vướng trong tuần', 'Số liệu tuần này và tuần trước, kèm nơi lấy', 'Việc đang chờ khách trả lời', 'Kế hoạch tuần tới'],
              ['Rút ra một câu: tuần này gần đích hơn hay xa hơn, vì sao', 'Tách kết quả khỏi hoạt động. Đăng năm bài là hoạt động', 'Nêu điều chưa đạt trước, kèm nguyên nhân và cách xử lý', 'Liệt kê quyết định cần khách đưa ra, mỗi việc một hạn', 'Số nào chưa có thì ghi chưa đo được'],
              ['Một câu kết luận', 'Ba kết quả đáng chú ý, có số và nguồn', 'Điều chưa đạt và cách xử lý', 'Việc cần khách quyết, kèm hạn', 'Ba việc chính tuần tới'],
              ['Khách đọc trong hai phút là biết phải làm gì', 'Có ít nhất một chỉ số kết quả, không chỉ số đăng bài, số việc', 'Không có số nào thiếu nguồn', 'Không đổ lỗi cho khách, chỉ ghi việc đang chờ và từ ngày nào'],
              'dn,quy_trinh,chua_biet'),
    'doi_thu': _('Phân tích đối thủ', 'Nghiên cứu', 'Trước khi chốt định vị, thông điệp, gói bán, hoặc khi khách hay bị so với một bên khác',
                 'Cần số liệu thị phần, doanh thu mà không có nguồn công khai',
                 ['Tên hai tới bốn đối thủ và link công khai', 'Câu hỏi cần trả lời, ví dụ vì sao khách chọn họ', 'Lời khách nói khi so sánh, nếu có'],
                 ['Ghi điều nhìn thấy được trên trang công khai, kèm link và ngày xem', 'Tách điều thấy khỏi điều suy ra', 'Thêm hai lựa chọn hay bị quên: khách tự làm, khách chưa làm gì', 'So theo điều người mua quan tâm, không theo điều mình muốn khoe', 'Rút ra chỗ mình thật sự khác và bằng chứng'],
                 ['Bảng so sánh: hứa gì, cho ai, bằng chứng họ đưa, điểm yếu khách hay kêu', 'Hai khoảng trống mình đủ sức chiếm', 'Một điều đối thủ làm tốt hơn mình', 'Danh sách điều chưa kiểm được'],
                 ['Mỗi nhận định đều có link hoặc ghi rõ là suy đoán', 'Có ít nhất một điều bất lợi cho mình', 'Không chép nguyên văn nội dung của đối thủ', 'Không nói xấu, không dùng tin chưa kiểm'],
                 'dn,loi,khach,dinh_vi,doi_thu,bang_chung'),
    'thang': _('Lập kế hoạch tháng', 'Kế hoạch', 'Một tuần trước khi sang tháng mới',
               'Mục tiêu quý chưa chốt, hoặc chưa biết đội có bao nhiêu giờ',
               ['Mục tiêu quý và chỗ đang đứng', 'Kết quả tháng này: cái gì được, cái gì không', 'Giờ có được của từng người trong tháng', 'Mốc của khách: sự kiện, nghỉ lễ, ra mắt', 'Việc còn nợ từ tháng trước'],
               ['Chọn một ưu tiên lớn nhất, nói vì sao chọn nó mà không chọn việc khác', 'Suy ngược từ mục tiêu quý ra mốc của tháng', 'Liệt kê việc, mỗi việc một người làm, một hạn, một điều kiện xong', 'Cộng giờ, so với giờ đang có. Vượt thì cắt việc, không dồn', 'Ghi việc sẽ ngừng làm trong tháng', 'Nêu ba rủi ro lớn nhất và dấu hiệu nhận ra sớm'],
               ['Một câu ưu tiên của tháng', 'Bảng việc: tên, gắn mục tiêu nào, ai làm, hạn, xong khi nào, giờ', 'Danh sách ngừng làm', 'Việc cần khách đưa hoặc duyệt, kèm hạn', 'Ba rủi ro'],
               ['Việc nào cũng nối được với một mục tiêu, không nối được thì bỏ', 'Tổng giờ không vượt giờ đang có', 'Có ít nhất một việc ngừng làm', 'Việc phụ thuộc khách đều có hạn cho khách'],
               'dn,khach,dinh_vi,thong_diep,quy_trinh,chua_biet'),
    'nghiem_thu': _('Nghiệm thu nội dung', 'Kiểm duyệt', 'Trước khi gửi khách duyệt, hoặc khi nhận bài từ đơn vị ngoài',
                    'Thay cho người chuyên môn duyệt thông số kỹ thuật, pháp lý',
                    ['Bản nội dung cần soi, dán nguyên văn', 'Đề bài ban đầu', 'Kênh sẽ đăng'],
                    ['Đọc một lượt như người đọc lần đầu, ghi chỗ khó hiểu', 'Đối chiếu từng câu nói về doanh nghiệp với phần sự thật đã chốt', 'Soi câu cấm, từ tuyệt đối, cam kết, số không nguồn', 'So với đề bài: đúng người đọc, đúng ý chính, đúng lời kêu gọi chưa', 'Xếp lỗi theo mức: phải sửa mới được đăng, nên sửa, góp ý'],
                    ['Kết luận: đạt, sửa rồi đạt, hoặc làm lại', 'Bảng lỗi: câu nào, sai gì, mức nào, đề nghị sửa', 'Điều không tự kiểm được, cần ai xác nhận'],
                    ['Mỗi lỗi đều trích đúng câu trong bài', 'Đã tìm ít nhất ba lý do để KHÔNG duyệt trước khi kết luận đạt', 'Không viết lại cả bài thay người viết', 'Nói rõ phần nào chưa kiểm được'],
                    'dn,thong_diep,bang_chung,giong,phap_ly'),
}
