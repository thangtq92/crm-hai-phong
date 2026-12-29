"""Bộ dữ liệu mẫu cho dự án Dịch vụ: người mẫu, hạng mục ở mọi bước kèm lịch sử duyệt, kho tri thức. Gọi qua Trung tâm lúc tạo dự án.
Dòng mẫu mang mau=1 và có "(mẫu)" sau tên. Giai đoạn, hạng mục người tạo đã nhập thì để nguyên."""
from . import dich_vu as dv
from . import dv_bc_nguoi, dv_bct_thang, dv_ket_qua, dv_sx, dv_tl_kt  # noqa: F401 - khai các bảng mà xoa() phải dọn
from . import mau_dv_abm, mau_dv_hd, mau_dv_hs, mau_dv_ky, mau_dv_mkt, mau_dv_nh, mau_dv_nl, mau_dv_ph, mau_dv_sx, mau_dv_tc, mau_dv_them, media_bo_mau, nhan
from .core import bay_gio, chen, cong_ngay, hom_nay, ngay_vn

LINK = 'https://example.com/tai-lieu-mau'
GD = ['Khởi động', 'Triển khai', 'Nghiệm thu']
# (tên, giai đoạn, hạn cách hôm nay, các bước đã đi, khách duyệt, người làm thứ mấy hoặc None = chưa giao)
# Bước: g gửi, d Hải Phong duyệt, t Hải Phong trả, k khách duyệt, s khách yêu cầu sửa
HM = [('Bản kế hoạch tổng thể', 0, -34, 'gdk', 1, 0), ('Bộ câu hỏi tìm hiểu khách hàng', 0, -30, 'gd', 0, 1), ('Khảo sát hiện trạng', 0, -27, 'gtgdk', 1, 2), ('Định hướng hình ảnh', 0, -22, 'gdsgdk', 1, 0),
      ('Hồ sơ giới thiệu năng lực', 1, -12, 'gdk', 1, 1), ('Trang chủ website', 1, -6, 'gd', 1, 2), ('Video giới thiệu 60 giây', 1, -2, 'gt', 1, 0), ('Bộ bài đăng tháng này', 1, 0, 'g', 1, 1),
      ('Bảng giá và chính sách bán hàng', 1, 1, 'gd', 1, 0), ('Quy trình tiếp nhận khách', 1, 3, 'g', 0, 2), ('Bộ ảnh sản phẩm', 1, 5, '', 1, 1), ('Kịch bản tư vấn', 1, 7, '', 0, 0),
      ('Bài viết chuyên môn đợt 1', 1, 10, 'gds', 1, 2), ('Tài liệu đào tạo đội bán hàng', 1, 14, '', 1, None), ('Báo cáo giữa kỳ', 2, 20, '', 1, 0), ('Bàn giao tài khoản, tài liệu', 2, 32, '', 1, None),
      ('Buổi đào tạo sử dụng', 2, 36, '', 1, None), ('Biên bản nghiệm thu', 2, 40, '', 1, None)]
TRI = [('tl', 'Hồ sơ công ty khách hàng', 'Giới thiệu, ngành nghề, sản phẩm chính.', LINK, ''), ('tl', 'Biên bản họp khởi động', 'Mục tiêu, phạm vi, người liên hệ hai bên.', LINK, ''),
       ('so', 'Số năm hoạt động', '12 năm', 'Hồ sơ công ty, trang 2', 'dung'), ('so', 'Số khách đã phục vụ', 'Hai tài liệu ghi hai số khác nhau', 'Hồ sơ công ty và website', 'lech'),
       ('cam', 'tốt nhất thị trường', 'Không có căn cứ để chứng minh.', '', ''), ('cam', 'cam kết 100%', '', '', '')]
CHU = {'g': ('Gửi duyệt', 'Đã làm xong, mời xem ở link'), 'd': (f'{nhan.TEN} duyệt', 'Đạt yêu cầu'), 't': (f'{nhan.TEN} trả sửa', 'Phần mở đầu còn dài, rút gọn lại giúp'),
       'k': (f'{dv.TEN_KHACH} duyệt: Người liên hệ (mẫu)', 'Khách xác nhận qua email'), 's': (f'{dv.TEN_KHACH} yêu cầu sửa', 'Khách muốn đổi hình và bổ sung số liệu')}


