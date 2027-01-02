"""Phần chỉ POS Cake có của một đơn, dọn lại cho người chăm khách và quản lý đọc: khách đến từ đâu, chọn gói nào, giao tới đâu, ai bán."""
import json
import re

from . import du_an
from .core import bo_dau, cong_ngay, hom_nay, one, rows
from .doanh_so import CHUA_LEN, DE_SO  # noqa: F401  các nơi khác lấy từ đây
from .nguon import pancake as pc, pk_hanh_trinh as ht

# Đang trên đường mà khách chưa nhận được, hoặc đang quay về: cần gọi ngay. Hãng đang đi giao lại thì chưa cần
GIAO_VUONG = "(o.status='Đang giao' AND (o.buoc_giao IN('van_de','ve') OR EXISTS(SELECT 1 FROM don_pos p WHERE p.order_id=o.id AND (p.loi_giao<>'' AND p.giao_lai=0 OR p.tt_goc=4))))"

# Bước của đơn Chờ giao ở POS Cake, trước khi hãng lấy hàng. Mã lạ gom vào BUOC_KHAC để tổng các bước luôn bằng số đơn Chờ giao có ở POS Cake
BUOC = {0: 'Mới', 17: 'Chờ xác nhận', 11: 'Chờ hàng', 12: 'Chờ in', 13: 'Đã in', 20: 'Đã đặt hàng', 1: 'Đã xác nhận', 8: 'Đang đóng', 9: 'Chờ hãng lấy'}
BUOC_KHAC, DUNG_LAU = 'khac', 2  # từ số ngày này ở yên một bước thì nhắc
_BUOC_LA = f"p.tt_goc NOT IN({','.join(map(str, BUOC))})"
LOC_BUOC = {f'buoc_{k}': f"(o.status='Chờ giao' AND EXISTS(SELECT 1 FROM don_pos p WHERE p.order_id=o.id AND {dk}))" for k, dk in [*((k, f'p.tt_goc={k}') for k in BUOC), (BUOC_KHAC, _BUOC_LA)]}
HOI_CAO = (2, 20)  # hoàn từ 2 đơn và từ 20%: tô vàng để ý, chưa tới mức xin cọc
HAY_HOAN = (2, 40)  # hoàn từ số phần trăm này trở lên thì nhắc; từ số đơn này nữa thì là hay hoàn, gợi ý xin cọc
# Đơn chưa gửi của số từng hoàn hoặc bị POS Cake cảnh báo: cùng cách tính với nhan_hoan
SO_HOAN = f"""(o.status='Chờ giao' AND (EXISTS(SELECT 1 FROM customers kh JOIN pos_sdt p ON p.sdt=kh.phone WHERE kh.id=o.customer_id AND p.canh_bao>0)
    OR COALESCE((SELECT s.hoan>0 AND s.hoan*100>={HAY_HOAN[1]}*(s.nhan+s.hoan) FROM (
        SELECT 1 uu, p.nhan nhan, p.hoan hoan FROM customers kh JOIN pos_sdt p ON p.sdt=kh.phone WHERE kh.id=o.customer_id
        UNION ALL SELECT 0, COALESCE(SUM(k.status='Giao thành công'),0), COALESCE(SUM(k.status='Hoàn hàng'),0) FROM orders k WHERE k.customer_id=o.customer_id AND k.loai<>'Đổi') s
        ORDER BY (s.uu AND s.nhan+s.hoan>0) DESC LIMIT 1),0)))"""

KENH = (('Facebook', ('facebook', 'fb', 'instagram')), ('Google', ('google', 'gg', 'youtube')), ('TikTok', ('tiktok', 'tt')), ('Zalo', ('zalo',)))
_O_FORM = re.compile(r'([A-Za-z][\w ]{0,40}?)\s*:\s*(.*)')
_BO = ('order id', 'order_id', 'phone', 'phone_number', 'name', 'full_name')  # đã có ở ô riêng của đơn


def co():
    return 'pancake' in (du_an.D.get('ket_noi') or {})


def tach_ghi_chu(s):
    """Trang bán hàng tự ghi mọi ô của form vào ghi chú đơn, mỗi dòng một ô 'khóa: giá trị'. Tách ra, trả (phần tách được, chữ người thật ghi).
    Ghi chú không có dòng link thì không phải của form: giữ nguyên."""
    s = s or ''
    if not re.search(r'(?m)^\s*link\s*:\s*https?://', s):
        return {}, s
    dat, con, chon = {}, [], []
    for d in s.splitlines():
        d = d.strip().rstrip(',').strip()
        m = _O_FORM.fullmatch(d)
        k, v = (m[1].lower(), m[2].strip()) if m else ('', d)
        if not v:
            continue
        if k == 'link':
            if re.match(r'https?://', v):  # chữ khách gõ, không nhận kiểu đường dẫn khác
                dat['trang'] = re.split(r'[?#\s]', v)[0]
        elif k in ('address', 'full_address'):
            dat['dia_chi'] = v
        elif k in _BO:
            continue
        elif m and re.fullmatch(r'[a-z]+(_[a-z]+)*_\d+', k):  # ô khách chọn: checkbox_group_1, radio_input_2
            chon.append(re.sub(r'\s+', ' ', v.strip('[]')).strip())
        else:
            con.append(d)
    if any(chon):
        dat['chon'] = ', '.join(c for c in chon if c)
    return dat, '\n'.join(con)


