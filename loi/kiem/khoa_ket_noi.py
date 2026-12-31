"""Khóa kết nối đặt từ Trung tâm (/noi-bo/khoa): thử trước khi lưu, khóa hỏng thì khóa cũ còn nguyên, không trả khóa, người ngoài không gọi được."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import subprocess
import sys
import time

from .hang import _chep, _may_chu, _thu_muc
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

    chi_chu(t, co)


def chi_chu(t, co):
    """Sau Trung tâm: quản lý dự án không phải Chủ thì không đặt, đổi, bỏ được khóa nào, kể cả tự khai cờ. Chủ đi qua được cửa này."""
    ok, db, khoa = t.ok, os.path.join(_thu_muc(t, 'tt-khoa'), 'crm.db'), secrets.token_bytes(32)
    _chep(t.db_path, db).close()
    qid, tep = t.ql.get('me')[1]['user']['id'], os.path.join(os.path.dirname(db), 'bi-mat.json')
    giu = {'pancake': 'p' * 20, 'claude': 'sk-ant-' + 'c' * 40, 'openai': 'g' * 20, 'gemini': 'm' * 20, 'facebook': 'f' * 50, 'chat:page-1': 'k' * 20}
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(giu, f)
    dang = lambda: json.load(open(tep, encoding='utf-8'))  # noqa: E731
    lenh = []
    c = '/api/chat/cai/'
    if 'pancake' in co:
        lenh += [('/api/nguon/pancake/khoa', {'khoa': 'z' * 20}), ('/api/nguon/pancake/xoa_khoa', {})]
    if 'claude' in co and 'gpt' not in co:
        lenh += [(c + 'page', {'id': 'page-1', 'khoa': 'z' * 40}), (c + 'tai_khoan', {'khoa': 'z' * 40, 'chon': ['page-1']}), (c + 'page_doi', {'id': 'page-1', 'bo': True}),
                 (c + 'ai', {'khoa': 'sk-ant-' + 'z' * 40}), (c + 'ai', {'bo_khoa': True})]
    if 'facebook' in co:
        lenh += [('/api/ads/pos_fb/khoa', {'khoa': 'z' * 50}), ('/api/ads/pos_fb/xoa_khoa', {})]
    if 'gpt' in co:
        lenh += [('/api/dv/tc/cong', {'ma': m, 'khoa': k}) for m in ('claude', 'gpt', 'gemini') for k in ('', 'z' * 50)] + [('/api/dv/tc/cong/phien', {'viec': v}) for v in ('tao', 'bo')]
    with _may_chu(t, db, t.du_an, CRM_KHOA=khoa.hex()) as port:
        def goi_(m, p, body=None, **them):
            nd = base64.urlsafe_b64encode(json.dumps(dict(n=qid, m=m, p=p, h=time.time() + 60, ip='127.0.0.1', **them)).encode()).decode().rstrip('=')
            return type(t.ql)(port).goi(m, p, body, dau={'X-HP-Danh-Tinh': nd + '.' + hmac.new(khoa, nd.encode(), hashlib.sha256).hexdigest()})
        kq = [goi_('POST', p, {**b, 'chu': True}, **k) for p, b in lenh for k in ({}, {'chu': 'true'}, {'chu': 1}, {'mk': True})]
        ok('quản lý không phải Chủ: mọi đường đổi, bỏ khóa đều bị chặn, khóa còn nguyên', all(r[0] == 403 for r in kq) and dang() == giu, [{k: v for k, v in dang().items() if giu.get(k) != v}, *giu.keys() - dang().keys()] + [(p, r[0]) for (p, _), r in zip([x for x in lenh for _ in range(4)], kq) if r[0] != 403])
        kq = [goi_('POST', p, {**b, 'mk': True, **m}, chu=True) for p, b in lenh for m in ({}, {'mat_khau': 'sai'})]
        ok('Chủ chưa gõ lại đúng mật khẩu: mọi đường đổi, bỏ khóa đều bị chặn, khóa còn nguyên', all(r[0] == 400 and 'Mật khẩu' in r[1].get('loi', '') for r in kq) and dang() == giu, [(x[0], r) for x, r in zip([x for x in lenh for _ in range(2)], kq) if r[0] != 400])
        ok('màn biết ai là Chủ', [goi_('GET', '/api/me', **k)[1]['user']['chu'] for k in ({}, {'chu': 1}, {'chu': True})] == [False, False, True])
        if 'pancake' in co:
            r = [goi_('POST', '/api/nguon/pancake/tat', {}, **k)[0] for k in ({}, {'chu': True})]  # từ 31/12/2026 bật tắt là quyền Chủ giữ, xem quyen_chu.py
            ok('quản lý không tắt được kết nối, Chủ tắt được, khóa còn nguyên', r == [403, 200] and dang() == giu, r)
            ok('Chủ bỏ được khóa', goi_('POST', '/api/nguon/pancake/xoa_khoa', {}, chu=True, mk=True)[0] == 200 and 'pancake' not in dang())
        if 'gpt' in co:
            r = goi_('POST', '/api/dv/tc/cong', {'ma': 'gpt', 'khoa': ''}, chu=True, mk=True)
            ok('Chủ bỏ được khóa cổng AI', r[0] == 200 and 'openai' not in dang(), r)


kiem.dich_vu = True
