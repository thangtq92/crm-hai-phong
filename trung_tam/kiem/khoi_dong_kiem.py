"""Mở máy thật bằng chay.py như máy chủ thật (có tệp MA-BAN): dữ liệu trống, mở lại lần hai, mở trên dữ liệu chưa có bảng mới.
Bài kiểm khác chạy không có MA-BAN nên không đi qua phần chỉ máy chủ thật mới làm lúc mở. Mọi lần gọi ra ngoài máy này bị chặn."""
import json
import os
import re
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Python tự nạp tệp này trước chay.py: tên máy nào ngoài máy này cũng không tìm ra, nên không có gì ra mạng
CHAN = """import socket
_cu = socket.getaddrinfo
def _tim(may, *a, **k):
    if may not in (None, '', '127.0.0.1', 'localhost', '0.0.0.0', '::1'):
        raise socket.gaierror(-2, 'bai kiem chan goi ra ngoai')
    return _cu(may, *a, **k)
socket.getaddrinfo = _tim
"""
HONG = re.compile(r'no such (?:table|column)|Traceback|OperationalError')
# Bảng bản 12.9 chưa có: bỏ đi là giống dữ liệu của bản trước
BANG_MOI = ('yc_tro_ly', 'ai_noi_so')
sai, so = [], 0


def kt(ten, dung, them=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  SAI  ', ten, str(them)[-700:])


def mo(ma, tam, viec=lambda: None):
    """Mở chay.py, chờ /healthz, làm viec, tắt như systemd. -> (có lên không, mã thoát, chữ in ra)."""
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        cong = s.getsockname()[1]
    bo = {k: v for k, v in os.environ.items() if not k.startswith('HP_') and not k.lower().endswith('_proxy')}
    mt = bo | {'HP_PORT': str(cong), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': os.path.join(tam, 'du-lieu'), 'HP_DU_AN': os.path.join(tam, 'du_an'), 'PYTHONPATH': os.path.join(tam, 'chan')}
    ra, len_ = os.path.join(tam, 'ra.log'), False
    with open(ra, 'wb') as f:
        p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(ma, 'chay.py')], env=mt, stdout=f, stderr=f, cwd=ma)
        try:
            het = time.monotonic() + 60
            while not len_ and p.poll() is None and time.monotonic() < het:
                try:
                    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f'http://127.0.0.1:{cong}/healthz', timeout=3) as r:
                        len_ = r.status == 200
                except OSError:
                    time.sleep(.1)
            if len_:
                time.sleep(1)  # luồng nền mở cuối cùng kịp chạy
                viec()
                len_ = p.poll() is None
        finally:
            if p.poll() is None:
                p.send_signal(signal.SIGTERM)
            try:
                thoat = p.wait(30)
            except subprocess.TimeoutExpired:
                p.kill()
                thoat = p.wait()
    with open(ra, encoding='utf-8', errors='replace') as f:
        return len_, thoat, f.read()


def main():
    tam = tempfile.mkdtemp(prefix='khoi-dong-kiem-')
    try:
        ma, db = os.path.join(tam, 'ma'), os.path.join(tam, 'du-lieu', 'trung-tam', 'crm.db')
        for t in ('chan', 'du-lieu', 'du_an', 'ma'):
            os.mkdir(os.path.join(tam, t))
        for t in ('trung_tam', 'loi', 'ban-cat'):
            shutil.copytree(os.path.join(GOC, t), os.path.join(ma, t), ignore=shutil.ignore_patterns('__pycache__', 'du-lieu'))
        shutil.copy(os.path.join(GOC, 'chay.py'), ma)
        for ten, chu in ((os.path.join(ma, 'MA-BAN'), '0123abcd\n'), (os.path.join(tam, 'chan', 'sitecustomize.py'), CHAN)):
            with open(ten, 'w', encoding='utf-8') as f:
                f.write(chu)

        def sql(cau, *a):
            c = sqlite3.connect(db, timeout=10)
            try:
                with c:
                    return c.execute(cau, a).fetchall()
            finally:
                c.close()
        bang = lambda: {r[0] for r in sql("SELECT name FROM sqlite_master WHERE type='table'")}  # noqa: E731

        len_, thoat, ra = mo(ma, tam)
        kt('dữ liệu trống: mở được, trả lời /healthz', len_, f'mã thoát {thoat}\n{ra}')
        kt('dữ liệu trống: không lỗi nào lúc mở', not HONG.search(ra), ra)
        if not len_:
            return
        kt('dữ liệu trống: tắt êm', thoat == 0, thoat)
        kt('đủ bảng phần tự giao đọc', {'yc_muc', 'pc_phien', 'pc_luong', 'rieng', *BANG_MOI} <= bang(), bang())

        # Lần hai: đang bật tự giao và còn một việc gọi dở. Dừng được tức là phần làm lúc mở máy thật sự có chạy
        luc = time.strftime('%Y-%m-%dT%H:%M:%S')
        sql("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi) VALUES(9,'tay:9','tay','việc thử','hang',?,?)", luc, luc)
        sql("INSERT OR REPLACE INTO rieng VALUES('yc_giao_dau',?)", json.dumps({'9': {'doi': luc, 'luc': luc}}))
        sql("INSERT OR REPLACE INTO rieng VALUES('yc_giao_tu',?)", json.dumps({'bat': True, 'ngay': 3, 'cung': 1, 'boi': 1, 'luc': luc, 'dung': None, 'dem': ['', 0], 'hong': 0, 'cho': ''}))
        len_, thoat, ra = mo(ma, tam)
        kt('mở lại lần hai: mở được, tắt êm, không lỗi', len_ and thoat == 0 and not HONG.search(ra), f'mã thoát {thoat}\n{ra}')
        tu = json.loads(sql("SELECT gia_tri FROM rieng WHERE khoa='yc_giao_tu'")[0][0])
        kt('mở lại lúc còn việc gọi dở: tự giao dừng, nói rõ việc nào', not tu['bat'] and 'YC-9' in (tu['dung'] or {}).get('ly', ''), tu)

        for b in BANG_MOI:
            sql(f'DROP TABLE {b}')
        sql("DELETE FROM rieng WHERE khoa IN('yc_giao_tu','yc_giao_dau','yc_phien_mo','yc_tro_ly_moc')")
        os.remove(os.path.join(os.path.dirname(db), 'yc-tro-ly-dau.json'))
        len_, thoat, ra = mo(ma, tam)
        kt('dữ liệu chưa có bảng mới: mở được, tắt êm, không lỗi', len_ and thoat == 0 and not HONG.search(ra), f'mã thoát {thoat}\n{ra}')
        kt('dữ liệu chưa có bảng mới: bảng được tạo, việc cũ còn nguyên', set(BANG_MOI) <= bang() and sql('SELECT hoi FROM yc_muc WHERE id=9') == [('việc thử',)])
    finally:
        shutil.rmtree(tam, ignore_errors=True)


main()
print(f'Mở máy như máy chủ thật: {so - len(sai)}/{so} đạt')
sys.exit(bool(sai))
