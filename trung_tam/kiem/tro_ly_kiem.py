"""Kiểm phần chung của Trợ lý Văn phòng: bật tắt, quyền, ai đang trong ca, việc nào cần để ý. Dữ liệu bịa. Chạy: python trung_tam/kiem/tro_ly_kiem.py"""
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, Nguoi  # noqa: E402
from ns_du_an import May360  # noqa: E402

T, NGAY = '/tt/api/', '2026-12-22'

with May360(0) as m:
    kt = m.kt
    chu, a, tn, gd = (m.nguoi(t) for t in ('chu', 'a', 'tn', 'gd'))
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, a=a, tn=tn, gd=gd).items()}
    C = T + 'tro-ly/cai'
    bat = lambda u: u.get(T + 'toi')[1]['user']['tro_ly']  # noqa: E731
    kt('mặc định không bật cho ai', not any(bat(u) for u in (chu, a, tn, gd)))
    kt('chỉ Chủ hệ thống xem và đổi cài đặt', [u.get(C)[0] for u in (a, tn, gd)] == [403] * 3 and a.post(C, {'cty': True})[0] == 403 and Nguoi(m.cong).get(C)[0] == 401)
    kt('bật riêng một người dùng thử', chu.post(C, {'thu': [I['chu']]})[0] == 200 and bat(chu) and not bat(a) and not bat(gd))
    kt('dữ liệu sai bị từ chối', [chu.post(C, b)[0] for b in ({}, {'thu': 'x'}, {'thu': [99999]}, {'thu': [True]}, {'ma': 'khong-co', 'bat': True}, {'ma': 'mot', 'bat': 1}, {'thu': list(range(50))})] == [400] * 7)
    da = {r[0]: r[1] for r in m.crm('SELECT ma,id FROM du_an')}
    m.crm('INSERT OR REPLACE INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,1)', I['a'], da['mot'], 901)
    kt('bật một dự án: chỉ người của dự án đó', chu.post(C, {'ma': 'mot', 'bat': True})[0] == 200 and bat(a) and not bat(tn))
    kt('bật cả công ty: mọi người, mọi dự án', all(d['bat'] for d in chu.post(C, {'cty': True})[1]['du_an']) and bat(tn) and bat(gd))
    chu.post(C, {'ma': 'mot', 'bat': False})
    kt('đang bật cả công ty vẫn tắt riêng được một dự án', not bat(a) and bat(tn))
    m.crm('INSERT OR REPLACE INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,1)', I['a'], da['hai'], 902)
    kt('ở hai dự án, một dự án bật là đủ', bat(a))
    kt('tắt cả công ty thì chỉ còn người dùng thử', chu.post(C, {'cty': False})[0] == 200 and bat(chu) and not any(bat(u) for u in (a, tn, gd)))
    kt('cách nhận thông báo có hai loại của Trợ lý khi bật', {'tro_ly', 'cuoi_ngay'} <= {i['loai'] for i in chu.get(T + 'tb/cach')[1]['ds']} and not {'tro_ly', 'cuoi_ngay'} & {i['loai'] for i in a.get(T + 'tb/cach')[1]['ds']})

    # Phần tính, gọi thẳng trên cùng dữ liệu
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import tro_ly as L
    A = I['a']

    def ca(gio, ai=A):
        m.gio(f'{NGAY}T{gio}:00')
        return L.ca_nay([ai])[ai]
    kt('trong giờ làm', ca('09:00') == {'co': True, 'da_toi': True, 'dang': True}, ca('09:00'))
    kt('trước ca, nghỉ trưa, sau ca', [ca(g)['dang'] for g in ('06:00', '12:30', '21:00')] == [False] * 3 and not ca('06:00')['da_toi'])
    nv, d = m.nv['a'], m.db()
    d.execute("INSERT INTO tam_dung(nv_id,ngay,tu) VALUES(?,?,?)", (nv, NGAY, NGAY + 'T14:00:00')); d.commit()
    kt('đang tạm dừng thì không tính trong ca', not ca('15:00')['dang'])
    d.execute('DELETE FROM tam_dung'); d.execute("INSERT INTO cham(nv_id,ngay,luc,loai,tao) VALUES(?,?,?,'vao','x'),(?,?,?,'ra','x')", (nv, NGAY, NGAY + 'T08:00:00', nv, NGAY, NGAY + 'T14:30:00')); d.commit()
    kt('đã kết thúc ngày làm thì không tính trong ca', not ca('15:00')['dang'])
    d.execute('DELETE FROM cham'); d.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,trang_thai,tao) VALUES(?,'phep',?,?,'','duyet','x')", (nv, NGAY, NGAY)); d.commit()
    kt('nghỉ phép được duyệt thì hôm nay không có ca', ca('15:00') == {'co': False, 'da_toi': False, 'dang': False}, ca('15:00'))
    d.execute('DELETE FROM don'); d.execute("INSERT INTO ngay_le VALUES(?,'Lễ')", (NGAY,)); d.commit()
    kt('ngày lễ thì không có ca', not ca('15:00')['co'])
    d.execute('DELETE FROM ngay_le'); d.commit(); d.close()

    def viec(tt, han, **k):
        o = dict(ten='Việc', giao=I['tn'], ai=A, han=han, tt=tt, tao='x') | k
        m.crm(f"INSERT INTO giao_viec({','.join(o)}) VALUES({','.join('?' * len(o))})", *o.values())
        return m.crm('SELECT MAX(id) FROM giao_viec')[0][0]
    buoc = lambda i, v, nd='', luc=NGAY + 'T10:00:00': m.crm('INSERT INTO giao_viec_buoc(viec_id,ai,viec,nd,luc) VALUES(?,?,?,?,?)', i, A, v, nd, luc)  # noqa: E731
    tre, cho, nay, lam, xong, du, ngan, _ = viec(1, '2026-12-20'), viec(0, '2026-12-30'), viec(1, NGAY), viec(1, NGAY), viec(3, '2026-12-01'), viec(2, NGAY), viec(2, NGAY), viec(1, '2026-12-01', bo=1)
    tre_cho = viec(0, '2026-12-19')
    buoc(lam, 'nhan'); buoc(du, 'gui', 'Đã gọi đủ 40 khách, 12 người hẹn lại'); buoc(ngan, 'gui', 'xong')
    v = L.viec_can([A], NGAY).get(A)
    kt('xếp việc đúng nhóm, mỗi việc một nhóm', v == {'tre': [tre_cho, tre], 'nhan': [cho], 'nay': [nay], 'kq': [ngan]}, v)
    m.crm("INSERT INTO giao_viec_tep(viec_id,buoc_id,kieu,nd,ai,luc) VALUES(?,1,'link','https://vi.du/a',?,?)", ngan, A, NGAY + 'T10:00:00')
    kt('có link kết quả thì không còn thiếu', L.viec_can([A], NGAY)[A]['kq'] == [])
    kt('không có ai thì trả rỗng', L.viec_can([]) == {} and L.ca_nay([]) == {} and L.chat_can([]) == {} and L.duoc_bat([]) == set())
