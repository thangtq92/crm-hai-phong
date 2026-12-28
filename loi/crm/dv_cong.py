"""Cổng đối tác: nơi DUY NHẤT trả dữ liệu cho người phía khách và nhận việc họ bấm. Trung tâm gọi qua đường nội bộ sau khi đã kiểm phiên của họ (trung_tam/doi_tac.py).

Luật: mặc định không thấy. Mỗi lượt gọi kiểm lại người đó còn trong dv_dt, vai của họ, và mục đó còn chia=1. Cột trả ra khai tay từng cái, không bao giờ SELECT *.
Khách KHÔNG thấy: tên nhân viên phía mình, giờ làm, ghi chú nội bộ, lý do trả sửa nội bộ, mức vướng, ưu tiên, tiền, rủi ro, đánh giá năng lực, hạng mục chưa chia."""
import json

from . import dich_vu as dv, dv_ht as ht, dv_mkt as M, nhan
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, hom_nay, nhat_ky, one, rows

MOI = 20
COT = "h.id,h.ten,h.nhom,g.ten gd,h.tu,h.han,h.tt,h.ben,h.khach_han,h.khach_lan,h.link,h.lam_id IS NOT NULL OR h.lam_ngoai<>'' co_nguoi,h.dt_lam,h.dt_duyet,h.xong_luc,h.khach_duyet"
TU = 'FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0'


def nguoi(db, id_):
    r = one(db.execute('SELECT id,ten,chuc,vai FROM dv_dt WHERE id=? AND bo=0', (doc_int(id_, 'Người'),)))
    if not r:
        raise Loi('Bạn không còn trong danh sách phía khách của dự án này', 403)
    r['duyet'], r['lam'] = ht.VAI[r['vai']][2:]
    return r


def pham_vi(t):
    """Người duyệt chuyên môn chỉ thấy hạng mục có tên mình. Vai khác thấy mọi hạng mục đã chia."""
    if t['vai'] == 'duyet':
        return 'h.bo=0 AND h.chia=1 AND (h.dt_lam=? OR h.dt_duyet=?)', [t['id']] * 2
    return 'h.bo=0 AND h.chia=1', []


def nut(t, h):
    """Việc người này bấm được. Có tên người duyệt thì chỉ người đó, hoặc người quyết định, được duyệt."""
    ds = []
    if h['tt'] == dv.KHACH and t['duyet'] and (h['dt_duyet'] in (None, t['id']) and t['vai'] != 'duyet' or h['dt_duyet'] == t['id'] or t['vai'] == 'quyet'):
        ds += ['khach_duyet', 'khach_tra']
    if h['ben'] == 'khach' and h['tt'] == dv.LAM and t['lam'] and (h['dt_lam'] == t['id'] or t['vai'] in ('quyet', 'dau_moi')):
        ds.append('gui')
    return ds


def _tron(t, h):
    nay = hom_nay()
    han = h['khach_han'] if h['tt'] == dv.KHACH else h['han'] if h['ben'] == 'khach' and h['tt'] == dv.LAM else ''
    return {k: h[k] for k in ('id', 'ten', 'nhom', 'gd', 'tu', 'han', 'ben', 'khach_han', 'khach_lan')} | {
        'tt': 'xong' if h['tt'] == dv.XONG else 'cho_ban' if h['tt'] == dv.KHACH else 'kiem' if h['tt'] == dv.HP else 'chua' if h['ben'] == 'hp' and not h['co_nguoi'] else 'lam',
        'link': h['link'] if h['ben'] == 'khach' or h['tt'] >= dv.KHACH else '',  # bản đang làm dở không đưa ra
        'cua_toi': t['id'] in (h['dt_lam'], h['dt_duyet']), 'nut': nut(t, h), 'tre': bool(han) and han < nay, 'xong': h['xong_luc'][:10]}


def lay(db, t, id_):
    dk, a = pham_vi(t)
    h = one(db.execute(f"SELECT {COT},h.mo_ta,h.xong_khi,h.tra {TU} WHERE h.id=? AND {dk}", (doc_int(id_, 'Hạng mục'), *a)))
    if not h:
        raise Loi('Không có hạng mục này, hoặc chưa được chia cho bạn', 404)
    return h


