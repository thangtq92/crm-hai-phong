"""Đo câu AI soạn: người gửi nguyên, sửa hay bỏ. Tự suy từ câu soạn và tin cửa hàng gửi thật, nhân viên không phải bấm gì thêm.

Không lưu thêm chữ nào của câu soạn hay tin nhắn: mỗi câu một dòng gồm mã băm (xóa ngay khi có kết quả), độ giống và mốc giờ. Không ghi ai gửi.
Chỉ đo câu thật sự hiện ra: khách đang chờ, được trả lời từ CRM, không bị giấu vì cần người tự trả lời.

nguyen: có tin trùng câu soạn, không kể hoa thường, dấu câu, khoảng trắng, biểu tượng
sua:    giống từ SUA phần trăm, hoặc cả câu soạn nằm trong tin gửi
bo:     trả lời từ CRM bằng câu khác, hoặc quá HAN giờ không ai trả lời
Không tính vào tỷ lệ: thay (khách nhắn thêm trước khi có người trả lời, AI soạn câu mới, hoặc đã trả lời trước lúc soạn xong), ngoai (trả lời bằng câu khác ở Pancake, nơi không thấy câu soạn), nguoi (đã giấu câu soạn, nhắc người tự trả lời)
"""
import datetime as dt
import hashlib
import json
import re
import unicodedata
from difflib import SequenceMatcher

from .. import core
from ..core import bay_gio, rows
from ..doanh_so import CHUA_LEN
from . import cau_hinh, chat_nhac, pancake as pc, pk_chat as ch

SUA = 50         # phần trăm giống tối thiểu để coi là có dùng câu soạn (đề xuất)
HAN = 24         # giờ không ai trả lời thì coi là bỏ (đề xuất)
GOP = 10         # phút: các tin gửi liền nhau tính là một lần trả lời
HOI_LAI = 24     # giờ sau câu trả lời, khách hỏi lại đúng điều đã hỏi thì tính là hỏi lại
DU_CAU = 30      # số câu, ít hơn thì ghi chưa đủ số
DU_DON = 10      # số đơn, ít hơn thì ghi chưa đủ số
CHU_DE = {'gia': ch.HOI_GIA, 'size': ch.HOI_SIZE, 'giao': ch.HOI_GIAO, 'hang': ch.HOI_HANG}
TINH = ('nguyen', 'sua', 'bo')

