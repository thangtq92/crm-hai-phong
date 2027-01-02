"""Nhân sự, mảng Chấm công: lúc nào thì nhắc nhẹ người đang dùng CRM mà chưa bấm Bắt đầu, hoặc đang Tạm dừng. Hợp đồng: NHAN-SU.md, Mảng 2
Không chặn màn, không ghi giờ, không đụng công và lương. Ở đây quyết ai, ngày nào, khung giờ nào; trình duyệt (loi/web/js/nhac-diem-danh.js) đếm phút dùng thật rồi mới hiện."""
from . import nen
from . import ns_nen as N
from .nen import Loi

IT, NHIEU = 5, 120  # phút dùng CRM, khoảng được đặt


def _hh(p):
    return f'{p // 60:02d}:{p % 60:02d}'


def khung(lich, don):
    """[['08:30', '12:00'], ...]: những khoảng phải có mặt tại máy. Bỏ nghỉ trưa, buổi có đơn nghỉ hoặc làm ngoài đã duyệt; đơn đi muộn, về sớm thì theo giờ đã xin."""
    tu = max((N.phut(i['gio_vao']) for i in don if i['loai'] == 'muon' and i['gio_vao']), default=0)
    den = min((N.phut(i['gio_ra']) for i in don if i['loai'] == 'som' and i['gio_ra']), default=24 * 60)
    kq = [(max(a, tu), min(b, den)) for ten, a, b, _ in N.buoi_cua(lich)
          if not any((i['loai'] == 'ngoai' or N.LOAI_DON[i['loai']].get('nghi')) and N._trung(i, ten) for i in don)]
    return [[_hh(a), _hh(b)] for a, b in kq if a < b]


def da_tat(nv_id, ngay):
    return bool(N.db().execute('SELECT 1 FROM khong_nhac WHERE nv_id=? AND ngay=?', (nv_id, ngay)).fetchone())


def tat(nv_id, ngay):
    """Người này chọn Hôm nay không điểm danh: cả ngày không nhắc nữa, ở mọi máy, mọi dự án. Bấm lại không thêm dòng."""
    N.db().execute('INSERT OR IGNORE INTO khong_nhac(nv_id,ngay,luc) VALUES(?,?,?)', (nv_id, ngay, N.gio().isoformat()))


def nhac(x, n, kq, lich, don, le, cd):
    """Trường nhac_dd của cong/nay, None nếu hôm nay không nhắc. kq: trạng thái đã tính ở ns_cham_cong.trang_thai.
    {tk, viec: 'vao' | 'dung', phut, khung, trong: lúc này có nằm trong khung không}"""
    viec = '' if kq['ra'] else 'dung' if kq['dung'] else '' if kq['vao'] or kq['chan_mang'] else 'vao'
    if not viec or not cd['nhac_dd_bat'] or x.di_dong or kq['khong'] or not lich or le or kq['ngay'] != kq['hom_nay']:
        return None
    k, gio = khung(lich, don), kq['gio'][11:16]
    if not k or gio >= k[-1][1] or da_tat(n['id'], kq['hom_nay']):
        return None
    return {'tk': x.user['id'], 'viec': viec, 'phut': cd['nhac_dd_phut'], 'khung': k, 'trong': any(a <= gio < b for a, b in k)}


def luu(x):
    """{viec: 'nhac_dd', bat: bool, phut: 5..120}. Quyền kiểm ở ns_cham_cong.luu_cai_dat."""
    bat, p = x.body.get('bat'), x.body.get('phut')
    if not isinstance(bat, bool):
        raise Loi('Chọn bật hoặc tắt nhắc điểm danh')
    if type(p) is not int or not IT <= p <= NHIEU:
        raise Loi(f'Số phút dùng CRM trước khi nhắc từ {IT} tới {NHIEU}')
    with N.ghi():
        cu = N.cai_dat()
        N.dat_cai('nhac_dd_bat', bat)
        N.dat_cai('nhac_dd_phut', p)
    if (cu['nhac_dd_bat'], cu['nhac_dd_phut']) != (bat, p):
        nen.nhat_ky(x.user['id'], 'Đổi nhắc điểm danh', f'Nhắc sau {p} phút dùng CRM trong giờ làm' if bat else 'Tắt')
