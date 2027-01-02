"""Chuỗi bước của Trợ lý chuyên môn với AI giả: tự sang bước, dừng ở cổng, dừng khi máy soát thấy lỗi, trả lại, dừng tay, thiếu ô, tự thử lại lỗi tạm thời, dọn bước treo.
Điều phải chứng minh: không có đường nào đưa bản mới 'qua bước' sang Lịch nội dung hay Kho tri thức khi chưa có người duyệt.
Việc nền chạy thật theo vòng 20 giây của máy chủ, không mở màn để kích; giờ hẹn thì dời về trước cho khỏi chờ."""
import sqlite3
import threading
import time

from kiem.dich_vu import sua_khai
from kiem.dv_tc import CTX, buoc, cho_xong, dat, dung, goi
from kiem.tc_gia import KHOA, bai_kiem

SACH = 'BANCHOT Cầu trục 50 tấn, bảo hành 24 tháng.\n=== ĐÃ SỬA GÌ ===\n- Không sửa'
CU = dict(skill='mkt-truong', de='Viết bài về cầu trục', so_luong=3, cong_lam='claude', cong_kiem='gpt', chuoi=True)


def sk(ma, *o):
    return dict(ma=ma, ten='Vai ' + ma, tang='lam', vai_tro='Vai thử', viec_mau=[], dau_ra='Bài', huong_dan='Làm đúng việc của vai ' + ma, ctx=['cong-ty'], dau_vao=[dict(k=k, ten=t, goi_y='', bat_buoc=b) for k, t, b in o])


def bo_vai():
    return [sk('mkt-truong', ('ghi_rieng', 'Ghi riêng Leader', False)), sk('mkt-nghien-cuu', ('chu_de', 'Chủ đề', True)), sk('mkt-chien-luoc'), sk('mkt-bien-tap', ('kenh', 'Kênh đăng', True)), sk('mkt-kiem-duyet')]


def san(t, *them):
    """Gói vai, khóa AI giả, trần đủ rộng. Trả nhà AI giả, đang trả bài sạch."""
    g, ql = dung(t), t.ql
    r = ql.post('dv/tc/goi/nhap', goi=goi([*bo_vai(), *them], CTX[:1]))
    assert r[0] == 200, r
    for n in KHOA:
        r = ql.post('dv/tc/cong', ma=n, khoa=KHOA[n], model={'gpt': 'mau-chu-1', 'gemini': 'mau-g-1'}.get(n), gia_vao=1, gia_ra=2)
        assert r[0] == 200, r
    ql.post('dv/tc/cong/tran', tran_lan=200, tran_usd=100, nguong=85)
    g.tra['chot'] = SACH
    return g


def doi(lay, dung_, giay=30):
    """Chờ tới khi dung_(lay()) đúng. Trả lần đọc cuối."""
    het = time.time() + giay
    while not dung_(v := lay()) and time.time() < het:
        time.sleep(.1)
    return v


def chuoi(t, c):
    db = sqlite3.connect(t.db_path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        return dict(db.execute('SELECT * FROM dv_tc_chuoi WHERE id=?', (c,)).fetchone()), [dict(r) for r in db.execute('SELECT * FROM dv_tc_luot WHERE chuoi_id=? ORDER BY chuoi_buoc,id', (c,))]
    finally:
        db.close()


def toi(t, c, so, tt):
    """Chờ chuỗi có đủ `so` lượt và lượt cuối ở trạng thái tt. Máy chủ ghi lượt trước, ghi lý do dừng của chuỗi ngay sau đó:
    máy bận mà đọc vào giữa thì thấy lý do còn trống, nên chờ cả hai. Không bao giờ có lý do thì hết giờ, phép kiểm vẫn báo hỏng."""
    return doi(lambda: chuoi(t, c), lambda v: len(v[1]) == so and v[1][-1]['tt'] == tt and (tt != 'cho_duyet' or bool(v[0]['ly'])))


def mo(t, m, **k):
    r = m.post('dv/tc/luot', **{**CU, 'dau_vao': {'chu_de': 'Cầu trục', 'kenh': 'Facebook'}, **k})
    assert r[0] == 200, r
    return r[1]


def kiem(t):
    ok = t.ok

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)
    g = san(t)
    try:
        _mo(t, ok, ko)
        _ca_chuoi(t, ok, ko, g)
        _dung_lai(t, ok, ko, g)
        _tra_lai(t, ok, g)
        _thieu(t, ok, ko)
        _thu_lai(t, ok, g)
        _treo(t, ok, g)
        _le(t, ok)
    finally:
        g.tat()


