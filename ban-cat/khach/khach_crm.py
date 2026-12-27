#!/usr/bin/python3 -I
"""Quản trị khách thuê trên máy chủ, chạy quyền root. Bàn điều hành trong CRM chỉ gửi yêu cầu, tệp này kiểm lại từng mục rồi mới làm.
  khach-crm xu-ly        làm các yêu cầu đang chờ (khach-crm.path gọi)
  khach-crm cap-nhat     ghi lại tình trạng từng khách (5 phút một lần)
  khach-crm sao [mã]     sao lưu một khách hoặc mọi khách
  khach-crm mo-lai       mở lại mọi khách sau khi lên bản mới, lần lượt từng khách
Không có lệnh xóa dữ liệu: bỏ hẳn một khách phải làm tay, sau khi đã trả bản sao."""
import datetime as dt
import importlib.util
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request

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


def giup(nguoi, *lenh, ra=subprocess.PIPE):
    """Chạy goi-du-lieu.py bằng tài khoản của chủ tệp."""
    truoc = [] if THU else ['/usr/sbin/runuser', '-u', nguoi, '--']
    r = subprocess.run([*truoc, sys.executable, '-I', '-X', 'utf8', GIUP, *lenh], stdout=ra, stderr=subprocess.PIPE, timeout=900, cwd=P('/') if THU else '/')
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


def cac_khach():
    return sorted(t[:-5] for t in os.listdir(ETC) if t.endswith('.json') and t != 'may-chu.json' and MA.fullmatch(t[:-5]))


# ---------- Kiểm yêu cầu ----------
def kiem(y):
    """Trả bản sạch của yêu cầu. Không tin gì trong tệp: CRM có bị chiếm thì cũng chỉ làm được các việc hẹp này."""
    if not isinstance(y, dict) or not re.fullmatch(r'\d{14}-[0-9a-f]{8}', str(y.get('yc'))) or not MA.fullmatch(str(y.get('ma'))) or y['ma'] in DANH_RIENG:
        raise Hong('yêu cầu không đúng dạng')
    if y.get('viec') not in ('tao', 'sua', 'link', 'khoa', 'mo', 'sao'):
        raise Hong('việc không đúng')
    s = importlib.util.spec_from_file_location('nhan', MA_NGUON + '/loi/crm/nhan.py')
    nhan = importlib.util.module_from_spec(s)
    s.loader.exec_module(nhan)
    if not isinstance(y.get('ten'), str) or not nhan.HOP_LE.fullmatch(y['ten']):
        raise Hong('tên công ty có ký tự không dùng được')
    if y.get('mien') not in [f"{y['ma']}.{d}" for d in cau_hinh()['duoi']]:
        raise Hong('tên miền không nằm trong danh sách được phép')
    if type(y.get('so_nguoi')) is not int or not 1 <= y['so_nguoi'] <= 500 or y.get('goi') not in ('dung_thu', 'thang', 'nam'):
        raise Hong('gói không đúng')
    try:
        het = dt.date.fromisoformat(str(y.get('het_han'))).isoformat()
    except ValueError:
        raise Hong('ngày hết hạn không đúng') from None
    kq = {k: y[k] for k in ('yc', 'viec', 'ma', 'ten', 'mien', 'goi', 'so_nguoi')} | {'het_han': het}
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


# ---------- Dịch vụ, trang web ----------
def cong(ma):
    m = re.search(r'HP_PORT=(\d+)', open(f'{ETC}/{ma}.env', encoding='utf-8').read()) if os.path.isfile(f'{ETC}/{ma}.env') else None
    return int(m[1]) if m else 0


def song(ma, giay=40):
    if THU:
        return True
    het = time.monotonic() + giay
    while time.monotonic() < het:
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{cong(ma)}/healthz', timeout=5) as r:
                chu = r.read(500)
        except urllib.error.HTTPError as e:
            chu = e.read(500)  # 503: đã mở, đang soát dữ liệu
        except OSError:
            chu = b'{}'
        try:
            if json.loads(chu).get('khach') == ma:
                return True
        except ValueError:
            pass
        time.sleep(.5)
    return False


def web(g, mo=True):
    """Ghi khai báo web của khách, thử trước khi nạp. Hỏng thì trả lại bản cũ để không kéo theo trang khác."""
    tep = f"{CADDY}/{g['ma']}.caddy"
    cu = open(tep, encoding='utf-8').read() if os.path.isfile(tep) else None
    than = f"""	reverse_proxy 127.0.0.1:{cong(g['ma'])} {{
		transport http {{
			response_header_timeout 130s
		}}
	}}""" if mo else """	header Content-Type "text/plain; charset=utf-8"
	respond "Phần mềm đang tạm khóa. Dữ liệu vẫn được giữ nguyên, hãy liên hệ đơn vị cung cấp để mở lại." 503"""
    ghi(tep, f"""{g['mien']} {{
	encode gzip
	request_body {{
		max_size 13MB
	}}
	header Strict-Transport-Security "max-age=15552000"
	header X-Robots-Tag "noindex, nofollow"
{than}
}}
""", 0o644)
    try:
        chay('/usr/sbin/runuser', '-u', 'caddy', '--', 'env', 'HOME=/var/lib/caddy', '/usr/local/bin/caddy', 'validate', '--adapter', 'caddyfile', '--config', '/etc/caddy/Caddyfile')
        chay('systemctl', 'reload', 'caddy-crm')
    except Hong:
        if cu is None:
            os.remove(tep)
        else:
            ghi(tep, cu, 0o644)
        raise


