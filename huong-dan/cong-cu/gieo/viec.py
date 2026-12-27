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
    for b in ('giao_viec', 'ket_qua_so', 'ket_qua', 'muc_tieu'):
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
    c.commit()
    c.close()
