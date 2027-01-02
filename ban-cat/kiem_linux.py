"""Chạy bài kiểm lõi và Trung tâm trên Linux: máy cloud và GitHub (.github/workflows/kiem.yml) dùng chung tệp này.
  python3 -X utf8 -B ban-cat/kiem_linux.py                    chạy hết
  python3 -X utf8 -B ban-cat/kiem_linux.py loi-msmile         chỉ một phần: loi-an-cung, loi-msmile, trung-tam. Thêm -1, -2 để chạy nửa phần, như GitHub
  python3 -X utf8 -B ban-cat/kiem_linux.py trung-tam --chi trao_doi,ns_luong    chỉ bộ có tên chứa một trong các chữ này
  thêm --cung 2 để đổi số bộ chạy cùng lúc (mặc định bằng số nhân của máy), --liet-ke để chỉ xem danh sách
Đạt hết mới thoát mã 0. Bộ nào không chạy được trên Linux phải nằm trong BO_QUA kèm lý do và luôn được in ra.
Đây chỉ là vòng báo sớm. Trước khi gộp vẫn phải qua trọn bộ của chot.py trên Windows: ở đó còn các bộ nêu ở NGOAI."""
import argparse
import glob
import os
import re
import resource
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHAN_LOI = 8  # chia lõi mỗi dự án thành mấy bộ. Một bộ chạy trên một nhân, nên bộ dài nhất quyết định phải chờ bao lâu
MANH = {'trung-tam': 3}  # chia mỗi phần cho mấy máy GitHub, không ghi là 2. Trung tâm dài nhất nên ba máy. Đổi số này thì sửa cả matrix, outputs, SO, SO_PHAN trong kiem.yml
# Giây của các bộ dài ở Trung tâm, đo trên GitHub 01/01/2027, để chia đều các máy. Lệch nhiều thì cuối lượt kiểm có dòng nhắc kèm số mới. Bộ không ghi tính 5 giây, sai số chỉ làm lệch giờ chờ
NANG_TT = dict(cau_truc_kiem=95, viec_dv_kiem=69, trao_doi_quyen_kiem=64, ct_db_kiem=63, kd_tu_giao_kiem=55, nv_ai_phong_kiem=52, gio_nghi_kiem=49, ct_sua_kiem=44, nv_ai_kiem=39, nv_ai_nhan_kiem=22, nv_ai_chuyen_kiem=22, qua_tai_kiem=38, kiem_dem_kiem=34, kiem_tra=34, ct_loi_kiem=33,
               suc_khoe_kiem=31, huong_dan_quyen_kiem=29, kd_chac_kiem=29, du_an_moi=27, on_dinh_kiem=27, trao_doi_nhanh_kiem=26, xem_tu_xa_kiem=25, khach_thue_kiem=24, ra_ma_kiem=22, sau_proxy=22, da_tinh_nang_kiem=19, sao_luu_kiem=19, trao_doi_kiem=19,
               pl_luong_kiem=18, chuyen_khach_kiem=17, doi_tac_kiem=17, thong_bao_kiem=17, viec_ngay_kiem=17, hoi_tham_kiem=16, mo_du_an_kiem=16, chay_don_kiem=15, toan_canh_kiem=15, noi_chuyen_kiem=14, phong_lap_trinh_kiem=14, khoa_ket_noi_kiem=13, tri_thuc_kiem=13,
               tu_len_kiem=13, bo_nao_kiem=12, mat_khau_kiem=12, pl_chia_kiem=12, uu_tien_kiem=12, tc_cua_kiem=11, trao_doi_link_kiem=11, gioi_thieu_kiem=10, khach_mau_kiem=10, luoi_hay_loi_kiem=10, ns_diem_danh_kiem=10, nv_ai_ca_cn_kiem=10, tc_tu_xa_kiem=10)
