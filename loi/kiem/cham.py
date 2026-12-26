"""Màn Chấm điểm: chia trang, tổng hợp theo người và tháng, nhắc kèm lại, ai xem được gì, ai chấm được. (Số chăm lại: nhóm cham_lai trong kiem_tra.py)"""
import datetime as dt

NAY = dt.date.today()
TOI_DA = [5, 15, 10, 10, 10, 10, 15, 10, 10, 5]


def _ngay(n):
    return (NAY + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    May = type(ql)

    def nguoi(un, role):
        d = ql.post('nhan_vien/luu', name=un, username=un, role=role, password=t.mk)[1]
        m = May(t.port)
        ok(f'đăng nhập {un}', m.post('login', username=un, password=t.mk)[0] == 200, d)
        return m

    def cham(u, ngay, tru=0, vp='Không', **k):
        """Phiếu đủ điểm, trừ `tru` điểm ở tiêu chí 2 (tối đa 15)."""
        st, d = ql.post('diem/luu', user_id=u, call_date=ngay, points={str(i): m - (tru if i == 1 else 0) for i, m in enumerate(TOI_DA)}, violation=vp, **k)
        ok('lưu phiếu', st == 200 and d['total'] == 100 - tru, d)
        return d['id']

    a, b = t.id1, t.id2
    p = [cham(a, '2026-03-05', 10), cham(a, '2026-03-20', 4), cham(a, '2026-04-10', 0), cham(b, '2026-04-11', 6, 'Có')]
    do = ql.post('diem/luu', user_id=a, call_date='2026-04-12', points={'0': 5}, violation='Không')[1]['id']
    d = ql.get('diem', trang=1, moi_trang=2)[1]
    ok('chia trang, mới nhất trước', d['tong'] == 5 and [s['id'] for s in d['ds']] == [do, p[3]] and [s['id'] for s in ql.get('diem', trang=3, moi_trang=2)[1]['ds']] == [p[0]], d['ds'])
    ok('trang quá cuối thì về trang cuối', ql.get('diem', trang=99, moi_trang=2)[1]['trang'] == 3)
    # 90, 96, 100, 94 -> 95; tiêu chí 2: (5+11+15+9)/60 = 66,7%
    c = d['chung']
    ok('điểm chung cả đội', (c['so'], c['do_dang'], c['vi_pham'], c['diem_tb'], c['tc'][1], c['tc'][0]) == (4, 1, 1, 95.0, 66.7, 100.0), c)
    d = ql.get('diem', trang=1, user_id=a)[1]
    ok('lọc một người: chung, theo tháng theo người đó, bảng so vẫn đủ đội', d['tong'] == 4 and d['chung']['diem_tb'] == 95.3 and {x['user_id'] for x in d['tb']} == {a, b}
       and d['theo_thang'] == [dict(thang='2026-03', so=2, diem_tb=93.0), dict(thang='2026-04', so=1, diem_tb=100.0)], (d['chung'], d['theo_thang']))
    d = ql.get('diem', trang=1, user_id=a, tu='2026-03-01', den='2026-03-31')[1]
    ok('lọc tháng: danh sách theo tháng, đường điểm vẫn đủ các tháng', d['tong'] == 2 and d['chung']['diem_tb'] == 93.0 and len(d['theo_thang']) == 2 and d['thang'] == ['2026-04', '2026-03'], d)
    d = ql.get('diem', trang=1, tu='2020-01-01', den='2020-01-31')[1]
    ok('tháng không có phiếu', d['tong'] == 0 and d['ds'] == [] and d['chung']['diem_tb'] is None, d)

    # nhắc kèm lại: tới hạn mới nhắc, chấm phiếu mới từ ngày hẹn thì hết
    k = cham(a, _ngay(0), 3, ngay_kem=_ngay(0))
    cham(b, _ngay(0), 3, ngay_kem=_ngay(2))
    ok('chỉ nhắc người đã tới ngày kèm', [s['id'] for s in ql.get('diem', trang=1)[1]['kem']] == [k])
    ok('nhắc cả khi đang xem tháng khác, không nhắc sang người khác', [s['id'] for s in ql.get('diem', trang=1, tu='2026-03-01', den='2026-03-31')[1]['kem']] == [k]
       and ql.get('diem', trang=1, user_id=b)[1]['kem'] == [])

    # quyền: người bị chấm chỉ thấy phiếu xong của mình; chỉ phiếu đã hiện ra mới tính là đã xem
    st, d = s1.get('diem', trang=1, moi_trang=1, user_id=b)
    ok('người bị chấm chỉ thấy của mình, không thấy phiếu chấm dở', st == 200 and d['tong'] == 4 and {s['user_id'] for s in d['ds'] + d['kem'] + d['tb']} == {a} and d['chung']['do_dang'] == 0, d)
    ok('mới xem trang 1 thì phiếu trang sau còn mới', s1.get('viec/dem')[1]['diem_moi'] == 3)
    s1.get('diem', trang=1)
    ok('xem hết thì hết mới', s1.get('viec/dem')[1]['diem_moi'] == 0 and s2.get('viec/dem')[1]['diem_moi'] == 2)
    gd, tn = nguoi('giamdoc', 'giam_doc'), nguoi('truongnhom', 'truong_nhom')
    ok('giám đốc xem cả đội nhưng không chấm, không xóa', gd.get('diem', trang=1)[1]['tong'] == 7 and gd.post('diem/luu', id=k)[0] == 403 and gd.post('diem/xoa', id=k)[0] == 403)
    ok('sale không chấm được', s1.post('diem/luu', id=k, strength='x')[0] == 403)
    ok('trưởng nhóm chấm và xóa được', tn.post('diem/luu', id=k, strength='Nói rõ')[0] == 200 and tn.post('diem/xoa', id=k)[0] == 200 and ql.get('diem', trang=1)[1]['kem'] == [])

    # chăm lại: giám đốc, trưởng nhóm xem được, sale thì không
    ok('quyền xem chăm lại', [m.get('cham_lai')[0] for m in (ql, gd, tn, s1)] == [200, 200, 200, 403])
