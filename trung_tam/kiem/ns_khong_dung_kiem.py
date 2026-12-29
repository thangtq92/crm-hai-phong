"""Kiểm nhắc khi lâu không thao tác trong ca: tính đúng giờ, không nhắc oan, mỗi quãng một lần, email qua máy thư giả trên máy này, quyền, không lộ mật khẩu.
Chạy: python -X utf8 -B trung_tam/kiem/ns_khong_dung_kiem.py"""
import datetime as dt
import os
import shutil
import socketserver
import sys
import tempfile
import threading

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))]
TAM = tempfile.mkdtemp(prefix='ns-kd-')
os.makedirs(os.path.join(TAM, 'trung-tam'))
os.environ.update(HP_DU_LIEU=TAM, HP_NS_KIEM='1')
from ns_chung import May  # noqa: E402

from trung_tam import day_may, gui_thu, nen, su_dung, thong_bao  # noqa: E402
from trung_tam import ns_khong_dung as KD  # noqa: E402
from trung_tam import ns_diem_danh as DD  # noqa: E402
from trung_tam import ns_nen as N  # noqa: E402

HOM = '2026-12-22'  # thứ Ba, ca 08:30-17:30, nghỉ trưa 12:00-13:30
MK = 'mat-khau-thu-gia-xyz'
THU = []


class MayThu(socketserver.StreamRequestHandler):
    """Máy thư giả: nhận đăng nhập đúng MK, giữ lại thư."""
    def handle(self):
        gui = lambda s: self.wfile.write((s + '\r\n').encode())  # noqa: E731
        import base64
        gui('220 gia')
        while dong := self.rfile.readline().decode(errors='replace').strip():
            lenh = dong[:4].upper()
            if lenh == 'EHLO':
                gui('250-gia')
                gui('250 AUTH PLAIN')
            elif lenh == 'AUTH':
                gui('235 ok' if base64.b64decode(dong.split()[-1]).decode().endswith(MK) else '535 sai')
            elif lenh == 'DATA':
                gui('354 di')
                nd = b''
                while (d := self.rfile.readline()) != b'.\r\n':
                    nd += d
                THU.append(nd.decode())
                gui('250 ok')
            elif lenh == 'QUIT':
                return gui('221 chao')
            else:
                gui('250 ok')


def gio(g, ngay=HOM):
    with open(os.path.join(TAM, 'trung-tam', 'gio-gia.txt'), 'w', encoding='ascii') as f:
        f.write(f'{ngay}T{g}:00')


