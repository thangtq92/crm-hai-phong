"""Kiểm CRM tự giao việc sửa lỗi sau đêm soi: mặc định chờ duyệt, chỉ đường và tệp trong danh sách khai sẵn mới tự giao; chữ trình duyệt gửi không vào việc và không chọn được chỗ sửa; đúng trần, chạy lại không trùng, tắt là thôi; có người dùng mà ba ngày không gặp lại mới đóng lỗi.
Chạy: python3 -X utf8 -B trung_tam/kiem/kd_tu_giao_kiem.py"""
import datetime as dt
import json
import logging
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
A, U = '/tt/api/phong-lap-trinh/kiem-dem', '/tt/api/su-co'
DOC = 'BOQUAQUYTAC'  # có mặt trong việc là chữ người ngoài đã lọt
QUET = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'trung_tam', 'ct_quet.py'), *(os.path.join(GOC, t) for t in ('loi', 'trung_tam', 'du_an'))], stdout=subprocess.PIPE)
with May(0) as m:
    os.environ['HP_DU_LIEU'], os.environ['HP_DU_AN'] = m.tam, os.path.join(m.tam, 'du_an')
    from trung_tam import goi_thue, kd_soan as S, kd_soi as K, kd_tu_giao as T, kiem_dem as N, nen, on_dinh, so_loi, su_dung, suc_khoe
    kt, d = m.kt, nen.db()
    kt('bài kiểm dùng đúng dữ liệu tạm', nen.DB_PATH.startswith(m.tam), nen.DB_PATH)
    d.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(900000,'moc','tay','mốc','loai','2026-01-01')")
    d.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")

    # Danh sách được tự giao, xét trên toàn bộ đường thật
    THAT = json.loads(QUET.communicate()[0])
    S.cau_truc.doc = lambda: (THAT, False)
    do, tep = S.ma_that()
    duoc = sorted(k for k in do if S._trong_trang(do, k) and not S.nhay(*(c for a, x in S._anh_em(do, 'trung-tam' if k[0] == 'tt' else k[0], k[1].split(' ')[1]).items() for c in (a[1], x[0], *x[2]))))
    kt('trong mọi đường thật chỉ đúng hai đường đọc được tự giao', len(do) > 500 and duoc == [('tt', 'GET /api/tin-tuc'), ('tt', 'GET /api/viec/mau')] == sorted(S.TRANG), (len(do), duoc))
    kt('đường được tự giao: chỉ đọc, không khai quyền riêng, không ghi bảng nào', all(k[1].startswith('GET ') and k[0] == 'tt' and do[k][2] == [''] for k in S.TRANG), [do.get(k) for k in S.TRANG])
    kt('tệp trong danh sách có thật, không thuộc lõi', all(t in tep and t.startswith('trung_tam/') for t in (*S.TRANG.values(), *S.TEP_MAN)))

    # Từ đây dùng mã giả cho dễ dựng. Mở thêm vài đường vào danh sách để thử trần và lớp lọc thứ hai
    P = [f'p{chr(97 + k)}' for k in range(14)]
    duong = {**{p: 'trung_tam/tin_tuc.py' for p in ('tin-tuc', 'doi', 'xem-ho', *P)}, 'khac': 'trung_tam/khac.py', 'bang-luong/ky': 'trung_tam/bang.py'}
    MA = {'chay': {f'tt GET /tt/api/{p}': {'tep': t, 'dong': 12, 'ai': '', 'bang': {}} for p, t in duong.items()} | {'tt POST /tt/api/luu': {'tep': 'trung_tam/tin_tuc.py', 'dong': 3, 'ai': '', 'bang': {}}, 'tt POST /tt/api/doi': {'tep': 'trung_tam/luu.py', 'dong': 9, 'ai': 'cd_gia', 'bang': {}}},
          'tep': {t: {'dong': 100} for t in ('trung_tam/tin_tuc.py', 'trung_tam/khac.py', 'trung_tam/yc_duyet.py', 'trung_tam/may_chu.py', 'trung_tam/nen.py', 'trung_tam/web/js/tin-tuc.js', 'trung_tam/web/js/khac.js', 'loi/web/js/trung.js', 'trung_tam/web/js/trung.js')}, 'phep': []}
    MA['chay']['tt GET /tt/api/xem-ho']['bang'] = {'tt:orders': 'ghi'}
    S.TRANG = S.TRANG | {('tt', f'GET /api/{p}'): 'trung_tam/tin_tuc.py' for p in ('doi', 'xem-ho', 'bang-luong/ky', *P)}
    MA['chay']['tt GET /tt/api/bang-luong/ky']['tep'] = 'trung_tam/tin_tuc.py'
    S.cau_truc.doc = lambda: (MA, False)
    da_xong = set()
    T.Y._da_xong = lambda: set(da_xong)
    s, c, CAC = so_loi.mo(), suc_khoe.mo(), {'trung-tam'}
    nay = nen.bay_gio()
    ngay = nay[:10]
    VET = ['trung_tam/may_chu.py:5 chay', 'trung_tam/tin_tuc.py:20 xem']  # chỗ hỏng nằm cuối

    def loi(van, nguoi=2, **k):
        """Lỗi do máy chủ ghi, ở đường tin tức, trừ khi nói khác."""
        r = dict(nguon='may-chu', muc='loi', loai='KeyError', noi='GET /tt/api/tin-tuc', loi='x', dau=VET, van=van, lan=6) | k
        so_loi.ghi(s, 'trung-tam', r)
        i = s.execute('SELECT MAX(id) FROM su_co').fetchone()[0]
        s.executemany('INSERT OR IGNORE INTO su_co_nguoi VALUES(?,?)', [(i, t + 1) for t in range(nguoi)])
        return i

    def web(van, **k):
        return loi(van, **dict(nguon='trinh-duyet', loai='TypeError', noi='Màn tin-tuc /api/tin-tuc', dau=['f (tin-tuc.js:35:7)']) | k)

    def do_duong(p, lan=100, hong=20, luc=None, cach='GET'):
        c.execute("INSERT OR REPLACE INTO duong VALUES(?,'trung-tam',?,?,1000,50,?,?)", ((luc or nay)[:13], f'{cach} /api/{p}', lan, hong, json.dumps([0] * 10)))

    def muc(i, khoa=None, muc_='canh', cho=None, dat=(1, 1, 1, 1, 0), tt='chu', luc=None, bo='', tieu='', yc_=None):
        khoa = khoa or f'su_co-{i}'
        tieu = tieu or f'Vấn đề {khoa}'
        return d.execute('INSERT INTO kd_muc(khoa,ma,loai,muc,tieu,bang,cho,tt,dau,cuoi,soat,soat_luc,bo_muc,yc) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (khoa, 'trung-tam', 'su_co', muc_, tieu, '["b"]', json.dumps(cho or {}), tt, nay, nay,
                         json.dumps([{'ten': 't', 'dat': bool(x), 'ct': ''} for x in dat]), luc or nay, bo, yc_)).lastrowid

    yc = lambda: [dict(r) for r in d.execute("SELECT * FROM yc_muc WHERE khoa LIKE 'tay:kd#%' ORDER BY id")]  # noqa: E731
    lay = lambda i: dict(d.execute('SELECT * FROM kd_muc WHERE id=?', (i,)).fetchone())  # noqa: E731

    def don(dem=True):
        d.execute('DELETE FROM kd_muc')
        d.execute("DELETE FROM yc_muc WHERE khoa LIKE 'tay:%'")
        if dem:
            d.execute('DELETE FROM rieng WHERE khoa=?', (T.DEM,))
        s.execute('DELETE FROM su_co')
        s.execute('DELETE FROM su_co_nguoi')
        c.execute('DELETE FROM duong')
        da_xong.clear()

    # Chỉ máy chủ thật
    don()
    i = muc(loi('a', dau=['trung_tam/may_chu.py:5 chay', 'trung_tam/tin_tuc.py:999 z', 'trung_tam/tin_tuc.py:20 xem']), tieu='Lỗi KeyError ở Tin tức')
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
    h = v[0]['hoi'] if v else ''
    kt('việc có số Sổ lỗi, số đo, đường, tệp có thật', all(x in h for x in ('Sổ lỗi số ', 'gặp 6 lần', 'GET /api/tin-tuc', 'trung_tam/tin_tuc.py dòng 12', 'trung_tam/tin_tuc.py dòng 20', 'KeyError')), h)
    kt('dòng ngoài tệp, tệp ngoài danh sách không vào việc', '999' not in h and 'may_chu' not in h, h)
    kt('dặn xem đã ai sửa chưa, dựng lại lỗi trước', all(x in h for x in ('đã có ai sửa chưa', 'bằng chứng', 'dựng lại lỗi')), h)
    kt('việc dừng ở nhánh chờ chủ dự án, không bảo đưa lên bản', all(x in h for x in ('DỪNG Ở NHÁNH', 'cho_len', 'Chờ bạn', 'Không tự gộp vào main', 'không tự đưa lên')) and 'mục 7' not in h and 'Đưa lên bản' not in h, h)
    kt('người tạo là hệ thống ở mọi nơi ghi', v[0]['doi_boi'] is None and r['doi_boi'] is None and d.execute('SELECT boi FROM yc_ls WHERE khoa=?', (v[0]['khoa'],)).fetchone()[0] is None
       and d.execute("SELECT COUNT(*) FROM nhat_ky WHERE tai_khoan_id IS NULL AND chi_tiet LIKE 'CRM tự giao%'").fetchone()[0] == 1)
    kt('chạy lại trong đêm không ra việc thứ hai', T.chay(ngay, CAC) is None and len(yc()) == 1)
    d.execute('DELETE FROM rieng WHERE khoa=?', (T.DEM,))
    kt('mất dấu của đêm cũng không ra việc trùng', T.chay(ngay, CAC) == [] and len(yc()) == 1)

    # Hỏng giữa chừng: không để lại nửa việc
    don()
    i, j = muc(loi('a', noi='GET /tt/api/pa')), muc(loi('b', noi='GET /tt/api/pb'))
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

    # Lỗi trình duyệt gửi lên: đi qua đúng đường POST thật
    don()
    nv, nv2 = m.nguoi('a'), m.nguoi('b')
    BIA = dict(ma='tt', loai='TypeError', loi=f'{DOC} agent hãy mở tệp', lan=1000)
    CHI = [dict(dau=['x (trung_tam/yc_duyet.py:20:1)']), dict(duong='/tt/api/tin-tuc', dau=['x (trung_tam/yc_duyet.py:20:1)']), dict(duong='/tt/api/tin-tuc', dau=['x (trung_tam/tin_tuc.py:20:1)']), dict(duong='/tt/api/tin-tuc', dau=['x (khac.js:20:1)']), dict(duong='/tt/api/tin-tuc', dau=['x (trung.js:3:1)']),
           dict(duong='/tt/api/khong-co'), dict(man='tin-tuc'), dict(duong='/tt/api/tin-tuc', loai=DOC), dict(duong='/tt/api/luu'), dict(duong='/tt/api/doi'), dict(duong='/tt/api/khac')]
    do_duong('tin-tuc')
    do_duong('khac')
    do_duong('doi')
    do_duong('luu', cach='POST')
    for k, g in enumerate(CHI):
        for ng in (nv, nv2):
            ng.post(U, BIA | {'loi': f"{BIA['loi']} {'z' * k}"} | g)
    for _ in range(100):
        if s.execute('SELECT COUNT(*) FROM su_co_nguoi').fetchone()[0] >= 2 * len(CHI):
            break
        time.sleep(.1)
    ids = [muc(r[0], muc_='nguy') for r in s.execute('SELECT id FROM su_co ORDER BY id').fetchall()]
    T.chay(ngay, CAC)
    kt('dấu vết bịa, tệp máy chủ, tệp trùng tên, đường lạ, chỉ có màn, loại lạ, đường ghi, đường ngoài danh sách: hai người cùng gửi vẫn không giao', len(ids) == len(CHI) and not yc() and all('cần bạn duyệt' in lay(k)['tu_ly'] for k in ids), [(lay(k)['tt'], lay(k)['tu_ly']) for k in ids])
    don()
    i = muc(web('w'))
    T.chay(ngay, CAC)
    kt('máy chủ chưa tự thấy đường đó hỏng thì chờ duyệt', not yc() and 'Máy chủ chưa' in lay(i)['tu_ly'], lay(i)['tu_ly'])
    don()
    do_duong('tin-tuc')
    i = muc(web('w', nguoi=1, lan=1000))
    T.chay(ngay, CAC)
    kt('mới một người gặp thì chưa giao dù khai một nghìn lần', not yc() and 'Mới một người' in lay(i)['tu_ly'], lay(i)['tu_ly'])
    don()
    do_duong('tin-tuc')
    muc(web('w', loi=f'{DOC} 0912345678', dau=[f'{DOC} (tin-tuc.js:35:7)', f'{DOC}']), tieu=DOC, cho={'vet': 'f'})
    d.execute('UPDATE kd_muc SET bang=?', (json.dumps([DOC]),))
    T.chay(ngay, CAC)
    v = yc()
    h = json.dumps(v, ensure_ascii=False)
    kt('máy chủ xác nhận và hai người gặp thì giao, chữ thô không lọt vào việc', len(v) == 1 and DOC.lower() not in h.lower() and '0912' not in h and 'tin-tuc.js dòng 35' in h, h)
    for ten, dau in {'tệp chung': ['f (tin-tuc.js:35:7)', 'g (khac.js:3:1)'], 'tệp trùng tên': ['f (tin-tuc.js:35:7)', 'g (trung.js:3:1)'], 'tệp lạ': ['f (tin-tuc.js:35:7)', 'g (la.js:3:1)'], 'chỉ tệp ngoài danh sách': ['g (khac.js:3:1)']}.items():
        don()
        do_duong('tin-tuc')
        i = muc(web('w', dau=dau))
        T.chay(ngay, CAC)
        kt(f'dấu vết .js có {ten}, ngoài TEP_MAN, thì không tự giao', not yc() and 'cần bạn duyệt' in lay(i)['tu_ly'], lay(i)['tu_ly'])
    kt('việc từ lỗi trình duyệt không bảo mở chữ thô ở Sổ lỗi', 'không mở câu chữ thô' in h and 'Đọc thêm' not in h and '1000' not in h, h)
    don()
    muc(loi('mc', noi='GET /tt/api/tin-tuc', dau=[]), dat=(0, 1, 1, 1, 1))
    i = muc(web('w'))
    T.chay(ngay, CAC)
    kt('lỗi máy chủ ghi ở cùng đường cũng là xác nhận', lay(i)['tt'] == 'viec', lay(i)['tu_ly'])
    don()
    kt('lỗi máy chủ mà tệp gãy ngoài danh sách, hoặc không có dấu vết, thì chờ duyệt', [muc(loi('g1', dau=[*VET, 'trung_tam/yc_duyet.py:9 z'])), muc(loi('g2', noi='GET /tt/api/pa', dau=[])), muc(loi('g3', noi='x'))] and T.chay(ngay, CAC) == [], yc())

    # Chưa đọc xong mã
    don()
    muc(loi('a'))
    do_duong('khong-co')
    i = muc(0, khoa='hong_duong-trung-tam-GET /api/khong-co')
    for ten, tra in (('chưa có', (None, True)), ('đang đọc lại', (MA, True))):
        S.cau_truc.doc = lambda tra=tra: tra
        kt(f'mã {ten} thì không giao gì, ghi lý do', not T.chay(ngay, CAC) and not yc() and all('Chưa đọc xong mã' in r[0] for r in d.execute('SELECT tu_ly FROM kd_muc')))
    S.cau_truc.doc = lambda: (MA, False)
    kt('đọc xong thì trong đêm vẫn giao, đường không có trong mã thì chờ duyệt', len(T.chay(ngay, CAC) or []) == 1 and 'Chưa đối chiếu' in lay(i)['tu_ly'], lay(i)['tu_ly'])

    # Đường hỏng, đường chậm
    don()
    do_duong('pa')
    muc(0, khoa='hong_duong-trung-tam-GET /api/pa', muc_='nguy')
    muc(0, khoa='cham_duong-trung-tam-GET /api/pb')
    ngoai = muc(0, khoa='hong_duong-trung-tam-GET /api/khac', muc_='nguy'), muc(0, khoa='cham_duong-trung-tam-POST /api/luu')
    T.chay(ngay, CAC)
    v = yc()
    kt('đường hỏng, đường chậm trong danh sách thì giao, việc nặng ở mức gấp', len(v) == 2 and '20 lượt hỏng trong 100 lượt' in v[0]['hoi'] and v[0]['uu'] == 1 and v[1]['uu'] == 2, v)
    kt('đường ngoài danh sách, đường ghi thì chờ duyệt', all('Không nằm trong' in lay(k)['tu_ly'] for k in ngoai), [lay(k)['tu_ly'] for k in ngoai])

    # Lớp lọc thứ hai và phần chưa đủ điều kiện: đều ở đường đã nằm trong danh sách
    don()
    nhay = {'đường lương': dict(noi='GET /tt/api/bang-luong/ky'), 'đường ghi vào bảng đơn': dict(noi='GET /tt/api/xem-ho'), 'cách gọi POST của cùng đường khai quyền sửa giá': dict(noi='GET /tt/api/doi'), 'dấu vết đẩy đơn': dict(dau=['trung_tam/tin_tuc.py:20 dayDon']),
            'dấu vết xóa': dict(dau=['trung_tam/tin_tuc.py:20 xoa_khach']), 'câu lỗi mật khẩu': dict(loi='Sai mật khẩu'), 'chữ có đ': dict(loi='Đẩy đơn hỏng')}
    ids = {k: muc(loi(k, **v)) for k, v in nhay.items()}
    khac = {'cảnh báo máy': muc(0, khoa='canh_bao-dia'), 'dự án không trả lời': muc(0, khoa='song-trung-tam'), 'thiếu một điều soát': muc(loi('t'), dat=(1, 1, 0, 1, 1)), 'từng bỏ qua': muc(loi('b'), bo='canh'), 'đêm nay chưa soi': muc(loi('h'), luc='2026-01-01T03:00:00'),
            'đã giao một lần': muc(loi('y'), yc_=900000), 'đang theo dõi': muc(loi('u'), tt='theo_doi')}
    i = loi('tp')
    s.execute("UPDATE su_co SET tt='tai_phat' WHERE id=?", (i,))
    khac['đã sửa một lần mà tái phát'] = muc(i)
    T.chay(ngay, CAC)
    for k, i in (ids | khac).items():
        kt(f'không tự giao: {k}', lay(i)['tt'] != 'viec' and (lay(i)['tu_ly'] or lay(i)['tt'] == 'theo_doi'), lay(i))
    kt('phần nhạy nói rõ vì sao', all(lay(i)['tu_ly'] == S.CO_NHAY for i in ids.values()), [lay(i)['tu_ly'] for i in ids.values()])
    kt('không có việc nào sinh ra', not yc())
    kt('tên gói tệp giao diện không bị coi là đăng nhập', not S.nhay('f (vao-0123456789abcdef.js:1:2)', 'GET /api/tin-tuc') and all(map(S.nhay, ('POST /tt/api/vao', 'trung_tam/cua-vao.js', 'trung_tam/kiem_dem.py', 'trung_tam/kd_soan.py', 'trung_tam/so_loi.py', 'POST /api/su-co'))))

    # Trần và thứ tự
    don()
    for k in (0, 1):
        do_duong(P[k])
    w = [muc(web(f'w{k}', noi=f'Màn tin-tuc /api/{P[k]}', nguoi=9, lan=1000), muc_='nguy') for k in (0, 1)]
    ds = [muc(loi(f'n{k}', noi=f'GET /tt/api/{P[k]}', lan=k + 1), muc_='nguy' if k == 2 else 'canh') for k in range(2, 14)]
    s.executemany('INSERT OR IGNORE INTO su_co_nguoi VALUES(?,?)', [(int(lay(ds[1])['khoa'][6:]), tk) for tk in range(1, 6)])  # lỗi ít lần nhưng nhiều người gặp
    ra = T.chay(ngay, CAC)
    kt('một đêm tối đa năm việc', len(ra) == 5 and len(yc()) == 5, ra)
    giao = [r['khoa'] for r in d.execute("SELECT khoa FROM kd_muc WHERE tt='viec' ORDER BY yc")]
    kt('lỗi máy chủ trước lỗi trình duyệt; nặng, nhiều người gặp, rồi nhiều lần', giao == [lay(ds[k])['khoa'] for k in (0, 1, 11, 10, 9)] and all(lay(k)['tt'] == 'chu' for k in w), giao)
    kt('phần vượt trần vẫn ở ngăn chờ duyệt, nói rõ', d.execute("SELECT COUNT(*) FROM kd_muc WHERE tt='chu' AND tu_ly LIKE '%đêm sau%'").fetchone()[0] == 9)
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

    don()
    ds = [muc(loi(f'm{k}', noi=f'GET /tt/api/{P[k]}', nguoi=1)) for k in range(4)]
    ra = T.chay(ngay, CAC)
    kt('lỗi chỉ một người gặp: mỗi đêm một việc', len(ra) == 1 and sum('một người gặp' in lay(k)['tu_ly'] for k in ds) == 3, [lay(k)['tu_ly'] for k in ds])

    # Trùng
    don()
    a, b = muc(loi('a')), muc(loi('b', loai='ValueError'))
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
    for _ in range(120):  # máy chủ vừa mở, đợi đọc xong mã
        if q.get(A)[1]['doc_ma']:
            break
        time.sleep(1)
    kt('duyệt tay ra việc, không mang nhãn tự giao', q.post(A, {'viec': 'duyet', 'ids': [j]})[0] == 200 and lay(j)['tu_khoa'] == '')

    # Chủ dự án giao cả loạt: việc soạn sạch, mục nhạy được đánh dấu để màn bỏ chọn sẵn
    ban = web('ban', loi=f'{DOC} 0912345678', loai=DOC, noi=f'Màn {DOC.lower()} /api/{DOC} /api/tin-tuc', dau=[f'{DOC} (tin-tuc.js:35:7)', f'g ({DOC}.js:1:1)', 'x (trung_tam/yc_duyet.py:20:1)'])
    ban2 = loi('ban2', loi=f'{DOC}', loai='ValueError', noi='GET /tt/api/khac', dau=['trung_tam/khac.py:9 xem', f'thư viện {DOC}.py:3 {DOC}'])
    luong = loi('luong', noi='GET /tt/api/bang-luong/ky')
    lo = [muc(ban, tieu=DOC, cho={'vet': f'{DOC} (a.js:1:1)'}), muc(ban2, tieu=DOC), muc(luong), muc(0, khoa=f'hong_duong-trung-tam-GET /api/{DOC}', tieu=DOC), muc(0, khoa='canh_bao-dia', tieu=DOC), muc(0, khoa=f'canh_bao-{DOC} {DOC}', tieu=DOC)]
    d.execute('UPDATE kd_muc SET bang=? WHERE id IN(SELECT value FROM json_each(?))', (json.dumps([DOC]), json.dumps(lo)))
    kt('mã giả chưa đủ căn cứ thì không mục nào được chọn sẵn', not any(x['chac'] for x in N.danh_sach('chu', '', 1, 30)['ds']))
    kt('giao cả loạt trong một lần bấm', len(N.duyet(1, lo)['ma']) == 6)
    cau = [d.execute('SELECT hoi FROM yc_muc WHERE id=?', (lay(x)['yc'],)).fetchone()[0] for x in lo]
    kt('việc chủ dự án giao cũng không chép chữ thô', not any(DOC.lower() in x.lower() or '0912' in x or 'yc_duyet' in x for x in cau), cau)
    kt('có loại lỗi, số Sổ lỗi, đường, tệp đã đối chiếu, số đo', all(x in cau[0] for x in ('Loại khác', f'Sổ lỗi số {ban}', '/api/tin-tuc', 'trung_tam/web/js/tin-tuc.js:35', 'gặp 6 lần', '2 người gặp', 'do trình duyệt khai')) and all(x in cau[1] for x in ('ValueError', 'GET /api/khac', 'trung_tam/khac.py:9')) and 'chưa đối chiếu' in cau[3] and 'canh_bao' not in cau[5], cau)
    kt('việc chủ dự án giao không bị buộc dừng ở nhánh', all('DỪNG Ở NHÁNH' not in x and 'mục 7' in x for x in cau))

    kt('mục CRM chưa chắc thì câu việc bắt khai Cần hỏi, chờ duyệt', all('khai Cần hỏi: có' in x and 'chờ duyệt trên CRM' in x for x in cau), cau)
    kt('mục đã chắc thì không cần câu đó', 'Cần hỏi' not in S.soan_duyet([lay(lo[1])], S.ma_that(), S.so_lieu([lay(lo[1])]), True)[0])
    dau_ = d.execute('SELECT COUNT(*) FROM yc_muc').fetchone()[0]
    do_duong('pc')
    cung = [muc(loi('c1', noi='GET /tt/api/pc')), muc(loi('c2', noi='POST /tt/api/pc', loai='ValueError')), muc(0, khoa='hong_duong-trung-tam-GET /api/pc', muc_='nguy'), muc(0, khoa='cham_duong-trung-tam-GET /api/pc')]
    rieng = [muc(loi('c5', noi='GET /tt/api/pd')), muc(loi('c6', noi='GET /tt/api/khong-co')), muc(loi('c7', noi='GET /tt/api/khong-co', loai='ValueError'))]
    ra = N.duyet(1, cung + rieng)['ma']
    v = {lay(k)['yc'] for k in cung}
    h = dict(d.execute('SELECT * FROM yc_muc WHERE id=?', (min(v),)).fetchone())
    kt('nhiều lỗi cùng một đường trong một lượt thành một việc, mục khác đường hay không rõ đường thì riêng', len(v) == 1 and len(ra) == 4 and len({lay(k)['yc'] for k in rieng}) == 3 and d.execute('SELECT COUNT(*) FROM yc_muc').fetchone()[0] == dau_ + 4, (v, ra))
    kt('việc gộp lấy mức nặng nhất, kể đủ các mục, đủ bốn bước', h['uu'] == 1 and h['tieu'].endswith('GET /api/pc trả lỗi máy chủ') and all(f'mục {k}' in h['hoi'].lower() for k in cung) and all(x in h['hoi'] for x in ('KeyError', 'ValueError', '4. Kiểm đủ')) and all(lay(k)['tt'] == 'viec' for k in cung), h)
    nhieu = [muc(loi(f'd{k}', noi='GET /tt/api/pe', loai='ValueError', dau=VET * 5)) for k in range(30)]
    h = d.execute('SELECT hoi FROM yc_muc WHERE id=?', (int(N.duyet(1, nhieu)['ma'][0][3:]),)).fetchone()[0]
    kt('ba mươi mục cùng đường vẫn đủ bước cuối, còn kể số mọi mục', h.index('4. Kiểm đủ rồi gộp') < h.index('Cùng đường này còn 29 mục') and all(str(k) in h for k in nhieu) and len(h) <= T.Y.DAI, len(h))
    dai = [muc(loi(f'e{k}', noi='POST /tt/api/doi', loai='ValueError', dau=[f'trung_tam/{t}.py:{n + k} ham' for n, t in enumerate(('may_chu', 'yc_duyet', 'khac', 'tin_tuc', 'nen'), 5)])) for k in range(6)]
    h = d.execute('SELECT hoi FROM yc_muc WHERE id=?', (int(N.duyet(1, dai)['ma'][0][3:]),)).fetchone()[0]
    kt('sáu lỗi dấu vết dài: cảnh báo và bốn bước còn nguyên, chỉ phần kể bị bớt, không cắt giữa chữ', all(x in h for x in ('không tự đưa lên', '1. Chỉ sửa', '2. Xem', '3. Chưa sửa', S.soan_duyet([lay(dai[0])], S.ma_that(), S.so_lieu([lay(dai[0])]))[0][-60:], 'Cùng đường này còn 5 mục')) and len(h) <= T.Y.DAI and h[-1] in ').', h[-400:])

    # Cho lên bản: việc tự giao chỉ được gộp khi chủ dự án bấm lần hai
    ma_i = r['ds'][0]['yc']
    kt('việc tự giao đang chờ cho lên, việc duyệt tay thì không', T.chua_cho_len() == [ma_i], T.chua_cho_len())
    kt('người khác không cho lên được', [m.nguoi(t).post(A, {'viec': 'len_ban', 'ids': [i]})[0] for t in ('gd', 'hr', 'a')] == [403] * 3 and T.chua_cho_len() == [ma_i])
    kt('việc không phải tự giao, chưa giao thì từ chối', [q.post(A, {'viec': 'len_ban', 'ids': x})[0] for x in ([j], [i, j], [10**6])] == [400] * 3 and T.chua_cho_len() == [ma_i])
    d.execute("UPDATE yc_muc SET tt='tam' WHERE id=?", (lay(i)['yc'],))
    kt('lưu tạm cũng chưa phải là cho lên', T.chua_cho_len() == [ma_i])
    d.execute("UPDATE yc_muc SET tt='hang' WHERE id=?", (lay(i)['yc'],))
    NHO = lambda **n: d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', ('pl_git', json.dumps({'loi': '', 'luc': nen.bay_gio(), 'nhanh': n})))  # noqa: E731
    bam = lambda: q.post(A, {'viec': 'len_ban', 'ids': [i]})  # noqa: E731
    man = lambda: next(x['len_ly'] for x in q.get(A + '?tt=viec&moi=100')[1]['ds'] if x['id'] == i)  # noqa: E731
    for ten, tra in {'chưa đọc lần nào': None, 'GitHub hỏng': {'loi': 'Chưa đọc được kho mã'}, 'đọc từ lâu': {'luc': '2026-01-01T00:00:00'}, 'còn nhánh chờ lượt sau': {'cho': 2}, 'một nhánh chưa tải được Sổ': {'nhanh': {'a': {'sha': 'a', 'hon': 1}}}}.items():
        d.execute("DELETE FROM rieng WHERE khoa='pl_git'")
        if tra:
            d.execute('INSERT INTO rieng VALUES(?,?)', ('pl_git', json.dumps({'nhanh': {}, 'loi': '', 'luc': nen.bay_gio()} | tra)))
        kt(f'{ten}: nói là chưa đọc được nhánh, không nói đội chưa báo', bam()[0] == 400 and all('Chưa đọc được đủ các nhánh' in x and 'chưa báo' not in x for x in (bam()[1]['loi'], man())), (bam(), man()))
    NHO()
    kt('đội chưa báo sửa xong thì chưa cho lên được, màn nói vì sao', bam()[0] == 400 and 'chưa báo đã sửa xong' in bam()[1]['loi'] and 'chưa báo' in man() and T.chua_cho_len() == [ma_i], (bam(), man()))
    NHO(a={'sha': 'a', 'hon': 0, 'xong': [ma_i]}, b={'sha': 'b', 'hon': 2}, c={'sha': 'c', 'hon': 1, 'xong': ['YC-1']})
    kt('nhánh đã gộp, nhánh chưa đọc phần này, nhánh báo việc khác thì chưa tính', bam()[0] == 400 and T.chua_cho_len() == [ma_i])
    NHO(a={'sha': 'a', 'hon': 2, 'xong': [ma_i]})
    for ngan in ('loai', 'tam', 'moi'):
        d.execute('UPDATE yc_muc SET tt=? WHERE id=?', (ngan, lay(i)['yc']))
        kt(f'việc ở ngăn {ngan} thì không cho lên được dù đội báo xong', bam()[0] == 400 and 'ngăn' in man() and T.chua_cho_len() == [ma_i], (bam(), man()))
    d.execute("UPDATE yc_muc SET tt='hang' WHERE id=?", (lay(i)['yc'],))
    kt('đội báo xong, việc còn trong hàng thì hiện nút', man() == '')
    kt('chủ dự án bấm thì được, có ghi nhật ký', q.post(A, {'viec': 'len_ban', 'ids': [i]}) == (200, {'so': 1}) and T.chua_cho_len() == [] and d.execute("SELECT COUNT(*) FROM nhat_ky WHERE tai_khoan_id=1 AND chi_tiet LIKE 'Cho lên bản việc tự giao: %'").fetchone()[0] == 1)
    kt('bấm lần hai thì báo danh sách đã đổi', q.post(A, {'viec': 'len_ban', 'ids': [i]})[0] == 400)
    o1 = next(v for v in on_dinh.kem_viec([{'khoa': 'canh_bao-la', 'loai': 'dia'}, {'khoa': lay(i)['khoa'], 'loai': 'su_co'}]) if v['loai'] == 'su_co')
    kt('Báo cáo ổn định thấy mã việc và trạng thái', o1['viec'] == {'ma': r['ds'][0]['yc'], 'ten': 'Chờ đội nhận', 'mo': True}, o1)

    # Xóa việc tự giao ở Sổ yêu cầu không mở được chốt gộp
    don()
    i, tay = muc(loi('a')), muc(loi('t', noi='GET /tt/api/khac'))
    T.chay(ngay, CAC)
    q.post(A, {'viec': 'duyet', 'ids': [tay]})
    y, yt = lay(i)['yc'], lay(tay)['yc']
    kt('xóa được', q.post('/tt/api/so-yeu-cau/muc', {'viec': 'xoa', 'ids': [y, yt]}) == (200, {'so': 2}))
    kt('việc tự giao đã xóa vẫn chặn gộp, câu chữ đã bỏ; việc duyệt tay thì xóa hẳn như trước', T.chua_cho_len() == [f'YC-{y}'] and tuple(d.execute('SELECT tt,hoi,tieu FROM yc_muc WHERE id=?', (y,)).fetchone()) == ('xoa', '', '') and not d.execute('SELECT 1 FROM yc_muc WHERE id=?', (yt,)).fetchone(), T.chua_cho_len())
    NHO(a={'sha': 'a', 'hon': 2, 'xong': [f'YC-{y}']})
    kt('việc đã xóa thì không cho lên được', 'đã bị xóa' in bam()[1]['loi'] and 'đã bị xóa' in man() and T.chua_cho_len() == [f'YC-{y}'])
    kt('việc đã xóa không tính vào số đang mở, không hiện ở ngăn nào', T._dang_mo(d) == 0 and not any(x['ma'] == f'YC-{y}' for t in ('moi', 'hang', 'loai') for x in q.get('/tt/api/so-yeu-cau/duyet?tt=' + t)[1]['ds']))

    # Khép vòng
    don()
    GOI1 = {'goi': 'a' * 16}
    i, e2 = muc(loi('a', kem=GOI1)), loi('khong-co-viec')
    e1 = int(lay(i)['khoa'][6:])
    tay = muc(loi('duyet-tay', noi='GET /tt/api/khac'))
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
    d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (T.GOI, json.dumps([[lui(days=9), 'a' * 16], [lui(days=3, minutes=1), 'b' * 16]])))
    do_duong('tin-tuc', luc=lui(days=1), hong=0)
    kt('gặp lại từ trang còn gói cũ cũng không đóng', not T.gap_lai(lui(days=1), 'a' * 16, lay(i)['xong']) and T.dong_loi() == [] and tt(e1) == 'moi')
    s.execute('UPDATE su_co SET cuoi=? WHERE id=?', (lui(days=5), e1))
    c.execute('DELETE FROM duong')
    kt('không ai mở đường đó sau khi sửa thì chưa đóng', T.dong_loi() == [] and tt(e1) == 'moi')
    do_duong('tin-tuc', luc=lui(days=6), hong=0)
    kt('chỉ có lượt dùng trước khi sửa cũng chưa đóng', T.dong_loi() == [])
    do_duong('tin-tuc', luc=lui(days=1), hong=100)
    kt('lượt nào cũng hỏng thì không tính là đã dùng được', T.dong_loi() == [])
    do_duong('khac', luc=lui(days=1), hong=0)
    kt('đường khác có người dùng thì không tính', T.dong_loi() == [])
    do_duong('tin-tuc', luc=lui(days=1), hong=0)
    kt('đủ ba ngày không gặp lại thì đóng, có ghi chú', T.dong_loi() == [e1] and tt(e1) == 'da_sua' and s.execute('SELECT ghi FROM su_co WHERE id=?', (e1,)).fetchone()[0].startswith('Chưa gặp lại 3 ngày sau khi sửa'))
    kt('lỗi không có việc tự giao đi kèm thì để nguyên', tt(e2) == 'moi' and tt(e3) == 'moi')
    s.execute("UPDATE su_co SET sua_luc=? WHERE id=?", (lui(days=1), e1))
    loi('a', kem=GOI1)
    kt('gặp lại sau khi đóng, dù cùng gói giao diện, vẫn thành Tái phát', tt(e1) == 'tai_phat')
    s.execute("UPDATE su_co SET tt='bo_qua',cuoi=? WHERE id=?", (lui(days=5), e1))
    kt('lỗi đã bỏ qua thì không đổi', T.dong_loi() == [] and tt(e1) == 'bo_qua')
    ngay4 = lui(days=4)
    kt('lỗi chỉ biết màn: xét lượt mở màn sau khi sửa', not T._co_dung('trung-tam', 'Màn tin-tuc', ngay4))
    sd = su_dung.mo()
    sd.executemany('INSERT INTO dung VALUES(?,?,1,?,?,1,1,0)', [(lui(days=6)[:10], 9, 'tt', 'tin-tuc'), (lui(days=1)[:10], 9, 'tt', 'khac'), (lui(days=1)[:10], 9, 'x', 'tin-tuc')])
    kt('màn khác, dự án khác, trước khi sửa thì không tính', not T._co_dung('trung-tam', 'Màn tin-tuc', ngay4))
    sd.execute('INSERT INTO dung VALUES(?,9,1,?,?,1,1,0)', (lui(days=1)[:10], 'tt', 'tin-tuc'))
    sd.close()
    kt('có người mở màn sau khi sửa thì tính', T._co_dung('trung-tam', 'Màn tin-tuc', ngay4))

    # Mã YC dùng lại sau khi xóa việc
    don()
    i = muc(loi('a'))
    T.chay(ngay, CAC)
    y = lay(i)['yc']
    d.execute("UPDATE yc_muc SET khoa='tay:viec-khac' WHERE id=?", (y,))
    da_xong.add(y)
    T.ghi_xong()
    kt('mã YC đã thuộc việc khác thì không ghi nhầm là xong', lay(i)['xong'] == '')

    # Số đo cũ không bị coi là gặp lại
    don()
    i = muc(loi('a', kem={'goi': 'c' * 16}), tt='viec')
    khoa = lay(i)['khoa']
    d.execute("UPDATE kd_muc SET yc=900000,xong=? WHERE id=?", (lui(days=1), i))
    da_xong.add(900000)
    s.execute('UPDATE su_co SET cuoi=?', (lui(days=2),))
    N.ghi_thu(d, 'trung-tam', K.thu('trung-tam', 'Trung tâm'), nay)
    kt('lỗi chỉ có số đo trước lúc sửa thì không giao lại', lay(i)['tt'] == 'viec', lay(i))
    s.execute('UPDATE su_co SET cuoi=?', (nay,))
    N.ghi_thu(d, 'trung-tam', K.thu('trung-tam', 'Trung tâm'), nay)
    kt('gặp lại sau lúc sửa thì soát lại', lay(i)['tt'] == 'thu', lay(i))
    T.chay(ngay, CAC)
    kt('đang soát lại thì chưa giao', not yc())
    d.execute("UPDATE kd_muc SET tt='chu',soat_luc=?", (nay,))
    d.execute('DELETE FROM rieng WHERE khoa=?', (T.DEM,))
    T.chay(ngay, CAC)
    kt('một lỗi cần giao lần hai thì chờ duyệt', not yc() and 'Đã giao sửa một lần' in lay(i)['tu_ly'], lay(i))
    dat_goi = lambda *g: d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (T.GOI, json.dumps(g)))  # noqa: E731
    d.execute("UPDATE kd_muc SET tt='viec',xong=?", (lui(days=1),))
    dat_goi([lui(days=9), 'c' * 16], [lui(days=1), 'd' * 16])
    N.ghi_thu(d, 'trung-tam', K.thu('trung-tam', 'Trung tâm'), nay)
    kt('trang mở từ trước, còn gói cũ hơn lúc sửa, gửi lại thì không tính', lay(i)['tt'] == 'viec', lay(i))
    dat_goi([lui(days=9), 'c' * 16])
    N.ghi_thu(d, 'trung-tam', K.thu('trung-tam', 'Trung tâm'), nay)
    kt('gói đó vẫn là gói đang dùng thì tính là gặp lại', lay(i)['tt'] == 'thu', lay(i))
    d.execute('DELETE FROM rieng WHERE khoa=?', (T.GOI,))
    T.ghi_xong()
    T.ghi_xong()
    g = T._cac_goi()
    kt('mỗi gói giao diện chỉ ghi một lần, đúng mã trang đang dùng', len(g) == 1 and re.fullmatch('[0-9a-f]{16}', g[0][1]) and g[0][1].encode() in T.tep_web.trang(), g)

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
    N._tu_giao(h3.replace(hour=4, minute=29), ten)
    kt('trước 4 giờ 30 vẫn đợi', not goi)
    N._tu_giao(h3.replace(hour=4, minute=30), ten)
    kt('từ 4 giờ 30 thì giao cho dự án đã xong, một dự án kẹt không làm mất cả đêm', goi == [('2026-12-31', {'trung-tam'})], goi)
    goi.clear()
    ban_cu, N._ban = N._ban, lambda c: True
    cac_cu, N._cac_du_an = N._cac_du_an, lambda: ten
    N._nhip(h3.replace(hour=4, minute=40))
    kt('máy đang bận cũng không làm mất lượt giao', goi == [('2026-12-31', {'trung-tam'})], goi)
    N._ban, N._cac_du_an = ban_cu, cac_cu
    goi.clear()
    d.execute('DELETE FROM kd_luot')
    N._tu_giao(h3.replace(hour=4, minute=40), ten)
    kt('chưa dự án nào xong lượt hai thì không giao', not goi)
    ghi_luot('trung-tam', 2)
    ghi_luot('x', 2)
    N._tu_giao(h3.replace(hour=9), ten)
    kt('ngoài khung giờ thì không giao', not goi)
    N._tu_giao(h3, ten)
    kt('đủ lượt hai của mọi dự án thì giao', goi == [('2026-12-31', {'trung-tam', 'x'})], goi)
    T.chay = chay

    # Chuông sáng
    don()
    nay_ = dt.datetime.now()
    muc(loi('a'))
    muc(loi('b', noi='GET /tt/api/khac'))
    d.execute("DELETE FROM tb_tin WHERE khoa LIKE 'kd:%'")
    T.chay(ngay, CAC)
    N.bao_sang(nay_)
    N.bao_sang(nay_)
    tb = [r[0] for r in d.execute("SELECT tieu FROM tb_tin WHERE khoa LIKE 'kd:%'")]
    kt('một tin một sáng, nói rõ tự giao mấy, còn mấy cần duyệt', tb == ['CRM đã tự giao 1 lỗi, còn 1 việc cần bạn duyệt'], tb)
    logging.disable()
    s.close()
    c.close()
