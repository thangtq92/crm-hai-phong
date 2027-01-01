"""Ca golden TC-11: ROAS tính theo tiền đơn giữ được, không theo tiền đơn vừa tạo. Ca TC-15 cần Facebook giả nên nằm ở kiem_fb_lenh.py; các ca khác ở loi/kiem/golden.py.
Dữ liệu bịa trong thư mục tạm. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_golden.py"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiem_msmile import chay_ma, ok, so  # noqa: E402

# Chi 5 triệu, đơn tạo 20 triệu, chỉ 8 triệu giữ được: 10 đơn gửi đi thì 6 đơn hoàn
MA = """import json
from crm import core, du_an
du_an.nap_api()
from da import ads
db = core.db()
qua = core.cong_ngay(core.hom_nay(), -1)
db.execute("INSERT INTO ads_ngay(ngay,tk,camp,ma,page,chi) VALUES(?,'TK 1','1-MSmile-BD101','BD101','Page 1',5000000)", (qua,))
for i in range(10):
    db.execute("INSERT INTO ds_dong(dong_so,ngay,ma,so_luong,doanh_thu,camp,tk,page,chot) VALUES(1,?,'BD101',1,2000000,'1-MSmile-BD101','TK 1','Page 1',1)", (qua,))
    db.execute("INSERT INTO van_don(ma_vd,ngay,ma,cod,thuc_thu,tinh_hoan,page,tk) VALUES(?,?,'BD101',2000000,?,1,'Page 1','TK 1')", (f'V{i}', qua, 2000000 if i < 4 else 0))
db.commit()
r = next(d for d in ads.cham(db, 'ma') if d['ma'] == 'BD101')
print(json.dumps({k: r[k] for k in ('hoan', 'roas_sau_hoan')} | {'roas': r['dt_ky'] / r['chi_ky']}))
"""

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
    r = chay_ma(os.path.join(tam, 'golden.db'), MA)
    d = json.loads(r.stdout.strip().split('\n')[-1]) if not r.returncode else {}
    ok('TC-11: chạy được', d, r.stderr[-1200:])
    ok('TC-11: đơn tạo 20 triệu trên 5 triệu chi là 4,0; trừ đơn hoàn còn 1,6', d and abs(d['roas'] - 4) < 1e-6 and d['hoan'] == 60 and abs(d['roas_sau_hoan'] - 1.6) < 1e-6, d)
print(f'kiem_golden.py: {so[0]}/{sum(so)} đạt')
sys.exit(bool(so[1]))
