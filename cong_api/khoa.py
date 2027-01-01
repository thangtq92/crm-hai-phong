"""Khóa đối tác và chữ ký webhook. Kho chỉ giữ dạng băm của khóa; khóa ngẫu nhiên 256 bit nên SHA-256 là đủ."""
import hashlib
import hmac
import re
import secrets
import time

DANG = re.compile(r'Bearer hpd_([0-9a-f]{12})_([A-Za-z0-9_-]{43})')
HAN = 300  # giây, webhook cũ hơn thì từ chối
_GIA = hashlib.sha256(secrets.token_bytes(32)).hexdigest()


def bam(bi_mat):
    return hashlib.sha256(bi_mat.encode()).hexdigest()


def tao():
    """(mã khóa, chuỗi đưa cho đối tác, dạng băm để cất)."""
    ma, bi_mat = secrets.token_hex(6), secrets.token_urlsafe(32)
    return ma, f'hpd_{ma}_{bi_mat}', bam(bi_mat)


def tach(dong):
    """Dòng Authorization -> (mã khóa, phần bí mật), sai dạng thì None."""
    m = DANG.fullmatch(dong or '')
    return m.groups() if m else None


def khop(bi_mat, da_bam):
    """Mã khóa không có thì vẫn so với một giá trị giả, để thời gian trả lời như nhau."""
    return hmac.compare_digest(bam(bi_mat), da_bam or _GIA) and bool(da_bam)


def bi_mat_webhook(goc, doi_tac, lan):
    return hmac.new(goc, f'webhook:{doi_tac}:{lan}'.encode(), hashlib.sha256).hexdigest()


def ky_webhook(bi_mat, luc, ma_lan, than):
    return 'v1=' + hmac.new(bi_mat.encode(), f'{luc}.{ma_lan}.'.encode() + than, hashlib.sha256).hexdigest()


def webhook_dung(bi_mat, luc, ma_lan, than, ky):
    if not re.fullmatch(r'[0-9]{1,12}', luc or '') or abs(time.time() - int(luc)) > HAN:
        return False
    return hmac.compare_digest(ky_webhook(bi_mat, luc, ma_lan, than).encode(), (ky or '').encode('utf-8', 'replace'))
