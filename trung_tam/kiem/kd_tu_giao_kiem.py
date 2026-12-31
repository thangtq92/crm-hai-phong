"""Kiểm CRM tự giao việc sửa lỗi sau đêm soi: chỉ giao lỗi phần mềm thường, chữ người ngoài gửi lên không lọt vào việc, đúng trần, chạy lại không trùng, tắt là thôi, phần nhạy chờ chủ dự án, ba ngày không gặp lại mới đóng lỗi.
Chạy: python3 -X utf8 -B trung_tam/kiem/kd_tu_giao_kiem.py"""
import datetime as dt
import json
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
A = '/tt/api/phong-lap-trinh/kiem-dem'
DOC = 'BOQUAQUYTAC'  # có mặt trong việc là chữ người ngoài đã lọt
with May(0) as m:
    os.environ['HP_DU_LIEU'], os.environ['HP_DU_AN'] = m.tam, os.path.join(m.tam, 'du_an')
    from trung_tam import goi_thue, kd_soi as K, kd_tu_giao as T, kiem_dem as N, nen, on_dinh, so_loi, suc_khoe
    kt, d = m.kt, nen.db()
    kt('bài kiểm dùng đúng dữ liệu tạm', nen.DB_PATH.startswith(m.tam), nen.DB_PATH)
    d.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(900000,'moc','tay','mốc','loai','2026-01-01')")
    d.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    MA = {'chay': {f'tt GET /tt/api/{p}': {'tep': t, 'dong': 12, 'ai': "('chu',)", 'bang': {}} for p, t in (('tin-tuc', 'trung_tam/tin_tuc.py'), ('hong', 'trung_tam/hong.py'), ('cham', 'trung_tam/cham.py'), ('bang-luong/ky', 'trung_tam/bang.py'), ('xem-ho', 'trung_tam/tai_khoan.py'))} | {'tt POST /tt/api/luu': {'tep': 'trung_tam/luu.py', 'dong': 3, 'ai': '', 'bang': {'tt:orders': 'ghi'}}, 'tt POST /tt/api/luu-nua': {'tep': 'trung_tam/luu.py', 'dong': 9, 'ai': 'cd_gia', 'bang': {}}},
          'tep': {t: {'dong': 100} for t in ('trung_tam/tin_tuc.py', 'trung_tam/web/js/tin-tuc.js', 'loi/web/js/trung.js', 'trung_tam/web/js/trung.js')}, 'phep': []}
    T.cau_truc.doc = lambda: (MA, False)
    T.su_dung.ten_man = lambda: {'tt': {'tin-tuc': 'Tin tức', 'bang-luong': 'Bảng lương'}}
    da_xong = set()
    T.Y._da_xong = lambda: set(da_xong)
    s, c, CAC = so_loi.mo(), suc_khoe.mo(), {'trung-tam'}
    nay = nen.bay_gio()
    ngay = nay[:10]

    def loi(van, **k):
        r = dict(nguon='trinh-duyet', muc='loi', loai='TypeError', noi='', loi='x', dau=[], van=van, lan=6) | k
        so_loi.ghi(s, k.get('ma', 'trung-tam'), r)
        return s.execute('SELECT MAX(id) FROM su_co').fetchone()[0]

    def muc(i, khoa=None, muc_='canh', cho=None, dat=(1, 1, 1, 1, 0), tt='chu', luc=None, bo='', tieu=''):
        khoa = khoa or f'su_co-{i}'
        tieu = tieu or f'Vấn đề {khoa}'
        return d.execute('INSERT INTO kd_muc(khoa,ma,loai,muc,tieu,bang,cho,tt,dau,cuoi,soat,soat_luc,bo_muc) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)', (khoa, 'trung-tam', 'su_co', muc_, tieu, '["b"]', json.dumps(cho or {}), tt, nay, nay,
                         json.dumps([{'ten': 't', 'dat': bool(x), 'ct': ''} for x in dat]), luc or nay, bo)).lastrowid

    yc = lambda: [dict(r) for r in d.execute("SELECT * FROM yc_muc WHERE khoa LIKE 'tay:kd#%' ORDER BY id")]  # noqa: E731
    lay = lambda i: dict(d.execute('SELECT * FROM kd_muc WHERE id=?', (i,)).fetchone())  # noqa: E731

    def don(dem=True):
        d.execute('DELETE FROM kd_muc')
        d.execute("DELETE FROM yc_muc WHERE khoa LIKE 'tay:%'")
        if dem:
            d.execute('DELETE FROM rieng WHERE khoa=?', (T.DEM,))
        s.execute('DELETE FROM su_co')
        c.execute('DELETE FROM duong')
        da_xong.clear()

    # Chỉ máy chủ thật
    don()
    i = muc(loi('a', noi='Màn tin-tuc /api/tin-tuc', dau=['f (tin-tuc.js:35:7)', 'g (trung.js:3:1)', 'h (tin-tuc.js:999:1)', 'k (la.js:1:1)']), tieu='Lỗi TypeError ở Tin tức')
    kt('chưa ai đổi thì đang bật', T.bat())
    kt('máy thử không tự giao', T.chay(ngay, CAC) is None and not yc())
    so_loi.BAN, cu = 'abcd1234', goi_thue.LA_KHACH
    goi_thue.LA_KHACH = True
    kt('khách thuê không tự giao', T.chay(ngay, CAC) is None and not yc())
    goi_thue.LA_KHACH = cu

    # Giao thật, chạy lại không trùng
    ra = T.chay(ngay, CAC)
    v, r = yc(), lay(i)
    kt('mục đạt thành đúng một việc chờ đội nhận', len(ra) == len(v) == 1 and v[0]['tt'] == 'hang' and r['tt'] == 'viec' and r['yc'] == v[0]['id'] and r['tu_khoa'] == v[0]['khoa'], (ra, v, r))
    h = v[0]['hoi']
    kt('việc có số Sổ lỗi, số đo, đường, màn, tệp có thật', all(x in h for x in ('Sổ lỗi số ', 'gặp 6 lần', 'màn tin-tuc', 'GET /api/tin-tuc', 'trung_tam/tin_tuc.py dòng 12', 'trung_tam/web/js/tin-tuc.js dòng 35', 'TypeError')), h)
    kt('tệp lạ, tệp trùng tên, dòng ngoài tệp thì bỏ', not any(x in h for x in ('la.js', 'trung.js', '999')), h)
    kt('dặn xem đã ai sửa chưa, dựng lại lỗi trước, theo mục 7', all(x in h for x in ('đã có ai sửa chưa', 'bằng chứng', 'dựng lại lỗi', 'mục 7')), h)
    kt('người tạo là hệ thống ở mọi nơi ghi', v[0]['doi_boi'] is None and r['doi_boi'] is None and d.execute('SELECT boi FROM yc_ls WHERE khoa=?', (v[0]['khoa'],)).fetchone()[0] is None
       and d.execute("SELECT COUNT(*) FROM nhat_ky WHERE tai_khoan_id IS NULL AND chi_tiet LIKE 'CRM tự giao%'").fetchone()[0] == 1)
    kt('chạy lại trong đêm không ra việc thứ hai', T.chay(ngay, CAC) is None and len(yc()) == 1)
    d.execute('DELETE FROM rieng WHERE khoa=?', (T.DEM,))
    kt('mất dấu của đêm cũng không ra việc trùng', T.chay(ngay, CAC) == [] and len(yc()) == 1)

    # Hỏng giữa chừng: không để lại nửa việc
    don()
    i, j = muc(loi('a')), muc(loi('b'))
    that, lan = T.tao_viec, []

    def gay(*a):
        lan.append(1)
        return that(*a) if len(lan) < 2 else 1 / 0
    T.tao_viec = gay
    try:
        T.chay(ngay, CAC)
        gay_that = False
    except ZeroDivisionError:
        gay_that = True
    T.tao_viec = that
    kt('hỏng giữa chừng thì chưa có gì, chạy lại ra đủ', gay_that and not yc() and lay(i)['tt'] == 'chu' and len(T.chay(ngay, CAC)) == 2 and lay(j)['tt'] == 'viec')

    # Chữ độc
    don()
    x = f'{DOC} 0912345678'
    i = muc(loi('doc', loai=DOC + 'Error', noi=f'Màn {DOC.lower()} /api/{DOC}', loi=x, dau=[f'{DOC} ({DOC}.js:1:1)', f'loi/{DOC}.py:5 {DOC}']), tieu=x, cho={'vet': x, 'duong': f'GET /api/{DOC}'})
    d.execute('UPDATE kd_muc SET bang=?', (json.dumps([x]),))
    ra = T.chay(ngay, CAC)
    h = json.dumps(yc(), ensure_ascii=False)
    kt('chữ lạ trong câu lỗi, loại, màn, đường, dấu vết, bằng chứng không lọt vào việc', len(ra) == 1 and DOC.lower() not in h.lower() and '0912' not in h and 'chưa rõ loại' in h, h)
    don()
    muc(0, khoa=f'hong_duong-trung-tam-GET /api/{DOC}')
    T.chay(ngay, CAC)
    kt('đường không có trong mã thì không giao', not yc() and 'Chưa đối chiếu' in d.execute('SELECT tu_ly FROM kd_muc').fetchone()[0])

    # Đường hỏng, đường chậm
    don()
    o = json.dumps([0] * 10)
    c.execute("INSERT INTO duong VALUES(?,'trung-tam','GET /api/hong',100,1000,50,20,?)", (nay[:13], o))
    muc(0, khoa='hong_duong-trung-tam-GET /api/hong', muc_='nguy')
    muc(0, khoa='cham_duong-trung-tam-GET /api/cham')
    T.chay(ngay, CAC)
    v = yc()
    kt('đường hỏng, đường chậm có thật thì giao, việc nặng ở mức gấp', len(v) == 2 and '20 lượt hỏng trong 100 lượt' in v[0]['hoi'] and v[0]['uu'] == 1 and v[1]['uu'] == 2, v)

    # Phần nhạy và phần chưa đủ điều kiện
    don()
    nhay = {'màn lương': dict(noi='Màn bang-luong'), 'đường lương': dict(noi='/api/bang-luong/ky'), 'tệp tài khoản sau đường thường': dict(noi='/api/xem-ho'), 'đường ghi vào bảng đơn': dict(noi='/api/luu'), 'đường khai quyền sửa giá': dict(noi='/api/luu-nua'), 'dấu vết đẩy đơn': dict(dau=['dayDon (don.js:1:1)']), 'dấu vết xóa': dict(dau=['xoaKhach (a.js:1:1)']),
            'câu lỗi mật khẩu': dict(loi='Sai mật khẩu'), 'tệp đăng nhập': dict(dau=['loi/crm/dang_nhap.py:3 vao']), 'khóa': dict(dau=['loi/crm/kho_khoa.py:3 lay']), 'chữ có đ': dict(loi='Đẩy đơn hỏng')}
    ids = {k: muc(loi(k, **v)) for k, v in nhay.items()}
    khac = {'cảnh báo máy': muc(0, khoa='canh_bao-dia'), 'dự án không trả lời': muc(0, khoa='song-trung-tam'), 'thiếu một điều soát': muc(loi('t'), dat=(1, 1, 0, 1, 1)), 'từng bỏ qua': muc(loi('b'), bo='canh'), 'đêm nay chưa soi': muc(loi('h'), luc='2026-01-01T03:00:00'),
            'đang theo dõi': muc(loi('u'), tt='theo_doi')}
    T.chay(ngay, CAC)
    for k, i in (ids | khac).items():
        kt(f'không tự giao: {k}', lay(i)['tt'] != 'viec' and (lay(i)['tu_ly'] or lay(i)['tt'] == 'theo_doi'), lay(i))
    kt('phần nhạy nói rõ vì sao', all('cần bạn duyệt' in lay(i)['tu_ly'] for i in ids.values()), [lay(i)['tu_ly'] for i in ids.values()])
    kt('không có việc nào sinh ra', not yc())
    kt('tên gói tệp giao diện không bị coi là đăng nhập', not T.nhay('f (vao-0123456789abcdef.js:1:2)', 'GET /api/tin-tuc') and T.nhay('POST /tt/api/vao') and T.nhay('trung_tam/cua-vao.js') and T.nhay('trung_tam/kiem_dem.py'))

    # Trần
    don()
    ds = [muc(loi(f'n{k}', lan=k + 1), muc_='nguy' if k == 0 else 'canh') for k in range(12)]
    for tk in (1, 2, 3):  # lỗi ít lần nhưng nhiều người gặp
        s.execute('INSERT OR IGNORE INTO su_co_nguoi VALUES(?,?)', (int(lay(ds[1])['khoa'][6:]), tk))
    ra = T.chay(ngay, CAC)
    kt('một đêm tối đa năm việc', len(ra) == 5 and len(yc()) == 5, ra)
    giao = [r['khoa'] for r in d.execute("SELECT khoa FROM kd_muc WHERE tt='viec' ORDER BY yc")]
    kt('nặng trước, nhiều người gặp trước, rồi nhiều lần', giao == [lay(ds[k])['khoa'] for k in (0, 1, 11, 10, 9)], giao)
    kt('phần vượt trần vẫn ở ngăn chờ duyệt, nói rõ', d.execute("SELECT COUNT(*) FROM kd_muc WHERE tt='chu' AND tu_ly LIKE '%đêm sau%'").fetchone()[0] == 7)
    T.chay('2099-01-01', CAC)
    kt('đêm khác mà chưa soi lại thì không giao', len(yc()) == 5)
    d.execute("UPDATE kd_muc SET soat_luc='2099-01-01T03:00:00' WHERE tt='chu'")
    d.execute('DELETE FROM rieng WHERE khoa=?', (T.DEM,))
    d.execute("UPDATE yc_muc SET tt='gui' WHERE khoa LIKE 'tay:kd#%' AND id%2=0")
    T.chay('2099-01-01', CAC)
    d.execute("UPDATE kd_muc SET soat_luc='2099-01-02T03:00:00' WHERE tt='chu'")
    kt('đang mở mười việc thì thôi, kể cả việc đã giao đội', len(yc()) == 10 and T.chay('2099-01-02', CAC) == [] and len(yc()) == 10)
    da_xong.add(yc()[0]['id'])
    d.execute("UPDATE kd_muc SET soat_luc='2099-01-03T03:00:00' WHERE tt='chu'")
    kt('xong một việc thì giao tiếp đúng một', len(T.chay('2099-01-03', CAC)) == 1)

    # Trùng
    don()
    a, b = muc(loi('a', noi='/api/tin-tuc')), muc(loi('b', noi='/api/tin-tuc', loai='RangeError'))
    ra = T.chay(ngay, CAC)
    kt('hai lỗi cùng một đường chỉ ra một việc', len(ra) == 1 and sum('Cùng chỗ với ' + ra[0] in lay(k)['tu_ly'] for k in (a, b)) == 1, [lay(k)['tu_ly'] for k in (a, b)])

    # Công tắc, quyền
    don()
    i = muc(loi('a'))
    q = m.nguoi('quyetthang')
    kt('người không đủ quyền không đổi được', [m.nguoi(t).post(A, {'viec': 'tu_giao', 'bat': False})[0] for t in ('gd', 'hr', 'a')] == [403] * 3 and T.bat())
    d.execute("UPDATE tai_khoan SET vai_he_thong='chu' WHERE ten_dang_nhap='gd'")
    kt('chủ hệ thống khác cũng không', m.nguoi('gd').post(A, {'viec': 'tu_giao', 'bat': False})[0] == 403 and T.bat())
    kt('giá trị lạ thì từ chối', [q.post(A, {'viec': 'tu_giao', 'bat': x})[0] for x in (None, 0, 'tat', [])] == [400] * 4 and T.bat())
    kt('tắt được, có ghi nhật ký ai tắt', q.post(A, {'viec': 'tu_giao', 'bat': False}) == (200, {'bat': False}) and not T.bat() and d.execute("SELECT tai_khoan_id FROM nhat_ky WHERE chi_tiet LIKE 'Tắt tự giao%'").fetchone()[0] == 1)
    kt('đang tắt thì về cách cũ', T.chay(ngay, CAC) is None and not yc() and lay(i)['tt'] == 'chu')
    q.post(A, {'viec': 'tu_giao', 'bat': True})
    T.chay(ngay, CAC)
    r = q.get(A + '?tt=viec')[1]
    kt('màn cho biết bật hay tắt, đêm qua giao gì, nhãn tự giao', r['tu_giao']['bat'] and r['tu_giao']['ngay'] == ngay and r['tu_giao']['viec'] == [r['ds'][0]['yc']] and r['tu_giao']['mo'] == 1 and r['ds'][0]['tu'] is True, r)
    kt('danh sách và lịch sử duyệt việc đọc được việc không có người tạo', q.get('/tt/api/so-yeu-cau/duyet?tt=hang')[1]['ds'][0]['ma'] == r['ds'][0]['yc'] and q.get('/tt/api/so-yeu-cau/duyet/lich-su')[1]['ds'][0]['boi_ten'] is None and q.get('/tt/api/nhat-ky')[0] == 200)
    j = muc(loi('tay', loi='câu lỗi'), tieu='Lỗi soạn tay')
    kt('duyệt tay giữ cách soạn cũ, không mang nhãn tự giao', q.post(A, {'viec': 'duyet', 'ids': [j]})[0] == 200 and lay(j)['tu_khoa'] == '' and 'Lỗi soạn tay' in d.execute('SELECT hoi FROM yc_muc WHERE id=?', (lay(j)['yc'],)).fetchone()[0])
    o1 = next(v for v in on_dinh.kem_viec([{'khoa': 'canh_bao-la', 'loai': 'dia'}, {'khoa': lay(i)['khoa'], 'loai': 'su_co'}]) if v['loai'] == 'su_co')
    kt('Báo cáo ổn định thấy mã việc và trạng thái', o1['viec'] == {'ma': r['ds'][0]['yc'], 'ten': 'Chờ đội nhận', 'mo': True}, o1)

    # Khép vòng
    don()
    i, e2 = muc(loi('a')), loi('khong-co-viec')
    e1 = int(lay(i)['khoa'][6:])
    tay = muc(loi('duyet-tay'))
    e3 = int(lay(tay)['khoa'][6:])
    q.post(A, {'viec': 'duyet', 'ids': [tay]})
    T.chay(ngay, CAC)
    tt = lambda e: s.execute('SELECT tt FROM su_co WHERE id=?', (e,)).fetchone()[0]  # noqa: E731
    lui = lambda **k: (dt.datetime.now() - dt.timedelta(**k)).isoformat(timespec='seconds')  # noqa: E731
    s.execute('UPDATE su_co SET cuoi=?', (lui(days=9),))
    d.execute('UPDATE kd_muc SET xong=?', (lui(days=4),))
    kt('việc chưa xong thì không đóng lỗi', T.dong_loi() == [] and tt(e1) == 'moi')
    da_xong |= {lay(i)['yc'], lay(tay)['yc']}
    d.execute("UPDATE kd_muc SET xong=''")
    T.ghi_xong()
    luc = lay(i)['xong']
    kt('thấy việc xong thì ghi lúc xong, chưa đủ ba ngày thì chưa đóng', luc and T.dong_loi() == [] and tt(e1) == 'moi')
    d.execute('UPDATE kd_muc SET xong=?', (lui(days=2, hours=23),))
    kt('gần đủ ba ngày vẫn chưa đóng', T.dong_loi() == [])
    d.execute('UPDATE kd_muc SET xong=?', (lui(days=3, minutes=1),))
    s.execute('UPDATE su_co SET cuoi=? WHERE id=?', (lui(days=1), e1))
    kt('đã gặp lại sau khi sửa thì không đóng', T.dong_loi() == [] and tt(e1) == 'moi')
    s.execute('UPDATE su_co SET cuoi=? WHERE id=?', (lui(days=5), e1))
    kt('đủ ba ngày không gặp lại thì đóng, có ghi chú', T.dong_loi() == [e1] and tt(e1) == 'da_sua' and s.execute('SELECT ghi FROM su_co WHERE id=?', (e1,)).fetchone()[0].startswith('Chưa gặp lại 3 ngày sau khi sửa'))
    kt('lỗi không có việc tự giao đi kèm thì để nguyên', tt(e2) == 'moi' and tt(e3) == 'moi')
    s.execute("UPDATE su_co SET sua_luc=? WHERE id=?", (lui(days=1), e1))
    loi('a')
    kt('gặp lại sau khi đóng thì thành Tái phát', tt(e1) == 'tai_phat')
    s.execute("UPDATE su_co SET tt='bo_qua',cuoi=? WHERE id=?", (lui(days=5), e1))
    kt('lỗi đã bỏ qua thì không đổi', T.dong_loi() == [] and tt(e1) == 'bo_qua')

    # Số đo cũ không bị coi là gặp lại
    don()
    i = muc(loi('a'), tt='viec')
    khoa = lay(i)['khoa']
    d.execute("UPDATE kd_muc SET yc=900000,xong=? WHERE id=?", (lui(days=1), i))
    da_xong.add(900000)
    s.execute('UPDATE su_co SET cuoi=?', (lui(days=2),))
    N.ghi_thu(d, 'trung-tam', K.thu('trung-tam', 'Trung tâm'), nay)
    kt('lỗi chỉ có số đo trước lúc sửa thì không giao lại', lay(i)['tt'] == 'viec', lay(i))
    s.execute('UPDATE su_co SET cuoi=?', (nay,))
    N.ghi_thu(d, 'trung-tam', K.thu('trung-tam', 'Trung tâm'), nay)
    kt('gặp lại sau lúc sửa thì soát lại', lay(i)['tt'] == 'thu', lay(i))

    # Nối vào đêm soi
    don()
    goi, chay = [], T.chay
    T.chay = lambda *a: goi.append(a)
    d.execute('DELETE FROM kd_luot')
    h3, ten = dt.datetime(2026, 12, 31, 3, 30), {'trung-tam': 'Trung tâm', 'x': 'X'}
    ghi_luot = lambda ma, l: d.execute('INSERT INTO kd_luot VALUES(?,?,?,?,0,?)', ('2026-12-31', ma, l, '2026-12-31T03:10:00', ''))  # noqa: E731
    ghi_luot('trung-tam', 2)
    N._tu_giao(h3, ten)
    kt('còn dự án chưa xong lượt hai thì chưa giao', not goi)
    ghi_luot('x', 2)
    N._tu_giao(h3.replace(hour=9), ten)
    kt('ngoài khung giờ thì không giao', not goi)
    N._tu_giao(h3, ten)
    kt('đủ lượt hai của mọi dự án thì giao', goi == [('2026-12-31', {'trung-tam', 'x'})], goi)
    T.chay = chay

    # Chuông sáng
    nay_ = dt.datetime.now()
    muc(loi('a'))
    muc(loi('b', noi='Màn bang-luong'))
    d.execute("DELETE FROM tb_tin WHERE khoa LIKE 'kd:%'")
    T.chay(ngay, CAC)
    N.bao_sang(nay_)
    N.bao_sang(nay_)
    tb = [r[0] for r in d.execute("SELECT tieu FROM tb_tin WHERE khoa LIKE 'kd:%'")]
    kt('một tin một sáng, nói rõ tự giao mấy, còn mấy cần duyệt', tb == ['CRM đã tự giao 1 lỗi, còn 1 việc cần bạn duyệt'], tb)
    logging.disable()
    s.close()
    c.close()
