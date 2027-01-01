"""Phần nền của khach-crm: đường dẫn, chạy lệnh, đọc ghi tệp, kiểm yêu cầu. Cài ở /usr/local/lib/crm-khach, chỉ root ghi được."""
import datetime as dt
import importlib.util
import json
import math
import os
import re
import secrets
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')
THU = os.environ.get('KHACH_THU', '') if not hasattr(os, 'geteuid') or os.geteuid() else ''  # bài kiểm: mọi đường dẫn nằm trong thư mục này, lệnh hệ thống chỉ ghi lại. Quyền root thì bỏ qua
P = lambda d: THU + d
ETC, KHO, SAO, CADDY, MA_NGUON = P('/etc/crm-khach'), P('/var/lib/crm-khach'), P('/var/backups/crm-khach'), P('/etc/caddy/khach'), P('/opt/crm-hai-phong')
KQ, YC, MAU, GIUP = KHO + '/_ket-qua', P('/var/lib/crm-hai-phong/khach/yeu-cau'), P('/var/lib/crm-hai-phong/du_an/_mau'), P('/usr/local/lib/crm-khach/goi-du-lieu.py')
MA = re.compile(r'[a-z](?:[a-z0-9]|-(?!-)){0,22}[a-z0-9]')
DANH_RIENG = {'www', 'crm', 'demo', 'demo-crm', 'mail', 'email', 'webmail', 'ftp', 'smtp', 'imap', 'pop', 'ns1', 'ns2', 'mx', 'api', 'admin', 'root', 'cpanel', 'autodiscover', 'huong-dan', 'docs', 'vps', 'crm-demo'}
RAM_CAN, GIU = 300, 14  # MB còn trống mới nhận khách mới; số bản sao mỗi khách


class Hong(Exception):
    pass


def chay(*lenh, loi=True, vao=None, **k):
    """Không qua shell. Bài kiểm chỉ ghi lại lệnh."""
    if THU:
        with open(P('/lenh.txt'), 'a', encoding='utf-8') as f:
            f.write(' '.join(lenh) + '\n')
        if os.environ.get('KHACH_HONG') and os.environ['KHACH_HONG'] in ' '.join(lenh):
            raise Hong('lệnh thử hỏng')
        return ''
    r = subprocess.run(lenh, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120, **k)
    if r.returncode and loi:
        raise Hong(f"{os.path.basename(lenh[0])}: {(r.stderr or r.stdout).strip()[-300:]}")
    return r.stdout


def giup(nguoi, *lenh, ra=subprocess.PIPE, vao=None):
    """Chạy goi-du-lieu.py bằng tài khoản của chủ tệp."""
    truoc = [] if THU else ['/usr/sbin/runuser', '-u', nguoi, '--']
    r = subprocess.run([*truoc, sys.executable, '-I', '-X', 'utf8', GIUP, *lenh], stdin=vao, stdout=ra, stderr=subprocess.PIPE, timeout=900, cwd=P('/') if THU else '/')
    if r.returncode:
        raise Hong(r.stderr.decode('utf-8', 'replace').strip()[-300:] or 'không đọc được dữ liệu')
    return r.stdout.decode('utf-8') if ra is subprocess.PIPE else ''


