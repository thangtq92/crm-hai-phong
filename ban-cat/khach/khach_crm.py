#!/usr/bin/python3 -I
"""Quản trị khách thuê trên máy chủ, chạy quyền root. Bàn điều hành trong CRM chỉ gửi yêu cầu, tệp này kiểm lại từng mục rồi mới làm.
  khach-crm xu-ly        làm các yêu cầu đang chờ (khach-crm.path gọi)
  khach-crm cap-nhat     ghi lại tình trạng từng khách (5 phút một lần)
  khach-crm sao [mã]     sao lưu một khách hoặc mọi khách
  khach-crm mo-lai       mở lại mọi khách sau khi lên bản mới, lần lượt từng khách
Không có lệnh xóa dữ liệu: bỏ hẳn một khách phải làm tay, sau khi đã trả bản sao."""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request

sys.path.insert(0, (os.environ.get('KHACH_THU', '') if not hasattr(os, 'geteuid') or os.geteuid() else '') + '/usr/local/lib/crm-khach')
from khach_nen import CADDY, ETC, GIU, KHO, KQ, MA, MAU, RAM_CAN, SAO, THU, YC, Hong, cac_khach, cau_hinh, chay, doc, ghi, ghi_goi, giup, ket_qua, kiem, ram, sach_dem  # noqa: E402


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
    """Khung mẫu thuộc tài khoản crm, thư mục đích thuộc về khách. Đọc bằng tài khoản crm, ghi bằng tài khoản của khách: liên kết giả trong đó không lừa được quyền root."""
    d = f'{KHO}/{ma}/du_an/_mau'
    if THU:
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(MAU, d)
        return
    khach = ('/usr/sbin/runuser', '-u', f'kh-{ma}', '--')
    # tar mã 1: có tệp đổi đúng lúc đang đọc, hay gặp ngay sau khi lên bản mới. Làm lại một lần, vẫn 1 thì gói vẫn dùng được, chỉ cảnh báo. Mã 2 mới là hỏng
    for lan in range(2):
        goi = subprocess.run(['/usr/sbin/runuser', '-u', 'crm', '--', 'tar', '-cf', '-', '--exclude=__pycache__', '-C', MAU, '.'], stdout=subprocess.PIPE, check=False, timeout=60, cwd='/')
        if goi.returncode != 1 or lan:
            break
        time.sleep(2)
    if goi.returncode not in (0, 1) or not goi.stdout:
        raise Hong('không đọc được khung mẫu')
    if goi.returncode:
        print(f'CANH BAO: khách {ma}: khung mẫu có tệp đổi trong lúc chép, đã làm lại một lần, vẫn mở lại khách', flush=True)
    chay(*khach, 'rm', '-rf', d)
    chay(*khach, 'mkdir', '-p', '-m', '700', d)
    if subprocess.run([*khach, 'tar', '-xf', '-', '--no-same-owner', '--no-same-permissions', '-C', d], input=goi.stdout, timeout=60, cwd='/').returncode:
        raise Hong('không chép được khung mẫu')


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
        chay('install', '-d', '-m', '700', '-o', nguoi, '-g', nguoi, nha)
        chay('/usr/sbin/runuser', '-u', nguoi, '--', 'mkdir', '-p', '-m', '700', nha + '/du-lieu', nha + '/du_an')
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
    moi = g | {k: y[k] for k in ('ten', 'goi', 'so_nguoi', 'het_han', 'ten_goi', 'so_du_an', 'tinh_nang', 'linh_vuc') if k in y}
    ghi_goi(moi)
    if any(g.get(k) != moi.get(k) for k in ('ten', 'tinh_nang')) and doc(f"{KQ}/{y['ma']}.json").get('trang_thai') == 'chay':  # tên và danh sách màn chen vào giao diện lúc mở máy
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


def cac_ban(ma):
    """Tên các bản sao của một khách, cũ trước mới sau."""
    d = f'{SAO}/{ma}'
    return sorted(t for t in os.listdir(d) if re.fullmatch(re.escape(ma) + r'-\d{4}-\d\d-\d\d\.tgz', t)) if os.path.isdir(d) else []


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
    for cu in cac_ban(ma)[:-GIU]:
        os.remove(f'{d}/{cu}')
    ket_qua(ma, sao_luc=dt.datetime.now().isoformat(timespec='seconds'))


def sao(y):
    goi_cu(y)
    sao_mot(y['ma'])


def thu(y):
    """Thử khôi phục: bản sao gần nhất được mở, so và xóa ở chỗ tạm bằng tài khoản của khách (goi-du-lieu.py thu, luật so nằm ở đó). Kho đang chạy chỉ mở để đọc.
    Chỉ ghi ngày thử, đạt hay hỏng, số bảng. Máy trục trặc nên chưa thử được thì báo lỗi và giữ kết quả lần trước, không kết luận bản sao hỏng."""
    goi_cu(y)
    ma, ban = y['ma'], cac_ban(y['ma'])
    if not ban:
        raise Hong('khách này chưa có bản sao nào để thử')
    with open(f'{SAO}/{ma}/{ban[-1]}', 'rb') as f:
        try:
            r = json.loads(giup('kh-' + ma, 'thu', f'{KHO}/{ma}', str(int(os.fstat(f.fileno()).st_mtime)), vao=f))
            dat, bang, lech = r['dat'] is True, min(9999, int(r['bang'])), min(9999, int(r['lech']))
        except (ValueError, KeyError, TypeError):
            raise Hong('chưa thử khôi phục được, xem nhật ký khach-crm') from None
    vi = {'goi': 'gói không mở trọn', 'tep': 'tệp dữ liệu hỏng', 'thieu': 'thiếu tệp dữ liệu', 'lech': f'{lech} bảng lệch'}.get(r.get('vi'), '')
    print(f"{ma}: thử khôi phục {ban[-1]}: {'đạt' if dat else 'HỎNG, ' + vi}")
    ket_qua(ma, thu_luc=dt.datetime.now().isoformat(timespec='seconds'), thu_ban=ban[-1][-14:-4], thu_dat=dat, thu_bang=bang, thu_lech=lech)


def cap_nhat():
    for ma in cac_khach():
        try:
            k, o = doc(f'{KQ}/{ma}.json'), sach_dem(json.loads(giup('kh-' + ma, 'dem', f'{KHO}/{ma}')))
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
                                       'dia_trong': shutil.disk_usage(KHO).free, 'thu': True, 'luc': dt.datetime.now().isoformat(timespec='seconds')}), nhom='crm')


def xu_ly():
    for dong in giup('crm', 'lay', YC).splitlines():
        y = json.loads(dong)
        ma = y.get('ma') if isinstance(y, dict) and MA.fullmatch(str(y.get('ma'))) else ''
        try:
            s = kiem(y)
            {'tao': tao, 'sua': sua, 'link': link, 'khoa': khoa, 'mo': mo, 'sao': sao, 'thu': thu}[s['viec']](s)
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
