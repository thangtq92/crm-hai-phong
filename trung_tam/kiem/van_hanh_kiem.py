"""Kiểm màn Vận hành: dựng sổ tay rồi so từng số, bấm số nào cũng ra đúng danh sách, nguồn hỏng thì Chưa có số, người không có quyền bị từ chối.
Chạy: python3 -X utf8 -B trung_tam/kiem/van_hanh_kiem.py. Sổ, bài học, lượt kiểm dựng ở kho tạm, không gọi ra ngoài."""
import datetime as dt
import json
import logging
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

A = '/tt/api/phong-lap-trinh/van-hanh'
NAY = dt.datetime.now().replace(second=0, microsecond=0)


def luc(ngay, gio='08:00'):
    return f'{(NAY - dt.timedelta(days=ngay)).date()}T{gio}'


def dong(id_, ngay, tt, nhom='tinh_nang', **them):
    """Một dòng Sổ đúng khuôn."""
    xong = tt == 'xong'
    return {'id': id_, 'luc': luc(ngay), 'phien': 'Phiên thử', 'kieu': 'yeu_cau', 'nguon': 'claude', 'nguon_ten': 'Chat', 'nhom': nhom, 'tt': tt, 'hoi': f'Việc {id_}', 'ket_qua': 'Kết quả', 'van_de': 'Không có', 'giai_phap': 'Không có',
            'xong_luc': luc(ngay, '09:00') if xong else '', 'tien_trinh': [{'ten': 'Làm', 'luc': luc(ngay) if xong else ''}], 'tk': 'lc', 'phat_sinh': 'Không có', 'bai_hoc': 'Không có',
            'phieu': {'muc_tieu': 'Mục tiêu đủ dài để qua khuôn', 'pham_vi': 'Một tệp thử', 'phai': ['Làm đúng'], 'khong': ['Không đụng chỗ khác'], 'xong': ['Bài kiểm đạt'], 'vi_du': 'Ví dụ thử một trường hợp'}} | them


def ag(*ma):
    return [{'ma': m, 'viec': 'Làm phần của mình', 'ket_qua': 'Xong'} for m in ma]


DO = {'moi': 10, 'lai': 20, 'ra': 5, 'luot': 3, 'agent': 2}
SO = [dong('vh-a-ban', 0, 'xong', ban='9.1', agent=ag('lap-trinh-may', 'kiem-thu'), do=DO, duyet=['YC-1']),
      dong('vh-b-nhanh', 1, 'xong', ma='viec/lc-thu', agent=ag('lap-trinh-man'), loai_vd='cho', bai_hoc='Nhớ làm thế này'),
      dong('vh-c-thieu', 1, 'xong', 'sua_loi', tk='th', loai_vd='loi'),
      dong('vh-d-len', 2, 'cho_len', tk='qt', loai_vd='cho'),
      dong('vh-e-len-ban', 2, 'cho_len', ban='9.2', agent=ag('bao-mat')),
      dong('vh-f-ban', 3, 'cho_ban', 'tu_van', tk=''),
      dong('vh-g-dang', 3, 'dang', tk='th'),
      dong('vh-h-vuong', 3, 'vuong', 'cong_cu', tk='th', loai_vd='quyen'),
      dong('vh-i-cu', 20, 'xong'),
      dong('vh-k-rat-cu', 50, 'xong', ban='1.0'),
      dong('vh-l-hoc', 0, 'xong', kieu='tu_hoc', tham_chieu=[{'ten': 'Nguồn'}]),
      dong('vh-m-hoi', 1, 'xong', 'tu_van', kieu='hoi', tk='qt'),
      dong('vh-n-giao-xong', 25, 'xong', ban='8.8', duyet=['YC-8'])]
BAI = [{'id': f'kn-thu-{i}', 'tk': 'lc', 'mang': mang, 'ten': f'Bài học số {i}', 'cho': ['ky_thuat'], 'loi': f'Lỗi số {i} đủ dài', 'goc': 'Vì sao lại như vậy', 'lam': 'Lần sau làm thế này', 'chan': {'loai': chan, 'noi': '' if chan == 'chua' else 'nơi chặn'}, 'lan': [luc(n)[:10]], 'tu': ['thu']}
       for i, (mang, chan, n) in enumerate((('ma', 'kiem', 0), ('ma', 'quy_tac', 1), ('kiem', 'chua', 2), ('git', 'kiem', 3), ('git', 'kiem', 40)))]
