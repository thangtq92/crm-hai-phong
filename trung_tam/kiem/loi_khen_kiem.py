"""Kiểm lời khen: chưa nhập giá trị thì tắt, ai khen được gì, ba lời một ngày kể cả bấm cùng lúc, không lộ nội dung gốc ra nhóm chung. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/loi_khen_kiem.py"""
import datetime as dt
import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import threading

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402

T, K, CD = '/tt/api/tc/', '/tt/api/khen', '/tt/api/khen/cai-dat'
GT = ['Thử một', 'Thử hai', 'Thử ba', 'Thử bốn']
KIN = 'noidungkin'
with May(0) as m:
    kt = m.kt
    TEN = ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la')
    ID = {t: i for i, t in enumerate(TEN, 1)}
    chu, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'tn', 'a', 'b', 'c', 'la'))

    def sql(lenh, *ts):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()

    so = iter(range(1, 999))
    nhom = lambda u, ten, ai: u.post(T + 'nhom', {'ten': ten, 'nguoi': [ID[i] for i in ai]})[1]['phong']['id']  # noqa: E731
    gui = lambda u, p, nd=None: u.post(T + 'gui', {'p': p, 'nd': nd or f'{KIN} {next(so)}', 'khoa': secrets.token_hex(8)})[1]['tin']['id']  # noqa: E731

    def khen(u, tin=None, viec=None, **them):
        return u.post(K, {**({'tin': tin} if tin else {'viec': viec}), 'gia_tri': GT[0], 'cau': 'Bạn đã giúp cả đội xong sớm', **them})
    sang_mai = lambda: sql("UPDATE loi_khen SET luc=datetime(luc,'-1 day')")  # noqa: E731  coi như mọi lời đã gửi là của hôm qua
    chung_co = lambda: sql("SELECT nd,chuyen,tk_id FROM tc_tin WHERE phong_id=? AND kieu='ht' ORDER BY id", CHUNG)  # noqa: E731

    CHUNG = nhom(chu, 'Cả công ty', [t for t in TEN if t not in ('chu', 'la')])
    P = nhom(a, 'Nhóm kín thử', ['b'])
    t1 = gui(b, P)

    # ---------- Chưa nhập giá trị ----------
    s, r = a.get(K)
    kt('mặc định tắt, không có giá trị điền sẵn', s == 200 and r['bat'] is False and r['gia_tri'] == [] and chu.get(CD)[1]['gia_tri'] == [], r)
    kt('đang tắt: máy chủ từ chối khen', khen(a, t1)[0] == 409)
    kt('đang tắt: chat không hiện nút', a.get(T + 'phong')[1]['khen'] is False)
    kt('đang tắt: không có loại báo Lời khen ở Cách nhận', 'khen' not in {i['loai'] for i in a.get('/tt/api/tb/cach')[1]['ds']})

    # ---------- Cài đặt ----------
    dat = lambda gt=GT, phong=0, u=chu: u.post(CD, {'gia_tri': gt, 'phong': phong})  # noqa: E731
    kt('chỉ Chủ hệ thống xem, đổi được cài đặt', [i for u in (a, tn, m.nguoi('gd'), m.nguoi('hr')) for i in (u.get(CD)[0], dat(u=u)[0])] == [403] * 8)
    kt('ba, sáu giá trị, trùng, quá ngắn, sai kiểu: từ chối', [dat(g)[0] for g in (GT[:3], GT + ['x5', 'x6'], GT[:3] + ['thử MỘT'], GT[:3] + ['x'], 'abcd', [1, 2, 3, 4], GT[:3] + ['  '])] == [400] * 7)
    kt('nhóm mình không ở trong, nhắn riêng, nhóm không có: từ chối', [dat(phong=p)[0] for p in (P, chu.post(T + 'rieng', {'nguoi': ID['a']})[1]['phong']['id'], 99999, 'x')] == [400] * 4)
    kt('danh sách nhóm để chọn không có nhóm mình không ở', [n['id'] for n in chu.get(CD)[1]['nhom']] == [CHUNG], chu.get(CD))
    s, r = dat()
    kt('nhập bốn giá trị là bật', s == 200 and r['gia_tri'] == GT and a.get(K)[1]['bat'] and a.get(T + 'phong')[1]['khen'] is True, r)
    kt('đổi cài đặt có ghi nhật ký', any('Lời khen' in r[0] for r in sql("SELECT chi_tiet FROM nhat_ky WHERE viec='Cài đặt hệ thống'")))

    # ---------- Khen tin nhắn ----------
    kt('câu quá ngắn, quá dài, giá trị lạ, sai kiểu, không chọn gì: từ chối', [khen(a, t1, cau='Tốt')[0], khen(a, t1, cau='x' * 301)[0], khen(a, t1, gia_tri='Giá trị lạ')[0], khen(a, t1, cau=['x'])[0], a.post(K, {'tin': t1, 'viec': 3, 'gia_tri': GT[0], 'cau': 'Câu đủ dài đây'})[0], a.post(K, {'gia_tri': GT[0], 'cau': 'Câu đủ dài đây'})[0]] == [400] * 6)
    kt('người ngoài nhóm, cả Chủ hệ thống, không khen được tin trong nhóm kín', [khen(u, t1)[0] for u in (c, chu, la)] == [404] * 3)
    kt('không tự khen mình', khen(b, t1)[0] == 400 and khen(b, t1, ai=ID['a'])[0] == 400)
    s, r = khen(a, t1, ai=ID['c'])
    kt('khen được, người nhận là người viết tin chứ không phải mã gửi lên', s == 200 and r == {'con': 2, 'nhom': False} and sql('SELECT boi,ai FROM loi_khen') == [(ID['a'], ID['b'])], (s, r))
    kt('không chọn nhóm chung thì không đăng ở đâu', not sql("SELECT 1 FROM tc_tin WHERE kieu='ht'"))
    kt('một tin chỉ khen một lần', khen(a, t1)[0] == 409)
    r = b.get(K)[1]['ds']
    kt('người được khen thấy ở Trang của tôi, mở lại được tin', len(r) == 1 and r[0]['boi']['id'] == ID['a'] and r[0]['gia_tri'] == GT[0] and r[0]['mo'].endswith(f'tin={t1}'), r)
    kt('người khác không thấy lời khen đó', [u.get(K)[1]['ds'] for u in (a, c, chu)] == [[]] * 3)
    kt('người được khen có chuông', sql("SELECT tai_khoan_id FROM tb_tin WHERE loai='khen'") == [(ID['b'],)])
    kt('trả về không có số đếm theo người, xếp hạng', set(b.get(K)[1]) == {'bat', 'gia_tri', 'con', 'moi_ngay', 'nhom', 'dai', 'them', 'ds'}, b.get(K)[1])

    # ---------- Nhóm chung, không lộ bản gốc ----------
    dat(phong=CHUNG)
    s, r = khen(a, gui(b, P), cau='Cảm ơn <@all> và <@7> vì đã hỗ trợ\nngay trong đêm')
    nd = chung_co()
    kt('đăng vào nhóm chung do CRM gửi', s == 200 and r['nhom'] and len(nd) == 1 and nd[0][2] is None, (r, nd))
    kt('nhóm chung chỉ có tên, giá trị, câu người khen viết', nd[0][0] == f"Người a khen <@{ID['b']}>: {GT[0]}\nCảm ơn @Tất cả và @Người c vì đã hỗ trợ ngay trong đêm" and json.loads(nd[0][1]) == {'noi': 'Lời khen'}, nd)
    thay = json.dumps(c.get(f'{T}tin?p={CHUNG}')[1], ensure_ascii=False)
    kt('người trong nhóm chung không thấy nội dung gốc, tên nhóm kín, mã nhóm kín', 'Người a khen' in thay and KIN not in thay and 'Nhóm kín' not in thay and f'p={P}' not in thay, thay[-600:])
    kt('câu khen không gọi được cả nhóm, chỉ nhắc người được khen', sql("SELECT n.tk_id FROM tc_nhac n JOIN tc_tin t ON t.id=n.tin_id WHERE t.kieu='ht'") == [(ID['b'],)])

    # ---------- Tin đã thu hồi, đã xóa ở phía mình, có trước lúc vào nhóm, chuyển tiếp ----------
    sang_mai()
    t2, t3, t4 = gui(b, P), gui(b, P), gui(b, P)
    b.post(T + 'thu-hoi', {'id': t2})
    a.post(T + 'xoa', {'id': t3})
    a.post(T + 'nhom/them', {'id': P, 'nguoi': [ID['c']]})
    kt('tin thu hồi, tin mình đã xóa, tin có trước lúc vào nhóm: không khen được', [khen(a, t2)[0], khen(a, t3)[0], khen(c, t4)[0]] == [404] * 3)
    b.post(T + 'chuyen', {'id': t4, 'phong': [P], 'nguoi': []})
    t5 = sql("SELECT MAX(id) FROM tc_tin WHERE phong_id=? AND chuyen<>''", P)[0][0]
    kt('tin chuyển tiếp, tin hệ thống: không khen được', [khen(a, t5)[0], khen(a, sql("SELECT MAX(id) FROM tc_tin WHERE kieu='ht'")[0][0])[0]] == [400] * 2)
    a.post(T + 'nhom/bot', {'id': P, 'nguoi': ID['c']})
    kt('đã ra khỏi nhóm thì không khen được nữa', khen(c, gui(b, P))[0] == 404)

    # ---------- Việc giao trong chat ----------
    han = (dt.datetime.now() + dt.timedelta(days=3)).strftime('%Y-%m-%dT17:00')
    v = a.post(T + 'viec', {'p': P, 'nd': f'{KIN} việc chat', 'ai': [ID['a'], ID['b']], 'han': han})[1]['tin']['id']
    kt('việc trong chat chưa xong: không khen được', khen(a, v)[0] == 400)
    for u in (a, b):
        u.post(T + 'viec/xong', {'id': v, 'xong': True, 'kq': 'Đã làm xong'})
    kt('hai người cùng xong thì phải chọn đúng người, không chọn mình', [khen(a, v)[0], khen(a, v, ai=ID['c'])[0], khen(a, v, ai=ID['a'])[0], khen(a, v, ai=ID['b'])[0]] == [400, 400, 400, 200])

    # ---------- Phiếu việc riêng ----------
    s, r = tn.post('/tt/api/viec', {'ten': f'{KIN} phiếu', 'xong_khi': 'Có bảng', 'han': han[:10], 'ai': ID['b'], 'duyet': False})
    ph = r['id']
    kt('phiếu chưa xong: không khen được, không có nút', khen(tn, viec=ph)[0] == 400 and tn.get(f'/tt/api/viec/mot?id={ph}')[1]['khen'] is False)
    b.post('/tt/api/viec/buoc', {'id': ph, 'viec': 'nhan'})
    s, r = b.post('/tt/api/viec/buoc', {'id': ph, 'viec': 'xong', 'ly_do': 'Đã gửi bảng'})
    kt('phiếu xong: người giao có nút, người làm không có', tn.get(f'/tt/api/viec/mot?id={ph}')[1]['khen'] is True and b.get(f'/tt/api/viec/mot?id={ph}')[1]['khen'] is False, r)
    kt('người không được xem phiếu: không khen được', [khen(u, viec=ph)[0] for u in (a, c, la)] == [404] * 3)
    truoc = len(chung_co())
    kt('người giao khen được, người làm không tự khen', khen(tn, viec=ph)[0] == 200 and khen(b, viec=ph)[0] == 400)
    kt('khen rồi thì phiếu hết nút Khen', tn.get(f'/tt/api/viec/mot?id={ph}')[1]['khen'] is False)
    nd = chung_co()
    kt('khen việc riêng: nhóm chung không có tên việc, mã việc', len(nd) == truoc + 1 and KIN not in str(nd) and 'viec=' not in str(nd), nd[-1])
    kt('người làm mở lại được phiếu từ lời khen', b.get(K)[1]['ds'][0]['mo'].endswith(f'viec={ph}'))

    # ---------- Ba lời một ngày ----------
    sang_mai()
    tin = [gui(b, P) for _ in range(8)]
    kq = []
    ds = [threading.Thread(target=lambda i=i: kq.append(khen(a, i)[0])) for i in tin]
    for i in ds:
        i.start()
    for i in ds:
        i.join()
    kt('tám lượt bấm cùng lúc chỉ được ba', sorted(kq) == [200] * 3 + [429] * 5 and a.get(K)[1]['con'] == 0, kq)
    kt('người khác vẫn còn đủ lời khen của mình', c.get(K)[1]['con'] == 3)
    sang_mai()
    kq = []
    mot = gui(b, P)
    ds = [threading.Thread(target=lambda: kq.append(khen(a, mot)[0])) for _ in range(5)]
    for i in ds:
        i.start()
    for i in ds:
        i.join()
    kt('bấm một tin nhiều lần cùng lúc chỉ ra một lời khen, hôm sau khen tiếp được', sorted(kq) == [200] + [409] * 4, kq)
    p1, p2 = b.get(K)[1], b.get(K + '?trang=2')[1]
    kt('Trang của tôi lấy từng trang, không lặp', len(p1['ds']) == 5 and p1['them'] and p2['ds'] and not {i['id'] for i in p1['ds']} & {i['id'] for i in p2['ds']}, (len(p1['ds']), len(p2['ds'])))

    # ---------- Nhóm chung đổi tính chất, người nghỉ, tắt lại ----------
    truoc = len(chung_co())
    sql("UPDATE tc_phong SET da='mot' WHERE id=?", CHUNG)
    s, r = khen(a, gui(b, P))
    kt('nhóm chung thành nhóm dự án: vẫn khen được nhưng thôi đăng, cài đặt báo hỏng', s == 200 and not r['nhom'] and len(chung_co()) == truoc and chu.get(CD)[1]['hong'] and dat(phong=CHUNG)[0] == 400, r)
    sql("UPDATE tc_phong SET da='' WHERE id=?", CHUNG)
    t6 = gui(b, P)
    a.post(T + 'nhom/bot', {'id': P, 'nguoi': ID['b']})
    kt('không còn ở nhóm thì lời khen cũ không kèm đường mở tin', all('tin=' not in i['mo'] for i in b.get(K)[1]['ds']))
    sql('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', ID['b'])
    kt('không khen người đã nghỉ', khen(a, t6)[0] == 400)
    sql('UPDATE tai_khoan SET hoat_dong=1 WHERE id=?', ID['b'])
    kt('đang bật: người chưa khen phiếu thì thấy nút', chu.get(f'/tt/api/viec/mot?id={ph}')[1]['khen'] is True)

    # ---------- Phiếu đang mở: chạy đúng dòng gắn nút Khen của viec-phieu.js với loi-khen.js ----------
    JS = """
    const fs = require('fs'), [phieu, khen] = process.argv.slice(2).map(t => fs.readFileSync(t, 'utf8')), nut = phieu.split('\\n').find(l => l.includes("'[data-khen]'"));
    let bam, luu, hong = false; const ve = [], App = { me: {}, toast() {}, lam: (b, f) => f(), modal: m => { luu = m.luu; } }, html = () => '', o = html, chon = html, icon = html;
    const api = { get: async () => ({ bat: true, con: 3, gia_tri: ['x'] }), post: async () => { if (hong) throw new Error('từ chối'); } };
    eval(khen); const D = { khen: true, viec: { ai: { id: 2, ten: 'b' } } }, id = 1, d = {}, taiJs = async () => {}, v = () => ve.push(D.khen), on = (a, b, c, f) => { bam = f; };
    eval(nut);
    (async () => { await bam({}); hong = true; await luu({ gia_tri: 'x', cau: 'c' }).catch(() => {}); const truoc = [D.khen, ve.length]; hong = false; await luu({ gia_tri: 'x', cau: 'c' }); console.log(JSON.stringify([...truoc, ve])); })();
    """
    if shutil.which('node'):
        web = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
        r = subprocess.run(['node', '-', *(os.path.join(web, i) for i in ('viec-phieu.js', 'loi-khen.js'))], input=JS, capture_output=True, text=True, encoding='utf-8', timeout=60)
        kt('gửi lời khen xong thì nút Khen trên phiếu đang mở mất ngay, bị từ chối thì còn', r.stdout.strip() == '[true,0,[false]]', r.stdout + r.stderr[-600:])
    else:
        print('Nút Khen trên phiếu đang mở: CHƯA thử, máy này không có Node')

    s, r = dat([])
    kt('để trống là tắt: hết nút, máy chủ từ chối, lời khen cũ còn', s == 200 and khen(a, t6)[0] == 409 and a.get(T + 'phong')[1]['khen'] is False and chu.get(f'/tt/api/viec/mot?id={ph}')[1]['khen'] is False and len(m.nguoi('b').get(K)[1]['ds']) == 5)
