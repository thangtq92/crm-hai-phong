"""Màn Website, tám lỗi soát ra ngày 02/01/2027: chèn mã qua chữ thay thế, đăng trùng khi lượt cũ quá giờ, tải ảnh trùng khi địa chỉ ảnh lạ, ghi ảnh từ dữ liệu mẫu, báo nhầm bài vừa gỡ, tệp ảnh không dọn, sai số ảnh, chữ quá giờ hẹn."""
import glob
import json
import os
import shutil
import subprocess
import threading
import time
from html.parser import HTMLParser

from crm import core, dv_web_anh_len as AL, dv_web_chu as C
from kiem.dich_vu import sua_khai
from kiem.dv_web import bai, duyet_bai, mot
from kiem.dv_web_anh import anh, bai_anh, sua, tai
from kiem.dv_web_hen import NHIP, _cot, _doi, _noi, _toi_gio
from kiem.dv_web_soat import _moi
from kiem.wp_gia import MAY, Gia

O_DUOC = {'a': {'href'}, 'img': {'src', 'alt'}}
DOC = '[x](https://e.example/onload=document.title=String.fromCharCode(88)//)'


def kiem(t):
    ok, g = t.ok, Gia()
    try:
        t.mo_lai(CRM_DU_AN=t.du_an, HP_NS_KIEM='1', WP_GIA=str(g.cong), HP_NHIP_NEN=str(NHIP))
        assert _noi(t)[0] == 200
        for f in (_chen_ma, _trung_bai, _cho_khoa, _dia_chi_anh, _kho_mau, _vua_go, _so_anh, _chu_hen, _don_tep):
            f(t, g, ok)
    finally:
        g.tat()


def _la(h):
    """Các thẻ, thuộc tính ngoài những thứ CRM tự sinh."""
    ra = []

    class P(HTMLParser):
        def handle_starttag(self, ten, o):
            la = {k for k, _ in o} - O_DUOC.get(ten, set())
            ra.extend([(ten, sorted(la))] if la or ten in ('script', 'iframe', 'svg') else [])
    P().feed(h)
    return ra


def _html(nd, kho):
    try:
        return C.sang_html(nd, kho)
    except (RecursionError, IndexError):
        return '<script>hỏng giữa chừng'


