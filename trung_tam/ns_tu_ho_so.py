"""Nhân sự đi theo tài khoản: tài khoản mới có luôn hồ sơ nhân viên để chấm công, tài khoản Chủ hệ thống thì không phải chấm công."""
import sqlite3

from . import nen
from . import ns_nen as N
from .nen import one, rows
from .ns_ho_so import _ma_moi, _tu_tk


def theo_tai_khoan(boi, tk, vai_cu=None):
    """Gọi sau khi đã lưu tài khoản tk {id, ten, vai_he_thong, gioi}. vai_cu=None là tài khoản vừa tạo. boi: id người bấm.
    Trả các câu báo cho người bấm. Phần này hỏng thì tài khoản vẫn giữ, chỉ báo để làm tay."""
    if vai_cu == tk['vai_he_thong']:
        return []
    try:
        return _tao(boi, tk) if vai_cu is None else _doi_vai(boi, tk, vai_cu)
    except sqlite3.Error:
        return ['Chưa cập nhật được hồ sơ nhân viên. Vào Quản trị, Nhân viên để làm tay']


def _tao(boi, tk):
    cham, luc = int(tk['vai_he_thong'] != 'chu'), N.gio().isoformat()
    with N.ghi() as d:
        if d.execute('SELECT 1 FROM nhan_vien WHERE tai_khoan_id=?', (tk['id'],)).fetchone():
            return []
        # Nhân sự đã lập hồ sơ trước: không tự nối, vì trùng tên chưa chắc là một người và hồ sơ có thông tin riêng
        cu = rows(d.execute('SELECT ma FROM nhan_vien WHERE tai_khoan_id IS NULL AND nghi_viec=0 AND ten=? ORDER BY id', (tk['ten'],)))
        if cu:
            return [f"Đã có hồ sơ cùng tên ({', '.join(r['ma'] for r in cu)}). Vào Quản trị, Nhân viên nối tài khoản này để chấm công được"]
        ma = _ma_moi()
        o = {'ma': ma, 'ten': tk['ten'], 'tai_khoan_id': tk['id'], 'gioi': tk.get('gioi') or '', 'cham': cham, 'ngay_vao': luc[:10], 'tao': luc, 'sua': luc}
        _tu_tk(o)  # email, ngày sinh, SĐT vừa nhập ở tài khoản: từ đây hồ sơ là nơi giữ
        nen.chen(d, 'nhan_vien', o)
    nen.nhat_ky(boi, 'Thêm nhân viên', f"{tk['ten']} ({ma}), tự tạo cùng tài khoản")
    return [f"Đã tạo hồ sơ nhân viên {ma}, {'phải' if cham else 'không phải'} chấm công"]


def _doi_vai(boi, tk, vai_cu):
    if 'chu' not in (vai_cu, tk['vai_he_thong']):
        return []
    cham = int(tk['vai_he_thong'] != 'chu')
    with N.ghi() as d:
        n = one(d.execute('SELECT id,ma,cham FROM nhan_vien WHERE tai_khoan_id=?', (tk['id'],)))
        if not n or n['cham'] == cham:
            return []
        nen.sua(d, 'nhan_vien', n['id'], {'cham': cham, 'sua': N.gio().isoformat()})
    viec = 'phải chấm công' if cham else 'không phải chấm công'
    nen.nhat_ky(boi, 'Sửa hồ sơ nhân viên', f"{tk['ten']} ({n['ma']}): {viec}, theo vai mới của tài khoản")
    return [f"{tk['ten']} từ nay {viec}"]
