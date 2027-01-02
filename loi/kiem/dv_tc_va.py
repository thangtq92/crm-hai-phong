"""Trợ lý chuyên môn, các chỗ dễ lẫn việc của người này sang người khác: lệnh bị từ chối chạy song song với lệnh tốt, bản do người dán tay, duyệt thiếu dấu, trả lại ở cổng cuối của chuỗi Media và Quảng cáo, trần lượt khi đi bằng phiên Claude, hạng mục đội AI đang cầm."""
import os
import re
import threading

from kiem.dich_vu import sua_khai
from kiem.dv_ai import _hm
from kiem.dv_tc import dat, dung, goi, gui
from kiem.dv_tc_chuoi import CU, SACH, chuoi, doi, mo, san, sk, toi
from kiem.dv_tc_gui import TK, URL, V
from kiem.tc_gia import KHOA

CAP = 30


def kiem(t):
    g = san(t, *(sk(m) for m in ('media-dung-phim', 'media-kiem-hinh', 'qc-mau', 'qc-soat')))
    try:
        _nguoi_dan(t, t.ok)
        _thieu_dau(t, t.ok)
        _tra_ve(t, t.ok, g)
        _man_hoi(t, t.ok, g)
        _nhac(t, t.ok, g)
        _song_song(t, t.ok, g)
    finally:
        g.tat()
    g = dung(t)
    try:
        _tran_phien(t, t.ok, g)
    finally:
        g.tat()


def _song(*ham):
    ds = [threading.Thread(target=h) for h in ham]
    [x.start() for x in ds], [x.join() for x in ds]


# ---------- Lệnh hỏng và lệnh tốt cùng lúc ----------
class _Nhan(list):
    """Nhớ gói mà luồng này vừa nhận, để câu trả lời mang đúng mã của đề bài."""
    luong = threading.local()

    def append(self, x):
        self.luong.goi = x[2]
        super().append(x)


class _Tra(dict):
    def get(self, k, *_):
        return f"TRALOI {(re.search(r'DE(?:HONG|TOT)[a-z]+[0-9]+x', _Nhan.luong.goi) or [''])[0]}" if k == 'lam' else SACH if k == 'chot' else None


def _song_song(t, ok, g):
    """Lệnh bị hoàn lại không được để lại luồng nào gọi AI, không được ghi bài hay tiền vào lượt của người khác."""
    i = _hm(t, ten='Việc đội AI cầm lúc chạy song song')
    t.sql("UPDATE dv_hm SET ai='mkt-bien-tap',lam_ngoai='Người thử (AI)' WHERE id=?", i)
    t.ql.post('dv/tc/cong/tran', tran_lan=900, tran_usd=900, nguong=85)
    doi(lambda: t.sql("SELECT COUNT(*) FROM dv_tc_luot WHERE tt='dang'")[0][0], lambda n: n == 0)  # việc của các ca trước phải xong hẳn mới đếm
    g.nhan, g.tra = _Nhan(), _Tra()
    _mot_dot(t, ok, g, 'chan', 409, 'bị từ chối vì hạng mục đội AI cầm', hm_id=i)
    t.sql("CREATE TRIGGER thu_hong BEFORE INSERT ON nhat_ky WHEN new.viec='Mở chuỗi việc cho trợ lý' AND new.chi_tiet LIKE '%DEHONG%' BEGIN SELECT RAISE(ABORT,'thử hỏng'); END")
    _mot_dot(t, ok, g, 'hoan', 500, 'hỏng sau khi đã mở luồng')  # mọi đường mở lượt: có lỗi gì sau lúc mở thì cũng phải sạch
    t.sql('DROP TRIGGER thu_hong')
    so = os.path.join(t.tmp.name, 'loi.log')
    with open(so, encoding='utf-8') as f:
        chu = f.read()
    ok('sổ lỗi chỉ có đúng các lần cố ý làm hỏng', chu.count('Traceback') == chu.count('IntegrityError: thử hỏng') == CAP, (chu.count('Traceback'), chu[-500:]))
    if chu.count('Traceback') == CAP:  # còn lỗi nào khác thì để nguyên cho bài kiểm báo
        os.truncate(so, 0)