def _chen_ma(t, g, ok):
    a, ma = t.s1, 'a' * 24
    for ten, alt in (('trỏ sang link', '\x011\x02'), ('trỏ về chính nó', '\x010\x02'), ('kèm chữ', 'Ảnh \x011\x02 \x7f"><script>')):
        for nd in (f'![](anh:{ma}) {DOC}', f'{DOC} ![](anh:{ma})', f'- ![](anh:{ma}) {DOC}', f'| a | b |\n|---|---|\n| ![](anh:{ma}) | {DOC} |', f'[![](anh:{ma})](https://e.example/onload=1//) {DOC}'):
            h = _html(nd, {ma: ('https://web.example/a.jpg', alt)})
            ok(f'chữ thay thế {ten} không thành thẻ: {nd[:12]}', not _la(h) and '\x01' not in h and h.count('<img ') == 1, h)
    h = _html(f'https://e.example/![x](anh:{ma}) và [y](https://e.example/![x](anh:{ma}))', {ma: ('https://web.example/a.jpg', 'onload=1')})
    ok('ảnh dán sát địa chỉ không lọt vào trong thuộc tính', not _la(h) and 'href="https://e.example/<' not in h, h)
    for nd in ('\x010\x02 ' + DOC, f'[\x010\x02]({DOC[4:]}', '**\x010\x02** ' + DOC, f'![\x011\x02](anh:{ma}) {DOC}'):
        h = _html(nd, {ma: ('https://web.example/a.jpg', '')})
        ok(f'ký tự giữ chỗ gõ thẳng trong chữ bài: {nd[:6]!r}', not _la(h) and h.count('<a ') == 1, h)
    # từ màn hình tới website, kể cả chữ thay thế đã lưu từ trước
    i, (m,) = bai_anh(t, (11,), duyet=False)
    sua(a, i, 'alt', m, alt='\x011\x02 Cầu\x07 trục')
    ok('lưu chữ thay thế thì bỏ ký tự điều khiển', t.sql('SELECT alt FROM dv_web_anh WHERE bai_id=?', i) == [('1 Cầu trục',)], t.sql('SELECT alt FROM dv_web_anh WHERE bai_id=?', i))
    t.sql('UPDATE dv_web_anh SET alt=? WHERE bai_id=?', '\x011\x02', i)
    t.sql("UPDATE dv_bai SET ten='Tên \x010\x02 bài',nd=replace(nd,?,?) WHERE id=?", f'(anh:{m})', f'(anh:{m}) {DOC}', i)
    t.sql("UPDATE dv_web SET mo_ta='Mô \x010\x02 tả' WHERE bai_id=?", i)
    a.post('dv/bai/buoc', id=i, viec='gui')
    duyet_bai(t, i)
    r = a.post('dv/web/dua', id=i, viec='dang')
    w = _moi(g) if g.bai else {}
    ok('bài lên website không có thuộc tính lạ', r[0] == 200 and not _la(w['content']) and not _la(mot(t, i)['html']), (r, w.get('content')))
    ok('tiêu đề, mô tả, chữ ở kho Media không còn ký tự điều khiển', not any(c < ' ' for c in w.get('title', '\0') + w['excerpt'] + ''.join(x['alt_text'] for x in g.media.values())), w)
    t.sql('UPDATE dv_bai SET bo=1')
    i, (m,) = bai_anh(t, (12,), duyet=False)
    sua(a, i, 'alt', m, alt='<img src=x onerror=alert(1)> Cầu & trục')
    a.post('dv/bai/buoc', id=i, viec='gui')
    duyet_bai(t, i)
    r, sau = a.post('dv/web/dua', id=i, viec='dang'), max(g.media.values(), key=lambda x: x['id'])
    ok('tên ảnh ở kho Media được thoát HTML, chữ thay thế giữ nguyên', r[0] == 200 and '<' not in sau['title'] and '&lt;img' in sau['title'] and sau['alt_text'].startswith('<img'), (r, sau))
    t.sql('UPDATE dv_bai SET bo=1')


def _trung_bai(t, g, ok):
    """Lượt đầu kẹt ở ảnh quá giờ giữ chỗ, người dùng bấm lại: chỉ một bài trên website."""
    a = t.s1
    i, _ = bai_anh(t, (21,))
    n, g.giu, kq = len(g.bai), threading.Event(), []
    lam = lambda: kq.append(t.ql.post('dv/web/dua', id=i, viec='nhap'))  # noqa: E731
    h1, h2 = threading.Thread(target=lam), threading.Thread(target=lam)
    h1.start()
    dang = lambda so: _doi(lambda: sum(v[0] == 'POST' and v[1].endswith('/media') for v in g.goi) >= so)  # noqa: E731
    dang(1 + sum(v[0] == 'POST' and v[1].endswith('/media') for v in g.goi[:-1]))
    _doi(lambda: g.goi[-1][0] == 'POST')
    t.sql('UPDATE dv_web SET chay=1 WHERE bai_id=?', i)  # như thể đã quá ba phút
    h2.start()
    _doi(lambda: t.sql('SELECT chay FROM dv_web WHERE bai_id=?', i)[0][0] > 1)
    time.sleep(.5)
    g.giu.set()
    h1.join(60), h2.join(60)
    g.giu = None
    t.sql('UPDATE dv_web_media SET gui=1 WHERE media_id IS NULL')
    r = a.post('dv/web/dua', id=i, viec='nhap')
    ok('lượt cũ quá giờ, lượt mới chạy tiếp: một bài, một ảnh', r[0] == 200 and len(g.bai) == n + 1 and len({m['tep'] for m in g.media.values()}) == len(g.media), (kq, r, len(g.bai) - n))
    ok('lượt cũ bị dừng và nói rõ', any(k[0] == 409 and 'lượt khác' in k[1]['loi'] for k in kq), kq)
    # bài hiện ra trên website trong lúc đang đưa ảnh
    i, _ = bai_anh(t, (22,))
    ma = t.sql('SELECT ma FROM dv_web WHERE bai_id=?', i)[0][0]
    n, goc = len(g.bai), g.api

    def api(cach, p, q, than, ai):
        if cach == 'POST' and p == 'wp/v2/media':
            goc('POST', 'wp/v2/posts', {}, dict(slug=ma, status='draft', title='', content=ma), ai)
        return goc(cach, p, q, than, ai)
    g.api = api
    r = a.post('dv/web/dua', id=i, viec='nhap')
    g.api = goc
    ok('bài đã được tạo trong lúc đưa ảnh: tìm lại, không tạo bài hai', r[0] in (200, 409) and len(g.bai) == n + 1, (r, len(g.bai) - n))
    t.sql('UPDATE dv_bai SET bo=1')


