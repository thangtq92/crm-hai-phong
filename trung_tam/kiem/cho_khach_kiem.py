"""Kiểm khách nhắn chưa ai trả lời: 5 phút báo người trong ca, 15 phút báo trưởng nhóm, gộp một tin, ngoài giờ tính từ đầu ca sau, tự hết khi đã trả lời, số bỏ sót theo ca. Dữ liệu bịa. Chạy: python trung_tam/kiem/cho_khach_kiem.py"""
import datetime as dt
import json
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, Nguoi  # noqa: E402
from ns_du_an import May360  # noqa: E402

T, NGAY = '/tt/api/', '2026-12-22'  # thứ Ba, ca Hành chính có nghỉ trưa
I = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}
A, B, C, TN = (900 + I[t] for t in ('a', 'b', 'c', 'tn'))

with May360(0) as m:
    kt = m.kt
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import cho_khach as K
    from trung_tam import ns_nen as N
    from trung_tam import thong_bao as TB
    from trung_tam import tin_du_an as D
    da = dict(m.crm('SELECT ma,id FROM du_an'))
    m.crm('DELETE FROM thanh_vien')
    for t in ('tn', 'a', 'b', 'c'):
        m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,1)', I[t], da['mot'], 900 + I[t])
    m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,1)', I['la'], da['hai'], 908)
    NHAN = {'cho_tra_loi': [A, B, C, TN], 'cho_lau': [TN], 'cho_ca': [TN], 'cho_truc': [A, B, C]}
    m.crm("INSERT OR REPLACE INTO tb_du_an VALUES('mot','{}',?)", json.dumps(NHAN))
    d = m.db()
    # a, b làm ca Hành chính; c làm ca Tối 13:00 đến 22:30, chồng giờ với buổi chiều
    d.execute("INSERT INTO ca(ten,lich) VALUES('Tối',?)", (json.dumps({str(i): {'vao': '13:00', 'ra': '22:30', 'cong': 1} for i in range(1, 8)}),))
    toi = d.execute('SELECT MAX(id) FROM ca').fetchone()[0]
    hc = N.lich_ngay(N.lich_ca()[1], NGAY)
    d.execute('UPDATE nhan_vien SET ca_id=? WHERE id=?', (toi, m.nv['c'])); d.commit()
    vao, tan = hc['vao'], hc['ra']
    gio = lambda s, ngay=NGAY: f'{ngay}T{s}:00'  # noqa: E731
    lui = lambda s, p: (dt.datetime.fromisoformat(gio(s)) - dt.timedelta(minutes=p)).isoformat()  # noqa: E731
    ng = D._nguoi('mot')

    def tin(luc, *ds, het=()):
        kq = K.tin({'sale': [A, B, C], 'truong': [TN], 'het': list(het), 'ds': [list(i) for i in ds]}, ng, dt.datetime.fromisoformat(luc))
        return {(t['khoa'], u): t for t in kq for u in t['ai']}
    kt('chưa tới 5 phút thì chưa báo ai', tin(gio('10:00'), ('h1', lui('10:00', 4), None)) == {})
    r = tin(gio('10:00'), ('h1', lui('10:00', 6), None))
    kt('quá 5 phút, chưa ai phụ trách: mọi người đang trong ca, không báo người chưa tới ca, chưa báo trưởng nhóm', set(r) == {('cho5', A), ('cho5', B)} and '6 phút' in r['cho5', A]['nd'], r)
    r = tin(gio('10:00'), ('h1', lui('10:00', 6), A), ('h2', lui('10:00', 9), A), ('h3', lui('10:00', 7), B))
    kt('có người phụ trách thì chỉ báo người đó, gom nhiều khách một tin', set(r) == {('cho5', A), ('cho5', B)} and len(r['cho5', A]['ids']) == 2 and r['cho5', A]['tieu'].startswith('2 khách') and 'toi=1' in r['cho5', A]['duong'], r)
    r = tin(gio('10:00'), ('h1', lui('10:00', 6), C))
    kt('người phụ trách ngoài ca, không ai khác xem được khách đó: báo trưởng nhóm', set(r) == {('cho5', TN)}, r)
    kt('người trong ca xem được khách cả đội thì báo người đó', set(tin(gio('10:00'), ('h1', lui('10:00', 6), C), het=[B])) == {('cho5', B)})
    r = tin(gio('10:00'), ('h1', lui('10:00', 16), None), ('h2', lui('10:00', 6), None))
    kt('quá 15 phút: thêm trưởng nhóm, đúng số khách quá 15 phút', set(r) == {('cho5', A), ('cho5', B), ('cho15', TN)} and len(r['cho15', TN]['ids']) == 1 and len(r['cho5', A]['ids']) == 2 and '1 khách chưa có ai nhận' in r['cho15', TN]['nd'], r)
    kt('bấm tin thì mở đúng khách chưa trả lời, bỏ khách đã bấm Xong', all('loc=cho&' in t['duong'] for t in r.values()), r)
    dem = (dt.datetime.fromisoformat(gio(vao)) + dt.timedelta(minutes=3)).isoformat()
    kt('nhắn lúc đêm: vào ca 3 phút chưa báo', tin(dem, ('h1', '2026-12-21T23:50:00', None)) == {})
    dem = (dt.datetime.fromisoformat(gio(vao)) + dt.timedelta(minutes=6)).isoformat()
    r = tin(dem, ('h1', '2026-12-21T23:50:00', None))
    kt('vào ca 6 phút thì báo 6 phút, không cộng giờ đêm', ('cho5', A) in r and '6 phút' in r['cho5', A]['nd'] and ('cho15', TN) not in r, r)
    kt('ngoài giờ làm thì không báo ai', tin(gio('23:30'), ('h1', gio('15:00'), None)) == {})
    r = tin(gio('21:30'), ('h1', lui('21:30', 20), None))
    kt('ca tối vẫn báo: người ca tối và trưởng nhóm', set(r) == {('cho5', C), ('cho15', TN)}, r)

    # ---------- Qua chuông ----------
    def nhan(luc, *ds, chi_cho=False, su_kien=()):
        m.gio(luc)
        kq = {'moc': {'nk': 9}, 'tin': [], 'su_kien': list(su_kien), 'dau_ngay': [], 'nhan': NHAN, 'hong': [], 'cho': {'sale': [A, B, C], 'truong': [TN], 'het': [], 'ds': [list(i) for i in ds]}}
        K.them(kq, ng, chi_cho)
        D.nhan('mot', 'Dự án Một', kq, chi_cho)
    song = lambda: sorted(m.crm("SELECT tai_khoan_id,loai,tieu FROM tb_tin WHERE doc='' AND loai IN('cho_tra_loi','cho_lau')"))  # noqa: E731
    tong = lambda: m.crm("SELECT COUNT(*) FROM tb_tin WHERE loai IN('cho_tra_loi','cho_lau')")[0][0]  # noqa: E731
    nhan(gio('10:00'), ('h1', lui('10:00', 6), A))
    nhan(gio('10:01'), ('h1', lui('10:00', 6), A))
    kt('hỏi lại mỗi phút vẫn một tin', [x[0] for x in song()] == [I['a']] and tong() == 1, song())
    nhan(gio('10:10'), ('h1', lui('10:00', 6), A))
    kt('quá 15 phút trưởng nhóm có tin, người phụ trách không bị báo thêm dòng', [x[0] for x in song()] == [I['tn'], I['a']] and tong() == 2, song())
    nhan(gio('10:11'))
    kt('trả lời rồi thì tin tự hết', song() == [] and not m.crm('SELECT 1 FROM tb_theo'))
    m.crm("UPDATE tb_du_an SET moc='{\"nk\":1}'")
    nhan(gio('21:30'), ('h1', lui('21:30', 8), None), chi_cho=True, su_kien=[{'loai': 'khach_moi', 'ai': [A], 'n': 1, 'nhieu': '{n} khách', 'nd': '', 'duong': '', 'nut': ''}])
    kt('ca tối ngoài giờ hỏi thường ngày: chỉ báo khách chờ, mốc và tin khác để sáng', [x[0] for x in song()] == [I['c']] and m.crm("SELECT moc FROM tb_du_an WHERE ma='mot'")[0][0] == '{"nk":1}' and not m.crm("SELECT 1 FROM tb_tin WHERE loai='khach_moi'"), song())
    m.gio(gio('23:00'))
    kt('hết ca mà còn tin thì hỏi thêm một lượt để dọn', K.con_ca('mot'))
    nhan(gio('23:00'), ('h1', lui('21:30', 8), None), chi_cho=True)
    kt('hết ca thì tin hết, sau đó thôi hỏi', song() == [] and not K.con_ca('mot'), song())
    loai = lambda u: {i['loai'] for d in m.nguoi(u).get(T + 'tb/cach')[1]['du_an'] for i in d['ds']}  # noqa: E731
    kt('Cách nhận có loại mới cho đúng người', {'cho_tra_loi', 'cho_ca'} <= loai('tn') and 'cho_ca' not in loai('a'), (loai('tn'), loai('a')))

    # ---------- Theo ca ----------
    LUOT = [('x1', gio('10:00'), gio('10:02'), ''), ('x1', gio('10:30'), gio('10:34'), ''), ('x2', gio('10:00'), gio('10:20'), ''), ('x3', gio('10:00'), '', gio('10:03')),
            ('x4', '2026-12-21T23:50:00', gio('09:30'), ''), ('x5', gio('20:00'), '', ''), ('x6', gio('20:00'), gio('20:06'), ''), ('x7', '2026-12-21T23:50:00', gio('06:00'), ''), ('x8', gio('22:50'), '', '')]
    goi = []

    def gia(ma, method, duong, **k):
        goi.append(duong)
        return {'ds': [list(i) for i in LUOT]}
    K.du_an.goi, K.du_an.dang_chay = gia, lambda ma: True
    s = K.theo_ca('mot', NGAY, dt.datetime.fromisoformat(gio('22:36')))
    ca = {c['ten']: c for c in s['ca']}
    kt('khách ban đêm tính vào ca sáng hôm sau; trả lời từ trước ca, nhắn sau ca thì không tính', ca['Hành chính']['khach'] == 4 and ca['Tối']['khach'] == 2 and s['tong']['khach'] == 6, s)
    kt('bỏ sót là chờ quá 15 phút, kể cả sau đó mới trả lời', (ca['Hành chính']['sot'], ca['Tối']['sot'], ca['Tối']['con'], ca['Tối']['qua']) == (2, 1, 1, 2), s)
    kt('phút tới lần trả lời đầu là mức giữa, chỉ tính lượt có trả lời', ca['Tối']['phut'] == 6 and ca['Hành chính']['phut'] == 12, s)
    ok_ = lambda: m.crm("SELECT tai_khoan_id,tieu,nd FROM tb_tin WHERE loai='cho_ca' ORDER BY 1")  # noqa: E731
    m.gio(gio('22:34')); K.cuoi_ngay()
    kt('ca cuối chưa xong thì chưa tổng kết', not ok_())
    m.gio(gio('22:36')); K.cuoi_ngay(); K._da_gui.clear(); K.cuoi_ngay()
    r = ok_()
    kt('tổng kết một tin cho trưởng nhóm và Chủ hệ thống, có số từng ca, mở lại máy không gửi đôi', [x[0] for x in r] == [I['chu'], I['tn']] and 'bỏ sót 3 khách' in r[0][1] and 'Hành chính: bỏ sót 2 trên 4 khách' in r[0][2] and 'Tối: bỏ sót 1' in r[0][2], r)
    m.gio('2026-12-23T22:36:00'); LUOT[:] = []; K.cuoi_ngay()
    kt('ngày không có khách nhắn thì không gửi', len(ok_()) == 2)
    d.execute("INSERT INTO ngay_le VALUES('2026-12-24','Lễ')"); d.commit()
    m.gio('2026-12-24T23:00:00'); n = len(goi); K.cuoi_ngay()
    kt('ngày lễ không ai đi làm thì không hỏi dự án', len(goi) == n)

    # ---------- Quyền ----------
    m.gio(gio('10:00'))
    L = T + 'cho-khach?ma=mot'
    kt('chưa đăng nhập, sale, người dự án khác, người ngoài đều không xem được', (Nguoi(m.cong).get(L)[0], *(m.nguoi(t).get(L)[0] for t in ('a', 'la', 'gd'))) == (401, 403, 403, 403))
    tn = m.nguoi('tn')
    kt('dự án lạ, ngày lạ, quá 60 ngày bị từ chối', [tn.get(u)[0] for u in (T + 'cho-khach?ma=xx', L + '&ngay=abc', L + '&ngay=2026-01-01', L + '&ngay=2026-12-30')] == [404, 400, 400, 400])
    kt('mọi loại tin mới đều khai trong thông báo', {'cho_tra_loi', 'cho_lau', 'cho_ca'} <= set(TB.LOAI))
