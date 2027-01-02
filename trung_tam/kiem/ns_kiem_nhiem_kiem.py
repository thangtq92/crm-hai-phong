"""Kiểm vị trí kiêm nhiệm: một người nhiều phòng, nhiều chức danh. Chạy: python -X utf8 -B trung_tam/kiem/ns_kiem_nhiem_kiem.py"""
import json

from ns_bang_cong_doc import cung_luc, doc_xlsx
from ns_chung import May

A, K, B, L, T = '/tt/api/ns/ho-so', '/tt/api/ns/ho-so/kiem-nhiem', '/tt/api/ns/bang/', '/tt/api/ns/luong/', '2026-11'

with May(8726) as m:
    v, kt = m.nv, m.kt
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(i) for i in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    db = m.db()
    db.isolation_level = None
    ph = {r['ten']: r['id'] for r in db.execute('SELECT id,ten FROM phong')}
    # Chức danh phải có trong danh sách mới chọn được (ns_chuc_danh_kiem.py kiểm riêng), nên khai sẵn những tên dùng dưới đây
    db.executemany('INSERT INTO chuc_danh(ten,cap) VALUES(?,4)', [(t,) for t in ('Nhân viên Sale', 'Viết bài', 'Đào tạo', 'Thử', 'X', 'Bấm đúp', 'Quay phim', 'Phụ trách', 'Sale', 'Trực tin nhắn', 'Chụp ảnh', 'Dựng phim', 'Thứ mười một', 'Cố vấn', *(f'Việc {i}' for i in range(12)), *map(str, range(12)))])
    SALE, MKT, MEDIA, IT, VH = (ph[i] for i in ('Sale', 'Marketing', 'Media', 'IT', 'Vận hành'))

    def loi(ten, kq, chu_='', ma=400):
        kt(ten, kq[0] == ma and chu_.lower() in str(kq[1].get('loi', '')).lower(), kq)

    def them(nv, phong, chuc, ai=None, **k):
        return (ai or hr).post(K, {'nv_id': v[nv], 'phong_id': phong, 'chuc_danh': chuc, **k})

    def ten(ds):
        return sorted(r['nv']['ten'].split()[-1] for r in ds)

    def ds(phong, **k):
        return hr.get(A + f'?phong={phong}&moi=100')[1]

    # ---------- Nâng cấp: máy chủ cũ chưa có bảng thì tự thêm ----------
    kt('có bảng và hai chỉ mục', {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE tbl_name='kiem_nhiem' AND type='index'")} >= {'kn_nv', 'kn_phong'})
    kt('chưa ai kiêm nhiệm thì mọi nơi trả danh sách rỗng', all(n['kiem'] == [] for n in hr.get('/tt/api/ns/chung')[1]['nv']))

    # ---------- Chốt tháng 11 trước khi có kiêm nhiệm: bản chốt kiểu cũ không có trường kiem ----------
    m.gio('2026-12-03T09:00:00')
    for t in ('hr', 'gd', 'tn', 'a', 'b', 'c'):
        ai = chu if t == 'hr' else hr
        r = ai.post(L + 'muc', {'nv': v[t], 'tu': '2026-01-01', 'luong': 10_000_000, 'pc': [], 'bh': True, 'luong_bh': 0, 'npt': 0, 'thue': 'luy_tien'})
        kt('đặt mức lương ' + t, r[0] == 200, r)
    kt('chủ không nhận lương', chu.post(L + 'muc', {'nv': v['chu'], 'tu': '2026-01-01', 'khong_nhan': True, 'thue': 'khong'})[0] == 200)
    db.executemany('INSERT INTO cham(nv_id,ngay,luc,loai,tao) VALUES(?,?,?,?,?)', [(v[t], f'{T}-{i:02}', f'{T}-{i:02}T{g}', l, 'x') for t in ('hr', 'gd', 'tn', 'a', 'b', 'c') for i in range(1, 31) for g, l in (('08:30:00', 'vao'), ('17:30:00', 'ra'))])
    r = hr.post(B + 'chot', {'thang': T, 'van_chot': True, 'ly_do': 'Bài kiểm'})
    kt('chốt được công tháng 11', r[0] == 200 and r[1]['ok'], r)
    cu = json.loads(db.execute('SELECT du_lieu FROM chot WHERE thang=?', (T,)).fetchone()[0])
    for r in cu['nv'].values():
        r['nv'].pop('kiem')
    db.execute('UPDATE chot SET du_lieu=? WHERE thang=?', (json.dumps(cu, ensure_ascii=False), T))
    truoc = hr.get(f'{B}thang?thang={T}&moi=100')[1]

    # ---------- Quyền: chỉ Quản trị nhân sự và Chủ ----------
    m.gio('2026-12-22T09:00:00')
    for t, ai in (('lãnh đạo', gd), ('trưởng phòng', tn), ('nhân viên', a), ('chưa có hồ sơ', la)):
        for d in ('', '/bo', '/chinh'):
            loi(f'{t} không gọi được kiem-nhiem{d}', ai.post(K + d, {'id': 1, 'nv_id': v['a'], 'phong_id': MKT, 'chuc_danh': 'X'}), ma=403)
    kt('không ai lọt', db.execute('SELECT COUNT(*) FROM kiem_nhiem').fetchone()[0] == 0)

    # ---------- Thêm, dữ liệu bậy ----------
    kt('đặt chức danh chính', hr.post(A + '/luu', {'id': v['a'], 'chuc_danh': 'Nhân viên Sale'})[0] == 200)
    r = them('a', MKT, 'Viết bài')
    kt('thêm kiêm nhiệm Marketing', r[0] == 200, r)
    k1 = r[1]['id']
    kt('mặc định từ hôm nay, chưa có ngày hết', tuple(db.execute('SELECT tu,den FROM kiem_nhiem WHERE id=?', (k1,)).fetchone()) == ('2026-12-22', ''))
    loi('trùng vị trí kiêm nhiệm, khác hoa thường', them('a', MKT, 'viết  BÀI'), 'đã kiêm nhiệm')
    loi('trùng vị trí chính', them('a', SALE, 'nhân viên sale'), 'vị trí chính')
    kt('cùng phòng chính, khác chức danh thì được', them('a', SALE, 'Đào tạo')[0] == 200)
    for t, o in (('phòng không có', {'phong_id': 999}), ('phòng trống', {'phong_id': ''}), ('phòng là chữ', {'phong_id': 'x'}), ('phòng là danh sách', {'phong_id': [1]}), ('chức danh trống', {'chuc_danh': '  '}), ('chức danh là danh sách', {'chuc_danh': ['a']}),
                 ('ngày sai', {'tu': '2026-02-30'}), ('trước ngày vào làm', {'tu': '2024-12-31'}), ('quá xa', {'tu': '2029-01-01'}), ('hết trước khi bắt đầu', {'tu': '2026-12-22', 'den': '2026-12-21'})):
        r = hr.post(K, {'nv_id': v['b'], 'phong_id': MKT, 'chuc_danh': 'Thử', **o})
        kt('chặn ' + t, r[0] in (400, 404) and r[1].get('loi'), r)
    loi('chặn người lạ', hr.post(K, {'nv_id': 9999, 'phong_id': MKT, 'chuc_danh': 'X'}), ma=404)
    loi('tên lạ, thẻ HTML không có trong danh sách thì từ chối', them('b', IT, '<b>' + 'x' * 500), 'chưa có trong danh sách')
    db.execute('DELETE FROM kiem_nhiem WHERE nv_id=?', (v['b'],))
    kq = cung_luc(*[lambda: them('b', MKT, 'Bấm đúp')] * 4)
    kt('bốn lần bấm cùng lúc chỉ được một', sorted(i[0] for i in kq) == [200, 400, 400, 400], kq)
    for i in range(9):
        kt(f'thêm vị trí thứ {i + 2}', them('b', IT, f'Việc {i}')[0] == 200)
    loi('quá trần 10 vị trí', them('b', MEDIA, 'Thứ mười một'), 'tối đa 10')
    db.execute('DELETE FROM kiem_nhiem WHERE nv_id=?', (v['b'],))

    # ---------- Đếm một lần, lọc theo phòng ----------
    d = hr.get(A + '?moi=100')[1]
    kt('tổng nhân sự không đổi', d['tong'] == 7 and d['dem']['lam'] == 7 and len({n['id'] for n in d['ds']}) == 7, d['dem'])
    g = next(n for n in d['ds'] if n['id'] == v['a'])
    kt('gon trả vị trí chính và kiêm nhiệm', (g['phong'], g['chuc_danh'], g['kiem']) == ('Sale', 'Nhân viên Sale', [{'phong_id': MKT, 'phong': 'Marketing', 'chuc_danh': 'Viết bài'}, {'phong_id': SALE, 'phong': 'Sale', 'chuc_danh': 'Đào tạo'}]), g)
    d = ds(MKT)
    kt('lọc Marketing: người của phòng trước, người kiêm nhiệm sau', [n['id'] for n in d['ds']] == [v['c'], v['a']] and d['kiem'] == 1, d['ds'])
    d = ds(SALE)
    kt('lọc Sale: người kiêm ngay trong phòng mình chỉ hiện một lần, không tính là kiêm nhiệm', d['tong'] == 3 and d['kiem'] == 0, d)
    p = {i['ten']: (i['so'], i['kiem']) for i in hr.get(A + '/phong')[1]['ds']}
    kt('phòng ban: người chính và người kiêm nhiệm tách riêng', p['Marketing'] == (1, 1) and p['Sale'] == (3, 0) and sum(i[0] for i in p.values()) == 7, p)
    kt('tìm được theo chức danh kiêm nhiệm', hr.get(A + '?tim=viet%20bai')[1]['tong'] == 1)

    # ---------- Bảng công ----------
    d = hr.get(f'{B}ngay?ngay=2026-12-22&phong={MKT}&moi=100')[1]
    kt('bảng công ngày của Marketing có người kiêm nhiệm', ten(d['ds']) == ['a', 'c'] and d['kiem'] == 1, d['ds'])
    kt('ngày trước khi kiêm nhiệm thì chưa có', ten(hr.get(f'{B}ngay?ngay=2026-12-21&phong={MKT}&moi=100')[1]['ds']) == ['c'])
    d = hr.get(f'{B}thang?thang=2026-12&phong={MKT}&moi=100')[1]
    kt('bảng tháng: hiện cả hai, tổng công chỉ tính người của phòng', ten(d['ds']) == ['a', 'c'] and d['gop']['nguoi'] == 1 and d['gop']['kiem'] == 1 and d['gop']['chuan'] == next(r['chuan'] for r in d['ds'] if r['nv']['id'] == v['c']), d['gop'])
    het = hr.get(f'{B}thang?thang=2026-12&moi=100')[1]['gop']
    tung = [hr.get(f'{B}thang?thang=2026-12&phong={i}&moi=100')[1]['gop'] for i in ph.values()]
    kt('cộng từng phòng bằng cả công ty: người, công chuẩn, công hưởng lương', all(abs(sum(i[k] for i in tung) - het[k]) < 1e-6 for k in ('nguoi', 'chuan', 'luong')) and het['nguoi'] == 7, (het, tung))
    dong = doc_xlsx(hr.get(f'{B}excel?thang=2026-12&phong={MKT}')[1])
    kt('Excel công: cột Kiêm nhiệm ở cuối, cột cũ đứng yên', dong[0][:4] == ['Mã', 'Họ tên', 'Phòng', 'Công chuẩn trong thời gian làm việc'] and dong[0][-1] == 'Kiêm nhiệm' and next(i for i in dong if i[1] == 'Người a')[-1] == 'Marketing (Viết bài), Sale (Đào tạo)' and len(dong) == 3, dong[0])

    # ---------- Tháng đã chốt giữ nguyên bản cũ ----------
    sau = hr.get(f'{B}thang?thang={T}&moi=100')[1]
    kt('tháng đã chốt không đổi', truoc['chot'] and all(sau[i] == truoc[i] for i in ('ds', 'gop', 'tong', 'chot')))
    r = hr.get(f'{B}thang?thang={T}&phong={MKT}&moi=100')
    kt('tháng đã chốt: lọc theo phòng vẫn chạy khi bản cũ không có kiêm nhiệm', r[0] == 200 and ten(r[1]['ds']) == ['c'], r)
    r = hr.get(f'{B}excel?thang={T}')
    kt('tháng đã chốt: Excel vẫn ra', r[0] == 200 and {i[-1] for i in doc_xlsx(r[1])[1:]} == {''})
    kt('ngày trong tháng đã chốt vẫn mở được', hr.get(f'{B}ngay?ngay=2026-11-10&phong={MKT}')[0] == 200)

    # ---------- Lương: chỉ theo phòng chính ----------
    het = chu.get(f'{L}thang?thang={T}&moi=100')[1]
    tung = {i: chu.get(f'{L}thang?thang={T}&phong={i}&moi=100')[1] for i in ph.values()}
    kt('cộng lương từng phòng bằng tổng công ty', het['cong_tien']['tong'] > 0 and all(sum(i['cong_tien'][k] for i in tung.values()) == het['cong_tien'][k] for k in het['cong_tien']), het['cong_tien'])
    d = chu.get(f'{L}thang?thang=2026-12&phong={MKT}&moi=100')[1]
    kt('bảng lương Marketing tháng đang chạy không có người kiêm nhiệm', ten(d['ds']) == ['c'], d['ds'])
    het = chu.get(f'{L}thang?thang=2026-12&moi=100')[1]['cong_tien']
    tung = [chu.get(f'{L}thang?thang=2026-12&phong={i}&moi=100')[1]['cong_tien'] for i in ph.values()]
    kt('tháng đang chạy: cộng lương từng phòng cũng bằng tổng', all(sum(i[k] for i in tung) == het[k] for k in het), het)
    kt('HR xem mức lương theo phòng cũng chỉ phòng chính', ten(hr.get(f'{L}thang?thang=2026-12&phong={MKT}&moi=100')[1]['ds']) == ['c'])
    dong = doc_xlsx(chu.get(f'{L}excel?thang=2026-12')[1])
    kt('Excel lương: Ghi chú đứng yên, Kiêm nhiệm ở cuối, dòng cộng đủ cột', dong[0][-2:] == ['Ghi chú', 'Kiêm nhiệm'] and next(i for i in dong if i[1] == 'Người a')[-1].startswith('Marketing (') and {len(i) for i in dong} == {26}, dong[0])

    # ---------- Kiêm nhiệm không mở thêm quyền ----------
    kt('giao c làm trưởng phòng Marketing', hr.post(A + '/phong', {'id': MKT, 'truong_id': v['c']})[0] == 200)
    kt('tn kiêm nhiệm Marketing', them('tn', MKT, 'Cố vấn')[0] == 200)
    don = {t: ai.post('/tt/api/ns/don/gui', {'loai': 'phep', 'tu': '2026-12-28', 'den': '2026-12-28', 'ly_do': 'Việc nhà'}) for t, ai in (('a', a), ('c', c))}
    kt('gửi được đơn', all(r[0] == 200 for r in don.values()), don)
    id_ = {r['nv_id']: r['id'] for r in db.execute("SELECT id,nv_id FROM don WHERE trang_thai='cho'")}
    for t, ai, doi in (('trưởng phòng nơi a kiêm nhiệm', c, 'a'), ('người kiêm nhiệm ở phòng của c', tn, 'c'), ('a kiêm nhiệm cùng phòng c', a, 'c')):
        r = ai.post('/tt/api/ns/don/duyet', {'ids': [id_[v[doi]]], 'dong_y': True})
        kt(f'{t} không duyệt được đơn', r[0] in (400, 403, 404) and db.execute('SELECT trang_thai FROM don WHERE id=?', (id_[v[doi]],)).fetchone()[0] == 'cho', r)
        kt(f'{t} không thấy đơn đó', id_[v[doi]] not in [i['id'] for i in ai.get('/tt/api/ns/don?xem=duyet&moi=100')[1].get('ds', [])])
        loi(f'{t} không xem được hồ sơ', ai.get(f'{A}/mot?id={v[doi]}'), ma=404)
        kt(f'{t} không xem được công', ai.get(f'{B}o?nv={v[doi]}&ngay=2026-12-22')[0] in (403, 404) and ai.get(f'{B}thang?thang=2026-12&nv={v[doi]}')[0] in (403, 404))
        kt(f'{t} không xem được lương', ai.get(f'{L}nguoi?nv={v[doi]}&thang=2026-12')[0] == 403 and ai.get(f'{L}thang?thang=2026-12')[0] == 403)
        kt(f'{t} không có tên trong danh mục', v[doi] not in [n['id'] for n in ai.get('/tt/api/ns/chung')[1]['nv']])
    kt('quản lý chính vẫn thấy đơn của a', id_[v['a']] in [i['id'] for i in tn.get('/tt/api/ns/don?xem=duyet&moi=100')[1]['ds']])

    # ---------- Cảnh báo cùng nghỉ xét mọi phòng ----------
    cung = {i['id']: sorted(k['ten'].split()[-1] for k in i.get('cung', [])) for i in hr.get('/tt/api/ns/don?xem=duyet&moi=100')[1]['ds']}
    kt('a và c cùng nghỉ: nhắc ở cả hai đơn', cung == {id_[v['a']]: ['c'], id_[v['c']]: ['a']}, cung)
    kt('b (Sale) xin nghỉ cũng thấy a, không thấy c', [i['ten'] for i in b.get('/tt/api/ns/don/tinh?loai=phep&tu=2026-12-28&den=2026-12-28')[1].get('cung', [])] == ['Người a'])
    kt('quản lý duyệt đơn vẫn được', tn.post('/tt/api/ns/don/duyet', {'ids': [id_[v['a']]], 'dong_y': True})[0] == 200)

    # ---------- Thông báo theo phòng ----------
    p = {i['id']: i['ai'] for i in hr.get('/tt/api/gui-tb')[1]['chon']['phong']}
    kt('phòng Marketing gồm người kiêm nhiệm, mỗi tài khoản một lần', len(p[MKT]) == 3 == len(set(p[MKT])) and len(p[SALE]) == 3, p)
    r = hr.post('/tt/api/gui-tb', {'pham_vi': 'phong', 'chon': [MKT, SALE], 'tieu': 'Họp hai phòng'})
    kt('gửi hai phòng: người ở cả hai chỉ nhận một tin', r[1] == {'nguoi': 4} and sum(i['tieu'] == 'Họp hai phòng' for i in a.get('/tt/api/tb?loc=chua&moi=100')[1]['ds']) == 1, r)

    # ---------- Tổng quan ----------
    r = chu.get('/tt/api/toan-canh')
    n = next(i for i in r[1]['nguoi'] if i['ten'] == 'Người a')
    kt('Tổng quan thêm trường kiem, giữ phong và chuc', n['phong'] == 'Sale' and n['chuc'] == 'Nhân viên Sale' and [i['phong'] for i in n['kiem']] == ['Marketing', 'Sale'], n)

    # ---------- Sửa, hẹn ngày, thôi ----------
    r = hr.post(K, {'id': k1, 'chuc_danh': 'Quay phim'})
    kt('sửa riêng chức danh, giữ phòng và ngày', r[0] == 200 and tuple(db.execute('SELECT phong_id,chuc_danh,tu FROM kiem_nhiem WHERE id=?', (k1,)).fetchone()) == (MKT, 'Quay phim', '2026-12-22'), r)
    r = them('a', MEDIA, 'Dựng phim', tu='2027-01-04')
    kt('hẹn ngày tới', r[0] == 200)
    vt = hr.get(f"{A}/mot?id={v['a']}")[1]['kiem_nhiem']
    kt('hồ sơ ghi rõ vị trí chưa tới ngày', [i['tt'] for i in vt] == ['dang', 'dang', 'sap'], vt)
    kt('chưa tới ngày thì chưa hiện ở phòng đó', ds(MEDIA)['tong'] == 0)
    loi('chưa tới ngày thì chưa đặt làm chính', hr.post(K + '/chinh', {'id': r[1]['id']}), '04/01/2027')
    m.gio('2027-01-05T09:00:00')
    kt('tới ngày thì tự hiện', ds(MEDIA)['tong'] == 1)
    kt('thôi kiêm nhiệm Media', hr.post(K + '/bo', {'id': r[1]['id']})[0] == 200 and ds(MEDIA)['tong'] == 0)
    kt('vị trí đã làm giữ lại để tra', tuple(db.execute('SELECT tu,den FROM kiem_nhiem WHERE id=?', (r[1]['id'],)).fetchone()) == ('2027-01-04', '2027-01-04'))
    loi('thôi hai lần', hr.post(K + '/bo', {'id': r[1]['id']}), 'đã kết thúc')
    loi('thôi vị trí không có', hr.post(K + '/bo', {'id': 9999}), ma=404)
    kt('nhân viên xem được vị trí của mình, không thấy vị trí cũ', [i['tt'] for i in a.get(A + '/mot')[1]['kiem_nhiem']] == ['dang', 'dang'])

    # ---------- Đổi vị trí chính ----------
    loi('đổi phòng chính trùng vị trí kiêm nhiệm', hr.post(A + '/luu', {'id': v['a'], 'phong_id': MKT, 'chuc_danh': 'quay phim'}), 'Đặt làm chính')
    loi('bỏ phòng chính khi còn kiêm nhiệm', hr.post(A + '/luu', {'id': v['a'], 'phong_id': ''}), 'phòng chính')
    r = hr.post(K + '/chinh', {'id': k1})
    kt('đặt làm chính trong một lần bấm', r[0] == 200 and r[1]['bao'], r)
    n = hr.get(f"{A}/mot?id={v['a']}")[1]
    kt('vị trí chính mới, vị trí cũ thành kiêm nhiệm, quản lý giữ nguyên', (n['nguoi']['phong'], n['nv']['chuc_danh'], n['nv']['quan_ly_id']) == ('Marketing', 'Quay phim', v['tn']) and sorted((i['phong'], i['chuc_danh']) for i in n['kiem_nhiem'] if i['tt'] == 'dang') == [('Sale', 'Nhân viên Sale'), ('Sale', 'Đào tạo')], n['kiem_nhiem'])
    kt('tổng nhân sự vẫn không đổi', hr.get(A)[1]['tong'] == 7)
    kq = cung_luc(*[lambda i=i: hr.post(K + '/chinh', {'id': i}) for i in [x['id'] for x in n['kiem_nhiem'] if x['tt'] == 'dang'] * 2])
    kt('bốn lần đổi cùng lúc không làm mất hay thừa vị trí', db.execute("SELECT COUNT(*) FROM kiem_nhiem WHERE nv_id=? AND den=''", (v['a'],)).fetchone()[0] == 2, kq)

    # ---------- Ẩn phòng, nghỉ việc, đi làm lại ----------
    kt('gd kiêm nhiệm IT', them('gd', IT, 'Phụ trách')[0] == 200)
    loi('phòng còn người kiêm nhiệm thì không ẩn được', hr.post(A + '/phong', {'id': IT, 'an': True}), '1 người kiêm nhiệm')
    r = chu.post(A + '/nghi-viec', {'id': v['gd'], 'ngay': '2027-01-04', 'ly_do': 'Chuyển việc', 'giao_cho': v['chu']})
    kt('nghỉ việc thì kết thúc kiêm nhiệm', r[0] == 200 and any('kiêm nhiệm' in i for i in r[1]['bao']) and not db.execute("SELECT 1 FROM kiem_nhiem WHERE nv_id=? AND den=''", (v['gd'],)).fetchone(), r)
    kt('phòng trống thì ẩn được', hr.post(A + '/phong', {'id': IT, 'an': True})[0] == 200)
    loi('không thêm kiêm nhiệm vào phòng đã ẩn', them('b', IT, 'X'), 'đã ẩn')
    loi('không thêm kiêm nhiệm cho người đã nghỉ', them('gd', MKT, 'X'), 'nghỉ việc')

    # ---------- Thêm người mới kèm kiêm nhiệm ----------
    moi = {'ten': 'Người mới', 'phong_id': SALE, 'chuc_danh': 'Sale', 'ngay_vao': '2027-01-05'}
    r = hr.post(A + '/luu', moi | {'kiem': [{'phong_id': MKT, 'chuc_danh': 'Trực tin nhắn'}, {'phong_id': MEDIA, 'chuc_danh': 'Chụp ảnh'}]})
    kt('thêm người mới kèm hai vị trí', r[0] == 200 and len(hr.get(f"{A}/mot?id={r[1]['id']}")[1]['kiem_nhiem']) == 2, r)
    so = db.execute('SELECT COUNT(*) FROM nhan_vien').fetchone()[0]
    for t, o in (('trùng nhau', [{'phong_id': MKT, 'chuc_danh': 'X'}] * 2), ('trùng vị trí chính', [{'phong_id': SALE, 'chuc_danh': 'SALE'}]), ('quá nhiều', [{'phong_id': MKT, 'chuc_danh': str(i)} for i in range(11)]), ('không phải danh sách', 'x'), ('phần tử lạ', [1])):
        kt('người mới, kiêm nhiệm ' + t + ': từ chối, không tạo hồ sơ dở', hr.post(A + '/luu', moi | {'kiem': o})[0] == 400 and db.execute('SELECT COUNT(*) FROM nhan_vien').fetchone()[0] == so)

    # ---------- Nhật ký ----------
    nk = json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False)
    kt('mọi thay đổi có trong nhật ký', all(i in nk for i in ('Thêm kiêm nhiệm', 'Sửa kiêm nhiệm', 'Thôi kiêm nhiệm', 'Đổi vị trí chính', 'Kiêm nhiệm Marketing, Trực tin nhắn')), nk[:300])