NHAN = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else 2
HET_GIO = 900  # giây cho một bộ
BO_QUA = {}  # tệp: lý do không chạy được trên Linux
if hasattr(os, 'geteuid') and not os.geteuid():
    BO_QUA['trung_tam/kiem/khach_thue_kiem.py'] = 'đang chạy bằng quyền root: chương trình khach-crm thấy root thì làm trên thư mục thật của máy, không chịu làm trong thư mục tạm. GitHub chạy quyền thường nên có bộ này'
NGOAI = {  # không nằm trong lượt này, in ra để không ai tưởng là đã kiểm
    'huong-dan/kiem.py': 'chạy được trên Linux nhưng chưa đưa vào',
    'kiem_he_thong.py': 'cần bản sao dữ liệu thật, chỉ có trên máy của chủ dự án',
    'ban-cat/ra-soat/, ban-cat/xem-man.py': 'cần thư mục dữ liệu mẫu chỉ có trên máy của chủ dự án',
    'ban-cat/kiem-*.py': 'công cụ phát hành, chỉ chạy trên Windows',
}
MOT_MINH = ('trung_tam/kiem_tra.py', 'trung_tam/kiem/qua_tai_kiem.py')  # có phép đo tốc độ: chạy sau cùng, không bộ nào chạy cùng
# Nhóm lõi có phép đo giờ trên việc nặng nhân máy. kiem_tra.py chạy 7 nhóm một lúc trong cùng một tiến trình, nên ở chung bộ cũng đủ làm số đo sai: mỗi nhóm một bộ riêng, chạy sau cùng một mình
# pos_xnt, pos_doi_chieu cũng đo giờ nhưng phần lớn là ngồi chờ, chưa trượt lần nào. Đo khi chạy chung: 0,8 giây trên ngưỡng 2 và 0,02 trên 1,2. Chạy riêng tốn thêm hơn 30 giây nên để chung; trượt thì thêm vào đây
LOI_DO_GIO = {'nhan_dien': 9, 'tang_toc': 4}  # giây, đo ở máy cloud 29/12
CHAY_LAI = 3  # hỏng nhiều hơn chừng này bộ thì là lỗi thật, không chạy lại
DONG_HONG = re.compile(r'^\s*(?:HỎNG|SAI)\b')


def doc(*p):
    with open(os.path.join(H, *p), encoding='utf-8') as f:
        return f.read()


