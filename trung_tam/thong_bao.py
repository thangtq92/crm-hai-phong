"""Thông báo tới từng tài khoản. Nơi khác chỉ cần gọi bao(loai, [id tài khoản], tiêu đề, ...); gọi SAU khi ra khỏi ghi() của mình.

Tin không ghi tên, số điện thoại khách, không ghi số tiền lương. Hỏng phần này thì việc chính vẫn chạy: bao() và xong() nuốt lỗi, chỉ ghi sổ lỗi.
Thêm loại mới: thêm một dòng vào LOAI, thêm luật "ai nhận được" vào nhan_duoc(), rồi gọi bao(). Cách nhận, luật chung, chuông tự có."""
import datetime as dt
import logging
import os
import re
import threading
import time

from . import cai_dat_ht, day_may, gio_nghi, nen
from .nen import Loi, bay_gio, ghi, lui_ngay, nhat_ky, one, route, rows, so_nguyen

NHIP = float(os.environ.get('HP_TB_NHIP') or 60)
IM_LAU = 900  # giây: quá ngần này không thấy vòng nền sang lượt mới thì coi là đã dừng
_song = {'luc': 0.0, 'hong': set()}  # lúc bắt đầu lượt gần nhất, các việc nền lỗi ở lần chạy gần nhất
MUC = ('gap', 'lam', 'biet')
# khóa: (nhóm, tên, giải thích, icon, màu, mức, ai nhận, bắt buộc: 0 tùy, 1 bắt buộc nhưng Chủ đổi được, 2 luôn bắt buộc)
LOAI = {
    # Tin của dự án: dự án tính, tin_du_an.py đưa vào chuông
    'khach_moi': ('Khách và đơn', 'Khách mới được chia cho bạn', 'Gộp nếu nhận nhiều khách cùng lúc', 'khach', 'xanh', 'lam', 'Sale được chia khách', 0),
    'khach_web': ('Khách và đơn', 'Khách mới từ landing', 'Khách vừa để lại thông tin ở trang giới thiệu, hoặc bạn được giao một khách', 'khach', 'vang', 'gap', 'Người nhận của từng nơi nhận', 0),
    'toi_gio': ('Khách và đơn', 'Tới giờ gọi, việc quá hạn', 'Nhắc trước 10 phút theo giờ hẹn, và một tin đầu ngày', 'goi', 'vang', 'lam', 'Người giữ việc', 0),
    'don_vuong': ('Khách và đơn', 'Đơn giao lỗi, đang chuyển hoàn', 'Gọi cứu đơn càng sớm càng tốt', 'lui', 'do', 'gap', 'Sale của khách, quản lý dự án', 0),
    'cuu_tre': ('Khách và đơn', 'Đơn giao lỗi chưa ai gọi', 'Quá 2 giờ làm việc mà chưa ai liên hệ khách. Ngoài giờ làm thì tính từ đầu ca sau', 'lui', 'do', 'gap', 'Người có quyền chia khách', 0),
    'hang_ve': ('Khách và đơn', 'Hàng khách chờ đã về', 'Gọi theo thứ tự ai chờ trước', 'kho', 'tot', 'lam', 'Người phụ trách khách', 0),
    'khong_sang': ('Khách và đơn', 'Đơn chưa sang được POS Cake', 'POS Cake hoặc hãng vận chuyển báo lỗi', 'canh', 'do', 'gap', 'Người lên đơn', 0),
    'pos_lech': ('Khách và đơn', 'Đơn lệch với POS Cake để lâu', 'Quá 2 ngày chưa xử lý xong, mỗi ngày nhiều nhất một tin', 'hai_ben', 'vang', 'lam', 'Người xem được số cả đội và sửa được', 0),
    'chua_nhan': ('Khách và đơn', 'Khách chưa có ai nhận', 'Khách mới chờ quá 15 phút', 'khach', 'vang', 'lam', 'Người có quyền chia khách', 0),
    'cho_tra_loi': ('Khách và đơn', 'Khách nhắn chưa ai trả lời', 'Chờ quá 5 phút trong giờ làm, chỉ báo người đang trong ca', 'chat', 'vang', 'gap', 'Người phụ trách khách, người đang trong ca', 0),
    'cho_lau': ('Khách và đơn', 'Khách nhắn chờ quá lâu', 'Quá 15 phút trong giờ làm mà chưa ai trả lời', 'chat', 'do', 'gap', 'Người có quyền chia khách', 0),
    'ban_giao': ('Khách và đơn', 'Phiếu bàn giao ca', 'Có phiếu chờ bạn nhận, hoặc phiếu bạn giao bị từ chối', 'hai_chieu', 'vang', 'lam', 'Người nhận ca, người giao ca', 0),
    'loi_lo': ('Khách và đơn', 'Nhiều khách cùng báo một lỗi', 'Từ 3 khách cùng sản phẩm, cùng loại lỗi trong 7 ngày', 'canh', 'do', 'gap', 'Người kết thúc được sự cố và xem cả đội', 0),
    'phieu_cham': ('Khách và đơn', 'Có phiếu chấm cuộc gọi mới', '', 'diem', 'xanh', 'biet', 'Sale được chấm', 0),
    'camp': ('Quảng cáo', 'Camp nên tắt, camp đừng tắt vội', 'Tính lại mỗi khi có số mới', 'canh', 'do', 'gap', 'Người có quyền Tăng, tắt, lên camp', 0),
    'khoa_fb': ('Quảng cáo', 'Khóa Facebook hỏng, chạm giới hạn', 'Số quảng cáo ngừng cập nhật', 'khoa', 'do', 'gap', 'Người chạy quảng cáo, Chủ hệ thống', 0),
    'nhan_ban': ('Quảng cáo', 'Nhân bản, lên camp xong hoặc hỏng', '', 'loa', 'xanh', 'biet', 'Người bấm lệnh', 0),
    'viec_moi': ('Việc được giao', 'Có việc mới giao cho bạn', 'Cả khi việc đổi hạn', 'viec', 'xanh', 'lam', 'Người được giao', 0),
    'viec_han': ('Việc được giao', 'Việc sắp tới hạn, trễ hạn', 'Một tin mỗi sáng ngày làm việc', 'dong_ho', 'vang', 'lam', 'Người được giao', 0),
    'viec_kq': ('Việc được giao', 'Việc được duyệt, bị trả lại, bị hủy', '', 'xong', 'tot', 'lam', 'Người được giao', 0),
    'viec_duyet': ('Việc được giao', 'Có việc chờ bạn duyệt', '', 'viec', 'vang', 'lam', 'Người giao việc, quản lý trực tiếp', 0),
    'viec_cham': ('Việc được giao', 'Chưa phản hồi việc được giao', 'Nhắc 10 phút trước khi hết hạn phản hồi và khi quá hạn', 'dong_ho', 'do', 'gap', 'Người được giao, người giao việc', 1),
    'mt_ra': ('Mục tiêu', 'Quá hạn rà mục tiêu tuần này', 'Mỗi tuần nhiều nhất một tin, gộp mọi mục tiêu bạn đứng tên', 'dich', 'vang', 'lam', 'Người chịu trách nhiệm mục tiêu', 0),
    'mt_duyet': ('Mục tiêu', 'Có đề xuất mục tiêu chờ bạn duyệt', '', 'dich', 'vang', 'lam', 'Chủ hệ thống, Giám đốc', 0),
    'mt_tin': ('Mục tiêu', 'Mục tiêu mới của bạn, đề xuất được duyệt, có người báo đỏ', '', 'dich', 'xanh', 'lam', 'Người đứng tên, người đề xuất, quản lý trực tiếp', 0),
    'noi_chuyen': ('Việc được giao', 'Lịch nói chuyện riêng với quản lý, nhân viên', 'Khi hẹn, khi dời và sáng ngày hẹn. Không bao giờ kèm ghi chú', 'chat', 'xanh', 'lam', 'Hai người trong buổi hẹn', 0),
    'hoi_dap': ('Việc được giao', 'Hỏi lại, trả lời, xin lùi hạn', 'Về việc hoặc tin bạn gửi, bạn nhận', 'chat', 'xanh', 'lam', 'Người giao và người làm', 1),
    'gui_cham': ('Việc được giao', 'Tin gấp bạn gửi còn người chưa xem', 'Sau 30 phút, trong giờ làm', 'canh', 'do', 'gap', 'Người gửi tin', 0),
    'tro_ly': ('Việc được giao', 'Trợ lý nhắc việc giữa chiều', 'Mỗi ngày làm việc nhiều nhất một tin, gộp việc trễ, chưa nhận, tới hạn, thiếu kết quả', 'viec', 'vang', 'lam', 'Người giữ việc, khi Trợ lý được bật', 0),
    'dv_duyet': ('Dự án dịch vụ', 'Hạng mục chờ bạn duyệt', 'Người làm vừa gửi kết quả', 'xong', 'vang', 'lam', 'Người duyệt của dự án', 0),
    'dv_khach': ('Dự án dịch vụ', 'Hạng mục chờ khách duyệt', 'Mỗi ngày nhắc lại nếu có hạng mục mới sang bước này', 'khach', 'vang', 'biet', 'Người ghi kết quả khách duyệt', 0),
    'dv_doi_tac': ('Dự án dịch vụ', 'Khách duyệt, nhắn, bổ sung ở cổng đối tác', 'Báo ngay khi khách bấm', 'khach', 'xanh', 'lam', 'Người giữ hạng mục, người gửi lời mời', 0),
    'dv_tre': ('Dự án dịch vụ', 'Hạng mục trễ hạn', '', 'canh', 'do', 'lam', 'Người lập kế hoạch dự án', 0),
    'dv_vuong': ('Dự án dịch vụ', 'Hạng mục đang vướng', 'Người làm báo vướng, cần người gỡ', 'canh', 'vang', 'lam', 'Người lập kế hoạch và người được nhờ gỡ', 0),
    'dv_cung': ('Dự án dịch vụ', 'Hạng mục bạn cùng làm', 'Khi được thêm vào, bị trả sửa, tới hạn. Người làm chính thì nhận phiếu giao việc', 'viec', 'xanh', 'lam', 'Người cùng làm', 0),
    'dv_bai': ('Dự án dịch vụ', 'Bài sắp đăng mà chưa duyệt, chưa ghi đã đăng', 'Mỗi ngày một lần, từ 2 ngày trước ngày đăng', 'lich', 'vang', 'lam', 'Người viết, người duyệt, người lập kế hoạch', 0),
    'dv_rr': ('Dự án dịch vụ', 'Rủi ro, vấn đề tới hạn xử lý', '', 'canh', 'do', 'lam', 'Người xử lý', 0),
    'dv_bh': ('Dự án dịch vụ', 'Bài học chờ duyệt, tới ngày hỏi lại', 'Sau 30 ngày hỏi người nhận việc đã đổi quy trình chưa', 'viec', 'vang', 'lam', 'Người viết, người duyệt, người nhận việc đổi', 0),
    'dv_tc': ('Dự án dịch vụ', 'Trợ lý chuyên môn: có bài chờ duyệt, lượt bị hỏng', 'Báo khi các luồng làm xong hoặc có luồng dừng giữa chừng', 'nao', 'vang', 'lam', 'Người gửi, người duyệt của dự án', 0),
    'nhac_ca': ('Nhân sự', 'Nhắc bắt đầu, kết thúc làm việc', 'Chỉ nhắc ngày bạn phải đi làm', 'dong_ho', 'vang', 'lam', 'Người phải chấm công', 0),
    'diem_danh': ('Nhân sự', 'Điểm danh trong ca, lỡ điểm danh', 'Mỗi ngày làm một lần, phải bấm Tôi có mặt trên máy tính', 'dong_ho', 'do', 'gap', 'Người phải chấm công', 1),
    'khong_dung': ('Nhân sự', 'Lâu không thao tác trên CRM', 'Trong ca, sau khi đã bấm Bắt đầu. Có thể kèm email của Nhân sự', 'dong_ho', 'do', 'gap', 'Người phải chấm công', 1),
    'don_kq': ('Nhân sự', 'Đơn từ của bạn được duyệt hoặc từ chối', '', 'xong', 'tot', 'biet', 'Người gửi đơn', 0),
    'don_cho': ('Nhân sự', 'Có đơn từ chờ bạn duyệt', '', 'lich', 'vang', 'lam', 'Quản lý trực tiếp, Quản trị nhân sự', 0),
    'diem': ('Nhân sự', 'Điểm và thứ hạng', 'Nhận xét, chốt điểm tháng, đề nghị xem lại, lên bậc, nhắc rà điểm', 'diem', 'xanh', 'lam', 'Người được chấm, người quản lý, Chủ hệ thống', 0),
    'nguoi_moi': ('Nhân sự', 'Đón người mới 30 ngày', 'Khi bạn là người mới, khi được nhờ đi kèm, khi người mới viết điều nên sửa', 'nguoi', 'xanh', 'lam', 'Người mới, người đi kèm, Quản trị nhân sự, Chủ hệ thống', 0),
    'phieu_luong': ('Nhân sự', 'Có phiếu lương mới', 'Không ghi số tiền trong thông báo', 'tien', 'tot', 'biet', 'Người có tên trong bảng lương', 0),
    'luong_cho': ('Nhân sự', 'Bảng lương chờ duyệt hoặc bị trả lại', '', 'tien', 'vang', 'lam', 'Giám đốc, Kế toán, Chủ hệ thống', 0),
    'hop_dong': ('Nhân sự', 'Hợp đồng, thử việc sắp hết hạn', 'Chỉ báo khi có người mới tới hạn', 'canh', 'vang', 'lam', 'Quản trị nhân sự, Chủ hệ thống', 0),
    'hoi_tham': ('Nhân sự', 'Kết quả hỏi thăm, nhắc đăng việc sẽ đổi', 'Không bao giờ báo ai đã trả lời', 'chat', 'vang', 'lam', 'Chủ hệ thống, Giám đốc', 0),
    'tom_tat': ('Tổng kết', 'Tóm tắt buổi sáng', 'Doanh số, đơn và việc còn lại của ngày làm trước', 'bieudo', 'xanh', 'biet', 'Quản lý dự án, Ban lãnh đạo, Chủ hệ thống', 0),
    'cho_ca': ('Tổng kết', 'Khách nhắn bị bỏ sót theo ca', 'Một tin mỗi ngày, sau khi ca cuối kết thúc', 'chat', 'xanh', 'biet', 'Người có quyền chia khách, Chủ hệ thống', 0),
    'bao_sang': ('Tổng kết', 'Báo cáo sáng: việc cần quyết', 'Từ 7:30 ngày làm việc, nhiều nhất 3 việc', 'bieudo', 'vang', 'lam', 'Chủ hệ thống, Giám đốc, khi Chủ hệ thống đã bật tự gửi', 0),
    'cuoi_ngay': ('Tổng kết', 'Báo cáo cuối ngày của Trợ lý', 'Việc xong, trễ, chờ duyệt, ai trong ca chưa mở CRM', 'bieudo', 'xanh', 'biet', 'Quản lý dự án, Ban lãnh đạo, Chủ hệ thống, khi Trợ lý được bật', 0),
    'dau_ca': ('Tổng kết', 'Tin tới lúc bạn nghỉ', 'Đầu ca báo gộp một lần các tin nội bộ đã để im ngoài ca', 'lich', 'xanh', 'lam', 'Người có tin để im', 2),  # không có trong nhan_duoc(): không có gì để chỉnh
    'pos_dung': ('Hệ thống', 'Đồng bộ POS Cake bị dừng', 'Quá 30 phút không lấy được đơn', 'lap', 'do', 'gap', 'Người giữ kết nối, Chủ hệ thống', 0),
    'tu_lam': ('Hệ thống', 'CRM ngừng tự làm một việc', 'Sai vượt ngưỡng nên việc đó về lại mức người bấm mới chạy', 'canh', 'do', 'gap', 'Quản lý dự án, Chủ hệ thống', 0),
    'nhac_ten': ('Chat nội bộ', 'Có người nhắc tên bạn', 'Chỉ báo ở chuông khi bạn không mở CRM', 'chat', 'xanh', 'lam', 'Người được nhắc tên', 0),
    'viec_chat': ('Chat nội bộ', 'Việc được giao trong chat', 'Lúc được giao, trước hạn 30 phút và khi tới hạn', 'viec', 'vang', 'lam', 'Người nhận việc, người giao', 0),
    'khen': ('Chat nội bộ', 'Có người khen bạn', 'Kèm giá trị công ty và câu họ viết', 'xong', 'tot', 'biet', 'Người được khen', 0),
    'yc_moi': ('Hệ thống', 'Nhân viên gửi yêu cầu vào Sổ yêu cầu', 'Góp ý, báo lỗi, đề xuất đang chờ duyệt', 'chep', 'vang', 'lam', 'Người giao việc cho Claude', 0),
    'yc_giao': ('Hệ thống', 'Việc đã giao mà đội chưa đọc', 'Việc tự về Chờ đội nhận, hoặc CRM chưa rõ đội đã đọc chưa', 'chep', 'vang', 'lam', 'Người giao việc cho Claude', 0),
    'yc_kq': ('Hệ thống', 'Yêu cầu của bạn được duyệt, không làm, đã xong', 'Kèm lý do khi không làm', 'chep', 'xanh', 'biet', 'Người gửi yêu cầu', 0),
    'ban_len': ('Hệ thống', 'Bản mới đổi phần bạn dùng', 'Mỗi bản nhiều nhất một tin, chỉ khi có màn bạn mở được vừa đổi', 'may', 'xanh', 'biet', 'Người mở được màn vừa đổi ở dự án đó', 0),
    'cong_ty': ('Hệ thống', 'Thông báo của công ty', 'Do quản trị gửi', 'loa', 'tia', 'lam', 'Người được chọn khi gửi', 2),
    'may_la': ('Hệ thống', 'Tài khoản đăng nhập ở máy lạ', '', 'khoa', 'do', 'gap', 'Chính người đó', 2),
    'he_thong': ('Hệ thống', 'Web dừng, sao lưu hỏng, máy chủ quá tải, lỗi mới', '', 'may', 'do', 'gap', 'Chủ hệ thống', 2),
}
# Loại gắn với một dự án: bật tắt, luật riêng, lọc theo từng dự án. Loại khác là của cả công ty. khach_web gồm nơi nhận không thuộc dự án nào nên ở ngoài
THEO_DA = {k for k, v in LOAI.items() if v[0] in ('Khách và đơn', 'Quảng cáo', 'Dự án dịch vụ') and k != 'khach_web'} | {'tom_tat', 'cho_ca', 'pos_dung', 'tu_lam', 'ban_len'}
CHI_CHU = {'khoa_fb', 'pos_dung', 'tu_lam', 'cho_ca'}  # cũng tới Chủ hệ thống: quản lý dự án không tắt hộ được
SCHEMA = """
-- gui: lúc gửi (luc đổi khi nhắc lại). nhan: lúc tới máy người nhận. xem: lúc hiện trong danh sách người đó mở. doc: đã đọc hoặc đã xử lý.
-- im: để im ngoài ca của người nhận, xem gio_nghi.py
-- khoa: chống báo hai lần cùng một việc. gop: tin chưa đọc cùng gop trong ít phút thì cộng dồn vào so. xac_nhan=1: phải bấm Đã đọc
CREATE TABLE IF NOT EXISTS tb_tin(
  id INTEGER PRIMARY KEY, tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), loai TEXT NOT NULL, muc TEXT NOT NULL, tieu TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '',
  duong TEXT NOT NULL DEFAULT '', nut TEXT NOT NULL DEFAULT '', noi TEXT NOT NULL DEFAULT '', gop TEXT NOT NULL DEFAULT '', khoa TEXT, so INTEGER NOT NULL DEFAULT 1,
  luc TEXT NOT NULL, doc TEXT NOT NULL DEFAULT '', xac_nhan INTEGER NOT NULL DEFAULT 0, ban_tin_id INTEGER, nhan TEXT NOT NULL DEFAULT '', xem TEXT NOT NULL DEFAULT '', gui TEXT NOT NULL DEFAULT '', im TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS tb_nguoi ON tb_tin(tai_khoan_id, luc);
CREATE INDEX IF NOT EXISTS tb_chua ON tb_tin(tai_khoan_id) WHERE doc='';
CREATE UNIQUE INDEX IF NOT EXISTS tb_khoa ON tb_tin(tai_khoan_id, khoa) WHERE khoa IS NOT NULL;
CREATE INDEX IF NOT EXISTS tb_ban ON tb_tin(ban_tin_id) WHERE ban_tin_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS tb_tat(tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), loai TEXT NOT NULL, PRIMARY KEY(tai_khoan_id, loai)) WITHOUT ROWID;
-- Tắt ở riêng một dự án; tb_tat là tắt ở mọi nơi
CREATE TABLE IF NOT EXISTS tb_tat_da(tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), ma TEXT NOT NULL, loai TEXT NOT NULL, PRIMARY KEY(tai_khoan_id, ma, loai)) WITHOUT ROWID;
-- gui_luc rỗng: đang hẹn giờ. pham_vi, chon: để tính lại người nhận đúng lúc gửi
CREATE TABLE IF NOT EXISTS tb_ban_tin(
  id INTEGER PRIMARY KEY, nguoi_gui INTEGER NOT NULL, pham_vi TEXT NOT NULL, chon TEXT NOT NULL, cho TEXT NOT NULL, tieu TEXT NOT NULL, nd TEXT NOT NULL, link TEXT NOT NULL,
  xac_nhan INTEGER NOT NULL, tao TEXT NOT NULL, hen TEXT NOT NULL, gui_luc TEXT NOT NULL DEFAULT '', nhac_luc TEXT NOT NULL DEFAULT '', bo INTEGER NOT NULL DEFAULT 0,
  kieu TEXT NOT NULL DEFAULT 'tin', muc TEXT NOT NULL DEFAULT '', lap TEXT NOT NULL DEFAULT '', viec TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS tb_mau(id INTEGER PRIMARY KEY, tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), ten TEXT NOT NULL, nd TEXT NOT NULL, UNIQUE(tai_khoan_id, ten));
-- kieu: hoi (hỏi lại, tra = câu trả lời) hoặc lui (xin lùi hạn tới han; xu: rỗng chờ, co, khong, thay = xin lại lần khác)
CREATE TABLE IF NOT EXISTS tb_hoi(
  id INTEGER PRIMARY KEY, viec_id INTEGER, ban_tin_id INTEGER, kieu TEXT NOT NULL, ai INTEGER NOT NULL, den INTEGER NOT NULL, nd TEXT NOT NULL, han TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL,
  tra TEXT NOT NULL DEFAULT '', tra_luc TEXT NOT NULL DEFAULT '', xu TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS tbh_viec ON tb_hoi(viec_id) WHERE viec_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS tbh_ai ON tb_hoi(ai, luc);
"""


