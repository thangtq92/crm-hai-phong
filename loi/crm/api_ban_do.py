"""API màn Bản đồ giao hàng. Số do ban_do.py tính; ở đây chỉ kiểm quyền, khoảng ngày và lưu vị trí kho."""
import json
import re

from . import ban_do
from .api_bao_cao import _ky
from .core import Loi, chuoi, nhat_ky, route


@route('GET', '/api/ban_do', quyen='ban-do')
def xem(x):
    tu, den, _ = _ky(x.q)
    kq = ban_do.du_lieu(x.db, tu, den)  # có giá vốn TỪNG đơn, suy ra được giá nhập từng mã, nên chỉ người có quyền Giá mới thấy
    return {'ds': [{**(kq if x.co('cd_gia') else ban_do.giau_von(kq)), 'sua_kho': x.co('cd_gia') and x.co('ghi')}], 'tu': tu, 'den': den}


@route('POST', '/api/ban_do/kho', quyen='cd_gia')
def luu_kho(x):
    """ten; toa_do = 'vĩ độ, kinh độ' chép từ bản đồ điện thoại. Bỏ trống cả hai là về mặc định."""
    ten, td = chuoi(x.body.get('ten'), 60), chuoi(x.body.get('toa_do'), 60)
    if not ten and not td:
        x.db.execute('DELETE FROM settings WHERE key=?', (ban_do.KHOA_KHO,))
        nhat_ky(x.db, x.user['id'], 'Bỏ vị trí kho trên bản đồ')
        return {'ok': True}
    m = re.fullmatch(r'\s*(\d{1,2}(?:\.\d+)?)\s*[,;\s]\s*(\d{2,3}(?:\.\d+)?)\s*', td)
    if not ten:
        raise Loi('Nhập tên kho')
    if not m or not (8 <= float(m[1]) <= 23.5 and 102 <= float(m[2]) <= 110):
        raise Loi('Tọa độ chưa đúng. Ví dụ: 21.0285, 105.8542')
    x.db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                 (ban_do.KHOA_KHO, json.dumps({'ten': ten, 'vd': round(float(m[1]), 4), 'kd': round(float(m[2]), 4)}, ensure_ascii=False)))
    nhat_ky(x.db, x.user['id'], 'Khai vị trí kho trên bản đồ', ten)
    return {'ok': True}
