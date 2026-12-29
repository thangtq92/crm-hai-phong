"""Dữ liệu mẫu cho Sản xuất nội dung (đủ sáu loại, nhiều ngành, nhiều bước), Tài liệu kỹ thuật và Bài học của dự án Dịch vụ. Dòng mẫu có "(mẫu)" trong tên, link ở example.com."""
import json

from . import dv_mkt as M, dv_sx as S, dv_tl_kt  # noqa: F401 - khai bảng tài liệu kỹ thuật
from .core import bay_gio, chen, cong_ngay, hom_nay

LINK = 'https://example.com/noi-dung-mau'
NGANH = ('Nhà máy', 'Trường học', 'Khách sạn')
TEN = {'web': ('Cách chọn thiết bị cho xưởng nhỏ', 'Năm câu hỏi trước khi ký hợp đồng', 'Bảo trì theo mùa cần làm gì', 'Bảng giá gồm những khoản nào', 'Quy trình lắp đặt từng bước'),
       'case': ('Xưởng thực phẩm giảm thời gian chờ', 'Trường học thay hệ thống cũ', 'Khách sạn mở thêm một tầng', 'Nhà máy hai ca không dừng máy'),
       'video': ('Một ngày ở công trình', 'Giới thiệu đội kỹ thuật', 'Trước và sau khi cải tạo', 'Ba lỗi hay gặp khi vận hành', 'Khách hàng kể lại', 'Hướng dẫn kiểm tra hằng tuần', 'Quay nhanh buổi bàn giao'),
       'kit': ('Hồ sơ năng lực 16 trang', 'Tờ giới thiệu một trang', 'Bộ trình chiếu gặp khách', 'Bảng so sánh các gói', 'Phiếu khảo sát nhu cầu', 'Mẫu báo giá', 'Bộ câu trả lời cho đội bán hàng'),
       'tin': ('Khai trương văn phòng mới', 'Tham gia triển lãm ngành', 'Đợt tập huấn cuối quý', 'Trao học bổng địa phương'),
       'tu_lieu': ('Dự án nhà xưởng giai đoạn một', 'Dự án cải tạo phòng học', 'Dự án khu lưu trú', 'Dự án kho lạnh')}
CHU = {'tu_khoa': 'chọn thiết bị cho xưởng', 'tu_khoa_phu': 'thiết bị xưởng nhỏ, bảng giá thiết bị', 'nhom_tk': 'Tư vấn mua', 'intent': 'Tìm hiểu trước khi mua', 'persona': 'Người phụ trách mua hàng', 'muc_tieu': 'Để lại thông tin tư vấn', 'chu_de': 'Chọn mua', 'kenh': 'Website, Facebook, YouTube'}
# (tên, nhóm, phiên bản, dùng tới đâu, ngày cách đây, ghi chú)
KT = [('Bản vẽ mặt bằng chuẩn', 'Bản vẽ', 'V3', 'cong_khai', 20, ''), ('Bảng thông số ba dòng sản phẩm', 'Thông số', 'V2', 'cho', 6, 'Chờ phòng kỹ thuật xác nhận hai con số.'), ('Chứng chỉ chất lượng', 'Chứng chỉ', '2026', 'cong_khai', 90, 'Hết hạn cuối năm sau.'),
      ('Hướng dẫn vận hành an toàn', 'Hướng dẫn', 'V5', 'cong_khai', 45, ''), ('Quy trình kiểm tra định kỳ', 'Hướng dẫn', 'V1', 'noi_bo', 12, 'Chỉ dùng trong đội.'), ('Sơ đồ đấu nối', 'Bản vẽ', 'V1', 'cho', 3, '')]
# (chuyện xảy ra, ảnh hưởng, vì sao để lọt, đổi gì, trạng thái, đã đổi chưa)
BH = [('Đăng nhầm số điện thoại trên bài giới thiệu (mẫu)', 'Hai ngày không nhận được cuộc gọi từ bài', 'Không ai soát phần liên hệ trước khi đăng', 'Thêm bước soát số liên hệ vào danh sách kiểm', 2, 1), ('Giao bản in thiếu một trang (mẫu)', 'Phải in lại, chậm ba ngày', 'Chỉ xem trên màn hình, không in thử', 'In thử một bản trước khi gửi nhà in', 2, 0),
      ('Khách trả sửa ba lần cùng một chỗ (mẫu)', 'Mất thêm hai ngày làm', 'Không chép lại góp ý thành danh sách', 'Gom góp ý thành danh sách, khách xác nhận rồi mới sửa', 0, 0)]


