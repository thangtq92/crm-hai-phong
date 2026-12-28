"""API màn Lịch chăm sóc: bảng tuần, lấy mã việc theo bộ lọc, dời nhiều việc một lượt.
Quyền xem, luật dời của một việc dùng lại ở api_viec, không có luật riêng ở đây."""
import datetime as dt

from . import rules
from .api_viec import BANG, _duoc_doi, _ds, _ghi_doi, _loc, _loc_loai, _ngay_toi
from .core import Loi, bay_gio, cong_ngay, doc_int, doc_ngay, hom_nay, nhat_ky, ngay_vn, route, rows
from .quyen import MAN_KHACH

TOI_DA = 300       # số việc một lượt dời
RAI_TOI_DA = 14    # số ngày rải xa nhất
MOI_NGAY = 6       # số thẻ mỗi ngày trên bảng tuần


def _loc_lich(x):
    dk, a = _loc(x, x.q.get('owner'))
    _loc_loai(x.q.get('loai'), dk, a)
    return [*dk, "t.status='cho'"], a


def _tuan(x, tu, moi):
    """Mấy việc đầu của từng ngày. Một ngày đông không lấn chỗ của ngày khác."""
    dk, a = _loc_lich(x)
    ids = [r[0] for r in x.db.execute("SELECT id FROM (SELECT t.id,ROW_NUMBER() OVER(PARTITION BY t.due ORDER BY t.gio='',t.gio,t.id) stt" + BANG
                                      + ' AND '.join([*dk, 't.due BETWEEN ? AND ?']) + ') WHERE stt<=?', [*a, tu, cong_ngay(tu, 6), moi])]
    kq = {cong_ngay(tu, i): [] for i in range(7)}
    for v in _ds(x, [f"t.id IN({','.join('?' * len(ids))})"], ids) if ids else []:
        kq[v['due']].append(v)
    return kq


@route('GET', '/api/viec/tuan', quyen='lich')
def tuan(x):
    """7 ngày từ `tu`, mỗi ngày tối đa `moi` việc. Số đủ của từng ngày lấy ở viec/thang."""
    rules.quet(x.db)
    return {'ngay': _tuan(x, doc_ngay(x.q.get('tu'), 'Từ ngày'), doc_int(x.q.get('moi') or MOI_NGAY, 'Số việc mỗi ngày', 1, 20))}


def _ma(x, tu, den):
    dk, a = _loc_lich(x)
    for d, dau in ((tu, '>='), (den, '<=')):
        if d:
            dk.append(f't.due{dau}?')
            a.append(d)
    tong = x.db.execute('SELECT COUNT(*)' + BANG + ' AND '.join(dk), a).fetchone()[0]
    return {'ids': [r[0] for r in x.db.execute('SELECT t.id' + BANG + ' AND '.join(dk) + f' ORDER BY t.due,t.id LIMIT {TOI_DA}', a)], 'tong': tong}


@route('GET', '/api/viec/ma', quyen='lich')
def ma(x):
    """Mã của mọi việc đang chờ theo bộ lọc của Lịch, để chọn cả danh sách. Tối đa 300, việc cũ trước."""
    return _ma(x, doc_ngay(x.q.get('tu'), 'Từ ngày', False), doc_ngay(x.q.get('den'), 'Đến ngày', False))


# ---------- Dời nhiều việc ----------
def _cac_ngay(due, rai, nghi_cn):
    """Những ngày sẽ nhận việc: một ngày, hoặc `rai` ngày liền nhau, có thể bỏ Chủ nhật."""
    if rai == 1:
        return [due]
    ds = [cong_ngay(due, i) for i in range(rai * 2)]
    return [d for d in ds if not nghi_cn or dt.date.fromisoformat(d).weekday() != 6][:rai]


def _dang_co(x, ngay):
    """{(người, ngày): số việc đang chờ} ở các ngày sắp nhận thêm."""
    dk, a = _loc(x)
    return {(r['owner_id'], r['due']): r['n'] for r in x.db.execute(
        'SELECT t.owner_id,t.due,COUNT(*) n' + BANG + ' AND '.join([*dk, "t.status='cho'", 't.due BETWEEN ? AND ?']) + ' GROUP BY 1,2', [*a, ngay[0], ngay[-1]])}


