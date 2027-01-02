"""Luật chủ dự án duyệt: báo cáo tuần chỉ trích bản tháng đã duyệt, người viết không tự chốt hồ sơ, sửa hợp đồng đang chia thì về nội bộ, bật tiền phải xác nhận đúng bản đã xem. Dấu bản lúc chia và hồ sơ ở dv_dau_ban.py. Dữ liệu ở đây là dựng để thử."""
import json
import os
import subprocess
import sys

from kiem.dich_vu import ng, sua_khai


def kiem(t):
    for phan in (_bao_cao, _chot, _hop_dong, _chuong, _bat_tien):
        phan(t)


def _chia(m, loai, i, c=True, **k):
    """Cho khách xem đúng bản vừa mở: gửi kèm dấu bản như màn đang làm."""
    if loai == 'mc':
        return m.post('dv/hs/chia', **{'loai': 'mc', 'id': i, 'chia': int(c), 'pb': m.get('dv/mc/mot', id=i)[1].get('pb')} | k)
    return m.post('dv/hd/chia', **{'loai': loai, 'id': i, 'chia': c, 'dau_ban': m.get(f'dv/{loai}/mot', id=i)[1].get('dau_ban')} | k)


def _bao_cao(t):
    ok, ql = t.ok, t.ql
    from crm import core, dv_bct as R
    tu = core.cong_ngay(R._tuan(ng(0)), -14)  # tuần đã hết từ lâu
    thang, luc, soan_do = R.thang_cua(tu), core.bay_gio(), 'Chữ tháng đang soạn dở'
    t.sql("INSERT INTO dv_hm(ten,tt,xong_luc,khach_duyet,created,updated) VALUES('Việc gốc của tuần',3,?,1,?,?)", tu + 'T09:00:00', luc, luc)
    nd = json.dumps({f'xong_{tu}': soan_do, f'bai_{tu}': 'Bài tháng đang soạn dở'}, ensure_ascii=False)
    tuan = lambda: ql.get('dv/bct', ngay=tu)[1]  # noqa: E731
    lay = lambda: ql.post('dv/bct/lay-lai', id=tuan()['bc']['id'], so=tuan()['bc']['so'])  # noqa: E731
    dat = lambda tt: t.sql('UPDATE dv_bct SET tt=? WHERE tuan=?', tt, thang)  # noqa: E731
    ok('chưa có báo cáo tháng thì tuần tự lấy số, không báo thiếu', tuan()['trich'] == '' and not tuan().get('trich_cho'), tuan())
    t.sql('INSERT INTO dv_bct(tuan,nd,lay_ngay,tt,tay,created,updated) VALUES(?,?,?,0,?,?,?)', thang, nd, ng(0), '[]', luc, luc)
    d = tuan()
    ok('bản tháng đang soạn: màn báo trước là chưa có bản đã duyệt', d['trich'] == '' and d.get('trich_cho') == thang, d)
    for tt, ten in ((0, 'đang soạn'), (1, 'chờ duyệt')):
        dat(tt)
        r = ql.post('dv/bct/soan', ngay=tu) if tt == 0 else lay()
        d = tuan()
        ok(f'bản tháng {ten}: báo cáo tuần để trống việc xong, bài đăng', r[0] == 200 and d['bc']['nd']['xong'] == '' == d['bc']['nd']['bai'] and 'soạn dở' not in d['bc']['chu'], d['bc'])
        ok(f'bản tháng {ten}: người soạn được báo rõ, khách không đọc câu đó', 'Chưa có báo cáo tháng' in str(d['bc']['canh']) and 'đã duyệt' in str(d['bc']['canh']) and 'Chưa có báo cáo tháng' not in d['bc']['chu'], d['bc'])
    ok('nhật ký soạn nói vì sao trống, không nói là đã trích', 'Chưa có báo cáo tháng' in str(d['lich_su']) and 'trích từ báo cáo tháng' not in str(d['lich_su']), d['lich_su'])
    buoc = lambda viec, **k: ql.post('dv/bct/buoc', id=tuan()['bc']['id'], so=tuan()['bc']['so'], viec=viec, **k)  # noqa: E731
    buoc('gui')
    ok('duyệt bản tuần còn trống thì phải đọc lời báo trước', buoc('duyet')[0] == 409)
    dat(2)
    d = tuan()
    ok('bản tháng vừa duyệt: bản tuần không tự đổi, nhắc lấy lại', d['trich'] == thang and d['bc']['nd']['xong'] == '' and 'Lấy lại số mới' in str(d['bc']['canh']), d['bc'])
    lay()
    d = tuan()
    ok('lấy lại thì trích đúng chữ của bản tháng đã duyệt, hết lời báo', d['bc']['nd']['xong'] == soan_do and 'báo cáo tháng' not in str(d['bc']['canh']), d['bc'])
    buoc('gui')
    r = buoc('duyet', da_xem=True)
    chu = (tuan()['duyet'] or {}).get('chu')
    dat(0)
    d = tuan()
    ok('bản tháng sửa lại sau đó: bản tuần đã duyệt giữ nguyên từng chữ', r[0] == 200 and chu and soan_do in chu and d['duyet']['chu'] == chu and d['bc']['tt'] == 2 and d['bc']['nd']['xong'] == soan_do, (r, d['bc']))


