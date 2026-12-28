"""Phối hợp hai bên của dự án Dịch vụ: người phía khách, yêu cầu trong và ngoài phạm vi, việc gấp phải nhường chỗ, đang chờ ai, số ngày chậm theo bên, ma trận việc, điểm mù, dữ liệu mẫu, quyền."""
import os
import re

from kiem.dich_vu import ng, sua_khai


def kiem(t):
    ok, ql, a, b, la = t.ok, t.ql, t.s1, t.s2, t.la
    A, B = t.id1, t.id2
    from crm import core, dv_ht as H, dv_ma_tran as T, dv_phoi as P, dv_yc as Y, mau_dich_vu, mau_dv_ph
    from crm.core import Loi

    def moi(m, duong, **k):
        st, r = m.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    def trong(lam):
        """Gọi thẳng hàm lớp trong, như cổng đối tác gọi."""
        db = core.mo_db(t.db_path)
        try:
            kq = lam(db)
            db.commit()
            return kq
        except Loi as e:
            db.rollback()
            return e.code
        finally:
            db.close()
    yc = lambda i, m=ql: m.get('dv/yc/mot', id=i)[1]  # noqa: E731
    hm = lambda i: ql.get('dv/hm/mot', id=i)[1]  # noqa: E731
    vai = lambda u, r: t.sql('UPDATE users SET role=? WHERE id=?', r, u)  # noqa: E731

    # ---------- Người phía khách ----------
    k1 = dict(ten='Đầu mối thử', chuc='Trưởng phòng', vai='dau_moi', phan='Mọi việc')
    p1, p2 = (ql.post('dv/phoi/dt', **k1, ma_gui='dt-1')[1].get('id') for _ in range(2))
    ok('bấm thêm người phía khách hai lần chỉ ra một', p1 and p1 == p2 and len(ql.get('dv/phoi/nguoi')[1]['khach']) == 1, (p1, p2))
    p_lam, p_xem = moi(ql, 'dv/phoi/dt', ten='Đội khách', vai='lam'), moi(ql, 'dv/phoi/dt', ten='Người xem', vai='xem')
    ko('vai lạ bị chặn', ql.post('dv/phoi/dt', ten='X', vai='sep'), (400,))
    ko('nhân viên không thêm người phía khách', a.post('dv/phoi/dt', **k1), (403,))
    d = ql.get('dv/phoi/dt/mot', id=p1)[1]
    ko('sửa chồng người phía khách', ql.post('dv/phoi/dt', id=p1, **k1, updated='2020-01-01T00:00:00'), (409,))
    ok('có tên vai và nghĩa của vai', d['ten_vai'] == 'Đầu mối' and d['y_nghia'] and d['duyet_duoc'] and d['sua'], d)

    # ---------- Hợp đồng để thử phạm vi ----------
    luc = core.bay_gio()

    def hd(loai, tt=1, cha=None, den=''):
        t.sql('INSERT INTO dv_hd(loai,cha_id,so,ten,tu,den,tt,boi,created,updated) VALUES(?,?,?,?,?,?,?,1,?,?)', loai, cha, loai, 'HĐ ' + loai, ng(-30), den, tt, luc, luc)
        return t.sql('SELECT MAX(id) FROM dv_hd')[0][0]

    def dk(h, ten, nhom='pham_vi', ben='hp', **k):
        k = dict(hd_id=h, ten=ten, nhom=nhom, ben=ben, boi=1, created=luc, updated=luc) | k
        t.sql(f"INSERT INTO dv_dk({','.join(k)}) VALUES({','.join('?' * len(k))})", *k.values())
        return t.sql('SELECT MAX(id) FROM dv_dk')[0][0]
    h1 = hd('hd')
    pl, pl_nhap, pl_het = hd('pl', cha=h1), hd('pl', 0, h1), hd('pl', 1, h1, ng(-1))
    d_hd, d_pl, d_nhap, d_het, d_tt = dk(h1, 'Bài viết'), dk(pl, 'Quay phim'), dk(pl_nhap, 'Sự kiện'), dk(pl_het, 'Chụp ảnh'), dk(h1, 'Thanh toán', 'thanh_toan')
    c = ql.get('dv/yc/chon')[1]
    ok('chỉ chọn được điều khoản phạm vi còn hiệu lực', {x['id'] for x in c['dk']} == {d_hd, d_pl}, c['dk'])

    # ---------- Ghi yêu cầu ----------
    co_so = dict(ten='Viết bài mới', nd='Hai bài cho tháng tới', nhom='Bài viết', mong=ng(3), dt_id=p1, xl_id=A)
    y1 = moi(ql, 'dv/yc', **co_so, ma_gui='yc-1')
    ok('bấm ghi hai lần không sinh trùng', ql.post('dv/yc', **co_so, ma_gui='yc-1')[1]['id'] == y1 and ql.get('dv/yc')[1]['tong'] == 1)
    y = yc(y1)
    ok('hạn trả lời là một ngày làm việc, chưa tự nhận', y['tt'] == 0 and y['tra_han'] == H.lam_viec(ng(0), 1) and y['hen'] == '' and y['hm_id'] is None and set(y['nut']) >= {'nhan', 'hoi', 'tu_choi', 'sua', 'bo'}, y)
    for ten, k in (('thiếu tên', dict(ten=' ')), ('ngày mong đã qua', dict(mong=ng(-2))), ('link lạ', dict(link='javascript:alert(1)')), ('mức gấp lạ', dict(uu=9)), ('người gửi không có', dict(dt_id=9999)), ('người xử lý không có', dict(xl_id=9999))):
        ko('yêu cầu sai bị chặn: ' + ten, ql.post('dv/yc', **{**co_so, **k}), (400,))
    ko('sửa chồng yêu cầu', ql.post('dv/yc', **co_so, id=y1, updated='2020-01-01T00:00:00'), (409,))
    ok('người xử lý thấy, người khác không thấy', a.get('dv/yc')[1]['tong'] == 1 and b.get('dv/yc')[1]['tong'] == 0 and b.get('dv/yc/mot', id=y1)[0] == 404 and b.post('dv/yc/loi', id=y1, nd='x')[0] == 404 and b.post('dv/yc/buoc', id=y1, viec='hoi', nd='Hỏi thêm gì đó')[0] == 404)
    ok('nhân viên xử lý hỏi thêm được, không nhận, không từ chối được', yc(y1, a)['nut'] == ['hoi'] and a.post('dv/yc/buoc', id=y1, viec='nhan', pham_vi='trong', hen=ng(3))[0] == 403 and a.post('dv/yc/buoc', id=y1, viec='tu_choi', nd='Không làm được')[0] == 403, yc(y1, a)['nut'])
    y_b = moi(b, 'dv/yc', ten='Nhân viên ghi hộ', xl_id=A)
    ok('nhân viên ghi hộ được, không tự giao người khác xử lý', yc(y_b)['xl_id'] is None and b.get('dv/yc')[1]['tong'] == 1, yc(y_b))

    # ---------- Hỏi thêm, bổ sung ----------
    ko('hỏi thêm phải ghi rõ', a.post('dv/yc/buoc', id=y1, viec='hoi', nd=''), (400,))
    ok('hỏi thêm', a.post('dv/yc/buoc', id=y1, viec='hoi', nd='Viết cho kênh nào?')[1]['tt'] == 1)
    ko('bấm lại bước đã qua', ql.post('dv/yc/buoc', id=y1, viec='hoi', nd='Viết cho kênh nào?'), (409,))
    cho = ql.get('dv/phoi/cho')[1]
    ok('đang hỏi thêm thì tính là chờ khách', any(r['kieu'] == 'yc' and r['id'] == y1 and r['dt'] == p1 for r in cho['khach']['ds']) and not any(r['kieu'] == 'yc' and r['id'] == y1 for r in cho['hp']['ds']), cho)
    ok('bổ sung nối thêm, giữ lời cũ, quay về chờ mình trả lời', ql.post('dv/yc/buoc', id=y1, viec='bo_sung', nd='Cho website')[1]['tt'] == 0 and 'Hai bài cho tháng tới' in yc(y1)['nd'] and 'Cho website' in yc(y1)['nd'] and yc(y1)['tra_luc'] == '')

    # ---------- Nhận: trong phạm vi ----------
    nhan = lambda i, **k: ql.post('dv/yc/buoc', **{**dict(id=i, viec='nhan', pham_vi='trong', hen=ng(6)), **k})  # noqa: E731
    ko('nhận phải chọn trong hay ngoài', nhan(y1, pham_vi=''), (400,))
    ko('nhận phải có ngày hẹn', nhan(y1, hen=''), (400,))
    ko('ngày hẹn đã qua', nhan(y1, hen=ng(-1)), (400,))
    ko('điều khoản không thuộc phạm vi', nhan(y1, dk_id=d_tt), (400,))
    ko('điều khoản của phụ lục nháp', nhan(y1, dk_id=d_nhap), (400,))
    ko('hạn làm sau ngày hẹn', nhan(y1, dk_id=d_hd, hm={'han': ng(9)}), (400,))
    r = nhan(y1, dk_id=d_hd, hm={'lam_id': A, 'han': ng(5)}, ma_gui='nhan-1')
    ok('bấm nhận hai lần chỉ ra một hạng mục', r[0] == 200 and nhan(y1, dk_id=d_hd, hm={'lam_id': A, 'han': ng(5)}, ma_gui='nhan-1')[1] == r[1] and t.sql('SELECT COUNT(*) FROM dv_hm WHERE yc_id=?', y1)[0][0] == 1, r)
    h, y = hm(r[1]['hm_id']), yc(y1)
    ok('hạng mục mang theo người, hạn, điều khoản, yêu cầu', (h['lam_id'], h['han'], h['dk_id'], h['yc_id'], h['ten'], h['chia']) == (A, ng(5), d_hd, y1, 'Viết bài mới', 0), h)
    ok('ngày khách mong và ngày hẹn là hai ngày riêng, hẹn muộn hơn thì báo', y['mong'] == ng(3) and y['hen'] == ng(6) and y['cham_mong'] and y['dk']['ten'] == 'Bài viết', y)
    ko('chưa xong việc thì chưa khép được', ql.post('dv/yc/buoc', id=y1, viec='xong'), (409,))
    ko('đổi ngày hẹn phải có lý do', ql.post('dv/yc/buoc', id=y1, viec='doi_hen', hen=ng(8)), (400,))
    ok('đổi ngày hẹn ghi lại ngày cũ', ql.post('dv/yc/buoc', id=y1, viec='doi_hen', hen=ng(8), nd='Chờ thêm hình')[0] == 200 and yc(y1)['hen'] == ng(8) and any(core.ngay_vn(ng(6)) in s['viec'] for s in yc(y1)['lich_su']))
    t.sql("UPDATE dv_hm SET tt=3,xong_luc=? WHERE yc_id=?", luc, y1)
    ok('việc xong hết thì nhắc báo khách', yc(y1)['bao'] and [r['id'] for r in trong(Y.can_nhac)['bao']] == [y1] and ql.get('dv/yc', tt='bao')[1]['tong'] == 1)
    ok('khép được khi việc đã xong', ql.post('dv/yc/buoc', id=y1, viec='xong', nd='Đã gửi hai bài')[1]['tt'] == 4)

    # ---------- Nhận: ngoài phạm vi ----------
    y2 = moi(ql, 'dv/yc', ten='Quay phim khai trương', dt_id=p1)
    ko('ngoài phạm vi mà không có phụ lục thì không sinh việc', nhan(y2, pham_vi='ngoai'), (400,))
    ko('ngoài phạm vi gắn điều khoản hợp đồng gốc', nhan(y2, pham_vi='ngoai', dk_id=d_hd), (400,))
    ko('phụ lục đã hết hạn', nhan(y2, pham_vi='ngoai', dk_id=d_het), (400,))
    ko('làm thêm không ghi lý do', nhan(y2, pham_vi='ngoai', lam_them=True), (400,))
    vai(B, 'dieu_phoi')
    ko('người không có quyền duyệt không cho làm thêm miễn phí', b.post('dv/yc/buoc', id=y2, viec='nhan', pham_vi='ngoai', hen=ng(5), lam_them=True, ly_do='Giữ quan hệ'), (403,))
    ok('chưa có hạng mục nào lọt vào kế hoạch', t.sql('SELECT COUNT(*) FROM dv_hm WHERE yc_id=?', y2)[0][0] == 0 and yc(y2)['tt'] == 0)
    ok('điều phối nhận theo phụ lục hiệu lực thì được', b.post('dv/yc/buoc', id=y2, viec='nhan', pham_vi='ngoai', hen=ng(5), dk_id=d_pl)[0] == 200 and yc(y2)['pham_vi'] == 'ngoai')
    vai(B, 'nv')
    y3 = moi(ql, 'dv/yc', ten='Sửa giúp tờ rơi', dt_id=p1)
    ok('người duyệt cho làm thêm: có lý do, ghi nhật ký', nhan(y3, pham_vi='ngoai', lam_them=True, ly_do='Việc nhỏ, giữ quan hệ')[0] == 200 and t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec LIKE 'Nhận việc ngoài phạm vi%'")[0][0] == 1 and ql.get('dv/yc', tt='ngoai')[1]['tong'] == 1 and trong(Y.lam_them) == 1)

    # ---------- Việc gấp phải nhường chỗ ----------
    v1, v2 = moi(ql, 'dv/hm', ten='Việc nhường', lam_id=A, han=ng(4), khach_duyet=False), moi(ql, 'dv/hm', ten='Việc sẵn có', lam_id=A, han=ng(4), khach_duyet=False)
    y4 = moi(ql, 'dv/yc', ten='Gấp trong ngày', uu=2, dt_id=p1)
    ko('việc gấp mà không nói việc nào lùi', nhan(y4), (400,))
    ko('lùi chính việc sẽ gắn', nhan(y4, lui_ids=[v2], lui_ngay=2, hm_id=v2), (400,))
    ko('số ngày lùi sai', nhan(y4, lui_ids=[v1], lui_ngay=0), (400,))
    ko('gắn hạng mục có hạn sau ngày hẹn', nhan(y4, lui_ids=[v1], lui_ngay=2, hm_id=v2, hen=ng(1)), (400,))
    ok('nhận lỗi thì việc kia chưa bị lùi', hm(v1)['han'] == ng(4))
    ok('gắn hạng mục có sẵn, việc nhường lùi đúng số ngày', nhan(y4, lui_ids=[v1], lui_ngay=2, hm_id=v2)[1]['hm_id'] == v2 and hm(v1)['han'] == ng(6) and hm(v2)['yc_id'] == y4 and any('nhường' in s['viec'] for s in hm(v1)['lich_su']))
    y5 = moi(ql, 'dv/yc', ten='Gấp nhẹ', uu=2)
    ok('xác nhận không ảnh hưởng thì nhận được, lịch sử ghi lại', nhan(y5, khong_anh_huong=True)[0] == 200 and any('Không ảnh hưởng' in s['nd'] for s in yc(y5)['lich_su']))
    ko('từ chối phải có lý do', ql.post('dv/yc/buoc', id=y_b, viec='tu_choi', nd=''), (400,))
    ok('từ chối rồi mở lại được', ql.post('dv/yc/buoc', id=y_b, viec='tu_choi', nd='Trùng việc đang làm')[1]['tt'] == 3 and ql.post('dv/yc/buoc', id=y_b, viec='mo_lai', nd='Khách giải thích lại')[1]['tt'] == 0)

    # ---------- Cổng đối tác gọi ----------
    lay_het = dict(ten='Khách gửi', nd='Nội dung khách', mong=ng(4), uu=1, xl_id=A, tt=2, pham_vi='trong', hen=ng(1), dk_id=d_hd, tra_loi='x', bo=1)
    y6 = trong(lambda db: Y.tu_khach(db, p1, lay_het))
    y = yc(y6)
    ok('khách chỉ gửi được phần của mình', (y['tt'], y['xl_id'], y['pham_vi'], y['hen'], y['dk_id'], y['tra_loi'], y['dt_id'], y['khach_gui']) == (0, None, '', '', None, '', p1, True), y)
    ok('khách bấm gửi hai lần không trùng', trong(lambda db: Y.tu_khach(db, p1, lay_het)) == y6)
    ok('vai chỉ xem không gửi được', trong(lambda db: Y.tu_khach(db, p_xem, lay_het)) == 403 and trong(lambda db: Y.tu_khach(db, 9999, lay_het)) == 403)
    ql.post('dv/yc', id=y6, ten='Đổi lời khách', nd='khác', uu=2, xl_id=A, dt_id=p_lam)
    y = yc(y6)
    ok('không ai sửa được lời khách tự gửi', y['ten'] == 'Khách gửi' and y['nd'] == 'Nội dung khách' and y['dt_id'] == p1 and y['uu'] == 2 and y['xl_id'] == A, y)
    ql.post('dv/yc/buoc', id=y6, viec='hoi', nd='Cần thêm kích thước')
    ok('người khác phía khách không bổ sung thay được', trong(lambda db: Y.khach_bo_sung(db, p_lam, y6, dict(nd='Khổ A4 nhé'))) == 404)
    ok('người gửi bổ sung được, xong một lần', trong(lambda db: Y.khach_bo_sung(db, p1, y6, dict(nd='Khổ A4 nhé')))['tt'] == 0 and trong(lambda db: Y.khach_bo_sung(db, p1, y6, dict(nd='Khổ A4 nhé'))) == 409)

    # ---------- Đang chờ ai, chậm do ai ----------
    chu = moi(ql, 'dv/hm', ten='Khách duyệt chậm', lam_id=A, han=ng(1), chia=True, dt_duyet=p1)
    sau = moi(ql, 'dv/hm', ten='Đợi việc kia', lam_id=B, han=ng(9), truoc_id=chu)
    kh = moi(ql, 'dv/hm', ten='Khách gửi ảnh', ben='khach', chia=True, dt_lam=p_lam, han=ng(-3))
    cu = moi(ql, 'dv/hm', ten='Mình trễ', lam_id=B, han=ng(3), khach_duyet=False)
    t.sql('UPDATE dv_hm SET tt=2,duyet_luc=?,khach_han=? WHERE id=?', luc, ng(-2), chu)
    t.sql('UPDATE dv_hm SET han=?,tre_khach=1 WHERE id=?', ng(-5), cu)
    t.sql("UPDATE dv_hm SET han='' WHERE ten='Hồ sơ năng lực'")  # hạng mục khai sẵn, hạn đã qua từ lâu
    d = ql.get('dv/phoi/cho')[1]
    r = {(x['kieu'], x['id']): x for x in d['khach']['ds']}
    ok('chờ khách: đúng người, số ngày quá hạn, đang chặn việc nào', r['hm', chu]['dt'] == p1 and r['hm', chu]['qua'] == 2 and r['hm', chu]['chan'] == 1 and r['hm', kh]['dt_ten'] == 'Đội khách' and r['hm', kh]['qua'] == 3, d['khach'])
    ok('việc đang đợi việc khác không tính là đang chờ ai', d['chua'] == 1 and ('hm', sau) not in {(x['kieu'], x['id']) for x in d['hp']['ds']}, d['chua'])
    ok('chậm do khách và do mình tính riêng, đã trừ phần khách trễ', d['cham'] == {'khach': 2 + 3 + 1, 'khach_viec': 3, 'minh': 4, 'minh_viec': 1}, d['cham'])
    ok('lọc quá hạn, đang chặn khớp ô đếm', all(ql.get('dv/phoi/cho', loc=l)[1]['khach']['tong'] == d['khach'][l] for l in ('qua', 'chan', 'trong')))
    ok('nhân viên chỉ thấy phần của mình', {r[0] for r in t.sql('SELECT id FROM dv_hm WHERE lam_id=? OR boi=?', B, B)} - {sau} == {x['id'] for x in b.get('dv/phoi/cho')[1]['hp']['ds'] if x['kieu'] == 'hm'} and b.get('dv/phoi/cho')[1]['cham']['minh_viec'] == 1 and not any(x['id'] == chu for x in b.get('dv/phoi/cho')[1]['khach']['ds']), b.get('dv/phoi/cho')[1])
    dk(h1, 'Gửi báo cáo tháng', 'khac', chu_ky='thang', sl=1, lam_id=A)
    t.sql('UPDATE dv_hd SET tu=? WHERE id=?', ng(-70), h1)
    d = ql.get('dv/phoi/cho')[1]
    ok('cam kết kỳ cũ chưa ghi hiện ở phía mình, người giữ cũng thấy, người khác không', any(x['kieu'] == 'dk' and x['u'] == A for x in d['hp']['ds']) and any(x['kieu'] == 'dk' for x in a.get('dv/phoi/cho')[1]['hp']['ds']) and not any(x['kieu'] == 'dk' for x in b.get('dv/phoi/cho')[1]['hp']['ds']), d['hp'])

    # ---------- Đông người: lọc theo người, nhóm việc; ai lo mảng nào ----------
    t.sql("UPDATE dv_hm SET nhom='Phim ngắn' WHERE id IN(?,?)", chu, kh)
    t.sql("UPDATE dv_hm SET nhom='Mảng riêng' WHERE id=?", cu)
    cho = lambda m=ql, **k: m.get('dv/phoi/cho', **k)[1]  # noqa: E731
    ma = lambda d: {(x['kieu'], x['id']) for b_ in ('hp', 'khach') for x in d[b_]['ds']}  # noqa: E731
    r = cho(ai=f'u-{A}')
    ok('lọc một người phía mình: phần họ giữ, và việc họ làm đang chờ khách', ('hm', chu) in ma(r) and ('hm', cu) not in ma(r) and all(x['u'] == A for x in r['hp']['ds']), r)
    ok('việc của tôi là chính người đang mở', ma(cho(a, ai='toi')) == ma(cho(a, ai=f'u-{A}')) and ('hm', cu) in ma(cho(b, ai='toi')))
    ok('lọc một người phía khách', ('hm', kh) in ma(cho(ai=f'dt-{p_lam}')) and ('hm', chu) not in ma(cho(ai=f'dt-{p_lam}')) and all(x['dt'] == p_lam for x in cho(ai=f'dt-{p_lam}')['khach']['ds']))
    ok('lọc nhóm việc, viết không dấu cũng được, ô đếm đi theo', ma(cho(nhom='mang rieng')) == {('hm', cu)} and cho(nhom='mang rieng')['hp']['so'] == 1 and ma(cho(nhom='Phim ngắn')) == {('hm', chu), ('hm', kh)}, cho(nhom='mang rieng'))
    r = cho()['chon']
    ok('ô chọn chỉ có nhóm, người đang có việc, đếm đúng', {'ten': 'Phim ngắn', 'so': 2} in r['nhom'] and any(x['k'] == f'dt-{p_lam}' and x['ten'] == 'Đội khách' for x in r['ai']) and cho(ai=f'u-{A}')['chon'] == r, r)
    ok('không lộ cột phụ dùng để lọc', all('lq' not in x for b_ in ('hp', 'khach') for x in cho()[b_]['ds']))
    ok('mã người sai thì báo', [ql.get('dv/phoi/cho', ai=v)[0] for v in ('x', 'u-', 'u-1 OR 1', 'dt-a', 'u-' + '9' * 30, 'u-٣')] == [400] * 6)
    g = {x['ten']: x for x in ql.get('dv/phoi/mang')[1]['ds']}
    v = g['Phim ngắn']
    ok('ai lo mảng nào: đủ người hai bên, đang chờ bên nào, quá hạn', (v['so'], v['hp'], v['khach'], v['qua']) == (2, 0, 2, 2) and [x['k'] for x in v['minh']] == [f'u-{A}'] and v['minh'][0]['giu'] == 0 and {x['k'] for x in v['doi']} == {f'dt-{p1}', f'dt-{p_lam}'}, v)
    ok('việc đang mở không sót, không đếm hai lần', sum(x['so'] for x in g.values()) == t.sql('SELECT COUNT(*) FROM dv_hm WHERE bo=0 AND tt<3')[0][0] and all(x['hp'] + x['khach'] == x['so'] for x in g.values()), g)
    r = b.get('dv/phoi/mang')[1]
    ok('nhân viên chỉ thấy mảng mình có phần, không thấy phần Nguồn lực', 'Phim ngắn' not in {x['ten'] for x in r['ds']} and 'Mảng riêng' in {x['ten'] for x in r['ds']} and not r['rong'] and not any(x['thue'] or x['thieu'] for x in r['ds']), r)
    r = ql.get('dv/phoi/nguoi')[1]
    ok('danh sách người có vai để gom nhóm, có mảng đang làm', all(x['ten_vai'] and x['vai'] for x in r['minh']) and 'Mảng riêng' in next(x for x in r['minh'] if x['id'] == B)['mang'] and next(x for x in r['khach'] if x['id'] == p_lam)['mang'] == ['Phim ngắn'], r)

    # Mỗi tệp giao diện tự khai hàm bỏ dấu của mình: quên khai thì ô tìm bấm không ra gì, máy chủ không biết
    noi = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
    chu_js = {f: open(os.path.join(noi, f), encoding='utf-8').read() for f in os.listdir(noi) if f.endswith('.js')}
    thieu = [f for f, c in chu_js.items() if re.search(r'(?<![.\w])boDau\(', c) and not re.search(r'\bboDau = ', c)]
    ok('ô tìm người: tệp nào dùng hàm bỏ dấu thì có khai hàm đó', not thieu, thieu)

    # ---------- Người hai bên ----------
    d = ql.get('dv/phoi/nguoi')[1]
    p = {x['id']: x for x in d['khach']}
    ok('đếm đúng việc khách đang giữ', (p[p1]['duyet'], p[p1]['qua'], p[p_lam]['lam'], p[p_lam]['qua']) == (1, 1, 1, 1), d['khach'])
    ok('mở một người thấy việc họ giữ', [x['id'] for x in ql.get('dv/phoi/dt/mot', id=p1)[1]['viec']] == [chu] and ql.get('dv/phoi/dt/mot', id=9999)[0] == 404)
    d = b.get('dv/phoi/nguoi')[1]
    ok('nhân viên không thấy số việc của người khác', [x['id'] for x in d['minh']] == [B] and sum(x['duyet'] + x['lam'] for x in d['khach']) == 0 and not d['sua'], d)
    ok('bỏ người phía khách thì việc về chưa rõ ai', ql.post('dv/phoi/dt/bo', id=p_lam)[0] == 200 and hm(kh)['dt_lam'] is None and ql.get('dv/phoi/cho', loc='trong')[1]['khach']['tong'] >= 1)

    # ---------- Ma trận ----------
    m = ql.get('dv/phoi/ma-tran')[1]
    ok('chưa có thì trống, có cột cả hai bên', m['hang'] == [] and {c['ben'] for c in m['cot']} == {'hp', 'khach'} and m['sua'], m)
    r = ql.post('dv/phoi/ma-tran', mau=True, updated='')
    ok('dùng mẫu được, mẫu không có chỗ hở', r[0] == 200 and len(ql.get('dv/phoi/ma-tran')[1]['hang']) == len(T.MAU) and not any(h['soi'] for h in ql.get('dv/phoi/ma-tran')[1]['hang']), ql.get('dv/phoi/ma-tran')[1]['hang'])
    ko('dùng mẫu khi đã có nội dung', ql.post('dv/phoi/ma-tran', mau=True, updated=r[1]['updated']), (400,))
    ko('sửa chồng ma trận', ql.post('dv/phoi/ma-tran', hang=[], updated=''), (409,))
    for ten, h in (('không phải danh sách', 'x'), ('thiếu tên', [{'ten': '', 'o': {}}]), ('vai lạ', [{'ten': 'A', 'o': {'hp:la': 'L'}}]), ('ký hiệu lạ', [{'ten': 'A', 'o': {'kh:quyet': 'X'}}]), ('trùng tên', [{'ten': 'Bài viết', 'o': {}}, {'ten': 'bai viet', 'o': {}}])):
        ko('ma trận sai bị chặn: ' + ten, ql.post('dv/phoi/ma-tran', hang=h, updated=r[1]['updated']), (400,))
    ql.post('dv/phoi/ma-tran', hang=[{'ten': 'Bài viết', 'o': {'hp:nv': 'L', 'kh:quyet': 'D', 'kh:dau_moi': 'D'}}], updated=r[1]['updated'])
    ok('hai vai cùng duyệt một bên thì nhắc chọn một', 'cùng duyệt bên khách' in ql.get('dv/phoi/ma-tran')[1]['hang'][0]['soi'][0])
    ok('yêu cầu cùng loại việc có gợi ý theo ma trận', yc(y1)['goi_y'].startswith('Làm: Nhân viên làm. Duyệt: '), yc(y1)['goi_y'])
    ko('nhân viên không sửa được ma trận', a.post('dv/phoi/ma-tran', hang=[], updated=''), (403,))

    # ---------- Điểm mù, nhắc ----------
    t.sql('UPDATE dv_yc SET tra_han=? WHERE id=?', ng(-1), y6)
    ds = trong(P.diem_mu)
    chu_ = ' | '.join(x['chu'] for x in ds)
    ok('điểm mù: khách quá hạn, yêu cầu chưa trả lời, chưa rõ ai', all(s in chu_ for s in ('khách đã quá hạn trả lời', 'quá hạn trả lời', 'chưa rõ ai bên khách')) and all(x['muc'] in ('do', 'cam') and x['duong'].startswith('#') for x in ds), ds)
    ok('đường dẫn của điểm mù mở ra đúng số', ql.get('dv/yc', tt='qua')[1]['tong'] == len(trong(Y.can_nhac)['qua']) == 1)

    # ---------- Dữ liệu mẫu ----------
    dem = lambda: {b_: t.sql(f'SELECT COUNT(*) FROM {b_}')[0][0] for b_ in ('dv_hm WHERE bo=0', 'dv_yc', 'dv_dt', 'dv_nk', 'dv_ph')}  # noqa: E731  hạng mục mẫu đã giao người thật thì chỉ bỏ, xem mau_dich_vu.xoa
    truoc = dem()
    trong(lambda db: mau_dv_ph.tao(db, 1, [1, A, B]))
    ok('tạo mẫu: có đủ trạng thái, mọi tên ghi (mẫu)', {r[0] for r in t.sql('SELECT DISTINCT tt FROM dv_yc WHERE mau=1')} == {0, 1, 2, 3, 4} and not t.sql("SELECT ten FROM dv_yc WHERE mau=1 AND ten NOT LIKE '%(mẫu)%' UNION SELECT ten FROM dv_dt WHERE mau=1 AND ten NOT LIKE '%(mẫu)%'"))
    ok('các màn mở được với dữ liệu mẫu', all(ql.get(p)[0] == 200 for p in ('dv/yc', 'dv/phoi/cho', 'dv/phoi/nguoi', 'dv/phoi/ma-tran', 'dv/yc/chon', 'dv/yc/nhap')))
    trong(mau_dv_ph.xoa)
    trong(mau_dich_vu.xoa)
    ok('xóa mẫu sạch, dữ liệu thật còn nguyên', dem() == truoc, (truoc, dem()))

    # ---------- Quyền, sai kiểu ----------
    GET = ('yc', 'yc/mot', 'yc/nhap', 'yc/chon', 'phoi/cho', 'phoi/mang', 'phoi/nguoi', 'phoi/dt/mot', 'phoi/ma-tran')
    POST = ('yc', 'yc/buoc', 'yc/loi', 'yc/bo', 'phoi/dt', 'phoi/dt/bo', 'phoi/ma-tran')
    ok('chưa đăng nhập thì không vào được đường nào', all(la.get('dv/' + p)[0] == 401 for p in GET) and all(la.post('dv/' + p)[0] in (401, 403) for p in POST))
    sai = [(p, v) for p in POST for v in ('x', -1, 1.5, None, [], {}, [1], True) for viec in (*Y.BUOC, v) if ql.post('dv/' + p, id=v, ten=v, nd=v, link=v, nhom=v, mong=v, hen=v, uu=v, dt_id=v, xl_id=v, vai=v, viec=viec, pham_vi=v, dk_id=v, hm_id=v, hm=v, lui_ids=v, lui_ngay=v, hang=v, updated=None)[0] >= 500]
    sai += [(p, v) for p in POST for v in ('x', [], {}, [1]) for viec in Y.BUOC if ql.post('dv/' + p, id=y6, viec=viec, nd='Đủ năm chữ', pham_vi='ngoai', lam_them=v, hen=ng(3), dk_id=v, hm_id=v, hm=v, lui_ids=v, hang=[v], updated=v)[0] >= 500]
    ok('gửi sai kiểu không làm hỏng máy chủ', not sai, sai[:5])
    sai = [(p, v) for p in GET for v in ('x', '-1', "'", '%', '9' * 30) if ql.get('dv/' + p, id=v, q=v, tt=v, trang=v, moi_trang=v, loc=v, ben=v, tu=v, dt=v, nhom=v, ai=v)[0] >= 500]
    ok('lọc sai không làm hỏng máy chủ', not sai, sai[:5])
    vai(B, 'ke_toan')
    ok('vai không có màn Phối hợp thì bị chặn mọi đường', all(b.get('dv/' + p)[0] == 403 for p in GET) and all(b.post('dv/' + p, id=1)[0] == 403 for p in POST))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
