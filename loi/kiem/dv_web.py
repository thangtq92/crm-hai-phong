"""Màn Website: nối WordPress, đưa bài đã duyệt lên, chống đăng trùng. Chặn địa chỉ nội bộ ở dv_web_do.py. Chạy với website giả trên máy này, không gọi website thật."""
import datetime as dt
import json
import os
import threading
import time

from kiem.dich_vu import ng, sua_khai
from kiem.wp_gia import KHOA, MAY, TK, Gia

ND = ('Cầu trục nên bảo dưỡng ba tháng một lần. ' * 8 + '\n\n## Vì sao phải bảo dưỡng?\n- Giữ an toàn\n- Đỡ hỏng vặt\n\n<script>alert(1)</script> và [gallery] và **chữ đậm** với [xem thêm](https://web-gia.example/dich-vu)').strip()
MO = 'Bảo dưỡng cầu trục ba tháng một lần'


def kiem(t):
    ok, g = t.ok, Gia()
    try:
        t.mo_lai(CRM_DU_AN=t.du_an, HP_NS_KIEM='1', WP_GIA=str(g.cong))
        ql, a = t.ql, t.s1

        def ko(ten, kq, ma, chu=''):
            ok(ten, kq[0] == ma and isinstance(kq[1], dict) and chu in kq[1].get('loi', '') and kq[1].get('loi'), kq)
        _noi(t, g, ok, ko)
        _khoa_duyet(t, g, ok, ko)
        _dang(t, g, ok, ko)
        _trung(t, g, ok, ko)
        _hen(t, g, ok, ko)
        _sua_tay(t, g, ok, ko)
        tho = json.dumps([ql.get(p)[1] for p in ('dv/web', 'dv/web/ds', 'nhat_ky')]) + str(t.sql('SELECT * FROM nhat_ky')) + str(t.sql('SELECT * FROM dv_nk')) + str(t.sql('SELECT * FROM dv_web')) + str(t.sql('SELECT * FROM settings'))
        ok('khóa không nằm trong câu trả lời, nhật ký, CSDL', KHOA not in tho)
        ok('câu chữ của website không chép ra màn', 'CHU-LA-CUA-WEBSITE' not in tho)
        nk = os.path.join(t.tmp.name, 'loi.log')
        ok('khóa không nằm trong sổ lỗi', not os.path.exists(nk) or KHOA not in open(nk, encoding='utf-8').read())
        ko('nhân viên không bỏ nối được', a.post('dv/web/bo', mat_khau=t.mk), 403)
        ko('bỏ nối sai mật khẩu', ql.post('dv/web/bo', mat_khau='sai'), 400)
        ok('bỏ nối thì hết khóa', ql.post('dv/web/bo', mat_khau=t.mk)[0] == 200 and not ql.get('dv/web')[1]['noi']['co'] and KHOA not in open(os.path.join(t.tmp.name, 'bi-mat.json'), encoding='utf-8').read())
    finally:
        g.tat()


