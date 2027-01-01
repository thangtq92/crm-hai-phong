"""Kiểm Bản đồ 5D: số lấy đúng nguồn, đường nào cũng có hai đầu thật, chưa có số thì để trống, không lộ tên khách, tên việc; chỉ người giao việc cho đội xem được.
Chạy: python -X utf8 -B trung_tam/kiem/pl_ban_do_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

A = '/tt/api/phong-lap-trinh/ban-do'


def _he(ma, *ds, muc='tot'):
    return {'ma': ma, 'ten': ma.title(), 'viec': 'Việc của ' + ma, 'muc': muc, 'chu': '', 'ds': [{'ma': m, 'ten': 'Dự án ' + m, 'noi': noi, 'muc': 'tot' if noi else 'tat', 'chu': '', 'ct': '', 'luc': luc, 'lan': 12, 'hong': 1, 'dong': dong, 'duong': f'/{m}/#x'} for m, noi, luc, dong in ds]}


with May(0) as m:
    os.environ['HP_DU_LIEU'], os.environ['HP_DU_AN'] = m.tam, os.path.join(m.tam, 'du_an')
    sys.path.insert(0, GOC)
    from trung_tam import nen, pl_ban_do as R, pl_ban_do_khai as K, pl_ban_do_so as B
    kt, nay = m.kt, dt.datetime.now().isoformat(timespec='seconds')
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    kt('người khác không xem được', [n.get(A + d)[0] for n in (m.nguoi('a'), m.nguoi('gd'), m.nguoi('hr')) for d in ('', '/nhip')] == [403] * 6)
    ma, d = q.get(A)
    kt('chưa có dự án nào vẫn mở được', ma == 200 and {'luc', 'dau', 'nut', 'day', 'phong', 'luong', 'vuong', 'chua'} <= set(d), d)
    kt('dấu ở đường hỏi nhịp trùng dấu của số', q.get(A + '/nhip')[1] == {'dau': d['dau']})
    kt('đủ bốn phòng, đủ agent', [(p['ma'], len(p['vai'])) for p in d['phong']] == [('cn', 15), ('mkt', 14), ('media', 16), ('qc', 13)], [(p['ma'], len(p['vai'])) for p in d['phong']])
    kt('agent nào cũng có gương mặt, trạng thái đọc được', all(os.path.exists(os.path.join(GOC, 'trung_tam', 'web', 'img', f"dt-{v['ma']}.svg")) and v['ten_tt'] for p in d['phong'] for v in p['vai']))
    kt('chưa có dự án của công ty: agent ba đội là chưa đọc được, không ghi sẵn sàng', all(v['tt'] == 'khong_ro' and v['so'] is None for p in d['phong'][1:] for v in p['vai']))

    # Dự án Dịch vụ thật, nạp vài vai, có một lượt đang chờ dán kết quả
    tn = m.nguoi('tn')
    tn_id = tn.get('/tt/api/toi')[1]['user']['id']
    r = q.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': 'tiep-thi', 'ten': 'Tiếp thị', 'khach': 'Khách A', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': tn_id, 'kem_toi': True,
                                     'giai_doan': [{'ten': 'Nền tảng', 'bd': '2026-12-01', 'kt': '2027-03-01'}], 'hang_muc': [{'ten': 'Việc mẫu', 'gd': 0}], 'cau_cam': [], 'nguoi': []})
    kt('tạo dự án', r[0] == 200, r)
    r = tn.post('/tiep-thi/api/dv/tc/goi/nhap', {'goi': {'loai': 'goi-tro-ly', 'ban': 1, 'ctx': [], 'skill': [{'ma': x, 'ten': x, 'tang': 'lam', 'huong_dan': 'Viết ngắn'} for x in ('mkt-bien-tap', 'media-bien-kich')]}})
    kt('nạp vai', r[0] == 200, r)
    r = tn.post('/tiep-thi/api/dv/tc/luot', {'skill': 'media-bien-kich', 'de': 'VIECBIMAT', 'dau_vao': {}, 'so_luong': 2, 'cong_lam': 'chep', 'cong_kiem': 'chep'})
    kt('mở một lượt', r[0] == 200, r)

    # Khách từ landing, chuông, tiến độ của đội
    cot = {t: [r for r in c.execute(f'PRAGMA table_info({t})')] for t in ('kw_form', 'kw_khach', 'pc_phien', 'pc_luong')}

    def chen(t, **g):
        o = {r[1]: (0 if 'INT' in r[2] else 'x') for r in cot[t] if r[3] and r[4] is None and not r[5]} | g
        return c.execute(f"INSERT INTO {t}({','.join(o)}) VALUES({','.join('?' * len(o))})", tuple(o.values())).lastrowid
    f = chen('kw_form', ten='Trang', ma='m1', bat=1)
    chen('kw_khach', form_id=f, ten='KHACHBIMAT', sdt='0900000001', tt='moi', luc=nay, cuoi=nay)
    chen('kw_khach', form_id=f, ten='KHACHBIMAT', sdt='0900000002', tt='rac', luc=nay, cuoi=nay)
    c.execute("INSERT OR REPLACE INTO rieng VALUES('phong_claude',?)", (json.dumps({'bao_luc': nay}),))
    chen('pc_phien', ma='p1', ten='Phiên', tt='chay', luc=nay, nhan=nay)
    chen('pc_luong', phien='p1', ma='l1', ten='[kiem-thu] TENVIECBIMAT', buoc='kiem', tu=nay, luc=nay, ghi='')

    d = R._tinh()  # tính ngay trong bài kiểm: không chờ nhịp của máy chủ
    kt('đường nào cũng nối hai nơi có thật, mã không trùng', all(r['tu'] in {n['id'] for n in d['nut']} and r['den'] in {n['id'] for n in d['nut']} for r in d['day']) and len({r['id'] for r in d['day']}) == len(d['day']), [r['id'] for r in d['day']])
    kt('tình trạng chỉ dùng bốn mức, cách chạy chỉ ba loại', {x['muc'] for x in d['nut'] + d['day']} <= set(B.NANG) and {r['cach'] for r in d['day']} <= {K.TU, K.SU, K.TAY})
    day = {r['id']: r for r in d['day']}
    kt('khách landing đếm đúng, bỏ thư rác', day['he:landing>tt']['lan'] == 1 and day['he:landing>tt']['vua'], day.get('he:landing>tt'))
    kt('đội báo tiến độ thì đường sáng', day['ph:cn>tt']['vua'] and day['ph:cn>tt']['luc'] == nay)
    kt('agent có thẻ thì ghi đang làm, agent khác sẵn sàng', {v['ma']: v['tt'] for v in d['phong'][0]['vai'] if v['tt'] != 'ranh'} == {'kiem-thu': 'dang'}, [(v['ma'], v['tt']) for v in d['phong'][0]['vai']])
    s = json.dumps(d, ensure_ascii=False)
    kt('không lộ tên khách, tên việc', 'BIMAT' not in s and '0900000' not in s)

    r = q.get('/tt/api/phong-marketing?doi=media')[1]
    so = r and next(v['nay'] for v in r['vai'] if v['ma'] == 'media-bien-kich')
    B.M.chon = lambda ds, ma: ({'ma': 'tiep-thi', 'ten': 'Tiếp thị', 'id': 1}, {'vai': {v['ma']: v['nay'] for v in r['vai'] if v['nay']}, 'cong': False}, '')
    d = R._tinh()
    v = {x['ma']: x for x in d['phong'][2]['vai']}
    kt('số của agent Media trùng màn Phòng Media', so and v['media-bien-kich']['so']['dang'] == so['dang'] == 1 and v['media-bien-kich']['tt'] == 'dang' and v['media-anh']['tt'] == 'chua', (so, v['media-bien-kich']))
    kt('chưa gắn khóa AI thì ghi là chờ người bấm và nằm ở chỗ chưa tự chạy', any('chưa có AI tự chạy' in x['chu'] for x in d['chua']), d['chua'])

    # Chưa biết thì không tô xanh, một nguồn hỏng không kéo cả màn
    o = {r['id']: r for r in d['day']}
    kt('tài liệu, GitHub chưa đọc lần nào thì không ghi là chạy tốt', o['he:doc>tt']['muc'] == 'tat' and o['ph:cn>he:github']['muc'] != 'tot' and next(n for n in d['nut'] if n['id'] == 'he:github')['muc'] != 'tot', (o['he:doc>tt'], o['ph:cn>he:github']))
    kt('giao việc cho đội phải bấm nên ghi là chờ người bấm', o['tt>ph:cn']['cach'] == K.TAY and any('chưa tự giao' in x['chu'] for x in d['chua']))
    giu = {(g, t): getattr(g, t) for g, t in ((B.nhip_song, 'so_lieu'), (B.ket_noi_api, 'xem'), (B.phong_lap_trinh, 'tong'), (B.gui_thu, 'tom_tat'), (B.phong_quang_cao, 'so'), (B.pl_github, 'tong'))}

    def no(*_a):
        raise RuntimeError('KHOABIMAT')
    for (g, t), cu in giu.items():
        setattr(g, t, no)
        h = R._tinh()
        kt(f'{g.__name__} hỏng thì phần khác vẫn lên, nói rõ chỗ chưa đọc được', len(h['phong']) == 4 and {'nguoi', 'tt'} <= {n['id'] for n in h['nut']} and any('chưa đọc được số' in v['chu'] for v in h['vuong']) and 'BIMAT' not in json.dumps(h), h['vuong'])
        setattr(g, t, cu)
    B.gom, that = no, B.gom
    R._nho.update(luc=R.time.monotonic() - R.CU - 1)
    try:
        R.lay()
        kt('số quá cũ mà không lấy được thì báo lỗi, không đưa số cũ như mới', False)
    except RuntimeError:
        kt('số quá cũ mà không lấy được thì báo lỗi, không đưa số cũ như mới', True)
    B.gom = that
    n, day, chua = B.he_ngoai([_he('sheet', ('x', True, nay, [['Bảng đang nối', 1], ['Bảng tự lấy theo lịch', 0]]), ('y', True, nay, [['Bảng tự lấy theo lịch', 1]]))])
    kt('bảng tính chưa đặt lịch thì ghi là chờ người bấm', [r['cach'] for r in day] == [K.TAY, K.TU] and len(chua) == 1, day)

    # Hệ thống ngoài: nối, chưa nối, nối mới chưa khai, hai chiều
    n, day, chua = B.he_ngoai([_he('pancake', ('x', True, nay, [['Đơn chờ đẩy sang POS', 0]]), ('y', False, '', [])), _he('chat', ('x', True, nay, [])), _he('la-hoac', ('x', True, '', [])), _he('drive', ('trung-tam', True, nay, []))])
    o = {r['id']: r for r in day}
    kt('nối thì có đường, bật đẩy đơn thì có thêm chiều ra', {'he:pancake>da:x', 'da:x>he:pancake', 'da:x>he:chat', 'he:chat>da:x', 'he:la-hoac>da:x', 'tt>he:drive'} == set(o), list(o))
    kt('chưa nối thì không vẽ đường, có trong danh sách chưa tự chạy', len(chua) == 1 and 'Dự án y' in chua[0]['chu'])
    kt('đường chờ người bấm không mượn số lượt của chiều kia', o['da:x>he:chat']['lan'] is None and not o['da:x>he:chat']['vua'] and o['he:chat>da:x']['lan'] == 12)

    # Luồng mẫu
    nut = [{'id': i, 'viec': 'Dự án bán hàng' if i.startswith('da:') else '', 'o': ['da:x'] if i.startswith('he:') else []} for i in ('nguoi', 'tt', 'da:x', 'he:pancake', 'he:chat', 'he:claude', 'he:facebook', 'he:drive', 'he:landing', 'he:doc', 'he:github', 'ph:cn', 'ph:qc')]
    l = {x['ma']: x for x in R.luong_mau({'nut': nut, 'day': day})}
    kt('luồng đơn hàng đi đủ bước, bước chưa nối ghi rõ', [b['co'] for b in l['don']['buoc']] == [True, False, False, True] and not l['don']['thieu'], l['don'])
    kt('thiếu hẳn phòng thì bỏ luồng, không vẽ nửa chừng', 'bai' not in l, list(l))
    for ma, _t, _m, buoc in K.LUONG:
        kt(f'luồng {ma}: bước nối liền nhau', all(b[0] in {y for a in buoc[:i] for y in a[:2]} | {'nguoi', 'tt'} for i, b in enumerate(buoc) if i), ma)
    for t in ('js/pl-ban-do.js', 'js/pl-ban-do-canh.js', 'css/pl-ban-do.css'):
        kt(f'phần tải khi mở tới: {t}', q.get('/tt/' + t)[0] == 200)
    nen.nha()