# hoi: điều khách hỏi lúc soạn (gia,size,giao,hang). crm: đã có người trả lời từ CRM. hoi_lai: số tin hỏi lại, NULL là chưa tới lúc đếm
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS chat_soan(hoi_id TEXT NOT NULL, luc TEXT NOT NULL, den_luc TEXT NOT NULL, bam TEXT NOT NULL DEFAULT '', hoi TEXT NOT NULL DEFAULT '', kq TEXT NOT NULL DEFAULT '', giong INTEGER, crm INTEGER NOT NULL DEFAULT 0,
  gui_luc TEXT NOT NULL DEFAULT '', hoi_lai INTEGER, PRIMARY KEY(hoi_id, luc)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS i_chat_soan ON chat_soan(luc);
CREATE INDEX IF NOT EXISTS i_chat_soan_mo ON chat_soan(hoi_id) WHERE kq='';
CREATE INDEX IF NOT EXISTS i_chat_soan_lai ON chat_soan(gui_luc) WHERE hoi_lai IS NULL AND hoi<>'' AND kq IN('nguyen','sua');
"""
_CHO_LAI = "hoi_lai IS NULL AND hoi<>'' AND kq IN('nguyen','sua')"


def _lech(luc, **k):
    return (dt.datetime.fromisoformat(luc) + dt.timedelta(**k)).isoformat(timespec='seconds')


def _tu(chu):
    return re.findall(r'\w+', unicodedata.normalize('NFC', chu or '').lower())


def _bam(chu):
    return hashlib.sha256(' '.join(_tu(chu)).encode()).hexdigest()[:32]


def giong(soan, gui):
    """Phần trăm giống nhau theo từ, đúng thứ tự. 100 chỉ khi trùng hẳn."""
    a, b = _tu(soan), _tu(gui)
    if not a or not b:
        return 0
    if a == b:
        return 100
    tl = int(100 * SequenceMatcher(None, a, b, autojunk=False).ratio())
    nam_trong = len(a) >= 4 and f" {' '.join(a)} " in f" {' '.join(b)} "
    return min(99, max(tl, SUA if nam_trong else 0))


def chu_de(chu):
    t = core.bo_dau(chu)
    return {k for k, luat in CHU_DE.items() if luat.search(t)}


# ---------- Ghi câu vừa soạn ----------
def ghi(db, hid, kq):
    """Gọi ngay sau khi AI đọc xong và hội thoại đã chấm lại. Câu không hiện ra màn thì không ghi."""
    h = db.execute('SELECT id,cho_tu,dot_tu,khach_luc FROM chat_hoi WHERE id=?', (hid,)).fetchone()
    a = db.execute('SELECT luc,den_luc FROM chat_ai WHERE hoi_id=?', (hid,)).fetchone()
    if not h or not a or not h['cho_tu'] or a['den_luc'] < h['khach_luc'] or not _tu(kq.get('goi_y')) or cau_hinh(db, ch.MA).get('gui') is False:
        return
    tin = rows(db.execute("SELECT luc,ben,chu FROM chat_tin WHERE hoi_id=? AND ben='khach' ORDER BY luc DESC LIMIT 200", (hid,)))
    giau = bool(chat_nhac.nhac(tin, h))
    hoi = set().union(*(chu_de(m['chu']) for m in tin if m['luc'] >= h['cho_tu']))
    db.execute('INSERT OR REPLACE INTO chat_soan(hoi_id,luc,den_luc,bam,hoi,kq) VALUES(?,?,?,?,?,?)', (hid, a['luc'], a['den_luc'], '' if giau else _bam(kq['goi_y']), ','.join(k for k in CHU_DE if k in hoi), 'nguoi' if giau else ''))


def da_gui(db, hid):
    """Vừa có người trả lời từ CRM, nơi câu soạn đang hiện."""
    db.execute("UPDATE chat_soan SET crm=1 WHERE hoi_id=? AND kq=''", (hid,))


# ---------- Xét kết quả ----------
def _mot_cau(s, soan, tin, nay, dong):
    """(kq, giống, lúc gửi) hoặc None nếu còn phải chờ. tin: tin khách và cửa hàng sau câu soạn, cũ trước."""
    if not soan or _bam(soan) != s['bam']:
        return 'thay', None, ''
    dau = next((i for i, m in enumerate(tin) if m['ben'] == 'shop' and _tu(m['chu'])), None)
    if dau is None:
        if dong or nay >= _lech(s['luc'], hours=HAN):
            return 'thay' if dong or any(m['ben'] == 'khach' for m in tin) else 'bo', None, ''
        return None
    luc = tin[dau]['luc']
    if luc < _lech(s['luc'], seconds=-5):  # trả lời ở Pancake trong lúc AI đang đọc
        return 'thay', None, ''
    het, cum, khach_tiep = _lech(luc, minutes=GOP), [], False
    for m in tin[dau:]:
        if m['ben'] == 'khach':
            khach_tiep = True
            break
        if m['luc'] <= het and _tu(m['chu']):
            cum.append(m['chu'])
    g = max(giong(soan, c) for c in (*cum[:20], ' '.join(cum[:20])))
    if g == 100:
        return 'nguyen', g, luc
    if not (dong or khach_tiep or nay > het):
        return None  # có thể còn gửi tiếp phần sau
    if g >= SUA:
        return 'sua', g, luc
    return 'thay' if any(m['ben'] == 'khach' for m in tin[:dau]) else 'bo' if s['crm'] else 'ngoai', g, luc


def xet(db, nay, hid=None, dong=False):
    """Kết quả mới của các câu đang chờ: [(kq, giống, lúc gửi, hoi_id, luc)]. dong: phải kết luận ngay vì câu soạn sắp bị thay."""
    dk, a = ("s.kq='' AND s.hoi_id=?", (hid,)) if hid else ("s.kq=''", ())
    ds, tin = rows(db.execute(f'SELECT s.*,a.kq ai FROM chat_soan s LEFT JOIN chat_ai a ON a.hoi_id=s.hoi_id WHERE {dk}', a)), {}
    for m in db.execute(f"""SELECT s.luc soan_luc,t.hoi_id,t.luc,t.ben,CASE WHEN t.ben='shop' THEN t.chu END chu FROM chat_soan s JOIN chat_tin t ON t.hoi_id=s.hoi_id AND t.luc>s.den_luc
            WHERE {dk} AND t.ben IN('shop','khach') ORDER BY t.luc,t.id""", a):
        tin.setdefault((m['hoi_id'], m['soan_luc']), []).append(m)
    ra = []
    for s in ds:
        k = _mot_cau(s, json.loads(s['ai']).get('goi_y') if s['ai'] else '', tin.get((s['hoi_id'], s['luc']), []), nay, dong)
        if k:
            ra.append((*k, s['hoi_id'], s['luc']))
    return ra


def _luu(db, ds):
    db.executemany("UPDATE chat_soan SET kq=?,giong=?,gui_luc=?,bam='' WHERE hoi_id=? AND luc=? AND kq=''", ds)


def dong(db, hid):
    """Câu cũ của hội thoại này sắp bị câu mới ghi đè: kết luận trước khi mất chữ để so."""
    _luu(db, xet(db, bay_gio(), hid, True))


def _hoi_lai(db, nay):
    """[(số tin hỏi lại, hoi_id, luc)] của các câu đã gửi đủ HOI_LAI giờ."""
    dk, moc = f'{_CHO_LAI} AND gui_luc<=?', _lech(nay, hours=-HOI_LAI)
    dem = {(r['hoi_id'], r['luc']): [set(r['hoi'].split(',')), 0] for r in db.execute(f'SELECT hoi_id,luc,hoi FROM chat_soan WHERE {dk} ORDER BY gui_luc LIMIT 500', (moc,))}
    for m in db.execute(f"""SELECT s.hoi_id,s.luc,t.chu FROM (SELECT hoi_id,luc,gui_luc FROM chat_soan WHERE {dk} ORDER BY gui_luc LIMIT 500) s JOIN chat_tin t ON t.hoi_id=s.hoi_id AND t.luc>s.gui_luc
            AND t.luc<=strftime('%Y-%m-%dT%H:%M:%S',s.gui_luc,'+{HOI_LAI} hours') WHERE t.ben='khach'""", (moc,)):
        d = dem[m['hoi_id'], m['luc']]
        d[1] += bool(d[0] & chu_de(m['chu']))
    return [(n, *k) for k, (_, n) in dem.items()]


def quet():
    """Vòng nền gọi mỗi lượt. Tính ngoài khóa ghi, có gì đổi mới ghi. Dòng quá hạn giữ tin thì xóa."""
    nay, han = bay_gio(), core.cong_ngay(core.hom_nay(), -ch.GIU)
    with core.doc() as db:
        ds, lai = xet(db, nay), _hoi_lai(db, nay)
        cu = db.execute('SELECT 1 FROM chat_soan WHERE luc<? LIMIT 1', (han,)).fetchone()
    if ds or lai or cu:
        with pc._ghi() as db:
            _luu(db, ds)
            db.executemany('UPDATE chat_soan SET hoi_lai=? WHERE hoi_id=? AND luc=?', lai)
            db.execute('DELETE FROM chat_soan WHERE luc<?', (han,))


# ---------- Số đo ----------
def _so_don(db, tu):
    """Đơn chốt từ ngày tu của khách có hội thoại AI đã đọc: đơn nối thẳng với hội thoại, hoặc đơn của cùng số điện thoại lên trong lần hỏi gần nhất."""
    return db.execute(f"""WITH k AS (SELECT c.id,MIN(h.dot_tu) tu FROM chat_ai a JOIN chat_hoi h ON h.id=a.hoi_id JOIN customers c ON c.phone=h.sdt WHERE h.sdt<>'' AND h.dot_tu<>'' GROUP BY c.id),
        d AS (SELECT o.id FROM k JOIN orders o ON o.customer_id=k.id AND o.created>=k.tu UNION SELECT h.don_id FROM chat_ai a JOIN chat_hoi h ON h.id=a.hoi_id WHERE h.don_id IS NOT NULL)
        SELECT COUNT(*) FROM d JOIN orders o ON o.id=d.id WHERE o.created>=? AND o.status<>'Hủy đơn' AND NOT {CHUA_LEN}""", (tu,)).fetchone()[0]


def so_do(db, ngay):
    """Số đo trong `ngay` ngày gần nhất. Tỷ lệ là None khi ít hơn DU_CAU câu, tiền mỗi đơn là None khi ít hơn DU_DON đơn."""
    tu = core.cong_ngay(core.hom_nay(), 1 - ngay)
    dem = dict.fromkeys((*TINH, 'thay', 'ngoai', 'nguoi', ''), 0) | {r[0]: r[1] for r in db.execute('SELECT kq,COUNT(*) FROM chat_soan WHERE luc>=? GROUP BY kq', (tu,))}
    dem['cho'], mau = dem.pop(''), sum(dem[k] for k in TINH)
    lai = db.execute('SELECT COUNT(*),COALESCE(SUM(hoi_lai>0),0),COALESCE(SUM(hoi_lai),0) FROM chat_soan WHERE luc>=? AND hoi_lai IS NOT NULL', (tu,)).fetchone()
    usd, don = db.execute('SELECT COALESCE(SUM(usd),0) FROM chat_ai_ngay WHERE ngay>=?', (tu,)).fetchone()[0], _so_don(db, tu)
    return {'ngay': ngay, 'tu': tu, 'du_cau': DU_CAU, 'du_don': DU_DON, 'dem': dem, 'mau': mau, 'ty_le': {k: round(100 * dem[k] / mau, 1) for k in TINH} if mau >= DU_CAU else None,
            'hoi_lai': {'mau': lai[0], 'cau': lai[1], 'lan': lai[2], 'ty_le': round(100 * lai[1] / lai[0], 1) if lai[0] >= DU_CAU else None},
            'tien': {'usd': round(usd, 4), 'don': don, 'moi_don': round(usd / don, 4) if don >= DU_DON else None}}
