"""Tăng tốc theo lệnh của Trung tâm: gộp nhật ký ghi, cập nhật thống kê chỉ mục, trả RAM thừa, rồi tính sẵn các màn mọi người vừa mở.

Không sửa, không xóa dữ liệu, không ngắt ai đang làm. Chạy ở luồng riêng, mỗi lúc một lượt; Trung tâm hỏi lại GET /noi-bo/tang-toc tới khi xong."""
import logging
import sqlite3
import threading
import time

from . import core, man_hay, quyen
from .core import hom_nay
from .don_may import DA_TRA, gop_nhat_ky, rss, tra_ram

TOI_DA_MAN, TOI_DA_GIAY = 40, 60  # tính sẵn nhiều nhất ngần này màn và ngần này giây, để máy còn sức cho người đang dùng
_dang, _kq = threading.Lock(), {}


def _nguoi(db):
    """{id: người đang làm, kèm quyền}, như lúc họ tự mở màn."""
    kq = {}
    for u in db.execute('SELECT * FROM users WHERE active=1').fetchall():
        u = dict(u)
        kq[u['id']] = u | {'quyen': quyen.cua(db, u['role'])}
    return kq


def _viec(nguoi):
    """[(đường, người, bộ lọc)] cần tính sẵn: Dashboard cho mỗi vai một người vì người cùng phạm vi dùng chung kết quả, màn đang được nhớ của từng người, rồi các màn mọi người hay mở (man_hay)."""
    kq = []
    with core._khoa_nho:
        nho = [(d, k[1]) for d in core.NHO_CA for k in core._nho_chung.get(d, {})]
    for duong, khoa in nho:
        uid, vai, q, ngay, loc = khoa
        u = nguoi.get(uid)
        if u and u['role'] == vai and tuple(sorted(u['quyen'])) == q and ngay == hom_nay():
            kq.append((duong, u, dict(loc)))
    vai = {}
    for u in nguoi.values():
        if quyen.co(u, 'dashboard'):
            vai.setdefault((u['role'], None if quyen.co(u, 'xem_het') else u['id']), u)
    ds, da = [], set()
    for duong, u, loc in [*(('/api/dashboard', u, {}) for u in list(vai.values())[:10]), *kq, *((d, nguoi[uid], loc) for d, uid, loc in man_hay.hay_mo() if uid in nguoi and d in core.NHO_CA)]:
        k = duong, u['id'], tuple(sorted(loc.items()))
        if k not in da:
            da.add(k)
            ds.append((duong, u, loc))
    return ds[:TOI_DA_MAN]


def _mo(duong, u, q):
    """Mở một màn như người đó tự mở. Trả số giây."""
    fn, can, _ = core.ROUTES[('GET', duong)]
    if can and not quyen.co(u, *can):
        return None
    t = time.perf_counter()
    with core.doc() as db:
        tinh = lambda: fn(core.Ctx(db, u, {}, q, None, ''))
        if duong in core.NHO_CA:
            khoa = u['id'], u['role'], tuple(sorted(u['quyen'])), hom_nay(), tuple(sorted(q.items()))
            core.nho(db, duong, khoa, lambda: core.San.goi(core.dong_goi(tinh())), 12)
        else:
            tinh()
    return time.perf_counter() - t


def _lam():
    ram = rss()
    wal = gop_nhat_ky(core.DB_PATH)
    core.bao_duong()
    with core.LOCK:
        core.db().execute('PRAGMA shrink_memory')
    with core.doc() as db:
        nguoi = _nguoi(db)
    viec = [v for v in _viec(nguoi) if ('GET', v[0]) in core.ROUTES]
    _kq.update(tong=len(viec))
    het, do = time.monotonic() + TOI_DA_GIAY, []
    for duong, u, q in viec:
        if time.monotonic() > het:
            break
        try:
            a = _mo(duong, u, q)
            if a is not None:
                do.append((a, _mo(duong, u, q)))
        except core.Loi:
            pass  # bộ lọc cũ không còn hợp lệ: bỏ qua, người đó mở lại sẽ thấy lời nhắc
        except Exception as e:
            if isinstance(e, sqlite3.OperationalError) and 'readonly' in str(e):
                _kq['can_ghi'] = _kq.get('can_ghi', 0) + 1  # màn có mốc chăm cần gộp trước khi đếm. Ở đây không được ghi: để người mở, máy chủ tự chạy lại bằng kết nối ghi (server.py)
            else:
                logging.exception('Tăng tốc: chưa tính sẵn được %s', duong)
        _kq.update(xong=_kq['xong'] + 1)
        time.sleep(.05)  # nhường người đang dùng
    tra_ram()
    return dict(ram=[ram, rss()], tra=dict(DA_TRA), wal=list(wal), man=len(do), truoc=round(sum(a for a, _ in do) * 1000), sau=round(sum(b for _, b in do) * 1000))


def _chay():
    try:
        kq = _lam()
        _kq.update(dang=False, kq=kq)
    except Exception:
        logging.exception('Tăng tốc')
        _kq.update(dang=False, kq=None)
    finally:
        _dang.release()


def chay_nen():
    """Bắt đầu một lượt. Đang chạy rồi thì thôi, không chạy chồng."""
    if _dang.acquire(blocking=False):
        _kq.clear()
        _kq.update(dang=True, xong=0, tong=0, kq=None)
        threading.Thread(target=_chay, daemon=True, name='tang-toc').start()
    return dict(_kq)


def tinh_trang():
    return dict(_kq) or {'dang': False, 'xong': 0, 'tong': 0, 'kq': None}
