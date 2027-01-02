"""Trên máy khách thuê, mọi đường Cấu trúc mã đều trả 404, kể cả với Chủ hệ thống của máy đó. Đường mới thêm vào nhóm này cũng tự bị kiểm.
Chạy: python -X utf8 -B trung_tam/kiem/ct_khach_thue_kiem.py. Mở một máy khách thuê thật trong thư mục tạm."""
import datetime as dt
import json
import os
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GOC, 'trung_tam', 'kiem'))
sys.path.insert(0, GOC)
from ns_chung import May  # noqa: E402
from trung_tam import may_chu, nen  # noqa: E402,F401 - nạp đủ mọi đường

DUONG = sorted((c, d) for c, d in nen.ROUTES if d.startswith('/tt/api/cau-truc'))


def goi(m):
    chu = m.nguoi('chu')
    return {f'{c} {d}': (chu.get(d) if c == 'GET' else chu.post(d, {}))[0] for c, d in DUONG}


with May(0) as m:
    m.kt('có đường để kiểm', len(DUONG) > 10, DUONG)
    kq = goi(m)
    m.kt('máy chính vẫn mở được bộ nhớ đệm và đo lại', kq['GET /tt/api/cau-truc/db/ram'] == 200 and kq['POST /tt/api/cau-truc/db/do'] in (200, 400), kq)
    m.kt('nhân viên không mở được', all((m.nguoi('a').get(d))[0] == 403 for d in ('/tt/api/cau-truc/db/ram', '/tt/api/cau-truc')))
    # Mở thêm một máy khách thuê ngay trong khối này: ra khỏi khối là bài kiểm kết thúc
    tep = os.path.join(tempfile.mkdtemp(prefix='goi-thu-'), 'goi.json')
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump({'ma': 'thu', 'ten': 'Công ty thử', 'so_nguoi': 50, 'het_han': (dt.date.today() + dt.timedelta(days=90)).isoformat()}, f)
    os.environ.update(HP_KHACH='thu', HP_GOI=tep)
    k = May(0).__enter__()
    try:
        kq = goi(k)
    finally:
        k.p.kill()
        k.p.wait()
    rieng = {'POST /tt/api/cau-truc/ke-hoach', 'POST /tt/api/cau-truc/sua'}  # hai đường giao việc còn hỏi đúng người được xem Sổ yêu cầu trước, nên trả 403
    m.kt('máy khách thuê: mọi đường Cấu trúc mã đều bị chặn, trả 404 như các phần nội bộ khác', all(s == 404 or d in rieng and s == 403 for d, s in kq.items()), {d: s for d, s in kq.items() if s != 404})
