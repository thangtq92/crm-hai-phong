"""Đội nhân sự AI (dv_ai) và chuỗi bước (dv_tc_chuoi) cùng chạy trên một máy lượt: một việc chỉ một bên đẩy, trần ngày tính chung, không bên nào qua mặt người duyệt."""
import time

from kiem.dich_vu import sua_khai
from kiem.dv_ai import _hm, _nhip, cho
from kiem.dv_tc_chuoi import doi, mo, san, toi

BAN = (529, {'error': {'type': 'overloaded_error'}})


def kiem(t):
    g = san(t)
    try:
        _thu_lai(t, t.ok, g)
        _mot_ben(t, t.ok, g)
        _tran(t, t.ok)
    finally:
        g.tat()


def _giao(t, i, ai='mkt-bien-tap'):
    return t.ql.post('dv/ai', ids=[i], ai=ai)[1]


def _buoc(t, i):
    return t.ql.get('dv/hm/mot', id=i)[1]['ai_viec'][-1]


def _thu_lai(t, ok, g):
    """AI bận giữa lúc đội AI đang làm: chỉ dv_ai hẹn giờ, vòng nền của Trợ lý không chạy lại hộ."""
    g.loi = {'lam': BAN}
    i = _hm(t, ten='Việc gặp lúc AI bận')
    _giao(t, i)
    v = cho(t, i, lambda h: h['ai_viec'][0]['tt'] == 'cho_lai')['ai_viec'][0]
    b = t.sql("SELECT tt,thu_luc,loi FROM dv_tc_buoc WHERE luot_id=? AND k='lam'", v['luot_id'])[0]
    ok('lượt của đội AI hỏng tạm: đội AI hẹn, bước không hẹn thêm giờ thứ hai', v['tt'] == 'cho_lai' and v['sau'] and b[0] == 'hong' and b[1] == '' and 'tự thử lại' not in b[2], (v, b))
    g.loi, n = {}, len(g.cua('lam'))
    time.sleep(22)
    ok('qua một vòng nền: không ai gọi lại trước giờ đội AI hẹn', len(g.cua('lam')) == n and _buoc(t, i)['tt'] == 'cho_lai', len(g.cua('lam')) - n)
    t.sql("UPDATE dv_ai SET sau='' WHERE hm_id=?", i)
    _nhip(t)
    h = cho(t, i, lambda h: h['tt'] == 1)
    so = t.sql("SELECT COUNT(*) FROM dv_tc_goi g JOIN dv_tc_buoc b ON b.id=g.buoc_id WHERE b.luot_id=? AND b.k='lam'", v['luot_id'])[0][0]
    ok('tới giờ thì chạy lại đúng một lần rồi nộp', h['tt'] == 1 and so == 2, (h['tt'], so))
    kq = [t.ql.post(p, id=v['luot_id'], **k)[0] for p, k in (('dv/tc/luot/duyet', {'dat': True}), ('dv/tc/luot/dua', {'noi': 'lich'}), ('dv/tc/luot/dua', {'noi': 'tri_thuc'}), ('dv/tc/luot/chay-lai', {}))]
    ok('bài đã nộp, chưa ai duyệt ở hạng mục thì không duyệt tắt, không đưa đi đâu', all(m in (400, 403, 409) for m in kq) and h['tt'] == 1, kq)


def _mot_ben(t, ok, g):
    """Cùng một hạng mục: ai cầm trước thì bên kia không nhận."""
    import threading
    ql = t.ql
    g.giu = {'lam': threading.Event()}
    i = _hm(t, ten='Việc đội AI đang cầm')
    _giao(t, i)
    dem = lambda: (t.sql('SELECT COUNT(*) FROM dv_tc_chuoi')[0][0], t.sql('SELECT COUNT(*) FROM dv_tc_luot')[0][0])  # noqa: E731
    n = dem()
    phieu = dict(skill='mkt-truong', de='Viết bài', so_luong=3, cong_lam='claude', cong_kiem='gpt', chuoi=True, hm_id=i, dau_vao={'chu_de': 'Cầu trục', 'kenh': 'Facebook'})
    r = ql.post('dv/tc/luot', **phieu)
    ok('hạng mục đội AI đang cầm: không mở chuỗi, không để lại dòng nào', r[0] == 409 and 'nhân sự AI' in r[1]['loi'] and dem() == n, (r, n, dem()))
    ql.post('dv/ai/viec', id=i, viec='dung')
    g.giu['lam'].set()
    g.giu = {}
    c = ql.post('dv/tc/luot', **phieu)
    ok('đội AI dừng rồi thì chuỗi nhận được', c[0] == 200 and c[1]['chuoi'], c)
    r = _giao(t, i)
    ok('hạng mục đang có chuỗi: đội AI bỏ qua kèm lý do', r['so'] == 0 and 'chuỗi' in r['bo_qua'][0]['ly'] and not ql.get('dv/hm/mot', id=i)[1]['ai'], r)
    _, l = toi(t, c[1]['chuoi'], 2, 'cho_duyet')  # chờ chuỗi đứng yên ở cổng duyệt: lúc nó tự mở bước hai thì có thêm một dòng nhật ký, không phải của lần lưu đang xét
    _giu_nguoi_cu(t, ok, i)
    ok('chuỗi vẫn đi tới cổng người duyệt', len(l) == 2 and l[1]['tt'] == 'cho_duyet', l)
    ql.post('dv/tc/chuoi/dung', id=c[1]['id'])
    ok('dừng chuỗi rồi thì đội AI nhận', _giao(t, i)['so'] == 1 and cho(t, i, lambda h: h['tt'] == 1)['tt'] == 1)


