"""Màn Website: bài hẹn giờ tới giờ thì CRM tự hỏi lại website, và bỏ theo dõi bài ở website cũ khi đổi website."""
import datetime as dt
import os
import sqlite3
import subprocess
import sys
import tempfile
import time

from kiem.dich_vu import ng, sua_khai
from kiem.dv_web import bai, mot
from kiem.dv_web_anh import bai_anh
from kiem.dv_web_soat import P, _dut, _kiem_lai, _moi
from kiem.wp_gia import KHOA, MAY, TK, Gia

CU = 'https://web-cu.example'
NHIP = .2


def kiem(t):
    ok, g = t.ok, Gia()

    def ko(ten, kq, ma, chu=''):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and chu in kq[1].get('loi', '') and kq[1].get('loi'), kq)
    try:
        _nang_cap(t, ok)
        t.mo_lai(CRM_DU_AN=t.du_an, HP_NS_KIEM='1', WP_GIA=str(g.cong), HP_NHIP_NEN=str(NHIP))
        assert _noi(t)[0] == 200
        _tu_kiem(t, g, ok, ko)
        _mot_bai(t, g, ok, ko)
        _ca_lo(t, g, ok, ko)
    finally:
        g.tat()


def _noi(t):
    return t.ql.post('dv/web/noi', dia_chi='https://' + MAY, tai_khoan=TK, khoa=KHOA, mat_khau=t.mk)


def _nang_cap(t, ok):
    """Dữ liệu có từ trước: bảng dv_web thiếu cột mới thì được thêm cột, dòng cũ còn nguyên, dấu duyệt cũ vẫn khớp."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        f = os.path.join(d, 'cu.db')
        c = sqlite3.connect(f)
        c.executescript("""CREATE TABLE dv_web(bai_id INTEGER PRIMARY KEY, ma TEXT NOT NULL, tieu_de TEXT NOT NULL DEFAULT '', mo_ta TEXT NOT NULL DEFAULT '', duong_dan TEXT NOT NULL DEFAULT '', tu_khoa TEXT NOT NULL DEFAULT '', chuyen_muc TEXT NOT NULL DEFAULT '[]',
            dau_duyet TEXT NOT NULL DEFAULT '', trang TEXT NOT NULL DEFAULT '', wp_id INTEGER, tt TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', hen TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL DEFAULT '', loi TEXT NOT NULL DEFAULT '', nhac TEXT NOT NULL DEFAULT '',
            dau_web TEXT NOT NULL DEFAULT '', chay REAL NOT NULL DEFAULT 0, cho REAL NOT NULL DEFAULT 0, y_dinh TEXT NOT NULL DEFAULT '', cm_goc TEXT NOT NULL DEFAULT '[]', cm_gui TEXT NOT NULL DEFAULT '[]', updated TEXT NOT NULL DEFAULT '');
            INSERT INTO dv_web(bai_id,ma,tt,wp_id,trang) VALUES(7,'crmbaicu','hen',9,'https://a.example');""")
        c.close()
        ma = """import sys,json,hashlib; sys.path.insert(0, sys.argv[1]); from crm import core, dv_web as V; c=core.db()
