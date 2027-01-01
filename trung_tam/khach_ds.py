"""Danh sách khách thuê: lọc, đếm, phân trang. Dùng chung cho khách thật (khach_thue.py) và khách mẫu (khach_mau.py), không ghi gì."""
import datetime as dt

from . import goi_ban, linh_vuc, mo_hinh, tinh_nang
from .nen import Loi, chuoi, rows

MOI = 50
NHIEU = 1000  # một máy chủ chứa vài trăm khách là hết cổng
LOC = {'chay': 'Đang chạy', 'xem': 'Cần xem', 'han': 'Sắp hết hạn', 'qua': 'Quá hạn'}
NHAC, SAO_CU, THU_CU = 7, 2, 30  # ngày
BO = ('yc', 'yc_luc', 'rieng', 'kq')


def can_xem(k, o):
    """Việc người quản lý phải để ý ở khách này, chữ hiện thẳng trên màn. Hạn dùng có cột và ô lọc riêng."""
    ds = [o['loi']] if o['loi'] else ['Quá 5 phút chưa xong, xem lại máy chủ'] if o['lau'] else []
    if o['tt'] == 'dung' and not ds:
        ds.append('Phần mềm của khách đang tắt')
    if o['tt'] == 'chay' and not o['kich_hoat']:
        ds.append('Chủ công ty chưa kích hoạt')
    if o['tt'] == 'chay' and o['sao_luc'] and o['sao_luc'][:10] < (dt.date.today() - dt.timedelta(days=SAO_CU)).isoformat():
        ds.append(f"Chưa sao lưu từ {o['sao_luc'][8:10]}/{o['sao_luc'][5:7]}")
    if o['thu_dat'] is False:
        ds.append('Thử khôi phục bị hỏng, sao lưu lại rồi thử lần nữa')
    elif o['sao_luc'] and (o['thu_luc'] or k.get('tao') or '9')[:10] < (dt.date.today() - dt.timedelta(days=THU_CU)).isoformat():  # chỉ nhắc, không tự chạy. Chưa thử lần nào thì tính từ ngày thêm khách
        ds.append(f'Quá {THU_CU} ngày chưa thử khôi phục')
    return ds


def tinh(k, kq, cho=False, lau=False):
    """Tình trạng một khách từ số máy chủ ghi."""
    o = {'con': (dt.date.fromisoformat(k['het_han']) - dt.date.today()).days, 'cho': cho, 'lau': lau,
         'tt': 'cho' if cho and not kq.get('trang_thai') else kq.get('trang_thai') or 'moi',
         **{c: kq.get(c) for c in ('loi', 'nguoi', 'phien_ban', 'byte', 'ram', 'sao_luc', 'kich_hoat', 'luc', 'thu_luc', 'thu_dat', 'thu_bang', 'thu_lech')}}
    return o | {'can': can_xem(k, o)}


def _hop(o, loc):
    return {'chay': o['tt'] == 'chay', 'xem': bool(o['can']), 'han': 0 <= o['con'] <= NHAC, 'qua': o['con'] < 0}[loc]


def _so(q, ten, mac, max_):
    try:
        return min(max_, max(1, int(q.get(ten) or mac)))
    except ValueError:
        raise Loi('Số trang chưa đúng') from None


def _mot(q, ten, ds, cau):
    v = q.get(ten) or ''
    if v and v not in ds:
        raise Loi(cau)
    return v


def lay(x, bang, tinh_mot):
    """?q=&trang=&loc=&linh_vuc=&mo_hinh= : khách theo ngày hết hạn gần nhất trước. bang: 'khach_thue' hoặc 'khach_mau'; tinh_mot(k): số của tinh() cho một dòng.
    dem đếm trên toàn bộ kết quả tìm, trước khi áp loc, nên bấm qua lại các ô số không nhảy."""
    if bang not in ('khach_thue', 'khach_mau'):
        raise ValueError(bang)
    trang, loc = _so(x.q, 'trang', 1, 1000), _mot(x.q, 'loc', LOC, 'Ô lọc chưa đúng')
    lv, mh, q = _mot(x.q, 'linh_vuc', linh_vuc.DS, 'Chọn lĩnh vực'), _mot(x.q, 'mo_hinh', mo_hinh.DS, 'Chọn mô hình kinh doanh'), '%' + chuoi(x.q.get('q'), 60) + '%'
    ds = rows(x.db.execute(f"SELECT * FROM {bang} WHERE (ten LIKE ? OR mien LIKE ? OR lien_he LIKE ?) AND (?='' OR linh_vuc=?) AND (?='' OR mo_hinh=?) ORDER BY het_han,id LIMIT ?", (q, q, q, lv, lv, mh, mh, NHIEU)))
    co = [(k, tinh_mot(k)) for k in ds]
    dem = {t: sum(_hop(o, t) for _, o in co) for t in LOC} | {'tat': len(co), 'byte': sum(o['byte'] or 0 for _, o in co)}
    hien = [c for c in co if not loc or _hop(c[1], loc)]
    goi = {g['ma']: g for g in goi_ban.ds_goi(x.db)}
    ra = [{c: v for c, v in k.items() if c not in BO} | goi_ban.cua_khach(k, goi=goi) | {'co_rieng': k['rieng'] != '{}' or k['so_du_an'] is not None} | o for k, o in hien[(trang - 1) * MOI:trang * MOI]]
    return {'moi': MOI, 'trang': trang, 'tong': len(hien), 'dem': dem, 'co': bool(co) or bool(x.db.execute(f'SELECT 1 FROM {bang} LIMIT 1').fetchone()), 'ds': ra}


def chung(x):
    """Bảng gói, tính năng, lĩnh vực, mô hình cho màn và hộp thoại."""
    return {'goi': goi_ban.ds_goi(x.db), 'tinh_nang': tinh_nang.cho_man(), 'linh_vuc': mo_hinh.linh_vuc_cho_man(), 'mo_hinh': mo_hinh.cho_man()}
