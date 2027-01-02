"""Điều máy nhớ giữa hai lượt kiểm của màn Số liệu: đọc bảng rieng cho đủ khóa, từng chỗ lệch thấy từ lúc nào, đã qua thời gian chờ chưa. Không hỏi dự án, không ghi."""
import datetime as dt
import json

from . import nen
from .gom import _cong
from .nen import bay_gio

GAN, XA = 44, 400  # ngày: lượt lấy số vài phút một lần lùi bấy nhiêu (gom.lay); cũ hơn XA thì không kiểm lại được
CHO_DB = 30  # phút: lệch phải còn nguyên chừng này, qua hai lượt, mới tính là sai
HAN_CHO = 36  # giờ: chờ lượt lấy trọn lâu nhất chừng này. Quá thì lượt đó là quá hạn, chỗ lệch ngày cũ tính là sai
GOC, TRON, KHOA_KQ, KHOA_VIEC = 'khop_gom', 'khop_tron', 'kiem_so_kq', 'kiem_so_viec'
TRON_HAN, QUA_XA = 'lượt lấy trọn số đang quá hạn', f'ngày lệch đã quá {XA} ngày, không kiểm lại được'


def doc(khoa):
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (khoa,)).fetchone()
    return json.loads(r[0]) if r else {}


def _bang_chu(v):
    return v if isinstance(v, dict) else {}


def doc_kq():
    """Kết quả lượt trước của mọi phép. Dòng bản cũ ghi thiếu khóa thì điền giá trị trống."""
    ra = {}
    for ma, r in _bang_chu(doc(KHOA_KQ)).items():
        if isinstance(r, dict):
            r = {'tt': 'hong', 'luc': '', 'loi': '', 'loi_da': {}, 'bang': {}, 'ds': [], 'du': 0, 'du_da': {}, 'o': {}} | r
            ra[ma] = r | {'o': {k: v for k, v in _bang_chu(r['o']).items() if isinstance(v, list) and len(v) == 4}}
    return ra


def doc_viec():
    """Trạng thái việc tự tạo (kiem_so_viec.py). Dòng bản cũ ghi thiếu thì điền đủ; việc không nhớ ngày nào lệch thì đánh dấu thieu, không bao giờ tự coi là đã khớp."""
    st = {'viec': {}, 'thay': {}, 'loai': {}, 'loai_da': {}, 'tao': {}, 'con': []} | _bang_chu(doc(KHOA_VIEC))
    viec = {}
    for k, v in _bang_chu(st['viec']).items():
        if isinstance(v, dict) and v.get('khoa') and k.count(':') == 2:
            thieu = {'thieu': True} if k.startswith('tt:') and not isinstance(v.get('cho'), list) else {}
            viec[k] = {'luc': '', 'khop': '', 'kiem': 'lech', 'ly': '', 'phep': [], 'cho': [], 'chi': {}, 'so': 0} | v | ({'cho': []} if thieu else {}) | thieu
    thay = {k: [v['luc'], v['luc']] if isinstance(v, dict) and v.get('luc') else v for k, v in _bang_chu(st['thay']).items()}
    return st | {'viec': viec, 'thay': {k: v for k, v in thay.items() if isinstance(v, list) and len(v) == 2 and all(v)}, **{k: _bang_chu(st[k]) for k in ('loai', 'loai_da', 'tao')}, 'con': [c for c in st['con'] or [] if isinstance(c, dict) and {'goc', 'da', 'dong', 'ly'} <= set(c)]}


def treo(ma):
    """{mã dự án: {ngày}} phải so lại của phép này: lượt trước còn lệch hoặc chưa so được, hoặc đang nằm trong việc chưa khớp."""
    ra = {}
    for da, ngay, *_ in doc_kq().get(ma, {}).get('o', {}).values():
        ra.setdefault(da, set()).add(ngay)
    for k, v in doc_viec()['viec'].items():
        for m, ngay in v['cho']:
            if m == ma:
                ra.setdefault(k.split(':', 2)[2], set()).add(ngay)
    return {da: {n for n in ds if n} for da, ds in ra.items()}


def _qua(luc, phut):
    """Đã quá chừng này phút kể từ luc. Chưa có lần nào cũng là quá."""
    return luc < (dt.datetime.fromisoformat(bay_gio()) - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def tron_han(toan):
    """Lượt lấy trọn gần nhất đã quá hạn: hỏng nhiều đêm, chạy mãi chưa xong, hay chưa chạy lần nào."""
    return _qua(toan, HAN_CHO * 60)


def phut(a, b):
    """Số phút từ a tới b."""
    return (dt.datetime.fromisoformat(b) - dt.datetime.fromisoformat(a)).total_seconds() / 60


def theo_doi(cu, ds, bang, luc):
    """{khóa dòng: [mã dự án, ngày, thấy lần đầu, mức]} của một phép so giữa các nơi. Mức 2: lệch chắc. 1: đang chờ đồng bộ. 0: lượt trước lệch mà lượt này chưa so lại được, giữ lại để lượt sau so đúng ngày đó."""
    o = {}
    for r in ds:
        ngay, c = '' if 'luc' in r else r['ngay'], cu.get(r['khoa'])
        lan = c[2] if c else luc
        cho = phut(lan, luc)
        # moi: dự án mới, chưa lấy trọn lần nào thì cho đủ HAN_CHO kể từ lúc thấy. Ngày cũ: phải qua một lượt lấy trọn bắt đầu sau lúc thấy lệch. Lượt đó quá hạn thì không chờ nữa
        chac = c and c[3] == 2 or cho >= (HAN_CHO * 60 if r.get('moi') else CHO_DB) and ('toan' not in r or r['toan'] > lan or cho >= HAN_CHO * 60 or tron_han(r['toan']))
        o[r['khoa']] = [r['da'], ngay, lan, 2 if chac else 1]
    nay, xa = {(v[0], v[1]) for v in o.values()}, _cong(luc[:10], -XA)  # quá XA ngày thì thôi nhớ ở đây; việc đang mở vẫn giữ ngày đó và ghi không kiểm lại được
    return o | {k: [da, ngay, lan, 0] for k, (da, ngay, lan, _) in cu.items() if k not in o and (da, ngay) not in nay and ngay not in bang.get(da, ()) and not '' < ngay < xa}
