"""Quyền từng người cho Trung tâm (/noi-bo/quyen): khớp quyền thật, đổi vai trò là đổi theo, không kể người đã khóa, không có tên hay tài khoản."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA = r"""import sys, json; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, noi_bo, quyen
du_an.nap_api()
db = core.db()
def goi():
    db.commit()
    with core.doc() as d: return noi_bo.DUONG['GET', '/noi-bo/quyen'](d, {}, {})
nv = quyen.VAI_MOI
for i, (r, a) in enumerate((('quanly', 1), (nv, 1), (nv, 0)), 901):
    db.execute('INSERT INTO users(id,name,username,role,active) VALUES(?,?,?,?,?)', (i, 'Tên Kín', f'tk-kin-{i}', r, a))
kq = {'dau': goi(), 'that': {v: sorted(quyen.cua(db, v)) for v in ('quanly', nv)}, 'nv': nv, 'dv': du_an.DV, 'tat': du_an.D['tat_man']}
db.execute('UPDATE vai_tro SET quyen=? WHERE id=?', (json.dumps(['dashboard']), nv))
kq['sau'] = goi()
print(json.dumps(kq, ensure_ascii=False))
"""


def kiem(t):
    tam = tempfile.mkdtemp(prefix='quyen-nb-')
    try:
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'CRM_DB': os.path.join(tam, 'crm.db')})
        t.ok('đọc được quyền cho Trung tâm', r.returncode == 0, r.stderr[-600:])
        if r.returncode:
            return
        k = json.loads(r.stdout)
        d, nv = k['dau'], k['nv']
        t.ok('quyền trả về khớp quyền thật của từng vai trò', {v: d['quyen'][v] for v in k['that']} == k['that'] and d['vai']['901'] == 'quanly' and d['vai']['902'] == nv, d['vai'])
        t.ok('đúng loại dự án, màn đã tắt', d['loai'] == ('dv' if k['dv'] else 'bl') and d['tat'] == k['tat'], d['loai'])
        t.ok('người đã khóa không có mặt; không có tên, tài khoản', '903' not in d['vai'] and set(d) == {'loai', 'tat', 'vai', 'quyen'} and 'kin' not in r.stdout.lower(), sorted(d))
        t.ok('bớt quyền của vai trò thì lần hỏi sau đổi ngay', k['sau']['quyen'][nv] == ['dashboard'], k['sau']['quyen'][nv])
    finally:
        shutil.rmtree(tam, ignore_errors=True)


kiem.dich_vu = True
