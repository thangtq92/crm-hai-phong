"""Kiểm Thông báo và Cài đặt hệ thống: phát tin nhân sự, quyền, cách nhận, gửi và hẹn giờ, máy lạ, thời hạn phiên. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/thong_bao_kiem.py"""
import datetime as dt
import os
import sqlite3
import sys
import time

os.environ['HP_TB_NHIP'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May, Nguoi  # noqa: E402

T = '/tt/api/'
with May(8729) as m:
    kt = m.kt
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))

    def tin(u, loai='', loc='chua'):
        return [i for i in u.get(T + f'tb?loc={loc}&moi=100')[1]['ds'] if not loai or i['loai'] == loai]

    def doi(fn, cho=12):
        het = time.time() + cho
        while time.time() < het:
            if kq := fn():
                return kq
            time.sleep(.3)
        return fn()

    def sql(lenh, *ts):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()
    # ---------- Đơn từ ----------
    m.gio('2026-12-22T07:00:00')  # trước giờ làm, để tin nhắc chấm công chưa xen vào
    sql('DELETE FROM tb_tin')
    kt('đầu tiên chưa có tin', a.get(T + 'tb/dem')[1]['chua'] == 0)
    d1 = a.post(T + 'ns/don/gui', {'loai': 'phep', 'tu': '2026-12-28', 'den': '2026-12-28', 'ly_do': 'việc riêng'})[1]
    t = tin(tn, 'don_cho')
    kt('trưởng phòng và nhân sự được báo, người gửi và giám đốc thì không', len(t) == 1 and len(tin(hr, 'don_cho')) == 1 and not tin(a) and not tin(gd, 'don_cho'), t)
    kt('tin không kèm lý do riêng', 'việc riêng' not in str(t))
    d2 = b.post(T + 'ns/don/gui', {'loai': 'phep', 'tu': '2026-12-29', 'den': '2026-12-29'})[1]
    t = tin(tn, 'don_cho')
    kt('lọc Cần làm chỉ có tin gấp và cần làm chưa đọc, khớp số trên chuông', all(i['muc'] != 'biet' and not i['doc'] for i in tin(tn, loc='lam')) and len(tin(tn, loc='lam')) == tn.get(T + 'tb/dem')[1]['lam'] >= 1)
    kt('hai đơn gộp một dòng', len(t) == 1 and t[0]['tieu'] == '2 đơn từ chờ bạn duyệt', t)
    tn.post(T + 'ns/don/duyet', {'ids': [d1['id']], 'dong_y': True})
    kt('còn một đơn thì tin nhắc vẫn còn', len(tin(tn, 'don_cho')) == 1)
    kt('người gửi biết đã duyệt', [i['tieu'] for i in tin(a, 'don_kq')] == ['Đơn Nghỉ phép năm đã được duyệt'], tin(a))
    tn.post(T + 'ns/don/duyet', {'ids': [d2['id']], 'dong_y': False, 'tra_loi': 'Hôm đó thiếu người'})
    kt('xử lý hết thì tin nhắc tự hết ở mọi người duyệt', not tin(tn, 'don_cho') and not tin(hr, 'don_cho'))
    kt('từ chối kèm lời nhắn', 'thiếu người' in str(tin(b, 'don_kq')))
    hr.post(T + 'ns/don/rut', {'id': d1['id'], 'ly_do': 'Đổi lịch'})
    kt('hủy đơn đã duyệt cũng báo', len(tin(a, 'don_kq')) == 2)
    # ---------- Đọc, quyền ----------
    i = tin(a)[0]['id']
    b.post(T + 'tb/doc', {'id': i})
    kt('không đánh dấu được tin của người khác', len(tin(a)) == 2)
    kt('đọc một tin', a.post(T + 'tb/doc', {'id': i})[1]['chua'] == 1)
    kt('đọc hết', a.post(T + 'tb/doc', {'het': True})[1]['chua'] == 0 and len(tin(a, loc='tat')) == 2)
    kt('chưa đăng nhập thì không xem được', Nguoi(m.cong).get(T + 'tb')[0] == 401 and Nguoi(m.cong).get(T + 'tb/dem')[0] == 401)
    for d in ('cai-dat-ht', 'tb/luat', 'phien?het=1'):
        kt('chỉ Chủ hệ thống xem ' + d, [u.get(T + d)[0] for u in (chu, hr, gd, a)] == [200, 403, 403, 403])
    kt('nhân viên không gửi được', a.get(T + 'gui-tb')[0] == 403 and a.post(T + 'gui-tb', {'pham_vi': 'cong-ty', 'tieu': 'Thử thôi'})[0] == 403)
    kt('chỉ Chủ đổi được cài đặt, luật', hr.post(T + 'cai-dat-ht', {'khoa': 'mk', 'gia_tri': 12})[0] == 403 and hr.post(T + 'tb/luat', {'loai': 'don_kq', 'bat': False})[0] == 403)
    kt('màn theo vai', [('cai-dat-ht' in q, 'gui-tb' in q, 'thong-bao' in q) for q in (u.get(T + 'toi')[1]['user']['quyen'] for u in (chu, hr, a))] == [(True, True, True), (False, True, True), (False, False, True)])
    # ---------- Cách nhận, luật chung ----------
    k = {i['loai']: i for i in a.get(T + 'tb/cach')[1]['ds']}
    kt('chỉ bày loại có thể tới mình', set(k) == {'viec_moi', 'viec_han', 'viec_kq', 'viec_cham', 'hoi_dap', 'mt_ra', 'mt_tin', 'nhac_ten', 'viec_chat', 'yc_kq', 'ban_len', 'nhac_ca', 'diem_danh', 'khong_dung', 'don_kq', 'noi_chuyen', 'diem', 'phieu_luong', 'cong_ty', 'may_la'}, list(k))
    kt('không có hồ sơ thì ít loại hơn', {i['loai'] for i in la.get(T + 'tb/cach')[1]['ds']} == {'viec_moi', 'viec_han', 'viec_kq', 'viec_cham', 'hoi_dap', 'mt_ra', 'mt_tin', 'nhac_ten', 'viec_chat', 'yc_kq', 'ban_len', 'cong_ty', 'may_la'})
    kt('không tắt được loại bắt buộc', a.post(T + 'tb/cach', {'loai': 'may_la', 'bat': False})[0] == 400 and a.post(T + 'tb/cach', {'loai': 'cong_ty', 'bat': False})[0] == 400)
    kt('loại bậy bị từ chối', a.post(T + 'tb/cach', {'loai': ['x'], 'bat': False})[0] == 400 and chu.post(T + 'tb/luat', {'loai': {}, 'bat': False})[0] == 400)
    a.post(T + 'tb/cach', {'loai': 'don_kq', 'bat': False})

    def don_moi(ngay):
        i = a.post(T + 'ns/don/gui', {'loai': 'phep', 'tu': ngay, 'den': ngay})[1]['id']
        tn.post(T + 'ns/don/duyet', {'ids': [i], 'dong_y': True})
    don_moi('2027-01-05')
    kt('tự tắt thì không nhận', not tin(a, 'don_kq'))
    chu.post(T + 'tb/luat', {'loai': 'don_kq', 'bat_buoc': True, 'muc': 'lam'})
    don_moi('2027-01-06')
    kt('Chủ đặt bắt buộc thì vẫn nhận, đúng mức mới', [i['muc'] for i in tin(a, 'don_kq')] == ['lam'], tin(a))
    chu.post(T + 'tb/luat', {'loai': 'don_kq', 'bat': False})
    don_moi('2027-01-07')
    kt('Chủ tắt cả công ty', len(tin(a, 'don_kq')) == 1 and 'don_kq' not in str(a.get(T + 'tb/cach')[1]))
    # Đổi cả nhóm một lần: loại hệ thống giữ nguyên bật, danh sách bậy bị từ chối, người thường không đổi được
    luat = lambda: {i['loai']: i for i in chu.get(T + 'tb/luat')[1]['ds']}
    r = chu.post(T + 'tb/luat', {'ds': ['don_kq', 'phieu_luong', 'he_thong'], 'bat': False})
    kt('tắt cả nhóm, loại hệ thống vẫn bật', r[0] == 200 and [luat()[k]['bat'] for k in ('don_kq', 'phieu_luong', 'he_thong')] == [False, False, True], r)
    chu.post(T + 'tb/luat', {'ds': ['phieu_luong', 'don_cho'], 'muc': 'gap'})
    kt('đổi mức cả nhóm, giữ bật tắt', [(luat()[k]['muc'], luat()[k]['bat']) for k in ('phieu_luong', 'don_cho')] == [('gap', False), ('gap', True)], luat()['phieu_luong'])
    kt('danh sách bậy bị từ chối', all(chu.post(T + 'tb/luat', t)[0] == 400 for t in ({'ds': []}, {'ds': 'don_kq', 'bat': True}, {'ds': [{}], 'bat': True}, {'ds': ['la'], 'bat': True}, {'ds': ['don_kq']}, {'ds': ['don_kq'], 'bat': 1}, {'ds': ['don_kq'], 'muc': 'x'}, {'ds': ['don_kq'], 'bat': True, 'muc': 'gap'})))
    kt('người thường không đổi được cả nhóm', hr.post(T + 'tb/luat', {'ds': ['don_kq'], 'bat': True})[0] == 403)
    chu.post(T + 'tb/luat', {'ds': ['phieu_luong', 'don_cho'], 'muc': 'lam'}); chu.post(T + 'tb/luat', {'ds': ['phieu_luong'], 'bat': True})
    kt('không tắt được loại hệ thống', chu.post(T + 'tb/luat', {'loai': 'he_thong', 'bat': False})[0] == 400 and chu.post(T + 'tb/luat', {'loai': 'he_thong', 'muc': 'x'})[0] == 400)
    # ---------- Nhắc giờ làm ----------
    m.gio('2026-12-22T08:30:00')
    time.sleep(2.5)
    kt('8:30 chưa bấm Bắt đầu: không đẩy tin cho ai (từ 02/01/2027 nhắc nhẹ trên màn)', not any(tin(u, 'nhac_ca', 'tat') for u in (c, tn, chu)))
    c.post(T + 'ns/cong/cham', {'loai': 'vao', 'may': 'pc'})
    m.gio('2026-12-22T17:40:00')
    time.sleep(2.5)
    kt('mới quá giờ tan 10 phút thì chưa nhắc', not tin(c, 'nhac_ca'))
    m.gio('2026-12-22T17:46:00')
    kt('quá 15 phút thì nhắc Kết thúc', 'Kết thúc' in str(doi(lambda: tin(c, 'nhac_ca'))))
    time.sleep(2.5)
    kt('không nhắc lại trong ngày, người không phải chấm công không nhắc', len(tin(c, 'nhac_ca', 'tat')) == 1 and not tin(chu, 'nhac_ca', 'tat'))
    m.gio('2026-12-27T09:00:00')  # Chủ nhật
    time.sleep(2.5)
    kt('ngày nghỉ không nhắc', not tin(tn, 'nhac_ca', 'tat') and len(tin(c, 'nhac_ca', 'tat')) == 1)
    m.gio('2026-12-22T09:00:00')
    # ---------- Gửi thông báo ----------
    s = hr.get(T + 'gui-tb')[1]
    phong = next(p for p in s['chon']['phong'] if p['ten'] == 'Sale')
    kt('biết mỗi phòng có mấy người', len(phong['ai']) == 3, phong)
    kt('gửi theo phòng', hr.post(T + 'gui-tb', {'pham_vi': 'phong', 'chon': [phong['id']], 'tieu': 'Họp Sale 14:00', 'xac_nhan': True})[1]['nguoi'] == 3 and len(tin(a, 'cong_ty')) == 1 and not tin(c, 'cong_ty'))
    kt('bấm đúp chỉ gửi một', hr.post(T + 'gui-tb', {'pham_vi': 'phong', 'chon': [phong['id']], 'tieu': 'Họp Sale 14:00', 'xac_nhan': True})[0] == 409)
    i = tin(a, 'cong_ty')[0]['id']
    a.post(T + 'tb/doc', {'het': True})
    a.post(T + 'tb/doc', {'id': i})
    kt('tin cần xác nhận không tự thành đã đọc', len(tin(a, 'cong_ty')) == 1)
    a.post(T + 'tb/doc', {'id': i, 'xac_nhan': True})
    g = hr.get(T + 'gui-tb')[1]['ds'][0]
    kt('đếm người đã đọc', (g['da_doc'], g['tong'], g['cho']) == (1, 3, 'Phòng Sale'), g)
    ai = hr.get(T + f"gui-tb/ai?id={g['id']}")[1]['ds']
    kt('biết ai chưa đọc', [bool(i['doc']) for i in ai] == [False, False, True], ai)
    kt('nhắc người chưa đọc, không nhắc dồn', hr.post(T + 'gui-tb/nhac', {'id': g['id']})[1] == {'nguoi': 2} and hr.post(T + 'gui-tb/nhac', {'id': g['id']})[0] == 400)
    kt('người gửi khác không xem được', gd.get(T + f"gui-tb/ai?id={g['id']}")[0] == 404 and gd.get(T + 'gui-tb')[1]['tong'] == 0 and chu.get(T + 'gui-tb')[1]['tong'] == 1)
    kt('gửi thử chỉ mình nhận', hr.post(T + 'gui-tb', {'tieu': 'Thử', 'thu': True})[0] == 200 and len(tin(hr, 'cong_ty')) == 1 and hr.get(T + 'gui-tb')[1]['tong'] == 1)
    for link in ('javascript:alert(1)', '//xau.vn', 'http://a b', '/\\xau.vn'):
        kt('chặn link lạ ' + link, hr.post(T + 'gui-tb', {'pham_vi': 'cong-ty', 'tieu': 'Có link', 'link': link})[0] == 400)
    kt('nơi nhận trống', hr.post(T + 'gui-tb', {'pham_vi': 'nguoi', 'chon': [], 'tieu': 'Không ai'})[0] == 400 and hr.post(T + 'gui-tb', {'pham_vi': 'nguoi', 'chon': [[1]], 'tieu': 'Bậy bạ'})[0] == 400)
    kt('giờ hẹn đã qua', hr.post(T + 'gui-tb', {'pham_vi': 'cong-ty', 'tieu': 'Hẹn lùi', 'hen': '2020-01-01T08:00'})[0] == 400)
    mai = (dt.datetime.now() + dt.timedelta(days=1)).strftime('%Y-%m-%dT08:00')
    hr.post(T + 'gui-tb', {'pham_vi': 'cong-ty', 'tieu': 'Hẹn một', 'hen': mai})
    hr.post(T + 'gui-tb', {'pham_vi': 'cong-ty', 'tieu': 'Hẹn hai', 'hen': mai})
    h = {i['tieu']: i['id'] for i in hr.get(T + 'gui-tb')[1]['ds']}
    kt('hẹn giờ thì chưa ai nhận', 'Hẹn' not in str(tin(c)))
    kt('hủy hẹn', hr.post(T + 'gui-tb/huy', {'id': h['Hẹn hai']})[0] == 200)
    sql("UPDATE tb_ban_tin SET hen='2026-01-01T08:00' WHERE tieu LIKE 'Hẹn%'")
    kt('tới giờ thì gửi, đã hủy thì thôi', doi(lambda: 'Hẹn một' in str(tin(c))) and 'Hẹn hai' not in str(tin(c)))
    time.sleep(2.2)
    kt('không gửi đôi, người gửi không tự nhận', len([i for i in tin(c) if i['tieu'] == 'Hẹn một']) == 1 and 'Hẹn một' not in str(tin(hr)))
    kt('đã gửi thì không hủy được', hr.post(T + 'gui-tb/huy', {'id': h['Hẹn một']})[0] == 409)
    # ---------- Máy lạ, máy đang vào ----------
    kt('vào từ chính máy chủ thì không báo', not tin(b, 'may_la'))
    cai = chu.get(T + 'cai-dat-ht')[1]
    kt('cài đặt mặc định như cũ', (cai['phien_gio'], cai['phien_ngay'], cai['mk'], cai['nhac_dd_bat'], cai['nhac_dd_phut'], cai['chi_vp']) == (12, 7, 8, True, 20, False), cai)
    b2 = m.nguoi('b')
    p = b2.get(T + 'phien')[1]['ds']
    kt('thấy hai máy của mình, biết máy nào là máy này', len(p) == 2 and [i['nay'] for i in p].count(True) == 1 and {i['ten'] for i in p} == {'Người b'}, p)
    cu = next(i['id'] for i in p if not i['nay'])
    kt('người khác không đăng xuất hộ được', a.post(T + 'phien/ra', {'id': cu})[0] == 404 and b.get(T + 'toi')[1]['user'])
    kt('đăng xuất máy kia', b2.post(T + 'phien/ra', {'id': cu})[0] == 200 and not b.get(T + 'toi')[1]['user'] and b2.get(T + 'toi')[1]['user'])
    kt('không tự đăng xuất máy này', b2.post(T + 'phien/ra', {'khac': True})[0] == 404)
    xa = next(i for i in chu.get(T + 'phien?het=1')[1]['ds'] if i['ten'] == 'Người la')
    kt('Chủ đăng xuất được máy của người khác', chu.post(T + 'phien/ra', {'id': xa['id']})[0] == 200 and not la.get(T + 'toi')[1]['user'])
    kt('mã phiên không lộ', all(len(i['id']) == 20 for i in p))
    # ---------- Cài đặt bảo mật ----------
    kt('mức ngoài danh sách bị từ chối', all(chu.post(T + 'cai-dat-ht', {'khoa': k, 'gia_tri': v})[0] == 400 for k, v in (('mk', 4), ('phien_gio', 999), ('phien_ngay', True), ('luat', {}), ('mk', '8'), ('ten_cty', ''), ([], 1))))
    chu.post(T + 'cai-dat-ht', {'khoa': 'phien_gio', 'gia_tri': 4})
    han = sql('SELECT max(het_han) FROM phien')[0][0]
    kt('rút còn 4 giờ áp dụng ngay cho người đang vào', dt.datetime.fromisoformat(han) <= dt.datetime.now() + dt.timedelta(hours=4, seconds=5), han)
    m.nguoi('c')
    chu.post(T + 'cai-dat-ht', {'khoa': 'mk', 'gia_tri': 12})
    kt('mật khẩu tối thiểu mới', c.post(T + 'doi-mk', {'cu': m.mk, 'moi': 'x' * 11})[0] == 400 and c.get(T + 'toi')[1]['user']['mk_it'] == 12)
    chu.post(T + 'cai-dat-ht', {'khoa': 'ten_cty', 'gia_tri': 'Công ty Mẫu'})
    kt('tên công ty hiện ở trang đăng nhập', Nguoi(m.cong).get(T + 'toi')[1]['cong_ty'] == 'Công ty Mẫu')
    nk = str(chu.get(T + 'nhat-ky?q=C%C3%A0i+%C4%91%E1%BA%B7t+h%E1%BB%87+th%E1%BB%91ng&moi=100')[1])
    kt('Nhật ký ghi ai đổi gì', '12 thành 4 giờ' in nk and '8 thành 12 ký tự' in nk and 'Tên công ty' in nk, nk)
    # ---------- Máy lạ: thử thẳng hàm vì bài kiểm luôn vào từ máy chủ ----------
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    os.environ['HP_DU_LIEU'] = m.tam
    from trung_tam import nen, suc_khoe, tai_khoan, thong_bao  # noqa: E402

    def vao(uid, ip, may=''):
        x = nen.Ctx(None, {}, {}, b'', ip)
        x.dau_may, x.may = may, nen.ten_may('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36')
        kq = tai_khoan._may_la(x, uid)
        tai_khoan.tao_phien(x, uid)
        return kq, x.dat_may, x.may
    uid = sql("SELECT id FROM tai_khoan WHERE ten='Người c'")[0][0]
    l1, may, ten = vao(uid, '203.0.113.5')
    kt('máy mới ở mạng mới là máy lạ', l1 and ten == 'Chrome trên Windows', ten)
    kt('cùng máy, đổi mạng thì không báo', not vao(uid, '198.51.100.7', may)[0])
    kt('cùng mạng cũ, trình duyệt mới thì không báo', not vao(uid, '203.0.113.5')[0])
    kt('máy của người này không làm quen cho người khác', vao(sql("SELECT id FROM tai_khoan WHERE ten='Người a'")[0][0], '198.51.100.9', may)[0])
    sql("DELETE FROM dia_chi_quen WHERE tai_khoan_id=?", uid)
    kt('đăng nhập lần đầu không tính là lạ', not vao(uid, '192.0.2.1')[0])
    # ---------- Hệ thống ----------
    s = suc_khoe.mo()
    from trung_tam import giam_sat as gs  # noqa: E402
    suc_khoe.luu_kiem(s, 'du_lieu', {'trung-tam': {'chinh': 'ok', 'sao': 'hỏng', 'sao_luc': '', 'mb': 1}})
    may = {'cpu': 20, 'ram': 30, 'dia': 95, 'them': {'dia_con': 1.5, 'inode': 5}}
    xau, chua = gs.xet(s, may)
    kt('thấy ổ gần đầy và bản sao hỏng', {'dia', 'hong-trung-tam'} <= xau.keys() and xau['dia'][0] == 'nguy' and '1,5 GB' in xau['dia'][2], xau)
    xau = {k: xau[k] for k in ('dia', 'hong-trung-tam')}
    sql('DELETE FROM tb_tin')
    tin_ht = lambda k='': sql("SELECT tieu FROM tb_tin WHERE loai='he_thong' AND tieu LIKE ?", f'%{k}%')
    cb = lambda k: s.execute('SELECT * FROM canh_bao WHERE khoa=? ORDER BY id DESC', (k,)).fetchall()
    gs.soat(s, xau)
    kt('phút đầu thấy thì chưa báo', not tin_ht() and not cb('dia'))
    for _ in range(4):
        gs.soat(s, xau)
    kt('thấy liền hai phút thì mở cảnh báo, kêu chuông Chủ đúng một lần', len(tin_ht('Ổ đĩa')) == len(tin_ht('bản sao')) == 1 and len(cb('dia')) == 1 and cb('dia')[0]['muc'] == 'nguy', tin_ht())
    for _ in range(2):
        gs.soat(s, {})
    kt('ổn hai phút thì chưa đóng', not cb('dia')[0]['dong'])
    gs.soat(s, {}, {'dia'})
    kt('chưa đo được thì không coi là đã ổn', not cb('dia')[0]['dong'] and cb('hong-trung-tam')[0]['dong'])
    gs.soat(s, {})
    kt('ổn ba phút thì tự đóng và báo đã ổn', cb('dia')[0]['dong'] and len(tin_ht('Đã ổn lại: Ổ đĩa')) == 1, tin_ht())
    for _ in range(3):
        gs.soat(s, {'dia': xau['dia']})
    kt('bị lại trong 30 phút thì mở lại cảnh báo cũ, không kêu thêm', len(cb('dia')) == 1 and not cb('dia')[0]['dong'] and len(tin_ht('Ổ đĩa')) == 2, tin_ht())
    cpu = lambda n: gs.soat(s, {k: v for k, v in gs.xet(s, {**may, 'dia': 10, 'cpu': n})[0].items() if k == 'cpu'})
    for _ in range(4):
        cpu(95)
    kt('CPU cao bốn phút thì chưa báo', not cb('cpu'))
    cpu(80)
    kt('CPU cao năm phút nhưng chưa nguy đủ lâu: mức nên xem, không kêu chuông', cb('cpu')[0]['muc'] == 'canh' and not tin_ht('CPU'), [dict(r) for r in cb('cpu')])
    for _ in range(5):
        cpu(95)
    kt('nguy đủ năm phút thì nâng mức và kêu chuông', cb('cpu')[0]['muc'] == 'nguy' and len(tin_ht('CPU')) == 1, tin_ht())
    i = cb('cpu')[0]['id']
    kt('nhận xử lý ghi tên, ghi chú', chu.post(T + 'suc-khoe/nhan', {'id': i, 'ghi': 'Đang xem'})[0] == 200 and (cb('cpu')[0]['nhan'], cb('cpu')[0]['ghi']) == ('Người chu', 'Đang xem'), dict(cb('cpu')[0]))
    # ---------- Thời gian web chạy, gộp số cũ ----------
    import datetime as dt
    luc = lambda h: (dt.datetime.now() - dt.timedelta(hours=h)).isoformat(timespec='seconds')
    s.execute("INSERT OR REPLACE INTO kiem VALUES('bat_dau_do',?,'{}')", (luc(100),))
    s.execute('DELETE FROM sap')
    gs._ghi_sap(s, luc(10), luc(9.5), 'thử')
    gs._ghi_sap(s, luc(9.5), luc(9), 'thử')
    c100 = gs.thoi_gian_chay(s, 30)
    kt('dừng một giờ trong 100 giờ là chạy 99%, lần liền nhau tính một', abs(c100['pt'] - 99) < .05 and c100['lan'] == 1 and c100['phut'] == 60, c100)
    s.execute('DELETE FROM may')
    cu = (dt.datetime.now() - dt.timedelta(days=9)).strftime('%Y-%m-%dT%H')
    s.executemany('INSERT INTO may VALUES(?,?,1,1,0,\'{}\')', [(f'{cu}:{p:02}', p) for p in range(60)] + [(nen.bay_gio()[:16], 7)])
    gs.don(s)
    gs.don(s)
    kt('số từng phút quá 7 ngày gộp thành một dòng mỗi giờ', [tuple(r) for r in s.execute('SELECT luc,cpu FROM may ORDER BY luc')] == [(cu + ':00', 29.5), (nen.bay_gio()[:16], 7)], [tuple(r) for r in s.execute('SELECT luc,cpu FROM may LIMIT 5')])
    gs.soi_ma()
    kt('mã không đổi thì không báo', not gs._ma_sai and len(gs._ma_dau) > 100)
    gs._ma_dau['chay.py'] = 'x'
    gs.soi_ma()
    kt('mã bị sửa thì thấy ngay', gs._ma_sai == ['chay.py'] and gs.xet(s, may)[0]['ma'][0] == 'nguy')
    g_khoa = os.path.join(gs.nen.DU_LIEU, 'thu-khoa')
    os.makedirs(g_khoa)
    t_khoa = os.path.join(g_khoa, 'bi-mat.json')
    def _dat_khoa(chu, quyen=0o600):
        with open(t_khoa, 'w') as f:
            f.write(chu)
        os.chmod(t_khoa, quyen)
        return [r for r in gs.soi_khoa() if r[0] == 'thu-khoa']
    kt('tệp khóa lành thì không báo', _dat_khoa('{"x": "KHOA-BIA-12345"}') == [])
    kt('tệp khóa hỏng thì báo, không lộ nội dung', [r[2] for r in _dat_khoa('KHOA-BIA-12345')] == ['nội dung hỏng'] and 'KHOA-BIA' not in str(gs.xet(s, may)[0]) and gs.xet(s, may)[0]['khoa-thu-khoa-bi-mat.json'][0] == 'nguy')
    kt('tệp khóa hở quyền đọc thì báo', os.name == 'nt' or 'đọc được' in _dat_khoa('{}', 0o644)[0][2])
    os.remove(t_khoa)
    os.rmdir(g_khoa)
    s.close()
    sql("INSERT INTO tb_tin(tai_khoan_id,loai,muc,tieu,luc) VALUES(?,'don_kq','biet','cũ','2020-01-01T00:00:00')", uid)
    thong_bao._don()
    kt('dọn tin quá hạn giữ', not sql("SELECT 1 FROM tb_tin WHERE tieu='cũ'"))
    kt('hỏng cũng không ném lỗi ra ngoài', thong_bao.bao('khong-co', [1], 'x') == 0)
    # ---------- Tin từ dự án ----------
    b = b2  # máy đầu của b, của la đã bị đăng xuất ở trên
    kt('đổi giờ tóm tắt, tắt được, giờ lạ bị từ chối', chu.post(T + 'cai-dat-ht', {'khoa': 'tom_tat', 'gia_tri': 0})[0] == 200 and chu.post(T + 'cai-dat-ht', {'khoa': 'tom_tat', 'gia_tri': 5})[0] == 400)
    kt('nhật ký ghi tắt tóm tắt', 'Tóm tắt buổi sáng: tắt' in str(chu.get(T + 'nhat-ky?moi=100')[1]))
    from trung_tam import tin_du_an as D  # noqa: E402
    sql("INSERT INTO du_an(ma,ten) VALUES('thu','Dự án Thử'),('hai','Dự án Hai')")
    da = dict(sql('SELECT ma,id FROM du_an'))
    tk = {u: sql('SELECT id FROM tai_khoan WHERE ten=?', f'Người {u}')[0][0] for u in ('a', 'b')}
    sql('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,?,11),(?,?,12)', tk['a'], da['thu'], tk['b'], da['thu'])
    sql('DELETE FROM tb_tin')

    def nhan(*tin_, su_kien=(), hong=(), dau=()):
        D.nhan('thu', 'Dự án Thử', {'moc': {'nk': 1}, 'hong': list(hong), 'tin': list(tin_), 'su_kien': list(su_kien), 'dau_ngay': list(dau),
                                    'nhan': {'khach_moi': [11], 'don_vuong': [11, 12], 'tom_tat': [12], 'la_lam': [11]}})
    v = lambda ids, ai=(11,), nghi=0, **k: {'khoa': 'v', 'loai': 'don_vuong', 'ai': list(ai), 'ids': ids, 'tieu': f'{len(ids)} đơn vướng', 'nd': '', 'duong': '#pos-hoan', 'nut': 'Xem', 'nghi': nghi, 'chu': False, **k}
    nhan(v(['1', '2']))
    t = tin(a, 'don_vuong')
    kt('việc mở lên chuông, mở đúng dự án', len(t) == 1 and t[0]['duong'] == '/thu/#pos-hoan' and t[0]['noi'] == 'Dự án Thử' and not tin(b, 'don_vuong'), t)
    nhan(v(['1', '2']))
    nhan(v(['1', '2', '3']))
    kt('hỏi lại không thêm dòng, có việc mới thì sửa đúng dòng đó', [i['tieu'] for i in tin(a, 'don_vuong')] == ['3 đơn vướng'])
    a.post(T + 'tb/doc', {'het': True})
    nhan(v(['1', '3']))
    kt('đọc rồi, chỉ bớt việc thì không báo lại', not tin(a, 'don_vuong'))
    nhan(v(['1', '3', '4'], nghi=60))
    kt('việc mới nhưng chưa hết giờ nghỉ thì chờ', not tin(a, 'don_vuong'))
    nhan(v(['1', '3', '4']))
    kt('hết giờ nghỉ thì báo, không sót', len(tin(a, 'don_vuong')) == 1)
    nhan(hong=['don_vuong'])
    kt('dự án tính lỗi thì giữ tin cũ', len(tin(a, 'don_vuong')) == 1)
    nhan()
    kt('hết việc thì tin tự hết', not tin(a, 'don_vuong') and not sql('SELECT 1 FROM tb_theo'))
    nhan(v(['1'], chu=True), {**v(['1']), 'khoa': 'x', 'loai': 'loai-moi-chua-biet'})
    kt('gửi kèm Chủ hệ thống, loại lạ bỏ qua', len(tin(chu, 'don_vuong')) == 1 and len([i for i in tin(a) if i['loai'] != 'nhac_ca']) == 1)  # vòng nền nhắc chấm công lại ngay sau khi xóa hết tin
    nhan(v(['1'], duong='https://xau.vn'))
    kt('dự án không đưa được link ra ngoài', tin(a, 'don_vuong')[0]['duong'] == '')
    kh = lambda n: {'loai': 'khach_moi', 'ai': [11], 'n': n, 'nhieu': 'Bạn được chia {n} khách mới', 'nd': '', 'duong': '#khach', 'nut': 'Xem khách'}
    nhan(su_kien=[kh(4)])
    nhan(su_kien=[kh(2)])
    kt('chia hai lượt sát nhau cộng thành một dòng', [i['tieu'] for i in tin(a, 'khach_moi')] == ['Bạn được chia 6 khách mới'], tin(a))
    td = lambda i: {'loai': 'khach_moi', 'ai': [11], 'n': 1, 'nhieu': '{n} trao đổi mới: Viết bài giới thiệu thiết bị nâng hạ cho nhà máy tại khu công nghiệp ' + str(i), 'gop': f'trao-doi-{i}', 'nd': '', 'duong': f'#ke-hoach?hm={i}', 'nut': 'Xem'}
    a.post(T + 'tb/doc', {'het': True})
    nhan(su_kien=[td(1), td(2)])
    nhan(su_kien=[td(2)])
    kt('tin có khóa gộp riêng: tên giống nhau ở đầu vẫn là hai dòng, mỗi dòng mở đúng việc', sorted((i['duong'][-4:], i['tieu'][:2]) for i in tin(a, 'khach_moi')) == [('hm=1', '1 '), ('hm=2', '2 ')], tin(a))
    a.post(T + 'tb/doc', {'het': True})
    nhan(su_kien=[kh(1)])
    cach = lambda u: (lambda r: ({i['loai'] for i in r['ds']}, {d['ma']: {i['loai']: i['bat'] for i in d['ds']} for d in r['du_an']}))(u.get(T + 'tb/cach')[1])  # noqa: E731
    k, k_da = cach(a)
    kt('tin dự án nằm riêng ở từng dự án', k_da == {'thu': {'khach_moi': True, 'don_vuong': True, 'ban_len': True}} and not {'khach_moi', 'don_vuong'} & k, (k, k_da))
    k |= set(k_da['thu'])
    kt('Cách nhận chỉ thêm loại dự án có thể gửi mình', {'khach_moi', 'don_vuong', 'nhac_ca'} <= k and not {'tom_tat', 'camp', 'pos_dung', 'la_lam'} & k, k)
    a.post(T + 'tb/cach', {'loai': 'khach_moi', 'bat': False})
    a.post(T + 'tb/doc', {'het': True})
    nhan(su_kien=[kh(1)])
    kt('tắt loại nào thì thôi nhận loại đó', not tin(a, 'khach_moi'))
    dn = {'loai': 'toi_gio', 'ai': [11], 'tieu': 'Hôm nay bạn có 3 việc', 'nd': '', 'duong': '#viec', 'nut': 'Mở việc'}
    cu_ = D.di_lam
    D.di_lam = lambda *_: False
    nhan(dau=[dn])
    kt('ngày nghỉ không nhắc việc', not tin(a, 'toi_gio'))
    D.di_lam = lambda *_: True
    nhan(dau=[dn])
    nhan(dau=[dn])
    kt('nhắc đầu ngày đúng một lần', len(tin(a, 'toi_gio', 'tat')) == 1)
    D.di_lam = cu_
    sql('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=?', tk['a'])
    nhan(v(['1', '9']))
    kt('rút khỏi dự án thì hết tin của dự án', not tin(a, 'don_vuong'))
    # Tóm tắt: thứ Hai 28/12 gộp từ ngày làm gần nhất; so với đúng các ngày đó tuần trước
    kt('biết ngày nghỉ', D.di_lam('2026-12-28') and not D.di_lam('2026-12-27'))
    tu = next(i for i in ('2026-12-26', '2026-12-25') if D.di_lam(i))
    for ma, ngay, khoa, so in (('thu', tu, 'doanh_so', 2000000), ('thu', '2026-12-27', 'doanh_so', 1000000), ('thu', tu, 'don_moi', 5), ('thu', tu, 'don_hoan', 2), ('hai', tu, 'doanh_so', 500000),
                               ('thu', D._ngay(tu, -7), 'doanh_so', 2000000), ('thu', D._ngay(tu, -1), 'doanh_so', 99000000)):
        sql("INSERT OR REPLACE INTO so_ngay VALUES(?,?,?,?,'')", da[ma], ngay, khoa, so)
    for ma, nay_ in (('thu', '{"qua_han":7,"su_co_mo":0}'), ('hai', '{}')):  # hai dự án đã gom sáng 28/12, từ đó tới 30/12 chưa gom được lần nào
        sql("INSERT OR REPLACE INTO so_nay(du_an_id,nay,khoa,luc) VALUES(?,?,?,'2026-12-28T06:00:00')", da[ma], nay_, '["doanh_so","don_moi","khach_moi","don_hoan"]')
    gd_id = sql("SELECT id FROM tai_khoan WHERE vai_he_thong='lanh_dao'")[0][0]
    D.tom_tat('2026-12-28')
    kt('Giám đốc chưa tham gia dự án nào thì không nhận số (YC-207)', not tin(gd, 'tom_tat') and len(tin(chu, 'tom_tat')) == 1)
    sql("DELETE FROM tb_tin WHERE loai='tom_tat'")
    sql('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,?,31)', gd_id, da['thu'])
    D.tom_tat('2026-12-28')
    D.tom_tat('2026-12-28')
    t, c_ = tin(b, 'tom_tat'), tin(chu, 'tom_tat')
    kt('quản lý dự án nhận số dự án mình, một lần', len(t) == 1 and '3.000.000đ' in t[0]['tieu'] and 'tăng 50%' in t[0]['nd'] and '7 việc quá hạn' in t[0]['nd'] and 'sự cố' not in t[0]['nd'], t)
    kt('YC-205: tin sáng nói rõ là đơn lên hôm đó đã hủy hoặc hoàn', '5 đơn' in t[0]['nd'] and '2 đơn khác lên' in t[0]['nd'] and 'tới hôm qua đã hủy hoặc hoàn' in t[0]['nd'] and '2 đơn khác đã hủy hoặc hoàn' in c_[0]['nd'], (t, c_))
    kt('tin gộp nhiều ngày thì mở màn đúng các ngày đó', t[0]['duong'] == f'/thu/#dashboard?ky=chon&tu={tu}&den=2026-12-27' and c_[0]['duong'] == f'tong-quan?ky=chon&tu={tu}&den=2026-12-27', (t[0]['duong'], c_[0]['duong']))
    kt('Chủ nhận một tin gộp mọi dự án', len(c_) == 1 and '3.500.000đ' in c_[0]['tieu'] and 'Dự án Hai: 500.000đ' in c_[0]['nd'], c_)
    g_ = tin(gd, 'tom_tat')
    kt('Giám đốc nhận một tin, chỉ cộng dự án mình tham gia', len(g_) == 1 and '3.000.000đ' in g_[0]['tieu'] and 'Dự án Thử' in g_[0]['nd'] and 'Dự án Hai' not in str(g_[0]) and '1 dự án' in g_[0]['nd'], g_)
    that_, D.du_an.loai = D.du_an.loai, lambda ma: 'dich_vu' if ma == 'thu' else 'ban_le'
    sql("UPDATE so_nay SET nay=json_set(nay,'$.dich_vu',json('{\"tong\":5,\"xong\":2}')) WHERE du_an_id=?", da['thu'])
    sql("DELETE FROM tb_tin WHERE loai='tom_tat' AND tai_khoan_id=?", gd_id)
    D.tom_tat('2026-12-28')
    g_ = tin(gd, 'tom_tat')
    D.du_an.loai = that_
    sql("UPDATE so_nay SET nay=json_remove(nay,'$.dich_vu') WHERE du_an_id=?", da['thu'])
    kt('Giám đốc chỉ tham gia dự án Dịch vụ thì nhận tiến độ, không có tiền', len(g_) == 1 and g_[0]['tieu'] == 'Tiến độ dự án' and 'xong 2 trên 5 hạng mục' in g_[0]['nd'] and 'đ.' not in g_[0]['nd'] and g_[0]['noi'] == 'Dự án của bạn', g_)
    kt('người khác không nhận số', not tin(a, 'tom_tat') and not tin(hr, 'tom_tat'))
    D.tom_tat('2026-12-30')
    kt('ngày thường chỉ tính hôm qua; chưa gom được hôm qua thì ghi chưa có số, không ghi 0đ', any(i['tieu'] == 'Tóm tắt hôm qua: chưa có số' for i in tin(b, 'tom_tat')) and not any(': 0đ' in i['tieu'] + i['nd'] for i in tin(b, 'tom_tat') + tin(chu, 'tom_tat')), tin(b, 'tom_tat'))

    # ---------- Thông báo theo từng dự án ----------
    sql('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=?', tk['a'])
    sql('DELETE FROM tb_tin')
    sql('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,?,21)', tk['a'], da['hai'])
    sql("INSERT OR REPLACE INTO tb_du_an VALUES('hai','{}',?)", '{"_ql":[22],"don_vuong":[21],"tu_lam":[22]}')
    sql("UPDATE tb_du_an SET nhan=? WHERE ma='thu'", '{"_ql":[12],"don_vuong":[11,12],"khach_moi":[11],"pos_dung":[12],"tom_tat":[12]}')

    def gui(ma):
        thong_bao.cai_dat_ht._kho = None  # máy chủ là tiến trình khác, vừa đổi luật
        return thong_bao.bao('don_vuong', [tk['a']], 'Tin ' + ma, '', f'/{ma}/#don', 'Xem', ma)
    noi = lambda u, q='': [i['noi'] for i in u.get(T + 'tb?moi=100' + q)[1]['ds'] if i['loai'] == 'don_vuong']  # noqa: E731
    kt('tắt ở một dự án thì chỉ dự án đó im', a.post(T + 'tb/cach', {'loai': 'don_vuong', 'bat': False, 'ma': 'thu'})[0] == 200 and gui('thu') == 0 and gui('hai') == 1 and noi(a) == ['hai'])
    kt('Cách nhận ghi đúng từng dự án', [cach(a)[1][i]['don_vuong'] for i in ('thu', 'hai')] == [False, True], cach(a))
    kt('không chỉnh được dự án mình không nhận', a.post(T + 'tb/cach', {'loai': 'tu_lam', 'bat': False, 'ma': 'hai'})[0] == 403 and a.post(T + 'tb/cach', {'loai': 'don_vuong', 'bat': False, 'ma': 'la'})[0] == 403 and c.post(T + 'tb/cach', {'loai': 'don_vuong', 'bat': False, 'ma': 'thu'})[0] == 403 and a.post(T + 'tb/cach', {'loai': 'don_vuong', 'bat': False, 'ma': ['thu']})[0] == 400)
    sql("DELETE FROM tb_tat_da")
    sql("INSERT INTO tb_tat VALUES(?,'don_vuong')", tk['a'])
    kt('người đã tắt từ bản trước vẫn tắt ở mọi dự án', [cach(a)[1][i]['don_vuong'] for i in ('thu', 'hai')] == [False, False] and gui('hai') == 0)
    kt('bật lại một dự án thì dự án kia vẫn tắt', a.post(T + 'tb/cach', {'loai': 'don_vuong', 'bat': True, 'ma': 'hai'})[0] == 200 and [cach(a)[1][i]['don_vuong'] for i in ('thu', 'hai')] == [False, True])
    a.post(T + 'tb/cach', {'loai': 'don_vuong', 'bat': True, 'ma': 'thu'})
    gui('thu')
    r = a.get(T + 'tb?da=')[1]
    kt('lọc theo dự án', noi(a, '&da=thu') == ['thu'] and noi(a, '&da=hai') == ['hai'] and noi(a, '&da=chung') == [] and noi(a, '&da=la') == [] and sorted(d['ma'] for d in r['du_an']) == ['hai', 'thu'], r)
    chua = lambda u: u.get(T + 'tb/dem')[1]['chua']  # noqa: E731
    assert a.post(T + 'tb/cach', {'loai': 'nhac_ca', 'bat': False})[0] == 200  # vòng nền nhắc chấm công xen vào giữa hai lần đếm thì số lệch
    truoc = chua(a)
    sql('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=? AND du_an_id=?', tk['a'], da['hai'])
    kt('rút khỏi dự án thì không thấy, không đếm tin của dự án đó', noi(a) == ['thu'] and chua(a) == truoc - 1 and a.get(T + 'tb/day')[1]['chua'] == truoc - 1 and 'hai' not in cach(a)[1], (noi(a), chua(a), truoc))
    a.post(T + 'tb/cach', {'loai': 'nhac_ca', 'bat': True})
    sql('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=? AND du_an_id=?', tk['a'], da['hai'])
    kt('thêm lại thì thấy lại', sorted(noi(a)) == ['hai', 'thu'])
    # Luật riêng của dự án: b là quản lý của "thu", không phải của "hai"
    dat = lambda u, **k: u.post(T + 'tb/luat-da', {'ma': 'thu', 'loai': 'don_vuong', **k})[0]  # noqa: E731
    kt('chỉ Chủ và quản lý đúng dự án xem, đặt được luật', [u.get(T + 'tb/luat-da?ma=thu')[0] for u in (chu, b, a, gd, hr)] == [200, 200, 403, 403, 403] and [u.get(T + 'tb/luat-da?ma=hai')[0] for u in (chu, b)] == [200, 403] and dat(a, bat=False) == 403 and dat(b, ma='hai', bat=False) == 403 and dat(gd, muc='biet') == 403)
    kt('quản lý tắt ở dự án mình, dự án khác vẫn báo', dat(b, bat=False) == 200 and gui('thu') == 0 and gui('hai') == 1 and 'don_vuong' not in cach(a)[1]['thu'] and 'don_vuong' in cach(a)[1]['hai'])
    sql('DELETE FROM tb_tin')
    kt('đổi mức riêng', dat(b, bat=True, muc='biet') == 200 and gui('thu') == 1 and gui('hai') == 1 and {i['noi']: i['muc'] for i in tin(a, 'don_vuong')} == {'thu': 'biet', 'hai': 'gap'})
    kt('về luật chung', dat(b, bo=True) == 200 and chu.get(T + 'tb/luat-da?ma=thu')[1]['ds'][1]['rieng'] is False)
    kt('loại còn báo cho Chủ thì quản lý không tắt được', dat(b, loai='pos_dung', bat=False) == 403 and dat(chu, loai='pos_dung', muc='lam') == 200 and dat(chu, loai='pos_dung', bo=True) == 200)
    kt('luật bậy', [dat(b, **k) for k in ({}, {'muc': 'la'}, {'bat': 1}, {'loai': 'may_la', 'bat': False}, {'loai': [], 'bat': False})] == [400] * 5)
    chu.post(T + 'tb/luat', {'loai': 'don_vuong', 'bat_buoc': True})
    kt('công ty bắt buộc thì dự án và người nhận không tắt được', dat(b, bat=False) == 400 and a.post(T + 'tb/cach', {'loai': 'don_vuong', 'bat': False, 'ma': 'thu'})[0] == 400)
    chu.post(T + 'tb/luat', {'loai': 'don_vuong', 'bat_buoc': False, 'bat': False})
    kt('công ty tắt thì dự án không bật ngược được', dat(b, bat=True) == 400 and gui('thu') == 0)
    kt('nhật ký ghi ai đổi luật dự án nào', 'ở dự án Dự án Thử' in str(chu.get(T + 'nhat-ky?moi=100')[1]))
