"""Kế hoạch dự án Dịch vụ: kiểu Thẻ, Cây việc, Theo người và kỳ một ngày. Số đếm đủ, đúng phạm vi người xem, đúng bộ lọc, có giới hạn dòng."""
import datetime as dt
import sqlite3

from kiem.dich_vu import ng, sua_khai


def kiem(t):
    ok, ql, a, b, la, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2
    from crm import dv_ht as H, dv_kieu as K

    def moi(ten, m=ql, **k):
        st, r = m.post('dv/hm', ten=ten, khach_duyet=False, **k)
        ok(f'thêm được {ten}', st == 200 and r.get('id'), (st, r))
        return (r or {}).get('id')

    def ko(ten, kq, ma=(400,)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    lay = lambda p, m=ql, **k: m.get('dv/' + p, **k)[1]  # noqa: E731
    nay = ng(0)
    tu, den = H.khoang(H.ma_ky('tuan', nay))
    cu = (dt.date.fromisoformat(tu) - dt.timedelta(3)).isoformat()
    for h in lay('hm', moi_trang=100)['ds']:  # bỏ hạng mục khai sẵn để đếm cho gọn
        ql.post('dv/hm/bo', id=h['id'])
    goc = moi('Gốc', nhom='Website', lam_id=A, han=den, uu=2)
    c1 = moi('Con một', nhom='Video', lam_id=B, han=nay, cha_id=goc, cung=[A])
    c2 = moi('Con hai', lam_id=A, han=cu, cha_id=goc)
    chau = moi('Cháu', lam_id=A, han=ng(60), cha_id=c1)
    le = moi('Lẻ', nhom='Video', han=nay)
    trong = moi('Không hạn')
    ngoai = moi('Đội ngoài làm', lam_ngoai='Đội khách', han=den)

    # ---------- Thẻ ----------
    d = lay('the')
    the = {h['id']: h for h in d['ds']}
    ok('thẻ: đủ hạng mục, việc gấp đứng đầu', d['tong'] == 7 == len(the) and d['ds'][0]['id'] == goc, d)
    ok('thẻ: đếm việc con trực tiếp', (the[goc]['con'], the[goc]['con_xong'], the[c1]['con'], the[le]['con']) == (2, 0, 1, 0))
    ok('thẻ: có nút theo quyền', 'giao' in the[le]['nut'] and 'gui' in the[goc]['nut'])
    ok('thẻ: phân trang, trang quá xa thì về trang cuối', (lambda x: x['trang'] == 3 and len(x['ds']) == 1)(lay('the', trang=99, moi_trang=3)))
    ok('thẻ: lọc thời gian dùng chung', {h['id'] for h in lay('the', tg=nay)['ds']} >= {c1, le} and lay('the', tg='2020')['tong'] == 0)
    ko('thẻ: số dòng quá lớn', ql.get('dv/the', moi_trang=101))
    ok('thẻ: nhân viên chỉ thấy, chỉ đếm phần mình', (lambda x: {h['id'] for h in x['ds']} == {c1} and x['ds'][0]['con'] == 0)(lay('the', b)))

    # ---------- Cây ----------
    d = lay('cay')
    ds = {h['id']: h for h in d['ds']}
    ok('cây: đủ tầng, cha đứng ngay trên con', [(h['id'], h['bac']) for h in d['ds'] if h['ng'] == 'Website'] == [(goc, 1), (c2, 2), (c1, 2), (chau, 3)], [(h['ten'], h['bac'], h['ng']) for h in d['ds']])
    nh = {n['id']: n for n in d['nhanh']}
    ok('cây: số của nhánh gồm cả việc con khác danh mục', (nh['Website']['tong'], nh['Website']['tre'], nh['Video']['tong'], nh['']['tong']) == (4, 1, 1, 2) and d['nhanh'][-1]['id'] == '', d['nhanh'])
    ok('cây: tổng các nhánh bằng tổng chung, mỗi việc đếm việc nằm dưới', sum(n['tong'] for n in d['nhanh']) == d['tong'] == 7 and (ds[goc]['con'], ds[c1]['con'], ds[chau]['con']) == (3, 1, 0))
    d = lay('cay', q='Cháu')
    ok('cây: việc phía trên không khớp vẫn hiện làm nền, không đếm', d['tong'] == 1 and [(h['id'], h['nen']) for h in d['ds']] == [(goc, True), (c1, True), (chau, False)] and d['ds'][0]['con'] == 1, d)
    ok('cây: chia theo giai đoạn', [(n['id'], n['tong']) for n in lay('cay', theo='gd')['nhanh']] == [(0, 7)])
    ko('cây: cách chia lạ', ql.get('dv/cay', theo='id'))
    ok('cây: nhân viên không thấy tên việc phía trên ngoài phạm vi', [(h['id'], h['bac']) for h in lay('cay', b)['ds']] == [(c1, 1)])
    # máy chủ chạy ở tiến trình khác nên gọi thẳng hàm trên cùng tệp dữ liệu để hạ được giới hạn
    db, cot, k = sqlite3.connect(t.db_path), f'SELECT h.*,g.ten gd {K.TU}', ('h.bo=0', [])
    db.row_factory, cat, K.CAY = sqlite3.Row, K.CAY, 3
    d = K.cay(db, cot, *k, *k, 'nhom')
    K.CAY = cat
    ok('cây: quá giới hạn thì nói còn thiếu bao nhiêu', len(d['ds']) == 3 and d['thieu'] == 4 and sum(n['tong'] for n in d['nhanh']) == 7, d['thieu'])

    # ---------- Theo người ----------
    d = lay('theo-nguoi')
    hang = {r['id']: r for r in d['nguoi']}
    o = lambda r, k: hang[r]['o'].get(k, {}).get('ids', [])  # noqa: E731
    ok('người: Chưa giao ở đầu, đội ngoài ở cuối', d['nguoi'][0]['id'] == '0' and d['nguoi'][-1]['id'] == 'n' and o('n', den) == [ngoai], list(hang))
    ok('người: đúng ô ngày, ô trễ, ô chưa có hạn', le in o('0', nay) and o('0', 'khong') == [trong] and o(f'u{A}', 'tre') == [c2] and goc in o(f'u{A}', den), hang)
    ok('người: việc làm chung hiện ở cả hai hàng', c1 in o(f'u{A}', nay) and c1 in o(f'u{B}', nay))
    ok('người: số việc trong tuần, số trễ', (hang[f'u{A}']['mo'], hang[f'u{A}']['tre'], hang[f'u{B}']['mo']) == (2, 1, 1), hang)
    ok('người: tuần trước, tuần sau quay lại đúng', lay('theo-nguoi', ky=d['truoc'])['sau'] == d['ky'] == d['nay'] == lay('theo-nguoi', ky=d['sau'])['truoc'] and d['cot'][0] == tu and d['cot'][6] == den)
    s = {r['id']: r for r in lay('theo-nguoi', ky=d['sau'])['nguoi']}
    ok('người: sang tuần khác vẫn thấy việc trễ, chưa có hạn', c2 in s[f'u{A}']['o']['tre']['ids'] and s['0']['o']['khong']['ids'] == [trong])
    ok('người: lọc một người thì chỉ còn hàng của họ', [r['id'] for r in lay('theo-nguoi', lam=A)['nguoi']] == [f'u{A}'] == [r['id'] for r in lay('theo-nguoi', a, lam='toi')['nguoi']])
    ok('người: nhân viên chỉ thấy việc của mình', {h['id'] for h in lay('theo-nguoi', b)['ds']} == {c1} and '0' not in {r['id'] for r in lay('theo-nguoi', b)['nguoi']})
    for ky in ('2026-12', '2026', nay, '9999-W52', 'x'):
        ko(f'người: kỳ {ky} không phải một tuần', ql.get('dv/theo-nguoi', ky=ky))
    cat, K.NGUOI = K.NGUOI, 2
    d = K.nguoi(db, cot, *k, '')
    K.NGUOI = cat
    db.close()
    ok('người: quá giới hạn thì số vẫn đủ', len(d['ds']) == 2 and d['thieu'] == d['tong'] - 2 and next(r for r in d['nguoi'] if r['id'] == f'u{A}')['mo'] == 2, d['thieu'])
    for i in range(9):
        moi(f'Dồn {i}', lam_id=B, han=nay)
    ok('người: quá 8 việc trong tuần thì báo dồn việc', [r['id'] for r in lay('theo-nguoi')['nguoi'] if r['nhieu']] == [f'u{B}'])

    # ---------- Kỳ một ngày ----------
    d = lay('ke-ky', loai='ngay', ky=nay)
    ok('ngày: chỉ việc tới hạn ngày đó, số khớp ô ngày của tuần', d['so']['tong'] == 11 == next(c['tong'] for c in lay('ke-ky', loai='tuan')['con'] if c['ma'] == nay) and (d['truoc'], d['sau'], d['nay']) == (ng(-1), ng(1), nay), d['so'])
    ok('ngày: tên có thứ và năm, không đối chiếu điều khoản', lay('ke-ky', loai='ngay', ky='2026-12-30')['ten'] == 'Thứ 4, 30/12/2026' and d['hd'] is None)
    ok('ngày: việc phía trên hạn ngày khác chỉ làm nền', [h['id'] for h in d['ds'] if h.get('nen')] == ([goc] if den != nay else []))
    for ky in ('2026-02-30', '2026-12', '1999-01-01'):
        ko(f'ngày: mã {ky} sai', ql.get('dv/ke-ky', loai='ngay', ky=ky))

    # ---------- Dữ liệu lỡ thành vòng ----------
    t.sql('UPDATE dv_hm SET cha_id=? WHERE id=?', chau, goc)
    st, d = ql.get('dv/cay')
    ok('cây: việc cha con vòng nhau vẫn hiện đủ, không treo', st == 200 and {goc, c1, c2, chau} <= {h['id'] for h in d['ds']} and len(d['ds']) == d['tong'], st)
    for p in ('the', 'cay', 'theo-nguoi'):
        ko(f'chưa đăng nhập thì chặn {p}', la.get('dv/' + p), (401,))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
