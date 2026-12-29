"""Chép bản sao lưu CRM từ máy chủ về máy này, đã mã hóa ngay trên máy chủ.

  python -X utf8 chep-ve-may.py            chép bản mới nhất và ảnh mới
  python -X utf8 chep-ve-may.py --mo-thu   mở thử bản mới nhất đã chép, đếm khách và đơn rồi xóa phần đã mở

Máy chủ chỉ bị đọc: không sửa dữ liệu, không tạo bản sao lưu mới, tệp tạm tự xóa.
Không đụng Google Drive. Không tự xóa bản cũ trên máy này.
"""
import datetime as dt
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

DAY = os.path.dirname(os.path.abspath(__file__))
NHA = os.path.expanduser('~')
KHOA = os.path.join(NHA, 'Documents', 'Khoa sao luu CRM')
KHO = os.path.join(os.path.expanduser('~'), 'Documents', 'Sao luu CRM')
LENH = None  # địa chỉ máy chủ, tệp khóa đọc lúc chạy từ ban-cat/ph_dich.py, không để trong mã; bài kiểm thay bằng lệnh giả
BAN, OPENSSL, DAU = '/var/backups/crm-hai-phong', ['openssl'], '/var/lib/crm-hai-phong/du-lieu/trung-tam'

def lenh_ssh():
    sys.path.insert(0, os.path.dirname(DAY))
    import ph_dich
    may, khoa = ph_dich.doc()
    return ['ssh', '-i', khoa, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', may, 'python3', '-I', '-']


# Chạy trên máy chủ, nhận qua đường ssh nên không để lại tệp nào ở đó
O_MAY_CHU = r'''
import glob, hashlib, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time
V = json.loads(VAO)
os.umask(0o077)
def bam(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
ban = sorted(p for p in glob.glob(V['ban'] + '/crm-*.tgz') if re.fullmatch(r'crm-\d{4}-\d\d-\d\d\.tgz', os.path.basename(p)))
if not ban:
    sys.exit('LOI: may chu chua co ban sao luu nao')
with tempfile.TemporaryDirectory(dir='/var/tmp' if os.path.isdir('/var/tmp') else None) as t:
    with open(t + '/k.pem', 'w') as f:
        f.write(V['pem'])
    ra = []
    def khoa(vao, ten, **them):
        r = t + '/' + str(len(ra))
        subprocess.run(V['openssl'] + ['cms', '-encrypt', '-binary', '-aes-256-cbc', '-outform', 'DER', '-in', vao, '-out', r, t + '/k.pem'], check=True, stdout=sys.stderr)
        ra.append((r, dict(them, ten=ten, co=os.path.getsize(r), sha=bam(r), goc=bam(vao))))
    moi, luc = ban[-1], os.path.getmtime(ban[-1])
    if bam(moi) not in V['co_ban']:
        khoa(moi, 'crm-' + time.strftime('%Y-%m-%d_%H%M%S', time.localtime(luc)) + '.tgz.cms')
    co = set(V['co_anh'])
    anh = sorted(p for p in glob.glob(V['ban'] + '/anh/**', recursive=True) if os.path.isfile(p))
    anh = [(p, os.path.relpath(p, V['ban']).replace(os.sep, '/')) for p in anh]
    anh = [(p, n) for p, n in anh if n not in co]
    if anh:
        with tarfile.open(t + '/anh.tar', 'w') as g:
            for p, n in anh:
                g.add(p, n)
        khoa(t + '/anh.tar', 'anh-' + time.strftime('%Y-%m-%d_%H%M%S') + '.tar.cms', anh=[n for _, n in anh])
    o = sys.stdout.buffer
    o.write(json.dumps({'tuoi': time.time() - luc, 'tep': [d for _, d in ra]}).encode() + b'\n')
    for p, _ in ra:
        with open(p, 'rb') as f:
            shutil.copyfileobj(f, o)
    o.flush()
    if os.path.isdir(V.get('dau') or ''):  # Dashboard suc khoe nhin tep nay de biet lan chep ra ngoai gan nhat
        open(V['dau'] + '/sao-luu-ngoai.txt', 'w').close()
'''


def bam(duong):
    with open(duong, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def doc_so():
    p = os.path.join(KHO, 'so-ban.json')
    if not os.path.exists(p):
        return []
    with open(p, encoding='utf-8') as f:
        so = json.load(f)
    # Tệp bị xóa khỏi thư mục thì coi như chưa có, lần sau chép lại
    return [d for d in so if os.path.exists(os.path.join(KHO, d['ten']))]


def ghi_so(so):
    p = os.path.join(KHO, 'so-ban.json')
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(so, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(p + '.tam', p)


def tao_khoa():
    if os.path.exists(os.path.join(KHOA, 'khoa-mo.pfx')):
        return
    print('Chưa có khóa mở. Bạn đặt mật khẩu cho khóa, ít nhất 12 ký tự, chữ gõ sẽ không hiện ra.')
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                    os.path.join(DAY, 'tao-khoa.ps1'), '-ThuMuc', KHOA], check=True)


def chep():
    if 'onedrive' in KHO.lower():
        sys.exit('Thư mục lưu đang nằm trong OneDrive, tức là sẽ bị đưa lên mạng. Đã dừng.')
    tao_khoa()
    os.makedirs(KHO, exist_ok=True)
    so = doc_so()
    with open(os.path.join(KHOA, 'khoa-cong-khai.pem'), encoding='ascii') as f:
        pem = f.read()
    vao = json.dumps({'ban': BAN, 'dau': DAU, 'openssl': OPENSSL, 'pem': pem,
                      'co_ban': [d['goc'] for d in so if 'anh' not in d],
                      'co_anh': [n for d in so for n in d.get('anh', [])]})
    print('Đang lấy bản sao lưu từ máy chủ...')
    p = subprocess.Popen(LENH or lenh_ssh(), stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        p.stdin.write(('VAO = ' + ascii(vao) + '\n' + O_MAY_CHU).encode())
        p.stdin.close()
    except OSError:
        pass  # Không nối được: lỗi hiện ra ở dòng đầu trống ngay dưới
    dau = p.stdout.readline()
    if not dau.endswith(b'\n'):
        p.wait()
        sys.exit('LỖI: chưa lấy được gì từ máy chủ. Bản cũ trên máy này vẫn nguyên.')
    d = json.loads(dau)
    tam = os.path.join(KHO, 'dang-chep.tam')
    try:
        for t in d['tep']:
            if t['ten'] != os.path.basename(t['ten']) or not t['ten'].endswith('.cms'):
                sys.exit('LỖI: tên tệp lạ, đã dừng.')
            con = t['co']
            with open(tam, 'wb') as f:
                while con and (b := p.stdout.read(min(con, 1 << 20))):
                    f.write(b)
                    con -= len(b)
                f.flush()
                os.fsync(f.fileno())
            if con or bam(tam) != t['sha']:
                sys.exit(f"LỖI: {t['ten']} chép về không khớp, đã bỏ. Chạy lại lệnh này.")
            os.replace(tam, os.path.join(KHO, t['ten']))
            so.append(t)
            ghi_so(so)
            print(f"Đã chép {t['ten']} ({t['co'] / 1e6:.1f} MB), đối chiếu khớp.")
    finally:
        if p.poll() is None and sys.exc_info()[0]:
            p.kill()
        p.stdout.close()
        if os.path.exists(tam):
            os.remove(tam)
    if p.wait():
        sys.exit('LỖI: máy chủ báo lỗi ở cuối, xem dòng phía trên.')
    if not d['tep']:
        print('Máy này đã có bản mới nhất.')
    if d['tuoi'] > 26 * 3600:
        print(f"CẢNH BÁO: bản mới nhất trên máy chủ đã cũ {d['tuoi'] / 3600:.0f} giờ. Sao lưu hằng đêm có thể đang hỏng.")
    tong = sum(x['co'] for x in so)
    print(f'Đang giữ {sum("anh" not in x for x in so)} bản dữ liệu, tổng {tong / 1e6:.0f} MB, ở {KHO}')


def giai_ma(tep, ra):
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                    os.path.join(DAY, 'giai-ma.ps1'), '-Tep', tep,
                    '-Khoa', os.path.join(KHOA, 'khoa-mo.pfx'), '-Ra', ra], check=True)


