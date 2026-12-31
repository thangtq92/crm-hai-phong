"""API vai trò và phân quyền. Chỉ quản lý (role='quanly') sửa được, để không ai tự nâng quyền."""
import json
import secrets

from . import quyen
from .core import Loi, chen, chuoi, doc_int, nhat_ky, one, route, rows


def _chi_quan_ly(x):
    if x.user['role'] != 'quanly':
        raise Loi('Chỉ quản lý được phân quyền', 403)


@route('GET', '/api/vai_tro')
def ds_vai_tro(x):
    """Danh sách vai trò kèm số người dùng. Danh mục quyền để vẽ bảng."""
    _chi_quan_ly(x)
    ds = rows(x.db.execute("""SELECT v.*,(SELECT COUNT(*) FROM users u WHERE u.role=v.id AND u.active=1) so_nguoi,
        (SELECT COUNT(*) FROM users u WHERE u.role=v.id) so_tk  -- kể cả tài khoản đã khóa: còn thì chưa xóa được vai trò
        FROM vai_tro v ORDER BY v.thu_tu,v.ten"""))
    for d in ds:
        d['quyen'] = sorted(quyen.cua(x.db, d['id']), key=quyen.TAT_CA.index)
        d['khoa'] = d['id'] == 'quanly'
        d['co_san'] = d['id'] in quyen.CO_SAN
    return {'ds': ds, 'nhom': [dict(ten=t, quyen=[dict(khoa=k, ten=n, giai=g, can=quyen.CAN.get(k, [])) for k, n, g in q if k not in quyen.KHONG_BAY]) for t, q in quyen.NHOM],
            'mac_dinh': {k: v[2] for k, v in quyen.CO_SAN.items()}, 'chu': x.user.get('chu') is True, 'chu_cap': sorted(quyen.NHAY & set(quyen.TEN)), 'chu_giu': quyen.CHU_GIU}


@route('POST', '/api/vai_tro/luu')
def luu_vai_tro(x):
    """id? (trống = vai trò mới), ten, mo_ta, quyen[]"""
    _chi_quan_ly(x)
    b, ma = x.body, chuoi(x.body.get('id'), 40)
    ten, mo_ta, ds = chuoi(b.get('ten'), 40), chuoi(b.get('mo_ta'), 100), b.get('quyen')
    if ma == 'quanly' and isinstance(ds, list) and all(k in ds for k in quyen.QUAN_LY) and x.user.get('chu') is True:  # vai Quản lý: Chủ chỉ bật, tắt được đúng một quyền Chủ giữ
        co = quyen.CHU_GIU in ds
        if co != (quyen.CHU_GIU in quyen.cua(x.db, ma)):
            x.db.execute('UPDATE vai_tro SET quyen=? WHERE id=?', (json.dumps(quyen.TAT_CA if co else quyen.QUAN_LY), ma))
            nhat_ky(x.db, x.user['id'], 'Đổi phân quyền', f"Quản lý; {'thêm' if co else 'bỏ'}: {quyen.TEN[quyen.CHU_GIU]}")
        return {'id': ma}
    if ma == 'quanly':
        raise Loi('Vai trò Quản lý luôn đủ quyền, không sửa được')
    if not ten:
        raise Loi('Nhập tên vai trò')
    if not isinstance(ds, list) or any(not isinstance(k, str) or k not in quyen.TEN for k in ds):
        raise Loi('Danh sách quyền chưa đúng')
    ds = [k for k in quyen.TAT_CA if k in quyen.hieu_luc(ds)]
    if not any(k in ds for k in quyen.MAN_DU):
        raise Loi('Chọn ít nhất một màn hình, báo cáo hoặc màn marketing')
    moi = [k for k in ds if k in quyen.NHAY and k not in (quyen.cua(x.db, ma) if ma else ())]
    if moi and x.user.get('chu') is not True:
        raise Loi(f"Chỉ Chủ hệ thống cấp được quyền {', '.join(quyen.TEN[k] for k in moi)}", 403)
    trung = one(x.db.execute('SELECT id FROM vai_tro WHERE bo_dau(ten)=bo_dau(?) AND id<>?', (ten, ma)))
    if trung:
        raise Loi(f'Đã có vai trò tên "{ten}"')
    if ma:
        cu = one(x.db.execute('SELECT * FROM vai_tro WHERE id=?', (ma,)))
        if not cu:
            raise Loi('Không tìm thấy vai trò', 404)
        x.db.execute('UPDATE vai_tro SET ten=?,mo_ta=?,quyen=? WHERE id=?', (ten, mo_ta, json.dumps(ds), ma))
        truoc = set(json.loads(cu['quyen']))
        them, bot = [quyen.TEN[k] for k in ds if k not in truoc], [quyen.TEN[k] for k in quyen.TAT_CA if k in truoc and k not in ds]
        nhat_ky(x.db, x.user['id'], 'Đổi phân quyền', '; '.join(filter(None, [ten, them and 'thêm: ' + ', '.join(them), bot and 'bỏ: ' + ', '.join(bot)])))
    else:
        ma = 'vt_' + secrets.token_hex(4)
        tt = doc_int(x.db.execute('SELECT COALESCE(MAX(thu_tu),0)+1 FROM vai_tro').fetchone()[0])
        chen(x.db, 'vai_tro', dict(id=ma, ten=ten, mo_ta=mo_ta, quyen=json.dumps(ds), thu_tu=tt))
        nhat_ky(x.db, x.user['id'], 'Thêm vai trò', ten)
    quyen.quen()
    return {'id': ma}


@route('POST', '/api/vai_tro/xoa')
def xoa_vai_tro(x):
    _chi_quan_ly(x)
    ma = chuoi(x.body.get('id'), 40)
    v = one(x.db.execute('SELECT * FROM vai_tro WHERE id=?', (ma,)))
    if not v or ma in quyen.CO_SAN:
        raise Loi('Không xóa được vai trò này')
    n = x.db.execute('SELECT COUNT(*) FROM users WHERE role=?', (ma,)).fetchone()[0]
    if n:
        raise Loi(f'Còn {n} tài khoản dùng vai trò này. Đổi vai trò cho họ trước')
    x.db.execute('DELETE FROM vai_tro WHERE id=?', (ma,))
    nhat_ky(x.db, x.user['id'], 'Xóa vai trò', v['ten'])
    quyen.quen()