def _noi(t, g, ok, ko):
    ql, a, la = t.ql, t.s1, t.la
    o = dict(dia_chi='https://' + MAY, tai_khoan=TK, khoa=' '.join(KHOA[i:i + 4] for i in range(0, 24, 4)), mat_khau=t.mk)
    ok('chưa đăng nhập thì mọi đường đều chặn', all(la.get('dv/web' + p)[0] == 401 for p in ('', '/ds', '/bai', '/do', '/ke-hoach', '/chuyen-muc')) and all(la.post('dv/web/' + p)[0] == 401 for p in ('noi', 'thu', 'bo', 'bai', 'dua', 'doc-lai', 'do', 'ke-hoach')))
    ko('chưa nối thì không đo', ql.post('dv/web/do'), 409)
    ko('nhân viên không nối được', a.post('dv/web/noi', **o), 403)
    ko('tự khai là Chủ cũng không được', a.post('dv/web/noi', **o, chu=True), 403)
    ko('sai mật khẩu của mình thì không nối', ql.post('dv/web/noi', **o | dict(mat_khau='sai')), 400, 'Mật khẩu')
    ok('mấy lần trên chưa gọi ra ngoài lần nào', not g.goi)
    ko('dán mật khẩu đăng nhập thay cho mật khẩu ứng dụng', ql.post('dv/web/noi', **o | dict(khoa='matkhau123')), 400, 'Mật khẩu ứng dụng')
    ko('địa chỉ nội bộ', ql.post('dv/web/noi', **o | dict(dia_chi='https://192.168.1.2')), 400)
    ko('khóa sai', ql.post('dv/web/noi', **o | dict(khoa='Zz99' * 6)), 400, 'không nhận')
    g.quyen = {}
    ko('tài khoản không đăng được bài', ql.post('dv/web/noi', **o), 400, 'Biên tập viên')
    g.quyen, g.hong = {'publish_posts': True}, {('GET', '/wp-json/'): 'chuyen'}
    n = len(g.goi)
    ko('website chuyển hướng thì không gửi khóa theo', ql.post('dv/web/noi', **o), 400, 'địa chỉ khác')
    ok('đúng một lượt gọi, không có lượt nào sang nơi khác', len(g.goi) == n + 1 and {v[5] for v in g.goi} == {MAY})
    g.hong = {}
    ok('hỏng thì chưa lưu gì', not ql.get('dv/web')[1]['noi']['co'])
    r = ql.post('dv/web/noi', **o)
    d = ql.get('dv/web')[1]['noi']
    ok('nối được, có vai trò, không trả khóa', r[0] == 200 and r[1]['chu'] and (d['co'], d['dia_chi'], d['tai_khoan'], d['vai']) == (True, 'https://' + MAY, TK, 'editor') and KHOA not in str(r), (r, d))
    ko('đổi địa chỉ thì phải nhập lại khóa', ql.post('dv/web/noi', dia_chi='https://web-khac.example', tai_khoan=TK, mat_khau=t.mk), 400)
    ok('nhân viên thấy đã nối, không thấy tên đăng nhập, không có nút nối', (v := a.get('dv/web')[1])['noi']['co'] and not v['noi']['tai_khoan'] and v['quyen'] == dict(noi=False, do=False, ke_hoach=False), a.get('dv/web'))
    ok('thử lại khóa đang dùng', ql.post('dv/web/thu')[0] == 200)
    ko('nhân viên không thử được', a.post('dv/web/thu'), 403)
    ok('chuyên mục lấy từ website', a.get('dv/web/chuyen-muc')[1] == {'ds': [{'id': 3, 'ten': 'Tin & bài', 'so': 4}]}, a.get('dv/web/chuyen-muc'))


def bai(t, ten=MO + ' có đủ không', nd=ND, duyet=True, gio='09:00', ngay=1, **web):
    """Nhân viên một viết, quản lý duyệt. -> mã bài"""
    i = t.s1.post('dv/bai', ten=ten, kenh='web', nd=nd, viet_id=t.id1, ngay=ng(ngay), gio=gio)[1]['id']
    r = t.s1.post('dv/web/bai', id=i, **dict(tieu_de='', mo_ta=MO, duong_dan='', tu_khoa='bảo dưỡng cầu trục', chuyen_muc=[3]) | web)
    assert r[0] == 200, r
    if duyet:
        t.s1.post('dv/bai/buoc', id=i, viec='gui')
        r = duyet_bai(t, i)
        assert r[0] == 200, r
    return i


def duyet_bai(t, i, **k):
    """Duyệt như trên màn: mở bài ra đọc rồi gửi lại dấu của đúng bản đó."""
    return t.ql.post('dv/bai/buoc', id=i, viec='duyet', **dict(dau=t.ql.get('dv/bai/mot', id=i)[1].get('dau')) | k)


def mot(t, i, m=None):
    return (m or t.ql).get('dv/web/bai', id=i)[1]


