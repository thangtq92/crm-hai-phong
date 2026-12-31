"""Khai màn Kinh doanh, bốn quyền và hai vai trò mới cho Vinalift trong du_an.json trên máy chủ. Chạy lại nhiều lần vẫn đúng. Tham số: một thư mục dự án bất kỳ trong du_an.
len.sh luôn truyền du_an/msmile, nên ở đây lấy thư mục vinalift nằm cạnh thư mục được truyền vào.
Chỉ thêm vào: quyen, vai_tro, api, js, js_sau, css. Mục khác, kể cả phần quản trị đã sửa, giữ nguyên. Không gán vai trò mới cho ai.
Chạy CÙNG LÚC với gói mã (len.sh tự chạy khi máy chủ đang dừng, sau khi chép mã). Không chạy trước gói mã: mã cũ chưa có api_kinh_doanh.py."""
import json
import os
import sys

p = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'vinalift', 'du_an.json')
with open(p, encoding='utf-8-sig') as f:
    d = json.load(f)
truoc = json.dumps(d, ensure_ascii=False)
assert d['ma'] == 'vinalift', 'không phải dự án Vinalift'

JS = ['kd-chung.js', 'kinh-doanh.js', 'kd-co-hoi.js', 'kd-khach.js', 'kd-phan-tich.js']
QUYEN = [['kinh-doanh', 'Kinh doanh, khách 360', 'Bàn giao từ marketing, cơ hội, hồ sơ khách. Không quản lý thì chỉ thấy khách của mình'], ['kd_ql', 'Quản lý kinh doanh', 'Thấy và chia mọi khách, cơ hội, phiếu bàn giao'],
         ['kd_tien', 'Xem giá trị, báo giá', 'Tắt thì màn Kinh doanh không có số tiền nào'], ['kd_duyet', 'Duyệt báo giá', 'Không tự duyệt báo giá mình lập']]
VAI = {'kinh_doanh': {'ten': 'Nhân viên kinh doanh', 'mo_ta': 'Nhận khách từ marketing, theo cơ hội của mình', 'quyen': ['dashboard', 'kinh-doanh', 'kd_tien', 'ghi']},
       'truong_kd': {'ten': 'Trưởng phòng kinh doanh', 'mo_ta': 'Chia khách, duyệt báo giá, xem phân tích', 'quyen': ['dashboard', 'kinh-doanh', 'kd_ql', 'kd_tien', 'kd_duyet', 'ghi']}}

if not any(q[0] == 'kinh-doanh' for _, ds in d.get('quyen', []) for q in ds):
    d.setdefault('quyen', []).append(['Kinh doanh', QUYEN])
for k, v in VAI.items():
    d.setdefault('vai_tro', {}).setdefault(k, v)
for k, them in (('api', ['api_kinh_doanh']), ('js', JS), ('css', ['kinh-doanh.css'])):
    ds = d.setdefault(k, [])
    ds += [x for x in them if x not in ds]
d.setdefault('js_sau', {}).setdefault('kinh-doanh', JS)

doi = json.dumps(d, ensure_ascii=False) != truoc
if doi:
    with open(p + '.moi', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(p + '.moi', p)
print('đã khai màn Kinh doanh cho Vinalift' if doi else 'đã khai từ trước, không đổi gì')
