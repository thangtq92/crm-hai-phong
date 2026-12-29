"""Các câu đọc của bảng sản xuất nội dung. Gọi từ api_dv_sx.py."""
import json

from . import dv_ben_khach as bk, dv_loc_ky, dv_mkt as M, dv_sx as sx
from .core import Loi, bo_dau_cau, chuoi, doc_int, hom_nay, one, rows

COT = 'SELECT s.id,s.loai,s.ten,s.tt,s.xong,s.nd,s.hm_id,s.lam_id,s.lam2_id,s.dang_id,s.duyet_id,s.boi,s.tu,s.han,s.ngay,s.xong_ngay,s.tra,s.gui_luc,s.khach_ten,s.updated,s.dt FROM dv_sx s'
MOI_COT = 20
NHOM, CA_TRANG = 200, 200  # cách xem theo ngành: số ngành tối đa, số mục gửi kèm lần đầu
CHUA_GIAO = "s.xong=0 AND s.lam_id IS NULL AND s.lam2_id IS NULL AND json_type(s.dt,'$.lam') IS NULL AND json_type(s.dt,'$.lam2') IS NULL"  # chưa có người làm ở bên nào
_NG, CHUA = "COALESCE(json_extract(s.nd,'$.nganh'),'')", '-'  # CHUA: mục chưa ghi ngành


def _khoa(t):
    """Khóa gom ngành: khác hoa thường, dấu, dấu câu vẫn là một ngành."""
    return bo_dau_cau(t) or t.strip() or CHUA


def nganh_dung(x, loai=None):
    """Ngành đang dùng trong phần người này thấy: [{khoa, ten, so}]. Tên là cách viết dùng nhiều nhất."""
    (dk, a), kq = sx.pham_vi(x), {}
    for t, n in x.db.execute(f"SELECT {_NG},COUNT(*) n FROM dv_sx s WHERE {dk}{' AND s.loai=?' if loai else ''} GROUP BY 1 ORDER BY n DESC,1", (*a, *([loai] if loai else []))):
        g = kq.setdefault(_khoa(t), dict(khoa=_khoa(t), ten=t, so=0))
        g['so'] += n
    return sorted(kq.values(), key=lambda g: (g['khoa'] == CHUA, g['khoa']))


def co_nganh(loai):
    return any(c[0] == 'nganh' for c in sx.LOAI[loai]['cot'])


def _kem(x, loai):
    """Danh sách ngành cho ô lọc, chỉ ở loại có ô ngành."""
    return {'nganh': nganh_dung(x, loai)[:NHOM] if co_nganh(loai) else []}


def _cho(loai):
    return ','.join(str(i) for i, b in enumerate(sx.LOAI[loai]['buoc']) if b[1] == 'duyet')


def _tre(loai):
    return f"s.xong=0 AND (s.han<>'' AND s.han<? AND s.tt NOT IN({_cho(loai)}) OR s.ngay<>'' AND s.ngay<?)"


def _dk(x):
    q, (dk, a), loai = x.q, sx.pham_vi(x), sx.doc_loai(x.q.get('loai') or 'web')
    dk += ' AND s.loai=?'
    a.append(loai)
    if t := chuoi(q.get('q'), 80):
        dk += ' AND (instr(bo_dau(s.ten),bo_dau(?))>0 OR instr(bo_dau(s.nd),bo_dau(?))>0)'
        a += [t, t]
    if (q.get('ai') or '')[:1] == 'k':  # người phía khách, ở bất kỳ vai nào
        dk += ' AND ' + bk.CO.format(c='s.dt')
        a.append(doc_int(q['ai'][1:], 'Người phía khách'))
    elif q.get('ai'):
        dk += ' AND ? IN(s.lam_id,s.lam2_id,s.dang_id,s.duyet_id)'
        a.append(x.user['id'] if q['ai'] == 'toi' else doc_int(q['ai'], 'Người làm'))
    if (n := chuoi(q.get('nganh'), 300)) and co_nganh(loai):
        viet = [r[0] for r in x.db.execute(f'SELECT DISTINCT {_NG} FROM dv_sx s WHERE s.loai=? AND s.bo=0', (loai,)) if _khoa(r[0]) == _khoa(n)]
        dk += f' AND {_NG} IN(SELECT value FROM json_each(?))'
        a.append(json.dumps(viet))
    k, ak = dv_loc_ky.loc(q, 's.han')
    return loai, dk + k, a + ak


def _so(x, loai, dk, a):
    nay = hom_nay()
    return one(x.db.execute(f"""SELECT COUNT(*) tong, COALESCE(SUM(s.xong=0 AND s.tt NOT IN({_cho(loai)})),0) lam, COALESCE(SUM(s.tt IN({_cho(loai)})),0) cho, COALESCE(SUM(s.xong),0) xong,
        COALESCE(SUM({_tre(loai)}),0) tre, COALESCE(SUM({CHUA_GIAO}),0) chua FROM dv_sx s WHERE {dk}""", (nay, nay, *a)))


