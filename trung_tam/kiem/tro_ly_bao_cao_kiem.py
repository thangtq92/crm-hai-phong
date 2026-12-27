"""Kiểm Báo cáo cuối ngày và ô Trợ lý ở Văn phòng: quyền, phạm vi từng quản lý, người nghỉ, không gửi đôi, không lộ tên việc, không đổi dữ liệu việc. Dữ liệu bịa. Chạy: python trung_tam/kiem/tro_ly_bao_cao_kiem.py"""
import json
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, Nguoi  # noqa: E402
from ns_du_an import May360  # noqa: E402

T, NGAY = '/tt/api/', '2026-12-22'
I = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}
KIN = 'Gọi chị Hoa 0912345678'  # tên việc có lẫn tên khách, số điện thoại: không được lọt vào tin

with May360(0) as m:
    kt, A = m.kt, T + 'tro-ly'
    chu, gd, a = (m.nguoi(t) for t in ('chu', 'gd', 'a'))
    kt('chưa đăng nhập, không đủ vai, chưa bật đều bị chặn', (Nguoi(m.cong).get(A)[0], a.get(A)[0], gd.get(A)[0], chu.get(A)[0]) == (401, 403, 403, 403))
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import su_dung
    from trung_tam import tro_ly_bao_cao as B

    # Dự án Một: quản lý tn, có a, b. Dự án Hai: quản lý c, có b, la. tn quản lý trực tiếp a, b; c không quản lý ai
    da = {r[0]: r[1] for r in m.crm('SELECT ma,id FROM du_an')}
    m.crm('DELETE FROM thanh_vien')
    for ma, ds in (('mot', ('tn', 'a', 'b')), ('hai', ('c', 'b', 'la'))):
        for t in ds:
            m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,1)', I[t], da[ma], 900 + I[t])
        m.crm('INSERT OR REPLACE INTO tb_du_an VALUES(?,?,?)', ma, '{}', json.dumps({'tom_tat': [900 + I[ds[0]]]}))

    def viec(ai, tt, han, giao='gd', **k):
        o = dict(ten=KIN, giao=I[giao], ai=I[ai], han=han, tt=tt, tao='x') | k
        m.crm(f"INSERT INTO giao_viec({','.join(o)}) VALUES({','.join('?' * len(o))})", *o.values())
        i = m.crm('SELECT MAX(id) FROM giao_viec')[0][0]
        m.crm("INSERT INTO tb_tin(tai_khoan_id,loai,muc,tieu,khoa,luc,gui) VALUES(?,'viec_moi','lam','x',?,'2026-12-20','2026-12-20')", I[ai], f'viec-moi:{i}')
        return i
    tre_a = [viec('a', 1, '2026-12-20'), viec('a', 0, '2026-12-21')]
    viec('a', 3, NGAY, xong_luc=NGAY + 'T10:00:00'); viec('a', 3, NGAY, xong_luc='2026-12-21T10:00:00'); viec('b', 2, NGAY, giao='tn')
    viec('b', 1, '2026-12-19', da_id=da['hai'], hm_id=5)  # hạng mục của dự án Hai: tn thấy được nhưng không thuộc dự án Một
    viec('la', 1, '2026-12-18'); viec('la', 1, '2026-12-18', giao='c'); viec('la', 1, '2026-12-18', bo=1)
    c = su_dung.mo()
    mo = lambda t, ngay=NGAY: c.execute("INSERT INTO phien(tk_id,dau,cuoi,ip,may,dt) VALUES(?,?,?,'','',0)", (I[t], ngay + 'T08:40:00', ngay + 'T09:40:00'))  # noqa: E731
    mo('tn'); mo('gd', '2026-12-01')
    d = m.db()
    d.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,trang_thai,tao) VALUES(?,'phep',?,?,'','duyet','x')", (m.nv['b'], NGAY, NGAY)); d.commit()
    luu = lambda: [m.crm(f'SELECT * FROM {b} ORDER BY 1') for b in ('giao_viec', 'giao_viec_buoc', 'viec_phan_hoi', 'tc_viec', 'thanh_vien', 'rieng')]  # noqa: E731
    tin = lambda: {(r[0], r[1]): (r[2], r[3]) for r in m.crm("SELECT tai_khoan_id,noi,tieu,nd FROM tb_tin WHERE loai='cuoi_ngay'")}  # noqa: E731
    dem = lambda: m.crm("SELECT COUNT(*) FROM tb_tin WHERE loai='cuoi_ngay'")[0][0]  # noqa: E731

    def chay(gio, ngay=NGAY):
        m.gio(f'{ngay}T{gio}:00')
        B._da_gui[0] = ''  # như vừa khởi động lại
        B.soi()
        return dem()
    kt('chưa bật cho ai thì không gửi, và chưa coi là đã gửi', chay('17:35') == 0 and B._da_gui[0] == '')
    chu.post(T + 'tro-ly/cai', {'thu': [I['chu'], I['tn'], I['c']]})
    truoc = luu()
    kt('trước 17:30 và sau 20:00 không gửi', [chay(g) for g in ('17:29', '20:00', '22:00')] == [0] * 3)
    d.execute("INSERT INTO ngay_le VALUES(?,'Lễ')", (NGAY,)); d.commit()
    kt('ngày lễ không gửi', chay('17:35') == 0)
    d.execute('DELETE FROM ngay_le'); d.commit()
    kt('Chủ nhật không gửi', chay('17:35', '2026-12-20') == 0)
    kt('gửi đúng người đang bật, mỗi người mỗi phạm vi một tin', chay('17:30') == 3 and set(tin()) == {(I['chu'], 'Cả công ty'), (I['tn'], 'Dự án Một'), (I['c'], 'Dự án Hai')}, tin())
    kt('khởi động lại không gửi lần hai', chay('17:31') == 3 and chay('19:59') == 3)
    t = tin()
    cty, mot, hai = t[I['chu'], 'Cả công ty'], t[I['tn'], 'Dự án Một'], t[I['c'], 'Dự án Hai']
    kt('cả công ty: đủ số việc', cty[0] == 'Cuối ngày 22/12: xong 1 việc, trễ 5 việc' and 'Người a 2, Người la 2, Người b 1' in cty[1] and 'Chờ duyệt 1 việc.' in cty[1], cty)
    kt('dự án Một: chỉ thành viên của mình, không tính hạng mục dự án khác', mot[0].endswith('xong 1 việc, trễ 2 việc') and 'Trễ hạn 2 việc: Người a 2.' in mot[1] and 'trong đó 1 việc chờ bạn duyệt' in mot[1] and 'Người la' not in mot[1], mot)
    kt('dự án Hai: chỉ việc mình vốn được thấy', hai[0].endswith('xong 0 việc, trễ 1 việc') and 'Người la 1' in hai[1] and 'Người a' not in hai[1], hai)
    kt('đúng câu chưa mở CRM, người nghỉ và người đã mở không bị nêu', 'chưa mở CRM: Người a.' in mot[1] and 'chưa mở CRM: Người a, Người c, Người gd, Người hr.' in cty[1], (mot, cty))
    kt('người không có hồ sơ chấm công không bị nêu là chưa mở CRM', 'mở CRM' not in hai[1], hai)
    chu_tin = ' '.join(x for v in t.values() for x in v)
    kt('tin không có tên việc, tên khách, số điện thoại', not any(k in chu_tin for k in ('Hoa', '0912', 'Gọi', 'không làm', '—', '–')), chu_tin)
    kt('gửi báo cáo không đổi dữ liệu việc', luu() == truoc)
    kt('danh sách dài thì cắt gọn', B._ke({i: None for i in range(8)}, {i: f'N{i}' for i in range(8)}) == 'N0, N1, N2, N3, N4 và 3 người khác')

    # Ô Trợ lý
    m.gio(NGAY + 'T10:00:00')
    kt('Giám đốc ngoài danh sách bật thì không gọi được', gd.get(A)[0] == 403)
    chu.post(T + 'tro-ly/cai', {'cty': True})
    ma, kq = gd.get(A)
    ds = {p['id']: p for p in kq['ds']} if ma == 200 else {}
    ly = {i: [x[1] for x in p['ly']] for i, p in ds.items()}
    kt('Giám đốc thấy mọi người cần giúp, không có chính mình', ma == 200 and kq['tong'] == len(ds) and {I['a'], I['b'], I['c'], I['la']} <= set(ds) and I['gd'] not in ds and I['tn'] not in ds, kq)
    kt('nặng xếp trước', [p['id'] for p in kq['ds']][:3] == [I['a'], I['la'], I['b']], kq)
    kt('lý do bằng chữ ngắn', ly.get(I['a'], [])[0] == 'trễ 2 việc' and ly[I['a']][-1].endswith('chưa mở CRM') and ly[I['b']] == ['trễ 1 việc'], ly)
    kt('người nghỉ phép được ghi rõ là nghỉ', ds[I['b']]['nghi'] and not ds[I['a']]['nghi'])
    kt('ô không có tên việc', KIN not in json.dumps(kq, ensure_ascii=False))
    khoa = {r[0] for r in m.crm("SELECT khoa FROM tb_tin WHERE id IN(%s)" % ','.join(map(str, ds[I['a']]['dong'])))}
    kt('id để nhắc đúng là tin của các việc trễ', khoa == {f'viec-moi:{i}' for i in tre_a}, khoa)
    kt('mở ô không đổi dữ liệu việc', luu()[:5] == truoc[:5])
    N = T + 'gui-tb/nhac'
    kt('bấm Nhắc gửi được, bấm lại thì báo vừa nhắc', gd.post(N, {'dong': ds[I['a']]['dong']})[0] == 200 and 'Vừa nhắc rồi' in str(gd.post(N, {'dong': ds[I['a']]['dong']})[1]))
    m.crm("UPDATE tai_khoan SET vai_he_thong='ke_toan' WHERE id=?", I['a'])
    kt('Kế toán không quản lý ai thì không thấy ai', a.get(A) == (200, {'ds': [], 'tong': 0, 'pham_vi': 0}), a.get(A))
    m.crm("UPDATE tai_khoan SET vai_he_thong='ke_toan' WHERE id=?", I['tn'])
    kq = m.nguoi('tn').get(A)[1]
    kt('Kế toán có người dưới quyền: chỉ thấy người đó, không có nút Nhắc', {p['id'] for p in kq['ds']} == {I['a'], I['b']} and kq['pham_vi'] == 2 and not any(p['dong'] for p in kq['ds']), kq)
    c.execute('DELETE FROM phien')
    kt('không có số lượt mở thì không nêu ai chưa mở CRM', 'CRM' not in json.dumps(gd.get(A)[1], ensure_ascii=False))
    c.close(); d.close()
