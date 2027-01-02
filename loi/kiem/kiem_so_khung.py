"""Khung Kiểm tra dữ liệu với phép giả: bốn trạng thái, lọc quyền cả dòng lẫn số, bỏ qua rồi báo lại, phép hỏng không kéo phép khác, phân trang."""
import json
import os
import subprocess
import sys
import time

from kiem.toan_canh import ROOT, goi

# Phép giả đọc số từ bảng settings (khóa thu_<mã>), để bài kiểm đổi được kết quả
GIA = '''
import json
from crm.kiem_so import ChuaNguon, phep


def _doc(db, k):
    r = db.execute('SELECT value FROM settings WHERE key=?', ('thu_' + k,)).fetchone()
    return json.loads(r[0]) if r else []


@phep('thu_hong', 'Phép hỏng', 'tien', 'nguy')
def hong(db, ng):
    raise ValueError('Chị Hoa 0912345678')


@phep('thu_ghi', 'Phép lỡ ghi', 'tien', 'nguy')
def ghi(db, ng):
    db.execute("DELETE FROM customers")
    return []


@phep('thu_trung', 'Phép trả trùng khóa', 'tien', 'canh')
def trung(db, ng):
    return [dict(khoa='a'), dict(khoa='a')]


@phep('thu_dat', 'Phép đạt', 'khach', 'canh')
def dat(db, ng):
    return []


@phep('thu_pos', 'Cần nơi bán', 'pos', 'nguy', nguon='pancake')
def pos(db, ng):
    return []


@phep('thu_chua', 'Chưa đủ ngày', 'qc', 'canh')
def chua(db, ng):
    raise ChuaNguon('Chưa có ngày trọn nào')


@phep('thu_nguoi', 'Theo người', 'tien', 'nguy', vi_sao='Vì', cach_sua='Sửa', man='don', duong='#don', theo_nguoi=True, nguong={'ngay': 7})
def nguoi(db, ng):
    assert ng == {'ngay': 7}
    ng['ngay'] = 0
    return _doc(db, 'nguoi')


@phep('thu_chung', 'Cả đội', 'cau_hinh', 'goi_y')
def chung(db, ng):
    return [dict(khoa='x', ten='Mục x', ct='1 mục')]


@phep('thu_gia', 'Cần quyền giá', 'kho', 'nguy', quyen=('cd_gia',), theo_nguoi=True)
def gia(db, ng):
    return _doc(db, 'nguoi')


@phep('thu_quyen', 'Phân quyền', 'quyen', 'canh')
def quyen(db, ng):
    return [dict(khoa='u')]


@phep('thu_nhieu', 'Rất nhiều dòng', 'khach', 'goi_y', theo_nguoi=True)
def nhieu(db, ng):
    return [dict(khoa=f'k:{i}', ten=f'Khách #{i}', tien=10, chu=_doc(db, 'chu')) for i in range(500)], 700, 9000


raise RuntimeError('tệp hỏng ở cuối')
'''


