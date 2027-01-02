"""Các câu đọc của yêu cầu khách gửi. Gọi từ api_dv_yc.py. Luật ở dv_yc.py."""
from . import dv_loc_ky, dich_vu as dv, dv_ht, dv_ma_tran, dv_mkt as M, dv_yc as yc
from .core import Loi, chuoi, doc_int, hom_nay, one, rows

COT = 'SELECT y.id,y.ten,y.nhom,y.mong,y.hen,y.uu,y.dt_id,t.ten dt,y.xl_id,y.boi,y.tt,y.pham_vi,y.dk_id,y.hm_id,y.tra_loi,y.tra_han,y.tra_luc,y.created,y.updated'
TU = 'FROM dv_yc y LEFT JOIN dv_dt t ON t.id=y.dt_id'
QUA = "y.tt=0 AND y.tra_han<>'' AND y.tra_han<?"
LAM_THEM = "y.tt IN(2,4) AND y.pham_vi='ngoai' AND y.dk_id IS NULL"
# việc của yêu cầu: hạng mục sinh ra từ nó, hoặc hạng mục gắn tay
CON = 'SELECT 1 FROM dv_hm h WHERE h.bo=0 AND (h.yc_id=y.id OR h.id=y.hm_id)'
# khóa lọc: (điều kiện, số lần cần ngày hôm nay)
LOC = {'': ('1', 0), 'mo': ('y.tt<3', 0), 'tra': ('y.tt=0', 0), 'qua': (QUA, 1), '1': ('y.tt=1', 0), '2': ('y.tt=2', 0), '3': ('y.tt=3', 0), '4': ('y.tt=4', 0), 'khep': ('y.tt>2', 0), 'ngoai': (LAM_THEM, 0), 'ngoai90': (f"{LAM_THEM} AND y.created>=date(?,'-90 day')", 1),
       'khong_dk': ("y.tt=2 AND y.pham_vi='trong' AND y.dk_id IS NULL", 0), 'bao': (f'y.tt=2 AND EXISTS({CON}) AND NOT EXISTS({CON} AND h.tt<3)', 0), 'hen': (f"y.tt=2 AND y.hen<>'' AND y.hen<? AND (NOT EXISTS({CON}) OR EXISTS({CON} AND h.tt<3))", 1)}


def _tron(x, ds):
    """Thêm việc con, nút bấm được và các dấu trễ. bao: việc xong hết, chỉ còn báo lại khách."""
    nay, viec = hom_nay(), yc.viec_cua(x.db, ds)
    for y in ds:
        y['viec'] = viec[y['id']]
        y['nut'], y['khach_gui'] = yc.duoc(x, y), y['boi'] is None
        y['qua'] = y['tt'] == yc.MOI and bool(y['tra_han']) and y['tra_han'] < nay
        y['bao'] = y['tt'] == yc.NHAN and bool(y['viec']) and all(h['tt'] == dv.XONG for h in y['viec'])
        y['tre'] = y['tt'] == yc.NHAN and not y['bao'] and bool(y['hen']) and y['hen'] < nay
        y['cham_mong'] = y['tt'] == yc.NHAN and bool(y['mong'] and y['hen']) and y['hen'] > y['mong']  # hẹn muộn hơn ngày khách mong: phải nói với khách
    return ds


