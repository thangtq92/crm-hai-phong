"""Kiểm thẻ Điều phối: chặng của từng việc khớp với kho mã, ai làm gì tiếp, việc chờ chủ dự án, giao, chuyển, thu phiếu, token, thứ tự, các bước cài đặt, quyền, và coder đọc được đúng phiếu của mình.
Chạy: python -X utf8 -B trung_tam/kiem/pl_dieu_phoi_kiem.py. Không gọi ra ngoài: kho mã, sổ đều bịa, ghi thẳng vào chỗ pl_github, pl_git cất."""
import datetime as dt
import json
import os
import sqlite3
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402

A = '/tt/api/phong-lap-trinh/dieu-phoi'
gio = lambda p: (dt.datetime.now() - dt.timedelta(minutes=p)).isoformat(timespec='seconds')  # noqa: E731
utc = lambda p: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=p)).strftime('%Y-%m-%dT%H:%M:%SZ')  # noqa: E731
# nhánh: (phút, kết quả kiểm hay None, hơn main, lời ghi, tình trạng trong sổ, là phiếu mới giao)
N = {'qt-dang-kiem': (2, 'dang', 1, 'Sửa A', 'dang', False), 'lc-dat': (9, 'dat', 1, 'Sửa B', 'cho_len', False), 'th-hong': (15, 'hong', 1, 'Sửa C', 'dang', False), 'lc-phieu': (5, None, 1, '', 'dang', True), 'th-dang-lam': (4, None, 3, '', 'dang', False),
     'th-im': (400, None, 2, '', 'dang', False), 'qt-hoi': (300, None, 2, '', 'cho_ban', False), 'lc-khai-xong': (6, None, 2, '', 'cho_len', False), 'qt-gop-moi': (30, 'dat', 0, 'Bản 99.1: mới gộp', '', False), 'qt-gop-cu': (50, 'dat', 0, 'Bản 1.2: đã chạy', '', False), 'qt-dieu-phoi': (3, None, 4, '', 'dang', False)}
sha = {t: f'{i:040x}' for i, t in enumerate(N, 1)}