def _mo(t, ok, ko):
    a, c = t.s1, t.ql.get('dv/tc/tong')[1]['chuoi']
    ok('màn biết vai nào chạy được cả chuỗi, cổng nào, ô nào', set(c) == {'mkt-truong', 'mkt-nghien-cuu', 'mkt-chien-luoc', 'mkt-bien-tap'} and [b['cong'] for b in c['mkt-truong']['buoc']] == ['', 'Duyệt kế hoạch', '', 'Duyệt bài'] and [(o['k'], o['bat_buoc']) for o in c['mkt-truong']['o']] == [('chu_de', True), ('kenh', False)], c)
    ko('vai bước cuối không mở chuỗi', a.post('dv/tc/luot', **{**CU, 'skill': 'mkt-kiem-duyet'}))
    ko('thiếu ô của bước đầu thì không mở', a.post('dv/tc/luot', **CU, dau_vao={}))
    ko('ô lạ thì từ chối', a.post('dv/tc/luot', **CU, dau_vao={'chu_de': 'x', 'la': 'y'}))
    t.ql.post('dv/tc/skill', ma='mkt-kiem-duyet', bat=False)
    r = a.post('dv/tc/luot', **CU, dau_vao={'chu_de': 'x'})
    ok('thiếu vai sau thì nói tên vai trước khi tốn tiền', r[0] == 404 and 'Kiểm duyệt' in r[1]['loi'] and 'mkt-truong' not in t.ql.get('dv/tc/tong')[1]['chuoi'], r)
    t.ql.post('dv/tc/skill', ma='mkt-kiem-duyet', bat=True)
    ok('mở hỏng thì không để lại chuỗi hay lượt nào', t.sql('SELECT (SELECT COUNT(*) FROM dv_tc_chuoi),(SELECT COUNT(*) FROM dv_tc_luot)') == [(0, 0)])


def _ca_chuoi(t, ok, ko, g):
    a, ql = t.s1, t.ql
    r = mo(t, a, ma_gui='ca-chuoi')
    ok('bấm gửi lại không ra chuỗi thứ hai', mo(t, a, ma_gui='ca-chuoi') == r and t.sql('SELECT COUNT(*) FROM dv_tc_chuoi') == [(1,)])
    c, l = toi(t, r['chuoi'], 2, 'cho_duyet')
    ok('tự tới cổng 1 rồi dừng', [x['tt'] for x in l] == ['qua', 'cho_duyet'] and c['tt'] == 'chay' and 'cổng 1' in c['ly'], (c, [x['tt'] for x in l]))
    ok('bước sau nhận bản đã chốt của bước trước', any('Bản đã chốt của bước trước: Vai mkt-nghien-cuu' in x[2] and 'BANCHOT' in x[2] for x in g.cua('lam')))
    qua = l[0]['id']
    kq = [m.post(p, id=qua, **b) for m in (a, ql) for p, b in (('dv/tc/luot/dua', {'noi': 'lich'}), ('dv/tc/luot/dua', {'noi': 'tri_thuc'}), ('dv/tc/luot/duyet', {'dat': True}), ('dv/tc/luot/chay-lai', {}), ('dv/tc/luot/huy', {}))]
    ok('KHÔNG ĐƯA ĐƯỢC lượt qua bước đi đâu, không duyệt, chạy lại, hủy được', all(x[0] in (403, 409) for x in kq) and t.sql('SELECT (SELECT COUNT(*) FROM dv_bai WHERE bo=0),(SELECT COUNT(*) FROM dv_tc_luot WHERE bai_id IS NOT NULL OR tri_id IS NOT NULL)') == [(0, 0)], kq)
    d = a.get('dv/tc/luot/mot', id=qua)[1]
    ok('màn lượt cho thấy đang ở bước nào', (d['chuoi']['buoc'], d['chuoi']['tong'], d['chuoi']['day'], d['chuoi']['dung']) == (2, 4, 1, True) and [x['luot'] for x in d['chuoi']['ds']] == [qua, l[1]['id'], None, None] and not d['quyen']['huy'], d['chuoi'])
    ko('người gửi không tự duyệt cổng', a.post('dv/tc/luot/duyet', id=l[1]['id'], dat=True), (403,))
    ok('người duyệt bấm Đạt', dat(ql, l[1]['id'])[0] == 200)
    c, l = toi(t, r['chuoi'], 4, 'cho_duyet')
    ok('sau Đạt tự tới cổng 2 rồi dừng, chưa có bài nào', [x['tt'] for x in l] == ['qua', 'dat', 'qua', 'cho_duyet'] and 'cổng 2' in c['ly'] and t.sql('SELECT COUNT(*) FROM dv_bai') == [(0,)], [x['tt'] for x in l])
    ok('lượt tự mở đứng tên người mở chuỗi, cùng cổng AI', {(x['nguoi'], x['cong_lam'], x['cong_kiem'], x['so_luong']) for x in l} == {(t.id1, 'claude', 'gpt', 3)}, l)
    d = ql.get('dv/tc/luot/mot', id=l[3]['id'])[1]
    ok('ở cổng cuối thấy bài sắp thành nháp', d['chuoi']['bai'] and d['chuoi']['bai']['id'] == l[2]['id'] and 'BANCHOT' in d['chuoi']['bai']['md'], d['chuoi'])
    dat(ql, l[3]['id'])
    c, l = chuoi(t, r['chuoi'])
    b = t.sql('SELECT id,tt FROM dv_bai')  # tt dưới 3: chưa gửi duyệt bài
    ok('duyệt cổng cuối: đúng một bài NHÁP, người duyệt bài là người thật', c['tt'] == 'xong' and not c['ly'] and len(b) == 1 and b[0][1] < 3 and l[2]['tt'] == 'dat' and l[2]['duyet_id'] == l[3]['duyet_id'] != t.id1 and l[2]['bai_id'] == b[0][0], (c, b, l[2]))
    a.post('dv/tc/luot/dua', id=l[3]['id'], noi='lich')
    ok('bấm đưa lại không ra bài thứ hai', t.sql('SELECT COUNT(*) FROM dv_bai') == [(1,)])
    ko('chuỗi xong thì không dừng, không làm tiếp', a.post('dv/tc/chuoi/dung', id=l[3]['id']), (409,))


