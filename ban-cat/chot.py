"""Chốt một bản để đưa lên: chép mã, chạy MỌI bộ kiểm song song, đạt hết mới đóng gói.
Dùng: python -X utf8 -B chot.py <tên> [nguồn]   -> ban-cat/chot-<tên>/ và ban-cat/chot-<tên>.tgz
Gói không mang dữ liệu, ảnh, du_an.json, kich_ban.json (quản trị sửa thẳng trên máy chủ)."""
import glob, msvcrt, os, re, shutil, socket, subprocess, sys, tempfile, time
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
bo = shutil.ignore_patterns('__pycache__', 'lich-su')
for d in ('loi', 'trung_tam', 'du_an'): shutil.copytree(os.path.join(nguon, d), os.path.join(B, d), ignore=bo)
r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(nguon, 'huong-dan', 'dung.py'), 'goi', os.path.join(B, 'trung_tam', 'web', 'huong-dan')], capture_output=True, text=True, encoding='utf-8', errors='replace')  # trang /huong-dan/ dựng từ đúng mã của gói
if r.returncode: shutil.rmtree(B, ignore_errors=True); sys.exit('Tài liệu hướng dẫn chưa dựng được:\n' + r.stdout + r.stderr)
for f in ('chay.py', 'kiem_he_thong.py'): shutil.copy2(os.path.join(nguon, f), B)
k = os.path.join(B, 'kiem_he_thong.py'); t = open(k, encoding='utf-8').read()
cu, moi = "os.path.join(H, 'du-lieu', ma, 'crm.db')", "os.path.join(os.path.dirname(os.path.dirname(H)), 'du-lieu', ma, 'crm.db')"
assert cu in t or moi in t; open(k, 'w', encoding='utf-8', newline='\n').write(t.replace(cu, moi))

def cong_trong():
    # Cổng cố định từng bị máy thử của phiên khác chiếm, bài kiểm gọi nhầm máy đó
    with socket.socket() as s: s.bind(('127.0.0.1', 0)); return str(s.getsockname()[1])
L = os.path.join(B, 'loi'); M = os.path.join(B, 'du_an', 'msmile')
# Bộ lõi chia năm phần cho mỗi dự án, An Cung một đợt, Msmile một đợt, các bộ khác đợt sau. Chạy chung một lúc thì máy quá tải, bộ lõi bị cắt giữa chừng
NHOM = [x.strip() for x in re.search(r'NHOM = \{.*? for f in \(([^)]*)\)\}', open(os.path.join(L, 'kiem_tra.py'), encoding='utf-8').read())[1].split(',')] + sorted(f[:-3] for f in os.listdir(os.path.join(L, 'kiem')) if f.endswith('.py'))
assert len(NHOM) == len(set(NHOM)) > 40, NHOM
NANG = dict(pos_di=100, pos_day=72, chat=56, pancake=50, pos_giu_tien=48, dong_bo=38, ma_tran_quyen=30, pos_ban=28, pos_xnt=26, pos_kho=26, pos_hanh_trinh=25, pos_sua_don=21, pos_gop=20)  # giây, đo 27/12; nhóm khác khoảng 5
PHAN = [[] for _ in range(5)]
for x in sorted(NHOM, key=lambda x: -NANG.get(x, 5)): min(PHAN, key=lambda p: sum(NANG.get(y, 5) for y in p)).append(x)
assert sorted(sum(PHAN, [])) == sorted(NHOM)
bo_kiem = [(f'lõi {d}, phần {i + 1}', L, 'kiem_tra.py', p, ms) for ms, d in enumerate(('An Cung', 'Msmile')) for i, p in enumerate(PHAN)] + [
           ('tên hàng An Cung', L, os.path.join(B, 'du_an', 'an-cung', 'kiem', 'kiem_ten_hang.py'), [], 0), ('riêng Msmile', L, M + r'\kiem\kiem_msmile.py', [], 1),
           ('POS Msmile', L, M + r'\kiem\kiem_pos.py', [], 1), ('số liệu Msmile', L, M + r'\kiem\kiem_so_lieu.py', [], 1), ('Phân tích Ads Msmile', L, M + r'\kiem\kiem_phan_tich.py', [], 1), ('Ads từ POS, Facebook', L, M + r'\kiem\kiem_ads_that.py', [], 1), ('Tăng, tắt, lên camp Msmile', L, M + r'\kiem\kiem_dao_ads.py', [], 1), ('Điều khiển Facebook', L, M + r'\kiem\kiem_fb_lenh.py', [], 1), ('tạo dự án', B, r'trung_tam\kiem\du_an_moi.py', ['8881'], 0),
           ('Trung tâm', B, r'trung_tam\kiem_tra.py', [cong_trong()], 0), ('sau proxy', B, r'trung_tam\kiem\sau_proxy.py', [], 0), ('dữ liệu thật (bản sao)', B, 'kiem_he_thong.py', [], 0)]
