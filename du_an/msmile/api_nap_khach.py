"""Nạp khách và đơn cũ từ tệp khach-hang-da-lam-sach.xlsx. Chạy lại nhiều lần không nhân đôi.

Trong API việc đọc tệp làm ngoài khóa, chỉ lúc ghi mới giữ khóa. Từ dòng lệnh: nap(db, đường dẫn hoặc bytes, uid) rồi tự commit."""
import json
import re
from collections import Counter, defaultdict
from statistics import median_low

from crm import core, rules
from crm.core import Loi, bo_dau, chen, chuan_sdt, chuoi, hom_nay, ngay_vn, ngoai_khoa, nhat_ky, route, rows, sua, tien
from crm.nguon import pk_gop

from . import gop, hang, san_pham
from .doc_xlsx import CHU_HONG, HONG, mo, ngay, so

TAB = {'kh': 'Khách hàng CRM', 'don': 'Đơn hàng', 'tn': 'Khách tiềm năng', 'vip': 'Khách chỉ có ở tab VIP'}
CAN_COT = {'kh': ('Mã KH', 'SĐT', 'Số đơn chốt', 'Tổng doanh thu'), 'don': ('Mã đơn', 'SĐT', 'Trạng thái đơn', 'Doanh thu'),
           'tn': ('Mã KH', 'SĐT'), 'vip': ('Mã KH', 'SĐT')}
O_SO = ('Doanh thu', 'Số bộ', 'Số lần mua (tab VIP)', 'Tổng DT mua (tab VIP)', 'Số đơn chốt', 'Tổng doanh thu', 'Số bộ đã mua', 'Số đơn hoàn')
NHOM = {'kh': 'don_cu', 'tn': 'tiem_nang', 'vip': 'vip'}
TT = {'Đã chốt': 'Giao thành công', 'Đang xử lý giao': 'Đang giao', 'Đã hoàn': 'Hoàn hàng', 'Hủy': 'Hủy đơn', 'Đổi/Gửi lại': 'Giao thành công'}
CHOT = ('Giao thành công', 'Đang giao', 'Hoàn hàng')  # đơn Bán ở các bước này là "đơn chốt" theo cách đếm của tệp
THIEU_SDT, SAI_SDT = 'Đơn thiếu số điện thoại', 'Đơn sai số điện thoại'
DA_CO = 'Đơn đã có trong CRM'
SAI_KH, DA_XOA = 'Khách thiếu hoặc sai số điện thoại', 'Khách đã xóa trong CRM'
DON_CU = '(đơn cũ)'


# ---------- Đọc tệp (không đụng dữ liệu) ----------
def doc(nguon):
    """Đọc bốn tab. Trả {kh, tn, vip, don: [dict theo tên cột], tab: {tên: số dòng}, canh_bao: [chữ]}."""
    kq = {'tab': {}, 'canh_bao': []}
    try:
        with mo(nguon) as s:
            for k, ten in TAB.items():
                that = s.tim_tab(ten)
                if not that and k in ('kh', 'don'):
                    raise Loi(f'Tệp không có tab "{ten}"')
                if not that:
                    kq['canh_bao'].append(f'Tệp không có tab "{ten}", bỏ qua phần này')
                kq[k] = list(s.bang(that, *CAN_COT[k])) if that else []
                if that:
                    kq['tab'][ten] = len(kq[k])
    except HONG:
        raise Loi(CHU_HONG)
    for k, ten in TAB.items():  # soi số trước, để báo đúng dòng thay vì hỏng lúc ghi
        for r in kq[k]:
            for c in O_SO:
                try:
                    so(r.get(c))
                except Loi as e:
                    raise Loi(f'Tab "{ten}", dòng {r["_dong"]}, cột "{c}". {e.msg}')
    return kq


core.LON |= {'/api/nap_khach/xem', '/api/nap_khach/luu'}


def _so(v):
    return int(round(so(v)))


def _o(r, cot, dai=500):
    v = chuoi(r.get(cot), dai)
    return '' if v.startswith('#') else v  # #N/A, #REF!


def _ngay_ky(don):
    """{kỳ: ngày giữa của các đơn có ngày trong kỳ đó}, để đoán ngày cho đơn thiếu ngày."""
    d = defaultdict(list)
    for r in don:
        if '' < ngay(r.get('Ngày')) <= hom_nay():
            d[_o(r, 'Kỳ')].append(ngay(r['Ngày']))
    return {k: median_low(v) for k, v in d.items()}


