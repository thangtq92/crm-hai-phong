"""Danh sách nhân sự AI cho các dự án: gom tên, vai của bốn phòng thành loi/crm/nhan_su_ai.json, để dự án giao hạng mục cho họ (loi/crm/dv_ai.py).

Nguồn duy nhất vẫn là ten_ai.py và doi_*.py. Sửa vai xong thì chạy: python3 -X utf8 -B trung_tam/xuat_nhan_su_ai.py. ten_ai_kiem.py báo hỏng khi tệp kia cũ."""
import json
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if __name__ == '__main__':
    sys.path.insert(0, GOC)
from trung_tam import doi_lap_trinh, doi_marketing, doi_media, doi_quang_cao  # noqa: E402

TEP = os.path.join(GOC, 'loi', 'crm', 'nhan_su_ai.json')
PHONG = (('Công nghệ', doi_lap_trinh), ('Marketing', doi_marketing), ('Media', doi_media), ('Quảng cáo', doi_quang_cao))
TRUONG = ('truong', 'mkt-truong', 'media-truong', 'qc-truong')


def ban():
    return [dict(ma=v['ma'], nguoi=v['nguoi'], ten=v['ten'], phong=p, truong=v['ma'] in TRUONG, viec=v['viec'], nhan=v['nhan'], tra=v['tra'], khong=v['khong'], xong=v.get('xong', []))
            for p, m in PHONG for v in m.VAI]


def chu():
    return '[\n' + ',\n'.join(json.dumps(v, ensure_ascii=False) for v in ban()) + '\n]\n'


if __name__ == '__main__':
    with open(TEP, 'w', encoding='utf-8', newline='\n') as f:
        f.write(chu())
    print(f'{len(ban())} nhân sự AI vào {os.path.relpath(TEP, GOC)}')
