"""Bài kiểm mảng 5 (bảng lương). Số mong đợi tính tay, ghi thẳng ở đây. Chạy: python -X utf8 -B trung_tam/kiem/ns_luong_kiem.py"""
import datetime as dt
import json
import os
import sys

from ns_bang_cong_doc import cung_luc, doc_xlsx
from ns_chung import GOC, May

L = '/tt/api/ns/luong/'
sys.path.insert(0, GOC)
os.environ.setdefault('HP_DU_LIEU', os.path.join(os.environ['TEMP'], 'ns-luong-ham'))
from trung_tam import ns_luong as S  # noqa: E402  chỉ dùng hàm thuần

QD = dict(S.QUY_DINH[0][1]) | S.QUY_DINH[1][1]


def muc(luong, tu='2026-01-01', id=1, **k):
    return {'id': id, 'tu': tu, 'luong': luong, 'pc': [], 'bh': 1, 'luong_bh': 0, 'npt': 0, 'thue': 'luy_tien'} | k


def ngay(n, them=None):
    """n ngày đủ công liên tiếp từ 01/11/2026, them {thứ tự ngày: (loại ngày, phút)}"""
    return {f'2026-11-{i:02}': {'luong': 1 if i <= n else 0, 'tt': (them or {}).get(i, ('du', 0))[0], 'them': (them or {}).get(i, ('du', 0))[1]} for i in range(1, 31)}


