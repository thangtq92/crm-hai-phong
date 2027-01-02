"""Phân quyền theo vai trò: danh sách quyền, vai trò có sẵn, cách tính quyền hiệu lực. Nơi duy nhất định nghĩa quyền.

Thêm quyền mới: thêm một dòng vào NHOM, gắn vào API bằng @route(..., quyen='khoa') hoặc x.co('khoa'), ở giao diện dùng App.co('khoa').
"""
import json
from functools import lru_cache

from .du_an import D, DV

# (nhóm, [(khóa, tên, giải thích ngắn)]). Khóa của nhóm "Màn hình" trùng id trang ở giao diện.
NHOM = [
    ('Màn hình', [  # cùng thứ tự với menu (NHOM_MAN trong khoi-dong.js)
        ('dashboard', 'Dashboard', 'Không xem cả đội thì chỉ thấy số của mình'), ('viec', 'Việc hôm nay', ''), ('lich', 'Lịch chăm sóc', ''), ('tro-ly', 'Trợ lý cuộc gọi', ''),
        ('don', 'Đơn hàng', ''), ('khach', 'Khách hàng', ''), ('tien-trinh', 'Tiến trình', ''),
        ('cham-lai', 'Hiệu quả chăm lại', 'Số liệu cả đội'), ('ban-do', 'Bản đồ giao hàng', 'Tiền thu, hoàn, giờ giao từng tỉnh của cả đội'), ('cham-diem', 'Chấm điểm', ''), ('phong-media', 'Phòng Media', 'Kho mẫu, đề bài, kịch bản video')]),
    ('Báo cáo', [
        ('bc_tong_quan', 'Tổng quan', ''), ('bc_doanh_so', 'Doanh số', ''), ('bc_khach_hang', 'Khách hàng', ''), ('bc_san_pham', 'Sản phẩm', ''),
        ('bc_hieu_qua', 'Hiệu quả', 'Nguồn, chiến dịch, phễu'), ('bc_nhan_su', 'Nhân sự', ''), ('bc_hoi_thoai', 'Hội thoại', 'Cuộc gọi, tin nhắn'),
        ('xuat_bc', 'Xuất đơn hàng, báo cáo ra Excel', 'Cột tên, SĐT, địa chỉ khách cần thêm quyền Xuất danh sách khách')]),
    ('Phạm vi', [
        ('xem_het', 'Xem khách và số liệu cả đội', 'Tắt thì chỉ thấy phần mình phụ trách'),
        ('ghi', 'Thêm và sửa dữ liệu', 'Tắt thì chỉ xem, không lưu được gì'),
        ('nhan_khach', 'Được chia khách để chăm', 'Có tên khi chia khách và trong bảng xếp hạng')]),
    ('Khách hàng', [
        ('khach_nhap', 'Nhập khách từ Excel', ''), ('khach_xuat', 'Xuất danh sách khách', 'Tệp có số điện thoại khách'),
        ('khach_giao', 'Giao, chia khách', ''), ('khach_xoa', 'Xóa khách', ''),
        ('khach_mo_lai', 'Mở lại khách đã từ chối', '')]),
    ('Đơn hàng và chăm sóc', [
        ('don_tao', 'Tạo và cập nhật đơn', ''), ('don_giam', 'Giảm giá, duyệt xin giảm', 'Không giới hạn mức giảm'),
        ('don_lui', 'Sửa đơn đã xong', 'Lùi bước, sửa ngày nhận, bỏ thu tiền'),
        ('su_co_xong', 'Kết thúc sự cố', ''), ('diem_cham', 'Chấm điểm cuộc gọi', '')]),
    ('Marketing', [
        ('mkt-noi-dung', 'Nội dung và kênh', 'Lịch đăng, kho bài, nuôi kênh'), ('mkt-quang-cao', 'Quảng cáo', 'Kế hoạch camp, nhập chi phí'),
        ('mkt-nghien-cuu', 'Nghiên cứu thị trường', ''), ('mkt_duyet', 'Duyệt bài đăng', 'Kèm sửa danh sách câu cấm'),
        ('mkt_tien', 'Xem chi phí, lợi nhuận quảng cáo', 'Doanh thu, ROAS, giá vốn gộp. Tắt thì chỉ thấy chi phí mình nhập'),
        ('media_ghi', 'Thêm mẫu, đề bài, kịch bản video', 'Sửa video mình tạo hoặc được giao'), ('media_duyet', 'Duyệt kịch bản, duyệt chi video', 'Sửa được mọi video')]),
    ('Cài đặt', [
        ('cd_gia', 'Giá và chính sách', ''), ('cd_nhan_vien', 'Nhân viên', 'Không sửa được tài khoản quản lý'),
        ('cd_du_lieu', 'Sao lưu, dữ liệu mẫu', ''), ('cd_tien', 'Bật kết nối, đặt trần tiền', 'Bật Facebook thật, trần quảng cáo, trần AI, bật tắt chat và POS. Ban đầu chỉ Chủ hệ thống có'),
        ('cd_nhat_ky', 'Nhật ký', '')]),
]
CO_CHAT = 'chat' in D['ket_noi']  # dự án có nối hội thoại Pancake
if CO_CHAT:
    NHOM[0][1].insert(1, ('tin-nhan', 'Tin nhắn khách', 'Hội thoại Pancake của mình và khách chưa ai phụ trách'))