def khoi_tao():
    from . import tin_du_an
    d = nen.db()
    d.executescript(SCHEMA)
    for bang, cot, kieu in [('tb_tin', c, "TEXT NOT NULL DEFAULT ''") for c in ('nhan', 'xem', 'gui', 'ma')] + [('tb_ban_tin', 'kieu', "TEXT NOT NULL DEFAULT 'tin'")] + [('tb_ban_tin', c, "TEXT NOT NULL DEFAULT ''") for c in ('muc', 'lap', 'viec')]:
        if cot not in {r['name'] for r in d.execute(f'PRAGMA table_info({bang})')}:  # dữ liệu tạo từ bản trước
            d.execute(f'ALTER TABLE {bang} ADD COLUMN {cot} {kieu}')
            if cot == 'ma':  # tin cũ: suy ra dự án từ đường mở
                for r in d.execute('SELECT ma FROM du_an').fetchall():
                    d.execute(f"UPDATE tb_tin SET ma=? WHERE duong GLOB ? AND loai IN({','.join('?' * len(THEO_DA))})", (r[0], f'/{r[0]}/*', *sorted(THEO_DA)))
    gio_nghi.khoi_tao(d)
    d.execute("UPDATE tb_tin SET gui=luc WHERE gui=''")
    d.execute("CREATE INDEX IF NOT EXISTS tb_viec ON tb_tin(gui) WHERE khoa GLOB 'viec-moi:*' OR ban_tin_id IS NOT NULL")
    tin_du_an.khoi_tao()


