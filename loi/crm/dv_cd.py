"""Chiến dịch của dự án Dịch vụ: mục tiêu, kênh, thời gian, chỉ số cần đạt, ngân sách. Hạng mục và bài nội dung gắn vào chiến dịch qua cột cd_id. API ở api_dv_cd.py."""
import datetime as dt

from . import dv_mkt as M
from .core import Loi, bay_gio, chen, chuoi, doc_int, doc_ngay, hom_nay, nhat_ky, rows

TT = ['Chuẩn bị', 'Đang chạy', 'Tạm dừng', 'Kết thúc']
CHUAN_BI, CHAY, DUNG, HET = range(4)
TOI_DA_KPI = 8


def pham_vi(x):
    """(điều kiện, tham số). Không xem cả dự án thì chỉ thấy chiến dịch mình phụ trách, có bài mình viết hoặc hạng mục mình làm."""
    if x.co('xem_het'):
        return 'c.bo=0', []
    return ('c.bo=0 AND (c.lam_id=? OR c.boi=? OR c.id IN(SELECT cd_id FROM dv_bai WHERE viet_id=? AND bo=0 AND cd_id IS NOT NULL) OR c.id IN(SELECT cd_id FROM dv_hm WHERE lam_id=? AND bo=0 AND cd_id IS NOT NULL))',
            [x.user['id']] * 4)


def _kpi(ds):
    if not isinstance(ds, list) or len(ds) > TOI_DA_KPI:
        raise Loi(f'Mỗi chiến dịch tối đa {TOI_DA_KPI} chỉ số')
    kq = []
    for k in ds:
        if not isinstance(k, dict):
            raise Loi('Chỉ số chưa đúng dạng')
        ten = chuoi(k.get('ten'), 80)
        muc, thuc = M.so_thuc(k.get('muc'), f'Mục tiêu "{ten}"'), M.so_thuc(k.get('thuc'), f'Kết quả "{ten}"')
        if not ten:
            if muc is None and thuc is None:
                continue
            raise Loi('Ghi tên chỉ số')
        kq.append(dict(ten=ten, don_vi=chuoi(k.get('don_vi'), 20), muc=muc, thuc=thuc))
    if len({k['ten'].lower() for k in kq}) < len(kq):
        raise Loi('Có hai chỉ số trùng tên')
    return kq


