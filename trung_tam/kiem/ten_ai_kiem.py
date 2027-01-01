"""Kiểm tên người của nhân sự AI: đủ, không trùng, và hiện đúng ở tài khoản, danh bạ chat, các phòng.
Chạy: python3 -X utf8 -B trung_tam/kiem/ten_ai_kiem.py"""
import os
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import doi_lap_trinh as DOI, nv_ai as NV, nv_ai_ca as CA, ten_ai as TA, xuat_nhan_su_ai as XU  # noqa: E402
from trung_tam.trao_doi import bo_dau  # noqa: E402

with May(8793) as m:
    kt = m.kt
    ten = list(TA.HO_TEN.values())
    kt('mỗi vai của bốn đội có đúng một tên, không thừa', set(TA.HO_TEN) == set(NV.VAI) and len(ten) == 54, set(TA.HO_TEN) ^ set(NV.VAI))
    kt('họ tên đủ ba chữ, tên gọi không trùng kể cả khi bỏ dấu', all(len(t.split()) == 3 for t in ten) and len({bo_dau(t.split()[-1]) for t in ten}) == 54)
    kt('người đứng đầu đội AI ghi Leader, không vai nào còn chữ Trưởng', sum(v.startswith('Leader ') for v in NV.VAI.values()) == 4 and 'trưởng' not in str([CA.VAI, DOI.VAI]).lower().replace('tăng trưởng', ''))
    with open(XU.TEP, encoding='utf-8') as f:
        kt('danh sách giao việc trong dự án khớp tên, vai đang dùng; lệch thì chạy trung_tam/xuat_nhan_su_ai.py', f.read() == XU.chu() and len(XU.ban()) == 54)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    tk = lambda: {r[0]: r[1] for r in c.execute("SELECT ai,ten FROM tai_khoan WHERE ai<>''")}  # noqa: E731
    kt('tài khoản nhân sự AI mang tên người', tk() == TA.HO_TEN)
    ng = {i['ai']: i for i in m.nguoi('a').get('/tt/api/tc/phong')[1]['nguoi'] if i.get('ai')}
    kt('danh bạ chat có tên và vai', len(ng) == 54 and all(i['ten'] == TA.HO_TEN[k] and i['chuc'] == NV.VAI[k] for k, i in ng.items()))
    js = open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'trao-doi-soan.js'), encoding='utf-8').read()
    kt('gõ @ trong nhóm tìm được nhân sự AI theo tên và vai', '|| V.laAi(i)' in js and "V.ng(i).chuc || ''" in js)
    c.execute("UPDATE tai_khoan SET ten='Phan Trung Kien' WHERE id=2")
    c.execute("UPDATE tai_khoan SET ten='Kiểm thử' WHERE ai='bao-mat'")
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f'import sys; sys.path.insert(0,{GOC!r})\nfrom trung_tam import nen, nv_ai\nwith nen.ghi() as d: nv_ai.them_tk(d)'],
                       env={**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an')}, capture_output=True, text=True, encoding='utf-8')
    t = tk()
    kt('tên cũ tự đổi sang tên mới; trùng họ tên nhân viên thật thì ghi thêm vai', r.returncode == 0 and t['bao-mat'] == TA.HO_TEN['bao-mat'] and t['kiem-thu'] == 'Phan Trung Kiên (Kiểm thử)' and len(t) == 54, r.stderr[-400:])
    c.close()
