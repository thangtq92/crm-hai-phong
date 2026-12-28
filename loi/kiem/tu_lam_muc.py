"""Khung việc CRM làm thay: khách chặn liên hệ, ai thấy và bấm được dòng nào, số đo, nâng mức, tự hạ mức, chạy sau Trung tâm. Việc giả ở tu_lam.py."""
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
import time

from kiem.hang import _chep, _may_chu, _thu_muc
from kiem.tu_lam import Bo, _cho, _gia


def kiem(t):
    b = Bo(t)
    khach_chan(t, b)
    hong_giua_chung(t, b)
    quyen(t, b)
    so_do(t, b)
    nang_muc(t, b)
    trung_tam(t)


kiem.chep, kiem.sua_khai = True, _gia


def khach_chan(t, b):
    ok = t.ok
    k1, k2, k3 = t.khach(), t.khach(), t.khach()
    s2, s3 = (t.sql('SELECT phone FROM customers WHERE id=?', k)[0][0] for k in (k2, k3))
    t.sql('UPDATE customers SET dnc=1 WHERE id=?', k1)
    cot = [r[1] for r in t.sql('PRAGMA table_info(chan_so)')]
    t.sql(f"INSERT INTO chan_so({','.join(c for c in cot if c in ('phone', 'created', 'ly_do', 'luc'))}) VALUES({','.join('?' for c in cot if c in ('phone', 'created', 'ly_do', 'luc'))})", *[s2 if c == 'phone' else '2026-01-01' for c in cot if c in ('phone', 'created', 'ly_do', 'luc')])
    b.tt('thu_gui', dnc={'so': 1, 'kh': k1}, chan={'so': 1, 'kh': k2}, chan_so={'so': 1, 'sdt': s2}, khong_so={'so': 1}, mat={'so': 1, 'kh': 999999}, duoc={'so': 1, 'kh': k3}, hu={'so': 'loi', 'sdt': '0900000202'}, sau={'so': 1, 'kh': t.khach()})
    b.quet('thu_gui')
    ok('khách chặn liên hệ, số bị chặn, không rõ số: không soạn', all(b.dx('thu_gui', i) is None for i in ('dnc', 'chan', 'chan_so', 'khong_so', 'mat')) and b.dx('thu_gui', 'duoc') == 'cho')
    t.sql("UPDATE customers SET dnc=1 WHERE id=(SELECT customer_id FROM tu_lam_dx WHERE doi_tuong='sau')")
    r = b.bam('thu_gui', 'sau')
    ok('khách chặn sau khi đã soạn: bấm chạy cũng không gửi', r[1]['chay'] is False and 'chặn' in r[1]['ly_do'] and b.dx('thu_gui', 'sau') == 'het', r)
    r = b.bam('thu_gui', 'duoc')
    tep = os.path.join(t.tmp.name, 'gui.txt')
    doc = lambda: open(tep).read().split() if os.path.exists(tep) else []  # noqa: E731
    ok('khách không chặn: gửi một lần rồi ghi kết quả', r[1].get('dang') is True and _cho(lambda: b.dx('thu_gui', 'duoc') == 'giu') and doc() == ['duoc'] and b.lam('duoc', 'Thử gửi') == 1, (r, doc()))
    b.bam('thu_gui', 'hu')
    ok('gửi lỗi: ghi hỏng, nhắc kiểm lại trước khi chạy lại', _cho(lambda: b.dx('thu_gui', 'hu') == 'hong') and 'Kiểm lại' in b.dx('thu_gui', 'hu', 'ly_do'))
    t.sql('DELETE FROM customers WHERE id=?', k3)
    r = t.sql("SELECT ten,can_cu,mo_ta,lam,customer_id FROM tu_lam_dx WHERE doi_tuong LIKE 'xoa:%'")
    ok('xóa khách thì chữ trong đề xuất cũng xóa', r == [('Khách đã xóa', '', '', '{}', None)], r)


