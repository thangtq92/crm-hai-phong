"""Màn Website: dựng lại từng lỗi người soát bảo mật tìm ra. Lệnh mất câu trả lời, máy chủ tắt giữa chừng, đổi website giữa chừng, duyệt từ màn cũ. Phần còn lại ở dv_web_ban.py."""
import threading
import time

from kiem.dich_vu import ng, sua_khai
from kiem.dv_web import MO, ND, bai, duyet_bai, mot
from kiem.wp_gia import KHOA, MAY, TK, Gia

P = '/wp-json/wp/v2/posts'
CHO = 'Bấm Kiểm lại trước'


def kiem(t):
    ok, g = t.ok, Gia()

    def ko(ten, kq, ma, chu=''):
        ok(ten, kq[0] == ma and chu in kq[1].get('loi', '') and kq[1].get('loi'), kq)
    try:
        _mo(t, g)
        assert t.ql.post('dv/web/noi', dia_chi='https://' + MAY, tai_khoan=TK, khoa=KHOA, mat_khau=t.mk)[0] == 200
        _mat_mang(t, g, ok, ko)
        _mat_go(t, g, ok, ko)
        _doi_web(t, g, ok, ko)
        _tat_may(t, g, ok, ko)
        _man_cu(t, g, ok, ko)
    finally:
        g.tat()


def _mo(t, g):
    t.mo_lai(CRM_DU_AN=t.du_an, HP_NS_KIEM='1', WP_GIA=str(g.cong))


def _moi(g):
    return max(g.bai.values(), key=lambda b: b['id'])


def _kiem_lai(t, i, m=None):
    return (m or t.s1).post('dv/web/doc-lai', id=i)


def _het_cho(t, i):
    t.sql('UPDATE dv_web SET cho=0 WHERE bai_id=?', i)


def _dut(t, g, i, viec, lam=True, m=None):
    """Gửi lệnh viec; từ lệnh đổi trạng thái trở đi mạng đứt hẳn. lam: website có kịp làm lệnh đó không."""
    goc = g.api

    def api(cach, p, *k):
        if cach == 'POST' and p.startswith('wp/v2/posts/'):
            g.hong = {('GET', P): 503}
            if lam:
                goc(cach, p, *k)
            return 502, {'code': 'x'}
        return goc(cach, p, *k)
    g.api = api
    try:
        return (m or t.s1).post('dv/web/dua', id=i, viec=viec)
    finally:
        g.api, g.hong = goc, {}