def _mot_dot(t, ok, g, ten, ma, cau, **k):
    g.nhan.clear()
    so, kq = t.sql('SELECT COUNT(*) FROM dv_tc_goi')[0][0], []
    for n in range(CAP):
        _song(lambda: kq.append(t.ql.post('dv/tc/luot', **{**CU, 'dau_vao': {'chu_de': 'x', 'kenh': 'F'}, 'de': f'DEHONG{ten}{n}x', **k})[0]),
              lambda: kq.append(t.s1.post('dv/tc/luot', skill='mkt-chien-luoc', so_luong=2, cong_lam='claude', cong_kiem='gpt', dau_vao={}, de=f'DETOT{ten}{n}x')[0]))
    bai = doi(lambda: t.sql("SELECT l.de,b.md,l.tt FROM dv_tc_luot l JOIN dv_tc_buoc b ON b.luot_id=l.id AND b.k='lam' WHERE l.de LIKE ? ORDER BY l.id", f'DE%{ten}%'), lambda v: all(x[2] == 'cho_duyet' for x in v))
    ok(f'{CAP} cặp song song, {cau}: lệnh kia vẫn xong đủ', (kq.count(ma), kq.count(200), len(bai)) == (CAP, CAP, CAP) and all(x[2] == 'cho_duyet' for x in bai), (kq, [x for x in bai if x[2] != 'cho_duyet'][:3]))
    hong, them = sum('DEHONG' in x[2] for x in g.nhan), t.sql('SELECT COUNT(*) FROM dv_tc_goi')[0][0] - so
    ok(f'{ten}: không gọi AI cho lệnh hỏng', hong == 0, hong)
    ok(f'{ten}: số cuộc gọi AI bằng số dòng sổ tiền, mỗi lượt ba bước', len(g.nhan) == them == CAP * 3, (len(g.nhan), them))
    lac = [x[:2] for x in bai if x[1] != f'TRALOI {x[0]}']
    ok(f'{ten}: lượt nào nhận đúng bài của lượt đó', not lac, (len(lac), lac[:2]))


# ---------- Bản do người dán ----------
def _nguoi_dan(t, ok):
    a = t.s1
    r = mo(t, a, cong_lam='chep', cong_kiem='gpt')
    i = r['id']
    a.post('dv/tc/dan', id=i, buoc='lam', chu='Bản nháp sạch')
    doi(lambda: t.sql("SELECT COUNT(*) FROM dv_tc_buoc WHERE luot_id=? AND tt='xong'", i)[0][0], lambda n: n == 3)
    x = a.post('dv/tc/dan', id=i, buoc='chot', chu='Bản chốt khác hẳn, chưa ai kiểm')
    c, l = chuoi(t, r['chuoi'])
    ok('bản chốt dán tay, AI chấm đạt: vẫn dừng chờ người', x[0] == 200 and len(l) == 1 and l[0]['tt'] == 'cho_duyet' and 'bài do người dán' in c['ly'], (x, c, [v['tt'] for v in l]))
    a.post('dv/tc/luot/chay-lai', id=i, buoc='soi_so', cong_lam='claude')
    c, l = doi(lambda: chuoi(t, r['chuoi']), lambda v: v[1][0]['tt'] in ('cho_duyet', 'qua'))
    ok('chỉ bản nháp do người dán, chốt bằng AI: cũng dừng', len(l) == 1 and l[0]['tt'] == 'cho_duyet' and 'bài do người dán' in c['ly'], (c, [v['tt'] for v in l]))


# ---------- Duyệt phải kèm dấu ----------
def _thieu_dau(t, ok):
    r = mo(t, t.s1)
    i = toi(t, r['chuoi'], 2, 'cho_duyet')[1][-1]['id']
    x = [t.ql.post('dv/tc/luot/duyet', id=i, dat=True, **k) for k in ({}, {'vong': 1}, {'dau': None}, {'dau': ''}, {'dau': 'x' * 16})]
    ok('bấm Đạt thiếu dấu thì 400, dấu sai thì 409, chưa duyệt gì', [v[0] for v in x] == [400, 400, 409, 409, 409] and chuoi(t, r['chuoi'])[1][-1]['tt'] == 'cho_duyet', x)
    ok('đủ dấu thì duyệt được', dat(t.ql, i)[0] == 200)
    t.ql.post('dv/tc/chuoi/dung', id=i)