def _nd(loai, tt, nganh, n):
    """Điền các ô chữ, link tới đúng bước đang đứng: link phải nộp ở bước nào thì qua bước đó mới có."""
    L, chua = S.LOAI[loai], {can for _, _, can in S.LOAI[loai]['buoc'][tt:] if can}
    ra = {}
    for c in L['cot']:
        if c[2] == 'link':
            if c[0] not in chua and tt and not (c[0].startswith('ban_') and c[0] != 'ban_viet' and tt < 3):
                ra[c[0]] = f'{LINK}/{c[0].replace("_", "-")}'
        elif c[2] == 'chon':
            ra[c[0]] = c[3][n % len(c[3])]
        else:
            ra[c[0]] = nganh if c[0] == 'nganh' else CHU.get(c[0], 'Nội dung mẫu')
    return json.dumps(ra, ensure_ascii=False)


def tao(db, ql, nv, duyet):
    if db.execute('SELECT 1 FROM dv_sx WHERE mau=1').fetchone():
        return
    nay, luc = hom_nay(), bay_gio()
    truoc = lambda n: min(f'{cong_ngay(nay, -n)}T09:40:00', luc)  # noqa: E731
    hm = [r[0] for r in db.execute('SELECT id FROM dv_hm WHERE mau=1 AND bo=0 AND tt<3 ORDER BY id LIMIT 6')]
    for loai, ds in TEN.items():
        L = S.LOAI[loai]
        for n, ten in enumerate(ds):
            tt = n % len(L['buoc'])
            kieu, cuoi = L['buoc'][tt][1], n
            han = cong_ngay(nay, -2 if n == 1 else -5 - cuoi if kieu == 'xong' else 3 + 4 * n)
            ai = {k: nv[(n + i) % len(nv)] for i, k in enumerate(L['nguoi'])}
            i = chen(db, 'dv_sx', dict(loai=loai, ten=f'{ten} (mẫu)', tt=tt, xong=int(kieu == 'xong'), nd=_nd(loai, tt, NGANH[n % 3], n), ghi_chu='Mục mẫu để tập dùng.', hm_id=hm[n % len(hm)] if hm and n % 2 else None, **ai, duyet_id=duyet, tu=cong_ngay(han, -10), han=han,
                                       ngay=cong_ngay(han, 2) if loai != 'tu_lieu' else '', xong_ngay=han if kieu == 'xong' else '', gui_luc=truoc(1) if kieu == 'duyet' else '', tra='Rút gọn phần mở đầu giúp' if tt == 1 and n == 1 else '', boi=ql, created=truoc(15), updated=truoc(1), mau=1))
            chen(db, 'dv_nk', dict(loai='sx', doi_id=i, user_id=ql, viec='Tạo', luc=truoc(15)))
            if tt:
                chen(db, 'dv_nk', dict(loai='sx', doi_id=i, user_id=ai['lam_id'], viec=f"Chuyển sang: {L['buoc'][tt][0]}", luc=truoc(1)))
    for ten, nhom, pb, tt, n, ghi in KT:
        i = chen(db, 'dv_tl_kt', dict(ten=f'{ten} (mẫu)', nhom=nhom, link=LINK + '/tai-lieu', phien_ban=pb, ngay=cong_ngay(nay, -n), tt=tt, ghi_chu=ghi, boi=ql, created=truoc(n), updated=truoc(n), mau=1))
        chen(db, 'dv_nk', dict(loai='kt', doi_id=i, user_id=ql, viec='Thêm', luc=truoc(n)))
    for n, (xay, anh, lot, doi_gi, tt, doi) in enumerate(BH):
        d = dict(xay_ra=xay, anh_huong=anh, de_lot=lot, doi_gi=doi_gi, tt=tt, viet_id=nv[n], created=truoc(20 - n), updated=truoc(10 - n))
        if tt == 2:
            tri = chen(db, 'dv_tri', dict(loai='bh', ten=xay, nd=doi_gi, boi=ql, updated=truoc(10), mau=1))
            d |= dict(tri_id=tri, duyet_id=duyet, duyet_luc=truoc(10), doi_id=nv[(n + 1) % 3], hoi_ngay=cong_ngay(nay, 4 - 6 * n), doi=doi, **(dict(doi_nd='Đã thêm vào danh sách kiểm, hai bài gần nhất đều soát đủ.', doi_luc=truoc(2)) if doi else {}))
        chen(db, 'dv_bh', d)


def xoa(db):
    """Gọi TRƯỚC mau_dv_mkt.xoa (xóa dv_sx, dv_tl_kt mẫu cùng lịch sử, theo dv_mkt.BANG) và trước khi xóa tri thức mẫu."""
    db.execute(f"DELETE FROM dv_bh WHERE xay_ra IN({','.join('?' * len(BH))})", [b[0] for b in BH])