with May(0) as m:
    kt = m.kt
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q, sale, gd = m.nguoi('quyetthang'), m.nguoi('a'), m.nguoi('gd')

    def kho(doc=0):
        g = {'ref': {'main': 'f' * 40, **{'viec/' + t: s for t, s in sha.items()}}, 'thay': {}, 'du': [], 'luc': gio(doc), 'loi': '', 'so': {'viec/' + t: {'sha': sha[t], 'main': 'f' * 40, 'hon': v[2], 'kem': 0} for t, v in N.items()},
             'chay': {str(i): {'nhanh': 'viec/' + t, 'sha': sha[t], 'kq': v[1], 'chu': v[3], 'tu': gio(v[0]), 'xong': '' if v[1] == 'dang' else gio(v[0])} for i, (t, v) in enumerate(N.items()) if v[1]}}
        p = {'loi': '', 'luc': gio(0), 'nhanh': {'viec/' + t: {'sha': sha[t], 'main': 'f' * 40, 'hon': v[2], 'luc': utc(v[0]), **({'tu': utc(v[0]), 'ten': f'Việc {t} <b>x</b>', 'tt': v[4], 'giao': v[5], 'vuong': 'Cần chốt giá', 'phieu': 'GIAO VIỆC: làm'} if v[2] else {})} for t, v in N.items()}}
        for k, d in (('pl_github', g), ('pl_git', p)):
            c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (k, json.dumps(d, ensure_ascii=False)))
    xem = lambda: q.get(A)[1]  # noqa: E731
    viec = lambda: {v['ma']: v for v in xem()['viec']}  # noqa: E731
    lam = lambda k, **b: q.post(A, {'viec': k, **b})  # noqa: E731

    kt('người khác không xem, không ra lệnh được', [n.get(A)[0] for n in (sale, gd)] + [n.get(A + '/nhip')[0] for n in (sale, gd)] + [n.post(A, {'viec': 'token', 'tk': 'qt', 'muc': 1})[0] for n in (sale, gd)] == [403] * 6)
    r = xem()
    kt('chưa đọc GitHub lần nào thì nói thẳng, không bịa việc', r['viec'] == [] and r['doc'] == '' and not next(x for x in r['cai'] if x['k'] == 'github')['xong'], r['cai'])
    kho()
    v = viec()
    kt('đúng chặng từng việc', {k: x['cd'] for k, x in v.items()} == {'qt-dang-kiem': 2, 'lc-dat': 3, 'th-hong': 1, 'lc-phieu': 0, 'th-dang-lam': 1, 'th-im': 1, 'qt-hoi': 1, 'lc-khai-xong': 1, 'qt-gop-moi': 4, 'qt-gop-cu': 5}, {k: x['cd'] for k, x in v.items()})
    kt('nhánh lịch chung không tính là một việc', 'qt-dieu-phoi' not in v)
    kt('nói đúng ai làm gì tiếp', v['th-hong']['hong'] and v['th-hong']['tiep'].startswith('th sửa lỗi') and v['lc-phieu']['tiep'].startswith('lc mở phiên') and v['qt-hoi']['tiep'] == 'Đang chờ bạn trả lời' and 'đẩy lại một lần' in v['lc-khai-xong']['tiep'] and v['th-im']['im'] and '6 giờ' in v['th-im']['tiep'] and v['lc-dat']['tiep'].startswith('lc ghép'), v)
    can = {x['k'] for x in xem()['can']}
    kt('việc chờ chủ dự án có đủ, nặng đứng trước', {'hong', 'hoi', 'giao', 'im', 'cai'} <= can and [x['muc'] for x in xem()['can']] == sorted((x['muc'] for x in xem()['can']), key=('do', 'vang', 'xanh').index), xem()['can'])
    d0 = q.get(A + '/nhip')[1]['dau']
    N['qt-dang-kiem'] = (2, 'dat', 1, 'Sửa A', 'dang', False)
    kho()
    kt('GitHub đổi thì dấu đổi, việc sang chặng mới', q.get(A + '/nhip')[1]['dau'] != d0 and viec()['qt-dang-kiem']['cd'] == 3)

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from trung_tam import pl_dieu_phoi as P
    luot = lambda *ds: {str(i): {'nhanh': 'viec/x', 'kq': 'dat', 'tu': gio(p), 'xong': gio(0)} for i, p in enumerate(ds)}  # noqa: E731
    kt('thời gian kiểm lấy từ lượt thật, chưa đủ ba lượt thì không đoán', P._kiem_lau(luot(10, 12, 40)) == 12 and P._kiem_lau(luot(10, 12)) is None)
    K = {'cd': 2, 'cho_nhan': False, 'hong': False, 'hoi': False, 'khai': False}
    kt('nói còn bao lâu, quá lâu thì nói quá lâu', P._tiep(K | {'phut': 4}, [], {}, 12) == 'Khoảng 8 phút nữa kiểm xong' and 'Lâu hơn' in P._tiep(K | {'phut': 14}, [], {}, 12))

    # ---------- Thứ tự, token ----------
    h = xem()['hang']
    kt('việc đi xa hơn đứng trước, đã ghép thì ra khỏi hàng', set(h[:2]) == {'lc-dat', 'qt-dang-kiem'} and not {'qt-gop-moi', 'qt-gop-cu'} & set(h), h)
    moi = [h[1], h[0], *h[2:]]
    kt('đổi được thứ tự, bản đứng sau phải chờ', lam('xep', ds=moi)[0] == 200 and xem()['hang'] == moi and viec()[moi[1]]['tiep'].startswith('Chờ bản đứng trước') and 'ghép' in viec()[moi[0]]['tiep'])
    kt('ghi được mức token', lam('token', tk='th', muc=1)[0] == 200 and next(t for t in xem()['tk'] if t['ma'] == 'th')['token'] == 1 and any(x['k'] == 'token' and x['tk'] == 'th' for x in xem()['can']))
    for b in (dict(viec='token', tk='zz', muc=1), dict(viec='token', tk='qt', muc=9), dict(viec='token', tk='qt', muc=True), dict(viec='xep', ds=['../x']), dict(viec='xep', ds='x'), dict(viec='la'), dict(viec=['giao']), dict(viec='chuyen', ds=[]), dict(viec='chuyen', ds=[{'ma': {}, 'tk': 'qt'}]), dict(viec='thu', id='x'), dict(viec='giao', tk='lc', viec_lam=''), dict(viec='giao', tk=5, viec_lam='Làm việc này'), dict(viec='giao', tk=[], viec_lam='Làm việc này'), dict(viec='token', tk={}, muc=1), dict(viec='chuyen', ds=[{'ma': 'th-hong', 'tk': []}])):
        ma = q.post(A, b)[0]
        kt(f'từ chối yêu cầu lạ {str(b)[:60]}', 400 <= ma < 500, ma)

    # ---------- Gợi ý, giao, chuyển ----------
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(90000,'tay:x','tay','Đã xóa','xoa','2026-12-29T07:00:00')")  # mã nhỏ trùng việc sổ đã ghi xong
    goi = lambda t: q.get(A + '?viec=' + urllib.request.quote(t))[1]['tk']  # noqa: E731
    kt('gợi ý theo vùng mã, tránh người sắp hết token', goi('Sửa màn chat nội bộ') == 'lc' and goi('Thêm cột ở màn đơn hàng') != 'th')
    lam('token', tk='th', muc=3)
    kt('hết cảnh báo token thì gợi ý lại đúng vùng', goi('Thêm cột ở màn đơn hàng') == 'th')
    ma, r = lam('giao', tk='th', viec_lam='Thêm nút tải Excel, gọi 0900000001', xong_khi='Tải được tệp', khong_dung='Giá')
    p = next(x for x in xem()['viec'] if x.get('yc') == r.get('yc'))
    kt('giao việc mới: có phiếu ở cột Đã giao', ma == 200 and p['cd'] == 0 and p['tk'] == 'th' and 'Xong khi: Tải được tệp' in p['phieu'], (r, p))
    khoa = q.post('/tt/api/so-yeu-cau/khoa', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']

    def coder():
        with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{m.cong}/tt/api/so-yeu-cau/tu-xa', headers={'Authorization': 'Bearer ' + khoa, 'X-CRM-Noi': 'th|cloud||'}), timeout=15) as f:
            return json.loads(f.read())
    k = coder()
    kt('coder đọc được phiếu giao cho mình, số điện thoại đã che', [x['giao_cho'] for x in k['ds'] if x['ma'] == r['yc']] == ['th'] and '0900000001' not in json.dumps(k))
    kt('đọc được là bước cài đặt của tài khoản đó tự xong', {x['tk']: x['xong'] for x in xem()['cai'] if x['k'] == 'tk'} == {'qt': False, 'lc': False, 'th': True}, xem()['cai'])
    kt('chuyển việc đang làm', lam('chuyen', ds=[{'ma': 'th-dang-lam', 'tk': 'qt'}, {'ma': 'th-hong', 'tk': 'th'}])[1] == {'so': 1})
    x = viec()['th-dang-lam']
    kt('việc sang hàng người nhận, nói rõ chờ nhận', x['tk'] == 'qt' and x['tu_tk'] == 'th' and x['cho_nhan'] and 'việc chuyển sang' in x['tiep'], x)
    kt('người nhận đọc được là làm tiếp nhánh nào', [(y['tk'], y['nhanh']) for y in coder()['chuyen']] == [('qt', 'viec/th-dang-lam')])
    sha['th-dang-lam'] = 'e' * 40
    kho()
    kt('người nhận đẩy phần mới thì hết chờ nhận, vẫn giữ việc', viec()['th-dang-lam']['tk'] == 'qt' and not viec()['th-dang-lam']['cho_nhan'])
    kt('trả về chủ cũ', lam('chuyen', ds=[{'ma': 'th-dang-lam', 'tk': 'th'}])[0] == 200 and viec()['th-dang-lam']['tk'] == 'th' and coder()['chuyen'] == [])
    kt('việc đã qua kiểm thì không chuyển nữa', lam('chuyen', ds=[{'ma': 'lc-dat', 'tk': 'qt'}])[0] == 409)
    kt('đổi người ngay trên phiếu chưa nhận', lam('chuyen', ds=[{'ma': p['ma'], 'tk': 'lc'}])[0] == 200 and viec()[p['ma']]['tk'] == 'lc')
    so = r['yc'][3:]
    N[f'lc-yc-{so}-excel'], sha[f'lc-yc-{so}-excel'] = (1, None, 2, '', 'dang', False), 'd' * 40
    kho()
    kt('có nhánh mang số việc thì phiếu nhập vào nhánh đó', p['ma'] not in viec() and f'lc-yc-{so}-excel' in viec())
    lam('chuyen', ds=[{'ma': f'lc-yc-{so}-excel', 'tk': 'qt'}])
    kt('chuyển nhánh có số việc thì phiếu gốc đi theo, không giao cho hai người', [x['giao_cho'] for x in coder()['ds'] if x['ma'] == r['yc']] == ['qt'] and [y['tk'] for y in coder()['chuyen']] == ['qt'])
    N[f'lc-yc-{so}-excel'] = (1, 'dat', 0, '', '', False)
    kho()
    kt('nhánh đã gộp thì phiếu chuyển tự hết', coder()['chuyen'] == [])
    c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', ('pl_dieu_phoi', '{"token":{"qt":5},"thu_tu":5}'))
    kt('ô riêng bị sửa hỏng thì màn vẫn mở', q.get(A)[0] == 200)
    c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', ('pl_dieu_phoi', '[]'))
    kt('ô riêng sai hẳn kiểu cũng vậy', q.get(A)[0] == 200 and q.get(A + '/nhip')[0] == 200 and 'ds' in coder())
    ma2 = lam('giao', tk='qt', viec_lam='Việc giao nhầm')[1]
    c.execute("UPDATE yc_muc SET tt='gui' WHERE id=?", (int(ma2['yc'][3:]),))
    y = next(x for x in xem()['viec'] if x.get('yc') == ma2['yc'])
    kt('thu phiếu thì coder không thấy nữa', lam('thu', id=y['id_phieu'])[0] == 200 and y['ma'] not in viec() and ma2['yc'] not in {z['ma'] for z in coder()['ds']} and lam('thu', id=y['id_phieu'])[0] == 404)
    kho(doc=30)
    kt('GitHub lâu không đọc được thì bước đó hết xong', not next(z for z in xem()['cai'] if z['k'] == 'github')['xong'])
    kt('tệp của màn tải được', all(q.get('/tt/' + t)[0] == 200 for t in ('js/pl-dieu-phoi.js', 'css/pl-dieu-phoi.css')))
