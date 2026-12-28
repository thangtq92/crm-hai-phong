"""Trưởng phòng, quản lý trực tiếp đề xuất mục tiêu cho phòng mình, người của mình; người đặt được mục tiêu duyệt hoặc trả lại.
Không ai duyệt đề xuất của mình, không duyệt con số mình không được thấy. Thêm: sửa một chạm số gõ nhầm đơn vị."""
from . import mt_luu as L
from . import mt_so, mt_tien, nen, thong_bao
from . import muc_tieu as T
from . import ns_nen as N
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, route, rows, sua


# ---------- Quyền ----------
def de_xuat_duoc(u):
    """{phong: [mã phòng], nguoi: {mã tài khoản}} mà người này được đề xuất mục tiêu, None nếu không quản lý ai."""
    from . import giao_viec
    n = N.cua(u)
    if not n:
        return None
    truong, duoi = [r[0] for r in N.db().execute('SELECT id FROM phong WHERE truong_id=? AND an=0', (n['id'],))], giao_viec.duoi(u)
    if not truong and not duoi:
        return None
    return {'phong': sorted({*truong, *([n['phong_id']] if duoi and n['phong_id'] else [])}), 'nguoi': duoi | {u['id']}}


def duoc_dat(x):
    return x.la('chu', *T.DAT) or de_xuat_duoc(x.user) is not None


def can_dat(x):
    if not duoc_dat(x):
        raise Loi('Chỉ người quản lý dùng được phần này', 403)


# ---------- Đề xuất, duyệt ----------
def _nguoi_duyet(tru):
    return [r[0] for r in nen.db().execute(f"SELECT id FROM tai_khoan WHERE hoat_dong=1 AND vai_he_thong IN('chu',{','.join('?' * len(T.DAT))}) AND id<>?", (*T.DAT, tru))]


@route('POST', '/tt/api/muc-tieu/de-xuat')
def de_xuat(x):
    """Như POST /tt/api/muc-tieu, dành cho trưởng phòng và quản lý trực tiếp. Chưa có hiệu lực cho tới khi được duyệt. Sửa đề xuất đang chờ hoặc bị trả lại thì gửi kèm id."""
    duoc = de_xuat_duoc(x.user)
    if duoc is None:
        raise Loi('Chỉ trưởng phòng, quản lý trực tiếp đề xuất được mục tiêu', 403)
    kq, m, _, _ = L.ghi_het(x, L.CHO, duoc)
    nhat_ky(x.user['id'], 'Đề xuất mục tiêu', f"{mt_so.chu_ky(m['quy'])}: {m['o']['ten']}")
    thong_bao.bao('mt_duyet', _nguoi_duyet(x.user['id']), 'Có đề xuất mục tiêu chờ duyệt', f"{x.user['ten']}: {m['o']['ten']}", f'muc-tieu?tab=muc-tieu&quy={m["quy"]}&mt={kq["id"]}', 'Xem đề xuất', 'Mục tiêu', khoa=f'mt-duyet:{kq["id"]}:{bay_gio()}')
    return kq


def _duyet(u, m, dong_y, ly_do):
    """Duyệt hoặc trả lại đề xuất cùng các phần chia đi kèm."""
    if m['tao_boi'] == u['id']:
        raise Loi('Không tự duyệt đề xuất của mình. Nhờ người khác có quyền duyệt', 403)
    kq, thay = rows(nen.db().execute(T.COT.replace('m.bo=0', 'm.bo=?') + ' AND (m.id=? OR m.cha_id=?)', (m['bo'], m['id'], m['id']))), T.xem_so(u)
    if dong_y and not all(thay(k) for k in kq):
        raise Loi('Đề xuất này có số của dự án bạn không thuộc nên bạn không duyệt được. Nhờ Chủ hệ thống duyệt', 403)
    with ghi() as d:
        if not d.execute('UPDATE muc_tieu SET bo=?,tra=?,duyet_boi=?,ban=ban+1 WHERE id=? AND bo=?', (0 if dong_y else L.TRA, ly_do, u['id'], m['id'], L.CHO)).rowcount:
            raise Loi('Đề xuất này vừa được xử lý', 409)
        con = rows(d.execute('SELECT * FROM muc_tieu WHERE cha_id=? AND bo=?', (m['id'], L.CHO)))
        if dong_y:
            if m['cha_id']:
                L.xet_cha(d, m['id'], m['cha_id'], m['quy'], m['cap'])
            for i in (m, *con):
                L.con_cho(d, m['quy'], i, 0, i['id'])
        d.execute('UPDATE muc_tieu SET bo=?,duyet_boi=? WHERE cha_id=? AND bo=?', (0 if dong_y else L.TRA, u['id'], m['id'], L.CHO))
    if dong_y:
        mt_so.lam_tuoi({k['id'] for k in kq})
    return {k['ai'] for k in kq} | {k['mt_ai'] for k in kq}


