"""Tự gửi việc của Trợ lý chuyên môn sang Claude: có bước tới lượt ở cổng phien thì CRM mở ngay một phiên trên cloud, phiên đó tự lấy lệnh, làm, nộp qua khóa hpa_ (dv_tc_phien.py).

Gửi ra ngoài CHỈ mã lượt. Chưa nối lịch thì không gọi gì, bước chờ như trước và vẫn chép tay được.
Tình trạng gửi nằm ở dv_tc_vong.mo: {tt: dang|duoc|chua_ro|hong|nghi, luc, ma, link, cau, nhan}. nhan: lần cuối phiên tới lấy hoặc nộp việc. nghi: phiên đã tới mà không còn việc nên đã dừng.
Một phiên làm nối tiếp mọi bước tới lượt của lượt đó, nên phiên đang chạy thì không mở phiên thứ hai."""
import datetime as dt
import json
import logging
import secrets
import threading

from . import core, dv_tc as T, dv_tc_cong as C, dv_tc_so as S
from .chong_don import ChongDon
from .core import Loi, bay_gio
from .nguon import goi_lich

IM, GIU = 15, 5  # phút: phiên không động tĩnh lâu hơn IM thì coi như đã dừng; chưa rõ đã mở chưa thì giữ GIU
MOI_GIO, MOT_NGUOI = 30, 20  # lần mỗi giờ: trần của Claude cho một lịch, và phần tối đa của một người để không lấy hết phần người khác
_chan = ChongDon(Loi)
CHUA_RO = 'Chưa rõ Claude đã nhận chưa. Chờ 5 phút, bài chưa về thì gửi lại'


def ly_do(db):
    """'' là gửi tự động được, còn lại là vì sao chưa."""
    return C.san(db, 'phien') or ('' if goi_lich.doc() else 'Chưa nối lịch chạy của Claude')


def doc(db, l):
    r = db.execute('SELECT mo FROM dv_tc_vong WHERE luot_id=? AND so=?', (l['id'], l['vong'])).fetchone()
    return json.loads(r[0]) if r and r[0] else {}


def _ghi(db, lid, vong, d):
    db.execute('UPDATE dv_tc_vong SET mo=? WHERE luot_id=? AND so=?', (T.gon(d), lid, vong))


