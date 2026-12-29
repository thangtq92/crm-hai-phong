"""Khóa kết nối đặt từ Trung tâm (/noi-bo/khoa): thử trước khi lưu, khóa hỏng thì khóa cũ còn nguyên, không trả khóa, người ngoài không gọi được."""
import json
import os
import subprocess
import sys

from .pancake import KHOA, Gia as Pos
from .tc_gia import KHOA as KHOA_TC, Gia as Ai

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA = """import sys, json; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, noi_bo
du_an.nap_api()
if not du_an.DV: import crm.api_don  # như server.py: phần đơn hàng nạp trước
if du_an.D['ket_noi']: import crm.api_nguon
from crm.nguon import lay_khoa, luu_khoa
ra = []
for m, b in json.loads(sys.stdin.read()):
    try:
        if m == 'O': ra.append(lay_khoa(b)); continue
        if m == 'CU': luu_khoa(*b); ra.append(''); continue
        if m == 'GET':
            with core.doc() as db: ra.append(noi_bo.DUONG[m, '/noi-bo/khoa'](db, {}, {})); continue
        with core.LOCK:
            db = core.db(); ra.append(noi_bo.DUONG[m, '/noi-bo/khoa'](db, b, {})); db.commit()
    except core.Loi as e: ra.append({'loi': e.msg})
print(json.dumps(ra))"""


def goi(t, env, *ds):
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT], input=json.dumps(ds), capture_output=True, text=True, encoding='utf-8', timeout=60,
                       env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path, **env})
    if p.returncode:
        raise RuntimeError(p.stderr[-1500:])
    return json.loads(p.stdout)


def kiem(t):
    ok, ai, pos = t.ok, Ai(), Pos()
    env = dict(PANCAKE_GOC=pos.goc, CLAUDE_GOC=ai.goc, OPENAI_GOC=ai.goc, GEMINI_GOC=ai.goc)
    ok('không vào được bằng đường thường', [t.ql.goi(m, '/noi-bo/khoa', *b)[0] in (403, 404) for m, b in (('GET', ()), ('POST', ({'ma': 'claude', 'viec': 'bo'},)))] == [True] * 2)
    co = [d['ma'] for d in goi(t, env, ['GET', 0])[0]['ds']]
    ok('chỉ hiện kết nối dự án có dùng', set(co) <= {'pancake', 'claude', 'gpt', 'gemini', 'facebook'} and ('pancake' in co) == bool(t.kb.get('ket_noi', {}).get('pancake')) and ('gpt' in co) == ('gemini' in co), co)
    khong = next((m for m in ('gpt', 'pancake') if m not in co), 'la')
    r = goi(t, env, ['POST', {'ma': khong, 'viec': 'luu', 'khoa': 'x' * 40}], ['POST', {'ma': 'la', 'viec': 'thu'}], ['POST', {}])
    ok('kết nối dự án không dùng, tên lạ thì từ chối', all('loi' in d for d in r), r)
    dung = {'pancake': (KHOA, 'pancake'), 'claude': (KHOA_TC['claude'], 'claude'), 'gpt': (KHOA_TC['gpt'], 'openai'), 'gemini': (KHOA_TC['gemini'], 'gemini')}
    sai = {'pancake': 'khoa-cua-hang-khac-0123456789', 'claude': 'sk-ant-' + 'z' * 40, 'gpt': 'sk-' + 'z' * 40, 'gemini': 'AIza' + 'z' * 35}
    for ma in [m for m in co if m in dung]:
        k, o = dung[ma]
        r = goi(t, env, ['POST', {'ma': ma, 'viec': 'thu'}], ['CU', [o, k]], ['POST', {'ma': ma, 'viec': 'luu', 'khoa': sai[ma]}], ['POST', {'ma': ma, 'viec': 'luu', 'khoa': 'mat khau tu dien'}],
                ['POST', {'ma': ma, 'viec': 'luu', 'khoa': None}], ['POST', {'ma': ma, 'viec': 'la', 'khoa': k}], ['O', o], ['POST', {'ma': ma, 'viec': 'thu'}])
        ok(f'{ma}: chưa có khóa thì báo rõ', 'Chưa có khóa' in r[0].get('loi', ''), r[0])
        ok(f'{ma}: khóa bên kia không nhận, sai dạng, trống, lệnh lạ đều bị từ chối, khóa đang dùng còn nguyên', all('loi' in d for d in r[2:6]) and r[6] == k, r[2:6])
        ok(f'{ma}: thử khóa đang dùng', r[7].get('chu') and k not in str(r[7]), r[7])
        r = goi(t, env, ['CU', [o, '']], ['POST', {'ma': ma, 'viec': 'luu', 'khoa': f'  {k} '}], ['O', o], ['GET', 0], ['POST', {'ma': ma, 'viec': 'bo'}], ['O', o])
        ok(f'{ma}: lưu được, chỉ trả 4 chữ cuối', r[1].get('chu') and r[2] == k and k not in json.dumps(r[3]) and next(d for d in r[3]['ds'] if d['ma'] == ma) == {'ma': ma, 'co': True, 'duoi': k[-4:]}, (r[1], r[3]))
        ok(f'{ma}: bỏ khóa', r[4].get('chu') and r[5] == '', r[4])
        nk = t.sql("SELECT chi_tiet FROM nhat_ky WHERE viec='Kết nối và khóa'")
        ok(f'{ma}: có nhật ký, không ghi khóa', any(f'Đổi khóa {ma}' in n[0] for n in nk) and any(f'Bỏ khóa {ma}' in n[0] for n in nk) and k[:20] not in str(nk), nk)
    if 'pancake' in co:
        t.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('nguon_pancake',?)", json.dumps({'shop': 'cua-hang-khong-co', 'bat': True}))
        r = goi(t, env, ['CU', ['pancake', 'khoa-dang-chay-0123456789']], ['POST', {'ma': 'pancake', 'viec': 'luu', 'khoa': KHOA}], ['O', 'pancake'], ['POST', {'ma': 'pancake', 'viec': 'bo'}])
        ok('POS: khóa của cửa hàng khác thì không đè khóa đang chạy', 'cửa hàng đang nối' in r[1].get('loi', '') and r[2] == 'khoa-dang-chay-0123456789', r)
        ok('POS: bỏ khóa thì tắt kết nối', json.loads(t.sql("SELECT value FROM settings WHERE key='nguon_pancake'")[0][0])['bat'] is False)


kiem.dich_vu = True
