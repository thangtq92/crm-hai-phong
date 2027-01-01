"""Danh sách khách thuê: lọc, đếm, phân trang. Dùng chung cho khách thật (khach_thue.py) và khách mẫu (khach_mau.py), không ghi gì."""
import datetime as dt
import math
import re

from . import goi_ban, linh_vuc, mo_hinh, tinh_nang
from .nen import Loi, chuoi, rows

MOI = 50
NHIEU = 1000  # một máy chủ chứa vài trăm khách là hết cổng
LOC = {'chay': 'Đang chạy', 'xem': 'Cần xem', 'han': 'Sắp hết hạn', 'qua': 'Quá hạn', 'hoi': 'Cần hỏi thăm'}
NHAC, SAO_CU, THU_CU, VANG = 7, 2, 30, 7  # ngày. VANG: không ai vào chừng này ngày thì nên hỏi thăm
GAN_TRAN = 80  # phần trăm trần AI trong ngày thì báo. Trần do khách tự đặt, ở đây chỉ xem
BO = ('yc', 'yc_luc', 'rieng', 'kq')


def _dem(v):
    return v if type(v) is int and 0 <= v <= 10**15 else None


def _ngay(v):
    """Ngày ISO có thật và không ở tương lai (lệch giờ máy thì cho thêm một ngày), không thì None."""
    try:
        d = dt.date.fromisoformat(v) if isinstance(v, str) and re.fullmatch(r'\d{4}-\d\d-\d\d', v) else None
    except ValueError:
        return None
    return d and d <= dt.date.today() + dt.timedelta(days=1) and v or None


def so_dung(k, kq, tt):
    """{lan_dung, dung_7, hoi}. lan_dung: None là bản khách chưa gửi số, '' là chưa ai vào lần nào. hoi: không ai vào VANG ngày, chỉ tính khách đang mở."""
    lan = '' if kq.get('lan_dung') == '' else _ngay(kq.get('lan_dung'))
    moc = (dt.date.today() - dt.timedelta(days=VANG)).isoformat()
    vang = lan is not None and (lan or str(k.get('tao') or '')[:10] or '9') <= moc  # chưa ai vào thì tính từ ngày mở cho khách
    return {'lan_dung': lan, 'dung_7': None if lan is None else 0 if vang else _dem(kq.get('dung_7')), 'hoi': vang and tt in ('chay', 'dung')}


def so_ai(kq):
    """Danh sách trắng bên đọc: lượt, token, tiền AI tháng này. None: chưa có số, hoặc số đang giữ là của tháng trước. pt None: số của hôm trước, không biết hôm nay tới đâu."""
    a = kq.get('ai') if isinstance(kq.get('ai'), dict) else {}
    o, usd, ngay, nay = {c: _dem(a.get(c)) for c in ('lan', 'vao', 'ra', 'thieu', 'hong', 'pt', 'ngay_80')}, a.get('usd'), _ngay(a.get('ngay')), dt.date.today().isoformat()
    if None in o.values() or type(usd) not in (int, float) or not math.isfinite(usd) or usd < 0 or not ngay or ngay[:7] != nay[:7]:
        return None
    return o | {'usd': round(usd, 4), 'pt': o['pt'] if ngay == nay else None}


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
    elif o.get('co_thu', True) and o['sao_luc'] and (o['thu_luc'] or k.get('tao') or '9')[:10] < (dt.date.today() - dt.timedelta(days=THU_CU)).isoformat():  # máy chủ chưa cài phần thử thì không nhắc việc không làm được. Chỉ nhắc, không tự chạy. Chưa thử lần nào thì tính từ ngày thêm khách
        ds.append(f'Quá {THU_CU} ngày chưa thử khôi phục')
    if o.get('ai') and (o['ai']['pt'] or 0) >= GAN_TRAN:
        ds.append('AI hôm nay đã chạm trần' if o['ai']['pt'] >= 100 else f"AI hôm nay đã dùng {o['ai']['pt']}% trần")
    return ds


def tinh(k, kq, cho=False, lau=False, co_thu=False):
    """Tình trạng một khách từ số máy chủ ghi. co_thu: máy chủ đã cài phần thử khôi phục."""
    o = {'con': (dt.date.fromisoformat(k['het_han']) - dt.date.today()).days, 'cho': cho, 'lau': lau,
         'tt': 'cho' if cho and not kq.get('trang_thai') else kq.get('trang_thai') or 'moi',
         **{c: kq.get(c) for c in ('loi', 'nguoi', 'phien_ban', 'byte', 'ram', 'sao_luc', 'kich_hoat', 'luc', 'thu_luc', 'thu_dat', 'thu_bang', 'thu_lech')}}
    o |= so_dung(k, kq, o['tt']) | {'ai': so_ai(kq)}
    return o | {'can': can_xem(k, o | {'co_thu': co_thu})}


def tong_ai(ds):
    """Cộng AI tháng này của các khách. chua: số khách chưa có số, để tổng không bị hiểu là đủ."""
    co = [o['ai'] for o in ds if o['ai']]
    return {c: sum(a[c] for a in co) for c in ('lan', 'vao', 'ra', 'thieu', 'hong')} | {'usd': round(sum(a['usd'] for a in co), 4), 'chua': len(ds) - len(co)}


def _hop(o, loc):
    return {'chay': o['tt'] == 'chay', 'xem': bool(o['can']), 'han': 0 <= o['con'] <= NHAC, 'qua': o['con'] < 0, 'hoi': o['hoi']}[loc]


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
    dem = {t: sum(_hop(o, t) for _, o in co) for t in LOC} | {'tat': len(co), 'byte': sum(o['byte'] or 0 for _, o in co), 'ai': tong_ai([o for _, o in co])}
    hien = [c for c in co if not loc or _hop(c[1], loc)]
    goi = {g['ma']: g for g in goi_ban.ds_goi(x.db)}
    ra = [{c: v for c, v in k.items() if c not in BO} | goi_ban.cua_khach(k, goi=goi) | {'co_rieng': k['rieng'] != '{}' or k['so_du_an'] is not None} | o for k, o in hien[(trang - 1) * MOI:trang * MOI]]
    return {'moi': MOI, 'trang': trang, 'tong': len(hien), 'dem': dem, 'co': bool(co) or bool(x.db.execute(f'SELECT 1 FROM {bang} LIMIT 1').fetchone()), 'ds': ra}


def chung(x):
    """Bảng gói, tính năng, lĩnh vực, mô hình cho màn và hộp thoại."""
    return {'goi': goi_ban.ds_goi(x.db), 'tinh_nang': tinh_nang.cho_man(), 'linh_vuc': mo_hinh.linh_vuc_cho_man(), 'mo_hinh': mo_hinh.cho_man()}