# ---------- Luật ----------
def luat(ma=''):
    """{loại: {muc, bat, bat_buoc}} sau khi ghép phần Chủ hệ thống đã đổi. ma: ghép thêm luật riêng của dự án đó; công ty đã tắt hoặc bắt buộc thì dự án không đổi ngược được."""
    doi = cai_dat_ht.lay()['luat']
    kq = {}
    for k, v in LOAI.items():
        r = {'muc': v[5], 'bat': True, 'bat_buoc': v[7] > 0} | doi.get(k, {})
        kq[k] = r | ({'bat': True, 'bat_buoc': True} if v[7] == 2 else {})
    for k, o in (cai_dat_ht.lay()['luat_da'].get(ma, {}) if ma else {}).items():
        if k in THEO_DA:
            r = kq[k]
            r['muc'], r['bat'] = o.get('muc', r['muc']), r['bat'] and (r['bat_buoc'] or o.get('bat', True))
    return kq


def ma_cua(loai, duong):
    """Tin này của dự án nào, theo đường mở '/<mã>/...'. '' là tin chung của công ty."""
    m = loai in THEO_DA and re.match(r'/([a-z][a-z0-9-]{1,30})/', duong)
    return m[1] if m and nen.db().execute('SELECT 1 FROM du_an WHERE ma=?', (m[1],)).fetchone() else ''