def _khong_qua(t, i, kenh=True):
    """Mở lại, bỏ, đổi kênh: câu trả lời của từng việc."""
    kq = [t.ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Số liệu sai, sửa lại'), t.ql.post('dv/bai/bo', id=i)]
    if kenh:  # bài đã duyệt thì kênh vốn đã khóa, nên thử ở bước đầu
        tt = t.sql('SELECT tt FROM dv_bai WHERE id=?', i)[0][0]
        t.sql('UPDATE dv_bai SET tt=1 WHERE id=?', i)
        kq.append(t.ql.post('dv/bai', id=i, ten='Đổi kênh', kenh='fb', nd=ND, viet_id=t.id1, ngay=ng(2)))
        t.sql('UPDATE dv_bai SET tt=? WHERE id=?', tt, i)
    return kq


def _chan_het(t, i):
    kq = _khong_qua(t, i)
    return all(r[0] == 409 and CHO in r[1]['loi'] for r in kq) and t.sql('SELECT bo,kenh,tt FROM dv_bai WHERE id=?', i)[0][:2] == (0, 'web'), kq


# ---------- 1. Lệnh chưa rõ kết quả ----------
def _mat_mang(t, g, ok, ko):
    for viec, that in (('hen', 'future'), ('dang', 'publish')):
        i = bai(t, ngay=2)
        ko(f'{viec} mất câu trả lời: nói chưa rõ', _dut(t, g, i, viec), 409, 'Chưa rõ')
        ok(f'{viec} mất câu trả lời: website đã nhận, ý định còn trên đĩa', _moi(g)['status'] == that and t.sql('SELECT y_dinh FROM dv_web WHERE bai_id=?', i)[0][0] == f'{viec} https://{MAY}')
        ok(f'{viec} mất câu trả lời: không mở lại, bỏ, đổi kênh được', *_chan_het(t, i))
        m = mot(t, i)
        ok(f'{viec} mất câu trả lời: có nút Gỡ và Kiểm lại', {'go', 'doc_lai'} <= set(m['nut']) and m['web']['tt'] == 'loi', m['nut'])
        r = _kiem_lai(t, i)
        ok(f'{viec}: Kiểm lại thấy website đã làm đúng lệnh thì xong ngay, không phải chờ', r[0] == 200 and r[1]['tt'] == viec and not r[1]['nhac'] and t.sql('SELECT y_dinh,loi,cho FROM dv_web WHERE bai_id=?', i) == [('', '', 0)], r)
        ok(f'{viec}: Kiểm lại gửi nốt phần Google mà lượt dở chưa kịp gửi', _moi(g)['id'] in g.meta, g.meta)
        ko(f'{viec}: biết rõ rồi thì vẫn phải gỡ trước khi bỏ', t.ql.post('dv/bai/bo', id=i), 409, 'Gỡ')
        ok(f'{viec}: gỡ xong thì bỏ được', t.ql.post('dv/web/dua', id=i, viec='go')[1]['tt'] == 'go' and t.ql.post('dv/bai/bo', id=i)[0] == 200 and _moi(g)['status'] == 'draft')
    # sửa tay trong lúc còn chưa rõ kết quả: không được lẳng lặng đè, Kiểm lại cũng không coi bản sửa tay là bản của mình
    i = bai(t, ngay=2)
    t.s1.post('dv/web/dua', id=i, viec='nhap')
    _dut(t, g, i, 'dang')
    _moi(g)['content'] = 'Sửa tay <!-- ' + _moi(g)['content'].split('<!-- ')[1]
    _het_cho(t, i)
    ko('sửa tay lúc chưa rõ kết quả: đưa tiếp thì hỏi trước', t.s1.post('dv/web/dua', id=i, viec='dang'), 409, 'sửa tay')
    r = _kiem_lai(t, i)
    ok('sửa tay lúc chưa rõ kết quả: Kiểm lại nói rõ', r[0] == 200 and 'sửa tay' in r[1]['nhac'], r)
    ok('sửa tay: phần sửa còn nguyên, xác nhận rồi mới thay', _moi(g)['content'].startswith('Sửa tay') and t.s1.post('dv/web/dua', id=i, viec='dang', van_gui=True)[0] == 200 and not _moi(g)['content'].startswith('Sửa tay'))
    t.ql.post('dv/web/dua', id=i, viec='go')
    # lần đưa đầu tiên mất câu trả lời rồi bị sửa tay: chưa có dấu nào để so mà vẫn phải hỏi, dù Kiểm lại, gỡ hay gửi thẳng
    for buoc in ('kiem_lai', 'go', 'thang'):
        i = bai(t, ngay=2)
        _dut(t, g, i, 'dang')
        _moi(g)['title'] = 'Tên sửa tay'
        _het_cho(t, i)
        if buoc == 'kiem_lai':
            r = _kiem_lai(t, i)
            ok('lần đầu, sửa tay: Kiểm lại nói rõ', r[0] == 200 and 'sửa tay' in r[1]['nhac'], r)
        elif buoc == 'go':
            t.ql.post('dv/web/dua', id=i, viec='go')
        ko(f'lần đầu, sửa tay, {buoc}: đưa tiếp thì hỏi trước', t.s1.post('dv/web/dua', id=i, viec='dang'), 409, 'sửa tay')
        ok(f'lần đầu, sửa tay, {buoc}: còn nguyên, xác nhận rồi mới thay', _moi(g)['title'] == 'Tên sửa tay' and t.s1.post('dv/web/dua', id=i, viec='dang', van_gui=True)[0] == 200 and _moi(g)['title'] != 'Tên sửa tay')
        t.ql.post('dv/web/dua', id=i, viec='go')
    # tạo được bản nháp nhưng website từ chối lệnh đăng: sửa tay thì phải hỏi, không sửa thì không hỏi oan
    for sua in (True, False):
        i = bai(t, ngay=2)
        g.hong = {('POST', '/wp-json/wp/v2/posts/'): 403}
        r = t.s1.post('dv/web/dua', id=i, viec='dang')
        g.hong = {}
        ok('website từ chối lệnh đăng: bản nháp còn đó, không còn ý định dở', r[0] >= 400 and _moi(g)['status'] == 'draft' and t.sql('SELECT y_dinh FROM dv_web WHERE bai_id=?', i) == [('',)], r)
        if sua:
            _moi(g)['content'] = 'Sửa tay <!-- ' + _moi(g)['content'].split('<!-- ')[1]
            ko('bị từ chối rồi sửa tay: đưa lại thì hỏi trước', t.s1.post('dv/web/dua', id=i, viec='dang'), 409, 'sửa tay')
            ok('bị từ chối rồi sửa tay: phần sửa còn nguyên', _moi(g)['content'].startswith('Sửa tay'))
        r = t.s1.post('dv/web/dua', id=i, viec='dang', **({'van_gui': True} if sua else {}))
        ok('bị từ chối rồi đưa lại: lên được, không hỏi oan', r[0] == 200 and _moi(g)['status'] == 'publish', r)
        t.ql.post('dv/web/dua', id=i, viec='go')
    # lệnh không tới nơi: chưa hết giờ chờ thì chưa được coi là chưa làm
    i = bai(t, ngay=2)
    _dut(t, g, i, 'hen', lam=False)
    r = _kiem_lai(t, i)
    ok('chưa thấy đổi trong một phút đầu: vẫn giữ ý định', r[0] == 200 and 'Chờ một phút' in r[1]['nhac'] and _chan_het(t, i)[0], r)
    _het_cho(t, i)
    ok('hết giờ chờ, website vẫn là nháp: coi là chưa làm, mở lại được', _kiem_lai(t, i)[1]['tt'] == 'nhap' and t.ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Số liệu sai, sửa lại')[0] == 200)
    # lượt sau hỏng kiểu chắc chắn không được xóa ý định của lượt trước
    i = bai(t, ngay=2)
    _dut(t, g, i, 'hen')
    _het_cho(t, i)
    g.hong = {('GET', P): 503}
    ko('bấm tiếp lúc website sập', t.s1.post('dv/web/dua', id=i, viec='dang'), 400)
    ok('website sập thì ý định cũ còn nguyên', t.sql('SELECT y_dinh FROM dv_web WHERE bai_id=?', i)[0][0].startswith('hen ') and _chan_het(t, i)[0])
    ko('Kiểm lại lúc website sập', _kiem_lai(t, i), 400)
    ok('Kiểm lại hỏng thì ý định cũ còn nguyên', _chan_het(t, i)[0])
    g.hong = {}
    ok('gỡ thẳng từ lúc chưa rõ', t.ql.post('dv/web/dua', id=i, viec='go')[1]['tt'] == 'go' and _moi(g)['status'] == 'draft' and t.ql.post('dv/bai/bo', id=i)[0] == 200)
    # website từ chối rõ ràng: không để lại ý định
    i, n = bai(t, ngay=2), len(g.bai)
    g.hong = {('POST', P): 403}
    t.s1.post('dv/web/dua', id=i, viec='hen')
    g.hong = {}
    ok('website từ chối rõ ràng thì không khóa bài', t.sql('SELECT y_dinh FROM dv_web WHERE bai_id=?', i)[0][0] == '' and len(g.bai) == n and t.ql.post('dv/bai/bo', id=i)[0] == 200)


def _mat_go(t, g, ok, ko):
    i = bai(t, ngay=2)
    t.s1.post('dv/web/dua', id=i, viec='hen')
    ko('lệnh gỡ không tới nơi: nói chưa rõ', _dut(t, g, i, 'go', lam=False, m=t.ql), 409, 'Chưa rõ')
    ok('lệnh gỡ không tới nơi: bài vẫn hẹn nên không bỏ, không mở lại được', _moi(g)['status'] == 'future' and _chan_het(t, i)[0] and 'go' in mot(t, i)['nut'])
    _het_cho(t, i)
    ok('Kiểm lại thấy vẫn đang hẹn', _kiem_lai(t, i)[1]['tt'] == 'hen')
    ko('và vẫn phải gỡ trước khi bỏ', t.ql.post('dv/bai/bo', id=i), 409, 'Gỡ')
    _dut(t, g, i, 'go', m=t.ql)
    ok('lệnh gỡ đã tới mà mất câu trả lời: vẫn chặn', _moi(g)['status'] == 'draft' and _chan_het(t, i)[0])
    r = _kiem_lai(t, i)
    ok('Kiểm lại thấy đã gỡ, bỏ bài được', r[1]['tt'] == 'go' and t.ql.post('dv/bai/bo', id=i)[0] == 200, r)


def _doi_web(t, g, ok, ko):
    """Lệnh dở ở website cũ: website mới không có bài, không được lấy đó làm kết luận."""
    i = bai(t, ngay=2)
    _dut(t, g, i, 'hen')
    t.sql("UPDATE dv_web SET cho=0,wp_id=NULL,trang='',y_dinh='hen https://web-cu.example' WHERE bai_id=?", i)
    n = len(g.goi)
    ko('đổi website rồi thì Kiểm lại không hỏi nhầm website mới', _kiem_lai(t, i), 409, 'trước đây')
    ko('đổi website rồi thì không tạo bài ở website mới', t.s1.post('dv/web/dua', id=i, viec='hen'), 409, 'trước đây')
    ok('chưa gọi ra ngoài lần nào, vẫn chưa bỏ được, nói rõ website nào', len(g.goi) == n and 'web-cu.example' in t.ql.post('dv/bai/bo', id=i)[1]['loi'])

    # bỏ nối lúc còn lệnh chưa rõ kết quả: phải nói ra, và bài vẫn bị giữ
    i = bai(t, ngay=2)
    _dut(t, g, i, 'hen')
    n = t.sql("SELECT COUNT(*) FROM dv_web WHERE tt='hen' AND trang=?", 'https://' + MAY)[0][0]
    r = t.ql.post('dv/web/bo', mat_khau=t.mk)
    ok('bỏ nối: đếm cả bài chưa rõ đã hẹn chưa', f'Còn {n + 1} bài' in r[1]['chu'], (n, r))
    ok('bỏ nối rồi vẫn không mở lại, bỏ, đổi kênh được', *_chan_het(t, i))
    assert t.ql.post('dv/web/noi', dia_chi='https://' + MAY, tai_khoan=TK, khoa=KHOA, mat_khau=t.mk)[0] == 200
    ok('nối lại thì Kiểm lại ra kết quả', _kiem_lai(t, i)[1]['tt'] == 'hen')
    # cập nhật bài đang hiện mà mất câu trả lời: lượt sau không được tưởng bản mới của mình là sửa tay
    i = bai(t)
    t.s1.post('dv/web/dua', id=i, viec='dang')
    t.ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Sửa mô tả lại')
    t.s1.post('dv/web/bai', id=i, mo_ta='Mô tả bản hai')
    t.s1.post('dv/bai/buoc', id=i, viec='gui')
    duyet_bai(t, i)
    _dut(t, g, i, 'dang')
    _het_cho(t, i)
    r = t.s1.post('dv/web/dua', id=i, viec='dang')
    ok('bấm lại sau khi mất câu trả lời: không báo nhầm sửa tay', r[0] == 200 and _moi(g)['excerpt'] == 'Mô tả bản hai', r)


def _tat_may(t, g, ok, ko):
    """Giết máy chủ đúng lúc website đang làm lệnh, mở lại trên cùng dữ liệu."""
    for viec, that in (('hen', 'future'), ('dang', 'publish'), ('go', 'draft')):
        i, goc, toi = bai(t, ngay=2), g.api, threading.Event()
        if viec == 'go':
            t.s1.post('dv/web/dua', id=i, viec='hen')

        def api(cach, p, *k):
            r = goc(cach, p, *k)
            if cach == 'POST' and p.startswith('wp/v2/posts/'):
                toi.set()
                time.sleep(1.5)
            return r

        def gui():
            try:
                t.ql.post('dv/web/dua', id=i, viec=viec)
            except (OSError, ValueError):  # câu trả lời mất theo máy chủ
                pass
        g.api = api
        h = threading.Thread(target=gui)
        h.start()
        toi.wait(20)
        t.sv.kill()
        t.sv.wait()
        h.join(20)
        g.api = goc
        _mo(t, g)
        ok(f'tắt máy giữa lệnh {viec}: website đã làm, CRM còn ý định', _moi(g)['status'] == that and t.sql('SELECT y_dinh,loi FROM dv_web WHERE bai_id=?', i) == [(f'{viec} https://{MAY}', '')])
        ok(f'tắt máy giữa lệnh {viec}: chưa hết lượt cũ thì chưa làm gì được', all(r[0] == 409 for r in _khong_qua(t, i)))
        t.sql('UPDATE dv_web SET chay=1 WHERE bai_id=?', i)  # thay cho chờ ba phút
        ok(f'tắt máy giữa lệnh {viec}: không mở lại, bỏ, đổi kênh được', *_chan_het(t, i))
        m, d = mot(t, i), t.ql.get('dv/web/ds', tt='loi')[1]
        ok(f'tắt máy giữa lệnh {viec}: màn báo chưa xong, có nút Gỡ và Kiểm lại', m['web']['tt'] == 'loi' and 'Kiểm lại' in m['web']['loi'] and {'go', 'doc_lai'} <= set(m['nut']) and [v['web']['loi'] for v in d['ds'] if v['id'] == i] == [m['web']['loi']], (m['web'], m['nut'], d))
        r = _kiem_lai(t, i)
        ok(f'tắt máy giữa lệnh {viec}: Kiểm lại ra đúng trạng thái, không tưởng là sửa tay', r[0] == 200 and r[1]['tt'] == viec and not r[1]['nhac'], r)
        if viec != 'go':
            t.ql.post('dv/web/dua', id=i, viec='go')
        ok(f'tắt máy giữa lệnh {viec}: gỡ rồi bỏ được', t.ql.post('dv/bai/bo', id=i)[0] == 200)


# ---------- 2. Duyệt đúng bản đã đọc ----------
def _man_cu(t, g, ok, ko):
    a, ql = t.s1, t.ql
    for ten, sua in (('nội dung', lambda i: a.post('dv/bai', id=i, ten=MO, kenh='web', nd=ND + '\nBẢN B', viet_id=t.id1, ngay=ng(1), gio='09:00')), ('phần SEO', lambda i: a.post('dv/web/bai', id=i, mo_ta='Mô tả khác'))):
        i = bai(t, duyet=False)
        a.post('dv/bai/buoc', id=i, viec='gui')
        cu = ql.get('dv/bai/mot', id=i)[1]['dau']
        a.post('dv/bai/buoc', id=i, viec='rut')
        ok('sửa được sau khi rút về: ' + ten, sua(i)[0] == 200)
        a.post('dv/bai/buoc', id=i, viec='gui')
        ko('duyệt từ màn cũ bị chặn: ' + ten, duyet_bai(t, i, dau=cu), 409, 'đọc bản mới')
        ko('thiếu dấu cũng bị chặn: ' + ten, ql.post('dv/bai/buoc', id=i, viec='duyet'), 409, 'đọc bản mới')
        ok('mở lại đọc rồi duyệt được: ' + ten, duyet_bai(t, i)[1] == {'tt': 4})
    i = a.post('dv/bai', ten='Bài fb', kenh='fb', nd='x', viet_id=t.id1, ngay=ng(1))[1]['id']
    a.post('dv/bai/buoc', id=i, viec='gui')
    ok('kênh khác không có dấu, duyệt như cũ', 'dau' not in ql.get('dv/bai/mot', id=i)[1] and ql.post('dv/bai/buoc', id=i, viec='duyet')[0] == 200)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
