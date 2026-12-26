"""Tên hàng ở POS Cake nối đúng dầu gội, xả, xịt. Chạy: python -X utf8 du_an/an-cung/kiem/kiem_ten_hang.py"""
import os
import sys
import tempfile

DAY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.update(CRM_DU_AN=DAY, CRM_DB=os.path.join(tempfile.mkdtemp(), 'k.db'))
sys.path.insert(0, os.path.join(DAY, '..', '..', 'loi'))
from crm import du_an  # noqa: E402

CAU = {
    'goi': ['Dầu gội', 'DẦU GỘI THẢO MỘC AN CUNG 300ml', 'Dầu gội bồ kết', 'Dầu gội Cung Đình Huế 500 ml'],
    'xa': ['Dầu xả', 'Dầu xả thảo mộc 300ml', 'Kem xả An Cung', 'Xả dưỡng tóc'],
    'xit': ['Xịt dưỡng', 'Xịt dưỡng tóc thảo mộc 150ml', 'Chai xịt An Cung'],
    '': ['Combo gội xả', 'Dầu gội + dầu xả', 'Bộ 3 gội xả xịt', 'Bộ ba dầu gội', 'Dầu gội mini', 'Dầu gội 50ml', 'Gói quà', 'Túi giấy', 'Dầu gội kèm xả', '2 chai dầu gội', 'Dầu gội x2',
         'Dầu gội tặng lược', 'Xà phòng', 'Liệu trình dầu gội', '', 'Lược gỗ'],
}
L, hong = du_an.luat(), 0
for dung, ds in CAU.items():
    for t in ds:
        kq = L.ma_tu_ngoai([], t)
        if kq != dung:
            hong += 1
            print(f'HỎNG {t!r}: ra {kq!r}, đúng là {dung!r}')
print(f'{sum(map(len, CAU.values()))} tên, {hong} hỏng')
sys.exit(bool(hong))