def chep_mau(ma):
    d, tam = f'{KHO}/{ma}/du_an/_mau', f'{ETC}/.mau-{ma}'
    shutil.rmtree(tam, ignore_errors=True)
    shutil.copytree(MAU, tam)
    nguoi = f'kh-{ma}'
    chay('chown', '-R', f'{nguoi}:{nguoi}', tam)
    chay('chmod', '-R', 'u=rwX,go=', tam)
    if THU:
        shutil.rmtree(d, ignore_errors=True)
        shutil.move(tam, d)
    else:  # thư mục đích thuộc về khách: xóa và chép vào bằng tài khoản của khách
        chay('/usr/sbin/runuser', '-u', nguoi, '--', 'rm', '-rf', d)
        chay('mv', '-T', tam, d)


# ---------- Các việc ----------
def tao(y):
    ma, nguoi, nha = y['ma'], 'kh-' + y['ma'], f"{KHO}/{y['ma']}"
    if doc(f'{KQ}/{ma}.json').get('trang_thai') not in (None, 'hong'):
        raise Hong('khách này đã khởi tạo rồi')
    if ram() < RAM_CAN:
        raise Hong(f'máy chủ chỉ còn trống {ram()} MB bộ nhớ, cần nâng máy trước khi nhận khách mới')
    try:
        if THU or not chay('getent', 'passwd', nguoi, loi=False):
            chay('useradd', '--system', '--user-group', '--no-create-home', '--home-dir', nha, '--shell', '/usr/sbin/nologin', nguoi)
        os.makedirs(nha, exist_ok=True)
        chay('install', '-d', '-m', '700', '-o', nguoi, '-g', nguoi, nha, nha + '/du-lieu', nha + '/du_an')
        if THU:
            os.makedirs(nha + '/du_an', exist_ok=True)
        chep_mau(ma)
        if not cong(ma):
            dung = {cong(k) for k in (t[:-4] for t in os.listdir(ETC) if t.endswith('.env'))}
            ghi(f'{ETC}/{ma}.env', f"HP_PORT={next(c for c in range(8801, 8999) if c not in dung)}\n")
        ghi_goi({k: v for k, v in y.items() if k not in ('yc', 'viec')})
        chay('systemctl', 'enable', f'crm-khach@{ma}')
        chay('systemctl', 'restart', f'crm-khach@{ma}')
        if not song(ma):
            raise Hong('phần mềm của khách không mở được')
        web(y)
    except (Hong, OSError, StopIteration, subprocess.TimeoutExpired):
        if doc(f'{ETC}/{ma}.json'):  # dừng lại, giữ nguyên dữ liệu để xem và làm lại
            chay('systemctl', 'disable', '--now', f'crm-khach@{ma}', loi=False)
        raise
    ket_qua(ma, trang_thai='chay', loi='', kich_hoat=False)
    sao_mot(ma)


def goi_cu(y):
    g = doc(f"{ETC}/{y['ma']}.json")
    if not g:
        raise Hong('khách này chưa khởi tạo')
    return g


def sua(y):
    g = goi_cu(y)
    moi = g | {k: y[k] for k in ('ten', 'goi', 'so_nguoi', 'het_han')}
    ghi_goi(moi)
    if g['ten'] != moi['ten'] and doc(f"{KQ}/{y['ma']}.json").get('trang_thai') == 'chay':  # tên chen vào giao diện lúc mở máy
        chay('systemctl', 'restart', f"crm-khach@{y['ma']}")
        if not song(y['ma']):
            raise Hong('đã lưu nhưng phần mềm của khách chưa mở lại được')


def link(y):
    ghi_goi(goi_cu(y) | {'kich_hoat': y['kich_hoat']})


def khoa(y):
    web(goi_cu(y), mo=False)
    chay('systemctl', 'disable', '--now', f"crm-khach@{y['ma']}")
    ket_qua(y['ma'], trang_thai='khoa')


def mo(y):
    g = goi_cu(y)
    chay('systemctl', 'enable', '--now', f"crm-khach@{y['ma']}")
    if not song(y['ma']):
        raise Hong('phần mềm của khách không mở được')
    web(g)
    ket_qua(y['ma'], trang_thai='chay', loi='')


