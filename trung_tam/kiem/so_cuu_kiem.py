"""Sơ cứu khách thuê: mỗi sự cố ra đúng gợi ý, đúng phần bài; thiếu số, số hỏng thì ghi chưa biết; chỉ Chủ hệ thống; xin dữ liệu khách thì bị từ chối.
Chạy: python -X utf8 -B trung_tam/kiem/so_cuu_kiem.py. Mọi thứ nằm trong thư mục tạm."""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.join(GOC, 'huong-dan')]
import viet  # noqa: E402
from ns_chung import May  # noqa: E402
from trung_tam import goi_thue, khach_ds, so_cuu as S  # noqa: E402

D = '/tt/api/khach-thue/so-cuu'
NAY = dt.datetime.now().replace(microsecond=0)
lui = lambda **k: (NAY - dt.timedelta(**k)).isoformat()  # noqa: E731
ngay = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()  # noqa: E731
doc = lambda *d: open(os.path.join(GOC, *d), encoding='utf-8').read()  # noqa: E731
MAY = {'ram_trong': 1500, 'dia_trong': 40e9, 'luc': lui(minutes=2)}
TOT = {'trang_thai': 'chay', 'loi': '', 'nguoi': 3, 'byte': 50e6, 'ram': 90e6, 'sao_luc': lui(hours=3), 'kich_hoat': True, 'luc': lui(minutes=2)}


def xem(con=90, may=None, cho=False, lau=False, bo=(), **kq):
    k = {'id': 1, 'ten': 'Công ty thử', 'mien': 'thu.example', 'so_nguoi': 5, 'het_han': ngay(con), 'lien_he': 'LIEN-HE', 'ghi_chu': 'GHI-CHU'}
    o = khach_ds.tinh(k, {c: v for c, v in (TOT | kq).items() if c not in bo}, cho, lau)
    return S.xem(k, o, MAY | (may or {}), NAY)


def vd(**k):
    return {v['k']: v for v in xem(**k)['van_de']}


def so(**k):
    return {s['ten']: s['chu'] for s in xem(**k)['so']}


