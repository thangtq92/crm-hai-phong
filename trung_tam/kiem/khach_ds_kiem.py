"""Bàn điều hành: lần dùng gần nhất, số người trong 7 ngày, ô Cần hỏi thăm, tiền AI từng khách. Kiểm cả ba chặng: đếm trong dữ liệu khách (goi_du_lieu.py dem),
danh sách trắng bên ghi (khach_nen.sach_dem), danh sách trắng bên đọc (khach_ds.py). Chạy: python -X utf8 -B trung_tam/kiem/khach_ds_kiem.py. Mọi thứ nằm trong thư mục tạm."""
import datetime as dt
import glob
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
KHACH = os.environ.get('HP_KHACH_MA') or os.path.join(GOC, 'ban-cat', 'khach')
TAM = tempfile.mkdtemp(prefix='khach-ds-', dir=os.environ.get('HP_TAM'))
os.environ['HP_KHACH_KQ'] = os.path.join(TAM, 'ket-qua')
os.makedirs(os.environ['HP_KHACH_KQ'])
from ns_chung import May  # noqa: E402
from trung_tam import khach_ds, nen, su_dung  # noqa: E402

D, VN = '/tt/api/khach-thue', dt.timezone(dt.timedelta(hours=7))
KIN = 'NGUOIKIN'  # mọi chữ riêng gài vào dữ liệu khách đều mang dấu này
ma_nguon = lambda *d: open(os.path.join(GOC, *d), encoding='utf-8').read()  # noqa: E731
bang = lambda chu, ten: re.search(rf'CREATE TABLE IF NOT EXISTS {ten}\(.*?\);', chu, re.S)[0]  # noqa: E731


def ghi_db(tep, lenh, *dong):
    os.makedirs(os.path.dirname(tep), exist_ok=True)
    c = sqlite3.connect(tep)
    c.executescript(lenh)
    for cau, gt in dong:
        c.execute(cau, gt)
    c.commit()
    c.close()


def dem(goc):
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(KHACH, 'goi_du_lieu.py'), 'dem', goc], capture_output=True, text=True, encoding='utf-8')
    return (json.loads(r.stdout) if r.returncode == 0 else {}), r.stdout + r.stderr