@route('POST', '/tt/api/muc-tieu/duyet', vai=T.DAT)
def duyet(x):
    """{id, dong_y, ly_do?}. Trả lại thì phải có lý do."""
    m, dong_y, ly_do = L.mot(x.body.get('id'), (L.CHO,)), x.body.get('dong_y'), chuoi(x.body.get('ly_do'), 300)
    if type(dong_y) is not bool:
        raise Loi('Chọn duyệt hoặc trả lại')
    if not dong_y and len(ly_do) < 3:
        raise Loi('Ghi lý do trả lại để người đề xuất biết phải sửa gì')
    ai = _duyet(x.user, m, dong_y, '' if dong_y else ly_do)
    nhat_ky(x.user['id'], 'Duyệt mục tiêu' if dong_y else 'Trả lại đề xuất mục tiêu', f"{mt_so.chu_ky(m['quy'])}: {m['ten']}")
    duong = f'muc-tieu?tab=muc-tieu&quy={m["quy"]}&mt={m["id"]}'
    thong_bao.bao('mt_tin', [m['tao_boi']], 'Đề xuất mục tiêu đã được duyệt' if dong_y else 'Đề xuất mục tiêu bị trả lại', m['ten'] if dong_y else f'{m["ten"]}: {ly_do}', duong, 'Xem mục tiêu', 'Mục tiêu')
    if dong_y:
        thong_bao.bao('mt_tin', ai - {m['tao_boi'], x.user['id']}, 'Bạn đứng tên một mục tiêu', f"{mt_so.chu_ky(m['quy'])}: {m['ten']}", duong, 'Xem mục tiêu', 'Mục tiêu')


@route('POST', '/tt/api/muc-tieu/rut')
def rut(x):
    """{id}: người đề xuất rút đề xuất đang chờ hoặc bị trả lại."""
    m = L.mot(x.body.get('id'), (L.CHO, L.TRA))
    if m['tao_boi'] != x.user['id']:
        raise Loi('Chỉ người đề xuất rút được đề xuất này', 403)
    L.bo_mot(m['id'])
    nhat_ky(x.user['id'], 'Rút đề xuất mục tiêu', f"{mt_so.chu_ky(m['quy'])}: {m['ten']}")


# ---------- Sửa đơn vị ----------
def _sua_dv(k):
    """Một kết quả gõ đủ đồng vào ô tính bằng triệu: đổi về triệu. Mức đầu kỳ của chỉ số cộng dồn giữ để so."""
    if not (mt_tien.nham_dong(k['dich'], k['dv']) or mt_tien.nham_dong(k['dau'], k['dv'])):
        raise Loi('Số này không còn sai đơn vị, tải lại màn', 409)
    o = {i: mt_tien.sua(k[i], k['dv']) for i in ('dau', 'dich')}
    with ghi() as d:
        sua(d, 'ket_qua', k['id'], o)
        d.execute('DELETE FROM mt_moc WHERE kq_id=?', (k['id'],))
        d.execute('UPDATE muc_tieu SET ban=ban+1 WHERE id=?', (k['muc_tieu_id'],))
        if not k['nguon']:  # số nhập tay của kết quả này cũng đã gõ đủ đồng
            d.execute('UPDATE ket_qua_so SET gia_tri=round(gia_tri/1e6,3) WHERE kq_id=? AND abs(gia_tri)>=?', (k['id'], mt_tien.QUA_LON))
    return o


@route('POST', '/tt/api/muc-tieu/sua-don-vi', vai=T.DAT)
def sua_don_vi(x):
    """{id: mã kết quả}: người dùng bấm Sửa ở cảnh báo sai đơn vị. Không bao giờ tự chạy."""
    k = T.mot_kq(x.user, x.body.get('id'))
    if not T.xem_so(x.user)(k):
        raise Loi('Bạn không thuộc dự án này nên không sửa được số', 403)
    o = _sua_dv(k)
    nhat_ky(x.user['id'], 'Sửa đơn vị mục tiêu', f"{k['mt_ten']}, {k['ten']}: {mt_tien.viet(k['dich'])} triệu thành {mt_tien.chu(o['dich'])}")
    mt_so.lam_tuoi({k['id']})
    return o
