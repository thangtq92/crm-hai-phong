"""Màn Website: ảnh đại diện và ảnh trong bài tự lên kho Media của WordPress. Duyệt gồm cả ảnh, không tải trùng, mất mạng giữa chừng thì tìm lại, thiếu ảnh thì không đăng."""
import glob
import json
import os
import struct
import threading
import time
import zlib

from kiem.dich_vu import sua_khai
from kiem.dv_web import bai, duyet_bai, mot
from kiem.dv_web_soat import _mo, _moi
from kiem.wp_gia import KHOA, MAY, TK, Gia

MEDIA = '/wp-json/wp/v2/media'


def anh(mau):
    """PNG thật 2x2, mỗi màu một dấu khác nhau."""
    k = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))  # noqa: E731
    return b'\x89PNG\r\n\x1a\n' + k(b'IHDR', struct.pack('>IIBBBBB', 2, 2, 8, 2, 0, 0, 0)) + k(b'IDAT', zlib.compress((b'\0' + bytes((mau, mau, 9)) * 2) * 2)) + k(b'IEND', b'')


def tai(m, i, d):
    return m.goi('POST', f'/api/dv/web/anh?id={i}', raw=d, dau={'Content-Type': 'application/octet-stream'})


def sua(m, i, viec, ma=None, **k):
    return m.post('dv/web/anh/sua', id=i, viec=viec, ma=ma, **k)


def bai_anh(t, mau, chen=True, duyet=True, **k):
    """Bài có mỗi màu một ảnh, ảnh thứ n đặt dưới tiêu đề thứ nhất. -> (mã bài, [mã ảnh])"""
    i = bai(t, duyet=False, **k)
    ma = [tai(t.s1, i, anh(c))[1]['ma'] for c in mau]
    for m in ma if chen else ():
        assert sua(t.s1, i, 'chen', m, sau=1)[0] == 200
    if duyet:
        t.s1.post('dv/bai/buoc', id=i, viec='gui')
        assert duyet_bai(t, i)[0] == 200
    return i, ma


def kiem(t):
    ok, g = t.ok, Gia()

    def ko(ten, kq, ma, chu=''):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and chu in kq[1].get('loi', '') and kq[1].get('loi'), kq)
    try:
        _mo(t, g)
        assert t.ql.post('dv/web/noi', dia_chi='https://' + MAY, tai_khoan=TK, khoa=KHOA, mat_khau=t.mk)[0] == 200
        _them(t, g, ok, ko)
        _len(t, g, ok, ko)
        _mat_mang(t, g, ok, ko)
        _hong(t, g, ok, ko)
        _dai_dien(t, g, ok, ko)
    finally:
        g.tat()


