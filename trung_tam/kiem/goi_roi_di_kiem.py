"""Gói dữ liệu khi công ty rời đi (goi_roi_di.py, loi/crm/goi_ra.py): ai tải được, gõ lại mật khẩu, số dòng khớp với màn, hết hạn gói vẫn tải, không lộ khóa, không đổi dữ liệu, không cản người đang ghi.
Mở Trung tâm thật ở chế độ công ty thuê, trong thư mục tạm, có dự án bán lẻ, dự án dịch vụ, một dự án kho hỏng. Chạy: python3 -X utf8 -B trung_tam/kiem/goi_roi_di_kiem.py"""
import datetime as dt
import glob
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from xml.etree import ElementTree as ET

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.dirname(os.path.abspath(__file__))]
_f, GOI = tempfile.mkstemp(suffix='.json')
os.close(_f)
os.environ.update(HP_KHACH='thu', HP_GOI=GOI)
from ns_chung import May  # noqa: E402

D, N = '/tt/api/roi-di', '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
XAU = ['=HYPERLINK("http://vi-du.vn","bấm")', '+1+2', '-5+3', '@SUM(A1)', 'Khách thử, quận Lê Chân ở Đồ Sơn']
BI_MAT = 'KHOA-KET-NOI-BIA-777'


def dat_goi(ngay):
    """Ghi tệp gói của công ty thuê, hết hạn sau từng này ngày."""
    with open(GOI + '.m', 'w', encoding='utf-8') as f:
        json.dump({'ma': 'thu', 'ten': 'Công ty Thử', 'so_nguoi': 50, 'so_du_an': 9, 'het_han': (dt.date.today() + dt.timedelta(days=ngay)).isoformat()}, f)
    os.replace(GOI + '.m', GOI)


class MayThue(May):
    def gio(self, s):
        """Khung gọi hàm này ngay trước khi mở máy: đặt dự án vào đúng lúc đó."""
        for ma, them in (('_mau', {}), ('ban-le', {'ten': 'Cửa hàng Thử', 'truong': [{'khoa': 'khau_vi', 'ten': 'Khẩu vị', 'kieu': 'nhieu', 'lua_chon': {'ngot': 'Ngọt', 'dam': 'Đậm'}}, {'khoa': 'quen', 'ten': 'Khách quen', 'kieu': 'co'}]}),
                         ('dich-vu', {'ten': 'Dịch vụ Thử', 'loai': 'dich_vu', 'dich_vu': {'khach': 'Khách Thử', 'hang_muc': [{'ten': 'Việc một'}, {'ten': 'Việc hai'}]}}), ('hong', {'ten': 'Kho Hỏng'})):
            noi = os.path.join(self.tam, 'du_an', ma)
            if not os.path.isdir(noi):
                shutil.copytree(os.path.join(GOC, 'du_an', '_mau'), noi)
                tep = os.path.join(noi, 'du_an.json')
                with open(tep, encoding='utf-8-sig') as f:
                    d = json.load(f)
                if them:
                    with open(tep, 'w', encoding='utf-8') as f:
                        json.dump({**d, 'ma': ma, **them}, f, ensure_ascii=False)
        return super().gio(s)


def doc(tep):
    """({trang: [[ô]]}, chữ XML thô của các trang) của một tệp .xlsx."""
    z = zipfile.ZipFile(io.BytesIO(tep))
    ten = [s.get('name') for s in ET.fromstring(z.read('xl/workbook.xml')).iter(N + 'sheet')]
    tho = [z.read(f'xl/worksheets/sheet{i}.xml').decode('utf-8') for i in range(1, len(ten) + 1)]
    return {t: [[''.join(c.itertext()) for c in r] for r in ET.fromstring(x).iter(N + 'row')] for t, x in zip(ten, tho)}, ''.join(tho)


def cot(trang, ten):
    i = trang[0].index(ten)
    return [r[i] for r in trang[1:]]


def so(trang):
    return len(trang) - 1


def hoi(kho, cau):
    c = sqlite3.connect(f'file:{kho}?mode=ro', uri=True)
    try:
        return c.execute(cau).fetchall()
    finally:
        c.close()


