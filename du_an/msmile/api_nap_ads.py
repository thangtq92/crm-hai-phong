"""Nạp số quảng cáo, doanh số, vận đơn từ Google Sheet (tải về .xlsx). Nạp lại không nhân đôi.
dich() đọc list các dòng (list[str], có dòng tiêu đề) thành dữ liệu chuẩn, không đụng CSDL; so_sanh() đếm mới, đổi, giữ; ghi() chỉ ghi phần khác."""
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache

from crm import core
from crm.core import Loi, bay_gio, bo_dau, chen, chuan_sdt, chuoi, cong_ngay, hom_nay, ngay_vn, ngoai_khoa, nhat_ky, one, route, rows, tien

from . import ads, hang
from .doc_xlsx import CHU_HONG, HONG, mo, ngay, so

TAB_ADS, TAB_DS, TAB_VD, TAB_NS = 'Data Ads MSmile', 'Data Doanh số', 'Vận đơn', 'Ngân sách Ads'
TEN = {'ads': 'Quảng cáo', 'ds': 'Doanh số', 'vd': 'Vận đơn', 'ns': 'Ngân sách'}
BANG = {'ads': 'ads_ngay', 'ds': 'ds_dong', 'vd': 'van_don', 'ns': 'ngan_sach_ads'}
# Trạng thái gốc của đơn vị giao hàng được đưa vào tính tỉ lệ hoàn (đơn đã có kết quả hoặc đang quay về)
TT_TINH_HOAN = ('Giao thành công', 'Ký nhận chuyển hoàn', 'Đang chuyển hoàn', 'Đăng ký chuyển hoàn')
PL_TINH_HOAN = ('Giao TC', 'Hoàn bom', 'Hoàn đổi')  # chỉ dùng khi tệp không có cột trạng thái gốc

# cột trong CRM -> các tên tiêu đề chấp nhận (không phân biệt hoa, dấu), tên đứng trước được ưu tiên
COT = {
    'ads': dict(ngay=['Ngày'], tk=['Tài khoản', 'Tên tài khoản'], tk_id=['ID tài khoản'], camp=['Chiến dịch', 'Tên chiến dịch'], nhom_qc=['Nhóm quảng cáo'],
                nhom_id=['ID nhóm', 'ID nhóm quảng cáo'], ma=['Mã SP', 'Mã sản phẩm'], page=['Page'], toi_uu=['Tối ưu cho'], trang_thai=['Trạng thái'],
                chi=['Chi phí (đ)', 'Chi phí'], hien_thi=['Hiển thị', 'Lượt hiển thị'], click=['Click link', 'Click'], tin_nhan=['Tin nhắn mới', 'Tin nhắn'],
                don_fb=['Đơn FB'], dt_fb=['Doanh thu FB (đ)', 'Doanh thu FB']),
    'ns': dict(tk=['Tài khoản'], camp=['Chiến dịch'], nhom_qc=['Nhóm quảng cáo'], kieu=['Ngân sách đặt ở'], ngan_sach=['Ngân sách/ngày (đ)', 'Ngân sách/ngày'], trang_thai=['Trạng thái']),
    'ds': dict(ngay=['Ngày'], ten=['Họ Tên', 'Tên khách'], sdt=['SĐT', 'Số điện thoại'], dia_chi=['Địa chỉ'], noi_dung=['Màu', 'Nội dung', 'Nội dung đặt'],
               ma=['Mã sản phẩm', 'Mã SP'], so_luong=['Số lượng'], dt_gop=['Doanh thu đơn gộp'], doanh_thu=['Doanh thu'], xac_nhan=['Xác nhận'],
               trang_thai=['Trạng thái'], ghi_chu=['Ghi chú'], sale=['Sale'], page=['Page'], qc_id=['ID'], nhom_qc=['Nhóm QC (theo ID)', 'Nhóm QC'],
               camp=['Chiến dịch (theo ID)', 'Chiến dịch'], tk=['Tài khoản (theo ID)', 'Tài khoản']),
    'vd': dict(ma_vd=['Mã vận đơn'], ngay=['Ngày tạo', 'Thời gian tạo đơn', 'Ngày'], noi_dung=['Nội dung hàng hóa', 'Nội dung'], san_pham=['Sản phẩm', 'Mã SP'],
               tinh=['Tỉnh/Thành phố', 'Tỉnh'], cod=['Tiền thu hộ (COD)', 'Tiền thu hộ COD', 'COD thu hộ', 'Tiền thu hộ'], thuc_thu=['COD thực thu', 'Thực thu'],
               cuoc=['Cước phí', 'Cước'], tt_goc=['Trạng thái gốc', 'Trạng thái vận đơn', 'Trạng thái'], tt=['Trạng thái phân loại', 'Phân loại'],
               cod_sau=['COD sau ĐC (đ)', 'COD sau ĐC'], page=['Page'], tk=['Tài khoản QC'], camp=['Chiến dịch QC'], nhom_qc=['Nhóm QC'],
               camp_uoc=['Chiến dịch (ước tính)'], mot_phan=['Giao một phần'], sdt=['SĐT người nhận', 'Số điện thoại người nhận'], ten_nhan=['Tên người nhận'],
               dia_chi=['Địa chỉ người nhận'], khu_vuc=['Địa chỉ hành chính'])}  # khu_vuc: 'Phường, Tỉnh', chỉ để lấy tỉnh
