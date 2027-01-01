"""Màn Website, tiếp dv_web_soat.py: gói nén bẩn, địa chỉ hỏng, chuyên mục, sửa tay trong WordPress, mã trong ô SEO, tải nặng."""
import threading
import time
import zlib

from kiem.dich_vu import sua_khai
from kiem.dv_web import bai, duyet_bai
from kiem.dv_web_soat import _kiem_lai, _mo, _moi
from kiem.wp_gia import KHOA, MAY, TK, Gia


def kiem(t):
    ok, g = t.ok, Gia()

    def ko(ten, kq, ma, chu=''):
        ok(ten, kq[0] == ma and chu in kq[1].get('loi', '') and kq[1].get('loi'), kq)
    try:
        _doc_nen(ok)
        _nho_diem(ok)
        _mo(t, g)
        assert t.ql.post('dv/web/noi', dia_chi='https://' + MAY, tai_khoan=TK, khoa=KHOA, mat_khau=t.mk)[0] == 200
        _chuyen_muc(t, g, ok)
        _sua_tay(t, g, ok, ko)
        _ma_seo(t, g, ok, ko)
        _hong_trang(t, g, ok)
        _tai(t, g, ok, ko)
    finally:
        g.tat()


# ---------- 3, 4. Website trả dữ liệu hỏng ----------
class _R:
    """Câu trả lời giả cho wordpress._doc."""
    length = None

    def __init__(self, goi, nen='gzip'):
        self.goi, self.nen, self.doc = iter(goi), nen, 0

    def getheader(self, k):
        return self.nen

    def read1(self, n):
        k = next(self.goi, b'')
        self.doc += len(k)
        return k


def _doc_nen(ok):
    from crm.nguon import wordpress as W
    gz = lambda b, m=31: (c := zlib.compressobj(9, zlib.DEFLATED, m)).compress(b) + c.flush()  # noqa: E731
    het, rac = time.monotonic() + 60, b'\0' * 65536
    r = _R([gz(b'<html>')] + [rac] * 1000)
    ok('gói nén đã hết thì không đọc rác phía sau', W._doc(r, 3_000_000, het) == (b'<html>', False) and r.doc < 200, r.doc)
    r = _R([gz(b'')[:10]] + [b'\0\0\0\xff\xff' * 13107] * 1000)  # khối rỗng: nhận mãi mà không ra chữ nào
    ok('gói nén rỗng kéo dài vẫn bị cắt theo byte nhận về', W._doc(r, 1_000_000, het)[1] and r.doc < 1_200_000, r.doc)
    r = _R([gz(b'a' * 50_000_000)])
    d = W._doc(r, 1_000_000, het)
    ok('gói nhỏ bung to vẫn cắt đúng trần', d == (b'a' * 1_000_000, True), (len(d[0]), d[1]))
    ok('gói nén thường đọc đủ', W._doc(_R([gz(b'xin chao')[:7], gz(b'xin chao')[7:]]), 100, het) == (b'xin chao', False))
    try:
        W._doc(_R([gz(b'xin chao' * 99)[:-9]]), 9999, het)
        ok('gói nén cụt thì báo đứt', False)
    except W.Hong:
        ok('gói nén cụt thì báo đứt', True)
    ok('địa chỉ viết hỏng không làm văng lỗi', W.noi_dai('https://a.example/', 'https://[loi/x.jpg') == '' and W.noi_dai('https://a.example/b/', '../c') == 'https://a.example/c')
    goc = W._goi
    W._goi = lambda u, *a, **k: dict(ma=302, dau={'Location': 'https://[x/'}, than=b'', ms=1, cc='')
    try:
        W.tai('https://a.example/')
        ok('chuyển hướng tới địa chỉ hỏng thì báo không tải được', False)
    except W.Hong:
        ok('chuyển hướng tới địa chỉ hỏng thì báo không tải được', True)
    finally:
        W._goi = goc


def _nho_diem(ok):
    from crm import dv_web_doc as D
    b, dem, goc = dict(ten='a', nd='b', tieu_de='', mo_ta='', tu_khoa=''), [], D.C.cham
    D.C.cham = lambda *a: dem.append(1) or goc(*a)
    try:
        kq = [D._cham(v, cam, d) for v, cam, d in ((b, ['x'], ''), (b, ['x'], ''), (b | dict(nd='c'), ['x'], ''), (b, ['y'], ''), (b, ['x'], 'https://a.example'))]
    finally:
        D.C.cham = goc
        D._diem.clear()
    ok('điểm nhớ theo chữ của bài, câu cấm, website; chỉ tính lại khi một thứ đổi', len(dem) == 4 and kq[0] == kq[1], (dem, kq))