# ---------- Xem ----------
def tong(db, t, b):
    dk, a = pham_vi(t)
    nay = hom_nay()
    so = one(db.execute(f"""SELECT COUNT(*) tong, COALESCE(SUM(h.tt=3),0) xong, COALESCE(SUM(h.tt=2),0) cho_duyet, COALESCE(SUM(h.ben='khach' AND h.tt=0),0) ben_khach,
        COALESCE(SUM(h.ben='hp' AND h.tt<2),0) ben_minh, COALESCE(SUM({ht.KHACH_TRE.format(h='h.')}),0) tre FROM dv_hm h WHERE {dk}""", (nay, *a)))
    can = rows(db.execute(f"SELECT {COT} {TU} WHERE {dk} AND (h.tt=2 OR h.ben='khach' AND h.tt=0) ORDER BY COALESCE(NULLIF(CASE WHEN h.tt=2 THEN h.khach_han ELSE h.han END,''),'9999'),h.id LIMIT 40", a))
    can = [h for h in (_tron(t, h) for h in can) if h['nut']][:12]
    sap = rows(db.execute(f"SELECT {COT} {TU} WHERE {dk} AND h.ben='hp' AND h.tt<2 AND h.han>=? AND h.han<=? ORDER BY h.han,h.id LIMIT 8", (*a, nay, cong_ngay(nay, 14))))
    gd = rows(db.execute(f'SELECT g.ten,COUNT(h.id) tong,SUM(h.tt=3) xong FROM dv_hm h JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0 WHERE {dk} GROUP BY g.id ORDER BY g.thu_tu,g.id LIMIT 20', a))
    yc, ya = _yc_dk(t)
    return {'toi': {k: t[k] for k in ('ten', 'chuc', 'vai', 'duyet', 'lam')} | {'ten_vai': ht.VAI[t['vai']][0], 'hop_dong': t['vai'] in ('quyet', 'dau_moi')}, 'ben_minh': nhan.TEN, 'khach': dv.TEN_KHACH, 'so': so, 'can': can,
            'sap': [_tron(t, h) for h in sap], 'gd': gd, 'yc_mo': db.execute(f'SELECT COUNT(*) FROM dv_yc WHERE {yc} AND tt<3', ya).fetchone()[0]}


def ds(db, t, b):
    """{q, tt: ''|cho_ban|ben_khach|ben_minh|xong, trang}"""
    dk, a = pham_vi(t)
    loc = {'': '1', 'cho_ban': 'h.tt=2', 'ben_khach': "h.ben='khach' AND h.tt=0", 'ben_minh': "h.ben='hp' AND h.tt<2", 'xong': 'h.tt=3'}.get(b.get('tt') or '')
    if loc is None:
        raise Loi('Mục lọc không hợp lệ')
    if q := chuoi(b.get('q'), 80):
        dk += ' AND instr(bo_dau(h.ten),bo_dau(?))>0'
        a.append(q)
    trang = doc_int(b.get('trang') or 1, 'Trang', 1, 10**4)
    n = db.execute(f'SELECT COUNT(*) FROM dv_hm h WHERE {dk} AND {loc}', a).fetchone()[0]
    d = rows(db.execute(f"SELECT {COT} {TU} WHERE {dk} AND {loc} ORDER BY h.tt=3,h.han='',h.han,h.id LIMIT ? OFFSET ?", (*a, MOI, (trang - 1) * MOI)))
    return {'ds': [_tron(t, h) for h in d], 'tong': n, 'trang': trang, 'moi': MOI}


def mot(db, t, b):
    h = lay(db, t, b.get('id'))
    ls = rows(db.execute("""SELECT b.viec,b.nd,b.link,b.luc,d.ten FROM dv_buoc b LEFT JOIN dv_dt d ON d.id=b.dt_id WHERE b.hm_id=? AND b.chung=1 ORDER BY b.id DESC LIMIT 100""", (h['id'],)))
    for r in ls:
        r['ai'] = r.pop('ten') or nhan.TEN
    return _tron(t, h) | {'mo_ta': h['mo_ta'], 'xong_khi': h['xong_khi'], 'tra': h['tra'] if h['ben'] == 'khach' and h['tt'] == dv.LAM else '', 'vong': ht.SO_VONG, 'lich_su': ls}


def _yc_dk(t):
    """Đội nội bộ thấy yêu cầu mình gửi. Đầu mối, người quyết định thấy mọi yêu cầu do phía khách gửi."""
    return ('bo=0 AND dt_id IS NOT NULL', []) if t['vai'] in ('quyet', 'dau_moi') else ('bo=0 AND dt_id=?', [t['id']])


