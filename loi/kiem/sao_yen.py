"""Vòng sao lưu tự động khi dữ liệu đứng yên: không chép lại từ dữ liệu gốc, vẫn đủ bản ngày, bản tuần; đổi một dòng là chép; bản giữ lại khôi phục được."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA = r"""import datetime as dt, glob, json, os, sqlite3, sys, time, types
sys.path.insert(0, sys.argv[1])
from crm import core, sao_luu as S
goc, chep, ngay, kq = S.tao, [], [dt.date(2026, 12, 24)], {}  # thứ Năm
S.tao = lambda: chep.append(1) or goc()
S.dt = types.SimpleNamespace(date=types.SimpleNamespace(today=lambda: ngay[0]), datetime=dt.datetime)
core.hom_nay = lambda: ngay[0].isoformat()
N = os.path.join(os.path.dirname(core.DB_PATH), 'sao-luu')
ten = lambda: sorted(os.path.basename(f) for f in glob.glob(N + '/*') if '.db' in f)


class Het(Exception):
    pass


def ngu(_):
    raise Het


S.time = types.SimpleNamespace(time=time.time, sleep=ngu)


def vong(lau=0):  # một lượt của vòng tự động. lau: bản hôm nay đã cũ chừng này giây
    truoc = len(chep)
    f = S.nen_tep.co_ban(os.path.join(N, f'crm-{ngay[0]}.db'))
    if f and lau:
        os.utime(f, (time.time() - lau,) * 2)
    try:
        S.vong_lap()
    except Het:
        return len(chep) - truoc


def cu():  # đẩy giờ ghi dữ liệu lùi lại như đã yên lâu
    for d in ('', '-wal'):
        if os.path.exists(core.DB_PATH + d):
            s = os.stat(core.DB_PATH + d).st_mtime
            os.utime(core.DB_PATH + d, (s - 60, s - 60))


def doi(n):
    c = sqlite3.connect(core.DB_PATH)
    c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('thu_sao',?)", (n,))
    c.commit()
    return c


def trong(f):
    with S.mo_ban(f) as g:
        c = sqlite3.connect(g)
        r = c.execute("SELECT value FROM settings WHERE key='thu_sao'").fetchone()
        c.close()
        return r and r[0]


