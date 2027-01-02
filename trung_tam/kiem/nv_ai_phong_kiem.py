"""Kiểm nhóm chat của ba đội AI mới và việc nhắc chỗ kẹt: lập một lần, giao theo số thật cho người phụ trách, đo lại mới khép, dự án không trả lời thì giữ nguyên, nghe người nhắc tên. Nút Tôi nhận, quá giờ, dự án kín: nv_ai_nhan_kiem.py.
Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_phong_kiem.py"""
import json
import os
import secrets
import sqlite3
import subprocess
import sys
import time

if os.name != 'nt':
    os.environ['TZ'] = 'Asia/Ho_Chi_Minh'
    time.tzset()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import nv_ai as NV, nv_ai_ca as CA, nv_ai_diem as DV, nv_ai_giao as GV, nv_ai_nghe as NG, nv_ai_phong as PH  # noqa: E402

T = '/tt/api/tc/'
kho = lambda **k: {'loi': None, 'cu': False, 'viec': None, 'nay': None, 'ten': 'X', 'ma': 'x', 'du': 7, 'dich': '/x', 'dich_viec': '/x', 'dich_duyet': '/x'} | k  # noqa: E731
ca = lambda khoa, ma, so=1, ten='', **k: {'khoa': khoa, 'ma': ma, 'so': so, 'ten': ten or f'{so} việc {khoa}', 'cach': 'Mở ra xem', 'dich': '/admin#phong-marketing', 'gap': 0, 'dem': True, 'da': '', 'luc': ''} | k  # noqa: E731