def yeu_cau(db, t, b):
    dk, a = _yc_dk(t)
    trang = doc_int(b.get('trang') or 1, 'Trang', 1, 10**4)
    d = rows(db.execute(f"""SELECT y.id,y.ten,y.nd,y.link,y.mong,y.hen,y.tt,y.pham_vi,y.tra_loi,y.created,d.ten ai,(SELECT h.id FROM dv_hm h WHERE h.id=y.hm_id AND h.bo=0 AND h.chia=1) hm_id
        FROM (SELECT * FROM dv_yc WHERE {dk}) y LEFT JOIN dv_dt d ON d.id=y.dt_id ORDER BY y.tt>2,y.id DESC LIMIT ? OFFSET ?""", (*a, MOI, (trang - 1) * MOI)))
    return {'ds': d, 'tong': db.execute(f'SELECT COUNT(*) FROM dv_yc WHERE {dk}', a).fetchone()[0], 'trang': trang, 'moi': MOI, 'gui': bool(t['lam'])}


def hop_dong(db, t, b):
    """Chỉ người quyết định và đầu mối. Không có con số tiền nào."""
    if t['vai'] not in ('quyet', 'dau_moi'):
        raise Loi('Phần hợp đồng chỉ mở cho người quyết định và đầu mối', 403)
    hd = rows(db.execute('SELECT id,loai,cha_id,so,ten,tu,den,tt,link FROM dv_hd WHERE bo=0 AND chia=1 AND tt>0 ORDER BY cha_id IS NOT NULL,tu,id LIMIT 60'))
    dk = rows(db.execute("""SELECT k.id,k.hd_id,k.so,k.ten,k.nd,k.nhom,k.ben,k.chu_ky,k.han,k.sl,k.don_vi FROM dv_dk k JOIN dv_hd h ON h.id=k.hd_id AND h.bo=0 AND h.chia=1 AND h.tt>0
        WHERE k.bo=0 AND k.chia=1 AND k.id NOT IN(SELECT thay_id FROM dv_dk WHERE bo=0 AND thay_id IS NOT NULL) ORDER BY k.hd_id,k.thu_tu,k.id LIMIT 300"""))
    ky = {}
    for r in rows(db.execute(f"SELECT dk_id,ky,giao,nhan,bang FROM dv_dk_ky WHERE dk_id IN({','.join('?' * len(dk))}) ORDER BY ky DESC LIMIT 600", [k['id'] for k in dk])):
        ky.setdefault(r['dk_id'], []).append({k: r[k] for k in ('ky', 'giao', 'nhan', 'bang')} | {'ten_ky': ht.ten_ky(r['ky'])})
    return {'hd': hd, 'dk': [k | {'cac_ky': ky.get(k['id'], [])[:6], 'ten_chu_ky': ht.CHU_KY.get(k['chu_ky'], '')} for k in dk]}


def ho_so(db, t, b):
    """Phần Master Context đã chốt và đã chia. Phần đề xuất không đưa ra."""
    from . import dv_mc
    ten = {p[0]: p[1] for p in dv_mc.PHAN}
    return {'mc': [{'ten': ten.get(r['phan'], r['phan']), 'nd': r['nd'], 'ngay': r['chot_ngay']} for r in rows(db.execute("SELECT phan,nd,chot_ngay FROM dv_mc WHERE chia=1 AND tt=2 AND nd<>'' ORDER BY id"))]}


def chi_so(db, t, b):
    if t['vai'] == 'duyet':
        raise Loi('Phần chỉ số chưa mở cho vai của bạn', 403)
    from . import dv_ky
    loai = M.doc_chon(b.get('loai') or 'thang', ('tuan', 'thang', 'quy', 'nam'), 'Kỳ')
    ky = b.get('ky') or ht.ma_ky(loai, hom_nay())
    if ht.ma_ky(loai, ht.khoang(ky)[0]) != ky:
        raise Loi('Kỳ không hợp lệ')
    return {'loai': loai, 'ky': ky, 'ten_ky': ht.ten_ky(ky), 'ds': dv_ky.cho_chia(db, loai, ky)}


# ---------- Bấm ----------
def _mot_lan(db, t, b, lam):
    ma = chuoi(b.get('ma_gui'), 60)
    khoa = f"dt{t['id']}:{ma}"
    if ma and (r := db.execute('SELECT kq FROM dv_gui WHERE ma=?', (khoa,)).fetchone()):
        return json.loads(r[0])
    kq = lam()
    if ma:
        chen(db, 'dv_gui', dict(ma=khoa, kq=json.dumps(kq), luc=bay_gio()))
    return kq