def hong_giua_chung(t, b):
    """Dòng hỏng hôm trước, dòng còn đang gửi lúc sang ngày: đợt mới không được tự làm lại việc chưa rõ đã xong hay chưa."""
    ok, tep, gio = t.ok, os.path.join(t.tmp.name, 'gui.txt'), dt.datetime.now().isoformat(timespec='seconds')
    gui = lambda i: open(tep).read().split().count(i)  # noqa: E731
    b.muc('thu_gui', 2)
    b.tt('thu_gui', dem={'so': 'loi', 'sdt': '0900000203'}, sang={'so': 1, 'sdt': '0900000204'})
    t.sql("INSERT INTO tu_lam_dx(viec,doi_tuong,dot,kq,tao,luc) VALUES('thu_gui','sang','2026-01-01','dang',?,?)", gio, gio)
    b.quet('thu_gui')
    lan1 = b.dx('thu_gui', 'dem'), gui('dem')
    t.sql("UPDATE tu_lam_dx SET dot='2026-01-01' WHERE viec='thu_gui' AND doi_tuong='dem'")
    b.quet('thu_gui'), b.quet('thu_gui')
    ok('gửi hỏng hôm trước: hôm sau soạn lại nhưng chờ người bấm, không tự gửi lần nữa', lan1 == ('hong', 1) and gui('dem') == 1 and b.dx('thu_gui', 'dem', 'kq,tay') == ('cho', 1) and 'Lần trước' in b.dx('thu_gui', 'dem', 'ly_do'), (lan1, gui('dem'), b.dx('thu_gui', 'dem', 'kq,tay,ly_do')))
    ok('đợt trước còn đang gửi: đợt mới không tự chạy, người bấm cũng chưa được', gui('sang') == 0 and b.dx('thu_gui', 'sang') == 'cho' and b.bam('thu_gui', 'sang')[0] == 409, (gui('sang'), b.dx('thu_gui', 'sang')))
    t.sql("UPDATE tu_lam_dx SET kq='giu' WHERE viec='thu_gui' AND doi_tuong IN('dem','sang') AND dot='2026-01-01'")
    b.muc('thu_gui', 1)

    # Người đã sửa chữ, chạy hỏng, bấm Chạy lại: màn đang hiện chữ đã sửa thì phải làm theo chữ đó
    b.tt('thu_lam', lai={'so': 1})
    b.quet('thu_lam')
    t.sql("UPDATE tu_lam_dx SET kq='hong',tay=1,lam_sua='{\"chu\":\"Chữ đã sửa\",\"so\":1}' WHERE viec='thu_lam' AND doi_tuong='lai'")
    thay = [x['chu'] for x in t.ql.get('tu_lam/dx', ma='thu_lam')[1]['ds'] if x['doi_tuong'] == 'lai']
    r = b.bam('thu_lam', 'lai')
    ok('chạy lại dòng hỏng giữ chữ người đã sửa', thay == ['Chữ đã sửa'] and t.sql("SELECT chi_tiet FROM nhat_ky WHERE chi_tiet LIKE 'lai:%'") == [('lai:Chữ đã sửa',)] and b.dx('thu_lam', 'lai') == 'sua', (thay, r))


