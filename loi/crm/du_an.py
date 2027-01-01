"""Dự án đang chạy: đọc khai báo du_an/<ma>/du_an.json, nạp luật, dữ liệu và phần riêng. Xem GIAO-KEO.md mục 1 và 3.

Lõi không biết tên dự án nào. Khác nhau thì khai trong du_an.json, thay hàm trong luat.py, hoặc viết phần riêng trong thư mục dự án.
"""
import datetime as dt
import importlib
import importlib.util
import json
import os
import re
import sys
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOC = os.path.dirname(ROOT)
# Máy chủ để dự án ngoài thư mục mã (HP_DU_AN), khung mẫu nằm cùng chỗ đó
MAU = os.path.join(os.environ.get('HP_DU_AN') or '', '_mau')
if not os.path.isfile(os.path.join(MAU, 'du_an.json')):
    MAU = os.path.join(GOC, 'du_an', '_mau')
CAM = {'trung-tam', 'tt', 'doi-tac', 'dt', 'api', 'noi-bo', 'goi', 'img', 'js', 'css', 'da'}
KIEU = {'chu': "TEXT DEFAULT ''", 'dai': "TEXT DEFAULT ''", 'chon': "TEXT DEFAULT ''", 'ngay': "TEXT DEFAULT ''",
        'nhieu': "TEXT NOT NULL DEFAULT '[]'", 'so': 'INTEGER NOT NULL DEFAULT 0', 'co': 'INTEGER NOT NULL DEFAULT 0'}