def _chot(t):
    ok, ql, A = t.ok, t.ql, t.id1
    luc, Q = '2026-01-01T08:00:00', t.sql("SELECT id FROM users WHERE username='quanly'")[0][0]

    def khach(ten, vai, bo=0):
        t.sql('INSERT INTO dv_dt(ten,vai,bo,created,updated) VALUES(?,?,?,?,?)', ten, vai, bo, luc, luc)
        return t.sql('SELECT MAX(id) FROM dv_dt')[0][0]
    quyet, mot, chuyen, lam, nghi = khach('Khách quyết', 'quyet'), khach('Khách đầu mối', 'dau_moi'), khach('Khách duyệt bài', 'duyet'), khach('Khách làm', 'lam'), khach('Khách đã thôi', 'quyet', 1)
    phan = lambda m=ql, k='dn': m.get('dv/mc/mot', id=k)[1]  # noqa: E731
    chot = lambda m=ql, k='dn', **b: m.post('dv/mc/chot', **({'id': k, 'pb': phan(k=k)['pb'], 'nguon': 'Buổi họp thử'} | b))  # noqa: E731
    t.sql("UPDATE users SET role='cmo' WHERE id=?", A)
    co = bool({A} & {r[0] for r in t.sql('SELECT id FROM users WHERE active=1')})
    ql.post('dv/mc', id='dn', nd='Nội dung thử')
    r = chot()
    ok('người viết không tự chốt khi còn người khác', co and r[0] == 400 and 'người viết' in r[1]['loi'], r)
    r = chot(chot_dt=quyet)
    ok('có khách xác nhận cũng không tự chốt khi còn người khác', r[0] == 400 and phan()['tt'] == 1, r)
    d = phan()
    ok('màn biết người này không chốt được và ai chốt được', d.get('tu_chot') == {'duoc': False, 'mot_minh': False, 'ai': [A]}, d.get('tu_chot'))
    ok('người khác thấy mình chốt được', (phan(t.s1).get('tu_chot') or {}).get('duoc') is True, phan(t.s1).get('tu_chot'))
    ok('danh sách khách để chọn chỉ gồm người quyết định, đầu mối đang dùng', {k['id'] for k in d.get('khach_chot', ())} == {quyet, mot}, d.get('khach_chot'))
    r = chot(t.s1, chot_ten='Tên gõ bừa')
    ok('gõ tên bất kỳ thì không nhận', r[0] == 400 and phan()['tt'] == 1, r)
    for i, ten in ((chuyen, 'chỉ duyệt chuyên môn'), (lam, 'chỉ làm việc'), (nghi, 'đã thôi'), (999999, 'không có thật')):
        r = chot(t.s1, chot_dt=i)
        ok(f'người phía khách {ten} thì không nhận', r[0] == 400 and phan()['tt'] == 1, r)
    r = chot(t.s1, chot_dt=quyet)
    d = phan()
    ok('người khác chốt được, tên khách lấy từ máy chủ', r[0] == 200 and d['tt'] == 2 and d['chot_ten'] == 'Khách quyết' and d['chot_boi'] == A, (r, d))
    r = chot(chot_dt=mot)
    ok('người viết cũng không tự rà lại khi còn người khác', r[0] == 400 and phan()['chot_ten'] == 'Khách quyết', r)
    # Bài đã chốt từ trước, tên gõ tay: vẫn nguyên
    ql.post('dv/mc', id='loi', nd='Bài cũ thử')
    t.sql("UPDATE dv_mc SET tt=2,nguon='Họp cũ',chot_ten='Tên cũ gõ tay',chot_boi=?,chot_ngay=?,ra_lai=? WHERE phan='loi'", Q, ng(-9), ng(30))
    ok('bài đã chốt từ trước giữ nguyên', phan(k='loi')['tt'] == 2 and phan(k='loi')['chot_ten'] == 'Tên cũ gõ tay')
    ok('người khác rà lại bài cũ, không chọn khách thì giữ tên cũ', chot(t.s1, 'loi')[0] == 200 and phan(k='loi')['chot_ten'] == 'Tên cũ gõ tay')
    # Chỉ còn một mình: người còn lại nghỉ, hoặc không có quyền
    ql.post('dv/mc', id='khach', nd='Chỉ một người thử')
    t.sql('UPDATE users SET active=0 WHERE id=?', A)
    ok('người đã nghỉ không tính là còn người khác', (phan(k='khach').get('tu_chot') or {}).get('mot_minh') is True, phan(k='khach').get('tu_chot'))
    r = chot(k='khach')
    ok('còn một mình thì tự chốt được, nhật ký ghi rõ', r[0] == 200 and 'không còn người khác' in str(phan(k='khach')['lich_su'][0]), (r, phan(k='khach')['lich_su'][:1]))
    t.sql("UPDATE users SET active=1,role='nv' WHERE id=?", A)
    ql.post('dv/mc', id='van_de', nd='Vai không có quyền thử')
    ok('người không có quyền chốt không tính', chot(k='van_de')[0] == 200)
    ok('nhân viên không có quyền thì vẫn bị chặn', chot(t.s1, 'van_de')[0] == 403)