CO_ADS_RIENG = 'api_ads' in D['api']  # dự án đã có nhóm Quảng cáo riêng (Msmile): không dùng màn quảng cáo chung
if CO_ADS_RIENG:
    NHOM = [(n, [q for q in ds if q[0] not in ('mkt-quang-cao', 'mkt_tien')]) for n, ds in NHOM]
    # Số này đổi hoa hồng của cả đội nên để quyền riêng. Lúc đầu chỉ Quản lý có, vai trò khác quản lý bật ở Phân quyền
    next(ds for n, ds in NHOM if n == 'Cài đặt').insert(1, ('cd_hoan', 'Sửa tỷ lệ hoàn từng kỳ', 'Số dùng tính tỷ lệ ads, hoa hồng của mọi người'))
if DV:
    from . import dv_quyen
    NHOM = list(dv_quyen.NHOM)
NHOM += [(n, [tuple(q) for q in ds]) for n, ds in D['quyen']]
TAT_CA = [k for _, ds in NHOM for k, _, _ in ds]
TEN = {k: t for _, ds in NHOM for k, t, _ in ds}
CHU_GIU = 'cd_tien'  # Chủ hệ thống luôn có, vai khác (kể cả Quản lý) chỉ có khi Chủ bật cho. Chủ dự án quyết ngày 31/12/2026
QUAN_LY = [k for k in TAT_CA if k != CHU_GIU]
NHAY = frozenset({'xem_het', 'khach_xuat', CHU_GIU})  # chỉ Chủ hệ thống cấp được, cùng vai Quản lý
BAO_CAO = [k for k in TAT_CA if k.startswith('bc_')]
# Quyền chỉ mở một phần của màn Báo cáo. Dự án tắt màn đó thì không bày ra ở Phân quyền; các quyền bc_ còn lại vẫn mở số trên Dashboard, Đối chiếu POS
KHONG_BAY = {'bc_san_pham', 'bc_nhan_su', 'bc_hoi_thoai'} if 'bao-cao' in D['tat_man'] else set()
# Màn có mở hồ sơ, ghi kết quả gọi, thêm việc cho khách. Không mở màn nào ở đây thì không đọc, không ghi được khách qua API, kể cả khi có xem_het.
# Dự án có màn riêng về khách thì tự thêm quyền của màn đó vào danh sách này (xem du_an/msmile/api_khai_thac.py)
MAN_KHACH = ['khach', 'tien-trinh', 'tro-ly', 'don', 'lich', 'viec']

# Quyền cần có quyền khác đi kèm; thiếu thì coi như không có
CAN = {'media_ghi': ['phong-media', 'ghi'], 'media_duyet': ['phong-media', 'ghi'], 'mkt_duyet': ['mkt-noi-dung', 'ghi'], 'mkt_tien': ['mkt-quang-cao'], 'cham-lai': ['xem_het'], 'ban-do': ['xem_het'], 'khach_xuat': ['xem_het'], 'khach_giao': ['xem_het', 'ghi'],
       **{k: ['ghi'] for k in ('khach_nhap', 'khach_xoa', 'khach_mo_lai', 'don_tao', 'don_giam', 'don_lui', 'su_co_xong', 'diem_cham',
                               'cd_gia', 'cd_hoan', 'cd_nhan_vien', 'cd_du_lieu')},
       'cd_tien': ['cd_du_lieu', 'ghi']}

