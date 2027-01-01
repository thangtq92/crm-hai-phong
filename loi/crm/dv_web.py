"""Đưa bài kênh Website của dự án Dịch vụ lên WordPress: nháp, hẹn giờ, đăng, gỡ. API ở api_dv_web.py, câu đọc ở dv_web_doc.py, chữ và chấm ở dv_web_chu.py, gọi mạng ở nguon/wordpress.py.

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

from . import core, dv_bai as bai, dv_mkt as M, dv_tc as T, dv_web_chu as C, dv_web_gui as G
from .core import Loi, bay_gio, doc_int, hom_nay, nhat_ky, one
from .dv_tc_cong import kho_that
from .dv_web_gui import VIEC
from .nguon import wordpress as W

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_web(bai_id INTEGER PRIMARY KEY, ma TEXT NOT NULL, tieu_de TEXT NOT NULL DEFAULT '', mo_ta TEXT NOT NULL DEFAULT '', duong_dan TEXT NOT NULL DEFAULT '', tu_khoa TEXT NOT NULL DEFAULT '', chuyen_muc TEXT NOT NULL DEFAULT '[]',
  dau_duyet TEXT NOT NULL DEFAULT '', trang TEXT NOT NULL DEFAULT '', wp_id INTEGER, tt TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', hen TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', nhac TEXT NOT NULL DEFAULT '',
  dau_web TEXT NOT NULL DEFAULT '', chay REAL NOT NULL DEFAULT 0, cho REAL NOT NULL DEFAULT 0, y_dinh TEXT NOT NULL DEFAULT '', cm_goc TEXT NOT NULL DEFAULT '[]', cm_gui TEXT NOT NULL DEFAULT '[]', updated TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS dvweb_tt ON dv_web(tt);
"""
# tt: '' chưa đưa | nhap | hen | dang | go: trạng thái thật lần cuối biết được. loi: lần gần nhất chưa xong. chay, cho: giây, lượt đang chạy tới lúc nào thì coi như hỏng, và chưa được thử lại trước lúc nào
# y_dinh: 'việc địa chỉ website' của lệnh chưa rõ kết quả. cm_goc, cm_gui: chuyên mục mặc định website tự xếp lúc tạo bài, và chuyên mục CRM gửi lần cuối
O = ('tieu_de', 'mo_ta', 'duong_dan', 'tu_khoa')
DAI = {'tieu_de': ('Tiêu đề tìm kiếm', 120), 'mo_ta': ('Mô tả', 320), 'duong_dan': ('Đường dẫn', 200), 'tu_khoa': ('Từ khóa', 100)}
VN = dt.timezone(dt.timedelta(hours=7))
GIU, NGHI = 180, 60  # giây: lượt chạy lâu hơn GIU là máy chủ đã tắt giữa chừng; chưa rõ website đã nhận chưa thì chờ NGHI rồi mới thử lại, để bài đang tạo dở kịp hiện ra
MA_SEO = re.compile(r'[<>]|%(?:[\w-]+\([^)]*\)|\S+)%')  # thẻ HTML, và %biến% mà Rank Math tự thay bằng dữ liệu khác của website
DUNG = 'Lượt trước dừng giữa chừng. Bấm Kiểm lại để xem website đang có gì'
CHUA_RO = 'Chưa rõ website đã nhận chưa. Bấm Kiểm lại trước'
TRUOC_DAY = 'Bài này nằm ở website nối trước đây. Nối lại website đó mới kiểm, sửa, gỡ được'
CHAN_MAU = 'Đang xem dữ liệu mẫu nên không nối ra website thật'


def _luc():
    return dt.datetime.now().isoformat()  # tới phần triệu giây: hai lần lưu sát nhau vẫn khác nhau


# ---------- Đọc ----------
def o_web(db, i):
    """Phần website của một bài, chưa có dòng nào thì trả ô trống."""
    r = one(db.execute('SELECT * FROM dv_web WHERE bai_id=?', (i,))) or dict(bai_id=i, ma='', dau_duyet='', trang='', wp_id=None, tt='', link='', hen='', luc='', loi='', nhac='', dau_web='', chay=0, cho=0, y_dinh='', updated='', chuyen_muc='[]', cm_goc='[]', cm_gui='[]', **dict.fromkeys(O, ''))
    return r | {k: json.loads(r[k]) for k in ('chuyen_muc', 'cm_goc', 'cm_gui')}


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
    return hashlib.sha256(json.dumps([b['ten'], b['nd'], w['tieu_de'], w['mo_ta'], w['duong_dan'], w['tu_khoa'], w['chuyen_muc']], ensure_ascii=False).encode()).hexdigest()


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
    if dua and (b['tt'] == bai.LICH or b['tt'] == bai.DANG and w['trang']):  # Đã đăng mà CRM chưa từng đưa lên là bài đăng tay: đưa nữa sẽ thành hai bài
        ds.append('dang')
    if (w['y_dinh'] or w['wp_id'] and w['tt'] in ('hen', 'dang')) and 'mo_lai' in bai.duoc_lam(b | dict(tt=max(b['tt'], bai.LICH)), user, set()):
        ds.append('go')
    return ds + (['doc_lai'] if w['wp_id'] or w['loi'] or w['y_dinh'] else [])


