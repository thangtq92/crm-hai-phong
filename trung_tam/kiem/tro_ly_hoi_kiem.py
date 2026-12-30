"""Kiểm phần hỏi cách dùng của Trợ lý: tìm đúng bài, câu ngoài lề trả rỗng, gửi đúng quản lý. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/tro_ly_hoi_kiem.py"""
import os
import re
import subprocess
import sys
import time
from urllib.parse import quote

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, Nguoi  # noqa: E402
from ns_du_an import May360  # noqa: E402

DUNG = os.path.join(GOC, 'huong-dan', 'dung.py')
if os.path.isfile(DUNG) and not any(os.path.isdir(os.path.join(GOC, *d)) for d in (('trung_tam', 'web', 'huong-dan'), ('huong-dan', 'ra', 'trong-crm'))):
    subprocess.run([sys.executable, '-X', 'utf8', '-B', DUNG], check=True, stdout=subprocess.DEVNULL)

# Câu hỏi | bài đúng (nhiều bài cùng trả lời được thì ghi cả)
CAU = '''quên chấm công thì làm sao|don-tu,cham-cong
xin nghi phep o dau|don-tu
đăng kí nghĩ phép|don-tu
đi trễ thì gửi đơn gì|don-tu
duyệt đơn nghỉ của nhân viên|don-tu
làm thế nào để đổi mật khẩu|cong-luong-cua-toi
quen mat khau thi lam the nao|tai-khoan-du-an,cong-luong-cua-toi
luong thang nay tinh sai thi bao ai|cong-luong-cua-toi
đổi ca làm việc|cham-cong,cai-dat-he-thong,ho-so-nhan-vien
lo diem danh thi giai trinh the nao|diem-danh
khách không nghe máy thì làm gì|khach-khong-nghe-may
khach khong bat may|khach-khong-nghe-may
khách xin giảm giá thì trả lời sao|khach-xin-giam-gia
lên đơn mới thế nào|len-don-dung
cho hỏi đơn đang giao tới đâu rồi|don-dang-o-dau
đơn hoàn xử lý ra sao|xu-ly-don-hoan
khách hay bom hàng thì sao|so-hay-hoan
khiếu lại sản phẩm lỗi|khach-khieu-nai
cach tao combo|san-pham-gia-combo
món nào sắp hết hàng|ton-kho-dut-hang
kết nối pos cake|noi-pos-cake
muốn dời lịch gọi khách sang ngày khác|lich-cham-soc
chia khách cũ cho sale|chia-khach-cu
lên kế hoạch đăng bài|ke-hoach-noi-dung
báo cáo bản đồ|ban-do-giao-hang
lam sao ghim tin trong nhom|trao-doi-noi-bo
cách giao việc trong nhóm chat|trao-doi-noi-bo,viec-duoc-giao
bật chuông ting ting|thong-bao
gui thong bao cho ca cong ty|thong-bao
nhận việc sếp giao xong báo thế nào|viec-duoc-giao
đặt mục tiêu quý|giao-viec-theo-muc-tieu
bảng vinh danh tính thế nào|trang-cua-toi
thêm nhân viên mới vào hệ thống|tai-khoan-du-an,ho-so-nhan-vien
phân quyền cho trưởng nhóm|ai-xem-duoc-gi
chốt công cuối tháng|chot-cong-tinh-luong
nhap khach tu file excel|nap-du-lieu-cu
nối google drive để sao lưu|giu-ban-sao-du-lieu
màn sức khỏe hệ thống màu đỏ|suc-khoe-he-thong
xem ai đã sửa dữ liệu|nhat-ky-su-dung
vì sao doanh thu khác số pos|vi-sao-so-khac-nhau,doi-chieu-pos'''
NGOAI = ('thời tiết hôm nay thế nào', 'cách nấu phở bò', 'giá vàng hôm nay', 'thu do nuoc phap la gi', 'đội bóng nào vô địch world cup', 'đặt vé máy bay đi đà nẵng', 'viết cho tôi bài thơ tình', 'hôm nay ăn gì', 'asdf qwer zxcv', 'xin chào', 'là gì', '?!...')
D = '/tt/api/tro-ly/hoi'