CHAY = {'1': ('main', 'dat', 0), '2': ('viec/lc-thu', 'hong', 0), '3': ('viec/th-x', 'dat', 1), '4': ('viec/th-x', 'dang', 0), '5': ('main', 'dat', 15)}

with May(0) as m:
    os.environ['HP_DU_LIEU'] = m.tam
    sys.path.insert(0, GOC)
    from trung_tam import goi_thue, kinh_nghiem as K, nen, pl_github as G, so_yeu_cau as S, van_hanh as V, yc_duyet as Y
    kt = m.kt
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    kt('người không có quyền bị từ chối, cả Chủ hệ thống không giao việc', [n.get(A + d)[0] for n in (m.nguoi('a'), m.nguoi('gd'), m.nguoi('chu')) for d in ('', '/danh-sach')] == [403] * 6)
    kt('chưa đăng nhập thì không xem được', [Nguoi(m.cong).get(A + d)[0] for d in ('', '/danh-sach')] == [401] * 2)
    kt('người không có quyền không thấy màn trên menu', 'van-hanh' not in m.nguoi('chu').get('/tt/api/toi')[1]['user']['quyen'])
    kt('khách thuê bị chặn cả màn lẫn đường gọi', 'van-hanh' in goi_thue.CAM_MAN and A.startswith(goi_thue.CAM_API))
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    kt('người giao việc thấy màn trên menu', 'van-hanh' in q.get('/tt/api/toi')[1]['user']['quyen'])

    # Sổ thật của kho mã, qua máy chủ thật: số nào cũng bằng số dòng khi bấm vào
    for ngay in V.KY:
        ma, r = q.get(f'{A}?ngay={ngay}')
        lech = {k: n for k, n in r['so'].items() if n is not None and q.get(f'{A}/danh-sach?ngay={ngay}&moi=1&o={k}')[1]['tong'] != n}
        kt(f'kỳ {ngay}: bấm số nào cũng ra đúng số dòng', ma == 200 and len(r['so']) > 40 and not lech, lech)
    kt('chưa đọc GitHub lần nào thì chưa có số, không phải 0', r['so']['kiem'] is None and r['kiem']['co'] is False and r['kiem']['pt'] is None and r['kiem']['loi'])
    kt('tham số lạ bị từ chối, trang lạ về mặc định', [q.get(A + d)[0] for d in ('?ngay=x', '?ngay=1', '/danh-sach?o=la', '/danh-sach?o=ngay:x', '/danh-sach?trang=-1&moi=99999')] == [400, 400, 400, 400, 200])

    # Dựng tay rồi so
    noi_so, noi_bai = os.path.join(m.tam, 'so'), os.path.join(m.tam, 'bai')
    for noi, ten, ds in ((noi_so, 'a.json', SO), (noi_bai, '2027-01-lc.json', BAI)):
        os.makedirs(noi)
        with open(os.path.join(noi, ten), 'w', encoding='utf-8') as f:
            json.dump(ds, f, ensure_ascii=False)
    S.NOI, K.NOI = noi_so, noi_bai
    S.doc.cache_clear()
    K.doc.cache_clear()
    kt('mọi dòng dựng tay đều đúng khuôn', len(S.doc()) == len(SO) and len(K.doc()) == len(BAI), ([S.loi_dong(d) for d in SO], [K.loi_bai(d) for d in BAI]))

    def them(i, tt='gui', gui=0, phien='', khoa=''):
        c.execute('INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,gui,phien) VALUES(?,?,?,?,?,?,?,?)', (i, khoa or f'doc:{i}', 'doc', f'Việc giao {i}\nchi tiết', tt, luc(gui), luc(gui) + ':00', phien))
    if 'nhan' in {x[1] for x in c.execute('PRAGMA table_info(yc_muc)')}:
        c.execute('ALTER TABLE yc_muc DROP COLUMN nhan')  # thử cả CRM chưa có cột này
    them(1)
    them(2, phien='https://claude.ai/code/session_x')
    them(3)
    them(4, tt='hang')
    them(5, gui=20)
    them(6, khoa='so:vh-f-ban')
    them(7, khoa='so:vh-g-dang')
    them(8, phien='https://claude.ai/code/session_z')  # sổ đã ghi xong: Duyệt việc để ở Đã xong

    def dat_gh(**doi):
        s = {'ref': {}, 'thay': {}, 'du': [], 'chay': {k: {'nhanh': n, 'sha': k * 8, 'kq': kq, 'chu': 'Lượt ' + k, 'tu': luc(d) + ':00', 'xong': ''} for k, (n, kq, d) in CHAY.items()}, 'so': {}, 'luc': luc(0), 'kiem_luc': luc(0) + ':00', 'loi': ''} | doi
        c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (G.KHOA, json.dumps(s)))
    dat_gh()
    r = V.tong(7)
    DUNG = {'': 9, 'cau_hoi': 1, 'tt:xong': 4, 'tt:cho_len': 2, 'tt:cho_ban': 1, 'tt:dang': 2, 'ban:co': 2, 'ban:thieu': 1, 'nguoi_kiem:co': 1, 'nguoi_kiem:thieu': 1, 'token:co': 1, 'token:thieu': 2, 'chua_ban': 1,
            'tk:lc': 3, 'tk:qt': 2, 'tk:th': 3, 'tk:chua': 1, 'tk:th:dang': 2, 'tk:lc:agent': 3, 'tk:lc:bai': 1, 'vai:kiem-thu': 1, 'vai:lap-trinh-may': 1, 'vai:dua-len': 0,
            'vuong': 4, 'vuong:cho': 2, 'vuong:loi': 1, 'vuong:quyen': 1, 'vuong:hieu': 0, 'giao': 4, 'giao:so': 1, 'giao:la': 1, 'giao:bo': 2, 'giao:doc': None, 'giao:cho': None, 'nhan:co': None, 'nhan:thieu': None, 'nhan:la': 3, 'tu_ve': 0,
            'bai': 4, 'chan:co': 2, 'chan:thieu': 2, 'mang:ma': 2, 'mang:git': 1, 'mang:hieu': 0, 'kiem': 3, 'kiem:dat': 2, 'kiem:hong': 1, f'ngay:{luc(1)[:10]}': 3, f'kiem:{luc(0)[:10]}': 2}
    kt('từng số đúng bằng số đếm tay', all(r['so'][k] == n for k, n in DUNG.items()), {k: (r['so'].get(k), n) for k, n in DUNG.items() if r['so'].get(k) != n})
    kt('dài hơn thì thêm việc cũ, từ đầu là tất cả', [V.tong(n)['so'][''] for n in (30, 0)] == [11, 12] and V.tong(30)['so']['ban:thieu'] == 2 and V.tong(0)['so']['bai'] == 5)
    kt('phần trăm tính từ đúng hai số đó', {x['k']: x['pt'] for x in r['doi_chieu']} == {'ban': 66.7, 'nguoi_kiem': 50.0, 'token': 33.3, 'chan': 50.0} and r['kiem']['pt'] == 66.7, r['doi_chieu'])
    kt('cột theo ngày đủ cả ngày không có việc, cộng lại bằng tổng', len(r['viec_ngay']) == 7 and sum(x['so'] for x in r['viec_ngay']) == 9)
    kt('bài mới nhất đứng đầu, tối đa ba', [b['id'] for b in r['bai_moi']] == ['kn-thu-0', 'kn-thu-1', 'kn-thu-2'])
    lay = lambda o, **k: V.danh_sach(7, o, **k)  # noqa: E731
    kt('bấm Thiếu bằng chứng ra đúng việc đó', [d['id'] for d in lay('ban:thieu')['ds']] == ['vh-c-thieu'])
    kt('bấm lượt hỏng ra đúng lượt đó', [d['id'] for d in lay('kiem:hong')['ds']] == ['2'])
    kt('tìm không dấu, phân trang không trùng', lay('', tim='viec vh-c')['tong'] == 1 and not {d['id'] for d in lay('', moi=3)['ds']} & {d['id'] for d in lay('', moi=3, trang=2)['ds']})
    kt('mỗi khối có nguồn và giờ', all(x['ten'] and x['luc'] for x in r['nguon'].values()) and all(lay(o)['nguon'] and lay(o)['luc'] for o in ('', 'giao', 'bai', 'kiem', 'tu_ve')))
    kt('không đưa ra thời gian làm việc, cả ở từng dòng danh sách, chỗ thiếu thì nói rõ', 'phut' not in json.dumps([r, *(lay(o) for o in ('', 'tt:xong', 'tk:lc'))]) and lay('tt:xong')['ds'] and {'Làm một việc mất bao lâu', 'Đội đã đọc việc lúc nào'} <= {x['ten'] for x in r['chua_du'] if x['so'] is None})

    # CRM có cột ghi lúc đội đọc việc thì dùng. Mỗi dấu của cột nhan một chỗ đứng, chỗ không biết không tính vào chưa ai nhận
    c.execute("ALTER TABLE yc_muc ADD COLUMN nhan TEXT NOT NULL DEFAULT ''")
    for i, v in ((2, luc(0) + ':00'), (1, 'bo'), (3, 'bo'), (6, 'bo')):
        c.execute('UPDATE yc_muc SET nhan=? WHERE id=?', (v, i))
    for i, v in ((9, ''), (10, 'mo'), (11, 'la')):
        them(i, phien='https://claude.ai/code/session_' + str(i))
        c.execute('UPDATE yc_muc SET nhan=? WHERE id=?', (v, i))
    s2, ma_ = V.tong(7)['so'], lambda o: {d['ma'] for d in lay(o)['ds']}
    kt('chưa ai nhận chỉ gồm việc chắc chưa ai đọc, chỗ không biết để riêng', (ma_('nhan:thieu'), ma_('nhan:co'), ma_('nhan:la')) == ({'YC-9'}, {'YC-2', 'YC-7'}, {'YC-3', 'YC-6', 'YC-10', 'YC-11'}), s2)
    kt('sổ ghi xong thì hết ở ngăn Đã giao đội, đúng bằng ngăn đó ở Duyệt việc', not {'YC-1', 'YC-8'} & ma_('giao') and {1, 8} <= Y._da_xong() and V.tong(0)['so']['giao'] == Y.danh_sach('gui', 1, 50)['dem']['gui'] == 8, (V.tong(0)['so']['giao'], Y.danh_sach('gui', 1, 50)['dem']))
    c.execute("INSERT INTO yc_tro_ly(khoa,ma,luc) VALUES('doc:9','viet-bai',?)", (luc(0),))
    kt('việc nhân sự AI làm ở dự án không bị ghi là chưa ai nhận', V.tong(7)['so']['nhan:thieu'] == 0 and ma_('giao:du_an') == {'YC-9'})
    for k, tu_, den, boi, ngay in ((4, 'gui', 'hang', None, 0), (4, 'gui', 'hang', None, 1), (3, 'gui', 'hang', 1, 0), (2, 'hang', 'gui', None, 0), (5, 'gui', 'hang', None, 20)):
        c.execute('INSERT INTO yc_ls(khoa,muc_id,nguon,tu,den,boi,luc) VALUES(?,?,?,?,?,?,?)', (f'doc:{k}', k, 'doc', tu_, den, boi, luc(ngay) + ':00'))
    kt('việc CRM tự đưa về: đếm theo việc, không gồm lần người bấm', ma_('tu_ve') == {'YC-4'} and lay('tu_ve')['ds'][0]['ten_noi'] == 'Tự đưa về 2 lần' and V.tong(0)['so']['tu_ve'] == 2)

    # Lượt kiểm: nói đúng khoảng đã phủ, thiếu đầu kỳ thì báo dù chưa đủ 60 lượt
    k7, k30, k0 = (V.tong(n) for n in (7, 30, 0))
    thieu = lambda r: 'Kiểm tự động trong cả kỳ' in {x['ten'] for x in r['chua_du']}  # noqa: E731
    kt('phần trăm kiểm kèm khoảng giờ thật của các lượt', (k7['kiem']['tu'], k7['kiem']['den']) == (luc(1) + ':00', luc(0) + ':00') and k0['kiem']['tu'] == luc(15) + ':00')
    kt('lượt cũ nhất muộn hơn đầu kỳ thì báo thiếu, dù chưa đủ 60 lượt', len(CHAY) < G.GIU_CHAY and (k7['kiem']['giu'], k30['kiem']['giu'], k0['kiem']['giu']) == ('', luc(15) + ':00', luc(15) + ':00') and [thieu(x) for x in (k7, k30, k0)] == [False, True, True])
    dat_gh(chay={})
    kt('chưa giữ lượt nào thì chưa có số', V.tong(7)['so']['kiem'] is None and V.tong(7)['kiem']['loi'])
    dat_gh(chay={'5': {'nhanh': 'main', 'sha': 'a', 'kq': 'dat', 'chu': '', 'tu': luc(15) + ':00', 'xong': ''}})
    kt('đọc được mà kỳ này không có lượt nào thì là 0 thật', V.tong(7)['so']['kiem'] == 0 and V.tong(7)['kiem']['co'] and not V.tong(7)['kiem']['giu'])
    dat_gh()

    # Nguồn GitHub hỏng. Lời ghi lỗi là đúng ý nên không in ra
    logging.disable(logging.CRITICAL)
    for ten, lam in (('báo lỗi', lambda: dat_gh(loi='Chưa đọc được GitHub')), ('chưa đọc lượt kiểm', lambda: dat_gh(kiem_luc='')), ('số lưu hỏng', lambda: c.execute('UPDATE rieng SET gia_tri=? WHERE khoa=?', ('{', G.KHOA)))):
        lam()
        h = V.tong(7)
        kt(f'GitHub {ten}: chưa có số, không 0, phần khác vẫn đủ', all(h['so'][k] is None for k in ('kiem', 'kiem:dat', 'kiem:hong')) and h['kiem']['pt'] is None and h['kiem']['loi'] and h['so'][''] == 9 and lay('kiem')['co'] is False, h['kiem'])
    # Sổ hỏng một phần, trống, mất thư mục. Lời cảnh báo là đúng ý nên vẫn tắt
    dat_gh()
    goc = V.tong(7)

    def dat_so(noi_s, noi_b):
        S.NOI, K.NOI = noi_s, noi_b
        S.doc.cache_clear()
        K.doc.cache_clear()
        V._hong.cache_clear()
        return V.tong(7)
    kt('sổ đọc đủ thì không báo gì', goc['canh'] == [])
    for noi in (noi_so, noi_bai):
        with open(os.path.join(noi, 'hong.json'), 'w', encoding='utf-8') as f:
            f.write('[{"id": "cat-giua')
    h = dat_so(noi_so, noi_bai)
    kt('một tệp hỏng: báo thiếu mấy tệp, vẫn đếm phần đọc được', [x.partition(' không')[0] for x in h['canh']] == ['Thiếu 1 tệp Sổ', 'Thiếu 1 tệp kinh nghiệm'] and h['so'] == goc['so'], h['canh'])
    with open(os.path.join(noi_so, 'hong.json'), 'w', encoding='utf-8') as f:
        json.dump([SO[0], {'id': 'sai'}], f)
    kt('dòng sai khuôn, trùng mã bị bỏ thì cũng báo', dat_so(noi_so, noi_bai)['canh'][0].startswith('Bỏ 2 dòng Sổ'))
    os.makedirs(rong := os.path.join(m.tam, 'rong'))
    CUA_SO = [k for k in goc['so'] if not k.startswith(('kiem', 'bai', 'chan', 'mang', 'ngay', 'tu_ve'))]
    for ten, noi in (('trống', rong), ('mất thư mục', os.path.join(m.tam, 'khong-co'))):
        h = dat_so(noi, noi_bai)
        kt(f'Sổ {ten}: mọi số từ Sổ là chưa có số, danh sách không giả là rỗng', len(CUA_SO) > 60 and all(h['so'][k] is None for k in CUA_SO) and h['so']['bai'] == 4 and h['so']['kiem'] == 3 and all(x['pt'] is None and x['tong'] is None for x in h['doi_chieu'] if x['k'] != 'chan')
           and all(lay(o)['co'] is False and lay(o)['ly'] for o in ('', 'giao', 'nhan:thieu', 'tk:lc', f'ngay:{luc(1)[:10]}')) and h['canh'] and 'Mọi số lấy từ Sổ yêu cầu' in {x['ten'] for x in h['chua_du']}, {k: h['so'][k] for k in CUA_SO if h['so'][k] is not None})
        h = dat_so(noi_so, noi)
        kt(f'Sổ kinh nghiệm {ten}: bài học là chưa có số, việc vẫn đủ', all(h['so'][k] is None for k in h['so'] if k.startswith(('bai', 'chan', 'mang'))) and h['bai_moi'] == [] and h['so'][''] == 9 and lay('bai')['co'] is False)
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'van-hanh.js'), encoding='utf-8') as f:
        js = f.read()
    kt('màn phân biệt 0 thật với chưa có số, và ghi khoảng giờ của phần trăm kiểm', all(x in js for x in ('Không có việc nào trong kỳ này', 'Không có lượt nào trong kỳ này', 'r.tong == null ? CHUA', 'fmt.gio(k.tu)', 'fmt.gio(k.giu)', 'd.canh.length', "d.so['nhan:la']", 'câu hỏi')) and '|| CHUA' not in js)
    kt('khóa viết trong màn đều có thật', not [k for k in re.findall(r"(?:\['|so\(d, ')([a-z_]+:[a-z_]+|vuong|giao|bai|cau_hoi|tu_ve)'", js) if k not in goc['so']])
    nen.nha()
