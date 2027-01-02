"""Kiểm việc đội AI giao cho người thật khi đổi người, trả lại, rời nhóm, bị khóa; và trần số tin mỗi ngày trong nhóm.
Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_chuyen_kiem.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nv_ai_giao_chung import A, B, CHU, NHAN, Kho, May, v  # noqa: E402

CU = '2020-01-01T00:00:00'
# Cả ngày chạy thật vòng mười phút với đồng hồ giả. doi: số đổi mỗi lượt
CA_NGAY = '''
import sys as _s
from trung_tam import kd_tu_giao, nv_ai_diem as DV, ns_nen
kd_tu_giao.duoc_chay = lambda: True
NOW = [None]
class Gio(dt.datetime):
    @classmethod
    def now(cls, tz=None): return NOW[0]
class Mod:
    datetime = Gio
    def __getattr__(self, n): return getattr(dt, n)
for n, m in list(_s.modules.items()):
    if n.startswith('trung_tam'):
        if hasattr(m, 'bay_gio'): m.bay_gio = lambda: NOW[0].isoformat(timespec='seconds')
        if hasattr(m, 'hom_nay'): m.hom_nay = lambda: NOW[0].date().isoformat()
        if getattr(m, 'dt', None) is not None: m.dt = Mod()
ns_nen.gio = lambda: NOW[0]
def ngay(ngay_, doi):
    t, i = dt.datetime.fromisoformat(ngay_ + 'T07:30:00'), 0
    while t.hour < 21:
        NOW[0], GV._luot['luc'] = t, None
        so = lambda j: DAY[(i * doi + j) % len(DAY)]
        ds = [{'khoa': f'qc:{d}:{k}', 'ma': 'qc-nhan-ban', 'so': so(j), 'dem': True, 'ten': f'{so(j)} {k}', 'cach': 'Xem số', 'dich': f'/{d}/#mkt-quang-cao', 'gap': g, 'da': d, 'luc': ''} for j, d in enumerate(('da-mot', 'da-hai')) for k, g in (('camp nên tắt', 1), ('camp đáng tăng', 0), ('camp chờ duyệt', 0), ('video mệt', 0), ('camp đợi bài', 0))]
        CA.do = lambda d: ds if d == 'qc' else []
        GV.vong(); DV.diem_viec() if not DV.ngay_nghi() else None
        t, i = t + dt.timedelta(minutes=10), i + 1
'''

with May(8798) as m:
    kt, k = m.kt, Kho(m)
    so, viec, tin, chuong, luot, chon = k.so, k.viec, k.tin, k.chuong, k.luot, k.chon
    q, a, b = m.nguoi('quyetthang'), m.nguoi('a'), m.nguoi('b')
    k.chay('for d in PH.TEN: PH.lap(d)')
    QC = k.nhom('qc')
    q.post('/tt/api/tc/nhom/them', {'id': QC, 'nguoi': [A, B]})
    nd = lambda i: k.mot('SELECT nd,chuyen FROM tc_tin WHERE id=?', i) or {'nd': '', 'chuyen': '{"ca": {"nut": -1}, "duong": ""}'}  # noqa: E731
    nut = lambda i: json.loads(nd(i)['chuyen'])['ca']['nut']  # noqa: E731
    roi = lambda ai: [i for i in chuong(ai, 'viec_moi') if i['tieu'].startswith('Việc đã chuyển')]  # noqa: E731

    # ---------- 1. Đã nhận rồi mà đổi người ----------
    chon('da-mot', A)
    x = v('qc:da-mot:x', 4)
    luot(x)
    d = viec('qc:da-mot:x')
    a.post(NHAN, {'id': d['id'], 'nhan': True})
    luot(x)
    kt('đã nhận, không ai đổi gì: việc vẫn của người đó', viec('qc:da-mot:x')['nguoi'] == A and viec('qc:da-mot:x')['nhan'] and not roi(A))
    chon('da-mot', B)
    for _ in 1, 2:
        luot(x)
    e, t = viec('qc:da-mot:x'), nd(viec('qc:da-mot:x')['tin'])['nd']
    kt('Chủ hệ thống đổi người sau khi đã nhận: lượt kế tiếp sang người mới, về chưa ai nhận, đếm lần giao mới', e['id'] == d['id'] and e['nguoi'] == B and e['nhan'] == '' and e['lan'] == 2 and e['tin'] != d['tin'], e)
    kt('tin mới nói chuyển từ ai, tin cũ hết nút', t.startswith(f'<@{B}>, Dự án Một: 4 camp đáng tăng tiền') and 'Chuyển từ Người a.' in t and t.endswith('\nChưa ai nhận.') and nut(d['tin']) == 0 and 'Đã chuyển cho Người b.' in nd(d['tin'])['nd'], t)
    kt('người cũ có đúng một chuông việc đã chuyển, và không bấm được nữa', len(roi(A)) == 1 and a.post(NHAN, {'id': d['id'], 'nhan': True})[0] == 403, roi(A))
    b.post(NHAN, {'id': d['id'], 'nhan': True})
    chon('da-mot', 0)
    luot(x)
    kt('bỏ người phụ trách sau khi đã nhận: việc rời người đó, báo một chuông', viec('qc:da-mot:x')['nguoi'] is None and viec('qc:da-mot:x')['nhan'] == '' and len(roi(B)) == 1 and nut(e['tin']) == 0)

    # ---------- Trả lại việc ----------
    chon('da-mot', A)
    luot(x)
    d = viec('qc:da-mot:x')
    a.post(NHAN, {'id': d['id'], 'nhan': True})
    n = len(chuong(CHU, 'viec_cham'))
    r = [b.post(NHAN, {'id': d['id'], 'nhan': False, 'ly': 'không phải tôi'})[0], a.post(NHAN, {'id': d['id'], 'nhan': False})[0]] + [a.post(NHAN, {'id': d['id'], 'nhan': False, 'ly': 'Phải đi công tác'})[0] for _ in (1, 2)]
    e, ch, t = viec('qc:da-mot:x'), chuong(CHU, 'viec_cham')[n:], nd(d['tin'])['nd'] if d['tin'] else nd(d['tin_rieng'])['nd']
    kt('trả lại việc: đúng người, phải có lý do, bấm đôi vẫn một chuông cho Chủ hệ thống', r == [403, 400, 200, 200] and len(ch) == 1 and 'trả lại' in ch[0]['tieu'] and 'công tác' in ch[0]['nd'] and e['nhan'] == '' and e['ly'], (r, ch))
    kt('nhóm thấy đã trả lại, chưa ai nhận, không thấy lý do; vẫn nhận lại được', t.endswith('Người a trả lại việc này. Chưa ai nhận.') and 'công tác' not in t and a.post(NHAN, {'id': d['id'], 'nhan': True})[0] == 200, t)

    # ---------- Người đã nhận bị khóa, nghỉ, mất quyền, rút khỏi dự án ----------
    for ten, hong, sua in (('bị khóa tài khoản', f'UPDATE tai_khoan SET hoat_dong=0 WHERE id={A}', f'UPDATE tai_khoan SET hoat_dong=1 WHERE id={A}'), ('bị rút khỏi dự án', f'UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id={A} AND du_an_id=1', f'UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id={A} AND du_an_id=1')):
        luot(x)
        co = viec('qc:da-mot:x')
        if not co['nhan']:
            a.post(NHAN, {'id': co['id'], 'nhan': True})
        co = viec('qc:da-mot:x')
        k.c.execute(hong)
        k.chay("TRA.clear()\nCA.do = lambda d: []\nGV.mot_luot('qc')")
        e = viec('qc:da-mot:x')
        kt(f'người đã nhận {ten}, dự án không trả lời: vẫn rời việc ngay', co['nhan'] and co['nguoi'] == A and e['nguoi'] is None and e['nhan'] == '' and e['tt'] == 'lam', (co, e))
        k.c.execute(sua)
        a = m.nguoi('a')
    luot(x)
    a.post(NHAN, {'id': viec('qc:da-mot:x')['id'], 'nhan': True})
    co = viec('qc:da-mot:x')
    luot(x, truoc="TRA['da-mot']['vai']['5'] = 'khong'")
    kt('người đã nhận không còn mở được màn của việc: rời việc', co['nhan'] and viec('qc:da-mot:x')['nguoi'] is None)
    luot(x)
    a.post(NHAN, {'id': viec('qc:da-mot:x')['id'], 'nhan': True})
    k.chay(f"from trung_tam import ns_nen as NS\nNS.db().execute(\"INSERT INTO nhan_vien(ma,ten,ngay_vao,nghi_viec,ngay_nghi,tai_khoan_id,tao) VALUES('T1','Người thử','2025-01-01',1,'2026-01-31',{A},'x') ON CONFLICT DO UPDATE SET nghi_viec=1,ngay_nghi='2026-01-31'\")\nNS.db().execute(\"UPDATE nhan_vien SET nghi_viec=1,ngay_nghi='2026-01-31' WHERE tai_khoan_id={A}\")\nCA.do = lambda d: []\nGV.mot_luot('qc')")
    kt('người đã nhận nghỉ việc theo hồ sơ nhân viên: rời việc', viec('qc:da-mot:x')['nguoi'] is None, viec('qc:da-mot:x'))
    k.chay(f'from trung_tam import ns_nen as NS\nNS.db().execute("UPDATE nhan_vien SET nghi_viec=0 WHERE tai_khoan_id={A}")')

    # ---------- 2. Quá hạn tính theo mỗi lần giao ----------
    cham = lambda: chuong(CHU, 'viec_cham')  # noqa: E731
    chon('da-hai', A)
    y = v('qc:da-hai:y', 3, da='da-hai')
    luot(y)
    n = len(cham())
    a.post(NHAN, {'id': viec('qc:da-hai:y')['id'], 'nhan': False, 'ly': 'bận việc khác'})
    chon('da-hai', B)
    luot(y)
    d = viec('qc:da-hai:y')
    kt('giao lại: hạn đặt mới, chưa tính là đã báo', d['nguoi'] == B and d['bao'] == '' and d['han'] > d['luc'] and len(cham()) == n + 1, d)
    for lan, ai in ((1, B), (2, A)):
        k.c.execute('UPDATE ai_ca SET han=? WHERE id=?', (CU, d['id']))
        n = len(cham())
        for _ in 1, 2:
            luot(y)
        kt(f'người mới im quá hạn, lần {lan}: Chủ hệ thống có đúng một chuông cho lần đó', len(cham()) == n + 1 and ('Người b' if ai == B else 'Người a') in cham()[-1]['nd'], cham()[n:])
        chon('da-hai', A if ai == B else B)
        luot(y)

    # ---------- 3. Ra khỏi nhóm trước khi bấm ----------
    d = viec('qc:da-hai:y')
    kt('đang giao cho người trong nhóm', d['nguoi'] == B and d['nhan'] == '')
    b.post('/tt/api/tc/nhom/roi', {'id': QC})
    if so("SELECT COUNT(*) FROM tc_tv WHERE phong_id=? AND tk_id=? AND ra=''", QC, B):
        q.post('/tt/api/tc/nhom/bot', {'id': QC, 'nguoi': B})
    for _ in 1, 2:
        luot(y)
    d = viec('qc:da-hai:y')
    kt('ra khỏi nhóm trước khi bấm: lượt kế tiếp có một tin riêng đủ nút, chuông trỏ vào đúng tin đó', d['tin_rieng'] and nut(d['tin_rieng']) == 1 and f"tin={d['tin_rieng']}" in chuong(B, 'viec_moi')[-1]['duong'] and so("SELECT COUNT(*) FROM tc_tin WHERE chuyen LIKE ? AND phong_id<>?", f'%"ca": {{"id": {d["id"]},%', QC) == 1 and not so("SELECT COUNT(*) FROM tc_tv WHERE phong_id=? AND tk_id=? AND ra=''", QC, B), d)
    kt('bấm ở tin riêng đó nhận được', b.post(NHAN, {'id': d['id'], 'nhan': True})[0] == 200 and nut(d['tin_rieng']) == 3)

    # ---------- 4, 6. Nút Chọn người, tin đếm ----------
    k.c.execute("DELETE FROM ai_phu_trach")
    k.c.execute("DELETE FROM rieng WHERE khoa LIKE 'ai_chua_nguoi%'")
    k.c.execute("UPDATE ai_ca SET tt='thoi'")
    k.c.execute('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=? AND du_an_id=2', (A,))  # A còn trong nhóm mà không vào Dự án Hai
    luot(v('qc:da-mot:m1'), v('qc:da-mot:m2'), v('qc:da-hai:h1', da='da-hai'), v('qc:da-hai:h2', da='da-hai'), v('qc:da-hai:h3', da='da-hai'))
    t = tin(QC)[-1]
    kt('tin đếm: dự án mọi người vào được thì ghi tên, còn lại một câu không tên', t['nd'].startswith('5 việc chưa có người phụ trách: Dự án Một 2, và 3 việc ở dự án khác.') and 'Dự án Hai' not in t['nd'], t)
    xem = lambda u: next(i for i in u.get(f'/tt/api/tc/tin?p={QC}')[1]['ds'] if i['id'] == t['id'])  # noqa: E731
    kt('nút Chọn người: máy chủ chỉ gửi cho Chủ hệ thống', 'phu-trach' in xem(q)['chuyen'] and not xem(a).get('chuyen') and xem(a)['nd'] == t['nd'], xem(a))
    k.c.execute('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=? AND du_an_id=2', (A,))

    # ---------- 5. Nhóm không ngập tin ----------
    chon('da-mot', A)
    x, n = v('qc:da-mot:tang', 4), len(tin(QC))
    luot(x)
    d = viec('qc:da-mot:tang')
    for s in 7, 3, 6:
        luot(v('qc:da-mot:tang', s) | {'luc': x['luc'][:11] + f'0{s}:15:00'})
    t = nd(d['tin'])['nd']
    kt('số đổi: sửa tại chỗ số và giờ đo, không thêm tin', len(tin(QC)) == n + 1 and '6 camp đáng tăng tiền, đo lúc 06:15' in t and t.startswith(f'<@{A}>') and nut(d['tin']) == 1, t)
    for s in 8, 2, 30, 70:
        luot(v('qc:da-mot:tang', s))
    t = tin(QC)[n + 1:]
    kt('tăng gấp đôi: thêm một tin trong chủ đề, không lên dòng chính, và chỉ một tin mỗi ngày', len(t) == 1 and 'tăng từ 4 lên 8' in t[0]['nd'] and t[0]['goc_id'] == d['tin'] and not t[0]['ca_nhom'], t)
    k.c.execute("UPDATE ai_ca SET tt='thoi'")
    chon('da-hai', A)
    ds = [v('qc:da-mot:g1'), v('qc:da-hai:g2', da='da-hai')]
    luot(*ds)
    k.c.execute("UPDATE ai_ca SET han=? WHERE tt='lam'", (CU,))
    n = len(cham())
    k.chay('from trung_tam import nv_ai_diem as DV\nDV.bao_cham(); DV.bao_cham()')
    kt('nhiều việc quá hạn cùng lúc: một chuông', len(cham()) == n + 1 and '2 việc' in cham()[-1]['tieu'] and 'Dự án Một' in cham()[-1]['nd'] and 'Dự án Hai' in cham()[-1]['nd'], cham()[n:])
    k.c.execute("UPDATE ai_ca SET tt='thoi'")

    def ca_ngay(ngay, doi, day):
        n = len(tin(QC))
        k.chay(f'{CA_NGAY}\nDAY = {day!r}\nngay({ngay!r}, {doi})')
        t = tin(QC)[n:]
        return len(t), len([i for i in t if not i['goc_id'] or i['ca_nhom']]), t
    for ten, ngay, day in (('số lên xuống đều', '2027-03-01', [3, 4, 5]), ('số nhảy gấp đôi, có lúc về 0', '2027-03-02', [1, 2, 5, 11, 23, 0, 0])):
        r = ca_ngay(ngay, 1, day)
        kt(f'cả ngày {ten}, mười việc: không quá 40 tin, dòng chính không quá 15', 0 < r[0] <= 40 and 0 < r[1] <= 15, r[:2])
    r = ca_ngay('2027-03-07', 1, [3, 9])
    kt('Chủ nhật không nhắn gì', r[0] == 0, r)
    k.chay("from trung_tam import ns_nen as NS\nNS.db().execute(\"INSERT OR IGNORE INTO ngay_le(ngay,ten) VALUES('2027-03-03','Ngày lễ thử')\")")
    r = ca_ngay('2027-03-03', 1, [3, 9])
    kt('ngày lễ không nhắn gì', r[0] == 0, r)

    # ---------- Che dự án có người trong nhóm không vào được ----------
    doc = lambda u: [i for i in u.get(f'/tt/api/tc/tin?p={QC}')[1]['ds'] if not i.get('xoa')]  # noqa: E731
    lo = lambda ds: [i for i in ds if any(s in i['nd'] + (i.get('chuyen') or '') for s in ('Dự án Hai', 'da-hai', 'camp mật', '37', '41'))]  # noqa: E731
    k.c.execute("UPDATE ai_ca SET tt='thoi'")
    k.c.execute('DELETE FROM tc_tin WHERE phong_id=?', (QC,))
    k.c.execute("DELETE FROM rieng WHERE khoa LIKE 'ai_giua%' OR khoa LIKE 'ai_sang%' OR khoa LIKE 'ai_toi%'")
    q.post('/tt/api/tc/nhom/them', {'id': QC, 'nguoi': [B]})
    chon('da-hai', A)
    M1, M2, M3 = v('qc:da-hai:mat', 37, 'camp mật', da='da-hai'), v('qc:da-hai:mat2', 37, 'camp mật', da='da-hai'), v('qc:da-hai:mat3', 41, 'camp mật', da='da-hai')
    luot(M1, M2)
    luot(M1, M2, M3)
    for _ in 1, 2:
        luot(M1, M2, M3 | {'so': 0})
    a.post(NHAN, {'id': viec('qc:da-hai:mat')['id'], 'nhan': True})
    kt('mọi người vào được dự án: tin nhóm nêu đủ tên, số', len(lo(doc(b))) == 3, doc(b))
    n, n2 = len(tin(QC)), len(chuong(A, 'viec_moi'))
    k.c.execute('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=? AND du_an_id=2', (B,))
    k.chay("TRA.clear()\nCA.do = lambda d: []\nGV.mot_luot('qc')")
    d = viec('qc:da-hai:mat')
    kt('quyền đổi sau khi tin đã gửi, dự án còn đang không trả lời: lượt kế che lại hết, kể cả việc đã hết kẹt, không thêm tin nhóm', not lo(doc(b)) and len(tin(QC)) == n and 'Người a nhận lúc' in nd(d['tin'])['nd'] and nut(d['tin']) == 3, lo(doc(b)))
    kt('người giữ có tin riêng nêu đủ, không thêm chuông', d['tin_rieng'] and '37 camp mật' in nd(d['tin_rieng'])['nd'] and nut(d['tin_rieng']) == 3 and len(chuong(A, 'viec_moi')) == n2, d)
    luot(M1 | {'so': 41, 'ten': '41 camp mật'}, M2)
    k.chay("from trung_tam import nv_ai_diem as DV\nDV.GIUA=N.SANG=('00:00','99:99'); CHAT.TONG_KET='00:00'\nDV.diem_viec()")
    hoi = k.chay("print(json.dumps([NG._tinh_hinh(nen.db(), 'qc', x) for x in ('qc-truong', 'qc-nhan-ban')] + NOI._viec(nen.db(), %d, 'qc-nhan-ban', NOI.LOC.bang(nen.db()))))" % QC)
    kt('số đổi, Việc ngày, Điểm việc, Tổng kết, câu trả lời tình hình: không lộ tên, số, đường mở của dự án', len(tin(QC)) == n + 3 and not lo(doc(b)) and not lo([{'nd': i} for i in hoi]) and '1 việc ở dự án khác' in hoi[0], (lo(doc(b)), hoi))
    kt('tin riêng của người giữ vẫn theo số mới', '41 camp mật' in nd(d['tin_rieng'])['nd'])
    k.c.execute('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=? AND du_an_id=2', (B,))
    luot(M1, M2)
    kt('mọi người vào lại được: lượt kế tin nêu đủ, đường mở như cũ', '37 camp mật' in nd(d['tin'])['nd'] and json.loads(nd(d['tin'])['chuyen'])['duong'] == '/da-hai/#mkt-quang-cao', nd(d['tin']))

    # ---------- Kẹt lại trong ngày ----------
    het = lambda *ds: [luot(*[i | {'so': 0} for i in ds]) for _ in (1, 2)]  # noqa: E731
    k.c.execute("UPDATE ai_ca SET tt='thoi'")
    x = v('qc:da-mot:lai', 2, 'camp nên tắt')
    chon('da-mot', A)
    luot(x)
    a.post(NHAN, {'id': viec(x['khoa'])['id'], 'nhan': True})
    d, n, n2 = viec(x['khoa']), len(tin(QC)), so('SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id=?', A)
    for _ in range(3):
        het(x)
        co = viec(x['khoa'])['tt']
        luot(x)
    e = viec(x['khoa'])
    kt('đã nhận, về 0 rồi kẹt lại ba lần trong ngày: cùng việc, vẫn ghi đã nhận lúc cũ, không tin mới, không chuông', co == 'xong' and (e['id'], e['nhan'], e['lan'], e['tt'], e['tin']) == (d['id'], d['nhan'], d['lan'], 'lam', d['tin']) and len(tin(QC)) == n and so('SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id=?', A) == n2
       and nd(e['tin'])['nd'].endswith(f"Người a nhận lúc {d['nhan'][11:16]}.") and nut(e['tin']) == 3, (co, [(i, d[i], e[i]) for i in d if d[i] != e[i]], len(tin(QC)) - n, n2, [dict(r) for r in k.c.execute('SELECT id,loai,tieu FROM tb_tin WHERE tai_khoan_id=? ORDER BY id DESC LIMIT 3', (A,))], nd(e['tin'])))
    y = v('qc:da-mot:lai2', 2, 'camp nên tắt')
    luot(x, y)
    d = viec(y['khoa'])
    k.c.execute('UPDATE ai_ca SET han=? WHERE id=?', (CU, d['id']))
    n = len(cham())
    for _ in 1, 2:
        luot(x, y)
        het(y)
        luot(x, y)
    e = viec(y['khoa'])
    kt('chưa nhận mà kẹt lại: hạn cũ vẫn chạy, Chủ hệ thống một chuông, vẫn bấm nhận được', len(cham()) == n + 1 and e['id'] == d['id'] and e['han'] == CU and nut(e['tin']) == 1 and nd(e['tin'])['nd'].endswith('\nChưa ai nhận.') and a.post(NHAN, {'id': e['id'], 'nhan': True})[0] == 200, (cham()[n:], e))
    het(y)
    chon('da-mot', B)
    luot(y)
    e = viec(y['khoa'])
    kt('kẹt lại mà Chủ hệ thống đã đổi người: lần giao mới cho người mới', e['nguoi'] == B and e['nhan'] == '' and e['lan'] == 2 and e['han'] > CU, e)
    het(y)
    k.c.execute("UPDATE ai_ca SET xong='2026-01-02T10:00:00' WHERE id=?", (e['id'],))
    luot(y)
    kt('sang ngày khác mới kẹt lại: việc mới, lần giao mới', viec(y['khoa'])['id'] != e['id'] and viec(y['khoa'])['lan'] == 1 and viec(y['khoa'])['nhan'] == '')

    # ---------- Rời nhóm đúng lúc dự án không trả lời ----------
    k.c.execute("UPDATE ai_ca SET tt='thoi'")
    k.c.execute('DELETE FROM tc_tin WHERE phong_id=?', (QC,))  # còn suất tin giao trong nhóm
    z = v('qc:da-mot:roi', 6)
    luot(z)
    kt('trước khi rời: giao trong nhóm, chưa có tin riêng', viec(z['khoa'])['tin'] and not viec(z['khoa'])['tin_rieng'])
    b.post('/tt/api/tc/nhom/roi', {'id': QC})
    for _ in 1, 2:
        k.chay("TRA.clear()\nCA.do = lambda d: []\nGV.mot_luot('qc')")
    d = viec(z['khoa'])
    kt('người giữ rời nhóm khi dự án không trả lời: có tin riêng đủ nội dung, nút, đường mở, chuông trỏ vào đó', d['nguoi'] == B and d['tin_rieng'] and nut(d['tin_rieng']) == 1 and '6 camp đáng tăng tiền' in nd(d['tin_rieng'])['nd'] and 'tăng từng bước' in nd(d['tin_rieng'])['nd'] and json.loads(nd(d['tin_rieng'])['chuyen'])['duong'] == '/da-mot/#mkt-quang-cao'
       and f"tin={d['tin_rieng']}" in chuong(B, 'viec_moi')[-1]['duong'] and b.post(NHAN, {'id': d['id'], 'nhan': True})[0] == 200, d)
    q.post('/tt/api/tc/nhom/them', {'id': QC, 'nguoi': [B]})

    # ---------- Chuông dồn ----------
    k.c.execute("UPDATE ai_ca SET tt='thoi'")
    k.c.execute('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=? AND du_an_id=2', (B,))
    k.c.execute("UPDATE tb_tin SET doc='x'")
    n = len(chuong(A, 'viec_moi'))
    for i in 1, 2, 3:
        luot(*[v(f'qc:da-hai:don{j}', 1, da='da-hai') for j in range(1, i + 1)])
    kt('ba việc giao ở ba lượt, chưa đọc: một dòng chuông đếm đủ ba', len(chuong(A, 'viec_moi')) == n + 1 and chuong(A, 'viec_moi')[-1]['tieu'] == '3 việc chờ bạn nhận', chuong(A, 'viec_moi')[n:])
    k.c.execute('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=? AND du_an_id=2', (B,))
    chon('da-mot', A)

    # ---------- Tin báo cách làm mới ----------
    k.c.execute("DELETE FROM rieng WHERE khoa='ai_cach_moi_qc'")
    n, n2 = len(tin(QC)), len(tin(k.nhom('mkt')))
    k.chay('for _ in 1, 2:\n    for d in PH.TEN: PH.bao_cach_moi(d)')
    kt('nhóm lập từ trước có đúng một tin báo cách làm mới, nhóm mới lập thì không', len(tin(QC)) == n + 1 and 'bấm Tôi nhận' in tin(QC)[-1]['nd'] and len(tin(k.nhom('mkt'))) == n2)

    # ---------- Điểm việc ----------
    k.c.execute("UPDATE ai_ca SET tt='thoi'")
    ds = [v('qc:da-mot:d1', 2, 'camp nên tắt'), v('qc:da-mot:d2', 3, 'camp chờ duyệt')]
    luot(*ds)
    a.post(NHAN, {'id': viec('qc:da-mot:d1')['id'], 'nhan': False, 'ly': 'bận việc khác'})
    r = k.chay(f"from trung_tam import nv_ai_diem as DV\nprint(json.dumps(DV.ke(*DV.tinh_trang(nen.db(), 'qc', {QC}))))")
    kt('điểm việc: tên dự án viết một lần, đã không nhận thì ghi chưa ai nhận', r[1].count('Dự án Một') == 1 and '2 camp nên tắt, chưa ai nhận' in r[1] and '3 camp chờ duyệt, giao Người a' in r[1], r)
    k.c.close()