_MAN = [*(['tin-nhan'] if CO_CHAT else []), 'viec', 'khach', 'tien-trinh', 'tro-ly', 'don', 'lich', 'cham-diem']
SALE = [*_MAN, 'dashboard', 'bc_tong_quan', 'bc_doanh_so', 'bc_hoi_thoai', 'ghi', 'nhan_khach', 'khach_nhap', 'don_tao']
MKT = [k for k in ('mkt-noi-dung', 'mkt-quang-cao', 'mkt-nghien-cuu') if k in TEN]
# Vai trò phải có ít nhất một quyền ở đây, để đăng nhập vào là có màn mở được. Dự án có màn marketing riêng thì tự thêm (xem du_an/msmile/api_camp.py)
MAN_DU = [*(q[0] for q in NHOM[0][1]), *BAO_CAO, *MKT]
_MKT_GD = [*MKT, *(k for k in ('mkt_tien',) if k in TEN)]
# id: (tên, mô tả, quyền). 'quanly' luôn đủ quyền và không sửa được
CO_SAN = {
    'quanly': ('Quản lý', 'Toàn quyền, gồm phân quyền', QUAN_LY),
    'giam_doc': ('Giám đốc', 'Xem mọi số liệu, không sửa', ['dashboard', 'cham-lai', 'ban-do', *BAO_CAO, 'khach', 'don', 'cham-diem', 'xem_het', *_MKT_GD]),
    'truong_nhom': ('Trưởng nhóm', 'Chia khách, duyệt giảm giá, chấm điểm', [*_MAN, 'dashboard', 'cham-lai', 'ban-do', *BAO_CAO, 'xem_het', 'ghi', 'nhan_khach', 'khach_nhap',
                    'khach_giao', 'khach_mo_lai', 'don_tao', 'don_giam', 'don_lui', 'su_co_xong', 'diem_cham']),
    'sale': ('Nhân viên sale', 'Chỉ thấy khách của mình', SALE),
    'cskh': ('Chăm sóc khách', 'Khách của mình, không nhập Excel', [k for k in SALE if k != 'khach_nhap']),
    'marketing': ('Marketing', 'Nội dung, quảng cáo, nghiên cứu. Không tự duyệt bài, không thấy khách', ['dashboard', *MKT, 'ghi']),
}

XUAT_SAN = 'giam_doc'  # vai trò có sẵn quyền Xuất báo cáo, cùng các vai trò đã được xuất danh sách khách. Còn lại quản lý bật ở Phân quyền
if DV:  # bộ quyền, vai trò của dự án Dịch vụ thay hẳn bộ bán lẻ ở trên
    CAN, CO_SAN = dict(dv_quyen.CAN), dict(dv_quyen.CO_SAN)
VAI_MOI = 'nv' if DV else 'sale'  # vai mặc định khi thêm người

_vt = D['vai_tro']
for _k, _v in _vt.items():  # dự án khai: vai trò mới, hoặc thêm bớt quyền so với mẫu chung
    _g = CO_SAN.get(_k, (_v.get('ten', _k), _v.get('mo_ta', ''), []))
    _q = _v.get('quyen', _g[2])
    if 'dashboard' not in _q:  # Dashboard là trang chủ chung; dự án không muốn thì khai 'bot': ['dashboard']
        _q = ['dashboard', *_q]
    if _k != 'quanly':
        CO_SAN[_k] = (_v.get('ten', _g[0]), _v.get('mo_ta', _g[1]), [q for q in [*_q, *(x for x in _v.get('them', []) if x not in _q)] if q not in _v.get('bot', [])])
if 'quyen' in _vt.get('marketing', {}):  # dự án khai riêng quyền marketing thì vẫn có thêm các màn chung
    _t, _m, _q = CO_SAN['marketing']
    CO_SAN['marketing'] = (_t, _m, [*_q, *(k for k in MKT if k not in _q and k not in _vt['marketing'].get('bot', []))])
if 'xuat_bc' in TEN:
    CO_SAN = {k: (t, m, [*q, 'xuat_bc'] if (k == XUAT_SAN or 'khach_xuat' in q) and 'xuat_bc' not in [*q, *_vt.get(k, {}).get('bot', [])] else q) for k, (t, m, q) in CO_SAN.items()}


def hieu_luc(ds):
    """Bỏ khóa lạ và quyền thiếu quyền đi kèm."""
    co = {k for k in ds if k in TEN}
    return {k for k in co if all(c in co for c in CAN.get(k, ()))}


@lru_cache(256)
def _tinh(ds):
    return frozenset(hieu_luc(json.loads(ds)))


def quen():
    """Còn giữ cho mã cũ gọi. Quyền luôn đọc từ bảng vai_tro nên đổi vai trò là có hiệu lực ngay."""


def cua(db, role):
    return _cua(role, db.execute('SELECT quyen FROM vai_tro WHERE id=?', (role,)).fetchone())


