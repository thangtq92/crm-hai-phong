"""Màn hình gặp câu từ chối vì chưa có quyền thì thôi hỏi, không gọi mãi. Dùng bằng bàn phím: vẽ lại, đóng hộp, mở lịch thì không mất chỗ đang đứng. Chạy mã thật của loi/web/js/core.js trong Node, trình duyệt giả tối thiểu.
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
vm.runInContext(process.argv.slice(2).map(f => fs.readFileSync(f, 'utf8')).join('\n') + '\n;globalThis.__ = { api, App, camLai, ve, moLich };', ctx);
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
  /* Bàn phím: khối giả gồm các nút thật sự nhận được tiêu điểm */
  const { ve, moLich } = ctx.__, than = document.body, goc0 = document.querySelectorAll; let nut = [], phim = true; document.activeElement = than;
  const taoNut = (chu, dl, khoa = false) => ({ tagName: 'BUTTON', id: '', name: '', type: 'button', dataset: dl, textContent: chu, disabled: khoa, isConnected: true, parentElement: null, getAttribute: () => null, closest: () => null, matches: s => s === ':focus-visible' && phim, focus() { if (!this.disabled) document.activeElement = this; } });
  const khoi = moi => ({ contains: x => nut.includes(x), set innerHTML(v) { if (nut.includes(document.activeElement)) document.activeElement = than; nut = moi(); } });
  document.querySelectorAll = s => s === 'BUTTON' ? nut : [];
  const veLai = (truoc, i, sau) => { nut = truoc; document.activeElement = nut[i]; ve(khoi(() => sau), ''); return document.activeElement; };
  const hai = () => [taoNut('Hôm nay', { ky: 'nay' }), taoNut('Tháng này', { ky: 'thang' })];
  let n = hai(); kt('bàn phím: khối vẽ lại thì vẫn đứng ở đúng nút vừa bấm', veLai(hai(), 1, n) === n[1]);
  n = [taoNut('Tuần trước', { ngay: '2026-12-15' }), taoNut('Tuần sau', { ngay: '2026-12-29' })];
  kt('bàn phím: nút đổi giá trị nhưng cùng tên thì vẫn tìm ra', veLai([taoNut('Tuần trước', { ngay: '2026-12-22' }), taoNut('Tuần sau', { ngay: '2027-01-05' })], 0, n) === n[0]);
  kt('bàn phím: nhiều nút giống hệt mà đã bớt đi một thì không đoán', veLai([taoNut('Xóa', {}), taoNut('Xóa', {})], 0, [taoNut('Xóa', {})]) === than);
  phim = false; kt('bấm chuột thì không tự đưa tiêu điểm', veLai(hai(), 1, hai()) === than); phim = true;
  document.querySelectorAll = goc0; document.activeElement = than;
  const dat = {}; let trong = ''; const tao0 = document.createElement, hop = (tim) => { const e = el(); e.setAttribute = (k, v) => { dat[k] = v; }; e.querySelector = tim; Object.defineProperty(e, 'innerHTML', { set: v => { trong = v; }, get: () => trong }); return e; };
  document.createElement = () => hop(() => el()); App.modal({ tieuDe: 'Thử', than: '' });
  kt('hộp thoại có tên lấy từ tiêu đề', dat['aria-labelledby'] && trong.includes(`<h2 id="${dat['aria-labelledby']}">Thử</h2>`), JSON.stringify(dat));
  let dung = ''; document.createElement = () => hop(s => Object.assign(el(), { focus: () => { dung = s; } }));
  const mo = el(); mo.closest = s => s === '.thanh-ky' ? { dataset: { k: 'nay', tu: '2026-12-28', den: '2026-12-28', ds: 'nay,thang', toiDa: '366' } } : null; moLich(mo, () => { });
  kt('mở bảng chọn ngày thì tiêu điểm vào trong bảng', dung.startsWith('[data-lk]'), dung); document.createElement = tao0;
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
print('Màn hình thôi hỏi khi không có quyền, dùng được bằng bàn phím:', f'{len(kq)} phép ĐẠT HẾT' if not sai else f'{len(sai)} phép kiểm sai')
sys.exit(bool(sai))
