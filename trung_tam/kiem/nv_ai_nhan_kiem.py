"""Kiểm việc nhóm đội AI giao cho người thật: chọn người phụ trách, tin giao, Tôi nhận, Không nhận, quá giờ, hết kẹt, dự án kín, dữ liệu cũ.
Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_nhan_kiem.py"""
import json
import os
import sqlite3
import subprocess
import sys
import threading
import time

if os.name != 'nt':
    os.environ['TZ'] = 'Asia/Ho_Chi_Minh'
    time.tzset()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

HOM = time.strftime('%Y-%m-%d')
NHAN, PT = '/tt/api/doi-ai/nhan', '/tt/api/doi-ai/phu-trach'
# Dự án trong bài này chỉ có dòng ở kho tạm, câu trả lời quyền là giả: TRA[mã] = câu trả lời, thiếu mã là dự án không trả lời
DAU = f'''import sys, json, datetime as dt
sys.path[:0] = [{GOC!r}, {os.path.join(GOC, 'huong-dan')!r}]
import doc_ma
from trung_tam import du_an, huong_dan_quyen as HQ, nen, nv_ai, nv_ai_ca as CA, nv_ai_chat as CHAT, nv_ai_giao as GV, nv_ai_nghe as NG, nv_ai_nhan as NH, nv_ai_nhom as N, nv_ai_noi as NOI, nv_ai_phong as PH, nv_ai_phu_trach as PT
BANG = {{'man': doc_ma.quyen_man({GOC!r}), 'bai': {{}}}}
HQ.bang = lambda: BANG
TRA = {{m: {{'loai': 'bl', 'tat': [], 'vai': {{'1': 'x', '5': 'x', '6': 'x', '7': 'khong'}}, 'quyen': {{'x': sorted({{q for v in BANG['man'].values() for q in v.get('bl') or ()}}), 'khong': []}}}} for m in ('da-mot', 'da-hai')}}
def goi(ma, *a, **k):
    assert not nen.db().in_transaction, 'hỏi dự án khi đang giữ khóa ghi'
    if ma not in TRA:
        raise nen.Loi('Dự án đang tắt')
    return TRA[ma]
du_an.goi = goi
du_an.danh_sach = lambda: [{{'ma': m, 'ten': t, 'loai': 'ban_le', 'trang_thai': 'chay', 'bat': 1, 'chat': False, 'mau': '', 'logo': '', 'mo_ta': '', 'loi': '', 'cong': 0, 'thu_tu': 1, 'id': i}} for i, m, t in ((1, 'da-mot', 'Dự án Một'), (2, 'da-hai', 'Dự án Hai'))]
CA.nha = lambda: None
'''


def v(khoa, so=1, ten='camp đáng tăng tiền', da='da-mot', **k):
    return {'khoa': khoa, 'ma': 'qc-nhan-ban', 'so': so, 'dem': True, 'ten': f'{so} {ten}', 'cach': 'Tăng từng bước, xem trần chi trước', 'dich': f'/{da}/#mkt-quang-cao' if da else '/admin#so-yeu-cau', 'gap': 0, 'da': da, 'luc': HOM + 'T07:30:00'} | k