def quyen(t, b):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    b.tt('thu_lam', q1={'so': 1, 'giao': t.id1}, q2={'so': 1, 'giao': t.id2}, q0={'so': 1})
    b.tt('thu_gia', v1={'so': 1, 'giao': t.id1})
    b.quet('thu_lam'), b.quet('thu_gia')
    thay = lambda m: {x['doi_tuong'] for x in m.get('tu_lam/dx')[1]['ds']}  # noqa: E731
    ok('sale chỉ thấy dòng giao cho mình, không thấy việc cần quyền khác', 'q1' in thay(s1) and not {'q2', 'q0', 'v1'} & thay(s1), thay(s1))
    ok('sale bấm dòng của người khác, dòng chưa giao, dòng cần quyền khác: 404', all(b.bam(m, i, s1)[0] == 404 for m, i in (('thu_lam', 'q2'), ('thu_lam', 'q0'), ('thu_gia', 'v1'))) and b.lam('q2') == 0)
    i2 = b.dx('thu_lam', 'q2', 'id')
    ok('sale không bỏ, không báo sai dòng của người khác', s1.post('tu_lam/bo', id=i2, ly_do='thử xem')[0] == 404 and s1.post('tu_lam/sai', id=i2, ly_do='thử xem')[0] == 404)
    ok('sale chạy được dòng của mình', b.bam('thu_lam', 'q1', s1)[1]['chay'] is True)
    ok('sale không xem số cả đội, không quét, tắt, đổi mức', s1.get('tu_lam')[0] == 403 and all(s1.post('tu_lam/' + p, ma='thu_lam', tat=True, muc=2)[0] == 403 for p in ('quet', 'tat', 'muc')))
    ok('việc không có quyền thì không lọc được', s1.get('tu_lam/dx', ma='thu_gia')[0] == 404 and s1.post('tu_lam/gio', ma='thu_gia', buoc='bat_dau')[0] == 404)
    ok('chưa đăng nhập bị chặn', t.la.get('tu_lam')[0] == 401 and t.la.post('tu_lam/chay', id=1, dau='x')[0] == 401)
    ok('dữ liệu sai: báo lỗi gọn', all(ql.post('tu_lam/' + p, **x)[0] in (400, 404) for p, x in (('chay', {}), ('chay', {'id': 'x'}), ('tat', {'ma': ['a'], 'tat': True}), ('tat', {'ma': 'thu_lam', 'tat': 1}), ('muc', {'ma': 'thu_lam', 'muc': 9}), ('gio', {'ma': 'thu_lam', 'buoc': 'x'}))) and ql.get('tu_lam/dx', nhom='x')[0] == 400 and ql.get('tu_lam/dx', trang='0')[0] == 400)
    t.sql("UPDATE users SET role='giam_doc' WHERE id=?", t.id2)
    r = s2.get('tu_lam')
    ok('giám đốc xem được số, không được báo có nút tắt; tắt, nâng mức đều bị chặn', r[0] == 200 and not r[1]['la_chu'] and not r[1]['tat_duoc'] and s2.post('tu_lam/tat', ma='*', tat=True)[0] == 403 and s2.post('tu_lam/muc', ma='thu_lam', muc=2)[0] == 403, r)
    t.sql("UPDATE users SET role='sale' WHERE id=?", t.id2)


def so_do(t, b):
    ok, ql = t.ok, t.ql
    t.sql("DELETE FROM tu_lam_dx WHERE viec='thu_gia'")
    xem = lambda: {x['ma']: x for x in ql.get('tu_lam')[1]['ds']}['thu_gia']  # noqa: E731
    ok('chưa có lần nào: tỷ lệ để trống, không ghi 0', (xem()['giu_pt'], xem()['sai_pt'], xem()['gio'], xem()['do']) == (None, None, None, 0), xem())
    b.nap_so('thu_gia', 1, 6, 'giu', sai=1), b.nap_so('thu_gia', 1, 2, 'sua'), b.nap_so('thu_gia', 1, 2, 'bo')
    d = xem()
    ok('tỷ lệ giữ nguyên trừ lần bị báo sai, tỷ lệ sai chia cho lần đã chạy', (d['de_xuat'], d['giu_pt'], d['sai_pt']) == (10, 50.0, 12.5), d)
    ok('chưa đo thì không đoán giờ đỡ được', d['gio'] is None)
    gio = lambda buoc: ql.post('tu_lam/gio', ma='thu_gia', buoc=buoc)  # noqa: E731
    lui = lambda p: t.sql('UPDATE tu_lam_gio SET bat_dau=? WHERE phut IS NULL', (dt.datetime.now() - dt.timedelta(minutes=p)).isoformat(timespec='seconds'))  # noqa: E731
    ok('chưa bắt đầu thì không bấm xong được, đang đo thì không bắt đầu thêm', gio('xong')[0] == 409 and gio('bat_dau')[0] == 200 and gio('bat_dau')[0] == 409 and xem()['dang_do'] is True)
    lui(300)
    ok('quên bấm xong thì lần đó không tính', gio('xong')[1]['bo'] and xem()['do'] == 0)
    for _ in range(19):
        t.sql("INSERT INTO tu_lam_gio(viec,nguoi,bat_dau,phut) VALUES('thu_gia',1,'2026-01-01',6)")
    ok('19 lần: vẫn là chưa đủ số', (xem()['do'], xem()['gio']) == (19, None))
    gio('bat_dau'), lui(6)
    r = gio('xong')
    ok('đủ 20 lần: giờ đỡ được = số lần chạy nhân số phút', 5.9 < r[1]['phut'] < 6.2 and xem()['gio'] == .8, (r, xem()['gio']))
    ok('đủ rồi thì thôi đo', gio('bat_dau')[0] == 400)


