"""Nhân sự, mảng Hồ sơ: danh sách chức danh chuẩn, có cấp bậc. Hợp đồng chung: NHAN-SU.md, mục Chức danh.
Hồ sơ và kiêm nhiệm vẫn lưu tên chức danh bằng chữ, danh sách này quyết định được chọn tên nào.
Chức danh KHÔNG kèm quyền: quyền nằm ở vai của tài khoản, đổi chức danh không đổi quyền của ai. ns_ho_so.py nạp tệp này."""
from . import nen
from . import ns_ho_so as H
from . import ns_nen as N
from .nen import Loi, one, route, rows

CAP = {1: 'Lãnh đạo', 2: 'Quản lý', 3: 'Trưởng nhóm', 4: 'Nhân viên', 5: 'Thử việc, cộng tác'}
DOAN_CAP = ((1, ('giám đốc', 'phó giám đốc', 'tổng giám đốc')), (3, ('trưởng nhóm', 'phó nhóm')), (2, ('trưởng', 'phó', 'quản lý')), (5, ('thử việc', 'cộng tác', 'thực tập')))


# ---------- Cho ns_ho_so.py, ns_kiem_nhiem.py gọi ----------
def chuan(d, ten, giu=''):
    """Tên đúng như trong danh sách. giu = tên đang có trong hồ sơ: không đổi thì cứ để nguyên, kể cả tên cũ gõ tay."""
    if not ten:
        return ''
    r = next((i for i in d.execute('SELECT ten,an FROM chuc_danh') if i['ten'].casefold() == ten.casefold()), None)
    if r and not r['an']:
        return r['ten']
    if ten.casefold() == giu.casefold():
        return giu
    raise Loi(f'Chức danh {ten} đã ngừng dùng, chọn chức danh khác' if r else f'Chức danh {ten} chưa có trong danh sách. Vào Nhân viên, bấm Chức danh để thêm trước')


# ---------- Ai đang giữ chức danh nào ----------
def _dang_giu(d):
    """(người đang làm, vị trí kiêm nhiệm chưa kết thúc của họ)."""
    nay = N.nay()
    nv = rows(d.execute('SELECT n.id,n.ten,n.phong_id,n.chuc_danh,p.ten phong FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id WHERE NOT(n.nghi_viec=1 AND n.ngay_nghi<?) ORDER BY n.ten', (nay,)))
    kn = rows(d.execute("SELECT k.id,k.nv_id,k.phong_id,k.chuc_danh,n.ten,p.ten phong FROM kiem_nhiem k JOIN nhan_vien n ON n.id=k.nv_id JOIN phong p ON p.id=k.phong_id WHERE (k.den='' OR k.den>=?) AND NOT(n.nghi_viec=1 AND n.ngay_nghi<?) ORDER BY n.ten", (nay, nay)))
    return nv, kn


def _gom_ten(ds):
    kq = {}
    for i in ds:
        kq.setdefault(i['chuc_danh'].casefold(), []).append(i)
    return kq


def _doi(d, nv, kn, ten):
    """Đổi tên chức danh ở những dòng này. sua đổi theo để người đang mở hồ sơ cũ không lưu đè."""
    luc = N.gio().isoformat()
    d.executemany('UPDATE nhan_vien SET chuc_danh=?,sua=? WHERE id=?', [(ten, luc, i['id']) for i in nv])
    d.executemany('UPDATE kiem_nhiem SET chuc_danh=? WHERE id=?', [(ten, i['id']) for i in kn])


def _chan_trung(d):
    """Đổi tên xong mà một người có hai vị trí giống hệt nhau thì bỏ cả lần đổi. Gọi trong ghi()."""
    nv, kn = _dang_giu(d)
    co = {(i['id'], i['phong_id'], i['chuc_danh'].casefold()) for i in nv}
    for k in kn:
        khoa = (k['nv_id'], k['phong_id'], k['chuc_danh'].casefold())
        if khoa in co:
            raise Loi(f"{k['ten']} sẽ có hai vị trí {k['chuc_danh']} ở phòng {k['phong']}. Mở hồ sơ, thôi bớt một vị trí rồi đổi lại")
        co.add(khoa)


def _doan(ten, phong, ds):
    """Gợi ý đổi khi không mất ý: tên gõ tay là chức danh chuẩn kèm tên phòng họ đang ở, ví dụ Trưởng phòng Sale ở phòng Sale. Còn lại None, tức nên giữ tên."""
    return next((i['id'] for i in ds if not i['an'] and ten.casefold() in {f"{i['ten']} {p}".casefold() for p in phong}), None)


def _them(d, ten, cap, phong_id):
    return nen.chen(d, 'chuc_danh', {'ten': ten, 'cap': cap, 'phong_id': phong_id, 'an': 0})


# ---------- API ----------
@route('GET', '/tt/api/ns/ho-so/chuc-danh', vai=H.HR)
def ds_chuc(x):
    """ds: danh sách chuẩn kèm ai đang giữ. la: tên gõ tay chưa có trong danh sách. chua: số người chưa có chức danh."""
    d = N.db()
    nv, kn = _dang_giu(d)
    a, b = _gom_ten(nv), _gom_ten(kn)
    ds = rows(d.execute('SELECT c.*,p.ten phong FROM chuc_danh c LEFT JOIN phong p ON p.id=c.phong_id ORDER BY c.an,c.cap,c.phong_id IS NOT NULL,c.id LIMIT 500'))
    co = {i['ten'].casefold() for i in ds} | {''}
    for i in ds:
        k = i['ten'].casefold()
        i |= {'so': len(a.get(k, ())), 'kiem': len(b.get(k, ())), 'nguoi': [n['ten'] for n in a.get(k, ())][:50]}
    la = []
    for k in sorted((a.keys() | b.keys()) - co):
        cac = a.get(k, []) + b.get(k, [])
        phong = sorted({n['phong'] for n in cac if n['phong']})
        la.append({'ten': cac[0]['chuc_danh'], 'so': len(a.get(k, ())), 'kiem': len(b.get(k, ())), 'nguoi': list(dict.fromkeys(n['ten'] for n in cac))[:50], 'phong': phong, 'goi_y': _doan(cac[0]['chuc_danh'], phong, ds)})
    return {'ds': ds, 'la': la, 'chua': len(a.get('', ())), 'tong': len(nv), 'cap': [[k, v] for k, v in CAP.items()]}


