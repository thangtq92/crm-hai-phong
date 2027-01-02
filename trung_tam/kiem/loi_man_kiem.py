"""Ba lỗi trình duyệt từng ghi trong Sổ lỗi, dựng lại bằng mã thật:
- Hai tệp của cùng một trang khai trùng tên ở tầng ngoài: tệp nạp sau hỏng cú pháp, màn mất hình (Phòng Marketing, Phòng Quảng cáo, YC-187, YC-188).
- Nút mang tên thuộc tính của nút khác ở core.js: bấm bỏ ảnh trong Chat, trong ô giao việc là core.js báo lỗi (YC-186).
- Trang dự án Dịch vụ gọi hàm của tệp không có trong trang: chạm ảnh lớn ở Chat là lỗi (Vinalift, lỗi số 123).
Kèm hai đường chờ lâu: nhịp của Trung tâm lúc vừa mở (YC-201), nút Kiểm lại (YC-198).
Chạy: python -X utf8 -B trung_tam/kiem/loi_man_kiem.py. Không có Node thì hai phần đầu nói rõ là chưa thử."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace as O

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
NODE = shutil.which('node') or next((p for p in (r'C:\Program Files\nodejs\node.exe',) if os.path.isfile(p)), None)
dat = tong = 0


def kt(ten, ok, them=''):
    global dat, tong
    tong += 1
    dat += bool(ok)
    print(('  đạt   ' if ok else '  SAI   ') + ten + ('' if ok else f'  {them}'))


def doc(p):
    with open(os.path.join(GOC, p), encoding='utf-8-sig') as f:
        return f.read()


def node(ma, vao):
    r = subprocess.run([NODE, '-e', ma], input=json.dumps(vao), capture_output=True, text=True, encoding='utf-8', timeout=120)
    return json.loads(r.stdout) if r.returncode == 0 else {'hong': r.stderr[-600:]}


# ---------- Trang dự án, hỏi ở tiến trình riêng vì mỗi dự án nạp một khai báo ----------
HOI = """import json, os, sys
sys.path.insert(0, os.path.join(sys.argv[1], 'loi'))
from crm import giao_dien as g, goi
js = g._JS.findall(g._doc('index.html'))
chu = {p: goi._GHI_CHU.sub('', g._doc(p)) for p in js}
co = {goi.ten(p) for p in js}
import re
thieu = sorted({(goi.ten(p), h) for t, ds in g.HAM.items() if t not in co for h in ds for p, s in chu.items() if re.search(r'\\bApp\\.%s\\(' % h, s)})
print(json.dumps({'tep': [os.path.relpath(g._duong(p), sys.argv[1]).replace(os.sep, '/') for p in js], 'thieu': thieu}))"""


def trang(ma):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', HOI, GOC], env={**os.environ, 'CRM_DU_AN': os.path.join(GOC, 'du_an', ma)}, capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


# Lối vào chỉ vẽ ở loại dự án kia: nút nhập khách, việc cho khách ở bán lẻ; thêm bài nội dung ở Dịch vụ
LOI_KIA = {'dich_vu': {('cai-dat', 'nhapKhach'), ('khoi-dong', 'themViec')}, 'ban_le': {('khoi-dong', 'suaBai')}}
DU_AN = sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(GOC, 'du_an', '*', 'du_an.json')) if '_mau' not in f)
TRANG = {ma: trang(ma) for ma in DU_AN}
for ma, t in TRANG.items():
    la = {tuple(x) for x in t['thieu']} - LOI_KIA['dich_vu' if json.loads(doc(f'du_an/{ma}/du_an.json')).get('loai') == 'dich_vu' else 'ban_le']
    kt(f'{ma}: hàm gọi khi bấm mới tải đều có tệp trong trang', not la, sorted(la))

# ---------- Trùng tên khai báo ----------
TT = [p for p in sorted(glob.glob(os.path.join(GOC, 'trung_tam', 'web', 'js', '*.js'))) if os.path.basename(p) not in ('vao.js', 'doi-tac.js')]  # trang đăng nhập, cổng đối tác: trang riêng, không nạp cùng
TT = [os.path.relpath(p, GOC).replace(os.sep, '/') for p in TT]
GOP = r"""const vm = require('vm'), v = JSON.parse(require('fs').readFileSync(0, 'utf8')), ra = {};
for (const [k, ds] of Object.entries(v)) { try { new vm.Script(ds.join('\n;\n')); ra[k] = ''; } catch (e) { ra[k] = String(e.message); } }
console.log(JSON.stringify(ra));"""
if NODE:
    from trung_tam import tep
    chung = [os.path.relpath(tep._duong('/tt/js/' + t), GOC).replace(os.sep, '/') for t in tep.JS]
    bo = {'Trung tâm, kể cả tệp tải khi bấm': list(dict.fromkeys([*chung, *TT]))}
    chat = [os.path.relpath(tep._duong(t), GOC).replace(os.sep, '/') for t in tep.CHAT]
    chat += sorted({os.path.relpath(tep._duong(f'/tt/js/{t}.js'), GOC).replace(os.sep, '/') for p in [*chat, *glob.glob(os.path.join(GOC, 'loi', 'web', 'js', '*.js'))] for t in re.findall(r"taiJs\('/tt/js/([\w-]+)\.js'\)", doc(p)) if t != 'trao-doi-goi'})  # tệp của Trung tâm mà trang dự án tải khi bấm
    bo |= {f'{ma}, kể cả gói Chat': list(dict.fromkeys([*t['tep'], *chat])) for ma, t in TRANG.items()}
    kq = node(GOP, {k: [doc(p) for p in ds] for k, ds in bo.items()})
    for k in bo:
        kt(f'không tệp nào khai trùng tên với tệp khác cùng trang: {k}', kq.get(k) == '', kq.get(k, kq.get('hong')))
    thu = node(GOP, {'trùng': ['const a = 1;', "'use strict';\nconst b = 2, a = 3;"], 'không': ['const a = 1;', '{ const a = 2; }']})
    kt('phép thử trên bắt được tên trùng, không báo nhầm tên nằm trong khối', 'already been declared' in thu.get('trùng', '') and thu.get('không') == '', thu)

    # ---------- Bấm nút bỏ ảnh ----------
    BAM = r"""const v = JSON.parse(require('fs').readFileSync(0, 'utf8')), vm = require('vm'), ra = {}; let nghe;
