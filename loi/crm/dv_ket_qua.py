"""Kết quả nộp kèm mỗi lần gửi duyệt hạng mục (link, chữ, ảnh), và hai ô Khó khăn, Giải pháp. API ở api_dv_ket_qua.py.

Kết quả lưu theo từng lần gửi, đã nộp thì không sửa: muốn đổi thì trả sửa rồi gửi lần mới. Duyệt xong thì lần gửi đó mang dấu Đã duyệt.
Ảnh nằm ở kho ảnh của dự án (anh.py), ở đây chỉ giữ mã. Khách ở cổng đối tác không thấy phần này."""
from . import anh, core, dv_cung_lam
from .core import Loi, bay_gio, chen, chuoi, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_kq(id INTEGER PRIMARY KEY, hm_id INTEGER NOT NULL, lan INTEGER NOT NULL, loai TEXT NOT NULL, nd TEXT NOT NULL, ten TEXT NOT NULL DEFAULT '', boi INTEGER, luc TEXT NOT NULL, duyet TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS dvkq_hm ON dv_kq(hm_id, lan);
"""
LOAI = {'link': 'Link', 'chu': 'Chữ', 'anh': 'Ảnh'}
TOI_DA, ANH = 20, 10  # số kết quả, số ảnh của một lần gửi


def doc(ds):
    """[{loai, nd, ten}] gửi lên → danh sách đã kiểm. Ô trống thì bỏ qua."""
    from .dich_vu import doc_link
    if ds in (None, ''):
        return []
    if not isinstance(ds, list) or len(ds) > TOI_DA or not all(isinstance(k, dict) for k in ds):
        raise Loi(f'Mỗi lần gửi tối đa {TOI_DA} kết quả')
    ra = []
    for k in ds:
        if k.get('loai') not in LOAI:
            raise Loi('Loại kết quả không hợp lệ')
        nd = doc_link(k.get('nd')) if k['loai'] == 'link' else chuoi(k.get('nd'), 4000)
        if not nd:
            continue
        if k['loai'] == 'anh':
            try:
                anh.doc_anh(anh.thu_muc(), nd, True)
            except Loi:
                raise Loi('Ảnh không hợp lệ, chọn lại ảnh') from None
        ra.append(dict(loai=k['loai'], nd=nd, ten=chuoi(k.get('ten'), 120)))
    if sum(k['loai'] == 'anh' for k in ra) > ANH:
        raise Loi(f'Mỗi lần gửi tối đa {ANH} ảnh')
    return ra


def luu(db, hm, lan, uid, ds, link=''):
    """Ghi kết quả của một lần gửi. link: link chính của lần gửi, cũng được giữ lại ở đây."""
    if link and not any(k['loai'] == 'link' and k['nd'] == link for k in ds):
        ds = [dict(loai='link', nd=link, ten='Link kết quả'), *ds]
    luc = bay_gio()
    for k in ds:
        chen(db, 'dv_kq', k | dict(hm_id=hm, lan=lan, boi=uid, luc=luc))


def duyet(db, hm):
    """Hạng mục vừa duyệt xong hẳn: đánh dấu lần gửi mới nhất."""
    db.execute('UPDATE dv_kq SET duyet=? WHERE hm_id=? AND duyet=\'\' AND lan=(SELECT lan FROM dv_hm WHERE id=?)', (bay_gio(), hm, hm))


def ds(db, hm):
    """Mọi lần gửi, lần mới đứng trước."""
    return rows(db.execute('SELECT id,lan,loai,nd,ten,boi,luc,duyet FROM dv_kq WHERE hm_id=? ORDER BY lan DESC,id LIMIT 300', (hm,)))


def duoc_ghi(x, h):
    """Ghi được khó khăn, giải pháp: người làm, người cùng làm hoặc người điều phối, khi hạng mục chưa xong."""
    return h['tt'] < 3 and x.co('ghi') and (x.user['id'] in dv_cung_lam.nhom(h) or x.co('hm_giao'))


def nhan_xet(x, b):
    """{id, kho_khan, giai_phap, updated}: người làm hoặc người điều phối ghi. Ô không gửi thì giữ nguyên."""
    from . import dich_vu as dv
    h = dv.lay(x.db, b.get('id'), *dv.pham_vi(x))
    if not duoc_ghi(x, h):
        raise Loi('Chỉ người làm hoặc người điều phối ghi được khó khăn, giải pháp, khi hạng mục chưa xong', 403)
    if b.get('updated') and b['updated'] != h['updated']:
        raise Loi('Hạng mục vừa được người khác sửa. Mở lại để xem bản mới', 409)
    d = {k: v for k in ('kho_khan', 'giai_phap') if k in b and (v := chuoi(b[k], 2000)) != h[k]}
    if d:
        dv._ghi(x.db, h['id'], d)
        dv.ghi_buoc(x.db, h['id'], x.user['id'], 'Ghi khó khăn, giải pháp', '\n'.join(f'{t}: {d[k] or "đã xóa"}' for k, t in (('kho_khan', 'Khó khăn'), ('giai_phap', 'Giải pháp')) if k in d))


def tu_vuong(h, nd, giai_phap):
    """Báo vướng có đề xuất giải pháp: nối cả hai vào ô Khó khăn, Giải pháp, không đè lên phần đã ghi."""
    if not giai_phap:
        return {}
    return {k: '\n'.join(t for t in (h[k], v) if t)[-2000:] for k, v in (('kho_khan', nd), ('giai_phap', giai_phap))}
