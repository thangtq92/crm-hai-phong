"""Nhân sự AI nhận hạng mục Kế hoạch: giao một, giao nhiều, tự chọn người, chạy thật với AI giả, Leader chia việc, đồng đội giao tiếp cho nhau, nộp, trả lại, duyệt, dừng, thử lại, trần, chưa nối AI, quyền."""
import json
import time

from kiem.dich_vu import ng, sua_khai
from kiem.dv_tc import dung, goi
from kiem.dv_tc_gui import P, TK, URL, V
from kiem.tc_gia import KHOA, bai_kiem

MOI = ('mkt-tiep-nhan', 'mkt-soan-tin', 'so-cuu', 'canh-han-muc')  # bốn vai thêm ngày 02/01/2027


def _nang_cap(t, i):
    """Dữ liệu đời trước chưa có cột ai, chưa có bảng dv_ai: mở là tự nâng, hạng mục cũ còn nguyên."""
    from crm import core, dv_ai  # noqa: F401  khai bảng của dự án Dịch vụ
    t.sql('ALTER TABLE dv_hm DROP COLUMN ai')
    t.sql('DROP TABLE dv_ai')
    c = core.mo_db(t.db_path)
    t.ok('dữ liệu cũ tự có cột ai và bảng dv_ai, hạng mục cũ còn nguyên', not core._cot_thieu(c) and c.execute('SELECT 1 FROM dv_ai').fetchone() is None and c.execute("SELECT 1 FROM dv_hm WHERE id=? AND ai=''", (i,)).fetchone())
    c.close()


class Theo:
    """Câu trả lời theo vai đang hỏi. bai: {chữ trong lệnh: bản chốt}."""
    def __init__(self, g, bai):
        self.g, self.bai = g, bai

    def get(self, k):
        if k != 'chot':
            return None if k != 'lam' else 'BANNHAP'
        chu = self.g.cua('chot')[-1][2]
        return next((b for c, b in self.bai if c in chu), 'BANCHOT mặc định') + '\n=== ĐÃ SỬA GÌ ===\n- Không'


def kiem(t):
    g = dung(t)
    try:
        _doc(t.ok)
        _chay(t, t.ok, g)
        _soat(t, t.ok, g)
        _phien(t, t.ok, g)
    finally:
        g.tat()


def _doc(ok):
    from crm import dv_ai_doi as D
    md = 'Bài.\n\n**=== GIAO TIẾP ===**\n- mkt-bien-tap: Viết bài\n2. `mkt-kiem-duyet`: Soát\nke-la: x\n=== CẦN NGƯỜI LÀM ===\n- [ ] Đăng nhập website\n* Ký\n'
    b, gi, can = D.tach(md)
    ok('đọc lời giao tiếp: bỏ mã lạ, giữ thứ tự, tách việc cần người', b == 'Bài.' and gi == [('mkt-bien-tap', 'Viết bài'), ('mkt-kiem-duyet', 'Soát')] and can == ['Đăng nhập website'], (b, gi, can))
    ok('bài không có khối nào thì giữ nguyên', D.tach('A: b\n=== x ===') == ('A: b\n=== x ===', [], []))
    c = lambda ten, mo='', nhom='': D.chon(dict(ten=ten, nhom=nhom, mo_ta=mo))  # noqa: E731
    ok('tự chọn đúng người theo tên việc', (c('Lập danh sách câu khách hay hỏi'), c('Bật tường lửa và giới hạn đăng nhập sai'), c('Thợ landing: trang giới thiệu'), c('Họp website mỗi tháng', 'Ai làm: Phòng Marketing. x'), c('Việc lạ')) == ('mkt-website', 'bao-mat', 'media-lam-landing', 'mkt-truong', 'truong'))
    with open(D.__file__.replace('dv_ai_doi.py', 'web_ke_hoach.json'), encoding='utf-8') as f:
        ds = [c(v['ten'], f"Ai làm: {v['nguoi']}.") for d in json.load(f) for v in d['viec']]
    ok('36 việc website chia cho nhiều người, không dồn một chỗ', len(set(ds)) >= 8 and max(map(ds.count, ds)) <= 12, {v: ds.count(v) for v in ds})
    luc = time.time()
    D.tach('a' + '\n' * 60000 + 'b\n' + '*' * 60000 + 'x')
    ok('bài dài, nhiều dòng trống vẫn đọc ngay', time.time() - luc < 1, time.time() - luc)
    d = D.dan('mkt-truong', ['mkt-truong'], 5)
    ok('lời dặn Leader có danh sách đồng đội, không có chính mình; hết bước thì không cho giao nữa', 'mkt-bien-tap:' in d and '\nmkt-truong:' not in d and 'bước cuối' in D.dan('mkt-truong', [], 0) and '=== GIAO' not in D.dan('mkt-truong', [], 0).split('không viết')[0])


