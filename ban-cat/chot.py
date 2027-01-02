"""Chốt một bản để đưa lên: chép mã, chạy MỌI bộ kiểm song song, đạt hết mới đóng gói.
Dùng: python -X utf8 -B chot.py <tên> [nguồn]   -> ban-cat/chot-<tên>/ và ban-cat/chot-<tên>.tgz
Gói không mang dữ liệu, ảnh, du_an.json, kich_ban.json (quản trị sửa thẳng trên máy chủ).
phat_hanh.py đặt thêm ba biến: CHOT_THEM (tệp json, các bộ kiểm chạy kèm), CHOT_SO (sổ kết quả theo mã cây, bộ đã đạt thì khỏi chạy lại), CHOT_DUNG=1 (có bộ hỏng thì không mở bộ mới).
Bốn bước: soi máy (soi_may.py); chạy trước vài bộ nhanh hay bắt lỗi, hỏng là dừng ngay; chạy phần còn lại, bộ nào mà mọi tệp nó đọc chưa đổi thì dùng lại lần đạt trước (nho_kiem.py); đóng gói.
CHOT_DOI: các tệp đổi so với bản chính, để biết nhóm lõi nào cần soi trước."""
import glob, json, msvcrt, os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chay_kiem as CK
import nho_kiem, ph_so, soi_may
PY_MAY_CHU = '3.14.4'  # bản Python của máy chủ thật. Kiểm bằng bản khác thì có lỗi chỉ lộ trên trang chính (28/12: kết nối không đóng)
BC = os.environ.get('CHOT_BC') or os.path.dirname(os.path.abspath(__file__)); GOC = os.path.dirname(BC)
if sys.version.split()[0] != PY_MAY_CHU:
    _py = os.path.join(os.path.dirname(GOC), 'crm-viec', '_dung-cu', 'python-' + PY_MAY_CHU, 'python.exe')
    if not os.path.exists(_py): sys.exit(f'Phải kiểm bằng đúng Python {PY_MAY_CHU} của máy chủ. Tải bản zip ở python.org, giải nén vào {os.path.dirname(_py)}')
    sys.exit(subprocess.run([_py, '-X', 'utf8', '-B', os.path.abspath(__file__), *sys.argv[1:]], env={**os.environ, 'CHOT_BC': BC}).returncode)
print('Kiểm bằng Python', PY_MAY_CHU, flush=True)
ten = sys.argv[1]; assert ten.isalnum()
nguon = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else GOC
B = os.path.join(BC, 'chot-' + ten); goi = B + '.tgz'
assert os.path.normcase(nguon) != os.path.normcase(B) and not os.path.exists(goi), 'Tên này đã dùng, đặt tên khác'
# Các bộ kiểm dùng cổng cố định: hai phiên kiểm cùng lúc sẽ giẫm nhau, nên tự xếp lượt. Khóa tự nhả khi chương trình dừng
_khoa = open(os.path.join(BC, '.khoa-kiem'), 'a+'); _bd = time.time()
while True:
    try: _khoa.seek(0); msvcrt.locking(_khoa.fileno(), msvcrt.LK_NBLCK, 1); break
    except OSError:
        if time.time() - _bd > 1200: sys.exit('Chờ lượt kiểm quá 20 phút')
        time.sleep(1)
# Lượt kiểm trước vừa xong còn giữ cả chục nghìn cổng mạng khoảng 2 phút (Windows có 16384). Chờ nhả bớt, không thì các bộ lõi dừng giữa chừng vì hết cổng
_bd = time.time()
while subprocess.run(['netstat', '-an', '-p', 'tcp'], capture_output=True, text=True, errors='replace').stdout.count('TIME_WAIT') > 3000 and time.time() - _bd < 240: time.sleep(3)
soi_may.cho(lambda s: print(s, flush=True))
bo = shutil.ignore_patterns('__pycache__', 'lich-su')
for d in ('loi', 'trung_tam', 'du_an'): shutil.copytree(os.path.join(nguon, d), os.path.join(B, d), ignore=bo)
r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(nguon, 'huong-dan', 'dung.py'), 'goi', os.path.join(B, 'trung_tam', 'web', 'huong-dan')], capture_output=True, text=True, encoding='utf-8', errors='replace')  # trang /huong-dan/ dựng từ đúng mã của gói
if r.returncode: shutil.rmtree(B, ignore_errors=True); sys.exit('Tài liệu hướng dẫn chưa dựng được:\n' + r.stdout + r.stderr)
for f in ('chay.py', 'kiem_he_thong.py'): shutil.copy2(os.path.join(nguon, f), B)
k = os.path.join(B, 'kiem_he_thong.py'); t = open(k, encoding='utf-8').read()
cu, moi = "os.path.join(H, 'du-lieu', ma, 'crm.db')", "os.path.join(os.path.dirname(os.path.dirname(H)), 'du-lieu', ma, 'crm.db')"
assert cu in t or moi in t; open(k, 'w', encoding='utf-8', newline='\n').write(t.replace(cu, moi))