def nang_muc(t, b):
    ok, ql = t.ok, t.ql
    len_ = lambda m: ql.post('tu_lam/muc', ma='thu_lam', muc=m)  # noqa: E731
    muc = lambda: t.sql("SELECT muc FROM tu_lam_viec WHERE ma='thu_lam'")[0][0]  # noqa: E731
    t.sql("DELETE FROM tu_lam_dx WHERE viec='thu_lam'")
    b.muc('thu_lam', 1, 20)
    b.nap_so('thu_lam', 1, 99, 'giu')
    r = len_(2)
    ok('99 lần: chưa nâng được, nói thiếu gì', r[0] == 400 and '99 lần' in r[1]['loi'], r)
    b.nap_so('thu_lam', 1, 1, 'giu')
    b.muc('thu_lam', 1, 13)
    ok('13 ngày: chưa nâng được', len_(2)[0] == 400)
    b.muc('thu_lam', 1, 14)
    b.nap_so('thu_lam', 1, 6, 'bo')
    ok('giữ nguyên dưới 95%: chưa nâng được', len_(2)[0] == 400)
    t.sql("DELETE FROM tu_lam_dx WHERE viec='thu_lam' AND kq='bo'")
    ok('không nhảy hai mức', len_(3)[0] == 400 and muc() == 1)
    ok('đủ điều kiện, chủ dự án nâng được', len_(2)[0] == 200 and muc() == 2 and t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec='Nâng mức việc tự làm'") == [(1,)])
    b.muc('thu_lam', 2, 31)
    b.nap_so('thu_lam', 2, 100, 'tu_chay', sai=1)
    ok('sai đúng 1%: chưa lên mức 3', len_(3)[0] == 400)
    t.sql("UPDATE tu_lam_dx SET sai=0 WHERE viec='thu_lam'")
    ok('sai dưới 1%, có hoàn lại: lên mức 3', len_(3)[0] == 200 and muc() == 3)
    b.muc('thu_gui', 2, 99)
    ok('việc không hoàn lại được thì không có mức 3', ql.post('tu_lam/muc', ma='thu_gui', muc=3)[0] == 400)
    b.muc('thu_gui', 1)

    # Tự hạ mức
    b.muc('thu_lam', 2, 1)
    t.sql("DELETE FROM tu_lam_dx WHERE viec='thu_lam'")
    b.nap_so('thu_lam', 2, 100, 'tu_chay')
    ds = [x[0] for x in t.sql("SELECT id FROM tu_lam_dx WHERE viec='thu_lam' LIMIT 6")]
    t.sql("UPDATE tu_lam_dx SET lam='{\"so\":1,\"chu\":\"x\"}' WHERE viec='thu_lam'")
    sai = lambda i, **k: ql.post('tu_lam/sai', id=i, ly_do='Giao nhầm người', **k)  # noqa: E731
    r = sai(ds[0], hoan=True)
    ok('báo sai kèm hoàn lại', r[1] == {'hoan': True, 'hoan_loi': '', 'ha': False} and t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec='Thử hoàn'") == [(1,)] and sai(ds[0])[0] == 409, r)
    r = [sai(i)[1]['ha'] for i in ds[1:]]
    ok('sai quá 5% trong 100 lần gần nhất: tự về mức 1 ngay', r == [False] * 4 + [True] and muc() == 1, r)
    d = ql.get('tu_lam')[1]['ds'][0]
    ok('màn ghi vì sao hạ', 'sai 6 trong 100' in d['ha_ly_do'] and d['ha_luc'], d)
    tin = json.loads(b.may("""from crm import bao_tin
with core.doc() as db: r = bao_tin.tat_ca(db, {})
print(json.dumps([[x for x in r['tin'] if x['loai'] == 'tu_lam'], r['hong'], 'tu_lam' in r['nhan']]))"""))
    ok('chuông báo quản lý và Chủ hệ thống', len(tin[0]) == 1 and tin[0][0]['chu'] is True and tin[0][0]['ai'] and tin[1:] == [[], True], tin)
    b.muc('thu_lam', 2)
    ok('quản lý hạ tay về mức 1 được', len_(1)[0] == 200 and muc() == 1 and len_(1)[0] == 400)


def trung_tam(t):
    """Sau Trung tâm: quản lý dự án không phải chủ. Chỉ danh tính có cờ chủ do Trung tâm ký mới nâng mức, bật lại được."""
    ok, db, khoa = t.ok, os.path.join(_thu_muc(t, 'tt'), 'crm.db'), secrets.token_bytes(32)
    c = _chep(t.db_path, db)
    c.execute("UPDATE tu_lam_viec SET muc=1, muc_tu='2026-01-01T00:00:00' WHERE ma='thu_lam'")
    c.execute("UPDATE tu_lam_dx SET muc=1, kq='giu', sai=0, luc='2026-02-01T00:00:00' WHERE viec='thu_lam'")
    c.commit()
    c.close()
    qid = t.ql.get('me')[1]['user']['id']
    with _may_chu(t, db, t.du_an, CRM_KHOA=khoa.hex()) as port:
        def goi(m, p, body=None, ky=khoa, **them):
            nd = base64.urlsafe_b64encode(json.dumps(dict(n=qid, m=m, p=p, h=time.time() + 60, ip='127.0.0.1', **them)).encode()).decode().rstrip('=')
            return type(t.ql)(port).goi(m, p, body, dau={'X-HP-Danh-Tinh': nd + '.' + hmac.new(ky, nd.encode(), hashlib.sha256).hexdigest()})
        len2 = {'ma': 'thu_lam', 'muc': 2}
        r = goi('POST', '/api/tu_lam/muc', len2)
        ok('quản lý dự án không phải chủ: nâng mức bị chặn dù đủ điều kiện', r[0] == 403 and goi('GET', '/api/tu_lam')[1]['la_chu'] is False, r)
        ok('tự thêm cờ chủ vào nội dung gửi, cờ sai kiểu, chữ ký sai: đều bị chặn', goi('POST', '/api/tu_lam/muc', {**len2, 'chu': True})[0] == 403 and goi('POST', '/api/tu_lam/muc', len2, chu='1')[0] == 403 and goi('POST', '/api/tu_lam/muc', len2, tt=True)[0] == 403
           and goi('POST', '/api/tu_lam/muc', len2, ky=secrets.token_bytes(32), chu=True)[0] in (401, 403))
        ok('quản lý tắt được nhưng không bật lại được', goi('POST', '/api/tu_lam/tat', {'ma': '*', 'tat': True})[0] == 200 and goi('POST', '/api/tu_lam/tat', {'ma': '*', 'tat': False})[0] == 403)
        ok('chủ bật lại và nâng mức được', goi('POST', '/api/tu_lam/tat', {'ma': '*', 'tat': False}, chu=True)[0] == 200 and goi('POST', '/api/tu_lam/muc', len2, chu=True)[0] == 200)
