"""Gieo mục tiêu và việc được giao cho CRM mẫu. Tên, số đều bịa. Con số tự lấy thì máy tự tính từ dữ liệu mẫu khi mở."""
import datetime as dt
import os
import sqlite3


def gieo(du_lieu):
    c = sqlite3.connect(os.path.join(du_lieu, 'trung-tam', 'crm.db'))
    tk = dict(c.execute('SELECT ten_dang_nhap,id FROM tai_khoan'))
    nay = dt.date.today()
    luc = dt.datetime.now().isoformat(sep=' ', timespec='seconds')
    ngay = lambda n: (nay + dt.timedelta(n)).isoformat()  # noqa: E731
    cn = 6 - nay.weekday()  # Chủ nhật tuần này
    quy = f'{nay.year}-{(nay.month + 2) // 3}'
    c.execute('DELETE FROM giao_viec_buoc')
    for b in ('viec_phan_hoi', 'giao_viec_tep', 'giao_viec_nguoi', 'giao_viec_muc', 'giao_viec', 'ket_qua_so', 'mt_moc', 'mt_ra', 'ket_qua', 'muc_tieu'):
        c.execute(f'DELETE FROM {b}')
    kq = {}
    for ten, ai, ds in (
            ('Bán được nhiều hơn cho khách đã mua', 'mau-gd', (
                ('mua', 'Khách đã mua quay lại mua tiếp', 8, 20, '%', 'mau-tn', 'mua_lai', 'an-cung', None),
                ('goi', 'Việc chăm khách làm đúng hẹn', 60, 90, '%', 'mau-a', 'dung_hen', 'an-cung', None),
                ('video', 'Video khách thật chia sẻ', 0, 30, 'video', 'mau-mk', '', '', 26))),
            ('Giảm đơn hoàn mà không giảm số đơn', 'mau-gd', (
                ('hoan', 'Tỷ lệ đơn hoàn, hủy', 20, 8, '%', 'mau-tn', 'hoan', 'an-cung', None),
                ('xac', 'Đơn có gọi xác nhận trước khi gửi', 40, 95, '%', 'mau-b', '', '', 71)))):
        m = c.execute('INSERT INTO muc_tieu(quy,ten,ai,tao,tao_boi) VALUES(?,?,?,?,?)', (quy, ten, tk[ai], luc, tk['mau-gd'])).lastrowid
        for i, (k, t, dau, dich, dv, a, nguon, ma, so) in enumerate(ds):
            kq[k] = c.execute('INSERT INTO ket_qua(muc_tieu_id,ten,dau,dich,dv,ai,nguon,ma,thu_tu) VALUES(?,?,?,?,?,?,?,?,?)', (m, t, dau, dich, dv, tk[a], nguon, ma, i)).lastrowid
            if so is not None:
                c.execute('INSERT INTO ket_qua_so VALUES(?,?,?,?,?)', (kq[k], ngay(0), so, luc, tk[a]))
    _cay(c, tk, quy, luc, nay)
    for ten, k, giao, ai, han, uu, xong_khi, tt, tra in (
            ('Gọi lại 40 khách mua cách đây 60 ngày', 'mua', 'mau-tn', 'mau-a', cn, 1, '40 khách có ghi kết quả cuộc gọi trên CRM', 1, ''),
            ('Dọn hết việc quá hạn của tuần trước', 'goi', 'mau-tn', 'mau-a', -1, 1, 'Không còn việc nào quá hạn', 1, ''),
            ('Soạn 3 lời mở đầu cho cuộc gọi mua lại', 'mua', 'mau-tn', 'mau-a', cn, 0, '3 lời gọi, mỗi lời dưới 30 giây', 0, ''),
            ('Ghi lại 10 câu khách hay hỏi', '', 'mau-a', 'mau-a', cn + 2, 0, '10 câu hỏi kèm câu trả lời', 2, ''),
            ('Gọi xác nhận mọi đơn trước 10 giờ sáng', 'xac', 'mau-tn', 'mau-b', cn, 1, 'Đơn nào cũng có ghi chú đã gọi', 1, 'Còn 6 đơn hôm qua chưa có ghi chú'),
            ('Hỏi lý do 20 đơn hoàn gần nhất', 'hoan', 'mau-tn', 'mau-b', cn + 3, 0, 'Bảng lý do của 20 đơn', 2, ''),
            ('Quay 6 video khách thật trong tuần', 'video', 'mau-gd', 'mau-mk', cn, 1, '6 video khách đồng ý cho dùng', 1, ''),
            ('Chia lại khách chưa ai gọi cho cả nhóm', 'goi', 'mau-gd', 'mau-tn', 0, 1, 'Không còn khách nào chưa có người giữ', 1, ''),
            ('Thống kê lý do hoàn tháng trước', 'hoan', 'mau-gd', 'mau-tn', -6, 0, 'Một trang, có 3 lý do nhiều nhất', 3, ''),
            ('Sửa kịch bản xác nhận đơn', 'xac', 'mau-tn', 'mau-b', -4, 0, 'Kịch bản mới cả nhóm đang dùng', 3, '')):
        i = c.execute('INSERT INTO giao_viec(ten,kq_id,giao,ai,han,uu,xong_khi,duyet,tt,tao,xong_luc,tra) VALUES(?,?,?,?,?,?,?,1,?,?,?,?)',
                      (ten, kq.get(k), tk[giao], tk[ai], ngay(han), uu, xong_khi, tt, luc, ngay(-2) + ' 16:30:00' if tt == 3 else '', tra)).lastrowid
        for b in ('giao', *(('nhan',) if tt else ()), *(('gui',) if tt > 1 else ()), *(('duyet',) if tt == 3 else ())):
            c.execute('INSERT INTO giao_viec_buoc(viec_id,ai,viec,luc) VALUES(?,?,?,?)', (i, tk[giao if b in ('giao', 'duyet') else ai], b, luc))
        if tra:
            c.execute("INSERT INTO giao_viec_buoc(viec_id,ai,viec,nd,luc) VALUES(?,?,'tra',?,?)", (i, tk[giao], tra, luc))
    # Một việc có việc con, bước nhỏ và trao đổi
    cha, han = c.execute("SELECT id,han FROM giao_viec WHERE ten LIKE 'Gọi lại 40 khách%'").fetchone()
    c.execute('UPDATE giao_viec SET mo_ta=? WHERE id=?', ('Lấy danh sách ở màn Khai thác khách. Hỏi thăm việc dùng hàng trước, rồi mới mời mua tiếp.\nMẫu ghi kết quả: https://vi-du.vn/mau-ghi-cuoc-goi', cha))
    c.executemany('INSERT INTO giao_viec_muc(viec_id,nd,xong,boi) VALUES(?,?,?,?)', [(cha, nd, luc if x else '', tk['mau-a'] if x else None) for nd, x in (
        ('Lọc danh sách khách mua cách đây 50 tới 70 ngày', 1), ('Soạn 3 câu mở đầu, đọc thử thành tiếng', 1), ('Gọi mỗi ngày 15 khách, ghi kết quả ngay sau cuộc gọi', 0), ('Hẹn ngày gọi lại cho khách chưa quyết', 0))])
    for ten, ai, tt in (('Chuẩn bị ưu đãi cho khách mua lại', 'mau-tn', 3), ('Gọi 20 khách mua nhiều tiền nhất', 'mau-a', 1), ('Nhắn tin cho khách không nghe máy', 'mau-b', 1)):
        i = c.execute("INSERT INTO giao_viec(ten,kq_id,giao,ai,han,xong_khi,duyet,tt,tao,xong_luc,cha_id) VALUES(?,?,?,?,?,'',0,?,?,?,?)", (ten, kq['mua'], tk['mau-tn'], tk[ai], han, tt, luc, luc if tt == 3 else '', cha)).lastrowid
        c.execute("INSERT INTO giao_viec_buoc(viec_id,ai,viec,luc) VALUES(?,?,'giao',?)", (i, tk['mau-tn'], luc))
    for a, nd in (('mau-a', 'Em gọi được 12 khách rồi, 3 khách hẹn cuối tuần'), ('mau-tn', 'Tốt, khách hẹn thì nhớ đặt ngày gọi lại nhé')):
        c.execute("INSERT INTO giao_viec_buoc(viec_id,ai,viec,nd,luc) VALUES(?,?,'loi',?,?)", (cha, tk[a], nd, luc))
    # Người phối hợp, link đính kèm, phản hồi việc trong tháng
    c.executemany("INSERT INTO giao_viec_nguoi VALUES(?,'phoi',?,?,?)", [(cha, tk[i], tk['mau-tn'], luc) for i in ('mau-b', 'mau-cs') if i in tk])
    c.execute("INSERT INTO giao_viec_tep(viec_id,kieu,nd,ten,ai,luc) VALUES(?,'link','https://vi-du.vn/danh-sach-khach','Danh sách khách cần gọi',?,?)", (cha, tk['mau-tn'], luc))
    viec = {t: (i, g, a) for i, t, g, a in c.execute('SELECT id,ten,giao,ai FROM giao_viec WHERE giao<>ai ORDER BY id DESC')}
    for ten, gio, tra, bo in (('Gọi lại 40 khách', 9, 9, ''), ('Dọn hết việc', 10, 13, ''), ('Soạn 3 lời', 8, 8, ''), ('Gọi xác nhận', 9, 11, ''), ('Hỏi lý do 20', 14, 16, ''), ('Sửa kịch bản', 10, 15, ''), ('Gọi 20 khách', 14, 14, ''), ('Nhắn tin cho', 15, 17, 'Đang gặp khách theo lịch')):
        i, g, a = next(v for t, v in viec.items() if t.startswith(ten))
        if g != a:
            n = ngay(-min(1, nay.day - 1)) + 'T'
            c.execute('INSERT INTO viec_phan_hoi(loai,ma,ai,giao,luc,han,nhac,tra,tre,bo,bo_boi,bo_ly_do) VALUES(?,?,?,?,?,?,2,?,?,?,?,?)', ('phieu', i, a, g, f'{n}{gio:02}:05:00', f'{n}{gio:02}:35:00', f'{n}{tra:02}:20:00', int(tra > gio), luc.replace(' ', 'T') if bo else '', g if bo else None, bo))
    # Việc giao trong Chat nội bộ, hiện thêm ở Việc của tôi và thẻ Văn phòng
    stt = c.execute('SELECT n FROM tc_dem').fetchone()[0]
    ai = [tk[i] for i in ('mau-gd', 'mau-tn', 'mau-a', 'mau-b')]
    p = c.execute("INSERT INTO tc_phong(kieu,ten,tao_boi,tao,stt) VALUES('nhom','Sale ca sáng',?,?,?)", (tk['mau-tn'], luc, stt + 1)).lastrowid
    c.executemany('INSERT INTO tc_tv(phong_id,tk_id,truong,vao,stt) VALUES(?,?,?,?,?)', [(p, i, int(i == tk['mau-tn']), luc, stt + 1) for i in ai])
    for n, (nd, a, han) in enumerate((('Gửi danh sách khách chưa nghe máy', 'mau-a', ngay(1) + 'T09:00'), ('Chụp lại 3 mẫu hàng mới về', 'mau-a', ngay(2) + 'T15:00'), ('Kiểm lại địa chỉ đơn giao lỗi', 'mau-b', ngay(1) + 'T11:00')), 2):
        i = c.execute("INSERT INTO tc_tin(phong_id,tk_id,kieu,nd,luc,stt) VALUES(?,?,'viec',?,?,?)", (p, tk['mau-tn'], nd, luc, stt + n)).lastrowid
        c.execute('INSERT INTO tc_viec(tin_id,tk_id,boi,han) VALUES(?,?,?,?)', (i, tk[a], tk['mau-tn'], han))
    c.execute("UPDATE giao_viec SET phong_id=? WHERE ten LIKE 'Dọn hết việc%'", (p,))
    c.execute('UPDATE tc_phong SET cuoi_id=?,cuoi_luc=? WHERE id=?', (i, luc, p))
    c.execute('UPDATE tc_dem SET n=?', (stt + n,))
    c.commit()
    c.close()