def _them(t, g, ok, ko):
    a, b, ql = t.s1, t.s2, t.ql
    i, n = bai(t, duyet=False), len(g.goi)
    ok('chưa đăng nhập thì không thêm, không xem, không sửa được ảnh', tai(t.la, i, anh(1))[0] == 401 and t.la.get('dv/web/anh', id=i, ma='a' * 24)[0] == 401 and sua(t.la, i, 'bo', 'x')[0] == 401)
    ko('người khác không thêm được ảnh vào bài không thấy', tai(b, i, anh(1)), 404)
    for ten, d in (('SVG', b'<svg xmlns="http://www.w3.org/2000/svg"><script>1</script></svg>'), ('HTML đổi tên', b'<html>'), ('GIF', b'GIF89a' + b'0' * 50), ('rỗng', b'')):
        ko('không nhận tệp không phải ảnh: ' + ten, tai(a, i, d), 400, 'JPG')
    ko('ảnh cụt', tai(a, i, anh(1)[:14]), 400, 'hỏng')
    ko('ảnh quá nặng', tai(a, i, anh(1) + b'0' * 5_000_000), 400, '5 MB')
    r = tai(a, i, anh(1))
    ma = r[1].get('ma')
    ok('thêm được ảnh, gửi lại thì không thành hai', r[0] == 200 and tai(a, i, anh(1))[1] == dict(ma=ma, da_co=True) and len(mot(t, i)['anh']['ds']) == 1, r)
    ok('xem được ảnh của bài mình, người khác thì không', a.get('dv/web/anh', id=i, ma=ma) == (200, anh(1)) and b.get('dv/web/anh', id=i, ma=ma)[0] == 404)
    i2 = bai(t, duyet=False)
    ok('ảnh của bài này không xem, không dùng được ở bài khác', a.get('dv/web/anh', id=i2, ma=ma)[0] == 404 and sua(a, i2, 'chen', ma)[0] == 404 and sua(a, i2, 'dai_dien', ma)[0] == 404)
    ko('người khác không sửa được ảnh', sua(b, i, 'bo', ma), 404)
    for xau in ('../../bi-mat.json', ['x'], None, 7):
        ok(f'mã ảnh lạ: {xau}', a.get('dv/web/anh', id=i, ma=xau)[0] == 404 and sua(a, i, 'bo', xau)[0] == 404)
    ko('việc lạ', sua(a, i, 'xoa', ma), 400)
    ko('chữ thay thế quá dài', sua(a, i, 'alt', ma, alt='x' * 201), 400, '200')
    ok('đặt vào sau đoạn đầu, đặt lại chỗ khác thì vẫn một chỗ', sua(a, i, 'chen', ma)[0] == 200 and sua(a, i, 'chen', ma, sau=1)[0] == 200 and mot(t, i)['bai']['nd'].count('anh:' + ma) == 1 and f'phải bảo dưỡng?\n\n![](anh:{ma})' in mot(t, i)['bai']['nd'], mot(t, i)['bai']['nd'])
    ok('ảnh có trong bản xem trước', f'<figure><img src="anh:{ma}"' in mot(t, i)['html'])
    for c in range(2, 21):
        tai(a, i, anh(c))
    ko('quá 20 ảnh', tai(a, i, anh(99)), 400, '20')
    ok('chép sang kênh khác thì không kéo theo chỗ đặt ảnh', a.post('dv/bai/nhan-ban', id=i, kenh=['fb'])[0] == 200 and 'anh:' not in t.sql("SELECT nd FROM dv_bai WHERE kenh='fb' ORDER BY id DESC LIMIT 1")[0][0])
    ok('bỏ ảnh thì chỗ đặt cũng hết', sua(a, i, 'bo', ma)[0] == 200 and 'anh:' not in mot(t, i)['bai']['nd'] and len(mot(t, i)['anh']['ds']) == 19)
    # ảnh nằm trong dấu duyệt
    i, (m1, m2) = bai_anh(t, (31, 32), duyet=False)
    a.post('dv/bai/buoc', id=i, viec='gui')
    for ten, kq in (('thêm', tai(a, i, anh(33))), ('thay chữ', sua(a, i, 'alt', m1, alt='x')), ('đổi đại diện', sua(ql, i, 'dai_dien', m2)), ('bỏ', sua(ql, i, 'bo', m2))):
        ko('chờ duyệt thì khóa cả ảnh: ' + ten, kq, 409, 'Rút về')
    dau = ql.get('dv/bai/mot', id=i)[1]['dau']
    for ten, cau in (('đổi chữ', "UPDATE dv_web_anh SET alt=alt||'x' WHERE bai_id=?"), ('đổi đại diện', f"UPDATE dv_web SET dai_dien='{m2}' WHERE bai_id=?"), ('mất một ảnh', f"DELETE FROM dv_web_anh WHERE ma='{m2}' AND bai_id=?")):
        t.sql(cau, i)
        moi = ql.get('dv/bai/mot', id=i)[1]['dau']
        ok('dấu duyệt đổi theo ảnh: ' + ten, moi != dau)
        ko('duyệt từ màn cũ bị chặn: ' + ten, duyet_bai(t, i, dau=dau), 409, 'đọc bản mới')
        dau = moi
    i, (m1, _) = bai_anh(t, (31, 32))
    t.sql('UPDATE dv_web_anh SET ma=? WHERE bai_id=? AND ma=?', 'b' * 24, i, m1)
    ko('đổi ảnh sau khi duyệt thì không đăng', a.post('dv/web/dua', id=i, viec='dang'), 409, 'đổi sau khi duyệt')
    i, (m1,) = bai_anh(t, (34,), duyet=False)
    t.sql('DELETE FROM dv_web_anh WHERE bai_id=?', i)
    a.post('dv/bai/buoc', id=i, viec='gui')
    duyet_bai(t, i)
    ko('chữ trỏ tới ảnh không thuộc bài thì không đăng, nói rõ', a.post('dv/web/dua', id=i, viec='dang'), 409, 'Ảnh đặt trong bài')
    ok('danh sách chấm khớp với ngăn bài', next(b['diem'] for b in ql.get('dv/web/ds', moi_trang=50)[1]['ds'] if b['id'] == i) == {k: mot(t, i)['cham'][k] for k in ('dat', 'tong')})
    ok('tất cả phép trên chưa gọi ra ngoài lần nào', len(g.goi) == n, g.goi[n:])
    t.sql('UPDATE dv_bai SET bo=1')


