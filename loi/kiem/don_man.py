"""Màn Đơn hàng, phần bày nút và bảng: thứ tự nút đầu màn, nút Lên đơn lúc đẩy đơn đang tắt, tiêu đề Thu COD, thanh việc khi tích chọn, tên in đậm."""
import json
import os
import re
import shutil
import subprocess

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web')

JS = r"""
const [ma, ds] = JSON.parse(process.argv[1]);
const html = (s, ...v) => String.raw({ raw: s }, ...v);
console.log(JSON.stringify(ds.map(([ngoai, quyen]) => {
  const ra = [], App = { meta: { don_ngoai: ngoai }, co: q => quyen.includes(q), dayBat: () => !!ngoai?.day, dayKhai: () => 'day' in (ngoai || {}), dayDangTat: v => ra.push('cho_bat', v), modal: m => ra.push('giai_thich', m.than) };
  const { lenTat, giaiLenTat } = new Function('App', 'html', ma + '; return { lenTat, giaiLenTat };')(App, html);
  if (!lenTat()) return null;
  giaiLenTat(); return ra;
})));
"""


def _doc(*duong):
    with open(os.path.join(WEB, *duong), encoding='utf-8') as f:
        return f.read()


def nut_len(ok, js):
    """Đẩy đơn tắt: người được lên đơn vẫn thấy nút, bấm vào chỉ giải thích, không gọi máy chủ."""
    dau = js[js.index('      const nutLen ='):]
    dau = dau[:dau.index('<div class="khoi don-loc">')]
    ok('đầu màn: Lên đơn đứng trước Ẩn biểu đồ', 0 < dau.index('${nutLen}') < dau.index('gapDon.nut()'), dau)
    ok('đơn của một khách: Lên đơn đứng trước Xem mọi đơn', re.search(r'\$\{nutLen\}<a class="nut" href="#don\?ky=het">Xem mọi đơn</a>', js) is not None)
    ma = '\n'.join(re.search(rf'^  const {t} = .*$', js, re.M)[0] for t in ('dayTat', 'lenTat', 'giaiLenTat'))
    ok('nút giải thích không gọi máy chủ, không đổi cài đặt', 'api.' not in ma, ma)
    if not shutil.which('node'):
        print('  nút Lên đơn lúc đẩy đơn tắt: CHƯA thử, máy này không có Node')
        return
    pos = {'ma': 'pancake', 'ten': 'POS Cake'}
    tat, bat = {**pos, 'day': False}, {**pos, 'day': True}
    ca = [(None, ['don_tao']), (pos, ['don_tao']), (bat, ['don_tao', 'cd_du_lieu']), (tat, []), (tat, ['cd_du_lieu']), (tat, ['don_tao', 'cd_du_lieu']), (tat, ['don_tao'])]
    r = subprocess.run(['node', '-e', JS, json.dumps([ma, ca])], capture_output=True, text=True, encoding='utf-8', timeout=60)
    kq = json.loads(r.stdout) if r.returncode == 0 else r.stderr[-400:]
    ok('chỉ hiện khi đã nối POS, có chiều đẩy, đang tắt và được lên đơn', kq[:5] == [None] * 5 and None not in kq[5:], kq)
    ok('người bật được thì chỉ chỗ bật, người khác thì nói nhờ quản lý', kq[5] == ['cho_bat', 'Lên đơn'] and kq[6][0] == 'giai_thich' and 'POS Cake' in kq[6][1] and 'nhờ quản lý bật' in kq[6][1] and 'href' not in kq[6][1], kq)


def kiem(t):
    ok, js, css = t.ok, _doc('js', 'don.js'), _doc('css', 'don.css')
    nut_len(ok, js)
    th = re.search(r'<th class="phai-chu">.*?</th>', js)[0]
    ok('tiêu đề Thu COD không kèm Tổng đơn, vẫn bấm xếp được', 'Tổng đơn' not in th and "thXep('cod', 'Thu COD')" in th, th)
    khung = js[js.index('<div class="don-thanh">'):]
    khung = khung[:khung.index('<div class="don-kq">')]
    ok('thanh việc nằm ngoài khối ô trạng thái, ngay trên bảng', re.search(r'data-cho-pt></div></div>\s*<div class="don-loat"', khung) is not None, khung)
    ok('khối ô trạng thái không dính theo khi tích chọn', not re.search(r'\.dang-chon \.don-thanh \{[^}]*sticky', css))
    ok('thanh việc cách thanh trên 8px khi cuộn', re.search(r'\.don-loat \{ position: sticky; top: calc\(var\(--cao-tren\) \+ 8px\)', css) is not None)
    ok('đang có hàng Đang ở bước thì thanh việc đứng thay đúng hàng đó, hàng lọc nhanh vẫn thấy', ':is(.don-viec, .don-cho, .cho-pt) { visibility: hidden; }' in css and '.dang-chon .don-thanh:has(.don-cho:not(:empty)) :is(.don-viec, .cho-pt) { visibility: visible; }' in css)
    ok('tên khách, sale chốt in đậm 700', all(re.search(c + r' \{[^}]*font-weight: 700', css) for c in (r'\.don-chu', r'\.don-nv \.cat')))