def _hong_trang(t, g, ok):
    cu = g.trang['/']
    g.trang['/'] = cu.replace('</body>', '<img src="https://[loi/x.jpg"></body>')
    t.ql.post('dv/web/do')
    het = time.time() + 40
    while (d := t.ql.get('dv/web/do')[1])['dang'] and time.time() < het:
        time.sleep(.1)
    g.trang['/'] = cu
    ok('một ảnh địa chỉ hỏng không làm mất cả lượt đo', not d['loi'] and d['moi'] and len(d['moi']['trang']) == 3, d)


# ---------- 6, 7, 8. Đúng thứ đã duyệt ----------
def _sua_lai(t, i, **web):
    """Mở lại, sửa phần website, duyệt lại."""
    kq = [t.ql.post('dv/bai/buoc', id=i, viec='mo_lai', nd='Sửa phần website')[0], t.s1.post('dv/web/bai', id=i, **web)[0], t.s1.post('dv/bai/buoc', id=i, viec='gui')[0], duyet_bai(t, i)[0]]
    assert kq == [200] * 4, kq


def _chuyen_muc(t, g, ok):
    i = bai(t)
    t.s1.post('dv/web/dua', id=i, viec='dang')
    w = _moi(g)
    ok('chuyên mục đã chọn được gửi sang', w['categories'] == [3])
    _sua_lai(t, i, chuyen_muc=[])
    r = t.s1.post('dv/web/dua', id=i, viec='dang')
    ok('bỏ hết chuyên mục thì bài về chuyên mục mặc định của website', r[0] == 200 and w['categories'] == [1] and not r[1]['nhac'], (r, w['categories']))
    w['categories'] = [1, 9]
    t.s1.post('dv/web/dua', id=i, viec='dang')
    ok('CRM không chọn thì không đụng chuyên mục người khác chọn trong WordPress', w['categories'] == [1, 9])
    _sua_lai(t, i, chuyen_muc=[3])
    t.s1.post('dv/web/dua', id=i, viec='dang')
    _sua_lai(t, i, chuyen_muc=[])
    t.sql("UPDATE dv_web SET cm_goc='[]' WHERE bai_id=?", i)
    r = t.s1.post('dv/web/dua', id=i, viec='dang')
    ok('không biết chuyên mục mặc định thì nói rõ bài còn ở chỗ cũ', r[0] == 200 and 'chuyên mục cũ' in r[1]['nhac'] and w['categories'] == [3], r)


def _sua_tay(t, g, ok, ko):
    for o, moi in (('title', 'Tiêu đề sửa tay'), ('excerpt', 'Mô tả sửa tay'), ('slug', 'duong-dan-sua-tay'), ('content', '')):
        i = bai(t)
        t.s1.post('dv/web/dua', id=i, viec='dang')
        w = _moi(g)
        ok(f'chưa ai sửa thì không báo nhầm: {o}', not _kiem_lai(t, i)[1]['nhac'])
        w[o] = moi
        r = _kiem_lai(t, i)
        ok(f'Kiểm lại thấy sửa tay: {o}', any(c in r[1]['nhac'] for c in ('sửa tay', 'khác bản đã duyệt')), r)
        ko(f'đưa lại thì hỏi trước khi đè: {o}', t.s1.post('dv/web/dua', id=i, viec='dang'), 409, 'sửa tay')
        ok(f'chưa xác nhận thì phần sửa tay còn nguyên: {o}', w[o] == moi and t.s1.post('dv/web/dua', id=i, viec='dang', van_gui=True)[0] == 200 and w[o] != moi)


