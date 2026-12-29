"""Chat nội bộ, phần gửi nhanh và gọn: không trùng khi gửi lại, đúng thứ tự, phân trang tin cũ, trả lời kèm đoạn trích, đang soạn tin, cỡ ảnh, phòng có người ngoài."""
import http.client
import json
import os
import re
import struct
import subprocess
import sys
import threading
import time
import zlib

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from ns_chung import May  # noqa: E402
from trung_tam import tep  # noqa: E402

T = '/tt/api/tc/'


def png(r, c, mau):
    """Ảnh PNG thật, cỡ r x c."""
    khoi = lambda ten, d: struct.pack('>I', len(d)) + ten + d + struct.pack('>I', zlib.crc32(ten + d))  # noqa: E731
    return b'\x89PNG\r\n\x1a\n' + khoi(b'IHDR', struct.pack('>IIBBBBB', r, c, 8, 2, 0, 0, 0)) + khoi(b'IDAT', zlib.compress((b'\0' + bytes(mau) * r) * c)) + khoi(b'IEND', b'')


with May(8993) as m:
    kt, a, b, la = m.kt, m.nguoi('a'), m.nguoi('b'), m.nguoi('la')
    p = a.post(T + 'rieng', {'nguoi': 6})[1]['phong']['id']
    gui = lambda u, nd, **k: u.post(T + 'gui', {'p': p, 'nd': nd, 'khoa': k.pop('khoa', os.urandom(12).hex()), **k})  # noqa: E731
    tin = lambda u, them='': u.get(f'{T}tin?p={p}{them}')[1]  # noqa: E731

    kq, luong = [], [threading.Thread(target=lambda: kq.append(gui(a, 'Bấm liền tay', khoa='0123456789abcdef01234567'))) for _ in range(5)]  # quá 5 lượt cùng một câu thì máy chủ chặn
    [t.start() for t in luong]
    [t.join() for t in luong]
    kt('năm lượt gửi cùng lúc, cùng một khóa chỉ thành một tin', len([t for t in tin(b)['ds'] if t['nd'] == 'Bấm liền tay']) == 1 and all(s in (200, 409) for s, _ in kq), [s for s, _ in kq])
    kt('rớt mạng gửi lại sau vẫn là tin cũ', gui(a, 'Bấm liền tay', khoa='0123456789abcdef01234567')[1]['tin']['id'] == [t for t in tin(b)['ds'] if t['nd'] == 'Bấm liền tay'][0]['id'])

    nhan, chan = [], 0
    for i in range(90):  # 91 tin là đủ ba trang mà mỗi người vẫn dưới mức 60 tin một phút. hai người thay nhau gửi. Chạm mức chặn gửi dồn (429) thì chờ rồi gửi lại, để số tin phải có là chắc chắn
        khoa = os.urandom(12).hex()
        while (r := gui(a if i % 2 else b, f'Số {i}', khoa=khoa))[0] == 429 and chan < 20:
            chan += 1
            time.sleep(1.5)
        nhan.append(r[1]['tin']['id'] if r[0] == 200 else r)
        time.sleep(.21)
    het, truoc, trang = [], '', 0
    while trang < 9:
        r = tin(b, truoc)
        het, trang = [t['id'] for t in r['ds']] + het, trang + 1
        if not r['truoc']:
            break
        truoc = f"&truoc={r['ds'][0]['id']}"
    kt('lật hết các trang tin cũ: không sót, không trùng, đúng thứ tự', len(het) == len(set(het)) == 91 and het == sorted(het) and het[1:] == nhan and trang == 3, [len(het), trang, chan, [i for i in nhan if i not in het]])
    print('  bị chặn gửi dồn rồi gửi lại:', chan)
    gui_ngay = gui

    def gui(u, nd, **k):  # vừa gửi 90 tin nên có thể còn chạm mức chặn gửi dồn: chờ rồi gửi lại cùng khóa
        k.setdefault('khoa', os.urandom(12).hex())
        for _ in range(45):
            if (r := gui_ngay(u, nd, **k))[0] != 429:
                break
            time.sleep(1.5)
        return r

    goc = gui(a, 'Tin gốc để trả lời')[1]['tin']['id']
    s, r = gui(b, 'Trả lời đây', trich=goc)
    kt('trả lời kèm đoạn trích', s == 200 and r['tin']['trich']['nd'] == 'Tin gốc để trả lời' and r['tin']['trich']['id'] == goc, r)
    kt('mở lại phòng vẫn có đoạn trích', tin(a)['ds'][-1]['trich']['id'] == goc)
    a.post(T + 'thu-hoi', {'ds': [goc]})
    t = tin(b)['ds'][-1]['trich']
    kt('tin gốc thu hồi thì đoạn trích không còn chữ', t.get('xoa') == 1 and 'nd' not in t, t)
    kt('không trích được tin đã thu hồi', gui(b, 'Lại trả lời', trich=goc)[0] == 400)
    q = a.post(T + 'rieng', {'nguoi': 7})[1]['phong']['id']
    kin = gui(a, 'Chuyện riêng với người khác', p=q, khoa='abcdefabcdefabcdefabcdef')[1]['tin']['id']
    s1, s2 = gui(b, 'Trích lén', trich=kin)[0], gui(a, 'Trích từ phòng khác', trich=kin)[0]
    kt('không trích được tin của phòng khác', s1 == 404 and s2 == 400, [s1, s2])
    s1, s2 = gui(b, 'Tin chờ của a', tu=5)[0], gui(a, 'Tin chờ của a', tu=5)[0]
    kt('thẻ khác đã đăng nhập người khác: tin chờ của người trước không gửi bằng tên người sau', s1 == 409 and s2 == 200 and [t['tk_id'] for t in tin(a)['ds'] if t.get('nd') == 'Tin chờ của a'] == [5], [s1, s2])

    kt('người ngoài phòng không báo soạn, không đọc được', la.post(T + 'soan', {'p': p})[0] == la.get(f'{T}tin?p={p}&truoc_nap=1')[0] == 404)
    kt('sai kiểu không ra lỗi máy chủ', all(400 <= u < 500 for u in [a.post(T + 'soan', x)[0] for x in ({}, {'p': 'x'}, {'p': [1]}, {'p': None}, {'p': 10**30})] + [gui(a, 'x', trich=v)[0] for v in ('x', [1], {'a': 1}, -5, 10**30)] + [a.get(T + 'cho?lau=0&tu=1&p=abc')[0]]))
    tu = b.get(T + f'cho?lau=0&tu=-1&p={p}')[1]['stt']
    ra = {}
    cho = threading.Thread(target=lambda: ra.update(m.nguoi('b').get(f'{T}cho?tu={tu}&p={p}')[1]))
    cho.start()
    time.sleep(.6)
    for _ in range(5):  # trình duyệt đang gõ thì báo lại vài giây một lần: máy chậm, người kia chưa kịp vào chờ thì lần báo sau tới
        luc = time.monotonic()
        a.post(T + 'soan', {'p': p})
        cho.join(3.2)
        if not cho.is_alive():
            break
    kt('đang soạn tin tới người cùng phòng gần như ngay', ra.get('soan') == [[p, 5]] and time.monotonic() - luc < 2, ra.get('soan'))

    h = http.client.HTTPConnection('127.0.0.1', a.cong, timeout=20)
    h.request('POST', T + 'anh', png(120, 60, (200, 90, 30)), {'Cookie': a.ck, 'X-CRM': '1'})
    ma = json.loads(h.getresponse().read())['ma']
    t = gui(a, '', anh=[[ma, 999, 999]])[1]['tin']
    kt('khung ảnh đúng cỡ thật của tệp, không theo số trình duyệt gửi', t['anh'] == [[ma, 120, 60]], t['anh'])
    kt('mọi phòng đang là phòng nội bộ', all(i['ngoai'] == 0 for i in a.get(T + 'phong')[1]['phong']))

    s, g = a.get('/tt/js/trao-doi-goi.js')
    the = a.td['etag']
    web = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
    co = [f'/tt/js/{t}' for t in sorted(os.listdir(web)) if t.startswith('trao-doi-')]
    vi_tri = [g.decode().find(tep.goi.gon_ma.js(tep._doc(t))) for t in co]  # gói không ghi tên tệp gốc nên tìm theo mã
    kt('màn chat tải một gói có đủ mọi tệp, tệp màn đứng cuối', s == 200 and min(vi_tri) >= 0 and co[vi_tri.index(max(vi_tri))].endswith('-man.js'), dict(zip(co, vi_tri)))
    dong_ = g.decode()[:vi_tri[co.index('/tt/js/trao-doi-man.js')]].count('\n') + 1
    tep.lay(tep.GOI_CHAT)
    kt('Sổ lỗi tra được dòng của gói chat về đúng tệp gốc', tep.noi_goc('trao-doi-goi.js', dong_) == ('trao-doi-man.js', 1) and tep.noi_goc('trao-doi-goi.js', dong_ + 9) == ('trao-doi-man.js', 10), (dong_, tep.noi_goc('trao-doi-goi.js', dong_)))
    kt('gói không đổi thì trình duyệt không phải tải lại', a.goi('GET', '/tt/js/trao-doi-goi.js', dau={'If-None-Match': the})[0] == 304)

    # Ảnh người đã xem nằm ngay dưới khối tin, trong cùng khung với tin. Vẽ bằng chính trao-doi-ve.js
    JS = r"""
    const fs = require('fs'), vm = require('vm');
    class An { constructor(s) { this.s = s; } }
    const v = x => x instanceof An ? x.s : Array.isArray(x) ? x.map(v).join('') : x === false || x == null ? '' : String(x);
    const w = { console, App: { NB: { on: new Set(), L: {} } }, _i: {}, icon: () => '', html: (s, ...a) => new An(s.reduce((k, x, i) => k + x + (i < a.length ? v(a[i]) : ''), '')),
      chuDau: (t, co) => new An(`<i class="dd ${co}">${t}</i>`), fmt: { ngayNgan: x => x }, homNay: () => '2026-01-02', congNgay: x => x, thuNgay: x => x, camUng: () => true };
    vm.runInNewContext(fs.readFileSync(process.argv[2], 'utf8'), w);
    const { S, V } = w.App.NB; S.toi = 1; for (const i of [1, 2, 3, 4]) S.nguoi.set(i, { id: i, ten: 'Người ' + i });
    const tin = (id, tk) => ({ id, tk_id: tk, kieu: 'tin', nd: 'Chào', luc: '2026-01-02T0' + id + ':00:00', tl: { n: 1, ai: [2], doc: {}, cuoi: 0, luc: '2026-01-02T09:00:00' } });
    const ve = doc => V.dongTin([tin(1, 2), tin(2, 1)], { doc }).map(k => v(k[1])).filter(h => h.includes('data-tin='));
    console.log(JSON.stringify([...ve([[2, 0, 2, 2, 5], [3, 0, 1, 1, 6]]), ...ve([[2, 0, 2, 0]]), ve([[2, 0, 2, 2, 9], [3, 0, 2, 2, 4], [4, 0, 2, 2, 7]])[1]]));
    """
    r = subprocess.run(['node', '-', os.path.join(web, 'trao-doi-ve.js')], input=JS, capture_output=True, text=True, encoding='utf-8')
    kt('vẽ được tin bằng trao-doi-ve.js', r.returncode == 0, r.stderr[-600:])
    ho, minh, chua, _, nhieu = json.loads(r.stdout) if r.returncode == 0 else [''] * 5

    def thu_tu(h):
        """Các khối nằm thẳng trong .cnb-than, theo thứ tự từ trên xuống."""
        kq, sau, trong = [], 0, None
        for dong, the, lop in re.findall(r'<(/?)(\w+)(?:[^>]*?class="([^"]*)")?[^>]*>', h):
            if the in ('input', 'img'):
                continue
            if dong:
                sau -= 1
                if trong is not None and sau < trong:
                    break
                continue
            sau += 1
            if trong is None:
                trong = sau if lop.split()[:1] == ['cnb-than'] else None
            elif sau == trong + 1:
                kq.append(lop.split()[0] if lop else the)
        return kq
    kt('tin của người khác: ảnh người đã xem ngay dưới khối tin, trên dòng trả lời', thu_tu(ho) == ['cnb-ai', 'cnb-vung', 'cnb-duoi', 'cnb-cd'] and 'Đã xem: Người 3' in ho, thu_tu(ho))
    kt('tin của mình: ảnh người đã xem và chữ trạng thái chung một hàng dưới tin', thu_tu(minh) == ['cnb-vung', 'cnb-duoi', 'cnb-cd'] and 0 < minh.find('cnb-tt') < minh.find('cnb-da-xem') and 'Đã xem 1/2' in minh, thu_tu(minh))
    kt('nhiều người xem: ai xem trước đứng bên trái', 'Đã xem: Người 3, Người 4, Người 2' in nhieu and re.findall(r'<i class="dd be">([^<]+)', nhieu)[:3] == ['Người 3', 'Người 4', 'Người 2'], nhieu)
    kt('chưa ai xem thì không chừa hàng trống', 'cnb-duoi' not in chua and 'cnb-vung' in chua)
    with open(os.path.join(os.path.dirname(web), 'css', 'trao-doi.css'), encoding='utf-8') as f:
        kt('ảnh người đã xem không đặt nổi ở góc dòng', not re.search(r'\.cnb-da-xem \{[^}]*position: absolute', f.read()))

    # Mạng chập chờn, máy chủ đang mở lại, bấm lọc nhanh. Chạy bằng chính mã của trao-doi-luu.js, trao-doi-man.js và phần gọi máy chủ ở loi/web/js/trao-doi.js
    JS = r"""
    const fs = require('fs'), vm = require('vm'), [, , W, L] = process.argv, doc = t => fs.readFileSync(t, 'utf8'), nghi = (ms = 5) => new Promise(x => setTimeout(x, ms));
    const luu = goi => { const w = { App: { NB: { S: { toi: 1, phong: new Map([[1, {}]]) }, nghe: new Set(), goi, nhanTin() { } } }, localStorage: { getItem: () => null, setItem() { }, removeItem() { } }, tre: f => f, addEventListener() { }, setTimeout, clearTimeout }; vm.runInNewContext(doc(W + '/trao-doi-luu.js'), w); return w.App.NB; };
    const tin = nd => ({ khoa: 'k' + nd, p: 1, cho: 'dang', than: { p: 1, nd, anh: [], khoa: 'k' + nd } });
    const cat = (dau, cuoi) => { const s = doc(W + '/trao-doi-man.js'), i = s.indexOf(dau); return s.slice(i, s.indexOf(cuoi, i) + cuoi.length); };
    (async () => {
      const kq = {}; let hong = { mang: true }, toi = [];
      const gui = async (d, t) => { if (hong) throw Object.assign(new Error('hỏng'), hong); toi.push(t.nd); return { tin: {} }; };
      let N = luu(gui); N.L.them(tin(1)); await nghi(); N.L.them(tin(2)); await nghi(); hong = null; N.L.them(tin(3)); await nghi(); kq.thu_tu = toi;
      hong = { ma: 502, ngat: true }; toi = []; N = luu(gui); N.L.them(tin(4)); await nghi(); kq.cho = [...N.L.cho.values()].map(t => t.cho); hong = null; N.nghe.forEach(f => f({})); await nghi(); kq.tu_gui = toi;
      hong = null; let than; N = luu(async (d, t) => { than = t; return { tin: {} }; }); N.L.them({ ...tin(6), tk_id: 7 }); await nghi(); kq.tu = than.tu;
      hong = null; toi = []; N = luu(gui); hong = { ma: 429 }; N.L.them(tin(5)); await nghi(); kq.chan = [...N.L.cho.values()].map(t => t.cho);
      const loi = async (status, chu) => { const w = { document: { documentElement: { dataset: { ma: 'tt' } }, addEventListener() { } }, addEventListener() { }, App: { page() { } }, AbortSignal: { timeout: () => 0 }, navigator: {}, setTimeout() { }, Blob, $$: () => [], fetch: async () => ({ ok: false, status, clone() { return this; }, text: async () => chu, json: async () => JSON.parse(chu) }) };
        vm.createContext(w); vm.runInContext(doc(L + '/noi-lai.js'), w); vm.runInContext(doc(L + '/trao-doi.js'), w); return w.App.NB.goi('gui', {}).catch(e => !!(e.mang || e.ngat)); };
      kq.ngat = [await loi(502, ''), await loi(503, '<html>'), await loi(429, '{"loi":"Chờ"}'), await loi(503, '{"loi":"Kho ảnh đang bận"}')];
      const p = { id: 1, doc_den: 3, chua: 2, nhac: 1 }, x = { S: { p: 1, phong: new Map([[1, p]]), tin: new Map([[1, { ds: [{ id: 9 }] }]]) }, dinh1: true, chuaLuc: 0, so: () => true, tre: f => f, hienMan: () => true, document: { hasFocus: () => true }, NB: { veDs() { }, datSo() { } }, goi: async () => { throw new Error('mạng'); } };
      vm.runInNewContext(cat('const xemRoi = tre(', '\n  }, 250);') + ' xemRoi();', x); await nghi(); kq.xem = [p.doc_den, p.chua, p.nhac];
      const chu = v => Array.isArray(v) ? v.map(chu).join('') : v === false || v == null ? '' : String(v), ve = []; let g = {};
      const y = { xx: 'viec', cua: 'giao', trangX: 1, S: { phong: new Map([[1, {}]]) }, G: () => g, $: () => g, NB: { MA: '' }, V: { ten: () => '', luc: () => '', theViec: t => t.nd }, html: (s, ...a) => s.reduce((k, m, i) => k + m + chu(a[i]), ''), icon: () => '', ve: (o, h) => ve.push(String(h)), soDong: () => 20, phanTrang: () => '', trong: () => 'TRỐNG', App: { TB: { goi: async () => ({ ds: [], tong: 0 }) } },
        goi: async d => { const giao = d.includes('cua=giao'); await nghi(giao ? 40 : 5); return { tong: 1, ds: [{ id: 1, p: 1, viec: {}, nd: giao ? 'VIỆC TÔI GIAO' : 'VIỆC TÔI LÀM' }] }; } };
      vm.createContext(y); vm.runInContext(cat('const veXem = async giu => {', '\n  };') + ' veXem(true); cua = "toi"; veXem(true);', y); await nghi(90); kq.loc = ve.map(h => (h.match(/VIỆC TÔI [^ <]+/) || [''])[0]);
      kq.vach = vm.runInNewContext(cat('moiTu = p.chua ?', ';'), { p: { chua: 5, doc_den: 0 } }) > 0;
      console.log(JSON.stringify(kq)); process.exit(0);
    })().catch(e => { console.error(e); process.exit(1); });
    """
    r = subprocess.run(['node', '-', web, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(web))), 'loi', 'web', 'js')], input=JS, capture_output=True, text=True, encoding='utf-8', timeout=60)
    kt('chạy được mã gửi, xem, lọc của màn chat', r.returncode == 0, r.stderr[-600:])
    d = json.loads(r.stdout) if r.returncode == 0 else {}
    kt('mạng vừa thông mà bấm gửi tin mới: tin chờ trước vẫn đi trước', d.get('thu_tu') == [1, 2, 3], d.get('thu_tu'))
    kt('máy chủ đang mở lại: tin nằm chờ, nối lại là tự gửi', d.get('cho') == ['mang'] and d.get('tu_gui') == [4], d)
    kt('máy chủ từ chối (gửi dồn) thì không tự gửi lại', d.get('chan') == ['loi'], d.get('chan'))
    kt('mỗi tin gửi đi kèm mã người đã soạn', d.get('tu') == 7, d.get('tu'))
    kt('phân biệt máy chủ đứt nối với lời từ chối', d.get('ngat') == [True, True, False, False], d.get('ngat'))
    kt('báo đã xem không tới được thì số chưa đọc còn nguyên', d.get('xem') == [3, 2, 1], d.get('xem'))
    kt('bấm lọc việc nhanh: lượt cũ về muộn không đè lên', d.get('loc') == ['VIỆC TÔI LÀM'], d.get('loc'))
    kt('phòng nhắn riêng chưa đọc lần nào vẫn có vạch tin chưa đọc', d.get('vach') is True)
    with open(os.path.join(os.path.dirname(web), 'css', 'trao-doi.css'), encoding='utf-8') as f:
        dai = next((i for i in re.findall(r'([^{}]*)\{[^}]*overflow-wrap: anywhere[^}]*\}', f.read()) if '.cnb-mo-dau' in i), '')
    kt('tên nhóm, mô tả, tin là một chữ liền dài: không tràn ngang', all(k in dai for k in ('.cnb-the', '.cnb-tt-dau', '.cnb-chon-ds label', 'header h2')), dai)
    doc_ = lambda *d: open(os.path.join(os.path.dirname(web), *d), encoding='utf-8').read()  # noqa: E731
    luat = [re.search(r'^\.ten-nhanh \{[^}]*\}', doc_('css', t), re.M) for t in ('trao-doi.css', 'trung-tam.css')]
    kt('YC-16: màn chat tự tải phần tên hiện ngay, có kiểu dáng cả khi mở trong dự án', "taiJs('/tt/js/ten-nhanh.js')" in doc_('js', 'trao-doi-cu-chi.js') and all(luat) and luat[0][0] == luat[1][0])
    kt('YC-16: thanh nút cạnh tin nằm trong vùng tên hiện ngay, chạm giữ không hiện tên', "CHUOT = '.cnb-cong'" in doc_('js', 'ten-nhanh.js') and '!x?.closest(CHUOT) && hien(x)' in doc_('js', 'ten-nhanh.js'))
    thanh = re.search(r'const nutTin = .*', doc_('js', 'trao-doi-ve.js'))[0]
    kt('YC-16: nút nào trên thanh cũng có tên', thanh.count('<button') == thanh.count(' title="') == thanh.count(' aria-label="') - 1, thanh)
    with open(os.path.join(web, 'trao-doi-cu-chi.js'), encoding='utf-8') as f:
        kt('mở chủ đề làm cột tin hẹp lại: thanh nút cạnh tin được canh lại', re.search(r'new ResizeObserver\(.*canhCong\(\{ target: h \}\)', f.read()))
