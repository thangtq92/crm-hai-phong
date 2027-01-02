"""Kiểm các lần sửa phần công, lương không làm đổi tiền và phép của ai. Bảng CU là số do bản 14.8 (a84b7eea) tính ra từ đúng dữ liệu dựng dưới đây.
Chạy: python -X utf8 -B trung_tam/kiem/ns_giu_so_kiem.py        HP_IN_SO=<tệp>: ghi đủ mọi số ra tệp, để so hai bản mã với nhau
Cố ý không dựng ba trường hợp đang chờ chủ dự án chọn cách tính: lễ trùng ngày nghỉ có làm thêm, đổi sang ca không nghỉ trưa, đơn phép năm trước bị tính lại."""
import json
import os

from ns_chung import May

L, T = '/tt/api/ns/luong/', '2027-02'
COT = ('cong', 'chuan', 't_luong', 't_pc', 't_them', 't_khoan', 'thue', 'thuc_linh', 'chi_phi')
CU = {  # mỗi dòng: COT, bảo hiểm, phép đã dùng, phép còn
    'trọn tháng': {
        'a': [12.0, 24, 4995000, 0, 0, 0, 0, 4995000, 4995000, 0, 0, 11.0],
        'b': [12.0, 24, 3885000, 0, 0, 0, 0, 3885000, 3885000, 0, 0, 1.0],
        'c': [7.0, 24, 2590000, 0, 0, 0, 0, 2590000, 2590000, 0, 0, 12.0],
        'chu': [24.0, 24, 20200000, 0, 0, 0, 0, 20200000, 20200000, 0, 0, 12.0],
        'gd': [24.0, 24, 41350000, 1720000, 2402511, 0, 1082825, 40047936, 55189761, 4341750, 0, 12.0],
        'hr': [24.0, 24, 15010000, 0, 0, 7654321, 358216, 20182649, 22664321, 0, 6.0, 6.0],
        'tn': [23.0, 24, 11268750, 0, 0, 0, 0, 11268750, 11268750, 0, 0.5, 11.5],
    },
    'giữa tháng': {
        'a': [0, 24, 0, 0, 0, 0, 0, 0, 0, 0, 0, 11.0],
        'b': [9.0, 24, 2913750, 0, 0, 0, 0, 2913750, 2913750, 0, 0, 1.0],
        'c': [7.0, 24, 2590000, 0, 0, 0, 0, 1657600, 4676800, 932400, 0, 12.0],
        'chu': [8.0, 24, 6733333, 0, 0, 0, 0, 6733333, 6733333, 0, 0, 12.0],
        'gd': [9.0, 24, 15506250, 863750, 2402511, 0, 0, 14430761, 28489761, 4341750, 0, 12.0],
        'hr': [9.0, 24, 5628750, 0, 0, 7654321, 0, 11159615, 13283071, 0, 6.0, 6.0],
        'tn': [8.0, 24, 3370000, 0, 0, 0, 0, 3370000, 3370000, 0, 0.5, 11.5],
    },
}

