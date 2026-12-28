#!/usr/bin/python3 -I
"""Trông CRM từ bên ngoài: mỗi phút hỏi /healthz một lần, hỏng liên tiếp thì mở lại dịch vụ và ghi sổ.
CRM tự báo được khi còn sống; chương trình này lo lúc CRM treo, không tự báo nổi. Chạy bằng quyền root, không đọc dữ liệu khách.

  không trả lời (treo, tắt)       3 phút liền thì mở lại
  trả lời nhưng báo hỏng (503)    5 phút liền thì mở lại đúng một lần; vẫn hỏng thì thôi, vì mở lại không chữa được mà các dự án khác bị ngắt theo
  tối đa 3 lần mở lại một giờ
Mỗi ngày một lần đo giúp CRM những chỗ trên ổ đĩa mà CRM không có quyền đọc: chỉ lấy tổng số byte, không ghi tên tệp nào.
Không làm gì khi: đang đưa bản mới lên (khóa /run/crm-len.khoa), dịch vụ được tắt có chủ ý, hoặc vừa mở chưa đầy 2 phút."""
import datetime as dt
import http.client
import json
import os
import re
import subprocess
import sys

DICH_VU, CONG = 'crm', 8686
NOI = '/var/lib/crm-canh'
KHOA = '/run/crm-len.khoa'
CAN = {'im': 3, 'hong': 5}  # số phút liền
TOI_DA, GIO = 3, 3600
VUA_MO = 120  # giây
GIU = 100  # số dòng sổ
NOI_DO = {'nhat_ky': '/var/log', 'demo': '/var/lib/crm-demo', 'khach': '/var/lib/crm-khach', 'goi': '/var/cache/apt', 'sao_may': '/var/backups', 'quay_lai': '/root'}  # khóa khớp trung_tam/may_o_dau.py


def quyet(tt, thay, bay, chay='active', tuoi=9999, khoa=False):
    """(việc, trạng thái mới). thay: 'tot' | 'im' | 'hong'. việc: '' | 'mo_lai' | 'het_luot'. bay: giây. Không đụng máy, để kiểm được."""
    tt = {'im': 0, 'hong': 0, 'da_thu': False, 'da_bao': False, 'lan': [], **tt}
    tt['lan'] = [t for t in tt['lan'] if bay - t < GIO]
    if khoa or chay == 'inactive':  # đang lên bản, hoặc có người tắt chủ ý
        return '', {**tt, 'im': 0, 'hong': 0}
    if thay == 'tot':
        return '', {**tt, 'im': 0, 'hong': 0, 'da_thu': False, 'da_bao': False}
    if chay == 'active' and tuoi < VUA_MO:  # dự án còn đang bật
        return '', tt
    tt = {**tt, 'im': tt['im'] + 1 if thay == 'im' else 0, 'hong': tt['hong'] + 1 if thay == 'hong' else 0}
    if tt[thay] < CAN[thay] or thay == 'hong' and tt['da_thu']:
        return '', tt
    if len(tt['lan']) >= TOI_DA:
        return ('' if tt['da_bao'] else 'het_luot'), {**tt, 'da_bao': True}
    return 'mo_lai', {**tt, 'im': 0, 'hong': 0, 'da_thu': tt['da_thu'] or thay == 'hong', 'lan': [*tt['lan'], bay]}


def hoi(cong=CONG, cho=10):
    """Hỏi hai lần, một lần tốt là tốt."""
    kq = 'im'
    for _ in range(2):
        c = http.client.HTTPConnection('127.0.0.1', cong, timeout=cho)
        try:
            c.request('GET', '/healthz')
            r = c.getresponse()
            r.read(500)
            if r.status == 200:
                return 'tot'
            kq = 'hong'
        except (OSError, http.client.HTTPException):
            pass
        finally:
            c.close()
    return kq


def _lenh(*a, cho=20):
    return subprocess.run(a, capture_output=True, text=True, timeout=cho).stdout.strip()


def dich_vu():
    """(tình trạng, số giây từ lần mở gần nhất, mã tiến trình)"""
    d = dict(x.split('=', 1) for x in _lenh('systemctl', 'show', DICH_VU, '-p', 'ActiveState', '-p', 'ActiveEnterTimestampMonotonic', '-p', 'MainPID').splitlines() if '=' in x)
    with open('/proc/uptime') as f:
        nay = float(f.read().split()[0])
    return d.get('ActiveState', ''), nay - int(d.get('ActiveEnterTimestampMonotonic') or 0) / 1e6, int(d.get('MainPID') or 0)


