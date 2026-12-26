"""Nạp dieu-khien.js vào khai báo Msmile trên máy chủ (gói mã không mang du_an.json). Chạy lại nhiều lần vẫn đúng.
len.sh gọi lúc dịch vụ đã dừng: python3 cau-hinh-<đợt>.py <thư mục du_an/msmile>"""
import json
import os
import sys

p = os.path.join(sys.argv[1], 'du_an.json')
with open(p, encoding='utf-8-sig') as f:
    d = json.load(f)
assert d['ma'] == 'msmile' and 'len-camp.js' in d['js'], 'khai báo khác dự kiến, chưa sửa gì'
if 'dieu-khien.js' in d['js']:
    print('đã có từ trước, không đổi gì')
else:
    d['js'].insert(d['js'].index('len-camp.js'), 'dieu-khien.js')
    with open(p + '.moi', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(p + '.moi', p)
    print('Msmile: đã nạp dieu-khien.js')
