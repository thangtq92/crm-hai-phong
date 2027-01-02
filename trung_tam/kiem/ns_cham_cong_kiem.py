"""Bài kiểm mảng Chấm công. Chạy: python -X utf8 -B trung_tam/kiem/ns_cham_cong_kiem.py"""
import json
import os
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May

A = '/tt/api/ns/cong/'
LICH = {str(i): {'vao': '09:00', 'ra': '18:00', 'nghi_tu': '12:00', 'nghi_den': '13:00', 'cong': 1} for i in range(1, 6)}

with May(8722) as m:
    kt = m.kt

    def sql(s, *a):
        c = m.db()
        try:
            with c:
                return [dict(r) for r in c.execute(s, a)]
        finally:
            c.close()

    def dong(ten, ngay, loai=None):
        return [r for r in sql('SELECT * FROM cham WHERE nv_id=? AND ngay=? ORDER BY id', m.nv[ten], ngay) if loai in (None, r['loai'])]

    def don(ten, loai, tu, den=None, tt='duyet', **k):
        o = {'nv_id': m.nv[ten], 'loai': loai, 'tu': tu, 'den': den or tu, 'trang_thai': tt, 'tao': 'x', **k}
        sql(f"INSERT INTO don({','.join(o)}) VALUES({','.join('?' * len(o))})", *o.values())

    chu, hr, gd, tn, a, b, c, la = (m.nguoi(i) for i in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))

    def bam(u, loai, luc=None, **k):
        if luc:
            m.gio(luc)
        return u.post(A + 'cham', {'loai': loai, **k})

    # ---------- Chỉ nhận máy tính ----------
    m.gio('2026-12-22T08:26:00')
    DD = {'iPhone': {'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Version/18.1 Mobile/15E148 Safari/604.1'}, 'Android': {'User-Agent': 'Mozilla/5.0 (Linux; Android 15; K) AppleWebKit/537.36 Chrome/143.0 Mobile Safari/537.36'},
          'máy tính bảng Android': {'User-Agent': 'Mozilla/5.0 (Linux; Android 14; SM-X710) AppleWebKit/537.36 Chrome/143.0 Safari/537.36'}, 'Android giấu tên': {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) Chrome/143.0', 'Sec-CH-UA-Mobile': '?1'}}
    for ten, dau in DD.items():
        for loai in ('vao', 'ra', 'dung', 'tiep'):
            ma, d = a.goi('POST', A + 'cham', {'loai': loai, 'may': 'pc'}, dau)
            kt(f'{ten} bấm {loai} bị từ chối', ma == 403 and 'máy tính' in d['loi'], (ma, d))
    ma, d = bam(a, 'vao', may='dt')
    kt('iPad tự khai là máy tính vẫn bị từ chối', ma == 403, d)
    kt('điện thoại không để lại dòng công nào', not dong('a', '2026-12-22') and not sql('SELECT 1 FROM tam_dung'))
    ma, d = a.goi('GET', A + 'nay?gon=1', None, DD['iPhone'])
    kt('điện thoại: không khóa CRM, không tự nhắc', ma == 200 and d['chan_may'] and d['buoc'] == '' and d['nhac'] == '' and d['nhac_dd'] is None, d)
    ma, d = a.goi('GET', A + 'nay?gon=1', None, {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/143.0 Safari/537.36', 'Sec-CH-UA-Mobile': '?0'})
    kt('máy tính: không khóa CRM, được nhắc nhẹ trong ca', ma == 200 and not d['chan_may'] and d['buoc'] == '' and d['nhac_dd']['viec'] == 'vao', d)
    ma, d = chu.get('/tt/api/nhat-ky?viec=')
    kt('nhật ký ghi một dòng cho cả ngày', json.dumps(d, ensure_ascii=False).count('Chấm công bằng điện thoại, không ghi nhận') >= 1 and ma == 200, str(d)[:300])

    # ---------- Một ngày bình thường ----------
    m.gio('2026-12-22T08:27:10')
    ma, d = a.get(A + 'nay')
    kt('đầu ngày chưa vào', ma == 200 and d['vao'] == '' and d['kq']['tt'] == 'chua' and d['ca']['vao'] == '08:30' and d['gio'] == '2026-12-22T08:27:10', d)
    ma, d = bam(a, 'ra')
    kt('chưa vào mà bấm ra thì từ chối và chỉ cách', ma == 400 and 'Bổ sung giờ công' in d['loi'], d)
    ma, d = bam(a, 'vao', may='pc', luc_may='2020-01-01T00:00:00', ngay='2020-01-01', nv_id=m.nv['b'])
    kt('vào ca', ma == 200 and d['moi'] and d['vao'] == '2026-12-22T08:27:10' and d['bao'] == 'Đã bắt đầu làm việc lúc 08:27' and not d['muon'], d)
    r = dong('a', '2026-12-22')
    kt('ghi đúng một dòng của chính mình, giờ máy chủ', len(r) == 1 and r[0]['luc'] == '2026-12-22T08:27:10' and r[0]['ip'] == '127.0.0.1' and r[0]['vp'] == 1 and r[0]['may'] == 'Máy tính' and r[0]['nguon'] == 'web', r)
    kt('không ghi cho người khác theo nv_id gửi lên', not dong('b', '2026-12-22') and not sql("SELECT 1 FROM cham WHERE ngay='2020-01-01'"))
    ma, d = bam(a, 'vao', '2026-12-22T08:27:40')
    kt('bấm đúp không thêm dòng', ma == 200 and not d['moi'] and len(dong('a', '2026-12-22')) == 1, d)
    ma, d = bam(a, 'vao', '2026-12-22T10:00:00')
    kt('vào lại sau đó vẫn giữ lần đầu', ma == 200 and not d['moi'] and 'từ 08:27' in d['bao'] and len(dong('a', '2026-12-22')) == 1, d)
    kt('chưa tới giờ ra thì có mốc để hỏi lại', d['ra_tu'] == '2026-12-22T17:30:00', d)
    ma, d = bam(a, 'ra', '2026-12-22T17:35:00')
    kt('ra ca', ma == 200 and d['ra'] == '2026-12-22T17:35:00' and d['bao'] == 'Đã kết thúc làm việc lúc 17:35', d)
    bam(a, 'ra', '2026-12-22T17:35:30')
    kt('ra ca bấm đúp', len(dong('a', '2026-12-22', 'ra')) == 1)
    ma, d = bam(a, 'ra', '2026-12-22T18:10:00')
    kt('ra lại lấy lần cuối, dòng cũ còn', d['ra'][11:16] == '18:10' and len(dong('a', '2026-12-22', 'ra')) == 2, d)
    ma, d = a.get(A + 'nay')
    kt('hôm nay đủ công', d['kq']['tt'] == 'du' and d['kq']['ra'] == '18:10' and d['kq']['cong'] == 1, d['kq'])
    kt('bảy ngày gần nhất', len(d['bay']) == 7 and d['bay'][-1]['ngay'] == '2026-12-22', d['bay'])
    ma, d = a.get(A + 'nay?gon=1')
    kt('bản gọn cho nút trong dự án', ma == 200 and 'bay' not in d and 'kq' not in d and d['co_ho_so'] and not d['nghi'], d)
    ma, d = bam(b, 'vao', '2026-12-22T08:52:00')
    kt('vào trễ báo số phút', d['muon'] == 22 and 'trễ 22 phút' in d['bao'], d)

    # ---------- Không bắt điểm danh mới dùng được CRM (quy định 02/01/2027, thay quy định 27/12/2026). Luật nhắc nhẹ: ns_nhac_cham_kiem.py ----------
    def buoc(u, luc):
        """(việc bắt buộc, việc nhắc nhẹ nếu lúc này đang trong giờ làm)."""
        m.gio(luc)
        d = u.get(A + 'nay?gon=1')[1]
        return d['buoc'], d['nhac_dd'] and d['nhac_dd']['trong'] and d['nhac_dd']['viec'] or None
    kt('không bắt: trong ca chưa bắt đầu thì chỉ nhắc', buoc(c, '2026-12-21T09:00:00') == ('', 'vao') and c.get(A + 'nay?gon=1')[1]['bat_dau'] == '08:30')
    kt('không bắt: ngoài giờ ca không hỏi, không nhắc', [buoc(c, f'2026-12-21T{g}:00') for g in ('00:30', '04:59', '05:00', '07:29', '07:30', '12:10', '17:30', '22:00')] == [('', None)] * 8)
    kt('không bắt: Chủ nhật không hỏi, không nhắc', buoc(c, '2026-12-20T09:00:00') == ('', None) and c.get(A + 'nay?gon=1')[1]['nghi'])
    sql("INSERT INTO ngay_le VALUES('2026-12-18','Lễ thử')")
    kt('không bắt: ngày lễ không hỏi, không nhắc', buoc(c, '2026-12-18T09:00:00') == ('', None))
    sql("DELETE FROM ngay_le WHERE ngay='2026-12-18'")
    don('c', 'phep', '2026-12-17')
    don('c', 'ngoai', '2026-12-16')
    don('c', 'phep', '2026-12-15', buoi='sang')
    don('c', 'phep', '2026-12-14', tt='cho')
    kt('nhắc: nghỉ cả ngày, làm ngoài có đơn thì không', [buoc(c, f'2026-12-{i}T{g}:00:00') for i in (17, 16) for g in ('09', '19')] == [('', None)] * 4)
    kt('nhắc: nghỉ buổi sáng thì chỉ buổi chiều', [buoc(c, f'2026-12-15T{g}:00') for g in ('09:00', '13:30')] == [('', None), ('', 'vao')] and c.get(A + 'nay?gon=1')[1]['bat_dau'] == '13:30')
    kt('nhắc: đơn chờ duyệt vẫn nhắc', buoc(c, '2026-12-14T09:00:00') == ('', 'vao'))
    nhac_dd = lambda u, bat: u.post(A + 'cai-dat', {'viec': 'nhac_dd', 'bat': bat, 'phut': 20})[0]  # noqa: E731
    kt('nhắc: không phải HR thì không tắt được', nhac_dd(a, False) == 403 and hr.get(A + 'cai-dat')[1]['nhac_dd_bat'] is True)
    kt('nhắc: tắt thì không nhắc, bật lại thì nhắc', nhac_dd(hr, False) == 200 and buoc(c, '2026-12-14T09:01:00') == ('', None) and nhac_dd(hr, True) == 200 and buoc(c, '2026-12-14T09:01:00') == ('', 'vao'))
    sql("DELETE FROM don WHERE nv_id=? AND tu BETWEEN '2026-12-14' AND '2026-12-17'", m.nv['c'])

    # ---------- Tạm dừng ----------
    def kq(u, ngay='2026-12-21'):
        return u.get(A + 'thang?thang=2026-12')[1]['ngay'][ngay]
    kt('dừng: chưa bắt đầu thì không được', bam(c, 'dung', '2026-12-21T08:20:00')[0] == 400 and bam(c, 'tiep')[0] == 400)
    bam(c, 'vao', '2026-12-21T08:30:00')
    kt('bắt đầu rồi thì thôi nhắc', buoc(c, '2026-12-21T08:31:00') == ('', None))
    ma, d = bam(c, 'dung', '2026-12-21T10:00:00')
    kt('dừng: ghi lúc dừng và chờ tiếp tục', ma == 200 and d['moi'] and d['dung'] == '2026-12-21T10:00:00' and d['buoc'] == '' and d['nhac_dd']['viec'] == 'dung' and '10:00' in d['bao'], d)
    ma, d = bam(c, 'dung', '2026-12-21T10:05:00')
    kt('dừng: bấm lại không thêm dòng', ma == 200 and not d['moi'] and d['dung'][11:16] == '10:00' and len(sql('SELECT * FROM tam_dung WHERE nv_id=?', m.nv['c'])) == 1, d)
    k = kq(c)
    kt('dừng: đang dừng thì đếm tới lúc này', k['dang_dung'] == 1 and k['dung'] == 5, k)
    ma, d = bam(c, 'tiep', '2026-12-21T10:20:00')
    kt('dừng: tiếp tục báo số phút', ma == 200 and d['dung'] == '' and d['buoc'] == '' and d['nhac_dd'] is None and '20 phút' in d['bao'], d)
    kt('dừng: tiếp tục hai lần vẫn yên', bam(c, 'tiep')[1]['moi'] is False)
    bam(c, 'dung', '2026-12-21T11:50:00')
    bam(c, 'tiep', '2026-12-21T13:40:00')
    bam(c, 'dung', '2026-12-21T17:00:00')
    m.gio('2026-12-21T17:10:00')
    with ThreadPoolExecutor(6) as p:
        list(p.map(lambda _: c.post(A + 'cham', {'loai': 'tiep'})[0], range(6)))
        list(p.map(lambda _: c.post(A + 'cham', {'loai': 'dung'})[0], range(6)))
    kt('dừng: bấm dồn cùng lúc chỉ một dòng mỗi lần', len(sql('SELECT * FROM tam_dung WHERE nv_id=?', m.nv['c'])) == 4, sql('SELECT * FROM tam_dung'))
    ma, d = bam(c, 'ra', '2026-12-21T17:30:00')
    k = kq(c)
    kt('dừng: kết thúc thì đóng lần đang dừng', ma == 200 and d['dung'] == '' and not sql("SELECT 1 FROM tam_dung WHERE den=''") and not k['dang_dung'], (d, k))
    kt('dừng: bỏ phần trùng nghỉ trưa, chỉ bớt tổng giờ, không bớt công', k['dung'] == 70 and k['lam'] == 450 - 70 and k['cong'] == 1 and k['tt'] == 'du' and not k['som'], k)
    kt('dừng: đã kết thúc thì không dừng được', bam(c, 'dung', '2026-12-21T17:40:00')[0] == 400)
    ma, d = chu.get(f"/tt/api/ns/bang/o?nv={m.nv['c']}&ngay=2026-12-21")
    kt('dừng: quản lý xem được từng lần', ma == 200 and [i['tu'][11:16] for i in d['dung']] == ['10:00', '11:50', '17:00', '17:10'], d.get('dung'))
    sql('DELETE FROM tam_dung')
    sql("DELETE FROM cham WHERE nv_id=? AND ngay='2026-12-21'", m.nv['c'])

    # ---------- Hai lần bấm cùng lúc ----------
    m.gio('2026-12-22T08:30:00')
    with ThreadPoolExecutor(8) as p:
        kq = list(p.map(lambda _: c.goi('POST', A + 'cham', {'loai': 'vao'}), range(8)))
    kt('tám yêu cầu cùng lúc chỉ một dòng', all(i[0] == 200 for i in kq) and sum(i[1]['moi'] for i in kq) == 1 and len(dong('c', '2026-12-22')) == 1, kq[0])

    # ---------- Qua nửa đêm ----------
    ma, d = bam(c, 'ra', '2026-12-23T01:20:00')
    kt('ra ca sau nửa đêm ghi cho hôm qua', ma == 200 and dong('c', '2026-12-22', 'ra') and not dong('c', '2026-12-23') and 'hôm qua' in d['bao'], d)
    ma, d = bam(c, 'ra', '2026-12-23T01:40:00')
    kt('bấm lại sau nửa đêm vẫn của hôm qua', ma == 200 and len(dong('c', '2026-12-22', 'ra')) == 2 and not dong('c', '2026-12-23'), d)
    ma, d = bam(b, 'ra', '2026-12-23T05:00:00')
    kt('từ 05:00 thì không ghi lùi nữa', ma == 400 and not dong('b', '2026-12-22', 'ra'), d)
    m.gio('2026-12-23T04:59:00')
    d = b.get(A + 'nay')[1]
    kt('trước 05:00 màn vẫn hiện ca hôm qua', d['ngay'] == '2026-12-22' and d['hom_nay'] == '2026-12-23' and d['vao'] and not d['so_can'], d)
    ma, d = bam(b, 'vao', '2026-12-23T04:59:30')
    kt('vào ca sớm hôm nay thì sang ngày mới', dong('b', '2026-12-23', 'vao') and d['ngay'] == '2026-12-23', d)
    ma, d = bam(tn, 'ra', '2026-12-23T01:00:00')
    kt('hôm qua không vào thì nửa đêm cũng không ra được', ma == 400, d)

    # ---------- Việc cần bổ sung ----------
    m.gio('2026-12-23T09:00:00')
    d = b.get(A + 'nay')[1]
    kt('quên ra ca hiện ở việc cần làm', d['so_can'] == 1 and d['can_bo_sung'][0]['ngay'] == '2026-12-22' and d['can_bo_sung'][0]['tt'] == 'thieu', d)
    kt('ngày trước lần chấm đầu không bị nhắc', a.get(A + 'nay')[1]['so_can'] == 0)
    don('b', 'sua_cong', '2026-12-22', tt='cho', gio_ra='17:30')
    d = b.get(A + 'nay')[1]
    kt('đã gửi đơn thì thôi nhắc, đơn hiện ở chờ duyệt', d['so_can'] == 0 and [i['loai'] for i in d['don_cho']] == ['sua_cong'], d)
    m.gio('2026-12-24T09:00:00')
    kt('vắng không đơn cũng nhắc', [i['tt'] for i in a.get(A + 'nay')[1]['can_bo_sung']] == ['vang'])

    # ---------- Ngày nghỉ, lễ, đơn ----------
    ma, d = bam(a, 'vao', '2026-12-27T09:00:00')
    kt('Chủ nhật vẫn chấm được, chấm rồi thì thôi chặn', ma == 200 and d['buoc'] == '' and d['ca'] is None and d['nghi'] and d['ra_tu'] == '2026-12-27T09:10:00', d)
    sql("INSERT INTO ngay_le VALUES('2026-12-28','Lễ thử')")
    ma, d = bam(a, 'vao', '2026-12-28T09:00:00')
    kt('ngày lễ chấm được, không tính trễ', ma == 200 and d['nghi'] and not d['muon'], d)
    don('a', 'phep', '2026-12-29', buoi='chieu')
    ma, d = bam(a, 'vao', '2026-12-29T08:30:00')
    kt('chiều nghỉ có đơn thì trưa ra không hỏi', d['ra_tu'] == '2026-12-29T12:00:00' and not d['nghi'], d)
    don('a', 'phep', '2026-12-30')
    m.gio('2026-12-30T08:30:00')
    kt('nghỉ cả ngày có đơn', a.get(A + 'nay?gon=1')[1]['nghi'] is True)

    # ---------- Ai không chấm được ----------
    m.gio('2026-12-23T08:30:00')
    ma, d = bam(chu, 'vao')
    kt('người không phải chấm công', ma == 400 and 'không phải chấm công' in d['loi'], d)
    kt('không hồ sơ: chấm', bam(la, 'vao')[0] == 404)
    kt('không hồ sơ: xem hôm nay không lỗi', la.get(A + 'nay') == (200, {'co_ho_so': False, 'gio': '2026-12-23T08:30:00', 'hom_nay': '2026-12-23'}))
    kt('không hồ sơ: lịch tháng', la.get(A + 'thang')[0] == 404)
    sql("UPDATE nhan_vien SET nghi_viec=1, ngay_nghi='2026-12-20' WHERE id=?", m.nv['c'])
    kt('đã nghỉ việc không chấm được', bam(c, 'vao')[0] == 400)
    sql("UPDATE nhan_vien SET nghi_viec=0, ngay_nghi='', ngay_vao='2027-01-04' WHERE id=?", m.nv['c'])
    ma, d = bam(c, 'vao')
    kt('chưa tới ngày vào làm', ma == 400 and '04/01/2027' in d['loi'], d)
    kt('chưa vào làm vẫn mở được màn', c.get(A + 'nay')[0] == 200 and c.get(A + 'thang')[0] == 200)
    sql("UPDATE nhan_vien SET ngay_vao='2025-01-01' WHERE id=?", m.nv['c'])
    from ns_chung import Nguoi
    ngoai = Nguoi(m.cong)
    kt('chưa đăng nhập', [ngoai.get(A + 'nay')[0], ngoai.get(A + 'thang')[0], ngoai.get(A + 'cai-dat')[0], ngoai.post(A + 'cham', {'loai': 'vao'})[0]] == [401] * 4)

    # ---------- Dữ liệu bậy ----------
    for x in (None, '', 'xoa', 1, ['vao'], {'a': 1}):
        kt(f'loại bậy {x}', a.post(A + 'cham', {'loai': x})[0] == 400)
    for x in ('2026-13', 'abc', "2026-12'--", '1999-01'):
        kt(f'tháng bậy {x}', a.get(A + 'thang?thang=' + x)[0] == 400)
    kt('máy lạ không lưu chữ người dùng gửi', bam(a, 'vao', '2026-12-23T08:30:00', may='<b>x')[0] == 200 and dong('a', '2026-12-23')[0]['may'] == '')

    # ---------- Lịch tháng ----------
    ma, d = a.get(A + 'thang?thang=2026-12')
    kt('lịch tháng', ma == 200 and len(d['ngay']) == 31 and d['ngay']['2026-12-22']['tt'] == 'du' and d['chuan'] == 27 and d['tong']['cong'] >= 1 and not d['chot'], d.get('tong'))
    kt('đơn trong tháng chỉ của mình', {i['loai'] for i in d['don']} == {'phep'}, d['don'])
    kt('gửi nv của người khác cũng chỉ ra của mình', a.get(f"{A}thang?thang=2026-12&nv={m.nv['b']}")[1]['ngay'] == d['ngay'])

    # ---------- Quyền cài đặt ----------
    for ten, u in (('gd', gd), ('tn', tn), ('a', a), ('la', la)):
        kt(f'{ten} không xem được cài đặt', u.get(A + 'cai-dat')[0] == 403)
        kt(f'{ten} không sửa được ca', u.post(A + 'cai-dat', {'viec': 'ca', 'ten': 'X', 'lich': LICH, 'muon_cho': 5})[0] == 403)
        kt(f'{ten} không đổi được mạng', u.post(A + 'cai-dat', {'viec': 'mang', 'mang_vp': [], 'chi_vp': False})[0] == 403)
    ma, d = hr.get(A + 'cai-dat')
    kt('HR xem cài đặt', ma == 200 and not d['chu'] and len(d['ca']) == 1 and len(d['ca'][0]['nv']) == 7 and d['ip'] == '127.0.0.1' and 'sdt' not in str(d), d)
    kt('HR không đổi được mạng', hr.post(A + 'cai-dat', {'viec': 'mang', 'mang_vp': ['1.2.3.4'], 'chi_vp': False})[0] == 403)
    dau = d['ca'][0]['id']

    # ---------- Ca làm ----------
    def ca(u=hr, **k):
        return u.post(A + 'cai-dat', {'viec': 'ca', 'ten': 'Ca muộn', 'lich': LICH, 'muon_cho': 10, **k})
    ma, d = ca(nv=[m.nv['a'], m.nv['b']])
    kt('thêm ca và gán người', ma == 200, d)
    moi = d.get('id')
    kt('ca lưu đúng', json.loads(sql('SELECT lich FROM ca WHERE id=?', moi)[0]['lich']) == LICH and {r['id'] for r in sql('SELECT id FROM nhan_vien WHERE ca_id=?', moi)} == {m.nv['a'], m.nv['b']})
    m.gio('2026-12-24T09:08:00')
    kt('người trong ca tính theo giờ ca mới', bam(a, 'vao')[1]['muon'] == 0 and a.get(A + 'nay')[1]['ca']['vao'] == '09:00')
    kt('trùng tên ca', ca()[0] == 400)
    ma, d = ca(id=moi, nv=[m.nv['b']])
    kt('bỏ chọn thì về ca mặc định', ma == 200 and sql('SELECT ca_id FROM nhan_vien WHERE id=?', m.nv['a'])[0]['ca_id'] is None, d)
    ma, d = ca(id=moi, nv=[m.nv['b'], m.nv['hr']])
    kt('HR không tự đổi ca của mình, không lưu dở', ma == 403 and sql('SELECT ca_id FROM nhan_vien WHERE id=?', m.nv['hr'])[0]['ca_id'] is None, d)
    kt('Chủ đổi ca cho HR được', ca(chu, id=moi, nv=[m.nv['b'], m.nv['hr']])[0] == 200)
    kt('sửa ca không gửi danh sách thì giữ người', ca(chu, id=moi, muon_cho=0)[0] == 200 and len(sql('SELECT 1 FROM nhan_vien WHERE ca_id=?', moi)) == 2)
    kt('ca mặc định nhận người từ ca kia', ca(chu, id=dau, ten='Hành chính', nv=[m.nv['b']])[0] == 200 and len(sql('SELECT 1 FROM nhan_vien WHERE ca_id=?', moi)) == 1)

    def l1(**k):
        return {'1': {'vao': '08:00', 'ra': '17:00', 'nghi_tu': '12:00', 'nghi_den': '13:00', 'cong': 1, **k}}
    for ten, k in (('giờ bậy', {'lich': l1(vao='25:00')}), ('ra trước vào', {'lich': l1(ra='07:00')}), ('nghỉ trưa thiếu', {'lich': l1(nghi_den='')}), ('nghỉ trưa ngoài giờ', {'lich': l1(nghi_tu='07:00')}), ('công bậy', {'lich': l1(cong=5)}),
                   ('công là chữ', {'lich': l1(cong='1')}), ('không ngày nào', {'lich': {}}), ('lịch là danh sách', {'lich': [1]}), ('ngày là chữ', {'lich': {'1': 'x'}}), ('tên rỗng', {'ten': ' '}), ('trễ âm', {'muon_cho': -1}),
                   ('trễ là chữ', {'muon_cho': 'x'}), ('trễ True', {'muon_cho': True}), ('người bậy', {'nv': ['x']}), ('nv là chữ', {'nv': 'abc'}), ('ca bậy', {'id': 'x'})):
        ma, d = ca(**{'ten': 'Ca thử', **k})
        kt('ca: ' + ten, ma == 400, (ma, d))
    kt('ca không có', ca(ten='Q', id=999)[0] == 404)
    kt('ca không nghỉ trưa', ca(ten='Ca sáng', lich=l1(ra='12:00', nghi_tu='', nghi_den='', cong=.5))[0] == 200)
    kt('không xóa ca mặc định', hr.post(A + 'cai-dat', {'viec': 'xoa_ca', 'id': dau})[0] == 400)
    kt('không xóa ca còn người', hr.post(A + 'cai-dat', {'viec': 'xoa_ca', 'id': moi})[0] == 400)
    x = sql("SELECT id FROM ca WHERE ten='Ca sáng'")[0]['id']
    kt('xóa ca trống', hr.post(A + 'cai-dat', {'viec': 'xoa_ca', 'id': x})[0] == 200 and hr.post(A + 'cai-dat', {'viec': 'xoa_ca', 'id': x})[0] == 404)
    kt('việc lạ', chu.post(A + 'cai-dat', {'viec': 'xxx'})[0] == 400 and chu.post(A + 'cai-dat', {'viec': ['ca']})[0] == 400)

    # ---------- Mạng văn phòng ----------
    def mang(ds, chi=False, u=chu):
        return u.post(A + 'cai-dat', {'viec': 'mang', 'mang_vp': ds, 'chi_vp': chi})
    kt('chưa có mạng thì không bật được chỉ tại văn phòng', mang([], True)[0] == 400)
    for x in (['abc'], ['1.2.3.4/99'], ['0.0.0.0/0'], ['::/0'], 'abc', [None], [{}]):
        kt(f'mạng bậy {x}', mang(x)[0] == 400)
    kt('lưu mạng, bỏ trùng', mang(['10.9.9.7/24', '10.9.9.0/24', '2001:db8::1'])[0] == 200 and chu.get(A + 'cai-dat')[1]['mang_vp'] == ['10.9.9.0/24', '2001:db8::1'])
    ma, d = bam(tn, 'vao', '2026-12-24T08:20:00')
    kt('ngoài mạng vẫn chấm, đánh dấu ngoài', ma == 200 and d['vp'] == 0 and dong('tn', '2026-12-24')[0]['vp'] == 0 and tn.get(A + 'nay')[1]['kq']['ngoai_vp'] == 1, d)
    kt('bật chỉ tại văn phòng', mang(['10.9.9.0/24'], True)[0] == 200)
    ma, d = bam(c, 'vao')
    kt('ngoài mạng thì chặn, chỉ cách làm', ma == 400 and 'Làm ngoài' in d['loi'] and not dong('c', '2026-12-24') and c.get(A + 'nay')[1]['chan_mang'], d)
    don('c', 'ngoai', '2026-12-24', tt='cho')
    kt('đơn làm ngoài chưa duyệt vẫn chặn', bam(c, 'vao')[0] == 400)
    don('c', 'ngoai', '2026-12-24')
    kt('đơn làm ngoài đã duyệt thì chấm được', bam(c, 'vao')[0] == 200 and not c.get(A + 'nay')[1]['chan_mang'])
    kt('mạng của mình thì chấm được', mang(['127.0.0.0/8'], True)[0] == 200 and bam(gd, 'vao')[1]['vp'] == 1)
    kt('tắt lại', mang([])[0] == 200)
    nk = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'))
    viec = [r[0] for r in nk.execute('SELECT viec FROM nhat_ky')]
    nk.close()
    kt('nhật ký có việc sửa ca, xóa ca, đổi mạng', {'Sửa ca làm', 'Xóa ca làm', 'Đổi mạng văn phòng'} <= set(viec), viec)

    # ---------- Tháng đã chốt ----------
    cu = a.get(A + 'thang?thang=2026-12')[1]
    luu = {'thang': '2026-12', 'nv': {str(m.nv['a']): {'nv': {'id': m.nv['a']}, 'ngay': {**cu['ngay'], '2026-12-22': {**cu['ngay']['2026-12-22'], 'vao': '07:07'}}, 'tong': cu['tong'], 'chuan': 26}}, 'le': {}}
    sql('INSERT INTO chot VALUES(?,?,?,?)', '2026-12', '2026-12-31T20:00:00', 1, json.dumps(luu))
    ma, d = a.get(A + 'thang?thang=2026-12')
    kt('tháng chốt đọc bản đã lưu', ma == 200 and d['chot'] and d['ngay']['2026-12-22']['vao'] == '07:07' and d['chuan'] == 26, d.get('chuan'))
    kt('tháng chốt mà không có mình', b.get(A + 'thang?thang=2026-12')[1]['ngay'] == {})
    ma, d = bam(b, 'vao', '2026-12-31T08:30:00')
    kt('tháng chốt không chấm được', ma == 400 and 'đã chốt' in d['loi'] and not dong('b', '2026-12-31'), d)
    kt('tháng chốt không còn nhắc bổ sung', b.get(A + 'nay')[1]['so_can'] == 0)
    sql("INSERT INTO cham(nv_id,ngay,luc,loai,tao) VALUES(?,?,?,?,?)", m.nv['b'], '2026-12-31', '2026-12-31T08:30:00', 'vao', 'x')
    kt('ra ca nửa đêm mồng một của tháng đã chốt cũng bị chặn', bam(b, 'ra', '2027-01-01T01:00:00')[0] == 400)

    # Hợp đồng với mảng Bảng công: bản chốt thật cũng đọc được
    if os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ns_bang_cong.py')):
        sql('DELETE FROM chot')
        m.gio('2027-01-05T09:00:00')
        truoc = a.get(A + 'thang?thang=2026-12')[1]
        ma, d = chu.post('/tt/api/ns/bang/chot', {'thang': '2026-12', 'van_chot': True, 'ly_do': 'Thử'})
        sau = a.get(A + 'thang?thang=2026-12')[1]
        kt('chốt thật rồi lịch của tôi không đổi', ma == 200 and sau['chot'] and (sau['ngay'], sau['tong'], sau['chuan']) == (truoc['ngay'], truoc['tong'], truoc['chuan']), (ma, d, str(sau)[:200]))
