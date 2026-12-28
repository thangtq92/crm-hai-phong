"""Nút Tăng tốc ở Sức khỏe hệ thống: trả RAM thừa, nén bản sao lưu còn để nguyên, dọn nhẹ Trung tâm rồi bảo từng dự án tự dọn và tính sẵn màn hay mở (loi/crm/tang_toc.py), lần lượt từng nơi cho nhẹ máy.

Tự chạy mỗi sáng trước giờ làm và ít phút sau khi máy chủ mở lại, lúc đó chưa có gì được tính sẵn. Không xóa dữ liệu, không khởi động lại, không đổi cài đặt máy chủ. Việc cần người có quyền trên máy chủ thì chỉ nêu lời khuyên."""
import logging
import os
import sqlite3
import threading
import time

from . import du_an, kho_sao, may_o_dau, nen, ns_nen, suc_khoe, toan_canh, van_phong
from .nen import Loi, hom_nay, route
from .noi import don_may

CHO, NGHI = 150, 60  # chờ một dự án lâu nhất ngần này giây; hai lượt cách nhau ít nhất ngần này giây
GIO_TU, SAU_MO, BAN = '06:40', 180, 70  # giờ tự chạy; giây chờ sau khi mở máy chủ; CPU bận hơn mức này thì hoãn
_khoa, _tt = threading.Lock(), {'dang': False}
_xong_luc = 0.0


def _trung_tam():
    """Gộp nhật ký ghi, cập nhật thống kê chỉ mục, trả RAM của chính Trung tâm."""
    ram, wal = don_may.rss(), [0, 0]
    for tep in (nen.DB_PATH, ns_nen.duong()):
        if not os.path.exists(tep):
            continue
        a, b = don_may.gop_nhat_ky(tep)
        wal = [wal[0] + a, wal[1] + b]
        c = sqlite3.connect(tep, timeout=2)
        try:
            c.execute('PRAGMA analysis_limit=1000')
            c.execute('PRAGMA optimize')
        except sqlite3.OperationalError:
            logging.info('Dữ liệu Trung tâm đang bận, để lượt sau cập nhật thống kê')
        finally:
            c.close()
    don_may.tra_ram()
    return {'ram': [ram, don_may.rss()], 'wal': wal, 'man': 0, 'truoc': 0, 'sau': 0}


def _du_an(ma):
    """Chạy một dự án tới khi xong. Trả kết quả đo của dự án."""
    het = time.monotonic() + CHO
    r = du_an.goi(ma, 'POST', '/noi-bo/tang-toc', {}, cho=20)
    while r['dang']:
        if time.monotonic() > het:
            raise Loi('Chạy lâu quá, dự án vẫn đang tự làm nốt')
        time.sleep(.7)
        r = du_an.goi(ma, 'GET', '/noi-bo/tang-toc', cho=20)
    if not r['kq']:
        raise Loi('Chưa làm được, xem Sổ lỗi')
    return r['kq']


def _man_chung(ds):
    """Tính sẵn số của Tổng quan 360, Văn phòng cho mọi dự án. Trả (số màn, ms lần đầu, ms lần sau)."""
    nay, cac = hom_nay(), [m for m, _ in ds]
    man = [lambda: toan_canh._hoi_het(cac, nay, nay), lambda: toan_canh._hoi_het(cac, nay[:8] + '01', nay), lambda: van_phong._viec_het(cac, nay)] if cac else []
    do = [0.0, 0.0]
    for f in man:
        for i in (0, 1):
            t = time.perf_counter()
            f()
            do[i] += time.perf_counter() - t
    return len(man), round(do[0] * 1000), round(do[1] * 1000)


def khuyen(may):
    """Lời khuyên cho phần phải có người vào máy chủ mới đổi được."""
    ds = []
    if may['ram'] >= 80:
        ds.append('RAM máy chủ đang dùng nhiều. Nếu ngày nào cũng vậy thì nên thêm RAM.')
    if may['dia'] >= 80:
        ds.append('Ổ đĩa sắp đầy. Nối Google Drive để giữ bản sao lưu cũ ở đó.')
    if may['cpu'] is not None and may['cpu'] >= 80:
        ds.append('CPU đang bận. Bấm lại lúc ít người dùng để thấy rõ kết quả.')
    return ds


