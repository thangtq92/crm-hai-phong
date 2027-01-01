"""Sao lưu tự động. Bản ngày làm mới mỗi 2 giờ (giữ 14), bản tuần (giữ 8). Bản hỏng không bao giờ thay bản tốt.
Dữ liệu đứng yên từ lần sao trước thì vòng tự động không chép lại từ dữ liệu gốc, chỉ ghi nhận bản đang có vẫn mới, sang ngày thì chép bản đó thành tệp riêng cho ngày mới. Bấm sao lưu tay thì luôn chép thật.
Bản nào cũng nén ngay khi làm xong (nen_tep.py); bản tuần là tên thứ hai của bản ngày nên không tốn thêm chỗ."""
import contextlib
import datetime as dt
import glob
import hashlib
import json
import logging
import lzma
import os
import shutil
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


def _dau():
    """Dấu của dữ liệu đang chạy: giờ sửa và cỡ của tệp chính, tệp ghi nối. Ghi gì vào dữ liệu cũng làm dấu đổi; dấu đổi mà nội dung như cũ thì chỉ thừa một lần chép."""
    kq = []
    for t in (core.DB_PATH, core.DB_PATH + '-wal'):
        try:
            s = os.stat(t)
            kq.append([s.st_mtime_ns, s.st_size])
        except FileNotFoundError:
            kq.append(None)
    return kq


def _tep_dau():
    return os.path.join(thu_muc(), 'dau.json')


def _bam(tep, mo=open):
    with mo(tep, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def _ghi_dau(dau, tep, bam):
    """bam: mã băm nội dung chưa nén của đúng bản mình vừa làm. Ghi không được thì thôi: dấu cũ không khớp bản mới nên lần sau chép lại."""
    tam = f'{_tep_dau()}.{os.getpid()}.tam'
    with contextlib.suppress(OSError):
        with open(tam, 'w', encoding='utf-8') as f:
            json.dump({'dau': dau, 'tep': os.path.basename(tep), 'bam': bam}, f)
        os.replace(tam, _tep_dau())


def _ten(d, nay):
    nam, tuan, _ = nay.isocalendar()
    return os.path.join(d, f'crm-{nay.isoformat()}.db'), os.path.join(d, f'tuan-{nam}-{tuan:02d}.db')


def _xep(d, f, ban_tuan, moi):
    """Đặt tên bản tuần, bỏ bản cùng tên kiểu cũ, dọn bản quá hạn giữ."""
    nen_tep.cung_tep(moi, ban_tuan + nen_tep.GHI)  # cùng một tệp với bản ngày nên không tốn thêm chỗ
    for cu in (t + d_ for t in (f, ban_tuan) for d_ in ('', *nen_tep.DUOI) if d_ != nen_tep.GHI):  # cùng tên, kiểu cũ: đã có bản mới hơn thay
        with contextlib.suppress(FileNotFoundError):
            os.remove(cu)
    for mau, giu in (('crm-????-??-??.db', GIU_NGAY), ('tuan-????-??.db', GIU_TUAN)):
        for cu in nen_tep.cac_ban(os.path.join(d, mau))[:-giu]:
            os.remove(cu)
    for cu in glob.glob(os.path.join(d, '*.tam')):  # đầy ổ hay mất điện giữa chừng để lại
        with contextlib.suppress(OSError):
            if time.time() - os.path.getmtime(cu) > 86400:
                os.remove(cu)
    nen_tep.nen_sot(nen_tep.ds_ban(d))  # bản trước nâng cấp, bản phần mềm cũ để lại


def dung_yen():
    """Dữ liệu y nguyên từ lần chép thật gần nhất thì giữ bản đó làm bản hôm nay. Trả đường dẫn, '' là phải chép thật.
    Lần nào cũng đọc lại cả bản sao, lệch một chữ là chép thật. Sang ngày mới thì chép thành tệp riêng, để một chỗ hỏng trên ổ không làm hỏng mọi ngày."""
    global loi_gan_nhat
    if os.name == 'nt':  # Windows có thể chưa cập nhật giờ sửa của tệp đang mở, nên không tin dấu, luôn chép thật
        return ''
    with _dang_lam:
        try:
            with open(_tep_dau(), encoding='utf-8') as f:
                cu = json.load(f)
            d = thu_muc()
            tep, (ngay, tuan) = os.path.join(d, os.path.basename(cu['tep'])), _ten(d, dt.date.today())
            moi = ngay + nen_tep.GHI
            if cu['dau'] != _dau() or not tep.endswith(nen_tep.GHI) or _bam(tep, lzma.open) != cu['bam']:
                return ''
            if tep != moi:
                tam = f'{moi}.{os.getpid()}.tam'
                shutil.copyfile(tep, tam)
                os.replace(tam, moi)
                _xep(d, ngay, tuan, moi)
                _ghi_dau(cu['dau'], moi, cu['bam'])
            os.utime(moi)  # bản này đúng với dữ liệu lúc này: nơi khác đọc giờ tệp để biết sao lưu còn mới
            loi_gan_nhat = ''
            return moi
        except (*nen_tep.HONG, OSError, ValueError, KeyError, TypeError, AttributeError):  # HONG: bản nén hỏng
            return ''


def tao():
    """Tạo hoặc làm mới bản sao hôm nay. Đọc bằng kết nối riêng nên không chặn người đang dùng."""
    global loi_gan_nhat
    with _dang_lam:
        d, nay = thu_muc(), dt.date.today()
        f, ban_tuan = _ten(d, nay)
        tam, dau, luc = f + '.tam', _dau(), time.time()  # lấy dấu TRƯỚC khi chép: ai ghi trong lúc chép thì lần sau chép lại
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
            bam = _bam(tam)
            moi = nen_tep.nen(tam, f + nen_tep.GHI)
            _xep(d, f, ban_tuan, moi)
            _ghi_dau(dau if all(t is None or luc - t[0] / 1e9 > 2 for t in dau) else None, moi, bam)  # vừa ghi xong thì giờ tệp chưa đủ mịn để tin: lần sau chép lại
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
                dung_yen() or tao()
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
