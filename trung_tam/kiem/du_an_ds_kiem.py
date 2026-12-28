"""Danh sách ở màn Dự án (web/js/du-an-ds.js): vẽ xong không được tự sửa đường dẫn. Người dùng có thể đã sang màn khác trong lúc chờ số,
sửa đường dẫn lúc đó thì đang đứng ở Bảng công mà địa chỉ ghi Dự án. Chạy: python -X utf8 -B trung_tam/kiem/du_an_ds_kiem.py"""
import json
import os
import shutil
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
JS = r"""
const fs = require('fs'), kq = [], duong = [];
const kt = (ten, dung, them) => kq.push([ten, !!dung, String(them ?? '')]);
globalThis.App = { DaDv: {}, me: { id: 1 }, chiaTrang: () => () => {} };
globalThis.html = () => ''; globalThis.ve = () => {}; globalThis.icon = () => ''; globalThis.chon = () => ''; globalThis.trong = () => '';
globalThis.fmt = { so: String, gio: String }; globalThis.nho = { lay: () => '', dat: () => {} }; globalThis.dienThoai = () => false; globalThis.tre = f => f;
globalThis.Tam = { nhom: () => '' }; globalThis.$$ = () => []; globalThis.$ = s => s === '[data-ds]' || s === '[data-nhom-da]' ? {} : null;
globalThis.history = { state: null, replaceState: (s, t, u) => duong.push(u) };
globalThis.api = { get: async () => ({ ds: [1, 2].map(i => ({ ma: 'm' + i, ten: 'Dự án ' + i, mo_ta: '', loai: 'ban_le', bat: 1, trang_thai: 'chay', viec: {}, nguoi: 0 })) }) };
(async () => {
  (0, eval)(fs.readFileSync(process.argv[2], 'utf8'));
  const el = {}; await App.DaDs(el, { nhom: 'can' }, () => '');
  kt('vẽ xong không tự sửa đường dẫn', duong.length === 0, duong);
  el.onclick({ target: { closest: s => s === '[data-loc-da]' ? { dataset: { locDa: 'chay' } } : null } });
  kt('bấm ô lọc thì đường dẫn đổi theo', duong.length === 1 && duong[0] === '#du-an?nhom=chay', duong);
  console.log(JSON.stringify(kq));
})().catch(e => console.log(JSON.stringify([['chạy được phần thử', false, e.stack]])));
"""
node = shutil.which('node')
if not node:
    print('Danh sách Dự án: CHƯA thử, máy này không có Node')
    sys.exit(0)
r = subprocess.run([node, '-', os.path.join(GOC, 'trung_tam', 'web', 'js', 'du-an-ds.js')], input=JS, capture_output=True, text=True, encoding='utf-8', timeout=60)
kq = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else [['chạy được phần thử', False, r.stderr[-900:]]]
sai = [k for k in kq if not k[1]]
for ten, _, them in sai:
    print('  SAI  ', ten, them[:700])
print(f'du_an_ds_kiem.py: {len(kq) - len(sai)}/{len(kq)} đạt')
sys.exit(bool(sai))