CAN = {'ns': ('tk', 'camp', 'nhom_qc', 'ngan_sach'), 'ads': ('ngay', 'tk', 'camp', 'chi'), 'ds': ('ngay', 'noi_dung', 'doanh_thu', 'xac_nhan'), 'vd': ('ma_vd', 'ngay', 'cod', 'thuc_thu')}
O_SO = {'chi', 'hien_thi', 'click', 'tin_nhan', 'don_fb', 'dt_fb', 'ngan_sach', 'so_luong', 'dt_gop', 'doanh_thu', 'cod', 'thuc_thu', 'cuoc', 'cod_sau'}
KET_THUC = ('giao thanh cong', 'ky nhan chuyen hoan', 'huy')  # nguồn cũ hơn không được kéo đơn đã xong về đang giao
# Đơn đã nạp từ tệp của hãng (tu_hang=1): bảng tổng, Google Sheet chỉ được đưa đơn tiến lên, không ghi lại trạng thái cũ
BAC = {'doi lay hang': 1, 'da lay hang': 2, 'dang van chuyen': 3, 'dang giao hang': 3, 'kien van de': 4, 'dang ky chuyen hoan': 5, 'dang chuyen hoan': 6, **dict.fromkeys(KET_THUC, 7)}
COT_TT = ('tt_goc', 'tt', 'thuc_thu', 'cod_sau', 'mot_phan', 'tinh_hoan')
KHOA_TEN_PAGE = 'ms_ten_page_sheet'
O_ID = {'tk_id', 'nhom_id', 'qc_id', 'ma_vd'}
O_TRONG = {'nhom_qc', 'camp', 'camp_uoc', 'qc_id'}  # '-' trong Sheet nghĩa là trống
core.LON |= {'/api/nap_ads', '/api/nap_vd/xem', '/api/nap_vd/luu'}


def _gon(s):
    return ' '.join(str(s or '').split())


def _id(s):
    """Excel có thể đổi mã số dài thành '2.5E+16'."""
    s = _gon(s)
    return str(int(float(s))) if re.fullmatch(r'\d(\.\d+)?[eE]\+?\d{1,2}', s) else s


def _tim_cot(loai, dau):
    """{cột CRM: vị trí} theo dòng tiêu đề."""
    ten = {}
    for i, t in enumerate(dau):
        ten.setdefault(bo_dau(t), i)
    return {c: next(ten[bo_dau(t)] for t in ds if bo_dau(t) in ten) for c, ds in COT[loai].items() if any(bo_dau(t) in ten for t in ds)}


def _la_dau(loai, d):
    c = _tim_cot(loai, d)
    return all(k in c for k in CAN[loai])


def _doc(loai, dong):
    """Trả (các cột có trong tệp, [{cột: giá trị, '_dong': số dòng trong Sheet}]). Dòng tiêu đề được tìm trong 15 dòng đầu."""
    dong = list(dong)
    dau = next((i for i, d in enumerate(dong[:15]) if _la_dau(loai, d)), None)
    if dau is None:
        co = max((_tim_cot(loai, d) for d in dong[:15]), key=len, default={})
        thieu = ', '.join(f'"{COT[loai][k][0]}"' for k in CAN[loai] if k not in co)
        raise Loi(f'Bảng {TEN[loai]} thiếu cột {thieu}. Kiểm tra lại dòng tiêu đề')
    cot, ra = _tim_cot(loai, dong[dau]), []
    for n, d in enumerate(dong[dau + 1:], dau + 2):
        r = {'_dong': n}
        for c, i in cot.items():
            v = d[i] if i < len(d) else ''
            if c in O_SO:
                try:
                    r[c] = int(round(so(v)))
                except Loi as e:
                    raise Loi(f'Bảng {TEN[loai]}, dòng {n}, cột "{dong[dau][i]}". {e.msg}')
            elif c == 'ngay':
                r[c] = ngay(v)
            else:
                v = _id(v) if c in O_ID else _gon(v)
                r[c] = '' if v == '-' and c in O_TRONG else v
        ra.append(r)
    return list(cot), ra


def _ma(r, *cot):
    """Mã hàng từ cột mã; trống thì tìm chữ 'BD…' ở các cột còn lại (không lấy số trần, vì tên camp bắt đầu bằng số thứ tự)."""
    ma = hang.chuan_ma(r.get(cot[0], ''))
    for c in cot[1:]:
        m = None if ma else re.search(r'(?:BD|DB)\s*(\d{3})(?!\d{2})', bo_dau(r.get(c, '')).upper())
        ma = ma or ('BD' + m[1] if m else '')
    return ma


