"""Dự án đang chạy: đọc khai báo du_an/<ma>/du_an.json, nạp luật, dữ liệu và phần riêng. Xem GIAO-KEO.md mục 1 và 3.

Lõi không biết tên dự án nào. Khác nhau thì khai trong du_an.json, thay hàm trong luat.py, hoặc viết phần riêng trong thư mục dự án.
"""
import importlib
import importlib.util
import json
import os
import re
import sys
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOC = os.path.dirname(ROOT)
MAU = os.path.join(GOC, 'du_an', '_mau')
CAM = {'trung-tam', 'tt', 'api', 'noi-bo', 'goi', 'img', 'js', 'css', 'da'}
KIEU = {'chu': "TEXT DEFAULT ''", 'dai': "TEXT DEFAULT ''", 'chon': "TEXT DEFAULT ''", 'ngay': "TEXT DEFAULT ''",
        'nhieu': "TEXT NOT NULL DEFAULT '[]'", 'so': 'INTEGER NOT NULL DEFAULT 0', 'co': 'INTEGER NOT NULL DEFAULT 0'}

MAC_DINH = {
    'mo_ta': '', 'luu_y_bao_cao': '', 'logo': '', 'mau': '#1b3a6b', 'don_vi': 'sản phẩm', 'bien_the': [], 'san_pham': [], 'combo': [], 'truong': [], 'nhom_khach': None,
    'ly_do': ['Giá cao', 'Muốn thử trước', 'Mất niềm tin', 'Đang dùng loại khác', 'Chưa biết thương hiệu', 'Cần giấy tờ, nguồn gốc',
              'Lo đổi trả', 'Hỏi người nhà', 'Để suy nghĩ thêm', 'Khác'],
    'nguon': ['Facebook Ads', 'TikTok', 'Zalo', 'Website', 'Giới thiệu', 'Khác'],
    'checklist': ['Tên người nhận', 'Số điện thoại', 'Địa chỉ giao đầy đủ', 'Sản phẩm, số lượng', 'Đơn giá, ưu đãi, phí giao, tổng thanh toán',
                  'Phương thức thanh toán', 'Thời gian giao dự kiến', 'Kênh và lịch khách đồng ý CSKH'],
    'moc_follow': {'1': 'Gửi Zalo thông tin', '3': 'Giải đáp băn khoăn', '7': 'Chia sẻ kiến thức', '15': 'Khai thác lại nhu cầu', '30': 'Tái tiếp cận'},
    'moc_cskh': {'0': 'Hướng dẫn dùng sản phẩm', '7': 'Hỏi trải nghiệm tuần đầu', '15': 'Đồng hành sử dụng', '30': 'Đánh giá, hỏi lượng còn',
                 '45': 'Duy trì, hỏi mua bổ sung', '90': 'Chăm sóc khách trung thành'},
    'quy_trinh': {},  # mua_lai (mốc sau mua là lúc mời mua lại), dinh_ky, hoi_lai (ngày); do crm/quy_trinh.py ghi
    'cai_dat': {}, 'tat_man': [], 'quyen': [], 'vai_tro': {}, 'api': [], 'js': [], 'css': [],
    'js_sau': {},  # {tên gói: [tệp trong js]}: chỉ tải khi mở màn của gói (giao_dien.py)
    'ket_noi': {},  # nơi bán lấy đơn về, vd {"pancake": {"shop": "123"}}; rỗng = không có màn Kết nối. Thêm "chat": {} để có màn Tin nhắn khách
}
KET_NOI = {'pancake', 'chat'}  # chat: hội thoại Pancake (crm/nguon/pk_chat.py), đi kèm pancake


def _chuoi(v, dai):
    return isinstance(v, str) and 0 < len(v.strip()) <= dai


def _cot_chung():
    from . import core  # muộn để khỏi vòng
    return core.COT_KHACH_CHUNG


