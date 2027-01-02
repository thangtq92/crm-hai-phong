"""Tiền của đối tác giới thiệu: ghi khoản đã thu, hoàn tiền, duyệt, đánh dấu đã trả, bảng cho kế toán. CRM chỉ ghi sổ, KHÔNG chuyển tiền.

    hoa hồng  = tiền trước VAT x tỷ lệ
    thuế      = hoa hồng x tỷ lệ khấu trừ
    thực nhận = hoa hồng - thuế
Mỗi phép nhân làm tròn tới đồng, từ nửa đồng thì lên. Tính bằng số nguyên, không qua số lẻ. Tỷ lệ lấy theo ngày thu và chép vào khoản lúc ghi.
Hoàn tiền: tính lại hoa hồng, thuế trên phần còn giữ theo tỷ lệ của khoản gốc rồi ghi phần chênh, nên hoàn nhiều lần tới hết thì tổng về đúng 0."""
import re

from . import gioi_thieu as G, nen
from .gioi_thieu import doc_ngay, ma_loc, so_trang
from .nen import Loi, bay_gio, chen, chuoi, ghi, hom_nay, nhat_ky, one, rows, so_nguyen
from .ns_nen import xlsx

LOAI = {'moi': 'Ký mới', 'gia_han': 'Gia hạn', 'hoan': 'Hoàn tiền'}
TT = {'cho': 'Chờ duyệt', 'duyet': 'Đã duyệt', 'tra': 'Đã trả'}
KHONG = 'Không tính'  # thu sau ngày chấm dứt hợp đồng
TOI_DA = 100_000_000_000  # đồng, chặn gõ thừa số 0
BUOC = {'duyet': ('cho', 'duyet', 'Duyệt hoa hồng giới thiệu'), 'bo_duyet': ('duyet', 'cho', 'Bỏ duyệt hoa hồng giới thiệu'), 'tra': ('duyet', 'tra', 'Ghi đã trả hoa hồng giới thiệu'), 'bo_tra': ('tra', 'duyet', 'Bỏ ghi đã trả hoa hồng giới thiệu')}
TONG = "COUNT(*) khoan,COALESCE(SUM(n.truoc_vat),0) doanh_so,COALESCE(SUM(n.hoa_hong),0) hoa_hong,COALESCE(SUM(n.thue),0) thue,COALESCE(SUM(n.thuc_nhan),0) thuc_nhan,COALESCE(SUM(CASE WHEN n.tt='tra' THEN n.thuc_nhan END),0) da_tra"
DA_HOAN = 'COALESCE((SELECT SUM(h.{0}) FROM gt_khoan h WHERE h.goc_id=n.id),0)'
DONG_XUAT = 20_000


