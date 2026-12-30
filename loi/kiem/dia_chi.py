"""Gợi ý địa chỉ giao: danh mục đủ và khớp tên tỉnh với Bản đồ giao hàng, tìm theo tên mới, tên cũ, chữ tắt, không dấu; không bật bừa theo tên đường, số nhà."""
import json
import os
import shutil
import subprocess

from crm import ban_do
from crm.core import ROOT

THU = r"""
const fs = require('fs'), tep = process.argv.slice(-2);
global.window = global; global.App = {};
for (const t of tep) (0, eval)(fs.readFileSync(t, 'utf8'));
const cau = JSON.parse(fs.readFileSync(0, 'utf8')), D = window.DIA_CHI, hien = [];
for (const [t, w] of D.moi) { const x = w.split('|')[0].slice(1); hien.push([t, App.timDiaChi(`Phường ${x}, ${t}`).ds.find(y => y.moi && y.tinh === t)?.chu || '']); }
for (const [t, i, w] of D.cu) { const [h, p] = w.split(';')[0].split(':'); hien.push([D.moi[i][0], App.timDiaChi(`Phường ${p.split('|')[0].split('=')[0].slice(1)}, ${h.slice(1)}, ${t}`).ds.find(y => !y.moi && y.tinh === t)?.chu || '']); }
const nay = D.cu.flatMap(([, i, w]) => w.split(';').flatMap(h => h.slice(h.indexOf(':') + 1).split('|').map(p => (p.split('=')[1] || '').split(',').every(n => n !== '' && +n < D.moi[i][1].split('|').length))));
console.log(JSON.stringify({ hien, moi: D.moi.reduce((a, [, w]) => a + w.split('|').length, 0), cu: nay.length, sai: nay.filter(x => !x).length,
  tim: cau.map(c => { const r = App.timDiaChi(c), t = App.tachDiaChi(c); return { dau: c.slice(0, r.tu), ds: r.ds.map(x => [x.chu, x.moi, (x.nay || []).map(y => y.chu)]), tach: t && [t.nha, t.noi] }; }) }));
"""


def kiem(t):
    ok = t.ok
    js = os.path.join(ROOT, 'web', 'js')
    chu = open(os.path.join(js, 'don.js'), encoding='utf-8').read()
    ok('ô địa chỉ giao có gắn gợi ý', "'dialog [name=address]', o => App.goiDiaChi(o)" in chu)
    if not shutil.which('node'):
        ok('máy không có node: bỏ qua phần tìm địa chỉ', True)
        return
    cau = ['12 Trần Phú, mộ lao', '12 tran phu mo lao ha dong', '45 ngõ 3 Dịch Vọng Hậu, Cầu Giấy, HN', 'số 8 phường 5, quận 3, hcm', 'P5, Q3, TPHCM', '15 ngõ 5', '20 Nguyễn', '', '   ',
           '12 Trần Phú, Phường Hà Đông, Hà Nội', 'Phường Hà Đông, Hà Nội', 'Thôn 2, Xã Quan Sơn, Tỉnh Thanh Hóa', 'xa quan son, thanh hoa', '<b>x</b>, ba đình', 'a' * 400, "Thôn 1, Ea Drăng, Ea H'leo, Đắk Lắk"]
    r = subprocess.run(['node', '-e', THU, 'x', os.path.join(js, 'dia-chi-du-lieu.js'), os.path.join(js, 'dia-chi.js')], input=json.dumps(cau), capture_output=True, text=True, encoding='utf-8', timeout=60)
    ok('chạy được phần tìm địa chỉ', r.returncode == 0, r.stderr[-600:])
    if r.returncode:
        return
    kq = json.loads(r.stdout)
    ok('đủ 3.321 phường, xã mới; mọi phường, xã cũ đều có nơi mới', kq['moi'] == 3321 and kq['cu'] == 10035 and not kq['sai'], (kq['moi'], kq['cu'], kq['sai']))
    ten = lambda i: ban_do.TEN_TINH[i].removeprefix('TP. ') if i < ban_do.CHUA_RO else ''  # noqa: E731
    lech = [(tinh, c) for tinh, c in kq['hien'] if not c or ten(ban_do.tinh_cua('12 Trần Phú, ' + c)) != tinh]
    ok('địa chỉ chọn từ gợi ý của 34 tỉnh mới, 63 tỉnh cũ: Bản đồ giao hàng đọc ra đúng tỉnh', len(kq['hien']) == 97 and not lech, lech[:6])
    k = dict(zip(cau, kq['tim']))
    co = lambda c, chu_: any(x[0] == chu_ for x in k[c]['ds'])  # noqa: E731
    ok('gõ tên phường cũ: ra địa chỉ cũ kèm phường mới, giữ nguyên số nhà', co(cau[0], 'Phường Mộ Lao, Quận Hà Đông, Hà Nội') and k[cau[0]]['dau'] == '12 Trần Phú, ' and all(x[1] or x[2] for x in k[cau[0]]['ds']), k[cau[0]])
    ok('gõ không dấu, không phẩy vẫn ra', co(cau[1], 'Phường Mộ Lao, Quận Hà Đông, Hà Nội') and k[cau[1]]['dau'] == '12 tran phu ', k[cau[1]])
    ok('chữ tắt HN, TPHCM', k[cau[2]]['tach'] == ['45 ngõ 3', 'Dịch Vọng Hậu, Cầu Giấy, HN'] and co(cau[4], 'Phường 5, Quận 3, TP. Hồ Chí Minh'), (k[cau[2]], k[cau[4]]))
    ok('phường tên số tách đúng', k[cau[3]]['tach'] == ['số 8', 'phường 5, quận 3, hcm'], k[cau[3]])
    ok('số nhà, tên đường, ô trống không bật gợi ý', not any(k[c]['ds'] for c in ('15 ngõ 5', '20 Nguyễn', '', '   ', 'a' * 400)), [k[c]['ds'][:2] for c in ('15 ngõ 5', '20 Nguyễn')])
    ok('địa chỉ mới đủ phần: tách đúng hai phần', k[cau[9]]['tach'] == ['12 Trần Phú', 'Phường Hà Đông, Hà Nội'], k[cau[9]]['tach'])
    ok('thiếu số nhà: phần số nhà để trống', k[cau[10]]['tach'] == ['', 'Phường Hà Đông, Hà Nội'], k[cau[10]]['tach'])
    ok('xã tên có chữ Quan không bị cắt', all(k[c]['tach'] and k[c]['tach'][1].lower().startswith('x') for c in cau[11:13]), [k[c]['tach'] for c in cau[11:13]])
    ok('tên có dấu nháy, chữ H đứng riêng vẫn ra', co(cau[15], "Thị trấn Ea Drăng, Huyện Ea H'leo, Đắk Lắk"), k[cau[15]])
    ok('câu chưa đủ phường, tỉnh thì không tách', k[cau[0]]['tach'] is None and k[cau[13]]['tach'] is None)
