"""Khôi phục dữ liệu từ bản sao lưu. Chạy: KHOI-PHUC.bat, hoặc python khoi_phuc.py [tệp bản sao]"""
import os
import socket
import sqlite3
import sys
import time

from crm import sao_luu
from crm.core import DB_PATH


def main():
    with socket.socket() as s:
        s.settimeout(1)
        if s.connect_ex(('127.0.0.1', int(os.environ.get('CRM_PORT') or 8686))) == 0:
            return 'CRM đang mở. Đóng cửa sổ CRM trước rồi làm lại'
    if len(sys.argv) > 1:
        nguon = sys.argv[1]
        if not os.path.isfile(nguon) or not sao_luu.doc_ban_sao(nguon)['tot']:
            return 'Không đọc được bản sao này. Chọn bản khác'
    else:
        ds = [(f, sao_luu.doc_ban_sao(f)) for f in sao_luu.danh_sach()]
        ds = [(f, t) for f, t in ds if t['tot']]
        if not ds:
            return 'Chưa có bản sao lưu nào dùng được'
        print('Các bản sao lưu, mới nhất trước:\n')
        for i, (f, t) in enumerate(ds, 1):
            luc = time.strftime('%H:%M %d/%m/%Y', time.localtime(os.path.getmtime(f)))
            print(f"  {i}. {luc}   {t['khach']} khách, {t['don']} đơn   ({os.path.basename(f)})")
        chon = input('\nGõ số thứ tự rồi Enter (bỏ trống để thôi): ').strip()
        if not chon.isdecimal() or not 1 <= int(chon) <= len(ds):
            return 'Không khôi phục gì. Dữ liệu giữ nguyên'
        nguon = ds[int(chon) - 1][0]
    moi = DB_PATH + '.moi'
    with sao_luu.mo_ban(nguon) as goc:
        a, b = sqlite3.connect(goc), sqlite3.connect(moi)
        a.backup(b)
        b.close()
        a.close()
    cat = time.strftime('.truoc-khoi-phuc-%Y%m%d-%H%M%S')
    for duoi in ('-wal', '-shm', ''):
        if os.path.exists(DB_PATH + duoi):
            os.replace(DB_PATH + duoi, DB_PATH + cat + duoi)
    os.replace(moi, DB_PATH)
    print('\nĐã khôi phục. Mở lại CRM bằng MO-CRM.bat.\nDữ liệu trước đó vẫn giữ ở:', DB_PATH + cat)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
