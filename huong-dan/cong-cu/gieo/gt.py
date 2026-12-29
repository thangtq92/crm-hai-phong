"""Đối tác giới thiệu khách thuê: hai đối tác, ba khách, năm khoản, đều bịa. Tiền tính bằng đúng hàm của phần mềm."""
import datetime as dt
import os
import sqlite3
import sys


def gieo(du_lieu):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
    from trung_tam import gioi_thieu as G, gt_tien as T
    ng, luc = (lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()), dt.datetime.now().isoformat(timespec='seconds')
    c = sqlite3.connect(os.path.join(du_lieu, 'trung-tam', 'crm.db'))
    c.executescript(G.SCHEMA)
    c.executemany('INSERT INTO gt_dt(id,ten,so_hd,ngay_ky,tt_hd,boi,tao) VALUES(?,?,?,?,?,1,?)', [(1, 'Đối tác mẫu 1', 'CTV-01', ng(-420), 'hieu_luc', luc), (2, 'Đối tác mẫu 2', '', '', 'chua', luc)])
    c.executemany('INSERT INTO gt_khach(id,dt_id,ten,khoa,ngay,boi,tao) VALUES(?,?,?,?,?,1,?)', [(1, 1, 'Trà Hoa Sen', 'tra hoa sen', ng(-400), luc), (2, 1, 'Gốm Việt', 'gom viet', ng(-90), luc), (3, 2, 'Nội thất An Phát', 'noi that an phat', ng(-20), luc)])
    for i, (khach, doi_tac, loai, n, tien, tt, tra) in enumerate(((1, 1, 'moi', -395, 12_000_000, 'tra', ng(-380)), (1, 1, 'gia_han', -30, 12_000_000, 'duyet', ''), (2, 1, 'moi', -28, 24_500_000, 'duyet', ''), (3, 2, 'moi', -15, 18_000_000, 'cho', ''), (2, 1, 'gia_han', -1, 6_000_000, 'cho', '')), 1):
        t = T.tinh(tien, G.MAC[loai], G.MAC['thue'])
        c.execute('INSERT INTO gt_khoan(id,khach_id,dt_id,loai,ngay,truoc_vat,vat,ty_le,ty_thue,hoa_hong,thue,thuc_nhan,so_ct,tt,tra_ngay,ma_gui,boi,tao) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?)',
                  (i, khach, doi_tac, loai, ng(n), tien, tien // 10, G.MAC[loai], G.MAC['thue'], t['hoa_hong'], t['thue'], t['thuc_nhan'], f'PT-{i:02}', tt, tra, f'mau-{i}', luc))
    c.commit()
    c.close()
