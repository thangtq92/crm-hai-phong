"""Thanh dưới trên điện thoại đổi theo nhóm chức năng đang mở, ưu tiên màn hay dùng (YC-153). Chạy mã thật của loi/web/js/khung-app.js trong Node.
Chạy: python3 -X utf8 -B trung_tam/kiem/thanh_duoi_kiem.py. Không có Node thì nói rõ là chưa thử phần chạy mã."""
import json
import os
import re
import shutil
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MA = r"""
const vm = require('vm'), fs = require('fs'), kq = [], kt = (ten, dung, them) => kq.push([ten, !!dung, String(them ?? '')]);
let ngay = 20000, kho = {}, o = [], ve_ = 0; const D = class extends Date { static now() { return ngay * 864e5 + 5; } };
const thanh = { contains: () => false }, khung = { classList: { contains: () => false } }, document = { documentElement: { classList: { toggle() { }, contains: () => false } }, addEventListener() { }, activeElement: null };
const ctx = { document, console, Date: D, JSON, Math, setTimeout, clearTimeout, performance, scrollY: 0, addEventListener() { }, matchMedia: () => ({ addEventListener() { } }), icon: () => '', dienThoai: () => true, on() { }, nho: { lay: k => kho[k] ?? null, dat: (k, v) => { kho[k] = v; } },
  $: s => s === '.khung' ? khung : s === '.duoi' ? thanh : null, $$: () => [], html: (c, ...v) => c.reduce((a, x, i) => a + x + (i < v.length ? Array.isArray(v[i]) ? v[i].join('') : v[i] : ''), ''),
  ve: (h, chu) => { ve_++; o = [...chu.matchAll(/data-nav="([^"]+)"|(CONG)/g)].map(m => m[1] || '+'); }, App: { pages: new Proxy({}, { get: (t, k) => ({ ten: k, icon: k }) }) } };
vm.createContext(ctx); vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
const { App } = ctx, NHOM = [['tq', 'viec', 'chat-nb', 'tin', 'lich'], ['don', 'hoan', 'kho', 'sp', 'kn'], ['cd']];
const mo = (them = {}) => App.thanhDuoi({ nhom: NHOM, ghim: [], macDinh: ['tq', 'viec', 'don', 'kho'], ten: i => i, o: 5, giua: '', khoa: 'a', ...them }), di = m => { App.doiThanhDuoi(m); return o.join(); };
mo(); let r = di('tq'); kt('máy chưa có lượt mở nào: các màn cùng nhóm trước, ô cuối là màn mặc định của nhóm khác', r === 'tq,viec,tin,lich,don', r);
r = di('don'); kt('sang nhóm khác thì thanh dưới đổi theo nhóm đó', r === 'don,hoan,kho,sp,tq', r);
r = di('kn'); kt('màn đang mở luôn có mặt trên thanh', r === 'don,hoan,kho,kn,tq', r);
let n = ve_; di('don'); di('kho'); kt('đi lại trong nhóm thì các ô đứng yên, không vẽ lại', ve_ === n && o.join() === 'don,hoan,kho,kn,tq', o);
di('la-ngoai-menu'); kt('màn không có trên menu giữ nguyên thanh và không được đếm', ve_ === n && !/la-ngoai/.test(kho.a), kho.a);
for (let i = 0; i < 6; i++) { di('kn'); di('sp'); } di('lich'); r = di('don'); kt('màn mở nhiều được đưa lên thay màn ít mở', /sp/.test(r) && /kn/.test(r) && !/hoan/.test(r), r);
const truoc = JSON.parse(kho.a); App.doiThanhDuoi('don'); App.doiThanhDuoi('don'); kt('vẽ lại cùng một màn không tính thêm lượt', JSON.parse(kho.a).don[0] === truoc.don[0]);
r = di('cd'); kt('nhóm ít màn thì lấy thêm màn hay dùng ở nhóm khác cho đủ năm ô', r.split(',').length === 5 && r.startsWith('cd,'), r);
kt('Chat đã có nút góc trên nên không chiếm ô ở màn khác', !/chat-nb/.test(di('tq')), o); kt('đang mở Chat thì Chat có mặt', /chat-nb/.test(di('chat-nb')), o);
kho = { a: '{"sp":[9,20000],"hoan":[3,20090]}' }; ngay = 20100; mo({ o: 3 }); r = di('kho'); kt('lượt mở cũ nhạt dần: màn dùng nhiều từ trăm ngày trước nhường màn mới dùng', /hoan/.test(r) && !/sp/.test(r), r);
kho = {}; mo({ ghim: ['kn', 'lich'] }); r = di('don'); kt('màn đã ghim được giữ chỗ trước', /kn/.test(r) && r.endsWith('lich'), r);
mo({ o: 4, giua: 'CONG' }); r = di('don'); kt('dự án: nút cộng nằm giữa bốn ô', o.length === 5 && o[2] === '+', r);
mo({ nhom: [['a', 'b'], ['chat-nb']] }); kt('có từ năm màn trở xuống thì hiện đủ, kể cả Chat', di('a') === 'a,b,chat-nb', o);
let hong = ''; for (const x of ['{', 'null', '5', '[]', '{"don":"x","hoan":[null],"kho":["a","b"]}']) { kho = { a: x }; try { mo(); if (di('don').split(',').length !== 5) hong = x; } catch (e) { hong = x + e.message; } }
kt('phần nhớ trên máy bị hỏng thì thanh vẫn hiện đủ', !hong, hong);
console.log(JSON.stringify(kq));
"""
dat = sai = 0


def kt(ten, dung, them=''):
    global dat, sai
    dat, sai = dat + bool(dung), sai + (not dung)
    print(f"  {'ĐẠT  ' if dung else 'SAI  '} {ten} {'' if dung else them}")


def doc(*p):
    with open(os.path.join(GOC, *p), encoding='utf-8') as f:
        return f.read()


if shutil.which('node'):
    p = subprocess.run(['node', '-e', MA, os.path.join(GOC, 'loi', 'web', 'js', 'khung-app.js')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    if p.returncode:
        kt('chạy được mã thanh dưới', False, p.stderr[-600:])
    else:
        for x in json.loads(p.stdout):
            kt(*x)
else:
    print('  CHƯA THỬ: máy không có Node, mới chỉ soát chữ trong mã')

for ten, tep in (('dự án', ('loi', 'web', 'js', 'khoi-dong.js')), ('Trung tâm', ('trung_tam', 'web', 'js', 'khoi-dong.js'))):
    s = doc(*tep)
    kt(f'{ten}: thanh dưới khai một lần, đổi trước khi đánh dấu màn đang mở', s.count('App.thanhDuoi({') == 1 and re.search(r"App\.doiThanhDuoi\([^;]+; \$\$\('\[data-nav\]'\)", s))
    kt(f'{ten}: không còn khối menu chung và nút Thêm cũ', 'data-them-man' not in s and re.search(r'<nav class="duoi"[^>]*></nav>', s) if ten == 'Trung tâm' else 'data-them-man' not in s)
    kt(f'{ten}: số lần mở nhớ riêng từng tài khoản', re.search(r"khoa: [^)]*hay-mo:[^)]*App\.me\.id", s))
kt('vẫn còn nút mở menu đủ màn ở góc trái', 'data-mo-ngan' in doc('loi', 'web', 'js', 'khung-app.js'))

print(f'Đạt {dat}, hỏng {sai}')
sys.exit(1 if sai else 0)
