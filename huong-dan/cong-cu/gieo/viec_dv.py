"""Gieo dự án Dịch vụ cho CRM mẫu: /mau-dv/, khách "Khách mẫu". Mọi tên, hạng mục đều bịa."""
import datetime as dt
import os
import sqlite3

NGUOI = (('quantri', 'quanly'), ('mau-tn', 'pho_ql'), ('mau-a', 'nv'), ('mau-b', 'nv'), ('mau-mk', 'nv'))
# tên: (người làm, bước, số ngày tới hạn, chữ của lần gửi hoặc trả gần nhất)
HM = {'Hồ sơ giới thiệu công ty': ('mau-a', 1, 4, 'Bản đầu, đã đủ 12 trang'), 'Video giới thiệu nhà máy': ('mau-mk', 0, -2, ''), 'Trang chủ website': ('mau-b', 2, 9, 'Đã sửa theo góp ý lần 1'),
      'Bộ câu hỏi thường gặp': ('mau-a', 3, -8, 'Đủ 20 câu'), 'Mười bài giới thiệu dịch vụ': ('mau-mk', 0, 18, ''), 'Kịch bản gọi khách cũ': ('mau-b', 0, 25, ''), 'Kế hoạch giai đoạn sau': (None, 0, 40, '')}


def gieo(du_lieu):
    t, c = (sqlite3.connect(os.path.join(du_lieu, d, 'crm.db'), timeout=20) for d in ('trung-tam', 'mau-dv'))
    nay = dt.date.today()
    luc = lambda n, g=9: f'{nay - dt.timedelta(n)}T{g:02d}:15:00'  # noqa: E731
    da = t.execute("SELECT id FROM du_an WHERE ma='mau-dv'").fetchone()[0]
    ids = {}
    for tk, vai in NGUOI:
        i, ten, gioi = t.execute('SELECT id,ten,gioi FROM tai_khoan WHERE ten_dang_nhap=?', (tk,)).fetchone()
        ids[tk] = c.execute('INSERT INTO users(name,role,active,gioi) VALUES(?,?,1,?)', (ten, vai, gioi)).lastrowid
        t.execute('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,?,?)', (i, da, ids[tk]))
    v = c.execute('SELECT COALESCE(MAX(v),0) FROM dv_hm').fetchone()[0]
    for n, (ten, (lam, tt, han, bao)) in enumerate(HM.items(), 1):
        i = c.execute('SELECT id FROM dv_hm WHERE ten=?', (ten,)).fetchone()[0]
        c.execute("UPDATE dv_hm SET lam_id=?,boi=?,duyet_id=?,tt=?,han=?,lan=?,gui_luc=?,duyet_luc=?,xong_luc=?,khach_ten=?,khach_ngay=?,v=? WHERE id=?",
                  (ids.get(lam), ids['mau-tn'], ids['mau-tn'], tt, str(nay + dt.timedelta(han)), int(tt > 0), luc(2) if tt else '', luc(1) if tt > 1 else '', luc(1) if tt == 3 else '',
                   'Chị Hoa, phòng Kinh doanh' if tt == 3 else '', str(nay - dt.timedelta(1)) if tt == 3 else '', v + n, i))
        if tt:
            c.execute("INSERT INTO dv_buoc(hm_id,user_id,viec,nd,link,luc) VALUES(?,?,'Gửi duyệt',?,'https://vidu.vn/tai-lieu',?)", (i, ids[lam], bao, luc(2)))
        if tt > 1:
            c.execute("INSERT INTO dv_buoc(hm_id,user_id,viec,luc) VALUES(?,?,'Hải Phong duyệt',?)", (i, ids['mau-tn'], luc(1)))
    for n, (i, tt, han) in enumerate(c.execute('SELECT id,tt,han FROM dv_hm ORDER BY id').fetchall()):  # mức gấp, giờ, ngày bắt đầu, việc cần làm
        c.execute('UPDATE dv_hm SET uu=?,gio=?,tu=? WHERE id=?', ((0, 2, 1)[n % 3], (6, 16, 8, 4)[n % 4], str(dt.date.fromisoformat(han) - dt.timedelta(6 + n % 5 * 3)), i))
        for k, viec in enumerate(('Gom tài liệu', 'Làm bản nháp', 'Rà lại và hoàn thiện')):
            c.execute('INSERT INTO dv_muc(hm_id,ten,xong) VALUES(?,?,?)', (i, viec, luc(1) if tt == 3 or k <= n % 3 - (tt == 0) else ''))
    c.execute("UPDATE dv_hm SET vuong='Chờ khách gửi ảnh nhà máy',vuong_luc=? WHERE ten='Video giới thiệu nhà máy'", (luc(1),))
    for loai, ten, nd, nguon, tt in (('tl', 'Bộ nhận diện của khách', 'Logo, màu, phông chữ', 'https://vidu.vn/nhan-dien', ''), ('so', 'Số năm hoạt động', '15 năm', 'Giấy đăng ký kinh doanh', 'dung'),
                                     ('so', 'Số khách đã phục vụ', '300 khách', '', 'cho')):
        c.execute('INSERT INTO dv_tri(loai,ten,nd,nguon,tt,boi,updated) VALUES(?,?,?,?,?,?,?)', (loai, ten, nd, nguon, tt, ids['mau-tn'], luc(3)))
    for x in (t, c):
        x.commit()
        x.close()