tam = tempfile.mkdtemp(prefix='chot-log-'); truoc = set(glob.glob(os.path.join(tempfile.gettempdir(), 'hp-he-*'))); bd = time.time(); chay = []
bo_kiem.append(('Sổ lỗi', B, r'trung_tam\kiem\so_loi_kiem.py', [], 0))
bo_kiem.append(('Phân luồng, chống ghi trùng', B, r'trung_tam\kiem\phan_luong_kiem.py', [], 0))
bo_kiem.append(('Sức khỏe hệ thống', B, r'trung_tam\kiem\suc_khoe_kiem.py', [], 0))
bo_kiem.append(('Chất lượng mã', B, r'trung_tam\kiem\ra_ma_kiem.py', [], 0))
bo_kiem.append(('Thông báo, Cài đặt hệ thống', B, r'trung_tam\kiem\thong_bao_kiem.py', [], 0))
bo_kiem.append(('Thống kê sử dụng', B, r'trung_tam\kiem\su_dung_kiem.py', [], 0))
bo_kiem.append(('Trang hướng dẫn', B, r'trung_tam\kiem\huong_dan_kiem.py', [], 0))
bo_kiem.append(('Link từng màn, chặn Google', B, r'trung_tam\kiem\xem_man_kiem.py', [], 0))
bo_kiem.append(('Kiểm tra dữ liệu', B, r'trung_tam\kiem\kiem_so_kiem.py', [], 0))
bo_kiem.append(('Kiểm dữ liệu quảng cáo Msmile', L, M + r'\kiem\kiem_so_qc.py', [], 1))
bo_kiem.append(('Mọi màn Msmile cùng một nguồn số', L, M + r'\kiem\kiem_mot_nguon.py', [], 1))
bo_kiem.append(('Tổng quan 360', B, r'trung_tam\kiem\toan_canh_kiem.py', [], 0))
bo_kiem += [(f'Nhân sự: {t}', B, rf'trung_tam\kiem\ns_{f}_kiem.py', [], 0) for f, t in (('cham_cong', 'chấm công'), ('bang_cong', 'bảng công'), ('don_tu', 'đơn từ'), ('ho_so', 'hồ sơ'), ('kiem_nhiem', 'kiêm nhiệm nhiều phòng'), ('chuc_danh', 'chức danh'), ('luong', 'bảng lương'), ('quyen', 'phân quyền'))]
bo_kiem.append(('Gửi tin, giao việc, theo dõi', B, r'trung_tam\kiem\gui_giao_kiem.py', [], 0))
bo_kiem.append(('Mục tiêu, giao việc', B, r'trung_tam\kiem\muc_tieu_kiem.py', [], 0))
bo_kiem.append(('Mục tiêu theo cây, nhịp, phiếu rà', B, r'trung_tam\kiem\mt_sau_kiem.py', [], 0))
bo_kiem.append(('Phiếu việc, bảng việc', B, r'trung_tam\kiem\viec_day_du_kiem.py', [], 0))
bo_kiem.append(('Dự án Dịch vụ: tạo, giao việc, tiến độ', B, r'trung_tam\kiem\viec_dv_kiem.py', [], 0))
bo_kiem.append(('Cổng đối tác: mời, đăng nhập, chỉ thấy phần được chia', B, r'trung_tam\kiem\doi_tac_kiem.py', [], 0))
bo_kiem.append(('Phối hợp, chia sẻ, phản hồi việc', B, r'trung_tam\kiem\viec_phoi_hop_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ', B, r'trung_tam\kiem\trao_doi_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ: ghim, xóa, thu hồi', B, r'trung_tam\kiem\trao_doi_ghim_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ: nhóm của dự án', B, r'trung_tam\kiem\trao_doi_du_an_kiem.py', [], 0))
bo_kiem.append(('Chat nội bộ: vào lại nhóm, đổi dự án, trưởng nhóm bị khóa', B, r'trung_tam\kiem\trao_doi_quyen_kiem.py', [], 0))
bo_kiem.append(('Nhân sự: điểm danh', B, r'trung_tam\kiem\ns_diem_danh_kiem.py', [], 0))
bo_kiem.append(('Văn phòng theo phòng', B, r'trung_tam\kiem\vp_phong_kiem.py', [], 0))
bo_kiem.append(('Nhân sự: nhắc khi lâu không thao tác', B, r'trung_tam\kiem\ns_khong_dung_kiem.py', [], 0))
bo_kiem.append(('Báo ra màn hình khi đã đóng CRM', B, r'trung_tam\kiem\day_may_kiem.py', [], 0))
bo_kiem.append(('Bản đồ bộ não', B, r'trung_tam\kiem\bo_nao_kiem.py', [], 0))
bo_kiem += [(f'Trợ lý: {t}', B, rf'trung_tam\kiem\{f}_kiem.py', [], 0) for f, t in (('tro_ly', 'bật tắt, ca làm'), ('tro_ly_nhac', 'nhắc giữa chiều'), ('tro_ly_bao_cao', 'báo cáo cuối ngày'), ('tro_ly_hoi', 'hỏi cách dùng'))]
bo_kiem.append(('Bố trí như máy chủ: mã và dự án để riêng', B, r'trung_tam\kiem\goi_rieng_kiem.py', [], 0))
bo_kiem.append(('Khách thuê: khởi tạo, tách dữ liệu, gói', B, r'trung_tam\kiem\khach_thue_kiem.py', [], 0))
bo_kiem.append(('Báo sớm, tự mở lại khi hỏng', B, r'trung_tam\kiem\bao_som_kiem.py', [], 0))
bo_kiem.append(('Chạy dồn: tệp đang mở không tăng', B, r'trung_tam\kiem\chay_don_kiem.py', [], 0))
bo_kiem += [(t, B, rf'trung_tam\kiem\{f}_kiem.py', [], 0) for f, t in (('cua_vao', 'Chặn truy cập lạ'), ('gon_ma', 'Rút gọn mã giao diện'), ('bat_thuong', 'Mở, xuất dữ liệu khác thường'), ('mat_khau', 'Băm mật khẩu, tự nâng'), ('hoi_lai', 'Màn thôi hỏi khi không có quyền'))]
bo_kiem.append(('Sao lưu, Google Drive, xóa dữ liệu mẫu', B, r'trung_tam\kiem\sao_luu_kiem.py', [], 0))  # gần cuối: bài này nén, mã hóa thật, chạy lúc máy bớt dồn
bo_kiem.append(('Chịu dồn', B, r'trung_tam\kiem\qua_tai_kiem.py', [], 0))  # để cuối: bài này đo tốc độ, phải chạy một mình
os.environ['HP_CANH_MA'] = os.path.join(nguon, 'ban-cat', 'canh')
os.environ['HP_KHACH_MA'] = os.path.join(nguon, 'ban-cat', 'khach')  # chương trình máy chủ của khách thuê không nằm trong gói, bài kiểm lấy từ nguồn
def mo(i):
    n, cwd, f, a, ms = bo_kiem[i]
    env = {**os.environ, 'PYTHONUTF8': '1', 'HP_GIAI_MA': os.path.join(nguon, 'ban-cat', 'sao-luu', 'giai-ma.ps1')}; env.pop('CRM_DU_AN', None)
    env.pop('KIEM_DU_AN', None)
    if ms: env['CRM_DU_AN'] = env['KIEM_DU_AN'] = M  # kiem_tra.py chỉ đọc KIEM_DU_AN
    log = open(os.path.join(tam, f'{i}.txt'), 'w+', encoding='utf-8', errors='replace')
    chay.append([n, subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(cwd, f), *a], cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT), log, None])