def cong_trong(): return str(CK.cong_trong())  # cổng cố định từng bị máy thử của phiên khác chiếm, bài kiểm gọi nhầm máy đó
L = os.path.join(B, 'loi'); M = os.path.join(B, 'du_an', 'msmile')
# Bộ lõi chia năm phần cho mỗi dự án
NHOM = [x.strip() for x in re.search(r'NHOM = \{.*? for f in \(([^)]*)\)\}', open(os.path.join(L, 'kiem_tra.py'), encoding='utf-8').read())[1].split(',')] + sorted(f[:-3] for f in os.listdir(os.path.join(L, 'kiem')) if f.endswith('.py'))
assert len(NHOM) == len(set(NHOM)) > 40, NHOM
NANG = dict(pos_di=100, pos_day=72, chat=56, pancake=50, pos_giu_tien=48, dong_bo=38, ma_tran_quyen=30, pos_ban=28, pos_xnt=26, pos_kho=26, pos_hanh_trinh=25, pos_sua_don=21, pos_gop=20)  # giây, đo 27/12; nhóm khác khoảng 5
PHAN = [[] for _ in range(5)]
for x in sorted(NHOM, key=lambda x: -NANG.get(x, 5)): min(PHAN, key=lambda p: sum(NANG.get(y, 5) for y in p)).append(x)
assert sorted(sum(PHAN, [])) == sorted(NHOM)
bo_kiem = [(f'lõi {d}, phần {i + 1}', L, 'kiem_tra.py', p, ms) for ms, d in enumerate(('An Cung', 'Msmile')) for i, p in enumerate(PHAN)] + [
           ('tên hàng An Cung', L, os.path.join(B, 'du_an', 'an-cung', 'kiem', 'kiem_ten_hang.py'), [], 0), ('riêng Msmile', L, M + r'\kiem\kiem_msmile.py', [], 1),
           ('POS Msmile', L, M + r'\kiem\kiem_pos.py', [], 1), ('số liệu Msmile', L, M + r'\kiem\kiem_so_lieu.py', [], 1), ('Phân tích Ads Msmile', L, M + r'\kiem\kiem_phan_tich.py', [], 1), ('Ads từ POS, Facebook', L, M + r'\kiem\kiem_ads_that.py', [], 1), ('Tăng, tắt, lên camp Msmile', L, M + r'\kiem\kiem_dao_ads.py', [], 1), ('Điều khiển Facebook', L, M + r'\kiem\kiem_fb_lenh.py', [], 1), ('tạo dự án', B, r'trung_tam\kiem\du_an_moi.py', [cong_trong()], 0),
           ('Trung tâm', B, r'trung_tam\kiem_tra.py', [cong_trong()], 0), ('sau proxy', B, r'trung_tam\kiem\sau_proxy.py', [], 0), ('dữ liệu thật (bản sao)', B, 'kiem_he_thong.py', [], 0)]
