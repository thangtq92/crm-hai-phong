"""Kiểm tiêu đề bảng dùng chung (loi/web/css/cot.css, loi/web/js/cot.js): nền đậm, chữ và nút lọc trong tiêu đề đọc được, tiêu đề đứng yên khi cuộn.
Chạy: python -X utf8 -B trung_tam/kiem/dau_bang_kiem.py"""
import glob
import json
import os
import re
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


def doc(*d):
    with open(os.path.join(GOC, *d), encoding='utf-8') as f:
        return f.read()


def luat(css):
    """[(bộ chọn, thân)] của một tệp css, đã bỏ ghi chú."""
    return [(a.strip(), b) for a, b in re.findall(r'([^{}]+)\{([^{}]*)\}', re.sub(r'/\*.*?\*/', '', css, flags=re.S))]


def sang(mau):
    m = mau.lstrip('#')
    m = m if len(m) == 6 else ''.join(c * 2 for c in m)
    r, g, b = (v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in (int(m[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    return .2126 * r + .7152 * g + .0722 * b


def tuong_phan(a, b):
    x, y = sorted((sang(a), sang(b)), reverse=True)
    return (x + .05) / (y + .05)


chung, cot = doc('loi', 'web', 'css', 'chung.css'), doc('loi', 'web', 'css', 'cot.css')

# ---------- Màu ----------
nen = (re.search(r'--dau-bang:\s*(#[0-9a-f]+)', chung) or [None, '#f8fafc'])[1]
mac = {}  # biến màu chung -> giá trị mặc định (chỗ khai đầu tiên)
for k, v in re.findall(r'(--[\w-]+):\s*(#[0-9a-f]{3,8})', chung):
    mac.setdefault(k, v)
trong = next((b for a, b in luat(cot) if a.startswith(':is(.bang') and '--chinh:' in b), '')
trong = re.sub(r'var\((--[\w-]+)\)', lambda m: mac.get(m[1], m[0]), trong)
bien = dict(re.findall(r'(--[\w-]+):\s*(#[0-9a-f]{3,8})', trong))
kt('nền tiêu đề đậm hẳn so với nền trang', tuong_phan(nen, '#f3f6fa') > 7, nen)
for ten in ('--chu', '--chu-mo', '--chinh', '--do', '--cam', '--vang', '--xanh', '--tot'):
    kt(f'màu {ten} đọc được trên tiêu đề', ten in bien and tuong_phan(bien[ten], nen) >= 4.5, bien.get(ten))
kt('nút lọc cột thấy rõ trên tiêu đề', '--vien-dam' in bien and tuong_phan(bien['--vien-dam'], nen) >= 3 and re.search(r'\.cot-loc \{[^}]*color: var\(--vien-dam\)', cot) is not None)
dang = re.search(r'\.dang-loc > span > \.cot-loc \{[^}]*color: (#[0-9a-f]+)', cot)
kt('nút của cột đang lọc đọc được', '--chinh' in bien and tuong_phan(dang[1], bien['--chinh']) >= 4.5, dang and dang[0])
with open(os.path.join(GOC, 'trung_tam', 'web', 'css', 'ns-bang-cong.css'), encoding='utf-8') as t:
    moc = re.search(r'thead \.nb-truc > b \{ color: (#[0-9a-f]+)', t.read())
kt('mốc giờ hiện tại ở Bảng công đọc được', moc is not None and '--chinh' in bien and tuong_phan(moc[1], bien['--chinh']) >= 4.5, moc and moc[0])
xau = []
for f in [p for d in (('loi',), ('trung_tam',), ('du_an', '*')) for p in glob.glob(os.path.join(GOC, *d, 'web', 'css', '*.css'))]:
    with open(f, encoding='utf-8') as t:
        for a, b in luat(t.read()):
            m = re.search(r'background(?:-color)?:\s*(#[0-9a-f]{3,6})\s*!important', b)
            if 'thead' in a and m and tuong_phan(m[1], '#ffffff') < 4.5:
                xau.append((os.path.basename(f), a[:80], m[1]))
kt('không màn nào ép tiêu đề về nền nhạt', not xau, xau)

# ---------- Đứng yên khi cuộn ----------
kt('tiêu đề dính, chừa chỗ cho thanh đang dính phía trên', re.search(r'\.dinh-dau > table > thead \{[^}]*position: sticky; top: var\(--dinh-bang', cot) is not None)
kt('khung bảng vừa màn không giữ tiêu đề lại', re.search(r'\.vua-khung \{ overflow: clip', cot) is not None)
JS = r"""
const fs = require('fs'), vm = require('vm');
const rong = () => new Proxy(function () { }, { get: (o, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? function* () { } : rong(), apply: () => rong(), construct: () => rong(), set: () => true });
/* Phần tử giả: chỉ đủ thứ cot.js đo */
const lop = () => { const s = new Set(); return { s, add: k => s.add(k), remove: k => s.delete(k), contains: k => s.has(k), toggle: (k, co) => co ? s.add(k) : s.delete(k) }; };
const the = (o = {}) => ({ classList: lop(), style: { b: {}, setProperty(k, v) { this.b[k] = v; } }, cs: { position: 'static', top: 'auto', overflowY: 'visible', overflowX: 'visible', maxHeight: 'none' }, offsetHeight: 40, addEventListener() { }, getClientRects: () => [1], getBoundingClientRect: () => ({ left: 240, right: 1340 }), closest: () => null, matches: () => true, ...o });
const chay = ({ rongBang, caoBang, khung = 1100, dt = false, maxHeight = 'none', thDinh = false }) => {
  const than = {}, thanh = the({ cs: { position: 'sticky', top: '0px' }, offsetHeight: 60 }), loc = the({ cs: { position: 'sticky', top: '60px' }, offsetHeight: 56 }), menu = the({ cs: { position: 'sticky', top: '0px' }, offsetHeight: 700, getBoundingClientRect: () => ({ left: 0, right: 224 }) });
  const cha = the({ parentElement: than, previousElementSibling: thanh }); thanh.previousElementSibling = menu;
  const th = the(); if (thDinh) th.cs = { position: 'sticky', top: '60px' };
  const c = the({ clientWidth: khung, parentElement: cha, previousElementSibling: loc }); Object.assign(c.cs, { maxHeight, overflowX: 'auto', overflowY: 'auto' });
  const t = the({ offsetWidth: rongBang, offsetHeight: caoBang, parentElement: c, tHead: { rows: [{ cells: [th] }] } });
  const w = { console, App: {}, An: function () { }, $: (s, g) => g === c && s.includes('table') ? t : null, $$: s => s === 'table' ? [t] : [], getComputedStyle: e => e.cs, dienThoai: () => dt, innerHeight: 768, matchMedia: () => ({ matches: false }), addEventListener() { }, performance,
    document: { body: than, createElement: rong }, ResizeObserver: function () { this.observe = () => { }; }, MutationObserver: function () { this.observe = () => { }; }, requestAnimationFrame: f => f() };
  vm.runInNewContext(fs.readFileSync(process.argv[2], 'utf8'), w); return { lop: [...c.classList.s].sort(), dinh: c.style.b['--dinh-bang'] || '' };
};
console.log(JSON.stringify({
  vua: chay({ rongBang: 1100, caoBang: 3000 }), rong: chay({ rongBang: 1900, caoBang: 3000 }), ngan: chay({ rongBang: 1900, caoBang: 200 }), dtRong: chay({ rongBang: 1900, caoBang: 3000, khung: 364, dt: true }),
  trong: chay({ rongBang: 1100, caoBang: 3000, maxHeight: '280px' }), rieng: chay({ rongBang: 1100, caoBang: 3000, thDinh: true }) }));
"""
p = subprocess.run(['node', '-', os.path.join(GOC, 'loi', 'web', 'js', 'cot.js')], input=JS, capture_output=True, text=True, encoding='utf-8')
kt('chạy được cot.js', p.returncode == 0, p.stderr[-900:])
k = json.loads(p.stdout) if p.returncode == 0 else {}
CAN = {'vua': (['dinh-dau', 'vua-khung'], '116px', 'bảng vừa khung dính ngay dưới thanh trên và thanh lọc, không tính menu bên trái'),
       'rong': (['cuon-doc', 'dinh-dau'], 'var(--dinh, 0px)', 'bảng rộng và dài tự cuộn trong khung, chừa thanh cuộn ngang'),
       'ngan': ([], '', 'bảng rộng mà ngắn thì để như cũ'), 'dtRong': ([], '', 'điện thoại không lồng khung cuộn'),
       'trong': (['dinh-dau'], 'var(--dinh, 0px)', 'khung có chiều cao riêng thì dính trong khung'), 'rieng': ([], '', 'màn đã tự dính thì không đụng vào')}
for ma, (lop, dinh, ten) in CAN.items():
    kt(ten, k.get(ma) == {'lop': lop, 'dinh': dinh}, k.get(ma))

print(f'dau_bang_kiem: {so - len(sai)}/{so} đạt')
sys.exit(1 if sai else 0)
