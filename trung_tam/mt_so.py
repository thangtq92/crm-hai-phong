"""Số tự lấy cho các kết quả của Mục tiêu: quý, nhịp thời gian, tính một chỉ số từ các dự án, giữ lại số từng ngày.
Cùng nguồn với Tổng quan 360 và Doanh số, không tính lại kiểu khác. Dự án chưa có số thì ghi lý do, không coi là 0."""
import calendar
import datetime as dt
import logging
import re
import threading

from . import du_an, gom, nen, toan_canh
from . import ns_nen as N
from .nen import Loi, bay_gio, ghi, rows

# khóa: (tên, đơn vị, cộng dồn trong quý, cách tính, cột ở so_ngay hoặc '' nếu phải hỏi dự án)
NGUON = {
    'doanh_so': ('Doanh số', 'triệu', True, 'Cộng doanh số từ đầu quý, trừ đơn hoàn và hủy', 'doanh_so'),
    'don': ('Số đơn bán', 'đơn', True, 'Cộng số đơn từ đầu quý, trừ đơn hoàn và hủy', 'don_moi'),
    'khach_moi': ('Khách mới', 'khách', True, 'Cộng khách mới từ đầu quý', 'khach_moi'),
    'tien_cu': ('Doanh số từ khách mua lại', 'triệu', True, 'Tiền các đơn trong quý của khách đã từng mua', ''),
    'hoan': ('Tỷ lệ đơn hoàn, hủy', '%', False, 'Trong các đơn lên trong quý, bao nhiêu đơn đã hoàn hoặc hủy', ''),
    'dung_hen': ('Việc chăm khách làm đúng hẹn', '%', False, 'Việc làm đúng hẹn, chia cho việc tới hạn trong quý', ''),
    'mua_lai': ('Khách đã mua quay lại mua tiếp', '%', False, 'Khách có từ 2 lần mua thành công (nhiều đơn cùng ngày là một lần), chia cho mọi khách đã mua, tính tới hôm nay', ''),
    'gia_don': ('Giá trị một đơn', 'nghìn', False, 'Doanh số chia cho số đơn bán trong kỳ', ''),
    'ads_ty': ('Tiền quảng cáo trên doanh số', '%', False, 'Tiền quảng cáo chia cho doanh số cả dự án trong kỳ', ''),
    'tin': ('Khách nhắn tin từ quảng cáo', 'khách', True, 'Cộng số người nhắn tin mà nguồn quảng cáo báo về', ''),
    # Dự án Dịch vụ, xem dv_noi_bo.trong_ky
    'hm_nt': ('Hạng mục được nghiệm thu', 'hạng mục', True, 'Đếm hạng mục chuyển sang Đã xong trong kỳ', ''),
    'hm_han': ('Hạng mục làm xong đúng hạn', '%', False, 'Hạng mục gửi duyệt không trễ hạn, chia cho hạng mục tới hạn trong kỳ', ''),
    'hm_lan_dau': ('Hạng mục được duyệt ngay lần đầu', '%', False, 'Hạng mục chỉ gửi duyệt một lần, chia cho hạng mục nghiệm thu trong kỳ', ''),
    'kpi_dat': ('Chỉ số cam kết với khách đạt mức', '%', False, 'Chỉ số đúng tiến độ, chia cho chỉ số đã có mức và có số, ở tháng mới nhất của kỳ', ''),
}
DV = ('hm_nt', 'hm_han', 'hm_lan_dau', 'kpi_dat')
# chinh: kết quả cuối; dan: làm được cái này thì kết quả cuối mới tới; giu: giữ chất lượng, không để hỏng khi tăng
NHOM = {'doanh_so': 'chinh', 'tien_cu': 'chinh', 'hm_nt': 'chinh', 'kpi_dat': 'chinh', 'hoan': 'giu', 'ads_ty': 'giu', 'hm_lan_dau': 'giu'}
XUONG = ('hoan', 'ads_ty')  # càng thấp càng tốt
RIENG = {'doanh_so': ('tien', 1e6), 'don': ('don', 1), 'hm_nt': ('xong', 1)}  # tách được phần của từng người: ô ở danh sách người của dự án
THEM_NGAY = 7  # hết quý vẫn cập nhật thêm vài ngày vì đơn cuối quý còn hoàn
_loi, _dang = {}, threading.Lock()  # kết quả -> lý do chưa lấy được số lần gần nhất