def _liet_ke(ds, n=5):
    ds = list(ds)
    return ', '.join(ds[:n]) + (f' và {len(ds) - n} mục khác' if len(ds) > n else '')


def _canh_bao_ngay(co, ten):
    """Cảnh báo về các ngày: thiếu ngày ở giữa, ngày sau hôm nay, ngày cuối có thể chưa đủ."""
    cb, nay, d = [], hom_nay(), min(co)
    toi = [x for x in sorted(co) if x > nay]
    if toi:
        cb.append(f'Có ngày sau hôm nay: {_liet_ke(map(ngay_vn, toi))}. Kiểm tra lại cột Ngày')
    den, thieu = max([x for x in co if x <= nay], default=max(co)), []
    while d < den and len(thieu) < 400:
        if d not in co:
            thieu.append(ngay_vn(d))
        d = cong_ngay(d, 1)
    if thieu:
        cb.append(f'Thiếu {ten} của {len(thieu)} ngày: {_liet_ke(thieu)}')
    if den == nay:
        cb.append(f'Ngày {ngay_vn(den)} chưa hết ngày, số có thể chưa đủ. Mai nạp lại để có số đủ')
    elif den == cong_ngay(nay, -1):
        cb.append(f'Ngày cuối là {ngay_vn(den)}. Nếu tệp được tải ngay trong ngày đó thì số có thể chưa đủ, nên tải lại')
    return cb


def _them_nhieu(db, bang, ds):
    if ds:
        k = list(ds[0])
        db.executemany(f"INSERT INTO {bang}({','.join(k)}) VALUES({','.join('?' * len(k))})", [[d[c] for c in k] for d in ds])


def _dich_ads(dong):
    cot, ds = _doc('ads', dong)
    ra, thieu_ngay = [], 0
    for r in ds:
        if not (r.get('camp') or r.get('tk') or r['chi']):
            continue
        if not r['ngay']:
            thieu_ngay += 1
            continue
        ra.append({c: r[c] for c in cot if c != 'ma'} | dict(tk=hang.chuan_tk(r['tk']), page=hang.chuan_page(r.get('page')), ma=_ma(r, 'ma', 'nhom_qc', 'camp'),
                                                             mess=int(hang.la_mess(r['tk']))))
    if not ra:
        raise Loi('Bảng Quảng cáo không có dòng nào đọc được')
    co = {r['ngay'] for r in ra}
    cb = _canh_bao_ngay(co, 'số quảng cáo')
    if thieu_ngay:
        cb.append(f'Bỏ {thieu_ngay} dòng không đọc được ngày')
    km = [r for r in ra if not r['ma']]
    if km:
        cb.append(f"{len(km)} dòng không có mã hàng, đã chi {tien(sum(r['chi'] for r in km))}. Camp: {_liet_ke(dict.fromkeys(r['camp'] for r in km), 3)}")
    return dict(ra=ra, co=co, bo=thieu_ngay, cb=cb, ten_page=_ten_page(ds))


def _dich_ds(dong):
    """Dòng trống ngày hoặc chưa ghi gì (chỉ có ngày, Page kéo sẵn) thì bỏ và đếm."""
    cot, ds = _doc('ds', dong)
    ra, trong, thieu_ngay = [], 0, 0
    co = {r['ngay'] for r in ds if r['ngay']}
    for r in ds:
        if not any(r.get(c) for c in ('ten', 'sdt', 'dia_chi', 'noi_dung', 'ma', 'doanh_thu', 'dt_gop', 'xac_nhan')):
            trong += 1
            continue
        if not r['ngay']:
            thieu_ngay += 1
            continue
        xn, tk = bo_dau(r['xac_nhan']), r.get('tk', '')
        ra.append({c: r[c] for c in cot if c != 'ma'} | dict(
            dong_so=r['_dong'], sdt=chuan_sdt(r.get('sdt')) or r.get('sdt', ''), ma=_ma(r, 'ma', 'noi_dung'), page=hang.chuan_page(r.get('page')),
            tk=hang.chuan_tk(tk), mess=int(hang.la_mess(tk)), chot=int(xn.startswith('da chot')), doi=int('doi' in xn or 'gui lai' in xn)))
    if not ra:
        raise Loi('Bảng Doanh số không có dòng nào đọc được')
    cb = _canh_bao_ngay({r['ngay'] for r in ra}, 'doanh số')
    if trong or thieu_ngay:
        cb.append('Bỏ ' + ', '.join(x for x in (f'{trong} dòng trống' if trong else '', f'{thieu_ngay} dòng có đơn nhưng thiếu ngày' if thieu_ngay else '') if x))
    for chu, n in (('đơn đã chốt không đọc được mã hàng', sum(r['chot'] and not r['ma'] for r in ra)),
                   ('đơn đã chốt chưa ghi doanh thu', sum(r['chot'] and not r['doanh_thu'] and not r.get('dt_gop') for r in ra)),
                   ('đơn chưa ghi xác nhận nên không tính là đã chốt', sum(not r['xac_nhan'] for r in ra))):
        if n:
            cb.append(f'{n} {chu}')
    return dict(ra=ra, co=co, bo=trong + thieu_ngay, cb=cb, ten_page=_ten_page(ds))