def _hang_muc(db, i, ten, gd, han, buoc, khach, nv, duyet, ql):
    nay, luc0 = hom_nay(), lambda n, gio: f'{cong_ngay(hom_nay(), -n)}T{gio:02d}:{(i * 7) % 60:02d}:00'  # noqa: E731
    dau = max(-han, 0) + 2 * len(buoc) + 3  # ngày tạo, tính lùi
    h = dict(ten=f'{ten} (mẫu)', gd_id=gd, nhom=(dv.C.get('nhom') or [''])[i % max(1, len(dv.C.get('nhom') or ['']))], mo_ta='Hạng mục mẫu để tập dùng.', xong_khi='Người duyệt đồng ý, link mở được', lam_id=nv, duyet_id=duyet if nv else None, uu=(0, 1, 0, 2, 0, 1)[i % 6], gio=(4, 8, 6, 16, 3, 12)[i % 6],
             boi=ql, tu=cong_ngay(nay, -dau), han=cong_ngay(nay, han), khach_duyet=khach, created=luc0(dau, 8), mau=1)
    if h['tu'] > h['han']:
        h['tu'] = h['han']
    lich = [(ql, 'Tạo hạng mục', '', '', h['created'])]
    for j, b in enumerate(buoc):
        n = max(-han, 0) + 2 * (len(buoc) - 1 - j)  # bước cuối rơi vào hạn, hoặc hôm nay
        luc = min(luc0(n, 8), bay_gio())
        viec, nd = CHU[b]
        h.update(tt={'g': dv.HP, 'd': dv.KHACH if khach else dv.XONG, 'k': dv.XONG}.get(b, dv.LAM), updated=luc)
        if b == 'g':
            h.update(lan=h.get('lan', 0) + 1, gui_luc=luc, tra='', link=LINK)
        elif b == 'd':
            h['duyet_luc'] = luc
        elif b == 'k':
            h.update(khach_ten='Người liên hệ (mẫu)', khach_ngay=luc[:10])
            viec = f'{viec}, {ngay_vn(luc)}'
        else:
            h['tra'] = nd
        if h['tt'] == dv.XONG:
            h['xong_luc'] = luc
        lich.append((nv if b == 'g' else duyet, viec, nd, LINK if b in 'gk' else '', luc))
    h.setdefault('updated', h['created'])
    h['v'] = db.execute('SELECT COALESCE(MAX(v),0)+1 FROM dv_hm').fetchone()[0]
    id_ = chen(db, 'dv_hm', h)
    for uid, viec, nd, link, luc in lich:
        chen(db, 'dv_buoc', dict(hm_id=id_, user_id=uid, viec=viec, nd=nd, link=link, luc=luc))

HOP_TAC = (mau_dv_hd, mau_dv_ph, mau_dv_nl, mau_dv_hs, mau_dv_ky)  # đúng thứ tự tạo; xóa thì ngược lại


def tao(db, ql):
    """Trả số hạng mục mẫu. Đang có mẫu thì không thêm gì: tạo chồng lên là trùng khóa dv_nl và nhân đôi số liệu."""
    if co := db.execute('SELECT COUNT(*) FROM dv_hm WHERE mau=1').fetchone()[0]:
        return co
    nay = hom_nay()
    duyet = chen(db, 'users', dict(name='Người duyệt mẫu', role='pho_ql', active=1, mau=1))
    nv = [chen(db, 'users', dict(name=f'Nhân viên mẫu {i}', role='nv', active=1, mau=1)) for i in (1, 2, 3)]
    gd = [r[0] for r in db.execute('SELECT id FROM dv_gd WHERE bo=0 ORDER BY thu_tu,id')]
    if not gd:
        gd = [chen(db, 'dv_gd', dict(ten=f'{t} (mẫu)', tu=cong_ngay(nay, a), den=cong_ngay(nay, b), thu_tu=i, mau=1)) for i, (t, a, b) in enumerate(zip(GD, (-45, -20, 16), (-21, 15, 45)))]
    for i, (ten, g, han, buoc, khach, n) in enumerate(HM):
        _hang_muc(db, i, ten, gd[min(g, len(gd) - 1)], han, buoc, khach, None if n is None else nv[n], duyet, ql['id'])
    for loai, ten, nd, nguon, tt in TRI:
        chen(db, 'dv_tri', dict(loai=loai, ten=f'{ten} (mẫu)' if loai != 'cam' else ten, nd=nd, nguon=nguon, tt=tt, boi=ql['id'], updated=bay_gio(), mau=1))
    ids = [r[0] for r in db.execute('SELECT id FROM dv_hm WHERE mau=1 AND tt<3 ORDER BY id')]
    for n, i in enumerate(ids):  # việc cần làm trong từng hạng mục, tích dở
        for k, t in enumerate(('Gom tài liệu', 'Làm bản nháp', 'Rà lại và hoàn thiện')):
            chen(db, 'dv_muc', dict(hm_id=i, ten=t, xong=bay_gio() if k < n % 4 else ''))
    if len(ids) > 3:
        db.execute('UPDATE dv_hm SET truoc_id=? WHERE id=?', (ids[-3], ids[-1]))
        db.execute("UPDATE dv_hm SET vuong='Chờ khách gửi ảnh gốc',vuong_luc=? WHERE id=(SELECT id FROM dv_hm WHERE mau=1 AND tt=0 AND lam_id IS NOT NULL ORDER BY han LIMIT 1)", (bay_gio(),))
    mau_dv_mkt.tao(db, ql['id'], nv, duyet)
    for m in HOP_TAC:
        m.tao(db, ql['id'], nv)
    mau_dv_them.tao(db, ql['id'], nv, duyet)
    mau_dv_sx.tao(db, ql['id'], nv, duyet)
    mau_dv_abm.tao(db, ql['id'], nv)
    mau_dv_nh.tao(db, ql['id'], nv, duyet)
    mau_dv_tc.tao(db, ql['id'], nv, duyet)
    media_bo_mau.tao(db, ql['id'], nv)
    return db.execute('SELECT COUNT(*) FROM dv_hm WHERE mau=1').fetchone()[0]