def _gia(d):
    with open(os.path.join(d, 'kiem_so.py'), 'w', encoding='utf-8') as f:
        f.write(GIA)


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2

    def dat(k, v):
        t.sql('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', 'thu_' + k, json.dumps(v))

    def chay(**b):
        r = ql.post('kiem_so/chay', **b)
        for _ in range(300):
            if not ql.get('kiem_so')[1]['dang']:
                return r
            time.sleep(.1)
        raise RuntimeError('Chạy mãi không xong')

    def xem(m=ql):
        return {d['ma']: d for d in m.get('kiem_so')[1]['ds']}

    def dong(ma, m=ql, **q):
        return m.get('kiem_so/dong', ma=ma, **q)

    a1 = dict(khoa='don:1', ten='Đơn #1', ct='Giao 9 ngày, 100đ, gọi 0912345678', tien=100, chu=t.id1, duong='#don?mo=1')
    a2 = dict(khoa='don:2', ten='Đơn #2', ct='Giao 8 ngày, 200đ', tien=200, chu=t.id2, duong='https://xau.vn')
    a3 = dict(khoa='don:3', ten='Đơn #3', ct='Giao 7 ngày, 400đ', tien=400, chu=None)
    dat('nguoi', [a1, a2, a3])
    dat('chu', t.id2)

    d = xem()
    ok('chưa chạy lần nào thì không hiện là đạt', all((x['tt'], x['so']) == ('hong', None) and 'Chưa kiểm' in x['loi'] for x in d.values()), d)
    khach = t.khach()
    ok('chạy được', chay()[0] == 200)
    d, tat = xem(), ql.get('kiem_so')[1]
    tt = {k[4:]: v['tt'] for k, v in d.items() if k.startswith('thu_')}
    ok('đủ bốn trạng thái, phép hỏng không kéo phép khác', tt == dict(hong='hong', ghi='hong', trung='hong', dat='dat', pos='chua_nguon', chua='chua_nguon', nguoi='co', chung='co', gia='co', quyen='co', nhieu='co'), tt)
    ok('hỏng, chưa có nguồn: không hiện số 0', all((v['so'], v['tien']) == (None, None) for v in d.values() if v['tt'] in ('hong', 'chua_nguon')) and d['thu_dat']['so'] == 0, d)
    ok('nói vì sao chưa có nguồn', d['thu_chua']['loi'] == 'Chưa có ngày trọn nào', d['thu_chua'])
    ok('phép lỡ ghi không xóa được gì', ql.get('khach/xem', id=khach)[0] == 200)
    ok('tệp hỏng giữa chừng: có một dòng hỏng, các phép khai trước vẫn chạy', d.get('nap_rieng', {}).get('tt') == 'hong', list(d))
    ok('số, tiền, mức', (d['thu_nguoi']['so'], d['thu_nguoi']['tien'], d['thu_nguoi']['muc'], d['thu_nguoi']['nguong']) == (3, 700, 'nguy', {'ngay': 7}), d['thu_nguoi'])
    ok('đếm theo mức khớp danh sách', tat['dem']['nguy'] == sum(v['tt'] == 'co' and v['muc'] == 'nguy' for v in d.values()) and tat['dem']['hong'] == sum(v['tt'] == 'hong' for v in d.values()) and tat['duoc_bo'], tat['dem'])
    with open(os.path.join(t.tmp.name, 'loi.log'), encoding='utf-8') as f:
        nk = f.read()
    ok('sổ lỗi ghi phép hỏng, không lộ dữ liệu khách', 'thu_hong' in nk and 'ValueError' in nk and 'Hoa' not in nk and '0912345678' not in nk, nk[-500:])
    ok('lỗi trả ra không có chi tiết hệ thống', 'Hoa' not in json.dumps(d, ensure_ascii=False) and 'ValueError' not in json.dumps(d), d['thu_hong'])

    # ---------- Dòng, quyền ----------
    r = dong('thu_nguoi')[1]
    ok('dòng đúng thứ tự, có tên người phụ trách', [(x['khoa'], x['chu_ten']) for x in r['ds']] == [('don:1', 'sale1'), ('don:2', 'sale2'), ('don:3', None)], r)
    ok('che số điện thoại, bỏ đường dẫn lạ', '0912345678' not in r['ds'][0]['ct'] and r['ds'][1]['duong'] == '#don' and r['ds'][0]['duong'] == '#don?mo=1', r['ds'])
    x1, x2 = xem(s1), xem(s2)
    ok('sale: số và tiền chỉ của mình', [(x['thu_nguoi']['so'], x['thu_nguoi']['tien']) for x in (x1, x2)] == [(1, 100), (1, 200)], (x1, x2))
    ok('sale: chỉ thấy phép chia theo người, không thấy phép cả đội, giá, phân quyền', not {'thu_chung', 'thu_gia', 'thu_quyen', 'thu_dat', 'thu_hong'} & set(x1) and {'thu_nguoi', 'thu_nhieu'} <= set(x1), list(x1))
    ok('sale: không suy được số cả đội', x1['thu_nguoi']['doi'] is None and not s1.get('kiem_so')[1]['duoc_bo'])
    ok('sale: dòng chỉ của mình', [x['khoa'] for x in dong('thu_nguoi', s1)[1]['ds']] == ['don:1'] and dong('thu_nguoi', s1)[1]['tong'] == 1)
    ok('sale: gọi thẳng phép không được xem thì 404', all(dong(m, s1)[0] == 404 for m in ('thu_chung', 'thu_gia', 'thu_quyen', 'khong_co')))
    ok('sale: không chạy, không bỏ qua, không gỡ được', all(s1.post('kiem_so/' + p, ma='thu_nguoi', khoa='don:1', ly_do='đúng rồi')[0] == 403 for p in ('chay', 'bo', 'bo_lai')))
    ok('chưa đăng nhập bị chặn', t.la.get('kiem_so')[0] == 401)
    t.sql("UPDATE users SET role='giam_doc' WHERE id=?", t.id2)
    g = xem(s2)
    ok('giám đốc: thấy cả đội, trừ phân quyền và phép cần quyền giá', g['thu_nguoi']['so'] == 3 and 'thu_chung' in g and not {'thu_gia', 'thu_quyen'} & set(g), list(g))
    ok('giám đốc chỉ xem: không ra lệnh kiểm lại, không bỏ qua được, màn được báo để ẩn nút', s2.post('kiem_so/chay', ma='thu_dat')[0] == 403 and s2.post('kiem_so/chay')[0] == 403 and not s2.get('kiem_so')[1]['duoc_bo'] and s2.post('kiem_so/bo', ma='thu_nguoi', khoa='don:1', ly_do='đúng')[0] == 403)
    t.sql("UPDATE users SET role='sale' WHERE id=?", t.id2)

    # ---------- Phân trang ----------
    chay()
    r = [dong('thu_nhieu', trang=n)[1] for n in (1, 2, 25, 26)]
    ok('20 dòng một trang, trang không trùng', [len(x['ds']) for x in r] == [20, 20, 20, 0] and r[0]['ds'][0]['khoa'] == 'k:0' and r[1]['ds'][0]['khoa'] == 'k:20' and r[0]['tong'] == 500, [len(x['ds']) for x in r])
    ok('hơn 500 dòng: số, tiền là số thật và có báo còn nữa', (r[0]['so'], r[0]['tien'], r[0]['con_nua']) == (700, 9000, True), {k: v for k, v in r[0].items() if k != 'ds'})
    ok('danh sách bị cắt thì không nói sale kia đạt', xem(s1)['thu_nhieu']['tt'] == 'hong' and xem(s2)['thu_nhieu']['so'] == 500, xem(s1)['thu_nhieu'])
    ok('trang sai bị chặn', all(dong('thu_nhieu', trang=n)[0] == 400 for n in ('0', '-1', 'x', '99999')))

    # ---------- Bỏ qua ----------
    bo = lambda khoa, ly='Khách đã trả qua ví': ql.post('kiem_so/bo', ma='thu_nguoi', khoa=khoa, ly_do=ly)  # noqa: E731
    con = lambda: [x['khoa'] for x in dong('thu_nguoi')[1]['ds']]  # noqa: E731
    ok('thiếu lý do thì chặn', bo('don:1', '')[0] == 400 and bo('don:1', '  ')[0] == 400)
    ok('dòng không còn thì báo tải lại', bo('don:99')[0] == 409)
    ok('bỏ qua được', bo('don:1')[0] == 200 and con() == ['don:2', 'don:3'])
    d = xem()['thu_nguoi']
    ok('Trung tâm nhận đúng số dòng đang bỏ qua', goi(t, ['/noi-bo/kiem-so', {}])[0]['bo']['thu_nguoi'] == 1)
    ok('số, tiền trừ dòng đã bỏ qua', (d['so'], d['tien'], d['bo']) == (2, 600, 1), d)
    s = xem(s1)['thu_nguoi']
    ok('sale có dòng duy nhất đã bỏ qua: đạt', (s['tt'], s['so'], s['tien']) == ('dat', 0, 0), s)
    r = dong('thu_nguoi', bo=1)[1]
    ok('xem được dòng đang bỏ qua, ai bỏ, vì sao', [(x['khoa'], x['bo_ly_do'], x['bo_boi']) for x in r['ds']] == [('don:1', 'Khách đã trả qua ví', 'Quản lý')], r['ds'])
    ok('ghi nhật ký', t.sql("SELECT chi_tiet FROM nhat_ky WHERE viec='Bỏ qua cảnh báo dữ liệu'") == [('Theo người: Đơn #1. Lý do: Khách đã trả qua ví',)])
    dau = dong('thu_nguoi')[1]['ds'][0]['lan_dau']
    dat('nguoi', [{**a1, 'ct': 'Giao 10 ngày, 100đ, gọi 0912345678'}, a2, a3])
    time.sleep(1.1)
    chay(ma='thu_nguoi')
    ok('chỉ thêm một ngày tuổi thì vẫn im', con() == ['don:2', 'don:3'], con())
    ok('nhớ dòng có từ lần đầu', dong('thu_nguoi')[1]['ds'][0]['lan_dau'] == dau)
    dat('nguoi', [{**a1, 'tien': 150}, a2, a3])
    chay(ma='thu_nguoi')
    ok('số đổi thì báo lại, kèm lý do cũ', con() == ['don:1', 'don:2', 'don:3'] and dong('thu_nguoi')[1]['ds'][0]['bo_ly_do'] == 'Khách đã trả qua ví', con())
    bo('don:1')
    ok('bỏ qua lần nữa theo số mới', con() == ['don:2', 'don:3'] and t.sql("SELECT CAST(julianday(den)-julianday(date('now','localtime')) AS INT) FROM kiem_bo") == [(90,)])
    t.sql("UPDATE kiem_bo SET den=date('now','localtime')")
    ok('ngày cuối vẫn còn hiệu lực', con() == ['don:2', 'don:3'])
    t.sql("UPDATE kiem_bo SET den=date('now','localtime','-1 day')")
    ok('hết hạn thì báo lại', con() == ['don:1', 'don:2', 'don:3'] and xem()['thu_nguoi']['so'] == 3)
    bo('don:2')
    ok('gỡ bỏ qua thì hiện lại, gỡ lần hai báo lỗi', ql.post('kiem_so/bo_lai', ma='thu_nguoi', khoa='don:2')[0] == 200 and len(con()) == 3 and ql.post('kiem_so/bo_lai', ma='thu_nguoi', khoa='don:2')[0] == 404)
    dat('nguoi', [])
    chay(ma='thu_nguoi')
    ok('sửa xong thì hết dòng, thành đạt', xem()['thu_nguoi']['tt'] == 'dat' and con() == [])

    # ---------- Trung tâm, lượt đêm ----------
    ok('không vào API nội bộ bằng đường thường', ql.goi('GET', '/noi-bo/kiem-so')[0] == 404)
    r = goi(t, ['/noi-bo/kiem-so', {}])[0]
    n = {x['ma']: x for x in r['ds']}
    ok('Trung tâm chỉ nhận số đếm', all(set(x) == {'ma', 'ten', 'nhom', 'muc', 'tt', 'so', 'tien', 'loi', 'vi_sao', 'cach_sua'} for x in r['ds']) and n['thu_nhieu']['so'] == 700 and n['thu_pos']['so'] is None and 'sale1' not in json.dumps(r), r)
    b = goi(t, ['/noi-bo/kiem-so', {}])[0]['bo']
    ok('gửi kèm số dòng đang bỏ qua của từng phép, phép chưa kiểm được thì không có', b['thu_nhieu'] == 0 and 'thu_pos' not in b and 'thu_hong' not in b and all(isinstance(v, int) for v in b.values()), b)
    gia = [x for x in r['ds'] if x['ten'] == 'Bán dưới giá vốn']
    ok('phép về giá vốn không gửi tiền sang Trung tâm, phép thường vẫn gửi', len(gia) == 1 and gia[0]['tien'] is None and n['thu_nhieu']['tien'] is not None, gia)
    ok('Trung tâm bảo dự án kiểm lại được', goi(t, ['/noi-bo/kiem-so', {}, 'POST'])[0] == {'dang': True})
    ma = """import sys, json, datetime as dt; sys.path.insert(0, sys.argv[1])
from crm import core, kiem_so as ks
core.db(); ks.nap(); nay = dt.datetime.now().replace(hour=9); kq = [ks.den_luot(nay.replace(hour=2)), 'thu_dat' in ks.den_luot(nay + dt.timedelta(days=1)), len(ks.den_luot(nay + dt.timedelta(days=1))) == len(ks.SO)]
core.db().execute("UPDATE kiem_lan SET luc=? WHERE luat<>'thu_dat'", (nay.isoformat(timespec='seconds'),)); core.db().execute("UPDATE kiem_lan SET luc=? WHERE luat='thu_dat'", (nay.replace(hour=1).isoformat(timespec='seconds'),)); core.db().commit()
kq.append(ks.den_luot(nay)); ks.GIOI_HAN = .3
ks.phep('thu_lau', 'Chạy mãi', 'tien', 'canh')(lambda db, ng: db.execute('WITH RECURSIVE a(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM a) SELECT COUNT(*) FROM a').fetchall())
kq.append(ks._tinh(ks.SO['thu_lau'])[0]); kq.append(ks._tinh(ks.SO['thu_dat'])[0])
print(json.dumps(kq))"""
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', ma, ROOT], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path})
    kq = json.loads(p.stdout) if p.returncode == 0 else p.stderr[-600:]
    ok('lượt đêm: trước 3 giờ chưa chạy, sang ngày mới chạy hết, chạy rồi thì thôi; phép quá giờ bị dừng, phép sau vẫn chạy', kq == [[], True, True, ['thu_dat'], 'hong', 'dat'], kq)


kiem.chep, kiem.sua_khai = True, _gia
