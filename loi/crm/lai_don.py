"""Lãi thật theo từng đơn và mức giảm giá còn lãi. Số lấy từ chính cách tính của màn Phân tích (bc_tuy_chinh), ở đây chỉ xét đơn nào đủ khoản, đơn nào thiếu.
Không bao giờ coi khoản thiếu là 0: đơn thiếu thì không có lãi và nằm riêng, không cộng chung với đơn đủ."""
import json

from .bc_tuy_chinh import CS, _nap, _so, gom
from .hang import gia_von

GIAO, HOAN = 'Giao thành công', 'Hoàn hàng'
THIEU = ('tien_thu', 'tien_tra', 'gia_von', 'phi_giao', 'phi_hoan')  # các khoản một đơn có thể thiếu
CHUA_TRU = ('quang_cao', 'hoa_hong')  # chưa có nguồn số theo từng đơn, nên không trừ và luôn nói rõ
LOC = ('', 'du', 'thieu', 'lo', 'hoan', *THIEU)
KHOAN = ('thu', 'von', 'phi_giao', 'phi_hoan', 'lai')


def von_that(db):
    """Giá vốn đã khai và lớn hơn 0. Giá vốn 0 là chưa khai, như bản đồ và Kiểm tra dữ liệu."""
    return {ma: v for ma, v in gia_von(db).items() if v > 0}


def _so_luong(db, ds):
    """{id đơn: (số món trên đơn, POS Cake báo hoàn một phần)}."""
    return {r[0]: (r[1], r[2]) for r in db.execute('SELECT o.id,o.so_luong,COALESCE(p.tt_goc,0)=15 FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id WHERE o.id IN(SELECT value FROM json_each(?))', (json.dumps([d['id'] for d in ds]),))}


def ma_don(db, ids):
    """{id đơn: mã đơn ở nơi bán}."""
    return {r[0]: r[1] for r in db.execute('SELECT id,ma_ngoai FROM orders WHERE id IN(SELECT value FROM json_each(?))', (json.dumps(ids),))}


def _thieu(d, g, so_luong, phan):
    """Đơn đã xong này còn thiếu những khoản nào để tính được lãi."""
    r, dong = d['r'], d['dong']
    if r['tt'] == HOAN:  # hàng về kho nên không có tiền thu, giá vốn; chỉ còn phí
        return [] if g['phi'] > 0 else ['phi_hoan']
    kq = []
    if r['ban'] and r['total'] <= 0:
        kq.append('tien_thu')
    if phan or any(m[3] > m[1] for m in dong):  # khách trả lại một phần: tiền đơn vẫn ghi đủ, chưa rõ đã trả khách bao nhiêu
        kq.append('tien_tra')
    if not dong or g['thieu_von'] or so_luong > sum(m[3] for m in dong):
        kq.append('gia_von')
    if g['phi'] <= 0:
        kq.append('phi_giao')
    return kq


def _mot(d, von, so_luong, phan):
    r, g = d['r'], _so(gom([d], von, '')[1])
    hoan, thieu = r['tt'] == HOAN, _thieu(d, g, so_luong, phan)
    return {'id': d['id'], 'luc': r['created'], 'hang': r['hang'], 'tt': r['tt'], 'ban': int(r['ban']), 'kh': r['kh'], 'hoan': int(hoan), 'thieu': thieu,
            'thu': None if 'tien_thu' in thieu else g['tien'], 'von': None if 'gia_von' in thieu else g['von'],
            'phi_giao': 0 if hoan else None if 'phi_giao' in thieu else g['phi'], 'phi_hoan': 0 if not hoan else None if 'phi_hoan' in thieu else g['phi'],
            'lai': None if thieu else CS['lai'][3](g)}


def tung_don(x, k):
    """(các đơn đã có kết quả, mới trước; số đơn còn chờ kết quả). Đơn hủy và lượt chỉ để lại số không tính."""
    ds, von = [d for d in _nap(x, k) if not d['r']['de_so']], von_that(x.db)
    xong = [d for d in ds if d['r']['tt'] in (GIAO, HOAN)]
    sl = _so_luong(x.db, xong)
    kq = [_mot(d, von, *sl.get(d['id'], (0, 0))) for d in xong]
    return sorted(kq, key=lambda r: (r['luc'], r['id']), reverse=True), sum(d['r']['tt'] not in (GIAO, HOAN, 'Hủy đơn') for d in ds)


def tong(ds):
    """Đơn đủ khoản và đơn thiếu khoản cộng riêng. Khoản của đơn thiếu chỉ đếm số đơn và tiền đã biết, không ra lãi."""
    du, thieu = [r for r in ds if not r['thieu']], [r for r in ds if r['thieu']]
    return {'hoan': sum(r['hoan'] for r in ds), 'du': {'so': len(du), 'hoan': sum(r['hoan'] for r in du), 'lo': sum(r['lai'] < 0 for r in du), **{k: sum(r[k] for r in du) for k in KHOAN}},
            'thieu': {'so': len(thieu), 'thu': sum(r['thu'] or 0 for r in thieu), 'khoan': {k: sum(k in r['thieu'] for r in thieu) for k in THIEU}}}


def loc(ds, k):
    if k == 'du':
        return [r for r in ds if not r['thieu']]
    if k == 'thieu':
        return [r for r in ds if r['thieu']]
    if k == 'lo':
        return [r for r in ds if r['lai'] is not None and r['lai'] < 0]
    if k == 'hoan':
        return [r for r in ds if r['hoan']]
    return [r for r in ds if k in r['thieu']] if k else ds


def muc_giam(gia, von):
    """Giảm nhiều nhất bao nhiêu phần trăm (số chẵn) mà giá bán vẫn cao hơn giá vốn. Chỉ để tham khảo.
    Trả {pt, gia, con} hoặc {vi: 'gia_von' | 'gia_ban' | 'sat_von'} khi không gợi ý được."""
    if not von or von <= 0:
        return {'vi': 'gia_von'}
    if not gia or gia <= 0:
        return {'vi': 'gia_ban'}
    pt = (100 * (gia - von) - 1) // gia
    if pt < 1:
        return {'vi': 'sat_von'}
    moi = -(-gia * (100 - pt) // 100)
    return {'pt': pt, 'gia': moi, 'con': moi - von}
