"""Kiểm Phòng Claude: ai xem được, số thật có ngay khi Claude chưa báo, khóa báo tiến độ (sai, hết hạn, bỏ, dồn), thân gửi sai kiểu, quá cỡ, báo trùng, báo cũ, khách thuê.
Chạy: python -X utf8 -B trung_tam/kiem/phong_claude_kiem.py"""
import datetime as dt
import http.client
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_t = tempfile.TemporaryDirectory(prefix='phong-claude-')
TT = os.path.join(_t.name, 'tinh-trang.json')
os.environ.update(HP_LEN_TT=TT, HP_LEN_YC=os.path.join(_t.name, 'len-ban'))  # phải đặt trước khi mở máy thử
from ns_chung import GOC, May  # noqa: E402

D, K, N = '/tt/api/phong-claude', '/tt/api/phong-claude/khoa', '/tt/api/phong-claude/nhip'
THE = '<img src=x onerror=alert(1)>'


def luc(phut=0):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def phien(ma='p1', tt='chay', **k):
    return {'ma': ma, 'ten': 'Phiên ' + ma, 'tt': tt, 'luc': luc(), **k}


def luong(ma, buoc='viet', p='p1', **k):
    return {'ma': ma, 'phien': p, 'ten': 'Luồng ' + ma, 'buoc': buoc, 'tu': luc(30), 'luc': luc(), 'ghi': '', **k}


