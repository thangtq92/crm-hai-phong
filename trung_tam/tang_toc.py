"""Nút Tăng tốc ở Sức khỏe hệ thống: dọn nhẹ Trung tâm rồi bảo từng dự án tự dọn và tính sẵn màn hay mở (loi/crm/tang_toc.py), lần lượt từng nơi cho nhẹ máy.

Không xóa dữ liệu, không khởi động lại, không đổi cài đặt máy chủ. Việc cần người có quyền trên máy chủ thì chỉ nêu lời khuyên."""
import importlib.util
import logging
import os
import sqlite3
import threading
import time

from . import du_an, nen, ns_nen, suc_khoe
from .nen import LOI, Loi, route

_s = importlib.util.spec_from_file_location('don_may', os.path.join(LOI, 'crm', 'don_may.py'))
don_may = importlib.util.module_from_spec(_s)
_s.loader.exec_module(don_may)

CHO, NGHI = 150, 60  # chờ một dự án lâu nhất ngần này giây; hai lượt cách nhau ít nhất ngần này giây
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


def _chay(uid, ds):
    global _xong_luc
    try:
        for i, (ma, ten) in enumerate([('trung-tam', 'Trung tâm'), *ds]):
            _tt.update(noi=ten, xong=i)
            try:
                _tt['kq'].append({'ma': ma, 'ten': ten, **(_trung_tam() if ma == 'trung-tam' else _du_an(ma))})
            except Loi as e:
                _tt['kq'].append({'ma': ma, 'ten': ten, 'loi': e.msg})
            except Exception:
                logging.exception('Tăng tốc %s', ma)
                _tt['kq'].append({'ma': ma, 'ten': ten, 'loi': 'Chưa làm được, xem Sổ lỗi'})
        may = suc_khoe.do_may()
        _tt.update(khuyen=khuyen(may))
        tot = [k for k in _tt['kq'] if 'loi' not in k]
        nen.nhat_ky(uid, 'Tăng tốc hệ thống', f"{len(tot)}/{len(_tt['kq'])} nơi, {sum(k['man'] for k in tot)} màn được tính sẵn")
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
    if not _khoa.acquire(blocking=False):
        raise Loi('Đang tăng tốc rồi, chờ ít giây', 409)
    ds = [(d['ma'], d['ten']) for d in du_an.danh_sach() if d['trang_thai'] == 'chay']
    _tt.clear()
    _tt.update(dang=True, xong=0, tong=len(ds) + 1, noi='', kq=[], khuyen=[], luc='')
    threading.Thread(target=_chay, args=(x.user['id'], ds), daemon=True, name='tang-toc').start()
    return dict(_tt)


@route('GET', '/tt/api/suc-khoe/tang-toc', vai=('chu',))
def tinh_trang(x):
    return dict(_tt)