def _hm(t, **k):
    return t.ql.post('dv/hm', **dict(ten='Viết lại trang chủ', khach_duyet=False) | k)[1]['id']


def cho(t, i, dk, giay=25):
    het = time.time() + giay
    while not dk(h := t.ql.get('dv/hm/mot', id=i)[1]) and time.time() < het:
        time.sleep(.05)
    return h


def _chay(t, ok, g):
    ql, a = t.ql, t.s1
    mot = lambda i: ql.get('dv/hm/mot', id=i)[1]  # noqa: E731
    giao = lambda ids, ai, m=ql: m.post('dv/ai', ids=ids if isinstance(ids, list) else [ids], ai=ai)  # noqa: E731
    _nang_cap(t, _hm(t))
    ql.post('dv/tc/goi/nhap', goi=goi())
    from crm import dv_ai_doi as D
    d = ql.get('dv/ai')[1]
    ok('đủ nhân sự AI của bốn phòng để chọn, bốn Leader', {v['ma'] for v in d['doi']} == set(D.DOI) and set(MOI) <= set(D.DOI) and sum(v['truong'] for v in d['doi']) == 4)
    i = _hm(t)
    ok('người không có quyền giao thì chặn cả ba đường', a.get('dv/ai')[0] == giao(i, 'mkt-bien-tap', a)[0] == a.post('dv/ai/viec', id=i, viec='dung')[0] == 403 and t.la.post('dv/ai', ids=[i], ai='tu')[0] == 401)
    ok('mã lạ, danh sách sai thì 400', [giao(i, v)[0] for v in ('la', None, ['tu'], 5)] == [400] * 4 and [ql.post('dv/ai', ids=v, ai='tu')[0] for v in ([], None, 'x', list(range(1, 102)))] == [400] * 4 and giao(10**6, 'tu')[0] == 404)

    # Chưa nối AI: nhận vào hàng, nói rõ vì sao
    r = giao(i, 'mkt-truong')
    h = mot(i)
    ok('chưa nối AI: xếp hàng và nói vì sao, không gọi gì', r[0] == 200 and r[1]['so'] == 1 and 'Chưa nối AI' in r[1]['tinh_trang']['ly_do'] and h['ai'] == 'mkt-truong' and '(AI)' in h['lam_ngoai'] and not h['chua'] and h['ai_viec'][0]['tt'] == 'hang' and not g.nhan, (r, h))
    ok('đang do AI làm thì không có nút gửi duyệt tay', not {'gui', 'vuong', 'giao'} & set(h['nut']) and ql.post('dv/hm/buoc', id=i, viec='gui', nd='xong')[0] == 403, h['nut'])
    x = ql.get('dv/hm', lam='ai')[1]
    ok('lọc được việc AI, gom theo người có tên', [v['id'] for v in x['ds']] == [i] and x['ds'][0]['ai_tt'] == 'hang' and i not in [v['id'] for v in ql.get('dv/hm', lam='ngoai')[1]['ds']] and 'amkt-truong' in [v['id'] for v in ql.get('dv/hm', gom='nguoi')[1]['gom']], x)
    hg = ql.get('dv/theo-nguoi')[1]['nguoi']
    ok('màn Theo người có hàng của từng nhân sự AI, Roadmap gom riêng', any(r['id'] == 'amkt-truong' and '(AI)' in r['ten'] for r in hg) and ql.get('dv/roadmap', theo='nguoi')[0] == 200 and 'a' in str(ql.get('dv/roadmap', theo='nguoi')[1]), hg)
    ok('giao lại đúng người đang làm thì bỏ qua kèm lý do', giao(i, 'mkt-truong')[1]['bo_qua'][0]['ly'] == 'đang được AI làm')

    # Nối AI rồi: Leader chia, biên tập làm, kiểm duyệt soát
    g.tra = Theo(g, [('Bạn là: Leader Marketing', 'KEHOACH chung\n=== GIAO TIẾP ===\nmkt-bien-tap: Viết bài trang chủ\nmkt-kiem-duyet: Soát bài\nmkt-truong: tự giao cho mình'),
                     ('Bạn là: Biên tập nội dung', 'BAIVIET trang chủ\n=== GIAO TIẾP ===\nmkt-truong: làm lại từ đầu\n=== CẦN NGƯỜI LÀM ===\n- Đăng bài lên trang chủ'),
                     ('Bạn là: Kiểm duyệt', 'DASOAT trang chủ')])
    ok('nối Claude', ql.post('dv/tc/cong', ma='claude', khoa=KHOA['claude'], mat_khau=t.mk)[0] == 200)
    giao(_hm(t, ten='Việc mồi, giao để gọi hàng chạy'), 'mkt-do-luong')
    h = cho(t, i, lambda h: h['tt'] == 1)
    b = h['ai_viec']
    ok('Leader chia, từng người làm nối bước, xong thì chờ duyệt', h['tt'] == 1 and [v['ai'] for v in b] == ['mkt-truong', 'mkt-bien-tap', 'mkt-kiem-duyet'] and {v['tt'] for v in b} == {'xong'} and b[1]['tu_ai'] == 'mkt-truong' and b[1]['nd'] == 'Viết bài trang chủ', b)
    ok('không giao vòng tròn: giao lại Leader thì bỏ', len(b) == 3)
    nd = [c[2] for c in g.cua('lam') if 'Bạn là: Kiểm duyệt' in c[2]][0]
    ok('bước sau đọc được bài của bước trước, không kèm khối CRM đọc', 'KEHOACH chung' in nd and 'BAIVIET trang chủ' in nd and 'làm lại từ đầu' not in nd)
    ok('bài hiện ở hạng mục, sạch khối CRM đọc', b[1]['md'] == 'BAIVIET trang chủ' and b[1]['can'] == ['Đăng bài lên trang chủ'] and h['ket_qua'][0]['nd'] == 'DASOAT trang chủ', (b, h['ket_qua']))
    lu = b[2]['luot_id']
    ok('Trợ lý không đòi duyệt riêng từng bước, cũng không duyệt tắt ở đó', ql.get('dv/tc/luot/mot', id=lu)[1]['luot']['tt'] == 'nop' and ql.post('dv/tc/luot/duyet', id=lu, dat=True)[0] == 409 and ql.post('dv/tc/luot/dua', id=lu, noi='lich')[0] == 409 and ql.post('dv/tc/luot/huy', id=lu)[0] == 409)

    # Trả lại, duyệt
    ql.post('dv/hm/buoc', id=i, viec='tra', nd='Câu đầu dài quá')
    h = cho(t, i, lambda h: h['tt'] == 1)
    ok('trả lại: người viết sửa theo góp ý rồi nộp lại', h['tt'] == 1 and h['lan'] == 2 and h['ai_viec'][3]['ai'] == 'mkt-bien-tap' and h['ai_viec'][3]['gop'] == 'Câu đầu dài quá' and not h['ai_viec'][3]['khach'] and any('Câu đầu dài quá' in c[2] for c in g.cua('lam')), h['ai_viec'])
    ql.post('dv/hm/buoc', id=i, viec='duyet')
    h = mot(i)
    con = t.sql("SELECT id,ten,lam_id FROM dv_hm WHERE truoc_id=? AND nhom='Cần người làm'", i)
    ok('duyệt xong: bài thành Đạt, việc cần người thành hạng mục riêng có tên người', h['tt'] == 3 and len(con) == 1 and con[0][2] and [m['ten'] for m in mot(con[0][0])['ds_muc']] == ['Đăng bài lên trang chủ'] and ql.get('dv/tc/luot/mot', id=h['ai_viec'][-1]['luot_id'])[1]['luot']['tt'] == 'dat', (h['tt'], con))

    # Bốn vai mới: nhận ở Kế hoạch, làm bằng AI giả, nộp đúng bài của mình
    cu, g.tra = g.tra, Theo(g, [(f"Bạn là: {D.DOI[m]['ten']}", f'BAI CUA {m}') for m in MOI])
    bon = {m: _hm(t, ten=f'Việc thử {m}') for m in MOI}
    ok('bốn vai mới đều nhận được việc', all(giao(j, m)[1]['so'] == 1 for m, j in bon.items()))
    nop = {m: cho(t, j, lambda h: h['tt'] == 1) for m, j in bon.items()}
    ok('bốn vai mới làm xong, nộp đúng bài của mình, chờ người duyệt', all(h['tt'] == 1 and [(b['ai'], b['tt'], b['md']) for b in h['ai_viec']] == [(m, 'xong', f'BAI CUA {m}')] for m, h in nop.items()), nop)
    g.tra = cu
    gui = lambda ma: ql.post('dv/tc/luot', skill=ma, de='Việc thử', dau_vao={}, so_luong=2, cong_lam='chep', cong_kiem='chep')  # noqa: E731
    r = [gui(m) for m in MOI]
    ok('gửi ở Trợ lý khi gói chưa có vai đó: nói rõ ai thiếu và phải làm gì', all(v[0] == 404 and D.DOI[m]['nguoi'] in v[1]['loi'] and 'Nhập gói' in v[1]['loi'] for m, v in zip(MOI, r)) and gui('khong-co')[1]['loi'] == 'Không có skill này', r)
    ql.post('dv/tc/goi/nhap', goi=goi([dict(ma=m, ten=D.DOI[m]['ten'], tang='lam', huong_dan='Viết ngắn') for m in MOI], []))
    r = [gui(m) for m in MOI]
    ok('nhập gói có bốn vai rồi thì Trợ lý nhận cả bốn', [v[0] for v in r] == [200] * 4, r)

    # Giao nhiều, tự chọn, giữ đúng lúc
    ba = [_hm(t, ten=v) for v in ('Nén ảnh và xuất đúng cỡ', 'Lập danh sách câu khách hay hỏi', 'Họp tổng kết')]
    kh = _hm(t, ten='Của người khác', lam_id=t.id1)
    r = ql.post('dv/hm/loat', ids=[*ba, kh, i], dat={'ai': 'tu', 'han': ng(5), 'uu': 1})[1]
    ok('giao hàng loạt kèm hạn: mỗi việc một người hợp, việc đã xong bỏ qua', r['ai']['so'] == 4 and len(r['ai']['bo_qua']) == 1 and mot(ba[0])['han'] == ng(5) and mot(ba[0])['ai_viec'][0]['ai'] == 'lap-trinh-may' and mot(kh)['lam_id'] is None and mot(kh)['ai'], r)
    ok('vừa chọn người thật vừa chọn AI thì hỏi lại', ql.post('dv/hm/loat', ids=ba, dat={'ai': 'tu', 'lam_id': t.id1})[0] == 400)
    ok('bốn việc đều nộp', all(cho(t, v, lambda h: h['tt'] == 1)['tt'] == 1 for v in [*ba, kh]))
    ok('không bao giờ quá ba lượt cùng lúc', t.sql("SELECT COUNT(*) FROM dv_ai WHERE tt='dang'")[0][0] <= 3)

    # Đổi người, dừng, sửa việc khác
    import threading
    g.giu = {'lam': threading.Event()}
    j = _hm(t, ten='Việc đổi người')
    giao(j, 'mkt-bien-tap')
    h = mot(j)
    ql.post('dv/hm', id=j, ten='Việc đổi người, tên mới', khach_duyet=False, lam_id='', lam_ngoai=h['lam_ngoai'])
    ok('sửa tên không làm AI dừng', mot(j)['ai'] == 'mkt-bien-tap' and mot(j)['ai_viec'][0]['tt'] == 'dang')
    ql.post('dv/hm/loat', ids=[j], dat={'lam_id': t.id1})
    lu = h['ai_viec'][0]['luot_id']
    ok('giao lại cho người thật: AI dừng, lượt hủy', mot(j)['ai'] == '' and mot(j)['lam_id'] == t.id1 and mot(j)['ai_viec'][0]['tt'] == 'huy' and t.sql('SELECT tt FROM dv_tc_luot WHERE id=?', lu)[0][0] == 'huy')
    k = _hm(t, ten='Việc dừng giữa chừng')
    giao(k, 'mkt-bien-tap')
    ok('bấm Dừng: về chưa giao', ql.post('dv/ai/viec', id=k, viec='dung')[0] == 200 and mot(k)['chua'] and mot(k)['ai_viec'][0]['tt'] == 'huy' and ql.post('dv/ai/viec', id=k, viec='dung')[0] == 409)
    m = _hm(t, ten='Việc bị bỏ')
    giao(m, 'mkt-bien-tap')
    ql.post('dv/hm/bo', id=m)
    ok('bỏ hạng mục thì AI thôi làm', t.sql('SELECT tt FROM dv_ai WHERE hm_id=?', m)[0][0] == 'huy')
    g.giu['lam'].set()
    time.sleep(.5)
    ok('bài về trễ của việc đã dừng không đổi gì', mot(j)['tt'] == 0 and mot(k)['tt'] == 0 and mot(k)['ai'] == '')
    g.giu = {}

    # Chờ việc trước, lặp kỳ
    tr = _hm(t, ten='Việc đứng trước')
    s = _hm(t, ten='Việc đứng sau', truoc_id=tr, han=ng(3))
    giao(s, 'mkt-bien-tap')
    ok('việc trước chưa xong thì AI chờ', mot(s)['ai_viec'][0]['tt'] == 'hang')
    ql.post('dv/hm/lap', id=s, cach='tuan', so=1)
    ok('lặp kỳ: kỳ sau chưa giao, không mang tên AI mà không ai làm', t.sql('SELECT lam_ngoai,ai FROM dv_hm WHERE goc_id=?', s)[0] == ('', ''))
    ql.post('dv/ai/viec', id=s, viec='dung')

    # Hỏng, thử lại, báo vướng
    g.loi = {'lam': (500, {'error': {'message': 'x'}})}
    e = _hm(t, ten='Việc gặp lỗi')
    giao(e, 'mkt-bien-tap')
    h = cho(t, e, lambda h: h['ai_viec'][0]['tt'] == 'cho_lai')
    ok('lỗi lần đầu thì tự hẹn thử lại, chưa báo vướng', h['ai_viec'][0]['tt'] == 'cho_lai' and not h['vuong'], h['ai_viec'])
    t.sql('UPDATE dv_ai SET thu=2 WHERE hm_id=?', e)
    t.sql("UPDATE dv_ai SET sau='' WHERE hm_id=?", e)
    giao(_hm(t, ten='Việc mồi hai'), 'mkt-do-luong')
    _nhip(t)
    h = cho(t, e, lambda h: h['vuong'])
    ok('hỏng mãi thì báo vướng kèm lý do', h['ai_viec'][0]['tt'] == 'hong' and 'bị dừng' in h['vuong'] and ql.get('dv/hm', tt='vuong')[1]['tong'] >= 1, h['vuong'])
    g.loi = {}
    ok('bấm Chạy lại: làm tiếp tới khi nộp', ql.post('dv/ai/viec', id=e, viec='lai')[0] == 200 and cho(t, e, lambda h: h['tt'] == 1)['tt'] == 1 and not mot(e)['vuong'])
    _nhip(t)

    # Trần
    het = time.time() + 20
    while t.sql("SELECT 1 FROM dv_ai WHERE tt IN('dang','hang')") and time.time() < het:
        time.sleep(.1)
    ql.post('dv/tc/cong/tran', tran_lan=1, tran_usd=5, nguong=85)
    n = len(g.nhan)
    z = _hm(t, ten='Việc quá trần')
    r = giao(z, 'mkt-bien-tap')[1]
    ok('hết trần ngày: xếp hàng, nói rõ, không gọi AI', 'trần' in r['tinh_trang']['ly_do'] and mot(z)['ai_viec'][0]['tt'] == 'hang' and len(g.nhan) == n, r)
    ql.post('dv/ai/viec', id=z, viec='dung')
    ql.post('dv/tc/cong/tran', tran_lan=500, tran_usd=50, nguong=85)


