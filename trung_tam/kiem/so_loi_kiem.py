"""Kiểm Sổ lỗi: che dữ liệu khách, gộp trùng, tái phát, giới hạn, quyền xem. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/so_loi_kiem.py"""
import contextlib
import importlib
import json
import logging
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
with May(8727) as m:
    # ---------- Phần ghi, không cần máy chủ ----------
    tam = tempfile.mkdtemp(prefix='so-loi-')
    os.environ['HP_DU_LIEU'] = tam
    from trung_tam import nen, so_loi  # noqa: E402
    importlib.reload(nen)
    so_loi = importlib.reload(so_loi)
    os.makedirs(os.path.join(tam, 'trung-tam'))
    os.makedirs(os.path.join(tam, 'mau'))
    c = so_loi.che("Khách 'Nguyễn Thị Mẫu' 0912 345 678, +84912345678, 0912.345.678 mau@vi-du.vn khóa EAAabc123xyz đơn #90114 \"12 Phố Mẫu\"")
    m.kt('che tên trong ngoặc, số điện thoại, email, khóa', not any(x in c for x in ('Mẫu', '345', '678', '@', 'abc123', '90114')), c)
    c = so_loi.che("invalid literal: '" + 'Nguyễn Mẫu ' * 600 + "'")
    m.kt('chữ quá dài bị cắt mất dấu đóng ngoặc vẫn che hết', 'Mẫu' not in c and c.startswith('invalid literal'), c)
    c = so_loi.che('khóa hpx_' + 'Ab-9_' * 9 + ' mật khẩu: MatMau9x, token=TokMau7y, api key = KeyMau5z')
    m.kt('che khóa CRM cấp, mật khẩu, token viết trần trong câu lỗi', not any(x in c for x in ('Ab-9', 'MatMau', 'TokMau', 'KeyMau')), c)
    m.kt('câu nói về mật khẩu, khóa mà không kèm giá trị thì giữ nguyên', so_loi.che('Mật khẩu chưa đúng, token đã hết hạn') == 'Mật khẩu chưa đúng, token đã hết hạn')
    m.kt('dấu nháy lẻ trong câu ngắn không bị che nhầm', so_loi.che("Can't find variable: tenKy") == "Can't find variable: tenKy")
    N, lot, giu = 'Nguyễn Mẫu', [], []

    def cau(ham):
        try:
            ham()
        except Exception as e:  # noqa: BLE001 - lấy đúng câu Python tự viết
            return str(e)
    for v in (f"a' {N} \" x", f'{N}\' "b', f"\\' {N} \" \\", f"dòng 1' \"\n{N}\n dòng 3", f"can't' {N} \"", f"b'{N}'\""):
        lot += [cau(lambda v=v: int(v)), cau(lambda v=v: {}[v]), cau(lambda v=v: [].index(v)), repr({'ten': v, 'ghi': [v, repr(v)]}), repr(repr(v)), f'Khách {v!r} và {v!r} không có']
    lot += [f'loi "dong 1\n{N}\ndong 3" xong', f"it's '{N}' isn't", f"o'{N} here", f"'a' {N} 'b'", f"'a'{N}'b'", f"'x' là {N}, 'y'", f'“{N}\n” `{N}\n`', f"'{N}\\' ho", '"' + 'x' * 3990 + f"' {N} \" {N}"]
    sai = [(v[:80], so_loi.che(v)) for v in lot if any(x in so_loi.che(v, 9999) for x in ('Nguy', 'Mẫu'))]
    m.kt('nháy đơn lẫn nháy kép, xuống dòng, repr lồng nhau vẫn che hết', len(lot) > 40 and not sai, sai[:4])
    giu = ["'NoneType' object has no attribute 'foo'", "unsupported operand type(s) for +: 'int' and 'NoneType'", "Cannot read properties of null (reading 'x')", 'no such column: abc', "can't open file"]
    m.kt('câu lỗi thường vẫn đọc được phần ngoài nháy', [so_loi.che(v) for v in giu] == ['‹…› object has no attribute ‹…›', 'unsupported operand type(s) for +: ‹…› and ‹…›', 'Cannot read properties of null (reading ‹…›)', *giu[3:]], [so_loi.che(v) for v in giu])
    JS = r"""const s = require('fs').readFileSync(0, 'utf8'), che = eval(s.match(/const che = (.*);\n/)[1]);
console.log(JSON.stringify([che("Unexpected token, '" + 'Nguyễn Mẫu '.repeat(600) + "'"), che("Can't find variable: tenKy"), che('')]));"""
    with open(os.path.join(GOC, 'loi', 'web', 'js', 'bao-loi.js'), 'rb') as f:  # gửi byte: gửi chữ thì Windows đổi xuống dòng, không còn là đúng tệp đang chạy
        r = subprocess.run(['node', '-e', JS], input=f.read(), capture_output=True, timeout=60)
    m.kt('trình duyệt cũng che chữ quá dài trước khi gửi', r.returncode == 0 and json.loads(r.stdout) == ['Unexpected token, ‹…›', "Can't find variable: tenKy", ''], (r.stdout + r.stderr[-300:]).decode('utf-8', 'replace'))
    man = {}
    for ten in os.listdir(os.path.join(GOC, 'trung_tam', 'web', 'js')):
        with open(os.path.join(GOC, 'trung_tam', 'web', 'js', ten), encoding='utf-8') as f:
            man[ten] = f.read()
    thieu = [t for t, s in man.items() if re.search(r'(?<![.\w])boDau\(', s) and 'boDau =' not in s or 'App.boDau(' in s and t != 'cai-dat-ht.js']  # App.boDau chỉ có trong gói thong-bao
    m.kt('màn nào gọi hàm bỏ dấu cũng có hàm đó', not thieu, thieu)
    m.kt('Lịch sử Golive: lọc lại không gắn chồng phần chia trang', 'else if (doi) doi(r); else doi = App.chiaTrang(' in man['golive.js'])
    m.kt('Sổ lỗi: trang vượt quá thì lùi về trang cuối', 'Math.min(+q.trang || 1, Math.ceil(d.ds.length / moi))' in man['so-loi.js'])
    nk = logging.getLogger('thu-so-loi')
    nk.propagate = False
    tay = so_loi.su_co.SoLoi(os.path.join(tam, 'mau'))
    nk.addHandler(tay)

    def hong(tien='0912345678'):
        raise KeyError(tien)

    def gay(n=1):
        for _ in range(n):
            try:
                hong()
            except KeyError:
                nk.exception('%s %s', 'GET', '/api/don')
    tep = os.path.join(tam, 'mau', 'su-co.jsonl')

    def dong():
        with open(tep, encoding='utf-8') as f:
            return f.read().splitlines()
    gay(50)
    m.kt('một lỗi dồn dập chỉ ghi một dòng', len(dong()) == 1, len(dong()))
    m.kt('tệp ghi không có số khách, có chỗ hỏng', '0912' not in dong()[0] and json.loads(dong()[0])['dau'][-1].endswith('hong') and json.loads(dong()[0])['noi'] == 'GET /api/don', dong()[0])
    db = so_loi.mo()
    so_loi.gom(db)
    m.kt('gom xong thì tệp biến mất', not os.path.exists(tep) and not os.path.exists(tep + '.doc'))
    tay.nho = {k: (0, b) for k, (_, b) in tay.nho.items()}
    gay()
    so_loi.gom(db)
    ds = so_loi.ds_loi(db)
    m.kt('gộp một lỗi, đủ 51 lần kể cả lần bị bỏ qua', len(ds) == 1 and ds[0]['lan'] == 51 and ds[0]['ma'] == 'mau', ds)
    so_loi.danh_dau(db, ds[0]['id'], 'da_sua', '3.99')
    db.execute("UPDATE su_co SET sua_luc='2020-01-01T00:00:00'")
    m.kt('sửa xong thì hết ở mục chưa sửa', so_loi.ds_loi(db) == [] and so_loi.ds_loi(db, 'da_sua')[0]['sua_ban'] == '3.99')
    tay.nho.clear()
    gay()
    so_loi.gom(db)
    m.kt('gặp lại sau khi sửa là tái phát', [d['tt'] for d in so_loi.ds_loi(db)] == ['tai_phat'], so_loi.ds_loi(db))
    d = dict(nguon='trinh-duyet', muc='loi', loai='TypeError', noi='Màn don', loi='x', dau=[], van='v', kem=dict(goi='cu'))
    for nguoi in (1, 2, 2):
        so_loi.ghi(db, 'mau', d, nguoi)
    t = next(x for x in so_loi.ds_loi(db) if x['loai'] == 'TypeError')
    m.kt('đếm số người gặp', (t['lan'], t['nguoi']) == (3, 2), t)
    so_loi.danh_dau(db, t['id'], 'da_sua', '3.99')
    db.execute("UPDATE su_co SET sua_luc='2020-01-01T00:00:00'")
    so_loi.ghi(db, 'mau', d, 1)
    m.kt('trang mở từ trước bản sửa thì chưa coi là tái phát', not any(x['loai'] == 'TypeError' for x in so_loi.ds_loi(db)))
    so_loi.ghi(db, 'mau', {**d, 'kem': dict(goi='moi')}, 1)
    m.kt('trang bản mới vẫn hỏng thì là tái phát', any(x['loai'] == 'TypeError' and x['tt'] == 'tai_phat' for x in so_loi.ds_loi(db)))
    with open(tep, 'w', encoding='utf-8') as f:
        f.write('rác\n[]\n{"lan":"x"}\n')
    so_loi.gom(db)
    m.kt('dòng hỏng trong tệp không làm dừng việc gom', not os.path.exists(tep))
    with open(tep, 'wb') as f:
        f.write(b'x' * (so_loi.su_co.TRAN + 1))
    tay.nho.clear()
    gay()
    m.kt('tệp quá trần thì thôi ghi', os.path.getsize(tep) == so_loi.su_co.TRAN + 1)
    tay.tep = os.path.join(tam, 'khong-co', 'x')
    tay.nho.clear()
    gay()
    m.kt('không ghi được thì phần mềm vẫn chạy tiếp', True)

    # ---------- Tự sửa: chỉ đóng lỗi khi kiểm được, còn lại xếp hàng chờ sửa mã ----------
    db.execute('DELETE FROM su_co')
    cu_luc, nay_luc = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time() - 3600)), nen.bay_gio()
    goc = dict(nguon='trinh-duyet', muc='loi', noi='Màn x', loi='', dau=[], luc=cu_luc, kem=dict(goi='g1'))
    so_loi.BAN = 'bancu000'
    mau = {'mang': dict(loai='TimeoutError', loi='signal timed out'), 'moi': dict(loai='Chậm', luc=nay_luc), 'nhieu': dict(loai='Chậm', lan=9), 'lech': dict(loai='ReferenceError', loi="Can't find variable: tenKy"),
           'thieu': dict(loai='ReferenceError', loi='khongHeCo is not defined'), 'ma': dict(loai='TypeError', loi='Cannot read properties of undefined'), 'canh': dict(nguon='may-chu', muc='canh-bao', loai='Cảnh báo', noi='Số quảng cáo: hỏng')}
    for k, v in mau.items():
        so_loi.ghi(db, 'mau', {**goc, **v, 'van': k})
    so_loi.BAN = 'banmoi00'
    ds = {next(k for k, v in mau.items() if v['loai'] == s['loai'] and v.get('loi', '') == s['loi'] and v.get('lan', 1) == s['lan']): s for s in so_loi.ds_loi(db)}
    goi_cu, tra = so_loi.du_an.goi, {}

    def goi_gia(ma, method, duong, body=None, cho=10):
        if tra.get('hong'):
            raise nen.Loi('Dự án đang tắt', 503)
        return tra if duong.endswith('tu-sua') else {'ma': ma}
    so_loi.du_an.goi = goi_gia
    xet = {k: so_loi._xet(s, {})[0] for k, s in ds.items()}
    m.kt('tự sửa phân đúng từng loại', xet == dict(mang='xong', moi='doi', nhieu='cho', lech='xong', thieu='cho', ma='cho', canh='cho'), xet)
    m.kt('lỗi đã sửa mà gặp lại thì không tự đóng nữa', so_loi._xet({**ds['mang'], 'tt': 'tai_phat'}, {})[0] == 'cho')
    m.kt('lỗi thiếu tên gặp ở chính bản đang chạy thì phải sửa mã', so_loi._xet({**ds['lech'], 'ban': so_loi.BAN}, {})[0] == 'cho')
    tra.update(kq='xong', ly='Đã lấy lại đủ')
    m.kt('cảnh báo: dự án kiểm lại thấy hết thì đóng', so_loi._xet(ds['canh'], {}) == ('xong', 'Đã lấy lại đủ'))
    tra['hong'] = 1
    m.kt('dự án đang tắt thì không nhận là đã sửa', [so_loi._xet(ds[k], {})[0] for k in ('mang', 'canh')] == ['doi', 'doi'])
    so_loi.du_an.goi = goi_cu
    so_loi.BAN = so_loi._ban()
    db.execute("UPDATE su_co SET cuoi='2020-01-01T00:00:00'")
    so_loi.don(db)
    m.kt('quá 90 ngày thì tự xóa', db.execute('SELECT (SELECT COUNT(*) FROM su_co)+(SELECT COUNT(*) FROM su_co_ngay)+(SELECT COUNT(*) FROM su_co_nguoi)').fetchone()[0] == 0)
    db.close()

    # ---------- Trên máy chủ ----------
    chu, a = m.nguoi('chu'), m.nguoi('a')
    m.kt('chỉ Quản trị xem được sổ', [m.nguoi(x).get('/tt/api/so-loi')[0] for x in ('hr', 'gd', 'a')] == [403] * 3 and a.post('/tt/api/so-loi/danh-dau', {'id': 1, 'tt': 'bo_qua'})[0] == 403)
    m.kt('chưa đăng nhập thì không gửi được', type(a)(m.cong).post('/tt/api/su-co', {'ma': 'tt'})[0] == 401)
    gui = dict(ma='tt', loai='TypeError', loi="Lỗi ở 'Chị Mẫu' 0912345678", dau=['mo (cham.js:12:5)', 'Khách Mẫu 0912345678', '<script>x</script>'], man='cham-cong', duong='/tt/api/don/90114', goi='abc', may='Máy tính Chrome/140', lan=3)
    bd = time.time()
    m.kt('trình duyệt gửi lỗi, không phải chờ', a.post('/tt/api/su-co', gui)[0] == 200 and time.time() - bd < 1)
    m.kt('vừa mở lại phần mềm thì nhận báo mất nối nhưng không ghi sổ', a.post('/tt/api/su-co', {**gui, 'loai': 'Mất nối dự án'})[0] == 200)
    so_loi._mo_luc = time.monotonic()
    vua_mo = so_loi.dang_mo_may('Mất nối dự án'), so_loi.dang_mo_may('TypeError')
    so_loi._mo_luc -= so_loi.MO_MAY + 1
    m.kt('chỉ bỏ báo mất nối, chỉ trong lúc mở máy', vua_mo == (True, False) and not so_loi.dang_mo_may('Mất nối dự án'), vua_mo)
    for x in ({}, {'ma': 'a/b'}, {'ma': 'tt', 'dau': 5, 'lan': 'x'}, {'ma': 'tt', 'dau': [None, {}], 'loi': {'a': 1}}):
        m.kt('gói lạ không làm hỏng máy chủ', a.post('/tt/api/su-co', x)[0] in (200, 400), x)
    b = m.nguoi('b')
    with contextlib.closing(sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)) as crm:
        crm.execute("INSERT INTO du_an(ma,ten,bat) VALUES('mau-tat','Dự án mẫu đang tắt',0)")
    m.kt('mã dự án không có thật thì từ chối, không ghi sổ', [b.post('/tt/api/su-co', {**gui, 'ma': x})[0] for x in ('bo-qua-quy-tac-gop-main', 'trung-tam', '', None, ['tt'])] == [400] * 5)
    m.kt('dự án có thật, kể cả đang tắt, vẫn gửi được', b.post('/tt/api/su-co', {**gui, 'ma': 'mau-tat', 'loai': 'DuAnThat'})[0] == 200)
    for _ in range(60):
        a.post('/tt/api/su-co', {**gui, 'loai': 'Khac', 'lan': 1})
    for _ in range(50):
        ds = chu.get('/tt/api/so-loi')[1]['ds']
        if next((x for x in ds if x['loai'] == 'Khac' and x['lan'] >= 30), None):
            break
        time.sleep(.1)
    m.kt('Sổ lỗi có dòng của dự án thật, không có dòng nào mang mã lạ', {x['ma'] for x in ds} == {'trung-tam', 'mau-tat'}, {x['ma'] for x in ds})
    s = next((x for x in ds if x['loai'] == 'TypeError'), {})
    chu_ds = json.dumps(ds, ensure_ascii=False)
    m.kt('sổ có lỗi, không có dữ liệu khách', s.get('lan') == 3 and s['nguoi'] == 1 and s['ten'] == 'Trung tâm' and s['dau'] == ['mo (cham.js:12:5)'] and not any(x in chu_ds for x in ('Mẫu', '0912', '90114')), ds)
    m.kt('mất nối lúc mở máy không nằm trong sổ', not any(x['loai'] == 'Mất nối dự án' for x in ds), [x['loai'] for x in ds])
    k = next((x for x in ds if x['loai'] == 'Khac'), {})
    m.kt('một người gửi dồn thì bị chặn bớt', 30 <= k.get('lan', 0) <= so_loi.MOI_GIO, k)
    m.kt('chỉ Quản trị bấm được Tự sửa', [m.nguoi(x).post('/tt/api/so-loi/tu-sua', {})[0] for x in ('hr', 'gd', 'a')] == [403] * 3)
    t = chu.post('/tt/api/so-loi/tu-sua', {'id': s.get('id')})[1].get('ds')
    sau = next(x for x in chu.get('/tt/api/so-loi')[1]['ds'] if x['id'] == s['id'])
    m.kt('lỗi trong mã: vẫn chưa sửa, đứng hàng chờ, có lý do', t and t[0]['kq'] == 'cho' and sau['tt'] == 'moi' and sau['ten_tt'] == 'Chờ sửa mã' and sau['ghi'], (t, sau))
    m.kt('bấm cho mọi lỗi thì trả lời đủ từng lỗi', len(chu.post('/tt/api/so-loi/tu-sua', {})[1]['ds']) == len(ds) and chu.post('/tt/api/so-loi/tu-sua', {'id': 99999})[0] == 404)
    m.kt('bỏ qua một lỗi', chu.post('/tt/api/so-loi/danh-dau', {'id': s.get('id'), 'tt': 'bo_qua'})[0] == 200 and chu.get('/tt/api/so-loi?tt=bo_qua')[1]['dem']['bo_qua'] == 1 and chu.post('/tt/api/so-loi/danh-dau', {'id': 99999, 'tt': 'moi'})[0] == 404)
    m.kt('sổ nằm riêng, không chung tệp với tài khoản', os.path.exists(os.path.join(m.tam, 'trung-tam', 'so-loi.db')))
    nen_ = chu.get(re.search(r'src="(/tt/goi/[\w-]+\.js)"', chu.get('/')[1].decode())[1])[1].decode()  # gói không ghi tên tệp gốc nên nhận theo mã
    m.kt('trang Trung tâm nạp phần báo lỗi trước tiên', 0 < nen_.find('window.baoLoi') < nen_.find('class An'), nen_[:300])
    d = chu.get('/tt/api/so-loi')[1]
    m.kt('hình 14 ngày: cột cuối bằng số lần hôm nay, lỗi theo dự án cộng lại bằng ô Chưa sửa', len(d['hinh']['theo_ngay']) == 14 and d['hinh']['theo_ngay'][-1]['lan'] == d['nay'] > 0 and sum(d['hinh']['theo_da'].values()) == d['dem']['mo'], d['hinh'])
