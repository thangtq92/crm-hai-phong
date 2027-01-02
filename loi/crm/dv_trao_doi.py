"""Trao đổi trong một hạng mục: chọn người nhận khi báo vướng, và trả lời ngay dưới một dòng trao đổi. Gọi từ dv_quan_ly.vuong, api_dich_vu.loi, dv_noi_bo.tin.

Người được nhờ gỡ nằm ở dv_ph loại 'v', nên cũng thấy hạng mục đó. Gỡ xong hoặc báo vướng lần mới thì thay cả danh sách.
Trả lời gắn vào dòng gốc: trả lời một câu trả lời thì vẫn về dòng gốc đó, để màn chỉ có một cấp thụt."""
from . import bao_tin, dv_mkt as M
from .core import Loi, chen, doc_int, one, rows

NHO = 10  # số người tối đa nhờ gỡ một lần
MOT_LUOT = 500  # số dòng lịch sử đọc mỗi lần Trung tâm hỏi; còn nữa thì phút sau đọc tiếp

MAN = ('dashboard', 'ke-hoach', 'cho-duyet')  # có một trong các màn này thì mở được hạng mục
GHI_CHU = 'Ghi chú nội bộ'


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


def moi(db, moc, ng):
    """Trao đổi mới kể từ mốc → (mốc sau, [su_kien]). Câu trả lời báo người viết dòng gốc; ghi chú nội bộ mới báo mọi người làm hạng mục. Mỗi người mỗi hạng mục một tin (gop: khóa gộp theo mã hạng mục, vì nhiều việc tên giống nhau ở đầu), không kèm lời nhắn.
    Không báo chính người viết, người đã khóa, người không mở được hạng mục đó (cùng luật với dich_vu.loc). Chưa có mốc, hoặc kho vừa khôi phục bản cũ, thì chỉ trả mốc.
    Loại tin là dv_cung: loại Trung tâm chưa khai thì bị bỏ qua."""
    cuoi = db.execute('SELECT COALESCE(MAX(id),0) FROM dv_buoc').fetchone()[0]
    if type(moc) is not int or moc > cuoi:
        return cuoi, []
    ds = rows(db.execute("""SELECT b.id,b.hm_id,b.user_id,b.tra_id,b.viec,g.user_id goc,h.ten,h.bo,h.lam_id,h.duyet_id,h.duyet2_id,h.duyet3_id,h.boi FROM dv_buoc b JOIN dv_hm h ON h.id=b.hm_id LEFT JOIN dv_buoc g ON g.id=b.tra_id
        WHERE b.id>? AND b.id<=? ORDER BY b.id LIMIT ?""", (moc, cuoi, MOT_LUOT)))
    cuoi = ds[-1]['id'] if len(ds) == MOT_LUOT else cuoi
    ds = [r for r in ds if not r['bo'] and (r['tra_id'] or r['viec'] == GHI_CHU)]
    if not ds:
        return cuoi, []
    lam, thay, dem, hm = {}, {}, {}, sorted({r['hm_id'] for r in ds})
    for i, loai, u in db.execute(f"SELECT hm_id,loai,ai FROM dv_ph WHERE loai<>'dt' AND hm_id IN({','.join('?' * len(hm))})", hm):
        thay.setdefault(i, set()).add(u)
        if loai == 'cl':
            lam.setdefault(i, set()).add(u)
    het, vao = set(ng.co('xem_het')), {u for k in MAN for u in ng.co(k)}
    for r in ds:
        i = r['hm_id']
        duoc = (het | thay.get(i, set()) | {r[k] for k in ('lam_id', 'duyet_id', 'duyet2_id', 'duyet3_id', 'boi')}) & vao
        for u in (({r['goc']} if r['tra_id'] else lam.get(i, set()) | {r['lam_id']}) & duoc) - {r['user_id']}:
            dem[u, i] = (dem.get((u, i), (0,))[0] + 1, r['ten'])
    return cuoi, [dict(loai='dv_cung', ai=[u], n=n, nhieu=f'{{n}} trao đổi mới: {ten}', gop=f'trao-doi-{i}', nd='', duong=f'#ke-hoach?hm={i}', nut='Xem') for (u, i), (n, ten) in dem.items()]
