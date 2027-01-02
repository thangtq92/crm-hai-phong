"""Đo ô Tìm chức năng bằng câu nhân viên hay hỏi (tim_chi_muc.py), gõ có dấu và gõ không dấu. Câu nào còn trượt thì ghi ở TRUOT, không giấu: bớt được thì xóa khỏi đó, thêm vào là bộ này báo hỏng.
Chạy: python3 -X utf8 -B trung_tam/kiem/tim_cau_kiem.py. Thêm chữ xem để in câu trượt kèm bốn màn đứng đầu."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ns_da_that  # noqa: E402,F401  dựng sẵn bảng màn nếu chưa có
from ns_chung import GOC  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import nen, tim_chi_muc as T  # noqa: E402

# Nhóm: [(câu, các màn đúng)]. Nhóm cuoi chưa từng dùng để chỉnh chữ hay gõ nên là số đo sát thật nhất
CAU = {
    'nguoi_kiem': (
        ('em muốn xin về sớm', 'don-tu'),
        ('hôm nay tôi phải gọi cho ai', 'viec'),
        ('xem hoa hồng của tôi', 'phieu-luong thu-hang'),
        ('chấm công hôm nay của cả nhóm', 'bang-cong'),
        ('thêm người mới vào công ty', 'nhan-vien nhan-su'),
        ('khóa tài khoản người đã nghỉ việc', 'nhan-su'),
        ('hợp đồng lao động sắp hết hạn', 'nhan-vien'),
        ('công ty lãi hay lỗ', 'tong-quan'),
        ('đơn hàng hôm nay', 'don'),
        ('xuất excel danh sách khách', 'khach'),
        ('tỷ lệ chốt đơn của sale', 'bao-cao'),
        ('xem lỗi của hệ thống', 'so-loi'),
    ),
    'them_1': (
        ('quên mật khẩu đăng nhập thì đổi ở đâu', 'trang-toi cai-dat-ht nhan-su'),
        ('tháng này tôi được bao nhiêu tiền lương', 'phieu-luong'),
        ('xin làm thêm giờ tối nay', 'don-tu'),
        ('khách nào lâu rồi chưa mua lại', 'cham-lai-khach-hang khai-thac khach'),
        ('mã nào sắp hết hàng', 'pos-kho'),
        ('đơn nào đang bị hoàn về', 'pos-hoan hoan-hang'),
        ('ai bán được nhiều nhất tháng này', 'bao-cao thu-hang'),
        ('nhắn tin cho đồng nghiệp', 'chat-nb'),
        ('hôm qua tôi quên chấm công', 'cham-cong don-tu'),
        ('tạo chương trình giảm giá', 'san-pham cai-dat'),
        ('quảng cáo tốn bao nhiêu tiền rồi', 'mkt-quang-cao ads-pos phong-quang-cao'),
        ('phần mềm bị treo thì báo cho ai', 'yeu-cau so-loi'),
        ('xem lại ai đã sửa dữ liệu', 'nhat-ky cai-dat'),
        ('kế hoạch đăng bài tuần tới', 'lich-noi-dung mkt-noi-dung'),
        ('khách phàn nàn về hàng lỗi', 'so-khieu-nai'),
        ('thêm sản phẩm mới bán', 'san-pham'),
        ('nối page facebook vào crm', 'ket-noi khoa-ket-noi cai-dat-ht'),
        ('giao việc cho nhân viên trong phòng', 'muc-tieu gui-tb'),
        ('nhân viên mới vào làm cần ký hợp đồng', 'nhan-vien'),
        ('tháng này công ty thu được bao nhiêu', 'tong-quan'),
    ),
    'them_2': (
        ('đổi ảnh đại diện của tôi', 'trang-toi ho-so-toi'),
        ('xem tháng này nghỉ mấy ngày phép', 'don-tu bang-cong'),
        ('ai đang đứng đầu bảng xếp hạng', 'thu-hang'),
        ('lịch hẹn gọi lại khách ngày mai', 'lich'),
        ('đơn bị kẹt giao mãi không được', 'don pos-hoan'),
        ('tỉnh nào mua nhiều nhất', 'ban-do'),
        ('kịch bản nói chuyện với khách', 'tro-ly'),
        ('bàn giao khách cho ca sau', 'ban-giao'),
        ('sản phẩm nào bán chạy nhất', 'bao-cao san-pham'),
        ('chia đều khách cũ cho nhân viên', 'chia-khach'),
        ('báo giá gửi cho khách công ty', 'kinh-doanh'),
        ('biên bản cuộc họp hôm qua', 'cuoc-hop'),
        ('đổi màu và logo của dự án', 'cai-dat'),
        ('cấp quyền cho người mới vào dự án', 'nhan-su cai-dat'),
        ('máy chủ có đang chậm không', 'suc-khoe'),
        ('khách để lại số ở trang landing', 'khach-web phong-marketing'),
        ('bài nào đang chờ duyệt', 'cho-duyet'),
        ('đặt làm ảnh quảng cáo', 'an-pham phong-marketing phong-media'),
        ('nhân viên nào đi trễ nhiều', 'bang-cong'),
        ('mỗi đơn lời được bao nhiêu', 'lai-that'),
    ),
    'them_3': (
        ('xem phiếu lương tháng trước', 'phieu-luong'),
        ('đổi lịch làm việc của nhân viên', 'xep-ca cham-cong'),
        ('hàng trong kho còn bao nhiêu', 'pos-kho'),
        ('khách mới nhắn tin chưa ai trả lời', 'tin-nhan'),
        ('so sánh doanh thu với tháng trước', 'bao-cao tong-quan dashboard'),
        ('duyệt đơn xin nghỉ của nhân viên', 'don-tu'),
        ('xem điểm của tôi tháng này', 'thu-hang'),
        ('bật tắt dự án', 'du-an'),
        ('sao lưu dữ liệu lên google drive', 'cai-dat-ht cai-dat'),
        ('tắt thông báo làm phiền', 'cai-dat-ht thong-bao'),
        ('gửi thông báo cho toàn công ty', 'gui-tb'),
        ('chi phí mỗi việc AI làm', 'phong-lap-trinh'),
        ('khách thuê sắp hết hạn gói', 'khach-thue'),
        ('xem hồ sơ nhân viên', 'nhan-vien'),
        ('video đang làm tới đâu', 'phong-media'),
        ('chiến dịch nào nên tắt', 'dao-ads phong-quang-cao'),
        ('hợp đồng với khách đã thu bao nhiêu tiền', 'hop-dong'),
        ('rủi ro của dự án', 'rui-ro'),
        ('viết kịch bản video', 'phong-media san-xuat'),
        ('thêm nhân viên vào nhóm chat', 'chat-nb'),
    ),
    'cuoi': (
        ('tôi muốn báo ốm hôm nay', 'don-tu'),
        ('xem đơn của khách vừa đặt', 'don'),
        ('số điện thoại của khách ở đâu', 'khach'),
        ('đơn hàng gửi lỗi sang pos', 'dong-bo pos-doi-chieu'),
        ('cuộc gọi của nhân viên được mấy điểm', 'cham-diem'),
        ('nhập tồn kho hàng mới về', 'pos-kho'),
        ('doanh số từng nhân viên', 'bao-cao thu-hang'),
        ('việc tôi được giao hôm nay', 'muc-tieu trang-toi'),
        ('tài khoản facebook hết hạn token', 'khoa-ket-noi ket-noi cai-dat-ht'),
        ('hoa hồng cho cộng tác viên', 'gioi-thieu'),
        ('khách mua lần đầu tới lần hai', 'khai-thac tien-trinh cham-lai-khach-hang'),
        ('mục tiêu quý này', 'muc-tieu'),
        ('tải báo cáo tuần của dự án', 'bao-cao-tuan'),
        ('website có bị chậm không', 'website'),
        ('bài đăng linkedin của sếp', 'kenh-lanh-dao'),
        ('đổi vai trò nhân viên', 'nhan-su cai-dat'),
        ('hàng nào khách trả lại nhiều', 'hoan-hang pos-hoan'),
        ('ai chưa chấm công', 'bang-cong cham-cong'),
        ('tạo combo bán kèm', 'san-pham'),
        ('nhật ký đăng nhập của nhân viên', 'nhat-ky'),
    ),
}
TRUOT = {'báo giá gửi cho khách công ty', 'video đang làm tới đâu', 'tôi muốn báo ốm hôm nay', 'xem đơn của khách vừa đặt', 'đơn hàng gửi lỗi sang pos', 'doanh số từng nhân viên',
         'tài khoản facebook hết hạn token', 'hàng nào khách trả lại nhiều'}  # đo ngày 02/01/2027, có dấu hay không dấu đều trượt như nhau


def truot(doi):
    """{câu: bốn màn đứng đầu} của những câu mà màn đầu tiên không đúng."""
    ra = {}
    for ds in CAU.values():
        for c, m in ds:
            r = [e['man'] for _, e in T.tim(doi(c))[:4]]
            if not r or r[0] not in m.split():
                ra[c] = r
    return ra


sai, tong, xem = [], sum(map(len, CAU.values())), 'xem' in sys.argv
for ten, doi in (('gõ có dấu', str), ('gõ không dấu', nen.khong_dau)):
    t = truot(doi)
    print(f'  {ten}: {tong - len(t)}/{tong} câu đúng màn ở dòng đầu;', ', '.join(f'{n} {sum(c not in t for c, _ in ds)}/{len(ds)}' for n, ds in CAU.items()))
    if xem:
        for c, r in t.items():
            print('    trượt:', c, r)
    if moi := set(t) - TRUOT:
        sai.append(f'{ten}: trượt thêm {sorted(moi)}')
    if het := TRUOT - set(t):
        sai.append(f'{ten}: đã đúng rồi, xóa khỏi danh sách trượt {sorted(het)}')
for x in sai:
    print('  SAI  ', x)
print(f"tim_cau_kiem.py: {2 - len({x.split(':')[0] for x in sai})}/2 đạt")
sys.exit(1 if sai else 0)