# Mỗi đợt mở tối đa 16 bộ một lúc: mở hết hơn 40 bộ thì máy 8 nhân quá tải, phép kiểm có đo giờ hỏng ngẫu nhiên
for dot in (range(5), range(5, 10), range(10, len(bo_kiem) - 1), range(len(bo_kiem) - 1, len(bo_kiem))):
    cho = list(dot)
    while cho or any(c[3] is None for c in chay):
        while cho and sum(c[3] is None for c in chay) < 16:
            mo(cho.pop(0)); chay[-1].append(time.time())
        for c in chay:
            if c[3] is not None: continue
            if c[1].poll() is not None: c[3] = time.time() - c[4]
            elif time.time() - c[4] > 300:  # quá giờ: tính là hỏng
                subprocess.run(['taskkill', '/T', '/F', '/PID', str(c[1].pid)], capture_output=True); c[3] = -1
        time.sleep(.1)
assert 'KIEM_DU_AN' in open(os.path.join(L, 'kiem_tra.py'), encoding='utf-8').read(), 'kiem_tra.py đổi cách chọn dự án'
hong = 0
for n, p, log, giay, _ in chay:
    log.seek(0); d = [x for x in log.read().splitlines() if x.strip()]; dat = giay >= 0 and p.returncode == 0; hong += not dat; log.close()
    print(f"{'ĐẠT ' if dat else 'HỎNG'} {n} ({'quá giờ' if giay < 0 else f'{giay:.0f} giây'}): {d[-1][:150] if d else 'không in gì'}")
    if not dat: print('\n'.join('    ' + x[:220] for x in ([x for x in d if 'HỎNG' in x or 'Error' in x][:8] or d[-8:])))
