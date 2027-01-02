"""Nhịp mỗi phút của đội nhân sự AI: thử lại bước hỏng, gọi lại phiên Claude không nộp bài, mở việc đang xếp hàng. Kèm hai nút Chạy lại, Dừng ở ngăn chi tiết. Luật chính ở dv_ai.py."""
import logging
import time

from . import core, dich_vu as V, dv_ai as A, dv_ai_doi as D, dv_tc_chay as R, dv_tc_mo as M, dv_vai
from .core import Loi, bay_gio, one, rows, sua


def viec(x, b):
    """{id, viec: lai|dung}. lai: chạy lại bước bị dừng; dung: AI thôi làm, hạng mục về chưa giao."""
    db, h = x.db, V.lay(x.db, b.get('id'), *V.pham_vi(x))
    if not h['ai'] or h['tt'] != V.LAM:
        raise Loi('Hạng mục này không còn do AI làm, tải lại để xem bản mới', 409)
    if b.get('viec') == 'dung':
        A.thoi(db, h['id'])
        V._ghi(db, h['id'], dict(ai='', lam_ngoai='', vuong='', vuong_luc=''))
        return V.ghi_buoc(db, h['id'], x.user['id'], 'Dừng nhân sự AI', h['lam_ngoai'])
    if b.get('viec') != 'lai':
        raise Loi('Thao tác không hợp lệ')
    v = one(db.execute("SELECT * FROM dv_ai WHERE hm_id=? AND tt IN('hong','cho_lai') ORDER BY id LIMIT 1", (h['id'],)))
    if not v:
        raise Loi('Không có bước nào đang dừng', 409)
    if ly := A.chan(db):
        raise Loi(f'Chưa chạy lại được: {ly}', 409)
    sua(db, 'dv_ai', v['id'], dict(tt='cho_lai', thu=0, sau='', loi=''))
    V._ghi(db, h['id'], dict(vuong='', vuong_luc=''))
    V.ghi_buoc(db, h['id'], x.user['id'], 'Cho AI chạy lại', D.ten(v['ai']))
    nhip(db)


def nhip(db):
    """Thử lại bước hỏng tới giờ, gọi lại phiên Claude không thấy làm, rồi mở việc đang xếp hàng."""
    R.don_treo(db)
    luc = bay_gio()
    for v in rows(db.execute("SELECT * FROM dv_ai WHERE tt='cho_lai' AND sau<=? ORDER BY id LIMIT 20", (luc,))):
        if db.execute("SELECT COUNT(*) FROM dv_ai WHERE tt='dang'").fetchone()[0] >= A.SONG:
            break
        if A.chan(db):  # hết trần hay mất kết nối: giữ nguyên, nhịp sau xem lại
            break
        if not v['luot_id']:
            sua(db, 'dv_ai', v['id'], dict(tt='hang'))
            continue
        l = one(db.execute('SELECT id,tt,vong FROM dv_tc_luot WHERE id=?', (v['luot_id'],)))
        if not l or l['tt'] not in ('hong', 'cho_duyet', 'cho_ai', 'dang'):
            sua(db, 'dv_ai', v['id'], dict(tt='hang', luot_id=None))
            continue
        sua(db, 'dv_ai', v['id'], dict(tt='dang', sau=A._sau(A.CHO_LAI), **A.dem_mo(db, v)))
        if l['tt'] == 'cho_duyet':  # bài đã đủ, chỉ chưa nhận
            A.khop(db, l['id'])
            continue
        db.execute("UPDATE dv_tc_buoc SET tt='cho',loi='',bat_dau='',xong='',goi_id=NULL WHERE luot_id=? AND vong=? AND tt='hong'", (l['id'], l['vong']))
        R.tiep(db, l['id'])
    for v in rows(db.execute("SELECT v.* FROM dv_ai v JOIN dv_tc_luot l ON l.id=v.luot_id AND l.tt='cho_ai' WHERE v.tt='dang' AND v.sau<=? ORDER BY v.id LIMIT 20", (luc,))):
        _goi_lai(db, v)
    dv_vai.het_hoan(db)  # việc hoãn tới ngày làm lại thì vào hàng ngay lượt này
    A.chay(db)


def _goi_lai(db, v):
    """Bước đang chờ phiên Claude. Phiên còn sống thì chờ tiếp; đã tắt thì mở phiên mới, quá số lần thì báo vướng."""
    l = one(db.execute('SELECT * FROM dv_tc_luot WHERE id=?', (v['luot_id'],)))
    d = M.doc(db, l)
    if M.dang_song(d) or A.chan(db):
        return
    ban = any(c in d.get('cau', '') for c in ('trong một giờ', 'quá trần'))  # hết chỗ trong giờ, trong ngày, không phải lỗi của bước
    if not ban and v['thu'] >= A.THU_LAI:
        return A._dung(db, v, d.get('cau') or 'Claude nhận việc nhưng không nộp bài')
    sua(db, 'dv_ai', v['id'], dict(sau=A._sau(A.CHO_LAI), thu=v['thu'] + (not ban), **A.dem_mo(db, v)))
    M.mo(db, l, True)


def vong_lap():
    """Luồng nền của dự án. Không có việc đang mở thì chỉ tốn một câu đọc."""
    while True:
        time.sleep(60)
        try:
            with core.LOCK:
                db = core.db()
                try:
                    if db.execute("SELECT 1 FROM dv_ai WHERE tt IN('hang','dang','cho_lai') LIMIT 1").fetchone():
                        nhip(db)
                        db.commit()
                except BaseException:
                    db.rollback()
                    raise
        except Exception:  # noqa: BLE001 - luồng nền không được chết
            logging.exception('Nhịp của đội nhân sự AI')