def _cua(role, r):
    if role == 'quanly':  # luôn đủ quyền, trừ quyền Chủ giữ: có khi Chủ đã bật
        return frozenset(TAT_CA if r and CHU_GIU in json.loads(r[0]) else QUAN_LY)
    return _tinh(r[0]) if r else frozenset()  # vai trò lạ: không có quyền gì


def nguoi_that(db, khoa):
    """Tập người thật đang hoạt động có quyền này. Dùng để biết còn ai khác duyệt được không: tài khoản mẫu, tài khoản khóa không duyệt thay ai được."""
    vai = {}
    return {i for i, r in db.execute('SELECT id,role FROM users WHERE active=1 AND mau=0').fetchall() if khoa in (vai.get(r) or vai.setdefault(r, cua(db, r)))}


def cua_nguoi(db, role, chu):
    """Quyền của người đang gọi. Chủ hệ thống có thêm quyền Chủ giữ, khi vai của họ đủ quyền đi kèm."""
    q = cua(db, role)
    return q | {CHU_GIU} if chu and all(k in q for k in CAN[CHU_GIU]) else q


def nhay(db, role):
    """Vai chỉ Chủ hệ thống cấp được: Quản lý, hoặc vai xem hết, xuất khách, giữ trần tiền."""
    return role == 'quanly' or bool(NHAY & cua(db, role))


def nguoi_khac(db, lam, *khoa):
    """[{id, name}] người duyệt được mà không phải người làm: đang hoạt động, không phải tài khoản mẫu, vai có đủ các quyền này. lam: mã những người đã làm."""
    ds = db.execute('SELECT u.id,u.name,u.role,v.quyen FROM users u LEFT JOIN vai_tro v ON v.id=u.role WHERE u.active=1 AND u.mau=0 ORDER BY u.name,u.id').fetchall()
    return [{'id': i, 'name': ten} for i, ten, vai, q in ds if i not in lam and all(k in _cua(vai, q and (q,)) for k in khoa)]


def tu_duyet(db, lam, uid, *khoa):
    """Luật tự duyệt chung (bài đăng, giá bán, phiếu nhập kho): '' khi uid không nằm trong người làm; 'chan' khi có làm và còn người khác duyệt được; 'mot_minh' khi không còn ai khác."""
    if uid not in lam:
        return ''
    return 'chan' if nguoi_khac(db, lam, *khoa) else 'mot_minh'


TU_DUYET = ', tự duyệt vì không còn ai khác duyệt được'  # câu ghi vào Nhật ký khi người làm tự duyệt


def ke_ten(ds, toi_da=3):
    """'Lan, Hoa và 2 người khác' từ [{name}]."""
    return ', '.join(d['name'] for d in ds[:toi_da]) + (f' và {len(ds) - toi_da} người khác' if len(ds) > toi_da else '')


def can_tien(x):
    """Bật Facebook thật, trần tiền quảng cáo, trần tiền AI, bật tắt chat và POS."""
    from .core import Loi  # core nạp tệp này trước
    if not co(x.user, CHU_GIU):
        raise Loi(f'Chỉ Chủ hệ thống, hoặc người được Chủ mở quyền "{TEN[CHU_GIU]}", làm được việc này', 403)


def la_sale(db, role):
    """Vai trò được chia khách. Quản lý không tính, trừ khi tự nhận khách."""
    return role != 'quanly' and 'nhan_khach' in cua(db, role)


def la_quan_ly(db, role):
    """Cấp quản lý: vai Quản lý, và vai xem cả đội mà không được chia khách. Không đứng tên trong danh sách, bộ lọc, xếp hạng sale."""
    q = cua(db, role)
    return role == 'quanly' or 'xem_het' in q and 'nhan_khach' not in q


def ds_quan_ly(db):
    """Mã của mọi người cấp quản lý, gồm tài khoản đã khóa: đơn cũ của họ vẫn gom được."""
    vai = {r[0] for r in db.execute('SELECT DISTINCT role FROM users') if la_quan_ly(db, r[0])}
    return {r[0] for r in db.execute('SELECT id,role FROM users') if r[1] in vai}


def loc_quan_ly(db, cot):
    """Điều kiện lọc owner=ql: (câu, tham số) cho cột mã người."""
    return f'{cot} IN(SELECT value FROM json_each(?))', [json.dumps(sorted(ds_quan_ly(db)))]


def co(user, *khoa):
    """Người dùng có ít nhất một quyền trong danh sách. user['quyen'] do server.py gắn; thiếu thì lấy theo vai trò có sẵn."""
    q = user.get('quyen')
    if q is None:
        q = hieu_luc(CO_SAN[user['role']][2]) if user['role'] in CO_SAN else set()
    return any(k in q for k in khoa)


