"""Sao lưu tự động. Bản ngày làm mới mỗi 2 giờ (giữ 14), bản tuần (giữ 8). Bản hỏng không bao giờ thay bản tốt."""
import datetime as dt
import glob
import logging
import os
import shutil
import sqlite3
import threading
import time

from . import core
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
    """Mọi bản sao, mới nhất trước."""
    return sorted(glob.glob(os.path.join(thu_muc(), '*.db')), key=os.path.getmtime, reverse=True)


def doc_ban_sao(tep):
    """{tot, tai_khoan, khach, don} của một bản sao, không ghi gì vào nó."""
    try:
        c = sqlite3.connect(f"file:{tep.replace(os.sep, '/')}?mode=ro", uri=True)
        try:
            if c.execute('PRAGMA quick_check(1)').fetchone()[0] != 'ok':
                return dict(tot=False, tai_khoan=0, khach=0, don=0)
            dem = [c.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in ('users WHERE pw IS NOT NULL', 'customers', 'orders')]
            return dict(tot=True, tai_khoan=dem[0], khach=dem[1], don=dem[2])
        finally:
            c.close()
    except sqlite3.Error:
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
                tot = b.execute('PRAGMA quick_check(1)').fetchone()[0] == 'ok'
            finally:
                b.close()
                a.close()
            if not tot:
                raise sqlite3.DatabaseError('bản sao không đọc lại được')
            os.replace(tam, f)
            nam, tuan, _ = nay.isocalendar()
            shutil.copy2(f, os.path.join(d, f'tuan-{nam}-{tuan:02d}.db'))
            for mau, giu in (('crm-????-??-??.db', GIU_NGAY), ('tuan-????-??.db', GIU_TUAN)):
                for cu in sorted(glob.glob(os.path.join(d, mau)))[:-giu]:
                    os.remove(cu)
            loi_gan_nhat = ''
        except (OSError, sqlite3.Error):
            logging.exception('Sao lưu không thành công')
            loi_gan_nhat = f'Sao lưu lúc {dt.datetime.now():%H:%M %d/%m} không thành công. Kiểm tra ổ đĩa còn chỗ trống không'
            raise
        return f


def vong_lap():
    while True:
        try:
            f = os.path.join(thu_muc(), f'crm-{core.hom_nay()}.db')
            if not os.path.exists(f) or time.time() - os.path.getmtime(f) > LAM_MOI:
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
