"""Ba luật chủ dự án duyệt: báo cáo tuần chỉ trích bản tháng đã duyệt, người viết không tự chốt hồ sơ, sửa hợp đồng đang chia thì về nội bộ. Dữ liệu ở đây là dựng để thử."""
import json

from kiem.dich_vu import ng, sua_khai


def kiem(t):
    for phan in (_bao_cao, _chot, _hop_dong):
        phan(t)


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
    chia = lambda i, loai='hd': ql.post('dv/hd/chia', loai=loai, id=i, chia=True)  # noqa: E731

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


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