def _hop_dong(t):
    ok, ql = t.ok, t.ql
    from crm import core, dv_cong as C
    lay = lambda i, loai='hd': ql.get(f'dv/{loai}/mot', id=i)[1]  # noqa: E731
    chia = lambda i, loai='hd': _chia(ql, loai, i)  # noqa: E731

    def sua(i, loai='hd', **k):
        r = lay(i, loai)
        return ql.post('dv/' + loai, **{**{c: v for c, v in r.items() if not isinstance(v, (dict, list))}, 'ly_do': 'Gõ sai lúc nhập', **k})
    hd = ql.post('dv/hd', loai='hd', ten='Hợp đồng thử', so='01', tu=ng(-30), den=ng(300))[1]['id']
    dk = ql.post('dv/dk', hd_id=hd, ten='Viết bài', nd='Câu chữ cũ', sl=8, don_vi='bài', chu_ky='thang', nhom='pham_vi')[1]['id']
    ql.post('dv/hd/tt', id=hd, tt=1)
    chia(hd), chia(dk, 'dk')
    t.sql('DELETE FROM settings WHERE key=?', C.KHOA_TIEN)
    db = core.mo_db(t.db_path)
    cong = lambda: C.hop_dong(db, {'vai': 'quyet'}, {})  # noqa: E731
    thay = lambda: ({h['id'] for h in cong()['hd']}, {d['id'] for d in cong()['dk']})  # noqa: E731
    ok('đang chia thì cổng khách thấy', thay() == ({hd}, {dk}), cong())
    d = lay(dk, 'dk')
    ok('màn biết cột khách thấy và ai chia lại được', 'nd' in d.get('khach_thay', ()) and 'lam_id' not in d['khach_thay'] and d.get('ai_chia'), d.get('khach_thay'))
    cot = {k for h in cong()['hd'] for k in h} | {k for h in cong()['dk'] for k in h}
    biet = {'id', 'loai', 'cha_id', 'tt', 'ten_loai', 'ten_tt', 'hd_id', 'cac_ky', 'link', 'tien'} | set(getattr(C, 'KHACH_THAY', {}).get('hd', ())) | set(getattr(C, 'KHACH_THAY', {}).get('dk', ()))
    ok('cổng khách không đưa ra cột nào ngoài danh sách đã khai', cot <= biet, cot - biet)
    ok('lưu mà không đổi gì thì giữ chia', sua(dk, 'dk')[0] == 200 and sua(hd)[0] == 200 and thay() == ({hd}, {dk}), lay(hd))
    sua(dk, 'dk', lam_id=t.id1)
    sua(hd, ghi_chu='Ghi chú nội bộ', lam_id=t.id1, bao_truoc=45, ky=ng(-31))
    ok('đổi chỗ khách không thấy thì giữ chia', thay() == ({hd}, {dk}) and lay(hd)['ghi_chu'] == 'Ghi chú nội bộ', (lay(hd)['chia'], lay(dk, 'dk')['chia']))
    for k, v in dict(nd='Câu chữ mới', ten='Viết bài mới', so='1.2', sl=9, don_vi='tin', chu_ky='quy', nhom='kpi', ben='hai').items():
        r = sua(dk, 'dk', **{k: v})
        ok(f'sửa {k} của điều khoản đang chia thì về nội bộ', r[0] == 200 and lay(dk, 'dk')['chia'] == 0 and thay() == ({hd}, set()), (r, lay(dk, 'dk')['chia']))
        chia(dk, 'dk')
        ok(f'chia lại thì khách thấy {k} mới', thay() == ({hd}, {dk}) and lay(dk, 'dk')[k] == v)
    for k, v in dict(ten='Hợp đồng thử sửa', so='02', tu=ng(-29), den=ng(301)).items():
        r = sua(hd, **{k: v})
        ok(f'sửa {k} của hợp đồng đang chia thì cả hợp đồng về nội bộ', r[0] == 200 and lay(hd)['chia'] == 0 and thay() == (set(), set()), (r, lay(hd)['chia']))
        chia(hd)
    ok('nhật ký ghi rõ vì sao thôi cho khách xem', 'Thôi cho khách xem' in str(lay(hd)['lich_su']) and 'chia lại' in str(lay(hd)['lich_su']), lay(hd)['lich_su'][:3])
    sua(hd, tien=5_000_000, link='https://example.com/a')
    ok('khách chưa được xem tiền thì đổi giá trị, link vẫn giữ chia', lay(hd)['chia'] == 1)
    t.sql("INSERT INTO settings(key,value) VALUES(?,'1')", C.KHOA_TIEN)
    sua(hd, tien=6_000_000)
    ok('khách đang xem được tiền thì đổi giá trị là về nội bộ', lay(hd)['chia'] == 0)
    chia(hd)
    sua(hd, link='https://example.com/b')
    ok('khách đang xem được link thì đổi link là về nội bộ', lay(hd)['chia'] == 0)
    db.close()


