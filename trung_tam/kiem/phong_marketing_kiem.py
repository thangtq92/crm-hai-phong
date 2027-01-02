"""Phòng Marketing, Media, Quảng cáo: ba đội đủ vai, số lấy từ dự án thật, không lộ tên khách, tên bài; chỉ Chủ hệ thống xem được; khách tính đúng ngành.
Chạy: python -X utf8 -B trung_tam/kiem/phong_marketing_kiem.py"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import doi_marketing, doi_media, doi_quang_cao  # noqa: E402

D = '/tt/api/phong-marketing'

GON = open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'pmk-buoc.js'), encoding='utf-8').read()

with May(8761) as m:
    kt = m.kt
    for ten, doi, tien, so in (('Marketing', doi_marketing, 'mkt-', 14), ('Media', doi_media, 'media-', 16), ('Quảng cáo', doi_quang_cao, 'qc-', 13)):
        v = doi.VAI
        kt(f'đội {ten} đủ vai, mã không trùng', len(v) == so and len({x['ma'] for x in v}) == so and all(x['ma'].startswith(tien) for x in v if x['ma'] != 'media-lam-landing'))
        kt(f'đội {ten}: mã vai hợp lệ, vai nào cũng có gương mặt', all(re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,59}', x['ma']) and os.path.exists(os.path.join(GOC, 'trung_tam', 'web', 'img', f"dt-{x['ma']}.svg")) for x in v))
        kt(f'đội {ten}: bước nào cũng có người, vai nào cũng có điều không làm', {n for x in v for n in x['buoc']} == {b[0] for b in doi.BUOC} and all(x['khong'] for x in v))
        kt(f'đội {ten}: tên gọn trên dãy bước đủ sáu', len(re.search(rf"{tien[:-1]}: {{ man:.*?gon: \[(.*?)\]", GON).group(1).split("', '")) == len(doi.BUOC))
        kt(f'đội {ten}: cổng đứng sau bước có thật', len(doi.CONG) == 2 and {c[2] for c in doi.CONG} <= {b[0] for b in doi.BUOC})
    kt('thợ landing page thuộc Phòng Marketing, không còn ở Media', [d for d, D_ in (('mkt', doi_marketing), ('media', doi_media)) for x in D_.VAI if x['ma'] == 'media-lam-landing'] == ['mkt'])
    # Luật rút từ Msmile phải khớp số đang dùng thật trong mã của Msmile
    ma = {t: open(os.path.join(GOC, 'du_an', 'msmile', t + '.py'), encoding='utf-8').read() for t in ('ads', 'api_camp', 'mau_qc')}
    luat = ' '.join(b[0] for b in doi_quang_cao.BAI_HOC)
    so = lambda t, mau: re.search(mau, ma[t]).group(1).replace('_', '')  # noqa: E731
    kt('luật của Phòng Quảng cáo khớp mã Msmile', all(s in luat for s in (f"Chi {int(so('api_camp', r'chi_tu_dau.. >= ([0-9_]+) and not')):,}đ mà chưa có đơn".replace(',', '.'), f"{int(so('ads', r'NGUONG = ..camp.: ([0-9]+)')):,}đ trong 3 ngày".replace(',', '.'),
       f"hoàn từ {so('ads', r'HOAN_LOAI, .*? = ([0-9]+)')}%", f"cộng {round(float(so('api_camp', r'HE_SO_TRAN = ([0-9.]+)')) * 100 - 100)}%", 'Thử {} đến {} mẫu'.format(*re.search(r'SO_MAU = .(\d+), (\d+)', ma['mau_qc']).groups()),
       f"{so('api_camp', r'.tang., ([0-9]+), f.Hạng B')}% đến {so('api_camp', r'.tang., ([0-9]+), f.Hạng A')}%", f"giảm {so('api_camp', r'.giam., -([0-9]+), .Dưới')}%")), luat)
    kt('luật nào cũng có người giữ', {b[2] for b in doi_quang_cao.BAI_HOC} <= {v['ma'] for v in doi_quang_cao.VAI})
    chu, tn = m.nguoi('chu'), m.nguoi('tn')
    r = chu.get(D)
    kt('chưa có dự án Dịch vụ: vẫn mở được, không bịa số', r[0] == 200 and r[1]['da'] is None and not r[1]['co_so'] and r[1]['thieu'] is None and all(c['cho'] is None for c in r[1]['cong']), r)
    i_tn = tn.get('/tt/api/toi')[1]['user']['id']
    r = chu.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': 'tiep-thi', 'ten': 'Tiếp thị', 'khach': 'Khách A', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': i_tn, 'kem_toi': True,
                                       'giai_doan': [{'ten': 'Nền tảng', 'bd': '2026-12-01', 'kt': '2027-03-01'}], 'hang_muc': [{'ten': 'Việc mẫu', 'gd': 0}], 'cau_cam': [], 'nguoi': []})
    kt('tạo dự án Dịch vụ', r[0] == 200, r)
    goi = {'loai': 'goi-tro-ly', 'ban': 1, 'ctx': [], 'skill': [{'ma': x, 'ten': x, 'tang': 'lam', 'huong_dan': 'Viết ngắn'} for x in ('mkt-bien-tap', 'media-bien-kich', 'qc-truc-so', 'mkta', 'viec-khac')]}
    r = tn.post('/tiep-thi/api/dv/tc/goi/nhap', {'goi': goi})
    kt('nạp gói vai vào dự án', r[0] == 200, r)
    for doi, ma, thieu in (('mkt', 'mkt-bien-tap', 13), ('qc', 'qc-truc-so', 12), ('media', 'media-bien-kich', 15)):
        r = chu.get(f'{D}?doi={doi}')
        kt(f'{doi}: tự chọn dự án, thấy đúng vai đã nạp', r[0] == 200 and r[1]['da']['ma'] == 'tiep-thi' and r[1]['co_so'] and r[1]['thieu'] == thieu and [v['ma'] for v in r[1]['vai'] if v['nay']] == [ma], r)
    kt('chỗ kẹt nào cũng biết mình ở bước mấy', all(n['buoc'] in range(7) for n in r[1]['nghen']) and [n['buoc'] for n in r[1]['nghen'] if 'đề bài video' in n['chu']] == [3], r[1]['nghen'])
    kt('thiếu vai thì báo ở chỗ kẹt', any('thiếu 15 vai' in n['chu'] for n in r[1]['nghen']), r[1]['nghen'])
    b = tn.post('/tiep-thi/api/media/bai', {'ten': 'VIDEOBIMAT', 'san_pham': 'CRM', 'muc_tieu': 'khach_dn'})
    r = chu.get(f'{D}?doi=media')
    kt('đề bài video vào đúng bước', b[0] == 200 and r[1]['buoc'][2]['chinh'][0] == 1, (b, r[1]['buoc']))
    i = tn.post('/tiep-thi/api/dv/tc/luot', {'skill': 'media-bien-kich', 'de': 'VIECBIMAT', 'dau_vao': {}, 'so_luong': 2, 'cong_lam': 'chep', 'cong_kiem': 'chep'})
    r = chu.get(f'{D}?doi=media')
    kt('lượt của trợ lý hiện ở bước đầu của vai đó', i[0] == 200 and r[1]['buoc'][2]['dang'] == 1 and chu.get(D)[1]['buoc'][2]['dang'] == 0, (i, r[1]['buoc']))
    kt('không trả tên việc, tên video', 'BIMAT' not in json.dumps(r[1], ensure_ascii=False))
    tep = next(p for p in (os.path.join(g, f) for g, _, fs in os.walk(os.path.join(m.tam, 'trung-tam')) for f in fs if f.endswith('.db')) if sqlite3.connect(p).execute("SELECT 1 FROM sqlite_master WHERE name='kw_khach'").fetchone())
    db = sqlite3.connect(tep, timeout=10)
    db.row_factory = sqlite3.Row
    cot = {t: {r['name']: r for r in db.execute(f'PRAGMA table_info({t})')} for t in ('kw_form', 'kw_khach')}

    def chen(t, **g):
        d = {k: (0 if 'INT' in r['type'] else 'x') for k, r in cot[t].items() if r['notnull'] and r['dflt_value'] is None and not r['pk']} | g
        return db.execute(f"INSERT INTO {t}({','.join(d)}) VALUES({','.join('?' * len(d))})", tuple(d.values())).lastrowid
    f = chen('kw_form', ten='Trang', **({'ma': 'm1'} if 'ma' in cot['kw_form'] else {}))
    for n, (tt, cd, ngay) in enumerate((('moi', 'nganh-my_pham', 5), ('chot', 'nganh-my_pham-tet', 0), ('moi', 'nganh-my_phamx', 0), ('rac', 'nganh-my_pham', 0), ('moi', 'khac', 90))):
        luc = (dt.datetime.now() - dt.timedelta(days=ngay)).strftime('%Y-%m-%dT%H:%M:%S')
        chen('kw_khach', form_id=f, ten=f'KHACHBIMAT{n}', sdt=f'09{n:08}', tt=tt, utm_campaign=cd, luc=luc, cuoi=luc)
    db.commit()
    r = chu.get(D)[1]
    ng = {x['k']: (x['khach'], x['chot']) for x in r['nganh']}
    kt('khách tính đúng ngành, bỏ rác, bỏ mã gần giống', ng['my_pham'] == (2, 1) and sum(a for a, _ in ng.values()) == 2, ng)
    kt('đếm khách theo tình trạng, nhắc khách để quá một ngày', r['khach']['tong'] == 3 and r['khach']['tre'] == 1 and any('1 khách' in n['chu'] for n in r['nghen']), r['khach'])
    kt('không trả tên khách', 'KHACHBIMAT' not in json.dumps(r))
    kt('đội lạ, dự án lạ thì từ chối', chu.get(D + '?doi=la')[0] == 400 and chu.get(D + '?da=khong-co')[0] == 404)
    # Lọc nhiều dự án: trống là tất cả, chọn nhiều thì cộng lại, một dự án tắt không kéo mất số của dự án kia
    r2 = chu.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': 'tiep-hai', 'ten': 'Tiếp Hai', 'khach': 'Khách B', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': i_tn, 'kem_toi': True,
                                        'giai_doan': [{'ten': 'Nền tảng', 'bd': '2026-12-01', 'kt': '2027-03-01'}], 'hang_muc': [{'ten': 'Việc mẫu', 'gd': 0}], 'cau_cam': [], 'nguoi': []})
    tn.post('/tiep-hai/api/dv/tc/goi/nhap', {'goi': goi})
    tn.post('/tiep-hai/api/media/bai', {'ten': 'VIDEOBIMAT2', 'san_pham': 'CRM', 'muc_tieu': 'khach_dn'})
    tn.post('/tiep-hai/api/dv/tc/luot', {'skill': 'media-bien-kich', 'de': 'VIECBIMAT', 'dau_vao': {}, 'so_luong': 2, 'cong_lam': 'chep', 'cong_kiem': 'chep'})
    so = lambda da: (lambda j: (j['buoc'][2]['chinh'][0], j['buoc'][2]['dang'], j['chon'], j['dv']))(chu.get(f'{D}?doi=media{da}')[1])  # noqa: E731
    ca = ['tiep-thi', 'tiep-hai']
    kt('mặc định là tất cả dự án, số được cộng lại', r2[0] == 200 and so('') == (2, 2, [], ca), so(''))
    kt('chọn một dự án thì chỉ số của nó, chọn nhiều thì cộng', so('&da=tiep-hai') == (1, 1, ['tiep-hai'], ['tiep-hai']) and so('&da=tiep-thi,tiep-hai') == (2, 2, ca, ca), so('&da=tiep-hai'))
    r = chu.get(f'{D}?doi=media')[1]
    kt('gộp nhiều dự án: chỗ kẹt ghi tên dự án, cổng không mở nhầm một nơi, biết vai nạp ở đâu', all(n['chu'].startswith(('Tiếp thị: ', 'Tiếp Hai: ')) for n in r['nghen']) and not any(c['dich'] for c in r['cong'])
       and next(v['o'] for v in r['vai'] if v['ma'] == 'media-bien-kich') == ca and len(r['nghen']) <= 10, r['nghen'])
    kt('dự án nào cũng có tên, loại, chỗ cho logo', all(set(x) == {'ma', 'ten', 'loai', 'logo'} for x in r['du_an']), r['du_an'])
    from trung_tam import phong_marketing as PM
    from trung_tam import mkt_gop as MG
    nen_ = {'video': {}, 'kpi': {}, 'cd': [], 'bai': [], 'cong': False, 'tre': 0, 'cho_lau': 0, 'dang7': 0, 'ctx': 0}
    vai_ = lambda **k: nen_ | {'vai': {'mkt-a': {'ten': 'A', 'ban': 1, 'bat': 1, 'dang': 0, 'cho': 0, 'hong': 0, 'dat7': 0, 'cuoi': ''} | k}}  # noqa: E731
    g = MG.so([vai_(), vai_(lan=8, dat1=6, lai=3), vai_(lan=4, dat1=3, lai=1)])['vai']['mkt-a']
    kt('chất lượng cộng giữa các dự án, dự án còn bản cũ chưa gửi thì không hỏng', (g['lan'], g['dat1'], g['lai']) == (12, 9, 4) and 'lan' not in MG.so([vai_()])['vai']['mkt-a'], g)
    kt('chưa có số thì màn ghi Chưa có số, không ghi 0 hay phần trăm', all('Chưa có số' in v['chat']['chu'] and v['chat']['pt'] is None for v in r['vai']), [v['chat'] for v in r['vai']][:2])
    rong = {'vai': {}, 'video': {'buoc': [0] * 6, 'tre': 0, 'cho_chi': 0}, 'cong': '', 'tre': 0, 'cho_lau': 0, 'cd': [0, 0]}
    kt('gộp nhiều dự án đều chưa nạp đội thì vẫn nhắc nạp, có dự án đã nạp thì mới bỏ bớt câu nhắc', any('thiếu 14 vai' in k['chu'] for k in PM.nghen_da('a', 'mkt', rong, 14, 'A', False)) and not PM.nghen_da('a', 'mkt', rong, 14, 'A'))
    js = open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'phong-marketing.js'), encoding='utf-8').read()
    kt('thẻ Ấn phẩm một chỗ chọn dự án, số hàng bước theo đúng dự án đó, nhắc thiếu vai ghép chung một dòng', "anPham && d.da ? chonXuong(d, q.da) :" in js and 'xem = ma; d = await' in js and "{ da: loc, the: 'an-pham', xuong: x.ma }" in js and 'q.da = d.da.ma' not in js and '!(anPham && d.da)' in js and 'aria-label="Xưởng của dự án"' not in js)
    kt('bảng chọn dự án chuyển trang qua App.roi, App.diToi: gán location.href thì điện thoại bấm không đi đâu', 'pmkMo(b.dataset.pmkDen' in open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'phong-marketing.js'), encoding='utf-8').read() and not any('location.href =' in open(os.path.join(GOC, 'trung_tam', 'web', 'js', t), encoding='utf-8').read() for t in ('phong-marketing.js', 'loc-da.js')))
    kt('một mã lạ trong nhiều mã thì báo, không lặng lẽ bỏ qua; quá nhiều mã thì từ chối', chu.get(D + '?da=tiep-thi,khong-co')[0] == 404 and chu.get(D + '?da=' + ','.join(f'x{i}' for i in range(41)))[0] == 400)
    chu.post('/tt/api/du-an/bat', {'ma': 'tiep-hai', 'bat': False})
    r = chu.get(f'{D}?doi=media')[1]
    kt('một dự án tắt: vẫn có số của dự án kia và nói rõ thiếu ai', r['co_so'] and r['buoc'][2]['chinh'][0] == 1 and 'Tiếp Hai' in r['loi'] and 'Tiếp thị' not in r['loi'], r['loi'])
    r = chu.get(D)[1]
    kt('chỉ Chủ hệ thống xem được', [n.get(D)[0] for n in (tn, m.nguoi('hr'), m.nguoi('gd'))] == [403] * 3)
    kt('cổng ghi đúng thứ đang đếm', [c['don_vi'] for c in r['cong']] == ['chiến dịch chưa bắt đầu', 'việc chờ duyệt'])
    t = chu.post('/tt/api/du-an/bat', {'ma': 'tiep-thi', 'bat': False})
    r = chu.get(D)
    kt('dự án tắt: báo chưa có số, không nói là chưa nạp', t[0] == 200 and r[0] == 200 and not r[1]['co_so'] and r[1]['loi'] and r[1]['thieu'] is None and all(b['chinh'] is None and b['dang'] is None for b in r[1]['buoc']), (t, r))
    from trung_tam import goi_thue, phong_marketing, phong_quang_cao as Q
    r = chu.get(D + '?doi=qc')
    kt('Phòng Quảng cáo: chưa có dự án bán hàng thì không bịa số', r[0] == 200 and r[1]['qc'] == [] and len(r[1]['bai_hoc']) == len(doi_quang_cao.BAI_HOC) and all(b['chinh'] is None for b in r[1]['buoc']), r)
    r = chu.post('/tt/api/du-an/tao', {'ma': 'ban-thu', 'ten': 'Bán Thử', 'nguoi': [], 'quan_ly': i_tn, 'kem_toi': True, 'don_vi': 'hộp', 'san_pham': [], 'combo': [], 'truong': [], 'moc_follow': [{'n': 1, 'ten': 'Gọi lại'}], 'moc_cskh': [{'n': 3, 'ten': 'Hỏi thăm'}], 'nguon': ['Facebook'], 'ly_do': ['Giá cao']})
    o = chu.get(D + '?doi=qc')[1]['qc']
    kt('dự án bán hàng chưa nhập chi quảng cáo: hỏi được, ghi là chưa có', r[0] == 200 and [(x['ma'], x['nay'], x['loi']) for x in o] == [('ban-thu', None, '')], (r, o))
    v = {'chay': 9, 'da_lam': 1, 'nhom': {'cat': 2, 'tang': 1, 'canh': 0, 'giu': 3, 'cho': 2}, 'hoan_cao': 0, 'cho_duyet': 4, 'cho_ngay': '2026-12-31', 'ngay_du': '2026-12-30', 'cu': False}
    x = {'ma': 'a', 'ten': 'A', 'nay': {'chi': 100, 'roas': 1.0, 'hoa_von': 2.0}, 'viec': v, 'cu': False, 'du': 7, 'dich': '/a/#phan-tich', 'dich_viec': '/a/#dao-ads', 'dich_duyet': '/a/#dao-ads?ngay=2026-12-31'}
    n = lambda *q: [i[2] for i in Q.nghen(q) if i[0]]  # noqa: E731
    kt('chỗ kẹt: camp nên tắt, camp đáng tăng, dưới hòa vốn', len(n(x)) == 4 and '4 camp chờ duyệt' in n(x)[0] and '2 camp nên tắt' in n(x)[1], n(x))
    kt('Quảng cáo: chỗ kẹt nằm đúng bước', [i[5] for i in Q.nghen([x]) if i[0]] == [2, 5, 5, 6])
    c = x | {'cu': True}
    kt('số đã cũ: chỉ nhắc lấy số mới, không khuyên tắt, tăng, không nói lỗ', [i for i in n(c) if 'chờ duyệt' not in i] == ['A: số quảng cáo đã cũ'] and set(Q.chinh([c])) == {2} and Q.chinh([c, x])[6][0] == 2, (n(c), Q.chinh([c])))
    kt('thiếu ngày tiền chi thì không nói lỗ', not any('hòa vốn' in i for i in n(x | {'du': 6})) and any('hòa vốn' in i for i in n(x)))
    kt('cổng duyệt mở đúng ngày đang chờ; nhiều dự án cùng chờ thì không mở nhầm một nơi', Q.cong([x], None, '')[1][2].endswith('?ngay=2026-12-31') and Q.cong([x, x], None, '')[1][2] == '' and Q.cong([x, x | {'viec': v | {'cho_duyet': 0}}], None, '')[1][2] == x['dich_duyet'])
    kt('chưa biết mức hòa vốn thì không nói lỗ', n(x | {'viec': None, 'nay': {'chi': 100, 'roas': 1.0, 'hoa_von': None}}) == [])
    kt('số ở bước và cổng cộng đủ các dự án', Q.chinh([x, x])[5][0] == 18 and Q.cong([x, x], None, '')[1][:1] == (8,) and Q.cong([], None, '')[1][0] is None and Q.chinh([]) == {})
    cu, phong_marketing.du_an.goi = phong_marketing.du_an.goi, lambda ma, *a, **k: {'vai': ['mkt-a'] if ma == 'khac' else []}
    ds = [{'ma': x, 'ten': x, 'trang_thai': 'chay'} for x in ('khac', 'hai-phong-global')]
    kt('mở lên là dự án Hải Phong Global, chưa chạy thì lấy dự án nhiều vai nhất', phong_marketing.chon(ds, '')[0]['ma'] == 'hai-phong-global' and phong_marketing.chon(ds[:1], '')[0]['ma'] == 'khac')
    phong_marketing.du_an.goi = cu
    from trung_tam import huong_dan_quyen, tinh_nang
    g_cu = goi_thue.LA_KHACH, goi_thue.tinh_nang_co
    goi_thue.LA_KHACH, goi_thue.tinh_nang_co = True, lambda: list(tinh_nang.DS)
    kt('công ty thuê: mất màn Phòng Media ở Trung tâm nhưng giữ bài hướng dẫn Phòng Media của dự án', goi_thue.loc_man(['phong-media', 'cham-cong']) == ['cham-cong'] and 'phong-media' not in huong_dan_quyen._tat() and 'phong-marketing' in huong_dan_quyen._tat())
    goi_thue.LA_KHACH, goi_thue.tinh_nang_co = g_cu
    kt('công ty thuê không có màn này', {'phong-marketing', 'phong-media', 'phong-quang-cao'} <= goi_thue.CAM_MAN and D in goi_thue.CAM_API)