def _giu_nguoi_cu(t, ok, i):
    """Sửa hạng mục, chọn nhân sự AI mà bị từ chối (i đang có chuỗi): người làm cũ và mọi ô giữ nguyên, không ai bị gỡ."""
    ql = t.ql
    dong = lambda v: t.sql('SELECT * FROM dv_hm WHERE id=?', v)  # noqa: E731
    phieu = lambda v, **k: (lambda h: ql.post('dv/hm', id=v, updated=h['updated'], ten=h['ten'], han=h['han'], khach_duyet=False, lam_ngoai='', **k))(ql.get('dv/hm/mot', id=v)[1])  # noqa: E731
    ok('giao người thật', phieu(i, lam_id=t.id1)[0] == 200 and ql.get('dv/hm/mot', id=i)[1]['lam_id'] == t.id1)
    cu, nk = dong(i), t.sql('SELECT COUNT(*) FROM nhat_ky')
    r = phieu(i, lam_id='', mo_ta='Mô tả vừa sửa', ai='mkt-bien-tap')
    ok('đổi sang nhân sự AI bị từ chối: hạng mục y như cũ, nói rõ chưa lưu gì', r[0] == 409 and 'Chưa lưu gì' in r[1]['loi'] and 'chuỗi' in r[1]['loi'] and dong(i) == cu and t.sql('SELECT COUNT(*) FROM nhat_ky') == nk, r)
    n = t.sql('SELECT COUNT(*) FROM dv_hm')
    r = ql.post('dv/hm', ten='Việc mới giao mã lạ', khach_duyet=False, ai='khong-co')
    ok('thêm mới mà mã nhân sự AI sai thì không để lại hạng mục', r[0] == 400 and t.sql('SELECT COUNT(*) FROM dv_hm') == n, r)
    ok('người không có quyền giao thì chặn', t.s1.post('dv/hm', id=i, ten='x', ai='mkt-bien-tap')[0] == 403 and dong(i) == cu)
    j = _hm(t, ten='Việc đổi từ người sang AI', lam_id=t.id1)
    r = phieu(j, lam_id=t.id1, mo_ta='Mô tả mới', ai='mkt-bien-tap')
    h = ql.get('dv/hm/mot', id=j)[1]
    ok('giao được thì cả hai việc nằm trong một lần lưu', r[0] == 200 and r[1]['ai']['so'] == 1 and h['ai'] == 'mkt-bien-tap' and not h['lam_id'] and h['mo_ta'] == 'Mô tả mới', (r, h['ai'], h['lam_id']))
    ql.post('dv/ai/viec', id=j, viec='dung')
    t.sql('UPDATE dv_hm SET lam_id=NULL WHERE id=?', i)


def _tran(t, ok):
    """Một sổ tiền, một trần cho cả hai đường."""
    ql = t.ql
    lan = lambda: t.sql('SELECT COUNT(*) FROM (SELECT DISTINCT luot_id,vong FROM dv_tc_goi WHERE ngay=(SELECT MAX(ngay) FROM dv_tc_goi))')[0][0]  # noqa: E731
    tran = lambda n: ql.post('dv/tc/cong/tran', tran_lan=n, tran_usd=100, nguong=85)  # noqa: E731
    r = mo(t, ql)
    toi(t, r['chuoi'], 2, 'cho_duyet')
    doi(lambda: t.sql("SELECT COUNT(*) FROM dv_tc_goi WHERE tt='dang'")[0][0], lambda n: n == 0)
    n = lan()
    tran(n)
    i = _hm(t, ten='Việc lúc chuỗi đã dùng hết trần')
    s = _giao(t, i)['tinh_trang']
    ok('chuỗi dùng hết trần ngày thì đội AI chờ trong hàng, nói rõ', s['hom_nay'] < n and not s['san'] and 'trần' in s['ly_do'] and _buoc(t, i)['tt'] == 'hang', s)
    tran(n + 1)
    _nhip(t)
    cho(t, i, lambda h: h['tt'] == 1, 8)
    r = ql.post('dv/tc/luot', skill='mkt-truong', de='Viết bài', so_luong=3, cong_lam='claude', cong_kiem='gpt', chuoi=True, dau_vao={'chu_de': 'Cầu trục', 'kenh': 'Facebook'})
    ok('đội AI dùng nốt phần còn lại thì chuỗi không mở thêm', lan() == n + 1 and r[0] in (409, 429) and 'trần' in r[1]['loi'], (lan() - n, r))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
kiem.moi_truong = {'CRM_AI_KE_HOACH': '1'}  # mặc định tắt (dv_ai_tat.py), bài này thử lúc chủ dự án đã cho mở, với AI giả