def _camp_la(db, tu, den):
    """Đối chiếu doanh số với số quảng cáo đang có trong CRM."""
    a = one(db.execute('SELECT MIN(ngay) tu, MAX(ngay) den FROM ads_ngay'))
    if not a['tu']:
        return ['Chưa có số quảng cáo nên chưa đối chiếu được camp']
    cb = []
    la = rows(db.execute('''SELECT camp, COUNT(*) n FROM ds_dong WHERE camp<>'' AND ngay BETWEEN ? AND ? AND camp NOT IN (SELECT camp FROM ads_ngay)
                            GROUP BY camp ORDER BY n DESC, camp''', (max(tu, a['tu']), den)))
    if la:
        cb.append(f"{len(la)} camp có đơn nhưng không thấy trong bảng quảng cáo ({sum(r['n'] for r in la)} đơn): {_liet_ke((r['camp'] for r in la), 3)}")
    if a['den'] != den:
        cb.append(f"Doanh số đến {ngay_vn(den)} nhưng quảng cáo đến {ngay_vn(a['den'])}, ROAS những ngày lệch chưa đúng")
    return cb


def _phan_loai(tt, doi):
    """Phân loại như cột "Trạng thái phân loại" của bảng cũ, khi tệp không có cột đó."""
    k = bo_dau(tt)
    if k in ('huy', 'kien van de'):
        return 'Khác (Hủy/Vấn đề)'
    if k == 'giao thanh cong' or 'chuyen hoan' in k:
        return 'Hoàn đổi' if doi else 'Giao TC' if k == 'giao thanh cong' else 'Hoàn bom'
    return 'Đang vận chuyển'


def _dich_vd(dong):
    cot, ds = _doc('vd', dong)
    if 'tt_goc' not in cot and 'tt' not in cot:
        raise Loi('Bảng Vận đơn thiếu cột "Trạng thái gốc"')
    ra, thieu_ma, thieu_ngay, trung = {}, 0, 0, 0
    for r in ds:
        if not (r['ma_vd'] or r.get('noi_dung') or r['cod']):
            continue
        if not r['ma_vd'] or not r['ngay']:
            thieu_ma += not r['ma_vd']
            thieu_ngay += bool(r['ma_vd'])
            continue
        trung += r['ma_vd'] in ra
        d = {c: r[c] for c in cot if c != 'khu_vuc'}
        if 'sdt' in cot:
            d.update(sdt=chuan_sdt(r['sdt']) or r['sdt'], tu_hang=1)
        if 'khu_vuc' in cot and 'tinh' not in cot:
            d['tinh'] = _gon(r['khu_vuc'].split(',')[-1])
        if 'page' in cot:
            d['page'] = hang.chuan_page(r['page'])
        if 'tk' in cot:
            d['tk'] = hang.chuan_tk(r['tk'])
        tt = bo_dau(r['tt_goc']) in map(bo_dau, TT_TINH_HOAN) if r.get('tt_goc') else bo_dau(r.get('tt')) in map(bo_dau, PL_TINH_HOAN)
        d['ma'] = _ma(r, 'san_pham', 'noi_dung')
        doi = bool(re.search(r'(?<![a-z])thu(?![a-z])', bo_dau(r.get('noi_dung'))))  # đơn đổi, có hàng thu về
        d['tinh_hoan'] = int(tt and not doi)
        if 'tt' not in cot:
            d['tt'] = _phan_loai(r['tt_goc'], doi)
        ra[r['ma_vd']] = d
    if not ra:
        raise Loi('Bảng Vận đơn không có dòng nào đọc được')
    ds = list(ra.values())
    cb = []
    if thieu_ma or thieu_ngay:
        cb.append('Bỏ ' + ', '.join(x for x in (f'{thieu_ma} dòng thiếu mã vận đơn' if thieu_ma else '', f'{thieu_ngay} dòng thiếu ngày' if thieu_ngay else '') if x))
    if trung:
        cb.append(f'{trung} mã vận đơn bị lặp trong tệp, lấy dòng cuối')
    if len(ds) >= 100 and len(ds) % 50 == 0:
        cb.append(f'Tệp có đúng {len(ds)} đơn, có thể phần mềm vận chuyển giới hạn số dòng khi xuất. Xem ngày {ngay_vn(min(d["ngay"] for d in ds))} đã đủ đơn chưa')
    km = sum(not d['ma'] for d in ds)
    if km:
        cb.append(f'{km} vận đơn không đọc được mã hàng')
    return dict(ra=ds, co={d['ngay'] for d in ds}, bo=thieu_ma + thieu_ngay, cb=cb)


