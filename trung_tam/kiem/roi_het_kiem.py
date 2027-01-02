"""Người đã rời nhóm chat không đọc được nội dung mới của việc gắn nhóm đó; người giao và người nhận cùng rời thì trưởng nhóm hoặc Chủ hệ thống đóng, giao lại được.
Dữ liệu dựng trong kho tạm. Chạy: python -X utf8 -B trung_tam/kiem/roi_het_kiem.py"""
import datetime as dt
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC  # noqa: E402
from ns_du_an import May360, goi, ng  # noqa: E402

T, C = '/tt/api/', '/tt/api/tc/'
I = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}
with May360(0) as m:
    kt = m.kt
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'x')]))
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import trao_doi_viec as TV
    chu, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    nay = dt.datetime.now()
    luc = lambda **k: (nay + dt.timedelta(**k)).strftime('%Y-%m-%dT%H:%M')  # noqa: E731
    sau = lambda **k: (nay + dt.timedelta(**k)).isoformat(timespec='seconds')  # noqa: E731
    chuong = lambda ai: ' | '.join(f'{x[0]} {x[1]}' for x in m.crm('SELECT tieu,nd FROM tb_tin WHERE tai_khoan_id=? ORDER BY id', I[ai]))  # noqa: E731

    def nhom(u, *ai):
        return u.post(C + 'nhom', {'ten': 'Nhóm thử', 'nguoi': [I[i] for i in ai]})[1]['phong']['id']

    def viec(u, p, nd, *ai, **k):
        r = u.post(C + 'viec', {'p': p, 'nd': nd, 'ai': [I[i] for i in ai], 'han': luc(days=2)} | k)
        assert r[0] == 200, r
        return r[1]['tin']['id']

    def roi(u, ai, p, truoc=60):
        """Rời nhóm, rồi lùi lúc rời lại để phân biệt được trước và sau."""
        assert u.post(C + 'nhom/roi', {'id': p})[0] == 200
        m.crm('UPDATE tc_tv SET ra=? WHERE phong_id=? AND tk_id=?', sau(seconds=-truoc), p, I[ai])

    # ---------- Phiếu việc của nhóm: c giao, a làm, la phối hợp, b ở lại ----------
    p = nhom(c, 'a', 'b', 'la')
    t = viec(c, p, 'Soạn bảng giá', 'a', chi_tiet={'xong_khi': 'Có bảng', 'phoi': [I['la']]})
    v = m.crm('SELECT viec_id FROM tc_viec WHERE tin_id=?', t)[0][0]
    V = T + 'viec/'
    mot = lambda u: u.get(f'{V}mot?id={v}')  # noqa: E731
    loi = lambda u: [x['nd'] for x in mot(u)[1]['buoc'] if x['nd']]  # noqa: E731
    b.post(V + 'loi', {'id': v, 'nd': 'Lời lúc còn đủ người'})
    la.post(V + 'loi', {'id': v, 'nd': 'Lời của người phối hợp'})
    m.crm('UPDATE giao_viec_buoc SET luc=? WHERE viec_id=?', sau(seconds=-600), v)
    kt('còn trong nhóm: người làm đọc đủ lời', {'Lời lúc còn đủ người', 'Lời của người phối hợp'} <= set(loi(a)), loi(a))
    for u, k in ((a, 'a'), (c, 'c'), (la, 'la')):
        roi(u, k, p)
    b.post(V + 'loi', {'id': v, 'nd': 'Tin 10:05 sau khi rời'})
    m.crm("UPDATE giao_viec SET mo_ta='Mô tả mới',xong_khi='Xong kiểu mới' WHERE id=?", v)
    b_muc = a.post(V + 'muc', {'id': v, 'viec': 'them', 'nd': 'Việc cần làm mới'})
    r, ds_la = mot(la), str(la.get(T + 'viec?cua=phoi')) + str(la.get(T + 'viec/toi'))
    kt('người phối hợp đã rời: mô tả, thế nào là xong, việc cần làm đổi sau đó đều không đưa', b_muc[0] == 200 and r[1]['khuat'] and not any(s in str(r) + ds_la for s in ('Mô tả mới', 'Xong kiểu mới', 'Việc cần làm mới')), r)
    i_muc = mot(a)[1]['muc'][-1]['id']
    kt('người phối hợp đã rời không sửa, không xóa được việc cần làm', r[1]['doi_muc'] is False and la.post(V + 'muc', {'id': v, 'viec': 'xoa', 'muc': i_muc})[0] == 403 and la.post(V + 'muc', {'id': v, 'viec': 'them', 'nd': 'x'})[0] == 403)
    r = [mot(u)[1] for u in (a, c, gd)]
    kt('người làm, người giao đã rời và Giám đốc vẫn đọc đủ để làm', all(x['mo_ta'] == 'Mô tả mới' and x['viec']['xong_khi'] == 'Xong kiểu mới' and x['muc'] for x in r), r)
    for u, k in ((a, 'người làm'), (c, 'người giao'), (la, 'người phối hợp')):
        r = mot(u)
        kt(f'{k} đã rời nhóm: vẫn mở được phiếu, đọc lời cũ, không thấy lời mới', r[0] == 200 and 'Lời lúc còn đủ người' in loi(u) and 'Tin 10:05' not in str(r[1]), r)
    kt('phiếu nói rõ người xem đã rời nhóm', mot(a)[1].get('roi') is True and mot(b)[1].get('roi') is False, mot(a)[1].get('roi'))
    kt('chuông không chép lời mới cho người đã rời', not any('Tin 10:05' in chuong(i) for i in ('a', 'c', 'la')), [chuong(i) for i in ('a', 'c', 'la')])
    kt('người còn trong nhóm đọc đủ', 'Tin 10:05 sau khi rời' in loi(b), loi(b))
    kt('người đã rời viết thì chính họ thấy lại lời mình', a.post(V + 'loi', {'id': v, 'nd': 'Lời a viết sau'})[0] == 200 and 'Lời a viết sau' in loi(a) and 'Lời a viết sau' not in str(mot(la)[1]), loi(a))
    kt('hỏi lại người giao vẫn được, hai bên đọc được, người phối hợp đã rời thì không', a.post(T + 'tb/hoi', {'viec': v, 'nd': 'Giá nào đúng?'})[0] == 200 and 'Giá nào đúng?' in loi(c) and 'Giá nào đúng?' in loi(a) and 'Giá nào đúng?' not in str(mot(la)[1]), loi(c))
    a.post(V + 'buoc', {'id': v, 'viec': 'nhan'})
    kt('người làm đã rời vẫn báo xong, người giao đã rời vẫn đọc kết quả', a.post(V + 'buoc', {'id': v, 'viec': 'xong', 'ly_do': 'Bảng giá bản cuối'})[0] == 200 and mot(c)[1]['ket_qua']['nd'] == 'Bảng giá bản cuối', mot(c))
    kt('người phối hợp đã rời không đọc kết quả mới', mot(la)[0] == 200 and 'Bảng giá bản cuối' not in str(mot(la)[1]), mot(la))
    kt('Giám đốc xem theo quyền quản lý, không theo nhóm', 'Tin 10:05 sau khi rời' in loi(gd), loi(gd))

    # ---------- Việc giao nhanh: sửa lời sau khi người nhận rời ----------
    p = nhom(c, 'a', 'b')
    t1, t2 = viec(c, p, 'Gọi nhà in', 'a', 'b'), viec(c, p, 'Việc không đổi', 'a')
    roi(a, 'a', p)
    kt('sửa lời việc', c.post(C + 'sua', {'id': t1, 'nd': 'Mật khẩu kho mới'})[0] == 200)
    ds = lambda u: {x['tin']: x for x in u.get(V + 'toi')[1]['chat']['ds']}  # noqa: E731
    kt('Việc của tôi: lời sửa sau khi rời thì không hiện, việc vẫn còn', 'Mật khẩu kho mới' not in str(ds(a)) and t1 in ds(a) and 'rời nhóm' in ds(a)[t1]['ten'], ds(a))
    kt('lời không đổi thì đọc như cũ, người còn trong nhóm thấy lời mới', ds(a)[t2]['ten'] == 'Việc không đổi' and ds(b)[t1]['ten'] == 'Mật khẩu kho mới', (ds(a), ds(b)))
    kt('tin cũ trên chuông của người đã rời không đổi theo', 'Mật khẩu kho mới' not in chuong('a') and 'Mật khẩu kho mới' in chuong('b'), chuong('a'))
    m.crm('UPDATE tc_viec SET han=? WHERE tin_id=?', luc(minutes=-5), t1)
    TV.nhac(nay)
    kt('nhắc hạn: người đã rời được nhắc mà không lộ lời mới', 'đã tới hạn' in chuong('a') and 'Mật khẩu kho mới' not in chuong('a') and chuong('b').count('Mật khẩu kho mới') == 2, chuong('a'))
    roi(c, 'c', p)
    kt('người giao đã rời: biết việc xong, không đọc được kết quả trong nhóm', b.post(C + 'viec/xong', {'id': t1, 'xong': True, 'kq': 'Kết quả trong nhóm'})[0] == 200 and 'đã làm xong việc bạn giao' in chuong('c') and 'Kết quả trong nhóm' not in chuong('c'), chuong('c'))

    # ---------- Người giao, người nhận cùng rời ----------
    K = C + 'viec/ket'
    ket = lambda u, q='': u.get(K + q)  # noqa: E731
    cua = lambda u: {x['tin']: x for x in ket(u)[1]['ds']}  # noqa: E731
    dong = lambda u, tin, ai='a', **k: u.post(K, {'tin': tin, 'nguoi': I[ai], 'viec': 'dong', 'ly_do': 'Không làm nữa'} | k)  # noqa: E731
    lai = lambda u, tin, sang, ai='a', **k: u.post(K, {'tin': tin, 'nguoi': I[ai], 'viec': 'giao', 'sang': sang} | k)  # noqa: E731
    la_truong = m.crm('SELECT tk_id FROM tc_tv WHERE phong_id=? AND truong=1', p)
    kt('b lên làm trưởng nhóm', la_truong == [(I['b'],)], la_truong)
    kt('trưởng nhóm thấy đúng hai việc không còn ai theo, đọc được lời', set(cua(b)) == {t1, t2} and cua(b)[t2]['ten'] == 'Việc không đổi' and ket(b)[1]['tong'] == 2, ket(b))
    kt('Chủ hệ thống không ở trong nhóm: thấy việc, không đọc được lời', {t1, t2} <= set(cua(chu)) and 'Việc không đổi' not in str(ket(chu)[1]) and 'Mật khẩu kho mới' not in str(ket(chu)[1]), ket(chu))
    kt('người khác không thấy gì', [ket(u)[1]['tong'] for u in (a, c, gd, la)] == [0] * 4, [ket(u) for u in (a, c, gd, la)])
    kt('chưa đăng nhập thì 401', type(a)(m.cong).get(K)[0] == 401)
    kt('người không quản nhóm không đóng, không giao lại được', [dong(u, t2)[0] for u in (a, c, gd, la)] == [404] * 4 and lai(gd, t2, I['b'])[0] == 404)
    kt('đóng phải có lý do', dong(b, t2, ly_do='')[0] == 400)
    kt('dữ liệu hỏng bị từ chối, không ghi gì', all(b.post(K, x)[0] == 400 for x in ({}, {'tin': 'x', 'nguoi': 1, 'viec': 'dong'}, {'tin': t2, 'nguoi': [], 'viec': 'dong'}, {'tin': t2, 'nguoi': I['a'], 'viec': ['dong']}, {'tin': t2, 'nguoi': I['a'], 'viec': 'xoa'}))
       and lai(b, t2, 'x')[0] == 400 and m.crm('SELECT xong FROM tc_viec WHERE tin_id=?', t2) == [('',)])
    kt('không giao lại cho người ngoài nhóm', lai(b, t2, I['gd'])[0] == 400)
    kt('việc đã quá hạn phải chọn hạn mới', (lambda r: r[0] == 400 and 'hạn' in r[1]['loi'])(lai(b, t1, I['b'])))
    kt('người đã có phần trong việc này thì không giao trùng', lai(b, t1, I['b'], han=luc(days=3))[0] == 409)
    from trung_tam import nen, ns_diem_tc, viec_chat
    hom = (nay - dt.timedelta(days=1)).strftime('%Y-%m-%d')
    diem = lambda: ns_diem_tc._viec_toi_han(nen.db(), [I['a']], hom, luc(days=9)[:10], luc(days=9)[:10], {I['a']: set()})[I['a']]  # noqa: E731
    truoc = diem()
    r = dong(b, t1)
    kt('trưởng nhóm đóng được, việc rời danh sách của người nhận', r[0] == 200 and t1 not in ds(a) and t1 not in cua(b), (r, ds(a)))
    kt('bấm lại lần nữa thì báo đã xử lý', dong(b, t1)[0] == 409)
    kt('đóng không phải là làm xong: việc không vào điểm của người đã rời, không đếm là việc đã xong', diem() == [truoc[0] - 1, *truoc[1:]] and viec_chat.xong_tu(I['a'], hom) == 0, (truoc, diem()))
    c2 = nhom(c, 'a', 'b', 'tn')
    t3, t4, t5 = viec(c, c2, 'Kiểm kho quận một', 'a'), viec(c, c2, 'In tờ rơi', 'a'), viec(c, c2, 'Việc có người theo', 'a', 'b')
    roi(a, 'a', c2)
    kt('mới một người rời thì chưa tính là kẹt', t3 not in cua(chu))
    c.post(C + 'nhom/truong', {'id': c2, 'nguoi': I['b'], 'co': True})
    roi(c, 'c', c2)
    kt('phần của người còn ở trong nhóm không bị coi là kẹt', [x['ai']['id'] for x in ket(b)[1]['ds'] if x['tin'] == t5] == [I['a']], ket(b))
    r = lai(b, t3, I['tn'])
    kt('trưởng nhóm giao lại được', r[0] == 200 and t3 in ds(tn) and ds(tn)[t3]['ten'] == 'Kiểm kho quận một' and t3 not in ds(a), (r, ds(tn)))
    kt('người nhận mới có chuông, người cũ biết việc đã chuyển mà không kèm lời việc mới', 'Kiểm kho quận một' in chuong('tn') and 'giao lại' in chuong('a') and 'giao lại' in chuong('c'), (chuong('tn'), chuong('a')))
    kt('người nhận mới có hạn phản hồi, hạn của người cũ thôi chờ', [x[0] for x in m.crm("SELECT ai FROM viec_phan_hoi WHERE loai='chat' AND ma=? AND tra=''", t3)] == [I['tn']])
    kt('người nhận mới tự đánh dấu xong, người giao lại nhận báo', tn.post(C + 'viec/xong', {'id': t3, 'xong': True, 'kq': 'Đủ hàng'})[0] == 200 and 'Đủ hàng' in chuong('b'), chuong('b'))
    r = lai(chu, t4, I['tn'])
    kt('Chủ hệ thống giao lại được dù ở ngoài nhóm; trưởng nhóm đứng tên người giao', r[0] == 200 and m.crm('SELECT tk_id,boi FROM tc_viec WHERE tin_id=?', t4) == [(I['tn'], I['b'])] and 'In tờ rơi' not in str(r[1]) + chuong('chu'), r)
    kt('nhật ký ghi ai làm, không có lời việc', len(m.crm("SELECT 1 FROM nhat_ky WHERE viec LIKE '%không còn ai theo'")) == 3 and not m.crm("SELECT 1 FROM nhat_ky WHERE chi_tiet LIKE '%In tờ rơi%'"))

    # ---------- Mọi người rời hết ----------
    p3 = nhom(c, 'a')
    t6 = viec(c, p3, 'Việc nhóm trống', 'a')
    roi(a, 'a', p3)
    roi(c, 'c', p3)
    kt('nhóm không còn ai: Chủ hệ thống vẫn thấy và đóng được, không giao lại được', cua(chu).get(t6, {}).get('chon') == [] and lai(chu, t6, I['b'])[0] == 400 and dong(chu, t6)[0] == 200 and t6 not in cua(chu), cua(chu))

    # ---------- Khóa tài khoản cũng là không còn ai theo; phân trang ----------
    p4 = nhom(c, 'a', 'b')
    t7 = viec(c, p4, 'Người bị khóa', 'a')
    m.crm('UPDATE tai_khoan SET hoat_dong=0 WHERE id IN(?,?)', I['a'], I['c'])
    kt('hai người bị khóa tài khoản thì việc cũng hiện ra', t7 in cua(chu), cua(chu))
    m.crm('UPDATE tai_khoan SET hoat_dong=1')
    kt('mở khóa lại thì thôi', t7 not in cua(chu))
    roi(a, 'a', p4)
    roi(c, 'c', p4)
    for i in range(12):
        x = m.crm("INSERT INTO tc_tin(phong_id,tk_id,kieu,nd,luc,stt) VALUES(?,?,'viec',?,?,0) RETURNING id", p4, I['c'], f'Việc {i}', sau(days=-1))[0][0]
        m.crm('INSERT INTO tc_viec(tin_id,tk_id,boi,han) VALUES(?,?,?,?)', x, I['a'], I['c'], luc(days=i + 1))
    r1, r2 = ket(b, '?moi=10')[1], ket(b, '?moi=10&trang=2')[1]
    kt('danh sách phân trang, không trùng', len(r1['ds']) == 10 and r1['tong'] == r2['tong'] == len(r1['ds']) + len(r2['ds']) and not {x['tin'] for x in r1['ds']} & {x['tin'] for x in r2['ds']}, (r1['tong'], len(r2['ds'])))
    from trung_tam import tep
    goi_ = next((g for g in tep.SAU.values() if 'giao-viec' in g), ())
    kt('phần màn hình nằm cùng gói tải sau với Việc của tôi, đứng sau phần nền', 'viec-ket' in goi_ and goi_.index('mt-chung') < goi_.index('viec-ket'), goi_)
