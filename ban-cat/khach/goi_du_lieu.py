"""Đụng vào tệp của người khác thì chạy bằng chính tài khoản của người đó, không bao giờ bằng quyền quản trị (khach-crm gọi qua runuser).
  lay <thư mục>   in các yêu cầu đang chờ rồi xóa tệp, mỗi dòng một JSON (tài khoản crm)
  dem <thư mục>   {nguoi, byte}: số tài khoản đang mở và dung lượng của một khách (tài khoản của khách)
  sao <thư mục>   gói cả kho của khách thành .tgz ra stdout, tệp dữ liệu chép bằng cách an toàn khi đang chạy"""
import io
import json
import os
import re
import sqlite3
import sys
import tarfile
import tempfile

viec, goc = sys.argv[1], os.path.abspath(sys.argv[2])
BO = re.compile(r'\.(db-wal|db-shm|db-journal|log(\.\d+)?|tam)$|[\\/]noi-rieng\.db$')  # noi-rieng.db: ghi chú chỉ hai người đọc, không vào gói nào


def lay():
    for t in sorted(os.listdir(goc))[:50] if os.path.isdir(goc) else ():
        f = os.path.join(goc, t)
        if not re.fullmatch(r'\d{14}-[0-9a-f]{8}\.json', t) or os.path.islink(f) or not os.path.isfile(f):
            continue
        if os.path.getsize(f) <= 8192:
            with open(f, encoding='utf-8') as h:
                chu = h.read()
            try:
                print(json.dumps(json.loads(chu)))
            except ValueError:
                pass
        os.remove(f)


def cac_tep():
    for d, con, tep in os.walk(goc):
        con[:] = sorted(c for c in con if not os.path.islink(os.path.join(d, c)) and c not in ('sao-luu', '__pycache__'))
        for t in sorted(tep):
            f = os.path.join(d, t)
            if not os.path.islink(f) and os.path.isfile(f):
                yield f


def dem():
    db, nguoi = os.path.join(goc, 'du-lieu', 'trung-tam', 'crm.db'), 0
    if os.path.isfile(db):
        c = sqlite3.connect('file:' + db.replace('\\', '/') + '?mode=ro', uri=True, timeout=5)
        try:
            nguoi = c.execute('SELECT COUNT(*) FROM tai_khoan WHERE hoat_dong=1').fetchone()[0]
        except sqlite3.OperationalError:
            pass  # vừa mở, chưa tạo xong bảng
        finally:
            c.close()
    print(json.dumps({'nguoi': nguoi, 'byte': sum(os.path.getsize(f) for f in cac_tep())}))


def sao():
    with tarfile.open(fileobj=sys.stdout.buffer, mode='w|gz') as goi, tempfile.TemporaryDirectory() as tam:
        so = 0
        for f in cac_tep():
            ten = os.path.relpath(f, goc).replace(os.sep, '/')
            if BO.search(f):
                continue
            if f.endswith('.db'):
                b_tep = os.path.join(tam, 'b.db')
                a, b = sqlite3.connect('file:' + f.replace('\\', '/') + '?mode=ro', uri=True, timeout=30), sqlite3.connect(b_tep)
                try:
                    a.backup(b)
                    if b.execute('PRAGMA quick_check(1)').fetchone()[0] != 'ok':
                        raise SystemExit(f'{ten} bị hỏng')
                finally:
                    a.close()
                    b.close()
                goi.add(b_tep, ten)
                os.remove(b_tep)
                so += 1
            else:
                goi.add(f, ten, recursive=False)
        chu = json.dumps({'so_db': so}).encode()
        t = tarfile.TarInfo('KIEM.json')
        t.size = len(chu)
        goi.addfile(t, io.BytesIO(chu))  # có tệp này ở cuối là gói đã ghi trọn


{'lay': lay, 'dem': dem, 'sao': sao}[viec]()
