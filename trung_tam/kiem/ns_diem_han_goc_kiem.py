"""Kiểm điểm nhân sự tính việc dự án Dịch vụ theo hạn gốc từ tháng 01/2027; tháng trước giữ cách cũ; hạn gốc đi từ dự án thật sang phiếu, kể cả phiếu có từ trước.
Chạy: python -X utf8 -B trung_tam/kiem/ns_diem_han_goc_kiem.py"""
import datetime as dt
import os
import sqlite3
import time

from ns_chung import May

D = '/tt/api/ns/diem'


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


with May(0) as m:
    kt, nv = m.kt, m.nv
    chu, tn, a = (m.nguoi(t) for t in ('chu', 'tn', 'a'))
    I = {t: n.get('/tt/api/toi')[1]['user']['id'] for t, n in (('chu', chu), ('tn', tn), ('a', a))}
    db = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    co = 'han_goc' in {r['name'] for r in db.execute('PRAGMA table_info(giao_viec)')}

    def viec(han, goc, nop, da=1):
        i = db.execute("INSERT INTO giao_viec(ten,giao,ai,han,tt,tao,xong_luc,da_id,hm_id) VALUES('v',?,?,?,?,'x',?,?,?)", (I['tn'], I['a'], han, 3 if nop else 1, nop, da or None, 900 if da else None)).lastrowid
        if nop:
            db.execute("INSERT INTO giao_viec_buoc(viec_id,ai,viec,luc) VALUES(?,?,'gui',?)", (i, I['a'], nop))
        if co and goc:
            db.execute('UPDATE giao_viec SET han_goc=? WHERE id=?', (goc, i))

    def chu_(t):
        r = chu.get(f'{D}?thang={t}')[1]
        return next(x['tc']['hieu_qua']['chu'] for x in r['ds'] if x['nv']['id'] == nv['a'])
    # ---------- Tháng nào theo luật nào ----------
    for _ in range(3):
        viec('2026-12-20', '2026-12-10', '2026-12-18T10:00:00')
    m.gio('2026-12-28T09:00:00')
    kt('tháng 12/2026: giữ cách cũ, theo hạn đang ghi', chu_('2026-12').startswith('3/3'), chu_('2026-12'))
    for h, g, n in (('2027-01-20', '2027-01-10', '2027-01-18T10:00:00'), ('2027-01-20', '2027-01-10', '2027-01-09T10:00:00'), ('2027-01-15', '', '2027-01-15T10:00:00'), ('2027-02-10', '2027-01-25', ''), ('2027-01-12', '2026-12-30', '2027-01-11T10:00:00')):
        viec(h, g, n)
    viec('2027-01-14', '', '2027-01-14T08:00:00', da=0)
    m.gio('2027-01-28T09:00:00')
    kt('tháng 01/2027: lùi hạn rồi mới nộp là trễ, nộp trước hạn gốc là đúng; việc lùi sang tháng sau vẫn tính ở tháng của hạn gốc', chu_('2027-01').startswith('4/6'), chu_('2027-01'))
    kt('tháng 12/2026 không đổi sau khi có luật mới', chu_('2026-12').startswith('3/3'), chu_('2026-12'))
    viec('2027-02-05', '', '2027-02-04T08:00:00')
    viec('2027-02-06', '', '2027-02-04T08:00:00')
    viec('2027-02-07', '2027-02-02', '2027-02-04T08:00:00')
    m.gio('2027-02-20T09:00:00')
    kt('việc hạn gốc tháng 01 không bị đếm lần hai ở tháng 02', chu_('2027-02').startswith('2/3'), chu_('2027-02'))
    db.execute('UPDATE giao_viec SET bo=1')

    # ---------- Hạn gốc đi từ dự án sang phiếu ----------
    r = chu.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': 'khach-a', 'ten': 'Dự án A', 'khach': 'Khách A', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': I['chu'], 'giai_doan': [{'ten': 'Nền', 'tu': ng(-9), 'den': ng(60)}],
                                       'hang_muc': [{'ten': 'Hồ sơ', 'gd': 0, 'nhom': 'Video', 'han': ng(3)}], 'cau_cam': [], 'nguoi': [{'id': I['tn'], 'vai': 'pho_ql'}, {'id': I['a'], 'vai': 'nv'}]})
    kt('tạo dự án', r[0] == 200, r)
    P = '/khach-a/api/'
    hid = chu.get(P + 'dv/hm')[1]['ds'][0]['id']
    N = {n['name']: n['id'] for n in chu.get(P + 'nhan_vien')[1]['ds']}

    def luu(**k):
        h = tn.get(P + f'dv/hm/mot?id={hid}')[1]
        h = h.get('hm') or h
        return tn.post(P + 'dv/hm', {**{x: h.get(x) for x in ('id', 'ten', 'gd_id', 'nhom', 'mo_ta', 'xong_khi', 'link', 'lam_id', 'duyet_id', 'tu', 'han', 'updated')}, 'khach_duyet': False, **k})

    def phieu(dung, lau=5):
        for _ in range(lau * 10):
            v = [dict(r) for r in db.execute("SELECT * FROM giao_viec WHERE ten='Hồ sơ' AND bo=0")]
            if len(v) == 1 and dung(v[0]):
                break
            time.sleep(.1)
        return v
    luu(lam_id=N['Người a'], duyet_id=N['Người tn'], xong_khi='Có bản PDF')
    v = phieu(lambda v: v['han'] == ng(3))
    kt('chưa lùi thì phiếu không có hạn gốc', len(v) == 1 and v[0].get('han_goc') == '', v)
    kt('lùi hạn ở dự án', luu(han=ng(9), ly_do_han='Chờ số liệu')[0] == 200)
    v = phieu(lambda v: v['han'] == ng(9))
    kt('phiếu có cả hạn mới và hạn gốc', v[0]['han'] == ng(9) and v[0].get('han_goc') == ng(3), v)
    if co:  # dữ liệu như ngay sau khi lên bản: phiếu cũ chưa có hạn gốc, chưa từng đọc lại
        db.execute("UPDATE giao_viec SET han_goc=''")
        db.execute('UPDATE dv_dong SET goc=0')
        so = lambda: [db.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in ('giao_viec', 'giao_viec_buoc', 'tb_tin')]  # noqa: E731
        cu = so()
        tn.post('/tt/api/viec/buoc', {'id': v[0]['id'], 'viec': 'duyet'})
        luu(mo_ta='Ghi thêm')
        v = phieu(lambda v: v['han_goc'] == ng(3))
        kt('phiếu có từ trước tự lấy được hạn gốc', v[0]['han_goc'] == ng(3) and db.execute('SELECT goc FROM dv_dong').fetchone()[0] == 1, v)
        kt('đọc lại từ đầu không sinh phiếu, chuông trùng', so()[0] == cu[0] and so()[2] == cu[2] and so()[1] <= cu[1] + 1, (cu, so()))