with May(8725) as m:
    v, kt = m.nv, m.kt
    # ---------- 1. Luật tính, so với số tính tay ----------
    for tn, thue in ((0, 0), (1, 0), (10_000_000, 500_000), (30_000_000, 2_500_000), (60_000_000, 8_500_000), (100_000_000, 20_500_000), (120_000_000, 27_500_000)):
        kt(f'thuế bậc {tn}', S.thue_luy_tien(tn) == thue, S.thue_luy_tien(tn))
    f = lambda mu, ng, ch=25, gio=200, kh=(), cl=0: S.tinh_luong(mu, ng, ch, gio, QD, kh, cl)
    k = f([muc(10_000_000)], ngay(25))
    kt('đủ công: đúng nguyên lương, bảo hiểm 10,5%, chưa tới mức thuế', (k['tong'], k['bh']['xh'], k['bh']['yt'], k['bh']['tn'], k['thue'], k['thuc_linh']) == (10_000_000, 800_000, 150_000, 100_000, 0, 8_950_000), k)
    kt('chi phí công ty 21,5% và 2% công đoàn', k['chi_phi'] == 12_350_000, k['chi_phi'])
    k = f([muc(40_000_000, npt=1)], ngay(25))  # 40tr - 4,2tr - 15,5tr - 6,2tr = 14,1tr; thuế 0,5tr + 0,41tr
    kt('thuế có người phụ thuộc', (k['tinh_thue'], k['thue'], k['thuc_linh']) == (14_100_000, 910_000, 34_890_000), k)
    k = f([muc(120_000_000)], ngay(25))  # trần 50,6tr: 4.048.000 + 759.000; BHTN trần 106,2tr: 1.062.000
    kt('trần bảo hiểm', (k['bh']['xh'], k['bh']['yt'], k['bh']['tn']) == (4_048_000, 759_000, 1_062_000), k['bh'])
    k = f([muc(10_000_000, luong_bh=6_000_000)], ngay(25))
    kt('lương đóng bảo hiểm riêng', k['bh']['tong'] == 630_000, k['bh'])
    k = f([muc(10_000_000)], ngay(20))
    kt('nghỉ 5 công: trừ theo công', k['t_luong'] == 8_000_000 and k['bh']['tong'] == 1_050_000, k)
    kt('không lương 13 ngày vẫn đóng, 14 ngày thì không', f([muc(10_000_000)], ngay(12))['bh']['tong'] > 0 and f([muc(10_000_000)], ngay(11))['bh'] | {'nen': 0} == {'nen': 0, 'xh': 0, 'yt': 0, 'tn': 0, 'tong': 0, 'dn': 0, 'kpcd': 0, 'nghi14': True})
    kt('tháng đang chạy: ngày chưa tới không bị coi là nghỉ', not f([muc(10_000_000)], ngay(5), cl=20)['bh']['nghi14'])
    k = f([muc(10_000_000, bh=0), muc(12_000_000, '2026-11-11', 2, bh=0)], ngay(25))  # 10 công mức cũ + 15 công mức mới
    kt('tăng lương giữa tháng', [i['tien'] for i in k['luong']] == [4_000_000, 7_200_000] and k['tong'] == 11_200_000, k['luong'])
    k = f([muc(10_000_000, bh=0)], ngay(25, {3: ('du', 120), 8: ('nghi', 60), 20: ('le', 30)}))  # giờ 50.000: 150.000 + 100.000 + 75.000
    kt('làm thêm 150, 200, 300%', sorted(i['tien'] for i in k['them']) == [75_000, 100_000, 150_000] and k['t_them'] == 325_000 and k['chiu'] == 10_000_000, k['them'])
    k = f([muc(10_400_000, bh=0)], ngay(25, {3: ('du', 60)}), gio=230)
    kt('giờ tháng tính làm thêm không quá 208', k['them'][0]['gia_gio'] == 50_000, k['them'])
    pc = [{'ten': 'Ăn trưa', 'tien': 1_500_000, 'loai': 'an_ca', 'theo_cong': 1}, {'ten': 'Điện thoại', 'tien': 300_000, 'loai': 'chiu_thue', 'theo_cong': 0}, {'ten': 'Công tác phí', 'tien': 200_000, 'loai': 'mien_thue', 'theo_cong': 0}]
    k = f([muc(20_000_000, bh=0, pc=pc)], ngay(25))
    kt('phụ cấp: ăn trưa miễn thuế tới 1,2 triệu', (k['tong'], k['chiu']) == (22_000_000, 20_600_000), (k['tong'], k['chiu']))
    k = f([muc(20_000_000, bh=0, pc=pc)], ngay(20))
    kt('phụ cấp theo công giảm, cố định giữ', k['t_pc'] == 1_700_000, k['pc'])
    kh = [{'id': 1, 'loai': 'hoa_hong', 'ten': '', 'tien': 5_000_000}, {'id': 2, 'loai': 'cong_mien', 'ten': 'Trả lại phí', 'tien': 400_000}, {'id': 3, 'loai': 'tam_ung', 'ten': '', 'tien': 3_000_000}, {'id': 4, 'loai': 'tru', 'ten': 'Đồng phục', 'tien': 100_000}]
    k = f([muc(20_000_000)], ngay(25), kh=kh)  # chịu thuế 25tr - 2,1tr - 15,5tr = 7,4tr; thuế 370.000
    kt('hoa hồng có thuế, không vào bảo hiểm; tạm ứng trừ sau thuế', (k['bh']['tong'], k['thue'], k['tong'], k['thuc_linh']) == (2_100_000, 370_000, 25_400_000, 19_830_000), k)
    kt('trừ 10%', [f([muc(x, bh=0, thue='muoi_pt')], ngay(25))['thue'] for x in (4_999_999, 5_000_000, 8_000_000)] == [0, 500_000, 800_000])
    kt('cam kết không khấu trừ', f([muc(9_000_000, bh=0, thue='khong')], ngay(25))['thuc_linh'] == 9_000_000)
    kt('chưa có mức lương', f([], ngay(25)) is None and f([muc(1, '2026-12-01')], ngay(25)) is None)

    # ---------- 2. Quyền: gọi thẳng máy chủ ----------
    db = m.db()
    db.isolation_level = None
    ntk = m.nguoi('chu').post('/tt/api/nhan-su/luu', {'ten': 'Người kt', 'ten_dang_nhap': 'ketoan@thu.vn', 'vai_he_thong': 'ke_toan', 'mat_khau': m.mk})
    kt('Chủ tạo được tài khoản Kế toán', ntk[0] == 200, ntk)
    # Tài khoản mới đã tự có hồ sơ: chỉ đặt lại mã, phòng, ngày vào cho giống bộ mẫu
    db.execute("UPDATE nhan_vien SET ma='NV9',phong_id=(SELECT phong_id FROM nhan_vien WHERE ten='Người hr'),ngay_vao='2025-01-01' WHERE tai_khoan_id=?", (ntk[1]['id'],))
    v['kt'] = db.execute("SELECT id FROM nhan_vien WHERE ma='NV9'").fetchone()[0]
    ng = {t.split('@')[0]: m.nguoi(t) for t in ('chu', 'hr', 'gd', 'ketoan@thu.vn', 'tn', 'a', 'la')}
    chu, hr, gd, ktn, tn, a, la = ng.values()
    kt('HR không cấp được vai Kế toán', hr.post('/tt/api/nhan-su/luu', {'ten': 'X', 'ten_dang_nhap': 'xyz@thu.vn', 'vai_he_thong': 'ke_toan', 'mat_khau': m.mk})[0] == 403)
    kt('màn của Kế toán', ktn.get('/tt/api/toi')[1]['user']['quyen'] == ['tong-quan', 'van-phong', 'ban-do', 'trang-toi', 'yeu-cau', 'chon', 'muc-tieu', 'chat-nb', 'thong-bao', 'noi-chuyen', 'cham-cong', 'don-tu', 'bang-cong', 'thu-hang', 'bang-luong', 'ho-so-toi', 'phieu-luong'], ktn.get('/tt/api/toi')[1]['user']['quyen'])
    T, tr = '2026-11', {'thang': '2026-11'}
    CHO = {  # đường: vai được qua (mã khác 403)
        ('GET', 'thang?thang=2026-11'): 'chu hr gd ketoan', ('GET', f"nguoi?nv={v['a']}&thang=2026-11"): 'chu hr gd ketoan', ('GET', 'quy-dinh'): 'chu gd ketoan', ('GET', 'excel?thang=2026-11'): 'chu gd ketoan',
        ('POST', 'muc'): 'chu hr', ('POST', 'muc-bo'): 'chu hr', ('POST', 'khoan'): 'chu ketoan', ('POST', 'khoan-bo'): 'chu ketoan', ('POST', 'quy-dinh'): 'chu ketoan', ('POST', 'trinh'): 'chu ketoan',
        ('POST', 'tra-lai'): 'chu gd', ('POST', 'chot'): 'chu gd', ('POST', 'mo-chot'): 'chu gd', ('POST', 'tra'): 'chu ketoan'}
    for (ph, d), ai in CHO.items():
        co = [t for t, u in ng.items() if u.goi(ph, L + d, {} if ph == 'POST' else None)[0] != 403]
        kt(f'quyền {ph} {d}', co == [t for t in ng if t in ai.split()], co)
    kt('Kế toán: xem bảng công, không vào hồ sơ, tài khoản, nhật ký, chốt công', [ktn.get(d)[0] for d in ('/tt/api/ns/bang/thang?thang=2026-11', '/tt/api/ns/bang/excel?thang=2026-11', '/tt/api/tong-quan', '/tt/api/nhan-su', '/tt/api/nhat-ky', f"/tt/api/ns/ho-so?id={v['a']}")][:5] == [200, 200, 200, 403, 403] and ktn.post('/tt/api/ns/bang/chot', tr)[0] == 403)

    # ---------- 3. Mức lương ----------
    def dat(ai, nv, luong, tu='2026-01-01', **k):
        return ai.post(L + 'muc', {'nv': v[nv], 'tu': tu, 'luong': luong, 'pc': [], 'bh': True, 'luong_bh': 0, 'npt': 0, 'thue': 'luy_tien', **k})
    kt('HR không tự đặt lương mình', dat(hr, 'hr', 90_000_000)[0] == 403)
    for ten, b in (('âm', {'luong': -1}), ('0', {'luong': 0}), ('chữ', {'luong': '10'}), ('lẻ', {'luong': 1.5}), ('đúng sai', {'luong': True}), ('quá lớn', {'luong': 10 ** 12}), ('trước ngày vào', {'tu': '2024-12-31'}), ('ngày sai', {'tu': '2026-02-30'}), ('thuế lạ', {'thue': 'x'}), ('phụ thuộc', {'npt': -1}),
                   ('phụ cấp thiếu tiền', {'pc': [{'ten': 'A', 'tien': 0, 'loai': 'an_ca'}]}), ('phụ cấp lạ', {'pc': [{'ten': 'A', 'tien': 1, 'loai': 'z'}]}), ('phụ cấp trùng', {'pc': [{'ten': 'A', 'tien': 1, 'loai': 'an_ca'}, {'ten': 'a', 'tien': 2, 'loai': 'an_ca'}]})):
        r = dat(hr, 'a', **({'luong': 10_000_000} | b))
        kt('chặn mức lương ' + ten, r[0] == 400, r)
    m.gio('2026-12-03T09:00:00')
    AN = {'ten': 'Ăn trưa', 'tien': 780_000, 'loai': 'an_ca', 'theo_cong': True}
    for t, l in (('gd', 40_000_000), ('tn', 20_000_000), ('a', 10_000_000), ('b', 8_000_000), ('kt', 14_000_000)):
        kt('đặt mức ' + t, dat(hr, t, l, pc=[AN] if t == 'a' else [])[0] == 200)
    kt('Chủ đặt lương HR', dat(chu, 'hr', 15_000_000)[0] == 200)
    r = hr.get(L + 'thang?thang=2026-11')[1]
    kt('HR chỉ thấy mức lương, có cả người chưa nhập', r['chi_muc'] and r['tong'] == 8 and r['thieu'] == 2 and 'thuc_linh' not in json.dumps(r) and 'cong_tien' not in r, r)
    r = hr.get(f"{L}nguoi?nv={v['a']}&thang=2026-11")[1]
    kt('HR xem một người: không có dòng lương', r['dong'] is None and r['muc'][0]['luong'] == 10_000_000 and r['sua_muc'] and not r['sua_khoan'], r)

    # ---------- 4. Tháng 11: đủ công cho mọi người, b nghỉ một ngày ----------
    lam = [d for d in (dt.date(2026, 11, i).isoformat() for i in range(1, 31))]
    lich = {k: len([1]) for k in ()}
    bang = lambda: hr.get('/tt/api/ns/bang/thang?thang=2026-11&moi=100')[1]['ds']
    trong_ = {r['nv']['id']: r for r in bang()}
    ngay_lam = [d for d in lam if trong_[v['a']]['ngay'].get(d, {}).get('tt') not in ('nghi', 'le', None)]
    for t, i in v.items():
        if t in ('chu', 'la'):
            continue
        for d in ngay_lam:
            if t == 'b' and d == ngay_lam[4]:
                continue
            for loai, h in (('vao', '07:30'), ('ra', '18:30')):
                db.execute('INSERT INTO cham(nv_id,ngay,luc,loai,vp,tao) VALUES(?,?,?,?,1,?)', (i, d, f'{d}T{h}:00', loai, f'{d}T{h}:00'))
    tn_nv = {r['nv']['id']: r for r in bang()}
    chuan = tn_nv[v['a']]['chuan']
    kt('dữ liệu mẫu: a đủ công, b thiếu', tn_nv[v['a']]['tong']['luong'] == chuan and tn_nv[v['b']]['tong']['luong'] < chuan, (chuan, tn_nv[v['a']]['tong']))
    D = lambda ai=ktn, them='': ai.get(L + 'thang?thang=2026-11&moi=100' + them)[1]
    r = D()
    kt('hai người chưa có mức: báo, không trình được', len(r['viec']) == 2 and not r['duoc']['trinh'], r['viec'])
    kt('Chủ không nhận lương: hết báo, rời bảng lương', dat(chu, 'chu', 0, khong_nhan=True)[0] == 200 and v['chu'] not in [i['nv']['id'] for i in D()['ds']])
    kt('đặt lương c', dat(hr, 'c', 9_000_000, thue='muoi_pt', bh=False)[0] == 200)
    r = D()
    dong = {i['nv']['id']: i for i in r['ds']}
    kt('a: đủ công được đúng nguyên lương và phụ cấp', (dong[v['a']]['k']['t_luong'], dong[v['a']]['k']['t_pc'], dong[v['a']]['k']['thuc_linh']) == (10_000_000, 780_000, 9_730_000), dong[v['a']])
    b_cong = tn_nv[v['b']]['tong']['luong']
    kt('b: thiếu công trừ theo tỷ lệ', dong[v['b']]['k']['t_luong'] == int(8_000_000 * b_cong / chuan + .5), dong[v['b']])
    kt('c: trừ 10%', dong[v['c']]['k']['thue'] == 900_000 and dong[v['c']]['k']['thuc_linh'] == 8_100_000)
    kt('tổng bằng cộng từng dòng', r['cong_tien']['thuc_linh'] == sum(i['k']['thuc_linh'] for i in r['ds']) == r['tong_ct'])

    # ---------- 5. Khoản cộng trừ ----------
    kh = lambda ai, nv, loai, tien, ten='', t=T: ai.post(L + 'khoan', {'nv': v[nv], 'thang': t, 'loai': loai, 'tien': tien, 'ten': ten})
    kt('Kế toán không thêm khoản cho mình', kh(ktn, 'kt', 'thuong', 1)[0] == 403)
    kt('chặn khoản sai', [kh(ktn, *i)[0] for i in (('a', 'phat', 1), ('a', 'thuong', 0), ('a', 'thuong', -5), ('a', 'tru', 5), ('a', 'thuong', 5, '', '2027-01'), ('a', 'thuong', 5, '', '2024-05'))] == [400] * 6)
    ma, x = kh(ktn, 'a', 'hoa_hong', 3_000_000, 'Hoa hồng tháng 11')
    kt('hoa hồng vào thực lĩnh', ma == 200 and next(i for i in D()['ds'] if i['nv']['id'] == v['a'])['k']['thuc_linh'] == 12_730_000)
    kt('bỏ khoản của người khác không được', ktn.post(L + 'khoan-bo', {'nv': v['b'], 'id': x['id']})[0] == 404)
    ma, y = kh(ktn, 'b', 'tam_ung', 90_000_000)
    kt('trừ quá lương thì chặn', any('lớn hơn' in i['viec'] for i in D()['viec']))
    kt('bỏ khoản', ktn.post(L + 'khoan-bo', {'nv': v['b'], 'id': y['id']})[0] == 200 and not D()['viec'])

    # ---------- 6. Trình, duyệt, trả lại ----------
    trinh = lambda tong, ai=ktn: ai.post(L + 'trinh', {'thang': T, 'tong': tong})
    duyet = lambda tong, ai=gd: ai.post(L + 'chot', {'thang': T, 'tong': tong})
    kt('chưa chốt công thì chưa trình', trinh(D()['tong_ct'])[0] == 400)
    ma, r = hr.post('/tt/api/ns/bang/chot', {'thang': T, 'van_chot': True, 'ly_do': 'Kiểm thử'})
    kt('HR chốt công', ma == 200 and r['ok'], r)

    # ---------- Công đã chốt thì sửa ca không đổi lương chưa duyệt (YC-209) ----------
    db.execute('UPDATE nhan_vien SET ngay_vao=? WHERE id=?', (ngay_lam[3], v['c']))  # người vào giữa tháng: công chuẩn lấy trọn tháng theo ca
    so_luong = lambda: {i['nv']['id']: (i['k'] or {}).get('chuan') and (i['k']['chuan'], i['k']['gio_thang'] if 'gio_thang' in i['k'] else 0, i['k']['thuc_linh'], i['k']['t_them']) for i in D()['ds']}  # noqa: E731
    truoc_ca, lich_cu = so_luong(), db.execute('SELECT id,lich FROM ca').fetchall()
    for i, l_ in lich_cu:
        db.execute('UPDATE ca SET lich=? WHERE id=?', (json.dumps({k: o for k, o in json.loads(l_).items() if k in '123'}), i))
    kt('sửa ca sau khi chốt công: lương của mọi người giữ nguyên', so_luong() == truoc_ca and truoc_ca[v['c']][0] == chuan, (truoc_ca, so_luong()))
    chu.post('/tt/api/ns/bang/mo-chot', {'thang': T, 'ly_do': 'Đổi ca'})
    kt('mở chốt thì tính theo ca mới', so_luong()[v['c']][0] < chuan, so_luong())
    for i, l_ in lich_cu:
        db.execute('UPDATE ca SET lich=? WHERE id=?', (l_, i))
    hr.post('/tt/api/ns/bang/chot', {'thang': T, 'van_chot': True, 'ly_do': 'Kiểm thử'})
    db.execute("UPDATE nhan_vien SET ngay_vao='2025-01-01' WHERE id=?", (v['c'],))
    r = D()
    S1 = r['tong_ct']
    kt('Kế toán được trình, Giám đốc chưa duyệt được', r['duoc']['trinh'] and not r['duoc']['chot'] and not D(gd)['duoc']['chot'] and D(chu)['duoc']['chot'])
    kt('duyệt khi chưa trình', duyet(S1)[0] == 400)
    kt('trình số cũ bị chặn', trinh(S1 - 1)[0] == 409)
    kt('trình', trinh(S1)[0] == 200 and gd.get('/tt/api/ns/dem')[1]['luong'] == 1 and ktn.get('/tt/api/ns/dem')[1]['luong'] == 0 and D(gd)['duoc']['chot'])
    kt('trả lại cần lý do', gd.post(L + 'tra-lai', {'thang': T, 'ly_do': ''})[0] == 400)
    kt('trả lại', gd.post(L + 'tra-lai', {'thang': T, 'ly_do': 'Thiếu thưởng'})[0] == 200 and D()['trinh']['tra_lai'] == 'Thiếu thưởng' and not D(gd)['duoc']['chot'] and duyet(S1)[0] == 400 and gd.get('/tt/api/ns/dem')[1]['luong'] == 0)
    trinh(S1)
    kh(ktn, 'tn', 'thuong', 1_000_000)
    S2 = D()['tong_ct']
    kt('sửa sau khi trình: phải trình lại', D(gd)['trinh']['lech'] and not D(gd)['duoc']['chot'] and duyet(S1)[0] == 409 and duyet(S2)[0] == 400)
    trinh(S2)
    kt('nhân viên chưa thấy phiếu trước khi duyệt', a.get(L + 'toi')[1] == {'thang': [], 'phieu': None}, a.get(L + 'toi'))
    r = cung_luc(lambda: duyet(S2), lambda: duyet(S2, chu))
    kt('hai người duyệt cùng lúc: đúng một', sorted(i[0] for i in r) == [200, 409], r)

    # ---------- 7. Sau khi duyệt ----------
    truoc = D()
    kt('khóa: khoản, mức lương, mức đóng', [kh(ktn, 'a', 'thuong', 5)[0], dat(hr, 'a', 1, '2026-11-15')[0], ktn.post(L + 'quy-dinh', {'thang': T, 'qd': {'xh': 9}})[0], ktn.post(L + 'khoan-bo', {'nv': v['a'], 'id': x['id']})[0]] == [400] * 4)
    kt('không mở chốt công khi lương đã duyệt', chu.post('/tt/api/ns/bang/mo-chot', {'thang': T, 'ly_do': 'thử xem'})[0] == 400)
    kt('đổi lương từ tháng 12 không đụng tháng 11', dat(hr, 'a', 12_000_000, '2026-12-01')[0] == 200 and ktn.post(L + 'quy-dinh', {'thang': '2026-12', 'qd': {'ban_than': 16_000_000}})[1] == {'doi': 1} and D() == truoc)
    kt('mức đóng mới chỉ từ tháng 12', [ktn.get(L + 'quy-dinh?thang=' + t)[1]['qd']['ban_than'] for t in ('2026-11', '2026-12', '2027-03')] == [15_500_000, 16_000_000, 16_000_000])
    kt('mức đóng sai', [ktn.post(L + 'quy-dinh', {'thang': '2026-12', 'qd': q})[0] for q in ({'xh': 101}, {'la': 1}, {'tl_le': 200}, {'xh': '8'}, [])] == [400] * 5)
    r = a.get(L + 'toi')[1]
    kt('a thấy đúng phiếu của mình', r['phieu']['dong']['nv']['id'] == v['a'] and r['phieu']['dong']['k']['thuc_linh'] == 12_730_000 and len(r['thang']) == 1 and 'Người b' not in json.dumps(r, ensure_ascii=False))
    kt('a không xem được tháng chưa duyệt, la không có hồ sơ', a.get(L + 'toi?thang=2026-12')[0] == 404 and la.get(L + 'toi')[0] == 404)
    kt('ngày trả', [ktn.post(L + 'tra', {'thang': T, 'ngay': d})[0] for d in ('2026-12-04', '2026-12-02')] == [400, 200] and a.get(L + 'toi')[1]['phieu']['tra'] == '2026-12-02')
    ma, data = ktn.get(L + 'excel?thang=2026-11')
    bg = doc_xlsx(data)
    cot = bg[0].index('Thực lĩnh')
    kt('Excel đọc được, dòng cộng khớp', ma == 200 and bg[-1][1] == 'Tổng cộng' and bg[-1][cot] == S2 == sum(i[cot] for i in bg[1:-1]) and {len(i) for i in bg} == {26}, bg[-1])
    kt('mở lại cần lý do, Kế toán không mở được', gd.post(L + 'mo-chot', {'thang': T, 'ly_do': ''})[0] == 400 and ktn.post(L + 'mo-chot', {'thang': T, 'ly_do': 'abc'})[0] == 403)
    kt('Giám đốc mở lại: phiếu ẩn, bản cũ còn', gd.post(L + 'mo-chot', {'thang': T, 'ly_do': 'Tính lại thưởng'})[0] == 200 and a.get(L + 'toi')[1]['phieu'] is None and db.execute('SELECT COUNT(*) FROM luong_chot_cu').fetchone()[0] == 1 and D()['tong_ct'] == S2)
    trinh(S2)
    kt('mở chốt công thì bỏ bản trình', chu.post('/tt/api/ns/bang/mo-chot', {'thang': T, 'ly_do': 'thử xem'})[0] == 200 and D()['trinh'] is None)

    # ---------- Số để vẽ đầu bảng lương ----------
    r = D()
    kt('chi phí theo phòng cộng lại bằng cả công ty, mỗi người một lần', sum(p['chi_phi'] for p in r['theo_phong']) == r['cong_tien']['chi_phi'] and sum(p['nguoi'] for p in r['theo_phong']) == r['co_luong'], r['theo_phong'])
    kt('dải tiền chi đi đâu cộng lại bằng tổng chi phí', sum(r['cong_tien'][k_] for k_ in ('thuc_linh', 'bh', 'thue', 'tam_ung', 'tru', 'bh_dn')) == r['cong_tien']['chi_phi'], r['cong_tien'])
    kt('nhân sự, nhân viên không nhận số tiền để vẽ', not {'theo_phong', 'truoc', 'cong_tien', 'co_luong'} & set(hr.get(L + 'thang?thang=' + T)[1]) and a.get(L + 'thang?thang=' + T)[0] == 403)
    db.execute('INSERT INTO luong_chot(thang,luc,boi,du_lieu) VALUES(?,?,1,?)', ('2026-10', 'x', json.dumps({'nv': [{'nv': {'phong_id': 1}, 'k': {'thuc_linh': 5}}, {'nv': {'phong_id': 2}, 'k': {'thuc_linh': 7}}, {'nv': {'phong_id': 2}, 'k': None}]})))
    kt('tháng trước: chỉ tháng đã duyệt, theo phòng đúng phần phòng đó', D()['truoc'] == [{'thang': '2026-10', 'thuc_linh': 12, 'nguoi': 2}] and ktn.get(L + f'thang?thang={T}&phong=1')[1]['truoc'] == [{'thang': '2026-10', 'thuc_linh': 5, 'nguoi': 1}], D()['truoc'])
    db.execute("DELETE FROM luong_chot WHERE thang='2026-10'")

    # ---------- 8. Vào giữa tháng, tháng đang chạy, nhật ký ----------
    giua = ngay_lam[len(ngay_lam) // 2]
    db.execute('UPDATE nhan_vien SET ngay_vao=? WHERE id=?', (giua, v['c']))
    db.execute('UPDATE muc_luong SET tu=? WHERE nv_id=?', (giua, v['c']))
    k = next(i for i in D()['ds'] if i['nv']['id'] == v['c'])['k']
    kt('vào giữa tháng: chia cho công chuẩn cả tháng, không phải công từ lúc vào', k['chuan'] == chuan and k['cong'] < chuan and k['t_luong'] == int(9_000_000 * k['cong'] / chuan + .5), k)
    r = ktn.get(L + 'thang?moi=100')[1]
    kt('tháng này tạm tính, chưa báo nghỉ 14 ngày', r['thang'] == '2026-12' and not r['cong_chot'] and not any('14 ngày' in c for i in r['ds'] for c in i['canh_bao']), r['ds'][0])
    kt('tháng sau chưa mở', ktn.get(L + 'thang?thang=2027-01')[0] == 400)
    nk = json.dumps(chu.get('/tt/api/nhat-ky')[1], ensure_ascii=False)
    kt('nhật ký có ghi việc lương, không có số tiền lương', 'Duyệt bảng lương' in nk and 'Trình bảng lương' in nk and not any(s in nk for s in ('10000000', '10.000.000', '3000000', '3.000.000', str(S2), '40000000')))
