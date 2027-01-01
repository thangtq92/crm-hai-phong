"""Ghi dữ liệu một dự án ra tệp .xlsx rồi thoát. Trung tâm mở, đặt sẵn CRM_DU_AN, CRM_DB. Nhận, trả thế nào: crm/goi_ra.py"""
import json
import os
import sys

if __name__ == '__main__':
    if os.name != 'nt':
        os.nice(15)  # nhường máy cho người đang làm việc
    sys.stdout.reconfigure(encoding='utf-8')
    viec = json.loads(sys.stdin.buffer.read())
    from crm import goi_ra
    from crm.core import DB_PATH
    print(json.dumps({'bang': goi_ra.ghi(DB_PATH, viec['ra'], viec['nguoi'], viec['luc'])}))
