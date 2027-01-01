"""Kiểm Tổng quan khi xem hôm nay: phải nói rõ đang so với cả ngày hôm qua, kỳ khác thì không. Chạy câu chữ thật của màn bằng Node.
Chạy: python -X utf8 -B trung_tam/kiem/tong_quan_hom_nay_kiem.py"""
import json
import os
import re
import shutil
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
so, sai = 0, []


def kt(ten, dung, ct=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  HỎNG ', ten, str(ct)[:600])


with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'tong-quan.js'), encoding='utf-8') as f:
    s = f.read()
khai = re.search(r'const tong = kh => gop\(ds.*', s)[0]
dong = re.search(r'<p title="\$\{truocChu\}">.*?</p>', s)[0]
MA = """const [d] = process.argv.slice(1).map(JSON.parse), ds = d.ds, k = d.k, T = null, homNay = () => '2026-01-10', html = (s, ...a) => String.raw({ raw: s }, ...a), viet = String, fmt = { so: String };
const ky = { chu: (a, b) => a + ' ' + b }, doiKy = (a, b) => b ? 'GIAM' : '', gop = (ds, f) => { const c = ds.map(f).filter(v => v != null); return c.length ? c.reduce((a, b) => a + b, 0) : null; };
""" + khai + '\nconsole.log(JSON.stringify([truocChu, html`' + dong + '`]));'


def chay(tu, den, k='nay', thieu=False, truoc=1000000):
    da = dict(ten='A', ky={'doanh_so': 200000}, truoc={'doanh_so': truoc}, hom_nay={'doanh_so': 200000, 'don_moi': 1}, truoc_thieu=thieu)
    r = subprocess.run([shutil.which('node'), '-e', MA, json.dumps(dict(tu=tu, den=den, truoc=['t1', 't2'], k=k, ds=[da]))], capture_output=True, text=True, encoding='utf-8', timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return json.loads(r.stdout)


if shutil.which('node'):
    CAU = 'so với cả ngày hôm qua'
    for ten, k in (('mốc Hôm nay', 'nay'), ('tự chọn đúng hôm nay', 'chon')):
        chu, p = chay('2026-01-10', '2026-01-10', k)
        kt(f'{ten}: nói rõ so với cả ngày hôm qua, cả ở chữ trên màn lẫn lời giải', CAU in chu and CAU in p.split('>', 1)[1] and 'GIAM' in p, (chu, p))
    for ten, a in (('hôm qua', ('2026-01-09', '2026-01-09')), ('bảy ngày', ('2026-01-04', '2026-01-10'))):
        chu, p = chay(*a, 'chon')
        kt(f'{ten}: không ghi câu đó', CAU not in chu + p and chu == 'So với t1 t2', (chu, p))
    kt('dự án thiếu số hôm qua: không có gì để so thì không ghi', CAU not in ''.join(chay('2026-01-10', '2026-01-10', thieu=True)))
    kt('hôm qua không bán được gì: không ghi cạnh số', CAU not in chay('2026-01-10', '2026-01-10', truoc=0)[1].split('>', 1)[1])
else:
    kt('máy không có Node: câu chữ vẫn nằm trong màn', 'so với cả ngày hôm qua' in s)

print(f'Tổng quan hôm nay: {so - len(sai)} đạt, {len(sai)} hỏng')
sys.exit(bool(sai))