def dem_khach(m):
    """Chặng 1: số đếm lấy đúng từ dữ liệu của một khách, dựng bằng đúng khuôn bảng của mã đang chạy."""
    kt, goc, nay = m.kt, os.path.join(TAM, 'khach-mot'), dt.datetime.now(VN).date()
    ngay, tep = (lambda n: (nay - dt.timedelta(days=n)).isoformat()), lambda *d: os.path.join(goc, 'du-lieu', *d)
    chat, tro_ly = bang(ma_nguon('loi', 'crm', 'nguon', 'pk_chat.py'), 'chat_ai_ngay'), bang(ma_nguon('loi', 'crm', 'dv_tc.py'), 'dv_tc_goi')
    tk = 'INSERT INTO tai_khoan(id,ten,ten_dang_nhap,hoat_dong,vao_luc) VALUES(?,?,?,?,?)'
    gio = 'T09:00:00'
    ghi_db(tep('trung-tam', 'crm.db'), bang(nen.SCHEMA, 'tai_khoan'), *((tk, (i, f'{KIN} {i}', f'{KIN}{i}@vi.du', mo, luc)) for i, mo, luc in (
        (1, 1, ngay(40) + gio), (2, 1, ngay(6) + gio), (3, 1, ngay(7) + gio), (4, 0, ngay(1) + gio), (5, 1, None))))
    d, ra = dem(goc)
    kt('chưa có tệp thống kê: lấy theo giờ đăng nhập, mốc 7 ngày tính cả hôm nay', (d.get('nguoi'), d.get('lan_dung'), d.get('dung_7')) == (4, ngay(1), 1), ra)
    ghi_db(tep('trung-tam', 'su-dung.db'), su_dung.SCHEMA, *(('INSERT INTO phien(tk_id,dau,cuoi,ip,may,dt) VALUES(?,?,?,?,?,0)', (i, luc, luc, '203.0.113.9', KIN)) for i, luc in ((1, ngay(0) + gio), (1, ngay(3) + gio), (3, ngay(8) + gio), (99, ngay(0) + gio))))
    d, ra = dem(goc)
    kt('đăng nhập từ lâu nhưng hôm nay còn dùng thì vẫn tính là đang dùng', (d.get('lan_dung'), d.get('dung_7')) == (ngay(0), 2), ra)
    kt('chưa dự án nào có AI: mọi số là 0, không phải thiếu số', d['ai'] == {'thang': ngay(0)[:7], 'ngay': ngay(0), 'lan': 0, 'vao': 0, 'ra': 0, 'usd': 0, 'thieu': 0, 'hong': 0, 'pt': 0, 'ngay_80': 0}, d)

    dau, truoc = ngay(0)[:7] + '-01', (nay.replace(day=1) - dt.timedelta(days=1)).isoformat()
    cai = 'CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT);'
    mot_ngay, goi = 'INSERT INTO chat_ai_ngay(ngay,lan,vao,ra,usd) VALUES(?,?,?,?,?)', "INSERT INTO dv_tc_goi(buoc_id,luot_id,vong,ngay,cong,model,vao,ra,usd,luc) VALUES(1,?,?,?,'claude',?,?,?,?,'')"
    ghi_db(tep('cua-hang', 'crm.db'), cai + chat, (mot_ngay, (ngay(0), 10, 1000, 50, 1.7)), (mot_ngay, (truoc, 99, 9, 9, 99)),
           ('INSERT INTO settings VALUES(?,?)', ('nguon_chat', json.dumps({'bat': True, 'ai': {'tran_usd': 2, 'tran_lan': 100, 'cach': KIN}}))))
    ghi_db(tep('dich-vu', 'crm.db'), cai + tro_ly, *((goi, (l, v, n, KIN, a, b, u)) for l, v, n, a, b, u in (
        (1, 1, ngay(0), 100, 10, .5), (1, 1, ngay(0), 100, 10, .25), (1, 2, ngay(0), 100, 10, .25), (900000001, 1, ngay(0), 7, 3, None), (2, 1, truoc, 5, 5, 50))))
    truoc_dem = {t: open(t, 'rb').read() for t in glob.glob(os.path.join(goc, '**', 'crm.db'), recursive=True)}
    d, ra = dem(goc)
    a = d.get('ai') or {}
    kt('cộng đủ hai sổ AI của mọi dự án, bỏ tháng trước', (a.get('vao'), a.get('ra'), a.get('usd')) == (1307, 83, 2.7), ra)
    from loi.crm import dv_tc, dv_tc_chay
    from loi.crm.nguon import ai_chat
    hoi = lambda ma, lam: lam(sqlite3.connect(tep(ma, 'crm.db')))  # noqa: E731
    cau = re.search(r"'thang': one\(db\.execute\('(SELECT .*?chat_ai_ngay WHERE ngay>=\?)'", ma_nguon('loi', 'crm', 'api_chat.py'))[1]
    man_chat = hoi('cua-hang', lambda c: c.execute(cau, (dau,)).fetchone())
    dv_tc_chay.hom_nay = lambda: ngay(0)
    man_tro_ly = hoi('dich-vu', dv_tc_chay.da_dung)
    kt('khớp với số mà hai màn của chính khách đang hiện', (a['lan'] - 1, a['usd']) == (man_chat[0] + man_tro_ly[0], round(man_chat[1] + man_tro_ly[1], 4)), (a, man_chat, man_tro_ly))  # bớt 1: lần nhờ điền phiếu không tính vào lượt ở màn của khách
    kt('một vòng nhiều lần gọi là một lượt, lần nhờ điền phiếu tính thêm một', a.get('lan') == 10 + 2 + 1, a)
    kt('lần gọi chưa có giá được nói ra', a.get('thieu') == 1, a)
    kt('phần trăm trần lấy nơi cao nhất: 1,7 trên 2 USD', (a.get('pt'), a.get('ngay_80')) == (85, 1), a)
    kt('số đếm không mang tên người, nội dung, tên dự án', not re.search(f'{KIN}|cua-hang|dich-vu|203.0.113', ra), ra)
    kt('chỉ đọc: dữ liệu và trần của khách y nguyên', all(open(t, 'rb').read() == v for t, v in truoc_dem.items()))
    if dau != ngay(0):
        ghi_db(tep('cua-hang', 'crm.db'), '', (mot_ngay, (dau, 90, 0, 0, .1)))
        kt('ngày trước trong tháng chạm trần vẫn được đếm, trần lượt cũng tính', (dem(goc)[0]['ai']['ngay_80'], dem(goc)[0]['ai']['pt']) == (2, 85))
        ghi_db(tep('cua-hang', 'crm.db'), '', ('DELETE FROM chat_ai_ngay WHERE ngay=?', (dau,)))

    # Dữ liệu hỏng
    ghi_db(tep('hong-cai', 'crm.db'), cai + chat, (mot_ngay, (ngay(0), 1, 1, 1, 1)), ("INSERT INTO settings VALUES('nguon_chat','{')", ()))
    ghi_db(tep('hong-so', 'crm.db'), cai + chat, (mot_ngay, (ngay(0), 1, 'chữ', 1, 1)))
    os.makedirs(tep('hong-tep'))
    open(tep('hong-tep', 'crm.db'), 'wb').write(b'khong phai du lieu' * 500)
    d, ra = dem(goc)
    kt('dự án hỏng không làm mất số của dự án khác, và được đếm là thiếu', (d['ai']['hong'], d['ai']['usd'], d['nguoi']) == (3, 2.7, 4) if d else False, ra)
    for t in ('hong-cai', 'hong-so', 'hong-tep'):
        shutil.rmtree(tep(t))

    gd = ma_nguon_khach('goi_du_lieu.py')
    tran = {b: (int(l), int(u)) for b, l, u in re.findall(r"\('(\w+)', '\w+', '\w*', \((\d+), (\d+)\)", gd)}
    kt('trần mặc định khớp với mã của dự án', tran == {'chat_ai_ngay': (ai_chat.MAC_DINH['tran_lan'], ai_chat.MAC_DINH['tran_usd']), 'dv_tc_goi': (dv_tc.MAC_DINH['tran_lan'], dv_tc.MAC_DINH['tran_usd'])}, tran)
    py = {t: open(t, encoding='utf-8').read() for t in glob.glob(os.path.join(GOC, 'loi', 'crm', '**', '*.py'), recursive=True) + glob.glob(os.path.join(GOC, 'du_an', '**', '*.py'), recursive=True)}
    so_usd = {b for c in py.values() for b, cot in re.findall(r'CREATE TABLE IF NOT EXISTS (\w+)\((.*?)\)(?: WITHOUT ROWID)?;', c, re.S) if re.search(r'\busd REAL', cot)}
    ghi_md = [t for t, c in py.items() if re.search(r"INTO md_ai\b|chen\(\w+, 'md_ai'", c)]
    kt('mọi bảng có cột tiền AI đều được đếm; md_ai còn trống vì chưa nơi nào ghi', so_usd == set(tran) | {'md_ai'} and not ghi_md, (so_usd, ghi_md))
    return dem(goc)[0]


