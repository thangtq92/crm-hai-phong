"""Ai đang làm gì, có sửa trùng tệp không. Chạy được trên cloud, Windows, Linux. Quy tắc: CACH-LAM-VIEC.md, mục Hai tài khoản.
  python3 -X utf8 -B ban-cat/ai_lam.py               mọi việc chưa gộp của các tài khoản, và các tệp đang bị sửa ở nhiều nhánh
  python3 -X utf8 -B ban-cat/ai_lam.py <tệp> ...     hỏi trước khi sửa: tệp này có nhánh khác đang sửa không
Chỉ đọc: lấy thông tin từ GitHub về, không đổi nhánh hay tệp nào. Mã thoát: 0 không trùng, 1 có trùng, 2 không xem được.
Nhánh đã gom trọn vào nhánh khác thì không tính trùng với nhánh đó. Tệp main vừa đổi sau lúc cắt nhánh cũng được báo, vì sửa tiếp là dễ đè.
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
    """[(nhánh, lúc sửa cuối, lời ghi cuối, {tệp: mã nội dung})] của các nhánh còn phần chưa vào main."""
    ds = git('for-each-ref', '--no-merged', XA + 'main', '--sort=-committerdate', '--format=%(refname)%09%(committerdate:format-local:%d/%m %H:%M)%09%(subject)', *(f'{XA}viec/{t}-*' for t in TK))
    ra = []
    for d in ds.splitlines():
        ref, luc, loi = d.split('\t', 2)
        tep = git('-c', 'core.quotePath=false', 'diff', '--no-renames', '--raw', '--no-abbrev', f'{XA}main...{ref}')
        ra.append((ref.removeprefix(XA), luc, loi, {t: dau.split()[3] for dau, t in (x.split('\t', 1) for x in tep.splitlines())}))
    return ra


def gom(ds):
    """{nhánh: nhánh đã chứa trọn nó}. Hai nhánh cùng một chỗ thì nhánh xếp trước giữ lại."""
    ma = {n: git('rev-parse', XA + n) for n, *_ in ds}
    ten, ra = list(ma), {}
    for i, n in enumerate(ten):
        chua = {x.removeprefix(XA) for x in git('for-each-ref', '--contains', ma[n], '--format=%(refname)', XA + 'viec').splitlines()}
        if o := next((x for j, x in enumerate(ten) if x in chua and x != n and (ma[x] != ma[n] or j < i)), None):
            ra[n] = o
    return ra


def main_moi():
    """Tệp đã đổi ở main sau lúc cắt nhánh đang đứng."""
    return set(git('-c', 'core.quotePath=false', 'diff', '--no-renames', '--name-only', f'HEAD...{XA}main').splitlines())


def trung(ds):
    """{tệp: [nhánh]} của các tệp bị sửa khác nhau ở từ hai nhánh trở lên. Cùng một nội dung thì gộp không vướng, không tính."""
    o = {}
    for nhanh, _, _, tep in ds:
        for t, ma in tep.items():
            o.setdefault(t, {})[nhanh] = ma
    return {t: list(n) for t, n in sorted(o.items()) if len(set(n.values())) > 1}


def nguoi_trong():
    """Nhắc chia việc cho agent bảy ngày qua chưa có việc nào ghi tên trong Sổ. Chủ dự án dặn 01/01/2027. Không đọc được Sổ thì thôi, không chặn ai."""
    try:
        sys.path.insert(0, os.getcwd())
        from trung_tam import pl_hang, so_yeu_cau
        from trung_tam.nen import lui_ngay
        co = pl_hang.co_viec(lui_ngay(7)[:10])
    except Exception as x:
        return print(f'Chưa đọc được Sổ để xem ai đang trống việc: {x}')
    if ds := [m for m in so_yeu_cau.AGENT if m not in co]:
        print(f"AGENT ĐANG TRỐNG VIỆC 7 ngày: {', '.join(ds)}. Chia phần hợp vai cho họ làm thật, rồi ghi tên ở trường agent hoặc ở bước (ai). Không làm thì không ghi.")


def main(hoi):
    os.environ['TZ'] = 'Asia/Ho_Chi_Minh'
    goc = git('rev-parse', '--show-toplevel')
    hoi = [os.path.relpath(os.path.realpath(t), os.path.realpath(goc)).replace(os.sep, '/') for t in hoi]
    os.chdir(goc)
    lay()
    ds, minh, moi = viec(), git('branch', '--show-current'), main_moi()
    trong = gom(ds)
    chinh = [r for r in ds if r[0] not in trong]
    if hoi:
        co = [(t, n, luc) for t in hoi for n, luc, _, tep in chinh if n != minh and trong.get(minh) != n and (t in tep or any(x.startswith(t + '/') for x in tep))]
        for t, n, luc in co:
            print(f'TRÙNG: {t} đang sửa ở {n} (cập nhật {luc})')
        cu = [t for t in hoi if t in moi or any(x.startswith(t + '/') for x in moi)]
        for t in cu:
            print(f'MAIN VỪA ĐỔI: {t}. Chạy git merge origin/main trước khi sửa')
        if not co:
            print('Không nhánh nào khác đang sửa các tệp này.')
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'trung_tam'))
        import kinh_nghiem
        if bai := kinh_nghiem.khop(hoi):
            print(f'BÀI HỌC dính tới các tệp này, đọc trước khi sửa:\n{kinh_nghiem.in_ra(bai)}')
        return bool(co or cu)
    print(f'{len(ds)} việc chưa gộp')
    for n, luc, loi, tep in ds:
        print(f"- {n} ({TK[n[5:7]]}), {luc}, {len(tep)} tệp: {loi}{f'  (đã nằm trong {trong[n]})' if n in trong else ''}{'  <- nhánh đang đứng' if n == minh else ''}")
    tr = trung(chinh)
    for t, n in tr.items():
        print(f"TRÙNG: {t}: {', '.join(n)}")
    if not tr:
        print('Không có tệp nào bị sửa ở hai nhánh.')
    cu = sorted(moi & set(next((r[3] for r in ds if r[0] == minh), ())))
    for t in cu:
        print(f'MAIN VỪA ĐỔI: {t}, nhánh đang đứng cũng sửa. Chạy git merge origin/main rồi xem lại')
    nguoi_trong()
    return bool(tr or cu)


if __name__ == '__main__':
    raise SystemExit(int(main(sys.argv[1:])))