with May(8794) as m:
    kt = m.kt
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q, a, b = m.nguoi('quyetthang'), m.nguoi('a'), m.nguoi('b')
    CHU, A, B, C, LA = 1, 5, 6, 7, 8
    c.executemany('INSERT INTO du_an(id,ma,ten) VALUES(?,?,?)', [(1, 'da-mot', 'Dự án Một'), (2, 'da-hai', 'Dự án Hai')])
    c.executemany('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,?,?)', [(t, d, t) for t in (A, B, C) for d in (1, 2)])
    so = lambda s, *t: c.execute(s, t).fetchone()[0]  # noqa: E731
    mot = lambda s, *t: dict(c.execute(s, t).fetchone() or {})  # noqa: E731
    tin = lambda p: [dict(r) for r in c.execute("SELECT id,tk_id,nd,goc_id,chuyen FROM tc_tin WHERE phong_id=? AND kieu='tin' ORDER BY id", (p,))]  # noqa: E731
    viec = lambda k: mot('SELECT * FROM ai_ca WHERE khoa=? ORDER BY id DESC LIMIT 1', k)  # noqa: E731
    chuong = lambda tk, loai: [dict(r) for r in c.execute('SELECT tieu,nd,duong FROM tb_tin WHERE tai_khoan_id=? AND loai=? ORDER BY id', (tk, loai))]  # noqa: E731

    def chay(lenh):
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', DAU + lenh], env={**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an')}, capture_output=True, text=True, encoding='utf-8', timeout=60)
        if r.returncode:
            kt('chạy không lỗi', False, r.stderr[-380:])
            return None
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None

    def luot(*ds, truoc='', doi='qc'):
        chay(f'{truoc}\nCA.do = lambda d: {list(ds)!r}\nGV.mot_luot({doi!r})')

    def chon(da, tk, doi='qc'):
        return chay(f"try:\n    PT.dat(1, {doi!r}, {da!r}, {tk!r}); print('\"\"')\nexcept nen.Loi as e: print(json.dumps(e.msg))")

    def nhom(d):
        return int(so('SELECT gia_tri FROM rieng WHERE khoa=?', 'ai_nhom_' + d))

    def xoa_dem():
        c.execute("DELETE FROM rieng WHERE khoa LIKE 'ai_chua_nguoi%'")

    chay('for d in PH.TEN: PH.lap(d)')
    QC = nhom('qc')
    kt('đưa Người a vào nhóm', q.post('/tt/api/tc/nhom/them', {'id': QC, 'nguoi': [A]})[0] == 200)

    # ---------- Chọn người phụ trách ----------
    kt('chỉ Chủ hệ thống xem và chọn được', a.get(PT)[0] == 403 and a.post(PT, {'doi': 'cn', 'da': '', 'tk': A})[0] == 403 and q.get(PT)[0] == 200)
    r = q.get(PT)[1]
    cn = next(i for i in r['doi'] if i['ma'] == 'cn')['noi'][0]
    kt('danh sách chọn chỉ có người thật, chưa chọn ai thì để trống', [i['ma'] for i in r['doi']] == ['cn', 'mkt', 'media', 'qc'] and cn['tk'] == 0 and set(cn['chon']) == set(range(1, 9)), r)
    kt('không chọn được nhân sự AI, người không có thật, đội lạ, dự án lạ', [q.post(PT, {'doi': o, 'da': d, 'tk': t})[0] for o, d, t in (('cn', '', so("SELECT id FROM tai_khoan WHERE ai='qc-truong'")), ('cn', '', 99999), ('xx', '', A), ('cn', 'da-mot', A), (['cn'], '', A), ('cn', '', 'x'))] == [400] * 6)
    r = q.post(PT, {'doi': 'cn', 'da': '', 'tk': CHU})
    kt('chọn xong trả bảng mới, có ghi nhật ký', r[0] == 200 and next(i for i in r[1]['doi'] if i['ma'] == 'cn')['noi'][0]['tk'] == CHU and so("SELECT COUNT(*) FROM nhat_ky WHERE chi_tiet LIKE '%người phụ trách%'") == 1, r)
    kt('người không ở dự án thì không chọn được cho dự án đó', chon('da-mot', LA) and so('SELECT COUNT(*) FROM ai_phu_trach') == 1)

    # ---------- Chưa có người phụ trách ----------
    n = len(tin(QC))
    ds = [v('qc:da-mot:1'), v('qc:da-mot:2'), v('qc:da-mot:3'), v('qc:da-hai:1', da='da-hai')]
    for _ in 1, 2:
        luot(*ds)
    t = tin(QC)[n:]
    kt('chưa chọn ai: một tin một ngày, đếm theo dự án, nút Chọn người, không giao việc nào', len(t) == 1 and t[0]['nd'].startswith('4 việc chưa có người phụ trách: Dự án Một 3, Dự án Hai 1') and json.loads(t[0]['chuyen']) == {'duong': '/admin#phong-lap-trinh?the=doi-bc&khoi=phu-trach', 'nut': 'Chọn người'} and not viec('qc:da-mot:1'), t)
    n = len(tin(QC))
    luot(v('qc:da-mot:1', 0))
    kt('không có chỗ kẹt thì không nhắn', len(tin(QC)) == n)

    # ---------- Giao, nhận ----------
    chon('da-mot', A)
    luot(v('qc:da-mot:tang', 4))
    t, d = tin(QC)[-1], viec('qc:da-mot:tang')
    kt('tin giao: nhắc người thật, dự án, số, giờ đo, gợi ý của ai, chưa ai nhận', t['nd'].startswith(f'<@{A}>, Dự án Một: 4 camp đáng tăng tiền, đo lúc 07:30') and 'Gợi ý của ' in t['nd'] and '(AI): tăng từng bước' in t['nd'] and t['nd'].endswith('\nChưa ai nhận.'), t)
    kt('nút Tôi nhận nằm ở tin, đúng người', json.loads(t['chuyen'])['ca'] == {'id': d['id'], 'nguoi': A, 'nut': 1} and json.loads(t['chuyen'])['duong'] == '/da-mot/#mkt-quang-cao' and d['nguoi'] == A and d['nhan'] == '' and d['han'], (t, d))
    n = len(tin(QC))
    luot(v('qc:da-mot:tang', 4))
    kt('số không đổi thì không nhắn lại', len(tin(QC)) == n)
    kt('người khác bấm hộ bị từ chối, kể cả Chủ hệ thống', [u.post(NHAN, {'id': d['id'], 'nhan': True})[0] for u in (b, q)] == [403, 403] and viec('qc:da-mot:tang')['nhan'] == '')
    kt('mã không có thật, thiếu câu trả lời, không có lý do', [a.post(NHAN, k)[0] for k in ({'id': 99999, 'nhan': True}, {'id': d['id']}, {'id': d['id'], 'nhan': 1}, {'id': d['id'], 'nhan': False}, {'id': d['id'], 'nhan': False, 'ly': '  a '}, {'id': 'x', 'nhan': True})] == [404, 400, 400, 400, 400, 400])
    kq = []
    lu = [threading.Thread(target=lambda u=u: kq.append((u is a, *u.post(NHAN, {'id': d['id'], 'nhan': True})))) for u in (a, b, a, b)]
    [i.start() for i in lu]
    [i.join() for i in lu]
    d = viec('qc:da-mot:tang')
    kt('bấm cùng lúc: chỉ người được giao ghi được, bấm đôi cùng một giờ', all(r[1] == (200 if r[0] else 403) for r in kq) and {r[2]['nhan'] for r in kq if r[0]} == {d['nhan']} and d['nhan'], kq)
    t = mot('SELECT nd,chuyen FROM tc_tin WHERE id=?', d['tin'])
    kt('tin đổi thành ai nhận lúc mấy giờ, hết nút', f"Người a nhận lúc {d['nhan'][11:16]}." in t['nd'] and 'Chưa ai nhận' not in t['nd'] and json.loads(t['chuyen'])['ca']['nut'] == 0, t)
    c.execute("UPDATE ai_ca SET nhan=?||'T08:05:00' WHERE id=?", (HOM, d['id']))
    r = a.post(NHAN, {'id': d['id'], 'nhan': True})
    kt('bấm lại giữ nguyên giờ cũ; đã nhận rồi thì không đổi thành Không nhận', r[1]['nhan'] == HOM + 'T08:05:00' and a.post(NHAN, {'id': d['id'], 'nhan': False, 'ly': 'bận việc khác'})[0] == 409, r)

    # ---------- Điểm việc, hỏi tình hình ----------
    luot(v('qc:da-mot:tang', 4), v('qc:da-mot:hai', 2))
    r = chay(f"print(json.dumps([NG._tinh_hinh(nen.db(), 'qc', x) for x in ('qc-truong', 'qc-nhan-ban')] + [GV.ke(*GV.tinh_trang(nen.db(), 'qc', {QC}))]))")
    kt('tình hình chia đã nhận và chưa ai nhận, agent chỉ nói đã báo', '1 việc đã có người nhận, 1 việc chưa ai nhận' in r[0] and 'đã báo cho người phụ trách' in r[1] and 'đang giữ' not in r[1] and any('Người a' in i for i in r[2]), r)

    # ---------- Hết kẹt ----------
    n = len(tin(QC))
    luot(v('qc:da-mot:tang', 0), v('qc:da-mot:hai', 2))
    kt('số rớt về 0 một lượt: chờ đo lại, chưa nói gì', len(tin(QC)) == n and viec('qc:da-mot:tang')['tt'] == 'soat')
    luot(v('qc:da-mot:tang', 0), v('qc:da-mot:hai', 2))
    t = tin(QC)[-1]
    kt('hết kẹt: số từ mấy về 0, giờ đo, ai đã nhận lúc nào, không nói là họ làm', len(tin(QC)) == n + 1 and 'Đã hết kẹt, số từ 4 về 0, đo lúc' in t['nd'] and 'Người a đã nhận việc này lúc 08:05' in t['nd'] and not any(i in t['nd'] for i in ('làm xong', 'hoàn thành')) and t['goc_id'] == d['tin'] and viec('qc:da-mot:tang')['tt'] == 'xong', t)
    kt('việc đã khép thì không nhận được nữa', a.post(NHAN, {'id': d['id'], 'nhan': True})[0] == 409)
    r = chay('print(json.dumps(nv_ai.ho_so()))')
    ho = json.dumps(r, ensure_ascii=False)
    kt('hồ sơ nhân sự AI: chỉ có số đã báo, không cộng việc xong', r and '"bao": 2' in ho, ho[:600])

    # ---------- Không nhận ----------
    d, k = viec('qc:da-mot:hai'), len(chuong(CHU, 'viec_cham'))
    r = [a.post(NHAN, {'id': d['id'], 'nhan': False, 'ly': 'Tuần này tôi nghỉ phép'})[0] for _ in (1, 2)]
    t, ch = mot('SELECT nd,chuyen FROM tc_tin WHERE id=?', d['tin']), chuong(CHU, 'viec_cham')[k:]
    kt('không nhận: báo Chủ hệ thống ngay đúng một lần kèm lý do, nhóm không thấy lý do, còn nút Tôi nhận', r == [200, 200] and len(ch) == 1 and 'nghỉ phép' in ch[0]['nd'] and 'nghỉ phép' not in t['nd'] and 'không nhận việc này. Chưa ai nhận' in t['nd'] and json.loads(t['chuyen'])['ca']['nut'] == 2, (r, ch, t))
    c.execute("UPDATE ai_ca SET han='2020-01-01T00:00:00' WHERE id=?", (d['id'],))
    luot(v('qc:da-mot:hai', 2))
    kt('đã báo vì không nhận thì không báo quá giờ nữa', len(chuong(CHU, 'viec_cham')) == k + 1)
    chon('da-mot', B)
    luot(v('qc:da-mot:hai', 2))
    d2 = viec('qc:da-mot:hai')
    kt('Chủ hệ thống đổi người: giao lại cho người mới, cùng một dòng việc, xóa lý do cũ', d2['id'] == d['id'] and d2['nguoi'] == B and d2['ly'] == '' and d2['tin'] != d['tin'] and a.post(NHAN, {'id': d['id'], 'nhan': True})[0] == 403, d2)

    # ---------- Người ngoài nhóm ----------
    t, r = mot('SELECT * FROM tc_tin WHERE id=?', d2['tin']), mot('SELECT * FROM tc_tin WHERE id=?', d2['tin_rieng'])
    kt('người ngoài nhóm: nhóm chỉ ghi tên, có tin riêng kèm nút và chuông, không bị thêm vào nhóm', t['nd'].startswith('Người b, ') and '<@' not in t['nd'] and r['phong_id'] != QC and json.loads(r['chuyen'])['ca']['nguoi'] == B and any(f"tin={d2['tin_rieng']}" in i['duong'] for i in chuong(B, 'viec_moi')) and not so("SELECT COUNT(*) FROM tc_tv WHERE phong_id=? AND tk_id=? AND ra=''", QC, B), (t, r, chuong(B, 'viec_moi')))
    r = b.post(NHAN, {'id': d['id'], 'nhan': True})
    kt('nhận ở tin riêng thì cả hai tin cùng đổi, chỉ trả tin người đó xem được', r[0] == 200 and [i['id'] for i in r[1]['tin']] == [d2['tin_rieng']] and so("SELECT COUNT(*) FROM tc_tin WHERE id IN(?,?) AND nd LIKE '%Người b nhận lúc%'", d2['tin'], d2['tin_rieng']) == 2, r)

    # ---------- Quá giờ ----------
    chon('da-hai', A)
    luot(v('qc:da-mot:hai', 2), v('qc:da-hai:tre', 3, da='da-hai'))
    d, k = viec('qc:da-hai:tre'), len(chuong(CHU, 'viec_cham'))
    luot(v('qc:da-hai:tre', 3, da='da-hai'))
    kt('chưa tới hạn thì không báo', len(chuong(CHU, 'viec_cham')) == k and d['nguoi'] == A)
    c.execute("UPDATE ai_ca SET han='2020-01-01T00:00:00' WHERE id=?", (d['id'],))
    for _ in 1, 2:
        luot(v('qc:da-hai:tre', 3, da='da-hai'))
    c.execute("UPDATE ai_ca SET bao='' WHERE id=?", (d['id'],))  # như thể máy tắt ngay sau khi gửi chuông
    luot(v('qc:da-hai:tre', 3, da='da-hai'))
    ch = chuong(CHU, 'viec_cham')[k:]
    kt('quá 2 giờ làm việc chưa nhận: báo Chủ hệ thống đúng một lần', len(ch) == 1 and 'Quá 2 giờ' in ch[0]['tieu'] and 'Dự án Hai' in ch[0]['tieu'], ch)
    kt('hạn tính theo giờ làm, đặt một chỗ', chay("""from trung_tam import viec_phan_hoi as VP
goi = []
VP.tinh_han = lambda ids, luc, phut: (goi.append(phut), {5: 'x'})[1]
print(json.dumps([GV._han([5, 6])[5], goi == [GV.HAN_NHAN], GV.HAN_NHAN]))""") == ['x', True, 120])

    # ---------- Kiểm lại quyền lúc giao ----------
    xoa_dem()
    luot(v('qc:da-hai:tre', 3, da='da-hai'), v('qc:da-hai:im', 1, da='da-hai'), truoc="TRA.pop('da-hai')")
    kt('dự án không trả lời: chưa giao, không đếm là thiếu người, việc đang giữ vẫn nguyên', not viec('qc:da-hai:im') and viec('qc:da-hai:tre')['nguoi'] == A and not so("SELECT COUNT(*) FROM rieng WHERE khoa='ai_chua_nguoi_qc'"))
    luot(v('qc:da-hai:im', 1, da='da-hai'), truoc="BANG['man'] = {}")
    kt('thiếu bảng quyền màn: cũng chưa giao', not viec('qc:da-hai:im'))
    luot(v('qc:da-hai:im', 1, da='da-hai'))
    kt('lượt sau trả lời được thì giao', viec('qc:da-hai:im')['nguoi'] == A)
    chon('da-hai', C)
    luot(v('qc:da-hai:tre', 3, da='da-hai'), v('qc:da-hai:im', 1, da='da-hai'))
    t = tin(QC)[-1]
    kt('người mới chọn không mở được màn: chưa giao cho ai, tin đếm nói rõ, màn chọn có số', viec('qc:da-hai:tre')['nguoi'] is None and '2 việc chưa có người phụ trách: Dự án Hai 2. Trong đó 2 việc đã chọn người nhưng' in t['nd'] and so("SELECT vuong FROM ai_phu_trach WHERE da='da-hai'") == 2, t)
    chon('da-hai', B)
    luot(v('qc:da-hai:tre', 3, da='da-hai'))
    d = viec('qc:da-hai:tre')
    c.execute('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', (B,))
    r = chay("print(json.dumps(PT.bang_chon()))")
    n2 = next(n for o in r['doi'] if o['ma'] == 'qc' for n in o['noi'] if n['da'] == 'da-hai')
    luot(v('qc:da-hai:tre', 3, da='da-hai'))
    kt('người bị khóa tài khoản: việc về chưa có người, màn chọn báo lỗi', d['nguoi'] == B and viec('qc:da-hai:tre')['nguoi'] is None and n2['loi'] == 'Tài khoản đã khóa' and B not in n2['chon'] and 'không còn phụ trách' in mot('SELECT nd FROM tc_tin WHERE id=?', d['tin'])['nd'], (d, n2))
    c.execute('UPDATE tai_khoan SET hoat_dong=1 WHERE id=?', (B,))
    chon('da-hai', A)
    luot(v('qc:da-hai:tre', 3, da='da-hai'))
    d = viec('qc:da-hai:tre')
    c.execute('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=? AND du_an_id=2', (A,))
    r = a.post(NHAN, {'id': d['id'], 'nhan': True})
    kt('vừa bị rút khỏi dự án thì không bấm nhận được', d['nguoi'] == A and r[0] == 403 and viec('qc:da-hai:tre')['nhan'] == '', r)

    # ---------- Dự án kín ----------
    chon('da-hai', B)  # A còn trong nhóm mà không vào Dự án Hai nữa
    k = len(chuong(B, 'viec_moi'))
    luot(v('qc:da-hai:tre', 37, 'camp mật', da='da-hai'))
    d = viec('qc:da-hai:tre')
    t, r = (mot('SELECT nd FROM tc_tin WHERE id=?', d[i])['nd'] for i in ('tin', 'tin_rieng'))
    hoi = chay("print(json.dumps([NG._tinh_hinh(nen.db(), 'qc', x) for x in ('qc-truong', 'qc-nhan-ban')] + NOI._viec(nen.db(), %d, 'qc-nhan-ban', NOI.LOC.bang(nen.db()))))" % QC)
    kt('trong nhóm có người không vào dự án: tin nhóm và câu trả lời không lộ số, tin riêng thì đủ', not any('37' in i or 'mật' in i for i in (t, *hoi)) and '37 camp mật' in r and '37' in chuong(B, 'viec_moi')[-1]['tieu'] and len(chuong(B, 'viec_moi')) == k + 1, (t, r, hoi))
    n = len(tin(QC))
    luot(v('qc:da-hai:tre', 41, 'camp mật', da='da-hai'))
    for _ in 1, 2:
        luot(v('qc:da-hai:tre', 0, 'camp mật', da='da-hai'))
    t = tin(QC)[n:]
    kt('số đổi không báo vào nhóm; hết kẹt không nêu số', len(t) == 1 and t[0]['nd'].startswith('Đã hết kẹt, đo lúc') and '41' not in t[0]['nd'] and 'Chưa có ai bấm nhận' in t[0]['nd'], t)

    # ---------- Giới hạn mỗi lượt ----------
    c.execute('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=?', (A,))
    c.execute("UPDATE ai_ca SET tt='thoi' WHERE doi='qc'")
    chon('da-mot', A)
    nhieu = [v(f'qc:da-mot:n{i}') for i in range(14)]
    luot(*nhieu)
    mo = lambda: so("SELECT COUNT(*) FROM ai_ca WHERE doi='qc' AND tt='lam' AND nguoi IS NOT NULL")  # noqa: E731
    kt('mỗi lượt giao tối đa hai việc', mo() == 2)
    for _ in range(6):
        luot(*nhieu)
    kt('đủ mười việc thì thôi giao', mo() == 10)
    luot(*nhieu, v('qc:da-mot:gap', gap=1))
    kt('riêng việc gấp vẫn giao', mo() == 11 and viec('qc:da-mot:gap')['nguoi'] == A)

    # ---------- Dữ liệu cũ ----------
    MK = nhom('mkt')
    cot = [r[1] for r in c.execute('PRAGMA table_info(ai_ca)') if r[1] in ('da', 'do_luc', 'han', 'nhan', 'ly', 'bao', 'nguoi', 'tin_rieng')]
    for i in cot:
        c.execute(f'ALTER TABLE ai_ca DROP COLUMN {i}')
    c.executemany("INSERT INTO ai_ca(doi,phong,khoa,ma,ten,so,nhe,tu,luc,tin) VALUES('mkt',?,?,'mkt-bien-tap','việc cũ',5,?,?,?,NULL)", [(MK, k, n, '2026-12-31T08:00:00', '2026-12-31T08:00:00') for k, n in (('da:da-mot:cu', 0), ('da:da-mot:cu2', 0), ('da:da-mot:cu3', 0), ('kh:tre', 0), ('da:da-mot:im', 1))])
    k, n = so('SELECT COUNT(*) FROM ai_ca'), len(tin(MK))
    chay('PH.khoi_tao(); PH.khoi_tao()')
    kt('thêm cột không mất dòng nào, việc cũ chưa có người, dự án suy từ khóa, khách chưa rõ dự án', so('SELECT COUNT(*) FROM ai_ca') == k and len(cot) == 8 and viec('da:da-mot:cu')['da'] == 'da-mot' and viec('da:da-mot:cu')['nguoi'] is None and viec('kh:tre')['da'] == '?', viec('kh:tre'))
    ds = [v(f'da:da-mot:{i}', 5) | {'ma': 'mkt-bien-tap'} for i in ('cu', 'cu2', 'cu3')]
    for _ in 1, 2:
        luot(*ds, doi='mkt')
    t = tin(MK)[n:]
    kt('việc cũ chưa có người: chỉ một tin đếm; gợi ý chung chung đóng mà không nhắn', len(t) == 1 and t[0]['nd'].startswith('3 việc chưa có người phụ trách: Dự án Một 3') and viec('da:da-mot:im')['tt'] == 'thoi' and so("SELECT COUNT(*) FROM ai_ca WHERE doi='mkt' AND khoa LIKE '%cu%'") == 3, t)
    c.execute("INSERT INTO ai_phu_trach(doi,da,tk,boi,luc) VALUES('mkt','da-mot',?,1,'x')", (A,))
    luot(*ds, doi='mkt')
    kt('chọn người rồi thì giao dần, hai việc một lượt, dùng lại dòng cũ', len(tin(MK)) == n + 3 and so("SELECT COUNT(*) FROM ai_ca WHERE doi='mkt' AND khoa LIKE '%cu%' AND nguoi=?", A) == 2 and so("SELECT COUNT(*) FROM ai_ca WHERE doi='mkt' AND khoa LIKE '%cu%'") == 3)

    # ---------- Đội Công nghệ: tin sáng, tin tối có sẵn cũng chia theo người nhận ----------
    CN = chay('N.lap_nhom(); print(CHAT._nhom(nen.db()) or 0)')
    luot(v('cn:thu', 3, 'lỗi thật đang mở', da='', ma='kiem-thu'), doi='cn')
    n = len(tin(CN))
    chay("N.SANG = ('00:00', '99:99'); CHAT.TONG_KET = '00:00'\nfor _ in 1, 2:\n    N.dau_ngay(); CHAT.tong_ket()")
    t = tin(CN)[n:]
    kt('đội Công nghệ: tin sáng, tin tối mỗi thứ một lần, có việc chưa ai nhận', len(t) == 2 and all('Chưa ai nhận 1 việc:' in i['nd'] and '3 lỗi thật đang mở, giao Người chu' in i['nd'] for i in t), t)

    # ---------- Đường mở có thật, chuông đúng người ----------
    q.post(PT, {'doi': 'mkt', 'da': '', 'tk': CHU})
    luot(v('kh:moi', 2, da='', dich='/admin#khach-web'), doi='mkt')
    kt('màn của Trung tâm: đường mở không gắn khu quản trị, nhân viên thường cũng mở được', json.loads(mot('SELECT chuyen FROM tc_tin WHERE id=?', viec('kh:moi').get('tin'))['chuyen'])['duong'] == 'khach-web', viec('kh:moi'))
    r = chay('''import ast, re
m = BANG['man']
with open(CA.__file__, encoding='utf-8') as f: s = f.read()
with open(CA.CN.__file__, encoding='utf-8') as f: s += f.read()
print(json.dumps(sorted({i for i in re.findall(r"(?:#|o \\\\+ '|O \\\\+ ')([a-z][a-z-]+)", s) if i not in m})))''')
    kt('màn nào của đường mở cũng có trong bảng quyền, không thì không ai được giao', r == [], r)
    kt('chuông không tạo cho tài khoản AI', so("SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id IN(SELECT id FROM tai_khoan WHERE ai<>'')") == 0)
    c.close()