def dau_hieu(pid):
    """Vài con số lúc hỏng để biết vì sao. Không lấy nhật ký vì có thể lẫn dữ liệu khách."""
    try:
        with open(f'/proc/{pid}/status') as f:
            s = f.read()
        with open(f'/proc/{pid}/limits') as f:
            tran = re.search(r'Max open files\s+(\S+)', f.read())[1]
        ram, luong = int(re.search(r'VmRSS:\s+(\d+)', s)[1]) // 1024, re.search(r'Threads:\s+(\d+)', s)[1]
        return f"Lúc hỏng: {len(os.listdir(f'/proc/{pid}/fd'))} trong {tran} tệp mở, {ram} MB bộ nhớ, {luong} luồng."
    except (OSError, TypeError):
        return 'Lúc hỏng tiến trình đã tắt.'


def doc():
    try:
        with open(NOI + '/tinh-trang.json', encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def nang(noi):
    """Số byte thật sự chiếm trên ổ của một thư mục. Hai tên cùng một tệp tính một lần."""
    tong, da = 0, set()
    for g, _, f in os.walk(noi):
        for t in f:
            try:
                s = os.lstat(os.path.join(g, t))
            except OSError:
                continue
            if (s.st_dev, s.st_ino) not in da:
                da.add((s.st_dev, s.st_ino))
                tong += getattr(s, 'st_blocks', (s.st_size + 511) // 512) * 512
    return tong


def do_dia(cu, nay=None):
    """{luc, o: {khóa: byte}}. Chưa sang ngày mới thì giữ số cũ."""
    nay = (nay or dt.datetime.now()).isoformat(timespec='seconds')
    if isinstance(cu, dict) and str(cu.get('luc'))[:10] == nay[:10]:
        return cu
    return {'luc': nay, 'o': {k: nang(n) for k, n in NOI_DO.items()}}


def ghi(tt, so, dia=None):
    t = NOI + '/.tam'
    with open(t, 'w', encoding='utf-8') as f:
        json.dump({'luc': dt.datetime.now().isoformat(timespec='seconds'), 'tt': tt, 'so': so[-GIU:], 'dia': dia if dia is not None else doc().get('dia') or {}}, f, ensure_ascii=False)
    os.chmod(t, 0o644)  # thư mục chỉ cho crm vào
    os.replace(t, NOI + '/tinh-trang.json')


def mot_vong(khoa):
    import fcntl
    try:
        fcntl.flock(khoa, fcntl.LOCK_EX | fcntl.LOCK_NB)  # giữ tới hết vòng: đang mở lại thì gói mới phải chờ, không chen nhau
        dang_len = False
    except BlockingIOError:
        dang_len = True
    d = doc()
    so = d.get('so') if isinstance(d.get('so'), list) else []
    chay, tuoi, pid = dich_vu()
    thay = 'tot' if dang_len or chay == 'inactive' else hoi()
    viec, tt = quyet(d.get('tt') or {}, thay, int(dt.datetime.now().timestamp()), chay, tuoi, dang_len)
    if viec:
        vi = {'im': 'CRM không trả lời', 'hong': 'CRM trả lời nhưng báo có phần đang hỏng'}[thay] + f' {CAN[thay]} phút liền. ' + dau_hieu(pid)
        dong = {'luc': dt.datetime.now().isoformat(timespec='seconds'), 'viec': 'CRM vừa được tự mở lại', 'vi': vi}
        if viec == 'mo_lai':
            ghi(tt, [*so, dong])  # ghi trước, lỡ lệnh dưới treo thì vẫn tính một lần
            _lenh('systemctl', 'reset-failed', DICH_VU)
            _lenh('systemctl', 'restart', DICH_VU, cho=120)
        else:
            dong |= {'viec': f'CRM vẫn hỏng sau {TOI_DA} lần tự mở lại', 'vi': vi + ' Đã dừng tự mở lại, cần người xem ngay.'}
        so = [*so, dong]
        print(dong['viec'] + ': ' + dong['vi'])
    ghi(tt, so)
    if thay == 'tot' and not dang_len:  # máy đang ổn mới đo
        ghi(tt, so, do_dia(d.get('dia')))


if __name__ == '__main__':
    with open(KHOA, 'a') as k:
        mot_vong(k)
    sys.exit(0)