def _chia(viec, ngay, co):
    """[(việc, ngày mới)]. Ngày nào người đó đang ít việc thì nhận trước; trong phần được chia, việc cũ nhất làm sớm nhất. `co` được cộng dồn."""
    kq = []
    for ai in dict.fromkeys(v['owner_id'] for v in viec):
        cua, nhan = [v for v in viec if v['owner_id'] == ai], []
        for _ in cua:
            d = min(ngay, key=lambda n: (co.get((ai, n), 0), n))
            co[ai, d] = co.get((ai, d), 0) + 1
            nhan.append(d)
        kq += zip(cua, sorted(nhan))
    return kq


def _doi_loat(x, ids, ngay, thu, cua):
    dk, a = _loc(x)
    ds = rows(x.db.execute('SELECT t.*,c.name' + BANG + ' AND '.join(dk) + f" AND t.id IN({','.join('?' * len(ids))}) ORDER BY t.due,t.gio='',t.gio,t.id", [*a, *ids]))
    thay = {v['id'] for v in ds}
    bo = [dict(id=i, ten='', vi='Không tìm thấy việc, hoặc việc do người khác phụ trách') for i in ids if i not in thay]
    viec = []
    for v in ds:
        try:
            _duoc_doi(x, v)
            viec.append(v)
        except Loi as e:
            bo.append(dict(id=v['id'], ten=v['name'], vi=e.msg))
    co = _dang_co(x, ngay)
    for v in viec:  # việc đang chọn nằm sẵn trong các ngày này thì nhấc ra trước khi chia
        if (v['owner_id'], v['due']) in co:
            co[v['owner_id'], v['due']] -= 1
    san = {d: sum(n for (ai, k), n in co.items() if k == d and cua in (None, ai or 0)) for d in ngay}  # Lịch đang lọc một người thì chỉ đếm người đó
    chia, xong, bo_gio, nay, gio_nay = _chia(viec, ngay, co), 0, 0, hom_nay(), bay_gio()[11:16]
    for v, d in chia:
        gio = '' if d == nay and v['due'] != nay and v['gio'] and v['gio'] < gio_nay else v['gio']  # giờ hẹn cũ hôm nay đã qua thì không giữ
        bo_gio += gio != v['gio']
        xong += d != v['due']
        if not thu:
            _ghi_doi(x, v, d, gio)
    if xong and not thu:
        nhat_ky(x.db, x.user['id'], 'Dời nhiều việc', f"{xong} việc, sang {ngay_vn(ngay[0])}" + (f' đến {ngay_vn(ngay[-1])}' if len(ngay) > 1 else ''))
    return {'xong': xong, 'giu': len(chia) - xong, 'bo_gio': bo_gio, 'bo_qua': bo,
            'ngay': [dict(ngay=d, co=san[d], them=sum(n == d for _, n in chia)) for d in ngay]}


@route('POST', '/api/viec/doi_loat', quyen=MAN_KHACH)
def doi_loat(x):
    """{ids, due, rai?: số ngày rải 1 tới 14, nghi_cn?: bỏ Chủ nhật, xem?: chỉ tính thử, owner?: chỉ đếm việc sẵn có (co) của người này}
    -> {xong, giu, bo_gio, bo_qua:[{id, ten, vi}], ngay:[{ngay, co, them}]}."""
    b, ids = x.body, x.body.get('ids')
    if not isinstance(ids, list) or not ids:
        raise Loi('Chọn ít nhất một việc')
    if len(ids) > TOI_DA:
        raise Loi(f'Mỗi lượt tối đa {TOI_DA} việc')
    ids = list(dict.fromkeys(doc_int(i, 'Mã việc') for i in ids))
    rai = doc_int(b.get('rai') or 1, 'Số ngày rải', 1, RAI_TOI_DA)
    return _doi_loat(x, ids, _cac_ngay(_ngay_toi(b.get('due')), rai, b.get('nghi_cn') is True), b.get('xem') is True,
                     None if b.get('owner') in (None, '') else doc_int(b['owner'], 'Người phụ trách'))
