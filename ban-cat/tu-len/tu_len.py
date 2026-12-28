#!/usr/bin/env python3
"""Máy chủ tự lấy bản mới từ GitHub và đổi bản: chủ dự án bấm duyệt trong CRM, hoặc tự lên khi chủ dự án đã bật. Cài bằng cai.sh, chạy bằng quyền root.
  tu-len-crm xem     hẹn giờ gọi: lấy mã mới, soi xem bản nào đủ điều kiện, ghi tình trạng cho CRM đọc. Đang bật tự đưa lên thì đưa lên luôn
  tu-len-crm lam     có tệp yêu cầu là chạy: kiểm lại từ đầu, đóng gói, gọi len.sh hoặc quay-lai.sh
CRM (quyền crm) chỉ được ghi yêu cầu. Chương trình này không tin yêu cầu: bản phải nằm trong main trên GitHub, đã kiểm đạt, mới hơn bản đang chạy.
Chương trình chạy bằng quyền root (tệp này, len.sh, quay-lai.sh, sao-luu-crm) chỉ dùng bản ĐÃ CÀI, không bao giờ lấy từ mã vừa tải: ghi được vào kho mã không có nghĩa là chiếm được máy chủ."""
import datetime as dt
import fcntl
import fnmatch
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

from tl_chung import CAI, CHAY, HEX, KHONG_MANG, LICH_SU, MA, NHA, RA, TAM, THU, TU, YC, Dung, chu, doc, git, khoe, kiem_ban, lay, ma_ban, moi_nhat, tinh_trang, tu_het


def xem():
    cu, truoc = ma_ban(), ma_ban(CHAY + '.truoc')
    try:
        lay()
        ma, cho = moi_nhat(cu)
        moi, vuong = None, ''
        if ma:
            try:
                k = kiem_ban(ma, cu)
                moi = dict(ma=ma, so=k['so'], tom=k['tom'], ghi=k['ghi'], bo=k['kiem']['bo'], phep=k['kiem'].get('phep', 0), kiem_luc=str(k['kiem'].get('luc', ''))[:19], hoi=k['hoi'],
                           sua=chu('log', '--no-merges', '--format=%s', '-n', '60', f'{cu}..{ma}', '--', *MA, 'huong-dan').splitlines())
            except Dung as e:
                vuong = str(e)
        tinh_trang(dang=cu, truoc=truoc, moi=moi, vuong=vuong, dang_kiem=cho, loi='', tu=os.path.exists(TU), tu_het=tu_het(), xem_luc=dt.datetime.now().isoformat(timespec='seconds'))
    except (Dung, subprocess.TimeoutExpired) as e:
        tinh_trang(dang=cu, truoc=truoc, tu=os.path.exists(TU), tu_het=tu_het(), loi=str(e) if isinstance(e, Dung) else 'GitHub trả lời quá chậm')