truoc = set(glob.glob(os.path.join(tempfile.gettempdir(), 'hp-he-*'))); bd = time.time()
bo_kiem.append(('Sổ lỗi', B, r'trung_tam\kiem\so_loi_kiem.py', [], 0))
bo_kiem.append(('Phân luồng, chống ghi trùng', B, r'trung_tam\kiem\phan_luong_kiem.py', [], 0))
bo_kiem.append(('Sức khỏe hệ thống', B, r'trung_tam\kiem\suc_khoe_kiem.py', [], 0))
bo_kiem.append(('Chất lượng mã', B, r'trung_tam\kiem\ra_ma_kiem.py', [], 0))
bo_kiem.append(('Thông báo, Cài đặt hệ thống', B, r'trung_tam\kiem\thong_bao_kiem.py', [], 0))
bo_kiem.append(('Ghim menu ở Trung tâm', B, r'trung_tam\kiem\ghim_kiem.py', [], 0))
bo_kiem.append(('Thống kê sử dụng', B, r'trung_tam\kiem\su_dung_kiem.py', [], 0))
bo_kiem.append(('Bài hướng dẫn', nguon, r'huong-dan\kiem.py', [], 0))
bo_kiem.append(('Trang hướng dẫn', B, r'trung_tam\kiem\huong_dan_kiem.py', [], 0))
bo_kiem.append(('Trang hướng dẫn: ai đọc được bài nào', B, r'trung_tam\kiem\huong_dan_quyen_kiem.py', [], 0))
bo_kiem.append(('Vận hành đội', B, r'trung_tam\kiem\van_hanh_kiem.py', [], 0))
bo_kiem.append(('Điều hành', B, r'trung_tam\kiem\dieu_hanh_kiem.py', [], 0))
bo_kiem.append(('Điều hành, luật xếp việc', B, r'trung_tam\kiem\dieu_hanh_luat_kiem.py', [], 0))
bo_kiem.append(('Link từng màn, chặn Google', B, r'trung_tam\kiem\xem_man_kiem.py', [], 0))
bo_kiem.append(('Kiểm tra dữ liệu', B, r'trung_tam\kiem\kiem_so_kiem.py', [], 0))
bo_kiem.append(('Số liệu: so giữa các nơi, lệch thành việc', B, r'trung_tam\kiem\kiem_so_khop_kiem.py', [], 0))
bo_kiem.append(('Kiểm dữ liệu quảng cáo Msmile', L, M + r'\kiem\kiem_so_qc.py', [], 1))
bo_kiem.append(('Mọi màn Msmile cùng một nguồn số', L, M + r'\kiem\kiem_mot_nguon.py', [], 1))
bo_kiem.append(('Đổi hàng thu thiếu phải duyệt, Giám đốc xem quảng cáo', L, M + r'\kiem\kiem_doi_thieu.py', [], 1))
bo_kiem.append(('Thử mẫu quảng cáo, làm theo lời khuyên', L, M + r'\kiem\kiem_mau_qc.py', [], 1))
bo_kiem.append(('Sổ thử nghiệm quảng cáo Msmile', L, M + r'\kiem\kiem_so_thu_qc.py', [], 1))
bo_kiem.append(('Lưới an toàn các đường riêng Msmile', L, M + r'\kiem\kiem_luoi.py', [], 1))
bo_kiem += [(f'Lưới an toàn Trung tâm: {t}', B, rf'trung_tam\kiem\luoi_{f}_kiem.py', [], 0) for f, t in (('tt', 'các đường ít ai gọi'), ('hay_loi', 'tệp hay phải sửa lỗi'))]
bo_kiem.append(('Dự án thiếu số thì ghi chưa có số', B, r'trung_tam\kiem\so_thieu_kiem.py', [], 0))
bo_kiem.append(('Tổng quan 360', B, r'trung_tam\kiem\toan_canh_kiem.py', [], 0))
bo_kiem += [(f'Nhân sự: {t}', B, rf'trung_tam\kiem\ns_{f}_kiem.py', [], 0) for f, t in (('cham_cong', 'chấm công'), ('bang_cong', 'bảng công'), ('don_tu', 'đơn từ'), ('ho_so', 'hồ sơ'), ('kiem_nhiem', 'kiêm nhiệm nhiều phòng'), ('chuc_danh', 'chức danh'), ('luong', 'bảng lương'), ('quyen', 'phân quyền'))]
bo_kiem.append(('Nhân sự: đón người mới 30 ngày', B, r'trung_tam\kiem\nguoi_moi_kiem.py', [], 0))
bo_kiem.append(('Gửi tin, giao việc, theo dõi', B, r'trung_tam\kiem\gui_giao_kiem.py', [], 0))
bo_kiem.append(('Mục tiêu, giao việc', B, r'trung_tam\kiem\muc_tieu_kiem.py', [], 0))
bo_kiem.append(('Mục tiêu theo cây, nhịp, phiếu rà', B, r'trung_tam\kiem\mt_sau_kiem.py', [], 0))
bo_kiem.append(('Phiếu việc, bảng việc', B, r'trung_tam\kiem\viec_day_du_kiem.py', [], 0))
bo_kiem.append(('Dự án Dịch vụ: tạo, giao việc, tiến độ', B, r'trung_tam\kiem\viec_dv_kiem.py', [], 0))
bo_kiem.append(('Cổng đối tác: mời, đăng nhập, chỉ thấy phần được chia', B, r'trung_tam\kiem\doi_tac_kiem.py', [], 0))
bo_kiem.append(('Đối tác giới thiệu: hoa hồng, thuế, hoàn tiền, quyền xem', B, r'trung_tam\kiem\gioi_thieu_kiem.py', [], 0))
bo_kiem.append(('Việc chính trong ngày, chỗ vướng', B, r'trung_tam\kiem\viec_ngay_kiem.py', [], 0))
bo_kiem.append(('Phối hợp, chia sẻ, phản hồi việc', B, r'trung_tam\kiem\viec_phoi_hop_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ', B, r'trung_tam\kiem\trao_doi_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ: thẻ xem trước link', B, r'trung_tam\kiem\trao_doi_link_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ: ghim, xóa, thu hồi', B, r'trung_tam\kiem\trao_doi_ghim_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ: gửi không trùng, thứ tự, trả lời, đang soạn', B, r'trung_tam\kiem\trao_doi_nhanh_kiem.py', [], 0))
bo_kiem.append(('Máy chủ lên bản mới: trình duyệt tự nối lại, lệnh ghi không gửi lại', B, r'trung_tam\kiem\noi_lai_kiem.py', [], 0))
bo_kiem.append(('Báo đúng khi chưa lưu được, khi cổng đối tác tắt', B, r'trung_tam\kiem\bao_dung_kiem.py', [], 0))
bo_kiem.append(('Tiêu đề bảng đọc được, đứng yên khi cuộn', B, r'trung_tam\kiem\dau_bang_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ: phiếu việc từ chat', B, r'trung_tam\kiem\trao_doi_phieu_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ: nhóm của dự án', B, r'trung_tam\kiem\trao_doi_du_an_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ: vào lại nhóm, đổi dự án, trưởng nhóm bị khóa', B, r'trung_tam\kiem\trao_doi_quyen_kiem.py', [], 0))
bo_kiem.append(('Lời khen gắn với giá trị', B, r'trung_tam\kiem\loi_khen_kiem.py', [], 0))
bo_kiem.append(('Nhân sự: điểm danh', B, r'trung_tam\kiem\ns_diem_danh_kiem.py', [], 0))
bo_kiem.append(('Nhân sự: gợi ý xếp ca', B, r'trung_tam\kiem\ns_xep_ca_kiem.py', [], 0))
bo_kiem.append(('Văn phòng theo phòng', B, r'trung_tam\kiem\vp_phong_kiem.py', [], 0))
bo_kiem.append(('Nhân sự: nhắc khi lâu không thao tác', B, r'trung_tam\kiem\ns_khong_dung_kiem.py', [], 0))
bo_kiem.append(('Báo ra màn hình khi đã đóng CRM', B, r'trung_tam\kiem\day_may_kiem.py', [], 0))
bo_kiem.append(('Tin tức ngoài giờ: báo khai sẵn, lọc tin, giờ làm', B, r'trung_tam\kiem\tin_tuc_kiem.py', [], 0))
bo_kiem.append(('Tin tức ngoài giờ: thêm, sửa, tắt báo', B, r'trung_tam\kiem\tin_bao_kiem.py', [], 0))
bo_kiem.append(('Tải địa chỉ ngoài: không vào mạng nội bộ', B, r'trung_tam\kiem\tai_ngoai_kiem.py', [], 0))
bo_kiem.append(('Bản đồ bộ não', B, r'trung_tam\kiem\bo_nao_kiem.py', [], 0))
bo_kiem.append(('Khách nhắn chưa ai trả lời', B, r'trung_tam\kiem\cho_khach_kiem.py', [], 0))
bo_kiem.append(('Nói chuyện riêng', B, r'trung_tam\kiem\noi_chuyen_kiem.py', [], 0))
bo_kiem.append(('Sổ yêu cầu', B, r'trung_tam\kiem\so_yeu_cau_kiem.py', [], 0))
bo_kiem.append(('Lộ trình phần mềm', B, r'trung_tam\kiem\lo_trinh_kiem.py', [], 0))
bo_kiem.append(('Hỏi thăm giữ kín người trả lời', B, r'trung_tam\kiem\hoi_tham_kiem.py', [], 0))
bo_kiem.append(('Duyệt việc', B, r'trung_tam\kiem\yc_duyet_kiem.py', [], 0))
bo_kiem.append(('Lịch sử duyệt lệnh', B, r'trung_tam\kiem\yc_lich_su_kiem.py', [], 0))
bo_kiem.append(('Giao việc cho đội qua lịch chạy', B, r'trung_tam\kiem\yc_giao_doi_kiem.py', [], 0))
bo_kiem.append(('Duyệt xong tự giao đội', B, r'trung_tam\kiem\yc_tu_giao_kiem.py', [], 0))
bo_kiem.append(('Tự giao đội: chỗ hở đã soát', B, r'trung_tam\kiem\yc_tu_giao_soat_kiem.py', [], 0))
bo_kiem.append(('Tự giao đội: một việc một phiên', B, r'trung_tam\kiem\yc_tu_giao_soat3_kiem.py', [], 0))
bo_kiem.append(('Tự giao đội: câu và số trên màn', B, r'trung_tam\kiem\yc_tu_giao_man_kiem.py', [], 0))
bo_kiem.append(('Giao ảo: đội đã đọc việc chưa', B, r'trung_tam\kiem\yc_nhan_kiem.py', [], 0))
bo_kiem.append(('Giao ảo: phiên đọc trễ', B, r'trung_tam\kiem\yc_nhan_tre_kiem.py', [], 0))
bo_kiem.append(('Giao ảo: tự giao lại tối đa một lần', B, r'trung_tam\kiem\yc_nhan_tu_giao_kiem.py', [], 0))
bo_kiem.append(('Mở máy như máy chủ thật', B, r'trung_tam\kiem\khoi_dong_kiem.py', [], 0))
bo_kiem.append(('Trả lời câu đội hỏi', B, r'trung_tam\kiem\yc_quyet_kiem.py', [], 0))
bo_kiem.append(('Khóa xem từ xa', B, r'trung_tam\kiem\xem_tu_xa_kiem.py', [], 0))
bo_kiem.append(('Sổ yêu cầu của nhân viên', B, r'trung_tam\kiem\yc_nv_kiem.py', [], 0))
bo_kiem.append(('Phòng Claude', B, r'trung_tam\kiem\phong_claude_kiem.py', [], 0))
bo_kiem.append(('Biển và sự vụ ở Phòng Claude', B, r'trung_tam\kiem\phong_viec_kiem.py', [], 0))
bo_kiem.append(('Claude báo tiến độ', B, r'trung_tam\kiem\claude_nhip_kiem.py', [], 0))
bo_kiem.append(('Ảnh trong Sổ yêu cầu', B, r'trung_tam\kiem\yc_anh_kiem.py', [], 0))
bo_kiem += [(f'Trợ lý: {t}', B, rf'trung_tam\kiem\{f}_kiem.py', [], 0) for f, t in (('tro_ly', 'bật tắt, ca làm'), ('tro_ly_nhac', 'nhắc giữa chiều'), ('tro_ly_bao_cao', 'báo cáo cuối ngày'), ('tro_ly_hoi', 'hỏi cách dùng'))]
bo_kiem.append(('Báo cáo sáng', B, r'trung_tam\kiem\bao_cao_sang_kiem.py', [], 0))
bo_kiem.append(('Bố trí như máy chủ: mã và dự án để riêng', B, r'trung_tam\kiem\goi_rieng_kiem.py', [], 0))
bo_kiem.append(('Kết nối và khóa: đổi khóa từ Trung tâm', B, r'trung_tam\kiem\khoa_ket_noi_kiem.py', [], 0))
bo_kiem.append(('Kết nối và khóa: xếp bốn nhóm', B, r'trung_tam\kiem\khoa_xep_kiem.py', [], 0))
bo_kiem.append(('Nơi đang dùng khóa CRM cấp', B, r'trung_tam\kiem\khoa_noi_dung_kiem.py', [], 0))
bo_kiem.append(('Khách từ landing', B, r'trung_tam\kiem\khach_web_kiem.py', [], 0))
bo_kiem.append(('Thẻ Điều phối', B, r'trung_tam\kiem\pl_dieu_phoi_kiem.py', [], 0))
bo_kiem.append(('Kiểm soát lỗi ban đêm', B, r'trung_tam\kiem\kiem_dem_kiem.py', [], 0))
bo_kiem.append(('CRM tự giao việc sửa lỗi', B, r'trung_tam\kiem\kd_tu_giao_kiem.py', [], 0))
bo_kiem.append(('Chọn sẵn việc sửa lỗi an toàn', B, r'trung_tam\kiem\kd_chac_kiem.py', [], 0))
bo_kiem.append(('Việc tự giao dừng ở nhánh', B, r'trung_tam\kiem\chan_tu_giao_kiem.py', [], 0))
bo_kiem.append(('Không lộ khóa trong kho mã', B, r'trung_tam\kiem\lo_khoa_kiem.py', [], 0))
bo_kiem.append(('Khách thuê: khởi tạo, tách dữ liệu, gói', B, r'trung_tam\kiem\khach_thue_kiem.py', [], 0))
bo_kiem.append(('Khách thuê: tải trọn dữ liệu khi rời đi', B, r'trung_tam\kiem\goi_roi_di_kiem.py', [], 0))
bo_kiem.append(('Khách thuê: khách mẫu, lọc danh sách, gợi ý theo ngành', B, r'trung_tam\kiem\khach_mau_kiem.py', [], 0))
bo_kiem.append(('Khách thuê: lần dùng, cần hỏi thăm, tiền AI', B, r'trung_tam\kiem\khach_ds_kiem.py', [], 0))
bo_kiem.append(('Chịu lỗi khi hệ thống ngoài hỏng', B, r'trung_tam\kiem\chiu_loi_kiem.py', [], 0))
bo_kiem.append(('Báo sớm, tự mở lại khi hỏng', B, r'trung_tam\kiem\bao_som_kiem.py', [], 0))
bo_kiem.append(('Tôn trọng giờ nghỉ, tin khẩn, ngoài giờ', B, r'trung_tam\kiem\gio_nghi_kiem.py', [], 0))
bo_kiem.append(('Chạy dồn: tệp đang mở không tăng', B, r'trung_tam\kiem\chay_don_kiem.py', [], 0))
bo_kiem += [(t, B, rf'trung_tam\kiem\{f}_kiem.py', [], 0) for f, t in (('cua_vao', 'Chặn truy cập lạ'), ('gon_ma', 'Rút gọn mã giao diện'), ('bat_thuong', 'Mở, xuất dữ liệu khác thường'), ('mat_khau', 'Băm mật khẩu, tự nâng'), ('hoi_lai', 'Màn thôi hỏi khi không có quyền'))]
bo_kiem.append(('Sao lưu, Google Drive, xóa dữ liệu mẫu', B, r'trung_tam\kiem\sao_luu_kiem.py', [], 0))  # gần cuối: bài này nén, mã hóa thật, chạy lúc máy bớt dồn
bo_kiem.append(('Chịu dồn', B, r'trung_tam\kiem\qua_tai_kiem.py', [], 0))  # để cuối: bài này đo tốc độ, phải chạy một mình
co = {os.path.basename(f) for _, _, f, _, _ in bo_kiem}  # bài kiểm mới viết mà quên khai ở trên thì tự thêm, không bài nào nằm ngoài lượt kiểm
bo_kiem[-1:-1] = [(f'Chưa khai trong chot.py: {f[:-3]}', B, os.path.join('trung_tam', 'kiem', f), [], 0) for f in sorted(os.listdir(os.path.join(B, 'trung_tam', 'kiem'))) if f.endswith('_kiem.py') and f not in co]
# Bài đọc cả ban-cat, .claude, BAN-DO-MA.md, LICH-SU-GOLIVE.md. Gói không mang các phần đó nên chạy ở kho nguồn: cùng một bản mã, vẫn kiểm đủ từng phép
CAN_KHO = {f'{x}_kiem.py' for x in ('lo_trinh', 'claude_nhip', 'noi_chuyen', 'phong_viec', 'phong_claude', 'cau_truc', 'cua_loi_doc', 'pl_chia', 'phong_ai', 'phong_lap_trinh', 'lo_khoa')}
assert CAN_KHO <= {os.path.basename(x[2]) for x in bo_kiem}, 'bài trong CAN_KHO đã đổi tên'
bo_kiem = [(n, nguon if os.path.basename(f) in CAN_KHO else c, f, a, ms) for n, c, f, a, ms in bo_kiem]
os.environ.update(PYTHONUTF8='1', HP_GIAI_MA=os.path.join(nguon, 'ban-cat', 'sao-luu', 'giai-ma.ps1'), HP_CANH_MA=os.path.join(nguon, 'ban-cat', 'canh'), HP_KHACH_MA=os.path.join(nguon, 'ban-cat', 'khach'), HP_DAI_MA=os.path.join(nguon, 'ban-cat', 'dai-viet-nam.py'))  # chương trình máy chủ của khách thuê không nằm trong gói, bài kiểm lấy từ nguồn
for x in ('CRM_DU_AN', 'KIEM_DU_AN'): os.environ.pop(x, None)
assert 'KIEM_DU_AN' in open(os.path.join(L, 'kiem_tra.py'), encoding='utf-8').read(), 'kiem_tra.py đổi cách chọn dự án'
PYC = os.path.join(BC, '.pyc-' + PY_MAY_CHU); os.environ.update(CK.dich_san(PYC, L, os.path.join(B, 'trung_tam'), os.path.join(B, 'du_an')))
f_gio = os.path.join(BC, 'thoi-gian-kiem.json'); gio = json.load(open(f_gio, encoding='utf-8')) if os.path.isfile(f_gio) else {}  # giây của lần trước, chỉ để xếp bộ lâu chạy trước
CHO_NEN = {'ct_sua_kiem.py', 'pl_luong_kiem.py', 'kiem_he_thong.py'}  # bài có vòng chờ máy chủ dựng số ở nền: máy đang nặng là hết giờ chờ, nên chạy riêng ở cuối
assert CHO_NEN <= {os.path.basename(x[2]) for x in bo_kiem}, 'bài trong CHO_NEN đã đổi tên'
def bo(n, cwd, f, a, ms):
    lenh = [sys.executable, '-X', 'utf8', '-B', os.path.join(cwd, f), *a]
    can = {'HP_GIAI_MA': r'sao-luu\giai-ma.ps1', 'HP_CANH_MA': 'canh', 'HP_KHACH_MA': 'khach'}; chu = open(lenh[4], encoding='utf-8').read()  # đường dẫn bài kiểm cần, lấy ở bản chính vì thư mục tạm đã dọn
    ps = f"cd '{cwd}'; $env:PYTHONUTF8='1'; " + ''.join(f"$env:{k}='{os.path.join(BC, v)}'; " for k, v in can.items() if k in chu) + f"$env:KIEM_DU_AN='{M if ms else ''}'; $env:CRM_DU_AN=$env:KIEM_DU_AN; & '{sys.executable}' -X utf8 -B '{f}' "
    return CK.Bo(n, lenh, cwd, dict(CRM_DU_AN=M, KIEM_DU_AN=M) if ms else {}, 1 if n.startswith('Sao lưu') else gio.get(n, 160 if n.startswith('lõi') else 60), mot_minh=n == 'Chịu dồn' or os.path.basename(f) in CHO_NEN, nang=2 if n.startswith('lõi') else 1, chay_lai=ps + ' '.join(a))  # Chịu dồn đo tốc độ, phải chạy một mình. Phần lõi nặng CPU: tính hai chỗ, không thì máy 4 nhân mở cả bốn phần một lúc và quá giờ
