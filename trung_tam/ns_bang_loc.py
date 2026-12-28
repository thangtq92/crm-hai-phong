"""Bảng công, phần lọc và xếp: tìm tên, lọc theo dự án, ai đang thiếu công. Chỉ chọn người để hiện, không đụng cách tính công. ns_bang_cong.py gọi vào."""
from . import nen
from . import ns_nen as N
from .nen import Loi, chuoi

HUT = .5  # thiếu từ nửa công trở lên mới coi là đang thiếu công
XEP = {'hut': lambda r: r['hut'], 'tre': lambda r: (r['tong']['lan_muon'], r['tong']['muon']), 'can_xem': lambda r: r['can_xem'],
       'nghi': lambda r: r['tong']['phep'] + r['tong']['che_do'] + r['tong']['khong_luong']}


def thanh_vien():
    """[(mã dự án, tên, id tài khoản)] những người đang vào được các dự án đang bật. Đây là danh sách lúc này, không phải của tháng đang xem."""
    return [tuple(r) for r in nen.db().execute("""SELECT d.ma,d.ten,v.tai_khoan_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id
        WHERE v.mo=1 AND v.nguoi_id IS NOT NULL AND d.bat=1 ORDER BY d.thu_tu,d.id""")]


def nguoi(x, xem):
    """(tập id nhân viên được xem sau khi lọc ?tim= &du_an=, None là mọi người; [{ma, ten}] dự án của những người được xem)."""
    tim, da = nen.khong_dau(chuoi(x.q.get('tim'), 60)), chuoi(x.q.get('du_an'), 40)
    nv = [r for r in N.db().execute('SELECT id,ma,ten,tai_khoan_id FROM nhan_vien') if xem is None or r['id'] in xem]
    cua, tk = {}, {r['tai_khoan_id'] for r in nv if r['tai_khoan_id']}
    ds = {}
    for ma, ten, t in thanh_vien():
        if t in tk:
            ds[ma] = ten
            cua.setdefault(ma, set()).add(t)
    if da and da not in ds:
        raise Loi('Không có dự án này trong nhóm bạn quản lý', 404)
    if tim or da:
        xem = {r['id'] for r in nv if (not da or r['tai_khoan_id'] in cua[da]) and tim in nen.khong_dau(f"{r['ten']} {r['ma']}")}
    return xem, [{'ma': m, 'ten': t} for m, t in ds.items()]


def xep(ds, khoa):
    """khoa rỗng thì giữ thứ tự phòng, mã; còn lại nhiều nhất lên đầu, bằng nhau thì vẫn theo phòng, mã."""
    if not khoa:
        return ds
    if khoa not in XEP:
        raise Loi('Cách xếp chưa đúng')
    return sorted(ds, key=XEP[khoa], reverse=True)