def noi_dung(kho):
    return {b: hoi(kho, f'SELECT * FROM {b} ORDER BY 1') for b in ('customers', 'orders', 'don_dong', 'tasks', 'san_pham', 'users', 'settings')}


def kiem_trang_dai(kt):
    from trung_tam.noi import nap_loi
    g = nap_loi('xlsx_thu', 'xlsx_ghi.py')
    g.TOI_DA_TRANG, f, ma = 3, io.BytesIO(), [('Mã', 'ma')]
    dem = g.ghi(f, [('Khách/hàng', ma, ([i] for i in range(7))), ('Vừa đủ', ma, ([i] for i in range(3))), ('Trống', ma, [])])
    t = {k: so(v) for k, v in doc(f.getvalue())[0].items()}
    kt('trang quá dài tự sang trang kế, không mất dòng nào', t == {'Khách hàng': 3, 'Khách hàng (2)': 3, 'Khách hàng (3)': 1, 'Vừa đủ': 3, 'Trống': 0} and dem == {'Khách/hàng': 7, 'Vừa đủ': 3, 'Trống': 0}, (dem, t))


def kiem_kho_lon(kt, m):
    """60.000 khách: trong lúc gom vẫn ghi được ngay, RAM của tiến trình gom không phình theo số dòng."""
    kho, ra = os.path.join(m.tam, 'lon.db'), os.path.join(m.tam, 'lon.xlsx')
    a, w = sqlite3.connect(os.path.join(m.tam, 'ban-le', 'crm.db')), sqlite3.connect(kho, timeout=0, isolation_level=None)
    a.backup(w)
    a.close()
    for (tr,) in w.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
        w.execute(f'DROP TRIGGER "{tr}"')
    w.execute('BEGIN')
    w.execute('DELETE FROM customers')
    w.executemany("INSERT INTO customers(name,phone,note,created,updated) VALUES(?,?,?,'2026-12-01T08:00:00','2026-12-01T08:00:00')", ((f'Khách {i}', f'K{i}', 'ghi chú dài ' * 40) for i in range(60000)))
    w.execute('COMMIT')
    w.execute('PRAGMA journal_mode=WAL')
    # VmHWM chứ không phải ru_maxrss: số sau mang theo cả phần đỉnh của tiến trình cha. Máy không có /proc thì ghi 0, không đo
    chay = f"import os,runpy,sys; sys.path.insert(0,{os.path.join(GOC, 'loi')!r}); runpy.run_path({os.path.join(GOC, 'loi', 'goi_ra.py')!r},run_name='__main__'); t='/proc/self/status'; print([int(x.split()[1])//1024 for x in open(t) if x.startswith('VmHWM')][0] if os.path.exists(t) else 0)"
    p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', '-c', chay], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env={**os.environ, 'CRM_DU_AN': os.path.join(m.tam, 'du_an', 'ban-le'), 'CRM_DB': kho})
    kq, lan, ket = [], 0, 0
    th = threading.Thread(target=lambda: kq.extend(p.communicate(json.dumps({'ra': ra, 'nguoi': 'Thử', 'luc': 'nay'}).encode())))
    th.start()
    while th.is_alive():
        if os.path.exists(ra):
            try:
                w.execute("INSERT INTO customers(name,phone,created,updated) VALUES('Mới',?,'x','x')", (f'moi{lan}',))
                lan += 1
            except sqlite3.OperationalError:
                ket += 1
        time.sleep(.01)
    w.close()
    dong, loi = kq[0].decode().split('\n'), kq[1].decode('utf-8', 'replace')[-300:]
    kt('đang gom dữ liệu thì người khác vẫn ghi được ngay, không lần nào phải chờ', lan > 5 and not ket, (lan, ket, loi))
    kt('khách thêm giữa chừng không làm lệch gói: mọi trang cùng một thời điểm', not p.returncode and dict(json.loads(dong[0])['bang'])['Khách hàng'] == 60000, (dong, loi))
    kt('kho 60.000 khách: tiến trình gom dùng dưới 60 MB', not p.returncode and int(dong[1]) < 60, dong[1:])
    print('  đo: 60.000 khách,', dong[1], 'MB RAM,', lan, 'lần ghi xen vào')


