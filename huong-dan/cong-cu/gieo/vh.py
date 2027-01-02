"""Dữ liệu cho ảnh bài Vận hành: thêm một tài khoản được giao việc cho đội (so_yeu_cau.NGUOI_XEM), chép từ tài khoản quản trị mẫu. Số trên màn lấy từ Sổ yêu cầu của kho mã, không bịa thêm."""
import os
import sqlite3


def gieo(du_lieu):
    c = sqlite3.connect(os.path.join(du_lieu, 'trung-tam', 'crm.db'))
    cot = [r[1] for r in c.execute('PRAGMA table_info(tai_khoan)') if r[1] not in ('id', 'ten_dang_nhap')]
    if not c.execute("SELECT 1 FROM tai_khoan WHERE ten_dang_nhap='quyetthang'").fetchone():
        c.execute(f"INSERT INTO tai_khoan(ten_dang_nhap,{','.join(cot)}) SELECT 'quyetthang',{','.join(cot)} FROM tai_khoan WHERE ten_dang_nhap='quantri'")
    c.commit()
    c.close()