LOAI = {'ban_le': 'Bán lẻ', 'dich_vu': 'Dịch vụ'}  # loại dự án: quyết định bộ màn, bộ quyền, API được nạp. Thiếu thì là bán lẻ
MAC_DINH = {
    'loai': 'ban_le',
    'dich_vu': {},  # chỉ loại Dịch vụ: khach, doi_lam (đội làm bên ngoài), nhom, giai_doan, hang_muc, cau_cam. Ba mục cuối chỉ nạp một lần lúc mở dự án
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
    'hang_mau': [],  # [{ten, gia}] tối đa 9: món dùng khi tạo dữ liệu mẫu mà dự án chưa khai sản phẩm; rỗng thì dùng năm món chung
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


def _kiem_dich_vu(d):
    v, loi = d.get('dich_vu') or {}, []
    if not _chuoi(v.get('khach'), 60):
        loi.append('Nhập tên khách hàng, tối đa 60 ký tự')
    if not isinstance(v.get('doi_lam', ''), str) or len(v.get('doi_lam', '')) > 60:
        loi.append('Tên đội làm phía khách tối đa 60 ký tự')
    ds = {k: v.get(k, []) for k in ('nhom', 'giai_doan', 'hang_muc', 'cau_cam')}
    if any(not isinstance(x, list) for x in ds.values()):
        return [*loi, 'Kế hoạch của dự án chưa đúng dạng']
    if len(ds['nhom']) > 30 or len(ds['giai_doan']) > 40 or len(ds['hang_muc']) > 300 or len(ds['cau_cam']) > 200:
        loi.append('Tối đa 40 giai đoạn, 300 hạng mục, 30 loại, 200 câu cấm')
    if not all(_chuoi(x, 40) for x in ds['nhom']) or not all(_chuoi(x, 160) for x in ds['cau_cam']):
        loi.append('Tên loại hạng mục, câu cấm không được trống')
    for g in ds['giai_doan']:
        if not isinstance(g, dict) or not _chuoi(g.get('ten'), 80) or not all(_ngay(g.get(k, '')) for k in ('tu', 'den')) or g.get('tu') and g.get('den') and g['tu'] > g['den']:
            loi.append('Mỗi giai đoạn cần tên, ngày kết thúc phải sau ngày bắt đầu')
            break
    for h in ds['hang_muc']:
        if not isinstance(h, dict) or not _chuoi(h.get('ten'), 160) or not _ngay(h.get('han', '')) or not isinstance(h.get('nhom', ''), str) or len(h.get('nhom', '')) > 40 \
                or 'gd' in h and (not isinstance(h['gd'], int) or isinstance(h['gd'], bool) or not 0 <= h['gd'] < len(ds['giai_doan'])) or not isinstance(h.get('khach_duyet', True), bool):
            loi.append('Mỗi hạng mục cần tên, giai đoạn và hạn phải đúng')
            break
    return loi


def _ngay(s):
    """'' hoặc YYYY-MM-DD có thật."""
    try:
        return s == '' or bool(re.fullmatch(r'\d{4}-\d\d-\d\d', s) and dt.date.fromisoformat(s))
    except (TypeError, ValueError):
        return False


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
    if d.get('loai', 'ban_le') not in LOAI:
        loi.append('Loại dự án chưa đúng')
    if loi:
        return loi
    if d.get('loai') == 'dich_vu':
        loi += _kiem_dich_vu(d)
    hm = d.get('hang_mau', [])
    if len(hm) > 9 or any(not isinstance(s, dict) or not _chuoi(s.get('ten'), 60) or type(s.get('gia')) is not int or not 1000 <= s['gia'] <= 10**9 for s in hm):
        loi.append('Tối đa 9 hàng mẫu, mỗi món cần tên và giá')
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
    if any(k not in KET_NOI or not isinstance(v, dict) or not re.fullmatch(r'\d{0,20}', str(v.get('shop', ''))) or any(not isinstance(v.get(c, False), bool) for c in ('giu_don_cu', 'day', 'cho_rieng', 'ads_can_id'))
           or not re.fullmatch(r'(\d{4}-\d\d-\d\d)?', str(v.get('tinh_tu', ''))) for k, v in d.get('ket_noi', {}).items()):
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
D['tat_man'] = [*D['tat_man'], *filter(None, os.environ.get('HP_TAT_MAN', '').split(','))]  # màn không có trong gói của khách thuê, Trung tâm gửi sang lúc mở dự án
for _k in ('moc_follow', 'moc_cskh'):
    D[_k] = {int(n): v for n, v in sorted(D[_k].items(), key=lambda x: int(x[0]))}
MA, TEN = D['ma'], D['ten']
DV = D['loai'] == 'dich_vu'
# Giao hạng mục Kế hoạch cho nhân sự AI là gọi AI thật, tốn tiền. Chủ dự án chưa duyệt (02/01/2027) nên tắt sẵn. Chỉ mở khi chủ dự án duyệt: đặt CRM_AI_KE_HOACH=1 cho máy chủ
AI_KE_HOACH = os.environ.get('CRM_AI_KE_HOACH') == '1'
TRUONG = D['truong']
O = {t['khoa']: t for t in TRUONG}
RIENG = ('api', 'js', 'css', 'js_sau', 'hang_mau')


def cho_giao_dien():
    """Phần khai báo gửi ra trình duyệt."""
    d = {k: v for k, v in D.items() if k not in RIENG and k != 'san_pham'}
    d['dich_vu'] = {k: D['dich_vu'].get(k, '' if k != 'nhom' else []) for k in ('khach', 'doi_lam', 'nhom')} if DV else {}  # kế hoạch đã nằm trong dữ liệu, đọc qua API có kiểm quyền
    if AI_KE_HOACH and DV:
        d['ai_ke_hoach'] = True
    return d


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
    """Của dự án; không có thì khung chung _mau. Trên máy chủ thư mục dự án nằm ngoài gói mã, nên tìm _mau cạnh dự án trước."""
    cac = [os.path.join(d, 'kich_ban.json') for d in (THU_MUC, os.path.join(os.path.dirname(THU_MUC), '_mau'), MAU)]
    return next((f for f in cac if os.path.isfile(f)), cac[-1])


def _kiem_luc_mo():
    loi = kiem(KHAI, None if THU_MUC == os.path.realpath(MAU) else os.path.basename(THU_MUC))
    if THU_MUC == os.path.realpath(MAU):
        loi = [x for x in loi if 'Mã dự án' not in x]
    if loi:
        raise SystemExit(f'Khai báo dự án {TEN} có lỗi: ' + '; '.join(loi))