def _len(t, g, ok, ko):
    a = t.s1
    i, (m1, m2) = bai_anh(t, (41, 42), duyet=False)
    sua(a, i, 'alt', m1, alt='Thợ "kiểm" <cáp>')
    tai(a, i, anh(43))  # có trong bài mà không dùng tới
    nd = mot(t, i)['bai']['nd']
    a.post('dv/bai', id=i, ten='Bài có ảnh', kenh='web', nd=nd + '\n![Nhìn từ xa](https://noi-khac.example/a.jpg)', viet_id=t.id1, ngay=mot(t, i)['bai']['ngay'], gio='09:00')
    a.post('dv/bai/buoc', id=i, viec='gui')
    duyet_bai(t, i)
    r = a.post('dv/web/dua', id=i, viec='dang', ma_gui='a1')
    w = _moi(g)
    dd = next(x['ma'] for x in mot(t, i)['anh']['ds'] if x['dai_dien'])
    ok('đăng bài có ảnh: đúng hai ảnh lên, ảnh không dùng thì không gửi', r[0] == 200 and r[1]['tt'] == 'dang' and {m['tep'] for m in g.media.values()} == {anh(41), anh(42)}, (r, list(g.media)))
    ok('ảnh đại diện là ảnh đầu tiên trong chữ', dd == m2 and g.media[w['featured_media']]['tep'] == anh(42), (dd, w['featured_media']))
    ok('ảnh trong bài trỏ về website, chữ thay thế đúng và đã thoát', all(f'src="https://{MAY}/wp-content/uploads/crm-{m}.jpg"' in w['content'] for m in (m1, m2)) and 'alt="Thợ &quot;kiểm&quot; &lt;cáp&gt;"' in w['content'] and 'anh:' not in w['content'], w['content'])
    ok('kho Media nhận đúng kiểu, chữ thay thế, mã riêng', all(m['kieu'] == 'image/png' and m['slug'] in m['ten'] and m['description'] == m['slug'] for m in g.media.values()) and {m['alt_text'] for m in g.media.values()} == {'', 'Thợ "kiểm" <cáp>'})
    ok('ảnh dán bằng link thì không tải về, có nói', 'dán bằng link' in r[1]['nhac'] and {v[5] for v in g.goi} == {MAY}, r)
    n = g.dem('POST', 'wp/v2/media')
    ok('cập nhật bài thì không tải lại ảnh', a.post('dv/web/dua', id=i, viec='dang')[0] == 200 and g.dem('POST', 'wp/v2/media') == n and not a.post('dv/web/doc-lai', id=i)[1]['nhac'])
    i2, _ = bai_anh(t, (41,))
    ok('bài khác dùng cùng ảnh thì dùng lại', a.post('dv/web/dua', id=i2, viec='nhap')[0] == 200 and g.dem('POST', 'wp/v2/media') == n and 'crm-' + m1 in _moi(g)['content'])
    del g.media[next(k for k, m in g.media.items() if m['slug'] == 'crm-' + m1)]
    g.media[1] = dict(next(iter(g.media.values())), id=1, slug='giu-cho', description='')
    ok('ảnh bị xóa khỏi kho Media thì tải lại đúng ảnh đó', a.post('dv/web/dua', id=i2, viec='nhap')[0] == 200 and g.dem('POST', 'wp/v2/media') == n + 1 and any(m['slug'] == 'crm-' + m1 for m in g.media.values()))
    t.sql('UPDATE dv_bai SET bo=1')