def _dung_hd(t, ten):
    """Một hợp đồng đang hiệu lực có một điều khoản thường, một điều khoản thanh toán, tất cả đang chia."""
    ql = t.ql
    hd = ql.post('dv/hd', loai='hd', ten=ten, tu=ng(-30), den=ng(300), tien=1_000_000)[1]['id']
    dk, tt = (ql.post('dv/dk', hd_id=hd, ten=f'{ten} {n}', nd='Chữ cũ', nhom=n)[1]['id'] for n in ('pham_vi', 'thanh_toan'))
    ql.post('dv/hd/tt', id=hd, tt=1)
    for loai, i in (('hd', hd), ('dk', dk), ('dk', tt)):
        _chia(ql, loai, i)
    return hd, dk, tt


def _sua(m, loai, i, **k):
    r = m.get(f'dv/{loai}/mot', id=i)[1]
    return m.post('dv/' + loai, **{**{c: v for c, v in r.items() if not isinstance(v, (dict, list))}, 'ly_do': 'Gõ sai lúc nhập', **k})


def _tin(t):
    """([dòng chuông chia lại], ai nhận loại tin nào). Chạy riêng với khai báo Dịch vụ, vì quyền đọc theo dự án đang mở."""
    ma = 'import json,sys; from crm import core, dv_noi_bo; print(json.dumps(dv_noi_bo.tin(core._noi(sys.argv[1]))))'
    ra = subprocess.run([sys.executable, '-X', 'utf8', '-c', ma, t.db_path], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env={**os.environ, 'CRM_DU_AN': t.du_an}, capture_output=True, text=True, encoding='utf-8', timeout=60)
    assert ra.returncode == 0, ra.stderr[-600:]
    d = json.loads(ra.stdout)
    return [v for v in d['tin'] if v['khoa'].startswith('dv_chia:')], d['nhan']


