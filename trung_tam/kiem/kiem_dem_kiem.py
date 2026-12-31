"""Kiểm Kiểm soát lỗi ban đêm: chỉ soi trong khung 0h tới 5h, đủ hai lượt mới đưa lên, thiếu bằng chứng thì không đưa, chưa duyệt thì không có việc nào sinh ra, duyệt hai lần không ra hai việc, không đổi gì ở Sổ lỗi.
Chạy: python3 -X utf8 -B trung_tam/kiem/kiem_dem_kiem.py"""
import datetime as dt
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
A, D = '/tt/api/phong-lap-trinh/kiem-dem', '/tt/api/so-yeu-cau/duyet'
with May(0) as m:
    os.environ['HP_DU_LIEU'], os.environ['HP_DU_AN'] = m.tam, os.path.join(m.tam, 'du_an')
    from trung_tam import kd_soan, kd_soi as K, kiem_dem as N, nen, so_loi, suc_khoe
    kt = m.kt
    kt('bài kiểm dùng đúng dữ liệu tạm', nen.DB_PATH.startswith(m.tam), nen.DB_PATH)
    d = nen.db()
    kd_soan.cau_truc.doc = lambda: ({'chay': {'tt GET /tt/api/hong-nang': {'tep': 'trung_tam/nen.py', 'dong': 12, 'ai': '', 'bang': {}}}, 'tep': {'trung_tam/nen.py': {'dong': 99}}, 'phep': []}, False)
    d.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(900000,'moc','tay','mốc','loai','2026-01-01')")  # mã nhỏ trùng việc thật Sổ yêu cầu đã ghi xong

    # Khung giờ và thứ tự
    g = lambda h, p=0: dt.datetime(2026, 12, 31, h, p)  # noqa: E731
    ds = ['trung-tam', 'an-cung']
    kt('ngoài 0h tới 5h không soi, kể cả khi còn dở', not any(N.viec_ke(g(h, p), ds, {}) for h in range(5, 24) for p in (0, 59)))
    kt('trong khung thì soi lượt một từng dự án', N.viec_ke(g(0), ds, {}) == ('trung-tam', 1) and N.viec_ke(g(0, 1), ds, {('trung-tam', 1): g(0).isoformat()}) == ('an-cung', 1) and N.viec_ke(g(4, 59), ds, {}))
    mot = {(x, 1): g(0, 5).isoformat() for x in ds}
    kt('lượt hai chờ tới 3h', N.viec_ke(g(2, 59), ds, mot) is None and N.viec_ke(g(3), ds, mot) == ('trung-tam', 2))
    kt('lượt hai cách lượt một đủ lâu', N.viec_ke(g(4), ds, {(x, 1): g(3, 45).isoformat() for x in ds}) is None)
    kt('đủ hai lượt thì thôi', N.viec_ke(g(4), ds, mot | {(x, 2): g(3).isoformat() for x in ds}) is None)
    c = suc_khoe.mo()
    c.execute('DELETE FROM may')
    kt('chưa đo được máy thì chưa soi', N._ban(c))
    c.execute("INSERT INTO may VALUES('2999-01-01T00:00',20,50,10,0,'{}')")
    kt('máy rảnh thì soi, máy bận thì nhường', not N._ban(c) and c.execute("UPDATE may SET cpu=95") and N._ban(c))

    kt('cảnh báo về đúng dự án, tên lồng nhau không nhầm', [K.cua_du_an(k, ['an', 'an-cung']) for k in ('sao-an-cung', 'khoa-an-cung-bi-mat.json', 'sao-an', 'cpu')] == ['an-cung', 'an-cung', 'an', 'trung-tam'])

    # Thu thật trên số dựng sẵn
    s = so_loi.mo()
    s.execute('DELETE FROM su_co')
    loi = lambda van, **k: so_loi.ghi(s, 'trung-tam', dict(nguon='may-chu', muc='loi', loai='KeyError', noi='GET /api/' + van, loi='x', dau=['f (a.py:1)'], van=van) | k)  # noqa: E731
    loi('nhieu', lan=6)
    loi('mot-lan')
    loi('mang', nguon='trinh-duyet', loai='TimeoutError', lan=3)
    gio, o = nen.bay_gio()[:13], json.dumps([0] * 10)
    c.execute('DELETE FROM duong')
    c.execute('DELETE FROM canh_bao')
    c.execute("INSERT INTO duong VALUES(?,'trung-tam','GET /api/hong-nang',100,1000,50,20,?)", (gio, o))
    c.execute("INSERT INTO duong VALUES(?,'trung-tam','GET /api/khoe',100,1000,50,1,?)", (gio, o))
    c.execute("INSERT INTO duong VALUES(?,'du-an-khac','GET /api/khac',100,1000,50,50,?)", (gio, o))
    c.execute("INSERT INTO canh_bao(khoa,muc,tieu,ct,mo,cuoi) VALUES('dia','canh','Ổ đĩa đã dùng 86%','Còn 5 GB',?,?)", (nen.bay_gio(), nen.bay_gio()))
    truoc = [tuple(r) for r in s.execute('SELECT * FROM su_co ORDER BY id')]
    v = K.thu('trung-tam', 'Trung tâm')
    kt('thu đủ: ba lỗi, một đường hỏng, một cảnh báo, không lẫn dự án khác', len(v) == 5 and not any('khac' in r['khoa'] or 'khoe' in r['khoa'] for r in v), [r['khoa'] for r in v])

    N.mot_luot('trung-tam', 'Trung tâm', 1)
    dem = lambda: dict(d.execute('SELECT tt,COUNT(*) FROM kd_muc GROUP BY tt').fetchall())  # noqa: E731
    yc = lambda: d.execute('SELECT COUNT(*) FROM yc_muc').fetchone()[0]  # noqa: E731
    dau = yc()
    kt('sau lượt một chưa gì tới tay chủ dự án', dem() == {'thu': 5}, dem())
    N.mot_luot('trung-tam', 'Trung tâm', 2)
    kt('đủ bằng chứng mới lên, gặp một lần hay lỗi mạng thì theo dõi', dem() == {'chu': 3, 'theo_doi': 2}, [tuple(r) for r in d.execute('SELECT khoa,tt,ly FROM kd_muc')])
    kt('soi xong không tự tạo việc', yc() == dau)
    kt('soi không đổi gì ở Sổ lỗi', truoc == [tuple(r) for r in s.execute('SELECT * FROM su_co ORDER BY id')])

    # Quyền
    kt('chủ hệ thống khác không xem, không duyệt được', m.nguoi('chu').get(A)[0] == 403 and m.nguoi('chu').post(A, {'viec': 'duyet', 'ids': [1]})[0] == 403)
    kt('vai khác 403', [m.nguoi(t).get(A)[0] for t in ('gd', 'hr', 'a')] == [403] * 3)
    d.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    ma, r = q.get(A)
    kt('màn trả đủ bằng chứng, năm điều soát, hướng làm', ma == 200 and r['tong'] == 3 and all(x['bang'] and len(x['soat']) == 5 and x['pa']['b'] for x in r['ds']), str(r)[:400])
    kt('mục nặng đứng trước', [x['muc'] for x in r['ds']] == sorted((x['muc'] for x in r['ds']), reverse=True))
    kt('lọc và phân trang', q.get(A + '?tt=theo_doi')[1]['tong'] == 2 and len(q.get(A + '?moi=1')[1]['ds']) == 1 and q.get(A + '?tt=la')[0] == 400 and q.get(A + '?ma=an-cung')[1]['tong'] == 0)

    # Duyệt
    cu, N.kd_soan.cau_truc.doc = N.kd_soan.cau_truc.doc, lambda: (None, True)
    try:
        N.duyet(1, [r['ds'][0]['id']])
        ly = ''
    except nen.Loi as e:
        ly = e.msg
    kt('chưa đọc xong mã thì nói chờ, không tạo việc cụt', 'đang đọc mã' in ly and yc() == dau and not N.danh_sach('chu', '', 1, 30)['doc_ma'], ly)
    N.kd_soan.cau_truc.doc = cu
    for _ in range(120):  # máy chủ vừa mở, đợi đọc xong mã
        if q.get(A)[1]['doc_ma']:
            break
        time.sleep(1)
    m1 = dict(d.execute("SELECT * FROM kd_muc WHERE khoa LIKE 'hong_duong-%'").fetchone())
    cau = kd_soan.soan_duyet([m1], kd_soan.ma_that(), kd_soan.so_lieu([m1]))
    kt('câu việc nêu đường, tệp, số đo', 'GET /api/hong-nang' in cau[1] and all(x in cau[0] for x in ('20 lượt hỏng trong 100 lượt', 'trung_tam/nen.py dòng 12')), cau)
    td = d.execute("SELECT id FROM kd_muc WHERE tt='theo_doi'").fetchone()[0]
    i = next(x['id'] for x in r['ds'] if 'hong-nang' in x['tieu'])
    kt('mục chưa đạt soát thì không duyệt được', q.post(A, {'viec': 'duyet', 'ids': [td]})[0] == 400 and yc() == dau)
    kt('một mục sai thì không tạo việc nào', q.post(A, {'viec': 'duyet', 'ids': [i, td]})[0] == 400 and yc() == dau)
    kq = []
    ls = [threading.Thread(target=lambda: kq.append(q.post(A, {'viec': 'duyet', 'ids': [i]})[0])) for _ in range(4)]
    [t.start() for t in ls]
    [t.join() for t in ls]
    kt('bấm bốn lần cùng lúc chỉ ra một việc', sorted(kq) == [200, 400, 400, 400] and yc() == dau + 1, (kq, yc()))
    v1 = dict(d.execute('SELECT * FROM yc_muc ORDER BY id DESC LIMIT 1').fetchone())
    kt('việc vào ngăn chờ đội nhận, ghi ai duyệt; đường không có trong mã thì không chép', v1['tt'] == 'hang' and v1['uu'] == 1 and 'chưa đối chiếu' in v1['hoi'] and 'hong-nang' not in v1['hoi'] and v1['doi_boi'] == 1, v1)
    j = next(x['id'] for x in r['ds'] if x['loai'] == 'dia')
    kt('bỏ qua phải có lý do', q.post(A, {'viec': 'bo', 'ids': [j], 'ly': ''})[0] == 400 and q.post(A, {'viec': 'bo', 'ids': [j], 'ly': 'Đang nâng ổ'})[0] == 200)
    kt('thân gửi lạ thì từ chối', [q.post(A, b)[0] for b in ({}, {'viec': 'la', 'ids': [1]}, {'viec': 'duyet', 'ids': 'x'}, {'viec': 'duyet', 'ids': [10**6]})] == [400] * 4)

    # Đêm sau
    muc = lambda k: tuple(d.execute('SELECT tt,ly FROM kd_muc WHERE khoa=?', (k,)).fetchone())  # noqa: E731
    d.execute('DELETE FROM kd_luot')
    N.mot_luot('trung-tam', 'Trung tâm', 1)
    kt('mục đang chờ duyệt không biến mất giữa đêm', dem().get('chu') == 1, dem())
    c.execute('DELETE FROM duong')
    s.execute("UPDATE su_co SET tt='bo_qua' WHERE noi LIKE '%mot-lan'")
    N.mot_luot('trung-tam', 'Trung tâm', 2)
    kt('mục đã bỏ qua, đã tạo việc không quay lại', muc('canh_bao-dia')[0] == 'bo' and muc('hong_duong-trung-tam-GET /api/hong-nang')[0] == 'viec' and yc() == dau + 1)
    kt('chỉ một lượt thấy thì theo dõi, không coi là hết', d.execute("SELECT tt FROM kd_muc WHERE tieu LIKE '%mot-lan'").fetchone()[0] == 'theo_doi')
    c.execute("UPDATE canh_bao SET muc='nguy' WHERE khoa='dia'")
    d.execute("UPDATE kd_muc SET cuoi='2026-01-01T01:00:00' WHERE tieu LIKE '%mot-lan'")  # coi như thấy từ đêm trước
    N.mot_luot('trung-tam', 'Trung tâm', 1)
    kt('mục bỏ qua mà nặng hơn thì soát lại', muc('canh_bao-dia') == ('thu', 'Bạn từng bỏ qua, nay nặng hơn'), muc('canh_bao-dia'))
    N.mot_luot('trung-tam', 'Trung tâm', 2)
    kt('cả hai lượt không thấy thì tự hết', d.execute("SELECT tt FROM kd_muc WHERE tieu LIKE '%mot-lan'").fetchone()[0] == 'het')

    y = d.execute("SELECT yc FROM kd_muc WHERE tt='viec'").fetchone()[0]
    c.execute("INSERT INTO duong VALUES(?,'trung-tam','GET /api/hong-nang',100,1000,50,20,?)", (gio, o))
    N.Y._da_xong, cu = lambda: {y}, N.Y._da_xong
    N.mot_luot('trung-tam', 'Trung tâm', 1)
    N.mot_luot('trung-tam', 'Trung tâm', 2)
    N.Y._da_xong = cu
    kt('việc đã xong mà vẫn gặp thì lên lại, nói rõ việc nào', muc('hong_duong-trung-tam-GET /api/hong-nang') == ('chu', f'YC-{y} đã xong mà đêm nay vẫn gặp'), muc('hong_duong-trung-tam-GET /api/hong-nang'))

    # So trùng, soi hỏng
    x = lambda duong: dict(khoa='hong_duong-a', loai='loi', muc='canh', tieu='t t t', bang=['b'], cho={'duong': duong}, chac=True, thoang=False)  # noqa: E731
    mo = [{'id': 9, 'tieu': '', 'hoi': 'Sửa GET /api/khach/loc bị chậm'}]
    kt('trùng việc đang có thì không đưa lên, đường gần giống thì không coi là trùng', K.xet(x('GET /api/khach/loc'), mo)[0] == 'theo_doi' and K.xet(x('GET /api/khach'), mo)[0] == 'chu')
    that = K.thu
    K.thu = lambda *a: 1 / 0
    import logging
    logging.disable()
    truoc = dem()
    N.mot_luot('trung-tam', 'Trung tâm', 1)
    K.thu = that
    N.mot_luot('trung-tam', 'Trung tâm', 2)
    kt('soi hỏng thì báo chưa soi được, không xóa hay đóng vấn đề nào', dem() == truoc and 'đợi đêm sau' in q.get(A)[1]['du_an'][0]['loi'], (truoc, dem(), q.get(A)[1]['du_an']))
    N.bao_sang(dt.datetime.now())
    N.bao_sang(dt.datetime.now())
    tb = d.execute("SELECT COUNT(*),MAX(tieu) FROM tb_tin WHERE khoa LIKE 'kd:%'").fetchone()
    kt('chuông mở thẳng ngăn chờ duyệt', d.execute("SELECT * FROM tb_tin WHERE khoa LIKE 'kd:%'").fetchone()['duong'].endswith('the=kiem-dem&tt=chu'))
    kt('buổi sáng một tin, không lặp', tb[0] == 1 and 'chờ bạn duyệt' in tb[1], tuple(tb))
    kt('không lộ đường dẫn máy chủ', m.tam not in json.dumps(q.get(A)[1]))