# ---------- Trả lại ở cổng cuối, chuỗi không có bài ----------
def _tra_ve(t, ok, g):
    for dau, ten in (('media-dung-phim', 'Dựng phim'), ('qc-mau', 'Mẫu, câu chữ')):
        r = mo(t, t.s1, skill=dau, dau_vao={})
        l, n = toi(t, r['chuoi'], 2, 'cho_duyet')[1], len(g.cua('lam'))
        x = t.ql.get('dv/tc/luot/mot', id=l[1]['id'])[1]['chuoi']
        ok(f'{dau}: màn nói sẽ làm lại từ bước nào, không hứa bài nháp', x['tra'] == ten and not x['bai'], x)
        t.ql.post('dv/tc/luot/duyet', id=l[1]['id'], dat=False, gop_y='GOPYLAI rút ngắn đoạn đầu')
        v = doi(lambda: chuoi(t, r['chuoi'])[1], lambda v: v[1]['vong'] == 2 and v[1]['tt'] == 'cho_duyet')
        moi = [m[2] for m in g.cua('lam')[n:]]
        ok(f'{dau}: trả lại thì làm lại từ bước làm ra bản này rồi tự soát lại', [(y['vong'], y['tt']) for y in v] == [(2, 'qua'), (2, 'cho_duyet')] and len(moi) == 2 and 'GOPYLAI' in moi[0] and 'việc của vai ' + dau in moi[0], ([(y['vong'], y['tt']) for y in v], len(moi)))
        t.ql.post('dv/tc/luot/duyet', id=l[1]['id'], dat=False, gop_y='Soi lại thôi', ve='buoc')
        v = doi(lambda: chuoi(t, r['chuoi'])[1], lambda v: v[1]['vong'] == 3 and v[1]['tt'] == 'cho_duyet')
        ok(f'{dau}: chọn Chỉ soát lại thì bản cũ giữ nguyên', [y['vong'] for y in v] == [2, 3], [y['vong'] for y in v])
        so = t.sql('SELECT COUNT(*) FROM dv_bai')[0][0]
        ok(f'{dau}: duyệt xong thì chuỗi xong, không sinh bài ở Lịch nội dung', dat(t.ql, l[1]['id'])[0] == 200 and chuoi(t, r['chuoi'])[0]['tt'] == 'xong' and t.sql('SELECT COUNT(*) FROM dv_bai')[0][0] == so)


def _man_hoi(t, ok, g):
    """Màn mở ở lượt soát: `chay` bảo màn hỏi tiếp khi chuỗi còn tự chạy ở bước khác, và thôi hỏi khi chuỗi đứng chờ người."""
    r = mo(t, t.s1, skill='qc-mau', dau_vao={})
    bai, soat = [x['id'] for x in toi(t, r['chuoi'], 2, 'cho_duyet')[1]]
    xem = lambda i=soat: t.ql.get('dv/tc/luot/mot', id=i)[1]  # noqa: E731
    ok('đang chờ người duyệt thì màn không hỏi mãi', xem()['chuoi']['chay'] is False)
    g.giu = {'lam': threading.Event()}
    t.ql.post('dv/tc/luot/duyet', id=soat, dat=False, gop_y='Làm lại đoạn đầu')
    x = xem()
    ok('trả lại xong: lượt soát đứng chờ nhưng màn vẫn hỏi tiếp', x['luot']['tt'] == 'tra_lai' and x['chuoi']['chay'] is True, (x['luot']['tt'], x['chuoi']))
    g.loi = {'lam': (529, {'error': {'type': 'overloaded_error'}})}
    g.giu.pop('lam').set()
    x = doi(lambda: xem(bai), lambda v: v['luot']['tt'] == 'hong')
    b = t.sql("SELECT thu_luc FROM dv_tc_buoc WHERE luot_id=? AND vong=2 AND k='lam'", bai)[0][0]
    ds = [v for v in t.ql.get('dv/tc/luot', tt='hong')[1]['ds'] if v['id'] == bai]
    ok('AI bận, đang hẹn thử lại: có giờ hẹn ở màn và danh sách, vẫn hỏi tiếp', x['luot']['hen'] == b != '' and ds[0]['hen'] == b and xem()['chuoi']['chay'] is True, (x['luot']['hen'], b, ds))
    g.loi = {'lam': (401, {'error': {}})}
    t.sql("UPDATE dv_tc_buoc SET thu_luc='2026-01-01T00:00:00' WHERE luot_id=? AND thu_luc<>''", bai)
    x = doi(lambda: xem(bai), lambda v: v['luot']['tt'] == 'hong' and not v['luot']['hen'], 40)
    ok('hỏng hẳn thì hết hẹn, màn thôi hỏi', x['luot']['tt'] == 'hong' and x['luot']['hen'] == '' and xem()['chuoi']['chay'] is False, (x['luot'], x['chuoi']))
    g.loi = {}
    t.s1.post('dv/tc/luot/chay-lai', id=bai)
    v = doi(lambda: chuoi(t, r['chuoi'])[1], lambda v: v[1]['tt'] == 'cho_duyet')
    ok('chạy lại xong thì về cổng cuối, màn thôi hỏi', v[1]['tt'] == 'cho_duyet' and v[1]['vong'] == 2 and xem()['chuoi']['chay'] is False)
    t.s1.post('dv/tc/chuoi/dung', id=soat)
    ok('chuỗi đã dừng thì không hỏi nữa', xem()['chuoi']['chay'] is False)