const document = { addEventListener: (_, f) => { nghe = f; }, querySelector: () => null };
vm.runInNewContext(v.ham + '\n' + v.dong, { document, Event: class { } });
for (const [t, nut] of Object.entries(v.nut)) { const b = { closest: s => s === '[data-o-anh]' ? null : nut.includes(s.slice(1, -1)) ? b : null }; try { nghe({ target: b }); ra[t] = ''; } catch (e) { ra[t] = e.message; } }
console.log(JSON.stringify(ra));"""
    core = doc('loi/web/js/core.js')
    dong = next(d for d in core.split('\n') if d.startswith('document.addEventListener') and "closest?.('[data-bo-anh]')" in d)
    ham = next(d for d in core.split('\n') if d.startswith('const $ = '))
    nut = {}
    for t in ('viec-chung', 'trao-doi-soan'):
        m = re.search(r'<button type="button" (data-[\w-]+="\$\{\w\}") aria-label="Bỏ ảnh', doc(f'trung_tam/web/js/{t}.js'))
        nut[t] = m[0]
    kq = node(BAM, {'ham': ham, 'dong': dong, 'nut': nut})
    kt('bấm bỏ ảnh trong Chat và ô giao việc: phần ô ảnh của core.js không nhận nhầm', kq == dict.fromkeys(nut, ''), kq)
    kq = node(BAM, {'ham': ham, 'dong': dong, 'nut': {'x': '<button data-bo-anh>'}})
    kt('phép thử trên bắt được khi nút lạ mang tên cũ', 'querySelector' in kq.get('x', ''), kq)
    # ---------- Tệp sau dùng hằng của tệp trước (Luồng GitHub, lỗi số 113, YC-148): phải nạp lần lượt ----------
    THEO = r"""const v = JSON.parse(require('fs').readFileSync(0, 'utf8')), vt = []; const document = { head: { append() { } }, createElement: () => ({}) };
