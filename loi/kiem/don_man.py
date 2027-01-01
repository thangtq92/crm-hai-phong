"""Màn Đơn hàng, phần bày nút và bảng: thứ tự nút đầu màn, nút Lên đơn lúc đẩy đơn đang tắt, tiêu đề Thu COD, thanh việc khi tích chọn, tên in đậm."""
import json
import os
import re
import shutil
import subprocess

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web')

JS = r"""
const [ma, ds, dangTat] = JSON.parse(process.argv[1]);
const html = (s, ...v) => String.raw({ raw: s }, ...v);
console.log(JSON.stringify(ds.map(([ngoai, quyen]) => {
  const ra = [], App = { meta: { don_ngoai: ngoai }, co: q => quyen.includes(q), dayBat: () => !!ngoai?.day, dayKhai: () => 'day' in (ngoai || {}), modal: m => ra.push('giai_thich', m.than) };
  new Function('App', 'html', 'batDay', 'nutToi', 'dongKhiDi', dangTat)(App, html, () => ra.push('cho_bat', 'Lên đơn'), () => '', null);
  const { lenTat, giaiLenTat } = new Function('App', 'html', ma + '; return { lenTat, giaiLenTat };')(App, html);
  if (!lenTat()) return null;
  giaiLenTat(); return ra;
})));
"""


def _doc(*duong):
    with open(os.path.join(WEB, *duong), encoding='utf-8') as f:
        return f.read()


# Bấm Lên đơn hai lần lúc mạng chậm, rồi bấm lại khi hộp đang mở, rồi sau khi đóng hộp
JS_HAI_LAN = r"""
(async () => {
  let hop = 0, phieu = 0, tha, dlg;
  const App = { lam: async (n, f) => { await f(); return true; }, taiMeta: async () => {}, lamMoi() {}, modal() {} };
  const api = { get: () => new Promise(r => { tha = () => r({ noi: true, bat: false }); }) };
  const hopBat = (d, xong) => { hop++; dlg = { open: true, xong, addEventListener(t, f) { this.dong = () => { this.open = false; return f(); }; } }; return dlg; };
  const bat = new Function('App', 'api', 'G', 'hopBat', 'html', 'nutToi', 'dongKhiDi', 'location', '$', process.argv[1] + '; return batDay;')(App, api, '', hopBat, () => '', () => '', null, { hash: '#don' }, () => null);
  const a = bat(() => phieu++), b = bat(() => phieu++);
  tha(); await a; await b; await bat(() => phieu++);
  const mot = hop; await dlg.xong(); await dlg.dong();
  const c = bat(() => phieu++); tha(); await c; await dlg.dong();
  const truoc = [mot, phieu, hop];
  await dlg.xong(); const muon = phieu; /* đóng lúc chưa rõ, sau mới biết đã bật: vẫn mở phiếu */
  const e = bat(() => phieu++); tha(); await e; let doc; dlg.cho = new Promise(x => { doc = x; });
  await dlg.xong(); const dg = dlg.dong(); await null; const che = phieu; doc(); await dg; /* phiếu chờ đọc xong báo người bật trước */
  console.log(JSON.stringify([...truoc, muon, che, phieu]));
})();
"""


