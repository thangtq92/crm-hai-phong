"""Kiểm con số công, phép, lương cùng nghĩa giữa các màn và lúc duyệt: Công tháng này bằng Bảng công, phép lúc chốt và hiện nay, Ngoài giờ của tháng đã chốt,
người thiếu trong bảng công đã chốt, phép âm, nhãn. Dữ liệu dựng. Chạy: python -X utf8 -B trung_tam/kiem/ns_so_luong_kiem.py"""
import json
import os
import re
import sys

from ns_bang_cong_doc import cung_luc, doc_xlsx
from ns_chung import GOC, May

L, B, P, T = '/tt/api/ns/luong/', '/tt/api/ns/bang/', '/tt/api/ns/phep', '2027-02'
TU = '2027-03-03T09:00:00'


def js(ten):
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', ten + '.js'), encoding='utf-8') as f:
        return f.read()


with May(0) as m:
    v, kt = m.nv, m.kt
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import ns_luong_luat as LL, toan_canh
    chu, hr, gd, a, tn = (m.nguoi(i) for i in ('chu', 'hr', 'gd', 'a', 'tn'))
    db = m.db()
    db.isolation_level = None
    r = chu.post('/tt/api/nhan-su/luu', {'ten': 'Người kt', 'ten_dang_nhap': 'ketoan@thu.vn', 'vai_he_thong': 'ke_toan', 'mat_khau': m.mk})
    ktn = m.nguoi('ketoan@thu.vn')
    db.execute("UPDATE nhan_vien SET ngay_vao='2025-01-01' WHERE tai_khoan_id=?", (r[1]['id'],))
    v['kt'] = db.execute('SELECT id FROM nhan_vien WHERE tai_khoan_id=?', (r[1]['id'],)).fetchone()[0]
    ngay = lambda t, den=31: [f'{t}-{i:02}' for i in range(1, den + 1)]  # noqa: E731
    lam = [d for i, d in enumerate(ngay(T, 28), 1) if i % 7]  # Chủ nhật 7, 14, 21, 28: còn 24 công

    def cham(nv, ds, vao='08:30', ra='17:30'):
        db.executemany("INSERT INTO cham(nv_id,ngay,luc,loai,nguon,vp,tao) VALUES(?,?,?,?,'web',1,'x')", [(v[nv], d, f'{d}T{g}:00', loai) for d in ds for loai, g in (('vao', vao), ('ra', ra)) if g])

    def don(nv, loai, tu, den='', so=0, phut=0, tt='duyet'):
        db.execute("INSERT INTO don(nv_id,loai,tu,den,phut,so_ngay,trang_thai,tao) VALUES(?,?,?,?,?,?,?,'x')", (v[nv], loai, tu, den or tu, phut, so, tt))
    muc = lambda nv, luong, **k: chu.post(L + 'muc', {'nv': nv, 'tu': '2025-01-01', 'luong': luong, 'pc': [], 'bh': False, 'luong_bh': 0, 'npt': 0, 'thue': 'khong', **k})  # noqa: E731
    bang = lambda ai=gd, t=T: ai.get(f'{L}thang?thang={t}&moi=100')[1]  # noqa: E731
    nguoi = lambda nv, t=T, ai=chu: ai.get(f'{L}nguoi?thang={t}&nv={nv}')[1]  # noqa: E731
    cong = lambda nv, t: chu.get(f'{B}thang?thang={t}&nv={v[nv]}')[1]['ds'][0]  # noqa: E731
    khoan = lambda nv, tien, loai='tam_ung': ktn.post(L + 'khoan', {'nv': v[nv], 'thang': T, 'loai': loai, 'tien': tien})  # noqa: E731
    gui = lambda viec, D, ai: ai.post(L + viec, {'thang': T, 'tong': D['tong_ct'], 'dau': D['dau']})  # noqa: E731

    # ---------- Thẻ Công tháng này bằng Bảng công ----------
    m.gio('2027-01-20T20:00:00')
    db.execute("INSERT INTO ngay_le VALUES('2027-01-01','Lễ thử')")
    cham('a', [d for d in ngay('2027-01', 20) if d[8:] not in ('01', '03', '08', '10', '17')])
    don('a', 'phep', '2027-01-08', so=1), don('a', 'phep', '2027-01-26', so=1)
    the, r = a.get('/tt/api/trang-toi')[1]['cong'], cong('a', '2027-01')
    kt('Công tháng này: tử và mẫu bằng Bảng công, có lễ, phép đã nghỉ và phép sắp tới', (the['cong'], the['chuan']) == (r['tong']['luong'], r['chuan']) == (18, 26), (the, r['tong']['luong'], r['chuan']))
    kt('chuỗi ngày đúng giờ, số lần muộn không đổi vì ngày sắp tới', (the['chuoi'], the['muon']) == (15, 0), the)
    db.execute("UPDATE nhan_vien SET ngay_vao='2027-01-15' WHERE id=?", (v['tn'],))
    the, r = tn.get('/tt/api/trang-toi')[1]['cong'], cong('tn', '2027-01')
    kt('vào giữa tháng: vẫn bằng Bảng công', (the['cong'], the['chuan']) == (r['tong']['luong'], r['chuan']), (the, r['chuan']))
    kt('vào giữa tháng: trả ngày vào làm để màn không ghi là cả tháng', (the.get('tu_vao'), the.get('toi_nghi')) == ('2027-01-15', ''), the)
    db.execute("UPDATE nhan_vien SET ngay_vao='2025-01-01',nghi_viec=1,ngay_nghi='2027-01-25' WHERE id=?", (v['tn'],))
    the, r = tn.get('/tt/api/trang-toi')[1]['cong'], cong('tn', '2027-01')
    kt('sắp nghỉ việc giữa tháng: trả ngày nghỉ, số vẫn bằng Bảng công', (the.get('tu_vao'), the.get('toi_nghi'), the['chuan']) == ('', '2027-01-25', r['chuan']), the)
    db.execute("UPDATE nhan_vien SET nghi_viec=0,ngay_nghi='' WHERE id=?", (v['tn'],))
    the = tn.get('/tt/api/trang-toi')[1]['cong']
    kt('làm đủ tháng: không có mốc giữa tháng', (the.get('tu_vao'), the.get('toi_nghi')) == ('', ''), the)
    kt('màn Trang của tôi, Bảng công, Chấm công nói rõ tính từ ngày vào làm', 'từ ngày vào làm ${' in js('trang-toi') and js('ns-bang-cong').count('ông chuẩn trong thời gian làm việc') >= 4 and 'công chuẩn trong thời gian làm việc' in js('ns-cham-cong') and not re.search('chuẩn cả tháng|chuẩn của tháng', js('ns-bang-cong') + js('ns-cham-cong')))
    kt('Excel công: cột ghi Công chuẩn trong thời gian làm việc', 'Công chuẩn trong thời gian làm việc' in doc_xlsx(hr.get(f'{B}excel?thang=2027-01')[1])[0])
    kt('màn ghi rõ gồm lễ và phép', 'Công hưởng lương trên công chuẩn cả tháng, gồm cả ngày lễ và phép đã duyệt' in js('trang-toi'))

    # ---------- Trình bảng lương, phần so dấu nằm ở ns_luong_le_kiem.py ----------
    m.gio(TU)
    for t in ('hr', 'gd', 'tn', 'a', 'b', 'c', 'kt'):
        cham(t, lam)
    for t, i in v.items():
        kt('đặt mức ' + t, muc(i, 12_000_000)[0] == 200)
    don('a', 'them_gio', '2027-02-09', phut=100)
    _, x = khoan('a', 1_000_000)
    kt('chốt công tháng 2', hr.post(B + 'chot', {'thang': T, 'van_chot': True, 'ly_do': 'Bài kiểm'})[1].get('ok'))
    D = bang()
    kt('trình', gui('trinh', D, ktn)[0] == 200 and not bang()['trinh']['lech'] and bang()['duoc']['chot'])
    dau = json.loads(db.execute('SELECT dau FROM luong_trinh').fetchone()[0])
    kt('bảng đã trình ở bản 15.0 vẫn khớp: dấu không tính ô thêm để ghi phép nhân', dau[str(v['a'])] == LL.dau_nguoi([{'nv': {'id': v['a']}, 'k': (k := nguoi(v['a'])['dong']['k']) | {'them': [{i: o for i, o in x.items() if i != 'luong'} for x in k['them']]}}])[str(v['a'])] and k['them'])

    # ---------- Người không có trong bảng công đã chốt ----------
    so_cu = {r['nv']['id']: r['k'] for r in bang()['ds']}
    ma, r = hr.post('/tt/api/ns/ho-so/luu', {'ten': 'Người thêm muộn', 'ngay_vao': T + '-10'})
    moi = r['id']
    kt('lưu hồ sơ nhắc ngay tháng đã chốt công', ma == 200 and any('02/2027' in i and 'mở chốt công' in i for i in r['bao']), r)
    kt('ngày vào ở tháng chưa chốt thì không nhắc', hr.post('/tt/api/ns/ho-so/luu', {'ten': 'Người tháng này', 'ngay_vao': '2027-03-01'})[1]['bao'] == [])
    D = bang()
    kt('Bảng lương liệt kê thiếu công, không trình, không duyệt được', [(i['nv'], i['viec'][:32]) for i in D['viec']] == [(moi, 'Chưa có trong bảng công đã chốt.')] and not D['duoc']['chot'] and not bang(ktn)['duoc']['trinh'] and gui('trinh', D, ktn)[0] == 400 and gui('chot', D, chu)[0] == 400, D['viec'])
    kt('số của người khác đứng yên', {r['nv']['id']: r['k'] for r in D['ds'] if r['k']} == so_cu and any(r['nv']['id'] == moi and r['k'] is None for r in D['ds']))
    kt('Excel lương không hỏng vì dòng thiếu công', any('bảng công đã chốt' in str(i) for d in doc_xlsx(ktn.get(f'{L}excel?thang={T}')[1]) for i in d))
    ghi = lambda ai, nv, **k: ai.post(L + 'khong-tinh', {'nv': nv, 'thang': T, 'ly_do': 'Tháng đó chưa nhận việc', **k})  # noqa: E731
    kt('nhân viên, trưởng phòng, Nhân sự, Giám đốc không ghi được', [ghi(i, moi)[0] for i in (a, tn, hr, gd)] == [403] * 4)
    kt('dữ liệu hỏng bị chặn', [ghi(ktn, *i[:1], **i[1])[0] for i in ((moi, {'ly_do': ''}), (moi, {'thang': '2027-13'}), ('x', {}), (99999, {}), (v['a'], {}), (moi, {'thang': '2027-01'}), (moi, {'bo': True}))] == [400, 400, 400, 404, 400, 400, 404])
    kt('Kế toán không tự ghi cho mình', ghi(ktn, v['kt'])[0] == 403)
    r = cung_luc(lambda: ghi(ktn, moi), lambda: ghi(chu, moi))
    kt('gửi hai lần vẫn một dòng', [i[0] for i in r] == [200, 200] and db.execute('SELECT COUNT(*) FROM luong_khong_tinh').fetchone()[0] == 1, r)
    D = bang()
    kt('ghi xong thì hết chặn, Giám đốc thấy lý do và phải có bản trình mới', not D['viec'] and [(i['nv'], i['ly_do']) for i in D['khong_tinh']] == [(moi, 'Tháng đó chưa nhận việc')] and D['trinh']['lech'] and not D['duoc']['chot'] and bang(ktn)['duoc']['trinh'], D['trinh'])
    kt('ngăn kéo của người đó nói rõ', nguoi(moi)['dong'] is None and nguoi(moi)['khong_tinh']['ly_do'] and nguoi(moi)['ghi_khong_tinh'] and nguoi(moi, ai=hr)['khong_tinh'] is None)
    cu_ = ghi(ktn, moi, bo=False)
    kt('bo: false là ghi, giá trị lạ bị chặn và không đổi gì', cu_[0] == 200 and [ghi(ktn, moi, bo=i)[0] for i in ('true', 1, 0, None, 'co')] == [400] * 5 and len(bang()['khong_tinh']) == 1)
    r = ghi(ktn, moi, ly_do='x' * 301)
    kt('lý do quá 300 ký tự: báo lỗi, không cắt ngầm', r[0] == 400 and '300' in r[1]['loi'] and bang()['khong_tinh'][0]['ly_do'] == 'Tháng đó chưa nhận việc', r)
    kt('lý do đúng 300 ký tự thì giữ đủ, lý do không phải chữ bị chặn', ghi(ktn, moi, ly_do='y' * 300)[0] == 200 and bang()['khong_tinh'][0]['ly_do'] == 'y' * 300 and ghi(ktn, moi, ly_do=['a', 'b', 'c'])[0] == 400)
    ghi(ktn, moi)
    thuong = lambda loai='thuong', tien=700_000: ktn.post(L + 'khoan', {'nv': moi, 'thang': T, 'loai': loai, 'tien': tien, 'ten': 'Thưởng nóng'})  # noqa: E731
    con = lambda: [i[0] for i in db.execute('SELECT id FROM khoan_luong WHERE nv_id=? AND bo=0', (moi,))]  # noqa: E731
    r = thuong()
    kt('đã ghi không tính lương thì không thêm khoản được, nói rõ vì sao', r[0] == 400 and 'không tính lương tháng 02/2027' in r[1]['loi'] and not con(), r)
    x = doc_xlsx(ktn.get(f'{L}excel?thang={T}')[1])
    i = next((i for i in x if i[1] == 'Người thêm muộn'), None)
    kt('Excel lương có người không tính kèm lý do, ai ghi; tổng không đổi', i and i[x[0].index('Ghi chú')] == 'Không tính lương tháng này: Tháng đó chưa nhận việc (Người kt ghi)' and x[-1][1] == 'Tổng cộng' and x[-1][x[0].index('Thực lĩnh')] == bang()['tong_ct'] and len(x) == len(bang()['ds']) + 3, i)
    sale = db.execute("SELECT id FROM phong WHERE ten='Sale'").fetchone()[0]
    kt('Excel lương lọc phòng khác thì không có người đó', not any(i[1] == 'Người thêm muộn' for i in doc_xlsx(ktn.get(f'{L}excel?thang={T}&phong={sale}')[1])))
    ghi(ktn, moi, bo=True)
    kt('bỏ ghi rồi thì thêm khoản được', thuong()[0] == 200 and len(con()) == 1)
    r = ghi(ktn, moi)
    kt('còn khoản thưởng 700.000đ: không ghi không tính được, nói rõ còn khoản gì', r[0] == 400 and 'còn 1 khoản thưởng trong tháng' in r[1]['loi'] and len(con()) == 1 and not bang()['khong_tinh'] and len(bang()['viec']) == 1, r)
    kt('màn thấy khoản đang chờ để bỏ, Nhân sự không thấy tiền', [(i['loai'], i['tien']) for i in nguoi(moi, ai=ktn)['khoan_cho']] == [('thuong', 700_000)] and not nguoi(moi, ai=hr)['khoan_cho'] and nguoi(v['a'])['khoan_cho'] == [] and 'R.khoan_cho' in js('ns-luong'))
    thuong('tam_ung', 200_000), thuong('tam_ung', 100_000)
    r = ghi(chu, moi)
    kt('nhiều khoản thì kể đủ loại và số khoản', r[0] == 400 and '1 khoản thưởng, 2 khoản tạm ứng' in r[1]['loi'], r)
    db.execute("INSERT OR REPLACE INTO luong_khong_tinh(thang,nv_id,ly_do,luc,bo) VALUES(?,?,'Ghi từ trước','x',0)", (T, moi))
    kt('ghi từ trước mà vẫn còn khoản: báo thiếu công lại, không cho trình', len(bang()['viec']) == 1 and not bang()['khong_tinh'] and gui('trinh', bang(), ktn)[0] == 400)
    db.execute('UPDATE luong_khong_tinh SET bo=1')
    kt('bỏ hết khoản rồi thì ghi được', [ktn.post(L + 'khoan-bo', {'nv': moi, 'id': i})[0] for i in con()] == [200] * 3 and ghi(ktn, moi)[0] == 200 and len(bang()['khong_tinh']) == 1)
    kq = []
    for _ in range(4):  # hai người bấm cùng lúc: không bao giờ vừa ghi không tính vừa còn khoản
        ghi(ktn, moi, bo=True), [ktn.post(L + 'khoan-bo', {'nv': moi, 'id': i}) for i in con()]
        r = cung_luc(lambda: ghi(chu, moi), thuong)
        kq.append((sorted(i[0] for i in r), len(con()) + len(bang()['khong_tinh'])))
    kt('ghi không tính và thêm khoản cùng lúc: chỉ một việc được', all(i == ([200, 400], 1) for i in kq), kq)
    [ktn.post(L + 'khoan-bo', {'nv': moi, 'id': i}) for i in con()], ghi(ktn, moi)
    kt('bỏ ghi thì báo thiếu công lại', ghi(ktn, moi, bo=True)[0] == 200 and len(bang()['viec']) == 1)
    chu.post(B + 'mo-chot', {'thang': T, 'ly_do': 'Thêm người'})
    muc(moi, 12_000_000, tu=T + '-10'), hr.post(B + 'chot', {'thang': T, 'van_chot': True, 'ly_do': 'Bài kiểm'})
    kt('mở chốt rồi chốt lại: người đó có trong bảng lương, hết báo', not bang()['viec'] and nguoi(moi)['dong']['k'] and not nguoi(moi)['ghi_khong_tinh'], bang()['viec'])
    D_ = bang()
    kt('chưa lùi ngày vào thì không nhắc', D_.get('chua_tinh') == [])
    r = hr.post('/tt/api/ns/ho-so/luu', {'id': moi, 'ngay_vao': T + '-03'})
    kt('lùi ngày vào của người đã có trong bản chốt: nhắc ngay và có lưu ý ở Bảng lương', r[0] == 200 and any('ngày vào làm cũ' in i for i in r[1]['bao']) and any('6 ngày làm từ 03/02/2027 tới 09/02/2027' in i for i in nguoi(moi)['dong']['canh_bao']), (r, nguoi(moi)['dong']['canh_bao']))
    sot = bang().get('chua_tinh')
    kt('đầu Bảng lương có người và số ngày chưa tính lương, hộp trình và duyệt nhắc lại', [(i['nv'], i['ngay'], i['cau'][:10]) for i in sot or []] == [(moi, 6, '6 ngày làm')] and 'D.chua_tinh?.length' in js('ns-luong') and '${nhacSot}' in js('ns-luong'), sot)
    kt('chỉ nhắc, tiền không đổi', bang()['tong_ct'] == D_['tong_ct'] and not bang()['viec'])

    # ---------- Phép lúc chốt và hiện nay ----------
    db.execute("INSERT INTO don(nv_id,loai,tu,den,so_ngay,trang_thai,tao) VALUES(?,'phep','2027-03-08','2027-03-10',3,'duyet','x')", (v['a'],))
    r, hs, cb = cong('a', T), a.get('/tt/api/ns/ho-so/mot')[1]['phep'], a.get('/tt/api/ns/don/chuan-bi')[1]['phep']
    kt('tháng đã chốt: số lúc chốt giữ nguyên, kèm số hiện nay bằng Hồ sơ và Đơn từ', r['phep']['con'] == 10 and r['phep_nay']['con'] == hs['con'] == cb['con'] == 7 and r['phep_nay']['nam'] == 2027, (r['phep'], r['phep_nay'], hs))
    kt('tháng chưa chốt chỉ một số phép', cong('a', '2027-03')['phep_nay'] is None and cong('a', '2027-03')['phep']['con'] == 7)
    kt('màn ghi rõ hai số', all(i in js('ns-bang-cong') for i in ('Phép còn lúc chốt', 'Phép còn hiện nay')))

    # ---------- Ngoài giờ của tháng đã chốt ----------
    ng = lambda ai=chu, t=T: ai.get(f'/tt/api/ns/ngoai-gio?thang={t}&moi=100')  # noqa: E731
    db.execute("UPDATE cham SET luc='2027-03-02T19:00:00' WHERE nv_id=? AND ngay='2027-03-02'", (v['a'],))
    cham('b', ['2027-03-01'], ra='19:00')
    truoc, t3 = ng()[1], ng(t='2027-03')[1]
    lich = json.loads(db.execute('SELECT lich FROM ca').fetchone()[0])
    db.execute('UPDATE ca SET lich=?', (json.dumps({k: o | {'vao': '10:30', 'ra': '16:00'} for k, o in lich.items()}),))
    kt('đổi ca: tháng đã chốt không đổi, tháng chưa chốt tính theo ca mới', ng()[1] == truoc and not truoc['ca_nay'] and ng(t='2027-03')[1]['ds'] != t3['ds'], (truoc['tong'], ng()[1]['tong']))
    kt('quyền xem như cũ', ng(a)[0] == 403 and {i['nv']['ten'] for i in ng(tn)[1]['ds']} <= {'Người a', 'Người b'})
    dl = json.loads(db.execute('SELECT du_lieu FROM chot WHERE thang=?', (T,)).fetchone()[0])
    db.execute('UPDATE chot SET du_lieu=? WHERE thang=?', (json.dumps(dl | {'lich': {i: {k: o for k, o in x.items() if k != 'ca'} for i, x in dl['lich'].items()}}), T))
    r = ng()
    kt('tháng chốt từ bản cũ chưa giữ giờ ca: vẫn xem được và nói rõ đang theo ca hiện nay', r[0] == 200 and r[1]['ca_nay'] is True and r[1]['tong'] > 0 and 'D.ca_nay' in js('ns-ngoai-gio'), r[1].get('tong'))
    db.execute('UPDATE chot SET du_lieu=? WHERE thang=?', (json.dumps(dl), T))
    db.execute('UPDATE ca SET lich=?', (json.dumps(lich),))

    # ---------- Hạ phép riêng thành âm ----------
    don('b', 'phep', '2027-03-15', '2027-03-20', so=6)
    rieng = lambda ai=hr, **k: ai.post(P, {'viec': 'rieng', 'nv_id': v['b'], 'phep_nam': 2, **k})  # noqa: E731
    r = rieng()
    la = lambda: db.execute('SELECT phep_nam FROM nhan_vien WHERE id=?', (v['b'],)).fetchone()[0]  # noqa: E731
    kt('hạ mức riêng làm phép âm: hỏi lại, nói rõ số âm, chưa lưu', r[0] == 409 and 'âm 4 ngày' in r[1]['loi'] and la() is None, r)
    kt('van_luu bậy không lọt, người thường không đụng được', rieng(van_luu='co')[0] == 409 and rieng(a, van_luu=True)[0] == 403 and la() is None)
    kt('đồng ý thì lưu', rieng(van_luu=True)[0] == 200 and la() == 2)
    kt('nâng lên mà vẫn còn âm thì không hỏi, mức đủ dùng thì lưu ngay', rieng(phep_nam=3)[0] == 200 and rieng(phep_nam=12)[0] == 200 and rieng(phep_nam=2, van_luu=True)[0] == 200)
    kt('năm sai bị chặn', rieng(nam='1999')[0] == 400)

    # ---------- Hạ mức chung làm nhiều người âm ----------
    rieng(phep_nam=''), don('c', 'phep', '2027-03-22', '2027-03-25', so=4)
    phep = lambda: {i['nv']['id']: i['con'] for i in hr.get(P + '?nam=2027&moi=100')[1]['ds']}  # noqa: E731
    cai = lambda: [tuple(i) for i in db.execute("SELECT * FROM cai_dat WHERE khoa LIKE 'phep_%' OR khoa='tham_nien' ORDER BY khoa")]  # noqa: E731
    chung = lambda ai=hr, so=3, **k: ai.post(P, {'viec': 'chuan', 'phep_nam': so, 'tham_nien': 5, **k})  # noqa: E731
    cu_, cai_, r = phep(), cai(), chung()
    kt('hạ mức chung làm phép âm: hỏi lại, nói mấy người và âm nhiều nhất, chưa lưu gì', r[0] == 409 and 'năm 2027 có 3 người âm phép, âm nhiều nhất 3 ngày' in r[1]['loi'] and phep() == cu_ and cai() == cai_, r)
    kt('van_luu bậy không lọt, người thường không đụng được', [chung(van_luu=i)[0] for i in ('co', 1)] == [409] * 2 and chung(a, van_luu=True)[0] == 403 and cai() == cai_)
    kt('đồng ý thì lưu', chung(van_luu=True)[0] == 200 and phep()[v['b']] == -3 and phep()[v['c']] == -1, phep())
    kt('nâng lên mà vẫn còn âm thì không hỏi', chung(so=4)[0] == 200 and phep()[v['b']] == -2)
    kt('bớt phép thâm niên mà thành âm thì cũng hỏi', chung(so=5, tham_nien=1)[0] == 200 and phep()[v['b']] == 1 and chung(so=5, tham_nien=0)[0] == 409)
    kt('mức đủ dùng thì lưu ngay', chung(so=12)[0] == 200 and phep() == cu_, (phep(), cu_))
    kt('màn hỏi lại cho cả hai cách đổi mức', js('ns-don-tu').count('hoiAm(van_luu') == 2)
    rieng(phep_nam=2, van_luu=True)
    db.execute("DELETE FROM don WHERE nv_id IN(?,?) AND loai='phep'", (v['b'], v['c']))
    don('b', 'phep', '2027-03-01', so=6, den='2027-03-06')
    m.gio('2027-03-25T09:00:00')
    db.execute("UPDATE nhan_vien SET nghi_viec=1,ngay_nghi='2027-03-20' WHERE id=?", (v['b'],))
    con, d_ = next(i for i in hr.get(P + '?nam=2027&moi=100')[1]['ds'] if i['nv']['id'] == v['b'])['con'], nguoi(v['b'], '2027-03')['dong']
    kt('nghỉ việc đang âm phép: Bảng lương cảnh báo, không tự trừ tiền', con < 0 and any('phép đang âm' in i and f'{-con:g}'.replace('.', ',') + ' ngày' in i for i in d_['canh_bao']) and not d_['chan'] and d_['k']['tru'] == 0 and d_['k']['thuc_linh'] == d_['k']['tong'], (con, d_['canh_bao']))

    # ---------- Đổi ngày làm việc sau khi thêm khoản ----------
    t3, x3 = '2027-03', hr.post('/tt/api/ns/ho-so/luu', {'ten': 'Người đổi ngày', 'ngay_vao': '2027-03-01'})[1]['id']
    chu.post(L + 'muc', {'nv': x3, 'tu': '2027-03-01', 'luong': 9_000_000, 'pc': [], 'bh': False, 'luong_bh': 0, 'npt': 0, 'thue': 'khong'})
    k3 = ktn.post(L + 'khoan', {'nv': x3, 'thang': t3, 'loai': 'thuong', 'tien': 777_000, 'ten': 'Thưởng nóng'})
    viec3 = lambda ai=ktn: [i['viec'] for i in bang(ai, t3)['viec'] if i['nv'] == x3]  # noqa: E731
    roi = {}
    for ten, sua in (('vào làm', "ngay_vao='2027-04-01'"), ('nghỉ việc', "ngay_vao='2027-01-01',nghi_viec=1,ngay_nghi='2027-02-20'")):
        db.execute(f'UPDATE nhan_vien SET {sua} WHERE id=?', (x3,))
        roi[ten] = viec3()
    kt('đổi ngày vào làm, ngày nghỉ làm khoản thưởng rơi khỏi bảng lương: chặn trình và nói còn khoản gì', k3[0] == 200 and all(len(i) == 1 and 'Còn 1 khoản thưởng' in i[0] for i in roi.values()), (k3, roi))
    n3 = nguoi(x3, t3, ktn)
    kt('mở người đó thấy khoản để bỏ, không có nút ghi không tính lương; Nhân sự không thấy tiền', [i['tien'] for i in n3['khoan_cho']] == [777_000] and not n3['ghi_khong_tinh'] and not nguoi(x3, t3, hr)['khoan_cho'], n3.get('khoan_cho'))
    kt('dòng trong bảng ghi nhãn ngắn, câu đủ ở khung Cần xử lý', next(r for r in bang(t=t3)['ds'] if r['nv']['id'] == x3)['roi_khoan'] == 1 and "r.roi_khoan ? 'Còn khoản" in js('ns-luong'))
    kt('người này không bị đếm là chưa có mức lương ở Tổng quan', toan_canh._tinh_luong(t3)['chua_muc'] == sum(not r['k'] and not r['thieu_cong'] for r in bang(t=t3)['ds']) - 1)
    kt('bỏ khoản thì hết chặn', n3['khoan_cho'] and ktn.post(L + 'khoan-bo', {'nv': x3, 'id': n3['khoan_cho'][0]['id']})[0] == 200 and not viec3())

    # ---------- Nhãn ----------
    k = nguoi(v['a'])['dong']['k']
    x = k['them'][0]
    kt('phiếu lương: lương ÷ giờ của tháng × phút × hệ số ra đúng tiền làm thêm', int(x['luong'] * x['phut'] * x['he_so'] / (round(k['gio'] * 60) * 100) + .5) == x['tien'] and 'x.luong' in js('ns-luong'), (k['gio'], x))
    kt('Excel lương ghi Công chuẩn cả tháng', 'Công chuẩn cả tháng' in doc_xlsx(ktn.get(f'{L}excel?thang={T}')[1])[0] and not re.search(r'công chuẩn(?! cả tháng)', js('ns-luong'), re.I))
    db.execute("UPDATE muc_luong SET bo=1 WHERE nv_id IN(?,?)", (v['c'], v['tn']))
    r, D = toan_canh._tinh_luong('2027-03'), bang(t='2027-03')
    kt('Chi phí lương ở Tổng quan nói còn mấy người chưa có mức lương', r['tong'] == D['cong_tien']['chi_phi'] and r['chua_muc'] == D['tong'] - D['co_luong'] >= 2 and r['dang_chay'] and not toan_canh._tinh_luong(T)['dang_chay'], (r, D['tong'], D['co_luong']))
    kt('nhãn tạm tính nói gồm lễ, phép đã duyệt sắp tới', all('ngày lễ và phép đã duyệt sắp tới' in js(i) for i in ('tong-quan', 'ns-luong')) and 'chưa có mức lương' in js('tong-quan'))
    db.close()