if [c[0] for c in chay if c[3] < 0 or c[1].returncode] == ['Trung tâm']:  # bộ này có phép đo tốc độ, dễ sai khi máy đang nặng: chạy riêng lại đúng một lần, vẫn hỏng là hỏng
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', r'trung_tam\kiem_tra.py', cong_trong()], cwd=B, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1'}, timeout=120)
    hong = int(r.returncode != 0); print('Trung tâm chạy riêng lại:', 'ĐẠT' if not hong else 'VẪN HỎNG', '\n'.join(x for x in r.stdout.splitlines() if 'SAI' in x or 'phép kiểm' in x))
for d in set(glob.glob(os.path.join(tempfile.gettempdir(), 'hp-he-*'))) - truoc: shutil.rmtree(d, ignore_errors=True)  # bản sao khách thật do lần kiểm này tạo
con = set(glob.glob(os.path.join(tempfile.gettempdir(), 'hp-he-*'))) - truoc
if con: print('CÒN SÓT bản sao dữ liệu, phải xóa tay:', *con)
if hong: sys.exit(f'{hong} bộ hỏng, CHƯA đóng gói. Bản này để ở {B}')
r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(nguon, 'ban-cat', 'ra-soat', 'ket_qua.py'), 'tep', os.path.join(B, 'trung_tam', 'thu-tan-cong.json')], capture_output=True, text=True, encoding='utf-8', errors='replace'); print((r.stdout + r.stderr).strip()[-300:])
subprocess.run(['tar', '-czf', goi, '--exclude=__pycache__', '--exclude=lich-su', '--exclude=hinh', '--exclude=du_an.json', '--exclude=kich_ban.json', '--exclude=*.db', '--exclude=*.db-*',
                '--exclude=*.log', '--exclude=*.xlsx', '--exclude=*.csv', '-C', B, 'chay.py', 'loi', 'trung_tam', 'du_an'], check=True)
ds = subprocess.run(['tar', '-tzf', goi], capture_output=True, text=True, check=True).stdout.split()
xau = [x for x in ds if x.endswith(('.db', '.log', '.xlsx', '.csv', '.pem', 'du_an.json', 'kich_ban.json')) or 'mat-khau' in x]
if xau: os.remove(goi); sys.exit(f'Gói lẫn tệp không được mang: {xau[:5]}')
print(f'XONG {time.time() - bd:.0f} giây, {goi}, {os.path.getsize(goi) // 1024} KB, {len(ds)} mục')