def _cho(t, ma):
    t.sql('UPDATE dv_web_media SET gui=1 WHERE ma=?', ma)


def _mat_mang(t, g, ok, ko):
    a = t.s1
    dem = lambda: (len(g.media), len(g.bai))  # noqa: E731
    i, (m,) = bai_anh(t, (51,))
    n, g.hong = dem(), {('POST', MEDIA): 'dut'}
    r = a.post('dv/web/dua', id=i, viec='dang')
    ok('mất câu trả lời lúc tải ảnh, hỏi lại thấy thì đi tiếp, một ảnh', r[0] == 200 and r[1]['tt'] == 'dang' and dem() == (n[0] + 1, n[1] + 1), (r, dem(), n))
    # mất mạng hẳn ngay sau khi website nhận ảnh
    i, (m,) = bai_anh(t, (52,))
    n, goc = dem(), g.api

    def api(cach, p, *k):
        kq = goc(cach, p, *k)
        if cach == 'POST' and p == 'wp/v2/media':
            g.hong = {('GET', MEDIA): 503, ('POST', MEDIA): 'dut'}
        return kq
    g.api, g.hong = api, {('POST', MEDIA): 'dut'}
    r = a.post('dv/web/dua', id=i, viec='dang')
    g.api, g.hong = goc, {}
    ko('mất mạng hẳn lúc tải ảnh: nói rõ bài chưa gửi', r, 409, 'Bài chưa được gửi')
    ok('ảnh có trên website, bài thì chưa', dem() == (n[0] + 1, n[1]) and t.sql('SELECT media_id FROM dv_web_media WHERE ma=?', m) == [(None,)] and t.sql('SELECT y_dinh FROM dv_web WHERE bai_id=?', i) == [('',)])
    ko('bấm lại ngay thì phải chờ', a.post('dv/web/dua', id=i, viec='dang'), 409, 'Chờ')
    ok('chờ thì chưa gửi gì', dem() == (n[0] + 1, n[1]))
    _cho(t, m)
    r = a.post('dv/web/dua', id=i, viec='dang')
    ok('lượt sau tìm lại đúng ảnh cũ, không có bản hai', r[0] == 200 and dem() == (n[0] + 1, n[1] + 1) and g.media[_moi(g)['featured_media']]['slug'] == 'crm-' + m, (r, dem(), n))
    # lệnh không tới nơi
    i, (m,) = bai_anh(t, (53,))
    n, g.hong = dem(), {('POST', MEDIA): 'dut_truoc'}
    ko('ảnh chưa tới nơi: cũng nói chưa rõ', a.post('dv/web/dua', id=i, viec='dang'), 409, 'Chờ')
    g.hong = {}
    _cho(t, m)
    ok('lượt sau tải lại, một ảnh', a.post('dv/web/dua', id=i, viec='dang')[0] == 200 and dem() == (n[0] + 1, n[1] + 1))
    # lúc bài còn lệnh chưa rõ kết quả mà bấm lại và hỏng ở ảnh thì ý định cũ vẫn giữ
    i, (m,) = bai_anh(t, (54,))
    t.sql("UPDATE dv_web SET y_dinh=? WHERE bai_id=?", f'hen https://{MAY}', i)
    g.hong = {('POST', MEDIA): 403}
    a.post('dv/web/dua', id=i, viec='dang')
    g.hong = {}
    ok('hỏng ở ảnh không xóa ý định của lượt trước', t.sql('SELECT y_dinh FROM dv_web WHERE bai_id=?', i) == [(f'hen https://{MAY}',)])
    # mất câu trả lời ở lệnh đăng bài có ảnh: Kiểm lại không tưởng nhầm là sửa tay
    from kiem.dv_web_soat import _dut, _kiem_lai
    i, (m,) = bai_anh(t, (55,))
    _dut(t, g, i, 'dang')
    r = _kiem_lai(t, i)
    ok('bài có ảnh mất câu trả lời: Kiểm lại ra đúng, không báo nhầm sửa tay', r[0] == 200 and r[1]['tt'] == 'dang' and not r[1]['nhac'], r)
    ok('và cập nhật tiếp không bị hỏi oan', a.post('dv/web/dua', id=i, viec='dang')[0] == 200)
    # chờ mạng không giữ khóa ghi; hai bài chung một ảnh gửi cùng lúc
    i, (m,) = bai_anh(t, (56,))
    i2, _ = bai_anh(t, (56,))
    n, g.giu, kq = dem(), threading.Event(), []
    ds = [threading.Thread(target=lambda j=j: kq.append(t.ql.post('dv/web/dua', id=j, viec='nhap'))) for j in (i, i2)]
    [h.start() for h in ds]
    het = time.time() + 10
    while g.goi[-1][:2] != ('POST', MEDIA) and time.time() < het:
        time.sleep(.01)
    t0 = time.time()
    r = t.s2.post('dv/bai', ten='Vẫn lưu được', kenh='fb')
    ok('đang tải ảnh thì người khác vẫn lưu được', r[0] == 200 and time.time() - t0 < 3, r)
    g.giu.set()
    [h.join(30) for h in ds]
    g.giu = None
    ok('hai bài chung một ảnh gửi cùng lúc: một ảnh', [r[0] for r in kq] == [200, 200] and dem() == (n[0] + 1, n[1] + 2), (kq, dem(), n))