def _soat(t, ok, g):
    """Các chỗ người kiểm độc lập tìm ra: khách bấm ở cổng, hoãn giữa chừng, trả lại mất việc cần người, chạy lại quá trần, kỹ năng quá dài, thiếu tiền."""
    from crm import core, dv_ai, dv_ai_duyet, dv_cong as C, dv_cong_bam as B  # noqa: F401
    ql, mot = t.ql, lambda i: t.ql.get('dv/hm/mot', id=i)[1]
    nop = lambda h: h['tt'] == 1  # noqa: E731
    giao = lambda i: ql.post('dv/ai', ids=[i], ai='mkt-bien-tap')  # noqa: E731
    con = lambda i: t.sql("SELECT m.ten FROM dv_muc m JOIN dv_hm h ON h.id=m.hm_id WHERE h.truoc_id=?", i)  # noqa: E731
    bai = [('Bạn là: Biên tập nội dung', 'BAI\n=== CẦN NGƯỜI LÀM ===\n- Đăng bài lên trang chủ')]
    g.tra = Theo(g, bai)

    def khach(i, viec, **b):
        t.sql('UPDATE dv_hm SET chia=1 WHERE id=?', i)
        db, k = core.mo_db(t.db_path), dict(id=1, ten='Khách thử', vai='quyet', duyet=True, lam=True)
        try:
            B.buoc(db, k, dict(id=i, viec=viec, ban=C.ban(C.lay(db, k, i)), **b))
            db.commit()
        finally:
            db.close()
    i = _hm(t, ten='Khách duyệt ở cổng', khach_duyet=True)
    giao(i)
    cho(t, i, nop)
    ql.post('dv/hm/buoc', id=i, viec='duyet')
    khach(i, 'khach_duyet')
    ok('khách duyệt ở cổng: lượt thành Đạt, mở phần người làm nốt', mot(i)['tt'] == 3 and con(i) == [('Đăng bài lên trang chủ',)] and t.sql('SELECT l.tt FROM dv_ai v JOIN dv_tc_luot l ON l.id=v.luot_id WHERE v.hm_id=?', i)[0][0] == 'dat')
    i = _hm(t, ten='Khách trả ở cổng', khach_duyet=True)
    giao(i)
    cho(t, i, nop)
    ql.post('dv/hm/buoc', id=i, viec='duyet')
    khach(i, 'khach_tra', nd='Sửa số liệu đoạn hai')
    h = mot(i)
    b = h['ai_viec'][-1]
    ok('khách yêu cầu sửa ở cổng: AI nhận sửa tiếp, tính cho người đã giao', b['dot'] == 2 and (h['tra'], h['tra_kh']) == ('Sửa số liệu đoạn hai', 1) and t.sql('SELECT boi FROM dv_ai WHERE id=?', b['id'])[0][0], b)
    ql.post('dv/ai/viec', id=i, viec='dung')

    import threading
    g.giu = {'lam': threading.Event()}
    i = _hm(t, ten='Hoãn giữa chừng')
    giao(i)
    lu = mot(i)['ai_viec'][0]['luot_id']
    ql.post('dv/hm/hoan', id=i, nd='Chờ khách chốt giá', han=ng(20))
    g.giu['lam'].set()
    time.sleep(.5)
    g.giu = {}
    h = mot(i)
    ok('hoãn khi AI đang làm: dừng lượt, giữ lý do, không nộp', h['tt'] == 0 and h['hoan'] and h['ai_viec'][0]['tt'] == 'hang' and t.sql('SELECT tt FROM dv_tc_luot WHERE id=?', lu)[0][0] == 'huy', (h['tt'], h['hoan'], h['ai_viec']))
    ql.post('dv/hm/hoan', id=i, tiep=True)
    _nhip(t)
    ok('bỏ hoãn: AI tự làm tiếp', cho(t, i, nop)['tt'] == 1)

    g.tra = Theo(g, [('nguoi="Người duyệt góp ý"', 'BAI đã sửa'), *bai])
    ql.post('dv/hm/buoc', id=i, viec='tra', nd='Câu đầu dài quá')
    cho(t, i, nop)
    ok('lần sửa thấy lại việc cần người đã nêu', 'Đăng bài lên trang chủ' in g.cua('lam')[-1][2])
    ql.post('dv/hm/buoc', id=i, viec='duyet')
    ok('bản sửa không nhắc lại thì việc cần người không mất', con(i) == [('Đăng bài lên trang chủ',)], con(i))
    g.tra = Theo(g, bai)

    i = _hm(t, ten='Việc hỏng rồi')
    g.loi = {'lam': (500, {'error': {'message': 'x'}})}
    giao(i)
    b = cho(t, i, lambda h: h['ai_viec'][0]['tt'] == 'cho_lai')['ai_viec'][0]
    g.loi = {}
    ok('lượt của đội AI không duyệt, chạy lại, dán tay riêng ở Trợ lý', [ql.post(p, id=b['luot_id'], **k)[0] for p, k in (('dv/tc/luot/chay-lai', {}), ('dv/tc/luot/duyet', {'dat': True}), ('dv/tc/dan', {'buoc': 'lam', 'chu': 'x' * 50}), ('dv/tc/luot/gui', {}))] == [409] * 4 and not ql.get('dv/tc/luot/mot', id=b['luot_id'])[1]['quyen']['chay_lai'])
    nay = ql.get('dv/ai')[1]['tinh_trang']['hom_nay']
    ql.post('dv/tc/cong/tran', tran_lan=nay, tran_usd=50, nguong=85)
    r = ql.post('dv/ai/viec', id=i, viec='lai')
    ok('chạy lại không vượt trần ngày, nói rõ vì sao', r[0] == 409 and 'trần' in r[1]['loi'] and mot(i)['ai_viec'][0]['tt'] == 'cho_lai', r)
    ql.post('dv/tc/cong/tran', tran_lan=500, tran_usd=50, nguong=85)
    ql.post('dv/ai/viec', id=i, viec='lai')
    ok('chạy lại tính vào số lượt hôm nay', cho(t, i, nop)['tt'] == 1 and ql.get('dv/ai')[1]['tinh_trang']['hom_nay'] == nay + 1)

    ql.post('dv/tc/cong/tran', tran_lan=500, tran_usd=1, nguong=85)
    i = _hm(t, ten='Việc thiếu tiền')
    r = giao(i)[1]['tinh_trang']
    ok('không đủ trần tiền: xếp hàng kèm lý do', mot(i)['ai_viec'][0]['tt'] == 'hang' and 'USD' in r['ly_do'] and not r['san'], r)
    ql.post('dv/tc/cong/tran', tran_lan=500, tran_usd=50, nguong=85)
    _nhip(t)
    ok('nâng trần thì tự chạy', cho(t, i, nop)['tt'] == 1)
    ok('mã hạng mục lạ kiểu thì 400', ql.post('dv/ai', ids=[[1]], ai='tu')[0] == 400)


