"""Gợi ý bán kèm lúc lên đơn: món nào khách hay lấy chung với món đang chọn.

Chỉ đếm đơn còn hiệu lực (đơn hủy, đơn hoàn, món đã trả, quà tặng đều bỏ) trong SO_NGAY ngày. Một cặp chỉ được gợi ý khi đủ DU đơn mua chung,
và mua chung nhiều hơn hẳn mức tình cờ: nếu hai món không liên quan thì số đơn có cả hai chỉ khoảng (đơn có A x đơn có B / mọi đơn).
Nhờ vậy món bán chạy sẵn không tự thành món bán kèm của mọi thứ. Cùng sản phẩm khác màu, size thì cùng mã; lỡ tách thành hai mã thì so tên đã bỏ màu, size.

Tính ở luồng nền rồi giữ GIU giây. Người mở đơn không bao giờ phải chờ: chưa có thì chưa hiện, số cũ thì dùng tạm trong lúc tính lại."""
import json
import logging
import threading
import time
from collections import Counter, defaultdict
from itertools import combinations, groupby

from . import core
from .core import bo_dau, cong_ngay, hom_nay
from .doanh_so import MUA

SO_NGAY, DU = 365, 30
HON = 1.2         # mua chung phải nhiều hơn mức tình cờ ít nhất ngần này lần
LECH = 2          # và vượt quá dao động thường gặp (số lần độ lệch chuẩn), để cặp vừa đủ đơn không lọt vào nhờ may rủi
MOI_MON = 5       # giữ mấy gợi ý cho mỗi món
GIU, THU_LAI = 6 * 3600, 60  # tính lại sau 6 giờ; lượt tính hỏng thì một phút sau mới thử lại

_nho = core.NHO_KHAC.setdefault('ban_kem', {})  # {'kq': (lúc tính, kết quả)}
_dang = threading.Lock()


def _goc(ten, mau_sac, size):
    """Tên sản phẩm đã bỏ dấu, bỏ chữ chỉ màu và size."""
    chu = f' {bo_dau(ten)} '
    for v in sorted((bo_dau(v) for v in (*mau_sac, *size)), key=len, reverse=True):
        if v:
            chu = chu.replace(f' {v} ', ' ')
    return ' '.join(chu.split())


def _san_pham(db):
    """({mã: tên gốc}, tập mã đang bán được: còn bán, có giá, giá đã duyệt)."""
    ds = db.execute('SELECT ma,ten,mau_sac,size,dang_ban AND gia>0 AND gia_duyet=1 ban FROM san_pham').fetchall()
    return {r['ma']: _goc(r['ten'], json.loads(r['mau_sac'] or '[]'), json.loads(r['size'] or '[]')) for r in ds}, {r['ma'] for r in ds if r['ban']}


def _dem(db):
    """(số đơn, {mã: số đơn có mã}, {(mã, mã): số đơn có cả hai})."""
    cur = db.execute(f"""SELECT DISTINCT d.order_id, d.ma FROM orders o JOIN don_dong d ON d.order_id=o.id
        WHERE {MUA} AND o.created>=? AND d.ma<>'' AND d.tang=0 AND d.so_luong>d.tra ORDER BY d.order_id, d.ma""", (cong_ngay(hom_nay(), -SO_NGAY),))
    don, mot, cap = 0, Counter(), Counter()
    for _, dong in groupby(cur, key=lambda r: r[0]):
        ma = [r[1] for r in dong]
        don += 1
        mot.update(ma)
        cap.update(combinations(ma, 2))
    return don, mot, cap


def du_manh(chung, a, b, don):
    """Đủ đơn mua chung và nhiều hơn hẳn mức tình cờ."""
    ngau = a * b / don
    return chung >= DU and chung >= HON * ngau and chung - ngau >= LECH * ngau ** .5


def tinh(db):
    """{mã: [[mã nên mời thêm, phần trăm đơn có món này cũng lấy món đó]]}, món hay đi kèm nhất đứng trước."""
    (goc, ban), (don, mot, cap) = _san_pham(db), _dem(db)
    kq = defaultdict(list)
    for (a, b), n in cap.items():
        if not du_manh(n, mot[a], mot[b], don) or goc.get(a) and goc.get(a) == goc.get(b):
            continue
        for x, y in ((a, b), (b, a)):
            if y in ban:
                kq[x].append([y, round(100 * n / mot[x])])
    return {x: sorted(ds, key=lambda g: (-g[1], g[0]))[:MOI_MON] for x, ds in kq.items()}


def _chay():
    try:
        with core.doc() as db:
            kq = tinh(db)
        _nho['kq'] = time.monotonic() + GIU, kq
    except Exception:
        logging.exception('Gợi ý bán kèm chưa tính được')
        _nho['kq'] = time.monotonic() + THU_LAI, _nho.get('kq', (0, {}))[1]
    finally:
        _dang.release()


def lay():
    """Kết quả đang nhớ, None nếu chưa có. Chưa có hoặc đã cũ thì cho tính ở luồng nền, mỗi lúc một lượt."""
    han, kq = _nho.get('kq', (0, None))
    if time.monotonic() >= han and _dang.acquire(blocking=False):
        threading.Thread(target=_chay, daemon=True, name='ban-kem').start()
    return kq