def _dung_lai(t, ok, ko, g):
    a = t.s1
    for ten, khoa, chu, can in (('lỗi nặng', 'soi_so', bai_kiem(70, '50 tấn'), 'lỗi nặng'), ('số lạ', 'chot', SACH.replace('50 tấn', '50 tấn, dài 987 mét'), 'không rõ nguồn'), ('chỗ cần xác nhận', 'chot', SACH.replace('tháng.', 'tháng. [CẦN XÁC NHẬN]'), 'cần xác nhận')):
        cu = g.tra.get(khoa)
        g.tra[khoa] = chu
        r = mo(t, a)
        c, l = toi(t, r['chuoi'], 1, 'cho_duyet')
        time.sleep(.5)
        ok(f'có {ten}: dừng đúng bước, không mở lượt sau', len(chuoi(t, r['chuoi'])[1]) == 1 and l[0]['tt'] == 'cho_duyet' and can in c['ly'], c)
        g.tra[khoa] = cu
    ko('người khác không dừng được chuỗi của mình', t.s2.post('dv/tc/chuoi/dung', id=r['id']), (403, 404)) if not t.s2.get('dv/tc/luot/mot', id=r['id'])[0] == 200 else None
    ok('bấm Dừng chuỗi', a.post('dv/tc/chuoi/dung', id=r['id'])[0] == 200 and chuoi(t, r['chuoi'])[0]['tt'] == 'dung')
    dat(t.ql, r['id'])
    time.sleep(.5)
    ok('dừng rồi thì duyệt xong cũng không mở bước sau', len(chuoi(t, r['chuoi'])[1]) == 1)
    r = mo(t, a)
    toi(t, r['chuoi'], 2, 'cho_duyet')
    i = chuoi(t, r['chuoi'])[1][-1]['id']
    ok('hủy lượt đang làm thì chuỗi dừng', a.post('dv/tc/luot/huy', id=i)[0] == 200 and chuoi(t, r['chuoi'])[0]['tt'] == 'dung')
    ko('lượt lẻ không có chuỗi để dừng', a.post('dv/tc/chuoi/dung', id=a.post('dv/tc/luot', **{**CU, 'skill': 'mkt-chien-luoc', 'chuoi': False}, dau_vao={})[1]['id']), (404,))