def _ma_seo(t, g, ok, ko):
    i = bai(t, duyet=False)
    for o in ('tieu_de', 'mo_ta', 'tu_khoa'):
        for xau in ('<b>x', 'a > b', '%customfield(khoa_rieng)%', '%date(Y m d)%', '%sitename%', 'x %term_title% y'):
            ko(f'mã trong ô SEO bị chặn: {o} {xau}', t.s1.post('dv/web/bai', id=i, **{o: xau}), 400, 'dấu')
    ok('phần trăm viết bình thường vẫn nhận', t.s1.post('dv/web/bai', id=i, mo_ta='Giảm từ 50% tới 70%, còn 100%')[0] == 200)
    i = bai(t, ten='Bảo dưỡng [gallery ids="1"] & <b>cầu trục</b>', mo_ta='Xem [contact-form] ngay')
    t.s1.post('dv/web/dua', id=i, viec='nhap')
    w = _moi(g)
    ok('ngoặc vuông ở tiêu đề, mô tả không thành mã ngắn', '[' not in w['title'] + w['excerpt'] and '&#91;gallery ids="1"&#93; &amp; &lt;b&gt;' in w['title'] and '&#91;contact-form&#93;' in w['excerpt'], (w['title'], w['excerpt']))
    i = bai(t)
    t.sql("UPDATE dv_bai SET ngay='0001-01-01',gio='00:30' WHERE id=?", i)
    ko('ngày gõ nhầm năm 1: báo giờ đã qua, không văng lỗi', t.s1.post('dv/web/dua', id=i, viec='hen'), 409, 'đã qua')
    ok('và màn bài vẫn mở', t.ql.get('dv/web/bai', id=i)[0] == 200)


# ---------- 9. Tải ----------
def _tai(t, g, ok, ko):
    ql = t.ql
    for j in range(60):
        t.sql('INSERT INTO dv_bai(ten,kenh,nd,tt,viet_id,boi,created,updated) VALUES(?,?,?,4,?,?,?,?)', f'Bài dài {j}', 'web', (f'Câu {j} này nói về cầu trục. ' * 800)[:20000], t.id1, t.id1, 'x', 'x')
    for j in range(300):
        t.sql("INSERT INTO dv_tri(loai,ten,updated) VALUES('cam',?,'x')", f'cụm cấm số {j}')
    d = ql.get('dv/web/ds', moi_trang=100)[1]
    ok('danh sách tối đa 50 dòng mỗi trang', len(d['ds']) == d['moi'] == 50, d['moi'])
    t0 = time.time()
    d2 = ql.get('dv/web/ds', moi_trang=50)[1]
    giay = time.time() - t0
    ok('mở lại danh sách không chấm lại từ đầu', d2 == d and giay < 1, giay)
    i = d['ds'][0]['id']
    diem = lambda: next(b['diem']['dat'] for b in ql.get('dv/web/ds', moi_trang=50)[1]['ds'] if b['id'] == i)  # noqa: E731
    truoc = diem()
    t.sql("UPDATE dv_bai SET nd=nd||' cụm cấm số 7' WHERE id=?", i)
    sau = diem()
    t.sql("UPDATE dv_tri SET bo=1 WHERE ten='cụm cấm số 7'")
    ok('sửa bài, sửa danh sách câu cấm thì điểm đổi ngay', (sau, diem()) == (truoc - 1, truoc), (truoc, sau))
    ql.post('dv/web/noi', dia_chi='https://' + MAY, tai_khoan=TK, khoa=KHOA, mat_khau=t.mk)
    g.hong, n, kq = {('GET', '/wp-json/wp/v2/categories'): 503}, g.dem('GET', 'wp/v2/categories'), []
    ds = [threading.Thread(target=lambda: kq.append(t.s1.get('dv/web/chuyen-muc'))) for _ in range(12)]
    [h.start() for h in ds]
    [h.join(30) for h in ds]
    g.hong = {}
    ok('website sập, mười hai người mở chuyên mục: gọi ra một lần, ai cũng được báo', g.dem('GET', 'wp/v2/categories') == n + 1 and len(kq) == 12 and all(r[0] == 400 and r[1]['loi'] for r in kq), (g.dem('GET', 'wp/v2/categories') - n, kq[:2]))
    ql.post('dv/web/noi', dia_chi='https://' + MAY, tai_khoan=TK, khoa=KHOA, mat_khau=t.mk)
    ok('nối lại thì hỏi lại ngay', len(t.s1.get('dv/web/chuyen-muc')[1]['ds']) == 1)
    i = bai(t)
    t.ql.post('dv/web/dua', id=i, viec='nhap')
    r = [_kiem_lai(t, i, ql)[0] for _ in range(21)]
    ok('Kiểm lại quá 20 lần một phút thì báo chờ', r == [200] * 20 + [429], r)



kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