# Gửi lệnh bật: mất mạng thì hỏi lại trạng thái thật, không đoán; Để sau lúc đang gửi thì không đóng hộp
JS_BAT = r"""
(async () => {
  const mat = Object.assign(new Error('mạng'), { mang: 'cham' }), chan = Object.assign(new Error('Chọn kho'), { ma: 400 });
  const ca = async (loi, tra) => {
    let goi = 0, hoi = 0;
    const api = { post: async () => { goi++; if (loi) throw loi; return { kho: 'a' }; }, get: async () => { const t = tra[hoi++]; if (!t) throw mat; return t; } };
    const gui = new Function('api', 'G', 'AbortSignal', 'setTimeout', process.argv[1] + '; return guiBat;')(api, '', { timeout() {} }, f => queueMicrotask(f));
    try { const r = await gui('a'); return ['được', r.kho, goi, hoi]; } catch (e) { return [e.chuaRo ? 'chưa rõ' : 'lỗi', e.message, goi, hoi]; }
  };
  const on = { bat: true, kho: 'a', ds_kho: [] }, off = { bat: false };
  const kq = [await ca(null, []), await ca(mat, [null, on]), await ca(mat, [off]), await ca(mat, []), await ca(chan, [on])];
  let dong = 0, tha, bao = 0, them = 0, cau;
  const App = { modal: o => { if (o.luu) { App.o = o; return { focus() {}, thuDong() { dong++; this.nghe?.(); }, addEventListener(t, f) { this.nghe = f; } }; } cau = 1; return { addEventListener(t, f) { f(); } }; }, toast: () => bao++ };
  const hop = new Function('App', 'html', 'huong', 'icon', 'oKho', 'guiBat', 'theoBat', 'baoThieuKho', process.argv[2] + '; return hopBat;')(App, () => '', () => '', () => '', () => '', () => new Promise(r => { tha = r; }), () => them++, () => 0);
  const d = hop({ ds_kho: [1] }, async () => {}), luu = App.o.luu({ kho: 'a', khoa: true });
  await d.thuDong(); const giu = dong === 0 && bao === 1; tha({ da_bat: true, kho: 'b', kho_ten: 'B' }); await luu; await d.thuDong();
  console.log(JSON.stringify([kq, giu, dong, cau, them]));
})();
"""


def bat_day(ok):
    dong_bo = _doc('js', 'dong-bo.js')
    if not shutil.which('node'):
        print('  lệnh bật đẩy đơn: CHƯA thử, máy này không có Node')
        return
    lay = lambda mau: re.search(mau, dong_bo, re.M | re.S)[0]  # noqa: E731
    r = subprocess.run(['node', '-e', JS_BAT, lay(r'^  const nghi = .*?^  \};$'), lay(r'^  function hopBat\(.*?^  \}$')], capture_output=True, text=True, encoding='utf-8', timeout=30)
    kq, giu, dong, cau, them = json.loads(r.stdout or '[[], 0, 0, 0, 0]')
    ok('mất mạng lúc bật: hỏi lại thấy đã bật thì coi là được, chưa bật thì báo chưa, không hỏi được thì nói chưa rõ', [(k[0], k[3]) for k in kq] == [('được', 0), ('được', 2), ('lỗi', 1), ('chưa rõ', 3), ('lỗi', 0)] and all(k[2] == 1 for k in kq), (kq, r.stderr[-400:]))
    ok('đang gửi mà bấm Để sau thì hộp còn nguyên, xong mới đóng được; kho khác thì báo người bật trước', (giu, dong, cau, them) == (True, 1, 1, 0), (giu, dong, cau, them))