with May(8793) as m:
    kt = m.kt
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q, a = m.nguoi('quyetthang'), m.nguoi('a')
    AI = {r['ai']: r['id'] for r in c.execute("SELECT id,ai FROM tai_khoan WHERE ai<>''")}
    so = lambda s, *t: c.execute(s, t).fetchone()[0]  # noqa: E731
    nhom = lambda d: so("SELECT gia_tri FROM rieng WHERE khoa=?", 'ai_nhom_' + d)  # noqa: E731
    tv = lambda p: {r[0] for r in c.execute("SELECT tk_id FROM tc_tv WHERE phong_id=? AND ra=''", (p,))}  # noqa: E731
    tin = lambda p: [dict(r) for r in c.execute("SELECT id,tk_id,nd,goc_id,ca_nhom,chuyen FROM tc_tin WHERE phong_id=? AND kieu='tin' ORDER BY id", (p,))]  # noqa: E731

    def chay(ma):
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f'import sys; sys.path.insert(0,{GOC!r})\nfrom trung_tam import nv_ai_phong as PH, nv_ai_ca as CA, nv_ai_diem as DV, nv_ai_giao as GV, nv_ai_nghe as NG, nv_ai_nhom as N, nen\n{ma}'],
                           env={**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an')}, capture_output=True, text=True, encoding='utf-8', timeout=60)
        if r.returncode:
            kt('chạy không lỗi', False, r.stderr[-900:])
        return r.stdout

    def luot(ds, biet=('v:',), doi='mkt'):
        co = {v['khoa'] for v in ds}
        het = [ca(r[0], r[1], 0) for r in c.execute("SELECT khoa,ma FROM ai_ca WHERE doi=? AND tt IN('lam','soat')", (doi,)) if biet and r[0].startswith(biet) and r[0] not in co]  # đo được và đã hết
        chay(f'CA.do = lambda d: {ds + het!r}\nGV.mot_luot({doi!r})')

    # ---------- Lập nhóm ----------
    chay("import hashlib; N.MOI_CUNG=hashlib.sha256(nen.db().execute('SELECT ten FROM tai_khoan WHERE id=2').fetchone()[0].lower().encode()).hexdigest()[:16]\nfor i in (1,2):\n    for d in PH.TEN: PH.lap(d)")
    P = {d: int(nhom(d)) for d in PH.TEN}
    ten = {d: so('SELECT ten FROM tc_phong WHERE id=?', p) for d, p in P.items()}
    kt('lập đúng ba nhóm, mỗi nhóm một lần', ten == PH.TEN and so("SELECT COUNT(*) FROM tc_phong WHERE ten LIKE 'HPG - Phòng %'") == 3, ten)
    kt('mỗi nhóm chỉ có chủ dự án, người mời cùng và đúng agent của đội', all(tv(P[d]) - {2} == {1} | {AI[v['ma']] for v in CA.DOI[d].VAI} for d in P))
    kt('Leader chào, mọi agent tự giới thiệu trong chủ đề, một lần', all(len(tin(P[d])) == len(CA.DOI[d].VAI) and tin(P[d])[0]['tk_id'] == AI[CA.TRUONG[d]] and all(t['goc_id'] == tin(P[d])[0]['id'] for t in tin(P[d])[1:]) for d in P))
    kt('không ai tự soát việc mình', all(CA.nguoi_soat(v['doi'], k) != k for k, v in CA.VAI.items()) and all(CA.nguoi_soat('cn', k) != k for k in NV.TEN))
    MK = P['mkt']
    # Nhóm đã lập từ bản trước, đội thêm vai mới: như thể Soạn tin chưa từng ở nhóm, còn Website thì đã bị mời ra
    c.execute('DELETE FROM tc_tv WHERE phong_id=? AND tk_id=?', (MK, AI['mkt-soan-tin']))
    c.execute("UPDATE tc_tv SET ra='2026-12-31T08:00:00' WHERE phong_id=? AND tk_id=?", (MK, AI['mkt-website']))
    n = len(tin(MK))
    chay('for _ in 1, 2:\n    for d in CA.TRUONG: PH.vao_them(d)')
    t = tin(MK)[n:]
    kt('vai mới vào nhóm đã lập, chào đúng một lần; người đã bị mời ra thì không đưa vào lại', AI['mkt-soan-tin'] in tv(MK) and AI['mkt-website'] not in tv(MK) and len(t) == 2 and t[0]['tk_id'] == AI['mkt-truong'] and f"<@{AI['mkt-soan-tin']}>" in t[0]['nd']
       and t[1]['tk_id'] == AI['mkt-soan-tin'] and t[1]['goc_id'] == t[0]['id'] and len(tin(P['qc'])) == 13, t)
    c.execute("UPDATE tc_tv SET ra='' WHERE phong_id=? AND tk_id=?", (MK, AI['mkt-website']))

    # ---------- Giao cho người phụ trách, báo, đo lại, khép ----------
    c.executemany("INSERT INTO ai_phu_trach(doi,da,tk,boi,luc) VALUES(?,'',1,1,'x')", [('mkt',), ('qc',)])
    n = len(tin(MK))
    luot([ca('v:a', 'mkt-bien-tap', 5), ca('v:b', 'mkt-website', 2), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    t = tin(MK)[n:]
    kt('mỗi lượt giao tối đa hai việc, việc gấp trước, Leader nhắc người phụ trách, không nhắc nhân sự AI, có nút mở', len(t) == 2 and 'v:c' in t[0]['nd'] and all(i['tk_id'] == AI['mkt-truong'] and i['nd'].startswith('<@1>') and i['nd'].count('<@') == 1 and json.loads(i['chuyen'])['duong'] for i in t), t)
    luot([ca('v:a', 'mkt-bien-tap', 5), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    kt('số không đổi thì không nhắn lại', len(tin(MK)) == n + 2)
    luot([ca('v:a', 'mkt-bien-tap', 2), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    t, goc = tin(MK)[n + 1], tin(MK)[n + 1]['id']
    kt('số giảm: sửa tại chỗ tin đang mở, không nhắn thêm', len(tin(MK)) == n + 2 and '2 việc v:a' in t['nd'] and '5 việc' not in t['nd'] and t['nd'].endswith('Chưa ai nhận.'), t)
    k = len(tin(MK))
    luot([], ())
    kt('dự án không trả lời: giữ nguyên, không báo xong', len(tin(MK)) == k and so("SELECT COUNT(*) FROM ai_ca WHERE tt='lam'") == 2)
    luot([ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    kt('số vừa về 0: chờ đo lại, chưa nhắn, chưa khép', len(tin(MK)) == k and so("SELECT tt FROM ai_ca WHERE khoa='v:a'") == 'soat', tin(MK)[k:])
    luot([ca('v:a', 'mkt-bien-tap', 4), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    t = tin(MK)[n + 1]
    kt('đo lại vẫn còn: sửa số mới tại chỗ, việc vẫn mở', len(tin(MK)) == k and '4 việc v:a' in t['nd'] and so("SELECT tt FROM ai_ca WHERE khoa='v:a'") == 'lam', t)
    for _ in 1, 2:
        luot([ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    t = tin(MK)[n + 1]
    kt('đo lại hai lần đều hết: tin giao ghi Đã hết kẹt, số từ mấy về 0, không nói ai làm xong', 'Đã hết kẹt, số từ 4 về 0' in t['nd'] and 'Chưa có ai bấm nhận' in t['nd'] and t['id'] == goc and len(tin(MK)) == k and so("SELECT tt FROM ai_ca WHERE khoa='v:a'") == 'xong', t)
    luot([ca('v:a', 'mkt-bien-tap', 1), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    kt('kẹt lại trong ngày thì mở lại đúng việc cũ, không tin mới', len(tin(MK)) == k and so("SELECT COUNT(*) FROM ai_ca WHERE khoa='v:a'") == 1 and so("SELECT COUNT(*) FROM ai_ca WHERE khoa='v:a' AND tt='lam'") == 1)
    for so_d in 1, 0, 0:  # một chỗ khác hết kẹt thật
        luot([ca('v:c', 'mkt-cham-khach', 3, gap=1), ca('v:a', 'mkt-bien-tap', 1), ca('v:d', 'mkt-website', so_d)])
    # Gợi ý chung chung của bản cũ còn mở trong kho: đóng, không nhắn
    c.executemany("INSERT INTO ai_ca(doi,phong,khoa,ma,ten,so,nhe,tu,luc) VALUES('mkt',?,?,'mkt-website','gợi ý',1,1,'2026-12-31T08:00:00','2026-12-31T08:00:00')", [(MK, f'n:{i}') for i in range(3)])
    k = len(tin(MK))
    luot([ca('v:c', 'mkt-cham-khach', 3, gap=1), ca('v:a', 'mkt-bien-tap', 1)])
    kt('gợi ý chung chung của bản cũ: đóng hết, không nhắn, không ghi là xong', len(tin(MK)) == k and so("SELECT COUNT(*) FROM ai_ca WHERE nhe=1 AND tt='thoi'") == 3 and not so("SELECT COUNT(*) FROM ai_ca WHERE nhe=1 AND tt<>'thoi'"))
    k = len(tin(MK))
    chay("DV.GIUA=('00:00','99:99'); N.SANG=('00:00','99:99'); N.dau_ngay=None\nimport trung_tam.nv_ai_chat as C; C.TONG_KET='00:00'\nDV.diem_viec(); DV.diem_viec()")
    t = tin(MK)[k:]
    kt('điểm việc sáng, giữa ngày, tổng kết: mỗi thứ một tin một ngày do Leader gửi', len(t) == 3 and all(i['tk_id'] == AI['mkt-truong'] and 'Chưa ai nhận 2 việc:' in i['nd'] and 'Hôm nay hết kẹt 1 chỗ' in i['nd'] for i in t), t)
    kt('đội chưa có việc gì thì không điểm việc', len(tin(P['qc'])) == 13)

    # ---------- Nghe ----------
    def noi(u, nd, p=MK, **k):
        r = u.post(T + 'gui', {'p': p, 'nd': nd, 'khoa': secrets.token_hex(12), **k})
        kt('gửi tin được', r[0] == 200, r)
        i, r = r[1]['tin']['id'], []
        for _ in range(12):
            time.sleep(.25)
            r = [t for t in tin(p) if t['id'] > i]
            if r:
                break
        return i, r

    dem = lambda: so('SELECT COUNT(*) FROM yc_muc')  # noqa: E731
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(90000,'tay:moc','tay','mốc','xoa','2026-01-01T08:00:00')")  # số mới không trùng mã đã xong trong Sổ thật
    y = dem()
    i, r = noi(q, f"<@{AI['mkt-bien-tap']}> tới đâu rồi?")
    kt('hỏi tình hình: đúng agent đáp theo sổ, nói đã báo chứ không nhận là đang giữ, trong chủ đề của tin, không tạo yêu cầu', len(r) == 1 and r[0]['tk_id'] == AI['mkt-bien-tap'] and 'Chỗ kẹt tôi đã báo cho người phụ trách' in r[0]['nd'] and 'Chưa ai nhận 1 việc' in r[0]['nd'] and 'đang giữ' not in r[0]['nd'] and r[0]['goc_id'] == i and dem() == y, r)
    i, r = noi(q, 'Hi <@all>')
    kt('chào cả nhóm: Leader đáp một tin, kể tình hình', len(r) == 1 and r[0]['tk_id'] == AI['mkt-truong'] and '0 việc đã có người nhận, 2 việc chưa ai nhận' in r[0]['nd'], r)
    i, r = noi(q, f"<@{AI['mkt-website']}> viết giúp mười bài về phần mềm quản lý kho cho xưởng cơ khí")
    ycid = so('SELECT MAX(id) FROM yc_muc')
    kt('chủ dự án giao việc: có mã, nằm ở Chờ duyệt, có nút mở', dem() == y + 1 and so('SELECT tt FROM yc_muc WHERE id=?', ycid) == 'moi' and f'YC-{ycid}' in r[0]['nd'] and 'duyet' in r[0]['chuyen'], r)
    chay(f'NG.nghe({i}); NG.nghe({i})')
    kt('đọc lại cùng một tin không ghi hai lần', dem() == y + 1)
    k = len(tin(MK))
    chay('NG.theo_doi()')
    kt('chưa đổi gì thì không báo', len(tin(MK)) == k)
    c.execute("UPDATE yc_muc SET tt='hang' WHERE id=?", (ycid,))
    chay('NG.theo_doi(); NG.theo_doi()')
    t = tin(MK)[k:]
    kt('được duyệt: đúng agent báo một lần trong chủ đề cũ', len(t) == 1 and t[0]['tk_id'] == AI['mkt-website'] and t[0]['goc_id'] == i and 'đã được duyệt' in t[0]['nd'], t)
    c.execute("UPDATE yc_muc SET tt='loai' WHERE id=?", (ycid,))
    chay('NG.theo_doi()')
    kt('không làm thì khép việc', so("SELECT tt FROM ai_ca WHERE khoa=?", f'yc:{ycid}') == 'thoi')
    kt('thêm nhân viên vào nhóm', q.post(T + 'nhom/them', {'id': MK, 'nguoi': [2]})[0] in (200, 400))
    ia = a.get('/tt/api/toi')[1]['user']['id']
    if ia not in tv(MK):
        q.post(T + 'nhom/them', {'id': MK, 'nguoi': [ia]})
    i, r = noi(a, f"<@{AI['mkt-website']}> bổ sung giúp từ khóa cho bài máy may, gọi khách 0912345678")
    d = dict(c.execute('SELECT * FROM yc_muc ORDER BY id DESC LIMIT 1').fetchone())
    kt('nhân viên giao: vào Chờ duyệt đứng tên người đó, tin đáp không lộ số điện thoại', d['tt'] == 'moi' and d['nguon'] == 'nv' and d['nguoi'] == ia and '0912' not in ''.join(t['nd'] for t in r), (d, r))
    b = m.nguoi('b')
    nv = lambda u: json.dumps(u.get('/tt/api/so-yeu-cau/nv')[1], ensure_ascii=False)  # noqa: E731
    kt('đồng nghiệp ngoài nhóm không đọc được việc giao trong nhóm, người gửi thì đọc được', '0912345678' not in nv(b) and '0912345678' in nv(a), nv(b)[:300])
    y, tl = dem(), next(t['id'] for t in reversed(tin(MK)) if t['tk_id'] == AI['mkt-website'])
    i, r = noi(q, 'Cảm ơn bạn nhiều nhé', trich=tl)
    i, r2 = noi(q, 'Phần này nên gọn lại một chút cho dễ đọc', trich=tl)
    kt('cảm ơn thì không ghi thành việc; trả lời tin mà không nhắc tên thì chỉ hướng dẫn', r == [] and dem() == y and len(r2) == 1 and 'nhắc tên' in r2[0]['nd'], (r, r2))
    c.execute("INSERT INTO ai_ca(doi,phong,khoa,ma,ten,tu,luc,tin,so) VALUES('yc',?,'yc:90000','mkt-website','x',?,?,?,1)", (MK, '2027-01-01', '2027-01-01', i))
    chay('NG.theo_doi()')
    t = tin(MK)[-1]
    kt('yêu cầu đã xóa: nói không làm nữa, không nói quay lại chờ duyệt', 'không làm nữa' in t['nd'] and so("SELECT tt FROM ai_ca WHERE khoa='yc:90000'") == 'thoi', t)
    i, r = noi(a, '<@all> chiều nay cả phòng họp lúc ba giờ nhé mọi người')
    kt('nhân viên nhắn cả nhóm chuyện của người: đội không chen vào', r == [], r)
    PN = q.post(T + 'nhom', {'ten': 'Nhóm thường', 'nguoi': [ia]})[1]['phong']['id']
    y = dem()
    i, r = noi(q, f"<@{AI['mkt-website']}> viết giúp mười bài về phần mềm kho", PN)
    kt('nhóm không phải của đội thì không nghe', r == [] and dem() == y)
    kt('câu hỏi tình hình và câu giao việc không lẫn nhau', [NG._hoi(i) for i in ('làm tới đâu rồi', 'việc xong chưa', 'Đang làm gì đấy', 'tình hình thế nào', 'Ổn không?')] == [True] * 5
       and not any(NG._hoi(i) for i in ('Nhanh tay viết ba bài về kho cho tuần này', 'Tiến độ đăng bài chậm quá, viết bù năm bài cho kịp', 'Viết giúp tôi 3 bài về kho được không?'))
       and [NG._hoi(i) for i in ('Làm báo cáo tình hình bán hàng tháng này', 'Thêm cột tiến độ vào bảng dự án', 'Sửa giúp phần in phiếu cho xưởng may')] == [False] * 3)

    # ---------- Số thật ----------
    ra = json.loads(chay("import json; print(json.dumps({d: CA.do(d) for d in CA.TRUONG}))"))
    kt('đo số thật cả bốn đội không lỗi; việc nào cũng có agent gợi ý, cách làm, đường mở', all(set(v) == set(ca('a', 'b')) and v['ma'] in AI and v['cach'] and v['dich'].startswith('/') and v['so'] >= 0 for ds in ra.values() for v in ds if v['ten']), ra)
    kt('đội Công nghệ thấy yêu cầu đang chờ duyệt', any(v['khoa'] == 'yc:moi' and v['so'] for v in ra['cn']), ra['cn'])
    cu, loi = kho(ma='c', cu=True, viec={'cho_duyet': 1, 'nhom': {'cat': 4, 'tang': 1}}, nay={'chi': 1}), kho(ma='l', loi='hỏng')
    kt('số quảng cáo cũ: không giao tắt hay tăng, không coi việc cũ là xong; dự án hỏng thì bỏ qua', {v['khoa'] for v in CA._qc([cu, loi])} == {'qc:c:duyet', 'qc:c:cu'})
    du = {'chi': 9, 'roas': 1, 'hoa_von': 2}
    kho_ = lambda **k: {v['khoa']: v['so'] for v in CA._qc([kho(ma='d', **k)])}  # noqa: E731
    kt('thiếu ngày tiền chi, chưa có số: mức hòa vốn là chưa biết, không phải đã hết', kho_(nay=du)['qc:d:hoa-von'] == 1 and 'qc:d:hoa-von' not in kho_(nay=du, du=6) and kho_() == {})
    vai = lambda **k: {v['khoa'].split(':')[-1]: v['so'] for v in CA._vai('mkt', 'z', {'vai': {'mkt-bien-tap': {'dang': 0, 'cho': 0, 'hong': 0, 'dat7': 0, 'bat': 1} | k}}) if v['ma'] == 'mkt-bien-tap'}  # noqa: E731
    kt('agent đang trống thì không sinh việc gợi ý', 'im' not in vai() and 'im' not in vai(dat7=1) and 'im' not in vai(bat=0) and set(vai()) == {'hong', 'cho'}, vai())
    r = json.loads(chay('''import json
A, B = {'ma': CA.PM.NHA, 'id': 1, 'trang_thai': 'chay'}, {'ma': 'khac', 'id': 2, 'trang_thai': 'chay'}
hoi = []
CA.PM.cac_du_an = lambda: [B, A]
CA.PM._hoi = lambda m: (hoi.append(m), (None, 'bận'))[1]
CA.PM.khach = lambda i: {'tre': i * 10}
print(json.dumps([CA.do('mkt'), hoi]))'''))
    kt('dự án nhà không trả lời: không lấy dự án khác thế vào, khách vẫn đếm của dự án nhà', [(v['khoa'], v['so']) for v in r[0]] == [('kh:tre', 10)] and set(r[1]) == {'hai-phong-global'}, r)
    r = json.loads(chay('''import json
from trung_tam import pl_github as L
nh = {f'viec/th-{i}': {'kq': k, 'luc': nen.bay_gio()[:17] + f'{59 - i:02}', 'sha': 's', 'chu': ''} for i, k in enumerate(['hong'] * 5 + ['dang', 'dat'])}
L._nhanh = lambda s: nh
s = {'loi': '', 'kiem_luc': nen.bay_gio()}
L.da_biet = lambda: s
a = [[v['khoa'], v['so'], v['gap']] for v in CA.do('cn') if v['khoa'][:3] == 'nh:']
s['kiem_luc'] = nen.lui_ngay(1)
print(json.dumps([a, [v['khoa'] for v in CA.do('cn') if v['khoa'][:3] == 'nh:']]))'''))
    kt('nhánh hỏng: giao mới ba, vẫn theo nhánh cũ còn hỏng; đang kiểm lại là chưa biết; số GitHub cũ thì thôi', r == [[[f'nh:th-{i}', 1, 1 if i < 3 else -1] for i in range(5)] + [['nh:th-6', 0, -1]], []], r)

    # ---------- Đủ mười việc vẫn nhận việc gấp ----------
    QC = [ca(f'v:q{i}', 'qc-truc-so', 1) for i in range(12)]
    for _ in range(6):
        luot(QC, doi='qc')
    n = so("SELECT COUNT(*) FROM ai_ca WHERE doi='qc'")
    luot(QC + [ca('v:gap', 'qc-truc-so', 1, gap=1)], doi='qc')
    kt('đủ việc thì thôi giao, riêng việc gấp vẫn giao', n == GV.MO and so("SELECT COUNT(*) FROM ai_ca WHERE doi='qc'") == n + 1)

    # ---------- Tắt ----------
    q.post(T + 'nhom/bot', {'id': MK, 'nguoi': AI['mkt-truong']})
    k = len(tin(MK))
    luot([ca('v:z', 'mkt-bien-tap', 9, gap=1)])
    chay("PH.lap('mkt')")
    i, r = noi(q, f"<@{AI['mkt-website']}> tới đâu rồi?")
    kt('mời Leader ra là đội im, không tự lập nhóm khác', len(tin(MK)) == k + 1 and r == [] and int(nhom('mkt')) == MK)
    kt('chuông không tạo cho tài khoản AI', so("SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id IN(SELECT id FROM tai_khoan WHERE ai<>'')") == 0)
    c.close()
