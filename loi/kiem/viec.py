"""Màn Việc hôm nay: thứ tự nên làm trước, số đếm, phân trang, quyền; danh sách phiếu xin giảm giá."""
import datetime as dt
import os

from .toan_canh import goi


def _ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def _man(ten):
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', ten + '.js'), encoding='utf-8') as f:
        return f.read()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    # Đặt thẳng lịch để tính tay được: mỗi khách đúng một việc
    def viec(kind, due, gio='', m=None):
        c = t.khach(m)
        t.sql('DELETE FROM tasks WHERE customer_id=? AND id<>(SELECT MIN(id) FROM tasks WHERE customer_id=?)', c, c)
        t.sql('UPDATE tasks SET kind=?,due=?,gio=? WHERE customer_id=?', kind, due, gio, c)
        return c
    k_nay, k_qua2, k_qua5 = viec('goi', _ng(0)), viec('khac', _ng(-2)), viec('goi', _ng(-5))
    k_hen, k_toi, k_xa = viec('goi', _ng(0), '00:00'), viec('khac', _ng(2)), viec('goi', _ng(4))
    k_khac_nguoi = viec('goi', _ng(-1), m=s2)

    def man(m, muc='can_lam', **q):
        return m.get('viec', muc=muc, **q)[1]
    d = man(s1)
    ok('thứ tự: tới giờ hẹn, quá hạn lâu trước, rồi hôm nay', [v['customer_id'] for v in d['ds']] == [k_hen, k_qua5, k_qua2, k_nay], d['ds'])
    ok('đếm theo ngày và loại', d['so'] == {'qua_han': {'goi': 1, 'khac': 1}, 'hom_nay': {'goi': 2}, 'sap_toi': {'khac': 1}, 'xong': {}}, d['so'])
    ok('đếm theo nhóm', d['uu'] == {'den_gio': 1, 'qua_han': 2, 'hom_nay': 1} and d['tong'] == 4, d['uu'])
    ok('chỉ 3 ngày tới', [v['customer_id'] for v in man(s1, 'sap_toi')['ds']] == [k_toi])
    ok('chỉ quá hạn', [v['customer_id'] for v in man(s1, 'qua_han')['ds']] == [k_qua5, k_qua2])

    # Phân trang: ghép các trang lại đủ, không lặp; số đếm không đổi
    ds = [man(s1, trang=i, moi_trang=3) for i in (1, 2)]
    ok('hai trang ghép lại đủ', [v['id'] for p in ds for v in p['ds']] == [v['id'] for v in d['ds']] and [len(p['ds']) for p in ds] == [3, 1])
    ok('sang trang số đếm vẫn đủ', all(p['so'] == d['so'] and p['uu'] == d['uu'] and p['tong'] == 4 for p in ds))
    ok('trang quá cuối thì lùi về trang cuối', man(s1, trang=9, moi_trang=3)['trang'] == 2)
    k = man(s1, kind='goi')
    ok('lọc loại: danh sách theo loại, đếm theo loại vẫn toàn bộ', k['tong'] == len(k['ds']) == 3 and k['so'] == d['so'] and k['uu'] == {'den_gio': 1, 'qua_han': 1, 'hom_nay': 1})
    ok('mục, loại lạ báo lỗi', s1.get('viec', muc='x')[0] == 400 and s1.get('viec', muc='can_lam', kind='x')[0] == 400)
    from crm import du_an, nhom_khach
    ok('nhóm khách: dự án không khai thì dữ liệu như cũ, mã lạ báo lỗi', ('nhom_kh' in d) == bool(du_an.luat() and nhom_khach.NHOM) == ('nhom_kh' in d['ds'][0]) and s1.get('viec', muc='can_lam', nhom='x')[0] == 400, list(d))
    ok('phân trang kiểu thường', (lambda r: r['tong'] == 6 and len(r['ds']) == 2)(s1.get('viec', trang=3, moi_trang=2)[1]))

    # Sự cố lên trước quá hạn, nặng trước nhẹ
    for c, muc in ((k_xa, 'Nhẹ'), (k_toi, 'Nặng')):
        s1.post('su_co/tao', customer_id=c, product='Xịt', occurred=_ng(0), severity=muc, description='ngứa')
    d = man(ql)
    ok('sự cố nặng trước nhẹ, trước quá hạn', [v['uu'] for v in d['ds']][:4] == ['den_gio', 'su_co', 'su_co', 'qua_han'] and [v['muc'] for v in d['ds'][1:3]] == ['Nặng', 'Nhẹ'],
       [(v['uu'], v['muc']) for v in d['ds']])

    # Làm xong thì sang mục đã xong
    t.ghi(k_nay, 'Đã nói chuyện', task_id=t.viec(k_nay)[0]['id'])
    d = man(s1, 'xong')
    ok('việc vừa xong nằm ở mục đã xong', d['so']['xong'] == {'goi': 1} and [v['customer_id'] for v in d['ds']] == [k_nay], d)

    # Phạm vi và quyền
    ok('sale không thấy việc người khác, kể cả tự gửi owner', k_khac_nguoi not in [v['customer_id'] for v in man(s1, owner=t.id2)['ds']]
       and [v['customer_id'] for v in man(s2)['ds']] == [k_khac_nguoi])
    d = man(ql)
    ok('quản lý thấy ai đang dồn việc', {v['id']: v['n'] for v in d['qua_nv']} == {t.id1: 2, t.id2: 1}, d['qua_nv'])
    ok('sale không nhận số cả đội', man(s1)['qua_nv'] == [] and man(s1)['chua_giao'] == 0 and man(s1)['sao_luu_loi'] == '')
    t.sql('UPDATE customers SET owner_id=NULL WHERE id=?', k_xa)
    ok('đếm khách chưa giao', man(ql)['chua_giao'] == 1)
    ok('số trên thanh bên khớp màn', all((lambda e, m: e['can_lam'] == m['tong'] and e['qua_han'] == sum(m['so']['qua_han'].values()))(x.get('viec/dem')[1], man(x)) for x in (s1, s2, ql)))

    # Phiếu xin giảm
    s1.post('giam/xin', customer_id=k_qua2, discount=50000, ly_do='mua nhiều')
    st, d = ql.get('giam')
    ok('quản lý thấy phiếu đang chờ', st == 200 and [(g['customer_id'], g['discount'], g['ly_do'], g['user_name'], g['so_don']) for g in d['ds']] == [(k_qua2, 50000, 'mua nhiều', 'sale1', 0)], d)
    ok('sale không xem được danh sách phiếu', s1.get('giam')[0] == 403 and s1.get('giam', customer_id=k_qua2)[1]['phieu']['status'] == 'cho' and s2.get('giam', customer_id=k_qua2)[0] == 404)
    ql.post('giam/duyet', id=d['ds'][0]['id'], ok=True)
    ok('duyệt xong hết phiếu chờ', ql.get('giam')[1]['ds'] == [] and ql.get('viec/dem')[1]['xin_giam'] == 0 and 'xin_giam' not in s1.get('viec/dem')[1])

    # Thẻ trên Dashboard và danh sách mở ra khi bấm. Dashboard gọi trước: lúc đó mốc follow còn dồn, chưa ai mở màn việc
    f = t.khach()
    t.ghi(f, 'Đã nói chuyện', status='Đang Follow')
    t.sql('UPDATE tasks SET due=date(due,?) WHERE customer_id=?', '-8 day', f)
    truoc, con = s1.get('viec/dem')[1], t.sql("SELECT COUNT(*) FROM tasks WHERE customer_id=? AND status='cho'", f)[0][0]
    ok('đếm trên menu chỉ đọc, chưa gộp mốc nào', con > 1 and not t.sql("SELECT 1 FROM tasks WHERE customer_id=? AND result='Gộp vào mốc sau'", f), con)
    bc, kh = s1.get('bao_cao', tu=_ng(0), den=_ng(0))[1], s1.get('khach', loc='qua_han', moi_trang=200)[1]
    ok('nhiều mốc dồn lại: Báo cáo Tổng quan đếm việc quá hạn như menu, chưa cần mở màn nào', bc['tong']['viec_qua_han'] == truoc['qua_han'], (bc['tong'], truoc))
    can = s1.get('dashboard', tu=_ng(0), den=_ng(0))[1]['can']
    ok('nhiều mốc dồn lại: khách quá hạn trước và sau khi gộp mốc là một danh sách', {k['id'] for k in kh['ds']} == {k['id'] for k in s1.get('khach', loc='qua_han', moi_trang=200)[1]['ds']}, kh['tong'])
    ns = {d['id']: d['qua_han'] for d in ql.get('bao_cao/nhan_su', tu=_ng(0), den=_ng(0))[1]['ds']}.get(t.id1)
    tc, vp = goi(t, ['/noi-bo/toan-canh', dict(tu=_ng(0), den=_ng(0), ttu=_ng(-1), tden=_ng(-1))], ['/noi-bo/van-phong', dict(ngay=_ng(0))])
    ca_doi = ql.get('viec/dem')[1]
    m = man(s1)
    ok('nhiều mốc dồn lại: số trên menu trước khi mở màn bằng danh sách mở ra', (truoc['can_lam'], truoc['qua_han']) == (m['tong'], sum(m['so']['qua_han'].values())), (truoc, m['so']))
    ok('nhiều mốc dồn lại: Báo cáo Nhân sự, Tổng quan 360 cùng số quá hạn với menu', ns == truoc['qua_han'] and sum(d['qua_han'] for d in tc['nguoi'] if d['id']) == ca_doi['qua_han'], (ns, truoc, ca_doi, [d['qua_han'] for d in tc['nguoi']]))
    ok('dashboard: việc quá hạn bằng danh sách mở ra, kể cả khi nhiều mốc dồn lại', can['qua_han'] == man(s1, 'qua_han')['tong'], can)
    ok('dashboard của sale: khách có sự cố bằng danh sách khách Khiếu nại', can['su_co'] == s1.get('khach', status='Khiếu nại')[1]['tong'] == 1 and man(s1, kind='su_co')['tong'] == 0, can)
    db, vi, li = _man('dashboard'), _man('viec'), _man('lich')
    ok('dashboard của sale: thẻ sự cố mở màn Khách hàng, phiếu xin giảm chỉ người duyệt mới bấm được', "rieng ? man('khach', '?loc=su_co')" in db and "App.co('don_giam') ? man('viec') : ''" in db)
    ok('số đầu nhóm chỉ bớt việc kế tiếp khi việc đó thuộc loại đang lọc', '(!kind || ke.kind === kind)' in vi and 'keDs = loc.nhom ? null : ke' in vi and 'danhSach(d, muc, caDoi, keDs, loc.kind, loc.nhom)' in vi)
    ok('lịch: đổi người rồi bấm ngày ngay thì không giữ số của người cũ', "'|' + loc().owner" in li and 'if (dangTai !== khoa()) luotLuoi++' in li)