def _khoa_duyet(t, g, ok, ko):
    ql, a, b = t.ql, t.s1, t.s2
    i, n = bai(t, duyet=False), len(g.goi)
    ko('bài chưa duyệt không đưa lên được', ql.post('dv/web/dua', id=i, viec='dang'), 409, 'đã duyệt')
    ko('người khác không thấy bài thì không đụng được', b.post('dv/web/dua', id=i, viec='dang'), 404)
    ok('người khác không mở, không sửa được', b.get('dv/web/bai', id=i)[0] == 404 and b.post('dv/web/bai', id=i, mo_ta='x')[0] == 404 and b.get('dv/web/ds')[1]['tong'] == 0)
    ko('việc lạ', ql.post('dv/web/dua', id=i, viec='xoa'), 400)
    fb = a.post('dv/bai', ten='Bài fb', kenh='fb', nd='x')[1]['id']
    ko('bài kênh khác không đưa lên website', ql.post('dv/web/dua', id=fb, viec='dang'), 409, 'Website')
    u = mot(t, i, a)['updated']
    ok('nút lúc đang viết chỉ có sửa', mot(t, i, a)['nut'] == ['sua'] and not mot(t, i)['khoa'])
    ok('sửa phần website, đường dẫn tự bỏ dấu', a.post('dv/web/bai', id=i, duong_dan='Bảo dưỡng / Cầu trục!', updated=u)[0] == 200 and mot(t, i)['web']['duong_dan'] == 'bao-duong-cau-truc')
    soan = lambda: json.loads(t.sql('SELECT soan FROM dv_bai WHERE id=?', i)[0][0])  # noqa: E731
    truoc = soan()
    ql.post('dv/web/bai', id=i, duong_dan='bao-duong-cau-truc')
    khong = soan()
    ql.post('dv/web/bai', id=i, mo_ta=MO + '.')
    ok('sửa mô tả cho Google thì thành người soạn, gửi lại số cũ thì không', khong == truoc and soan() == truoc + [ql.get('me')[1]['user']['id']], (truoc, khong, soan()))
    a.post('dv/web/bai', id=i, mo_ta=MO)
    t.sql('UPDATE dv_bai SET soan=? WHERE id=?', json.dumps(truoc), i)
    ko('hai người sửa cùng lúc', a.post('dv/web/bai', id=i, mo_ta='x', updated=u), 409)
    for ten, d in (('mô tả quá dài', dict(mo_ta='x' * 321)), ('mô tả không phải chữ', dict(mo_ta=['x'])), ('chuyên mục lạ', dict(chuyen_muc=['a'])), ('chuyên mục âm', dict(chuyen_muc=[-1]))):
        ko('ô sai bị chặn: ' + ten, a.post('dv/web/bai', id=i, **d), 400)
    a.post('dv/bai/buoc', id=i, viec='gui')
    ko('chờ duyệt thì khóa phần website', a.post('dv/web/bai', id=i, mo_ta='khác'), 409)
    duyet_bai(t, i)
    ko('đã duyệt thì quản lý cũng không sửa phần website', ql.post('dv/web/bai', id=i, mo_ta='khác'), 409)
    ko('đã duyệt thì không đổi nội dung', a.post('dv/bai', id=i, ten=MO + ' có đủ không', kenh='web', nd='khác', viet_id=t.id1, ngay=ng(1)), 409)
    for cot, bang in (('nd', 'dv_bai'), ('ten', 'dv_bai'), ('mo_ta', 'dv_web')):
        khoa = 'id' if bang == 'dv_bai' else 'bai_id'
        cu = t.sql(f'SELECT {cot} FROM {bang} WHERE {khoa}=?', i)[0][0]
        t.sql(f'UPDATE {bang} SET {cot}=? WHERE {khoa}=?', cu + ' thêm', i)
        ko('đổi sau khi duyệt thì không đăng: ' + cot, ql.post('dv/web/dua', id=i, viec='dang'), 409, 'đổi sau khi duyệt')
        t.sql(f'UPDATE {bang} SET {cot}=? WHERE {khoa}=?', cu, i)
    t.sql("UPDATE dv_web SET dau_duyet='' WHERE bai_id=?", i)
    ko('không có dấu duyệt thì không đăng', ql.post('dv/web/dua', id=i, viec='dang'), 409)
    thieu = bai(t, mo_ta='', nd=ND + '\n[CẦN XÁC NHẬN]')
    ko('thiếu mục bắt buộc thì nói rõ', a.post('dv/web/dua', id=thieu, viec='nhap'), 409, 'mô tả')
    c = [v['ma'] for v in mot(t, thieu)['cham']['ds'] if v['muc'] == 'chan' and not v['dat']]
    ok('bảng chấm chỉ đúng hai mục chặn', c == ['mo_ta', 'cho_trong'], c)
    t.sql("INSERT INTO dv_tri(loai,ten,updated) VALUES('cam','rẻ nhất nước','x')")
    ko('dính câu cấm thì không đưa lên', a.post('dv/web/dua', id=bai(t, nd=ND + '\nRẻ nhất nước'), viec='dang'), 409, 'câu cấm')
    ok('tất cả lượt bị chặn chưa gọi ra ngoài', len(g.goi) == n, g.goi[n:])
    t.sql('UPDATE dv_bai SET bo=1')