def kiem(d, ten_thu_muc=None):
    """Kiểm một bản khai báo. Trả danh sách lỗi bằng tiếng Việt, rỗng = dùng được. Trung tâm cũng gọi hàm này trước khi lưu."""
    if not isinstance(d, dict):
        return ['Khai báo dự án không đúng dạng']
    loi, ma = [], d.get('ma')
    if not isinstance(ma, str) or not re.fullmatch(r'[a-z][a-z0-9-]{1,30}', ma) or ma in CAM:
        loi.append('Mã dự án: 2 đến 31 ký tự, chữ thường không dấu, số và gạch nối, bắt đầu bằng chữ')
    elif ten_thu_muc and ma != ten_thu_muc:
        loi.append('Mã dự án phải trùng tên thư mục')
    if not _chuoi(d.get('ten'), 60):
        loi.append('Nhập tên dự án, tối đa 60 ký tự')
    for k, goc in MAC_DINH.items():
        if k in d and goc is not None and not isinstance(d[k], type(goc)):
            loi.append(f'Mục "{k}" không đúng dạng')
    if loi:
        return loi
    ma_sp = set()
    for s in d.get('san_pham', []):
        if not isinstance(s, dict) or not isinstance(s.get('ma'), str) or not re.fullmatch(r'[\w.-]{1,40}', s['ma']) or not _chuoi(s.get('ten'), 100):
            loi.append('Mỗi sản phẩm cần mã (không dấu cách) và tên')
        elif s['ma'] in ma_sp:
            loi.append(f'Mã sản phẩm "{s["ma"]}" bị trùng')
        elif not isinstance(s.get('gia', 0), int) or isinstance(s.get('gia', 0), bool) or not 0 <= s.get('gia', 0) <= 10**9:
            loi.append(f'Giá của "{s["ten"]}" chưa đúng')
        else:
            ma_sp.add(s['ma'])
    for c in d.get('combo', []):
        if not isinstance(c, dict) or not _chuoi(c.get('ten'), 100) or not isinstance(c.get('dong'), dict) or not c['dong'] \
                or any(m not in ma_sp or not isinstance(n, int) or not 1 <= n <= 1000 for m, n in c['dong'].items()):
            loi.append('Combo cần tên và các sản phẩm đã có trong danh sách')
    khoa, chung = set(), _cot_chung()
    if len(d.get('truong', [])) > 40:
        loi.append('Tối đa 40 ô hồ sơ')
    for t in d.get('truong', []):
        if not isinstance(t, dict) or not isinstance(t.get('khoa'), str) or not re.fullmatch(r'[a-z][a-z0-9_]{1,30}', t['khoa']) or not _chuoi(t.get('ten'), 60):
            loi.append('Mỗi ô hồ sơ cần khóa không dấu và tên')
            continue
        lc = t.get('lua_chon')
        if t['khoa'] in khoa or t['khoa'] in chung:
            loi.append(f'Ô "{t["ten"]}" trùng với ô đã có')
        if t.get('kieu') not in KIEU:
            loi.append(f'Ô "{t["ten"]}" chưa chọn kiểu')
        elif t['kieu'] == 'chon' and not (isinstance(lc, list) and lc and all(_chuoi(x, 100) for x in lc)):
            loi.append(f'Ô "{t["ten"]}" cần danh sách lựa chọn')
        elif t['kieu'] == 'nhieu' and not (isinstance(lc, dict) and lc and all(re.fullmatch(r'[a-z0-9_-]{1,30}', k) and _chuoi(v, 100) for k, v in lc.items())):
            loi.append(f'Ô "{t["ten"]}" cần danh sách lựa chọn')
        khoa.add(t['khoa'])
    if d.get('nhom_khach') and (not isinstance(d['nhom_khach'], dict) or d['nhom_khach'].get('khoa') not in khoa):
        loi.append('Ô dùng để chia nhóm khách không có trong hồ sơ')
    for k in ('moc_follow', 'moc_cskh'):
        m = d.get(k)
        if m is not None and (not m or not all(re.fullmatch(r'\d{1,3}', str(n)) and _chuoi(v, 100) for n, v in m.items()) or len(set(m.values())) != len(m)):
            loi.append('Mốc chăm cần số ngày và tên việc, tên không trùng nhau')
    if set((d.get('moc_follow') or {}).values()) & set((d.get('moc_cskh') or {}).values()):
        loi.append('Tên việc trước mua và sau mua phải khác nhau')
    qt = d.get('quy_trinh', {})
    if any(k in qt and (not isinstance(qt[k], int) or isinstance(qt[k], bool) or not 0 <= qt[k] <= 999) for k in ('mua_lai', 'dinh_ky', 'hoi_lai')) \
            or not isinstance(qt.get('mua_lai_cu', []), list) or not isinstance(qt.get('moc_cu', {}), dict):
        loi.append('Quy trình chăm lại chưa đúng dạng')
    if any(not re.fullmatch(r'[a-z][a-z0-9_]*', str(m)) for m in d.get('api', [])) or any(not re.fullmatch(r'[\w-]+\.(js|css)', str(m)) for m in [*d.get('js', []), *d.get('css', [])]):
        loi.append('Tên tệp phần riêng không đúng')
    if any(not isinstance(v, list) or any(t not in d.get('js', []) for t in v) for v in d.get('js_sau', {}).values()):
        loi.append('Gói tải sau chỉ gồm tệp đã khai trong js')
    if any(k not in KET_NOI or not isinstance(v, dict) or not re.fullmatch(r'\d{0,20}', str(v.get('shop', ''))) or any(not isinstance(v.get(c, False), bool) for c in ('giu_don_cu', 'day')) for k, v in d.get('ket_noi', {}).items()):
        loi.append('Mục kết nối nơi bán chưa đúng')
    return loi