def _cho_khoa(t, g, ok):
    """Chờ tới lượt đưa ảnh có hạn, và gia hạn lượt trước mỗi ảnh."""
    goc, kq, dem = (AL.TONG, AL._mot), [], []

    def lam(cho):
        try:
            kq.append(AL.len_het(dict(dia_chi='https://a.example'), ['x', 'y'], dict(x='', y=''), lambda m: {}, lambda m, o: None, *cho))
        except (core.Loi, TypeError) as e:
            kq.append(e)
    them = (lambda: dem.append(1),) if AL.len_het.__code__.co_argcount == 6 else ()
    AL._mot = lambda *k: dict(media_id=1, link='')
    try:
        lam(them)
        ok('gia hạn lượt trước mỗi ảnh', len(dem) >= 2, dem)
        AL.TONG = .3
        with AL._khoa:
            h = threading.Thread(target=lam, args=(them,), daemon=True)
            h.start()
            h.join(5)
            ok('chờ bài khác đưa ảnh quá hạn thì dừng, nói rõ', not h.is_alive() and getattr(kq[-1], 'code', 0) == 409 and 'chưa được gửi' in kq[-1].msg, kq)
        h.join(5)
    finally:
        AL.TONG, AL._mot = goc


def _dia_chi_anh(t, g, ok):
    a, goc = t.s1, g.api_media

    def dat(src):
        def api(cach, p, q, than):
            ma, d = goc(cach, p, q, than)
            doi = lambda x: x | dict(source_url=src) if isinstance(x, dict) and 'source_url' in x else x  # noqa: E731
            return ma, [doi(x) for x in d] if isinstance(d, list) else doi(d)
        g.api_media = api
    i, _ = bai_anh(t, (31,))
    n = len(g.media)
    dat('/wp-content/uploads/a.jpg')
    r = a.post('dv/web/dua', id=i, viec='nhap')
    ok('địa chỉ ảnh viết tắt thì ghép đủ', r[0] == 200 and f'src="https://{MAY}/wp-content/uploads/a.jpg"' in _moi(g)['content'], r)
    ok('đưa lại thì không tải lại', a.post('dv/web/dua', id=i, viec='nhap')[0] == 200 and len(g.media) == n + 1, len(g.media) - n)
    for src in (f'https://{MAY}:8443/a.jpg', 'javascript:alert(1)', 'https://[x/', ''):
        i, _ = bai_anh(t, (32 + len(src),))
        n, b = len(g.media), len(g.bai)
        dat(src)
        kq = [a.post('dv/web/dua', id=i, viec='nhap')]
        for _ in range(2):
            t.sql('UPDATE dv_web_media SET gui=1 WHERE gui>0')
            kq.append(a.post('dv/web/dua', id=i, viec='nhap'))
        ok(f'địa chỉ ảnh không dùng được, bấm ba lần: {src[:20]!r}', len(g.media) == n + 1 and len(g.bai) == b and all(k[0] == 400 and 'địa chỉ ảnh' in k[1]['loi'] for k in kq), (kq, len(g.media) - n))
    g.api_media = goc
    ok('website sửa xong thì đi tiếp, không tải lại', a.post('dv/web/dua', id=i, viec='nhap')[0] == 200 and len(g.media) == n + 1)
    t.sql('UPDATE dv_bai SET bo=1')