them = [CK.Bo(**{k: ([y.replace('{B}', B).replace('{PY}', sys.executable) for y in v] if k == 'lenh' else v.replace('{B}', B) if isinstance(v, str) else v) for k, v in x.items()}) for x in (json.load(open(os.environ['CHOT_THEM'], encoding='utf-8')) if os.environ.get('CHOT_THEM') else [])]
ds = [bo(*x) for x in bo_kiem] + them; ten_ = [x.ten for x in ds]; assert len(ten_) == len(set(ten_)), 'hai bộ kiểm trùng tên'
so = ph_so.So(os.environ['CHOT_SO']) if os.environ.get('CHOT_SO') else None
# Soi trước: vài bộ nhanh hay bắt lỗi khi ghép. Hỏng ở đây là dừng, khỏi chờ trọn bộ. Bộ có chữ "Soi trước" sẽ được chạy lại đầy đủ ở dưới, nên không tính vào kết quả
nho = nho_kiem.Nho(os.path.join(BC, 'nho-kiem.json'), B, nguon, GOC, PY_MAY_CHU)
nhom = ['lop', 'toc_do', *CK.nhom_doi(os.environ.get('CHOT_DOI', '').splitlines(), [x for x in NHOM if NANG.get(x, 5) <= 30 and x not in ('lop', 'toc_do')])]
con = lambda p: any(not (so and so.dat(b.ten)) and not nho.con_dung(b) for b in ds if b.ten.startswith(p))
truoc_ = [bo(f'Soi trước lõi {d}: {", ".join(nhom)}', L, 'kiem_tra.py', nhom, ms) for ms, d in enumerate(('An Cung', 'Msmile')) if con(f'lõi {d}')]
GOI_DAU = r"import re, sys; sys.path.insert(0, '.'); from trung_tam import tep; tep.trang(); n = tep.so_lieu()['tep_dau'] / 1000; t = int(re.search(r'(?m)^GOI_DAU = (\d+)', open('trung_tam/kiem_tra.py', encoding='utf-8').read())[1]); print(f'Gói đầu {n:.0f} nghìn byte, trần {t}', '' if n <= t else 'HỎNG: chuyển bớt sang gói tải sau'); sys.exit(n > t)"
truoc_.append(CK.Bo('Soi trước trần gói đầu Trung tâm', [sys.executable, '-X', 'utf8', '-B', '-c', GOI_DAU], B, chay_lai=f"cd '{B}'; & '{sys.executable}' -X utf8 -B trung_tam\\kiem_tra.py"))
truoc_ = [CK.replace(b, soi=True) for b in truoc_] + [b for b in ds if b.ten in ('Chất lượng mã', 'Bài hướng dẫn', 'Trang hướng dẫn', 'Dự án Dịch vụ: tạo, giao việc, tiến độ')]
print(f'Soi trước {len(truoc_)} bộ nhanh', flush=True)
kq, hong, chua = CK.chay_va_bao(truoc_, so, dung_som=True, nho=nho)
if hong: chua = [b.ten for b in ds if b.ten not in {k.ten for k in kq}]
else:
    da = {k.ten for k in kq if k.dat}
    kq2, hong, chua = CK.chay_va_bao([b for b in ds if b.ten not in da], so, dung_som=os.environ.get('CHOT_DUNG') == '1', lai='Trung tâm', nho=nho)  # Trung tâm có phép đo tốc độ, dễ sai khi máy đang nặng: chỉ mình nó hỏng thì chạy riêng lại đúng một lần
    kq += kq2
