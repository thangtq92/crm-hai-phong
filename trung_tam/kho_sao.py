"""Kho bản sao lưu: nén bản cũ, gói mọi dữ liệu, mã hóa, gửi Google Drive, rồi mới dọn trên máy chủ.

Chạy ở tiến trình con (python -m trung_tam.kho_sao) nên không giữ RAM của Trung tâm. Luật dọn: chưa nối Drive thì chỉ nén và giữ như cũ;
đã nối thì chỉ xóa bản nào chắc chắn đã có trên Drive. Máy chủ chỉ giữ khóa công khai, không tự mở được tệp đã gửi."""
import datetime as dt
import glob
import hashlib
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

from . import nen, uu_tien
from .noi import nen_tep

API = os.environ.get('HP_GOOGLE_API') or 'https://www.googleapis.com'
TOKEN = os.environ.get('HP_GOOGLE_TOKEN') or 'https://oauth2.googleapis.com/token'
THU_MUC = 'CRM - Sao lưu mã hóa'
GIU_NGAY, GIU_TUAN, GIU_THANG = 14, 8, 12  # chưa nối Drive: số bản ngày, bản tuần trên máy; trên Drive: số bản đầu tháng
HONG_LAU = 2  # ngày: sao lưu hỏng liền quá mức này thì kêu chuông Chủ hệ thống (giam_sat.xet)
MOI = 3 * 86400  # giây: lần gửi gần nhất cũ hơn thế thì không dọn nữa
_TT = os.path.join(nen.DU_LIEU, 'trung-tam')
KHOA, QUYEN, SO = (os.path.join(_TT, t) for t in ('khoa-sao-luu.pem', 'bi-mat-drive.json', 'kho-sao.json'))


class Hong(Exception):
    """Lỗi báo cho người dùng."""