@route('POST', '/tt/api/ns/ho-so/chuc-danh', vai=H.HR)
def luu(x):
    """Có id: đổi những ô gửi lên (ten, cap, phong_id, an); đổi tên thì mọi hồ sơ đang mang tên cũ đổi theo. Không id: thêm mới."""
    b, id_, o = x.body, H._ma(x.body.get('id'), 'Chức danh'), {}
    if 'ten' in b or not id_:
        o['ten'] = H._chu(b.get('ten'), 80)
        if len(o['ten']) < 2:
            raise Loi('Nhập tên chức danh')
    if 'cap' in b or not id_:
        o['cap'] = nen.so_nguyen(b.get('cap'), 'Cấp bậc')
        if o['cap'] not in CAP:
            raise Loi('Chọn cấp bậc')
    if 'phong_id' in b:
        o['phong_id'] = H._ma(b['phong_id'], 'Phòng')
    if 'an' in b:
        o['an'] = int(bool(b['an']))
    with N.ghi() as d:
        cu, so = H._dong_ma('chuc_danh', id_, 'Chức danh') if id_ else None, 0
        if o.get('phong_id') and o['phong_id'] != (cu or {}).get('phong_id') and H._dong_ma('phong', o['phong_id'], 'Phòng')['an']:
            raise Loi('Phòng này đã ẩn, chọn phòng khác')
        if 'ten' in o and any(r['ten'].casefold() == o['ten'].casefold() for r in d.execute('SELECT ten FROM chuc_danh WHERE id<>?', (id_ or 0,))):
            raise Loi(f"Đã có chức danh {o['ten']}" + ('' if cu else '. Nếu đang ngừng dùng thì mở lại chức danh đó'))
        if not cu:
            id_ = _them(d, o['ten'], o['cap'], o.get('phong_id'))
        else:
            nen.sua(d, 'chuc_danh', id_, o)
            if o.get('ten', cu['ten']) != cu['ten']:
                het = [[i for i in d.execute(cau) if i['chuc_danh'].casefold() == cu['ten'].casefold()] for cau in ('SELECT id,chuc_danh FROM nhan_vien', 'SELECT id,chuc_danh FROM kiem_nhiem')]
                _doi(d, *het, o['ten'])
                _chan_trung(d)
                so = len(het[0])
    ten = o.get('ten') or cu['ten']
    nen.nhat_ky(x.user['id'], 'Sửa chức danh' if cu else 'Thêm chức danh', (f"{cu['ten']} thành {ten}, {so} hồ sơ đổi theo" if so or cu and ten != cu['ten'] else ten) + ('' if not cu or o.get('an', cu['an']) == cu['an'] else ', ngừng dùng' if o['an'] else ', dùng lại'))
    return {'id': id_, 'doi': so}


@route('POST', '/tt/api/ns/ho-so/chuc-danh/gom', vai=H.HR)
def gom(x):
    """{ds: [{ten, sang}]}. sang = id chức danh chuẩn để đổi sang, hoặc 'moi' để đưa nguyên tên đó vào danh sách. Chỉ đổi người đang làm."""
    ds, ghi = x.body.get('ds'), []
    if not isinstance(ds, list) or not ds or len(ds) > 200 or not all(isinstance(i, dict) for i in ds):
        raise Loi('Chọn cách xếp cho ít nhất một tên')
    with N.ghi() as d:
        nv, kn = _dang_giu(d)
        a, b = _gom_ten(nv), _gom_ten(kn)
        chuan_ = {r['id']: r for r in rows(d.execute('SELECT id,ten,an FROM chuc_danh'))}
        co, so = {r['ten'].casefold() for r in chuan_.values()}, 0
        for i in ds:
            cu = H._chu(i.get('ten'), 80)
            k = cu.casefold()
            cac = a.get(k, []) + b.get(k, [])
            if not cu or k in co or not cac:
                raise Loi(f'Tên {cu} vừa được xếp rồi. Đóng lại, mở lên rồi làm tiếp' if cu else 'Thiếu tên cần xếp', 409 if cu else 400)
            if i.get('sang') == 'moi':
                phong = {n['phong_id'] for n in cac}
                ten = cac[0]['chuc_danh']
                _them(d, ten, next((c for c, dau in DOAN_CAP if k.startswith(dau)), 4), phong.pop() if len(phong) == 1 else None)
            else:
                r = chuan_.get(nen.so_nguyen(i.get('sang'), 'Chức danh'))
                if not r or r['an']:
                    raise Loi('Chức danh chọn đổi sang không còn dùng. Mở lại rồi chọn')
                ten = r['ten']
            co.add(k)
            _doi(d, a.get(k, []), b.get(k, []), ten)
            so += len({n.get('nv_id', n['id']) for n in cac})
            ghi.append(f'{cu} thành {ten}' if ten.casefold() != k else f'thêm {ten}')
        _chan_trung(d)
    nen.nhat_ky(x.user['id'], 'Xếp chức danh', f"{so} hồ sơ: {'; '.join(ghi)}"[:900])
    return {'so': so}
