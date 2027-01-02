"""Bàn giao khách từ marketing sang kinh doanh. Mỗi khách một phiếu đang chờ. Kinh doanh nhận thì sinh ra cơ hội, trả lại thì phải ghi lý do để marketing nuôi tiếp.
Đủ chín hay chưa là do dữ liệu ở Khách mục tiêu, máy chỉ kê ra phần thiếu, người bàn giao quyết định."""
import json

import da.kd_chung as K
from crm import dv_abm as A, dv_abm_cham as C, dv_mkt as M
from crm.core import Loi, bay_gio, chen, chuoi, doc_int, hom_nay, one, rows, sua

CHIN = {'nhu_cau': 'Biết khách cần gì', 'vai': f'Biết ít nhất {C.DU_VAI} vai quyết định', 'phan_hoi': 'Khách đã trả lời, quan tâm', 'diem': 'Đã chấm đủ điểm', 'tieu_chuan': 'Biết tiêu chuẩn, rào cản'}

SAN = 60  # số khách đang nuôi hiện cùng lúc
DIEM = ','.join('k.d_' + t for t in A.TIEU_CHI)


def chin(db, ks):
    """{mã khách: [khóa còn thiếu]} cho cả lô, bằng hai câu hỏi."""
    ma = json.dumps([k['id'] for k in ks])
    vai = dict(db.execute('SELECT abm_id,COUNT(DISTINCT vai) FROM dv_abm_nguoi WHERE bo=0 AND abm_id IN(SELECT value FROM json_each(?)) GROUP BY 1', (ma,)).fetchall())
    ph = {r[0] for r in db.execute("SELECT DISTINCT abm_id FROM dv_abm_cham WHERE bo=0 AND kh=0 AND phan_hoi IN('quan_tam','hen_gap') AND abm_id IN(SELECT value FROM json_each(?))", (ma,))}
    return {k['id']: [t for t, dat in (('nhu_cau', k['nhu_cau']), ('vai', vai.get(k['id'], 0) >= C.DU_VAI), ('phan_hoi', k['id'] in ph), ('diem', A.tong_diem(k) is not None), ('tieu_chuan', k['tieu_chuan'])) if not dat] for k in ks}


def duoc_giao(x, k):
    return x.co('ghi') and (x.co('kd_ql') or A.la_ql(x) or k['lam_id'] == x.user['id'])


def giao(x, b):
    """{abm_id, ten, tom_tat, den_id} → mã phiếu."""
    k, db = K.lay_khach(x, b.get('abm_id')), x.db
    if not duoc_giao(x, k):
        raise Loi('Chỉ người phụ trách khách này bên marketing hoặc cấp quản lý bàn giao được', 403)
    if db.execute('SELECT 1 FROM vl_giao WHERE abm_id=? AND tt=0', (k['id'],)).fetchone():
        raise Loi('Khách này đang có một phiếu chờ kinh doanh nhận', 409)
    ten, tom = K.doc_dong(b.get('ten'), 200), chuoi(b.get('tom_tat'), 3000)
    if not ten:
        raise Loi('Nhập tên dự án hoặc thiết bị khách cần')
    if len(tom) < 10:
        raise Loi('Tóm tắt cho kinh doanh hiểu: khách cần gì, đã nói chuyện tới đâu')
    den = M.doc_nguoi(db, b.get('den_id'), 'Người nhận')
    thieu, luc = chin(db, [k])[k['id']], bay_gio()
    i = chen(db, 'vl_giao', dict(abm_id=k['id'], ten=ten, tom_tat=tom, thieu=','.join(thieu), den_id=den, han=K.han_lam_viec(hom_nay(), K.NGAY_NHAN), boi=x.user['id'], created=luc, updated=luc))
    K.ghi_nk(x, 'abm', k['id'], 'Bàn giao cho kinh doanh', f'{ten}\n{tom[:300]}')
    return i


def _phieu(x, id_):
    g = one(x.db.execute('SELECT g.*,k.ten khach,k.lam_id mkt_id FROM vl_giao g JOIN dv_abm k ON k.id=g.abm_id AND k.bo=0 WHERE g.id=?', (doc_int(id_, 'Mã phiếu'),)))
    if not g or not (K.thay_het(x) or x.user['id'] in (g['den_id'], g['boi'], g['mkt_id'])):
        raise Loi('Không có phiếu này, hoặc bạn không được xem', 404)
    return g


