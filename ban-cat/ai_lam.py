"""Ai đang làm gì, có sửa trùng tệp không. Chạy được trên cloud, Windows, Linux. Quy tắc: CACH-LAM-VIEC.md, mục Hai tài khoản.
  python3 -X utf8 -B ban-cat/ai_lam.py               mọi việc chưa gộp của các tài khoản, và các tệp đang bị sửa ở nhiều nhánh
  python3 -X utf8 -B ban-cat/ai_lam.py <tệp> ...     hỏi trước khi sửa: tệp này có nhánh khác đang sửa không
Chỉ đọc: lấy thông tin từ GitHub về, không đổi nhánh hay tệp nào. Mã thoát: 0 không trùng, 1 có trùng, 2 không xem được.
Chỉ thấy phần đã đẩy lên GitHub. Phần còn nằm trên máy của phiên khác thì không thấy."""
import os
import subprocess
import sys

TK = {'qt': 'chủ dự án', 'lc': 'tài khoản thứ hai', 'th': 'tài khoản thứ ba'}
XA = 'refs/remotes/origin/'


def git(*a):
    r = subprocess.run(['git', *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        print(f"KHÔNG XEM ĐƯỢC: git {a[0]}: {r.stderr.strip()[-400:]}", file=sys.stderr)
        raise SystemExit(2)
    return r.stdout.strip()


def lay():
    """Bản tải về trên cloud thường thiếu lịch sử, phải lấy đủ thì mới so được với main."""
    du = ['--unshallow'] if git('rev-parse', '--is-shallow-repository') == 'true' else []
    git('fetch', '-q', '--prune', *du, 'origin', f'+refs/heads/main:{XA}main', *(f'+refs/heads/viec/{t}-*:{XA}viec/{t}-*' for t in TK))


def viec():
    """[(nhánh, lúc sửa cuối, lời ghi cuối, {tệp})] của các nhánh còn phần chưa vào main."""
    ds = git('for-each-ref', '--no-merged', XA + 'main', '--sort=-committerdate', '--format=%(refname)%09%(committerdate:format-local:%d/%m %H:%M)%09%(subject)', *(f'{XA}viec/{t}-*' for t in TK))
    ra = []
    for d in ds.splitlines():
        ref, luc, loi = d.split('\t', 2)
        tep = git('-c', 'core.quotePath=false', 'diff', '--no-renames', '--name-only', f'{XA}main...{ref}')
        ra.append((ref.removeprefix(XA), luc, loi, set(tep.splitlines())))
    return ra


def trung(ds):
    """{tệp: [nhánh]} của các tệp bị sửa ở từ hai nhánh trở lên."""
    o = {}
    for nhanh, _, _, tep in ds:
        for t in tep:
            o.setdefault(t, []).append(nhanh)
    return {t: n for t, n in sorted(o.items()) if len(n) > 1}


def main(hoi):
    os.environ['TZ'] = 'Asia/Ho_Chi_Minh'
    goc = git('rev-parse', '--show-toplevel')
    hoi = [os.path.relpath(os.path.realpath(t), os.path.realpath(goc)).replace(os.sep, '/') for t in hoi]
    os.chdir(goc)
    lay()
    ds, minh = viec(), git('branch', '--show-current')
    if hoi:
        co = [(t, n, luc) for t in hoi for n, luc, _, tep in ds if n != minh and (t in tep or any(x.startswith(t + '/') for x in tep))]
        for t, n, luc in co:
            print(f'TRÙNG: {t} đang sửa ở {n} (cập nhật {luc})')
        if not co:
            print('Không nhánh nào khác đang sửa các tệp này.')
        return bool(co)
    print(f'{len(ds)} việc chưa gộp')
    for n, luc, loi, tep in ds:
        print(f"- {n} ({TK[n[5:7]]}), {luc}, {len(tep)} tệp: {loi}{'  <- nhánh đang đứng' if n == minh else ''}")
    tr = trung(ds)
    for t, n in tr.items():
        print(f"TRÙNG: {t}: {', '.join(n)}")
    if not tr:
        print('Không có tệp nào bị sửa ở hai nhánh.')
    return bool(tr)


if __name__ == '__main__':
    raise SystemExit(int(main(sys.argv[1:])))
