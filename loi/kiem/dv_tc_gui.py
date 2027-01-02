"""Tự gửi việc Trợ lý sang Claude: nối lịch chạy, mở đúng một phiên khi có bước tới lượt, chỉ gửi mã lượt, không mở trùng, lỗi thì báo và gửi lại được. Claude là máy giả ở 127.0.0.1."""
import json
import re
import time

from kiem.dich_vu import sua_khai
from kiem.dv_tc import CHOT, NHAP, _tin, buoc, cho_xong, dung, goi, gui
from kiem.tc_gia import KHOA, bai_kiem

P, URL, TK = '/api/dv/tc/tu-xa', 'https://api.anthropic.com/v1/claude_code/routines/trig_01ThuNghiem234/fire', 'sk-ant-' + 'oat01-KhoaGiaDeKiem_-7788'
V = 'dv/tc/cong/phien'


def kiem(t):
    g = dung(t)
    try:
        _chay(t, t.ok, g)
    finally:
        g.tat()


def _chay(t, ok, g):
    ql, a, b, la = t.ql, t.s1, t.s2, t.la
    mot = lambda i, m=ql: m.get('dv/tc/luot/mot', id=i)[1]  # noqa: E731

    def cho(i, *tt):
        """Chờ luồng nền ghi xong tình trạng gửi."""
        het = time.time() + 10
        while (d := mot(i)['gui'])['tt'] not in tt and time.time() < het:
            time.sleep(.03)
        return d

    def lui(i, phut):
        """Đẩy mốc giờ của lần gửi về trước, coi như đã trôi qua ngần ấy phút."""
        t.sql("UPDATE dv_tc_vong SET mo=json_set(mo,'$.luc',strftime('%Y-%m-%dT%H:%M:%S',json_extract(mo,'$.luc'),?),'$.nhan','') WHERE luot_id=? AND mo<>''", f'-{phut} minutes', i)
    ql.post('dv/tc/goi/nhap', goi=goi())

    # Chưa nối thì y như cũ
    cu = gui(a, 'chep')[1]['id']
    ok('chưa nối: không gửi, nói vì sao, vẫn chép tay được', a.post('dv/tc/luot/gui', id=cu)[0] == 409 and not mot(cu)['gui']['noi'] and a.get('dv/tc/lenh', id=cu, buoc='lam')[0] == 200 and not ql.get('dv/tc/tong')[1]['tu_gui'])
    noi = lambda m=ql, **k: m.post(V, **{'viec': 'noi', 'dia_chi': URL, 'khoa': TK, 'mat_khau': t.mk} | k)  # noqa: E731
    ok('nối: sai mật khẩu, không phải quản lý thì chặn', noi(mat_khau='sai')[0] == 400 and noi(a)[0] == 403)
    xau = [URL.replace('https', 'http'), URL.replace('.com', '.com.la.vn'), URL.replace('api.', 'a@api.'), URL + '?x=1', URL + '\n/x', 'https://la.vn/fire', '', None, 5, [URL]]
    ok('nối: địa chỉ lạ, khóa sai dạng thì không nhận', [noi(dia_chi=u)[0] for u in xau] == [400] * len(xau) and [noi(khoa=k)[0] for k in ('x', '', None, 'hpa_' + 'a' * 43)] == [400] * 4)
    k = ql.post(V, viec='tao', mat_khau=t.mk)[1]['khoa']
    i0 = gui(a, 'phien')[1]['id']
    ok('có khóa phiên mà chưa nối lịch: không gọi ra ngoài', not g.mo and mot(i0)['gui']['tt'] == '')
    ok('nối được, không trả lại khóa hay địa chỉ', noi()[0] == 200 and ql.get(V)[1]['noi'] and ql.get(V)[1]['duoi'] == 'm234' and ql.get('dv/tc/tong')[1]['tu_gui']
       and not any(c in json.dumps([ql.get('dv/tc/cong')[1], ql.get(V)[1], ql.get('nhat_ky')[1], t.sql('SELECT value FROM settings')]) for c in (TK, 'trig_01')))

    # Lượt đang chép tay, bấm Gửi sang Claude
    ok('người khác không gửi hộ được', b.post('dv/tc/luot/gui', id=cu)[0] in (403, 404) and not g.mo)
    ok('bấm Gửi: lượt chép tay chuyển sang Claude', a.post('dv/tc/luot/gui', id=cu)[0] == 200)
    d = cho(cu, 'duoc')
    ok('mở đúng một phiên, có link, đúng khóa, CHỈ GỬI MÃ LƯỢT', len(g.mo) == 1 and g.mo[0] == (URL[25:], 'Bearer ' + TK, {'text': f'Lượt {cu}'}) and d['link'] == 'https://claude.ai/code/session_01Thu1abc' and d['song'], (g.mo, d))
    ok('các bước sau và vòng sau cũng đi Claude', {x['cong'] for x in mot(cu)['vong'][0]['buoc']} == {'phien', 'may'} and mot(cu)['luot']['cong_kiem'] == 'phien')
    ok('bấm lần nữa khi phiên đang làm thì không mở phiên hai', a.post('dv/tc/luot/gui', id=cu)[0] == 409 and len(g.mo) == 1)

    # Phiên làm trọn lượt
    lay = lambda i=None, **q: la.goi('GET', P + (f'?luot={i}' if i else ''), {}, dau={'Authorization': 'Bearer ' + k})  # noqa: E731
    nop = lambda i, x, kq: la.goi('POST', P, dict(id=i, buoc=x['buoc'], dau=x['dau'], ket_qua=kq), dau={'Authorization': 'Bearer ' + k})  # noqa: E731
    ds = lay(cu)[1]['ds']
    ok('?luot chỉ trả việc của lượt đó', [x['id'] for x in ds] == [cu] and {x['id'] for x in lay()[1]['ds']} == {cu, i0} and lay('1x')[0] == 400)
    nop(cu, ds[0], NHAP)
    kiem_cu = lay(cu)[1]['ds']
    a.post('dv/tc/luot/chay-lai', id=cu, buoc='lam')
    nop(cu, lay(cu)[1]['ds'][0], NHAP + ' Bản hai.')
    ok('bài chấm bản nháp cũ không dính vào bản nháp mới', kiem_cu[0]['buoc'] == lay(cu)[1]['ds'][0]['buoc'] and nop(cu, kiem_cu[0], bai_kiem())[0] == 404 and buoc(mot(cu), 'soi_so')['tt'] == 'cho')
    a.post('dv/tc/luot/chay-lai', id=cu, buoc='lam')
    ds = lay(cu)[1]['ds']
    ok('màn thấy Claude đã nhận việc', mot(cu)['gui']['nhan'] != '')
    nop(cu, ds[0], NHAP)
    for x in lay(cu)[1]['ds']:
        nop(cu, x, bai_kiem())
    nop(cu, lay(cu)[1]['ds'][0], CHOT)
    ok('một phiên làm hết các bước, không mở thêm', mot(cu)['luot']['tt'] == 'cho_duyet' and len(g.mo) == 1, g.mo)
    ok('hết việc thì phiên nghỉ', lay(cu)[1]['ds'] == [] and mot(cu)['gui'] | {'nhan': ''} == mot(cu)['gui'] | {'nhan': '', 'tt': 'nghi', 'song': False})
    ql.post('dv/tc/luot/duyet', id=cu, dat=False, gop_y='Viết ngắn lại')
    ok('trả lại: vòng mới tự mở phiên mới', cho(cu, 'duoc')['song'] and len(g.mo) == 2)

    # Gửi việc mới thì tự chạy; lỗi thì nói rõ, gửi lại được
    g.tra_mo = (401, {'error': {'message': 'bad ' + TK}})
    i = gui(a, 'phien')[1]['id']
    d = cho(i, 'hong')
    ok('khóa hỏng: báo rõ, không lộ khóa', d['tt'] == 'hong' and not d['song'] and 'khóa' in d['cau'] and TK not in json.dumps(mot(i)), d)
    g.tra_mo = (504, {})
    ok('gửi lại được ngay sau lỗi chắc chắn', a.post('dv/tc/luot/gui', id=i)[0] == 200)
    d = cho(i, 'chua_ro')
    ok('chưa rõ đã mở chưa: giữ, không gửi lại ngay', d['song'] and a.post('dv/tc/luot/gui', id=i)[0] == 409, d)
    lui(i, 6)
    g.tra_mo = (200, {'claude_code_session_url': 'https://la.vn/session_01LaLaLa', 'type': 'routine_fire'})
    ok('quá 5 phút thì gửi lại được, không dùng link lạ', a.post('dv/tc/luot/gui', id=i)[0] == 200 and cho(i, 'duoc')['link'] == 'https://claude.ai/code', mot(i)['gui'])
    lui(i, 14)
    ok('phiên im 14 phút vẫn coi là đang làm', mot(i)['gui']['song'])
    lui(i, 2)
    ok('im quá 15 phút thì cho gửi lại', not mot(i)['gui']['song'])
    g.tra_mo = None
    n = len(g.mo)
    ok('hủy lượt thì không gửi được', a.post('dv/tc/luot/huy', id=i)[0] == 200 and a.post('dv/tc/luot/gui', id=i)[0] == 409 and len(g.mo) == n)

    # Xen với AI gọi bằng khóa API: Claude API làm, phiên kiểm
    ql.post('dv/tc/cong', ma='claude', khoa=KHOA['claude'], mat_khau=t.mk)
    i = gui(a, 'claude', 'phien')[1]['id']
    ok('AI khác làm xong thì mới mở phiên cho người kiểm', cho(i, 'duoc')['song'] and len(g.mo) == n + 1 and buoc(mot(i), 'lam')['tt'] == 'xong')
    for x in lay(i)[1]['ds']:
        nop(i, x, bai_kiem())
    ok('phiên kiểm xong, AI khác chốt, không mở thêm phiên', cho_xong(ql, i)['luot']['tt'] == 'cho_duyet' and len(g.mo) == n + 1)

    # Trần, bỏ nối
    tran = 0
    for _ in range(34):
        j = gui(b if _ % 2 else a, 'phien')
        if j[0] != 200:
            break
        if (d := cho(j[1]['id'], 'duoc', 'hong'))['tt'] == 'hong':
            tran = 1
            break
    ok('quá trần mỗi giờ thì ngừng gọi, lượt vẫn chờ', tran and '30' in d['cau'] and len(g.mo) == 30 and mot(j[1]['id'])['luot']['tt'] == 'cho_ai', (j, d, len(g.mo)))
    ket = lambda: {u: x for x in _tin(t) if x['khoa'] == 'dv_tc_ket' for u in x['ai']}  # noqa: E731
    r, u = j[1]['id'], t.sql('SELECT nguoi FROM dv_tc_luot WHERE id=?', j[1]['id'])[0][0]
    x = ket()
    ok('D-06 không mở được phiên: chuông báo đúng người gửi, mở đúng lượt', set(x) == {u} and x[u]['ids'] == [str(r)] and x[u]['duong'].endswith(f'luot={r}') and x[u]['loai'] == 'dv_tc', x)
    ql.post('dv/tc/cong/tran', tran_lan=1, tran_usd=5, nguong=85)
    q = gui(a, 'phien')
    ok('D-06 hết lượt ngày: câu báo không hứa tự chạy tiếp', q[0] == 429 and 'chạy tiếp' not in q[1]['loi'] and 'Mai gửi lại' in q[1]['loi'], q)
    t.sql("INSERT INTO dv_ai(hm_id,ai,tt,luot_id,created) VALUES(0,'mkt-bien-tap','dang',?,'2027-01-01')", r)
    ok('lượt của đội AI, CRM tự mở lại: không báo', not ket())
    t.sql('DELETE FROM dv_ai WHERE luot_id=?', r)
    def tay(**cong):
        """Đặt cổng, tình trạng từng bước rồi xem chuông, xong trả lại như cũ."""
        cu = t.sql('SELECT cong,tt,id FROM dv_tc_buoc WHERE luot_id=?', r)
        for k_, (c_, tt_) in cong.items():
            t.sql('UPDATE dv_tc_buoc SET cong=?,tt=? WHERE luot_id=? AND k=?', c_, tt_, r, k_)
        kq = bool(ket())
        for x_ in cu:
            t.sql('UPDATE dv_tc_buoc SET cong=?,tt=? WHERE id=?', *x_)
        return kq
    ok('L4 đã dán tay bước đầu: hết chuông', not tay(lam=('chep', 'xong')))
    ok('L4 bước đầu do Claude làm xong, bước sau chưa gửi được: vẫn báo', tay(lam=('phien', 'xong')))
    t.sql("UPDATE dv_tc_luot SET cong_lam='chep' WHERE id=?", r)
    ok('L4 phần làm vốn chọn chép tay, phần kiểm chưa gửi được: vẫn báo', tay(lam=('chep', 'xong')))
    t.sql("UPDATE dv_tc_luot SET cong_lam='phien' WHERE id=?", r)
    a_, n_ = a if u == t.id1 else b, 'dv/tc/luot/chay-lai'
    q = a_.post(n_, id=r, cong_lam='chep', cong_kiem='chep')
    ok('L4 chuyển cả lượt sang chép tay: hết chuông', q[0] == 200 and not ket(), (q, ket()))
    t.sql("UPDATE dv_tc_buoc SET cong='phien' WHERE luot_id=? AND cong='chep'", r)
    t.sql("UPDATE dv_tc_luot SET cong_lam='phien',cong_kiem='phien' WHERE id=?", r)
    ok('chuông còn nếu vẫn chờ Claude', bool(ket()))
    t.sql("UPDATE dv_tc_vong SET mo=json_set(mo,'$.tt','duoc') WHERE luot_id=?", r)
    ok('gửi lại được thì hết chuông', not ket())
    ok('bỏ nối phải có mật khẩu, bỏ rồi thì thôi gửi', ql.post(V, viec='cat', mat_khau='x')[0] == 400 and ql.get(V)[1]['noi'] and ql.post(V, viec='cat', mat_khau=t.mk)[0] == 200 and not ql.get('dv/tc/tong')[1]['tu_gui'])
    ok('mã lượt là số', all(re.fullmatch(r'Lượt \d+', x[2]['text']) for x in g.mo))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