def ds(x):
    """?q= &tt=''|mo|tra|qua|1..4|khep|ngoai|ngoai90|khong_dk|bao|hen &nhom= &dt= &tg=<kỳ, theo ngày hẹn> &trang= &moi_trang= → {ds, tong, trang, moi, so {mo, tra, qua, hoi, nhan, bao, ngoai, khep}, nhom []}"""
    q, nay, (dk, a) = x.q, hom_nay(), yc.pham_vi(x)
    if t := chuoi(q.get('q'), 80):
        dk += ' AND (instr(bo_dau(y.ten),bo_dau(?))>0 OR instr(bo_dau(y.nd),bo_dau(?))>0)'
        a += [t, t]
    if q.get('nhom'):
        dk += ' AND y.nhom=?'
        a.append(chuoi(q['nhom'], 40))
    if q.get('dt'):
        dk += ' AND y.dt_id=?'
        a.append(doc_int(q['dt'], 'Người gửi'))
    k, ak = dv_loc_ky.loc(q, 'y.hen')
    dk, a = dk + k, a + ak
    so = one(x.db.execute(f"""SELECT COALESCE(SUM(y.tt<3),0) mo,COALESCE(SUM(y.tt=0),0) tra,COALESCE(SUM({QUA}),0) qua,COALESCE(SUM(y.tt=1),0) hoi,COALESCE(SUM(y.tt=2),0) nhan,COALESCE(SUM({LOC['bao'][0]}),0) bao,
        COALESCE(SUM({LAM_THEM}),0) ngoai,COALESCE(SUM(y.tt>2),0) khep FROM dv_yc y WHERE {dk}""", (nay, *a)))
    loc = LOC.get(q.get('tt') or '')
    if not loc:
        raise Loi('Mục lọc không hợp lệ')
    dk, a = f'{dk} AND {loc[0]}', a + [nay] * loc[1]
    moi, trang = M.trang(q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_yc y WHERE {dk}', a).fetchone()[0]
    d = rows(x.db.execute(f"""{COT} {TU} WHERE {dk} ORDER BY y.tt>2,CASE y.tt WHEN 0 THEN 0 WHEN 2 THEN 1 ELSE 2 END,CASE WHEN y.tt=0 THEN y.uu END DESC,CASE y.tt WHEN 0 THEN y.tra_han WHEN 2 THEN y.hen END,y.id DESC LIMIT ? OFFSET ?""", (*a, moi, (trang - 1) * moi)))
    return {'ds': _tron(x, d), 'tong': n, 'trang': trang, 'moi': moi, 'so': so, 'nhom': [r[0] for r in x.db.execute("SELECT DISTINCT nhom FROM dv_yc WHERE bo=0 AND nhom<>'' ORDER BY nhom LIMIT 60")] if x.co('xem_het') else []}


def mot(x):
    """Một yêu cầu: thêm nd, link, điều khoản đã gắn {so, ten, hd}, gợi ý theo ma trận việc, lịch sử."""
    y = yc.lay(x, x.q.get('id'))
    y.pop('bo')
    dt = one(x.db.execute('SELECT ten,chuc FROM dv_dt WHERE id=?', (y['dt_id'],))) or {}
    dk = one(x.db.execute('SELECT d.so,d.ten,h.ten hd FROM dv_dk d JOIN dv_hd h ON h.id=d.hd_id WHERE d.id=?', (y['dk_id'],)))
    return _tron(x, [y])[0] | {'dt': dt.get('ten'), 'dt_chuc': dt.get('chuc', ''), 'dk': dk, 'goi_y': dv_ma_tran.goi_y(x.db, y['nhom']), 'lich_su': M.ds_nk(x.db, 'yc', y['id'])}


def chon(x):
    """Dữ liệu cho hộp nhận yêu cầu: điều khoản phạm vi đang hiệu lực, hạng mục đang mở để gắn hoặc lùi, giai đoạn, người duyệt được."""
    dk, a = dv.pham_vi(x)
    return {'dk': yc.dk_hieu_luc(x.db), 'hm': rows(x.db.execute(f"SELECT h.id,h.ten,h.han,h.tt,h.ben,h.uu,h.lam_id FROM dv_hm h WHERE {dk} AND h.tt<3 ORDER BY h.han='',h.han,h.id LIMIT 300", a)),
            'gd': rows(x.db.execute('SELECT id,ten FROM dv_gd WHERE bo=0 ORDER BY thu_tu,id')), 'nguoi_duyet': sorted(dv.nguoi_duyet(x.db)), 'lam_them': x.co('hm_duyet'), 'chia': x.co('dt_moi')}


def nhap(x):
    """Dữ liệu cho hộp ghi yêu cầu: nhom là các loại việc đã dùng, để gợi ý khi gõ; dt là người phía khách."""
    co = [r[0] for r in x.db.execute("SELECT nhom FROM dv_yc WHERE bo=0 AND nhom<>'' UNION SELECT nhom FROM dv_hm WHERE bo=0 AND nhom<>'' ORDER BY 1 LIMIT 80")] if x.co('xem_het') else []
    return {'nhom': list(dict.fromkeys([h['ten'][:40] for h in dv_ma_tran.xem(x.db)['hang']] + co)), 'dt': [{k: p[k] for k in ('id', 'ten', 'chuc')} for p in dv_ht.ds_dt(x.db)]}
