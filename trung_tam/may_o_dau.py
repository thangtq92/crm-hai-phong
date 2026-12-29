"""RAM và ổ đĩa của máy chủ đang nằm ở đâu, và bốn con số trước, sau của nút Tăng tốc. Chỉ đọc.

RAM: Linux ghi sẵn từng dịch vụ đang giữ bao nhiêu (cgroup), riêng CRM thì tách tiếp theo từng chương trình. Chỉ tính phần chương trình thật sự giữ;
phần máy tạm giữ tệp cho nhanh (bộ đệm) kể riêng vì cần là máy lấy lại ngay.
Ổ đĩa: đo mỗi ngày một lần cùng giam_sat.dung_luong. Chỗ CRM không có quyền đọc thì lấy số của chương trình trông CRM (ban-cat/canh, chạy bằng quyền quản trị);
chưa có nữa thì gom vào dòng chưa đo được, không đoán. Chủ hệ thống xem được từng phần, Lãnh đạo chỉ thấy tổng; khách thuê chỉ thấy phần của mình. Không trả đường dẫn hay tên tệp nào."""
import os
import re
import shutil
import threading
import time

from . import du_an, giam_sat, goi_thue, nen, soi_tien_trinh, suc_khoe
from .nen import hom_nay, lui_ngay, route

PROC, CG = os.environ.get('HP_PROC') or '/proc', os.environ.get('HP_CG') or '/sys/fs/cgroup'  # đổi được để thử trên máy không phải Linux
IT, NHO = 12, 15  # dịch vụ dưới ngần này MB thì gộp chung; giây nhớ kết quả
DEM = ('anon', 'shmem', 'slab_unreclaimable', 'kernel_stack', 'pagetables')  # phần máy không tự lấy lại được
TEN = (('demo', 'demo', 'Trang dùng thử'), ('crm-khach', 'khach', 'Khách thuê'), ('fail2ban', 'he', 'Chặn dò mật khẩu'), ('fwupd', 'he', 'Tìm bản cập nhật phần cứng'), ('journald', 'he', 'Nhật ký hệ thống'),
       ('caddy', 'he', 'Cổng web'), ('unattended|apt|packagekit', 'he', 'Tự cập nhật hệ điều hành'), ('snapd', 'he', 'Kho phần mềm Ubuntu'), (r'^user@|session', 'he', 'Phiên làm việc của quản trị'), ('multipath', 'he', 'Quản lý ổ đĩa mạng'))
# khóa, tên, nơi. Nơi nào không đọc được thì chờ số của chương trình trông CRM
NOI = (('he', 'Hệ điều hành', ('/usr', '/boot')), ('nhat_ky', 'Nhật ký của máy', ('/var/log',)), ('goi', 'Gói cài đã tải về', ('/var/cache/apt',)), ('demo', 'Trang dùng thử', ('/var/lib/crm-demo',)),
       ('khach', 'Khách thuê', ('/var/lib/crm-khach',)), ('sao_may', 'Bản sao lưu của máy chủ', ('/var/backups',)), ('quay_lai', 'Điểm quay lại trước mỗi lần cập nhật', ('/root',)))
_khoa, _nho = threading.Lock(), [0, None]
_khoa_do, _luot = threading.Lock(), [None]  # lượt đo cả ổ đang chạy ngầm
_ngoai, DO_LAI = [0, {}], 12 * 3600  # số đo cả ổ gần nhất; chưa tới 12 giờ thì bấm Kiểm lại cũng dùng lại số đó, vì đọc cả ổ mất vài giây


def _doc_so(tep):
    """{tên: số} của tệp dạng 'tên số' hoặc 'tên: số kB'."""
    with open(tep) as f:
        return {a[0].rstrip(':'): int(a[1]) for a in (d.split() for d in f) if len(a) > 1 and a[1].isdigit()}


# ---------- RAM ----------
def _dich_vu(d):
    """[(tên dịch vụ, MB)] của mọi dịch vụ trong một nhánh cgroup."""
    kq = []
    try:
        ds = list(os.scandir(d))
    except OSError:
        return kq
    for e in ds:
        if e.name.endswith('.slice'):
            kq += _dich_vu(e.path)
        elif e.name.endswith(('.service', '.scope')):
            try:
                s = _doc_so(os.path.join(e.path, 'memory.stat'))
            except OSError:
                continue
            kq.append((e.name, sum(s.get(k, 0) for k in DEM) / 2**20))
    return kq


