"""Người duyệt hoặc khách bấm ở hạng mục do nhân sự AI làm: trả lại thì AI sửa tiếp, duyệt xong thì mở phần người thật làm nốt. Luật chính ở dv_ai.py."""
import json

from . import dich_vu as V, dv_ai as A, dv_ai_de as E, dv_ai_doi as D
from .core import bay_gio, chen, hom_nay, rows


def _tra(db, h, uid, nd):
    """Người duyệt, khách trả lại hoặc mở lại: người làm gần nhất làm tiếp theo góp ý, được giao tiếp cho đồng đội từ đầu. Góp ý đủ chữ nằm ở dv_hm.tra, dv_ai._mo đọc ở đó."""
    if not h['ai']:
        return
    uid = uid or db.execute('SELECT boi FROM dv_ai WHERE hm_id=? ORDER BY id DESC LIMIT 1', (h['id'],)).fetchone()[0]  # khách bấm ở cổng: tính cho người đã giao
    lam = [r[0] for r in db.execute("SELECT ai FROM dv_ai WHERE hm_id=? AND tt='xong' ORDER BY id DESC LIMIT 20", (h['id'],))]
    ai = next((m for m in lam if m not in D.SOAT and not D.DOI[m]['truong']), h['ai'])
    A._them(db, h['id'], ai, E.SUA, '', uid, A._dot(db, h['id']) + 1)
    V._ghi(db, h['id'], dict(ai=ai, lam_ngoai=D.ten(ai)))
    A.chay(db)


V.SAU_TRA.append(_tra)


def _duyet(db, h):
    """Hạng mục được duyệt xong: các bài thành Đạt ở Trợ lý để đem dùng, việc cần người thật mở thành hạng mục riêng."""
    if not h['ai']:
        return
    dot, luc = A._dot(db, h['id']), bay_gio()
    ds = rows(db.execute("SELECT luot_id,boi FROM dv_ai WHERE hm_id=? AND dot=? AND tt='xong' ORDER BY id", (h['id'], dot)))
    db.execute("UPDATE dv_tc_luot SET tt='dat',xong=?,updated=? WHERE tt='nop' AND id IN(SELECT value FROM json_each(?))", (luc, luc, json.dumps([v['luot_id'] for v in ds])))
    cu = {r[0] for r in db.execute('SELECT m.ten FROM dv_muc m JOIN dv_hm k ON k.id=m.hm_id WHERE k.truoc_id=? AND k.nhom=? AND k.bo=0', (h['id'], A.NHOM_NGUOI))}
    if ds and (can := [c for c in A._can(db, h['id']) if c not in cu]):  # mở lại rồi duyệt lần nữa: chỉ thêm việc mới
        boi = ds[-1]['boi'] if db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (ds[-1]['boi'],)).fetchone() else None
        i = V._ghi(db, None, dict(ten=f"Người làm nốt: {h['ten']}"[:160], gd_id=h['gd_id'], nhom=A.NHOM_NGUOI, mo_ta='Đội AI đã soạn xong phần của mình, kết quả ở hạng mục đứng trước. Còn lại là việc chỉ người thật làm được.', xong_khi='Đã tích hết các việc bên dưới', lam_id=boi, tu=hom_nay(), han=h['han'] if h['han'] > hom_nay() else '', khach_duyet=0, truoc_id=h['id'], boi=boi))
        for c in can:
            chen(db, 'dv_muc', dict(hm_id=i, ten=c))
        V.ghi_buoc(db, i, None, 'Tạo hạng mục', 'Tự tạo khi duyệt kết quả của đội AI')


V.SAU_XONG.append(_duyet)
