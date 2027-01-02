"""Số ở lời nhắc phải bằng số dòng khi bấm vào, và trạng thái không được ghi sai: hợp đồng, yêu cầu, mục tiêu, kênh, năng lực, hồ sơ kênh lãnh đạo, khách mục tiêu."""
import json
import os
import re
import subprocess
import sys
import time
from urllib.parse import parse_qsl

from kiem.dich_vu import ng, sua_khai

DUONG = {'phoi-hop yc': 'dv/yc', 'ho-so-da dich': 'dv/dich', 'ho-so-da kenh': 'dv/kenh', 'hop-dong vuot': 'dv/vuot', 'hop-dong dk': 'dv/dk'}


def _chay(t, ma):
    env = {**os.environ, 'PYTHONUTF8': '1', 'CRM_DU_AN': t.du_an}
    dau = 'import json, sys\nfrom crm import core, dich_vu as dv, dv_hd, dv_hd_ky as K, dv_noi_bo\ndb = core._noi(sys.argv[1])\n'
    r = subprocess.run([sys.executable, '-B', '-c', dau + ma, t.db_path], env=env, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise RuntimeError(r.stderr[-600:])
    return r.stdout


def _thu(t, duong, **k):
    st, r = t.ql.post(duong, **k)
    t.ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
    return (r or {}).get('id')


def _mu(t):
    return t.ql.get('dv/diem-mu')[1]['mu']['ds']


def _khop(t, ten, chu, so):
    """Lời nhắc chứa chữ này ghi đúng so, và bấm vào ra đúng chừng đó dòng."""
    m = next((m for m in _mu(t) if chu in m['chu']), None)
    if not m:
        return t.ok(f'{ten}: có lời nhắc', so == 0, _mu(t))
    n = int(re.match(r'\d+', m['chu'])[0])
    man, _, q = m['duong'].lstrip('#').partition('?')
    q = dict(parse_qsl(q))
    if 'mo' in q:
        return t.ok(f'{ten}: nhắc một mục, mở đúng mục đó', n == so == 1, m)
    st, d = t.ql.get(DUONG[f"{man} {q.pop('tab')}"], **q) if 'tab' in q else t.ql.get('dv/hm', **q)
    t.ok(f'{ten}: lời nhắc ghi {so}, bấm vào ra {so}', st == 200 and n == so == d.get('tong'), (m, st, d.get('tong')))


def _avl(t):
    """H-01"""
    from crm import dv_abm_nhap as N
    for chu, kq in (('Không được duyệt', 'tu_choi'), ('Không duyệt', 'tu_choi'), ('Hồ sơ không được phê duyệt', 'tu_choi'), ('Chưa được duyệt', 'chua'), ('Hồ sơ chưa được duyệt', 'chua'), ('Đã nộp hồ sơ, chưa được duyệt', 'nop'), ('Đang chờ được duyệt', 'nop'), ('Chờ phê duyệt', 'nop'), ('Chưa nộp, chưa duyệt', 'chua'),
                    ('Chưa rõ đã được duyệt hay chưa', ''), ('Cần được duyệt trước', ''), ('Đã duyệt', 'duyet'), ('Đã được phê duyệt', 'duyet'), ('Được duyệt 2026, không điều kiện', 'duyet'), ('Bị từ chối', 'tu_choi'), ('Đang thẩm định', 'nop'),
                    ('Hồ sơ chưa từng được duyệt', ''), ('Không còn được duyệt', ''), ('Hồ sơ sẽ được duyệt tháng sau', ''), ('Dự kiến được duyệt quý 2', ''), ('Không phải đã được duyệt', ''), ('Được duyệt quý 2', ''), ('Nghe nói đã duyệt', ''), ('Đã được duyệt?', ''), ('Từng được duyệt', ''),
                    ('Đã duyệt nhưng hết hạn', ''), ('Nếu được duyệt thì báo giá', ''), ('Đã được duyệt chưa', ''), ('Không bị từ chối', ''), ('Hồ sơ đã được duyệt ngày 05/03/2026', 'duyet'), ('Đã nộp hồ sơ, đã được duyệt', 'duyet'), ('Khách hàng đã phê duyệt, hạng A', 'duyet'), ('Đã duyệt quý 2/2026', 'duyet')):
        t.ok(f'ô AVL "{chu}" thành {kq or "để người xem lại"}', N.doc_avl(chu) == kq, N.doc_avl(chu))
    v = dict(ma='AV-1', ten='Khách duyệt', hang='A', avl='Không được duyệt')
    t.ok('nhập vào thành Bị từ chối, giữ nguyên chữ gốc', t.ql.post('dv/abm/nhap', bang='kh', ds=[v])[1].get('moi') == 1 and t.sql("SELECT avl,avl_chu FROM dv_abm WHERE ma='AV-1'") == [('tu_choi', 'Không được duyệt')], t.sql("SELECT avl,avl_chu FROM dv_abm WHERE ma='AV-1'"))


def _lien_lac(t):
    """H-02"""
    ok, ql = t.ok, t.ql
    co = lambda *c: any('0900000001' in s.replace(' ', '') or '@' in s for s in c)  # noqa: E731
    for chu in ('Gọi 0900 000 001 gặp anh phụ trách', 'Thư gửi nguoi@vidu.vn'):
        for o in ('ghi_chu', 'bang_chung', 'nhu_cau'):
            st, d = ql.post('dv/abm', ten='Khách có số', **{o: chu})
            ok(f'khách mới: liên lạc ở {o} bị chặn', st == 400 and 'điện thoại' in d.get('loi', ''), (st, d))
    for chu in ('(090) 000 0001', 'Zalo0900000001', '84900000001', '(0900) 000 001', '+84 (0) 900 000 001', 'LH/0900000001', 'SĐT.0900000001', '0900000001,0900000002', '84 900 000 001', '0084900000001', 'https://zalo.me/0900000001', 'MST 0312345678 - 0900000001', 'Đơn hàng 0123456789 gọi 0900000001', '+81 (3) 0000-0001', '(024) 0000 0001'):
        st, d = ql.post('dv/abm', ten='Khách có số', ghi_chu=chu)
        ok(f'số viết kiểu "{chu}" bị chặn', st == 400 and 'điện thoại' in d.get('loi', ''), (st, d))
    for chu in ('Mã số doanh nghiệp: 0312345678', 'Đơn hàng 0123456789', 'Số đơn: PO-0123456789', 'MSDN 0312345678-001', 'Hợp đồng số 0312345678', 'https://vidu.vn/tin/0900000001.html', 'Ngân sách 84.900.000.001 đồng', 'Sức nâng 50 tấn, khẩu độ 22.5 m, năm 2026'):
        st, d = ql.post('dv/abm', ten='Khách có mã', ghi_chu=chu)
        ok(f'"{chu}" không phải số điện thoại, lưu được', st == 200, (st, d))
    from crm import dv_abm as A
    ok('số trong mã thuế dính liền số điện thoại vẫn lộ ra', A.lien_he('MST 0312345678 090 000 0001') == {'0900000001'}, A.lien_he('MST 0312345678 090 000 0001'))
    ok('bỏ đúng phần số, giữ chữ quanh nó', A.bo_lien_he('LH/0900000001 sau 9 giờ') == 'LH/[đã bỏ liên lạc] sau 9 giờ', A.bo_lien_he('LH/0900000001 sau 9 giờ'))
    for ten, chu in (('chữ', 'a' * 30000), ('số', '0' * 30000), ('số cách', '0 ' * 15000), ('a.b', 'a.' * 15000), ('http', 'http://' * 4000), ('mã số', 'mã số ' * 5000), ('a@', 'a@' * 15000), ('gạch', 'a-' * 15000), ('dấu cộng', '+1' * 15000)):
        luc = time.perf_counter()
        A.lien_he(chu)
        ok(f'30.000 ký tự liền kiểu {ten}: dưới nửa giây', time.perf_counter() - luc < .5, time.perf_counter() - luc)
    k = _thu(t, 'dv/abm', ten='Khách cũ', ghi_chu='Gặp ngày 05.06.2026 20 người. Mã số thuế: 0312345678')
    ok('ngày tháng, mã số thuế công ty không bị coi là số điện thoại', bool(k))
    cu = 'Số cũ 0900000001'
    t.sql('UPDATE dv_abm SET ghi_chu=? WHERE id=?', cu, k)
    ok('ghi chú cũ còn nguyên, sửa ô khác vẫn lưu được', ql.post('dv/abm', id=k, nhu_cau='Cẩu 50 tấn')[0] == 200 and ql.post('dv/abm', id=k, ghi_chu=cu + '. Đã gặp')[0] == 200 and t.sql('SELECT ghi_chu FROM dv_abm WHERE id=?', k)[0][0] == cu + '. Đã gặp')
    ok('thêm số mới vào ghi chú cũ thì chặn', ql.post('dv/abm', id=k, ghi_chu=cu + ', 0900000002')[0] == 400)
    ok('dòng ghi chú trong lịch sử, lý do đổi giai đoạn cũng chặn', ql.post('dv/abm/loi', id=k, nd='Gọi 0900000001')[0] == 400 and ql.post('dv/abm/gd', id=k, gd=1, ly_do='Gọi 0900000001')[0] == 400 and ql.post('dv/abm/diem', id=k, diem={'qm': 5}, ly_do='Hỏi nguoi@vidu.vn')[0] == 400)
    v = dict(ma='LL-1', ten='Khách nhập', hang='A', ghi_chu='Gọi 0900000001 sau 9 giờ', du='Điện thoại: 0900 000 001\nCột khác: giữ lại')
    tep = 'Mã KH,Tên công ty,Phân hạng,Ghi chú,Điện thoại\nLL-1,Khách nhập,A,Gọi 0900000001 sau 9 giờ,0900 000 001\n'.encode()
    d = ql.goi('POST', '/api/dv/abm/nhap/xem', raw=tep)[1]
    ok('xem trước báo sẽ bỏ số điện thoại, email', 'điện thoại' in ' '.join(d['bang'][0]['dong'][0]['canh']), d)
    ok('nhập thì bỏ phần liên lạc, giữ phần còn lại', ql.post('dv/abm/nhap', bang='kh', ds=[v])[1].get('moi') == 1 and not co(x := t.sql("SELECT ghi_chu FROM dv_abm WHERE ma='LL-1'")[0][0]) and 'sau 9 giờ' in x and 'Cột khác: giữ lại' in x, x)
    t.sql("UPDATE dv_abm SET ghi_chu=? WHERE ma='LL-1'", v['ghi_chu'])
    d = ql.post('dv/abm/nhap', bang='kh', ds=[v], cap_nhat=True)[1]
    ok('nhập lại tệp cũ không tự xóa ghi chú cũ', d.get('giu') == 1 and t.sql("SELECT ghi_chu FROM dv_abm WHERE ma='LL-1'")[0][0] == v['ghi_chu'], d)


def _nghi(t):
    """H-03, phần của lõi"""
    k = {gd: _thu(t, 'dv/abm', ten=f'Khách giai đoạn {gd}', lam_id=t.id1) for gd in (2, 6, 7)}
    for gd, i in k.items():
        t.sql('UPDATE dv_abm SET gd=? WHERE id=?', gd, i)
    _chay(t, f'db.execute("BEGIN IMMEDIATE"); dv.nghi(db, {t.id1}, {t.id2}); db.commit()')
    co = {gd: t.sql('SELECT lam_id FROM dv_abm WHERE id=?', i)[0][0] for gd, i in k.items()}
    t.ok('người phụ trách nghỉ: khách đang nuôi và Tạm dừng sang người nhận, khách đã Thua giữ tên cũ', co == {2: t.id2, 7: t.id2, 6: t.id1}, co)


def _hop_dong(t):
    """H-04, H-08, H-12, H-16, H-19"""
    ok, ql = t.ok, t.ql
    nhac = lambda: json.loads(_chay(t, 'print(json.dumps(dv_hd.can_nhac(db)))'))  # noqa: E731
    tt = lambda i: ql.get('dv/hd/mot', id=i)[1]['tt']  # noqa: E731
    doi = lambda i, v, **k: ql.post('dv/hd/tt', id=i, tt=v, **{'ly_do': 'Biên bản số 1', **k})  # noqa: E731
    g = _thu(t, 'dv/hd', ten='Gốc', tu=ng(-60), den=ng(40), bao_truoc=0)
    p = _thu(t, 'dv/hd', loai='pl', cha_id=g, ten='Phụ lục', tu=ng(-50), den=ng(40), bao_truoc=0)
    b = _thu(t, 'dv/hd', loai='bb', cha_id=g, ten='Biên bản', tu=ng(-50), den=ng(10), bao_truoc=0)
    for i in (g, p, b):
        doi(i, 1)
    ok('biên bản có ngày hết không bị nhắc gia hạn, như Chỗ dễ bỏ sót', {h['id'] for h in nhac()['han']} == {g, p}, nhac()['han'])
    ok('ô Sắp hết ở danh sách cùng số với chuông', ql.get('dv/hd')[1]['so']['sap'] == 2, ql.get('dv/hd')[1]['so'])
    for v, ten in ((3, 'thanh lý'), (0, 'đưa về nháp'), (2, 'tạm dừng')):
        st, d = doi(g, v)
        ok(f'{ten} gốc khi phụ lục còn hiệu lực: báo và chờ xác nhận', st == 409 and 'phụ lục' in d.get('loi', '') and tt(g) == tt(p) == 1, (st, d, tt(g), tt(p)))
        ok(f'{ten} gốc kèm phụ lục: hai bên cùng trạng thái, biên bản giữ nguyên', doi(g, v, kem=[p])[0] == 200 and tt(g) == tt(p) == v and tt(b) == 1, (tt(g), tt(p), tt(b)))
        ok(f'{ten}: lịch sử phụ lục có ghi', any('hợp đồng gốc' in n['nd'] for n in ql.get('dv/hd/mot', id=p)[1]['lich_su']))
        for i in (g, p):
            if tt(i) != 1:
                doi(i, 1)
    # Hộp thanh lý nêu tên phụ lục A, trong lúc đó có người thêm phụ lục B
    m = ql.get('dv/hd/mot', id=g)[1]
    ok('màn nhận mã kèm tên phụ lục sẽ chuyển', m.get('pl_ma', {}).get('3') == [p] and m['pl_theo']['3'] == ['Phụ lục'], (m.get('pl_ma'), m['pl_theo']))
    p2 = _thu(t, 'dv/hd', loai='pl', cha_id=g, ten='Phụ lục thêm sau', tu=ng(-5), den=ng(40), bao_truoc=0)
    doi(p2, 1)
    for ten, kem in (('chỉ nêu phụ lục cũ', [p]), ('xác nhận chung, không nêu cái nào', True), ('thừa một mã', [p, p2, b]), ('sai kiểu', [[p], str(p2)])):
        st, d = doi(g, 3, kem=kem)
        ok(f'phụ lục vừa thêm, {ten}: báo 409, không thanh lý gì', st == 409 and (tt(g), tt(p), tt(p2)) == (1, 1, 1), (st, d))
    ok('lời báo nêu tên phụ lục mới', 'Phụ lục thêm sau' in doi(g, 3, kem=[p])[1]['loi'])
    doi(p2, 3)
    st, d = doi(g, 3, kem=[p, p2])
    ok('phụ lục vừa dừng trước: danh sách cũ cũng không dùng được', st == 409 and tt(g) == tt(p) == 1, (st, d))
    t.sql('UPDATE dv_hd SET bo=1 WHERE id=?', p2)
    ok('người chỉ xem không chuyển được', t.s1.post('dv/hd/tt', id=g, tt=3, ly_do='Biên bản số 1', kem=[p])[0] == 403 and tt(g) == 1)
    t.sql('UPDATE dv_hd SET tt=3 WHERE id=?', g)  # dữ liệu cũ: gốc đã thanh lý từ trước, phụ lục còn hiệu lực
    ok('phụ lục của gốc đã thanh lý không còn bị nhắc gia hạn', nhac()['han'] == [] and ql.get('dv/hd')[1]['so']['sap'] == 0, nhac()['han'])
    ok('chỗ lệch cũ được nêu ra để người xử lý', any('Phụ lục' in m['chu'] and 'hợp đồng gốc' in m['chu'] for m in ql.get('dv/hd')[1]['mu']), ql.get('dv/hd')[1]['mu'])
    t.sql('UPDATE dv_hd SET tt=1 WHERE id=?', g)

    # Số điều khoản một người phía khách đang giữ
    t.sql("INSERT INTO dv_dt(ten,vai,created,updated) VALUES('Người khách','duyet','2026-01-01','2026-01-01')")
    kh = t.sql('SELECT MAX(id) FROM dv_dt')[0][0]
    n = _thu(t, 'dv/hd', ten='Nháp')
    c = _thu(t, 'dv/dk', hd_id=g, ten='Phạm vi', nhom='pham_vi', dt_id=kh)
    _thu(t, 'dv/dk', hd_id=n, ten='Phạm vi nháp', nhom='pham_vi', dt_id=kh)
    giu = lambda: next(r['dk'] for r in ql.get('dv/phoi/nguoi')[1]['khach'] if r['id'] == kh)  # noqa: E731
    ok('điều khoản đang giữ không tính hợp đồng nháp', giu() == 1, giu())
    _thu(t, 'dv/dk', hd_id=p, ten='Phạm vi mới', nhom='pham_vi', dt_id=kh, thay_id=c)
    ok('điều khoản đã bị thay không tính hai lần', giu() == 1, giu())

    # Hạng mục chưa gắn điều khoản
    t.sql('UPDATE dv_hm SET bo=1')
    for i, ben in enumerate(('hp', 'khach', 'hp')):
        _thu(t, 'dv/hm', ten=f'Việc {i}', ben=ben, **({'lam_id': t.id1} if ben == 'hp' else {'chia': True}))
    _khop(t, 'hạng mục chưa gắn điều khoản', 'hạng mục đang mở', 2)
    i = t.sql("SELECT id FROM dv_hm WHERE ten='Việc 0'")[0][0]
    ql.post('dv/vuot', loai='hm', doi_id=i, ky='', quyet='nhan', ly_do='Đã báo khách')
    _khop(t, 'đã quyết thì thôi nhắc', 'hạng mục đang mở', 1)
    ok('lọc loại lạ bị chặn', ql.get('dv/vuot', loai='x')[0] == 400)
    dem = _chay(t, 'n, goc = [0], K.tat\ndef tat(*a, **k):\n    n[0] += 1\n    return goc(*a, **k)\nK.tat = tat\ndv_hd.can_nhac(db)\na = n[0]\ndv_hd.diem_mu(db)\nprint(a, n[0] - a)').split()
    ok('chuông và danh sách hợp đồng mỗi bên chỉ tính cam kết một lần', dem == ['1', '1'], dem)


def _yeu_cau(t):
    """H-11"""
    for i, lui in enumerate((1, 2, 3, 89, 200, 200)):
        t.sql("INSERT INTO dv_yc(ten,tt,pham_vi,created,updated) VALUES(?,2,'ngoai',?,?)", f'Yêu cầu {i}', ng(-lui) + ' 08:00:00', ng(0) + ' 08:00:00')
    _khop(t, 'yêu cầu làm thêm 90 ngày', 'làm thêm không tính phí', 4)
    t.ok('ô Làm không tính phí vẫn lấy mọi thời gian', t.ql.get('dv/yc', tt='ngoai')[1]['tong'] == 6)


def _muc_tieu(t):
    """H-09, H-10"""
    nam = int(ng(0)[:4])
    g = dict(tam='3nam', ky=str(nam + 1), tu_so=0, den_so=200, lam_id=t.id1)
    a = _thu(t, 'dv/dich', **g, ten='Gần đủ', nay_so=199)
    d = t.ql.get('dv/dich/mot', id=a)[1]
    t.ok('đạt 99,5 phần trăm chưa phải đủ số', 'Đủ số' not in d['chu'] and d['dat'] == 99, (d['dat'], d['chu']))
    t.ql.post('dv/dich/so', id=a, nay_so=200)
    t.ok('đúng số đích thì đủ số', (d := t.ql.get('dv/dich/mot', id=a)[1])['dat'] == 100 and 'Đủ số' in d['chu'], (d['dat'], d['chu']))
    x = _thu(t, 'dv/dich', **{**g, 'tu_so': 200, 'den_so': 0}, ten='Giảm gần đủ', nay_so=0.5)
    t.ok('mục tiêu giảm số cũng so đúng chiều', 'Đủ số' not in t.ql.get('dv/dich/mot', id=x)[1]['chu'])
    for ten in ('Chậm 1', 'Chậm 2'):
        _thu(t, 'dv/dich', **g, ten=ten, nay_so=1)
    for i in (1, 2):
        _thu(t, 'dv/dich', **{**g, 'tam': 'quy', 'ky': f'{nam - 1}-Q{i}', 'lam_id': ''}, ten=f'Quý cũ {i}', nay_so=10)
    _thu(t, 'dv/dich', **g, ten='Chưa có số nay')
    for i in (1, 2):
        _thu(t, 'dv/dich', **{**g, 'den_so': ''}, ten=f'Chưa có đích {i}')
    for ten, chu, so in (('mục tiêu đang chậm', 'đang chậm so với thời gian', 2), ('mục tiêu hết kỳ', 'đã hết kỳ', 2), ('mục tiêu không đo được', 'không có số đầu hoặc số đích', 2), ('mục tiêu không người', 'không có người chịu trách nhiệm', 2), ('mục tiêu chưa có bước ngắn', 'chưa có bước ngắn hạn', 7), ('mục tiêu chưa nối', 'chưa nối lên', 2)):
        _khop(t, ten, chu, so)


def _kenh(t):
    """H-05, H-06"""
    ok, ql = t.ok, t.ql
    ag = _thu(t, 'dv/ag', ten='Đơn vị A', mang='Kỹ thuật')
    k1 = _thu(t, 'dv/kenh', ten='Kênh doanh nghiệp', mo_hinh='b2b', chang='biet', tt=1, lam_id=t.id1)
    _thu(t, 'dv/kenh', ten='Kênh lẻ', mo_hinh='b2c', chang='mua', tt=1)
    k3 = _thu(t, 'dv/kenh', ten='Kênh thuê', mo_hinh='b2c', chang='mua', tt=1, ag_id=ag)
    for loc in (dict(mo_hinh='b2b'), dict(chang='mua'), dict(mo_hinh='b2c', chang='mua')):
        d = ql.get('dv/kenh', **loc)[1]
        ok(f'lọc {loc}: ô Đang chạy bằng số dòng khi bấm', d['so']['chay'] == ql.get('dv/kenh', tt=1, **loc)[1]['tong'] and d['so']['het'] == d['tong'] and d['so']['giu'] == ql.get('dv/kenh', tt='giu', **loc)[1]['tong'], d['so'])
        ok('lưới phễu vẫn đủ mọi kênh', len(d['luoi']) == 3)
    ok('đang có đơn vị giữ thì không tính là bỏ trống', ql.get('dv/kenh')[1]['so']['giu'] == 1)
    t.sql('UPDATE dv_ag SET bo=1 WHERE id=?', ag)  # dữ liệu cũ: đơn vị đã bỏ từ trước, kênh còn ghi mã
    d = ql.get('dv/kenh', tt='giu')[1]
    ok('đơn vị đã bỏ từ trước: kênh vào ô Không ai giữ, không còn hiện tên', d['so']['giu'] == d['tong'] == 2 and not any(k['ag'] or k['ag_id'] for k in d['ds']), d['ds'])
    _khop(t, 'kênh không ai giữ', 'không ai giữ', 2)
    t.sql('UPDATE dv_ag SET bo=0 WHERE id=?', ag)
    ok('người không có quyền không bỏ được đơn vị', t.s1.post('dv/ag/bo', id=ag)[0] == 403)
    ok('bỏ đơn vị thì gỡ khỏi kênh, kênh khác không đổi, lịch sử có ghi', ql.post('dv/ag/bo', id=ag)[0] == 200 and t.sql('SELECT ag_id FROM dv_kenh WHERE id=?', k3) == [(None,)] and t.sql('SELECT lam_id FROM dv_kenh WHERE id=?', k1) == [(t.id1,)]
       and any('Đơn vị A' in n['nd'] for n in ql.get('dv/kenh/mot', id=k3)[1]['lich_su']), ql.get('dv/kenh/mot', id=k3)[1])


def _nang_luc(t):
    """H-13, H-14"""
    ok, ql = t.ok, t.ql
    khung = [dict(ten='Viết bài', mang='Nội dung', can=3), dict(ten='Dựng phim', mang='Video', can=3)]
    st, d = ql.post('dv/nl/khung', ds=khung)
    ok('lưu được khung', st == 200, d)
    st, d = ql.post('dv/nl', loai='u', ai=t.id1, ds=[dict(ky_nang='Dựng phim', muc=1, can=3, bang='Bài mẫu chậm')])
    ok('chấm được', st == 200, d)
    nhac = lambda: [m['chu'] for m in _mu(t) if 'chưa chọn hướng' in m['chu']]  # noqa: E731
    ok('yếu kỹ năng trong khung thì nhắc', len(nhac()) == 1, nhac())
    _thu(t, 'dv/ag', ten='Hết hạn', mang='Video', den=ng(-10))
    _thu(t, 'dv/ag', ten='Còn hạn', mang='video', den=ng(10))
    thue = next(k for k in ql.get('dv/nl')[1]['ds'] if k['ten'] == 'Dựng phim')['thue']
    dv = [r['ten'] for r in ql.get('dv/nl/ky-nang', id='Dựng phim')[1]['don_vi']]
    ok('mở một kỹ năng: đơn vị thuê giống bảng tổng, không có đơn vị hết hạn', thue == dv == ['Còn hạn'], (thue, dv))
    ql.post('dv/nl/khung', ds=khung[:1], luc=ql.get('dv/nl')[1]['luc'])
    so = ql.get('dv/nl/bang', loai='u')[1]['so']
    ok('bỏ kỹ năng khỏi khung thì thôi nhắc, như bảng năng lực', so['huong'] == 0 and nhac() == [], (so, nhac()))


def _ho_so_kenh(t):
    """H-18"""
    ok, ql = t.ok, t.ql
    g = dict(ma='K1', lop=2, ten='Giám đốc mẫu', chu_ten='Người mẫu', tieu_de='Dòng một', giong='Ngắn gọn', tu_bai=1, den_bai=1, tuyen=[])
    k = _thu(t, 'dv/nh', **g)
    ql.post('dv/nh/buoc', id=k, viec='gui')
    t.sql("UPDATE dv_nh SET updated='2026-01-01 08:00:00' WHERE id=?", k)
    cu = ql.get('dv/nh/mot', id=k)[1]['updated']
    ql.post('dv/nh', **{**g, 'tieu_de': 'Dòng hai'}, id=k, updated=cu)
    r = ql.post('dv/nh/buoc', id=k, viec='duyet', ky_ten='Người mẫu', nd='Xác nhận qua email', updated=cu)
    ok('ghi đã duyệt từ màn cũ thì báo, không ghi', r[0] == 409 and ql.get('dv/nh/mot', id=k)[1]['tt'] == 1, r)
    ok('mở lại bản mới thì ghi được', ql.post('dv/nh/buoc', id=k, viec='duyet', ky_ten='Người mẫu', nd='Xác nhận qua email', updated=ql.get('dv/nh/mot', id=k)[1]['updated'])[1].get('tt') == 2)
    js = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'dv-nh-mot.js'), encoding='utf-8').read()
    ok('màn có gửi dấu bản khi ghi bước', re.search(r"nh/buoc', \{[^}]*updated: k\.updated", js))


def kiem(t):
    for f in (_avl, _lien_lac, _nghi, _hop_dong, _yeu_cau, _muc_tieu, _kenh, _nang_luc, _ho_so_kenh):
        try:
            f(t)
        except (KeyError, IndexError, StopIteration, TypeError) as e:
            t.ok(f'{f.__name__} chạy hết', False, repr(e))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