const taiJs = u => { vt.push('bat ' + u); return new Promise(x => setTimeout(() => { vt.push('xong ' + u); x(); }, u.includes('mot') ? 30 : 1)); };
const f = new Function('document', 'taiJs', v.dong + ' return plTaiTheo;')(document, taiJs); f(['mot', 'hai']).then(() => console.log(JSON.stringify(vt)));"""
    kq = node(THEO, {'dong': next(d for d in doc('trung_tam/web/js/pl-the.js').split('\n') if d.startswith('const plTaiTheo = '))})
    kt('tệp sau chỉ chạy khi tệp trước đã xong, kể cả tệp trước tải lâu hơn', kq == ['bat /tt/js/mot.js', 'xong /tt/js/mot.js', 'bat /tt/js/hai.js', 'xong /tt/js/hai.js'], kq)
    ds = re.search(r"q\.the === 'github'\) return [^;]*?plTaiTheo\(\[([^\]]+)\]\)", doc('trung_tam/web/js/phong-lap-trinh.js'))
    kt('Luồng GitHub nạp theo thứ tự: màu trước, cảnh sau, màn cuối', ds and [t for t in re.findall(r"'([\w-]+)'", ds[1]) if t in ('cau-truc-5d-canh', 'pl-github-canh', 'pl-github')] == ['cau-truc-5d-canh', 'pl-github-canh', 'pl-github'], ds)
else:
    print('  CHƯA THỬ: máy này không có Node, bỏ qua phần trùng tên và phần bấm nút')

# ---------- Nhịp lúc vừa mở ----------
from trung_tam import suc_khoe, tep  # noqa: E402

khoa = tep._bo._khoa
khoa.acquire()  # luồng mở máy đang gộp giao diện
try:
    ra = []
    t = threading.Thread(target=lambda: ra.append(suc_khoe.nhip(None)), daemon=True)
    t.start()
    t.join(1)
    kt('máy vừa mở, đang gộp giao diện: nhịp trả lời ngay, đã báo bản', len(ra) == 1 and len(ra[0]['ban']) == 8, ra)
finally:
    khoa.release()
t.join(20)
tep.trang()
kt('gộp xong: nhịp báo đúng bản của trang', suc_khoe.nhip(None) == {'ban': tep.ban()} == ra[0] and len(tep.ban()) == 8, suc_khoe.nhip(None))
if NODE:
    d = re.search(r'ban && d\.ban[^;]*coBan\(\)[^;]*;', doc('loi/web/js/core.js'))
    NHAN = r"""const v = JSON.parse(require('fs').readFileSync(0, 'utf8')), f = new Function('ban', 'd', 'let n = 0; const coBan = () => { n = 1; }; ' + v.dong + ' return [ban, n];');
