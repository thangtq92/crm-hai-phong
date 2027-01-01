"""Xuất đơn hàng và các bảng báo cáo ra .xlsx, chọn cột, nhớ cột đã chọn. Mọi đường ở đây cần quyền Xuất báo cáo (xuat_bc).

Đơn hàng: máy chủ tự lấy dữ liệu theo đúng bộ lọc của màn Đơn hàng, trong phạm vi người gọi. Cột có tên, số điện thoại, địa chỉ khách cần thêm quyền Xuất danh sách khách.
Bảng báo cáo: trình duyệt gửi lên đúng bảng đang xem, máy chủ chỉ đóng thành tệp, vì mỗi báo cáo tự tính cột của mình.
Cột đã nhớ nằm trong settings, khóa xuat_cot:<người>:<bảng>; người 0 là mặc định chung của dự án."""
import json
import re

from . import don_pos, don_so, du_an, muc_don, tep_xlsx
from .api_don import dong_don, loc_don
from .core import Loi, chuoi, hom_nay, nhat_ky, route

QUYEN = 'xuat_bc'
TOI_DA_DON, LO = 20000, 500
TOI_DA_DONG, TOI_DA_COT, TOI_DA_NHO = 5000, 80, 80
KHACH = 'khach_xuat'  # quyền cần thêm cho cột nhận ra được khách

_pos = lambda k: lambda d: (d.get('pos') or {}).get(k, '')
# (khóa, tên, nhóm, dạng, có sẵn trong mặc định, quyền cần thêm, cách lấy; None = lấy thẳng d[khóa])
COT = [
    ('id', 'Mã đơn', 'Đơn hàng', 'ma', 1, None, None),
    ('ma_ngoai', 'Mã đơn ở nơi bán', 'Đơn hàng', 'chu', 0, None, None),
    ('created', 'Ngày lên đơn', 'Đơn hàng', 'gio', 1, None, None),
    ('status', 'Trạng thái', 'Đơn hàng', 'chu', 1, None, None),
    ('muc', 'Chặng đang ở', 'Đơn hàng', 'chu', 0, None, lambda d: muc_don.TEN.get(d['muc'], '')),
    ('loai', 'Loại đơn', 'Đơn hàng', 'chu', 0, None, None),
    ('the', 'Thẻ', 'Đơn hàng', 'chu', 0, None, lambda d: ', '.join(t['ten'] for t in d['the'])),
    ('goi', 'Gọi xác nhận', 'Đơn hàng', 'chu', 0, None, lambda d: d['goi']['ten']),
    ('reason', 'Lý do hủy, hoàn', 'Đơn hàng', 'chu', 0, None, None),
    ('name', 'Khách hàng', 'Khách', 'chu', 1, KHACH, None),
    ('receiver', 'Người nhận', 'Khách', 'chu', 0, KHACH, None),
    ('phone', 'Số điện thoại', 'Khách', 'chu', 1, KHACH, None),
    ('address', 'Địa chỉ', 'Khách', 'chu', 1, KHACH, None),
    ('note', 'Ghi chú đơn', 'Khách', 'chu', 0, KHACH, None),  # người lên đơn hay ghi số điện thoại vào đây
    ('hang_khach', 'Hạng khách', 'Khách', 'chu', 0, None, lambda d: d['hang_khach']['ten']),
    ('so_don_mua', 'Số đơn khách đã nhận', 'Khách', 'so', 0, None, None),
    ('hang', 'Sản phẩm', 'Hàng và tiền', 'chu', 1, None, None),
    ('so_luong', 'Số món', 'Hàng và tiền', 'so', 1, None, None),
    ('subtotal', 'Tiền hàng', 'Hàng và tiền', 'so', 0, None, None),
    ('discount', 'Giảm giá', 'Hàng và tiền', 'so', 1, None, None),
    ('ship', 'Phí giao', 'Hàng và tiền', 'so', 0, None, None),
    ('total', 'Tổng tiền', 'Hàng và tiền', 'so', 1, None, None),
    ('pay', 'Thanh toán', 'Hàng và tiền', 'chu', 1, None, None),
    ('da_ck', 'Đã chuyển khoản', 'Hàng và tiền', 'so', 0, None, None),
    ('cod', 'Còn phải thu', 'Hàng và tiền', 'so', 0, None, None),
    ('paid_at', 'Ngày thu tiền', 'Hàng và tiền', 'ngay', 0, None, None),
    ('van_chuyen', 'Đơn vị vận chuyển', 'Giao hàng', 'chu', 1, None, None),
    ('ma_vd', 'Mã vận đơn', 'Giao hàng', 'chu', 1, None, None),
    ('di_luc', 'Ngày đi đơn', 'Giao hàng', 'gio', 0, None, None),
    ('eta', 'Hẹn giao', 'Giao hàng', 'ngay', 0, None, None),
    ('delivered', 'Ngày khách nhận', 'Giao hàng', 'ngay', 0, None, None),
    ('tinh', 'Tỉnh, thành', 'Giao hàng', 'chu', 0, None, _pos('tinh')),
    ('ly_do_hoan', 'Lý do hoàn từ hãng', 'Giao hàng', 'chu', 0, None, _pos('ly_do_hoan')),
    ('sale_chot', 'Sale chốt', 'Người và nguồn', 'chu', 1, None, None),
    ('nguoi_tao', 'Người lên đơn', 'Người và nguồn', 'chu', 0, None, None),
    ('kenh_ten', 'Nguồn đơn', 'Người và nguồn', 'chu', 1, None, None),
    ('page_ten', 'Page', 'Người và nguồn', 'chu', 0, None, None),
    ('camp_ten', 'Chiến dịch', 'Người và nguồn', 'chu', 0, None, None),
    ('cua_hang', 'Cửa hàng', 'Người và nguồn', 'chu', 0, None, None),
]
CHI_POS = {'tinh', 'ly_do_hoan'}  # chỉ đơn lấy từ POS Cake mới có