def _mon(r, tong, gia_bo):
    """Các món của đơn và ghi chú cần kiểm. Trả ([{ma, mau_sac, size, so_luong}], chữ)."""
    goc, bo = _o(r, 'Nội dung đặt gốc'), _so(r.get('Số bộ'))
    mon = [m for m in hang.doc_noi_dung(goc) if m['ma']]
    if not mon:
        ma = hang.ds_ma(_o(r, 'Mã SP'))
        if not ma:
            return [], 'Chưa rõ mã hàng'
        mau = [m for m in map(hang.chuan_mau, _o(r, 'Màu').split(',')) if m] or ['']
        size = [z for z in map(hang.chuan_size, _o(r, 'Size').split(',')) if z] or ['']
        n = max(bo, len(ma), len(mau))
        gop = Counter((ma[i % len(ma)], mau[i % len(mau)], size[i % len(size)]) for i in range(n))
        mon = [dict(ma=a, mau_sac=b, size=c, so_luong=sl) for (a, b, c), sl in gop.items()]
        return mon, '' if n == 1 else 'Ghép mã, màu, size theo cột, chưa chắc đúng cặp'
    n = sum(m['so_luong'] for m in mon)
    if not bo or n == bo:
        return mon, ''
    # "2X (BD393XTM)": đọc ra 1 bộ, tệp ghi 2 và số tiền cũng cỡ 2 bộ thì nhân lên. Có hàng thu về thì không đoán
    if bo > n and bo % n == 0 and gia_bo and round(tong / gia_bo) == bo and 'THU' not in bo_dau(goc).upper():
        return [m | {'so_luong': m['so_luong'] * (bo // n)} for m in mon], ''
    return mon, f'Số bộ: tệp ghi {bo}, đọc từ nội dung được {n}'


def phan_don(tep):
    """Tách các dòng tab Đơn hàng. Trả (đơn cần tạo, lời tư vấn cần ghi, bỏ qua {lý do: số}, [{ma_don, dong, ly_do}])."""
    don, tu_van, bo, bo_ds, thay = [], [], Counter(), [], set()
    ky = _ngay_ky(tep['don'])
    sdt_ma = {_o(r, 'Mã KH'): chuan_sdt(r.get('SĐT')) for k in NHOM for r in tep[k]}
    gia_1 = [_so(r.get('Doanh thu')) for r in tep['don'] if _o(r, 'Trạng thái đơn') == 'Đã chốt' and _so(r.get('Số bộ')) == 1 and _so(r.get('Doanh thu'))]
    gia_bo = median_low(gia_1) if gia_1 else 0

    def loai(r, ly_do):
        bo[ly_do] += 1
        bo_ds.append(dict(ma_don=_o(r, 'Mã đơn', 40), dong=r['_dong'], ly_do=ly_do, trang_thai=_o(r, 'Trạng thái đơn', 40), tien=_so(r.get('Doanh thu'))))

    for r in tep['don']:
        tt, ma = _o(r, 'Trạng thái đơn'), _o(r, 'Mã đơn', 40)
        sdt = chuan_sdt(r.get('SĐT')) or sdt_ma.get(_o(r, 'Mã KH'), '')
        if tt == 'Trùng/không tính':
            loai(r, 'Đơn tệp đã ghi là trùng, không tính')
        elif tt not in TT and tt != 'Tư vấn':
            loai(r, 'Trạng thái đơn lạ')
        elif not ma:
            loai(r, 'Đơn thiếu mã đơn')
        elif ma in thay:
            loai(r, 'Mã đơn lặp lại trong tệp')
        elif not sdt:
            loai(r, SAI_SDT if _o(r, 'SĐT') else THIEU_SDT)
        else:
            d, kiem = ngay(r.get('Ngày')), [_o(r, 'Cần kiểm tra')]
            if not d or d > hom_nay():
                kiem.append('Ngày ước theo kỳ, tệp ' + ('ghi ngày chưa tới' if d else 'không có ngày'))
                d = ky.get(_o(r, 'Kỳ'))
                if not d:
                    loai(r, 'Đơn không rõ ngày')
                    continue
            thay.add(ma)
            noi, tong = _o(r, 'Nội dung đặt gốc', 1000), _so(r.get('Doanh thu'))
            chung = dict(ma=ma, sdt=sdt, ngay=d, noi=noi, page=_o(r, 'Kênh/Page'), sale=_o(r, 'Sale', 80), ghi=_o(r, 'Ghi chú', 1000))
            if tt == 'Tư vấn':
                tu_van.append(chung)
                continue
            mon, ly_do = _mon(r, tong, gia_bo)
            kiem += [ly_do, 'Đơn đổi có mã đơn hoàn' if tt == 'Đổi/Gửi lại' and _o(r, 'Mã đơn hoàn') else '']
            don.append(chung | dict(
                mon=mon, so_bo=sum(m['so_luong'] for m in mon) if mon else _so(r.get('Số bộ')), tong=tong, tt=TT[tt], doi=tt == 'Đổi/Gửi lại',
                ten=_o(r, 'Họ tên', 120), dia_chi=_o(r, 'Địa chỉ giao'), kiem='; '.join(k for k in kiem if k), xac_nhan=_o(r, 'Xác nhận gốc', 200),
                thu_ve=hang.doc_thu_ve(noi) if tt == 'Đổi/Gửi lại' else [], ma_hoan=_o(r, 'Mã đơn hoàn', 60)))
    don.sort(key=lambda d: (d['ngay'], d['doi'], d['ma']))  # id tăng theo ngày; đơn đổi đứng sau đơn bán cùng ngày
    return don, tu_van, bo, bo_ds


# ---------- Khách ----------
def _nguon(page):
    return 'Facebook Ads' if page.lower().startswith('page') else 'Zalo' if page == 'Zalo' else 'Khác' if page else ''


def _tien_vip(v):
    n = _so(v)
    return n * 1000 if 0 < n < 100_000 else n  # tab VIP lẫn hai cách ghi: 613 = 613.000đ


def _khach(k, r):
    """Một dòng của tab khách -> các cột customers có dữ liệu."""
    page = lambda cot: hang.chuan_page(r[cot]) if _o(r, cot) else ''  # noqa: E731
    size = [z for z in map(hang.chuan_size, _o(r, 'Size').split(',')) if z]
    ghi = [_o(r, 'Ghi chú Sale', 1500)]
    d = dict(ma_kh=_o(r, 'Mã KH', 40) or None, name=_o(r, 'Họ tên', 120), area=_o(r, 'Tỉnh/TP mới (sau sáp nhập)', 200) or _o(r, 'Tỉnh/TP', 200),
             dia_chi=_o(r, 'Địa chỉ'), size=size[0] if size else '', mau_thich=json.dumps(mau) if (mau := hang.khoa_mau(_o(r, 'Màu hay mua', 200).split(','))) else '', page=page('Kênh/Page gần nhất'),
             page_dau=page('Kênh/Page đầu tiên'), sale_cu=_o(r, 'Sale gần nhất', 80), canh_bao=_o(r, 'Cảnh báo', 300),
             sdt_phu=_o(r, 'SĐT phụ', 40), ten_khac=_o(r, 'Tên khác', 300))
    d['source'] = _nguon(d['page'] or d['page_dau'])
    if k == 'kh':
        d['cskh_cu'] = _o(r, 'Sale CSKH (tab VIP)', 80)
        nhan = _o(r, 'Nhắn tin CSKH (tab VIP)', 100)
        ghi.append(nhan and f'Nhắn tin CSKH trước đây: {nhan}')
    elif k == 'tn':
        tinh = _o(r, 'Tình trạng tư vấn', 200)
        mau = _o(r, 'Mẫu quan tâm', 200)
        d['ma_quan_tam'] = ', '.join(hang.ds_ma(mau)) or mau
        ghi += [tinh and f'Tình trạng tư vấn cũ: {tinh}', mau and f'Mẫu đã hỏi: {mau}']
        if 'đắt' in tinh.lower():
            d['lost_reason'] = 'Giá cao'
    else:
        lan, t = _so(r.get('Số lần mua (tab VIP)')), _tien_vip(r.get('Tổng DT mua (tab VIP)'))
        nhan = _o(r, 'Tình trạng nhắn tin', 100)
        d.update(sale_cu=_o(r, 'Sale', 80), cskh_cu=_o(r, 'Sale CSKH', 80))
        ghi += [f"Tab VIP ghi {lan} lần mua, tổng {tien(t)} (ô gốc: {_o(r, 'Tổng DT mua (tab VIP)', 40)}). Không thấy đơn, cần hỏi lại",
                nhan and f'Nhắn tin CSKH trước đây: {nhan}']
    d['note'] = '\n'.join(g for g in ghi if g)
    return {c: v for c, v in d.items() if v}


def _tt_tiem_nang(r):
    t = bo_dau(r.get('Tình trạng tư vấn'))
    return 'Đã liên hệ' if 'dang tu van' in t or not re.search(r'khong nghe|khong goi dc|tat may', t) else 'Không nghe máy'


def _cung_nguoi(db, c, r, p):
    """Mã KH khớp mà số khác: khách đổi số trong CRM, hay tệp mới đánh lại mã? Chỉ nhận khi đơn cũ mang đúng số trong tệp, hoặc trùng tên."""
    don = db.execute('SELECT SUM(phone=?) FROM orders WHERE customer_id=? AND cu=1', (p, c['id'])).fetchone()[0]
    return bool(don) if don is not None else bool(_o(r, 'Họ tên')) and bo_dau(c['name']) == bo_dau(_o(r, 'Họ tên'))


def _nap_khach(db, tep, don, kq):
    """Thêm khách mới, điền ô trống cho khách đã có. Trả ({sdt: id}, {id: (tab, dòng)} của khách mới)."""
    co = {c['phone']: c for c in rows(db.execute('SELECT * FROM customers'))}
    theo_ma = {c['ma_kh']: c for c in co.values() if c['ma_kh']}
    chan = {r['phone'] for r in db.execute('SELECT phone FROM chan_so')}
    dau = {}
    for d in don:  # đã xếp theo ngày: lần đầu gặp là đơn sớm nhất
        dau.setdefault(d['sdt'], d['ngay'])
    som, tim, moi = min(dau.values(), default=hom_nay()), {}, {}
    for k, nhom in NHOM.items():
        for r in tep[k]:
            p = chuan_sdt(r.get('SĐT'))
            if not p:
                kq['bo_qua'][SAI_KH] += 1
                continue
            d, c = _khach(k, r), co.get(p)
            trung_ma = theo_ma.get(d.get('ma_kh'))
            if not c and trung_ma and _cung_nguoi(db, trung_ma, r, p):
                c = trung_ma
            if trung_ma and trung_ma is not c:
                d.pop('ma_kh')
                kq['trung_ma'] += 1
            if c:
                tim[p] = c['id']
                them = {x: v for x, v in d.items() if c[x] in ('', '[]', None)}
                if k == 'kh' and c['nhom_nap'] in ('vip', 'tiem_nang'):  # tệp mới đã thấy đơn của khách này
                    them.update(nhom_nap='don_cu', xac_minh=0)
                if them:
                    sua(db, 'customers', c['id'], them)
                    c.update(them)
                    kq['them']['khach_dien_them'] += 1
                continue
            if p in tep.get('_da_thay', ()):  # lần trước đã nạp mà nay không còn: có người đã xóa trong CRM
                kq['bo_qua'][DA_XOA] += 1
                continue
            tao = min(ngay(r.get('Ngày mua đầu')) or ngay(r.get('Ngày liên hệ gần nhất')) or dau.get(p) or som, hom_nay())
            cuoi = min(max(tao, ngay(r.get('Ngày mua gần nhất'))), hom_nay())
            d.update(name=d.get('name') or 'Khách ' + p[-4:], phone=p, nhom_nap=nhom, trong_kho=1, created=tao + 'T00:00:00', updated=cuoi + 'T00:00:00')
            if k == 'vip':
                lan = _so(r.get('Số lần mua (tab VIP)'))
                d.update(xac_minh=1, so_don_mua=lan, tien_mua=_tien_vip(r.get('Tổng DT mua (tab VIP)')))
                d['hang'] = gop.hang_khach(lan, d['tien_mua'])
            if p in chan:
                d.update(dnc=1, consent='Từ chối', dong_luc=d['updated'])  # nạp từ tệp: chưa có lý do dừng
            cid = chen(db, 'customers', d)
            co[p] = {**dict.fromkeys(('ma_kh', *KHACH_COT)), **d, 'id': cid}
            if d.get('ma_kh'):
                theo_ma[d['ma_kh']] = co[p]
            tim[p], moi[cid] = cid, (k, r)
            kq['them'][{'kh': 'khach', 'tn': 'tiem_nang', 'vip': 'vip'}[k]] += 1
    return tim, moi


KHACH_COT = ('name', 'area', 'dia_chi', 'size', 'mau_thich', 'ma_quan_tam', 'page', 'page_dau', 'source', 'sale_cu', 'cskh_cu', 'canh_bao',
             'sdt_phu', 'ten_khac', 'note', 'lost_reason', 'nhom_nap')


# ---------- Đơn ----------
def _don_pos(db, cid, d):
    """(đơn lấy từ POS Cake chính là dòng d của tệp, đơn có vẻ giống): cùng khách hoặc cùng số người nhận, lệch không quá 3 ngày. Cùng cách xét với pk_gop.tim."""
    mon = {}
    for m in d['mon']:
        mon[m['ma']] = mon.get(m['ma'], 0) + m['so_luong']
    hop, nghi, huy = [], [], d['tt'] == 'Hủy đơn'
    for o in db.execute("""SELECT id,total,ship,subtotal,discount,status,ABS(julianday(substr(created,1,10))-julianday(?)) lech FROM orders
            WHERE id IN(SELECT id FROM orders WHERE customer_id=? UNION SELECT id FROM orders WHERE phone=? AND nguon<>'') AND nguon<>'' AND ma_don_cu IS NULL AND lech<=?""", (d['ngay'], cid, d['sdt'], pk_gop.LECH_NGAY)):
        cua = pk_gop.mon_cua(db, o['id'])
        diem = pk_gop.diem(d['tong'], mon, (o['total'], o['total'] - o['ship'], o['subtotal'] - o['discount']), cua)
        if diem and (o['status'] == 'Hủy đơn') == huy:
            hop.append((-diem, o['lech'], o['id']))
        elif (d['tt'] == 'Đang giao' if o['status'] == 'Hủy đơn' else not huy) and (diem or not mon or not cua or set(mon) & set(cua)):
            nghi.append((o['lech'], o['id']))
    return min(hop)[2] if hop else None, min(nghi)[1] if nghi and not hop else None


def _nap_don(db, don, tim, uid, kq):
    """Tạo đơn chưa có. Trả tập id khách có đơn mới."""
    co = {r['ma_don_cu']: r['customer_id'] for r in db.execute('SELECT ma_don_cu,customer_id FROM orders WHERE ma_don_cu IS NOT NULL')}
    khach, doi = set(), []
    for d in don:
        cid = tim.get(d['sdt'])
        if d['ma'] in co:
            kq['bo_qua'][DA_CO if co[d['ma']] == cid else 'Mã đơn trùng với đơn của khách khác trong CRM'] += 1
            continue
        if not cid:
            kq['bo_qua']['Đơn không tìm thấy khách trong các tab khách'] += 1
            continue
        pos, nghi = _don_pos(db, cid, d)
        if pos:  # đơn này đã về từ POS Cake: giữ một bản, chỉ ghi thêm mã đơn cũ và sale
            db.execute("UPDATE orders SET ma_don_cu=?, sale_cu=CASE WHEN sale_cu='' THEN ? ELSE sale_cu END WHERE id=?", (d['ma'], d['sale'], pos))
            kq['bo_qua']['Đơn đã có từ POS Cake'] += 1
            continue
        xong, giao = d['tt'] != 'Đang giao', d['tt'] == 'Giao thành công'
        ghi = [d['noi'], d['ghi'], d['doi'] and d['xac_nhan'], d['ma_hoan'] and f"Mã đơn hoàn: {d['ma_hoan']}"]
        oid = chen(db, 'orders', dict(
            customer_id=cid, created_by=uid, so_luong=d['so_bo'], hang=hang.mo_ta(d['mon']) or d['noi'][:200], loai='Đổi' if d['doi'] else 'Bán',
            ma_don_cu=d['ma'], page=hang.chuan_page(d['page']), sale_cu=d['sale'], can_kiem=d['kiem'], subtotal=d['tong'], total=d['tong'],
            receiver=d['ten'] or 'Khách ' + d['sdt'][-4:], phone=d['sdt'], address=d['dia_chi'] or DON_CU, pay='COD', eta=d['ngay'],
            note='\n'.join(g for g in ghi if g), status=d['tt'], created=d['ngay'] + 'T00:00:00', delivered=d['ngay'] if giao else '',
            paid_at=d['ngay'] if giao else '', closed_at=d['ngay'] if xong else '', cu=1))
        if nghi and not db.execute('SELECT 1 FROM pos_nghi WHERE order_id=?', (nghi,)).fetchone():
            pk_gop.danh_dau(db, nghi, {'id': oid})
        gia = round(d['tong'] / d['so_bo']) if d['so_bo'] else 0
        for m in d['mon']:
            chen(db, 'don_dong', dict(order_id=oid, gia=gia, **m))
        kq['them']['don'] += 1
        kq['them']['dong_hang'] += len(d['mon'])
        khach.add(cid)
        if d['doi'] and d['thu_ve']:
            doi.append((oid, cid, d))
    for x in doi:
        _tru_thu_ve(db, *x, kq)
    return khach


def _tru_thu_ve(db, oid, cid, d, kq):
    """Đơn đổi cũ có ghi món thu về: trừ món đó ở đơn trước của khách, để tủ đồ không còn món đã trả. Không chắc món nào thì không trừ."""
    ds = rows(db.execute("""SELECT l.id, l.ma, l.mau_sac, l.size, l.so_luong - l.tra AS con, o.id AS don FROM don_dong l JOIN orders o ON o.id=l.order_id
        WHERE o.customer_id=? AND o.id<>? AND o.status='Giao thành công' AND o.created<=? AND l.so_luong>l.tra ORDER BY o.created DESC, o.id DESC, l.id""",
                         (cid, oid, d['ngay'] + 'T00:00:00')))
    goc = None
    for m in d['thu_ve']:
        cung = [x for x in ds if x['ma'] == m['ma']]
        ung = [x for x in cung if all(not m[k] or not x[k] or m[k] == x[k] for k in ('mau_sac', 'size'))] or (cung if len(cung) == 1 else [])
        can = m['so_luong']
        for x in ung:
            n = min(can, x['con'])
            if n:
                db.execute('UPDATE don_dong SET tra=tra+? WHERE id=?', (n, x['id']))
                x['con'] -= n
                can -= n
                goc = goc or x['don']
        kq['doi']['da_tru' if not can else 'khong_ro'] += 1
    if goc:
        db.execute('UPDATE orders SET goc_id=? WHERE id=?', (goc, oid))


def _nap_tu_van(db, tu_van, tim, kq):
    """Dòng 'Tư vấn' không phải đơn: ghi thành ghi chú trong lịch sử khách, mã đơn ở đầu để lần sau không ghi lại."""
    ids = json.dumps(list({tim[d['sdt']] for d in tu_van if tim.get(d['sdt'])}))
    da_ghi = {(r[0], r[1]) for r in db.execute("""SELECT customer_id, substr(content,1,instr(content,']')+1) FROM activities
        WHERE type='ghi_chu' AND content LIKE '[%] %' AND customer_id IN(SELECT value FROM json_each(?))""", (ids,))}
    for d in tu_van:
        cid = tim.get(d['sdt'])
        if not cid:
            kq['bo_qua']['Lời tư vấn không tìm thấy khách trong các tab khách'] += 1
            continue
        dau = f"[{d['ma']}] "
        if (cid, dau) in da_ghi:
            kq['bo_qua']['Lời tư vấn đã có trong CRM'] += 1
            continue
        chu = '. '.join(x for x in (d['noi'], d['ghi'], d['page'] and hang.chuan_page(d['page']), d['sale'] and f"Sale {d['sale']}") if x)
        chen(db, 'activities', dict(customer_id=cid, type='ghi_chu', content=f"{dau}Tư vấn ngày {ngay_vn(d['ngay'])}: {chu or 'không ghi nội dung'}",
                                    created=d['ngay'] + 'T00:00:00'))
        da_ghi.add((cid, dau))
        kq['them']['ghi_chu'] += 1


def _dat_trang_thai(db, moi, co_don, uid):
    dat = []
    # Khách vừa nạp phần lớn chưa có đơn: đọc gộp một lượt, chỉ khách có đơn mới phải suy trạng thái từ đơn
    for cid, dnc, cuoi in db.execute("""SELECT id, dnc, (SELECT status FROM orders WHERE customer_id=c.id ORDER BY created DESC,id DESC LIMIT 1) FROM customers c
            WHERE id IN(SELECT value FROM json_each(?))""", (json.dumps(list(moi)),)).fetchall():
        k, r = moi[cid]
        dat.append(('Từ chối liên hệ' if dnc else (rules.tt_tu_don(db, cid) or cuoi) if cuoi else _tt_tiem_nang(r) if k == 'tn' else 'Đang CSKH', cid))
    db.executemany('UPDATE customers SET status=? WHERE id=?', dat)
    for cid in co_don - set(moi):  # khách đang chăm trong CRM vừa có thêm đơn cũ
        c = rules.lay_khach(db, cid)
        if c['status'] not in rules.DUNG_HAN:
            rules.dat_tu_dong(db, c, rules.tt_tu_don(db, cid), uid, 'Nạp đơn cũ')


# ---------- Đối chiếu ----------
def doi_chieu(db, tep, tim, bo_ds):
    """So số trong tệp với số đọc lại từ CRM (chỉ đơn cũ). `ghi` giải thích chỗ lệch."""
    don = defaultdict(list)
    for o in db.execute('SELECT customer_id,loai,status,total,so_luong,substr(created,1,10) ngay FROM orders WHERE ma_don_cu IS NOT NULL'):
        don[o['customer_id']].append(o)
    kh = {tim[p]: r for r in tep['kh'] if (p := chuan_sdt(r.get('SĐT'))) in tim}
    chot = {i: [o for o in don[i] if o['loai'] != 'Đổi' and o['status'] in CHOT] for i in kh}
    thu = {i: sum(o['total'] for o in don[i] if o['status'] in CHOT) for i in kh}
    gop = {r['id']: r for r in db.execute('SELECT id,nhom_nap,tien_mua FROM customers')}
    bo_chot = [b for b in bo_ds if b['trang_thai'] in ('Đã chốt', 'Đã hoàn', 'Đang xử lý giao')]
    f_chot = [r for r in tep['don'] if _o(r, 'Trạng thái đơn') in ('Đã chốt', 'Đã hoàn', 'Đang xử lý giao')]
    tong = lambda cot: sum(_so(r.get(cot)) for r in tep['kh'])  # noqa: E731
    khop = lambda f: sum(bool(f(i, r)) for i, r in kh.items())  # noqa: E731
    crm_chot = sum(len([o for o in ds if o['loai'] != 'Đổi' and o['status'] in CHOT]) for ds in don.values())
    dang_di = sum(o['total'] for i in kh for o in don[i] if o['status'] == 'Đang giao')
    lech_bo = khop(lambda i, r: sum(o['so_luong'] for o in chot[i]) != _so(r.get('Số bộ đã mua')))
    ds = []

    def them(ten, a, b, ghi=''):
        ds.append(dict(ten=ten, tep=a, crm=b, khop=a == b, ghi='' if a == b else ghi))

    for k, ten in (('kh', 'Khách đã mua'), ('tn', 'Khách tiềm năng'), ('vip', 'Khách chỉ có ở tab VIP')):
        them(ten, len(tep[k]), len({tim[p] for r in tep[k] if (p := chuan_sdt(r.get('SĐT'))) in tim}), 'Có dòng thiếu, sai hoặc trùng số điện thoại')
    them('Đơn đã chốt (cả đơn hoàn, đang giao)', len(f_chot), crm_chot,
         f"{len(bo_chot)} đơn không nạp được (xem phần bỏ qua), tổng {tien(sum(b['tien'] for b in bo_chot))}")
    them('Khách mua từ 2 lần', sum(_so(r.get('Số đơn chốt')) >= 2 for r in tep['kh']), khop(lambda i, r: len(chot[i]) >= 2))
    them('Tổng doanh thu', tong('Tổng doanh thu'), sum(thu.values()), 'Có đơn của các khách này không nạp được hoặc đã sửa trong CRM')
    them('Doanh thu sau hoàn', tong('Doanh thu sau hoàn'), sum(gop[i]['tien_mua'] for i in kh),
         f'CRM chưa tính đơn còn đang giao: {tien(dang_di)}, và có tính đơn mới tạo trong CRM nếu có')
    them('Số bộ đã mua', tong('Số bộ đã mua'), sum(o['so_luong'] for i in kh for o in chot[i]),
         f'{lech_bo} khách lệch: CRM đếm theo từng món đọc được trong nội dung đặt, tệp đếm sót hoặc thừa ở đơn nhiều món, hoặc để trống số bộ. Đơn có hai số khác nhau được ghi ở ô cần kiểm')
    them('Số khách có số đơn chốt đúng như tệp', len(tep['kh']), khop(lambda i, r: len(chot[i]) == _so(r.get('Số đơn chốt'))), 'Có đơn không nạp được hoặc đã sửa')
    them('Số khách có doanh thu đúng như tệp', len(tep['kh']), khop(lambda i, r: thu[i] == _so(r.get('Tổng doanh thu'))), 'Có đơn không nạp được hoặc đã sửa')
    them('Số khách có số đơn hoàn đúng như tệp', len(tep['kh']),
         khop(lambda i, r: sum(o['status'] == 'Hoàn hàng' for o in don[i]) == _so(r.get('Số đơn hoàn'))),
         'Tệp đếm cả đơn đổi có mã đơn hoàn; CRM để đơn đổi là đã giao và ghi ở ô cần kiểm')
    them('Số khách có ngày mua gần nhất đúng như tệp', len(tep['kh']),
         khop(lambda i, r: max((o['ngay'] for o in chot[i]), default='') == ngay(r.get('Ngày mua gần nhất'))), 'Đơn thiếu ngày được ước theo kỳ')
    return ds


# ---------- Nạp ----------
def nap(db, nguon, uid, so_lai=True):
    """nguon: đường dẫn, bytes, hoặc kết quả doc(). Không tự commit. so_lai=False: bỏ bảng đối chiếu cho nhanh."""
    tep = nguon if isinstance(nguon, dict) else doc(nguon)
    don, tu_van, bo, bo_ds = tep.get('_don') or phan_don(tep)
    kq = {'them': Counter(dict.fromkeys(('khach', 'tiem_nang', 'vip', 'don', 'dong_hang', 'ghi_chu', 'khach_dien_them'), 0)),
          'bo_qua': Counter(bo), 'trung_ma': 0, 'doi': Counter()}
    tim, moi = _nap_khach(db, tep, don, kq)
    co_don = _nap_don(db, don, tim, uid, kq)
    _nap_tu_van(db, tu_van, tim, kq)
    gop.tinh_lai_het(db)
    _dat_trang_thai(db, moi, co_don, uid)
    sp = san_pham.goi_y(db)
    kq['them']['ma_hang'] = sp.get('them', 0)
    canh_bao = list(tep['canh_bao'])
    if kq['trung_ma']:
        canh_bao.append(f"{kq['trung_ma']} khách có mã KH đã thuộc người khác trong CRM: nhận theo số điện thoại, bỏ mã")
    if kq['doi']:
        canh_bao.append(f"Món thu về ở đơn đổi: {kq['doi']['da_tru']} món đã trừ khỏi đơn trước, {kq['doi']['khong_ro']} món không tìm thấy ở đơn trước")
    them = dict(kq['them'])
    nhat_ky(db, uid, 'Nạp khách và đơn cũ', ', '.join(f'{k}: {v}' for k, v in them.items() if v) or 'Không có gì mới')
    return {'them': them, 'bo_qua': dict(kq['bo_qua']), 'doi_chieu': doi_chieu(db, tep, tim, bo_ds) if so_lai else [], 'canh_bao': canh_bao, 'don_bo_qua': bo_ds[:200]}


def cac_so(tep):
    return {p for k in NHOM for r in tep[k] if (p := chuan_sdt(r.get('SĐT')))}


def muc(tep, moi, dien, don, don_co, bo):
    """Hai dòng tóm tắt cho màn Google Sheet. bo = {lý do: số dòng}."""
    la_kh = lambda ly_do: ly_do in (SAI_KH, DA_XOA)  # noqa: E731
    bo = {k: n for k, n in bo.items() if n and k != DA_CO and 'tư vấn' not in k}
    return [dict(ten=ten, moi=m, doi=d, giu=max(0, g), bo=sum(n for k, n in bo.items() if la_kh(k) == kh), canh_bao=[f'{n} dòng: {k}' for k, n in bo.items() if la_kh(k) == kh])
            for ten, m, d, g, kh in (('Khách hàng', moi, dien, len(cac_so(tep)) - moi - dien, True), ('Đơn cũ', don, 0, don_co, False))]


def xem_muc(db, tep):
    don, _, bo, _ = tep['_don']
    co = {r['phone'] for r in db.execute('SELECT phone FROM customers')}
    ma = {r[0] for r in db.execute('SELECT ma_don_cu FROM orders WHERE ma_don_cu IS NOT NULL')}
    so, trung = cac_so(tep), sum(d['ma'] in ma for d in don)
    xoa = (so - co) & set(tep.get('_da_thay', ()))
    sai = sum(not chuan_sdt(r.get('SĐT')) for k in NHOM for r in tep[k])
    ds = muc(tep, len(so - co - xoa), 0, len(don) - trung, trung, {**bo, SAI_KH: sai, DA_XOA: len(xoa)})
    ds[0]['giu'] -= len(xoa)
    if so & co:
        ds[0]['canh_bao'].append('Khách đã có trong CRM: chỉ điền ô còn trống')
    return ds


def _doc_het(raw):
    if not raw:
        raise Loi('Tệp trống')
    tep = doc(raw)
    tep['_don'] = phan_don(tep)
    return tep


@route('POST', '/api/nap_khach/xem', quyen='ms_nap', raw=True)
def xem(x):
    with ngoai_khoa():
        tep = _doc_het(x.raw)
    don, tu_van, bo, bo_ds = tep['_don']
    cb = list(tep['canh_bao']) + [f'{n} dòng bỏ qua: {ly_do}' for ly_do, n in bo.items()]
    dem = Counter()
    for d in don:
        dem['ngay'] += 'Ngày ước theo kỳ' in d['kiem']
        dem['bo'] += 'Số bộ: tệp ghi' in d['kiem']
        dem['ma'] += not d['mon']
    for k, chu in (('ngay', 'đơn thiếu ngày, lấy ngày gần đúng theo kỳ'), ('bo', 'đơn có số bộ khác với nội dung đặt'), ('ma', 'đơn không rõ mã hàng')):
        if dem[k]:
            cb.append(f'{dem[k]} {chu}')
    if tu_van:
        cb.append(f'{len(tu_van)} dòng tư vấn sẽ thành ghi chú của khách, không tạo đơn')
    if tep['vip']:
        cb.append(f"{len(tep['vip'])} khách tab VIP không thấy đơn, số tiền chưa chắc, cần hỏi lại")
    co = {r['phone'] for r in x.db.execute('SELECT phone FROM customers')}
    n = sum(chuan_sdt(r.get('SĐT')) in co for k in NHOM for r in tep[k])
    if n:
        cb.append(f'{n} khách đã có trong CRM: chỉ điền ô còn trống')
    return {'tab': tep['tab'], 'canh_bao': cb, 'don_bo_qua': bo_ds[:200],
            'du_kien': dict(khach=len(tep['kh']), tiem_nang=len(tep['tn']), vip=len(tep['vip']), don=len(don), dong_hang=sum(len(d['mon']) for d in don))}


@route('POST', '/api/nap_khach/luu', quyen='ms_nap', raw=True)
def luu(x):
    with ngoai_khoa():
        tep = _doc_het(x.raw)
    return nap(x.db, tep, x.user['id'])