def _ghi_nk(db, t, viec, ten):
    nhat_ky(db, None, viec, f"{ten}, {t['ten']} phía khách")


def buoc(db, t, b):
    """{id, viec: khach_duyet | khach_tra | gui, nd, link}. Duyệt ở đây là bằng chứng: có tên, giờ, không cần dán link."""
    h, viec, nd, link = lay(db, t, b.get('id')), b.get('viec'), chuoi(b.get('nd'), 2000), dv.doc_link(b.get('link'))
    if viec not in ('khach_duyet', 'khach_tra', 'gui') or viec not in nut(t, h):
        raise Loi('Hạng mục đã sang bước khác, hoặc bước này không thuộc phần của bạn. Tải lại để xem', 409)
    du = one(db.execute('SELECT khach_han,tre_khach,khach_lan,lan FROM dv_hm WHERE id=?', (h['id'],)))
    if viec == 'khach_tra' and len(nd) < 5:
        raise Loi('Ghi rõ cần sửa gì để bên làm hiểu đúng')
    if viec == 'gui':
        if not (link or nd):
            raise Loi('Gắn link hoặc ghi vài chữ để bên nhận biết xem ở đâu')
        d, ten = dict(tt=dv.HP, lan=du['lan'] + 1, gui_luc=bay_gio(), tra='', vuong='', vuong_luc='', **({'link': link} if link else {})), 'Gửi phần khách làm'
    elif viec == 'khach_duyet':
        d, ten = dict(tt=dv.XONG, khach_ten=t['ten'], khach_ngay=hom_nay(), xong_luc=bay_gio()) | ht.khach_tra_loi(du, False), f'{dv.TEN_KHACH} duyệt trên cổng đối tác'
    else:
        d, ten = dict(tt=dv.LAM, tra=nd, khach_ten='', khach_ngay='') | ht.khach_tra_loi(du, True), f'{dv.TEN_KHACH} yêu cầu sửa'
    dv._ghi(db, h['id'], d)
    ht.chung(db, h['id'], ten, nd, link, dt_id=t['id'])
    _ghi_nk(db, t, ten, h['ten'])
    return {}


def loi_nhan(db, t, b):
    h, nd, link = lay(db, t, b.get('id')), chuoi(b.get('nd'), 2000), dv.doc_link(b.get('link'))
    if t['vai'] == 'xem':
        raise Loi('Vai của bạn chỉ xem', 403)
    if not nd:
        raise Loi('Chưa nhập nội dung')
    ht.chung(db, h['id'], 'Trao đổi', nd, link, dt_id=t['id'])
    dv._ghi(db, h['id'], {})
    return {}


def gui_yc(db, t, b):
    if not t['lam']:
        raise Loi('Vai của bạn chưa gửi yêu cầu được. Nhờ đầu mối gửi giúp', 403)
    from . import dv_yc
    kq = {'id': dv_yc.tu_khach(db, t['id'], b)}
    _ghi_nk(db, t, 'Gửi yêu cầu', chuoi(b.get('ten'), 160))
    return kq


XEM = {'tong': tong, 'ds': ds, 'mot': mot, 'yeu_cau': yeu_cau, 'hop_dong': hop_dong, 'chi_so': chi_so, 'ho_so': ho_so}
BAM = {'buoc': buoc, 'loi': loi_nhan, 'gui_yc': gui_yc}


def goi(db, b, q):
    """POST /noi-bo/dv/cong {dt, viec, b}: cửa duy nhất cho cổng đối tác."""
    t, viec, than = nguoi(db, b.get('dt')), b.get('viec'), b.get('b') or {}
    if not isinstance(than, dict) or not isinstance(viec, str) or viec not in XEM and viec not in BAM:
        raise Loi('Không có chức năng này', 404)
    return XEM[viec](db, t, than) if viec in XEM else _mot_lan(db, t, than, lambda: BAM[viec](db, t, than))


def quyen_moi(db, b, q):
    """POST /noi-bo/dv/cong-quyen {nguoi, dt?}: người này có được quản lý cổng đối tác không, và danh sách người phía khách."""
    from . import quyen
    u = one(db.execute('SELECT role FROM users WHERE id=? AND active=1', (doc_int(b.get('nguoi'), 'Mã người'),)))
    return {'duoc': bool(u) and 'dt_moi' in quyen.cua(db, u['role']), 'ds': ht.ds_dt(db)}
