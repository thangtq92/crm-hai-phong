"""Bảng số liệu sau ba ô ở màn Sức khỏe: lượt trả lời tốt, lượt bị từ chối, dữ liệu đã gửi đi. Chỉ đọc.

CRM chỉ giữ số cộng dồn theo giờ (bảng luu_luong), không ghi từng lượt, nên dòng nhỏ nhất là một giờ. Cộng mọi dòng của bảng thì bằng con số trên ô.
Lý do và chức năng bị từ chối chỉ Chủ hệ thống xem, giống khối Bảo mật hôm nay."""
import datetime as dt

from . import an_ninh, suc_khoe
from .nen import Loi, route, so_nguyen

KY, LOAI, CACH = ('1', '7', '30'), ('tot', 'tu_choi', 'gui'), ('gio', 'chuc_nang')
LOC = {'tot': 'c2+c3+c5>0', 'tu_choi': 'c4>0', 'gui': 'byte>0'}  # giờ không có gì để kể thì bỏ


def tu_gio(ky, nay=None):
    """Giờ đầu tiên của kỳ, khớp các điểm trên hình: 24 giờ gần nhất, hoặc từ đầu ngày của n ngày gần nhất."""
    nay = nay or dt.datetime.now()
    return (nay - dt.timedelta(hours=23)).isoformat()[:13] if ky == 1 else (nay - dt.timedelta(days=ky - 1)).isoformat()[:10] + 'T00'


def _ly_do(c, dau, cuoi):
    """{giờ: [[lý do, lượt]]}, nhiều trước. Bỏ dấu của mức chỉ ghi lại vì đã đếm ở loại của nó."""
    kq = {}
    for r in c.execute(f"SELECT gio,loai,SUM(lan) lan FROM an_ninh WHERE gio>=? AND gio<=? AND loai NOT IN ({','.join('?' * len(an_ninh.GHI))}) GROUP BY gio,loai ORDER BY lan DESC", (dau, cuoi, *an_ninh.GHI)):
        kq.setdefault(r['gio'], []).append([an_ninh.LOAI.get(r['loai'], r['loai']), r['lan']])
    return kq


def theo_gio(c, loai, tu, trang, moi, ly_do=False):
    tong = c.execute(f'SELECT COUNT(*) FROM luu_luong WHERE gio>=? AND {LOC[loai]}', (tu,)).fetchone()[0]
    ds = [dict(gio=r['gio'], tot=r['c2'] + r['c3'], tu_choi=r['c4'], hong=r['c5'], byte=r['byte']) for r in
          c.execute(f'SELECT * FROM luu_luong WHERE gio>=? AND {LOC[loai]} ORDER BY gio DESC LIMIT ? OFFSET ?', (tu, moi, (trang - 1) * moi))]
    if ly_do and ds:
        vi = _ly_do(c, ds[-1]['gio'], ds[0]['gio'])
        for r in ds:
            r['ly_do'] = vi.get(r['gio'], [])
    return {'ds': ds, 'tong': tong}


def theo_chuc_nang(c, tu, trang, moi):
    """Chức năng người trong công ty mở mà chưa có quyền."""
    tong = c.execute('SELECT COUNT(DISTINCT duong) FROM tu_choi WHERE gio>=?', (tu,)).fetchone()[0]
    return {'ds': [dict(r) for r in c.execute('SELECT duong,SUM(lan) lan,COUNT(DISTINCT tk) nguoi,MAX(gio) cuoi FROM tu_choi WHERE gio>=? GROUP BY duong ORDER BY lan DESC,duong LIMIT ? OFFSET ?', (tu, moi, (trang - 1) * moi))], 'tong': tong}


@route('GET', '/tt/api/suc-khoe/bang', vai=('chu', 'lanh_dao'))
def bang(x):
    ky, loai, cach = x.q.get('ky') or '1', x.q.get('loai'), x.q.get('cach') or 'gio'
    if ky not in KY or loai not in LOAI or cach not in CACH or cach == 'chuc_nang' and loai != 'tu_choi':
        raise Loi('Bảng cần xem chưa đúng')
    if cach == 'chuc_nang' and not x.la('chu'):
        raise Loi('Chỉ Chủ hệ thống xem được phần này', 403)
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 10, 'Số dòng')
    if not 1 <= trang <= 1000 or not 1 <= moi <= 100:
        raise Loi('Số trang chưa đúng')
    c = suc_khoe.mo()
    try:
        suc_khoe.ghi(c)
        tu = tu_gio(int(ky))
        return theo_chuc_nang(c, tu, trang, moi) if cach == 'chuc_nang' else theo_gio(c, loai, tu, trang, moi, loai == 'tu_choi' and x.la('chu'))
    finally:
        c.close()
