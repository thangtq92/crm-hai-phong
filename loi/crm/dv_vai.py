"""Phần thêm của một hạng mục: người hỗ trợ, người giám sát, việc cha và việc con, hoãn tới ngày khác, lịch tháng. Luật chính của hạng mục vẫn ở dich_vu.py.

Người hỗ trợ (u) và giám sát (gs) nằm ở dv_ph. Họ thấy hạng mục và ghi chú được, không gửi duyệt thay người làm.
Việc cha chỉ một cấp. Hoãn phải có lý do và ngày làm lại; ngày đó thành hạn mới, hạn gốc vẫn giữ như khi lùi hạn."""
import calendar
import datetime as dt

from . import core, dich_vu as dv, dv_cung_lam, dv_ht, dv_mkt as M
from .core import Loi, chen, chuoi, doc_int, doc_ngay, hom_nay, ngay_vn, one, rows

core.CHI_MUC += 'CREATE INDEX IF NOT EXISTS dvh_cha ON dv_hm(cha_id) WHERE cha_id IS NOT NULL;\n'
VAI = {'u': 'Người hỗ trợ', 'gs': 'Người giám sát'}
HO_TRO = 10  # số người hỗ trợ tối đa của một hạng mục


def _cha(db, h, v):
    i = doc_int(v or 0, 'Việc cha') or None
    if not i or i == h['cha_id']:
        return i
    r = one(db.execute('SELECT cha_id FROM dv_hm WHERE id=? AND bo=0', (i,)))
    if not r:
        raise Loi('Việc cha không còn trong kế hoạch, chọn lại')
    if i == h['id'] or r['cha_id'] or db.execute('SELECT 1 FROM dv_hm WHERE cha_id=? AND bo=0', (h['id'],)).fetchone():
        raise Loi('Việc cha chỉ có một cấp: việc đã có việc con, hoặc đang là việc con, thì không lồng thêm')
    return i


def ghi(db, user, id_, b):
    """Ghi ho_tro [mã người], gs (mã người), cha_id. Mục nào không gửi thì giữ nguyên."""
    h, doi = dv.lay(db, id_), []
    cu = {v: [r[0] for r in db.execute('SELECT ai FROM dv_ph WHERE hm_id=? AND loai=?', (h['id'], v))] for v in VAI}
    for k, v in (('ho_tro', 'u'), ('gs', 'gs')):
        if k not in b:
            continue
        ds = b[k] if k == 'ho_tro' else [b[k]] if b[k] else []
        if not isinstance(ds, list) or len(ds) > HO_TRO:
            raise Loi(f'Tối đa {HO_TRO} người hỗ trợ')
        moi = {M.doc_nguoi(db, i, VAI[v], i if i in cu[v] else None) for i in ds} - {None}
        if v == 'u':
            moi -= dv_cung_lam.nhom(h)  # người làm chính, người cùng làm thì không cần ghi là người hỗ trợ
        if moi != set(cu[v]):
            db.execute('DELETE FROM dv_ph WHERE hm_id=? AND loai=?', (h['id'], v))
            for i in moi:
                chen(db, 'dv_ph', dict(hm_id=h['id'], loai=v, ai=i))
            doi.append(VAI[v].lower())
    d = {}
    if 'cha_id' in b and (cha := _cha(db, h, b['cha_id'])) != h['cha_id']:
        d['cha_id'] = cha
        doi.append('việc cha')
    if doi:
        dv._ghi(db, h['id'], d)
        dv.ghi_buoc(db, h['id'], user['id'], 'Sửa', ', '.join(doi))
    return h['id']


def hoan(db, user, b):
    """{id, nd, han}: hoãn tới ngày han vì lý do nd. {id, tiep: true}: làm tiếp, hạn giữ nguyên."""
    h = dv.lay(db, b.get('id'))
    if h['tt'] != dv.LAM:
        raise Loi('Chỉ hoãn được hạng mục đang làm hoặc chưa bắt đầu', 409)
    if b.get('tiep') is True:
        if h['hoan']:
            dv._ghi(db, h['id'], dict(hoan=''))
            dv.ghi_buoc(db, h['id'], user['id'], 'Làm tiếp')
        return
    nd, han = chuoi(b.get('nd'), 300), doc_ngay(b.get('han'), 'Ngày làm lại')
    if len(nd) < 5:
        raise Loi('Ghi lý do hoãn, ít nhất 5 chữ cái')
    if han <= hom_nay():
        raise Loi('Ngày làm lại phải sau hôm nay')
    dv._ghi(db, h['id'], dict(hoan=nd, han=han) | dv_ht.doi_han(h, han))
    dv.ghi_buoc(db, h['id'], user['id'], f'Hoãn tới {ngay_vn(han)}', nd)


def chi_tiet(x, h):
    """ho_tro, gs, cha, con cho ngăn chi tiết. Việc cha, việc con chỉ hiện phần người xem được thấy."""
    dk, a = dv.pham_vi(x)
    vai = rows(x.db.execute('SELECT loai,ai FROM dv_ph WHERE hm_id=? ORDER BY ai', (h['id'],)))
    return {'ho_tro': [v['ai'] for v in vai if v['loai'] == 'u'], 'gs': next((v['ai'] for v in vai if v['loai'] == 'gs'), None),
            'cha': one(x.db.execute(f'SELECT h.id,h.ten FROM dv_hm h WHERE h.id=? AND {dk}', (h['cha_id'], *a))) if h['cha_id'] else None,
            'con': [dv_cung_lam.hien(c) for c in rows(x.db.execute(f'SELECT h.id,h.ten,h.tt,h.han,h.lam_id,{dv_cung_lam.COT} FROM dv_hm h WHERE h.cha_id=? AND {dk} ORDER BY h.han=\'\',h.han,h.id LIMIT 60', (h['id'], *a)))]}


def lam_cha(db):
    """Hạng mục chọn làm việc cha được: chưa xong và không phải việc con."""
    return rows(db.execute('SELECT id,ten FROM dv_hm WHERE bo=0 AND tt<3 AND cha_id IS NULL ORDER BY ten LIMIT 300'))


def khung_thang(thang):
    """(ngày đầu, ngày cuối) của các tuần chứa tháng YYYY-MM."""
    d = dt.date.fromisoformat(doc_ngay((thang or hom_nay()[:7]) + '-01', 'Tháng'))
    cuoi = d.replace(day=calendar.monthrange(d.year, d.month)[1])
    return (d - dt.timedelta(d.weekday())).isoformat(), (cuoi + dt.timedelta(6 - cuoi.weekday())).isoformat()


def lich(db, cot, tu_bang, dk, a, thang):
    """Hạng mục có hạn trong các tuần chứa tháng đó, tới 400 dòng. cot, tu_bang, dk: hằng số và điều kiện của api_dich_vu."""
    tu, den = khung_thang(thang)
    ds = rows(db.execute(f'{cot} WHERE {dk} AND h.han>=? AND h.han<=? ORDER BY h.han,h.uu DESC,h.id LIMIT 401', (*a, tu, den)))
    khong = db.execute(f"SELECT COUNT(*) {tu_bang} WHERE {dk} AND h.han='' AND h.tt<3", a).fetchone()[0]
    return {'thang': thang or hom_nay()[:7], 'tu': tu, 'den': den, 'thieu': len(ds) > 400, 'ds': ds[:400], 'khong_han': khong}
