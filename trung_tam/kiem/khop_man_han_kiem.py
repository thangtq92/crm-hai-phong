"""Cùng một người, cùng một kỳ thì số đúng hạn ở mọi màn là một số: Điểm nhân sự, Vinh danh, Văn phòng, Tổng hợp việc, Bảng theo dõi tin.
Một bộ việc đủ tình huống (đúng hạn, trễ, lùi hạn, chờ duyệt, bị trả, tự ghi, qua tháng, việc trong chat, ngày nghỉ có đơn), lịch giả cố định nên chạy ngày nào cũng ra một kết quả.
Chạy: python -X utf8 -B trung_tam/kiem/khop_man_han_kiem.py"""
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

T, NAY = '/tt/api/', '2027-02-10'

with May(0) as m:
    kt = m.kt
    m.gio(NAY + 'T09:00:00')
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import nen, ns_diem_tc, viec_nhac, vinh_danh, vp_phong
    from trung_tam import ns_nen as N
    vinh_danh.hom_nay = lambda: NAY
    chu, tn, a = (m.nguoi(t) for t in ('chu', 'tn', 'a'))
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in (('chu', chu), ('tn', tn), ('a', a))}
    db = nen.db()

    def viec(ten, han, *buoc, goc='', giao='tn', tt=None, tin=True, bo=0):
        """buoc: ('gui' | 'tra' | 'duyet', ngày). Trạng thái suy từ bước cuối."""
        cuoi = buoc[-1] if buoc else ('', '')
        tt = {'gui': 2, 'duyet': 3}.get(cuoi[0], 1) if tt is None else tt
        i = nen.chen(db, 'giao_viec', {'ten': ten, 'giao': I[giao], 'ai': I['a'], 'han': han, 'han_goc': goc, 'tt': tt, 'tao': '2026-12-01T08:00:00', 'xong_luc': cuoi[1] + 'T17:00:00' if tt == 3 else '', 'bo': bo})
        for v, n in buoc:
            nen.chen(db, 'giao_viec_buoc', {'viec_id': i, 'ai': I['a' if v == 'gui' else 'tn'], 'viec': v, 'luc': n + 'T10:00:00'})
        if tin:
            nen.chen(db, 'tb_tin', {'tai_khoan_id': I['a'], 'loai': 'viec_moi', 'muc': 'lam', 'tieu': ten, 'khoa': f'viec-moi:{i}', 'luc': NAY + 'T08:00:00', 'gui': NAY + 'T08:00:00'})
        return i

    def chat(ma, han, xong, boi='tn', xoa='', viec_id=None):
        db.execute("INSERT INTO tc_tin(id,phong_id,tk_id,kieu,nd,luc,xoa,stt) VALUES(?,1,?,'viec','Việc chat','2027-01-05T08:00:00',?,?)", (ma, I[boi], xoa, ma))
        db.execute('INSERT INTO tc_viec(tin_id,tk_id,boi,han,xong,viec_id) VALUES(?,?,?,?,?,?)', (ma, I['a'], I[boi], han, xong, viec_id))
    db.execute("INSERT INTO tc_phong(id,kieu,ten,tao,stt) VALUES(1,'nhom','Nhóm thử','x',1)")
    viec('Đúng hạn, duyệt muộn', '2027-01-12', ('gui', '2027-01-12'), ('duyet', '2027-01-14'))
    viec('Trễ', '2027-01-12', ('gui', '2027-01-13'), ('duyet', '2027-01-14'))
    viec('Lùi hạn rồi mới nộp', '2027-01-20', ('gui', '2027-01-18'), ('duyet', '2027-01-19'), goc='2027-01-10')
    viec('Lùi hạn mà nộp trước hạn gốc', '2027-01-20', ('gui', '2027-01-11'), ('duyet', '2027-01-12'), goc='2027-01-11')
    viec('Nộp rồi, chờ duyệt', '2027-01-13', ('gui', '2027-01-13'))
    viec('Bị trả, nộp lại trễ', '2027-01-11', ('gui', '2027-01-11'), ('tra', '2027-01-12'), ('gui', '2027-01-13'), ('duyet', '2027-01-13'))
    viec('Bị trả, chưa nộp lại', '2027-01-12', ('gui', '2027-01-11'), ('tra', '2027-01-12'))
    viec('Tự ghi', '2027-01-12', ('gui', '2027-01-12'), ('duyet', '2027-01-12'), giao='a', tin=False)
    viec('Qua tháng', '2027-02-05', ('gui', '2027-02-03'), ('duyet', '2027-02-03'), goc='2027-01-31')
    viec('Hạn gốc tháng 12 lùi sang tháng 01', '2027-01-12', ('gui', '2027-01-12'), ('duyet', '2027-01-12'), goc='2026-12-30')
    viec('Tháng 12 lùi trong tháng', '2026-12-28', ('gui', '2026-12-27'), ('duyet', '2026-12-27'), goc='2026-12-20')
    viec('Tháng 12 tự ghi', '2026-12-28', ('gui', '2026-12-27'), ('duyet', '2026-12-27'), giao='a', tin=False)
    viec('Đã hủy', '2027-01-12', bo=1)
    viec('Hạn hôm nay, chưa nộp', NAY)
    viec('Trễ vì nghỉ có đơn', '2027-01-13')
    vuong = viec('Gỡ vướng', '2027-01-12')
    db.execute("INSERT INTO viec_ngay_vuong(ai,ngay,nd,phieu_id,go,luc,han) VALUES(?,'2027-01-12','x',?,?,'x','x')", (I['tn'], vuong, I['a']))
    phieu = viec('Mở phiếu từ chat', '2027-01-12', ('gui', '2027-01-12'), ('duyet', '2027-01-12'))
    chat(901, '2027-01-12T17:00', '2027-01-12T16:00:00')
    chat(902, '2027-01-12T17:00', '2027-01-12T17:30:00')
    chat(903, '2027-01-12T17:00', '2027-01-12T16:00:00', boi='a')
    chat(904, '2027-01-12T17:00', '', xoa='2027-01-11T08:00:00')
    chat(905, '2027-01-12T17:00', '2027-01-12T16:00:00', viec_id=phieu)
    nv = dict(N.db().execute('SELECT * FROM nhan_vien WHERE id=?', (m.nv['a'],)).fetchone())
    d = m.db()
    d.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,trang_thai,tao) VALUES(?,'phep','2027-01-13','2027-01-13','','duyet','x')", (m.nv['a'],))
    d.commit()
    d.close()

    # ---------- Số của từng màn ----------
    diem = lambda t: ns_diem_tc.do([nv], t, ns_diem_tc.MOC)[nv['id']]['hieu_qua'][1]  # noqa: E731

    def vd(tu, den):
        return next((tuple(r[3][::-1]) for r in vinh_danh._viec_giao(vinh_danh._Nguoi(db), db, tu, den) if r[4] == I['a']), (0, 0))
    vp = lambda den: (lambda o: (o['dung'], o['han']))(vp_phong.viec_xong({'id': I['chu'], 'vai_he_thong': 'chu'}, [I['a']], den)[I['a']])  # noqa: E731
    th = tn.get(T + 'viec/tong')[1]
    td = chu.get(f'{T}gui-tb/theo-doi?tu={NAY}&den={NAY}&kieu=viec')[1]['tong']
    so = {'Điểm nhân sự, tháng 01': diem('2027-01'), 'Vinh danh, tháng 01': vd('2027-01-01', '2027-01-31'), 'Vinh danh, 07 tới 13/01': vd('2027-01-07', '2027-01-13'), 'Văn phòng, 07 tới 13/01': vp('2027-01-13'),
          'Tổng hợp việc, 30 ngày': (th['dung'], th['xong']), 'Bảng theo dõi tin': (td['dung_han'], td['viec_xong']), 'Vinh danh, tháng 12': vd('2026-12-01', '2026-12-31'), 'Vinh danh, tháng 02': vd('2027-02-01', '2027-02-28')}
    for k, v in so.items():
        print(f'  {k}: {v if isinstance(v, str) else "%d/%d" % v}')
    kt('Điểm nhân sự tháng 01: 6 trên 12', so['Điểm nhân sự, tháng 01'].startswith('6/12 việc'), so)
    kt('Vinh danh tháng 01 bằng Điểm nhân sự', so['Vinh danh, tháng 01'] == (6, 12), so)
    kt('Văn phòng bằng Vinh danh cùng bảy ngày: 6 trên 11', so['Văn phòng, 07 tới 13/01'] == so['Vinh danh, 07 tới 13/01'] == (6, 11), so)
    kt('việc lùi hạn 10/01 tới 20/01, nộp 18/01: trễ, thuộc tuần của hạn gốc', vd('2027-01-10', '2027-01-10') == (0, 1) and vd('2027-01-20', '2027-01-20') == (0, 0), (vd('2027-01-10', '2027-01-10'), vd('2027-01-20', '2027-01-20')))
    kt('Văn phòng cũng xếp việc lùi hạn về hạn gốc', vp('2027-01-10') == (0, 1) and vp('2027-01-20') == (0, 0), (vp('2027-01-10'), vp('2027-01-20')))
    kt('Tổng hợp việc: 5 trên 9 việc đã duyệt xong, gồm việc tự ghi', so['Tổng hợp việc, 30 ngày'] == (5, 9), so)
    kt('Bảng theo dõi tin: cùng bộ đó trừ việc tự ghi, thêm việc tháng 12: 5 trên 9', so['Bảng theo dõi tin'] == (5, 9), so)
    kt('tháng 12/2026 giữ nguyên: hạn đang ghi, còn tính việc tự ghi', so['Vinh danh, tháng 12'] == (2, 2) and diem('2026-12').startswith(('1/1', 'Mới 1')), (so, diem('2026-12')))
    kt('việc hạn gốc tháng 01 không bị đếm lần hai ở tháng 02; việc hạn hôm nay chưa nộp thì chưa tính', so['Vinh danh, tháng 02'] == (0, 0), so)
    # ---------- Nhắc hạn vẫn theo hạn đang ghi ----------
    i = viec('Đang làm, đã lùi hạn', '2027-02-15', goc='2027-02-05')
    mo = next(v for v in a.get(T + 'viec/toi')[1]['mo'] if v['id'] == i)
    the = viec_nhac.cho_van_phong({'id': I['chu'], 'vai_he_thong': 'chu'}, [I['a']])[I['a']]
    kt('việc đã lùi hạn, chưa tới hạn mới: người làm không bị báo trễ', mo['tre'] is False and mo['han'] == '2027-02-15' and the['so'] - the['tre'] == 2, (mo, the))
    # ---------- Màn nói rõ đang đếm gì ----------
    js = lambda t: open(os.path.join(GOC, 'trung_tam/web/js', t), encoding='utf-8').read()  # noqa: E731, SIM115
    kt('mỗi màn có một câu nói đang đếm những việc nào', all(c in js(t) for t, c in (('vinh-danh.js', 'không tính việc tự giao'), ('vp-phong.js', 'không tính việc tự giao'), ('viec-bang.js', 'gồm cả việc tự giao'), ('theo-doi-tin.js', 'theo ngày gửi')))
       and 'không tính việc tự giao' in ns_diem_tc.TC['hieu_qua'][3])