def _tra_lai(t, ok, g):
    r = mo(t, t.s1)
    i, n = toi(t, r['chuoi'], 2, 'cho_duyet')[1][-1]['id'], t.sql('SELECT COUNT(*) FROM dv_tc_chuoi')
    ok('trả lại ở cổng', t.ql.post('dv/tc/luot/duyet', id=i, dat=False, gop_y='Rút gọn lại')[0] == 200)
    c, l = doi(lambda: chuoi(t, r['chuoi']), lambda v: v[1][-1]['vong'] == 2 and v[1][-1]['tt'] == 'cho_duyet')
    ok('làm lại đúng bước đó, không sinh chuỗi hay lượt thứ hai', len(l) == 2 and l[1]['id'] == i and c['tt'] == 'chay' and t.sql('SELECT COUNT(*) FROM dv_tc_chuoi') == n, (c, len(l)))
    kq = []
    ds = [threading.Thread(target=lambda m: kq.append(dat(m, i)[0]), args=(m,)) for m in (t.ql, t.s2)]
    [x.start() for x in ds], [x.join() for x in ds]
    ok('hai người cùng bấm Đạt: chỉ một lượt ở bước sau', kq.count(200) == 1 and len(toi(t, r['chuoi'], 4, 'cho_duyet')[1]) == 4, kq)


def _thieu(t, ok, ko):
    a = t.s1
    r = mo(t, a, dau_vao={'chu_de': 'Cầu trục'})
    i = toi(t, r['chuoi'], 2, 'cho_duyet')[1][-1]['id']
    dat(t.ql, i)
    d = a.get('dv/tc/luot/mot', id=i)[1]['chuoi']
    ok('bước sau thiếu ô: lời duyệt vẫn giữ, nêu ô thiếu', 'Kênh đăng' in d['ly'] and d['tiep'] and [x['k'] for x in d['thieu']] == ['kenh'] and len(chuoi(t, r['chuoi'])[1]) == 2, d)
    ko('làm tiếp mà vẫn thiếu thì báo rõ', a.post('dv/tc/chuoi/tiep', id=i), (400,))
    x = a.post('dv/tc/chuoi/tiep', id=i, dau_vao={'kenh': 'Facebook'})
    ok('điền xong bấm Làm tiếp thì chạy tới cổng 2', x[0] == 200 and toi(t, r['chuoi'], 4, 'cho_duyet')[1][2]['id'] == x[1]['id'], x)
    ko('bấm Làm tiếp lần nữa không mở thêm', a.post('dv/tc/chuoi/tiep', id=i, dau_vao={}), (409,))


