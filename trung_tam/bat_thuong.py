"""Một tài khoản bỗng mở, lật danh sách hoặc xuất nhiều bản ghi khác hẳn mọi ngày của CHÍNH HỌ: báo Chủ hệ thống. Lấy trộm dữ liệu bằng tài khoản thật (nhân viên sắp nghỉ, mật khẩu bị lộ)
không lớp chặn nào thấy được, chỉ nhìn số lượng mới ra. Chỉ đếm số, không giữ tên khách, số điện thoại hay bộ lọc. Đếm trong bộ nhớ, mỗi phút cộng vào suc-khoe.db."""
import re
import statistics
import threading
from urllib.parse import parse_qs

from . import nen

SCHEMA = "CREATE TABLE IF NOT EXISTS xem_nhieu(ngay TEXT NOT NULL, tk INTEGER NOT NULL, mo INTEGER NOT NULL, ds INTEGER NOT NULL, xuat INTEGER NOT NULL, PRIMARY KEY(ngay, tk)) WITHOUT ROWID;"
LOAI = ('mo', 'ds', 'xuat')
CHU = {'mo': '{} hồ sơ khách, đơn hàng đã mở', 'ds': '{} dòng danh sách đã lật xem', 'xuat': '{} dòng đã xuất ra tệp'}
SAN = {'mo': 150, 'ds': 3000, 'xuat': 2000}  # dưới mức này không bao giờ báo
LAN, IT_NGAY = 4, 5  # gấp mấy lần ngày thường; ít hơn từng này ngày có số thì chưa biết ngày thường, dùng sàn gấp đôi
TOI_DA = 20000  # số bản ghi khác nhau nhớ cho mỗi người trong ngày
MO = re.compile(r'/api/(?:(?:khach|don|chat)/(?:xem|lich_su|sua_xem)|dv/(?:(?:hd|mc|yc)/mot|tep/tai))')  # hồ sơ khách, đơn; hợp đồng, hồ sơ, yêu cầu, tệp tải về của dự án dịch vụ
DS = re.compile(r'/api/(?:khach|don|chat|bang|ban_do|dv/(?:hd|yc))')
_gap, _dem, _khoa, _ngay = {}, {}, threading.Lock(), ''


def _cong(tk, loai, n, dau=None):
    global _ngay
    nay = nen.hom_nay()
    with _khoa:
        if nay != _ngay:
            _gap.clear()
            _ngay = nay
        if dau is not None:  # mở lại đúng hồ sơ, đúng trang vừa xem thì không tính lần nữa
            da = _gap.setdefault(tk, set())
            if dau in da or len(da) >= TOI_DA:
                return
            da.add(dau)
        _dem.setdefault((nay, tk), dict.fromkeys(LOAI, 0))[loai] += n


def qua(tk, ma, sau, q, dong=0):
    """Sau một lượt đọc thành công của dự án. dong: số dòng dự án báo là vừa xuất ra tệp."""
    if dong:
        return _cong(tk, 'xuat', dong)
    if MO.fullmatch(sau):
        i = parse_qs(q)
        _cong(tk, 'mo', 1, hash((ma, sau.rpartition('/')[0], (i.get('id') or i.get('hoi') or [q])[0])))
    elif DS.fullmatch(sau):
        i = parse_qs(q)
        n = (i.get('moi_trang') or ['20'])[0]
        _cong(tk, 'ds', min(100, int(n)) if n.isdecimal() else 20, hash((ma, sau, q)))


def xuat(tk, dong):
    if dong:
        _cong(tk, 'xuat', dong)


def ghi(c):
    with _khoa:
        d = {k: v for k, v in _dem.items()}
        _dem.clear()
    for (ngay, tk), v in d.items():
        c.execute('INSERT INTO xem_nhieu VALUES(?,?,?,?,?) ON CONFLICT DO UPDATE SET mo=mo+excluded.mo, ds=ds+excluded.ds, xuat=xuat+excluded.xuat', (ngay, tk, *(v[k] for k in LOAI)))


def soi(c, ngay=None):
    """[(tài khoản, loại, số hôm nay, ngày thường hoặc None)] những người hôm nay khác hẳn mọi ngày của chính họ."""
    ngay, kq = ngay or nen.hom_nay(), []
    for r in c.execute('SELECT * FROM xem_nhieu WHERE ngay=? AND (mo>? OR ds>? OR xuat>?)', (ngay, *(SAN[k] for k in LOAI))).fetchall():
        cu = c.execute('SELECT mo,ds,xuat FROM xem_nhieu WHERE tk=? AND ngay<? AND ngay>=? ORDER BY ngay DESC LIMIT 30', (r['tk'], ngay, nen.lui_ngay(45, ngay + 'T00:00:00')[:10])).fetchall()
        for k in LOAI:
            thuong = statistics.median(i[k] for i in cu) if len(cu) >= IT_NGAY else None
            if r[k] > (max(SAN[k], LAN * thuong) if thuong is not None else 2 * SAN[k]):
                kq.append((r['tk'], k, r[k], thuong and round(thuong)))
    return kq


def _so(n):
    return f'{n:,}'.replace(',', '.')


def bao(c):
    """Mỗi phút một lần. Mỗi người, mỗi loại, mỗi ngày báo một tin."""
    from . import thong_bao
    for tk, k, n, thuong in soi(c):
        r = nen.db().execute('SELECT ten,vai_he_thong FROM tai_khoan WHERE id=?', (tk,)).fetchone()
        if not r:
            continue
        thong_bao.bao('he_thong', [i for i in thong_bao.vai('chu') if i != tk], f"{r['ten']} hôm nay mở dữ liệu nhiều khác thường",
                      f"{CHU[k].format(_so(n))}{f', ngày thường khoảng {_so(thuong)}' if thuong else ''}. Có thể là việc thật. Không rõ lý do thì hỏi người đó, cần thì đăng xuất máy của họ.",
                      'cai-dat-ht?muc=bm', 'Xem máy đang vào', 'Bảo mật', khoa=f'nhieu:{tk}:{k}:{nen.hom_nay()}')


def dong_kiem(c):
    """Một dòng cho danh sách mục đã kiểm ở Sức khỏe."""
    ds = soi(c)
    ten = dict(nen.db().execute('SELECT id,ten FROM tai_khoan').fetchall()) if ds else {}
    if not ds:
        return 'tot', 'Mở, xuất dữ liệu', 'Hôm nay không ai mở hay xuất nhiều khác thường so với chính họ', '', ''
    return 'canh', 'Mở, xuất dữ liệu', '. '.join(f"{ten.get(tk, 'Tài khoản đã xóa')}: {CHU[k].format(_so(n))}" + (f' (ngày thường {_so(t)})' if t else '') for tk, k, n, t in ds[:3]), 'Hỏi người đó. Không rõ lý do thì đăng xuất máy của họ và đặt lại mật khẩu.', 'cai-dat-ht?muc=bm'