console.log(JSON.stringify(v.ca.map(([b, m]) => f(b, { ban: m }))));"""
    kq = d and node(NHAN, {'dong': d[0], 'ca': [['a', ''], ['', ''], ['', 'a'], ['a', 'a'], ['a', 'b']]})
    kt('trang đang mở: chưa rõ bản thì không mời tải lại, bản khác mới mời', kq == [['a', 0], ['', 0], ['a', 0], ['a', 0], ['a', 1]], kq)

# ---------- Nút Kiểm lại ----------
x, cho, cu = O(host='x'), threading.Event(), (suc_khoe._kiem_het, suc_khoe.CHO_TRA)
try:
    suc_khoe.CHO_TRA, suc_khoe._kiem_het = .3, lambda x: cho.wait(20)
    luc = time.monotonic()
    kq = suc_khoe.kiem_ngay(x)
    kt('kiểm lâu: người bấm được trả lời đúng hạn, biết là còn kiểm tiếp', kq == {'ok': True, 'dang': True} and time.monotonic() - luc < 2, kq)
    try:
        suc_khoe.kiem_ngay(x)
        ma = 200
    except suc_khoe.Loi as e:
        ma = e.code
    kt('đang kiểm ngầm mà bấm nữa: không chạy chồng', ma == 409, ma)
    cho.set()
    het = time.monotonic() + 5
    while suc_khoe._dang_kiem.locked() and time.monotonic() < het:
        time.sleep(.02)
    suc_khoe._kiem_het = lambda x: None
    kt('xong lượt ngầm thì bấm lại được, trả như cũ', suc_khoe.kiem_ngay(x) == {'ok': True})

    def hong(x):
        raise suc_khoe.Loi('ổ đĩa đầy')
    suc_khoe._kiem_het = hong
    try:
        suc_khoe.kiem_ngay(x)
        cau = ''
    except suc_khoe.Loi as e:
        cau = e.msg
    kt('kiểm hỏng khi người bấm còn chờ: báo lỗi, không kẹt khóa', cau == 'ổ đĩa đầy' and not suc_khoe._dang_kiem.locked(), cau)
finally:
    suc_khoe._kiem_het, suc_khoe.CHO_TRA = cu

# ---------- Lượt Kiểm lại hỏng, tắt máy giữa chừng: giữ trọn kết quả cũ, màn nói rõ ----------
cu = {k: getattr(suc_khoe, k) for k in ('_tep', 'kiem_du_lieu', '_https', '_do_ma_nen')}, suc_khoe.giam_sat.dung_luong, suc_khoe.giam_sat.soi_ma
with tempfile.TemporaryDirectory() as tam:
    try:
        suc_khoe._tep = lambda: os.path.join(tam, 'do.db')
        suc_khoe._https, suc_khoe._do_ma_nen, suc_khoe.giam_sat.soi_ma = lambda c, x: None, lambda: None, lambda: None
        lan = [1]
        suc_khoe.kiem_du_lieu = lambda: {'lan': lan[0]}
        suc_khoe.giam_sat.dung_luong = lambda *a: {'lan': lan[0], 'ngoai': {'a': 1}}
        c = suc_khoe.mo()
        xem = lambda: (suc_khoe.doc_kiem(c, 'du_lieu')[1].get('lan'), suc_khoe.doc_kiem(c, 'dung_luong')[1].get('lan'))  # noqa: E731
        luot = lambda: suc_khoe._luot_kiem(c)  # noqa: E731
        kt('chưa kiểm lần nào: không báo hỏng', luot() == {'kiem_luc': '', 'kiem_dang': False, 'kiem_hong': ''}, luot())
        suc_khoe.kiem_ngay(x)
        kt('kiểm xong: có giờ xong, không báo hỏng', xem() == (1, 1) and luot()['kiem_luc'] and not luot()['kiem_hong'], luot())
        c.execute("UPDATE kiem SET luc='2020-01-01T08:00:00'")

        def hong_sau(*a):
            raise OSError('ổ đĩa lỗi')
        lan[0] = 2
        for ten, noi, ham in (('đo ổ đĩa', suc_khoe.giam_sat, 'dung_luong'), ('soi mã', suc_khoe.giam_sat, 'soi_ma')):
            giu = getattr(noi, ham)
            setattr(noi, ham, hong_sau)
            try:
                suc_khoe.kiem_ngay(x)
            except OSError:
                pass
            setattr(noi, ham, giu)
            kt(f'hỏng ở bước {ten}: giữ trọn kết quả cũ, giờ xong là lượt cũ, báo lượt vừa rồi hỏng', xem() == (1, 1) and luot()['kiem_luc'] == '2020-01-01T08:00:00' and luot()['kiem_hong'] > '2026', (xem(), luot()))
        suc_khoe._dang_kiem.acquire()
        kt('đang chạy thì báo đang kiểm, chưa báo hỏng', luot()['kiem_dang'] and not luot()['kiem_hong'], luot())
        suc_khoe._dang_kiem.release()
        suc_khoe.kiem_ngay(x)
        kt('kiểm lại xong: hết báo hỏng, kết quả mới đủ cả hai', xem() == (2, 2) and not luot()['kiem_hong'] and luot()['kiem_luc'] > '2026', (xem(), luot()))
        c.close()
    finally:
        for k, v in cu[0].items():
            setattr(suc_khoe, k, v)
        suc_khoe.giam_sat.dung_luong, suc_khoe.giam_sat.soi_ma = cu[1:]
js = doc('trung_tam/web/js/suc-khoe.js')
kt('màn Sức khỏe ghi giờ kiểm xong và câu báo lượt hỏng', 'luc(d.kiem_luc)' in js and 'luc(d.kiem_hong)' in js)
print(f'loi_man_kiem.py: {dat}/{tong} đạt')
sys.exit(dat != tong)