nho.dong()
if nho.mu: print('Luôn chạy lại khi mã đổi, vì có phần không theo dõi được:', '; '.join(f'{t} ({x})' for t, x in nho.mu.items()))
gio |= {k.ten: round(k.giay) for k in kq if not k.ten.startswith('Soi trước')}
json.dump(gio, open(f_gio, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
shutil.rmtree(os.path.join(PYC, os.path.splitdrive(B)[1].lstrip('\\/')), ignore_errors=True)
print(f'Tổng giờ máy của các bộ: {sum(k.cpu for k in kq):.0f} giây CPU')
for d in set(glob.glob(os.path.join(tempfile.gettempdir(), 'hp-he-*'))) - truoc: shutil.rmtree(d, ignore_errors=True)  # bản sao khách thật do lần kiểm này tạo
con = set(glob.glob(os.path.join(tempfile.gettempdir(), 'hp-he-*'))) - truoc
if con: print('CÒN SÓT bản sao dữ liệu, phải xóa tay:', *con)
if hong or chua: sys.exit(f'{len(hong)} bộ hỏng ({", ".join(hong)})' + (f', {len(chua)} bộ chưa chạy' if chua else '') + f', CHƯA đóng gói. Bản này để ở {B}')
r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(nguon, 'ban-cat', 'ra-soat', 'ket_qua.py'), 'tep', os.path.join(B, 'trung_tam', 'thu-tan-cong.json')], capture_output=True, text=True, encoding='utf-8', errors='replace'); print((r.stdout + r.stderr).strip()[-300:])
subprocess.run(['tar', '-czf', goi, '--exclude=__pycache__', '--exclude=lich-su', '--exclude=hinh', '--exclude=du_an.json', '--exclude=kich_ban.json', '--exclude=*.db', '--exclude=*.db-*',
                '--exclude=*.log', '--exclude=*.xlsx', '--exclude=*.csv', '-C', B, 'chay.py', 'loi', 'trung_tam', 'du_an'], check=True)
ds = subprocess.run(['tar', '-tzf', goi], capture_output=True, text=True, check=True).stdout.split()
xau = [x for x in ds if x.endswith(('.db', '.log', '.xlsx', '.csv', '.pem', 'du_an.json', 'kich_ban.json')) or 'mat-khau' in x]
if xau: os.remove(goi); sys.exit(f'Gói lẫn tệp không được mang: {xau[:5]}')
if so: so.xong(ten_, goi)
print(f'XONG {time.time() - bd:.0f} giây, {goi}, {os.path.getsize(goi) // 1024} KB, {len(ds)} mục')