def cham(db, b, w, trang):
    return C.cham(b, w, bai.cau_cam(db, b['ten'], b['nd'], w['tieu_de'], w['mo_ta']), trang)


def gio_hen(b):
    """Giờ hẹn của bài, hiểu là giờ Việt Nam, đổi sang giờ quốc tế để gửi đi. Không dựa vào múi giờ của máy chủ hay của WordPress."""
    if not (b['ngay'] and b['gio']):
        return ''
    try:
        return dt.datetime.fromisoformat(f"{b['ngay']}T{b['gio']}:00").replace(tzinfo=VN).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    except OverflowError:  # ngày gõ nhầm thành năm 1
        return f"{b['ngay']}T00:00:00"


# ---------- Ghi các ô website ----------
def _ghi(db, i, d):
    db.execute('INSERT OR IGNORE INTO dv_web(bai_id,ma) VALUES(?,?)', (i, 'crmbai' + secrets.token_hex(8)))
    if d:
        db.execute(f"UPDATE dv_web SET {','.join(k + '=?' for k in d)} WHERE bai_id=?", (*d.values(), i))


def luu(x, b):
    h, w = lay(x, b.get('id'))
    if 'sua' not in bai.duoc_lam(h, x.user, set()):
        raise Loi('Bạn chỉ sửa được bài của mình', 403)
    if h['tt'] > bai.THIET:
        raise Loi(f"Bài {'đang chờ duyệt' if h['tt'] == bai.CHO else 'đã duyệt'} nên phần website cũng khóa. {'Rút về' if h['tt'] == bai.CHO else 'Mở lại'} rồi hãy sửa", 409)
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
    _ghi(x.db, h['id'], d | dict(updated=luc))
    M.nk(x.db, 'bai', h['id'], x.user['id'], 'Sửa phần website')
    return dict(updated=luc)


# ---------- dv_bai.py gọi sang ----------
def duyet(db, h, xong):
    """Bài vừa được duyệt thì ghi dấu bản đã duyệt; vừa bị trả, rút, mở lại thì bỏ dấu."""
    if h['kenh'] == 'web' and (xong or o_web(db, h['id'])['ma']):
        _ghi(db, h['id'], dict(dau_duyet=dau(h, o_web(db, h['id'])), loi='') if xong else dict(dau_duyet=''))


def chan(db, h, viec):
    """Trước khi mở lại, bỏ, đổi kênh: bài đang hẹn giờ thì WordPress vẫn tự đăng, nên phải gỡ trước. Website đó không còn nối thì CRM không gỡ được, cho qua. Còn lệnh chưa rõ kết quả thì không cho qua, kể cả khi đã đổi website."""
    w = o_web(db, h['id']) if h['kenh'] == 'web' else None
    if not w or not w['ma']:
        return
    if w['chay'] > time.time():
        raise Loi('Bài đang được gửi lên website. Chờ ít giây rồi làm lại', 409)
    if w['y_dinh'] and viec in ('mo_lai', 'bo', 'kenh'):
        raise Loi(CHUA_RO + (f". Bài gửi sang {w['y_dinh'].split(' ')[1]}, nên nối lại website đó rồi kiểm" if noi_cu(w, noi(db).get('dia_chi')) else ''), 409)
    if w['wp_id'] and w['trang'] == noi(db).get('dia_chi') and w['tt'] in (('hen',) if viec == 'mo_lai' else ('hen', 'dang') if viec in ('bo', 'kenh') else ()):
        raise Loi(f"Bài {'đang hẹn giờ' if w['tt'] == 'hen' else 'đang hiện'} trên website. Bấm Gỡ khỏi website trước", 409)


# ---------- Đưa lên, gỡ, kiểm lại ----------
def _nhan(db, i):
    """Giành lượt chạy của bài này và lưu luôn, để lúc nhả khóa ghi người khác thấy."""
    nay = time.time()
    _ghi(db, i, {})
    if not db.execute('UPDATE dv_web SET chay=? WHERE bai_id=? AND chay<?', (nay + GIU, i, nay)).rowcount:
        raise Loi('Bài đang được gửi lên website. Chờ ít giây rồi tải lại để xem', 409)
    db.commit()