def doc(tep):
    try:
        with open(tep, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ghi(tep, d):
    tam = tep + '.tam'
    with open(os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    for con in range(20, -1, -1):
        try:
            return os.replace(tam, tep)
        except PermissionError:  # Windows không cho thay tệp đúng lúc nơi khác đang đọc; máy chủ Linux không gặp
            if not con:
                raise
            time.sleep(.05)


def san_sang():
    return os.path.isfile(KHOA) and bool(doc(QUYEN).get('refresh_token'))


def openssl(*a, vao=None):
    exe = os.environ.get('HP_OPENSSL') or shutil.which('openssl')
    if not exe:
        raise Hong('Máy chủ thiếu chương trình mã hóa openssl')
    r = subprocess.run([exe, *a], input=vao, capture_output=True)
    if r.returncode:
        raise Hong('Không mã hóa được bản sao lưu')
    return r.stdout


# ---------- Google Drive ----------
class _KhongChuyenHuong(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None  # đi theo là đưa khóa Drive cho máy khác


_mo = urllib.request.build_opener(_KhongChuyenHuong).open


def goi(url, data=None, h=None, method=None):
    """Gọi mạng, tự thử lại khi mạng lỗi hoặc Google bận. data là bytes hoặc hàm mở tệp."""
    for lan in range(4):
        f = data() if callable(data) else data
        try:
            with _mo(urllib.request.Request(url, f, h or {}, method=method), timeout=300) as r:
                return r.headers, r.read()
        except urllib.error.HTTPError as e:
            than = e.read().decode('utf-8', 'replace')
            if e.code not in (429, 500, 502, 503, 504) or lan == 3:
                if 'invalid_grant' in than:
                    raise Hong('Google đã thu quyền. Bấm Kết nối lại Google Drive') from None
                if 'storageQuotaExceeded' in than:
                    raise Hong('Google Drive hết chỗ. Dọn Drive hoặc nối tài khoản khác') from None
                loi = Hong(f'Google Drive báo lỗi {e.code}')
                loi.ma = e.code
                raise loi from None
        except OSError:
            if lan == 3:
                raise Hong('Không kết nối được Google Drive') from None
        finally:
            if callable(data):
                f.close()
        time.sleep(2 * 2 ** lan)


class Drive:
    def __init__(self, q):
        than = urllib.parse.urlencode({k: q[k] for k in ('client_id', 'client_secret', 'refresh_token')} | {'grant_type': 'refresh_token'}).encode()
        self.h = {'Authorization': 'Bearer ' + json.loads(goi(TOKEN, than)[1])['access_token']}

    def j(self, duong, d=None, method=None):
        return json.loads(goi(API + duong, None if d is None else json.dumps(d).encode(), self.h | {'Content-Type': 'application/json'}, method)[1] or b'{}')

    def thu_muc(self, so):
        try:
            if so.get('thu_muc') and self.j(f"/drive/v3/files/{so['thu_muc']}?fields=id,trashed").get('trashed'):
                raise Hong('Thư mục sao lưu đang nằm trong thùng rác của Drive. Khôi phục thư mục đó')
        except Hong as e:
            if getattr(e, 'ma', 0) != 404:
                raise
            for k in ('thu_muc', 'cu', 'cu_xong', 'anh', 'luc'):  # thư mục bị xóa hẳn: mọi thứ đã gửi coi như mất, gửi lại từ đầu
                so.pop(k, None)
        if not so.get('thu_muc'):
            so['thu_muc'] = self.j('/drive/v3/files?fields=id', {'name': THU_MUC, 'mimeType': 'application/vnd.google-apps.folder'})['id']
            ghi(SO, so)
        return so['thu_muc']

    def gui(self, tep, ten, cha):
        nang, bam = os.path.getsize(tep), hashlib.md5(usedforsecurity=False)
        with open(tep, 'rb') as f:
            while k := f.read(1 << 20):
                bam.update(k)
        dau, _ = goi(API + '/upload/drive/v3/files?uploadType=resumable&fields=id,size,md5Checksum', json.dumps({'name': ten, 'parents': [cha]}).encode(),
                     self.h | {'Content-Type': 'application/json', 'X-Upload-Content-Type': 'application/octet-stream', 'X-Upload-Content-Length': str(nang)})
        kq = json.loads(goi(dau['Location'], lambda: open(tep, 'rb'), {'Content-Type': 'application/octet-stream', 'Content-Length': str(nang)}, 'PUT')[1])
        if int(kq['size']) != nang or kq['md5Checksum'] != bam.hexdigest():
            raise Hong('Bản trên Drive không khớp bản gửi')

    def ds(self, cha):
        ra, trang = [], ''
        while True:
            d = self.j('/drive/v3/files?' + urllib.parse.urlencode({'q': f"'{cha}' in parents and trashed=false", 'pageSize': 1000, 'fields': 'nextPageToken,files(id,name,size)', 'pageToken': trang}))
            ra += d.get('files', [])
            trang = d.get('nextPageToken')
            if not trang:
                return ra


def can_bo(tep, giu_ngay):
    """Mã các gói đã cũ trên Drive: giữ giu_ngay ngày gần nhất và gói đầu mỗi tháng trong 12 tháng. Tệp lạ, ảnh, bản lưu cũ không đụng."""
    ban = sorted((m[1], t['name'], t['id']) for t in tep if (m := re.fullmatch(r'crm-(\d{4}-\d\d-\d\d)_\d{6}\.tgz\.cms', t['name'])))
    cuoi, thang = {n: i for n, _, i in ban}, {}
    for n in sorted(cuoi):
        thang.setdefault(n[:7], n)
    giu = set(sorted(cuoi)[-giu_ngay:]) | {thang[t] for t in sorted(thang)[-GIU_THANG:]}
    giu = {cuoi[n] for n in giu}
    return [i for _, _, i in ban if i not in giu]


# ---------- Bản sao trên máy chủ ----------
def xem_tep(f):
    """os.stat, hoặc None khi tệp vừa bị dọn hay vừa đổi tên."""
    try:
        return os.stat(f)
    except FileNotFoundError:
        return None


def ban_sao():
    """[(thư mục, [đường dẫn])] của mọi nơi có bản sao, cũ trước."""
    kq = []
    for d in sorted(glob.glob(os.path.join(nen.DU_LIEU, '*', 'sao-luu'))):
        co = [(s.st_mtime, f) for f in glob.glob(os.path.join(d, '*')) if nen_tep.la_ban(f) and (s := xem_tep(f))]
        kq.append((d, [f for _, f in sorted(co)]))
    return kq


def _moi_nhat(ds):
    """Bản mới nhất của mỗi loại dữ liệu: không bao giờ dọn."""
    kq = set()
    for dau in ('crm-', 'nhan-su-'):
        c = [f for f in ds if os.path.basename(f).startswith(dau)]
        kq |= {os.stat(c[-1]).st_ino} if c else set()
    return kq


def nen_cu():
    """Nén mọi bản chưa nén, gộp hai bản giống hệt về một tệp. Trả số byte bớt được."""
    try:
        return sum(nen_tep.nen_sot(ds) + _gop_trung(ds) for _, ds in ban_sao())
    except nen_tep.Lech as e:
        raise Hong(str(e)) from None


def _gop_trung(ds):
    """Bản ngày và bản tuần nén riêng từ trước, nội dung y hệt: cho hai tên trỏ chung một tệp. Không mất tên nào, không mất bản nào."""
    bot, nhom = 0, {}
    for f in ds:
        if not f.endswith('.db') and (s := xem_tep(f)):
            nhom.setdefault((s.st_size, int(s.st_mtime)), {}).setdefault(s.st_ino, f)
    for (nang, _), cac in nhom.items():
        dau_ = {}
        for f in cac.values() if len(cac) > 1 else ():
            with open(f, 'rb') as o:
                goc = dau_.setdefault(hashlib.file_digest(o, 'sha256').digest(), f)
            if goc != f:
                nen_tep.cung_tep(goc, f)
                bot += nang
    return bot


def _dau(f):
    s = os.stat(f)
    return [nen_tep.ten_goc(os.path.relpath(f, nen.DU_LIEU).replace(os.sep, '/')), int(s.st_mtime)]


def don(so, giu_may):
    """Dọn theo luật ở đầu tệp. Trả (số tệp đã bỏ, số byte)."""
    xa = so.get('luc') and time.time() - dt.datetime.fromisoformat(so['luc']).timestamp() < MOI and san_sang()
    da, moc = {tuple(x) for x in so.get('cu', [])}, dt.datetime.fromisoformat(so['luc']).timestamp() if xa else 0
    n = byte = 0
    for noi, ds in ban_sao():
        giu, bo = _moi_nhat(ds), []
        if xa:
            han = time.time() - giu_may * 86400
            bo = [f for f in ds if os.path.getmtime(f) < han and (tuple(_dau(f)) in da or so.get('cu_xong') and os.path.getmtime(f) <= moc)]
        elif os.path.dirname(noi) != _TT:  # Trung tâm, Nhân sự tự giữ 30 bản
            for mau, so_giu in ((r'crm-\d{4}-\d\d-\d\d\.db', GIU_NGAY), (r'tuan-\d{4}-\d\d\.db', GIU_TUAN)):
                bo += [f for f in ds if re.match(mau, os.path.basename(f))][:-so_giu]
        for f in bo:
            if os.stat(f).st_ino not in giu:
                n, byte = n + 1, byte + os.path.getsize(f)
                os.remove(f)
    return n, byte


# ---------- Gửi ----------
def goi_du_lieu(t):
    """Một tệp gồm dữ liệu mọi dự án, Trung tâm, Nhân sự và khai báo dự án. Không có khóa kết nối nào trong đó."""
    os.mkdir(t + '/db')
    for f in sorted([*glob.glob(os.path.join(nen.DU_LIEU, '*', 'crm.db')), *glob.glob(os.path.join(_TT, 'nhan-su.db'))]):
        ten = os.path.basename(os.path.dirname(f)) + ('.nhan-su' if f.endswith('nhan-su.db') else '')
        a, b = sqlite3.connect('file:' + urllib.parse.quote(f.replace(os.sep, '/')) + '?mode=ro', uri=True, timeout=30), sqlite3.connect(f'{t}/db/{ten}.db')
        try:
            a.backup(b)
            if b.execute('PRAGMA quick_check(1)').fetchone()[0] != 'ok':
                raise Hong(f'Dữ liệu {ten} đọc ra bị lỗi, chưa gửi')
        finally:
            a.close()
            b.close()
    with tarfile.open(t + '/a.tgz', 'w:gz', compresslevel=6) as g:
        g.add(t + '/db', '.')
        g.add(nen.DU_AN, 'du_an')
    shutil.rmtree(t + '/db')
    return t + '/a.tgz'


def _gui_kin(d, cha, tep, ten):
    openssl('cms', '-encrypt', '-binary', '-stream', '-aes-256-cbc', '-outform', 'DER', '-in', tep, '-out', tep + '.cms', KHOA)
    os.remove(tep)
    d.gui(tep + '.cms', ten, cha)
    os.remove(tep + '.cms')


def gui(so, giu_drive):
    d, bay = Drive(doc(QUYEN)), dt.datetime.now()
    dau = f'{bay:%Y-%m-%d_%H%M%S}'
    cha = d.thu_muc(so)
    with tempfile.TemporaryDirectory(prefix='tam-sao-', dir=_TT) as t:
        _gui_kin(d, cha, goi_du_lieu(t), f'crm-{dau}.tgz.cms')
        if not so.get('cu_xong'):  # lần đầu: đưa hết bản cũ đang nằm trên máy chủ lên, mỗi nơi một tệp
            cu = []
            for noi, ds in ban_sao():
                giu = _moi_nhat(ds)
                ds = [f for f in ds if os.stat(f).st_ino not in giu]
                if ds:
                    ma, cu_noi = os.path.basename(os.path.dirname(noi)), [_dau(f) for f in ds]
                    with tarfile.open(t + '/cu.tar', 'w') as g:
                        for f in ds:
                            g.add(f, os.path.basename(f))
                    _gui_kin(d, cha, t + '/cu.tar', f'ban-cu-{ma}-{dau}.tar.cms')
                    cu += cu_noi
            so |= {'cu': cu, 'cu_xong': True}
        da = set(so.get('anh', []))  # ảnh đặt tên theo nội dung nên không đổi: chỉ gửi ảnh mới
        moi = [p for p in sorted(glob.glob(os.path.join(nen.DU_LIEU, '*', 'anh', '**'), recursive=True)) if os.path.isfile(p) and os.path.relpath(p, nen.DU_LIEU).replace(os.sep, '/') not in da]
        if moi:
            with tarfile.open(t + '/anh.tar', 'w') as g:
                for p in moi:
                    g.add(p, os.path.relpath(p, nen.DU_LIEU))
            _gui_kin(d, cha, t + '/anh.tar', f'anh-{dau}.tar.cms')
            so['anh'] = sorted(da | {os.path.relpath(p, nen.DU_LIEU).replace(os.sep, '/') for p in moi})
    so |= {'luc': bay.isoformat(timespec='seconds'), 'loi': ''}
    ghi(SO, so)
    with open(os.path.join(_TT, 'sao-luu-ngoai.txt'), 'w', encoding='ascii'):
        pass  # màn Sức khỏe, lệnh dọn của máy chủ nhìn giờ của tệp này
    for i in can_bo(d.ds(cha), giu_drive):  # bản mới đã lên và khớp mới dọn; vào thùng rác Drive, không xóa hẳn
        d.j('/drive/v3/files/' + i, {'trashed': True}, 'PATCH')
    ds = d.ds(cha)
    so['drive'] = {'so': len(ds), 'byte': sum(int(f.get('size') or 0) for f in ds), 'goi': sum(f['name'].startswith('crm-') for f in ds)}


def hong_lau(ngay=HONG_LAU):
    """(số ngày hỏng liền, câu lỗi) khi sao lưu hỏng quá `ngay` ngày chưa lượt nào xong, không thì None."""
    so = doc(SO)
    if not so.get('loi') or not so.get('hong_tu'):
        return None
    n = (dt.datetime.now() - dt.datetime.fromisoformat(so['hong_tu'])).total_seconds() / 86400
    return (int(n), so['loi'].rstrip('.')) if n >= ngay else None


def main(giu_may, giu_drive):
    so = doc(SO) | {'chay': dt.datetime.now().isoformat(timespec='seconds')}
    for t in glob.glob(os.path.join(_TT, 'tam-sao-*')):  # sót lại nếu lần trước bị tắt giữa chừng
        shutil.rmtree(t, ignore_errors=True)
    try:
        bot = nen_cu()
        if san_sang():
            gui(so, giu_drive)
        n, byte = don(so, giu_may)
        so |= {'don': n, 'bot': bot + byte, 'loi': ''}
    except Hong as e:
        so['loi'] = str(e)
    except OSError:
        logging.exception('Kho sao lưu')
        so['loi'] = 'Không đọc hoặc ghi được bản sao lưu. Kiểm tra ổ đĩa máy chủ còn chỗ không'
    except Exception:  # lỗi gì cũng phải ghi lại, không thì lịch chạy lại mỗi phút
        logging.exception('Kho sao lưu')
        so['loi'] = 'Sao lưu gặp lỗi lạ, chưa xóa bản nào ở bước bị lỗi. Báo người phụ trách phần mềm'
    so['hong_tu'] = so['loi'] and (so.get('hong_tu') or so['chay'])  # lúc bắt đầu hỏng liền, xong một lượt thì xóa
    ghi(SO, so)
    return 1 if so['loi'] else 0


if __name__ == '__main__':
    uu_tien.nhuong()
    os.umask(0o077)
    sys.exit(main(int(sys.argv[1]), int(sys.argv[2])))