# ---------- Quý ----------
def quy_cua(ngay):
    return f'{ngay[:4]}-{(int(ngay[5:7]) + 2) // 3}'


def doc_quy(v):
    v = str(v or '')
    if not re.fullmatch(r'20\d\d-[1-4]', v):
        raise Loi('Quý chưa đúng')
    return v


def doc_ky(v):
    """Kỳ của mục tiêu: '2027-1' là quý 1, '2027-0' là cả năm."""
    v = str(v or '')
    return v if re.fullmatch(r'20\d\d-0', v) else doc_quy(v)


def la_nam(q):
    return q[5] == '0'


def chu_ky(q):
    return f'Năm {q[:4]}' if la_nam(q) else f'Quý {q[5]}/{q[:4]}'


def cong_quy(q, n):
    if la_nam(q):
        return f'{int(q[:4]) + n}-0'
    y, k = divmod(int(q[:4]) * 4 + int(q[5]) - 1 + n, 4)
    return f'{y}-{k + 1}'


def khoang(q):
    if la_nam(q):
        return f'{q[:4]}-01-01', f'{q[:4]}-12-31'
    y, m = int(q[:4]), int(q[5]) * 3
    return f'{y}-{m - 2:02d}-01', f'{y}-{m:02d}-{calendar.monthrange(y, m)[1]}'