def nhom_loi():
    """Các nhóm của loi/kiem_tra.py chia thành PHAN_LOI phần nặng ngang nhau, rồi tách mỗi nhóm của LOI_DO_GIO ra một phần riêng ở cuối. Số giây từng nhóm lấy từ NANG trong chot.py, để chỉ có một nơi ghi."""
    ten = [x.strip() for x in re.search(r'NHOM = \{.*? for f in \(([^)]*)\)\}', doc('loi', 'kiem_tra.py'))[1].split(',')]
    ten += sorted(f[:-3] for f in os.listdir(os.path.join(H, 'loi', 'kiem')) if f.endswith('.py'))
    nang = {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', re.search(r'(?m)^NANG = dict\((.*?)\)', doc('ban-cat', 'chot.py'))[1])}
    assert len(ten) == len(set(ten)) > 40 and nang and set(LOI_DO_GIO) <= set(ten), 'không đọc được danh sách nhóm kiểm lõi'
    phan = [[] for _ in range(PHAN_LOI)]
    for x in sorted(ten, key=lambda x: -nang.get(x, 5)):
        min(phan, key=lambda p: sum(nang.get(y, 5) for y in p)).append(x)
    phan = [[x for x in p if x not in LOI_DO_GIO] for p in phan] + [[x] for x in LOI_DO_GIO]
    assert sorted(sum(phan, [])) == sorted(ten) and all(phan), 'chia nhóm lõi bị sót hoặc trùng'  # phần trống thì kiem_tra.py chạy hết mọi nhóm
    return phan


def mot_minh(b):
    """Bộ có phép đo tốc độ, phải chạy khi không bộ nào khác chạy."""
    return b[1] in MOT_MINH or b[1] == 'loi/kiem_tra.py' and not set(b[2]).isdisjoint(LOI_DO_GIO)


def chia(ds, so=2):
    """Chia các bộ của một phần thành so mảnh nặng ngang nhau. Bộ phải chạy một mình thì chia trước, vì nó giữ cả máy."""
    def nang(b):
        ten = os.path.basename(b[1])[:-3]
        giay = NANG_TT.get(ten, 5) if b[1].startswith('trung_tam/') else LOI_DO_GIO.get(b[2][0], 60) if b[2] else 10
        return giay * (4 if mot_minh(b) else 1)
    manh = [[] for _ in range(so)]
    for b in sorted(ds, key=lambda b: (not mot_minh(b), -nang(b))):
        min(manh, key=lambda m: sum(map(nang, m))).append(b)
    assert sorted(b[0] for m in manh for b in m) == sorted(b[0] for b in ds) and all(manh), 'chia mảnh bị sót hoặc trùng bộ'
    return manh


def danh_sach():
    """{phần: [(tên bộ, tệp, tham số, biến môi trường)]}. Tệp *_kiem.py mới viết thì tự vào, không phải khai."""
    ds = {f'loi-{ma}': [(f'lõi {ma}, phần {i + 1}' if i < PHAN_LOI else f'lõi {ma}, đo giờ {p[0]}', 'loi/kiem_tra.py', p, {'KIEM_DU_AN': ma}) for i, p in enumerate(nhom_loi())] for ma in ('an-cung', 'msmile')}
    for f in sorted(glob.glob(os.path.join(H, 'du_an', '*', 'kiem', 'kiem_luoi.py'))):  # lưới an toàn của đường riêng từng dự án
        ma = os.path.relpath(f, H).replace(os.sep, '/').split('/')[1]
        ds[f'loi-{ma}'].append((f'đường riêng {ma}', os.path.relpath(f, H), [], {}))
    le = sorted(os.path.relpath(f, H) for f in glob.glob(os.path.join(H, 'trung_tam', 'kiem', '*_kiem.py')))
    assert len(le) > 40, 'không thấy các bài kiểm của Trung tâm'
    ds['trung-tam'] = [(os.path.basename(f)[:-3], f, [], {}) for f in ('trung_tam/kiem/sau_proxy.py', 'trung_tam/kiem/du_an_moi.py', *le)] + [('kiem_tra (Trung tâm)', 'trung_tam/kiem_tra.py', [], {})]
    for f in sorted(glob.glob(os.path.join(H, 'du_an', '*', 'kiem', 'kiem_*.py'))):  # bài riêng của từng dự án, cả thảy chừng 30 giây. Không qua máy Windows thì chỉ chỗ này chạy chúng
        ma, ten = os.path.relpath(f, H).replace(os.sep, '/').split('/')[1], os.path.basename(f)[:-3]
        if ten != 'kiem_luoi':
            ds.get(f'loi-{ma}', ds['loi-an-cung']).append((f'{ten} ({ma})', os.path.relpath(f, H), [], {}))
    return {f'{k}-{i}': m for k, v in ds.items() for i, m in enumerate(chia(v, MANH.get(k, 2)), 1)}


def chay(bo):
    """Trả (tên, đạt, giây, lý do, chữ in ra). Mã thoát 0 mà có dòng HỎNG, SAI hoặc không in gì thì vẫn tính là hỏng."""
    ten, tep, ts, them = bo
    bd, ly = time.time(), ''
    with tempfile.TemporaryFile('w+', encoding='utf-8', errors='replace') as f:
        # Nhóm tiến trình riêng: quá giờ hay xong thì tắt cả máy chủ thử còn sót của đúng bộ này
        p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(H, tep), *ts], cwd=H, env={**os.environ, **them}, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            ma = p.wait(HET_GIO)
        except subprocess.TimeoutExpired:
            ma, ly = 1, f'quá {HET_GIO} giây, đã tắt'
        finally:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
        f.seek(0)
        ra = f.read()
    if ma:
        ly = ly or f'mã thoát {ma}'
    elif not ra.strip():
        ly = 'mã thoát 0 nhưng không in gì'
    elif any(DONG_HONG.match(x) for x in ra.splitlines()):
        ly = 'mã thoát 0 nhưng có dòng báo hỏng'
    return ten, not ly, time.time() - bd, ly, ra