def tinh(kt, cong_thu):
    nen.khoi_tao()
    thong_bao.khoi_tao()
    day_may.khoi_tao()
    N.khoi_tao()
    DD.khoi_tao()
    KD.khoi_tao()
    d, s, nv = N.db(), su_dung.mo(), {}
    for i, ten in enumerate(('an', 'binh', 'chi', 'dung', 'em', 'giang', 'ha'), 1):
        nen.chen(nen.db(), 'tai_khoan', {'id': i, 'ten': ten, 'ten_dang_nhap': ten, 'mk': 'x', 'vai_he_thong': 'thanh_vien', 'tao': 'x'})
        nv[ten] = nen.chen(d, 'nhan_vien', {'ma': f'NV{i}', 'ten': ten, 'tai_khoan_id': i, 'ngay_vao': '2025-01-01', 'cham': int(ten != 'ha'), 'email': f'{ten}@vi-du.test' if ten != 'binh' else ''})

    def cham(ten, g, loai='vao'):
        nen.chen(d, 'cham', {'nv_id': nv[ten], 'ngay': HOM, 'luc': f'{HOM}T{g}:00', 'loai': loai, 'vp': 1, 'tao': 'x'})

    def dung(ten, g):
        s.execute('DELETE FROM phien WHERE tk_id=?', (nv[ten],))
        s.execute("INSERT INTO phien(tk_id,dau,cuoi,ip,may,dt) VALUES(?,?,?,'','',0)", (nv[ten], f'{HOM}T08:00:00', f'{HOM}T{g}:00'))

    def don(ten, **o):
        nen.chen(d, 'don', {'nv_id': nv[ten], 'tu': HOM, 'den': HOM, 'trang_thai': 'duyet', 'tao': 'x', **o})

    def lam_lai():
        for b in ('khong_dung', 'cham', 'don', 'tam_dung', 'ngay_le'):
            d.execute('DELETE FROM ' + b)
        s.execute('DELETE FROM phien')
        nen.db().execute('DELETE FROM tb_tin')
        KD.MO_LUC[0] = None

    def soi(g):
        gio(g)
        KD.soi()
        return sorted(r[0] for r in d.execute('SELECT n.ten FROM khong_dung k JOIN nhan_vien n ON n.id=k.nv_id'))
    # nv id trùng tk id vì tạo cùng thứ tự
    kt('mã nhân viên khớp mã tài khoản trong bài kiểm', all(nv[t] == i for i, t in enumerate(nv, 1)))
    cham('an', '08:30')
    cham('ha', '08:30')
    dung('an', '09:00')
    kt('dưới 1 giờ thì chưa nhắc', soi('09:59') == [])
    kt('đúng 1 giờ còn chờ 2 phút tin về muộn', soi('10:01') == [])
    kt('quá 1 giờ thì nhắc, người không phải chấm công thì không', soi('10:02') == ['an'])
    kt('không nhắc lặp cho cùng một quãng', soi('10:40') == ['an'] and soi('11:55') == ['an'])
    t = nen.db().execute("SELECT * FROM tb_tin WHERE loai='khong_dung'").fetchall()
    kt('chuông gấp, nói rõ từ mấy giờ', len(t) == 1 and t[0]['muc'] == 'gap' and '09:00' in t[0]['nd'] and '1 giờ' in t[0]['tieu'], [dict(i) for i in t])
    dung('an', '11:00')
    soi('11:01')
    r = d.execute('SELECT * FROM khong_dung').fetchone()
    kt('làm lại thì ghi giờ, tin tự đã đọc', r['lai'][11:16] == '11:00' and nen.db().execute("SELECT doc FROM tb_tin WHERE loai='khong_dung'").fetchone()[0], dict(r))
    kt('nghỉ trưa không nhắc', soi('12:10') == ['an'] and soi('13:20') == ['an'])
    kt('chiều tính lại từ đầu giờ chiều', soi('14:31') == ['an'] and soi('14:32') == ['an', 'an'])
    kt('hết ca thì thôi', soi('17:45') == ['an', 'an'])

    lam_lai()
    kt('chưa bấm Bắt đầu thì không nhắc', soi('11:00') == [])
    cham('an', '08:30')
    cham('an', '09:30', 'ra')
    cham('binh', '08:30')
    d.execute('INSERT INTO tam_dung(nv_id,ngay,tu) VALUES(?,?,?)', (nv['binh'], HOM, HOM + 'T09:00:00'))
    cham('chi', '08:30')
    don('chi', loai='ngoai')
    cham('dung', '08:30')
    don('dung', loai='phep', buoi='sang')
    cham('em', '08:30')
    d.execute('INSERT INTO tam_dung(nv_id,ngay,tu,den) VALUES(?,?,?,?)', (nv['em'], HOM, HOM + 'T09:00:00', HOM + 'T10:30:00'))
    cham('giang', '08:30')
    don('giang', loai='som', gio_ra='10:00')
    kt('đã về, đang tạm dừng, làm ngoài, nghỉ sáng, vừa hết tạm dừng, về sớm: không nhắc', soi('11:00') == [], soi('11:00'))
    kt('hết tạm dừng 1 giờ mới nhắc', soi('11:32') == ['em'])
    kt('nghỉ sáng thì chiều vẫn tính', 'dung' in soi('14:40') and 'chi' not in soi('14:40'))

    lam_lai()
    cham('an', '08:30')
    d.execute("INSERT INTO ngay_le VALUES(?,'Lễ')", (HOM,))
    kt('ngày lễ không nhắc', soi('11:00') == [])
    d.execute('DELETE FROM ngay_le')
    KD.MO_LUC[0] = dt.datetime.fromisoformat(HOM + 'T10:30:00')
    kt('máy chủ vừa mở lại thì tính từ lúc mở', soi('11:00') == [] and soi('11:32') == ['an'])
    KD.MO_LUC[0] = None
    kt('máy chủ mở lại sau khi đã nhắc không gây nhắc lặp', soi('11:50') == ['an'])
    lam_lai()
    cham('an', '08:30')
    N.dat_cai('kd_bat', False)
    kt('tắt thì không nhắc', soi('11:00') == [])
    N.dat_cai('kd_bat', True)
    N.dat_cai('kd_phut', 90)
    kt('đổi số phút có hiệu lực', soi('10:01') == [] and soi('10:02') == ['an'])
    N.dat_cai('kd_phut', 60)

    # ----- Email -----
    tt = lambda: {r[0]: r[1] for r in d.execute('SELECT n.ten,k.thu FROM khong_dung k JOIN nhan_vien n ON n.id=k.nv_id')}  # noqa: E731
    kt('chưa khai hộp thư thì ghi rõ', tt() == {'an': 'chua'}, tt())
    tep = {'may': '127.0.0.1', 'cong': cong_thu, 'dia_chi': 'ns@vi-du.test', 'ten': 'Bộ phận Nhân sự', 'mk': MK}
    gui_thu.kho_sao.ghi(gui_thu._tep(), tep)
    lam_lai()
    for ten in ('an', 'binh', 'chi'):
        cham(ten, '08:30')
    soi('09:33')
    kt('có hộp thư: người có email chờ gửi, người chưa có thì ghi rõ', tt() == {'an': 'cho', 'binh': 'khong', 'chi': 'cho'}, tt())
    KD.gui_email()
    nd = '\n'.join(THU)
    kt('gửi đủ, đúng người, một lần', len(THU) == 2 and 'an@vi-du.test' in nd and 'chi@vi-du.test' in nd and tt()['an'] == tt()['chi'] == 'gui', (len(THU), tt()))
    KD.gui_email()
    kt('gửi rồi thì không gửi lại', len(THU) == 2)
    import email
    import email.policy
    p = email.message_from_string(THU[0], policy=email.policy.default)
    chu = p.get_body(('plain',)).get_content()
    kt('thư ký Bộ phận Nhân sự, nói giờ, không kèm link', 'Bộ phận Nhân sự' in str(p['From']) and '08:30' in chu and '09:33' in chu and 'Tạm dừng' in chu and 'http' not in chu, chu)
    kt('mật khẩu không nằm trong thư', MK not in nd)
    gui_thu.kho_sao.ghi(gui_thu._tep(), tep | {'mk': 'sai'})
    d.execute("UPDATE khong_dung SET thu='cho',lan=0 WHERE thu IN('gui','hong')")
    for _ in range(KD.LAN_THU):
        KD.gui_email()
    kt('hộp thư hỏng: báo lỗi dễ hiểu, không lộ mật khẩu', 'mật khẩu ứng dụng' in gui_thu.tom_tat()['loi'] and 'mk' not in gui_thu.tom_tat(), gui_thu.tom_tat())
    KD.gui_email()
    kt('thử đủ số lần thì thôi', tt()['an'] == tt()['chi'] == 'hong', tt())
    gui_thu.kho_sao.ghi(gui_thu._tep(), tep)
    d.execute("UPDATE khong_dung SET thu='cho',lan=0 WHERE thu IN('gui','hong')")
    gio('10:10')
    KD.gui_email()
    kt('thư chậm quá 30 phút thì không gửi nữa', len(THU) == 2 and tt()['an'] == tt()['chi'] == 'hong', tt())
    s.close()


