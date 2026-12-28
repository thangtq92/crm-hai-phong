"""Đối chiếu POS, phần đọc: đơn ở POS Cake (cả khoảng, hoặc đúng một đơn) và đơn trong CRM, mỗi bên một lượt, không truy vấn theo từng đơn.

Ngày của đơn là ngày tạo ở POS Cake. Đơn gọn không giữ tên, số điện thoại, địa chỉ khách.
Cách so ở dc_so.py, cách cộng ở dc_tong.py, vì sao và nên làm gì ở dc_vi_sao.py, sổ theo dõi ở dc_theo.py, nhớ kết quả và chạy nền ở dc_kho.py."""
import datetime as dt
import json
import re
from collections import namedtuple
from contextlib import closing

from .. import core, du_an
from ..core import Loi, bo_dau, cong_ngay, hom_nay, rows
from . import pancake as pc, pk_day

VUA_DOI = 120   # giây: CRM đọc POS Cake mỗi phút, đơn vừa đổi trong khoảng này là đang chờ, không phải lệch
LECH_NGAY = 4   # đơn CRM có thể ghi ngày khác POS Cake vài ngày: tìm thêm hai đầu khoảng trước khi nói là thiếu
TIM_LE = 20     # số đơn tối đa đọc lẻ từng đơn
CHUA_RO = 'Chưa đọc được'
CHUA_KIP = 'CRM chưa kịp kiểm đơn này ở POS Cake. Chọn khoảng ngày ngắn hơn'
O_DON = """o.id, o.created, o.status, o.total, o.subtotal, o.discount, o.ship, o.so_luong, o.ma_vd, o.nguon, o.user_id, o.customer_id, o.uu_dai_ct, p.tt viec_tt, p.viec, p.loi viec_loi, p.sinh,
    q.da_tra, q.cod, q.quang_cao, g.tong giu_tong, g.ship giu_ship"""
KEM_DON = 'LEFT JOIN pos_day p ON p.order_id=o.id LEFT JOIN don_pos q ON q.order_id=o.id LEFT JOIN pos_giu g ON g.order_id=o.id'
Mon = namedtuple('Mon', 'ma ten mau size tang sl gia tra tach')  # một món đã quy về cách ghi của CRM. ma: '' chưa ghép, '-' CRM không theo dõi. tach: tách ra từ dòng gõ gộp nhiều mã


# ---------- POS Cake ----------
def _unix(ngay):
    return int(dt.datetime.fromisoformat(ngay).replace(tzinfo=pc.VN).timestamp())


def rut(n):
    """Phần cần để so, từ đơn của pancake.doc_don."""
    return dict(ma=n['ma'], so=n['so'], ngay=n['tao'][:10], tt=n['tt'], tt_goc=n['tt_goc'], tong=n['tong'], ship=n['ship'], ma_vd=n['ma_vd'], so_mon=sum(d['so_luong'] for d in n['dong']), cap_nhat=n['cap_nhat'],
                custom=n['custom'], co_sdt=bool(n['sdt']), loi='', dong=n['dong'], tien_hang=n['tien_hang'], giam=n['giam'], tra_truoc=n['tra'], thu_ho=n['cod'], mo_tien=n['lech'], nv=n['nv'], nv_ten=n['nv_ten'], qc=n['quang_cao'])


def gon(o, tien_te):
    """Như rut, từ đơn thô. Đơn đọc hỏng vẫn có mặt, kèm lý do."""
    ma, so = str(o.get('system_id') or ''), str(o.get('id') or '')
    try:
        return {**rut(pc.doc_don(o, tien_te)), 'ma': ma, 'so': so}
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        try:
            ngay = pc.gio_vn(o['inserted_at'])[:10]
        except (ValueError, KeyError, TypeError):
            ngay = ''
        return dict(ma=ma, so=so, ngay=ngay, tt=CHUA_RO, tt_goc=-1, tong=0, ship=0, ma_vd='', so_mon=0, cap_nhat='', custom='', co_sdt=False, loi=str(e) if isinstance(e, pc.KhongNhan) else pc.LOI_LA, dong=[], tien_hang=0, giam=0,
                    tra_truoc=0, thu_ho=0, mo_tien=False, nv='', nv_ten='', qc='')


def doc_khoang(goi, ch, tu, den, bao=lambda da, tong: None):
    """{system_id: đơn gọn} của mọi đơn tạo từ ngày tu tới hết ngày den, kể cả đơn đã xóa. Thiếu so với tổng thì báo lỗi, không trả bản thiếu."""
    for _ in range(2):
        co, trang, dau = {}, 1, None
        while trang <= 1000:
            d = goi.get(f"/shops/{ch['shop']}/orders", page_size=pc.MOI_TRANG, page_number=trang, updateStatus='inserted_at', startDateTime=_unix(tu), endDateTime=_unix(cong_ngay(den, 1)) - 1,
                        option_sort='inserted_at_asc', include_removed=1)
            ds = d.get('data')
            if not isinstance(ds, list) or d.get('total_entries') is None:
                raise pc.LoiPancake('POS Cake trả về danh sách đơn không đọc được')
            tong, so_trang = pc.so(d['total_entries']), pc.so(d.get('total_pages'))
            dau = tong if dau is None else dau
            co.update({str(o.get('system_id') or ''): gon(o, ch['tien_te']) for o in ds if isinstance(o, dict)})
            bao(len(co), max(tong, len(co)))
            if trang >= so_trang or not ds:
                break
            trang += 1
        if len(co) >= min(dau, tong):  # đơn mới vào trong lúc đọc nằm ở cuối, không làm xô trang
            return {ma: {**n, 'ngay': n['ngay'] or tu} for ma, n in co.items() if tu <= (n['ngay'] or tu) <= den}
    raise pc.LoiPancake('POS Cake trả về thiếu đơn so với tổng số nên CRM không so, để khỏi báo sai')


