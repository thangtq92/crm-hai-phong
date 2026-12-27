"""Chế độ khách thuê: bản CRM này chạy riêng cho một công ty thuê phần mềm. Bật bằng HP_KHACH=<mã khách>, không đặt thì tệp này không đổi gì.
Gói của khách (tên, số người, ngày hết hạn, link kích hoạt) nằm ở tệp HP_GOI do máy chủ ghi, bản này chỉ đọc. Không đọc được tệp thì chỉ cho xem, không cho ghi.
Hạn dùng: còn 7 ngày thì nhắc, quá hạn thì chỉ xem và tải dữ liệu, không xóa gì."""
import datetime as dt
import hashlib
import json
import logging
import os
import re
import secrets

MA = os.environ.get('HP_KHACH') or ''
LA_KHACH = bool(MA)
TEP = os.environ.get('HP_GOI') or ''
NHAC = 7  # ngày
# Phần của riêng công ty vận hành: khách thuê không có màn, gọi thẳng cũng không được
CAM_API = ('/tt/api/khach-thue', '/tt/api/golive', '/tt/api/so-loi', '/tt/api/suc-khoe', '/tt/api/hieu-nang', '/tt/api/sao-luu')
CAM_MAN = {'khach-thue', 'so-loi', 'suc-khoe'}
# Hết hạn vẫn được đăng nhập, đăng xuất, đánh dấu đã xem, khóa bớt người
VAN_CHAY = ('/tt/api/vao', '/tt/api/ra', '/tt/api/phien/ra', '/tt/api/su-co', '/tt/api/dung', '/tt/api/tb/', '/tt/api/nhan-su/khoa', '/tt/api/toi/')
_nho = [None, {}]


def _tai():
    try:
        s = os.stat(TEP)
        dau = (s.st_mtime_ns, s.st_size)
        if _nho[0] != dau:
            with open(TEP, encoding='utf-8') as f:
                g = json.load(f)
            if g.get('ma') != MA or type(g.get('so_nguoi')) is not int:
                raise ValueError('sai mã khách hoặc số người')
            dt.date.fromisoformat(g['het_han'])
            _nho[:] = [dau, g]
        return _nho[1]
    except (OSError, ValueError, KeyError, TypeError) as e:
        if _nho[0] != 'hong':
            logging.warning('Không đọc được tệp gói của khách thuê: %s', e)
        _nho[:] = ['hong', {}]
        return {}


def goi():
    """{ma, ten, goi, so_nguoi, het_han, con, chi_xem}. con: số ngày còn dùng, âm là đã quá hạn."""
    g = _tai()
    con = (dt.date.fromisoformat(g['het_han']) - dt.date.today()).days if g else -1
    return {'ma': MA, 'ten': g.get('ten') or 'Công ty', 'goi': g.get('goi') or '', 'so_nguoi': g.get('so_nguoi', 0), 'het_han': g.get('het_han') or '', 'con': con, 'chi_xem': con < 0}


def cau_nhac():
    """Câu hiện trên đầu trang, '' nếu chưa cần nhắc."""
    if not LA_KHACH:
        return ''
    g = goi()
    if not g['het_han']:
        return 'Chưa đọc được gói đang dùng nên tạm thời chỉ xem được. Hãy báo đơn vị cung cấp phần mềm.'
    ngay = dt.date.fromisoformat(g['het_han']).strftime('%d/%m/%Y')
    if g['chi_xem']:
        return f'Gói đã hết hạn ngày {ngay}. Bạn vẫn xem và tải được dữ liệu, chưa ghi thêm được. Dữ liệu vẫn giữ nguyên.'
    return f"Gói dùng tới hết ngày {ngay}, {'hôm nay là ngày cuối' if not g['con'] else 'còn ' + str(g['con']) + ' ngày'}." if g['con'] <= NHAC else ''


def bi_chan(method, d):
    """None nếu được đi tiếp, hoặc (mã, câu báo)."""
    if not LA_KHACH:
        return None
    if d.startswith(CAM_API):
        return 404, 'Không có chức năng này'
    if method == 'POST' and d != '/tt/api/cai' and not d.startswith(VAN_CHAY) and goi()['chi_xem']:
        return 403, 'Gói đã hết hạn nên chỉ xem và tải dữ liệu. Gia hạn xong là dùng tiếp được ngay, dữ liệu vẫn giữ nguyên'
    return None


def dang_dung(d):
    return d.execute('SELECT COUNT(*) FROM tai_khoan WHERE hoat_dong=1').fetchone()[0]


def con_cho(d):
    """Gọi trong ghi(), trước khi thêm hoặc mở lại một tài khoản."""
    if LA_KHACH and dang_dung(d) >= goi()['so_nguoi']:
        from .nen import Loi
        raise Loi(f"Gói đang dùng có {goi()['so_nguoi']} người, đã đủ. Khóa bớt người không dùng hoặc nâng gói", 403)


def dung_link(ma):
    """Link kích hoạt gửi cho chủ công ty: tạo tài khoản đầu tiên, chỉ dùng được khi chưa có tài khoản nào và còn hạn."""
    k = _tai().get('kich_hoat') or {}
    if not isinstance(ma, str) or not re.fullmatch(r'[\w-]{20,80}', ma, re.A) or not re.fullmatch(r'[0-9a-f]{64}', str(k.get('bam') or '')):
        return False
    return secrets.compare_digest(hashlib.sha256(ma.encode()).hexdigest(), k['bam']) and dt.datetime.now().isoformat() < str(k.get('het') or '')


if LA_KHACH:
    if not re.fullmatch(r'[a-z][a-z0-9-]{1,23}', MA):
        raise SystemExit('Mã khách thuê chưa đúng')
    os.environ['HP_TEN_CTY'] = goi()['ten']  # loi/crm/nhan.py của Trung tâm và của từng dự án con đọc tên từ đây
