"""Mục đang chia cho khách mà tự về nội bộ: người chia lại được có đúng một dòng chuông, chia lại thì dòng đó tự hết. Bật cho khách xem tiền qua Trung tâm phải xác nhận số đã đổi.
Chạy với lõi thật, dữ liệu dựng. python -X utf8 -B trung_tam/kiem/chia_lai_kiem.py"""
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['HP_TB_NHIP'] = '1'
from ns_chung import May  # noqa: E402

with May(8791) as m:
    kt = m.kt
    chu, tn, a, b = (m.nguoi(t) for t in ('chu', 'tn', 'a', 'b'))
    I = {t: n.get('/tt/api/toi')[1]['user']['id'] for t, n in (('chu', chu), ('tn', tn), ('a', a), ('b', b))}
    r = chu.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': 'khach-a', 'ten': 'Dự án thử', 'khach': 'Khách A', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': I['tn'], 'giai_doan': [], 'hang_muc': [], 'cau_cam': [],
                                       'nguoi': [{'id': I['a'], 'vai': 'cmo'}, {'id': I['b'], 'vai': 'nv'}]})
    kt('tạo dự án', r[0] == 200, r)
    TT = os.path.join(m.tam, 'trung-tam', 'trung-tam.db')

    def dong():
        """Các dòng chuông chia lại: [(tài khoản, đường mở, đã đọc chưa)]"""
        d = sqlite3.connect(TT if os.path.exists(TT) else os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=20)
        try:
            return d.execute("SELECT tai_khoan_id,duong,doc<>'' FROM tb_tin WHERE gop LIKE 'khach-a:dv_chia:%' ORDER BY id").fetchall()
        finally:
            d.close()

    def cho(dk, giay=15):
        het = time.time() + giay
        while time.time() < het and not dk(dong()):
            time.sleep(.3)
        return dong()

    def goi(n, duong, **k):
        r = n.post('/khach-a/api/dv/' + duong, k)
        assert r[0] == 200, (duong, r)
        return r[1]
    def chia(loai, i, c=True):
        r = tn.get(f'/khach-a/api/dv/{loai}/mot?id={i}')[1]
        goi(tn, 'hd/chia', loai=loai, id=i, chia=c, dau_ban=r.get('dau_ban'))
    hd = goi(tn, 'hd', loai='hd', ten='Hợp đồng thử', tien=1000000, tu='2026-12-01', den='2027-12-01')['id']
    dk = goi(tn, 'dk', hd_id=hd, ten='Điều khoản thử', nd='Chữ cũ')['id']
    for loai, i in (('hd', hd), ('dk', dk)):
        chia(loai, i)
    for n in range(3):
        goi(a, 'dk', id=dk, ten='Điều khoản thử', nd=f'Chữ mới {n}')
        if n == 0:
            cho(lambda d: d)
    time.sleep(3)  # đủ vài nhịp hỏi để lộ dòng thừa, nếu có
    d, dung = dong(), (I['tn'], f'/khach-a/#hop-dong?dk={dk}', 0)
    kt('sửa ba lần: quản lý có đúng một dòng chưa đọc, mở đúng điều khoản; người sửa và nhân viên không có dòng nào', d == [dung], d)
    chia('dk', dk)
    d = cho(lambda d: all(x[2] for x in d))
    kt('chia lại thì dòng đó tự thành đã đọc', d == [(*dung[:2], 1)], d)
    goi(a, 'dk', id=dk, ten='Điều khoản thử', nd='Sửa đợt sau')
    d = cho(lambda d: len(d) > 1)
    kt('lần sau lại về nội bộ thì báo lại, vẫn chỉ một dòng chưa đọc', d == [(*dung[:2], 1), dung], d)

    # ---------- Bật cho khách xem tiền ----------
    r = tn.post('/khach-a/api/dv/phoi/dt', {'ten': 'Khách quyết thử', 'vai': 'quyet'})
    dt = next(p['id'] for p in tn.get('/khach-a/api/dv/phoi/nguoi')[1]['khach'])
    goi(tn, 'hd', id=hd, ten='Hợp đồng thử', tien=2000000, tu='2026-12-01', den='2027-12-01')
    xem = lambda n=tn: n.get(f'/tt/api/doi-tac?da=khach-a&dt={dt}')[1]  # noqa: E731
    bat = lambda **k: tn.post('/tt/api/doi-tac/tien', {'da': 'khach-a', 'dt': dt, 'bat': True, **k})  # noqa: E731
    d = xem()
    kt('màn nhận danh sách hợp đồng đã đổi số', [v['khoa'] for v in d.get('tien_doi', ())] == [f'hd{hd}'] and d['tien'] is False, d)
    kt('người không được quản lý cổng không nhận danh sách', 'tien_doi' not in xem(a), xem(a))
    r = bat()
    kt('chưa xác nhận thì không bật, báo rõ', r[0] == 409 and 'Hợp đồng thử' in r[1].get('loi', '') and xem()['tien'] is False, r)
    cu = d['tien_doi'][0]
    kt('hộp nêu đúng giá trị khách sắp thấy', cu.get('tien') == 2000000 and isinstance(cu.get('dau_ban'), int), cu)
    goi(a, 'hd', id=hd, ten='Hợp đồng thử', tu='2026-12-01', den='2027-12-01', link='https://example.com/ban-ky')
    goi(tn, 'hd', id=hd, ten='Hợp đồng thử', tien=99000000, tu='2026-12-01', den='2027-12-01', link='https://example.com/ban-ky')
    r = bat(xac_nhan={cu['khoa']: cu.get('dau_ban')})
    d = xem()
    kt('số đổi tiếp sau lúc mở hộp: 409, không bật, mở lại thấy số mới', r[0] == 409 and d['tien'] is False and [v.get('tien') for v in d['tien_doi']] == [99000000], (r, d))
    r = bat(xac_nhan={v['khoa']: v.get('dau_ban') for v in d['tien_doi']})
    kt('xác nhận đủ thì bật', r[1] == {'tien': True} and xem()['tien'] is True and xem()['tien_doi'] == [], r)
