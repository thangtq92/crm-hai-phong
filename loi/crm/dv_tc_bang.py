"""Bảng chuỗi bước của Trợ lý chuyên môn: agent nào nối agent nào, dừng ở cổng duyệt nào. Chỉ có dữ liệu, không nạp tệp nào khác.

Mã vai là mã skill trong dự án. Cổng phải khớp CONG của đội ở Trung tâm (doi_marketing.py, doi_media.py, doi_quang_cao.py); hai bên không nạp được nhau nên trung_tam/kiem/chuoi_khop_kiem.py so giúp. Đổi một bên là phải đổi bên kia."""
TRAN = 6  # số lượt tối đa của một chuỗi
# buoc: (mã vai, tên bước, số cổng đứng ngay sau bước này, 0 là không có). truong: nhắc Leader thì chạy từ đầu. bai: bước có bài đem vào Lịch nội dung khi qua cổng cuối. tra: bước làm ra thứ được duyệt ở cổng cuối, đứng ngay trước bước soát; bị trả lại thì làm lại từ đây
CHUOI = {
    'mkt': dict(ten='Viết bài', truong='mkt-truong', bai='mkt-bien-tap', tra='mkt-bien-tap', cong={1: 'Duyệt kế hoạch', 2: 'Duyệt bài'},
                buoc=(('mkt-nghien-cuu', 'Nghiên cứu', 0), ('mkt-chien-luoc', 'Chiến lược', 1), ('mkt-bien-tap', 'Biên tập', 0), ('mkt-kiem-duyet', 'Kiểm duyệt', 2))),
    'media': dict(ten='Chuẩn bị video', truong='media-truong', bai='', tra='media-dung-phim', cong={1: 'Duyệt kịch bản và chi phí', 2: 'Duyệt video'},
                  buoc=(('media-soi-kenh', 'Soi kênh', 0), ('media-bien-kich', 'Biên kịch', 1), ('media-dao-dien', 'Đạo diễn', 0), ('media-dung-phim', 'Dựng phim', 0), ('media-kiem-hinh', 'Kiểm hình', 2))),
    'qc': dict(ten='Chuẩn bị quảng cáo', truong='qc-truong', bai='', tra='qc-mau', cong={1: 'Duyệt kế hoạch và tiền', 2: 'Duyệt mẫu rồi mới bật'},
               buoc=(('qc-chon-hang', 'Chọn hàng', 0), ('qc-ke-hoach', 'Kế hoạch', 1), ('qc-mau', 'Mẫu, câu chữ', 0), ('qc-soat', 'Soát', 2))),
}


def cua(ma):
    """(mã chuỗi, bước bắt đầu) khi chạy cả chuỗi từ vai này, None nếu vai không nằm trong chuỗi hoặc là bước cuối. Chọn vai ở giữa thì chạy từ vai đó."""
    for k, c in CHUOI.items():
        ds = [b[0] for b in c['buoc']]
        if ma == c['truong']:
            return k, 0
        if ma in ds[:-1]:
            return k, ds.index(ma)
    return None