def xoa(db):
    """Xóa mọi dòng mẫu, gọi trước khi xóa người mẫu. Hạng mục mẫu đã giao cho người thật thì chỉ bỏ, để phiếu giao việc của họ ở Trung tâm được hủy theo. Trả số hạng mục đã dọn."""
    that = [r[0] for r in db.execute('SELECT id FROM dv_hm WHERE mau=1 AND bo=0 AND lam_id IN(SELECT id FROM users WHERE mau=0)')]
    so = db.execute('SELECT COUNT(*) FROM dv_hm WHERE mau=1').fetchone()[0]
    mau_dv_sx.xoa(db)
    mau_dv_abm.xoa(db)
    mau_dv_nh.xoa(db)
    mau_dv_tc.xoa(db)
    mau_dv_them.xoa(db)
    for m in reversed(HOP_TAC):  # trước mau_dv_mkt.xoa: các dòng này trỏ vào hợp đồng, đơn vị, skill mẫu
        m.xoa(db)
    mau_dv_mkt.xoa(db)
    for i in that:
        dv._ghi(db, i, dict(bo=1, mau=0))
    db.execute('DELETE FROM dv_muc WHERE hm_id IN(SELECT id FROM dv_hm WHERE mau=1)')
    db.execute('DELETE FROM dv_buoc WHERE hm_id IN(SELECT id FROM dv_hm WHERE mau=1)')
    db.execute('DELETE FROM dv_kq WHERE hm_id IN(SELECT id FROM dv_hm WHERE mau=1)')
    db.execute('UPDATE dv_sx SET hm_id=NULL WHERE hm_id IN(SELECT id FROM dv_hm WHERE mau=1)')
    db.execute('DELETE FROM dv_hm WHERE mau=1')
    db.execute('UPDATE dv_hm SET truoc_id=NULL WHERE truoc_id IS NOT NULL AND truoc_id NOT IN(SELECT id FROM dv_hm WHERE bo=0)')
    db.execute('DELETE FROM dv_tri WHERE mau=1')
    db.execute('DELETE FROM dv_gd WHERE mau=1 AND id NOT IN(SELECT gd_id FROM dv_hm WHERE gd_id IS NOT NULL AND bo=0)')
    db.execute('UPDATE dv_gd SET mau=0 WHERE mau=1')
    nv = '(SELECT id FROM users WHERE mau=1)'
    db.execute(f'DELETE FROM dv_bc_ghi WHERE user_id IN {nv}')
    db.execute(f"DELETE FROM dv_ph WHERE loai<>'dt' AND ai IN {nv}")
    for bang, cot in (('dv_hm', 'lam_id'), ('dv_hm', 'duyet_id'), ('dv_hm', 'boi'), ('dv_buoc', 'user_id'), ('dv_tri', 'boi'), ('dv_bh', 'viet_id'), ('dv_bh', 'duyet_id'), ('dv_bh', 'doi_id'), ('dv_bct', 'sua_boi'), ('dv_bct_ban', 'duyet_id'), ('dv_bct_gui', 'boi'), ('dv_tl_kt', 'boi'), ('dv_hm', 'duyet2_id'), ('dv_hm', 'duyet3_id'),
                      ('dv_kq', 'boi'), ('dv_sx', 'lam_id'), ('dv_sx', 'lam2_id'), ('dv_sx', 'dang_id'), ('dv_sx', 'duyet_id'), ('dv_sx', 'boi')):
        db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} IN {nv}')
    return so