def _chuong(t):
    ok, ql, A, B = t.ok, t.ql, t.id1, t.id2
    Q = t.sql("SELECT id FROM users WHERE username='quanly'")[0][0]
    t.sql("DELETE FROM settings WHERE key='dv_cong_tien'")
    t.sql("UPDATE users SET role='cmo' WHERE id=?", A)
    t.sql("UPDATE users SET role='dieu_phoi' WHERE id=?", B)
    t.sql('UPDATE dv_hd SET bo=1')  # hợp đồng của phần trước đang về nội bộ, gác ra để chỉ đếm chuông của phần này
    hd, dk, _ = _dung_hd(t, 'Tên kín')

    def tin():
        return _tin(t)
    ok('đang chia thì chưa có chuông', tin()[0] == [], tin()[0])
    luot = []
    for n in range(3):
        r = _sua(t.s1, 'dk', dk, nd=f'Chữ mới {n}')
        luot.append(tin()[0])
    v = (luot[2] or [{}])[0]
    ok('sửa điều khoản ba lần: một dòng, mã không đổi nên không reo lại', r[0] == 200 and [len(x) for x in luot] == [1, 1, 1] and luot[0] == luot[2], luot)
    ok('chuông mở đúng điều khoản, tới người chia lại được, không tới người vừa sửa', v.get('duong') == f'#hop-dong?dk={dk}' and sorted(v['ai']) == sorted([Q, B]), v)
    ok('chuông không có tên mục, số tiền', 'Tên kín' not in str(v) and 'Chữ mới' not in str(v), v)
    ok('người nhận nằm trong danh sách nhận loại tin đó', {Q, B} <= set(tin()[1].get(v.get('loai'), ())), tin()[1])
    _sua(ql, 'dk', dk, nd='Quản lý sửa tiếp')
    ok('quản lý tự sửa tiếp thì thôi nhận chuông của mục đó', [x['ai'] for x in tin()[0]] == [[B]], tin()[0])
    _chia(ql, 'dk', dk)
    ok('chia lại rồi thì hết chuông', luot[0] and tin()[0] == [], tin()[0])
    _sua(t.s1, 'dk', dk, nd='Sửa lần sau')
    _sua(t.s1, 'hd', hd, ten='Tên kín khác')
    ok('hai mục thì hai dòng, mỗi dòng mở đúng mục', {x['duong'] for x in tin()[0]} == {f'#hop-dong?dk={dk}', f'#hop-dong?mo={hd}'}, tin()[0])
    t.sql('UPDATE dv_dk SET bo=1 WHERE id=?', dk)
    ok('mục đã bỏ thì hết chuông', [x['duong'] for x in tin()[0]] == [f'#hop-dong?mo={hd}'], tin()[0])
    _chia(ql, 'hd', hd)
    _chia(ql, 'hd', hd, False)
    ok('người tự bấm thôi chia thì không báo', tin()[0] == [] and ql.get('dv/hd/mot', id=hd)[1]['chia'] == 0, tin()[0])
    ql.post('dv/mc', id='giong', nd='Phần đang chia')
    _chia(ql, 'mc', 'giong')
    t.s1.post('dv/mc', id='giong', nd='Phần vừa sửa', pb=1)
    ok('hồ sơ tự về nội bộ cũng có chuông mở đúng phần', [(x['duong'], sorted(x['ai'])) for x in tin()[0]] == [('#ho-so-da?mo=giong', sorted([Q, B]))], tin()[0])
    _chia(ql, 'mc', 'giong')
    ok('chia lại hồ sơ thì hết chuông', ql.get('dv/mc/mot', id='giong')[1]['chia'] == 1 and tin()[0] == [], tin()[0])