def nhan_duoc(u):
    """Các loại có thể tới tài khoản này, để màn Cách nhận không bày loại chẳng bao giờ có."""
    from . import ns_nen as N
    from . import bao_cao_sang, goi_thue, hoi_tham, loi_khen, nguoi_moi, so_yeu_cau, tin_du_an, tro_ly
    n, vai, da = N.cua(u), u['vai_he_thong'], tin_du_an.nhan_duoc(u['id'])
    if vai == 'chu' and nen.db().execute('SELECT 1 FROM tb_du_an').fetchone():
        da |= {'pos_dung'} | {k for k in ('khoa_fb', 'tu_lam', 'cho_ca') if nen.db().execute('SELECT 1 FROM tb_du_an WHERE nhan LIKE ?', (f'%"{k}"%',)).fetchone()}
    if vai in ('chu', 'lanh_dao') and nen.db().execute('SELECT 1 FROM du_an WHERE bat=1').fetchone():
        da |= {'tom_tat'} | ({'bao_sang'} if bao_cao_sang.cai()['muc'] == 'gui' else set())
    if da & {'dv_khach', 'dv_tre', 'dv_duyet'}:
        da.add('dv_doi_tac')
    if tro_ly.la_bat(u['id']):
        da |= {'tro_ly'} | ({'cuoi_ngay'} if vai in ('chu', 'lanh_dao') or 'tom_tat' in da else set())
    kq = [k for k in LOAI if k in da] + ['viec_moi', 'viec_han', 'viec_kq', 'viec_cham', 'hoi_dap', 'mt_ra', 'mt_tin']
    # người đang đứng giao một việc cần duyệt, như nhân viên báo chỗ vướng, cũng nhận tin chờ duyệt
    if vai in ('chu', 'lanh_dao') or n and N.cap_duoi(n['id']) or nen.db().execute('SELECT 1 FROM giao_viec WHERE bo=0 AND giao=? AND tt<3 AND ai<>giao AND duyet=1 LIMIT 1', (u['id'],)).fetchone():
        kq.append('viec_duyet')
    if vai in ('chu', 'lanh_dao'):
        kq += ['mt_duyet'] + (['hoi_tham'] if hoi_tham.bat() else [])
    if vai in ('chu', 'nhan_su', 'lanh_dao'):
        kq.append('gui_cham')
    if n and n['cham']:
        kq += ['nhac_ca', 'diem_danh', 'khong_dung']
    if n:
        kq += ['don_kq', 'noi_chuyen', 'diem']
    if N.la_hr(u) or n and N.cap_duoi(n['id']):
        kq.append('don_cho')
    if n:
        kq.append('phieu_luong')
    if N.la_hr(u) or n and nguoi_moi.co_ten(n['id']):
        kq.append('nguoi_moi')
    if vai in ('chu', 'lanh_dao', 'ke_toan'):
        kq.append('luong_cho')
    if not n and vai == 'chu':
        kq.append('diem')
    if N.la_hr(u):
        kq.append('hop_dong')
    return kq + ['nhac_ten', 'viec_chat'] + (['khen'] if loi_khen.bat() else []) + ([] if goi_thue.LA_KHACH else ['yc_kq', 'ban_len'] + ['yc_moi', 'yc_giao'] * so_yeu_cau.duoc_xem(u)) + ['cong_ty', 'may_la'] + (['he_thong'] if vai == 'chu' else [])


