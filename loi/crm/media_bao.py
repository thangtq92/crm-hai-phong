"""Phòng Media, tin ra chuông: việc đang chờ người duyệt, và video bị trả lại cho người giữ. bao_tin.py (bán lẻ) và dv_noi_bo.py (dịch vụ) gọi mỗi phút, chỉ đọc."""
from . import media as M
from .core import rows

NGHI = 30  # phút, cùng một người không bị báo dày hơn


def nhan(ng):
    """Ai có thể nhận loại nào, để màn Cài đặt thông báo chỉ bày loại có ích với họ."""
    return {'media_duyet': ng.co(M.MAN, M.DUYET), 'media_tra': ng.co(M.MAN, M.GHI)}


def tin(db, ng, mo):
    """mo: hàm dựng một dòng tin của bao_tin.py."""
    cho = rows(db.execute("""SELECT 'k'||k.id ma,b.boi,'kịch bản' ten FROM md_kb k JOIN md_bai b ON b.id=k.bai_id WHERE b.bo=0 AND b.mau=0 AND b.buoc=? AND k.tt=1
        UNION ALL SELECT 'v'||q.id,b.boi,'video' FROM md_kq q JOIN md_bai b ON b.id=q.bai_id WHERE b.bo=0 AND b.mau=0 AND b.buoc=? AND q.tt=0
        UNION ALL SELECT 'c'||l.id,l.boi,'lệnh chờ duyệt chi' FROM md_lenh l JOIN md_bai b ON b.id=l.bai_id WHERE b.bo=0 AND b.mau=0 AND l.tt='cho_duyet_chi'""", (M.DKB, M.XEM)))
    ds, duyet = [], ng.co(M.MAN, M.DUYET)
    for u in duyet if cho else ():
        cua = [r for r in cho if r['boi'] != u or len(duyet) == 1]  # việc của chính mình thì để người duyệt khác, trừ khi chỉ có một người duyệt
        if cua:
            dem = {t: sum(r['ten'] == t for r in cua) for t in ('kịch bản', 'video', 'lệnh chờ duyệt chi')}
            ds.append(mo('media_duyet', 'media_duyet', [u], [r['ma'] for r in cua], f'{len(cua)} việc ở Phòng Media chờ bạn duyệt', ', '.join(f'{n} {t}' for t, n in dem.items() if n),
                         '#phong-media' + ('?can=chi' if dem['lệnh chờ duyệt chi'] == len(cua) else '?can=duyet'), 'Duyệt ngay', NGHI))
    tra = {}
    for i, u in db.execute("SELECT id,giu_id FROM md_bai WHERE bo=0 AND mau=0 AND tra<>'' AND buoc IN(?,?) AND giu_id IS NOT NULL", (M.KB, M.LAM)):
        tra.setdefault(u, []).append(i)
    co = set(ng.co(M.MAN))
    for u, ids in tra.items():
        if u in co:
            ds.append(mo('media_tra', 'media_tra', [u], ids, f'{len(ids)} video của bạn bị trả lại', 'Mở video để xem người duyệt cần sửa gì.', '#phong-media', 'Xem', NGHI))
    return ds
