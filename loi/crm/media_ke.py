"""Phòng Media, kế hoạch: từ hạn đăng tính lùi từng bước (media_lo), giữ trong md_buoc để biết bước nào trễ, ai làm."""
from . import media as M
from . import media_lo
from .core import Loi, hom_nay, rows

NHIP = 3  # video mỗi tuần, dùng khi tính lùi một video (mức tự đặt)
# Bước của media_lo thuộc chặng nào của bảng. Bước lạ thì coi là việc lúc làm video
CHANG = {'de': M.DE, 'de_bai': M.DE, 'kich_ban': M.KB, 'kb': M.KB, 'duyet_kb': M.DKB, 'duyet_kich_ban': M.DKB, 'nguyen_lieu': M.LAM, 'hinh': M.LAM, 'quay': M.LAM, 'dung': M.LAM, 'lam': M.LAM,
         'duyet_video': M.XEM, 'duyet': M.XEM, 'xem': M.XEM, 'sua': M.XEM, 'dang': M.DANG, 'do': M.DANG, 'do_so': M.DANG}


def chang_cua(k):
    return CHANG.get(k, M.LAM)


def lap(db, b):
    """Lập lại kế hoạch của một video theo hạn đăng. Người đã giao ở bước cùng tên thì giữ."""
    cu = {r[0]: r[1] for r in db.execute('SELECT buoc,nguoi_id FROM md_buoc WHERE bai_id=?', (b['id'],))}
    if not b['han']:
        db.execute('DELETE FROM md_buoc WHERE bai_id=?', (b['id'],))
        return []
    ds = media_lo.lap(b['han'], 1, NHIP, b['dang'] or None, hom_nay())
    ghi(db, b['id'], ds, {s['vai']: None for s in ds}, cu)
    M.danh_dau(db, b['id'], b['buoc'])
    return ds


def ghi(db, bai_id, ds, nguoi, cu=None):
    """Thay trọn kế hoạch của một video. nguoi: {vai: mã người}; cu: {bước: mã người} giữ người đã giao."""
    db.execute('DELETE FROM md_buoc WHERE bai_id=?', (bai_id,))
    db.executemany('INSERT INTO md_buoc(bai_id,thu_tu,buoc,ten,tu,den,vai,nguoi_id) VALUES(?,?,?,?,?,?,?,?)',
                   [(bai_id, i, s['buoc'], s['ten'], s['tu'], s['den'], s['vai'], (cu or {}).get(s['buoc']) or nguoi.get(s['vai'])) for i, s in enumerate(ds)])


def cua(db, ids):
    """{mã video: [bước]} lấy một lượt cho nhiều video."""
    ra = {}
    if ids:
        for r in rows(db.execute(f"SELECT u.*,p.viec_id phieu FROM md_buoc u LEFT JOIN md_phieu p ON p.bai_id=u.bai_id AND p.buoc=u.buoc AND p.nguoi_id=u.nguoi_id WHERE u.bai_id IN({','.join('?' * len(ids))}) ORDER BY u.bai_id,u.thu_tu", list(ids))):
            r['ten_vai'] = media_lo.VAI.get(r['vai'], r['vai'])
            ra.setdefault(r['bai_id'], []).append(r)
    return ra


def tom_tat(b):
    """Kịp hay không, nói thẳng. Video chưa đặt hạn thì trả None."""
    if not b['han'] or b['buoc'] >= M.DANG:
        return None
    return media_lo.tom_tat(media_lo.lap(b['han'], 1, NHIP, b['dang'] or None, hom_nay()), b['han'], hom_nay())


def giao(x, b):
    """{id: mã video, thu_tu, nguoi_id}: giao một bước cho một người."""
    v = M.lay_sua(x, b.get('id'))
    n = M.nguoi(x.db, b.get('nguoi_id'))
    if not x.db.execute('UPDATE md_buoc SET nguoi_id=? WHERE bai_id=? AND thu_tu=?', (n, v['id'], M.doc_int(b.get('thu_tu'), 'Bước'))).rowcount:
        raise Loi('Kế hoạch vừa được lập lại. Tải lại rồi giao', 409)
