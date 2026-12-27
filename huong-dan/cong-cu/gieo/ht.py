"""Dữ liệu bịa cho nhóm bài Hệ thống: thông báo, nhật ký sử dụng, sổ lỗi, sức khỏe. Chỉ chèn thêm; bảng nào chưa có thì bỏ qua."""
import datetime as dt
import json
import os
import sqlite3
import time

NAY = dt.datetime.now().replace(microsecond=0)


def luc(ngay=0, gio=None, phut=0):
    """Giờ ISO của ngay ngày trước; gio trống thì lùi phut phút kể từ lúc này."""
    d = NAY - dt.timedelta(days=ngay)
    return (d - dt.timedelta(minutes=phut) if gio is None else d.replace(hour=gio, minute=phut, second=0)).isoformat(timespec='seconds')


def mo(tep):
    c = sqlite3.connect(tep, timeout=20)
    c.row_factory = sqlite3.Row
    return c, {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def chen(c, bang, **o):
    return c.execute(f"INSERT OR IGNORE INTO {bang}({','.join(o)}) VALUES({','.join('?' * len(o))})", tuple(o.values())).lastrowid


def trung_tam(goc):
    c, co = mo(os.path.join(goc, 'crm.db'))
    chen(c, 'tai_khoan', ten='Nhân viên mẫu E', ten_dang_nhap='mau-e', vai_he_thong='thanh_vien', hoat_dong=0, tao=luc(40, 9), vao_luc=luc(9, 17, 20))
    id_ = {r['ten_dang_nhap']: r['id'] for r in c.execute('SELECT id,ten_dang_nhap FROM tai_khoan')}
    for i, (ten, khi) in enumerate((('mau-c', luc(1, 8, 12)), ('mau-d', luc(1, 8, 3)), ('mau-tn', luc(1, 7, 55)), ('mau-gd', luc(2, 9, 30)))):
        c.execute('UPDATE tai_khoan SET vao_luc=? WHERE id=? AND vao_luc IS NULL', (khi, id_[ten]))
    chu = id_['quantri']
    for viec, ct, khi in (('Thêm tài khoản', 'Nhân viên mẫu E (mau-e), Thành viên', luc(6, 9, 10)), ('Cài đặt hệ thống', 'Tự đăng xuất khi không dùng: 24 thành 12 giờ', luc(3, 10, 5)), ('Đặt lại mật khẩu', 'Nhân viên mẫu C', luc(2, 14, 22)),
                          ('Khóa tài khoản', 'Nhân viên mẫu E', luc(1, 17, 40)), ('Gửi thông báo', 'Họp toàn công ty 14:00. Cả công ty, 6 người', luc(1, 9, 0))):
        chen(c, 'nhat_ky', tai_khoan_id=chu, viec=viec, chi_tiet=ct, luc=khi)
    if 'rieng' in co:  # mức cảnh báo đặt sao cho máy nào chụp cũng ra một việc đỏ, một việc vàng
        r = c.execute("SELECT gia_tri FROM rieng WHERE khoa='cai_dat_ht'").fetchone()
        v = json.loads(r[0]) if r else {}
        c.execute("INSERT OR REPLACE INTO rieng VALUES('cai_dat_ht',?)", (json.dumps({**v, 'nguong': {'ram': [30, 99], 'dia': [30, 40], 'cpu': [98, 99]}}, ensure_ascii=False),))
    if 'tb_ban_tin' in co:
        het = [i for k, i in id_.items() if k not in ('quantri', 'mau-e')]
        for tieu, nd, cho, pv, xn, khi, doc in (('Quy định đổi trả áp dụng từ tháng sau', 'Mời mọi người đọc kỹ trước khi tư vấn khách.', 'Cả công ty', 'cong-ty', 1, luc(3, 9, 0), 6), ('Nghỉ Tết Dương lịch 01/01', 'Làm lại từ ngày 02/01.', 'Cả công ty', 'cong-ty', 0, luc(2, 16, 30), 5),
                                                ('Họp toàn công ty 14:00', 'Phòng họp lớn. Mang theo số liệu của phần mình.', 'Cả công ty', 'cong-ty', 1, luc(1, 9, 0), 4)):
            b = chen(c, 'tb_ban_tin', nguoi_gui=chu, pham_vi=pv, chon='[]', cho=cho, tieu=tieu, nd=nd, link='', xac_nhan=xn, tao=khi, hen='', gui_luc=khi)
            for n, i in enumerate(sorted(het)):
                chen(c, 'tb_tin', tai_khoan_id=i, loai='cong_ty', muc='lam', tieu=tieu, nd=nd, noi='Công ty', luc=khi, doc=khi if n and n <= doc else '', xac_nhan=xn, ban_tin_id=b)
        chen(c, 'tb_ban_tin', nguoi_gui=chu, pham_vi='phong', chon='[2]', cho='Phòng Sale', tieu='Chốt số cuối tháng', nd='', link='', xac_nhan=0, tao=luc(), hen=(NAY + dt.timedelta(days=1)).replace(hour=8, minute=0).isoformat()[:16])
        for ai in ('quantri', 'mau-a', 'mau-tn'):
            for loai, muc, tieu, nd, nut, noi, khi, doc in (
                    ('don_vuong', 'gap', '2 đơn giao lỗi cần gọi khách', 'Gọi sớm thì còn cứu được đơn.', 'Xem đơn', 'Dự án mẫu', luc(phut=18), ''), ('toi_gio', 'lam', '3 việc tới giờ gọi', 'Việc sớm nhất hẹn lúc 9:00.', 'Mở việc', 'Dự án mẫu', luc(phut=26), ''),
                    ('don_kq', 'biet', 'Đơn nghỉ phép đã được duyệt', '', 'Xem đơn', 'Nhân sự', luc(phut=55), ''), ('tom_tat', 'biet', 'Tóm tắt buổi sáng', 'Hôm qua 12 đơn mới, còn 5 việc chưa làm.', '', 'Tổng kết', luc(1, 8, 0), luc(1, 8, 20))):
                chen(c, 'tb_tin', tai_khoan_id=id_[ai], loai=loai, muc=muc, tieu=tieu, nd=nd, duong='/an-cung/#viec' if nut else '', nut=nut, noi=noi, luc=khi, doc=doc)
    c.commit()
    c.close()
    return id_


# người: (giờ vào, các màn đã mở: (nơi, màn, phút, số lần lưu))
LUOT = {'mau-a': (8, (('an-cung', 'viec', 62, 14), ('an-cung', 'khach', 41, 9), ('an-cung', 'don', 35, 6), ('an-cung', 'tro-ly', 28, 5))), 'mau-b': (8, (('msmile', 'viec', 48, 11), ('msmile', 'don', 39, 8), ('an-cung', 'lich', 17, 3))),
        'mau-c': (9, (('msmile', 'khach', 44, 7), ('msmile', 'viec', 30, 6))), 'mau-d': (9, (('msmile', 'don', 26, 4), ('msmile', 'khach', 19, 2))), 'mau-tn': (8, (('an-cung', 'dashboard', 33, 0), ('an-cung', 'khach', 29, 5), ('an-cung', 'cham-diem', 24, 6))),
        'quantri': (9, (('tt', 'tong-quan', 22, 0), ('an-cung', 'dashboard', 15, 0), ('tt', 'nhan-su', 8, 2)))}


def su_dung(goc, id_):
    c, co = mo(os.path.join(goc, 'su-dung.db'))
    if 'phien' in co:
        for ngay in range(13, 0, -1):
            for k, (ten, (gio, cac)) in enumerate(LUOT.items()):
                if (ngay + k) % 5 == 0 or ten == 'mau-d' and ngay < 9:  # nghỉ một hôm; một người lâu không dùng
                    continue
                for ca, g in enumerate((gio, gio + 5)):
                    toi = ten == 'mau-b' and ngay == 2 and ca  # một lượt buổi tối, ở nơi mới
                    t = (NAY - dt.timedelta(days=ngay)).replace(hour=21 if toi else g, minute=(ngay * 7 + k * 3) % 25, second=0)
                    ds = [(ma, man, (p + (ngay * 5 + k) % 9) * 60 // 2, (v + ngay % 3) // 2 if v else 0) for ma, man, p, v in cac]
                    giay = sum(x[2] for x in ds)
                    p = chen(c, 'phien', tk_id=id_[ten], dau=t.isoformat(), cuoi=(t + dt.timedelta(seconds=giay)).isoformat(), ip='198.51.100.7' if toi else f'203.0.113.{10 + k}', may='Chrome' if k % 2 else 'Edge', dt=int(bool(toi)), giay=giay, lan=len(ds),
                             viec=sum(x[3] for x in ds), cac_ma=' ' + ' '.join(dict.fromkeys(x[0] for x in ds)) + ' ')
                    for ma, man, s, v in ds:
                        chen(c, 'mo', luc=t.isoformat(), tk_id=id_[ten], phien=p, ma=ma, man=man, giay=s, viec=v)
                        c.execute('INSERT INTO dung VALUES(?,?,?,?,?,?,?,?) ON CONFLICT DO UPDATE SET lan=lan+excluded.lan,giay=giay+excluded.giay,viec=viec+excluded.viec', (t.isoformat()[:10], t.hour, id_[ten], ma, man, 1 + ngay % 3, s, v))
                        t += dt.timedelta(seconds=s)
        c.commit()
    c.close()


def so_loi(goc, id_):
    c, co = mo(os.path.join(goc, 'so-loi.db'))
    if 'su_co' in co:
        for i, (ma, muc, loai, noi, loi, lan, dau, cuoi, tt) in enumerate((
                ('an-cung', 'loi', 'TimeoutError', 'Màn Đơn hàng', 'Quá 15 giây chưa có trả lời', 3, luc(1, 14, 10), luc(phut=95), 'moi'), ('msmile', 'cham', 'Chậm', 'Màn Khách hàng', 'Mở mất 6 giây', 2, luc(1, 10, 5), luc(1, 16, 40), 'moi'),
                ('msmile', 'loi', 'TypeError', 'Màn Lịch chăm sóc', 'Thiếu ngày hẹn', 6, luc(2, 9, 30), luc(phut=140), 'moi'), ('an-cung', 'loi', 'NetworkError', 'Màn Việc hôm nay', 'Mất kết nối', 1, luc(4, 11, 0), luc(4, 11, 0), 'da_sua'),
                ('trung-tam', 'loi', 'TimeoutError', 'Màn Tổng quan', 'Quá 15 giây chưa có trả lời', 2, luc(5, 8, 15), luc(5, 8, 40), 'da_sua'))):
            k = chen(c, 'su_co', van=f'gieo-ht-{i}', ma=ma, nguon='trinh-duyet', muc=muc, loai=loai, noi=noi, loi=loi, dau='[]', kem='{}', dau_tien=dau, cuoi=cuoi, lan=lan, tt=tt, sua_luc=cuoi if tt == 'da_sua' else '', ghi='Tự sửa: mạng chậm nhất thời' if tt == 'da_sua' else '')
            c.execute('INSERT OR IGNORE INTO su_co_ngay VALUES(?,?,?)', (k, cuoi[:10], (lan + 1) // 2))
            for u in list(id_.values())[1:2 + lan // 2]:
                c.execute('INSERT OR IGNORE INTO su_co_nguoi VALUES(?,?)', (k, u))
        c.commit()
    c.close()


def suc_khoe(goc):
    c, co = mo(os.path.join(goc, 'suc-khoe.db'))
    if 'canh_bao' in co:
        c.execute("INSERT OR REPLACE INTO kiem VALUES('bat_dau_do',?,'{}')", (luc(20, 8),))
        chen(c, 'sap', tu=luc(8, 12, 5), den=luc(8, 12, 17), vi='CRM hoặc máy chủ tắt')
        them = json.dumps(dict(ram_tong=8192, dia_con=31.5, dia_tong=80, inode=None, nhan=4, rieng={}))
        for g in range(24):
            t = NAY - dt.timedelta(hours=g)
            gio, dong = t.isoformat()[:13], 1 if 8 <= t.hour <= 18 else .2
            chen(c, 'may', luc=gio + ':30' if g else luc(phut=1)[:16], cpu=18 + 20 * dong + g % 4, ram=46 + 5 * dong, dia=61, trao=0, them=them)
            c.execute('INSERT OR IGNORE INTO luu_luong VALUES(?,?,?,?,?,?)', (gio, int(900 * dong) + g * 3, 40, int(12 * dong), 1 if g in (3, 20) else 0, int(28e6 * dong)))
            for ma, dg in (('an-cung', 'GET /api/don'), ('an-cung', 'GET /api/khach'), ('msmile', 'GET /api/don'), ('msmile', 'GET /api/viec'), ('trung-tam', 'GET tong-quan')):
                o = [int(x * dong) for x in (60, 80, 50, 20, 6, 1)] + [0] * 4
                chen(c, 'duong', gio=gio, ma=ma, duong=dg, lan=sum(o), tong=sum(o) * 85.0, lau=640.0, hong=0, o=json.dumps(o))
        for p in range(2, 58):
            chen(c, 'may', luc=luc(phut=p)[:16], cpu=24 + p % 7, ram=48, dia=61, trao=0, them=them)
        for khoa, muc, tieu, ct, tu, dong in (('dia', 'nguy', 'Ổ đĩa máy chủ đã dùng nhiều', 'Đầy ổ là không lưu được đơn.', luc(phut=110), ''), ('ram', 'canh', 'RAM máy chủ đang dùng nhiều', 'Hết RAM thì dự án có thể tự dừng.', luc(phut=70), ''), ('loi', 'canh', '6 lượt mở bị hỏng trong 5 phút', 'Mở Sổ lỗi để biết hỏng ở đâu.', luc(phut=600), luc(phut=585))):
            chen(c, 'canh_bao', khoa=khoa, muc=muc, tieu=tieu, ct=ct, mo=tu, cuoi=tu, dong=dong)
        c.commit()
    c.close()
    ngoai = os.path.join(goc, 'sao-luu-ngoai.txt')
    if not os.path.exists(ngoai):
        with open(ngoai, 'w', encoding='utf-8') as f:
            f.write('dữ liệu mẫu')
        os.utime(ngoai, (time.time() - 2 * 86400,) * 2)


def gieo(du_lieu):
    goc = os.path.join(du_lieu, 'trung-tam')
    id_ = trung_tam(goc)
    su_dung(goc, id_)
    so_loi(goc, id_)
    suc_khoe(goc)