def tra_loi(x, b):
    """{id, viec: nhan|tra|rut|chia, ma_tra, ly_do, den_id} → {tt, ch_id}."""
    from da.kd_co_hoi import mo_moi
    K.can_ghi(x)
    g, db, uid, viec = _phieu(x, b.get('id')), x.db, x.user['id'], b.get('viec')
    if viec not in ('nhan', 'tra', 'rut', 'chia'):
        raise Loi('Việc này không có')
    if g['tt']:
        raise Loi(f'Phiếu này {K.GIAO[g["tt"]].lower()} rồi. Tải lại để xem', 409)
    if not (x.co('kd_ql') or (uid == g['den_id'] if viec in ('nhan', 'tra') else uid in (g['boi'], g['mkt_id']) if viec == 'rut' else False)):
        raise Loi('Phiếu này không giao cho bạn', 403)
    luc, d, kq = bay_gio(), {}, {}
    if viec == 'chia':
        den = M.doc_nguoi(db, b.get('den_id'), 'Người nhận')
        if not den:
            raise Loi('Chọn người nhận')
        sua(db, 'vl_giao', g['id'], dict(den_id=den, updated=luc))
        K.ghi_nk(x, 'abm', g['abm_id'], 'Chia phiếu bàn giao cho kinh doanh', g['ten'])
        return {'tt': 0}
    if viec == 'nhan':
        lam = g['den_id'] or uid
        d, kq = dict(tt=1, den_id=lam), {'ch_id': mo_moi(x, dict(abm_id=g['abm_id'], ten=g['ten'], ghi_chu=g['tom_tat'], giao_id=g['id'], lam_id=lam))}
        d |= kq
        ten = 'Kinh doanh đã nhận'
    elif viec == 'tra':
        ma, ly = M.doc_chon(b.get('ma_tra'), K.TRA, 'Lý do trả lại'), chuoi(b.get('ly_do'), 1000)
        if len(ly) < 5:
            raise Loi('Ghi rõ còn thiếu gì, để marketing biết phải làm thêm gì')
        d, ten = dict(tt=2, ma_tra=ma, ly_do=ly), 'Kinh doanh trả lại: ' + K.TRA[ma]
    else:
        d, ten = dict(tt=3), 'Rút phiếu bàn giao'
    sua(db, 'vl_giao', g['id'], d | dict(xong_luc=luc, xong_boi=uid, updated=luc))
    K.ghi_nk(x, 'abm', g['abm_id'], ten, d.get('ly_do') or g['ten'])
    return {'tt': d['tt'], **kq}


COT = 'g.id,g.abm_id,g.ten,g.tom_tat,g.thieu,g.den_id,g.han,g.tt,g.ma_tra,g.ly_do,g.xong_luc,g.ch_id,g.boi,g.created,k.ten khach,k.hang,k.nuoc,k.lam_id mkt_id'


def gan(x, ds):
    nay, uid, ql = hom_nay(), x.user['id'], x.co('kd_ql')
    for g in ds:
        g['thieu'] = [CHIN[t] for t in g['thieu'].split(',') if t in CHIN]
        g['qua'] = g['tt'] == 0 and g['han'] < nay
        g['nut'] = [] if g['tt'] or not x.co('ghi') else [v for v, dat in (('nhan', ql or uid == g['den_id']), ('tra', ql or uid == g['den_id']), ('chia', ql), ('rut', ql or uid in (g['boi'], g['mkt_id']))) if dat]
    return ds


def pv(x):
    return ('1', []) if K.thay_het(x) else ('(g.den_id=? OR g.boi=? OR k.lam_id=?)', [x.user['id']] * 3)


def ds(x):
    """?tt=0..3 &trang= &moi_trang= → {ds, tong, so [4], san_sang, so_san, so_chin}. san_sang: tới 60 khách marketing đang nuôi, chưa bàn giao, gần đủ nhất lên trước; so_san, so_chin: cả số đang nuôi, số đã đủ chín, không bị cắt."""
    dk, a = pv(x)
    goc, so = f'FROM vl_giao g JOIN dv_abm k ON k.id=g.abm_id AND k.bo=0 WHERE {dk}', [0] * len(K.GIAO)
    for t, n in x.db.execute(f'SELECT g.tt,COUNT(*) {goc} GROUP BY 1', a):
        so[t] = n
    moi, trang = M.trang(x.q)
    if x.q.get('tt'):
        goc += ' AND g.tt=?'
        a = [*a, doc_int(x.q['tt'], 'Tình trạng', 0, 3)]
    n = x.db.execute(f'SELECT COUNT(*) {goc}', a).fetchone()[0]
    r = rows(x.db.execute(f'SELECT {COT} {goc} ORDER BY g.tt<>0, CASE WHEN g.tt=0 THEN g.han END, g.id DESC LIMIT ? OFFSET ?', (*a, moi, (trang - 1) * moi)))
    san = san_sang(x)
    return {'ds': gan(x, r), 'tong': n, 'trang': trang, 'moi': moi, 'so': so, 'san_sang': san[:SAN], 'so_san': len(san), 'so_chin': sum(not k['thieu'] for k in san)}


def san_sang(x):
    """Mọi khách đang nuôi, chưa bàn giao, gần đủ chín lên trước. Nơi gọi tự cắt để hiện."""
    dk, a = K.pv_khach(x)
    ks = rows(x.db.execute(f"SELECT k.id,k.ten,k.hang,k.nuoc,k.lam_id,k.nhu_cau<>'' nhu_cau,k.tieu_chuan<>'' tieu_chuan,{DIEM} FROM dv_abm k WHERE {dk} AND k.gd<{A.THANG} AND NOT EXISTS(SELECT 1 FROM vl_giao g WHERE g.abm_id=k.id AND g.tt=0) AND NOT EXISTS(SELECT 1 FROM vl_ch h WHERE h.abm_id=k.id AND h.bo=0 AND h.buoc<{K.THANG}) ORDER BY k.hang='',k.hang,k.id", a))
    thieu = chin(x.db, ks)
    return sorted(({'id': k['id'], 'ten': k['ten'], 'hang': k['hang'], 'nuoc': k['nuoc'], 'lam_id': k['lam_id'], 'thieu': [CHIN[t] for t in thieu[k['id']]], 'giao': duoc_giao(x, k)} for k in ks), key=lambda k: len(k['thieu']))
