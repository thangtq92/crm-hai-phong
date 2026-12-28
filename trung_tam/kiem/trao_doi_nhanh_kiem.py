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