def _chay(x, i, lam, tra=None):
    """Chạy lam() lúc đã nhả khóa ghi. Hỏng kiểu nào cũng trả lượt và ghi lại lý do trước khi báo lỗi. tra: các ô trả về như cũ khi chắc chắn website chưa làm; None là lượt chỉ đọc, hỏng thì bài vẫn như cũ."""
    loi, chi_hoi = dict(loi=DUNG, cho=time.time() + NGHI), tra is None
    try:
        with core.ngoai_khoa():
            kq = lam()
        loi = None
        return kq
    except W.ChuaRo as e:
        cau = f'{e}. Chưa rõ website đã nhận chưa. Chờ một phút rồi bấm Kiểm lại. CRM tìm đúng bài cũ, không tạo bài hai'
        loi = dict(loi=cau, cho=time.time() + NGHI)
        raise Loi(cau, 409) from None
    except Loi as e:
        loi = None if chi_hoi else dict(loi=e.msg) | tra
        raise
    finally:
        _ghi(x.db, i, dict(chay=0) | (dict(luc=bay_gio()) if loi or not chi_hoi else {}) | (loi or {}))
        x.db.commit()


def _xong(x, d, b, p, tt, nhac, them):
    """Ghi trạng thái thật. Bài đã hiện trên website thì chuyển sang Đã đăng qua đúng cửa dv_bai.buoc."""
    db, link = x.db, G.link_sach(d, p.get('link')) if p else ''
    _ghi(db, b['id'], dict(tt=tt, link=link, trang=d['dia_chi'], wp_id=p['id'] if p else None, hen=(p.get('date_gmt') or '') if tt == 'hen' else '') | them)
    if tt == 'dang' and b['tt'] == bai.LICH:
        try:
            bai.buoc(x, dict(id=b['id'], viec='dang', link=link, dang_ngay=min(ngay_vn(p.get('date_gmt')), hom_nay()), nd='Đăng từ CRM lên website'))
        except Loi as e:  # bài đã lên thật, không được mất dấu chỉ vì bước sau vướng
            nhac.append(f'Website đã có bài nhưng chưa ghi Đã đăng ở CRM: {e.msg}')
    _ghi(db, b['id'], dict(nhac='. '.join(nhac)))
    return dict(tt=tt, link=link, nhac='. '.join(nhac))


def ngay_vn(gmt):
    try:
        return dt.datetime.fromisoformat(gmt).replace(tzinfo=dt.timezone.utc).astimezone(VN).date().isoformat()
    except (ValueError, TypeError):
        return hom_nay()


def dua(x, b):
    """{id, viec, ma_gui, van_gui?} -> {tt, link, nhac}."""
    viec, db = M.doc_chon(b.get('viec'), VIEC, 'Việc'), x.db
    d, (h, w) = can_noi(db), lay(x, b.get('id'))
    if noi_cu(w, d['dia_chi']):
        raise Loi(TRUOC_DAY, 409)
    if viec not in nut(h, w, x.user, d['dia_chi']):
        raise Loi('Chỉ bài đã duyệt mới đưa lên website được' if h['tt'] < bai.LICH else f'Bài đang ở trạng thái không {VIEC[viec][1][0].lower() + VIEC[viec][1][1:]} được, hoặc bạn không có quyền', 409 if h['tt'] < bai.LICH or x.co('hm_giao') else 403)
    hen = gio_hen(h) if viec == 'hen' else ''
    if viec != 'go':
        if not w['dau_duyet']:
            raise Loi('Bài này duyệt khi chưa có phần website. Mở lại, xem phần website rồi gửi duyệt lại', 409)
        if w['dau_duyet'] != dau(h, w):
            raise Loi('Nội dung đã đổi sau khi duyệt nên không đưa lên được. Mở lại rồi gửi duyệt lại', 409)
        if thieu := [c for c in cham(db, h, w, d['dia_chi'])['ds'] if c['muc'] == 'chan' and not c['dat']]:
            raise Loi('Chưa đưa lên được. ' + '. '.join(f"{c['ten']}: chưa đạt. {c['cach']}" for c in thieu), 409)
        if viec == 'hen' and hen < (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=2)).strftime('%Y-%m-%dT%H:%M:%S'):
            raise Loi('Giờ hẹn đã qua, hoặc còn quá sát. Đổi ngày giờ, hoặc bấm Đăng ngay' if hen else 'Chọn ngày và giờ đăng trước khi hẹn', 409)
    if w['cho'] > time.time():
        raise Loi(f"Lượt trước chưa rõ kết quả. Chờ {int(w['cho'] - time.time()) + 1} giây nữa rồi bấm lại", 409)
    _nhan(db, h['id'])
    w = o_web(db, h['id'])
    cu = {k: w[k] for k in ('y_dinh', 'cm_gui')}  # lượt trước còn dở thì lượt này hỏng cũng chưa làm rõ được gì: giữ ý định cũ
    gui_cm = viec != 'go' and bool(w['chuyen_muc'])
    _ghi(db, h['id'], dict(y_dinh=f"{viec} {d['dia_chi']}") | ({'cm_gui': json.dumps(w['chuyen_muc'])} if gui_cm else {}))
    db.commit()  # xuống đĩa trước khi gọi mạng: máy tắt giữa chừng vẫn còn dấu

    def luu_ma(ma, cm, dau_w):
        with core.LOCK:
            c = core.db()
            _ghi(c, h['id'], dict(wp_id=ma, trang=d['dia_chi'], tt=w['tt'] if w['wp_id'] else 'nhap', cm_goc=json.dumps(cm), dau_web=dau_w))
            c.commit()
    p, nhac = _chay(x, h['id'], lambda: G.gui(d, h, w, viec, hen, luu_ma, b.get('van_gui') is True), dict(y_dinh=cu['y_dinh'], cm_gui=json.dumps(cu['cm_gui'])))
    tt, them = G.trang_thai(p) if p else 'go', dict(loi='', cho=0, y_dinh='')
    if viec == 'go':
        tt = 'go' if tt == 'nhap' else tt
        if p and G.sua_tay(p, h, w):  # gỡ cũng xóa ý định, nên phải nhớ là bài có chỗ sửa tay
            them['dau_web'] = w['dau_web'] or G.KHAC
    else:
        them['dau_web'] = G.dau_tho(p)
        if not gui_cm and w['cm_goc']:  # đã trả bài về chuyên mục mặc định
            them['cm_gui'] = '[]'
    if tt != viec:
        them['loi'] = 'Website chưa làm đúng như yêu cầu. Xem lại quyền của tài khoản WordPress, hoặc đồng hồ của website'
    kq = _xong(x, d, h, p, tt, nhac, them)
    M.nk(db, 'bai', h['id'], x.user['id'], VIEC[viec][1], them['loi'] or kq['nhac'])
    nhat_ky(db, x.user['id'], VIEC[viec][1], h['ten'])
    return kq


