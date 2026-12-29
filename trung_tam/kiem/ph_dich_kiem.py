"""Địa chỉ máy chủ nằm ngoài kho mã: đọc biến, đọc tệp, thiếu thì dừng; và không tệp nào trong kho còn địa chỉ máy chủ thật. Chạy: python trung_tam/kiem/ph_dich_kiem.py"""
import ipaddress
import json
import os
import re
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P, sai, so = os.path.join(GOC, 'ban-cat', 'ph_dich.py'), [], 0


def kt(ten, dung, them=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  SAI  ', ten, str(them)[:600])


with tempfile.TemporaryDirectory() as nha:
    khoa, tep = os.path.join(nha, 'k.pem'), os.path.join(nha, '.crm-hai-phong', 'may-chu.json')
    with open(khoa, 'w') as f:
        f.write('x')
    sach = {k: v for k, v in os.environ.items() if k not in ('CRM_MAY', 'CRM_KHOA_SSH')} | {'HOME': nha, 'USERPROFILE': nha}

    def chay(*a, vao='', **env):
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', P, *a], input=vao, env={**sach, **env}, capture_output=True, text=True, encoding='utf-8')
        return r.returncode, r.stdout + r.stderr
    r = chay()
    kt('chưa khai thì dừng, chỉ cách khai', r[0] == 1 and '--khai' in r[1] and 'Traceback' not in r[1], r)
    kt('đọc từ biến', chay(CRM_MAY='root@may.vi.du', CRM_KHOA_SSH=khoa)[0] == 0)
    for may in ('-oProxyCommand=x', 'root@-x', 'root@a b', 'root@a;id', 'may.vi.du', 'root@', 'root@a\nb'):
        kt(f'từ chối địa chỉ lạ {may!r}', chay(CRM_MAY=may, CRM_KHOA_SSH=khoa)[0] == 1)
    r = chay('--khai', vao=f'root@may.vi.du\n{khoa}-khong-co\n')
    kt('tệp khóa không có thật thì không lưu', r[0] == 1 and not os.path.exists(tep), r)
    r = chay('--khai', vao=f'root@may.vi.du\n"{khoa}"\n')
    kt('khai xong dùng được, không in địa chỉ', r[0] == 0 and chay()[0] == 0 and 'may.vi.du' not in chay()[1], r)
    kt('tệp chỉ chủ máy đọc được', os.name == 'nt' or os.stat(tep).st_mode & 0o077 == 0)
    with open(tep, 'w', encoding='utf-8-sig') as f:
        json.dump({'may': 'root@may.vi.du', 'khoa': khoa}, f)
    kt('tệp do Notepad lưu vẫn đọc được', chay()[0] == 0)
    for chu in ('{hong', '[]', '{}', '{"may": 5, "khoa": null}'):
        with open(tep, 'w') as f:
            f.write(chu)
        r = chay()
        kt(f'tệp hỏng {chu} thì dừng, báo rõ', r[0] == 1 and '--khai' in r[1] and 'Traceback' not in r[1], r)

# Quét cả kho: địa chỉ IP dùng được trên mạng thật và đi kèm lệnh ssh, scp hoặc tên người dùng thì không được có
that = []
for t in subprocess.run(['git', '-C', GOC, 'ls-files', '-z'], capture_output=True).stdout.decode().split('\0'):
    if t.endswith(('.py', '.sh', '.cmd', '.ps1', '.md', '.js', '.mjs', '.json', '.yml', '.html', '.txt')):
        try:
            with open(os.path.join(GOC, t), encoding='utf-8', errors='replace') as f:
                chu = f.read()
        except OSError:
            continue
        for m in re.finditer(r'\b[a-z_][\w-]*@((?:\d{1,3}\.){3}\d{1,3})\b', chu):
            try:
                if ipaddress.ip_address(m[1]).is_global:
                    that.append(t)
            except ValueError:
                pass
kt('không tệp nào trong kho ghi địa chỉ máy chủ thật', not that, sorted(set(that)))
print(f'ph_dich_kiem.py: {so - len(sai)}/{so} đạt')
sys.exit(1 if sai else 0)
