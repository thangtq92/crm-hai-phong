"""Bài hẹn giờ trên website: tới giờ thì CRM tự hỏi lại website, không ai phải bấm Kiểm lại. Chạy trong vòng nền sẵn có của máy chủ (core.VIEC_NEN), không mở luồng riêng.

Mỗi bài hỏi tối đa TRAN lần, lần sau cách xa hơn lần trước. Website đã đăng thì bài tự sang Đã đăng. Từ lần thứ BAO mà vẫn chưa lên, hoặc bài không còn được hẹn, thì ghi hen_bao để chuông báo người phụ trách (dv_noi_bo.py); người đó đưa lên lại, gỡ hay bài tự lên là hết báo.
Kiểm lại dùng đúng đường của nút Kiểm lại (dv_web_dua.doc_lai), nên lệnh hẹn bị mất câu trả lời cũng được làm rõ."""
import datetime as dt
import logging
import time

from . import core, dv_bai as bai, dv_web as V, dv_web_dua as DU, quyen
from .core import Loi

CACH = (2, 5, 10, 20, 40, 80, 160, 320)  # phút chờ sau mỗi lần hỏi: lần đầu lúc quá giờ một phút, lần cuối chừng 5 tiếng sau
TRAN, BAO = len(CACH), 3
MOI_LUOT = 5  # bài mỗi nhịp, để website chậm không giữ vòng nền quá lâu


class _May:
    """Người gọi là chính CRM: thấy mọi bài, nhật ký ghi Hệ thống."""
    def __init__(self, db):
        self.db = db
        self.user = dict(id=None, role='quanly', quyen=quyen.hieu_luc(quyen.CO_SAN['quanly'][2]))

    def co(self, *k):
        return quyen.co(self.user, *k)


def _toi_luot(db, dia_chi, nay, i=None):
    """Mã các bài tới lượt hỏi. i: chỉ xét một bài."""
    gmt = (dt.datetime.fromtimestamp(nay, dt.timezone.utc) - dt.timedelta(minutes=1)).strftime('%Y-%m-%dT%H:%M:%S')
    return [r[0] for r in db.execute("""SELECT w.bai_id FROM dv_web w JOIN dv_bai b ON b.id=w.bai_id AND b.bo=0 AND b.kenh='web'
        WHERE (:i IS NULL OR w.bai_id=:i) AND w.hen<>'' AND w.hen<=:gmt AND w.hen_lan<:tran AND w.hen_toi<=:nay AND w.chay<:nay AND w.cho<:nay
        AND (w.tt='hen' AND w.trang=:d AND w.y_dinh='' OR w.y_dinh='hen '||:d) ORDER BY w.hen_toi,w.bai_id LIMIT :n""", dict(gmt=gmt, tran=TRAN, nay=nay, d=dia_chi, n=MOI_LUOT, i=i))]


def _mot(i, nay):
    """Hỏi lại một bài. Ghi lần hỏi xuống đĩa trước khi gọi mạng, nên máy tắt giữa chừng cũng không hỏi dồn."""
    with core.LOCK:
        db = core.db()
        try:
            if not _toi_luot(db, V.noi(db).get('dia_chi', ''), nay, i):  # trong lúc hỏi bài trước, bài này có thể đã được gỡ, đăng ngay hay hẹn lại
                return
            lan = db.execute('SELECT hen_lan FROM dv_web WHERE bai_id=?', (i,)).fetchone()[0]
            V.ghi(db, i, dict(hen_lan=lan + 1, hen_toi=nay + CACH[lan] * 60))
            db.commit()
            loi = ''
            try:
                tt = DU.doc_lai(_May(db), dict(id=i))['tt']
            except Loi as e:
                tt, loi = 'hen', e.msg
            bao = '' if tt == 'dang' else 'mat' if tt != 'hen' else ('hong' if loi else 'tre') if lan + 1 >= BAO else ''
            db.execute('UPDATE dv_web SET hen_bao=? WHERE bai_id=? AND hen_lan=?', (bao, i, lan + 1))  # vừa có người hẹn lại thì lần đếm về 0, không báo cho lệnh cũ
            db.commit()
        except BaseException:
            db.rollback()
            raise


def nhip():
    """Một nhịp của vòng nền. Không có bài nào tới giờ thì chỉ tốn một câu đọc."""
    with core.doc() as db:
        d = V.noi(db)
        ds = _toi_luot(db, d['dia_chi'], time.time()) if d else []
    for i in ds:
        try:
            _mot(i, time.time())
        except Exception:  # noqa: BLE001 - một bài hỏng không chặn các bài sau
            logging.exception('Tự kiểm bài hẹn giờ')


def can_bao(db):
    """[{id, viet_id}] bài quá giờ hẹn mà chưa lên website, cho chuông."""
    d = V.noi(db)
    return core.rows(db.execute("SELECT b.id,b.viet_id,w.hen_bao FROM dv_web w JOIN dv_bai b ON b.id=w.bai_id AND b.bo=0 AND b.kenh='web' AND b.tt=? WHERE w.hen_bao<>'' AND (w.trang=? OR w.y_dinh<>'') LIMIT 300", (bai.LICH, d['dia_chi']))) if d else []


def tinh_trang(w):
    """Cho màn hình: đã qua giờ hẹn chưa, CRM đã tự hỏi mấy lần, lần tới lúc nào. None khi bài không hẹn giờ."""
    if not (w['tt'] == 'hen' or w['y_dinh'].startswith('hen ')) and not w['hen_bao']:
        return None
    qua = bool(w['hen']) and w['hen'] <= dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    return dict(qua=qua, lan=w['hen_lan'], tran=TRAN, toi=dt.datetime.fromtimestamp(w['hen_toi']).isoformat(timespec='seconds') if w['hen_toi'] and w['hen_lan'] < TRAN else '', bao=w['hen_bao'])


core.VIEC_NEN.append(nhip)