def tao_san(db):
    """Thêm vai trò có sẵn khi bảng còn trống."""
    if db.execute('SELECT 1 FROM vai_tro').fetchone() is None:
        db.executemany('INSERT INTO vai_tro(id,ten,mo_ta,quyen,thu_tu) VALUES(?,?,?,?,?)',
                       [(k, t, m, json.dumps(q), i) for i, (k, (t, m, q)) in enumerate(CO_SAN.items())])
    if DV:  # các lần nâng cấp dưới đây chỉ dành cho dữ liệu bán lẻ có từ trước
        from . import dv_quyen
        # Màn thêm sau này không tự mở cho vai trò đã có: quản lý tự bật ở Phân quyền
        dv_quyen.them_vai(db)
        return
    # Một lần duy nhất: mở Dashboard cho các vai trò đã có từ trước. Sau đó quản lý tắt vai trò nào thì giữ nguyên
    if db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_dashboard_chung','1')").rowcount:
        for k, q in db.execute("SELECT id,quyen FROM vai_tro WHERE id<>'quanly'").fetchall():
            q = json.loads(q)
            if 'dashboard' not in q and 'dashboard' not in _vt.get(k, {}).get('bot', []):
                db.execute('UPDATE vai_tro SET quyen=? WHERE id=?', (json.dumps(['dashboard', *q]), k))
    # Một lần duy nhất: mở Tin nhắn khách cho các vai trò đang được lên đơn
    if CO_CHAT and db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_tin_nhan_chung','1')").rowcount:
        for k, q in db.execute("SELECT id,quyen FROM vai_tro WHERE id<>'quanly'").fetchall():
            q = json.loads(q)
            if 'don_tao' in q and 'tin-nhan' not in q and 'tin-nhan' not in _vt.get(k, {}).get('bot', []):
                db.execute('UPDATE vai_tro SET quyen=? WHERE id=?', (json.dumps(['tin-nhan', *q]), k))
    # Một lần duy nhất: mở Bản đồ giao hàng cho Giám đốc, Trưởng nhóm. Vai trò khác dù đang xem cả đội cũng không tự có, quản lý bật ở Phân quyền
    if db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_ban_do_chung','1')").rowcount:
        for k, q in db.execute("SELECT id,quyen FROM vai_tro WHERE id IN('giam_doc','truong_nhom')").fetchall():
            q = json.loads(q)
            if 'ban-do' not in q and 'xem_het' in q and 'ban-do' not in _vt.get(k, {}).get('bot', []):
                db.execute('UPDATE vai_tro SET quyen=? WHERE id=?', (json.dumps([*q, 'ban-do']), k))
    # Một lần duy nhất: quyền Xuất báo cáo tách riêng, mở cho Giám đốc và vai trò đang được xuất danh sách khách
    if db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_xuat_bc','1')").rowcount:
        for k, q in db.execute("SELECT id,quyen FROM vai_tro WHERE id<>'quanly'").fetchall():
            q = json.loads(q)
            if (k == XUAT_SAN or 'khach_xuat' in q) and 'xuat_bc' not in [*q, *_vt.get(k, {}).get('bot', [])]:
                db.execute('UPDATE vai_tro SET quyen=? WHERE id=?', (json.dumps([*q, 'xuat_bc']), k))
    # Một lần duy nhất: mở nhóm Marketing cho dữ liệu cũ, thêm vai trò Marketing nếu chưa có. Sau đó quản lý chỉnh hay xóa thì giữ nguyên
    if db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_marketing_chung','1')").rowcount:
        for k, them in (('marketing', MKT), ('giam_doc', _MKT_GD)):
            r = db.execute('SELECT quyen FROM vai_tro WHERE id=?', (k,)).fetchone()
            if r:
                q = json.loads(r[0])
                moi = [*q, *(m for m in them if m not in q and m not in _vt.get(k, {}).get('bot', []))]
                if moi != q:
                    db.execute('UPDATE vai_tro SET quyen=? WHERE id=?', (json.dumps(moi), k))
            elif k == 'marketing':
                ten, mo_ta, q = CO_SAN[k]
                if any(t[0].strip().lower() == ten.lower() for t in db.execute('SELECT ten FROM vai_tro')):
                    ten += ' (có sẵn)'
                db.execute('INSERT INTO vai_tro(id,ten,mo_ta,quyen,thu_tu) VALUES(?,?,?,?,(SELECT COALESCE(MAX(thu_tu),0)+1 FROM vai_tro))', (k, ten, mo_ta, json.dumps(q)))
