"""Cổng đối tác của dự án Dịch vụ, phần trong dự án: từng vai phía khách thấy gì, bấm được gì, và chắc chắn không lọt tên nhân viên, ghi chú nội bộ, số tiền, mục chưa chia. Phiên, link mời, cookie ở trung_tam/kiem/doi_tac_kiem.py."""
import json

from kiem.dich_vu import ng, sua_khai

MAT = 'BIMATNOIBO'  # chữ đánh dấu: chỗ nào khách không được thấy thì có chữ này
TIEN = '77.123.000'


def kiem(t):
    ok, ql, a = t.ok, t.ql, t.s1
    A = t.id1
    from crm import core, dich_vu as dv, dv_cong as C, dv_cong_bam as B, dv_ht as H, nhan
    from crm.core import Loi
    sql = t.sql
    luc = core.bay_gio()
    sql('UPDATE users SET name=? WHERE id=?', 'Trần Thị Nhân Viên', A)

    def them(bang, **k):
        k = (dict(updated=luc) if bang == 'dv_mc' else dict(created=luc, updated=luc)) | k
        sql(f"INSERT INTO {bang}({','.join(k)}) VALUES({','.join('?' * len(k))})", *k.values())
        return sql(f'SELECT MAX(id) FROM {bang}')[0][0]

    def trong(lam):
        try:
            kq = lam(ket)
            ket.commit()
            return 200, kq
        except Loi as e:
            ket.rollback()
            return e.code, e.msg
    ket = core.mo_db(t.db_path)  # một kết nối cho cả bài: mỗi lần mở lại phải dựng bảng, chậm
    P = {v: them('dv_dt', ten=f'Khách {v}', chuc='Chức danh', vai=v, boi=1) for v in H.VAI}
    moc = lambda i: sql('SELECT created FROM dv_dt WHERE id=?', i)[0][0]  # noqa: E731
    thay = []

    def xem(v, viec, /, **b):
        i = P.get(v, v)
        r = trong(lambda db: C.xem(db, {}, {'dt': i, 'moc': moc(i), 'viec': viec, 'b': json.dumps(b)}))
        thay.append((v, viec, b, json.dumps(r, ensure_ascii=False)))
        return r[0], r[1]['kq'] if r[0] == 200 else r[1]

    def bam(v, viec, /, **b):
        i = P.get(v, v)
        r = trong(lambda db: B.goi(db, {'dt': i, 'moc': moc(i), 'viec': viec, 'b': b}, {}))
        if r[0] == 200:
            thay.append((v, viec, b, json.dumps(r[1]['kq'], ensure_ascii=False)))
        return r

    def hm(ten, **k):
        return them('dv_hm', **(dict(ten=ten, chia=1, ben='hp', lam_id=A, duyet_id=1, boi=1, khach_duyet=1) | k))
    gd = sql('SELECT id FROM dv_gd WHERE bo=0 LIMIT 1')
    gd = gd[0][0] if gd else None
    h = {'kin': hm(f'{MAT} chưa chia', chia=0, tt=2), 'bo': hm(f'{MAT} đã bỏ', bo=1, tt=2), 'lam': hm('Bài đang viết', link=f'https://x.vn/{MAT}', vuong=MAT, tra=MAT, han=ng(3), gd_id=gd, lam_ngoai=''),
         'duyet': hm('Duyệt bài một', tt=2, dt_duyet=P['duyet'], link='https://x.vn/bai-1', khach_han=ng(-1), mo_ta='Trần Thị Nhân Viên viết bài này'), 'chung': hm('Duyệt bài hai', tt=2, khach_han=ng(2)),
         'viec': hm('Gửi ảnh nhà xưởng', ben='khach', lam_id=None, lam_ngoai='Khách lam', dt_lam=P['lam'], khach_duyet=0, han=ng(1), tra=MAT), 'xong': hm('Đã xong từ trước', tt=3, xong_luc=luc)}
    for i, viec, nd, chung, dt in ((h['duyet'], 'Ghi chú nội bộ', MAT, 0, None), (h['duyet'], dv.BUOC['duyet'][1], f'{MAT} duyệt vội', 1, None), (h['duyet'], 'Việc lạ', MAT, 1, None),
                                   (h['xong'], f"{dv.BUOC['khach_duyet'][1]}: Khách quyet, 01/12/2026", f'{MAT} nhắn tin', 1, None), (h['duyet'], 'Nhắn cho khách', 'Nhờ bạn xem kỹ đoạn hai', 1, None)):
        sql('INSERT INTO dv_buoc(hm_id,user_id,viec,nd,link,luc,chung,dt_id) VALUES(?,?,?,?,?,?,?,?)', i, A, viec, nd, f'https://x.vn/{MAT}' if nd.startswith(MAT) else '', luc, chung, dt)

    # ---------- Ai vào được ----------
    ok('mốc sai thì không nhận ra người', trong(lambda db: C.xem(db, {}, {'dt': P['quyet'], 'moc': '2020-01-01T00:00:00', 'viec': 'tong'}))[0] == 403)
    ok('thiếu mốc thì không nhận ra người', trong(lambda db: C.xem(db, {}, {'dt': P['quyet'], 'viec': 'tong'}))[0] == 403)
    ok('chức năng lạ', xem('quyet', 'xoa')[0] == 404 and bam('quyet', 'tong')[0] == 404 and xem('quyet', 'buoc')[0] == 404)
    ok('đường nội bộ không vào được từ trình duyệt', all(ql.goi('GET', '/noi-bo/dv/cong' + d)[0] in (403, 404) for d in ('?viec=tong&dt=1', '-quyen?nguoi=1&dt=1')) and ql.goi('POST', '/noi-bo/dv/cong', {'dt': 1})[0] in (403, 404) and ql.goi('POST', '/noi-bo/dv/cong-tien', {'bat': True})[0] in (403, 404))

    # ---------- Từng vai ----------
    can = {v: {x['id'] for x in xem(v, 'tong')[1]['can']} for v in P}
    ok('việc cần làm đúng từng vai', can == {'quyet': {h['duyet'], h['chung'], h['viec']}, 'dau_moi': {h['chung'], h['viec']}, 'duyet': {h['duyet']}, 'lam': {h['viec']}, 'xem': set()}, can)
    for v in P:
        ds = xem(v, 'ds')[1]['ds']
        ok(f'{v}: đếm khớp nút bấm được', {x['id'] for x in ds if x['nut']} == can[v] == {x['id'] for x in xem(v, 'ds', tt='can')[1]['ds']} and xem(v, 'tong')[1]['so']['can'] == len(can[v]), (ds, can[v]))
        ok(f'{v}: không thấy mục chưa chia, đã bỏ', not {h['kin'], h['bo']} & {x['id'] for x in ds} and xem(v, 'mot', id=h['kin'])[0] == 404 and xem(v, 'mot', id=h['bo'])[0] == 404)
        ok(f'{v}: không bấm được mục chưa chia', all(bam(v, w, id=h['kin'], viec='khach_duyet', nd='Đủ năm chữ')[0] == 404 for w in ('buoc', 'loi')))
    ok('người duyệt chuyên môn chỉ thấy mục có tên mình', [x['id'] for x in xem('duyet', 'ds')[1]['ds']] == [h['duyet']] and xem('duyet', 'mot', id=h['chung'])[0] == 404 and xem('duyet', 'tong')[1]['so']['tong'] == 1)
    sql('UPDATE dv_hm SET tt=1 WHERE id=?', h['viec'])
    s = xem('quyet', 'tong')[1]['so']
    ok('phần khách làm đã gửi, đang chờ kiểm: vẫn nằm ở ô Bên bạn làm, các ô cộng lại bằng Tất cả', s['ben_khach'] == 1 and s['tong'] == s['cho_duyet'] + s['ben_khach'] + s['ben_minh'] + s['xong'] and {x['id'] for x in xem('quyet', 'ds', tt='ben_khach')[1]['ds']} == {h['viec']}, s)
    sql('UPDATE dv_hm SET tt=0 WHERE id=?', h['viec'])
    ok('người chỉ xem không bấm được gì', bam('xem', 'loi', id=h['chung'], nd='xin chào')[0] == 403 and bam('xem', 'gui_yc', ten='Việc')[0] == 403 and bam('xem', 'buoc', id=h['chung'], viec='khach_duyet')[0] == 409)
    ok('đội nội bộ không duyệt được', bam('lam', 'buoc', id=h['chung'], viec='khach_duyet', ban=xem('lam', 'mot', id=h['chung'])[1]['ban'])[0] == 409)
    ok('hợp đồng chỉ mở cho người quyết định, đầu mối', [xem(v, 'hop_dong')[0] for v in P] == [200, 200, 403, 403, 403])
    ok('chỉ số không mở cho người duyệt chuyên môn', [xem(v, 'chi_so')[0] for v in P] == [200, 200, 403, 200, 200])
    ok('màn nào chưa có gì thì không bày', not any(xem('quyet', 'tong')[1]['co'][k] for k in ('hop_dong', 'chi_so', 'ho_so')), xem('quyet', 'tong')[1]['co'])
    for n in range(45):
        hm(f'Của người khác {n}', tt=2, dt_duyet=P['duyet'], khach_han=ng(-9))
    ok('việc đứng sau 45 việc của người khác vẫn hiện', can['dau_moi'] <= {x['id'] for x in xem('dau_moi', 'tong')[1]['can']})
    sql("DELETE FROM dv_hm WHERE ten LIKE 'Của người khác%'")

    # ---------- Chi tiết, lịch sử ----------
    d = xem('duyet', 'mot', id=h['duyet'])[1]
    ok('tên nhân viên trong mô tả bị thay', d['mo_ta'] == f'{nhan.TEN} viết bài này', d['mo_ta'])
    ok('lịch sử: chỉ lời viết cho khách', [(x['viec'], x['nd']) for x in d['lich_su']] == [('Trao đổi', 'Nhờ bạn xem kỹ đoạn hai'), ('Cập nhật', ''), ('Gửi bạn duyệt', '')], d['lich_su'])
    ok('thấy trễ hạn trả lời và tên người duyệt phía mình', d['tre'] and d['ai'] == 'Khách duyet', d)
    ok('nhân viên ghi hộ thì khách thấy đang đứng tên ai', 'Khách quyet, 01/12/2026' in xem('quyet', 'mot', id=h['xong'])[1]['lich_su'][0]['viec'])
    ok('bản đang làm dở không đưa link', xem('quyet', 'mot', id=h['lam'])[1]['link'] == '')
    ok('lý do trả sửa cũ không phải lời cho khách thì không đưa', xem('lam', 'mot', id=h['viec'])[1]['tra'] == '')

    # ---------- Bấm ----------
    ok('không gửi dấu bản đang xem thì không duyệt', bam('duyet', 'buoc', id=h['duyet'], viec='khach_duyet')[0] == 409)
    sql('UPDATE dv_hm SET link=? WHERE id=?', 'https://x.vn/bai-1b', h['duyet'])
    ok('nội dung đổi sau khi xem thì phải xem lại', bam('duyet', 'buoc', id=h['duyet'], viec='khach_duyet', ban=d['ban'])[0] == 409 and sql('SELECT tt FROM dv_hm WHERE id=?', h['duyet'])[0][0] == 2)
    cu = sql('SELECT updated FROM dv_hm WHERE id=?', h['duyet'])[0][0]
    r = bam('duyet', 'loi', id=h['duyet'], nd='Đoạn hai cần sửa số liệu', ma_gui='m1')
    bam('duyet', 'loi', id=h['duyet'], nd='Đoạn hai cần sửa số liệu', ma_gui='m1')
    d = xem('duyet', 'mot', id=h['duyet'])[1]
    ok('nhắn hai lần cùng mã chỉ ra một dòng', sum(x['nd'].startswith('Đoạn hai') for x in d['lich_su']) == 1 and d['lich_su'][0]['ai'] == 'Khách duyet', d['lich_su'][:2])
    ok('báo cho người giữ việc, không trả cho khách', r[0] == 200 and r[1]['kq'] == {} and r[1]['bao']['ai'] == [1, A] and str(h['duyet']) in r[1]['bao']['duong'], r)
    ok('khách nhắn không làm nhân viên đang sửa bị chặn', sql('SELECT updated FROM dv_hm WHERE id=?', h['duyet'])[0][0] == cu)
    ok('yêu cầu sửa phải có lý do', bam('duyet', 'buoc', id=h['duyet'], viec='khach_tra', nd='sửa', ban=d['ban'])[0] == 400)
    ok('yêu cầu sửa', bam('duyet', 'buoc', id=h['duyet'], viec='khach_tra', nd='Sửa số liệu đoạn hai', ban=d['ban'], ma_gui='m2')[0] == 200)
    r = sql('SELECT tt,tra,khach_lan,tre_khach,khach_han FROM dv_hm WHERE id=?', h['duyet'])[0]
    ok('về bước làm, đếm vòng sửa và ngày khách trễ', tuple(r) == (0, 'Sửa số liệu đoạn hai', 1, 1, ''), tuple(r))
    ok('cùng mã gửi mà việc khác thì không trả nhầm kết quả', bam('duyet', 'buoc', id=h['duyet'], viec='khach_duyet', ma_gui='m1')[0] == 409)
    d = xem('dau_moi', 'mot', id=h['chung'])[1]
    ok('đầu mối duyệt mục không ghi tên ai', bam('dau_moi', 'buoc', id=h['chung'], viec='khach_duyet', ban=d['ban'])[0] == 200)
    r = sql('SELECT tt,khach_ten,khach_ngay FROM dv_hm WHERE id=?', h['chung'])[0]
    ok('duyệt xong ghi đúng tên, ngày', tuple(r) == (3, 'Khách dau_moi', ng(0)), tuple(r))
    ok('đã duyệt thì không duyệt lại', bam('quyet', 'buoc', id=h['chung'], viec='khach_tra', nd='Đổi ý rồi nhé', ban=d['ban'])[0] == 409)
    d = xem('lam', 'mot', id=h['viec'])[1]
    ok('gửi phần mình làm phải có link hoặc chữ', bam('lam', 'buoc', id=h['viec'], viec='gui', ban=d['ban'])[0] == 400 and bam('lam', 'buoc', id=h['viec'], viec='gui', ban=d['ban'], link='javascript:alert(1)')[0] == 400)
    ok('gửi phần mình làm', bam('lam', 'buoc', id=h['viec'], viec='gui', ban=d['ban'], link='https://drive.example/anh')[0] == 200 and xem('lam', 'mot', id=h['viec'])[1]['tt'] == 'kiem')
    ql.post('dv/hm/buoc', id=h['viec'], viec='tra', nd='Ảnh mờ, nhờ chụp lại')
    d = xem('lam', 'mot', id=h['viec'])[1]
    ok('bị trả thì khách đọc được lý do viết cho mình', d['tra'] == 'Ảnh mờ, nhờ chụp lại' and d['nut'] == ['gui'] and d['lich_su'][0]['viec'] == 'Nhờ bên bạn sửa lại', d)
    ok('nhắn dồn thì bị chặn', [bam('dau_moi', 'loi', id=h['lam'], nd=f'Tin {n}')[0] for n in range(B.NHAN_GIO + 1)][-1] == 429)
    ok('khách im lặng thì vẫn chờ, không tự duyệt', sql('SELECT COUNT(*) FROM dv_hm WHERE tt=3 AND khach_ten=?', 'Khách quyet')[0][0] == 0)

    # ---------- Yêu cầu ----------
    r = bam('lam', 'gui_yc', ten='Sửa bảng giá', nd='Ba dòng đầu', nhom='Website', uu=1, ma_gui='y1', xl_id=A, pham_vi='trong', hen=ng(1), tt=4)
    y = r[1]['kq']['id']
    ok('gửi yêu cầu, chỉ nhận phần của khách', tuple(sql('SELECT tt,xl_id,pham_vi,hen,boi,dt_id FROM dv_yc WHERE id=?', y)[0]) == (0, None, '', '', None, P['lam']))
    ok('người khác vai lam, xem không thấy; đầu mối thấy', y not in [x['id'] for x in xem('xem', 'yeu_cau')[1]['ds']] and y in [x['id'] for x in xem('dau_moi', 'yeu_cau')[1]['ds']])
    ho = them('dv_yc', ten='Ghi lại từ cuộc gọi', nd=f'{MAT} khách khó tính', link=f'https://x.vn/{MAT}', dt_id=P['dau_moi'], boi=A)
    them('dv_yc', ten=f'{MAT} không rõ ai gửi', boi=A)
    g = next(x for x in xem('dau_moi', 'yeu_cau')[1]['ds'] if x['id'] == ho)
    ok('yêu cầu nhân viên ghi hộ chỉ đưa tên', g['nd'] == g['link'] == '' and g['ghi_ho'] == 1, g)
    ok('chưa bị hỏi thì không bổ sung', bam('lam', 'bo_sung', id=y, nd='Thêm dòng bốn')[0] == 409)
    ql.post('dv/yc/buoc', id=y, viec='hoi', nd='Đổi giá từ ngày nào?')
    ok('bị hỏi thì hiện ở màn đầu', [(x['id'], x['tra_loi']) for x in xem('lam', 'tong')[1]['hoi']] == [(y, 'Đổi giá từ ngày nào?')])
    ok('người khác không bổ sung được', bam('xem', 'bo_sung', id=y, nd='Thêm dòng bốn')[0] == 403 and bam('duyet', 'bo_sung', id=y, nd='Thêm dòng bốn')[0] == 403)
    r = bam('lam', 'bo_sung', id=y, nd='Từ đầu tháng sau', ma_gui='b1')
    ok('bổ sung xong về chờ trả lời, có báo', r[0] == 200 and r[1]['bao']['ai'] and sql('SELECT tt FROM dv_yc WHERE id=?', y)[0][0] == 0 and not xem('lam', 'tong')[1]['hoi'], r)

    # ---------- Hợp đồng, chỉ số, hồ sơ ----------
    h1, h0, hn = them('dv_hd', ten=f'Hợp đồng {TIEN} đồng', chia=1, tt=1, tien=77123000, link=f'https://x.vn/hd-{MAT}', ghi_chu=MAT, tu=ng(-30), boi=1), them('dv_hd', ten=MAT, chia=0, tt=1, boi=1), them('dv_hd', ten=MAT, chia=1, tt=0, boi=1)
    k = {n: them('dv_dk', hd_id=i, ten=ten, chia=c, boi=1, **o) for n, i, ten, c, o in (
        ('viet', h1, 'Viết 12 bài', 1, dict(nd=f'Mỗi bài {TIEN}đ, tổng 5 triệu', nhom='pham_vi', sl=12, don_vi='bài', chu_ky='thang')), ('tra', h1, f'{MAT} thanh toán', 1, dict(nhom='thanh_toan')),
        ('ngan', h1, 'Ngân sách quảng cáo', 1, dict(sl=50, don_vi='triệu đồng')), ('kin', h1, MAT, 0, {}), ('hdkin', h0, MAT, 1, {}))}
    them('dv_dk', hd_id=hn, ten=MAT, chia=1, thay_id=k['viet'], boi=1)
    sql('INSERT INTO dv_dk_ky(dk_id,ky,cam,giao,nhan,bang,ghi_chu,luc) VALUES(?,?,?,?,?,?,?,?)', k['viet'], H.ma_ky('thang', ng(0)), 12, 10, None, f'{MAT} hỏi chị kế toán', MAT, luc)
    d = xem('quyet', 'hop_dong')[1]
    ok('hợp đồng: chỉ điều khoản đã chia, bản thay còn nháp thì vẫn thấy bản đang chạy', {x['id'] for x in d['dk']} == {k['viet'], k['ngan']} and len(d['hd']) == 1, d)
    ok('hợp đồng: không có số tiền nào', d['tien'] is False and 'tien' not in d['hd'][0] and next(x for x in d['dk'] if x['id'] == k['ngan'])['sl'] is None and '12' in next(x for x in d['dk'] if x['id'] == k['viet'])['ten'], d)
    ok('chưa nghiệm thu thì để trống, không tính là đã nhận', next(x for x in d['dk'] if x['id'] == k['viet'])['cac_ky'][0]['nhan'] is None)
    them('dv_mc', phan='dn', nd='Doanh nghiệp mẫu', tt=2, chia=1, boi=1)
    them('dv_mc', phan='loi', nd=MAT, tt=1, chia=1, boi=1)
    them('dv_mc', phan='khach', nd=MAT, tt=2, chia=0, boi=1)
    ok('hồ sơ: chỉ phần đã chốt và đã chia', [x['nd'] for x in xem('xem', 'ho_so')[1]['mc']] == ['Doanh nghiệp mẫu'])
    ok('chỉ số: đổi kỳ được, kỳ sai bị chặn', xem('quyet', 'chi_so', loai='quy')[0] == 200 and all(xem('quyet', 'chi_so', ky=v)[0] == 400 for v in ('x', 5, [1], '2026-13', '2026-W99')))

    # ---------- Không lọt gì ----------
    ho_ten = [n for (n,) in sql('SELECT name FROM users')]
    lot = [(v, w, b, c[:300]) for v, w, b, c in thay if MAT in c or TIEN in c or '77123000' in c or '5 triệu' in c or any(n in c for n in ho_ten if ' ' in n)]
    ok(f'quét {len(thay)} lượt trả lời: không có ghi chú nội bộ, số tiền, tên nhân viên', not lot, lot[:3])
    cam = {'lam_id', 'duyet_id', 'user_id', 'boi', 'gio', 'uu', 'vuong', 'lam_ngoai', 'xl_id', 'ghi_chu', 'bang', 'cam', 'dk_id', 'yc_id', 'tre_khach', 'han_goc', 'lui'}
    lo = {(w, x) for _, w, _, c in thay for x in cam if f'"{x}":' in c}
    ok('không trả cột nội bộ nào', not lo, lo)

    # ---------- Quyền mời, bật tiền ----------
    hoi = lambda u, **q: trong(lambda db: C.quyen_moi(db, {}, {'nguoi': u, 'dt': P['quyet'], **q}))  # noqa: E731
    ok('Quản lý dự án mời được, nhân viên không, và không thấy tên khách', hoi(1)[1]['duoc'] and hoi(A)[1] == {'duoc': False}, (hoi(1), hoi(A)))
    sql("UPDATE users SET role='dieu_phoi' WHERE id=?", A)
    ok('người điều phối cũng không mời được', hoi(A)[1] == {'duoc': False})
    ok('Chủ hệ thống mời được dù không có tên trong dự án', hoi(0, chu='1')[1]['duoc'])
    dat = lambda **b: trong(lambda db: B.dat_tien(db, b, {}))  # noqa: E731
    ok('nhân viên không bật được phần tiền', dat(nguoi=A, bat=True)[0] == 403 and dat(nguoi=None, bat=True)[0] == 403)
    ok('bật phần tiền thì hai vai chính thấy', dat(nguoi=1, bat=True)[0] == 200 and xem('quyet', 'hop_dong')[1]['hd'][0]['tien'] == 77123000 and len(xem('quyet', 'hop_dong')[1]['dk']) == 3 and xem('lam', 'hop_dong')[0] == 403)
    dat(nguoi=1, bat=False)
    ok('tắt lại là hết thấy ngay', 'tien' not in xem('quyet', 'hop_dong')[1]['hd'][0])

    # ---------- Gửi sai kiểu, bỏ người ----------
    la = ('x', -1, 1.5, None, [], {}, [1], True, '9' * 30, "'")
    sai = []
    for v in la:
        for w in C.XEM:
            try:
                xem('quyet', w, id=v, tt=v, q=v, trang=v, loai=v, ky=v)
            except Exception as e:  # noqa: BLE001
                sai.append((w, v, repr(e)))
        for w in B.BAM:
            for viec in ('khach_duyet', 'khach_tra', 'gui', v):
                try:
                    bam('quyet', w, id=v, viec=viec, nd=v, link=v, ban=v, ten=v, mong=v, uu=v, ma_gui='')
                except Exception as e:  # noqa: BLE001
                    sai.append((w, v, repr(e)))
    ok('gửi sai kiểu không làm hỏng máy chủ', not sai, sai[:5])
    ql.post('dv/phoi/dt/bo', id=P['quyet'])
    ok('bỏ người khỏi danh sách là hết xem, hết bấm ngay', xem('quyet', 'tong')[0] == 403 and bam('quyet', 'loi', id=h['lam'], nd='xin chào')[0] == 403)
    ok('vai đổi xuống chỉ xem là hết bấm ngay', sql("UPDATE dv_dt SET vai='xem' WHERE id=?", P['dau_moi']) is not None and bam('dau_moi', 'gui_yc', ten='Việc mới')[0] == 403)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