# ---------- Phát tin ----------
def bao(loai, ai, tieu, nd='', duong='', nut='', noi='', gop='', nhieu='', khoa=None, xac_nhan=False, ban_tin=None, cong=1, giu_nd=False, muc=''):
    """Báo cho các tài khoản `ai`. gop + nhieu ('{n} đơn từ chờ duyệt'): cộng dồn với tin chưa đọc cùng gop, mỗi lần thêm `cong`; giu_nd: gộp rồi vẫn giữ nội dung. khoa: mỗi người chỉ nhận một lần. muc: đặt riêng cho tin này, trống thì theo luật của loại.
    duong: 'don-tu?tab=duyet' (màn Trung tâm), '/msmile/#don' hoặc https://. Trả số người nhận. Không bao giờ ném lỗi."""
    try:
        return _bao(loai, ai, tieu, nd, duong, nut, noi, gop, nhieu, khoa, xac_nhan, ban_tin, cong, giu_nd, muc)
    except Exception:  # noqa: BLE001 - thông báo hỏng không được làm hỏng việc chính
        logging.exception('Không gửi được thông báo %s', loai)
        return 0


def _bao(loai, ai, tieu, nd, duong, nut, noi, gop, nhieu, khoa, xac_nhan, ban_tin, cong, giu_nd, muc):
    ma = ma_cua(loai, duong)
    r, ai = luat(ma)[loai], sorted({int(i) for i in ai if i})
    if not r['bat'] or not ai:
        return 0
    so, toi, muc = 0, [], muc or r['muc']
    nghi = gio_nghi.im_voi(ai, loai, muc, khoa)  # ngoài ca: tin vẫn vào chuông, chỉ không kêu tới đầu ca sau
    with ghi() as d:
        o = ','.join('?' * len(ai))
        con = [i[0] for i in d.execute(f'SELECT id FROM tai_khoan WHERE hoat_dong=1 AND id IN({o})', ai)]
        tat = set() if r['bat_buoc'] else {i[0] for i in d.execute(f'SELECT tai_khoan_id FROM tb_tat WHERE loai=? AND tai_khoan_id IN({o}) UNION SELECT tai_khoan_id FROM tb_tat_da WHERE loai=? AND ma=? AND tai_khoan_id IN({o})', (loai, *ai, loai, ma, *ai))}
        tu = (dt.datetime.now() - dt.timedelta(minutes=cai_dat_ht.lay()['gop'])).isoformat(timespec='seconds')
        for i in con:
            if i in tat:
                continue
            cu = gop and d.execute("SELECT id,so FROM tb_tin WHERE tai_khoan_id=? AND doc='' AND gop=? AND luc>=?" + (" AND im='cho'" if i in nghi else '') + ' ORDER BY id DESC LIMIT 1', (i, gop, tu)).fetchone()
            if cu:
                d.execute("UPDATE tb_tin SET so=so+?,tieu=?,nd=?,luc=?,nhan='',xem='',im=?,muc=CASE ? WHEN 'gap' THEN 'gap' ELSE muc END WHERE id=?", (cong, (nhieu or tieu).replace('{n}', str(cu['so'] + cong)), '' if nhieu and not giu_nd else nd, bay_gio(), 'cho' if i in nghi else '', muc, cu['id']))
                so += 1
                toi += [i] * (i not in nghi)
                continue
            vao = d.execute("""INSERT OR IGNORE INTO tb_tin(tai_khoan_id,loai,muc,tieu,nd,duong,nut,noi,gop,khoa,luc,xac_nhan,ban_tin_id,so,gui,im,ma) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (i, loai, muc, tieu[:200], nd[:20500], duong[:500], nut[:40], noi[:60], gop, khoa, bay_gio(), int(xac_nhan), ban_tin, cong, bay_gio(), 'cho' if i in nghi else '', ma)).rowcount
            so += vao
            toi += [i] * (vao if i not in nghi else 0)
    if muc != 'biet':
        day_may.goi(toi)  # hiện lên màn hình điện thoại, máy tính đã bật
    return so


def xong(ai, loai='', khoa=''):
    """Việc đã làm rồi thì tin nhắc việc đó tự thành đã đọc."""
    try:
        for i in ai:
            nen.db().execute(f"UPDATE tb_tin SET doc=? WHERE tai_khoan_id=? AND doc='' AND {'khoa' if khoa else 'loai'}=?", (bay_gio(), i, khoa or loai))
    except Exception:  # noqa: BLE001
        logging.exception('Không đánh dấu được thông báo đã xong')


def vai(*v):
    """Id các tài khoản đang hoạt động giữ một trong các vai hệ thống này."""
    return [r[0] for r in nen.db().execute(f"SELECT id FROM tai_khoan WHERE hoat_dong=1 AND vai_he_thong IN({','.join('?' * len(v))})", v)]


# ---------- Chuông, Thông báo của tôi ----------
COT = 'id,loai,muc,tieu,nd,duong,nut,noi,luc,doc,xac_nhan'


def con_vao(u):
    """Điều kiện SQL trên tb_tin: tin của dự án mà người này đã rút khỏi thì không hiện, không đếm nữa. Thêm lại vào dự án thì thấy lại."""
    return '' if u['vai_he_thong'] == 'chu' else " AND (ma='' OR ma IN(SELECT d.ma FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.tai_khoan_id=tb_tin.tai_khoan_id AND v.mo>0))"


@route('GET', '/tt/api/tb/dem')
def dem(x):
    """Chuông hỏi mỗi 12 giây nên giữ thật nhẹ: chỉ đọc chỉ mục tin chưa đọc, chỉ ghi khi có tin vừa tới máy. moi: tin mới nhất chưa đọc, để trình duyệt biết có tin vừa tới mà kêu; tin để im ngoài ca vẫn được đếm nhưng không nằm ở đây."""
    from . import ns_diem_danh  # hai tệp gọi lẫn nhau
    r = x.db.execute("SELECT COUNT(*),COALESCE(SUM(muc='gap'),0),COALESCE(SUM(nhan=''),0),COALESCE(SUM(muc<>'biet'),0) FROM tb_tin WHERE tai_khoan_id=? AND doc=''" + con_vao(x.user), (x.user['id'],)).fetchone()
    if r[2]:
        x.db.execute("UPDATE tb_tin SET nhan=? WHERE tai_khoan_id=? AND doc='' AND nhan=''", (bay_gio(), x.user['id']))
    moi = one(x.db.execute(f"SELECT {COT} FROM tb_tin WHERE tai_khoan_id=? AND doc='' AND im=''{con_vao(x.user)} ORDER BY luc DESC,id DESC LIMIT 1", (x.user['id'],))) if r[0] else None
    # dd: lượt điểm danh đang chờ người này bấm; dd_hoi: đang trong ca nên thẻ trình duyệt bị ẩn cũng phải hỏi
    return {'chua': r[0], 'gap': r[1], 'lam': r[3], 'moi': moi, 'dd': ns_diem_danh.dang_goi(x.user['id']), 'dd_hoi': ns_diem_danh.can_hoi(x.user['id'])}


def trang(q):
    moi, t = str(q.get('moi') or 10), str(q.get('trang') or 1)
    return int(moi) if moi in ('10', '20', '50', '100') else 10, int(t) if t.isascii() and t.isdigit() and 0 < len(t) < 7 and int(t) else 1


LOC = {'chua': " AND doc=''", 'lam': " AND doc='' AND muc<>'biet'"}  # lam: việc gấp và việc cần làm chưa xử lý


@route('GET', '/tt/api/tb')
def ds_tin(x):
    """Chưa đọc lên trước, trong đó việc gấp lên đầu; còn lại theo giờ. Mỗi tin kèm phần xử lý được ngay (xem tra_loi_tin.kem). Hiện ra ở đây tính là đã xem."""
    from . import ban_len, tra_loi_tin
    dk, (moi, t) = 'tai_khoan_id=?' + LOC.get(x.q.get('loc'), '') + con_vao(x.user), trang(x.q)
    ts = [x.user['id']]
    co = rows(x.db.execute(f"SELECT DISTINCT i.ma,d.ten FROM (SELECT ma FROM tb_tin WHERE tai_khoan_id=? AND ma<>''{con_vao(x.user)}) i JOIN du_an d ON d.ma=i.ma ORDER BY d.thu_tu,d.id", ts))
    if x.q.get('da'):  # chung: tin của công ty, không gắn dự án nào
        dk, ts = dk + ' AND ma=?', ts + ['' if x.q['da'] == 'chung' else str(x.q['da'])]
    tong = x.db.execute(f'SELECT COUNT(*) FROM tb_tin WHERE {dk}', ts).fetchone()[0]
    ds = rows(x.db.execute(f"""SELECT {COT},khoa,ban_tin_id IS NOT NULL AND loai='cong_ty' hoi_lai,xem FROM tb_tin WHERE {dk} ORDER BY doc<>'',CASE WHEN doc<>'' THEN 0 WHEN muc='gap' THEN 0 WHEN muc='lam' THEN 1 ELSE 2 END,luc DESC,id DESC LIMIT ? OFFSET ?""",
                           (*ts, moi, (t - 1) * moi)))
    if chua := [i['id'] for i in ds if not i.pop('xem') and not i['doc']]:
        x.db.execute(f"UPDATE tb_tin SET xem=? WHERE id IN({','.join('?' * len(chua))})", (bay_gio(), *chua))
    for i in ds:
        i['con_loi'] = ban_len.con_loi(i['khoa'])
    tra_loi_tin.kem(ds, x.user)
    for i in ds:
        i['icon'], i['mau'] = (LOAI.get(i['loai']) or LOAI['cong_ty'])[3:5]
    kq = {'ds': ds, 'tong': tong, 'du_an': co, **dem(x)}
    if x.q.get('da'):  # số trên các tab theo nơi đang lọc; chua, gap, lam ở ngoài vẫn là của mọi nơi, cho chuông
        kq['theo'] = dict(x.db.execute(f"SELECT COUNT(*) chua,COALESCE(SUM(muc='gap'),0) gap,COALESCE(SUM(muc<>'biet'),0) lam FROM tb_tin WHERE tai_khoan_id=? AND doc=''{con_vao(x.user)} AND ma=?", (ts[0], ts[-1])).fetchone())
    return kq


@route('POST', '/tt/api/tb/doc')
def doc(x):
    """{het: true}: đọc hết, trừ tin cần xác nhận. {id}: một tin; tin cần xác nhận thì phải kèm xac_nhan: true."""
    b, uid = x.body, x.user['id']
    if b.get('het') is True:
        x.db.execute("UPDATE tb_tin SET doc=? WHERE tai_khoan_id=? AND doc='' AND xac_nhan=0", (bay_gio(), uid))
    else:
        x.db.execute("UPDATE tb_tin SET doc=? WHERE id=? AND tai_khoan_id=? AND doc=''" + ('' if b.get('xac_nhan') is True else ' AND xac_nhan=0'), (bay_gio(), so_nguyen(b.get('id'), 'Thông báo'), uid))
    return dem(x)


@route('GET', '/tt/api/tb/cach')
def cach(x):
    """ds: tin chung. du_an: từng dự án người này nhận tin, kèm loại nào tới được mình ở đó; ql: được đặt luật của dự án."""
    from . import tin_du_an
    l, uid = luat(), x.user['id']
    tat = {r[0] for r in x.db.execute('SELECT loai FROM tb_tat WHERE tai_khoan_id=?', (uid,))}
    tat_da = {tuple(r) for r in x.db.execute('SELECT ma,loai FROM tb_tat_da WHERE tai_khoan_id=?', (uid,))}
    cac, da = tin_du_an.tung_du_an(x.user), []
    for d in cac:
        r = luat(d['ma'])
        da.append({'ma': d['ma'], 'ten': d['ten'], 'ql': d['ql'], 'ds': [_mo_ta(k) | {'muc': r[k]['muc'], 'bat_buoc': r[k]['bat_buoc'], 'bat': r[k]['bat_buoc'] or k not in tat and (d['ma'], k) not in tat_da} for k in d['loai'] if r[k]['bat']]})
    o_da = {k for d in cac for k in d['loai']}
    return {'ds': [_mo_ta(k) | {'muc': l[k]['muc'], 'bat_buoc': l[k]['bat_buoc'], 'bat': l[k]['bat_buoc'] or k not in tat} for k in nhan_duoc(x.user) if l[k]['bat'] and k not in o_da], 'du_an': da}


def _mo_ta(k):
    v = LOAI[k]
    return {'loai': k, 'nhom': v[0], 'ten': v[1], 'mo': v[2], 'icon': v[3], 'mau': v[4], 'ai': v[6], 'im': k in gio_nghi.IM and gio_nghi.bat()}


@route('POST', '/tt/api/tb/cach')
def dat_cach(x):
    """{loai, bat, ma?}: có ma thì chỉ đổi ở dự án đó."""
    from . import tin_du_an
    k, bat, ma, uid = x.body.get('loai'), x.body.get('bat'), x.body.get('ma') or '', x.user['id']
    if not isinstance(k, str) or k not in LOAI or not isinstance(bat, bool) or not isinstance(ma, str):
        raise Loi('Loại thông báo chưa đúng')
    cac = [d['ma'] for d in tin_du_an.tung_du_an(x.user) if k in d['loai']] if ma else []
    if ma and ma not in cac:
        raise Loi('Bạn không nhận loại này ở dự án đó', 403)
    if luat(ma)[k]['bat_buoc'] and not bat:
        raise Loi('Loại này bắt buộc nhận, không tắt được')
    if not ma:
        x.db.execute('DELETE FROM tb_tat WHERE tai_khoan_id=? AND loai=?' if bat else 'INSERT OR IGNORE INTO tb_tat VALUES(?,?)', (uid, k))
        return
    with ghi() as d:
        if not bat:
            d.execute('INSERT OR IGNORE INTO tb_tat_da VALUES(?,?,?)', (uid, ma, k))
            return
        if d.execute('DELETE FROM tb_tat WHERE tai_khoan_id=? AND loai=?', (uid, k)).rowcount:  # trước đây tắt ở mọi nơi: chỉ bật lại đúng dự án này
            d.executemany('INSERT OR IGNORE INTO tb_tat_da VALUES(?,?,?)', [(uid, m, k) for m in cac])
        d.execute('DELETE FROM tb_tat_da WHERE tai_khoan_id=? AND ma=? AND loai=?', (uid, ma, k))


# ---------- Luật riêng của một dự án ----------
def _cua_ql(x, ma):
    """Dự án mà người này được đặt luật: Chủ hệ thống, hoặc quản lý của chính dự án đó."""
    from . import tin_du_an
    d = next((d for d in tin_du_an.tung_du_an(x.user, True) if d['ma'] == ma and d['ql']), None)
    if not d:
        raise Loi('Chỉ quản lý của dự án này đổi được luật thông báo', 403)
    return d


@route('GET', '/tt/api/tb/luat-da')
def xem_luat_da(x):
    d = _cua_ql(x, x.q.get('ma'))
    chung, r, rieng = luat(), luat(d['ma']), cai_dat_ht.lay()['luat_da'].get(d['ma'], {})
    return {'ten': d['ten'], 'ds': [_mo_ta(k) | r[k] | {'chung': chung[k]['muc'], 'rieng': k in rieng, 'khoa': chung[k]['bat_buoc'] or not chung[k]['bat'] or k in CHI_CHU and not x.la('chu')} for k in d['loai']]}


@route('POST', '/tt/api/tb/luat-da')
def dat_luat_da(x):
    """{ma, loai, muc | bat} hoặc {ma, loai, bo: true}: về luật chung của công ty."""
    b = x.body
    d, k = _cua_ql(x, b.get('ma')), b.get('loai')
    if not isinstance(k, str) or k not in d['loai']:
        raise Loi('Dự án này không có loại thông báo đó')
    o = {i: b[i] for i in ('muc', 'bat') if i in b}
    if b.get('bo') is not True and (not o or o.get('muc', 'gap') not in MUC or not isinstance(o.get('bat', True), bool)):
        raise Loi('Luật thông báo chưa đúng')
    if k in CHI_CHU and not x.la('chu'):
        raise Loi('Loại này còn báo cho Chủ hệ thống, chỉ Chủ hệ thống đổi được', 403)
    if 'bat' in o and (luat()[k]['bat_buoc'] or not luat()[k]['bat']):
        raise Loi('Công ty đã đặt chung cho loại này, dự án không đổi được')
    het = cai_dat_ht.lay()['luat_da']
    cua = {i: v for i, v in het.get(d['ma'], {}).items() if i != k} | ({} if b.get('bo') is True else {k: {**het.get(d['ma'], {}).get(k, {}), **o}})
    cai_dat_ht.dat('luat_da', {i: v for i, v in {**het, d['ma']: cua}.items() if v})
    nhat_ky(x.user['id'], cai_dat_ht.VIEC, f"Thông báo “{LOAI[k][1]}” ở dự án {d['ten']}: " + (_chu_luat(o) or 'về luật chung'), d['ma'])


# ---------- Luật chung cho cả công ty (Cài đặt hệ thống) ----------
@route('GET', '/tt/api/tb/luat', vai=('chu',))
def xem_luat(x):
    c = cai_dat_ht.lay()
    return {'ds': [_mo_ta(k) | r | {'khoa': LOAI[k][7] == 2} for k, r in luat().items()], 'gop': c['gop'], 'giu': c['giu']}


@route('POST', '/tt/api/tb/luat', vai=('chu',))
def dat_luat(x):
    """Đổi luật một loại {loai}, hoặc cả nhóm một lần {ds: [loại]}: loại hệ thống luôn bật thì chỉ nhận đổi mức."""
    k, b = x.body.get('loai'), x.body
    if 'ds' in b:
        return _dat_nhieu(x.user['id'], b)
    if not isinstance(k, str) or k not in LOAI:
        raise Loi('Loại thông báo chưa đúng')
    o = {i: b[i] for i in ('muc', 'bat', 'bat_buoc') if i in b}
    if not o or o.get('muc', 'gap') not in MUC or any(not isinstance(o.get(i, True), bool) for i in ('bat', 'bat_buoc')):
        raise Loi('Luật thông báo chưa đúng')
    if LOAI[k][7] == 2 and ('bat' in o or 'bat_buoc' in o):
        raise Loi('Loại này luôn bật và bắt buộc')
    cai_dat_ht.dat('luat', {**(cu := cai_dat_ht.lay()['luat']), k: {**cu.get(k, {}), **o}})
    nhat_ky(x.user['id'], cai_dat_ht.VIEC, f"Thông báo “{LOAI[k][1]}”: " + _chu_luat(o))


def _chu_luat(o):
    ten = {'gap': 'Gấp', 'lam': 'Cần làm', 'biet': 'Để biết'}
    return ', '.join(f"mức {ten[v]}" if i == 'muc' else ('bật' if v else 'tắt') if i == 'bat' else 'bắt buộc' if v else 'không bắt buộc' for i, v in o.items())


def _dat_nhieu(uid, b):
    ds = b['ds']
    o = {i: b[i] for i in ('muc', 'bat') if i in b}
    if not isinstance(ds, list) or not 0 < len(ds) <= len(LOAI) or any(not isinstance(k, str) or k not in LOAI for k in ds):
        raise Loi('Loại thông báo chưa đúng')
    if len(o) != 1 or o.get('muc', 'gap') not in MUC or not isinstance(o.get('bat', True), bool):
        raise Loi('Luật thông báo chưa đúng')
    ds = [k for k in dict.fromkeys(ds) if 'muc' in o or LOAI[k][7] != 2]
    cu = cai_dat_ht.lay()['luat']
    cai_dat_ht.dat('luat', {**cu, **{k: {**cu.get(k, {}), **o} for k in ds}})
    if ds:
        nhat_ky(uid, cai_dat_ht.VIEC, f'{len(ds)} loại thông báo nhóm “{LOAI[ds[0]][0]}”: {_chu_luat(o)}')


# ---------- Vòng nền ----------
def _nhac_ca():
    """Tới giờ làm mà chưa bấm Bắt đầu; quá giờ tan 15 phút mà chưa bấm Kết thúc. Mỗi việc mỗi ngày một lần."""
    if not luat()['nhac_ca']['bat']:
        return
    from . import ns_cham_cong as C
    from . import ns_nen as N
    luc = N.gio()
    ds = rows(N.db().execute('SELECT * FROM nhan_vien WHERE nghi_viec=0 AND cham=1 AND tai_khoan_id IS NOT NULL'))
    can = C.can_nhac(ds, luc)
    for n in ds:
        viec = can.get(n['id'])
        if viec == 'vao':
            bao('nhac_ca', [n['tai_khoan_id']], 'Bạn chưa bấm Bắt đầu làm việc', 'Bấm trên máy tính. Nếu nghỉ hoặc đi muộn, gửi đơn để không bị tính vắng.', 'cham-cong', 'Mở chấm công', 'Nhân sự', khoa=f'ca-vao:{luc.date()}')
        elif viec:
            bao('nhac_ca', [n['tai_khoan_id']], 'Bạn chưa bấm Kết thúc làm việc', 'Quên bấm thì ngày công bị thiếu giờ ra.', 'cham-cong', 'Mở chấm công', 'Nhân sự', khoa=f'ca-ra:{viec}')


def _nhac_hop_dong():
    from . import ns_ho_so as H
    from . import ns_nen as N
    hr = vai('chu', 'nhan_su')
    a, b = H._nhac_hd(rows(N.db().execute('SELECT * FROM nhan_vien WHERE nghi_viec=0')), N.nay(), H._hd_cuoi())
    for ds, loai, ten in ((a, 'hd', 'hợp đồng'), (b, 'tv', 'người thử việc')):
        moi = [i for i in ds if i['con'] >= 0]
        if moi:
            # Khóa theo người và ngày hết hạn: có thêm người tới hạn mới báo lại
            bao('hop_dong', hr, f'{len(moi)} {ten} sắp hết hạn', f"Gần nhất ngày {moi[0]['het'][8:]}/{moi[0]['het'][5:7]}.", 'nhan-vien', 'Xem hồ sơ', 'Nhân sự',
                khoa=f'{loai}:' + ','.join(sorted(f"{i['nv']}-{i['het'][2:]}" for i in moi))[:400])


def _soi_he_thong():
    """Lỗi phần mềm mới, mỗi ngày một tin. Chuyện máy chủ, sao lưu do giam_sat.py báo."""
    from . import so_loi
    nay, chu = nen.hom_nay(), vai('chu')
    c = so_loi.mo()
    try:
        n = c.execute("SELECT COUNT(*) FROM su_co WHERE tt IN('moi','tai_phat') AND muc='loi' AND (dau_tien>=? OR tt='tai_phat' AND cuoi>=?)", (nay, nay)).fetchone()[0]
    finally:
        c.close()
    if n:
        bao('he_thong', chu, f'Hôm nay có {n} lỗi phần mềm mới', 'Mở Sổ lỗi để xem lỗi ở màn nào, bao nhiêu người gặp.', 'so-loi', 'Mở Sổ lỗi', 'Hệ thống', khoa=f'loi:{nay}')


def _nhac_khoa():
    from . import khoa_ket_noi
    khoa_ket_noi.nhac_het_han()


def _don():
    with ghi() as d:
        d.execute('DELETE FROM tb_tin WHERE luc<? AND im<>\'cho\'', (lui_ngay(cai_dat_ht.lay()['giu']),))
        d.execute('DELETE FROM tb_ban_tin WHERE tao<? AND id NOT IN(SELECT ban_tin_id FROM tb_tin WHERE ban_tin_id IS NOT NULL) AND (gui_luc<>\'\' OR bo=1)', (lui_ngay(365),))
        d.execute('DELETE FROM tb_hoi WHERE luc<?', (lui_ngay(365),))


def _vong():
    from . import bao_cao_sang, cho_khach, chuyen_khach, gui_tin, hoi_tham, len_ban, mt_ra, mt_so, nghi_khoa_nen, noi_chuyen, ns_diem_ghi, theo_doi_tin, tin_du_an, trao_doi_viec, tro_ly_bao_cao, tro_ly_nhac, viec_ngay, viec_nhac, viec_phan_hoi, yc_nhan, yc_nv
    lan, ngay = 0, ''
    while True:
        nen.nghi(NHIP)
        _song['luc'] = time.monotonic()
        try:
            for viec in (nghi_khoa_nen.soi, gio_nghi.bao_gop, gui_tin.hen_gio, theo_doi_tin.soi_cham, _nhac_ca, tin_du_an.soi, tin_du_an.sang, viec_nhac.nhac_han, trao_doi_viec.nhac, viec_phan_hoi.soi, viec_ngay.nhac, mt_ra.soi, tro_ly_nhac.soi, tro_ly_bao_cao.soi, cho_khach.cuoi_ngay, bao_cao_sang.soi, len_ban.soi, noi_chuyen.nhac, hoi_tham.soi, ns_diem_ghi.soi, yc_nhan.soi):
                _thu(viec)
            if lan % 10 == 4:
                _thu(_soi_he_thong)
                _thu(yc_nv.bao_xong)
                _thu(chuyen_khach.tu_chuyen)  # dự án vừa bật lại thì khách landing đang chờ được chuyển tiếp
                threading.Thread(target=mt_so.nen_chay, daemon=True, name='muc-tieu').start()  # hỏi dự án có thể lâu, không giữ vòng chuông
            if ngay != nen.hom_nay() and (dt.datetime.now().hour >= 8 or NHIP < 10):
                ngay = nen.hom_nay()
                _thu(_nhac_hop_dong)
                _thu(_nhac_khoa)
                _thu(_don)
        except Exception:  # noqa: BLE001 - hỏng ngoài từng việc, như không mở được luồng mới: lượt sau làm tiếp
            logging.exception('Vòng thông báo bị lỗi')
        lan += 1


def _thu(fn):
    """Một việc hỏng kiểu gì cũng chỉ mất việc đó, lượt sau thử lại."""
    ten = f'{fn.__module__}.{fn.__name__}'
    try:
        kq = fn()
        _song['hong'].discard(ten)
        return kq
    except Exception:  # noqa: BLE001 - sót một kiểu lỗi là cả công ty hết chuông tới lần mở máy sau
        _song['hong'].add(ten)
        logging.exception('Vòng thông báo: %s bị lỗi', ten)
        return None


def tinh_trang():
    """(mức, câu) cho Sức khỏe hệ thống: vòng còn chạy không, có việc nền nào đang lỗi không."""
    im = time.monotonic() - _song['luc'] if _song['luc'] else None
    if im is None or im > NHIP + IM_LAU:
        return 'nguy', 'Chưa chạy' if im is None else f'Đã im {im / 60:.0f} phút, chuông nhắc hạn, hẹn giờ không gửi'
    n = len(_song['hong'])
    return ('canh', f'Đang chạy, {n} việc nền bị lỗi ở lượt gần nhất') if n else ('tot', 'Đang chạy')


def chay():
    _song['luc'] = time.monotonic()
    threading.Thread(target=_vong, daemon=True, name='thong-bao').start()