def nang_cu(kq):
    """Bộ của Trung tâm chạy lệch quá gấp đôi và quá 15 giây so với NANG_TT: bảng cân nặng đã cũ, các máy chia không đều. kq: [(tên tệp, giây)]."""
    return {t: round(g) for t, g in kq if abs(g - (cu := NANG_TT.get(t, 5))) > 15 and not .5 <= g / cu <= 2}


def cuoi(ra):
    return next((x.strip()[:150] for x in reversed(ra.splitlines()) if x.strip()), '')


def in_hong(ten, ly, ra):
    dong = ra.splitlines()
    print(f'\n===== HỎNG: {ten} ({ly}) =====')
    ro = [x for x in dong if DONG_HONG.match(x)]
    for x in ro:
        print(x[:1500])
    print(f'----- {min(len(dong), 80)} dòng cuối trong {len(dong)} dòng -----')
    print('\n'.join(x[:1500] for x in dong[-80:]), flush=True)


def xep_hang(noi=print, tep=None):
    """Mỗi máy một bộ kiểm nặng một lúc. Bộ sau chờ, vì chạy chồng nhau thì cả hai chậm và phép đo giờ hỏng oan. Giữ tệp trả về tới hết lượt.
    Khóa của hệ điều hành: tiến trình chết thì khóa tự nhả, không có tệp khóa mồ côi."""
    if os.environ.get('GITHUB_ACTIONS'):
        return None
    import fcntl
    f = open(tep or os.path.join(tempfile.gettempdir(), f'hp-kiem-{os.getuid()}.khoa'), 'a')
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        bd = time.time()
        noi('Máy đang chạy một bộ kiểm khác, đang xếp hàng chờ tới lượt', flush=True)
        fcntl.flock(f, fcntl.LOCK_EX)
        noi(f'Tới lượt, đã chờ {time.time() - bd:.0f} giây', flush=True)
    return f