def _kho_mau(t, g, ok):
    i, (m,) = bai_anh(t, (41,), duyet=False)
    t.ql.post('dv/mau')
    dem = lambda: sorted(glob.glob(os.path.join(t.tmp.name, 'anh', 'bai-web', '*')))  # noqa: E731
    n = dem()
    for p, k in (('/api/dv/web/anh?id=1', dict(raw=anh(42))), ('/api/dv/web/anh/sua', dict(data=dict(id=i, viec='bo', ma=m)))):
        r = t.ql.goi('POST', p, *k.values(), dau={'X-Mau': '1'}) if 'data' in k else t.ql.goi('POST', p, dau={'X-Mau': '1', 'Content-Type': 'application/octet-stream'}, **k)
        ok(f'đang xem mẫu thì không ghi ảnh: {p[:20]}', r[0] == 403 and 'dữ liệu mẫu' in r[1]['loi'], r)
    r = t.ql.goi('POST', '/api/dv/web/bo-cu', dict(id=i, mat_khau='sai'), dau={'X-Mau': '1'})
    ok('đang xem mẫu mà bỏ theo dõi thì báo rõ, không lỗi 500', r[0] == 403 and 'dữ liệu mẫu' in r[1]['loi'], r)
    ok('không sinh tệp, ảnh thật còn nguyên', dem() == n and len(mot(t, i)['anh']['ds']) == 1)
    t.sql('UPDATE dv_bai SET bo=1')


def _vua_go(t, g, ok):
    """Một nhịp nhặt hai bài; trong lúc hỏi bài đầu thì bài sau được gỡ."""
    ds = []
    for _ in range(2):
        ds.append(bai(t, ngay=2))
        t.s1.post('dv/web/dua', id=ds[-1], viec='hen')
    wp = [t.sql('SELECT wp_id FROM dv_web WHERE bai_id=?', i)[0][0] for i in ds]
    goc, da = g.api, []

    def api(cach, p, *k):
        if cach == 'GET' and p == f'wp/v2/posts/{wp[0]}' and not da:
            da.append(1)
            da.append(t.ql.post('dv/web/dua', id=ds[1], viec='go'))
        return goc(cach, p, *k)
    g.api = api
    t.sql(f"UPDATE dv_web SET hen='2026-01-01T00:00:00',hen_toi=bai_id WHERE bai_id IN({ds[0]},{ds[1]})")
    _doi(lambda: len(da) == 2 and _cot(t, ds[0])[0] == 1)
    time.sleep(NHIP * 3)
    g.api = goc
    ok('bài vừa gỡ thì không hỏi, không báo nhầm', len(da) == 2 and da[1][0] == 200 and _cot(t, ds[1]) == (0, '', 'go'), (da, _cot(t, ds[1])))
    t.sql('UPDATE dv_bai SET bo=1')


def _so_anh(t, g, ok):
    i = bai(t, duyet=False)
    m = [tai(t.s1, i, anh(c))[1]['ma'] for c in (51, 52)]
    sua(t.s1, i, 'chen', m[1], sau=1)
    t.s1.post('dv/bai/buoc', id=i, viec='gui')
    duyet_bai(t, i)
    g.hong = {('POST', '/wp-json/wp/v2/media'): 413}
    r = t.s1.post('dv/web/dua', id=i, viec='dang')
    g.hong = {}
    ok('ảnh 1 không dùng, ảnh 2 bị từ chối: báo ảnh số 2 như trên màn', r[0] == 400 and r[1]['loi'].startswith('Ảnh số 2'), r)
    t.sql('UPDATE dv_bai SET bo=1')


def _chu_hen(t, g, ok):
    i = bai(t, ngay=2)
    t.s1.post('dv/web/dua', id=i, viec='hen')
    truoc = mot(t, i)
    _toi_gio(t, g, i)
    sau = mot(t, i)
    js = open(os.path.join(core.ROOT, 'web', 'js', 'dv-web-bai.js'), encoding='utf-8').read()
    ham = js[js.index('const tinhTrang = '):js.index('const than = ')]
    chay = f"const fmt={{gio:String}},ngayGio=()=>'GIO',Mk={{TT_BAI:[]}},Wb={{mien:String}};{ham};console.log(JSON.stringify({json.dumps([truoc, sau])}.map(tinhTrang)))"
    if not shutil.which('node'):
        return ok('máy này không có node nên bỏ qua phần chữ trên màn', True)
    r = subprocess.run(['node', '-'], input=chay, capture_output=True, text=True, encoding='utf-8', timeout=60)
    kq = json.loads(r.stdout or '[[],[]]')
    ok('chưa tới giờ: nói sẽ tự đăng. Quá giờ: không nói nữa', 'sẽ tự đăng' in str(kq[0]) and kq[1] and 'sẽ tự đăng' not in str(kq[1]) and 'đã qua' in kq[1][2], (kq, r.stderr[-400:]))
    t.sql('UPDATE dv_bai SET bo=1')