with May(0) as m:
    v, kt, chu = m.nv, m.kt, m.nguoi('chu')
    db = m.db()
    db.isolation_level = None
    lam = [f'{T}-{i:02}' for i in range(1, 29) if i % 7]  # tháng 2/2027: ngày 7, 14, 21, 28 là Chủ nhật, còn lại 24 công

    def cham(nv, ds, vao='08:30', ra='17:30'):
        db.executemany("INSERT INTO cham(nv_id,ngay,luc,loai,nguon,vp,tao) VALUES(?,?,?,?,'web',1,'x')", [(v[nv], d, f'{d}T{g}:00', loai) for d in ds for loai, g in (('vao', vao), ('ra', ra)) if g])

    def don(nv, loai, tu, den='', buoi='', phut=0, so=0, tt='duyet'):
        db.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,phut,so_ngay,trang_thai,tao) VALUES(?,?,?,?,?,?,?,?,'x')", (v[nv], loai, f'{T}-{tu}', f'{T}-{den or tu}', buoi, phut, so, tt))

    def muc(nv, luong, tu='2025-01-01', **k):
        r = chu.post(L + 'muc', {'nv': v[nv], 'tu': tu, 'luong': luong, 'pc': [], 'bh': False, 'luong_bh': 0, 'npt': 0, 'thue': 'khong', **k})
        kt(f'đặt mức {nv} từ {tu}', r[0] == 200, r)

    m.gio('2027-03-03T09:00:00')
    db.execute("INSERT INTO ngay_le VALUES(?,'Lễ thử')", (T + '-08',))
    # gd: bảo hiểm, người phụ thuộc, thuế theo bậc, phụ cấp, ba mức làm thêm
    muc('gd', 41_350_000, bh=True, npt=1, thue='luy_tien', pc=[{'ten': 'Ăn trưa', 'tien': 1_370_000, 'loai': 'an_ca', 'theo_cong': True}, {'ten': 'Điện thoại', 'tien': 350_000, 'loai': 'chiu_thue', 'theo_cong': False}])
    cham('gd', [d for d in lam if d[8:] != '08'])
    for tu, phut in (('03', 95), ('14', 130), ('08', 75)):
        don('gd', 'them_gio', tu, phut=phut)
    # tn: tăng lương giữa tháng, nghỉ phép nửa buổi, một ngày thiếu giờ ra
    muc('tn', 10_110_000), muc('tn', 13_270_000, T + '-15')
    cham('tn', [d for d in lam if d[8:] not in ('02', '03', '08')]), cham('tn', [T + '-02'], vao='13:30'), cham('tn', [T + '-03'], ra='')
    don('tn', 'phep', '02', buoi='sang', so=.5)
    # a: vào giữa tháng, trừ 10%
    db.execute('UPDATE nhan_vien SET ngay_vao=? WHERE id=?', (T + '-15', v['a']))
    muc('a', 9_990_000, T + '-15', thue='muoi_pt'), cham('a', [d for d in lam if d >= T + '-15'])
    # b: nghỉ việc giữa tháng, còn phép. c: không lương từ 14 ngày, có đóng bảo hiểm, có đơn phép đang chờ
    db.execute('UPDATE nhan_vien SET nghi_viec=1,ngay_nghi=? WHERE id=?', (T + '-13', v['b']))
    muc('b', 7_770_000), cham('b', [d for d in lam if d <= T + '-13' and d[8:] != '08'])
    muc('c', 8_880_000, bh=True, thue='luy_tien'), cham('c', lam[:6])
    don('c', 'khong_luong', '09', '27', so=17), don('c', 'phep', '08', so=0, tt='cho')
    # hr: nghỉ phép nhiều ngày, hoa hồng, tạm ứng. chu: không phải chấm công
    muc('hr', 15_010_000, thue='luy_tien'), cham('hr', lam[5:])
    don('hr', 'phep', '01', '06', so=6)
    for loai, tien in (('hoa_hong', 7_654_321), ('tam_ung', 2_000_000), ('tru', 123_456)):
        r = chu.post(L + 'khoan', {'nv': v['hr'], 'thang': T, 'loai': loai, 'tien': tien, 'ten': 'Khoản thử'})
        kt('thêm khoản ' + loai, r[0] == 200, r)
    muc('chu', 20_200_000)

    het = {}

    def chup(ten):
        ma, d = chu.get(f'{L}thang?thang={T}&moi=100')
        phep = {r['nv']['id']: {k: r[k] for k in ('quyen', 'sua', 'dung', 'cho', 'con', 'tich')} for r in chu.get('/tt/api/ns/phep?nam=2027&moi=100')[1]['ds']}
        cong = {r['nv']['id']: r for r in chu.get(f'/tt/api/ns/bang/thang?thang={T}&moi=100')[1]['ds']}
        gon = {}
        for t, i in sorted(v.items()):
            k = chu.get(f'{L}nguoi?thang={T}&nv={i}')[1]['dong']['k']
            for x in k['them']:
                x.pop('luong', None)  # phần mới thêm để phiếu ghi đúng phép nhân
            het[f'{ten} {t}'] = {'k': k, 'phep': phep[i], 'tong': cong[i]['tong'], 'chuan': cong[i]['chuan'], 'hut': cong[i]['hut']}
            gon[t] = [*(k[c] for c in COT), k['bh']['tong'], phep[i]['dung'], phep[i]['con']]
        kt(f'{ten}: tổng đầu bảng bằng cộng từng người', ma == 200 and d['tong_ct'] == sum(g[7] for g in gon.values()), (d['tong_ct'], gon))
        for t, g in gon.items():
            cu = CU['giữa tháng' if ten == 'giữa tháng' else 'trọn tháng'][t]  # chốt, đổi ca sau khi chốt, duyệt: tiền và phép đứng yên
            kt(f'{ten}: lương, phép của {t} bằng đúng bản 14.8', cu == g, (cu, g))
        return gon

    in_ra = {'chưa chốt': chup('chưa chốt')}
    m.gio(T + '-10T11:00:00')
    in_ra['giữa tháng'] = chup('giữa tháng')
    m.gio('2027-03-03T09:00:00')
    r = chu.post('/tt/api/ns/bang/chot', {'thang': T, 'van_chot': True, 'ly_do': 'Bài kiểm'})
    kt('chốt công', r[0] == 200 and r[1]['ok'], r)
    in_ra['đã chốt'] = chup('đã chốt')
    lich = json.loads(db.execute('SELECT lich FROM ca').fetchone()[0])
    db.execute('UPDATE ca SET lich=?', (json.dumps({k: o | {'vao': '07:00'} for k, o in lich.items() if k != '6'}),))
    in_ra['chốt rồi đổi ca'] = chup('chốt rồi đổi ca')
    tong = chu.get(f'{L}thang?thang={T}')[1]['tong_ct']
    kt('trình', chu.post(L + 'trinh', {'thang': T, 'tong': tong})[0] == 200)
    r = m.nguoi('gd').post(L + 'chot', {'thang': T, 'tong': tong})
    kt('duyệt', r[0] == 200, r)
    in_ra['đã duyệt'] = chup('đã duyệt')
    if os.environ.get('HP_IN_SO'):
        with open(os.environ['HP_IN_SO'], 'w', encoding='utf-8') as f:
            json.dump({'gon': in_ra, 'het': het}, f, ensure_ascii=False, sort_keys=True, indent=1)
    db.close()