def doc_mot(goi, ch, ma, so=''):
    """Đúng một đơn theo system_id, đọc lẻ. None nếu POS Cake không có đơn này."""
    try:
        return gon(pk_day._doc(goi, {'shop': ch['shop'], 'ma': ma, 'so': so})[1], ch['tien_te'])
    except pc.LoiPancake as e:
        if e.khoa or e.tam:
            raise
        return None


def tim_vang(goi, ch, tu, den, vang, pos):
    """Đơn đã nối, CRM ghi ngày trong khoảng mà lượt đọc không thấy: tìm ở mấy ngày hai bên, rồi đọc lẻ. Thấy trong khoảng thì thêm vào pos.
    Trả {id đơn CRM: '' nếu POS Cake không có, None nếu nằm ở ngày khác, hoặc lời báo chưa kiểm được}."""
    quanh = doc_khoang(goi, ch, cong_ngay(tu, -LECH_NGAY), cong_ngay(tu, -1))
    if den < hom_nay():
        quanh.update(doc_khoang(goi, ch, cong_ngay(den, 1), min(cong_ngay(den, LECH_NGAY), hom_nay())))
    kq, le = {}, 0
    with closing(core._noi(core.DB_PATH, bo_dem=2)) as db:  # kết nối riêng: chờ mạng không giữ lượt đọc chung
        for o in vang:
            if o['ma_ngoai'] in quanh:
                kq[o['id']] = None
                continue
            le += 1
            if le > TIM_LE:
                kq[o['id']] = CHUA_KIP
                continue
            try:
                n = pk_day.doc_pos(goi, db, o['id'])
            except pc.LoiPancake as e:
                if e.khoa or e.tam:
                    raise
                kq[o['id']] = ''
                continue
            except Loi:  # vừa bị gỡ nối trong lúc đang so
                kq[o['id']] = None
                continue
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                kq[o['id']] = str(e) if isinstance(e, pc.KhongNhan) else pc.LOI_LA
                continue
            kq[o['id']] = None
            if tu <= n['tao'][:10] <= den and n['ma'] == o['ma_ngoai']:  # vừa lên trong lúc đang đọc
                pos[n['ma']] = rut(n)
    return kq


# ---------- CRM ----------
def theo_ma(db, shop, ma):
    """{system_id: dòng sổ nối kèm đơn CRM}."""
    return {r['ma_ngoai']: r for r in rows(db.execute(f"""SELECT d.ma_ngoai, d.so, d.loi noi_loi, d.cap_nhat, d.luc noi_luc, {O_DON} FROM json_each(?) j JOIN nguon_don d ON d.nguon=? AND d.shop=? AND d.ma_ngoai=j.value
        LEFT JOIN orders o ON o.id=d.order_id {KEM_DON}""", (json.dumps(list(ma)), pc.NGUON, shop)))}


def theo_custom(db, pos):
    """{mã CRM gửi kèm: đơn CRM}: đơn đã tới POS Cake mà CRM chưa kịp nối."""
    return {r['custom']: r for r in rows(db.execute(f"""SELECT c.custom, '' cap_nhat, '' noi_loi, '' noi_luc, {O_DON} FROM json_each(?) j JOIN pos_day c ON c.custom=j.value JOIN orders o ON o.id=c.order_id {KEM_DON}""",
                                                    (json.dumps([n['custom'] for n in pos.values() if n['custom']]),)))}


def trong_ky(db, shop, tu, den):
    """Đơn CRM ghi ngày tạo trong khoảng, kèm sổ nối với cửa hàng này."""
    return rows(db.execute(f"""SELECT d.ma_ngoai, d.so, d.loi noi_loi, d.cap_nhat, d.luc noi_luc, {O_DON} FROM orders o LEFT JOIN nguon_don d ON d.order_id=o.id AND d.nguon=? AND d.shop=?
        {KEM_DON} WHERE o.created>=? AND o.created<? ORDER BY o.id""", (pc.NGUON, shop, tu, cong_ngay(den, 1))))


def don_crm(db, shop, oid):
    """Như trong_ky, cho đúng một đơn. [] nếu không còn đơn này."""
    return rows(db.execute(f"""SELECT d.ma_ngoai, d.so, d.loi noi_loi, d.cap_nhat, d.luc noi_luc, {O_DON} FROM orders o LEFT JOIN nguon_don d ON d.order_id=o.id AND d.nguon=? AND d.shop=? {KEM_DON} WHERE o.id=?""", (pc.NGUON, shop, oid)))


