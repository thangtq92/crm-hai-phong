"""Roadmap của Kế hoạch dự án Dịch vụ: xếp quý theo hạn, phần trăm cộng dồn, chia hàng, đích từng quý, đúng phạm vi người xem, có giới hạn dòng."""
import datetime as dt
import sqlite3

from kiem.dich_vu import ng, sua_khai


def kiem(t):
    ok, ql, a, b, la, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2
    from crm import dv_ht as H, dv_roadmap as R

    def moi(ten, **k):
        st, r = ql.post('dv/hm', ten=ten, khach_duyet=False, **k)
        ok(f'thêm được {ten}', st == 200 and r.get('id'), (st, r))
        return (r or {}).get('id')

    def ko(ten, kq, ma=(400,)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    lay = lambda m=ql, **k: m.get('dv/roadmap', **k)[1]  # noqa: E731
    for h in ql.get('dv/hm', moi_trang=100)[1]['ds']:  # bỏ hạng mục khai sẵn để đếm cho gọn
        ql.post('dv/hm/bo', id=h['id'])
    ok('chưa có việc: đủ năm quý, không chia cho không', (lambda d: len(d['chang']) == 5 and d['tong'] == d['bat'] == 0 and d['ds'] == [])(lay()))

    quy = R.cac_quy(ng(0))
    ok('năm quý liền nhau, qua năm mới vẫn đúng', R.cac_quy('2026-12-30') == ['2026-Q4', '2027-Q1', '2027-Q2', '2027-Q3', '2027-Q4'] and R.cac_quy('2026-01-01')[0] == '2026-Q1', quy)
    dau, cuoi = lambda q: H.khoang(q)[0], lambda q: H.khoang(q)[1]  # noqa: E731
    qua = moi('Quá hạn từ quý trước', nhom='Website', lam_id=A, han=(dt.date.fromisoformat(dau(quy[0])) - dt.timedelta(1)).isoformat())
    nay = moi('Hôm nay', nhom='Website', lam_id=B, han=ng(0))
    q1 = moi('Đầu quý sau', nhom='Video', lam_id=A, han=dau(quy[1]))
    q4 = moi('Cuối quý thứ năm', nhom='Video', han=cuoi(quy[4]), uu=2)
    xa = moi('Xa hơn', han=(dt.date.fromisoformat(cuoi(quy[4])) + dt.timedelta(1)).isoformat())
    trong = moi('Chưa có hạn', lam_ngoai='Đội khách')
    xong = moi('Đã xong', nhom='Video', lam_id=A, han=ng(0))
    t.sql('UPDATE dv_hm SET tt=3 WHERE id=?', xong)

    d = lay()
    theo = {c['q']: {h['id'] for h in d['ds'] if h['q'] == c['q']} for c in d['chang']}
    ok('đúng quý ở cả ngày đầu, ngày cuối quý; quá hạn nằm ở quý này', theo == {quy[0]: {qua, nay}, quy[1]: {q1}, quy[2]: set(), quy[3]: set(), quy[4]: {q4}, 'sau': {xa}, 'khong': {trong}}, theo)
    ok('tổng, đã xong, phần trăm cộng dồn', (d['tong'], d['xong'], d['bat']) == (7, 1, 14) and [c['toi'] for c in d['chang']] == [43, 57, 57, 57, 71, 86, 100], [c['toi'] for c in d['chang']])
    from crm import dich_vu as dv
    ok('phần trăm ở Roadmap bằng Tổng quan, nửa thì lên như trên màn', d['bat'] == dv.phan_tram(ql.get('dv/tong')[1]['xong'], 7) and [dv.phan_tram(*v) for v in ((2, 3), (1, 8), (1, 3), (0, 0))] == [67, 13, 33, 0])
    c = {c['q']: c for c in d['chang']}
    ok('số của từng quý khớp số dòng', all(c[q]['tong'] == len(v) for q, v in theo.items()) and sum(x['tong'] for x in d['chang']) == d['tong'] - d['xong'])
    ok('gấp: quá hạn, sắp tới hạn, ưu tiên Gấp', {qua, nay, q4} <= {h['id'] for h in d['ds'] if h['gap']} and not {xa, trong} & {h['id'] for h in d['ds'] if h['gap']})
    ok('đã giao: gồm đội ngoài, không gồm việc chưa ai nhận', d['giao'] == 4 and c[quy[4]]['giao'] == 0 and c['khong']['giao'] == 1, d['giao'])
    ok('việc xong không gửi dòng, vẫn tính vào nhóm', xong not in {h['id'] for h in d['ds']} and next(h for h in d['hang'] if h['id'] == 'Video')['xong'] == 1)
    for k in R.THEO:
        d = lay(theo=k)
        ma = {h['id'] for h in d['hang']}
        ok(f'chia theo {k}: cộng các hàng bằng tổng, việc nào cũng có hàng', sum(h['tong'] for h in d['hang']) == 7 and {h['hg'] for h in d['ds']} <= ma, d['hang'])
    ok('theo người: có hàng chưa giao, đội ngoài, từng người', ma == {'0', 'n', f'u{A}', f'u{B}'}, ma)
    ok('bộ lọc dùng chung', {h['id'] for h in lay(nhom='Website')['ds']} == {qua, nay} and lay(nhom='Website')['tong'] == 2)
    ok('nhân viên chỉ thấy, chỉ đếm phần mình', (lambda x: x['tong'] == 1 and [h['id'] for h in x['ds']] == [nay])(lay(b)))
    ko('cách chia lạ', ql.get('dv/roadmap', theo='id'))
    ko('chưa đăng nhập thì chặn', la.get('dv/roadmap'), (401,))

    db = sqlite3.connect(t.db_path)
    db.row_factory, cat, R.DONG = sqlite3.Row, R.DONG, 2
    d = R.xem(db, f'SELECT h.*,g.ten gd {R.K.TU}', 'h.bo=0', [], 'nhom')
    R.DONG = cat
    db.close()
    ok('quá giới hạn dòng thì số vẫn đủ, nói còn thiếu', len(d['ds']) == 2 and d['thieu'] == 4 and sum(c['tong'] for c in d['chang']) == 6, d['thieu'])

    # Đổi quý bằng cách đổi hạn, đúng lệnh màn gửi khi kéo thẻ
    ok('đổi hạn thì sang quý mới', ql.post('dv/hm/loat', ids=[q1], dat={'han': cuoi(quy[2])}, lui=0)[0] == 200 and next(h for h in lay()['ds'] if h['id'] == q1)['q'] == quy[2])

    # Đích từng quý
    dich = lambda m=ql, **k: m.post('dv/roadmap/dich', **k)  # noqa: E731
    xem = lambda q, m=ql: next(c for c in lay(m)['chang'] if c['q'] == q)['dich']  # noqa: E731
    ok('đặt đích, gửi lại hai lần chỉ có một', [dich(quy=quy[1], ten='Đủ tài liệu', dich='Có catalogue')[0] for _ in 'ab'] == [200, 200] and xem(quy[1]) == {'ten': 'Đủ tài liệu', 'dich': 'Có catalogue'} and xem(quy[0]) is None)
    ok('nhân viên thấy đích chung', xem(quy[1], b) == {'ten': 'Đủ tài liệu', 'dich': 'Có catalogue'})
    ko('nhân viên không đặt được đích', dich(a, quy=quy[1], ten='Khác'), (403,))
    for q in ('2020-Q1', 'sau', 'khong', '', None, 5, ['2026-Q4']):
        ko(f'quý {q} không đặt được đích', dich(quy=q, ten='x'))
    ko('có mô tả thì phải có tên', dich(quy=quy[1], dich='Chỉ mô tả'))
    ok('để trống thì bỏ đích', dich(quy=quy[1], ten='', dich='')[0] == 200 and xem(quy[1]) is None)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