def ma_nguon_khach(t):
    return open(os.path.join(KHACH, t), encoding='utf-8').read()


def ben_ghi(m, that):
    """Chặng 2: chương trình quyền root không tin số lấy từ dữ liệu khách."""
    s = importlib.util.spec_from_file_location('khach_nen', os.path.join(KHACH, 'khach_nen.py'))
    N = importlib.util.module_from_spec(s)
    s.loader.exec_module(N)
    o = N.sach_dem(that | {'ten': KIN, 'ds': [KIN]} | {'ai': that['ai'] | {'cau_hoi': KIN}})
    m.kt('bên ghi: ô lạ bị bỏ, số thật giữ nguyên', KIN not in json.dumps(o) and set(o) == {'nguoi', 'byte', 'lan_dung', 'dung_7', 'ai'} and o['ai'] == {k: v for k, v in that['ai'].items() if k != 'thang'} and o['lan_dung'] == that['lan_dung'], o)
    xau = [N.sach_dem(that | x) for x in ({'lan_dung': KIN}, {'dung_7': KIN}, {'dung_7': -1}, {'dung_7': True}, {'ai': KIN}, *({'ai': that['ai'] | {k: v}} for k, v in (('usd', float('nan')), ('usd', float('inf')), ('usd', -1), ('usd', KIN), ('lan', KIN), ('lan', 10**40), ('ngay', KIN))))]
    m.kt('bên ghi: sai dạng thành chưa có số', [x['lan_dung'] for x in xau[:1]] == [None] and all(x['dung_7'] is None for x in xau[1:4]) and all(x['ai'] is None for x in xau[4:]), xau)
    cu = N.sach_dem({'nguoi': 3, 'byte': 10})
    m.kt('bên ghi: chương trình đếm bản cũ thì ô mới trống', cu == {'nguoi': 3, 'byte': 10, 'lan_dung': None, 'dung_7': None, 'ai': None}, cu)
    hong = 0
    for x in ({}, [], {'nguoi': KIN, 'byte': 1}, {'nguoi': 1}):
        try:
            N.sach_dem(x)
        except N.Hong:
            hong += 1
    m.kt('bên ghi: thiếu số gốc thì giữ kết quả lần trước', hong == 4, hong)