def _cua_minh():
    """Tên dịch vụ đang chạy CRM này, để khỏi tính hai lần."""
    try:
        with open(f'{PROC}/self/cgroup') as f:
            return f.read().strip().rpartition('/')[2]
    except OSError:
        return ''


def _chuong_trinh(pid):
    """MB một chương trình thật sự giữ, không tính mã dùng chung với chương trình khác."""
    try:
        s = _doc_so(f'{PROC}/{pid}/smaps_rollup')
        return (s.get('Pss_Anon', s.get('Pss', 0)) + s.get('Pss_Shmem', 0)) / 1024
    except OSError:
        return None


def pid_crm():
    """{mã: mã tiến trình} của Trung tâm và các dự án đang chạy."""
    return {'trung-tam': os.getpid(), **{m.ma: m.p.pid for m in list(du_an._may.values()) if m.p and m.p.poll() is None}}


def ram(ten):
    """{tong, dung, dem, trong, trao, o: [{k, ten, mb}]}, MB. ten: {mã: tên} của Trung tâm và dự án. Máy không đo được từng phần thì o rỗng."""
    try:
        m = _doc_so(f'{PROC}/meminfo')
    except OSError:  # máy không phải Linux: chỉ có tổng
        may = suc_khoe.do_may()
        return dict(tong=may['them']['ram_tong'], dung=round(may['them']['ram_tong'] * may['ram'] / 100), dem=None, trong=None, trao=0, o=[])
    dung = (m['MemTotal'] - m['MemAvailable']) / 1024
    kq = dict(tong=round(m['MemTotal'] / 1024), dung=round(dung), dem=round((m['MemAvailable'] - m['MemFree']) / 1024), trong=round(m['MemFree'] / 1024), trao=round((m.get('SwapTotal', 0) - m.get('SwapFree', 0)) / 1024))
    o = [dict(k='crm', ma=ma, ten=ten.get(ma, ma), mb=mb) for ma, p in pid_crm().items() if (mb := _chuong_trinh(p))]
    if goi_thue.LA_KHACH:
        return kq | {'o': _xep(o)}
    minh, gop = _cua_minh(), {}
    for dv, mb in [x for n in ('system.slice', 'user.slice') for x in _dich_vu(f'{CG}/{n}')]:
        if dv != minh:
            k, chu = next(((k, chu) for mau, k, chu in TEN if re.search(mau, dv)), ('he', ''))
            gop[k, chu] = gop.get((k, chu), 0) + mb
    lon = {k: v for k, v in gop.items() if k[1] and (v >= IT or k[0] != 'he')}
    o += [dict(k=k, ten=chu, mb=v) for (k, chu), v in lon.items()]
    if gop:
        o.append(dict(k='con', ten='Phần còn lại của hệ điều hành', mb=max(0, dung - sum(r['mb'] for r in o))))
    return kq | {'o': _xep(o)}


def _xep(o):
    return sorted(({**r, 'mb': round(r['mb'])} for r in o), key=lambda r: -r['mb'])


