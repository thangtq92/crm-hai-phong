"""Rút gọn mã giao diện (loi/crm/gon_ma.py): bỏ chú thích mà không đổi cách chạy.
Chạy: python -X utf8 -B trung_tam/kiem/gon_ma_kiem.py. Có Node thì so cây cú pháp mọi tệp giao diện trước và sau khi gọn; không có Node thì nói rõ là chưa so."""
import glob
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
s = importlib.util.spec_from_file_location('gon_ma', os.path.join(GOC, 'loi', 'crm', 'gon_ma.py'))
gon_ma = importlib.util.module_from_spec(s)
s.loader.exec_module(gon_ma)
sai = []


def kt(ten, dung, them=''):
    if not dung:
        sai.append(ten)
        print('  SAI  ', ten, str(them)[:600])


# Mỗi dòng: mã vào, chỗ phải còn nguyên, chỗ phải mất
CA = [
    ("const a = 'http://x.vn/a'; // bí mật", ["'http://x.vn/a'"], ['bí mật']),
    ('const a = "/* giữ */"; /* bỏ này */ b();', ['"/* giữ */"', 'b()'], ['bỏ này']),
    ('const t = `// giữ ${f("}") /* bỏ này */} /* giữ nốt */`;', ['`// giữ ${', '/* giữ nốt */`', '"}"'], ['bỏ này']),
    ('const t = `a ${x ? `trong // giữ ${y}` : ""} b`; // bỏ này', ['`trong // giữ ${y}`'], ['bỏ này']),
    ('s.replace(/[/"`]/g, "x"); // bỏ này', ['/[/"`]/g'], ['bỏ này']),
    ('s.split(/\\/\\*/); /* bỏ này */', ['/\\/\\*/'], ['bỏ này']),
    ('const c = a / b / d; // bỏ này', ['a / b / d'], ['bỏ này']),
    ('if (x) /re"x/.test(y); // bỏ này', ['/re"x/.test(y)'], ['bỏ này']),
    ('const c = (a + b) / 2; const d = "/"; // bỏ này', ['/ 2', '"/"'], ['bỏ này']),
    ('const f = () => /ab c/.test(x); // bỏ này', ['/ab c/.test(x)'], ['bỏ này']),
    ('return /a  b/.exec(x) // bỏ này', ['/a  b/'], ['bỏ này']),
    ("const d = 'it\\'s // giữ'; // bỏ này", ["'it\\'s // giữ'"], ['bỏ này']),
    ('a = b\n// bỏ này\n++c', ['a = b\n', '++c'], ['bỏ này']),
    ('x = a + +b; y = a - -b; z = i++ + 1;', ['a + +b', 'a - -b', 'i++ + 1'], []),
]
for vao, con, mat in CA:
    ra = gon_ma.js(vao)
    gon = lambda t: re.sub(r'(?<=[=;]) | (?=[=])', '', t)  # noqa: E731 - dấu cách cạnh = được phép mất
    kt('đúng với: ' + vao[:50], all(gon(c) in gon(ra) for c in con) and not any(m in ra for m in mat), ra)
    kt('giữ số dòng: ' + vao[:50], ra.count('\n') == vao.count('\n'), ra)
for hong in ('const a = `chưa đóng', 'f(1, [2)', "'chưa đóng", 'a }', '\x01 a // b'):
    kt('mã đọc không trọn thì trả nguyên bản', gon_ma.js(hong) == hong, gon_ma.js(hong))
kt('css: bỏ chú thích, giữ chuỗi, giữ dấu cách giữa bộ chọn', gon_ma.css('/* bỏ */\n.a .b {\n  content: "/* giữ */";\n}\n') == '.a .b {\ncontent: "/* giữ */";\n}\n', gon_ma.css('/* bỏ */\n.a .b {\n  content: "/* giữ */";\n}\n'))

TEP = sorted(p for g in ('loi/web/js/*.js', 'trung_tam/web/js/*.js', 'du_an/*/web/js/*.js', 'du_an/*/js/*.js') for p in glob.glob(os.path.join(GOC, *g.split('/'))))
goc, moi, khong_doi = {}, {}, []
for p in TEP:
    with open(p, encoding='utf-8-sig') as f:
        goc[p] = f.read()
    moi[p] = gon_ma.js(goc[p])
    if moi[p] == goc[p] and re.search(r'(?m)^\s*//', goc[p]):
        khong_doi.append(os.path.basename(p))
kt('có đủ tệp để kiểm', len(TEP) > 150, len(TEP))
kt('mọi tệp đều gọn được, không tệp nào phải trả nguyên bản', not khong_doi, khong_doi)
kt('mọi tệp giữ nguyên số dòng, để Sổ lỗi tìm lại đúng dòng trong mã gốc', not [p for p in TEP if goc[p].count('\n') != moi[p].count('\n')])
kt('nhẹ đi thấy rõ', sum(map(len, moi.values())) < sum(map(len, goc.values())) * .93, (sum(map(len, goc.values())), sum(map(len, moi.values()))))

SO = r"""
const fs = require('fs'), [tep, co] = process.argv.slice(2), ds = JSON.parse(fs.readFileSync(tep, 'utf8')), vm = require('vm');
let a = null; try { a = require('internal/deps/acorn/acorn/dist/acorn'); } catch { }
const cay = s => JSON.stringify(a.parse(s, { ecmaVersion: 'latest', sourceType: 'script', allowReturnOutsideFunction: true }), (k, v) => k === 'start' || k === 'end' ? undefined : typeof v === 'bigint' || v instanceof RegExp ? String(v) : v);
const kq = { cay: !!a, sai: [] };
for (const [p, x, y] of ds) { try { new vm.Script(y); if (a && cay(x) !== cay(y)) kq.sai.push(p + ': khác cây cú pháp'); } catch (e) { kq.sai.push(p + ': ' + e.message); } }
console.log(JSON.stringify(kq));
"""
node = shutil.which('node') or next((p for p in (r'C:\Program Files\nodejs\node.exe',) if os.path.isfile(p)), None)
if node:
    with tempfile.TemporaryDirectory() as t:
        with open(os.path.join(t, 'so.cjs'), 'w', encoding='utf-8') as f:
            f.write(SO)
        with open(os.path.join(t, 'ds.json'), 'w', encoding='utf-8') as f:
            json.dump([[os.path.basename(p), goc[p], moi[p]] for p in TEP], f)
        r = subprocess.run([node, '--expose-internals', os.path.join(t, 'so.cjs'), os.path.join(t, 'ds.json')], capture_output=True, text=True, encoding='utf-8')
    kq = json.loads(r.stdout) if r.returncode == 0 else {'cay': False, 'sai': [r.stderr[-300:]]}
    kt(f'{len(TEP)} tệp: đúng cú pháp, cây cú pháp y như bản gốc', not kq['sai'] and kq['cay'], kq)
    print(f'  So cây cú pháp {len(TEP)} tệp bằng Node')
else:
    print('  CHƯA so cây cú pháp: máy này không có Node')
print('Rút gọn mã giao diện:', 'ĐẠT HẾT' if not sai else f'{len(sai)} phép kiểm sai')
sys.exit(bool(sai))
