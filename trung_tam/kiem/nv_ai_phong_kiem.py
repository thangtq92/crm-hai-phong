"""Kiểm nhóm chat của ba đội AI mới và việc giao liên tục: lập một lần, giao theo số thật, soát lại mới khép, dự án không trả lời thì giữ nguyên, nghe người nhắc tên.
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
from trung_tam import nv_ai as NV, nv_ai_ca as CA, nv_ai_nghe as NG, nv_ai_phong as PH  # noqa: E402

T = '/tt/api/tc/'
kho = lambda **k: {'loi': None, 'cu': False, 'viec': None, 'nay': None, 'ten': 'X', 'ma': 'x', 'du': 7, 'dich': '/x', 'dich_viec': '/x', 'dich_duyet': '/x'} | k  # noqa: E731
ca = lambda khoa, ma, so=1, ten='', **k: {'khoa': khoa, 'ma': ma, 'so': so, 'ten': ten or f'{so} việc {khoa}', 'cach': 'Mở ra xem', 'dich': '/admin#phong-marketing', 'gap': 0, 'nhe': 0} | k  # noqa: E731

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
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f'import sys; sys.path.insert(0,{GOC!r})\nfrom trung_tam import nv_ai_phong as PH, nv_ai_ca as CA, nv_ai_nghe as NG, nv_ai_nhom as N, nen\n{ma}'],
                           env={**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an')}, capture_output=True, text=True, encoding='utf-8', timeout=60)
        if r.returncode:
            kt('chạy không lỗi', False, r.stderr[-900:])
        return r.stdout

    def luot(ds, biet=('v:',), doi='mkt'):
        chay(f'CA.do = lambda d: ({ds!r}, {tuple(biet)!r})\nPH.mot_luot({doi!r})')

    # ---------- Lập nhóm ----------
    chay("import hashlib; N.MOI_CUNG=hashlib.sha256(nen.db().execute('SELECT ten FROM tai_khoan WHERE id=2').fetchone()[0].lower().encode()).hexdigest()[:16]\nfor i in (1,2):\n    for d in PH.TEN: PH.lap(d)")
    P = {d: int(nhom(d)) for d in PH.TEN}
    ten = {d: so('SELECT ten FROM tc_phong WHERE id=?', p) for d, p in P.items()}
    kt('lập đúng ba nhóm, mỗi nhóm một lần', ten == PH.TEN and so("SELECT COUNT(*) FROM tc_phong WHERE ten LIKE 'HPG - Phòng %'") == 3, ten)
    kt('mỗi nhóm chỉ có chủ dự án, người mời cùng và đúng agent của đội', all(tv(P[d]) - {2} == {1} | {AI[v['ma']] for v in CA.DOI[d].VAI} for d in P))
    kt('Trưởng chào, mọi agent tự giới thiệu trong chủ đề, một lần', all(len(tin(P[d])) == len(CA.DOI[d].VAI) and tin(P[d])[0]['tk_id'] == AI[CA.TRUONG[d]] and all(t['goc_id'] == tin(P[d])[0]['id'] for t in tin(P[d])[1:]) for d in P))
    kt('không ai tự soát việc mình', all(CA.nguoi_soat(v['doi'], k) != k for k, v in CA.VAI.items()) and all(CA.nguoi_soat('cn', k) != k for k in NV.TEN))
    MK = P['mkt']

    # ---------- Giao, báo, soát, khép ----------
    n = len(tin(MK))
    luot([ca('v:a', 'mkt-bien-tap', 5), ca('v:b', 'mkt-website', 2), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    t = tin(MK)[n:]
    kt('mỗi lượt giao tối đa hai việc, việc gấp trước, Trưởng nhắc đúng tên, có nút mở', len(t) == 2 and 'v:c' in t[0]['nd'] and all(i['tk_id'] == AI['mkt-truong'] and '<@' in i['nd'] and json.loads(i['chuyen'])['duong'] for i in t), t)
    luot([ca('v:a', 'mkt-bien-tap', 5), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    kt('số không đổi thì không nhắn lại', len(tin(MK)) == n + 2)
    luot([ca('v:a', 'mkt-bien-tap', 2), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    t, goc = tin(MK)[-1], tin(MK)[n + 1]['id']
    kt('số giảm: đúng agent báo trong chủ đề của việc', t['tk_id'] == AI['mkt-bien-tap'] and 'từ 5 còn 2' in t['nd'] and t['goc_id'] == goc, t)
    k = len(tin(MK))
    luot([], ())
    kt('dự án không trả lời: giữ nguyên, không báo xong', len(tin(MK)) == k and so("SELECT COUNT(*) FROM ai_ca WHERE tt='lam'") == 2)
    luot([ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    t = tin(MK)[-1]
    kt('hết kẹt: agent nộp, nhờ người soát đo lại, chưa khép', t['tk_id'] == AI['mkt-bien-tap'] and f"<@{AI['mkt-kiem-duyet']}>" in t['nd'] and so("SELECT tt FROM ai_ca WHERE khoa='v:a'") == 'soat', t)
    luot([ca('v:a', 'mkt-bien-tap', 4), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    t = tin(MK)[-1]
    kt('đo lại vẫn còn: người soát trả lại đúng người', t['tk_id'] == AI['mkt-kiem-duyet'] and f"<@{AI['mkt-bien-tap']}>" in t['nd'] and so("SELECT tt FROM ai_ca WHERE khoa='v:a'") == 'lam', t)
    for _ in 1, 2:
        luot([ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    kt('đo lại hai lần đều hết: người soát khép', tin(MK)[-1]['tk_id'] == AI['mkt-kiem-duyet'] and so("SELECT tt FROM ai_ca WHERE khoa='v:a'") == 'xong')
    luot([ca('v:a', 'mkt-bien-tap', 1), ca('v:c', 'mkt-cham-khach', 3, gap=1)])
    kt('kẹt lại thì mở việc mới', so("SELECT COUNT(*) FROM ai_ca WHERE khoa='v:a'") == 2 and so("SELECT COUNT(*) FROM ai_ca WHERE khoa='v:a' AND tt='lam'") == 1)
    nhe = [ca(f'n:{i}', 'mkt-website', 1, nhe=1) for i in range(6)]
    for _ in range(5):
        luot(nhe + [ca('v:c', 'mkt-cham-khach', 3, gap=1), ca('v:a', 'mkt-bien-tap', 1)], ('n:', 'v:'))
    kt('gợi ý hằng ngày: mỗi lượt một, không quá số cho phép', so("SELECT COUNT(*) FROM ai_ca WHERE khoa LIKE 'n:%' AND tt='lam'") == PH.MO_NHE)
    c.execute("UPDATE ai_ca SET tu='2026-01-01T08:00:00' WHERE khoa='n:0'")
    luot(nhe[:3], ('n:',))
    kt('gợi ý qua ngày thì tự hết hạn, không ghi là xong', so("SELECT tt FROM ai_ca WHERE khoa='n:0' ORDER BY id LIMIT 1") == 'thoi')
    k = len(tin(MK))
    chay("PH.GIUA=('00:00','99:99'); N.SANG=('00:00','99:99'); N.dau_ngay=None\nimport trung_tam.nv_ai_chat as C; C.TONG_KET='00:00'\nPH.diem_viec(); PH.diem_viec()")
    t = tin(MK)[k:]
    kt('điểm việc sáng, giữa ngày, tổng kết: mỗi thứ một tin một ngày do Trưởng gửi', len(t) == 3 and all(i['tk_id'] == AI['mkt-truong'] for i in t), t)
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
    kt('hỏi tình hình: đúng agent đáp theo sổ, trong chủ đề của tin, không tạo yêu cầu', len(r) == 1 and r[0]['tk_id'] == AI['mkt-bien-tap'] and 'đang giữ 1 việc' in r[0]['nd'] and r[0]['goc_id'] == i and dem() == y, r)
    i, r = noi(q, 'Hi <@all>')
    kt('chào cả nhóm: Trưởng đáp một tin, kể tình hình', len(r) == 1 and r[0]['tk_id'] == AI['mkt-truong'] and 'Cả đội đang giữ' in r[0]['nd'], r)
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
    i, r = noi(a, '<@all> chiều nay cả phòng họp lúc ba giờ nhé mọi người')
    kt('nhân viên nhắn cả nhóm chuyện của người: đội không chen vào', r == [], r)
    PN = q.post(T + 'nhom', {'ten': 'Nhóm thường', 'nguoi': [ia]})[1]['phong']['id']
    y = dem()
    i, r = noi(q, f"<@{AI['mkt-website']}> viết giúp mười bài về phần mềm kho", PN)
    kt('nhóm không phải của đội thì không nghe', r == [] and dem() == y)
    kt('câu hỏi tình hình và câu giao việc không lẫn nhau', [NG._hoi(i) for i in ('làm tới đâu rồi', 'việc xong chưa', 'Đang làm gì đấy', 'tình hình thế nào', 'Ổn không?')] == [True] * 5
       and [NG._hoi(i) for i in ('Làm báo cáo tình hình bán hàng tháng này', 'Thêm cột tiến độ vào bảng dự án', 'Sửa giúp phần in phiếu cho xưởng may')] == [False] * 3)

    # ---------- Số thật ----------
    ra = json.loads(chay("import json; print(json.dumps({d: [x if isinstance(x, list) else list(x) for x in CA.do(d)] for d in CA.TRUONG}))"))
    kt('đo số thật cả bốn đội không lỗi; việc nào cũng có người nhận, cách làm, đường mở', all(set(v) == set(ca('a', 'b')) and v['ma'] in AI and v['cach'] and v['dich'].startswith('/') and v['so'] > 0 and v['khoa'].startswith(tuple(b)) for ds, b in ra.values() for v in ds), ra)
    kt('đội Công nghệ thấy yêu cầu đang chờ duyệt', any(v['khoa'] == 'yc:moi' for v in ra['cn'][0]), ra['cn'])
    cu, loi = kho(ma='c', cu=True, viec={'cho_duyet': 1, 'nhom': {'cat': 4, 'tang': 1}}, nay={'chi': 1}), kho(ma='l', loi='hỏng')
    kt('số quảng cáo cũ: không giao tắt hay tăng, không coi việc cũ là xong; dự án hỏng thì bỏ qua', {v['khoa'] for v in CA._qc([cu, loi]) if v['so'] > 0} == {'qc:c:duyet', 'qc:c:cu'} and CA._biet_qc([cu, loi]) == ['qc:c:duyet', 'qc:c:cu'])

    # ---------- Tắt ----------
    q.post(T + 'nhom/bot', {'id': MK, 'nguoi': AI['mkt-truong']})
    k = len(tin(MK))
    luot([ca('v:z', 'mkt-bien-tap', 9, gap=1)])
    chay("PH.lap('mkt')")
    i, r = noi(q, f"<@{AI['mkt-website']}> tới đâu rồi?")
    kt('mời Trưởng ra là đội im, không tự lập nhóm khác', len(tin(MK)) == k + 1 and r == [] and int(nhom('mkt')) == MK)
    kt('chuông không tạo cho tài khoản AI', so("SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id IN(SELECT id FROM tai_khoan WHERE ai<>'')") == 0)
    c.close()
