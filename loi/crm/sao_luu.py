"""Sao lưu tự động. Bản ngày làm mới mỗi 2 giờ (giữ 14), bản tuần (giữ 8). Bản hỏng không bao giờ thay bản tốt.
Bản nào cũng nén ngay khi làm xong (nen_tep.py); bản tuần là tên thứ hai của bản ngày nên không tốn thêm chỗ."""
import contextlib
import datetime as dt
import glob
import logging
import os
import sqlite3
import threading
import time

from . import core, nen_tep
from .core import LOCK, Loi, nhat_ky, route

LAM_MOI = 7200  # giây
GIU_NGAY, GIU_TUAN = 14, 8
loi_gan_nhat = ''  # hiện cho quản lý
_dang_lam = threading.Lock()


def thu_muc():
    d = os.path.join(os.path.dirname(core.DB_PATH), 'sao-luu')
    os.makedirs(d, exist_ok=True)
    return d


def danh_sach():
    """Mọi bản sao, mới nhất trước, nén hay chưa nén."""
    return sorted(filter(nen_tep.la_ban, glob.glob(os.path.join(thu_muc(), '*'))), key=os.path.getmtime, reverse=True)


def mo_ban(tep):
    """Đường dẫn .db đọc được của một bản sao; bản nén thì mở ra tệp tạm cạnh đó, dùng xong tự xóa."""
    return nen_tep.mo(tep, thu_muc())


def doc_ban_sao(tep):
    """{tot, tai_khoan, khach, don} của một bản sao, không ghi gì vào nó."""
    try:
        with mo_ban(tep) as goc, contextlib.closing(sqlite3.connect(f"file:{goc.replace(os.sep, '/')}?mode=ro", uri=True)) as c:
            if c.execute('PRAGMA quick_check(1)').fetchone()[0] != 'ok':
                return dict(tot=False, tai_khoan=0, khach=0, don=0)
            dem = [c.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in ('users WHERE pw IS NOT NULL', 'customers', 'orders')]
            return dict(tot=True, tai_khoan=dem[0], khach=dem[1], don=dem[2])
    except (sqlite3.Error, *nen_tep.HONG):
        return dict(tot=False, tai_khoan=0, khach=0, don=0)


def tao():
    """Tạo hoặc làm mới bản sao hôm nay. Đọc bằng kết nối riêng nên không chặn người đang dùng."""
    global loi_gan_nhat
    with _dang_lam:
        d, nay = thu_muc(), dt.date.today()
        f = os.path.join(d, f'crm-{nay.isoformat()}.db')
        tam = f + '.tam'
        try:
            a, b = sqlite3.connect(core.DB_PATH), sqlite3.connect(tam)
            try:
                a.backup(b)
                b.execute('PRAGMA journal_mode=DELETE')  # để mở xem bản sao không đẻ thêm tệp phụ cạnh nó
                tot = b.execute('PRAGMA quick_check(1)').fetchone()[0] == 'ok'
            finally:
                b.close()
                a.close()
            if not tot:
                raise sqlite3.DatabaseError('bản sao không đọc lại được')
            moi = nen_tep.nen(tam, f + nen_tep.GHI)
            nam, tuan, _ = nay.isocalendar()
            ban_tuan = os.path.join(d, f'tuan-{nam}-{tuan:02d}.db')
            nen_tep.cung_tep(moi, ban_tuan + nen_tep.GHI)  # cùng một tệp với bản ngày nên không tốn thêm chỗ
            for cu in (t + d_ for t in (f, ban_tuan) for d_ in ('', *nen_tep.DUOI) if d_ != nen_tep.GHI):  # cùng tên, kiểu cũ: đã có bản mới hơn thay
                with contextlib.suppress(FileNotFoundError):
                    os.remove(cu)
            for mau, giu in (('crm-????-??-??.db', GIU_NGAY), ('tuan-????-??.db', GIU_TUAN)):
                for cu in nen_tep.cac_ban(os.path.join(d, mau))[:-giu]:
                    os.remove(cu)
            nen_tep.nen_sot(nen_tep.ds_ban(d))  # bản trước nâng cấp, bản phần mềm cũ để lại
            loi_gan_nhat = ''
        except (OSError, sqlite3.Error):
            logging.exception('Sao lưu không thành công')
            loi_gan_nhat = f'Sao lưu lúc {dt.datetime.now():%H:%M %d/%m} không thành công. Kiểm tra ổ đĩa còn chỗ trống không'
            raise
        return moi


def vong_lap():
    while True:
        try:
            f = nen_tep.co_ban(os.path.join(thu_muc(), f'crm-{core.hom_nay()}.db'))
            if not f or time.time() - os.path.getmtime(f) > LAM_MOI:
                tao()
        except Exception:
            pass  # đã ghi nhật ký trong tao()
        time.sleep(600)


def co_ban_dung_duoc():
    """Có bản sao nào chứa tài khoản không (để nhắc khôi phục khi dữ liệu đang trống)."""
    return any(doc_ban_sao(f)['tai_khoan'] for f in danh_sach()[:5])


def _tinh_trang():
    ds = danh_sach()
    return {'gan_nhat': dt.datetime.fromtimestamp(os.path.getmtime(ds[0])).isoformat(timespec='seconds') if ds else '',
            'so_ban': len(ds), 'loi': loi_gan_nhat, 'thu_muc': '' if os.environ.get('CRM_CONG_KHAI') else thu_muc()}  # bản thử qua mạng không lộ đường dẫn máy


@route('GET', '/api/sao_luu', quyen='cd_du_lieu')
def xem(x):
    return _tinh_trang()


@route('POST', '/api/sao_luu/ngay', quyen='cd_du_lieu')
def ngay(x):
    LOCK.release()
    try:
        tao()
    except (OSError, sqlite3.Error):
        raise Loi(loi_gan_nhat)
    finally:
        LOCK.acquire()
    nhat_ky(x.db, x.user['id'], 'Sao lưu', 'Bấm sao lưu ngay')
    return _tinh_trang()