def dang_song(d):
    """Đang có phiên nhận lượt này, hoặc có thể có. Không mở thêm, kẻo hai phiên làm trùng."""
    if d.get('tt') not in ('dang', 'duoc', 'chua_ro'):
        return False
    phut = IM if d['tt'] == 'duoc' or d.get('nhan') else GIU
    return max(d['luc'], d.get('nhan') or '') > (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def xem(db, l):
    """Cho màn một lượt: {noi, ly_do, tt, luc, nhan, link, cau, song}."""
    d, ly = doc(db, l), ly_do(db)
    return dict(noi=not ly, ly_do=ly, song=dang_song(d), **{k: d.get(k, '') for k in ('tt', 'luc', 'nhan', 'link', 'cau')})


def nhip(uid):
    """Trần số lần mở phiên của một người và của cả lịch. Quá thì ném Loi."""
    _chan.qua(f'nguoi {uid}', 'mo', [(3600, MOT_NGUOI, f'Việc của bạn đã gửi {MOT_NGUOI} lần trong một giờ. Chờ thêm rồi gửi lại')])
    _chan.qua('lich', 'mo', [(3600, MOI_GIO, f'Đã gửi {MOI_GIO} lần trong một giờ, bằng trần của Claude. Chờ thêm rồi gửi lại')])


def nhip_phu():
    """Việc phụ (AI điền phiếu): tính vào trần chung của lịch nhưng chỉ được dùng một phần ba, để đơn thật luôn còn chỗ."""
    _chan.qua('phu', 'mo', [(3600, MOI_GIO // 3, 'Claude đang bận, tạm ngừng điền phiếu. Gửi luôn để thợ tự đề xuất, hoặc thử lại sau ít phút')])
    _chan.qua('lich', 'mo', [(3600, MOI_GIO, f'Đã gửi {MOI_GIO} lần trong một giờ, bằng trần của Claude. Chờ thêm rồi gửi lại')])


def mo(db, l, luon=False):
    """Gọi khi giữ khóa ghi và có bước cổng phien tới lượt. luon: vừa có AI khác làm xong bước trước, phiên cũ có thể đã nghỉ nên mở phiên mới."""
    if ly_do(db) or not luon and dang_song(doc(db, l)):
        return
    d = dict(tt='dang', luc=bay_gio(), ma=secrets.token_hex(8))
    try:
        if q := S.het_lan(db, S.da_mo(db, l)):
            raise Loi(q)
        nhip(l['nguoi'])
    except Loi as e:
        return _ghi(db, l['id'], l['vong'], d | dict(tt='hong', cau=e.msg))
    _ghi(db, l['id'], l['vong'], d)
    S.ghi(db, buoc_id=0, luot_id=l['id'], vong=l['vong'], cong='phien', model='', usd=0, tt='xong')  # mở phiên cũng là một lượt trong ngày
    threading.Thread(target=_nen, args=(l['id'], l['vong'], d['ma']), daemon=True, name='tro-ly-mo').start()


def _con(db, lid, vong, ma):
    """Tình trạng của đúng lần gửi này, {} nếu lượt đã hủy, sang vòng khác hoặc đã có lần gửi mới."""
    r = db.execute("SELECT v.mo FROM dv_tc_vong v JOIN dv_tc_luot l ON l.id=v.luot_id AND l.vong=v.so WHERE v.luot_id=? AND v.so=? AND l.tt NOT IN('dat','huy','nop','qua')", (lid, vong)).fetchone()
    d = json.loads(r[0]) if r and r[0] else {}
    return d if d.get('ma') == ma else {}


def _nen(lid, vong, ma):
    """Luồng nền. Chờ được khóa nghĩa là lệnh mở lượt đã lưu xong; lệnh đó hỏng thì không thấy mã này, không gọi ra ngoài."""
    with core.LOCK:
        if not _con(core.db(), lid, vong, ma):
            return
    try:
        kq = dict(tt='duoc', link=goi_lich.goi(f'Lượt {lid}'))
    except goi_lich.ChuaRo as e:
        kq = dict(tt='chua_ro', cau=f'{e}. {CHUA_RO}')
    except Loi as e:
        kq = dict(tt='hong', cau=e.msg)
    except Exception:  # noqa: BLE001 - luồng nền không được chết lặng
        logging.exception('Gửi việc trợ lý sang Claude')
        kq = dict(tt='chua_ro', cau=CHUA_RO)
    with core.LOCK:
        db = core.db()
        try:
            if d := _con(db, lid, vong, ma):  # phiên có thể đã tới lấy việc trước khi lời gọi trả về: giữ nhan, nghi
                if d['tt'] == 'nghi' or d.get('nhan') and kq['tt'] != 'duoc':
                    kq = {'link': kq.get('link', '')}
                _ghi(db, lid, vong, d | kq)
                db.commit()
        except Exception:  # noqa: BLE001
            db.rollback()
            logging.exception('Lưu tình trạng gửi việc trợ lý')


# ---------- Phiên tới ----------
def den(db, lid, con):
    """Lệnh SQL ghi lúc phiên tới lấy việc của lượt này. con=False: không còn việc, phiên sẽ dừng."""
    return ("UPDATE dv_tc_vong SET mo=json_set(mo,'$.nhan',?,'$.tt',CASE WHEN ? THEN 'duoc' ELSE 'nghi' END) WHERE luot_id=? AND mo<>'' AND so=(SELECT vong FROM dv_tc_luot WHERE id=?)", (bay_gio(), int(con), lid, lid))