def _hong(t, g, ok, ko):
    a = t.s1
    i, (m1, m2) = bai_anh(t, (61, 62))
    n = len(g.bai)
    goc, lan = g.api, []

    def api(cach, p, *k):
        if cach == 'POST' and p == 'wp/v2/media':
            lan.append(1)
            if len(lan) == 2:
                return 413, {'code': 'x'}
        return goc(cach, p, *k)
    g.api = api
    r = a.post('dv/web/dua', id=i, viec='dang')
    g.api = goc
    ko('ảnh gửi thứ hai bị từ chối: nói đúng số ảnh trên màn, vì sao', r, 400, 'Ảnh số 1')  # ảnh 2 đứng trước trong chữ nên gửi trước
    ok('một ảnh hỏng thì bài không lên', len(g.bai) == n and 'nặng hơn' in r[1]['loi'] and mot(t, i)['web']['tt'] == 'loi' and mot(t, i)['bai']['tt'] == 4, r)
    k = g.dem('POST', 'wp/v2/media')
    ok('làm lại được ngay, ảnh đã lên không tải lại', a.post('dv/web/dua', id=i, viec='dang')[0] == 200 and g.dem('POST', 'wp/v2/media') == k + 1 and len(g.bai) == n + 1)
    i, (m,) = bai_anh(t, (63,))
    f = next(p for p in glob.glob(os.path.join(t.tmp.name, '**', 'bai-web', m), recursive=True))
    for ten, d, chu in (('bị thay bằng ảnh khác', anh(64), 'thay đổi'), ('không còn là ảnh', b'<html>', 'JPG')):
        with open(f, 'wb') as v:
            v.write(d)
        k = g.dem('POST', 'wp/v2/')
        ko('tệp ảnh trên máy chủ ' + ten, a.post('dv/web/dua', id=i, viec='dang'), 400, chu)
        ok('chưa gửi gì: ' + ten, g.dem('POST', 'wp/v2/') == k)
    os.remove(f)
    ko('tệp ảnh bị mất', a.post('dv/web/dua', id=i, viec='dang'), 404, 'Bài chưa được gửi')
    ok('ảnh hỏng rồi thì vẫn gỡ rối được: mở lại, bỏ ảnh', t.ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Thay ảnh khác')[0] == 200 and sua(a, i, 'bo', m)[0] == 200)
    i, _ = bai_anh(t, (65,))
    g.hong = {('POST', MEDIA): 'rac'}
    ok('website in chữ lạ trước câu trả lời ảnh vẫn ra một ảnh', (k := len(g.media)) and a.post('dv/web/dua', id=i, viec='dang')[0] == 200 and len(g.media) == k + 1)
    g.hong = {}


def _mo_sua(t, i, *viec):
    t.ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Đổi ảnh đại diện')
    for v, *k in viec:
        assert sua(t.s1, i, v, *k)[0] == 200, (v, k)
    t.s1.post('dv/bai/buoc', id=i, viec='gui')
    assert duyet_bai(t, i)[0] == 200


def _dai_dien(t, g, ok, ko):
    a = t.s1
    i, (m1, m2) = bai_anh(t, (71, 72), chen=False, duyet=False)
    ok('chưa chọn thì ảnh thêm đầu tiên làm đại diện', [x['dai_dien'] for x in mot(t, i)['anh']['ds']] == [True, False] and mot(t, i)['anh']['tu_chon'])
    sua(a, i, 'dai_dien', m2)
    a.post('dv/bai/buoc', id=i, viec='gui')
    duyet_bai(t, i)
    a.post('dv/web/dua', id=i, viec='nhap')
    w = _moi(g)
    ok('chọn ảnh khác thì website theo', g.media[w['featured_media']]['slug'] == 'crm-' + m2 and not any(m['slug'] == 'crm-' + m1 for m in g.media.values()))
    _mo_sua(t, i, ('bo_dai_dien',))
    ok('bỏ ảnh đại diện thì website cũng bỏ', a.post('dv/web/dua', id=i, viec='nhap')[0] == 200 and w['featured_media'] == 0)
    _mo_sua(t, i, ('dai_dien', m2))
    t.s1.post('dv/web/dua', id=i, viec='nhap')
    w['featured_media'] = 500
    ko('người khác đổi ảnh đại diện trong WordPress: hỏi trước khi thay', a.post('dv/web/dua', id=i, viec='nhap'), 409, 'sửa tay')
    ok('Kiểm lại cũng nói', 'sửa tay' in a.post('dv/web/doc-lai', id=i)[1]['nhac'])
    ok('xác nhận rồi mới thay', w['featured_media'] == 500 and a.post('dv/web/dua', id=i, viec='nhap', van_gui=True)[0] == 200 and g.media[w['featured_media']]['slug'] == 'crm-' + m2)
    t.ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Đổi chữ thay thế')
    sua(a, i, 'alt', m2, alt='Chữ mới')
    a.post('dv/bai/buoc', id=i, viec='gui')
    duyet_bai(t, i)
    ok('đổi chữ thay thế thì ảnh đại diện trên website đổi theo', a.post('dv/web/dua', id=i, viec='nhap')[0] == 200 and g.media[w['featured_media']]['alt_text'] == 'Chữ mới')
    i = bai(t)
    a.post('dv/web/dua', id=i, viec='nhap')
    w = _moi(g)
    w['featured_media'] = 500
    ok('bài không có ảnh ở CRM: không đụng ảnh đặt tay trong WordPress', a.post('dv/web/dua', id=i, viec='dang')[0] == 200 and w['featured_media'] == 500 and 'featured_media' not in json.dumps([v[3] for v in g.goi[-4:] if isinstance(v[3], dict) and 'tep' not in v[3]]))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
