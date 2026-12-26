"""Kiểm chep-ve-may.py bằng dữ liệu bịa, ngay trên máy này. Không nối máy chủ thật.
Máy này không có openssl nên phần mã hóa thay bằng .NET, cùng chuẩn CMS và cùng AES-256."""
import contextlib
import importlib.util
import io
import os
import secrets
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time

DAY = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location('c', DAY + '/chep-ve-may.py')
c = importlib.util.module_from_spec(sp)
sp.loader.exec_module(c)
hong = 0


def dat(ten, dk, them=''):
    global hong
    hong += not dk
    print('đạt ' if dk else 'HỎNG', ten, '' if dk else them)


def chay(f):
    ra, ma = io.StringIO(), 0
    with contextlib.redirect_stdout(ra):
        try:
            f()
        except SystemExit as e:
            ma = 1
            print(e.code)
    return ma, ra.getvalue()


def ps(lenh, **mt):
    return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', lenh],
                          env=dict(os.environ, **mt), check=True, capture_output=True, text=True)


with tempfile.TemporaryDirectory() as T:
    ban, mk = T + '/ban', secrets.token_urlsafe(18)
    os.makedirs(ban + '/anh/thu/ab')
    c.KHOA, c.KHO, c.BAN = T + '/khoa', T + '/kho', ban
    ps(f"& '{DAY}/tao-khoa.ps1' -ThuMuc '{c.KHOA}' -MatKhau (ConvertTo-SecureString $env:MK -AsPlainText -Force)", MK=mk)
    gia = T + '/openssl_gia.py'
    with open(gia, 'w', encoding='utf-8') as f:
        f.write('''import subprocess, sys
a = sys.argv
v, r, k = a[a.index('-in') + 1], a[a.index('-out') + 1], a[-1]
assert '-aes-256-cbc' in a
subprocess.run(['powershell', '-NoProfile', '-Command', f"""Add-Type -AssemblyName System.Security
$c = New-Object Security.Cryptography.X509Certificates.X509Certificate2('{k}')
$n = New-Object Security.Cryptography.Pkcs.ContentInfo(,[IO.File]::ReadAllBytes('{v}'))
$g = New-Object Security.Cryptography.Pkcs.AlgorithmIdentifier((New-Object Security.Cryptography.Oid('2.16.840.1.101.3.4.1.42')))
$e = New-Object Security.Cryptography.Pkcs.EnvelopedCms($n, $g)
$e.Encrypt((New-Object Security.Cryptography.Pkcs.CmsRecipient($c)))
[IO.File]::WriteAllBytes('{r}', $e.Encode())"""], check=True)
''')
    c.OPENSSL = [sys.executable, gia]
    c.LENH = [sys.executable, '-I', '-']
    c.giai_ma = lambda tep, ra: ps(
        f"& '{DAY}/giai-ma.ps1' -Tep '{tep}' -Khoa '{c.KHOA}/khoa-mo.pfx' -Ra '{ra}' "
        '-MatKhau (ConvertTo-SecureString $env:MK -AsPlainText -Force)', MK=mk)

    def tao(ngay, n):
        p = f'{T}/{ngay}.db'
        b = sqlite3.connect(p)
        b.execute('create table customers(ten)')
        b.execute('create table orders(ma)')
        b.executemany('insert into customers values(?)', [(f'Khach bia {i}',) for i in range(n)])
        b.commit()
        b.close()
        with tarfile.open(f'{ban}/crm-{ngay}.tgz', 'w:gz') as g:
            g.add(p, 'du-an-thu.db')

    r = chay(c.chep)
    dat('máy chủ chưa có bản nào thì báo lỗi', r[0] and 'LỖI' in r[1], r)
    tao('2026-12-24', 10)
    tao('2026-12-25', 1234)
    with open(ban + '/anh/thu/ab/1.jpg', 'wb') as f:
        f.write(os.urandom(5000))
    truoc = {p: os.path.getmtime(ban + '/' + p) for p in os.listdir(ban)}
    r = chay(c.chep)
    ten = sorted(os.listdir(c.KHO))
    dat('chép bản mới nhất và ảnh', not r[0] and len(ten) == 3, (r, ten))
    dat('không đụng gì trên máy chủ', truoc == {p: os.path.getmtime(ban + '/' + p) for p in os.listdir(ban)})
    crm = c.KHO + '/' + next(x for x in ten if x.startswith('crm-'))
    with open(crm, 'rb') as f:
        nd = f.read()
    dat('tệp trên máy này đã mã hóa', b'Khach bia' not in nd and nd[:2] != b'\x1f\x8b')
    r = chay(c.mo_thu)
    dat('mở thử đúng số khách', not r[0] and '1234 khách' in r[1] and 'ĐẠT' in r[1], r)
    r = chay(c.chep)
    dat('chạy lại không chép trùng', 'đã có bản mới nhất' in r[1] and sorted(os.listdir(c.KHO)) == ten, r)
    with open(ban + '/anh/thu/ab/2.jpg', 'wb') as f:
        f.write(os.urandom(900))
    r = chay(c.chep)
    so = c.doc_so()
    dat('ảnh chỉ lấy tệp mới', [len(x['anh']) for x in so if 'anh' in x] == [1, 1], r)
    os.utime(ban + '/crm-2026-12-25.tgz', (time.time() - 40 * 3600,) * 2)
    r = chay(c.chep)
    dat('bản trên máy chủ cũ quá thì cảnh báo', 'CẢNH BÁO' in r[1], r)

    tao('2026-12-26', 50)
    ten, goc = sorted(os.listdir(c.KHO)), c.O_MAY_CHU
    c.O_MAY_CHU = goc.replace('            shutil.copyfileobj(f, o)', "            o.write(b'x' * os.path.getsize(p))")
    assert c.O_MAY_CHU != goc
    r = chay(c.chep)
    dat('nội dung sai thì bỏ, giữ bản cũ', r[0] and 'không khớp' in r[1] and sorted(os.listdir(c.KHO)) == ten, r)
    c.O_MAY_CHU = goc.replace('            shutil.copyfileobj(f, o)', '            o.write(f.read(100))')
    r = chay(c.chep)
    dat('đứt giữa chừng thì bỏ, giữ bản cũ', r[0] and sorted(os.listdir(c.KHO)) == ten, r)
    c.O_MAY_CHU = goc
    lenh, c.LENH = c.LENH, [sys.executable, '-c', 'raise SystemExit(255)']
    r = chay(c.chep)
    dat('không nối được thì báo lỗi', r[0] and 'chưa lấy được gì' in r[1] and sorted(os.listdir(c.KHO)) == ten, r)
    c.LENH = lenh
    r = chay(c.chep)
    r2 = chay(c.mo_thu)
    dat('nối lại được thì chép và mở bản mới', not r[0] and '50 khách' in r2[1], (r, r2))
    moi = c.KHO + '/' + max(x['ten'] for x in c.doc_so() if 'anh' not in x)
    with open(moi, 'r+b') as f:
        f.seek(-40, 2)
        f.write(b'\0' * 20)
    try:
        r = chay(c.mo_thu)
        ok = r[0] and 'ĐẠT' not in r[1]
    except subprocess.CalledProcessError:
        ok = True
    dat('tệp bị hỏng thì mở thử không đạt', ok, r)

print('TỔNG:', 'ĐẠT HẾT' if not hong else f'{hong} HỎNG')
sys.exit(bool(hong))