def _dang(t, g, ok, ko):
    ql, a = t.ql, t.s1
    i = bai(t)
    ok('chờ đưa lên: đếm và lọc đúng', ql.get('dv/web')[1]['so']['cho'] == 1 and ql.get('dv/web/ds', tt='cho')[1]['tong'] == 1 and ql.get('dv/web/ds', tt='dang')[1]['tong'] == 0 and ql.get('dv/web/ds', q='bao duong')[1]['tong'] == 1)
    ko('lọc lạ', ql.get('dv/web/ds', tt="x' OR 1=1"), 400)
    ok('người viết đưa bài mình lên nháp được', mot(t, i, a)['nut'] == ['nhap', 'hen', 'dang'], mot(t, i, a)['nut'])
    r = a.post('dv/web/dua', id=i, viec='nhap', ma_gui='n1')
    w = next(iter(g.bai.values()))
    ok('lên nháp, có chuyên mục, đường dẫn theo tên bài', r[0] == 200 and r[1]['tt'] == 'nhap' and w['status'] == 'draft' and w['slug'] == 'bao-duong-cau-truc-ba-thang-mot-lan-co-du-khong' and w['categories'] == [3], (r, w))
    ok('chữ độc thành chữ thường', '<script' not in w['content'] and '&lt;script&gt;' in w['content'] and '[gallery]' not in w['content'] and '<strong>chữ đậm</strong>' in w['content'] and '<h2>' in w['content'] and '<a href="https://web-gia.example/dich-vu">' in w['content'], w['content'])
    ok('mô tả sang được Rank Math', g.meta[w['id']]['rank_math_description'] == MO and r[1]['nhac'] == '')
    ok('CRM vẫn ở Đã lên lịch khi mới là nháp', mot(t, i)['bai']['tt'] == 4 and mot(t, i)['web']['tt'] == 'nhap' and mot(t, i)['web']['sua_link'].endswith(f"post={w['id']}&action=edit"))
    g.rank = False
    r = a.post('dv/web/dua', id=i, viec='dang', ma_gui='d1')
    ok('Rank Math không nhận thì bài vẫn lên và nói rõ', r[0] == 200 and r[1]['tt'] == 'dang' and 'dán tay' in r[1]['nhac'] and 'dán tay' in mot(t, i)['web']['nhac'], r)
    g.rank = True
    b = ql.get('dv/bai/mot', id=i)[1]
    b = b.get('bai', b)
    ok('đăng xong thì sang Đã đăng, có link, ngày', (b['tt'], b['link'], b['dang_ngay']) == (5, f"https://{MAY}/{w['slug']}/", ng(0)), b)
    n = g.dem('POST', 'wp/v2/posts')
    ok('bấm lại cùng lượt thì trả kết quả cũ, không gọi thêm', a.post('dv/web/dua', id=i, viec='dang', ma_gui='d1') == r and g.dem('POST', 'wp/v2/posts') == n)
    ok('cập nhật lại bài đã đăng vẫn là bài đó, không đổi ngày', a.post('dv/web/dua', id=i, viec='dang')[0] == 200 and len(g.bai) == 1 and 'date_gmt' not in next(v[3] for v in reversed(g.goi) if v[0] == 'POST' and '/posts/' in v[1]))
    ko('bài đang hiện thì không hẹn giờ được', a.post('dv/web/dua', id=i, viec='hen'), 403)
    ko('người viết không tự gỡ', a.post('dv/web/dua', id=i, viec='go'), 403)
    ko('đang hiện thì không bỏ bài ở CRM', ql.post('dv/bai/bo', id=i), 409, 'Gỡ')
    r = ql.post('dv/web/dua', id=i, viec='go')
    ok('người duyệt gỡ được, về nháp', r[0] == 200 and r[1]['tt'] == 'go' and w['status'] == 'draft', r)
    ok('đăng lại sau khi gỡ', ql.post('dv/web/dua', id=i, viec='dang')[1]['tt'] == 'dang' and len(g.bai) == 1)
    i2 = bai(t)
    r = a.post('dv/web/dua', id=i2, viec='dang')
    ok('trùng đường dẫn thì báo', 'Đường dẫn' in r[1].get('nhac', '') and len(g.bai) == 2, r)
    ok('mở lại bài đã đăng, duyệt lại rồi cập nhật đúng bài cũ', ql.post('dv/bai/buoc', id=i2, viec='mo_lai', nd='Sửa số liệu')[0] == 200 and a.post('dv/bai', id=i2, ten='Bài đã sửa', kenh='web', nd=ND + '\nThêm một ý', viet_id=t.id1, ngay=ng(1), gio='09:00')[0] == 200 and a.post('dv/bai/buoc', id=i2, viec='gui')[0] == 200
       and duyet_bai(t, i2)[0] == 200 and a.post('dv/web/dua', id=i2, viec='dang')[1]['tt'] == 'dang' and len(g.bai) == 2 and 'Thêm một ý' in g.bai[101]['content'])


