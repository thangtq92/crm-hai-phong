"""Bản đồ giao hàng: số phải bằng SQL tính riêng ở đây, không lộ danh tính, đúng quyền, đệm không giữ số cũ."""
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SDT, DC, TEN = '0900000001', '12 Ngõ Kiểm Thử', 'Người Nhận Thử'
# Địa chỉ -> tỉnh mong đợi. Tên phường, đường trùng tên tỉnh không được lấy nhầm khi có tỉnh thật ở cuối
DIA_CHI = (('12 Nguyễn Huệ, Quận 1, TP.HCM', 'TP. Hồ Chí Minh'), ('Xa lộ Hà Nội, Thủ Đức, Tp Hồ Chí Minh', 'TP. Hồ Chí Minh'), ('so 5 thon dong xa hai hau nam dinh', 'Ninh Bình'),
           ('Phường Hòa Bình, Biên Hòa, Đồng Nai, Việt Nam', 'Đồng Nai'), ('Số 1 đường Láng, HN', 'Hà Nội'), ('Vĩ Dạ, Thừa Thiên Huế', 'Huế'), ('Buôn Ma Thuột, Đăk Lăk', 'Đắk Lắk'),
           ('Yên Lạc, Vĩnh Phúc', 'Phú Thọ'), ('Bà Rịa - Vũng Tàu', 'TP. Hồ Chí Minh'), ('12 Nguyễn Huệ', None), ('nhà bà Tư cạnh chợ', None), ('', None),
           ('đường Hà Nội cạnh nhà văn hóa thôn 5 xã Phú An', None))


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    ng = lambda n: t.sql("SELECT date('now','localtime',?)", f'{n:+d} day')[0][0]
    ky = dict(tu=ng(-20), den=ng(0))

    def lay(m=ql, **q):
        ma, d = m.get('ban_do', **(q or ky))
        return d['ds'][0] if ma == 200 else (ma, d)

    # Bản đồ và máy chủ phải xếp 34 tỉnh cùng thứ tự, lệch là số nằm nhầm tỉnh
    ok('có đủ hai ảnh địa hình, tổng dưới 600 KB', 0 < sum(os.path.getsize(os.path.join(ROOT, 'web', 'img', f)) for f in ('ban-do-dat.jpg', 'ban-do-cao.png')) < 600_000)
    js = open(os.path.join(ROOT, 'web', 'js', 'ban-do-dia.js'), encoding='utf-8').read()
    ok('thứ tự tỉnh trên hình trùng máy chủ', [x[0] for x in json.loads(js[js.index('= {') + 2:].rstrip().rstrip(';'))['tinh']] == list(_tinh()))

    # ---------- Dựng đơn: giao đủ giờ, giao chỉ có ngày, giao của dữ liệu cũ, hoàn, đang giao, đơn đổi, hủy, ngoài kỳ ----------
    don = {}
    for ten in ('gio', 'ngay', 'cu', 'hoan', 'dang', 'doi', 'huy', 'ngoai'):
        c = t.khach(name=TEN)
        ma, d = t.don(c, address=DC + ', Hà Nội', receiver=TEN, phone=SDT)
        ok('lên đơn ' + ten, ma == 200, d)
        don[ten] = d['id']
    dat = lambda ten, st, xong, **k: t.sql(f"UPDATE orders SET status=?, closed_at=?, delivered=?{''.join(f',{a}=?' for a in k)} WHERE id=?", st, xong, xong[:10], *k.values(), don[ten])
    dat('gio', 'Giao thành công', ng(-3) + 'T15:20:00', address='1 Phố Mẫu, Đà Nẵng')
    dat('ngay', 'Giao thành công', ng(-2), address='nhà bà Tư cạnh chợ')
    dat('cu', 'Giao thành công', ng(-5) + 'T09:00:00', cu=1)
    dat('hoan', 'Hoàn hàng', ng(-1) + 'T08:00:00')
    dat('dang', 'Đang giao', '')
    dat('doi', 'Giao thành công', ng(-1) + 'T10:00:00', loai='Đổi')
    dat('huy', 'Hủy đơn', ng(-1) + 'T10:00:00')
    dat('ngoai', 'Giao thành công', ng(-21) + 'T23:59:59')
    t.sql("UPDATE customers SET area=''")
    d = lay()
    cot, ten_tinh = d['cot'], _tinh()
    tong = lambda st, k='tien': sum(v for v, s in zip(cot[k], cot['s']) if s == st)

    # ---------- Tổng khớp SQL viết riêng ----------
    X = "CASE WHEN COALESCE(closed_at,'')<>'' THEN closed_at ELSE COALESCE(delivered,'') END"
    goc = {r[0]: r[1:] for r in t.sql(f"SELECT status,COUNT(*),SUM(total) FROM orders WHERE loai='Bán' AND substr({X},1,10) BETWEEN ? AND ? AND status IN('Giao thành công','Hoàn hàng') GROUP BY 1", ky['tu'], ky['den'])}
    ok('số đơn giao, hoàn khớp', (cot['s'].count(0), cot['s'].count(1), cot['s'].count(2)) == (goc['Giao thành công'][0], goc['Hoàn hàng'][0], 1) == (3, 1, 1), (cot['s'], goc))
    ok('tiền giao, tiền hoàn khớp', (tong(0), tong(1)) == (goc['Giao thành công'][1], goc['Hoàn hàng'][1]) and tong(0) > 0, goc)
    ok('chênh với Báo cáo giải thích được hết', tong(0) - d['dem']['tien_cu'] + d['bc']['tien_doi_bc'] == d['bc']['tien_giao'] and d['dem']['cu'] == 1 and d['bc']['doi'] == 1, (d['dem'], d['bc']))
    ok('mọi cột dài bằng nhau, xếp đã xong trước, đang giao sau', len({len(v) for v in cot.values()}) == 1 and cot['s'] == sorted(cot['s'], key=lambda s: s == 2)
       and cot['e'][:4] == sorted(cot['e'][:4]), cot)
    ok('giờ kết thúc đúng giờ trong ngày', 17 * 24 + 15 in cot['e'] and 15 * 24 + 9 in cot['e'], cot['e'])
    i = cot['e'].index(17 * 24 + 15)
    n = [j for j in range(4) if 18 * 24 <= cot['e'][j] < 19 * 24]
    ok('đơn chỉ có ngày vẫn nằm đúng ngày, được đếm riêng', len(n) == 1 and d['dem']['ngay_khong'] == 1, (cot['e'], d['dem']))
    ok('tỉnh đúng, chưa rõ thì đếm riêng mà vẫn trong tổng', ten_tinh[cot['t'][i]] == 'Đà Nẵng' and cot['t'][n[0]] == len(ten_tinh) and d['dem']['khong_tinh'] == 1, cot['t'])
    ok('không có giờ gửi, phí thì để trống', d['dem']['khong_gui'] == 4 and set(cot['g']) == {0} and set(cot['phi']) == {-1}, d['dem'])
    ok('kênh, hãng trỏ đúng danh sách', max(cot['k']) < len(d['kenh']) and max(cot['h']) < len(d['hang']) and all(d['kenh'] + d['hang']), (d['kenh'], d['hang']))
    ok('kỳ không tới hôm nay thì không có đơn đang giao', 2 not in lay(tu=ng(-20), den=ng(-1))['cot']['s'])
    trong = lay(tu='2020-01-01', den='2020-01-02')
    ok('khoảng trống không hỏng', isinstance(trong, dict) and trong['cot']['e'] == [], trong)
    ok('ngày sai, khoảng quá dài bị từ chối', [ql.get('ban_do', **q)[0] for q in (dict(tu='2026-13-01'), dict(tu=ng(0), den=ng(-1)), dict(tu='2024-01-01', den='2026-01-01'))] == [400] * 3)

    # ---------- Giá vốn ----------
    t.sql('UPDATE san_pham SET gia_von=10000')
    von = t.sql('SELECT SUM(d.so_luong*10000) FROM don_dong d WHERE d.order_id=?', don['gio'])[0][0]
    d = lay()
    ok('giá vốn khớp số lượng món', d['cot']['von'][i] == von > 0 and d['dem']['thieu_von'] == 0, (d['cot']['von'], von))

    # ---------- Không lộ danh tính ----------
    chu = json.dumps(d, ensure_ascii=False)
    ma_don = [str(r[0]) for r in t.sql('SELECT code FROM orders') if r[0]] if 'code' in [r[1] for r in t.sql('PRAGMA table_info(orders)')] else []
    sdt = [r[0] for r in t.sql('SELECT phone FROM customers')]
    ok('không lộ tên, số máy, địa chỉ, mã đơn', not [x for x in (TEN, SDT, *sdt, 'Ngõ Kiểm Thử', 'Phố Mẫu', *ma_don) if x in chu])
    ok('chỉ trả đúng các trường đã khai', set(d) == {'ma', 'ten', 'tu', 'den', 'luc', 'kho', 'kenh', 'hang', 'cot', 'dem', 'bc', 'sua_kho'} and set(d['cot']) == set('etsdvgkh') | {'tien', 'phi', 'von'}, (set(d), set(d['cot'])))

    # ---------- Đệm ----------
    truoc = tong(0)
    ma, m = t.don(t.khach(), address='2 Phố Mẫu, Cần Thơ')
    ok('giao đơn mới', t.giao(m['id'], s1, st='Đang giao')[0] == 200 and t.giao(m['id'], s1)[0] == 200)
    cot = lay()['cot']
    ok('có đơn mới giao thì số đổi ngay', cot['s'].count(0) == 4 and tong(0) > truoc, cot['s'])
    lay_gio = lay()['luc']
    time.sleep(1.2)
    ok('gọi lại khi không có gì đổi thì lấy số đã tính', lay()['luc'] == lay_gio)

    # ---------- Quyền ----------
    def vai(ten, quyen):
        t.ql.post('vai_tro/luu', ten=ten, quyen=quyen)
        t.ql.post('nhan_vien/luu', name=ten, username='bd' + str(len(ten)), role=t.sql('SELECT id FROM vai_tro WHERE ten=?', ten)[0][0], active=True, password=t.mk)
        m = type(ql)(t.port)
        m.post('login', username='bd' + str(len(ten)), password=t.mk)
        return m
    xem_het = vai('Xem hết', ['khach', 'don', 'xem_het', 'cham-lai', 'ghi'])
    khong_von = vai('Bản đồ không vốn', ['xem_het', 'ban-do', 'ghi'])
    thieu = vai('Bật bản đồ mà không xem cả đội', ['khach', 'ban-do', 'ghi'])
    ok('sale, người xem cả đội nhưng chưa được bật, người bị giới hạn: đều 403', [m.get('ban_do', **ky)[0] for m in (s1, xem_het, thieu)] == [403] * 3)
    ok('không có quyền giá thì không thấy giá vốn, số khác giữ nguyên', lay(khong_von)['cot']['von'] is None and lay(khong_von)['cot']['tien'] == lay()['cot']['tien'] and lay()['cot']['von'])
    ok('người không có quyền giá không sửa được kho', not lay(khong_von)['sua_kho'] and khong_von.post('ban_do/kho', ten='A', toa_do='21, 105')[0] == 403 and s1.post('ban_do/kho', ten='A', toa_do='21, 105')[0] == 403)
    ok('chưa vào bằng đường nội bộ được', ql.goi('GET', f"/noi-bo/ban-do?tu={ky['tu']}&den={ky['den']}")[0] in (403, 404))

    # ---------- Kho ----------
    ok('chưa khai kho thì nói rõ', lay()['kho']['khai'] is False and lay()['sua_kho'])
    ok('tọa độ sai bị từ chối', [ql.post('ban_do/kho', ten='Kho', toa_do=x)[0] for x in ('abc', '105.8, 21.0', '51.5, 0.1', '21', '')] == [400] * 5 and ql.post('ban_do/kho', ten='', toa_do='21, 105.8')[0] == 400)
    ok('lưu kho, thấy ngay', ql.post('ban_do/kho', ten='Kho Thử', toa_do='20.12, 106.28')[0] == 200 and lay()['kho'] == {'ten': 'Kho Thử', 'kd': 106.28, 'vd': 20.12, 'khai': True}, lay()['kho'])
    ok('bỏ khai kho', ql.post('ban_do/kho', ten='', toa_do='')[0] == 200 and lay()['kho']['khai'] is False)

    # ---------- Mở quyền một lần cho dữ liệu cũ; dò tỉnh ----------
    ma = """import json, os, sys; sys.path.insert(0, sys.argv[1])
from crm import ban_do, core, du_an, quyen
db = core.db(); q = lambda k: json.loads(db.execute('SELECT quyen FROM vai_tro WHERE id=?', (k,)).fetchone()[0])
def dat(k, ds): db.execute('UPDATE vai_tro SET quyen=? WHERE id=?', (json.dumps(ds), k))
bot = {k: 'ban-do' in v.get('bot', []) for k, v in quyen._vt.items()}
for k in ('giam_doc', 'truong_nhom'): dat(k, [x for x in q(k) if x != 'ban-do'])
dat('sale', [*q('sale'), 'xem_het'])
db.execute("DELETE FROM settings WHERE key='_ban_do_chung'"); quyen.tao_san(db)
kq = {'lan1': [('ban-do' in q(k)) == (not bot.get(k, False)) for k in ('giam_doc', 'truong_nhom')], 'sale': 'ban-do' in q('sale')}
dat('giam_doc', [x for x in q('giam_doc') if x != 'ban-do']); quyen.tao_san(db)
kq['lan2'] = 'ban-do' in q('giam_doc')
phieu = {'Gian A': 'Google'}
k = lambda phieu=phieu, **o: ban_do._kenh({'page_id': '', 'utm_nguon': '', 'cua_hang': '', 'source': '', 'co_pos': 1, **o}, phieu)
kq['kenh'] = [k(page_id='p1', utm_nguon='fb'), k(utm_nguon='FB_Ads'), k(cua_hang='Gian A'), k(cua_hang='GG16 - Hàng'), k(source='Facebook_TK1'), k(source='Hàng B - GuuAds'), k(source='POS Cake'), k(source='Nguồn tay', co_pos=None), k(co_pos=None)]
import datetime as dt
g = lambda s: ban_do._gio(s, dt.datetime(2026, 1, 1))
kq['gio'] = [g('2026-01-02T03:30:00'), g('2026-01-02'), g(''), g(None), g('2026-01-02T03:30:00+07:00'), g('không phải giờ đâu nhé')]
kq['tinh'] = [ban_do.tinh_cua(a) for a in json.loads(sys.argv[2])]
print(json.dumps(kq))"""
    t.sv.terminate()
    t.sv.wait()
    p = subprocess.run([sys.executable, '-c', ma, ROOT, json.dumps([a for a, _ in DIA_CHI])], env={**os.environ, 'CRM_DB': t.db_path, 'PYTHONUTF8': '1'}, capture_output=True, text=True, encoding='utf-8')
    ok('chạy được phần mở quyền', p.returncode == 0, p.stderr[-500:])
    kq = json.loads(p.stdout or '{}')
    ok('mở sẵn đúng một lần cho Giám đốc, Trưởng nhóm; sale xem cả đội không tự có', kq.get('lan1') == [True, True] and kq.get('sale') is False and kq.get('lan2') is False, kq)
    ok('kênh suy từ Page, utm, tên gian hàng, ô nguồn; tên hàng không thành kênh', kq.get('kenh') == ['Tin nhắn Page', 'Facebook', 'Google', 'Google', 'Facebook', 'Google', 'Chưa rõ kênh', 'Nguồn tay', 'Chưa rõ kênh'], kq.get('kenh'))
    ok('giờ thiếu, giờ lạ thì coi là không có, không hỏng', kq.get('gio') == [27.5] + [None] * 5, kq.get('gio'))
    sai = [(a, m, i) for (a, m), i in zip(DIA_CHI, kq.get('tinh', [])) if (ten_tinh[i] if i < len(ten_tinh) else None) != m]
    ok('dò tỉnh trong địa chỉ', not sai and len(kq['tinh']) == len(DIA_CHI), sai)


def _tinh():
    with open(os.path.join(ROOT, 'crm', 'ban_do.py'), encoding='utf-8') as f:
        s = f.read()
    return [a or b for a, b in re.findall(r"(?:^    \('([^']+)', '|\), \('([^']+)', ')", s[s.index('TINH = ('):s.index('TEN_TINH')], re.M)]