def _dich_ns(dong):
    """Ngân sách ngày của camp đang bật (script của Sheet ghi lại trọn tab mỗi lần đồng bộ). Dòng trống tên nhóm là tổng của cả camp, kể cả ABO;
    dòng có tên nhóm chỉ là phần chia ra, không cộng thêm. Tab chỉ còn dòng tiêu đề nghĩa là không camp nào đang bật."""
    ra = []
    for r in _doc('ns', dong)[1]:
        if r['camp'] and bo_dau(r.get('trang_thai') or 'Đang chạy') == 'dang chay':
            m = next((m for m in (re.search(r'Page\s?\d+', t, re.I) for t in (r['nhom_qc'], r['camp'])) if m), None)
            tk = hang.chuan_tk(r['tk'])
            ra.append(dict(tk=tk, camp=r['camp'], nhom_qc=r['nhom_qc'], kieu=r.get('kieu', ''), ngan_sach=r['ngan_sach'], ma=_ma({**r, 'ma': ''}, 'ma', 'nhom_qc', 'camp'),
                           page=hang.chuan_page(m[0] if m else ''), mess=int(hang.la_mess(tk))))
    return dict(ra=ra, co=set(), bo=0, cb=[])


DICH = {'ads': _dich_ads, 'ds': _dich_ds, 'vd': _dich_vd, 'ns': _dich_ns}


def _ten_page(ds):
    """{số Page: tên} đọc từ chữ gốc của cột Page, lấy tên gặp nhiều nhất."""
    dem = defaultdict(Counter)
    for s, n in Counter(r.get('page', '') for r in ds).items():
        if t := hang.ten_page(s):
            dem[t[0]][t[1]] += n
    return {p: c.most_common(1)[0][0] for p, c in dem.items()}


def luu_ten_page(db, p):
    """Cột page trong CRM chỉ giữ 'Page 1' để gộp số cho khớp; tên đi kèm trên Sheet để riêng ở đây, màn Phân tích Ads hiện ra."""
    if ten := p.get('ten_page'):
        cu = db.execute('SELECT value FROM settings WHERE key=?', (KHOA_TEN_PAGE,)).fetchone()
        cu = json.loads(cu[0]) if cu else {}
        if cu | ten != cu:
            db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (KHOA_TEN_PAGE, json.dumps(cu | ten, ensure_ascii=False)))


def dich(loai, dong):
    """{ra: các dòng, co: các ngày có trong tệp, bo: số dòng bỏ, cb: lời nhắc}."""
    p = DICH[loai](dong)
    if loai in ('ds', 'vd'):  # tính sẵn ngoài khóa, để lúc ghi gan_vd() chỉ việc tra
        for r in p['ra']:
            _khoa_nd(r.get('noi_dung', ''))
    return p


def _giu_cu(db, ra):
    """Điền từ số đang có: mã hàng khi tệp không có cột mã (đơn nhiều món, bảng cũ đã chọn mã chính); trạng thái khi đơn đã xong mà tệp cũ hơn."""
    cot = [c for c in COT_TT if c in ra[0]]
    cu = {r['ma_vd']: r for r in db.execute(f"SELECT ma_vd,ma,tu_hang,tt_goc g,{','.join(cot)} FROM van_don")}
    for d in ra:
        c = cu.get(d['ma_vd'])
        if not c:
            continue
        if 'san_pham' not in d and c['ma']:
            d['ma'] = c['ma']
        g, m = BAC.get(bo_dau(c['g']), 0), BAC.get(bo_dau(d.get('tt_goc')), 0)
        if (d.get('tt_goc') and g == 7 > m) or (c['tu_hang'] and 'tu_hang' not in d and m <= g):
            d.update({k: c[k] for k in cot})


