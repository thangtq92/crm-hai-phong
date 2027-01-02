"""Kiểm bỏ giờ bấm nhầm (G-04), phép chuẩn theo năm (G-05), tìm nhật ký có giới hạn ngày (G-09), báo đúng người quản lý (G-11, G-12), tin sau khi chốt điểm (G-13), tải Excel công và lương có nhật ký (G-17). Dữ liệu dựng trong kho tạm.
Chạy: python -X utf8 -B trung_tam/kiem/ns_cong_sua_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import urllib.parse

os.environ['HP_TB_NHIP'] = '3600'
from ns_chung import May  # noqa: E402

B, P, DIEM = '/tt/api/ns/bang/', '/tt/api/ns/phep', '/tt/api/ns/diem'

with May(0) as m:
    kt, nv = m.kt, m.nv
    db = m.db()
    db.isolation_level = None
    crm = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    chu, hr, gd, tn, a, b = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b'))
    tin = lambda u: [(i['tieu'], i.get('nd') or '') for i in u.get('/tt/api/tb')[1]['ds']]  # noqa: E731
    co_tin = lambda u, chu_: any(chu_ in t for t, _ in tin(u))  # noqa: E731

    def cham(ten, ngay, **gio):
        for loai, g in gio.items():
            db.execute("INSERT INTO cham(nv_id,ngay,luc,loai,nguon,tao) VALUES(?,?,?,?,'web',?)", (nv[ten], ngay, f'{ngay}T{g}:00', loai, ngay))

    # ---------- G-04: bấm Bắt đầu nhầm ----------
    D = '2026-12-21'
    cham('a', D, vao='10:00')
    o = lambda ngay=D: hr.get(f"{B}o?nv={nv['a']}&ngay={ngay}")[1]  # noqa: E731
    bo = lambda u, ngay=D, **k: u.post(B + 'sua', {'nv': nv['a'], 'ngay': ngay, 'bo_gio': True, 'ly_do': 'Bấm nhầm ngày nghỉ', **k})  # noqa: E731
    moc = o()['moc']
    kt('trước khi bỏ: ngày thiếu giờ', o()['kq']['tt'] == 'thieu')
    kt('bỏ giờ phải có lý do', bo(tn, ly_do='')[0] == 400)
    kt('chính mình, người ngoài quyền không bỏ được', [bo(a)[0], bo(b)[0] in (403, 404)] == [403, True])
    kt('gửi kèm giờ mới, giá trị lạ: từ chối', [bo(tn, vao='08:00')[0], bo(tn, bo_gio='co')[0]] == [400] * 2 and o()['kq']['vao'] == '10:00')
    s, r = bo(tn, moc=moc)
    kt('quản lý bỏ giờ: ngày hết thiếu giờ', s == 200 and r['kq']['tt'] == 'vang' and not r['kq']['vao'], r)
    dong = [dict(i) for i in db.execute('SELECT * FROM cham WHERE nv_id=? AND ngay=? ORDER BY id', (nv['a'], D))]
    kt('dòng đã bấm còn nguyên, đánh dấu đã bỏ', dong[0]['luc'].endswith('10:00:00') and dong[0]['bo'] == 1 and all(i['bo'] for i in dong), dong)
    c = o()['cham']
    kt('màn có ai bỏ, lý do', any(i['loai'] == 'bo' and i['boi'] == 'Người tn' and i['ly_do'] == 'Bấm nhầm ngày nghỉ' for i in c), c)
    kt('đang mở ô cũ thì phải tải lại', bo(tn, moc=moc)[0] == 409)
    kt('không còn giờ thì báo', bo(tn)[0] == 400)
    kt('có nhật ký', 'bỏ giờ' in json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False).lower())
    HOM = '2026-12-22'
    cham('a', HOM, vao='08:00')
    db.execute("INSERT INTO tam_dung(nv_id,ngay,tu) VALUES(?,?,?)", (nv['a'], HOM, HOM + 'T08:10:00'))
    kt('bỏ giờ hôm nay, kể cả đang tạm dừng', bo(tn, HOM)[0] == 200)
    s, r = a.post('/tt/api/ns/cong/cham', {'loai': 'vao'})
    kt('bỏ xong bấm Bắt đầu lại được, không còn đang tạm dừng', s == 200 and r['moi'] and r['vao'][11:16] == '08:30' and not r['dung'], r)
    kt('sửa giờ như cũ vẫn chạy', tn.post(B + 'sua', {'nv': nv['a'], 'ngay': D, 'vao': '08:00', 'ra': '17:30', 'ly_do': 'Quên bấm'})[0] == 200 and o()['kq']['tt'] == 'du')

    # ---------- Công của tháng 12 cho phần chốt điểm ----------
    for i in range(1, 22):
        ng = f'2026-12-{i:02}'
        if dt.date.fromisoformat(ng).isoweekday() < 7 and i not in (7, 8, 21):
            for t in ('a', 'b', 'tn'):
                cham(t, ng, vao='08:00', ra='17:30')

    # ---------- G-11: giải trình báo trưởng phòng khi không khai quản lý ----------
    def lo(ten, ngay):
        return db.execute("INSERT INTO diem_danh(nv_id,ngay,goi,het,tt) VALUES(?,?,?,?,'lo') RETURNING id", (nv[ten], ngay, ngay + 'T09:00:00', ngay + 'T09:10:00')).fetchone()[0]
    db.execute('UPDATE nhan_vien SET quan_ly_id=NULL WHERE id=?', (nv['a'],))
    kt('gửi giải trình', a.post('/tt/api/ns/dd/giai-trinh', {'id': lo('a', D), 'nd': 'Đang họp với khách'})[0] == 200)
    kt('trưởng phòng nhận tin, Nhân sự không phải nhận thay', co_tin(tn, 'giải trình lỡ điểm danh') and not co_tin(hr, 'giải trình lỡ điểm danh'), (tin(tn), tin(hr)))
    db.execute('UPDATE nhan_vien SET quan_ly_id=? WHERE id=?', (nv['tn'], nv['a']))

    # ---------- G-12: quản lý đã khóa tài khoản hoặc nghỉ việc ----------
    hoi = lambda u, t='2026-12': u.post(DIEM + '/hoi', {'thang': t, 'nd': 'Xin xem lại mục chuyên cần'})[0]  # noqa: E731
    crm.execute('UPDATE tai_khoan SET hoat_dong=0 WHERE id=4')
    kt('tài khoản quản lý đã khóa: tin lên người trên', hoi(a) == 200 and co_tin(gd, 'Người a đề nghị xem lại'), tin(gd))
    crm.execute('UPDATE tai_khoan SET hoat_dong=1 WHERE id=4')
    db.execute("UPDATE nhan_vien SET nghi_viec=1,ngay_nghi='2026-12-20' WHERE id=?", (nv['tn'],))
    kt('quản lý đã nghỉ việc: tin lên người trên', hoi(b) == 200 and co_tin(gd, 'Người b đề nghị xem lại'), tin(gd))
    crm.execute('UPDATE tai_khoan SET hoat_dong=0 WHERE id=3')
    db.execute('UPDATE nhan_vien SET quan_ly_id=NULL WHERE id=?', (nv['gd'],))
    kt('không còn ai phía trên: về Chủ hệ thống', hoi(b) == 200 and co_tin(chu, 'Người b đề nghị xem lại'), tin(chu))
    crm.execute('UPDATE tai_khoan SET hoat_dong=1 WHERE id=3')
    db.execute("UPDATE nhan_vien SET nghi_viec=0,ngay_nghi='' WHERE id=?", (nv['tn'],))
    db.execute('UPDATE nhan_vien SET quan_ly_id=? WHERE id=?', (nv['chu'], nv['gd']))

    # ---------- G-13: đề nghị sau khi chốt điểm ----------
    hoi(a)
    nd = lambda: next((n for t, n in tin(tn) if 'Người a đề nghị xem lại' in t), '')  # noqa: E731
    kt('chưa chốt: bảo quản lý chỉnh nếu đúng', 'chỉnh nếu đúng' in nd(), nd())
    for i in range(4):  # đủ dữ liệu để có người xếp hạng
        for ai in (5, 6):
            v = crm.execute("INSERT INTO giao_viec(ten,giao,ai,han,tt,tao,xong_luc) VALUES('Việc thử',4,?,?,3,?,?) RETURNING id", (ai, f'2026-12-1{i}', f'2026-12-1{i}T08:00:00', f'2026-12-1{i}T11:00:00')).fetchone()[0]
            for ma, g in (('gui', 10), ('duyet', 11)):
                crm.execute('INSERT INTO giao_viec_buoc(viec_id,ai,viec,luc) VALUES(?,?,?,?)', (v, ai, ma, f'2026-12-1{i}T{g}:00:00'))
    m.gio('2027-01-05T09:30:00')
    s = chu.post(DIEM + '/chot', {'thang': '2026-12'})
    kt('chốt điểm', s[0] == 200, s)
    hoi(a)
    kt('đã chốt: tin nói phải mở chốt mới sửa được', 'mở chốt' in nd() and 'chỉnh nếu đúng' not in nd(), nd())

    # ---------- G-05: phép chuẩn theo năm ----------
    q = lambda nam, ten='c': next(r for r in hr.get(f'{P}?nam={nam}&moi=100')[1]['ds'] if r['nv']['id'] == nv[ten])['quyen']  # noqa: E731
    chuan = lambda so, tn_=5: hr.post(P, {'viec': 'chuan', 'phep_nam': so, 'tham_nien': tn_})[0]  # noqa: E731
    kt('đầu 2027: cả hai năm đều 12', (q(2026), q(2027)) == (12, 12))
    kt('đổi mức chung trong 2027', chuan(14) == 200 and q(2027) == 14, q(2027))
    kt('năm 2026 giữ 12 ngày', q(2026) == 12, q(2026))
    r26, r27 = (hr.get(f'{P}?nam={i}')[1] for i in (2026, 2027))
    kt('màn ghi đúng mức của từng năm', (r26['cai']['phep_nam'], r27['cai']['phep_nam'], r26.get('cai_nay', {}).get('phep_nam')) == (12, 14, 14), (r26['cai'], r27['cai']))
    kt('đổi lần hai cùng năm: thay mức 2027, không đụng 2026', chuan(15) == 200 and (q(2026), q(2027), q(2028)) == (12, 15, 15), (q(2026), q(2027), q(2028)))
    m.gio('2028-01-05T09:30:00')
    kt('năm sau đổi tiếp: 2026, 2027 giữ nguyên', chuan(16, 1) == 200 and (q(2026), q(2027)) == (12, 15) and q(2028) == 16 + 3, (q(2026), q(2027), q(2028)))
    kt('mức riêng vẫn đè lên mức chung', hr.post(P, {'viec': 'rieng', 'nv_id': nv['c'], 'phep_nam': 20})[0] == 200 and q(2028) == 20)

    # ---------- G-09: tìm trong Nhật ký ----------
    nay = dt.date.today()
    cu = (nay - dt.timedelta(200)).isoformat()
    crm.execute("INSERT INTO nhat_ky(tai_khoan_id,viec,chi_tiet,luc) VALUES(1,'Việc rất cũ','',?)", (cu + 'T08:00:00',))
    tim = lambda them='', chu_='việc rất cũ': chu.get('/tt/api/nhat-ky?' + (f'q={urllib.parse.quote(chu_)}' if chu_ else '') + them)[1]  # noqa: E731
    r = tim()
    kt('tìm không chọn ngày: chỉ 90 ngày gần nhất, nói rõ từ ngày nào', r['tong'] == 0 and r.get('tim_tu') == (nay - dt.timedelta(90)).isoformat(), (r['tong'], r.get('tim_tu')))
    kt('chọn ngày thì tìm đúng khoảng đã chọn', (r := tim(f'&tu={cu}'))['tong'] == 1 and r.get('tim_tu') == '', r)
    kt('chỉ chọn đến ngày: 90 ngày trước ngày đó', (r := tim(f'&den={cu}'))['tong'] == 1 and r.get('tim_tu') == (nay - dt.timedelta(290)).isoformat(), r.get('tim_tu'))
    kt('ngày nhỏ nhất, ngày sai không làm hỏng máy chủ', [chu.get(f'/tt/api/nhat-ky?q=a&den={i}')[0] for i in ('0001-01-01', 'x')] == [200, 400])
    kt('không tìm chữ thì xem hết như cũ', (r := tim(chu_=''))['tong'] == crm.execute('SELECT COUNT(*) FROM nhat_ky').fetchone()[0] and r.get('tim_tu') == '', r.get('tim_tu'))

    # ---------- G-17: tải Excel bảng lương, bảng công ----------
    db.execute("INSERT INTO muc_luong(nv_id,tu,luong,tao) VALUES(?,'2026-01-01',12345678,'x')", (nv['a'],))
    tai = lambda: [tuple(i) for i in crm.execute("SELECT tai_khoan_id,viec,chi_tiet,luc FROM nhat_ky WHERE viec LIKE 'Tải %' ORDER BY id")]  # noqa: E731
    phong = db.execute("SELECT id FROM phong WHERE ten='Sale'").fetchone()[0]
    LG = '/tt/api/ns/luong/excel?thang=2026-12'
    kt('người không có quyền tải: bị chặn, không có dòng nhật ký', [a.get(LG)[0], a.get(B + 'excel?thang=2026-12')[0], hr.get(LG)[0]] == [403] * 3 and not tai(), tai())
    kt('tải hỏng vì tháng sai: không ghi là đã tải', gd.get('/tt/api/ns/luong/excel?thang=x')[0] == 400 and not tai())
    kt('tải được cả bốn tệp', [gd.get(LG)[0], gd.get(f'{LG}&phong={phong}')[0], hr.get(B + 'excel?thang=2026-12')[0], gd.get(f'{B}excel?thang=2026-12&phong={phong}&tim={urllib.parse.quote("Người a")}')[0]] == [200] * 4)
    r = tai()
    kt('mỗi lần tải một dòng: ai, loại bảng, tháng, giờ', [(i[0], i[1]) for i in r] == [(3, 'Tải bảng lương'), (3, 'Tải bảng lương'), (2, 'Tải bảng công'), (3, 'Tải bảng công')] and all('12/2026' in i[2] and len(i[3]) == 19 for i in r), r)
    kt('ghi phòng đã lọc', len(r) == 4 and ['Sale' in i[2] for i in r] == [False, True, False, True], r)
    kt('nhật ký không có tên nhân viên, chữ đang tìm, số lương', r and not any(c_ in i[2] for i in r for c_ in ('Người', '12345678', '12.345.678')), r)