def luu(db, user, b):
    cu = M.lay(db, 'cd', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Chiến dịch')
    kenh = b.get('kenh') or []
    if not isinstance(kenh, list) or any(not isinstance(k, str) or k not in M.KENH for k in kenh):
        raise Loi('Kênh không hợp lệ')
    d = dict(ten=chuoi(b.get('ten'), 160), muc_tieu=chuoi(b.get('muc_tieu'), 1000), kenh=','.join(k for k in M.KENH if k in kenh), tu=doc_ngay(b.get('tu'), 'Ngày bắt đầu', False), den=doc_ngay(b.get('den'), 'Ngày kết thúc', False),
             lam_id=M.doc_nguoi(db, b.get('lam_id'), 'Người phụ trách', cu and cu['lam_id']), tt=doc_int(b.get('tt') or 0, 'Trạng thái', 0, HET), ngan_sach=M.doc_tien(b.get('ngan_sach'), 'Ngân sách'), da_chi=M.doc_tien(b.get('da_chi'), 'Đã chi'), ghi_chu=chuoi(b.get('ghi_chu'), 4000))
    if not d['ten']:
        raise Loi('Nhập tên chiến dịch')
    if d['tu'] and d['den'] and d['tu'] > d['den']:
        raise Loi('Ngày kết thúc phải sau ngày bắt đầu')
    if d['tt'] == CHAY and not d['tu']:
        raise Loi('Chiến dịch đang chạy thì phải có ngày bắt đầu')
    kpi = _kpi(b['kpi']) if 'kpi' in b else None
    i = M.ghi(db, 'cd', cu, d, user['id'])
    if kpi is not None:
        db.execute('DELETE FROM dv_cd_kpi WHERE cd_id=?', (i,))
        for k in kpi:
            chen(db, 'dv_cd_kpi', k | dict(cd_id=i))
    if not cu:
        M.nk(db, 'cd', i, user['id'], 'Tạo chiến dịch')
    elif cu['tt'] != d['tt']:
        M.nk(db, 'cd', i, user['id'], f"Chuyển sang {TT[d['tt']]}")
    else:
        M.nk(db, 'cd', i, user['id'], 'Sửa chiến dịch')
    nhat_ky(db, user['id'], 'Sửa chiến dịch' if cu else 'Thêm chiến dịch', d['ten'])
    return i


def ghi_so(x):
    """{id, kpi: [{id, thuc}], da_chi?}: người phụ trách cập nhật kết quả, không đổi mục tiêu. Đã chi chỉ người lập kế hoạch ghi được."""
    b, dk = x.body, pham_vi(x)
    c = rows(x.db.execute(f'SELECT c.* FROM dv_cd c WHERE c.id=? AND {dk[0]}', (doc_int(b.get('id'), 'Mã'), *dk[1])))
    if not c:
        raise Loi('Không có chiến dịch này, hoặc bạn không được xem', 404)
    c = c[0]
    if not (x.co('hm_giao') or c['lam_id'] == x.user['id'] and x.co('ghi')):
        raise Loi('Chỉ người phụ trách chiến dịch hoặc người lập kế hoạch cập nhật được', 403)
    ds = b.get('kpi') or []
    if not isinstance(ds, list) or not all(isinstance(k, dict) for k in ds):
        raise Loi('Chỉ số chưa đúng dạng')
    co = {r['id']: r['ten'] for r in x.db.execute('SELECT id,ten FROM dv_cd_kpi WHERE cd_id=?', (c['id'],))}
    for k in ds[:TOI_DA_KPI]:
        i = doc_int(k.get('id'), 'Chỉ số')
        if i not in co:
            raise Loi('Chỉ số không còn trong chiến dịch, tải lại để xem bản mới', 409)
        x.db.execute('UPDATE dv_cd_kpi SET thuc=? WHERE id=?', (M.so_thuc(k.get('thuc'), co[i]), i))
    chi = {'da_chi': M.doc_tien(b.get('da_chi'), 'Đã chi')} if 'da_chi' in b and x.co('hm_giao') else {}
    x.db.execute('UPDATE dv_cd SET updated=?' + (',da_chi=?' if chi else '') + ' WHERE id=?', (bay_gio(), *chi.values(), c['id']))
    M.nk(x.db, 'cd', c['id'], x.user['id'], 'Cập nhật kết quả')


# ---------- Đọc ----------
def tinh(c, nay):
    """Thêm thoi_gian (% thời gian đã qua), dat (% trung bình các chỉ số có cả mục tiêu và kết quả), muc_do la|cam|do|xam, ly_do."""
    c['kenh'] = [k for k in c['kenh'].split(',') if k]
    tg = None
    if c['tu'] and c['den']:
        dai = (dt.date.fromisoformat(c['den']) - dt.date.fromisoformat(c['tu'])).days + 1
        tg = max(0, min(1, ((dt.date.fromisoformat(nay) - dt.date.fromisoformat(c['tu'])).days + 1) / dai))
    do = [min(k['thuc'] / k['muc'], 1) for k in c['kpi'] if k['muc'] and k['thuc'] is not None]
    c['thoi_gian'], c['dat'] = None if tg is None else round(tg * 100), round(sum(do) / len(do) * 100) if do else None
    c['muc_do'], c['ly_do'] = 'xam', ''
    if c['tt'] == CHAY:
        if not c['kpi'] or all(k['muc'] is None for k in c['kpi']):
            c['ly_do'] = 'Chưa đặt chỉ số cần đạt'
        elif c['dat'] is None:
            c['ly_do'] = 'Chưa nhập kết quả'
        elif tg:
            c['muc_do'] = M.muc_do(c['dat'] / 100 / tg)
            c['ly_do'] = f"Đạt {c['dat']}% chỉ số khi đã qua {c['thoi_gian']}% thời gian"
        if c['den'] and c['den'] < nay:
            c['muc_do'], c['ly_do'] = 'do', 'Đã quá ngày kết thúc mà chưa đóng chiến dịch'
        elif c['hm_tre'] and c['muc_do'] in ('xam', 'la'):
            c['muc_do'], c['ly_do'] = 'cam', f"{c['hm_tre']} hạng mục của chiến dịch trễ hạn"
    elif c['tt'] == CHUAN_BI and c['tu'] and c['tu'] < nay:
        c['muc_do'], c['ly_do'] = 'cam', 'Đã tới ngày bắt đầu mà chưa chạy'
    return c


def day_du(x, ds):
    """Ghép chỉ số, số hạng mục, số bài cho cả lô bằng ba câu hỏi. Ngân sách chỉ trả cho người lập kế hoạch."""
    if not ds:
        return ds
    ids, nay = [c['id'] for c in ds], hom_nay()
    o = ','.join('?' * len(ids))
    kpi, hm, bai = {}, {}, {}
    for k in rows(x.db.execute(f'SELECT id,cd_id,ten,don_vi,muc,thuc FROM dv_cd_kpi WHERE cd_id IN({o}) ORDER BY id', ids)):
        kpi.setdefault(k.pop('cd_id'), []).append(k)
    for r in x.db.execute(f"SELECT cd_id,COUNT(*),SUM(tt=3),SUM(tt<2 AND ben='hp' AND han<>'' AND han<?) FROM dv_hm WHERE bo=0 AND cd_id IN({o}) GROUP BY 1", (nay, *ids)):
        hm[r[0]] = tuple(r)[1:]
    for r in x.db.execute(f'SELECT cd_id,COUNT(*),SUM(tt=5) FROM dv_bai WHERE bo=0 AND cd_id IN({o}) GROUP BY 1', ids):
        bai[r[0]] = tuple(r)[1:]
    for c in ds:
        c['kpi'] = kpi.get(c['id'], [])
        c['hm'], c['hm_xong'], c['hm_tre'] = hm.get(c['id'], (0, 0, 0))
        c['bai'], c['bai_dang'] = bai.get(c['id'], (0, 0))
        c['sua'], c['ghi_so'] = x.co('hm_giao'), x.co('hm_giao') or c['lam_id'] == x.user['id'] and x.co('ghi')
        if not x.co('hm_giao'):
            del c['ngan_sach'], c['da_chi']
        c.pop('bo', None)
        tinh(c, nay)
    return ds
