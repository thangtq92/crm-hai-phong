"""Đưa bài kênh Website của dự án Dịch vụ lên WordPress: nháp, hẹn giờ, đăng, gỡ. Tệp này giữ bảng, luật và dấu duyệt; lượt gửi đi ở dv_web_dua.py, ảnh ở dv_web_anh.py, API ở api_dv_web.py, câu đọc ở dv_web_doc.py, chữ và chấm ở dv_web_chu.py, gọi mạng ở nguon/wordpress.py.

Chỉ đưa lên đúng bản đã duyệt: lúc duyệt, duyet() ghi dấu của nội dung và các ô website; dấu lúc đưa lên phải khớp.
Một bài trên CRM là một bài trên website. Mỗi bài có mã riêng nằm trong đường dẫn tạm và trong một dòng chú thích ẩn của bài, nên mất mạng giữa chừng thì lần sau tìm lại đúng bài đó chứ không tạo bài hai. Mã bài của WordPress lưu ngay khi biết, trước khi đổi trạng thái.
Trước khi gửi lệnh, lưu ý định (cột y_dinh) xuống đĩa; chỉ xóa khi biết chắc kết quả. Còn ý định là website có thể đã nhận lệnh mà CRM chưa biết, nên chưa cho mở lại, bỏ, đổi kênh.
Mỗi bài một lúc chỉ một lượt chạy (cột chay). Lúc chờ mạng thì nhả khóa ghi, nên mọi thứ phải lưu xong trước đó."""
import datetime as dt
import hashlib
import json
import re
import secrets
import time