def _bat_tien(t):
    ok, Q = t.ok, t.sql("SELECT id FROM users WHERE username='quanly'")[0][0]
    from crm import core, dv_cong as C, dv_cong_bam as CB
    hd, dk, tt = _dung_hd(t, 'Hợp đồng số')
    KH = t.sql("SELECT id FROM dv_dt WHERE bo=0 LIMIT 1")[0][0]

    def goi(fn, *b):
        db = core.mo_db(t.db_path)
        try:
            with db:
                return fn(db, *b)
        except core.Loi as e:
            return {'loi': e.msg, 'ma': e.ma if hasattr(e, 'ma') else 0}
        finally:
            db.close()
    bat = lambda b=True, **k: goi(CB.dat_tien, {'nguoi': Q, 'bat': b, **k}, {})  # noqa: E731
    xem = lambda: {r['khoa']: r.get('dau_ban') for r in goi(C.quyen_moi, {}, {'nguoi': str(Q), 'dt': str(KH)}).get('tien_doi', ())}  # noqa: E731
    doi = lambda: set(xem())  # noqa: E731
    dang = lambda: goi(C.thay_tien)  # noqa: E731
    cua = {f'hd{hd}', f'dk{tt}'}
    ok('chưa đổi số thì không nêu mục nào của hợp đồng này', not doi() & cua, doi())
    _sua(t.ql, 'hd', hd, ghi_chu='Ghi chú trong nhà')
    ok('chỉ đổi ghi chú thì không nêu', not doi() & cua, doi())
    _sua(t.ql, 'hd', hd, tien=9_000_000)
    _sua(t.ql, 'dk', tt, nd='Trả trước một nửa')
    ok('đổi giá trị, điều khoản thanh toán thì vẫn chia và màn nêu đúng hai mục', cua <= doi() and t.ql.get('dv/hd/mot', id=hd)[1]['chia'] == 1, doi())
    r = bat()
    ok('bật mà chưa xác nhận thì không bật, nói rõ mục nào', not dang() and 'Hợp đồng số' in r.get('loi', ''), r)
    bat(False)
    r = bat(xac_nhan={k: v for k, v in xem().items() if k != f'dk{tt}'})
    ok('xác nhận thiếu một mục thì không bật', not dang() and 'loi' in r, r)
    bat(False)
    for sai in ('tat-ca', sorted(doi()), dict.fromkeys(doi()), dict.fromkeys(doi(), True), {k: str(v) for k, v in xem().items()}):
        r = bat(xac_nhan=sai)
        ok(f'xác nhận sai khuôn, không có dấu bản thì không bật: {str(sai)[:40]}', not dang() and 'loi' in r, r)
        bat(False)
    cu = xem()
    _sua(t.ql, 'hd', hd, tien=123_456_789)
    r = bat(xac_nhan=cu)
    ok('mục đổi tiếp sau lúc mở hộp thì không bật, nói rõ mục nào', not dang() and 'Hợp đồng số' in r.get('loi', '') and cu.keys() == xem().keys() and cu != xem(), r)
    bat(False)
    r = bat(xac_nhan=xem())
    ok('xác nhận đủ thì bật được, lịch sử từng mục có ghi', r == {'tien': True} and dang() and 'Đã xem lại số' in str(t.ql.get('dv/hd/mot', id=hd)[1]['lich_su']), r)
    bat(False)
    ok('tắt rồi bật lại mà không đổi số thì không hỏi lại', not doi() and bat() == {'tien': True}, doi())
    bat(False)
    _sua(t.ql, 'hd', hd, link='https://example.com/moi')
    ok('đổi link sau đó thì lại phải xác nhận', doi() == {f'hd{hd}'}, doi())
    for c in (False, True):
        _chia(t.ql, 'hd', hd, c)
    ok('chia lại thì coi như đã xem', not doi(), doi())
    t.sql("INSERT INTO dv_nk(loai,doi_id,viec,luc) VALUES('hd',?,'Sửa','2027-01-01')", hd)
    ok('lần sửa của bản cũ không ghi rõ sửa gì thì vẫn bắt xem lại', doi() == {f'hd{hd}'}, doi())


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
