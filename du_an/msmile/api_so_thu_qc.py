"""Phần "Sổ thử nghiệm" ở thẻ Mẫu và theo dõi của màn Tăng, tắt, lên camp. Chỉ đọc số và ghi chữ vào CRM, không gửi lệnh Facebook, không đổi tiền."""
from crm.core import Loi, chuoi, doc_int, nhat_ky, route

from . import ads, so_thu_qc

SUA_HET = 'cd_du_lieu'  # quyền quản lý dữ liệu: ghi được cả lần thử của người khác
DAI = 500


def _sua_duoc(x, r):
    return r['user_id'] == x.user['id'] or x.co(SUA_HET)


@route('GET', '/api/mau/so', quyen='ms_camp')
def api_so(x):
    """loc: '' tất cả | gt chưa ghi giả thuyết | bh đủ 7 ngày mà chưa ghi bài học."""
    loc, trang, moi = chuoi(x.q.get('loc')), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100)
    if loc not in so_thu_qc.LOC:
        raise Loi('Cách lọc chưa đúng')
    ds, tong, dem = so_thu_qc.danh_sach(x.db, loc, trang, moi)
    for r in ds:
        r['sua'] = x.co('ghi') and _sua_duoc(x, r)
    return dict(ds=ds, tong=tong, dem=dem, ngay_du=ads.ngay_du(x.db) or '', viec=so_thu_qc.VIEC, vuot=so_thu_qc.vuot_ngan_sach(x.db)[:20])


@route('POST', '/api/mau/so/ghi', quyen='ms_camp')
def api_ghi(x):
    """{ma, gia_thuyet?, bai_hoc?, cu?}. cu: chữ người ghi nhìn thấy lúc mở hộp, khác chữ đang lưu là có người vừa ghi trước, trả 409 để không mất chữ của họ. Chỉ người làm hoặc quản lý dữ liệu ghi được. Gửi chữ trống là xóa chữ đã ghi."""
    b = x.body
    if any(k in b and not isinstance(b[k], str) for k in ('gia_thuyet', 'bai_hoc')):
        raise Loi('Nội dung ghi chưa đúng')
    d = {k: ' '.join(b[k].split()) for k in ('gia_thuyet', 'bai_hoc') if k in b}
    if not d:
        raise Loi('Chưa có gì để ghi')
    if any(len(v) > DAI for v in d.values()):
        raise Loi(f'Mỗi ô tối đa {DAI} chữ cái')
    r = so_thu_qc.mot(x.db, chuoi(b.get('ma'), 600))
    if not r:
        raise Loi('Không thấy lần thử này, hãy tải lại', 404)
    if not _sua_duoc(x, r):
        raise Loi('Chỉ người làm lần này hoặc quản lý mới ghi được', 403)
    cu = b.get('cu')
    if isinstance(cu, dict) and any(k in cu and cu[k] != r[k] and v != r[k] for k, v in d.items()):
        raise Loi('Có người vừa ghi ô này. Hãy chép chữ của bạn, tải lại rồi ghi tiếp', 409)
    so_thu_qc.ghi(x.db, r, d, x.user['id'])
    nhat_ky(x.db, x.user['id'], 'Ghi sổ thử nghiệm quảng cáo', f"{so_thu_qc.VIEC[r['viec']]}: {r['camp']}")
    return dict(ok=True)
