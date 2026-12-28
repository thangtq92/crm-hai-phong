"""Ma trận việc hai bên: mỗi nhóm việc, vai nào làm, duyệt, góp ý, được báo. Lưu một chuỗi JSON ở settings, khóa _dv_ma_tran.

Cột là vai, không phải người: người nghỉ hay đổi thì bảng vẫn đúng. Cột phía mình là vai trò của dự án (hp:<mã vai trò>), phía khách là vai ở dv_ht.VAI (kh:<mã>).
Bảng này để hai bên thống nhất và để gợi ý khi nhận yêu cầu. Nó KHÔNG cấp quyền: ai bấm được gì vẫn theo phân quyền."""
import json

from . import dv_ht as H
from .core import Loi, bay_gio, bo_dau, chuoi, nhat_ky, rows

KHOA = '_dv_ma_tran'
CHU = {'L': 'Làm', 'D': 'Duyệt', 'G': 'Góp ý', 'B': 'Được báo'}
TOI_DA = 40  # số nhóm việc
# Mẫu để bấm dùng rồi sửa. Cột phía mình không có trong dự án thì tự bỏ
MAU = [
    ('Chiến lược, định vị, thông điệp', {'hp:cmo': 'L', 'hp:truong_nhom': 'G', 'hp:dieu_phoi': 'B', 'kh:quyet': 'D', 'kh:dau_moi': 'G'}),
    ('Kế hoạch tháng, thứ tự ưu tiên', {'hp:dieu_phoi': 'L', 'hp:cmo': 'D', 'hp:truong_nhom': 'G', 'hp:nv': 'B', 'kh:dau_moi': 'D', 'kh:quyet': 'B'}),
    ('Bài viết, nội dung kênh', {'hp:nv': 'L', 'hp:truong_nhom': 'D', 'hp:dieu_phoi': 'B', 'kh:duyet': 'D', 'kh:dau_moi': 'B'}),
    ('Thiết kế, ảnh, video', {'hp:nv': 'L', 'hp:truong_nhom': 'D', 'hp:dieu_phoi': 'B', 'kh:duyet': 'D', 'kh:lam': 'G'}),
    ('Tư liệu, hình ảnh, số liệu gốc', {'hp:dieu_phoi': 'B', 'hp:truong_nhom': 'G', 'kh:lam': 'L', 'kh:dau_moi': 'D'}),
    ('Quảng cáo và ngân sách', {'hp:nv': 'L', 'hp:truong_nhom': 'G', 'hp:cmo': 'D', 'kh:quyet': 'D', 'kh:dau_moi': 'B'}),
    ('Việc phát sinh ngoài hợp đồng', {'hp:dieu_phoi': 'L', 'hp:quanly': 'D', 'hp:cmo': 'G', 'kh:quyet': 'D', 'kh:dau_moi': 'G'}),
    ('Báo cáo tuần, tháng', {'hp:dieu_phoi': 'L', 'hp:cmo': 'D', 'kh:quyet': 'B', 'kh:dau_moi': 'B'}),
]


def cot(db):
    """[{k, ten, ben}]: vai phía mình không tính vai chỉ xem, rồi vai phía khách."""
    hp = [dict(k='hp:' + r['id'], ten=r['ten'], ben='hp') for r in rows(db.execute('SELECT id,ten,quyen FROM vai_tro ORDER BY thu_tu,ten')) if r['id'] == 'quanly' or 'ghi' in json.loads(r['quyen'] or '[]')]
    return hp + [dict(k='kh:' + k, ten=v[0], ben='khach') for k, v in H.VAI.items() if k != 'xem']


def _doc(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA,)).fetchone()
    return json.loads(r[0]) if r else {'hang': [], 'updated': '', 'boi': None}


def soi(o, ten_cot):
    """Chỗ dễ vỡ của một dòng: không ai làm, không ai duyệt, hai vai cùng duyệt ở một bên."""
    ds, co = [], [(k, v) for k, v in o.items() if k in ten_cot]
    if not any(v == 'L' for _, v in co):
        ds.append('Chưa có vai nào làm')
    if not any(v == 'D' for _, v in co):
        ds.append('Chưa có vai nào duyệt')
    for ben, ten in (('hp:', 'bên mình'), ('kh:', 'bên khách')):
        if len(hai := [ten_cot[k] for k, v in co if v == 'D' and k.startswith(ben)]) > 1:
            ds.append(f"{len(hai)} vai cùng duyệt {ten}: {', '.join(hai)}. Chọn một")
    return ds


def xem(db):
    """{cot, chu, hang [{ten, o {cột: L|D|G|B}, soi []}], updated, boi}"""
    d, c = _doc(db), cot(db)
    ten = {k['k']: k['ten'] for k in c}
    return {'cot': c, 'chu': CHU, 'updated': d['updated'], 'boi': d['boi'], 'hang': [{'ten': h['ten'], 'o': {k: v for k, v in h['o'].items() if k in ten}, 'soi': soi(h['o'], ten)} for h in d['hang']]}


def luu(db, user, b):
    """{hang: [{ten, o}], updated} hoặc {mau: true}. Ghi cả bảng; updated khác bản đang lưu thì báo có người vừa sửa."""
    cu, co = _doc(db), {k['k'] for k in cot(db)}
    if (b.get('updated') or '') != cu['updated']:
        raise Loi('Ma trận vừa được người khác sửa. Tải lại để xem bản mới', 409)
    if b.get('mau') is True:
        if cu['hang']:
            raise Loi('Ma trận đã có nội dung. Bỏ hết các dòng rồi mới dùng mẫu')
        hang = [{'ten': t, 'o': {k: v for k, v in o.items() if k in co}} for t, o in MAU]
    else:
        hang, ds = [], b.get('hang')
        if not isinstance(ds, list) or len(ds) > TOI_DA:
            raise Loi(f'Ma trận có tối đa {TOI_DA} nhóm việc')
        for h in ds:
            o = h.get('o') if isinstance(h, dict) else None
            if not isinstance(o, dict) or not (ten := chuoi(h.get('ten'), 80)):
                raise Loi('Mỗi dòng cần tên nhóm việc')
            if any(k not in co or not isinstance(v, str) or v not in CHU for k, v in o.items()):
                raise Loi(f'{ten}: có vai hoặc ký hiệu không hợp lệ')
            hang.append({'ten': ten, 'o': o})
        if len({bo_dau(h['ten']) for h in hang}) < len(hang):
            raise Loi('Có hai dòng trùng tên nhóm việc')
    if hang == cu['hang']:
        return cu['updated']
    luc = bay_gio()
    if luc == cu['updated']:  # hai lần lưu trong cùng một giây vẫn phải phân biệt được
        luc += '+'
    db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (KHOA, json.dumps({'hang': hang, 'updated': luc, 'boi': user['id']}, ensure_ascii=False)))
    nhat_ky(db, user['id'], 'Sửa ma trận việc hai bên', f'{len(hang)} nhóm việc')
    return luc


def goi_y(db, nhom):
    """Câu gợi ý theo ma trận cho một nhóm việc: 'Làm: Nhân viên. Duyệt: Trưởng nhóm, Đầu mối'. Trống khi không có dòng trùng tên."""
    if not nhom:
        return ''
    x = xem(db)
    h, ten = next((h for h in x['hang'] if bo_dau(h['ten']) == bo_dau(nhom)), None), {c['k']: c['ten'] for c in x['cot']}
    return '. '.join(f"{CHU[c]}: {', '.join(ten[k] for k, v in h['o'].items() if v == c)}" for c in CHU if c in h['o'].values()) if h else ''