def mo_thu():
    ban = [d for d in doc_so() if 'anh' not in d]
    if not ban:
        sys.exit('Chưa có bản nào trên máy này. Chạy lệnh chép trước.')
    d = max(ban, key=lambda x: x['ten'])
    print('Mở thử', d['ten'])
    with tempfile.TemporaryDirectory() as t:
        goc = os.path.join(t, 'ban.tgz')
        giai_ma(os.path.join(KHO, d['ten']), goc)
        if bam(goc) != d['goc']:
            sys.exit('LỖI: bản mở ra khác bản gốc trên máy chủ.')
        with tarfile.open(goc) as g:
            g.extractall(t, filter='data')
        dem = 0
        for ten in sorted(os.listdir(t)):
            if not ten.endswith('.db'):
                continue
            c = sqlite3.connect(os.path.join(t, ten))
            try:
                if c.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    sys.exit(f'LỖI: {ten} bị hỏng.')
                bang = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
                so = [f'{c.execute(f"select count(*) from {b}").fetchone()[0]} {chu}'
                      for b, chu in (('customers', 'khách'), ('orders', 'đơn'), ('tai_khoan', 'tài khoản')) if b in bang]
            finally:
                c.close()
            print(f"  {ten[:-3]}: nguyên vẹn, {', '.join(so) or 'không có bảng khách'}")
            dem += 1
        if not dem:
            sys.exit('LỖI: trong bản sao không có tệp dữ liệu nào.')
    d['mo_thu'] = dt.datetime.now().isoformat(timespec='seconds')
    ghi_so([d if x['ten'] == d['ten'] else x for x in doc_so()])
    print('ĐẠT: mở được, khớp bản gốc. Phần đã mở ra để thử đã xóa. So số khách, số đơn với CRM (CRM có thể nhiều hơn vì dùng tiếp sau giờ sao lưu).')


if __name__ == '__main__':
    if sys.argv[1:] == ['--mo-thu']:
        mo_thu()
    elif sys.argv[1:]:
        sys.exit(__doc__)
    else:
        chep()