def cham(n):
    return f'{n:,}'.replace(',', '.')


def _duoc(x):
    """Các cột đơn hàng người này được xuất."""
    if not x.co('don'):
        raise Loi('Cần được mở màn Đơn hàng thì mới xuất được đơn hàng')
    ngoai = bool(du_an.D['ket_noi'])
    return [c for c in COT if (not c[5] or x.co(c[5])) and (don_pos.co() or c[0] not in CHI_POS) and (ngoai or c[0] != 'ma_ngoai')]


@route('GET', '/api/don/xuat_bang', quyen=QUYEN)
def xuat_don(x):
    """Đơn đang lọc trên màn, cùng thứ tự. Nhận mọi bộ lọc của /api/don, thêm cot = các khóa cột cách nhau bằng dấu phẩy, đúng thứ tự muốn có trong tệp."""
    co = {c[0]: c for c in _duoc(x)}
    chon = list(dict.fromkeys(k for k in (x.q.get('cot') or '').split(',') if k))
    if not chon:
        raise Loi('Chọn ít nhất một cột')
    if any(k not in co for k in chon):
        ten = {c[0]: c[1] for c in COT}
        thieu = [ten[k] for k in chon if k in ten and k not in co]
        raise Loi(f"Bạn chưa được xuất cột: {', '.join(thieu)}" if thieu else 'Có cột không còn dùng. Tải lại trang rồi chọn lại', 403 if thieu else 400)
    l = loc_don(x)
    tong = l.so['tong']
    if not tong:
        raise Loi('Không có đơn nào khớp bộ lọc để xuất')
    if tong > TOI_DA_DON:
        raise Loi(f'Đang lọc {cham(tong)} đơn, mỗi tệp tối đa {cham(TOI_DA_DON)} đơn. Chọn khoảng ngày ngắn hơn rồi xuất từng phần')
    ids = don_so.lay_trang(x.db, l.dk, l.a, l.nhom, tong, l.loc == 'tre', x.q.get('xep') or '', x.q.get('giam') != '0', TOI_DA_DON, 0)
    cot = [co[k] for k in chon]

    def dong():
        for i in range(0, len(ids), LO):  # từng lô: không giữ hết đơn trong bộ nhớ
            for d in dong_don(x.db, ids[i:i + LO], x.co('xem_het'), canh=False):
                yield [c[6](d) if c[6] else d.get(c[0]) for c in cot]
    t = tep_xlsx.tep(f'don-hang-{du_an.MA}-{hom_nay()}', [(c[1], c[3]) for c in cot], dong(), 'Đơn hàng')
    nhat_ky(x.db, x.user['id'], 'Xuất báo cáo', f"Đơn hàng: {len(ids)} đơn, {len(cot)} cột{', có thông tin khách' if any(c[5] == KHACH for c in cot) else ''}")
    return t