THU_MUC = os.path.realpath(os.environ.get('CRM_DU_AN') or MAU)


def _doc():
    tep = os.path.join(THU_MUC, 'du_an.json')
    if not os.path.isfile(tep):
        raise SystemExit('Chưa chọn dự án. Hãy mở bằng Trung tâm (chay.py)')
    with open(tep, encoding='utf-8-sig') as f:
        return json.load(f)


KHAI = _doc()
D = {**MAC_DINH, **KHAI}
for _k in ('moc_follow', 'moc_cskh'):
    D[_k] = {int(n): v for n, v in sorted(D[_k].items(), key=lambda x: int(x[0]))}
MA, TEN = D['ma'], D['ten']
TRUONG = D['truong']
O = {t['khoa']: t for t in TRUONG}
RIENG = ('api', 'js', 'css', 'js_sau')


def cho_giao_dien():
    """Phần khai báo gửi ra trình duyệt."""
    return {k: v for k, v in D.items() if k not in RIENG and k != 'san_pham'}


def cot_truong():
    """'khoa kiểu, ...' cho các ô hồ sơ của dự án."""
    return ', '.join(f"{t['khoa']} {KIEU[t['kieu']]}" for t in TRUONG)


def _nap(ten):
    """Mô-đun riêng của dự án (gói 'da'), None nếu dự án không có tệp đó."""
    if not os.path.isfile(os.path.join(THU_MUC, ten + '.py')):
        return None
    if 'da' not in sys.modules:
        spec = importlib.util.spec_from_loader('da', loader=None, is_package=True)
        goi = importlib.util.module_from_spec(spec)
        goi.__path__ = [THU_MUC]
        sys.modules['da'] = goi
    return importlib.import_module('da.' + ten)


@lru_cache(1)
def du_lieu():
    return _nap('du_lieu')


@lru_cache(1)
def luat():
    from .luat import Luat
    m = _nap('luat')
    return m.Luat() if m else Luat()


def nap_api():
    for m in D['api']:
        if _nap(m) is None:
            raise SystemExit(f'Thiếu tệp {m}.py của dự án {TEN}')


def tep_kich_ban():
    f = os.path.join(THU_MUC, 'kich_ban.json')
    return f if os.path.isfile(f) else os.path.join(MAU, 'kich_ban.json')


def _kiem_luc_mo():
    loi = kiem(KHAI, None if THU_MUC == os.path.realpath(MAU) else os.path.basename(THU_MUC))
    if THU_MUC == os.path.realpath(MAU):
        loi = [x for x in loi if 'Mã dự án' not in x]
    if loi:
        raise SystemExit(f'Khai báo dự án {TEN} có lỗi: ' + '; '.join(loi))
