"""Khách thuê phần mềm: bốn công ty bịa, tên miền ví dụ."""
import datetime as dt
import json
import os
import sqlite3

DS = (('hoasen', 'Trà Hoa Sen', 'thang', 5, 3, 'chay', dict(nguoi=4, kich_hoat=True, byte=48e6)), ('gomviet', 'Gốm Việt', 'nam', 10, 210, 'chay', dict(nguoi=8, kich_hoat=True, byte=320e6)),
      ('banhngot', 'Bánh ngọt Hoa Mai', 'dung_thu', 3, 14, 'chay', dict(nguoi=0, kich_hoat=False, byte=1.2e6)), ('noithat', 'Nội thất An Phát', 'thang', 8, 25, 'khoa', dict(nguoi=6, kich_hoat=True, byte=96e6)))


def gieo(du_lieu):
    kq = os.path.join(os.path.dirname(os.path.abspath(du_lieu)), 'khach', 'ket-qua')
    os.makedirs(kq, exist_ok=True)
    nay, luc = dt.date.today(), dt.datetime.now().isoformat(timespec='seconds')
    ghi = lambda t, o: json.dump(o, open(os.path.join(kq, t + '.json'), 'w', encoding='utf-8'))
    ghi('_may', dict(ip='203.0.113.5', duoi=['tencongty.vn'], ram_trong=1480, nhan_them=7, dia_trong=38e9, luc=luc))
    c = sqlite3.connect(os.path.join(du_lieu, 'trung-tam', 'crm.db'))
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
    from trung_tam import khach_thue
    c.execute(khach_thue.SCHEMA)
    for ma, ten, goi, so, con, tt, o in DS:
        c.execute('INSERT INTO khach_thue(ma,ten,mien,goi,so_nguoi,het_han,lien_he,yc,yc_viec,yc_luc,tao) VALUES(?,?,?,?,?,?,?,?,?,?,?)', (ma, ten, ma + '.tencongty.vn', goi, so, (nay + dt.timedelta(days=con)).isoformat(), 'Người liên hệ mẫu', 'y', 'tao', luc, luc))
        ghi(ma, dict(yc='y', trang_thai=tt, luc=luc, sao_luc=luc, **o))
    c.commit()
    c.close()