def nut_len(ok, js):
    """Đẩy đơn tắt: người được lên đơn vẫn thấy nút, bấm vào chỉ giải thích, không gọi máy chủ."""
    dau = js[js.index('      const nutLen ='):]
    dau = dau[:dau.index('<div class="khoi don-loc">')]
    ok('đầu màn: Lên đơn đứng trước Ẩn biểu đồ', 0 < dau.index('${nutLen}') < dau.index('gapDon.nut()'), dau)
    ok('đơn của một khách: Lên đơn đứng trước Xem mọi đơn', re.search(r'\$\{nutLen\}<a class="nut" href="#don\?ky=het">Xem mọi đơn</a>', js) is not None)
    ma = '\n'.join(re.search(rf'^  const {t} = .*$', js, re.M)[0] for t in ('dayTat', 'lenTat', 'giaiLenTat'))
    dong_bo = _doc('js', 'dong-bo.js')
    dang_tat = re.search(r'^  App\.dayDangTat = .*?^  \};$', dong_bo, re.M | re.S)[0]
    ok('nút giải thích không gọi máy chủ, không đổi cài đặt', 'api.' not in ma + dang_tat, ma)
    if not shutil.which('node'):
        print('  nút Lên đơn lúc đẩy đơn tắt: CHƯA thử, máy này không có Node')
        return
    pos = {'ma': 'pancake', 'ten': 'POS Cake'}
    tat, bat = {**pos, 'day': False}, {**pos, 'day': True}
    ca = [(None, ['don_tao']), (pos, ['don_tao']), (bat, ['don_tao', 'cd_du_lieu']), (tat, []), (tat, ['cd_du_lieu']), (tat, ['don_tao', 'cd_du_lieu', 'cd_tien']), (tat, ['don_tao'])]
    r = subprocess.run(['node', '-e', JS, json.dumps([ma, ca, dang_tat])], capture_output=True, text=True, encoding='utf-8', timeout=60)
    kq = json.loads(r.stdout) if r.returncode == 0 else r.stderr[-400:]
    ok('chỉ hiện khi đã nối POS, có chiều đẩy, đang tắt và được lên đơn', kq[:5] == [None] * 5 and None not in kq[5:], kq)
    ok('người được bật thì bật ngay tại chỗ rồi lên đơn luôn, phải chọn kho và xác nhận khóa', "if (quanLy && App.co('cd_tien')) return batDay(sau);" in dong_bo and "App.dayDangTat('Lên đơn', () => App.taoDon(khach))" in js and 'const batDay = async sau' in dong_bo
       and all(x in dong_bo for x in ("if (!f.kho) throw", "if (!f.khoa) throw")))
    r = subprocess.run(['node', '-e', JS_HAI_LAN, re.search(r'^  let dangHoi = .*?^  \};$', dong_bo, re.M | re.S)[0]], capture_output=True, text=True, encoding='utf-8', timeout=60)
    ok('bấm Lên đơn hai lần lúc mạng chậm: một hộp bật, một phiếu; đóng rồi thì bấm lại được, không bật thì không mở phiếu', r.stdout.strip() == '[1,1,2,2,2,3]', r.stdout + r.stderr[-300:])
    ok('người bật được thì chỉ chỗ bật, người khác thì nói nhờ quản lý', kq[5] == ['cho_bat', 'Lên đơn'] and kq[6][0] == 'giai_thich' and 'POS Cake' in kq[6][1] and 'nhờ quản lý bật' in kq[6][1] and 'href' not in kq[6][1], kq)


JS_LOAT = r"""
const [ma, ds] = JSON.parse(process.argv[1]);
console.log(JSON.stringify(ds.map(([ngoai, quyen]) => {
  let ra = ''; const App = { meta: { don_ngoai: ngoai }, co: q => quyen.includes(q), dayBat: () => !!ngoai?.day, lenDon: () => quyen.includes('don_tao') && (!ngoai || !!ngoai.day) };
  const o = { classList: { toggle() { } }, offsetHeight: 1 }, html = (s, ...v) => String.raw({ raw: s }, ...v.map(x => Array.isArray(x) ? x.join('') : x ?? ''));
  const f = new Function('App', 'html', '$', '$$', 've', 'icon', 'dem', 'el', 'tong', 'ds', 'chonDon', 'chonNhieu', ma + '; veLoat(); return coLoat();');
  const tich = f(App, html, () => o, () => [], (_, h) => { ra = h; }, () => '', x => x, o, 1, [{ id: 1 }], new Map([[1, '']]), false);
  return [tich, [...ra.matchAll(/data-loat(?:="(\w+)"|-(khac))/g)].map(m => m[1] || m[2])];
})));
"""