with May360(0) as m:
    kt = m.kt
    chu, tn, a, b, c, la, gd = (m.nguoi(t) for t in ('chu', 'tn', 'a', 'b', 'c', 'la', 'gd'))
    I = {t: u.get('/tt/api/toi')[1]['user']['id'] for t, u in dict(chu=chu, tn=tn, a=a, b=b, c=c, la=la, gd=gd).items()}
    tim = lambda q, u=chu: u.get(f'{D}?q={quote(q)}')  # noqa: E731
    gui = lambda u, nd, **k: u.post(D, {'nd': nd, **k})  # noqa: E731
    tin = lambda u: [t['nd'] for p in u.get('/tt/api/tc/phong')[1]['phong'] for t in u.get(f"/tt/api/tc/tin?p={p['id']}")[1]['ds']]  # noqa: E731

    # Quyền
    kt('chưa đăng nhập thì 401', tim('chấm công', Nguoi(m.cong))[0] == 401 and gui(Nguoi(m.cong), 'chấm công')[0] == 401)
    kt('chưa bật thì 403', tim('chấm công', a)[0] == 403 and gui(a, 'chấm công')[0] == 403)
    chu.post('/tt/api/tro-ly/cai', {'cty': True})

    # Tìm. Hỏi bằng Chủ hệ thống vì người này đọc được mọi bài; ai chỉ thấy bài nào thì huong_dan_quyen_kiem.py kiểm
    dau, ba, hong, duong = 0, 0, [], set()
    ds = [x.split('|') for x in CAU.split('\n')]
    tim('chấm công')  # lượt đầu dựng chỉ mục
    t0 = time.perf_counter()
    for q, bai in ds:
        ma, kq = tim(q)
        ra = [re.match(r'/huong-dan/([a-z0-9-]+)\.html#', r['duong'])[1] for r in kq['ds']] if ma == 200 else []
        duong |= {r['duong'] for r in kq.get('ds', [])}
        dau += bool(ra) and ra[0] in bai.split(',')
        dung = len(ra) <= 3 and any(x in bai.split(',') for x in ra)
        ba += dung
        if not dung:
            hong.append((q, ma, ra))
    ms = (time.perf_counter() - t0) / len(ds) * 1000
    print(f'  tìm: đúng ở kết quả đầu {dau}/{len(ds)}, trong 3 kết quả {ba}/{len(ds)}, {ms:.0f} ms một câu kể cả đường truyền')
    kt('mọi câu ra đúng bài trong 3 kết quả đầu', not hong, hong)
    kt('ít nhất 85% đúng ngay kết quả đầu', dau >= len(ds) * .85, dau)
    kt('mỗi câu trả lời nhanh', ms < 150, ms)
    lot = [(q, k['ds']) for q in NGOAI for ma, k in [tim(q)] if ma != 200 or k['ds']]
    kt('câu ngoài lề trả rỗng', not lot, lot)
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'tro-ly-hoi.js'), encoding='utf-8') as f:
        goi_y = re.findall(r"'([^']+)'", re.search(r'GOI_Y = \[(.*?)\]', f.read())[1])
    kq = {q: tim(q)[1]['ds'] for q in goi_y}
    duong |= {r['duong'] for v in kq.values() for r in v}
    kt('câu gợi ý nào cũng ra bài', len(goi_y) >= 4 and all(kq.values()), kq)
    hong, nho = [], {}
    for d in sorted(duong):
        trang, _, phan = d.partition('#')
        if trang not in nho:
            ma, than = chu.get(trang)
            nho[trang] = (ma, than.decode() if isinstance(than, bytes) else '')
        if nho[trang][0] != 200 or f'<h2 id="{phan}"' not in nho[trang][1]:
            hong.append((d, nho[trang][0]))
    kt('mọi đường trả về mở được, mục có thật', len(duong) > 40 and not hong, (len(duong), hong[:5]))
    r = tim('đổi mật khẩu')[1]['ds'][0]
    kt('kết quả đủ tên mục, tên bài, đoạn trích ngắn, không lẫn thẻ html', set(r) == {'bai', 'muc', 'duong', 'trich'} and 'mật khẩu' in r['trich'].lower() and len(r['trich']) <= 260 and '<' not in r['trich'], r)
    ten_muc = [x['muc'] for q, _ in ds for x in tim(q)[1]['ds']]
    kt('tên mục trong câu trả lời không dính số mục 1.2.1', len(ten_muc) > 40 and not any(re.match(r'\d+\.\d+', x) for x in ten_muc), ten_muc[:5])
    kt('hỏi cùng câu có dấu và không dấu đều ra cùng mục', tim('doi mat khau')[1]['ds'][0]['duong'] == r['duong'])
    kt('câu trống, quá ngắn, quá dài bị từ chối', [tim(q)[0] for q in ('', ' ', 'a', 'chấm công ' * 60)] == [400] * 4 and tim('x' * 300)[0] == 200)
    kt('câu có mã html không làm hỏng và không ra bài gượng ép', tim('<script>alert(1)</script>')[1].get('ds') == [])

    # Gửi quản lý
    ten = {t: f'Người {t}' for t in I}
    kt('cho xem đúng người sẽ nhận', [tim('phở', u)[1]['gui'] for u in (a, tn, c, la)] == [{'id': I[t], 'ten': ten[t]} for t in ('tn', 'gd', 'gd', 'gd')], [tim('phở', u)[1]['gui'] for u in (a, tn, c, la)])
    kt('Chủ hệ thống không có ai để gửi', tim('phở', chu)[1]['gui'] is None and gui(chu, 'câu hỏi')[0] == 400)
    ma, kq = gui(a, 'Khách 0912 345 678 và +84.987.654.321, 0911222333 hỏi <b>màu</b> năm 2026 <@all>', den=I['tn'], khoa='abcdef123456')
    kt('gửi được, trả tên người nhận và đường mở chat', ma == 200 and kq['nguoi'] == {'id': I['tn'], 'ten': ten['tn']} and re.fullmatch(r'#chat-nb\?p=\d+&tin=\d+', kq['duong']), (ma, kq))
    nhan = tin(tn)
    kt('quản lý nhận đúng một tin, đã che số, giữ số thường, không gọi cả nhóm', len(nhan) == 1 and not re.search(r'\d{5}|345|987|<@', nhan[0]) and nhan[0].count('[đã che số]') == 3 and '2026' in nhan[0] and '<b>màu</b>' in nhan[0], nhan)
    kt('ngoài người hỏi và quản lý, không ai thấy', tin(a) == nhan and not any(tin(u) for u in (chu, gd, b, c, la)))
    p = int(re.search(r'p=(\d+)', kq['duong'])[1])
    kt('tin là của chính người hỏi, quản lý trả lời được ngay', tn.get(f'/tt/api/tc/tin?p={p}')[1]['ds'][0]['tk_id'] == I['a'] and tn.post('/tt/api/tc/gui', {'p': p, 'nd': 'Để mình chỉ', 'khoa': 'traloi123456'})[0] == 200 and len(tin(a)) == 2)
    chuong = [r[0] for r in m.crm('SELECT tieu FROM tb_tin WHERE tai_khoan_id=? AND gop=?', I['tn'], f'tc:{p}')]
    kt('quản lý không mở CRM thì có tin ở chuông', chuong == ['Người a nhắn tin cho bạn'], chuong)
    gui(a, 'Khách 0912 345 678 và', khoa='abcdef123456')
    kt('gửi lại cùng khóa vẫn là một tin', len(tin(tn)) == 2)
    kt('người phụ trách khác người vừa cho xem thì không gửi', gui(a, 'câu khác', den=I['gd'])[0] == 409 and len(tin(tn)) == 2)
    kt('dữ liệu sai bị từ chối', [gui(a, v)[0] for v in (None, 5, ['x'], '', '<@all>', 'dài ' * 100)] == [400] * 6 and gui(a, 'câu khác', khoa='<x>')[0] == 400 and len(tin(tn)) == 2)
    kq = [gui(b, f'câu số {i}')[0] for i in range(40)]
    kt('gửi dồn thì bị chặn như trong chat', kq[0] == 200 and 429 in kq and set(kq) == {200, 429}, kq)
    with open(os.path.join(m.tam, 'ra.log'), encoding='utf-8', errors='replace') as f:
        m2 = f.read()
    kt('không ghi câu hỏi vào nhật ký máy chủ', 'phở' not in m2 and 'câu số' not in m2)
    nk = str(chu.get('/tt/api/nhat-ky')[1])
    kt('không ghi câu hỏi vào nhật ký hệ thống', 'câu số' not in nk and 'hỏi <b>' not in nk, nk[:200])
