"""Kiểm cách xem Lõi và dự án: đếm đúng phần dùng chung, phần viết riêng, chỗ nối, và chỉ Chủ hệ thống xem được.
Chạy: python -X utf8 -B trung_tam/kiem/ct_loi_kiem.py"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402


def tep(vung, lop, dong):
    return dict(vung=vung, lop=lop, dong=dong)


def man(ma, vung, t):
    return dict(id=ma, ten=ma, vung=vung, tep=t)


D = dict(tep={'loi/web/js/don.js': tep('loi', 'man', 100), 'loi/crm/don.py': tep('loi', 'trong', 200), 'trung_tam/a.py': tep('tt', 'api', 50), 'du_an/x/r.py': tep('x', 'trong', 30), 'du_an/x/web/js/r.js': tep('x', 'man', 20), 'du_an/y/k.py': tep('y', 'trong', 5)},
         bang={'orders': 'loi/crm/don.py', 'rieng_x': 'du_an/x/r.py', 'mo_coi': 'khong-co.py'},
         day=[['du_an/x/r.py', 'loi/crm/don.py', 'goi', 1], ['du_an/x/r.py', 'orders', 'ghi', 1], ['du_an/x/web/js/r.js', 'du_an/x/r.py', 'goi', 1], ['trung_tam/a.py', 'loi/crm/don.py', 'goi', 1], ['loi/crm/don.py', 'du_an/y/k.py', 'goi', 1], ['du_an/x/r.py', 'du_an/y/k.py', 'goi', 1], ['du_an/x/r.py', 'khong-biet', 'goi', 1]],
         man=[man('don', 'loi', 'loi/web/js/don.js'), man('kho', 'loi', 'loi/web/js/kho.js'), man('dv-abm', 'loi', 'loi/web/js/dv-abm.js'), man('r', 'x', 'du_an/x/web/js/r.js'), man('nhan-su', 'tt', 'trung_tam/web/js/ns.js')], chung=[])

with May(0) as m:
    kt = m.kt
    os.environ['HP_DU_LIEU'] = m.tam
    sys.path.insert(0, GOC)
    from trung_tam import ct_loi as L
    r = L.dung(D, [['x', 'Dự án X', {'tat_man': ['kho']}], ['y', 'Dự án Y', {}], ['z', 'Dự án Z', {'loai': 'dich_vu'}], ['tt', 'Trung tâm', {}]])
    da = {x['ma']: x for x in r['du_an']}
    kt('lõi và Trung tâm đếm riêng', (r['loi']['tep'], r['loi']['dong'], r['loi']['man'], r['loi']['bang']) == (2, 300, 1, 1) and r['tt']['api'] == 1 and r['tt_noi'] == 1, r)
    kt('Trung tâm không bị tính là dự án', list(da) == ['x', 'y', 'z'])
    kt('dự án có mã riêng: đúng số chức năng, tệp, chỗ nối cả vào bảng của lõi', (da['x']['chung'], da['x']['rieng'], da['x']['tep'], da['x']['dong'], da['x']['bang'], da['x']['noi']) == (1, ['r'], 2, 50, 1, 2), da['x'])
    kt('thấy chỗ lõi trỏ ngược và chỗ nối thẳng sang dự án khác', da['y']['nguoc'] == 1 and da['x']['cheo'] == 1 and da['x']['nguoc'] == 0, da)
    kt('dự án không có mã riêng vẫn hiện, dùng đúng phần lõi dành cho loại đó', da['z']['tep'] == 0 and da['z']['chung'] == 1 and da['z']['loai'] == 'Dịch vụ' and da['z']['noi'] == 0, da['z'])
    q = m.nguoi('chu')
    kt('người khác không xem được', [m.nguoi(n).get('/tt/api/cau-truc/loi')[0] for n in ('gd', 'a')] == [403] * 2)
    for _ in range(80):
        ma, r = q.get('/tt/api/cau-truc/loi')
        if ma != 409:
            break
        q.get('/tt/api/cau-truc')
        time.sleep(1)
    kt('mã thật: lõi lớn nhất, chưa có dự án thì danh sách trống', ma == 200 and r['loi']['tep'] > 300 and r['tt']['tep'] > 200 and r['du_an'] == [], r)
    kt('phần tải khi mở tới', q.get('/tt/js/cau-truc-loi.js')[0] == 200)