dat_goi(30)
with MayThue(1) as m:
    kt, tt = m.kt, os.path.join(m.tam, 'trung-tam', 'crm.db')
    kiem_trang_dai(kt)
    chu, kho = m.nguoi('chu'), os.path.join(m.tam, 'ban-le', 'crm.db')
    for _ in range(150):
        if {d['ma'] for d in chu.get('/tt/api/du-an/ds')[1]['ds'] if d['trang_thai'] == 'chay'} >= {'ban-le', 'dich-vu', 'hong'}:
            break
        time.sleep(.2)
    tk = dict(hoi(tt, 'SELECT ten_dang_nhap,id FROM tai_khoan'))
    vao = [chu.post('/tt/api/nhan-su/du-an', {'id': tk[i], 'ma': ma, 'vai_tro': v}) for i, ma, v in (('chu', 'ban-le', 'quanly'), ('chu', 'dich-vu', 'quanly'), ('a', 'ban-le', 'quanly'), ('tn', 'ban-le', 'sale'))]
    mau = chu.post('/ban-le/api/mau/tao')
    gv = chu.post('/tt/api/viec', {'ten': 'Gọi nhà cung cấp', 'xong_khi': 'Có báo giá', 'ai': tk['a'], 'han': (dt.date.today() + dt.timedelta(days=3)).isoformat()})
    kt('dựng được dữ liệu thử', all(x[0] == 200 for x in (*vao, mau, gv)), (vao, mau, gv))
    b = sqlite3.connect(kho, timeout=15)
    b.executemany("INSERT INTO customers(name,phone,trong_kho,khau_vi,quen,created,updated) VALUES(?,?,?,?,?,'2026-12-20T09:00:00','2026-12-20T09:00:00')",
                  [(x, f'09000001{i:02}', int(i == 1), ['["ngot","dam"]', 'hỏng{', '[]', '["la"]', ''][i], int(i == 0)) for i, x in enumerate(XAU)])
    b.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('khoa_thu',?)", (BI_MAT,))
    b.execute("INSERT INTO san_pham(ma,ten,dang_ban,thuoc_tinh) VALUES('NGUNG1','Hàng ngừng bán',0,'hỏng{')")
    b.commit()
    b.close()
    chu.post('/tt/api/du-an/bat', {'ma': 'hong', 'bat': False})
    for d in ('-wal', '-shm'):
        if os.path.exists(f := os.path.join(m.tam, 'hong', 'crm.db' + d)):
            os.remove(f)
    with open(os.path.join(m.tam, 'hong', 'crm.db'), 'wb') as f:
        f.write(b'khong phai kho du lieu' * 50)

    # ---------- Ai tải được ----------
    chan = {}
    for ten in ('a', 'hr', 'gd', 'tn'):
        ng = m.nguoi(ten)
        chan[ten] = [ng.get(D)[0], ng.post(D + '/tao', {'mat_khau': m.mk}), ng.get(D + '/tai?ma=x')[0]]
    kt('nhân viên, quản lý dự án, nhân sự, giám đốc đều bị chặn bằng câu dễ hiểu', all((v[0], v[1][0], v[2]) == (403, 403, 403) and 'chủ công ty' in v[1][1]['loi'] for v in chan.values()), chan)
    kt('người bị chặn để lại đúng một dòng nhật ký mỗi ngày', dict(hoi(tt, "SELECT tai_khoan_id,COUNT(*) FROM nhat_ky WHERE viec='Bị chặn tải trọn dữ liệu' GROUP BY 1")) == {tk[t]: 1 for t in chan})
    la = m.nguoi('a')
    la.ck = ''
    kt('chưa đăng nhập bị chặn', [la.get(D)[0], la.post(D + '/tao', {'mat_khau': m.mk})[0], la.get(D + '/tai?ma=x')[0]] == [401] * 3)
    kt('sai, thiếu mật khẩu: không tạo, không mất lượt', [chu.post(D + '/tao', o)[0] for o in ({'mat_khau': 'sai'}, {}, {'mat_khau': None}, {'mat_khau': ['x']})] == [400] * 4 and chu.get(D)[1]['con_luot'] == 5 and chu.get(D)[1]['goi'] is None, chu.get(D))

    # ---------- Hết hạn gói vẫn tải được ----------
    dat_goi(-3)
    kt('gói đã hết hạn: ghi vào CRM bị chặn', chu.post('/ban-le/api/khach', {'name': 'x'})[0] == 403)
    bang = {'ten': 'Doanh số', 'cot': ['Ngày', 'Tiền'], 'dong': [['01/12', 5]]}
    nut = {d: (r[0], chu.td.get('content-type', '')) for d, r in ((d, chu.get('/ban-le/api/' + d)) for d in ('xuat/khach', f"don/xuat?ids={hoi(kho, 'SELECT MIN(id) FROM orders')[0][0]}", 'don/xuat_bang?cot=id,total', 'nhap/mau'))}
    nut['xuat/bang'] = (chu.post('/ban-le/api/xuat/bang', bang)[0], chu.td.get('content-type', ''))
    kt('gói đã hết hạn: mọi nút tải khách, đơn, bảng báo cáo vẫn ra tệp', all(v[0] == 200 and 'json' not in v[1] for v in nut.values()), nut)
    kt('gói đã hết hạn: đường gần giống nút tải báo cáo vẫn bị chặn', [chu.post('/ban-le/api/' + d, bang)[0] for d in ('xuat/cot', 'xuat/bang/', 'xuat/bangx')] == [403] * 3)
    sale = m.nguoi('tn')
    kt('gói đã hết hạn: người không có quyền xuất vẫn bị chặn tải bảng, đúng vì thiếu quyền', sale.get('/ban-le/api/viec?trang=1&tt=cho')[0] == 200 and (r := sale.post('/ban-le/api/xuat/bang', bang))[0] == 403 and 'hết hạn' not in r[1]['loi'], r)
    truoc = noi_dung(kho)
    kt('gói đã hết hạn: không lên, không sửa được đơn', [(r[0], 'hết hạn' in r[1]['loi']) for r in (chu.post('/ban-le/api/don', {'customer_id': 1}), chu.post('/ban-le/api/don/trang_thai', {'id': 1, 'status': 'x'}))] == [(403, True)] * 2 and noi_dung(kho) == truoc)
    ma, kq = chu.post(D + '/tao', {'mat_khau': m.mk})
    kt('gói đã hết hạn vẫn tạo được gói dữ liệu', ma == 200 and kq['goi'] and kq['con_luot'] == 4, (ma, kq))

    def cho(ng):
        for _ in range(300):
            if not (k := ng.get(D)[1])['dang']:
                return k['goi']
            time.sleep(.2)
    g = cho(chu)
    kt('dự án hỏng kho thì phần còn lại vẫn có, nói rõ thiếu dự án nào', g['thieu'] == ['Kho Hỏng'] and not g['loi'] and len(g['bang']) == 3, g)
    chu2, duong = m.nguoi('chu'), f"{D}/tai?ma={g['ma']}"
    kt('đăng nhập ở máy khác cũng phải gõ lại mật khẩu, không lấy được gói vừa tạo', chu2.get(D)[1]['goi'] is None and chu2.get(duong)[0] == 404)
    kt('mã gói sai thì không có tệp', chu.get(D + '/tai?ma=' + 'a' * 24)[0] == 404 and chu.get(D + '/tai')[0] == 404)
    ma, tep = chu.get(duong)
    kt('tải được tệp .zip, đúng cỡ, trình duyệt không giữ lại', ma == 200 and len(tep) == g['byte'] and chu.td['content-type'] == 'application/zip' and '.zip' in chu.td['content-disposition'] and chu.td['cache-control'] == 'no-store', (ma, chu.td))
    z = zipfile.ZipFile(io.BytesIO(tep))
    kt('trong gói có đúng các tệp', sorted(z.namelist()) == ['DU-LIEU-CON-THIEU.txt', 'ban-le.xlsx', 'dich-vu.xlsx', 'viec-duoc-giao.xlsx'] and 'Kho Hỏng' in z.read('DU-LIEU-CON-THIEU.txt').decode('utf-8-sig'), z.namelist())
    (bl, tho), (dv, tho2), (viec, tho3) = (doc(z.read(t + '.xlsx')) for t in ('ban-le', 'dich-vu', 'viec-duoc-giao'))

    kt('dữ liệu dự án giữ nguyên sau khi tải', noi_dung(kho) == truoc)

    # ---------- Số dòng khớp với kho và với màn ----------
    kt('sản phẩm có thuộc tính hỏng vẫn nằm trong gói, giữ nguyên chữ', dict(zip(cot(bl['Sản phẩm'], 'Mã'), cot(bl['Sản phẩm'], 'Thuộc tính'))).get('NGUNG1') == 'hỏng{')
    b = sqlite3.connect(kho, timeout=15)  # màn Sản phẩm không mở được khi có dòng hỏng kiểu này, chữa lại rồi mới so với màn
    b.execute("UPDATE san_pham SET thuoc_tinh='[]' WHERE ma='NGUNG1'")
    b.commit()
    b.close()
    lay = lambda d: chu.get(d)[1]  # noqa: E731
    kt('số dòng từng bảng khớp kho', {t: so(bl[t]) for t in bl if t != 'Nguồn tệp'} == {t: hoi(kho, f'SELECT COUNT(*) FROM {x}')[0][0] for t, x in (('Khách hàng', 'customers'), ('Đơn hàng', 'orders'), ('Món trong đơn', 'don_dong'), ('Việc', 'tasks'), ('Sản phẩm', 'san_pham'))}, {t: so(x) for t, x in bl.items()})
    k = lay('/ban-le/api/khach?dem=1')
    kt('Khách hàng khớp màn Khách hàng cộng khách cũ chưa chăm', so(bl['Khách hàng']) == k['tong'] + k['kho'] > 5 and cot(bl['Khách hàng'], 'Khách cũ chưa chăm').count('Có') == k['kho'] >= 1, (so(bl['Khách hàng']), k['tong'], k['kho']))
    don = lay('/ban-le/api/don')
    kt('Đơn hàng khớp màn Đơn hàng', so(bl['Đơn hàng']) == don['tong'] > 0, (so(bl['Đơn hàng']), don['tong']))
    kt('Tổng tiền đơn trong tệp đúng tổng tiền trong kho', sum(float(v or 0) for v in cot(bl['Đơn hàng'], 'Tổng tiền')) == hoi(kho, 'SELECT SUM(total) FROM orders')[0][0])
    mon = [x for i in cot(bl['Đơn hàng'], 'Mã đơn') for x in lay(f'/ban-le/api/don/xem?id={i}')['dong']]
    kt('Món trong đơn khớp từng đơn mở trên màn', so(bl['Món trong đơn']) == len(mon) > 0 and sum(float(v) for v in cot(bl['Món trong đơn'], 'Số lượng')) == sum(x['so_luong'] for x in mon), (so(bl['Món trong đơn']), len(mon)))
    v4 = {t: lay(f'/ban-le/api/viec?trang=1&tt={t}')['tong'] for t in ('cho', 'tam_dung', 'xong', 'huy')}
    kt('Việc khớp màn Việc, cộng mọi trạng thái', so(bl['Việc']) == sum(v4.values()) > 0, (so(bl['Việc']), v4))
    sp = lay('/ban-le/api/san_pham')['dem']
    kt('Sản phẩm khớp màn Sản phẩm, cả hàng ngừng bán', so(bl['Sản phẩm']) == sp['tat_ca'] and 'NGUNG1' in cot(bl['Sản phẩm'], 'Mã'), (so(bl['Sản phẩm']), sp))
    hm, hd, abm, goi = (lay('/dich-vu/api/dv/' + d) for d in ('hm', 'hd', 'abm', 'goi'))
    kt('dự án dịch vụ: việc, hợp đồng, khách mục tiêu, sản phẩm khớp màn', [so(dv[t]) for t in ('Việc', 'Hợp đồng', 'Khách mục tiêu', 'Sản phẩm')] == [hm['tong'], hd['so'][''], abm['tong'], len(goi['ds'])] and hm['tong'] > 0, ([(t, so(x)) for t, x in dv.items()], hm.get('tong'), hd.get('so'), abm.get('tong'), goi))
    n = sum(x['tong'] for x in lay('/tt/api/viec')['cot'])
    kt('Việc được giao khớp màn Giao việc', so(viec['Việc được giao']) == n > 0, (so(viec['Việc được giao']), n))
    kt('số trên màn Tải dữ liệu đúng bằng số dòng trong tệp', dict(next(x['trang'] for x in g['bang'] if x['noi'] == 'Cửa hàng Thử')) == {t: so(x) for t, x in bl.items() if t != 'Nguồn tệp'}, g['bang'])

    # ---------- Chữ, công thức, khóa ----------
    ten = cot(bl['Khách hàng'], 'Tên khách')
    kt('tiếng Việt và chữ mở đầu bằng = + - @ giữ nguyên từng chữ', set(XAU) <= set(ten), ten[-5:])
    kt('không ô nào là công thức', not [x for x in (tho, tho2, tho3) if '<f>' in x or '<f ' in x] and all('t="inlineStr"><is><t xml:space="preserve">' + x in tho for x in ('=HYPERLINK', '+1+2', '-5+3', '@SUM')))
    vi = dict(zip(ten, cot(bl['Khách hàng'], 'Khẩu vị')))
    kt('ô hồ sơ riêng ra đúng chữ; dữ liệu hỏng giữ nguyên, không làm hỏng cả gói', [vi.get(x) for x in XAU] == ['Ngọt, Đậm', 'hỏng{', '', 'la', ''], [vi.get(x) for x in XAU])
    kin = [r[0] for r in hoi(tt, 'SELECT mk FROM tai_khoan WHERE mk IS NOT NULL UNION SELECT ma_bam FROM phien')] + [m.mk, BI_MAT, *(v.split('=')[1] for v in chu.ck.split('; '))]
    kt('không có mật khẩu, băm mật khẩu, phiên đăng nhập, khóa kết nối trong gói', len(kin) > 6 and not [x for x in kin if x in tho + tho2 + tho3])

    # ---------- Giới hạn, nhật ký, dọn tệp ----------
    kt('một gói tải tối đa 5 lần', [chu.get(duong)[0] for _ in range(5)] == [200] * 4 + [429])
    nk = [r[0] for r in hoi(tt, f"SELECT viec FROM nhat_ky WHERE tai_khoan_id={tk['chu']}")]
    kt('nhật ký ghi mỗi lần tạo, mỗi lần tải', nk.count('Tải trọn dữ liệu') == 1 and nk.count('Tải tệp dữ liệu về máy') == 5, nk)
    tb = chu.get('/tt/api/tb')
    kt('chủ công ty nhận chuông', 'Trọn dữ liệu công ty đang được tải' in json.dumps(tb[1], ensure_ascii=False), tb)
    thu = lambda: glob.glob(os.path.join(m.tam, 'trung-tam', 'tam-goi-*'))  # noqa: E731
    kt('tệp tạm chỉ máy chủ đọc được, tệp làm dở đã dọn', len(thu()) == 1 and (os.name == 'nt' or not os.stat(thu()[0]).st_mode & 0o77) and os.listdir(thu()[0]) == ['goi.zip.tam'], thu())
    ra = []
    for _ in range(4):
        ra.append(chu2.post(D + '/tao', {'mat_khau': m.mk})[0])
        cho(chu2)
    kt('gói mới thay gói cũ, trên đĩa chỉ còn một gói, gói cũ hết tải được', ra == [200] * 4 and len(thu()) == 1 and chu.get(duong)[0] == 404, (ra, thu()))
    ma, kq = chu2.post(D + '/tao', {'mat_khau': m.mk})
    kt('quá 5 gói trong 24 giờ thì dừng, nói rõ', ma == 429 and '5 gói' in kq['loi'] and chu2.get(D)[1]['con_luot'] == 0, (ma, kq))
    kiem_kho_lon(kt, m)
    os.remove(GOI)
