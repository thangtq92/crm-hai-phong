"""Màn hình gặp câu từ chối vì chưa có quyền thì thôi hỏi, không gọi mãi. Chạy mã thật của loi/web/js/core.js trong Node, trình duyệt giả tối thiểu.
Chạy: python -X utf8 -B trung_tam/kiem/hoi_lai_kiem.py. Không có Node thì nói rõ là chưa thử."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MA = r"""
const vm = require('vm'), fs = require('fs'), nghe = {}, goi = [], hien = [];
const gia = () => new Proxy(function () { }, { get: (t, k) => k in t && k !== 'name' && k !== 'length' ? t[k] : k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? function* () { } : k === 'length' ? 0 : k === 'then' ? undefined : (t[k] = gia()), set: (t, k, v) => { t[k] = v; return true; }, apply: () => gia(), construct: () => gia(), has: () => true });
const el = () => { const e = gia(); e.dataset = {}; return e; };
const document = el(); document.documentElement = el(); document.documentElement.dataset = { goc: '/an-cung' }; document.hidden = false; document.querySelector = () => null; document.querySelectorAll = () => []; document.activeElement = null;
document.addEventListener = (k, f) => (nghe[k] ||= []).push(f); document.createElement = () => { const e = el(); hien.push(e); return e; };
let luc = 1e12; const D = class extends Date { static now() { return luc; } };
const LOI = { vai: 'Tài khoản của bạn chưa được mở chức năng này', duan: 'Bạn chưa được cấp vào dự án này', rieng: 'Khách này không phải của bạn' };
const tra = u => u.includes('/api/nhip') ? [403, LOI.duan] : u.includes('/api/cam') ? [403, LOI.vai] : u.includes('/khach/xem') ? (/id=[123]$/.test(u) ? [403, LOI.rieng] : [200]) : [200];
const ctx = { document, console, URLSearchParams, structuredClone, Map, Set, Date: D, AbortSignal, Event, setTimeout, clearTimeout, setInterval: () => 0, requestAnimationFrame: () => 0, matchMedia: () => ({ matches: false, addEventListener() { } }), navigator: { onLine: true }, performance,
  location: { hash: '#don', pathname: '/an-cung/', search: '', href: '' }, history: { replaceState(s) { this.state = s; }, pushState(s) { this.state = s; }, state: null }, localStorage: { getItem: () => null, setItem() { }, removeItem() { } }, sessionStorage: { getItem: () => null, setItem() { }, removeItem() { } }, innerWidth: 1200, innerHeight: 800, scrollY: 0, scrollTo() { },
  MutationObserver: class { observe() { } }, ResizeObserver: class { observe() { } }, IntersectionObserver: class { observe() { } }, HTMLElement: class { }, Element: class { }, HTMLDialogElement: class { }, CSS: { supports: () => true, escape: s => s }, getComputedStyle: () => el(),
  addEventListener: (k, f) => (nghe['w' + k] ||= []).push(f), dispatchEvent() { }, fetch: async u => { goi.push(u); const [ma, loi] = tra(u); return { ok: ma < 300, status: ma, headers: { get: () => null }, clone() { return this; }, text: async () => JSON.stringify(loi ? { loi } : { ok: 1 }), json: async () => (loi ? { loi } : { ban: '1', v: '' }) }; } };
ctx.window = ctx.self = ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(process.argv.slice(2).map(f => fs.readFileSync(f, 'utf8')).join('\n') + '\n;globalThis.__ = { api, App, camLai };', ctx);
const { api, App } = ctx.__, dem = k => goi.filter(u => u.includes(k)).length, thu = async u => { try { await api.get(u); return 200; } catch (e) { return e.ma; } }, kq = [];
const kt = (ten, dung, them) => kq.push([ten, !!dung, String(them ?? '')]);
(async () => {
  let r = []; for (let i = 0; i < 30; i++) r.push(await thu('/api/cam/dem'));
  kt('một đường không có quyền: gọi máy chủ đúng một lần', dem('/api/cam/dem') === 1 && r.every(x => x === 403), dem('/api/cam/dem'));
  for (let i = 0; i < 30; i++) await thu('/api/cam/tim?q=' + i);
  kt('đổi tham số liên tục cũng chỉ một lần', dem('/api/cam/tim') === 1, dem('/api/cam/tim'));
  r = []; for (const i of [1, 2, 3, 1, 4, 5]) r.push(await thu('/api/khach/xem?id=' + i));
  kt('không mở được khách của người khác thì vẫn mở được khách của mình', r.join() === '403,403,403,403,200,200' && dem('/khach/xem') === 5, r + ' | ' + dem('/khach/xem'));
  for (const f of nghe.whashchange) try { f({}); } catch { }
  await thu('/api/cam/dem'); kt('đổi màn thì được hỏi lại một lần', dem('/api/cam/dem') === 2, dem('/api/cam/dem'));
  await api.post('/api/luu', {}); await thu('/api/cam/dem'); kt('vừa lưu gì đó thì được hỏi lại một lần', dem('/api/cam/dem') === 3, dem('/api/cam/dem'));
  App.me = { id: 1 }; App.meta = {}; const n0 = hien.length;
  for (let i = 0; i < 180; i++) { luc += 20001; await App.nhip(); }
  kt('bị rút khỏi dự án mà trang còn mở một giờ: nhịp hỏi đúng một lần rồi thôi', dem('/an-cung/api/nhip') === 1, dem('/an-cung/api/nhip'));
  kt('có báo cho người dùng, đúng một lần', hien.slice(n0).filter(e => e.className === 'bao-ban').length === 1);
  console.log(JSON.stringify(kq)); process.exit(0);
})().catch(e => { console.log(JSON.stringify([['chạy được phần thử', false, e.stack]])); process.exit(0); });
"""
node = shutil.which('node') or next((p for p in (r'C:\Program Files\nodejs\node.exe',) if os.path.isfile(p)), None)
if not node:
    print('Màn hình thôi hỏi khi không có quyền: CHƯA thử, máy này không có Node')
    sys.exit(0)
with tempfile.TemporaryDirectory() as t:
    with open(os.path.join(t, 'thu.cjs'), 'w', encoding='utf-8') as f:
        f.write(MA)
    r = subprocess.run([node, os.path.join(t, 'thu.cjs'), *(os.path.join(GOC, 'loi', 'web', 'js', t) for t in ('core.js', 'noi-lai.js'))], capture_output=True, text=True, encoding='utf-8', timeout=90)
kq = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else [['mở được core.js', False, r.stderr[-900:]]]
sai = [k for k in kq if not k[1]]
for ten, _, them in sai:
    print('  SAI  ', ten, them[:700])
print('Màn hình thôi hỏi khi không có quyền:', f'{len(kq)} phép ĐẠT HẾT' if not sai else f'{len(sai)} phép kiểm sai')
sys.exit(bool(sai))