with May(8792) as m:
    kt = m.kt
    bai = doc('huong-dan', 'bai', 'chung', S.BAI + '.md')
    neo = {viet.khoa(t) for t in re.findall(r'(?m)^## (.+)$', bai)}
    kt('mọi sự cố trỏ tới phần có thật trong bài', {n for _, n in S.SU_CO.values()} <= neo and set(S.SU_CO) == {k for k, _ in S.LUAT}, {n for _, n in S.SU_CO.values()} - neo)
    kt('mức bộ nhớ tối đa khớp dịch vụ trên máy chủ', re.search(r'MemoryMax=(\d+)M', doc('ban-cat', 'khach', 'cai.sh'))[1] == str(S.RAM_MAX // 2**20))

    # ---------- Năm sự cố hay gặp, mỗi sự cố chỉ ra đúng một gợi ý ----------
    kt('khách khỏe thì không báo gì', vd() == {}, vd())
    NAM = (('tra_loi', 'phan-mem-khong-tra-loi', {'trang_thai': 'dung'}), ('tra_loi', 'phan-mem-khong-tra-loi', {'loi': 'phần mềm của khách không mở được'}),
           ('sao', 'sao-luu-da-cu', {'sao_luc': lui(days=5)}), ('sao', 'sao-luu-da-cu', {'bo': ('sao_luc',)}), ('sao', 'sao-luu-da-cu', {'loi': 'Sao lưu gần nhất chưa được, xem nhật ký khach-crm'}), ('sao', 'sao-luu-da-cu', {'loi': 'du-lieu/crm.db bị hỏng'}),
           ('han', 'het-han-dung', {'con': -1}), ('han', 'het-han-dung', {'con': 7}),
           ('day', 'day-o-dia-hoac-bo-nho', {'ram': 390 * 2**20}), ('day', 'day-o-dia-hoac-bo-nho', {'may': {'dia_trong': 1e9}}), ('day', 'day-o-dia-hoac-bo-nho', {'may': {'ram_trong': 90}}), ('day', 'day-o-dia-hoac-bo-nho', {'loi': 'tar: No space left on device'}),
           ('khoi', 'khoi-tao-hoac-cap-nhat-hong', {'trang_thai': 'hong', 'loi': 'caddy: lỗi'}), ('khoi', 'khoi-tao-hoac-cap-nhat-hong', {'trang_thai': 'hong', 'loi': 'phần mềm của khách không mở được'}),
           ('khoi', 'khoi-tao-hoac-cap-nhat-hong', {'cho': True, 'lau': True}), ('khoi', 'khoi-tao-hoac-cap-nhat-hong', {'loi': 'lỗi trên máy chủ, xem nhật ký khach-crm'}),
           ('do', 'so-do-da-cu', {'luc': lui(hours=2)}), ('do', 'so-do-da-cu', {'may': {'luc': lui(hours=2)}}), ('kich', 'chua-kich-hoat', {'kich_hoat': False}))
    for k, phan, kq in NAM:
        r = vd(**kq)
        kt(f'{k} {kq}: đúng một gợi ý, đúng phần bài', list(r) == [k] and r[k]['bai'] == f'{S.BAI}#{phan}' and r[k]['vi'] and len(r[k]['lam']) >= 2 - (k == 'kich'), r)
    kt('sát mốc: còn 8 ngày, sao lưu 2 ngày, đo 15 phút thì chưa báo', vd(con=8, sao_luc=lui(days=khach_ds.SAO_CU), luc=lui(minutes=S.DO_CU)) == {})
    kt('sao lưu cũ nêu đúng số giờ thật', 'đã 73 giờ' in vd(sao_luc=lui(hours=73))['sao']['vi'], vd(sao_luc=lui(hours=73)))
    thu = lambda may=None, them=None, **kq: {v['k']: v for v in S.xem({'id': 1, 'ten': 'T', 'mien': 'm', 'so_nguoi': 5, 'het_han': ngay(90), 'tao': lui(days=60)}, khach_ds.tinh({'het_han': ngay(90)} | {'tao': lui(days=60)}, TOT | kq) | kq, MAY | (may or {}), NAY)['van_de']}  # noqa: E731
    r = thu(thu_luc=lui(hours=1), thu_dat=False, thu_lech=2, thu_bang=40)
    kt('bản sao thử khôi phục hỏng: nhắc gấp, đúng bài, có nút', list(r) == ['thu'] and r['thu']['muc'] == 'gap' and 'lệch 2 bảng' in r['thu']['vi'] and r['thu']['bai'].endswith('#ban-sao-khong-khoi-phuc-duoc') and r['thu']['nut'] == ['Sao lưu ngay', 'Thử khôi phục'], r)
    kt('đã có bản sao mới hơn lần thử hỏng: vẫn nhắc, bảo thử lại', 'mới hơn' in thu(thu_luc=lui(hours=9), thu_dat=False)['thu']['vi'])
    kt('thử đạt thì không nhắc, quá hạn thử thì nhắc', thu(thu_luc=lui(days=3), thu_dat=True) == {} and thu(thu_luc=lui(days=S.THU_CU + 1), thu_dat=True)['thu']['muc'] == 'som')
    kt('máy chưa có phần thử: không nhắc, ghi chưa biết. Máy có rồi mà chưa thử lần nào thì nhắc', thu() == {} and so()['Thử khôi phục'] is None and 'chưa thử' in thu(may={'thu': True})['thu']['vi'])
    kt('kết quả thử sai kiểu thì coi như chưa biết', thu(thu_luc=7, thu_dat='hỏng', thu_lech='x') == {})
    kt('tệp dữ liệu hỏng thì không đưa nút sao lưu lại', vd(loi='crm.db bị hỏng')['sao']['nut'] == [] and vd(sao_luc=lui(days=5))['sao']['nut'] == ['Sao lưu ngay'])
    kt('khách đang khóa: nói rõ không phải sự cố', vd(trang_thai='khoa')['tra_loi']['muc'] == 'biet' and 'Mở lại' in vd(trang_thai='khoa')['tra_loi']['lam'][0])
    kt('nhiều việc thì việc gấp đứng trước', [v['muc'] for v in xem(con=3, trang_thai='dung', sao_luc=lui(days=9))['van_de']] == ['gap', 'som', 'som'])
    kt('khách mới hỏng: bảo Khởi tạo lại. Khách đang chạy: không bảo', 'Khởi tạo lại' in str(vd(trang_thai='hong', loi='x')) and 'Khởi tạo lại' not in str(vd(loi='x')))
    man = doc('trung_tam', 'web', 'js', 'khach-thue.js')
    kt('nút được nhắc đều có ở màn Khách thuê', all(f"'{t}'" in man or f'>{t}<' in man for t in ('Sơ cứu', 'Kiểm tên miền', 'Khởi tạo lại', 'Sao lưu ngay', 'Mở lại', 'Cấp lại link kích hoạt', 'Sửa gói')))

    kt('nút nào cũng là việc có thật trên menu, không có nút khóa', all(f"'{t}'" in man or t == 'Thử khôi phục' for ds in S.NUT.values() for t in ds) and set(S.NUT) == set(S.SU_CO) and 'Khóa' not in str(S.NUT))

    # ---------- Thiếu số, số hỏng ----------
    r = so(bo=tuple(TOT), may={'ram_trong': None, 'dia_trong': None, 'luc': None})
    kt('thiếu số thì ghi chưa biết, hạn gói vẫn có', {t for t, c in r.items() if c is not None} == {'Hạn gói'}, r)
    kt('chưa có gì để đo tốc độ tăng dữ liệu thì nói chưa biết', so()['Dữ liệu tăng nhanh không'] is None)
    r = so(nguoi='x', byte=-5, ram=True, luc='hôm qua', sao_luc='sai ngày', may={'dia_trong': 'nhiều', 'ram_trong': [], 'luc': {}})
    kt('số hỏng thì coi như chưa biết, không vỡ', all(r[t] is None for t in ('Tài khoản đang mở', 'Dung lượng', 'Bộ nhớ đang dùng', 'Lần sống gần nhất', 'Ổ đĩa máy chủ còn', 'Bộ nhớ máy chủ còn')), r)
    kt('khách đang tắt: không lấy giờ đo làm giờ sống', so(trang_thai='dung')['Lần sống gần nhất'] is None and so(trang_thai='dung')['Máy chủ đo lần cuối'] and so()['Lần sống gần nhất'])
    lo = json.dumps(xem(loi='tar: /var/lib/crm-khach/bi-mat.db của Lan 0900000111', don_hang=['DON-1'], khach=['KHACH-1']), ensure_ascii=False)
    kt('câu lỗi gốc, số lạ, người liên hệ không lọt ra', not re.search(r'bi-mat|0900000111|DON-1|KHACH-1|LIEN-HE|GHI-CHU', lo) and 'KHAC' in lo, lo)

    # ---------- Đường gọi ----------
    chu = m.nguoi('chu')
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=20)
    i = c.execute('INSERT INTO khach_thue(ma,ten,mien,goi,so_nguoi,het_han,tao) VALUES(?,?,?,?,?,?,?)', ('thu', 'Công ty thử', 'thu.example', 'co_ban', 5, ngay(-3), ngay(0))).lastrowid
    c.commit()
    ma, r = chu.get(f'{D}?id={i}')
    kt('Chủ hệ thống xem được, chỉ ba phần', ma == 200 and set(r) == {'khach', 'so', 'van_de'} and set(r['khach']) == {'id', 'ten', 'mien'} and 'han' in [v['k'] for v in r['van_de']], r)
    kt('vai khác bị từ chối', [m.nguoi(t).get(f'{D}?id={i}')[0] for t in ('hr', 'gd', 'tn', 'a')] == [403] * 4)
    kt('xin dữ liệu của khách thì bị từ chối', [chu.get(f'{D}?id={i}&{x}')[0] for x in ('xem=don_hang', 'khach_hang=1', 'bang=don_hang', 'tep=crm.db', 'mau=1')] == [403] * 5 and 'không xem được dữ liệu' in chu.get(f'{D}?id={i}&xem=don')[1]['loi'])
    kt('khách không có, mã sai', [chu.get(D + x)[0] for x in ('?id=99999', '?id=abc', '', '?id=1%20OR%201=1')] == [404, 400, 400, 400])
    kt('không có đường ghi', chu.post(D, {'id': i})[0] in (404, 405))
    truoc = c.execute('SELECT COUNT(*) FROM nhat_ky').fetchone(), c.execute('SELECT * FROM khach_thue').fetchall()
    chu.get(f'{D}?id={i}')
    kt('xem không đổi gì', truoc == (c.execute('SELECT COUNT(*) FROM nhat_ky').fetchone(), c.execute('SELECT * FROM khach_thue').fetchall()))
    c.close()
    goi_thue.LA_KHACH = True
    kt('bản của công ty thuê trả 404', goi_thue.bi_chan('GET', D)[0] == 404)
