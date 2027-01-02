"""Kiểm Điểm danh ngẫu nhiên: chọn giờ, đúng một lần mỗi ngày, bí mật giờ hẹn, bấm, trượt, giải trình, bỏ lỗi, máy chủ nghỉ, tắt giữa chừng, lịch sử lỗi.
Chạy: python -X utf8 -B trung_tam/kiem/ns_diem_danh_kiem.py"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))]
TAM = tempfile.mkdtemp(prefix='ns-dd-')
os.makedirs(os.path.join(TAM, 'trung-tam'))
os.environ.update(HP_DU_LIEU=TAM, HP_NS_KIEM='1')
from ns_chung import May  # noqa: E402

from trung_tam import nen, thong_bao  # noqa: E402
from trung_tam import ns_diem_danh as DD  # noqa: E402
from trung_tam import ns_nen as N  # noqa: E402

HOM = '2026-12-22'  # thứ Ba
LICH = {'vao': '08:30', 'ra': '17:30', 'nghi_tu': '12:00', 'nghi_den': '13:30', 'cong': 1}


def gio(g, ngay=HOM):
    with open(os.path.join(TAM, 'trung-tam', 'gio-gia.txt'), 'w', encoding='ascii') as f:
        f.write(f'{ngay}T{g}' + (':00' if len(g) == 5 else ''))


def phut_sau(g, n):
    return (dt.datetime.fromisoformat(f'{HOM}T{g}') + dt.timedelta(minutes=n)).strftime('%H:%M')


def thuat_toan(kt):
    """Phần chọn giờ và vòng soi, gọi thẳng trong tiến trình này."""
    nen.khoi_tao()
    thong_bao.khoi_tao()
    N.khoi_tao()
    DD.khoi_tao()
    d = N.db()
    nv = {}
    for i, ten in enumerate(('an', 'binh', 'chi', 'dung', 'em', 'giang', 'ha'), 1):
        nen.chen(nen.db(), 'tai_khoan', {'id': i, 'ten': ten, 'ten_dang_nhap': ten, 'mk': 'x', 'vai_he_thong': 'thanh_vien', 'tao': 'x'})
        nv[ten] = nen.chen(d, 'nhan_vien', {'ma': f'NV{i}', 'ten': ten, 'tai_khoan_id': i, 'ngay_vao': '2025-01-01', 'cham': int(ten != 'ha')})

    def vao(ten, g='08:25', ngay=HOM, loai='vao'):
        nen.chen(d, 'cham', {'nv_id': nv[ten], 'ngay': ngay, 'luc': f'{ngay}T{g}:00', 'loai': loai, 'vp': 1, 'tao': 'x'})

    def don(ten, **o):
        nen.chen(d, 'don', {'nv_id': nv[ten], 'tu': HOM, 'den': HOM, 'trang_thai': 'duyet', 'tao': 'x', **o})

    def dong(ten, ngay=HOM):
        r = d.execute('SELECT * FROM diem_danh WHERE nv_id=? AND ngay=?', (nv[ten], ngay)).fetchone()
        return dict(r) if r else None

    def lam_lai(bang=('cham', 'don', 'tam_dung', 'ngay_le')):
        for b in ('diem_danh', 'dd_nhip', *bang):
            d.execute('DELETE FROM ' + b)
        DD._nap_goi()

    # ----- Chọn giờ -----
    v, luc = dt.datetime.fromisoformat(HOM + 'T08:25:00'), dt.datetime.fromisoformat(HOM + 'T08:26:00')
    kq = [DD.chon(DD.khoang(LICH, [], v, luc, 10)) for _ in range(6000)]
    kt('không rơi vào nghỉ trưa, cả lượt gọi', all(not (k < 810 and k + 10 >= 720) for k in kq))
    kt('từ 20 phút sau lúc vào', min(kq) >= 8 * 60 + 45, min(kq))
    kt('xong trước giờ tan 10 phút', max(kq) + 10 <= 17 * 60 + 20, max(kq))
    kt('trải cả sáng lẫn chiều', sum(k < 720 for k in kq) > 1500 and sum(k > 720 for k in kq) > 1500)
    kt('chạm hai đầu khoảng', min(kq) == 525 and max(kq) == 1030, (min(kq), max(kq)))
    kq = [DD.chon(DD.khoang(LICH, [{'loai': 'som', 'buoi': '', 'gio_ra': '15:00'}], v, luc, 10)) for _ in range(2000)]
    kt('đơn về sớm: gọi trước giờ về trong đơn', max(kq) + 10 <= 14 * 60 + 50, max(kq))
    kq = [DD.chon(DD.khoang(LICH, [{'loai': 'phep', 'buoi': 'sang'}], v, luc, 10)) for _ in range(500)]
    kt('nghỉ phép sáng thì chỉ gọi buổi chiều', min(kq) >= 810, min(kq))
    kt('nghỉ cả ngày thì không có chỗ', DD.khoang(LICH, [{'loai': 'phep', 'buoi': ''}], v, luc, 10) is None)
    kt('làm ngoài cả ngày thì không có chỗ', DD.khoang(LICH, [{'loai': 'ngoai', 'buoi': ''}], v, luc, 10) is None)
    kt('hết ca thì hết chỗ', DD.chon(DD.khoang(LICH, [], v, luc.replace(hour=17, minute=15), 10)) is None)
    kq = [DD.chon(DD.khoang({'vao': '08:00', 'ra': '12:00', 'cong': .5}, [], v, luc, 30)) for _ in range(500)]
    kt('ca nửa ngày không nghỉ trưa', min(kq) >= 525 and max(kq) + 30 <= 710, (min(kq), max(kq)))

    # ----- Mặc định tắt -----
    gio('09:00')
    vao('an')
    DD.soi()
    kt('mặc định tắt: không hẹn ai', N.cai_dat()['dd_bat'] is False and dong('an') is None)
    kt('mặc định tắt: thẻ ẩn không phải hỏi', not DD.can_hoi(1))
    N.dat_cai('dd_bat', True)

    # ----- Ai được hẹn -----
    for t in ('chi', 'dung', 'giang'):
        vao(t)
    nen.chen(d, 'tam_dung', {'nv_id': nv['chi'], 'ngay': HOM, 'tu': HOM + 'T08:50:00', 'den': ''})
    don('dung', loai='ngoai', buoi='')
    vao('giang', '08:55', loai='ra')
    vao('ha')
    DD.soi()
    r = dong('an')
    kt('đang làm thì được hẹn', r and r['tt'] == 'hen' and r['hen'] >= HOM + 'T09:00' and not r['goi'], r)
    kt('chưa vào không hẹn', dong('binh') is None)
    kt('đang tạm dừng không hẹn', dong('chi') is None)
    kt('làm ngoài không hẹn', dong('dung') is None)
    kt('đã ra không hẹn', dong('giang') is None)
    kt('không phải chấm công không hẹn', dong('ha') is None)
    kt('hẹn xong vẫn không báo gì', DD.dang_goi(1) is None and nen.db().execute('SELECT COUNT(*) FROM tb_tin').fetchone()[0] == 0)
    d.execute("UPDATE tam_dung SET den=? WHERE nv_id=?", (HOM + 'T09:01:00', nv['chi']))
    gio('09:01')
    DD.soi()
    kt('làm tiếp thì được hẹn', (dong('chi') or {}).get('tt') == 'hen')

    # ----- Chưa bấm Bắt đầu, chọn Hôm nay không điểm danh: cả ngày không gọi, không ghi lỗi, không báo -----
    lam_lai()
    d.execute('INSERT INTO khong_nhac(nv_id,ngay,luc) VALUES(?,?,?)', (nv['an'], HOM, HOM + 'T09:00:00'))
    for p in range(0, 9 * 60 + 40):
        gio(phut_sau('08:26', p))
        DD.soi()
    kt('không điểm danh hôm nay, chưa bấm Bắt đầu: cả ngày không gọi, không ghi lỗi', d.execute('SELECT COUNT(*) FROM diem_danh').fetchone()[0] == 0 and nen.db().execute('SELECT COUNT(*) FROM tb_tin').fetchone()[0] == 0)
    for n in ('2026-12-20', HOM):
        for g in ('06:00', '18:30', '21:00') if n == HOM else ('09:00', '14:00'):
            d.execute('DELETE FROM cham')
            vao('an', g, n)
            for p in range(0, 120, 3):
                gio(phut_sau(g, p), n)
                DD.soi()
    kt('làm Chủ nhật, làm ngoài giờ ca: không gọi, không ghi lỗi', not d.execute("SELECT 1 FROM diem_danh WHERE tt IN('goi','lo')").fetchone())

    # ----- Cả ngày, mỗi phút một lượt: đúng một lần -----
    lam_lai()
    for t in ('an', 'binh', 'chi', 'em'):
        vao(t)
    so, dang = {}, {}
    goc, _bao = DD.BAO_NGAY[:], []
    DD.BAO_NGAY[:] = [lambda ai: _bao.extend(ai), lambda ai: 1 / 0]
    import logging
    logging.disable(logging.CRITICAL)
    for p in range(0, 9 * 60 + 40):
        gio(phut_sau('08:26', p))
        DD.soi()
        DD.soi()
        for t, uid in (('an', 1), ('binh', 2), ('chi', 3), ('em', 5)):
            g = DD.dang_goi(uid)
            if g:
                dang.setdefault(t, set()).add(g['id'])
                so[t] = so.get(t, 0) + 1
    logging.disable(logging.NOTSET)
    DD.BAO_NGAY[:] = goc
    kt('cả ngày mỗi người đúng một lượt gọi', len(dang) == 4 and all(len(i) == 1 for i in dang.values()), dang)
    kt('mỗi lượt kéo đúng 10 phút', all(i == 10 for i in so.values()), so)
    kt('báo nhanh đúng một lần mỗi người, hàm hỏng không làm hỏng việc', sorted(_bao) == [1, 2, 3, 5], _bao)
    kt('không bấm thì trượt', all(dong(t)['tt'] == 'lo' for t in dang))
    kt('có tin báo trượt', nen.db().execute("SELECT COUNT(*) FROM tb_tin WHERE tieu LIKE 'Bạn đã lỡ%'").fetchone()[0] == 4)
    kt('tin gọi tự hết khi quá giờ', nen.db().execute("SELECT COUNT(*) FROM tb_tin WHERE tieu LIKE 'Điểm danh: bấm%' AND doc=''").fetchone()[0] == 0)

    # ----- Tới giờ mà đang tạm dừng -----
    def hen(ten, g, truoc=None):
        d.execute('DELETE FROM diem_danh WHERE nv_id=?', (nv[ten],))
        nen.chen(d, 'diem_danh', {'nv_id': nv[ten], 'ngay': HOM, 'tt': 'hen', 'hen': f'{HOM}T{g}:00'})
        d.execute('INSERT OR REPLACE INTO dd_nhip VALUES(1,?)', (f"{HOM}T{truoc or phut_sau(g, -1)}:00",))
    lam_lai()
    vao('an')
    hen('an', '10:00')
    nen.chen(d, 'tam_dung', {'nv_id': nv['an'], 'ngay': HOM, 'tu': HOM + 'T09:50:00', 'den': ''})
    gio('10:00')
    DD.soi()
    r = dong('an')
    kt('đang tạm dừng thì chọn lại', r['tt'] == 'hen' and r['hen'] >= HOM + 'T10:00' and not r['goi'], r)
    hen('an', '17:15')
    gio('17:15')
    DD.soi()
    kt('tạm dừng tới hết ca thì miễn', dong('an')['tt'] == 'mien')
    d.execute('DELETE FROM tam_dung')

    # ----- Máy chủ nghỉ -----
    hen('an', '10:00')
    gio('10:06')
    DD.soi()
    r = dong('an')
    kt('hẹn đã qua hơn 5 phút thì chọn lại, không gọi bù', r['tt'] == 'hen' and r['hen'] >= HOM + 'T10:06', r)
    hen('an', '10:00')
    gio('10:04')
    DD.soi()
    r = dong('an')
    kt('trễ dưới 5 phút vẫn gọi, đủ thời hạn', r['tt'] == 'goi' and r['het'] == HOM + 'T10:14:00', r)
    gio('10:30')
    DD.soi()
    kt('máy chủ nghỉ trùm lên hạn thì miễn', dong('an')['tt'] == 'mien')
    hen('an', '11:00')
    gio('11:00')
    DD.soi()
    gio('11:05')
    DD.soi()  # nghỉ 5 phút nhưng đã chạy lại trước hạn
    kt('nghỉ ngắn, chạy lại trước hạn thì vẫn đang gọi', dong('an')['tt'] == 'goi')
    DD._goi = {}
    DD.khoi_tao()
    kt('mở lại máy chủ vẫn nhớ ai đang được gọi', (DD.dang_goi(1) or {}).get('con') == 300, DD.dang_goi(1))
    d.execute('INSERT OR REPLACE INTO dd_nhip VALUES(1,?)', (HOM + 'T11:09:00',))
    gio('11:10')
    DD.soi()
    kt('chạy đều thì hết hạn là trượt', dong('an')['tt'] == 'lo')

    # ----- Tạm dừng, kết thúc giữa lúc gọi; ra trước giờ hẹn -----
    hen('an', '14:00')
    gio('14:00')
    DD.soi()
    vao('an', '14:03', loai='ra')
    for p in range(1, 11):
        gio(phut_sau('14:00', p))
        DD.soi()
    kt('kết thúc giữa lúc gọi vẫn tính theo hạn', dong('an')['tt'] == 'lo')
    hen('an', '15:00')
    gio('14:30')
    DD.soi()
    kt('đã về trước giờ hẹn thì miễn', dong('an')['tt'] == 'mien')

    # ----- Đơn duyệt sau khi đã hẹn, ngày lễ, ngày nghỉ tuần -----
    lam_lai()
    vao('an')
    hen('an', '14:00')
    don('an', loai='phep', buoi='chieu')
    gio('14:00')
    DD.soi()
    kt('nghỉ phép chiều duyệt sau khi hẹn thì không gọi', dong('an')['tt'] == 'mien', dong('an'))
    lam_lai()
    vao('an')
    don('an', loai='phep', buoi='')
    gio('10:00')
    DD.soi()
    kt('nghỉ phép cả ngày không hẹn', dong('an') is None)
    lam_lai()
    vao('an')
    d.execute('INSERT INTO ngay_le VALUES(?,?)', (HOM, 'Ngày lễ thử'))
    DD.soi()
    kt('ngày lễ không hẹn', dong('an') is None)
    lam_lai()
    vao('an', ngay='2026-12-20')
    gio('10:00', '2026-12-20')
    DD.soi()
    kt('Chủ nhật không có lịch không hẹn', dong('an', '2026-12-20') is None)
    nen.db().close()


def qua_mang(m):
    """Phần gọi qua mạng: quyền, bấm, giải trình, cài đặt."""
    kt = m.kt
    chu, hr, tn, a, b, c, gd = (m.nguoi(i) for i in ('chu', 'hr', 'tn', 'a', 'b', 'c', 'gd'))

    def lenh(s, *t):
        q = m.db()
        with q:
            kq = q.execute(s, t).fetchall()
        q.close()
        return kq

    def dat(ten, tt, goi='', het='', hen=HOM + 'T16:07:00', ngay=HOM):
        q = m.db()
        with q:  # một lần ghi: vòng nền của máy chủ chạy 0,3 giây một nhịp, không được chen vào giữa
            q.execute('BEGIN IMMEDIATE')
            q.execute('DELETE FROM diem_danh WHERE nv_id=? AND ngay=?', (m.nv[ten], ngay))
            q.execute('INSERT OR REPLACE INTO diem_danh(nv_id,ngay,hen,goi,het,tt) VALUES(?,?,?,?,?,?)', (m.nv[ten], ngay, hen, goi and f'{ngay}T{goi}:00', het and f'{ngay}T{het}:00', tt))
            q.execute('INSERT OR REPLACE INTO dd_nhip VALUES(1,?)', (f'{ngay}T{goi or "08:30"}:00',))
        q.close()
        return lenh('SELECT id FROM diem_danh WHERE nv_id=? AND ngay=?', m.nv[ten], ngay)[0][0]

    def tt(ten, ngay=HOM):
        return lenh('SELECT tt FROM diem_danh WHERE nv_id=? AND ngay=?', m.nv[ten], ngay)[0][0]

    def cho(f):
        for _ in range(60):
            if f():
                return True
            time.sleep(.1)
        return False
    cai = '/tt/api/ns/cong/cai-dat'
    ma, r = hr.get(cai)
    kt('cài đặt: mặc định tắt, 10 phút', ma == 200 and r['dd_bat'] is False and r['dd_phut'] == 10, r)
    kt('nhân viên không đổi được cài đặt', a.post(cai, {'viec': 'diem_danh', 'bat': True, 'phut': 10})[0] == 403)
    kt('thời hạn ngoài 3 tới 30 bị từ chối', all(hr.post(cai, {'viec': 'diem_danh', 'bat': True, 'phut': p})[0] == 400 for p in (2, 31, '10', 5.5, None, True)))
    kt('bật phải là đúng, sai', hr.post(cai, {'viec': 'diem_danh', 'bat': 1, 'phut': 10})[0] == 400)
    m.gio(HOM + 'T08:30:00')
    for u in (a, b, c):
        kt('bắt đầu làm việc', u.post('/tt/api/ns/cong/cham', {'loai': 'vao'})[0] == 200)
    kt('HR bật được', hr.post(cai, {'viec': 'diem_danh', 'bat': True, 'phut': 10})[0] == 200)
    kt('có nhật ký đổi cài đặt', any('điểm danh ngẫu nhiên' in i['viec'] for i in chu.get('/tt/api/nhat-ky')[1].get('ds', [])), chu.get('/tt/api/nhat-ky')[1])
    kt('vòng nền tự hẹn cho người đang làm', cho(lambda: len(lenh("SELECT 1 FROM diem_danh WHERE tt='hen'")) == 3))

    # ----- Bí mật giờ hẹn -----
    for t in ('a', 'b', 'c'):
        dat(t, 'hen')
    duong = ['/tt/api/ns/dd/loi?moi=100', f"/tt/api/ns/dd/loi?nv={m.nv['a']}", f"/tt/api/ns/bang/o?nv={m.nv['a']}&ngay={HOM}", '/tt/api/tb/dem', '/tt/api/tb', '/tt/api/toi', '/tt/api/ns/cong/nay', cai, '/tt/api/ns/dem', '/tt/api/nhat-ky',
             f'/tt/api/ns/bang/ngay?ngay={HOM}', '/tt/api/ns/bang/thang?thang=2026-12', '/tt/api/van-phong', '/tt/api/ns/dd/loi?nv=toi']
    kt('các đường dùng để dò đều có thật', all(chu.get(i)[0] == 200 for i in duong), [(i, chu.get(i)[0]) for i in duong])
    lo = [(u, i) for u in (chu, hr, gd, tn, a) for i in duong if any(s in str(u.get(i)[1]) for s in ('16:07', "'hen'", "'tt': 'mien'"))]
    kt('giờ hẹn không lọt ra API nào', not lo, [i[1] for i in lo])
    kt('chưa gọi thì không có lượt', a.get('/tt/api/tb/dem')[1]['dd'] is None)
    ma, r = a.post('/tt/api/ns/dd/bam')
    kt('chưa gọi mà bấm thì câu báo không lộ gì', ma == 400 and 'không có lượt' in r['loi'], r)
    lenh("UPDATE diem_danh SET tt='mien'")
    kt('được miễn cũng báo y như vậy', a.post('/tt/api/ns/dd/bam') == (ma, r))

    # ----- Gọi, bấm -----
    dat('a', 'hen', hen=HOM + 'T10:00:00')
    m.gio(HOM + 'T10:00:00')
    kt('tới giờ thì gọi', cho(lambda: a.get('/tt/api/tb/dem')[1]['dd']))
    r = a.get('/tt/api/tb/dem')[1]
    kt('đếm ngược còn 600 giây', r['dd'] and r['dd']['con'] == 600 and r['dd_hoi'], r)
    kt('người khác không thấy lượt của a', b.get('/tt/api/tb/dem')[1]['dd'] is None)
    kt('có tin gấp kèm giờ hết', cho(lambda: 'trước 10:10' in str(a.get('/tt/api/tb')[1]['ds'])))
    ma, r = a.goi('POST', '/tt/api/ns/dd/bam', {}, {'User-Agent': 'Mozilla/5.0 (Linux; Android 14) Mobile'})
    kt('điện thoại bị từ chối, nói còn tới mấy giờ', ma == 403 and 'máy tính' in r['loi'] and '10:10' in r['loi'], r)
    kt('máy tự khai điện thoại cũng bị từ chối', a.post('/tt/api/ns/dd/bam', {'may': 'dt'})[0] == 403 and tt('a') == 'goi')
    lenh("INSERT OR REPLACE INTO cai_dat VALUES('chi_vp','true')")
    lenh("INSERT OR REPLACE INTO cai_dat VALUES('mang_vp','[\"10.9.9.0/24\"]')")
    ma, r = a.post('/tt/api/ns/dd/bam')
    kt('chỉ ở văn phòng: ngoài mạng bị từ chối', ma == 400 and 'mạng văn phòng' in r['loi'], r)
    lenh("DELETE FROM cai_dat WHERE khoa IN('chi_vp','mang_vp')")
    m.gio(HOM + 'T10:01:00')
    ma, r = a.post('/tt/api/ns/dd/bam')
    kt('bấm được', ma == 200 and r['moi'] and '10:01' in r['bao'], r)
    m.gio(HOM + 'T10:02:00')
    ma, r = a.post('/tt/api/ns/dd/bam')
    kt('bấm đúp trả kết quả cũ', ma == 200 and not r['moi'] and '10:01' in r['bao'], r)
    kt('bấm rồi thì hết gọi, tin tự đã đọc', a.get('/tt/api/tb/dem')[1]['dd'] is None and all(i['doc'] for i in a.get('/tt/api/tb')[1]['ds'] if i['loai'] == 'diem_danh'))

    # ----- Quá hạn, giải trình -----
    lb = dat('b', 'goi', '11:00', '11:10')
    m.gio(HOM + 'T11:09:00')  # vòng nền phải kịp chạy lúc 11:09, nếu không nó tưởng máy chủ vừa nghỉ và miễn cho b
    kt('vòng nền theo kịp giờ', cho(lambda: lenh('SELECT luc FROM dd_nhip')[0][0] == HOM + 'T11:09:00'))
    m.gio(HOM + 'T11:10:00')
    ma, r = b.post('/tt/api/ns/dd/bam')
    kt('quá hạn thì báo và chỉ cách giải trình', ma == 400 and 'giải trình' in r['loi'], r)
    lenh('INSERT OR REPLACE INTO dd_nhip VALUES(1,?)', HOM + 'T11:09:00')
    if not cho(lambda: tt('b') in ('lo', 'mien')) or tt('b') == 'mien':  # vòng nền chạy mỗi giây có thể tới trước dòng nhịp giả ở trên
        lenh("UPDATE diem_danh SET tt='lo' WHERE id=?", lb)
    kt('trượt', tt('b') == 'lo')
    ds = b.get('/tt/api/ns/dd/loi?nv=toi&loai=dd')[1]
    kt('b thấy lỗi của mình, gửi giải trình được, không tự xét được', len(ds['ds']) == 1 and ds['ds'][0]['duoc_gt'] and not ds['ds'][0]['duoc_xet'], ds)
    gt = '/tt/api/ns/dd/giai-trinh'
    kt('giải trình quá ngắn, quá dài, sai kiểu', all(b.post(gt, {'id': lb, 'nd': n})[0] == 400 for n in ('abc', 'x' * 501, None, 5, ['abcdef'])))
    kt('người khác không thấy lỗi của b', c.post(gt, {'id': lb, 'nd': 'Tôi đang họp'})[0] == 404 and a.post(gt, {'id': lb, 'nd': 'Tôi đang họp'})[0] == 404)
    kt('quản lý không giải trình hộ', tn.post(gt, {'id': lb, 'nd': 'Đang họp với khách'})[0] == 403)
    kt('b gửi giải trình', b.post(gt, {'id': lb, 'nd': 'Đang họp với khách ở phòng họp'})[0] == 200)
    kt('chỉ gửi một lần', b.post(gt, {'id': lb, 'nd': 'Đang họp với khách lần nữa'})[0] == 409)
    kt('quản lý trực tiếp nhận tin', 'giải trình' in str(tn.get('/tt/api/tb')[1]['ds']) and 'giải trình lỡ' not in str(gd.get('/tt/api/tb')[1]['ds']))
    kt('lọc giải trình chờ xem', tn.get('/tt/api/ns/dd/loi?loai=cho')[1]['tong'] == 1)

    # ----- Xem chéo, bỏ lỗi -----
    xet, nb = '/tt/api/ns/dd/xet', m.nv['b']
    kt('a không xem được của b', a.get(f'/tt/api/ns/dd/loi?nv={nb}')[0] == 404)
    kt('danh sách của a chỉ có a', {i['nv']['id'] for i in a.get('/tt/api/ns/dd/loi')[1]['tom']} == {m.nv['a']})
    kt('trưởng phòng không thấy phòng khác', m.nv['c'] not in {i['nv']['id'] for i in tn.get('/tt/api/ns/dd/loi')[1]['tom']})
    kt('không tự bỏ lỗi cho mình', b.post(xet, {'id': lb, 'bo': True, 'ly_do': 'tự bỏ'})[0] == 403 and tt('b') == 'lo')
    kt('người ngoài không bỏ được', c.post(xet, {'id': lb, 'bo': True, 'ly_do': 'bỏ hộ'})[0] == 404)
    kt('bỏ lỗi phải có lý do', tn.post(xet, {'id': lb, 'bo': True})[0] == 400)
    kt('bỏ hay giữ phải rõ', tn.post(xet, {'id': lb, 'bo': 'co', 'ly_do': 'abc'})[0] == 400)
    o = next(i for i in hr.get(f'/tt/api/ns/dd/loi?nv={nb}')[1]['tom'])
    kt('đếm trượt trước khi bỏ', o['dd_goi'] == 1 and o['dd_lo'] == 1 and o['dd_bo'] == 0, o)

    def dau():
        ds = hr.get(f'/tt/api/ns/bang/thang?thang=2026-12&nv={nb}')[1]['ds']
        return ds[0]['ngay'][HOM].get('dd_lo')
    kt('ô bảng công có dấu', dau() == 1)
    cong = hr.get(f'/tt/api/ns/bang/thang?thang=2026-12&nv={nb}')[1]['ds'][0]['tong']
    kt('quản lý bỏ lỗi có lý do', tn.post(xet, {'id': lb, 'bo': True, 'ly_do': 'Có họp khách thật'})[0] == 200)
    o = next(i for i in hr.get(f'/tt/api/ns/dd/loi?nv={nb}')[1]['tom'])
    kt('bỏ rồi thì không đếm là trượt', o['dd_lo'] == 0 and o['dd_bo'] == 1, o)
    kt('dấu ở bảng công mất', dau() is None)
    kt('không đổi công', cong == hr.get(f'/tt/api/ns/bang/thang?thang=2026-12&nv={nb}')[1]['ds'][0]['tong'])
    kt('có nhật ký bỏ lỗi', 'Bỏ lỗi điểm danh' in str(chu.get('/tt/api/nhat-ky')[1]))
    kt('b được báo kết quả', 'đã được bỏ' in str(b.get('/tt/api/tb')[1]['ds']))
    lt = dat('tn', 'lo', '11:00', '11:10')
    kt('trưởng phòng không tự bỏ lỗi mình', tn.post(xet, {'id': lt, 'bo': True, 'ly_do': 'tự bỏ'})[0] == 403)
    kt('HR giữ nguyên được', hr.post(xet, {'id': lt, 'bo': False})[0] == 200 and tn.get('/tt/api/ns/dd/loi?nv=toi&loai=dd')[1]['ds'][0]['bo_luc'])
    lh = dat('hr', 'lo', '11:00', '11:10')
    kt('HR không tự bỏ lỗi mình, Chủ thì bỏ được', hr.post(xet, {'id': lh, 'bo': True, 'ly_do': 'tự bỏ'})[0] == 403 and chu.post(xet, {'id': lh, 'bo': True, 'ly_do': 'đi gửi hồ sơ'})[0] == 200)
    lc = dat('c', 'lo', '11:00', '11:10', ngay='2026-12-14')
    kt('quá 7 ngày không giải trình được', c.post(gt, {'id': lc, 'nd': 'Tôi quên mất'})[0] == 400)
    lc = dat('c', 'lo', '11:00', '11:10', ngay='2026-12-15')
    kt('đúng 7 ngày còn giải trình được', c.get('/tt/api/ns/dd/loi?nv=toi&loai=dd')[1]['ds'][0]['duoc_gt'] and c.post(gt, {'id': lc, 'nd': 'Tôi quên mất'})[0] == 200)

    # ----- Lịch sử lỗi -----
    lenh("INSERT INTO cham(nv_id,ngay,luc,loai,vp,tao) VALUES(?,?,?,?,1,'x')", nb, '2026-12-21', '2026-12-21T09:00:00', 'vao')
    r = hr.get(f'/tt/api/ns/dd/loi?nv={nb}&moi=100')[1]
    ngay = {(i['ngay'], i['loai']) for i in r['ds']}
    kt('đi trễ và quên bấm giờ cùng ngày', {('2026-12-21', 'muon'), ('2026-12-21', 'quen')} <= ngay, ngay)
    kt('ngày không chấm là vắng', ('2026-12-18', 'vang') in ngay and ('2026-12-20', 'vang') not in ngay)
    kt('hôm nay chưa kết luận vắng, quên', not {(HOM, 'vang'), (HOM, 'quen')} & ngay)
    o = r['tom'][0]
    kt('tóm tắt khớp danh sách', o['lan_muon'] == r['so']['muon'] and o['quen'] == r['so']['quen'] == 1 and o['so_ngay_phai_lam'] > o['ngay_du'], (o, r['so']))
    p1, p2 = (hr.get(f'/tt/api/ns/dd/loi?moi=10&trang={i}')[1] for i in (1, 2))
    kt('phân trang', len(p1['ds']) == 10 and p1['tong'] == p2['tong'] and p1['ds'] != p2['ds'])
    kt('tham số sai bị từ chối', all(hr.get('/tt/api/ns/dd/loi?' + i)[0] == 400 for i in ('loai=xx', 'moi=7', 'thang=2026', 'trang=-1', 'nv=abc')))
    kt('chưa đăng nhập', type(a)(m.cong).get('/tt/api/ns/dd/loi')[0] == 401)
    kt('người không có hồ sơ xem của mình thì rỗng', m.nguoi('la').get('/tt/api/ns/dd/loi?nv=toi')[1]['tong'] == 0)

    # ----- Tắt giữa chừng -----
    dat('a', 'hen')
    dat('c', 'hen', hen=HOM + 'T11:20:00')
    m.gio(HOM + 'T11:20:00')
    kt('đang gọi c', cho(lambda: c.get('/tt/api/tb/dem')[1]['dd']))
    kt('tắt', chu.post(cai, {'viec': 'diem_danh', 'bat': False, 'phut': 10})[0] == 200)
    r = c.get('/tt/api/tb/dem')[1]
    kt('tắt giữa chừng: hẹn và gọi đều thành miễn', tt('a') == tt('c') == 'mien' and r['dd'] is None and not r['dd_hoi'], r)
    m.gio(HOM + 'T11:40:00')
    time.sleep(1.5)
    kt('tắt rồi không ghi lỗi', tt('c') == 'mien')



# Hộp điểm danh: chạy mã thật của loi/web/js/diem-danh.js trong Node, trình duyệt giả tối thiểu. Mỗi lần nap() là một lần tải lại trang, kho nhớ của máy còn nguyên
HOP = r"""
const fs = require('fs'), vm = require('vm'), ma = fs.readFileSync(process.argv[2], 'utf8'), kq = [], kt = (t, d) => kq.push([t, !!d]);
const nap = (diDong, kho, goi) => {
  const mo = new Set(), el = () => ({ dataset: {}, style: {}, classList: { toggle() { } }, nghe: {}, focus() { }, setAttribute() { }, append() { }, remove() { mo.delete(this); }, close() { mo.delete(this); }, showModal() { mo.add(this); }, isConnected: true, addEventListener(k, f) { this.nghe[k] = f; } });
  const c = { document: { documentElement: { dataset: { ma: 'tt' } }, body: el(), createElement: el, addEventListener() { } }, addEventListener() { }, localStorage: { getItem: k => kho[k] ?? null, setItem: (k, v) => { kho[k] = String(v); } }, setInterval: () => 0, clearInterval() { }, Date,
    api: { post: async u => { goi.push(u); return { bao: '' }; } }, App: { me: {}, diDong, toast() { } }, $: () => el(), $$: () => [...mo], icon: () => '', html: () => '', ve() { }, on: (h, ev, s, f) => { h.nghe[s] = f; } };
  vm.createContext(c); vm.runInContext(ma, c); return { mo, App: c.App };
};
const luot = { id: 7, het: '2026-12-22T10:10:00', con: 600, tong: 600 }, esc = { key: 'Escape', preventDefault() { }, stopPropagation() { } };
for (const [cach, tat] of [['nút Tắt', h => h.nghe['[data-dd-dong]']()], ['phím Esc', h => h.nghe.keydown(esc)], ['nút Lùi', h => h.thuDong()]]) {
  const kho = {}, goi = []; let t = nap(true, kho, goi); t.App.diemDanh(luot); const co = t.mo.size === 1; tat([...t.mo][0]);
  kt('điện thoại: tắt được bằng ' + cach, co && !t.mo.size); t = nap(true, kho, goi); t.App.diemDanh({ ...luot, con: 500 }); kt('tải lại trang không hỏi lại lượt đã tắt, ' + cach, !t.mo.size);
  t.App.diemDanh({ ...luot, id: 8 }); kt('lượt hôm sau vẫn hỏi, ' + cach, t.mo.size === 1); kt('tắt không gửi gì lên máy chủ, không ghi là đã điểm danh, ' + cach, !goi.length && !kho['dd-xong']);
}
const kho = { 'dd-tat': '7' }, goi = [], m = nap(false, kho, goi); m.App.diemDanh(luot); const h = [...m.mo][0]; kt('máy tính vẫn hỏi', h); h.nghe.keydown(esc); h.thuDong(); kt('máy tính: Esc, nút Lùi không đóng được khi còn giờ', m.mo.size === 1);
console.log(JSON.stringify(kq));
"""


def hop_dien_thoai(kt):
    node = shutil.which('node')
    if not node:
        return print('Không có Node: CHƯA thử hộp điểm danh trên điện thoại')
    r = subprocess.run([node, '-', os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'loi', 'web', 'js', 'diem-danh.js')], input=HOP, capture_output=True, text=True, encoding='utf-8', timeout=60)
    kq = json.loads(r.stdout) if r.stdout.strip() else []
    kt('chạy được phần thử hộp điểm danh', len(kq) == 14, r.stderr)
    for ten, dung in kq:
        kt(ten, dung)


if __name__ == '__main__':
    os.environ['HP_DD_NHIP'] = '0.3'
    with May(8733) as m:
        thuat_toan(m.kt)
        hop_dien_thoai(m.kt)
        shutil.rmtree(TAM, ignore_errors=True)
        qua_mang(m)