def _thu_lai(t, ok, g):
    a = t.s1
    g.loi = {'lam': (529, {'error': {'type': 'overloaded_error'}})}
    r = mo(t, a)
    d = cho_xong(a, r['id'])
    b = buoc(d, 'lam')
    ok('lỗi tạm thời: hẹn giờ, nói rõ giờ, không đổi nghĩa trạng thái', d['luot']['tt'] == 'hong' and 'tự thử lại lúc' in b['loi'] and b['thu_luc'], b)
    n = len(g.cua('lam'))
    g.loi = {}
    t.sql("UPDATE dv_tc_buoc SET thu_luc='2026-01-01T00:00:00' WHERE id=?", b['id'])
    c, l = toi(t, r['chuoi'], 2, 'cho_duyet')
    ok('tới giờ thì vòng nền tự chạy tiếp, tới cổng 1', len(l) == 2 and l[1]['tt'] == 'cho_duyet' and len(g.cua('lam')) == n + 2, (c, len(g.cua('lam')) - n))
    g.loi = {'lam': (529, {'error': {'type': 'overloaded_error'}})}
    i = mo(t, a)['id']
    for lan in (1, 2):
        cho_xong(a, i)
        t.sql("UPDATE dv_tc_buoc SET thu_luc='2026-01-01T00:00:00' WHERE luot_id=? AND k='lam'", i)
        doi(lambda: t.sql("SELECT thu,tt,thu_luc FROM dv_tc_buoc WHERE luot_id=? AND k='lam'", i)[0], lambda v: v[1] == 'hong' and (v[2] > '2026-01-02' if lan == 1 else v[2] == ''))
    b = buoc(a.get('dv/tc/luot/mot', id=i)[1], 'lam')
    ok('quá hai lần thì thôi, chờ người bấm', b['tt'] == 'hong' and not b['thu_luc'] and 'Đã tự thử lại 2 lần' in b['loi'], b)
    for ma, than in ((401, {'error': {}}), (429, {'error': {'code': 'credit_balance_exhausted', 'message': 'x'}})):
        g.loi = {'soi_so': (ma, than)}
        i = mo(t, a)['id']
        b = buoc(cho_xong(a, i), 'soi_so')
        n = len(g.nhan)
        ok(f'lỗi {ma} không tự hết: dừng ngay, không hẹn thử lại', b['tt'] == 'hong' and not b['thu_luc'] and 'tự thử lại' not in b['loi'], b)
    g.loi = {'soi_so': (401, {'error': {}}), 'soi_loi': (529, {'error': {'type': 'overloaded_error'}})}
    i = mo(t, a)['id']
    cho_xong(a, i)
    doi(lambda: t.sql("SELECT COUNT(*) FROM dv_tc_buoc WHERE luot_id=? AND tt='hong'", i)[0][0], lambda v: v == 2)
    n = len(g.nhan)
    t.sql("UPDATE dv_tc_buoc SET thu_luc='2026-01-01T00:00:00' WHERE luot_id=? AND k='soi_loi'", i)
    b = doi(lambda: t.sql("SELECT tt,thu_luc,loi FROM dv_tc_buoc WHERE luot_id=? AND k='soi_loi'", i)[0], lambda v: v[1] == '')
    ok('còn bước sai khóa thì bỏ hẹn của bước kia, bảo bấm chạy lại', b[0] == 'hong' and b[1] == '' and b[2].endswith('Bấm Chạy lại bước này') and 'tự thử lại' not in b[2], b)
    time.sleep(21)
    ok('qua một vòng nền vẫn không gọi thêm', len(g.nhan) == n, len(g.nhan) - n)
    g.loi = {}


def _treo(t, ok, g):
    g.giu = {'lam': threading.Event()}
    r = mo(t, t.s1)
    doi(lambda: t.sql("SELECT tt FROM dv_tc_buoc WHERE luot_id=? AND k='lam'", r['id'])[0][0], lambda v: v == 'dang')
    t.mo_lai(CRM_DU_AN=t.du_an, CLAUDE_GOC=g.goc, OPENAI_GOC=g.goc, GEMINI_GOC=g.goc)
    g.giu.pop('lam').set()
    t.sql("UPDATE dv_tc_buoc SET bat_dau='2026-01-01T00:00:00' WHERE luot_id=? AND tt='dang'", r['id'])
    luc = doi(lambda: t.sql("SELECT tt,thu_luc FROM dv_tc_buoc WHERE luot_id=? AND k='lam'", r['id'])[0], lambda v: v[0] == 'hong', 40)
    ok('máy chủ mở lại giữa bước: vòng nền tự dọn, hẹn thử lại, không ai mở màn', luc[0] == 'hong' and luc[1], luc)
    t.sql("UPDATE dv_tc_buoc SET thu_luc='2026-01-01T00:00:00' WHERE luot_id=? AND k='lam'", r['id'])
    c, l = doi(lambda: chuoi(t, r['chuoi']), lambda v: len(v[1]) == 2 and v[1][-1]['tt'] == 'cho_duyet', 40)
    ok('rồi tự chạy tiếp tới cổng 1', len(l) == 2 and l[1]['tt'] == 'cho_duyet', c)


def _le(t, ok):
    a = t.s1
    i = a.post('dv/tc/luot', **{**CU, 'skill': 'mkt-chien-luoc', 'chuoi': False, 'chuoi_id': 1, 'truoc_id': 1, 'chuoi_buoc': 1}, dau_vao={})[1]['id']
    d = cho_xong(a, i)
    time.sleep(.5)
    ok('lượt lẻ như cũ: sạch lỗi vẫn chờ người duyệt, không nhận cột chuỗi từ trình duyệt', d['luot']['tt'] == 'cho_duyet' and d['chuoi'] is None and t.sql('SELECT tt,chuoi_id,truoc_id FROM dv_tc_luot WHERE id=?', i) == [('cho_duyet', None, None)], d['luot'])


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