def mon_crm(db, ids):
    """{id đơn: [Mon]} theo don_dong."""
    kq = {}
    for r in db.execute("""SELECT d.order_id, d.ma, COALESCE(NULLIF(s.ngan,''),NULLIF(s.ten,''),d.ma) ten, d.mau_sac, d.size, d.tang, d.so_luong, d.gia, d.tra FROM json_each(?) j JOIN don_dong d ON d.order_id=j.value
            LEFT JOIN san_pham s ON s.ma=d.ma ORDER BY d.order_id, d.id""", (json.dumps(list(ids)),)):
        kq.setdefault(r[0], []).append(Mon(r['ma'], r['ten'], r['mau_sac'], r['size'], int(r['tang']), r['so_luong'], r['gia'], r['tra'], False))
    return kq


def sua_sau(db, r):
    """Lúc sửa đơn gần nhất trong lịch sử CRM, sau lần chép từ POS Cake về. '' nếu không có."""
    luc = ((r['goc'] or {}).get('o') or {}).get('noi_luc')
    if not luc or not r['kh']:
        return ''
    o = db.execute("SELECT MAX(created) FROM activities WHERE customer_id=? AND created>? AND type='don' AND (content LIKE ? OR content LIKE ?) AND content NOT LIKE '%theo POS Cake%'", (r['kh'], luc, f"Đơn #{r['id']}:%", f"Đơn #{r['id']} %")).fetchone()
    return o[0] or ''


# ---------- Món ở POS Cake, quy về cách ghi của CRM ----------
def chuan_mon(db, ds):
    """Thêm n['mon'] = [Mon] cho từng đơn POS Cake, đúng như lúc CRM ghi đơn (pancake._ghi_dong). Nạp danh mục một lần;
    chỉ dòng gõ gộp nhiều mã hoặc chưa ghép mới phải tra riêng, mỗi kiểu dòng một lần."""
    ds = [n for n in ds if 'mon' not in n]
    dong, luat, la, bt = [d for n in ds for d in n['dong']], du_an.luat(), {}, du_an.D['bien_the']
    noi = dict(db.execute("SELECT ma_ngoai, ma FROM json_each(?) j JOIN sp_ngoai s ON s.nguon=? AND s.ma_ngoai=j.value WHERE s.ma<>''", (json.dumps(list({d['ma_ngoai'] for d in dong})), pc.NGUON)).fetchall())
    sp = {r['ma']: r for r in db.execute("SELECT ma, COALESCE(NULLIF(ngan,''),NULLIF(ten,''),ma) ten, mau_sac, size FROM san_pham")} if dong else {}

    def that(d):
        ma = noi.get(d['ma_ngoai'])
        if ma and (ma == pc.KHONG_THEO or d['mau_sac'] or d['size'] or not luat.tach_ngoai(d['ten'])):
            return [(ma, d)]
        k = d['ma_ngoai'], d['ten'], tuple(d['ma']), d['mau_sac'], d['size'], d['gia'], d['so_luong'], d['tra'], d['tang']
        if k not in la:
            la[k] = pc.dong_that(db, {'dong': [d]})
        return la[k]

    def chuan(ma, loai, v):
        if ma in ('', pc.KHONG_THEO):
            return v
        return luat.chuan_bien_the(loai, v, json.loads((sp[ma][loai] if ma in sp else '') or '[]')) if v and loai in bt else ''
    for n in ds:
        n['mon'] = [Mon(ma, sp[ma]['ten'] if ma in sp else d['ten'], chuan(ma, 'mau_sac', d['mau_sac']), chuan(ma, 'size', d['size']), int(d['tang']), d['so_luong'], d['gia'], min(d['tra'], d['so_luong']), isinstance(d['ma'], str))
                    for d0 in n['dong'] for ma, d in that(d0)]


def cua(n, noi, custom):
    """Đơn CRM của đơn POS Cake n, None nếu chưa có."""
    r = noi.get(n['ma'])
    return r if r and r['id'] else custom.get(n['custom']) if n['custom'] else None


def dem_mon(db, pos, noi, custom):
    """Người bán gõ nhiều mã vào một dòng thì CRM tách thành từng món: đếm lại như lúc CRM ghi đơn, để không báo khác số món nhầm."""
    ds = [n for n in pos.values() if n.get('dong') and (o := cua(n, noi, custom)) and n['so_mon'] != o['so_luong']]
    chuan_mon(db, ds)
    for n in ds:
        n['so_mon'] = sum(m.sl for m in n['mon'])


def khoa_mon(m):
    return m.ma, bo_dau(m.mau), bo_dau(m.size), m.tang


def che(s):
    """Lời lỗi, lý do người dùng gõ có thể kèm số điện thoại."""
    return re.sub(r'(?<!\d)(?:\+?84|0)\d{8,10}(?!\d)', '(số)', s or '')
