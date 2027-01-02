"""API cài đặt, tài khoản nhân viên, nhật ký. Mỗi phần một quyền cd_ riêng."""
import json
import re

from . import du_an, noi_bo, quyen, rules
from .core import (CAI_DAT, Loi, bam_mk, cai_dat, chen, chuoi, cong_ngay, doc_int, doc_ngay, ngoai_khoa, nhat_ky, one,
                   phien_ban_cai_dat, route, rows, sua)

SO = {'giam_toi_da_sale': ('Mức sale được giảm', 0, 10_000_000),
      'so_don_trung_thanh': ('Số đơn để thành khách trung thành', 2, 20),
      'so_lan_goi_nho': ('Số lần gọi nhỡ', 1, 10)}
CHU = {'chinh_sach_uu_dai': 'Chính sách ưu đãi', 'chinh_sach_doi_tra': 'Chính sách đổi trả',
       'chinh_sach_giao_hang': 'Chính sách giao hàng'}


def _bat_tat(v, ten):
    if v not in (True, False):  # nhận cả 1/0
        raise Loi(f'{ten} chưa đúng')
    return bool(v)


def _gia_tri(k, v):
    if k in SO:
        return doc_int(v, *SO[k])
    if not isinstance(v, str):
        raise Loi(f'{CHU[k]} phải là chữ')
    v = v.strip()
    if len(v) > 3000:
        raise Loi(f'{CHU[k]} dài quá 3.000 ký tự')
    return v


@route('POST', '/api/cai_dat/luu', quyen='cd_gia')
def luu_cai_dat(x):
    if any(k not in CAI_DAT or (k not in SO and k not in CHU) for k in x.body):
        raise Loi('Có mục cài đặt không hợp lệ')
    cu, moi = cai_dat(x.db), {k: _gia_tri(k, v) for k, v in x.body.items()}
    moi = {k: v for k, v in moi.items() if v != cu[k]}
    for k, v in moi.items():
        x.db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                     (k, json.dumps(v, ensure_ascii=False)))
    if moi:
        ten = {**{k: v[0] for k, v in SO.items()}, **CHU}
        def doc(v):
            return f'{v:,}'.replace(',', '.') if isinstance(v, int) else str(v)[:80] or '(trống)'
        nhat_ky(x.db, x.user['id'], 'Đổi cài đặt', '; '.join(f'{ten[k]}: {doc(cu[k])} → {doc(v)}' for k, v in moi.items()))
    return {'ok': True, 'settings': cai_dat(x.db), 'cd_v': phien_ban_cai_dat(x.db)}


# ---------- Nhân viên ----------
def _duoi_quyen(x, role):
    """Người gọi được tạo, sửa tài khoản có vai trò này không: chỉ khi quyền của nó không hơn quyền của mình."""
    return x.user['role'] == 'quanly' or (role != 'quanly' and quyen.cua(x.db, role) <= x.user['quyen'])


def _cap_duoc(x, role):
    """Người gọi gán được vai này không. Vai Quản lý, xem hết, xuất khách: chỉ Chủ hệ thống. Chủ dự án quyết ngày 31/12/2026."""
    return _duoi_quyen(x, role) and (x.user.get('chu') is True or not quyen.nhay(x.db, role))


def _giu_chu(x, uid):
    """Hồ sơ này có phải của Chủ hệ thống không, để người khác không khóa, không hạ vai được. Trung tâm ký kèm danh sách ở đúng hai đường nhân viên;
    thiếu danh sách thì coi như có, thà chặn nhầm."""
    if x.user.get('chu') is True or not noi_bo.CO:  # chạy riêng: Chủ là vai Quản lý, đã có _duoi_quyen giữ
        return False
    cs = x.user.get('cs')
    return not isinstance(cs, list) or uid in cs


