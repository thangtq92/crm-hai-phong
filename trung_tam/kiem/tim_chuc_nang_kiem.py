"""Kiểm ô Tìm chức năng hỏi cả hệ thống (tim_chuc_nang.py, tim_chi_muc.py) trên năm dự án thật đang chạy: câu lời thường ra đúng màn, chưa mở được thì nói đúng lý do, không lộ dự án người hỏi không tham gia.
Chạy: python3 -X utf8 -B trung_tam/kiem/tim_chuc_nang_kiem.py"""
import json
import os
import re
import sqlite3
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, Nguoi  # noqa: E402
from ns_da_that import CAC, MayDuAn  # noqa: E402

A = '/tt/api/cua-toi/chuc-nang?q='
# Câu lời thường, không dấu, đảo chữ -> màn phải đứng đầu (và thẻ, nếu câu hỏi nói tới phần trong màn)
CAU = (('xem ton kho o dau', 'pos-kho', ''), ('kho con ton bao nhieu hang', 'pos-kho', ''), ('hang sap het can nhap', 'pos-kho', 'tab=nhap'), ('len don hang cho nao', 'don', ''),
       ('tao don moi o dau', 'don', ''), ('bao cao 360 do', 'bao-cao', ''), ('xin nghi phep o dau', 'don-tu', ''), ('phep nghi xin', 'don-tu', ''),
       ('cham cong o dau', 'cham-cong', ''), ('xem phieu luong', 'phieu-luong', ''), ('lam the nao de them nhan vien moi', 'nhan-vien', ''), ('chuc nang chia khach cu nam o dau', 'chia-khach', ''),
       ('khach cu chia', 'chia-khach', ''), ('ty le hoan hang', 'hoan-hang', 'the=ty-le'), ('tra loi tin nhan khach', 'tin-nhan', ''), ('nhap tien quang cao', 'mkt-quang-cao', 'tab=chi'),
       ('khuyen mai', 'san-pham', 'tab=km'), ('sao luu du lieu', 'cai-dat', 'tab=du-lieu'), ('phan quyen o muc nao', 'cai-dat', 'tab=phan-quyen'), ('Tôi muốn xem HỢP ĐỒNG ở đâu?', 'hop-dong', ''),
       ('ban do giao hang', 'ban-do', ''), ('giao hang ban do', 'ban-do', ''), ('lai that moi don', 'lai-that', ''), ('khach khieu nai', 'so-khieu-nai', ''), ('tang hay tat camp', 'dao-ads', ''),
       ('bao loi phan mem', 'so-loi', ''), ('bien ban hop', 'cuoc-hop', ''), ('bang so cac du an', 'cau-truc', 'xem=tinh-nang'))