with May(8744) as m:
    kt = m.kt

    def bao(khoa, than, duong=N, method='POST', dau='Bearer '):
        c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=15)
        c.request(method, duong, (than if isinstance(than, bytes) else json.dumps(than).encode()) if method == 'POST' else None, {'X-CRM': '1', **({'Authorization': dau + khoa} if khoa else {})})
        r = c.getresponse()
        chu = r.read()
        c.close()
        return r.status, json.loads(chu) if chu[:1] == b'{' else {}

    chu = m.nguoi('chu')
    kt('nhân viên, giám đốc, nhân sự không xem, không tạo khóa', all((n.get(D)[0], n.get(K)[0], n.post(K, {'viec': 'tao', 'mat_khau': m.mk})[0]) == (403,) * 3 for n in map(m.nguoi, ('a', 'gd', 'hr'))))
    kt('Chủ hệ thống khác không xem, không tạo khóa', (chu.get(D)[0], chu.get(K)[1], chu.post(K, {'viec': 'tao', 'mat_khau': m.mk})[0]) == (403, {'duoc': False}, 403))
    kt('chưa đăng nhập không xem được', bao('', b'', D, 'GET')[0] == 401)
    kt('người khác không thấy màn trên menu', 'phong-claude' not in chu.get('/tt/api/toi')[1]['user']['quyen'])
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    xem = lambda: q.get(D)[1]  # noqa: E731
    kt('người giao việc thấy màn trên menu', 'phong-claude' in q.get('/tt/api/toi')[1]['user']['quyen'])

    # ---------- Chưa có khóa, Claude chưa báo gì ----------
    r0 = xem()
    kt('đúng các phần trong hợp đồng', set(r0) == {'luc', 'bao_luc', 'cu', 'tom', 'phien', 'luong', 'chang', 'bien', 'vua', 'nhip', 'can_xem', 'khoa', 'may_chu'} and set(r0['tom']) == {'phien', 'dang_lam', 'xong', 'cho_ban', 'hong'}
       and set(r0['chang']) == {'yeu_cau', 'lam', 'kiem', 'ghep', 'golive'} and set(r0['chang']['golive']) == {'ban', 'luc', 'cho', 'tt'} and len(r0['nhip']) == 48, r0)
    kt('chưa báo thì để trống, không bịa', (r0['bao_luc'], r0['cu'], r0['phien'], r0['luong'], r0['khoa'], r0['tom']['dang_lam'], r0['chang']['kiem']['dat'], r0['chang']['golive']['tt']) == ('', True, [], [], {'co': False, 'han': ''}, 0, 0, 'yen'), r0)
    kt('bản đang chạy lấy từ lịch sử Golive', bool(re.fullmatch(r'\d+\.\d+', r0['chang']['golive']['ban'])) and bool(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d', r0['chang']['golive']['luc'])), r0['chang'])
    for i, (tt, uu) in enumerate((('moi', 1), ('moi', 3), ('hang', 1), ('gui', 1), ('loai', 1))):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,uu) VALUES(?,?,'tay','Việc thử',?,?,?)", (900_001 + i, f'thu:{i}', tt, luc(), uu))
    with open(TT, 'w', encoding='utf-8') as f:
        json.dump({'dang': 'a' * 40, 'moi': {'ma': 'b' * 40, 'so': '9.1', 'hoi': 'đụng quyền'}, 'tu': True}, f)
    r = xem()
    kt('số chờ duyệt, đã duyệt, gấp là số thật', r['chang']['yeu_cau'] == {'moi': 2, 'duyet': 1, 'gap': 2}, r['chang'])
    kt('bản chờ duyệt lấy từ phần đưa bản lên', (r['chang']['golive']['cho'], r['chang']['golive']['tt'], r['tom']['cho_ban'] - r0['tom']['cho_ban']) == ('9.1', 'cho_duyet', 3), r)
    kt('việc cần xem dẫn tới đúng màn, đỏ đứng trước', {'#so-yeu-cau?tab=duyet', '#suc-khoe?the=golive'} <= {v['dich'] for v in r['can_xem']} and r['can_xem'][0]['muc'] == 'do' and len(r['can_xem']) <= 12, r['can_xem'])
    with open(TT, 'w', encoding='utf-8') as f:
        json.dump({'dang': 'a' * 40, 'moi': {'ma': 'b' * 40, 'so': '9.1', 'hoi': ''}, 'tu': True, 'vuong': 'Kiểm hỏng'}, f)
    kt('bản vướng thì báo đỏ, bản tự lên thì không tính là chờ duyệt', [(v['cho'], v['tt']) for v in [xem()['chang']['golive']]] == [('', 'vuong')] and any('Kiểm hỏng' in v['chu'] for v in xem()['can_xem']))

    # ---------- Khóa ----------
    kt('chưa có khóa thì đường báo đóng', bao('hpn_' + 'a' * 43, {})[0] == 401 and bao('', {})[0] == 401)
    kt('sai mật khẩu thì không tạo', q.post(K, {'viec': 'tao', 'mat_khau': 'sai'})[0] == 400 and not q.get(K)[1]['co'])
    k1 = q.post(K, {'viec': 'tao', 'mat_khau': m.mk})[1].get('khoa', '')
    luu = c.execute("SELECT gia_tri FROM rieng WHERE khoa='phong_claude_khoa'").fetchone()[0]
    kt('tạo được khóa, chỉ lưu dấu băm', bool(re.fullmatch(r'hpn_[\w-]{43}', k1)) and k1[4:] not in luu and set(q.get(K)[1]) == {'duoc', 'co', 'tao', 'het', 'dung'})
    kt('màn biết đã có khóa, không trả khóa', xem()['khoa']['co'] and xem()['khoa']['han'] > luc() and k1 not in json.dumps(xem()))
    kt('khóa chỉ ghi, không đọc được gì', [bao(k1, b'', u, 'GET')[0] for u in (D, K, '/tt/api/so-yeu-cau', '/tt/api/so-loi/tu-xa', '/tt/api/suc-khoe')] == [401] * 5 and bao(k1, b'', N, 'GET')[0] in (404, 405))

    # ---------- Báo tiến độ ----------
    goi = {'phien': [phien()], 'luong': [luong('l1'), luong('l2', 'xong'), luong('l3', 'loi', ghi=THE), luong('l4', 'cho', ghi='chờ duyệt giá')], 'kiem': {'dang': 1, 'dat': 20, 'hong': 2, 'ghi': 'nhóm lop'},
           'ghep': {'so': 7, 'ban': '3.88'}, 'vua': [{'luc': luc(1), 'kieu': 'viet', 'chu': 'Viết xong ' + THE, 'phien': 'p1'}, {'luc': luc(60 * 24 * 8), 'kieu': 'viet', 'chu': 'quá cũ', 'phien': 'p1'}]}
    ma, kq = bao(k1, goi)
    r = xem()
    kt('báo được, dòng quá 7 ngày bị bỏ', ma == 200 and kq['them'] == 1 and not any(v['chu'] == 'quá cũ' for v in r['vua']), kq)
    kt('hiện đúng số Claude báo', (r['cu'], r['tom']['phien'], r['tom']['dang_lam'], r['tom']['xong'], r['tom']['hong'], r['chang']['lam']['so'], r['chang']['kiem'], r['chang']['ghep']) == (False, 1, 1, 1, 1, 1, goi['kiem'], goi['ghep']), r)
    kt('phiên có số luồng chạy, xong, tổng', [(p['chay'], p['xong'], p['tong']) for p in r['phien']] == [(1, 1, 4)] and set(r['phien'][0]) == {'ma', 'ten', 'tt', 'chay', 'xong', 'tong', 'luc'} and set(r['luong'][0]) == {'ma', 'phien', 'ten', 'buoc', 'tu', 'luc', 'ghi'}, r['phien'])
    kt('chữ có thẻ HTML giữ nguyên là chữ, trả kiểu JSON', next(v['ghi'] for v in r['luong'] if v['ma'] == 'l3') == THE and any(THE in v['chu'] for v in r['vua']) and q.goi('GET', D)[0] == 200 and q.td['content-type'].startswith('application/json') and q.td['x-content-type-options'] == 'nosniff')
    n1 = sum(r['nhip'])
    ma, kq = bao(k1, goi)
    kt('báo trùng không nhân đôi', ma == 200 and kq['them'] == 0 and sum(xem()['nhip']) == n1 and len(xem()['luong']) == 4, kq)
    bao(k1, {'phien': [phien('p2', 'xong', tong=9, xong=9)]})
    r = xem()
    kt('phiên khác báo thì phiên cũ giữ nguyên', {p['ma']: p['tong'] for p in r['phien']} == {'p1': 4, 'p2': 9} and len(r['luong']) == 4 and r['chang']['ghep']['so'] == 7, r['phien'])
    bao(k1, {'phien': [phien()], 'luong': [luong('l9')]})
    kt('báo lại thì thay trọn luồng của phiên đó', [v['ma'] for v in xem()['luong']] == ['l9'])
    bao(k1, {'phien': [phien(ten='x' * 500)], 'luong': [luong('l9', ghi='y' * 900, luc=luc() + '+07:00' if dt.datetime.now().astimezone().utcoffset() == dt.timedelta(hours=7) else luc())]})
    r = xem()
    kt('chữ dài bị cắt', len(next(p['ten'] for p in r['phien'] if p['ma'] == 'p1')) == 80 and len(r['luong'][0]['ghi']) == 200)

    # ---------- Thân gửi sai ----------
    truoc = [xem()[k] for k in ('phien', 'luong', 'chang')]
    sai = [b'', b'[]', b'{"phien":', b'\xff\xfe', {'phien': 'x'}, {'phien': [1]}, {'phien': [{**phien(), 'ma': 5}]}, {'phien': [phien(tt='la')]}, {'phien': [phien(tt=[])]}, {'phien': [phien(ten='')]}, {'phien': [phien(chay=-1)]},
           {'phien': [phien(chay=True)]}, {'phien': [phien(luc='hôm qua')]}, {'phien': [phien(luc=5)]}, {'phien': [phien(luc=luc(-600))]}, {'phien': [phien(), phien()]}, {'luong': [luong('a')]},
           {'phien': [phien()], 'luong': [luong('a', 'bay')]}, {'phien': [phien(f'q{i}') for i in range(13)]}]
    kq = [bao(k1, b)[0] for b in sai]
    kt('sai kiểu, thiếu, trùng, quá số dòng đều bị từ chối', kq == [400] * len(sai), kq)
    kt('lần gửi sai không đổi gì', truoc == [xem()[k] for k in ('phien', 'luong', 'chang')])

    kt('quá 64 KB thì từ chối', bao(k1, b' ' * 65_537)[0] == 413)

    # ---------- Báo cũ, giữ 24 giờ ----------
    cu = json.loads(c.execute("SELECT gia_tri FROM rieng WHERE khoa='phong_claude'").fetchone()[0])
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='phong_claude'", (json.dumps(cu | {'bao_luc': luc(11)}),))
    c.execute('UPDATE pc_phien SET nhan=?', (luc(11),))
    r = xem()
    kt('quá 10 phút không báo thì ghi là cũ, không đếm là đang chạy', (r['cu'], r['tom']['phien'], r['tom']['dang_lam']) == (True, 0, 0) and next(p['tt'] for p in r['phien'] if p['ma'] == 'p1') == 'nghi' and r['luong'] and any('chưa báo' in v['chu'] for v in r['can_xem']), r)
    c.execute("UPDATE pc_luong SET buoc='ghep',luc=?", (luc(60 * 25),))
    kt('luồng xong quá 24 giờ thì thôi hiện', xem()['luong'] == [] and xem()['tom']['xong'] == 0)

    # ---------- Đổi, hết hạn, dò, bỏ ----------
    k2 = q.post(K, {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']
    kt('đổi khóa thì khóa cũ hỏng ngay', bao(k1, {})[0] == 401)
    k = json.loads(c.execute("SELECT gia_tri FROM rieng WHERE khoa='phong_claude_khoa'").fetchone()[0])
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='phong_claude_khoa'", (json.dumps(k | {'het': '2020-01-01T00:00:00'}),))
    kt('hết hạn thì đóng', bao(k2, {})[0] == 401 and xem()['khoa']['co'] is False)
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='phong_claude_khoa'", (json.dumps(k),))
    kt('sai kiểu dòng khóa thì đóng', bao(k2, {}, dau='Basic ')[0] == 401)
    kt('gọi dồn thì bị chặn', 429 in [bao(k2, {})[0] for _ in range(35)])
    kt('dò khóa thì bị chặn', 429 in [bao('hpn_' + 'b' * 43, {})[0] for _ in range(12)])
    kt('bỏ khóa cần mật khẩu', q.post(K, {'viec': 'bo'})[0] == 400 and q.post(K, {'viec': 'bo', 'mat_khau': m.mk})[0] == 200 and bao(k2, {})[0] in (401, 429) and q.get(K)[1]['co'] is False)
    kt('nhật ký có ghi, không có khóa', c.execute("SELECT COUNT(*) FROM nhat_ky WHERE viec='Khóa báo tiến độ'").fetchone()[0] == 3 and not any('hpn_' in str(r) for r in c.execute('SELECT * FROM nhat_ky')))
    c.close()

    # ---------- Màn: mã phiên là chữ tự do, có dấu " mà ghép thẳng vào bộ chọn thì cả màn dừng vẽ ----------
    js = {}
    for t in ('phong-claude-canh.js', 'sa-ban-ve.js'):
        with open(os.path.join(GOC, 'trung_tam', 'web', 'js', t), encoding='utf-8') as f:
            js[t] = f.read()
    kt('màn tìm nhãn theo mã phiên đã thoát ký tự', all('[data-k="${CSS.escape(o.k)}"]' in s and '`[data-k="${o.k}"]`' not in s for s in js.values()))

    # ---------- Khách thuê ----------
    ra = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f"""
import sys; sys.path.insert(0,{GOC!r})
from trung_tam import goi_thue as G
print([G.bi_chan(p,d)[0] for p,d in (('GET',{D!r}),('GET',{K!r}),('POST',{K!r}),('POST',{N!r}))], G.loc_man(['phong-claude','muc-tieu']))
"""], env={**os.environ, 'HP_KHACH': 'cong-ty-thu', 'HP_GOI': os.path.join(_t.name, 'khong-co')}, capture_output=True, text=True, encoding='utf-8')
    kt('khách thuê không có màn, gọi thẳng cũng không được', ra.stdout.startswith('[404, 404, 404, 404]') and 'phong-claude' not in ra.stdout, ra.stdout + ra.stderr)
