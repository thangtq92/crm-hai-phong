"""Chuyển khách từ landing sang dự án bán hàng (chuyen_khach.py, YC-142), qua Trung tâm và dự án thật chép từ kho: chuyển tay, tự chuyển, dự án tắt, bấm hai lần cùng lúc, người không có quyền, dự án Dịch vụ.
Chạy: python3 -X utf8 -B trung_tam/kiem/chuyen_khach_kiem.py"""
import http.client
import json
import os
import shutil
import sqlite3
import sys
import threading
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.dirname(os.path.abspath(__file__))]
from ns_chung import May  # noqa: E402

G, F, C, TRANG = '/tt/api/khach-web', '/tt/api/khach-web/form', '/tt/api/khach-web/chuyen', 'https://trang.thu.vn'
os.environ['HP_PROXY'] = '1'


class MayDuAn(May):
    CAC = ('thezela', 'eia')

    def gio(self, s):
        self.da = os.path.join(self.tam, 'du_an')
        for x in (*self.CAC, '_mau'):
            if not os.path.isdir(os.path.join(self.da, x)):
                shutil.copytree(os.path.join(GOC, 'du_an', x), os.path.join(self.da, x), ignore=shutil.ignore_patterns('__pycache__', 'lich-su'))
        return super().gio(s)


