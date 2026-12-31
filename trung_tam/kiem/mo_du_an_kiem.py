"""Mở từng dự án thật trong kho bằng đúng du_an.json của nó, tắt rồi mở lại trên dữ liệu vừa có. Dự án nào không mở được là hỏng.
Ngày 31/12/2026 Vinalift dừng trên máy chủ vì mã cần hai vai trò chưa khai, mà không bài kiểm nào mở thẳng dự án đó.
Riêng Vinalift: khai màn Kinh doanh SAU khi đã chạy thì hai vai trò mới phải có.
Chạy: python3 -X utf8 -B trung_tam/kiem/mo_du_an_kiem.py"""
import concurrent.futures as cf
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
hong = []


def kt(ten, dk, them=''):
    print(('  đạt   ' if dk else '  SAI   ') + ten, '' if dk else them)
    hong.append(not dk)


def mo(thu_muc, db):
    """'' là mở được, còn lại là lời máy chủ lúc tắt."""
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        cong = s.getsockname()[1]
    ra = db + '.txt'
    with open(ra, 'w', encoding='utf-8') as f:
        may = subprocess.Popen([sys.executable, '-B', os.path.join(GOC, 'loi', 'server.py')], stdout=f, stderr=subprocess.STDOUT,
                               env={**os.environ, 'CRM_DU_AN': thu_muc, 'CRM_DB': db, 'CRM_PORT': str(cong), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1'})
    try:
        het = time.time() + 60
        while time.time() < het and may.poll() is None:
            try:
                ma = urllib.request.urlopen(f'http://127.0.0.1:{cong}/api/me', timeout=5).status
            except urllib.error.HTTPError as e:
                ma = e.code
            except OSError:
                ma = 503
            if ma != 503:
                time.sleep(.5)
                if may.poll() is None:
                    return ''
            time.sleep(.1)
    finally:
        if may.poll() is None:
            may.terminate()
        may.wait()
    with open(ra, encoding='utf-8', errors='replace') as f:
        return f.read()[-400:] or 'hết giờ chờ'


def hai_lan(ma, tam):
    d = shutil.copytree(os.path.join(GOC, 'du_an', ma), os.path.join(tam, 'du_an', ma), ignore=shutil.ignore_patterns('hinh', '__pycache__', 'lich-su'))
    db = os.path.join(tam, ma + '.db')
    return ma, mo(d, db), mo(d, db)


def vai(db):
    c = sqlite3.connect(db)
    try:
        return {r[0] for r in c.execute('SELECT id FROM vai_tro')}
    finally:
        c.close()


with tempfile.TemporaryDirectory(prefix='mo-du-an-', ignore_cleanup_errors=True) as tam:
    cac = sorted(m for m in os.listdir(os.path.join(GOC, 'du_an')) if m != '_mau' and os.path.isfile(os.path.join(GOC, 'du_an', m, 'du_an.json')))
    kt('có dự án để mở', len(cac) >= 3, cac)
    with cf.ThreadPoolExecutor(2) as ex:
        for ma, lan1, lan2 in ex.map(lambda m: hai_lan(m, tam), cac):
            kt(f'{ma}: mở được từ đầu', not lan1, lan1)
            kt(f'{ma}: tắt rồi mở lại vẫn được', not lan2, lan2)
    if 'vinalift' in cac:
        db, moi = os.path.join(tam, 'vinalift.db'), {'kinh_doanh', 'truong_kd'}
        subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(GOC, 'ban-cat', 'cau-hinh-vinalift-kd.py'), os.path.join(tam, 'du_an', 'msmile')], check=True, stdout=subprocess.DEVNULL)
        loi = mo(os.path.join(tam, 'du_an', 'vinalift'), db)
        kt('Vinalift: khai màn Kinh doanh sau khi đã chạy, vẫn mở được và có đủ hai vai trò', not loi and moi <= vai(db), loi)
print(f'mo_du_an_kiem.py: {len(hong) - sum(hong)}/{len(hong)} đạt')
sys.exit(any(hong))
