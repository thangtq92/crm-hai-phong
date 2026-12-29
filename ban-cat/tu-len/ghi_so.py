"""Bước cuối của GitHub: ghi sổ kết quả kiểm của đúng một mã vào refs/kiem/<mã>, máy chủ đọc để biết bản nào được mời duyệt.
  python3 -X utf8 -B ban-cat/tu-len/ghi_so.py <mã> <bộ> <phép> [<bộ> <phép> ...]     có tệp thu-tan-cong.json ở TAN_CONG thì kèm vào
Chỉ chạy sau khi mọi phần kiểm đã đạt. SO_PHAN là số phần phải có, lệch một phần cũng không ghi."""
import json
import os
import re
import subprocess
import sys
import time

NGUOI = {k: v for a in ('AUTHOR', 'COMMITTER') for k, v in ((f'GIT_{a}_NAME', 'GitHub Actions'), (f'GIT_{a}_EMAIL', 'actions@github.com'))}


def git(*a, vao=None):
    return subprocess.run(['git', *a], input=vao, capture_output=True, check=True, env={**os.environ, **NGUOI}).stdout.decode().strip()


def main():
    ma, so = sys.argv[1], [int(x) for x in sys.argv[2:]]
    if not re.fullmatch('[0-9a-f]{40}', ma) or len(so) != 2 * int(os.environ.get('SO_PHAN', '3')) or min(so[::2]) < 1:
        sys.exit('DỪNG: thiếu số của một phần kiểm, không ghi sổ')
    d = dict(ma=ma, dat=True, bo=sum(so[::2]), phep=sum(so[1::2]), luc=time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(time.time() + 7 * 3600)))
    if t := os.environ.get('TAN_CONG'):
        with open(t, encoding='utf-8') as f:
            d['tan_cong'] = json.load(f)
    o = git('hash-object', '-w', '--stdin', vao=json.dumps(d, ensure_ascii=False).encode())
    cay = git('mktree', vao=f'100644 blob {o}\tket-qua.json\n'.encode())
    git('push', '-q', 'origin', '+' + git('commit-tree', cay, '-m', f'Kết quả kiểm {ma[:8]}') + f':refs/kiem/{ma}')
    print(f"Đã ghi sổ {ma[:8]}: {d['bo']} bộ, {d['phep']} phép" + ('' if 'tan_cong' in d else '. CHƯA có thử tấn công, máy chủ sẽ chưa mời duyệt'))


if __name__ == '__main__':
    main()
