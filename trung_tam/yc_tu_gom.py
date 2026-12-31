"""CRM tự lấy tài liệu yêu cầu theo giờ, khỏi chờ người bấm nút Tổng hợp yêu cầu. Cùng một đường với nút đó (yc_duyet.gom): chỉ đọc tài liệu, mục mới vào ngăn Chờ duyệt, không tự duyệt. Có mục mới thì chuông báo người giao việc một tin.

Chỉ chạy trên máy chủ thật (có mã bản) của nhà mình: máy chạy thử, bài kiểm và khách thuê không tự gọi Google."""
import json
import logging
import threading
import time

from . import goi_thue, nen, so_loi, thong_bao, yc_bao, yc_duyet as Y
from .nen import Loi, bay_gio, ghi, one, rows

NHIP, TOI_DA = 600, 8  # giây giữa hai lần lấy; số việc nêu tên trong một tin chuông
KHOA = 'yc_gom_loi'  # bảng rieng: tên mở đầu bằng yc_gom thì màn Duyệt việc tự thấy đổi (pl_luong.py)


def _luu(cau):
    with ghi() as d:
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, json.dumps({'cau': cau, 'luc': bay_gio() if cau else ''}, ensure_ascii=False)))


def _bao(tu):
    """Báo các mục vừa vào ngăn Chờ duyệt (id lớn hơn tu). khoa theo mã mục cuối nên mỗi đợt chỉ một tin."""
    ds = rows(nen.db().execute("SELECT id,hoi FROM yc_muc WHERE id>? AND tt='moi' AND nguon IN('doc','so','claude') ORDER BY id LIMIT ?", (tu, Y.TOI_DA_MUC)))
    if not ds:
        return
    dong = [r['hoi'].split('\n', 1)[0][:120] for r in ds]
    tieu = f'Chờ bạn duyệt: {dong[0]}' if len(ds) == 1 else f'{len(ds)} việc mới chờ bạn duyệt'
    nd = '\n'.join(['- ' + c for c in dong[:TOI_DA]] + ([f'Và {len(ds) - TOI_DA} việc khác.'] if len(ds) > TOI_DA else []))
    thong_bao.bao('he_thong', yc_bao.nguoi_giao(), tieu, nd, yc_bao.MAN_DUYET, 'Mở để duyệt', 'Sổ yêu cầu', khoa=f"yc-gom:{ds[-1]['id']}", muc='lam')


def mot_lan():
    """Lấy một lần. Hỏng thì giữ câu báo cho màn và chờ nhịp sau, không ném lỗi: danh sách cũ vẫn còn nguyên."""
    try:
        tu = one(nen.db().execute('SELECT COALESCE(MAX(id),0) n FROM yc_muc'))['n']
        if Y.gom(None, tu_dong=True)['moi']:
            _bao(tu)
        if tinh_trang()['cau']:
            _luu('')
    except Loi as e:
        _luu(e.msg)
    finally:
        nen.nha()


def tinh_trang():
    """{cau, luc} của lần tự lấy vừa hỏng, rỗng khi đang tốt."""
    r = one(nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA,)))
    return json.loads(r['gia_tri']) if r else {'cau': '', 'luc': ''}


def _vong():
    lan = 0.0
    while True:
        nen.nghi(30)
        try:
            if not lan or time.monotonic() - lan >= NHIP:
                lan = time.monotonic()
                mot_lan()
        except Exception:
            logging.exception('Tự lấy tài liệu yêu cầu bị lỗi')


def khoi_tao():
    if so_loi.BAN and not goi_thue.LA_KHACH:
        threading.Thread(target=_vong, daemon=True, name='yc-tu-gom').start()