def main():
    phan = danh_sach()
    goc = sorted({k.rpartition('-')[0] for k in phan})
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('phan', nargs='*', help=', '.join([*goc, *phan]))
    p.add_argument('--chi', default='')
    p.add_argument('--cung', type=int, default=NHAN)
    p.add_argument('--liet-ke', dest='liet_ke', action='store_true')
    a = p.parse_args()
    if la := [x for x in a.phan if x not in phan and x not in goc]:
        p.error(f'không có phần {", ".join(la)}; chọn trong: {", ".join([*goc, *phan])}')
    chu = [x for x in a.chi.split(',') if x]
    ds = [b for k in phan if not a.phan or k in a.phan or k.rpartition('-')[0] in a.phan for b in phan[k] if not chu or any(x in b[0] or x in b[1] for x in chu)]
    if not ds or a.cung < 1:
        sys.exit('DỪNG: không có bộ nào để chạy')
    if sai := [f for f in BO_QUA if not os.path.isfile(os.path.join(H, f))]:
        sys.exit(f'DỪNG: BO_QUA nêu tệp không còn: {", ".join(sai)}')
    bo_qua, ds = [b for b in ds if b[1] in BO_QUA], [b for b in ds if b[1] not in BO_QUA]

    os.environ.update(TZ='Asia/Ho_Chi_Minh', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')  # phần mềm tính ngày theo giờ Việt Nam
    os.environ.setdefault('TEMP', tempfile.gettempdir())  # vài bài kiểm viết trên Windows đọc thẳng biến này
    time.tzset()
    if time.strftime('%z') != '+0700':
        sys.exit('DỪNG: máy thiếu dữ liệu múi giờ Asia/Ho_Chi_Minh (gói tzdata)')
    for x in ('KIEM_DU_AN', 'CRM_DU_AN'):
        os.environ.pop(x, None)
    print(f"Python {sys.version.split()[0]}, {NHAN} nhân, {len(ds)} bộ, {a.cung} bộ cùng lúc, giờ Việt Nam {time.strftime('%d/%m %H:%M')}")
    if sys.version_info[:2] != (3, 14):
        print('LƯU Ý: máy chủ chạy Python 3.14, bản ở đây khác')
    for b in bo_qua:
        print(f'  BỎ QUA {b[0]}: {BO_QUA[b[1]]}')
    for k, v in NGOAI.items():
        print(f'  NGOÀI LƯỢT NÀY {k}: {v}')
    if a.liet_ke:
        for b in ds:
            print(f'  {b[0]}: {b[1]} {" ".join(b[2])}')
        return 0
    sys.stdout.flush()
    giu = xep_hang() if len(ds) > NHAN else None  # noqa: F841, giữ khóa tới hết hàm

    khoa, kq, bd = threading.Lock(), [], time.time()

    def lam(b):
        r = chay(b)
        with khoa:
            kq.append(r)
            print(f"  {'ĐẠT ' if r[1] else 'HỎNG'} {r[2]:5.0f} giây  {r[0]}: {cuoi(r[4]) if r[1] else r[3]}", flush=True)
    with ThreadPoolExecutor(a.cung) as ex:
        list(ex.map(lam, [b for b in ds if not mot_minh(b)]))
    for b in ds:
        if mot_minh(b):
            lam(b)
    hong = [r for r in kq if not r[1]]
    for r in hong:
        in_hong(r[0], r[3], r[4])
    chap = []
    if len(hong) <= CHAY_LAI:  # máy nặng làm phép có đo giờ hỏng oan: chạy riêng lại đúng một lần, và luôn nói ra là đã từng hỏng
        for r in [r for r in hong if 'quá ' not in r[3]]:
            lai = chay(next(b for b in ds if b[0] == r[0]))
            print(f"\nChạy riêng lại {r[0]}: {'ĐẠT' if lai[1] else 'VẪN HỎNG, ' + lai[3]}, {lai[2]:.0f} giây", flush=True)
            if lai[1]:
                chap.append(r[0])
                hong.remove(r)
            else:
                in_hong(r[0] + ', lần chạy riêng', lai[3], lai[4])
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    print(f'\nKẾT QUẢ: {len(kq) - len(hong)} bộ đạt, {len(hong)} bộ hỏng, {len(bo_qua)} bộ bỏ qua, {time.time() - bd:.0f} giây, {c.ru_utime + c.ru_stime:.0f} giây CPU')
    if chap:
        print(('::warning::' if os.environ.get('GITHUB_ACTIONS') else 'LƯU Ý: ') + 'Hỏng khi chạy chung, đạt khi chạy riêng: ' + '; '.join(chap) + '. Lặp lại nhiều lần thì phải xem, đừng bỏ qua')
    if os.environ.get('GITHUB_OUTPUT'):  # bước ghi sổ kết quả của GitHub cộng các phần lại
        phep = sum(int(m[1]) for r in kq if r[1] for m in [re.search(r'(\d+)/\1\b', cuoi(r[4]))] if m)
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            f.write(f"{'_'.join(a.phan).replace('-', '_')}={len(kq) - len(hong)} {phep}\n")
    tep = {b[0]: os.path.basename(b[1])[:-3] for b in ds if b[1].startswith('trung_tam/')}
    if os.environ.get('GITHUB_ACTIONS') and (cu := nang_cu([(tep[r[0]], r[2]) for r in kq if r[1] and r[0] in tep])):  # máy khác nhanh chậm khác nhau, chỉ số của GitHub mới dùng được
        print('::notice::Bảng NANG_TT trong ban-cat/kiem_linux.py đã cũ, sửa cho các máy xong cùng lúc: ' + ', '.join(f'{k}={v}' for k, v in cu.items()))
    if hong:
        print('HỎNG: ' + '; '.join(r[0] for r in hong))
    return 1 if hong or len(kq) != len(ds) else 0


if __name__ == '__main__':
    if os.name == 'nt':
        sys.exit('DỪNG: tệp này cho Linux. Trên Windows dùng viec.py gop (chot.py chạy trọn bộ)')
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
