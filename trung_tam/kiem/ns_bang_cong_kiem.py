"""Bài kiểm mảng 4 (bảng công). Chạy: python -X utf8 -B trung_tam/kiem/ns_bang_cong_kiem.py"""
import datetime as dt
import json
import os
import re
import sqlite3
from urllib.parse import unquote

from ns_bang_cong_doc import cung_luc, doc_xlsx
from ns_chung import May

B = '/tt/api/ns/bang/'


with May(8724) as m:
    v, kt = m.nv, m.kt
    ng = {t: m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'c', 'la')}
    chu, hr, gd, tn, a, c, la = ng.values()
    db = m.db()
    db.isolation_level = None

    def cham(nv, ngay, vao='', ra='', vp=1):
        for loai, h in (('vao', vao), ('ra', ra)):
            if h:
                db.execute("INSERT INTO cham(nv_id,ngay,luc,loai,vp,tao) VALUES(?,?,?,?,?,?)", (v[nv], ngay, f'{ngay}T{h}:21', loai, vp, f'{ngay}T{h}:21'))

    def don(nv, loai, tu, den, tt='duyet', **k):
        o = {'nv_id': v[nv], 'loai': loai, 'tu': tu, 'den': den, 'trang_thai': tt, 'tao': '2026-11-01T08:00:00', 'ly_do': 'Lý do mẫu', **k}
        return db.execute(f"INSERT INTO don({','.join(o)}) VALUES({','.join('?' * len(o))})", list(o.values())).lastrowid

    def thang(ai, t, them=''):
        return ai.get(f'{B}thang?thang={t}{them}')[1]

    # ---------- Hôm nay, thứ Ba 22/12/2026, 10:00 ----------
    H = '2026-12-22'
    m.gio(H + 'T10:00:00')
    cham('a', H, '08:28')
    cham('b', H, '08:55', vp=0)
    cham('tn', H, '08:20')
    don('c', 'phep', H, H)
    don('hr', 'phep', H, H, 'cho')
    ma, r = hr.get(B + 'ngay')
    n = {i['nv']['id']: i for i in r['ds']}
    kt('ngày: HR thấy đủ 7 người', ma == 200 and r['tong'] == 7 and r['ngay'] == r['nay'] == H, r)
    kt('ngày: đếm đúng', r['dem'] == {'vang': 0, 'chua': 2, 'thieu': 0, 'tre': 1, 'nghi': 1, 'dang': 3}, r['dem'])
    kt('ngày: người chưa vào lên đầu, rồi người trễ', [i['nhom'] for i in r['ds'][:2]] == ['chua', 'chua'] and r['ds'][2]['nv']['id'] == v['b'], [(i['nv']['ten'], i['nhom']) for i in r['ds']])
    kt('ngày: trễ 25 phút, ngoài văn phòng', n[v['b']]['kq']['muon'] == 25 and n[v['b']]['kq']['ngoai_vp'] == 1, n[v['b']])
    kt('ngày: thấy đơn chờ và giờ bắt đầu ca', n[v['hr']]['don'][0]['trang_thai'] == 'cho' and n[v['hr']]['ca_vao'] == '08:30', n[v['hr']])
    kt('ngày: người không phải chấm công không bị coi là vắng', n[v['chu']]['nhom'] == 'mien', n[v['chu']])
    kt('ngày: lọc nhóm trễ', [i['nv']['id'] for i in hr.get(B + 'ngay?nhom=tre')[1]['ds']] == [v['b']])
    kt('ngày: phân trang', len(hr.get(B + 'ngay?moi=10&trang=1')[1]['ds']) == 7 and hr.get(B + 'ngay?moi=10&trang=2')[1]['ds'] == [])
    sale = n[v['a']]['nv']['phong_id']
    kt('ngày: lọc phòng', {i['nv']['id'] for i in hr.get(f'{B}ngay?phong={sale}')[1]['ds']} == {v['tn'], v['a'], v['b']})
    kt('ngày: ngày mai chưa ai bị tính vắng', {i['kq']['tt'] for i in hr.get(B + 'ngay?ngay=2026-12-23')[1]['ds']} == {'sau'})
    db.execute("INSERT INTO ngay_le VALUES('2026-12-23','Ngày lễ mẫu')")
    kt('ngày: hiện tên ngày lễ', hr.get(B + 'ngay?ngay=2026-12-23')[1]['le'] == 'Ngày lễ mẫu')
    db.execute('DELETE FROM ngay_le')

    # Dải giờ, dải tuần, ngày yên
    db.execute("INSERT INTO tam_dung(nv_id,ngay,tu,den) VALUES(?,?,?,?)", (v['a'], H, H + 'T09:10:30', H + 'T09:30:30'))
    db.execute("INSERT INTO tam_dung(nv_id,ngay,tu,den) VALUES(?,?,?,'')", (v['tn'], H, H + 'T09:50:00'))
    r = hr.get(B + 'ngay')[1]
    n = {i['nv']['id']: i for i in r['ds']}
    kt('dải giờ: ca, đoạn tạm dừng, tổng giờ tới lúc này', n[v['a']]['ca']['ra'] == '17:30' and n[v['a']]['dung'] == [[550, 570]] and n[v['a']]['lam'] == 72 and n[v['tn']]['dung'] == [[590, 600]] and r['truc'][0] == 8 and r['truc'][1] == 18, (n[v['a']], n[v['tn']], r['truc']))
    kt('thẻ số: đang làm, tạm dừng, trên số người có ca', r['so'] == {'can': 6, 'mien': 1, 've': 0, 'dung': 1, 'cho': 1, 'lam': 2} and r['ai']['tre'] == ['Người b'] and r['yen'] == '', r['so'])
    kt('thẻ số không đổi khi đang lọc', hr.get(B + 'ngay?nhom=tre')[1]['so'] == r['so'] and hr.get(B + 'ngay?nhom=tre')[1]['truc'] == r['truc'])
    kt('dải tuần: đủ bảy ngày từ Thứ Hai, hôm nay đếm đúng', [i['ngay'][8:] for i in r['tuan']] == ['21', '22', '23', '24', '25', '26', '27'] and (r['tuan'][1]['co'], r['tuan'][1]['can'], r['tuan'][1]['tre'], r['tuan'][1]['nghi']) == (3, 6, 1, 1) and r['tuan'][6]['nghi_het'], r['tuan'])
    r = hr.get(B + 'ngay?ngay=2026-12-27')[1]
    kt('ngày nghỉ: nói rõ, chỉ ngày làm gần nhất và cả tuần đó', r['yen'] == 'nghi' and r['gan']['ngay'] == H and r['tuan_xem'][0] == '2026-12-21' and {i['nv']['id']: i for i in r['ds']}[v['a']]['tuan'][H]['vao'] == '08:28', r)
    kt('ngày chưa tới', hr.get(B + 'ngay?ngay=2026-12-23')[1]['yen'] == 'sau')
    kt('trưởng phòng: dải tuần và tuần gần nhất chỉ tính người mình', tn.get(B + 'ngay')[1]['tuan'][1]['can'] == 2 and len(tn.get(B + 'ngay?ngay=2026-12-27')[1]['ds']) == 2)
    kt('ngày qua không ai chấm: xem đúng tuần đó', (lambda r: r['yen'] == 'khong' and '2026-12-10' in r['tuan_xem'] and r['gan'] is None)(hr.get(B + 'ngay?ngay=2026-12-10')[1]))
    m.gio(H + 'T07:30:00')
    db.execute('UPDATE cham SET bo=1')
    r = hr.get(B + 'ngay')[1]
    kt('sáng sớm chưa ai bấm', r['yen'] == 'chua' and r['som_nhat'] == '08:30' and r['gan'] is None and r['tuan_xem'] == [], r)
    db.execute('UPDATE cham SET bo=0')
    db.execute('DELETE FROM tam_dung')
    m.gio(H + 'T10:00:00')

    # ---------- Quyền ----------
    kt('trưởng phòng chỉ thấy người dưới quyền', {i['nv']['id'] for i in tn.get(B + 'ngay')[1]['ds']} == {v['a'], v['b']})
    kt('trưởng phòng: tháng cũng vậy', {i['nv']['id'] for i in thang(tn, '2026-12')['ds']} == {v['a'], v['b']})
    kt('lãnh đạo thấy hết', gd.get(B + 'ngay')[1]['tong'] == 7)
    for ai in ('a', 'c', 'la'):
        for d in ('ngay', 'thang?thang=2026-12', f"o?nv={v['b']}&ngay={H}", 'excel?thang=2026-12', 'truoc-chot?thang=2026-11'):
            kt(f'{ai} không xem được {d}', ng[ai].get(B + d)[0] == 403)
        for d, b in (('sua', {'nv': v['b'], 'ngay': H, 'vao': '08:00', 'ly_do': 'thử xem'}), ('chot', {'thang': '2026-11'}), ('mo-chot', {'thang': '2026-11', 'ly_do': 'thử xem'})):
            kt(f'{ai} không gọi được {d}', ng[ai].post(B + d, b)[0] == 403)
    for d in (f"o?nv={v['c']}&ngay={H}", f"thang?nv={v['c']}&thang=2026-12"):
        ma, r = tn.get(B + d)
        kt('ngoài quyền thì 404, không lộ tên: ' + d, ma == 404 and 'Người c' not in json.dumps(r, ensure_ascii=False), r)
    kt('trưởng phòng không sửa công phòng khác', tn.post(B + 'sua', {'nv': v['c'], 'ngay': H, 'vao': '08:00', 'ly_do': 'thử xem'})[0] == 404)
    kt('trưởng phòng không tải Excel', tn.get(B + 'excel?thang=2026-12')[0] == 403)
    for ai in (gd, tn):
        kt('không phải HR thì không chốt', ai.post(B + 'chot', {'thang': '2026-11'})[0] == 403 and ai.get(B + 'truoc-chot?thang=2026-11')[0] == 403)
    kt('HR không tự sửa công mình', hr.post(B + 'sua', {'nv': v['hr'], 'ngay': H, 'vao': '08:00', 'ly_do': 'thử xem'})[0] == 403)
    ma, r = tn.post(B + 'sua', {'nv': v['tn'], 'ngay': H, 'vao': '08:00', 'ly_do': 'thử xem'})
    kt('trưởng phòng không tự sửa, được chỉ sang đơn', ma == 403 and 'Bổ sung giờ công' in r['loi'], r)
    kt('lãnh đạo sửa được người dưới quyền', gd.post(B + 'sua', {'nv': v['c'], 'ngay': '2026-12-21', 'vao': '08:30', 'ra': '17:30', 'ly_do': 'đi sự kiện'})[0] == 200)
    ma, r = gd.post(B + 'sua', {'nv': v['hr'], 'ngay': '2026-12-21', 'vao': '08:30', 'ly_do': 'đi sự kiện'})
    kt('lãnh đạo không sửa người ngoài quyền', ma == 403, r)
    o = gd.get(f"{B}o?nv={v['hr']}&ngay={H}")[1]
    kt('lãnh đạo xem ô nhưng không có nút sửa', o['sua'] is False and o['vi_sao'], o)
    kt('chưa đăng nhập thì 401', m.nguoi('a').get and __import__('ns_chung').Nguoi(m.cong).get(B + 'ngay')[0] == 401)

    # ---------- Sửa công ----------
    N1 = '2026-12-21'
    cham('a', N1, '08:31')
    o = tn.get(f"{B}o?nv={v['a']}&ngay={N1}")[1]
    kt('ô: thiếu giờ ra', o['kq']['tt'] == 'thieu' and o['sua'] and len(o['cham']) == 1, o)
    ma, r = tn.post(B + 'sua', {'nv': v['a'], 'ngay': N1, 'vao': '08:31', 'ra': '17:35', 'ly_do': 'Quên bấm ra ca', 'moc': o['moc']})
    kt('sửa: đủ công', ma == 200 and r['kq']['tt'] == 'du' and r['kq']['cong'] == 1, r)
    o2 = tn.get(f"{B}o?nv={v['a']}&ngay={N1}")[1]
    kt('sửa: ô không đổi thì giữ dòng gốc', [(i['loai'], i['nguon'], i['bo']) for i in o2['cham']] == [('vao', 'web', 0), ('ra', 'tay', 0)], o2['cham'])
    kt('sửa: lưu ai sửa và lý do', o2['cham'][1]['boi'] == 'Người tn' and o2['cham'][1]['ly_do'] == 'Quên bấm ra ca', o2['cham'])
    ma, r = hr.post(B + 'sua', {'nv': v['a'], 'ngay': N1, 'vao': '08:31', 'ra': '17:00', 'ly_do': 'Xem lại camera', 'moc': o['moc']})
    kt('sửa: giờ vừa có người khác đổi thì báo', ma == 409, r)
    ma, r = hr.post(B + 'sua', {'nv': v['a'], 'ngay': N1, 'vao': '08:31', 'ra': '17:00', 'ly_do': 'Xem lại camera'})
    o3 = hr.get(f"{B}o?nv={v['a']}&ngay={N1}")[1]
    kt('sửa lần nữa: dòng cũ còn, đánh dấu đã thay', ma == 200 and [i['bo'] for i in o3['cham']] == [0, 1, 0] and r['kq']['som'] == 30, o3['cham'])
    nk = json.dumps(chu.get('/tt/api/nhat-ky?q=S%E1%BB%ADa%20c%C3%B4ng&moi=50')[1], ensure_ascii=False)
    kt('sửa: có trong nhật ký, đủ giờ cũ mới và lý do', 'Người a ngày 21/12/2026: giờ ra 17:35 thành 17:00. Lý do: Xem lại camera' in nk, nk)
    truoc = db.execute('SELECT COUNT(*) FROM cham').fetchone()[0]
    for ten, b in (('thiếu lý do', {'vao': '08:00'}), ('không đổi gì', {'vao': '08:31', 'ra': '17:00', 'ly_do': 'thử xem'}), ('trống cả hai', {'ly_do': 'thử xem'}), ('giờ bậy', {'vao': '25:00', 'ly_do': 'thử xem'}), ('ra trước vào', {'ra': '08:00', 'ly_do': 'thử xem'}),
                   ('ngày mai', {'ngay': '2026-12-23', 'vao': '08:00', 'ly_do': 'thử xem'}), ('ngày bậy', {'ngay': '2026-02-30', 'vao': '08:00', 'ly_do': 'thử xem'}), ('trước khi vào làm', {'ngay': '2024-12-30', 'vao': '08:00', 'ly_do': 'thử xem'}),
                   ('giờ tương lai hôm nay', {'ngay': H, 'ra': '17:30', 'ly_do': 'thử xem'}), ('kiểu lạ', {'vao': ['08:00'], 'ly_do': {'a': 1}}), ('mã người bậy', {'nv': 'abc', 'vao': '08:00', 'ly_do': 'thử xem'})):
        ma, r = hr.post(B + 'sua', {'nv': v['a'], 'ngay': N1, **b})
        kt('sửa bị từ chối: ' + ten, ma == 400 and r['loi'], r)
    kt('sửa bị từ chối thì không thêm dòng nào', db.execute('SELECT COUNT(*) FROM cham').fetchone()[0] == truoc)
    kt('người không có: 404', hr.post(B + 'sua', {'nv': 9999, 'ngay': N1, 'vao': '08:00', 'ly_do': 'thử xem'})[0] == 404)
    kt('Chủ sửa được công của mình', chu.post(B + 'sua', {'nv': v['chu'], 'ngay': N1, 'vao': '09:00', 'ra': '17:30', 'ly_do': 'ghi cho đủ'})[0] == 200)
    moc = hr.get(f"{B}o?nv={v['b']}&ngay={N1}")[1]['moc']
    k2 = cung_luc(*(lambda ai=ai, h=h: ai.post(B + 'sua', {'nv': v['b'], 'ngay': N1, 'vao': '08:30', 'ra': h, 'ly_do': 'hai người cùng sửa', 'moc': moc}) for ai, h in ((hr, '17:30'), (tn, '17:45'))))
    kt('hai người sửa cùng lúc: một người được, một người được báo', sorted(i[0] for i in k2) == [200, 409] and db.execute('SELECT COUNT(*) FROM cham WHERE nv_id=? AND ngay=?', (v['b'], N1)).fetchone()[0] == 2, k2)
    for d in ('ngay?ngay=abc', 'ngay?phong=x', 'ngay?nhom=la', 'ngay?moi=7', 'ngay?trang=-1', 'thang?thang=2026-13', 'thang?nv=0', f"o?nv={v['a']}&ngay=", 'o', 'excel?thang=x', 'truoc-chot'):
        kt('tham số bậy bị từ chối: ' + d, hr.get(B + d)[0] == 400, hr.get(B + d))
    kt('ô trước khi vào làm: 404', hr.get(f"{B}o?nv={v['a']}&ngay=2024-01-02")[0] == 404)

    # ---------- Tháng 11, chốt ----------
    T = '2026-11'
    lam = [i for i in (dt.date(2026, 11, 1) + dt.timedelta(k) for k in range(30)) if i.isoweekday() != 7]
    for p in ('hr', 'gd', 'tn', 'a', 'b', 'c'):
        for i in lam:
            if (p, i.day) not in {('b', 12), ('c', 5), ('c', 6)}:
                cham(p, i.isoformat(), '08:50' if (p, i.day) == ('a', 10) else '08:25', '' if (p, i.day) == ('a', 17) else '17:32')
    don('c', 'phep', '2026-11-05', '2026-11-06')
    cho = don('b', 'phep', '2026-11-12', '2026-11-12', 'cho')
    db.execute("UPDATE nhan_vien SET nghi_viec=1, ngay_nghi='2026-12-10' WHERE id=?", (v['c'],))
    r = thang(hr, T)
    kt('tháng: đủ người, kể cả người nghỉ việc sau đó', r['tong'] == 7 and len(r['cac_ngay']) == 30, r['tong'])
    n = {i['nv']['id']: i for i in r['ds']}
    kt('tháng: công chuẩn và tổng', n[v['c']]['chuan'] == 25 and n[v['c']]['tong']['cong'] == 23 and n[v['c']]['tong']['phep'] == 2 and n[v['c']]['tong']['luong'] == 25, n[v['c']]['tong'])
    kt('tháng: ký hiệu ô', n[v['c']]['ngay']['2026-11-05']['hieu'] == 'P' and n[v['a']]['ngay']['2026-11-17']['hieu'] == '?' and n[v['b']]['ngay']['2026-11-12']['hieu'] == 'V' and n[v['a']]['ngay']['2026-11-10']['muon'] == 20)
    kt('tháng: số ngày cần xem', (n[v['a']]['can_xem'], n[v['b']]['can_xem'], n[v['c']]['can_xem']) == (1, 1, 0))
    kt('tháng: phân trang ở máy chủ', len(thang(hr, T, '&moi=10&trang=2')['ds']) == 0 and hr.get(B + 'thang?moi=3')[0] == 400)
    kt('tháng: số gộp cho cả bảng, không theo trang', r['gop']['nguoi'] == 7 and r['gop']['chuan'] == 175 and r['gop']['tre'] == {'so': 1, 'nguoi': 1} and r['gop']['nghi'] == {'so': 2, 'nguoi': 1} and r['gop']['thieu'] == {'so': 1, 'nguoi': 1}, r['gop'])
    kt('tháng: lọc người có nghỉ, có thiếu giờ', [i['nv']['id'] for i in thang(hr, T, '&nhom=nghi')['ds']] == [v['c']] and [i['nv']['id'] for i in thang(hr, T, '&nhom=thieu')['ds']] == [v['a']] and hr.get(B + 'thang?nhom=la')[0] == 400)
    kt('tháng này: công phải có tới hết hôm qua', {i['nv']['id']: i['chuan_nay'] for i in thang(hr, '2026-12')['ds']}[v['a']] == 18 and n[v['a']]['chuan_nay'] == 25, thang(hr, '2026-12')['ds'][0]['chuan_nay'])
    m1 = thang(hr, T, f"&nv={v['a']}")
    kt('tháng: một người, có phép còn', len(m1['ds']) == 1 and m1['ds'][0]['phep']['con'] == 12, m1['ds'][0]['phep'])
    kt('người nghỉ việc không còn ở bảng hôm nay', v['c'] not in {i['nv']['id'] for i in hr.get(B + 'ngay')[1]['ds']})
    kt('nút theo quyền', thang(hr, T)['duoc'] == {'chot': True, 'mo': False, 'excel': True} and thang(tn, T)['duoc'] == {'chot': False, 'mo': False, 'excel': False} and thang(gd, T)['duoc'] == {'chot': False, 'mo': False, 'excel': True})
    kt('nhắc chốt tháng trước, chỉ với HR', thang(hr, '2026-12')['nhac_chot'] == T and thang(gd, '2026-12')['nhac_chot'] == '')

    p = hr.get(f'{B}truoc-chot?thang={T}')[1]
    kt('trước khi chốt: đủ danh sách vướng', p['so'] == {'don': 1, 'thieu': 1, 'vang': 1} and p['don'][0]['id'] == cho and p['thieu'][0]['ngay'] == '2026-11-17', p)
    ma, r = hr.post(B + 'chot', {'thang': T})
    kt('chốt: còn vướng thì từ chối, trả danh sách', ma == 200 and r['ok'] is False and len(r['don']) == 1 and len(r['thieu']) == 1 and not db.execute('SELECT 1 FROM chot').fetchone(), r)
    kt('chốt: vẫn chốt thì phải có lý do', hr.post(B + 'chot', {'thang': T, 'van_chot': True})[0] == 400)
    kt('chốt: van_chot phải đúng kiểu', hr.post(B + 'chot', {'thang': T, 'van_chot': 'true', 'ly_do': 'thử xem'})[1].get('ok') is False)
    for t in ('2026-12', '2027-01'):
        kt('chốt: tháng chưa qua thì không', hr.post(B + 'chot', {'thang': t, 'van_chot': True, 'ly_do': 'thử xem'})[0] == 400)
    kt('chốt: tháng không có ai', hr.post(B + 'chot', {'thang': '2024-05'})[0] == 400)
    kt('chưa chốt thì không mở được', chu.post(B + 'mo-chot', {'thang': T, 'ly_do': 'thử xem'})[0] == 409)

    # Xử lý hết rồi chốt, hai người bấm cùng lúc
    db.execute("UPDATE don SET trang_thai='duyet' WHERE id=?", (cho,))
    kt('sửa ngày thiếu giờ', tn.post(B + 'sua', {'nv': v['a'], 'ngay': '2026-11-17', 'ra': '17:30', 'ly_do': 'Quên bấm'})[0] == 200)
    song = {i['nv']['id']: (i['tong'], i['chuan'], i['ngay']) for i in thang(hr, T)['ds']}
    kq = cung_luc(lambda: hr.post(B + 'chot', {'thang': T}), lambda: chu.post(B + 'chot', {'thang': T}))
    kt('chốt cùng lúc: một người được, một người được báo', sorted(i[0] for i in kq) == [200, 409], kq)
    dl = json.loads(db.execute('SELECT du_lieu FROM chot WHERE thang=?', (T,)).fetchone()[0])
    kt('du_lieu đúng dạng đã hẹn với mảng 2', set(dl) == {'thang', 'nv', 'lich', 'le', 'canh_bao', 'ly_do'} and set(dl['lich']) == set(dl['nv']) and set(dl['nv']) == {str(i) for i in v.values()} and all(set(i) == {'nv', 'ngay', 'tong', 'chuan', 'phep'} for i in dl['nv'].values()), list(dl))
    i = dl['nv'][str(v['a'])]
    kt('du_lieu đủ để vẽ lại và làm lương', len(i['ngay']) == 30 and i['ngay']['2026-11-10']['muon'] == 20 and i['nv']['ma'] and 'con' in i['phep'] and dl['canh_bao'] == [] and dl['ly_do'] == '', i['tong'])
    sau = {i['nv']['id']: (i['tong'], i['chuan'], i['ngay']) for i in thang(hr, T)['ds']}
    kt('đã chốt: bảng không khác lúc chưa chốt', song == sau)

    # Đổi nguồn sau khi chốt: bảng vẫn đứng yên
    lich = db.execute('SELECT lich FROM ca').fetchone()[0]
    db.execute("UPDATE ca SET lich='{}'")
    db.execute("INSERT INTO ngay_le VALUES('2026-11-10','Lễ thêm sau')")
    db.execute("UPDATE cham SET bo=1 WHERE nv_id=? AND ngay LIKE '2026-11-%'", (v['b'],))
    r = thang(hr, T)
    kt('đã chốt: đổi ca, lễ, công thì bảng không đổi', {i['nv']['id']: (i['tong'], i['chuan'], i['ngay']) for i in r['ds']} == song and r['le'] == {} and r['chot']['boi'] in ('Người hr', 'Người chu'))
    kt('đã chốt: xem theo ngày cũng lấy bản chốt', {i['kq']['tt'] for i in hr.get(B + 'ngay?ngay=2026-11-10')[1]['ds']} == {'du'} and hr.get(B + 'ngay?ngay=2026-11-10')[1]['chot'])
    kt('đã chốt: trưởng phòng vẫn chỉ thấy người mình', {i['nv']['id'] for i in thang(tn, T)['ds']} == {v['a'], v['b']} and tn.get(f"{B}thang?thang={T}&nv={v['c']}")[0] == 404)
    o = hr.get(f"{B}o?nv={v['b']}&ngay=2026-11-10")[1]
    kt('đã chốt: ô lấy bản chốt và không cho sửa', o['kq']['cong'] == 1 and o['sua'] is False and 'chốt' in o['vi_sao'], o)
    for ai in (hr, tn, chu):
        ma, r = ai.post(B + 'sua', {'nv': v['a'], 'ngay': '2026-11-10', 'vao': '08:00', 'ly_do': 'thử xem'})
        kt('đã chốt: không ai sửa được', ma == 400 and 'đã chốt' in r['loi'], r)
    db.execute('UPDATE ca SET lich=?', (lich,))
    db.execute('DELETE FROM ngay_le')
    db.execute("UPDATE cham SET bo=0 WHERE nv_id=? AND ngay LIKE '2026-11-%'", (v['b'],))

    # ---------- Excel ----------
    ma, tep = gd.get(f'{B}excel?thang={T}')
    kt('excel: lãnh đạo tải được', ma == 200 and tep[:2] == b'PK' and unquote(gd.td['content-disposition']).endswith('Bảng công 11-2026.xlsx'), gd.td)
    d = doc_xlsx(tep)
    kt('excel: đủ cột, đủ dòng', len(d) == 8 and len(d[0]) == 17 + 30 + 1 and all(len(i) == len(d[0]) for i in d) and d[0][:4] == ['Mã', 'Họ tên', 'Phòng', 'Công chuẩn trong thời gian làm việc'] and d[0][17] == '01 CN' and d[0][18] == '02 T2', d[0])
    rc = dict(zip(d[0], next(i for i in d if i[1] == 'Người c')))
    kt('excel: số đúng như bảng, ở dạng số', (rc['Công chuẩn trong thời gian làm việc'], rc['Công làm'], rc['Nghỉ phép'], rc['Công hưởng lương'], rc['05 T5']) == (25, 23, 2, 25, 'P'), rc)
    ra = dict(zip(d[0], next(i for i in d if i[1] == 'Người a')))
    kt('excel: trễ', (ra['Số lần trễ'], ra['Phút trễ'], ra['10 T3']) == (1, 20, 'x'), ra)
    db.execute("UPDATE nhan_vien SET ten=? WHERE id=?", ('=1+1 <b>&"\x01', v['a']))
    ma, tep = hr.get(B + 'excel?thang=2026-12')
    d = doc_xlsx(tep)
    kt('excel: tên có ký tự lạ vẫn mở được, không thành công thức', any(i[1] == '=1+1 <b>&"' for i in d), [i[1] for i in d])
    kt('excel: chưa chốt thì tên tệp ghi rõ', '(chưa chốt)' in unquote(hr.td['content-disposition']))
    kt('excel: lọc phòng', len(doc_xlsx(hr.get(f'{B}excel?thang={T}&phong={sale}')[1])) == 4)
    db.execute("UPDATE nhan_vien SET ten='Người a' WHERE id=?", (v['a'],))

    # ---------- Tìm tên, lọc dự án, thiếu công, cách xếp ----------
    ids = lambda r: {i['nv']['id'] for i in r['ds']}
    db.execute("UPDATE nhan_vien SET ten='Đỗ Mẫu Giang' WHERE id=?", (v['c'],))
    kt('tìm: không dấu, chữ thường vẫn ra', ids(thang(hr, T, '&tim=do+mau')) == ids(hr.get(B + 'ngay?ngay=2026-11-10&tim=do+mau')[1]) == {v['c']})
    kt('tìm: theo mã nhân viên', v['a'] in ids(thang(hr, T, '&tim=nv5')), thang(hr, T, '&tim=nv5')['ds'])
    kt('tìm: không ai khớp thì danh sách trống', thang(hr, T, '&tim=khongcoai')['tong'] == 0)
    db.execute("UPDATE nhan_vien SET ten='Người c' WHERE id=?", (v['c'],))
    kt('dự án: chưa có dự án thì không có gì để lọc', thang(hr, T)['du_an'] == [])
    ng_db = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10)
    tk = dict(ng_db.execute('SELECT ten_dang_nhap,id FROM tai_khoan'))
    ng_db.executemany('INSERT INTO du_an(id,ma,ten,bat) VALUES(?,?,?,?)', [(91, 'mot', 'Dự án một', 1), (92, 'hai', 'Dự án hai', 1), (93, 'tat', 'Dự án tắt', 0)])
    ng_db.executemany('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,?)', [(tk['a'], 91, 1, 1), (tk['c'], 91, 2, 1), (tk['tn'], 91, 3, 0), (tk['c'], 92, 1, 1), (tk['a'], 93, 1, 1)])
    ng_db.commit()
    kt('dự án: chỉ dự án đang bật', [i['ma'] for i in thang(hr, T)['du_an']] == ['mot', 'hai'], thang(hr, T)['du_an'])
    kt('dự án: lọc đúng người đang vào được', ids(thang(hr, T, '&du_an=mot')) == ids(hr.get(B + 'ngay?ngay=2026-11-10&du_an=mot')[1]) == {v['a'], v['c']})
    kt('dự án: lọc chung với phòng', ids(thang(hr, T, f'&du_an=mot&phong={sale}')) == {v['a']})
    kt('dự án: trưởng phòng chỉ thấy dự án của người mình', thang(tn, T)['du_an'] == [{'ma': 'mot', 'ten': 'Dự án một'}] and ids(thang(tn, T, '&du_an=mot')) == {v['a']}, thang(tn, T)['du_an'])
    kt('dự án: trưởng phòng hỏi dự án không có người mình thì 404', tn.get(f'{B}thang?thang={T}&du_an=hai')[0] == tn.get(B + 'ngay?du_an=hai')[0] == 404)
    kt('dự án: trưởng phòng xem một người ngoài nhóm qua lọc dự án vẫn bị chặn', tn.get(f"{B}thang?thang={T}&du_an=mot&nv={v['c']}")[0] in (403, 404))
    kt('excel: tải đúng người đang lọc', [i[1] for i in doc_xlsx(hr.get(f'{B}excel?thang={T}&du_an=mot&tim=nguoi+c')[1])[1:]] == ['Người c'])
    ng_db.execute('DELETE FROM thanh_vien WHERE du_an_id IN (91,92,93)')
    ng_db.execute('DELETE FROM du_an WHERE id IN (91,92,93)')
    ng_db.commit()
    ng_db.close()
    r = thang(hr, '2026-12')
    can = {i['nv']['id']: i['hut'] for i in r['ds'] if i['hut'] >= .5}
    kt('thiếu công: so với mức phải có tới hết hôm qua', can and all(i['hut'] >= max(0, round(i['chuan_nay'] - i['tong']['luong'], 2)) for i in r['ds']), [(i['nv']['ten'], i['chuan_nay'], i['tong']['luong'], i['hut']) for i in r['ds']])
    db.execute("INSERT INTO ngay_le VALUES('2026-12-25','Ngày lễ mẫu')")
    sap = [don(n_, 'phep', H, '2026-12-24') for n_ in ('a', 'b')]
    r2 = thang(hr, '2026-12')
    kt('thiếu công: phép hôm nay, phép và ngày lễ sắp tới không bù cho ngày đã thiếu', {i['nv']['id']: i['hut'] for i in r2['ds']} == {i['nv']['id']: i['hut'] for i in r['ds']} and r2['gop']['hut'] == r['gop']['hut'], (r2['gop']['hut'], r['gop']['hut']))
    db.execute("DELETE FROM ngay_le WHERE ngay='2026-12-25'")
    db.executemany('DELETE FROM don WHERE id=?', [(i,) for i in sap])
    kt('thiếu công: thẻ số và nhóm lọc khớp nhau', r['gop']['hut'] == {'so': sum(can.values()), 'nguoi': len(can)} and ids(thang(hr, '2026-12', '&nhom=hut')) == set(can), r['gop']['hut'])
    kt('thiếu công: tháng chưa tới thì chưa ai thiếu', thang(hr, '2027-01')['gop']['hut'] == {'so': 0, 'nguoi': 0})
    for k_, lay in (('hut', lambda i: i['hut']), ('tre', lambda i: i['tong']['lan_muon']), ('can_xem', lambda i: i['can_xem']), ('nghi', lambda i: i['tong']['phep'] + i['tong']['che_do'] + i['tong']['khong_luong'])):
        xs = [lay(i) for i in thang(hr, '2026-12', f'&xep={k_}')['ds']]
        kt(f'xếp theo {k_}: nhiều nhất lên đầu, đủ người', xs == sorted(xs, reverse=True) and len(xs) == r['tong'], xs)
    kt('xếp kiểu lạ bị chặn', hr.get(f'{B}thang?thang=2026-12&xep=la')[0] == 400)

    # ---------- Hình từng ngày ----------
    r = thang(hr, T)
    tn_ = r['tung_ngay']
    kt('từng ngày: trễ, về sớm cộng lại không quá số lần của bảng', 0 < sum(i['tre'] for i in tn_) <= sum(i['tong']['lan_muon'] + i['tong']['lan_som'] for i in r['ds']) and len(tn_) == len({i['ngay'] for i in tn_}), tn_)
    kt('từng ngày: mỗi người một lần mỗi ngày', all(sum(v_ for k_, v_ in i.items() if k_ != 'ngay') <= r['gop']['nguoi'] for i in tn_), (tn_, r['gop']))
    kt('từng ngày: các phòng cộng lại bằng cả công ty', all(sum(i[k_] for p in hr.get('/tt/api/ns/ho-so/phong')[1]['ds'] for i in thang(hr, f"{T}&phong={p['id']}").get('tung_ngay', [])) == sum(i[k_] for i in tn_) for k_ in ('dung', 'tre', 'thieu', 'vang', 'nghi')))
    kt('hay trễ: xếp giảm dần, đúng số của bảng', r['hay_tre'] and [i['lan'] for i in r['hay_tre']] == sorted((i['lan'] for i in r['hay_tre']), reverse=True) and all(next(j for j in r['ds'] if j['nv']['id'] == i['nv']['id'])['tong']['lan_muon'] == i['lan'] for i in r['hay_tre']), r['hay_tre'])

    # ---------- Mở chốt, vẫn chốt ----------
    kt('mở chốt: HR không được', hr.post(B + 'mo-chot', {'thang': T, 'ly_do': 'thử xem'})[0] == 403)
    kt('mở chốt: phải có lý do', chu.post(B + 'mo-chot', {'thang': T})[0] == 400)
    kq = cung_luc(*[lambda: chu.goi('POST', B + 'mo-chot', {'thang': T, 'ly_do': 'Sót một ngày'})] * 2)
    kt('mở chốt: bấm hai lần chỉ mở một lần', sorted(i[0] for i in kq) == [200, 409], kq)
    cu = db.execute('SELECT * FROM chot_cu').fetchall()
    kt('mở chốt: bản cũ được cất lại', len(cu) == 1 and json.loads(cu[0]['du_lieu']) == dl and cu[0]['ly_do'] == 'Sót một ngày')
    kt('mở chốt: sửa lại được', hr.post(B + 'sua', {'nv': v['a'], 'ngay': '2026-11-10', 'vao': '08:30', 'ly_do': 'Máy chấm lệch'})[0] == 200)
    don('a', 'muon', '2026-11-20', '2026-11-20', 'cho')
    ma, r = hr.post(B + 'chot', {'thang': T, 'van_chot': True, 'ly_do': 'Kịp trả lương'})
    dl = json.loads(db.execute('SELECT du_lieu FROM chot').fetchone()[0])
    kt('vẫn chốt: lưu lý do và việc còn lại', ma == 200 and r['ok'] and dl['ly_do'] == 'Kịp trả lương' and len(dl['canh_bao']) == 1 and thang(hr, T)['chot']['con'] == 1, dl['canh_bao'])
    nk = json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False)
    kt('chốt và mở chốt đều có trong nhật ký', all(re.search(i, nk) for i in ('Chốt công', 'Mở chốt công', 'Sót một ngày', 'Kịp trả lương')), nk)
    db.close()