def _nen_ban_sao():
    """Nén bản sao lưu còn để nguyên, gộp hai bản giống hệt nhau. Trả số byte bớt được. Không bỏ bản nào."""
    try:
        return kho_sao.nen_cu()
    except Exception:
        logging.exception('Tăng tốc, nén bản sao lưu')
        return 0


def _chay(uid, ds):
    global _xong_luc
    try:
        truoc = may_o_dau.chup()
        bot = _nen_ban_sao()
        for i, (ma, ten) in enumerate([('trung-tam', 'Trung tâm'), *ds]):
            _tt.update(noi=ten, xong=i)
            try:
                _tt['kq'].append({'ma': ma, 'ten': ten, **(_trung_tam() if ma == 'trung-tam' else _du_an(ma))})
            except Loi as e:
                _tt['kq'].append({'ma': ma, 'ten': ten, 'loi': e.msg})
            except Exception:
                logging.exception('Tăng tốc %s', ma)
                _tt['kq'].append({'ma': ma, 'ten': ten, 'loi': 'Chưa làm được, xem Sổ lỗi'})
        try:
            _tt['kq'][0].update(zip(('man', 'truoc', 'sau'), _man_chung(ds)))
        except Exception:
            logging.exception('Tăng tốc, màn chung')
        may = suc_khoe.do_may()
        tot = [k for k in _tt['kq'] if 'loi' not in k]
        don_may.tra_ram()
        tra = {i: don_may.DA_TRA[i] + sum((k.get('tra') or {}).get(i, 0) for k in tot) for i in ('lan', 'mb')}
        _tt.update(khuyen=khuyen(may), bon=may_o_dau.bon(truoc, may_o_dau.chup(), _tt['kq'], bot, tra))
        nen.nhat_ky(uid, 'Tăng tốc hệ thống' if uid else 'Tự tăng tốc hệ thống', f"{len(tot)}/{len(_tt['kq'])} nơi, {sum(k['man'] for k in tot)} màn được tính sẵn")
    except Exception:
        logging.exception('Tăng tốc')
    finally:
        _xong_luc = time.monotonic()
        _tt.update(dang=False, xong=len(_tt['kq']), noi='', luc=nen.bay_gio())
        _khoa.release()


@route('POST', '/tt/api/suc-khoe/tang-toc', vai=('chu',))
def bat_dau(x):
    if _xong_luc and time.monotonic() - _xong_luc < NGHI:
        raise Loi('Vừa tăng tốc xong. Chờ một phút rồi bấm lại', 429)
    _mo_luot(x.user['id'])
    return dict(_tt)


def _mo_luot(uid):
    if not _khoa.acquire(blocking=False):
        raise Loi('Đang tăng tốc rồi, chờ ít giây', 409)
    ds = [(d['ma'], d['ten']) for d in du_an.danh_sach() if d['trang_thai'] == 'chay']
    _tt.clear()
    _tt.update(dang=True, xong=0, tong=len(ds) + 1, noi='', kq=[], bon=[], khuyen=[], luc='', tu=not uid)
    threading.Thread(target=_chay, args=(uid, ds), daemon=True, name='tang-toc').start()


def _vong():
    """Mỗi ngày một lượt lúc GIO_TU và một lượt sau khi mở máy chủ. Máy đang bận thì hoãn 5 phút."""
    time.sleep(SAU_MO)
    xong_ngay, can = '', True
    while True:
        try:
            luc = nen.bay_gio()
            if xong_ngay and xong_ngay != luc[:10] and luc[11:16] >= GIO_TU:
                can = True
            if can and not _tt['dang'] and (suc_khoe.do_may()['cpu'] or 0) < BAN:
                _mo_luot(None)
                can, xong_ngay = False, luc[:10] if luc[11:16] >= GIO_TU else '-'
        except Loi:
            can = True  # vừa có người bấm: lượt sau xem lại
        except Exception:
            logging.exception('Tự tăng tốc')
        nen.nghi(300)


def khoi_tao():
    threading.Thread(target=_vong, daemon=True, name='tu-tang-toc').start()


@route('GET', '/tt/api/suc-khoe/tang-toc', vai=('chu',))
def tinh_trang(x):
    return dict(_tt)