with MayDuAn(0) as m:
    kt, c = m.kt, sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    chu = m.nguoi('chu')
    tt = m.bat_het(chu)
    kt('năm dự án thật chạy được', set(tt.values()) == {'chay'} and len(tt) == len(CAC), tt)
    NS = {u['ten_dang_nhap']: u for u in chu.get('/tt/api/nhan-su')[1]['ds']}

    def gan(t, **da):
        u = NS[t]
        r = chu.post('/tt/api/nhan-su/luu', {'id': u['id'], 'ten': u['ten'], 'ten_dang_nhap': t, 'vai_he_thong': u['vai_he_thong'], 'du_an': {k.replace('_', '-'): v for k, v in da.items()}})
        assert r[0] == 200 and not r[1]['loi'], r
    gan('chu', an_cung='quanly', msmile='quanly', eia='quanly', vinalift='quanly', thezela='quanly')
    gan('a', msmile='sale')
    gan('b', vinalift='nv')
    gan('tn', an_cung='quanly', msmile='sale')

    def hoi(n, cau):
        ma, r = n.get(A + quote(cau))
        assert ma == 200, (ma, r)
        return r['ds']
    chu = m.nguoi('chu')
    sai = []
    for cau, man, the in CAU:
        d = (hoi(chu, cau) or [{}])[0]
        if (d.get('man'), d.get('duong', '').partition('?')[2] if the else '') != (man, the):
            sai.append((cau, d.get('man'), d.get('duong')))
    kt(f'{len(CAU)} câu lời thường ra đúng màn, đúng thẻ ở dòng đầu', not sai and len(CAU) >= 20, sai)
    ds = [r for cau, _, _ in CAU for r in hoi(chu, cau)]
    kt('có nơi mở được thì có đường dẫn và không kèm lý do, chưa mở được thì ngược lại', all(bool(r['duong']) == (r['tt'] == 'mo') == (not r['vi']) for r in ds))
    lac = [r['duong'] for r in ds if r['da'] and r['duong'] and not r['duong'].startswith(f"/{r['da']}/#{r['man']}")]
    kt('đường dẫn mở đúng dự án, đúng màn', not lac, lac)

    r = hoi(chu, 'báo cáo 360 độ')
    kt('báo cáo 360 độ: ra cả Báo cáo của từng dự án lẫn Tổng quan công ty; Msmile tắt màn Báo cáo thì nói là tắt', {('bao-cao', 'an-cung', 'mo'), ('bao-cao', 'msmile', 'tat'), ('tong-quan', '', 'mo')} <= {(x['man'], x['da'], x['tt']) for x in r}, r)

    # Đường dẫn khớp với chính bảng màn và quyền của dự án: hỏi dự án bằng phiên của người đó
    a, b, tn, la = (m.nguoi(t) for t in ('a', 'b', 'tn', 'la'))
    r = {x['da']: x for x in hoi(chu, 'bao cao doanh so') if x['man'] == 'bao-cao'}
    kt('màn bị tắt trong thiết lập thì nói đúng lý do', r.get('msmile', {}).get('tt') == 'tat' and r['msmile']['vi'] == 'Thiết lập dự án đang tắt màn này' and r.get('an-cung', {}).get('tt') == 'mo', r)
    r = {x['da']: x for x in hoi(chu, 'tin nhan khach') if x['man'] == 'tin-nhan'}
    kt('màn cần nối hội thoại mà dự án chưa nối thì nói đúng lý do', r['an-cung']['tt'] == 'tat' and 'hội thoại' in r['an-cung']['vi'] and r['msmile']['tt'] == 'mo', r)
    r = [x for x in hoi(a, 'tang tat camp') if x['man'] == 'dao-ads']
    kt('chưa được mở thì nói đúng câu, không đưa đường dẫn', r and r[0]['vi'] == 'Màn này có ở dự án Msmile nhưng tài khoản của bạn chưa được mở, hỏi quản lý dự án.' and not r[0]['duong'], r)
    r = [x['vi'] for x in hoi(a, 'tang tat camp') if x['da'] == 'msmile' and not x['duong']]
    kt('một lý do chỉ nói một lần cho mỗi màn', len(r) == len(set(r)), r)
    r = {x['da']: x['tt'] for x in hoi(tn, 'dong bo pos') if x['man'] == 'dong-bo'}
    kt('màn đòi quyền tính lúc chạy: quản lý mở được, nhân viên thì không', r == {'an-cung': 'mo', 'msmile': 'chua'}, r)
    r = hoi(tn, 'phan quyen')
    kt('quản lý mở được phần Phân quyền ở dự án mình quản lý', [x['tt'] for x in r if x['da'] == 'an-cung' and 'phan-quyen' in x['duong']] == ['mo'], r)

    # Không lộ dự án, không lộ màn quản trị
    KHAC = {'a': ('msmile',), 'b': ('vinalift',), 'tn': ('an-cung', 'msmile'), 'la': ()}
    TEN = {d['ma']: d['ten'] for d in chu.get('/tt/api/du-an/ds')[1]['ds']}
    HOI = [x[0] for x in CAU] + [f'don hang {t}' for t in TEN.values()] + ['quang cao', 'bao cao', 'khach', 'hop dong', 'kinh doanh', 'hoan hang']
    for t, n in (('a', a), ('b', b), ('tn', tn), ('la', la)):
        chu_tra = json.dumps([hoi(n, h) for h in HOI], ensure_ascii=False)
        lo = [TEN[x] for x in CAC if x not in KHAC[t] and (TEN[x] in chu_tra or f'/{x}/' in chu_tra or f'"{x}"' in chu_tra)]
        kt(f'{t}: {len(HOI)} câu hỏi, không câu nào nêu tên dự án mình không tham gia', not lo, lo)
        kt(f'{t}: nhân viên không được nhắc tới màn Quản trị', '/admin' not in chu_tra and 'Quản trị' not in chu_tra and '"so-loi"' not in chu_tra)
    kt('màn viết riêng cho dự án khác thì người ngoài không biết là có', not [x for x in hoi(b, 'tang tat camp') + hoi(la, 'tang tat camp') if x['man'] == 'dao-ads'])
    r = hoi(b, 'ton kho')
    kt('màn dùng chung mà dự án mình không có thì nói là không có, không nói nơi nào có', r and r[0]['man'] == 'pos-kho' and r[0]['tt'] == 'khong' and r[0]['vi'] == 'Không có ở dự án bạn đang tham gia.' and not r[0]['noi'], r)
    r = hoi(la, 'ton kho')
    kt('chưa vào dự án nào thì nói đúng', r and r[0]['vi'] == 'Bạn chưa tham gia dự án nào.', r)
    hr, gd = m.nguoi('hr'), m.nguoi('gd')
    r = [x for x in hoi(hr, 'tong quan cong ty') if x['man'] == 'tong-quan']
    kt('người có phần quản trị hỏi màn quản trị chưa được mở: nói rõ hỏi ai', r and r[0]['tt'] == 'chua' and 'hỏi Chủ hệ thống' in r[0]['vi'], r)
    kt('màn chỉ Chủ hệ thống có thì người quản trị khác không được nhắc tới', not [x for n in (hr, gd) for x in hoi(n, 'khach thue phan mem') + hoi(n, 'khoa ket noi') + hoi(n, 'so loi') if x['man'] in ('khach-thue', 'khoa-ket-noi', 'so-loi')])
    r = [x for x in hoi(chu, 'phong cong nghe') if x['man'] == 'phong-lap-trinh']
    kt('chủ hệ thống không phải người giao việc: nói rõ vì sao chưa mở được', r and r[0]['tt'] == 'chua', r)
    kt('đường mở đúng khu: quản trị vào /admin, nhân viên vào trang làm việc', hoi(gd, 'tong quan')[0]['duong'] == '/admin#tong-quan' and hoi(a, 'don tu')[0]['duong'].startswith('/?o=1#don-tu'))

    # Câu người kiểm độc lập nêu, hỏi bằng đúng vai hay hỏi câu đó: dòng đầu phải là màn đúng
    VAI = ((a, 'em muốn xin về sớm', 'don-tu'), (a, 'hôm nay tôi phải gọi cho ai', 'viec'), (a, 'xem hoa hồng của tôi', 'phieu-luong'), (a, 'đơn hàng hôm nay', 'don'), (tn, 'xuất excel danh sách khách', 'khach'), (tn, 'tỷ lệ chốt đơn của sale', 'bao-cao'),
           (hr, 'chấm công hôm nay của cả nhóm', 'bang-cong'), (hr, 'thêm người mới vào công ty', 'nhan-vien nhan-su'), (hr, 'khóa tài khoản người đã nghỉ việc', 'nhan-su'), (hr, 'hợp đồng lao động sắp hết hạn', 'nhan-vien'), (gd, 'công ty lãi hay lỗ', 'tong-quan'), (chu, 'xem lỗi của hệ thống', 'so-loi'))
    sai = [(h, [x['man'] for x in hoi(n, h)[:3]]) for n, h, man in VAI if (hoi(n, h) or [{}])[0].get('man') not in man.split()]
    kt('12 câu người kiểm nêu: hỏi bằng đúng vai thì dòng đầu đúng màn', not sai, sai)

    # Lý do phải đúng với người hỏi; không chắc thì không nêu
    def ly(n, cau, man):
        return [x['vi'] for x in hoi(n, cau) if x['man'] == man]
    kt('Chủ hệ thống hỏi phiếu lương, hồ sơ của tôi: không đổ cho đội phát triển', [('Tài khoản Chủ hệ thống không có phiếu lương riêng' in ly(chu, 'phiếu lương', 'phieu-luong')[0]), 'màn Nhân viên' in ly(chu, 'hồ sơ của tôi', 'ho-so-toi')[0]] == [True, True], [ly(chu, 'phiếu lương', 'phieu-luong'), ly(chu, 'hồ sơ của tôi', 'ho-so-toi')])
    kt('hồ sơ của tôi: Chủ hệ thống không bị gọi là người phụ trách nhân sự, người nhân sự thì vẫn gọi đúng', [[x.split(' không có')[0] for x in ly(n, 'hồ sơ của tôi', 'ho-so-toi')] for n in (chu, hr)] == [['Tài khoản Chủ hệ thống'], ['Tài khoản phụ trách nhân sự']], [ly(n, 'hồ sơ của tôi', 'ho-so-toi') for n in (chu, hr)])
    kt('nhân sự hỏi hồ sơ của tôi: chỉ sang màn Nhân viên, không nói khu Quản trị chưa mở', ['màn Nhân viên' in x and 'khu Quản trị' not in x for x in ly(hr, 'hồ sơ của tôi', 'ho-so-toi')] == [True], ly(hr, 'hồ sơ của tôi', 'ho-so-toi'))
    kt('chưa có hồ sơ nhân viên thì nói đúng là vì chưa có hồ sơ', all(ly(la, x, m)[:1] and 'chưa gắn với hồ sơ nhân viên' in ly(la, x, m)[0] for x, m in (('phiếu lương', 'phieu-luong'), ('hồ sơ của tôi', 'ho-so-toi'), ('xin nghỉ phép', 'don-tu'))), ly(la, 'phiếu lương', 'phieu-luong'))
    kt('câu về đội phát triển chỉ xuất hiện ở đúng các màn của đội', {x['man'] for h in HOI + ['phiếu lương', 'hồ sơ của tôi', 'sổ yêu cầu', 'phòng công nghệ', 'lộ trình phần mềm'] for x in hoi(chu, h) if 'đội phát triển' in x['vi']} <= {'van-hanh', 'phong-lap-trinh', 'so-yeu-cau', 'dac-ta', 'lo-trinh', 'phong-claude'})

    # Đổi tình trạng thì câu trả lời đổi theo
    c.execute("UPDATE thanh_vien SET mo=2 WHERE tai_khoan_id=? AND du_an_id=(SELECT id FROM du_an WHERE ma='an-cung')", (NS['tn']['id'],))
    r = {x['da']: x for x in hoi(tn, 'len don hang') if x['man'] == 'don'}
    kt('chỉ xem số tổng quan thì nói rõ, không đưa đường dẫn', r['an-cung']['tt'] == 'chua' and 'chỉ xem số tổng quan' in r['an-cung']['vi'] and r['msmile']['tt'] == 'mo', r)
    c.execute("UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=? AND du_an_id=(SELECT id FROM du_an WHERE ma='an-cung')", (NS['tn']['id'],))
    kt('rút khỏi dự án thì dự án đó biến mất khỏi kết quả', {x['da'] for x in hoi(tn, 'len don hang') if x['da']} == {'msmile'})
    chu.post('/tt/api/du-an/bat', {'ma': 'vinalift', 'bat': False})
    r = [x for x in hoi(b, 'hop dong') if x['da']]
    kt('dự án tạm dừng thì nói là tạm dừng', r and r[0]['tt'] == 'tat' and 'tạm dừng' in r[0]['vi'], r)

    # Dữ liệu hỏng
    kt('chưa đăng nhập thì không hỏi được', Nguoi(m.cong).get(A + 'don')[0] == 401)
    kt('câu quá dài bị từ chối, câu trống và một chữ trả danh sách rỗng', [chu.get(A + 'a' * 121)[0], chu.get(A)[1], chu.get(A + 'd')[1]] == [400, {'ds': []}, {'ds': []}])
    kt('chữ lạ, mã lệnh, chữ không có nghĩa: không lỗi, không ra bừa', [hoi(chu, x) for x in ("' OR 1=1 --", '<script>', '%%%', 'zzzz qqqq', '🙂🙂')] == [[]] * 5, [hoi(chu, x) for x in ("' OR 1=1 --", '<script>', '%%%')])
    kt('không trả quá 24 dòng', max(len(hoi(chu, x)) for x in HOI + ['khach hang don hang', 'bao cao cong viec']) <= 24)

    sys.path.insert(0, GOC)
    from trung_tam import tim_chi_muc as T  # noqa: E402
    cm = T.lay()
    js = open(os.path.join(GOC, 'loi', 'web', 'js', 'chuc-nang.js'), encoding='utf-8').read().split('const HAY_GO', 1)[0]
    kt('máy chủ đọc đủ mọi lối tắt khai ở hộp Tìm chức năng', sum(bool(e['the']) for e in cm['ds']) == len(re.findall(r"\['[^']+', '[a-z]+=", js)) > 100, (sum(bool(e['the']) for e in cm['ds']), len(re.findall(r"\['[^']+', '[a-z]+=", js))))
    kt('đọc được menu hai khu của Trung tâm', len(cm['qt']) > 20 and len(cm['nd']) > 10)