def api(m, kt, cong_thu):
    chu, hr, a, gd = (m.nguoi(i) for i in ('chu', 'hr', 'a', 'gd'))
    cai = '/tt/api/ns/cong/cai-dat'
    r = hr.get(cai)[1]
    kt('mặc định bật, 60 phút, có email', (r['kd_bat'], r['kd_phut'], r['kd_thu']) == (True, 60, True) and r['thu']['co'] is False and len(r['thieu_email']) > 3, r)
    kt('nhân viên không đổi, không xem được', a.post(cai, {'viec': 'khong_dung', 'bat': False, 'phut': 60, 'thu': True})[0] == 403 and a.get('/tt/api/ns/kd/lich-su')[0] == 403)
    kt('số phút ngoài 15 tới 240, kiểu sai bị từ chối', all(hr.post(cai, {'viec': 'khong_dung', 'bat': True, 'phut': p, 'thu': True})[0] == 400 for p in (14, 241, '60', 60.5, None, True)) and hr.post(cai, {'viec': 'khong_dung', 'bat': 1, 'phut': 60, 'thu': True})[0] == 400)
    kt('Nhân sự đổi được, có nhật ký', hr.post(cai, {'viec': 'khong_dung', 'bat': True, 'phut': 45, 'thu': True})[0] == 200 and hr.get(cai)[1]['kd_phut'] == 45 and any('lâu không thao tác' in i['viec'] for i in chu.get('/tt/api/nhat-ky')[1]['ds']))
    ls = hr.get('/tt/api/ns/kd/lich-su?trang=1&moi=10')
    kt('lịch sử có phân trang', ls[0] == 200 and ls[1]['moi'] == 10 and ls[1]['tong'] == 0, ls)
    T = {'may': '127.0.0.1', 'cong': cong_thu, 'dia_chi': 'ns@vi-du.test', 'ten': 'Bộ phận Nhân sự', 'mk': MK, 'mat_khau': m.mk}
    kt('chỉ Chủ khai hộp thư', [u.post('/tt/api/thu/luu', T)[0] for u in (hr, gd, a)] == [403] * 3 and [u.post('/tt/api/thu/' + v, {})[0] for u in (hr, a) for v in ('thu', 'bo')] == [403] * 4)
    kt('không nhập lại mật khẩu của mình thì không khai được', [chu.post('/tt/api/thu/luu', T | {'mat_khau': v})[0] == 200 for v in ('', 'sai')] == [False] * 2 and not hr.get(cai)[1]['thu']['co'])
    kt('mật khẩu sai thì không lưu', chu.post('/tt/api/thu/luu', T | {'mk': 'sai'})[0] == 400 and not hr.get(cai)[1]['thu']['co'])
    kt('dữ liệu lạ bị từ chối', all(chu.post('/tt/api/thu/luu', T | k)[0] == 400 for k in ({'dia_chi': 'a@b\r\nBcc: x@y.z'}, {'ten': 'A\r\nBcc: x'}, {'ten': ''}, {'dia_chi': 'khong'}, {'mk': ''})))
    n = len(THU)
    r = chu.post('/tt/api/thu/luu', T)
    kt('lưu được khi đăng nhập được, không trả mật khẩu', r[0] == 200 and r[1]['co'] and MK not in str(r) + str(chu.get(cai)) + str(chu.get('/tt/api/nhat-ky')), r)
    kt('giữ mật khẩu cũ khi chỉ đổi tên; đổi địa chỉ thì phải dán lại', chu.post('/tt/api/thu/luu', T | {'mk': '', 'ten': 'HR'})[0] == 200 and chu.post('/tt/api/thu/luu', T | {'mk': '', 'dia_chi': 'khac@vi-du.test'})[0] == 400)
    kt('gửi thử tới chính hộp thư', chu.post('/tt/api/thu/thu', {})[0] == 200 and len(THU) == n + 1 and 'ns@vi-du.test' in THU[-1])
    kt('có giới hạn số lần thử', 429 in [chu.post('/tt/api/thu/thu', {})[0] for _ in range(gui_thu.MOI_GIO + 1)])
    kt('bỏ hộp thư cũng phải nhập lại mật khẩu', chu.post('/tt/api/thu/bo', {})[0] != 200 and hr.get(cai)[1]['thu']['co'])
    kt('bỏ hộp thư', chu.post('/tt/api/thu/bo', {'mat_khau': m.mk})[1]['co'] is False)


if __name__ == '__main__':
    may_thu = socketserver.ThreadingTCPServer(('127.0.0.1', 0), MayThu)
    may_thu.daemon_threads = True
    threading.Thread(target=may_thu.serve_forever, daemon=True).start()
    cong_ = may_thu.server_address[1]
    with May(8761) as m_:
        tinh(m_.kt, cong_)
        api(m_, m_.kt, cong_)
        gui_thu.KIEM = False
        for x_ in ('127.0.0.1', 'localhost', '10.0.0.5', '169.254.169.254', 'a..b'):
            try:
                gui_thu._doc_vao({'may': x_, 'cong': 465, 'dia_chi': 'a@b.vn', 'ten': 'A', 'mk': 'x'})
                qua = True
            except nen.Loi:
                qua = False
            m_.kt(f'máy thật không cho nối tới {x_}', not qua)
        try:
            with gui_thu.noi({'may': 'localhost', 'cong': 465, 'mk': 'x', 'dia_chi': 'a@b.vn'}):
                qua = True
        except nen.Loi as e:
            qua = 'không dùng được' not in e.msg
        m_.kt('tên miền trỏ về máy nội bộ cũng bị chặn', not qua)
        shutil.rmtree(TAM, ignore_errors=True)