# ---------- Hạng mục đội AI đang cầm ----------
def _nhac(t, ok, g):
    i, j = _hm(t, ten='Việc đội AI cầm, mở thêm lượt lẻ'), _hm(t, ten='Việc chưa giao ai')
    t.sql("UPDATE dv_hm SET ai='mkt-bien-tap',lam_ngoai='Người thử (AI)' WHERE id=?", i)
    b = dict(skill='mkt-chien-luoc', so_luong=2, cong_lam='claude', cong_kiem='gpt', dau_vao={})
    canh = lambda h, m=t.ql: m.post('dv/tc/uoc', **b, hm_id=h)  # noqa: E731
    x, y = canh(i), canh(j)
    ok('lượt lẻ gắn việc đội AI đang cầm: nhắc trước khi mở, nêu tên', x[0] == 200 and any('Người thử (AI)' in c for c in x[1]['canh']) and not any('Người thử' in c for c in y[1]['canh']), (x, y))
    z = canh(i, t.s1)
    ok('người không thấy hạng mục thì không biết ai đang làm', z[0] == 403 and 'Người thử' not in str(z[1]), z)
    ok('nhắc thôi, vẫn mở được', t.ql.post('dv/tc/luot', **b, de='Làm thêm', hm_id=i)[0] == 200)


# ---------- Trần lượt khi đi bằng phiên Claude ----------
def _tran_phien(t, ok, g):
    """Không có khóa API nào: lượt của người, lượt của đội AI đều mở phiên, cùng đếm vào một trần."""
    ql, a = t.ql, t.s1
    for n in KHOA:
        ql.post('dv/tc/cong', ma=n, khoa='', mat_khau=t.mk)
    ql.post('dv/tc/goi/nhap', goi=goi())
    ql.post(V, viec='tao', mat_khau=t.mk)
    ql.post(V, viec='noi', dia_chi=URL, khoa=TK, mat_khau=t.mk)
    t.sql('DELETE FROM dv_tc_goi')
    tran = lambda n: ql.post('dv/tc/cong/tran', tran_lan=n, tran_usd=1, nguong=85)  # noqa: E731
    lan = lambda: ql.get('dv/tc/tong')[1]['han']['lan']  # noqa: E731
    tran(2)
    chep = gui(a, 'chep')[1]['id']
    r = gui(a, 'phien')
    ok('mở một phiên là tính một lượt trong ngày, không tính tiền', r[0] == 200 and lan() == 1 and ql.get('dv/tc/tong')[1]['han']['usd'] == 0, (r, lan()))
    i, j = _hm(t, ten='Việc đội AI, lượt thứ hai'), _hm(t, ten='Việc đội AI, quá trần')
    ql.post('dv/ai', ids=[i], ai='mkt-bien-tap')
    ok('đội AI mở phiên cũng tính vào đó', lan() == 2, lan())
    s = ql.post('dv/ai', ids=[j], ai='mkt-bien-tap')[1]['tinh_trang']
    ok('đủ trần: đội AI chờ trong hàng, nói rõ', not s['san'] and 'trần' in s['ly_do'] and t.sql('SELECT tt FROM dv_ai WHERE hm_id=?', j)[0][0] == 'hang', s)
    x = gui(a, 'phien')
    ok('đủ trần: lượt mới bằng phiên bị từ chối', x[0] == 429 and 'trần' in x[1]['loi'], x)
    a.post('dv/tc/luot/gui', id=chep)
    x = a.get('dv/tc/luot/mot', id=chep)[1]['gui']
    ok('đủ trần: lượt chép tay bấm Gửi cũng không mở phiên, có nói vì sao', x['tt'] == 'hong' and 'quá trần' in x['cau'], x)
    doi(lambda: len(g.mo), lambda n: n >= 2, 5)
    ok('cả ngày chỉ mở đúng hai phiên', len(g.mo) == 2 and lan() == 2, (g.mo, lan()))
    ok('chép tay thì không bị trần chặn', gui(a, 'chep')[0] == 200)
    tran(3)
    ok('nâng trần thì gửi được', a.post('dv/tc/luot/gui', id=chep)[0] == 200 and len(doi(lambda: list(g.mo), lambda v: len(v) == 3, 10)) == 3 and lan() == 3, (g.mo, lan()))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
kiem.moi_truong = {'CRM_AI_KE_HOACH': '1'}  # mặc định tắt (dv_ai_tat.py), bài này thử lúc chủ dự án đã cho mở, với AI giả
