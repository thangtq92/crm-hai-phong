"""Kiểm Sổ lỗi: che dữ liệu khách, gộp trùng, tái phát, giới hạn, quyền xem. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/so_loi_kiem.py"""
import importlib
import json
import logging
import os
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
    for _ in range(60):
        a.post('/tt/api/su-co', {**gui, 'loai': 'Khac', 'lan': 1})
    for _ in range(50):
        ds = chu.get('/tt/api/so-loi')[1]['ds']
        if next((x for x in ds if x['loai'] == 'Khac' and x['lan'] >= 30), None):
            break
        time.sleep(.1)
    s = next((x for x in ds if x['loai'] == 'TypeError'), {})
    chu_ds = json.dumps(ds, ensure_ascii=False)
    m.kt('sổ có lỗi, không có dữ liệu khách', s.get('lan') == 3 and s['nguoi'] == 1 and s['ten'] == 'Trung tâm' and s['dau'] == ['mo (cham.js:12:5)'] and not any(x in chu_ds for x in ('Mẫu', '0912', '90114')), ds)
    m.kt('mất nối lúc mở máy không nằm trong sổ', not any(x['loai'] == 'Mất nối dự án' for x in ds), [x['loai'] for x in ds])
    k = next((x for x in ds if x['loai'] == 'Khac'), {})
    m.kt('một người gửi dồn thì bị chặn bớt', 30 <= k.get('lan', 0) <= so_loi.MOI_GIO, k)
    m.kt('bỏ qua một lỗi', chu.post('/tt/api/so-loi/danh-dau', {'id': s.get('id'), 'tt': 'bo_qua'})[0] == 200 and chu.get('/tt/api/so-loi?tt=bo_qua')[1]['dem']['bo_qua'] == 1 and chu.post('/tt/api/so-loi/danh-dau', {'id': 99999, 'tt': 'moi'})[0] == 404)
    m.kt('sổ nằm riêng, không chung tệp với tài khoản', os.path.exists(os.path.join(m.tam, 'trung-tam', 'so-loi.db')))
    m.kt('trang Trung tâm nạp phần báo lỗi trước tiên', 'bao-loi.js' in str(chu.get('/')[1]).split('core.js')[0])