from . import core, dv_bai as bai, dv_mkt as M, dv_tc as T, dv_web_anh as A, dv_web_chu as C
from .core import Loi, doc_int, one
from .dv_tc_cong import kho_that
from .dv_web_gui import VIEC  # noqa: F401  nơi khác gọi qua đây
from .nguon import wordpress as W

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_web(bai_id INTEGER PRIMARY KEY, ma TEXT NOT NULL, tieu_de TEXT NOT NULL DEFAULT '', mo_ta TEXT NOT NULL DEFAULT '', duong_dan TEXT NOT NULL DEFAULT '', tu_khoa TEXT NOT NULL DEFAULT '', chuyen_muc TEXT NOT NULL DEFAULT '[]',
  dau_duyet TEXT NOT NULL DEFAULT '', trang TEXT NOT NULL DEFAULT '', wp_id INTEGER, tt TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', hen TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', nhac TEXT NOT NULL DEFAULT '',
  dau_web TEXT NOT NULL DEFAULT '', chay REAL NOT NULL DEFAULT 0, cho REAL NOT NULL DEFAULT 0, y_dinh TEXT NOT NULL DEFAULT '', cm_goc TEXT NOT NULL DEFAULT '[]', cm_gui TEXT NOT NULL DEFAULT '[]', updated TEXT NOT NULL DEFAULT '',
  dai_dien TEXT NOT NULL DEFAULT '', dd_gui INTEGER NOT NULL DEFAULT 0, hen_lan INTEGER NOT NULL DEFAULT 0, hen_toi REAL NOT NULL DEFAULT 0, hen_bao TEXT NOT NULL DEFAULT '', trang_cu TEXT NOT NULL DEFAULT '', luot TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS dvweb_tt ON dv_web(tt);
"""
# tt: '' chưa đưa | nhap | hen | dang | go: trạng thái thật lần cuối biết được. loi: lần gần nhất chưa xong. chay, cho: giây, lượt đang chạy tới lúc nào thì coi như hỏng, và chưa được thử lại trước lúc nào. luot: mã riêng của lượt đang chạy, lượt cũ đã quá giờ không còn khớp nên không ghi đè được
# dai_dien: '' là ảnh đầu tiên, 'khong' là bỏ, còn lại là mã ảnh. dd_gui: mã media của ảnh đại diện gửi lần cuối, 0 là chưa. hen_lan, hen_toi, hen_bao: CRM tự kiểm bài hẹn giờ, xem dv_web_hen.py. trang_cu: website vừa bỏ theo dõi, còn tới khi bài lên website mới, xem dv_web_cu.py
# y_dinh: 'việc địa chỉ website' của lệnh chưa rõ kết quả. cm_goc, cm_gui: chuyên mục mặc định website tự xếp lúc tạo bài, và chuyên mục CRM gửi lần cuối
O = ('tieu_de', 'mo_ta', 'duong_dan', 'tu_khoa')
DAI = {'tieu_de': ('Tiêu đề tìm kiếm', 120), 'mo_ta': ('Mô tả', 320), 'duong_dan': ('Đường dẫn', 200), 'tu_khoa': ('Từ khóa', 100)}
VN = dt.timezone(dt.timedelta(hours=7))
GIU, NGHI = 180, 60  # giây: lượt chạy lâu hơn GIU là máy chủ đã tắt giữa chừng; chưa rõ website đã nhận chưa thì chờ NGHI rồi mới thử lại, để bài đang tạo dở kịp hiện ra
MA_SEO = re.compile(r'[<>]|%(?:[\w-]+\([^)]*\)|\S+)%')  # thẻ HTML, và %biến% mà Rank Math tự thay bằng dữ liệu khác của website
DUNG = 'Lượt trước dừng giữa chừng. Bấm Kiểm lại để xem website đang có gì'
CHUA_RO = 'Chưa rõ website đã nhận chưa. Bấm Kiểm lại trước'
TRUOC_DAY = 'Bài này nằm ở website nối trước đây. Nối lại website đó, hoặc nhờ Chủ hệ thống bỏ theo dõi ở website cũ để đưa lên website mới'
CHAN_MAU = 'Đang xem dữ liệu mẫu nên không nối ra website thật'


def _luc():
    return dt.datetime.now().isoformat()  # tới phần triệu giây: hai lần lưu sát nhau vẫn khác nhau


# ---------- Đọc ----------
def o_web(db, i):
    """Phần website của một bài, chưa có dòng nào thì trả ô trống."""
    r = one(db.execute('SELECT * FROM dv_web WHERE bai_id=?', (i,))) or dict(bai_id=i, ma='', dau_duyet='', trang='', wp_id=None, tt='', link='', hen='', luc='', loi='', nhac='', dau_web='', chay=0, cho=0, y_dinh='', updated='', chuyen_muc='[]', cm_goc='[]', cm_gui='[]', dai_dien='', dd_gui=0, hen_lan=0, hen_toi=0, hen_bao='', trang_cu='', luot='', **dict.fromkeys(O, ''))
    return r | {k: json.loads(r[k]) for k in ('chuyen_muc', 'cm_goc', 'cm_gui')} | dict(anh=A.cua(db, i))


def noi_cu(w, dia_chi):
    """Bài, hoặc lệnh còn dở của bài, thuộc một website khác với website đang nối."""
    return bool(w['wp_id'] and w['trang'] != dia_chi or w['y_dinh'] and w['y_dinh'].split(' ')[1] != dia_chi)


def loi_cua(w):
    """Câu lỗi để hiện. Máy tắt giữa chừng thì không kịp ghi lỗi, chỉ còn ý định."""
    return w['loi'] or (DUNG if w['y_dinh'] and w['chay'] < time.time() else '')


def lay(x, v):
    b = bai.lay(x, v)
    if b['kenh'] != 'web':
        raise Loi('Chỉ bài kênh Website mới đưa lên website được', 409)
    return b, o_web(x.db, b['id'])


def noi(db):
    """Khóa đang dùng, {} khi chưa nối hoặc đang ở kho mẫu."""
    return W.doc() if kho_that(db) else {}


def can_noi(db):
    if not kho_that(db):
        raise Loi(CHAN_MAU, 403)
    if not (d := W.doc()):
        raise Loi('Chưa nối website. Chủ hệ thống nối ở màn Website trước', 409)
    return d


def dau(b, w):
    """Dấu của đúng những gì sẽ lên website."""
    anh = [[[a['ma'], a['alt']] for a in w['anh']], w['dai_dien']] if w['anh'] else []  # bài không có ảnh giữ dấu như trước, khỏi phải duyệt lại
    return hashlib.sha256(json.dumps([b['ten'], b['nd'], w['tieu_de'], w['mo_ta'], w['duong_dan'], w['tu_khoa'], w['chuyen_muc'], *anh], ensure_ascii=False).encode()).hexdigest()


def nut(b, w, user, dia_chi):
    """Việc người này bấm được. dia_chi: website đang nối, '' là chưa nối."""
    co, ds = bai.duoc_lam(b, user, set()), []
    if b['tt'] <= bai.THIET and 'sua' in co:
        ds.append('sua')
    if not dia_chi or noi_cu(w, dia_chi):
        return ds
    dua = 'dang' in bai.duoc_lam(b | dict(tt=bai.LICH), user, set())  # bài Đã đăng: người từng bấm đăng được thì cập nhật được
    if b['tt'] == bai.LICH and dua:
        ds += [] if w['tt'] == 'dang' else ['hen'] if w['tt'] == 'hen' else ['nhap', 'hen']
    if b['tt'] == bai.DANG and dua and w['trang_cu'] and w['tt'] != 'dang':  # đã đăng ở website cũ, nay đưa sang website mới
        ds.append('nhap')
    if dua and (b['tt'] == bai.LICH or b['tt'] == bai.DANG and (w['trang'] or w['trang_cu'])):  # Đã đăng mà CRM chưa từng đưa lên là bài đăng tay: đưa nữa sẽ thành hai bài
        ds.append('dang')
    if (w['y_dinh'] or w['wp_id'] and w['tt'] in ('hen', 'dang')) and 'mo_lai' in bai.duoc_lam(b | dict(tt=max(b['tt'], bai.LICH)), user, set()):
        ds.append('go')
    return ds + (['doc_lai'] if w['wp_id'] or w['loi'] or w['y_dinh'] else [])


def cham(db, b, w, trang):
    return C.cham(b, w, bai.cau_cam(db, b['ten'], b['nd'], w['tieu_de'], w['mo_ta'], *(a['alt'] for a in w['anh'])), trang)


def gio_hen(b):
    """Giờ hẹn của bài, hiểu là giờ Việt Nam, đổi sang giờ quốc tế để gửi đi. Không dựa vào múi giờ của máy chủ hay của WordPress."""
    if not (b['ngay'] and b['gio']):
        return ''
    try:
        return dt.datetime.fromisoformat(f"{b['ngay']}T{b['gio']}:00").replace(tzinfo=VN).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    except OverflowError:  # ngày gõ nhầm thành năm 1
        return f"{b['ngay']}T00:00:00"


# ---------- Ghi các ô website ----------
def ghi(db, i, d):
    db.execute('INSERT OR IGNORE INTO dv_web(bai_id,ma) VALUES(?,?)', (i, 'crmbai' + secrets.token_hex(8)))
    if d:
        db.execute(f"UPDATE dv_web SET {','.join(k + '=?' for k in d)} WHERE bai_id=?", (*d.values(), i))


def lay_sua(x, v):
    """Bài người này đang sửa được phần website, kể cả ảnh."""
    h, w = lay(x, v)
    if 'sua' not in bai.duoc_lam(h, x.user, set()):
        raise Loi('Bạn chỉ sửa được bài của mình', 403)
    if h['tt'] > bai.THIET:
        raise Loi(f"Bài {'đang chờ duyệt' if h['tt'] == bai.CHO else 'đã duyệt'} nên phần website cũng khóa. {'Rút về' if h['tt'] == bai.CHO else 'Mở lại'} rồi hãy sửa", 409)
    return h, w


def luu(x, b):
    h, w = lay_sua(x, b.get('id'))
    if 'updated' in b and b['updated'] != w['updated']:
        raise Loi('Phần website của bài vừa được người khác sửa. Mở lại để xem bản mới', 409)
    d = {k: ' '.join(T.doc_dai(b.get(k), *DAI[k]).split()) for k in O if k in b}
    if ten := next((DAI[k][0] for k in O if k != 'duong_dan' and MA_SEO.search(d.get(k, ''))), ''):
        raise Loi(f'Ô {ten} không dùng dấu < > và không để hai dấu % ôm sát chữ, vì website hiểu đó là mã. Ví dụ viết "từ 50% tới 70%"')
    if d.get('duong_dan') and not (s := C.duong_dan(d['duong_dan'])):
        raise Loi('Đường dẫn phải có chữ hoặc số')
    elif d.get('duong_dan'):
        d['duong_dan'] = s
    if 'chuyen_muc' in b:
        if not isinstance(b['chuyen_muc'] or [], list) or len(b['chuyen_muc'] or []) > 10:
            raise Loi('Chọn tối đa 10 chuyên mục')
        d['chuyen_muc'] = json.dumps(list(dict.fromkeys(doc_int(c, 'Chuyên mục', 1) for c in b['chuyen_muc'] or [])))
    luc = _luc()
    ghi(x.db, h['id'], d | dict(updated=luc))
    if any(k in d and d[k] != w[k] for k in ('tieu_de', 'mo_ta')):  # chữ hiện trên Google cũng là chữ của bài
        x.db.execute('UPDATE dv_bai SET soan=? WHERE id=?', (bai.them_soan(h['soan'], x.user['id']), h['id']))
    M.nk(x.db, 'bai', h['id'], x.user['id'], 'Sửa phần website')
    return dict(updated=luc)


# ---------- dv_bai.py gọi sang ----------
def duyet(db, h, xong):
    """Bài vừa được duyệt thì ghi dấu bản đã duyệt; vừa bị trả, rút, mở lại thì bỏ dấu."""
    if h['kenh'] == 'web' and (xong or o_web(db, h['id'])['ma']):
        ghi(db, h['id'], dict(dau_duyet=dau(h, o_web(db, h['id'])), loi='') if xong else dict(dau_duyet='', hen_bao=''))


def chan(db, h, viec):
    """Trước khi mở lại, bỏ, đổi kênh: bài đang hẹn giờ thì WordPress vẫn tự đăng, nên phải gỡ trước. Website đó không còn nối thì CRM không gỡ được, cho qua. Còn lệnh chưa rõ kết quả thì không cho qua, kể cả khi đã đổi website."""
    w = o_web(db, h['id']) if h['kenh'] == 'web' else None
    if not w or not w['ma']:
        return
    if w['chay'] > time.time():
        raise Loi('Bài đang được gửi lên website. Chờ ít giây rồi làm lại', 409)
    if w['y_dinh'] and viec in ('mo_lai', 'bo', 'kenh'):
        raise Loi(CHUA_RO + (f". Bài gửi sang {w['y_dinh'].split(' ')[1]}, nên nối lại website đó rồi kiểm, hoặc nhờ Chủ hệ thống bấm Bỏ theo dõi ở website cũ" if noi_cu(w, noi(db).get('dia_chi')) else ''), 409)
    if w['wp_id'] and w['trang'] == noi(db).get('dia_chi') and w['tt'] in (('hen',) if viec == 'mo_lai' else ('hen', 'dang') if viec in ('bo', 'kenh') else ()):
        raise Loi(f"Bài {'đang hẹn giờ' if w['tt'] == 'hen' else 'đang hiện'} trên website. Bấm Gỡ khỏi website trước", 409)
