"""Tin tức, phần báo do Chủ hệ thống thêm ở màn Cài đặt: lưu, kiểm địa chỉ, bật tắt, lấy thử. Báo có sẵn ở tin_nguon.BAO chỉ tắt được, không sửa.
Tải địa chỉ nhập tay luôn qua tai_ngoai. Phần gọi từ giao diện ở api_tin_bao.py."""
import json
import re
import secrets
import threading
from urllib.parse import urljoin

from . import doc_html, nen, tin_doc, tin_nguon
from .nen import Loi, bay_gio, chuoi, ghi, lui_ngay

TOI_DA, KENH = 30, 8  # báo thêm; link RSS của một báo
KHOA_TAT = 'tin_bao_tat'  # mã các báo có sẵn đang tắt, trong bảng rieng
SCHEMA = """
CREATE TABLE IF NOT EXISTS tin_bao(
  ma TEXT PRIMARY KEY, ten TEXT NOT NULL, may TEXT NOT NULL, kenh TEXT NOT NULL, bat INTEGER NOT NULL DEFAULT 1, boi INTEGER, luc TEXT NOT NULL) WITHOUT ROWID;
"""  # kenh: JSON [[mã chủ đề, link RSS]]
_nho, _khoa = None, threading.Lock()


def tat_ca():
    """{mã: {ten, may, anh, kenh, bat, them}}, báo có sẵn trước, báo thêm sau. anh=None: ảnh ở máy công cộng nào cũng được. Giữ trong bộ nhớ, đổi thì đọc lại."""
    global _nho
    if (b := _nho) is not None:
        return b
    with _khoa:  # đọc xong mới cho xóa, để không giữ lại bản cũ khi có người vừa sửa
        d = nen.db()
        r = d.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA_TAT,)).fetchone()
        tat = set(json.loads(r[0])) if r else set()
        kq = {k: b | {'bat': k not in tat, 'them': False} for k, b in tin_nguon.BAO.items()}
        for r in d.execute('SELECT ma,ten,may,kenh,bat FROM tin_bao ORDER BY luc,ma'):
            kenh = {}
            for cd, link in json.loads(r['kenh']):
                kenh.setdefault(cd, []).append(link)
            kq[r['ma']] = {'ten': r['ten'], 'may': r['may'], 'anh': None, 'kenh': kenh, 'bat': bool(r['bat']), 'them': True}
        _nho = kq
    return kq


def dung():
    return {k: b for k, b in tat_ca().items() if b['bat']}


def _quen():
    global _nho
    with _khoa:
        _nho = None


# ---------- Kiểm dữ liệu nhập ----------
def doc_may(v):
    """Tên miền từ ô nhập. Dán cả địa chỉ trang chủ cũng nhận."""
    s = re.sub(r'^https?://', '', chuoi(v, 300).lower()) if isinstance(v, str) else ''
    may = re.split(r'[/?#]', s, maxsplit=1)[0].removeprefix('www.')
    if ':' in may or not tin_nguon.hop_le(f'https://{may}/'):
        raise Loi('Tên miền chưa đúng. Ví dụ: tenbao.vn')
    return may


def doc_link(v, may):
    s = chuoi(v, 1000) if isinstance(v, str) else ''
    if not s:
        raise Loi('Nhập link RSS')
    if s.lower().startswith('http://'):
        raise Loi('Chỉ nhận link bắt đầu bằng https://')
    s = f'https://{may}{s}' if s.startswith('/') else s if re.match(r'[a-z][a-z0-9+.-]*:', s, re.I) else 'https://' + s
    if not tin_nguon.hop_le(s):
        raise Loi('Link RSS chưa đúng. Ví dụ: https://tenbao.vn/rss/kinh-te.rss')
    if not tin_nguon.hop_le(s, (may,)):
        raise Loi(f'Link RSS phải thuộc tên miền {may}')
    return s


def doc(b):
    """{ten, may, kenh: [[chủ đề, link]]} đã kiểm, từ {ten, may, kenh: [{chu_de, link}]}."""
    ten, may, ds, kenh = ' '.join(chuoi(b.get('ten'), 41).split()) if isinstance(b.get('ten'), str) else '', doc_may(b.get('may')), b.get('kenh'), []
    if not 2 <= len(ten) <= 40:
        raise Loi('Tên báo dài từ 2 đến 40 ký tự')
    if not isinstance(ds, list) or not 0 < len(ds) <= KENH or not all(isinstance(k, dict) for k in ds):
        raise Loi(f'Mỗi báo có từ 1 đến {KENH} link RSS')
    for k in ds:
        if not isinstance(k.get('chu_de'), str) or k['chu_de'] not in tin_nguon.CHU_DE:
            raise Loi('Chọn chủ đề cho từng link RSS')
        link = doc_link(k.get('link'), may)
        if any(link == i[1] for i in kenh):
            raise Loi('Có hai dòng cùng một link RSS')
        kenh.append([k['chu_de'], link])
    return {'ten': ten, 'may': may, 'kenh': kenh}


# ---------- Ghi ----------
def _cua_minh(ma):
    b = tat_ca().get(ma) if isinstance(ma, str) else None
    if not b:
        raise Loi('Không thấy báo này, tải lại trang', 404)
    if not b['them']:
        raise Loi('Báo có sẵn chỉ tắt được, không sửa hay bỏ')
    return b


