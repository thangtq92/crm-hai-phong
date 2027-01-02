"""Kiểm G-01 (làm thêm ngày lễ trùng ngày nghỉ tuần: chờ kế toán xác nhận rồi mới đổi mức) và G-02 (Giám đốc không duyệt nhầm bảng lương đã đổi). Dữ liệu dựng trong kho tạm.
Chạy: python -X utf8 -B trung_tam/kiem/ns_luong_le_kiem.py"""
import json
import os
import sqlite3

from ns_chung import May

L, B = '/tt/api/ns/luong/', '/tt/api/ns/bang/'
CU, T = '2026-10', '2026-11'  # CU: tháng đã duyệt lương trước khi xác nhận; T: tháng chưa duyệt
CN_CU, CN, HAI = '2026-10-11', '2026-11-22', '2026-11-23'  # hai Chủ nhật và một thứ Hai, đều khai là ngày lễ

with May(0) as m:
    kt, nv = m.kt, m.nv
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    c.execute("UPDATE tai_khoan SET vai_he_thong='ke_toan' WHERE id=7")
    c.commit()
    db = m.db()
    db.isolation_level = None
    chu, hr, gd, a, ktn = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'a', 'c'))

    def muc(ten, luong, **k):
        return chu.post(L + 'muc', {'nv': nv[ten], 'tu': '2026-01-01', 'luong': luong, 'pc': [], 'bh': False, 'npt': 0, 'thue': 'khong', **k})[0]
    kt('đặt mức lương', [muc(t, 20_000_000 if t == 'a' else 10_000_000) for t in ('hr', 'gd', 'tn', 'a', 'b', 'c')] + [muc('chu', 0, khong_nhan=True)] == [200] * 7)
    for i in (CN_CU, CN, HAI):
        kt('khai ngày lễ ' + i, hr.post('/tt/api/ns/le', {'viec': 'them', 'ngay': i, 'ten': 'Lễ thử'})[0] == 200)
        db.execute("INSERT INTO don(nv_id,loai,tu,den,phut,trang_thai,tao) VALUES(?,'them_gio',?,?,120,'duyet','x')", (nv['a'], i, i))

    def them(t, ten='a'):
        """{hệ số: tiền} làm thêm của một người trong tháng"""
        return {x['he_so']: x['tien'] for x in ktn.get(f'{L}nguoi?nv={nv[ten]}&thang={t}')[1]['dong']['k']['them']}
    bang = lambda ai=ktn, t=T: ai.get(f'{L}thang?thang={t}&moi=100')[1]  # noqa: E731
    gui = lambda ai, duong, **k: ai.post(L + duong, {'thang': T, 'tong': bang()['tong_ct'], **k})  # noqa: E731
    chot_cong = lambda t: hr.post(B + 'chot', {'thang': t, 'van_chot': True, 'ly_do': 'Kiểm thử'})[1]['ok']  # noqa: E731

    # ---------- Tháng bắt đầu áp dụng: người xác nhận chọn ----------
    xt = lambda **k: ktn.post(L + 'le-nghi', {'xac_nhan': True, **k})  # noqa: E731
    o = ktn.get(f'{L}quy-dinh?thang={T}')[1]['le_nghi']
    kt('chưa duyệt lương tháng nào: chọn sẵn tháng đang chạy, không phải 01/2026', (o.get('ap_tu'), o.get('som_nhat'), o.get('muon_nhat')) == ('2026-12', '2026-01', '2027-12'), o)
    kt('không gửi tháng thì áp dụng từ tháng đang chạy, các tháng trước giữ nguyên', xt()[1] == {'doi': 1, 'tu': '2026-12'} and set(them(T)) == {200, 300}, them(T))
    ktn.post(L + 'le-nghi', {'xac_nhan': False})
    kt('tháng sai dạng, sớm hơn mốc, xa quá một năm đều bị chặn', [xt(tu=i)[0] for i in ('2026-13', 'x', 5, '2025-12', '2028-01')] == [400] * 5)
    kt('chọn tháng nào thì từ đúng tháng đó', xt(tu=T)[1] == {'doi': 1, 'tu': T} and set(them(T)) == {300} and set(them(CU)) == {200}, (them(T), them(CU)))
    ktn.post(L + 'le-nghi', {'xac_nhan': False})

    # ---------- G-01: chưa xác nhận thì giữ cách cũ ----------
    x = them(T)
    kt('chưa xác nhận: lễ Chủ nhật 200%, lễ thứ Hai 300%', set(x) == {200, 300} and abs(x[300] - x[200] * 1.5) <= 1, x)
    kt('bảng lương nhắc người có làm thêm ngày đó', any('chờ kế toán xác nhận' in i.lower() for r in bang()['ds'] if r['nv']['id'] == nv['a'] for i in r['canh_bao']))
    kt('chốt công, duyệt lương tháng cũ', chot_cong(CU) and chu.post(L + 'chot', {'thang': CU, 'tong': bang(t=CU)['tong_ct']})[0] == 200)
    cu = db.execute('SELECT du_lieu FROM luong_chot WHERE thang=?', (CU,)).fetchone()[0]
    o = ktn.get(f'{L}quy-dinh?thang={T}')[1].get('le_nghi') or {}
    kt('màn có trạng thái Chờ xác nhận và tháng sẽ áp dụng', o.get('xac_nhan') is False and (o.get('som_nhat'), o.get('ap_tu')) == (T, '2026-12'), o)
    r = xt(tu=CU)
    kt('không chọn được tháng đã duyệt lương, câu báo nêu tháng sớm nhất', r[0] == 400 and '11/2026' in r[1]['loi'], r)
    xn = lambda ai, v=True: ai.post(L + 'le-nghi', {'xac_nhan': v, 'tu': T})  # noqa: E731
    kt('chỉ Kế toán và Chủ xác nhận được', [xn(i)[0] for i in (hr, gd, a)] == [403] * 3 and them(T) == x)
    kt('giá trị lạ bị chặn', [xn(ktn, v)[0] for v in ('co', 1, None)] == [400] * 3)
    kt('không đi vòng qua đường sửa mức đóng', ktn.post(L + 'quy-dinh', {'thang': T, 'qd': {'le_trung_nghi': 1}})[0] == 400)

    # ---------- G-01: xác nhận ----------
    kt('Kế toán xác nhận', xn(ktn)[0] == 200)
    y = them(T)
    kt('xác nhận rồi: cả hai ngày 300%', set(y) == {300} and abs(y[300] - 2 * x[300]) <= 1, (x, y))
    kt('tháng đã duyệt lương không đổi một chữ', db.execute('SELECT du_lieu FROM luong_chot WHERE thang=?', (CU,)).fetchone()[0] == cu and set(them(CU)) == {200}, them(CU))
    o = ktn.get(f'{L}quy-dinh?thang={T}')[1].get('le_nghi') or {}
    kt('ghi ai xác nhận, lúc nào, từ tháng nào', (o.get('xac_nhan'), o.get('boi'), o.get('tu')) == (True, 'Người c', T) and str(o.get('luc')).startswith('2026-12-22'), o)
    kt('bấm lại không đổi gì', xn(ktn)[1] == {'doi': 0} and len(db.execute("SELECT 1 FROM sqlite_master WHERE name='luat_luong'").fetchall()) == 1 and db.execute('SELECT COUNT(*) FROM luat_luong').fetchone()[0] == 1)
    nk = json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False)
    kt('nhật ký một dòng xác nhận', nk.count('"Xác nhận mức làm thêm ngày lễ trùng ngày nghỉ') == 3 and 'từ tháng 11/2026' in nk)  # hai lần ở phần chọn tháng, một lần ở đây
    kt('mức lấy từ số đang khai, không viết cứng', ktn.post(L + 'quy-dinh', {'thang': T, 'qd': {'tl_le': 350}})[1] == {'doi': 1} and set(them(T)) == {350}, them(T))
    ktn.post(L + 'quy-dinh', {'thang': T, 'qd': {'tl_le': 300}})
    kt('mở lại tháng đã duyệt thì vẫn theo luật cũ của tháng đó', gd.post(L + 'mo-chot', {'thang': CU, 'ly_do': 'Thử'})[0] == 200 and set(them(CU)) == {200}, them(CU))
    kt('bỏ xác nhận khi chưa duyệt tháng nào theo mức mới', xn(ktn, False)[0] == 200 and them(T) == x and xn(ktn)[0] == 200)
    kt('xác nhận lúc tháng cũ đang mở lại: tháng từng duyệt vẫn giữ mức cũ', set(them(CU)) == {200} and set(them(T)) == {300}, (them(CU), them(T)))
    kt('duyệt lại tháng cũ', chu.post(L + 'chot', {'thang': CU, 'tong': bang(t=CU)['tong_ct']})[0] == 200)

    # ---------- G-02: đổi từng người sau khi trình ----------
    def khoan(ten, tien):
        return ktn.post(L + 'khoan', {'nv': nv[ten], 'thang': T, 'loai': 'thuong', 'tien': tien, 'ten': 'Thưởng thử'})[1]['id']
    bo = lambda ten, i: ktn.post(L + 'khoan-bo', {'nv': nv[ten], 'id': i})[0]  # noqa: E731
    i = khoan('a', 500_000)
    kt('chốt công tháng sẽ trình', chot_cong(T))
    tong, dau = bang()['tong_ct'], bang(gd).get('dau')
    kt('trình', gui(ktn, 'trinh')[0] == 200 and bang(gd)['duoc']['chot'] and not bang(gd)['trinh']['lech'])
    bo('a', i)
    i = khoan('a', 500_000)
    kt('bỏ rồi nhập lại đúng khoản đó: nội dung như cũ, không bắt trình lại', not bang(gd)['trinh']['lech'] and bang(gd)['duoc']['chot'])
    bo('a', i)
    j = khoan('b', 500_000)
    r = bang(gd)
    kt('chuyển khoản sang người khác: tổng không đổi', r['tong_ct'] == tong, (r['tong_ct'], tong))
    kt('màn báo bảng đã đổi, nêu đúng hai người', r['trinh']['lech'] and sorted(r['trinh'].get('doi') or []) == ['Người a', 'Người b'] and not r['duoc']['chot'], r['trinh'])
    kt('Giám đốc không duyệt được', gui(gd, 'chot')[0] == 400)
    kt('Kế toán được trình lại', bang()['duoc']['trinh'] and gui(ktn, 'trinh')[0] == 200)
    kt('Giám đốc đang mở bảng cũ: phải tải lại dù tổng bằng nhau', dau and gui(gd, 'chot', dau=dau)[0] == 409)
    if 'dau' in {x[1] for x in db.execute('PRAGMA table_info(luong_trinh)')}:
        db.execute("UPDATE luong_trinh SET dau=''")
        r = bang(gd)
        kt('bảng trình từ bản CRM cũ chưa có dấu: phải trình lại, nói rõ lý do', r['trinh']['lech'] and r['trinh']['chua_dau'] and not r['duoc']['chot'] and gui(gd, 'chot')[0] == 400, r['trinh'])
        db.execute("UPDATE luong_trinh SET dau='hỏng{'")
        kt('dấu hỏng: coi như chưa có dấu, không sập', bang(gd)['trinh']['lech'] and gui(gd, 'chot')[0] == 400)
        kt('trình lại', gui(ktn, 'trinh')[0] == 200)
    kt('đúng bảng đã trình thì duyệt được', gui(gd, 'chot', dau=bang(gd).get('dau'))[0] == 200)
    kt('đã duyệt tháng dùng mức mới thì không bỏ xác nhận được', xn(ktn, False)[0] == 400 and set(them(T)) == {300})
