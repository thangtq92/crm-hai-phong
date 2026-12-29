"""Dữ liệu bịa cho bài Báo cáo sáng: ba việc cần quyết, câu chữ giống hệt câu máy soạn (trung_tam/bao_sang_chon.py). Có dòng sẵn thì máy không soạn đè."""
import datetime
import json
import os
import sqlite3

SO, DON = [['xem_het']], [['xem_het'], ['bc_doanh_so', 'bc_hieu_qua', 'bc_san_pham']]
VIEC = (('msmile', 'Dự án mẫu 2', 'ads', 'Quảng cáo 7 ngày qua chưa đủ hòa vốn', 6800000, 'chi quá mức hòa vốn', '/admin#tong-quan?ky=7', 'Xem quảng cáo', SO, 'mới có số của 5 trên 7 ngày'),
        ('msmile', 'Dự án mẫu 2', 'treo:giao', 'Có đơn gửi đã lâu mà chưa có kết quả', 4070000, 'đang nằm chờ', '/msmile/#don?status=van_chuyen', 'Xem đơn', DON, ''),
        ('an-cung', 'Dự án mẫu', 'doanh_so', 'Doanh số 7 ngày qua thấp hơn hẳn kỳ trước', 3200000, 'thấp hơn kỳ trước', '/admin#tong-quan?ky=7', 'Xem doanh số', SO, ''))
COT = ('da', 'ten_da', 'loai', 'cau', 'tien', 'chu', 'duong', 'nut', 'can', 'chua_chot')


def gieo(du_lieu):
    c = sqlite3.connect(os.path.join(du_lieu, 'trung-tam', 'crm.db'))
    nay, viec = datetime.date.today().isoformat(), json.dumps([dict(zip(COT, v)) for v in VIEC], ensure_ascii=False)
    for (i,) in c.execute("SELECT id FROM tai_khoan WHERE ten_dang_nhap IN('quantri','mau-gd')").fetchall():
        c.execute('INSERT OR REPLACE INTO bao_sang(ngay,tai_khoan_id,viec,luc) VALUES(?,?,?,?)', (nay, i, viec, nay + 'T07:31:00'))
    c.commit()
    c.close()