def luu(uid, ma, b):
    """Thêm (ma trống) hoặc sửa. Sửa thì tin cũ của báo bị xóa để lấy lại theo link, chủ đề mới. Trả mã."""
    moi = doc(b)
    if ma:
        _cua_minh(ma)
    if any(k != ma and i['ten'].lower() == moi['ten'].lower() for k, i in tat_ca().items()):
        raise Loi('Đã có báo mang tên này')
    if not ma and sum(i['them'] for i in tat_ca().values()) >= TOI_DA:
        raise Loi(f'Thêm được nhiều nhất {TOI_DA} báo. Bỏ bớt báo không dùng')
    kenh = json.dumps(moi['kenh'], ensure_ascii=False)
    with ghi() as d:
        if ma:
            d.execute('UPDATE tin_bao SET ten=?,may=?,kenh=? WHERE ma=?', (moi['ten'], moi['may'], kenh, ma))
            d.execute('DELETE FROM tin_tuc WHERE bao=?', (ma,))
        else:
            ma = 'b' + secrets.token_hex(5)
            d.execute('INSERT INTO tin_bao(ma,ten,may,kenh,bat,boi,luc) VALUES(?,?,?,?,1,?,?)', (ma, moi['ten'], moi['may'], kenh, uid, bay_gio()))
    _quen()
    return ma


def dat_bat(ma, bat):
    b = tat_ca().get(ma) if isinstance(ma, str) else None
    if not b or not isinstance(bat, bool):
        raise Loi('Không thấy báo này, tải lại trang', 404)
    if not bat and not set(dung()) - {ma}:
        raise Loi('Giữ ít nhất một báo đang bật. Muốn thôi hẳn thì tắt Tin tức ngoài giờ')
    if b['them']:
        nen.db().execute('UPDATE tin_bao SET bat=? WHERE ma=?', (int(bat), ma))
    else:
        tat = {k for k, i in tat_ca().items() if not i['them'] and not i['bat']} - {ma} | (set() if bat else {ma})
        nen.db().execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA_TAT, json.dumps(sorted(tat))))
    _quen()
    return b['ten']


def bo(ma):
    ten = _cua_minh(ma)['ten']
    if not set(dung()) - {ma}:
        raise Loi('Giữ ít nhất một báo đang bật. Muốn thôi hẳn thì tắt Tin tức ngoài giờ')
    with ghi() as d:
        d.execute('DELETE FROM tin_bao WHERE ma=?', (ma,))
        d.execute('DELETE FROM tin_tuc WHERE bao=?', (ma,))
    _quen()
    return ten


# ---------- Lấy thử ----------
def thu(may, link, tu_loc, tu_ngay):
    """Lấy thử một link, không lưu gì: {so, loc, ds: [{tieu, luc, bo}], vi, goi_y: [{ten, link}]}. vi: lý do chưa dùng được, trống là tốt. goi_y: link RSS tìm thấy khi người nhập dán link trang thường."""
    may = doc_may(may)
    link = doc_link(link, may)
    kq = {'so': 0, 'loc': 0, 'ds': [], 'vi': '', 'goi_y': [], 'link': link}
    try:
        d, cuoi, kieu = tin_nguon.lay(link, (may,), tin_nguon.RSS_NANG)
        if doc_html.la_trang(d, kieu) and b'<rss' not in d[:2000] and b'<feed' not in d[:2000]:
            goi_y = _tim_rss(d, cuoi, kieu, may)
            return kq | {'vi': 'Đây là link trang web, không phải link RSS. ' + ('Chọn một link RSS tìm thấy trên trang:' if goi_y else 'Tìm mục RSS ở cuối trang báo rồi chép link ở đó'), 'goi_y': goi_y}
        ds = tin_doc.doc_rss(d)
    except tin_nguon.Hong as e:
        return kq | {'vi': str(e)}
    except tin_doc.XmlLa:
        return kq | {'vi': 'Lấy được nhưng không phải RSS, hoặc tệp bị hỏng'}
    loc, moi = tin_doc.may_loc(tu_loc), max((t['luc'] for t in ds), default='')
    ds = [{'tieu': t['tieu'], 'luc': t['luc'], 'bo': loc(f"{t['tieu']} . {t['tom']}")} for t in sorted(ds, key=lambda t: t['luc'], reverse=True)]
    vi = 'Link đúng nhưng chưa có tin nào đọc được' if not ds else 'Đọc được nhưng tin mới nhất đã cũ nên sẽ không hiện' if moi < lui_ngay(tu_ngay) else ''
    return kq | {'so': len(ds), 'loc': sum(bool(t['bo']) for t in ds), 'ds': ds[:5], 'vi': vi}


def _tim_rss(d, cuoi, kieu, may):
    """Link RSS trang tự khai trong thẻ link, thêm các link chữ kết thúc bằng .rss hoặc /feed."""
    kq, chu = [], doc_html.giai_ma(d, kieu)
    ds = [t for t in doc_html.the(chu, 'link') if re.search(r'rss|atom', t.get('type', ''), re.I)] + [t for t in doc_html.the(chu, 'a') if re.search(r'(\.rss|/feed/?)$', t.get('href', ''))]
    for t in ds:
        try:
            link = re.sub(r'^http:', 'https:', urljoin(cuoi, t.get('href', '').strip()))
        except ValueError:
            continue
        if tin_nguon.hop_le(link, (may,)) and all(link != i['link'] for i in kq):
            kq.append({'ten': doc_html.sach(t.get('title', ''), 60), 'link': link})
    return kq[:8]