def _don_tep(t, g, ok):
    i, (dung, moi_bo, cu_bo) = bai_anh(t, (61, 62, 63), duyet=False)
    sua(t.s1, i, 'bo', moi_bo)
    sua(t.s1, i, 'bo', cu_bo)
    d = os.path.join(t.tmp.name, 'anh', 'bai-web')
    cu = time.time() - 30 * 86400
    for ten in ('abc.tam', 'ghi-chu.txt'):
        open(os.path.join(d, ten), 'wb').close()
    for ten in (dung, cu_bo, 'abc.tam', 'ghi-chu.txt'):
        os.utime(os.path.join(d, ten), (cu, cu))
    co = lambda ten: os.path.exists(os.path.join(d, ten))  # noqa: E731
    t.mo_lai(CRM_DU_AN=t.du_an, HP_NS_KIEM='1', WP_GIA=str(g.cong), HP_NHIP_NEN=str(NHIP))
    ok('ảnh đã bỏ từ lâu được dọn khỏi đĩa, cả tệp ghi dở', _doi(lambda: not co(cu_bo) and not co('abc.tam'), 5))
    ok('ảnh đang dùng, ảnh vừa bỏ, tệp lạ thì giữ', co(dung) and co(moi_bo) and co('ghi-chu.txt'))
    cho = lambda ten: os.path.exists(os.path.join(d, 'cho-xoa', ten))  # noqa: E731
    ok('ảnh dọn nằm ở thư mục chờ xóa, hạn tính từ lúc chuyển', cho(cu_bo) and not cho(dung) and time.time() - os.path.getmtime(os.path.join(d, 'cho-xoa', cu_bo)) < 600)
    ok('ảnh đã dọn thì thêm lại được', tai(t.s1, i, anh(63))[1]['ma'] == cu_bo and co(cu_bo))
    with open(os.path.join(d, 'cho-xoa', cu_bo), 'wb') as f:
        f.write(b'hong')

    def lai():
        t.mo_lai(CRM_DU_AN=t.du_an, HP_NS_KIEM='1', WP_GIA=str(g.cong), HP_NHIP_NEN=str(NHIP))
    lai()
    ok('ảnh thêm lại thì bỏ bản đang chờ xóa, không đè bản đang dùng', _doi(lambda: not cho(cu_bo), 5) and os.path.getsize(os.path.join(d, cu_bo)) == len(anh(63)))
    # khôi phục dữ liệu cũ: bài lại cần ảnh đang chờ xóa
    os.replace(os.path.join(d, dung), os.path.join(d, 'cho-xoa', dung))
    r = t.s1.goi('GET', f'/api/dv/web/anh?id={i}&ma={dung}')
    ok('bài cần ảnh đang chờ xóa thì đọc được ngay và ảnh về chỗ cũ', r[0] == 200 and co(dung) and not cho(dung), r[0])
    os.replace(os.path.join(d, dung), os.path.join(d, 'cho-xoa', dung))
    qua = 'e' * 24
    for ten in (dung, qua):
        open(os.path.join(d, 'cho-xoa', ten), 'ab').close()
        os.utime(os.path.join(d, 'cho-xoa', ten), (cu - 86400, cu - 86400))
    lai()
    ok('chờ đủ 30 ngày mới xóa, ảnh bài còn giữ thì đưa về chứ không xóa', _doi(lambda: not cho(qua) and co(dung), 5) and not cho(dung))
    # dữ liệu trống: không đụng tệp nào
    t.sql('DELETE FROM dv_web_anh')
    os.utime(os.path.join(d, dung), (cu, cu))
    lai()
    time.sleep(NHIP * 4 + 1)
    ok('dữ liệu trống thì không dọn ảnh nào', co(dung) and not cho(dung))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
