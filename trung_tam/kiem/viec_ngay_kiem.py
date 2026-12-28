"""Kiểm việc chính trong ngày: chọn việc, tự kể việc đã xong, chỗ vướng thành phiếu, hạn trả lời một ngày làm việc, nhắc, quyền xem, tách khỏi công và lương. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/viec_ngay_kiem.py"""
import datetime as dt
import os
import re
import sqlite3
import sys
import time

os.environ['HP_TB_NHIP'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

T, V = '/tt/api/', '/tt/api/viec'
N = V + '/ngay'
# Hôm nay thật (giờ báo xong ghi theo đồng hồ máy), giờ giả 10 giờ sáng
NAY = dt.date.today()
han = (NAY + dt.timedelta(days=20)).isoformat()


def doc(ten):
    with open(os.path.join(GOC, 'trung_tam', ten), encoding='utf-8') as f:
        return f.read()


with May(0) as m:
    kt = m.kt
    m.gio(f'{NAY}T10:00:00')
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, gd=gd, tn=tn, a=a, b=b, c=c, la=la).items()}
    # Ngày nào cũng làm, để bài không phụ thuộc hôm chạy là thứ mấy
    d = m.db()
    d.execute("UPDATE ca SET lich=(SELECT json_set(lich,'$.\"7\"',json_extract(lich,'$.\"1\"')) FROM ca LIMIT 1)")
    d.commit()
    d.close()

    def kho(cau, *ts):
        k = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
        try:
            r = k.execute(cau, ts).fetchall()
            k.commit()
            return r
        finally:
            k.close()

    def tin(u, dau):
        return [i for i in u.get(T + 'tb?loc=chua&moi=100')[1]['ds'] if i['tieu'].startswith(dau)]

    def cho(dk, giay=12):
        for _ in range(giay * 4):
            if dk():
                return True
            time.sleep(0.25)
        return False

    def giao(u, ai, ten):
        s, r = u.post(V, {'ten': ten, 'xong_khi': 'Có file', 'han': han, 'ai': I[ai], 'uu': False, 'duyet': True})
        assert s == 200, r
        return r['id']

    va = [giao(tn, 'a', f'Việc mẫu {i}') for i in range(4)]
    vb = giao(tn, 'b', 'Việc của người khác')

    # ---------- Đầu ca ----------
    s, D = a.get(N)
    kt('chưa ghi gì: thấy việc của mình để chọn, người gỡ đứng đầu là quản lý trực tiếp', s == 200 and {v['id'] for v in D['mo']} == set(va) and D['chon'] == [] and D['go'][0]['id'] == I['tn'] and D['vao'] == '', D)
    kt('không chọn việc của người khác, việc lạ', a.post(N + '/vao', {'viec': [va[0], vb]})[0] == 409 and a.post(N + '/vao', {'viec': [999999]})[0] == 409)
    kt('chọn sai kiểu, không chọn, quá ba việc đều bị từ chối', [a.post(N + '/vao', {'viec': k})[0] for k in (None, [], va, 'x', ['x'], [{}], [-1])] == [400] * 7)
    kt('lần hỏng không để lại dòng nào', a.get(N)[1]['vao'] == '')
    kt('chọn việc chính', a.post(N + '/vao', {'viec': va[:3]})[0] == 200 and {v['id'] for v in a.get(N)[1]['chon']} == set(va[:3]))
    kt('chọn lại thì thay lựa chọn cũ', a.post(N + '/vao', {'viec': va[:2]})[0] == 200 and {v['id'] for v in a.get(N)[1]['chon']} == set(va[:2]))

    # ---------- Cuối ca ----------
    a.post(V + '/buoc', {'id': va[0], 'viec': 'nhan'})
    kt('báo xong một việc', a.post(V + '/buoc', {'id': va[0], 'viec': 'xong', 'ly_do': 'Đã gửi file'})[0] == 200)
    D = a.get(N)[1]
    kt('CRM tự kể việc đã xong, không phải khai', [v['id'] for v in D['xong']] == [va[0]] and D['ra'] == '', D['xong'])
    kt('việc chính đã xong vẫn giữ được khi chọn lại', a.post(N + '/vao', {'viec': [va[0], va[3]]})[0] == 200)
    kt('khép ngày không vướng thì không sinh phiếu', a.post(N + '/ra')[1] == {'phieu': None} and a.get(N)[1]['ra'] != '')

    # ---------- Chỗ vướng ----------
    kt('báo vướng sai: thiếu chữ, người gỡ ngoài quyền, việc của người khác', [a.post(N + '/ra', {'vuong': k})[0] for k in ('x', {'nd': 'abc', 'go': I['tn']}, {'nd': 'Chưa có mẫu in', 'go': I['c']}, {'nd': 'Chưa có mẫu in', 'go': I['a']}, {'nd': 'Chưa có mẫu in', 'go': I['tn'], 'viec_id': vb})] == [400, 400, 403, 403, 404])
    s, r = a.post(N + '/ra', {'vuong': {'nd': 'Chưa có mẫu in để gửi xưởng', 'go': I['tn'], 'viec_id': va[1]}})
    p = r.get('phieu')
    w = a.get(N)[1]['vuong']
    kt('chỗ vướng thành một phiếu cho người gỡ', s == 200 and len(w) == 1 and w[0]['phieu'] == p and w[0]['go']['id'] == I['tn'] and w[0]['viec'] == 'Việc mẫu 1' and w[0]['tra'] is None, r)
    v = tn.get(f'{V}/mot?id={p}')[1]
    kt('phiếu nằm trong việc của người gỡ, có đủ nội dung', p in [i['id'] for i in tn.get(V + '/toi')[1]['mo']] and v['viec']['ten'].startswith('Gỡ vướng') and 'Việc mẫu 1' in v['mo_ta'], v)
    kt('người gỡ có chuông', len(tin(tn, 'Người a đang vướng')) == 1)
    kt('hạn trả lời là đúng một ngày làm việc', w[0]['han'] == f'{NAY + dt.timedelta(days=1)}T10:00:00', w[0]['han'])
    kt('báo trùng thì từ chối, không sinh phiếu thứ hai', a.post(N + '/ra', {'vuong': {'nd': 'Chưa có mẫu in để gửi xưởng', 'go': I['tn'], 'viec_id': va[1]}})[0] == 409 and len(a.get(N)[1]['vuong']) == 1)
    kt('không ghi vào lần chậm phản hồi', kho("SELECT COUNT(*) FROM viec_phan_hoi WHERE loai='phieu' AND ma=?", p)[0][0] == 0)
    kt('chờ trả lời hiện ở người gỡ, không hiện ở người khác', [i['phieu'] for i in tn.get(N)[1]['cho']] == [p] and b.get(N)[1]['cho'] == [] and gd.get(N)[1]['cho'] == [])

    # Người gỡ không phải trưởng nhóm: trưởng nhóm được báo và vào trả lời được
    vg = giao(gd, 'a', 'Giám đốc giao thẳng')
    q = a.post(N + '/ra', {'vuong': {'nd': 'Chờ duyệt ngân sách', 'go': I['gd'], 'viec_id': vg}})[1]['phieu']
    kt('người gỡ là người giao việc, trưởng nhóm vẫn được báo và xem được', len(tin(tn, 'Người a trong nhóm bạn')) == 1 and tn.get(f'{V}/mot?id={q}')[0] == 200 and q in [i['phieu'] for i in tn.get(N)[1]['cho']] and q in [i['phieu'] for i in gd.get(N)[1]['cho']])
    kt('người ngoài không mở được phiếu', b.get(f'{V}/mot?id={q}')[0] == 404)

    # ---------- Trả lời, nhắc ----------
    kt('chỉ nhận việc thì chưa phải là trả lời', tn.post(V + '/buoc', {'id': p, 'viec': 'nhan'})[0] == 200 and p in [i['phieu'] for i in tn.get(N)[1]['cho']])
    kt('người báo tự viết thêm không tính là đã trả lời', a.post(V + '/loi', {'id': p, 'nd': 'Cần trước thứ Sáu'})[0] == 200 and a.get(N)[1]['vuong'][0]['tra'] is None)
    kt('trưởng nhóm trả lời thay người gỡ', tn.post(V + '/loi', {'id': q, 'nd': 'Đã duyệt miệng, cứ làm'})[0] == 200 and gd.get(N)[1]['cho'] == [])
    kt('người báo thấy lời trả lời', next(i for i in a.get(N)[1]['vuong'] if i['phieu'] == q)['tra']['nd'] == 'Đã duyệt miệng, cứ làm')
    time.sleep(2.5)
    kt('chưa tới hạn thì không nhắc', tin(tn, 'Chỗ vướng của') == [])
    m.gio(f'{NAY + dt.timedelta(days=1)}T10:05:00')
    kt('quá một ngày làm việc thì nhắc', cho(lambda: len(tin(tn, 'Chỗ vướng của Người a')) == 1))
    time.sleep(2.5)
    kt('mỗi ngày một lần, chỗ đã trả lời thì không nhắc', len(tin(tn, 'Chỗ vướng của')) == 1 and tin(gd, 'Chỗ vướng của') == [])
    kt('hôm sau vẫn chưa trả lời thì màn ghi quá hạn', a.get(f'{N}?ngay={NAY}')[1]['vuong'][0]['qua'] is True)
    m.gio(f'{NAY + dt.timedelta(days=2)}T09:00:00')
    kt('hôm sau nhắc lại', cho(lambda: len(tin(tn, 'Chỗ vướng của')) == 2))
    tn.post(V + '/loi', {'id': p, 'nd': 'Chiều nay có mẫu'})
    m.gio(f'{NAY + dt.timedelta(days=3)}T09:00:00')
    time.sleep(2.5)
    kt('đã trả lời thì thôi nhắc', len(tin(tn, 'Chỗ vướng của')) == 2)
    m.gio(f'{NAY}T16:00:00')
    kt('gỡ xong thì người báo xác nhận', tn.post(V + '/buoc', {'id': p, 'viec': 'xong', 'ly_do': 'Đã gửi mẫu'})[0] == 200 and a.post(V + '/buoc', {'id': p, 'viec': 'duyet'})[0] == 200 and next(i for i in a.get(N)[1]['vuong'] if i['phieu'] == p)['tt'] == 3)
    for i in range(3):
        a.post(N + '/ra', {'vuong': {'nd': f'Chỗ vướng thử {i}', 'go': I['tn']}})
    kt('mỗi ngày tối đa năm chỗ vướng', a.post(N + '/ra', {'vuong': {'nd': 'Chỗ vướng thứ sáu', 'go': I['tn']}})[0] == 400 and len(a.get(N)[1]['vuong']) == 5)

    # ---------- Quyền xem ----------
    kt('quản lý, Giám đốc, Chủ hệ thống xem được, không kèm phần của riêng người đó', all((r := u.get(f"{N}?ai={I['a']}"))[0] == 200 and not r[1]['minh'] and 'mo' not in r[1] and 'cho' not in r[1] and len(r[1]['vuong']) == 5 for u in (tn, gd, chu)))
    kt('đồng nghiệp, phòng khác, người không hồ sơ, Nhân sự, nhân viên xem sếp đều không', [u.get(f"{N}?ai={I[k]}")[0] for u, k in ((b, 'a'), (c, 'a'), (la, 'a'), (hr, 'a'), (a, 'tn'))] == [403] * 5)
    kt('danh sách nhóm chỉ dành cho quản lý', [u.get(N + '/nhom')[0] for u in (a, la)] == [403] * 2)
    s, r = tn.get(N + '/nhom')
    kt('nhóm chỉ có người đã ghi, không lộ ai chưa ghi', s == 200 and [i['ai']['id'] for i in r['ds']] == [I['a']] and r['tong'] == 1 and set(r) == {'ngay', 'tong', 'ds'}, r)
    kt('ngày sai, ngày chưa tới bị từ chối', a.get(N + '?ngay=abc')[0] == 400 and a.get(f'{N}?ngay={NAY + dt.timedelta(days=1)}')[0] == 400)
    ck, a.ck = a.ck, ''
    kt('chưa đăng nhập thì không xem, không ghi được', [a.get(N)[0], a.get(N + '/nhom')[0], a.post(N + '/vao', {'viec': va[:1]})[0], a.post(N + '/ra')[0]] == [401] * 4)
    a.ck = ck
    kt('người không có quản lý vẫn khép ngày được', la.post(N + '/ra')[0] == 200 and chu.post(N + '/ra')[0] == 200)

    # ---------- Tách khỏi công, lương, thưởng ----------
    kt('phần công, lương không đọc kho này', all('viec_ngay' not in doc(t) for t in ('ns_luong.py', 'ns_cham_cong.py', 'ns_bang_cong.py', 'ns_nen.py')))
    kt('phần này không nạp công, lương', not re.search(r'ns_(luong|cham_cong|bang_cong)', doc('viec_ngay.py')))
    kt('phiếu gỡ vướng không tính vào Vinh danh', 'NOT IN(SELECT phieu_id FROM viec_ngay_vuong)' in doc('vinh_danh.py'))
    kt('không ghi vẫn vào ca được', b.get(N)[1]['vao'] == '' and b.post(T + 'ns/cong/cham', {'loai': 'vao'})[0] == 200)
    kt('màn nói rõ không tính lương, chấm công, thưởng', 'Không tính lương, không chấm công, không tính thưởng' in doc('web/js/viec-ngay.js'))

    # ---------- Nhắc theo ca riêng: công ty làm mà người đó nghỉ thì để hôm sau ----------
    d = m.db()
    nghi = NAY + dt.timedelta(days=3)
    d.execute("INSERT INTO ca(ten,lich) SELECT 'Ca nghỉ riêng',json_remove(lich,?) FROM ca ORDER BY id LIMIT 1", (f'$."{nghi.isoweekday()}"',))
    d.execute("UPDATE nhan_vien SET ca_id=(SELECT MAX(id) FROM ca) WHERE tai_khoan_id=?", (I['tn'],))
    d.commit()
    d.close()
    truoc = len(tin(tn, 'Chỗ vướng của'))
    m.gio(f'{nghi}T09:00:00')
    time.sleep(2.5)
    kt('ngày nghỉ theo ca của người gỡ thì không nhắc, không trừ lượt nhắc', len(tin(tn, 'Chỗ vướng của')) == truoc and kho("SELECT SUM(lan) FROM viec_ngay_vuong WHERE nd LIKE 'Chỗ vướng thử%'")[0][0] == 0)
    m.gio(f'{nghi + dt.timedelta(days=1)}T09:00:00')
    kt('hôm sau họ đi làm thì nhắc', cho(lambda: len(tin(tn, 'Chỗ vướng của')) == truoc + 3))