def nhan(tien, phan_van):
    """tien x tỷ lệ, tròn tới đồng, nửa đồng thì lên. tien không âm."""
    return (tien * phan_van + G.VAN // 2) // G.VAN


def tinh(truoc_vat, ty_le, ty_thue):
    hh = nhan(truoc_vat, ty_le)
    thue = nhan(hh, ty_thue)
    return {'hoa_hong': hh, 'thue': thue, 'thuc_nhan': hh - thue}


def _dong(v, ten, it=0):
    if type(v) is not int or not it <= v <= TOI_DA:
        raise Loi(f'{ten} phải là số nguyên đồng' + (', lớn hơn 0' if it else ''))
    return v


def _vn(ngay):
    return f'{ngay[8:]}/{ngay[5:7]}/{ngay[:4]}'


def _ngay_thu(v, ten='Ngày thu'):
    ngay = doc_ngay(v, ten)
    if ngay > hom_nay():
        raise Loi(f'{ten} chưa tới. Chỉ ghi khi đã có tiền thật')
    return ngay


def _ma_gui(b):
    ma = b.get('ma_gui')
    if not isinstance(ma, str) or not re.fullmatch(r'[\w-]{6,60}', ma):
        raise Loi('Mở lại hộp nhập rồi thử lại')
    return ma


def _trung_lan(d, ma, khach_id, loai):
    """Bấm Lưu hai lần, mạng gửi lại: trả khoản đã ghi thay vì ghi thêm."""
    cu = one(d.execute('SELECT id,khach_id,loai FROM gt_khoan WHERE ma_gui=?', (ma,)))
    if cu and (cu['khach_id'], cu['loai']) != (khach_id, loai):
        raise Loi('Mở lại hộp nhập rồi thử lại', 409)
    return cu and cu['id']


def xem_truoc(d, q):
    """Số sẽ ghi nếu bấm Lưu, để hộp nhập hiện trước."""
    loai, ngay = q.get('loai'), _ngay_thu(q.get('ngay'))
    if loai not in ('moi', 'gia_han'):
        raise Loi('Chọn ký mới hoặc gia hạn')
    m = G.muc(d, ngay)
    return {'ty_le': m[loai], 'ty_thue': m['thue']} | tinh(_dong(so_nguyen(q.get('truoc_vat'), 'Tiền trước VAT'), 'Tiền trước VAT', 1), m[loai], m['thue'])


def ghi_thu(uid, b):
    """{khach_id, loai: moi|gia_han, ngay, truoc_vat, vat, so_ct, ghi_chu, ma_gui} -> id."""
    loai, ngay, ma = b.get('loai'), _ngay_thu(b.get('ngay')), _ma_gui(b)
    if loai not in ('moi', 'gia_han'):
        raise Loi('Chọn ký mới hoặc gia hạn')
    tv, vat, so_ct = _dong(b.get('truoc_vat'), 'Tiền trước VAT', 1), _dong(b.get('vat'), 'VAT'), chuoi(b.get('so_ct'), 60).upper()
    if vat > tv:
        raise Loi('VAT lớn hơn tiền trước VAT, xem lại hai ô')
    if not so_ct:
        raise Loi('Nhập số phiếu thu hoặc số hóa đơn, để không ghi trùng')
    with ghi() as d:
        k = G.mot_khach(d, b.get('khach_id'))
        if cu := _trung_lan(d, ma, k['id'], loai):
            return cu
        con = f"n.truoc_vat+{DA_HOAN.format('truoc_vat')}>0"  # khoản đã hoàn hết thì coi như chưa có, ghi lại được
        if d.execute(f"SELECT 1 FROM gt_khoan n WHERE n.so_ct=? AND n.loai<>'hoan' AND {con}", (so_ct,)).fetchone():
            raise Loi('Số phiếu thu, hóa đơn này đã ghi rồi', 409)
        ky = one(d.execute(f"SELECT n.ngay FROM gt_khoan n WHERE n.khach_id=? AND n.loai='moi' AND {con}", (k['id'],)))
        if loai == 'moi' and ky:
            raise Loi('Khách này đã có khoản ký mới. Lần thu sau ghi là gia hạn', 409)
        if loai == 'gia_han' and not (ky and ky['ngay'] <= ngay):
            raise Loi('Chưa có khoản ký mới trước ngày này. Ghi khoản ký mới trước', 409)
        p = G.mot_dt(d, k['dt_id'])
        if G.co_hieu_luc(p['tt_hd'], p['ngay_het'], ngay) is False and p['tt_hd'] == 'cham_dut':
            raise Loi(f"Hợp đồng của {p['ten']} đã chấm dứt ngày {_vn(p['ngay_het'])}. Khoản thu sau ngày đó không tính hoa hồng", 409)
        m = G.muc(d, ngay)
        o = tinh(tv, m[loai], m['thue'])
        id_ = chen(d, 'gt_khoan', dict(khach_id=k['id'], dt_id=k['dt_id'], loai=loai, ngay=ngay, truoc_vat=tv, vat=vat, ty_le=m[loai], ty_thue=m['thue'], **o, so_ct=so_ct, ghi_chu=chuoi(b.get('ghi_chu'), 300), ma_gui=ma, boi=uid, tao=bay_gio()))
        nhat_ky(uid, 'Ghi khoản thu của khách giới thiệu', f"Khoản số {id_}, {LOAI[loai].lower()}, trước VAT {tv}đ, hoa hồng {o['hoa_hong']}đ")
    return id_


def ghi_hoan(uid, b):
    """{id: khoản gốc, ngay, truoc_vat, vat, so_ct, ghi_chu: lý do, ma_gui} -> id khoản âm. Khoản gốc giữ nguyên."""
    ngay, ma, ly_do, so_ct = _ngay_thu(b.get('ngay'), 'Ngày hoàn'), _ma_gui(b), chuoi(b.get('ghi_chu'), 300), chuoi(b.get('so_ct'), 60).upper()
    tv, vat = _dong(b.get('truoc_vat'), 'Tiền hoàn trước VAT', 1), _dong(b.get('vat'), 'VAT hoàn')
    if not ly_do:
        raise Loi('Ghi lý do hoàn tiền hoặc hủy')
    with ghi() as d:
        g = one(d.execute(f"SELECT n.*,{','.join(DA_HOAN.format(c) + ' da_' + c for c in ('truoc_vat', 'vat', 'hoa_hong', 'thue'))} FROM gt_khoan n WHERE n.id=? AND n.loai<>'hoan'", (so_nguyen(b.get('id'), 'Khoản'),)))
        if not g:
            raise Loi('Không có khoản này', 404)
        if cu := _trung_lan(d, ma, g['khach_id'], 'hoan'):
            return cu
        if ngay < g['ngay']:
            raise Loi('Ngày hoàn trước ngày thu')
        if d.execute('SELECT 1 FROM gt_khoan WHERE goc_id=? AND ((?<>\'\' AND so_ct=?) OR (so_ct=? AND ngay=? AND truoc_vat=?))', (g['id'], so_ct, so_ct, so_ct, ngay, -tv)).fetchone():
            raise Loi('Lần hoàn này đã ghi rồi', 409)
        con, con_vat = g['truoc_vat'] + g['da_truoc_vat'], g['vat'] + g['da_vat']
        if tv > con or vat > con_vat:
            raise Loi(f'Chỉ còn hoàn được {con}đ trước VAT và {con_vat}đ VAT')
        moi = tinh(con - tv, g['ty_le'], g['ty_thue'])
        hh, thue = moi['hoa_hong'] - g['hoa_hong'] - g['da_hoa_hong'], moi['thue'] - g['thue'] - g['da_thue']
        id_ = chen(d, 'gt_khoan', dict(khach_id=g['khach_id'], dt_id=g['dt_id'], loai='hoan', goc_id=g['id'], ngay=ngay, truoc_vat=-tv, vat=-vat, ty_le=g['ty_le'], ty_thue=g['ty_thue'], hoa_hong=hh, thue=thue, thuc_nhan=hh - thue,
                                       so_ct=so_ct, ghi_chu=ly_do, ma_gui=ma, boi=uid, tao=bay_gio()))
        nhat_ky(uid, 'Ghi hoàn tiền của khách giới thiệu', f"Khoản số {id_}, hoàn cho khoản số {g['id']}, trước VAT {-tv}đ, hoa hồng {hh}đ")
    return id_


def doi_tt(uid, b):
    """{ids, viec: duyet|bo_duyet|tra|bo_tra, ngay: ngày trả, chac}. Cả lượt cùng xong hoặc cùng không. chac: câu cảnh báo ở lời 409 khi bỏ ghi đã trả, xem _thanh_khong_tinh."""
    ids, viec = b.get('ids'), b.get('viec')
    if not isinstance(ids, list) or not 0 < len(ids) <= 200 or not isinstance(viec, str) or viec not in BUOC:
        raise Loi('Chọn từ 1 đến 200 khoản')
    ids, (tu, toi, ten) = sorted({so_nguyen(i, 'Khoản') for i in ids}), BUOC[viec]
    hoi = ','.join('?' * len(ids))
    with ghi() as d:
        ds = rows(d.execute(f'SELECT n.id,n.dt_id,n.ngay,n.tt,n.thuc_nhan,n.boi,n.duyet_boi,p.ten,p.so_hd,p.tt_hd,p.ngay_het,{G.NGAY_GOC} ngay_goc FROM gt_khoan n JOIN gt_dt p ON p.id=n.dt_id WHERE n.id IN({hoi})', ids))
        if len(ds) != len(ids):
            raise Loi('Có khoản không còn trong danh sách, tải lại màn', 404)
        if any(k['tt'] != tu for k in ds):
            raise Loi(f'Chỉ làm được với khoản đang ở bước {TT[tu]}. Tải lại màn rồi chọn lại', 409)
        mot_minh = viec == 'tra' and _xet_hai_nguoi(d, uid, ds)
        _xet_hd(viec, ds)
        o = {'tt': toi} | {'duyet': {'duyet_luc': bay_gio(), 'duyet_boi': uid}, 'bo_duyet': {'duyet_luc': '', 'duyet_boi': None}, 'bo_tra': {'tra_ngay': '', 'tra_boi': None}, 'tra': {}}[viec]
        if viec == 'tra':
            o |= {'tra_ngay': _ngay_tra(d, ds, ids, hoi, b), 'tra_boi': uid}
        d.execute(f"UPDATE gt_khoan SET {','.join(c + '=?' for c in o)} WHERE id IN({hoi})", [*o.values(), *ids])
        mat = _thanh_khong_tinh(d, ids, hoi, b.get('chac')) if viec == 'bo_tra' else []
        nhat_ky(uid, ten, f"{len(ids)} khoản, thực nhận {sum(k['thuc_nhan'] for k in ds)}đ" + (f", ngày {o['tra_ngay']}" if viec == 'tra' else '') + f". Số: {', '.join(map(str, ids))}"
                + (f". Người ghi hoặc duyệt tự ghi đã trả khoản {', '.join(map(str, mot_minh))} vì không còn Chủ hệ thống nào khác chưa ghi, chưa duyệt khoản đó" if mot_minh else '')
                + (f". Thành Không tính: {', '.join(map(str, mat))}" if mat else ''))
    return {'so': len(ids), 'thuc_nhan': sum(k['thuc_nhan'] for k in ds)}


def _thanh_khong_tinh(d, ids, hoi, chac):
    """Gọi sau khi đã ghi, trong cùng giao dịch: khoản nào vừa mất dấu đã trả mà thu sau ngày chấm dứt thì thành Không tính, kể cả khoản hoàn của nó.
    Không ghi đã trả lại được nên phải xác nhận: chac là đúng câu cảnh báo người bấm vừa đọc. Chưa có, hoặc câu đã khác, thì bỏ cả lượt và trả câu lúc này."""
    ds = rows(d.execute(f'SELECT n.id,n.thuc_nhan,p.ten,p.ngay_het FROM gt_khoan n JOIN gt_dt p ON p.id=n.dt_id WHERE (n.id IN({hoi}) OR n.goc_id IN({hoi})) AND {G.KHONG_TINH} ORDER BY n.id', (*ids, *ids)))
    if ds:
        so, tien = ', '.join(str(k['id']) for k in ds[:10]) + (f' và {len(ds) - 10} khoản khác' if len(ds) > 10 else ''), f"{sum(k['thuc_nhan'] for k in ds):,}".replace(',', '.')
        ben = '; '.join(sorted({f"{k['ten']} chấm dứt hợp đồng ngày {_vn(k['ngay_het'])}" for k in ds}))
        cau = f'Khoản số {so} thu sau ngày đối tác chấm dứt hợp đồng ({ben}). Bỏ ghi đã trả thì thành Không tính: {tien}đ thôi nằm trong Đã trả, và không ghi đã trả lại được nữa'
        if chac != cau:
            raise Loi(cau, 409)
    return [k['id'] for k in ds]


def nguoi_tra(d):
    """{id: tên} những người ghi được đã trả: Chủ hệ thống đang hoạt động."""
    return {r['id']: r['ten'] for r in d.execute("SELECT id,ten FROM tai_khoan WHERE vai_he_thong='chu' AND hoat_dong=1 ORDER BY ten,id")}


def cho_nguoi_khac(uid, k, nguoi):
    """Tên những người phải ghi đã trả khoản k thay uid; [] thì uid tự ghi được. Người ghi hoặc duyệt khoản không tự ghi đã trả khi còn người chưa dính tới khoản đó.
    Khoản hoàn là số âm, chỉ làm giảm tiền chi, lại bắt buộc trả cùng lượt khoản gốc, nên không xét riêng."""
    dinh = {k['boi'], k['duyet_boi']}
    return [t for i, t in nguoi.items() if i not in dinh] if uid in dinh and k['thuc_nhan'] > 0 else []


def _xet_hai_nguoi(d, uid, ds):
    """Chặn tự trả khoản của mình. Trả số các khoản phải cho tự làm vì không còn ai khác, để ghi nhật ký."""
    nguoi = nguoi_tra(d)
    for k in ds:
        if ai := cho_nguoi_khac(uid, k, nguoi):
            raise Loi(f"Khoản số {k['id']} do bạn ghi hoặc duyệt nên cần người khác ghi đã trả: {', '.join(ai[:5])}", 403)
    return [k['id'] for k in ds if uid in (k['boi'], k['duyet_boi']) and k['thuc_nhan'] > 0]


def _xet_hd(viec, ds):
    """Duyệt: hợp đồng phải bao được khoản. Trả: chỉ chặn khoản thu sau ngày chấm dứt. Khoản thu trước ngày chấm dứt vẫn duyệt, vẫn trả."""
    for k in ds if viec in ('duyet', 'tra') else ():
        co = G.co_hieu_luc(k['tt_hd'], k['ngay_het'], k['ngay_goc'])
        if k['tt_hd'] == 'cham_dut' and co is False:
            raise Loi(f"Khoản số {k['id']} thu sau ngày {k['ten']} chấm dứt hợp đồng ({_vn(k['ngay_het'])}) nên không tính. Bỏ chọn khoản này", 409)
        if viec == 'duyet' and co is None:
            raise Loi(f"Hợp đồng của {k['ten']} đã chấm dứt mà chưa ghi ngày. Sửa hồ sơ đối tác, điền ngày chấm dứt rồi duyệt", 409)
        if viec == 'duyet' and not co:
            raise Loi(f"Hợp đồng của {k['ten']} chưa có hiệu lực nên chưa duyệt được", 409)


def _ngay_tra(d, ds, ids, hoi, b):
    ngay = _ngay_thu(b.get('ngay'), 'Ngày trả')
    if ngay < max(k['ngay'] for k in ds):
        raise Loi('Ngày trả trước ngày thu tiền')
    if sot := d.execute(f"SELECT goc_id FROM gt_khoan WHERE goc_id IN({hoi}) AND tt<>'tra' AND id NOT IN({hoi}) LIMIT 1", (*ids, *ids)).fetchone():
        raise Loi(f'Khoản số {sot[0]} có hoàn tiền chưa trừ. Duyệt khoản hoàn rồi chọn cùng lượt', 409)
    cong, ten = {}, {}
    for k in ds:  # cộng theo mã: hai đối tác trùng tên vẫn là hai người
        cong[k['dt_id']] = cong.get(k['dt_id'], 0) + k['thuc_nhan']
        ten[k['dt_id']] = k['ten'] + (f", hợp đồng {k['so_hd']}," if k['so_hd'] else '')
    if am := next((ten[i] for i, v in cong.items() if v < 0), None):
        raise Loi(f'Tổng của {am} đang âm. Để khoản hoàn lại, trừ vào lần trả sau', 409)
    return ngay


# ---------- Đọc ----------
def thang_dung(v):
    if v and not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', v):
        raise Loi('Tháng chưa đúng')
    return v or ''


def _loc(q):
    """(điều kiện, tham số). theo=tra: xếp vào tháng trả tiền thay vì tháng thu."""
    thang, dt, khach, tt = thang_dung(q.get('thang')), ma_loc(q, 'dt', 'Đối tác'), ma_loc(q, 'khach', 'Khách'), q.get('tt') or ''
    if tt and tt not in TT or q.get('theo', 'thu') not in ('thu', 'tra'):
        raise Loi('Ô lọc chưa đúng')
    cot = 'n.tra_ngay' if q.get('theo') == 'tra' else 'n.ngay'
    dk = [(f'{cot} BETWEEN ? AND ?', (thang + '-01', thang + '-31'))] if thang else [("n.tt='tra'", ())] if q.get('theo') == 'tra' else []
    dk += [(c, (v,)) for c, v in (('n.dt_id=?', dt), ('n.khach_id=?', khach), ('n.tt=?', tt)) if v]
    return ' AND '.join(c for c, _ in dk) or '1', [v for _, t in dk for v in t]


def tong(d, dk='1', ts=()):
    """khong_tinh: thực nhận của các khoản thu sau ngày chấm dứt hợp đồng, không nằm trong con_lai."""
    o = one(d.execute(f'SELECT {TONG} FROM gt_khoan n WHERE {dk}', ts))
    kt = d.execute(f'SELECT COALESCE(SUM(n.thuc_nhan),0) FROM gt_khoan n WHERE ({dk}) AND {G.KHONG_TINH}', ts).fetchone()[0]
    return o | {'khong_tinh': kt, 'con_lai': o['thuc_nhan'] - o['da_tra'] - kt}


def ds_khoan(d, q, uid=0):
    """?trang=&thang=&theo=&dt=&khach=&tt= . con, con_vat: phần còn hoàn được của khoản gốc. cho_ai: khoản Đã duyệt mà người xem không tự ghi đã trả được thì là tên những người ghi được."""
    trang, (dk, ts) = so_trang(q), _loc(q)
    t = tong(d, dk, ts)
    ds = rows(d.execute(f"""SELECT n.id,n.khach_id,n.dt_id,n.loai,n.goc_id,n.ngay,n.truoc_vat,n.vat,n.ty_le,n.ty_thue,n.hoa_hong,n.thue,n.thuc_nhan,n.so_ct,n.ghi_chu,n.tt,n.tra_ngay,n.boi,n.duyet_boi,k.ten khach,p.ten dt,{G.KHONG_TINH} khong_tinh,
      n.truoc_vat+{DA_HOAN.format('truoc_vat')} con,n.vat+{DA_HOAN.format('vat')} con_vat FROM gt_khoan n JOIN gt_khach k ON k.id=n.khach_id JOIN gt_dt p ON p.id=n.dt_id WHERE {dk} ORDER BY n.ngay DESC,n.id DESC LIMIT ? OFFSET ?""", (*ts, G.MOI, (trang - 1) * G.MOI)))
    nguoi = nguoi_tra(d)
    return {'moi': G.MOI, 'trang': trang, 'tong': t['khoan'], 'so': t, 'ds': [{c: v for c, v in k.items() if c not in ('boi', 'duyet_boi')} | {'cho_ai': cho_nguoi_khac(uid, k, nguoi) if k['tt'] == 'duyet' else [], 'ten_loai': LOAI[k['loai']], 'ten_tt': KHONG if k['khong_tinh'] else TT[k['tt']]} for k in ds]}


def bang_thang(d, q):
    """Tệp Excel cho kế toán. gom=1: mỗi đối tác một dòng, mọi cột chỉ cộng khoản được tính, khoản Không tính có cột riêng ở cuối; không thì mỗi khoản một dòng."""
    thang, theo, gom = thang_dung(q.get('thang')), q.get('theo') or 'thu', q.get('gom') == '1'
    if not thang:
        raise Loi('Chọn tháng')
    dk, ts = _loc({'thang': thang, 'theo': theo})
    ten = f"Hoa hồng giới thiệu {thang[5:]}-{thang[:4]} theo ngày {'trả' if theo == 'tra' else 'thu'}"
    if gom:
        cong = ','.join(f'COALESCE(SUM(CASE WHEN n.kt=0 THEN n.{c} END),0)' for c in ('truoc_vat', 'hoa_hong', 'thue', 'thuc_nhan'))
        ds = d.execute(f"""SELECT p.ten,p.so_hd,p.ngay_ky,SUM(n.kt=0),{cong},COALESCE(SUM(CASE WHEN n.tt='tra' THEN n.thuc_nhan END),0),COALESCE(SUM(CASE WHEN n.kt=1 THEN n.thuc_nhan END),0),SUM(n.kt) so_kt
          FROM (SELECT n.*,{G.KHONG_TINH} kt FROM gt_khoan n WHERE {dk}) n JOIN gt_dt p ON p.id=n.dt_id GROUP BY p.id ORDER BY p.ten,p.id LIMIT ?""", (*ts, DONG_XUAT)).fetchall()
        n = 10 if any(r['so_kt'] for r in ds) else 9  # cột Không tính chỉ có khi tháng đó có khoản như vậy
        return xlsx(ten, [['Đối tác', 'Số hợp đồng', 'Ngày ký', 'Số khoản', 'Doanh số trước VAT', 'Hoa hồng', 'Thuế khấu trừ', 'Thực nhận', 'Đã trả', KHONG + ', đã loại khỏi các cột trước'][:n], *(list(r)[:n] for r in ds)], (28, 18, 12, 10, 20, 16, 16, 16, 16, 34)[:n])
    ds = d.execute(f"""SELECT n.id,p.ten,p.so_hd,k.ten,n.loai,n.goc_id,n.ngay,n.so_ct,n.truoc_vat,n.vat,n.ty_le,n.hoa_hong,n.ty_thue,n.thue,n.thuc_nhan,n.tt,n.tra_ngay,n.ghi_chu,{G.KHONG_TINH}
      FROM gt_khoan n JOIN gt_khach k ON k.id=n.khach_id JOIN gt_dt p ON p.id=n.dt_id WHERE {dk} ORDER BY p.ten,p.id,n.ngay,n.id LIMIT ?""", (*ts, DONG_XUAT)).fetchall()
    dau = ['Khoản số', 'Đối tác', 'Số hợp đồng', 'Khách', 'Loại', 'Hoàn cho khoản', 'Ngày thu', 'Số phiếu, hóa đơn', 'Trước VAT', 'VAT', 'Tỷ lệ %', 'Hoa hồng', 'Thuế %', 'Thuế khấu trừ', 'Thực nhận', 'Tình trạng', 'Ngày trả', 'Ghi chú']
    return xlsx(ten + ' chi tiết', [dau, *([*r[:4], LOAI[r[4]], *r[5:10], r[10] / 100, r[11], r[12] / 100, *r[13:15], KHONG if r[18] else TT[r[15]], *r[16:18]] for r in ds)], (10, 26, 16, 26, 11, 12, 12, 18, 16, 14, 9, 16, 9, 16, 16, 12, 12, 30))


def da_ghi(d):
    """Các tháng có khoản thu hoặc có trả tiền, mới nhất trước."""
    return [r[0] for r in d.execute("SELECT substr(ngay,1,7) t FROM gt_khoan UNION SELECT substr(tra_ngay,1,7) FROM gt_khoan WHERE tra_ngay<>'' ORDER BY t DESC LIMIT 60")]
