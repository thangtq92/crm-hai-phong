"""Gom lịch sử git thành trung_tam/ct_git.json cho tab Cấu trúc mã. Máy chủ không có kho git nên phải tính sẵn trước khi lên bản.
Chạy: python -X utf8 ban-cat/cau-truc-git.py     (kho lấy đủ lịch sử, không phải bản lấy nông)
Chỉ có tên tệp, số lần sửa, ngày. Không có tên người, thư điện tử, câu ghi của lần sửa."""
import collections
import itertools
import json
import os
import re
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'trung_tam'))
import ct_quet  # noqa: E402

RONG = 25  # lần sửa đụng nhiều tệp hơn mức này là đổi hàng loạt, không nói lên hai tệp dính nhau
MA = re.compile(r'(?:chay\.py|(?:loi|trung_tam|du_an)/.+\.(?:py|js))$')


def git(*ts):
    return subprocess.run(['git', '-C', GOC, *ts], capture_output=True, encoding='utf-8', check=True).stdout


def do_phu():
    """{đường API: các phép kiểm nhắc tới}. Viết đủ đường, hoặc ghép hằng số đầu với đuôi trong cùng tệp."""
    bo_kiem = {t: open(os.path.join(GOC, t), encoding='utf-8').read() for t in git('ls-files', '*.py').splitlines() if '/kiem/' in t or t.startswith('ban-cat/ra-soat/')}
    kiem = {}
    for p in sorted({r[1] for r in ct_quet.quet([os.path.join(GOC, x) for x in ('loi', 'trung_tam', 'du_an')])['duong']}):
        phan = p.split('/')
        ngan = p[p.index('/api/') + 4:].split('/')
        cach = [('/'.join(ngan[:i]), '/' + '/'.join(ngan[i:])) for i in range(len(ngan) - 1, 2, -1)] + [(p, '')] + [('/'.join(phan[:i]), '/' + '/'.join(phan[i:])) for i in range(len(phan) - 1, 2, -1)]
        duoi = '/'.join(phan[phan.index('api') + 1:])  # phép kiểm hay có hàm gọi riêng tự thêm /api phía trước
        mau = re.compile(r'[\'"/}]' + re.escape(duoi) + r'(?![\w/-])' if '/' in duoi else r'[\'"]/' + re.escape(duoi) + r'(?![\w/-])')
        co = [os.path.basename(t)[:-3] for t, chu in bo_kiem.items() if mau.search(chu) or any(re.search(re.escape(a) + (r'(?![\w/-])' if not b else r'[\'"/]'), chu) and (not b or re.search(r'[\'"}/]' + re.escape(b.lstrip('/')) + r'(?![\w-])', chu)) for a, b in cach)]
        if co:
            kiem[p] = sorted(set(co), key=lambda t: (t.startswith(('tan_cong', 'bao_mat')), t))[:4]
    return kiem


def main():
    if git('rev-parse', '--is-shallow-repository').strip() == 'true':
        sys.exit('Kho lấy nông, thiếu lịch sử. Chạy: git fetch --unshallow origin')
    nay = {t for t in git('ls-files').splitlines() if MA.match(t) and '/kiem/' not in t and '/de-sau/' not in t}
    tep, cap, so, dau, cuoi = {}, collections.Counter(), 0, '', ''
    for khoi in git('log', '--no-merges', '--name-only', '--no-renames', '--date=short', '--format=%x01%cd%x02%s').split('\x01')[1:]:
        ngay, _, con = khoi.partition('\x02')
        cau, _, ds = con.partition('\n')
        ds = sorted(nay & set(ds.split('\n')))
        if not ds:
            continue
        so, dau, cuoi = so + 1, ngay, cuoi or ngay
        sua = bool(re.search(r'\b(sửa|soát|hỏng|lỗi)\b', cau.lower()))
        for t in ds:
            x = tep.setdefault(t, [0, 0, ngay])  # [số lần sửa, trong đó sửa lỗi, ngày gần nhất]
            x[0] += 1
            x[1] += sua
        if len(ds) <= RONG:
            cap.update(itertools.combinations(ds, 2))
    # Chỉ giữ cặp gần như lúc nào cũng đi cùng nhau: ít nhất sáu lần, và quá nửa số lần sửa của tệp ít sửa hơn
    cap = [[a, b, n] for (a, b), n in cap.most_common() if n >= 6 and n * 2 > min(tep[a][0], tep[b][0])][:120]
    kiem = do_phu()
    # Bản đang chuẩn bị đổi những tệp nào so với bản chính
    doi = sorted(nay & set(git('diff', '--name-only', 'origin/main...HEAD').split('\n')))
    with open(os.path.join(GOC, 'BAN-TIEP.md'), encoding='utf-8') as f:
        ban = (re.match(r'# (\d+\.\d+)', f.read()) or [0, ''])[1]
    with open(os.path.join(GOC, 'trung_tam', 'ct_git.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(lan=so, tu=dau, den=cuoi, tep=dict(sorted(tep.items())), cap=cap, kiem=kiem, doi=doi, ban=ban), f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    print(f'{so} lần sửa, {len(tep)} tệp, {len(cap)} cặp, {len(kiem)} đường có phép kiểm, bản {ban} đổi {len(doi)} tệp, từ {dau} đến {cuoi}')


if __name__ == '__main__':
    main()