def thanh_loat(ok, js):
    """YC-115: thanh việc khi tích đơn theo đúng quyền lên đơn của máy chủ (/api/don/loat), không đợi bật Đẩy đơn. Riêng Đẩy sang POS vẫn chỉ có khi đang bật."""
    if shutil.which('node'):
        veloat = js[js.index('      const veLoat = () => {'):]
        ma = '\n'.join([*(re.search(rf'^  const {k} = .*$', js, re.M)[0] for k in ('coLoat', 'TEN_LOAT', 'HINH_LOAT')), veloat[:veloat.index('\n      };') + 9]])
        pos = {'ma': 'pancake', 'ten': 'POS Cake'}
        ca = [({**pos, 'day': False}, ['don_tao', 'khach_xuat', 'khach_xoa']), ({**pos, 'day': False}, ['don_tao']), ({**pos, 'day': True}, ['don_tao', 'khach_xuat']), (None, ['don_tao']), ({**pos, 'day': False}, ['khach_xuat']), (pos, [])]
        r = subprocess.run(['node', '-e', JS_LOAT, json.dumps([ma, ca])], capture_output=True, text=True, encoding='utf-8', timeout=60)
        kq = json.loads(r.stdout) if r.returncode == 0 else r.stderr[-400:]
        du = ['gui', 'giao', 'thu', 'huy']
        ok('YC-115: tích đơn lúc đẩy đơn tắt vẫn có đủ nút theo quyền', kq == [[True, [*du, 'khac']], [True, du], [True, ['gui', 'thu', 'huy', 'khac']], [True, du], [True, ['khac']], [False, []]], kq)
    menu = js[js.index("'[data-loat-khac]', b => App.menu(b, ["):].split(']));')[0]
    ok('YC-115: Đẩy sang POS chỉ có khi đang bật đẩy, xóa đơn giữ nguyên quyền', "App.dayBat() && App.co('don_tao') && { ten: `Đẩy sang" in menu and "App.co('don_tao') && App.co('khach_xoa') && { ten: 'Xóa đơn tạo nhầm'" in menu, menu)


JS_NV = r"""
const [ma, meta, khoa] = JSON.parse(process.argv[1]);
const App = { meta, tenRo: u => u.name }, [ds, dsNguoi] = new Function('App', ma + '; return [dsSale, dsNguoi];')(App);
console.log(JSON.stringify([dsNguoi(''), dsNguoi(khoa), ds()]));
"""


def o_nhan_vien(t, js):
    """YC-103: ô chọn tên Tất cả nhân viên, có mọi người đang làm kèm chức vụ, người vừa thêm cũng vậy. Quyền xem đơn không đổi."""
    ok, o = t.ok, js[js.index('const oOwner ='):].split('\n')[0]
    ok('ô nhân viên: tên mới, danh sách kèm chức vụ, chỉ người xem được đơn cả đội mới có', "chon('owner', dsNguoi(loc.owner), loc.owner, { rong: 'Tất cả nhân viên', nhan: 'Nhân viên'" in o and 'coNV && !loc.khach ?' in o and "coNV = App.co('xem_het')" in js, o)
    ok('ảnh chữ của người lấy theo tên, không theo chức vụ', 'tu = bo(u.name || ten)' in _doc('js', 'loc-hinh.js'))
    for ten, vai in (('Người mới', 'marketing'), ('Người nghỉ', 'sale')):
        t.ql.post('nhan_vien/luu', name=ten, username=f'nv_{vai}', role=vai, active=True, password=t.mk)
    t.sql("UPDATE users SET active=0 WHERE name='Người nghỉ'")
    don = t.don(t.khach(t.s1))[1]['id']
    moi = t.sql("SELECT id FROM users WHERE name='Người mới'")[0][0]
    ok('lọc người không chốt đơn nào: 0 đơn, không lỗi', [t.ql.get('don', owner=i)[1]['tong'] for i in (moi, t.id1)] == [0, 1])
    ok('sale khác gửi mã người khác vẫn không thấy thêm đơn', don not in [d['id'] for d in t.s2.get('don', owner=t.id1)[1]['ds']])
    if not shutil.which('node'):
        print('  danh sách nhân viên kèm chức vụ: CHƯA thử, máy này không có Node')
        return
    meta = t.ql.get('meta')[1]
    khoa = next(u['id'] for u in meta['users'] if u['name'] == 'Người nghỉ')
    ma = re.search(r'^const dsSale = .*$', _doc('js', 'core.js'), re.M)[0] + '\n' + re.search(r'^const dsNguoi = .*$', _doc('js', 'don.js'), re.M)[0]
    r = subprocess.run(['node', '-e', JS_NV, json.dumps([ma, {k: meta[k] for k in ('users', 'vai_tro')}, khoa])], capture_output=True, text=True, encoding='utf-8', timeout=60)
    if r.returncode:
        return ok('chạy được dsSale', False, r.stderr[-400:])
    du, chon, cu = ([x[1] for x in ds] for ds in json.loads(r.stdout))
    vai = {v['id']: v['ten'] for v in meta['vai_tro']}
    ok('đủ mọi người đang làm, ghi Tên - Chức vụ, sale ghi gọn', {'sale1 - Sale', 'sale2 - Sale', f"Quản lý - {vai['quanly']}", f"Người mới - {vai['marketing']}"} == set(du[:-1]) and du[-1] == 'Tất cả quản lý', du)
    ok('người đã khóa chỉ hiện khi đang được chọn', not any('Người nghỉ' in x for x in du) and 'Người nghỉ - Sale (đã khóa)' in chon, chon)
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'css', 'don.css'), encoding='utf-8') as f:
        ok('ô nhân viên đủ rộng, không cắt chữ Tất cả nhân viên', 'select[name=owner] { flex-basis: 192px; max-width: 200px; }' in f.read())
    ok('ô chọn người ở màn khác giữ như cũ', {'sale1', 'sale2', 'Người mới', 'Quản lý'} == set(cu), cu)