@route('POST', '/api/xuat/bang', quyen=QUYEN)
def xuat_bang(x):
    """ten (tên bảng), cot [tên cột], dong [[ô]]. Trả tệp .xlsx. Không đọc dữ liệu CRM, chỉ đóng tệp từ bảng người gọi đang xem."""
    ten, cot, dong = chuoi(x.body.get('ten'), 80) or 'Báo cáo', x.body.get('cot'), x.body.get('dong')
    if not isinstance(cot, list) or not 0 < len(cot) <= TOI_DA_COT or not all(isinstance(c, str) for c in cot):
        raise Loi('Chọn ít nhất một cột')
    if not isinstance(dong, list) or not dong or not all(isinstance(d, list) and len(d) == len(cot) and all(v is None or isinstance(v, (str, int, float)) for v in d) for d in dong):
        raise Loi('Chưa có số để xuất')
    if len(dong) > TOI_DA_DONG:
        raise Loi(f'Bảng quá {cham(TOI_DA_DONG)} dòng. Lọc bớt, ví dụ chọn một nhân viên hoặc khoảng ngày ngắn hơn, rồi xuất từng phần')
    nhat_ky(x.db, x.user['id'], 'Xuất báo cáo', f'{ten}: {len(dong)} dòng, {len(cot)} cột')
    return tep_xlsx.tep('bao-cao', [(c[:100], 'so') for c in cot], dong, ten)


# ---------- Cột đã nhớ ----------
def _bang(v):
    v = str(v or '')
    if not re.fullmatch(r'[a-z0-9_-]{1,60}', v):
        raise Loi('Không có bảng này')
    return v


def _doc(db, uid, bang):
    r = db.execute('SELECT value FROM settings WHERE key=?', (f'xuat_cot:{uid}:{bang}',)).fetchone()
    return json.loads(r[0]) if r else None


def _dat_chung(x):
    """Đặt cột mặc định cho cả dự án: người vừa xem cả đội, vừa được sửa dữ liệu."""
    return x.co('xem_het') and x.co('ghi')


@route('GET', '/api/xuat/cot', quyen=QUYEN)
def cot_nho(x):
    """bang=don: kèm danh mục cột được xuất. rieng, chung = {chon: [cột theo thứ tự], bo: [cột đã tắt]} hoặc null. Cột không có trong cả hai (vừa thêm sau) thì theo mặc định của cột."""
    b = _bang(x.q.get('bang'))
    return {'rieng': _doc(x.db, x.user['id'], b), 'chung': _doc(x.db, 0, b), 'dat_chung': int(_dat_chung(x)),
            **({'cot': [dict(k=c[0], ten=c[1], nhom=c[2], san=c[4]) for c in _duoc(x)], 'toi_da': TOI_DA_DON} if b == 'don' else {})}


@route('POST', '/api/xuat/cot', quyen=QUYEN)
def luu_cot(x):
    """bang, chon[], bo[], chung. chon trống = quên lựa chọn riêng, về mặc định. chung = đặt làm mặc định cho cả dự án, bỏ lựa chọn riêng của người đặt."""
    b, chung = _bang(x.body.get('bang')), bool(x.body.get('chung'))
    chon, bo = x.body.get('chon') or [], x.body.get('bo') or []
    if not all(isinstance(d, list) and len(d) <= TOI_DA_COT and all(isinstance(k, str) and 0 < len(k) <= 100 for k in d) for d in (chon, bo)):
        raise Loi('Danh sách cột chưa đúng')
    if chung and not _dat_chung(x):
        raise Loi('Bạn chưa được đặt cột mặc định cho cả dự án', 403)
    uid, rieng = x.user['id'], f"xuat_cot:{x.user['id']}:"
    if chung and not chon:
        raise Loi('Chọn ít nhất một cột')
    ghi = lambda khoa: x.db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (khoa, json.dumps(dict(chon=chon, bo=bo), ensure_ascii=False)))
    if chung or not chon:
        x.db.execute('DELETE FROM settings WHERE key=?', (rieng + b,))
    if chung:
        ghi(f'xuat_cot:0:{b}')
        nhat_ky(x.db, uid, 'Đặt cột mặc định khi xuất', f'{b}: {len(chon)} cột')
    elif chon:
        if x.db.execute('SELECT COUNT(*) FROM settings WHERE key LIKE ?', (rieng + '%',)).fetchone()[0] >= TOI_DA_NHO:
            x.db.execute('DELETE FROM settings WHERE key=(SELECT key FROM settings WHERE key LIKE ? LIMIT 1)', (rieng + '%',))
        ghi(rieng + b)