def _trung(t, g, ok, ko):
    ql, a = t.ql, t.s1
    P = '/wp-json/wp/v2/posts'
    dem = lambda: len(g.bai)  # noqa: E731
    qua = lambda i: t.sql('UPDATE dv_web SET cho=0 WHERE bai_id=?', i)  # noqa: E731
    # mất mạng sau khi website đã tạo bài: tìm lại được ngay trong lượt đó
    i, n = bai(t), dem()
    g.hong = {('POST', P): 'dut'}
    r = a.post('dv/web/dua', id=i, viec='dang')
    ok('mất câu trả lời nhưng hỏi lại thấy đúng thì coi là xong, một bài', r[0] == 200 and r[1]['tt'] == 'dang' and dem() == n + 1, (r, dem() - n))
    # tạo xong thì mất mạng hẳn, hỏi lại cũng không được
    i, n = bai(t), dem()
    g.hong = {('POST', P): 'dut'}
    g_api = g.api

    def api(cach, p, *k):  # từ lúc tạo xong thì mọi lượt hỏi đều hỏng
        kq = g_api(cach, p, *k)
        if cach == 'POST' and p == 'wp/v2/posts':
            g.hong[('GET', P)] = 503
        return kq
    g.api = api
    r = a.post('dv/web/dua', id=i, viec='dang')
    ko('mất mạng hẳn: nói chưa rõ, không báo xong', r, 409, 'Chưa rõ')
    ok('website có một bài, CRM ghi là lỗi', dem() == n + 1 and mot(t, i)['web']['tt'] == 'loi' and mot(t, i)['bai']['tt'] == 4 and ql.get('dv/web')[1]['so']['loi'] == 1)
    g.api, g.hong = g_api, {}
    ko('bấm lại ngay thì phải chờ', a.post('dv/web/dua', id=i, viec='dang'), 409, 'Chờ')
    qua(i)
    r = a.post('dv/web/dua', id=i, viec='dang')
    ok('bấm lại sau đó: tìm đúng bài cũ, không tạo bài hai', r[0] == 200 and r[1]['tt'] == 'dang' and dem() == n + 1 and mot(t, i)['web']['loi'] == '', (r, dem() - n))
    # đường dẫn tạm đã mất nhưng dấu ẩn trong bài còn
    i, n = bai(t), dem()
    a.post('dv/web/dua', id=i, viec='nhap')
    t.sql("UPDATE dv_web SET wp_id=NULL,tt='',dau_web='' WHERE bai_id=?", i)
    ok('mất mã bài vẫn tìm lại theo dấu trong bài', a.post('dv/web/dua', id=i, viec='nhap')[0] == 200 and dem() == n + 1)
    # website chắc chắn chưa làm
    for ten, hong, ma, chu in (('website từ chối', 403, 400, 'quyền'), ('chuyển hướng', 'chuyen', 400, 'địa chỉ khác')):
        i, n = bai(t), dem()
        g.hong = {('POST', P): hong}
        ko(ten + ': báo lỗi, chưa có bài', a.post('dv/web/dua', id=i, viec='dang'), ma, chu)
        g.hong = {}
        ok(ten + ': làm lại được ngay', dem() == n and a.post('dv/web/dua', id=i, viec='dang')[0] == 200 and dem() == n + 1)
    i, n = bai(t), dem()
    g.hong = {('POST', P): 'rac'}
    ok('website in chữ lạ trước JSON vẫn ra một bài', a.post('dv/web/dua', id=i, viec='dang')[0] == 200 and dem() == n + 1)
    g.hong = {('GET', P): 503}
    i, n = bai(t), dem()
    ko('không hỏi được thì không tạo', a.post('dv/web/dua', id=i, viec='dang'), 400)
    ok('không hỏi được thì chưa tạo bài nào', dem() == n and g.hong)
    g.hong = {}
    # hai người bấm cùng lúc
    i, n, g.giu, kq = bai(t), dem(), threading.Event(), []
    ds = [threading.Thread(target=lambda m=m: kq.append(m.post('dv/web/dua', id=i, viec='dang'))) for m in (a, ql)]
    ds[0].start()
    het = time.time() + 10
    while not g.goi[-1][0] == 'POST' and time.time() < het:
        time.sleep(.01)
    t0 = time.time()
    r = t.s2.post('dv/bai', ten='Người khác vẫn lưu được', kenh='fb')
    ok('chờ website thì người khác vẫn lưu được', r[0] == 200 and time.time() - t0 < 3, r)
    ds[1].start()
    ds[1].join(10)
    ko('hai người bấm cùng lúc: người sau được báo', kq[0], 409, 'đang được gửi')
    ko('đang gửi thì không mở lại được', ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Sửa lại giúp'), 409, 'đang được gửi')
    g.giu.set()
    ds[0].join(20)
    g.giu = None
    ok('hai người bấm cùng lúc: ra một bài', kq[1][0] == 200 and dem() == n + 1, kq)


def _hen(t, g, ok, ko):
    ql, a = t.ql, t.s1
    i = bai(t, gio='')
    ko('chưa có giờ thì không hẹn', a.post('dv/web/dua', id=i, viec='hen'), 409, 'giờ')
    i = bai(t, ngay=-1)
    ko('giờ đã qua', a.post('dv/web/dua', id=i, viec='hen'), 409, 'đã qua')
    i = bai(t, gio='06:30', ngay=2)
    r = a.post('dv/web/dua', id=i, viec='hen')
    w = max(g.bai.values(), key=lambda b: b['id'])
    ok('06:30 giờ Việt Nam thành 23:30 hôm trước giờ quốc tế', r[0] == 200 and r[1]['tt'] == 'hen' and w['status'] == 'future' and w['date_gmt'] == ng(1) + 'T23:30:00' and not any('date' in v[3] for v in g.goi), (r, w['date_gmt']))
    ok('hẹn xong vẫn ở Đã lên lịch', mot(t, i)['bai']['tt'] == 4 and mot(t, i)['nut'] == ['hen', 'dang', 'go', 'doc_lai'], mot(t, i)['nut'])
    ko('đang hẹn giờ thì phải gỡ trước khi mở lại', ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Sửa lại giúp'), 409, 'Gỡ')
    ko('đang hẹn giờ thì không bỏ bài', ql.post('dv/bai/bo', id=i), 409, 'Gỡ')
    a.post('dv/bai/ngay', id=i, ngay=ng(3))
    ok('dời ngày ở CRM thì nhắc hẹn lại', 'khác giờ đã hẹn' in mot(t, i)['web']['nhac'])
    ok('hẹn lại thì website nhận giờ mới', a.post('dv/web/dua', id=i, viec='hen')[0] == 200 and w['date_gmt'] == ng(2) + 'T23:30:00' and not mot(t, i)['web']['nhac'])
    r = a.post('dv/web/doc-lai', id=i)
    ok('đọc lại khi chưa tới giờ', r == (200, {'tt': 'hen', 'link': r[1]['link'], 'nhac': ''}), r)
    w['status'], w['date_gmt'] = 'publish', dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    r = a.post('dv/web/doc-lai', id=i)
    ok('WordPress đã tự đăng: CRM sang Đã đăng', r[1]['tt'] == 'dang' and mot(t, i)['bai']['tt'] == 5 and r[1]['link'] == f"https://{MAY}/{w['slug']}/", r)
    g.hong = {('GET', '/wp-json/wp/v2/posts'): 503}
    ko('đọc lại lúc website sập', a.post('dv/web/doc-lai', id=i), 400)
    ok('đọc lại hỏng không biến bài thành lỗi', mot(t, i)['web']['tt'] == 'dang')
    g.hong = {}
    i = bai(t, ngay=2)
    a.post('dv/web/dua', id=i, viec='hen')
    ok('gỡ bài hẹn giờ rồi mới mở lại được', ql.post('dv/web/dua', id=i, viec='go')[1]['tt'] == 'go' and ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Sửa lại giúp')[0] == 200)


def _sua_tay(t, g, ok, ko):
    a, i = t.s1, bai(t)
    tay = bai(t)
    a.post('dv/bai/buoc', id=tay, viec='dang', link='https://web-gia.example/dang-tay/')
    ok('bài đã đăng tay thì không có nút đưa lên nữa', mot(t, tay)['nut'] == [] and a.post('dv/web/dua', id=tay, viec='dang')[0] == 403)
    a.post('dv/web/dua', id=i, viec='nhap')
    w = max(g.bai.values(), key=lambda b: b['id'])
    w['content'] += '<p>Thêm ảnh bằng tay</p>'
    ko('bài bị sửa tay trong WordPress thì hỏi trước khi đè', a.post('dv/web/dua', id=i, viec='dang'), 409, 'sửa tay')
    ok('chưa xác nhận thì phần sửa tay còn nguyên, bài chưa đăng', 'bằng tay' in w['content'] and w['status'] == 'draft')
    ok('xác nhận rồi thì thay bằng bản đã duyệt', a.post('dv/web/dua', id=i, viec='dang', van_gui=True)[1]['tt'] == 'dang' and 'bằng tay' not in w['content'])
    n = len(g.bai)
    del g.bai[w['id']]
    g.bai[0] = dict(w, id=0, slug='giu-cho', content='', status='trash')  # giữ số đếm mã bài của website giả
    ok('bài bị xóa hẳn trên website thì nói rõ', a.post('dv/web/doc-lai', id=i)[1]['tt'] == 'go' and 'không còn' in mot(t, i)['web']['nhac'])
    ok('đưa lên lại tạo đúng một bài mới', a.post('dv/web/dua', id=i, viec='dang')[0] == 200 and len(g.bai) == n + 1)
    # đổi website: mã bài cũ không được dùng ở website mới
    t.sql("UPDATE dv_web SET trang='https://web-cu.example' WHERE bai_id=?", i)
    n = len(g.goi)
    ko('bài của website nối trước đây thì không đụng', a.post('dv/web/dua', id=i, viec='dang'), 409, 'trước đây')
    ok('không gọi sang website mới bằng mã bài cũ', len(g.goi) == n and mot(t, i)['nut'] == [])


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