with MayDuAn(1) as m:
    kt, chu, a, b = m.kt, m.nguoi('chu'), m.nguoi('a'), m.nguoi('b')
    ia = a.get('/tt/api/toi')[1]['user']['id']
    for x in m.CAC:
        chu.post('/tt/api/du-an/bat', {'ma': x, 'bat': True})
    tt = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    da = dict(tt.execute('SELECT ma,id FROM du_an'))
    ban = lambda s, *t: sqlite3.connect(os.path.join(m.tam, 'thezela', 'crm.db'), timeout=10).execute(s, t).fetchall()  # noqa: E731
    dem = lambda sdt: ban('SELECT COUNT(*) FROM customers WHERE phone=?', sdt)[0][0]  # noqa: E731
    lan = iter(range(1, 200))

    def gui(ma, **k):
        c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
        c.request('POST', f'/nhan/{ma}', json.dumps({'ten': 'Khách Thử', 'nhu_cau': 'Cần báo giá', 'trang': TRANG, 'utm_campaign': 'camp', 'dong_y': True, **k}).encode(), {'Origin': TRANG, 'X-Forwarded-For': f'203.0.113.{next(lan)}', 'X-Forwarded-Proto': 'https', 'Content-Type': 'text/plain'})
        r = c.getresponse()
        r.read()
        c.close()
        return r.status

    def form(ten, d, **k):
        return chu.post(F, {'ten': ten, 'trang': [TRANG], 'nguoi': [ia], 'du_an_id': d, **k})[1]

    khach = lambda f: chu.get(f"{G}?form={f['id']}")[1]['ds']  # noqa: E731

    def cho(dk, giay=15):
        het = time.time() + giay
        while time.time() < het:
            if dk():
                return True
            time.sleep(.1)
        return False

    f1 = form('Trang bán', da['thezela'])
    kt('mặc định không tự chuyển', chu.get(F)[1]['ds'][0]['tu_chuyen'] == 0)
    gui(f1['ma'], sdt='0977000001')
    k = khach(f1)[0]
    kt('khách của nơi gắn dự án bán hàng có nút chuyển, chưa tự sang', k['chuyen'] == 'gui' and dem('0977000001') == 0, k)
    kt('người không được xem nơi nhận thì không chuyển được', b.post(C, {'id': k['id']})[0] in (403, 404) and dem('0977000001') == 0)
    kq, th = [], [threading.Thread(target=lambda: kq.append(m.nguoi('a').post(C, {'id': k['id']}))) for _ in range(4)]
    [t.start() for t in th]
    [t.join() for t in th]
    kt('bốn người bấm cùng lúc: một khách, cùng một kết quả', [r[0] for r in kq] == [200] * 4 and len({r[1]['id'] for r in kq}) == 1 and sum(r[1]['lan_nay'] for r in kq) == 1 and dem('0977000001') == 1, kq)
    k = khach(f1)[0]
    kt('ghi đã chuyển, có chỗ mở đúng khách', (k['chuyen'], k['da_ma'], k['da_moi']) == ('xong', 'thezela', 1) and ban('SELECT phone FROM customers WHERE id=?', k['da_id']) == [('0977000001',)], k)
    dong = lambda: ban("SELECT COUNT(*) FROM activities WHERE customer_id=? AND content LIKE '%landing%'", k['da_id'])[0][0]  # noqa: E731
    d0 = dong()
    a.post(C, {'id': k['id']})
    kt('bấm lại không ghi thêm gì', dong() == d0)
    gui(f1['ma'], sdt='0977000001', nhu_cau='Hỏi thêm phí giao')
    k = khach(f1)[0]
    kt('khách gửi thêm thì mời chuyển tiếp, sang đúng hồ sơ cũ', k['chuyen'] == 'lai' and a.post(C, {'id': k['id']})[1]['id'] == k['da_id'] and dong() == d0 + 1 and dem('0977000001') == 1, k)
    gui(f1['ma'], email='x@thu.vn')
    k = khach(f1)[0]
    kt('khách chỉ để email: nói rõ lý do', a.post(C, {'id': k['id']})[0] == 400 and 'số điện thoại' in a.post(C, {'id': k['id']})[1]['loi'])

    # Dự án tắt: khách ở nguyên, có câu lỗi, bật lại thì chuyển được
    gui(f1['ma'], sdt='0977000002')
    k = khach(f1)[0]
    chu.post('/tt/api/du-an/bat', {'ma': 'thezela', 'bat': False})
    r = a.post(C, {'id': k['id']})
    k2 = khach(f1)[0]
    kt('dự án tắt thì báo nguyên câu, khách ở nguyên', r[0] == 503 and 'đang tắt' in r[1]['loi'] and k2['chuyen'] == 'gui' and 'đang tắt' in k2['da_loi'], (r, k2))

    # Tự chuyển
    f2 = form('Trang tự chuyển', da['thezela'], tu_chuyen=True)
    kt('landing không phải chờ dự án: vẫn báo đã nhận khi dự án tắt', gui(f2['ma'], sdt='0977000003') == 200 and cho(lambda: 'đang tắt' in khach(f2)[0]['da_loi']), khach(f2))
    chu.post('/tt/api/du-an/bat', {'ma': 'thezela', 'bat': True})
    gui(f2['ma'], sdt='0977000004')
    kt('khách mới tự sang, khách hỏng lần trước được thử lại', cho(lambda: all(x['chuyen'] == 'xong' and not x['da_loi'] for x in khach(f2))) and [dem('0977000003'), dem('0977000004')] == [1, 1], khach(f2))
    kt('nơi không bật thì không tự chuyển', dem('0977000002') == 0 and khach(f1)[0]['chuyen'] == 'gui' and a.post(C, {'id': k['id']})[0] == 200)

    # Bật sau khi đã có khách: chỉ khách gửi từ lúc bật mới tự sang
    f5 = form('Trang bật sau', da['thezela'])
    gui(f5['ma'], sdt='0977000021')
    time.sleep(1.1)
    chu.post(F, {'id': f5['id'], 'ten': 'Trang bật sau', 'trang': [TRANG], 'nguoi': [ia], 'du_an_id': da['thezela'], 'tu_chuyen': True})
    gui(f5['ma'], sdt='0977000022')
    kt('bật tự chuyển thì khách cũ không bị đẩy theo', cho(lambda: dem('0977000022') == 1) and dem('0977000021') == 0, khach(f5))
    # Nhiều khách bị dự án từ chối hẳn không được chặn khách thật
    chu.post('/tt/api/du-an/bat', {'ma': 'thezela', 'bat': False})
    gui(f5['ma'], sdt='0977000023')
    kt('khách thật chờ vì dự án tắt', cho(lambda: khach(f5)[0]['da_loi']))
    with tt:
        tt.executemany("INSERT INTO kw_khach(form_id,ten,sdt,dong_y,luc,cuoi) VALUES(?,'Xa',?,1,?,?)", [(f5['id'], f'+4477000{i:05}', khach(f5)[0]['luc'], khach(f5)[0]['luc']) for i in range(60)])
    chu.post('/tt/api/du-an/bat', {'ma': 'thezela', 'bat': True})
    gui(f5['ma'], sdt='0977000024')
    kt('60 số bị từ chối không chặn khách thật đang chờ', cho(lambda: dem('0977000023') == 1 and dem('0977000024') == 1, 30), dem('0977000023'))
    cho(lambda: tt.execute('SELECT COUNT(*) FROM kw_khach WHERE hong_luot>0').fetchone()[0] == 60)
    kt('số bị từ chối hẳn thì ghi lại, không gọi đi gọi lại', tt.execute('SELECT COUNT(*) FROM kw_khach WHERE hong_luot=luot').fetchone()[0] == 60)
    # Gửi dồn cùng một số: hồ sơ ở dự án không bị bơm ghi chú
    s5 = '0977000025'
    ghi_chu = lambda: ban("SELECT COUNT(*) FROM activities a JOIN customers c ON c.id=a.customer_id WHERE c.phone=? AND a.content LIKE '%landing%'", s5)[0][0]  # noqa: E731
    for i in range(12):
        gui(f5['ma'], sdt=s5, nhu_cau=f'Nội dung {i}')
        time.sleep(.15)
    time.sleep(1)
    kt('gửi 12 lần nội dung khác nhau: hồ sơ thêm nhiều nhất 3 dòng', 1 <= ghi_chu() <= 3, ghi_chu())
    n5 = next(x for x in khach(f5) if x['sdt'] == s5)
    kt('quá số lượt tự chuyển thì chờ người bấm', n5['chuyen'] == 'lai' and a.post(C, {'id': n5['id']})[0] == 200, n5)
    gui(f5['ma'], sdt=s5, nhu_cau='Nội dung 1')
    kt('gửi lại đúng nội dung cũ thì không mời chuyển nữa', next(x for x in khach(f5) if x['sdt'] == s5)['chuyen'] == 'xong')

    # Xóa khách cuối rồi có khách mới: số dòng được cấp lại, không được nhầm sang người cũ
    gui(f1['ma'], sdt='0977000031')
    k = khach(f1)[0]
    a.post(C, {'id': k['id']})
    chu.post(G + '/xoa', {'id': k['id']})
    gui(f1['ma'], sdt='0977000032')
    k2 = khach(f1)[0]
    r = a.post(C, {'id': k2['id']})
    kt('số dòng cấp lại vẫn chuyển đúng người', k2['id'] == k['id'] and r[1]['moi'] and dem('0977000032') == 1 and ban('SELECT phone FROM customers WHERE id=?', r[1]['id']) == [('0977000032',)], (k['id'], k2['id'], r))
    kt('không gửi mã nội bộ ra trình duyệt', 'ma_gui' not in k2)

    # Dự án Dịch vụ, không gắn dự án
    f3, f4 = form('Trang dịch vụ', da['eia'], tu_chuyen=True), form('Không gắn', None, tu_chuyen=True)
    gui(f3['ma'], sdt='0977000005')
    gui(f4['ma'], sdt='0977000006')
    kt('không gắn dự án bán hàng thì không có nút, gọi thẳng cũng bị từ chối', [khach(f)[0]['chuyen'] for f in (f3, f4)] == ['', ''] and [a.post(C, {'id': khach(f)[0]['id']})[0] for f in (f3, f4)] == [400, 400])
    kt('không gắn dự án, hay gắn dự án Dịch vụ, thì không bật được tự chuyển', [f['tu_chuyen'] for f in chu.get(F)[1]['ds'] if f['id'] in (f3['id'], f4['id'])] == [0, 0])
    kt('số lạ, thiếu số thì từ chối', [a.post(C, d)[0] for d in ({}, {'id': 'x'}, {'id': 999999})] == [400, 400, 404])
    vet = json.dumps(tt.execute('SELECT * FROM nhat_ky').fetchall(), ensure_ascii=False, default=str)
    kt('nhật ký có việc chuyển, không có tên hay số khách', 'Tự chuyển khách số' in vet and 'Khách Thử' not in vet and '09770000' not in vet)
