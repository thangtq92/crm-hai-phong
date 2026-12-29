"""Dữ liệu bịa cho bài Nói chuyện riêng: một buổi đã xong hai tuần trước và một buổi hẹn hôm nay giữa Trưởng nhóm mẫu và Nhân viên mẫu A."""
import datetime
import os
import sqlite3


def gieo(du_lieu):
    c = sqlite3.connect(os.path.join(du_lieu, 'trung-tam', 'crm.db'))
    tk = dict(c.execute('SELECT ten_dang_nhap,id FROM tai_khoan'))
    nay = datetime.date.today()
    cu, luc = (nay - datetime.timedelta(days=14)).isoformat(), datetime.datetime.now().isoformat(' ', 'seconds')
    for ma, ngay, tt, hop in (('nc-mau-cu', cu, 1, cu), ('nc-mau-nay', nay.isoformat(), 0, '')):
        c.execute('INSERT OR IGNORE INTO nc_cuoc(ma,ql,nv,ngay,gio,tt,hop,tao) VALUES(?,?,?,?,?,?,?,?)', (ma, tk['mau-tn'], tk['mau-a'], ngay, '16:30', tt, hop, luc))
    c.commit()
    c.close()
