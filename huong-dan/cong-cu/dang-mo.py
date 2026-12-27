"""Cho vài người của CRM mẫu đang mở CRM lúc này, để chụp màn Văn phòng, Tổng quan. Trạng thái chỉ giữ 3 phút nên chạy ngay trước khi chụp:
python -X utf8 -B huong-dan/cong-cu/dang-mo.py <thư mục tạm đã đưa cho may_mau.py>"""
import datetime as dt
import os
import sqlite3
import sys

# tài khoản: (nơi, màn đang mở); người không có ở đây thì chưa mở CRM
MO = {'mau-a': ('an-cung', 'khach'), 'mau-b': ('an-cung', 'don'), 'mau-tn': ('an-cung', 'dashboard'), 'mau-mk': ('msmile', 'ads-pos'), 'mau-md': ('an-cung', 'mkt-noi-dung'), 'mau-cs': ('msmile', 'don'), 'mau-gd': ('tt', 'tong-quan'), 'mau-it': ('tt', 'suc-khoe')}


def main():
    goc = os.path.join(sys.argv[1], 'du-lieu', 'trung-tam')
    c, u = (sqlite3.connect(os.path.join(goc, t), timeout=10) for t in ('crm.db', 'su-dung.db'))
    tk, nay = dict(c.execute('SELECT ten_dang_nhap,id FROM tai_khoan')), dt.datetime.now()
    s = lambda p: max(nay - dt.timedelta(minutes=p), nay.replace(hour=0, minute=0, second=0)).isoformat(timespec='seconds')  # noqa: E731
    for ten, (ma, man) in MO.items():
        if ten in tk:
            u.execute('DELETE FROM phien WHERE tk_id=? AND dau>=?', (tk[ten], s(9999)))
            i = u.execute("INSERT INTO phien(tk_id,dau,cuoi,ip,may,dt) VALUES(?,?,?,'','Chrome',0)", (tk[ten], s(95), s(0))).lastrowid
            u.execute('INSERT INTO mo(luc,tk_id,phien,ma,man,giay,viec) VALUES(?,?,?,?,?,60,1)', (s(1), tk[ten], i, ma, man))
    u.commit()


main()