@route('GET', '/api/nhan_vien', quyen='cd_nhan_vien')
def nhan_vien(x):
    """ds[].sua = người gọi sửa được tài khoản này. vai_tro = các vai trò người gọi được gán, kèm có được chia khách không."""
    ds = rows(x.db.execute(f"""SELECT id,name,username,role,active,pw IS NOT NULL co_mk,
        {noi_bo.DANG_GIU} so_khach
        FROM users u ORDER BY active DESC, role='quanly' DESC, name, id"""))
    for d in ds:
        d['co_mk'], d['sua'], d['chu'] = bool(d['co_mk']), _duoi_quyen(x, d['role']), _giu_chu(x, d['id'])
        d['mo_duoc'] = _cap_duoc(x, d['role'])
    vt = [r[0] for r in x.db.execute('SELECT id FROM vai_tro ORDER BY thu_tu,ten')]
    return {'ds': ds, 'vai_tro': [dict(id=v, nhan_khach=quyen.la_sale(x.db, v)) for v in vt if _cap_duoc(x, v)]}


@route('POST', '/api/nhan_vien/luu', quyen='cd_nhan_vien')
def luu_nhan_vien(x):
    b, cu, mk = x.body, None, str(x.body.get('password') or '')
    if noi_bo.CO and (not b.get('id') or mk or 'username' in b):  # tài khoản đăng nhập do Trung tâm giữ
        raise Loi('Thêm người, đổi tên đăng nhập và mật khẩu ở Trung tâm', 403)
    if mk and not 8 <= len(mk) <= 200:
        raise Loi('Mật khẩu cần ít nhất 8 ký tự' if len(mk) < 8 else 'Mật khẩu dài quá 200 ký tự')
    if mk:  # băm trước mọi phép kiểm: lúc băm có nhả khóa, kiểm trước thì tài khoản có thể đã bị người khác đổi
        with ngoai_khoa():
            bam = bam_mk(mk)
    if b.get('id'):
        cu = one(x.db.execute('SELECT * FROM users WHERE id=?', (doc_int(b['id'], 'Mã nhân viên'),)))
        if not cu:
            raise Loi('Không tìm thấy nhân viên', 404)
    # Sửa: trường nào không gửi lên thì giữ nguyên
    goc = cu or {'name': '', 'username': None, 'role': quyen.VAI_MOI, 'active': 1, 'pw': None}
    ten = chuoi(b.get('name', goc['name']), 80)
    un = chuoi(b.get('username', goc['username']), 200).lower() or None
    role = b.get('role', goc['role'])
    active = int(_bat_tat(b.get('active', goc['active']), 'Trạng thái tài khoản'))
    if not ten:
        raise Loi('Nhập tên nhân viên')
    if not x.db.execute('SELECT 1 FROM vai_tro WHERE id=?', (role if isinstance(role, str) else '',)).fetchone():
        raise Loi('Chọn vai trò')
    if x.user['role'] != 'quanly':  # không tự nâng quyền: chỉ đụng được tài khoản có quyền không hơn mình
        for v in {role, cu['role']} if cu else {role}:
            if not _duoi_quyen(x, v):
                raise Loi('Tài khoản này có quyền cao hơn bạn, chỉ quản lý sửa được', 403)
        if cu and cu['id'] == x.user['id'] and role != cu['role']:
            raise Loi('Không thể tự đổi vai trò của mình')
    doi_vai, mo_lai = not cu or role != cu['role'], bool(cu and active and not cu['active'])
    if (doi_vai or mo_lai) and not _cap_duoc(x, role):
        raise Loi('Vai trò này quản lý dự án, xem được cả đội hoặc xuất được khách. Chỉ Chủ hệ thống cấp được' if doi_vai else 'Người này giữ vai xem được cả đội. Chỉ Chủ hệ thống mở khóa được', 403)
    if cu and (doi_vai or active != cu['active']) and _giu_chu(x, cu['id']):
        raise Loi('Đây là Chủ hệ thống. Quản lý dự án không khóa, không đổi vai được', 403)
    # Tài khoản chưa có mật khẩu (dữ liệu mẫu) được phép chưa có tên đăng nhập
    if not noi_bo.CO and (un or not cu or cu['pw'] or mk) and not re.fullmatch(r'[a-z0-9._-]{3,40}', un or ''):
        raise Loi('Tên đăng nhập từ 3 đến 40 ký tự, chỉ gồm chữ không dấu, số và . _ -')
    if un:
        trung = one(x.db.execute('SELECT name FROM users WHERE username=? AND id<>?', (un, cu['id'] if cu else 0)))
        if trung:
            raise Loi(f'Tên đăng nhập "{un}" đã có người dùng: {trung["name"]}')
    if cu and cu['id'] == x.user['id'] and (not active or (cu['role'] == 'quanly' and role != 'quanly')):
        raise Loi('Không thể tự khóa hoặc tự hạ quyền tài khoản của mình')

    giao = doc_int(b.get('giao_cho'), 'Người nhận khách') or None
    if giao and (not cu or giao == cu['id']):
        raise Loi('Chọn người khác để nhận khách')
    rules.can_nguoi_nhan(x.db, giao)
    if giao and not x.co('khach_giao', 'hm_giao'):
        raise Loi('Bạn chưa được mở quyền giao khách', 403)

    d = dict(name=ten, username=un, role=role, active=active)
    if mk:
        # Có mật khẩu là tài khoản dùng thật: bỏ dấu mẫu để không bị xóa cùng dữ liệu mẫu
        d.update(pw=bam, mau=0)
    if cu and active != cu['active']:
        d['khoa_boi'] = '' if active else 'da'  # dự án khóa thì Trung tâm mở khóa không tự mở lại ở đây
    if cu and (active != cu['active'] or not active and giao):
        d['nhan_thay'] = None if active else giao  # khách mới gắn cho người đã nghỉ thì về người này
    if cu:
        uid = cu['id']
        sua(x.db, 'users', uid, d)
        if mk or not active:
            # Tự đổi mật khẩu thì giữ phiên đang dùng
            giu = x.user['token'] if uid == x.user['id'] else ''
            x.db.execute('DELETE FROM sessions WHERE user_id=? AND token<>?', (uid, giu))
        if not active and du_an.DV:
            noi_bo.dich_vu.nghi(x.db, uid, giao, x.user['id'])
        if not active and giao:  # nghỉ việc: chuyển khách và việc cho người khác luôn
            for r in x.db.execute('SELECT * FROM customers WHERE owner_id=?', (uid,)).fetchall():
                rules.giao_khach(x.db, dict(r), giao, x.user['id'])
            rules.chuyen_viec(x.db, uid, giao)
    else:
        uid = chen(x.db, 'users', d)
    viec = 'Thêm nhân viên' if not cu else 'Khóa tài khoản' if cu['active'] and not active else 'Sửa nhân viên'
    nhat_ky(x.db, x.user['id'], viec, ten + (', đổi mật khẩu' if mk and cu else ''))
    if not x.db.execute(f"SELECT 1 FROM users WHERE role='quanly' AND active=1{'' if noi_bo.CO else ' AND pw IS NOT NULL'}").fetchone():
        raise Loi('Phải còn ít nhất một quản lý đang hoạt động' + ('' if noi_bo.CO else ' và có mật khẩu'))
    return {'id': uid}