# ---------- Đóng gói, đổi bản ----------
def dung_huong_dan(ma, noi):
    """Trả gói tar các trang hướng dẫn. Dựng bằng mã trong kho nên chạy bằng người dùng nobody, không phải root."""
    with tarfile.open(fileobj=io.BytesIO(git('archive', ma))) as t:
        t.extractall(noi + '/ma', filter='data')
    os.mkdir(noi + '/hd')
    lenh = [sys.executable, '-X', 'utf8', '-B', noi + '/ma/huong-dan/dung.py', 'goi', noi + '/hd/ra']
    quyen = [] if THU else ['runuser', '-u', 'nobody', '--']
    if not THU:
        shutil.chown(noi + '/hd', 'nobody')
    r = subprocess.run([*quyen, *lenh], capture_output=True, timeout=300, cwd=noi + '/ma', env={'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'PYTHONUTF8': '1', 'LANG': 'C.UTF-8', 'TZ': 'Asia/Ho_Chi_Minh', 'HOME': '/nonexistent'})
    if r.returncode:
        print((r.stdout + r.stderr).decode('utf-8', 'replace')[-1500:], file=sys.stderr)
        raise Dung('Chưa dựng được trang hướng dẫn, chưa đổi gì')
    # Gom tệp cũng bằng nobody: root không mở tệp nào do mã trong kho dựng ra, nên không bị liên kết dẫn đi đọc tệp khác
    return subprocess.run([*quyen, 'tar', '-C', noi + '/hd/ra', '-cf', '-', '.'], capture_output=True, timeout=120, check=True).stdout


def dong_goi(ma, kq, goi):
    noi = tempfile.mkdtemp(dir=TAM)
    os.chmod(noi, 0o755)
    try:
        hd, dau = dung_huong_dan(ma, noi), 'trung_tam/web/huong-dan/'
        with tarfile.open(fileobj=io.BytesIO(git('archive', ma, '--', *MA))) as vao, tarfile.open(goi, 'w:gz') as ra:
            for m in vao:
                if m.name.startswith(dau) or m.isfile() and any(fnmatch.fnmatch('/' + m.name, k) for k in KHONG_MANG) or not (m.isfile() or m.isdir()):
                    continue
                if m.name == 'trung_tam/thu-tan-cong.json' and isinstance(kq.get('tan_cong'), dict):
                    b = json.dumps(kq['tan_cong'], ensure_ascii=False).encode()
                    m.size = len(b)
                    ra.addfile(m, io.BytesIO(b))
                else:
                    ra.addfile(m, vao.extractfile(m) if m.isfile() else None)
            with tarfile.open(fileobj=io.BytesIO(hd)) as t:
                for m in t:
                    if m.isfile() and '..' not in m.name.split('/'):
                        f = t.extractfile(m)
                        ra.addfile(m.replace(name=dau + m.name.removeprefix('./')), f)
    finally:
        shutil.rmtree(noi, ignore_errors=True)


def goi_kich_ban(tep, bien, *ts):
    """Chạy len.sh, quay-lai.sh. Chữ in ra đi vào tệp. Trả (mã thoát, [cảnh báo])."""
    p = f'{NHA}/nhat-ky-{dt.datetime.now():%Y%m%d-%H%M%S}.txt'
    with open(p, 'w', encoding='utf-8') as f:
        k = subprocess.run(['bash', f'{CAI}/{tep}', *ts], stdout=f, stderr=subprocess.STDOUT, env={**os.environ, **bien}, timeout=2400).returncode
    for c in sorted(x for x in os.listdir(NHA) if x.startswith('nhat-ky-'))[:-20]:
        os.remove(f'{NHA}/{c}')
    with open(p, encoding='utf-8', errors='replace') as f:
        return k, [x.strip()[:300] for x in f if x.startswith('CANH BAO')]


def cho_ban(ma, giay=150):
    """Không tin mã thoát của kịch bản: hỏi máy đang ở bản nào và có khỏe không."""
    for _ in range(giay // 3):
        if ma_ban() == ma and khoe():
            return True
        time.sleep(3 if not THU else .05)
    return False


def ghi_lich_su(sua):
    with open(LICH_SU, encoding='utf-8') as f:
        cu = f.read()
    moi = sua(cu)
    p = LICH_SU + '.moi'
    with open(p, 'w', encoding='utf-8') as f:
        f.write(moi)
    os.chmod(p, 0o640)
    if not THU:
        shutil.chown(p, 'crm', 'crm')
    os.replace(p, LICH_SU)


def len_ban(y):
    cu = ma_ban()
    if y['cu'] != cu:
        raise Dung('Bản đang chạy đã đổi so với lúc bạn duyệt, mở lại màn rồi duyệt lại')
    lay()
    k, t = kiem_ban(y['ma'], cu), 'g' + y['ma'][:8]
    goi = f'{TAM}/ma-{t}.tgz'  # thư mục chỉ root ghi được, len.sh đọc ở đây thay cho /tmp
    try:
        shutil.copy2(f'{CAI}/sao-luu-crm', f'{TAM}/sao-luu-crm-{t}')
        dong_goi(y['ma'], k['kiem'], goi)
        ma, canh = goi_kich_ban('len.sh', dict(BAN=y['ma'], CU=cu, GOI_O=TAM), t)
    finally:
        don_tam()
    if not cho_ban(y['ma']):
        raise Dung(f"Không lên được bản {k['so']}, máy đã tự về bản cũ và chạy bình thường" if cho_ban(cu, 60) else 'CẦN XEM NGAY: máy chủ chưa khỏe sau khi đổi bản')
    if ma:
        canh.append(f'Bước cuối trả mã {ma}, xem nhật ký trên máy chủ')
    luc = f'{dt.datetime.now():%d/%m/%Y %H:%M}'

    def sua(x):
        x = re.sub(r'\*\*(\d+\.\d+) \(đang chạy\)\*\*', r'\1', x, count=1)
        x, a = re.subn(r'(\|---\|---\|---\|---\|\r?\n)', lambda q: q[1] + f"| **{k['so']} (đang chạy)** | {luc} | {k['tom']} | {t} |\n", x, count=1)
        x, b = re.subn(r'(?m)^## (?=\d+\.\d+, )', lambda q: f"## {k['so']}, {luc}\n\n{k['ghi']}\n\n## ", x, count=1)
        if a + b != 2:
            raise ValueError('không thấy chỗ ghi')
        return x
    try:
        ghi_lich_su(sua)
    except (OSError, ValueError) as e:
        canh.append(f'Đã lên nhưng chưa ghi được Lịch sử Golive ({type(e).__name__})')
    return f"Đã lên bản {k['so']}", canh


def quay_lai(y):
    ban, ve = ma_ban(), ma_ban(CHAY + '.truoc')
    if not ve or y['cu'] != ban or y['ma'] != ve:
        raise Dung('Bản đang chạy hoặc bản cất đã đổi so với lúc bạn bấm, mở lại màn rồi thử lại')
    ma, canh = goi_kich_ban('quay-lai.sh', dict(BAN=ban, VE=ve))
    if not cho_ban(ve):
        raise Dung('Chưa quay lại được, máy vẫn chạy bản hiện tại' if cho_ban(ban, 60) else 'CẦN XEM NGAY: máy chủ chưa khỏe sau khi quay lại')
    luc = f'{dt.datetime.now():%d/%m/%Y %H:%M}'

    def sua(x):
        a = re.search(r'\*\*(\d+\.\d+) \(đang chạy\)\*\*', x)
        b = re.search(rf'(?m)^\| (\d+\.\d+)(?: \(đã quay lại\))? \|[^\n]*\| g{ve[:8]} \|', x)
        if not a or not b:
            raise ValueError('không thấy dòng của hai bản')
        x = x.replace(a[0], f'{a[1]} (đã quay lại)', 1)
        x = re.sub(rf'(?m)^\| {re.escape(b[1])}(?: \(đã quay lại\))? \|', f'| **{b[1]} (đang chạy)** |', x, count=1)
        return re.sub(rf'(?m)(^## {re.escape(a[1])}, [\s\S]*?\*\*Lỗi phát hiện, chưa sửa\*\*[^\n]*\n)', lambda m: m[1] + f'- {luc}: đã quay lại bản {b[1]}, dữ liệu giữ nguyên.\n', x, count=1)
    try:
        ghi_lich_su(sua)
    except (OSError, ValueError):
        canh.append('Đã quay lại nhưng chưa ghi được Lịch sử Golive')
    return 'Đã quay lại bản trước', canh + ([f'Bước cuối trả mã {ma}'] if ma else [])


DOC_YC = """import os, sys
d = sys.argv[1]
for t in sorted(os.listdir(d))[:20]:
    p = os.path.join(d, t)
    if t.endswith('.json'):
        try:
            f = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            print(os.read(f, 2000).decode('utf-8', 'replace').replace('\\n', ' '))
            os.close(f)
        except OSError: pass
        os.remove(p)
"""


def lam():
    lenh = [sys.executable, '-I', '-X', 'utf8', '-c', DOC_YC, YC]  # thư mục của crm thì đọc bằng quyền crm: root không theo liên kết do crm đặt
    r = subprocess.run(lenh if THU else ['runuser', '-u', 'crm', '--', *lenh], capture_output=True, text=True, encoding='utf-8', timeout=30)
    ds = []
    for d in r.stdout.splitlines():
        try:
            y = json.loads(d)
        except ValueError:
            continue
        if isinstance(y, dict) and y.get('viec') == 'tu' and isinstance(y.get('bat'), bool):
            dat_tu(y['bat'], y.get('het') is True)
        elif isinstance(y, dict) and y.get('viec') in ('len', 'quay') and all(HEX.fullmatch(str(y.get(k))) for k in ('ma', 'cu')) and re.fullmatch(r'[0-9a-f-]{8,40}', str(y.get('yc'))):
            ds.append(y)
    if not ds:
        print('không có yêu cầu đổi bản')
        return xem()
    thuc_hien(ds[-1])  # bấm nhiều lần thì chỉ làm lần cuối
    xem()


def dat_tu(bat, het=False):
    if bat:
        with open(TU, 'w') as f:
            f.write(dt.datetime.now().isoformat(timespec='seconds') + (' het' if het else ''))
    elif os.path.exists(TU):
        os.remove(TU)


def tu_len():
    """Đang bật thì bản đủ điều kiện tự lên. Bản đụng phần phải hỏi, hoặc đã lên hỏng một lần, thì chờ người bấm."""
    t = doc(RA + '/tinh-trang.json')
    m = t.get('moi')
    if os.path.exists(TU) and m and not t.get('loi') and not m['hoi'] and m['ma'] != t.get('hong_ma') and t.get('dang') == ma_ban():
        thuc_hien(dict(viec='len', ma=m['ma'], cu=t['dang'], yc='tu-dong'))
        xem()


def thuc_hien(y):
    tinh_trang(yc=y['yc'], viec=y['viec'], chay='dang', ket='', canh=[], bat_dau=dt.datetime.now().isoformat(timespec='seconds'))
    try:
        ket, canh = {'len': len_ban, 'quay': quay_lai}[y['viec']](y)
        if y['viec'] == 'quay' and os.path.exists(TU):
            dat_tu(False)
            canh = [*canh, 'Đã tắt tự đưa lên vì bạn vừa quay lại bản trước']
        tinh_trang(chay='xong', ket=ket, canh=canh, hong_ma=y['cu'] if y['viec'] == 'quay' else '')  # bản vừa bỏ thì không tự lên lại, kể cả khi bật lại
    except Exception as e:  # noqa: BLE001 - luôn phải báo về màn, không để màn chờ mãi
        print(f'{type(e).__name__}: {e}', file=sys.stderr)
        tinh_trang(chay='hong', ket=str(e) if isinstance(e, Dung) else 'Lỗi trên máy chủ, xem nhật ký tu-len-crm', canh=[], **({'hong_ma': y['ma']} if y['viec'] == 'len' else {}))


def don_tam():
    for d in os.listdir(TAM):
        p = os.path.join(TAM, d)
        shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)


def main():
    viec = {'xem': xem, 'lam': lam}.get((sys.argv[1:] or [''])[0])
    if not viec:
        sys.exit(__doc__)
    with open(NHA + '/khoa', 'w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        don_tam()
        viec()
        tu_len()


if __name__ == '__main__':
    main()