w=V.o_web(c,7); b=dict(ten='a',nd='b'); cu=hashlib.sha256(json.dumps(['a','b','','','','',[]],ensure_ascii=False).encode()).hexdigest()
print(w['ma'],w['tt'],w['wp_id'],w['dai_dien']=='' and w['dd_gui']==w['hen_lan']==0 and w['hen_bao']==w['trang_cu']=='' and w['anh']==[], V.dau(b,w)==cu)"""
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))], env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': f}, capture_output=True, text=True, encoding='utf-8')
        ok('dữ liệu cũ nâng cấp đủ cột, bài duyệt từ trước không phải duyệt lại', r.stdout.split() == ['crmbaicu', 'hen', '9', 'True', 'True'], r.stdout + r.stderr[-800:])


# ---------- Tự kiểm bài hẹn giờ ----------
def _cot(t, i, cot='hen_lan,hen_bao,tt'):
    return t.sql(f'SELECT {cot} FROM dv_web WHERE bai_id=?', i)[0]


def _doi(dk, giay=10):
    het = time.time() + giay
    while not (kq := dk()) and time.time() < het:
        time.sleep(.05)
    return kq


def _toi_gio(t, g, i, phut=3, tt='', luc=''):
    """Lùi giờ hẹn về quá khứ ở cả hai bên, như thể thời gian vừa trôi qua. Trạng thái bên website (tt) phải đổi trước khi lùi giờ: nhịp nền chen vào giữa là bài kiểm hỏng oan."""
    gio = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=phut)).strftime('%Y-%m-%dT%H:%M:%S')
    w = _moi(g)
    w['date_gmt'] = gio
    if tt:
        w['status'] = tt
    if luc:
        t.sql('UPDATE dv_web SET luc=? WHERE bai_id=?', luc, i)
    t.sql('UPDATE dv_web SET hen=? WHERE bai_id=?', gio, i)
    return w


def _lan_nua(t, i):
    """Tới lượt hỏi kế tiếp ngay."""
    lan = _cot(t, i)[0]
    t.sql('UPDATE dv_web SET hen_toi=0 WHERE bai_id=?', i)
    return _doi(lambda: _cot(t, i)[0] > lan and t.sql('SELECT chay FROM dv_web WHERE bai_id=?', i)[0][0] == 0)


def _chuong(t, m):
    """Chuông dự án của một người: các bài quá giờ hẹn."""
    ma = "import sys,json; sys.path.insert(0, sys.argv[1]); from crm import core, dv_noi_bo as N; c=core.db(); print(json.dumps([[v['ai'],v['ids'],v['duong']] for v in N.tin(c)['tin'] if v['khoa']=='dv_web_hen']))"
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))], env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path, 'HP_NS_KIEM': '1'}, capture_output=True, text=True, encoding='utf-8')
    import json
    return [v for v in json.loads(r.stdout or 'null') or ['HỎNG ' + r.stderr[-500:]] if m in v[0]] if r.returncode or r.stdout.strip() != '[]' else []


def _tu_kiem(t, g, ok, ko):
    a = t.s1
    i = bai(t, ngay=2)
    a.post('dv/web/dua', id=i, viec='hen')
    n = len(g.goi)
    time.sleep(NHIP * 4)
    ok('chưa tới giờ thì không hỏi website', len(g.goi) == n and mot(t, i)['hen_tu']['lan'] == 0)
    w = _toi_gio(t, g, i, tt='publish', luc='2020-01-01 00:00:00')
    ok('tới giờ, website đã đăng: bài tự sang Đã đăng', _doi(lambda: mot(t, i)['bai']['tt'] == 5), mot(t, i))
    ok('giờ trên màn là giờ CRM biết bài đã lên, không phải giờ bấm Hẹn đăng', not _cot(t, i, 'luc')[0].startswith('2020'), _cot(t, i, 'luc'))
    m = t.ql.get('dv/bai/mot', id=i)[1]
    ok('có link, nhật ký ghi Hệ thống, không báo chuông', m['link'] == f"https://{MAY}/{w['slug']}/" and m['lich_su'][0]['user_id'] is None and m['lich_su'][0]['viec'] == 'Đã đăng' and not _chuong(t, t.id1), m['lich_su'][:2])
    # website chưa chịu đăng: hỏi thưa dần, tới lần ba thì báo, tới trần thì thôi
    i = bai(t, ngay=2)
    a.post('dv/web/dua', id=i, viec='hen')
    _toi_gio(t, g, i)
    _doi(lambda: _cot(t, i)[0] == 1)
    cach = [_cot(t, i, 'hen_toi')[0] - time.time()]
    n = g.dem('GET', 'wp/v2/posts')
    time.sleep(NHIP * 5)
    ok('chưa tới lượt kế thì không hỏi dồn', g.dem('GET', 'wp/v2/posts') == n and _cot(t, i) == (1, '', 'hen'), _cot(t, i))
    _lan_nua(t, i)
    cach.append(_cot(t, i, 'hen_toi')[0] - time.time())
    ok('hai lần đầu chưa báo ai', not _chuong(t, t.id1) and _cot(t, i) == (2, '', 'hen'))
    _lan_nua(t, i)
    cach.append(_cot(t, i, 'hen_toi')[0] - time.time())
    ok('mỗi lần cách xa hơn lần trước', cach == sorted(cach) and cach[0] > 60 and cach[2] > cach[0] * 3, cach)
    ok('lần thứ ba vẫn chưa lên thì báo người viết, kèm đường tới đúng bài', _doi(lambda: _cot(t, i)[1] == 'tre') and _chuong(t, t.id1) == [[[t.id1], [str(i)], f'#website?tab=bai&bai={i}']], (_cot(t, i), _chuong(t, t.id1)))
    ok('người không liên quan không bị báo', not _chuong(t, t.id2))
    g.hong = {('GET', P): 503}
    while _cot(t, i)[0] < 8 and _lan_nua(t, i):
        pass
    ok('website sập thì vẫn tính lần, bài không thành lỗi', _cot(t, i) == (8, 'hong', 'hen') and mot(t, i)['web']['tt'] == 'hen', _cot(t, i))
    g.hong, n = {}, g.dem('GET', 'wp/v2/posts')
    t.sql('UPDATE dv_web SET hen_toi=0 WHERE bai_id=?', i)
    time.sleep(NHIP * 5)
    ok('đủ tám lần thì thôi hỏi', g.dem('GET', 'wp/v2/posts') == n)
    ok('nút Kiểm lại vẫn dùng được', (r := _kiem_lai(t, i)[1])['tt'] == 'hen' and 'qua giờ hẹn' in r['nhac'])
    ok('đăng xong thì hết báo', a.post('dv/web/dua', id=i, viec='dang')[1]['tt'] == 'dang' and not _chuong(t, t.id1) and mot(t, i)['hen_tu'] is None, mot(t, i)['hen_tu'])
    # bài bị chuyển về nháp trong WordPress trước giờ
    i = bai(t, ngay=2)
    a.post('dv/web/dua', id=i, viec='hen')
    _toi_gio(t, g, i, tt='draft')
    ok('bài không còn được hẹn thì báo ngay', _doi(lambda: _cot(t, i)[1] == 'mat') and _chuong(t, t.id1), _cot(t, i))
    ok('hẹn lại thì đếm lại từ đầu, hết báo', a.post('dv/web/dua', id=i, viec='hen')[0] == 200 and _cot(t, i) == (0, '', 'hen') and not _chuong(t, t.id1), _cot(t, i))
    t.ql.post('dv/web/dua', id=i, viec='go')
    # lệnh hẹn mất câu trả lời, tới giờ thì tự làm rõ
    i = bai(t, ngay=2)
    _dut(t, g, i, 'hen')
    t.sql('UPDATE dv_web SET cho=0 WHERE bai_id=?', i)
    _toi_gio(t, g, i, tt='publish')
    ok('lệnh hẹn mất câu trả lời: tới giờ tự tìm ra bài đã đăng', _doi(lambda: mot(t, i)['bai']['tt'] == 5) and _cot(t, i, 'y_dinh,loi') == ('', ''), mot(t, i)['web'])
    # nhân viên thấy tình trạng nhưng không can thiệp được số lần
    i = bai(t, ngay=2)
    a.post('dv/web/dua', id=i, viec='hen')
    t.sql("UPDATE dv_web SET trang=? WHERE bai_id=?", CU, i)
    _toi_gio(t, g, i)
    n = len(g.goi)
    time.sleep(NHIP * 5)
    ok('bài của website cũ thì không hỏi nhầm website mới', len(g.goi) == n and _cot(t, i)[0] == 0)
    t.sql('UPDATE dv_bai SET bo=1')


# ---------- Bỏ theo dõi ở website cũ ----------
def _sang_cu(t, i, y=''):
    """Như thể bài được đưa lên lúc còn nối website cũ."""
    t.sql('UPDATE dv_web SET trang=?,y_dinh=? WHERE bai_id=?', CU, y and f'{y} {CU}', i)


def _mot_bai(t, g, ok, ko):
    a, ql = t.s1, t.ql
    i, (ma,) = bai_anh(t, (81,))
    a.post('dv/web/dua', id=i, viec='dang')
    ok('bài ở website đang nối thì không có nút bỏ theo dõi', mot(t, i)['cu'] is None and ql.get('dv/web')[1]['cu'] == [])
    ko('và máy chủ cũng không cho', ql.post('dv/web/bo-cu', id=i, mat_khau=t.mk), 409, 'không gắn')
    _sang_cu(t, i)
    t.sql('UPDATE dv_web_media SET trang=?', CU)
    ok('Chủ thấy bài gắn website nào, người khác thì không', mot(t, i)['cu'] == dict(dia_chi=CU, chua_ro=False, hen=False) and mot(t, i, a)['cu'] is None and a.get('dv/web')[1]['cu'] == [])
    truoc, n = _cot(t, i, '*'), len(g.goi)
    for ten, m, k, ma_loi in (('nhân viên', a, dict(mat_khau=t.mk), 403), ('nhân viên tự khai là Chủ', a, dict(mat_khau=t.mk, chu=True), 403), ('chưa đăng nhập', t.la, dict(mat_khau=t.mk), 401), ('Chủ sai mật khẩu', ql, dict(mat_khau='sai'), 400), ('Chủ thiếu mật khẩu', ql, {}, 400)):
        for dich in (dict(id=i), dict(trang=CU)):
            ko(f'{ten} bị chặn: {list(dich)[0]}', m.post('dv/web/bo-cu', **dich, **k), ma_loi)
    ok('bị chặn thì bài còn nguyên', _cot(t, i, '*') == truoc)
    so = t.sql("SELECT COUNT(*) FROM dv_bai WHERE tt=5 AND dang_ngay=?", ng(0))[0][0]
    r = ql.post('dv/web/bo-cu', id=i, mat_khau=t.mk)
    m = mot(t, i)
    ok('bỏ theo dõi: bài về chưa đưa lên, không gọi ra ngoài', r[0] == 200 and r[1]['so'] == 1 and 'giữ nguyên' in r[1]['chu'] and m['web']['tt'] == '' and m['cu'] is None and len(g.goi) == n, (r, m['web']))
    ok('ngày đã đăng thật không mất khỏi báo cáo', m['bai']['tt'] == 5 and t.sql("SELECT COUNT(*) FROM dv_bai WHERE tt=5 AND dang_ngay=?", ng(0))[0][0] == so)
    ok('bài nằm ở Chờ đưa lên, có nút đưa lên', i in [b['id'] for b in ql.get('dv/web/ds', tt='cho')[1]['ds']] and m['nut'] == ['nhap', 'dang'], m['nut'])
    ok('có nhật ký chung và nhật ký của bài', CU in str(t.sql("SELECT chi_tiet FROM nhat_ky WHERE viec='Bỏ theo dõi ở website cũ'")) and ql.get('dv/bai/mot', id=i)[1]['lich_su'][0]['viec'] == 'Bỏ theo dõi ở website cũ')
    dem, so_anh = len(g.bai), g.dem('POST', 'wp/v2/media')
    cu = _moi(g)
    cu.update(slug='bai-cu', content='bài của website cũ')  # website mới không biết bài cũ
    for x in g.media.values():
        x.update(slug='cu', description='')
    r = a.post('dv/web/dua', id=i, viec='dang')
    ok('đưa lên website mới thành bài mới, ảnh tải lại ở website mới', r[0] == 200 and r[1]['tt'] == 'dang' and len(g.bai) == dem + 1 and g.dem('POST', 'wp/v2/media') == so_anh + 1 and cu['content'] == 'bài của website cũ', r)
    ok('link ở CRM đổi sang bài mới, hết dính website cũ', ql.get('dv/bai/mot', id=i)[1]['link'] == r[1]['link'] and _cot(t, i, 'trang_cu') == ('',), r)
    # website mới chép nguyên từ website cũ: tìm ra bài, hỏi trước khi thay
    i = bai(t)
    a.post('dv/web/dua', id=i, viec='nhap')
    _sang_cu(t, i)
    ql.post('dv/web/bo-cu', id=i, mat_khau=t.mk)
    dem = len(g.bai)
    ko('website mới chép từ website cũ: nhận ra bài, hỏi trước', a.post('dv/web/dua', id=i, viec='dang'), 409, 'sửa tay')
    ok('đồng ý thì dùng lại bài đó, không thành hai', a.post('dv/web/dua', id=i, viec='dang', van_gui=True)[0] == 200 and len(g.bai) == dem)
    # lệnh chưa rõ kết quả ở website cũ
    i = bai(t, ngay=2)
    _dut(t, g, i, 'hen')
    _sang_cu(t, i, 'hen')
    ok('bài chưa rõ: hộp được báo trước là website cũ có thể đã có bài', mot(t, i)['cu'] == dict(dia_chi=CU, chua_ro=True, hen=True))
    ok('bài chưa rõ: trước đó không bỏ được bài, lời báo chỉ đúng lối ra', 'Bỏ theo dõi' in ql.post('dv/bai/bo', id=i)[1]['loi'])
    ok('bài chưa rõ vẫn bỏ theo dõi được, nhật ký ghi lại', ql.post('dv/web/bo-cu', id=i, mat_khau=t.mk)[0] == 200 and 'có thể đã có bài' in ql.get('dv/bai/mot', id=i)[1]['lich_su'][0]['nd'] and ql.post('dv/bai/bo', id=i)[0] == 200)


def _ca_lo(t, g, ok, ko):
    ql, a = t.ql, t.s1
    ds = [bai(t, ngay=2) for _ in range(4)]
    for j, i in enumerate(ds):
        a.post('dv/web/dua', id=i, viec='hen' if j == 1 else 'nhap')
        _sang_cu(t, i, 'dang' if j == 2 else '')
    o_moi = bai(t)
    a.post('dv/web/dua', id=o_moi, viec='nhap')
    t.sql('UPDATE dv_web SET trang=? WHERE bai_id=?', 'https://web-cu-hai.example', ds[3])
    cu = {c['dia_chi']: c for c in ql.get('dv/web')[1]['cu']}
    ok('đếm đúng từng website cũ', cu == {CU: dict(dia_chi=CU, so=3, chua_ro=1, hen=1), 'https://web-cu-hai.example': dict(dia_chi='https://web-cu-hai.example', so=1, chua_ro=0, hen=0)}, cu)
    for xau in ('https://' + MAY, 'https://khong-co.example', "x' OR 1=1--", ['x'], ''):
        ko(f'địa chỉ không phải website cũ: {xau}', ql.post('dv/web/bo-cu', trang=xau, mat_khau=t.mk), 409)
    t.sql('UPDATE dv_web SET chay=? WHERE bai_id=?', time.time() + 60, ds[0])
    r = ql.post('dv/web/bo-cu', trang=CU, mat_khau=t.mk)
    ok('bỏ cả lô, chừa bài đang gửi dở và nói rõ', r[0] == 200 and r[1]['so'] == 2 and 'đang gửi dở' in r[1]['chu'], r)
    ko('chỉ còn bài đang gửi thì báo chờ', ql.post('dv/web/bo-cu', trang=CU, mat_khau=t.mk), 409, 'Chờ')
    t.sql('UPDATE dv_web SET chay=0 WHERE bai_id=?', ds[0])
    ok('làm tiếp cho xong', ql.post('dv/web/bo-cu', trang=CU, mat_khau=t.mk)[1]['so'] == 1)
    ok('website cũ khác và website đang nối không bị đụng', _cot(t, ds[3], 'trang,tt') == ('https://web-cu-hai.example', 'nhap') and _cot(t, o_moi, 'trang,tt') == ('https://' + MAY, 'nhap'))
    ok('bài về đúng chỗ: phần cho Google và dấu duyệt còn nguyên', all(_cot(t, i, "trang,tt,y_dinh,wp_id,mo_ta<>'',dau_duyet<>''") == ('', '', '', None, 1, 1) for i in ds[:3]))
    ok('bỏ nối rồi thì không bỏ theo dõi được', ql.post('dv/web/bo', mat_khau=t.mk)[0] == 200 and ql.get('dv/web')[1]['cu'] == [] and ql.post('dv/web/bo-cu', id=ds[3], mat_khau=t.mk)[0] == 409)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