def ds(x):
    """?loai= &q= &ai=<id>|k<mã người phía khách>|toi &nganh=<ngành>|- &tg=<kỳ, theo hạn> &tt=0..n|lam|cho|xong|tre|chua &trang= &moi_trang= → {ds, tong, trang, moi, so {tong, lam, cho, xong, tre, chua}, nganh [{khoa, ten, so}]}"""
    loai, dk, a = _dk(x)
    so, tt, nay = _so(x, loai, dk, a), x.q.get('tt') or '', hom_nay()
    loc = {'': '1', 'lam': f's.xong=0 AND s.tt NOT IN({_cho(loai)})', 'cho': f's.tt IN({_cho(loai)})', 'xong': 's.xong=1', 'tre': _tre(loai), 'chua': CHUA_GIAO}.get(tt)
    if loc is None:
        loc = 's.tt=?'
        a.append(doc_int(tt, 'Bước', 0, len(sx.LOAI[loai]['buoc']) - 1))
    elif tt == 'tre':
        a += [nay, nay]
    moi, trang = M.trang(x.q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_sx s WHERE {dk} AND {loc}', a).fetchone()[0]
    d = rows(x.db.execute(f"{COT} WHERE {dk} AND {loc} ORDER BY s.xong, s.han='', s.han, s.xong_ngay DESC, s.id LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    return {'ds': sx.them(x, d), 'tong': n, 'trang': trang, 'moi': moi, 'so': so, **_kem(x, loai)}


def bang(x):
    """Mỗi bước một cột, mỗi cột 20 mục. ?cot=&tu= lấy tiếp một cột."""
    loai, dk, a = _dk(x)
    cot, kq = x.q.get('cot'), {}
    so = dict(x.db.execute(f'SELECT s.tt,COUNT(*) FROM dv_sx s WHERE {dk} GROUP BY 1', a).fetchall())
    for i in range(len(sx.LOAI[loai]['buoc'])):
        if cot in (None, str(i)):
            tu = doc_int(x.q.get('tu') or 0, 'Dòng', 0, 10**5) if cot else 0
            d = rows(x.db.execute(f"{COT} WHERE {dk} AND s.tt=? ORDER BY s.xong_ngay DESC, s.han='', s.han, s.id LIMIT ? OFFSET ?", (*a, i, MOI_COT, tu)))
            kq[str(i)] = {'so': so.get(i, 0), 'ds': sx.them(x, d)}
    if not kq:
        raise Loi('Cột không hợp lệ')
    return {'cot': kq, 'so': _so(x, loai, dk, a), **_kem(x, loai)}


def theo_nganh(x):
    """Gom theo ngành → {gom [{khoa, ten, tong, xong, tre, ds}], con, so, nganh}. Mỗi ngành 20 mục; ?nganh=&tu= lấy tiếp một ngành. con: số ngành chưa hiện."""
    loai, dk, a = _dk(x)
    if not co_nganh(loai):
        raise Loi('Loại này không có ô ngành')
    nay, tu, gom = hom_nay(), doc_int(x.q.get('tu') or 0, 'Dòng', 0, 10**5), {}
    for i, t, xong, tre in x.db.execute(f"SELECT s.id,{_NG},s.xong,{_tre(loai)} FROM dv_sx s WHERE {dk} ORDER BY s.xong, s.han='', s.han, s.xong_ngay DESC, s.id", (nay, nay, *a)):
        g = gom.setdefault(_khoa(t), dict(tong=0, xong=0, tre=0, ma=[]))
        g['tong'], g['xong'], g['tre'] = g['tong'] + 1, g['xong'] + xong, g['tre'] + tre
        g['ma'].append(i)
    kem, kq, lay, con_cho = _kem(x, loai), [], [], CA_TRANG
    ten = {n['khoa']: n['ten'] for n in kem['nganh']}
    for k in sorted(gom, key=lambda k: (k == CHUA, k))[:NHOM]:
        g = gom[k]
        ma = g.pop('ma')[tu:tu + min(MOI_COT, con_cho)]
        con_cho -= len(ma)
        lay += ma
        kq.append(dict(khoa=k, ten=ten.get(k, '') if k != CHUA else '', **g, ds=ma))
    d = {s['id']: s for s in sx.them(x, rows(x.db.execute(f'{COT} WHERE s.id IN(SELECT value FROM json_each(?))', (json.dumps(lay),))))}
    for g in kq:
        g['ds'] = [d[i] for i in g['ds']]
    return {'gom': kq, 'con': len(gom) - len(kq), 'so': _so(x, loai, dk, a), **kem}


def mot(x):
    s = sx.lay(x, x.q.get('id'))
    h = one(x.db.execute('SELECT ten FROM dv_hm WHERE id=? AND bo=0', (s['hm_id'],))) or {}
    s.pop('bo')
    return sx.them(x, [s])[0] | {'hm': h.get('ten'), 'lich_su': M.ds_nk(x.db, 'sx', s['id'])}


def khai(x):
    """Các loại kèm số mục còn mở, cho hàng nút chọn loại. nganh: tên các ngành đang dùng ở mọi loại, để gợi ý khi gõ. dt: người phía khách để lọc."""
    dk, a = sx.pham_vi(x)
    mo = dict(x.db.execute(f'SELECT s.loai,SUM(s.xong=0) FROM dv_sx s WHERE {dk} GROUP BY 1', a).fetchall())
    return {'ds': [k | {'mo': mo.get(k['ma'], 0)} for k in sx.khai()], 'nganh': [n['ten'] for n in nganh_dung(x) if n['khoa'] != CHUA][:NHOM], 'dt': bk.chon(x)}
