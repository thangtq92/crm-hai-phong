"""Mốc Kỳ này, Kỳ trước ở bảng chọn ngày: số kỳ, ngày đầu, ngày cuối phải khớp ads.ky ở máy chủ, cho mọi ngày từ 2026 tới 2028.
Chạy: python3 -X utf8 -B du_an/msmile/kiem/kiem_ky.py"""
import ast
import datetime as dt
import json
import os
import re
import subprocess
import sys

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOI = os.path.join(os.path.dirname(os.path.dirname(DA)), 'loi')
SAI = []


def ok(ten, dung, kem=''):
    print('  ĐẠT ' if dung else '  HỎNG', ten, '' if dung else str(kem)[:600])
    SAI.extend([] if dung else [ten])


def doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def ham_ky():
    """Lấy riêng hàm ky() của ads.py, khỏi phải mở kho dữ liệu."""
    cay = ast.parse(doc(os.path.join(DA, 'ads.py')))
    ra = {}
    exec(compile(ast.Module([n for n in cay.body if isinstance(n, ast.FunctionDef) and n.name == 'ky'], []), 'ads.py', 'exec'), ra)
    return ra['ky']


core, ms = doc(os.path.join(LOI, 'web', 'js', 'core.js')), doc(os.path.join(DA, 'web', 'js', 'chung-ms.js'))
bo_ky = re.search(r'^const ky = \{.*?^\};', core, re.S | re.M).group()
cong = re.search(r'^const congNgay = .*$', core, re.M).group(), re.search(r'^const soNgay = .*$', core, re.M).group(), re.search(r'^const _iso = .*$', core, re.M).group()
rieng = re.search(r"^MS\.kyCua = .*?^  ky\.them\('ky_truoc'.*?^\}$", ms, re.S | re.M).group()
ky, ngay = ham_ky(), [(dt.date(2026, 2, 1) + dt.timedelta(i)).isoformat() for i in range(1100)]
MA = '\n'.join((cong[2], cong[0], cong[1], 'let nay; const homNay = () => nay, fmt = { ngay: s => s }, MS = {};', bo_ky,
                'const goc = ky.DS.map(x => x[0]).join();', rieng,
                f'''console.log(JSON.stringify({{ goc, ds: ky.DS.map(x => x[0]), so: {json.dumps(ngay)}.map(n => {{ nay = n; return ['ky_nay', 'ky_truoc'].map(k => [ky.DS.find(x => x[0] === k)[1], ky.RIENG[k]().tu, ky.RIENG[k]().den, ...ky.khoang(k)]); }}),
  dem: (nay = '2027-01-15', ['ky_nay', 'ky_truoc'].map((k, i) => {{ const r = ky.RIENG[k](['2026-12-15', '2026-11-15'][i]); return [r.gon, r.tu, r.den]; }})),
  doc: (nay = '2027-01-02', [ky.doc({{ ky: 'ky_nay', tu: '2020-01-01' }}), ky.doc({{ ky: 'constructor' }}), ky.q('ky_nay', 'a', 'b')]) }}));'''))
r = subprocess.run(['node', '-'], input=MA, capture_output=True, text=True, encoding='utf-8', timeout=60)
d = json.loads(r.stdout) if r.returncode == 0 else {}
ok('chạy được mã chọn ngày', d, r.stderr)
if d:
    def dung(n):
        k = ky(n)
        t = ky((dt.date.fromisoformat(k['tu']) - dt.timedelta(1)).isoformat())
        return [[f"Kỳ này (kỳ {k['so']})", k['tu'], k['den'], k['tu'], min(n, k['den'])], [f"Kỳ trước (kỳ {t['so']})", t['tu'], t['den'], t['tu'], t['den']]]
    lech = [(n, c, dung(n)) for n, c in zip(ngay, d['so']) if c != dung(n)]
    ok('1.100 ngày liền: màn và máy chủ ra cùng số kỳ, cùng ngày', not lech, lech[:2])
    so = dict(zip(ngay, d['so']))
    ok('02/01/2027: kỳ này là kỳ 11, 15/12/2026 tới 14/01/2027', so['2027-01-02'][0][:3] == ['Kỳ này (kỳ 11)', '2026-12-15', '2027-01-14'], so['2027-01-02'])
    ok('02/01/2027: kỳ trước là kỳ 10, 15/11 tới 14/12/2026', so['2027-01-02'][1][:3] == ['Kỳ trước (kỳ 10)', '2026-11-15', '2026-12-14'], so['2027-01-02'])
    ok('ngày 14 còn kỳ 11, ngày 15 sang kỳ 12', [so[n][0][0] for n in ('2027-01-14', '2027-01-15')] == ['Kỳ này (kỳ 11)', 'Kỳ này (kỳ 12)'])
    ok('đứng ngay sau Hôm qua, chỉ có khi nạp mã Msmile', d['ds'][:4] == ['nay', 'qua', 'ky_nay', 'ky_truoc'] and 'ky_' not in d['goc'], d['ds'])
    ok('đường dẫn giữ mốc kỳ, mốc lạ thì về mặc định', d['doc'] == [['ky_nay', '2026-12-15', '2027-01-02'], ['nay', '2027-01-02', '2027-01-02'], {'ky': 'ky_nay', 'tu': '', 'den': ''}], d['doc'])
    ok('mở trang qua đêm sang kỳ mới: nút vẫn ghi đúng kỳ của số đang hiện', d['dem'] == [['Kỳ 11', '2026-12-15', '2027-01-14'], ['Kỳ 10', '2026-11-15', '2026-12-14']], d['dem'])
print('kiem_ky.py:', f'{len(SAI)} hỏng' if SAI else 'đạt hết')
sys.exit(bool(SAI))
