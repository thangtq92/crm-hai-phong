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
    kt('chỉ bày loại có thể tới mình', set(k) == {'nhac_ca', 'don_kq', 'phieu_luong', 'cong_ty', 'may_la'}, list(k))
    kt('không có hồ sơ thì ít loại hơn', {i['loai'] for i in la.get(T + 'tb/cach')[1]['ds']} == {'cong_ty', 'may_la'})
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
    kt('không tắt được loại hệ thống', chu.post(T + 'tb/luat', {'loai': 'he_thong', 'bat': False})[0] == 400 and chu.post(T + 'tb/luat', {'loai': 'he_thong', 'muc': 'x'})[0] == 400)
    # ---------- Nhắc giờ làm ----------
    m.gio('2026-12-22T08:30:00')
    kt('8:30 chưa bấm thì được nhắc', doi(lambda: tin(c, 'nhac_ca')) and len(tin(c, 'nhac_ca')) == 1)
    kt('người không phải chấm công thì không nhắc', not tin(chu, 'nhac_ca'))
    c.post(T + 'ns/cong/cham', {'loai': 'vao', 'may': 'pc'})
    kt('bấm Bắt đầu thì tin tự hết', not tin(c, 'nhac_ca'))
    time.sleep(2.5)
    kt('không nhắc lại trong ngày', len(tin(c, 'nhac_ca', 'tat')) == 1)
    m.gio('2026-12-22T17:40:00')
    time.sleep(2.5)
    kt('mới quá giờ tan 10 phút thì chưa nhắc', not tin(c, 'nhac_ca'))
    m.gio('2026-12-22T17:46:00')
    kt('quá 15 phút thì nhắc Kết thúc', 'Kết thúc' in str(doi(lambda: tin(c, 'nhac_ca'))))
    m.gio('2026-12-27T09:00:00')  # Chủ nhật
    time.sleep(2.5)
    kt('ngày nghỉ không nhắc', not [i for i in tin(tn, 'nhac_ca', 'tat') if 'Bắt đầu' in i['tieu']][1:])
    m.gio('2026-12-22T09:00:00')
    # ---------- Gửi thông báo ----------
    s = hr.get(T + 'gui-tb')[1]
    phong = next(p for p in s['chon']['phong'] if p['ten'] == 'Sale')
    kt('biết mỗi phòng có mấy người', len(phong['ai']) == 3, phong)
    kt('gửi theo phòng', hr.post(T + 'gui-tb', {'pham_vi': 'phong', 'chon': [phong['id']], 'tieu': 'Họp Sale 14:00', 'xac_nhan': True})[1] == {'nguoi': 3} and len(tin(a, 'cong_ty')) == 1 and not tin(c, 'cong_ty'))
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
    kt('cài đặt mặc định như cũ', (cai['phien_gio'], cai['phien_ngay'], cai['mk'], cai['bat_buoc'], cai['chi_vp']) == (12, 7, 8, True, False), cai)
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
    s.execute('DELETE FROM may')
    s.execute("INSERT INTO may VALUES('2026-12-22T08:00',1,1,95,0,'{\"dia_con\":1.5}')")
    suc_khoe.luu_kiem(s, 'du_lieu', {'trung-tam': {'chinh': 'ok', 'sao': 'hỏng', 'sao_luc': '', 'mb': 1}})
    s.close()
    hong = suc_khoe.nguy_cap()
    kt('thấy ổ gần đầy và bản sao hỏng', [i[0] for i in hong] == ['dia', 'hong-trung-tam'] and '1,5 GB' in hong[0][2], hong)
    sql('DELETE FROM tb_tin')
    cu = thong_bao._soi_he_thong(set())
    kt('lần đầu thấy thì chưa báo', not sql("SELECT 1 FROM tb_tin WHERE khoa LIKE 'dia%'"))
    thong_bao._soi_he_thong(cu)
    thong_bao._soi_he_thong(cu)
    ds = sql("SELECT DISTINCT tai_khoan_id,khoa FROM tb_tin WHERE loai='he_thong' AND khoa NOT LIKE 'loi%'")
    kt('thấy lần hai thì báo riêng Chủ, mỗi việc một lần một ngày', len(ds) == 2 and len(sql("SELECT 1 FROM tb_tin WHERE khoa LIKE 'dia%'")) == 1, ds)
    sql("INSERT INTO tb_tin(tai_khoan_id,loai,muc,tieu,luc) VALUES(?,'don_kq','biet','cũ','2020-01-01T00:00:00')", uid)
    thong_bao._don()
    kt('dọn tin quá hạn giữ', not sql("SELECT 1 FROM tb_tin WHERE tieu='cũ'"))
    kt('hỏng cũng không ném lỗi ra ngoài', thong_bao.bao('khong-co', [1], 'x') == 0)
