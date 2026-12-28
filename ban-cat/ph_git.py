"""Việc phụ trên GitHub: cất nhánh việc, dọn nhánh đã gộp, gắn nhãn bản đã lên trang chính. viec.py và ph_len.py gọi tới.
Hỏng ở đây chỉ là lời nhắc (câu bắt đầu bằng LƯU Ý), không bao giờ làm việc chính thành hỏng. Không ép đẩy, không đè nhãn đã có."""
import os
import re
import subprocess
import tempfile

GIU_NHANH = ('viec/cloud',)  # các phiên trên cloud cắt nhánh từ đây (BAN-GIAO.md), gộp rồi vẫn giữ


def phu(f, *a):
    """Chạy một việc phụ rồi in câu nó trả. Hỏng kiểu gì cũng chỉ thành lời nhắc."""
    try:
        x = f(*a)
    except (Exception, SystemExit, KeyboardInterrupt) as e:
        x = f'LƯU Ý: việc phụ trên GitHub chưa xong ({type(e).__name__}: {str(e)[-300:]}). Việc chính không bị ảnh hưởng'
    if x:
        print(x, flush=True)
    return x


class GitHub:
    def __init__(self, git, exe, goc):
        """git: hàm git của viec.py. exe: chương trình git. goc: thư mục bản chính."""
        self.git, self.exe, self.goc = git, exe, goc

    def xa(self, *a, cho=30):
        """Gọi git ra GitHub, trả (mã, chữ in ra). Không hỏi mật khẩu, không treo.
        Chữ đi vào tệp chứ không qua ống: trên Windows tắt git rồi mà tiến trình con còn giữ ống thì chờ mãi."""
        with tempfile.TemporaryFile() as f:
            try:
                k = subprocess.run([self.exe, '-C', self.goc, *a], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, timeout=cho,
                                   env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GCM_INTERACTIVE': 'never', 'LC_ALL': 'C'}).returncode
            except subprocess.TimeoutExpired:
                return 1, f'quá {cho} giây chưa xong'
            f.seek(0)
            return k, f.read().decode('utf-8', 'replace').strip()

    def dang_co(self, *ten):
        """{tên: mã} đang có trên GitHub, None nếu không hỏi được."""
        k, o = self.xa('ls-remote', 'origin', *ten)
        return None if k else {t: m for m, t in re.findall(r'(?m)^([0-9a-f]{40,64})\t(\S+)$', o)}

    def cat_nhanh(self, nh, cho=30):
        """Đẩy nhánh việc lên GitHub. GitHub có phần mới hơn thì để nguyên và nói ra."""
        k, o = self.xa('push', 'origin', f'refs/heads/{nh}:refs/heads/{nh}', cho=cho)
        if not k:
            return f'GitHub: đã cất nhánh {nh}'
        lech = 'fetch first' in o or 'non-fast-forward' in o
        return f'LƯU Ý: CHƯA cất được nhánh {nh} lên GitHub, bản trên máy vẫn đủ. ' + (f'Trên đó có phần chưa có ở nhánh này: git fetch, git merge origin/{nh}, rồi gọi lại viec.py day' if lech else o[-300:])

    def don_nhanh(self, nh):
        """Xóa nhánh việc trên GitHub sau khi gộp, chỉ khi mọi thứ trong nhánh đó đã nằm trong main TRÊN GITHUB."""
        if nh in GIU_NHANH:
            return ''
        r, x = 'refs/heads/' + nh, self.dang_co('refs/heads/main', 'refs/heads/' + nh)
        if x is None:
            return f'LƯU Ý: chưa hỏi được GitHub, nhánh {nh} trên đó (nếu có) còn nguyên'
        if r not in x:
            return ''
        if 'refs/heads/main' not in x or self.git('merge-base', '--is-ancestor', x[r], x['refs/heads/main'], ok=False).returncode:
            return f'LƯU Ý: giữ nhánh {nh} trên GitHub vì còn phần chưa có trong main ở đó'
        # Không phải ép đẩy: kèm mã vừa xét để GitHub từ chối xóa nếu phiên khác kịp đẩy thêm vào nhánh
        k, o = self.xa('push', f'--force-with-lease={r}:{x[r]}', 'origin', ':' + r)
        return f'LƯU Ý: chưa xóa được nhánh {nh} trên GitHub. ' + o[-300:] if k else f'GitHub: đã xóa nhánh {nh}, mọi phần đã nằm trong main'

    def gan_nhan(self, so, ma, tom):
        """Nhãn v<số bản> ở đúng mã đã lên trang chính. Đã có nhãn cùng tên thì giữ nguyên, kể cả khi nó trỏ chỗ khác."""
        ten = 'v' + so
        r = 'refs/tags/' + ten
        o_may = self.git('rev-parse', '-q', '--verify', r + '^{commit}', ok=False).stdout.strip()
        x = self.dang_co(r, r + '^{}') or {}  # không hỏi được thì vẫn gắn ở máy này: lệnh đẩy không ép nên không đè được nhãn trên GitHub
        o_gh = x.get(r + '^{}') or x.get(r)
        for noi, co in (('trên GitHub', o_gh), ('ở máy này', o_may)):
            if co and co != ma:
                return f'LƯU Ý: đã có nhãn {ten} {noi} ở mã {co[:8]}, khác bản vừa lên {ma[:8]}. Giữ nguyên nhãn cũ, xem lại'
        if o_gh:
            return f'GitHub: nhãn {ten} đã có, đúng mã {ma[:8]}'
        if not o_may:
            t = self.git('tag', '-a', ten, ma, '-m', f'Bản {so}: {tom}', ok=False)
            if t.returncode:
                return f'LƯU Ý: chưa gắn được nhãn {ten}. {t.stderr.strip()[-300:]}\nGắn tay: git tag -a {ten} {ma[:8]} -m "Bản {so}", rồi git push origin {r}'
        k, o = self.xa('push', 'origin', f'{r}:{r}')
        return f'LƯU Ý: nhãn {ten} đã gắn ở máy này nhưng CHƯA đẩy được lên GitHub. {o[-300:]}\nĐẩy tay: git push origin {r}' if k else f'GitHub: đã gắn nhãn {ten} ở mã {ma[:8]}'
