"""Báo cáo tuần gửi khách: soạn sẵn không lộ chuyện nội bộ, sửa sau duyệt phải duyệt lại, bản đã duyệt giữ nguyên văn, một tuần một bản, tuần trống thì ghi chưa có, ai được làm bước nào."""
import datetime as dt
import json
import re

from kiem.dich_vu import ng, sua_khai

MAT = 'BIMATNOIBO'  # chữ đánh dấu: bản gửi khách có chữ này là lộ
GOC = '1999-09-09'  # hạn gốc giả, không trùng ngày nào khác


def kiem(t):
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2
    A, B = t.id1, t.id2
    from crm import core, dv_bct as R, dv_suc, nhan
    luc, nay = core.bay_gio(), core.hom_nay()
    t2 = dt.date.fromisoformat(nay) - dt.timedelta(days=dt.date.fromisoformat(nay).weekday())
    tuan = lambda n: (t2 + dt.timedelta(days=7 * n)).isoformat()  # noqa: E731
    vn = lambda s: f'{s[8:10]}/{s[5:7]}'  # noqa: E731

    def chen(bang, **k):
        t.sql(f"INSERT INTO {bang}({','.join(k)}) VALUES({','.join('?' * len(k))})", *k.values())
        return t.sql(f'SELECT MAX(id) FROM {bang}')[0][0]
    chung = dict(boi=1, created=luc, updated=luc)
    vai = lambda u, r: t.sql('UPDATE users SET role=? WHERE id=?', r, u)  # noqa: E731
    xem = lambda m=ql, **q: m.get('dv/bct', **q)[1]  # noqa: E731
    buoc = lambda m, viec, **k: m.post('dv/bct/buoc', **({'id': xem()['bc']['id'], 'so': xem()['bc']['so'], 'viec': viec} | k))  # noqa: E731
    luu = lambda m, **k: m.post('dv/bct/luu', id=xem()['bc']['id'], so=xem()['bc']['so'], nd=xem()['bc']['nd'] | k)  # noqa: E731
    t.sql('DELETE FROM dv_hm')
    t.sql('UPDATE users SET name=? WHERE id=?', 'Trần Thị Nhân Viên', A)

    # ---------- Tuần chưa có gì ----------
    ok('chưa soạn thì không có bản, nhân viên không vào được', xem()['bc'] is None and xem()['soan'] and a.get('dv/bct')[0] == 403 and a.post('dv/bct/soan')[0] == 403)
    r = ql.post('dv/bct/soan', ngay=tuan(-3))
    d = xem(ngay=tuan(-3))
    ok('tuần trống ghi chưa có, không độn chữ', r[0] == 200 and all(d['bc']['nd'][k] == R.TRONG[k] for k in R.TRONG) and d['bc']['nd']['mo'] == d['bc']['nd']['nhan'] == '', d['bc'])
    ok('tuần chưa tới, ngày sai thì báo', ql.post('dv/bct/soan', ngay=tuan(1))[0] == 400 and ql.post('dv/bct/soan', ngay='2026-13-40')[0] == 400 and ql.get('dv/bct', ngay=tuan(1))[0] == 400)

    # ---------- Dữ liệu có chỗ kín ----------
    P = chen('dv_dt', ten='Khách Lan', vai='quyet', **chung)
    kin = dict(lam_id=A, duyet_id=1, gio=7.5, vuong=MAT, tra=MAT, mo_ta=MAT, xong_khi=MAT, khach_ten=MAT, uu=2, han_goc=GOC, lui=3, tre_khach=9, **chung)
    hm = lambda ten, **k: chen('dv_hm', **(kin | dict(ten=ten, khach_duyet=1) | k))  # noqa: E731
    hm('Trang chủ mới', tt=3, xong_luc=luc, han=ng(0), link='https://x.vn/trang-chu')
    hm(f'{MAT} việc nội bộ', tt=3, xong_luc=luc, khach_duyet=0, chia=0)
    hm(f'{MAT} đã bỏ', tt=3, xong_luc=luc, bo=1)
    hm('Việc tuần trước nữa', tt=3, xong_luc=ng(-20) + 'T09:00:00')
    hm('Bài do Trần Thị Nhân Viên viết', tt=2, dt_duyet=P, khach_han=ng(2), han=ng(1), link='https://x.vn/bai')
    hm('Gửi ảnh nhà xưởng', ben='khach', khach_duyet=0, chia=1, dt_lam=P, han=ng(3))
    lui = hm('Video giới thiệu', han=ng(1))
    hm('Tờ rơi đang trễ', han=ng(-2), link=f'https://x.vn/{MAT}')
    bai = lambda ten, **k: chen('dv_bai', **(dict(ten=ten, kenh='fb', nd=MAT, ghi_chu=MAT, tra=MAT, viet_id=A, duyet_id=1, **chung) | k))  # noqa: E731
    bai('Mẹo chọn hàng', tt=5, dang_ngay=nay, link='https://x.vn/meo')
    bai('Bài đã lên lịch', tt=4, ngay=ng(1))
    bai(f'{MAT} ý tưởng', tt=0, ngay=ng(1))
    chen('dv_rr', ten=MAT, kha=5, anh=5, **chung)
    chen('dv_cd', ten=MAT, tt=1, ngan_sach=77123000, da_chi=77123000, **chung)
    for ten, chia, thuc in (('Lượt truy cập', 1, 1250.5), ('Khách tiềm năng', 1, None), (MAT, 0, 3)):
        k = chen('dv_kpi', thang=dv_suc.thang_so(tuan(0), nay), ten=ten, don_vi='lượt', cach='cong', muc=6000, nhap_id=A, boi=1, updated=luc)
        chen('dv_cs', ten=ten, chia=chia, **chung)
        if thuc is not None:
            t.sql('INSERT INTO dv_kpi_so(kpi_id,tuan,so,boi,luc) VALUES(?,?,?,?,?)', k, 1, thuc, A, luc)

    ok('soạn hai lần vẫn một bản', [ql.post('dv/bct/soan')[1]['moi'] for _ in range(2)] == [True, False] and t.sql('SELECT COUNT(*) FROM dv_bct WHERE tuan=?', tuan(0))[0][0] == 1)
    d = xem()
    nd, chu = d['bc']['nd'], d['bc']['chu']
    ok('đã xong: đúng tuần, đúng việc khách biết', nd['xong'] == 'Trang chủ mới: https://x.vn/trang-chu', nd['xong'])
    ok('đang chờ khách: hạn trả lời, việc phía khách', nd['cho'].split('\n') == [f'Duyệt: Bài do {nhan.TEN} viết, hẹn trả lời {vn(ng(2))}: https://x.vn/bai', f'Gửi ảnh nhà xưởng, hẹn {vn(ng(3))}'], nd['cho'])
    ok('bài đã đăng', nd['bai'] == f'Mẹo chọn hàng (Facebook), {vn(nay)}: https://x.vn/meo', nd['bai'])
    ok('việc sắp tới: hạn hiện tại, bài đã duyệt lịch', nd['toi'].split('\n') == [f'Video giới thiệu, hẹn {vn(ng(1))}', f'Đăng bài Bài đã lên lịch (Facebook), {vn(ng(1))}'], nd['toi'])
    so = sorted(nd['so'].split('\n'))
    ok('chỉ số: chỉ phần đã chia, chưa nhập thì ghi chưa có số', len(so) == 2 and 'chưa có số' in so[0] and '1.250,5 lượt, mục tiêu 6.000 lượt' in so[1], so)
    k = chen('dv_kpi', thang=tuan(-5)[:7], ten='Lượt truy cập', don_vi='lượt', cach='cong', muc=6000, nhap_id=A, boi=1, updated=luc)
    t.sql('INSERT INTO dv_kpi_so(kpi_id,tuan,so,boi,luc) VALUES(?,?,?,?,?)', k, 1, 40, A, luc)
    ql.post('dv/bct/soan', ngay=tuan(-5)[:7] + '-07')
    cu_ = xem(ngay=tuan(-5)[:7] + '-07')['bc']['nd']['so']
    ok('chỉ số thiếu số tuần đã qua thì ghi rõ, không để khách tưởng là đủ tháng', ': 40 lượt, mục tiêu 6.000 lượt, chưa đủ số các tuần' in cu_, cu_)
    cam = (MAT, GOC, vn(GOC), 'Trần Thị', '77123000', '77.123.000', 'Tờ rơi', '7,5', '7.5')
    ok('bản gửi khách không có chỗ kín nào', not [c for c in cam if c in chu or c in json.dumps(nd, ensure_ascii=False)], chu)
    ok('cả câu trả lời của máy chủ cũng không kèm cột nội bộ', MAT not in json.dumps(d, ensure_ascii=False) and not re.search(r'"(han_goc|lui|lam_id|gio|vuong|tay)"', json.dumps(d)))
    ok('người soạn được nhắc có việc quá hạn, khách không thấy', '1 hạng mục' in d['bc']['nhac'] and 'quá hạn' not in chu)

    # ---------- Quyền ----------
    vai(A, 'ke_toan')
    ok('kế toán xem được, không bấm được gì', xem(a)['bc']['nut'] == [] and xem(a)['soan'] is False and all(m[0] == 403 for m in (luu(a), buoc(a, 'gui'), a.post('dv/bct/soan', ngay=tuan(-1)), a.post('dv/bct/lay-lai', id=d['bc']['id'], so=d['bc']['so']))))
    vai(A, 'dieu_phoi')
    vai(B, 'pho_ql')
    ok('điều phối sửa được, không duyệt được', luu(a, mo='Chào anh chị.')[0] == 200 and buoc(a, 'gui')[0] == 200 and buoc(a, 'duyet')[0] == 403 and buoc(a, 'tra', nd='Sửa lại nhé')[0] == 403 and xem(a)['bc']['nut'] == ['sua', 'lay_lai'], xem(a)['bc']['nut'])
    ok('chưa duyệt thì không có bản để chép', xem()['duyet'] is None and xem()['bc']['tt'] == R.CHO)
    ok('trả sửa phải ghi rõ', buoc(b, 'tra', nd='sửa')[0] == 400 and buoc(b, 'tra', nd='Thêm câu mở đầu')[0] == 200 and xem()['bc']['tra'] == 'Thêm câu mở đầu' and xem()['bc']['tt'] == R.SOAN)
    ok('đang soạn thì chưa duyệt được', buoc(b, 'duyet')[0] == 403)

    # ---------- Duyệt, nhắc chỗ cần đọc lại ----------
    luu(a, nhan='Trần Thị Nhân Viên sẽ gọi. Chị Viên nhắc giá vốn 5 triệu, vượt trội.')
    c = xem()['bc']
    ok('họ tên nhân viên người sửa gõ vào cũng bị thay', c['nd']['nhan'].startswith(f'{nhan.TEN} sẽ gọi'), c['nd']['nhan'])
    ok('nhắc chữ nội bộ, số tiền, tên gọi, câu cấm', len(c['canh']) == 4 and 'giá vốn' in c['canh'][0] and 'Viên' in c['canh'][2] and 'vượt trội' in c['canh'][3], c['canh'])
    buoc(a, 'gui')
    ok('còn chỗ cần đọc lại thì không duyệt lướt', buoc(b, 'duyet')[0] == 409 and buoc(b, 'duyet', da_xem='có')[0] == 409)
    luu(b, nhan='Cần gì anh chị nhắn em nhé.')
    ok('người duyệt sửa vào thì về đang soạn', xem()['bc']['tt'] == R.SOAN and buoc(a, 'gui')[0] == 200)
    r = buoc(b, 'duyet')
    ok('đã sửa thì không tự duyệt khi còn người duyệt khác', r[0] == 403 and 'người khác duyệt' in r[1]['loi'] and 'duyet' not in xem(b)['bc']['nut'], r)
    cu = xem()['bc']['so']
    ok('duyệt nhầm bản cũ bị chặn', buoc(ql, 'duyet', so=cu - 1)[0] == 409 and buoc(ql, 'duyet', so=None)[0] == 409)
    ok('người chưa đụng vào thì duyệt được', buoc(ql, 'duyet')[0] == 200)
    d1 = xem()
    ok('duyệt xong có bản nguyên văn', d1['bc']['tt'] == R.DUYET and d1['duyet']['chu'] == d1['bc']['chu'] and d1['duyet']['lan'] == 1 and d1['bc']['nut'] == ['sua', 'lay_lai'], d1['bc']['nut'])

    # ---------- Sửa sau khi duyệt ----------
    ok('lưu mà không đổi gì thì vẫn là đã duyệt', luu(a)[0] == 200 and xem()['bc']['tt'] == R.DUYET)
    t.sql("UPDATE dv_hm SET han=?,ten='Video đổi tên' WHERE id=?", ng(2), lui)
    ok('dữ liệu dự án đổi không làm đổi bản đã duyệt', xem()['duyet'] == d1['duyet'] and xem()['bc']['chu'] == d1['bc']['chu'])
    ok('sửa sau duyệt phải duyệt lại, bản cũ còn nguyên', luu(a, mo='Kính gửi anh chị.')[0] == 200 and xem()['bc']['tt'] == R.SOAN and xem()['duyet'] == d1['duyet'] and buoc(b, 'duyet')[0] == 403)
    buoc(a, 'gui')
    ok('duyệt lần hai, xem lại được lần một', buoc(b, 'duyet')[0] == 200 and xem()['duyet']['lan'] == 2 and 'Kính gửi' in xem()['duyet']['chu'] and ql.get('dv/bct/ban', id=d1['bc']['id'], lan=1)[1]['chu'] == d1['duyet']['chu'] and [c['lan'] for c in xem()['cu']] == [2, 1])
    r = ql.post('dv/bct/lay-lai', id=d1['bc']['id'], so=xem()['bc']['so'])
    c = xem()['bc']
    ok('lấy lại số mới: giữ lời tự viết, phải duyệt lại', r[0] == 200 and 'Video đổi tên' in c['nd']['toi'] and c['nd']['mo'] == 'Kính gửi anh chị.' and c['tt'] == R.SOAN, c)
    ok('hai tuần là hai bản, không lẫn', xem(ngay=tuan(-3))['bc']['id'] != c['id'] and xem(ngay=tuan(-3))['duyet'] is None)
    ok('không còn người duyệt nào khác thì được tự duyệt', (vai(B, 'nv'), vai(A, 'nv'), luu(ql, nhan='Cảm ơn anh chị.'), buoc(ql, 'gui'), buoc(ql, 'duyet'))[-1][0] == 200)

    # ---------- Gửi sai kiểu, không có đường gửi ra ngoài ----------
    i, s = c['id'], xem()['bc']['so']
    sai = [(v, r) for v in ('x', -1, None, [], {}, [1], '9' * 30, "'") for r in (ql.post('dv/bct/luu', id=v, so=s, nd={}), ql.post('dv/bct/luu', id=i, so=v, nd={}), ql.post('dv/bct/luu', id=i, so=s, nd=v), ql.post('dv/bct/buoc', id=i, so=s, viec=v), ql.post('dv/bct/lay-lai', id=v, so=s)) if r[0] not in (400, 403, 404, 409)]
    ok('gửi sai kiểu thì báo lỗi, không hỏng', not sai, sai[:4])
    ok('mục lạ, chữ quá dài bị chặn', ql.post('dv/bct/luu', id=i, so=s, nd=c['nd'] | {'ghi_chu': 'x'})[0] == 400 and ql.post('dv/bct/luu', id=i, so=s, nd=c['nd'] | {'mo': 'x' * 1001})[0] == 400 and ql.post('dv/bct/luu', id=i, so=s, nd=c['nd'] | {'mo': 5})[0] == 400)
    ok('bản duyệt không có thì 404', ql.get('dv/bct/ban', id=i, lan=99)[0] == 404)
    from crm import dv_cong
    ok('cổng đối tác không có báo cáo tuần', not [k for k in dv_cong.XEM if 'bct' in k or 'bao_cao' in k])


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