def kenh(utm):
    tu = re.split(r'[^a-z0-9]+', bo_dau(utm))
    return next((ten for ten, ds in KENH if any(t in ds for t in tu)), utm)


def kem(db, ds, ca_doi=False, du=False, canh=True):
    """Gắn d['pos'] vào từng đơn POS Cake và bỏ phần máy ghi khỏi ghi chú. ca_doi: người xem được cả đội thì thấy thêm phí vận chuyển. du: kèm cả hành trình, cho hộp một đơn. canh=False: bỏ cảnh báo số từng hoàn, vì phần đó hỏi dữ liệu từng khách một."""
    if not ds or not co():
        return
    them = {r['order_id']: r for r in rows(db.execute(f"""SELECT p.*, COALESCE(json_extract(c.du_lieu,'$.nv_ten'),'') nv FROM json_each(?) i JOIN don_pos p ON p.order_id=i.value
        LEFT JOIN nguon_cho c ON c.nguon='{pc.NGUON}' AND c.shop=p.shop AND c.ma_ngoai=p.ma""", (json.dumps([d['id'] for d in ds]),)))}
    cho = [d for d in ds if canh and d.get('status') == pc.CHO and d.get('customer_id')]
    so = dict(db.execute('SELECT id, phone FROM customers WHERE id IN(SELECT value FROM json_each(?))', (json.dumps([d['customer_id'] for d in cho]),)).fetchall()) if cho else {}
    hoan = _nhan_hoan_lo(db, so) if so else {}
    for d in cho:
        r = hoan.get(d['customer_id'])
        if r and r['canh_bao']:
            d['so_hoan'] = r
    for d in ds:
        p = them.get(d['id'])
        if not p:
            continue
        dat, gon = tach_ghi_chu(d['note'])
        if gon != d['note']:  # ô sửa đơn cần đủ chữ gốc
            d['note_goc'], d['note'] = d['note'], gon
        d['pos'] = {k: p[k] for k in ('tt_goc', 'tinh', 'page', 'nguon', 'kho', 'utm_camp', 'utm_noi_dung', 'marketer', 'gui_luc', 've_luc', 'hoan_luc', 'lan_giao', 'loi_giao', 'ly_do_hoan', 'nv', 'hang_chu', 'hang_noi', 'hang_luc', 'buu_ta', 'buu_ta_sdt', 'hut_luc', 'hut_ly_do', 'giao_lai', 'buoc_luc')}
        d['pos'].update(hang_tt=ht.HANG_TT.get(p['hang_tt'], ''), buoc=BUOC.get(p['tt_goc'], '') if d['status'] == pc.CHO else '')
        if du:
            d['pos']['hanh_trinh'] = [dict(luc=e[0], chu=e[1], noi=e[2]) for e in json.loads(p['hanh_trinh'])]
        d['pos'].update(dat=dat, the=json.loads(p['the'] or '[]'), kenh=kenh(p['utm_nguon']), de_so=int(not d['hang'] and (d['status'] == pc.HUY or d['status'] == pc.CHO and not d['total'])), **({'phi_vc': p['phi_vc']} if ca_doi else {}))


def lich_mua(db, cid):
    """Khách này từng đặt, nhận, hoàn mấy lần. Lượt để lại số không tính là đơn."""
    return one(db.execute(f"""SELECT COUNT(*) tong, COALESCE(SUM(status='Giao thành công'),0) nhan, COALESCE(SUM(status='Hoàn hàng'),0) hoan, COALESCE(SUM(status='Hủy đơn'),0) huy
        FROM orders o WHERE customer_id=? AND loai<>'Đổi' AND NOT {CHUA_LEN}""", (cid,)))


def dem_buoc(db, dk, a, nhom):
    """Đơn Chờ giao có ở POS Cake đang nằm ở bước nào, mọi ngày. dk, a: điều kiện trên sổ đơn o, customers c. nhom: các nhóm nhãn của đơn Chờ giao (don_so). Bước không có đơn thì không trả."""
    noi = ' JOIN customers c ON c.id=o.customer_id' if any('c.' in d for d in dk) else ''
    so = {}
    for r in db.execute(f"""SELECT p.tt_goc ma, COUNT(*) so, SUM(p.buoc_luc<>'' AND p.buoc_luc<?) lau FROM don_so o JOIN don_pos p ON p.order_id=o.id{noi}
            WHERE o.nhom IN(SELECT value FROM json_each(?)) AND {' AND '.join(dk)} GROUP BY p.tt_goc""", [cong_ngay(hom_nay(), 1 - DUNG_LAU), json.dumps(nhom), *a]):
        g = so.setdefault(r['ma'] if r['ma'] in BUOC else BUOC_KHAC, [0, 0])
        g[0] += r['so']
        g[1] += r['lau']
    return [dict(ma=k, ten=BUOC.get(k, 'Bước khác'), so=so[k][0], lau=so[k][1]) for k in (*BUOC, BUOC_KHAC) if k in so]


