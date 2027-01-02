"""Kiểm luật câu kết luận, Nên xử lý trước (dieu_hanh_chon.py) và chữ trên màn (dieu-hanh.js, chạy bằng Node) trên số dựng sẵn: không mở kho, không hỏi dự án. Số thật bằng màn gốc thì ở dieu_hanh_kiem.py.
Chạy: python3 -X utf8 -B trung_tam/kiem/dieu_hanh_luat_kiem.py"""
import json
import os
import shutil
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
from trung_tam import dieu_hanh as D, dieu_hanh_chon as L  # noqa: E402

so, sai, TR = 0, [], 1_000_000


def kt(ten, dung, ct=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  HỎNG ', ten, str(ct)[:700])


def phep(ma, tien=None, so_=5, da='b'):
    return {'ma': ma, 'da': da, 'ten_da': da, 'ten': ma, 'so': so_, 'tien': tien}


def so_lieu(*nguy, loi=''):
    return {'so_lieu': {'tt': 'ok', 'theo': {m: {'loi': loi} for m in 'abc'}, 'nguy': list(nguy)}}


def sang(loai, tien, duong, da='b'):
    return {'sang': {'viec': [{'da': da, 'ten_da': da, 'loai': loai, 'cau': 'Câu sáng', 'tien': tien, 'chu': 'x', 'duong': duong, 'nut': 'Mở', 'chua_chot': ''}]}}


def xep(**them):
    u = L.uu_tien(TRONG | them, 15)
    return [(v['ten_bac'], v['ten'], v['tien'], v['nguon']) for v in u['ds'] + u['con']]


TRONG = {k: {} for k in D.NGUON}
thang = {'theo': [{'ma': m, 'du_bao': 1, 'muc_tieu': 1 + t, 'tat': False} for m, t in (('a', 2 * TR), ('b', 90 * TR), ('c', 9 * TR))]}
p = TRONG | {'thang': {'thang': thang, 'du_an': [{'ma': m, 'ten': m, 'tre': False} for m in 'abc']}}
kt('cùng nhóm tiền thì nhiều tiền đứng trước', [v['da'] for v in L.uu_tien(p, 15)['ds']] == ['b', 'c', 'a'], L.uu_tien(p, 15))
nhieu = {'thang': {'theo': [{'ma': str(i), 'du_bao': 1, 'muc_tieu': 1 + 9 * TR, 'tat': False} for i in range(8)]}, 'du_an': [{'ma': str(i), 'ten': 'x', 'tre': False} for i in range(8)]}
kt('chỉ hiện tối đa năm việc, vẫn nói tổng', [(len(u['ds']), u['tong']) for u in [L.uu_tien(p | {'thang': nhieu}, 15)]] == [(5, 8)])
p['sang'] = {'viec': [{'da': 'b', 'ten_da': 'b', 'loai': 'doanh_so', 'cau': 'Chưa đạt', 'tien': 5 * TR, 'chu': 'x', 'duong': '#a', 'nut': 'Mở', 'chua_chot': ''}]}
kt('Báo cáo sáng đã nói dự án đó thì không nêu hai lần', sorted(v['da'] for v in L.uu_tien(p, 15)['ds']) == ['a', 'b', 'c'] and next(v['tien'] for v in L.uu_tien(p, 15)['ds'] if v['da'] == 'b') == 5 * TR)

# Số hỏng chỉ là hai con số phải bằng nhau mà khác nhau
for ma in (*L.VIEC_TT, *L.VIEC_DA):
    kt(f'{ma} là số hỏng', [v[0] for v in xep(**so_lieu(phep(ma)))] == ['Số liệu hỏng'])
kt('phép khác có tiền là việc tiền', xep(**so_lieu(phep('chua_thu', 8 * TR))) == [('Tiền', 'chua_thu, b', 8 * TR, 'Số liệu')], xep(**so_lieu(phep('chua_thu', 8 * TR))))
kt('phép khác không có tiền thì để trống tiền, nhóm Cần xử lý ngay', xep(**so_lieu(phep('khach_qua_han', 0))) == [('Cần xử lý ngay', 'khach_qua_han, b', None, 'Số liệu')])
kt('mỗi phép một dòng, không gộp mất', len(xep(**so_lieu(*[phep(m) for m in L.VIEC_DA], *[phep(f'p{i}', i) for i in range(9)]))) == len(L.VIEC_DA) + 9)

# Cùng chuyện với Báo cáo sáng
K = '#kiem-so?da=b&ma='
kt('cùng phép với Báo cáo sáng thì nêu một lần, theo số mới', xep(**so_lieu(phep('chua_thu', 8 * TR)), **sang('kiem:chua_thu', 9 * TR, K + 'chua_thu')) == [('Tiền', 'chua_thu, b', 8 * TR, 'Số liệu')])
kt('phép lúc sáng lệch mà giờ đã hết thì thôi nêu', xep(**so_lieu(), **sang('kiem:chua_thu', 9 * TR, K + 'chua_thu')) == [])
kt('chưa hỏi được Số liệu thì giữ việc của Báo cáo sáng', [xep(**o, **sang('kiem:chua_thu', 9 * TR, K + 'chua_thu'))[0][::3] for o in ({}, so_lieu(loi='Dự án không trả lời'))] == [('Tiền', 'Báo cáo sáng')] * 2)
kt('phép số sai lấy từ Báo cáo sáng vẫn là số hỏng', xep(**sang('kiem:tong_lech', 9 * TR, K + 'tong_lech')) == [('Số liệu hỏng', 'Câu sáng, b', 9 * TR, 'Báo cáo sáng')])
kt('đề xuất đơn để lâu và phép đơn trễ là một chuyện', [v[3] for v in xep(**so_lieu(phep('don_tre', 8 * TR)), **sang('treo:giao', 9 * TR, '/b/#don'))] == ['Báo cáo sáng'])
kt('phép khác chuyện với đề xuất thì vẫn nêu', len(xep(**so_lieu(phep('chua_thu', 8 * TR)), **sang('treo:giao', 9 * TR, '/b/#don'))) == 2)

# Dự án chưa gom
tre = {'thang': {'thang': {'theo': []}, 'du_an': [{'ma': 'b', 'ten': 'b', 'tre': True, 'chay': True, 'luc': '2026-12-16T08:00:00'}]}}
kt('dự án chưa gom: không nêu lại bằng phép khop_gom', len(xep(**tre, **so_lieu(phep(L.GOC, so_=1, da='')))) == 1)
kt('khop_gom báo nhiều dự án hơn thì vẫn nêu', len(xep(**tre, **so_lieu(phep(L.GOC, so_=2, da='')))) == 2)
kt('dự án chưa gom vẫn nêu chỗ số sai nằm trong chính dự án', len(xep(**tre, **so_lieu(phep('tong_lech')))) == 2)

# ---------- Câu kết luận ----------
def ban(*ds, **them):
    """ds: (tên, đã bán, dự báo, mục tiêu). Tổng ghép như toan_canh._thang."""
    theo = [{'ma': t, 'da': da, 'du_bao': b, 'muc_tieu': m, 'tat': False} for t, da, b, m in ds]
    thieu, trong = any(r['muc_tieu'] is None for r in theo), any(r['du_bao'] is None and r['muc_tieu'] for r in theo)
    co = [r['du_bao'] for r in theo if r['du_bao'] is not None]
    t = {'thang': '2026-12', 'theo': theo, 'da': 0, 'da_bat': 0, 'da_tat': [], 'chua_du': [], 'chua_bao': [r['ma'] for r in theo if r['du_bao'] is None], 'du_bao': None if trong or not co else sum(co), 'muc_tieu': None if thieu else sum(r['muc_tieu'] for r in theo)}
    return {'tt': 'ok', 'ly': '', 'luc': '2026-12-16T10:20:00', 'so_tu': '', 'ngay': [], 'thang': t, 'du_an': [{'ma': r['ma'], 'ten': r['ma'], 'tre': False, 'chay': True, 'tat': False, 'luc': '2026-12-16T10:00:00'} for r in theo]} | them


for ten, hai in (('hai dự án kia vượt', 180), ('một dự án kia thiếu ít', 190), ('tổng vẫn vượt', 10)):
    kl = L.ket_luan(ban(('Một', 160 * TR, 310 * TR, 300 * TR), ('Hai', 96 * TR, 186 * TR, hai * TR), ('Ba', 0, None, 20 * TR)), 15)
    kt(f'lỗi 1, 2: dự án chưa bán, {ten}: nêu tên, không kết luận', kl['tt'] == 'thieu' and kl['cau'] == 'Chưa đủ số để kết luận tháng này, Ba chưa có đơn nào' and kl['lech'] is None and not [c for c in ('kéo', 'hụt', 'vượt', 'Không dự án') if c in kl['cau'] + kl['phu']] and 'Một và Hai' in kl['phu'], kl)
kt('mọi dự án đều chưa bán: vẫn có câu, không sập', L.ket_luan(ban(('Một', 0, None, 9), ('Hai', 0, None, 9)), 15)['cau'].endswith('Một và Hai chưa có đơn nào'))
kl = L.ket_luan(ban(('Một', 9, 310 * TR, 300 * TR), ('Ba', 0, None, None)), 15)
kt('chưa bán và chưa đặt mục tiêu: nói dự báo chưa gồm dự án đó', 'Ba chưa đặt mục tiêu' in kl['cau'] and 'chưa gồm Ba' in kl['phu'], kl)
for b, m in ((1, 9), (9, 1), (5, 5)):  # tổng lệch mà không dự án nào lệch: số không khớp nhau thì cũng không được sập
    p = ban(('Một', 1, 5, 5))
    p['thang'] |= {'du_bao': b, 'muc_tieu': m}
    kt(f'danh sách hụt, vượt rỗng, dự báo {b} mục tiêu {m}: không sập, không nêu bừa tên', 'Một' not in L.ket_luan(p, 15)['cau'])
kl = L.ket_luan(ban(('Một', 1, 155 * TR, 200 * TR), ('Hai', 1, 155 * TR, 200 * TR), ('Ba', 1, 155 * TR, 155 * TR)), 15)
kt('hai dự án hụt bằng nhau thì nêu cả hai', 'Một và Hai cùng kéo xuống' in kl['cau'] and 'Một và Hai mỗi dự án thiếu 45 triệu' in kl['phu'], kl)

# ---------- Mục máy chủ báo nguy: so theo việc ----------
he = lambda *ten, ct='x': {'he': {'nguy': [{'ten': t, 'ct': ct, 'man': '#du-an'} for t in ten]}}  # noqa: E731
BA = ('Sao lưu Dự án Một', 'Lượt mở bị hỏng', 'Tệp giữ khóa kết nối')
day = {'loi': {'hom_nay': [{'ma': 'a', 'ten': 'a', 'so': 1, 'nguoi': 0}], 'tai': ['a']}, 'khoa': {'nguy': ['Khóa ở a']}}
co = lambda ten, **k: ten in [v[1] for v in xep(**k)]  # noqa: E731
kt('lỗi 3: sao lưu, lượt mở hỏng, khóa sai quyền tệp vẫn hiện dù đã có dòng khác cùng màn', all(co(t, **he(*BA), **day, **tre) for t in BA), xep(**he(*BA), **day, **tre))
kt('lỗi tái phát đã có dòng của dự án đó thì không nêu hai lần', not co(L.TAI, **he(L.TAI), **day))
kt('lỗi tái phát ở dự án chưa có dòng thì vẫn nêu', co(L.TAI, **he(L.TAI), loi=day['loi'] | {'tai': ['a', 'c']}) and co(L.TAI, **he(L.TAI)))
chet = lambda **k: {'thang': {'du_an': [tre['thang']['du_an'][0] | {'chay': False} | k]}}  # noqa: E731
kt('dự án không chạy: đã có dòng gom số thì thôi, chưa có dòng hoặc thiếu một dự án thì nêu', [co(L.CHAY, **he(L.CHAY, ct=c + ' đang không chạy'), **chet(**k)) for c, k in (('b', {}), ('b', {'tre': False}), ('b', {'cho_mo': True}), ('b, c', {}))] == [False, True, True, True])
with open(os.path.join(GOC, 'trung_tam', 'suc_khoe.py'), encoding='utf-8') as f:
    sk = f.read()
kt('tên hai mục trùng còn đúng với Sức khỏe hệ thống', f"'{L.CHAY}'" in sk and f"'{L.TAI}'" in sk and 'đang không chạy"' in sk)
kt('dự án vừa mở lại: chưa giục lấy số, như màn Số liệu', xep(thang={'du_an': [tre['thang']['du_an'][0] | {'cho_mo': True}]}) == [])

KH, D.du_an.nghi_theo_lenh = D.kiem_so_khop, lambda ma: ma == 'a'
KH._MO = KH.time.monotonic()
kq = [D._vua_mo('b')]
KH._MO = -10**6
kt('khoảng chờ vừa mở lại: Trung tâm vừa mở, hoặc dự án đang mở lại theo lệnh', kq + [D._vua_mo('b'), D._vua_mo('a')] == [True, False, True])

# ---------- Giờ của số, việc đã hết đúng ----------
SOAN = {'soan_luc': '2026-12-16T07:00:00'}
viec = lambda tien, duong, loai='doanh_so', **k: (lambda u: [(v['tien'], v['moc'], v['nguon']) for v in u['ds']])(L.uu_tien(TRONG | {'sang': sang(loai, tien, duong)['sang'] | SOAN} | k, 15))  # noqa: E731
mt = lambda b, m: {'thang': ban(('b', 1, b, m))}  # noqa: E731
kt('lỗi 6: việc của Báo cáo sáng ghi giờ soạn', viec(9 * TR, '/b/#don', 'treo:giao') == [(9 * TR, 'soạn lúc 07:00 ngày 16/12', 'Báo cáo sáng')], viec(9 * TR, '/b/#don', 'treo:giao'))
kt('lỗi 7: mục tiêu đổi, hết thiếu thì bỏ; bỏ mục tiêu cũng bỏ', viec(9 * TR, L.DICH, **mt(90 * TR, 80 * TR)) == [] == viec(9 * TR, L.DICH, **mt(90 * TR, None)))
kt('lỗi 7: còn thiếu thì lấy số lúc này kèm giờ', viec(9 * TR, L.DICH, **mt(50 * TR, 80 * TR)) == [(30 * TR, 'số lúc 10:20 ngày 16/12', 'Báo cáo sáng')], viec(9 * TR, L.DICH, **mt(50 * TR, 80 * TR)))
kt('lỗi 7: chưa hỏi được Tổng quan thì giữ số lúc soạn', viec(9 * TR, L.DICH)[0][:2] == (9 * TR, 'soạn lúc 07:00 ngày 16/12'))
tuan = lambda moi: {'thang': ban(('b', 1, 90 * TR, 80 * TR), tuan={'b': (moi * TR, 100 * TR, 50, '')})}  # noqa: E731
kt('lỗi 7: doanh số 7 ngày không còn giảm thì bỏ, còn giảm thì lấy số mới', viec(40 * TR, '#tong-quan?ky=chon&tu=x', **tuan(95)) == [] and viec(40 * TR, '#tong-quan?ky=chon&tu=x', **tuan(50))[0][0] == 50 * TR)
moc = L.uu_tien(TRONG | so_lieu(phep('chua_thu', 8 * TR) | {'luc': '2026-12-16T09:05:00'}) | {'loi': day['loi'] | {'luc': '2026-12-16T10:00:00'}}, 15)['ds']
kt('việc nào cũng ghi giờ của số', [v['moc'] for v in moc] == ['số lúc 10:00 ngày 16/12', 'số lúc 09:05 ngày 16/12'], moc)

# ---------- Chữ trên màn, chạy bằng Node ----------
MA = r"""const fs = require('fs'), [goc, ds] = JSON.parse(fs.readFileSync(0)), ra = []; let trang;
const core = fs.readFileSync(goc + '/loi/web/js/core.js', 'utf8'), dong = d => core.split('\n').find(l => l.startsWith(d));
const so = n => n.toLocaleString('vi-VN'), fmt = { so, tien: so, ngayNgan: s => s.slice(8, 10) + '/' + s.slice(5, 7) }, BD = { tienGon: n => n / 1e6 + 'tr', tia: () => '' }, icon = () => '', trong = t => t, ttLogo = () => '', on = () => {}, $ = () => null;
const Tam = { nhom: d => d.ds.map(x => `[${x.ten}: ${x.so} | ${x.phu} | ${x.giai}]`).join(''), tien: d => `[${d.ten}: ${d.so} | ${d.phu}]` + d.duoi.map(x => `[${x[1]}: ${x[0]}]`).join(''), the: (d, t) => d.ten + ' ' + t }, App = { page: (k, t) => { trang = t; } };
const hen = [], setTimeout = f => hen.push(f), document = {}, el = { classList: { add() {} }, isConnected: true, contains: () => false }, ve = (e, h) => ra.push(String(h).replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ')), api = { get: async () => ds[0], _layMoi: async () => { if (!ds[lan].ds_loi && ++lan) return ds[lan - 1]; lan++; throw Error('mất mạng'); } }; let lan = 1;
eval([...['class An', 'const esc', 'const _v', 'const html'].map(dong), fs.readFileSync(goc + '/trung_tam/web/js/dieu-hanh.js', 'utf8')].join('\n'));
(async () => { await trang.render(el); while (hen.length) await hen.shift()(); console.log(JSON.stringify(ra)); })();"""


def man(*ds):
    r = subprocess.run([shutil.which('node'), '-e', MA], input=json.dumps([GOC, ds]), capture_output=True, text=True, encoding='utf-8', timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr[-900:])
    return json.loads(r.stdout)


def tra(dang=(), **phan):
    """Một lần máy chủ trả về: số dựng sẵn cho mọi phần, phan đổi từng phần."""
    o, luc = {'tt': 'ok', 'ly': '', 'luc': '2026-12-16T10:20:00'}, '2026-12-16T10:20:00'
    p = {'thang': ban(('b', 5 * TR, 90 * TR, 80 * TR)), 'duyet': o | {'moi': 2, 'hang': 0, 'gap': 0, 'doc_loi': ''}, 'doi': o | {'dang': 1, 'cho_len': 0, 'giao': 4, 'chua_doc': 0}, 'so_lieu': o | {'lech': 0, 'dat': 3, 'chua': 0, 'dong': 0, 'cho': 0, 'theo': {}, 'kiem_luc': luc},
         'loi': o | {'mo': 0, 'phan_mem': 0}, 'khoa': o | {'lam': 0, 'sap_het': 0, 'tat': []}, 'sang': o | {'an': 0, 'thieu': []}, 'he': o | {'sao': {'noi': 1, 'gio': 2, 'hong': [], 'chua': []}}, 'ai': o | {'theo': {}}, 'ai_doi': o | {'co': True, 'bat': True, 'tran': 5, 'dung': 1}} | phan
    return {'luc': luc, 'dang': list(dang), 'ket_luan': L.ket_luan(p['thang'], 15), 'uu_tien': L.uu_tien(TRONG, 15), 'du_an': [], 'phan': p, 'chua': []}


if shutil.which('node'):
    O = {'tt': 'ok', 'ly': '', 'luc': '2026-12-16T10:20:00'}
    du = man(tra())[0]
    kt('đủ số: ô ghi số, ghi giờ lấy, được nói không có việc nào', '[Chờ bạn duyệt: 2 | không có việc Gấp | Lấy số lúc 10:20 16/12]' in du and 'sáu ô lấy số lúc 10:20 16/12' in du and 'Không có việc nào cần xử lý trước' in du, du)
    r = man(tra(doi=O | dict.fromkeys(('dang', 'cho_len', 'giao', 'chua_doc')), loi=O | {'mo': None, 'phan_mem': None}))[0]
    kt('lỗi 5: nguồn trả None thì ghi Chưa có số, không kèm câu khẳng định', '[Giao mà chưa ai đọc: Chưa có số | nguồn chưa có số này' in r and '[Lỗi đang mở: Chưa có số' in r and 'chưa giao việc nào' not in r and 'null' not in r and r.count('Chưa có số đang làm') == r.count('Chưa có số chờ lên bản') == 1 and 'Không có việc nào cần' not in r, r)
    r = man(tra(duyet=O | {'moi': 2, 'hang': 0, 'gap': 0, 'doc_loi': '2026-12-16T10:10:00'}))[0]
    kt('đọc tài liệu yêu cầu hỏng thì ô Chờ bạn duyệt ghi chưa đủ số, cả ở hai chỗ', '[Chờ bạn duyệt: Chưa đủ số | mới thấy 2 việc |' in r and 'đọc tài liệu yêu cầu hỏng lúc 10:10 16/12' in r and 'Chưa đủ số chờ bạn duyệt' in r and 'không có việc Gấp' not in r, r)
    r = man(tra(thang=ban(('b', 5 * TR, 90 * TR, 80 * TR), ('Ba', 0, None, 9 * TR))))[0]
    kt('chưa có dự báo thì không ghi vượt mục tiêu', '[so với mục tiêu: Chưa có số]' in r and 'vượt mục tiêu' not in r and 'tạm tính' not in r, r)
    kt('đã bán theo đúng dự án đang bật', '[Đã bán tháng này: 7tr' in man(tra(thang=(lambda b: b | {'thang': b['thang'] | {'da': 99 * TR, 'da_bat': 7 * TR, 'da_tat': ['Bốn']}, 'ngay': [{'ngay': '2026-12-01', 'so': 7 * TR, 'thieu': []}]})(ban(('b', 7 * TR, 90 * TR, 80 * TR)))))[0])
    r = man(tra(['khoa'], khoa={'tt': 'cho', 'ly': 'chậm', 'luc': ''}), {'ds_loi': 1}, tra())
    kt('hỏi nền hỏng một lượt thì lượt sau hỏi lại, có số thì vẽ lại', len(r) == 2 and 'Khóa cần làm ngay: Chưa có số' in r[0] and 'Khóa cần làm ngay: 0' in r[1], r)
else:
    print('  Máy không có Node: bỏ qua phần chữ trên màn')

print(f'dieu_hanh_luat_kiem.py: {so - len(sai)}/{so} đạt')
sys.exit(1 if sai else 0)
