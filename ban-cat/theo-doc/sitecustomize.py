"""Ghi lại những tệp mã mà một bài kiểm đã đọc, kể cả ở các máy thử nó mở. nho_kiem.py bật bằng biến HP_THEO_NOI; không có biến đó thì tệp này không làm gì.
Python tự nạp tệp tên này lúc khởi động khi PYTHONPATH trỏ tới đây. Ghi ngay từng dòng, vì máy thử thường bị tắt ngang, không kịp chạy phần kết thúc.
Dòng "D <gốc>/<tệp>": đã đọc. Dòng "M <lý do>": có phần không theo dõi được (chương trình ngoài Python), khi đó bài coi như dùng cả cây mã."""
import os
import re
import sys


def _bat():
    noi = os.environ.get('HP_THEO_NOI')
    if not noi:
        return
    chuan = lambda p: os.path.normcase(os.path.abspath(p))
    goc = [(k, chuan(v) + os.sep) for k, v in (('B', os.environ['HP_THEO_B']), ('N', os.environ['HP_THEO_N']), ('C', os.environ['HP_THEO_C']))]
    pyc = os.path.normcase(os.environ.get('PYTHONPYCACHEPREFIX') or '?') + os.sep  # bản dịch sẵn: đổi ngược về tên tệp mã
    o, day = os.path.splitdrive(goc[0][1])[0], os.path.normcase(os.path.dirname(os.path.abspath(__file__)))
    f = os.open(os.path.join(noi, f'{os.getpid()}-{os.urandom(4).hex()}.txt'), os.O_CREAT | os.O_APPEND | os.O_WRONLY)
    da, vo_hai = set(), {'netstat', 'taskkill', 'tasklist', 'icacls', 'ping'}

    def ghi(loai, x):
        if (loai, x) not in da:
            da.add((loai, x))
            os.write(f, f'{loai} {x}\n'.encode())

    def tep(p):
        if isinstance(p, (bytes, os.PathLike)):
            p = os.fsdecode(p)
        if not isinstance(p, str) or '\0' in p:
            return
        p = chuan(p)
        if p.startswith(pyc):
            p = o + os.sep + re.sub(r'\.cpython-\d+(\.opt-\d)?\.pyc(\.\d+)?$', '.py', p[len(pyc):])
        for k, g in goc:
            if (p + os.sep).startswith(g):
                return ghi('D', f'{k}/' + p[len(g):].replace(os.sep, '/'))

    def du_lieu(p):
        """Mở thẳng kho dữ liệu nằm trong các gốc: số đổi từng phút, không nhớ được."""
        p = os.fsdecode(p) if isinstance(p, (bytes, os.PathLike)) else str(p)
        if p.startswith('file:'):
            p = re.sub(r'^/+(?=[A-Za-z]:)', '', p[5:].split('?')[0]).replace('%20', ' ')
        if p not in ('', ':memory:') and any(chuan(p).startswith(g) for _, g in goc):
            ghi('M', 'đọc kho dữ liệu đang dùng')

    def lenh(exe, chu, mt=None):
        chu = chu if isinstance(chu, str) else ' '.join(map(str, chu or ()))
        dau = re.match(r'\s*(?:"([^"]+)"|(\S+))(.*)', chu, re.S)
        ten = os.path.splitext(os.path.basename(str(exe or (dau and (dau[1] or dau[2])) or '?')))[0].lower()
        if re.fullmatch(r'python(w|\d[\d.]*)?|py', ten):
            co = re.match(r'(?:\s+-[XW]\s*\S+|\s+-[A-Za-z]+(?<!c)(?<!m))*', dau[3] if dau else '')[0]
            if re.search(r'\s-(?![XW])[A-Za-z]*[IES]', co):
                ghi('M', 'python chạy tách môi trường')
            elif mt is not None and (mt.get('HP_THEO_NOI') != noi or day not in os.path.normcase(str(mt.get('PYTHONPATH', '')))):
                ghi('M', 'python chạy với môi trường khác')
        elif ten not in vo_hai:
            ghi('M', ten)

    def moc(ev, a):
        try:
            if ev == 'open':
                tep(a[0])
            elif ev == 'subprocess.Popen':
                lenh(a[0], a[1], os.environ if a[3] is None else a[3])
            elif ev == '_winapi.CreateProcess':
                if isinstance(a[0], str) and a[0]:  # chỉ tên chương trình là đọc được ở sự kiện này; lệnh mở qua subprocess đã xét ở trên
                    lenh(a[0], '')
            elif ev in ('shutil.copyfile', '_winapi.CopyFile2', 'shutil.copytree'):
                tep(a[0])
            elif ev == 'sqlite3.connect':
                du_lieu(a[0])
            elif ev in ('os.system', 'os.startfile', 'os.exec', 'os.spawn', 'os.posix_spawn'):
                ghi('M', ev)
        except Exception as e:  # không để phần theo dõi làm hỏng bài kiểm; không chắc thì coi như dùng cả cây
            try:
                ghi('M', type(e).__name__)
            except OSError:
                pass
    sys.addaudithook(moc)
    ghi('D', '.')  # tệp có dòng này là móc đã bật


_bat()