def doc_lai(x, b):
    """{id} -> {tt, link, nhac}: hỏi website trạng thái thật, ví dụ bài hẹn giờ đã lên chưa, lệnh mất câu trả lời đã tới chưa."""
    db = x.db
    d, (h, w) = can_noi(db), lay(x, b.get('id'))
    if noi_cu(w, d['dia_chi']):
        raise Loi(TRUOC_DAY, 409)
    if not w['ma']:
        raise Loi('Bài này chưa đưa lên website', 409)
    _nhan(db, h['id'])
    w = o_web(db, h['id'])
    p, seo = _chay(x, h['id'], lambda: G.xem_lai(d, h, w))
    y = w['y_dinh'].split(' ')[0]
    if y and w['cho'] > time.time() and not (p and G.khop(p, w, y, gio_hen(h))):  # lệnh cũ có thể vẫn đang chạy bên website
        _ghi(db, h['id'], dict(nhac='Website chưa thấy thay đổi. Chờ một phút rồi bấm Kiểm lại lần nữa'))
        return dict(tt=w['tt'], link=w['link'], nhac='Website chưa thấy thay đổi. Chờ một phút rồi bấm Kiểm lại lần nữa')
    xong = dict(loi='', cho=0, y_dinh='')
    if not p:
        return _xong(x, d, h, None, 'go' if w['wp_id'] else '', ['Bài không còn trên website' if w['wp_id'] else 'Website chưa có bài này'], xong | dict(dau_web=''))
    tt, nhac = G.trang_thai(p), [seo] if seo else []
    if y and G.sua_tay(p, h, w):
        xong['dau_web'] = w['dau_web'] = w['dau_web'] or G.KHAC
    elif y and y != 'go' and G.dung_ban(p, w):  # bản trên website là do lượt dở vừa rồi đưa lên
        xong['dau_web'] = w['dau_web'] = G.dau_tho(p)
    if h['tt'] >= bai.LICH and w['dau_duyet'] and not G.dung_ban(p, w):
        nhac.append('Website đang giữ bản khác bản đã duyệt. Bấm đưa lên lại để cập nhật')
    elif w['dau_web'] and G.dau_tho(p) not in ('', w['dau_web']):
        nhac.append('Bài đã bị sửa tay trong WordPress, khác bản đã duyệt')
    if tt == 'hen' and (p.get('date_gmt') or '9') < dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S'):
        nhac.append('Đã qua giờ hẹn mà WordPress chưa tự đăng. Chờ vài phút, vẫn vậy thì bấm Đăng ngay')
    return _xong(x, d, h, p, 'go' if tt == 'nhap' and 'go' in (w['tt'], y) else tt, nhac, xong)