def _cach(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def nhip(q):
    """Phần trăm thời gian của quý đã qua, tính theo ngày đã trọn."""
    tu, den = khoang(q)
    return max(0, min(100, round(_cach(tu, N.nay()) * 100 / (_cach(tu, den) + 1))))


# ---------- Tính một chỉ số ----------
def cac_du_an(ma, dv=False):
    """Các dự án của một kết quả: một mã, hoặc '' = mọi dự án đang bật. Dự án Dịch vụ không có số bán hàng, dv=True thì chỉ lấy loại đó."""
    return [r[0] for r in nen.db().execute("SELECT ma FROM du_an WHERE bat=1 AND (?='' OR ma=?) ORDER BY thu_tu,id", (ma, ma)) if (du_an.loai(r[0]) == 'dich_vu') == dv]


def _phan(nguon, k):
    """(tử, mẫu) của một dự án; mẫu None nếu là số cộng dồn. None: dự án chưa có số này."""
    nay, ads = k['nay'], k['nay'].get('ads') or {}
    if nguon in DV:
        d = (k.get('dich_vu') or {}).get('ky')
        cap = {'hm_nt': ('nghiem_thu', None), 'hm_han': ('dung_han', 'den_han'), 'hm_lan_dau': ('lan_dau', 'nghiem_thu'), 'kpi_dat': ('kpi_dat', 'kpi')}[nguon]
        return d and (d[cap[0]], cap[1] and d[cap[1]])
    if nguon in ('gia_don', 'ads_ty', 'tin'):
        a, b = {'gia_don': (nay.get('tien'), nay.get('don')), 'ads_ty': (ads.get('chi'), nay.get('tien')), 'tin': (ads.get('tin'), 0)}[nguon]
        return None if a is None or b is None else (a, None if nguon == 'tin' else b)
    if nguon == 'tien_cu':
        return None if nay.get('tien_cu') is None else (nay['tien_cu'] / 1e6, None)
    if nguon == 'hoan':
        _, h, mau = toan_canh._hong(nay)
        return None if any(nay.get(i) is None for i in ('don', 'hoan', 'huy')) else (h, mau)
    a, b = (nay.get('dung_hen'), nay.get('viec_han')) if nguon == 'dung_hen' else ((k.get('khach') or {}).get(i) for i in ('mua_lai', 'da_mua'))
    return None if a is None or b is None else (a, b)


def _rieng(nguon, ds, tu, den, kho, nguoi):
    """Phần của riêng những tài khoản `nguoi` trong các dự án ds."""
    o, noi = ','.join('?' * len(nguoi)), {}
    for ma, i in nen.db().execute(f'SELECT d.ma,v.nguoi_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.nguoi_id IS NOT NULL AND v.tai_khoan_id IN({o})', sorted(nguoi)):
        noi.setdefault(ma, set()).add(i)
    ds = [m for m in ds if m in noi]
    if not ds:
        return None, 'Người đứng tên chưa có hồ sơ trong dự án này'
    (cot, chia), so = RIENG[nguon], kho or toan_canh._hoi_het(ds, tu, den)
    hong = [so[m] for m in ds if isinstance(so[m], str)]
    if hong:
        return None, hong[0]
    return round(sum((n.get(cot) or 0) for m in ds for n in so[m]['nguoi'] if n.get('id') in noi[m]) / chia, 1), ''


def tinh(nguon, ma, tu, den, kho=None, nguoi=None):
    """(giá trị hoặc None, lý do không có). Tỷ lệ của nhiều dự án = cộng tử chia cộng mẫu, không lấy trung bình các tỷ lệ.
    kho: số của các dự án đã hỏi sẵn cho đúng kỳ này. nguoi: chỉ tính phần của những tài khoản này."""
    ds = cac_du_an(ma, nguon in DV)
    if not ds:
        return None, 'Dự án đang tắt'
    thu = {r[0] for r in nen.db().execute("SELECT d.ma FROM du_an d JOIN so_nay s ON s.du_an_id=d.id WHERE json_extract(s.nay,'$.chi_mau')")}
    ds = [m for m in ds if m not in thu] or ds  # dự án còn dùng thử bằng khách mẫu không kéo số chung của công ty về chưa có
    if nguoi is not None:
        return _rieng(nguon, ds, tu, den, kho, nguoi)
    cot = NGUON[nguon][4]
    if cot:
        o = ','.join('?' * len(ds))
        co = [r[0] for r in nen.db().execute(f"SELECT d.ten FROM du_an d LEFT JOIN so_nay s ON s.du_an_id=d.id WHERE d.ma IN({o}) AND (s.khoa IS NULL OR instr(s.khoa,?)=0)", (*ds, f'"{cot}"'))]
        if co:
            return None, f"{', '.join(co)} chưa có số này"
        cu = [f"{r[0]}: {gom.toi_luc(r[1])}" for r in nen.db().execute(f'SELECT d.ten,s.luc FROM du_an d JOIN so_nay s ON s.du_an_id=d.id WHERE d.ma IN({o}) ORDER BY d.thu_tu,d.id', ds) if not gom.du_toi(r[1], den)]
        if cu:  # thiếu ngày của một dự án mà vẫn cộng thì ra số thấp hơn thật
            return None, f"Chưa lấy đủ số tới ngày {den[8:]}/{den[5:7]}. {'; '.join(cu)}"
        v = nen.db().execute(f'SELECT COALESCE(SUM(s.gia_tri),0) FROM so_ngay s JOIN du_an d ON d.id=s.du_an_id WHERE d.ma IN({o}) AND s.khoa=? AND s.ngay BETWEEN ? AND ?', (*ds, cot, tu, den)).fetchone()[0]
        return round(v / 1e6 if cot == 'doanh_so' else v, 1), ''
    tong, mau = 0, 0
    for m, k in ((m, (kho or toan_canh._hoi_het(ds, tu, den))[m]) for m in ds):
        p = None if isinstance(k, str) else _phan(nguon, k)
        if p is None:
            ten = nen.db().execute('SELECT ten FROM du_an WHERE ma=?', (m,)).fetchone()[0]
            return None, f"{ten}: {k if isinstance(k, str) else 'quý này chưa đủ số để tính'}"
        tong, mau = tong + p[0], None if p[1] is None else mau + p[1]
    if mau is None:
        return round(tong, 1), ''
    return (round(tong * (.001 if nguon == 'gia_don' else 100) / mau, 1), '') if mau else (None, 'Chưa có đơn hay việc nào để tính')


def _hoi_du_an(k):
    """Kết quả này phải hỏi dự án, không cộng được từ so_ngay."""
    return bool(k['rieng']) or not NGUON[k['nguon']][4]


def pham_vi(ds):
    """{id kết quả: các tài khoản được tính} cho những kết quả chỉ tính phần riêng của người hoặc của phòng đứng tên."""
    phong = {}
    if any(k['rieng'] and k['cap'] == 'ph' for k in ds):
        for r in N.db().execute('SELECT phong_id,tai_khoan_id FROM nhan_vien WHERE phong_id IS NOT NULL AND tai_khoan_id IS NOT NULL'):
            phong.setdefault(r[0], set()).add(r[1])
    return {k['id']: frozenset(phong.get(k['phong_id'], ()) if k['cap'] == 'ph' else {k['mt_ai']}) for k in ds if k['rieng']}


def lam_tuoi(ids=None):
    """Lấy lại số của các kết quả tự lấy. ids: chỉ những kết quả này (vừa lưu); bỏ trống: mọi kết quả của quý đang chạy, quý vừa xong và của năm."""
    nay = N.nay()
    truoc = cong_quy(quy_cua(nay), -1)
    ds = [k for k in rows(nen.db().execute("SELECT k.id,k.nguon,k.ma,k.rieng,m.quy,m.cap,m.phong_id,m.ai mt_ai FROM ket_qua k JOIN muc_tieu m ON m.id=k.muc_tieu_id WHERE k.bo=0 AND m.bo=0 AND k.nguon<>'' AND (m.quy>=? OR m.quy=?)", (truoc, truoc[:4] + '-0')))
          if (ids is None or k['id'] in ids) and k['nguon'] in NGUON]
    kq, kho, rieng = {}, {}, pham_vi(ds)
    for k in ds:
        tu, den = khoang(k['quy'])
        if nay < tu or nay > den and (k['nguon'] == 'mua_lai' or _cach(den, nay) > THEM_NGAY):  # khách mua lại là số lúc này, quý đã xong thì giữ số cuối
            continue
        khoa = k['nguon'], k['ma'], tu, min(nay, den), rieng.get(k['id'])
        if khoa not in kq:
            ky = khoa[2:4]
            if _hoi_du_an(k) and ky not in kho:  # hỏi mọi dự án cần cho kỳ này một lượt, dự án treo cũng chỉ chờ một lần
                kho[ky] = toan_canh._hoi_het(sorted({m for i in ds if i['quy'] == k['quy'] and _hoi_du_an(i) for m in cac_du_an(i['ma'], i['nguon'] in DV)}), *ky)
            kq[khoa] = tinh(*khoa[:4], kho.get(ky), khoa[4])
        v, _loi[k['id']] = kq[khoa]
        if v is not None:
            with ghi() as d:  # chỉ ghi nếu trong lúc chờ không ai đổi cách lấy số
                d.execute('INSERT OR REPLACE INTO ket_qua_so SELECT id,?,?,?,NULL FROM ket_qua WHERE id=? AND bo=0 AND nguon=? AND ma=? AND rieng=?', (khoa[3], v, bay_gio(), k['id'], k['nguon'], k['ma'], k['rieng']))


def dat(kq_id, ngay, v, ai=None):
    with ghi() as d:
        d.execute('INSERT OR REPLACE INTO ket_qua_so VALUES(?,?,?,?,?)', (kq_id, ngay, v, bay_gio(), ai))


def ly_do(kq_id):
    return _loi.get(kq_id, '')


def nen_chay():
    """Vòng nền gọi 10 phút một lần. Lượt trước chưa xong thì bỏ lượt này."""
    if _dang.acquire(blocking=False):
        try:
            lam_tuoi()
        except Exception:  # noqa: BLE001 - số mục tiêu hỏng không được dừng vòng thông báo
            logging.exception('Lấy số cho Mục tiêu')
        finally:
            _dang.release()