def _nhip(t):
    """Chạy một nhịp như luồng nền, trong máy chủ: bấm Chạy lại ở một việc đang hỏng cũng gọi đúng hàm này."""
    i = _hm(t, ten='Việc gọi nhịp')
    t.sql("UPDATE dv_hm SET ai='mkt-do-luong',lam_ngoai='AI' WHERE id=?", i)
    t.sql("INSERT INTO dv_ai(hm_id,ai,tt,created) VALUES(?,'mkt-do-luong','hong','2027-01-01T00:00:00')", i)
    r = t.ql.post('dv/ai/viec', id=i, viec='lai')
    assert r[0] == 200, r


def _phien(t, ok, g):
    """Không có khóa API, chỉ nối phiên Claude: mỗi bước mở một phiên, phiên chết thì mở lại."""
    ql, la = t.ql, t.la
    for v in t.sql("SELECT hm_id FROM dv_ai WHERE tt IN('hang','dang','cho_lai','hong')"):
        ql.post('dv/ai/viec', id=v[0], viec='dung')
    ql.post('dv/tc/cong', ma='claude', khoa='', mat_khau=t.mk)
    k = ql.post(V, viec='tao', mat_khau=t.mk)[1]['khoa']
    ql.post(V, viec='noi', dia_chi=URL, khoa=TK, mat_khau=t.mk)
    ok('nối phiên Claude là chạy được', ql.get('dv/ai')[1]['tinh_trang']['san'], ql.get('dv/ai')[1]['tinh_trang'])
    i = _hm(t, ten='Việc qua phiên')
    ql.post('dv/ai', ids=[i], ai='mkt-bien-tap')
    lu = ql.get('dv/hm/mot', id=i)[1]['ai_viec'][0]['luot_id']
    het = time.time() + 10
    while not g.mo and time.time() < het:
        time.sleep(.05)
    ok('mở đúng một phiên, chỉ gửi mã lượt', [m[2] for m in g.mo] == [{'text': f'Lượt {lu}'}], g.mo)
    time.sleep(.3)
    t.sql("UPDATE dv_tc_vong SET mo=json_set(mo,'$.luc','2026-01-01T00:00:00','$.nhan','') WHERE luot_id=?", lu)
    t.sql("UPDATE dv_ai SET sau='' WHERE hm_id=?", i)
    _nhip(t)
    het = time.time() + 10
    while len(g.mo) < 3 and time.time() < het:
        time.sleep(.05)
    ok('phiên chết thì tự mở phiên mới cho đúng lượt', [m[2]['text'] for m in g.mo].count(f'Lượt {lu}') == 2, g.mo)
    dau = {'Authorization': 'Bearer ' + k}
    for chu in ('NHAP', bai_kiem(), 'XONG\n=== ĐÃ SỬA GÌ ===\n- Không'):
        x = la.goi('GET', P + f'?luot={lu}', {}, dau=dau)[1]['ds'][0]
        la.goi('POST', P, dict(id=lu, buoc=x['buoc'], dau=x['dau'], ket_qua=chu), dau=dau)
    ok('phiên nộp đủ bước thì hạng mục chờ duyệt', ql.get('dv/hm/mot', id=i)[1]['tt'] == 1)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
kiem.moi_truong = {'CRM_AI_KE_HOACH': '1'}  # mặc định tắt (dv_ai_tat.py), bài này thử lúc chủ dự án đã cho mở, với AI giả