# ---------- Ổ đĩa ----------
def _nang(noi, thieu_duoc=False):
    """Số byte thật sự chiếm trên ổ của một nhóm thư mục, None nếu có chỗ không được đọc (thieu_duoc: bỏ qua chỗ đó). Nghỉ ngắn giữa chừng để không giành ổ đĩa với người dùng."""
    tong, da, dem, cho = 0, set(), 0, [d for d in noi if os.path.isdir(d)]
    if not cho:
        return 0
    while cho:
        try:
            with os.scandir(cho.pop()) as ds:
                for e in ds:
                    if e.is_dir(follow_symlinks=False):
                        cho.append(e.path)
                        continue
                    s = e.stat(follow_symlinks=False) if os.name != 'nt' else os.lstat(e.path)  # Windows: scandir không cho số tên của tệp
                    if s.st_nlink > 1 and (s.st_dev, s.st_ino) in da:
                        continue
                    if s.st_nlink > 1:
                        da.add((s.st_dev, s.st_ino))
                    tong += getattr(s, 'st_blocks', (s.st_size + 511) // 512) * 512
                    dem += 1
                    if dem % 2000 == 0:
                        time.sleep(.02)
        except PermissionError:
            if not thieu_duoc:
                return None
        except OSError:  # tệp vừa bị xóa trong lúc đọc
            continue
    return tong


def ngoai_crm(cho=None):
    """{khóa: byte hoặc None} của phần nằm ngoài CRM. Đọc cả ổ nên chỉ gọi mỗi ngày một lần, lúc vắng.
    cho: có người đang bấm chờ thì chờ tối đa ngần này giây. Chưa xong thì trả số cũ, lượt đo chạy tiếp ngầm, lần sau có số mới."""
    if os.name == 'nt' or goi_thue.LA_KHACH:
        return {}
    if _ngoai[1] and time.monotonic() - _ngoai[0] < DO_LAI:
        return _ngoai[1]
    if cho is None:
        return _do_ngoai()
    with _khoa_do:
        if not (_luot[0] and _luot[0].is_alive()):
            _luot[0] = threading.Thread(target=_do_ngoai, daemon=True, name='do-o-dia')
            _luot[0].start()
        t = _luot[0]
    t.join(cho)
    return _ngoai[1]


def _do_ngoai():
    kq = {k: _nang(noi, k == 'he') for k, _, noi in NOI}  # hệ điều hành chỉ có vài thư mục nhỏ bị đóng, thiếu cũng không lệch
    try:
        with open(f'{PROC}/swaps') as f:
            kq['trao'] = sum(int(d.split()[2]) * 1024 for d in f.readlines()[1:] if d.split()[1] == 'file')
    except (OSError, ValueError, IndexError):
        pass
    _ngoai[:] = time.monotonic(), kq
    return kq


def dia(do):
    """{tong, dung, trong, o: [{k, ten, byte}]} từ số đo giam_sat.dung_luong gần nhất. Chưa đo lần nào thì o rỗng."""
    d = shutil.disk_usage(nen.DU_LIEU)
    kq = dict(tong=d.total, dung=d.total - d.free, trong=d.free, o=[])
    if not do.get('noi'):
        return kq
    cong = lambda k: sum(r[k] for r in do['noi'])  # noqa: E731
    o = [('crm', 'Dữ liệu CRM', cong('db')), ('anh', 'Ảnh và tệp đính kèm', cong('media')), ('sao', 'Bản sao lưu CRM', cong('sao')), ('ma', 'Phần mềm CRM', do.get('ma') or 0)]
    if goi_thue.LA_KHACH:
        return kq | {'o': [dict(k=k, ten=t, byte=n) for k, t, n in o[:3] if n]}
    ngoai, canh = do.get('ngoai') or {}, (soi_tien_trinh.nguoi_canh().get('dia') or {}).get('o') or {}
    thieu = []
    for k, ten in (*((k, t) for k, t, _ in NOI), ('trao', 'Bộ nhớ tạm trên ổ (swap)')):
        n = ngoai.get(k) if ngoai.get(k) is not None else canh.get(k)
        if isinstance(n, int):
            o.append((k, ten, n))
        elif k in ngoai:
            thieu.append(ten)
    con = kq['dung'] - sum(r[2] for r in o)
    if con > 2**20:
        o.append(('con', 'Chưa đo được: ' + ', '.join(thieu).lower() if thieu else 'Phần khác của máy chủ' if ngoai else 'Hệ điều hành và phần khác', con))
    o = sorted((r for r in o if r[2]), key=lambda r: -r[2])
    return kq | {'o': [dict(k=k, ten=t, byte=n) for k, t, n in o]}


def _ten(db):
    return {'trung-tam': 'Trung tâm', **dict(db.execute('SELECT ma,ten FROM du_an').fetchall())}


@route('GET', '/tt/api/suc-khoe/o-dau', vai=('chu', 'lanh_dao'))
def xem(x):
    """RAM đo ngay lúc hỏi, nhớ 15 giây. Ổ đĩa là số đo của ngày, kèm lúc đo. Lãnh đạo chỉ nhận con số tổng."""
    ten = _ten(x.db)
    with _khoa:
        if _nho[0] < time.monotonic():
            _nho[:] = time.monotonic() + NHO, ram(ten)
        r = _nho[1]
    c = suc_khoe.mo()
    try:
        luc, do = suc_khoe.doc_kiem(c, 'dung_luong')
    finally:
        c.close()
    o = {'ram': r | {'nguong': giam_sat.nguong()['ram'][0]}, 'dia': dia(do) | {'luc': luc}}
    return o if x.la('chu') else {k: {**v, 'o': []} for k, v in o.items()}


# ---------- Bốn con số của nút Tăng tốc ----------
def _truyen():
    """(byte mỗi lượt hôm nay, byte mỗi lượt bảy ngày trước đó, phần trăm lượt hôm nay chỉ trả lời "không đổi")."""
    c = suc_khoe.mo()
    try:
        doc = lambda tu, den: c.execute('SELECT COALESCE(SUM(byte),0),COALESCE(SUM(c2+c3+c4+c5),0),COALESCE(SUM(c3),0) FROM luu_luong WHERE gio>=? AND gio<?', (tu, den)).fetchone()  # noqa: E731
        (b1, n1, k1), (b0, n0, _) = doc(hom_nay(), '9'), doc(lui_ngay(7)[:10], hom_nay())
        return (b1 / n1 if n1 else None), (b0 / n0 if n0 else None), round(k1 * 100 / n1) if n1 else 0
    finally:
        c.close()


def chup():
    """Số đo của máy ngay lúc này, gọi trước và sau một lượt Tăng tốc."""
    try:
        m = _doc_so(f'{PROC}/meminfo')
        may = round((m['MemTotal'] - m['MemAvailable']) / 1024)
    except OSError:
        may = None
    crm = [_chuong_trinh(p) for p in pid_crm().values()]
    return dict(may=may, crm=round(sum(v or 0 for v in crm)) if any(crm) else None, dia=giam_sat._nang(nen.DU_LIEU))


def _so(n, le=0):
    return f'{n:,.{le}f}'.translate(str.maketrans(',.', '.,'))


def _byte(n):
    return f'{_so(n / 2**20)} MB' if n >= 10 * 2**20 else f'{_so(n / 2**20, 1)} MB' if n >= 2**20 else f'{_so(n / 1024, 1)} KB'


def bon(truoc, sau, kq, bot, tra):
    """Bốn dòng [{k, ten, truoc, sau, muc, ct}]: Thời gian mở màn, RAM, Ổ đĩa, Truyền nhận. Số thật; dòng nào không giảm thì ct nói vì sao.
    kq: kết quả từng nơi. bot: byte bản sao lưu vừa nén thêm. tra: {'lan', 'mb'} RAM CRM đã tự trả từ lúc mở."""
    tot = [k for k in kq if 'loi' not in k]
    a, b, n = sum(k['truoc'] for k in tot), sum(k['sau'] for k in tot), sum(k['man'] for k in tot)
    ms = lambda v: f'{_so(v / 1000, 1)} giây' if v >= 1000 else f'{_so(v)} ms'  # noqa: E731
    o = [dict(k='thoi_gian', ten='Thời gian mở màn', truoc=ms(a) if n else '', sau=ms(b) if n else '', giam=bool(n) and b < a,
              ct=f'Mở lần lượt {n} màn hay dùng. Kết quả giữ sẵn tới khi dữ liệu đổi.' if n else 'Chưa có màn nào được mở nhiều để tính sẵn.')]
    g = (truoc['crm'] or 0) - (sau['crm'] or 0)
    da = f"Từ lúc mở máy CRM đã tự trả {_so(tra['lan'])} lần, cộng {_so(tra['mb'])} MB." if tra['mb'] >= 1 else 'CRM tự trả mỗi 10 phút, hoặc khi vắng người 3 phút.'
    o.append(dict(k='ram', ten='RAM của CRM', truoc=f"{_so(truoc['crm'])} MB" if truoc['crm'] else '', sau=f"{_so(sau['crm'])} MB" if sau['crm'] else '', giam=g > 0,
                  ct='Máy này không đo được, trên máy chủ chính sẽ có số.' if not sau['crm'] else f'Đã trả {_so(g)} MB cho máy. {da}' if g > 0 else
                  f'Không giảm: phần còn lại đang chứa chương trình và dữ liệu đang dùng. {da}'))
    g = truoc['dia'] - sau['dia']
    o.append(dict(k='dia', ten='Dữ liệu CRM trên ổ đĩa', truoc=_byte(truoc['dia']), sau=_byte(sau['dia']), giam=g > 2**16,
                  ct=(f'Bớt {_byte(g)}' + (f', trong đó nén thêm bản sao lưu {_byte(bot)}.' if bot else ' nhờ gộp nhật ký ghi.')) if g > 2**16 else
                  'Không giảm: bản sao lưu đã được nén ngay lúc tạo. Tệp dữ liệu có nhiều chỗ trống thì CRM tự thu nhỏ ban đêm.'))
    nay, cu, khong = _truyen()
    nhe = nay is not None and cu is not None and nay < cu * .95
    o.append(dict(k='truyen', ten='Truyền nhận mỗi lượt', truoc=_byte(cu) if cu is not None else '', sau=_byte(nay) if nay is not None else '', giam=nhe,
                  ct=f"{'So bảy ngày trước với hôm nay. ' if cu is not None else ''}{khong}% lượt hôm nay chỉ trả lời \"không đổi\", gần như không tốn gì. Phần này tự chạy suốt ngày, bấm nút không làm nhẹ thêm."))
    return o
