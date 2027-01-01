"""Kiểm các màn Nhân sự ra cùng một số: Vinh danh với bảng công đã chốt, thẻ với biểu đồ với danh sách, sĩ số, Excel lương theo phòng, điểm sau khi sửa công. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/ns_khop_so_kiem.py"""
import json
import os
import sys
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_bang_cong_doc import doc_xlsx  # noqa: E402
from ns_chung import GOC, May  # noqa: E402

A, B, L, T, N12 = '/tt/api/ns/ho-so', '/tt/api/ns/bang/', '/tt/api/ns/luong/', '2026-11', '2026-12'

with May(0) as m:
    v, kt = m.nv, m.kt
    chu, hr, gd, tn, a = (m.nguoi(i) for i in ('chu', 'hr', 'gd', 'tn', 'a'))
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import nen, ns_bang_cong, ns_diem, ns_don_tu, vinh_danh
    from trung_tam import ns_nen as N
    db = m.db()
    db.isolation_level = None
    ph = {r['ten']: r['id'] for r in db.execute('SELECT id,ten FROM phong')}
    SALE, MKT = ph['Sale'], ph['Marketing']

    def cham(nv, ngay, vao='08:30', ra='17:30'):
        db.executemany("INSERT INTO cham(nv_id,ngay,luc,loai,nguon,tao) VALUES(?,?,?,?,'web','x')", [(v[nv], ngay, f'{ngay}T{g}:00', l) for l, g in (('vao', vao), ('ra', ra)) if g])

    for i in N.cac_ngay(T + '-01', T + '-30'):
        for t in ('hr', 'gd', 'tn', 'a', 'b', 'c'):
            cham(t, i, vao='09:30' if t == 'a' and i == '2026-11-05' else '08:30')

    # ---------- Vinh danh Chuyên cần = bảng công đã chốt ----------
    m.gio('2026-12-05T18:00:00')
    chuyen_can = lambda tu=T + '-01', den=T + '-30': {p['ten']: s[0] for p, s, _ in vinh_danh._chuyen_can(vinh_danh._Nguoi(nen.db()), tu, den)[1]}  # noqa: E731
    bang = lambda: {r['nv']['ten']: r['tong']['cong'] for r in hr.get(f'{B}thang?thang={T}&moi=100')[1]['ds']}  # noqa: E731
    truoc = chuyen_can()
    kt('chưa chốt: Chuyên cần bằng bảng công, người đi trễ và Chủ không có tên', set(truoc) == {'Người hr', 'Người gd', 'Người tn', 'Người b', 'Người c'} and all(bang()[t] == s > 0 for t, s in truoc.items()), (truoc, bang()))
    kt('chốt được tháng 11', hr.post(B + 'chot', {'thang': T, 'van_chot': True, 'ly_do': 'Bài kiểm'})[1].get('ok'))
    lich = db.execute('SELECT lich FROM ca').fetchone()[0]
    db.execute('UPDATE ca SET lich=?', (json.dumps({k: o for k, o in json.loads(lich).items() if k != '6'}),))
    kt('chốt xong bỏ làm thứ Bảy: Chuyên cần vẫn bằng bảng công đã chốt', chuyen_can() == truoc and all(bang()[t] == s for t, s in truoc.items()), (chuyen_can(), truoc))
    db.execute('UPDATE nhan_vien SET cham=1 WHERE id=?', (v['chu'],))
    kt('lúc chốt không phải chấm công thì không vào Chuyên cần của tháng đó', 'Người chu' not in chuyen_can(), chuyen_can())
    db.execute('UPDATE nhan_vien SET cham=0 WHERE id=?', (v['chu'],))
    for i in ('2026-12-01', '2026-12-02'):
        cham('b', i)
    kt('tuần vắt qua tháng đã chốt: chỉ cộng đúng các ngày trong kỳ', chuyen_can('2026-11-30', '2026-12-02').get('Người b') == 3, chuyen_can('2026-11-30', '2026-12-02'))
    db.execute('UPDATE ca SET lich=?', (lich,))

    # ---------- Bảng công tháng lọc theo phòng có người kiêm nhiệm ----------
    db.execute("INSERT INTO kiem_nhiem(nv_id,phong_id,chuc_danh,tu) VALUES(?,?,'Viết bài','2025-01-01')", (v['a'], MKT))
    cham('a', '2026-12-01', vao='09:30')
    cham('a', '2026-12-02', ra='')
    cham('c', '2026-12-01')
    thang = lambda phong='', nhom='': hr.get(f'{B}thang?thang={N12}&moi=100&phong={phong}&nhom={nhom}')[1]  # noqa: E731
    d = thang(MKT)
    kt('lưới vẫn hiện người kiêm nhiệm', {r['nv']['id'] for r in d['ds']} == {v['a'], v['c']} and d['gop']['kiem'] == 1, d['gop'])
    kt('thẻ Lượt trễ bằng biểu đồ từng ngày và Trễ nhiều nhất', d['gop']['tre'] == {'so': 0, 'nguoi': 0} and not d['hay_tre'] and not any(i['tre'] for i in d['tung_ngay']), d['gop'])
    het, tung = thang(), {i: thang(i) for i in ph.values()}
    kt('dữ liệu thử có trễ, vắng, thiếu giờ, thiếu công', all(het['gop'][k]['so'] for k in ('tre', 'vang', 'thieu', 'hut')), het['gop'])
    for k in ('tre', 'vang', 'thieu', 'nghi', 'hut'):
        kt(f'thẻ {k}: cộng các phòng bằng cả công ty', all(abs(sum(i['gop'][k][s] for i in tung.values()) - het['gop'][k][s]) < 1e-6 for s in ('so', 'nguoi')), (k, het['gop'][k]))
        kt(f'thẻ {k}: bấm vào ra đúng số người trên thẻ', all(thang(i, k)['tong'] == o['gop'][k]['nguoi'] for i, o in tung.items()) and thang('', k)['tong'] == het['gop'][k]['nguoi'], k)

    # ---------- Sĩ số ----------
    r = hr.post(A + '/luu', {'ten': 'Người mới', 'phong_id': SALE, 'loai': 'thu_viec', 'ngay_vao': '2026-12-20'})
    kt('thêm người sắp vào', r[0] == 200, r)
    moi = r[1]['id']
    xem = lambda tt='': hr.get(f'{A}?moi=100&tt={tt}')[1]  # noqa: E731
    d, s = xem(), xem('sap_vao')
    kt('Đang làm = danh sách = cộng các phòng = cột quân số hôm nay', d['dem']['lam'] == d['tong'] == sum(p['so'] for p in d['hinh']['phong']) == d['hinh']['quan_so'][-1]['so'] == 7, (d['dem'], d['hinh']))
    kt('người chưa tới ngày vào nằm ở Sắp vào, không ở Thử việc', d['sap_vao'] == s['tong'] == 1 and s['ds'][0]['id'] == moi and d['dem']['thu_viec'] == xem('thu_viec')['tong'] == 0, s)
    p = next(i for i in hr.get(A + '/phong')[1]['ds'] if i['id'] == SALE)
    kt('hộp Phòng ban tách người sắp vào', (p['so'], p['sap']) == (4, 1) and p['so'] - p['sap'] == next(i['so'] for i in d['hinh']['phong'] if i['id'] == SALE), p)
    m.gio('2026-12-20T09:00:00')
    d = xem()
    kt('tới ngày vào thì tự sang Đang làm', d['dem']['lam'] == 8 and d['dem']['thu_viec'] == 1 and d['sap_vao'] == 0 and xem('sap_vao')['ds'] == [], d['dem'])
    kt('tình trạng bậy bị từ chối, nhân viên không xem được', hr.get(A + '?tt=x')[0] == 400 and a.get(A + '?tt=sap_vao')[0] == 403)

    # ---------- Excel lương theo phòng ----------
    for t in ('hr', 'gd', 'tn', 'a', 'b', 'c'):
        ai = chu if t == 'hr' else hr
        r = ai.post(L + 'muc', {'nv': v[t], 'tu': '2026-01-01', 'luong': 10_000_000, 'pc': [], 'bh': False, 'luong_bh': 0, 'npt': 0, 'thue': 'khong'})
        kt('đặt mức lương ' + t, r[0] == 200, r)

    def tep(q=''):
        ma, data = gd.get(f'{L}excel?thang={T}{q}')
        return (doc_xlsx(data), unquote(gd.td['content-disposition'])) if ma == 200 else (ma, data)
    for phong, ten in ((SALE, 'Sale'), (MKT, 'Marketing')):
        man = gd.get(f'{L}thang?thang={T}&phong={phong}&moi=100')[1]
        dong, ten_tep = tep(f'&phong={phong}')
        kt(f'Excel lương phòng {ten}: đúng người, đúng tổng trên màn', {i[1] for i in dong[1:-1]} == {i['nv']['ten'] for i in man['ds']} and dong[-1][1] == 'Tổng cộng' and dong[-1][dong[0].index('Thực lĩnh')] == man['cong_tien']['thuc_linh'] > 0, dong)
        kt(f'tên tệp nói rõ phòng {ten}', f'phòng {ten}' in ten_tep, ten_tep)
    dong, ten_tep = tep()
    kt('không lọc thì cả công ty, tên tệp không có phòng', dong[-1][dong[0].index('Thực lĩnh')] == gd.get(f'{L}thang?thang={T}&moi=100')[1]['cong_tien']['thuc_linh'] and 'phòng' not in ten_tep, ten_tep)
    kt('phòng không có, phòng bậy thì báo lỗi', tep('&phong=9999')[0] == 404 and tep('&phong=x')[0] == 400)
    kt('nhân viên, nhân sự không tải được lương', [i.get(f'{L}excel?thang={T}&phong={SALE}')[0] for i in (a, tn, hr)] == [403] * 3)

    # ---------- Điểm tính lại ngay sau khi sửa công, duyệt đơn, hủy đơn ----------
    class X:
        """Người gọi giả: Chủ hệ thống gọi thẳng hàm trong tiến trình này, vì máy chủ thử không nhớ điểm."""
        def __init__(self, **b):
            self.body, self.q, self.user = b, {}, dict(nen.db().execute("SELECT * FROM tai_khoan WHERE vai_he_thong='chu'").fetchone())

        def la(self, *vai):
            return True
    ns_diem.NHO = 120
    diem = lambda: next(r['tc']['chuyen_can'] for r in ns_diem.thang(N12)['ds'] if r['nv']['id'] == v['b'])  # noqa: E731

    def doi(ten, viec):
        """Số đang nhớ phải bằng số tính lại từ đầu, và việc vừa làm phải thật sự đổi điểm."""
        cu = diem()
        kq = viec()
        moi_ = diem()
        ns_diem.xoa_nho()
        kt('điểm đúng ngay sau khi ' + ten, moi_ == diem() != cu, (cu, moi_, diem()))
        return kq
    for i in ('03', '04', '05', '07', '08', '09'):
        cham('b', f'{N12}-{i}')
    doi('sửa công', lambda: ns_bang_cong.sua(X(nv=v['b'], ngay='2026-12-10', vao='08:30', ra='17:30', ly_do='Quên bấm')))
    don = lambda ngay, tt='cho': db.execute("INSERT INTO don(nv_id,loai,tu,den,so_ngay,trang_thai,tao) VALUES(?,'khong_luong',?,?,1,?,'x') RETURNING id", (v['b'], ngay, ngay, tt)).fetchall()[0][0]  # noqa: E731
    i = don('2026-12-11')
    doi('duyệt đơn', lambda: ns_don_tu.duyet(X(ids=[i], dong_y=True)))
    doi('hủy đơn đã duyệt', lambda: ns_don_tu.rut(X(id=i, ly_do='Nhập nhầm')))
    doi('gửi hộ và duyệt luôn', lambda: ns_don_tu.gui(X(nv_id=v['b'], loai='khong_luong', tu='2026-12-14', den='2026-12-14', ly_do='Việc nhà', duyet_luon=True)))
    db.close()