def _cay(c, tk, quy, luc, nay):
    """Cây mẫu: năm, quý, dự án, phòng, người; phiếu rà tuần này và một đề xuất chờ duyệt."""
    ph = c.execute('SELECT phong_id FROM nhan_vien WHERE tai_khoan_id=? AND phong_id IS NOT NULL', (tk['mau-tn'],)).fetchone() if c.execute("SELECT 1 FROM pragma_table_info('nhan_vien') WHERE name='tai_khoan_id'").fetchone() else None

    def mt(ky, ten, ai, cap, cha, ds, vi='', ma='', phong=None, bo=0):
        m = c.execute('INSERT INTO muc_tieu(quy,ten,ai,tao,tao_boi,cap,cha_id,ma,phong_id,vi_sao,bo) VALUES(?,?,?,?,?,?,?,?,?,?,?)', (ky, ten, tk[ai], luc, tk['mau-tn' if bo else 'mau-gd'], cap, cha, ma, phong, vi, bo)).lastrowid
        for i, (t, dau, dich, dv, nguon, m_, giu, gop) in enumerate(ds):
            c.execute('INSERT INTO ket_qua(muc_tieu_id,ten,dau,dich,dv,ai,nguon,ma,thu_tu,giu,gop,rieng) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)', (m, t, dau, dich, dv, tk[ai], nguon, m_, i, giu, gop, int(cap == 'ng')))
        return m
    k1 = lambda m: c.execute('SELECT MIN(id) FROM ket_qua WHERE muc_tieu_id=?', (m,)).fetchone()[0]  # noqa: E731
    nam = mt(quy[:5] + '0', 'Bán hàng đều hơn, ít phụ thuộc quảng cáo', 'mau-gd', 'cty', None, (('Doanh số cả năm', 0, 190, 'triệu', 'doanh_so', 'an-cung', 0, None), ('Tỷ lệ đơn hoàn, hủy', 12, 12, '%', 'hoan', 'an-cung', 1, None)), 'Có khách quen thì tháng nào cũng đủ việc')
    c.execute('UPDATE muc_tieu SET cha_id=? WHERE quy=? AND cha_id IS NULL AND id<>?', (nam, quy, nam))
    da = mt(quy, 'Doanh số quý này của Dự án mẫu', 'mau-tn', 'da', nam, (('Doanh số', 0, 125, 'triệu', 'doanh_so', 'an-cung', 0, k1(nam)),), 'Giữ nhịp cho cả năm', 'an-cung')
    for ai, dich in (('mau-a', 60), ('mau-b', 50)):
        mt(quy, 'Phần doanh số của tôi', ai, 'ng', da, (('Doanh số', 0, dich, 'triệu', 'doanh_so', 'an-cung', 0, k1(da)),))
    if ph:
        mt(quy, 'Gọi lại khách đúng hẹn cả phòng', 'mau-tn', 'ph', da, (('Việc chăm khách làm đúng hẹn', 60, 90, '%', 'dung_hen', 'an-cung', 0, None),), '', '', ph[0], 2)
    t = (nay - dt.timedelta(nay.weekday()))
    for ten, tin, vuong, toi in (('Phần doanh số của tôi', 2, 'Khách mới ít hơn tháng trước', 'Gọi lại 40 khách mua cách đây 60 ngày'), ('Giảm đơn hoàn mà không giảm số đơn', 3, '', 'Gọi xác nhận mọi đơn trước 10 giờ sáng'), ('Doanh số quý này của Dự án mẫu', 1, 'Thiếu người trực tin nhắn buổi tối', 'Xếp lại ca trực, thử thêm một người')):
        m, ai = c.execute('SELECT id,ai FROM muc_tieu WHERE ten=? AND bo=0', (ten,)).fetchone()
        c.execute('INSERT INTO mt_ra(muc_tieu_id,tuan,ai,tin,vuong,toi,luc) VALUES(?,?,?,?,?,?,?)', (m, t.isoformat(), ai, tin, vuong, toi, luc))