def so_sanh(db, loai, p):
    """So với số đang có. Trả ({moi, doi, giu, bot}, thứ phải ghi: tập ngày của ads, ds; các dòng của vd)."""
    ra = p['ra']
    if loai == 'ns':
        cot = ('tk', 'camp', 'nhom_qc', 'kieu', 'ngan_sach', 'ma', 'page', 'mess')
        cu, nay = Counter(tuple(r) for r in db.execute(f"SELECT {','.join(cot)} FROM ngan_sach_ads")), Counter(tuple(r[c] for c in cot) for r in ra)
        giu = sum((cu & nay).values())
        them, mat = len(ra) - giu, sum(cu.values()) - giu
        return dict(moi=max(0, them - mat), doi=min(them, mat), giu=giu, bot=max(0, mat - them)), bool(them or mat)
    if loai == 'vd':
        _giu_cu(db, ra)
        cot = [c for c in ra[0] if c != 'ma_vd']
        cu = {r['ma_vd']: tuple(r)[1:] for r in db.execute(f"SELECT ma_vd,{','.join(cot)} FROM van_don")}
        ghi = [d for d in ra if cu.get(d['ma_vd']) != tuple(d[c] for c in cot)]
        moi = sum(d['ma_vd'] not in cu for d in ghi)
        return dict(moi=moi, doi=len(ghi) - moi, giu=len(ra) - len(ghi), bot=0), ghi
    # Thêm một dòng ở giữa Sheet thì số dòng bên dưới đổi hết; địa chỉ có nguồn gửi, có nguồn không: hai cột này không tính là đổi
    cot = [c for c in ra[0] if c not in ('dong_so', 'dia_chi')]
    cu, nay = defaultdict(Counter), defaultdict(Counter)
    for r in db.execute(f"SELECT ngay,{','.join(cot)} FROM {BANG[loai]} WHERE ngay BETWEEN ? AND ?", (min(p['co']), max(p['co']))):
        cu[r['ngay']][tuple(r)[1:]] += 1
    for r in ra:
        nay[r['ngay']][tuple(r[c] for c in cot)] += 1
    dem, ghi = dict(moi=0, doi=0, giu=0, bot=0), set()
    for d in p['co']:
        giu = sum((nay[d] & cu[d]).values())
        them, mat = sum(nay[d].values()) - giu, sum(cu[d].values()) - giu
        for k, n in (('giu', giu), ('doi', min(them, mat)), ('moi', max(0, them - mat)), ('bot', max(0, mat - them))):
            dem[k] += n
        if them or mat:
            ghi.add(d)
    return dem, ghi


def _muc(loai, p, dem, cb):
    if dem['bot'] and loai != 'ns':  # camp tắt thì ra khỏi tab ngân sách, là chuyện thường
        cb = cb + [f"{dem['bot']} dòng không còn trong tệp nên bỏ khỏi CRM"]
    co = {r['ngay'] for r in p['ra']} if loai != 'ns' else {hom_nay()}
    return dict(ten=TEN[loai], so=len(p['ra']), tu=min(co), den=max(co), moi=dem['moi'], doi=dem['doi'], giu=dem['giu'], bo=p['bo'], canh_bao=cb)


def xem_truoc(db, loai, p):
    return _muc(loai, p, so_sanh(db, loai, p)[0], p['cb'])


def ghi(db, loai, p, uid=None, tep=''):
    """Quảng cáo, doanh số: thay trọn những ngày có dòng khác. Vận đơn: theo mã vận đơn, không đụng các cột cuu_* (kết quả gọi cứu đơn)."""
    dem, doi = so_sanh(db, loai, p)
    luu_ten_page(db, p)
    cb = list(p['cb'])
    if loai == 'vd':
        k = list(p['ra'][0])
        db.executemany(f"INSERT INTO van_don({','.join(k)}) VALUES({','.join('?' * len(k))}) ON CONFLICT(ma_vd) DO UPDATE SET "
                       + ','.join(f'{c}=excluded.{c}' for c in k if c != 'ma_vd'), [[d[c] for c in k] for d in doi])
    elif loai == 'ns':
        if doi:
            db.execute('DELETE FROM ngan_sach_ads')
            _them_nhieu(db, 'ngan_sach_ads', p['ra'])
    else:
        db.executemany(f'DELETE FROM {BANG[loai]} WHERE ngay=?', [(n,) for n in sorted(doi)])
        _them_nhieu(db, BANG[loai], [r for r in p['ra'] if r['ngay'] in doi])
    if loai in ('ds', 'vd'):
        gan_vd(db)  # id dòng doanh số vừa đổi
    if loai == 'ds':
        co = {r['ngay'] for r in p['ra']}
        cb += _camp_la(db, min(co), max(co))
    if loai == 'vd':
        ma = {d['ma_vd'] for d in p['ra']}
        chua = sum(r[0] in ma for r in db.execute('SELECT ma_vd FROM van_don WHERE ds_id IS NULL'))
        if chua:
            cb.append(f'{chua} vận đơn chưa nối được chắc chắn với đơn trong bảng Doanh số')
    m = _muc(loai, p, dem, cb)
    chen(db, 'nap_ads', dict(luc=bay_gio(), user_id=uid, tep=tep, bang=loai, so=m['so'], tu=m['tu'], den=m['den'], canh_bao=json.dumps(m['canh_bao'], ensure_ascii=False)))
    return m


@lru_cache(50000)
def _khoa_nd(s):
    """Nội dung đặt rút gọn để so: bỏ giảm giá, dấu câu, thứ tự món. 'BD522XAL + BD522DOL -10%' == 'BD522DOL+BD522XAL,'."""
    mon = hang.doc_noi_dung(s)
    if mon and all(m['ma'] and m['mau_sac'] and m['size'] for m in mon):
        thu = tuple(sorted((m['ma'], m['mau_sac'], m['size']) for m in hang.doc_thu_ve(s)))
        return tuple(sorted((m['ma'], m['mau_sac'], m['size'], m['so_luong']) for m in mon)), thu
    return re.sub(r'[^A-Z0-9]', '', re.sub(r'-?\s*\d+\s*/?\s*%', '', bo_dau(s).upper()))