def nhan_hoan(db, sdt, cid=None, moi=None):
    """Số này đã nhận, hoàn mấy đơn. Lấy số của POS Cake; POS Cake chưa biết số này thì mới nhắc theo đơn trong CRM và nói rõ.
    moi: số vừa hỏi POS Cake, dùng thay số đã lưu. canh_bao: 0 không, 1 từng hoàn, 2 hay hoàn hoặc POS Cake cảnh báo (pos_canh)."""
    p = moi or (one(db.execute('SELECT nhan, hoan, canh_bao FROM pos_sdt WHERE sdt=?', (sdt,))) if sdt else None)
    if sdt and not cid:
        cid = (db.execute('SELECT id FROM customers WHERE phone=?', (sdt,)).fetchone() or [None])[0]
    return xet_hoan(p, lich_mua(db, cid) if cid else None)


def _nhan_hoan_lo(db, so):
    """{khách: như nhan_hoan} cho cả trang, hỏi kho hai câu dù trang dài bao nhiêu. so: {khách: số điện thoại}."""
    pos = {r['sdt']: r for r in db.execute('SELECT sdt, nhan, hoan, canh_bao FROM pos_sdt WHERE sdt IN(SELECT value FROM json_each(?))', (json.dumps([s for s in so.values() if s]),))}
    crm = {r['customer_id']: r for r in db.execute(f"""SELECT customer_id, SUM(status='Giao thành công') nhan, SUM(status='Hoàn hàng') hoan FROM orders o
        WHERE customer_id IN(SELECT value FROM json_each(?)) AND loai<>'Đổi' AND NOT {CHUA_LEN} GROUP BY customer_id""", (json.dumps(list(so)),))}
    return {k: xet_hoan(pos.get(s), crm.get(k)) for k, s in so.items()}


def phan_tram(so, tong):
    """Phần trăm tròn số, nửa thì lên (12,5 thành 13); None khi chưa có đơn nào."""
    return int(so * 100 / tong + .5) if tong else None


def ty_le(db, cids):
    """{khách: tỷ lệ hoàn} như cột ở POS Cake, để hiện ở mọi nơi có số điện thoại. Chỉ lấy số của POS Cake, không trộn số CRM đếm. POS Cake chưa ghi đơn nào nhận hay hoàn thì không có mặt, không báo 0%.
    tl: phần trăm, None khi chỉ có cảnh báo của POS Cake. muc: 0 bình thường, 1 để ý, 2 cao. nguon: 'sdt' POS Cake đếm theo số điện thoại, 'shop' POS Cake đếm riêng cửa hàng này."""
    if not cids or not co():
        return {}
    kq = {}
    for r in db.execute('SELECT c.id, p.nhan, p.hoan, p.canh_bao, p.gop FROM customers c JOIN pos_sdt p ON p.sdt=c.phone WHERE c.id IN(SELECT value FROM json_each(?))', (json.dumps(list(cids)),)):
        x = xet_hoan(r, None)
        if x:
            tong = x['nhan'] + x['hoan']
            kq[r['id']] = dict(nhan=x['nhan'], hoan=x['hoan'], tl=phan_tram(x['hoan'], tong), pos_canh=x['pos_canh'], nguon='sdt' if r['gop'] else 'shop',
                               muc=max(x['canh_bao'], int(x['hoan'] >= HOI_CAO[0] and x['hoan'] * 100 >= HOI_CAO[1] * tong)))
    return kq


def xet_hoan(p, m):
    """p: số POS Cake biết (nhan, hoan, canh_bao), m: số CRM đếm (nhan, hoan), chỉ dùng khi POS Cake chưa biết đơn nào; None là không có."""
    ds = [dict(nhan=r['nhan'], hoan=r['hoan'], nguon=ten) for r, ten in ((p, 'POS Cake'), (m, 'CRM')) if r and r['nhan'] + r['hoan']]
    canh = int(bool(p and p['canh_bao']))
    if not ds and not canh:
        return None
    kq = ds[0] if ds else dict(nhan=0, hoan=0, nguon='POS Cake')
    tung = kq['hoan'] and kq['hoan'] * 100 >= HAY_HOAN[1] * (kq['nhan'] + kq['hoan'])
    return {**kq, 'pos_canh': canh, 'canh_bao': 2 if canh or tung and kq['hoan'] >= HAY_HOAN[0] else int(bool(tung))}
