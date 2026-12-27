"""Số tự lấy cho các kết quả của Mục tiêu: quý, nhịp thời gian, tính một chỉ số từ các dự án, giữ lại số từng ngày.
Cùng nguồn với Tổng quan 360 và Doanh số, không tính lại kiểu khác. Dự án chưa có số thì ghi lý do, không coi là 0."""
import calendar
import datetime as dt
import logging
import re
import threading

from . import du_an, nen, toan_canh
from . import ns_nen as N
from .nen import Loi, bay_gio, ghi, rows

# khóa: (tên, đơn vị, cộng dồn trong quý, cách tính, cột ở so_ngay hoặc '' nếu phải hỏi dự án)
NGUON = {
    'doanh_so': ('Doanh số', 'triệu', True, 'Cộng doanh số từ đầu quý, trừ đơn hoàn và hủy', 'doanh_so'),
    'don': ('Số đơn bán', 'đơn', True, 'Cộng số đơn từ đầu quý, trừ đơn hoàn và hủy', 'don_moi'),
    'khach_moi': ('Khách mới', 'khách', True, 'Cộng khách mới từ đầu quý', 'khach_moi'),
    'tien_cu': ('Doanh số từ khách mua lại', 'triệu', True, 'Tiền các đơn trong quý của khách đã từng mua', ''),
    'hoan': ('Tỷ lệ đơn hoàn, hủy', '%', False, 'Đơn hoàn và hủy trong quý, chia cho số đơn bán cộng số đơn hoàn và hủy', ''),
    'dung_hen': ('Việc chăm khách làm đúng hẹn', '%', False, 'Việc làm đúng hẹn, chia cho việc tới hạn trong quý', ''),
    'mua_lai': ('Khách đã mua quay lại mua tiếp', '%', False, 'Khách có từ 2 đơn thành công, chia cho mọi khách đã mua, tính tới hôm nay', ''),
}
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


def cong_quy(q, n):
    y, k = divmod(int(q[:4]) * 4 + int(q[5]) - 1 + n, 4)
    return f'{y}-{k + 1}'


def khoang(q):
    y, m = int(q[:4]), int(q[5]) * 3
    return f'{y}-{m - 2:02d}-01', f'{y}-{m:02d}-{calendar.monthrange(y, m)[1]}'


def _cach(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def nhip(q):
    """Phần trăm thời gian của quý đã qua, tính theo ngày đã trọn."""
    tu, den = khoang(q)
    return max(0, min(100, round(_cach(tu, N.nay()) * 100 / (_cach(tu, den) + 1))))


# ---------- Tính một chỉ số ----------
def cac_du_an(ma):
    """Các dự án của một kết quả: một mã, hoặc '' = mọi dự án đang bật."""
    return [r[0] for r in nen.db().execute("SELECT ma FROM du_an WHERE bat=1 AND (?='' OR ma=?) ORDER BY thu_tu,id", (ma, ma)) if du_an.loai(r[0]) != 'dich_vu']  # dự án Dịch vụ không có số bán hàng


def _phan(nguon, k):
    """(tử, mẫu) của một dự án; mẫu None nếu là số cộng dồn. None: dự án chưa có số này."""
    nay = k['nay']
    if nguon == 'tien_cu':
        return None if nay.get('tien_cu') is None else (nay['tien_cu'] / 1e6, None)
    if nguon == 'hoan':
        _, h, mau = toan_canh._hong(nay)
        return None if any(nay.get(i) is None for i in ('don', 'hoan', 'huy')) else (h, mau)
    a, b = (nay.get('dung_hen'), nay.get('viec_han')) if nguon == 'dung_hen' else ((k.get('khach') or {}).get(i) for i in ('mua_lai', 'da_mua'))
    return None if a is None or b is None else (a, b)


def tinh(nguon, ma, tu, den, kho=None):
    """(giá trị hoặc None, lý do không có). Tỷ lệ của nhiều dự án = cộng tử chia cộng mẫu, không lấy trung bình các tỷ lệ.
    kho: số của các dự án đã hỏi sẵn cho đúng kỳ này."""
    ds = cac_du_an(ma)
    if not ds:
        return None, 'Dự án đang tắt'
    cot = NGUON[nguon][4]
    if cot:
        o = ','.join('?' * len(ds))
        co = [r[0] for r in nen.db().execute(f"SELECT d.ten FROM du_an d LEFT JOIN so_nay s ON s.du_an_id=d.id WHERE d.ma IN({o}) AND (s.khoa IS NULL OR instr(s.khoa,?)=0)", (*ds, f'"{cot}"'))]
        if co:
            return None, f"{', '.join(co)} chưa có số này"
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
    return (round(tong * 100 / mau, 1), '') if mau else (None, 'Chưa có đơn hay việc nào để tính')


def lam_tuoi(ids=None):
    """Lấy lại số của các kết quả tự lấy. ids: chỉ những kết quả này (vừa lưu); bỏ trống: mọi kết quả của quý đang chạy."""
    nay = N.nay()
    ds = [k for k in rows(nen.db().execute("SELECT k.id,k.nguon,k.ma,m.quy FROM ket_qua k JOIN muc_tieu m ON m.id=k.muc_tieu_id WHERE k.bo=0 AND m.bo=0 AND k.nguon<>'' AND m.quy>=?", (cong_quy(quy_cua(nay), -1),)))
          if ids is None or k['id'] in ids]
    kq, kho = {}, {}
    for k in ds:
        tu, den = khoang(k['quy'])
        if nay < tu or nay > den and (k['nguon'] == 'mua_lai' or _cach(den, nay) > THEM_NGAY):  # khách mua lại là số lúc này, quý đã xong thì giữ số cuối
            continue
        khoa = k['nguon'], k['ma'], tu, min(nay, den)
        if khoa not in kq:
            ky = khoa[2:]
            if not NGUON[k['nguon']][4] and ky not in kho:  # hỏi mọi dự án cần cho kỳ này một lượt, dự án treo cũng chỉ chờ một lần
                kho[ky] = toan_canh._hoi_het(sorted({m for i in ds if i['quy'] == k['quy'] and not NGUON[i['nguon']][4] for m in cac_du_an(i['ma'])}), *ky)
            kq[khoa] = tinh(*khoa, kho.get(ky))
        v, _loi[k['id']] = kq[khoa]
        if v is not None:
            with ghi() as d:  # chỉ ghi nếu trong lúc chờ không ai đổi cách lấy số
                d.execute('INSERT OR REPLACE INTO ket_qua_so SELECT id,?,?,?,NULL FROM ket_qua WHERE id=? AND bo=0 AND nguon=? AND ma=?', (khoa[3], v, bay_gio(), k['id'], k['nguon'], k['ma']))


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
