"""Trao đổi trong một hạng mục: chọn người nhận khi báo vướng, và trả lời ngay dưới một dòng trao đổi. Gọi từ dv_quan_ly.vuong, api_dich_vu.loi, dv_noi_bo.tin.

Người được nhờ gỡ nằm ở dv_ph loại 'v', nên cũng thấy hạng mục đó. Gỡ xong hoặc báo vướng lần mới thì thay cả danh sách.
Trả lời gắn vào dòng gốc: trả lời một câu trả lời thì vẫn về dòng gốc đó, để màn chỉ có một cấp thụt."""
from . import bao_tin, dv_mkt as M
from .core import Loi, chen, doc_int, one

NHO = 10  # số người tối đa nhờ gỡ một lần


def doc_nguoi(db, v):
    """Danh sách mã người gửi lên → các mã đang hoạt động."""
    if v in (None, ''):
        return []
    if not isinstance(v, list) or len(v) > NHO:
        raise Loi(f'Chọn tối đa {NHO} người')
    return [i for i in dict.fromkeys(M.doc_nguoi(db, i, 'Người được báo') for i in v) if i]


def nho(db, hm, ds):
    db.execute("DELETE FROM dv_ph WHERE hm_id=? AND loai='v'", (hm,))
    for i in ds:
        chen(db, 'dv_ph', dict(hm_id=hm, loai='v', ai=i))


def dang_nho(db, hm):
    return [r[0] for r in db.execute("SELECT ai FROM dv_ph WHERE hm_id=? AND loai='v' ORDER BY ai", (hm,))]


def goc(db, hm, v):
    """Mã dòng trao đổi được trả lời → dòng gốc {id, chung} của chính hạng mục này, hoặc None."""
    if v in (None, ''):
        return None
    r = one(db.execute('SELECT id,tra_id,chung FROM dv_buoc WHERE id=? AND hm_id=?', (doc_int(v, 'Dòng trao đổi'), hm)))
    if not r:
        raise Loi('Không có dòng trao đổi này trong hạng mục', 404)
    return one(db.execute('SELECT id,chung FROM dv_buoc WHERE id=?', (r['tra_id'],))) if r['tra_id'] else r


def tin(db, ng):
    """Chuông cho người được nhờ gỡ. Người lập kế hoạch đã có tin chung nên không báo hai lần."""
    cua, ql = {}, set(ng.co('hm_giao'))
    for i, u in db.execute("SELECT h.id,p.ai FROM dv_ph p JOIN dv_hm h ON h.id=p.hm_id WHERE p.loai='v' AND h.bo=0 AND h.tt=0 AND h.vuong<>'' ORDER BY h.id"):
        if u in ng.q and u not in ql:
            cua.setdefault(u, []).append(i)
    for u, ids in cua.items():
        yield bao_tin.mo('dv_vuong', 'dv_vuong', [u], ids, f'{len(ids)} hạng mục đang vướng, nhờ bạn gỡ', 'Mở hạng mục để xem đang vướng gì.', f'#ke-hoach?hm={ids[0]}' if len(ids) == 1 else '#ke-hoach?tt=vuong', 'Xem', 4 * 60)