def gan_vd(db):
    """Dò lại vận đơn với dòng doanh số (cùng món, lệch tối đa 3 ngày, cùng tiền, Page không trái nhau) rồi với khách theo số điện thoại.
    Tệp của hãng có số người nhận: nhiều dòng hợp thì ưu tiên dòng cùng số; không nối được dòng nào vẫn nối thẳng với khách. Page, tài khoản còn trống thì lấy theo dòng đã nối.
    Chỉ gán khi đúng một dòng hợp và dòng đó không bị vận đơn khác giành (vận đơn đã hủy rồi tạo lại thì không tính là giành). Gọi lại sau khi nạp thêm khách. Trả số vận đơn nối được."""
    don = defaultdict(list)
    for r in db.execute('SELECT id, ngay, noi_dung, doanh_thu, dt_gop, sdt, page FROM ds_dong'):
        if r['noi_dung']:
            don[_khoa_nd(r['noi_dung'])].append(r)
    chon, dung, cu = {}, defaultdict(int), {}
    for v in db.execute('SELECT ma_vd, ngay, noi_dung, cod, page, tt_goc, ds_id, customer_id, sdt FROM van_don').fetchall():
        cu[v['ma_vd']] = v['ds_id'], v['customer_id']
        tu, den = cong_ngay(v['ngay'], -3), cong_ngay(v['ngay'], 3)
        hop = [r for r in don.get(_khoa_nd(v['noi_dung']), ()) if tu <= r['ngay'] <= den and v['cod'] in (r['doanh_thu'], r['dt_gop'] or r['doanh_thu'])
               and (r['page'] == v['page'] or not {r['page'], v['page']}.isdisjoint(('', 'Chưa rõ')))]
        cung = [r for r in hop if v['sdt'] and r['sdt'] == v['sdt']]
        hop = cung or hop
        chon[v['ma_vd']] = hop, v['sdt']
        if len(hop) == 1:
            dung[hop[0]['id']] += v['tt_goc'] != 'Hủy'
    khach = {r['phone']: r['id'] for r in db.execute('SELECT id, phone FROM customers')}
    ghi = []
    for ma, (hop, sdt) in chon.items():
        r = hop[0] if len(hop) == 1 and dung[hop[0]['id']] <= 1 else None
        ghi.append((r and r['id'], khach.get(sdt) or (khach.get(r['sdt']) if r else None) or cu[ma][1], ma))  # đặt bằng số khác: giữ khách đã nối theo đơn
    db.executemany('UPDATE van_don SET ds_id=?, customer_id=? WHERE ma_vd=?', [g for g in ghi if g[:2] != cu[g[2]]])
    db.execute("""UPDATE van_don SET page=d.page, tk=d.tk, camp=d.camp, nhom_qc=d.nhom_qc FROM ds_dong d WHERE d.id=van_don.ds_id AND van_don.page IN('','Chưa rõ') AND van_don.tk=''
        AND (d.page<>'' OR d.tk<>'')""")
    db.execute("UPDATE van_don SET page='Chưa rõ' WHERE page=''")
    return sum(g[0] is not None for g in ghi)


def doc_tep(raw):
    try:
        return _doc_tep(raw)
    except HONG:
        raise Loi(CHU_HONG)


def _doc_tep(raw):
    """Đọc tệp .xlsx (hoặc {tên tab: các dòng}), chưa ghi gì. Trả ({'ads'|'ds'|'vd': các dòng}, [ghi chú])."""
    if not raw:
        raise Loi('Chưa có tệp')
    ra, ghi = {}, []
    with mo(raw) as s:
        for loai, tab in (('ads', TAB_ADS), ('ds', TAB_DS), ('ns', TAB_NS)):
            t = s.tim_tab(tab)
            if t:
                ra[loai] = list(s.dong(t))
        tab_vd = []
        for t in s.ten_tab:  # tab vận đơn nhận theo tiêu đề; nhiều tab hợp thì lấy tab đủ cột nhất
            cao = 0
            for i, d in enumerate(s.dong(t)):
                if i >= 15:
                    break
                if _la_dau('vd', d):
                    cao = max(cao, len(_tim_cot('vd', d)))
            if cao:
                tab_vd.append((cao, t))
        if tab_vd:
            t = max(tab_vd, key=lambda x: x[0])[1]
            ra['vd'] = list(s.dong(t))
            if len(tab_vd) > 1:
                ghi.append(f'Có {len(tab_vd)} tab vận đơn, đã lấy tab "{t}"')
    return ra, ghi