@route('GET', '/api/nhat_ky', quyen='cd_nhat_ky')
def xem_nhat_ky(x):
    """trang, moi_trang (50), user_id, tu, den (kể cả ngày đến)"""
    trang, moi = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 50, 'Số dòng', 1, 100)
    tu, den = doc_ngay(x.q.get('tu'), 'Từ ngày', False), doc_ngay(x.q.get('den'), 'Đến ngày', False)
    loc = [('n.user_id=?', x.q.get('user_id') and doc_int(x.q['user_id'], 'Nhân viên')), ('n.created>=?', tu), ('n.created<?', den and cong_ngay(den, 1))]
    dk, a = ' AND '.join(['1=1', *(k for k, v in loc if v)]), [v for _, v in loc if v]
    return {'ds': rows(x.db.execute(f"""SELECT n.*,u.name user_name,c.name khach FROM nhat_ky n LEFT JOIN users u ON u.id=n.user_id
            LEFT JOIN customers c ON c.id=n.customer_id WHERE {dk} ORDER BY n.created DESC,n.id DESC LIMIT ? OFFSET ?""", [*a, moi, (trang - 1) * moi])),
            'tong': x.db.execute(f'SELECT COUNT(*) FROM nhat_ky n WHERE {dk}', a).fetchone()[0]}
