"""Kiểm phần Nhân viên dùng gì, lịch sử truy cập: cộng đúng, tách lượt, chỉ quản trị xem, không tin phía gửi. Chạy: python -X utf8 -B trung_tam/kiem/su_dung_kiem.py"""
import datetime as dt
import io
import os
import sqlite3
import sys
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import nen, su_dung as sd  # noqa: E402

with May(8728) as m:
    nay = dt.date.today()
    luc = lambda gio, lui=0: f'{nay - dt.timedelta(days=lui)}T{gio}'  # noqa: E731

    # ---------- Phần ghi, trên tệp riêng ----------
    nen.DB_PATH = os.path.join(m.tam, 'rieng', 'crm.db')
    os.makedirs(os.path.dirname(nen.DB_PATH))
    c = sd.mo()
    sd.ghi(c, 1, '10.0.0.1', 'Chrome', 0, 'tt', [('nhat-ky', 1, 60, 0)], luc('09:01:00'))
    sd.ghi(c, 1, '10.0.0.1', 'Chrome', 0, 'tt', [('nhat-ky', 0, 60, 2), ('nhan-su', 1, 30, 1)], luc('09:02:30'))
    p = c.execute('SELECT * FROM phien').fetchall()
    m.kt('hai lượt gửi sát nhau là một lượt truy cập', len(p) == 1 and (p[0]['giay'], p[0]['lan'], p[0]['viec']) == (150, 2, 3), [dict(r) for r in p])
    m.kt('giờ vào lùi đúng số giây đã dùng', p[0]['dau'] == luc('09:00:00'), p[0]['dau'])
    m.kt('ở nguyên một màn thì không thêm dòng', [(r['man'], r['giay'], r['viec']) for r in c.execute('SELECT * FROM mo ORDER BY id')] == [('nhat-ky', 120, 2), ('nhan-su', 30, 1)])
    sd.ghi(c, 1, '10.0.0.1', 'Chrome', 0, 'tt', [('nhat-ky', 1, 5, 0)], luc('09:32:00'))
    m.kt('nghỉ dưới 30 phút vẫn là lượt cũ', c.execute('SELECT COUNT(*) FROM phien').fetchone()[0] == 1)
    sd.ghi(c, 1, '10.0.0.1', 'Chrome', 0, 'tt', [('nhat-ky', 1, 5, 0)], luc('10:03:00'))
    sd.ghi(c, 1, '10.0.0.1', 'Safari', 1, 'tt', [('nhat-ky', 1, 5, 0)], luc('10:03:10'))
    m.kt('nghỉ quá 30 phút, đổi máy là lượt mới', c.execute('SELECT COUNT(*) FROM phien').fetchone()[0] == 3)
    m.kt('bảng tổng khớp lượt truy cập', tuple(c.execute('SELECT SUM(giay),SUM(lan),SUM(viec) FROM dung').fetchone()) == tuple(c.execute('SELECT SUM(giay),SUM(lan),SUM(viec) FROM phien').fetchone()))
    sd.ghi(c, 1, '10.0.0.1', 'Chrome', 0, 'tt', [('nhat-ky', 1, 5, 0)], luc('10:00:00', 100))
    sd.ghi(c, 1, '10.0.0.1', 'Chrome', 0, 'tt', [('nhat-ky', 1, 5, 0)], luc('10:00:00', 400))
    sd.don(c)
    m.kt('quá 90 ngày bỏ chi tiết, quá 365 ngày bỏ cả tổng', [c.execute(q).fetchone()[0] for q in ('SELECT COUNT(*) FROM mo', 'SELECT COUNT(*) FROM phien', 'SELECT COUNT(DISTINCT ngay) FROM dung')] == [5, 4, 2])
    c.close()

    # ---------- Trên máy chủ thật ----------
    chu, a, b = m.nguoi('chu'), m.nguoi('a'), m.nguoi('b')
    m.kt('chưa đăng nhập thì 401', Nguoi(m.cong).post('/tt/api/dung', {'ma': 'tt', 'ds': []})[0] == 401)
    m.kt('nhân viên gửi được', a.post('/tt/api/dung', {'ma': 'tt', 'may': 'Chrome', 'dt': False, 'tk_id': 1, 'ds': [['don-tu', 1, 40, 1], ['bang-cong', 1, 20, 0]]})[0] == 200)
    b.post('/tt/api/dung', {'ma': 'tt', 'may': '<b>la</b>', 'dt': True, 'ds': [['don-tu', 99999, 99999, 99999]]})
    for ten, than in (('mã dự án lạ', {'ma': '../x', 'ds': []}), ('tên màn lạ', {'ma': 'tt', 'ds': [['<script>', 1, 1, 0]]}), ('số âm', {'ma': 'tt', 'ds': [['don-tu', 1, -5, 0]]}), ('số là chữ', {'ma': 'tt', 'ds': [['don-tu', '1', 5, 0]]}),
                      ('không phải danh sách', {'ma': 'tt', 'ds': 'x'}), ('gói quá dài', {'ma': 'tt', 'ds': [], 'x': 'a' * 5000})):
        r = a.post('/tt/api/dung', than)
        m.kt(ten + ' bị từ chối', r[0] == 400, r)
    m.kt('dự án không được vào thì 403', a.post('/tt/api/dung', {'ma': 'an-cung', 'ds': [['don', 1, 1, 0]]})[0] == 403)
    for _ in range(50):
        ma, d = chu.get('/tt/api/dung/tong')
        if ma == 200 and d['so']['nguoi'] == 2:
            break
        time.sleep(.1)
    ng = {n['ten']: n for n in d['nguoi']}
    m.kt('tính cho người đang đăng nhập, không theo số gửi lên', (ng['Người a']['giay'], ng['Người a']['lan'], ng['Người a']['viec'], ng['Người chu']['giay']) == (60, 2, 1, 0), d['nguoi'])
    m.kt('số quá lớn bị chặn trần', (ng['Người b']['giay'], ng['Người b']['lan'], ng['Người b']['viec']) == (sd.GIAY_GOI, 60, 200), ng['Người b'])
    m.kt('tên màn tiếng Việt, xếp theo thời gian', ng['Người a']['hay'] == ['Đơn từ', 'Bảng công'] and d['man'][0]['ten'] == 'Đơn từ' and d['man'][0]['nguoi'] == 2, d['man'])
    m.kt('đang dùng có đủ hai người và màn đang mở', {n['ten']: n['man'] for n in d['dang']} == {'Người a': 'Bảng công', 'Người b': 'Đơn từ'}, d['dang'])
    m.kt('tính năng chưa ai mở không gồm màn đã mở', 'Sổ lỗi' in [x['ten'] for x in d['chua']] and 'Đơn từ' not in [x['ten'] for x in d['chua']])
    m.kt('lưới giờ cộng đủ', sum(map(sum, d['luoi'])) == d['so']['giay'] == 360 and sum(d['luoi'][nay.weekday()]) == 360)
    m.kt('người chưa vào lần nào', ng['Người c']['cuoi'] == '' and ng['Người c']['lau'], ng['Người c'])
    m.kt('lọc theo tên, không phân biệt hoa thường', [n['ten'] for n in chu.get('/tt/api/dung/tong?q=NG%C6%AF%E1%BB%9CI%20A')[1]['nguoi']] == ['Người a'])
    m.kt('lọc dự án khác thì không có số', chu.get('/tt/api/dung/tong?ma=an-cung')[1]['so']['giay'] == 0)
    ma, t = chu.get(f'/tt/api/dung/truy-cap?tu={nay - dt.timedelta(days=1)}&den={nay}')  # vừa qua nửa đêm thì lượt này tính từ hôm trước
    m.kt('danh sách truy cập có lượt của a, b và lần đăng nhập trước đó', ma == 200 and {r['ten'] for r in t['ds'] if r['id']} == {'Người a', 'Người b'}, t)
    m.kt('trình duyệt lạ không lưu nguyên chữ gửi lên', [(r['may'], r['dt']) for r in t['ds'] if r['ten'] == 'Người b' and r['id']] == [('Trình duyệt khác', 1)], t['ds'])
    m.kt('lọc truy cập theo địa chỉ', chu.get('/tt/api/dung/truy-cap?tu=' + str(nay - dt.timedelta(days=1)) + '&q=127.0.0')[1]['tong'] >= 2 and chu.get('/tt/api/dung/truy-cap?q=9.9.9')[1]['tong'] == 0)

    # Nơi mới, ngoài giờ, đăng nhập từ trước khi có thống kê
    db = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    ida = db.execute("SELECT id FROM tai_khoan WHERE ten_dang_nhap='a'").fetchone()[0]
    db.executemany("INSERT INTO nhat_ky(tai_khoan_id,viec,chi_tiet,luc) VALUES(?,'Đăng nhập',?,?)", [(ida, 'Từ máy 1.2.3.4', luc('08:00:00', i)) for i in range(20, 45)])
    db.commit()
    s = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'su-dung.db'), timeout=10, isolation_level=None)
    s.row_factory = sqlite3.Row
    sd.ghi(s, ida, '1.2.3.9', 'Chrome', 0, 'tt', [('don-tu', 1, 60, 0)], luc('10:00:00', 5))
    sd.ghi(s, ida, '7.7.7.7', 'Chrome', 0, 'tt', [('don-tu', 1, 60, 0)], luc('22:10:00', 4))
    s.close()
    tu = nay - dt.timedelta(days=60)
    d = chu.get(f'/tt/api/dung/truy-cap?tu={tu}&den={nay}&q=ng%C6%B0%E1%BB%9Di%20a&moi=10')[1]
    la = {r['ip']: r['la'] for r in d['ds']}
    m.kt('cùng mạng cũ thì không báo, mạng lạ và khuya thì báo', la.get('1.2.3.9') == [] and sorted(la.get('7.7.7.7', [])) == ['ngoai_gio', 'noi_moi'], la)
    m.kt('có cả lần đăng nhập trước khi thống kê', d['tong'] == 3 + 25, d['tong'])
    het, tr = [], 1
    while len(het) < d['tong'] and tr < 9:
        het += [r['dau'] for r in chu.get(f'/tt/api/dung/truy-cap?tu={tu}&den={nay}&q=ng%C6%B0%E1%BB%9Di%20a&moi=10&trang={tr}')[1]['ds']]
        tr += 1
    m.kt('lật trang không sót, không lặp, đúng thứ tự', len(het) == len(set(het)) == d['tong'] and het == sorted(het, reverse=True), het)
    ma, d = chu.get(f'/tt/api/dung/nguoi?id={ida}&tu={tu}&den={nay}')
    m.kt('xem một người', ma == 200 and d['man'][0]['ten'] == 'Đơn từ' and sum(d['gio']) == 180 and len(d['luot']) == 20 and d['luot'][0]['moc'][-1]['ten'] == 'Bảng công', d)
    for loai, chu_ in (('dung', 'Người a'), ('truy-cap', 'Nơi mới')):
        ma, f = chu.get(f'/tt/api/dung/excel?loai={loai}&tu={tu}&den={nay}')
        m.kt(f'Excel {loai}', ma == 200 and chu_ in zipfile.ZipFile(io.BytesIO(f)).read('xl/worksheets/sheet1.xml').decode(), ma)

    # ---------- Quyền và số liệu sai ----------
    DS = ('tong', 'truy-cap', f'nguoi?id={ida}', 'excel')
    m.kt('quản trị nhân sự xem được', all(m.nguoi('hr').get('/tt/api/dung/' + k)[0] == 200 for k in DS))
    for t in ('a', 'tn', 'gd'):
        n = m.nguoi(t)
        m.kt(f'{t} không xem được', [n.get('/tt/api/dung/' + k)[0] for k in DS] == [403] * 4)
    m.kt('số sai trả 400, không vỡ', [chu.get('/tt/api/dung/' + k)[0] for k in ('tong?tu=x', 'tong?tu=2020-01-01&den=2026-01-01', 'truy-cap?trang=a', 'nguoi?id=x', 'tong?ma=%27', 'truy-cap?tu=2026-02-02&den=2026-01-01')] == [400] * 6)
    m.kt('tài khoản không có thì 404', chu.get('/tt/api/dung/nguoi?id=9999')[0] == 404)
    for i in range(sd.MOI_GIO + 5):
        ma, _ = b.post('/tt/api/dung', {'ma': 'tt', 'ds': [['bang-cong', 1, 0, 0]]})
    time.sleep(1)
    n = next(r for r in chu.get('/tt/api/dung/tong')[1]['nguoi'] if r['ten'] == 'Người b')
    m.kt('gửi dồn dập thì thôi đếm nhưng không báo lỗi', ma == 200 and n['lan'] <= 60 + sd.MOI_GIO, n['lan'])