def ben_doc(m):
    """Chặng 3: danh sách ở Bàn điều hành qua đường gọi thật."""
    kt, chu, nay = m.kt, m.nguoi('chu'), dt.date.today()
    ngay = lambda n: (nay - dt.timedelta(days=n)).isoformat()  # noqa: E731
    ai = lambda **o: {'lan': 10, 'vao': 1000, 'ra': 100, 'usd': 1.25, 'thieu': 0, 'hong': 0, 'pt': 10, 'ngay_80': 0, 'ngay': ngay(0)} | o  # noqa: E731
    K = {'dang-dung': (0, 'chay', {'lan_dung': ngay(0), 'dung_7': 3, 'ai': ai()}), 'sau-ngay': (0, 'chay', {'lan_dung': ngay(6), 'dung_7': 1, 'ai': ai(pt=79)}), 'bay-ngay': (0, 'chay', {'lan_dung': ngay(7), 'dung_7': 2, 'ai': ai(usd=.5, pt=80)}),
         'bo-be': (0, 'dung', {'lan_dung': ngay(50), 'dung_7': 0, 'ai': ai(pt=140)}), 'khoa-roi': (0, 'khoa', {'lan_dung': ngay(50), 'dung_7': 0, 'ai': None}), 'moi-mo': (2, 'chay', {'lan_dung': '', 'dung_7': 0}), 'chua-vao': (9, 'chay', {'lan_dung': '', 'dung_7': 0}),
         'ban-cu': (90, 'chay', {}), 'gia-mao': (0, 'chay', {'lan_dung': KIN, 'dung_7': KIN, 'ai': ai(lan=KIN) | {'hoi': KIN}, 'ten_khach': KIN}), 'tuong-lai': (0, 'chay', {'lan_dung': ngay(-30), 'dung_7': 1, 'ai': ai(ngay=ngay(-30))}),
         'thang-cu': (0, 'chay', {'lan_dung': ngay(0), 'dung_7': 1, 'ai': ai(ngay=(nay.replace(day=1) - dt.timedelta(days=1)).isoformat())}), 'vo-han': (0, 'chay', {'lan_dung': '2026-99-99', 'dung_7': 1, 'ai': ai(usd=float('inf'), la=KIN)})}
    nhieu = {f'nhieu-{i:02d}': (0, 'chay', {'lan_dung': ngay(20), 'dung_7': 0, 'ai': ai(usd=.01)}) for i in range(55)}
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=20)
    for ma, (tao, tt, o) in (K | nhieu).items():
        c.execute('INSERT INTO khach_thue(ma,ten,mien,goi,so_nguoi,het_han,tao) VALUES(?,?,?,?,?,?,?)', (ma, f'Công ty {ma}', f'{ma}.vi.du', 'co_ban', 5, ngay(-90), ngay(tao) + 'T08:00:00'))
        with open(os.path.join(os.environ['HP_KHACH_KQ'], ma + '.json'), 'w', encoding='utf-8') as f:
            json.dump({'trang_thai': tt, 'nguoi': 3, 'byte': 10, 'kich_hoat': True, 'luc': ngay(0)} | o, f)
    c.commit()
    c.close()
    lay = lambda q='': chu.get(D + q)[1]  # noqa: E731
    t1, t2 = lay(), lay('?trang=2')
    ds = {k['ma']: k for k in t1['ds'] + t2['ds']}
    hoi = {'bay-ngay', 'bo-be', 'chua-vao'} | set(nhieu)
    kt('không ai vào 7 ngày là cần hỏi thăm; khách đang khóa, vừa mở, chưa có số thì không', {k for k, v in ds.items() if v['hoi']} == hoi, {k for k, v in ds.items() if v['hoi']} ^ hoi)
    h1, h2 = lay('?loc=hoi'), lay('?loc=hoi&trang=2')
    kt('ô Cần hỏi thăm lọc và phân trang ở máy chủ', (len(h1['ds']), len(h2['ds']), h1['tong']) == (50, 8, 58) and {k['ma'] for k in h1['ds'] + h2['ds']} == hoi and h1['dem']['hoi'] == t1['dem']['hoi'] == 58, (len(h1['ds']), len(h2['ds']), h1['tong'], h1['dem']))
    kt('lọc kèm ô tìm', {k['ma'] for k in lay('?loc=hoi&q=bo-be')['ds']} == {'bo-be'} and not lay('?loc=hoi&q=dang-dung')['ds'])
    kt('số cũ không còn đúng thì số người về 0', ds['bay-ngay']['dung_7'] == 0 and ds['dang-dung']['dung_7'] == 3 and ds['sau-ngay']['dung_7'] == 1)
    kt('bản khách cũ: chưa có số, không hỏng, không bị coi là bỏ bê', all(ds['ban-cu'][x] is None for x in ('lan_dung', 'dung_7', 'ai')) and not ds['ban-cu']['hoi'] and ds['ban-cu']['nguoi'] == 3, ds['ban-cu'])
    kt('dữ liệu giả mạo, ngày sai, số vô hạn: thành chưa có số', all(ds[x]['ai'] is None for x in ('gia-mao', 'tuong-lai', 'thang-cu', 'vo-han')) and all(ds[x]['lan_dung'] is None for x in ('gia-mao', 'tuong-lai', 'vo-han')), [ds[x] for x in ('gia-mao', 'tuong-lai', 'vo-han')])
    kt('không chữ lạ nào đi qua bên đọc', KIN not in json.dumps([t1, t2, h1, h2], ensure_ascii=False))
    bao = {k: [c for c in v['can'] if 'AI' in c] for k, v in ds.items() if k in K}
    kt('báo từ 80% trần, chưa tới thì không', bao['bay-ngay'] == ['AI hôm nay đã dùng 80% trần'] and bao['bo-be'] == ['AI hôm nay đã chạm trần'] and not bao['sau-ngay'] and not bao['dang-dung'], bao)
    kt('khách gần chạm trần nằm trong ô Cần xem', {'bay-ngay', 'bo-be'} <= {k['ma'] for k in lay('?loc=xem')['ds']} and 'sau-ngay' not in {k['ma'] for k in lay('?loc=xem')['ds']})
    a = t1['dem']['ai']
    co = [v['ai'] for v in ds.values() if v['ai']]
    kt('tổng AI khớp từng khách, tính trên mọi trang, nói rõ bao nhiêu khách chưa có số', (a['usd'], a['lan'], a['vao'], a['chua']) == (round(1.25 * 3 + .5 + .01 * 55, 4), 590, 59000, 8) and round(sum(x['usd'] for x in co), 4) == a['usd'] and t2['dem'] == t1['dem'], a)
    def nhac_thu(**co_):
        with open(os.path.join(os.environ['HP_KHACH_KQ'], '_may.json'), 'w', encoding='utf-8') as f:
            json.dump({'ip': '203.0.113.5', 'duoi': ['vi.du'], 'luc': ngay(0)} | co_, f)
        return [c for c in lay('?q=ban-cu')['ds'][0]['can'] if 'thử khôi phục' in c]
    with open(os.path.join(os.environ['HP_KHACH_KQ'], 'ban-cu.json'), 'w', encoding='utf-8') as f:
        json.dump({'trang_thai': 'chay', 'nguoi': 3, 'byte': 10, 'kich_hoat': True, 'sao_luc': ngay(0) + 'T03:20:00'}, f)
    kt('nhắc thử khôi phục chỉ khi máy chủ đã cài phần đó', nhac_thu() == [] and nhac_thu(thu=True) == ['Quá 30 ngày chưa thử khôi phục'], nhac_thu(thu=True))
    os.remove(os.path.join(os.environ['HP_KHACH_KQ'], 'moi-mo.json'))
    sc = chu.get(f"{D}/so-cuu?id={ds['moi-mo']['id']}")
    kt('Sơ cứu khách chưa có số nào: nói chưa biết, không lỗi; khách không có thì báo rõ', sc[0] == 200 and {s['ten'] for s in sc[1]['so'] if s['chu'] is None} >= {'Tài khoản đang mở', 'Dung lượng', 'Sao lưu gần nhất', 'Thử khôi phục'} and chu.get(f'{D}/so-cuu?id=99999')[0] == 404, sc)
    kt('chỉ Chủ hệ thống xem được', all(m.nguoi(t).get(D + q)[0] == 403 for t in ('hr', 'gd', 'a') for q in ('', '?loc=hoi')))
    kt('ô lọc lạ thì báo', chu.get(D + '?loc=la')[0] == 400 and set(khach_ds.LOC) == {'chay', 'xem', 'han', 'qua', 'hoi'})


try:
    with May(8792) as may:
        ben_ghi(may, dem_khach(may))
        ben_doc(may)
        shutil.rmtree(TAM, ignore_errors=True)  # May tự thoát khi đóng, finally bên dưới chỉ kịp chạy khi có lỗi
finally:
    shutil.rmtree(TAM, ignore_errors=True)
