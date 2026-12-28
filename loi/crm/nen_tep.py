"""Nén bản sao lưu và mở lại. Dự án (sao_luu.py) và Trung tâm (kho_sao.py, gom.py, ns_nen.py) dùng chung nên tệp này không nạp gì của dự án.

Bản nén chỉ được thay bản gốc sau khi đọc lại và khớp từng byte. Tên giữ như cũ, thêm đuôi: crm-2026-12-28.db.xz.
Ghi .xz mức 1: đo trên bản dữ liệu 44 MB ngày 28/12, nén 4,5 giây còn 11,7%; .gz mức 6 lâu gần bằng mà còn 18%; .zst mức 9 (Python 3.14) còn 13,4%. Mở được bằng 7-Zip hay lệnh unxz.
Vẫn đọc được bản .gz của phần mềm trước, và .zst nếu Python của máy có sẵn."""
import contextlib
import glob
import gzip
import hashlib
import lzma
import os
import shutil
import tempfile
import time
import zlib

GHI, DUOI = '.xz', ('.xz', '.gz', '.zst')
MUC, KHUC = 1, 1 << 20
HONG = (OSError, EOFError, ValueError, ImportError, lzma.LZMAError, zlib.error)  # các kiểu lỗi khi mở một bản nén bị hỏng, bị cụt


class Lech(OSError):
    """Nén xong đọc lại không khớp. Bản gốc còn nguyên."""


def la_ban(f):
    return f.endswith(('.db', *('.db' + d for d in DUOI)))


def ten_goc(f):
    """'crm-2026-12-28.db.xz' -> 'crm-2026-12-28.db'"""
    return next((f[:-len(d)] for d in DUOI if f.endswith(d)), f)


def cac_ban(mau):
    """Các bản khớp mẫu tên .db, nén hay chưa, xếp theo tên. mau: đường dẫn kết thúc bằng .db."""
    return sorted(f for f in glob.glob(mau + '*') if la_ban(f))


def co_ban(f):
    """Đường dẫn thật của bản tên f (.db): bản nén nếu đã nén. Không có thì ''."""
    return next((t for t in (*(f + d for d in DUOI), f) if os.path.isfile(t)), '')


def ds_ban(noi):
    """Mọi bản sao trong thư mục noi, cũ trước, mới nhất ở cuối."""
    ds = []
    for f in filter(la_ban, glob.glob(os.path.join(noi, '*'))):
        with contextlib.suppress(FileNotFoundError):  # vừa bị dọn hay đổi tên
            ds.append((os.path.getmtime(f), f))
    return [f for _, f in sorted(ds)]


def _doc(tep):
    if tep.endswith('.zst'):
        from compression import zstd  # chỉ có từ Python 3.14, máy cũ hơn thì báo ImportError
        return zstd.open(tep, 'rb')
    return lzma.open(tep, 'rb') if tep.endswith('.xz') else gzip.open(tep, 'rb')


def nen(goc, ra=''):
    """Nén goc thành ra (bỏ trống = goc + .xz), giữ giờ của bản gốc, đọc lại khớp rồi mới xóa goc. Trả đường dẫn bản nén."""
    ra = ra or goc + GHI
    tam, bam, s = f'{ra}.{os.getpid()}.tam', hashlib.sha256(), os.stat(goc)  # dự án và Trung tâm có thể cùng nén một tệp: mỗi nơi một tệp tạm
    try:
        with open(goc, 'rb') as a, lzma.open(tam, 'wb', preset=MUC) as b:
            while k := a.read(KHUC):
                bam.update(k)
                b.write(k)
        with lzma.open(tam, 'rb') as b:
            if hashlib.file_digest(b, 'sha256').digest() != bam.digest():
                raise Lech('Nén bản sao lưu bị lỗi, đã giữ nguyên bản cũ')
        os.utime(tam, (s.st_atime, s.st_mtime))
        os.replace(tam, ra)
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(tam)
        raise
    with contextlib.suppress(FileNotFoundError):
        os.remove(goc)
    return ra


def cung_tep(tu, den):
    """Đặt tên den trỏ vào đúng tệp tu, không tốn thêm chỗ. Ổ không cho hai tên một tệp thì chép."""
    tam = den + '.tam'
    with contextlib.suppress(FileNotFoundError):
        os.remove(tam)
    try:
        os.link(tu, tam)
    except OSError:
        shutil.copy2(tu, tam)
    os.replace(tam, den)
    with contextlib.suppress(FileNotFoundError):  # hai tên đã cùng một tệp thì lệnh đổi tên ở trên không làm gì, tên tạm còn sót
        os.remove(tam)


def nen_sot(ds):
    """Nén các bản .db còn để nguyên trong một thư mục (bản của phần mềm cũ, bản trước nâng cấp). Hai tên cùng một tệp thì nén xong vẫn cùng một tệp.
    Bản vừa làm trong 10 phút thì để đó. Trả số byte bớt được."""
    bot, da = 0, {}  # số hiệu tệp trên ổ -> bản đã nén
    for f in ds:
        try:
            s = os.stat(f)
            if not f.endswith('.db') or time.time() - s.st_mtime < 600:
                continue
            k = s.st_dev, s.st_ino
            if k in da:
                cung_tep(da[k], f + GHI)
                os.remove(f)
                continue
            da[k] = nen(f)
            bot += s.st_size - os.path.getsize(da[k])
        except FileNotFoundError:
            continue  # nơi khác vừa dọn đúng tệp này
    return bot


@contextlib.contextmanager
def mo(tep, noi):
    """Đường dẫn .db đọc được của một bản sao; bản nén thì mở ra tệp tạm trong thư mục noi, dùng xong tự xóa."""
    if tep.endswith('.db'):
        yield tep
        return
    with tempfile.TemporaryDirectory(prefix='mo-', dir=noi) as t:
        ra = os.path.join(t, 'ban.db')
        with _doc(tep) as a, open(ra, 'wb') as b:
            shutil.copyfileobj(a, b, KHUC)
        yield ra