def sao_mot(ma):
    d = f'{SAO}/{ma}'
    os.makedirs(d, mode=0o700, exist_ok=True)
    tep, tam = f'{d}/{ma}-{dt.date.today()}.tgz', f'{d}/.tam'
    with open(tam, 'wb') as f:
        giup('kh-' + ma, 'sao', f'{KHO}/{ma}', ra=f)
    with tarfile.open(tam) as t:  # đọc lại cả gói: thiếu tệp cuối là gói ghi dở
        if 'KIEM.json' not in t.getnames():
            raise Hong('bản sao lưu ghi dở')
    os.chmod(tam, 0o600)
    os.replace(tam, tep)
    for cu in sorted(t for t in os.listdir(d) if re.fullmatch(re.escape(ma) + r'-\d{4}-\d\d-\d\d\.tgz', t))[:-GIU]:
        os.remove(f'{d}/{cu}')
    ket_qua(ma, sao_luc=dt.datetime.now().isoformat(timespec='seconds'))


def sao(y):
    goi_cu(y)
    sao_mot(y['ma'])


def cap_nhat():
    for ma in cac_khach():
        try:
            k, o = doc(f'{KQ}/{ma}.json'), json.loads(giup('kh-' + ma, 'dem', f'{KHO}/{ma}'))
            o['kich_hoat'] = o['nguoi'] > 0 or bool(k.get('kich_hoat'))
            if k.get('trang_thai') in ('chay', 'dung'):
                o['trang_thai'] = 'chay' if THU or chay('systemctl', 'is-active', f'crm-khach@{ma}', loi=False).strip() == 'active' else 'dung'
            m = chay('systemctl', 'show', '-P', 'MemoryCurrent', f'crm-khach@{ma}', loi=False).strip()
            o['ram'] = int(m) if m.isdecimal() and len(m) < 15 else 0
            ket_qua(ma, **o)
        except (Hong, OSError, ValueError, subprocess.TimeoutExpired) as e:
            print(f'{ma}: {e}', file=sys.stderr)
    c, r = cau_hinh(), ram()
    ghi(f'{KQ}/_may.json', json.dumps({'ip': c['ip'], 'duoi': c['duoi'], 'ram_trong': r, 'nhan_them': max(0, (r - RAM_CAN) // 180 + 1) if r >= RAM_CAN else 0,
                                       'dia_trong': shutil.disk_usage(KHO).free, 'luc': dt.datetime.now().isoformat(timespec='seconds')}), nhom='crm')


def xu_ly():
    for dong in giup('crm', 'lay', YC).splitlines():
        y = json.loads(dong)
        ma = y.get('ma') if isinstance(y, dict) and MA.fullmatch(str(y.get('ma'))) else ''
        try:
            s = kiem(y)
            {'tao': tao, 'sua': sua, 'link': link, 'khoa': khoa, 'mo': mo, 'sao': sao}[s['viec']](s)
            ket_qua(ma, yc=s['yc'], loi='')
            print(f"{ma}: {s['viec']} xong")
        except (Hong, OSError, StopIteration, subprocess.TimeoutExpired) as e:
            print(f'{ma or "?"}: {e}', file=sys.stderr)
            if ma:
                cu = doc(f'{KQ}/{ma}.json').get('trang_thai')
                chu = str(e) if isinstance(e, Hong) else 'lỗi trên máy chủ, xem nhật ký khach-crm'
                ket_qua(ma, yc=str(y.get('yc'))[:40], loi=chu[:300], **({'trang_thai': 'hong'} if cu in (None, 'hong') else {}))
    cap_nhat()


def mo_lai():
    hong = 0
    for ma in cac_khach():
        if doc(f'{KQ}/{ma}.json').get('trang_thai') not in ('chay', 'dung'):
            continue
        try:
            chep_mau(ma)
            chay('systemctl', 'restart', f'crm-khach@{ma}')
            tot = song(ma)
        except (Hong, OSError, subprocess.TimeoutExpired) as e:
            tot = False
            print(f'{ma}: {e}', file=sys.stderr)
        hong += not tot
        print(f"khách {ma}: {'đã mở lại' if tot else 'KHÔNG MỞ ĐƯỢC'}")
    cap_nhat()
    return hong


def sao_het(ds):
    hong = 0
    for ma in ds:
        try:
            sao_mot(ma)
            print('ok', ma)
        except (Hong, OSError, tarfile.TarError, subprocess.TimeoutExpired) as e:
            hong += 1
            print(f'{ma}: {e}', file=sys.stderr)
            ket_qua(ma, loi='Sao lưu gần nhất chưa được, xem nhật ký khach-crm')
    return hong


def main():
    viec, con = (sys.argv + [''])[1], sys.argv[2:]
    if viec not in ('xu-ly', 'cap-nhat', 'sao', 'mo-lai') or any(c not in cac_khach() for c in con):
        raise SystemExit(__doc__)
    if not THU:
        import fcntl
        k = open('/run/khach-crm.khoa', 'w')
        fcntl.flock(k, fcntl.LOCK_EX)  # mỗi lúc một việc
    raise SystemExit({'xu-ly': xu_ly, 'cap-nhat': cap_nhat, 'mo-lai': mo_lai, 'sao': lambda: sao_het(con or cac_khach())}[viec]() or 0)


if __name__ == '__main__':
    main()