@route('POST', '/api/nap_ads', quyen='ms_nap', raw=True)
def api_nap(x):
    with ngoai_khoa():
        co, ghi_vd = doc_tep(x.raw)
    if not co:
        raise Loi(f'Không thấy tab "{TAB_ADS}", "{TAB_DS}" hoặc tab vận đơn trong tệp. Hãy tải cả bảng Google Sheet về dạng Excel')
    tep, bang, duoc = chuoi(x.q.get('ten'), 300), [], 0
    for loai, tab in (('ads', f'tab "{TAB_ADS}"'), ('ds', f'tab "{TAB_DS}"'),
                      ('vd', 'tab vận đơn (tab có cột "Mã vận đơn" và "COD thu hộ")'), ('ns', '')):
        if loai == 'ns' and loai not in co:  # tab thêm, Sheet cũ không có thì thôi
            continue
        try:
            if loai not in co:
                raise Loi(f'Tệp không có {tab}, số cũ giữ nguyên')
            kq = ghi(x.db, loai, dich(loai, co[loai]), x.user['id'], tep)  # các lỗi Loi đều báo trước khi ghi
            duoc += 1
            if loai == 'vd':
                kq['canh_bao'] += ghi_vd
        except Loi as e:
            kq = dict(ten=TEN[loai], so=0, tu='', den='', canh_bao=[e.msg])
        bang.append(kq)
    if not duoc:
        raise Loi('. '.join(b['canh_bao'][0] for b in bang))
    nhat_ky(x.db, x.user['id'], 'Nạp số liệu', ', '.join(f"{b['ten']} {b['so']} dòng" for b in bang if b['so']))
    return {'bang': bang}


def _tep_vd(x):
    """Tệp vận đơn xuất từ phần mềm vận chuyển. Trả (dữ liệu đã dịch, lời nhắc thêm)."""
    with ngoai_khoa():
        co, them = doc_tep(x.raw)
        if 'vd' not in co:
            raise Loi('Không thấy bảng vận đơn trong tệp. Cần các cột "Mã vận đơn", "Thời gian tạo đơn", "Tiền thu hộ COD", "COD thực thu", "Trạng thái vận đơn"')
        return dich('vd', co['vd']), them


@route('POST', '/api/nap_vd/luu', quyen='ms_nap', raw=True)
def luu_vd(x):
    p, _ = _tep_vd(x)
    m = ghi(x.db, 'vd', p, x.user['id'], chuoi(x.q.get('ten'), 300))
    nhat_ky(x.db, x.user['id'], 'Nạp vận đơn', f"{m['so']} đơn: {m['moi']} mới, {m['doi']} đổi")
    return m


@route('POST', '/api/nap_vd/xem', quyen='ms_nap', raw=True)
def xem_vd(x):
    """Không ghi gì."""
    (p, them), db = _tep_vd(x), x.db
    m = xem_truoc(db, 'vd', p)
    m['canh_bao'] = m['canh_bao'] + them
    tinh = [d for d in p['ra'] if d['tinh_hoan']]
    hoan = [db.execute(f'SELECT {ads.TIEN_HOAN} FROM (SELECT ? tt_goc, ? cod, ? thuc_thu, ? mot_phan)', (d.get('tt_goc', ''), d['cod'], d['thuc_thu'], d.get('mot_phan', ''))).fetchone()[0] for d in tinh]
    cod = sum(d['cod'] for d in tinh)
    so_kh = {r[0] for r in db.execute('SELECT phone FROM customers')}
    tt = Counter(d.get('tt_goc') or d.get('tt') or 'Chưa rõ' for d in p['ra'])
    m.update(tt=[dict(ten=t, so=n) for t, n in tt.most_common()], co_khach=sum(d.get('sdt') in so_kh for d in p['ra']) if 'sdt' in p['ra'][0] else None,
             hoan=dict(don=len(tinh), so=sum(h > 0 for h in hoan), tien=sum(hoan), cod=cod, pt=round(sum(hoan) * 100 / cod, 2) if cod else 0))
    return m


@route('GET', '/api/nap_ads', quyen='ms_nap')
def api_lich_su(x):
    ds = rows(x.db.execute('''SELECT n.id, n.luc, n.tep, n.bang, n.so, n.tu, n.den, n.canh_bao, u.name user_name
                              FROM nap_ads n LEFT JOIN users u ON u.id=n.user_id ORDER BY n.id DESC LIMIT 60'''))
    for d in ds:
        d.update(ten=TEN.get(d['bang'], d['bang']), canh_bao=json.loads(d['canh_bao']))
    moi = {}
    for loai, bang in (('ads', 'ads_ngay'), ('ds', 'ds_dong'), ('vd', 'van_don')):
        r = one(x.db.execute(f'SELECT MAX(ngay) ngay, COUNT(*) so FROM {bang}'))
        n = one(x.db.execute('SELECT MAX(luc) luc FROM nap_ads WHERE bang=?', (loai,)))
        moi[loai] = dict(ngay=r['ngay'], so=r['so'], luc=n['luc']) if r['so'] else None
    return {'ds': ds, 'moi_nhat': moi}