def doc(tep):
    try:
        with open(tep, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ghi(tep, chu, quyen=0o640, nhom='root'):
    tam = f'{tep}.{secrets.token_hex(4)}.tam'
    fd = os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
        f.write(chu)
    chay('chown', 'root:' + nhom, tam)
    os.chmod(tam, quyen)
    os.replace(tam, tep)


def ghi_goi(g):
    ghi(f"{ETC}/{g['ma']}.json", json.dumps(g, ensure_ascii=False), nhom='kh-' + g['ma'])


def ket_qua(ma, **o):
    """Ghi cho Bàn điều hành đọc. Chỉ có số đếm, không có dữ liệu của khách."""
    ghi(f'{KQ}/{ma}.json', json.dumps(doc(f'{KQ}/{ma}.json') | {'luc': dt.datetime.now().isoformat(timespec='seconds')} | o, ensure_ascii=False), nhom='crm')


def _dem(v, max_=10**15):
    return v if type(v) is int and 0 <= v <= max_ else None


def _ngay(v, trong=False):
    return v if isinstance(v, str) and (re.fullmatch(r'\d{4}-\d\d-\d\d', v) or trong and not v) else None


def sach_dem(o):
    """Danh sách trắng bên ghi: số đếm của một khách chỉ gồm số, ngày và tiền. Ô lạ bị bỏ, ô thiếu hay sai dạng thành None (Bàn điều hành hiện Chưa có số).
    Số lấy từ dữ liệu khách tự ghi nên không tin dạng của nó."""
    if not isinstance(o, dict) or _dem(o.get('nguoi')) is None or _dem(o.get('byte')) is None:
        raise Hong('số đếm của khách không đúng dạng')
    a = o.get('ai') if isinstance(o.get('ai'), dict) else {}
    ai = {k: _dem(a.get(k)) for k in ('lan', 'vao', 'ra', 'thieu', 'hong', 'pt', 'ngay_80')} | {'ngay': _ngay(a.get('ngay'))}
    usd = a.get('usd')
    ai['usd'] = round(float(usd), 4) if type(usd) in (int, float) and math.isfinite(usd) and 0 <= usd < 10**7 else None
    return {'nguoi': o['nguoi'], 'byte': o['byte'], 'lan_dung': _ngay(o.get('lan_dung'), True), 'dung_7': _dem(o.get('dung_7')), 'ai': None if None in ai.values() else ai}


def cac_khach():
    return sorted(t[:-5] for t in os.listdir(ETC) if t.endswith('.json') and t != 'may-chu.json' and MA.fullmatch(t[:-5]))


# ---------- Kiểm yêu cầu ----------
def kiem(y):
    """Trả bản sạch của yêu cầu. Không tin gì trong tệp: CRM có bị chiếm thì cũng chỉ làm được các việc hẹp này."""
    if not isinstance(y, dict) or not re.fullmatch(r'\d{14}-[0-9a-f]{8}', str(y.get('yc'))) or not MA.fullmatch(str(y.get('ma'))) or y['ma'] in DANH_RIENG:
        raise Hong('yêu cầu không đúng dạng')
    if y.get('viec') not in ('tao', 'sua', 'link', 'khoa', 'mo', 'sao', 'thu'):
        raise Hong('việc không đúng')
    s = importlib.util.spec_from_file_location('nhan', MA_NGUON + '/loi/crm/nhan.py')
    nhan = importlib.util.module_from_spec(s)
    s.loader.exec_module(nhan)
    if not isinstance(y.get('ten'), str) or not nhan.HOP_LE.fullmatch(y['ten']):
        raise Hong('tên công ty có ký tự không dùng được')
    if y.get('mien') not in [f"{y['ma']}.{d}" for d in cau_hinh()['duoi']]:
        raise Hong('tên miền không nằm trong danh sách được phép')
    if type(y.get('so_nguoi')) is not int or not 1 <= y['so_nguoi'] <= 500 or not re.fullmatch(r'[a-z][a-z0-9_]{1,23}', str(y.get('goi'))):
        raise Hong('gói không đúng')
    them = {k: y[k] for k in ('ten_goi', 'so_du_an', 'tinh_nang', 'linh_vuc') if k in y}  # bản CRM cũ chưa gửi các mục này thì giữ như trước
    if ('ten_goi' in them and not (isinstance(them['ten_goi'], str) and nhan.HOP_LE.fullmatch(them['ten_goi']))
            or 'so_du_an' in them and not (type(them['so_du_an']) is int and 1 <= them['so_du_an'] <= 50)
            or 'tinh_nang' in them and not (isinstance(them['tinh_nang'], list) and len(them['tinh_nang']) <= 40 and all(isinstance(t, str) and re.fullmatch(r'[a-z][a-z0-9-]{1,29}', t) for t in them['tinh_nang']))
            or 'linh_vuc' in them and not (isinstance(them['linh_vuc'], str) and re.fullmatch(r'[a-z_]{0,24}', them['linh_vuc']))):
        raise Hong('nội dung gói không đúng')
    try:
        het = dt.date.fromisoformat(str(y.get('het_han'))).isoformat()
    except ValueError:
        raise Hong('ngày hết hạn không đúng') from None
    kq = {k: y[k] for k in ('yc', 'viec', 'ma', 'ten', 'mien', 'goi', 'so_nguoi')} | {'het_han': het} | them
    if y['viec'] in ('tao', 'link'):
        if not re.fullmatch(r'[0-9a-f]{64}', str(y.get('bam'))) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d', str(y.get('bam_het'))):
            raise Hong('link kích hoạt không đúng')
        kq['kich_hoat'] = {'bam': y['bam'], 'het': y['bam_het']}
    return kq


def cau_hinh():
    c = doc(ETC + '/may-chu.json')
    if not c.get('ip') or not c.get('duoi'):
        raise Hong('chưa có /etc/crm-khach/may-chu.json')
    return c


def ram():
    if THU:
        return int(os.environ.get('KHACH_RAM') or 800)
    with open('/proc/meminfo') as f:
        return next(int(d.split()[1]) // 1024 for d in f if d.startswith('MemAvailable'))