def kiem(t):
    ok, js, css = t.ok, _doc('js', 'don.js'), _doc('css', 'don.css')
    nut_len(ok, js)
    bat_day(ok)
    thanh_loat(ok, js)
    o_nhan_vien(t, js)
    ok('YC-101: ID quảng cáo đứng dòng riêng dưới tên Page, vẫn có nút chép đủ mã', re.search(r'td\.don-nguon \.don-qc \{ display: flex; margin-left: 29px', _doc('css', 'ten-gon.css')) is not None and 'data-chep-qc' in js and "App.chep(String(cua(b).quang_cao), 'Đã chép ID quảng cáo')" in js)
    th = re.search(r'<th class="phai-chu">.*?</th>', js)[0]
    ok('tiêu đề Thu COD không kèm Tổng đơn, vẫn bấm xếp được', 'Tổng đơn' not in th and "thXep('cod', 'Thu COD')" in th, th)
    ok('làm hàng loạt xong thì nhắc lại đơn đã bỏ qua từ bước xem trước, kèm lý do', 'xong(viec, r, [...p.bo_qua, ...r.bo_qua])' in js and js.count('App.veBoQua(boQua)') == 2 and 'theoDoi(dong, gui, xong, p.bo_qua)' in _doc('js', 'di-don.js'))
    khung = js[js.index('<div class="don-thanh">'):]
    khung = khung[:khung.index('<div class="don-kq">')]
    ok('thanh việc nằm ngoài khối ô trạng thái, ngay trên bảng', re.search(r'data-cho-pt></div></div>\s*<div class="don-loat"', khung) is not None, khung)
    ok('khối ô trạng thái không dính theo khi tích chọn', not re.search(r'\.dang-chon \.don-thanh \{[^}]*sticky', css))
    ok('thanh việc cách thanh trên 8px khi cuộn', re.search(r'\.don-loat \{ position: sticky; top: calc\(var\(--cao-tren\) \+ 8px\)', css) is not None)
    ok('đang có hàng Đang ở bước thì thanh việc đứng thay đúng hàng đó, hàng lọc nhanh vẫn thấy', ':is(.don-viec, .don-cho, .cho-pt) { visibility: hidden; }' in css and '.dang-chon .don-thanh:has(.don-cho:not(:empty)) :is(.don-viec, .cho-pt) { visibility: visible; }' in css)
    ok('tên khách, sale chốt in đậm 700', all(re.search(c + r' \{[^}]*font-weight: 700', css) for c in (r'\.don-chu', r'\.don-nv \.cat')))
