"""Vòng chạy nền: gộp mốc chăm dồn khi không ai mở màn, lượt hỏng không làm vòng dừng, 6 giờ một lần bảo dưỡng."""
import json
import os
import subprocess
import sys

MA = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
from crm import bao_duong as v, core
import logging
logging.disable(logging.CRITICAL)
kq = {}
cho = lambda: core.db().execute("SELECT COUNT(*) FROM tasks WHERE customer_id=? AND kind='cskh' AND status='cho'", (int(sys.argv[2]),)).fetchone()[0]
kq['truoc'] = cho()
v.gop_moc()
kq['sau'] = cho()
v.gop_moc()
kq['lan_hai'] = cho()
kq['khong_giu_giao_dich'] = not core.db().in_transaction

# vòng lặp: gộp mốc hỏng bằng lỗi không phải của SQLite, bảo dưỡng vẫn chạy đủ và vòng vẫn đi tiếp
class Het(BaseException): pass
dem = {'ngu': 0, 'gop': 0, 'bd': 0}
def hong(): dem['gop'] += 1; raise KeyError('thử')
def bd(): dem['bd'] += 1; raise RuntimeError('thử')
def ngu(s):
    dem['ngu'] += 1
    kq['giay'] = s
    if dem['ngu'] > 13: raise Het
v.gop_moc, core.bao_duong = hong, bd
try: v.vong_lap(ngu)
except Het: pass
kq['dem'] = dem
# lượt ghi hỏng giữa chừng thì bỏ hết phần đã ghi
import importlib
v = importlib.reload(v)
def nua(db): db.execute("UPDATE tasks SET result='dở' WHERE customer_id=?", (int(sys.argv[2]),)); raise ValueError('thử')
v.rules.quet = nua
v.luot(0)
kq['khong_ghi_do'] = core.db().execute("SELECT COUNT(*) FROM tasks WHERE result='dở'").fetchone()[0] == 0 and not core.db().in_transaction
v.du_an.D['loai'] = 'dich_vu'
goi = []
v.rules.quet = goi.append
v.gop_moc()
kq['dich_vu_bo_qua'] = goi == []
print(json.dumps(kq))
'''


def kiem(t):
    ok = t.ok
    c = t.khach()
    don = t.giao(t.don(c)[1]['id'])[0]
    ok('dựng được khách đã nhận hàng', don == 200)
    t.sql("UPDATE tasks SET due=date('now','localtime','-'||(200-milestone)||' day') WHERE customer_id=? AND kind='cskh' AND status='cho'", c)
    n = t.sql("SELECT COUNT(*) FROM tasks WHERE customer_id=? AND kind='cskh' AND status='cho'", c)[0][0]
    p = subprocess.run([sys.executable, '-c', MA, os.path.dirname(os.path.dirname(os.path.abspath(__file__))), str(c)], capture_output=True, text=True, encoding='utf-8', timeout=120,
                       env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path, 'PYTHONUTF8': '1'})
    ok('chạy được phần việc nền', p.returncode == 0, p.stderr[-800:])
    kq = json.loads(p.stdout or '{}')
    ok('mốc dồn còn một mốc mà không cần ai mở màn', n > 1 and kq.get('truoc') == n and kq.get('sau') == 1, (n, kq))
    ok('chạy lại không đổi gì, không giữ khóa', kq.get('lan_hai') == 1 and kq.get('khong_giu_giao_dich'), kq)
    ok('hỏng lỗi gì thì vòng vẫn đi tiếp: 13 lượt gộp, 2 lượt bảo dưỡng', kq.get('dem') == {'ngu': 14, 'gop': 13, 'bd': 2} and kq.get('giay') == 3600, kq)
    ok('hỏng giữa chừng thì không để lại phần ghi dở', kq.get('khong_ghi_do'), kq)
    ok('dự án dịch vụ không gộp mốc chăm khách', kq.get('dich_vu_bo_qua'), kq)
