"""Danh sách phiên Claude mà CRM đã mở, giữ ở một dòng của bảng rieng nên CRM mở lại vẫn còn.
Giữ riêng vì rút việc, sửa chữ hay xóa việc thì yc_muc không còn link phiên, nhưng phiên kia vẫn chạy. Ai đang giữ chỗ và lúc nào dọn: yc_phien_song.py."""
import json

from . import nen

KHOA = 'yc_phien_mo'
HAN = 2  # giờ: phiên không báo nhịp, không đẩy mã quá bấy nhiêu thì thôi chờ, báo chuông một lần


def doc():
    """[{phien, gui, viec:[{id, hoi, uu}]}]"""
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (KHOA,)).fetchone()
    return json.loads(r[0]) if r else []


def bo_chu(ids):
    """Gọi trong ghi(), lúc việc bị xóa: bỏ câu, chỉ giữ số việc để phiên vẫn giữ chỗ."""
    ds = doc()
    if any(v['id'] in ids and v['hoi'] for p in ds for v in p['viec']):
        luu([p | {'viec': [v | {'hoi': ''} if v['id'] in ids else v for v in p['viec']]} for p in ds])


def luu(ds):
    nen.db().execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, json.dumps(ds, ensure_ascii=False)))


def them(phien, gui, ds):
    """Gọi trong ghi(), lúc phiên vừa mở. ds: các việc đã giao, giữ câu lúc giao vì phiên làm theo câu đó."""
    luu([*doc(), {'phien': phien, 'gui': gui, 'viec': [{k: r[k] for k in ('id', 'hoi', 'uu')} for r in ds]}])


def nha(phien_ids):
    """Gọi trong ghi(), lúc việc về hàng vì phiên không đọc. phien_ids: {(link phiên, số việc)}. Phiên không còn việc nào thì bỏ khỏi danh sách, thôi giữ chỗ."""
    ds = [p | {'viec': [v for v in p['viec'] if (p['phien'], v['id']) not in phien_ids]} for p in doc()]
    luu([p for p in ds if p['viec']])