giu = doi('mot')  # giữ kết nối mở nên còn tệp ghi nối, như máy chủ đang chạy
kq['vua_ghi'] = [vong(), vong(9000)]
cu(); kq['chep_lai'] = vong(9000)
f = os.path.join(N, 'crm-2026-12-24.db.xz')
kq['yen'] = [vong(9000), vong(9000), time.time() - os.path.getmtime(f) < 60]
ngay[0] = dt.date(2026, 12, 25); kq['ngay_moi'] = [vong(), ten()]
g = os.path.join(N, 'crm-2026-12-25.db.xz')
kq['tep_rieng'] = os.stat(f).st_ino != os.stat(g).st_ino
ngay[0] = dt.date(2026, 12, 28); kq['tuan_moi'] = [vong(), ten()]
h = os.path.join(N, 'crm-2026-12-28.db.xz')
kq['doc'] = [trong(h), S.doc_ban_sao(h)['tot']]
giu2 = doi('hai'); cu(); kq['doi_dong'] = [vong(9000), trong(h), trong(g)]
kq['lai_yen'] = vong(9000)
S.tao(); kq['bam_tay'] = len(chep)
cu(); vong(9000)
with open(h, 'r+b') as t:  # hỏng ngay trong ngày, cỡ và dữ liệu gốc như cũ
    t.seek(os.path.getsize(h) // 2); t.write(b'\0' * 64)
kq['hong_trong_ngay'] = [vong(9000), trong(h), S.doc_ban_sao(h)['tot']]
cu(); vong(9000)
S.loi_gan_nhat = 'lỗi lần trước'; vong(9000); kq['het_bao_loi'] = S.loi_gan_nhat
sot = os.path.join(N, 'crm-2026-12-20.db.9.tam')
open(sot, 'w').close(); os.utime(sot, (time.time() - 90000,) * 2)
with open(h, 'r+b') as t:
    t.seek(os.path.getsize(h) // 2); t.write(b'\0' * 64)
ngay[0] = dt.date(2026, 12, 29); kq['ban_hong'] = [vong(), trong(os.path.join(N, 'crm-2026-12-29.db.xz'))]
cu(); vong(9000); os.remove(os.path.join(N, 'crm-2026-12-29.db.xz')); kq['mat_ban'] = vong()
cu(); vong(9000)
with open(os.path.join(N, 'dau.json'), 'w') as t:
    t.write('{hỏng')
kq['dau_hong'] = vong(9000)
cu(); vong(9000)
for i in range(1, 100):
    ngay[0] = dt.date(2026, 12, 29) + dt.timedelta(days=i); vong()
kq['giu_du'] = [sum(t.startswith('crm-20') for t in ten()), sum(t.startswith('tuan-') for t in ten()), ten()[-1], len([t for t in os.listdir(N) if t.endswith('.tam')])]
kq['ngay_cuoi'] = f'crm-{ngay[0]}.db.xz'
print(json.dumps(kq))"""


def _dem(csdl):
    c = sqlite3.connect(csdl)
    r = {b: c.execute(f'SELECT COUNT(*) FROM "{b}"').fetchone()[0] for (b,) in c.execute("SELECT name FROM sqlite_schema WHERE type='table'").fetchall()}
    c.close()
    return r


def kiem(t):
    ok = t.ok
    if os.name == 'nt':
        return ok('Windows: không tin giờ tệp, vòng tự động luôn chép thật', True)
    with tempfile.TemporaryDirectory() as tam:
        goc = sqlite3.connect(t.db_path)
        dich = sqlite3.connect(os.path.join(tam, 'crm.db'))
        goc.backup(dich)
        dich.execute('PRAGMA journal_mode=WAL')
        dich.close()
        goc.close()
        p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': os.path.join(tam, 'crm.db')}, check=False)
        lay = ''
        if not p.returncode:  # khôi phục thật bằng công cụ khôi phục, từ bản đã qua 99 ngày giữ lại
            csdl = os.path.join(tam, 'crm.db')
            c = sqlite3.connect(csdl)
            c.execute("UPDATE settings SET value='ba' WHERE key='thu_sao'")
            c.commit()
            c.close()
            so = _dem(csdl)
            q = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(ROOT, 'khoi_phuc.py'), os.path.join(tam, 'sao-luu', json.loads(p.stdout)['ngay_cuoi'])], capture_output=True, text=True, encoding='utf-8',
                               env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': csdl, 'CRM_PORT': '1'}, check=False)
            c = sqlite3.connect(csdl)
            lay = [q.returncode, c.execute("SELECT value FROM settings WHERE key='thu_sao'").fetchone()[0], c.execute('PRAGMA integrity_check').fetchone()[0], _dem(csdl) == so]
            c.close()
    if p.returncode:
        return ok('chạy được phần sao lưu', False, p.stderr[-1500:])
    k = json.loads(p.stdout)
    ok('chưa có bản nào thì chép; vừa ghi trong 2 giây trước thì chưa tin là đứng yên, lần sau chép lại', k['vua_ghi'] == [1, 1] and k['chep_lai'] == 1, k)
    ok('dữ liệu đứng yên: không chép lại, giờ bản sao vẫn mới nên không báo sao lưu trễ', k['yen'] == [0, 0, True], k['yen'])
    ok('sang ngày mới: không chép từ dữ liệu gốc mà vẫn có bản ngày mới, là tệp riêng', k['ngay_moi'][0] == 0 and {'crm-2026-12-24.db.xz', 'crm-2026-12-25.db.xz', 'tuan-2026-52.db.xz'} == set(k['ngay_moi'][1]) and k['tep_rieng'], k['ngay_moi'])
    ok('sang tuần mới: có bản tuần mới', k['tuan_moi'][0] == 0 and 'tuan-2026-53.db.xz' in k['tuan_moi'][1], k['tuan_moi'])
    ok('bản giữ lại mở được, đúng dữ liệu', k['doc'] == ['mot', True], k['doc'])
    ok('đổi một dòng thì chép, bản ngày trước giữ số cũ', k['doi_dong'] == [1, 'hai', 'mot'] and k['lai_yen'] == 0, k)
    ok('bản hôm nay hỏng ngay trong ngày, cỡ tệp như cũ: lượt sau thấy và chép lại', k['hong_trong_ngay'] == [1, 'hai', True], k['hong_trong_ngay'])
    ok('lượt sau chạy tốt thì hết báo lỗi cũ; tệp tạm bỏ sót được dọn', k['het_bao_loi'] == '' and k['giu_du'][3] == 0, k)
    ok('sang ngày mà bản cũ bị hỏng thì chép lại từ dữ liệu gốc', k['ban_hong'] == [1, 'hai'], k['ban_hong'])
    ok('mất bản sao hoặc hỏng tệp dấu thì chép lại', k['mat_ban'] == 1 and k['dau_hong'] == 1, k)
    ok('đứng yên 99 ngày: vẫn đủ 14 bản ngày, 8 bản tuần, không sót tệp tạm', k['giu_du'][0] == 14 and k['giu_du'][1] == 8 and k['giu_du'][3] == 0, k['giu_du'])
    ok('khôi phục thật từ bản giữ qua 99 ngày: đúng số cũ, đủ mọi dòng ở mọi bảng', lay == [0, 'hai', 'ok', True], lay)
